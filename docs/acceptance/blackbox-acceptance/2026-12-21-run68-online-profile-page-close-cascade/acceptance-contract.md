# Acceptance Contract — run68 巡检必修项修复验收（PR #608 / `fix/online-profile-page-close-cascade`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-21
- workflow_id: run68-online-profile-page-close-cascade
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run68-online-profile-page-close-cascade/
- source_contract: 任务书 run68 验收（task `task_aa91c443a67b` / dispatch `ctx_b18cbf8c9dee` / run `run_4aa93b473bd1`）+ `docs/patrol/run68-patrol-report.md` §6.2/§7 + `docs/patrol/run68-fix-report.md` + `docs/patrol/run68-health-report.md` + 编排者 PR 节点结论（PR #608）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-21-run68-online-profile-page-close-cascade/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立判定 PR #608 是否满足 run68 唯一必修项 **P1（`/admin` 对已是房管者 `AlreadyRoomAdmin` 后资料页收尾失败 → 同批 `/seat` 返回「座位面板展开失败：面板按钮不可用」→ 主循环两次 `press_back` + 53s 非就绪；同一序列 24h 内 3 次复现）** 的修复；独立验证基础功能未受影响；复核 run65/run66/run67 遗留 DEFER 项（`AC-LIVE` / `AC-CONTENTION` / `AC-PROD`）；明确给出「是否可合并并部署」的 GO / NO-GO 建议。
- Why this matters: 修复把资料页收尾改为「确证底栏判据 `bottomOperationContainer` 在屏 → 按一次系统返回退出资料页 → `close_profile_card` 用 `ivClose` 收掉仍开着的抽屉」，但**修复构建尚未部署**（远端仍运行旧构建 `e3f8145` / `v0.354.2`），真机路径无法在本节点演练。验收结论必须由外部可观测证据支撑；对无法验证的项必须标注 **DEFER** 与「该缺陷难复现，修复路径未被真机演练」，**不得**据此判「已修复」。
- Required completion date/context: run68（2026-12-21 CST）验收 → 写验收制品与 `docs/patrol/run68-accept-report.md` → 发判定给编排者 → worker_done。**不合并、不部署、不修改产品代码、不 `git add`/`commit`/`push`。**

## Scope
- In scope:
  - 构建绑定：PR #608 head `6f44b91`（代码提交 `a3b6f44` + 修复报告提交 `6f44b91`；合并须 squash）vs base `origin/main` `213c92b`；`gh pr view/checks` 元数据与 CI 状态；issue/PR 只读巡检。
  - 差分扫描：仅预期 8 文件；`git diff --check`、`py_compile`、ruff；新增 src 行无轮询日志/无新动态反射风格。
  - 修复行为差分验证（baseline `213c92b` vs candidate `6f44b91`，同一独立探针 `probes/run68_probe.py`，只经 `OnlineDrawer.close_profile_card` / `SoulOnlineDrawerDriver.dismiss_profile_card` 公开入口驱动，替身 DOM 按 2026-12-21 真机 page_source 形态建模）：
    1. `AC-PROBE-CLOSE`：资料页在屏（`sender_nickname` + `profile_page_actions`，无任何 `ivClose`/`iv_close`），抽屉仍在后面 → candidate 一次返回退出资料页 + 用 `ivClose` 关抽屉，返回 True；baseline 2 轮 3 键全超时、资料页+抽屉仍悬置，返回 False。
    2. `AC-PROBE-SAFETY`：缺底栏判据拒绝按返回（`press_backs=0`）；房间态幂等 True；按返回后资料页仍在时只按一次、如实 False。
  - 本地测试：定向 7 文件 `pytest -q`（210 项）、`tests/test_architecture_boundaries.py`、全量 `pytest -q`。
  - 基础功能冒烟（远端只读，两次快照间隔 ≥5 分钟）：服务健康（SharePlay/Appium/uiautomator2 PID、Appium 200/ready、adb 双设备与探活、日志推进）、`status.json`（`InChatReady` + 双锚点、`party_id_current=party_id_target`、`ui_lock=unlocked`、`queue_size=0`、`timers_running=true`）、`ui_lock`/`chat_backfill` 平衡、`state.ready` 持续推进与 gap、主日志 `Traceback=1`（仅已知 01:25:52 启动瞬态）/观测窗内无新增 W/E、events 等级/计数/`recovery.*`/`driver.*`、聊天/播放在线链路（`chat.log`、`send_playing_message`、`Playback started/rejected/failed`、`message.dispatch.screen`）、命令链路（`command.result` 成功/业务拒绝）、Timer 运行态与整点触发结果、`data/room_state.json` 内容与远端遗留物。
  - 必修项回归签名远端复核：在旧构建上统计观察窗（快照 1→2）新增的级联签名（`online_users_close`/`close_button`/`close_button_1` 1.5s 超时、`close_profile_card` W、`_toggle` W、`react_to_page` W、`座位面板展开失败`）与修复新 marker（`dismiss_profile_card`/`profile_page_actions`/`bottomOperationContainer`/「资料页在屏但缺少底栏判据」）；并记录巡检结束后、验收开始前远端发生的非 PR 事件（10:23 派对关闭→自动重建、10:32 礼物、10:33–10:35 修复节点取证、10:41/11:00 用户/Timer 活动）。
  - run65/run66/run67 遗留 DEFER 复核：`AC-LIVE`、`AC-CONTENTION`、`AC-PROD`。
  - 纳入开发计划的 issue 验收：本轮无关联 issue（巡检 4 条只读查询全 `[]`；本节点复核）。
- Out of scope / Non-goals:
  - 合并（squash）、部署、远端 `git pull`/checkout/stash/clean、重启 Appium/SharePlay、修改产品代码/测试/配置/脚本。
  - 向 Soul 机器人投递任何命令（`/` 与 `:` 均不投递）；不 `adb connect`；不向 `./appium.sh`/`bash ./run.sh`/`tail -f`/sqlite 面板注入；不改/清理远端遗留物与历史 `/tmp/run6x_*`、`/tmp/run67_*` 已有文件。
  - 全量扫描 `artifacts/2026*`；只读明确列出的当前 run 目录（`artifacts/20261221-012522-095e1a05`）与主日志/chat 日志，逐行流式。
  - 启动子 agent / helper worker。
  - 对真机未演练项伪造「已验证 / 已修复」。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读远端取证与写验收制品；不授予合并/部署/改代码/提交。
- Acceptance Coordinator / Testing Agent: 本验收 worker（task `task_aa91c443a67b` / dispatch `ctx_b18cbf8c9dee` / run `run_4aa93b473bd1`）。验收任务书禁止启动子 agent，故采用**降级黑盒模式**：自写独立探针与只读快照脚本，在 baseline/candidate 两个独立 worktree 用同一探针差分，独立采远端两次快照；不依赖修复自述测试数字，不宣称独立 Testing 子代理验证。
- Development Agent: 上游 `run68 修复`（task `task_2fd5c4f04b08` / dispatch `ctx_0c13f64fac45`），已提交 PR #608；本节点不修改其实现。
- Isolation note: Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session. 采用降级黑盒：探针输入在自写探针中冻结为真机 page_source 形态 + 公开端口入口；修复报告仅用于需求对照，不作为行为证据。

## Resources And Preconditions
- Environment: 本地 macOS（darwin，CST），worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run68-fix`（branch `fix/online-profile-page-close-cascade` @ `6f44b91`）；临时 baseline worktree `/tmp/run68-acc-baseline`（detached `213c92b`，探针后已移除）；Python `.venv/bin/python`（3.13.5）。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 非 active；按纪律不切账号；仓库可读）；`origin` = `https://github.com/forchain/UShareIPlay`。
- Credentials / config: 无新增凭据。
- External systems: GitHub（PR #608 / issues）；远端 `tony@192.168.8.103` = herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `e3f8145` / `v0.354.2`，**修复未部署**），日志 `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261221-012522-095e1a05/`。
- Data access: 本地只读 git/pytest/探针；远端仅 `herdr --machine ushare-play-103 pane list|read|run`，只向已核对标题/cwd 的仓库 shell `w1:pA` 注入只读命令；脚本/输出落 `/tmp/run68_accept_*`。
- Safety limits: 远端全程只读；不重启服务；不改远端文件与遗留物；不向 `./appium.sh` / `bash ./run.sh` / `tail -f` / sqlite 面板注入；不 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；本地不改产品代码、不合并、不部署、不提交。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | PR #608 head = `6f44b91`（2 提交，合并须 squash），base `origin/main` `213c92b`；远端仍 `e3f8145` / `v0.354.2`（修复未部署） | 本地 `git rev-parse/log/status/worktree`；`gh pr view 608`；远端快照 HEAD/tag/status/worktree | `evidence/local-main-check.txt`、`evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt` | passed |
| AC-DIFF | 差分仅 8 个预期文件；`diff --check` 干净；`py_compile` 通过；ruff 无新增 finding；无新增轮询日志 | `git diff 213c92b..6f44b91` + 新增行扫描 + 静态检查 | `evidence/diff-scan.txt` | passed |
| AC-PROBE-CLOSE | 修复行为：资料页无页内关闭键 → candidate 一次返回退资料页 + `ivClose` 关抽屉返回 True；baseline 2 轮 3 键全超时且资料页+抽屉悬置返回 False | baseline/candidate 同探针 `AC-FIX-ALREADY-ADMIN-CLOSE` | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-PROBE-SAFETY | 安全不变量：缺底栏判据拒按返回（0 次）；房间态幂等 True；按返回无效时只按一次并返回 False | 同探针 `AC-FIX-NO-MARKER` / `AC-FIX-IDEMPOTENT` / `AC-FIX-BACK-STICKS` | 同上 | passed |
| AC-REGRESS-TARGETED | 定向 7 文件 pytest 0 failed | `pytest tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py tests/test_gift_via_online_drawer.py tests/test_username_identity_resolution.py tests/test_private_reply_sender.py tests/test_online_lookup_seat_fallback.py tests/test_config_loader.py -q` | `evidence/pytest-targeted.txt` | passed |
| AC-REGRESS-ARCH | architecture boundaries 护栏 0 failed | `pytest tests/test_architecture_boundaries.py -q` | `evidence/pytest-architecture.txt` | passed |
| AC-REGRESS-FULL | 候选全量 pytest 0 failed | `pytest -q` | `evidence/pytest-full.txt` | passed |
| AC-CI | PR #608 CI `Test pass` 且 OPEN/MERGEABLE/CLEAN | `gh pr checks 608`、`gh pr view 608` | `evidence/local-main-check.txt` | passed |
| AC-SCOPE | PR 范围/提交/无关联 issue/唯一 open PR | `gh pr view` + issue/PR 只读查询 | 同上 | passed |
| AC-REMOTE-HEALTH | 远端两次只读快照（间隔 319s ≥5min）：PIDs 不变、HEAD 未变（修复未部署）、Appium 200/ready、adb 双设备探活 rc=0、日志推进 | 快照 1（11:01:29）/ 快照 2（11:06:48 CST） | `evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt` | passed |
| AC-REMOTE-STATE | 基础冒烟：`InChatReady`+双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id 一致、`timers_running=true`、锁平衡、`Traceback=1`（仅 01:25:52 已知启动瞬态）、room_state 内容/遗留物 | 两次快照 `status.json`/主日志/events/sha256/`git status` | 同上 | passed |
| AC-REMOTE-EVENTS | 观测窗口内 events 全 INFO、无新增 W/E/TB、`driver.request_timeout=0`、`recovery` 计数 1/0/1/0/0、`state.ready` 推进且 >300s gap=0；巡检后新事件归因 | 两次快照 events/主日志统计 + 10:22–10:26 日志摘录 | 同上、`evidence/remote-peek-postpatrol-1022-1026.txt` | passed（窗口内） |
| AC-SMOKE-CHAIN | 聊天/播放/命令链路未受影响（`chat.log` 推进、`Playback started`、`Playback failed/rejected=0`、`command.result`、`message.dispatch.screen` 全 `sent:true`、11:00 Timer 命令 success） | 主日志 + chat 日志 + events | 同上 | passed |
| AC-FIX-REGRESSION | 必修项 1 回归签名远端复核：观察窗内无新增级联签名/无新 marker；旧构建历史 09:56 集群仍在；**该缺陷难复现，修复路径未被真机演练** | 两次快照主日志 markers/signatures + events | 同上 | deferred |
| AC-LIVE | run65/66/67 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + P2-C 修复真机路径样本 | 核对远端 HEAD 与事件样本 | `driver.request_timeout=0`、`Cannot seat=0`、`cannot find input box entry after one retry=0`、`sent:false=0`；远端仍 `e3f8145`；**未触发 / 未验证** | deferred |
| AC-CONTENTION | run65/66/67 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律自检 | 仅读 1 个当前 run 目录 + 主日志/chat，流式；无主机监控数据 → **已证实按纪律执行；因果未证实** | deferred |
| AC-PROD | run65/66/67 DEFER 复核：部署后运行态连续性 | 阶段限制 | 验收阶段禁止合并/部署；仅旧构建观察窗连续健康；**部署后连续性未验证** | deferred |
| AC-ISSUE | 纳入开发计划的 issue 验收 | `gh issue list`（open / ready-for-agent）与 `gh pr list`（open） | 全部 `[]`；纳入 issue 清单为空，无 issue 验收证据（不适用） | passed |
| AC-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | 目录 + `git status` | 制品与 `docs/patrol/run68-accept-report.md` 已写；`git status` 仅新增未跟踪验收目录/报告；产品代码零改动；未 commit/push/merge/deploy；baseline worktree 已移除 | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）：本轮无 blocked/failed；deferred 项为「未触发 / 阶段限制 / 因果未证实」，不构成 FAIL，但不得宣称已验证。观察项（非 FAIL、供下一轮）：10:23:48 派对关闭→自动重建（旧构建自愈）；`_read_first_track` 04:00:28；`No occupant for seat N` ×2；`expand_rescan_and_collapse` 01:25:52 启动瞬态；10:33–10:35 修复节点取证新增 8 条 W（已在修复报告 §8 披露）。

## Review
- Reviewed by User: 任务书（run68 验收）预先授权验收契约内容与判定标准；本节点按任务书执行，不额外等待人工批准。
- Approved version/date: v1.0 · 2026-12-21 (CST)
- Change history: v1.0 初版（run68 验收）。
