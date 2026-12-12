# Precondition Check Report — run 21 候选构建黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run21-playlist-stale-and-owner-seat
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run21-playlist-stale-and-owner-seat/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）
- check_timestamp: 2026-12-12 11:07:20 CST（基线）～ 11:09:35 CST（候选就绪）

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 9
- Passed: 9
- Failed: 0
- Unclear / Missing: 0

## Deployment Identity（基线 vs 候选）

| 项 | 基线（部署前） | 候选（部署后） |
| --- | --- | --- |
| 远端 HEAD | `ff85aeb9` `fix(seat): 名片多等渲染再取名，暂停与重试不再刷假 ERROR (#575)` | `90e241b1` `fix(run21): 歌单读取 stale 就重找，陪座不再点自己的群主座` |
| 远端分支 | `main` | `candidate/run21`（= PR #576 头提交） |
| 工作树状态 | ` M appium.sh` | ` M appium.sh`（保留，未提交/未丢弃） |
| 服务日志文件 | `UShareIPlay.log`（部署前 1604 行，02:11:03 → 11:07:43）→ 轮转为 **`UShareIPlay_2026-12-12_11-07-43.log`** | **`UShareIPlay.log`**（11:09:08 起，新进程） |
| 服务进程 | `901293 bash ./run.sh` / `901320 uv run ushareiplay` / `901323 .../ushareiplay` | `1059742 bash ./run.sh` / `1059768 uv run ushareiplay` / `1059771 .../ushareiplay` |
| 观测时刻 | 2026-12-12 11:07:20 CST | 2026-12-12 11:09:35 CST |
| 房间 | `FM15321640`（启动日志 11:09:10 `Room verified at startup: FM15321640`） | 同左 |

> 部署动作：11:07:2x 在 `w1:pB` Ctrl-C 停旧服务（11:07:43 打印 `Application stopped`）；11:08:43 `git fetch` + `git checkout -B candidate/run21 origin/candidate/run21`（输出 `Switched to a new branch 'candidate/run21'`，`M appium.sh` 保留）；11:09:08 新候选进程开始写 `UShareIPlay.log`。全程未 `reset --hard`、未动其它面板。

## Dependency Verification Matrix

| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Deployment | PR 头提交成为远端候选分支 | 本地 `git push origin refs/heads/fix/run21-playlist-stale-and-confirm-seat:refs/heads/candidate/run21`；`git ls-remote origin refs/heads/candidate/run21` | `* [new branch] ... -> candidate/run21`；`90e241b1e5ab7ff0a54629641c44f5c1d7f96e1d refs/heads/candidate/run21` | passed | 无 |
| RES-002 | Deployment | 远端 candidate 分支可用 | `w1:pA`：`git fetch origin` + `git checkout -B candidate/run21 origin/candidate/run21` | `From https://github.com/forchain/UShareIPlay`；`Switched to a new branch 'candidate/run21'` | passed | 无 |
| RES-003 | Deployment | 远端工作树本地改动保留 | `git status --short`（部署前/后） | 两次均为 ` M appium.sh`；未提交、未丢弃 | passed | 无 |
| RES-004 | Process | 旧服务已停、候选服务已起 | `pgrep -af 'ushareiplay\|run.sh'`；旧 PID `kill` 前 `ps -o pid,stat,cmd` | 旧 901293/901320/901323 已 `STOPPED`；候选 1059742/1059768/1059771 运行中 | passed | 无 |
| RES-005 | Logs | 基线日志可读且已轮转 | `wc -l`、`head -1`、`tail -1` `UShareIPlay_2026-12-12_11-07-43.log` | `1604` 行；首行 `12-12 02:11:03 [D]__init__:24`；末行 `12-12 11:07:43 [I]stop:401 - Application stopped` | passed | 无 |
| RES-006 | Logs | 候选日志正在写入 | `wc -l`、`head -1`、`tail -1` `UShareIPlay.log` | 首行 `12-12 11:09:08 [D]__init__:24`；11:09:35 时 89 行；持续增长 | passed | 无 |
| RES-007 | Third-party service | Appium 可用、真机会话存活 | `curl -m 5 -o /dev/null -w 'HTTP=%{http_code}' http://127.0.0.1:4723/status`；`/sessions` | `status_HTTP=200`；session `9a20cc7d-f99c-455d-a12b-a389137d2e5e`，device `10.147.18.245:5555`，`platformVersion 10` | passed | 无 |
| RES-008 | Write channel | 静默命令 spool 可写、无残留 | `ls -la .agent/commands`；投递后复查 | 目录存在且可写；投递后均被消费；执行结束复查 `total 8`（仅 `.`/`..`，无 `.cmd` 残留） | passed | 无 |
| RES-009 | Build identity | 远端 HEAD == 候选提交 | `git --no-pager log --oneline -1`；`git branch --show-current` | `90e241b1 (HEAD -> candidate/run21, origin/fix/run21-playlist-stale-and-confirm-seat, origin/candidate/run21) ...`；分支 `candidate/run21` | passed | 无 |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无；N1 的 force majeure 口径已在 acceptance-contract.md 中预先写明。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（用户指令已预先授权本任务按契约执行，不需要再次回问）  [ ] No (Blocked)
