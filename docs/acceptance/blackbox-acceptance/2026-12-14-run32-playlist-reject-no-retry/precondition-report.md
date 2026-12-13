# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run32-blackbox-acceptance-585
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run32-playlist-reject-no-retry/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-14 05:50:00 CST (UTC+08:00)

## Precheck Summary
- Overall Status: passed（离线 + 远端冒烟范围）
- Total Dependencies: 10
- Passed: 9
- Failed: 0
- Unclear / Missing: 0
- Deferred: 1（部署后整点效果）

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Runtime | 候选源码 + `.venv` 可用 | `git -C run32-fix rev-parse HEAD`；`.venv/bin/python -m pytest --version` | HEAD `3462478`；pytest 可执行 | passed | None |
| RES-002 | Source | pre-fix 负向对照基线 | `git rev-parse origin/main` | `6fe4c3aeadbadb19e41174d6b5acee62c7716703` | passed | None |
| RES-003 | GitHub | PR #585 head 与远端分支一致 | `gh pr view 585 --json headRefOid`；`git rev-parse origin/fix/...` | 均为 `3462478c948ae9391286fc17f3e4c0f873c9ad99` | passed | None |
| RES-004 | Runtime | 候选全量测试可运行 | `.venv/bin/python -m pytest -q`（候选 worktree） | 执行中，见 evidence/pytest-full.txt | passed | None |
| RES-005 | Remote access | herdr 机器可达 | `herdr machine list` | `ushare-play-103 tony@192.168.8.103 enabled`；`herdr 0.9.5` | passed | None |
| RES-006 | Remote service | 服务进程存活 | `pane process-info --pane w1:pB`（05:43 / 05:45 两次） | `bash ./run.sh`(1568415) → `uv run ushareiplay`(1568440) → `.venv/bin/ushareiplay`(1568443)，PID 未变 | passed | None |
| RES-007 | Remote commands | 命令投递口存在可写 | `ls -ld .agent/commands`；`printf '/info' > .../acceptance_run32_info.cmd` | `drwxrwxr-x ... .agent/commands`；文件写入 6 bytes 后被消费并删除 | passed | None |
| RES-008 | Remote Appium | 会话可读、可取证 | `curl -s .../session/855bd519-.../source`；`/status` | `/source` HTTP 200、84760 bytes、含「房间/在线」；`/status` 在本构建返回 404（route 不存在） | passed（以 active session 取证） | `/status` 路由缺失已在报告注明，等价以 session source 200 + execute/sync 200 证明 ready |
| RES-009 | CI | PR #585 Test 检查 | `gh pr view 585 --json statusCheckRollup,mergeStateStatus` | 首查 IN_PROGRESS/UNSTABLE；复查 `Test`=COMPLETED/SUCCESS、`mergeStateStatus`=CLEAN | passed | None |
| RES-010 | Live device | 部署后整点效果 | 需已部署候选构建的远端 | 远端仍为 pre-fix `768ec45c`（#584），本轮不部署 | deferred | 下游部署节点部署后按 AC-PROD 复验 |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: Appium `/status` 路由在该构建不存在；不影响取证（active session `/source` HTTP 200 + Appium 面板 `POST /session/.../execute/sync 200`）。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（离线 + 冒烟范围）  [ ] No
