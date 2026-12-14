"""run37 AC-回归-4 探针：#587 受理确认必须先于阻塞的 play_next。

独立构造 NextCommand 依赖，记录事件顺序并断言 ["screen", "play_next"]。
用法：
  PYTHONPATH=<checkout>/src <venv>/python run37_ack_order_probe.py
"""

from __future__ import annotations

import asyncio
import sys
from types import SimpleNamespace

from ushareiplay.adapters.inbound.chat.next import NextCommand
from ushareiplay.modules.playback.use_cases import PlayNext, PlaylistSession
from ushareiplay.modules.shared.message_info import MessageInfo


class _Dispatch:
    def __init__(self, events):
        self.events = events

    def bind_handler(self, _handler):
        return self

    def send_screen_message(self, message, silent=False):
        self.events.append(("screen", message, silent))


class _Driver:
    def __init__(self, events):
        self.events = events

    def play_next(self, query):
        self.events.append(("play_next", query))
        return {"song": "青花瓷", "singer": "周杰伦", "album": "我很忙"}


async def main() -> int:
    events = []
    driver = _Driver(events)
    command = NextCommand(
        SimpleNamespace(
            soul_handler=object(),
            music_handler=driver,
            message_dispatch=_Dispatch(events),
            play_next=PlayNext(
                next_driver=driver, playlist_session=PlaylistSession()
            ),
        )
    )
    await command.do_process(
        MessageInfo(content=":next 青花瓷 周杰伦", nickname="Tester"),
        ["青花瓷", "周杰伦"],
    )
    order = [event[0] for event in events]
    ok = order == ["screen", "play_next"] and events[0][2] is False
    print(f"{'PASS' if ok else 'FAIL'}|AC_REG4_ACK_BEFORE_PLAY_NEXT|order={order}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
