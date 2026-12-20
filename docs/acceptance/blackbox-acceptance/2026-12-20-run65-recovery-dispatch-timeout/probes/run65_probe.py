"""Independent baseline/candidate differential probe for run65 acceptance.

Runs unchanged against origin/main (pre-fix) and the PR head (candidate).
Prints machine-readable RESULT lines; no product code is modified.
"""

from __future__ import annotations

import json
import os
import pathlib
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

from selenium.webdriver.remote.command import Command
from urllib3.exceptions import TimeoutError as Urllib3TimeoutError
from urllib3.exceptions import ReadTimeoutError

from appium.webdriver.appium_connection import AppiumConnection

from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery
from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle
from ushareiplay.bootstrap.container import _apply_http_timeout
from ushareiplay.core.observability import Observability
from ushareiplay.core.runtime_context import DriverRecoveryContext


def emit(tag, *parts):
    print("RESULT|" + "|".join([tag] + [str(p) for p in parts]), flush=True)


class _WorkingDriver:
    def __init__(self):
        self.settings = None

    def update_settings(self, settings):
        self.settings = settings

    def quit(self):
        pass


class _Owner:
    def __init__(self, context):
        self.driver_recovery_context = context


class _Worker(_Owner):
    def __init__(self, context):
        super().__init__(context)
        self.calls = 0

    @with_driver_recovery(op="read")
    def fetch(self):
        self.calls += 1
        if self.calls == 1:
            raise ReadTimeoutError(None, "/session/x/source", "Read timed out.")
        return "ok"


def _poll_lines(path: Path, expected: int, timeout: float = 8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if len(lines) >= expected:
                return lines
        time.sleep(0.02)
    if path.exists():
        return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return []


def probe_slow_observability_dispatch():
    """AC-FIX-1: slow events.jsonl writes must not block timeout->reinit dispatch."""
    old_cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix="run65_probe_obs_")
    original_open = pathlib.Path.open
    try:
        os.chdir(tmp)
        Path("config.yaml").write_text("logging:\n  directory: logs\n", encoding="utf-8")
        Path("src").mkdir(exist_ok=True)
        obs = Observability(run_id="run65-probe")
        events_path = obs.paths().events_jsonl

        slow_calls = []

        def slow_open(self, mode="r", *args, **kwargs):
            if str(self).endswith("events.jsonl") and any(c in mode for c in ("a", "w")):
                slow_calls.append(1)
                time.sleep(0.3)
            return original_open(self, mode, *args, **kwargs)

        pathlib.Path.open = slow_open

        reinit_times = []

        def factory():
            reinit_times.append(time.monotonic())
            return _WorkingDriver()

        lifecycle = DriverLifecycle(
            factory=factory,
            obs=obs,
            sleep=lambda _s: None,
            recovery_delay=0,
        )
        lifecycle._driver = _WorkingDriver()
        context = DriverRecoveryContext(reinitialize_driver=lifecycle.reinitialize, obs=obs)
        worker = _Worker(context)

        started = time.monotonic()
        result = worker.fetch()
        call_elapsed = time.monotonic() - started
        dispatch_s = (reinit_times[0] - started) if reinit_times else float("inf")
        calls_before_flush = len(slow_calls)

        flush = getattr(obs, "flush", None)
        if callable(flush):
            flush()
        lines = _poll_lines(events_path, 5, timeout=6.0)
        events = []
        for ln in lines:
            try:
                events.append(json.loads(ln))
            except Exception:
                pass
        names = [e.get("event") for e in events]
        expected_order = [
            "driver.request_timeout",
            "driver.reinit.start",
            "driver.reinit.ok",
            "recovery.reinitialized",
            "recovery.retry",
        ]
        rec = next((e for e in events if e.get("event") == "recovery.reinitialized"), None)
        rec_dispatch = rec["ctx"].get("dispatch_s") if rec else None
        timeout_ev = next((e for e in events if e.get("event") == "driver.request_timeout"), None)

        pathlib.Path.open = original_open
        os.chdir(old_cwd)

        bounded = (dispatch_s <= 0.1) and (call_elapsed <= 0.3) and (dispatch_s < 0.3)
        tag = "PASS" if bounded else "PRE-FIX"
        emit(
            "AC-FIX-1",
            tag,
            f"result={result}",
            f"calls={worker.calls}",
            f"dispatch_s={dispatch_s:.4f}",
            f"ctx_dispatch_s={rec_dispatch}",
            f"call_elapsed_s={call_elapsed:.4f}",
            f"slow_writes_done_before_flush={calls_before_flush}",
            f"events={names}",
        )
        emit(
            "AC-EVENT-CONTRACT",
            "PASS" if (names == expected_order and timeout_ev and timeout_ev.get("level") == "WARNING") else "FAIL",
            f"order_ok={names == expected_order}",
            f"timeout_level={timeout_ev.get('level') if timeout_ev else None}",
            f"timeout_ctx={json.dumps(timeout_ev.get('ctx') if timeout_ev else None, ensure_ascii=False)}",
            f"reinit_ctx={json.dumps(rec.get('ctx') if rec else None, ensure_ascii=False)}",
        )
    finally:
        pathlib.Path.open = original_open
        try:
            os.chdir(old_cwd)
        except Exception:
            pass


def _start_chunked_server(chunk=b" ", interval=0.05, send_for=1.5):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    release = threading.Event()

    def serve():
        try:
            conn, _ = server.accept()
        except OSError:
            return
        try:
            conn.recv(8192)
            conn.sendall(
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: 100000\r\n\r\n"
            )
            deadline = time.monotonic() + send_for
            while time.monotonic() < deadline and not release.is_set():
                conn.sendall(chunk)
                time.sleep(interval)
            while not release.is_set():
                time.sleep(0.02)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass
            server.close()

    threading.Thread(target=serve, daemon=True).start()
    return port, release


def _start_json_server(payload):
    body = payload.encode("utf-8")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    def serve():
        try:
            conn, _ = server.accept()
        except OSError:
            return
        try:
            conn.recv(8192)
            conn.sendall(
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json\r\n"
                + f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode("ascii")
                + body
            )
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass
            server.close()

    threading.Thread(target=serve, daemon=True).start()
    return port


def _make_executor(url: str, budget: float):
    class _ExecHolder:
        pass

    holder = _ExecHolder()
    holder.command_executor = AppiumConnection(url, keep_alive=True)
    # Exercise the real production swap path (container._apply_http_timeout).
    _apply_http_timeout(holder, budget)
    return holder.command_executor


def probe_chunked_slow_reader():
    """AC-FIX-2: a slow/chunked WebDriver response must stay within the wall-clock budget."""
    budget = 0.4
    port, release = _start_chunked_server()
    executor = _make_executor(f"http://127.0.0.1:{port}", budget)
    started = time.monotonic()
    exc_name = None
    try:
        executor.execute(Command.GET_PAGE_SOURCE, {"sessionId": "session-1"})
    except Exception as exc:  # noqa: BLE001
        exc_name = type(exc).__name__
        timed_out = isinstance(exc, Urllib3TimeoutError)
    else:
        timed_out = False
    elapsed = time.monotonic() - started
    release.set()
    ok = timed_out and (budget * 0.75 <= elapsed <= budget * 1.6)
    emit(
        "AC-FIX-2",
        "PASS" if ok else "PRE-FIX",
        f"executor={type(executor).__name__}",
        f"budget_s={budget}",
        f"elapsed_s={elapsed:.4f}",
        f"timeout_exc={exc_name}",
        f"is_timeout={timed_out}",
    )


def probe_normal_response():
    """AC-REGRESS-CONN: normal WebDriver response must pass through unchanged."""
    budget = 1.0
    port = _start_json_server('{"value": "<hierarchy/>"}')
    executor = _make_executor(f"http://127.0.0.1:{port}", budget)
    started = time.monotonic()
    try:
        result = executor.execute(Command.GET_PAGE_SOURCE, {"sessionId": "session-1"})
        exc = None
    except Exception as e:  # noqa: BLE001
        result = None
        exc = type(e).__name__
    elapsed = time.monotonic() - started
    ok = result == {"value": "<hierarchy/>"}
    emit(
        "AC-REGRESS-CONN",
        "PASS" if ok else "FAIL",
        f"executor={type(executor).__name__}",
        f"result={result}",
        f"exc={exc}",
        f"elapsed_s={elapsed:.4f}",
    )


def probe_normal_recovery_path():
    """AC-REGRESS-RECOVERY: unchanged single-retry recovery path emits expected events."""
    context = DriverRecoveryContext(reinitialize_driver=lambda **kw: True, obs=_ListObs())
    worker = _Worker(context)
    result = worker.fetch()
    events = [e for e, _ in context.obs.events]
    ok = result == "ok" and worker.calls == 2 and events == [
        "driver.request_timeout",
        "recovery.reinitialized",
        "recovery.retry",
    ]
    emit(
        "AC-REGRESS-RECOVERY",
        "PASS" if ok else "FAIL",
        f"result={result}",
        f"calls={worker.calls}",
        f"events={events}",
    )


class _ListObs:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


if __name__ == "__main__":
    print(f"PROBE_PYTHON={sys.executable}")
    probe_slow_observability_dispatch()
    probe_chunked_slow_reader()
    probe_normal_response()
    probe_normal_recovery_path()
