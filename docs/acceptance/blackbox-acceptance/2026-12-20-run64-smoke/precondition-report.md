# Precondition Check Report — run64 生产构建只读冒烟验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run64-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/acceptance-contract.md
- check_timestamp: 2026-12-20 15:40–15:49 CST

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 10
- Passed: 10
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Git (local) | 主工作区基线、`origin/main` 与构建差集可读 | `git rev-parse HEAD origin/main c0b9bfb`；`git log --oneline c0b9bfb..origin/main`；`git ls-remote origin refs/heads/main`；`git status --short`；`git worktree list`；`git tag --points-at c0b9bfb` | HEAD = origin/main = `40a6a687ac5c15f0658805407955fe26086d4b25`（`docs: 归档 run63 巡检的健康、复核与部署报告`）；`c0b9bfb..origin/main` 仅 `40a6a68 docs: 归档 run63 巡检的健康、复核与部署报告`（纯 docs）；`ls-remote` 同 SHA；tag `v0.352.4` → `c0b9bfb`；worktree 仅主工作区；untracked：`.commandcode/`、`docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/`、`docs/patrol/run64-health-report.md`、`docs/patrol/run64-patrol-report.md`；`evidence/local-main-check.txt` | passed | None |
| RES-002 | Git / PR | 无待合并修复 PR、无 run64 修复分支/worktree | `gh pr list --state open --json number,title,headRefName`；`git worktree list` | `gh pr list` → `[]`；本地 worktree 仅主工作区；任务书明确 `run64 修复`（`task_079c1bb8d143`）已 `failed / cancelled`（未启动、未寻找其分支/worktree） | passed | None |
| RES-003 | GitHub account | `gh` 可执行只读查询；记录活跃账号 | `gh auth status`；`gh api user --jq .login` | 活跃账号 `OutlierChainer`（`forchain` 已登录但非 active；按纪律未切换账号）；仓库 PUBLIC，公开查询结果一致；`evidence/local-main-check.txt` | passed | None |
| RES-004 | Issue tracker | open / ready-for-agent 查询可用 | `gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels,assignees`；`--assignee forchain --label ready-for-agent --state open`；`--label ready-for-agent --state open` | 三个查询均为空/`[]`（查询时点 2026-12-20 15:42:38 CST）；`evidence/local-main-check.txt` | passed | None |
| RES-005 | Orca orchestration | 本节点为唯一活动验收 worker；上游 patrol 已退出（判定 B）；`run64 修复` 不活动 | 任务书与上游报告（巡检 task `task_da82e702b4db` / `ctx_83721c2db180`，判定 B；`run64 修复` task `task_079c1bb8d143` 已置 `failed / cancelled`） | 本节点 `task_af88658a1a68` / `ctx_cdb8e7c1d49d`；无子 agent，无修复 worker 启动 | passed | None |
| RES-006 | Remote access | herdr machine `ushare-play-103` 面板可读；存在仓库 shell 面板 | `herdr --machine ushare-play-103 pane list`（实时） | 9 面板与上游巡检一致：`w1:p1`(`./appium.sh`)、`w1:pB`(`bash ./run.sh`)、`w1:pA`(仓库 shell，唯一注入目标)、`w1:p9`(仓库 shell，未触碰)、`w1:p3`(`tail -f ../logs/chat.log`)、`w1:p5`/`w1:pC`(logs)、`w1:p6`(sqlite_web)、`w2:p1`(ChainerTrader)；按 cwd + 标题实时确认，未用旧 id 记忆；`pane read w1:pA` 确认 shell 提示符 | passed | None |
| RES-007 | Remote build identity | 远端 HEAD = 最新生产提交 `c0b9bfb`，dirty 项仅既有 | 独立探针脚本 `/tmp/run64acc_snap.sh`（base64 上传，输出 `/tmp/run64acc_snap1.out` / `snap2.out`），仅注入 `w1:pA` | 快照 1（15:42:42 CST）：HEAD=`c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`、分支 `main`、`log -1` = `#605`、tag `v0.352.4`、远端 `origin/main` ref=`c0b9bfb`（远端未 fetch docs 提交，属既定行为）、`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（保持原样）、`git worktree list` 仅远端主工作区；`evidence/remote-snap1-154242.txt`（快照 2 同项见执行报告） | passed | None |
| RES-008 | Production service | SharePlay / Appium / adb / 日志 / events / status 可读 | 同上快照（`ps`、`curl`、`adb devices`、`wc`/`stat`/`grep`/`awk`/`sha256sum`/python3 读 events、`status.json`、`room_state.json`） | 快照 1：SharePlay PIDs `3752640`（`bash ./run.sh`，Sun Dec 20 11:47:05）、`3752661`（`uv run ushareiplay`，11:47:06）、`3752664`（python ushareiplay，11:47:06）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50），HTTP 200、`ready:true` v2.13.1；uiautomator2 PID `3752720`（11:47:12）；adb `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device`；主日志 1643 行 / 146382 B / mtime 15:40:14；`chat.log` 216 行 / 16894 B / mtime 15:41:10；events `artifacts/20261220-114709-6ce7c764/events.jsonl` 23070 条全 INFO；`status.json` ts 15:42:42 `InChatReady`/双锚点/`FM15321640`/`timers_running:false`；`room_state.json` 27 B `71a68c…` mtime 10:23:36 | passed | None |
| RES-009 | Remote source-of-truth evidence | events 结构可解析（`event`/`level`/`ts`/`ctx`） | `/tmp/run64acc_schema.sh` 只读检查最新 artifacts 与 events 首行/keys | LATEST=`artifacts/20261220-114709-6ce7c764`；events 每行含 `schema_version,ts,level,event,run_id,ctx`；`status.json` 可读 | passed | None |
| RES-010 | Local evidence chain | 本地可写入验收制品与 docs 目录 | `mkdir -p docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/evidence`；写出制品与证据文件 | 证据文件：`snapshot-script.sh`、`local-main-check.txt`、`remote-snap1-154242.txt`、`remote-snap2-154757.txt`、`context-probe-154423.txt`；均写入成功 | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无；任务书明确判定 B → 无修复分支 → 不合并、不部署，只读冒烟 + 构建核对 + issue 复核 + 产出制品（不提交）；无生产样本项由契约标为 DEFER；Timer 当前 `timers_running=false` 属操作者 13:41:54 `/timer stop` 主动停用，作为已知状态核对。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（任务书授权，自行判定）  [ ] No (Blocked)
