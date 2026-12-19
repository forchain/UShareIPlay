# Acceptance Contract — run58 生产构建只读冒烟验收（判定 B / 无修复分支 / 无部署）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-19
- workflow_id: run58-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/
- source_contract: 协调者指令邮件（msg_90ce548ece17：「run58 判定 B：无修复分支，按无合并/无部署执行」）+ 任务书 run58-accept（task_728e1a570b29 / dispatch ctx_6c791a328ecc）+ run58 巡检报告 §7（判定 B）与 §8（下一轮关注点）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run58 巡检判定 **B（不进入修复链）**——无修复分支、无独立 worktree、无 PR、无代码变更；因此本轮**不合并、不部署**。本节点对远端生产构建做**只读黑盒冒烟验收**，确认：①远端运行的是最新 `origin/main`（`52e2f00`，= run57 部署的 #598 构建），无落后；②服务健康（SharePlay 存活、Appium 200/ready、adb 双设备在线、主日志持续推进）；③主干功能（房间生命周期/进房、座位、消息/命令、定时器）在观察窗内行为正常、无停机、无功能失败；④如实记录无生产样本的验证缺口（#598 超时/退避/ctx、run54 #3 radar、#1 `AlreadyRoomAdmin`、#596 新功能 markers、脚本化 E2E）以及观察窗内新出现的瞬态事件，不伪造复现。
- Why this matters: run57 交付的 #598（有界读超时 + reinit 上下文/退避）上线后，run58 巡检证实 24h/增量窗口无周期性 W/E、无 Traceback 增长、无功能缺陷、无 open issue，#598 段约 4h 零 reinit 复发，故本轮不进入修复链；验收节点需要独立确认生产构建一致且健康，并完成归档/收尾。
- Required completion date/context: run58（2026-12-19 CST）只读验收 → 写验收制品与 deploy/cleanup 报告 → 单个 docs 归档提交 push `origin/main` → 清理/退出确认 → worker_done。

## Scope
- In scope:
  - 只读核对构建一致性：远端 `git rev-parse HEAD` / `origin/main` / `git status --short`、本地 `origin/main`、远端运行 HEAD 与最新 `origin/main` 相同（`52e2f00f154c25c1f41e8eb6b9196290e27c913a`）；确认无待合并 PR、无 run58 修复分支/worktree。
  - 只读健康检查与 ≥2 次快照（预期间隔 ≥2 分钟）：SharePlay 进程 PID/启动时间、Appium `http://127.0.0.1:4723/status`、`adb devices`、主日志时间戳/行数/W·E·TB 计数、`events.jsonl` 事件计数（driver.reinit / recovery / request_timeout / state.ready / command.result）、`status.json`（`timers_running`、`ui_lock`、`queue_size`、`party_id_*`）、`data/room_state.json` 内容与元数据。
  - 主干功能冒烟（只读日志/事件观察，不向机器人投递命令）：启动标记、房间/进房与生命周期（观察窗内真实用户 `:end` 触发的结束 → 自动重建房间 → 房主入座 → notice/title 设置）、座位（`FocusSeatObservation`、自动邀请/重扫自愈、seat 命令业务拒绝）、消息/命令（`command.received → dispatch → result`、screen message、chat.log 推进）、定时器（`Loaded 33 timers`、`Timer manager started`、`timers_running:true`、整点触发成功记录）。
  - 观察窗内新出现的事件逐一取证与定性（W/E 行号与上下文、events 事件、房间重建时间线）。
  - 归档：`docs/acceptance/blackbox-acceptance/2026-12-19-run58-smoke/**`、`docs/patrol/run58-deploy-report.md`、`docs/patrol/run58-cleanup-report.md`，连同已有 `run58-health-report.md`、`run58-patrol-report.md` 做单个 docs 提交 push `origin/main`。
  - issue 查询（open / ready-for-agent），无 issue 时记录原始输出 `[]`。
  - 收尾清理核对：`git worktree list`、`git branch -vv`、`git branch -a`、Orca `worker-list`（父节点 patrol dispatch 退出/终端释放）；远端遗留物只读确认未改。
- Out of scope / Non-goals:
  - 合并、部署、拉取远程代码、重启 Appium/SharePlay、修改产品代码/测试/配置（本轮无修复可部署；协调者明确「不要重启远端 Appium 或 SharePlay」「不要向机器人投递命令」）。
  - 清理远端遗留物（`M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`。
  - 对 `#598` 超时/退避/结构化 ctx 的真机触发复现（无生产样本，设备侧偶发事件不可控）；对 no-sample 项伪造复现。

## Roles
- User: 通过 Orca 任务书与协调者指令授予验收契约、归档与收尾授权（yolo / auto-approve 免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run58-accept，task_728e1a570b29 / dispatch ctx_6c791a328ecc）。
- Development Agent: **无**——上游 `run58-fix` 由编排者置为 `failed / cancelled`（巡检判定 B → 无修复任务，无分支/PR/修复报告）。
- Isolation note: 单 worker 节点（任务书要求不派子代理）→ 子代理隔离不可用，采用单节点降级黑盒模式：不依赖上游结论，自写只读脚本独立采集远端证据并自跑本地核对，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（HEAD = origin/main `c6b9550`，仅 untracked run58 巡检两份报告与 `.commandcode/`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `52e2f00`），日志 `/home/tony/github.com/forchain/logs`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据；`config.local.yaml` 只读取键值行。
- External systems: GitHub（issues）；远端 Appium（`127.0.0.1:4723`）；Soul App 现场（只读）；herdr 面板 `w1:pA`（仓库 shell，唯一注入目标）。
- Data access: 远端只读 `git`/`ps`/`curl`/`adb devices`/日志/`events.jsonl`/`status.json`/`room_state.json`；本地只读 `git`/`gh`/`orca orchestration worker-list`。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启服务；不投递任何 `/` 或 `:` 命令；不改远端文件与遗留物；不提交 `.commandcode/`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | 远端生产构建 = 最新 `origin/main`（无落后、无待部署变更） | `git rev-parse HEAD`/`origin/main` = `52e2f00…`；`git status --short` 仅既有脏项；本地 `ls-remote origin refs/heads/main` 一致；无 open PR、无 run58 修复分支/worktree | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt`、`evidence/local-main-check.txt` | passed |
| AC-HEALTH | 服务健康：SharePlay/Appium/adb/日志推进 | 两次快照：SharePlay PIDs `3334672/3334700/3334703`（06:06:23–24 CST 起，与 run57 部署一致且未变）；Appium HTTP 200 `ready:true` v2.13.1（PIDs `2880692/2880695` 未变）；adb 双设备 `device`；主日志行数/字节/mtime 推进 | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt` | passed |
| AC-LOG | 日志/事件静默性：无 reinit/timeout/recovery 失败、无 Traceback、无停机标记；新 W/E 逐条可归因 | 两次快照主日志 W=19 E=1 TB=0 STOPPED=0 PAUSED=0（较巡检 10:14 快照 W3/E0 的新增 16W/1E 全部来自 10:15:25 用户 `:end` 至房间重建段，见 AC-SMOKE-ROOM 与执行报告）；`events.jsonl`（run `20261219-060627-94198657`）reinit.start/ok/error=0/0/0、request_timeout=0、recovery.failed=0、recovery.retry_failed=0；`state.ready` 8383→8453；`status.json` `ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640` | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt`、`evidence/probe1-w-e-and-events-102433.txt`、`evidence/probe2-w-e-full-and-end-recreate-102508.txt` | passed |
| AC-SMOKE-ROOM | 冒烟：房间生命周期/进房（观察窗真实用户 `:end` → 自动重建） | 10:15:25 用户 `:end` → `end_party_ui` 点击退房/确认结束 → 10:15:57 `party_ended` → `enter_party_hall_from_home` → 搜索旧房「派对关闭了」→ `create_party_flow`（10:16:09 创建）→ notice 默认设置成功（10:16:15）→ 房主入座成功（10:16:29）→ `Room ID updated: None -> FM15321640` / `Room verified at room_id_event`（10:16:31）；`status.json` party_id 一致 | `evidence/probe2-w-e-full-and-end-recreate-102508.txt`、`evidence/probe1-w-e-and-events-102433.txt` | passed |
| AC-SMOKE-MSG | 冒烟：消息/命令链路 | `:end` 事件链 `command.received → command.dispatch → command.result success:true`（`response="Party ended @𝐎𝐫𝐞𝐨.！🍪"`，10:15:36）；重建后 `post_party_create` 自动命令 `/keyword run 旋律`（10:16:30）与 `/playlist  振奋人心/能量条已拉满`（10:17:13）`command.result success:true`、`Playback started`；标题 `振奋人心` 更新成功（10:25:33）并发出系统消息；chat.log 133→142 行推进；记录 `:end` 后响应消息发送 `[E] send_message:174 cannot find input box`（10:15:49）与 `message.dispatch.screen sent:false` 作为观察项 | 同上、`evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt`、`evidence/probe3-post-recreate-context-102547.txt` | passed（含观察项） |
| AC-SMOKE-SEAT | 冒烟：座位观测/入座/重扫自愈/seat 命令 | `Owner successfully seated`（10:16:29）；`FocusSeatObservation` 布局日志正常（多轮）；座位面板展开重扫/自动邀请自愈（`已关闭邀请入座弹窗`、`Collapsed seat panel`）；用户 `seat` 命令业务拒绝为 silent INFO（`User Macaron has no empty adjacent seat`）无 E；`room_state.json` 内容 `{"expected_party_id": null}` 未变（27 B，sha256 `71a68c…`），mtime 更新为 10:16:09 由重建写入引起 | `evidence/probe1-w-e-and-events-102433.txt`、`evidence/probe2-w-e-full-and-end-recreate-102508.txt`、`evidence/probe3-post-recreate-context-102547.txt`、`evidence/remote-snap2-102656.txt` | passed |
| AC-SMOKE-TIMER | 冒烟：定时器状态与整点触发 | 启动标记 `Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`（06:06:37）；两次 `status.json` `timers_running:true`；07:00/08:00/09:00/10:00 `Triggering timer` 共 5 次（巡检已验证命令成功）；15:00 `keyword_15` 未到（留待下轮） | `evidence/remote-snap1-102405.txt`、`evidence/remote-snap2-102656.txt` | passed（15:00 窗口留待下轮） |
| AC-ISSUE | issue 巡检 | `gh issue list --state open --limit 50` → `[]`；`--assignee forchain --state open --label ready-for-agent` → `[]`；不关闭/不造 issue | `evidence/local-main-check.txt` | passed |
| AC-DEFER | 难重现/无样本验证项如实标注 | #598 有界超时/退避/结构化 ctx 本轮生产样本 0（reinit/request_timeout/recovery 均 0）；run54 #3 radar/`AlreadyRoomAdmin` 0；#596 新功能 markers 0；#587/#589/#592/#593 脚本化真机 E2E 未做 → 标注 **DEFER**，不伪造复现 | 本契约、执行报告 §Residual Risk | deferred |
| AC-CLEANUP | 归档与收尾清理 | 单个 docs 提交（仅 docs，不含 `.commandcode/`）push `origin/main`；`git worktree list` 仅主工作区、无 run58 残留分支；父节点 patrol dispatch `ctx_7a5e32b4cad4` `state=succeeded` / `liveness=exited` / `terminalState=released`；远端遗留物只读确认未变 | `run58-cleanup-report.md`、`evidence/worker-list.txt`、`evidence/local-main-check.txt` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 若发现远端 HEAD 落后最新 `origin/main`（理论上不应发生）：**立即停止**，不自行拉取/部署，用 worker_done 报告（协调者指令）。
- 若只读核对发现服务停机：按任务书健康检查恢复顺序处理并写明证据（本轮未发生）。
- 发现新的功能性缺陷：不得在本节点修复；如实写入验收报告并评估是否影响 PASS 判定。

## Review
- Reviewed by User: 协调者指令（msg_90ce548ece17）+ 任务书 yolo 免审批授权（验收通过即可归档；本轮无合并/部署）。
- Approved version/date: v1.0 / 2026-12-19 10:22 CST
- Change history: v1.0 初版。
