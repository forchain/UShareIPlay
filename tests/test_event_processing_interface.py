import asyncio
from types import SimpleNamespace

from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.adapters.inbound.runtime.runtime_services import StatusReporter
from ushareiplay.core.ui_session_lease import UISessionLease
from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.modules.shared.config import ConfigSectionView, ConfigView


class FakeObserver:
    def __init__(self):
        self.statuses = []
        self.events = []

    def write_status(self, status):
        self.statuses.append(status)

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


class FakeAutomation:
    def __init__(self):
        self.ready_calls = 0

    async def on_command_ready(self):
        self.ready_calls += 1


SOUL_PAGE = '<hierarchy><node package="cn.soulapp.android" /></hierarchy>'
LAUNCHER_PAGE = '<hierarchy><node package="com.sec.android.app.launcher" /></hierarchy>'


class FakeLogger:
    def __init__(self):
        self.debug_messages = []
        self.info_messages = []
        self.warning_messages = []
        self.error_messages = []

    def debug(self, *_args, **_kwargs):
        return None

    def info(self, message, *_args, **_kwargs):
        self.info_messages.append(message)

    def warning(self, message, *_args, **_kwargs):
        self.warning_messages.append(message)

    def error(self, *_args, **_kwargs):
        return None


def make_event_manager(config=None):
    manager = EventManager.__new__(EventManager)
    manager._handler = SimpleNamespace(
        logger=FakeLogger(),
        # handler 手里的是 soul 段视图（生产上组合根注入的就是它）。
        config=ConfigSectionView(
            "soul",
            config
            or {
                "package_name": "cn.soulapp.android",
                "launcher_packages": [],
                "elements": {
                    "message_content": "com.app:id/message_content",
                    "input_box_entry": "com.app:id/input_box_entry",
                    "input_box": "com.app:id/input_box",
                },
            },
        ),
    )
    manager._handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        press_back=lambda: True,
        close_app=lambda: True,
    )
    manager._logger = manager._handler.logger
    manager._config = manager._handler.config
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    manager.events_path = None
    manager.event_modules = {}
    manager.element_to_event = {}
    manager._initialized = True
    manager._consecutive_unknown_pages = 0
    manager._back_sent_to_background = False
    return manager


def test_describe_screen_classifies_soul_chat_ready_page():
    manager = make_event_manager()
    page_source = """
    <hierarchy>
      <node package="cn.soulapp.android" resource-id="com.app:id/message_content" />
      <node package="cn.soulapp.android" resource-id="com.app:id/input_box" />
    </hierarchy>
    """

    screen = manager.describe_screen(page_source)

    assert screen["foreground_app"] == "Soul"
    assert screen["soul_ui_state"] == "InChatReady"
    assert screen["anchors"] == ["message_content", "input_box"]


def test_process_current_screen_retries_empty_page_source_and_returns_outcome(monkeypatch):
    manager = make_event_manager()
    page_source = """
    <hierarchy>
      <node package="cn.soulapp.android" resource-id="com.app:id/message_content" />
    </hierarchy>
    """
    page_sources = ["", page_source]
    processed = []

    def fake_get_page_source():
        return page_sources.pop(0)

    async def fake_react_to_page(source, screen=None):
        processed.append(source)
        return {
            "triggered_count": 2,
            "recovery": {
                "attempted": False,
                "suppressed": None,
                "pressed_back": False,
                "ready_rechecked": False,
            },
        }

    async def noop_sleep(_seconds):
        return None

    manager.get_page_source = fake_get_page_source
    manager.react_to_page = fake_react_to_page
    monkeypatch.setattr("ushareiplay.adapters.inbound.ui_events.event_manager.asyncio.sleep", noop_sleep)

    outcome = asyncio.run(manager.process_current_screen())

    assert outcome == {
        "page_source": page_source,
        "screen": {
            "foreground_app": "Soul",
            "soul_ui_state": "InChatReady",
            "qqmusic_ui_state": "Unknown",
            "anchors": ["message_content"],
        },
        "triggered_count": 2,
        "recovery": {
            "attempted": False,
            "suppressed": None,
            "pressed_back": False,
            "ready_rechecked": False,
        },
    }
    assert processed == [page_source]


def test_process_current_screen_without_page_source_reports_no_page_source_recovery(monkeypatch):
    manager = make_event_manager()

    async def noop_sleep(_seconds):
        return None

    manager.get_page_source = lambda: ""
    monkeypatch.setattr("ushareiplay.adapters.inbound.ui_events.event_manager.asyncio.sleep", noop_sleep)

    outcome = asyncio.run(manager.process_current_screen())

    assert outcome == {
        "page_source": None,
        "screen": {
            "foreground_app": "Unknown",
            "soul_ui_state": "Unknown",
            "qqmusic_ui_state": "Unknown",
            "anchors": [],
        },
        "triggered_count": 0,
        "recovery": {
            "attempted": False,
            "suppressed": "no_page_source",
            "pressed_back": False,
            "ready_rechecked": False,
            "force_closed": False,
        },
    }


def test_process_current_screen_reports_ui_busy_suppressed_recovery(monkeypatch):
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: True)

    async def fake_process_once(_page_source):
        return 0

    async def fail_wait_ready(**_kwargs):
        raise AssertionError("should not recheck ready page while ui is busy")

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fail_wait_ready
    manager.handler.key_actions.switch_to_app = lambda: (_ for _ in ()).throw(
        AssertionError("should not switch app while ui is busy")
    )
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("should not press back while ui is busy")
    )

    outcome = asyncio.run(manager.react_to_page("<hierarchy />"))

    assert outcome == {
        "triggered_count": 0,
        "recovery": {
            "attempted": False,
            "suppressed": "ui_busy",
            "pressed_back": False,
            "ready_rechecked": False,
            "force_closed": False,
        },
    }


def test_process_current_screen_reports_unknown_page_recovery_actions(monkeypatch):
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False)
    manager._consecutive_unknown_pages = 0
    pressed_back = []
    switch_calls = []
    process_calls = []

    async def fake_process_once(page_source):
        process_calls.append(page_source)
        return 0

    async def fake_wait_ready(**_kwargs):
        return "<ready />"

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: pressed_back.append(True)

    outcome = asyncio.run(manager.react_to_page("<initial />"))

    assert outcome == {
        "triggered_count": 0,
        "recovery": {
            "attempted": True,
            "suppressed": None,
            "pressed_back": True,
            "ready_rechecked": True,
            "force_closed": False,
        },
    }
    assert process_calls == ["<initial />", "<ready />"]
    assert switch_calls == [True]
    assert pressed_back == [True]
    assert manager._consecutive_unknown_pages == 1


def test_react_to_page_reports_second_pass_trigger_count_when_ready_recheck_handles_event():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False)
    switch_calls = []
    process_calls = []

    async def fake_process_once(page_source):
        process_calls.append(page_source)
        return 0 if page_source == "<initial />" else 1

    async def fake_wait_ready(**_kwargs):
        return "<ready />"

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("should not press back when ready recheck already handled an event")
    )

    outcome = asyncio.run(manager.react_to_page("<initial />"))

    assert outcome == {
        "triggered_count": 1,
        "recovery": {
            "attempted": True,
            "suppressed": None,
            "pressed_back": False,
            "ready_rechecked": True,
            "force_closed": False,
        },
    }
    assert process_calls == ["<initial />", "<ready />"]
    assert switch_calls == [True]


def test_react_to_page_force_closes_app_on_reaching_consecutive_threshold():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    manager._consecutive_unknown_pages = 9
    pressed_back = []
    closed_app = []

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: pressed_back.append(True) or True
    manager.handler.key_actions.close_app = lambda: closed_app.append(True) or True

    outcome = asyncio.run(manager.react_to_page(SOUL_PAGE))

    assert outcome["recovery"]["pressed_back"] is True
    assert outcome["recovery"]["force_closed"] is True
    assert pressed_back == [True]
    assert closed_app == [True]
    assert manager._consecutive_unknown_pages == 0


def test_react_to_page_force_closes_when_back_keeps_bouncing_to_launcher():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    pressed_back = []
    closed_app = []

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: pressed_back.append(True) or True
    manager.handler.key_actions.close_app = lambda: closed_app.append(True) or True

    # 真实主循环里 back 退出 Soul 后，下一轮初始页面就是桌面；切回后再次按 back 又退回桌面。
    for round_index in range(30):
        asyncio.run(manager.react_to_page(SOUL_PAGE if round_index % 2 == 0 else LAUNCHER_PAGE))

    assert closed_app, "反复 back 退回桌面时兜底必须最终触发"
    assert len(pressed_back) == 15


def test_react_to_page_uses_configured_force_close_threshold():
    manager = make_event_manager(
        {
            "package_name": "cn.soulapp.android",
            "launcher_packages": [],
            "unknown_page_force_close_threshold": 3,
        }
    )
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    manager._consecutive_unknown_pages = 2
    closed_app = []

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: True
    manager.handler.key_actions.close_app = lambda: closed_app.append(True) or True

    outcome = asyncio.run(manager.react_to_page(SOUL_PAGE))

    assert outcome["recovery"]["force_closed"] is True
    assert closed_app == [True]


def test_react_to_page_normalizes_string_force_close_threshold():
    manager = make_event_manager(
        {
            "package_name": "cn.soulapp.android",
            "launcher_packages": [],
            "unknown_page_force_close_threshold": "3",
        }
    )
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    manager._consecutive_unknown_pages = 2
    closed_app = []

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: True
    manager.handler.key_actions.close_app = lambda: closed_app.append(True) or True

    outcome = asyncio.run(manager.react_to_page(SOUL_PAGE))

    assert outcome["recovery"]["force_closed"] is True
    assert closed_app == [True]


def test_react_to_page_rechecks_ui_busy_before_force_close():
    manager = make_event_manager()
    busy = {"value": False}
    manager._runtime = SimpleNamespace(
        is_ui_busy=lambda: busy["value"], is_paused=lambda: False
    )
    manager._consecutive_unknown_pages = 9
    closed_app = []

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        # 模拟 switch_to_app 后的 2.5s 等待窗口里命令拿到了 ui_lock
        busy["value"] = True
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: True
    manager.handler.key_actions.close_app = lambda: closed_app.append(True) or True

    outcome = asyncio.run(manager.react_to_page(SOUL_PAGE))

    assert outcome["recovery"]["force_closed"] is False
    assert outcome["recovery"]["suppressed"] == "ui_busy"
    assert closed_app == []
    assert manager._consecutive_unknown_pages == 10


def test_react_to_page_keeps_counter_when_force_close_fails():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)
    manager._consecutive_unknown_pages = 9

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return SOUL_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.press_back = lambda: True
    manager.handler.key_actions.close_app = lambda: None  # driver 恢复装饰器失败时的返回

    outcome = asyncio.run(manager.react_to_page(SOUL_PAGE))

    assert outcome["recovery"]["force_closed"] is False
    assert manager._consecutive_unknown_pages == 10


def test_react_to_page_resets_counter_and_suppresses_back_when_switched_from_launcher():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False)
    manager._consecutive_unknown_pages = 5
    switch_calls = []
    pressed_back = []
    closed_app = []

    launcher_source = """
    <hierarchy>
      <node package="com.sec.android.app.launcher" resource-id="com.sec.android.app.launcher:id/workspace" />
    </hierarchy>
    """

    async def fake_process_once(_page_source):
        return 0

    async def fake_wait_ready(**_kwargs):
        return "<ready />"

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: pressed_back.append(True)
    manager.handler.key_actions.close_app = lambda: closed_app.append(True)

    outcome = asyncio.run(manager.react_to_page(launcher_source))

    assert manager._consecutive_unknown_pages == 0
    assert outcome["recovery"]["suppressed"] == "switched_from_non_soul"
    assert outcome["recovery"]["pressed_back"] is False
    assert outcome["recovery"]["force_closed"] is False
    assert switch_calls == [True]
    assert pressed_back == []
    assert closed_app == []


def test_react_to_page_resets_counter_when_event_triggers():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False)
    manager._consecutive_unknown_pages = 9
    closed_app = []

    async def fake_process_once(_page_source):
        return 1

    manager._process_events_once = fake_process_once
    manager.handler.key_actions.close_app = lambda: closed_app.append(True)

    outcome = asyncio.run(manager.react_to_page("<initial />"))

    assert outcome["triggered_count"] == 1
    assert manager._consecutive_unknown_pages == 0
    assert outcome["recovery"]["force_closed"] is False
    assert closed_app == []


NON_READY_ROOM_PAGE = """
<hierarchy>
  <node package="cn.soulapp.android" resource-id="com.app:id/input_box_entry" />
</hierarchy>
"""
CHAT_WINDOW_OPEN_PAGE = """
<hierarchy>
  <node package="cn.soulapp.android" resource-id="com.app:id/input_box_entry" />
  <node package="cn.soulapp.android" resource-id="com.app:id/input_box" />
</hierarchy>
"""
READY_ROOM_PAGE = """
<hierarchy>
  <node package="cn.soulapp.android" resource-id="com.app:id/message_content" />
  <node package="cn.soulapp.android" resource-id="com.app:id/input_box_entry" />
</hierarchy>
"""


def test_non_ready_room_recovers_after_threshold_even_when_events_keep_triggering():
    manager = make_event_manager()
    logger = manager.handler.logger
    close_calls = []
    switch_calls = []
    pressed_back = []
    manager.handler.ensure_chat_window_closed = lambda: close_calls.append(True) or True
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: pressed_back.append(True)
    manager.handler.key_actions.close_app = lambda: True
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    async def fake_wait_ready(**_kwargs):
        return NON_READY_ROOM_PAGE

    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.get_page_source = lambda: NON_READY_ROOM_PAGE
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(NON_READY_ROOM_PAGE)
    outcome = asyncio.run(manager.react_to_page(NON_READY_ROOM_PAGE, screen=screen))

    assert outcome["triggered_count"] == 1
    assert outcome["recovery"]["attempted"] is True
    assert outcome["recovery"]["ready_rechecked"] is True
    assert outcome["recovery"]["pressed_back"] is True
    assert close_calls == [True]
    assert switch_calls == [True]
    assert pressed_back == [True]
    assert any("missing message_content" in m for m in logger.warning_messages)
    assert any("pressed back" in m for m in logger.warning_messages)


def test_non_ready_room_waits_then_resets_on_ready_screen():
    manager = make_event_manager()
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("should not press back before threshold")
    )
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    manager._process_events_once = fake_process_once

    screen = manager.describe_screen(NON_READY_ROOM_PAGE)
    manager._non_ready_since = None
    outcome = asyncio.run(manager.react_to_page(NON_READY_ROOM_PAGE, screen=screen))
    assert outcome["recovery"]["attempted"] is False
    assert manager._non_ready_since is not None

    ready_screen = manager.describe_screen(READY_ROOM_PAGE)
    outcome = asyncio.run(manager.react_to_page(READY_ROOM_PAGE, screen=ready_screen))
    assert outcome["recovery"]["attempted"] is False
    assert manager._non_ready_since is None


def test_non_ready_room_recovers_after_closing_chat_window_without_back():
    manager = make_event_manager()
    logger = manager.handler.logger
    state = {"closed": False}
    close_calls = []
    switch_calls = []
    manager.handler.ensure_chat_window_closed = lambda: (
        close_calls.append(True) or state.__setitem__("closed", True) or True
    )
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("ready after closing chat window; must not press back")
    )
    manager.handler.key_actions.close_app = lambda: True
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    manager._process_events_once = fake_process_once
    manager.get_page_source = lambda: READY_ROOM_PAGE if state["closed"] else CHAT_WINDOW_OPEN_PAGE
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(CHAT_WINDOW_OPEN_PAGE)
    outcome = asyncio.run(manager.react_to_page(CHAT_WINDOW_OPEN_PAGE, screen=screen))

    assert outcome["recovery"]["attempted"] is True
    assert outcome["recovery"]["ready_rechecked"] is True
    assert outcome["recovery"]["pressed_back"] is False
    assert close_calls == [True]
    assert switch_calls == []
    assert manager._non_ready_since is None
    assert any("Recovered Soul ready page" in m for m in logger.info_messages)


def test_non_ready_room_recovers_after_recheck_without_replaying_events():
    manager = make_event_manager()
    logger = manager.handler.logger
    switch_calls = []
    manager.handler.ensure_chat_window_closed = lambda: True
    manager.handler.key_actions.switch_to_app = lambda: switch_calls.append(True)
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("ready after recheck; must not press back")
    )
    manager.handler.key_actions.close_app = lambda: True
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    processed = []

    async def fake_process_once(source):
        processed.append(source)
        return 1

    async def fake_wait_ready(**_kwargs):
        return READY_ROOM_PAGE

    sources = iter([NON_READY_ROOM_PAGE, READY_ROOM_PAGE])
    manager._process_events_once = fake_process_once
    manager._wait_page_source_ready_async = fake_wait_ready
    manager.get_page_source = lambda: next(sources)
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(NON_READY_ROOM_PAGE)
    outcome = asyncio.run(manager.react_to_page(NON_READY_ROOM_PAGE, screen=screen))

    assert outcome["recovery"]["attempted"] is True
    assert outcome["recovery"]["ready_rechecked"] is True
    assert outcome["recovery"]["pressed_back"] is False
    assert switch_calls == [True]
    assert processed == [NON_READY_ROOM_PAGE]
    assert manager._non_ready_since is None
    assert any("Recovered Soul ready page" in m for m in logger.info_messages)


def test_non_ready_room_timer_resets_while_ui_busy():
    manager = make_event_manager()
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: True, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    manager._process_events_once = fake_process_once
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(NON_READY_ROOM_PAGE)
    outcome = asyncio.run(manager.react_to_page(NON_READY_ROOM_PAGE, screen=screen))

    assert outcome["recovery"]["attempted"] is False
    assert manager._non_ready_since is None


def test_quiet_room_with_message_list_does_not_trigger_recovery_or_back():
    manager = make_event_manager(
        {
            "package_name": "cn.soulapp.android",
            "launcher_packages": [],
            "elements": {
                "message_list": "cn.soulapp.android:id/rvMessage",
                "message_content": '//androidx.recyclerview.widget.RecyclerView[@resource-id="cn.soulapp.android:id/rvMessage"]//android.widget.TextView[@resource-id="cn.soulapp.android:id/tvContent"]',
                "input_box_entry": "cn.soulapp.android:id/tvChat",
                "input_box": "cn.soulapp.android:id/etInputView",
            },
        }
    )
    quiet_room_page = """
    <hierarchy>
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/rvMessage" />
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/tvChat" />
    </hierarchy>
    """
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("quiet room with message_list must not press back")
    )
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    manager._process_events_once = fake_process_once
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(quiet_room_page)
    outcome = asyncio.run(manager.react_to_page(quiet_room_page, screen=screen))

    assert outcome["recovery"]["attempted"] is False
    assert outcome["recovery"]["pressed_back"] is False
    assert manager._non_ready_since is None


def test_quiet_room_with_open_input_box_recovers_after_closing_without_back():
    manager = make_event_manager(
        {
            "package_name": "cn.soulapp.android",
            "launcher_packages": [],
            "elements": {
                "message_list": "cn.soulapp.android:id/rvMessage",
                "message_content": '//androidx.recyclerview.widget.RecyclerView[@resource-id="cn.soulapp.android:id/rvMessage"]//android.widget.TextView[@resource-id="cn.soulapp.android:id/tvContent"]',
                "input_box_entry": "cn.soulapp.android:id/tvChat",
                "input_box": "cn.soulapp.android:id/etInputView",
            },
        }
    )
    quiet_chat_open_page = """
    <hierarchy>
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/rvMessage" />
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/tvChat" />
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/etInputView" />
    </hierarchy>
    """
    quiet_room_page = """
    <hierarchy>
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/rvMessage" />
      <node package="cn.soulapp.android" resource-id="cn.soulapp.android:id/tvChat" />
    </hierarchy>
    """
    state = {"closed": False}
    close_calls = []
    manager.handler.ensure_chat_window_closed = lambda: (
        close_calls.append(True) or state.__setitem__("closed", True) or True
    )
    manager.handler.key_actions.press_back = lambda: (_ for _ in ()).throw(
        AssertionError("closing input_box restored quiet room; must not press back")
    )
    manager._runtime = SimpleNamespace(is_ui_busy=lambda: False, is_paused=lambda: False)

    async def fake_process_once(_source):
        return 1

    manager._process_events_once = fake_process_once
    manager.get_page_source = lambda: quiet_room_page if state["closed"] else quiet_chat_open_page
    manager._non_ready_since = 0.0

    screen = manager.describe_screen(quiet_chat_open_page)
    outcome = asyncio.run(manager.react_to_page(quiet_chat_open_page, screen=screen))

    assert outcome["recovery"]["attempted"] is True
    assert outcome["recovery"]["ready_rechecked"] is True
    assert outcome["recovery"]["pressed_back"] is False
    assert close_calls == [True]
    assert manager._non_ready_since is None


def test_status_reporter_uses_supplied_screen_description():
    queue = MessageQueue()
    obs = FakeObserver()
    reporter = StatusReporter(
        config=ConfigView({"soul": {"default_party_id": "123"}}),
        lease=UISessionLease(),
        obs=obs,
        soul_handler=SimpleNamespace(party_id="456"),
        timer_manager=SimpleNamespace(is_running=lambda: True),
        message_queue=queue,
    )
    automation = FakeAutomation()

    asyncio.run(
        reporter.update(
            screen={
                "foreground_app": "Soul",
                "soul_ui_state": "InChatReady",
                "qqmusic_ui_state": "Unknown",
                "anchors": ["message_content"],
            },
            automation=automation,
        )
    )

    assert obs.statuses == [
        {
            "foreground_app": "Soul",
            "soul_ui_state": "InChatReady",
            "qqmusic_ui_state": "Unknown",
            "anchors": ["message_content"],
            "pipeline": {"ui_lock": "unlocked", "queue_size": 0},
            "business": {
                "party_id_current": "456",
                "party_id_target": "123",
                "timers_running": True,
                "playback_info_summary": None,
            },
        }
    ]
    assert [event[0] for event in obs.events] == ["state.snapshot", "state.ready"]
    assert automation.ready_calls == 1
