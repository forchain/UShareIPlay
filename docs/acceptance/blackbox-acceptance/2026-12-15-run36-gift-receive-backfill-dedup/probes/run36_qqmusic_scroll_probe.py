"""run36 黑盒验收探针：QQ 音乐滚动调用形态的离线模拟（共享 helper 回归）。

模拟 QQ 音乐首页横向 tab 条（left）与伴奏菜单（up）两种调用形态：目标不在首屏，
滚动一屏后命中；验证元素被找到且共享快照去重不会误删/重复属性行。

用法：
  PYTHONPATH=<candidate>/src python run36_qqmusic_scroll_probe.py
"""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock
from xml.sax.saxutils import escape

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


def _xml(resource_id: str, texts):
    nodes = "".join(
        f'<node resource-id="{resource_id}" text="{escape(t, {chr(34): "&quot;"})}"/>'
        for t in texts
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


class _Elem:
    def __init__(self, text):
        self.text = text


def _scan_target(snapshots, direction, element_key, resource_id, attribute_value):
    driver = _Driver(snapshots)
    config = ConfigSectionView(
        "qq_music", {"elements": {element_key: resource_id}}
    )
    finder = MagicMock()
    finder.wait_for_element_clickable.return_value = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    # 每次可见子元素都按当前目标文本构造（模拟真实定位到目标节点）
    finder.find_child_elements.return_value = [_Elem(attribute_value)]
    finder.try_get_attribute.side_effect = (
        lambda e, attr: e.text if attr == "text" else None
    )
    owner = SimpleNamespace(
        driver=driver, logger=MagicMock(), config=config, element_finder=finder
    )
    handler = GestureHandler(owner)
    handler._perform_swipe = MagicMock(return_value=True)
    return handler.scroll_container_until_element(
        element_key,
        "container",
        direction,
        "text",
        attribute_value,
        max_swipes=5,
        bidirectional=False,
    )


def main():
    results = []

    # QQ 音乐首页 tab 横向滚动（direction=left）：目标「疗愈」第二屏才出现
    key, element, values = _scan_target(
        [
            _xml("home_tab", ["推荐", "关注", "直播", "音乐", "听书"]),
            _xml("home_tab", ["直播", "音乐", "听书", "疗愈"]),
        ],
        "left",
        "home_tab_label",
        "home_tab",
        "疗愈",
    )
    ok1 = (
        key == "home_tab_label"
        and element is not None
        and element.text == "疗愈"
        and values == ["推荐", "关注", "直播", "音乐", "听书", "疗愈"]
    )
    results.append(("QQMUSIC_TAB_strip_left_finds_target_no_dup", ok1, (key, getattr(element, "text", None), values)))
    print(f"{'PASS' if ok1 else 'FAIL'}|QQMUSIC_TAB_strip_left_finds_target_no_dup|observed={results[-1][2]}")

    # QQ 音乐伴奏菜单纵向滚动（direction=up）：目标「伴奏设置」第二屏才出现
    key2, element2, values2 = _scan_target(
        [
            _xml("menu_item", ["K歌", "伴奏", "音效"]),
            _xml("menu_item", ["伴奏", "音效", "伴奏设置"]),
        ],
        "up",
        "accompaniment_menu_item",
        "menu_item",
        "伴奏设置",
    )
    ok2 = (
        key2 == "accompaniment_menu_item"
        and element2 is not None
        and element2.text == "伴奏设置"
        and values2 == ["K歌", "伴奏", "音效", "伴奏设置"]
    )
    results.append(("QQMUSIC_MENU_up_finds_target_no_dup", ok2, (key2, getattr(element2, "text", None), values2)))
    print(f"{'PASS' if ok2 else 'FAIL'}|QQMUSIC_MENU_up_finds_target_no_dup|observed={results[-1][2]}")

    failed = [c for c, ok, _ in results if not ok]
    print(f"=== SUMMARY === total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
