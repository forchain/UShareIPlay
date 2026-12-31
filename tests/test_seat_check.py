import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from selenium.common.exceptions import StaleElementReferenceException

from tests.seat_fixtures import LIVE_DESK_ORIGIN, MOCK_DESK_HEIGHT, MOCK_DESK_WIDTH, MOCK_DESK_X
from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.bootstrap.container import AppContainer
from ushareiplay.core.runtime_context import EventRuntimeContext
# 实现已并入 SeatSubsystem（票 #400）：打桩点跟着代码走，落在子系统模块上。
from ushareiplay.modules.seat import use_cases as seat_check_module
from tests.seat_support import build_seat_service


class DummyHandler:
    def __init__(self, desks):
        self.logger = SimpleNamespace(
            info=lambda message: None,
            warning=lambda message: None,
            error=lambda message: None,
        )
        self.desks = desks
        self.searched_desks = []
        self.errors = []
        self.swipes = []
        self.driver = SimpleNamespace(swipe=lambda *args: self.swipes.append(args))

    def find_elements(self, key):
        assert key == "seat_desk"
        return self.desks

    def log_error(self, message):
        self.errors.append(message)

    def send_message(self, message):
        pass

    def find_child_element(self, parent, key):
        if key == "left_seat":
            self.searched_desks.append(parent)
            return object()
        return None

    @property
    def element_finder(self):
        return self


class DummySeatUI:
    def __init__(self, handler):
        self.handler = handler

    async def expand_and_find_desks(self):
        seat_desks = self.handler.element_finder.find_elements("seat_desk")
        if len(seat_desks) != 6:
            self.handler.log_error(
                f"seat expansion incomplete: found {len(seat_desks)} desks, expected 6"
            )
            return None
        return seat_desks

    def scroll_to_row(self, desk_index, seat_desks, duration=100):
        row_index = desk_index // 2
        if row_index not in (0, 2):
            return
        reference_desk = seat_desks[2]
        center_x = reference_desk.location["x"] + reference_desk.size["width"] // 2
        center_y = reference_desk.location["y"] + reference_desk.size["height"] // 2
        offset = reference_desk.size["height"] if row_index == 0 else -reference_desk.size["height"]
        self.handler.driver.swipe(center_x, center_y, center_x, center_y + offset, duration)


class RecordingSeatUI(DummySeatUI):
    """记录座检收尾是否把展开的座位面板收起来的替身。"""

    def __init__(self, handler):
        super().__init__(handler)
        self.collapse_calls = 0

    async def collapse_seats(self):
        self.collapse_calls += 1
        return True


def _desk():
    """替身桌位：宽高与真机 1080p 一致（见 tests/seat_fixtures.py 的 MOCK_DESK_*）。

    滑动落点由这张桌位的位置与尺寸算出，所以断言必须跟着几何走。
    """
    return SimpleNamespace(
        size={"height": MOCK_DESK_HEIGHT, "width": MOCK_DESK_WIDTH},
        location={"x": MOCK_DESK_X, "y": LIVE_DESK_ORIGIN[1]},
    )


def _manager(handler, seat_ui=None):
    controller = getattr(handler, "controller", None)
    return build_seat_service(
        handler,
        seat_ui=seat_ui or DummySeatUI(handler),
        lease=controller.ui_session_lease if controller else None,
    )


def test_check_user_specific_seat_stops_when_expansion_shows_four_desks():
    handler = DummyHandler([_desk() for _ in range(4)])
    ui = RecordingSeatUI(handler)
    manager = _manager(handler, ui)
    asyncio.run(manager.check_user_specific_seat("Chainer", 9))

    assert handler.searched_desks == []
    assert handler.errors == ["seat expansion incomplete: found 4 desks, expected 6"]
    assert ui.collapse_calls == 1, "扫描失败退出也要收起自己展开的面板"


def test_check_user_specific_seat_collapses_the_panel_when_no_occupant(monkeypatch):
    """11:29/12:18 真机：座检展开面板、读到空位早退后必须收起面板。"""
    handler = DummyHandler([_desk() for _ in range(6)])
    ui = RecordingSeatUI(handler)
    manager = _manager(handler, ui)
    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    asyncio.run(manager.check_user_specific_seat("Chainer", 9))

    assert ui.collapse_calls == 1
    assert list(handler.searched_desks)


def test_check_user_specific_seat_collapses_the_panel_when_the_check_raises(monkeypatch):
    handler = DummyHandler([_desk() for _ in range(6)])
    ui = RecordingSeatUI(handler)
    manager = _manager(handler, ui)
    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    async def boom(*_args, **_kwargs):
        raise RuntimeError("check boom")

    monkeypatch.setattr(manager, "_handle_occupied_seat", boom)

    with pytest.raises(RuntimeError, match="check boom"):
        asyncio.run(manager.check_user_specific_seat("Chainer", 9))

    assert ui.collapse_calls == 1


def test_check_user_specific_seat_uses_global_index_when_all_desks_are_visible(monkeypatch):
    seat_desks = [_desk() for _ in range(6)]
    handler = DummyHandler(seat_desks)
    manager = _manager(handler)
    sleep = AsyncMock()
    monkeypatch.setattr(seat_check_module.asyncio, "sleep", sleep)
    asyncio.run(manager.check_user_specific_seat("Chainer", 9))

    # 滑动落点由替身桌位的几何算出（第 3 张桌位当锚点；9 号位在第 3 排 ⇒ 上滑一排）
    anchor = seat_desks[2]
    center_x = anchor.location["x"] + anchor.size["width"] // 2
    center_y = anchor.location["y"] + anchor.size["height"] // 2
    assert handler.swipes == [
        (center_x, center_y, center_x, center_y - anchor.size["height"], 1000)
    ]
    assert seat_desks[4] in handler.searched_desks
    sleep.assert_awaited_once_with(0.5)


# ---------------------------------------------------------------------------
# Seat avatar-card flow vs. EventManager's unknown-page fallback back
# ---------------------------------------------------------------------------


class _FakeDom:
    """Stand-in for the Soul page while the seat avatar card is open.

    ``press_back`` dismisses the card, so every element handle previously taken
    out of it goes stale — the same way Android drops the popup's views.

    ``back_sources`` 记录每一次 back 是谁按的：子系统自己点开的名片由
    SeatPanelDriver 授权关闭，而 EventManager 的兜底 back 必须一次都不发生。
    """

    def __init__(self):
        self.card_attached = True
        self.fallback_suppressed = False
        self.fallback_pressed_back = False
        self.seat_off_clicked = False
        self.back_sources = []


class _CardElement:
    """Element handle into the avatar card; only ``seat_off`` can go stale."""

    def __init__(self, dom, kind, text=None):
        self.dom = dom
        self.kind = kind
        self._text = text

    @property
    def text(self):
        return self._text

    def click(self):
        if self.kind == "seat_off":
            if not self.dom.card_attached:
                raise StaleElementReferenceException(
                    "Message: The element 'By.id: cn.soulapp.android:id/tvSeatDownUp' "
                    "does not exist in DOM anymore"
                )
            self.dom.seat_off_clicked = True


class _CardHandler(DummyHandler):
    """DummyHandler extended with the popup reads/writes of the occupied-seat flow."""

    OCCUPANT = "Bob"

    def __init__(self, desks, dom):
        super().__init__(desks)
        self.dom = dom
        self.controller = None
        self.key_actions = self

    # -- avatar card open/close -------------------------------------------
    def press_back(self, source="seat_flow"):
        """关掉名片。source 用来区分「座位流程自己收尾」与「EventManager 兜底」。"""
        self.dom.back_sources.append(source)
        self.dom.card_attached = False
        if source == "fallback":
            self.dom.fallback_pressed_back = True

    # -- element_finder surface used by SeatSubsystem ----------------------
    def find_child_element(self, parent, key, log_failure=True):
        if key == "left_seat":
            return _CardElement(self.dom, "seat_avatar")
        if key == "left_label":
            return _CardElement(self.dom, "label", text=self.OCCUPANT)
        return None

    def try_find_element(self, element_key, log=False, clickable=False):
        """名片还挂在屏幕上时，它自己渲染的昵称节点就在 dump 里（弹窗开着的唯一证据）。"""
        if self.dom.card_attached and element_key in ("souler_name", "user_name"):
            return _CardElement(self.dom, element_key, text=self.OCCUPANT)
        return None

    def wait_for_element_clickable(self, key, timeout=10):
        assert key == "seat_off"
        return _CardElement(self.dom, "seat_off")

    def wait_for_any_element(self, keys, timeout=10, quiet=False):
        return "souler_name", _CardElement(self.dom, "souler_name", text=self.OCCUPANT)


def _user(level):
    return SimpleNamespace(level=level)


@pytest.mark.asyncio
async def test_occupied_seat_flow_survives_event_manager_fallback_back(monkeypatch):
    """The seat avatar card must not be dismissed mid-flow by the unknown-page back.

    Repro of the production race: ``seat_off`` (``tvSeatDownUp``) is located,
    then two ``await`` points (the UserDAO level lookups) yield to the event
    loop. EventManager's unknown-page recovery presses back whenever the UI is
    not held by ``AppController.ui_lock``, which tears the card down and leaves
    the retained handle stale — the click then dies with
    ``StaleElementReferenceException`` and the seat is never cleared.
    """
    dom = _FakeDom()
    handler = _CardHandler([_desk() for _ in range(6)], dom)

    controller = AppContainer.__new__(AppContainer)
    controller.ui_lock = asyncio.Lock()
    controller.logger = None  # ui_session only logs when a logger is attached
    handler.controller = controller
    event_runtime = EventRuntimeContext(lease=controller.ui_session_lease)

    async def fallback_back():
        """Replica of EventManager.react_to_page's recovery branch.

        See ``EventManager.react_to_page``: an unknown page is only auto-exited
        when ``is_ui_busy()`` is False; otherwise the back is suppressed.
        """
        if event_runtime.is_ui_busy():
            dom.fallback_suppressed = True
            return
        handler.press_back(source="fallback")

    fired = False

    async def get_by_username(username):
        # First level lookup happens after the card is open but before the
        # seat_off click: exactly the window the production log shows.
        nonlocal fired
        if not fired:
            fired = True
            await fallback_back()
        return _user(5 if username == "Chainer" else 3)

    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    ui = RecordingSeatUI(handler)
    manager = _manager(handler, ui)
    manager._users = SimpleNamespace(get_by_username=get_by_username)
    manager._messenger = SimpleNamespace(send_screen_message=lambda *a, **k: None)

    await manager.check_user_specific_seat("Chainer", 1)

    assert dom.fallback_suppressed is True, "unknown-page back ran while the seat flow owned the UI"
    assert dom.fallback_pressed_back is False
    assert dom.back_sources == ["seat_flow"], dom.back_sources
    assert dom.seat_off_clicked is True
    assert handler.errors == []
    assert ui.collapse_calls == 1, "正常检测路径退出也要收起自己展开的面板"


@pytest.mark.asyncio
async def test_seat_check_flow_does_not_deadlock_inside_a_held_command_session(monkeypatch):
    """A ``:seat`` command already owns ui_lock when it reaches the seat check.

    ``CommandManager`` wraps every command dispatch in ``ui_session``, and
    ``reserve_seat`` calls straight into ``check_user_specific_seat``.
    ``asyncio.Lock`` is not reentrant, so acquiring it again there would hang
    command dispatch forever rather than fail — hence the explicit timeout.
    """
    dom = _FakeDom()
    handler = _CardHandler([_desk() for _ in range(6)], dom)

    controller = AppContainer.__new__(AppContainer)
    controller.ui_lock = asyncio.Lock()
    controller.logger = None
    handler.controller = controller

    async def get_by_username(username):
        return _user(5 if username == "Chainer" else 3)

    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    manager = _manager(handler)
    manager._users = SimpleNamespace(get_by_username=get_by_username)
    manager._messenger = SimpleNamespace(send_screen_message=lambda *a, **k: None)

    async with controller.ui_session("command:seat"):
        assert controller.ui_lock.locked() is True
        await asyncio.wait_for(manager.check_user_specific_seat("Chainer", 1), timeout=2)
        # the nested session must not release the lock the command is still holding
        assert controller.ui_lock.locked() is True

    assert controller.ui_lock.locked() is False
    assert dom.seat_off_clicked is True
    assert handler.errors == []


# ---------------------------------------------------------------------------
# P2-C: 资料卡打开期间不得同步发送公屏消息（run66 22:53:41 / 22:54:24）
# ---------------------------------------------------------------------------


class _SeatCardDom:
    """资料卡开合状态：点头像才打开，press_back 才关闭。"""

    def __init__(self):
        self.card_attached = False
        self.seat_off_clicked = False
        self.back_sources = []


class _SeatCardElement:
    def __init__(self, dom, kind, text=None):
        self.dom = dom
        self.kind = kind
        self._text = text

    @property
    def text(self):
        return self._text

    def click(self):
        if self.kind == "seat_avatar":
            self.dom.card_attached = True
        elif self.kind == "seat_off":
            self.dom.seat_off_clicked = True


class _ScreenSendCardHandler(DummyHandler):
    OCCUPANT = "Bob"

    def __init__(self, desks, dom):
        super().__init__(desks)
        self.dom = dom
        self.controller = None
        self.key_actions = self
        self.screen_sends = []
        self.blocked_send_attempts = 0

    def press_back(self, source="seat_flow"):
        self.dom.back_sources.append(source)
        self.dom.card_attached = False

    def find_child_element(self, parent, key, log_failure=True):
        if key == "left_seat":
            return _SeatCardElement(self.dom, "seat_avatar")
        if key == "left_label":
            return _SeatCardElement(self.dom, "label", text=self.OCCUPANT)
        return None

    def try_find_element(self, element_key, log=False, clickable=False):
        if self.dom.card_attached and element_key in ("souler_name", "user_name"):
            return _SeatCardElement(self.dom, element_key, text=self.OCCUPANT)
        return None

    def wait_for_element_clickable(self, key, timeout=10):
        assert key == "seat_off"
        return _SeatCardElement(self.dom, "seat_off")

    def wait_for_any_element(self, keys, timeout=10, quiet=False):
        if not self.dom.card_attached:
            return None, None
        return "souler_name", _SeatCardElement(self.dom, "souler_name", text=self.OCCUPANT)

    def send_message(self, message):
        card_attached = self.dom.card_attached
        self.screen_sends.append((message, card_attached))
        if card_attached:
            # 真机上资料卡挡住 input_box_entry，send_message 会等两次各 10s 后放弃。
            self.blocked_send_attempts += 1
            return {"error": "cannot find input box entry, might be in loading"}
        return {"success": "sent"}


@pytest.mark.asyncio
async def test_occupied_seat_screen_message_waits_for_avatar_card_to_close(monkeypatch):
    """run66 P2-C：命中 higher-or-equal 分支时，``Cannot seat ...`` 必须在资料卡关闭后发送。

    资料卡打开期间同步调用 ``send_screen_message`` 会被卡片遮挡输入框，
    造成 2×10s 等待、``sent:false`` 和约 45s 的事件循环空窗。
    """
    dom = _SeatCardDom()
    handler = _ScreenSendCardHandler([_desk() for _ in range(6)], dom)

    controller = AppContainer.__new__(AppContainer)
    controller.ui_lock = asyncio.Lock()
    controller.logger = None
    handler.controller = controller

    async def get_by_username(username):
        # Chainer L5 与占座者 Bob L5 同级，命中 user.level <= souler.level 分支。
        return _user(5)

    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    manager = _manager(handler, RecordingSeatUI(handler))
    manager._users = SimpleNamespace(get_by_username=get_by_username)

    events = []

    class _Runtime:
        def emit(self, event, ctx=None):
            events.append((event, ctx))

    dispatch = MessageDispatch(handler=handler)
    dispatch._runtime = _Runtime()
    manager._messenger = dispatch

    await manager.check_user_specific_seat("Chainer", 1)

    expected_messages = [
        "Welcome Chainer!",
        "Cannot seat Chainer: Seat 1 occupied by higher level user",
    ]
    assert dom.seat_off_clicked is False
    assert dom.card_attached is False
    assert handler.blocked_send_attempts == 0, "资料卡打开期间不应尝试发送公屏消息"
    assert handler.screen_sends == [(message, False) for message in expected_messages]
    screen_events = [ctx for event, ctx in events if event == "message.dispatch.screen"]
    assert screen_events == [
        {"message_len": len(message), "sent": True} for message in expected_messages
    ]


@pytest.mark.asyncio
async def test_occupied_seat_same_user_logs_info_not_error(monkeypatch):
    """run81 DEF-81-2：用户已在自己的预订座位上属正常幂等态，应记 INFO 而非 ERROR。"""
    dom = _SeatCardDom()
    handler = _ScreenSendCardHandler([_desk() for _ in range(6)], dom)

    controller = AppContainer.__new__(AppContainer)
    controller.ui_lock = asyncio.Lock()
    controller.logger = None
    handler.controller = controller

    monkeypatch.setattr(seat_check_module.asyncio, "sleep", AsyncMock())

    infos = []
    errors = []
    handler.logger = SimpleNamespace(
        info=lambda message: infos.append(message),
        warning=lambda message: None,
        error=lambda message: errors.append(message),
    )
    manager = _manager(handler, RecordingSeatUI(handler))

    await manager.check_user_specific_seat("Bob", 1)

    assert dom.seat_off_clicked is False
    assert dom.card_attached is False
    assert errors == []
    assert any("Souler Bob is already in seat 1" in msg for msg in infos)
