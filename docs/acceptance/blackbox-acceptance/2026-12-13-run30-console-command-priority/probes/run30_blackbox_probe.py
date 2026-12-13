"""run30 #582 黑盒验收探针（独立实现，不使用开发者测试模块）。

观察的是运行时对外可观测的行为，而不是实现细节：

- 事件批次：控制台输入在批次执行期间到达时，批次是否在下一个事件边界让出，
  并把输入搬进命令队列（而不是被整批 Appium 调用饿到最后）。
- 输入管线：搬运是否只路由不执行、是否不丢不重。
- 命令队列：operator 来源是否优先、同来源是否保持 FIFO、非 operator 长命令
  在 operator 输入已到达时是否让回队列。
- 公屏发送 / 房名写入：operator 输入已到达时是否在碰 UI 之前让位、是否不落库。
- 座位重扫：是否在步骤边界中止、半份扫描是否不进入 ledger、是否收起面板。
- !stop：同步暂停语义是否仍然即时、是否压过普通输入让出。

同一份探针可跑在修复前（main）与修复后（PR head）：
- 修复后：所有 AC 断言通过。
- 修复前：缺少新能力时报告 SKIP；事件批次用例报告 REPRO（原症状）。
"""

from __future__ import annotations

import asyncio
import dataclasses
import inspect
import queue
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.adapters.inbound.runtime.runtime_services import (
    RuntimeInputPipeline,
    RuntimeQueueDrainer,
)
from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.adapters.outbound.appium.soul.soul_handler import SoulHandler
from ushareiplay.core.runtime_context import EventRuntimeContext
from ushareiplay.core.ui_session_lease import UISessionLease
from ushareiplay.modules.room.room_profile import RoomProfileManager
from ushareiplay.modules.room.use_cases import RoomStateService
from ushareiplay.modules.seat.domain import DeskSnapshot, Reading
from ushareiplay.modules.seat.use_cases import SeatObservationService
from ushareiplay.modules.shared.message_info import MessageInfo

RESULTS: list[tuple[str, str, str]] = []


def record(status: str, case: str, detail: str) -> None:
    RESULTS.append((status, case, detail))
    print(f"{status}|{case}|{detail}", flush=True)


def _pipeline(input_queue, message_queue=None, sent=None):
    return RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=(sent.append if sent is not None else (lambda _m: None)),
        message_queue=message_queue,
    )


def _supports_new_input_api(pipeline) -> bool:
    return hasattr(pipeline, "has_pending_input") and hasattr(pipeline, "route_pending_input")


def _build_runtime_ctx(pipeline):
    field_names = {field.name for field in dataclasses.fields(EventRuntimeContext)}
    kwargs = {"lease": UISessionLease()}
    if "has_pending_input" in field_names:
        kwargs["has_pending_input"] = pipeline.has_pending_input
    if "route_pending_input" in field_names:
        kwargs["route_pending_input"] = pipeline.route_pending_input
    return EventRuntimeContext(**kwargs), field_names


def _make_event_manager(input_queue, message_queue, executed, sleep_seconds=0.0):
    pipeline = _pipeline(input_queue, message_queue)
    runtime_ctx, field_names = _build_runtime_ctx(pipeline)

    class _FirstModule:
        class event:
            @staticmethod
            async def handle(key, wrapper):
                executed.append(key)
                if sleep_seconds:
                    await asyncio.sleep(sleep_seconds)
                input_queue.put({"content": "/skip", "source": "console"})
                return None

    class _SecondModule:
        class event:
            @staticmethod
            async def handle(key, wrapper):
                executed.append(key)
                return None

    handler = SimpleNamespace(logger=MagicMock())
    manager = EventManager(handler)
    manager._initialized = True
    manager.configure_runtime(runtime_ctx)
    manager.element_to_event = {
        "chat_messages": "mod_first",
        "party_setting_button": "mod_second",
    }
    manager.event_modules = {
        "mod_first": _FirstModule(),
        "mod_second": _SecondModule(),
    }
    manager._find_element_in_page_source = lambda root, key, module: MagicMock()
    return manager, pipeline, field_names


async def case_event_batch_yields_for_operator_input() -> None:
    input_queue = queue.Queue()
    message_queue = MessageQueue()
    executed: list[str] = []
    manager, pipeline, field_names = _make_event_manager(
        input_queue, message_queue, executed, sleep_seconds=0.2
    )

    triggered = await manager._process_events_once(
        "<root><chat_messages/><party_setting_button/></root>"
    )
    queued = [m.content for m in (await message_queue.get_all_messages()).values()]

    if "has_pending_input" not in field_names:
        # 修复前：批次不检查输入，两个事件都跑完，输入仍躺在 input_queue。
        if executed == ["chat_messages", "party_setting_button"] and input_queue.qsize() == 1 and queued == []:
            record(
                "REPRO",
                "AC-A1",
                f"pre-fix symptom reproduced: executed={executed} input_still_pending={input_queue.qsize()} queued={queued}",
            )
        else:
            record(
                "FAIL",
                "AC-A1",
                f"pre-fix expectation mismatch: executed={executed} input_pending={input_queue.qsize()} queued={queued}",
            )
        return

    ok = executed == ["chat_messages"] and triggered == 1 and not pipeline.has_pending_input() and queued == ["/skip"]
    record(
        "PASS" if ok else "FAIL",
        "AC-A1",
        f"executed={executed} triggered={triggered} input_pending={pipeline.has_pending_input()} queued={queued}",
    )


async def case_route_is_move_only_and_not_lost() -> None:
    input_queue = queue.Queue()
    message_queue = MessageQueue()
    sent: list[str] = []
    pipeline = _pipeline(input_queue, message_queue, sent)
    if not _supports_new_input_api(pipeline):
        record("SKIP", "AC-A2", "route_pending_input API absent (pre-fix)")
        return

    input_queue.put({"content": "/skip", "source": "console"})
    input_queue.put({"content": "hello", "source": "console"})
    routed = await pipeline.route_pending_input()
    queued = [m.content for m in (await message_queue.get_all_messages()).values()]
    again = await pipeline.route_pending_input()
    ok = (
        routed == 1
        and queued == ["/skip"]
        and again == 0
        and not pipeline.has_pending_input()
        and len(sent) == 1
    )
    record(
        "PASS" if ok else "FAIL",
        "AC-A2",
        f"routed={routed} queued={queued} second_route={again} pending={pipeline.has_pending_input()} screen={sent}",
    )


class _RecordingCommandManager:
    def __init__(self):
        self.received: list[str] = []

    async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
        for message in messages:
            self.received.append(message.content)
        return len(messages)


class _PendingInput:
    def __init__(self, pending: bool):
        self.pending = pending
        self.paused = False

    def has_pending_input(self) -> bool:
        return self.pending


def _drainer(message_queue, command_manager, runtime_input=None):
    return RuntimeQueueDrainer(
        handler=SimpleNamespace(key_actions=SimpleNamespace(switch_to_app=lambda: True)),
        command_manager=command_manager,
        send_screen_message=lambda _m: None,
        message_queue=message_queue,
        logger=MagicMock(),
        runtime_input=runtime_input,
    )


async def _fill(message_queue, rows):
    for content, source in rows:
        await message_queue.put_message(MessageInfo(content=content, nickname="Owner", source=source))


async def case_operator_priority_and_fifo() -> None:
    message_queue = MessageQueue()
    await _fill(
        message_queue,
        [
            (":timer batch", "timer"),
            (":screen reply", "screen"),
            ("/skip", "console"),
            ("/info", "agent_spool"),
        ],
    )
    command_manager = _RecordingCommandManager()
    await _drainer(message_queue, command_manager).drain()
    order = list(command_manager.received)

    message_queue2 = MessageQueue()
    await _fill(
        message_queue2,
        [("/skip-one", "console"), (":timer batch", "timer"), ("/skip-two", "console")],
    )
    command_manager2 = _RecordingCommandManager()
    await _drainer(message_queue2, command_manager2).drain()
    fifo = list(command_manager2.received)

    ok = order == ["/skip", "/info", ":timer batch", ":screen reply"] and fifo == [
        "/skip-one",
        "/skip-two",
        ":timer batch",
    ]
    record(
        "PASS" if ok else "FAIL",
        "AC-A3",
        f"cross_source={order} same_source_fifo={fifo}",
    )


async def case_batch_command_defers_when_operator_pending() -> None:
    message_queue = MessageQueue()
    await _fill(message_queue, [(":timer batch", "timer")])
    command_manager = _RecordingCommandManager()
    runtime_input = _PendingInput(pending=True)

    drained, commands = await _drainer(message_queue, command_manager, runtime_input).drain()
    deferred_ok = (drained, commands) == (0, 0) and command_manager.received == [] and message_queue.get_queue_size() == 1

    runtime_input.pending = False
    drained2, commands2 = await _drainer(message_queue, command_manager, runtime_input).drain()
    resumed_ok = (drained2, commands2) == (1, 1) and command_manager.received == [":timer batch"] and message_queue.get_queue_size() == 0

    # operator 来源自身不应被 pending 挡回（它就是要被执行的那条）。
    message_queue2 = MessageQueue()
    await _fill(message_queue2, [("/skip", "console")])
    command_manager2 = _RecordingCommandManager()
    drained3, commands3 = await _drainer(
        message_queue2, command_manager2, _PendingInput(pending=True)
    ).drain()
    operator_ok = (drained3, commands3) == (1, 1) and command_manager2.received == ["/skip"]

    ok = deferred_ok and resumed_ok and operator_ok
    record(
        "PASS" if ok else "FAIL",
        "AC-A4",
        f"deferred=({drained},{commands}) size_after={message_queue.get_queue_size()} resumed=({drained2},{commands2}) operator=({drained3},{commands3}) received={command_manager2.received}",
    )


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


class _FakeSession:
    def __init__(self, panel):
        self.panel = panel

    async def __aenter__(self):
        self.panel.session_entries += 1
        return True

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _FakeSeatPanel:
    def __init__(self, desks, on_scroll=None):
        self.desks = desks
        self.on_scroll = on_scroll
        self.expanded = False
        self.collapsed = 0
        self.session_entries = 0
        self.scrolls: list[int] = []

    @property
    def is_handler_ready(self):
        return True

    @property
    def can_probe_ui(self):
        return False

    @property
    def holds_session(self):
        return False

    def session(self, reason="", **kwargs):
        return _FakeSession(self)

    async def expand_and_find_desk_snapshots(self):
        self.expanded = True
        return list(self.desks)

    def find_on_screen_desks(self):
        return list(self.desks)

    def scroll_to_row(self, desk_index, seat_desks=None, duration=100):
        self.scrolls.append(desk_index)
        if self.on_scroll is not None:
            self.on_scroll(desk_index)
        return True

    async def collapse(self):
        self.expanded = False
        self.collapsed += 1
        return True

    def read_focus_count(self):
        return None


async def case_seat_rescan_aborts() -> None:
    if "has_pending_input" not in inspect.signature(SeatObservationService.__init__).parameters:
        record("SKIP", "AC-A5", "SeatObservationService.has_pending_input API absent (pre-fix)")
        return
    # 5a：调用前就已有 pending -> 不取锁、不展开、不滚动。
    panel = _FakeSeatPanel(_desks())
    observation = SeatObservationService(panel=panel, has_pending_input=lambda: True)
    result_before = await observation.expand_rescan_and_collapse(None)
    before_ok = (
        result_before is False
        and panel.expanded is False
        and panel.collapsed == 0
        and panel.scrolls == []
    )

    # 5b：扫描中途（第一次滚动后）到达 pending -> 步骤边界中止，半份扫描不 apply。
    pending = {"value": False}
    panel2 = _FakeSeatPanel(_desks(), on_scroll=lambda _index: pending.update(value=True))
    observation2 = SeatObservationService(
        panel=panel2, has_pending_input=lambda: pending["value"]
    )
    applied: list[object] = []
    observation2.ledger.apply = lambda change: applied.append(change)
    result_mid = await observation2.expand_rescan_and_collapse(None)
    mid_ok = (
        result_mid is False
        and applied == []
        and panel2.expanded is False
        and panel2.collapsed >= 1
        and 0 in panel2.scrolls
    )

    ok = before_ok and mid_ok
    record(
        "PASS" if ok else "FAIL",
        "AC-A5",
        f"before_lock=(result={result_before},expanded={panel.expanded},scrolls={panel.scrolls}) mid_scan=(result={result_mid},apply_calls={len(applied)},collapsed={panel2.collapsed},scrolls={panel2.scrolls})",
    )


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


def case_send_message_defers() -> None:
    handler = SoulHandler.__new__(SoulHandler)
    handler.controller = SimpleNamespace(
        runtime_input=SimpleNamespace(has_pending_input=lambda: True)
    )
    handler.key_actions = _RecordingKeyActions()
    handler.element_finder = _RecordingFinder()
    handler.logger = SimpleNamespace(warning=lambda *a: None, error=lambda *a: None)

    try:
        result = handler.send_message("hello")
    except Exception as exc:  # pre-fix path has no early guard and needs more UI attrs
        record("SKIP", "AC-A6", f"pre-fix send_message cannot be exercised without UI: {type(exc).__name__}")
        return
    touched = handler.key_actions.calls + handler.element_finder.calls
    ok = result == {"error": "deferred: operator command pending"} and touched == []
    record("PASS" if ok else "FAIL", "AC-A6", f"result={result} ui_calls={touched}")


class _ExplodingDrawerDriver:
    def __getattr__(self, name):
        raise AssertionError(f"drawer driver touched: {name}")


def case_room_write_defers_without_losing_draft() -> None:
    if "has_pending_input" not in inspect.signature(RoomProfileManager.__init__).parameters:
        record("SKIP", "AC-A7", "RoomProfileManager.has_pending_input API absent (pre-fix)")
        return
    pending = {"value": True}
    profile = RoomProfileManager(
        handler=SimpleNamespace(logger=MagicMock(), key_actions=MagicMock()),
        drawer_driver=_ExplodingDrawerDriver(),
        room_state=RoomStateService(),
        has_pending_input=lambda: pending["value"],
    )
    profile.title_settle_seconds = 0
    profile.set_title("晚安")

    result = profile.update_title()
    draft_kept = profile.drafts.pending("title")
    ok = result == {"skipped": True, "reason": "operator_pending"} and draft_kept == "晚安"
    record(
        "PASS" if ok else "FAIL",
        "AC-A7",
        f"result={result} draft_kept={draft_kept!r}",
    )


async def case_stop_still_immediate_and_precedes_yield() -> None:
    input_queue = queue.Queue()
    pipeline = _pipeline(input_queue, MessageQueue())

    paused_state = pipeline.toggle_paused("!stop")
    sync_stop = paused_state is True and pipeline.paused is True

    # 暂停时 drain 不消费命令。
    message_queue = MessageQueue()
    await message_queue.put_message(MessageInfo(content="/skip", nickname="Owner", source="console"))
    command_manager = _RecordingCommandManager()
    drained, _ = await _drainer(message_queue, command_manager, pipeline).drain()
    paused_blocks = drained == 0 and command_manager.received == [] and message_queue.get_queue_size() == 1
    pipeline.toggle_paused("!start")

    # drain_meta_only 只消费 !stop，其余原样留在队列。
    input_queue.put({"content": "!stop", "source": "console"})
    input_queue.put({"content": "/skip", "source": "console"})
    await pipeline.drain_meta_only()
    retained = []
    while not input_queue.empty():
        retained.append(input_queue.get_nowait())
    meta_ok = pipeline.paused is True and [item["content"] for item in retained] == ["/skip"]
    pipeline.toggle_paused("!start")

    # 暂停与 pending 同时成立时，暂停检查先执行：普通输入不被路由。
    field_names = {field.name for field in dataclasses.fields(EventRuntimeContext)}
    pause_precedes = True
    if "has_pending_input" in field_names:
        input_queue2 = queue.Queue()
        input_queue2.put({"content": "/skip", "source": "console"})
        message_queue2 = MessageQueue()
        executed: list[str] = []
        manager, _, _ = _make_event_manager(input_queue2, message_queue2, executed)
        manager._runtime = EventRuntimeContext(
            lease=UISessionLease(),
            paused=lambda: True,
            has_pending_input=lambda: True,
            route_pending_input=(lambda: _noop_route()),
        )
        triggered = await manager._process_events_once(
            "<root><chat_messages/><party_setting_button/></root>"
        )
        pause_precedes = (
            triggered == 0
            and executed == []
            and input_queue2.qsize() == 1
            and message_queue2.get_queue_size() == 0
        )

    ok = sync_stop and paused_blocks and meta_ok and pause_precedes
    record(
        "PASS" if ok else "FAIL",
        "AC-A8",
        f"sync_stop={sync_stop} paused_blocks_drain={paused_blocks} meta_only_retains={meta_ok}(retained={[i['content'] for i in retained]}) pause_precedes_input={pause_precedes}",
    )


async def _noop_route():
    return 0


async def main() -> int:
    await case_event_batch_yields_for_operator_input()
    await case_route_is_move_only_and_not_lost()
    await case_operator_priority_and_fifo()
    await case_batch_command_defers_when_operator_pending()
    await case_seat_rescan_aborts()
    case_send_message_defers()
    case_room_write_defers_without_losing_draft()
    await case_stop_still_immediate_and_precedes_yield()

    passed = sum(1 for status, _, _ in RESULTS if status == "PASS")
    repro = sum(1 for status, _, _ in RESULTS if status == "REPRO")
    failed = sum(1 for status, _, _ in RESULTS if status == "FAIL")
    skipped = sum(1 for status, _, _ in RESULTS if status == "SKIP")
    print(
        f"SUMMARY|total={len(RESULTS)}|passed={passed}|repro={repro}|failed={failed}|skipped={skipped}",
        flush=True,
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
