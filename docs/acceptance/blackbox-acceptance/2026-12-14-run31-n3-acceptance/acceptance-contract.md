# Acceptance Contract — run31 N3 backfill duplicate (PR #586)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: bundled (2026-12)
- workflow_id: run31-n3-acceptance-586
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/
- source_contract: issue forchain/UShareIPlay#583 acceptance criterion (user-approved wording) + PR forchain/UShareIPlay#586
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/precondition-report.md
- governed_by_contract_version: v1 (2026-12-14)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: when a chat line is dispatched, one system announcement must not be written to `chat.log` (the `chat_logger`) twice — neither across the realtime→backfill path nor twice inside one backfill batch — while two genuinely identical user utterances must still both be written.
- Why this matters: issue #583 recorded 6 system announcements each landing twice inside a single `chat_backfill` session (dt=0~2s). Duplicate `chat.log` rows corrupt downstream patrol statistics and mask real cross-path echoes.
- Required completion date/context: run31 acceptance cycle, 2026-12-14.

## Scope
- In scope: the user-visible duplicate-landing behaviour of `MessageManager`'s dispatch seam (`dispatch_intake` / `dispatch` / `process_missed_messages`) as observed through the `chat` logger; the ledger semantics that control cross-round re-dispatch; regression of the full test suite; static negative audit of the code diff; PR CI status.
- Out of scope: on-device (real phone) deployment behaviour; post-deploy 24h log soak; Appium/Soul UI rendering root cause of the original 5× dt=0 bursts; any code change to the system under test.
- Non-goals: performance tuning; unrelated refactors; merging or deploying.

## System Under Test
- PR: forchain/UShareIPlay#586 — "fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583)".
- Head SHA: `b5eb3a37218ce1dc36e61ded9de809813b440a3f` (branch `fix/run31-n3-backfill-duplicate`), base `origin/main` = `bdaa88c761e6dd9b2d34c0cbc659aa39b417d19e`.
- Code under test: `src/ushareiplay/adapters/inbound/runtime/message_manager.py` (+41/−1) and `tests/test_chat_backfill_dedup.py` (+70).
- Acceptance worktree: `/Volumes/Data/orca/workspaces/UShareIPlay/run31-accept583` (branch `accept/pr586`, based on `main`).
- Pre-fix baseline: `origin/main` `bdaa88c`, checked out read-only into a scratch worktree for the negative control.

## Roles
- User / final scope owner: orchestration coordinator (this run's dispatch `ctx_021b0c542e9c`, task `task_6079800c1fe2`).
- Acceptance Coordinator: orchestration (owns the contract and routing; pre-approved this task).
- Development Agent (not invoked this run): author of PR #586.
- Testing Agent: this worker (independent black-box acceptance). Does not modify `src/` or `tests/`.

## Resources And Preconditions
- Environment: macOS (darwin), Python 3.13.3 via `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`; pytest 9.0.2; `PYTHONPATH` pointed at the **worktree** `src`.
- Accounts / permissions: `gh` read-only (active account `OutlierChainer`; `forchain` also authenticated). No writes to GitHub.
- Credentials / config: none required; no network calls, no device, no ssh, no herdr.
- External systems: GitHub read API only (`gh pr view 586`, `gh pr checks 586`).
- Data access: local git worktree only; pre-fix source via a scratch `git worktree` at `origin/main`.
- Safety limits: no push, no merge, no deploy, no remote mutation; acceptance artifacts not committed.
- Precheck Status: **passed**
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-1 | Realtime already dispatched a line; backfill re-dispatches the **same** line | `chat_logger` receives that content **1×** (was 2× pre-fix) | `evidence/post-fix-probe.txt` vs `evidence/pre-fix-probe.txt` (AC-1 lines) | pending |
| AC-2 | One backfill batch contains **two identical unwrapped system announcements** | `chat_logger` receives it **1×** (was 2× pre-fix) | probe AC-2 lines | pending |
| AC-3 | One backfill batch contains **two real identical wrapped user utterances** | `chat_logger` receives **2×** (must not be merged) | probe AC-3 line | pending |
| AC-4 | Realtime existing echo behaviour unchanged | realtime same-batch duplicate unwrapped notice still 1×; realtime two identical wrapped user lines still 2× | probe AC-4 lines (green pre & post) | pending |
| AC-5 | Cross-round ledger semantics unchanged | backfill does not re-dispatch a previously-dispatched line across rounds; TTL 600s / capacity 200 eviction unchanged; key = text with quoted segment stripped | probe AC-5a/5b/5c/5d lines (green pre & post) | pending |
| AC-REPRO | Negative control | the same probe on **pre-fix** source must reproduce the symptom (AC-1/AC-2 fail with 2×) | `evidence/pre-fix-probe.txt` | pending |
| AC-REG | Regression | full `pytest -q` all green; affected-surface (chat dispatch/backfill dedup) green | `evidence/pytest-full.txt` + `evidence/pytest-affected.txt` | pending |
| AC-DIFF | Differential negative scan | only target scope touched; no `print`/`pdb`/`breakpoint`; no `logging.disable`/`setLevel`; no compat shim/alias/dual-track/env fallback; new logs only on behaviour-triggered paths; correct terminology (seat vs mic) | `evidence/negative-diff-scan.txt` + `evidence/fix-diff-src-tests.patch` | pending |
| AC-CI | PR checks | `gh pr checks 586` `Test` = SUCCESS | `evidence/ci-status.txt` | pending |

### Gate purpose / precondition / public action / expected / evidence / manual path / failure handling

- **AC-1** — Purpose: the #583 primary case (realtime writes the line, backfill writes it again). Precondition: a `MessageManager` with a fake handler + chat recorder. Public action: `dispatch_intake([SYS], from_backfill=False)` then `dispatch_intake([SYS], from_backfill=True)`. Expected: `chat_logger.info(SYS)` count 1. Evidence: probe AC-1 (two samples). Manual path: run probe with `PYTHONPATH=<worktree>/src`; read the AC-1 lines. Failure handling: if count ≠ 1 → `system_defect`, reopen to Development Agent with the observed 2×.
- **AC-2** — Purpose: same-batch duplicate system notice. Action: `dispatch_intake([SYS, SYS], from_backfill=True)`. Expected count 1. Evidence: probe AC-2. Failure: reopen.
- **AC-3** — Purpose: ensure the fix does not over-merge real duplicates. Action: `dispatch_intake([USER, USER], from_backfill=True)` where USER is wrapped. Expected count 2. Evidence: probe AC-3. Failure: reopen (over-merge = data loss in chat.log).
- **AC-4** — Purpose: realtime path unchanged. Action: realtime `dispatch_intake([SYS,SYS])` and `dispatch_intake([USER,USER])`. Expected 1 and 2 respectively. Evidence: probe AC-4 (green on both versions). Failure: reopen.
- **AC-5** — Purpose: ledger regression guard. Actions: backfill round then scan round (5a); quoted realtime line vs bare scan line (5b); TTL manipulate ±601s (5c); 201 distinct dispatches then scan oldest (5d). Expected 1 / 0 / (1 then 2) / 2. Evidence: probe AC-5a–5d (green on both versions). Failure: reopen.
- **AC-REPRO** — Purpose: prove the probe is not vacuous. Action: run the identical probe file with `PYTHONPATH=<origin/main worktree>/src`. Expected: AC-1/AC-2 FAIL with observed 2×. Evidence: `pre-fix-probe.txt`. Failure: if pre-fix also passes → probe invalid → run judged fail.
- **AC-REG** — Purpose: no regression. Action: full suite + affected files. Evidence: pytest outputs. Failure: reopen.
- **AC-DIFF** — Purpose: no unsafe/out-of-scope change. Action: `git diff origin/main...HEAD`, grep added src lines. Evidence: negative-diff-scan. Failure: reopen with the specific hunk.
- **AC-CI** — Purpose: CI agrees. Action: `gh pr checks 586`. Evidence: ci-status snapshot. Failure: blocked/deferred per contract (watch ≤15 min).

## Determinism / interpretation notes
- "System announcement" = a plain chat line **without** the `souler[...]说：` sender wrapper (e.g. `【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>`).
- "Real user utterance" = a plain chat line **with** the wrapper (e.g. `souler[Joyer]说：在`).
- Where AC-2 (same-batch duplicate system notice → 1) appears to tension AC-3 (two identical wrapped user lines → 2), issue #583's wording controls: the fix must make duplicates of **unwrapped system announcements** collapse while preserving "真实两条同文本" (real duplicate user utterances). The probe encodes exactly that split.

## Failure Classification
Classify every exception with the table in `blackbox-acceptance-gate/references/failures-and-remediation.md`.

## Review
- Reviewed by User: orchestration coordinator (dispatch `ctx_021b0c542e9c`).
- Approved version/date: v1, 2026-12-14 11:22 CST (+0800) — approved via task dispatch.
- Change history:
  - v1 2026-12-14: initial contract frozen before probe execution.
