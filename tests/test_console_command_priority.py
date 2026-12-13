"""#582: 控制台命令必须能在下一个安全边界入队并优先执行。

根因有三层：事件批次串行处理期间不检查待处理输入（层 A）、命令队列严格
FIFO 让长命令堵住控制台命令（层 B）、普通命令缺少步骤级检查点（层 C）。
本文件固定 A/B 两层与输入检查点；座位与房间字段的步骤级让出在各自的
测试文件里固定。
"""

import logging
import queue
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.adapters.inbound.runtime.runtime_services import (
    RuntimeInputPipeline,
    RuntimeQueueDrainer,
)
from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.core.runtime_context import EventRuntimeContext
from ushareiplay.core.ui_session_lease import UISessionLease
from ushareiplay.modules.shared.message_info import MessageInfo


def _make_pipeline(input_queue, message_queue):
    return RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=lambda message: None,
        message_queue=message_queue,
    )


def _make_event_manager(input_queue, executed, message_queue):
    pipeline = _make_pipeline(input_queue, message_queue)
    runtime_ctx = EventRuntimeContext(
        lease=UISessionLease(),
        has_pending_input=pipeline.has_pending_input,
        route_pending_input=pipeline.route_pending_input,
    )

    class _Module1:
        class event:
            @staticmethod
            async def handle(key, wrapper):
                executed.append(key)
                input_queue.put({"content": "/skip", "source": "console"})
                return None

    class _Module2:
        class event:
            @staticmethod
            async def handle(key, wrapper):
                executed.append(key)
                return None

    handler = MagicMock()
    handler.logger = MagicMock()

    em = EventManager(handler)
    em._initialized = True
    em.configure_runtime(runtime_ctx)
    em.element_to_event = {
        "chat_messages": "mod_1",
        "party_setting_button": "mod_2",
    }
    em.event_modules = {"mod_1": _Module1(), "mod_2": _Module2()}
    em._find_element_in_page_source = lambda root, key, mod: MagicMock()
    return em


@pytest.mark.asyncio
async def test_event_manager_yields_batch_when_console_input_pending():
    input_queue = queue.Queue()
    message_queue = MessageQueue()
    executed = []
    em = _make_event_manager(input_queue, executed, message_queue)

    triggered = await em._process_events_once(
        "<root><chat_messages/><party_setting_button/></root>"
    )

    assert executed == ["chat_messages"]
    assert triggered == 1
    queued = await message_queue.get_all_messages()
    assert [m.content for m in queued.values()] == ["/skip"]


@pytest.mark.asyncio
async def test_event_manager_yields_before_first_event_when_input_already_pending():
    input_queue = queue.Queue()
    input_queue.put({"content": "/skip", "source": "console"})
    message_queue = MessageQueue()
    executed = []
    em = _make_event_manager(input_queue, executed, message_queue)

    triggered = await em._process_events_once(
        "<root><chat_messages/><party_setting_button/></root>"
    )

    assert executed == []
    assert triggered == 0
    assert em._operator_input_yielded is True
    queued = await message_queue.get_all_messages()
    assert [m.content for m in queued.values()] == ["/skip"]


@pytest.mark.asyncio
async def test_react_to_page_does_not_press_back_when_yielding_for_operator_input():
    input_queue = queue.Queue()
    input_queue.put({"content": "/skip", "source": "console"})
    em = _make_event_manager(input_queue, [], MessageQueue())
    em._is_soul_foreground = lambda source: True
    em.handler.key_actions = MagicMock()

    result = await em.react_to_page(
        "<root><chat_messages/><party_setting_button/></root>"
    )

    assert result["triggered_count"] == 0
    assert result["recovery"]["suppressed"] == "operator_input_pending"
    em.handler.key_actions.press_back.assert_not_called()


def test_runtime_input_pipeline_has_pending_input():
    pipeline = _make_pipeline(queue.Queue(), None)

    assert pipeline.has_pending_input() is False

    pipeline.input_queue.put({"content": "/skip", "source": "console"})
    assert pipeline.has_pending_input() is True


@pytest.mark.asyncio
async def test_route_pending_input_moves_without_dropping():
    input_queue = queue.Queue()
    message_queue = MessageQueue()
    pipeline = _make_pipeline(input_queue, message_queue)
    input_queue.put({"content": "/skip", "source": "console"})
    input_queue.put({"content": "hello", "source": "console"})

    routed = await pipeline.route_pending_input()

    assert routed == 1
    assert pipeline.has_pending_input() is False
    queued = await message_queue.get_all_messages()
    assert [m.content for m in queued.values()] == ["/skip"]
    # 命令不丢、不重复：再路由一次不会再搬出任何东西。
    assert await pipeline.route_pending_input() == 0


class _RecordingCommandManager:
    def __init__(self):
        self.received = []

    async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
        for message in messages:
            self.received.append(message.content)
        return len(messages)


class _PendingInput:
    def __init__(self, pending):
        self.pending = pending
        self.paused = False

    def has_pending_input(self):
        return self.pending


def _make_drainer(message_queue, command_manager, runtime_input=None):
    return RuntimeQueueDrainer(
        handler=SimpleNamespace(
            key_actions=SimpleNamespace(switch_to_app=lambda: True)
        ),
        command_manager=command_manager,
        send_screen_message=lambda message: None,
        message_queue=message_queue,
        logger=logging.getLogger("test_console_command_priority"),
        runtime_input=runtime_input,
    )


async def _fill(message_queue, contents):
    for content, source in contents:
        await message_queue.put_message(
            MessageInfo(content=content, nickname="Owner", source=source)
        )


@pytest.mark.asyncio
async def test_runtime_queue_drainer_operator_commands_first():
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

    drained, command_count = await _make_drainer(message_queue, command_manager).drain()

    assert command_manager.received == ["/skip", "/info", ":timer batch", ":screen reply"]
    assert (drained, command_count) == (4, 4)


@pytest.mark.asyncio
async def test_runtime_queue_drainer_keeps_fifo_within_same_source():
    message_queue = MessageQueue()
    await _fill(
        message_queue,
        [
            ("/skip-one", "console"),
            (":timer batch", "timer"),
            ("/skip-two", "console"),
        ],
    )
    command_manager = _RecordingCommandManager()

    await _make_drainer(message_queue, command_manager).drain()

    assert command_manager.received == ["/skip-one", "/skip-two", ":timer batch"]


@pytest.mark.asyncio
async def test_runtime_queue_drainer_defers_batch_command_when_input_pending():
    message_queue = MessageQueue()
    await _fill(message_queue, [(":timer batch", "timer")])
    command_manager = _RecordingCommandManager()
    runtime_input = _PendingInput(pending=True)

    drained, command_count = await _make_drainer(
        message_queue, command_manager, runtime_input
    ).drain()

    assert (drained, command_count) == (0, 0)
    assert command_manager.received == []
    # 命令不丢：放回队列，下一轮 pending 清除后只执行一次。
    assert message_queue.get_queue_size() == 1

    runtime_input.pending = False
    assert await _make_drainer(message_queue, command_manager, runtime_input).drain() == (1, 1)
    assert command_manager.received == [":timer batch"]
    assert message_queue.get_queue_size() == 0
