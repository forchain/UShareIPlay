"""run37 黑盒验收探针：快照重叠剔除（#592 AC-RESIDUAL / AC-回归）。

独立于开发者单测：只通过公开入口 `GestureHandler.scroll_container_until_element`
喂入假 driver 快照序列，不导入测试台、不复用开发者断言。

用法：
  PYTHONPATH=<checkout>/src <venv>/python run37_snapshot_probe.py
退出码 0 = 全部 PASS；非 0 = 有 FAIL。
"""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock
from xml.sax.saxutils import escape

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


def _xml_plain(*values: str) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}"/>'
        for v in values
    )
    return f"<hierarchy>{nodes}</hierarchy>"


def _xml_y(*rows: tuple[str, int]) -> str:
    """rows: (text, top)，纵向 bounds [0,top][400,top+40]。"""
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}" '
        f'bounds="[0,{top}][400,{top + 40}]"/>'
        for v, top in rows
    )
    return f"<hierarchy>{nodes}</hierarchy>"


def _xml_x(*rows: tuple[str, int]) -> str:
    """rows: (text, left)，横向 bounds [left,0][left+40,400]。"""
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}" '
        f'bounds="[{left},0][{left + 40},400]"/>'
        for v, left in rows
    )
    return f"<hierarchy>{nodes}</hierarchy>"


class _Driver:
    """按顺序吐出 page_source；用完后重放最后一张。"""

    def __init__(self, snapshots):
        self._queue = list(snapshots)
        self._last = snapshots[-1]

    @property
    def page_source(self):
        if self._queue:
            self._last = self._queue.pop(0)
        return self._last


def scan(snapshots, direction: str, max_swipes: int = 20) -> list[str]:
    finder = MagicMock()
    finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 400, "height": 1000}
    )
    finder.find_child_elements.return_value = []
    owner = SimpleNamespace(
        driver=_Driver(snapshots),
        logger=MagicMock(),
        config=ConfigSectionView(
            "soul",
            {"room_owner": "Joyer", "elements": {"message_content": "message"}},
        ),
        element_finder=finder,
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


def _reversed(direction: str, collected: list[str]) -> list[str]:
    return list(reversed(collected)) if direction in ("down", "right") else collected


CASES = []


def check(case_id: str, observed, expected, ok: bool):
    CASES.append((case_id, ok, observed, expected))
    print(f"{'PASS' if ok else 'FAIL'}|{case_id}|observed={observed}|expected={expected}")


def main() -> int:
    # ---- AC-RESIDUAL-1：快照探针（无 bounds，run36/#592 原探针形状）----
    for direction in ("down", "right"):
        prev = ["A", "B", "C"]
        cur = ["D", "E", "A", "B", "C", "LIVE"]
        observed = scan([_xml_plain(*prev), _xml_plain(*cur)], direction)
        expected = _reversed(direction, prev + cur)
        check(f"AC_RESIDUAL_1_{direction.upper()}_NO_BOUNDS", observed, expected, observed == expected)

    # 同形场景带 bounds（新行几何位置与上一屏同形行的位移不等于本次 swipe 位移）
    prev = ["A", "B", "C"]
    cur = ["D", "E", "A", "B", "C", "LIVE"]
    observed = scan(
        [
            _xml_y(("A", 0), ("B", 50), ("C", 100)),
            _xml_y(("D", 0), ("E", 50), ("A", 100), ("B", 150), ("C", 200), ("LIVE", 250)),
        ],
        "down",
    )
    expected = _reversed("down", prev + cur)
    check("AC_RESIDUAL_1_DOWN_WITH_BOUNDS_DISTINCT", observed, expected, observed == expected)

    # ---- AC-回归-1：真实旧重叠仍被剔除 ----
    # 严格边界匹配（down/right 当前屏尾段 = 上一屏头段）
    observed = scan(
        [_xml_plain("A", "B", "C", "D"), _xml_plain("E", "A", "B", "C")], "down"
    )
    check(
        "AC_REG1_DOWN_STRICT_BOUNDARY",
        observed,
        ["E", "D", "C", "B", "A"],
        observed == ["E", "D", "C", "B", "A"],
    )
    # 严格边界匹配（up/left 当前屏头段 = 上一屏尾段）
    for direction in ("up", "left"):
        observed = scan(
            [_xml_plain("A", "B", "C", "D"), _xml_plain("C", "D", "E", "F")], direction
        )
        check(
            f"AC_REG1_{direction.upper()}_STRICT_BOUNDARY",
            observed,
            ["A", "B", "C", "D", "E", "F"],
            observed == ["A", "B", "C", "D", "E", "F"],
        )
    # 严格边界不命中但 bounds 位移真实的旧重叠（底部追加 live 挤离尾部边界）
    observed = scan(
        [
            _xml_y(("A", 0), ("B", 50)),
            _xml_y(("ANCHOR", 700), ("A", 800), ("B", 850), ("live", 950)),
        ],
        "down",
    )
    expected = _reversed("down", ["A", "B", "ANCHOR", "live"])
    check("AC_REG1_DOWN_BOUNDS_SHIFTED_OVERLAP", observed, expected, observed == expected)
    observed = scan(
        [
            _xml_x(("A", 0), ("B", 50)),
            _xml_x(("ANCHOR", 280), ("A", 320), ("B", 370), ("live", 420)),
        ],
        "right",
    )
    expected = _reversed("right", ["A", "B", "ANCHOR", "live"])
    check("AC_REG1_RIGHT_BOUNDS_SHIFTED_OVERLAP", observed, expected, observed == expected)
    # 兜底位移场景：屏内靠头同形块是真实新行，靠尾同形块是旧重叠（被 live 挤离边界）
    observed = scan(
        [
            _xml_y(("A", 0), ("B", 50)),
            _xml_y(
                ("A", 0), ("B", 50), ("X", 100),
                ("A", 800), ("B", 850), ("live", 950),
            ),
        ],
        "down",
    )
    expected = _reversed("down", ["A", "B", "A", "B", "X", "live"])
    check("AC_REG1_DOWN_BOUNDS_TAIL_OVERLAP_HEAD_REPEAT", observed, expected, observed == expected)
    observed = scan(
        [
            _xml_y(("A", 0), ("B", 50), ("C", 100)),
            _xml_y(
                ("A", 0), ("B", 50), ("C", 100), ("X", 150),
                ("A", 800), ("B", 850), ("C", 900), ("live", 950),
            ),
        ],
        "down",
    )
    expected = _reversed("down", ["A", "B", "C", "A", "B", "C", "X", "live"])
    check("AC_REG1_DOWN_BOUNDS_DOUBLE_REPEAT", observed, expected, observed == expected)

    # ---- AC-回归-2：up / left 行为不变 ----
    # 无重叠：全部行按原序保留
    for direction in ("up", "left"):
        observed = scan(
            [_xml_plain("A", "B", "C"), _xml_plain("D", "E", "F")], direction
        )
        expected = ["A", "B", "C", "D", "E", "F"]
        check(
            f"AC_REG2_{direction.upper()}_NO_OVERLAP",
            observed,
            expected,
            observed == expected,
        )
    # 非边界重复结构（up）
    observed = scan(
        [_xml_plain("A", "B", "C"), _xml_plain("C", "A", "B", "C")], "up"
    )
    expected = ["A", "B", "C", "A", "B", "C"]
    check("AC_REG2_UP_NON_BOUNDARY_REPEAT", observed, expected, observed == expected)

    # ---- AC-回归-3：合法重复文本仍保留 ----
    observed = scan([_xml_plain("G", "G", "Carol")], "down")
    check(
        "AC_REG3_SAME_SCREEN_DUP_DOWN",
        observed,
        ["Carol", "G", "G"],
        observed == ["Carol", "G", "G"],
    )
    observed = scan([_xml_plain("G", "G", "Carol")], "up")
    check(
        "AC_REG3_SAME_SCREEN_DUP_UP",
        observed,
        ["G", "G", "Carol"],
        observed == ["G", "G", "Carol"],
    )
    # 跨屏无真重叠、当前屏含与上一屏头段同形的真实新行（合法重复）都保留
    observed = scan(
        [_xml_plain("G", "Carol"), _xml_plain("D", "G", "G", "X")], "down"
    )
    collected = ["G", "Carol", "D", "G", "G", "X"]
    expected = _reversed("down", collected)
    check("AC_REG3_CROSS_SCREEN_REPEAT", observed, expected, observed == expected)

    failed = [cid for cid, ok, _o, _e in CASES if not ok]
    print(
        f"=== SUMMARY === total={len(CASES)} passed={len(CASES) - len(failed)} failed={len(failed)}"
    )
    if failed:
        print("FAILED_CASES=" + ",".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
