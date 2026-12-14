"""run36 第 2 轮黑盒验收探针（AC-FALLBACK-3）：兜底路径不得重新引入 #589 症状。

端到端（MessageManager.process_missed_messages，direction=down）：
  上一屏 [G1=+16666, G2=+9999, G3=+8888, D]
  当前屏 [G1, G2, G3, ANCHOR, G1, G2, LIVE]
     - 尾部被扫描途中追加的 LIVE 行挤开 → 严格边界 size 1..4 全部不命中
     - 屏内 [G1,G2,G3] 同时出现在靠头（真实新滚入礼物行）与位置 4（旧重叠前缀）
  兜底取第一个匹配会把靠头的真实新礼物行 [G1,G2,G3] 整块删掉，只留下旧重叠
  [G1,G2] → 丢掉真实新滚入的 G3(+8888)，热力值 62218 vs 期望 71106。

运行方式（在候选临时检出内）：
  cp probes/run36_fallback_pipeline_probe.py tests/_acceptance_run36_fallback_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q tests/_acceptance_run36_fallback_probe.py
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from xml.sax.saxutils import escape

import pytest

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


G1 = "恭喜喜欢宫百万在此房间贡献出16666热力值"
G2 = "恭喜喜欢宫百万在此房间贡献出9999热力值"
G3 = "恭喜喜欢宫百万在此房间贡献出8888热力值"
D = "souler[Dan]说：上一屏旧消息"
LIVE = "souler[Dave]说：新来的"
ANCHOR = "souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪"


def _xml(*contents):
    nodes = "".join(
        f'<node resource-id="message" text="{escape(c, {chr(34): "&quot;"})}"/>'
        for c in contents
    )
    return f"<hierarchy>{nodes}</hierarchy>"


class _Driver:
    def __init__(self, snapshots):
        self._queue = list(snapshots)
        self._last = snapshots[-1]

    @property
    def page_source(self):
        if self._queue:
            self._last = self._queue.pop(0)
        return self._last


@pytest.mark.asyncio
async def test_fallback_down_repeated_gift_prefix_keeps_real_new_gift_rows(
    chat_window, monkeypatch
):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    handler.driver = _Driver(
        [
            _xml(G1, G2, G3, D),
            _xml(G1, G2, G3, ANCHOR, G1, G2, LIVE),
        ]
    )
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.send_message = MagicMock()

    container = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    candidate = MagicMock()
    finder = MagicMock()
    finder.wait_for_element_clickable.return_value = container
    finder.find_child_elements.return_value = [candidate]
    finder.try_get_attribute.side_effect = (
        lambda _e, attr: ANCHOR if attr == "text" else None
    )
    handler.element_finder = finder

    gesture = GestureHandler(handler)
    gesture._perform_swipe = MagicMock(return_value=True)
    handler.gesture_handler = gesture

    manager = chat_window.manager
    manager._handler = handler
    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)
    monkeypatch.setattr(chat_window.command_manager, "notify_gift_receive", AsyncMock())
    manager.observe([ANCHOR])

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
    expected = 2 * (16666 + 9999 + 8888)  # 71106
    assert user.heat_value == expected, (
        f"heat observed={user.heat_value}, expected={expected} "
        f"(critical G1={critical.count(G1)} G2={critical.count(G2)} G3={critical.count(G3)})"
    )
    assert critical.count(G1) == 2
    assert critical.count(G2) == 2
    assert critical.count(G3) == 2
