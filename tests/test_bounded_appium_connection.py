import socket
import threading
import time

import pytest
from selenium.webdriver.remote.command import Command
from urllib3.exceptions import TimeoutError as Urllib3TimeoutError
from urllib3.util import Timeout as Urllib3Timeout

from ushareiplay.adapters.outbound.appium.bounded_connection import BoundedAppiumConnection


def _pool_args(budget):
    return {
        "timeout": Urllib3Timeout(total=budget, connect=budget, read=budget),
        "retries": False,
    }


def _start_chunked_server(chunk=b" ", interval=0.05, send_for=1.5):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    release = threading.Event()

    def serve():
        conn, _ = server.accept()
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
            conn.close()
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
        conn, _ = server.accept()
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
            conn.close()
            server.close()

    threading.Thread(target=serve, daemon=True).start()
    return port


def test_chunked_slow_response_is_bounded_by_wall_clock_budget():
    budget = 0.4
    port, release = _start_chunked_server()
    conn = BoundedAppiumConnection(
        f"http://127.0.0.1:{port}",
        keep_alive=True,
        init_args_for_pool_manager=_pool_args(budget),
        request_timeout=budget,
    )

    started = time.monotonic()
    with pytest.raises(Urllib3TimeoutError):
        conn.execute(Command.GET_PAGE_SOURCE, {"sessionId": "session-1"})
    elapsed = time.monotonic() - started
    release.set()

    assert elapsed >= budget * 0.75
    assert elapsed < budget + 0.4


def test_bounded_connection_returns_normal_response():
    port = _start_json_server('{"value": "<hierarchy/>"}')
    budget = 1.0
    conn = BoundedAppiumConnection(
        f"http://127.0.0.1:{port}",
        keep_alive=True,
        init_args_for_pool_manager=_pool_args(budget),
        request_timeout=budget,
    )

    result = conn.execute(Command.GET_PAGE_SOURCE, {"sessionId": "session-1"})

    assert result == {"value": "<hierarchy/>"}
    conn.close()


def _watchdog_thread_count() -> int:
    return sum(
        1 for thread in threading.enumerate() if thread.name == "appium-request-watchdog"
    )


def _open_fd_count() -> int:
    import os

    fd_dir = "/proc/self/fd" if os.path.exists("/proc/self/fd") else "/dev/fd"
    return len(os.listdir(fd_dir))


def _start_keep_alive_500_server():
    import subprocess
    import sys

    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import socket\n"
                "s = socket.socket()\n"
                "s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
                "s.bind(('127.0.0.1', 0))\n"
                "s.listen(64)\n"
                "print(s.getsockname()[1], flush=True)\n"
                "body = b'{\"value\":{\"error\":\"unknown error\",\"message\":\"no device\"}}'\n"
                "resp = (\n"
                "    b'HTTP/1.1 500 Internal Server Error\\r\\n'\n"
                "    b'Content-Type: application/json\\r\\n'\n"
                "    b'Connection: keep-alive\\r\\n'\n"
                "    + f'Content-Length: {len(body)}\\r\\n\\r\\n'.encode()\n"
                "    + body\n"
                ")\n"
                "conns = []\n"
                "while True:\n"
                "    c, _ = s.accept()\n"
                "    conns.append(c)\n"
                "    c.recv(8192)\n"
                "    c.sendall(resp)\n"
            ),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    port = int(proc.stdout.readline().strip())
    return proc, port


def test_bounded_connection_close_stops_watchdog_and_releases_socket():
    proc, port = _start_keep_alive_500_server()
    try:
        before_wd = _watchdog_thread_count()
        before_fd = _open_fd_count()
        for _ in range(20):
            conn = BoundedAppiumConnection(
                f"http://127.0.0.1:{port}",
                keep_alive=True,
                init_args_for_pool_manager=_pool_args(2.0),
                request_timeout=2.0,
            )
            try:
                conn.execute(Command.NEW_SESSION, {"capabilities": {}})
            except Exception:
                pass
            finally:
                conn.close()
        assert _watchdog_thread_count() == before_wd
        assert _open_fd_count() == before_fd
    finally:
        proc.terminate()
        proc.wait()


def test_repeated_failed_reinitialize_does_not_leak_watchdog_threads_or_fds(monkeypatch):
    from unittest.mock import patch

    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle
    from ushareiplay.bootstrap.container import AppContainer
    from ushareiplay.modules.shared.config import ConfigView

    proc, port = _start_keep_alive_500_server()
    try:
        controller = AppContainer.__new__(AppContainer)
        controller.config = ConfigView({
            "device": {
                "platform_name": "Android",
                "platform_version": "10",
                "name": "note9",
                "automation_name": "UiAutomator2",
                "no_reset": True,
            },
            "soul": {
                "package_name": "cn.soulapp.android",
                "chat_activity": ".MainActivity",
            },
            "appium": {"host": "127.0.0.1", "port": port, "http_timeout": 2},
        })
        controller.logger = None
        controller._network_bridge = None
        controller._last_init_error_sig = None
        controller._suppressed_init_errors = 0

        def failing_remote(command_executor, options=None):
            command_executor.execute(Command.NEW_SESSION, {"capabilities": {}})
            raise RuntimeError("Unable to find an active device")

        monkeypatch.setattr(
            "ushareiplay.bootstrap.container.webdriver.Remote", failing_remote
        )
        monkeypatch.delenv("APPIUM_HOST", raising=False)
        monkeypatch.delenv("APPIUM_PORT", raising=False)

        lifecycle = DriverLifecycle(
            factory=controller._init_driver,
            obs=None,
            sleep=lambda _s: None,
            recovery_delay=0,
        )

        before_wd = _watchdog_thread_count()
        before_fd = _open_fd_count()
        with patch(
            "ushareiplay.bootstrap.container.ensure_appium_endpoint",
            return_value=("127.0.0.1", port, None),
        ):
            for _ in range(20):
                assert lifecycle.reinitialize(trigger_method="get_page_source", op="read") is False

        assert _watchdog_thread_count() == before_wd
        assert _open_fd_count() == before_fd
    finally:
        proc.terminate()
        proc.wait()
