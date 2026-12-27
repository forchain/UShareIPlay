from __future__ import annotations

import socket
import threading
import time

from appium.webdriver.appium_connection import AppiumConnection
from urllib3.connection import HTTPConnection, HTTPSConnection
from urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool
from urllib3.exceptions import ReadTimeoutError


def _shutdown_socket(sock) -> None:
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


class _RequestWatchdog:
    def __init__(self, timeout_seconds: float):
        self._timeout = float(timeout_seconds)
        self._condition = threading.Condition()
        self._active = False
        self._deadline: float | None = None
        self._sockets: list[socket.socket] = []
        self._timed_out = False
        self._stopped = False
        self._thread = threading.Thread(
            target=self._run,
            name="appium-request-watchdog",
            daemon=True,
        )
        self._thread.start()

    def begin(self) -> None:
        with self._condition:
            if self._stopped:
                return
            self._active = True
            self._deadline = time.monotonic() + self._timeout
            self._sockets = []
            self._timed_out = False
            self._condition.notify()

    def end(self) -> None:
        with self._condition:
            self._active = False
            self._deadline = None
            self._sockets = []
            self._timed_out = False
            self._condition.notify()

    def stop(self) -> None:
        with self._condition:
            if self._stopped:
                return
            self._stopped = True
            self._active = False
            self._deadline = None
            self._sockets = []
            self._condition.notify()
        if threading.current_thread() is not self._thread:
            self._thread.join()

    def register(self, sock) -> None:
        if sock is None:
            return
        with self._condition:
            if self._stopped or not self._active or sock in self._sockets:
                return
            self._sockets.append(sock)
            timed_out = self._timed_out
        if timed_out:
            _shutdown_socket(sock)

    def timed_out(self) -> bool:
        with self._condition:
            return self._timed_out

    def _run(self) -> None:
        while True:
            with self._condition:
                while self._deadline is None and not self._stopped:
                    self._condition.wait()
                if self._stopped:
                    return
                remaining = self._deadline - time.monotonic()
                if remaining > 0:
                    self._condition.wait(remaining)
                    continue
                self._deadline = None
                self._timed_out = True
                sockets = list(self._sockets)
            for sock in sockets:
                _shutdown_socket(sock)


class _WatchdogConnectionMixin:
    _watchdog: _RequestWatchdog | None = None

    def connect(self) -> None:
        super().connect()
        if self._watchdog is not None:
            self._watchdog.register(self.sock)

    def request(self, *args, **kwargs):
        if self._watchdog is not None:
            self._watchdog.register(self.sock)
        return super().request(*args, **kwargs)


class _BoundedHTTPConnection(_WatchdogConnectionMixin, HTTPConnection):
    pass


class _BoundedHTTPSConnection(_WatchdogConnectionMixin, HTTPSConnection):
    pass


class _WatchdogPoolMixin:
    def __init__(self, *args, **kwargs):
        self._request_watchdog = kwargs.pop("request_watchdog", None)
        super().__init__(*args, **kwargs)

    def _new_conn(self):
        conn = super()._new_conn()
        conn._watchdog = self._request_watchdog
        return conn


class _BoundedHTTPConnectionPool(_WatchdogPoolMixin, HTTPConnectionPool):
    ConnectionCls = _BoundedHTTPConnection


class _BoundedHTTPSConnectionPool(_WatchdogPoolMixin, HTTPSConnectionPool):
    ConnectionCls = _BoundedHTTPSConnection


class BoundedAppiumConnection(AppiumConnection):
    def __init__(
        self,
        remote_server_addr: str,
        *,
        keep_alive: bool = False,
        ignore_proxy: bool = False,
        init_args_for_pool_manager: dict | None = None,
        request_timeout: float,
    ):
        self._request_timeout = float(request_timeout)
        self._watchdog = _RequestWatchdog(self._request_timeout)
        super().__init__(
            remote_server_addr,
            keep_alive=keep_alive,
            ignore_proxy=ignore_proxy,
            init_args_for_pool_manager=init_args_for_pool_manager,
        )

    def _get_connection_manager(self):
        manager = super()._get_connection_manager()
        manager.pool_classes_by_scheme = {
            "http": _BoundedHTTPConnectionPool,
            "https": _BoundedHTTPSConnectionPool,
        }
        original_new_pool = manager._new_pool
        watchdog = self._watchdog

        def _new_pool(scheme, host, port, request_context=None):
            if request_context is None:
                request_context = manager.connection_pool_kw.copy()
            else:
                request_context = dict(request_context)
            request_context["request_watchdog"] = watchdog
            return original_new_pool(
                scheme, host, port, request_context=request_context
            )

        manager._new_pool = _new_pool
        return manager

    def execute(self, command, params):
        self._watchdog.begin()
        try:
            result = super().execute(command, params)
        except Exception as exc:
            if self._watchdog.timed_out():
                raise ReadTimeoutError(
                    None,
                    self._url,
                    f"Read timed out. (wall-clock budget={self._request_timeout}s)",
                ) from exc
            raise
        finally:
            self._watchdog.end()
        return result

    def close(self) -> None:
        self._watchdog.stop()
        super().close()
