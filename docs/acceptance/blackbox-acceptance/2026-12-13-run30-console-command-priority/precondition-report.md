# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run30-blackbox-acceptance-584
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-13 22:53:22 CST (UTC+08:00)

## Precheck Summary
- Overall Status: passed（离线验收范围）
- Total Dependencies: 7
- Passed: 6
- Failed: 0
- Unclear / Missing: 0
- Deferred（真机）: 1

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Runtime | Python / pytest 可用 | `.venv/bin/python --version` / `.venv/bin/pytest --version` | `Python 3.13.5`；`pytest 9.0.2` | passed | None |
| RES-002 | Source | PR head 检出 | `git rev-parse HEAD` | `a8e88f03a1d75472f1603bb6c8af8d57550a59ad`（PR #584 head） | passed | None |
| RES-003 | Source | pre-fix 负向对照 | `git rev-parse origin/main` + `PYTHONPATH=/Volumes/Data/github.com/forchain/UShareIPlay/src` | `149e1f4ff09a73f9736bb83b646e66fa94393045` | passed | None |
| RES-004 | Runtime | 全量测试可运行 | `PYTHONPATH=src .venv/bin/python -m pytest -q` | `3237 passed in 287.35s`，exit 0（evidence/pytest-full.txt） | passed | None |
| RES-005 | Runtime | 冒烟面可运行 | 8 文件 pytest | `112 passed in 2.10s`（evidence/pytest-smoke-surfaces.txt） | passed | None |
| RES-006 | CI | PR 检查 | `gh pr view 584 --json statusCheckRollup,mergeStateStatus` | `Test` = COMPLETED/SUCCESS；mergeState = CLEAN | passed | None |
| RES-007 | Live device | 真机 24h 时序 | 需要已部署修复的远端服务 | 远端仍为 pre-fix 构建，本轮不注入控制台命令 | deferred | 部署任务部署后按 AC-PROD 复核 |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（离线范围）  [ ] No
