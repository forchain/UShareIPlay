# Acceptance Contract — run67 生产构建只读冒烟验收（判定 B / 无修复分支 / 无部署）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-21
- workflow_id: run67-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/
- source_contract: 任务书 run67-accept-smoke（task `task_1ab714155c0a` / dispatch `ctx_8204eb8bf475` / run `run_f366bc761925`）+ run67 巡检报告 §7（判定 B）与 §8（下一轮关注点）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run67 巡检判定 **B（仅观察，不进入修复链）**——无修复分支、无独立 worktree、无 PR、无代码变更；因此本轮**不合并、不部署、不 `git pull`、不重启 Appium/SharePlay**。本节点对远端生产构建做**只读黑盒冒烟验收**，独立确认：①远端运行的是最新生产提交 `e3f8145`（= PR #607 / tag `v0.354.2`），本地 `origin/main` `d98a3e3` 相对其仅多 2 个 docs 归档提交（`345f996`、`d98a3e3`），无代码落后 ⇒ 无部署必要；②服务/进程健康（SharePlay 存活、Appium 200/ready、adb 双设备、日志推进）；③主干功能在位（status `InChatReady` + 双锚点、`party_id` 一致、`ui_lock`/`chat_backfill` 平衡、`state.ready` 持续推进、主日志无新增 Traceback/无新 W/E、events 全 INFO 且 reinit/recovery/timeout 计数可解释）；④Timer 当前为操作者正常运行态（`timers_running:true`、`Timer manager started=1`、09:00 整点触发 keyword/theme/playlist 命令均 success），按**已知状态**核对而非 FAIL，且不代做任何 Timer 操作；⑤独立复核 M1（#602）/M2（#603）/M3（#604）回归签名仍为 0、当前构建既有恢复样本 `dispatch_s=0.0`、§1.2 新观察项（AC-LIVE 无样本、watchdog 无样本、3 条事件驱动 W 孤立单次、部署启动期瞬态未复发、ADB 链路稳定）；⑥如实记录无生产样本/难重现项为 DEFER，不伪造复现。
- Why this matters: run67 巡检与复核证实当前构建 v0.354.2 运行平稳、无 M1–M3 复发、无周期性 W/E、无新增 Traceback、无 open issue，上游判定 B 后修复链取消；验收节点需要独立取数确认生产构建一致且健康，并产出归档制品（收尾节点统一归档）。
- Required completion date/context: run67（2026-12-21 CST）只读验收 → 写验收制品与 `run67-deploy-report.md` → 不 `git add`/`git commit`（收尾节点统一归档）→ worker_done。

## Scope
- In scope:
  - 只读构建一致性核对：本地 `git rev-parse HEAD origin/main`、`git log --oneline e3f8145..origin/main`、`git diff --name-only e3f8145..origin/main`、`git ls-remote origin refs/heads/main`、`git tag --points-at e3f8145`、`git worktree list`；远端 `git rev-parse HEAD`/`origin/main`、`git log -1 --oneline`、`git tag --points-at HEAD`、`git status --short`、`git worktree list`；确认差集仅 docs 提交 ⇒ 无部署必要。
  - 只读健康检查与 ≥2 次快照（间隔 ≥5 分钟）：SharePlay/Appium/adb/uiautomator2 PIDs 与启动时间、Appium `http://127.0.0.1:4723/status`、`adb devices -l` + 双设备探活 `adb shell echo ok`、主日志行数/字节/mtime 与 D·I·W·E·C/Traceback 计数、`chat.log` 行数/字节/mtime、`events.jsonl` 事件计数（`driver.reinit.*`/`driver.request_timeout`/`recovery.*`/`state.ready`/`state.snapshot` 锚点分布/`command.result` 成功失败/`message.dispatch.screen`/`queue.*`）、`status.json`（`soul_ui_state`、`anchors`、`ui_lock`、`queue_size`、`party_id_*`、`timers_running`）、`data/room_state.json` 内容/大小/sha256/mtime、`Triggering timer` 整点记录、`ui_lock` acquired/released 计数。
  - 主干功能冒烟（只读日志/事件/状态观察，不向机器人投递命令）：服务/进程健康、Appium 200/ready、adb 双设备、房间与 party_id、Timer 运行态与整点触发结果、锁平衡、`state.ready` 推进、主日志 Traceback=1（仅已知启动瞬态 01:25:52）/无观察窗新增、events reinit/recovery/timeout 计数。
  - 重点复验：M1（`driver.request_timeout`、`driver.reinit.start/ok/error`、`recovery.reinitialized/failed/retry/retry_failed` 事件计数；`state.ready` gap >300s 计数；当前构建唯一恢复样本 01:28:34–44 的 `dispatch_s≈0.0`、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`；`attempt 1` 均为 `send_message` 正常路径、无 ~151s 无界等待样本）；M2（`NoneType`、`does not support item assignment`、`Error updating playback info cache`、`Failed to get song info`、`Failed to get playback info` 计数）；M3（`无法连接到 Appium 服务器`、`Appium 会话诊断`、`设备/ADB 链路` 计数）；新观察项（AC-LIVE：`Cannot seat `、`cannot find input box entry after one retry, message not sent`、`message.dispatch.screen sent:false`；`_read_first_track` 04:00:28 / `No occupant for seat 9` 08:51:36 / `close_button_1` 08:51:44 是否成串或伴随非就绪循环；`expand_rescan_and_collapse` 01:25:52 启动瞬态是否复发；无线 ADB 链路稳定性）。
  - 观察窗两次快照对比（间隔 ≥5m）与 effect 归因。
  - issue 只读复核：`gh issue list`（open / ready-for-agent）与 `gh pr list`（open）。
  - 产出验收制品与 `docs/patrol/run67-deploy-report.md`（**不 `git add` / `git commit`**，收尾节点统一归档）。
- Out of scope / Non-goals:
  - 合并、部署、远端 `git pull`、重启 Appium/SharePlay、修改产品代码/测试/配置（本轮无修复可部署；任务书明确禁止）。
  - 向 Soul 机器人投递任何命令（`/`、`:` 均不投递）；**不得**代操作者执行任何 Timer 操作（当前 `timers_running:true` 为正常运营态，本节点不触碰 Timer）；脚本化真机 E2E（本轮无候选变更）。
  - 清理远端遗留物（` M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`。
  - 对无生产样本项（M1/M2/M3 修复路径真机触发、AC-LIVE P2-C 修复路径、`driver.request_timeout`/bounded watchdog、P2-A/B/D/E/F 重试/回退分支、#598 退避多轮、run54 #1、run59-P2-2、#600 P2-A/B 失败分支、#596 markers、O4 礼物跨批去重、脚本化真机 E2E）伪造复现或宣称已真机验证。
  - 启动子 agent / 启动 `run67 修复`（`task_206ca69d113d` 已 `failed / cancelled`）/ 寻找其分支或 worktree。

## Roles
- User: 通过 Orca 任务书授予验收契约、归档授权；收尾节点负责统一 `git add`/`commit`。
- Acceptance Coordinator / Testing Agent: 本节点（run67-accept-smoke，task `task_1ab714155c0a` / dispatch `ctx_8204eb8bf475` / run `run_f366bc761925`）。
- Development Agent: **无**——上游 `run67 修复`（task `task_206ca69d113d`）已由编排者置为 `failed / cancelled`（判定 B → 无修复任务）。
- Isolation note: 单 worker 节点（任务书要求不启动子 agent）→ 子代理隔离不可用，采用单节点降级黑盒模式：不依赖上游巡检脚本结论，自写独立只读探针脚本（`probes/snapshot-probe.sh`、`probes/context-probe.sh`）经 herdr 仓库 shell 面板独立取数，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（HEAD = origin/main `d98a3e3`；untracked：`.commandcode/`、既有 `docs/patrol/run67-health-report.md`、`docs/patrol/run67-patrol-report.md`、本验收目录）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `e3f8145`），日志 `/home/tony/github.com/forchain/logs`，events `artifacts/20261221-012522-095e1a05/`。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 已登录但非 active；按纪律未切账号；仓库 PUBLIC）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据。
- External systems: GitHub（issues/PRs）；远端 Appium（`127.0.0.1:4723`）；Soul App 现场（只读）；herdr 面板 `w1:pA`（仓库 shell，唯一注入目标）。
- Data access: 远端只读 `git`/`ps`/`curl`/`adb devices`/`wc`/`stat`/`sha256sum`/`grep`/`tail`/`cat`/python3 流式读 `events.jsonl`；本地只读 `git`/`gh`。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启服务；不投递任何 `/` 或 `:` 命令；不改远端文件与遗留物；不在本地 `git add`/`commit`/`push`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | 远端生产构建 = 最新生产提交 `e3f8145`（本地 `origin/main` `d98a3e3` 仅多 docs 提交，无代码落后） | 远端 HEAD=`e3f81459…`、`main`、tag `v0.354.2`、`git status --short` 仅既有脏项、`git worktree list` 仅主工作区；本地 HEAD=origin/main=`d98a3e3f…`，`git log --oneline e3f8145..origin/main` 仅两条 docs 提交、`git diff --name-only` 全部在 `docs/` 下；`git ls-remote origin refs/heads/main`=`d98a3e3…`；无 open PR、无 run67 修复分支/worktree | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt`、`evidence/local-main-check.txt` | passed |
| AC-HEALTH | 服务健康：SharePlay/Appium/adb/日志推进 | 两次快照：SharePlay PIDs `3953686/3953714/3953717`（01:25:20–21 CST 起，未变）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50 起），HTTP 200 `ready:true` v2.13.1；adb 双设备 `device` 且探活 rc=0；主日志与 chat 日志推进 | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-LOG | 日志/事件静默性：无停机/无新重启；Traceback=1（仅 01:25:52 已知启动瞬态）；观察窗无新增 W/E；events 全 INFO | 两次快照主日志 `D=706 I=945 C=30 E=1 NONE=181 W=3 TB=1`（W/E/TB 计数不变；4 条 W/E 均为已知事件驱动：01:25:52 E、04:00:28 W、08:51:36 W、08:51:44 W）；`Application stopped=0`；`logger 设置完成=2`；`toggle_paused=2`/`paused by !stop=1`（01:25:46–01:28:34 外部暂停）；`Timer manager started=1`；events 全 INFO（non-INFO=0） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-SMOKE-STATE | 冒烟：UI 状态与锚点 / party_id 一致 / room_state 未变 | 两次 `status.json`：`soul_ui_state=InChatReady`、`anchors=[message_content,input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`；events `state.snapshot` 与 `state.ready` 同步推进，双锚点占绝大多数（仅启动瞬态 EMPTY/input_box 少数）；`data/room_state.json` 内容 `{"expected_party_id": null}`（27 B，sha256 `71a68c…`，mtime 12-20 10:23:36 未变） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-SMOKE-TIMER | 冒烟：Timer 运行态与整点触发结果（操作者正常运营态） | `timers_running=true`（两次）；`Timer manager started=1`、`Timer manager stopped=0`；`Triggering timer` 9 次（02:00–08:00 7 次 + 09:00 `keyword_9`/`theme_morning` 2 次，延迟 <2s）；events `command.result`=16（15 success / 1 既有业务拒绝 `/seat` `User Macaron has no empty adjacent seat`），09:00 `keyword`/`theme`/`playlist` 均 success；`command.retry=0`、`queue.drain.start/end=14/14`、`message.dispatch.screen` 全 `sent:true`（`sent:false=0`） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-LOCK | 冒烟：`ui_lock` / `chat_backfill` acquired/released 平衡 | 主日志 `ui_lock acquired=79 / released=79`、`chat_backfill 19/19`、`end_held=0`、`over=0`、`under=0`、`TB_IN_LOCK=1`（仅 01:25:52 启动期已知 E，锁已释放，两次快照一致）；`LOCK_WE=4`（4 条 W/E 记录在持锁期间，全部正常释放） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-READY | 冒烟：`state.ready` 持续推进（读链路在位）；`state.ready` >300s gap = 0 | events `state.ready` 14973→15171（+198 / 345s），last_ts 09:02:21→09:08:06；`state.snapshot` 14980→15178 同步推进；max gap 174s（01:25:52→01:28:46 外部 `!stop` 暂停窗）、>30s=23、>90s=2、>300s=0 | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-M1 | 重点复验 M1（#602）：回归签名计数 0 与 `state.ready` gap >300s=0；既有样本 `dispatch_s≈0.0`；无 ~151s 无界等待样本 | events `driver.request_timeout=0`、`driver.reinit.start/ok/error=1/1/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`；唯一当前构建恢复样本 01:28:34–44（外部 `!stop` 恢复后 `get_page_source`）`blocked_seconds=0.009`、`duration_ms=9871`、`dispatch_s=0.0`、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`；主日志 `driver.request_timeout=0`、`driver.reinit=0`、`_on_driver_reinit=1`（对应上述恢复）、`初始化 Appium Remote Driver 失败=0`、`wall-clock budget=0`、`bounded_connection=0`、`observability-writer=0`；`attempt 1` 16 条均为 `send_message:206 - Entered message (attempt 1)`（`non_send_message=0`）；`state.ready` >300s=0 | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt`、`evidence/context-probe-090341.txt` | passed |
| AC-M2 | 重点复验 M2（#603）：回归签名计数 0 | 主日志 `NoneType=0`、`does not support item assignment=0`、`Error updating playback info cache=0`、`Failed to get song info=0`、`Failed to get playback info=0`；events 原始行命中同类签名均为 0；`Traceback=1` 仅 01:25:52 启动期已知瞬态（非 M2） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-M3 | 重点复验 M3（#604）：回归签名计数 0 | 主日志 `无法连接到 Appium 服务器=0`、`Appium 会话诊断=0`、`设备/ADB 链路=0`、`初始化 Appium Remote Driver 失败=0`；events 原始行命中同类签名均为 0；无 `_init_driver` 失败/会话创建失败（两次快照） | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt` | passed |
| AC-OBS | 新观察项复核：AC-LIVE 无样本、watchdog 无样本、3 条 W 孤立单次、启动期瞬态未复发、ADB 链路稳定 | 主日志 `Cannot seat=0`、`cannot find input box entry after one retry, message not sent=0`、旧 E `cannot find input box entry, might be in loading/chat screen=0`、`input_box_entry ... not found within 10 seconds=0`；events `message.dispatch.screen` 16 全 `sent:true`、`sent:false=0`（无 57 字符 `Cannot seat` 样本）；`_read_first_track=1`（04:00:28）、`_handle_occupied_seat=1` / `No occupant for seat=1`（08:51:36）、`close_button_1=1`（08:51:44）均孤立单次、事件驱动自愈；`expand_rescan_and_collapse=5` 但 E/TB=1 仅 01:25:52 启动瞬态、未复发；adb 双设备在线、探活 rc=0、events `driver.reinit.error=0`、`recovery.failed=0` | `evidence/remote-snap1-090220.txt`、`evidence/remote-snap2-090805.txt`、`evidence/context-probe-090341.txt` | passed |
| AC-ISSUE | issue / PR 巡检 | `gh issue list --state open` → `[]`；`--assignee forchain --label ready-for-agent --state open` → 空；`--label ready-for-agent --state open` → `[]`；`gh pr list --state open` → `[]`；活跃账号 `OutlierChainer`（未切账号）；不关闭/不新建 issue | `evidence/local-main-check.txt` | passed |
| AC-DEFER | 无生产样本/难重现项如实标注 | M1（#602）超时路径、M2（#603）None 分支、M3（#604）诊断分支无真机触发样本；AC-LIVE（run66 P2-C 修复路径）无 `Cannot seat ...` / `sent:false` 样本；`driver.request_timeout`/bounded_connection watchdog 无样本；P2-A/B/D/E/F 重试/回退分支、#598 多轮退避、run54 #1 `AlreadyRoomAdmin`、run59-P2-2 stale skip、#600 P2-A/B 失败分支、#596 markers、O4 礼物跨批去重、脚本化真机 E2E（无候选变更）→ **DEFER**，不伪造复现 | 本契约、执行报告 §Residual Risk | deferred |
| AC-ARCHIVE | 产出验收制品与 deploy 报告（不提交） | `docs/acceptance/blackbox-acceptance/2026-12-21-run67-smoke/**` 与 `docs/patrol/run67-deploy-report.md` 已写；**未 `git add`/`git commit`/`push`**（收尾节点统一归档） | 本目录、`run67-deploy-report.md` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 若发现远端 HEAD 与最新生产提交不一致或落后（理论上不应发生）：**立即停止**，不自行拉取/部署，用 worker_done 报告。
- 若只读核对发现服务停机：如实记录并报告（本轮未发生）。
- 发现新的功能性缺陷：不得在本节点修复；如实写入验收报告并评估是否影响 PASS 判定。
- `timers_running=true` 为操作者正常运营态（09:00 整点触发 3 条命令均 success），按已知状态核对，不判 FAIL，也不代做任何 Timer 操作。

## Review
- Reviewed by User: 任务书 run67-accept-smoke（`task_1ab714155c0a` / `ctx_8204eb8bf475`）授权只读验收 + 写制品 + 不提交；收尾节点统一归档。
- Approved version/date: v1.0 / 2026-12-21 09:02 CST
- Change history: v1.0 初版；快照 2 结果与最终判定见 execution-report.md。
