# UShareIPlay run75 修复报告

- **轮次**：run75（Run `run_5da30fde05a1`）
- **分支**：`run75-fix`（基线 `3081bc5a`）
- **上游报告**：`docs/patrol/run75-health-report.md`、`docs/patrol/run75-patrol-report.md`（只读引用自巡检主控）
- **方法**：systematic-debugging（取证 → 根因定位 → 红灯测试 → 最小修复 → 回归验证）

---

## 1. 必修项修复明细

### 1.1 `_init_driver:474/492` 在 Appium 持续不可达时以固定 ~25s 周期无限刷屏多行 ERROR 模板

- **现象（已证实）**：
  - `2026-12-24 05:50:26 .. 09:17:43`（3h 27m 17s）连续输出 **500 次** `[E]_init_driver:474 - Appium 连接检测失败`（每次附带完整多行【排查建议】模板）。
  - 间隔分布：`first10` `[13, 13, 15, 15, 17, 18, 19, 19, 21, 21]s` → `last10` `[25, 24, 25, 25, 25, 24, 26, 24, 25, 24]s`（锁定 ~25s 固定周期）。
  - `events.jsonl` 累计产生 **2,030** 条非 INFO（`driver.reinit.error: 510` / `recovery.failed: 510` / `driver.reinit.start: 510` / `driver.request_timeout: 500`）。
- **取证与根因（`file:line`）**：
  1. `src/ushareiplay/adapters/outbound/appium/driver_decorator.py:45-75`：`with_driver_recovery` 在每次 UI 操作抛出 `WebDriverException` / `Urllib3HTTPError` 时触发 `context.reinitialize_driver()`。
  2. `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:29,124-126,140`：`REINIT_REPEAT_WINDOW_SECONDS = 600.0` 滑窗内累积 `attempt_index`，线性退避 `recovery_delay * attempt_index`（默认 `1.0 * attempt_index`）。每次连接拒绝约 1s，稳态均衡满足 `600s / (sleep + 1s) ≈ attempt_index`，锁定在 `attempt_index ≈ 24`（**~25s 固定周期**）。
  3. `src/ushareiplay/bootstrap/container.py:474,492`：`_init_driver()` 两个失败分支每次都无去重、无节流地打印完整多行 `ERROR` 诊断模板。
- **修复方式**：
  1. **`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py`**：
     - 新增常量 `REINIT_MAX_BACKOFF_SECONDS = 120.0` 与实例计数 `_consecutive_failures`。
     - `initialize()` / `reinitialize()` 成功时清零 `_consecutive_failures`；`reinitialize()` 失败时递增。
     - 当 `_consecutive_failures > 0` 时改用指数退避 `min(recovery_delay * 2**consecutive_failures, max_backoff)`（`1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64 -> 120 -> 120...` 秒）；成功后的首次窗口内重复仍保持原有线性退避，不破坏既有契约。
     - 估算 3h 27m（12,437s）停机期间重试次数由 **~500 次**降至 **~103 次**（降幅约 80%），恢复时最多等待 120s 自动重连。
  2. **`src/ushareiplay/bootstrap/container.py`**：
     - 在 `AppContainer.__init__` 增加 `_last_init_error_sig: Optional[str] = None` 和 `_suppressed_init_errors: int = 0`。
     - 提取 `_log_init_driver_failure(label, detail)`：签名键为 `f"{label}:{first_line}"`。
       - 仅在首次失败或失败签名变化时打印完整多行 `ERROR` 模板（保留原格式字符串 `"Appium 连接检测失败:\n%s"` / `"初始化 Appium Remote Driver 失败:\n%s"`）。
       - 连续相同失败签名仅递增 `_suppressed_init_errors` 并静默返回。
       - 签名切换或恢复成功时，若 `_suppressed_init_errors > 0`，输出 **1 条 `INFO`** 汇总抑制次数并重置状态。
- **测试证据**：
  - `tests/test_driver_lifecycle.py::test_consecutive_reinitialize_failures_back_off_exponentially_with_cap`：验证红灯 → 修复后绿灯（`sleeps == [1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 120.0, 120.0]`，恢复后重置为 `1.0`）。
  - `tests/test_app_controller_driver_subscribers.py::test_init_driver_deduplicates_repeated_failure_logs_and_summarizes_on_recovery`：验证红灯 → 修复后绿灯（连续 3 次 `Connection refused` 仅 1 条 `ERROR`；切换为会话错误输出 1 条抑制摘要 + 1 条新 `ERROR`；恢复成功输出 1 条恢复摘要并重置状态）。

---

## 2. 任务 §1.1 与 §1.2 具体问题回答

### §1.1 `appium.sh` 启动链路复核

1. **`adb connect` 到底有没有执行？**
   - **执行了。** `appium.sh:222-224` 在启动 `appium` 前调用 `adb_connect_once "$DEVICE_ENDPOINT" "$RECONNECT_CONNECT_TIMEOUT_SECONDS"`；按 ADR-0014 / PR #616 设计（且有 `tests/test_appium_script.py::test_initial_connect_failure_does_not_block_appium_launch` 守护），首次连接失败仅打印 `[adb-watchdog] initial connect failed: endpoint=... (continuing)`，不退出脚本，由 `watchdog_loop` 后续负责重连。
   - 本轮 `09:17:49` 在 `w1:p1` 重启 `bash ./appium.sh` 时未打印 `initial connect failed`，`09:18:22` 复核 `goldens-galaxy-note9.tail70818.ts.net:5555` 已处于 `device` 状态。
2. **为什么今天 `05:50:15..05:50:26` `appium.sh` 退出了？**
   - 据 `run75-health-report.md §3.1`，`w1:p1` 在 `DELETE /session/... 404` 后输出 **`Terminated`** 并退回 zsh，而非 `appium.sh` 因 `adb connect` 失败主动退出。`watchdog_loop` 为 `while true` 循环不会自行退出，判断为外部 SIGTERM（具体发信号方未验证）。
3. **本轮是否修改 `appium.sh`？**
   - **未修改。** 巡检报告 §7 未将 `appium.sh` 列入必修项（`Terminated` 归入 `OBS-1`）；若把首次 `adb connect` 失败改为 fail-fast 退出，会直接违反 ADR-0014 / PR #616 设计并破坏既有单测 `test_initial_connect_failure_does_not_block_appium_launch`。

### §1.2 周期性 `_init_driver:474` ERROR 循环复核

1. **是哪个重试循环在驱动它？间隔 25s 是哪来的？**
   - `with_driver_recovery`（`driver_decorator.py:45-75`）→ `DriverLifecycle.reinitialize()`（`driver_lifecycle.py:29,124-126,140`）。`REINIT_REPEAT_WINDOW_SECONDS = 600.0` 滑窗内 `attempt_index` 达到稳态 ~24，线性退避 `1.0 * 24 + ~1s connect refused = ~25s`。
2. **在 Appium 已恢复的情况下，这个循环还会不会周期性打？**
   - **不会。** 它是失败驱动而非无差别周期打印。`run75-health-report.md` 证实 `09:18:17` 自动重连成功后至 `09:28:12` `_init_driver` 错误数为 **`0`**。但停机期间它会以 ~25s 固定间隔无限循环刷屏，违反 `AGENTS.md` 日志静默/降噪要求。
3. **失败诊断模板（三行【排查建议】）是不是每次都全量打印？**
   - **是。** 修复前 `container.py:474` 与 `492` 每次失败都全量打印多行模板。修复后仅在首次失败及失败签名变化时全量打印，连续相同失败静默计次并在签名变化/恢复时汇总 1 条 `INFO`。

---

## 3. 测试与验证记录

- **定向测试（红灯验证）**：
  - `uv run pytest tests/test_driver_lifecycle.py tests/test_app_controller_driver_subscribers.py -k "consecutive_reinitialize or deduplicates_repeated" -v` → 2 failed（符合预期）。
- **定向 + 相关测试（修复后）**：
  - `uv run pytest tests/test_driver_lifecycle.py tests/test_app_controller_driver_subscribers.py tests/test_appium_script.py -v` → **39 passed** in 4.21s。
- **全量测试（首轮）**：
  - `uv run pytest -q` → **3,396 passed, 8 failed** in 5m18s。8 个失败均在 `tests/test_app_controller_bridge_reuse.py`（其 `_controller()` 测试桩通过 `__new__` 跳过 `__init__`，缺少新增的 `_last_init_error_sig` / `_suppressed_init_errors` 字段）。
- **回归验证（补齐测试桩后）**：
  - `uv run pytest tests/test_app_controller_bridge_reuse.py tests/test_driver_lifecycle.py tests/test_app_controller_driver_subscribers.py tests/test_appium_script.py -v` → **47 passed** in 6.51s（含上述 8 个原失败用例）。

---

## 4. 本轮不修的观察项

- **OBS-1**：`w1:p1` 的 `appium.sh` 在 `05:50:15..05:50:26` 收到外部 `Terminated` 退出（具体发信号方未验证），需持续留意。
- **OBS-2**：`12-24 16:00 radio_16` 自然触发验证（#621 拆分房名 `听歌｜猜你喜欢` + `沉浸刷歌`）。
- **OBS-3**：`12-23 22:21:49` 座位身份冲突幽灵复现 1 次（`Chainer` `[1, 9]`），已自愈。
- **OBS-4**：`12-23 21:00 keyword_21` 因 QQ 音乐 `search_box`/`search_entry` 未找到失败 1 次。

## 5. 未验证项

- 本阶段严格遵守只读远端原则，未在 `192.168.8.103` 上实机部署与验证长停机场景下的退避节奏及抑制汇总日志（交由下游验收/部署节点确认）。
