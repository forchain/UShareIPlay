"""补漏扫描的物理行去重（#589 GIFT_RECEIVE 同批重复 dispatch）。

`scroll_container_until_element` 每滑一次就追加一整屏 `message_content` 文本，
相邻快照重叠的同一物理行因此被重复送进 `_scan_missed_history`。补漏侧不能靠
同文本合并来补救（屏幕上可能真的有两行相同礼物），所以去重必须发生在还知道
「物理行」的快照层：去掉被下一屏保留下来的旧行，只收集新滚入的行。
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from xml.sax.saxutils import escape

import pytest

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


GIFT_16666 = "恭喜喜欢宫百万在此房间贡献出16666热力值"
GIFT_9999 = "恭喜喜欢宫百万在此房间贡献出9999热力值"
GIFT_8888 = "恭喜喜欢宫百万在此房间贡献出8888热力值"
ANCHOR = "souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪"


def _snapshot_xml(*rows: str | tuple[str, int]) -> str:
    nodes = []
    for row in rows:
        if isinstance(row, tuple):
            content, top = row
            bounds = f' bounds="[0,{top}][400,{top + 40}]"'
        else:
            content, bounds = row, ""
        nodes.append(
            f'<node resource-id="message" text="{escape(content, {chr(34): "&quot;"})}"{bounds}/>'
        )
    return f"<hierarchy>{''.join(nodes)}</hierarchy>"


class _SnapshotDriver:
    """按顺序吐出 page_source 快照；最后一次快照重放直到扫描结束。"""

    def __init__(self, snapshots):
        self._remaining = list(snapshots)
        self._last = snapshots[-1]

    @property
    def page_source(self):
        if self._remaining:
            self._last = self._remaining.pop(0)
        return self._last


def _wire_scan(chat_window, monkeypatch, snapshots):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul",
        {"room_owner": "Joyer", "elements": {"message_content": "message"}},
    )
    handler.driver = _SnapshotDriver(snapshots)
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.send_message = MagicMock()

    container = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 400, "height": 1000}
    )
    candidate = MagicMock()
    element_finder = MagicMock()
    element_finder.is_interrupted.return_value = False
    element_finder.wait_for_element_clickable.return_value = container
    element_finder.find_child_elements.return_value = [candidate]
    element_finder.try_get_attribute.side_effect = (
        lambda _element, attr: ANCHOR if attr == "text" else None
    )
    handler.element_finder = element_finder

    gesture_handler = GestureHandler(handler)
    gesture_handler._perform_swipe = MagicMock(return_value=True)
    handler.gesture_handler = gesture_handler

    manager = chat_window.manager
    manager._handler = handler
    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)
    monkeypatch.setattr(chat_window.command_manager, "notify_gift_receive", AsyncMock())
    manager.observe([ANCHOR])
    return manager


def _critical_lines(chat_window):
    return [call.args[0] for call in chat_window.logger.critical.call_args_list]


async def _queued_contents(chat_window):
    return [
        message.content
        for message in (await chat_window.message_queue.get_all_messages()).values()
    ]


def _logged_lines(chat_window):
    calls = (
        chat_window.logger.info.call_args_list
        + chat_window.logger.critical.call_args_list
    )
    return [call.args[0] for call in calls]


def _scan_values(snapshots, direction):
    """走公开入口扫一遍快照序列，返回收集到的 attribute 值。"""
    element_finder = MagicMock()
    element_finder.is_interrupted.return_value = False
    element_finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 400, "height": 1000}
    )
    element_finder.find_child_elements.return_value = []
    owner = SimpleNamespace(
        driver=_SnapshotDriver(snapshots),
        logger=MagicMock(),
        config=ConfigSectionView(
            "soul",
            {"room_owner": "Joyer", "elements": {"message_content": "message"}},
        ),
        element_finder=element_finder,
    )
    gesture_handler = GestureHandler(owner)
    gesture_handler._perform_swipe = MagicMock(return_value=True)
    _, _, values = gesture_handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction,
        "content-desc|text",
        None,
        max_swipes=10,
        bidirectional=False,
    )
    return values


@pytest.mark.parametrize(
    ("direction", "snapshots", "expected"),
    [
        (
            "down",
            [
                _snapshot_xml("A", "B", "C", "D"),
                _snapshot_xml("E", "A", "B", "C"),
            ],
            ["E", "D", "C", "B", "A"],
        ),
        (
            "right",
            [
                _snapshot_xml("A", "B", "C", "D"),
                _snapshot_xml("E", "A", "B", "C"),
            ],
            ["E", "D", "C", "B", "A"],
        ),
        (
            "up",
            [
                _snapshot_xml("A", "B", "C", "D"),
                _snapshot_xml("C", "D", "E", "F"),
            ],
            ["A", "B", "C", "D", "E", "F"],
        ),
        (
            "left",
            [
                _snapshot_xml("A", "B", "C", "D"),
                _snapshot_xml("C", "D", "E", "F"),
            ],
            ["A", "B", "C", "D", "E", "F"],
        ),
    ],
)
def test_boundary_overlap_is_removed_per_direction(direction, snapshots, expected):
    """四个方向都只在边界上剔除重叠：down/right 去当前尾，up/left 去当前头。"""
    assert _scan_values(snapshots, direction) == expected


@pytest.mark.parametrize(
    ("direction", "previous", "current", "expected"),
    [
        (
            "up",
            ["A", "B", "C"],
            ["C", "A", "B", "C"],
            ["A", "B", "C"],
        ),
        (
            "up",
            ["A", "B", "C", "D"],
            ["D", "D", "B", "C", "D"],
            ["D", "B", "C", "D"],
        ),
        (
            "down",
            ["A", "B", "C", "D"],
            ["A", "B", "X", "A"],
            ["A", "B", "X"],
        ),
    ],
    ids=["ambig_up_repeated_suffix", "ambig_up2_long_repeated", "ambig_down_prefix"],
)
def test_non_boundary_repeated_structure_does_not_drop_real_rows(
    direction, previous, current, expected
):
    """重复结构屏上的同形块不在边界上，不得当成重叠把真实新行删掉。"""
    assert (
        GestureHandler._rows_new_in_snapshot(previous, current, direction) == expected
    )


def test_down_live_message_at_tail_keeps_shifted_overlap_deduped():
    """down 扫描途中底部追加新消息：按 bounds 位移识别出的旧重叠仍被剔除。"""
    snapshots = [
        _snapshot_xml(("A", 0), ("B", 50)),
        _snapshot_xml(("ANCHOR", 700), ("A", 800), ("B", 850), ("live", 950)),
    ]
    assert _scan_values(snapshots, "down") == ["live", "ANCHOR", "B", "A"]


@pytest.mark.asyncio
async def test_overlapping_snapshot_gift_announcement_is_dispatched_once(
    chat_window, monkeypatch
):
    """同一物理礼物公告被相邻两屏同时扫到：只 dispatch 一次、只记一次热力值。"""
    snapshots = [
        _snapshot_xml(GIFT_16666, "souler[Carol]说：最新"),
        _snapshot_xml(ANCHOR, GIFT_16666),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 16666
    assert user.level == 6
    assert _critical_lines(chat_window).count(GIFT_16666) == 1
    assert (await _queued_contents(chat_window)).count("@喜欢宫百万 谢谢") == 1


@pytest.mark.asyncio
async def test_two_identical_gift_announcements_on_one_screen_are_both_dispatched(
    chat_window, monkeypatch
):
    """屏幕上真的有两行相同礼物公告：两条都处理、热力值记两次。"""
    snapshots = [
        _snapshot_xml(GIFT_16666, GIFT_16666, "souler[Carol]说：最新"),
        _snapshot_xml(ANCHOR, GIFT_16666, GIFT_16666),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 33332
    assert _critical_lines(chat_window).count(GIFT_16666) == 2
    assert (await _queued_contents(chat_window)).count("@喜欢宫百万 谢谢") == 2


@pytest.mark.asyncio
async def test_mixed_batch_keeps_genuine_pair_and_drops_overlap_reread(
    chat_window, monkeypatch
):
    """同一批里既有重扫重复（9999 与上一屏重叠），也有屏幕上的真实两行（16666×2）。"""
    snapshots = [
        _snapshot_xml(GIFT_9999, "souler[Carol]说：最新"),
        _snapshot_xml(ANCHOR, GIFT_16666, GIFT_16666, GIFT_9999),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 16666 * 2 + 9999
    assert _critical_lines(chat_window).count(GIFT_16666) == 2
    assert _critical_lines(chat_window).count(GIFT_9999) == 1


@pytest.mark.asyncio
async def test_new_message_arriving_mid_scan_does_not_duplicate_overlap(
    chat_window, monkeypatch
):
    """扫描途中底部又冒出新消息：重叠区仍然只算一次，新消息也不能丢。"""
    new_live = "souler[Dave]说：新来的"
    snapshots = [
        _snapshot_xml((GIFT_16666, 0), ("souler[Carol]说：最新", 50)),
        _snapshot_xml(
            (ANCHOR, 700),
            (GIFT_16666, 800),
            ("souler[Carol]说：最新", 850),
            (new_live, 950),
        ),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 16666
    assert _critical_lines(chat_window).count(GIFT_16666) == 1
    assert _logged_lines(chat_window).count(new_live) == 1


@pytest.mark.asyncio
async def test_same_gift_in_a_later_batch_is_processed_again(chat_window):
    """跨批：同文本礼物在另一批补漏里仍按真实事件处理，不做全局文本去重。"""
    manager = chat_window.manager
    await manager.dispatch_intake([GIFT_16666], room_owner="Joyer", from_backfill=True)
    await manager.dispatch_intake([GIFT_16666], room_owner="Joyer", from_backfill=True)

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 33332
    assert _critical_lines(chat_window).count(GIFT_16666) == 2


@pytest.mark.asyncio
async def test_pipeline_ambig_down_keeps_real_new_gift_rows(
    chat_window, monkeypatch
):
    """端到端：重复结构屏只按尾部边界重叠剔除，真实新滚入的礼物行一条不丢。"""
    snapshots = [
        _snapshot_xml(
            GIFT_16666,
            GIFT_9999,
            "souler[Carol]说：上一屏旧消息一",
            "souler[Dan]说：上一屏旧消息二",
        ),
        _snapshot_xml(GIFT_16666, GIFT_9999, ANCHOR, GIFT_16666),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 2 * 16666 + 2 * 9999
    assert _critical_lines(chat_window).count(GIFT_16666) == 2
    assert _critical_lines(chat_window).count(GIFT_9999) == 2


@pytest.mark.parametrize("direction", ["down", "right"])
@pytest.mark.parametrize(
    ("previous", "current", "new_rows"),
    [
        (
            ["A", "B"],
            ["A", "B", "X", "A", "B", "live"],
            ["A", "B", "X", "live"],
        ),
        (
            ["A", "B", "C"],
            ["A", "B", "C", "X", "A", "B", "C", "live"],
            ["A", "B", "C", "X", "live"],
        ),
    ],
    ids=["geometry1_head_repeat_real_new_rows", "geometry2_tailmost_match"],
)
def test_geometry_prefers_shifted_overlap_over_unshifted_head_repeat(
    direction, previous, current, new_rows
):
    """重叠按 bounds 位移对齐：落在滚动位移上的同形块是旧重叠，头部同形块是新行。"""
    axis = 1 if direction == "down" else 0
    shift = 800 if direction == "down" else 320

    def bounds_at(pos):
        return (0, pos, 400, pos + 40) if axis == 1 else (pos, 0, pos + 40, 400)

    previous_bounds = [bounds_at(index * 20) for index in range(len(previous))]
    current_bounds = []
    overlap_len = len(current) - len(new_rows)
    first_shifted = overlap_len + 1
    for index in range(len(current)):
        pos = (
            shift + (index - first_shifted) * 20
            if index >= first_shifted
            else index * 20
        )
        current_bounds.append(bounds_at(pos))
    assert GestureHandler._rows_new_in_snapshot(
        previous,
        current,
        direction,
        previous_bounds=previous_bounds,
        current_bounds=current_bounds,
        expected_shift=shift,
    ) == new_rows


@pytest.mark.asyncio
async def test_pipeline_fallback_down_keeps_real_new_gift_rows(
    chat_window, monkeypatch
):
    """端到端兜底：旧重叠 [G1,G2] 靠尾，靠头真实新礼物行不得被删，热力值 71106。"""
    snapshots = [
        _snapshot_xml(
            (GIFT_16666, 0),
            (GIFT_9999, 50),
            (GIFT_8888, 100),
            ("souler[Dan]说：上一屏旧消息", 150),
        ),
        _snapshot_xml(
            (GIFT_16666, 0),
            (GIFT_9999, 50),
            (GIFT_8888, 100),
            (ANCHOR, 150),
            (GIFT_16666, 800),
            (GIFT_9999, 850),
            (GIFT_8888, 900),
            ("souler[Dave]说：新来的", 950),
        ),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 2 * (16666 + 9999 + 8888)
    critical = _critical_lines(chat_window)
    assert critical.count(GIFT_16666) == 2
    assert critical.count(GIFT_9999) == 2
    assert critical.count(GIFT_8888) == 2


@pytest.mark.parametrize("direction", ["down", "right"])
def test_residual_tail_repeat_without_overlap_is_kept(direction):
    """#592 探针：无物理重叠时，尾部同形新行不能按文本兜底当成旧重叠删掉。"""
    assert GestureHandler._rows_new_in_snapshot(
        ["A", "B", "C"], ["D", "E", "A", "B", "C", "LIVE"], direction
    ) == ["D", "E", "A", "B", "C", "LIVE"]


@pytest.mark.parametrize("direction", ["down", "right"])
def test_residual_scan_keeps_repeated_tail_rows(direction):
    """#592 探针（公开入口）：无 bounds 时保守保留全部当前屏行，不误删尾段。"""
    snapshots = [
        _snapshot_xml("A", "B", "C"),
        _snapshot_xml("D", "E", "A", "B", "C", "LIVE"),
    ]
    collected = ["A", "B", "C"] + ["D", "E", "A", "B", "C", "LIVE"]
    assert _scan_values(snapshots, direction) == list(reversed(collected))


@pytest.mark.asyncio
async def test_residual_down_pipeline_counts_repeated_tail_gifts(
    chat_window, monkeypatch
):
    """#592 端到端（down）：尾部真实新行与旧屏文本同形时仍各计一次，热力值 74540。"""
    g4 = "恭喜喜欢宫百万在此房间贡献出2222热力值"
    g5 = "恭喜喜欢宫百万在此房间贡献出1212热力值"
    d = "souler[Dan]说：上一屏旧消息"
    live = "souler[Dave]说：新来的"
    snapshots = [
        _snapshot_xml(
            (GIFT_16666, 0),
            (GIFT_9999, 50),
            (GIFT_8888, 100),
            (d, 150),
        ),
        _snapshot_xml(
            (g4, 0),
            (g5, 50),
            (ANCHOR, 100),
            (GIFT_16666, 150),
            (GIFT_9999, 200),
            (GIFT_8888, 250),
            (live, 300),
        ),
    ]
    manager = _wire_scan(chat_window, monkeypatch, snapshots)

    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    assert user.heat_value == 2 * (16666 + 9999 + 8888) + 2222 + 1212
    critical = _critical_lines(chat_window)
    assert critical.count(GIFT_16666) == 2
    assert critical.count(GIFT_9999) == 2
    assert critical.count(GIFT_8888) == 2
    assert critical.count(g4) == 1
    assert critical.count(g5) == 1

