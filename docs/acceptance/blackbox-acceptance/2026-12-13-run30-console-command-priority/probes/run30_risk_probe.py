"""run30 #582 遗留风险 R1/R2 的独立取证探针。

R1：`find_owner_seat` / `accompany_user` 让出时返回 `{'deferred': 'operator_pending'}`，
    调用方是否把它当失败渲染/上报到房间或 WARNING 日志。
R2：`send_message` 以 input_queue 非空为判据，普通公屏发言是否会被丢掉；
    同批排在控制台命令之后的普通发言在发送时判据是否已为真。

契约：让位最终形状统一为 `{"deferred": "operator_pending"}`（不再携带 error 键）。

探针断言「缺陷确实存在」，因此缺陷复现时输出 DEFECT 且整体退 0；
若修复后不再复现，输出 PASS（说明风险已消除）。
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
from ushareiplay.modules.shared.roles import RolePolicy

DEFERRED = {"deferred": "operator_pending"}
RESULTS: list[tuple[str, str]] = []


def record(status: str, detail: str) -> None:
    RESULTS.append((status, detail))
    print(f"{status}|{detail}", flush=True)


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


async def _resolve_visible_username(nickname):
    return nickname


class _FakeSeatService:
    async def find_owner_seat(self, force_relocate=False):
        return dict(DEFERRED)

    async def accompany_user(self, target_username, sender_username=None):
        return dict(DEFERRED)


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


async def check_r1_seat_command_renders_error() -> bool:
    # 走真实派发路径：SeatCommand 返回让位结果，DispatchCommand 决定是否渲染成
    # 房间消息。让位被渲染（execute 返回非 None）就是用户可见缺陷。
    find_command = SeatCommand(_seat_controller())
    find_rendered = await _dispatch().execute(
        find_command, _message(":seat"), {**SEAT_INFO, "parameters": []}
    )

    accompany_command = SeatCommand(_seat_controller())
    accompany_rendered = await _dispatch().execute(
        accompany_command,
        _message(":seat 3 Alex"),
        {**SEAT_INFO, "parameters": ["3", "Alex"]},
    )

    defect = find_rendered is not None or accompany_rendered is not None
    record(
        "DEFECT" if defect else "PASS",
        f"R1a :seat rendered={find_rendered!r} | :seat 3 <user> rendered={accompany_rendered!r}",
    )
    return defect


async def check_r1_after_create_warning() -> bool:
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
    hits = [line for line in logger.warnings if "Failed to seat owner" in line]
    defect = bool(hits)

    if party._owner_seat_retry_task is not None:
        party._owner_seat_retry_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await party._owner_seat_retry_task

    record(
        "DEFECT" if defect else "PASS",
        f"R1b warnings={logger.warnings} deferred_info={[l for l in logger.info_lines if 'deferred' in l.lower()]} retry_scheduled={retry_scheduled}",
    )
    return defect


class _RecordingKeyActions:
    def __init__(self):
        self.calls: list[str] = []

    def switch_to_app(self):
        self.calls.append("switch_to_app")
        return True


class _RecordingFinder:
    def __init__(self):
        self.calls: list[str] = []

    def is_interrupted(self):
        self.calls.append("is_interrupted")
        return False

    def wait_for_element_clickable(self, *args, **kwargs):
        self.calls.append("wait_for_element_clickable")
        return None

    def try_find_element(self, *args, **kwargs):
        self.calls.append("try_find_element")
        return None


def check_r2_utterance_dropped_when_pending() -> bool:
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = SimpleNamespace(
        runtime_input=SimpleNamespace(has_pending_input=lambda: True)
    )
    handler.key_actions = _RecordingKeyActions()
    handler.element_finder = _RecordingFinder()
    handler.logger = _RecordingLogger()
    dispatch = MessageDispatch(handler=handler)

    utterance = "Welcome 小明!"
    result = dispatch.send_screen_message(utterance)
    recorded_as_own = dispatch.is_own_message(utterance)
    has_retry_store = any(hasattr(dispatch, name) for name in ("_queue", "_pending", "_retry"))

    defect = result == DEFERRED and recorded_as_own is False and has_retry_store is False
    record(
        "DEFECT" if defect else "PASS",
        f"R2a normal utterance result={result} recorded_as_own={recorded_as_own} retry_store={has_retry_store} ui_calls={handler.key_actions.calls}",
    )
    return defect


async def check_r2_same_batch_window() -> bool:
    input_queue = queue.Queue()
    message_queue = MessageQueue()
    observations: list[tuple[str, bool]] = []

    def _send(text):
        observations.append((text, pipeline.has_pending_input()))

    pipeline = RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=_send,
        message_queue=message_queue,
    )

    input_queue.put({"content": "/skip", "source": "console"})
    input_queue.put({"content": "hello1", "source": "console"})
    input_queue.put({"content": "hello2", "source": "console"})

    await pipeline.route_pending_input()

    # 发送 hello1 时 input_queue 仍有 hello2 -> 真实 send_message 守卫会返回 deferred。
    pending_when_sent = [pending for _text, pending in observations]
    defect = True in pending_when_sent
    record(
        "DEFECT" if defect else "PASS",
        f"R2b same-batch send observations={observations}",
    )
    return defect


async def check_r2_pending_persists_during_command() -> bool:
    input_queue = queue.Queue()
    pipeline = RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=lambda _text: None,
        message_queue=MessageQueue(),
    )
    input_queue.put({"content": "/skip", "source": "console"})
    await pipeline.drain_meta_only()
    retained = input_queue.qsize()
    defect = retained == 1
    record(
        "DEFECT" if defect else "PASS",
        f"R2c non-meta input retained in input_queue during command execution = {retained}",
    )
    return defect


async def main() -> int:
    r1a = await check_r1_seat_command_renders_error()
    r1b = await check_r1_after_create_warning()
    r2a = check_r2_utterance_dropped_when_pending()
    r2b = await check_r2_same_batch_window()
    r2c = await check_r2_pending_persists_during_command()

    print(
        f"SUMMARY|R1_defect={int(r1a or r1b)}|R2_defect={int(r2a or r2b or r2c)}|"
        f"r1a={int(r1a)} r1b={int(r1b)} r2a={int(r2a)} r2b={int(r2b)} r2c={int(r2c)}",
        flush=True,
    )
    # 探针成功 = 风险结论被取到（无论缺陷是否存在）。
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
