"""run37 黑盒验收探针：端到端 MessageManager 补漏链路（AC-RESIDUAL-2 / AC-回归）。

独立编写：复用仓库测试台的 `chat_window` fixture 仅作为装配宿主，自建快照序列与
断言；不复用开发者测试用例。

在候选临时检出内运行：
  cp probes/run37_pipeline_probe.py tests/_acceptance_run37_pipeline_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q -s tests/_acceptance_run37_pipeline_probe.py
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
G4 = "恭喜喜欢宫百万在此房间贡献出2222热力值"
G5 = "恭喜喜欢宫百万在此房间贡献出1212热力值"
ANCHOR = "souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪"
D = "souler[Dan]说：上一屏旧消息"
LIVE = "souler[Dave]说：新来的"
GIFT_OTHER = "恭喜喜欢宫百万在此房间贡献出12345热力值"


def _xml_plain(*contents: str) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(c, {chr(34): "&quot;"})}"/>'
        for c in contents
    )
    return f"<hierarchy>{nodes}</hierarchy>"


def _xml_y(*rows: tuple[str, int]) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(c, {chr(34): "&quot;"})}" '
        f'bounds="[0,{top}][400,{top + 40}]"/>'
        for c, top in rows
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


def _wire(chat_window, monkeypatch, snapshots):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    handler.driver = _Driver(snapshots)
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.send_message = MagicMock()

    container = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 400, "height": 1000}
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
    return manager


def _critical(chat_window) -> list[str]:
    return [call.args[0] for call in chat_window.logger.critical.call_args_list]


async def _queued(chat_window) -> list[str]:
    messages = await chat_window.message_queue.get_all_messages()
    return [m.content for m in messages.values()]


@pytest.mark.asyncio
async def test_ac_residual_2_exact_brief_scenario_no_bounds(chat_window, monkeypatch):
    """AC-RESIDUAL-2：期望热力值 74540（= 2*(G1+G2+G3)+G4+G5），全部 8 条礼物行各派发。"""
    manager = _wire(
        chat_window,
        monkeypatch,
        [
            _xml_plain(G1, G2, G3, D),
            _xml_plain(G4, G5, ANCHOR, G1, G2, G3, LIVE),
        ],
    )
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    thanks = await _queued(chat_window)
    observed_heat = user.heat_value
    counts = {name: critical.count(text) for name, text in
              (("G1", G1), ("G2", G2), ("G3", G3), ("G4", G4), ("G5", G5))}
    print(
        "AC-RESIDUAL-2|"
        f"observed_heat={observed_heat}|expected_heat=74540|"
        f"delta={observed_heat - 74540}|counts={counts}|"
        f"thanks={thanks.count('@喜欢宫百万 谢谢')}"
    )
    assert observed_heat == 74540, f"heat observed={observed_heat}"
    # 74540 的算术要求 G1/G2/G3 各被处理 2 次（首屏 1 次 + 尾部真实新行 1 次）
    assert counts["G1"] == 2, counts
    assert counts["G2"] == 2, counts
    assert counts["G3"] == 2, counts
    assert counts["G4"] == 1, counts
    assert counts["G5"] == 1, counts
    assert thanks.count("@喜欢宫百万 谢谢") == 8


@pytest.mark.asyncio
async def test_ac_residual_2_with_bounds(chat_window, monkeypatch):
    """AC-RESIDUAL-2（带 bounds，生产式 page_source）：尾部真实新行不被几何误删。"""
    manager = _wire(
        chat_window,
        monkeypatch,
        [
            _xml_y((G1, 0), (G2, 60), (G3, 120), (D, 180)),
            _xml_y(
                (G4, 0),
                (G5, 60),
                (ANCHOR, 120),
                (G1, 180),
                (G2, 240),
                (G3, 300),
                (LIVE, 360),
            ),
        ],
    )
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    print(
        "AC-RESIDUAL-2-BOUNDS|"
        f"observed_heat={user.heat_value}|expected_heat=74540|"
        f"G1={critical.count(G1)} G2={critical.count(G2)} G3={critical.count(G3)} "
        f"G4={critical.count(G4)} G5={critical.count(G5)}"
    )
    assert user.heat_value == 74540
    assert critical.count(G1) == 2
    assert critical.count(G2) == 2
    assert critical.count(G3) == 2
    assert critical.count(G4) == 1
    assert critical.count(G5) == 1


@pytest.mark.asyncio
async def test_ac_regression1_strict_boundary_overlap_single_dispatch(
    chat_window, monkeypatch
):
    """AC-回归-1 / #589：严格边界重叠的同一物理礼物行只派发一次。"""
    manager = _wire(
        chat_window,
        monkeypatch,
        [
            _xml_plain(GIFT_OTHER, "souler[Carol]说：最新"),
            _xml_plain(ANCHOR, GIFT_OTHER),
        ],
    )
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    thanks = await _queued(chat_window)
    print(
        "AC-REG1-STRICT|"
        f"observed_heat={user.heat_value}|GIFT_count={critical.count(GIFT_OTHER)}|"
        f"thanks={thanks.count('@喜欢宫百万 谢谢')}"
    )
    assert user.heat_value == 12345
    assert critical.count(GIFT_OTHER) == 1
    assert thanks.count("@喜欢宫百万 谢谢") == 1


@pytest.mark.asyncio
async def test_ac_regression1_bounds_shifted_overlap_single_dispatch(
    chat_window, monkeypatch
):
    """AC-回归-1：严格边界不命中但 bounds 位移真实的旧重叠仍被剔除（只派发一次）。"""
    manager = _wire(
        chat_window,
        monkeypatch,
        [
            _xml_y((GIFT_OTHER, 0), ("souler[Carol]说：最新", 50)),
            _xml_y(
                (ANCHOR, 700),
                (GIFT_OTHER, 800),
                ("souler[Carol]说：最新", 850),
                (LIVE, 950),
            ),
        ],
    )
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    logged = _critical(chat_window) + [
        c.args[0] for c in chat_window.logger.info.call_args_list
    ]
    print(
        "AC-REG1-BOUNDS|"
        f"observed_heat={user.heat_value}|GIFT_count={critical.count(GIFT_OTHER)}|"
        f"live_count={logged.count(LIVE)}"
    )
    assert user.heat_value == 12345
    assert critical.count(GIFT_OTHER) == 1
    assert logged.count("souler[Carol]说：最新") == 1
    assert logged.count(LIVE) == 1


@pytest.mark.asyncio
async def test_ac_regression3_same_screen_duplicate_kept(chat_window, monkeypatch):
    """AC-回归-3：同屏两条相同礼物公告都处理（不得全局去重）。"""
    manager = _wire(
        chat_window,
        monkeypatch,
        [
            _xml_plain(GIFT_OTHER, GIFT_OTHER, "souler[Carol]说：最新"),
            _xml_plain(ANCHOR, GIFT_OTHER, GIFT_OTHER),
        ],
    )
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    thanks = await _queued(chat_window)
    print(
        "AC-REG3-SAME-SCREEN|"
        f"observed_heat={user.heat_value}|GIFT_count={critical.count(GIFT_OTHER)}|"
        f"thanks={thanks.count('@喜欢宫百万 谢谢')}"
    )
    assert user.heat_value == 24690
    assert critical.count(GIFT_OTHER) == 2
    assert thanks.count("@喜欢宫百万 谢谢") == 2


@pytest.mark.asyncio
async def test_ac_regression3_cross_batch_repeat_processed_twice(chat_window):
    """AC-回归-3：跨批同文本礼物再次处理。"""
    manager = chat_window.manager
    await manager.dispatch_intake([GIFT_OTHER], room_owner="Joyer", from_backfill=True)
    await manager.dispatch_intake([GIFT_OTHER], room_owner="Joyer", from_backfill=True)

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = _critical(chat_window)
    print(
        "AC-REG3-CROSS-BATCH|"
        f"observed_heat={user.heat_value}|GIFT_count={critical.count(GIFT_OTHER)}"
    )
    assert user.heat_value == 24690
    assert critical.count(GIFT_OTHER) == 2
