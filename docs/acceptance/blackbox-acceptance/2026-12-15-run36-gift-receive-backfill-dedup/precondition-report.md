# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run36-blackbox-acceptance-589
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-15 03:45:00 CST (UTC+08:00)（第 3 轮复验；第 1/2 轮记录见文末历史）

## Precheck Summary
- Overall Status: passed（离线验收范围；第 3 轮 head `60e8d73`）
- Total Dependencies: 9
- Passed: 8
- Failed: 0
- Unclear / Missing: 0
- Deferred: 1（部署后真机 E2E）

## Dependency Verification Matrix（第 3 轮）
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Runtime | 候选源码与 Python/pytest 解释器可用 | `git archive 60e8d73` 解到 `/tmp/run36_accept_work/candidate_r3`；`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -V`；`PYTHONPATH=... python -c "import ushareiplay"` | Python 3.13.3；候选 `gesture_handler.py` 兜底循环已改为 `start` 降序遍历 + 同位最长匹配 | passed | None |
| RES-002 | Source | pre-fix 负向对照基线 | `git archive 645d3fa` 解到 `/tmp/run36_accept_work/prefix_r3`；探针直接运行 | 修复前代码无快照去重；直接探针 0/10、0/4、0/6、0/2，见 `evidence/r3-probe-direct-prefix.txt` | passed | None |
| RES-003 | GitHub | PR #591 head 与候选一致 | `gh pr view 591 --json headRefOid,baseRefOid`；`git ls-remote origin refs/heads/fix/gift-receive-backfill-dedup`；`git rev-parse FETCH_HEAD` | 三处均 `60e8d737f5bd157e2977d722b7b44a041e12865f`；base `e493b7f`；见 `evidence/r3-candidate-binding.txt` | passed | None |
| RES-004 | Tooling | ruff 可用 | `uvx --python 3.13 --isolated ruff check --select F,E9` + compileall | 改动 3 文件 All checks passed（exit 0）；compileall exit 0（`evidence/r3-ruff.txt`） | passed | None |
| RES-005 | Remote access | herdr 机器可达 | `herdr machine list` | `ushare-play-103 tony@192.168.8.103 default enabled`（`evidence/r3-smoke-remote.txt`） | passed | None |
| RES-006 | Remote service | 远端服务存活（只读观测） | `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；`pane read w1:pB --lines 15` | 三件套进程 1886159/1886186/1886189 存活；日志最新 `12-15 03:48:44 [I]send_playing_message:123 - Hidden "2046 Main Theme..."`（03:48:45 读取，心跳新鲜）；运行 pre-fix 生产构建 | passed | None |
| RES-007 | CI | PR #591 `Test` 检查（head `60e8d73`） | `gh pr view 591 --json statusCheckRollup,mergeStateStatus` | `Test` = COMPLETED/SUCCESS（started 19:41:07Z，completed 19:47:32Z）；`mergeStateStatus=CLEAN`、`mergeable=MERGEABLE`（`evidence/r3-pr-ci.txt`） | passed | None |
| RES-008 | Live device / room | 真机补漏端到端复现 | 远端仍运行 pre-fix 构建，本轮禁止部署/改远端/向房间发消息 | 无候选构建可测；无法在不部署的前提下触发候选 `chat_backfill` 真实礼物事件 | deferred | 合并部署后由下游节点按 AC-E2E 补验（方案见 execution-report.md §AC-E2E） |
| RES-009 | CI/runtime | 启动自检可执行（导入、配置加载、`--help`） | 导入 `ushareiplay.__main__` + `ushareiplay.adapters.outbound.system.config_loader.ConfigLoader.load_config('config.yaml')`；本应用无 argparse `--help` | 导入 ok、run callable；config load ok（10 个顶层键）；见 `evidence/r3-startup-selfcheck.txt` | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无（第 3 轮新增 AC-RESIDUAL 为信息项，不阻断）
- Real-device/room E2E: 需要部署候选构建到远端且真实触发礼物补漏；本轮边界禁止部署与操作房间 → deferred，不伪造通过。

## Exit Gate Verification
- All required dependencies passed: [x] Yes（离线执行范围；CI 与启动自检已复查）
- Ready for User Document Review: [x] Yes  [ ] No

## Round 1 / Round 2 History
- 第 1 轮（2026-12-15 02:55 CST，head `d2ad264`）：8 passed / 1 deferred（RES-008）；候选 `candidate`，pre-fix `prefix`；判定 failed（AC-AMBIG）。
- 第 2 轮（2026-12-15 03:21 CST，head `745a1b9`）：8 passed / 1 deferred（RES-008）；候选 `candidate_r2`，pre-fix `prefix_r2`；判定 failed（AC-FALLBACK-1/2/3）。
