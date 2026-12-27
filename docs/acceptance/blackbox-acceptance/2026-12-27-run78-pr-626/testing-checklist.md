# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run78-pr-626-watchdog-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/acceptance-contract.md

## Rules
- Testing Agent uses only public surfaces, ephemeral local servers, and read-only remote inspection.
- Each test case captures verifiable evidence.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 复现对照并验证 HTTP 500 `keep-alive` 连续失败 + `close()` 零泄漏 | 本地 `ThreadingHTTPServer` 返回 HTTP 500 `Connection: keep-alive` | 探针 A（N=10 不调 `close()`）；探针 B（N=25 调 `close()`） | A：`leaked_when_unclosed=10`；B：`watchdog_delta=0`, `fd_delta=0` | `independent_probe.out.json` | 若 delta > 0 则判 FAIL | passed |
| TEST-002 | AC-002 | 验证 `close()` 幂等 | 同上 HTTP 500 服务 | 探针 C：创建连接失败后连续调用 3 次 `close()` | 无异常且 `watchdogs_after=0` | `independent_probe.out.json` | 有异常或残留线程判 FAIL | passed |
| TEST-003 | AC-003 | 验证 `_apply_http_timeout` 复用同超时实例且替换时关闭旧执行器 | 伪 driver 持有 `RemoteConnection` | 探针 D：依次应用 `5.0s`、`5.0s`、`7.0s`，最后关闭 | 旧 `RemoteConnection.close()` 调用 1 次；第二次复用同一对象；第三次替换并停旧看门狗 | `independent_probe.out.json` | 未复用或未关闭判 FAIL | passed |
| TEST-004 | AC-004 | 验证墙钟超时语义保持 intact | 本地慢服务延迟 `2.5s` | 探针 E：`request_timeout=0.4s` 发起请求后 `close()` | `<1.5s` 内抛出 `ReadTimeoutError`，`watchdogs_after=0` | `independent_probe.out.json` | 超时失效或线程残留判 FAIL | passed |
| TEST-005 | AC-005 | 验证 connection refused 连续失败 + `close()` 零泄漏 | 临时绑定后关闭的本地端口 | 探针 F：N=15 失败后 `close()` | `watchdog_delta=0`, `fd_delta=0` | `independent_probe.out.json` | delta > 0 则判 FAIL | passed |
| TEST-006 | AC-006 | 既有回归与冒烟测试全绿 | 本地 `uv` 环境 | `uv run pytest tests/test_bounded_appium_connection.py tests/test_driver_lifecycle.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_recovery*.py tests/test_appium*.py -q` | 全部 passed | 命令输出 | 任一失败则判 FAIL | passed |
| TEST-007 | AC-007 | 确认 PR #626 CI 通过 | GitHub Actions | `gh run watch 52037686644 --exit-status` | 全部 checks green | 命令输出 | pending 标 DEFER；failure 标 FAIL | passed |
| TEST-008 | AC-008 | 真机 Note9 恢复 + 部署后生产进程零泄漏 | 远端 `192.168.8.103` | 部署 PR #626 后至少观测 3 个失败或正常 `driver.reinit` 周期的 `Threads`/`SOCK_FD`/`VmRSS` | 指标平稳无单调 +1/+1/+24kB 增长 | `/proc/<pid>` 时序采样 | 设备离线标 DEFER | DEFER (blocked) |

## Execution Constraints
- Allowed commands/interfaces: `uv run python`, `uv run pytest`, `gh pr checks`, `herdr --machine ushare-play-103 pane list/run/read`（仅 `w1:p9` 只读）。
- Disallowed observations: 不注入 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`；不重启服务；不 `adb connect/disconnect`；不切 `emulator-5554`。
- External side-effect limits: 零生产变更。
- Retry/remediation limits: 仅修复验收脚本自身参数/时序问题（不改被测代码）。
- Prerequisite dependencies: TEST-008 依赖 RES-005（Note9 在线）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 09:27+08 | 09:28+08 | passed | `independent_probe.out.json` | N=10/50/100 扩展验证均为 `fd_delta=0, watchdog_delta=0` |
| TEST-002 | 09:28+08 | 09:28+08 | passed | `independent_probe.out.json` | 3 次 `close()` 无异常 |
| TEST-003 | 09:28+08 | 09:28+08 | passed | `independent_probe.out.json` | `plain_closed_count=1, reused_same=true, replaced_diff=true` |
| TEST-004 | 09:28+08 | 09:28+08 | passed | `independent_probe.out.json` | `0.403s` 抛出 `ReadTimeoutError` |
| TEST-005 | 09:28+08 | 09:28+08 | passed | `independent_probe.out.json` | N=15 零泄漏 |
| TEST-006 | 09:28+08 | 09:28+08 | passed | 本报告 | `56 passed in 7.87s` |
| TEST-007 | 09:26+08 | 09:31+08 | passed | run `52037686644` | `CI/Test` `success` in `6m53s` |
| TEST-008 | 09:27+08 | 09:28+08 | DEFER (blocked) | `precondition-report.md` | Note9 离线，未部署 |
