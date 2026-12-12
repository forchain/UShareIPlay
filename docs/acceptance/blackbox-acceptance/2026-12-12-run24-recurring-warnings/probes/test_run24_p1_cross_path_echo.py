"""Black-box probes for run24 P1 (cross-path chat.log echo).

Evidence is the ``chat.log`` file written through the real logging pipeline.
The probe drives only public methods (``observe`` / ``process_missed_messages``
/ ``dispatch_intake``) and asserts on the emitted log lines, never on return
values or private ledger state.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue

ANCHOR = "souler[Bob]说：anchor"
ALICE = "souler[Alice]说：:info"
CAROL = "souler[Carol]说：:seat"


class ChatLogCapture:
    """Real file-backed logger, mirroring the production `chat.log`."""

    def __init__(self, tmp_path, filename="chat.log"):
        self.path = tmp_path / filename
        self.logger = logging.getLogger(f"run24.p1.chat.{id(self)}")
        self.logger.handlers.clear()
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False
        self._handler = logging.FileHandler(self.path, encoding="utf-8")
        self._handler.setFormatter(logging.Formatter("%(levelname)s|%(message)s"))
        self.logger.addHandler(self._handler)

    def records(self):
        self._handler.flush()
        if not self.path.exists():
            return []
        return self.path.read_text(encoding="utf-8").splitlines()

    def texts(self):
        return [line.split("|", 1)[1] for line in self.records() if "|" in line]

    def count(self, text):
        return sum(1 for written in self.texts() if written == text)

    def warnings(self):
        return [line for line in self.records() if line.startswith("WARNING|")]

    def close(self):
        self._handler.close()
        self.logger.handlers.clear()


def _fake_handler(handler_logger):
    handler = SimpleNamespace(
        logger=handler_logger,
        config={"soul": {"room_owner": "Joyer"}},
        send_message=MagicMock(),
    )
    handler.key_actions = MagicMock()
    handler.key_actions.switch_to_app.return_value = True
    handler.gesture_handler = MagicMock()
    handler.element_finder = MagicMock()
    handler.element_finder.try_find_element.return_value = None
    return handler


async def _manager(tmp_path, history):
    capture = ChatLogCapture(tmp_path)
    handler_capture = ChatLogCapture(tmp_path, filename="handler.log")
    queue = MessageQueue()
    handler = _fake_handler(handler_capture.logger)
    manager = MessageManager(
        handler=handler,
        message_queue=queue,
        chat_logger_factory=lambda _config: capture.logger,
    )
    handler.gesture_handler.scroll_container_until_element.return_value = (
        "message_list",
        MagicMock(),
        list(history),
    )
    manager._handler = handler
    manager._get_seat_manager = lambda: None
    manager.observe([ANCHOR])
    return manager, queue, capture, handler_capture, handler


@pytest.mark.asyncio
async def test_live_echo_of_backfilled_lines_is_not_logged_twice(tmp_path):
    """P1 对 A/B: backfill dispatch followed by live observe must log once."""
    manager, _queue, capture, _handler_capture, _handler = await _manager(
        tmp_path, [ANCHOR, ALICE, CAROL]
    )
    try:
        await manager.process_missed_messages()
        after_backfill = len(capture.records())

        delta = manager.observe([ANCHOR, ALICE, CAROL])
        await manager.dispatch_intake(delta.new_lines)

        assert capture.count(ALICE) == 1, capture.records()
        assert capture.count(CAROL) == 1, capture.records()
        assert len(capture.records()) == after_backfill == 2, capture.records()
        assert capture.warnings() == [], capture.records()
    finally:
        capture.close()
        _handler_capture.close()


@pytest.mark.asyncio
async def test_live_repeated_new_line_is_logged_twice(tmp_path):
    """P1: a genuinely repeated live line must still be dispatched twice."""
    manager, _queue, capture, _handler_capture, _handler = await _manager(
        tmp_path, []
    )
    try:
        line = "souler[Dave]说：今天天气不错"
        await manager.dispatch_intake([line])
        await manager.dispatch_intake([line])

        assert capture.count(line) == 2, capture.records()
    finally:
        capture.close()
        _handler_capture.close()


@pytest.mark.asyncio
async def test_backfill_path_still_dispatches_new_history_lines(tmp_path):
    """P1: the echo filter must not silence the backfill path itself."""
    manager, _queue, capture, _handler_capture, _handler = await _manager(
        tmp_path, [ANCHOR, ALICE, CAROL]
    )
    try:
        await manager.process_missed_messages()

        assert capture.count(ALICE) == 1, capture.records()
        assert capture.count(CAROL) == 1, capture.records()
        assert len(capture.records()) == 2, capture.records()
    finally:
        capture.close()
        _handler_capture.close()


@pytest.mark.asyncio
async def test_normal_chat_line_is_logged_once_and_not_queued(tmp_path):
    """Smoke: an ordinary chat line still reaches chat.log once, not the queue."""
    manager, _queue, capture, handler_capture, _handler = await _manager(
        tmp_path, []
    )
    try:
        line = "souler[Erin]说：大家晚上好"
        await manager.dispatch_intake([line])

        assert capture.count(line) == 1, capture.records()
        assert not [
            record
            for record in handler_capture.records()
            if "command added to queue" in record
        ], handler_capture.records()
    finally:
        capture.close()
        handler_capture.close()
