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
