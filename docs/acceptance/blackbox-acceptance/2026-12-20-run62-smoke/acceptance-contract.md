# Acceptance Contract — run62 生产构建只读冒烟验收（判定 B / 无修复分支 / 无部署）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-20
- workflow_id: run62-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run62-smoke/
- source_contract: 任务书 run62-accept-smoke（task `task_18c56cc89248` / dispatch `ctx_2654e321e56b`）+ run62 巡检报告 §7（判定 B）与 §8（下一轮关注点）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-20-run62-smoke/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run62 巡检判定 **B（不进入修复链）**——无修复分支、无独立 worktree、无 PR、无代码变更；因此本轮**不合并、不部署**。本节点对远端生产构建做**只读黑盒冒烟验收**，独立确认：①远端运行的是最新生产提交 `a9b5efe`（= PR #601 / tag `v0.351.2`），本地 `origin/main` 相对其仅多 docs 归档提交（`17c1467`），无代码落后 ⇒ 无部署必要；②服务/进程健康（SharePlay 存活、Appium 200/ready、adb 双设备、日志推进）；③主干功能在位（status 双锚点 + `InChatReady`、party_id 一致、Timer 运行态与整点触发成功、`ui_lock` 平衡、`state.ready` 持续推进、主日志 W/E/TB=0、events reinit/recovery/timeout=0）；④如实记录无生产样本/难重现项为 DEFER，不伪造复现。
- Why this matters: run62 巡检与 24h 复核证实当前构建 #601 零 W/E/TB、零 reinit/超时、无功能缺陷、无 open issue，上游判定 B 后修复链取消；验收节点需要独立取数确认生产构建一致且健康，并产出归档制品（收尾节点统一归档）。
- Required completion date/context: run62（2026-12-20 CST）只读验收 → 写验收制品与 `run62-deploy-report.md` → 不 `git add`/`git commit`（收尾节点统一归档）→ worker_done。

## Scope
- In scope:
  - 只读构建一致性核对：本地 `git rev-parse HEAD origin/main`、`git log --oneline a9b5efe..origin/main`、`git ls-remote origin refs/heads/main`；远端 `git rev-parse HEAD`/`origin/main`、`git log -1 --oneline`、`git tag --points-at HEAD`、`git status --short`、`git worktree list`；确认差集仅 docs 提交 ⇒ 无部署必要。
  - 只读健康检查与 ≥2 次快照（间隔 ≥5 分钟）：SharePlay/Appium 进程 PID 与启动时间、Appium `http://127.0.0.1:4723/status`、`adb devices -l`、主日志行数/字节/mtime 与 W·E·D·I·C/Traceback 计数、`chat.log` 行数/字节/mtime、`events.jsonl` 事件计数（`driver.reinit.*`/`driver.request_timeout`/`recovery.*`/`state.ready`/`state.snapshot` 锚点分布/`command.result` 成功失败/`message.dispatch.*`/`queue.*`）、`status.json`（`soul_ui_state`、`anchors`、`ui_lock`、`queue_size`、`party_id_*`、`timers_running`）、`data/room_state.json` 内容/大小/sha256/mtime、`Triggering timer` 整点记录、`ui_lock` acquired/released 计数。
  - 主干功能冒烟（只读日志/事件/状态观察，不向机器人投递命令）：服务/进程健康、Appium 200/ready、adb 双设备、房间与 party_id、Timer 运行态与整点触发结果、锁平衡、`state.ready` 推进、主日志 W/E/TB、events reinit/recovery/timeout 计数。
  - 观察窗两次快照对比（05:40:43 / 05:47:33 CST，间隔 6m50s）与 effect 归因。
  - issue 只读复核：`gh issue list`（open / ready-for-agent）与 `gh pr list`（open）。
  - 产出验收制品与 `docs/patrol/run62-deploy-report.md`（**不 `git add` / `git commit`**，收尾节点统一归档）。
- Out of scope / Non-goals:
  - 合并、部署、远端 `git pull`、重启 Appium/SharePlay、修改产品代码/测试/配置（本轮无修复可部署；任务书明确禁止）。
  - 向 Soul 机器人投递任何命令（`/`、`:` 均不投递）；脚本化真机 E2E（本轮无候选变更）。
  - 清理远端遗留物（` M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`。
  - 对无生产样本项（#601 六项 P2 修复路径、#600 尾段 90s 超时链路、#598 退避多轮、run54 #1、共享样本项、#596 markers）伪造复现或宣称已真机验证。
  - 启动子 agent / 启动 `run62-fix` / 寻找其分支或 worktree。

## Roles
- User: 通过 Orca 任务书授予验收契约、归档授权；收尾节点负责统一 `git add`/`commit`。
- Acceptance Coordinator / Testing Agent: 本节点（run62-accept-smoke，task `task_18c56cc89248` / dispatch `ctx_2654e321e56b`）。
- Development Agent: **无**——上游 `run62-fix`（task `task_080ca934e389`）已由编排者置为 `failed / cancelled`（判定 B → 无修复任务）。
- Isolation note: 单 worker 节点（任务书要求不启动子 agent）→ 子代理隔离不可用，采用单节点降级黑盒模式：不依赖上游巡检脚本结论，自写独立只读探针脚本（`evidence/snapshot-script.sh`，内嵌 events 分析器）经 herdr 面板独立取数，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（HEAD = origin/main `17c1467`，untracked：`.commandcode/`、`docs/patrol/run62-health-report.md`、`docs/patrol/run62-patrol-report.md`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `a9b5efe`），日志 `/home/tony/github.com/forchain/logs`，events `artifacts/20261220-014056-7a6c10db/`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据。
- External systems: GitHub（issues/PRs）；远端 Appium（`127.0.0.1:4723`）；Soul App 现场（只读）；herdr 面板 `w1:pA`（仓库 shell，唯一注入目标）。
- Data access: 远端只读 `git`/`ps`/`curl`/`adb devices`/`wc`/`stat`/`sha256sum`/`grep`/`awk`/`tail`/`cat`/python3 读 `events.jsonl`；本地只读 `git`/`gh`。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启服务；不投递任何 `/` 或 `:` 命令；不改远端文件与遗留物；不在本地 `git add`/`commit`/`push`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | 远端生产构建 = 最新生产提交 `a9b5efe`（本地 `origin/main` 仅多 docs 提交，无代码落后） | 远端 HEAD=`a9b5efe…`、`main`、tag `v0.351.2`、`git status --short` 仅既有脏项、`git worktree list` 仅主工作区；本地 HEAD=origin/main=`17c1467`，`git log --oneline a9b5efe..origin/main` 仅 `17c1467 docs: 归档 run61 巡检报告`，`git ls-remote origin refs/heads/main`=`17c1467…`；无 open PR、无 run62 修复分支/worktree | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt`、`evidence/local-main-check.txt` | passed |
| AC-HEALTH | 服务健康：SharePlay/Appium/adb/日志推进 | 两次快照：SharePlay PIDs `3610524/3610552/3610555`（01:40:54–55 CST 起，未变）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50 起），HTTP 200 `ready:true` v2.13.1；adb 双设备 `device`；主日志 928→930 行 / 83573→83783 B / mtime 05:38:47→05:46:03 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed |
| AC-LOG | 日志/事件静默性：主日志 W/E/TB=0、无停机/暂停；events reinit/recovery/timeout=0 | 两次快照主日志 `W=0 E=0 TB=0 D=322 I=538→540 C=11`；`Application stopped=0`；`logger_init=2`（=一次启动 #601）；`Timer_started=1/stopped=0`；`paused_true=0`；events `driver.reinit.start/ok/error=0/0/0`、`driver.request_timeout=0`、`recovery.reinitialized/failed/retry/retry_failed=0`；levels 全 INFO（23123→23825 条） | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed |
| AC-SMOKE-STATE | 冒烟：UI 状态与锚点 / party_id 一致 | 两次 `status.json`：`soul_ui_state=InChatReady`、`anchors=[message_content,input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`（ts 05:40:41 / 05:47:32）；events `state.snapshot` 7686→7920 中 7685→7919 双锚点、缺 `message_content` 仅 1 条（既有单条瞬态）；`data/room_state.json` 内容 `{"expected_party_id": null}`（27 B，sha256 `71a68c…`，mtime 12-19 10:16:09 未变） | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed |
| AC-SMOKE-TIMER | 冒烟：Timer 运行态与整点触发结果 | `timers_running=true`（两次）；`Loaded 33 timers` 启动标记与 `Timer manager started`=1；`Triggering timer` 02:00 `keyword_2`、03:00 `keyword_3`、04:00 `keyword_4`、05:00 `keyword_5`（4 次，两次快照一致）；events `command.result`=8（7 success + 1 既有 `/seat 3` 业务拒绝 `User Macaron has no empty adjacent seat`，silent INFO）、`command.retry=0`、`queue.drain.start/end=8/8`、`message.dispatch.screen=8`（sent:true 由上游巡检证实） | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed（06:00 窗口未到） |
| AC-LOCK | 冒烟：`ui_lock` acquired/released 平衡 | 主日志 `ui_lock acquired=38 / released=38`（两次快照一致，无新增未释放） | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed |
| AC-READY | 冒烟：`state.ready` 持续推进（读链路在位） | events `state.ready` 7685→7919（+234 / 410s），last_ts 05:40:43→05:47:32；`state.snapshot` 7686→7920 同步推进 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | passed |
| AC-ISSUE | issue / PR 巡检 | `gh issue list --state open` → `[]`；`--assignee forchain --label ready-for-agent --state open` → 空；`gh pr list --state open` → `[]`；活跃账号 `forchain`；不关闭/不新建 issue | `evidence/local-main-check.txt` | passed |
| AC-DEFER | 无生产样本/难重现项如实标注 | #601 六项 P2 修复路径（新 marker 0、无触发样本）、#600 尾段 invite 90s 超时链路（pre-#601，当前构建 reinit/timeout=0）、#598 10 分钟退避多轮、run54 #1 `AlreadyRoomAdmin`、run59-P2-1/P2-2、#600 P2-A/P2-B 重试分支、#596 markers、脚本化真机 E2E（无候选变更）、06:00 整点窗口 → **DEFER**，不伪造复现 | 本契约、执行报告 §Residual Risk | deferred |
| AC-ARCHIVE | 产出验收制品与 deploy 报告（不提交） | `docs/acceptance/blackbox-acceptance/2026-12-20-run62-smoke/**` 与 `docs/patrol/run62-deploy-report.md` 已写；**未 `git add`/`git commit`/`push`**（收尾节点统一归档） | 本目录、`run62-deploy-report.md` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 若发现远端 HEAD 与最新生产提交不一致或落后（理论上不应发生）：**立即停止**，不自行拉取/部署，用 worker_done 报告。
- 若只读核对发现服务停机：如实记录并报告（本轮未发生）。
- 发现新的功能性缺陷：不得在本节点修复；如实写入验收报告并评估是否影响 PASS 判定。

## Review
- Reviewed by User: 任务书 run62-accept-smoke（`task_18c56cc89248` / `ctx_2654e321e56b`）授权只读验收 + 写制品 + 不提交；收尾节点统一归档。
- Approved version/date: v1.0 / 2026-12-20 05:39 CST
- Change history: v1.0 初版。
