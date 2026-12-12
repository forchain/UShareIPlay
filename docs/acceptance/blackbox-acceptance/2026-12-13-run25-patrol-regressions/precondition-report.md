# Precondition Check Report — run25 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run25-blackbox-acceptance-580
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-13 01:14:53 CST

## Precheck Summary
- Overall Status: passed（离线验收范围）
- Total Dependencies: 8
- Passed: 6
- Failed: 0
- Deferred / Not required for offline: 2（真机设备、远端部署日志）

> 说明：本 gate 的离线 AC 不依赖真机；真机与部署日志是 deferred AC 的依赖，
> 在验收 worktree 中不可用，不阻塞离线执行，但会导致总结论为 `partially passed`。

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Source | 独立 acceptance worktree，基于 PR head | `git rev-parse HEAD` / `git worktree list` | `8066dd675be45e52dc64a3023baf54a5446ee11a`；`run25-accept` 与 `run25-fix` 为两个独立 worktree | passed | None |
| RES-002 | Git | 验收分支不是 PR head，可切换到 head 推送 | `git rev-parse --abbrev-ref HEAD` | `run25-accept`；后续仅 `git push origin HEAD:fix/run25-patrol-regressions` | passed | None |
| RES-003 | Python | 可导入本 worktree 的生产代码 | `PYTHONPATH=$PWD/src python -c "import ushareiplay"` | `/Volumes/Data/orca/workspaces/UShareIPlay/run25-accept/src/ushareiplay/__init__.py` | passed | None |
| RES-004 | Test runner | pytest 可用 | `.venv/bin/pytest --version` | `pytest 9.0.2`（Python 3.13.3） | passed | None |
| RES-005 | Config | 基线配置可读 | `test -r config.yaml` | readable | passed | None |
| RES-006 | Config | 本地覆盖可用（机制） | `test -e config.local.yaml` + 临时目录探针 | worktree 中 absent；探针临时创建 base/local 并验证覆盖 | passed | None |
| RES-007 | Device | 真机 Appium / Soul App | 无（验收 worker 不 attach 真机） | unavailable in acceptance worktree | deferred | 由部署任务在部署后复核 P1B4/P1C5/P2B/P3C/SMOKE6 |
| RES-008 | Logs | 生产 24h 日志只读证据 | 无（不读取远端） | unavailable in acceptance worktree | deferred | 由部署任务在部署后按同口径 grep |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无（离线验收不需要）。
- Network / Access failures: 无（未访问远端）。
- Unclear scope / requirements: 无；范围以 `COORDINATOR-NOTES.md` 与 `run25-fix-scope.md` 为准。
- Explicit non-blocking gaps: 真机与生产日志不可用，已写进 deferred 清单，不伪造成 passed。

## Exit Gate Verification
- All required offline dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（离线 gate 已按派发任务批准）
- Re-probe needed: 推送验收产物后，CI 会重新运行；CI 结果单独记录在 execution-report。
