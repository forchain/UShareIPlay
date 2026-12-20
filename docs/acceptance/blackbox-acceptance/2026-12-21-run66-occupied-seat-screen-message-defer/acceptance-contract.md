# Acceptance Contract — run66 巡检必修项修复验收（PR #607 / `fix/occupied-seat-screen-message-defer`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-21
- workflow_id: run66-occupied-seat-screen-message-defer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/
- source_contract: 任务书 run66 验收（task `task_a83e93334b07` / dispatch `ctx_638b3f1c5b0a`）+ `docs/patrol/run66-patrol-report.md` §6.2/§7 + `docs/patrol/run66-fix-report.md` + `docs/patrol/run66-health-report.md`
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立判定 PR #607 是否满足 run66 唯一必修项 **P2-C（座位检查在资料卡打开期间同步发送公屏消息，导致 `Cannot seat ...` 等消息被资料卡遮挡、`message.dispatch.screen sent:false` ×2、`send_message:164 cannot find input box entry after one retry` ×2、`state.ready` 空窗约 44–45s）** 的修复；确认基础功能未受影响（远端服务健康、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock` 平衡、`queue_size:0`、聊天/播放在线链路、命令链路）；复核 run65 遗留 DEFER 项（`AC-LIVE` / `AC-CONTENTION` / `AC-PROD`）；明确给出「是否可合并并部署」的 GO / NO-GO 建议。
- Why this matters: 巡检报告 §6.2 认定 P2-C 是当前构建 894e6185 上唯一必修项（22:53:41 / 22:54:24，43s 内成串 2 次，57 字符消息 `Cannot seat Chainer: Seat 9 occupied by higher level user` `sent:false`，每次阻塞事件循环 44–45s）。修复把 `_handle_occupied_seat` 在 `async with avatar_card(...)` 内的三条公屏消息延后到资料卡关闭后再发，但**未部署、未重启、真机路径未演练**；验收结论必须由外部可观测证据支撑，不能以「代码看起来对」或「单测没报错」代替。
- Required completion date/context: run66（2026-12-21 CST）验收 → 写验收制品与 `docs/patrol/run66-accept-report.md` → 发判定给编排者 → worker_done。**不合并、不部署、不修改产品代码、不提交到 PR 分支。**

## Scope
- In scope:
  - 构建绑定：PR #607 head `93ddf9b`（代码提交 `b592034` + 修复报告提交 `93ddf9b`）vs base `origin/main` `ef088d2`；`gh pr view/checks` 元数据与 CI 状态；issue/PR 只读巡检。
  - 差分扫描：仅预期文件（`src/ushareiplay/modules/seat/use_cases.py`、`tests/test_seat_check.py`、`docs/patrol/run66-fix-report.md`）；配置/脚本/遗留物未改；`git diff --check` 干净；新增 src 行无轮询日志、无 `getattr`；`py_compile` 通过。
  - 修复验证（baseline `ef088d2` vs candidate `b592034`，同一独立探针 `probes/run66_probe.py`，仅经 `SeatService.check_user_specific_seat` 公共入口驱动）：
    1. `AC-FIX-P2C`：同级/更高级占座分支（seat 9 / Chainer L9 / occupant L9）→ `Cannot seat ...`（57 字符）在资料卡关闭后发送；资料卡挂载期间无发送尝试（`blocked_send_attempts=0`）；两条 `message.dispatch.screen` 均 `sent:true`。
    2. `AC-FIX-NONAME`：资料卡打开但昵称未渲染 → `Failed to verify occupant on seat 9` 在卡关闭后发送。
    3. `AC-FIX-MANAGE`：`click_seat_off_button` 失败 → `Unable to manage seat 9 for Chainer` 在卡关闭后发送。
    4. `AC-FIX-INVARIANT`：卡关闭先于发送；同级分支不点 `seat_off`；`Welcome` 仍在卡打开前；`seat_check` UI 锁释放；座位面板收起；仅 `seat_flow` 关卡。
  - 本地测试：`tests/test_seat_check.py`、`tests/test_architecture_boundaries.py`、全量 `pytest -q`。
  - 基础功能冒烟（远端只读，两次快照间隔 ≥5 分钟）：服务健康（SharePlay/Appium/uiautomator2 PID、Appium 200/ready、adb 双设备、日志推进）、`status.json`（`InChatReady` + 双锚点、`party_id_current=party_id_target`、`ui_lock=unlocked`、`queue_size=0`、`timers_running=true`）、`ui_lock`/`chat_backfill` 平衡、`state.ready` 持续推进与 gap、主日志 `Traceback=0` 与 W/E 明细、events 等级/计数/`recovery.*`/`driver.*`、聊天/播放在线链路（`chat.log`、`send_playing_message`、`Playback started/rejected`、`message.dispatch.screen`）、命令链路（`command.result` 成功/业务拒绝）、`data/room_state.json` 与遗留物未变。
  - run65 遗留 DEFER 复核：`AC-LIVE`（真机修复路径）、`AC-CONTENTION`（巡检脚本争用因果）、`AC-PROD`（部署后运行态）。
- Out of scope / Non-goals:
  - 合并（squash）、部署、远端 `git pull`/checkout/stash/clean、重启 Appium/SharePlay、修改产品代码/测试/配置/脚本。
  - 向 Soul 机器人投递任何命令；不 `adb connect`；不投递服务/Appium/tail/sqlite 面板；不改/清理远端遗留物与历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*` 已有文件。
  - 全量扫描 `artifacts/2026*`；只读当前 run 目录（`artifacts/20261220-220429-da1c68d2`）与主日志/chat 日志，逐行流式。
  - 启动子 agent / helper worker。
  - 对真机未演练项或争用归因伪造「已验证」。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读远端取证与写验收制品；不授予合并/部署/改代码。
- Acceptance Coordinator / Testing Agent: 本验收 worker（task `task_a83e93334b07` / dispatch `ctx_638b3f1c5b0a`）。验收任务书禁止启动子 agent，故采用**降级黑盒模式**：自写独立探针在 baseline/candidate 两个独立 worktree 用同一脚本取数、自采远端两次只读快照，不依赖修复自述测试数字，不宣称独立 Testing 子代理验证。
- Development Agent: 上游 `run66 修复`（task `task_d072bd5e43d9` / dispatch `ctx_7c05e80b0bed`），已提交 PR #607；本节点不修改其实现。
- Isolation note: Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session. 采用降级黑盒：在查阅实现细节前即冻结探针输入（公共入口 `check_user_specific_seat` + 替身 DOM 可观测行为），不以修复报告结论替代独立取证。

## Resources And Preconditions
- Environment: 本地 macOS（darwin，CST），worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix`（branch `fix/occupied-seat-screen-message-defer` @ `93ddf9b`）；临时 baseline worktree `/tmp/run66-acc-old`（detached `ef088d2`，验收后移除）；Python `/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix/.venv/bin/python`（3.13.5，pytest 9.0.2）。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 非 active；按纪律不切账号；仓库可读）；`origin` = `https://github.com/forchain/UShareIPlay`。
- Credentials / config: 无新增凭据。
- External systems: GitHub（PR #607 / issues）；远端 `tony@192.168.8.103` = herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `894e6185` / `v0.353.2`，**修复未部署**），日志 `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261220-220429-da1c68d2/`。
- Data access: 本地只读 git/pytest/探针；远端仅 `herdr --machine ushare-play-103 pane list|read|run`，只向已核对标题/cwd 的仓库 shell `w1:pA` 注入只读命令；脚本/输出落 `/tmp/run66_accept_*`。
- Safety limits: 远端全程只读；不重启服务；不改远端文件与遗留物；不向 `./appium.sh` / `bash ./run.sh` / `tail -f` / sqlite 面板注入；不 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；本地不改产品代码、不合并、不部署、不提交。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-DIFF | 差分范围仅预期文件、配置/脚本未改、无轮询日志/`getattr` | `git diff ef088d2..HEAD` + 新增 src 行扫描 + `py_compile` | `evidence/diff-scan.txt` | passed |
| AC-FIX-P2C | 同级占座分支 `Cannot seat ...` 在资料卡关闭后发送，无遮挡发送 | baseline/candidate 同探针 `AC-FIX-P2C` | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-FIX-NONAME | 昵称未渲染分支 `Failed to verify occupant on seat N` 延迟到卡关闭后 | 同探针 `AC-FIX-NONAME` | 同上 | passed |
| AC-FIX-MANAGE | `click_seat_off_button` 失败分支 `Unable to manage seat N` 延迟到卡关闭后 | 同探针 `AC-FIX-MANAGE` | 同上 | passed |
| AC-FIX-INVARIANT | 卡关闭先于发送、同级不点 `seat_off`、`Welcome` 在卡前、UI 锁释放、面板收起 | 探针 3 用例字段 | 同上 | passed |
| AC-R2-FALLBACK | 旧 P2-C 降级路径未被破坏：`soul_handler.send_message` 一次重试仍在、找不到输入框返回 `message not sent`；`soul_handler.py`/`message_dispatch.py` 未改 | 静态 diff + `tests/test_soul_handler_chat_window.py` | `evidence/r1-r2-static-evidence.txt`、`evidence/r2-soul-handler-retry.txt` | passed |
| AC-REGRESS-SEAT | `tests/test_seat_check.py` 全通过 | candidate `pytest tests/test_seat_check.py -q` | `evidence/pytest-seat-check.txt` | passed |
| AC-REGRESS-ARCH | architecture boundaries 护栏通过 | candidate `pytest tests/test_architecture_boundaries.py -q` | `evidence/pytest-architecture.txt` | passed |
| AC-REGRESS-FULL | 候选全量 pytest 0 failed | candidate `pytest -q` | `evidence/pytest-full-candidate.txt` | passed |
| AC-CI | PR #607 CI `Test` pass、OPEN/MERGEABLE/CLEAN | `gh pr checks/view 607` | `evidence/pr-and-issue-metadata.txt` | passed |
| AC-SCOPE | PR 范围/提交/无关联 issue/唯一 open PR | `gh pr view` + issue/PR 查询 | 同上 | passed |
| AC-REMOTE-HEALTH | 远端两次只读快照：PIDs 不变、HEAD 未变（修复未部署）、Appium 200/ready、adb 双设备、日志推进 | 两次快照（间隔 ≥5min） | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | passed |
| AC-REMOTE-STATE | 基础冒烟：`InChatReady`+双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id 一致、锁平衡、`Traceback=0`、room_state/遗留物未变 | 两次快照 `status.json`/主日志/events/sha256 | 同上 | passed |
| AC-REMOTE-EVENTS | 观测窗口（01:04:47→01:09:53）events 全 INFO、无新 W/E/TB、`driver.request_timeout=0`、`state.ready` 无 >90s/>300s gap | 两次快照 events/主日志统计 | 同上 | passed（窗口内） |
| AC-REMOTE-CHAIN | 聊天/播放/命令链路未受影响（`chat.log`、`send_playing_message`、`Playback*`、`command.result`、`screen`） | 主日志 + chat 日志 + events | 同上 | passed |
| AC-REMOTE-INCIDENT | 快照后追加只读观察：远端 ADB 设备链路故障（记录/归因/恢复） | 只读 events/主日志/status/adb devices（01:10–01:17 CST，含快照 3） | `evidence/remote-postsnapshot-incident.txt`、`evidence/remote-snap3.txt` | failed → 已自愈（环境异常，非 PR 回归） |
| AC-LIVE | run65 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + 真机修复路径演练 | 核对远端 HEAD 与事件样本 | `driver.request_timeout` 仍为 0；远端仍 `894e6185`（修复未部署）；**未触发 / 未验证** | deferred |
| AC-CONTENTION | run65 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律自检 | PATROL 报告 §4 已按纪律执行；因果仍**未证实** | deferred |
| AC-PROD | run65 DEFER 复核：合并/部署后运行态复核 | 阶段限制 | 验收阶段禁止合并/部署，未执行 | deferred |
| AC-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | 目录 + `git status` | `evidence/final-git-status.txt` | passed |

## Failure Classification
分类沿用 [`references/failures-and-remediation.md`](../references/failures-and-remediation.md)：本轮无 blocked/failed；deferred 项为「未触发/阶段限制/因果未证实」，不构成 FAIL，但不得宣称已验证。

## Review
- Reviewed by User: 任务书（run66 验收）预先授权验收契约内容与判定标准；本节点按任务书执行，不额外等待人工批准。
- Approved version/date: v1.0 · 2026-12-21 (CST)
- Change history: v1.0 初版（run66 验收）。
