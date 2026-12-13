import asyncio
import logging
from collections import deque
from types import SimpleNamespace

import pytest


def _run(coro):
    return asyncio.run(coro)


def _with_ui_components(handler):
    handler.key_actions = handler
    handler.gesture_handler = handler
    handler.element_finder = handler
    return handler


class _FakeObs:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


class _FakeHandler:
    def __init__(self):
        self.sent = []
        self.logger = logging.getLogger("test_runtime_queue")
        self.config = {"logging": {"directory": "logs"}}
        self.controller = None
        self.key_actions = SimpleNamespace(switch_to_app=lambda: True)

    def send_message(self, message):
        self.sent.append(message)


class _FakeCommandManager:
    def __init__(self):
        self.received = []

    async def execute_command_messages(self, messages):
        self.received.extend(messages)
        return len(messages)

    async def execute_runtime_queue_messages(self, queue_messages, send_screen_message=None):
        from ushareiplay.adapters.inbound.runtime.command_manager import CommandManager

        manager = CommandManager.__new__(CommandManager)
        manager.__init__()
        manager._logger = logging.getLogger("test_runtime_queue_fake_command_manager")
        manager.execute_command_messages = self.execute_command_messages
        return await manager.execute_runtime_queue_messages(
            queue_messages,
            send_screen_message=send_screen_message,
        )


class _FakeWrapper:
    def __init__(self, content):
        self.content = content


def test_runtime_queue_drainer_routes_commands_and_plain_messages():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(queue.put_message(MessageInfo(content="hello {user_name};:timer list", nickname="Alice")))

    obs = _FakeObs()
    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        obs=obs,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert handler.sent == ["hello Alice"]
    assert [m.content for m in command_manager.received] == [":timer list"]
    assert [m.nickname for m in command_manager.received] == ["Alice"]
    assert [e[0] for e in obs.events] == ["queue.drain.start", "queue.drain.end"]


def test_runtime_queue_drainer_propagates_silent_commands_and_suppresses_plain_messages():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(
        queue.put_message(
            MessageInfo(content="hello {user_name};:timer list", nickname="Alice", silent=True)
        )
    )

    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert handler.sent == []
    assert [m.content for m in command_manager.received] == [":timer list"]
    assert [m.silent for m in command_manager.received] == [True]


def test_runtime_queue_drainer_propagates_sleep_exempt_to_split_commands():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(
        queue.put_message(
            MessageInfo(
                content=":mode random;:playlist Sugar",
                nickname="Alice",
                sleep_exempt=True,
            )
        )
    )

    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 2
    assert [m.content for m in command_manager.received] == [":mode random", ":playlist Sugar"]
    assert [m.sleep_exempt for m in command_manager.received] == [True, True]


def test_runtime_queue_drainer_treats_slash_parts_as_silent_commands():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(queue.put_message(MessageInfo(content="hello;/timer list", nickname="Alice")))

    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert handler.sent == ["hello"]
    assert [m.content for m in command_manager.received] == ["/timer list"]
    assert [m.silent for m in command_manager.received] == [True]


def test_runtime_queue_drainer_routes_dollar_parts_as_private_commands():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(queue.put_message(MessageInfo(content="hello;$info", nickname="Alice")))

    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert handler.sent == ["hello"]
    assert [m.content for m in command_manager.received] == ["$info"]
    assert [m.nickname for m in command_manager.received] == ["Alice"]


def test_runtime_queue_drainer_routes_fullwidth_dollar_parts_as_private_commands():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    queue = MessageQueue()
    _run(queue.put_message(MessageInfo(content="＄info", nickname="Alice")))

    handler = _FakeHandler()
    command_manager = _FakeCommandManager()
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=handler.send_message,
        message_queue=queue,
        logger=handler.logger,
    )

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert handler.sent == []
    assert [m.content for m in command_manager.received] == ["＄info"]


def _queue_after_scan(*lines):
    """Run lines through the real scan site and return what it queued."""
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    class _FakeSoulHandler:
        def __init__(self):
            self.logger = logging.getLogger("test_message_manager_new")
            self.config = {"logging": {"directory": "logs"}}

        def switch_to_app(self):
            return True

    queue = MessageQueue()
    manager = MessageManager(
        handler=_with_ui_components(_FakeSoulHandler()),
        message_queue=queue,
    )
    manager._chat_logger = logging.getLogger("test_chat_logger_new")

    _run(manager.dispatch_intake(list(lines), room_owner="群主"))
    return list(_run(queue.get_all_messages()).values())


def test_screen_scan_queues_dollar_prefix_and_keeps_content():
    queued = _queue_after_scan("souler[Alice]说：$play 123")

    assert [m.content for m in queued] == ["$play 123"]
    assert [m.nickname for m in queued] == ["Alice"]


def test_screen_scan_queues_fullwidth_dollar_prefix_and_keeps_content():
    queued = _queue_after_scan("souler[Alice]说：＄info")

    assert [m.content for m in queued] == ["＄info"]
    assert [m.nickname for m in queued] == ["Alice"]


def test_screen_scan_skips_non_command_and_queues_following_dollar_command():
    # 两句都是"新"的：第一句是普通发言，第二句是命令
    queued = _queue_after_scan(
        "souler[Alice]说：hello", "souler[Alice]说：$play 123"
    )

    assert [m.content for m in queued] == ["$play 123"]


def test_screen_scan_queues_ascii_colon_in_chat_prefix():
    queued = _queue_after_scan("souler[Alice]说:$info")

    assert [m.content for m in queued] == ["$info"]


def test_focus_app_for_queued_commands_switches_to_app_without_executing_commands():
    """The scan still brings Soul forward; execution belongs to the drainer (#398)."""
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    switches = []

    class _FakeSoulHandler:
        def __init__(self):
            self.logger = logging.getLogger("test_message_manager_switch")
            self.config = {"logging": {"directory": "logs"}}

        def switch_to_app(self):
            switches.append(True)
            return True

    queue = MessageQueue()
    # A bare object: the focus step has no execution entry point to
    # call any more (#399), so touching one would raise rather than pass quietly.
    manager = MessageManager(
        handler=_with_ui_components(_FakeSoulHandler()),
        message_queue=queue,
        command_manager=object(),
    )
    manager._chat_logger = logging.getLogger("test_chat_logger_switch")
    manager.observe(["souler[Alice]说：$play 123"])

    assert _run(manager.focus_app_for_queued_commands()) is True

    assert switches == [True]  # D10: the UI switch stays at scan time
    assert queue.get_queue_size() == 0  # enqueueing belongs to dispatch_intake


def test_queued_screen_command_inherits_ambient_command_silence(chat_window, monkeypatch):
    """D9: routing screen commands through `MessageQueue` makes them obey
    `is_command_silent()`.

    `MessageQueue.put_message` force-silences anything enqueued while a command is
    executing (`message_queue.py`). The real-time path never called it before
    #398, so a screen command typed during another command's execution would still
    answer publicly. Unifying the two sources is exactly this behaviour change, so
    it is pinned here deliberately rather than left to be discovered in a live room.
    """
    from ushareiplay.core.command_silence import command_silence

    event, _command_manager, _drainer = _screen_chat_window(chat_window, monkeypatch)
    queue = chat_window.message_queue

    _scan(event, "souler[Alice]说：$info")
    assert [m.silent for m in _run(queue.get_all_messages()).values()] == [False]

    _run(queue.clear_queue())
    with command_silence(True):
        _scan(event, "souler[Bob]说：$info")

    assert [m.silent for m in _run(queue.get_all_messages()).values()] == [True]


def test_monitoring_loop_executes_a_screen_command_on_the_tick_after_it_is_scanned(
    monkeypatch,
):
    """D8: the loop drains before it scans, so a queued screen command waits one tick.

    This is the accepted cost of routing real-time commands through the runtime
    queue. Because `start_monitoring` drains *before* it scans and then sleeps a
    second, a command seen on screen during scan N is not executed until the drain
    of tick N+1 — one full `asyncio.sleep(1)` of added feedback latency in a live
    room. The test counts the sleeps that elapse between the scan which queued the
    command and the drain which executed it, so reordering the loop (which would
    drop the latency to zero) cannot happen unnoticed.
    """
    import asyncio
    from types import SimpleNamespace

    from ushareiplay.bootstrap.runtime_loop import RuntimeLoop
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo
    from tests.test_app_controller_driver_subscribers import (
        FakeLogger,
        controller_without_init,
    )

    controller = controller_without_init()
    controller.config = {"commands": []}
    controller.soul_handler = SimpleNamespace(
        error_count=0,
        log_error=lambda *_args, **_kwargs: None,
        logger=SimpleNamespace(critical=lambda *_args, **_kwargs: None),
    )
    controller.logger = FakeLogger()

    queue = MessageQueue()
    executed = []
    sleeps = {"count": 0}
    sleeps_before_execution = []
    scans = {"count": 0}

    async def execute_runtime_queue_messages(messages, send_screen_message=None):
        messages = list(messages)
        executed.extend(m.content for m in messages)
        return len(messages)

    drainer = RuntimeQueueDrainer(
        handler=controller.soul_handler,
        command_manager=SimpleNamespace(
            execute_runtime_queue_messages=execute_runtime_queue_messages
        ),
        send_screen_message=lambda *_args, **_kwargs: None,
        message_queue=queue,
    )

    async def drain():
        drained, command_count = await drainer.drain()
        if command_count:
            sleeps_before_execution.append(sleeps["count"])
        return drained, command_count

    async def process_current_screen():
        scans["count"] += 1
        if scans["count"] == 1:
            # The scan sees the command and `dispatch_intake` queues it.
            await queue.put_message(
                MessageInfo(content="$info", nickname="Alice")
            )
        elif scans["count"] >= 3:
            loop.is_running = False
        return {"page_source": "", "screen": {}, "triggered_count": 0}

    loop = RuntimeLoop(
        config=controller.config,
        obs=controller.obs,
        lease=controller.ui_session_lease,
        room_owner_provider=lambda: "群主",
    )
    loop.logger = controller.logger
    loop.soul_handler = controller.soul_handler
    loop.command_manager = SimpleNamespace(load_all_commands=lambda: None)
    loop.keyword_use_cases = SimpleNamespace(load_keywords_from_config=_noop)
    loop.timer_manager = SimpleNamespace(is_running=lambda: True, start=_noop)
    loop.event_manager = SimpleNamespace(process_current_screen=process_current_screen)
    loop.message_queue = queue
    loop.runtime_input = SimpleNamespace(drain=_noop, paused=False)
    loop.runtime_queue_drainer = SimpleNamespace(drain=drain)
    loop._drain_agent_command_spool = lambda: None
    loop._update_status_from_screen = _noop

    async def noop_sleep(*_args, **_kwargs):
        sleeps["count"] += 1
        return None

    monkeypatch.setattr("ushareiplay.bootstrap.runtime_loop.asyncio.sleep", noop_sleep)
    monkeypatch.setattr(loop, "init_runtime_queue", lambda: None)

    asyncio.run(loop.start_monitoring())

    assert executed == ["$info"]
    # A whole loop tick (and its sleep) separates the scan from the execution.
    assert sleeps_before_execution == [1]
    assert scans["count"] == 3


def test_queued_screen_command_traverses_the_same_guard_bearing_path_as_a_backfilled_one(
    chat_window, monkeypatch
):
    """Both sources reach `process_command`.

    Role checks, permission level, the sleep guard and the guest-room guard all
    live in `process_command` (`command_manager.py`). Before #398 both sources
    already converged there, but real-time commands reached it inline and
    unsynchronised; this pins that a queued screen command is guarded exactly
    like a backfilled one. Playback muting no longer wraps this path (#535).
    """
    from ushareiplay.adapters.inbound.runtime.command_manager import CommandManager

    entered = []

    async def _inert_noop(*_a, **_k):
        return None

    def _inert_dispatch():
        dispatch = SimpleNamespace(
            send_screen_message=lambda *_a, **_k: None,
            send_for_message_info=_inert_noop,
        )
        dispatch.bind_handler = lambda _handler: dispatch
        return dispatch

    real_manager = CommandManager(message_dispatch=_inert_dispatch())
    real_manager._logger = logging.getLogger("test_screen_guards")
    real_manager._handler = SimpleNamespace(config={"system_users": ["Console"]})
    real_manager.initialize_parser(
        [{"prefix": "play", "level": 1, "response_template": "{song}", "error_template": "{error}"}]
    )
    monkeypatch.setattr(real_manager, "get_command", lambda _cmd: SimpleNamespace())

    async def _process_command(_command, message_info, _command_info):
        entered.append(message_info.content)
        return None

    monkeypatch.setattr(real_manager, "process_command", _process_command)

    event, _fake, drainer = _screen_chat_window(chat_window, monkeypatch)
    drainer.command_manager = real_manager

    _scan(event, "souler[Alice]说：$play 1")
    _run(chat_window.manager.dispatch_intake(["souler[Bob]说：$play 2"], room_owner="群主", from_backfill=True))

    _run(drainer.drain())

    # Both commands executed, in order.
    assert entered == ["$play 1", "$play 2"]


async def _noop(*_args, **_kwargs):
    return None


def test_process_missed_messages_accepts_dollar_prefix_and_queues_command():
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    class _FakeSoulHandler:
        def __init__(self):
            self.logger = logging.getLogger("test_message_manager_missed")
            self.config = {"logging": {"directory": "logs"}}

        def switch_to_app(self):
            return True

        def scroll_container_until_element(self, *_args, **_kwargs):
            return (
                "message_content",
                object(),
                ["souler[Bob]说：$play later", "souler[Bob]说：:timer list"],
            )

        def send_message(self, _message):
            return None

    queue = MessageQueue()
    manager = MessageManager(
        handler=_with_ui_components(_FakeSoulHandler()),
        message_queue=queue,
    )
    manager._chat_logger = logging.getLogger("test_chat_logger_missed")
    manager._recovery_manager = None
    manager.observe(["souler[Anchor]说：:noop"])

    command_set = _run(manager.process_missed_messages())

    queued_messages = list(_run(queue.get_all_messages()).values())

    assert command_set is not None
    assert "$play later" in command_set
    assert any(m.content == "$play later" and m.nickname == "Bob" for m in queued_messages)


def test_process_missed_messages_sends_empty_message_after_finding_anchor():
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    scroll_calls = []

    class _FakeSoulHandler:
        def __init__(self):
            self.logger = logging.getLogger("test_message_manager_missed_anchor")
            self.sent_messages = []

        def switch_to_app(self):
            return True

        def scroll_container_until_element(self, *args, **kwargs):
            scroll_calls.append((args, kwargs))
            return "message_content", object(), ["兴趣主题已更换为「Turn Around」"]

        def send_message(self, message):
            self.sent_messages.append(message)

    handler = _with_ui_components(_FakeSoulHandler())
    manager = MessageManager(handler=handler)
    manager._chat_logger = logging.getLogger("test_chat_logger_missed_anchor")
    manager._recovery_manager = None
    manager.observe(["兴趣主题已更换为「Turn Around」"])

    assert _run(manager.process_missed_messages()) == set()
    # send_message("") should be called to scroll back to bottom
    assert handler.sent_messages == [""]
    # bidirectional=False should be passed to return to latest messages quickly
    assert scroll_calls[0][1].get("bidirectional") is False


def test_missed_detection_fallback_prevents_false_missed():
    """屏幕上的行比窗口宽时，前向对齐会整体失配 —— 但锚点还在屏幕上，不算漏。

    这条用例原先把生产算法抄了一份来验证；现在走 observe() 的接口。
    """
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    manager = MessageManager()
    # 窗口只保留 3 行，屏幕上有 5 行
    manager.observe(["msg_C", "msg_D", "msg_E"])

    delta = manager.observe(["msg_A", "msg_B", "msg_C", "msg_D", "msg_E"])

    assert delta.anchor == "msg_E"
    assert delta.missed is False
    # 锚点之后没有新行
    assert delta.new_lines == ()


def test_observe_reports_missed_when_the_anchor_scrolled_away():
    """锚点确实不在屏幕上时才是真的漏了。"""
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    manager = MessageManager()
    manager.observe(["msg_A", "msg_B", "msg_C"])

    delta = manager.observe(["msg_X", "msg_Y", "msg_Z"])

    assert delta.missed is True
    assert delta.new_lines == ("msg_X", "msg_Y", "msg_Z")


def test_observe_returns_only_the_lines_after_the_anchor():
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    manager = MessageManager()
    manager.observe(["msg_A", "msg_B", "msg_C"])

    delta = manager.observe(["msg_A", "msg_B", "msg_C", "msg_D"])

    assert delta.missed is False
    assert delta.new_lines == ("msg_D",)


def test_a_static_screen_is_never_reported_as_new_again():
    """同屏反复观察都不得再报新行。

    窗口提交的是增量而不是整屏：静屏（增量空）时窗口若被增量覆盖就等于被清空，
    下一次观察看不到锚点，整屏会被当成新增重新派发 —— 礼物重复道谢、热力值
    重复写库、命令重复执行。旧的 diff 算法 append 的是整屏，窗口跨静屏保留。
    """
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    manager = MessageManager()
    screen = ["souler[A]说: 你好", "souler[A]送给Joyer", "souler[B]说: :play 稻香"]

    assert manager.observe(screen).new_lines == tuple(screen)
    for _ in range(3):
        delta = manager.observe(list(screen))
        assert delta.new_lines == ()
        assert delta.missed is False


def test_an_unreadable_screen_does_not_forget_the_window():
    """屏幕上什么都读不到（元素缺失/界面切换）时，窗口不能被清空。"""
    from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager

    manager = MessageManager()
    manager.observe(["msg_A", "msg_B", "msg_C"])
    manager.observe([])

    # 只是多了一行，不该把整屏当成新增
    assert manager.observe(["msg_A", "msg_B", "msg_C", "msg_D"]).new_lines == ("msg_D",)


def _screen_chat_window(chat_window, monkeypatch):
    """A chat window whose event path feeds a recording command manager.

    Reuses the `chat_window` test bench (real `MessageManager`, fake handler and
    chat logger) and points the event at a `_FakeCommandManager` recording what
    execution actually received. Returns `(event, command_manager, drainer)`.
    """
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeQueueDrainer
    from ushareiplay.adapters.inbound.ui_events.message_content import MessageContentEvent

    handler = chat_window.handler
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)

    command_manager = _FakeCommandManager()
    chat_window.controller.command_manager = command_manager
    chat_window.manager.configure_command_manager(command_manager)

    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=command_manager,
        send_screen_message=lambda *_args, **_kwargs: None,
        message_queue=chat_window.message_queue,
        logger=handler.logger,
    )

    _run(chat_window.message_queue.clear_queue())
    return MessageContentEvent(handler), command_manager, drainer


def _scan(event, *rows):
    """Run the real screen-scan event over `rows`, as the monitoring loop does."""
    return _run(event.handle("message_content", [_FakeWrapper(row) for row in rows]))


def test_screen_chat_command_is_queued_and_not_executed_inline(chat_window, monkeypatch):
    """A real-time screen command joins the runtime queue instead of running there.

    Before #398 the scan called `execute_chat_scan` and executed immediately, so
    screen commands never crossed `MessageQueue` at all.
    """
    event, command_manager, _drainer = _screen_chat_window(chat_window, monkeypatch)

    _scan(event, "souler[Outlier]说：$info")

    queued = list(_run(chat_window.message_queue.get_all_messages()).values())
    assert [m.content for m in queued] == ["$info"]
    assert [m.nickname for m in queued] == ["Outlier"]
    assert command_manager.received == []


def test_queued_screen_chat_command_is_executed_by_the_single_runtime_drainer(
    chat_window, monkeypatch
):
    """The same command is drained and executed by `RuntimeQueueDrainer`."""
    event, command_manager, drainer = _screen_chat_window(chat_window, monkeypatch)

    _scan(event, "souler[Outlier]说：$info")

    drained, command_count = _run(drainer.drain())

    assert drained == 1
    assert command_count == 1
    assert [m.content for m in command_manager.received] == ["$info"]
    assert [m.nickname for m in command_manager.received] == ["Outlier"]


def test_screen_and_backfilled_commands_share_one_draining_pipeline(chat_window, monkeypatch):
    """Both sources travel the same queue and drain in a single pass, with no drops.

    `from_backfill=True` is the historical path #396 already routed through the
    queue; the real-time scan now joins it instead of executing inline.
    """
    event, command_manager, drainer = _screen_chat_window(chat_window, monkeypatch)

    _scan(event, "souler[Alice]说：/play 1")
    _run(
        chat_window.manager.dispatch_intake(
            ["souler[Bob]说：/play 2"], room_owner="群主", from_backfill=True
        )
    )

    assert command_manager.received == []  # neither source executed on the way in

    drained, command_count = _run(drainer.drain())

    assert (drained, command_count) == (2, 2)
    assert [m.content for m in command_manager.received] == ["/play 1", "/play 2"]
    assert [m.nickname for m in command_manager.received] == ["Alice", "Bob"]

    # The queue is empty afterwards: nothing was left behind.
    assert _run(drainer.drain()) == (0, 0)


def test_message_content_event_feeds_the_runtime_queue_and_leaves_execution_to_the_drainer(
    chat_window, monkeypatch
):
    """The event's job is to feed the queue; the drainer's job is to execute.

    #398 inverted this test's original premise. The event used to execute screen
    commands itself and never touched `MessageQueue`; now it appends to the queue
    and leaves execution to `RuntimeQueueDrainer`. Work already in the queue when
    the screen is scanned is still carried over untouched, not consumed here.
    """
    from ushareiplay.modules.shared.message_info import MessageInfo

    event, command_manager, drainer = _screen_chat_window(chat_window, monkeypatch)
    queue = chat_window.message_queue
    _run(queue.put_message(MessageInfo(content=":timer list", nickname="Timer")))

    _scan(event, "souler[Outlier]说：$info")

    # Fed, not consumed: the event neither drained nor executed anything.
    assert queue.get_queue_size() == 2
    assert command_manager.received == []

    drained, command_count = _run(drainer.drain())

    assert (drained, command_count) == (2, 2)
    assert [m.content for m in command_manager.received] == [":timer list", "$info"]


def test_message_content_event_queues_dollar_command_for_the_runtime_queue(chat_window, monkeypatch):
    """The event hands the command to the runtime queue instead of executing it (#398)."""
    from ushareiplay.adapters.inbound.ui_events.message_content import MessageContentEvent

    fake_command_manager = _FakeCommandManager()
    chat_window.controller.command_manager = fake_command_manager
    chat_window.manager.configure_command_manager(fake_command_manager)
    chat_window.handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    queue = chat_window.message_queue
    _run(queue.clear_queue())

    event = MessageContentEvent(chat_window.handler)
    _run(event.handle("message_content", [_FakeWrapper("souler[Outlier]说：$info")]))

    assert fake_command_manager.received == []
    assert [m.content for m in _run(queue.get_all_messages()).values()] == ["$info"]


# --------------------------------------------------------------------------
# Issue #498: !stop 即时响应与硬中断测试
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_instant_stop_hard_interrupts_active_command_and_preserves_queue():
    import queue
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline, RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    msg_queue = MessageQueue()

    await msg_queue.put_message(MessageInfo(content=":slow_search", nickname="Alice"))
    await msg_queue.put_message(MessageInfo(content=":quick_skip", nickname="Bob"))

    slow_started = asyncio.Event()
    slow_completed = False
    executed_commands = []

    class MockCommandManager:
        async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
            nonlocal slow_completed
            for msg in messages:
                executed_commands.append(msg.content)
                if msg.content == ":slow_search":
                    slow_started.set()
                    await asyncio.sleep(2.0)
                    slow_completed = True
            return len(messages)

    input_q = queue.Queue()
    logger = _FakeHandler().logger
    pipeline = RuntimeInputPipeline(
        input_queue=input_q,
        room_owner_provider=lambda: "Owner",
        logger=logger,
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
    )

    drainer = RuntimeQueueDrainer(
        handler=_FakeHandler(),
        command_manager=MockCommandManager(),
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
        logger=logger,
        runtime_input=pipeline,
    )

    # 1. 后台启动 drainer 任务
    drain_task = asyncio.create_task(drainer.drain())

    # 等待慢命令开始执行
    await slow_started.wait()

    # 2. 并发向输入队列注入 !stop
    input_q.put({"content": "!stop", "source": "console"})

    # 等待 drain_task 结束（被即时中断）
    await drain_task

    # 3. 验证执行中任务被硬中断，未执行完成
    assert slow_completed is False
    assert pipeline.paused is True

    # 4. 验证后续未执行消息安全留在 MessageQueue 中
    assert msg_queue.get_queue_size() == 1

    # 暂停期间不会 drain 队列中的剩余项
    drained_paused, count_paused = await drainer.drain()
    assert (drained_paused, count_paused) == (0, 0)
    assert msg_queue.get_queue_size() == 1

    # 5. 验证再次输入 !stop 切换为解除暂停 (toggle)，并允许后续剩余消息执行完毕
    input_q.put({"content": "!stop", "source": "console"})
    await pipeline.drain()
    assert pipeline.paused is False

    drained_resumed, count_resumed = await drainer.drain()
    assert (drained_resumed, count_resumed) == (1, 1)
    assert msg_queue.get_queue_size() == 0
    assert ":quick_skip" in executed_commands


@pytest.mark.asyncio
async def test_cancellation_releases_ui_lock_and_restores_mic_and_foreground():
    import queue
    from ushareiplay.bootstrap.container import AppContainer
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline, RuntimeQueueDrainer
    from ushareiplay.modules.playback.use_cases import PlaybackMuting
    from ushareiplay.modules.shared.message_info import MessageInfo

    msg_queue = MessageQueue()
    await msg_queue.put_message(MessageInfo(content=":play_song", nickname="Alice"))

    class FakeMicManager:
        def __init__(self):
            self.active = True

        def state(self):
            return self.active

        def set_active(self, active):
            self.active = active
            return {}

        def ensure_active(self):
            self.active = True
            return {}

    class FakeMusicManager:
        def wait_for_playback_ready(self, **_kwargs):
            return True

    switched_to_app = [False]

    class FakeKeyActions:
        def switch_to_app(self):
            switched_to_app[0] = True
            return True

    class FakeHandler:
        def __init__(self):
            self.key_actions = FakeKeyActions()
            self.logger = logging.getLogger("test_safety")

    handler = FakeHandler()
    mic = FakeMicManager()
    # 用真实的 PlaybackMuting.guard：取消时靠它的 except BaseException 恢复开麦。
    muting = PlaybackMuting(
        mic=mic, media_session=FakeMusicManager(), logger=handler.logger
    )

    # 真实 AppContainer.ui_session：取消时由它的 finally 释放锁。
    controller = AppContainer.__new__(AppContainer)
    controller._ui_session_lease = None
    controller.logger = handler.logger

    started = asyncio.Event()

    class MockCommandManager:
        async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
            async with controller.ui_session("test"):
                with muting.guard():
                    started.set()
                    await asyncio.sleep(5.0)

    input_q = queue.Queue()
    pipeline = RuntimeInputPipeline(
        input_queue=input_q,
        room_owner_provider=lambda: "Owner",
        logger=handler.logger,
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
    )
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=MockCommandManager(),
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
        logger=handler.logger,
        runtime_input=pipeline,
    )

    drain_task = asyncio.create_task(drainer.drain())
    await started.wait()

    # 执行中状态：锁被持有，麦克风已被闭麦保护
    assert controller.ui_lock.locked() is True
    assert mic.active is False

    # 注入 !stop 中断
    input_q.put({"content": "!stop", "source": "console"})
    await drain_task

    # 中断后状态恢复验证：
    # 1. ui_lock 必须已被自动释放
    assert controller.ui_lock.locked() is False
    # 2. 麦克风状态必须已恢复
    assert mic.active is True
    # 3. 必须调用了切回 Soul 前台操作
    assert switched_to_app[0] is True


@pytest.mark.asyncio
async def test_external_cancellation_propagates_and_cancels_active_command():
    import queue
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline, RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    msg_queue = MessageQueue()
    await msg_queue.put_message(MessageInfo(content=":slow_search", nickname="Alice"))
    await msg_queue.put_message(MessageInfo(content=":quick_skip", nickname="Bob"))

    started = asyncio.Event()
    command_cancelled = []
    switched_to_app = []

    class MockCommandManager:
        async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
            for msg in messages:
                if msg.content == ":slow_search":
                    started.set()
                    try:
                        await asyncio.sleep(5.0)
                    except asyncio.CancelledError:
                        command_cancelled.append(True)
                        raise
            return len(messages)

    handler = _FakeHandler()
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: switched_to_app.append(True))

    pipeline = RuntimeInputPipeline(
        input_queue=queue.Queue(),
        room_owner_provider=lambda: "Owner",
        logger=handler.logger,
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
    )
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=MockCommandManager(),
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
        logger=handler.logger,
        runtime_input=pipeline,
    )

    drain_task = asyncio.create_task(drainer.drain())
    await started.wait()

    # 外部取消（服务停止）不是 !stop：必须原样向上传播。
    drain_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await drain_task

    assert command_cancelled == [True]
    assert switched_to_app == []
    # 未启动的命令仍然保留在队列里。
    assert msg_queue.get_queue_size() == 1


@pytest.mark.asyncio
async def test_watcher_routes_normal_input_and_handles_stop_during_command():
    import queue
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.adapters.inbound.runtime.runtime_services import RuntimeInputPipeline, RuntimeQueueDrainer
    from ushareiplay.modules.shared.message_info import MessageInfo

    msg_queue = MessageQueue()
    await msg_queue.put_message(MessageInfo(content=":slow_search", nickname="Alice"))

    started = asyncio.Event()
    screen = []
    dumps = []

    async def dump_artifacts(*, reason):
        dumps.append(reason)

    class MockCommandManager:
        async def execute_runtime_queue_messages(self, messages, send_screen_message=None):
            started.set()
            await asyncio.sleep(5.0)
            return len(messages)

    handler = _FakeHandler()
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)

    input_q = queue.Queue()
    pipeline = RuntimeInputPipeline(
        input_queue=input_q,
        room_owner_provider=lambda: "Owner",
        logger=handler.logger,
        send_screen_message=screen.append,
        message_queue=msg_queue,
        dump_artifacts=dump_artifacts,
    )
    drainer = RuntimeQueueDrainer(
        handler=handler,
        command_manager=MockCommandManager(),
        send_screen_message=lambda msg: None,
        message_queue=msg_queue,
        logger=handler.logger,
        runtime_input=pipeline,
    )

    drain_task = asyncio.create_task(drainer.drain())
    await started.wait()

    # 命令执行期间注入的普通文本会当场搬进命令队列/公屏（只延迟不丢）；
    # !dump 等 meta 命令仍原样留在队列，不执行。
    input_q.put({"content": "hello", "source": "console"})
    input_q.put({"content": "!dump", "source": "console"})
    await asyncio.sleep(0.1)

    assert screen == ["[人工] hello"]
    assert dumps == []

    input_q.put({"content": "!stop", "source": "console"})
    await drain_task

    assert pipeline.paused is True
    retained = [input_q.get_nowait() for _ in range(input_q.qsize())]
    assert [item["content"] for item in retained] == ["!dump"]
