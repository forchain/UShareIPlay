"""run36 黑盒验收探针（端到端）：非边界重复块歧义导致真实新行丢失。

场景（direction=down，补漏扫描实际方向）：
  上一屏 [A, B, C, D]；下滑后真实保留的重叠只有上一屏前缀 [A] 位于当前屏尾部，
  新滚入行是 [A, B, ANCHOR]（当前屏 = [A, B, ANCHOR, A]）。
  物理上 A、B 各出现两次，期望热力值 = 2*16666 + 2*9999 = 53330。
  若实现按全位置最长匹配把当前屏头部 [A, B] 当成重叠块删掉，只收集到
  [ANCHOR, A]，新滚入的 B 被误删 → 实际只计 43331。

运行方式（在候选临时检出内）：
  cp probes/run36_ambiguity_pipeline_probe.py tests/_acceptance_run36_ambiguity_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q tests/_acceptance_run36_ambiguity_probe.py
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from xml.sax.saxutils import escape

import pytest

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


A = "恭喜喜欢宫百万在此房间贡献出16666热力值"
B = "恭喜喜欢宫百万在此房间贡献出9999热力值"
C = "souler[Carol]说：上一屏旧消息一"
D = "souler[Dan]说：上一屏旧消息二"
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
async def test_ambig_down_repeated_prefix_drops_real_new_gift(chat_window, monkeypatch):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    handler.driver = _Driver([_xml(A, B, C, D), _xml(A, B, ANCHOR, A)])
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
    expected = 2 * 16666 + 2 * 9999  # 53330
    assert user.heat_value == expected, (
        f"heat observed={user.heat_value}, expected={expected} "
        "(新滚入的 +9999 礼物行被非边界重叠匹配误删)"
    )
