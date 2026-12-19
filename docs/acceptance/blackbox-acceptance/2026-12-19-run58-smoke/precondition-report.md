# Precondition Check Report — run58 生产构建只读冒烟验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run58-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/acceptance-contract.md
- check_timestamp: 2026-12-19 10:22–10:27 CST

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 9
- Passed: 9
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Git (local) | 主工作区干净基线、origin/main 可读 | `git fetch origin --prune`；`git rev-parse HEAD`/`origin/main`；`git ls-remote origin refs/heads/main`；`git status --short` | HEAD = origin/main = `c6b9550179a2b12f92b0521cd72bcd752a35e0c5`（`docs: 归档 run57 巡检报告`）；唯一 untracked 为 `docs/patrol/run58-health-report.md`、`docs/patrol/run58-patrol-report.md` 与 `.commandcode/`；`evidence/local-main-check.txt` | passed | None |
| RES-002 | Git / PR | 无待合并修复 PR、无 run58 修复分支/worktree | `gh pr list --state all --limit 10`；`git branch -vv`/`git branch -a` grep run58；`git worktree list`；`ls /Volumes/Data/orca/workspaces/UShareIPlay/` | 最新 PR 为 #598（run57，MERGED）；无 run58 PR / 分支 / worktree；worktree 仅主工作区；worktrees 目录仅 `anchovy`/`logs`/`spec477-notes` | passed | None |
| RES-003 | GitHub account | `gh` 活跃账号 = `origin` 用户名 `forchain` | `gh auth status` | active `forchain`；非活跃 `OutlierChainer`；`origin` = `https://github.com/forchain/UShareIPlay` | passed | None |
| RES-004 | Issue tracker | open / ready-for-agent 查询可用 | `gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,assignees,labels`；`--assignee forchain --state open --label ready-for-agent --json number,title` | 两个查询均输出 `[]`；`evidence/local-main-check.txt` | passed | None |
| RES-005 | Orca orchestration | 上游 patrol dispatch 已退出、终端释放；run58-fix 不存在活动 dispatch | `orca orchestration worker-list --environment local --json`（过滤本节点与 patrol） | `ctx_7a5e32b4cad4`（task `task_d222e9206283`）`state=succeeded` / `liveness=exited` / `terminalState=released`；本节点 `ctx_6c791a328ecc` `state=ready` / `liveness=live` / `terminalState=active`；未见活动 run58-fix dispatch（协调者邮件：fix 已 `failed / cancelled`）；`evidence/worker-list.txt` | passed | None |
| RES-006 | Remote access | herdr machine `ushare-play-103` 面板可读；`w1:pA` 为仓库 shell | `herdr --machine ushare-play-103 pane list` | 10 面板与 run57/run58 巡检一致：`w1:p1`(`./appium.sh`)、`w1:pB`(`cd ... && bash ./run.sh`, focused)、`w1:pA`(仓库 shell)、`w1:p3`(`tail -f ../logs/chat.log`)、`w1:p5`/`w1:pC`(logs)、`w1:p6`(sqlite_web)、`w1:p9`、`w2:p1` | passed | None |
| RES-007 | Remote build identity | 远端 HEAD = 最新 `origin/main`（`52e2f00`），无落后 | 远端只读脚本 `/tmp/run58acc_snap.sh` → `/tmp/run58acc_snap1.out`（远端 `2026-12-19 10:24:05 CST`）与 `snap2.out`（`10:26:56 CST`），仅注入 `w1:pA` | 两次快照：`git rev-parse HEAD` = `52e2f00f154c25c1f41e8eb6b9196290e27c913a`；分支 `main`；`git rev-parse origin/main` = 同；`git log -1 --oneline` = `52e2f00f fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避 (#598)`；`git status --short` = ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（与 run57/run58 巡检一致）；`git worktree list` 仅远端主工作区；`evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt` | passed | None |
| RES-008 | Production service | SharePlay 三件套 / Appium / adb / 日志可读 | 同上快照（`ps`、`curl`、`adb devices`、`wc`/`stat`/`grep`/`tail`、`status.json`、`events.jsonl`、`room_state.json`） | SharePlay PIDs `3334672`（`bash ./run.sh`，`Sat Dec 19 06:06:23 2026`）、`3334700`（`uv run ushareiplay`，06:06:24）、`3334703`（python ushareiplay，06:06:24）；Appium PIDs `2880692/2880695`（`Thu Dec 17 22:08:50 2026` 起），`HTTP_CODE=200`、`ready:true` v2.13.1；adb `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device`；主日志 `UShareIPlay.log` 1419 行/122629 B/mtime `10:24:00`；`events.jsonl` 目录 `artifacts/20261219-060627-94198657/` 可读；`status.json` 可读；`room_state.json` 可读 | passed | None |
| RES-009 | Local evidence chain | 本地可写入验收制品与 docs 目录 | `mkdir -p docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/evidence`；复制远端输出并解码校验 | 证据文件 11 个（含脚本与快照/探针输出）大小与远端一致（snap1 9545 B、snap2 9602 B、probe1 17688 B、probe2 24184 B、probe3 8565 B） | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无；协调者已明确「判定 B → 无修复分支 → 不合并、不部署」，本轮以只读冒烟验收 + 归档 + 收尾为范围；难重现/无样本项（#598 超时/退避/ctx、run54 #3/#1、#596 markers、脚本化 E2E）由契约标为 DEFER。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（任务书 yolo 免审批，按协调者指令自行判定）  [ ] No (Blocked)
