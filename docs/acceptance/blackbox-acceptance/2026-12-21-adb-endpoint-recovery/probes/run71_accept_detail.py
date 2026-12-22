#!/usr/bin/env python3
"""Read-only detail probe: outage-window events and main-log lines."""
import json
import os
import re

ROOT = "/home/tony/github.com/forchain/UShareIPlay"
MAIN_LOG = "/home/tony/github.com/forchain/logs/UShareIPlay.log"
RUN = "20261222-002012-de498bfc"
EV = os.path.join(ROOT, "artifacts", RUN, "events.jsonl")
T_LO, T_HI = "2026-12-22T09:45:30", "2026-12-22T09:49:30"

print("=== RUN71_ACCEPT_DETAIL ===")
ready = []
interesting = []
with open(EV, encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line or '"2026-12-22T09:4' not in line:
            continue
        try:
            j = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        ts = j.get("ts", "")
        if not (T_LO <= ts <= T_HI):
            continue
        ev = j.get("event", "")
        if ev in ("state.ready", "state.snapshot"):
            ready.append((ts, ev))
        elif ev.startswith("driver.") or ev.startswith("recovery.") or "artifact" in ev or ev in ("state.snapshot.error", "command.result"):
            ctx = j.get("ctx") or {}
            brief = {k: ctx[k] for k in ("trigger_method", "op", "duration_ms", "blocked_s", "retry", "method", "elapsed_s", "error") if k in ctx}
            if "error" in brief:
                brief["error"] = str(brief["error"])[:120]
            interesting.append((ts, j.get("level"), ev, brief))

print("MINI_WINDOW 09:45:30..09:49:30:")
print("  state.ready count:", sum(1 for _, e in ready if e == "state.ready"))
print("  state.snapshot count:", sum(1 for _, e in ready if e == "state.snapshot"))
# largest gap in this window
rr = [t for t, e in ready if e == "state.ready"]
import datetime

def to_epoch(s):
    return datetime.datetime.fromisoformat(s).timestamp()

gaps = []
for a, b in zip(rr, rr[1:]):
    gaps.append((to_epoch(b) - to_epoch(a), a, b))
gaps.sort(reverse=True)
print("  state.ready top gaps:")
for g, a, b in gaps[:4]:
    print(f"    gap={g:.2f}s {a} -> {b}")
print("  interesting events:")
for ts, lv, ev, brief in interesting:
    print("   ", json.dumps([ts, lv, ev, brief], ensure_ascii=False)[:360])

print("MAIN_LOG 09:46:30..09:47:12:")
pat = re.compile(r"^12-22 09:4[67]:\d\d")
with open(MAIN_LOG, encoding="utf-8", errors="replace") as f:
    for ln in f:
        ln = ln.rstrip("\n")
        if pat.match(ln):
            t = ln[6:14]
            if "09:46:28" <= t <= "09:47:12":
                print(ln[:260])
print("=== END ===")
