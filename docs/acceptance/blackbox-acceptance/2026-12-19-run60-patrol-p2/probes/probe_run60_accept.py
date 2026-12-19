"""run60 独立黑盒验收探针（P2-A 非就绪房间自愈 / P2-B /admin 资料卡重试与失败清理）。

验收契约见 docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/acceptance-contract.md。
探针只从公开入口驱动被测构建，不复用 run60-fix 新增的测试用例：

- P2-A：`EventManager.process_current_screen()` 在「Soul 房间外壳在屏但缺
  message_content 锚点」且持续有事件命中的场景下，超过 20s 阈值后必须尝试恢复
  （先实时关聊天窗，复检锚点，仍不就绪再 switch_to_app / press_back 兜底）。
  修复前基线该路径被 triggered_count>0 永久抑制，永远不恢复。
- P2-B：`SoulOnlineDrawerDriver.open_member_profile()` 首次等待资料卡超时后要
  重新定位行并重试一次（最多 2 次），`close()` 只有在关闭键确实消失后才返回
  True，`ManageAdmin.manage_admin()` 在 profile 打开失败返回前要显式收起可能
  延迟弹出的资料卡。修复前基线分别为单次点击即失败、忽略消失结果返回 True、
  失败路径不调 dismiss_profile_card。
"""

import asyncio
from types import SimpleNamespace

import pytest

import ushareiplay.adapters.inbound.ui_events.event_manager as em_module
import ushareiplay.adapters.outbound.appium.soul.online_drawer_driver as od_module
from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.adapters.outbound.appium.soul.online_drawer_driver import (
    SoulOnlineDrawerDriver,
)
from ushareiplay.modules.room.domain import RoomAdmins
from ushareiplay.modules.room.use_cases import ManageAdmin, OnlineDrawer
from ushareiplay.modules.shared.config import ConfigSectionView
from tests.fakes.in_memory_online_drawer_driver import InMemoryOnlineDrawerDriver


# ---------------------------------------------------------------------------
# P2-A: non-ready Soul room page recovery
# ---------------------------------------------------------------------------

PAGE_NON_READY = (
    '<hierarchy><node package="cn.soulapp.android" '
    'resource-id="com.app:id/input_box_entry" /></hierarchy>'
)
PAGE_READY = (
    '<hierarchy>'
    '<node package="cn.soulapp.android" resource-id="com.app:id/message_content" />'
    '<node package="cn.soulapp.android" resource-id="com.app:id/input_box_entry" />'
    '</hierarchy>'
)


class _RecorderLogger:
    def __init__(self):
        self.debugs = []
        self.infos = []
        self.warnings = []
        self.errors = []

    def debug(self, message, *args, **kwargs):
        self.debugs.append(str(message))

    def info(self, message, *args, **kwargs):
        self.infos.append(str(message))

    def warning(self, message, *args, **kwargs):
        self.warnings.append(str(message))

    def error(self, message, *args, **kwargs):
        self.errors.append(str(message))


class _KeepAliveEvent:
    async def handle(self, element_key, element):
        return None


def _make_event_manager(page_source, *, trigger_event=True):
    logger = _RecorderLogger()
    config = ConfigSectionView(
        "soul",
        {
            "package_name": "cn.soulapp.android",
            "launcher_packages": [],
            "elements": {
                "message_content": "com.app:id/message_content",
                "input_box_entry": "com.app:id/input_box_entry",
                "input_box": "com.app:id/input_box",
            },
        },
    )
    calls = {"close": [], "switch": [], "back": [], "close_app": []}
    driver = SimpleNamespace(page_source=page_source)

    def close_chat():
        calls["close"].append(True)
        return True

    handler = SimpleNamespace(
        logger=logger,
        config=config,
        driver=driver,
        driver_recovery_context=None,
        ensure_chat_window_closed=close_chat,
        key_actions=SimpleNamespace(
            switch_to_app=lambda: calls["switch"].append(True),
            press_back=lambda: calls["back"].append(True),
            close_app=lambda: calls["close_app"].append(True) or True,
        ),
    )
    manager = EventManager.__new__(EventManager)
    manager._handler = handler
    manager._logger = logger
    manager._config = None
    manager._initialized = True
    manager.events_path = None
    manager._consecutive_unknown_pages = 0
    manager._back_sent_to_background = False
    manager._operator_input_yielded = False
    if trigger_event:
        manager.element_to_event = {"input_box_entry": "probe_keepalive"}
        manager.event_modules = {
            "probe_keepalive": SimpleNamespace(event=_KeepAliveEvent())
        }
    else:
        manager.element_to_event = {}
        manager.event_modules = {}
    state = {"busy": False, "paused": False}
    manager.configure_runtime(
        SimpleNamespace(is_ui_busy=lambda: state["busy"], is_paused=lambda: state["paused"])
    )
    return manager, handler, logger, driver, calls, state


def _pin_clock(monkeypatch, clock):
    monkeypatch.setattr(
        em_module,
        "time",
        SimpleNamespace(monotonic=lambda: clock[0], time=lambda: clock[0]),
    )


def test_p2a_non_ready_room_recovers_after_threshold_despite_continuous_events(monkeypatch):
    """事件一直命中也不得永久抑制恢复：超过阈值后必须走恢复流程。"""
    clock = [1000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(PAGE_NON_READY)

    first = asyncio.run(manager.process_current_screen())
    assert first["triggered_count"] == 1
    assert first["recovery"]["attempted"] is False

    clock[0] += 21.0
    second = asyncio.run(manager.process_current_screen())

    assert second["recovery"]["attempted"] is True
    assert calls["close"] == [True]
    assert calls["switch"] == [True]
    assert calls["back"] == [True]
    assert any("missing message_content" in m for m in logger.warnings)


def test_p2a_non_ready_room_recovers_by_closing_chat_window_without_back(monkeypatch):
    """关闭聊天窗后锚点恢复就绪：不得再 switch_to_app / press_back。"""
    clock = [2000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(PAGE_NON_READY)

    original_close = handler.ensure_chat_window_closed

    def close_chat_and_recover():
        original_close()
        driver.page_source = PAGE_READY
        return True

    handler.ensure_chat_window_closed = close_chat_and_recover

    asyncio.run(manager.process_current_screen())
    clock[0] += 21.0
    outcome = asyncio.run(manager.process_current_screen())

    assert outcome["recovery"]["attempted"] is True
    assert outcome["recovery"]["ready_rechecked"] is True
    assert calls["close"] == [True]
    assert calls["switch"] == []
    assert calls["back"] == []
    assert any("Recovered Soul ready page" in m for m in logger.infos)


def test_p2a_no_recovery_before_threshold(monkeypatch):
    """负向控制：未超过阈值不得提前恢复。"""
    clock = [3000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(PAGE_NON_READY)

    asyncio.run(manager.process_current_screen())
    clock[0] += 10.0
    outcome = asyncio.run(manager.process_current_screen())

    assert outcome["recovery"]["attempted"] is False
    assert calls["close"] == []
    assert calls["switch"] == []
    assert calls["back"] == []


def test_p2a_no_recovery_on_ready_room(monkeypatch):
    """负向控制：就绪页面（含 message_content）永不触发恢复。"""
    clock = [4000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(PAGE_READY)

    asyncio.run(manager.process_current_screen())
    clock[0] += 60.0
    outcome = asyncio.run(manager.process_current_screen())

    assert outcome["recovery"]["attempted"] is False
    assert calls["close"] == []
    assert calls["switch"] == []
    assert calls["back"] == []


def test_p2a_no_recovery_while_ui_busy(monkeypatch):
    """负向控制：UI 锁被占用期间不得自动恢复。"""
    clock = [5000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(PAGE_NON_READY)
    state["busy"] = True

    asyncio.run(manager.process_current_screen())
    clock[0] += 60.0
    outcome = asyncio.run(manager.process_current_screen())

    assert outcome["recovery"]["attempted"] is False
    assert calls["close"] == []
    assert calls["switch"] == []
    assert calls["back"] == []


def test_p2a_unknown_page_without_events_still_presses_back(monkeypatch):
    """负向控制：无事件命中的未知页既有 press_back 恢复路径保持不变。"""
    clock = [6000.0]
    _pin_clock(monkeypatch, clock)
    manager, handler, logger, driver, calls, state = _make_event_manager(
        PAGE_NON_READY, trigger_event=False
    )

    outcome = asyncio.run(manager.process_current_screen())

    assert outcome["triggered_count"] == 0
    assert outcome["recovery"]["attempted"] is True
    assert calls["back"] == [True]


# ---------------------------------------------------------------------------
# P2-B: /admin profile-card open retry, honest close, failure cleanup
# ---------------------------------------------------------------------------


class _Element:
    def __init__(self, text="", displayed=True):
        self.text = text
        self._displayed = displayed
        self.clicks = 0

    def click(self):
        self.clicks += 1

    def is_displayed(self):
        return self._displayed


class _Row(_Element):
    pass


class _Finder:
    """最小在线抽屉屏幕替身，只提供适配器实际访问的接口。"""

    def __init__(self, screen=None, rows=None):
        self.screen = screen or {}
        self.rows = rows or []
        self.child_lookups = 0
        self.row_lookup_calls = 0

    def try_find_element(self, key, log=False, clickable=False):
        return self.screen.get(key)

    def wait_for_element(self, key, timeout=10):
        return self.screen.get(key)

    def wait_for_element_clickable(self, key, timeout=10):
        return self.screen.get(key)

    def wait_for_element_disappear(self, key, timeout=10, poll_frequency=None):
        return self.screen.get("_disappears", True)

    def find_child_elements(self, parent, key):
        if key == "user_container":
            self.row_lookup_calls += 1
            return list(self.rows)
        return []

    def find_child_element(self, parent, key, log_failure=True):
        if key == "online_user":
            self.child_lookups += 1
            return getattr(parent, "name_element", None)
        return None


def _row_for(nickname):
    row = _Row()
    row.name_element = _Element(text=nickname)
    return row


def _make_drawer_driver(finder):
    logger = _RecorderLogger()
    handler = SimpleNamespace(
        logger=logger,
        element_finder=finder,
        gesture_handler=SimpleNamespace(click_element_at=lambda *a, **k: True),
        key_actions=SimpleNamespace(
            press_back=lambda: (_ for _ in ()).throw(
                AssertionError("online drawer must never press back")
            )
        ),
    )
    return SoulOnlineDrawerDriver(handler), logger


@pytest.fixture(autouse=True)
def _fast_sleep(monkeypatch):
    async def _instant(_seconds):
        return None

    monkeypatch.setattr(od_module.asyncio, "sleep", _instant)


def test_p2b_open_member_profile_retries_with_fresh_row_lookup_on_timeout():
    """首次等待卡片超时后重新定位行再点一次并成功。"""
    row = _row_for("链子")
    container = _Element()
    screen = {"online_users": container}
    finder = _Finder(screen=screen, rows=[row])
    waits = {"count": 0}

    def wait_for_element(key, timeout=10):
        if key == "sender_nickname":
            waits["count"] += 1
            if waits["count"] >= 2:
                screen["sender_nickname"] = _Element(text="链子")
                return screen["sender_nickname"]
            return None
        return screen.get(key)

    finder.wait_for_element = wait_for_element
    driver, logger = _make_drawer_driver(finder)

    ok = asyncio.run(driver.open_member_profile("链子"))

    assert ok is True
    assert row.clicks == 2
    assert finder.row_lookup_calls == 2


def test_p2b_open_member_profile_accepts_late_card_without_reclicking():
    """首次超时后卡片才出现：复检发现卡片即成功，不再重点一次。"""
    row = _row_for("链子")
    container = _Element()
    screen = {"online_users": container}
    finder = _Finder(screen=screen, rows=[row])

    def wait_for_element(key, timeout=10):
        if key == "sender_nickname":
            screen["sender_nickname"] = _Element(text="链子")
            return None
        return screen.get(key)

    finder.wait_for_element = wait_for_element
    driver, logger = _make_drawer_driver(finder)

    ok = asyncio.run(driver.open_member_profile("链子"))

    assert ok is True
    assert row.clicks == 1


def test_p2b_open_member_profile_gives_up_after_two_attempts():
    """两次都未出现卡片：最多 2 次重新定位点击后如实返回失败。"""
    row = _row_for("链子")
    container = _Element()
    screen = {"online_users": container}
    finder = _Finder(screen=screen, rows=[row])
    driver, logger = _make_drawer_driver(finder)

    ok = asyncio.run(driver.open_member_profile("链子"))

    assert ok is False
    assert row.clicks == 2
    assert finder.row_lookup_calls == 2


def test_p2b_open_member_profile_normal_path_still_single_click():
    """负向控制：卡片首次即出现时仍只点击一次并返回 True。"""
    row = _row_for("链子")
    container = _Element()
    screen = {
        "online_users": container,
        "sender_nickname": _Element(text="链子"),
    }
    finder = _Finder(screen=screen, rows=[row])
    driver, logger = _make_drawer_driver(finder)

    ok = asyncio.run(driver.open_member_profile("链子"))

    assert ok is True
    assert row.clicks == 1


def test_p2b_close_reports_false_when_close_button_stays():
    """关闭键点了仍不消失：不得谎报关闭成功。"""
    close_btn = _Element()
    finder = _Finder(screen={"online_users_close": close_btn, "_disappears": False})
    driver, logger = _make_drawer_driver(finder)

    closed = asyncio.run(driver.close())

    assert closed is False
    assert close_btn.clicks == 1


def test_p2b_close_normal_returns_true():
    """负向控制：关闭键点掉并消失时 close() 仍返回 True。"""
    close_btn = _Element()
    finder = _Finder(screen={"online_users_close": close_btn, "_disappears": True})
    driver, logger = _make_drawer_driver(finder)

    closed = asyncio.run(driver.close())

    assert closed is True


class _LateCardDriver(InMemoryOnlineDrawerDriver):
    async def open_member_profile(self, visible_username):
        self.card_open = True
        if self.journal is not None:
            self.journal.append("card:late-open")
        return False


def test_p2b_manage_admin_cleans_up_late_appearing_card_before_returning():
    """失败返回前要显式收起可能延迟弹出的资料卡（留未知页会引发 press_back×2）。"""
    journal = []
    driver = _LateCardDriver(members=["小明"], journal=journal)
    manager = ManageAdmin(drawer=OnlineDrawer(drawer=driver), admins=RoomAdmins())

    result = asyncio.run(manager.manage_admin(enable=True, target_nickname="小明"))

    assert result == {"error": "Failed to click user element", "user": "小明"}
    assert "card:late-open" in journal
    assert "card:dismiss" in journal
    assert journal.index("card:late-open") < journal.index("card:dismiss")
    assert not any("back" in event for event in journal)
