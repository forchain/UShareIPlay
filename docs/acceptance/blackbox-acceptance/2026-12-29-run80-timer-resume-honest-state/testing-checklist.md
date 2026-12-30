# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run80-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- Disallowed: reading `src/`, `git diff`, `git show`, PR discussion, implementation reports, or implementation-added test files.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | Verify stopped-state `resume()` is honest, does not auto-restart, warns with `/timer start`, and does not advance expired repeating timers | Fresh `TimerUseCases` with in-memory `TimerRepository`, fake `Clock` (10:00), recording `TimerMessageSink`, capturing `logging.Logger`; add repeating timer `10:05` | 1. `await start()` 2. `await stop()` 3. Confirm `is_running()==False` 4. Advance clock to `12:00` 5. Snapshot `next_trigger` 6. Clear logs 7. `await resume()` | `is_running()==False`; no log contains `Timer manager resumed`; WARNING+ log contains `/timer start`; repeating timer `next_trigger` unchanged; 0 sink messages | Probe JSON + raw logs (`evidence/probe-candidate.json`, `evidence/probe-base.json`) | Mark AC-001 FAIL; NO-GO | pending |
| TEST-002 | AC-002 | Verify running-state `pause()` → `resume()` preserves original semantics | Fresh `TimerUseCases` with fake `Clock` (10:00), recording sink, capturing logger; add repeating timer `10:05` | 1. `await start()` 2. `pause()` 3. Advance clock to `10:06`, yield loop -> check 0 fired 4. Clear logs 5. `await resume()` 6. Yield loop -> check fired | While paused: 0 messages fired. After `resume()`: `is_running()==True`, `is_paused()==False`, no `/timer start` warning, INFO `Timer manager resumed` present, due timer fires to sink | Probe JSON + raw logs (`evidence/probe-candidate.json`) | Mark AC-002 FAIL; NO-GO | pending |
| TEST-003 | AC-003 | Verify recovery entry (`start()` after `stop()`) restarts the loop and fires due timers | Fresh `TimerUseCases` with fake `Clock` (10:00), recording sink, capturing logger | 1. `await start()` 2. `await stop()` 3. Add one-shot timer `10:01` 4. `await start()` 5. Advance clock to `10:02`, yield loop | `is_running()==True` after restart; due timer fires to sink | Probe JSON + raw logs (`evidence/probe-candidate.json`) | Mark AC-003 FAIL; NO-GO | pending |
| TEST-004 | AC-004 | Remote read-only regression on `ushare-play-103` | Safe shell pane `w1:p9` via `herdr --machine ushare-play-103` | Read Appium `/status`, SharePlay PID alive, latest `status.json`, recent `UShareIPlay.log` window for `[E]`, `Application stopped`, `Traceback` | HTTP 200 & `ready:true`; process alive; fresh `status.json`, `soul_ui_state=InChatReady`, `pipeline.ui_lock=unlocked`, `business.timers_running=false`, `party_id_current==party_id_target`; no new error/stop/TB | `evidence/remote-ac004.txt` | Record exact mismatch; FAIL or DEFER per impact | pending |
| TEST-005 | AC-005 | Remote business process resource stability | Safe shell pane `w1:p9` | Sample `/proc/<pid>/status` (`Threads`, `VmRSS`) and `/proc/<pid>/fd` (`TOTAL_FD`, `SOCK_FD`) 3 times with ≥60s interval | Zero growth across 3 samples (baseline: Threads=7, TOTAL_FD=13, SOCK_FD=3, VmRSS≈123,560 kB) | `evidence/remote-ac005.txt` | Record exact deltas; FAIL if growing | pending |
| TEST-006 | AC-006 | Confirm CI run `52442062925` reaches terminal state | `gh run view 52442062925` | Poll/re-check until terminal or bounded timeout | `status=completed`, `conclusion=success` | `evidence/ci-52442062925.json` | If failed -> NO-GO; if timed out -> DEFER | pending |

## Execution Constraints
- Allowed commands/interfaces: Public `TimerUseCases` API, `uv run python`, `gh run view`, read-only `herdr --machine ushare-play-103` commands in `w1:p9`.
- Disallowed observations: `src/` contents, `git diff`, `git show`, PR discussion, implementation reports, implementation tests.
- External side-effect limits: No remote restarts, no remote repo mutations, no room commands, remote timer stays stopped.
- Retry/remediation limits: Read-only probes only; no code edits in `src/`.
- Prerequisite dependencies: Precondition report `passed`.

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 11:37:50 | 11:37:51 | passed | `evidence/probe-candidate.json`, `evidence/probe-base.json` | Candidate 7/7 pass; base `f6c96d2` fails 3/7 (probe validated) |
| TEST-002 | 11:37:50 | 11:37:51 | passed | `evidence/probe-candidate.json` | Candidate 8/8 pass |
| TEST-003 | 11:37:50 | 11:37:51 | passed | `evidence/probe-candidate.json` | Candidate 4/4 pass |
| TEST-004 | 11:38:25 | 11:38:26 | passed | `evidence/remote-ac004.txt` | Baseline `fc306100` healthy; `timers_running=false` expected |
| TEST-005 | 11:38:39 | 11:40:43 | passed | `evidence/remote-ac005.txt` | Zero delta across 3×62s samples (7/13/3/129436 kB) |
| TEST-006 | 03:34:52Z | 03:41:11Z | passed | `evidence/ci-52442062925.json` | `completed` / `success` |
