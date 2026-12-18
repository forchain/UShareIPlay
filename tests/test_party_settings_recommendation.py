"""派对设置面板驱动与 `:recommend` 的离线测试（#456 / #457）。

Soul 把「推荐分发」从房间信息抽屉搬到了派对设置面板。本文件考的是这块新屏幕
上的整条纵切：

- 端口只建模物理动作：开面板、带上限翻页找状态项、点状态项、点选项、关面板；
  读文本的判定仍走 handler 的 element_finder。
- `RoomProfileManager` 拥有「谁开谁关」「同态跳过点击」「失败也要收尾」这些决策。
- `:recommend` 只是一层参数解析与回复适配器。
- 生产适配器在真实 handler 形状上的映射（ivClose 关不掉时用返回键兜底）。
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.chat.recommend import RecommendCommand
from tests.room_profile_support import RoomProfileManager
from ushareiplay.modules.room.ports import (
    DEFAULT_MAX_SWIPES,
    PARTY_SETTING_BUTTON_KEY,
    PARTY_SETTING_CLOSE_KEY,
    PARTY_SETTING_TITLE_KEY,
    RECOMMENDATION_OPTION_KEYS,
    RECOMMENDATION_STATUS_KEY,
    PartySettingsDriverPort,
)
from ushareiplay.adapters.outbound.appium.soul.room_profile import (
    SoulPartySettingsDriver,
)
from ushareiplay.modules.room.use_cases import RoomStateService
from tests.fakes.in_memory_party_settings_driver import (
    CLOSED_TEXT,
    OPEN_TEXT,
    InMemoryPartySettingsDriver,
)

CONFIG = {'elements': {'party_setting_button': 'cn.soulapp.android:id/partySettingBtn'}}


# --------------------------------------------------------------------------
# 离线替身：handler 只负责「读文本」，物理动作全在端口后
# --------------------------------------------------------------------------


class _Element:
    def __init__(self, text=''):
        self.text = text

    def click(self):
        return None


class _StatusFinder:
    """只认推荐状态那一行；文本跟着内存驱动的 `status_text` 走。"""

    def __init__(self, driver):
        self.driver = driver

    def try_find_element(self, key, log=False):
        if key == RECOMMENDATION_STATUS_KEY and self.driver.status_visible:
            return _Element(self.driver.status_text)
        return None

    def wait_for_element(self, key, timeout=10, quiet=False):
        return self.try_find_element(key)

    def wait_for_element_clickable(self, key, timeout=10):
        return self.try_find_element(key)

    def get_element_text(self, element):
        return getattr(element, 'text', '')


class _Handler:
    def __init__(self, driver):
        self.logger = MagicMock()
        self.key_actions = SimpleNamespace(
            switch_to_app=lambda: True, press_back=lambda: None
        )
        self.element_finder = _StatusFinder(driver)
        self.config = CONFIG


def _profile(driver=None, handler=None, room_state=None):
    handler = handler or _Handler(driver)
    return RoomProfileManager(
        handler=handler, settings_driver=driver, room_state=room_state
    )


def _driver(**kwargs):
    return InMemoryPartySettingsDriver(**kwargs)


# --------------------------------------------------------------------------
# set_recommendation：设置面板的完整生命周期
# --------------------------------------------------------------------------


def test_set_recommendation_turns_off_through_the_settings_panel():
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'success': True, 'recommendation_enabled': False}
    assert room_state.recommendation_enabled is False
    assert driver.opened == 1
    assert driver.clicks == [RECOMMENDATION_STATUS_KEY, RECOMMENDATION_OPTION_KEYS[False]]
    assert driver.close_calls == 1
    assert driver.is_open() is False, '自己打开的面板必须自己关'


def test_set_recommendation_turns_on_through_the_settings_panel():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(True)

    assert result == {'success': True, 'recommendation_enabled': True}
    assert room_state.recommendation_enabled is True
    assert driver.option_clicks == [True]
    assert driver.is_open() is False


def test_the_target_state_skips_the_second_level_popup():
    """已经是目标状态就不要再点一次：不点状态项，也不点选项。"""
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(True)

    assert result == {'success': True, 'recommendation_enabled': True}
    assert driver.clicks == []
    assert driver.option_clicks == []
    assert room_state.recommendation_enabled is True
    assert driver.close_calls == 1


def test_the_cached_state_is_unknown_before_the_room_state_is_assembled():
    """`RoomState` 没装配时读出来是「未知」，而不是把调用方炸掉。"""
    profile = _profile(_driver())

    assert profile.recommendation_enabled is None


def test_a_cached_state_at_the_target_skips_the_settings_panel():
    """缓存已经是目标状态：一个 UI 动作都不该发生。

    缓存是机器人对当前房间推荐状态的记录（建房时配置的结果、UI 读写的落账）。
    目标状态与它一致就意味着「已经是这样了」，再去开一次面板、翻一次页、
    读一次文案全是白花的时间。
    """
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(True)

    assert result == {'success': True, 'recommendation_enabled': True}
    assert driver.open_attempts == 0, '缓存命中就不该去点设置按钮'
    assert driver.opened == 0, '缓存命中就不该开面板'
    assert driver.swipes == 0, '不开面板就不该翻页找状态项'
    assert driver.clicks == []
    assert driver.option_clicks == []
    assert driver.close_calls == 0, '根本没打开过，就不该声称自己关了'
    assert room_state.recommendation_enabled is True


def test_a_cached_closed_state_skips_the_panel_for_turning_off():
    """缓存是「关」、目标也是「关」：同样一个 UI 动作都不发生。"""
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = False
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'success': True, 'recommendation_enabled': False}
    assert driver.open_attempts == 0
    assert driver.opened == 0, '缓存命中就不该开面板'
    assert driver.swipes == 0, '不开面板就不该翻页找状态项'
    assert driver.clicks == []
    assert driver.close_calls == 0, '根本没打开过，就不该声称自己关了'
    assert room_state.recommendation_enabled is False


def test_a_cached_state_at_the_target_leaves_an_open_panel_alone():
    """缓存命中、面板本来就是外层开着的：直接返回，不去关别人的面板。

    面板开着时「顺带读一次」是允许的，但读了也改不了什么 —— 目标状态与缓存
    一致，本来就不该动它。选了直接返回：谁开的谁关，这里一个动作都不发生。
    """
    driver = _driver(panel_open=True, status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(True)

    assert result == {'success': True, 'recommendation_enabled': True}
    assert driver.open_attempts == 0
    assert driver.clicks == []
    assert driver.close_calls == 0, '面板是外层开的，就由外层关'
    assert driver.is_open() is True


def test_a_cached_state_at_another_target_still_writes_through_the_panel():
    """缓存是「开」而目标是「关」：缓存不命中，照旧走设置面板。"""
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'success': True, 'recommendation_enabled': False}
    assert driver.opened == 1, '缓存与目标不一致就必须去面板上写'
    assert driver.option_clicks == [False]


def test_an_unknown_cached_state_still_reads_the_settings_panel():
    """缓存是 None（还没从 UI 读到过）：必须去面板读一次真实状态。"""
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    assert profile.set_recommendation(True) == {
        'success': True,
        'recommendation_enabled': True,
    }
    assert driver.opened == 1


def test_a_cached_state_at_the_target_does_not_bypass_the_guest_room_guard():
    """缓存命中也不能绕过他房守卫：他人房间依旧不可修改。"""
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    room_state.is_guest_room = True
    profile = _profile(driver, room_state=room_state)

    assert profile.set_recommendation(True) == {
        'error': '他人房间模式下不可修改推荐状态'
    }
    assert driver.open_attempts == 0


def test_a_panel_someone_else_opened_is_not_closed_by_the_manager():
    driver = _driver(panel_open=True, status_text=OPEN_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'success': True, 'recommendation_enabled': False}
    assert driver.open_attempts == 0, '已经开着就不要再点设置按钮'
    assert driver.close_calls == 0, '面板是外层开的，就由外层关'
    assert driver.is_open() is True


def test_the_settings_panel_is_found_after_scrolling():
    driver = _driver(status_text=OPEN_TEXT, visible_after_swipes=3)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    assert profile.set_recommendation(False) == {
        'success': True,
        'recommendation_enabled': False,
    }
    assert driver.swipes == 3
    assert driver.swipe_limits == [DEFAULT_MAX_SWIPES]


def test_a_guest_room_refuses_to_touch_the_settings_panel():
    driver = _driver()
    room_state = RoomStateService()
    room_state.is_guest_room = True
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'error': '他人房间模式下不可修改推荐状态'}
    assert driver.open_attempts == 0
    assert driver.clicks == []


def test_a_missing_settings_driver_is_reported_as_an_error():
    room_state = RoomStateService()
    profile = RoomProfileManager(
        handler=_Handler(_driver()), room_state=room_state
    )

    assert profile.set_recommendation(True) == {'error': '派对设置面板不可用'}


def test_a_panel_that_never_opens_is_reported_without_a_blind_close():
    driver = _driver(fail_open=True)
    profile = _profile(driver)

    result = profile.set_recommendation(False)

    assert result == {'error': '无法打开派对设置面板'}
    assert driver.close_calls == 0, '根本没打开过，就不该声称自己关了'


def test_a_scroll_that_never_finds_the_status_closes_the_panel():
    driver = _driver(visible_after_swipes=99, fail_scroll=True)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'error': '未找到推荐状态设置项'}
    assert driver.close_calls == 1
    assert driver.is_open() is False


def test_an_unrecognized_status_text_is_an_error_and_still_closes():
    driver = _driver(status_text='未知文案')
    profile = _profile(driver)

    result = profile.set_recommendation(False)

    assert result == {'error': '无法读取推荐状态'}
    assert driver.clicks == []
    assert driver.close_calls == 1


def test_a_status_entry_that_cannot_be_clicked_closes_the_panel():
    driver = _driver(fail_status_click=True)
    profile = _profile(driver)

    result = profile.set_recommendation(False)

    assert result == {'error': '无法点击推荐状态设置项'}
    assert driver.close_calls == 1
    assert driver.is_open() is False


def test_an_option_that_cannot_be_clicked_keeps_the_old_state():
    driver = _driver(status_text=OPEN_TEXT, fail_option=True)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.set_recommendation(False)

    assert result == {'error': '未找到推荐选项'}
    assert room_state.recommendation_enabled is None, '没点成功就不许记账'
    assert driver.close_calls == 1


# --------------------------------------------------------------------------
# inspect_current_ui_status：只读探测
# --------------------------------------------------------------------------


def test_inspection_reads_the_status_and_syncs_room_state():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    assert profile.inspect_current_ui_status() is False
    assert room_state.recommendation_enabled is False
    assert driver.opened == 1
    assert driver.close_calls == 1
    assert driver.clicks == []


def test_inspection_without_a_driver_returns_none():
    profile = RoomProfileManager(handler=_Handler(_driver()))

    assert profile.inspect_current_ui_status() is None


def test_inspection_does_not_run_in_a_guest_room():
    driver = _driver()
    room_state = RoomStateService()
    room_state.is_guest_room = True
    profile = _profile(driver, room_state=room_state)

    assert profile.inspect_current_ui_status() is None
    assert driver.open_attempts == 0


# --------------------------------------------------------------------------
# 回房接地：只在推荐状态未知时问一次设置面板
# --------------------------------------------------------------------------


def test_grounding_probes_the_settings_panel_while_the_state_is_unknown():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    profile = _profile(driver, room_state=room_state)

    result = profile.ensure_synced_on_return()

    assert driver.opened == 1
    assert room_state.recommendation_enabled is False
    assert result.get('skipped') is not True, '房名读不到不改变推荐探测发生过'


def test_grounding_skips_the_settings_panel_once_the_state_is_known():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    profile = _profile(driver, room_state=room_state)
    profile.is_initialized = True

    assert profile.ensure_synced_on_return() == {
        'skipped': True,
        'reason': 'already_initialized',
    }
    assert driver.open_attempts == 0


# --------------------------------------------------------------------------
# `:recommend` 命令层
# --------------------------------------------------------------------------


class _Runtime:
    def __init__(self, handler):
        self.soul_handler = handler
        self.music_handler = SimpleNamespace()


def _command(driver, room_state):
    handler = _Handler(driver)
    profile = _profile(driver, handler, room_state=room_state)
    runtime = _Runtime(handler)
    runtime.room_profile_manager = profile
    return RecommendCommand(runtime)


@pytest.mark.asyncio
async def test_recommend_without_arguments_toggles_an_open_panel_off():
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), [])

    assert result == {'status': '关闭'}
    assert driver.option_clicks == [False]
    assert room_state.recommendation_enabled is False


@pytest.mark.asyncio
async def test_recommend_without_arguments_toggles_a_closed_panel_on():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = False
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), [])

    assert result == {'status': '开放'}
    assert driver.option_clicks == [True]


@pytest.mark.asyncio
async def test_recommend_without_arguments_enables_when_the_state_is_unknown():
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), [])

    assert result == {'status': '开放'}
    assert driver.option_clicks == [True]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'argument, expected_status, expected_option',
    [
        ('on', '开放', True),
        ('open', '开放', True),
        ('1', '开放', True),
        ('开启', '开放', True),
        ('开放', '开放', True),
        ('所有人', '开放', True),
        ('off', '关闭', False),
        ('close', '关闭', False),
        ('0', '关闭', False),
        ('关闭', '关闭', False),
        ('关闭推荐分发', '关闭', False),
    ],
)
async def test_recommend_accepts_the_documented_aliases(
    argument, expected_status, expected_option
):
    driver = _driver(
        status_text=CLOSED_TEXT if expected_option else OPEN_TEXT
    )
    room_state = RoomStateService()
    room_state.recommendation_enabled = not expected_option
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), [argument])

    assert result == {'status': expected_status}
    assert driver.option_clicks == [expected_option]


@pytest.mark.asyncio
async def test_recommend_on_an_already_open_state_does_not_touch_the_panel():
    """`:recommend on` 而推荐已经是开的：不碰设置面板，直接回话。"""
    driver = _driver(status_text=OPEN_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = True
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), ['on'])

    assert result == {'status': '开放'}
    assert driver.open_attempts == 0, '已经是开的就不该再开一次面板'
    assert driver.option_clicks == []


@pytest.mark.asyncio
async def test_recommend_on_a_closed_state_still_writes_through_the_panel():
    """`:recommend on` 而推荐是关的：缓存不命中，照旧去面板上写。"""
    driver = _driver(status_text=CLOSED_TEXT)
    room_state = RoomStateService()
    room_state.recommendation_enabled = False
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), ['on'])

    assert result == {'status': '开放'}
    assert driver.opened == 1
    assert driver.option_clicks == [True]


@pytest.mark.asyncio
async def test_recommend_rejects_an_unknown_argument_without_touching_the_panel():
    driver = _driver()
    room_state = RoomStateService()
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), ['maybe'])

    assert 'error' in result
    assert '未知参数' in result['error']
    assert driver.open_attempts == 0


@pytest.mark.asyncio
async def test_recommend_propagates_a_manager_error():
    driver = _driver(visible_after_swipes=99, fail_scroll=True)
    room_state = RoomStateService()
    cmd = _command(driver, room_state)

    result = await cmd.do_process(SimpleNamespace(nickname='Console'), ['off'])

    assert result == {'error': '未找到推荐状态设置项'}


@pytest.mark.asyncio
async def test_recommend_does_not_touch_the_panel_when_soul_cannot_be_switched_to():
    driver = _driver()
    room_state = RoomStateService()
    handler = _Handler(driver)
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: False, press_back=lambda: None
    )
    _profile(driver, handler, room_state=room_state)
    cmd = RecommendCommand(_Runtime(handler))

    assert await cmd.do_process(SimpleNamespace(nickname='Console'), []) == {
        'error': 'Failed to switch to Soul app'
    }
    assert driver.open_attempts == 0


# --------------------------------------------------------------------------
# 生产适配器：真实 handler 形状上的映射
# --------------------------------------------------------------------------


class _ProdElement:
    def __init__(self, key, text='', displayed=True, panel=None, finder=None):
        self.key = key
        self.text = text
        self.displayed = displayed
        self.size = {'width': 100, 'height': 40}
        self.location = {'x': 0, 'y': 0}
        self.clicks = 0
        self.panel = panel
        self.finder = finder

    def is_displayed(self):
        return self.displayed

    def click(self):
        self.clicks += 1
        if self.panel is not None and self.finder is not None:
            if self.key == PARTY_SETTING_BUTTON_KEY:
                self.panel['open'] = True
                self.finder.elements[PARTY_SETTING_TITLE_KEY] = _ProdElement(
                    PARTY_SETTING_TITLE_KEY, panel=self.panel, finder=self.finder
                )
            if self.key == PARTY_SETTING_CLOSE_KEY and self.panel.get('close_works', True):
                self.panel['open'] = False
                for key in (PARTY_SETTING_TITLE_KEY, PARTY_SETTING_CLOSE_KEY):
                    self.finder.elements.pop(key, None)


class _ProdFinder:
    def __init__(self, elements):
        self.elements = elements

    def try_find_element(self, key, log=False):
        return self.elements.get(key)

    def wait_for_element(self, key, timeout=10, quiet=False):
        return self.elements.get(key)

    def wait_for_element_clickable(self, key, timeout=10):
        return self.elements.get(key)

    def wait_for_any_element(self, keys, timeout=10):
        for key in keys:
            if key in self.elements:
                return key, self.elements[key]
        return None, None

    def wait_for_element_disappear(self, key, timeout=3.0, poll_frequency=0.1):
        return key not in self.elements


class _ProdGesture:
    def __init__(self, finder, panel):
        self.finder = finder
        self.panel = panel
        self.clicks = []
        self.scrolls = []

    def click_element_at(self, element):
        self.clicks.append(element.key)
        return True

    def swipe_until_element(
        self, element_key, direction='up', max_swipes=10, duration_ms=300
    ):
        self.scrolls.append((element_key, direction, max_swipes, duration_ms))
        return self.finder.elements.get(element_key)

    def scroll_container_until_element(
        self, element_key, container_key, direction='up', max_swipes=10
    ):
        self.scrolls.append((element_key, container_key, direction, max_swipes))
        return element_key, self.finder.elements.get(element_key), []


class _ProdHandler:
    def __init__(self, elements=None, panel=None):
        self.panel = panel if panel is not None else {'open': False}
        elements_dict = dict(elements or {})
        for el in elements_dict.values():
            el.panel = self.panel
        self.element_finder = _ProdFinder(elements_dict)
        for el in elements_dict.values():
            el.finder = self.element_finder
        self.gesture_handler = _ProdGesture(self.element_finder, self.panel)
        self.key_actions = SimpleNamespace(
            press_back=self._press_back, switch_to_app=lambda: True
        )
        self.back_presses = 0
        self.logger = MagicMock()

    def _press_back(self):
        self.back_presses += 1
        self.panel['open'] = False
        for key in (PARTY_SETTING_TITLE_KEY, PARTY_SETTING_CLOSE_KEY):
            self.element_finder.elements.pop(key, None)


@pytest.mark.asyncio
async def test_seat_check_collapses_the_panel_so_recommend_opens_settings_first_try():
    """11:30 真机：座检展开座位面板后未收起，紧接的 /recommend 打不开设置面板。

    fake panel 记录展开态、fake settings driver 在面板展开时拒绝打开；座检自己
    finally 收起面板后，同批 /recommend 立刻能一次打开设置面板。
    """
    from tests.fakes.in_memory_seat_reservation_repository import (
        InMemorySeatReservationRepository,
    )
    from tests.fakes.in_memory_user_repository import InMemoryUserRepository
    from tests.test_seat_use_cases import (
        FakeSeatInvite,
        FakeSeatPanel,
        _desk,
        _empty_reading,
    )
    from ushareiplay.modules.seat.use_cases import SeatService

    class _PanelAwareSettingsDriver(InMemoryPartySettingsDriver):
        def __init__(self, panel):
            super().__init__(status_text=CLOSED_TEXT)
            self.panel = panel
            self.open_attempts_while_expanded = 0

        def open(self):
            if self.panel.expanded:
                self.open_attempts_while_expanded += 1
                return False
            return super().open()

    panel = FakeSeatPanel()
    panel.desks_to_return = [
        _desk(i, _empty_reading(i * 2 + 1), _empty_reading(i * 2 + 2))
        for i in range(6)
    ]
    seat_service = SeatService(
        panel=panel,
        invite_driver=FakeSeatInvite(),
        reservations=InMemorySeatReservationRepository(),
        users=InMemoryUserRepository(),
        room_state=RoomStateService(),
    )

    async def _noop_check(*_args, **_kwargs):
        return None

    seat_service._handle_occupied_seat = _noop_check

    driver = _PanelAwareSettingsDriver(panel)
    profile = _profile(driver, room_state=RoomStateService())

    await seat_service.check_user_specific_seat("Outlier", 5)

    assert panel.expanded is False, "座检结束必须收起它展开的座位面板"

    result = profile.set_recommendation(True)

    assert result == {'success': True, 'recommendation_enabled': True}
    assert driver.open_attempts_while_expanded == 0
    assert driver.opened == 1
    assert driver.close_calls == 1


def test_an_exception_from_the_driver_becomes_a_user_facing_error():
    class _ExplodingDriver(InMemoryPartySettingsDriver):
        def is_open(self):
            raise RuntimeError('appium is gone')

    room_state = RoomStateService()
    profile = _profile(_ExplodingDriver(), room_state=room_state)

    assert profile.set_recommendation(True) == {'error': '设置推荐状态时出错'}


def test_the_settings_port_is_an_abstract_boundary():
    with pytest.raises(TypeError):
        PartySettingsDriverPort()

    assert isinstance(
        InMemoryPartySettingsDriver(), PartySettingsDriverPort
    ), '内存替身必须走真实端口，否则 ABC 的约束形同虚设'


def test_the_production_driver_opens_the_panel_with_the_setting_button():
    btn = _ProdElement(PARTY_SETTING_BUTTON_KEY)
    handler = _ProdHandler(elements={PARTY_SETTING_BUTTON_KEY: btn})
    driver = SoulPartySettingsDriver(handler)

    assert driver.is_open() is False
    assert driver.open() is True
    assert btn.clicks == 1
    assert driver.is_open() is True


def test_the_production_driver_uses_the_scroll_helper_with_the_swipe_limit():
    status = _ProdElement(RECOMMENDATION_STATUS_KEY, text=OPEN_TEXT)
    handler = _ProdHandler()  # 状态项一开始不在屏幕上
    driver = SoulPartySettingsDriver(handler)

    original = handler.gesture_handler.swipe_until_element

    def scroll_and_reveal(element_key, direction='up', max_swipes=10, duration_ms=300):
        original(element_key, direction, max_swipes, duration_ms)
        return status

    handler.gesture_handler.swipe_until_element = scroll_and_reveal

    assert driver.reveal_recommendation_status(max_swipes=3) is True
    assert handler.gesture_handler.scrolls == [
        (RECOMMENDATION_STATUS_KEY, 'up', 3, 800)
    ]


def test_the_production_driver_does_not_scroll_when_the_status_is_visible():
    status = _ProdElement(RECOMMENDATION_STATUS_KEY, text=OPEN_TEXT)
    handler = _ProdHandler(elements={RECOMMENDATION_STATUS_KEY: status})
    driver = SoulPartySettingsDriver(handler)

    assert driver.reveal_recommendation_status() is True
    assert handler.gesture_handler.scrolls == []


def test_the_production_driver_closes_with_ivclose():
    close_btn = _ProdElement(PARTY_SETTING_CLOSE_KEY)
    handler = _ProdHandler(
        elements={
            PARTY_SETTING_TITLE_KEY: _ProdElement(PARTY_SETTING_TITLE_KEY),
            PARTY_SETTING_CLOSE_KEY: close_btn,
        }
    )
    handler.panel['open'] = True
    driver = SoulPartySettingsDriver(handler)

    driver.close()

    assert close_btn.clicks == 1
    assert handler.back_presses == 0
    assert driver.is_open() is False


def test_the_production_driver_falls_back_to_back_when_ivclose_does_not_close():
    handler = _ProdHandler(
        elements={
            PARTY_SETTING_TITLE_KEY: _ProdElement(PARTY_SETTING_TITLE_KEY),
            PARTY_SETTING_CLOSE_KEY: _ProdElement(PARTY_SETTING_CLOSE_KEY),
        }
    )
    handler.panel['open'] = True
    handler.panel['close_works'] = False
    driver = SoulPartySettingsDriver(handler)

    driver.close()

    assert handler.back_presses == 1, 'ivClose 关不掉时按一次返回兜底'
    assert driver.is_open() is False


def test_the_production_driver_maps_the_target_state_to_the_option_key():
    option_open = _ProdElement(RECOMMENDATION_OPTION_KEYS[True])
    option_close = _ProdElement(RECOMMENDATION_OPTION_KEYS[False])
    handler = _ProdHandler(
        elements={
            RECOMMENDATION_OPTION_KEYS[True]: option_open,
            RECOMMENDATION_OPTION_KEYS[False]: option_close,
        }
    )
    driver = SoulPartySettingsDriver(handler)

    assert driver.click_recommendation_option(True) is True
    assert option_open.clicks == 1
    assert driver.click_recommendation_option(False) is True
    assert option_close.clicks == 1


def test_the_production_driver_reports_a_missing_option_as_false():
    driver = SoulPartySettingsDriver(_ProdHandler())

    assert driver.click_recommendation_option(True) is False


def test_the_production_driver_fails_when_handler_missing():
    """handler 缺失时应直接报错（fail-fast），严禁过度防御静默吞异常。"""
    driver = SoulPartySettingsDriver(None)

    with pytest.raises(AttributeError):
        driver.is_open()
