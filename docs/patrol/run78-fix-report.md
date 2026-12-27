# UShareIPlay run78 修复报告（`run78-N6`）

- **轮次**：run78（2026-12-27）
- **Worktree**：`/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix`（分支 `run78-fix`，基线 `main`）
- **修复项**：`run78-N6` — 失败 `driver.reinit` 周期精确泄漏 1 个 OS 线程（`appium-request-watchdog`）+ 1 个 socket fd（+~24 kB RSS）
- **状态**：已本地修复并通过离线可复现测试验证（**未 push、未部署、未改远端 192.168.8.103**）

---

## 1. 现象

依据 [run78-smoke-report.md](./run78-smoke-report.md)（§3）：Note9 失联期间，远端生产进程 `2173787`（`.venv/bin/ushareiplay`）每次失败的 `driver.reinit` 周期（约 121s）精确泄漏 1 个 OS 线程 + 1 个 socket fd + ~24 kB RSS：

| 时刻 | `driver.reinit.start` 累计 | `Threads` | `SOCK_FD` | `VmRSS` |
|---|---:|---:|---:|---:|
| `09:09:36` | `246` | `258` | `20` | `124,260 kB` |
| `09:14:06` | `248`（`+2`） | `260`（`+2`） | `22`（`+2`） | `124,308 kB`（`+48 kB`） |
| `09:17:50` | `250`（`+2`） | `262`（`+2`） | `24`（`+2`） | `124,356 kB`（`+48 kB`） |

---

## 2. 根因复核结论

**完全证实编排者定位**，并额外发现 `_apply_http_timeout` 替换执行器时同样未关闭旧执行器：

1. **`src/ushareiplay/adapters/outbound/appium/bounded_connection.py`**
   - `_RequestWatchdog.__init__`（L20-34）每次实例化立即启动 daemon 线程 `appium-request-watchdog`。
   - `_RequestWatchdog._run`（L66-79）使用 `while True:` + `self._condition.wait()`，无退出信号，线程永不自行退出，且持有 `self._sockets`。
   - `BoundedAppiumConnection` 未重写 `close()`：继承自 Selenium `RemoteConnection.close()`（仅调用 `self._conn.clear()`），从不停止 `self._watchdog`。
2. **`src/ushareiplay/bootstrap/container.py`**
   - `_init_driver`（L499-510）：每次重连新建 `BoundedAppiumConnection`（`keep_alive=True`）；`webdriver.Remote(...)` 失败时（例如 Appium 在线但 Note9 离线返回 HTTP 500），`except` 分支未调用 `command_executor.close()`，导致看门狗线程与 urllib3 keep-alive socket fd 同时泄漏。
   - `_apply_http_timeout`（L176-190）：每次成功创建 driver 后无条件用新的 `BoundedAppiumConnection` 覆盖 `driver.command_executor`，未复用同超时实例也未调用旧 `executor.close()`，在正常建连/重连路径也会泄漏旧看门狗线程与连接池。
3. **补充确认**：Selenium `WebDriver.quit()` 的 `finally` 块会调用 `self.command_executor.close()`，因此在 `BoundedAppiumConnection.close()` 中停止看门狗线程即可覆盖正常退出和失败回滚两条路径。

---

## 3. 改动内容

| 文件 | 改动 |
|---|---|
| `src/ushareiplay/adapters/outbound/appium/bounded_connection.py` | 为 `_RequestWatchdog` 增加 `_stopped` 标志与幂等 `stop()`（置位、清空状态、`notify()`、`join()` 确定性退出）；`begin()`/`register()` 在已停止时直接返回；`_run()` 在 `_stopped` 时退出循环；`BoundedAppiumConnection.close()` 先调用 `self._watchdog.stop()` 再调用 `super().close()`。 |
| `src/ushareiplay/bootstrap/container.py` | `_init_driver` 的 `except` 分支增加 `command_executor.close()`；`_apply_http_timeout` 在 `executor` 已是同超时 `BoundedAppiumConnection` 时直接返回复用，否则替换后调用 `executor.close()`。 |
| `tests/test_app_controller_bridge_reuse.py` | 为测试替身 `FakeExecutor` 补充 `close()` 方法以对齐 `RemoteConnection` 接口。 |
| `tests/test_bounded_appium_connection.py` | 新增两个离线回归测试：直接循环 `BoundedAppiumConnection` 对 HTTP 500 keep-alive 服务失败后 `close()`（N=20），以及通过 `DriverLifecycle.reinitialize()` + `AppContainer._init_driver()` 连续失败（N=20），断言 `appium-request-watchdog` 线程数与打开 fd 数增量为 `0`。 |

---

## 4. 修复前后对比数据（离线复现，N=20，HTTP 500 `keep-alive`）

| 场景 | `appium-request-watchdog` 线程变化 | 打开 fd 变化 |
|---|---|---|
| **修复前**（N=20 失败且未关闭执行器） | `0 -> 20`（**`+20`**） | `6 -> 26`（**`+20`**） |
| **修复后**（N=20 失败并调用 `close()`） | `0 -> 0`（**`0`**） | `6 -> 6`（**`0`**） |

修复前另测 `N=20` 连接拒绝场景：`active_count: 1 -> 21 (+20)`，`watchdog threads: 0 -> 20 (+20)`。

---

## 5. 测试证据

```bash
uv run pytest tests/test_bounded_appium_connection.py tests/test_driver_lifecycle.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py -q
```

结果：`31 passed in 1.40s`（全绿，含现有墙钟超时语义测试与新增泄漏回归测试）。

---

## 6. 风险与回滚

- **风险**：低。改动局限于 `BoundedAppiumConnection.close()` 与 `container.py` 的两个调用点；无新增日志，不改变超时语义或重试退避策略。
- **未验证项**：真机 Note9 仍离线，未在远端 `192.168.8.103` 部署或观测生产进程 `Threads`/`SOCK_FD` 曲线，留待 PR 合入与验收阶段验证。
- **回滚**：`git revert <commit>` 即可完整回退。
