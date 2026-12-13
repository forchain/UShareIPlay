"""#582: 控制台命令必须能在下一个安全边界入队并优先执行。

根因有两层：事件批次串行处理期间不检查待处理控制台输入（层 A），以及
命令队列严格 FIFO 使长命令堵住控制台命令（层 B）。这里分别固定两条修复。
"""

import logging
import queue
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.runtime_services import (
    RuntimeInputPipeline,
    RuntimeQueueDrainer,
)
from ushareiplay.adapters.inbound.ui_events.event_manager import EventManager
from ushareiplay.core.runtime_context import EventRuntimeContext
from ushareiplay.core.ui_session_lease import UISessionLease


def _make_event_manager(input_queue, executed):
    pipeline = RuntimeInputPipeline(
        input_queue=input_queue,
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=lambda message: None,
    )
    runtime_ctx = EventRuntimeContext(
        lease=UISessionLease(),
        has_pending_input=pipeline.has_pending_input,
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
    executed = []
    em = _make_event_manager(input_queue, executed)

    triggered = await em._process_events_once(
        "<root><chat_messages/><party_setting_button/></root>"
    )

    assert executed == ["chat_messages"]
    assert triggered == 1


@pytest.mark.asyncio
async def test_event_manager_still_processes_one_event_before_yielding_pending_input():
    input_queue = queue.Queue()
    input_queue.put({"content": "/skip", "source": "console"})
    executed = []
    em = _make_event_manager(input_queue, executed)

    triggered = await em._process_events_once(
        "<root><chat_messages/><party_setting_button/></root>"
    )

    # 批次开始时输入已在排队：先完成第一个事件再让出，避免 0 事件被
    # react_to_page 误判为未知页面并按 back。
    assert executed == ["chat_messages"]
    assert triggered == 1


def test_runtime_input_pipeline_has_pending_input():
    pipeline = RuntimeInputPipeline(
        input_queue=queue.Queue(),
        room_owner_provider=lambda: "Owner",
        logger=MagicMock(),
        send_screen_message=lambda message: None,
    )

    assert pipeline.has_pending_input() is False

    pipeline.input_queue.put({"content": "/skip", "source": "console"})
    assert pipeline.has_pending_input() is True


class _RecordingCommandManager:
    def __init__(self):
        self.received = []

    async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
        for message in messages:
            self.received.append(message.content)
        return len(messages)


async def _drain(contents):
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.modules.shared.message_info import MessageInfo

    message_queue = MessageQueue()
    for content in contents:
        await message_queue.put_message(
            MessageInfo(content=content[0], nickname="Owner", source=content[1])
        )

    command_manager = _RecordingCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=SimpleNamespace(
            key_actions=SimpleNamespace(switch_to_app=lambda: True)
        ),
        command_manager=command_manager,
        send_screen_message=lambda message: None,
        message_queue=message_queue,
        logger=logging.getLogger("test_console_command_priority"),
    )
    drained, command_count = await drainer.drain()
    return command_manager.received, drained, command_count


@pytest.mark.asyncio
async def test_runtime_queue_drainer_operator_commands_first():
    received, drained, command_count = await _drain(
        [
            (":timer batch", "timer"),
            (":screen reply", "screen"),
            ("/skip", "console"),
            ("/info", "agent_spool"),
        ]
    )

    assert received == ["/skip", "/info", ":timer batch", ":screen reply"]
    assert (drained, command_count) == (4, 4)


@pytest.mark.asyncio
async def test_runtime_queue_drainer_keeps_fifo_within_same_source():
    received, _drained, _command_count = await _drain(
        [
            ("/skip-one", "console"),
            (":timer batch", "timer"),
            ("/skip-two", "console"),
        ]
    )

    assert received == ["/skip-one", "/skip-two", ":timer batch"]
