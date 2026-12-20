# Execution Report — run65 必修项修复验收（PR #606）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run65-recovery-dispatch-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/
- source_contract: acceptance-contract.md
- governed_by_contract_version: v1.0 / 2026-12-20 21:40 CST

This report is the User-facing acceptance artifact. It records the independently collected evidence, verdict, and residual risk.

## Run Summary
- Run status: **PASS-with-DEFER（PASS）**——15 AC passed / 0 failed / 3 deferred（`AC-LIVE` 真机修复路径未演练、`AC-CONTENTION` 巡检争用因果未证实、`AC-PROD` 部署后复核）。
- Started at: 2026-12-20 21:40 CST
- Ended at: 2026-12-20 21:53 CST
- Timezone: CST (UTC+8)
- Command/interface: 本地 `git`/`gh`/pytest/自写差分探针；远端 `herdr --machine ushare-play-103 pane list|read|run`（只读快照脚本 `/tmp/run65_accept_probe.sh`，base64 上传，输出 `/tmp/run65_accept_snap1.out`、`/tmp/run65_accept_snap2.out`；仅注入已核对 title+cwd 的 `w1:pA`）。
- Environment/account scope: worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run65-fix`（`fix/run65-recovery-dispatch-and-timeout-bound` @ `67b1b4c`）；baseline `/tmp/run65-acc-old`（`origin/main` @ `1a61c63`，验收后已移除）；Python 3.13.3 / pytest 9.0.2；`gh` 活跃账号 `OutlierChainer`（未切账号）；远端 `tony@192.168.8.103` = `ushare-play-103`（main @ `c0b9bfb` / `v0.352.4`，修复未部署）。
- Safety limits: 远端全程只读；未合并/未部署/未拉取远端代码；未重启 Appium/SharePlay；未向机器人投递任何命令；未代操作者恢复 Timer；未改远端遗留物与历史 `/tmp` 文件；未 `git add`/`commit`/`push`；本地产品代码未修改。
- Isolation mode: 子代理隔离不可用（任务书要求单 worker、不启动子 agent）；采用降级黑盒模式：自写 `probes/run65_probe.py` 在 baseline/candidate 两独立 worktree 用同一脚本取数、自采远端两次快照，不依赖上游修复自述测试数字，不宣称独立 Testing 子代理验证。
- Agent allocation and closure: 无子 agent；上游 `run65 修复`（task `task_b7afbd541cdf` / `ctx_9c87513034b3`）已完成并产出 PR #606；本节点 task `task_db7acc8f58b3` / dispatch `ctx_f71bbb8ce402`。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-DIFF | TEST-DIFF | 差分仅预期文件、配置/脚本未改、无新增轮询日志/`getattr`、编译通过 | passed | §AC-DIFF |
| AC-FIX-DISPATCH | TEST-PROBE-BASE / TEST-PROBE-CAND | 慢事件写不阻塞 timeout→reinit 派发（`dispatch_s` 有界） | passed（baseline 0.6239s → candidate 0.0003s） | §AC-FIX-DISPATCH |
| AC-FIX-BUDGET | TEST-PROBE-BASE / TEST-PROBE-CAND | 慢/分片读在墙钟预算内中止（`blocked_s ≤ http_timeout` 成因类） | passed（baseline 1.8726s → candidate 0.4070s @0.4s 预算） | §AC-FIX-BUDGET |
| AC-EVENT-CONTRACT | TEST-PROBE-BASE / TEST-PROBE-CAND | 事件顺序/级别/ctx 语义与 `flush()` 落盘顺序保持 | passed | §AC-EVENT-CONTRACT |
| AC-REGRESS-CONN | TEST-PROBE-BASE / TEST-PROBE-CAND | 正常 WebDriver 响应透传不回归 | passed | §AC-REGRESS-CONN |
| AC-REGRESS-RECOVERY | TEST-PROBE-BASE / TEST-PROBE-CAND | 正常单次恢复重试路径不回归 | passed | §AC-REGRESS-RECOVERY |
| AC-PYTEST-TARGETED | TEST-PYTEST-TARGETED | 定向 10 文件测试 + 架构护栏 | passed（candidate 91 / baseline 88） | §AC-PYTEST-TARGETED |
| AC-PYTEST-FULL | TEST-PYTEST-FULL | 候选全量 pytest | passed（3355 passed / FULL_EXIT=0） | §AC-PYTEST-FULL |
| AC-CI | TEST-PR-CI | PR #606 CI 与可合并状态 | passed（Test pass 5m20s；CLEAN/MERGEABLE） | §AC-CI |
| AC-SCOPE | TEST-PR-CI | PR 范围/提交/无关联 issue 核对 | passed（2 commits，合并需 squash；issue 查询空） | §AC-SCOPE |
| AC-REMOTE-HEALTH | TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 | 远端服务健康、Appium 200/ready、adb 双设备、日志推进 | passed | §AC-REMOTE-HEALTH |
| AC-REMOTE-STATE | TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 | `InChatReady`+双锚点、party_id、锁平衡、queue_size=0、room_state、Traceback=0 | passed | §AC-REMOTE-STATE |
| AC-REMOTE-CHAIN | TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 | 聊天/播放在线链路与命令链路未受影响（只读观察） | passed | §AC-REMOTE-CHAIN |
| AC-REMOTE-REGRESSION | TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 / TEST-REMOTE-GAPS | 远端已知事件未新增；观察窗无新 W/E/TB；`state.ready` 持续推进、>300s 仅历史样本 | passed | §AC-REMOTE-REGRESSION |
| AC-LIVE | TEST-LIVE | 真机/部署后修复路径演练 | **deferred（未演练）** | §AC-LIVE |
| AC-CONTENTION | TEST-LIVE | 巡检争用与 127.3s/222.3s/391s 的因果 | **deferred（未证实）** | §AC-CONTENTION |
| AC-PROD | TEST-LIVE | 合并/部署后运行态复核 | **deferred（验收阶段禁止）** | §AC-PROD |
| AC-ARCHIVE | TEST-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | passed | §AC-ARCHIVE |

## Evidence Sections

### AC-DIFF / TEST-DIFF — 差分扫描与静态护栏
- Purpose: 确认 PR #606 修改面最小、配置/脚本未动、未引入隐藏日志或动态反射，可编译。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:46 CST
- External system/location: 本地 worktree `run65-fix` @ `67b1b4c`；base `origin/main` @ `1a61c63`
- Manual verification path: `git diff --stat/--name-status/--check origin/main...HEAD`；`git diff origin/main...HEAD -- src/` 新增行扫描；`python -m py_compile`
- Identifiers: 7 文件（574 insertions / 5 deletions）：`docs/patrol/run65-fix-report.md`(A)、`src/.../bounded_connection.py`(A, 178)、`src/.../bootstrap/container.py`(M, +10/-?)、`src/.../core/observability.py`(M, +43/-?)、`tests/test_agent_observability_smoke.py`(M +1)、`tests/test_bounded_appium_connection.py`(A 113)、`tests/test_driver_decorator_runtime_context.py`(M +67)。
- Observed: 仅上述 7 文件；`config.yaml` / `config.local.yaml` / `appium.sh` / `run.sh` / 巡检只读副本均未改（`git diff --name-only ... --` 输出为空）；`git diff --check` 无输出；新增 src 226 行中无 `logger.*` / `obs.emit` / `print(` / `sleep(` / `poll` 调用；唯一新增日志为 `observability.py` 的 `logging.getLogger(__name__).exception(...)`（仅 writer 写盘异常分支，非轮询路径）；两处 `while True` 分别为 `_RequestWatchdog._run` 与 `_write_loop` 的 daemon 线程循环；无新增 `getattr(`；`py_compile` 三文件通过。
- Expected: 仅预期文件；无配置/脚本/巡检副本修改；无轮询日志与 `getattr`；可编译。
- Pass/fail basis: 与预期逐项一致。
- Residual risk: 无（`while True` 线程为常驻 daemon，进程退出随守护线程结束；其异常路径有 `logging.exception` 兜底）。
- Evidence: `evidence/diff-scan.txt`、`evidence/diff-log-silence.txt`

### AC-FIX-DISPATCH / TEST-PROBE — 慢事件写不再阻塞 timeout→reinit 派发
- Purpose: 验证 run65 修复项 (a)：`Observability.emit` 同步写盘不再计入 `dispatch_s`（旧值 222.278s 的成因类）。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:44–21:45 CST
- External system/location: baseline `/tmp/run65-acc-old` @ `1a61c63`；candidate `run65-fix` @ `67b1b4c`；独立探针 `probes/run65_probe.py`
- Manual verification path: `cd /tmp/run65-acc-old && PYTHONPATH=src .../python <probes/run65_probe.py>`；`cd .../run65-fix && PYTHONPATH=src .../python <probes/run65_probe.py>`（同一脚本）
- Identifiers: 探针场景：`Observability` 的 `events.jsonl` 每次打开追加模拟慢写 0.3s；decorator 首次抛 `ReadTimeoutError` 后进入 `DriverLifecycle.reinitialize`（`recovery_delay=0`、`sleep=no-op`、factory 返回正常工作 driver）。
- Observed:
  - baseline（PRE-FIX）：`dispatch_s=0.6239s`、`ctx_dispatch_s=0.313`、`call_elapsed_s=1.5456s`、`slow_writes_done_before_flush=5`；事件顺序 5 条正确。
  - candidate（PASS）：`dispatch_s=0.0003s`、`ctx_dispatch_s=0.0`、`call_elapsed_s=0.0003s`、`slow_writes_done_before_flush=0`；`flush()` 后 5 条事件按序写完。
- Expected: candidate `dispatch_s ≤ 0.1s` 且调用总耗时 ≤0.3s；baseline 复现 `dispatch_s≈0.3s+` 与总耗时约 5×0.3s。
- Pass/fail basis: 两版本同脚本清晰差分（差 3 个数量级）；candidate `dispatch_s=0.0003s` 远小于 0.1s 阈值。
- Residual risk: `write_status()` 与 stdlib logging handler 仍为同步写主循环（修复报告 §5.4 已披露，范围外）；本探针只模拟 `events.jsonl` append 慢写。
- Evidence: `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-FIX-BUDGET / TEST-PROBE — 慢/分片 WebDriver 读受墙钟预算约束
- Purpose: 验证 run65 修复项 (b)：慢/分片响应下的 `blocked_s` 不得超出 `http_timeout` 预算（旧样本 127.316s > 90s；旧实现 0.4s 预算实测 1.87s）。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:44–21:45 CST
- External system/location: 同上；本地回环 TCP 服务（收到请求后发 `Content-Length: 100000`，每 0.05s 发送 1 字节持续 1.5s）
- Manual verification path: 同 AC-FIX-DISPATCH 探针 `AC-FIX-2`（通过真实生产换装入口 `container._apply_http_timeout(holder, 0.4)`，不直接依赖新类名）
- Identifiers: `Command.GET_PAGE_SOURCE`，`sessionId=session-1`；预算 0.4s
- Observed:
  - baseline：`executor=AppiumConnection`，`elapsed_s=1.8726s`（4.7× 预算），`timeout_exc=ReadTimeoutError`，`is_timeout=True`（超时发生但远超预算）。
  - candidate：`executor=BoundedAppiumConnection`，`elapsed_s=0.4070s`（预算 0.4s 内，容差内），`timeout_exc=ReadTimeoutError`，`is_timeout=True`。
- Expected: candidate 在 0.3–0.64s 内抛 `TimeoutError`；baseline 复现超预算。
- Pass/fail basis: 同脚本差分成立；候选唯一超时异常类型为 `urllib3.exceptions.ReadTimeoutError`（`Urllib3TimeoutError` 子类），进入既有 `driver.request_timeout`→recovery 分支。
- Residual risk: watchdog 只约束单次 WebDriver HTTP `execute()`；多请求装饰函数累计耗时仍可能 > 单请求预算（合法 UI 等待语义，修复报告 §5.5）；TLS/directConnect/代理与 DNS 解析未做真实网络演练（§5.6）。
- Evidence: `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-EVENT-CONTRACT / TEST-PROBE — 事件契约与落盘顺序保持
- Purpose: 确认异步入队后事件顺序、级别与 `recovery.*` ctx 字段语义未变。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:44–21:45 CST
- Manual verification path: 探针 `AC-EVENT-CONTRACT`（两版本同一脚本）
- Identifiers: 事件序列 `driver.request_timeout`(WARNING) → `driver.reinit.start` → `driver.reinit.ok` → `recovery.reinitialized` → `recovery.retry`
- Observed: 两版本均 `order_ok=True`；`timeout_level=WARNING`；`timeout_ctx={"method":"fetch","op":"read","elapsed_s":0.0}`；`reinit_ctx` 均含 `method/op/retry/blocked_s/dispatch_s/elapsed_s`（baseline `dispatch_s=0.313`、candidate `dispatch_s=0.0`）；candidate `flush()` 后按序落盘（probe AC-FIX-1 的 `events` 列表一致）。
- Expected: 顺序/级别/字段不变，异步落盘按入队顺序。
- Pass/fail basis: 与预期一致；字段语义与修复前相同，仅观测值随派发不阻塞而减小。
- Residual risk: 进程被 SIGKILL 时最多丢失队列中少量最近事件（正常 shutdown 有 `flush()`，修复报告 §5.7）；巡检/脚本实时读 `events.jsonl` 可能有毫秒级延迟（本轮两次远端快照未见丢事件/顺序问题）。
- Evidence: `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-REGRESS-CONN / TEST-PROBE — 正常响应路径
- Purpose: 确认 `BoundedAppiumConnection` 正常响应透传不变。
- Result: **passed**
- Execution timestamp: 2026-12-20 21:44–21:45 CST
- Observed: baseline `executor=AppiumConnection`，`result={'value': '<hierarchy/>'}`，`elapsed_s=0.0015`；candidate `executor=BoundedAppiumConnection`，`result={'value': '<hierarchy/>'}`，`elapsed_s=0.0020`，`exc=None`。
- Expected: 返回 payload 一致。
- Pass/fail basis: 与预期一致。
- Residual risk: 仅 IPv4 回环 HTTP；TLS/代理未演练（同 AC-FIX-BUDGET）。
- Evidence: `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-REGRESS-RECOVERY / TEST-PROBE — 正常恢复重试路径
- Purpose: 确认 `driver.request_timeout`→单次 recovery→retry 的正常语义未回归。
- Result: **passed**
- Execution timestamp: 2026-12-20 21:44–21:45 CST
- Observed: 两版本均 `result=ok`、`calls=2`、`events=['driver.request_timeout','recovery.reinitialized','recovery.retry']`。
- Expected: 如上。
- Pass/fail basis: 一致。
- Residual risk: 写路径 `retry=False`/`recovery.no_retry` 未在本探针重复覆盖，但 `driver_decorator.py` 未改（`driver_decorator.py`/`driver_lifecycle.py` 不在 diff 内）。
- Evidence: `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-PYTEST-TARGETED / TEST-PYTEST-TARGETED — 定向测试与架构护栏
- Purpose: PR 触及测试 + 相关运行时/架构边界测试全绿；baseline 同子集对比。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:45 CST
- Manual verification path: `cd run65-fix && PYTHONPATH=src .../pytest -q tests/test_bounded_appium_connection.py tests/test_driver_decorator_runtime_context.py tests/test_driver_lifecycle.py tests/test_agent_observability_smoke.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_architecture_boundaries.py tests/test_review_regressions.py tests/test_runtime_context.py tests/test_event_manager_runtime_context.py`（baseline 去掉新增文件）
- Observed: candidate **91 passed in 3.24s**；baseline **88 passed in 2.71s**（差额 3 条为新增回归用例：`test_chunked_slow_response_is_bounded_by_wall_clock_budget`、`test_bounded_connection_returns_normal_response`、`test_slow_observability_write_does_not_block_recovery_dispatch` 等）；`test_architecture_boundaries.py` 通过。
- Expected: 0 failed。
- Pass/fail basis: 全部通过，且与修复报告定向 91 passed 一致但由本节点独立执行。
- Residual risk: 无。
- Evidence: `evidence/pytest-targeted-candidate.txt`、`evidence/pytest-targeted-baseline.txt`

### AC-PYTEST-FULL / TEST-PYTEST-FULL — 全量回归
- Purpose: 候选构建全量单测无回归。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:46–21:51 CST（后台运行 317.84s）
- Manual verification path: `cd .../run65-fix && PYTHONPATH=src .../pytest -q`（输出落 evidence，含 `FULL_EXIT`）
- Observed: **`3355 passed in 317.84s (0:05:17)`，`FULL_EXIT=0`**。
- Expected: 0 failed / 0 skipped / exit 0。
- Pass/fail basis: 与预期一致，且与修复报告全量数字一致（独立执行）。
- Residual risk: 单测通过不等于真机路径已验证（见 AC-LIVE）。
- Evidence: `evidence/pytest-full-candidate.txt`

### AC-CI / TEST-PR-CI — PR #606 CI 与可合并状态
- Purpose: 确认 PR head 的 CI 通过与 GitHub 合并状态。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:46 CST（首次查询 21:40 为 pending；21:46 复核为 pass）
- Manual verification path: `gh pr checks 606`；`gh pr view 606 --json number,title,state,mergeable,mergeStateStatus,headRefOid,baseRefOid,url`；`gh auth status`
- Observed: `Test pass 5m20s`（[run 50632201555 job 156233324854](https://github.com/forchain/UShareIPlay/actions/runs/50632201555/job/156233324854)）；`state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`；`headRefOid=67b1b4c8f9657567dd00980d1f4080a150322fa4`（= 本地 HEAD）；`baseRefOid=1a61c637b809f5a750c4fe7f26bf590560d77836`；活跃 `gh` 账号 `OutlierChainer`（`forchain` 非 active，未切账号）。
- Expected: CI pass 且 CLEAN/MERGEABLE；head 与受测提交一致。
- Pass/fail basis: 与预期一致。
- Residual risk: PR 含 2 个提交（`ffd48a3` 代码 + `67b1b4c` 报告），合并须 **squash** 成单一提交（交接文档要求）；本节点未合并。
- Evidence: `evidence/pr-metadata.txt`

### AC-SCOPE / TEST-PR-CI — PR 范围与 issue 关联
- Purpose: 核对 PR 标题/范围、提交数与 issue/PR 状态，确认无需关闭 issue。
- Result: **passed（已证实）**
- Execution timestamp: 2026-12-20 21:46 CST
- Manual verification path: `gh issue list --repo forchain/UShareIPlay --state open --limit 20`；`--label ready-for-agent --state open`；`gh pr list --state open`
- Observed: PR #606 标题 `fix(runtime): run65 修复驱动恢复链派发与请求超时上界`，2 commits；open issues `[]`；ready-for-agent `[]`；open PR 仅 #606；PR body 无 `Closes` 行（与交接「本轮关联 issue：无」一致）。
- Expected: 无关联 issue；无其他 open PR。
- Pass/fail basis: 与预期一致。
- Residual risk: 无。
- Evidence: `evidence/pr-metadata.txt`、`evidence/issue-check.txt`

### AC-REMOTE-HEALTH / TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 — 远端服务健康与推进
- Purpose: 只读冒烟确认远端服务健康、Appium 200/ready、adb 双设备、日志推进（观察窗 383s，≥5 分钟）。
- Result: **passed（已证实）**
- Execution timestamp: 快照 1 = 2026-12-20 21:42:52–53 CST；快照 2 = 21:49:15–16 CST（间隔 **383s**）
- External system/location: 远端 `ushare-play-103`，`w1:pA`（仓库 shell，标题/cwd 已核对）；日志 `/home/tony/github.com/forchain/logs`
- Manual verification path: 只读快照脚本 `evidence/snapshot-script.sh`（base64 上传 `/tmp/run65_accept_probe.sh`，输出 `/tmp/run65_accept_snap1.out`、`/tmp/run65_accept_snap2.out`）→ `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`
- Identifiers: 远端 HEAD `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`（main，tag `v0.352.4`——**修复未部署**）；`git status --short` = ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（两次一致，保持原样）。
- Observed:
  - 进程（两次完全相同）：Appium `2880692 /bin/bash ./appium.sh` + `2880695 node /usr/local/bin/appium ...`（Thu Dec 17 22:08:50 起）；SharePlay `3752640 bash ./run.sh` + `3752661 uv run ushareiplay` + `3752664 .../bin/ushareiplay`（Sun Dec 20 11:47:05/06 起）；uiautomator2 adb `3880791`（20:22:19 起，即 reinit 后的进程）。
  - Appium：`{"ready":true,...,"version":"2.13.1"}` + `HTTP_CODE=200`（两次）。
  - adb：`emulator-5554 device`（WayDroid_x86_64）+ `goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM_N960F）（两次）。
  - 主日志：2970 → 2972 行（+2 行，均为 `[I]`）；269221 → 269450 B；mtime 21:40:27 → 21:46:15；级别 `D=1316 I=1474→1476 NONE=105 W=26 C=48 E=1`（W/E 计数不变）。
  - chat 日志：576 → 578 行；45400 → 45576 B；mtime 21:42:04 → 21:47:40。
- Expected: PID 不重启、Appium 200/ready、adb 双设备、日志持续推进。
- Pass/fail basis: 两次快照全部一致且日志/chat 推进。
- Residual risk: 观察窗较短且为低活动窗口（主日志仅 +2 条 I、chat +2 行）；长时行为留待巡检。
- Evidence: `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`

### AC-REMOTE-STATE / TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 — 状态、锚点、锁与 `Traceback`
- Purpose: 基础功能冒烟：`InChatReady` + 双锚点、party_id 一致、`ui_lock` 平衡、`queue_size=0`、`room_state.json` 未变、`Traceback=0`。
- Result: **passed（已证实）**
- Execution timestamp: 21:42:52 / 21:49:15 CST
- Manual verification path: 两次快照 `status.json`、`events.jsonl` 锚点/等级统计、主日志锁与 Traceback 解析、`room_state.json` sha256
- Observed:
  - 两次 `status.json`：`foreground_app=Soul`、`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`（操作者 13:41:54 `/timer stop` 已知停用态）、`schema_version=1`、`run_id=20261220-114709-6ce7c764`；ts 21:42:52 → 21:49:14（推进）。
  - 主日志：`Traceback=0`；`Application stopped=0`；`logger 设置完成=2`；`toggle_paused=0`、`paused by !stop=0`；`Timer manager started=1`、`Timer manager stopped=1`（13:41:54 操作者 stop）。
  - 锁：两次均 `ui_lock_acq=179 / ui_lock_rel=179`、`end_held=0`、`over=0`、`under=0`、`chat_backfill_acq=50 / chat_backfill_rel=50`、`LOCK_WE=22`、`LOCK_C=43`、`TB_IN_LOCK=0`。
  - events 锚点：`state.snapshot` 17262 → 17388，其中双锚点 17238 → 17364；`('input_box_entry',)` 3、`()` 19、`('input_box',)` 2（均为已知短瞬态，无持续非就绪循环）。
  - `data/room_state.json`：27 B、sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`、mtime `2026-12-20 10:23:36`、`{"expected_party_id": null}`（两次一致，未变）。
  - `config.yaml:719 http_timeout: 90`；`config.local.yaml` 无 `http_timeout` 覆盖。
- Expected: 全部符合。
- Pass/fail basis: 两次状态一致，锚点/锁/queue/room_state 全部正常；`timers_running=false` 有 13:41:54 `/timer stop` success 与 `Timer manager stopped` 直接证据，属已知运营态，不判 FAIL。
- Residual risk: 无。
- Evidence: `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`

### AC-REMOTE-CHAIN / TEST-REMOTE-SNAP1 / TEST-REMOTE-SNAP2 — 聊天/播放/命令链路
- Purpose: 只读确认聊天、播放、命令链路未受影响。
- Result: **passed（已证实）**
- Execution timestamp: 21:42:52 / 21:49:15 CST
- Manual verification path: 主日志 `Playback*`/`send_playing_message`/`chat.log` 计数；events `command.*`/`message.dispatch.screen`/`queue.drain.*`
- Observed:
  - 主日志：`Playback started=5`、`Playback failed=0`、`Playback rejected=1`（13:00:16 `playlist` 业务保护 `𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`）、`send_playing_message=170 → 172`（+2，与主日志 +2 条 I 一致）。
  - chat.log 576 → 578 行（持续落盘）。
  - events：`command.received/dispatch/result = 36/36/36`；`command.result` 29 success / 7 fail（全部为既有业务拒绝：4×`seat` 无相邻空位、13:00:16 `playlist` 歌曲保护、15:51:02 `admin` `你已经是管理员了`、15:51:04 `seat` `座位面板展开失败：面板按钮不可用`）；`command.retry=0`；`queue.enqueue=0`、`queue.drain.start/end=23/23`；`message.dispatch.screen=36`（34 true / 2 false 已知 P2-C 13:15:28、16:19:27）；`message.dispatch.suppressed=60`。
  - Timer：`timers_running=false`；`Triggering timer=5`（12:00 3 次、13:00 2 次，两次快照一致）；14:00 起因操作者停用不适用；未代恢复。
- Expected: 链路在位、命令结果可解释、无新失败。
- Pass/fail basis: 全部与上游归类一致；观察窗内无新增 command 事件，状态未退化。
- Residual risk: 观察窗内无新用户命令/播放请求（低活动窗口）；链路「在线」性以既有记录 + `send_playing_message`/chat 推进佐证。
- Evidence: `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`

### AC-REMOTE-REGRESSION / TEST-REMOTE-REGRESSION / TEST-REMOTE-GAPS — 远端回归签名与历史样本
- Purpose: 只读确认远端（旧构建 `c0b9bfb`）已知事件未新增、观察窗无新 W/E/TB、`state.ready` 持续推进且 >300s 空窗仅历史样本。
- Result: **passed（已证实）**
- Execution timestamp: 21:42:52 → 21:49:15 CST；gap 分析 21:50 CST
- Manual verification path: 两次快照 `events.jsonl` 统计 + 主日志 W/E 明细 + `state.ready` 相邻间隔提取
- Observed:
  - events 51996 → 52374（+378，全 INFO 除同一 1 条 WARNING）；`levels` 两次均 `INFO 51995→52373 / WARNING 1`；唯一 WARNING 仍是 `2026-12-20T20:18:16` `driver.request_timeout`（`get_page_source/op=read/elapsed_s=127.316`）——修复未部署的旧构建历史样本。
  - `driver.reinit.start/ok/error = 1/1/0`（两次不变）；`recovery.reinitialized/failed/retry/retry_failed/no_retry = 1/0/1/0/0`（两次不变）；`driver.request_timeout=1`（两次不变，已知）。
  - `state.ready` 17238 → 17364（+126/383s），first 11:48:30，last 21:42:52 → 21:49:14；`state.snapshot` 17262 → 17388 同步推进。
  - `state.ready` gap：max 391.0s（`20:16:08→20:22:39`，无暂停历史样本，`>300s=1`）；`>90s=6` 明细：103s(12:00:16 Timer)、96s(16:18:49)、**391s(20:16:08–20:22:39)**、98s/137s/131s(20:23–20:29 恢复后窗口)；20:29:10 之后至 21:49:14 无 >90s 间隔。
  - 主日志已知 27 条 W/E（`W=26/E=1`）两次完全一致无新增：`avatar_card:670=1`（12:30:01 孤立）、`cannot find input box entry after one retry, message not sent=2`（P2-C 两次）、其余 15:50–16:20 簇、`input_box_entry ... not found=4` 等；`driver.request_timeout`/`reinit`/`recovery`/`NoneType`/`does not support item assignment`/`Error updating playback info cache`/`Failed to get song info`/`无法连接到 Appium 服务器`/`Appium 会话诊断` 等签名计数均为 0（旧构建主日志未输出这些事件对应文案，事件侧仅上述 1 条已知）。
  - 观察窗（21:42:52→21:49:15）内主日志仅 +2 条 `send_playing_message`，无新增 W/E/TB；events 全 INFO 增量（`state.ready`/`state.snapshot` 推进）。
- Expected: 已知事件不变；观察窗无新增 W/E/TB；无新 >300s 空窗。
- Pass/fail basis: 两次快照逐项一致且无新增异常；`>300s=1` 与本轮修复目标的历史样本对应，无新空窗。
- Residual risk: 旧构建仍在生产；修复版真机行为未演练（见 AC-LIVE）。
- Evidence: `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`、`evidence/remote-ready-gaps.txt`

### AC-LIVE / TEST-LIVE — 真机修复路径演练（DEFER）
- Purpose: 验证修复后的 `dispatch_s` 有界、`blocked_s ≤ http_timeout`、`state.ready` 无暂停 gap <300s 的真实行为。
- Result: **deferred（未验证；该缺陷难复现，修复路径未被真机演练）**
- Execution timestamp: 2026-12-20 21:52 CST
- Manual verification path: 核对远端 HEAD/tag 与既有样本：远端仍 `c0b9bfb` / `v0.352.4`（PR #606 未部署）；events 中 `driver.request_timeout`/`recovery.*` 仅 1 条 20:18:16 历史样本（旧构建、旧行为）；无修复版超时样本。
- Observed: 修复行为仅在本地 baseline/candidate 独立差分探针中验证（AC-FIX-DISPATCH `0.6239s→0.0003s`；AC-FIX-BUDGET `1.8726s→0.4070s`）；**真机路径未被演练**。
- Expected（未达成）: 真实 `driver.request_timeout` 样本下 `dispatch_s` 接近 0、`blocked_s ≤ 90s`、`state.ready` gap <300s。
- Pass/fail basis / DEFER 原因: 验收阶段禁止部署/重启/人工触发 reinit；超时样本不可控复现；按任务书「bug 难复现时做必要的冒烟测试 + 明确写『该缺陷难复现，修复路径未被真机演练』，不要因此判『已修复』」标注 **DEFER**。已由远端冒烟（AC-REMOTE-*）确认基础功能未受影响。
- Residual risk: 部署后若出现真实超时样本，需按新 `recovery.reinitialized` ctx 的 `blocked_s`/`dispatch_s`/`elapsed_s` 与 `state.ready` gap 复核；多 attempt 设备不可用、`write_status()`/logging 同步 I/O、TLS/代理路径等仍为修复报告披露的残余风险。
- Evidence: `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`、`evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`

### AC-CONTENTION / TEST-LIVE — 巡检争用因果（DEFER）
- Purpose: 复核 127.3s/222.3s/391s 与巡检自身脚本 `run65_an.py`（20:14:45–20:22:00 全量扫 1,441 artifacts）资源争用的因果关系。
- Result: **deferred（推断，未证实）**
- Execution timestamp: 2026-12-20 21:52 CST
- Observed: 巡检报告与修复报告已证实时间重叠；本次验收未取得主机监控/负载历史数据，无法证实或排除。但即使无关争用，本地无负载差分仍证明修复前两处产品侧无界缺陷存在且 candidate 已修复。
- Residual risk: 不可控主机争用下是否仍会产生超长 `state.ready` 空窗，需部署后观察。
- Evidence: `docs/patrol/run65-patrol-report.md` §2.5、`docs/patrol/run65-fix-report.md` §1.1/§1.2、本报告

### AC-PROD / TEST-LIVE — 合并/部署后运行态复核（DEFER）
- Purpose: 合并、部署后的 HEAD/PID/日志/状态/真实恢复样本复核。
- Result: **deferred（验收阶段禁止合并/部署）**
- Execution timestamp: 2026-12-20 21:52 CST
- Observed: 未合并、未部署、未 `git pull` 远端；PR #606 保持 OPEN（head `67b1b4c`，CI pass，CLEAN/MERGEABLE）。
- Residual risk: 交接要求合并时 squash 为单一提交（PR 含 2 提交）；部署后需按 `run65-accept-report.md` 未验证项复核。
- Evidence: `evidence/pr-metadata.txt`、`evidence/remote-snap1.txt`

### AC-ARCHIVE / TEST-ARCHIVE — 制品与报告（不提交）
- Purpose: 产出验收契约/前置条件/清单/执行报告/证据与 `docs/patrol/run65-accept-report.md`，不修改产品代码、不提交。
- Result: **passed**
- Observed: 已写本目录全部制品、`evidence/*`、`probes/run65_probe.py` 与 `docs/patrol/run65-accept-report.md`；`git status --short` 仅 untracked（`.commandcode/`、只读巡检副本、验收目录、accept-report）；产品代码零改动；未 `git add`/`commit`/`push`；baseline worktree 已移除（`git worktree list` 仅主工作区与 `run65-fix`）。
- Residual risk: 无。
- Evidence: 本目录、`evidence/diff-scan.txt`、`docs/patrol/run65-accept-report.md`

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 21:40 CST | AC-CI / TEST-PR-CI | 首次查询 `Test` 为 `pending`（CI IN_PROGRESS，PR mergeStateStatus UNSTABLE） | `actionable`（等待 CI 完成） | 非并行等待；先完成本地探针/测试/远端快照，21:46 复核 | `Test pass 5m20s`；CLEAN/MERGEABLE | passed |
| 21:41 CST | RES-006 | 历史 pane 快照含 `./appium.sh`(p1)、`bash ./run.sh`(pB)、`tail -f`(p3)、`sqlite_web`(p6) | 非阻塞（注入前复核） | 注入前 `pane list` 核对 title+cwd，仅向 `w1:pA` 注入；全程未触碰其他面板 | 无异常 | passed |

- 无 `precheck_blocker` / `force_majeure` / `hard_fail`。
- 备注：远端旧构建 `c0b9bfb` 的 20:18:16 历史样本仍在 events 中，属已知（修复未部署）；不视为验收失败项，已按 AC-LIVE 标注未验证。

## Chronology
- 21:40 CST：读取上游输入（patrol/fix/handoff 报告、PR #606 元数据）；创建验收目录与快照脚本；核对远端 pane；本地 preconditions（HEAD/base/venv/herdr）。
- 21:42:52：远端只读快照 1（基线）→ `evidence/remote-snap1.txt`。
- 21:44 CST：`git worktree add --detach /tmp/run65-acc-old origin/main`（`1a61c63`）；baseline 探针 → `probe-baseline.txt`（两处 PRE-FIX 复现）。
- 21:45 CST：candidate 探针 → `probe-candidate.txt`（两处 PASS）；定向 pytest candidate 91 passed / baseline 88 passed → evidence。
- 21:46 CST：启动全量 pytest（后台 task `s0ym46jz`）；diff scan / 新增行扫描 / py_compile；PR CI 复核 `Test pass 5m20s`、CLEAN/MERGEABLE；issue/PR 查询空；保存 `pr-metadata.txt`、`issue-check.txt`、`preconditions.txt`。
- 21:49:15：远端只读快照 2（间隔 383s）→ `evidence/remote-snap2.txt`；对比确认 PIDs/状态不变、日志/events 推进、无新 W/E/TB。
- 21:50 CST：提取远端 `state.ready` >90s 间隔 → `evidence/remote-ready-gaps.txt`（6 条；`>300s=1` 仅历史 391s）。
- 21:51 CST：全量 pytest 完成（`3355 passed in 317.84s`，`FULL_EXIT=0`）。
- 21:52 CST：移除 baseline worktree；更新 contract 状态；写 `testing-checklist.md`、`execution-report.md`、`docs/patrol/run65-accept-report.md`。
- 21:53 CST：核对 `git status --short`（无产品改动、无提交）；准备发送判定给编排者并 worker_done。

## Final Decision
- **Decision: PASS-with-DEFER（PASS）** —— AC 计数：**passed 15 / failed 0 / deferred 3（总 18）**。
- Accepted（已证实）:
  - 两处修复行为（本地 baseline/candidate 独立差分）：`dispatch_s` 0.6239s → 0.0003s；0.4s 墙钟预算下慢/分片读 1.8726s → 0.4070s 并抛 `ReadTimeoutError`；正常响应与单次恢复路径 / 事件契约保持。
  - 候选定向 91 passed、全量 3355 passed / `FULL_EXIT=0`；PR #606 `Test pass 5m20s`、OPEN/MERGEABLE/CLEAN（head `67b1b4c` = 本地 HEAD）。
  - 远端（旧构建 `c0b9bfb`，修复未部署）两次快照（间隔 383s）：服务健康、Appium 200/ready、adb 双设备、PIDs 未变、主日志/chat 推进、`InChatReady` + 双锚点、party_id 一致、`ui_lock=unlocked`、`queue_size=0`、锁 179/179 与 cbf 50/50、`Traceback=0`、无新增 W/E 或 recovery 事件、`state.ready` 17238→17364 持续推进、`>300s=1` 仍为历史 391s 样本。
  - issue/PR：open issues `[]`、ready-for-agent `[]`、open PR 仅 #606；PR 无 `Closes` 行。
- Failed: 无。
- Blocked/reopened: 无。
- Deferred（未验证/未证实/阶段限制）:
  1. `AC-LIVE`：真机修复路径未演练——**该缺陷难复现，修复路径未被真机演练**，不宣称真机已修复。
  2. `AC-CONTENTION`：127.3s/222.3s/391s 与巡检自身脚本争用的因果未证实（无主机监控数据）。
  3. `AC-PROD`：合并/部署后复核（验收阶段禁止部署）。
- Open development demands: 无（本轮无新增必修项；未发现新缺陷）。
- Residual risk: 部署后首个真实 `driver.request_timeout` 样本需核对 `dispatch_s`/`blocked_s`/`elapsed_s` 与 `state.ready` gap；多 attempt 设备不可用、`write_status()`/logging 同步 I/O、TLS/代理路径、SIGKILL 丢队列尾事件等为修复报告已披露残余风险；合并须 squash；部署后需按本报告复核。
- User follow-up required: 编排者裁决合并与部署（建议 **GO（条件性）**：可 squash 合并并部署，部署后由下一轮巡检/部署节点按 AC-LIVE/AC-PROD 复核）。
- 未合并、未部署、未改产品代码、未提交。
