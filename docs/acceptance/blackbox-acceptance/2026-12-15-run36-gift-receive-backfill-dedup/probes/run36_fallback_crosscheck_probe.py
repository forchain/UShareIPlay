"""run36 第 3 轮独立交叉验证探针：down/right 屏内兜底（AC-FALLBACK-1/2）。

与既有 `run36_fallback_probe.py` 独立构造（不同行数/不同块长/新布局），
通过公开入口 `scroll_container_until_element` 用假 driver 快照序列取证：

- CC1：屏内旧重叠靠尾（被尾部 live 挤离边界）+ 靠头真实新行 [X,Y]；
  兜底应删掉靠尾旧重叠 [P,Q,R] 而非真实新行。
- CC2：屏内同时存在靠头真实新行 [P,Q,R,S] 与靠尾旧重叠 [P,Q,R,S]（更长块），
  兜底应删靠尾匹配，保留靠头真实新行。
- CC3：兜底中同位置只匹配到部分前缀（旧重叠被截断为 [P,Q]），
  同位最长匹配应删除 [P,Q] 且不丢新行 [M]。
用法：
  PYTHONPATH=<candidate>/src python run36_fallback_crosscheck_probe.py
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


def expected_scan(direction, previous, new_rows):
    collected = list(previous) + list(new_rows)
    return list(reversed(collected)) if direction in ("down", "right") else collected


RESULTS: list[tuple[str, bool, str]] = []


def check(case_id, condition, observed):
    RESULTS.append((case_id, bool(condition), observed))
    print(f"{'PASS' if condition else 'FAIL'}|{case_id}|observed={observed}")


def main():
    # CC1：previous=[P,Q,R]；current=[X,Y,P,Q,R,live]
    # 严格边界不命中（尾 [R,live] 等）；靠尾旧重叠 [P,Q,R] 在位置 2，
    # 靠头 X,Y 为真实新行 → 期望新行 [X,Y,live]。
    for direction in ("down", "right"):
        snapshots = [
            _snapshot_xml("P", "Q", "R"),
            _snapshot_xml("X", "Y", "P", "Q", "R", "live"),
        ]
        observed = scan(snapshots, direction)
        expected = expected_scan(direction, ["P", "Q", "R"], ["X", "Y", "live"])
        check(
            f"CC1_{direction}_tail_overlap_only",
            observed == expected,
            {"observed": observed, "expected": expected},
        )

    # CC2：previous=[P,Q,R,S]；current=[P,Q,R,S,M,P,Q,R,S,T]
    # 靠头 [P,Q,R,S] 为真实新行（重复公告），靠尾 [P,Q,R,S] 为旧重叠（被 T 挤离边界）
    # → 期望新行 [P,Q,R,S,M,T]。
    for direction in ("down", "right"):
        snapshots = [
            _snapshot_xml("P", "Q", "R", "S"),
            _snapshot_xml("P", "Q", "R", "S", "M", "P", "Q", "R", "S", "T"),
        ]
        observed = scan(snapshots, direction)
        expected = expected_scan(
            direction, ["P", "Q", "R", "S"], ["P", "Q", "R", "S", "M", "T"]
        )
        check(
            f"CC2_{direction}_long_block_head_repeat_vs_tail_overlap",
            observed == expected,
            {"observed": observed, "expected": expected},
        )

    # CC3：previous=[P,Q,R]；current=[M,P,Q,live]
    # 尾部 live 挤开旧重叠，靠尾只保留前缀 [P,Q]（同位部分匹配）；
    # 期望新行 [M,live]。
    for direction in ("down", "right"):
        snapshots = [
            _snapshot_xml("P", "Q", "R"),
            _snapshot_xml("M", "P", "Q", "live"),
        ]
        observed = scan(snapshots, direction)
        expected = expected_scan(direction, ["P", "Q", "R"], ["M", "live"])
        check(
            f"CC3_{direction}_partial_tail_prefix",
            observed == expected,
            {"observed": observed, "expected": expected},
        )

    failed = [c for c, ok, _ in RESULTS if not ok]
    print(
        f"=== SUMMARY === total={len(RESULTS)} passed={len(RESULTS) - len(failed)} failed={len(failed)}"
    )
    if failed:
        print("FAILED_CASES=" + ",".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
