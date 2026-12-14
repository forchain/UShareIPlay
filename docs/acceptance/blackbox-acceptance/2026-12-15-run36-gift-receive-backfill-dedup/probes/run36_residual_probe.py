"""run36 第 3 轮信息项探针（AC-RESIDUAL，不阻断合并）：文本身份方案的残余局限。

场景（协调者第 3 轮 SPEC）：`down` 方向、严格边界不命中、当前屏尾部存在一块
与上一屏头段文本相同、但其实是真实新行的内容；屏内没有真正的旧重叠。
按当前约定（兜底取尾近文本匹配），实现会把这块真实新行当作旧重叠删掉 →
真实新行丢失（热力值少记）。本探针只取证、如实记录，不以退出码判产品对错。

- RESIDUAL-SNAP：previous=[A,B,C]；current=[D,E,A,B,C,LIVE]
  尾部 [A,B,C] 是真实新行（例如重复公告），严格边界因尾部 LIVE 不命中；
  期望保留 [D,E,A,B,C,LIVE]，若实现误删 [A,B,C] 只留 [D,E,LIVE] 即复现。
- RESIDUAL-PIPE：消息链路同理，真实新滚入的 G1,G2,G3 若被当作旧重叠删除，
  热力值少记 G1+G2+G3=35553（方向与 #589 多记相反）。

运行方式：
  PYTHONPATH=<candidate>/src python run36_residual_probe.py
在候选临时检出内（消息链路用例）：
  cp probes/run36_residual_probe.py tests/_acceptance_run36_residual_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q -s tests/_acceptance_run36_residual_probe.py
"""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock
from xml.sax.saxutils import escape

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


def _snapshot_xml(*values: str) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}"/>'
        for v in values
    )
    return f"<hierarchy>{nodes}</hierarchy>"


class _SnapshotDriver:
    def __init__(self, snapshots):
        self._remaining = list(snapshots)
        self._last = snapshots[-1]

    @property
    def page_source(self):
        if self._remaining:
            self._last = self._remaining.pop(0)
        return self._last


def scan(snapshots, direction="down", max_swipes=30):
    driver = _SnapshotDriver(snapshots)
    config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    element_finder = MagicMock()
    element_finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    element_finder.find_child_elements.return_value = []
    owner = SimpleNamespace(
        driver=driver, logger=MagicMock(), config=config, element_finder=element_finder
    )
    handler = GestureHandler(owner)
    handler._perform_swipe = MagicMock(return_value=True)
    _key, _element, values = handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction,
        "content-desc|text",
        None,
        max_swipes=max_swipes,
        bidirectional=False,
    )
    return values


def expected_scan(direction, previous, new_rows):
    collected = list(previous) + list(new_rows)
    return list(reversed(collected)) if direction in ("down", "right") else collected


SNAP_OBSERVED = None
SNAP_EXPECTED = None


def residual_snapshot():
    global SNAP_OBSERVED, SNAP_EXPECTED
    snapshots = [
        _snapshot_xml("A", "B", "C"),
        _snapshot_xml("D", "E", "A", "B", "C", "LIVE"),
    ]
    SNAP_OBSERVED = scan(snapshots, "down")
    SNAP_EXPECTED = expected_scan(
        "down", ["A", "B", "C"], ["D", "E", "A", "B", "C", "LIVE"]
    )
    reproduced = SNAP_OBSERVED == expected_scan(
        "down", ["A", "B", "C"], ["D", "E", "LIVE"]
    )
    print(
        "RESIDUAL-SNAP|"
        f"reproduced={reproduced}|observed={SNAP_OBSERVED}|expected={SNAP_EXPECTED}"
    )
    return reproduced


# ---- pytest 用例（复制进候选临时检出 tests/ 后执行） ----
try:
    import pytest
    from unittest.mock import AsyncMock
except ImportError:  # 直接以脚本运行时不依赖 pytest
    pytest = None


def test_residual_snapshot():
    assert residual_snapshot() is True


if pytest is not None:
    G1 = "恭喜喜欢宫百万在此房间贡献出16666热力值"
    G2 = "恭喜喜欢宫百万在此房间贡献出9999热力值"
    G3 = "恭喜喜欢宫百万在此房间贡献出8888热力值"
    G4 = "恭喜喜欢宫百万在此房间贡献出2222热力值"
    G5 = "恭喜喜欢宫百万在此房间贡献出1212热力值"
    LIVE = "souler[Dave]说：新来的"
    ANCHOR = "souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪"
    D = "souler[Dan]说：上一屏旧消息"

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
    async def test_residual_down_repeated_tail_block_is_real_new_rows(
        chat_window, monkeypatch
    ):
        handler = chat_window.handler
        handler.config = ConfigSectionView(
            "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
        )
        handler.driver = _Driver(
            [
                _xml(G1, G2, G3, D),
                _xml(G4, G5, ANCHOR, G1, G2, G3, LIVE),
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
        monkeypatch.setattr(
            chat_window.command_manager, "notify_gift_receive", AsyncMock()
        )
        manager.observe([ANCHOR])

        await manager.process_missed_messages()

        user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
        critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
        expected = 2 * (16666 + 9999 + 8888) + 2222 + 1212  # 74540
        observed = user.heat_value
        print(
            "RESIDUAL-PIPE|"
            f"observed_heat={observed}|expected_heat={expected}|"
            f"delta={observed - expected}|"
            f"G1={critical.count(G1)} G2={critical.count(G2)} G3={critical.count(G3)} "
            f"G4={critical.count(G4)} G5={critical.count(G5)}"
        )
        assert critical.count(G4) == 1
        assert critical.count(G5) == 1
        assert observed in (expected, 38987)


if __name__ == "__main__":
    reproduced = residual_snapshot()
    print(f"RESIDUAL_SNAP_REPRODUCED={reproduced}")
    sys.exit(0)
