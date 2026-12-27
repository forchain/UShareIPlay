# UShareIPlay run78 验收报告（`/blackbox-acceptance-gate`）

- **轮次**：run78（2026-12-27）
- **PR**：[#626](https://github.com/forchain/UShareIPlay/pull/626)（分支 `fix/appium-reinit-watchdog-leak`，提交 `a01aa46`，基线 `main` = `a4e39ca`）
- **Worktree**：`/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix`
- **证据目录**：`docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/`
  - `acceptance-contract.md`
  - `precondition-report.md`
  - `testing-checklist.md`
  - `execution-report.md`
  - `independent_probe.py` / `independent_probe.out.json`
- **隔离声明**：`Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.`（单 worker 降级隔离模式；未使用开发者自证脚本当证据，全部核心断言由独立探针与只读远端采样验证）。
- **最终判定**：**GO（带 DEFER 项） / `PASS-with-DEFER`**

---

## 1. 验收契约摘要

针对 `run78-N6`（失败 `driver.reinit` 周期泄漏 `appium-request-watchdog` OS 线程 + socket fd + RSS）：

1. **AC-001**：HTTP 500 `keep-alive` 连续失败时，不调 `close()` 可复现泄漏，调 `close()` 零线程/零 fd 泄漏。
2. **AC-002**：`BoundedAppiumConnection.close()` 幂等，连续多次调用无异常且不留线程。
3. **AC-003**：`_apply_http_timeout` 复用同超时实例，替换异超时/非受控实例时关闭旧执行器。
4. **AC-004**：墙钟超时语义保持 intact（`request_timeout=0.4s` 对 2.5s 慢服务及时中止并清理看门狗）。
5. **AC-005**：Connection refused 连续失败 + `close()` 零线程/零 fd 泄漏。
6. **AC-006**：既有 appium/bootstrap/recovery 相关单测与冒烟集全绿。
7. **AC-007**：GitHub PR #626 `CI/Test (pull_request)`（run `52037686644`）通过。
8. **AC-008**：Note9 真机在线且部署后生产进程 `Threads`/`SOCK_FD`/`VmRSS` 停止单调增长（**DEFER**）。

---

## 2. 逐项检查结果（命令 / 输出 / 判定）

| 项 | 验证命令 / 方法 | 观测结果 | 判定 |
|---|---|---|---|
| **AC-001** | `uv run python docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/independent_probe.py`（探针 A/B） | A（N=10 不调 `close()`）：`leaked_when_unclosed=10`；B（N=25 调 `close()`）：`watchdog_delta=0`, `fd_delta=0`, `maxrss=55918592→55918592`；扩展 N=10/50/100 均 `fd 7→7`, `watchdog 0→0` | **PASS** |
| **AC-002** | 同上（探针 C：连续 3 次 `close()`） | `errors=[]`, `watchdogs_after=0` | **PASS** |
| **AC-003** | 同上（探针 D：`_apply_http_timeout` 5.0→5.0→7.0） | `plain_closed_count=1`, `is_bounded_a=true`, `reused_same=true`, `replaced_diff=true`, 清理后 `0` 线程 | **PASS** |
| **AC-004** | 同上（探针 E：2.5s 慢服务，`request_timeout=0.4s`） | `0.403s` 抛出 `ReadTimeoutError`，`watchdogs_after=0` | **PASS** |
| **AC-005** | 同上（探针 F：端口拒绝 N=15） | `watchdog_delta=0`, `fd_delta=0` | **PASS** |
| **AC-006** | `uv run pytest tests/test_bounded_appium_connection.py tests/test_driver_lifecycle.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_recovery*.py tests/test_appium*.py -q` | `56 passed in 7.87s` | **PASS** |
| **AC-007** | `gh run watch 52037686644 --repo forchain/UShareIPlay --interval 10 --exit-status` | `Run CI (52037686644) completed with 'success'`（`Test` job 耗时 `6m53s`） | **PASS** |
| **AC-008** | `herdr --machine ushare-play-103 pane run w1:p9`（只读） | `adb devices` 仅见 `emulator-5554`（WayDroid）；`goldens-galaxy-note9` = `offline, last seen 6h ago`；未修复进程 `2173787` 仍在泄漏：`09:27:13` `Threads=266/VmRSS=124444kB/SOCK_FD=3` → `09:28:44` `Threads=267/VmRSS=124460kB/SOCK_FD=4` | **DEFER (blocked)** |

*注*：初版探针 B 未等待本地 `ThreadingHTTPServer` handler 线程关闭 EOF，瞬时测得 `fd_delta=1`；经 N=10/50/100 扩展验证均为 `fd 7→7 (0)`，确认为服务端异步关句柄抖动而非客户端泄漏。

---

## 3. 离线验证与真机 DEFER 分界

- **已完成（离线 + CI，不依赖真机）**：AC-001 ~ AC-007 全部通过（含编排者独立复核：回退 `src/` 至 `a01aa46^` 后 `tests/test_bounded_appium_connection.py` 两个泄漏用例均 FAILED，恢复后 PASSED；selenium `4.15.2` `RemoteConnection.close()` 已确认存在）。同时在远端只读确认了未修复生产进程 `2173787` 仍在按每次失败重连精确 `+1` 线程 / `+1` socket fd 持续泄漏。
- **DEFER（阻塞原因：Note9 离线且 PR #626 未部署）**：
  - **恢复后与部署后复核清单（供部署节点执行）**：
    1. 记录新生产 PID 启动后的基线：`grep -E 'Threads|VmRSS' /proc/<pid>/status` 及 `SOCK_FD`（统计 `/proc/<pid>/fd` 中指向 `socket:` 的 symlink 数）。
    2. 在 `ushare-play-103` 的 `w1:p9` 至少间隔 3 个 `driver.reinit` 周期（约 6~8 分钟）连续采样 3 次。
    3. 核对 `adb devices -l` 与 `tailscale status` 确认 Note9（非 `emulator-5554`）状态。
  - **期望结果**：即便 Note9 仍离线或触发重连失败，`Threads`、`SOCK_FD`、`VmRSS` 不再随周期单调 `+1 / +1 / +~24 kB` 增长；Note9 恢复在线后服务能正常建连、进房并响应指令。

---

## 4. 判定与理由

- **判定**：**GO（带 DEFER 项） / `PASS-with-DEFER`**
- **理由**：
  1. 目标缺陷（`run78-N6`）在离线对照组 100% 可复现，修复后 HTTP 500 `keep-alive`（N=25 及扩展 N=100）与连接拒绝（N=15）均实现零看门狗线程泄漏、零 fd 泄漏。
  2. `close()` 幂等、`_apply_http_timeout` 复用与替换关闭、墙钟超时语义以及 56 项相关单测全部通过，未发现回归或新缺陷。
  3. 本轮未执行真机验证是因为 Note9 物理离线（已按约束保持不切 `emulator-5554`），且 PR #626 CI（run `52037686644`）已全绿，建议立即合入并部署以止住生产进程泄漏。

---

## 5. 残余风险与后续动作

1. **残余风险（高优运维）**：远端未修复进程 `2173787` 在 Note9 离线期间持续增长（已达 `267` 线程 / `124,460 kB` RSS），需尽快合并部署 PR #626 止血。
2. **未验证范围**：AC-008（部署后 `Threads`/`SOCK_FD`/`VmRSS` 稳定性复核及真机 Note9 + UIAutomator2 复验），待部署及设备恢复后按 §3 清单补齐。
3. **CI 注解备注**：GitHub Actions 仅提示 `actions/checkout@v4` 的 Node.js 20 弃用注解，与本 PR 无关。
4. **约束合规**：未 push、未合并、未重启远端服务、未 `adb connect/disconnect`、未注入受保护面板、未提交 `.commandcode/`。
