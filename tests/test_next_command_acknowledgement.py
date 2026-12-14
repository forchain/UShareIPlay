"""#587：`:next` 受理后立刻回执，不能等阻塞的 UI 入队跑完。

`play_next` 在 Appium 搜索入队链路上同步阻塞约 20s，结果消息只能在它返回后
生成。用户需要先看到一条表达「已受理」的确认，再等结果；本文件把确认与
阻塞驱动之间的先后顺序钉死。
"""

from types import SimpleNamespace

import pytest

from ushareiplay.adapters.inbound.chat.next import NextCommand
from ushareiplay.modules.playback.use_cases import PlayNext, PlaylistSession
from ushareiplay.modules.shared.message_info import MessageInfo


class _RecordingDispatch:
    def __init__(self, events):
        self.events = events

    def bind_handler(self, _handler):
        return self

    def send_screen_message(self, message, silent=False):
        self.events.append(("screen", message, silent))


class _BlockingNextDriver:
    """Stands in for the Appium-bound `play_next`; records when it starts."""

    def __init__(self, events):
        self.events = events

    def play_next(self, query):
        self.events.append(("play_next", query))
        return {"song": "No, No, No", "singer": "The Chanters", "album": "Doo Wop Book"}


def _command(events):
    driver = _BlockingNextDriver(events)
    return NextCommand(
        SimpleNamespace(
            soul_handler=object(),
            music_handler=driver,
            message_dispatch=_RecordingDispatch(events),
            play_next=PlayNext(
                next_driver=driver,
                playlist_session=PlaylistSession(),
            ),
        )
    )


@pytest.mark.asyncio
async def test_next_confirms_before_the_blocking_playback_starts():
    events = []
    command = _command(events)

    await command.do_process(
        MessageInfo(content=":next No, No, No, Pt. 1", nickname="Tate"),
        ["No,", "No,", "No,", "Pt.", "1"],
    )

    assert [event[0] for event in events] == ["screen", "play_next"]
    _kind, text, silent = events[0]
    assert "No, No, No, Pt. 1" in text
    assert text.endswith("@Tate")
    assert silent is False


@pytest.mark.asyncio
async def test_next_confirmation_is_sent_only_once_when_the_dispatch_retries():
    events = []
    command = _command(events)
    message_info = MessageInfo(content=":next 晴天", nickname="Tate")

    await command.do_process(message_info, ["晴天"])
    await command.do_process(message_info, ["晴天"])

    assert [event[0] for event in events] == ["screen", "play_next", "play_next"]


@pytest.mark.asyncio
async def test_next_confirmation_carries_the_silent_flag():
    events = []
    command = _command(events)

    await command.do_process(
        MessageInfo(content="/next 晴天", nickname="Tate", silent=True), ["晴天"]
    )

    assert events[0][0] == "screen"
    assert events[0][2] is True


@pytest.mark.asyncio
async def test_next_confirmation_describes_skipping_without_a_query():
    events = []
    command = _command(events)

    await command.do_process(MessageInfo(content=":next", nickname="Tate"), [])

    _kind, text, _silent = events[0]
    assert "下一首" in text
    assert text.endswith("@Tate")
