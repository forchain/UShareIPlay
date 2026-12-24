# Testing Checklist — run75 Patrol Fix (PR #624)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run75-patrol-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/
- source_contract: acceptance-contract.md

## Rules
- Testing uses only approved public surfaces, offline differential probes, and read-only remote checks.
- Every test item records timestamped external evidence.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | Verify `appium.sh` runs `adb connect` and preserves ADR-0014 non-blocking contract | Local repo + remote `w1:p9` | Inspect `appium.sh:220-258`, run `tests/test_appium_script.py`, check remote `adb devices -l` | `adb_connect_once` invoked; initial failure logs & continues; Note9 transport online as `device` | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap1.txt` | Report if `adb connect` missing or device offline | passed |
| TEST-002 | AC-002 | Verify `_init_driver:474` 25s storm eliminated post-recovery & mitigated offline | Local `98991c9` + remote logs | Run 12,437s outage differential probe & 500x log dedup probe; check remote `_init_driver` counts after `09:18:17` | Offline retries drop 506→109 (-78.5%), cap 120s, reset on recovery; 500 identical logs→1 ERROR + 1 summary INFO; remote post-recovery count = 0 | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` | Report if retries not exponential or dedup fails | passed (live outage DEFER) |
| TEST-003 | AC-003 | Verify `status.json` restored and healthy | Remote `w1:p9` | Read `artifacts/20261223-212900-1f3d8d2d/status.json` | `InChatReady`, anchors `["message_content","input_box_entry"]`, `ui_lock: unlocked`, `queue_size: 0` | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` | Report if missing or stale | passed |
| TEST-004 | AC-004 | Basic functionality smoke (service/Appium/adb/locks/chat/playback/command) | Remote `w1:p9` | Check PIDs, Appium `/status`, `ui_lock` balance, `chat.log` AI reply, `/skip` command execution | All locks balanced; `HTTP=200 ready:true`; chat & playback/command live | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt`, `evidence/remote-diag-tb-lock.txt` | Escalate any live regression | passed |
| TEST-005 | AC-005 | Verify continuous log/event progression across ≥5m interval | Remote `w1:p9` | Capture Snap1 (`09:42:12`) and Snap2 (`09:47:45`) | `EVENTS_LINES` / `MAIN_LOG_BYTES` increase; 0 new `_init_driver` errors; 0 new TB | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` | Escalate stall or new errors | passed |
| TEST-006 | AC-006 | Verify deferred items & `AC-CONTENTION` scan discipline | Remote `w1:p9` + local audit | Audit `SCAN_STATS` and each legacy DEFER item | Single run dir scanned, low memory/time; every DEFER item explicitly labeled | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt`, `execution-report.md` | Note any contention violation | passed |

## Execution Constraints
- Allowed commands/interfaces: `herdr --machine ushare-play-103 pane list/read/run`, local `uv run pytest`, local offline Python probes.
- Disallowed observations: No restarting services, no `git pull/checkout/stash/clean`, no full `glob artifacts/2026*`, no injection into service/tail/watch panes.
- External side-effect limits: Strictly read-only on remote host.
- Retry/remediation limits: Read-only; no remediation on remote host.
- Prerequisite dependencies: RES-001 through RES-007 passed.

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:42:51+08:00 | passed | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap1.txt` | `adb_connect_once` verified + 47/47 pytest passed |
| TEST-002 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:47:45+08:00 | passed | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap2.txt` | Offline probes passed; post-recovery `_init_driver=0`; live outage DEFER |
| TEST-003 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:47:45+08:00 | passed | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` | `InChatReady`, dual anchors, `ui_lock: unlocked`, `queue_size: 0` |
| TEST-004 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:47:45+08:00 | passed | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt`, `evidence/remote-diag-tb-lock.txt` | Locks 100% balanced; chat & `/skip` verified |
| TEST-005 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:47:45+08:00 | passed | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` | 5m33s gap; +528 INFO events, +5,967 B log, +0 W/E/TB |
| TEST-006 | 2026-12-24T09:42:12+08:00 | 2026-12-24T09:47:45+08:00 | passed | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt`, `execution-report.md` | Single dir scan, 0.709s, 13.18 MB maxrss |
