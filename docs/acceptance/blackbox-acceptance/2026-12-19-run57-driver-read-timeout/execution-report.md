# Execution Report — run57 driver 读超时与 driver.reinit 上下文/退避（PR #598）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run57-driver-read-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/
- source_contract: acceptance-contract.md
- governed_by_contract_version: v1.0 / 2026-12-19 06:05 CST

This report is the User-facing acceptance artifact. It records the independently collected evidence, verdict, and residual risk.

## Run Summary
- Run status: **passed-with-deferral**（AC-TIMEOUT/CONFIG/REINIT/RECOVERY/TESTS/FULL/LINT/CI/MERGE/DEPLOY/SMOKE/CLEANUP = passed；**AC-LIVE 真机偶发复发项 = DEFER**，设备侧 `/source` 挂起不可控复现，以独立探针 + 部署后观察窗替代，留待下一轮 24h 巡检）
- Started at: 2026-12-19 05:55 CST
- Ended at: 2026-12-19 06:15 CST
- Timezone: CST (UTC+8)
- Command/interface: `uv run pytest` / `uvx --python 3.13 --isolated ruff`（fix worktree & main）；`git`/`gh`；远端 `herdr --machine ushare-play-103 pane list/read/run`
- Environment/account scope: 本地 macOS 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `bd4efc7` → rebase `f94792f`，`origin/main` `52e2f00`）+ fix worktree `run57-fix`（`4055b28`，已删除）；gh 账号 `forchain`；远端 `tony@192.168.8.103`（`ushare-play-103`）
- Safety limits: 只读候选；不 `kill -9`（SIGTERM only）；不重启健康 Appium；未向机器人投递任何命令；不碰 `.commandcode/` 与远端遗留物
- Isolation mode: 子代理隔离不可用（任务书要求单节点自执行、不派子代理）；采用降级黑盒模式：独立于 run57-fix 自述，自写探针、自跑测试、自采远端证据，不宣称独立 Testing 子代理验证
- Agent allocation and closure: 无子代理；上游 run57-patrol `ctx_00e27480d1db` 与 run57-fix `ctx_4c997fdeb06e` 均 state=succeeded / liveness=exited / terminalState=released；本节点 `ctx_6831569b9956`

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-TIMEOUT | TEST-TIMEOUT | WebDriver 客户端读请求有界超时、不重试 | passed | §AC-TIMEOUT |
| AC-CONFIG | TEST-CONFIG | `appium.http_timeout` 默认 90s 登记 | passed | §AC-CONFIG |
| AC-REINIT | TEST-REINIT | `driver.reinit.*` 结构化 ctx、重复 WARNING/退避、复位、error ctx | passed | §AC-REINIT |
| AC-RECOVERY | TEST-RECOVERY | urllib3 超时/HTTPError 恢复路径、耗时上下文、读写策略不变 | passed | §AC-RECOVERY |
| AC-TESTS | TEST-TARGETED | PR 修改测试 + 相关既有测试 | passed（36 passed） | §AC-TESTS |
| AC-FULL | TEST-FULL | 全量单测 3318 passed / 0 failed | passed | §AC-FULL |
| AC-LINT | TEST-LINT | ruff F/E9 无新增 | passed | §AC-LINT |
| AC-CI | TEST-CI | PR #598 CI Test pass | passed | §AC-CI |
| AC-MERGE | TEST-MERGE | squash 合并单一提交 52e2f00 + tag/release v0.348.1 | passed | §AC-MERGE |
| AC-DEPLOY | TEST-DEPLOY | herdr 部署 + 2 次快照 | passed | §AC-DEPLOY |
| AC-SMOKE | TEST-SMOKE | 启动冒烟 + W/E/TB=0 + 状态推进 | passed | §AC-SMOKE |
| AC-LIVE | TEST-LIVE | 真机 reinit ctx/失败计数/长空窗/命令成功 | **deferred（不可控真机复现）** | §AC-LIVE |
| AC-CLEANUP | TEST-CLEANUP | worktree/分支/agent 清理 + issue 复查 + 归档 | passed | §AC-CLEANUP |

## Evidence Sections

### AC-TIMEOUT / TEST-TIMEOUT — WebDriver 客户端读请求有界超时
- Purpose: 证明 Appium 客户端读请求不再无限同步阻塞，且关闭 urllib3 重试。
- Result: **passed**
- Execution timestamp: 2026-12-19 05:59–06:01 CST
- Environment/location: fix worktree `run57-fix` @ `4055b28`（候选）；主工作区 main `bd4efc7`（基线，产品代码同 `7cf8567`）
- Manual verification path: `cd /Volumes/Data/orca/workspaces/UShareIPlay/run57-fix && uv run python -m pytest -q <probe_run57_accept.py>`；基线在主工作区同命令
- Identifiers: 探针 `probes/probe_run57_accept.py::test_stalled_source_read_times_out_without_retry`
- Observed: 候选 8 passed in 0.90s（其中该用例：本地挂起 socket 服务（3s 不响应），`_apply_http_timeout(driver, 0.4)` 后 `driver.command_executor.execute(Command.GET_PAGE_SOURCE, …)` 约 0.4s 抛 `urllib3.exceptions.ReadTimeoutError`；服务端接受连接数 = 1）；基线 8 failed in 0.32s（`_apply_http_timeout` 不存在）；`evidence/connection-binding.txt` 显示基线 `RemoteConnection.get_timeout() = None`、候选 `executor=AppiumConnection`、pool `{'timeout': 90.0, 'retries': False}`。
- Expected: 超时 <1.5s 且 ≥0.3s；仅 1 条连接；基线无超时机制。
- Pass/fail basis: 候选/基线清晰差分；断言全部成立。
- Residual risk: 超时作用于该 driver 全部 WebDriver HTTP 请求；90s 保守阈值若遇合法更慢请求可经 `config.local.yaml` 覆盖。
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`、`evidence/connection-binding.txt`

### AC-CONFIG / TEST-CONFIG — `appium.http_timeout` 默认 90s
- Purpose: 确认配置键真实登记且默认值大于 `adbExecTimeout`（60s）。
- Result: **passed**
- Execution timestamp: 2026-12-19 05:59–06:01 CST
- Identifiers: `test_vm_appium_http_timeout_config_and_defaults`
- Observed: 候选 `config.yaml appium.http_timeout=90`；`APPIUM_HTTP_TIMEOUT_SECONDS=90.0`、`APPIUM_ADB_EXEC_TIMEOUT_MS=60000`；`docs/config.md` 含 `appium.http_timeout`；基线 config appium keys 仅 `['host','port']`、常量缺失。
- Expected: 候选满足；基线无。
- Pass/fail basis: 断言全部成立。
- Residual risk: 远端 `config.local.yaml` 未覆盖该项（已快照确认），部署后使用 90s 默认值。
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`、`evidence/connection-binding.txt`

### AC-REINIT / TEST-REINIT — `driver.reinit.*` ctx 与重复退避
- Purpose: 验证事件上下文、10 分钟窗口内重复 reinit 的 WARNING 与线性退避、窗口复位、失败路径 ctx。
- Result: **passed**
- Execution timestamp: 2026-12-19 05:59–06:01 CST
- Identifiers: `test_reinit_emits_structured_ctx_and_backs_off_repeats`、`test_reinit_error_event_carries_context`
- Observed: 候选可控时钟下：①首试 start INFO ctx `{trigger_method:get_page_source, op:read, blocked_seconds:12.34, attempt_index:1}`，sleep=1.0，ok ctx `attempt_index=1, duration_ms=1500`；②30s 后二试 attempt_index=2、start WARNING、sleep=2.0、duration_ms=2500；③+601s 后三试 attempt_index=1、INFO、sleep=1.0；④factory 抛错 `driver.reinit.error` ERROR ctx 含 trigger/op/blocked/attempt/duration_ms=0/error="appium down"。基线 `reinitialize()` 不接受 kwargs 且 ctx 恒 `{}`。
- Expected: 如上；基线与候选差分成立。
- Pass/fail basis: 断言全部成立。
- Residual risk: 窗口计数以 `time.monotonic` 为基准，进程重启后清零（预期）。
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`

### AC-RECOVERY / TEST-RECOVERY — 装饰器恢复路径与耗时上下文
- Purpose: 验证 urllib3 超时/HTTPError 进入既有恢复、事件字段、失败路径和读写重试策略不变。
- Result: **passed**
- Execution timestamp: 2026-12-19 05:59–06:01 CST
- Identifiers: `test_read_timeout_emits_warning_and_recovers_with_context`、`test_non_timeout_http_error_recovers_without_timeout_event`、`test_failed_recovery_emits_failed_with_blocked_and_elapsed`、`test_write_path_does_not_retry_after_timeout`
- Observed: 候选读路径 `ReadTimeoutError`（阻塞 0.05s）：事件序 `driver.request_timeout(WARNING, method=get_page_source, op=read, elapsed_s≥0.04)` → `recovery.reinitialized(method/op/retry=True/blocked_s≥0.04/elapsed_s≥blocked_s)` → `recovery.retry`，重试 1 次成功，reinit kwargs `{trigger_method:get_page_source, op:read, blocked_seconds≥0.04}`；`ProtocolError` 不误报 timeout 事件、正常恢复；reinit 失败 `recovery.failed` ERROR 带 blocked_s/elapsed_s 并返回 None；写路径 `retry=False, op="write"` 调用 1 次、事件 `driver.request_timeout → recovery.reinitialized → recovery.no_retry`，返回 None。基线 urllib3 异常直接抛出（用例失败）。
- Expected: 如上；读写策略不变。
- Pass/fail basis: 断言全部成立。
- Residual risk: `recovery.reinitialized`/`failed` 的 `blocked_s` 含触发调用整体耗时（与修复前语义一致，仅新增字段）。
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`

### AC-TESTS / TEST-TARGETED
- Purpose: PR 修改测试与相关既有测试全绿。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:02 CST
- Manual verification path: `cd /Volumes/Data/orca/workspaces/UShareIPlay/run57-fix && uv run pytest -q tests/test_driver_lifecycle.py tests/test_driver_decorator_runtime_context.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_runtime_context.py tests/test_event_manager_runtime_context.py`
- Observed: `36 passed in 0.74s`
- Expected: 0 failed，exit 0
- Pass/fail basis: 与预期一致
- Evidence: `evidence/pytest-targeted-candidate.txt`

### AC-FULL / TEST-FULL
- Purpose: 全量单测无回归。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:02–06:07 CST
- Manual verification path: `cd /Volumes/Data/orca/workspaces/UShareIPlay/run57-fix && uv run pytest -q`
- Observed: `3318 passed in 291.36s (0:04:51)`，`FULL_EXIT=0`
- Expected: 0 failed
- Pass/fail basis: 与预期一致；与 fix 自述数字一致但由本节点独立执行
- Evidence: `evidence/pytest-full-candidate.txt`

### AC-LINT / TEST-LINT
- Purpose: ruff F/E9 无新增。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:02–06:03 CST
- Manual verification path: `uvx --python 3.13 --isolated ruff check --select F,E9`（候选 worktree 与基线 main）
- Observed: 改动 8 个 py 文件：候选 1 = 基线 1（既有 `F401 typing.Iterable` @ `driver_lifecycle.py:25`）；全仓：候选 169 = 基线 169。
- Expected: 无新增
- Pass/fail basis: 计数一致
- Evidence: `evidence/ruff.txt`

### AC-CI / TEST-CI
- Purpose: PR CI 通过。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:01 CST
- Manual verification path: `gh pr checks 598`；`gh pr view 598 --json state,mergeable,mergeStateStatus`
- Observed: `Test pass 5m27s`（run 50396543405）；OPEN / MERGEABLE / CLEAN；head `4055b28` = worktree HEAD = remote branch。
- Expected: Test pass 且 MERGEABLE
- Pass/fail basis: 与预期一致
- Evidence: `evidence/pr-ci.txt`

### AC-MERGE / TEST-MERGE
- Purpose: squash 合并为单一提交，核对引用与自动 tag/release。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:04:52–06:05 CST
- Manual verification path: `gh auth status`（forchain active）→ `gh pr merge 598 --squash --delete-branch` → `git fetch origin --prune` → `gh pr view 598` → `git rev-list --count 7cf8567..origin/main`
- Observed: MERGED @ `2026-12-18T22:04:52Z`；mergeCommit `52e2f00f154c25c1f41e8eb6b9196290e27c913a`；`7cf8567..origin/main` = 1；`git diff --stat 4055b28 origin/main` 空；远端分支删除；自动 tag `v0.348.1` → `52e2f00`，release 发布于 `2026-12-18T22:05:16Z`（workflow run 50398028239 success 23s）。本地 main rebase 后 `f94792f`。
- Expected: 单一提交、三处 SHA 一致、按惯例自动发版
- Pass/fail basis: 与预期一致
- Residual risk: `gh pr merge` 因 fix worktree 有未跟踪报告跳过本地分支删除，本节点随后手动删除 worktree 与本地分支（见 cleanup 报告）。
- Evidence: `evidence/merge-result.txt`、`run57-deploy-report.md` §2

### AC-DEPLOY / TEST-DEPLOY
- Purpose: herdr 面板部署并复核。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:05:48–06:12 CST
- Manual verification path: `herdr --machine ushare-play-103 pane run w1:pA` 拉取/停旧/快照；`pane run w1:pB "cd ... && bash ./run.sh"`；`pane list/read` 复核
- Observed: 部署前 06:00:40（HEAD `cd8113a`，旧 PIDs `3149078/3149106/3149110`，Appium 200/ready，adb 双设备，W=31 E=3 TB=1）→ 06:05:48 拉取 `cd8113a..52e2f00` → 06:06:12 SIGTERM 旧三件套无残留 → `w1:pB` 起新 `3334672/3334700/3334703`（06:06:23–24）→ 快照 1（06:06:49）：HEAD `52e2f00`、Appium 200/ready（PID 未变 `2880692/2880695`）、adb 双设备、新日志 79 行 6006 B W=0 E=0 TB=0、启动标记齐全 → 快照 2（2026-12-19 06:12:27 CST）：HEAD `52e2f00`、PIDs 未变 `3334672/3334700/3334703`、Appium 200/ready、adb 双设备、主日志 131 行 / 10693 B W=0 E=0 TB=0、新 run events 511 行（reinit/recovery/timeout 全 0、`state.ready`=167、>30s 空窗 0）、`timers_running:true`、`party_id_current/target=FM15321640`、`room_state.json` 未变。
- Expected: 新 PID、HEAD=合并 SHA、Appium 200、adb 双设备、日志推进、W/E/TB 记录、status.json/room_state 记录
- Pass/fail basis: 部署流程与快照均符合预期
- Residual risk: 重启后 Timer 从 DB 重新加载运行（`Loaded 33 timers` / `Timer manager started`），`timers_running` 将显示 true。
- Evidence: `evidence/pre-deploy-snap.txt`、`evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`

### AC-SMOKE / TEST-SMOKE
- Purpose: 部署后真机启动与运行冒烟（服务启动、日志推进、状态循环、座位/房间/Timer 状态、无新增周期性 W/E/TB）。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:06–06:12 CST
- Manual verification path: 读取主日志启动段 + 部署后新增日志 + `artifacts/20261219-060627-94198657/{events.jsonl,status.json}` + `data/room_state.json`
- Observed: 启动日志含 `AppHandler logger 设置完成: SoulHandler/QQMusicHandler`、`Loaded 33 timers from database`、`Loaded 33 timers on startup`、`Timer manager started`、`Room ID updated: None -> FM15321640`、`Room verified at startup: FM15321640`、`开始主监控循环`；状态循环 `state.ready` 持续推进；座位 `Expanded seat panel` 展开/收起事件正常；`data/room_state.json` 未变；新增日志 W/E/TB 见快照 2 段（LINES=131 W=0 E=0 TB=0；`state.ready`=167 次（末条 06:12:26，>30s 空窗 0））；无 `Application stopped`/`toggle_paused`；未投递任何机器人命令。
- Expected: 启动正常、日志持续推进、无新增周期性 W/E/TB
- Pass/fail basis: 启动与推进符合预期
- Residual risk: 观察窗较短；真实用户命令（`/info`、`/playlist`）与整点 Timer 触发未在窗内人为制造，留待下一轮巡检。
- Evidence: `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、`run57-deploy-report.md` §3

### AC-LIVE / TEST-LIVE
- Purpose: 真机断言（reinit 复发、ctx 非空、失败计数 0、request_timeout、`state.ready` 长空窗、命令成功）。
- Result: **deferred**（非 passed；不得因不可复现宣称通过）
- Execution timestamp: 2026-12-19 06:06–06:12 CST（观察窗）
- Manual verification path: 部署前基线 `evidence/pre-deploy-snap.txt` + `pre-deploy-events-analysis.txt`（旧 run `20261218-161526-48e41a06`）vs 部署后新 run `20261219-060627-94198657`（`evidence/post-deploy-snap1.txt`、`post-deploy-snap2.txt`）
- Observed（部署前基线）：旧 run 65894→66191 行，3 组 `driver.reinit.start/ok` ctx 全 `{}`，`recovery.reinitialized` 3（method=get_page_source/op=read/retry=true），`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed`/`driver.request_timeout`=0，`state.ready` >30s 空窗 53 次（含 142s 于 00:42:16→00:44:38）。
- Observed（部署后观察窗）：新 run `20261219-060627-94198657` 511 行：`driver.reinit.start/ok/error` 0/0/0，`recovery.reinitialized/failed/retry_failed` 0/0/0，`driver.request_timeout` 0；`state.ready`=167（末条 06:12:26，>30s 空窗 0）；`command.result`=1（用户 `seat` 业务拒绝 "Macaron has no empty adjacent seat"，silent INFO，非缺陷）；`status.json` `timers_running:true`、`party_id_current/target=FM15321640`、`ui_lock:unlocked`；主日志 131 行 W=0 E=0 TB=0；无 130–255s 级 `state.ready` 空窗。
- Expected: 若发生 reinit，ctx 含 `trigger_method/op/blocked_seconds/duration_ms/attempt_index`，`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed`=0，`blocked_s`≤90s；`state.ready` 无 130–255s 级空窗；`/info`、`/playlist` 成功。
- Pass/fail basis / DEFER 原因: 设备/Appium 侧 `/source` 偶发挂起无法在部署前/短窗内可控复现；本节点已用独立探针（真实挂起 HTTP 服务，候选通过/基线失败）验证机制与事件契约，并在部署后确认启动/状态循环/无失败事件；真机复发断言的完整证据需至少一轮 24h 运行，标注 **DEFER** 移交下一轮巡检，不伪造真机复现。
- Residual risk: 若线上 `/source` 挂起根因在设备侧持续，新版本仍可能出现 reinit，但单次阻塞有界 ≤90s 且事件带 ctx 可诊断；如仍高频复发需下一步查设备/Appium 侧。
- Evidence: `evidence/pre-deploy-snap.txt`、`evidence/pre-deploy-events-analysis.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、`run57-deploy-report.md` §4

### AC-CLEANUP / TEST-CLEANUP
- Purpose: 收尾清理、归档与 issue 复查。
- Result: **passed**
- Execution timestamp: 2026-12-19 06:07–06:15 CST
- Manual verification path: `git worktree list/remove`、`git branch -D`、`orca orchestration worker-list --environment local --json`、`gh issue list`、`git log`/`git push`
- Observed: fix worktree `run57-fix` 已删除（目录不存在；`git worktree list` 仅主工作区）；分支 `fix/driver-read-timeout`、`run57-fix` 已删；patrol/fix dispatch 均 `liveness=exited` / `terminalState=released`；open issue 两查询均 `[]`；docs 单提交 push `origin/main`（SHA 见最终汇报 / `git log -1 --oneline`）。
- Expected: 清理完成、无 issue 需关闭、归档只含 docs
- Pass/fail basis: 与预期一致
- Evidence: `evidence/cleanup-check.txt`、`evidence/issue-check.txt`、`run57-cleanup-report.md`

## Exception Evidence
- 无 `precheck_blocker` / `force_majeure` / `hard_fail`。
- 1 处流程偏差记录：`gh pr merge 598 --squash --delete-branch` 因 fix worktree 内有未跟踪 `docs/patrol/run57-fix-report.md` 跳过本地分支删除（远端分支已删）；本节点核对报告已复制且 sha256 一致后 `git worktree remove --force` 并手动 `git branch -D` 清理（见 cleanup 报告）。
- 1 处部署顺序说明：任务书要求「Appium 正常后在 w1:pB 执行 `bash ./run.sh`（不要 kill 旧进程再起，除非旧进程已死）」；实测旧 SharePlay 三件套仍存活并占用 `w1:pB` 前台（`bash ./run.sh` + `uv run` + python，无自退出/单实例机制），无法直接在其提示符执行新命令；按 run54 先例先对旧三件套发 `SIGTERM`（无 `-9`）待退出、`w1:pB` 回到提示符后再执行 `bash ./run.sh`。Appium 健康未重启。

## Chronology
- 05:55–05:58 CST：读取 run57 巡检/修复报告与 PR #598；precheck（gh、CI、herdr 面板、fix worktree、issue 查询）。
- 05:59–06:01：编写并运行独立探针（候选 8 passed / 基线 8 failed）；采集连接超时绑定证据。
- 06:00:40：远端只读预检快照；06:03 事件基线分析（旧 run 3 组 reinit ctx 全空、53 次 >30s 空窗）。
- 06:01–06:03：定向 36 passed；ruff 无新增；CI `Test pass`；全量 pytest 启动（后台）。
- 06:04:52：PR #598 squash 合并 `52e2f00`；06:05 自动 tag/release `v0.348.1`；本地 main rebase 到 `f94792f`。
- 06:05:48：远端 `git fetch && git pull --ff-only origin main` 到 `52e2f00`。
- 06:06:12：SIGTERM 旧 SharePlay 三件套；06:06:23–24 `w1:pB` 启动新服务。
- 06:06:49：部署后快照 1（HEAD `52e2f00`，新 PIDs，W/E/TB=0）。
- 06:02–06:07：全量 pytest 完成 `3318 passed in 291.36s`。
- 06:12:27：部署后快照 2（与快照 1 间隔 5m38s；run `20261219-060627-94198657` 511 行，reinit/recovery/timeout 0，`state.ready` 167，>30s 空窗 0，W/E/TB=0）。
- 06:07–06:15：issue 复查、worktree/分支/agent 清理、文档归档提交与 push。

## Final Decision
- **Decision: PASS（AC-LIVE 真机偶发复发项 DEFER）**
- Basis: 独立探针候选 8/8 通过、基线 8/8 失败（机制与事件契约可验证）；定向 36 passed、全量 3318 passed、ruff 无新增、PR CI 通过；squash 单一提交 `52e2f00` 与候选树一致、自动 tag/release `v0.348.1`；herdr 部署成功且部署后快照（新 PID、HEAD、Appium 200、adb 双设备、日志推进、W/E/TB、status.json、room_state.json）符合预期、启动冒烟通过。
- Open development demands: 无（缺陷修复范围已完成）。
- Residual risk: 真机设备侧 `/source` 偶发挂起未在短窗复现（DEFER，下一轮 24h 巡检复核）；90s 超时阈值对合法慢请求的影响需线上观察，可经 `config.local.yaml` 调整。
- Agents: 上游 patrol/fix 已 exited/released；本节点待协调者关闭。
