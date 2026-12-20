"""run63 independent differential probe (baseline origin/main vs candidate PR #605).

Run from a checkout with PYTHONPATH=src:
    PYTHONPATH=src python run63_probe.py

The same file is executed in both the baseline worktree (origin/main) and the
candidate worktree (origin/fix/run63-patrol-recovery). Capabilities are detected
at runtime so each side emits its own measurement; the report compares them.

It deliberately does NOT import the developer-authored tests. It builds its own
fakes/harness and only touches public/stable seams.
"""

from __future__ import annotations

import asyncio
import inspect
import threading
import time
import traceback
from types import SimpleNamespace
from unittest.mock import patch

RESULTS = []


def record(cid, status, detail, expected):
    RESULTS.append((cid, status, detail, expected))
    print(f"RESULT|{cid}|{status}|{detail}")
    print(f"        expected: {expected}")


def safe(cid, fn, expected):
    try:
        fn()
    except Exception:
        record(cid, "ERROR", traceback.format_exc().replace("\n", " | "), expected)


# --------------------------------------------------------------------------- #
# M1 (#602): driver recovery chain bounded
# --------------------------------------------------------------------------- #
def _driver_lifecycle_supports_quit_timeout():
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle

    return "quit_timeout" in inspect.signature(DriverLifecycle.__init__).parameters


def probe_quit_bound():
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle

    cid = "AC-M1-1"
    release = threading.Event()
    supports = _driver_lifecycle_supports_quit_timeout()

    class HangingDriver:
        def __init__(self):
            self.quit_calls = 0

        def quit(self):
            self.quit_calls += 1
            release.wait(5.0)

    class WorkingDriver:
        def update_settings(self, _settings):
            pass

    kwargs = dict(
        factory=lambda: WorkingDriver(),
        obs=None,
        sleep=lambda _s: None,
        recovery_delay=0,
    )
    if supports:
        kwargs["quit_timeout"] = 0.05
    lifecycle = DriverLifecycle(**kwargs)
    old = HangingDriver()
    lifecycle._driver = old

    started = time.perf_counter()
    ok = lifecycle.reinitialize(trigger_method="get_page_source", op="read", blocked_seconds=90.0)
    elapsed = time.perf_counter() - started
    release.set()

    if supports:
        bounded = elapsed < 0.5 and ok and old.quit_calls == 1
        record(
            cid,
            "PASS" if bounded else "FAIL",
            f"quit_timeout_supported=True reinit_ok={ok} quit_calls={old.quit_calls} "
            f"elapsed_s={elapsed:.3f}",
            "candidate: quit_timeout supported, reinit returns <0.5s while quit() hangs 2s",
        )
    else:
        pre = elapsed >= 1.0 and ok
        record(
            cid,
            "PRE-FIX" if pre else "UNEXPECTED",
            f"quit_timeout_supported=False reinit_ok={ok} quit_calls={old.quit_calls} "
            f"elapsed_s={elapsed:.3f}",
            "baseline: no quit_timeout, reinitialize blocks for the full hanging quit()",
        )

    # Modeled W4 gap: a 90s read timeout followed by recovery. The added wait on a
    # dead session's quit() is the mechanism the fix removes.
    modeled_gap = 90.0 + elapsed
    record(
        "AC-W4-1",
        "PASS" if (supports and elapsed < 5.0) else ("PRE-FIX" if not supports else "FAIL"),
        f"modeled_state_ready_gap_s={modeled_gap:.2f} (blocked=90.0 + recovery_cleanup={elapsed:.3f}); "
        f"quit_timeout_supported={supports}",
        "candidate: cleanup adds <= quit_timeout (default 5s), not a full 90s request; gap stays <<300s",
    )


def probe_request_budget():
    from ushareiplay.bootstrap import container as C
    from urllib3.util import Timeout

    cid = "AC-M1-2"
    has_helper = hasattr(C, "_bounded_http_pool_args")

    class FakeExecutor:
        _url = "http://127.0.0.1:4723"
        keep_alive = True

    class FakeDriver:
        command_executor = FakeExecutor()

    driver = FakeDriver()
    C._apply_http_timeout(driver, 90.0)
    args = driver.command_executor._init_args_for_pool_manager
    timeout = args["timeout"]

    if isinstance(timeout, (int, float)):
        conv = Timeout.from_float(float(timeout))
        record(
            cid,
            "PRE-FIX",
            f"timeout_is_float={timeout} urllib3_from_float(total={conv.total},"
            f"connect={conv.connect_timeout},read={conv.read_timeout}) retries={args['retries']}",
            "baseline: float timeout -> urllib3 total=None (connect+read can exceed http_timeout)",
        )
        return

    bounded = (
        isinstance(timeout, Timeout)
        and timeout.total == 90.0
        and timeout.connect_timeout == 90.0
        and timeout.read_timeout == 90.0
        and args["retries"] is False
    )
    record(
        cid,
        "PASS" if bounded else "FAIL",
        f"helper_present={has_helper} timeout_total={getattr(timeout, 'total', None)} "
        f"connect={getattr(timeout, 'connect_timeout', None)} "
        f"read={getattr(timeout, 'read_timeout', None)} retries={args['retries']}",
        "candidate: urllib3 Timeout(total=connect=read=90) with retries=False",
    )


def _fake_container(container_module):
    from ushareiplay.bootstrap.container import AppContainer
    from ushareiplay.modules.shared.config import ConfigView

    controller = AppContainer.__new__(AppContainer)
    controller.config = ConfigView(
        {
            "device": {
                "platform_name": "Android",
                "platform_version": "13",
                "name": "probe",
                "automation_name": "UiAutomator2",
                "no_reset": True,
            },
            "soul": {"package_name": "cn.soulapp.android", "chat_activity": ".MainActivity"},
            "appium": {"host": "192.168.8.103", "port": 4723},
        }
    )
    controller.logger = None
    controller._network_bridge = None
    return controller


def probe_session_creation_bounded():
    from appium.webdriver.appium_connection import AppiumConnection
    import ushareiplay.bootstrap.container as C

    cid = "AC-M1-3"
    controller = _fake_container(C)
    captured = {}

    class FakeExecutor:
        _url = "http://127.0.0.1:4723"
        keep_alive = True

    class FakeDriver:
        def __init__(self):
            self.command_executor = FakeExecutor()
            self.settings = []

        def update_settings(self, settings):
            self.settings.append(settings)

    def fake_remote(command_executor, options=None):
        captured["executor"] = command_executor
        return FakeDriver()

    with patch.object(C.webdriver, "Remote", fake_remote), patch.object(
        C, "ensure_appium_endpoint", lambda _h, _p: ("127.0.0.1", 4723, None)
    ):
        controller._init_driver()

    executor = captured["executor"]
    if isinstance(executor, AppiumConnection):
        args = executor._init_args_for_pool_manager
        timeout = args["timeout"]
        bounded = (
            getattr(timeout, "total", None) == 90.0
            and args["retries"] is False
        )
        record(
            cid,
            "PASS" if bounded else "FAIL",
            f"session_command_executor=AppiumConnection total={getattr(timeout,'total',None)} "
            f"retries={args['retries']}",
            "candidate: webdriver.Remote session creation gets a bounded AppiumConnection",
        )
    else:
        record(
            cid,
            "PRE-FIX",
            f"session_command_executor_type={type(executor).__name__} value={executor!r}",
            "baseline: session creation passes a bare URL string (no client timeout)",
        )


def probe_reinit_rebuilt_bounded():
    from appium.webdriver.appium_connection import AppiumConnection
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle
    import ushareiplay.bootstrap.container as C

    cid = "AC-M1-3b"
    controller = _fake_container(C)
    captured = {}

    class FakeExecutor:
        _url = "http://127.0.0.1:4723"
        keep_alive = True

    class FakeDriver:
        def __init__(self):
            self.command_executor = FakeExecutor()
            self.settings = []

        def update_settings(self, settings):
            self.settings.append(settings)

    def fake_remote(command_executor, options=None):
        captured["executor"] = command_executor
        return FakeDriver()

    lifecycle = DriverLifecycle(factory=lambda: controller._init_driver(), obs=None, sleep=lambda _s: None)
    with patch.object(C.webdriver, "Remote", fake_remote), patch.object(
        C, "ensure_appium_endpoint", lambda _h, _p: ("127.0.0.1", 4723, None)
    ):
        initial = controller._init_driver()
        lifecycle._driver = initial
        ok = lifecycle.reinitialize(trigger_method="probe", op="read", blocked_seconds=1.0)

    rebuilt = lifecycle.driver
    executor = rebuilt.command_executor if rebuilt is not None else None
    if isinstance(executor, AppiumConnection):
        args = executor._init_args_for_pool_manager
        timeout = args["timeout"]
        bounded = getattr(timeout, "total", None) == 90.0 and args["retries"] is False
        if ok and rebuilt is not initial and bounded:
            status = "PASS"
        elif isinstance(timeout, (int, float)) or getattr(timeout, "total", None) is None:
            status = "PRE-FIX"
        else:
            status = "FAIL"
        record(
            cid,
            status,
            f"reinit_ok={ok} rebuilt_new_object={rebuilt is not initial} "
            f"rebuilt_executor=AppiumConnection total={getattr(timeout,'total',None)}",
            "candidate: reinit-rebuilt driver keeps bounded total; baseline: float timeout -> total=None",
        )
    else:
        record(
            cid,
            "PRE-FIX",
            f"reinit_ok={ok} rebuilt_executor_type={type(executor).__name__}",
            "baseline: rebuilt driver also has no bounded session executor",
        )


def probe_dispatch_observation():
    from urllib3.exceptions import ReadTimeoutError
    from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery

    cid = "AC-M1-4"

    class Obs:
        def __init__(self):
            self.events = []

        def emit(self, event, **kwargs):
            self.events.append((event, kwargs))

    class Ctx:
        def __init__(self, result):
            self.result = result
            self.obs = Obs()

        def emit(self, event, **kwargs):
            self.obs.emit(event, **kwargs)

        def reinitialize_driver(self, **_kwargs):
            return self.result

    def run(result):
        ctx = Ctx(result)

        class Worker:
            driver_recovery_context = ctx

            def __init__(self):
                self.calls = 0

            @with_driver_recovery(op="read")
            def fetch(self):
                self.calls += 1
                if self.calls == 1:
                    raise ReadTimeoutError(None, "/session/x", "Read timed out.")
                return "ok"

        value = Worker().fetch()
        events = dict(ctx.obs.events)
        key = "recovery.reinitialized" if result else "recovery.failed"
        return value, "dispatch_s" in events[key]["ctx"]

    value, ok_has = run(True)
    _, fail_has = run(False)
    if value == "ok" and ok_has and fail_has:
        status = "PASS"
    elif value == "ok" and not ok_has and not fail_has:
        status = "PRE-FIX"
    else:
        status = "FAIL"
    record(
        cid,
        status,
        f"retry_returned={value!r} reinitialized_ctx_has_dispatch_s={ok_has} "
        f"failed_ctx_has_dispatch_s={fail_has}",
        "candidate: both recovery.reinitialized and recovery.failed carry dispatch_s; baseline: absent",
    )


# --------------------------------------------------------------------------- #
# M2 (#603): broadcaster None protection
# --------------------------------------------------------------------------- #
class _RecordingLogger:
    def __init__(self):
        self.infos = []
        self.warnings = []
        self.errors = []

    def info(self, message):
        self.infos.append(message)

    def warning(self, message):
        self.warnings.append(message)

    def error(self, message):
        self.errors.append(message)


def _make_broadcaster():
    from ushareiplay.modules.playback.broadcaster import PlaybackBroadcaster

    class FakeMusic:
        def __init__(self):
            self.info = None

        def get_playback_info(self):
            return self.info

        def handle_song_quality_check(self, _info):
            return False

    music = FakeMusic()
    logger = _RecordingLogger()

    class Msg:
        def __init__(self):
            self.sent = []

        def send_screen_message(self, message):
            self.sent.append(message)

    msg = Msg()
    broadcaster = PlaybackBroadcaster(music_manager=music, messenger=msg, logger=logger)
    broadcaster._config = SimpleNamespace(value=lambda _key, default=True: default)
    return broadcaster, music, logger, msg


def probe_broadcaster_none():
    cid = "AC-M2-1"
    broadcaster, music, logger, msg = _make_broadcaster()
    music.info = None
    broadcaster.update_playback_info_cache()
    cache = broadcaster.get_playback_info_cache()
    errors_after_cache = list(logger.errors)

    # drive send_playing_message twice: warning must be one clear line, no NoneType text
    music.info = {"song": "S", "singer": "A", "album": "B", "state": "Playing"}
    broadcaster.update_playback_info_cache()
    broadcaster.update()
    music.info = None
    broadcaster.update_playback_info_cache()
    broadcaster.update()
    broadcaster.update()

    has_traceback = any("Traceback" in e for e in logger.errors)
    cache_error = cache.get("error", "") if isinstance(cache, dict) else repr(cache)
    warnings = [w for w in logger.warnings if w.startswith("Failed to get song info")]
    clean = (
        not errors_after_cache
        and not has_traceback
        and cache_error == "Failed to get playback info"
        and warnings == ["Failed to get song info: Failed to get playback info"]
    )
    if clean:
        record(
            cid,
            "PASS",
            f"cache={cache} errors={len(errors_after_cache)} traceback={has_traceback} "
            f"warnings={warnings} sent={msg.sent}",
            "candidate: known error cache, no Traceback/ERROR, one clear warning, no NoneType text",
        )
    else:
        record(
            cid,
            "PRE-FIX",
            f"cache_error={cache_error!r} errors={len(errors_after_cache)} "
            f"traceback={has_traceback} warnings={warnings}",
            "baseline: TypeError Traceback + NoneType text in cache/warning",
        )


def probe_broadcaster_normal():
    cid = "AC-M2-2"
    broadcaster, music, logger, msg = _make_broadcaster()
    music.info = {"song": "S1", "singer": "A1", "album": "B1", "state": "Playing"}
    broadcaster.update_playback_info_cache()
    cache = broadcaster.get_playback_info_cache()
    broadcaster.update()  # baseline only
    broadcaster.update()  # establish baseline
    music.info = {"song": "S2", "singer": "A2", "album": "B2", "state": "Playing"}
    broadcaster.update_playback_info_cache()
    broadcaster.update()

    ok = (
        cache.get("song") == "S1"
        and cache.get("state") is None
        and msg.sent == ["S2 - A2 • B2"]
        and logger.errors == []
    )
    record(
        cid,
        "PASS" if ok else "FAIL",
        f"cache_state={cache.get('state')} sent={msg.sent} errors={logger.errors}",
        "both builds: normal dict path still clears state and broadcasts one change",
    )


# --------------------------------------------------------------------------- #
# M3 (#604): diagnostic branch
# --------------------------------------------------------------------------- #
def probe_diagnose():
    from ushareiplay.adapters.outbound.system.network_bridge import diagnose_connection_error

    try:
        from selenium.common.exceptions import SessionNotCreatedException

        server_exc = SessionNotCreatedException(
            "Message: A new session could not be created. Original error: Error getting device platform version. "
            "Original error: adb shell getprop ro.build.version.release timed out after 60000ms"
        )
    except Exception:
        server_exc = SimpleNamespace(msg="x", stacktrace="y")

    server_msg = diagnose_connection_error("192.168.8.103", 4723, server_exc)
    server_first = server_msg.splitlines()[0]
    conn_msg = diagnose_connection_error("192.168.8.103", 4723, ConnectionError("Connection refused"))
    conn_first = conn_msg.splitlines()[0]
    os_msg = diagnose_connection_error("192.168.8.103", 4723, OSError(65, "No route to host"))
    os_first = os_msg.splitlines()[0]

    candidate = (
        "Appium 会话诊断" in server_first
        and "无法连接到 Appium 服务器" not in server_first
        and "无法连接到 Appium 服务器" in conn_first
        and "无法连接到 Appium 服务器" in os_first
    )
    baseline = "无法连接到 Appium 服务器" in server_first
    record(
        "AC-M3-1",
        "PASS" if candidate else ("PRE-FIX" if baseline else "FAIL"),
        f"server_first={server_first!r}",
        "candidate: server-side W3C error -> [Appium 会话诊断]; baseline: misleading connection failure",
    )
    record(
        "AC-M3-2",
        "PASS" if ("无法连接到 Appium 服务器" in conn_first and "无法连接到 Appium 服务器" in os_first) else "FAIL",
        f"connection_first={conn_first!r} oserror_first={os_first!r}",
        "both builds: genuine connection-level errors keep the connection diagnosis",
    )


# --------------------------------------------------------------------------- #
# Invariants: normal driver success + ui_lock release
# --------------------------------------------------------------------------- #
def probe_normal_recovery():
    from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery

    cid = "AC-REG-DRV"
    events = []

    class Ctx:
        def emit(self, event, **kwargs):
            events.append(event)

        def reinitialize_driver(self, **_kwargs):
            raise AssertionError("must not reinitialize on success")

    class Worker:
        driver_recovery_context = Ctx()

        @with_driver_recovery(op="read")
        def fetch(self):
            return "ok"

    value = Worker().fetch()
    ok = value == "ok" and events == []
    record(
        cid,
        "PASS" if ok else "FAIL",
        f"returned={value!r} events={events}",
        "both builds: normal read path returns without any recovery event",
    )


def probe_ui_lock_release():
    from ushareiplay.core.ui_session_lease import UISessionLease

    cid = "AC-LOCK-1"

    async def scenario():
        lease = UISessionLease()
        async with lease.acquire("run63_probe"):
            try:
                raise RuntimeError("simulated failure inside ui session")
            except RuntimeError:
                pass
        return lease.lock.locked(), lease.holds_session

    locked, holds = asyncio.run(scenario())
    record(
        cid,
        "PASS" if (not locked and not holds) else "FAIL",
        f"lock_locked_after={locked} holds_session_after={holds}",
        "both builds: ui_lock released after an exception inside the session",
    )


def main():
    probes = [
        ("AC-M1-1/AC-W4-1", probe_quit_bound),
        ("AC-M1-2", probe_request_budget),
        ("AC-M1-3", probe_session_creation_bounded),
        ("AC-M1-3b", probe_reinit_rebuilt_bounded),
        ("AC-M1-4", probe_dispatch_observation),
        ("AC-M2-1", probe_broadcaster_none),
        ("AC-M2-2", probe_broadcaster_normal),
        ("AC-M3-1/AC-M3-2", probe_diagnose),
        ("AC-REG-DRV", probe_normal_recovery),
        ("AC-LOCK-1", probe_ui_lock_release),
    ]
    for _label, fn in probes:
        safe(_label, fn, "see RESULT lines above")

    print("\nSUMMARY")
    for cid, status, _detail, _expected in RESULTS:
        print(f"{cid}\t{status}")


if __name__ == "__main__":
    main()
