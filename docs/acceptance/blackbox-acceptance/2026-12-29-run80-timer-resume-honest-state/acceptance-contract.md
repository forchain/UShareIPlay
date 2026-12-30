# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run80-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/
- source_contract: PR #627 (`fix/timer-resume-honest-state`, candidate commit `41bead7d7bab852436844cb7c76babd3d7ef7781`)
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: When the timer loop has been stopped (`stop()`), calling `resume()` must report honestly that the timer loop is stopped, direct operators to `/timer start`, avoid auto-restarting the timer loop, and avoid advancing expired repeating timers. Running-state `pause()` → `resume()` and `/timer start` recovery must remain intact.
- Why this matters: On 2026-12-28 22:51–23:55, operator console resume after a hard stop logged `Timer manager resumed` while the loop remained stopped, causing 21 hourly playback timers to be silently skipped.
- Required completion date/context: 2026-12-29 (UShareIPlay patrol run80 acceptance gate prior to merge/deploy).

## Scope
- In scope:
  - Offline black-box verification of `TimerUseCases` public API (`start`, `stop`, `pause`, `resume`, `is_running`, `is_paused`, `add_timer`, `get_timer`, `status_line`) on candidate commit `41bead7d7bab852436844cb7c76babd3d7ef7781` and comparison against base `f6c96d27377c665070bbdcd244d23328ea72d944`.
  - Read-only remote health and resource stability checks on `ushare-play-103` (baseline `fc306100` / v0.365.1).
  - Final CI verification for run `52442062925`.
- Out of scope:
  - Merging PR #627, modifying `src/`, deploying to `ushare-play-103`.
  - Issuing `/timer start` or any room command on the live remote room.
  - Reading `src/` implementation, `git diff`, `git show`, PR discussion, or implementation-added tests.
- Non-goals:
  - Post-deploy live device acceptance (deferred as post-deploy check).

## Roles
- User: Task owner / coordinator (`run80-巡检主控`). Hard constraint (2026-12-29 11:30): remote timer must remain stopped (`business.timers_running=false`).
- Acceptance Coordinator: Dispatched worker `task_b73ddd98fb7d` (`run80-accept`).
- Development Agent: Separate upstream workers (`run80-修复` / `run80-PR`), closed/isolated from this run.
- Testing Agent: This worker operating directly in an isolated detached worktree (`run80-accept`) without sub-agents per task instructions.

## Resources And Preconditions
- Environment: Local macOS worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run80-accept` detached at `41bead7d7bab852436844cb7c76babd3d7ef7781`; Python environment via `uv sync --frozen`.
- Accounts / permissions: Local `gh` CLI read access to CI run `52442062925`; read-only `herdr --machine ushare-play-103` access to pane `w1:p9`.
- Credentials / config: Inherited local environment and existing `herdr` machine session.
- External systems: GitHub Actions (run `52442062925`), remote host `ushare-play-103` (Appium, SharePlay process, `status.json`, logs).
- Data access: Read-only remote files/logs and public Python module signatures (`inspect.signature` only, no source inspection).
- Safety limits: Zero writes to `src/`, zero git commits/pushes, zero remote service restarts, zero room commands, remote timer stays stopped.
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | Stopped-state `resume()` does not falsely claim resumed, does not auto-start, warns with `/timer start`, and does not advance expired repeating timers | Probe JSON + log capture on candidate and base (`f6c96d2`) | Probe output + failure on base | passed |
| AC-002 | Running-state `pause()` → `resume()` keeps normal semantics (no firing while paused, resumes firing, no stopped warning) | Probe JSON + log capture on candidate | Probe output showing firing resumes | passed |
| AC-003 | Recovery entry (`start()` after `stop()`) restarts the loop and fires due timers | Probe JSON + log capture on candidate | Probe output showing post-stop restart fires | passed |
| AC-004 | Remote read-only regression on `ushare-play-103` (baseline `fc306100` / v0.365.1) | Appium `/status`, process check, `status.json`, log window scan | Saved remote check JSON/text evidence | passed |
| AC-005 | Remote business process resource stability (3 samples, ≥60s interval) | `/proc/<pid>/status` & FD counts across 3 samples | Saved sample table | passed |
| AC-006 | CI run `52442062925` terminal status | `gh run view 52442062925` JSON | Saved CI JSON evidence | passed |

## Failure Classification
Classify every exception with the table in `references/failures-and-remediation.md` of `blackbox-acceptance-gate`.

## Review
- Reviewed by User: Pre-approved via dispatched task brief (`task_b73ddd98fb7d`).
- Approved version/date: v1.0 / 2026-12-29
- Change history:
  - 2026-12-29: Initial contract bound using established repo path `docs/acceptance/blackbox-acceptance/` (per skill rule: keep existing repository location).
