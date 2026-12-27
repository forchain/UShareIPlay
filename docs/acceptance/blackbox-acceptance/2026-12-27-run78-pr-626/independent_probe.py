#!/usr/bin/env python3
"""Independent black-box acceptance probe for run78 / PR #626.

Tests the public contract of BoundedAppiumConnection and AppContainer driver
reinit/timeout wiring against an ephemeral local HTTP server (no real device).
"""

from __future__ import annotations

import json
import os
import resource
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from selenium.webdriver.remote.remote_connection import RemoteConnection

from ushareiplay.adapters.outbound.appium.bounded_connection import (
    BoundedAppiumConnection,
)
from ushareiplay.bootstrap.container import _apply_http_timeout


def _watchdog_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "appium-request-watchdog"]


def _open_fd_count() -> int:
    return len(os.listdir("/dev/fd"))


def _rss_kb() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


class _KeepAlive500Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        body = json.dumps(
            {
                "value": {
                    "error": "unknown error",
                    "message": "device offline (simulated)",
                    "stacktrace": "",
                }
            }
        ).encode("utf-8")
        self.send_response(500)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(body)


class _SlowHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        time.sleep(2.5)
        try:
            body = json.dumps({"value": {"sessionId": "late"}}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def _start_server(handler_cls: type[BaseHTTPRequestHandler]) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def _wait_threads_settled(target: int, timeout: float = 1.0) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        cnt = len(_watchdog_threads())
        if cnt == target:
            return cnt
        time.sleep(0.02)
    return len(_watchdog_threads())


def run_probe_a_control_no_close(url: str, n: int = 10) -> dict[str, Any]:
    """Control: if close() is NOT called, confirm the leak is reproducible."""
    # Warm up once and close cleanly
    w0 = len(_watchdog_threads())
    held: list[BoundedAppiumConnection] = []
    for _ in range(n):
        conn = BoundedAppiumConnection(remote_server_addr=url, keep_alive=True, request_timeout=2.0)
        try:
            conn.execute("newSession", {"capabilities": {}})
        except Exception:
            pass
        held.append(conn)
    w1 = len(_watchdog_threads())
    for c in held:
        c.close()
    w2 = _wait_threads_settled(w0)
    return {
        "name": "probe_a_control_no_close",
        "iterations": n,
        "watchdogs_before": w0,
        "watchdogs_while_unclosed": w1,
        "watchdogs_after_cleanup": w2,
        "leaked_when_unclosed": w1 - w0,
        "passed": (w1 - w0) == n and w2 == w0,
    }


def run_probe_b_repeated_500_close(url: str, n: int = 25) -> dict[str, Any]:
    """AC-001: N=25 HTTP 500 keep-alive failures + close() leak 0 watchdogs & 0 fds."""
    # Warm up one cycle so stdlib/urllib3 lazy resources are already allocated.
    warm = BoundedAppiumConnection(remote_server_addr=url, keep_alive=True, request_timeout=2.0)
    try:
        warm.execute("newSession", {"capabilities": {}})
    except Exception:
        pass
    warm.close()
    _wait_threads_settled(0)

    w0 = len(_watchdog_threads())
    f0 = _open_fd_count()
    r0 = _rss_kb()
    statuses: list[int | None] = []
    for _ in range(n):
        conn = BoundedAppiumConnection(remote_server_addr=url, keep_alive=True, request_timeout=2.0)
        try:
            resp = conn.execute("newSession", {"capabilities": {}})
            statuses.append(resp.get("status") if isinstance(resp, dict) else None)
        except Exception:
            statuses.append(-1)
        finally:
            conn.close()
    w1 = _wait_threads_settled(w0)
    # Allow in-process ThreadingHTTPServer handler thread to observe EOF and close its socket.
    time.sleep(0.1)
    f1 = _open_fd_count()
    r1 = _rss_kb()
    return {
        "name": "probe_b_repeated_500_close",
        "iterations": n,
        "watchdogs_before": w0,
        "watchdogs_after": w1,
        "watchdog_delta": w1 - w0,
        "fds_before": f0,
        "fds_after": f1,
        "fd_delta": f1 - f0,
        "maxrss_before": r0,
        "maxrss_after": r1,
        "passed": (w1 - w0) == 0 and (f1 - f0) == 0,
    }


def run_probe_c_idempotent_close(url: str) -> dict[str, Any]:
    """AC-002: Calling close() multiple times is idempotent and raises no errors."""
    w0 = len(_watchdog_threads())
    conn = BoundedAppiumConnection(remote_server_addr=url, keep_alive=True, request_timeout=2.0)
    try:
        conn.execute("newSession", {"capabilities": {}})
    except Exception:
        pass
    errors: list[str] = []
    for i in range(3):
        try:
            conn.close()
        except Exception as exc:  # pragma: no cover
            errors.append(f"close#{i+1}: {type(exc).__name__}: {exc}")
    w1 = _wait_threads_settled(w0)
    return {
        "name": "probe_c_idempotent_close",
        "errors": errors,
        "watchdogs_before": w0,
        "watchdogs_after": w1,
        "passed": not errors and w1 == w0,
    }


def run_probe_d_apply_http_timeout_reuse_and_replace(url: str) -> dict[str, Any]:
    """AC-003: _apply_http_timeout reuses same-timeout executor & closes replaced executor."""

    class _FakeDriver:
        def __init__(self, executor: Any) -> None:
            self.command_executor = executor

    w0 = len(_watchdog_threads())
    # Case 1: replace plain RemoteConnection with BoundedAppiumConnection
    plain = RemoteConnection(remote_server_addr=url, keep_alive=True)
    plain_closed = {"count": 0}
    orig_close = plain.close

    def _track_plain_close() -> None:
        plain_closed["count"] += 1
        orig_close()

    plain.close = _track_plain_close  # type: ignore[method-assign]
    drv = _FakeDriver(plain)
    _apply_http_timeout(drv, 5.0)
    exec_a = drv.command_executor
    is_bounded_a = isinstance(exec_a, BoundedAppiumConnection)

    # Case 2: same timeout reuses exact same instance
    _apply_http_timeout(drv, 5.0)
    reused_same = drv.command_executor is exec_a

    # Case 3: different timeout replaces AND closes exec_a
    _apply_http_timeout(drv, 7.0)
    exec_b = drv.command_executor
    replaced_diff = exec_b is not exec_a and isinstance(exec_b, BoundedAppiumConnection)
    watchdogs_mid = len(_watchdog_threads())

    # Cleanup
    exec_b.close()
    w1 = _wait_threads_settled(w0)
    return {
        "name": "probe_d_apply_http_timeout_reuse_and_replace",
        "plain_closed_count": plain_closed["count"],
        "is_bounded_a": is_bounded_a,
        "reused_same": reused_same,
        "replaced_diff": replaced_diff,
        "watchdogs_before": w0,
        "watchdogs_while_exec_b_live": watchdogs_mid,
        "watchdogs_after_cleanup": w1,
        "passed": (
            plain_closed["count"] == 1
            and is_bounded_a
            and reused_same
            and replaced_diff
            and watchdogs_mid == w0 + 1
            and w1 == w0
        ),
    }


def run_probe_e_wall_clock_timeout(slow_url: str) -> dict[str, Any]:
    """AC-004: Wall-clock timeout aborts stalled request promptly and leaves 0 watchdogs."""
    w0 = len(_watchdog_threads())
    conn = BoundedAppiumConnection(remote_server_addr=slow_url, keep_alive=True, request_timeout=0.4)
    start = time.monotonic()
    exc_info: str | None = None
    try:
        conn.execute("newSession", {"capabilities": {}})
    except Exception as exc:
        exc_info = f"{type(exc).__name__}: {exc}"
    finally:
        elapsed = time.monotonic() - start
        conn.close()
    w1 = _wait_threads_settled(w0)
    return {
        "name": "probe_e_wall_clock_timeout",
        "elapsed_seconds": round(elapsed, 3),
        "exception": exc_info,
        "watchdogs_before": w0,
        "watchdogs_after": w1,
        "passed": exc_info is not None and elapsed < 1.5 and w1 == w0,
    }


def run_probe_f_connection_refused_close(n: int = 15) -> dict[str, Any]:
    """AC-005: Connection refused (port closed) failures + close() leak 0 watchdogs & 0 fds."""
    # Bind ephemeral port then close immediately to get a refused port.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        closed_port = s.getsockname()[1]
    url = f"http://127.0.0.1:{closed_port}"

    w0 = len(_watchdog_threads())
    f0 = _open_fd_count()
    for _ in range(n):
        conn = BoundedAppiumConnection(remote_server_addr=url, keep_alive=True, request_timeout=1.0)
        try:
            conn.execute("newSession", {"capabilities": {}})
        except Exception:
            pass
        finally:
            conn.close()
    w1 = _wait_threads_settled(w0)
    # Allow in-process ThreadingHTTPServer handler thread to observe EOF and close its socket.
    time.sleep(0.1)
    f1 = _open_fd_count()
    return {
        "name": "probe_f_connection_refused_close",
        "iterations": n,
        "watchdog_delta": w1 - w0,
        "fd_delta": f1 - f0,
        "passed": (w1 - w0) == 0 and (f1 - f0) == 0,
    }


def main() -> int:
    srv500, url500 = _start_server(_KeepAlive500Handler)
    srv_slow, url_slow = _start_server(_SlowHandler)
    try:
        results = [
            run_probe_a_control_no_close(url500, n=10),
            run_probe_b_repeated_500_close(url500, n=25),
            run_probe_c_idempotent_close(url500),
            run_probe_d_apply_http_timeout_reuse_and_replace(url500),
            run_probe_e_wall_clock_timeout(url_slow),
            run_probe_f_connection_refused_close(n=15),
        ]
    finally:
        srv500.shutdown()
        srv_slow.shutdown()
        srv500.server_close()
        srv_slow.server_close()

    overall = all(r["passed"] for r in results)
    payload = {
        "overall_passed": overall,
        "results": results,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
