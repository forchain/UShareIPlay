# Precondition Check Report — run67 生产构建只读冒烟验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run67-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/acceptance-contract.md
- check_timestamp: 2026-12-21 09:02–09:09 CST

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 10
- Passed: 10
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Git (local) | 主工作区基线、`origin/main` 与生产构建差集可读 | `git rev-parse HEAD origin/main`；`git log --oneline e3f8145..origin/main`；`git diff --name-only e3f8145..origin/main`；`git ls-remote origin refs/heads/main`；`git tag --points-at e3f8145`；`git status --short`；`git worktree list` | HEAD = origin/main = `d98a3e3f152f1e920ad37090b7ba05184ce4bb3b`（`docs: 归档 run66 巡检收尾报告`）；`e3f8145..origin/main` 仅 `d98a3e3 docs: 归档 run66 巡检收尾报告`、`345f996 docs: 归档 run66 巡检与验收报告`（纯 docs，`git diff --name-only` 29 个文件均在 `docs/` 下）；`ls-remote` 同 SHA；tag `v0.354.2` → `e3f8145`；worktree 仅主工作区；untracked：`.commandcode/`、既有 `docs/patrol/run67-health-report.md` / `run67-patrol-report.md`、新建 acceptance 目录；`evidence/local-main-check.txt` | passed | None |
| RES-002 | Git / PR | 无待合并修复 PR、无 run67 修复分支/worktree | `gh pr list --state open --json number,title,headRefName`；`git worktree list` | `gh pr list` → `[]`；本地 worktree 仅主工作区；任务书明确 `run67 修复`（task `task_206ca69d113d`）已由编排者置为 `failed / cancelled`（判定 B → 无修复任务），未启动、未寻找其分支/worktree；`run67 PR/验收/部署/收尾` 预建节点已作废 | passed | None |
| RES-003 | GitHub account | `gh` 可执行只读查询；记录活跃账号 | `gh auth status`；`gh api user --jq .login` | 活跃账号 `OutlierChainer`（`forchain` 已登录但非 active；按纪律未切换账号）；`evidence/local-main-check.txt` | passed | None |
| RES-004 | Issue tracker | open / ready-for-agent 查询可用 | `gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels,assignees`；`--assignee forchain --label ready-for-agent --state open`；`--label ready-for-agent --state open --json number,title,labels,assignees` | 三个查询均为空/`[]`（查询时点 2026-12-21 09:02:48–09:03:00 CST）；`evidence/local-main-check.txt` | passed | None |
| RES-005 | Orca orchestration | 本节点为唯一活动验收 worker；上游 patrol 已退出（判定 B）；`run67 修复` 不活动 | 任务书 / 编排消息（本节点 task `task_1ab714155c0a` / dispatch `ctx_8204eb8bf475`，run `run_f366bc761925`；上游 patrol task `task_88f7ae08e344` / dispatch `ctx_60ee813ec7ff`，判定 B；`run67 修复` task `task_206ca69d113d` 已置 `failed / cancelled`） | 本节点单 worker 自执行，无子 agent、无 helper worker；未启动修复任务 | passed | None |
| RES-006 | Remote access | herdr machine `ushare-play-103` 面板可读；存在仓库 shell 面板 | `herdr --machine ushare-play-103 pane list`（实时 08:59 CST）；`pane read w1:pA` 确认 shell 提示符 | 9 面板与上游巡检一致：`w1:p1`(`./appium.sh`)、`w1:pB`(`bash ./run.sh`)、`w1:pA`(仓库 shell，唯一注入目标)、`w1:p9`(仓库 shell，未触碰)、`w1:p3`(`tail -f ../logs/chat.log`)、`w1:p5`/`w1:pC`(logs)、`w1:p6`(sqlite_web)、`w2:p1`(ChainerTrader)；按 cwd + 标题实时确认，未用旧 id 记忆；未触碰服务/Appium/tail/sqlite 面板 | passed | None |
| RES-007 | Remote build identity | 远端 HEAD = 最新生产提交 `e3f8145`，dirty 项仅既有 | 独立探针 `/tmp/run67_smoke_snap.sh`（base64 上传，输出 `/tmp/run67_smoke_snap1.out` / `snap2.out`），仅注入 `w1:pA` | 快照 1（09:02:20 CST）：HEAD=`e3f814592f78e2a6c4927d9aa035f3ff929bf200`、分支 `main`、`git log -1` = `e3f81459 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`、tag `v0.354.2`、远端 `origin/main` ref=`e3f8145`（远端未 fetch docs 归档提交，属既定行为）、`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（保持原样）、`git worktree list` 仅远端主工作区；`evidence/remote-snap1-090220.txt` | passed | None |
| RES-008 | Production service | SharePlay / Appium / adb / 日志 / events / status 可读 | 同上快照（`ps`、`curl`、`adb devices` + 探活、`wc`/`stat`/`grep`/`sha256sum`/python3 流式读 events、`status.json`、`room_state.json`） | 快照 1：SharePlay PIDs `3953686`（`bash ./run.sh`，Mon Dec 21 01:25:20）、`3953714`（`uv run ushareiplay`，01:25:21）、`3953717`（python ushareiplay，01:25:21）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50），HTTP 200、`ready:true` v2.13.1；uiautomator2 adb PID `3954586`（logcat，01:28:35）、`3954614`（instrument，01:28:38）；adb `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device`，探活 rc=0（93ms / 92ms）；主日志 1866 行 / 169229 B / mtime 09:01:27（D706 I945 C30 E1 NONE181 W3，TB1）；`chat.log` 247 行 / 19033 B / mtime 09:01:43；events `artifacts/20261221-012522-095e1a05/events.jsonl` 45057 条全 INFO；`status.json` ts 09:02:21 `InChatReady`/双锚点/`ui_lock:unlocked`/`queue_size:0`/`FM15321640`×2/`timers_running:true`；`room_state.json` 27 B `71a68c…` mtime 12-20 10:23:36 | passed | None |
| RES-009 | Remote source-of-truth evidence | events 结构可解析（`event`/`level`/`ts`/`ctx`） | 探针 python3 流式逐行解析 `artifacts/20261221-012522-095e1a05/events.jsonl`；打印 levels / event counts / recovery / command / screen / gap | 45057 条全部成功解析，levels `{'INFO': 45057}`；`state.ready`=14973、last 09:02:21、max gap 174s、>300=0；command.result 16（15 success / 1 业务拒绝）；screen 16 全 true / 0 false；reinit/recovery 事件与 `dispatch_s=0.0` 明细可读；`evidence/remote-snap1-090220.txt` | passed | None |
| RES-010 | Local evidence chain | 本地可写入验收制品与 docs 目录 | `mkdir -p docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/evidence`、`probes/`；写出探针脚本、local-main-check、快照输出 | 已写入 `probes/snapshot-probe.sh`、`probes/context-probe.sh`、`evidence/local-main-check.txt`、`evidence/remote-snap1-090220.txt`、`evidence/context-probe-090341.txt`（快照 2 `evidence/remote-snap2-090805.txt` 于 09:08:05–07 写入） | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无；任务书明确判定 B → 无修复分支 → 不合并、不部署，只读冒烟 + 构建核对 + issue 复核 + 产出制品（不提交）；无生产样本项由契约标为 DEFER；Timer 当前 `timers_running: true` 为操作者正常运营态，按已知状态核对，不代做任何 Timer 操作。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（任务书授权，自行判定）  [ ] No (Blocked)
