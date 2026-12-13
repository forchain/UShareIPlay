"""run30 #582 复验：让位契约统一 + R2 恰好补发一次（独立探针）。

本探针独立于实现方单测，直接断言对外可观测契约：

一、让位新形状 `{"deferred": "operator_pending"}` 在每个出口成立（且不带 error 键）：
    - `SeatCommand` :seat / :seat 3 <user>
    - `SoulHandler.send_message`
    - 建房后安排房主座位 `PartyService._after_party_created`
    - `SeatService.find_owner_seat` / `accompany_user`（步骤边界让出）

二、R2「延迟后恰好补发一次」（不丢不重）的三类情形：
    a. 同批普通发言（命令与普通发言同一批到达）
    b. 命令执行期间到达的普通输入（运行期管线先搬走输入，输出只延迟）
    c. 命令回显/回复不被误吞（延迟补发后仍记为自己的消息，不再二次派发）
"""

from __future__ import annotations

import asyncio
import contextlib
import queue
import sys
from contextlib import asynccontextmanager, contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock

from ushareiplay.adapters.inbound.chat.seat import SeatCommand
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline
from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.adapters.outbound.appium.soul.soul_handler import SoulHandler
from ushareiplay.modules.command.use_cases import DispatchCommand
from ushareiplay.modules.room.use_cases import PartyService
from ushareiplay.modules.seat.domain import DeskSnapshot, Reading
from ushareiplay.modules.seat.use_cases import SeatService
from ushareiplay.modules.shared.roles import RolePolicy

DEFERRED = {"deferred": "operator_pending"}
RESULTS: list[tuple[str, str]] = []


def record(status: str, case: str, detail: str) -> None:
    RESULTS.append((status, case, detail))
    print(f"{status}|{case}|{detail}", flush=True)


def _new_shape_ok(result) -> bool:
    return isinstance(result, dict) and result == DEFERRED and "error" not in result


# --------------------------------------------------------------------------- #
# 一、让位新形状在每个出口成立
# --------------------------------------------------------------------------- #
class _FakeSeatService:
    async def find_owner_seat(self, force_relocate=False):
        return dict(DEFERRED)

    async def accompany_user(self, target_username, sender_username=None):
        return dict(DEFERRED)


async def _resolve_visible_username(nickname):
    return nickname


def _seat_controller():
    return SimpleNamespace(
        soul_handler=SimpleNamespace(logger=MagicMock()),
        music_handler=None,
        room_state=SimpleNamespace(is_guest_room=False),
        seat_service=_FakeSeatService(),
        info_manager=SimpleNamespace(resolve_visible_username=_resolve_visible_username),
        seat_observation=None,
    )


class _FakeRuntime:
    def emit(self, event, *, ctx):
        pass

    @asynccontextmanager
    async def ui_session(self, reason):
        yield


class _FakeClock:
    async def sleep(self, seconds):
        pass


class _FakeUsers:
    async def get_or_create(self, username):
        return SimpleNamespace(level=0)


class _FakeSilence:
    @contextmanager
    def __call__(self, enabled):
        yield


def _dispatch():
    return DispatchCommand(
        policy=RolePolicy({"room_owner": "Owner"}),
        catalogue=None,
        users=_FakeUsers(),
        runtime=_FakeRuntime(),
        clock=_FakeClock(),
        silence=_FakeSilence(),
    )


SEAT_INFO = {
    "prefix": "seat",
    "parameters": [],
    "level": 4,
    "retry": False,
    "error_template": "Failed to apply for seat, because {error}",
    "response_template": "{success}",
}


def _message(content):
    return SimpleNamespace(
        content=content, nickname="Owner", silent=False, sleep_exempt=False
    )


async def check_seat_command_exits_new_shape() -> bool:
    find_raw = await SeatCommand(_seat_controller()).do_process(
        _message(":seat"), []
    )
    accompany_raw = await SeatCommand(_seat_controller()).do_process(
        _message(":seat 3 Alex"), ["3", "Alex"]
    )
    find_rendered = await _dispatch().execute(
        SeatCommand(_seat_controller()), _message(":seat"), {**SEAT_INFO, "parameters": []}
    )
    accompany_rendered = await _dispatch().execute(
        SeatCommand(_seat_controller()),
        _message(":seat 3 Alex"),
        {**SEAT_INFO, "parameters": ["3", "Alex"]},
    )
    ok = (
        _new_shape_ok(find_raw)
        and _new_shape_ok(accompany_raw)
        and find_rendered is None
        and accompany_rendered is None
    )
    record(
        "PASS" if ok else "FAIL",
        "EXIT-seat",
        f"raw :seat={find_raw} raw :seat3={accompany_raw} rendered :seat={find_rendered!r} rendered :seat3={accompany_rendered!r}",
    )
    return ok


def check_soul_handler_new_shape() -> bool:
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = SimpleNamespace(
        runtime_input=SimpleNamespace(has_pending_input=lambda: True)
    )
    handler.logger = SimpleNamespace(info=lambda *a: None, warning=lambda *a: None, error=lambda *a: None)
    result = handler.send_message("hello")
    ok = _new_shape_ok(result)
    record("PASS" if ok else "FAIL", "EXIT-send_message", f"result={result}")
    return ok


class _RecordingLogger:
    def __init__(self):
        self.info_lines: list[str] = []
        self.warnings: list[str] = []
        self.errors: list[str] = []

    def info(self, message):
        self.info_lines.append(str(message))

    def warning(self, message):
        self.warnings.append(str(message))

    def error(self, message):
        self.errors.append(str(message))


async def check_after_create_exit() -> bool:
    logger = _RecordingLogger()

    async def _deferred_seat():
        return dict(DEFERRED)

    party = PartyService.__new__(PartyService)
    party._logger = logger
    party._on_sync_profile = None
    party._on_after_create_notice = None
    party._on_after_create_seat = _deferred_seat
    party._on_after_create_automation = None
    party._on_memory_consolidate = None
    party._room_state = SimpleNamespace(
        promote_to_host_room=lambda party_id: None, recommendation_enabled=False
    )
    party._driver = SimpleNamespace(get_party_id=lambda: "party-1")
    party.reset_party_time = lambda: None
    party._sync_profile_from_ui = lambda: None
    party._owner_seat_retry_task = None
    party.SEAT_OWNER_RETRY_DELAY_SECONDS = 0.01

    await party._after_party_created()
    retry_scheduled = party._owner_seat_retry_task is not None
    if party._owner_seat_retry_task is not None:
        party._owner_seat_retry_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await party._owner_seat_retry_task

    owns_warning = any("Failed to seat owner" in line for line in logger.warnings)
    informs_deferred = any(
        "deferred" in line.lower() and "owner" in line.lower()
        for line in logger.info_lines
    )
    ok = not owns_warning and informs_deferred and retry_scheduled
    record(
        "PASS" if ok else "FAIL",
        "EXIT-after_create",
        f"failed_warning={owns_warning} informs_deferred={informs_deferred} retry_scheduled={retry_scheduled} warnings={logger.warnings}",
    )
    return ok


def _reading(seat_number: int) -> Reading:
    return Reading(
        occupied=False,
        is_empty=True,
        label=str(seat_number),
        has_state=False,
        has_default=True,
        has_rank=False,
        avatar_images=1,
    )


def _desks() -> list[DeskSnapshot]:
    return [
        DeskSnapshot(
            desk_id=f"desk-{index}",
            bounds={"x": 0, "y": 0, "width": 100, "height": 50},
            displayed=True,
            left=_reading(index * 2 + 1),
            right=_reading(index * 2 + 2),
            left_has_seat=True,
            right_has_seat=True,
            interactable=True,
        )
        for index in range(6)
    ]


class _FakeSeatPanel:
    is_handler_ready = True
    last_failure_reason = ""

    async def expand_and_find_desk_snapshots(self):
        return _desks()

    def scroll_to_row(self, desk_index, seat_desks=None, duration=100):
        return True

    async def collapse(self):
        return True


class _FakeIdentityUsers:
    async def is_same_identity(self, first, second):
        return first == second


def _seat_service_with_preemption() -> SeatService:
    return SeatService(
        panel=_FakeSeatPanel(),
        invite_driver=SimpleNamespace(),
        reservations=SimpleNamespace(),
        users=_FakeIdentityUsers(),
        has_pending_input=lambda: True,
    )


async def check_seat_service_exits_new_shape() -> bool:
    service = _seat_service_with_preemption()
    find_result = await service.find_owner_seat()
    accompany_result = await service.accompany_user("Alex", sender_username="Alex")
    ok = _new_shape_ok(find_result) and _new_shape_ok(accompany_result)
    record(
        "PASS" if ok else "FAIL",
        "EXIT-seat_service",
        f"find_owner_seat={find_result} accompany_user={accompany_result}",
    )
    return ok


# --------------------------------------------------------------------------- #
# 二、R2「延迟后恰好补发一次」
# --------------------------------------------------------------------------- #
class _DeferrableHandler:
    def __init__(self, pending=True):
        self.pending = pending
        self.sent: list[str] = []
        self.logger = _RecordingLogger()

    def send_message(self, message):
        if self.pending:
            return dict(DEFERRED)
        self.sent.append(message)
        return None


def _pipeline(input_queue, dispatch):
    return RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=dispatch.send_screen_message,
        message_queue=MessageQueue(),
    )


async def check_r2_same_batch_exactly_once() -> bool:
    handler = _DeferrableHandler(pending=True)
    dispatch = MessageDispatch(handler=handler)
    input_queue = queue.Queue()
    pipeline = _pipeline(input_queue, dispatch)

    input_queue.put({"content": "/skip", "source": "console"})
    input_queue.put({"content": "hello1", "source": "console"})
    input_queue.put({"content": "hello2", "source": "console"})

    await pipeline.route_pending_input()
    buffered_before = len(dispatch._pending)
    sent_before_flush = list(handler.sent)

    handler.pending = False
    delivered = dispatch.flush_pending()
    sent_after_flush = list(handler.sent)
    again = dispatch.flush_pending()

    ok = (
        buffered_before == 2
        and sent_before_flush == []
        and delivered == 2
        and sent_after_flush == ["[人工] hello1", "[人工] hello2"]
        and again == 0
    )
    record(
        "PASS" if ok else "FAIL",
        "R2-exactly-once-same-batch",
        f"buffered_before={buffered_before} sent_before_flush={sent_before_flush} delivered={delivered} sent_after={sent_after_flush} second_flush={again}",
    )
    return ok


async def check_r2_input_during_command_exactly_once() -> bool:
    handler = _DeferrableHandler(pending=False)
    dispatch = MessageDispatch(handler=handler)
    input_queue = queue.Queue()
    pipeline = _pipeline(input_queue, dispatch)

    # 命令执行中到达的普通输入：运行期管线把它搬进命令队列并置让位信号。
    input_queue.put({"content": "/skip", "source": "console"})
    await pipeline.drain_meta_only()
    queue_drained = input_queue.qsize() == 0
    preempted = pipeline.has_pending_input() is True

    # 命令执行期间产生的普通输出：只延迟，不丢弃。
    handler.pending = True
    reply = dispatch.send_screen_message("正在处理，请稍候")
    buffered_during = len(dispatch._pending)
    sent_during = list(handler.sent)

    # 命令结束：输入清空、让位信号复位，随后补发。
    await pipeline.drain()
    handler.pending = False
    delivered = dispatch.flush_pending()
    sent_after = list(handler.sent)
    again = dispatch.flush_pending()

    ok = (
        queue_drained
        and preempted
        and reply == DEFERRED
        and buffered_during == 1
        and sent_during == []
        and delivered == 1
        and sent_after == ["正在处理，请稍候"]
        and again == 0
    )
    record(
        "PASS" if ok else "FAIL",
        "R2-exactly-once-during-command",
        f"input_queue_after_listen={input_queue.qsize()} preempted={preempted} reply={reply} buffered={buffered_during} sent_during={sent_during} delivered={delivered} sent_after={sent_after} second_flush={again}",
    )
    return ok


async def check_r2_echo_reply_not_swallowed() -> bool:
    handler = _DeferrableHandler(pending=True)
    dispatch = MessageDispatch(handler=handler)

    echo = "命令回显: done"
    reply = "回复: 已为你占座"

    first_echo = dispatch.send_screen_message(echo)
    first_reply = dispatch.send_screen_message(reply)
    buffered = len(dispatch._pending)
    own_before = dispatch.is_own_message(echo)

    handler.pending = False
    delivered = dispatch.flush_pending()
    sent_after = list(handler.sent)
    own_after_echo = dispatch.is_own_message(echo)
    own_after_reply = dispatch.is_own_message(reply)
    again = dispatch.flush_pending()

    ok = (
        first_echo == DEFERRED
        and first_reply == DEFERRED
        and buffered == 2
        and own_before is False
        and delivered == 2
        and sent_after == [echo, reply]
        and own_after_echo is True
        and own_after_reply is True
        and again == 0
    )
    record(
        "PASS" if ok else "FAIL",
        "R2-echo-reply-not-swallowed",
        f"first_echo={first_echo} first_reply={first_reply} buffered={buffered} own_before={own_before} delivered={delivered} sent_after={sent_after} own_echo={own_after_echo} own_reply={own_after_reply} second_flush={again}",
    )
    return ok


async def main() -> int:
    checks = [
        await check_seat_command_exits_new_shape(),
        check_soul_handler_new_shape(),
        await check_after_create_exit(),
        await check_seat_service_exits_new_shape(),
        await check_r2_same_batch_exactly_once(),
        await check_r2_input_during_command_exactly_once(),
        await check_r2_echo_reply_not_swallowed(),
    ]
    failed = sum(1 for ok in checks if not ok)
    print(
        f"SUMMARY|total={len(checks)}|passed={len(checks) - failed}|failed={failed}",
        flush=True,
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
