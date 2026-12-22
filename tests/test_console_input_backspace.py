"""Regression tests for issue #618: CJK backspace in console input.

Runs RuntimeLoop._console_input() inside a fresh subprocess attached to a real
PTY so CPython's input() exercises the actual readline vs PyOS_StdioReadline
code path without inheriting any parent-process readline import.
"""

from __future__ import annotations

import json
import os
import queue
import select
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ushareiplay.bootstrap.runtime_loop import RuntimeLoop

if sys.platform != "win32":
    import pty
    import termios

SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")


def _read_until(fd: int, marker: bytes, timeout: float = 5.0) -> bytes:
    buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        ready, _, _ = select.select([fd], [], [], min(0.05, max(0.01, remaining)))
        if not ready:
            continue
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        buf += chunk
        if marker in buf:
            break
    return buf


def _read_pipe_while_draining_pty(
    pipe_fd: int, pty_fd: int, marker: bytes, timeout: float = 5.0
) -> bytes:
    """Read from pipe_fd until marker while draining pty_fd so TCSADRAIN never blocks."""
    buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        ready, _, _ = select.select(
            [pipe_fd, pty_fd], [], [], min(0.05, max(0.01, remaining))
        )
        if pty_fd in ready:
            try:
                os.read(pty_fd, 4096)
            except OSError:
                pass
        if pipe_fd in ready:
            try:
                chunk = os.read(pipe_fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            buf += chunk
            if marker in buf:
                break
    return buf


def _wait_for_raw_mode_if_readline(fd: int, timeout: float = 0.25) -> None:
    """Wait until readline clears ICANON on the PTY (or timeout in non-readline mode)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        lflag = termios.tcgetattr(fd)[3]
        if not (lflag & termios.ICANON):
            return
        time.sleep(0.01)


def _utf8_env() -> dict[str, str]:
    env = dict(os.environ)
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{SRC_DIR}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else SRC_DIR
    )
    lang = env.get("LC_ALL") or env.get("LANG") or ""
    if "utf-8" not in lang.lower() and "utf8" not in lang.lower():
        env["LC_ALL"] = "en_US.UTF-8"
        env["LANG"] = "en_US.UTF-8"
    env["PYTHONUTF8"] = "1"
    env["TERM"] = "xterm-256color"
    return env


def _run_console_input_in_pty(
    *,
    in_console_mode: bool,
    enter_command_prompt: bool,
    payload: bytes,
) -> dict:
    """Run RuntimeLoop._console_input() in a clean child process on a real PTY."""
    master_fd, slave_fd = pty.openpty()
    try:
        # Disable kernel IUTF8 so canonical mode exhibits the 1-byte ERASE bug
        # consistently across macOS and Linux; readline switches to raw mode
        # and handles UTF-8 backspace at the character level regardless.
        attrs = termios.tcgetattr(slave_fd)
        if hasattr(termios, "IUTF8"):
            attrs[0] &= ~termios.IUTF8
            termios.tcsetattr(slave_fd, termios.TCSANOW, attrs)

        r_pipe, w_pipe = os.pipe()
        child_script = f"""
import json, os, queue, sys
from unittest.mock import MagicMock
from ushareiplay.bootstrap.runtime_loop import RuntimeLoop
from ushareiplay.core.console_log_muter import ConsoleLogMuter

loop = RuntimeLoop.__new__(RuntimeLoop)
loop.runtime_input = None
loop.loop = None
loop.is_running = True
loop.in_console_mode = {in_console_mode!r}
loop.input_queue = queue.Queue()
loop.logger = MagicMock()

orig_put = loop.input_queue.put
def stop_after_one(item):
    orig_put(item)
    loop.is_running = False
loop.input_queue.put = stop_after_one

os.write({w_pipe}, b"READY\\n")
loop._console_input()

items = []
while not loop.input_queue.empty():
    items.append(loop.input_queue.get())

result = {{
    "items": items,
    "readline_loaded": "readline" in sys.modules,
    "muted_after": ConsoleLogMuter.get_instance().is_muted(),
}}
os.write({w_pipe}, (json.dumps(result) + "\\n").encode("utf-8"))
os.close({w_pipe})
"""
        proc = subprocess.Popen(
            [sys.executable, "-c", child_script],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            pass_fds=(w_pipe,),
            close_fds=True,
            env=_utf8_env(),
            start_new_session=True,
        )
        os.close(slave_fd)
        slave_fd = -1
        os.close(w_pipe)
        w_pipe = -1

        try:
            ready = _read_until(r_pipe, b"READY\n", timeout=5.0)
            assert b"READY\n" in ready, f"child did not signal readiness: {ready!r}"

            if in_console_mode:
                prompt_out = _read_until(master_fd, b"Console> ", timeout=5.0)
                assert b"Console> " in prompt_out, f"missing Console> prompt: {prompt_out!r}"
            elif enter_command_prompt:
                _wait_for_raw_mode_if_readline(master_fd)
                os.write(master_fd, b"\n")
                prompt_out = _read_until(master_fd, b"Command> ", timeout=5.0)
                assert b"Command> " in prompt_out, f"missing Command> prompt: {prompt_out!r}"
            else:
                _wait_for_raw_mode_if_readline(master_fd)

            os.write(master_fd, payload)

            raw_result = _read_pipe_while_draining_pty(
                r_pipe, master_fd, b"\n", timeout=5.0
            )
            proc.wait(timeout=5.0)
            assert proc.returncode == 0, f"child exited with {proc.returncode}"
            return json.loads(raw_result.decode("utf-8").strip())
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=2.0)
            os.close(r_pipe)
    finally:
        if slave_fd >= 0:
            os.close(slave_fd)
        os.close(master_fd)


@pytest.mark.skipif(sys.platform == "win32", reason="PTY and readline are Unix-only")
@pytest.mark.parametrize(
    ("in_console_mode", "enter_command_prompt", "typed_text", "expected"),
    [
        (False, True, "Comm期\x7f\n", "Comm"),
        (False, False, "!点歌晴\x7f天\n", "!点歌天"),
        (True, False, "测试中\x7f\n", "测试"),
    ],
    ids=["command_prompt", "direct_input", "console_mode_prompt"],
)
def test_console_input_cjk_backspace_deletes_whole_character_in_pty(
    in_console_mode: bool,
    enter_command_prompt: bool,
    typed_text: str,
    expected: str,
):
    result = _run_console_input_in_pty(
        in_console_mode=in_console_mode,
        enter_command_prompt=enter_command_prompt,
        payload=typed_text.encode("utf-8"),
    )

    assert result["items"] == [[expected, "console"]]
    received = result["items"][0][0]
    assert "\ufffd" not in received
    assert result["muted_after"] is False


def test_console_input_survives_missing_readline_module(monkeypatch):
    """If readline is unavailable (e.g. Windows), _console_input keeps fallback behavior."""
    monkeypatch.setitem(sys.modules, "readline", None)

    controller = RuntimeLoop.__new__(RuntimeLoop)
    controller.runtime_input = None
    controller.loop = None
    controller.is_running = True
    controller.in_console_mode = False
    controller.input_queue = queue.Queue()
    controller.logger = MagicMock()

    inputs = iter(["!status"])

    def fake_input(prompt=""):
        try:
            return next(inputs)
        except StopIteration:
            controller.is_running = False
            return ""

    monkeypatch.setattr("builtins.input", fake_input)

    controller._console_input()

    queued = []
    while not controller.input_queue.empty():
        queued.append(controller.input_queue.get())
    assert queued == [("!status", "console")]
