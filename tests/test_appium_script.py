"""Behavioural tests for appium.sh config loading and ADB transport watchdog."""

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from ushareiplay.adapters.outbound.system.config_loader import ConfigLoader

REPO_ROOT = Path(__file__).resolve().parents[1]
APPIUM_SH_SOURCE = REPO_ROOT / "appium.sh"

pytestmark = [
    pytest.mark.skipif(sys.platform.startswith("win"), reason="POSIX-only shell script"),
    pytest.mark.skipif(shutil.which("bash") is None, reason="bash is required"),
]


def _make_executable(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def _make_sandbox(tmp_path: Path, fake_adb: str = "", fake_appium: str = "") -> dict:
    """Create a sandbox directory with appium.sh, fake bin dir, and log file."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    log_file = tmp_path / "calls.log"
    shutil.copy2(APPIUM_SH_SOURCE, tmp_path / "appium.sh")

    if fake_adb:
        _make_executable(bin_dir / "adb", fake_adb)
    if fake_appium:
        _make_executable(bin_dir / "appium", fake_appium)
    if shutil.which("timeout") is None:
        _make_executable(bin_dir / "timeout", "#!/bin/bash\nshift\nexec \"$@\"\n")

    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    env["PYTHON_BIN"] = sys.executable
    env["CALL_LOG"] = str(log_file)
    return {"root": tmp_path, "env": env, "log": log_file}


def _read_effective_device(root: Path, env: dict) -> tuple[subprocess.CompletedProcess, dict]:
    script = (
        "source ./appium.sh && read_device_config && "
        "printf '%s\\n' "
        "\"name=$DEVICE_ENDPOINT\" "
        "\"enabled=$RECONNECT_ENABLED\" "
        "\"interval_seconds=$RECONNECT_INTERVAL_SECONDS\" "
        "\"probe_timeout_seconds=$RECONNECT_PROBE_TIMEOUT_SECONDS\" "
        "\"connect_timeout_seconds=$RECONNECT_CONNECT_TIMEOUT_SECONDS\" "
        "\"verify_timeout_seconds=$RECONNECT_VERIFY_TIMEOUT_SECONDS\" "
        "\"failure_threshold=$RECONNECT_FAILURE_THRESHOLD\""
    )
    proc = subprocess.run(
        ["bash", "-c", script],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
    )
    parsed = {}
    if proc.returncode == 0:
        for line in proc.stdout.strip().splitlines():
            k, v = line.split("=", 1)
            parsed[k] = v
    return proc, parsed


BASE_CONFIG = """\
device:
  name: "192.168.8.151:5555"
  platform_name: "Android"
  platform_version: "10"
  automation_name: "UiAutomator2"
  no_reset: true
  reconnect:
    enabled: true
    interval_seconds: 30
    probe_timeout_seconds: 15
    connect_timeout_seconds: 15
    verify_timeout_seconds: 30
    failure_threshold: 2
"""


# -- T1: config loading matches ConfigLoader ----------------------------------
@pytest.mark.parametrize(
    "local_content",
    [
        None,
        'device:\n  name: "10.0.0.2:5555"\n',
        "device:\n  reconnect:\n    interval_seconds: 45\n    failure_threshold: 3\n",
        "logging:\n  directory: ../other-logs\n",
        "",
    ],
    ids=[
        "baseline_only",
        "override_endpoint",
        "override_reconnect_subkeys",
        "local_without_device",
        "local_empty",
    ],
)
def test_read_device_config_matches_config_loader(tmp_path: Path, local_content):
    sb = _make_sandbox(tmp_path)
    base_path = tmp_path / "config.yaml"
    base_path.write_text(BASE_CONFIG, encoding="utf-8")
    if local_content is not None:
        (tmp_path / "config.local.yaml").write_text(local_content, encoding="utf-8")

    expected = ConfigLoader.load_config(str(base_path))["device"]
    exp_rec = expected["reconnect"]

    proc, actual = _read_effective_device(tmp_path, sb["env"])

    assert proc.returncode == 0, proc.stderr
    assert actual["name"] == expected["name"]
    assert actual["enabled"] == ("true" if exp_rec["enabled"] else "false")
    assert actual["interval_seconds"] == str(exp_rec["interval_seconds"])
    assert actual["probe_timeout_seconds"] == str(exp_rec["probe_timeout_seconds"])
    assert actual["connect_timeout_seconds"] == str(exp_rec["connect_timeout_seconds"])
    assert actual["verify_timeout_seconds"] == str(exp_rec["verify_timeout_seconds"])
    assert actual["failure_threshold"] == str(exp_rec["failure_threshold"])


# -- T2: fail-fast on invalid / missing config --------------------------------
@pytest.mark.parametrize(
    "bad_base",
    [
        "device: [unclosed\n",
        "logging:\n  directory: ../logs\n",
        'device:\n  platform_name: "Android"\n',
    ],
    ids=["yaml_syntax_error", "missing_device_section", "missing_device_name"],
)
def test_read_device_config_fails_fast(tmp_path: Path, bad_base: str):
    sb = _make_sandbox(tmp_path)
    (tmp_path / "config.yaml").write_text(bad_base, encoding="utf-8")

    proc, _ = _read_effective_device(tmp_path, sb["env"])

    assert proc.returncode != 0
    assert proc.stderr.strip() != ""
    assert "192.168.8.151:5555" not in proc.stdout


@pytest.mark.parametrize(
    ("key", "bad_value"),
    [
        ("interval_seconds", "0"),
        ("interval_seconds", '"abc"'),
        ("probe_timeout_seconds", "-1"),
        ("connect_timeout_seconds", "0"),
        ("verify_timeout_seconds", "1.5"),
        ("failure_threshold", "0"),
        ("failure_threshold", "true"),
    ],
    ids=[
        "interval_zero",
        "interval_non_numeric",
        "probe_negative",
        "connect_zero",
        "verify_float",
        "threshold_zero",
        "threshold_bool",
    ],
)
def test_read_device_config_rejects_invalid_reconnect_numbers(tmp_path: Path, key: str, bad_value: str):
    sb = _make_sandbox(tmp_path)
    (tmp_path / "config.yaml").write_text(
        f'device:\n  name: "192.168.8.151:5555"\n  reconnect:\n    {key}: {bad_value}\n',
        encoding="utf-8",
    )

    proc, _ = _read_effective_device(tmp_path, sb["env"])

    assert proc.returncode != 0
    assert f"invalid device.reconnect.{key}" in proc.stderr


# -- T3: repair sequence ------------------------------------------------------
def test_watchdog_repair_sequence_disconnect_connect_verify(tmp_path: Path):
    fake_adb = """#!/bin/bash
echo "adb $*" >> "$CALL_LOG"
case "$*" in
    "-s 10.0.0.2:5555 get-state")
        echo "device"
        exit 0
        ;;
    "-s 10.0.0.2:5555 shell true")
        exit 1
        ;;
    "disconnect 10.0.0.2:5555")
        exit 0
        ;;
    "connect 10.0.0.2:5555")
        exit 0
        ;;
esac
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_adb=fake_adb)
    proc = subprocess.run(
        ["bash", "-c", "source ./appium.sh && watchdog_loop 10.0.0.2:5555 0 2 2 2 2 2"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )

    assert proc.returncode == 0, proc.stderr
    calls = sb["log"].read_text(encoding="utf-8").splitlines()
    assert "adb disconnect 10.0.0.2:5555" in calls
    d_idx = calls.index("adb disconnect 10.0.0.2:5555")
    assert calls[d_idx + 1] == "adb connect 10.0.0.2:5555"
    assert calls[d_idx + 2] == "adb -s 10.0.0.2:5555 get-state"
    assert "repair start: endpoint=10.0.0.2:5555" in proc.stdout
    assert "repair ok: endpoint=10.0.0.2:5555" in proc.stdout


# -- T4: silent & zero actions when healthy -----------------------------------
def test_watchdog_is_silent_and_does_not_reconnect_when_healthy(tmp_path: Path):
    fake_adb = """#!/bin/bash
echo "adb $*" >> "$CALL_LOG"
case "$*" in
    "-s 10.0.0.2:5555 get-state")
        echo "device"
        exit 0
        ;;
    "-s 10.0.0.2:5555 shell true")
        exit 0
        ;;
esac
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_adb=fake_adb)
    proc = subprocess.run(
        ["bash", "-c", "source ./appium.sh && watchdog_loop 10.0.0.2:5555 0 2 2 2 2 3"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == ""
    calls = sb["log"].read_text(encoding="utf-8").splitlines()
    assert all("disconnect" not in c and "connect" not in c for c in calls)


# -- T5: never touch other serials or omit serial -----------------------------
def test_adb_disconnect_requires_explicit_serial_and_never_touches_other(tmp_path: Path):
    fake_adb = """#!/bin/bash
echo "adb $*" >> "$CALL_LOG"
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_adb=fake_adb)

    bare = subprocess.run(
        ["bash", "-c", "source ./appium.sh && adb_disconnect"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )
    assert bare.returncode != 0
    assert not sb["log"].exists()

    target = subprocess.run(
        ["bash", "-c", "source ./appium.sh && adb_repair 10.0.0.2:5555 offline 2 1"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )
    assert target.returncode == 1
    calls = sb["log"].read_text(encoding="utf-8").splitlines()
    disconnects = [c for c in calls if c.startswith("adb disconnect")]
    assert disconnects == ["adb disconnect 10.0.0.2:5555"]
    assert all("emulator-5554" not in c for c in calls)


# -- T6: initial connect failure does not block appium launch -----------------
def test_initial_connect_failure_does_not_block_appium_launch(tmp_path: Path):
    fake_adb = """#!/bin/bash
echo "adb $*" >> "$CALL_LOG"
if [[ "$1" == "connect" ]]; then
    exit 1
fi
echo "device"
exit 0
"""
    fake_appium = """#!/bin/bash
echo "appium $*" >> "$CALL_LOG"
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_adb=fake_adb, fake_appium=fake_appium)
    (tmp_path / "config.yaml").write_text(
        BASE_CONFIG.replace("interval_seconds: 30", "interval_seconds: 1"),
        encoding="utf-8",
    )

    proc = subprocess.run(
        ["bash", "./appium.sh"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )

    assert proc.returncode == 0, proc.stderr
    calls = sb["log"].read_text(encoding="utf-8").splitlines()
    assert "adb connect 192.168.8.151:5555" in calls
    assert any(c.startswith("appium ") for c in calls)
    assert "initial connect failed: endpoint=192.168.8.151:5555 (continuing)" in proc.stdout


# -- T7: failure threshold suppresses single transient failure ----------------
def test_watchdog_respects_failure_threshold(tmp_path: Path):
    fake_adb = """#!/bin/bash
echo "adb $*" >> "$CALL_LOG"
case "$*" in
    "-s 10.0.0.2:5555 get-state")
        echo "device"
        exit 0
        ;;
    "-s 10.0.0.2:5555 shell true")
        exit 1
        ;;
esac
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_adb=fake_adb)

    one_fail = subprocess.run(
        ["bash", "-c", "source ./appium.sh && watchdog_loop 10.0.0.2:5555 0 2 2 2 2 1"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )
    assert one_fail.returncode == 0
    calls_one = sb["log"].read_text(encoding="utf-8").splitlines()
    assert all("disconnect" not in c for c in calls_one)

    sb["log"].unlink()
    two_fail = subprocess.run(
        ["bash", "-c", "source ./appium.sh && watchdog_loop 10.0.0.2:5555 0 2 2 2 2 2"],
        cwd=str(tmp_path),
        env=sb["env"],
        capture_output=True,
        text=True,
    )
    assert two_fail.returncode == 0
    calls_two = sb["log"].read_text(encoding="utf-8").splitlines()
    assert calls_two.count("adb disconnect 10.0.0.2:5555") == 1


# -- T8: appium supervisor restarts on crash and stops on TERM ----------------
def test_appium_supervisor_restarts_after_nonzero_exit(tmp_path: Path):
    counter = tmp_path / "count.txt"
    counter.write_text("0", encoding="utf-8")
    fake_appium = f"""#!/bin/bash
n=$(( $(cat "{counter}") + 1 ))
echo "$n" > "{counter}"
echo "appium #$n $*" >> "$CALL_LOG"
if [[ "$n" -eq 1 ]]; then
    exit 1
fi
exit 0
"""
    sb = _make_sandbox(tmp_path, fake_appium=fake_appium)
    env = dict(sb["env"])
    env["APPIUM_RESTART_DELAY"] = "0"
    env["APPIUM_MAX_RESTART_DELAY"] = "0"

    proc = subprocess.run(
        ["bash", "-c", "source ./appium.sh && run_appium_supervised"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=5,
    )

    assert proc.returncode == 0, proc.stderr
    assert counter.read_text(encoding="utf-8").strip() == "2"
    assert "exit_code=1" in proc.stdout


def test_appium_supervisor_stops_on_sigterm(tmp_path: Path):
    import signal
    import time

    started = tmp_path / "started"
    counter = tmp_path / "count.txt"
    counter.write_text("0", encoding="utf-8")
    fake_appium = f"""#!/bin/bash
n=$(( $(cat "{counter}") + 1 ))
echo "$n" > "{counter}"
touch "{started}"
trap 'exit 143' TERM
sleep 30
"""
    sb = _make_sandbox(tmp_path, fake_appium=fake_appium)
    env = dict(sb["env"])
    env["APPIUM_RESTART_DELAY"] = "0"
    env["APPIUM_MAX_RESTART_DELAY"] = "0"

    proc = subprocess.Popen(
        ["bash", "-c", "source ./appium.sh && run_appium_supervised"],
        cwd=str(tmp_path),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    deadline = time.monotonic() + 5
    while not started.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert started.exists()

    import os

    os.killpg(proc.pid, signal.SIGTERM)
    stdout, _ = proc.communicate(timeout=5)
    assert proc.returncode == 143
    assert counter.read_text(encoding="utf-8").strip() == "1"
    assert "自动重启" not in stdout
