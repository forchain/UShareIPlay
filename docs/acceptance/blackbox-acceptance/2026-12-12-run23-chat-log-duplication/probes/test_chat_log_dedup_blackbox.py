"""Independent black-box probe for run23 chat.log duplication acceptance.

Only public seams are used: MessageManager.observe / process_missed_messages,
the public MessageManager constructor, MessageQueue, and a recording chat logger.
No product source or developer-authored test was read to build this probe.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue

ROOM_OWNER = "Joyer"


class RecordingChatLog:
    """Stands in for the public chat.log channel and records every write."""

    def __init__(self):
        self.records = []

    def _record(self, level, message):
        self.records.append((level, str(message)))

    def debug(self, message, *args, **kwargs):
        self._record("debug", message)

    def info(self, message, *args, **kwargs):
        self._record("info", message)

    def warning(self, message, *args, **kwargs):
        self._record("warning", message)

    def critical(self, message, *args, **kwargs):
        self._record("critical", message)

    def texts(self):
        return [text for _, text in self.records]

    def count(self, text):
        return sum(1 for written in self.texts() if written == text)

    def level_count(self, level):
        return sum(1 for written_level, _ in self.records if written_level == level)


def _handler():
    return SimpleNamespace(
        logger=MagicMock(),
        config={"soul": {"room_owner": ROOM_OWNER}},
        send_message=MagicMock(),
    )


def _wire_backfill(manager, handler, history_lines):
    handler.key_actions = MagicMock()
    handler.key_actions.switch_to_app.return_value = True
    handler.gesture_handler = MagicMock()
    handler.gesture_handler.scroll_container_until_element.return_value = (
        "message_list",
        MagicMock(),
        list(history_lines),
    )
    handler.element_finder = MagicMock()
    handler.element_finder.try_find_element.return_value = None
    manager._handler = handler
    manager._get_seat_manager = lambda: None


async def _harness(history_lines, anchor):
    queue = MessageQueue()
    manager = MessageManager(handler=_handler(), message_queue=queue)
    chat_log = RecordingChatLog()
    manager._chat_logger = chat_log
    _wire_backfill(manager, manager._handler, history_lines)
    manager.observe([anchor])
    return manager, queue, chat_log


@pytest.mark.asyncio
async def test_two_backfill_rounds_write_and_enqueue_each_message_once():
    anchor = "souler[Bob]说：anchor"
    history = [
        anchor,
        "souler[Alice]说：:info",
        "souler[Carol]说：:seat",
    ]
    manager, queue, chat_log = await _harness(history, anchor)

    first = await manager.process_missed_messages()
    writes_after_first = len(chat_log.records)
    queued_after_first = queue.get_queue_size()
    second = await manager.process_missed_messages()

    missed = {"souler[Alice]说：:info", "souler[Carol]说：:seat"}
    assert first == {":info", ":seat"}, first
    assert second == set(), second
    for line in missed:
        assert chat_log.count(line) == 1, (line, chat_log.records)
    assert writes_after_first == len(chat_log.records) == 2, chat_log.records
    assert queued_after_first == queue.get_queue_size() == 2, (
        queued_after_first,
        queue.get_queue_size(),
    )
    assert chat_log.level_count("warning") == 0, chat_log.records


@pytest.mark.asyncio
async def test_same_text_at_two_positions_in_one_scan_dispatches_twice():
    anchor = "souler[Bob]说：anchor"
    duplicated = "souler[Alice]说：:info"
    history = [anchor, duplicated, duplicated]
    manager, queue, chat_log = await _harness(history, anchor)

    await manager.process_missed_messages()

    assert chat_log.count(duplicated) == 2, chat_log.records
    assert queue.get_queue_size() == 2, queue.get_queue_size()
    assert chat_log.level_count("warning") == 0, chat_log.records
