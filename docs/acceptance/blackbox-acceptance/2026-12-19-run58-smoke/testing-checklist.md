# Testing Checklist — run58 生产构建只读冒烟验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run58-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-BUILD | AC-BUILD | 确认远端生产构建 = 最新 `origin/main`，无落后/无待部署变更 | 本地主工作区；herdr `ushare-play-103` `w1:pA`；只读脚本 `/tmp/run58acc_snap.sh` | 本地 `git fetch origin --prune`、`rev-parse`、`ls-remote`、`gh pr list`、`git branch/worktree`；远端脚本打印 `git rev-parse HEAD`/`origin/main`/`git log -1`/`git status --short`/`git worktree list` | 远端 HEAD = 远端 origin/main = 本地 origin/main = `52e2f00f154c25c1f41e8eb6b9196290e27c913a`；脏项仅既有 ` M appium.sh`、`?? 200/260/300`；无 open PR、无 run58 分支/worktree | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt`、`evidence/local-main-check.txt` | HEAD 落后/不一致 → 立即停止并 worker_done 报告，不自行部署 | passed |
| TEST-HEALTH | AC-HEALTH | 确认 SharePlay、Appium、adb、日志均健康且持续推进 | 同上；两次快照（远端 10:24:05 / 10:26:56，间隔 2m51s） | 远端脚本 `ps -eo pid,lstart,etime,cmd`、`curl http://127.0.0.1:4723/status`、`adb devices -l`、`wc/stat UShareIPlay.log`、`ls -lt logs` | PIDs `3334672/3334700/3334703`（06:06:23–24 起）两次未变；Appium HTTP 200 `ready:true` v2.13.1（PIDs `2880692/2880695` 未变）；adb 双设备 `device`；主日志 1419→1496 行 / mtime 10:24:00→10:26:32；chat.log 133→142 行 | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt` | 发现停机 → 按健康检查恢复顺序并记录证据（本轮未发生）；仅报告不改 | passed |
| TEST-LOG | AC-LOG | 确认无 reinit/timeout/recovery 失败、无 Traceback、无停机标记；新 W/E 可逐条归因 | 同上；只读探针 1/2/3 打印全部 W/E 行、events 计数、status.json | 远端脚本统计主日志 W/E/TB/STOPPED/PAUSED；探针列出全部 W/E 行号与时间戳；python 统计 `events.jsonl` 事件计数；读取 `status.json` | 两次快照 W=19 E=1 TB=0 STOPPED=0 PAUSED=0 且计数不变；events `reinit.start/ok/error=0/0/0`、`request_timeout=0`、`recovery.failed=0`、`recovery.retry_failed=0`、`state.ready` 8383→8453、`command.result`=20；`status.json` `ui_lock=unlocked`、`queue_size=0`、`party_id_current/target=FM15321640`、`timers_running=true`；新增 16 W + 1 E 全部落在 10:14:36–10:20:48 且可归因（见 TEST-ROOM/TEST-MSG/TEST-SEAT） | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt`、`evidence/probe1-w-e-and-events-102433.txt`、`evidence/probe2-w-e-full-and-end-recreate-102508.txt`、`evidence/probe3-post-recreate-context-102547.txt` | 出现未归因 E/TB/停机 → 记录并评估是否影响 PASS | passed |
| TEST-ROOM | AC-SMOKE-ROOM | 冒烟：房间生命周期/进房（观察窗真实用户 `:end` → 自动重建） | 观察窗 10:14–10:27；只读主日志、events、room_state | 读取 10:15:20–10:17:30 主日志（全级别）与 events（10:13:50–10:18:00）；读取 `data/room_state.json` 元数据 | 10:15:25 用户 `:end` → `end_party_ui` 退房/确认结束（10:15:34–36）→ `party_ended`（10:15:57）→ 进派对大厅 → 搜索旧房「派对关闭了」（10:16:04）→ 创建新房（10:16:09）→ 默认 notice 设置成功（10:16:15）→ 房主入座 `Owner successfully seated`（10:16:29）→ `Room ID updated: None -> FM15321640` / `Room verified at room_id_event: FM15321640`（10:16:31）；`room_state.json` 内容 `{"expected_party_id": null}`（27 B，sha256 `71a68c…`）未变，mtime 更新为 `10:16:09` | `evidence/probe2-w-e-full-and-end-recreate-102508.txt`、`evidence/probe1-w-e-and-events-102433.txt`、`evidence/remote-snap2-102656.txt` | 重建失败/房间异常 → 记录并评估 PASS 判定 | passed |
| TEST-MSG | AC-SMOKE-MSG | 冒烟：消息/命令链路（含 `:end` 后响应发送观察项） | 同上 | 读取 events `command.*`/`message.dispatch.*`；主日志 `send_message`/`execute_command_messages`/`execute`/`set_title`/`_flush_row` | `:end`：`command.received`→`dispatch`→`result success:true`（10:15:36）；`/keyword run 旋律`（10:16:30）与 `/playlist  振奋人心/能量条已拉满`（10:17:13）均 `success:true`，`Playback started`；标题 `振奋人心` 更新成功（10:25:33）并发送系统消息（10:25:36）；主题更新被限频（10:18:34 `Update topic too frequently`，`_flush_row` 排程 5 分钟重试）；`:end` 后响应消息发送：`[E] send_message:174 cannot find input box`（10:15:49）+ `message.dispatch.screen sent:false`（10:15:50），不改变 `command.result success:true`；chat.log 持续推进 | 同上、`evidence/probe3-post-recreate-context-102547.txt` | 命令失败/消息链路阻断 → 记录并评估 PASS 判定 | passed（含观察项） |
| TEST-SEAT | AC-SMOKE-SEAT | 冒烟：座位观测/入座/重扫自愈/seat 命令 | 同上 | 读取主日志座位相关行（`FocusSeatObservation`、`expand/collapse`、`seat` 命令结果） | 多轮 `FocusSeatObservation` 布局正常；自动邀请/座检瞬态自愈（`已关闭邀请入座弹窗`、`Collapsed seat panel`）；用户 `seat` 命令业务拒绝 `Failed to apply for seat, because User Macaron has no empty adjacent seat` 为 silent INFO；观察窗内座位链路无 E | `evidence/probe1-w-e-and-events-102433.txt`、`evidence/probe2-w-e-full-and-end-recreate-102508.txt`、`evidence/probe3-post-recreate-context-102547.txt` | 座位功能异常 → 记录并评估 | passed |
| TEST-TIMER | AC-SMOKE-TIMER | 冒烟：定时器状态与整点触发 | 同上 | 读取启动标记、`status.json` `timers_running`、`Triggering timer` 行 | `06:06:37 Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`；两次 `status.json` `timers_running:true`；07:00/08:00/09:00(×2)/10:00 共 5 次整点触发已记录（巡检已验证对应命令成功）；15:00 `keyword_15` 尚未到达 | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt` | Timer 停止/异常 → 记录并评估 | passed（15:00 窗口留待下轮） |
| TEST-ISSUE | AC-ISSUE | 确认无 open issue / ready-for-agent | 本地 `gh`（账号 `forchain`） | `gh issue list --state open --limit 50`；`--assignee forchain --state open --label ready-for-agent` | 两个查询均返回 `[]`；未关闭/未创建任何 issue | `evidence/local-main-check.txt` | 有 issue → 按所处轮次/标签处理并在报告记录（本轮无） | passed |
| TEST-DEFER | AC-DEFER | 核实难重现/无样本项并标注 DEFER | 只读主日志与 events | 检查 `driver.reinit.*`/`recovery.*`/`request_timeout` 计数；`_radio_radar_trigger`/`radar_*`/`Failed to locate radar`；`AlreadyRoomAdmin`/`你已经是管理员`；#596 markers；#587/#589/#592/#593 样本 | 全部 0 样本：本轮无法验证 #598 有界超时/退避/ctx 真机触发，run54 #3 radar / #1 `AlreadyRoomAdmin` 精确分支仍无样本，#596 markers 全 0，#587/#589/#592/#593 脚本化 E2E 未做；14:xx 无此类样本 → **DEFER** | 本契约、`execution-report.md` §Residual Risk、`evidence/remote-snap1-102405.txt` | 不得伪造复现；如实记录为残留风险 | deferred |
| TEST-CLEANUP | AC-CLEANUP | 归档与收尾清理 | 本地 git/gh/orca | 写 deploy/cleanup 报告；单个 docs 提交 push；核对 `git worktree list`/`git branch`/`worker-list`/远端遗留物 | docs 提交仅含 docs 文件且推送成功；无 run58 worktree/分支残留；patrol dispatch `succeeded/exited/released`；本节点 `worker_done` 后退出；远端遗留物只读确认未变 | `run58-cleanup-report.md`、`evidence/worker-list.txt`、`evidence/local-main-check.txt` | 残留 → 修正后记录 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `git` / `gh` / `orca orchestration worker-list` / `herdr --machine ushare-play-103 pane list|read|run`；远端只读脚本经 base64 上传到 `/tmp/run58acc_*` 后执行。
- Disallowed observations: 不修改产品代码/测试/配置；不重启 Appium/SharePlay；不拉取远端代码；不投递任何机器人命令；不读取密钥材料；不触碰远端遗留物与未跟踪文件。
- External side-effect limits: 远端仅新增 `/tmp/run58acc_*` 只读辅助文件；无服务/数据/仓库写入；本地仅新增 docs 验收制品与报告。
- Retry/remediation limits: 只读探针失败按 FAIL 处理，不调整判据；本轮无失败重试。
- Prerequisite dependencies: RES-001..RES-009 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-BUILD | 2026-12-19 10:23 CST | 10:27 CST | passed | evidence/remote-snap1-102405.txt、evidence/remote-snap2-102656.txt、evidence/local-main-check.txt | HEAD=origin/main=`52e2f00`；无 PR/分支 |
| TEST-HEALTH | 2026-12-19 10:24 CST | 10:27 CST | passed | evidence/remote-snap1-102405.txt、evidence/remote-snap2-102656.txt | 2 次快照间隔 2m51s；PID 未变；Appium 200；adb 双设备 |
| TEST-LOG | 2026-12-19 10:24 CST | 10:27 CST | passed | evidence/remote-snap1-102405.txt、evidence/remote-snap2-102656.txt、evidence/probe1-*.txt、evidence/probe2-*.txt | W=19 E=1 TB=0；新 16W/1E 归因见报告；reinit/timeout/recovery 全 0 |
| TEST-ROOM | 2026-12-19 10:24 CST | 10:26 CST | passed | evidence/probe2-w-e-full-and-end-recreate-102508.txt | 用户 `:end` → 结束 → 自动重建 FM15321640 |
| TEST-MSG | 2026-12-19 10:24 CST | 10:26 CST | passed（含观察项） | evidence/probe1-*.txt、evidence/probe2-*.txt、evidence/probe3-post-recreate-context-102547.txt | 3 条命令 success:true；1 条 end 后响应发送 E 观察项 |
| TEST-SEAT | 2026-12-19 10:25 CST | 10:26 CST | passed | evidence/probe2-*.txt、evidence/probe3-post-recreate-context-102547.txt | 房主入座成功；seat 业务拒绝 silent INFO |
| TEST-TIMER | 2026-12-19 10:24 CST | 10:27 CST | passed | evidence/remote-snap1-102405.txt、evidence/remote-snap2-102656.txt | timers_running:true；5 次整点触发记录；15:00 留待下轮 |
| TEST-ISSUE | 2026-12-19 10:27 CST | 10:27 CST | passed | evidence/local-main-check.txt | 两个查询均 `[]` |
| TEST-DEFER | 2026-12-19 10:24 CST | 10:27 CST | **deferred** | execution-report.md §Residual Risk | 无生产样本/难重现项如实 DEFER |
| TEST-CLEANUP | 2026-12-19 10:27 CST | 10:35 CST | passed | run58-cleanup-report.md、evidence/worker-list.txt、evidence/local-main-check.txt | 归档提交、清理核对完成 |
