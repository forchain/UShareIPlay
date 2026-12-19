from types import SimpleNamespace
from unittest.mock import MagicMock

from selenium.common.exceptions import WebDriverException
from urllib3.exceptions import ReadTimeoutError

from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery
from ushareiplay.adapters.outbound.appium.ui.key_actions import KeyActions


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

    ticks = iter([100.0, 112.5, 113.0])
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
        "elapsed_s": 13.0,
    }


def test_failed_recovery_reports_blocked_and_elapsed(monkeypatch):
    context = FakeRecoveryContext(result=False)
    worker = DecoratedWorker(owner=NestedOwner(context=context), fail_once=True)

    ticks = iter([200.0, 205.25, 206.5])
    monkeypatch.setattr(
        "ushareiplay.adapters.outbound.appium.driver_decorator.time.monotonic",
        lambda: next(ticks),
    )

    assert worker.read_value() is None
    events = dict(context.obs.events)
    failed = events["recovery.failed"]
    assert failed["level"] == "ERROR"
    assert failed["ctx"]["blocked_s"] == 5.25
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
    ticks = iter([300.0, 330.0, 331.5])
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
