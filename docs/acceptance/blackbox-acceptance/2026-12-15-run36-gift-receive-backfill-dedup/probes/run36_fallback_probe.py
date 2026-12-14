"""run36 第 2 轮黑盒验收探针：down/right 屏内兜底路径（AC-FALLBACK-1/2）。

独立于开发者单测：通过公开入口 `scroll_container_until_element` 用假 driver
快照序列取证。两条用例都构造「严格边界不命中 → 触发屏内兜底」：

- FALLBACK1：兜底路径不得删掉屏内靠头的真实新行（重复公告/连发同文本）；
  真正的旧重叠在靠尾位置（被扫描途中底部追加的 live 行挤离尾部边界）。
- FALLBACK2：屏内有两处相同块（靠头真实新行 + 靠尾旧重叠），兜底必须优先
  删除最靠近尾部的匹配；当前实现取第一个匹配（靠头）→ 删掉真实新行。

用法：
  PYTHONPATH=<candidate>/src python run36_fallback_probe.py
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
    """扫描收集序与 `scroll_container_until_element` 的返回顺序对齐。"""
    collected = list(previous) + list(new_rows)
    return list(reversed(collected)) if direction in ("down", "right") else collected


def check(case_id, condition, observed):
    RESULTS.append((case_id, bool(condition), observed))
    print(f"{'PASS' if condition else 'FAIL'}|{case_id}|observed={observed}")


RESULTS: list[tuple[str, bool, str]] = []


def main():
    # ---- AC-FALLBACK-1：兜底不得误删真实新行 ----
    # previous=[A,B]，current=[A,B,X,A,B,live]。
    # 严格边界：尾部 [B,live]/[live] 与 previous 前缀不匹配 → 兜底触发。
    # 真实重叠是靠尾的 [A,B]（被底部追加的 live 挤离尾部边界）；
    # 靠头的 [A,B] 是真实新行（例如用户连发/重复公告），必须保留。
    # 正确新行 = [A,B,X,live]；当前实现兜底从位置 0 取第一个匹配 → 删掉靠头 [A,B]。
    for direction in ("down", "right"):
        snapshots = [
            _snapshot_xml("A", "B"),
            _snapshot_xml("A", "B", "X", "A", "B", "live"),
        ]
        observed = scan(snapshots, direction)
        expected = expected_scan(
            direction, ["A", "B"], ["A", "B", "X", "live"]
        )
        check(
            f"FALLBACK1_{direction}_must_not_delete_real_new_head_rows",
            observed == expected,
            {"observed": observed, "expected": expected},
        )

    # ---- AC-FALLBACK-2：兜底必须优先最靠近尾部的匹配 ----
    # previous=[A,B,C]，current=[A,B,C,X,A,B,C,live]：屏内两处 [A,B,C]
    # （位置 0 是靠头的真实新行，位置 4 是靠尾的旧重叠，被 live 挤离尾部边界）。
    # 严格边界不命中 → 兜底触发；tail-most 匹配在位置 4，正确新行应为
    # [A,B,C,X,live]。当前实现取第一个匹配（位置 0）→ 删掉靠头真实新行。
    for direction in ("down", "right"):
        snapshots = [
            _snapshot_xml("A", "B", "C"),
            _snapshot_xml("A", "B", "C", "X", "A", "B", "C", "live"),
        ]
        observed = scan(snapshots, direction)
        expected = expected_scan(
            direction, ["A", "B", "C"], ["A", "B", "C", "X", "live"]
        )
        check(
            f"FALLBACK2_{direction}_prefer_tailmost_match",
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
