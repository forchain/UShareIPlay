# UShareIPlay run78 PR 报告

- **轮次**：run78（2026-12-27）
- **Worktree**：`/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix`
- **提交**：`a01aa46`（基线 `main` = `a4e39ca`）
- **分支重命名**：`run78-fix` → `fix/appium-reinit-watchdog-leak`（已开 PR 后收到编排者补充建议 `fix/appium-watchdog-thread-leak`；为遵守「同一 Worktree 禁止创建多个 PR」铁律，保留既有合规 `<type>/<slug>` 分支与 PR #626，未另开新 PR）
- **PR**：[#626](https://github.com/forchain/UShareIPlay/pull/626)（未合并、未部署）
- **PR 标题**：`fix(appium): close BoundedAppiumConnection watchdog and pool on failed reinit`
- **关联 Issue**：无（已检索 `forchain/UShareIPlay` 开放 issue，无匹配 `watchdog OR reinit OR leak OR run78`）
- **关联报告**：`docs/patrol/run78-fix-report.md`、`docs/patrol/run78-health-report.md`、`docs/patrol/run78-patrol-report.md`、`docs/patrol/run78-smoke-report.md`

---

## 1. GitHub 账号切换证据

- **初始状态**：`OutlierChainer`（active） / `forchain`（inactive）
- **推送与开 PR 前**：
  ```text
  $ gh auth switch -h github.com -u forchain
  ✓ Switched active account for github.com to forchain
  ```
  - 匹配 `origin`（`https://github.com/forchain/UShareIPlay`）
  - 执行 `git push -u origin fix/appium-reinit-watchdog-leak`（新建远端分支并设置 tracking）
  - 执行 `gh pr create --repo forchain/UShareIPlay --base main --head fix/appium-reinit-watchdog-leak --title "fix(appium): close BoundedAppiumConnection watchdog and pool on failed reinit" --body-file .../pr-body.md` → `https://github.com/forchain/UShareIPlay/pull/626`
- **完成后切回原账号**：
  ```text
  $ gh auth switch -h github.com -u OutlierChainer
  ✓ Switched active account for github.com to OutlierChainer
  - Active account: true (OutlierChainer)
  - Active account: false (forchain)
  ```

---

## 2. 变更范围

来自 `git diff --name-only main..HEAD`（无 `.commandcode/`，未 `git add -A`）：

- `docs/patrol/run78-fix-report.md`
- `src/ushareiplay/adapters/outbound/appium/bounded_connection.py`
- `src/ushareiplay/bootstrap/container.py`
- `tests/test_app_controller_bridge_reuse.py`
- `tests/test_bounded_appium_connection.py`

---

## 3. PR 正文摘要

- **问题现象（`run78-N6`）**：Note9 失联期间，远端进程 `2173787` 每次失败 `driver.reinit` 周期（~121s）泄漏 1 个 OS 线程 + 1 个 socket fd + ~24 kB RSS。
- **根因**：
  1. `bounded_connection.py`：`_RequestWatchdog` 线程无退出信号（L20-34、L66-79），且 `BoundedAppiumConnection` 未重写 `close()` 停止看门狗。
  2. `container.py`：`_init_driver`（L499-510）失败分支未关闭 `command_executor`；`_apply_http_timeout`（L176-190）无条件覆盖旧执行器且未关闭旧实例。
- **改动**：`_RequestWatchdog` 增加幂等 `stop()` 与 `_stopped` 标志，`BoundedAppiumConnection.close()` 先停看门狗再调 `super().close()`；`container.py` 在失败回滚与执行器替换处调用 `close()` 并复用同超时实例；补充 `FakeExecutor.close()` 与 2 个离线泄漏回归测试。
- **独立复核证据（编排者补充，已更新至 PR #626 正文）**：
  1. 将 `src/` 回退至 `a01aa46^` 后，`test_bounded_connection_close_stops_watchdog_and_releases_socket` 与 `test_repeated_failed_reinitialize_does_not_leak_watchdog_threads_or_fds` 均 `FAILED`，恢复后通过。
  2. 线上进程 `2173787` 在 `02:57~09:17` 每次失败 `driver.reinit`（~121s）精确 `+1` 线程 `+1` socket fd `+24kB` RSS（`258/20 → 260/22 → 262/24`）。
  3. Selenium `4.15.2` `RemoteConnection.close()` 存在，`directConnect` 换回原生执行器路径也有 `close()`，既有超时测试通过。
  4. 全程离线可验证，不依赖真机（Note9 仍离线）。
- **测试证据**：
  - 离线复现（N=20，HTTP 500 `keep-alive`）：修复前线程 `+20` / fd `+20`，修复后线程 `0` / fd `0`。
  - `uv run pytest tests/test_bounded_appium_connection.py tests/test_driver_lifecycle.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py -q` → `31 passed in 1.40s`。
- **未验证项与风险**：真机 Note9 仍离线，未在 `192.168.8.103` 部署验证；低风险，回滚方式为 `git revert <commit>`。

---

## 4. CI 状态

- **Workflow**：`CI` / `CI/Test (pull_request)`
- **Run ID**：`52037686644`
- **URL**：https://github.com/forchain/UShareIPlay/actions/runs/52037686644
- **状态**：`in_progress`（PR 创建后刚启动，尚未结束；未等待合并或修改 CI）
