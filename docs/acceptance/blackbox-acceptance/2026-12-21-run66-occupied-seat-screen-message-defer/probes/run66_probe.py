"""run66 黑盒验收差分探针（baseline ef088d2 vs candidate b592034）。

只通过 SeatService.check_user_specific_seat 公共入口驱动，替身 DOM 复刻
真机「资料卡挂载时 input_box_entry 被遮挡 → send_message 返回 error」的
可观测行为；不读取实现细节。三条分支：
  AC-FIX-P2C    : 同级/更高级占座 → "Cannot seat ..."（run66 57 字符消息）
  AC-FIX-NONAME : 资料卡打开但昵称未渲染 → "Failed to verify occupant on seat N"
  AC-FIX-MANAGE : click_seat_off_button 失败 → "Unable to manage seat N for ..."
"""

import asyncio
import json
import sys
from types import SimpleNamespace

from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.bootstrap.container import AppContainer
from ushareiplay.modules.seat import use_cases as seat_check_module
from tests.seat_fixtures import LIVE_DESK_ORIGIN, MOCK_DESK_HEIGHT, MOCK_DESK_WIDTH, MOCK_DESK_X
from tests.seat_support import build_seat_service


class Dom:
    def __init__(self):
        self.card_attached = False
        self.seat_off_clicked = False
        self.back_sources = []


class El:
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


class Handler:
    def __init__(self, desks, dom, *, occupant, name_mode="present", seat_off_mode="ok"):
        self.dom = dom
        self.desks = desks
        self.occupant = occupant
        self.name_mode = name_mode
        self.seat_off_mode = seat_off_mode
        self.logs = []
        self.errors = []
        self.sends = []  # (message, card_attached_at_send)
        self.blocked_send_attempts = 0
        self.controller = None
        self.key_actions = self
        self.driver = SimpleNamespace(swipe=lambda *a: None)
        self.logger = SimpleNamespace(
            info=self.logs.append,
            warning=self.logs.append,
            error=self.logs.append,
            debug=self.logs.append,
        )

    def find_elements(self, key):
        assert key == "seat_desk"
        return self.desks

    def log_error(self, message):
        self.errors.append(message)

    def press_back(self, source="seat_flow"):
        self.dom.back_sources.append(source)
        self.dom.card_attached = False

    @property
    def element_finder(self):
        return self

    def find_child_element(self, parent, key, log_failure=True):
        if key == "left_seat":
            return El(self.dom, "seat_avatar")
        if key == "left_label":
            return El(self.dom, "label", text=self.occupant)
        return None

    def try_find_element(self, element_key, log=False, clickable=False):
        if self.dom.card_attached and element_key in ("souler_name", "user_name"):
            text = None if self.name_mode == "none" else self.occupant
            return El(self.dom, element_key, text=text)
        return None

    def wait_for_element_clickable(self, key, timeout=10):
        assert key == "seat_off"
        if self.seat_off_mode == "none":
            return None
        return El(self.dom, "seat_off")

    def wait_for_any_element(self, keys, timeout=10, quiet=False):
        if not self.dom.card_attached or self.name_mode == "none":
            return None, None
        return "souler_name", El(self.dom, "souler_name", text=self.occupant)

    def send_message(self, message):
        attached = self.dom.card_attached
        self.sends.append((message, attached))
        if attached:
            self.blocked_send_attempts += 1
            return {"error": "cannot find input box entry, might be in loading"}
        return {"success": "sent"}


class DummySeatUI:
    def __init__(self, handler):
        self.handler = handler
        self.collapse_calls = 0

    async def expand_and_find_desks(self):
        desks = self.handler.element_finder.find_elements("seat_desk")
        return desks if len(desks) == 6 else None

    def scroll_to_row(self, desk_index, seat_desks, duration=100):
        return None

    async def collapse_seats(self):
        self.collapse_calls += 1
        return True


def _desk():
    return SimpleNamespace(
        size={"height": MOCK_DESK_HEIGHT, "width": MOCK_DESK_WIDTH},
        location={"x": MOCK_DESK_X, "y": LIVE_DESK_ORIGIN[1]},
    )


class CaptureRuntime:
    def __init__(self):
        self.events = []

    def emit(self, event, ctx=None):
        self.events.append((event, ctx))


async def run_case(label, *, occupant, occupant_level, user_level, seat_number, name_mode, seat_off_mode):
    dom = Dom()
    handler = Handler(
        [_desk() for _ in range(6)],
        dom,
        occupant=occupant,
        name_mode=name_mode,
        seat_off_mode=seat_off_mode,
    )
    controller = AppContainer.__new__(AppContainer)
    controller.ui_lock = asyncio.Lock()
    controller.logger = None
    handler.controller = controller

    async def get_by_username(username):
        return SimpleNamespace(level=user_level if username == "Chainer" else occupant_level)

    ui = DummySeatUI(handler)
    manager = build_seat_service(
        handler, seat_ui=ui, lease=controller.ui_session_lease
    )
    manager._users = SimpleNamespace(get_by_username=get_by_username)
    runtime = CaptureRuntime()
    dispatch = MessageDispatch(handler=handler)
    dispatch._runtime = runtime
    manager._messenger = dispatch

    await manager.check_user_specific_seat("Chainer", seat_number)

    screen_events = [ctx for ev, ctx in runtime.events if ev == "message.dispatch.screen"]
    result = {
        "label": label,
        "blocked_send_attempts": handler.blocked_send_attempts,
        "sends": [[m, a] for m, a in handler.sends],
        "screen_events": screen_events,
        "card_attached_final": dom.card_attached,
        "seat_off_clicked": dom.seat_off_clicked,
        "back_sources": dom.back_sources,
        "collapse_calls": ui.collapse_calls,
        "ui_lock_locked_after": controller.ui_lock.locked(),
    }
    print("RESULT|" + json.dumps(result, ensure_ascii=False))
    return result


async def main():
    orig_sleep = seat_check_module.asyncio.sleep

    async def noop_sleep(*_args, **_kwargs):
        return None

    seat_check_module.asyncio.sleep = noop_sleep
    try:
        await run_case(
            "AC-FIX-P2C",
            occupant="Outlier",
            occupant_level=9,
            user_level=9,
            seat_number=9,
            name_mode="present",
            seat_off_mode="ok",
        )
        await run_case(
            "AC-FIX-NONAME",
            occupant="Outlier",
            occupant_level=9,
            user_level=9,
            seat_number=9,
            name_mode="none",
            seat_off_mode="ok",
        )
        await run_case(
            "AC-FIX-MANAGE",
            occupant="Bob",
            occupant_level=3,
            user_level=9,
            seat_number=9,
            name_mode="present",
            seat_off_mode="none",
        )
    finally:
        seat_check_module.asyncio.sleep = orig_sleep


if __name__ == "__main__":
    asyncio.run(main())
