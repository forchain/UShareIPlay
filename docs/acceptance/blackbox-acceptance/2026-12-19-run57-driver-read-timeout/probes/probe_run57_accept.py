"""run57 独立黑盒验收探针（driver 读超时 + driver.reinit 上下文/退避）。

按 run57 巡检报告 §11（FS-1/FS-2）的验收契约，从公开入口驱动候选构建，
不复用 run57-fix 节点新增的测试用例。每个探针在修复前（main）应失败、
修复后（候选 worktree）应通过。
"""

import socket
import threading
import time
import yaml
from types import SimpleNamespace

import pytest
from selenium.webdriver.remote.command import Command
from selenium.webdriver.remote.remote_connection import RemoteConnection
from urllib3.exceptions import (
    ProtocolError,
    ReadTimeoutError,
    TimeoutError as Urllib3TimeoutError,
)

from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery
from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle
from ushareiplay.core.runtime_context import DriverRecoveryContext


class _RecordingObs:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


class _StallServer:
    def __init__(self, stall=3.0):
        self.stall = stall
        self.connections = []
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(5)
        self.port = self._sock.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while True:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            self.connections.append(conn)
            threading.Thread(target=self._hold, args=(conn,), daemon=True).start()

    def _hold(self, conn):
        time.sleep(self.stall)
        conn.close()

    def close(self):
        self._sock.close()


class _FakeDriver:
    def __init__(self, name):
        self.name = name
        self.quit_calls = 0
        self.settings = None

    def quit(self):
        self.quit_calls += 1

    def update_settings(self, settings):
        self.settings = settings


# --- AC1: per-driver HTTP timeout bounds a stalled read, single attempt -----


def test_stalled_source_read_times_out_without_retry():
    from ushareiplay.bootstrap.container import _apply_http_timeout

    server = _StallServer(stall=3.0)
    try:
        driver = SimpleNamespace(
            command_executor=RemoteConnection(f"http://127.0.0.1:{server.port}", keep_alive=True)
        )
        _apply_http_timeout(driver, 0.4)
        started = time.monotonic()
        with pytest.raises(Exception) as exc_info:
            driver.command_executor.execute(Command.GET_PAGE_SOURCE, {"sessionId": "fake"})
        elapsed = time.monotonic() - started
        time.sleep(0.2)
    finally:
        server.close()

    assert elapsed < 1.5, f"stalled read not bounded: {elapsed:.2f}s"
    assert elapsed >= 0.3, f"timed out too early: {elapsed:.2f}s"
    assert isinstance(exc_info.value, Urllib3TimeoutError)
    assert len(server.connections) == 1, f"urllib3 retried: {len(server.connections)} connections"


def test_vm_appium_http_timeout_config_and_defaults():
    from ushareiplay.bootstrap import container

    with open("config.yaml", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)
    assert config["appium"]["http_timeout"] == 90
    assert container.APPIUM_HTTP_TIMEOUT_SECONDS == 90.0
    assert container.APPIUM_HTTP_TIMEOUT_SECONDS * 1000 > container.APPIUM_ADB_EXEC_TIMEOUT_MS
    with open("docs/config.md", encoding="utf-8") as fh:
        assert "appium.http_timeout" in fh.read()


# --- AC2: driver.reinit structured ctx + repeated-reinit throttle/backoff --


def test_reinit_emits_structured_ctx_and_backs_off_repeats():
    now = [1000.0]
    sleeps = []
    created = []

    def clock():
        return now[0]

    def fake_sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds

    def factory():
        created.append(_FakeDriver(f"d{len(created)}"))
        now[0] += 0.5
        return created[-1]

    obs = _RecordingObs()
    lifecycle = DriverLifecycle(
        factory=factory, obs=obs, sleep=fake_sleep, clock=clock, recovery_delay=1.0
    )

    assert lifecycle.reinitialize(
        trigger_method="get_page_source", op="read", blocked_seconds=12.34
    ) is True
    start, ok = obs.events[0], obs.events[1]
    assert start[0] == "driver.reinit.start"
    assert start[1]["level"] == "INFO"
    assert start[1]["ctx"] == {
        "trigger_method": "get_page_source",
        "op": "read",
        "blocked_seconds": 12.34,
        "attempt_index": 1,
    }
    assert ok[0] == "driver.reinit.ok"
    assert ok[1]["ctx"]["attempt_index"] == 1
    assert ok[1]["ctx"]["duration_ms"] == 1500
    assert sleeps == [1.0]

    now[0] += 30.0
    assert lifecycle.reinitialize(
        trigger_method="get_page_source", op="read", blocked_seconds=2.5
    ) is True
    start2, ok2 = obs.events[2], obs.events[3]
    assert start2[0] == "driver.reinit.start"
    assert start2[1]["level"] == "WARNING"
    assert start2[1]["ctx"]["attempt_index"] == 2
    assert sleeps == [1.0, 2.0]
    assert ok2[1]["ctx"]["attempt_index"] == 2
    assert ok2[1]["ctx"]["duration_ms"] == 2500

    now[0] += 601.0
    assert lifecycle.reinitialize(
        trigger_method="refresh", op="write", blocked_seconds=0.1
    ) is True
    start3 = obs.events[4]
    assert start3[1]["level"] == "INFO"
    assert start3[1]["ctx"]["attempt_index"] == 1
    assert sleeps == [1.0, 2.0, 1.0]


def test_reinit_error_event_carries_context():
    obs = _RecordingObs()

    def failing_factory():
        raise RuntimeError("appium down")

    lifecycle = DriverLifecycle(
        factory=failing_factory,
        obs=obs,
        sleep=lambda _s: None,
        clock=lambda: 500.0,
    )
    assert lifecycle.reinitialize(
        trigger_method="get_page_source", op="read", blocked_seconds=3.0
    ) is False
    event, kwargs = obs.events[-1]
    assert event == "driver.reinit.error"
    assert kwargs["level"] == "ERROR"
    ctx = kwargs["ctx"]
    assert ctx["trigger_method"] == "get_page_source"
    assert ctx["op"] == "read"
    assert ctx["blocked_seconds"] == 3.0
    assert ctx["attempt_index"] == 1
    assert ctx["duration_ms"] == 0
    assert "appium down" in ctx["error"]


# --- AC3: decorator catches urllib3 timeout, emits event, passes context ---


def _make_context(result=True):
    obs = _RecordingObs()
    calls = []

    def reinit(**kwargs):
        calls.append(kwargs)
        return result

    return DriverRecoveryContext(reinitialize_driver=reinit, obs=obs), obs, calls


class _ReadWorker:
    def __init__(self, context, exc, fail_times=1, delay=0.0):
        self.driver_recovery_context = context
        self.exc = exc
        self.fail_times = fail_times
        self.delay = delay
        self.calls = 0

    @with_driver_recovery
    def get_page_source(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            if self.delay:
                time.sleep(self.delay)
            raise self.exc
        return "<page/>"

    @with_driver_recovery(retry=False, op="write")
    def trigger_write(self):
        self.calls += 1
        raise self.exc


def test_read_timeout_emits_warning_and_recovers_with_context():
    context, obs, reinit_calls = _make_context()
    err = ReadTimeoutError(None, "/session/x/source", "Read timed out.")
    worker = _ReadWorker(context, err, delay=0.05)

    assert worker.get_page_source() == "<page/>"
    assert worker.calls == 2
    assert len(reinit_calls) == 1
    kwargs = reinit_calls[0]
    assert kwargs["trigger_method"] == "get_page_source"
    assert kwargs["op"] == "read"
    assert kwargs["blocked_seconds"] >= 0.04

    names = [event for event, _ in obs.events]
    assert names == ["driver.request_timeout", "recovery.reinitialized", "recovery.retry"]
    timeout_event = obs.events[0][1]
    assert timeout_event["level"] == "WARNING"
    assert timeout_event["ctx"]["method"] == "get_page_source"
    assert timeout_event["ctx"]["op"] == "read"
    assert timeout_event["ctx"]["elapsed_s"] >= 0.04
    reinit_event = obs.events[1][1]["ctx"]
    assert reinit_event["method"] == "get_page_source"
    assert reinit_event["op"] == "read"
    assert reinit_event["retry"] is True
    assert reinit_event["blocked_s"] >= 0.04
    assert reinit_event["elapsed_s"] >= reinit_event["blocked_s"]


def test_non_timeout_http_error_recovers_without_timeout_event():
    context, obs, reinit_calls = _make_context()
    err = ProtocolError("Connection aborted.")
    worker = _ReadWorker(context, err)

    assert worker.get_page_source() == "<page/>"
    assert len(reinit_calls) == 1
    names = [event for event, _ in obs.events]
    assert "driver.request_timeout" not in names
    assert names == ["recovery.reinitialized", "recovery.retry"]


def test_failed_recovery_emits_failed_with_blocked_and_elapsed():
    context, obs, _ = _make_context(result=False)
    err = ReadTimeoutError(None, "/session/x/source", "Read timed out.")
    worker = _ReadWorker(context, err)

    assert worker.get_page_source() is None
    failed = obs.events[-1]
    assert failed[0] == "recovery.failed"
    assert failed[1]["level"] == "ERROR"
    assert failed[1]["ctx"]["blocked_s"] >= 0
    assert failed[1]["ctx"]["elapsed_s"] >= failed[1]["ctx"]["blocked_s"]


def test_write_path_does_not_retry_after_timeout():
    context, obs, reinit_calls = _make_context()
    err = ReadTimeoutError(None, "/session/x/source", "Read timed out.")
    worker = _ReadWorker(context, err)

    assert worker.trigger_write() is None
    assert worker.calls == 1
    assert len(reinit_calls) == 1
    assert reinit_calls[0]["op"] == "write"
    names = [event for event, _ in obs.events]
    assert names == ["driver.request_timeout", "recovery.reinitialized", "recovery.no_retry"]
