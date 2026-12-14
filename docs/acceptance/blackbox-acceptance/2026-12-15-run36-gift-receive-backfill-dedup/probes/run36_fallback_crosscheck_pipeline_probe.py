"""run36 第 3 轮独立交叉验证探针（AC-FALLBACK-3）：不同礼物值与布局的兜底端到端。

与既有 `run36_fallback_pipeline_probe.py` 独立构造：
  上一屏 [G4=+22222, G5=+1212, D, G6=+5555]
  当前屏 [G4, G5, D, G6, ANCHOR, G4, G5, D, G6, LIVE]
    - 尾部 LIVE 挤开旧重叠 → 严格边界不命中
    - 靠头 [G4,G5,D,G6] 为真实新滚入行，靠尾位置 5 的 [G4,G5,D,G6] 为旧重叠
  期望：真实新滚入三礼物行不丢，热力值 = 2*(22222+1212+5555) = 57978，
  三条公告 critical 各 2 次；若兜底误删靠头块则 heat=28989（少记 28989）。

运行方式（在候选临时检出内）：
  cp probes/run36_fallback_crosscheck_pipeline_probe.py tests/_acceptance_run36_cc_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q tests/_acceptance_run36_cc_probe.py
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from xml.sax.saxutils import escape

import pytest

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


G4 = "恭喜喜欢宫百万在此房间贡献出22222热力值"
G5 = "恭喜喜欢宫百万在此房间贡献出1212热力值"
G6 = "恭喜喜欢宫百万在此房间贡献出5555热力值"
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
async def test_fallback_crosscheck_down_keeps_real_new_gift_rows(
    chat_window, monkeypatch
):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    handler.driver = _Driver(
        [
            _xml(G4, G5, D, G6),
            _xml(G4, G5, D, G6, ANCHOR, G4, G5, D, G6, LIVE),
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
    expected = 2 * (22222 + 1212 + 5555)  # 57978
    assert user.heat_value == expected, (
        f"heat observed={user.heat_value}, expected={expected} "
        f"(critical G4={critical.count(G4)} G5={critical.count(G5)} G6={critical.count(G6)})"
    )
    assert critical.count(G4) == 2
    assert critical.count(G5) == 2
    assert critical.count(G6) == 2
