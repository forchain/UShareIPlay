"""Tests for ensuring SoulHandler chat window is closed after input / sending messages."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.outbound.appium.soul.soul_handler import SoulHandler


class _Logger:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def info(self, *_args, **_kwargs):
        pass

    def warning(self, message, *_args, **_kwargs):
        self.warnings.append(message)

    def error(self, message, *_args, **_kwargs):
        self.errors.append(message)

    def debug(self, *_args, **_kwargs):
        pass


class _FakeElement:
    def __init__(self, events, name, displayed=True):
        self.events = events
        self.name = name
        self._displayed = displayed
        self.size = {"width": 200, "height": 80}
        self.location = {"x": 50, "y": 600}
        self.text = ""
        self.fail_send_keys_count = 0

    def click(self):
        self.events.append(f"click:{self.name}")

    def clear(self):
        self.events.append(f"clear:{self.name}")
        self.text = ""

    def send_keys(self, text):
        self.events.append(f"send_keys:{self.name}:{text}")
        if self.fail_send_keys_count > 0:
            self.fail_send_keys_count -= 1
        else:
            self.text = text

    def is_displayed(self):
        return self._displayed

    def get_attribute(self, attr):
        if attr == "text":
            return self.text
        return None


class _FakeElementFinder:
    def __init__(
        self,
        events,
        chat_open=False,
        disappear_on_click=True,
        disappear_on_back=True,
        stale_held_input_box=False,
    ):
        self.events = events
        self.chat_open = chat_open
        self.disappear_on_click = disappear_on_click
        self.disappear_on_back = disappear_on_back
        self.disappear_calls = []
        self.paused = False
        self.missing_input_box_entry = False
        self.missing_input_box_entry_calls = 0

        self._input_box_entry = _FakeElement(events, "input_box_entry")
        self._input_box = _FakeElement(events, "input_box")
        self._held_input_box = (
            _FakeElement(events, "input_box", displayed=False)
            if stale_held_input_box
            else None
        )
        self._button_send = _FakeElement(events, "button_send")
        self.missing_send_button = False

    def is_interrupted(self):
        return self.paused

    def get_element_text(self, element):
        return getattr(element, "text", "")

    def try_find_element(self, key, log=False, clickable=False):
        if key == "input_box" and self.chat_open:
            return self._input_box
        if key == "go_back_1":
            return None
        return None

    def wait_for_element_clickable(self, key, timeout=None):
        if key == "input_box_entry":
            if self.missing_input_box_entry_calls > 0:
                self.missing_input_box_entry_calls -= 1
                return None
            if self.missing_input_box_entry:
                return None
            return self._input_box_entry
        if key == "input_box":
            self.chat_open = True
            return self._held_input_box or self._input_box
        if key == "button_send":
            if self.missing_send_button:
                return None
            return self._button_send
        return None

    def wait_for_element_disappear(self, key, timeout=1.0, poll_frequency=0.1):
        self.disappear_calls.append((key, timeout))
        if key == "input_box":
            return not self.chat_open
        return True


class _FakeGestureHandler:
    def __init__(self, events, finder):
        self.events = events
        self.finder = finder

    def click_element_at(self, element, x_ratio=0.5, y_ratio=0.5, x_offset=0, y_offset=0):
        self.events.append(
            f"click_element_at:{element.name}:x_ratio={x_ratio}:y_ratio={y_ratio}:x_offset={x_offset}:y_offset={y_offset}"
        )
        if self.finder.disappear_on_click:
            self.finder.chat_open = False
        return True


class _FakeKeyActions:
    def __init__(self, events, finder):
        self.events = events
        self.finder = finder

    def switch_to_app(self):
        self.events.append("switch_to_app")
        return True

    def press_back(self):
        self.events.append("press_back")
        if self.finder.disappear_on_back:
            self.finder.chat_open = False
        return True


def _make_handler(events, **kwargs):
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = None
    handler.logger = _Logger()
    finder = _FakeElementFinder(events, **kwargs)
    handler.element_finder = finder
    handler.gesture_handler = _FakeGestureHandler(events, finder)
    handler.key_actions = _FakeKeyActions(events, finder)
    return handler, finder


def test_is_chat_window_open_when_not_found():
    events = []
    handler, _ = _make_handler(events, chat_open=False)
    assert handler.is_chat_window_open() is False


def test_is_chat_window_open_when_displayed():
    events = []
    handler, _ = _make_handler(events, chat_open=True)
    assert handler.is_chat_window_open() is True


def test_is_chat_window_open_when_hidden():
    events = []
    handler, finder = _make_handler(events, chat_open=True)
    finder._input_box._displayed = False
    assert handler.is_chat_window_open() is False


def test_ensure_chat_window_closed_noop_when_already_closed():
    events = []
    handler, _ = _make_handler(events, chat_open=False)
    assert handler.ensure_chat_window_closed() is True
    assert "click_element_at" not in str(events)
    assert "press_back" not in events


def test_ensure_chat_window_closed_via_click_outside():
    events = []
    handler, _ = _make_handler(events, chat_open=True, disappear_on_click=True)
    assert handler.ensure_chat_window_closed() is True
    assert any("click_element_at:input_box" in ev for ev in events)
    assert "press_back" not in events
    assert handler.is_chat_window_open() is False


def test_ensure_chat_window_closed_fallback_press_back():
    events = []
    handler, _ = _make_handler(events, chat_open=True, disappear_on_click=False, disappear_on_back=True)
    assert handler.ensure_chat_window_closed() is True
    assert any("click_element_at:input_box" in ev for ev in events)
    assert "press_back" in events
    assert handler.is_chat_window_open() is False


def test_send_message_ensures_closed_on_success():
    events = []
    handler, _ = _make_handler(events, chat_open=False, disappear_on_click=True)
    result = handler.send_message("hello world")
    assert result is None or not (isinstance(result, dict) and "error" in result)
    assert "click:input_box_entry" in events
    assert "send_keys:input_box:hello world" in events
    assert "click:button_send" in events
    assert any("click_element_at:input_box" in ev for ev in events)
    assert handler.is_chat_window_open() is False


def test_send_message_empty_ensures_closed():
    events = []
    handler, _ = _make_handler(events, chat_open=False, disappear_on_click=True)
    result = handler.send_message("")
    assert result is None or not (isinstance(result, dict) and "error" in result)
    assert "click:input_box_entry" in events
    assert "click:button_send" not in events
    assert any("click_element_at:input_box" in ev for ev in events)
    assert handler.is_chat_window_open() is False


def test_send_message_ensures_closed_on_send_button_missing():
    events = []
    handler, finder = _make_handler(events, chat_open=False, disappear_on_click=True)
    finder.missing_send_button = True
    result = handler.send_message("hello")
    assert isinstance(result, dict) and "error" in result
    # Crucial: input_box was opened, button_send was missing, but input_box must STILL be closed!
    assert handler.is_chat_window_open() is False
    assert any("click_element_at:input_box" in ev for ev in events)


def test_send_message_closes_pre_existing_open_chat_window():
    events = []
    handler, finder = _make_handler(events, chat_open=True, disappear_on_click=True)
    result = handler.send_message("clean slate")
    assert result is None or not (isinstance(result, dict) and "error" in result)
    assert handler.is_chat_window_open() is False


def test_send_message_closes_chat_window_when_held_input_box_is_stale():
    """发送后旧 WebElement 已隐藏/失效，但聊天窗还开着：收尾必须按实时查询关闭。"""
    events = []
    handler, finder = _make_handler(
        events, chat_open=False, stale_held_input_box=True
    )

    result = handler.send_message("hello")

    assert result is None or not (isinstance(result, dict) and "error" in result)
    assert handler.is_chat_window_open() is False
    assert any("click_element_at:input_box" in ev for ev in events)


def test_send_message_retries_when_input_fails_then_succeeds():
    events = []
    handler, finder = _make_handler(events, chat_open=False, disappear_on_click=True)
    # First send_keys fails to set text, second send_keys succeeds
    finder._input_box.fail_send_keys_count = 1

    result = handler.send_message("retry success")
    assert result is None or not (isinstance(result, dict) and "error" in result)
    # Verifies retry happened: two send_keys calls
    send_keys_events = [ev for ev in events if "send_keys:input_box:retry success" in ev]
    assert len(send_keys_events) == 2
    assert "clear:input_box" in events
    assert "click:button_send" in events
    assert handler.is_chat_window_open() is False


def test_send_message_closes_immediately_when_input_fails_after_retries():
    events = []
    handler, finder = _make_handler(events, chat_open=False, disappear_on_click=True)
    # All send_keys attempts fail to set text
    finder._input_box.fail_send_keys_count = 2

    result = handler.send_message("will fail")
    assert isinstance(result, dict) and "error" in result
    assert "Failed to input message" in result["error"]
    # Send button must NOT be clicked
    assert "click:button_send" not in events
    # Chat window must be closed immediately
    assert handler.is_chat_window_open() is False
    assert any("click_element_at:input_box" in ev for ev in events)


def test_send_message_placeholder_treated_as_unentered():
    events = []
    handler, finder = _make_handler(events, chat_open=False, disappear_on_click=True)
    # Simulating the UI always returning placeholder text
    finder._input_box.text = "输入新消息"
    finder._input_box.fail_send_keys_count = 5  # text never gets updated away from placeholder

    result = handler.send_message("hello")
    assert isinstance(result, dict) and "error" in result
    assert "Failed to input message" in result["error"]
    assert "click:button_send" not in events
    assert handler.is_chat_window_open() is False


def test_send_message_is_silent_while_the_runtime_is_paused():
    """`!stop` 暂停期 UI 等待返回 None 是主动跳过，不是「找不到输入框」。"""
    events = []
    handler, finder = _make_handler(events, chat_open=False)
    finder.paused = True

    result = handler.send_message("hello")

    assert isinstance(result, dict) and "error" in result
    assert handler.logger.errors == [], "暂停跳过不是失败，不许打 ERROR"
    assert "click:input_box_entry" not in events
    assert "click:button_send" not in events
    assert not any(event.startswith("send_keys:") for event in events), "暂停期不许发消息"


def test_send_message_retries_the_input_entry_once_after_it_appears():
    """输入框入口晚一拍出现：收掉聊天窗后重试一次即可发送（run61 23:25:03）。"""
    events = []
    handler, finder = _make_handler(events, chat_open=False)
    finder.missing_input_box_entry_calls = 1

    result = handler.send_message("hello")

    assert result is None or not (isinstance(result, dict) and "error" in result)
    assert "click:input_box_entry" in events
    assert "send_keys:input_box:hello" in events
    assert handler.logger.errors == []


def test_send_message_downgrades_a_genuinely_missing_input_entry_to_a_warning():
    """重试一次仍找不到输入框：返回可恢复错误并记 W，不再打 E（瞬态 UI 覆盖不是故障）。"""
    events = []
    handler, finder = _make_handler(events, chat_open=False)
    finder.missing_input_box_entry = True

    result = handler.send_message("hello")

    assert isinstance(result, dict) and "error" in result
    assert any("cannot find input box entry" in m for m in handler.logger.warnings)
    assert handler.logger.errors == []


def test_send_message_defers_before_ui_when_operator_pending():
    """操作员命令已到达：待发公屏消息在碰 UI 之前就让位（#582）。"""
    events = []
    handler, _finder = _make_handler(events, chat_open=False)
    handler.controller = SimpleNamespace(
        runtime_input=SimpleNamespace(has_pending_input=lambda: True)
    )

    result = handler.send_message("hello")

    assert result == {"deferred": "operator_pending"}
    assert events == [], "deferred 时不许点输入框、不许发消息"

