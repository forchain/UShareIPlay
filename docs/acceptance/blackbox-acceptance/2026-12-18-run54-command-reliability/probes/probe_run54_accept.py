"""run54 独立黑盒验收探针（A1/A2/A3）。

只按巡检 §7.2 的验收契约从公开端口/用例入口驱动候选构建，不复用 run54-fix
节点写入的测试用例。每个探针在修复前（main = 4431bf1）应失败、修复后应通过。
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.outbound.appium.qq_music.music_manager import MusicManager
from ushareiplay.adapters.outbound.appium.qq_music.qq_music_ui_driver import QQMusicUIDriver
from ushareiplay.adapters.outbound.appium.soul.online_drawer_driver import (
    SoulOnlineDrawerDriver,
)
from ushareiplay.modules.playback.domain import PlaybackMode, PlaybackRequest
from ushareiplay.modules.room.domain import AlreadyRoomAdmin, RoomAdmins
from ushareiplay.modules.room.ports import (
    ADMIN_LABEL_DISMISS,
    RECOMMENDATION_STATUS_KEY,
)
from ushareiplay.modules.room.room_profile import RoomProfileManager
from ushareiplay.modules.room.use_cases import ManageAdmin, OnlineDrawer, RoomStateService
from ushareiplay.modules.seat.domain import DeskSnapshot, Reading
from ushareiplay.modules.seat.use_cases import SeatService
from ushareiplay.modules.shared.config import ConfigView
from tests.fakes.in_memory_online_drawer_driver import InMemoryOnlineDrawerDriver
from tests.fakes.in_memory_party_settings_driver import (
    CLOSED_TEXT,
    InMemoryPartySettingsDriver,
)
from tests.fakes.in_memory_seat_reservation_repository import (
    InMemorySeatReservationRepository,
)
from tests.fakes.in_memory_user_repository import InMemoryUserRepository
from tests.test_seat_use_cases import FakeSeatInvite, FakeSeatPanel


# ---------------------------------------------------------------------------
# A1 — 已是房管账号同批 /admin + /seat
# ---------------------------------------------------------------------------


class _Element:
    def __init__(self, text="", displayed=True):
        self.text = text
        self.displayed = displayed

    def is_displayed(self):
        return self.displayed


class _Finder:
    def __init__(self, screen):
        self.screen = screen
        self.lookups = []

    def try_find_element(self, key, log=False, clickable=False):
        self.lookups.append(key)
        return self.screen.get(key)

    def wait_for_element_clickable(self, key, timeout=10):
        self.lookups.append(key)
        return self.screen.get(key)

    def wait_for_element_disappear(self, key, timeout=10, poll_frequency=None):
        self.screen.pop(key, None)
        return True


class _Gesture:
    def __init__(self):
        self.clicks = []

    def click_element_at(self, element, x_ratio=0.5, y_ratio=0.5, x_offset=0, y_offset=0):
        self.clicks.append(element)
        return True


class _NoBack:
    def press_back(self):
        raise AssertionError("blind back is forbidden")


async def test_a1_profile_card_falls_back_to_in_page_close_key_without_blind_back():
    """共用 ivClose 两键缺失、只有页内 close_button_1 时仍收起卡片并返回 True。"""
    close_btn = _Element()
    finder = _Finder({"sender_nickname": _Element("小明"), "close_button_1": close_btn})
    gesture = _Gesture()
    handler = SimpleNamespace(
        logger=None,
        element_finder=finder,
        gesture_handler=gesture,
        key_actions=_NoBack(),
    )
    driver = SoulOnlineDrawerDriver(handler)

    assert await driver.dismiss_profile_card() is True
    assert gesture.clicks == [close_btn]
    assert "sender_nickname" not in finder.screen
    assert "close_button_1" in finder.lookups


async def test_a1_close_profile_card_retries_while_holding_the_ui_lock():
    """首次收不掉在同一把 UI 锁内重试一次，卡片收走才返回 True 并释放锁。"""
    lock = asyncio.Lock()
    reasons = []

    from contextlib import asynccontextmanager

    class _Controller:
        @asynccontextmanager
        async def ui_session(self, reason=""):
            reasons.append(reason)
            async with lock:
                yield

    class _FlakyDriver:
        def __init__(self):
            self.attempts = []
            self.card_open = True

        async def dismiss_profile_card(self):
            self.attempts.append(lock.locked())
            if len(self.attempts) == 1:
                return False
            self.card_open = False
            return True

    controller = _Controller()
    driver = _FlakyDriver()
    drawer = OnlineDrawer(drawer=driver, ui_session=controller.ui_session)

    assert await drawer.close_profile_card() is True
    assert driver.attempts == [True, True]
    assert driver.card_open is False
    assert lock.locked() is False


async def test_a1_already_admin_closes_card_and_drawer_before_releasing_next_command():
    """已是房管抛 AlreadyRoomAdmin 后，资料卡/抽屉已收起，下一批命令不再踩浮层。"""
    journal = []

    class _FirstSharedCloseMisses(InMemoryOnlineDrawerDriver):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.dismiss_attempts = 0

        async def dismiss_profile_card(self):
            self.dismiss_attempts += 1
            if self.dismiss_attempts == 1:
                journal.append("card:dismiss:shared-keys-missing")
                return False
            return await super().dismiss_profile_card()

    driver = _FirstSharedCloseMisses(
        members=["小明"],
        admin_invite_label=ADMIN_LABEL_DISMISS,
        journal=journal,
    )
    admins = RoomAdmins()
    manager = ManageAdmin(drawer=OnlineDrawer(drawer=driver), admins=admins)

    with pytest.raises(AlreadyRoomAdmin):
        await manager.manage_admin(enable=True, target_nickname="小明")

    assert driver.dismiss_attempts == 2
    assert admins.is_admin("小明")
    assert driver.card_open is False
    assert driver.drawer_open is False
    assert not any("back" in event for event in journal)


# ---------------------------------------------------------------------------
# A2 — 有预约座位用户座检后立刻 /recommend
# ---------------------------------------------------------------------------


def _desk_snapshot(index):
    empty = Reading(
        occupied=False,
        is_empty=True,
        label="",
        has_state=False,
        has_default=True,
        has_rank=False,
        avatar_images=1,
    )
    return DeskSnapshot(
        desk_id=f"desk-{index}",
        bounds={"x": 28, "y": 566, "width": 309, "height": 207},
        displayed=True,
        left=empty,
        right=empty,
        left_has_seat=True,
        right_has_seat=True,
        interactable=True,
    )


class _StatusFinder:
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
        return getattr(element, "text", "")


async def test_a2_seat_check_collapses_panel_and_recommend_opens_settings_once():
    """座检结束必须收起面板；随后 /recommend 一次打开设置面板并成功。"""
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
    panel.desks_to_return = [_desk_snapshot(i) for i in range(6)]
    service = SeatService(
        panel=panel,
        invite_driver=FakeSeatInvite(),
        reservations=InMemorySeatReservationRepository(),
        users=InMemoryUserRepository(),
        room_state=RoomStateService(),
    )

    await service.check_user_specific_seat("Tester", 9)

    assert panel.expanded is False, "座检退出后座位面板必须已收起"

    driver = _PanelAwareSettingsDriver(panel)
    finder = _StatusFinder(driver)
    handler = SimpleNamespace(
        logger=MagicMock(),
        key_actions=SimpleNamespace(switch_to_app=lambda: True, press_back=lambda: None),
        element_finder=finder,
        config={"elements": {"party_setting_button": "partySettingBtn"}},
    )

    class _Surface:
        def switch_to_app(self):
            return True

        def read_room_title(self):
            return None

        def read_notice_text(self):
            return ""

        def read_row_text(self, key, *, wait=False):
            element = finder.try_find_element(key, log=False)
            return getattr(element, "text", "") if element else ""

    profile = RoomProfileManager(
        handler=handler,
        settings_driver=driver,
        room_state=RoomStateService(),
        surface=_Surface(),
    )

    result = profile.set_recommendation(True)

    assert result == {"success": True, "recommendation_enabled": True}
    assert driver.open_attempts_while_expanded == 0
    assert driver.opened == 1
    assert driver.close_calls == 1


# ---------------------------------------------------------------------------
# A3 — /radio radar（含慢渲染）
# ---------------------------------------------------------------------------


class _RadioElement:
    def __init__(self, key, text="", actions=None):
        self.key = key
        self._text = text
        self._actions = actions if actions is not None else []
        self.clicks = 0

    @property
    def text(self):
        return self._text

    def click(self):
        self.clicks += 1
        self._actions.append(f"click:{self.key}")


class _VirtualClockFinder:
    """按虚拟时钟决定雷达页元素何时渲染的 finder。"""

    def __init__(self, elements, actions, ready_at):
        self.elements = elements
        self.actions = actions
        self.ready_at = dict(ready_at)
        self.now = 0.0

    def _visible(self, key):
        if key not in self.elements:
            return None
        if self.ready_at.get(key, 0.0) <= self.now:
            return self.elements[key]
        return None

    def try_find_element(self, key, log=True):
        self.actions.append(f"try_find:{key}")
        return self._visible(key)

    def _wait(self, keys, timeout):
        budget = 10 if timeout is None else timeout
        deadline = self.now + budget
        ready = sorted(
            (self.ready_at.get(key, 0.0), key)
            for key in keys
            if key in self.elements
        )
        if ready and ready[0][0] <= deadline:
            self.now = max(self.now, ready[0][0])
            return ready[0][1], self.elements[ready[0][1]]
        self.now = deadline
        return "not_found", None

    def wait_for_element_clickable(self, key, timeout=None):
        self.actions.append(f"wait_clickable:{key}")
        return self._wait([key], timeout)[1]

    def wait_for_element(self, key, timeout=None, quiet=False):
        self.actions.append(f"wait:{key}")
        return self._wait([key], timeout)[1]

    def wait_for_any_element(self, keys, timeout=None, quiet=False):
        self.actions.append(f"wait_any:{'/'.join(keys)}")
        return self._wait(keys, timeout)


class _RadioHandler:
    def __init__(self, finder, actions, queue="正在播出 - 歌手甲"):
        self.logger = MagicMock()
        self.element_finder = finder
        self._actions = actions
        self._queue = queue
        self.key_actions = SimpleNamespace(switch_to_app=self._switch)
        self.gesture_handler = SimpleNamespace(scroll_container_until_element=lambda *a, **k: (True, None, None))

    def _switch(self):
        self._actions.append("switch:qq")
        return True

    def navigate_to_home(self):
        self._actions.append("home")
        return True

    def get_playlist_info(self):
        self._actions.append("queue")
        return {"playlist": self._queue} if self._queue else {"error": "queue unavailable"}


class _ReleaseLookup:
    def get_release_date(self, _query):
        return None


def _radar_driver(ready_at):
    actions = []
    elements = {
        "radar_nav": _RadioElement("radar_nav", actions=actions),
        "radar_song": _RadioElement("radar_song", "正在播出", actions),
        "radar_singer": _RadioElement("radar_singer", "歌手甲", actions),
    }
    finder = _VirtualClockFinder(elements, actions, ready_at)
    handler = _RadioHandler(finder, actions)
    manager = MusicManager(music_handler=SimpleNamespace(config=ConfigView({})))
    manager._song_release_lookup = _ReleaseLookup()
    driver = QQMusicUIDriver(handler, quality_checker=manager, config=manager.config)
    return driver, finder, actions


def _radar_request():
    return PlaybackRequest(mode=PlaybackMode.RADIO, channel="radar")


def test_a3_slow_radar_page_within_budget_succeeds_in_one_combined_wait():
    """雷达页 12s 才渲染（旧实现顺序各等 10s 必失败）：合并等待后成功 started。"""
    driver, finder, actions = _radar_driver({"radar_song": 12.0, "radar_singer": 12.0})

    outcome = driver.start_playback(_radar_request())

    assert outcome.ok is True
    assert (outcome.track.song, outcome.track.singer) == ("正在播出", "歌手甲")
    assert finder.now == 12.0
    assert "wait_any:radar_song/radar_singer" in actions
    assert actions.index("wait_any:radar_song/radar_singer") > actions.index("click:radar_nav")


def test_a3_radar_page_with_only_singer_first_waits_for_song():
    """页面先只出现 radar_singer：等 radar_song 补齐后仍成功。"""
    driver, finder, actions = _radar_driver({"radar_song": 12.0, "radar_singer": 0.0})

    outcome = driver.start_playback(_radar_request())

    assert outcome.ok is True
    assert (outcome.track.song, outcome.track.singer) == ("正在播出", "歌手甲")
    assert finder.now == 12.0


def test_a3_never_ready_radar_page_returns_failed_and_never_reports_started():
    """页面始终不渲染：明确 failed + 规定错误文案，且不读队列、不误报 started。"""
    driver, finder, actions = _radar_driver({"radar_song": 999.0, "radar_singer": 999.0})

    outcome = driver.start_playback(_radar_request())

    assert outcome.ok is False
    assert "Failed to locate radar song or singer elements" in (outcome.error or "")
    assert "queue" not in actions
    assert finder.now == 15.0


def test_a3_one_missing_radar_element_returns_failed():
    """页面出现 radar_singer 但 radar_song 始终不来：同样明确 failed。"""
    driver, finder, actions = _radar_driver({"radar_song": 999.0, "radar_singer": 0.0})

    outcome = driver.start_playback(_radar_request())

    assert outcome.ok is False
    assert "Failed to locate radar song or singer elements" in (outcome.error or "")
    assert "queue" not in actions
    assert finder.now == 15.0
