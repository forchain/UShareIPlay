import json
import threading
import time
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import WebDriverException
from urllib3.exceptions import ReadTimeoutError

from ushareiplay.adapters.inbound.runtime.runtime_services import StatusReporter
from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery
from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle
from ushareiplay.adapters.outbound.appium.ui.key_actions import KeyActions
from ushareiplay.core.observability import Observability
from ushareiplay.core.runtime_context import DriverRecoveryContext
from ushareiplay.core.ui_session_lease import UISessionLease
from ushareiplay.modules.shared.config import ConfigView


class FakeObserver:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


class FakeRecoveryContext:
    def __init__(self, result=True):
        self.result = result
        self.reinitialize_calls = 0
        self.reinitialize_kwargs = []
        self.obs = FakeObserver()

    def reinitialize_driver(self, **kwargs):
        self.reinitialize_calls += 1
        self.reinitialize_kwargs.append(kwargs)
        return self.result

    def emit(self, event, **kwargs):
        self.obs.emit(event, **kwargs)


class NestedOwner:
    def __init__(self, context=None):
        self.driver_recovery_context = context


class DecoratedWorker:
    def __init__(self, owner, fail_once=False):
        self.owner = owner
        self.fail_once = fail_once
        self.calls = 0

    @with_driver_recovery(op="read")
    def read_value(self):
        self.calls += 1
        if self.fail_once and self.calls == 1:
            raise WebDriverException("driver lost")
        return "ok"

    @with_driver_recovery(retry=False, op="write")
    def write_value(self):
        self.calls += 1
        raise WebDriverException("driver lost")


def test_read_operation_recovers_through_owner_context_and_retries():
    context = FakeRecoveryContext()
    owner = NestedOwner(context=context)
    worker = DecoratedWorker(owner=owner, fail_once=True)

    assert worker.read_value() == "ok"
    assert worker.calls == 2
    assert context.reinitialize_calls == 1
    assert [event for event, _ in context.obs.events] == [
        "recovery.reinitialized",
        "recovery.retry",
    ]


def test_write_operation_recovers_without_retry_when_retry_disabled():
    context = FakeRecoveryContext()
    owner = NestedOwner(context=context)
    worker = DecoratedWorker(owner=owner)

    assert worker.write_value() is None
    assert worker.calls == 1
    assert context.reinitialize_calls == 1
    assert [event for event, _ in context.obs.events] == [
        "recovery.reinitialized",
        "recovery.no_retry",
    ]


def test_owner_without_driver_recovery_context_returns_none():
    worker = DecoratedWorker(owner=NestedOwner(), fail_once=True)

    assert worker.read_value() is None
    assert worker.calls == 1


def test_recovery_passes_trigger_context_and_reports_blocked_and_elapsed(monkeypatch):
    context = FakeRecoveryContext()
    worker = DecoratedWorker(owner=NestedOwner(context=context), fail_once=True)

    ticks = iter([100.0, 112.5, 112.6, 113.0])
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: next(ticks),
    )

    assert worker.read_value() == "ok"
    assert context.reinitialize_kwargs == [
        {"trigger_method": "read_value", "op": "read", "blocked_seconds": 12.5}
    ]
    events = dict(context.obs.events)
    assert events["recovery.reinitialized"]["ctx"] == {
        "method": "read_value",
        "op": "read",
        "retry": True,
        "blocked_s": 12.5,
        "dispatch_s": 0.1,
        "elapsed_s": 13.0,
    }


def test_failed_recovery_reports_blocked_and_elapsed(monkeypatch):
    context = FakeRecoveryContext(result=False)
    worker = DecoratedWorker(owner=NestedOwner(context=context), fail_once=True)

    ticks = iter([200.0, 205.25, 205.5, 206.5])
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: next(ticks),
    )

    assert worker.read_value() is None
    events = dict(context.obs.events)
    failed = events["recovery.failed"]
    assert failed["level"] == "ERROR"
    assert failed["ctx"]["blocked_s"] == 5.25
    assert failed["ctx"]["dispatch_s"] == 0.25
    assert failed["ctx"]["elapsed_s"] == 6.5


class _ActivateAppDriver:
    def __init__(self):
        self.calls = 0

    def activate_app(self, _package):
        self.calls += 1
        if self.calls == 1:
            raise WebDriverException("session lost after pause")


def test_switch_to_app_retries_once_after_driver_recovery():
    """`!stop` 恢复后首次切换失败会触发 reinit：重连成功后重试一次，不影响命令结果。"""
    context = FakeRecoveryContext()
    driver = _ActivateAppDriver()
    owner = SimpleNamespace(
        driver=driver,
        config=SimpleNamespace(require=lambda _key: "cn.soulapp.android"),
        logger=MagicMock(),
        driver_recovery_context=context,
    )

    assert KeyActions(owner).switch_to_app() is True
    assert driver.calls == 2
    assert context.reinitialize_calls == 1
    assert [event for event, _ in context.obs.events] == [
        "recovery.reinitialized",
        "recovery.retry",
    ]


def test_read_timeout_emits_event_and_enters_existing_single_retry(monkeypatch):
    context = FakeRecoveryContext()
    timeout_error = ReadTimeoutError(
        None, "/session/x/source", "Read timed out."
    )

    class TimeoutWorker:
        def __init__(self):
            self.owner = NestedOwner(context=context)
            self.calls = 0

        @with_driver_recovery(op="read")
        def read_value(self):
            self.calls += 1
            if self.calls == 1:
                raise timeout_error
            return "ok"

    worker = TimeoutWorker()
    ticks = iter([300.0, 330.0, 330.25, 331.5])
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: next(ticks),
    )

    assert worker.read_value() == "ok"
    assert worker.calls == 2
    assert context.reinitialize_calls == 1
    assert context.reinitialize_kwargs == [
        {"trigger_method": "read_value", "op": "read", "blocked_seconds": 30.0}
    ]
    assert [event for event, _ in context.obs.events] == [
        "driver.request_timeout",
        "recovery.reinitialized",
        "recovery.retry",
    ]
    timeout_event = context.obs.events[0][1]
    assert timeout_event["level"] == "WARNING"
    assert timeout_event["ctx"] == {
        "method": "read_value",
        "op": "read",
        "elapsed_s": 30.0,
    }


class _FakeObs:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))

    def write_status(self, _status):
        pass


class _HangingQuitDriver:
    def __init__(self):
        self.quit_calls = 0
        self._release = threading.Event()

    def quit(self):
        self.quit_calls += 1
        self._release.wait(10.0)

    def release(self):
        self._release.set()


class _WorkingDriver:
    def __init__(self):
        self.settings = None

    def update_settings(self, settings):
        self.settings = settings

    def quit(self):
        pass


def _run63_owner(context):
    class _Owner:
        driver_recovery_context = context

    return _Owner


@pytest.mark.asyncio
async def test_read_timeout_with_hanging_quit_is_bounded_and_releases_ui_lock(monkeypatch):
    """W1/W2: 90s 读超时后的 cleanup 有界退出，不额外等满 quit，锁必须释放。"""
    fake_now = [0.0]
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: fake_now[0],
    )
    obs = _FakeObs()
    old = _HangingQuitDriver()
    rebuilt = _WorkingDriver()
    factory_calls = []

    def factory():
        factory_calls.append(1)
        fake_now[0] += 0.1
        return rebuilt

    lifecycle = DriverLifecycle(
        factory=factory,
        obs=obs,
        sleep=lambda _s: None,
        clock=lambda: fake_now[0],
        quit_timeout=0.05,
        recovery_delay=0,
    )
    lifecycle._driver = old
    context = DriverRecoveryContext(reinitialize_driver=lifecycle.reinitialize, obs=obs)

    class _Worker(_run63_owner(context)):
        def __init__(self):
            self.calls = 0

        @with_driver_recovery(op="read")
        def fetch(self):
            self.calls += 1
            if self.calls == 1:
                fake_now[0] += 90.0
                raise ReadTimeoutError(None, "/session/x/source", "Read timed out.")
            return "ok"

    worker = _Worker()
    lease = UISessionLease()

    started = perf_counter()
    async with lease.acquire("run63_timeout"):
        result = worker.fetch()
    wall_s = perf_counter() - started
    old.release()

    assert result == "ok"
    assert lease.lock.locked() is False
    assert worker.calls == 2
    assert factory_calls == [1]
    assert old.quit_calls == 1
    assert lifecycle.driver is rebuilt
    assert wall_s < 0.5

    events = dict(obs.events)
    assert events["driver.request_timeout"]["ctx"] == {
        "method": "fetch",
        "op": "read",
        "elapsed_s": 90.0,
    }
    reinitialized = events["recovery.reinitialized"]["ctx"]
    assert reinitialized["blocked_s"] == 90.0
    assert reinitialized["retry"] is True
    assert reinitialized["elapsed_s"] <= 92.0


@pytest.mark.asyncio
async def test_failed_recovery_makes_single_bounded_attempt_and_releases_ui_lock(monkeypatch):
    """90s 超时 + recovery 失败：单次有界 attempt，无无限重试，锁释放。"""
    fake_now = [0.0]
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: fake_now[0],
    )
    obs = _FakeObs()
    old = _HangingQuitDriver()
    factory_calls = []

    def failing_factory():
        factory_calls.append(1)
        fake_now[0] += 0.1
        raise RuntimeError("adb still down")

    lifecycle = DriverLifecycle(
        factory=failing_factory,
        obs=obs,
        sleep=lambda _s: None,
        clock=lambda: fake_now[0],
        quit_timeout=0.05,
        recovery_delay=0,
    )
    lifecycle._driver = old
    context = DriverRecoveryContext(reinitialize_driver=lifecycle.reinitialize, obs=obs)

    class _Worker(_run63_owner(context)):
        def __init__(self):
            self.calls = 0

        @with_driver_recovery(op="read")
        def fetch(self):
            self.calls += 1
            fake_now[0] += 90.0
            raise ReadTimeoutError(None, "/session/x/source", "Read timed out.")

    worker = _Worker()
    lease = UISessionLease()

    started = perf_counter()
    async with lease.acquire("run63_timeout"):
        result = worker.fetch()
    wall_s = perf_counter() - started
    old.release()

    assert result is None
    assert worker.calls == 1
    assert factory_calls == [1]
    assert lease.lock.locked() is False
    assert wall_s < 0.5

    events = dict(obs.events)
    assert "driver.reinit.error" in events
    failed = events["recovery.failed"]
    assert failed["level"] == "ERROR"
    assert failed["ctx"]["blocked_s"] == 90.0
    assert failed["ctx"]["elapsed_s"] <= 92.0


@pytest.mark.asyncio
async def test_state_ready_gap_stays_bounded_after_long_driver_timeout(monkeypatch):
    """W4: 90s 超时 + 有界恢复后，state.ready 间隔保持有界（< 300s），不拖成空洞。"""
    fake_now = [0.0]
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: fake_now[0],
    )

    class _TimedObs:
        def __init__(self):
            self.ready_times = []

        def emit(self, event, **kwargs):
            if event == "state.ready":
                self.ready_times.append(fake_now[0])

        def write_status(self, _status):
            pass

    obs = _TimedObs()
    lease = UISessionLease()
    reporter = StatusReporter(
        config=ConfigView({"soul": {"default_party_id": "FM15321640"}}),
        lease=lease,
        obs=obs,
        soul_handler=SimpleNamespace(party_id="FM15321640"),
        timer_manager=SimpleNamespace(is_running=lambda: True),
        message_queue=SimpleNamespace(get_queue_size=lambda: 0),
    )
    screen = {
        "foreground_app": "Soul",
        "soul_ui_state": "InChatReady",
        "qqmusic_ui_state": "Unknown",
        "anchors": ["message_content", "input_box_entry"],
    }
    await reporter.update(screen=screen)
    assert obs.ready_times == [0.0]

    old = _HangingQuitDriver()
    rebuilt = _WorkingDriver()

    def factory():
        fake_now[0] += 0.1
        return rebuilt

    lifecycle = DriverLifecycle(
        factory=factory,
        obs=_FakeObs(),
        sleep=lambda _s: None,
        clock=lambda: fake_now[0],
        quit_timeout=0.05,
        recovery_delay=0,
    )
    lifecycle._driver = old
    context = DriverRecoveryContext(reinitialize_driver=lifecycle.reinitialize, obs=_FakeObs())

    class _Worker(_run63_owner(context)):
        def __init__(self):
            self.calls = 0

        @with_driver_recovery(op="read")
        def fetch(self):
            self.calls += 1
            if self.calls == 1:
                fake_now[0] += 90.0
                raise ReadTimeoutError(None, "/session/x/source", "Read timed out.")
            return "ok"

    worker = _Worker()
    async with lease.acquire("run63_long_ui"):
        assert worker.fetch() == "ok"
    old.release()
    assert lease.lock.locked() is False

    await reporter.update(screen=screen)

    assert len(obs.ready_times) == 2
    gap = obs.ready_times[1] - obs.ready_times[0]
    assert gap <= 300.0
    assert gap <= 92.0


def test_slow_observability_write_does_not_block_recovery_dispatch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text("logging:\n  directory: logs\n", encoding="utf-8")
    (tmp_path / "src").mkdir()
    obs = Observability(run_id="slow-recovery-emit")
    release = threading.Event()
    lines = []

    def blocking_append(line):
        release.wait(5.0)
        lines.append(line)

    monkeypatch.setattr(obs, "_append_line", blocking_append)

    lifecycle = DriverLifecycle(
        factory=lambda: _WorkingDriver(),
        obs=obs,
        sleep=lambda _s: None,
        recovery_delay=0,
    )
    lifecycle._driver = _WorkingDriver()
    reinit_times = []

    def reinit(**kwargs):
        reinit_times.append(time.monotonic())
        return lifecycle.reinitialize(**kwargs)

    context = DriverRecoveryContext(reinitialize_driver=reinit, obs=obs)

    class _Worker(_run63_owner(context)):
        def __init__(self):
            self.calls = 0

        @with_driver_recovery(op="read")
        def fetch(self):
            self.calls += 1
            if self.calls == 1:
                raise ReadTimeoutError(None, "/session/x/source", "Read timed out.")
            return "ok"

    worker = _Worker()
    started = time.monotonic()
    result = worker.fetch()
    elapsed = time.monotonic() - started
    dispatch_s = reinit_times[0] - started
    release.set()
    obs.flush()

    assert result == "ok"
    assert dispatch_s < 0.2
    assert elapsed < 0.2

    written = [json.loads(line) for line in lines]
    assert [entry["event"] for entry in written] == [
        "driver.request_timeout",
        "driver.reinit.start",
        "driver.reinit.ok",
        "recovery.reinitialized",
        "recovery.retry",
    ]
    reinitialized = [e for e in written if e["event"] == "recovery.reinitialized"][0]
    assert reinitialized["ctx"]["dispatch_s"] < 0.2
