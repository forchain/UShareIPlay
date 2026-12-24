"""Interface tests for the Appium driver lifecycle seam."""

import threading
import time
from types import SimpleNamespace

from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle


class _RecordingDriver:
    def __init__(self, name):
        self.name = name
        self.quit_calls = 0
        self.settings = None

    def quit(self):
        self.quit_calls += 1

    def update_settings(self, settings):
        self.settings = settings


class _DriverAware:
    def __init__(self):
        self.driver = None


def _make(obs=None, sleep=lambda _s: None):
    return DriverLifecycle(
        factory=lambda: SimpleNamespace(update_settings=lambda _s: None),
        obs=obs,
        sleep=sleep,
        recovery_delay=0,
    )


def test_initialize_creates_driver_and_propagates_to_subscribers():
    lifecycle = _make()
    subscriber = _DriverAware()

    lifecycle.attach(subscriber)
    driver = lifecycle.initialize()

    assert driver is not None
    assert subscriber.driver is driver


def test_shutdown_quits_driver_and_clears_reference():
    driver = _RecordingDriver("d1")
    lifecycle = DriverLifecycle(
        factory=lambda: driver,
        obs=None,
        sleep=lambda _s: None,
    )
    lifecycle.initialize()

    lifecycle.shutdown()

    assert driver.quit_calls == 1
    assert lifecycle.driver is None


def test_reinitialize_replaces_driver_and_propagates_to_existing_subscribers():
    old = _RecordingDriver("old")
    new = _RecordingDriver("new")
    factory_calls = []

    def factory():
        factory_calls.append(None)
        return factory_calls[-1] is None and new or old  # noqa

    lifecycle = DriverLifecycle(
        factory=lambda: factory_calls.append(None) or (new if len(factory_calls) > 1 else old),
        settings={"waitForIdleTimeout": 0},
        obs=None,
        sleep=lambda _s: None,
    )
    lifecycle.initialize()
    subscriber = _DriverAware()
    lifecycle.attach(subscriber)
    old_initial = lifecycle.driver

    ok = lifecycle.reinitialize()

    assert ok is True
    assert old_initial.quit_calls == 1
    assert lifecycle.driver is new
    assert subscriber.driver is new
    assert new.settings == {"waitForIdleTimeout": 0}


def test_reinitialize_is_reentry_guarded():
    """Concurrent reinit requests collapse into one driver rebuild."""
    factory_calls = []

    def factory():
        factory_calls.append(SimpleNamespace(update_settings=lambda _s: None))
        return factory_calls[-1]

    lifecycle = DriverLifecycle(
        factory=factory,
        obs=None,
        sleep=lambda _s: None,
    )
    lifecycle.initialize()

    # Simulate concurrent call by forcing reentry via the public path is not
    # possible; instead, drive reinit twice in sequence to confirm guard
    # semantics: only the first call rebuilds when reentry is faked.
    lifecycle._reentry = True
    blocked = lifecycle.reinitialize()
    lifecycle._reentry = False

    assert blocked is False


def test_reinitialize_emits_reinit_ok_on_success_and_error_on_failure():
    events = []

    class _Obs:
        def emit(self, event, **kwargs):
            events.append((event, kwargs))

    def factory():
        return SimpleNamespace(update_settings=lambda _s: None)

    lifecycle = DriverLifecycle(factory=factory, obs=_Obs(), sleep=lambda _s: None)
    lifecycle.initialize()

    assert ("driver.init.start", {}) in events
    assert ("driver.init.ok", {}) in events

    # Force failure by replacing the factory to raise.
    def failing_factory():
        raise RuntimeError("kaboom")

    lifecycle._factory = failing_factory
    ok = lifecycle.reinitialize()

    assert ok is False
    error = [kwargs for event, kwargs in events if event == "driver.reinit.error"][-1]
    assert error["ctx"]["attempt_index"] == 1
    assert error["ctx"]["error"] == "kaboom"


def test_attach_ignores_objects_without_driver_attribute():
    lifecycle = _make()

    lifecycle.attach(None)
    lifecycle.attach(object())

    assert lifecycle.subscribers == []


def test_reinitialize_emits_structured_ctx_and_duration():
    events = []

    class _Obs:
        def emit(self, event, **kwargs):
            events.append((event, kwargs))

    now = [1000.0]

    def factory():
        now[0] += 0.012
        return SimpleNamespace(update_settings=lambda _s: None)

    lifecycle = DriverLifecycle(
        factory=factory,
        obs=_Obs(),
        sleep=lambda _s: None,
        clock=lambda: now[0],
    )
    lifecycle.initialize()
    now[0] = 1010.0

    ok = lifecycle.reinitialize(
        trigger_method="get_page_source", op="read", blocked_seconds=12.3456
    )

    assert ok is True
    start = [kwargs for event, kwargs in events if event == "driver.reinit.start"][-1]
    done = [kwargs for event, kwargs in events if event == "driver.reinit.ok"][-1]
    assert start["level"] == "INFO"
    assert start["ctx"] == {
        "trigger_method": "get_page_source",
        "op": "read",
        "blocked_seconds": 12.346,
        "attempt_index": 1,
    }
    assert done["ctx"] == {
        "trigger_method": "get_page_source",
        "op": "read",
        "blocked_seconds": 12.346,
        "attempt_index": 1,
        "duration_ms": 12,
    }


def test_repeated_reinitialize_in_window_backs_off_and_warns():
    events = []
    sleeps = []

    class _Obs:
        def emit(self, event, **kwargs):
            events.append((event, kwargs))

    now = [0.0]
    lifecycle = DriverLifecycle(
        factory=lambda: SimpleNamespace(update_settings=lambda _s: None),
        obs=_Obs(),
        sleep=sleeps.append,
        clock=lambda: now[0],
        recovery_delay=1.0,
    )
    lifecycle.initialize()

    now[0] = 100.0
    lifecycle.reinitialize(trigger_method="get_page_source", op="read", blocked_seconds=5.0)
    now[0] = 160.0
    lifecycle.reinitialize(trigger_method="get_page_source", op="read", blocked_seconds=5.0)
    now[0] = 2000.0
    lifecycle.reinitialize(trigger_method="get_page_source", op="read", blocked_seconds=5.0)

    assert sleeps == [1.0, 2.0, 1.0]
    starts = [kwargs for event, kwargs in events if event == "driver.reinit.start"]
    assert [kwargs["level"] for kwargs in starts] == ["INFO", "WARNING", "INFO"]
    assert [kwargs["ctx"]["attempt_index"] for kwargs in starts] == [1, 2, 1]


def test_reinitialize_bounds_a_hanging_old_driver_quit():
    """已失效 driver 的 quit() 不得把 reinit 拖满一个 HTTP 超时。"""
    release = threading.Event()
    events = []

    class _HangingDriver:
        def __init__(self):
            self.quit_calls = 0

        def quit(self):
            self.quit_calls += 1
            release.wait(10.0)

    class _Obs:
        def emit(self, event, **kwargs):
            events.append((event, kwargs))

    old = _HangingDriver()
    new = _RecordingDriver("new")
    lifecycle = DriverLifecycle(
        factory=lambda: new,
        obs=_Obs(),
        sleep=lambda _s: None,
        quit_timeout=0.05,
    )
    lifecycle._driver = old

    started = time.perf_counter()
    ok = lifecycle.reinitialize(
        trigger_method="get_page_source", op="read", blocked_seconds=90.0
    )
    elapsed = time.perf_counter() - started
    release.set()

    assert ok is True
    assert old.quit_calls == 1
    assert lifecycle.driver is new
    assert elapsed < 0.5
    assert [event for event, _ in events if event == "driver.reinit.ok"] == ["driver.reinit.ok"]


def test_consecutive_reinitialize_failures_back_off_exponentially_with_cap():
    """连续 reinit 失败须指数退避并设上限，避免在 600s 滑窗下锁定 ~25s 无限重试。"""
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import (
        REINIT_MAX_BACKOFF_SECONDS,
    )

    sleeps = []
    should_fail = [True]

    def factory():
        if should_fail[0]:
            raise RuntimeError("Connection refused")
        return SimpleNamespace(update_settings=lambda _s: None)

    now = [0.0]
    lifecycle = DriverLifecycle(
        factory=factory,
        obs=None,
        sleep=sleeps.append,
        clock=lambda: now[0],
        recovery_delay=1.0,
    )

    for _ in range(9):
        now[0] += 10.0
        assert lifecycle.reinitialize(trigger_method="get_page_source", op="read") is False

    assert sleeps == [1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 120.0, 120.0]
    assert max(sleeps) == REINIT_MAX_BACKOFF_SECONDS

    # 恢复成功后连续失败计数清零，下一次重连回到基础延迟。
    should_fail[0] = False
    now[0] += 10.0
    assert lifecycle.reinitialize(trigger_method="get_page_source", op="read") is True
    now[0] += 2000.0
    assert lifecycle.reinitialize(trigger_method="get_page_source", op="read") is True
    assert sleeps[-1] == 1.0
