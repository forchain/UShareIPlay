# Precondition Check Report — run75 Patrol Fix (PR #624)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run75-patrol-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/
- source_contract: acceptance-contract.md
- check_timestamp: 2026-12-24T09:42:12+08:00

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 7
- Passed: 7
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Local Repo | PR #624 branch & commits | `git log -n 5 --oneline` / `gh pr view` | `98991c9` (`fix/appium-reinit-backoff-log-dedup`), fix `374fe98`, base `3081bc5`, PR #624 OPEN | passed | None |
| RES-002 | Remote Shell | `herdr --machine ushare-play-103` pane safety check | `pane list` | `w1:p9` confirmed as safe repo shell (`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`); `w1:p1`/`w1:pB`/`w1:p3`/`w1:p5` untouched | passed | None |
| RES-003 | Remote Build | Production git HEAD & dirty state | `git rev-parse HEAD; git status --short` | `3081bc5ab72950b6a63ccbd7117f0fb38df09c11` (pre-PR #624); legacy `?? 200/260/300` untouched | passed | None (expected pre-deploy baseline) |
| RES-004 | Remote Service | SharePlay & Appium PIDs | `pgrep -af` | SharePlay `1114429`/`1114463`/`1114466`; Appium `1354236`/`1354252`/`1354254` | passed | None |
| RES-005 | Appium API | `http://127.0.0.1:4723/status` | `curl -sS -w '\nHTTP=%{http_code}'` | `HTTP=200`, `ready: true`, `build.version: "2.13.1"` | passed | None |
| RES-006 | ADB Transport | `adb devices -l` | `adb devices -l` | `emulator-5554` (id:1) + `goldens-galaxy-note9.tail70818.ts.net:5555` (`device`, id:62) | passed | None |
| RES-007 | Logs & Status | `UShareIPlay.log`, `events.jsonl`, `status.json` | Stream scan on single run dir `20261223-212900-1f3d8d2d` | `UShareIPlay.log` 663,051 B / 8,412 lines (`W=72 E=516 C=79 TB=2`); `events.jsonl` 49,540 lines; `status.json` `InChatReady` | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: None.
- Network / Access failures: None.
- Unclear scope / requirements: Note that `docs/patrol/run75-patrol-report.md` resides in the main repo checkout (`/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run75-patrol-report.md`), not in the `run75-fix` worktree; read successfully from main repo.

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for Execution: [x] Yes  [ ] No
