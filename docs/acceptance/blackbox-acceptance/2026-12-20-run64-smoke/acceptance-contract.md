# Acceptance Contract — run64 生产构建只读冒烟验收（判定 B / 无修复分支 / 无部署）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-20
- workflow_id: run64-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/
- source_contract: 任务书 run64-accept-smoke（task `task_af88658a1a68` / dispatch `ctx_cdb8e7c1d49d`）+ run64 巡检报告 §7（判定 B）与 §8（下一轮关注点）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run64 巡检判定 **B（不进入修复链）**——无修复分支、无独立 worktree、无 PR、无代码变更；因此本轮**不合并、不部署**。本节点对远端生产构建做**只读黑盒冒烟验收**，独立确认：①远端运行的是最新生产提交 `c0b9bfb`（= PR #605 / tag `v0.352.4`），本地 `origin/main` `40a6a68` 相对其仅多 docs 归档提交（`40a6a68`），无代码落后 ⇒ 无部署必要；②服务/进程健康（SharePlay 存活、Appium 200/ready、adb 双设备、日志推进）；③主干功能在位（status `InChatReady` + 双锚点、party_id 一致、`ui_lock` 平衡、`state.ready` 持续推进、主日志无 Traceback、观察窗无新增 W/E、events 全 INFO 且 reinit/timeout/recovery=0）；④Timer 当前为操作者 13:41:54 主动执行 `/timer stop` 后的停用态（`Timer manager stopped`、`timers_running:false`），按**已知状态**核对而非 FAIL；⑤独立复核 run63 修复三项（M1/M2/M3）回归签名为 0 与 §1.2 新观察项（`avatar_card:670` 孤立单次、P2-C 降级路径成立）；⑥如实记录无生产样本/难重现项为 DEFER，不伪造复现。
- Why this matters: run64 巡检与复核证实当前构建 v0.352.4 运行平稳、无 M1–M3 复发、无周期性 W/E、无 Traceback、无 open issue，上游判定 B 后修复链取消；验收节点需要独立取数确认生产构建一致且健康，并产出归档制品（收尾节点统一归档）。
- Required completion date/context: run64（2026-12-20 CST）只读验收 → 写验收制品与 `run64-deploy-report.md` → 不 `git add`/`git commit`（收尾节点统一归档）→ worker_done。

## Scope
- In scope:
  - 只读构建一致性核对：本地 `git rev-parse HEAD origin/main c0b9bfb`、`git log --oneline c0b9bfb..origin/main`、`git ls-remote origin refs/heads/main`、`git tag --points-at c0b9bfb`；远端 `git rev-parse HEAD`/`origin/main`、`git log -1 --oneline`、`git tag --points-at HEAD`、`git status --short`、`git worktree list`；确认差集仅 docs 提交 ⇒ 无部署必要。
  - 只读健康检查与 ≥2 次快照（间隔 ≥5 分钟）：SharePlay/Appium PIDs 与启动时间、Appium `http://127.0.0.1:4723/status`、`adb devices -l`、主日志行数/字节/mtime 与 D·I·W·E·C/Traceback 计数、`chat.log` 行数/字节/mtime、`events.jsonl` 事件计数（`driver.reinit.*`/`driver.request_timeout`/`recovery.*`/`state.ready`/`state.snapshot` 锚点分布/`command.result` 成功失败/`message.dispatch.*`/`queue.*`）、`status.json`（`soul_ui_state`、`anchors`、`ui_lock`、`queue_size`、`party_id_*`、`timers_running`）、`data/room_state.json` 内容/大小/sha256/mtime、`Triggering timer` 整点记录、`ui_lock` acquired/released 计数。
  - 主干功能冒烟（只读日志/事件/状态观察，不向机器人投递命令）：服务/进程健康、Appium 200/ready、adb 双设备、房间与 party_id、Timer 运行态与整点触发结果、锁平衡、`state.ready` 推进、主日志 Traceback=0/观察窗无新增 W/E、events reinit/recovery/timeout 计数。
  - 重点复验：M1（`driver.request_timeout`、`driver.reinit.start/ok/error`、`recovery.reinitialized/failed/retry/retry_failed` 事件计数；`state.ready` gap >300s 计数；`attempt 1` 是否有 ~151s 无界等待样本）；M2（`NoneType`、`does not support item assignment`、`Error updating playback info cache`、`Failed to get song info` 计数）；M3（`无法连接到 Appium 服务器`、`Appium 会话诊断` 计数）；新观察项（`avatar_card:670` 次数/是否成串；P2-C `cannot find input box entry after one retry, message not sent` 与旧 E 计数、`message.dispatch.screen sent:false`）。
  - 观察窗两次快照对比（间隔 ≥5m）与 effect 归因。
  - issue 只读复核：`gh issue list`（open / ready-for-agent）与 `gh pr list`（open）。
  - 产出验收制品与 `docs/patrol/run64-deploy-report.md`（**不 `git add` / `git commit`**，收尾节点统一归档）。
- Out of scope / Non-goals:
  - 合并、部署、远端 `git pull`、重启 Appium/SharePlay、修改产品代码/测试/配置（本轮无修复可部署；任务书明确禁止）。
  - 向 Soul 机器人投递任何命令（`/`、`:` 均不投递）；**不得**代操作者执行 `/timer start` 或恢复 Timer；脚本化真机 E2E（本轮无候选变更）。
  - 清理远端遗留物（` M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`。
  - 对无生产样本项（M1/M2/M3 修复路径真机触发、P2-A/B/D/E/F 重试/回退分支、#598 退避多轮、run54 #1、run59-P2-2、#600 P2-A/B 失败分支、#596 markers、脚本化真机 E2E）伪造复现或宣称已真机验证。
  - 启动子 agent / 启动 `run64 修复`（`task_079c1bb8d143` 已 `failed / cancelled`）/ 寻找其分支或 worktree。

## Roles
- User: 通过 Orca 任务书授予验收契约、归档授权；收尾节点负责统一 `git add`/`commit`。
- Acceptance Coordinator / Testing Agent: 本节点（run64-accept-smoke，task `task_af88658a1a68` / dispatch `ctx_cdb8e7c1d49d`）。
- Development Agent: **无**——上游 `run64 修复`（task `task_079c1bb8d143`）已由编排者置为 `failed / cancelled`（判定 B → 无修复任务）。
- Isolation note: 单 worker 节点（任务书要求不启动子 agent）→ 子代理隔离不可用，采用单节点降级黑盒模式：不依赖上游巡检脚本结论，自写独立只读探针脚本（`evidence/snapshot-script.sh`，内嵌 events 分析器）经 herdr 仓库 shell 面板独立取数，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（HEAD = origin/main `40a6a68`，untracked：`.commandcode/`、`docs/patrol/run64-health-report.md`、`docs/patrol/run64-patrol-report.md`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `c0b9bfb`），日志 `/home/tony/github.com/forchain/logs`，events `artifacts/20261220-114709-6ce7c764/`。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 已登录但非 active；按纪律未切账号；仓库 PUBLIC）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据。
- External systems: GitHub（issues/PRs）；远端 Appium（`127.0.0.1:4723`）；Soul App 现场（只读）；herdr 面板 `w1:pA`（仓库 shell，唯一注入目标）。
- Data access: 远端只读 `git`/`ps`/`curl`/`adb devices`/`wc`/`stat`/`sha256sum`/`grep`/`awk`/`tail`/`cat`/python3 读 `events.jsonl`；本地只读 `git`/`gh`。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启服务；不投递任何 `/` 或 `:` 命令；不改远端文件与遗留物；不在本地 `git add`/`commit`/`push`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | 远端生产构建 = 最新生产提交 `c0b9bfb`（本地 `origin/main` `40a6a68` 仅多 docs 提交，无代码落后） | 远端 HEAD=`c0b9bfb62…`、`main`、tag `v0.352.4`、`git status --short` 仅既有脏项、`git worktree list` 仅主工作区；本地 HEAD=origin/main=`40a6a687…`，`git log --oneline c0b9bfb..origin/main` 仅 `40a6a68 docs: 归档 run63 巡检的健康、复核与部署报告`，`git ls-remote origin refs/heads/main`=`40a6a68…`；无 open PR、无 run64 修复分支/worktree | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt`、`evidence/local-main-check.txt` | passed |
| AC-HEALTH | 服务健康：SharePlay/Appium/adb/日志推进 | 两次快照：SharePlay PIDs `3752640/3752661/3752664`（11:47:05–06 CST 起，未变）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50 起），HTTP 200 `ready:true` v2.13.1；uiautomator2 PID `3752720`（11:47:12）；adb 双设备 `device`；主日志 1643→1644 行 / 146382→146510 B / mtime 15:40:14→15:43:51；chat 216 行 / 16894 B 不变（15:41:10） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed |
| AC-LOG | 日志/事件静默性：无停机/暂停；Traceback=0；观察窗无新增 W/E；events 全 INFO 且 reinit/timeout/recovery=0；当前构建既有 10 条 W/E 均为事件驱动（非新增、非周期） | 两次快照主日志 `D=704 I=837→838 W=9 E=1 C=19 NONE=73 TB=0`（W/E 10 条明细为已知事件；两次快照 W/E 计数不变）；`Application stopped=0`；`logger 设置完成=2`（=一次启动 v0.352.4）；`toggle_paused=0`；`Timer_started=1/stopped=1`；events `driver.reinit.start/ok/error=0/0/0`、`driver.request_timeout=0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=0`；levels 全 INFO（23070→23637 条，non-INFO=0） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed |
| AC-SMOKE-STATE | 冒烟：UI 状态与锚点 / party_id 一致 / room_state 未变 | 两次 `status.json`：`soul_ui_state=InChatReady`、`anchors=[message_content,input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`（操作者 13:41:54 `/timer stop` 后停用态，已知运营状态）（ts 15:42:42 / 15:47:57）；events `state.snapshot` 7629→7818 中双锚点 7620→7809、缺 `input_box_entry` 仅 1 条（启动瞬态）、`input_box` 1 条、空 7 条（瞬态）；`data/room_state.json` 内容 `{"expected_party_id": null}`（27 B，sha256 `71a68c…`，mtime 12-20 10:23:36 未变） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed |
| AC-SMOKE-TIMER | 冒烟：Timer 运行态与整点触发结果（含操作者主动停用事实） | `timers_running=false`（两次；13:41:54 房间用户 `/timer stop` 静默命令 success → `Timer manager stopped`、锁释放；属于操作者主动停用，非故障）；`Loaded/loaded command module: timer` 启动标记与 `Timer manager started=1`；`Triggering timer` 12:00:01 `keyword_12`/`theme_noon`/`notice_12`、13:00:02 `keyword_13`/`theme_afternoon`（共 5 次，两次快照一致）；14:00/15:00 因已停不适用；events `command.result`=29（24 success + 5 既有业务拒绝：4×`/seat` 无相邻空位、1×13:00:16 `playlist` 歌曲保护）、`command.retry=0`、`queue.drain.start/end=19/19`、`message.dispatch.screen=25`（24 true / 1 false 13:15:28） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt`、`evidence/context-probe-154423.txt` | passed（已知运营状态） |
| AC-LOCK | 冒烟：`ui_lock` / `chat_backfill` acquired/released 平衡 | 主日志 `ui_lock acquired=91 / released=91`、`chat_backfill 24/24`、`end_held=0`、`over=0`、`under=0`、`TB_IN_LOCK=0`（两次快照一致）；`LOCK_WE=8`（W/E 记录在活动工作流持锁期间，全部正常释放） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed |
| AC-READY | 冒烟：`state.ready` 持续推进（读链路在位）；`state.ready` >300s gap = 0 | events `state.ready` 7620→7809（+189 / 315s），last_ts 15:42:42→15:47:57；`state.snapshot` 7629→7818 同步推进；max gap 103s、>30s=17、>90s=1、>300s=0 | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed |
| AC-M1 | 重点复验 M1（#602）：回归签名计数 0 与 `state.ready` gap >300s=0；无 ~151s 无界等待样本 | events `driver.request_timeout=0`、`driver.reinit.start/ok/error=0/0/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=0`；主日志 `driver.request_timeout=0`、`driver.reinit=0`、`_on_driver_reinit=0`、`初始化 Appium Remote Driver 失败=0`；`state.ready` >300s=0；`attempt 1` 命中 24 条均为 `send_message` 正常 `Entered message (attempt 1)`，无 reinit `attempt 1` 日志；仅在启动有 `driver.init.start/ok=1/1`（11:47:09/18） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed（无复发签名；修复路径无触发样本 → DEFER） |
| AC-M2 | 重点复验 M2（#603）：回归签名计数 0 | 主日志 `NoneType=0`、`does not support item assignment=0`、`Error updating playback info cache=0`、`Failed to get song info=0`、`Failed to get playback info=0`；`Traceback=0`（两次快照） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed（无复发签名；None 分支无触发样本 → DEFER） |
| AC-M3 | 重点复验 M3（#604）：回归签名计数 0 | 主日志 `无法连接到 Appium 服务器=0`、`Appium 会话诊断=0`、`设备/ADB 链路=0`；`初始化 Appium Remote Driver 失败=0`；无 `_init_driver` 失败/会话创建失败（两次快照） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt` | passed（无复发签名；诊断分支无触发样本 → DEFER） |
| AC-OBS | 新观察项复核：`avatar_card:670` 孤立单次；P2-C 降级路径成立 | `avatar_card:670`=1（12:30:01 唯一 E，座位 6 名片 4s 未弹出；12:30:02–11 scroll/rescan/`press_back`/`collapse_seats` 自愈，无成串、无 Traceback、无锁泄漏）；`avatar_card` 总 1；P2-C `cannot find input box entry after one retry, message not sent`=1（13:15:28 W）、旧 E `cannot find input box entry, might be in loading/chat screen`=0、`input_box_entry ... not found`=2、`message.dispatch.screen sent:false`=1（13:15:28，message_len=57）、锁释放/后续恢复（13:15:28 后 `acquired/released` 平衡） | `evidence/remote-snap1-154242.txt`、`evidence/remote-snap2-154757.txt`、`evidence/context-probe-154423.txt` | passed（观察项，孤立单次） |
| AC-ISSUE | issue / PR 巡检 | `gh issue list --state open` → `[]`；`--assignee forchain --label ready-for-agent --state open` → 空；`--label ready-for-agent --state open` → `[]`；`gh pr list --state open` → `[]`；活跃账号 `OutlierChainer`（未切账号）；不关闭/不新建 issue | `evidence/local-main-check.txt` | passed |
| AC-DEFER | 无生产样本/难重现项如实标注 | M1/M2/M3 修复路径真机触发样本（`driver.request_timeout`、会话创建失败、`get_playback_info()=None`）未出现；P2-A/B/D/E/F 重试/回退分支、#598 10 分钟退避多轮、run54 #1 `AlreadyRoomAdmin`、run59-P2-2 stale skip、#600 P2-A/B 失败分支、#596 markers、脚本化真机 E2E（无候选变更）、恢复后 16:00 起整点 Timer 窗口（Timer 当前停用）→ **DEFER**，不伪造复现 | 本契约、执行报告 §Residual Risk | deferred |
| AC-ARCHIVE | 产出验收制品与 deploy 报告（不提交） | `docs/acceptance/blackbox-acceptance/2026-12-20-run64-smoke/**` 与 `docs/patrol/run64-deploy-report.md` 已写；**未 `git add`/`git commit`/`push`**（收尾节点统一归档） | 本目录、`run64-deploy-report.md` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 若发现远端 HEAD 与最新生产提交不一致或落后（理论上不应发生）：**立即停止**，不自行拉取/部署，用 worker_done 报告。
- 若只读核对发现服务停机：如实记录并报告（本轮未发生）。
- 发现新的功能性缺陷：不得在本节点修复；如实写入验收报告并评估是否影响 PASS 判定。
- `timers_running=false` 已知为操作者 `13:41:54 /timer stop` 主动停用（success），按已知状态核对，不判 FAIL，也不代恢复。

## Review
- Reviewed by User: 任务书 run64-accept-smoke（`task_af88658a1a68` / `ctx_cdb8e7c1d49d`）授权只读验收 + 写制品 + 不提交；收尾节点统一归档。
- Approved version/date: v1.0 / 2026-12-20 15:40 CST
- Change history: v1.0 初版。
