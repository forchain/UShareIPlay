import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from ushareiplay.adapters.outbound.appium.soul.party_driver import SoulPartyDriver
from ushareiplay.modules.shared.message_info import MessageInfo
from ushareiplay.modules.room import PartyService, RoomStateService
from ushareiplay.modules.shared.config import ConfigSectionView


class _PartyHarness:
    def __init__(self, room_state=None):
        self._handler = None
        self._logger = None
        self._message_dispatch = None
        self.room_state = room_state or RoomStateService()

    def _service(self):
        return PartyService(
            driver=SoulPartyDriver(self._handler),
            room_state=self.room_state,
            config=self._handler.config,
            messenger=self._message_dispatch,
            on_sync_profile=self._handler.controller.room_profile_manager.ensure_synced_on_return,
            logger=self._logger or self._handler.logger,
        )

    async def invite_user(self, message_info, party_id):
        return await self._service().invite_user(message_info.nickname, party_id)

    async def join_party(self):
        return await self._service().join_party()

    def _restore_current_party(self):
        return SoulPartyDriver(self._handler).restore_current_party()

    def _navigate_back_to_hall_entry(self, max_attempts=5):
        return SoulPartyDriver(self._handler)._navigate_back_to_hall_entry(max_attempts=max_attempts)


class _Logger:
    def info(self, *_args, **_kwargs):
        pass

    def warning(self, *_args, **_kwargs):
        pass

    def debug(self, *_args, **_kwargs):
        pass

    def error(self, *_args, **_kwargs):
        pass


class _Element:
    def __init__(self, name="", text=""):
        self.name = name
        self.text = text
        self.clicked = False
        self.keys = []

    def click(self):
        self.clicked = True

    def send_keys(self, value):
        self.text = value
        self.keys.append(value)


class _MockHandler:
    def __init__(self, elements=None, config=None):
        self.config = ConfigSectionView("soul", config or {})
        self.logger = _Logger()
        self.elements = elements or {}
        self.child_elements = {}
        self.party_id = None
        self.grabbed_mic = False
        self.current_screen = 'room'  # 'room', 'more_menu', 'hall', 'search'
        self.controller = SimpleNamespace(
            room_profile_manager=SimpleNamespace(
                ensure_synced_on_return=lambda: None
            )
        )

    def try_find_element(self, key, log=True):
        if self.current_screen == 'room' and key in ('party_hall', 'search_entry', 'parties_search'):
            return None
        if self.current_screen == 'more_menu' and key in ('search_entry', 'parties_search'):
            return None
        return self.elements.get(key)

    def wait_for_element(self, key, timeout=None, **kwargs):
        return self.elements.get(key)

    def wait_for_element_clickable(self, key, timeout=None, **kwargs):
        return self.elements.get(key)

    def wait_for_any_element(self, keys, timeout=None, quiet=False):
        for k in keys:
            if k in self.elements and self.elements[k] is not None:
                return k, self.elements[k]
        return None, None

    def find_child_element(self, parent, key):
        return self.child_elements.get((parent, key))

    def grab_mic_and_confirm(self):
        self.grabbed_mic = True

    def switch_to_app(self, app_name=None):
        return True

    @property
    def element_finder(self):
        return self

    @property
    def key_actions(self):
        return self


@pytest.mark.asyncio
async def test_invite_user_target_party_not_found_does_not_close_current_room():
    """
    当目标房间未开启/搜索不到时：
    1. 不得点击 exit_room_btn 或 end_party 关闭当前房间
    2. 必须点击 floating_entry 安全返回原房间
    3. 返回包含 error 的字典
    """
    manager = _PartyHarness()

    more_menu = _Element("more_menu")
    party_hall = _Element("party_hall")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    parties_search = _Element("parties_search")
    floating_entry = _Element("floating_entry")
    exit_room_btn = _Element("exit_room_btn")
    end_party = _Element("end_party")

    handler = _MockHandler(elements={
        "more_menu": more_menu,
        "party_hall": party_hall,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "parties_search": parties_search,
        "floating_entry": floating_entry,
        "exit_room_btn": exit_room_btn,
        "end_party": end_party,
    })
    # Target party element is NOT found under parties_search
    handler.child_elements = {}

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room 999999")
    result = await manager.invite_user(msg, "999999")

    assert 'error' in result
    assert "999999" in result['error'] or result.get('party_id') == "999999"
    # Current room MUST NOT be closed!
    assert exit_room_btn.clicked is False
    assert end_party.clicked is False
    # Must navigate to hall, search target, and return via floating window
    assert more_menu.clicked is True
    assert party_hall.clicked is True
    assert search_entry.clicked is True
    assert "999999" in search_box.keys
    assert search_button.clicked is True
    assert floating_entry.clicked is True


@pytest.mark.asyncio
async def test_invite_user_with_minimize_room_button_found_and_switches():
    """
    当存在 minimize_room (ivChatZoomIn) 按钮时：
    1. 点击 minimize_room 最小化房间
    2. 进入搜索查找目标房间
    3. 找到目标房间并切换进入
    """
    manager = _PartyHarness()

    minimize_room = _Element("minimize_room")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    parties_search = _Element("parties_search")
    party_item = _Element("party_id")

    handler = _MockHandler(elements={
        "minimize_room": minimize_room,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "parties_search": parties_search,
    })
    handler.child_elements = {
        (parties_search, 'party_id'): party_item
    }

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room 555555")
    result = await manager.invite_user(msg, "555555")

    assert 'error' not in result
    assert result['party_id'] == "555555"
    assert minimize_room.clicked is True
    assert search_entry.clicked is True
    assert party_item.clicked is True
    assert handler.grabbed_mic is True
    assert handler.party_id == "555555"


@pytest.mark.asyncio
async def test_invite_user_target_party_closed_card_with_no_party_online_restores_room():
    """
    针对用户上报的具体线上场景：
    搜索 FM13515566 时，页面显示了 room_card（提示“派对已结束~”），但 party_online 不存在。
    此时系统必须判定为派对未开启，安全点击 floating_entry 返回原房间，并返回错误提示。
    """
    manager = _PartyHarness()

    minimize_room = _Element("minimize_room")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    room_card = _Element("room_card", text="派对已结束~")
    floating_entry = _Element("floating_entry")

    handler = _MockHandler(elements={
        "minimize_room": minimize_room,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "room_card": room_card,
        # party_online is None because party is closed
        "party_online": None,
        "floating_entry": floating_entry,
    })

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Outlier", content=":room FM13515566")
    result = await manager.invite_user(msg, "FM13515566")

    assert 'error' in result
    assert result['party_id'] == 'FM13515566'
    assert room_card.clicked is False
    assert floating_entry.clicked is True


@pytest.mark.asyncio
async def test_invite_user_closes_current_party_before_entering_target():
    """
    当当前账号是房主正在开房时：
    1. 最小化房间去搜索目标房间
    2. 确认目标房间在线开启 (party_online 存在)
    3. 返回原房间并结束当前房间 (end_party)
    4. 再次搜索并进入目标房间
    """
    manager = _PartyHarness()

    minimize_room = _Element("minimize_room")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    room_card = _Element("room_card")
    party_online = _Element("party_online")
    floating_entry = _Element("floating_entry")
    exit_room_btn = _Element("exit_room_btn")
    confirm_end = _Element("confirm_end")

    handler = _MockHandler(elements={
        "minimize_room": minimize_room,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "room_card": room_card,
        "party_online": party_online,
        "floating_entry": floating_entry,
        "exit_room_btn": exit_room_btn,
        "confirm_end": confirm_end,
    })

    manager._handler = handler
    manager._logger = handler.logger
    manager._message_dispatch = type('_MockDispatch', (), {'send_screen_message': lambda self, *args, **kwargs: None})()

    msg = MessageInfo(nickname="Outlier", content=":room FM18633292")
    result = await manager.invite_user(msg, "FM18633292")

    assert 'error' not in result
    assert result['party_id'] == "FM18633292"
    assert floating_entry.clicked is True
    assert exit_room_btn.clicked is True
    assert confirm_end.clicked is True
    assert room_card.clicked is True
    assert handler.party_id == "FM18633292"





@pytest.mark.asyncio
async def test_invite_user_target_party_open_switches_successfully():
    """
    当目标房间确认开启时：
    1. 搜索并找到目标房间
    2. 点击进入目标房间
    3. 自动抢麦并更新 party_id
    4. 返回成功信息
    """
    manager = _PartyHarness()

    more_menu = _Element("more_menu")
    party_hall = _Element("party_hall")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    parties_search = _Element("parties_search")
    party_item = _Element("party_id")

    handler = _MockHandler(elements={
        "more_menu": more_menu,
        "party_hall": party_hall,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "parties_search": parties_search,
    })
    handler.child_elements = {
        (parties_search, 'party_id'): party_item
    }

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Bob", content=":room 123456")
    result = await manager.invite_user(msg, "123456")

    assert 'error' not in result
    assert result['party_id'] == "123456"
    assert result['user'] == "Bob"
    assert party_item.clicked is True
    assert handler.grabbed_mic is True
    assert handler.party_id == "123456"


@pytest.mark.asyncio
async def test_invite_user_target_party_with_switch_confirmation_dialog():
    """
    当进入目标房间时弹出解散/退出当前房间确认弹窗时，应自动点击确认
    """
    manager = _PartyHarness()

    more_menu = _Element("more_menu")
    party_hall = _Element("party_hall")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    parties_search = _Element("parties_search")
    party_item = _Element("party_id")
    confirm_end = _Element("confirm_end")

    handler = _MockHandler(elements={
        "more_menu": more_menu,
        "party_hall": party_hall,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "parties_search": parties_search,
        "confirm_end": confirm_end,
    })
    handler.child_elements = {
        (parties_search, 'party_id'): party_item
    }

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Carol", content=":room 888888")
    result = await manager.invite_user(msg, "888888")

    assert 'error' not in result
    assert result['party_id'] == "888888"
    assert party_item.clicked is True
    assert confirm_end.clicked is True
    assert handler.grabbed_mic is True
    assert handler.party_id == "888888"


@pytest.mark.asyncio
async def test_restore_current_party_fallback_with_search_back():
    """
    若悬浮窗在搜索页未直接找到，通过 search_back 后再找到并点击
    """
    manager = _PartyHarness()

    search_back = _Element("search_back")
    floating_entry = _Element("floating_entry")

    class _FallbackHandler(_MockHandler):
        def __init__(self):
            super().__init__()
            self.backed = False

        def try_find_element(self, key, log=True):
            if key == 'search_back':
                return search_back
            return None

        def wait_for_any_element(self, keys, timeout=None):
            if self.backed and 'floating_entry' in keys:
                return 'floating_entry', floating_entry
            return None, None

    handler = _FallbackHandler()
    search_back.click = lambda: setattr(handler, 'backed', True)
    manager._handler = handler
    manager._logger = handler.logger

    restored = manager._restore_current_party()
    assert restored is True
    assert floating_entry.clicked is True


@pytest.mark.asyncio
async def test_restore_current_party_fallback_with_press_back():
    """
    若 search_back 亦不存在，使用 key_actions.press_back 兜底
    """
    manager = _PartyHarness()

    floating_entry = _Element("floating_entry")

    class _PressBackHandler(_MockHandler):
        def __init__(self):
            super().__init__()
            self.press_backed = False

        def try_find_element(self, key, log=True):
            return None

        def press_back(self):
            self.press_backed = True

        def wait_for_any_element(self, keys, timeout=None):
            if self.press_backed and 'floating_entry' in keys:
                return 'floating_entry', floating_entry
            return None, None

    handler = _PressBackHandler()
    manager._handler = handler
    manager._logger = handler.logger

    restored = manager._restore_current_party()
    assert restored is True
    assert handler.press_backed is True
    assert floating_entry.clicked is True


@pytest.mark.asyncio
async def test_invite_user_missing_search_box_error():
    manager = _PartyHarness()

    more_menu = _Element("more_menu")
    party_hall = _Element("party_hall")
    search_entry = _Element("search_entry")
    floating_entry = _Element("floating_entry")

    handler = _MockHandler(elements={
        "more_menu": more_menu,
        "party_hall": party_hall,
        "search_entry": search_entry,
        "search_box": None,  # Missing search box
        "floating_entry": floating_entry,
    })

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room 123456")
    result = await manager.invite_user(msg, "123456")

    assert 'error' in result
    assert result['party_id'] == '123456'
    assert floating_entry.clicked is True


@pytest.mark.asyncio
async def test_navigate_back_to_hall_entry_via_back_loop_to_planet_tab():
    """
    测试当最小化后处于子页面时，不断点击返回直到出现 planet_tab，随后进入 party_hall_entry
    """
    manager = _PartyHarness()

    item_left_back = _Element("item_left_back")
    planet_tab = _Element("planet_tab")
    party_hall_entry = _Element("party_hall_entry")
    search_entry = _Element("search_entry")

    class _DeepScreenHandler(_MockHandler):
        def __init__(self):
            super().__init__()
            self.back_clicks = 0

        def try_find_element(self, key, log=True):
            if key == 'search_entry':
                return None
            if key == 'party_hall_entry':
                return party_hall_entry if planet_tab.clicked else None
            if key == 'planet_tab':
                return planet_tab if self.back_clicks >= 2 else None
            return None

        def wait_for_element_clickable(self, key):
            if key == 'party_hall_entry':
                return party_hall_entry
            if key == 'search_entry':
                return search_entry
            return None

        def wait_for_any_element(self, keys, timeout=None):
            if self.back_clicks < 2 and 'item_left_back' in keys:
                return 'item_left_back', item_left_back
            return None, None

    handler = _DeepScreenHandler()

    def _on_back_click():
        item_left_back.clicked = True
        handler.back_clicks += 1

    item_left_back.click = _on_back_click

    manager._handler = handler
    manager._logger = handler.logger

    res = manager._navigate_back_to_hall_entry(max_attempts=5)
    assert res is True
    assert handler.back_clicks == 2
    assert planet_tab.clicked is True
    assert party_hall_entry.clicked is True


@pytest.mark.asyncio
async def test_navigate_back_to_hall_entry_via_party_hall_entry_directly():
    """
    测试直接在主界面检测到 party_hall_entry 并成功进入大厅
    """
    manager = _PartyHarness()

    party_hall_entry = _Element("party_hall_entry")
    search_entry = _Element("search_entry")

    class _DirectEntryHandler(_MockHandler):
        def __init__(self):
            super().__init__()
            self.entry_clicked = False

        def try_find_element(self, key, log=True):
            if key == 'party_hall_entry':
                return party_hall_entry
            if key == 'search_entry':
                return search_entry if self.entry_clicked else None
            return None

        def wait_for_element_clickable(self, key):
            if key == 'search_entry':
                return search_entry if self.entry_clicked else None
            return None

    handler = _DirectEntryHandler()

    def _on_entry_click():
        party_hall_entry.clicked = True
        handler.entry_clicked = True

    party_hall_entry.click = _on_entry_click

    manager._handler = handler
    manager._logger = handler.logger

    res = manager._navigate_back_to_hall_entry(max_attempts=3)
    assert res is True
    assert party_hall_entry.clicked is True


@pytest.mark.asyncio
async def test_join_party_recreates_room_after_guest_room_closed():
    """
    当他人房间关闭后，机器人回到首页（planet_tab）：
    1. join_party 应清空旧客房状态
    2. 进入派对大厅并搜索 default_party_id
    3. 若 default_party_id 不在线，则自动创建新房间
    """
    room_state = RoomStateService()
    room_state._logger = type('_L', (), {'info': lambda s, *a: None})()
    room_state.is_guest_room = True
    room_state.room_id = "FM18633292"

    manager = _PartyHarness(room_state=room_state)

    planet_tab = _Element("planet_tab")
    party_hall_entry = _Element("party_hall_entry")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    search_back = _Element("search_back")
    create_party_entry = _Element("create_party_entry")
    new_party_entry = _Element("new_party_entry")
    create_party_button = _Element("create_party_button")

    handler = _MockHandler(elements={
        "planet_tab": planet_tab,
        "party_hall_entry": party_hall_entry,
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "search_back": search_back,
        "create_party_entry": create_party_entry,
        "new_party_entry": new_party_entry,
        "create_party_button": create_party_button,
    })
    handler.config.data["default_party_id"] = "FM13515566"
    handler.config.data["change_party_type"] = False
    handler.config.data["create_party_recommendation"] = True

    # 模拟 controller
    class _MockController:
        def __init__(self):
            self.room_profile_manager = type(
                '_MockRPM',
                (),
                {
                    'ensure_synced_on_return': lambda _self: None,
                    'set_default_notice': AsyncMock(return_value={'success': True}),
                },
            )()
            self.seat_service = type('_MockSM', (), {'find_owner_seat': AsyncMock(return_value={'success': True})})()
            self.post_party_create_automation = None

    handler.controller = _MockController()

    manager._handler = handler
    manager._logger = handler.logger

    res = await manager.join_party()
    assert res is True
    assert planet_tab.clicked is True
    assert party_hall_entry.clicked is True
    assert search_entry.clicked is True
    assert search_box.text == "FM13515566"
    assert search_button.clicked is True
    assert search_back.clicked is True
    assert create_party_entry.clicked is True
    assert new_party_entry.clicked is True
    assert create_party_button.clicked is True
    assert room_state.is_guest_room is False


@pytest.mark.asyncio
async def test_join_party_prioritizes_party_back_when_dialog_appears():
    """
    点击进入派对大厅后，如果直接弹出返回房间的窗口 (party_back / cn.soulapp.android:id/tv_look)，
    应当优先点击返回房间，恢复房间状态。
    """
    room_state = RoomStateService()
    room_state._logger = type('_L', (), {'info': lambda s, *a: None})()

    manager = _PartyHarness(room_state=room_state)

    planet_tab = _Element("planet_tab")
    party_hall_entry = _Element("party_hall_entry")
    party_back = _Element("party_back")
    search_entry = _Element("search_entry")

    handler = _MockHandler(elements={
        "planet_tab": planet_tab,
        "party_hall_entry": party_hall_entry,
        "search_entry": search_entry,
    })

    # party_back appears only AFTER clicking party_hall_entry
    def on_hall_click():
        party_hall_entry.clicked = True
        handler.elements["party_back"] = party_back

    party_hall_entry.click = on_hall_click

    manager._handler = handler
    manager._logger = handler.logger

    res = await manager.join_party()
    assert res is True
    assert planet_tab.clicked is True
    assert party_hall_entry.clicked is True
    assert party_back.clicked is True
    assert search_entry.clicked is False


@pytest.mark.asyncio
async def test_join_party_when_party_back_already_visible():
    """
    如果进入 join_party 时屏幕上已经有返回房间弹窗，应当直接优先点击返回。
    """
    manager = _PartyHarness()

    party_back = _Element("party_back")
    handler = _MockHandler(elements={
        "party_back": party_back,
    })

    manager._handler = handler
    manager._logger = handler.logger

    res = await manager.join_party()
    assert res is True
    assert party_back.clicked is True


@pytest.mark.asyncio
async def test_join_party_recovers_from_stale_element_on_party_back():
    """
    当点击 party_back 时抛出 StaleElementReferenceException（例如窗口正在动画过渡），
    应当通过 wait_for_element_clickable 重新定位并完成点击，而不是报错中断。
    """
    from selenium.common.exceptions import StaleElementReferenceException
    manager = _PartyHarness()

    planet_tab = _Element("planet_tab")
    party_hall_entry = _Element("party_hall_entry")
    stale_party_back = _Element("party_back_stale")
    fresh_party_back = _Element("party_back_fresh")

    def stale_click():
        raise StaleElementReferenceException("androidx.test.uiautomator.StaleObjectException")

    stale_party_back.click = stale_click

    handler = _MockHandler(elements={
        "planet_tab": planet_tab,
        "party_hall_entry": party_hall_entry,
    })

    def on_hall_click():
        party_hall_entry.clicked = True
        handler.elements["party_back"] = stale_party_back

    party_hall_entry.click = on_hall_click

    # 当重试调用 wait_for_element_clickable('party_back') 时，返回 fresh_party_back
    def mock_wait_for_clickable(key, timeout=None):
        if key == "party_back":
            return fresh_party_back
        return handler.elements.get(key)

    handler.wait_for_element_clickable = mock_wait_for_clickable

    manager._handler = handler
    manager._logger = handler.logger

    res = await manager.join_party()
    assert res is True
    assert planet_tab.clicked is True
    assert party_hall_entry.clicked is True
    assert fresh_party_back.clicked is True


class _TabElement(_Element):
    """点击「派对」标签后，搜索结果才切到派对列表。"""

    def __init__(self, handler):
        super().__init__('party_search_tab')
        self._handler = handler

    def click(self):
        super().click()
        self._handler.tab_clicked = True


class _PartySearchTabHandler(_MockHandler):
    """Soul 搜索结果默认停在「全部」标签：派对卡片只有切到「派对」标签后才可见。"""

    CARD_KEYS = ('room_card', 'party_online', 'parties_search')

    def __init__(self, elements=None, tab_available=True, card_visible_without_tab=False):
        super().__init__(elements=elements)
        self.tab_available = tab_available
        self.card_visible_without_tab = card_visible_without_tab
        self.tab_clicked = False
        if tab_available:
            self.elements['party_search_tab'] = _TabElement(self)

    @property
    def card_visible(self):
        return self.tab_clicked or self.card_visible_without_tab

    def try_find_element(self, key, log=True):
        if key in self.CARD_KEYS and not self.card_visible:
            return None
        return super().try_find_element(key, log=log)

    def wait_for_element(self, key, timeout=None, **kwargs):
        if key in self.CARD_KEYS and not self.card_visible:
            return None
        return super().wait_for_element(key, timeout=timeout, **kwargs)

    def wait_for_any_element(self, keys, timeout=None, quiet=False):
        if not self.card_visible and any(k in self.CARD_KEYS for k in keys):
            return None, None
        return super().wait_for_any_element(keys, timeout=timeout, quiet=quiet)


@pytest.mark.asyncio
async def test_invite_user_switches_to_party_tab_before_checking_online():
    """
    线上场景：Soul 搜索结果默认停在「全部」标签，只有切到「派对」标签才出现派对卡片。
    不切标签就会把在线派对误判成「已关闭」。
    """
    manager = _PartyHarness()

    search_entry = _Element("search_entry")
    search_box = _Element("search_box")
    search_button = _Element("search_button")
    room_card = _Element("room_card")
    party_online = _Element("party_online")
    floating_entry = _Element("floating_entry")
    exit_room_btn = _Element("exit_room_btn")
    confirm_end = _Element("confirm_end")

    handler = _PartySearchTabHandler(elements={
        "minimize_room": _Element("minimize_room"),
        "search_entry": search_entry,
        "search_box": search_box,
        "search_button": search_button,
        "room_card": room_card,
        "party_online": party_online,
        "floating_entry": floating_entry,
        "exit_room_btn": exit_room_btn,
        "confirm_end": confirm_end,
    })

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room FM16319751")
    result = await manager.invite_user(msg, "FM16319751")

    assert 'error' not in result
    assert result['party_id'] == "FM16319751"
    assert handler.tab_clicked is True
    assert room_card.clicked is True
    assert handler.grabbed_mic is True


@pytest.mark.asyncio
async def test_invite_user_missing_party_tab_reports_unverified_not_closed():
    """找不到「派对」标签时不能谎报「派对已关闭」，必须说明无法确认。"""
    manager = _PartyHarness()

    handler = _PartySearchTabHandler(
        elements={
            "minimize_room": _Element("minimize_room"),
            "search_entry": _Element("search_entry"),
            "search_box": _Element("search_box"),
            "search_button": _Element("search_button"),
            "floating_entry": _Element("floating_entry"),
        },
        tab_available=False,
    )

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room FM16319751")
    result = await manager.invite_user(msg, "FM16319751")

    assert 'error' in result
    assert 'closed or not found' not in result['error']
    assert '「派对」标签' in result['error']
    assert result['party_id'] == 'FM16319751'


@pytest.mark.asyncio
async def test_invite_user_finds_party_card_without_party_tab():
    """没有标签栏但当前页已有派对卡片时，不应误判失败。"""
    manager = _PartyHarness()

    room_card = _Element("room_card")
    party_online = _Element("party_online")

    handler = _PartySearchTabHandler(
        elements={
            "minimize_room": _Element("minimize_room"),
            "search_entry": _Element("search_entry"),
            "search_box": _Element("search_box"),
            "search_button": _Element("search_button"),
            "room_card": room_card,
            "party_online": party_online,
            "floating_entry": _Element("floating_entry"),
            "exit_room_btn": _Element("exit_room_btn"),
            "confirm_end": _Element("confirm_end"),
        },
        tab_available=False,
        card_visible_without_tab=True,
    )

    manager._handler = handler
    manager._logger = handler.logger

    msg = MessageInfo(nickname="Alice", content=":room FM16319751")
    result = await manager.invite_user(msg, "FM16319751")

    assert 'error' not in result
    assert result['party_id'] == "FM16319751"
    assert room_card.clicked is True
    assert handler.tab_clicked is False






