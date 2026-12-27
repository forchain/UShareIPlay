# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run78-pr-626-watchdog-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/
- source_contract: docs/patrol/run78-fix-report.md + docs/patrol/run78-pr-report.md
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: `run78-N6` — 失败的 Appium `driver.reinit` 周期不再泄漏 `appium-request-watchdog` OS 线程、socket fd 或持续增长的 RSS；正常墙钟超时语义与执行器复用/替换行为不受影响。
- Why this matters: Note9 失联期间，远端未修复生产进程 `2173787` 每约 121s 泄漏 1 个线程 + 1 个 socket fd + ~16~24 kB RSS（`09:09:36` `258` 线程 → `09:28:44` `267` 线程）。
- Required completion date/context: run78（2026-12-27），PR [#626](https://github.com/forchain/UShareIPlay/pull/626)（提交 `a01aa46`，分支 `fix/appium-reinit-watchdog-leak`）。

## Scope
- In scope:
  - 独立离线复现未关闭执行器时的看门狗线程泄漏（对照组）。
  - 独立验证 HTTP 500 `keep-alive` 与 connection refused 连续失败并调用 `close()` 后零线程/零 fd 泄漏。
  - 独立验证 `BoundedAppiumConnection.close()` 幂等性。
  - 独立验证 `_apply_http_timeout` 对同超时实例复用、对异超时/非受控实例替换并关闭旧执行器。
  - 独立验证墙钟超时（`request_timeout=0.4s`）仍及时中止且无残留线程。
  - 既有回归测试集（appium/bootstrap/recovery 相关 56 用例）通过。
  - 远端 `192.168.8.103` 只读采样确认当前 Note9 在线状态与未修复进程基线。
- Out of scope:
  - 不重启远端任何服务、不修改远端仓库、不执行 `adb connect/disconnect`、不向 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6` 注入命令。
  - 不把生产设备端点切换至 `emulator-5554`（WayDroid）。
  - 不合并 PR #626、不部署。
- Non-goals:
  - 在 Note9 离线期间强行宣称真机验收通过。

## Roles
- User: 编排者 / 人类负责人（持有合并、部署与设备恢复决策权）。
- Acceptance Coordinator: 本验收节点（worker `task_7071edca6bef`）。
- Development Agent: run78 修复节点（已交付 `a01aa46` / PR #626）。
- Testing Agent: 降级隔离模式（本会话无子代理工具，已在执行报告中显式声明）。

## Resources And Preconditions
- Environment: macOS 本地 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix`（Python 3.13.5, `uv 0.12.23`）；远端 `tony@192.168.8.103`（herdr machine `ushare-play-103`）。
- Accounts / permissions: 只读 herdr `w1:p9` 巡检；`gh pr checks 626`。
- Credentials / config: 无需新增凭据。
- External systems: GitHub Actions CI（`CI/Test`）；Android 真机 Note9（`goldens-galaxy-note9`，**离线**）。
- Data access: 本地临时 HTTP 服务器 + 远端 `/proc/2173787/{status,fd}` 只读采样。
- Safety limits: 全程零生产写入、零远端重启、零设备端点切换。
- Precheck Status: blocked (real-device Note9 offline; offline probes passed)
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | HTTP 500 `keep-alive` 连续失败 + `close()` 零线程/零 fd 泄漏（含未关闭对照组） | `independent_probe.py` 探针 A/B JSON 输出 | `watchdog_delta=0`, `fd_delta=0`（对照 `+10`） | passed |
| AC-002 | `BoundedAppiumConnection.close()` 幂等 | 探针 C JSON 输出（连续 3 次 `close()` 无异常） | `errors=[]`, `watchdogs_after=0` | passed |
| AC-003 | `_apply_http_timeout` 复用同超时实例且替换时关闭旧执行器 | 探针 D JSON 输出 | `plain_closed_count=1`, `reused_same=true`, `replaced_diff=true`, 清理后 `0` 线程 | passed |
| AC-004 | 墙钟超时语义保持 intact | 探针 E JSON 输出（慢服务 2.5s，`request_timeout=0.4s`） | `0.403s` 抛出 `ReadTimeoutError`，`watchdogs_after=0` | passed |
| AC-005 | Connection refused 连续失败 + `close()` 零泄漏 | 探针 F JSON 输出（N=15） | `watchdog_delta=0`, `fd_delta=0` | passed |
| AC-006 | 相关既有单测/冒烟集全绿 | `uv run pytest` 56 用例输出 | `56 passed in 7.87s` | passed |
| AC-007 | GitHub PR #626 CI 检查通过 | `gh run watch 52037686644` | `CI/Test` `success`（`6m53s`） | passed |
| AC-008 | 真机 Note9 在线 + 部署后生产进程 `Threads`/`SOCK_FD`/`VmRSS` 停止增长 | `herdr` 只读采样 + `/proc/<pid>` 跨周期对比 | Note9 离线，未部署 | DEFER (blocked) |

## Failure Classification
- AC-008 属外部依赖缺失（真机 Note9 离线且 PR 未部署），按 `DEFER（阻塞原因：Note9 离线）` 诚实标注，不计为通过。
- AC-007 已完成并转绿（run `52037686644`，`success` in `6m53s`）。

## Review
- Reviewed by User: 编排任务指示「直接干，不要停下来问确认」。
- Approved version/date: 2026-12-27（run78 自动验收契约 v1.0）
- Change history: 2026-12-27 初版并完成离线执行与远端只读基线采集。
