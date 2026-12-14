# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run37-blackbox-acceptance-592
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-15 05:50:00 CST (UTC+08:00)

## Precheck Summary
- Overall Status: passed（离线验收范围；head `2b5b7fd`）
- Total Dependencies: 9
- Passed: 8
- Failed: 0
- Unclear / Missing: 0
- Deferred: 1（部署后真机 E2E）

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Runtime | 候选源码与 Python/pytest 解释器可用 | `git archive 2b5b7fd` 解到 `/tmp/run37_accept_work/candidate`；`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -V`；`PYTHONPATH=src python -c "import ushareiplay"` | Python 3.13.3；候选 `gesture_handler.py` 含 `_parse_bounds` / `_kept_row_indices` / bounds 对齐 | passed | None |
| RES-002 | Source | pre-fix 负向对照基线 | `git archive 07867f4` 解到 `/tmp/run37_accept_work/prefix`；探针直接运行 | prefix 快照探针 10/14（4 条失败均 RESIDUAL/跨屏真实重复）；端到端 38987（少记 35553）；见 `evidence/probe-snapshot-prefix.txt` / `probe-pipeline-prefix.txt` | passed | None |
| RES-003 | GitHub | PR #593 head 与候选一致 | `gh pr view 593 --json headRefOid,baseRefOid,body`；`git ls-remote origin refs/heads/fix/snapshot-overlap-physical-row-identity`；`git archive` 提交 | 三处均 `2b5b7fddaf71ae9ac4b72dee3a78ce7ffa7756c2`；base `07867f46b7136d12bcb6e0311368ac08a9cab269`；PR 首行 `Closes #592`；见 `evidence/candidate-binding.txt` | passed | None |
| RES-004 | Tooling | ruff / compileall 可用 | `uvx --python 3.13 --isolated ruff check --select F,E9` + `python -m compileall -q src` | 改动文件 All checks passed（RUFF_EXIT=0）；compileall exit 0；见 `evidence/ruff-compileall.txt` | passed | None |
| RES-005 | Remote access | herdr 机器可达 | `herdr machine list`；`herdr --machine ushare-play-103 pane list` | `ushare-play-103 tony@192.168.8.103 default enabled`；w1:pB / w1:p1 面板可见；见 `evidence/smoke-remote.txt` | passed | None |
| RES-006 | Remote service | 远端服务存活（只读观测） | `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；`pane read w1:pB --lines 12`；`process-info w1:p1` | w1:pB 进程 `bash ./run.sh` / `uv run ushareiplay` 存活；日志最新 `12-15 05:47:43 [I]send_playing_message`（05:48:37 读取，心跳新鲜）；w1:p1 Appium 进程存活；运行 pre-fix 生产构建 | passed | None |
| RES-007 | CI | PR #593 `Test` 检查（head `2b5b7fd`） | `gh pr view 593 --json statusCheckRollup,mergeStateStatus,mergeable` | `Test` = COMPLETED/SUCCESS（started 2026-12-14T21:32:46Z，completed 21:38:13Z）；`mergeStateStatus=CLEAN`、`mergeable=MERGEABLE`；见 `evidence/negative-diff-scan.txt` | passed | None |
| RES-008 | Live device / room | 真机补漏端到端复现（真实 bounds 位移校准 / 长时滚动窗口） | 远端仍运行 pre-fix 构建，本轮禁止部署/改远端/向房间发消息 | 无候选构建可测；无法在不部署的前提下触发候选 `chat_backfill` 真实礼物事件 | deferred | 合并部署后由下游节点按 AC-E2E 补验（方案见 execution-report.md §AC-E2E） |
| RES-009 | CI/runtime | 启动自检可执行（导入、配置加载） | 导入 `ushareiplay.__main__` + `ConfigLoader().load_config('config.yaml')` | 导入 ok、run callable；config load ok（10 个顶层键）；STARTUP_EXIT=0；见 `evidence/startup-selfcheck.txt` | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无（任务书 AC-RESIDUAL-2 的 critical 次数文字与 74540 热力值算术不一致，见执行报告 §口径说明；按热力值主判据与逐行派发计数执行）
- Real-device/room E2E: 需要部署候选构建到远端且真实触发礼物补漏；本轮边界禁止部署与操作房间 → deferred，不伪造通过。

## Exit Gate Verification
- All required dependencies passed: [x] Yes（离线执行范围；CI 与启动自检已复查）
- Ready for User Document Review: [x] Yes  [ ] No
