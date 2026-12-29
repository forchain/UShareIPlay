import asyncio
import time
from datetime import datetime, timedelta

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.in_memory_timer_repository import InMemoryTimerRepository
from tests.fakes.recording_timer_message_sink import RecordingTimerMessageSink
from ushareiplay.adapters.inbound.runtime.timer_message_sink import (
    QueueTimerMessageSink,
)
from ushareiplay.adapters.outbound.system.clock import SystemClock
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.modules.timer.use_cases import TimerUseCases

NOW = datetime(2026, 1, 1, 12, 0, 0)


class _DummyLogger:
    def info(self, *args, **kwargs):
        pass

    def debug(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass

    def error(self, *args, **kwargs):
        pass


class _RecordingLogger:
    def __init__(self):
        self.records: list[tuple[str, str]] = []

    def info(self, message, *args, **kwargs):
        self.records.append(("info", str(message)))

    def debug(self, message, *args, **kwargs):
        self.records.append(("debug", str(message)))

    def warning(self, message, *args, **kwargs):
        self.records.append(("warning", str(message)))

    def error(self, message, *args, **kwargs):
        self.records.append(("error", str(message)))


def _use_cases(clock, repository=None, message_queue=None):
    queue = message_queue or MessageQueue()
    return TimerUseCases(
        repository=repository or InMemoryTimerRepository(),
        clock=clock,
        sink=QueueTimerMessageSink(queue),
        logger=_DummyLogger(),
    )


@pytest.mark.asyncio
async def test_timer_manager_pause_prevents_trigger():
    queue = MessageQueue()
    clock = _YieldingClock(NOW)
    repository = InMemoryTimerRepository()
    use_cases = _use_cases(clock, repository, queue)

    await use_cases.create_timer(
        key="test_pause", message=":play 晴天", target_time="10", repeat=False
    )

    await use_cases.start()
    try:
        # Pause timer manager
        use_cases.pause()
        assert use_cases.is_paused() is True

        # Attempt to trigger directly while paused
        await use_cases.fire_timer("test_pause")

        # MessageQueue must remain empty
        assert await queue.get_all_messages() == {}

        # Resume timer manager
        await use_cases.resume()
        assert use_cases.is_paused() is False

        # Now trigger works
        await use_cases.fire_timer("test_pause")
        messages = await queue.get_all_messages()
        assert len(messages) == 1
        assert next(iter(messages.values())).content == ":play 晴天"
    finally:
        await use_cases.stop()
        await queue.clear_queue()


@pytest.mark.asyncio
async def test_timer_loop_skips_triggering_while_paused():
    queue = MessageQueue()
    repository = InMemoryTimerRepository()
    await repository.create(
        key="loop_test",
        message="/title 晚上好 回家",
        target_time="19:00",
        repeat=False,
        enabled=True,
        next_trigger=datetime.now() - timedelta(seconds=1),
    )
    use_cases = _use_cases(SystemClock(), repository, queue)

    await use_cases.start()
    use_cases.pause()
    await asyncio.sleep(0.05)

    # MessageQueue must NOT contain any messages because loop is paused
    assert await queue.get_all_messages() == {}

    await use_cases.stop()
    await queue.clear_queue()


@pytest.mark.asyncio
async def test_timer_manager_resume_skips_expired_repeat_timers():
    clock = _YieldingClock(NOW)
    repository = InMemoryTimerRepository()
    use_cases = _use_cases(clock, repository)

    await use_cases.create_timer(
        key="theme_home",
        message="/title 晚上好 回家",
        target_time="19:00",
        repeat=True,
    )
    await use_cases.start()
    try:
        use_cases.pause()
        assert use_cases.is_paused() is True
        # 两天后才恢复：暂停期间的重复任务已积压。
        clock.advance(2 * 24 * 3600)

        # Resume should reschedule the repeat timer to the future
        await use_cases.resume()
        assert use_cases.is_paused() is False

        assert use_cases.get_timer("theme_home").next_trigger > clock.now()
        assert (await repository.get_by_key("theme_home")).next_trigger > clock.now()
    finally:
        await use_cases.stop()


class _YieldingClock(FakeClock):
    """让出事件循环但不推进时间的假时钟，避免 _timer_loop 同步自旋。"""

    def __init__(self, current):
        super().__init__(current)
        self.scans = 0

    async def sleep(self, seconds):
        self.scans += 1
        await asyncio.sleep(0)


async def _wait_for_scans(clock: _YieldingClock, count: int) -> None:
    while clock.scans < count:
        await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_timer_manager_resume_after_stop_does_not_claim_resumed():
    """run80-N2: stop() 后调用 resume() 不得自动拉起循环、不得谎报已恢复，须给出 /timer start 指引。"""
    clock = _YieldingClock(NOW)
    repository = InMemoryTimerRepository()
    logger = _RecordingLogger()
    use_cases = TimerUseCases(
        repository=repository,
        clock=clock,
        sink=RecordingTimerMessageSink(),
        logger=logger,
    )

    await use_cases.create_timer(
        key="radio_16",
        message="/radio start",
        target_time="16:00",
        repeat=True,
    )
    await use_cases.start()
    await _wait_for_scans(clock, 1)
    await use_cases.stop()

    clock.advance(6 * 3600)  # 18:00：已跨过 16:00，但定时器处于已停止状态
    logger.records.clear()

    await use_cases.resume()

    assert use_cases.is_running() is False
    assert not any("Timer manager resumed" in msg for _lvl, msg in logger.records)
    assert any(lvl == "warning" and "/timer start" in msg for lvl, msg in logger.records)
    assert use_cases.get_timer("radio_16").next_trigger <= clock.now()


@pytest.mark.asyncio
async def test_timer_manager_restart_skips_expired_repeat_timers():
    clock = _YieldingClock(NOW)
    repository = InMemoryTimerRepository()
    sink = RecordingTimerMessageSink()
    use_cases = TimerUseCases(repository=repository, clock=clock, sink=sink)

    await use_cases.create_timer(
        key="keyword_12",
        message="/keyword run 专注",
        target_time="13:00",
        repeat=True,
    )
    await use_cases.start()
    await _wait_for_scans(clock, 1)
    await use_cases.stop()

    # 停止期间跨过触发时刻（对应生产 11:00 /timer stop → 23:26 timer start）
    clock.advance(2 * 3600)
    scans_before_restart = clock.scans

    await use_cases.start()
    try:
        await _wait_for_scans(clock, scans_before_restart + 1)
    finally:
        await use_cases.stop()

    assert sink.messages == []
    assert use_cases.get_timer("keyword_12").next_trigger > clock.now()
    assert (await repository.get_by_key("keyword_12")).next_trigger > clock.now()


@pytest.mark.asyncio
async def test_timer_manager_restart_still_fires_expired_one_shot():
    clock = _YieldingClock(NOW)
    repository = InMemoryTimerRepository()
    sink = RecordingTimerMessageSink()
    use_cases = TimerUseCases(repository=repository, clock=clock, sink=sink)

    await use_cases.create_timer(
        key="alarm",
        message=":say 时间到",
        target_time="13:00",
        repeat=False,
    )
    await use_cases.start()
    await _wait_for_scans(clock, 1)
    await use_cases.stop()

    clock.advance(2 * 3600)
    scans_before_restart = clock.scans

    await use_cases.start()
    try:
        await _wait_for_scans(clock, scans_before_restart + 1)
    finally:
        await use_cases.stop()

    assert sink.messages == [
        {"content": ":say 时间到", "nickname": "Timer", "sleep_exempt": True}
    ]
    assert use_cases.get_timer("alarm") is None
    assert await repository.get_by_key("alarm") is None


class _GatedClock(FakeClock):
    """首次 sleep 阻塞（模拟事件循环被长驱动调用堵住），放行后让出事件循环。"""

    def __init__(self, current):
        super().__init__(current)
        self.blocked = asyncio.Event()
        self.released = asyncio.Event()

    async def sleep(self, seconds):
        if not self.released.is_set():
            self.blocked.set()
            await self.released.wait()
            return
        await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_overdue_timer_fires_immediately_after_event_loop_unblocks():
    """W3: 循环被长驱动调用阻塞跨过整点后，逾期 Timer 在恢复的下一拍立即补触发。"""
    clock = _GatedClock(NOW - timedelta(seconds=1))  # 11:59:59
    repository = InMemoryTimerRepository()
    queue = MessageQueue()
    use_cases = TimerUseCases(
        repository=repository,
        clock=clock,
        sink=QueueTimerMessageSink(queue),
        logger=_DummyLogger(),
    )

    await use_cases.create_timer(
        key="keyword_12",
        message="/keyword run 专注",
        target_time="12:00",
        repeat=True,
    )
    await use_cases.start()
    try:
        await clock.blocked.wait()
        clock.advance(6 * 60)  # 12:05:59：跨过整点 12:00
        released_at = time.monotonic()
        clock.released.set()
        while queue.get_queue_size() < 1:
            assert time.monotonic() - released_at < 1.0
            await asyncio.sleep(0)
        for _ in range(20):
            await asyncio.sleep(0)
        messages = await queue.get_all_messages()
    finally:
        await use_cases.stop()

    assert time.monotonic() - released_at < 1.0
    assert len(messages) == 1
    info = next(iter(messages.values()))
    assert info.content == "/keyword run 专注"
    assert info.nickname == "Timer"
    assert info.sleep_exempt is True
    assert use_cases.get_timer("keyword_12").next_trigger > clock.now()
    assert (await repository.get_by_key("keyword_12")).next_trigger > clock.now()


@pytest.mark.asyncio
async def test_app_controller_monitor_loop_skips_queue_drainer_when_paused(monkeypatch):
    """When runtime_input is paused, _runtime_queue_drainer.drain() should not be invoked."""
    from types import SimpleNamespace

    from ushareiplay.bootstrap.runtime_loop import RuntimeLoop

    controller = RuntimeLoop(
        config={"commands": []},
        obs=None,
        lease=SimpleNamespace(lock=SimpleNamespace(locked=lambda: False)),
        room_owner_provider=lambda: "Owner",
    )
    controller.logger = _DummyLogger()
    controller.soul_handler = SimpleNamespace(
        error_count=0,
        log_error=lambda *a, **kw: None,
        logger=SimpleNamespace(critical=lambda *a, **kw: None),
    )
    controller.command_manager = SimpleNamespace(load_all_commands=lambda: None)
    controller.timer_manager = SimpleNamespace(is_running=lambda: True, start=lambda: asyncio.sleep(0))
    controller._drain_agent_command_spool = lambda: None

    drained_calls = []

    class _Drainer:
        async def drain(self):
            drained_calls.append(True)
            return 0, 0

    class _Pipeline:
        def __init__(self):
            self.paused = True
            self.drain_count = 0

        async def drain(self):
            self.drain_count += 1
            if self.drain_count >= 3:
                controller.is_running = False

        def register_interruption_hook(self, _hook):
            pass

    controller.runtime_queue_drainer = _Drainer()

    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.RuntimeInputPipeline",
        lambda **_kwargs: _Pipeline(),
    )
    async def noop_sleep(*_args, **_kwargs):
        return None

    async def _async_noop():
        return None

    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.threading.Thread",
        lambda target: SimpleNamespace(daemon=False, start=lambda: None),
    )
    monkeypatch.setattr("ushareiplay.bootstrap.runtime_loop.asyncio.sleep", noop_sleep)
    controller.keyword_use_cases = SimpleNamespace(load_keywords_from_config=_async_noop)

    processed_screens = []

    async def fake_process_screen():
        processed_screens.append(True)
        return {"page_source": "", "screen": {}, "triggered_count": 0}

    controller.event_manager = SimpleNamespace(process_current_screen=fake_process_screen)

    await controller.start_monitoring()

    # Drained calls and screen processing must both be 0 because runtime_input was paused
    assert len(drained_calls) == 0
    assert len(processed_screens) == 0
    assert controller.runtime_input.drain_count == 3
