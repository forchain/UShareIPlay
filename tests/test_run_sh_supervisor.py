"""Behavioural tests for run.sh's ``run_supervised`` auto-restart loop."""

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_SH_SOURCE = REPO_ROOT / "run.sh"

pytestmark = [
    pytest.mark.skipif(sys.platform.startswith("win"), reason="POSIX-only shell script"),
]


def _make_fake_uv(tmp_path: Path, body: str) -> tuple[Path, Path]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    counter = tmp_path / "count.txt"
    counter.write_text("0", encoding="utf-8")
    uv = bin_dir / "uv"
    uv.write_text(
        f"""#!/usr/bin/env bash
set -euo pipefail
COUNT_FILE="{counter}"
n=$(( $(cat "$COUNT_FILE") + 1 ))
echo "$n" > "$COUNT_FILE"
{body}
""",
        encoding="utf-8",
    )
    uv.chmod(0o755)
    return bin_dir, counter


def _run_supervised(tmp_path: Path, bin_dir: Path, extra_env: dict | None = None, timeout: float = 10.0):
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    env["USHAREIPLAY_RESTART_DELAY"] = "0"
    env["USHAREIPLAY_MAX_RESTART_DELAY"] = "0"
    env["USHAREIPLAY_HEALTHY_UPTIME"] = "60"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["bash", "-c", f'source "{RUN_SH_SOURCE}" && run_supervised'],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def test_restarts_after_sigsegv_until_clean_exit(tmp_path: Path):
    bin_dir, counter = _make_fake_uv(
        tmp_path,
        """
if [[ "$n" -eq 1 ]]; then
  exit 139
fi
exit 0
""",
    )
    res = _run_supervised(tmp_path, bin_dir)
    assert res.returncode == 0
    assert counter.read_text(encoding="utf-8").strip() == "2"
    assert "exit_code=139" in res.stdout


def test_stops_immediately_on_clean_user_exit_0(tmp_path: Path):
    bin_dir, counter = _make_fake_uv(tmp_path, "exit 0")
    res = _run_supervised(tmp_path, bin_dir)
    assert res.returncode == 0
    assert counter.read_text(encoding="utf-8").strip() == "1"
    assert "自动重启" not in res.stdout


def test_stops_immediately_on_config_error_exit_2(tmp_path: Path):
    bin_dir, counter = _make_fake_uv(tmp_path, "exit 2")
    res = _run_supervised(tmp_path, bin_dir)
    assert res.returncode == 2
    assert counter.read_text(encoding="utf-8").strip() == "1"
    assert "自动重启" not in res.stdout


def test_stops_cleanly_on_sigterm(tmp_path: Path):
    started = tmp_path / "started"
    bin_dir, counter = _make_fake_uv(
        tmp_path,
        f"""
touch "{started}"
trap 'exit 143' TERM
sleep 30
""",
    )
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    env["USHAREIPLAY_RESTART_DELAY"] = "0"
    env["USHAREIPLAY_MAX_RESTART_DELAY"] = "0"
    proc = subprocess.Popen(
        ["bash", "-c", f'source "{RUN_SH_SOURCE}" && run_supervised'],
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

    os.killpg(proc.pid, signal.SIGTERM)
    stdout, _ = proc.communicate(timeout=5)
    assert proc.returncode == 143
    assert counter.read_text(encoding="utf-8").strip() == "1"
    assert "自动重启" not in stdout


def test_sigint_reaches_child_and_exit_0_stops_supervisor(tmp_path: Path):
    """Non-empty INT trap in run.sh must NOT mask SIGINT as SIG_IGN in Python child."""
    started = tmp_path / "started"
    bin_dir, counter = _make_fake_uv(
        tmp_path,
        f"""
exec python3 -c '
import pathlib, signal, time
pathlib.Path("{started}").write_text("ready")
try:
    time.sleep(30)
except KeyboardInterrupt:
    raise SystemExit(0)
'
""",
    )
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    env["USHAREIPLAY_RESTART_DELAY"] = "0"
    env["USHAREIPLAY_MAX_RESTART_DELAY"] = "0"
    proc = subprocess.Popen(
        ["bash", "-c", f'source "{RUN_SH_SOURCE}" && run_supervised'],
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

    os.killpg(proc.pid, signal.SIGINT)
    stdout, _ = proc.communicate(timeout=5)
    assert proc.returncode == 0
    assert counter.read_text(encoding="utf-8").strip() == "1"
    assert "自动重启" not in stdout
