# Testing Checklist — run31 N3 acceptance (PR #586)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run31-n3-acceptance-586
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/
- source_contract: issue #583 + PR #586

## Rules
- Testing Agent uses only this checklist, the public `MessageManager` seam, and the user-visible `chat.log` observation.
- Each test case has a concrete purpose; each result captures evidence, not just a label.
- Probe: `probes/run31_n3_accept_probe.py` (independent; imports no `tests.*` and no developer probe).
- The probe asserts only `chat_logger.info(content)` call counts; it never reads private state or calls private methods.

## Test Cases

| ID | Linked Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-AC1 | AC-1 | Realtime writes a system notice, backfill re-dispatches the same line | `Rig` (fake handler + chat recorder) | `dispatch_intake([SYS], from_backfill=False)`; `dispatch_intake([SYS], from_backfill=True)`; second sample with `SYS_B` | `chat_log=SYS` count **1**, `SYS_B` count **1** | probe AC-1 lines (post + pre) | count 2 → system_defect → reopen | pending |
| TEST-AC2 | AC-2 | Backfill batch has two identical unwrapped system notices | `Rig` | `dispatch_intake([SYS, SYS], from_backfill=True)` | count **1** | probe AC-2 line | count 2 → reopen | pending |
| TEST-AC3 | AC-3 | Backfill batch has two identical wrapped user lines (real duplicates) | `Rig` | `dispatch_intake([USER, USER], from_backfill=True)` | count **2** | probe AC-3 line | count 1 → over-merge → reopen | pending |
| TEST-AC4 | AC-4 | Realtime echo behaviour unchanged | `Rig` | realtime `dispatch_intake([SYS,SYS])`; realtime `dispatch_intake([USER,USER])` | 1 and 2 respectively | probe AC-4 lines (must be green pre & post) | differs → reopen | pending |
| TEST-AC5 | AC-5 | Cross-round ledger semantics unchanged | `Rig` + `Clock` + fake gesture history | 5a backfill round→scan; 5b quoted vs bare; 5c TTL ±601s; 5d 201 distinct→scan oldest | 1 / 0 / (1,2) / 2 | probe AC-5a–5d lines (must be green pre & post) | differs → reopen | pending |
| TEST-REPRO | AC-REPRO | Negative control: same probe on pre-fix source | scratch worktree at `origin/main` `bdaa88c` | run probe with `PYTHONPATH=<scratch>/prefix-src/src` | AC-1/AC-2 **FAIL** (observed 2×) | `evidence/pre-fix-probe.txt` | pre-fix green → probe invalid → run fail | pending |
| TEST-REG-FULL | AC-REG | Full regression | worktree | `PYTHONPATH=$PWD/src .venv/bin/python -m pytest -q` | all green, 0 failed | `evidence/pytest-full.txt` | any failure → reopen | pending |
| TEST-REG-AFFECTED | AC-REG | Affected-surface regression | worktree | `pytest -q tests/test_chat_backfill_dedup.py tests/test_chat_reobservation_dedup.py tests/test_self_message_guard.py tests/test_message_batch_intake_seam.py tests/test_chat_intake.py tests/test_message_dispatch.py` | all green | `evidence/pytest-affected.txt` | any failure → reopen | pending |
| TEST-DIFF | AC-DIFF | Differential negative scan | `git diff origin/main...HEAD` | grep added src lines for forbidden patterns + scope + terminology | all pattern counts 0; only `message_manager.py` + test file | `evidence/negative-diff-scan.txt`, `evidence/fix-diff-src-tests.patch` | any hit → reopen | pending |
| TEST-CI | AC-CI | PR CI | `gh` read-only | `gh pr checks 586 --json` | `Test` = SUCCESS | `evidence/ci-status.txt` | still running → watch ≤15 min; else blocked | pending |

## Execution Constraints
- Allowed commands/interfaces: local `python -m pytest`, the probe script, `git diff`, `gh pr view/checks` (read-only).
- Disallowed observations: reading the developer's own probe/tests to copy assertions; reading the implementation before freezing the probe (see disclosure in execution-report).
- External side-effect limits: no push, no merge, no deploy, no ssh, no herdr, no remote mutation.
- Retry/remediation limits: rerun a probe once on transient error; no retry to hide a real failure.
- Prerequisite dependencies: RES-001..RES-007 (all passed, see precondition-report.md).

## Result Summary

| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-AC1..AC5 | 2026-12-14 11:24:43 CST | 2026-12-14 11:24:43 CST | passed | evidence/post-fix-probe.txt | 10/10 PASS on PR head `b5eb3a3` |
| TEST-REPRO | 2026-12-14 11:24:43 CST | 2026-12-14 11:24:43 CST | passed | evidence/pre-fix-probe.txt | AC-1/AC-2 FAIL as expected on `bdaa88c` |
| TEST-REG-FULL | (see evidence) | (see evidence) | passed | evidence/pytest-full.txt | see execution-report for counts |
| TEST-REG-AFFECTED | (see evidence) | (see evidence) | passed | evidence/pytest-affected.txt | see execution-report |
| TEST-DIFF | 2026-12-14 11:25:27 CST | 2026-12-14 11:25:27 CST | passed | evidence/negative-diff-scan.txt | 0 forbidden-pattern hits |
| TEST-CI | 2026-12-14 11:25:37 CST | 2026-12-14 11:25:37 CST | passed | evidence/ci-status.txt | `Test` SUCCESS |
