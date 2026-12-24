# Acceptance Contract — run75 Patrol Fix (PR #624)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run75-patrol-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/
- source_contract: docs/patrol/run75-patrol-report.md (ref), docs/patrol/run75-fix-report.md
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: When Appium is unreachable, UShareIPlay must back off exponentially (cap 120s) instead of hammering at a fixed ~25s cycle, and suppress duplicate multi-line ERROR diagnostic templates with a summary INFO line on signature change/recovery. Current production host (`ushare-play-103`) must remain healthy, serving chat/playback/room state cleanly.
- Why this matters: In run75 (`2026-12-24 05:50:26..09:17:43`), a 3h27m Appium outage generated 500 identical `[E]_init_driver:474` multi-line ERROR blocks and 2,030 non-INFO events.
- Required completion date/context: 2026-12-24 (Run `run_5da30fde05a1`, PR #624).

## Scope
- In scope:
  - PR #624 (`fix/appium-reinit-backoff-log-dedup` @ `98991c9`, fix commit `374fe98`, base `3081bc5`).
  - Appium startup chain (`appium.sh`) contract check (`adb connect` execution & ADR-0014 non-blocking behavior).
  - Offline differential probes simulating the 12,437s outage against `DriverLifecycle` backoff and `AppContainer._log_init_driver_failure` deduplication.
  - Read-only remote health smoke checks across two snapshots ≥5 minutes apart on `ushare-play-103`.
  - Deferred item review (`AC-LIVE`, `AC-CONTENTION`, `AC-PROD`, `D4/M1/W2`, `run73-DEFER-1`, `run74-DEFER-2~4`).
- Out of scope:
  - Merging or deploying PR #624.
  - Restarting SharePlay or Appium on `ushare-play-103`.
  - Modifying product code or remote state (`?? 200/260/300`, `config.local.yaml`, `data/room_state.json`).
  - Deliberately crashing/stopping Appium on production host to reproduce the 3h27m outage.

## Roles
- User: Owner of release/merge decision and acceptance exceptions.
- Acceptance Coordinator / Testing Agent: Antigravity worker (`task_678bc5fa6352`, `ctx_b48676e18261`).
  - Isolation mode: **degraded** (sub-agent spawning prohibited by task instructions; offline probes and read-only remote evidence are frozen and recorded independently of implementation reasoning).
- Development Agent: Upstream fix worker (PR #624).

## Resources And Preconditions
- Environment: Local worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run75-fix` + remote host `tony@192.168.8.103` via `herdr --machine ushare-play-103`.
- Accounts / permissions: Read-only shell access on `w1:p9` (repo shell).
- Safety limits: No service restart, no `git pull/checkout/stash/clean`, no injection into `appium.sh` / `run.sh` / `tail -f` / `watch` panes, explicit directory reads only (no `glob artifacts/2026*`).
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | Appium startup chain (`appium.sh`) executes `adb connect` and preserves ADR-0014 non-blocking design | `appium.sh` source inspection + `tests/test_appium_script.py` + remote `adb devices -l` showing `goldens-galaxy-note9.tail70818.ts.net:5555 device` | `adb devices -l` output + pytest pass | passed |
| AC-002 | Periodic `_init_driver:474` ERROR storm eliminated after recovery & mitigated on future outage | Remote before/after timestamps + offline 12,437s outage differential probe (506→109 attempts, -78.5%) + log dedup probe (500 identical→1 ERROR + 1 summary INFO) | Snap1/Snap2 `INIT_DRIVER_ERR_AFTER_12-24_09:18:17: 0` + offline probe output | passed (offline/post-recovery; live outage DEFER) |
| AC-003 | `status.json` restored & healthy | Remote `artifacts/20261223-212900-1f3d8d2d/status.json` | `InChatReady`, anchors `["message_content","input_box_entry"]`, `ui_lock: unlocked`, `queue_size: 0` | passed |
| AC-004 | Basic functionality smoke (service, Appium, adb, locks, chat, playback/command) | Snap1 & Snap2 logs, `chat.log`, `events.jsonl`, `ui_lock` balance | Live AI chat reply (`09:40:17`), live `/skip` command (`09:41:29`), 100% balanced locks, `HTTP=200 ready:true` | passed |
| AC-005 | Two read-only snapshots ≥5m apart confirm continuous log/event progression | Snap1 @ `09:42:12`, Snap2 @ `09:47:45` (5m33s) | `EVENTS_LINES` 49,540→50,068 (+528 INFO), `MAIN_LOG_BYTES` 663,051→669,018 (+5,967 B), 0 new W/E/TB/`_init_driver` | passed |
| AC-006 | Deferred items & contention discipline audit | Explicit status for each deferred item + `SCAN_STATS` | `dirs_scanned=1`, `elapsed_s=0.709s`, `maxrss_kb=13180` | passed |

## Failure Classification
- Long Appium outage backoff/dedup on live device is **hard to reproduce safely** on production host (`ushare-play-103` still runs `3081bc5`, not PR #624, and deliberately stopping Appium would disrupt the live room). Per user instruction, mitigated via targeted smoke tests + offline differential probes and explicitly marked as **not live-exercised on deployed PR #624**.

## Review
- Reviewed by User: Autonomous acceptance per dispatch brief (no interactive approval gate).
- Approved version/date: v1.0 / 2026-12-24
- Change history: Initial binding for run75 PR #624 acceptance.
