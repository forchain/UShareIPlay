"""run61 独立黑盒验收探针（PR #601 六项 P2 修复）。

验收契约见 docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/acceptance-contract.md。
探针只从公开入口驱动被测构建，不复用 run61-fix 新增的测试用例：

- P2-A：暂停中的滚动扫描不得再调用 driver.swipe（运行期暂停守卫）；W3C
  `InvalidElementStateException` 是可自愈瞬态，降级为 WARNING 而不是 E+Traceback；
  补漏锚点支持空白折叠匹配（`normalize_match=True`），默认仍精确匹配。
- P2-B：`SeatInviteDriver.click_invite()` 遇到 stale 句柄时按昵称重新定位行再点一次；
  座位面板按钮不在页面时，收尾「收起」不再刷 WARNING（展开仍告警）。
- P2-C：`send_message()` 找不到 `input_box_entry` 时先收聊天窗再试一次；仍失败记
  WARNING 并返回可恢复错误；暂停期直接返回 paused 错误且不等待入口。
- P2-D：`KeyActions.switch_to_app()` 在 driver 重初始化成功后允许重试一次，恢复后
  不再返回 None 把 `/recommend off` 暴露成 silent 失败。
- P2-E：QQ 音乐首页等不到 `search_entry` 时先点搜索框进搜索页再等一次；仍失败记
  WARNING；首页直接露搜索入口的路径保持不变。
- P2-F：`_scan_missed_history()` 以 `normalize_match=True` 滚动；锚点未找到时保留
  已派发账本并记 INFO（不再清空账本）。
"""

import asyncio
import time
from types import SimpleNamespace

import pytest
from selenium.common.exceptions import InvalidElementStateException, WebDriverException

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.outbound.appium.qq_music.qq_music_handler import QQMusicHandler
from ushareiplay.adapters.outbound.appium.soul.seat_invite_driver import SeatInviteDriver
from ushareiplay.adapters.outbound.appium.soul.seat_panel_driver import SeatPanelDriver
from ushareiplay.adapters.outbound.appium.soul.soul_handler import SoulHandler
from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.adapters.outbound.appium.ui.key_actions import KeyActions
from ushareiplay.modules.shared.config import ConfigSectionView


class _RecorderLogger:
    def __init__(self):
        self.debugs = []
        self.infos = []
        self.warnings = []
        self.errors = []

    def debug(self, message, *args, **kwargs):
        self.debugs.append(str(message))

    def info(self, message, *args, **kwargs):
        self.infos.append(str(message))

    def warning(self, message, *args, **kwargs):
        self.warnings.append(str(message))

    def error(self, message, *args, **kwargs):
        self.errors.append(str(message))


class _FakeElement:
    def __init__(self, text="", click_exc=None):
        self.text = text
        self.clicks = 0
        self.sent_keys = []
        self._click_exc = click_exc

    def click(self):
        self.clicks += 1
        if self._click_exc is not None:
            raise self._click_exc

    def clear(self):
        self.text = ""

    def send_keys(self, value):
        self.sent_keys.append(value)
        self.text = value

    def is_displayed(self):
        return True


# ---------------------------------------------------------------------------
# P2-A: 手势滑动降级 / 暂停守卫 / 空白折叠匹配
# ---------------------------------------------------------------------------


class _SwipeDriver:
    def __init__(self, exception=None, page_source="<hierarchy></hierarchy>"):
        self.exception = exception
        self.page_source = page_source
        self.swipes = []

    def swipe(self, start_x, start_y, end_x, end_y, duration_ms):
        self.swipes.append((start_x, start_y, end_x, end_y, duration_ms))
        if self.exception is not None:
            raise self.exception


class _SweepFinder:
    def __init__(self, interrupted=False, target_elements=None):
        self.interrupted = interrupted
        self.target_elements = target_elements or []
        self.attributes = {
            id(element): getattr(element, "attrs", {}) for element in self.target_elements
        }
        self.container = SimpleNamespace(
            location={"x": 0, "y": 0},
            size={"width": 1000, "height": 1000},
        )

    def is_interrupted(self):
        return self.interrupted

    def wait_for_element_clickable(self, key, timeout=None):
        if key == "message_list":
            return self.container
        return None

    def wait_for_element(self, key, **kwargs):
        return None

    def find_child_elements(self, container, key):
        return list(self.target_elements) if key == "message_content" else []

    def find_child_element(self, container, key, log_failure=True):
        return None

    def try_get_attribute(self, element, attribute):
        return self.attributes.get(id(element), {}).get(attribute)


class _TargetElement:
    def __init__(self, text=None, content_desc=None):
        self.text = text
        self.attrs = {"text": text, "content-desc": content_desc}


def _gesture_handler(driver, finder=None, elements=None):
    logger = _RecorderLogger()
    owner = SimpleNamespace(
        driver=driver,
        logger=logger,
        config=ConfigSectionView(
            "soul",
            {
                "elements": elements
                or {
                    "message_content": "com.app:id/message_content",
                    "message_list": "com.app:id/message_list",
                }
            },
        ),
    )
    if finder is not None:
        owner.element_finder = finder
    return GestureHandler(owner), logger


def test_p2a_swipe_transient_exception_degrades_to_warning_without_traceback():
    """W3C 动作链无效是可自愈瞬态：返回 False、记 WARNING，不再输出 E+Traceback。"""
    driver = _SwipeDriver(InvalidElementStateException("Unable to perform W3C actions"))
    handler, logger = _gesture_handler(driver)

    result = handler.swipe(10, 20, 30, 40, duration_ms=250)

    assert result is False
    assert any("Swipe action rejected by driver" in w for w in logger.warnings)
    assert logger.errors == []


def test_p2a_paused_scroll_aborts_without_swiping():
    """运行期暂停时扫描循环直接中止：不调 swipe，记 INFO，返回未找到。"""
    finder = _SweepFinder(interrupted=True)
    driver = _SwipeDriver()
    handler, logger = _gesture_handler(driver, finder)

    key, element, _values = handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction="down",
        attribute_name="content-desc|text",
        attribute_value="missing_anchor",
        max_swipes=3,
        bidirectional=False,
    )

    assert key is None
    assert element is None
    assert driver.swipes == []
    assert any("运行时已暂停，中止扫描" in m for m in logger.infos)


def test_p2a_scroll_normalize_match_folds_whitespace_for_anchor():
    """补漏锚点空白折叠匹配：多空格/换行的同一行视为命中并返回可见元素。"""
    target = _TargetElement(text="hello   world")
    finder = _SweepFinder(interrupted=False, target_elements=[target])
    driver = _SwipeDriver(
        page_source=(
            '<hierarchy><node package="cn.soulapp.android" '
            'resource-id="com.app:id/message_content" text="hello   world" /></hierarchy>'
        )
    )
    handler, logger = _gesture_handler(driver, finder)

    key, element, _values = handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction="down",
        attribute_name="content-desc|text",
        attribute_value="hello world",
        max_swipes=2,
        bidirectional=False,
        normalize_match=True,
    )

    assert key == "message_content"
    assert element is target
    assert driver.swipes == []


def test_p2a_scroll_default_match_stays_exact():
    """负向控制：未开启 normalize_match 时仍按原值精确匹配。"""
    target = _TargetElement(text="hello   world")
    finder = _SweepFinder(interrupted=False, target_elements=[target])
    driver = _SwipeDriver(
        page_source=(
            '<hierarchy><node package="cn.soulapp.android" '
            'resource-id="com.app:id/message_content" text="hello   world" /></hierarchy>'
        )
    )
    handler, logger = _gesture_handler(driver, finder)

    key, element, _values = handler.scroll_container_until_element(
        "message_content",
        "message_list",
        direction="down",
        attribute_name="content-desc|text",
        attribute_value="hello world",
        max_swipes=2,
        bidirectional=False,
    )

    assert key is None
    assert element is None


# ---------------------------------------------------------------------------
# P2-B: 邀请 stale 重试 / 收起无面板不再刷 W
# ---------------------------------------------------------------------------


class _InviteRawRow:
    def __init__(self, name, operation_text, operation_element):
        self.name = name
        self.operation_text = operation_text
        self.operation_element = operation_element
        self.children = {
            "seat_invite_name": SimpleNamespace(text=name),
            "seat_invite_operation": operation_element,
        }


class _InviteFinder:
    def __init__(self, panel, rows):
        self.panel = panel
        self.rows = list(rows)
        self.row_list_calls = 0

    def try_find_element(self, key, log=False, clickable=False):
        return self.panel if key == "seat_invite_panel" else None

    def find_elements(self, key):
        return list(self.rows) if key == "seat_invite_row" else []

    def find_child_elements(self, parent, key):
        if key == "seat_invite_row":
            self.row_list_calls += 1
            return list(self.rows)
        return []

    def find_child_element(self, row, key, log_failure=True):
        children = getattr(row, "children", {})
        return children.get(key)


def test_p2b_click_invite_retries_with_reloaded_row_after_stale():
    """首次点击句柄 stale：按昵称重新定位行再点一次并成功。"""
    logger = _RecorderLogger()
    panel = _FakeElement("panel")
    stale_op = _FakeElement("邀请", click_exc=RuntimeError("StaleObjectException"))
    fresh_op = _FakeElement("邀请")
    stale_row = _InviteRawRow("锦鲤想點", "邀请", stale_op)
    fresh_row = _InviteRawRow("锦鲤想點", "邀请", fresh_op)
    finder = _InviteFinder(panel, [stale_row])
    driver = SeatInviteDriver(SimpleNamespace(logger=logger, element_finder=finder))

    row = asyncio.run(driver.find_row("锦鲤想點"))
    finder.rows = [fresh_row]

    assert driver.click_invite(row) is True
    assert stale_op.clicks == 1
    assert fresh_op.clicks == 1
    assert finder.row_list_calls >= 2
    assert any("重新定位后重试一次" in w for w in logger.warnings)


def test_p2b_click_invite_gives_up_after_one_stale_retry():
    """重试仍 stale：最多重新定位点一次，返回 False 且记重试失败 W。"""
    logger = _RecorderLogger()
    panel = _FakeElement("panel")
    stale_op = _FakeElement("邀请", click_exc=RuntimeError("StaleObjectException"))
    stale_row = _InviteRawRow("锦鲤想點", "邀请", stale_op)
    finder = _InviteFinder(panel, [stale_row])
    driver = SeatInviteDriver(SimpleNamespace(logger=logger, element_finder=finder))

    row = asyncio.run(driver.find_row("锦鲤想點"))

    assert driver.click_invite(row) is False
    assert stale_op.clicks == 2
    assert any("重试点击邀请按钮失败" in w for w in logger.warnings)


def test_p2b_click_invite_normal_path_single_click():
    """负向控制：正常可邀请行只点一次并返回 True。"""
    logger = _RecorderLogger()
    panel = _FakeElement("panel")
    op = _FakeElement("邀请")
    row = _InviteRawRow("小明", "邀请", op)
    finder = _InviteFinder(panel, [row])
    driver = SeatInviteDriver(SimpleNamespace(logger=logger, element_finder=finder))

    invite_row = asyncio.run(driver.find_row("小明"))

    assert driver.click_invite(invite_row) is True
    assert op.clicks == 1
    assert logger.warnings == []


def _panel_driver(logger):
    finder = SimpleNamespace(try_find_element=lambda key, log=False: None)
    return SeatPanelDriver(SimpleNamespace(logger=logger, element_finder=finder))


def test_p2b_collapse_without_panel_button_logs_debug_not_warning():
    """面板按钮不在页面时，收尾收起不再刷 WARNING（状态已成立）。"""
    logger = _RecorderLogger()
    driver = _panel_driver(logger)
    driver.expanded = True

    assert asyncio.run(driver.collapse()) is False
    assert logger.warnings == []
    assert any("未找到座位面板按钮" in m for m in logger.debugs)


def test_p2b_expand_without_panel_button_still_warns():
    """负向控制：展开目标按钮不在页面时仍保留 WARNING。"""
    logger = _RecorderLogger()
    driver = _panel_driver(logger)
    driver.expanded = False

    assert asyncio.run(driver.expand()) is False
    assert any("无法切到 '展开' 状态" in w for w in logger.warnings)


# ---------------------------------------------------------------------------
# P2-C: send_message 输入框入口重试
# ---------------------------------------------------------------------------


class _ChatFinder:
    def __init__(self, entry_available_after=1, interrupted=False):
        self.entry_available_after = entry_available_after
        self.interrupted = interrupted
        self.entry_waits = 0
        self.entry = _FakeElement("")
        self.input_box = _FakeElement("")
        self.send_button = _FakeElement("")
        self.disappear_calls = []

    def is_interrupted(self):
        return self.interrupted

    def wait_for_element_clickable(self, key, timeout=None):
        if key == "input_box_entry":
            self.entry_waits += 1
            return self.entry if self.entry_waits > self.entry_available_after else None
        if key == "input_box":
            return self.input_box
        if key == "button_send":
            return self.send_button
        return None

    def try_find_element(self, key, log=False, clickable=False):
        return None

    def get_element_text(self, element):
        return getattr(element, "text", "")

    def wait_for_element_disappear(self, key, timeout=1.0, poll_frequency=0.1):
        self.disappear_calls.append((key, timeout))
        return True


def _soul_handler(finder):
    logger = _RecorderLogger()
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = None
    handler.logger = logger
    handler.element_finder = finder
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        press_back=lambda: None,
    )
    handler.gesture_handler = SimpleNamespace(click_element_at=lambda *a, **k: True)
    return handler, logger


def test_p2c_send_message_retries_input_box_entry_after_closing_chat_window():
    """首次等不到 input_box_entry：收聊天窗后再等一次，随后正常输入并发送。"""
    finder = _ChatFinder(entry_available_after=1)
    handler, logger = _soul_handler(finder)

    result = handler.send_message("hello")

    assert result is None
    assert finder.entry_waits == 2
    assert finder.entry.clicks == 1
    assert finder.input_box.sent_keys == ["hello"]
    assert finder.send_button.clicks == 1
    assert logger.errors == []


def test_p2c_send_message_warns_after_one_retry_still_fails():
    """收窗重试仍找不到入口：降级 WARNING 并返回可恢复错误（不再 E）。"""
    finder = _ChatFinder(entry_available_after=99)
    handler, logger = _soul_handler(finder)

    result = handler.send_message("hello")

    assert result == {"error": "cannot find input box entry, might be in loading"}
    assert finder.entry_waits == 2
    assert any("after one retry" in w for w in logger.warnings)
    assert not any("cannot find input box entry" in e for e in logger.errors)


def test_p2c_send_message_while_paused_returns_paused_error_without_waiting():
    """负向控制：暂停期直接返回 paused 错误，不等待入口。"""
    finder = _ChatFinder(entry_available_after=0, interrupted=True)
    handler, logger = _soul_handler(finder)

    result = handler.send_message("hello")

    assert result == {"error": "runtime paused, message not sent"}
    assert finder.entry_waits == 0
    assert logger.errors == []


# ---------------------------------------------------------------------------
# P2-D: switch_to_app 恢复后重试
# ---------------------------------------------------------------------------


class _RecoveryContext:
    def __init__(self):
        self.events = []
        self.reinitialize_calls = 0

    def reinitialize_driver(self, **kwargs):
        self.reinitialize_calls += 1
        return True

    def emit(self, event, **kwargs):
        self.events.append(event)


class _ActivateDriver:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def activate_app(self, package_name):
        self.calls += 1
        if self.calls <= self.failures:
            raise WebDriverException("activate failed")


def _key_actions(failures):
    context = _RecoveryContext()
    logger = _RecorderLogger()
    driver = _ActivateDriver(failures)
    owner = SimpleNamespace(
        driver=driver,
        config=SimpleNamespace(require=lambda key: "cn.soulapp.android"),
        logger=logger,
        driver_recovery_context=context,
        error_count=0,
    )
    return KeyActions(owner), driver, context


def test_p2d_switch_to_app_retries_once_after_reinit_and_succeeds():
    """首次 activate_app 失败触发重初始化：恢复成功后自动重试一次并返回 True。"""
    actions, driver, context = _key_actions(failures=1)

    result = actions.switch_to_app()

    assert result is True
    assert driver.calls == 2
    assert context.reinitialize_calls == 1
    assert context.events == ["recovery.reinitialized", "recovery.retry"]


def test_p2d_switch_to_app_normal_path_single_call():
    """负向控制：正常切换只激活一次，不触发恢复事件。"""
    actions, driver, context = _key_actions(failures=0)

    result = actions.switch_to_app()

    assert result is True
    assert driver.calls == 1
    assert context.events == []


# ---------------------------------------------------------------------------
# P2-E: QQ 音乐 search_entry 首页回退到搜索框入口
# ---------------------------------------------------------------------------


class _QqFinder:
    def __init__(self, search_entry_available_after=0):
        self.search_entry_available_after = search_entry_available_after
        self.entry_calls = 0
        self.wait_calls = []
        self.clickable_calls = []
        self.search_entry = _FakeElement("search_entry")
        self.search_box = _FakeElement("search_box")

    def wait_for_element(self, key, timeout=10, quiet=False):
        self.wait_calls.append((key, timeout, quiet))
        if key == "search_entry":
            self.entry_calls += 1
            if self.entry_calls > self.search_entry_available_after:
                return self.search_entry
        return None

    def wait_for_element_clickable(self, key, timeout=10):
        self.clickable_calls.append((key, timeout))
        if key == "search_box":
            return self.search_box
        return None

    def try_find_element(self, key, log=False):
        return None


def _qq_handler(finder):
    logger = _RecorderLogger()
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = logger
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        set_clipboard_text=lambda text: None,
        paste_text=lambda: None,
    )
    handler.navigator = SimpleNamespace(
        navigate_to_element=lambda target, stops: ("home_nav", None)
    )
    handler.element_finder = finder
    return handler, logger


def test_p2e_query_music_falls_back_to_search_box_when_search_entry_missing():
    """首页等不到 search_entry：点搜索框进搜索页，再等一次找到入口。"""
    finder = _QqFinder(search_entry_available_after=1)
    handler, logger = _qq_handler(finder)

    result = handler.query_music("粤语经典")

    assert result == "home_nav"
    assert finder.entry_calls == 2
    assert finder.wait_calls[0] == ("search_entry", 20, False)
    assert any(
        key == "search_entry" and timeout == 5 and quiet is True
        for key, timeout, quiet in finder.wait_calls
    )
    assert finder.search_entry.clicks == 1
    assert finder.search_box.clicks == 2  # 回退入口一次 + 正常点搜索框一次


def test_p2e_query_music_warns_when_both_search_entry_attempts_fail():
    """回退入口后仍找不到搜索入口：记 WARNING 并返回 None。"""
    finder = _QqFinder(search_entry_available_after=99)
    handler, logger = _qq_handler(finder)

    result = handler.query_music("粤语经典")

    assert result is None
    assert finder.entry_calls == 2
    assert finder.search_box.clicks == 1
    assert any("Search entry not found on QQ Music home page" in w for w in logger.warnings)


def test_p2e_query_music_normal_path_uses_search_entry_directly():
    """负向控制：首页直接露出搜索入口时不走回退分支。"""
    finder = _QqFinder(search_entry_available_after=0)
    handler, logger = _qq_handler(finder)

    result = handler.query_music("粤语经典")

    assert result == "home_nav"
    assert finder.entry_calls == 1
    assert finder.search_entry.clicks == 1
    assert finder.search_box.clicks == 1
    assert logger.warnings == []


# ---------------------------------------------------------------------------
# P2-F: 补漏锚点空白折叠 + 锚点丢失保留账本
# ---------------------------------------------------------------------------


class _ScrollSpy:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def scroll_container_until_element(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.result


def test_p2f_scan_missed_history_requests_normalized_anchor_and_keeps_ledger():
    """锚点未找到：以 normalize_match 扫描，保留已派发账本并记 INFO。"""
    logger = _RecorderLogger()
    sent = []
    spy = _ScrollSpy((None, None, []))
    handler = SimpleNamespace(
        logger=logger,
        gesture_handler=spy,
        send_message=lambda message: sent.append(message),
    )
    manager = MessageManager(handler=handler)
    manager._backfilled["soul[Old]说：old"] = (time.monotonic(), True)

    result = asyncio.run(manager._scan_missed_history("anchor"))

    _args, kwargs = spy.calls[0]
    assert kwargs.get("normalize_match") is True
    assert kwargs.get("bidirectional") is False
    assert "soul[Old]说：old" in manager._backfilled
    assert any("保留已派发账本" in m for m in logger.infos)
    assert result is None
    assert sent == [""]


def test_p2f_scan_missed_history_found_anchor_still_scrolls_back_to_bottom():
    """负向控制：锚点找到路径仍回底并完成派发（空派发返回空集合）。"""
    logger = _RecorderLogger()
    sent = []

    async def fake_dispatch(lines, *, room_owner=None, from_backfill=False):
        return []

    async def fake_resolve_room_owner():
        return "owner"

    spy = _ScrollSpy(("message_content", object(), ["anchor"]))
    handler = SimpleNamespace(
        logger=logger,
        gesture_handler=spy,
        send_message=lambda message: sent.append(message),
    )
    manager = MessageManager(handler=handler)
    manager.dispatch = fake_dispatch
    manager.resolve_room_owner = fake_resolve_room_owner

    result = asyncio.run(manager._scan_missed_history("anchor"))

    assert result == set()
    assert sent == [""]
    assert spy.calls
