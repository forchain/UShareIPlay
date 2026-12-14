"""run36 黑盒验收探针：GestureHandler 快照重叠剔除（方向 / 同屏重复 / 歧义）。

独立于开发者单测：通过公开入口 `scroll_container_until_element` 用假 driver 快照
序列取证。用法：
  PYTHONPATH=<candidate>/src python run36_snapshot_probe.py
退出码 0 表示全部 PASS；非 0 表示存在 FAIL。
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


def scan(snapshots, direction, max_swipes=30):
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


RESULTS: list[tuple[str, bool, str]] = []


class _Elem:
    def __init__(self, text):
        self.text = text


def scan_target(snapshots, direction, target, max_swipes=30):
    driver = _SnapshotDriver(snapshots)
    config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    element_finder = MagicMock()
    element_finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    element_finder.find_child_elements.return_value = [_Elem(target)]
    element_finder.try_get_attribute.side_effect = (
        lambda e, attr: e.text if attr == "text" else None
    )
    owner = SimpleNamespace(
        driver=driver, logger=MagicMock(), config=config, element_finder=element_finder
    )
    handler = GestureHandler(owner)
    handler._perform_swipe = MagicMock(return_value=True)
    return handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction,
        "text",
        target,
        max_swipes=max_swipes,
        bidirectional=True,
    )


def check(case_id, condition, observed):
    RESULTS.append((case_id, bool(condition), observed))
    print(f"{'PASS' if condition else 'FAIL'}|{case_id}|observed={observed}")


def main():
    # ---- 方向分支：上一屏与当前屏重叠，只应收集新滚入物理行 ----
    # down：向下滑，上一屏前缀 [A,B,C] 保留在当前屏尾部
    v_down = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("E", "A", "B", "C")], "down"
    )
    check(
        "DIR_DOWN_overlap_prefix_at_tail",
        v_down == ["E", "D", "C", "B", "A"],
        v_down,
    )

    # up：向上滑，上一屏后缀 [C,D] 保留在当前屏头部
    v_up = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("C", "D", "E", "F")], "up"
    )
    check(
        "DIR_UP_overlap_suffix_at_head",
        v_up == ["A", "B", "C", "D", "E", "F"],
        v_up,
    )

    # left：向左滑（内容左移、新行右侧进入），上一屏后缀 [C,D] 留在当前屏头部
    v_left = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("C", "D", "E", "F")], "left"
    )
    check(
        "DIR_LEFT_overlap_suffix_at_head",
        v_left == ["A", "B", "C", "D", "E", "F"],
        v_left,
    )

    # right：向右滑（内容右移、新行左侧进入），上一屏前缀 [A,B,C] 留在当前屏尾部
    v_right = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("E", "A", "B", "C")], "right"
    )
    check(
        "DIR_RIGHT_overlap_prefix_at_tail",
        v_right == ["E", "D", "C", "B", "A"],
        v_right,
    )

    # ---- 同一屏内相同文本不得被合并（单屏首帧 + 后续重复同屏） ----
    v_same_down = scan([_snapshot_xml("G", "G", "Carol")], "down")
    check(
        "SAME_SCREEN_duplicates_kept_down",
        sorted(v_same_down) == sorted(["G", "G", "Carol"]),
        v_same_down,
    )
    v_same_up = scan([_snapshot_xml("G", "G", "Carol")], "up")
    check(
        "SAME_SCREEN_duplicates_kept_up",
        v_same_up == ["G", "G", "Carol"],
        v_same_up,
    )

    # ---- 非边界重复结构歧义 ----
    # up：上一屏 [A,B,C] 的后缀 [A,B,C] 在当前屏 [C,A,B,C] 的非头部位置重复出现；
    # 真实重叠只有头部那一个 [C]，正确结果应保留新行 [A,B,C]。
    v_amb_up = scan(
        [_snapshot_xml("A", "B", "C"), _snapshot_xml("C", "A", "B", "C")], "up"
    )
    expected_amb_up = ["A", "B", "C", "A", "B", "C"]
    check(
        "AMBIG_UP_repeated_suffix_non_boundary_must_not_delete_real_rows",
        v_amb_up == expected_amb_up,
        {"observed": v_amb_up, "expected": expected_amb_up},
    )

    # up 另一例（更长的重复块）：上一屏 [A,B,C,D]，当前屏 [D,D,B,C,D]；
    # 真实重叠是头部 [D]，正确结果应保留新行 [D,B,C,D]。
    v_amb_up2 = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("D", "D", "B", "C", "D")],
        "up",
    )
    expected_amb_up2 = ["A", "B", "C", "D", "D", "B", "C", "D"]
    check(
        "AMBIG_UP_2_repeated_structure_must_not_delete_real_rows",
        v_amb_up2 == expected_amb_up2,
        {"observed": v_amb_up2, "expected": expected_amb_up2},
    )

    # down：上一屏 [A,B,C,D]，当前屏 [A,B,X,A]；真实重叠只有尾部 [A]，
    # 正确结果应保留新行 [A,B,X]（反向后的整体序）。
    v_amb_down = scan(
        [_snapshot_xml("A", "B", "C", "D"), _snapshot_xml("A", "B", "X", "A")], "down"
    )
    expected_amb_down = list(reversed(["A", "B", "C", "D", "A", "B", "X"]))
    check(
        "AMBIG_DOWN_non_boundary_prefix_match_must_not_delete_real_rows",
        v_amb_down == expected_amb_down,
        {"observed": v_amb_down, "expected": expected_amb_down},
    )

    # ---- 双向兜底：up 单向扫到边界后切 down 反扫并命中目标 ----
    # down 反扫首屏 [T,C,D] 的真实重叠是上一屏 [C,D,E,F] 的尾部 [C,D]。
    # 若方向分支正确，应只收集新行 [T] 并命中目标；整体收集序 A..F + T。
    key, element, values = scan_target(
        [
            _snapshot_xml("A", "B", "C", "D"),
            _snapshot_xml("B", "C", "D", "E"),
            _snapshot_xml("C", "D", "E", "F"),
            _snapshot_xml("C", "D", "E", "F"),
            _snapshot_xml("C", "D", "E", "F"),
            _snapshot_xml("T", "C", "D"),
        ],
        "up",
        "T",
    )
    expected_rev = ["A", "B", "C", "D", "E", "F", "T"]
    check(
        "REVERSE_SWEEP_up_to_boundary_then_down_finds_target_no_extra_rows",
        key == "message_content"
        and element is not None
        and values == expected_rev,
        {"key": key, "element": getattr(element, "text", None), "values": values, "expected": expected_rev},
    )

    failed = [c for c, ok, _ in RESULTS if not ok]
    print(f"=== SUMMARY === total={len(RESULTS)} passed={len(RESULTS) - len(failed)} failed={len(failed)}")
    if failed:
        print("FAILED_CASES=" + ",".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
