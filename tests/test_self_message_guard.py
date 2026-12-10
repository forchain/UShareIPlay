"""The bot must not execute the room messages it sent itself.

The Soul app renders the bot's own outgoing bubble under the *mentioned* user's
name (`souler[<被@的人>]说：<正文>`), so the chat scanner reads the bot's own
text back as a fresh line spoken by that user. When the mentioned user is the
room owner, that line is a keyword mention — the bot answers itself, and every
answer is another echo of the same shape. The loop sustains itself: 351 echoed
commands on 2026-12-10, 107 chat-window round trips per hour.
"""

import asyncio
import logging

from ushareiplay.adapters.inbound.runtime.chat_intake import strip_sender_wrapper
from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch


def _run(coro):
    return asyncio.run(coro)


class _FakeSoulHandler:
    def __init__(self):
        self.logger = logging.getLogger("test_self_message_guard")
        self.config = {"logging": {"directory": "logs"}}
        self.sent = []

    def send_message(self, message):
        self.sent.append(message)
        return None


class _RecordingKeywordUseCases:
    def __init__(self):
        self.mentions = []

    async def dispatch_mention(self, result, sleep_exempt=False):
        self.mentions.append((result.nickname, result.text))


def _manager(handler):
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue

    queue = MessageQueue()
    manager = MessageManager(handler=handler, message_queue=queue)
    manager._chat_logger = logging.getLogger("test_self_message_guard_chat")
    return manager, queue


def test_strip_sender_wrapper_returns_the_body_of_a_wrapped_line():
    assert strip_sender_wrapper("souler[Joyer]说：notice ... @Joyer") == "notice ... @Joyer"


def test_strip_sender_wrapper_keeps_an_unwrapped_line_intact():
    assert strip_sender_wrapper("notice ... @Joyer") == "notice ... @Joyer"


def test_own_command_echo_is_not_dispatched_when_it_comes_back():
    """The echo of a command comes back attributed to the mentioned user."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    echo = "[19:02:38] notice ... @Joyer"
    dispatch.send_screen_message(echo)

    _run(manager.dispatch_intake([f"souler[Joyer]说：{echo}"], room_owner="Joyer"))

    assert keywords.mentions == []
    assert _run(queue.get_all_messages()) == {}


def test_own_command_response_is_not_dispatched_when_it_comes_back():
    """The command's own reply is an echo too, and it mentions the owner."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    response = "Change notice to 巡检公告. Notice will update in 1 minutes @Joyer"
    dispatch.send_screen_message(response)

    _run(manager.dispatch_intake([f"souler[Joyer]说：{response}"], room_owner="Joyer"))

    assert keywords.mentions == []
    assert _run(queue.get_all_messages()) == {}


def test_backfilled_own_message_is_not_dispatched():
    """The back-fill scroll re-reads the bot's own bubbles from history."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    echo = "[19:02:38] notice ... @Joyer"
    dispatch.send_screen_message(echo)

    _run(
        manager.dispatch_intake(
            [f"souler[Joyer]说：{echo}"], room_owner="Joyer", from_backfill=True
        )
    )

    assert keywords.mentions == []
    assert _run(queue.get_all_messages()) == {}


def test_room_owner_mention_from_a_real_user_is_still_dispatched():
    """The guard must not swallow what the room owner actually typed."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    _run(manager.dispatch_intake(["souler[Joyer]说：@Joyer 把公告改了"], room_owner="Joyer"))

    assert keywords.mentions == [("Joyer", "把公告改了")]


def test_own_message_quoted_back_by_a_user_is_not_dispatched():
    """A user quoting the bot's own message must not make the bot execute it."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    echo = "[19:02:38] notice ... @Joyer"
    dispatch.send_screen_message(echo)

    _run(
        manager.dispatch_intake(
            [f"souler[Joyer]说：「{echo}」 我也要"], room_owner="Joyer"
        )
    )

    assert keywords.mentions == []


def test_suppressed_message_is_not_remembered_as_own():
    """A silent command never reached the room, so its text is still the user's."""
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler)
    manager, queue = _manager(handler)
    manager.configure_message_dispatch(dispatch)
    keywords = _RecordingKeywordUseCases()
    manager.configure_keywords(keywords)

    dispatch.send_screen_message("[19:02:38] notice ... @Joyer", silent=True)

    _run(
        manager.dispatch_intake(
            ["souler[Joyer]说：[19:02:38] notice ... @Joyer"], room_owner="Joyer"
        )
    )

    assert handler.sent == []
    assert keywords.mentions == [("Joyer", "[19:02:38]")]
