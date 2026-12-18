# run57 修复报告（驱动读阻塞 + `driver.reinit` 复发 / 事件上下文可观测性）

- 上游巡检：`docs/patrol/run57-patrol-report.md` §11（FS-1 P2 主修复 + FS-2 P3 配套可观测性）；判定 A / P2。
- 分支：`fix/driver-read-timeout`（基于 `origin/main` `7cf8567`）；worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run57-fix`。
- 修复提交：`4055b28`（`fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避`）。
- PR：https://github.com/forchain/UShareIPlay/pull/598 （#598，base=`main`，head=`fix/driver-read-timeout`）。
- 关联 issue：无（本轮巡检发现）。

## 1. 缺陷与根因

### 1.1 FS-1（P2 主修复）驱动读请求阻塞 + `driver.reinit` 在增量窗口复发

**现象**：增量窗口（`12-19 00:31:58–05:08:37`）内 `events.jsonl` 出现 2 组 `driver.reinit.start→ok`：
`00:39:56→00:40:08`（12s）与 `00:44:26→00:44:36`（10s），触发方法均为 `get_page_source`（`recovery.reinitialized {"method":"get_page_source","op":"read","retry":true}`）；
第二组前存在约 130s 读事件停滞（`state.ready` 00:42:16 → 00:44:38，空窗 142s）。连同午夜 `00:06:08→00:12:16`（623s）共 3 组，
`driver.reinit.error` / `recovery.failed` / `recovery.retry_failed` 全文件为 0；恢复无失败、无 W/E/TB，达到 run56 验收阈值（≥2 次/窗口 → P2 判 A）。

**远端只读取证**（`herdr --machine ushare-play-103 pane run w1:pA ...`，未改远端任何文件/服务）：

```text
30852:{"ts": "2026-12-19T00:06:08+08:00", "level": "INFO", "event": "driver.reinit.start", "ctx": {}}
30853:{"ts": "2026-12-19T00:12:16+08:00", "level": "INFO", "event": "driver.reinit.ok", "ctx": {}}
30854:{"ts": "2026-12-19T00:12:16+08:00", "level": "INFO", "event": "recovery.reinitialized", "ctx": {"method": "get_page_source", "op": "read", "retry": true}}
30855:{"ts": "2026-12-19T00:12:16+08:00", "level": "INFO", "event": "recovery.retry", "ctx": {"method": "get_page_source", "op": "read"}}
32744:{"ts": "2026-12-19T00:39:56+08:00", "level": "INFO", "event": "driver.reinit.start", "ctx": {}}
32745:{"ts": "2026-12-19T00:40:08+08:00", "level": "INFO", "event": "driver.reinit.ok", "ctx": {}}
32746:{"ts": "2026-12-19T00:40:08+08:00", "level": "INFO", "event": "recovery.reinitialized", "ctx": {"method": "get_page_source", "op": "read", "retry": true}}
32747:{"ts": "2026-12-19T00:40:08+08:00", "level": "INFO", "event": "recovery.retry", "ctx": {"method": "get_page_source", "op": "read"}}
32869:{"ts": "2026-12-19T00:44:26+08:00", "level": "INFO", "event": "driver.reinit.start", "ctx": {}}
32870:{"ts": "2026-12-19T00:44:36+08:00", "level": "INFO", "event": "driver.reinit.ok", "ctx": {}}
32871:{"ts": "2026-12-19T00:44:36+08:00", "level": "INFO", "event": "recovery.reinitialized", "ctx": {"method": "get_page_source", "op": "read", "retry": true}}
32872:{"ts": "2026-12-19T00:44:36+08:00", "level": "INFO", "event": "recovery.retry", "ctx": {"method": "get_page_source", "op": "read"}}
```

**根因**：

1. **WebDriver 客户端无任何 HTTP 超时**：`src/ushareiplay/bootstrap/container.py:394-454` 的 `_init_driver` 只设置 `adbExecTimeout`（`APPIUM_ADB_EXEC_TIMEOUT_MS = 60_000`，仅约束 Appium 侧单条 adb 命令），
   未配置 Selenium/Appium 客户端 socket 超时；Selenium 4.15.2 `RemoteConnection._timeout` 默认 `socket._GLOBAL_DEFAULT_TIMEOUT`（`RemoteConnection.get_timeout()` 返回 `None`）。
   `src/ushareiplay/adapters/inbound/ui_events/event_manager.py:715-724` `get_page_source()` 直接同步执行 `self.handler.driver.page_source`，
   Appium/UiAutomator2 `/source` 挂起期间状态循环无 `state.*` 输出，直至连接层抛异常才进入恢复（历史 130–255s）。
2. **超时/传输异常不在恢复捕获面内，且触发上下文丢失**：`src/ushareiplay/adapters/outbound/appium/driver_decorator.py:45-54` 只捕获
   `InvalidSessionIdException` / `WebDriverException`；urllib3 读超时抛出的 `ReadTimeoutError` / `MaxRetryError`（`HTTPError` 子类）不经 `WebDriverException` 包装，
   会绕过 `with_driver_recovery`。装饰器也未记录调用起止时间、未把触发方法/读写语义传给重建路径。
3. **`driver.reinit.*` 事件 `ctx` 恒为空、无复发节流/退避**：`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:91-128` 的 `reinitialize()`
   发 `driver.reinit.start` / `driver.reinit.ok` 时 `ctx={}`，无 `duration_ms`、`attempt_index`、触发方法、阻塞耗时；
   连续 reinit 之间无窗口计数与 WARN，`_sleep(self._recovery_delay)` 恒为 1s；失败事件 `driver.reinit.error` 也是 `ctx={}`。

### 1.2 FS-2（P3 配套可观测性）`driver.reinit.*` 事件上下文与读停滞可观测性

同一根因（见上第 3 条）：全部 3 组 `driver.reinit.start`/`ok` 的 `ctx` 均为 `{}`（远端证据见 §1.1），
无法从事件本身判断触发方法、读阻塞时长、重建耗时与短时重复次数；`recovery.reinitialized`/`failed` 只有 `method/op/retry`，
没有 `blocked_s` / `elapsed_s`；读超时触发点无事件级标记。

## 2. 复现证据（本地）

用本地挂起 HTTP 服务模拟 Appium `/source` 不返回，对比基线 `RemoteConnection`（无超时）与修复后连接配置：

```text
$ uv run python - <<'EOF'
... baseline: RemoteConnection(f'http://127.0.0.1:{port}', keep_alive=True) 请求 2.5s 后才响应的端点
... fixed: AppiumConnection(..., init_args_for_pool_manager={'timeout': 0.5, 'retries': False})
EOF
baseline RemoteConnection.get_timeout(): None
baseline (timeout=None) waited 2.51s on a 2.5s-stalled server
fixed (timeout=0.5, retries=False) raised ReadTimeoutError after 0.50s; connections=1
```

另以 `ushareiplay.bootstrap.container._apply_http_timeout(driver, 1.0)` 直接接入同一挂起服务：

```text
raised after 1.01s: ReadTimeoutError; connections=1
```

结论：基线客户端会一直同步等到服务端返回（这里 2.5s 只验证机制，无上限）；修复后单次读在阈值内失败且不触发 urllib3 默认 3 次重试，
异常类型为 `urllib3.exceptions.ReadTimeoutError`（`urllib3.exceptions.TimeoutError` / `HTTPError` 子类），可直接落入既有恢复重试。

## 3. 修复 diff 摘要

改动均在 `AGENTS.md` 铁律范围内（Surgical、Lean/Fail-Fast、Early Return、Logging Policy：仅事件触发时输出）：

- `src/ushareiplay/bootstrap/container.py:150-170`：新增 `APPIUM_HTTP_TIMEOUT_SECONDS = 90.0`（大于 `APPIUM_ADB_EXEC_TIMEOUT_MS` 60s，避免掐断合法慢 adb 命令）与
  `_apply_http_timeout(driver, timeout_seconds)`：为每个 driver 换成 `AppiumConnection(keep_alive=..., init_args_for_pool_manager={"timeout": timeout_seconds, "retries": False})`。
  原因：Selenium 4.15 只有进程级 `RemoteConnection.set_timeout` 且 urllib3 默认对读超时重试 3 次（实测 1s 阈值耗时 4.02s）；换成按 driver 的连接可独立计时并关闭重试，1s 阈值实测 1.01s 失败且只建 1 条连接。
- `src/ushareiplay/bootstrap/container.py:471-475`：`_init_driver` 在 `webdriver.Remote(...)` 成功后立即 `_apply_http_timeout(...)`，
  读取 `appium.http_timeout`（默认 90）；`reinitialize_driver(self, **kwargs)` 透传触发上下文到 `DriverLifecycle.reinitialize`。
- `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:27-28,31-56,97-171`：
  - `reinitialize(*, trigger_method, op, blocked_seconds)`；
  - `driver.reinit.start` ctx：`trigger_method` / `op` / `blocked_seconds` / `attempt_index`；10 分钟内（`REINIT_REPEAT_WINDOW_SECONDS = 600.0`）`attempt_index >= 2` 时 `level="WARNING"` 并线性延长等待 `recovery_delay * attempt_index`（首次仍为原 1s，不削弱首次恢复）；
  - `driver.reinit.ok` ctx 追加 `duration_ms`；`driver.reinit.error` ctx 追加 `duration_ms` / `error`；注入 `clock` 便于测试。
- `src/ushareiplay/adapters/outbound/appium/driver_decorator.py:1-12,47-105`：
  - 捕获 `urllib3.exceptions.HTTPError`（覆盖读超时/连接中断），超时（`urllib3.exceptions.TimeoutError`）先发 `driver.request_timeout` WARNING（`method`/`op`/`elapsed_s`），再走既有恢复；
  - 传入 `trigger_method=f.__name__`、`op`、`blocked_seconds` 给 `reinitialize_driver`；`recovery.reinitialized` / `recovery.failed` ctx 追加 `blocked_s` / `elapsed_s`；读写重试策略不变。
- `src/ushareiplay/core/runtime_context.py:16`：`reinitialize_driver: Callable[..., bool]`。
- `config.yaml:718-719`、`docs/config.md:79`：新增 `appium.http_timeout: 90` 与文档（仅真实生效键）。
- 测试：
  - `tests/test_driver_lifecycle.py`：结构化 ctx / `duration_ms`、重复 reinit 的 `attempt_index`、WARN、线性退避与窗口过期复位、失败事件 ctx；
  - `tests/test_driver_decorator_runtime_context.py`：可控时钟下 `blocked_s`/`elapsed_s`、`trigger_method` 透传、`ReadTimeoutError` 触发 `driver.request_timeout` + 既有单次读重试、失败事件耗时；
  - `tests/test_app_controller_bridge_reuse.py`：`_init_driver` 默认/配置化 `http_timeout` 与 `retries=False` 接线；
  - `tests/test_event_manager_runtime_context.py`：假恢复上下文适配新关键字参数。

## 4. 测试结果（真实输出）

```text
$ uv run pytest -q tests/test_driver_lifecycle.py tests/test_driver_decorator_runtime_context.py tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py tests/test_runtime_context.py tests/test_event_manager_runtime_context.py
36 passed in 0.75s
```

```text
$ uv run pytest -q
3318 passed in 290.46s (0:04:50)
```

- ruff（`uvx --python 3.13 --isolated ruff check <改动文件>`）：仅有本次未改动行的既有告警（`S110` try/except/pass、`I001` 既有 import 排序、`F401` 既有 `Iterable` 未使用）；本次新增逻辑行无新增告警类别。
- 未访问远端修改任何文件、未重启服务、未投递机器人命令、未部署、未合并 PR。

## 5. 遗留风险与未验证项

- **真机验证待下游 `run57-accept` 部署后执行**（本轮本地无真机，仅本地挂起服务复现 + 单测）：
  - `grep -nE '"event": "(driver\.reinit|recovery\.)"' artifacts/<run>/events.jsonl`：`driver.reinit.start` 计数下降/消失；若发生单次 reinit，`recovery.failed` / `driver.reinit.error` / `recovery.retry_failed` = 0；
  - `driver.reinit.start/ok` 的 `ctx` 非空，含 `trigger_method/op/blocked_seconds/duration_ms/attempt_index`；`recovery.reinitialized/failed` 含 `blocked_s/elapsed_s`；
  - `state.ready` 异常长空窗消失或显著缩短（单次阻塞上限 90s，对比历史 130–255s）；`/info`、`/playlist` 命令 `command.result success:true`；Appium `/status` HTTP 200。
- **阈值取舍**：`http_timeout: 90` 保守大于 `adbExecTimeout` 60s（避免 `#570` 放宽的慢 adb 命令被客户端提前掐断）与正常 `/source`（约 2s 事件节奏），
  但单次挂起仍可能阻塞状态循环至多 90s；如需更短可在 `config.local.yaml` 覆盖 `appium.http_timeout`（本地覆盖机制既有）。
- **作用面**：超时作用于该 driver 的所有 WebDriver HTTP 请求（不仅 `/source`，因为 Selenium 4.15 无按请求超时 API）；90s 保守值降低误伤，但仍需部署后观察慢操作（截图/adb shell/长滑屏）无早退。
- **未改**：`event_manager.py:682` 的 `_wait_page_source_ready_async` 直接读 `driver.page_source` 不在 `with_driver_recovery` 内（仅未知页恢复分支，仍受同一 HTTP 超时约束但不会触发 reinit，语义未改）；
  `seat_panel_driver.py:149-170` / `seat_panel_reader.py:198-211` stale 处理按 §11 不列入必改（00:13:01 stale TB 未复发）。
- **Appium/UiAutomator2 侧 `/source` 挂起根因在仓外**：本次只做客户端有界超时、恢复入口与可观测性/节流，未改变设备侧挂起机理；若上线后 `driver.reinit.start` 仍高频出现，需进一步查设备/Appium 侧（不在本修复范围）。
- 报错事件 `driver.reinit.error` 的 `error` 仅写 `str(e)`（无 traceback/页面内容），控制事件体积；`recovery.retry_failed` 既有 traceback 字段未改。

请协调者关闭本 agent（run57-fix）。
