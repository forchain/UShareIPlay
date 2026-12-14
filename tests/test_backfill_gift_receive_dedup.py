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


def _snapshot_xml(*contents: str) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(content, {chr(34): "&quot;"})}"/>'
        for content in contents
    )
    return f"<hierarchy>{nodes}</hierarchy>"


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
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    candidate = MagicMock()
    element_finder = MagicMock()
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
    element_finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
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
    """down 扫描途中底部追加新消息：上一屏被挤到中间，仍只收集新行。"""
    assert GestureHandler._rows_new_in_snapshot(
        ["A", "B"], ["ANCHOR", "A", "B", "live"], "down"
    ) == ["ANCHOR", "live"]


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
        _snapshot_xml(GIFT_16666, "souler[Carol]说：最新"),
        _snapshot_xml(ANCHOR, GIFT_16666, "souler[Carol]说：最新", new_live),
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
    ids=["fallback1_head_repeat_real_new_rows", "fallback2_tailmost_match"],
)
def test_fallback_prefers_tailmost_match_over_head_repeat(
    direction, previous, current, new_rows
):
    """兜底从右向左找旧重叠：靠尾同形块是旧重叠，靠头同形块是真实新滚入的行。"""
    snapshots = [_snapshot_xml(*previous), _snapshot_xml(*current)]
    collected = list(previous) + list(new_rows)
    expected = (
        list(reversed(collected)) if direction in ("down", "right") else collected
    )
    assert _scan_values(snapshots, direction) == expected


@pytest.mark.asyncio
async def test_pipeline_fallback_down_keeps_real_new_gift_rows(
    chat_window, monkeypatch
):
    """端到端兜底：旧重叠 [G1,G2] 靠尾，靠头真实新礼物行不得被删，热力值 71106。"""
    snapshots = [
        _snapshot_xml(GIFT_16666, GIFT_9999, GIFT_8888, "souler[Dan]说：上一屏旧消息"),
        _snapshot_xml(
            GIFT_16666,
            GIFT_9999,
            GIFT_8888,
            ANCHOR,
            GIFT_16666,
            GIFT_9999,
            "souler[Dave]说：新来的",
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

