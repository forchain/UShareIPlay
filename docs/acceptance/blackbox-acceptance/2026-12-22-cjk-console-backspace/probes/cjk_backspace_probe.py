#!/usr/bin/env python3
"""Independent black-box PTY probe for RuntimeLoop._console_input() CJK backspace behavior.

Modes:
  --mode fixed    Drive current workspace src/ushareiplay/bootstrap/runtime_loop.py
  --mode unfixed  Load unfixed baseline from `git show <base_ref>:src/ushareiplay/bootstrap/runtime_loop.py`
                  into a temporary directory and drive that exact RuntimeLoop._console_input()

This probe is written independently from tests/test_console_input_backspace.py.
It opens a real PTY pair, clears termios.IUTF8 on the slave side so canonical tty
mode deterministically exposes single-byte erase (0x7f) on 3-byte UTF-8 CJK characters,
and verifies all three input() branches inside RuntimeLoop._console_input().
"""

from __future__ import annotations

import argparse
import json
import os
import pty
import select
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]

CHILD_SCRIPT = r"""
import inspect
import importlib.util
import json
import os
import sys
import threading
import time
from pathlib import Path

repo_root = sys.argv[1]
runtime_loop_override = sys.argv[2]
input_path = sys.argv[3]
ready_fd = int(sys.argv[4])
result_fd = int(sys.argv[5])

sys.path.insert(0, str(Path(repo_root) / "src"))

# Ensure readline is NOT pre-imported by the harness before _console_input runs.
had_readline_before = "readline" in sys.modules

if runtime_loop_override:
    spec = importlib.util.spec_from_file_location("runtime_loop_under_test", runtime_loop_override)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["runtime_loop_under_test"] = mod
    spec.loader.exec_module(mod)
    RuntimeLoop = mod.RuntimeLoop
else:
    from ushareiplay.bootstrap.runtime_loop import RuntimeLoop

from ushareiplay.core.console_log_muter import ConsoleLogMuter

muter = ConsoleLogMuter.get_instance()
muter.unmute()

loop = RuntimeLoop(
    config=object(),
    obs=object(),
    lease=object(),
    room_owner_provider=lambda: "",
)
if input_path == "console_mode_prompt":
    loop.in_console_mode = True

t = threading.Thread(target=loop._console_input, daemon=True)
t.start()

# Signal parent that _console_input thread is running.
os.write(ready_fd, b"READY\n")

# Wait for the single queued command (up to 5s).
item = None
deadline = time.monotonic() + 5.0
while time.monotonic() < deadline:
    try:
        item = loop.input_queue.get(timeout=0.05)
        break
    except Exception:
        pass

loop.is_running = False

payload = {
    "item": list(item) if item is not None else None,
    "module_file": inspect.getfile(RuntimeLoop),
    "had_readline_before": had_readline_before,
    "has_readline_after": "readline" in sys.modules,
    "is_muted_after": muter.is_muted(),
}
os.write(result_fd, (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
os._exit(0)
"""


def _disable_iutf8(fd: int) -> None:
    attrs = termios.tcgetattr(fd)
    iutf8 = getattr(termios, "IUTF8", 0)
    if iutf8:
        attrs[0] &= ~iutf8
    termios.tcsetattr(fd, termios.TCSANOW, attrs)


def _is_icanon_enabled(fd: int) -> bool:
    attrs = termios.tcgetattr(fd)
    return bool(attrs[3] & termios.ICANON)


def _wait_for_ready(ready_r: int, timeout: float = 5.0) -> None:
    buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        rem = max(0.0, deadline - time.monotonic())
        r, _, _ = select.select([ready_r], [], [], rem)
        if not r:
            continue
        chunk = os.read(ready_r, 1024)
        if not chunk:
            break
        buf += chunk
        if b"READY\n" in buf:
            return
    raise TimeoutError(f"Child did not become ready; got={buf!r}")


def _wait_for_prompt_or_raw(
    master_fd: int, slave_fd: int, prompt: bytes | None, timeout: float = 3.0
) -> bytes:
    """Wait until prompt appears (if expected) or readline turns off ICANON."""
    echo_buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        rem = min(0.05, max(0.0, deadline - time.monotonic()))
        r, _, _ = select.select([master_fd], [], [], rem)
        if r:
            try:
                chunk = os.read(master_fd, 4096)
            except OSError:
                break
            echo_buf += chunk
        if prompt is not None and prompt in echo_buf:
            return echo_buf
        if prompt is None and not _is_icanon_enabled(slave_fd):
            return echo_buf
        if prompt is None and (time.monotonic() + 2.5 < deadline):
            # Give unfixed canonical mode a brief chance before proceeding.
            continue
        if prompt is None and (deadline - time.monotonic() < 2.2):
            return echo_buf
    return echo_buf


def _read_result_while_draining_pty(
    master_fd: int, result_r: int, timeout: float = 6.0
) -> tuple[dict, bytes]:
    res_buf = b""
    echo_buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        rem = max(0.0, deadline - time.monotonic())
        r, _, _ = select.select([master_fd, result_r], [], [], rem)
        if master_fd in r:
            try:
                echo_buf += os.read(master_fd, 4096)
            except OSError:
                pass
        if result_r in r:
            chunk = os.read(result_r, 4096)
            if not chunk:
                break
            res_buf += chunk
            if b"\n" in res_buf:
                line = res_buf.split(b"\n", 1)[0]
                return json.loads(line.decode("utf-8")), echo_buf
    raise TimeoutError(f"Timed out waiting for child result; res_buf={res_buf!r} echo_buf={echo_buf!r}")


def run_case(
    input_path: str,
    case_name: str,
    raw_bytes: bytes,
    expected: str,
    runtime_loop_override: str,
) -> dict:
    master_fd, slave_fd = pty.openpty()
    ready_r, ready_w = os.pipe()
    result_r, result_w = os.pipe()
    _disable_iutf8(slave_fd)

    # Clear PYTHON* vars that could inject readline or alter encoding unexpectedly;
    # keep UTF-8 locale explicitly.
    env = os.environ.copy()
    env["LC_ALL"] = "en_US.UTF-8"
    env["LANG"] = "en_US.UTF-8"
    env["PYTHONUTF8"] = "1"
    env["TERM"] = "xterm-256color"

    def _preexec() -> None:
        os.setsid()

    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            CHILD_SCRIPT,
            str(REPO_ROOT),
            runtime_loop_override,
            input_path,
            str(ready_w),
            str(result_w),
        ],
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        pass_fds=(ready_w, result_w),
        env=env,
        preexec_fn=_preexec,
        close_fds=True,
    )
    os.close(ready_w)
    os.close(result_w)

    echo_total = b""
    try:
        _wait_for_ready(ready_r)

        if input_path == "command_prompt":
            # Let input("") start, then send bare newline to enter Command> prompt.
            echo_total += _wait_for_prompt_or_raw(master_fd, slave_fd, None, timeout=0.6)
            os.write(master_fd, b"\n")
            echo_total += _wait_for_prompt_or_raw(master_fd, slave_fd, b"Command> ", timeout=2.0)
        elif input_path == "console_mode_prompt":
            echo_total += _wait_for_prompt_or_raw(master_fd, slave_fd, b"Console> ", timeout=2.0)
        else:
            echo_total += _wait_for_prompt_or_raw(master_fd, slave_fd, None, timeout=0.6)

        os.write(master_fd, raw_bytes)
        payload, tail_echo = _read_result_while_draining_pty(master_fd, result_r)
        echo_total += tail_echo
    finally:
        for fd in (ready_r, result_r, master_fd, slave_fd):
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2.0)

    item = payload["item"]
    actual = item[0] if item else None
    source = item[1] if item else None
    has_fffd = actual is not None and "\ufffd" in actual
    exact_match = (actual == expected) and (source == "console")
    muter_ok = payload["is_muted_after"] is False
    passed = exact_match and (not has_fffd) and muter_ok

    return {
        "input_path": input_path,
        "case": case_name,
        "raw_hex": raw_bytes.hex(" "),
        "expected": expected,
        "actual": actual,
        "actual_codepoints": [f"U+{ord(c):04X}" for c in actual] if actual is not None else None,
        "source": source,
        "has_fffd": has_fffd,
        "module_file": payload["module_file"],
        "had_readline_before": payload["had_readline_before"],
        "has_readline_after": payload["has_readline_after"],
        "is_muted_after": payload["is_muted_after"],
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("fixed", "unfixed"), required=True)
    parser.add_argument("--base-ref", default="76e852c")
    args = parser.parse_args()

    tmp_dir_ctx = None
    override_path = ""
    if args.mode == "unfixed":
        tmp_dir_ctx = tempfile.TemporaryDirectory(prefix="cjk_probe_unfixed_")
        target = Path(tmp_dir_ctx.name) / "runtime_loop_unfixed.py"
        src = subprocess.check_output(
            ["git", "show", f"{args.base_ref}:src/ushareiplay/bootstrap/runtime_loop.py"],
            cwd=str(REPO_ROOT),
        )
        target.write_bytes(src)
        override_path = str(target)

    # E6 9C 9F = '期', E6 98 A8 = '昨', 0x7f = DEL/Backspace
    cases = [
        ("single_qi_bs", b"Comm\xe6\x9c\x9f\x7f\n", "Comm"),
        ("single_zuo_bs", b"Comm\xe6\x98\xa8\x7f\n", "Comm"),
        ("double_cjk_bs", b"Comm\xe6\x9c\x9f\xe6\x98\xa8\x7f\x7f\n", "Comm"),
        ("partial_4cjk_1bs", "测试中文".encode("utf-8") + b"\x7f\n", "测试中"),
        ("cmd_stop_sanity", b"!stop\n", "!stop"),
    ]
    paths = ("direct_input", "command_prompt", "console_mode_prompt")

    print(f"=== CJK BACKSPACE PTY PROBE | mode={args.mode} | base_ref={args.base_ref} ===")
    print(f"python={sys.executable}")
    results = []
    try:
        for ip in paths:
            for name, raw, exp in cases:
                r = run_case(ip, name, raw, exp, override_path)
                results.append(r)
                status = "PASS" if r["passed"] else "FAIL"
                print(
                    f"[{status}] path={r['input_path']} case={r['case']} "
                    f"actual={r['actual']!r} expected={r['expected']!r} "
                    f"fffd={r['has_fffd']} readline_before={r['had_readline_before']} "
                    f"readline_after={r['has_readline_after']} muted_after={r['is_muted_after']} "
                    f"module={r['module_file']} codepoints={r['actual_codepoints']}"
                )
    finally:
        if tmp_dir_ctx is not None:
            tmp_dir_ctx.cleanup()

    passed_cnt = sum(1 for r in results if r["passed"])
    failed_cnt = len(results) - passed_cnt
    print(f"SUMMARY mode={args.mode}: {passed_cnt}/{len(results)} passed, {failed_cnt} failed")
    return 0 if failed_cnt == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
