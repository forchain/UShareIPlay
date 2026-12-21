# Acceptance Contract — run69 巡检必修项修复验收（PR #609 / `fix/seat-panel-stale-retry`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-21
- workflow_id: run69-seat-retry-radar-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run69-seat-retry-radar-timeout/
- source_contract: 任务书 run69 验收（task `task_d338aa9f4b69` / dispatch `ctx_dd9681fb5766` / run `run_2e7d31e5f6fa`）+ `docs/patrol/run69-patrol-report.md` §6.2/§7 + `docs/patrol/run69-fix-report.md` + 编排者 PR 节点结论（PR #609）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-21-run69-seat-retry-radar-timeout/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立判定 PR #609 是否满足 run69 巡检裁定的 2 个必修项——**P1（`accompany_user` / `/seat` 座位扫描 stale `userRoot`：`snapshot_desks` 仅 2 次即时重试、无退避，连续重绘时第二次 stale 抛出并冒泡成 `Traceback` E 级 + 命令 `success=false`，14:10:34 真机复现）**与 **P2（`/radio radar` 雷达电台路径 15:00 两次尝试各 15s 超时、命令 `success=false`，根因未确证）**；独立验证基础功能未受影响；复核 run66–run68 遗留 DEFER 项（`AC-LIVE` / `AC-CONTENTION` / `AC-PROD` / **`AC-FIX-REGRESSION`（run68 P1 修复真机路径，run69 巡检称 14:10 已观测到生效，需独立复核）**）；明确给出「是否可合并并部署」的 GO / NO-GO 建议。
- Why this matters: 远端运行的是旧构建 `edc4b62` / `v0.355.2`（PR #609 未部署），P1/P2 修复构建无法在本节点真机演练。验收结论必须由外部可观测证据支撑；离线差分探针只能证明行为差分，不能冒充真机验证。对真机未演练项必须标注 **DEFER** 与「**该缺陷难复现，修复路径未被真机演练**」，**不得**据此判「已修复」；同时对 run68 已部署的 P1 修复路径做独立日志复核，若属实把 run68 的 DEFER 转为「已证实」。
- Required completion date/context: run69（2026-12-21 CST）验收 → 写验收制品与 `docs/patrol/run69-accept-report.md` → 发判定给编排者 → worker_done。**不合并、不部署、不修改产品代码、不 `git add`/`commit`/`push`。**

## Scope
- In scope:
  - 构建绑定：PR #609 head `0faa49d`（`a5936fe` 代码 + `0faa49d` 修复报告；合并须 squash）vs base `origin/main` `5333e03`；`gh pr view/checks`；issue/PR 只读巡检。
  - 差分扫描：仅预期 6 文件；`git diff --check`、`py_compile`、ruff；新增 src 行无新增轮询日志。
  - 修复行为差分验证（baseline `5333e03` vs candidate `0faa49d`，同一独立探针 `probes/run69_probe.py`，只经公开入口 `SeatPanelDriver.snapshot_desks` / `expand_and_find_desk_snapshots`、`SeatService.accompany_user`、`QQMusicUIDriver.start_playback(RADIO/radar)` 驱动，替身 DOM 按 run69 巡检现场形态建模，**非真机**）：
    1. `AC-PROBE-SEAT-STALE`：连续两次 stale 后第三次恢复 → candidate 退避 2×0.5s 返回 6 快照；baseline 抛 `StaleElementReferenceException`。
    2. `AC-PROBE-SEAT-PERSIST`：持久 stale → candidate 返回 `[]` + 可读失败原因、不抛异常；baseline 抛异常。
    3. `AC-PROBE-SEAT-RESCAN`：`expand_and_find_desk_snapshots` 整批持续重绘 → candidate 重新展开重扫成功；baseline 抛异常。
    4. `AC-PROBE-ACCOMPANY`：`accompany_user` 端到端：一次重绘后 candidate 完成扫描且 E 级无 `Traceback`；baseline E 级 `Traceback` + 失败错误；持续重绘时 candidate 返回可读扫描失败 + WARNING、无 `Traceback`，baseline Traceback。
    5. `AC-PROBE-RADAR-TIMEOUT`：雷达页始终不就绪 → baseline 15s 超时、不读 page_source、无 artifact/事件、无 evidence 摘要；candidate 30s 超时、读 page_source 1 次、落盘 `radar_timeout_page_source.xml`、发 `artifact.page_source`（`reason=radio_radar_timeout`）、WARNING 含 evidence 摘要。
    6. `AC-PROBE-RADAR-SLOW`：雷达页 20s 才渲染出 `radar_song` → baseline 15s 预算失败；candidate 30s 预算成功。
    7. `AC-PROBE-RADAR-GAP`：无 driver → candidate 照常失败并说明 `page_source unavailable (no driver)`，不抛异常。
  - 本地测试：定向 2 文件（`test_seat_panel_driver.py`、`test_radio_seam.py`）、相关 7 文件回归、`test_architecture_boundaries.py`、全量 `pytest -q`。
  - 基础功能冒烟（远端只读，两次快照间隔 ≥5 分钟）：服务健康（SharePlay/Appium/uiautomator2 PID、Appium 200/ready、adb 双设备探活、日志推进）、`status.json`（`InChatReady` + 双锚点、`party_id_current=party_id_target`、`ui_lock=unlocked`、`queue_size=0`、`timers_running`）、`ui_lock`/`chat_backfill` 平衡、主日志 `levels`/`Traceback`、events 全 INFO/`state.ready` 推进与 gap、聊天/播放/命令链路（`chat.log`、`send_playing_message`、`Playback*`、`message.dispatch.screen`、`command.result`）、routing/Timer 运营态、`data/room_state.json` 与远端遗留物。
  - 必修项真机回归验收：`AC-P1-PROD`（P1 修复构建真机行为）、`AC-P2-PROD`（P2 修复构建真机行为 + 现场取证）。
  - 遗留 DEFER 复核：`AC-FIX-REGRESSION`（独立复核 run69 巡检 14:10 的 run68 P1 证据）、`AC-LIVE`、`AC-CONTENTION`、`AC-PROD`。
  - 纳入开发计划的 issue 验收：本轮无关联 issue（巡检 4 条只读查询全 `[]`；本节点复核）。
- Out of scope / Non-goals:
  - 合并（squash）、部署、远端 `git pull`/checkout/stash/clean、重启 Appium/SharePlay、修改产品代码/测试/配置/脚本。
  - 向 Soul 机器人投递任何命令（`/` 与 `:` 均不投递）；不 `adb connect`；不向 `./appium.sh`/`bash ./run.sh`/`tail -f`/sqlite 面板注入；不改/清理远端遗留物与历史 `/tmp/run6x_*`、`/tmp/run68_*` 已有文件。
  - 全量扫描 `artifacts/2026*`；只读明确列出的当前 run 目录（`artifacts/20261221-111917-9aa6eb25`）与主日志/chat 日志，逐行流式；不做全量历史日志 grep。
  - 启动子 agent / helper worker。
  - 对真机未演练项伪造「已验证 / 已修复」。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读远端取证与写验收制品；不授予合并/部署/改代码/提交。
- Acceptance Coordinator / Testing Agent: 本验收 worker（task `task_d338aa9f4b69` / dispatch `ctx_dd9681fb5766` / run `run_2e7d31e5f6fa`）。验收任务书禁止启动子 agent，故采用**降级黑盒模式**：自写独立探针与只读快照脚本，在 baseline/candidate 两个独立 worktree 用同一探针差分，独立采远端两次快照；不依赖修复自述测试数字，不宣称独立 Testing 子代理验证。
- Development Agent: 上游 `run69 修复`（task `task_a32379a5414a` / dispatch `ctx_3b81afa9d0d3`），已提交 PR #609；本节点不修改其实现。
- Isolation note: Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session. 采用降级黑盒：探针输入在自写探针中冻结为 run69 巡检现场形态（RecyclerView stale 时序 / 雷达页慢渲染与 page_source 形态）+ 公开端口入口；修复报告仅用于需求对照，不作为行为证据。

## Resources And Preconditions
- Environment: 本地 macOS（darwin，CST），worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run69-fix`（branch `fix/seat-panel-stale-retry` @ `0faa49d`）；临时 baseline worktree `/tmp/run69-acc-baseline`（detached `5333e03`，探针后移除）；Python `.venv/bin/python`（3.13）。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 非 active；按纪律不切账号；仓库可读）；`origin` = `https://github.com/forchain/UShareIPlay`。
- Credentials / config: 无新增凭据。
- External systems: GitHub（PR #609 / issues）；远端 `tony@192.168.8.103` = herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `edc4b62` / `v0.355.2`，**PR #609 未部署**），日志 `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261221-111917-9aa6eb25/`。
- Data access: 本地只读 git/pytest/探针；远端仅 `herdr --machine ushare-play-103 pane list|read|run`，只向已核对标题/cwd 的仓库 shell `w1:pA` 注入只读命令；脚本/输出落 `/tmp/run69_accept_*`。
- Safety limits: 远端全程只读；不重启服务；不改远端文件与遗留物；不向 `./appium.sh` / `bash ./run.sh` / `tail -f` / sqlite 面板注入；不 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；本地不改产品代码、不合并、不部署、不提交。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | PR #609 head = `0faa49d`（2 提交，合并须 squash），base `origin/main` `5333e03`；远端仍 `edc4b62` / `v0.355.2`（修复未部署） | 本地 `git rev-parse/log/status/worktree`；`gh pr view 609`；远端快照 HEAD/tag/status/worktree | `evidence/local-main-check.txt`、`evidence/remote-snap1-161405.txt`、`evidence/remote-snap2-161909.txt` | passed |
| AC-DIFF | 差分仅 6 个预期文件；`diff --check` 干净；`py_compile` 通过；新增 src 行无新增轮询日志；ruff 新增 finding 如实披露 | `git diff 5333e03..0faa49d` + 新增行扫描 + 静态检查 | `evidence/diff-scan.txt` | passed |
| AC-PROBE-SEAT-STALE | P1 行为差分：连续两次 stale → candidate 退避 2×0.5s 返回 6 快照；baseline 抛 `StaleElementReferenceException` | baseline/candidate 同探针 `SEAT-STALE-TWICE-RECOVER` | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-PROBE-SEAT-PERSIST | P1 行为差分：持久 stale → candidate `[]` + 可读原因，不抛异常；baseline 抛异常 | 同探针 `SEAT-PERSISTENT-STALE` | 同上 | passed |
| AC-PROBE-SEAT-RESCAN | P1 行为差分：整批持续重绘 → candidate 重新展开重扫成功；baseline 抛异常 | 同探针 `SEAT-EXPAND-RESCAN-RECOVER` | 同上 | passed |
| AC-PROBE-ACCOMPANY | P1 端到端差分：`accompany_user` 一次重绘后 candidate 完成扫描、无 `Traceback` E；持续重绘返回可读失败 + WARNING、无 `Traceback`；baseline 均记 `Traceback` E 并返回 stale 错误 | 同探针 `ACCOMPANY-REDRAW-RECOVER`、`ACCOMPANY-PERSISTENT-STALE` | 同上 | passed |
| AC-PROBE-RADAR-TIMEOUT | P2 行为差分：超时预算 15s→30s；candidate 超时读 page_source 1 次、落盘 XML、发 `artifact.page_source`、WARNING 含 evidence 摘要；baseline 均无 | 同探针 `RADAR-TIMEOUT-15VS30` | 同上 | passed |
| AC-PROBE-RADAR-SLOW | P2 行为差分：雷达页 20s 才渲染出 `radar_song` → baseline 15s 预算失败；candidate 30s 预算成功 | 同探针 `RADAR-SLOW-20S` | 同上 | passed |
| AC-PROBE-RADAR-GAP | P2 取证缺口：无 driver → candidate 照常失败并说明 `page_source unavailable (no driver)`，不抛异常 | 同探针 `RADAR-NO-DRIVER` | 同上 | passed |
| AC-REGRESS-TARGETED | 定向 2 文件 pytest 0 failed | `pytest tests/test_seat_panel_driver.py tests/test_radio_seam.py -q` | `evidence/pytest-targeted.txt` | passed |
| AC-REGRESS-RELATED | 相关 7 文件回归 0 failed | `pytest tests/test_seat_use_cases.py tests/test_seat_panel_delegation.py tests/test_seat_observation.py tests/test_seat_subsystem_consolidation.py tests/test_seat_panel_reader.py tests/test_qqmusic_ui_driver.py tests/test_username_identity_resolution.py -q` | `evidence/pytest-related.txt` | passed |
| AC-REGRESS-ARCH | architecture boundaries 护栏 0 failed | `pytest tests/test_architecture_boundaries.py -q` | `evidence/pytest-architecture.txt` | passed |
| AC-REGRESS-FULL | 候选全量 pytest 0 failed | `pytest -q` | `evidence/pytest-full.txt` | passed |
| AC-CI | PR #609 CI `Test pass` 且 OPEN/MERGEABLE/CLEAN | `gh pr checks 609`、`gh pr view 609` | `evidence/local-main-check.txt` | passed |
| AC-SCOPE | PR 范围/提交/无关联 issue/唯一 open PR | `gh pr view` + issue/PR 只读查询 | 同上 | passed |
| AC-REMOTE-HEALTH | 远端两次只读快照（间隔 308s ≥5min）：PIDs 不变、HEAD 未变（修复未部署）、Appium 200/ready、adb 双设备探活 rc=0、日志推进 | 快照 1（16:14:01）/ 快照 2（16:19:09 CST） | `evidence/remote-snap1-161405.txt`、`evidence/remote-snap2-161909.txt` | passed |
| AC-REMOTE-STATE | 基础冒烟：`InChatReady` + 双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id 一致、`timers_running=false`（用户 15:15:12 停用）、锁平衡、`Traceback=1`（14:10:34 旧构建历史）、room_state 内容/遗留物 | 两次快照 `status.json`/主日志/events/sha256/`git status` | 同上 | passed |
| AC-REMOTE-EVENTS | 观测窗口内 events 全 INFO、无新增 W/E/TB、`driver.request_timeout=0`、无 recovery/reinit 事件、`state.ready` 推进且 >300s gap=0；巡检后新 W 已逐条归因 | 两次快照 events/主日志统计 + 15:48–16:08 日志摘录 | 同上、`evidence/remote-postpatrol-w-context.txt` | passed（窗口内） |
| AC-SMOKE-CHAIN | 聊天/播放/命令链路未受影响（`chat.log` 推进、`send_playing_message`、`Playback started=7` / `failed=2`（15:00 radar 旧构建）/ `rejected=0`、`command.result` 46（39 ok / 7 已知 fail）、`message.dispatch.screen` 50 全 `sent:true`、Queue 0） | 主日志 + chat 日志 + events | 同上 | passed |
| AC-FIX-REGRESSION | run68 P1 修复真机路径独立复核（run69 巡检称 14:10 生效）：`press_back` + `sender_nickname disappeared dynamically` → `online_users_close` disappeared → `_ensure_closed:734 在线用户抽屉已关闭` → `close_profile_card:676 资料卡已收起` → `/seat` `expand:357 Expanded seat panel` 成功；安全拒绝 marker=0 | 远端主日志 14:10 窗口 75 行独立摘录 + 全量 marker 计数 | `evidence/remote-window-1410.txt`、两次快照 markers | passed（已证实；run68 DEFER → 已证实） |
| AC-P1-PROD | P1 修复真机验收（必修项 1 回归）：修复构建上 `snapshot_desks` 重绘退避生效 / 无 `accompany_user` Traceback | 远端快照与日志 marker | 远端仍 `edc4b62`；`退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0；`Error accompanying user`=1 为 14:10:34 旧构建历史；**该缺陷难复现，修复路径未被真机演练** | deferred（未验证；不判已修复） |
| AC-P2-PROD | P2 修复真机验收（必修项 2 回归）：修复构建上 `/radio radar` 不再 15s 超时 + 超时现场取证产物 | 远端快照与日志 marker | 远端仍 `edc4b62`；`timers_running=false`（15:15:12 用户停用）；15:00 之后无 `/radio radar` 样本；`radar_timeout_page_source.xml`/`evidence:`/`_record_radar_timeout_evidence`=0；**根因未确证，修复路径未被真机演练** | deferred（未验证；不判已修复） |
| AC-LIVE | run66–run68 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + P2-C 修复真机路径样本 | 核对远端 HEAD 与事件样本 | `driver.request_timeout=0`、`Cannot seat=0`、`cannot find input box entry after one retry=0`、`input_box_entry … 10 seconds=0`、`sent:false=0`、无 57 字符；远端仍 `edc4b62`；**未触发 / 未验证** | deferred |
| AC-CONTENTION | run65–run68 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律自检 | 仅读 1 个明确列出的 run 目录 + 主日志/chat，流式；无全量 glob、无历史全量 grep；本验收脚本耗时约 3–5s 量级；无主机监控数据 → **已证实按纪律执行；因果未证实** | deferred（因果） |
| AC-PROD | run65–run68 DEFER 复核：部署后运行态连续性（本轮新状态） | 快照 1→2 + 巡检末快照 15:33:11→16:14:01 增量 | 进程连续健康（PIDs 自 11:19:13 未变、无 `Application stopped`、日志/events 持续推进）；**PR #609 未部署，部署后连续性未验证** | deferred（进程连续健康已证实；部署后连续性未验证） |
| AC-ISSUE | 纳入开发计划的 issue 验收 | `gh issue list`（open / ready-for-agent）与 `gh pr list`（open） | open issues `[]`、ready-for-agent `[]`、open PR 仅 #609；纳入 issue 清单为空，无 issue 验收证据（不适用） | passed（不适用） |
| AC-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | 目录 + `git status` | 制品与 `docs/patrol/run69-accept-report.md` 已写；`git status` 仅新增未跟踪验收目录/报告；产品代码零改动；未 commit/push/merge/deploy；baseline worktree 已移除 | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类：本轮无 blocked/failed；deferred 项为「未触发 / 阶段限制 / 未部署 / 因果未证实」，不构成 FAIL，但不得宣称已验证。观察项（非 FAIL、供下一轮）：15:48–15:59 用户返房/命令驱动的已知瞬态 W（`No occupant for seat 9/10`、`close_button_1` 兜底等待、`Failed to find greet button`）；15:54–15:57 `react_to_page` 缺 `message_content` 锚点 3 次（20/20/21s，`press_back` 退出未知页后自愈）与 15:56:42 `chat_backfill` 最大滑动次数 + 补漏锚点保留账本（设计内降级）；16:08:18 `react_to_page` press_back（福袋后自愈）；15:59:11 `/admin`「你已经是管理员了」+ 15:59:36 `/seat`「无相邻空位」为业务拒绝；ruff 新增 2 条 BLE001 在新增取证兜底行（如实披露，见 AC-DIFF）。

## Review
- Reviewed by User: 任务书（run69 验收）预先授权验收契约内容与判定标准；本节点按任务书执行，不额外等待人工批准。
- Approved version/date: v1.0 · 2026-12-21 (CST)
- Change history: v1.0 初版（run69 验收）。
