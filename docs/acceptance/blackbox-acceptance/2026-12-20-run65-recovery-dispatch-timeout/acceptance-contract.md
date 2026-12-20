# Acceptance Contract — run65 巡检必修项修复验收（PR #606 / `fix/run65-recovery-dispatch-and-timeout-bound`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-20
- workflow_id: run65-recovery-dispatch-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/
- source_contract: 任务书 run65 验收（task `task_db7acc8f58b3` / dispatch `ctx_f71bbb8ce402`）+ `docs/patrol/run65-patrol-report.md` §6.2/§7 + `docs/patrol/run65-fix-report.md` + `docs/patrol/run65-handoff.md`
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立判定 PR #606 是否满足 run65 唯一必修项 **M1/W2/W4（恢复链 `dispatch_s` 无界 + 单次 WebDriver 请求 `blocked_s` 超 `http_timeout` + `state.ready` gap 391s）** 的修复；确认基础功能未受影响（远端服务健康、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock` 平衡、`queue_size:0`、聊天/播放在线链路、命令链路）；明确给出「是否可合并并部署」的 GO / NO-GO 建议。
- Why this matters: run65 复检窗口出现当前构建首个真实驱动恢复样本（20:18:16 `driver.request_timeout` WARNING `elapsed_s=127.316 > http_timeout 90` → 20:21:59 `reinit.start`（`dispatch_s=222.278`）→ 20:22:34 `reinit.ok`（35102ms）→ `recovery.reinitialized`（`elapsed_s=384.697`）→ `recovery.retry`；`state.ready` gap 391s（无暂停））。修复报告声称两处产品侧无界缺陷已修复（事件异步入队 + WebDriver 请求墙钟 watchdog），但**未部署、未重启、真机路径未演练**；验收必须用外部可观测证据支撑判断，不能用「代码看起来对」或「单测没报错」代替。
- Required completion date/context: run65（2026-12-20 CST）验收 → 写验收制品与 `docs/patrol/run65-accept-report.md` → 发判定给编排者 → worker_done。**不合并、不部署、不修改产品代码、不提交到 PR 分支**。

## Scope
- In scope:
  - 构建绑定：PR #606 head `67b1b4c`（代码提交 `ffd48a3` + 修复报告提交 `67b1b4c`）vs base `origin/main` `1a61c63`；`gh pr view/checks` 元数据与 CI 状态。
  - 差分扫描：仅预期文件（3 src + 3 tests + 修复报告）；配置/脚本/巡检只读副本未改；`git diff --check` 干净；新增 src 行无轮询日志、无 `getattr`、无破坏架构护栏。
  - 修复验证（baseline `1a61c63` vs candidate `67b1b4c`，同一独立探针脚本 `probes/run65_probe.py`）：
    1. `AC-FIX-DISPATCH`：慢 `events.jsonl` 写（每条 0.3s）时 timeout→reinit 派发仍按时（`dispatch_s` 有界，期望 ≤0.1s；旧行为 0.6s+）。
    2. `AC-FIX-BUDGET`：慢/分片 WebDriver 响应（0.4s 预算、1 字节/0.05s 持续 1.5s）在墙钟预算内抛 `ReadTimeoutError`（期望 0.3–0.64s；旧行为 1.87s）。
    3. `AC-EVENT-CONTRACT`：事件顺序/级别/ctx 字段语义保持（`driver.request_timeout` WARNING → `driver.reinit.start/ok` → `recovery.reinitialized`（含 `method/op/retry/blocked_s/dispatch_s/elapsed_s`）→ `recovery.retry`；`flush()` 后顺序落盘）。
    4. `AC-REGRESS-CONN` / `AC-REGRESS-RECOVERY`：正常 WebDriver 响应与正常单次恢复重试路径不回归。
  - 本地测试：定向 10 文件 pytest（candidate 91 / baseline 同子集 88）、全量 pytest（candidate）、architecture boundaries。
  - 基础功能冒烟（远端只读，两次快照间隔 ≥5 分钟）：服务健康（SharePlay/Appium/uiautomator2 PID、Appium 200/ready、adb 双设备、日志推进）、`status.json`（`InChatReady` + 双锚点、`party_id_current=party_id_target`、`ui_lock=unlocked`、`queue_size=0`、`timers_running=false` 操作者已知停用态）、`ui_lock`/`chat_backfill` 平衡、`state.ready` 持续推进、主日志 `Traceback=0` 与 W/E 明细、events 计数与 `recovery.*`/`driver.*` 回归签名、聊天/播放在线链路（`chat.log`、`message.dispatch.screen`、`Playback started/rejected`）、命令链路（`command.result` 成功/既有业务拒绝）、`data/room_state.json` 与遗留物未变。
  - issue/PR 只读巡检。
- Out of scope / Non-goals:
  - 合并（squash）、部署、远端 `git pull`/checkout/stash/clean、重启 Appium/SharePlay、修改产品代码/测试/配置/脚本。
  - 向 Soul 机器人投递任何命令；不代操作者恢复 Timer（`/timer start`）；不 `adb connect`；不投递服务/Appium/tail/sqlite 面板。
  - 清理或改动远端遗留物（` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json`）及历史 `/tmp/run5x_*`/`/tmp/run6x_*`/`/tmp/run64_*`。
  - 全量扫描 `artifacts`（仅只读当前 5 个相关 run / 最新 run 目录）。
  - 启动子 agent / helper worker。
  - 对真机未演练项或争用归因伪造「已验证」。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读远端取证与写验收制品；不授予合并/部署/改代码。
- Acceptance Coordinator / Testing Agent: 本验收 worker（task `task_db7acc8f58b3` / dispatch `ctx_f71bbb8ce402`）。
- Development Agent: 上游 `run65 修复`（task `task_b7afbd541cdf` / dispatch `ctx_9c87513034b3`），已提交 PR #606；本节点不修改其实现。
- Isolation note: 单 worker 节点（任务书要求不启动子 agent）；子代理隔离不可用，采用**降级黑盒模式**：独立自写 `probes/run65_probe.py` 在 baseline/candidate 两个独立 worktree 用同一脚本取数、自采远端两次快照，不依赖修复自述测试数字，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 本地 macOS（darwin），worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run65-fix`（branch `fix/run65-recovery-dispatch-and-timeout-bound` @ `67b1b4c`）；临时 baseline worktree `/tmp/run65-acc-old`（detached `origin/main`=`1a61c63`，验收后移除）；Python `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（3.13.3，pytest 9.0.2）。
- Accounts / permissions: `gh` 活跃账号 `OutlierChainer`（`forchain` 非 active；按纪律不切账号；仓库可读）；`origin` = `https://github.com/forchain/UShareIPlay`。
- Credentials / config: 无新增凭据。
- External systems: GitHub（PR #606 / issues）；远端 `tony@192.168.8.103` = herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `c0b9bfb` / `v0.352.4`，修复未部署），日志 `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261220-114709-6ce7c764/`。
- Data access: 本地只读 git/pytest/探针；远端仅 `herdr --machine ushare-play-103 pane list|read|run`，只向已核对标题/cwd 的仓库 shell `w1:pA` 注入只读命令；脚本/输出落 `/tmp/run65_accept_*`。
- Safety limits: 远端全程只读；不重启服务；不改远端文件与遗留物；不向 `./appium.sh` / `bash ./run.sh` / `tail -f` / sqlite 面板注入；不 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；本地不改产品代码、不合并、不部署、不提交。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-DIFF | 差分仅含预期变更；配置/脚本未改；无新增轮询日志/`getattr`；`diff --check` 干净 | `git diff --name-status/--stat/--check origin/main...HEAD`；新增 src 行扫描；py_compile | `evidence/diff-scan.txt`、`evidence/diff-log-silence.txt` | passed |
| AC-FIX-DISPATCH | 慢事件写（0.3s/条）不阻塞 timeout→reinit 派发：`dispatch_s` 有界（≤0.1s）且调用总耗时 ≤0.3s | baseline/candidate 同探针 `AC-FIX-1` 数字（baseline `dispatch_s≈0.62s` → candidate `≈0.0003s`） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-FIX-BUDGET | 慢/分片 WebDriver 响应在 0.4s 墙钟预算内中止并抛 `ReadTimeoutError`（0.3–0.64s） | baseline/candidate 同探针 `AC-FIX-2`（baseline `1.873s` → candidate `0.407s`；执行器 `AppiumConnection`→`BoundedAppiumConnection`） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-EVENT-CONTRACT | 事件顺序/级别/ctx 语义保持；`flush()` 后按序落盘；`driver.request_timeout` WARNING + `recovery.*` 字段不变 | `AC-EVENT-CONTRACT` 探针输出（顺序 5 事件、WARNING、ctx 字段） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-REGRESS-CONN | 正常 WebDriver 响应透传不回归 | `AC-REGRESS-CONN` 探针（两版本均返回 `{"value":"<hierarchy/>"}`） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-REGRESS-RECOVERY | 正常单次恢复重试路径不回归 | `AC-REGRESS-RECOVERY` 探针（结果 `ok`、2 次调用、3 事件） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | passed |
| AC-PYTEST-TARGETED | 定向 10 文件测试全绿；baseline 同子集对比；architecture 护栏通过 | candidate `91 passed`（baseline `88 passed`） | `evidence/pytest-targeted-candidate.txt`、`evidence/pytest-targeted-baseline.txt` | passed |
| AC-PYTEST-FULL | 候选全量 pytest 0 failed | 全量 pytest 输出与 `FULL_EXIT=0` | `evidence/pytest-full-candidate.txt` | passed |
| AC-CI | PR #606 CI 通过且 OPEN/MERGEABLE/CLEAN；head=PR head | `gh pr checks 606` `Test pass 5m20s`；`gh pr view` | `evidence/pr-metadata.txt` | passed |
| AC-SCOPE | PR 范围/提交/无关联 issue 核对；issue/PR 查询 | PR 2 commits（`ffd48a3`+`67b1b4c`，合并需 squash）；open issues `[]`、ready-for-agent `[]` | `evidence/pr-metadata.txt`、`evidence/issue-check.txt` | passed |
| AC-REMOTE-HEALTH | 远端服务健康：SharePlay/Appium PID 不变、Appium 200/ready、adb 双设备、日志推进 | 两次快照（间隔 ≥5m）PID、Appium status、adb、日志行数/大小/mtime | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | passed |
| AC-REMOTE-STATE | 基础冒烟：`status.json` `InChatReady` + 双锚点、party_id 一致、`ui_lock=unlocked`、`queue_size=0`、`room_state.json` 未变、锁平衡、`Traceback=0` | 两次快照 `status.json`、`state.snapshot` 锚点分布、`ui_lock`/`chat_backfill` 计数、`TB_IN_LOCK=0`、room_state sha256 | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | passed |
| AC-REMOTE-CHAIN | 基础冒烟：聊天/播放在线链路与命令链路未受影响（只读观察） | `chat.log` 推进；`message.dispatch.screen` 计数；`Playback started/rejected`；`command.result`（OK/业务拒绝）；`queue.drain` 平衡；Timer 操作者停用已知态 | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | passed |
| AC-REMOTE-REGRESSION | 远端（旧构建 `c0b9bfb`）回归签名观察：已知事件未新增；观察窗无新 W/E/TB、无新 `recovery.failed/retry_failed`；`state.ready` 持续推进 | 两次快照主日志 W/E/TB 计数、events 计数（已知 1 条 WARNING @20:18:16、1 次 recovery、gap 391s 仅历史样本；`>300s=1`）；`state.ready` 末条推进 | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | passed |
| AC-LIVE | 真机/部署后修复路径演练（`dispatch_s` 有界、`blocked_s≤http_timeout`、`state.ready` gap<300s 的真实样本） | **未演练**：远端仍 `c0b9bfb`（修复未部署）；缺陷难复现（需真实超时样本）；**该缺陷难复现，修复路径未被真机演练** | 本契约 §Deferred | deferred |
| AC-CONTENTION | 巡检自身脚本争用与 127.3s/222.3s/391s 的因果 | 无主机监控数据，无法证实或排除 | 本契约 §Deferred | deferred |
| AC-PROD | 合并/部署后运行态复核 | 验收阶段禁止合并/部署 | 本契约 §Deferred | deferred |
| AC-ARCHIVE | 验收制品 + `docs/patrol/run65-accept-report.md` 已写；不改代码/不提交 | 目录清单与 git status | 本目录、`run65-accept-report.md` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- baseline 若无法复现修复前行为 → 该 AC 标 FAIL（探针判别力不足），不据此判 PASS。
- candidate 未达到期望 → 标 FAIL，总判定 FAIL，报告编排者由修复节点处理；本节点不改代码。
- 远端服务异常/新 W/E/TB/`recovery.failed` → 如实记录并评估对判定与 GO/NO-GO 的影响。
- 真机路径未演练（修复未部署）→ `deferred`（环境/阶段限制），明确写「该缺陷难复现，修复路径未被真机演练」，不判「已修复」。
- `timers_running=false` 为操作者 13:41:54 `/timer stop`（success）已知状态，按已知态核对，不判 FAIL、不代恢复。

## Deferred Policy
- `AC-LIVE`：修复代码仅存在于 PR 分支 `67b1b4c`，远端生产仍运行 `c0b9bfb`（v0.352.4）；验收阶段禁止部署/重启/人工触发 reinit。以 baseline/candidate 独立差分探针 + 全量/定向测试覆盖修复行为；真机演练推迟到合并部署后的下一轮巡检/观察窗。**结论中不得写「真机已修复/已彻底验证」。**
- `AC-CONTENTION`：无主机监控数据；仅时间重叠（`run65_an.py` 20:14:45–20:22:00 与静默窗口重叠）已证实，因果推断未证实。
- `AC-PROD`：部署后由部署节点与下一轮巡检按 `docs/patrol/run65-accept-report.md` §未验证项复核。

## Review
- Reviewed by User: 任务书 run65 验收（task `task_db7acc8f58b3` / `ctx_f71bbb8ce402`）授权验收契约、只读远端取证、写制品与报告；收尾/部署由编排者负责。
- Approved version/date: v1.0 / 2026-12-20 21:40 CST
- Change history: v1.0 初版。
