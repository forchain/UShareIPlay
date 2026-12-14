#!/usr/bin/env python3
"""run31 N3 black-box acceptance probe — backfill duplicate of system notices.

Independence
------------
* Does not import ``tests.*`` and does not import any developer probe.
* Uses only the public seam of ``MessageManager``:
    - ``MessageManager.dispatch_intake(lines, from_backfill=...)``
    - ``MessageManager.process_missed_messages(anchor)``
  and observes only what the ``chat`` logger (the ``chat.log`` surface) receives.
* No assertion reads private state or calls private methods; all judgements are
  made on the number of ``chat_logger.info(content)`` calls per content string.

Run (post-fix = current worktree, pre-fix = origin/main src):
    PYTHONPATH=<src> .venv/bin/python .../run31_n3_accept_probe.py
    PROBE_SOURCE_SHA=<sha> PYTHONPATH=<src> .../run31_n3_accept_probe.py

Output: one ``PASS|FAIL|<gate>|<name>: <evidence>`` line per check, then a JSON
summary. Exit code is non-zero when any check fails.

Design freeze note: this file was authored against the contract criteria
(chat.log call counts) before the implementation was inspected; the assertions
never depend on implementation internals. See execution-report.md for the
isolation disclosure.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from unittest.mock import patch

from ushareiplay.adapters.inbound.runtime import message_manager as mm_module
from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager


# ---------------------------------------------------------------------------
# Evidentiary primitives
# ---------------------------------------------------------------------------


class Recorder:
    """Minimal logger stand-in that records (level, text) tuples."""

    def __init__(self, name: str = "chat"):
        self.name = name
        self.records: list[tuple[str, str]] = []

    def _record(self, level: str, msg, *args) -> None:
        text = str(msg)
        if args:
            try:
                text = text % args
            except Exception:
                text = f"{text} {args}"
        self.records.append((level, text))

    def debug(self, msg, *args):
        self._record("debug", msg, *args)

    def info(self, msg, *args):
        self._record("info", msg, *args)

    def warning(self, msg, *args):
        self._record("warning", msg, *args)

    def error(self, msg, *args):
        self._record("error", msg, *args)

    def critical(self, msg, *args):
        self._record("critical", msg, *args)

    def count(self, text: str, level: str | None = None) -> int:
        return sum(
            1
            for lvl, msg in self.records
            if msg == text and (level is None or lvl == level)
        )


CHECKS: list[dict] = []


def check(gate: str, name: str, passed: bool, evidence: str) -> None:
    CHECKS.append({"gate": gate, "name": name, "passed": bool(passed), "evidence": evidence})
    print(f"{'PASS' if passed else 'FAIL'}|{gate}|{name}: {evidence}")


# ---------------------------------------------------------------------------
# Fake handler / queue wiring (all replacements defined here)
# ---------------------------------------------------------------------------


class FakeKeyActions:
    def switch_to_app(self) -> bool:
        return True


class FakeGesture:
    """Returns a fixed history list from the scroll seam used by the scan."""

    def __init__(self, history=None):
        self.history = list(history or [])

    def scroll_container_until_element(self, *args, **kwargs):
        return ("found-anchor-key", object(), list(self.history))


class FakeHandler:
    def __init__(self, history=None):
        self.config = None
        self.logger = Recorder("handler")
        self.key_actions = FakeKeyActions()
        self.gesture_handler = FakeGesture(history)
        self.sent: list[str] = []

    def send_message(self, text):
        self.sent.append(text)


class FakeQueue:
    def __init__(self):
        self.messages: list = []

    async def put_message(self, message):
        self.messages.append(message)


class Rig:
    def __init__(self, history=None):
        self.chat = Recorder("chat")
        self.handler = FakeHandler(history)
        self.queue = FakeQueue()
        self.mgr = MessageManager(
            handler=self.handler,
            presence=None,
            message_queue=self.queue,
            command_manager=None,
            users=None,
            chat_logger_factory=lambda config: self.chat,
        )
        # The manager's own chat.log handle is our recorder.
        assert self.mgr.chat_logger is self.chat


# ---------------------------------------------------------------------------
# Observable chat-line shapes (from issue #583)
# ---------------------------------------------------------------------------

# Unwrapped system notice: no `souler[...]说：` sender wrapper.
SYS = "【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>"
SYS_B = "【心动糖果铺】恭喜「多拉 温」获得73931soul币，速去沾沾喜气>>"
# Wrapped real user utterance.
USER = "souler[Joyer]说：在"


class Clock:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


# ---------------------------------------------------------------------------
# AC-1: realtime dispatched line, then backfill dispatches the same line
# ---------------------------------------------------------------------------


async def gate_ac1() -> None:
    rig = Rig()
    await rig.mgr.dispatch_intake([SYS], from_backfill=False)
    after_live = rig.chat.count(SYS)
    await rig.mgr.dispatch_intake([SYS], from_backfill=True)
    after_backfill = rig.chat.count(SYS)
    check(
        "AC-1",
        "realtime-then-backfill same unwrapped system notice",
        after_live == 1 and after_backfill == 1,
        f"chat_log after_live={after_live} after_backfill={after_backfill} (expect 1/1)",
    )

    # Second announcement string, same cross-path shape (strengthens AC-1).
    rig_b = Rig()
    await rig_b.mgr.dispatch_intake([SYS_B], from_backfill=False)
    await rig_b.mgr.dispatch_intake([SYS_B], from_backfill=True)
    n_b = rig_b.chat.count(SYS_B)
    check(
        "AC-1",
        "realtime-then-backfill second unwrapped notice (sample B)",
        n_b == 1,
        f"chat_log={n_b} (expect 1)",
    )


# ---------------------------------------------------------------------------
# AC-2: one backfill batch carrying two identical unwrapped system notices
# ---------------------------------------------------------------------------


async def gate_ac2() -> None:
    rig = Rig()
    await rig.mgr.dispatch_intake([SYS, SYS], from_backfill=True)
    n = rig.chat.count(SYS)
    check(
        "AC-2",
        "backfill single batch duplicate unwrapped system notice",
        n == 1,
        f"chat_log={n} (expect 1)",
    )


# ---------------------------------------------------------------------------
# AC-3: one backfill batch with two identical wrapped user utterances
# ---------------------------------------------------------------------------


async def gate_ac3() -> None:
    rig = Rig()
    await rig.mgr.dispatch_intake([USER, USER], from_backfill=True)
    n = rig.chat.count(USER)
    check(
        "AC-3",
        "backfill single batch two identical wrapped user lines",
        n == 2,
        f"chat_log={n} (expect 2)",
    )


# ---------------------------------------------------------------------------
# AC-4: realtime path existing echo behaviour unchanged
# ---------------------------------------------------------------------------


async def gate_ac4() -> None:
    rig = Rig()
    await rig.mgr.dispatch_intake([SYS, SYS], from_backfill=False)
    n_sys = rig.chat.count(SYS)
    check(
        "AC-4",
        "realtime same-batch duplicate unwrapped system notice still 1",
        n_sys == 1,
        f"chat_log={n_sys} (expect 1)",
    )

    rig2 = Rig()
    await rig2.mgr.dispatch_intake([USER, USER], from_backfill=False)
    n_user = rig2.chat.count(USER)
    check(
        "AC-4",
        "realtime two identical wrapped user lines still 2",
        n_user == 2,
        f"chat_log={n_user} (expect 2)",
    )


# ---------------------------------------------------------------------------
# AC-5: cross-round ledger semantics unchanged
# ---------------------------------------------------------------------------


async def gate_ac5() -> None:
    # AC-5a — a backfill-dispatched line is not re-dispatched by a later scan round.
    rig = Rig()
    await rig.mgr.dispatch_intake([SYS], from_backfill=True)
    rig.handler.gesture_handler.history = [SYS]
    await rig.mgr.process_missed_messages(anchor="anchor-round2")
    n = rig.chat.count(SYS)
    check(
        "AC-5a",
        "backfill cross-round does not re-dispatch an already-dispatched line",
        n == 1,
        f"chat_log={n} (expect 1)",
    )

    # AC-5b — ledger key is the text with the quoted segment stripped, so a
    # realtime line carrying a quote and the screen-only body collide.
    rig = Rig()
    quoted = "souler[Joyer]说：「旧消息」 新正文"
    body_only = "souler[Joyer]说：新正文"
    await rig.mgr.dispatch_intake([quoted], from_backfill=False)
    quoted_logged = rig.chat.count(quoted)
    rig.handler.gesture_handler.history = [body_only]
    await rig.mgr.process_missed_messages(anchor="anchor-quote")
    body_logged = rig.chat.count(body_only)
    check(
        "AC-5b",
        "ledger key strips quoted segment (quoted realtime line == body-only scan line)",
        quoted_logged == 1 and body_logged == 0,
        f"chat_log quoted={quoted_logged} body_only={body_logged} (expect 1/0)",
    )

    # AC-5c — ledger TTL is still 600s: within TTL a scan skips the line; past
    # TTL the line becomes eligible again.
    clock = Clock(1000.0)
    with patch("time.monotonic", clock):
        rig = Rig()
        await rig.mgr.dispatch_intake([SYS], from_backfill=False)
        rig.handler.gesture_handler.history = [SYS]
        await rig.mgr.process_missed_messages(anchor="ttl-1")
        within_ttl = rig.chat.count(SYS)
        clock.t += 601.0
        rig.handler.gesture_handler.history = [SYS]
        await rig.mgr.process_missed_messages(anchor="ttl-2")
        past_ttl = rig.chat.count(SYS)
    check(
        "AC-5c",
        "ledger TTL still 600s (skip within, eligible after)",
        within_ttl == 1 and past_ttl == 2,
        f"chat_log within_ttl={within_ttl} past_ttl={past_ttl} (expect 1/2)",
    )

    # AC-5d — ledger capacity is still 200: after >200 distinct dispatches the
    # oldest entry is evicted and a scan re-dispatches it.
    clock2 = Clock(2000.0)
    with patch("time.monotonic", clock2):
        rig = Rig()
        lines = [f"系统通告 第{i}号 已处理" for i in range(201)]
        for line in lines:
            await rig.mgr.dispatch_intake([line], from_backfill=False)
        rig.handler.gesture_handler.history = [lines[0]]
        await rig.mgr.process_missed_messages(anchor="cap-anchor")
        n = rig.chat.count(lines[0])
    check(
        "AC-5d",
        "ledger capacity still 200 (oldest evicted, scan re-dispatches)",
        n == 2,
        f"chat_log line0={n} (expect 2: once realtime, once after eviction)",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


async def main() -> int:
    print(f"probe_source_sha={os.environ.get('PROBE_SOURCE_SHA', '?')}")
    print(f"probe_worktree={os.getcwd()}")
    print(f"message_manager={mm_module.__file__}")
    print(f"sys_path_0={sys.path[0] if sys.path else ''}")

    await gate_ac1()
    await gate_ac2()
    await gate_ac3()
    await gate_ac4()
    await gate_ac5()

    failed = [c for c in CHECKS if not c["passed"]]
    print("---")
    print(
        json.dumps(
            {
                "total": len(CHECKS),
                "passed": len(CHECKS) - len(failed),
                "failed": len(failed),
                "failed_ids": sorted({c["gate"] for c in failed}),
            },
            ensure_ascii=False,
        )
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
