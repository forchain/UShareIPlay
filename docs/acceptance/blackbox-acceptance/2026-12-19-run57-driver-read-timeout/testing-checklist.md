# Testing Checklist — run57 driver 读超时与 driver.reinit 上下文/退避（PR #598）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run57-driver-read-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-TIMEOUT | AC-TIMEOUT | Appium 客户端读请求有界超时且不重试 | fix worktree @ `4055b28`；main `bd4efc7` 作修复前对照；自写探针 `probes/probe_run57_accept.py` | 本地 socket 挂起服务（3s 不响应）；`_apply_http_timeout(driver, 0.4)`；执行 `Command.GET_PAGE_SOURCE` | 候选在 <1.5s 内（≥0.3s）抛 `urllib3` TimeoutError；仅 1 条连接；基线 `RemoteConnection.get_timeout() is None` 且无该机制 | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`、`evidence/connection-binding.txt` | 候选失败 → FAIL，停合并/部署 | passed |
| TEST-CONFIG | AC-CONFIG | 默认/可配置超时参数登记 | 同上 | 探针读取 `config.yaml`、`docs/config.md`、`container` 常量；基线对照 | 候选 `appium.http_timeout=90`、常量 90.0 > adbExecTimeout 60s、文档登记；基线无该键 | 同上 | 候选失败 → FAIL | passed |
| TEST-REINIT | AC-REINIT | `driver.reinit.*` 结构化 ctx、重复 WARNING 与线性退避、窗口复位、失败 ctx | 同上；可控时钟 `DriverLifecycle` | ①首试 blocked_seconds=12.34；②30s 后二试；③+601s 后三试；④factory 抛错 | ①attempt=1 INFO sleep=1.0 duration_ms=1500；②attempt=2 WARNING sleep=2.0 duration_ms=2500；③attempt=1 INFO sleep=1.0；④`driver.reinit.error` ERROR ctx 含 trigger/op/blocked/attempt/duration/error | 同上 | 候选失败 → FAIL | passed |
| TEST-RECOVERY | AC-RECOVERY | 超时/HTTPError 恢复路径、事件上下文、读写策略不变 | 同上；`DriverRecoveryContext` + `with_driver_recovery` | ①读路径 `ReadTimeoutError`（先 sleep 0.05s）；②非超时 `ProtocolError`；③reinit 返回 False；④写路径 `retry=False, op="write"` + `ReadTimeoutError` | ①事件顺序 `driver.request_timeout(WARNING)` → `recovery.reinitialized(retry=True, blocked_s/elapsed_s)` → `recovery.retry`，重试 1 次成功，reinit kwargs 带 trigger_method/op/blocked_seconds；②无 timeout 事件但正常恢复；③`recovery.failed` ERROR 带耗时；④不重试、`recovery.no_retry` | 同上 | 候选失败 → FAIL | passed |
| TEST-TARGETED | AC-TESTS | PR 修改测试 + 相关既有测试全绿 | fix worktree | `uv run pytest -q tests/test_driver_lifecycle.py tests/test_driver_decorator_runtime_context.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_runtime_context.py tests/test_event_manager_runtime_context.py` | 0 failed，exit 0 | `evidence/pytest-targeted-candidate.txt` | 失败 → FAIL | passed |
| TEST-FULL | AC-FULL | 全量单测无回归 | fix worktree | `uv run pytest -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed |
| TEST-LINT | AC-LINT | ruff F/E9 无新增 | 候选 vs 基线 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 8 个 py 文件与全仓 | 改动文件候选 1 = 基线 1（既有 F401 `typing.Iterable`）；全仓 169 = 169 | `evidence/ruff.txt` | 新错误 → FAIL | passed |
| TEST-CI | AC-CI | PR CI 通过 | GitHub PR #598 | `gh pr checks 598`；`gh pr view 598` | `Test pass 5m27s`；MERGEABLE / CLEAN；合并后 main push CI `success 6m16s` | `evidence/pr-ci.txt` | pending/fail → 等待或停 | passed |
| TEST-MERGE | AC-MERGE | squash 合并单一提交 | GitHub PR #598；gh=forchain | `gh pr merge 598 --squash --delete-branch`；核对 PR/mergeCommit/origin/main/提交数；等自动 tag/release | MERGED @ `22:04:52Z`，mergeCommit=`52e2f00`，`7cf8567..origin/main`=1，候选树 diff 空；tag/release `v0.348.1` | `evidence/merge-result.txt`、`run57-deploy-report.md` §2 | 不一致 → 记录并停 | passed |
| TEST-DEPLOY | AC-DEPLOY | herdr 面板部署 + 部署后复检 | herdr `ushare-play-103` 面板 | `w1:pA` `git fetch && git pull --ff-only origin main` → SIGTERM 旧三件套（旧进程占用 `w1:pB`）→ `w1:pB` `bash ./run.sh`（Appium 健康不重启）→ 2 次快照 | 新三件套 PID `3334672/3334700/3334703`；HEAD=`52e2f00`；Appium 200/ready（PID 未变）；adb 双设备；主日志 79→131 行；W/E/TB=0；`status.json` `timers_running:true`、`party_id_*=FM15321640`；`room_state` 未变 | `evidence/pre-deploy-snap.txt`、`deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1.txt`、`post-deploy-snap2.txt` | adb 不可用即终止并记录；其余异常按任务书记录 | passed |
| TEST-SMOKE | AC-SMOKE | 部署后真机启动/运行冒烟 | 部署后主日志与 events | 读取启动段与部署后新增日志；核对启动标记、状态推进、座位对账、房间/Timer 状态、周期性 W/E/TB | 启动标记齐全；`state.ready`=167 持续推进；座位对账布局与 `seat` 命令链路正常；`timers_running:true` 来自重启加载 DB；party 稳定 FM15321640；W/E/TB=0；无 `Application stopped`/`toggle_paused` | `run57-deploy-report.md` §3、`evidence/post-deploy-snap*.txt` | 异常 → 记录并评估 | passed |
| TEST-LIVE | AC-LIVE | 真机断言（reinit 复发/ctx/长空窗/命令成功） | 部署前后只读 events.jsonl 与主日志 | 部署前基线 vs 部署后观察窗（06:06–06:12，5m38s）分列；检查 reinit/recovery ctx、`state.ready` 间隔、command.result、Appium 200 | 部署前 3 组 reinit ctx 全空、recovery.failed 0、53 次 >30s 空窗；部署后窗口 reinit 0、failed/error 0、timeout 0、>30s 空窗 0、1 条 seat 业务拒绝命令；无 `/info`、`/playlist` 样本；无实际 reinit 样本 | `evidence/pre-deploy-snap.txt`、`pre-deploy-events-analysis.txt`、`post-deploy-snap1.txt`、`post-deploy-snap2.txt` | 不得伪造证据 | **deferred**（设备侧 `/source` 挂起不可控复现；以独立探针 + 部署后窗口冒烟替代；留待下一轮 24h 巡检复核，不宣称真机复现） |
| TEST-CLEANUP | AC-CLEANUP | 收尾清理与归档 | 本地 Orca / git / gh | 复制 fix 报告；删 worktree 与临时分支；归档 docs 单提交 push；worker-list 核对；issue 复查 | worktree 删除；`fix/driver-read-timeout`、`run57-fix` 删除；patrol/fix dispatch exited/released；docs 提交只含本轮 docs；无 open issue | `run57-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/issue-check.txt` | 残留 → 记录 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv run pytest` / `uvx --python 3.13 --isolated ruff` / `git` / `gh`；远端只用 `herdr --machine ushare-play-103 pane list|read|run`。
- Disallowed observations: 不修改产品代码；不读密钥；不触碰远端遗留物/未跟踪文件；不绕过 herdr 直连远端。
- External side-effect limits: 不 `kill -9`；不重启健康 Appium；不投递机器人命令。
- Retry/remediation limits: 探针/测试失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-010 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-TIMEOUT | 2026-12-19 05:59 CST | 06:01 CST | passed | evidence/probe-candidate.txt、evidence/probe-baseline-negative-control.txt、evidence/connection-binding.txt | 候选 8/8 通过；基线 8/8 失败 |
| TEST-CONFIG | 2026-12-19 05:59 CST | 06:01 CST | passed | 同上 | config http_timeout=90；常量 90.0 > 60s |
| TEST-REINIT | 2026-12-19 05:59 CST | 06:01 CST | passed | evidence/probe-candidate.txt | attempt/WARN/退避/复位/error ctx 全过 |
| TEST-RECOVERY | 2026-12-19 05:59 CST | 06:01 CST | passed | evidence/probe-candidate.txt | 超时事件/恢复耗时/读写策略全过 |
| TEST-TARGETED | 2026-12-19 06:02 CST | 06:02 CST | passed | evidence/pytest-targeted-candidate.txt | 36 passed in 0.74s |
| TEST-FULL | 2026-12-19 06:02 CST | 06:07 CST | passed | evidence/pytest-full-candidate.txt | 3318 passed in 291.36s (0:04:51)；FULL_EXIT=0 |
| TEST-LINT | 2026-12-19 06:02 CST | 06:03 CST | passed | evidence/ruff.txt | 1=1 / 169=169 无新增 |
| TEST-CI | 2026-12-19 06:01 CST | 06:11 CST | passed | evidence/pr-ci.txt | PR Test pass 5m27s；main push CI success 6m16s |
| TEST-MERGE | 2026-12-19 06:04:52 CST | 06:05 CST | passed | evidence/merge-result.txt | MERGED 52e2f00；1 commit；tag v0.348.1 |
| TEST-DEPLOY | 2026-12-19 06:05:48 CST | 06:12:27 CST | passed | evidence/post-deploy-snap1.txt、post-deploy-snap2.txt | 2 次快照，间隔 5m38s；新 PIDs；W/E/TB=0 |
| TEST-SMOKE | 2026-12-19 06:06:37 CST | 06:12:27 CST | passed | evidence/post-deploy-snap*.txt、run57-deploy-report.md §3 | 启动标记齐全；state.ready 167；seat 命令链路正常；W/E/TB=0 |
| TEST-LIVE | 2026-12-19 06:06:37 CST | 06:12:27 CST | **deferred** | evidence/pre-deploy-snap.txt、pre-deploy-events-analysis.txt、post-deploy-snap*.txt | 部署后窗口 reinit=0 / failed=0 / >30s 空窗=0；无实际 reinit 样本；`/info` `/playlist` 无样本；DEFER 原因见 §TEST-LIVE 与 execution-report |
| TEST-CLEANUP | 2026-12-19 06:07 CST | 06:15 CST | passed | run57-cleanup-report.md、evidence/cleanup-check.txt、issue-check.txt | worktree/分支已删；patrol/fix exited+released；open issue 0；docs 已归档 |
