"""run37 差分扫描探针：同一批输入在 prefix（origin/main 07867f4）与 candidate
（PR #593 2b5b7fd）上分别跑公开入口 `scroll_container_until_element`，逐行输出
可 diff 的观察值，确认只有预期行为变化。

用法：
  PYTHONPATH=<checkout>/src <venv>/python run37_differential_probe.py
"""

from __future__ import annotations

import json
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
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}" '
        f'bounds="[0,{top}][400,{top + 40}]"/>'
        for v, top in rows
    )
    return f"<hierarchy>{nodes}</hierarchy>"


def _xml_x(*rows: tuple[str, int]) -> str:
    nodes = "".join(
        f'<node resource-id="message" text="{escape(v, {chr(34): "&quot;"})}" '
        f'bounds="[{left},0][{left + 40},400]"/>'
        for v, left in rows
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


CASES = {
    "DOWN_STRICT_OVERLAP": (
        [
            _xml_plain("A", "B", "C", "D"),
            _xml_plain("E", "A", "B", "C"),
        ],
        "down",
    ),
    "RIGHT_STRICT_OVERLAP": (
        [
            _xml_plain("A", "B", "C", "D"),
            _xml_plain("E", "A", "B", "C"),
        ],
        "right",
    ),
    "UP_STRICT_OVERLAP": (
        [
            _xml_plain("A", "B", "C", "D"),
            _xml_plain("C", "D", "E", "F"),
        ],
        "up",
    ),
    "LEFT_STRICT_OVERLAP": (
        [
            _xml_plain("A", "B", "C", "D"),
            _xml_plain("C", "D", "E", "F"),
        ],
        "left",
    ),
    "SAME_SCREEN_DUP_DOWN": ([_xml_plain("G", "G", "Carol")], "down"),
    "SAME_SCREEN_DUP_UP": ([_xml_plain("G", "G", "Carol")], "up"),
    "AMBIG_UP_REPEAT": (
        [_xml_plain("A", "B", "C"), _xml_plain("C", "A", "B", "C")],
        "up",
    ),
    "AMBIG_DOWN_REPEAT": (
        [_xml_plain("A", "B", "C", "D"), _xml_plain("A", "B", "X", "A")],
        "down",
    ),
    "UP_NO_OVERLAP": (
        [_xml_plain("A", "B", "C"), _xml_plain("D", "E", "F")],
        "up",
    ),
    "LEFT_NO_OVERLAP": (
        [_xml_plain("A", "B", "C"), _xml_plain("D", "E", "F")],
        "left",
    ),
    "CROSS_SCREEN_REPEAT_NO_OVERLAP": (
        [_xml_plain("G", "Carol"), _xml_plain("D", "G", "G", "X")],
        "down",
    ),
    "RESIDUAL_DOWN_NO_BOUNDS": (
        [_xml_plain("A", "B", "C"), _xml_plain("D", "E", "A", "B", "C", "LIVE")],
        "down",
    ),
    "RESIDUAL_RIGHT_NO_BOUNDS": (
        [_xml_plain("A", "B", "C"), _xml_plain("D", "E", "A", "B", "C", "LIVE")],
        "right",
    ),
    "DOWN_APPEND_LIVE_NO_BOUNDS": (
        [_xml_plain("A", "B"), _xml_plain("ANCHOR", "A", "B", "live")],
        "down",
    ),
    "DOWN_APPEND_LIVE_WITH_BOUNDS": (
        [
            _xml_y(("A", 0), ("B", 50)),
            _xml_y(("ANCHOR", 700), ("A", 800), ("B", 850), ("live", 950)),
        ],
        "down",
    ),
    "RIGHT_APPEND_LIVE_WITH_BOUNDS": (
        [
            _xml_x(("A", 0), ("B", 50)),
            _xml_x(("ANCHOR", 280), ("A", 320), ("B", 370), ("live", 420)),
        ],
        "right",
    ),
    "DOWN_BOUNDS_TAIL_OVERLAP_HEAD_REPEAT": (
        [
            _xml_y(("A", 0), ("B", 50)),
            _xml_y(
                ("A", 0), ("B", 50), ("X", 100),
                ("A", 800), ("B", 850), ("live", 950),
            ),
        ],
        "down",
    ),
    "DOWN_BOUNDS_DOUBLE_REPEAT": (
        [
            _xml_y(("A", 0), ("B", 50), ("C", 100)),
            _xml_y(
                ("A", 0), ("B", 50), ("C", 100), ("X", 150),
                ("A", 800), ("B", 850), ("C", 900), ("live", 950),
            ),
        ],
        "down",
    ),
}


def main() -> int:
    for case_id, (snapshots, direction) in CASES.items():
        observed = scan(snapshots, direction)
        print(f"{case_id}|{json.dumps(observed, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
