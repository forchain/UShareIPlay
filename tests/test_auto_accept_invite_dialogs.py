"""客主侧「上座 / 上麦」邀请弹窗自动接受测试。

页面源码直接使用真机 dump 片段（2026-12-18 00:1x CST，720x1480，
包 cn.soulapp.android）。元素选择器取自真实 config.yaml，由 EventManager
解析 page_source 驱动事件，再按真实 XPath 在当前页面上求值点击目标。
"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml
from lxml import etree

from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.adapters.outbound.appium.locator import Locator
from ushareiplay.core.runtime_context import EventRuntimeContext
from ushareiplay.core.ui_session_lease import UISessionLease
from ushareiplay.modules.shared.config import ConfigSectionView

REPO_ROOT = Path(__file__).resolve().parents[1]

SEAT_DIALOG_DUMP = """<hierarchy>
  <android.widget.FrameLayout package="cn.soulapp.android">
    <android.widget.LinearLayout resource-id="cn.soulapp.android:id/dialogContainer" bounds="[28,546][691,853]">
      <android.widget.TextView resource-id="cn.soulapp.android:id/tv_title" text="房主邀请你上座" bounds="[82,600][637,656]"/>
      <android.widget.LinearLayout bounds="[82,710][637,799]">
        <android.widget.TextView resource-id="cn.soulapp.android:id/tv_btn" text="放弃" bounds="[82,710][343,799]"/>
        <android.widget.TextView resource-id="cn.soulapp.android:id/tv_btn" text="同意" bounds="[376,710][637,799]"/>
      </android.widget.LinearLayout>
    </android.widget.LinearLayout>
  </android.widget.FrameLayout>
</hierarchy>"""

MIC_DIALOG_DUMP = """<hierarchy>
  <android.widget.FrameLayout package="cn.soulapp.android">
    <android.widget.LinearLayout resource-id="cn.soulapp.android:id/dialogContainer" bounds="[28,546][691,853]">
      <android.widget.TextView resource-id="cn.soulapp.android:id/tv_title" text="群主邀请你上麦一起聊天" bounds="[82,600][637,656]"/>
      <android.widget.LinearLayout bounds="[82,710][637,799]">
        <android.widget.TextView resource-id="cn.soulapp.android:id/tv_btn" text="暂不上麦" bounds="[82,710][343,799]"/>
        <android.widget.TextView resource-id="cn.soulapp.android:id/tv_btn" text="接受" bounds="[376,710][637,799]"/>
      </android.widget.LinearLayout>
    </android.widget.LinearLayout>
  </android.widget.FrameLayout>
</hierarchy>"""

EMPTY_SOUL_DUMP = """<hierarchy>
  <android.widget.FrameLayout package="cn.soulapp.android" />
</hierarchy>"""


class _Button:
    def __init__(self, key, clicks):
        self.key = key
        self._clicks = clicks

    def click(self):
        self._clicks.append(self.key)


class RecordingElementFinder:
    """按 config.yaml 的真实 XPath 在当前 page_source 上找按钮并记录点击。"""

    def __init__(self, config):
        self.config = config
        self.page_source = ""
        self.waits = []
        self.clicks = []
        self.unclickable = set()

    def wait_for_element_clickable(self, key, timeout=None):
        self.waits.append((key, timeout))
        if key in self.unclickable:
            return None
        value = self.config.maybe_element(key)
        if value is None or not self.page_source:
            return None
        root = etree.fromstring(self.page_source.encode("utf-8"))
        if not root.xpath(Locator.from_value(value).absolute_xpath):
            return None
        return _Button(key, self.clicks)


def _soul_config(overrides=None):
    raw = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))["soul"]
    if overrides:
        raw.update(overrides)
    return ConfigSectionView("soul", raw)


def _make_manager(overrides=None):
    handler = MagicMock()
    handler.logger = MagicMock()
    handler.config = _soul_config(overrides)
    handler.controller = MagicMock()
    handler.key_actions = MagicMock()
    handler.driver = SimpleNamespace(current_package="cn.soulapp.android")
    handler.element_finder = RecordingElementFinder(handler.config)

    runtime = EventRuntimeContext(lease=UISessionLease())
    manager = EventManager(handler=handler)
    manager.configure_runtime(runtime)
    manager.initialize_events()
    return manager, handler, runtime


async def _react(manager, handler, page_source):
    handler.element_finder.page_source = page_source
    return await manager.react_to_page(page_source)


@pytest.mark.asyncio
async def test_seat_invite_dialog_clicks_agree():
    manager, handler, _runtime = _make_manager()

    outcome = await _react(manager, handler, SEAT_DIALOG_DUMP)

    assert outcome["triggered_count"] == 1
    assert outcome["recovery"]["attempted"] is False
    assert handler.element_finder.waits == [("seat_invite_agree", 2)]
    assert handler.element_finder.clicks == ["seat_invite_agree"]
    handler.logger.info.assert_any_call("已接受房主的上座邀请")


@pytest.mark.asyncio
async def test_mic_invite_dialog_clicks_accept():
    manager, handler, _runtime = _make_manager()

    outcome = await _react(manager, handler, MIC_DIALOG_DUMP)

    assert outcome["triggered_count"] == 1
    assert outcome["recovery"]["attempted"] is False
    assert handler.element_finder.waits == [("mic_invite_accept", 2)]
    assert handler.element_finder.clicks == ["mic_invite_accept"]
    handler.logger.info.assert_any_call("已接受群主的上麦邀请")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("dump", "expected_click"),
    [
        (SEAT_DIALOG_DUMP, "seat_invite_agree"),
        (MIC_DIALOG_DUMP, "mic_invite_accept"),
    ],
)
async def test_same_dialog_two_rounds_clicks_once(dump, expected_click):
    manager, handler, _runtime = _make_manager()

    await _react(manager, handler, dump)
    await _react(manager, handler, dump)

    assert handler.element_finder.waits == [(expected_click, 2)]
    assert handler.element_finder.clicks == [expected_click]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("dump", "expected_click"),
    [
        (SEAT_DIALOG_DUMP, "seat_invite_agree"),
        (MIC_DIALOG_DUMP, "mic_invite_accept"),
    ],
)
async def test_dialog_disappearance_resets_state(dump, expected_click):
    manager, handler, _runtime = _make_manager()

    await _react(manager, handler, dump)
    handler.element_finder.page_source = EMPTY_SOUL_DUMP
    await manager._process_events_once(EMPTY_SOUL_DUMP)
    await _react(manager, handler, dump)

    assert handler.element_finder.clicks == [expected_click, expected_click]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("dump", "unclickable_key", "warning_text"),
    [
        (SEAT_DIALOG_DUMP, "seat_invite_agree", "上座邀请弹窗的「同意」按钮不可点击，跳过本次邀请"),
        (MIC_DIALOG_DUMP, "mic_invite_accept", "上麦邀请弹窗的「接受」按钮不可点击，跳过本次邀请"),
    ],
)
async def test_title_present_but_button_unclickable_does_not_click(
    dump, unclickable_key, warning_text
):
    manager, handler, _runtime = _make_manager()
    handler.element_finder.unclickable.add(unclickable_key)

    await _react(manager, handler, dump)

    assert handler.element_finder.waits == [(unclickable_key, 2)]
    assert handler.element_finder.clicks == []
    handler.logger.warning.assert_any_call(warning_text)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("override", "dump"),
    [
        ({"auto_accept_seat_invite": False}, SEAT_DIALOG_DUMP),
        ({"auto_accept_mic_invite": False}, MIC_DIALOG_DUMP),
    ],
)
async def test_switch_off_does_not_click(override, dump):
    manager, handler, _runtime = _make_manager(override)

    await _react(manager, handler, dump)

    assert handler.element_finder.waits == []
    assert handler.element_finder.clicks == []


@pytest.mark.asyncio
async def test_seat_dialog_never_clicks_mic_accept():
    manager, handler, _runtime = _make_manager()

    await _react(manager, handler, SEAT_DIALOG_DUMP)

    assert handler.element_finder.clicks == ["seat_invite_agree"]
    assert all(key != "mic_invite_accept" for key, _ in handler.element_finder.waits)


@pytest.mark.asyncio
async def test_mic_dialog_never_clicks_seat_agree():
    manager, handler, _runtime = _make_manager()

    await _react(manager, handler, MIC_DIALOG_DUMP)

    assert handler.element_finder.clicks == ["mic_invite_accept"]
    assert all(key != "seat_invite_agree" for key, _ in handler.element_finder.waits)


@pytest.mark.asyncio
async def test_ui_busy_defers_click_until_next_round():
    manager, handler, runtime = _make_manager()

    async with runtime.lease.acquire("test-busy"):
        await _react(manager, handler, SEAT_DIALOG_DUMP)

    assert handler.element_finder.clicks == []

    await _react(manager, handler, SEAT_DIALOG_DUMP)

    assert handler.element_finder.clicks == ["seat_invite_agree"]
