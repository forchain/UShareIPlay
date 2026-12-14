"""Independent black-box probe for issue #583 (run31 N3).

Only public seams are used: ``MessageManager(handler=..., message_queue=...)``,
``observe()`` / ``process_missed_messages()`` / ``dispatch_intake()``,
``MessageQueue``, and a recording chat-log channel. No product test module is
imported, so this probe reproduces the production wiring instead of the
developer-authored fixtures.

N3 symptom: a system announcement that carries no ``souler[...]说：`` wrapper
reaches ``chat.log`` twice. Two independent shapes are exercised:

1. realtime path dispatches the announcement first; the backfill path then
   dispatches the same content because its already-dispatched snapshot was
   taken before the yielding ``await resolve_room_owner()`` (the #583 race);
2. one backfill batch already contains the same system announcement twice.

Expected (fixed) behaviour: each physical system announcement is written once.
Before the fix both tests fail with two writes — that failure IS the negative
control for #583.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue

ROOM_OWNER = "Joyer"
ANCHOR = "souler[Bob]说：anchor"
ANNOUNCEMENT = "【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>"


class RecordingChatLog:
    """Stands in for the public chat.log channel and records every write."""

    def __init__(self):
        self.records = []

    def _record(self, level, message, *args, **kwargs):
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
    manager._handler = handler
    manager._get_seat_manager = lambda: None


def _new_window(history_lines):
    queue = MessageQueue()
    handler = _handler()
    manager = MessageManager(handler=handler, message_queue=queue)
    chat_log = RecordingChatLog()
    manager._chat_logger = chat_log
    _wire_backfill(manager, handler, history_lines)
    manager.observe([ANCHOR])
    return manager, queue, chat_log


@pytest.mark.asyncio
async def test_realtime_then_backfill_writes_announcement_once():
    """#583 race: realtime dispatch lands inside the backfill snapshot window."""
    manager, _queue, chat_log = _new_window([ANCHOR, ANNOUNCEMENT])

    async def dispatch_realtime_then_return_owner():
        # The already-dispatched snapshot is taken BEFORE this await. A realtime
        # dispatch landing here is exactly the yield window described in #583.
        await manager.dispatch_intake([ANNOUNCEMENT], room_owner=ROOM_OWNER)
        return ROOM_OWNER

    manager.resolve_room_owner = dispatch_realtime_then_return_owner

    await manager.process_missed_messages()

    assert chat_log.count(ANNOUNCEMENT) == 1, chat_log.records


@pytest.mark.asyncio
async def test_same_batch_duplicate_announcement_writes_once():
    """#583 same-batch shape: one backfill scan contains the announcement twice."""
    manager, _queue, chat_log = _new_window([ANCHOR, ANNOUNCEMENT, ANNOUNCEMENT])

    await manager.process_missed_messages()

    assert chat_log.count(ANNOUNCEMENT) == 1, chat_log.records


@pytest.mark.asyncio
async def test_two_real_user_lines_in_one_backfill_batch_both_dispatch():
    """Guard: two genuinely identical user lines must NOT be merged by text."""
    line = "souler[Joyer]说：在"
    manager, _queue, chat_log = _new_window([ANCHOR, line, line])

    await manager.process_missed_messages()

    assert chat_log.count(line) == 2, chat_log.records
