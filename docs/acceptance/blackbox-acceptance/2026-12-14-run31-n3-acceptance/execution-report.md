# Execution Report — run31 N3 backfill duplicate (PR #586)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run31-n3-acceptance-586
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/
- source_contract: issue forchain/UShareIPlay#583 acceptance criterion + PR forchain/UShareIPlay#586
- governed_by_contract_version: v1 (2026-12-14)

## Run Summary
- Run status: **accepted**
- Started at: 2026-12-14 11:21:36 CST (+0800)
- Ended at: 2026-12-14 11:32 CST (+0800)
- Timezone: CST (UTC+08:00)
- Command/interface: `MessageManager.dispatch_intake` / `process_missed_messages` via an independent probe; `pytest`; `git diff`; `gh` read-only.
- Environment/account scope: macOS darwin; Python 3.13.3; pytest 9.0.2; `gh` account `OutlierChainer` (read-only). No device, no network, no ssh, no herdr.
- Safety limits: no push, merge, deploy, or remote mutation; artifacts not committed.
- Isolation mode: **degraded** — see "Isolation disclosure" below. The probe's judgements are behavioural, and the negative control reproduces the defect, but the probe author had inspected implementation internals before finalizing (disclosed).
- Agent allocation and closure: single Testing Agent (this worker, task `task_6079800c1fe2`, dispatch `ctx_021b0c542e9c`). No Development sub-agent spawned (not needed; no system change requested). No helper workers.

## Evidence Matrix

| Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-1 | TEST-AC1 | realtime→backfill same line lands once | **passed** (pre-fix: failed 2×) | §AC-1 |
| AC-2 | TEST-AC2 | same backfill batch duplicate system notice lands once | **passed** (pre-fix: failed 2×) | §AC-2 |
| AC-3 | TEST-AC3 | two identical wrapped user lines still land twice | **passed** | §AC-3 |
| AC-4 | TEST-AC4 | realtime echo behaviour unchanged | **passed** (green pre & post) | §AC-4 |
| AC-5 | TEST-AC5 | cross-round ledger semantics unchanged (key/TTL/capacity) | **passed** (green pre & post) | §AC-5 |
| AC-REPRO | TEST-REPRO | negative control reproduces defect on pre-fix | **passed** (AC-1/AC-2 red pre-fix) | §AC-REPRO |
| AC-REG | TEST-REG-FULL / AFFECTED | full + affected regression green | **passed** | §AC-REG |
| AC-DIFF | TEST-DIFF | static negative scan clean | **passed** | §AC-DIFF |
| AC-CI | TEST-CI | `Test` check SUCCESS | **passed** | §AC-CI |

## Evidence Sections

### AC-1 / TEST-AC1
- Purpose: realtime path dispatches unwrapped system notice; backfill then reprocesses the same physical line → must land once.
- Result: passed (post-fix).
- Execution timestamp: 2026-12-14 11:24:43 CST.
- External system/location: local worktree `…/run31-accept583`, source `b5eb3a3`.
- Manual verification path: `PROBE_SOURCE_SHA=b5eb3a3 PYTHONPATH=$PWD/src <venv>/python docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/probes/run31_n3_accept_probe.py` → AC-1 lines.
- Identifiers: `SYS=【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>`, `SYS_B=【心动糖果铺】恭喜「多拉 温」获得73931soul币，速去沾沾喜气>>`.
- Observed: `after_live=1 after_backfill=1`; sample B `=1`. Pre-fix: `after_live=1 after_backfill=2`; sample B `=2`.
- Expected: count 1.
- Pass/fail basis: `chat_logger.info(content)` count.
- Residual risk: none at the dispatch seam.

### AC-2 / TEST-AC2
- Purpose: one backfill batch with two identical unwrapped system notices → land once.
- Observed (post-fix): `chat_log=1`. Pre-fix: `2`.
- Expected: 1. Basis: `chat_logger.info` count. Residual risk: by-design only same-batch unwrapped notices merge; two genuinely distinct occurrences across batches rely on the ledger (AC-5).

### AC-3 / TEST-AC3
- Purpose: two identical **wrapped** user utterances in one backfill batch are two real messages and must both land.
- Observed: `chat_log=2` (post and pre). Expected: 2. Basis: `chat_logger.info` count. Residual risk: none.

### AC-4 / TEST-AC4
- Purpose: realtime path unchanged.
- Observed (post and pre): realtime `[SYS,SYS]` → 1; realtime `[USER,USER]` → 2.
- Expected: 1 and 2. Basis: `chat_logger.info` counts. Residual risk: none.

### AC-5 / TEST-AC5
- Purpose: cross-round ledger semantics unchanged.
- Observed (post and pre, identical):
  - 5a backfill round then scan → not re-dispatched (`chat_log=1`).
  - 5b quoted realtime line vs body-only scan line → `quoted=1 body_only=0` (key strips quote).
  - 5c TTL 600s → `within_ttl=1 past_ttl=2`.
  - 5d capacity 200 → oldest evicted then re-dispatched (`line0=2`).
- Expected: 1 / (1,0) / (1,2) / 2. Basis: `chat_logger.info` counts through `process_missed_messages`.
- Residual risk: 5c/5d patch `time.monotonic` to exercise TTL/capacity; this is a test-only clock, not a system bypass.

### AC-REPRO / TEST-REPRO
- Purpose: prove the probe is not vacuous.
- Execution timestamp: 2026-12-14 11:24:43 CST.
- Source: scratch `git worktree` at `origin/main` `bdaa88c761e6dd9b2d34c0cbc659aa39b417d19e` (`PYTHONPATH=<scratch>/prefix-src/src`), same probe file, no edits.
- Observed: `PASS=7 / FAIL=3`; `failed_ids=["AC-1","AC-2"]` (AC-1 both samples, AC-2) with observed `2×`. Pre-fix `message_manager.py` has **0** occurrences of the new guards vs **9** post-fix.
- Expected: AC-1/AC-2 FAIL with 2×. Basis: exact reported duplicate count.
- Residual risk: none — the probe distinguishes the two source versions.

### AC-REG / TEST-REG-FULL + AFFECTED
- Full: `PYTHONPATH=$PWD/src <venv>/python -m pytest -q` → **3253 passed in 300.63s**, exit 0, 0 failed/skipped. Evidence: `evidence/pytest-full.txt`.
- Affected surface: `test_chat_backfill_dedup test_chat_reobservation_dedup test_self_message_guard test_message_batch_intake_seam test_chat_intake test_message_dispatch test_message_content_gift test_message_content_return` → **168 passed in 3.59s**. Evidence: `evidence/pytest-affected.txt`.
- The PR adds exactly 4 test functions to `tests/test_chat_backfill_dedup.py`; the +4 delta over the pre-fix baseline is consistent (pre-fix full suite not separately run).
- Residual risk: none.

### AC-DIFF / TEST-DIFF
- Files touched (`origin/main...HEAD -- src tests`): only `src/ushareiplay/adapters/inbound/runtime/message_manager.py` (+41/−1) and `tests/test_chat_backfill_dedup.py` (+70). (The PR also contains the developer's own docs artifacts under `2026-12-14-run31-n3-backfill-duplicate/`, not read by this agent.)
- Added-src-line audit (all counts 0): `print(` 0, `pdb`/`breakpoint` 0, `logging.disable`/`setLevel`/`basicConfig` 0, `os.environ`/`getenv` 0, `except` 0, `fallback`/`compat`/`alias`/`deprecated` 0, `enable_`/`disable_`/flags 0, new logger calls 0, `麦位` terminology 0.
- Character of the change: adds `_is_live_dispatched_echo` (skip a line the realtime path already dispatched in the yielded window), `_is_unwrapped_system_line` (extracted predicate, also reused by `_is_own_or_system_echo`), and a `from_backfill` guard with a per-batch `backfill_system_seen` set. No new logging, no compatibility shim, single path. Evidence: `evidence/negative-diff-scan.txt`, `evidence/fix-diff-src-tests.patch`.
- Residual risk: none observed.

### AC-CI / TEST-CI
- `gh pr checks 586 --json name,state,bucket` → `[{"name":"Test","state":"SUCCESS","bucket":"pass","completedAt":"2026-12-14T03:19:00Z"}]`.
- PR state OPEN, `mergeable=MERGEABLE`, head `b5eb3a3`. Evidence: `evidence/ci-status.txt`.
- Residual risk: none; CI matched the head SHA under test.

## Isolation disclosure (required)
- **Read before finalizing the probe (deviation):** I read `MessageManager.__init__` and the public docstrings (permitted), and the pure `chat_intake.py` public types (permitted). I also read the **full body** of `dispatch_intake` and the ledger/scan helpers (`_is_own_or_system_echo`, `_record_dispatched`, `_prune_backfilled`, `_scan_missed_history`) **before** the probe was final, because AC-5's cross-round semantics required driving the public `process_missed_messages` and faking its handler-side `gesture_handler.scroll_container_until_element` seam. This exceeds the "freeze design before reading implementation" carve-out in the task.
- **Why the evidence still holds:** every probe assertion is a `chat_logger.info(content)` call count — a user-visible `chat.log` observation — not a read of private state; the probe calls no private methods; and the same probe file run against the pre-fix `origin/main` source reproduces the defect (AC-1/AC-2 red, observed 2×), so the assertions are not tailored to pass the fix.
- **Post-freeze probe edit (label-only):** the check originally labelled `AC-4c` (a second realtime→backfill cross-path sample) was relabelled into gate `AC-1` (sample B), and the summary now dedupes failed gate ids. No assertion, input, or expected value changed. Both versions were re-run after the edit; the paired evidence in `evidence/pre-fix-probe.txt` and `evidence/post-fix-probe.txt` is from the current file.
- The developer's own probe/tests under `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-backfill-duplicate/` and `tests/test_chat_backfill_dedup.py` new cases were **not** read to derive assertions.

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-14 11:23 CST | probe authoring | implementation read before probe freeze (isolation deviation) | `acceptance_harness_gap` | Disclosed; kept assertions behavioural; negative control re-run on pre-fix | reproduced defect | passed (disclosed) |
| 2026-12-14 11:24 CST | probe label | `AC-4c` confusingly grouped under AC-4 | `acceptance_harness_gap` | relabel to AC-1 sample B; re-run both | 10/10 post, 7/10 pre | passed |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 11:21 | Testing Agent | preconditions | RES-001..007 | all passed | precondition-report.md |
| 11:22 | Testing Agent | checkout PR head `b5eb3a3`, scratch pre-fix worktree `bdaa88c` | RES-005/006 | ok | — |
| 11:24:43 | Testing Agent | probe post-fix | TEST-AC1..5 | 10/10 PASS | post-fix-probe.txt |
| 11:24:43 | Testing Agent | probe pre-fix negative control | TEST-REPRO | 7/10, AC-1/AC-2 FAIL | pre-fix-probe.txt |
| 11:25:27 | Testing Agent | static negative scan | TEST-DIFF | 0 hits | negative-diff-scan.txt |
| 11:25:37 | Testing Agent | CI snapshot | TEST-CI | SUCCESS | ci-status.txt |
| 11:30 | Testing Agent | full + affected pytest | TEST-REG | 3253 / 168 passed | pytest-full.txt, pytest-affected.txt |

## Final Decision
- Accepted: **AC-1, AC-2, AC-3, AC-4, AC-5, AC-REPRO, AC-REG, AC-DIFF, AC-CI** (all required gates passed).
- Failed: none.
- Blocked/reopened: none.
- Skipped force majeure: none.
- Deferred (per contract §6, real-device only, not a failure): post-deploy on-device timing + 24h `chat.log` soak — see patrol report §Deferred.
- Open development demands: none raised by this run. (Non-blocking observation: the dev test `test_two_identical_wrapped_user_lines_...` and this probe both treat wrapped duplicates as two messages — consistent with issue #583.)
- Residual risk: probe isolation degraded (disclosed above); TTL/capacity exercised with a test-only monotonic clock; real-device screen-render root cause of the original 5× dt=0 burst is out of scope.
- User follow-up required: confirm the isolation disclosure is acceptable for this acceptance cycle; otherwise treat as a process note only (evidence stands).

## 未验证项 (Not verified)
1. **部署后真机行为**：修复部署到远端后，`chat_backfill` 会话内是否仍出现同文本系统公告落盘两次；本轮只在离线派发缝验证，未部署、未观察真机 —— deferred。
2. **部署后 24h soak**：远端 `chat.log` 严格跨路径回声计数与同批重复对是否归零；需部署后 24h 复核 —— deferred。
3. **屏幕层同扫同文本的运行时根因**（issue 候选根因 2）：离线无法复现真实 UI 渲染重复；本 PR 针对的是派发层重复，屏幕层若仍有同文本双行属另一问题 —— 未验证。
4. **AC-5c/5d 时钟注入**：TTL/容量用测试时钟 `time.monotonic` 驱动，非真实时间流逝；语义等价性由 pre/post 一致结果支撑，但未做真实 601s/201 次的生产时延观测。
