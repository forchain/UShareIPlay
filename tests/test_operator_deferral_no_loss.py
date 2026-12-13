"""run30 #582 遗留缺陷回归：让位不是失败、普通发言只延迟不丢失。

R1：`:seat` / `:seat 3 <user>` 让位时不得渲染成错误、不得告警；
    让位清除后同一命令可正常执行。
R2：操作员让位期间的普通公屏发言必须被缓冲并按序补发（恰好一次），
    同批排在控制台命令之后的发言不得因后续输入而丢失。
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import queue
from contextlib import asynccontextmanager, contextmanager
from types import SimpleNamespace

import pytest

from ushareiplay.adapters.inbound.chat.seat import SeatCommand
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline
from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.modules.command.use_cases import DispatchCommand
from ushareiplay.modules.room.use_cases import PartyService
from ushareiplay.modules.shared.roles import RolePolicy

DEFERRED = {"deferred": "operator_pending"}
LEGACY_DEFERRED = {"error": "deferred: operator command pending"}


# --------------------------------------------------------------------------- #
# R1：DispatchCommand / SeatCommand
# --------------------------------------------------------------------------- #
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


class _SeatServiceStub:
    def __init__(self, find_results=None, accompany_results=None):
        self._find = list(find_results or [])
        self._accompany = list(accompany_results or [])
        self.find_calls = 0
        self.accompany_calls = 0

    async def find_owner_seat(self, force_relocate=False):
        self.find_calls += 1
        return self._find.pop(0)

    async def accompany_user(self, target_username, sender_username=None):
        self.accompany_calls += 1
        return self._accompany.pop(0)


async def _resolve_visible_username(nickname):
    return nickname


def _seat_controller(seat_service):
    return SimpleNamespace(
        soul_handler=SimpleNamespace(logger=logging.getLogger("seat_test")),
        music_handler=None,
        room_state=SimpleNamespace(is_guest_room=False),
        seat_service=seat_service,
        info_manager=SimpleNamespace(resolve_visible_username=_resolve_visible_username),
        seat_observation=None,
    )


def _dispatch():
    return DispatchCommand(
        policy=RolePolicy({"room_owner": "Joyer"}),
        catalogue=None,
        users=_FakeUsers(),
        runtime=_FakeRuntime(),
        clock=_FakeClock(),
        silence=_FakeSilence(),
    )


def _message(content=":seat", nickname="Joyer"):
    return SimpleNamespace(
        content=content, nickname=nickname, silent=False, sleep_exempt=False
    )


def _seat_info(parameters):
    return {
        "prefix": "seat",
        "parameters": parameters,
        "level": 4,
        "retry": False,
        "error_template": "Failed to apply for seat, because {error}",
        "response_template": "{success}",
    }


@pytest.mark.asyncio
async def test_seat_command_deferred_is_not_rendered_as_error():
    seat = _SeatServiceStub(find_results=[DEFERRED])
    command = SeatCommand(_seat_controller(seat))

    result = await _dispatch().execute(command, _message(":seat"), _seat_info([]))

    assert result is None, "让位不得套 error_template 产生房间消息"
    assert seat.find_calls == 1, "让位不重试"


@pytest.mark.asyncio
async def test_accompany_command_deferred_is_not_rendered_as_error():
    seat = _SeatServiceStub(accompany_results=[DEFERRED])
    command = SeatCommand(_seat_controller(seat))

    result = await _dispatch().execute(
        command, _message(":seat 3 Alex"), _seat_info(["3", "Alex"])
    )

    assert result is None
    assert seat.accompany_calls == 1


@pytest.mark.asyncio
async def test_seat_command_runs_once_deferral_clears():
    seat = _SeatServiceStub(find_results=[DEFERRED, {"success": "Seated"}])
    command = SeatCommand(_seat_controller(seat))
    use_case = _dispatch()

    assert await use_case.execute(command, _message(":seat"), _seat_info([])) is None
    assert (
        await use_case.execute(command, _message(":seat"), _seat_info([]))
        == "Seated @Joyer"
    )


@pytest.mark.asyncio
async def test_seat_command_legacy_error_deferral_is_normalized_not_broadcast():
    seat = _SeatServiceStub(find_results=[LEGACY_DEFERRED])
    command = SeatCommand(_seat_controller(seat))

    result = await _dispatch().execute(command, _message(":seat"), _seat_info([]))

    assert result is None


class _RecordingLogger:
    def __init__(self):
        self.info_lines = []
        self.warnings = []

    def info(self, message):
        self.info_lines.append(str(message))

    def warning(self, message):
        self.warnings.append(str(message))

    def error(self, message):
        pass


def _party_service(logger, seat_callable):
    party = PartyService.__new__(PartyService)
    party._logger = logger
    party._on_sync_profile = None
    party._on_after_create_notice = None
    party._on_after_create_seat = seat_callable
    party._on_after_create_automation = None
    party._on_memory_consolidate = None
    party._room_state = SimpleNamespace(
        promote_to_host_room=lambda party_id: None, recommendation_enabled=False
    )
    party._driver = SimpleNamespace(get_party_id=lambda: "party-1")
    party.reset_party_time = lambda: None
    party._sync_profile_from_ui = lambda: None
    party.SEAT_OWNER_RETRY_DELAY_SECONDS = 0.01
    return party


@pytest.mark.asyncio
async def test_after_party_created_does_not_warn_on_deferred_seat():
    logger = _RecordingLogger()

    async def _deferred_seat():
        return dict(DEFERRED)

    party = _party_service(logger, _deferred_seat)
    await party._after_party_created()

    assert not any(
        "Failed to seat owner" in line for line in logger.warnings
    ), "让位不是失败，不得告警"
    task = party._owner_seat_retry_task
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


@pytest.mark.asyncio
async def test_after_party_created_retries_owner_seat_after_deferral():
    logger = _RecordingLogger()
    calls = {"count": 0}

    async def _seat():
        calls["count"] += 1
        return dict(DEFERRED) if calls["count"] == 1 else {"success": "seated"}

    party = _party_service(logger, _seat)
    await party._after_party_created()

    assert calls["count"] == 1
    await party._owner_seat_retry_task

    assert calls["count"] == 2
    assert any("Owner successfully seated (retried)" in line for line in logger.info_lines)


# --------------------------------------------------------------------------- #
# R2：MessageDispatch 缓冲补发 + RuntimeInputPipeline 同批路由
# --------------------------------------------------------------------------- #
class _FakeSoulHandler:
    def __init__(self):
        self.pending = True
        self.sent = []
        self.logger = logging.getLogger("message_dispatch_test")

    def send_message(self, message):
        if self.pending:
            return dict(LEGACY_DEFERRED)
        self.sent.append(message)
        return None


def test_deferred_screen_message_is_replayed_exactly_once():
    handler = _FakeSoulHandler()
    dispatch = MessageDispatch(handler=handler)

    deferred = dispatch.send_screen_message("Welcome 小明!")
    assert deferred == LEGACY_DEFERRED
    assert handler.sent == []

    handler.pending = False
    assert dispatch.flush_pending() == 1
    assert handler.sent == ["Welcome 小明!"]

    # 已经补发过的消息不会再次发送。
    assert dispatch.flush_pending() == 0
    assert handler.sent == ["Welcome 小明!"]


def test_non_deferred_error_is_not_buffered():
    class _Handler(_FakeSoulHandler):
        def send_message(self, message):
            return {"error": "cannot find input box entry"}

    dispatch = MessageDispatch(handler=_Handler())

    dispatch.send_screen_message("hello")

    assert dispatch.flush_pending() == 0


def _pipeline(input_queue, sent):
    return RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=logging.getLogger("runtime_pipeline_test"),
        send_screen_message=sent.append,
        message_queue=MessageQueue(),
    )


@pytest.mark.asyncio
async def test_route_pending_input_sends_trailing_utterances_in_order():
    input_queue = queue.Queue()
    sent = []
    pipeline = _pipeline(input_queue, sent)
    input_queue.put({"content": "/skip", "source": "console"})
    input_queue.put({"content": "hello1", "source": "console"})
    input_queue.put({"content": "hello2", "source": "console"})

    routed = await pipeline.route_pending_input()

    assert routed == 1
    assert sent == ["[人工] hello1", "[人工] hello2"]
    assert pipeline.has_pending_input() is False


@pytest.mark.asyncio
async def test_drain_meta_only_handoff_routes_input_while_running():
    input_queue = queue.Queue()
    sent = []
    pipeline = _pipeline(input_queue, sent)
    input_queue.put({"content": "/skip", "source": "console"})

    await pipeline.drain_meta_only()

    assert input_queue.qsize() == 0, "运行期普通输入应搬走，不再长期压住公屏输出"
    assert pipeline.has_pending_input() is True, "仍维持让位信号给步骤检查点"


@pytest.mark.asyncio
async def test_drain_meta_only_retains_input_while_paused():
    input_queue = queue.Queue()
    sent = []
    pipeline = _pipeline(input_queue, sent)
    pipeline.toggle_paused("!stop")
    input_queue.put({"content": "/skip", "source": "console"})

    await pipeline.drain_meta_only()

    assert input_queue.qsize() == 1, "暂停期间普通输入仍留在队列"
    assert pipeline.paused is True
