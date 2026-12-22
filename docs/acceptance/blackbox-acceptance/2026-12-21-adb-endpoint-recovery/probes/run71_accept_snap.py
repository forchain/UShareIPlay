#!/usr/bin/env python3
"""run71 black-box acceptance snapshot probe (remote, read-only).

Prints a compact baseline snapshot of the deployed UShareIPlay host for issue
#615 §6.1/#6.2 acceptance. Only reads git status, config files, process table,
Appium /status, adb devices/probes, the current main log, the latest run's
events.jsonl/status.json, and chat.log summary. No writes, no side effects.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = "/home/tony/github.com/forchain/UShareIPlay"
LOGS = "/home/tony/github.com/forchain/logs"
MAIN_LOG = os.path.join(LOGS, "UShareIPlay.log")
CHAT_LOG = os.path.join(LOGS, "chat.log")
SERIAL = "goldens-galaxy-note9.tail70818.ts.net:5555"
EMU = "emulator-5554"

MAIN_MARKERS = [
    "adb-watchdog", "repair start", "repair ok", "repair failed", "probe failed",
    "adb_repair", "driver.request_timeout", "driver.reinit", "recovery.",
    "Application stopped", "logger 设置完成", "Loaded 33 timers",
    "Timer manager started", "state.ready", "Cannot seat", "failed on first attempt",
    "Error accompanying user", "Failed to accompany user", "退避后就地重找再读",
    "座位桌位节点持续被界面重绘", "radar_timeout_page_source.xml",
    "radio_radar_timeout", "Radar page did not become ready", "Playback started",
    "Playback failed", "No occupant for seat", "TogglePaused", "toggle_paused",
    "paused by !stop", "Traceback (most recent call last)", "bounded_connection",
    "HTTPConnectionPool", "Read timed out", "SessionNotCreatedException",
    "Unable to create a new session", "HTTP 500",
]

RARE_EVENTS = {
    "driver.init.start", "driver.init.ok", "driver.reinit.start", "driver.reinit.ok",
    "driver.reinit.error", "driver.request_timeout", "recovery.reinitialized",
    "recovery.failed", "recovery.retry", "recovery.retry_failed", "recovery.no_retry",
    "artifact.page_source", "state.snapshot.error", "agent.inject.error",
    "command.result", "queue.timeout", "timer.error", "app.start", "app.stop",
}


def sh(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:  # noqa: BLE001 - probe must surface failures, not crash
        return -1, "", f"{type(e).__name__}: {e}"


def hdr(name):
    print(f"--- {name} ---")


def sha256_16(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def read_lines(path, start, end):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    return "".join(lines[start - 1:end]).rstrip("\n")


def effective_device_name():
    try:
        import yaml
    except Exception as e:  # noqa: BLE001
        return f"YAML_IMPORT_ERR:{type(e).__name__}"
    try:
        def load(p):
            with open(p, encoding="utf-8") as f:
                return yaml.safe_load(f) or {}

        base = load(os.path.join(ROOT, "config.yaml"))
        local = load(os.path.join(ROOT, "config.local.yaml"))

        def merge(a, b):
            out = dict(a)
            for k, v in (b or {}).items():
                out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
            return out

        cfg = merge(base, local)
        return (cfg.get("device") or {}).get("name")
    except Exception as e:  # noqa: BLE001
        return f"ERR:{type(e).__name__}:{e}"


print("=== RUN71_ACCEPT_SNAPSHOT_V1 ===")
now = datetime.datetime.now().astimezone()
print("TS_START:", now.strftime("%Y-%m-%d %H:%M:%S %Z"), "EPOCH:", f"{time.time():.3f}", "HOST:", os.uname().nodename)

hdr("GIT")
print("HEAD:", sh(f"cd {ROOT} && git rev-parse HEAD")[1])
print("BRANCH:", sh(f"cd {ROOT} && git branch --show-current")[1])
print("TAG_AT_HEAD:", repr(sh(f"cd {ROOT} && git tag --points-at HEAD")[1]))
print("ORIGIN_MAIN:", sh(f"cd {ROOT} && git rev-parse origin/main")[1])
rc, out, _ = sh(f"cd {ROOT} && git status --short")
print("GIT_STATUS_RC:", rc)
print(out or "(empty)")

hdr("CONFIG")
print("config.local.yaml:41-44:")
print(read_lines(os.path.join(ROOT, "config.local.yaml"), 41, 44))
print("config.yaml:726-745:")
print(read_lines(os.path.join(ROOT, "config.yaml"), 726, 745))
print("EFFECTIVE_DEVICE_NAME:", effective_device_name())
print("APPIUM_SH_SHA256_16:", sha256_16(os.path.join(ROOT, "appium.sh")))
print("config.local.yaml_STAT:", os.path.getsize(os.path.join(ROOT, "config.local.yaml")), "bytes",
      "mtime", datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(ROOT, "config.local.yaml"))).strftime("%Y-%m-%d %H:%M:%S"))
print("room_state.json_STAT:", os.path.getsize(os.path.join(ROOT, "data", "room_state.json")), "bytes",
      "sha256_16", sha256_16(os.path.join(ROOT, "data", "room_state.json")),
      "content", open(os.path.join(ROOT, "data", "room_state.json"), encoding="utf-8").read().strip()[:120])

hdr("PROCESSES")
rc, ps_out, _ = sh("ps -eo pid,ppid,lstart,args --no-headers", timeout=10)
pats = ["bash ./run.sh", "uv run ushareiplay", "ushareiplay", "appium.sh", "node /usr/local/bin/appium",
        "sleep 30", "adb -P", "logcat", "uiautomator2"]
for line in ps_out.splitlines():
    if any(p in line for p in pats) and "run71_accept" not in line and "grep" not in line:
        print(line.rstrip())

hdr("APPIUM_STATUS")
try:
    with urllib.request.urlopen("http://127.0.0.1:4723/status", timeout=5) as r:
        body = r.read().decode("utf-8", "replace")
        print("HTTP:", r.status)
        print("BODY:", body[:260])
except Exception as e:  # noqa: BLE001
    print("ERR:", repr(e))

hdr("ADB")
rc, adb_out, adb_err = sh("timeout 10 adb devices -l", 15)
print("ADB_DEVICES_RC:", rc)
print(adb_out)
if adb_err:
    print("ADB_ERR:", adb_err[:200])
serials = [ln.split()[0] for ln in adb_out.splitlines()[1:] if ln.strip() and not ln.startswith("*")]
print("ADB_SERIALS:", serials)
for s in (EMU, SERIAL):
    rc, o, e = sh(f"timeout 10 adb -s {s} get-state", 12)
    print(f"GET_STATE[{s}]: rc={rc} out={o!r} err={e[:80]!r}")
    t0 = time.monotonic()
    rc, o, e = sh(f"timeout 10 adb -s {s} shell echo ok", 12)
    print(f"PROBE[{s}]: rc={rc} ms={(time.monotonic() - t0) * 1000:.0f} out={o!r} err={e[:80]!r}")

hdr("MAIN_LOG")
try:
    st = os.stat(MAIN_LOG)
    with open(MAIN_LOG, encoding="utf-8", errors="replace") as f:
        data = f.read()
    lines = data.splitlines()
    levels = {}
    first = last = None
    for ln in lines:
        m = re.match(r"^(\d\d-\d\d \d\d:\d\d:\d\d) \[(\w+)\]", ln)
        if m:
            first = first or m.group(1)
            last = m.group(1)
            lv = m.group(2)
        else:
            lv = "NONE"
        levels[lv] = levels.get(lv, 0) + 1
    print("MAIN_LOG_STAT: lines=%d bytes=%d mtime=%s first=%s last=%s" % (
        len(lines), st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"), first, last))
    print("MAIN_LOG_LEVELS:", json.dumps(levels, sort_keys=True))
    print("MAIN_LOG_TRACEBACK_LINES:", sum(1 for ln in lines if "Traceback (most recent call last)" in ln))
    print("MAIN_LOG_MARKERS:", json.dumps({m: sum(1 for ln in lines if m in ln) for m in MAIN_MARKERS}, ensure_ascii=False, sort_keys=True))
    we = [ln for ln in lines if re.match(r"^\d\d-\d\d \d\d:\d\d:\d\d \[[WE]\]", ln)]
    print("W/E_LINES_TOTAL:", len(we))
    for ln in we[-12:]:
        print("WE:", ln[:220])
except Exception as e:  # noqa: BLE001
    print("MAIN_LOG_ERR:", repr(e))

hdr("EVENTS")
try:
    arts = os.path.join(ROOT, "artifacts")
    dirs = sorted(d.name for d in os.scandir(arts) if d.is_dir() and re.match(r"^20\d{6}-", d.name))
    latest = dirs[-1] if dirs else None
    print("LATEST_RUN_DIR:", latest)
    run_dir = os.path.join(arts, latest)
    print("RUN_DIR_FILES:", sorted(os.listdir(run_dir)))
    ev_path = os.path.join(run_dir, "events.jsonl")
    st = os.stat(ev_path)
    levels = {}
    counts = {}
    n = 0
    first_ts = last_ts = None
    prev_ready = None
    max_gap = 0.0
    g30 = g90 = g300 = 0
    ready_n = 0
    screen_n = screen_true = 0
    non_info = []
    rare = []
    with open(ev_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            n += 1
            try:
                j = json.loads(line)
            except Exception:  # noqa: BLE001
                levels["PARSE"] = levels.get("PARSE", 0) + 1
                continue
            lv = j.get("level", "?")
            levels[lv] = levels.get(lv, 0) + 1
            ev = j.get("event", "?")
            counts[ev] = counts.get(ev, 0) + 1
            ts = j.get("ts")
            if ts:
                if first_ts is None:
                    first_ts = ts
                last_ts = ts
            if ev == "state.ready":
                ready_n += 1
                try:
                    t = datetime.datetime.fromisoformat(ts).timestamp()
                    if prev_ready is not None:
                        g = t - prev_ready
                        if g > max_gap:
                            max_gap = g
                        if g > 30:
                            g30 += 1
                        if g > 90:
                            g90 += 1
                        if g > 300:
                            g300 += 1
                    prev_ready = t
                except Exception:  # noqa: BLE001
                    pass
            elif ev == "message.dispatch.screen":
                screen_n += 1
                if (j.get("ctx") or {}).get("sent") is True:
                    screen_true += 1
            if lv not in ("INFO", "DEBUG") and len(non_info) < 25:
                non_info.append((ts, lv, ev))
            if ev in RARE_EVENTS and len(rare) < 90:
                ctx = j.get("ctx") or {}
                brief = {k: ctx[k] for k in ("trigger_method", "op", "duration_ms", "blocked_s", "error",
                                             "retry", "reason", "path", "success", "command", "method")
                         if k in ctx}
                rare.append((ts, lv, ev, brief))
    print("EVENTS_STAT: lines=%d bytes=%d mtime=%s first=%s last=%s" % (
        n, st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"), first_ts, last_ts))
    print("EVENT_LEVELS:", json.dumps(levels, sort_keys=True))
    print("EVENT_COUNTS:", json.dumps(counts, ensure_ascii=False, sort_keys=True))
    print("STATE_READY: n=%d max_gap_s=%.2f gt30=%d gt90=%d gt300=%d last_ts=%s" % (
        ready_n, max_gap, g30, g90, g300, last_ts))
    print("DISPATCH_SCREEN: n=%d sent_true=%d" % (screen_n, screen_true))
    print("NON_INFO_EVENTS(n<=25):", json.dumps(non_info, ensure_ascii=False))
    print("RARE_EVENTS(n<=90):")
    for item in rare:
        print("  ", json.dumps(item, ensure_ascii=False)[:300])
    print("STATUS_JSON:")
    print(open(os.path.join(run_dir, "status.json"), encoding="utf-8").read())
except Exception as e:  # noqa: BLE001
    print("EVENTS_ERR:", repr(e))

hdr("CHAT_LOG")
try:
    st = os.stat(CHAT_LOG)
    with open(CHAT_LOG, encoding="utf-8", errors="replace") as f:
        chat_lines = f.read().splitlines()
    print("CHAT_LOG_STAT: lines=%d bytes=%d mtime=%s" % (
        len(chat_lines), st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")))
    print("CHAT_LOG_LAST:", (chat_lines[-1][:200] if chat_lines else ""))
except Exception as e:  # noqa: BLE001
    print("CHAT_LOG_ERR:", repr(e))

hdr("END")
now = datetime.datetime.now().astimezone()
print("TS_END:", now.strftime("%Y-%m-%d %H:%M:%S %Z"), "EPOCH:", f"{time.time():.3f}")
print("=== RUN71_ACCEPT_SNAPSHOT_END ===")
sys.exit(0)
