#!/usr/bin/env python3
"""Read-only DEFER marker + outage main-log error context probe."""
import re

MAIN_LOG = "/home/tony/github.com/forchain/logs/UShareIPlay.log"

PATTERNS = [
    "avatar_card", "Seat identity conflict", "ghost duplicate", "react_to_page",
    "expand_rescan_and_collapse", "AlreadyRoomAdmin", "补漏锚点未找到",
    "Swipe action rejected by driver", "运行时已暂停，中止扫描", "点击邀请按钮失败",
    "重试点击邀请按钮失败", "cannot find input box entry", "toggle_paused",
    "TogglePaused", "paused by !stop", "Opened QQ Music search page", "Gift received",
    "Enqueued thank-you", "[Appium 会话诊断]", "driver.request_timeout",
    "bounded_connection", "HTTPConnectionPool", "Read timed out", "Cannot seat",
    "failed on first attempt", "Error accompanying user", "Failed to accompany user",
    "退避后就地重找再读", "座位桌位节点持续被界面重绘", "radar_timeout_page_source.xml",
    "radio_radar_timeout", "Radar page did not become ready", "Playback started",
    "Playback failed", "Triggering timer", "No occupant for seat",
    "wait_for_element_clickable", "is already in seat", "send_playing_message",
    "react_to_page:658", "react_to_page:652", "react_to_page:584",
]

with open(MAIN_LOG, encoding="utf-8", errors="replace") as f:
    lines = f.read().splitlines()

print("=== RUN71_ACCEPT_DEFER ===")
print("main_log_lines", len(lines))
for p in PATTERNS:
    hits = [(i + 1, ln) for i, ln in enumerate(lines) if p in ln]
    last = hits[-1][1][:140] if hits else ""
    print(f"COUNT {len(hits):3d} | {p} | last: {last}")

print("--- OUTAGE_MAINLOG_CONTEXT (09:46:30 .. 09:47:05 incl continuations) ---")
start = None
for i, ln in enumerate(lines):
    m = re.match(r"^12-22 (\d\d:\d\d:\d\d)", ln)
    if m and m.group(1) >= "09:46:30":
        start = i
        break
if start is not None:
    for ln in lines[start:start + 90]:
        m = re.match(r"^12-22 (\d\d:\d\d:\d\d)", ln)
        if m and m.group(1) > "09:47:05":
            break
        print(ln[:300])
print("=== END ===")
