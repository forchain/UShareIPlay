# Execution Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run78-pr-626-watchdog-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/acceptance-contract.md
- governed_by_contract_version: v1.0 (2026-12-27)

## Run Summary
- Run status: **GO (PASS-with-DEFER)** — 全部离线黑盒门禁与 GitHub CI（`success` in `6m53s`）通过，仅真机与部署后验证因 Note9 离线诚实标 **DEFER**。
- Started at: 2026-12-27T09:26:50+08:00
- Ended at: 2026-12-27T09:31:37+08:00
- Timezone: CST (+0800)
- Command/interface: `uv run python independent_probe.py`, `uv run pytest`, `gh pr checks 626`, `herdr --machine ushare-play-103 pane run/read w1:p9`
- Environment/account scope: 本地 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix`（`a01aa46`）；远端 `192.168.8.103` 仅只读巡检。
- Safety limits: 零生产写入、零远端重启、零设备端点切换、未注入受保护面板。
- Isolation mode: **Degraded mode** — `Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.`（按任务要求由单一 worker 独立完成，未复用开发者自证脚本）。
- Agent allocation and closure: 仅本验收 worker，无额外子代理待关闭。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-001 | TEST-001 | HTTP 500 keep-alive 连续失败对照与修复验证 | passed | AC-001 / TEST-001 |
| AC-002 | TEST-002 | `close()` 幂等性 | passed | AC-002 / TEST-002 |
| AC-003 | TEST-003 | `_apply_http_timeout` 复用与旧执行器关闭 | passed | AC-003 / TEST-003 |
| AC-004 | TEST-004 | 墙钟超时语义保持 | passed | AC-004 / TEST-004 |
| AC-005 | TEST-005 | Connection refused 连续失败零泄漏 | passed | AC-005 / TEST-005 |
| AC-006 | TEST-006 | 既有回归与冒烟测试集 | passed | AC-006 / TEST-006 |
| AC-007 | TEST-007 | GitHub PR #626 CI 状态 | passed | AC-007 / TEST-007 |
| AC-008 | TEST-008 | Note9 真机 + 部署后生产泄漏归零验证 | DEFER (blocked) | AC-008 / TEST-008 |

## Evidence Sections

### AC-001 / TEST-001
- Purpose: 验证未调 `close()` 时可复现泄漏，调 `close()` 后零线程/零 fd 泄漏。
- Result: **passed**
- Execution timestamp: 2026-12-27T09:28+08:00
- External system/location: 本地临时 `ThreadingHTTPServer`（HTTP 500 `Connection: keep-alive`）。
- Manual verification path: `uv run python docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/independent_probe.py`
- Identifiers: `probe_a_control_no_close`, `probe_b_repeated_500_close`, `independent_probe.out.json`。
- Observed fields:
  - 探针 A（N=10 不调 `close()`）：`watchdogs_before=0`, `watchdogs_while_unclosed=10`, `leaked_when_unclosed=10`, 清理后 `0`。
  - 探针 B（N=25 调 `close()`）：`watchdogs_before=0`, `watchdogs_after=0` (`delta=0`), `fds_before=8`, `fds_after=8` (`delta=0`), `maxrss_before=maxrss_after=55918592`。
  - 附加扩展验证（N=10/50/100 含 0.1s 服务端 EOF 收敛等待）：`n=10: (7→7, w=0→0)`, `n=50: (7→7, w=0→0)`, `n=100: (7→7, w=0→0)`。
- Expected fields: 对照泄漏 = N，修复后线程/fd 增量 = 0。
- Pass/fail basis: 完全符合。
- Residual risk: 首次未加服务端 EOF 回收等待时探针 B 瞬时出现 `fds_after=9 (+1)`，经 N=10/50/100 扩展验证确认为 `ThreadingHTTPServer` handler 线程未及关闭之测量抖动，非客户端泄漏。

### AC-002 / TEST-002
- Purpose: 验证连续 3 次 `close()` 幂等且不留线程。
- Result: **passed** (`errors=[]`, `watchdogs_after=0`)。

### AC-003 / TEST-003
- Purpose: 验证 `_apply_http_timeout` 复用同超时实例且替换时关闭旧执行器。
- Result: **passed** (`plain_closed_count=1`, `is_bounded_a=true`, `reused_same=true`, `replaced_diff=true`, `watchdogs_while_exec_b_live=1`, `watchdogs_after_cleanup=0`)。

### AC-004 / TEST-004
- Purpose: 验证墙钟超时在慢服务场景下仍及时中止且无残留线程。
- Result: **passed** (`elapsed_seconds=0.403`, `ReadTimeoutError: None: Read timed out. (wall-clock budget=0.4s)`, `watchdogs_after=0`)。

### AC-005 / TEST-005
- Purpose: 验证端口拒绝连接连续失败 N=15 + `close()` 零泄漏。
- Result: **passed** (`watchdog_delta=0`, `fd_delta=0`)。

### AC-006 / TEST-006
- Purpose: 相关既有测试与冒烟集无回归。
- Result: **passed** (`56 passed in 7.87s`)。
- Command: `uv run pytest tests/test_bounded_appium_connection.py tests/test_driver_lifecycle.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_recovery*.py tests/test_appium*.py -q`

### AC-007 / TEST-007
- Purpose: 确认 PR #626 GitHub CI 通过。
- Result: **passed** — `gh run watch 52037686644 --repo forchain/UShareIPlay --interval 10 --exit-status` 返回 `Run CI (52037686644) completed with 'success'`（`Test` job 耗时 `6m53s`，URL: https://github.com/forchain/UShareIPlay/actions/runs/52037686644）。注：仅存在 GitHub Actions Runner 关于 Node.js 20 弃用提示注解（非本 PR 引入）。

### AC-008 / TEST-008
- Purpose: 远端真机 Note9 恢复后部署验证 `driver.reinit` 不再泄漏。
- Result: **DEFER (blocked)** — `adb devices` 仅见 `emulator-5554`（WayDroid），`tailscale status` 显示 `goldens-galaxy-note9 offline, last seen 6h ago`。同时独立只读采样证实远端未修复 `main` 进程 `2173787` 仍在持续泄漏：
  - `09:27:13 CST`: `Threads=266, VmRSS=124444 kB, SOCK_FD=3`
  - `09:28:44 CST`: `Threads=267, VmRSS=124460 kB, SOCK_FD=4`（约 91s 内 `+1` 线程 / `+1` socket fd / `+16 kB` RSS）

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 09:27+08 | TEST-001 | 初版探针误用 `http_timeout` 参数名 | 测试脚本笔误 | 改为公开签名 `request_timeout` | 通过 | passed |
| 09:27+08 | TEST-001 | 初跑未等服务端关闭 EOF 致 `fd_delta=1` | 测量时序抖动 | 扩展 N=10/50/100 证实 `0` 增量并在探针加 `0.1s` 收敛等待 | `fd_delta=0` | passed |
| 09:27+08 | TEST-008 | Note9 离线 | 外部环境阻塞 | 标 DEFER，不切 `emulator-5554` | N/A | DEFER (blocked) |

## Final Decision
- Accepted (offline + CI): AC-001 ~ AC-007
- Failed: 无
- Blocked/reopened: AC-008（Note9 离线，未部署）
- Pending: 无
- Open development demands: 无代码缺陷发现。
- Residual risk: 远端未修复进程 `2173787` 仍在持续泄漏线程/fd，建议尽快合入并部署 PR #626，按 `docs/patrol/run78-accept-report.md` §3 清单复核 `Threads`/`SOCK_FD`/`VmRSS` 不再增长，待 Note9 恢复后再执行 AC-008 真机复验。
- User follow-up required: 合并部署 PR #626 → 执行部署后资源复核清单 → Note9 在线后复验真机功能。
