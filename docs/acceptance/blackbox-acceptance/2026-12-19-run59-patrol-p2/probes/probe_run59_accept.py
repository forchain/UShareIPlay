"""run59 独立黑盒验收探针（P2-1 礼物重排回声 / P2-2 stale 点击 / P2-3 聊天窗收尾）。

按 run59 巡检报告 §7.2 验收口径，从公开入口驱动被测构建，不复用 run59-fix
新增的测试用例。每个 P2 的核心探针在修复前（main e2cd57b）应失败、修复后
（候选）应通过；配套负向控制用例在两边都应通过（不过度抑制）。
"""

import asyncio
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import StaleElementReferenceException

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.outbound.appium.soul.soul_handler import SoulHandler
from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView

GIFT_LINE = "souler[🍪]送给Joyer 【繁花香颂】"


def _run(coro):
    return asyncio.run(coro)


# --- P2-1: gift line re-read after backfill bottom scroll ------------------


class _Queue:
    def __init__(self):
        self.items = []

    async def put_message(self, message):
        self.items.append(message)


class _Users:
    async def record_owner_gift(self, username):
        return None

    async def record_heat_contribution(self, username, heat):
        return None


class _ChatLogger:
    def __init__(self):
        self.criticals = []
        self.infos = []

    def critical(self, msg):
        self.criticals.append(msg)

    def info(self, msg):
        self.infos.append(msg)


def _make_manager():
    queue = _Queue()
    chat_logger = _ChatLogger()
    controller = SimpleNamespace(
        command_manager=None,
        user_repository=_Users(),
        seat_service=None,
    )
    handler = SimpleNamespace(
        logger=MagicMock(),
        config=ConfigSectionView("soul", {"room_owner": "Joyer"}),
        controller=controller,
        key_actions=SimpleNamespace(switch_to_app=lambda: True),
        gesture_handler=SimpleNamespace(
            scroll_container_until_element=lambda *a, **k: ("content-desc", object(), ["anchor"])
        ),
        send_message=MagicMock(),
    )
    manager = MessageManager(
        handler=handler,
        message_queue=queue,
        command_manager=None,
        users=controller.user_repository,
        chat_logger_factory=lambda _config: chat_logger,
    )
    return manager, handler, queue, chat_logger


def _gift_count(chat_logger):
    return chat_logger.criticals.count(GIFT_LINE)


def _thank_count(queue):
    return sum(1 for message in queue.items if message.content == "@🍪 谢谢")


def test_p21_reorder_echo_suppressed_after_backfill_bottom_scroll():
    """实时派发 → 补漏回底重排 → 实时重读同一条礼物行：只处理一次、感谢一次。"""
    manager, _handler, queue, chat_logger = _make_manager()

    manager.observe(["anchor"])
    _run(manager.dispatch_intake([GIFT_LINE], room_owner="Joyer"))
    _run(manager.process_missed_messages(anchor="anchor"))

    delta = manager.observe(["anchor", GIFT_LINE])
    assert delta.new_lines == (GIFT_LINE,)
    _run(manager.dispatch_intake(delta.new_lines, room_owner="Joyer"))

    assert _gift_count(chat_logger) == 1
    assert _thank_count(queue) == 1


def test_p21_same_batch_identical_gifts_both_dispatched():
    """同屏两条同文本礼物仍逐条处理（AC-SAME 不被误伤）。"""
    manager, _handler, queue, chat_logger = _make_manager()

    _run(manager.dispatch_intake([GIFT_LINE, GIFT_LINE], room_owner="Joyer"))

    assert _gift_count(chat_logger) == 2
    assert _thank_count(queue) == 2


def test_p21_same_text_gift_outside_reorder_window_dispatched_again(monkeypatch):
    """回底窗口外的同文本礼物是又一次真实送礼，必须照常处理。"""
    import ushareiplay.adapters.inbound.runtime.message_manager as mm_module

    clock = [1000.0]
    monkeypatch.setattr(mm_module, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    manager, _handler, queue, chat_logger = _make_manager()

    manager.observe(["anchor"])
    _run(manager.dispatch_intake([GIFT_LINE], room_owner="Joyer"))
    _run(manager.process_missed_messages(anchor="anchor"))
    clock[0] += 11.0

    _run(manager.dispatch_intake([GIFT_LINE], room_owner="Joyer"))

    assert _gift_count(chat_logger) == 2
    assert _thank_count(queue) == 2


# --- P2-2: stale element click ---------------------------------------------


class _LoggerRecorder:
    def __init__(self):
        self.debugs = []
        self.infos = []
        self.warnings = []
        self.errors = []

    def debug(self, msg, *args, **kwargs):
        self.debugs.append(str(msg))

    def info(self, msg, *args, **kwargs):
        self.infos.append(str(msg))

    def warning(self, msg, *args, **kwargs):
        self.warnings.append(str(msg))

    def error(self, msg, *args, **kwargs):
        self.errors.append(str(msg))


class _Driver:
    def get_window_size(self):
        return {"width": 1080, "height": 2400}

    def execute_script(self, *_args, **_kwargs):
        return True


class _StaleElement:
    size = {"width": 200, "height": 80}
    location = {"x": 100, "y": 200}
    stale_attr = "location"

    def __getattribute__(self, name):
        if name == object.__getattribute__(self, "stale_attr"):
            raise StaleElementReferenceException("The element does not exist in DOM anymore")
        return object.__getattribute__(self, name)


def _make_gesture_handler():
    logger = _LoggerRecorder()
    owner = SimpleNamespace(driver=_Driver(), logger=logger, config=None)
    return GestureHandler(owner), logger


@pytest.mark.parametrize("stale_attr", ["size", "location"])
def test_p22_stale_element_returns_false_without_error(stale_attr):
    handler, logger = _make_gesture_handler()
    element = _StaleElement()
    element.stale_attr = stale_attr

    assert handler.click_element_at(element) is False
    assert logger.errors == []
    assert len(logger.warnings) == 1


def test_p22_unexpected_error_still_logs_error():
    """负向控制：非 stale 异常仍须按 ERROR 记录并返回 False。"""
    handler, logger = _make_gesture_handler()

    class _Broken:
        @property
        def size(self):
            raise RuntimeError("boom")

    assert handler.click_element_at(_Broken()) is False
    assert len(logger.errors) == 1


def test_p22_successful_click_returns_true():
    handler, logger = _make_gesture_handler()
    element = SimpleNamespace(size={"width": 200, "height": 80}, location={"x": 100, "y": 200})

    assert handler.click_element_at(element) is True
    assert logger.errors == []


# --- P2-3: chat window close after send_message ----------------------------


class _Elem:
    def __init__(self, name, events, displayed=True):
        self.name = name
        self.events = events
        self._displayed = displayed
        self.size = {"width": 200, "height": 80}
        self.location = {"x": 50, "y": 600}
        self.text = ""

    def is_displayed(self):
        return self._displayed

    def click(self):
        self.events.append(f"click:{self.name}")

    def clear(self):
        self.text = ""

    def send_keys(self, text):
        self.text = text
        self.events.append(f"send_keys:{text}")

    def get_attribute(self, attr):
        return self.text if attr == "text" else None


class _Finder:
    def __init__(self, events, stale_held):
        self.events = events
        self.chat_open = False
        self.entry = _Elem("input_box_entry", events)
        self.live_input = _Elem("live_input_box", events)
        self.held_input = (
            _Elem("held_input_box", events, displayed=False) if stale_held else self.live_input
        )
        self.send_btn = _Elem("button_send", events)

    def is_interrupted(self):
        return False

    def get_element_text(self, element):
        return getattr(element, "text", "")

    def try_find_element(self, key, log=False, clickable=False):
        if key == "input_box" and self.chat_open:
            return self.live_input
        return None

    def wait_for_element_clickable(self, key, timeout=None):
        if key == "input_box_entry":
            return self.entry
        if key == "input_box":
            self.chat_open = True
            return self.held_input
        if key == "button_send":
            return self.send_btn
        return None

    def wait_for_element_disappear(self, key, timeout=1.0, poll_frequency=0.1):
        if key == "input_box":
            return not self.chat_open
        return True


class _Gesture:
    def __init__(self, events, finder):
        self.events = events
        self.finder = finder

    def click_element_at(self, element, x_ratio=0.5, y_ratio=0.5, x_offset=0, y_offset=0):
        self.events.append(f"click_element_at:{element.name}")
        self.finder.chat_open = False
        return True


class _Keys:
    def switch_to_app(self):
        return True

    def press_back(self):
        return True


def _make_soul_handler(events, stale_held):
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = None
    handler.logger = _LoggerRecorder()
    finder = _Finder(events, stale_held=stale_held)
    handler.element_finder = finder
    handler.gesture_handler = _Gesture(events, finder)
    handler.key_actions = _Keys()
    return handler, finder


def test_p23_send_message_closes_chat_window_when_held_input_box_hidden():
    """发送后旧 input_box 已隐藏但聊天窗仍开着：收尾必须实时查询并关闭聊天窗。"""
    events = []
    handler, finder = _make_soul_handler(events, stale_held=True)

    handler.send_message("hello")

    assert handler.is_chat_window_open() is False
    assert any(ev.startswith("click_element_at:live_input_box") for ev in events)


def test_p23_send_message_closes_normally():
    """负向控制：常规路径下 send_message 仍能关闭聊天窗。"""
    events = []
    handler, finder = _make_soul_handler(events, stale_held=False)

    handler.send_message("hello")

    assert handler.is_chat_window_open() is False
