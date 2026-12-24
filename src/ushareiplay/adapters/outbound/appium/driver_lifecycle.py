"""Appium driver lifecycle module.

Owns the Appium driver instance, the list of subscribers whose ``.driver``
attribute must follow the active driver, and the reentry-guarded recovery
path. ``AppController`` is the orchestration caller that composes this
module and exposes it through the composition root.

Public surface (small, deterministic):
- ``DriverLifecycle.initialize()`` -- build the driver once and start apps.
- ``DriverLifecycle.shutdown()`` -- release the driver without raising.
- ``DriverLifecycle.attach(component)`` -- track a component whose
  ``.driver`` attribute must be kept in sync.
- ``DriverLifecycle.reinitialize()`` -- quit the current driver and build a
  fresh one; guarded against re-entry so callers may invoke it from many
  decorators without stacking restarts.
- ``DriverLifecycle.driver`` -- the current driver (read-only view).

The factory callable and an optional ``on_reinit`` hook are supplied by the
composition root so production wiring stays in one place.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Iterable

# 同一运行窗口内重复触发 reinit 的判定窗口（秒）。
REINIT_REPEAT_WINDOW_SECONDS = 600.0

# 连续 reinit 失败时指数退避上限（秒），避免长停机期间锁定 ~25s 高频重试。
REINIT_MAX_BACKOFF_SECONDS = 120.0

# 失效 driver 的 quit() 上限（秒）：旧会话已读超时后，再等满一个
# http_timeout 只会把恢复链拖长；超出上限后本地放弃，交给 Appium 回收。
REINIT_QUIT_TIMEOUT_SECONDS = 5.0


class DriverLifecycle:
    """Deep Appium driver lifecycle."""

    def __init__(
        self,
        *,
        factory: Callable[[], Any],
        settings: dict | None = None,
        on_reinit: Callable[[Any], None] | None = None,
        obs: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        recovery_delay: float = 1.0,
        max_backoff: float = REINIT_MAX_BACKOFF_SECONDS,
        quit_timeout: float = REINIT_QUIT_TIMEOUT_SECONDS,
    ):
        self._factory = factory
        self._settings = settings or {}
        self._on_reinit = on_reinit
        self._obs = obs
        self._sleep = sleep
        self._clock = clock
        self._recovery_delay = recovery_delay
        self._max_backoff = max_backoff
        self._quit_timeout = quit_timeout
        self._driver = None
        self._subscribers: list[Any] = []
        self._reentry = False
        self._recent_reinits: list[float] = []
        self._consecutive_failures = 0

    @property
    def driver(self):
        return self._driver

    @property
    def subscribers(self) -> list[Any]:
        return list(self._subscribers)

    def initialize(self) -> Any:
        """Create the driver, apply settings, and propagate to existing subscribers."""
        if self._obs is not None:
            self._obs.emit("driver.init.start")
        self._driver = self._factory()
        if self._settings and self._driver is not None:
            self._driver.update_settings(self._settings)
        self._propagate(self._driver)
        self._consecutive_failures = 0
        if self._obs is not None:
            self._obs.emit("driver.init.ok")
        return self._driver

    def shutdown(self) -> None:
        """Quit the driver. Never raises."""
        if self._driver is None:
            return
        try:
            self._driver.quit()
        except Exception:
            pass
        self._driver = None

    def attach(self, component: Any) -> None:
        """Track a component whose ``.driver`` attribute must follow this lifecycle."""
        if component is None or not hasattr(component, "driver"):
            return
        if component in self._subscribers:
            return
        self._subscribers.append(component)
        if self._driver is not None:
            component.driver = self._driver

    def reinitialize(
        self,
        *,
        trigger_method: str = "unknown",
        op: str = "unknown",
        blocked_seconds: float = 0.0,
    ) -> bool:
        """Quit, rebuild, and reattach. Reentry-guarded so call sites can
        decorate many methods without stacking driver restarts.

        Repeated reinits within ``REINIT_REPEAT_WINDOW_SECONDS`` are logged at
        WARNING level and back off linearly (``recovery_delay * attempt_index``);
        consecutive failures back off exponentially up to ``max_backoff``;
        the first reinit in a window keeps the base delay.
        """
        if self._reentry:
            return False
        self._reentry = True
        started_at = self._clock()
        recent = [
            ts for ts in self._recent_reinits
            if started_at - ts <= REINIT_REPEAT_WINDOW_SECONDS
        ]
        recent.append(started_at)
        self._recent_reinits = recent
        attempt_index = len(recent)
        ctx = {
            "trigger_method": trigger_method,
            "op": op,
            "blocked_seconds": round(blocked_seconds, 3),
            "attempt_index": attempt_index,
        }
        try:
            if self._obs is not None:
                self._obs.emit(
                    "driver.reinit.start",
                    level="WARNING" if attempt_index >= 2 else "INFO",
                    ctx=dict(ctx),
                )
            self._quit_bounded(self._driver)
            delay = (
                min(self._recovery_delay * (2 ** self._consecutive_failures), self._max_backoff)
                if self._consecutive_failures > 0
                else self._recovery_delay * attempt_index
            )
            self._sleep(delay)
            self._driver = self._factory()
            if self._settings and self._driver is not None:
                self._driver.update_settings(self._settings)
            self._propagate(self._driver)
            self._consecutive_failures = 0
            if self._on_reinit is not None:
                try:
                    self._on_reinit(self._driver)
                except Exception:
                    pass
            if self._obs is not None:
                self._obs.emit(
                    "driver.reinit.ok",
                    ctx={
                        **ctx,
                        "duration_ms": round((self._clock() - started_at) * 1000),
                    },
                )
            return True
        except Exception as e:
            self._consecutive_failures += 1
            if self._obs is not None:
                self._obs.emit(
                    "driver.reinit.error",
                    level="ERROR",
                    ctx={
                        **ctx,
                        "duration_ms": round((self._clock() - started_at) * 1000),
                        "error": str(e),
                    },
                )
            return False
        finally:
            self._reentry = False

    def _quit_bounded(self, driver: Any) -> None:
        """Best-effort quit that never waits longer than ``quit_timeout``."""
        if driver is None:
            return
        done = threading.Event()

        def _quit() -> None:
            try:
                driver.quit()
            except Exception:
                pass
            finally:
                done.set()

        threading.Thread(target=_quit, daemon=True, name="driver-quit").start()
        done.wait(self._quit_timeout)

    def _propagate(self, driver: Any) -> None:
        """Assign ``driver`` to every subscriber that follows this lifecycle."""
        for subscriber in list(self._subscribers):
            if hasattr(subscriber, "driver"):
                subscriber.driver = driver
