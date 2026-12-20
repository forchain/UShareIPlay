# run63 修复报告（驱动恢复链有界化 M1、playback 缓存 None 保护 M2、Appium 诊断分支 M3）

- 上游巡检：`docs/patrol/run63-patrol-report.md` §7.1/§7.2（判定 **A**）；`docs/patrol/run63-health-report.md`。
- run id：`run_a0ff92a9d953`；轮次：run63（2026-12-20）。
- 分支：`fix/run63-patrol-recovery`（基于 `efc015e`，本 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run63-fix`）。
- 代码 head commit：`2bb3cb1e37122e14ffd595e9bf58ac7bd6539fe8`（本报告为同分支第二个提交）。
- 关联 issue（按仓库规范新建，labels=`bug` + `ready-for-agent`，assignee=`forchain`）：
  - **#602** — M1：driver 读超时恢复链长阻塞（旧 driver `quit()` 无界等待、会话创建无客户端超时、timeout→reinit 无阶段观测）
  - **#603** — M2：`update_playback_info_cache` 未保护 `get_playback_info()` 返回 `None`，抛 TypeError Traceback
  - **#604** — M3：`diagnose_connection_error` 把 Appium server-side 设备/ADB 错误误报为无法连接 Appium 服务器
- PR：**未创建**（按流程留给下一阶段 PR worker；PR 正文需含 `Closes #602`、`Closes #603`、`Closes #604`）。
- 远端：本阶段未访问部署机 `192.168.8.103`、未部署、未合并到 main、未 force push、未改 `config.yaml`/`config.local.yaml`/`appium.sh`、未清理遗留物。`gh` 活跃账号已是 `forchain`（与 `origin` 用户名一致）。
- 判定依据：本轮无 open issue（巡检 §4 为空）；命中项为观察项 W2/W4 升级 + 当前构建新发 Traceback + 误导诊断（异常驱动），故先立 #602/#603/#604 再修复。

---

## 1. 方法：`/systematic-debugging` 记录（复现 → 根因 → 假设 → 验证）

三条问题均先读巡检证据与源码、再用可复现脚本/单测验证，未凭猜测直接改。

### 1.1 M1（#602）driver 读超时 → reinit 恢复链长阻塞（W2/W4）

**Phase 1 证据/复现（来自巡检 + 源码追踪）**

- 官方 C 段 09:08–09:14：`driver.request_timeout`（`get_page_source` / `op=read` / `elapsed_s=90.09`）→ attempt 1 `duration_ms=151820` 失败 → attempt 2/3 约 62–63s 失败 → attempt 4 成功；`state.ready` gap **447s**（无暂停）。
- 复检 10:17–10:23：`driver.request_timeout`（`get_current_song_info` / `elapsed_s=105.859` **> `config.yaml:719 http_timeout: 90`**）→ `driver.reinit.start` 出现在 10:22:56（相隔 353s、期间无事件）→ attempt 1 失败 10,224ms → attempt 2 成功 13,913ms；`state.ready` gap **492s**。
- 源码逐段核对：
  - `driver_lifecycle.py:137`（修复前）：`reinitialize()` 对旧 driver 同步调用无界 `self._driver.quit()`。触发源是读超时/会话失效（`driver_decorator.py:51`），旧 driver 的 `quit()` 会再走一次 WebDriver HTTP DELETE，再次等满 `http_timeout=90s`，正是 attempt 1 比后续 attempt 多出的约 90s（151.8s ≈ 90s quit + 60s Appium `adbExecTimeout` 失败）。
  - `container.py:462-474`（修复前）：`_init_driver()` 先用字符串 URL 调 `webdriver.Remote(...)` 建会话，之后才 `_apply_http_timeout()`。**会话创建本身没有任何客户端超时**（selenium `RemoteConnection` 默认无限 + urllib3 默认重试）；且 `_apply_http_timeout` 只传 float `timeout=90`，urllib3 将其转成 `connect=90, read=90, total=None`——慢连接会额外吃掉一个完整 connect 预算，使单次请求超过 90s。
  - `driver_decorator.py:59-68`（修复前）：`emit("driver.request_timeout")` 后紧接 `reinitialize_driver`，两者之间除 `Observability.emit`（同步 append `events.jsonl`）外无锁/无 sleep/无线程；现有 ctx（`elapsed_s` 与 `duration_ms`）只能反推 353s 空档，无法区分“检测→派发”与“reinit 执行”阶段。

**Phase 2 对照**

- 参考 `tests/test_driver_lifecycle.py`、`tests/test_app_controller_bridge_reuse.py` 的既有契约：`reinit` ctx 保留 `attempt_index`/`blocked_seconds`/`duration_ms`；`_init_driver` 必须对所有新 driver 套上界（含 directConnect 替换后的执行器）。
- 验证 urllib3 2.0.7 `Timeout` 语义：`Timeout.from_float(90)` → `total=None, connect=90, read=90`；`Timeout(total=90, connect=90, read=90)` 在连接耗掉 T 秒后把 read 预算降为 `min(90, 90-T)`（源码 `urllib3/util/timeout.py` `read_timeout`、`connectionpool.py:461-533`）。
- 验证本地 AppiumConnection 实验：hanging server `ReadTimeoutError` 1.01s（timeout=1.0）；连接拒绝抛 `NewConnectionError`；server-side W3C 错误在 `webdriver.Remote` 抛 `SessionNotCreatedException`（带 `msg`/`stacktrace`）——为 M3 分类提供依据。

**Phase 3 假设**

- H1：attempt 1 的 151.8s 由“旧 driver 无界 quit + factory 60s”构成；给 quit 加有界超时会把它压到约 60s（并让 cleanup 有界退出）。
- H2：会话创建与后续读请求都在同一个 `_init_driver` 路径创建，预先装上有界 `AppiumConnection` 可让 `webdriver.Remote` 和 reinit 新 driver 都 ≤ `http_timeout`（总预算）。
- H3：353s 空档不在 wrapper 的同步代码路径内；补 `dispatch_s` 阶段字段后，未来样本可区分“emit/timeout 段被拖慢”（`dispatch_s` 大）与“reinit 内部耗时”（`duration_ms` 大）。

**Phase 4 验证（前后对照实测见 §4）**

- `BEFORE` 旧 `DriverLifecycle`（`git show HEAD:...`）对 `quit()` 阻塞 0.5s 的假 driver：`reinitialize` 耗时 **0.510s**；`AFTER`（`quit_timeout=0.05`）：**0.053s**，工厂照常重建并 `reinit_ok=True`。
- `BEFORE` float timeout：`total=None, connect=90.0, read=90.0`；`AFTER`：`total=90.0, connect=90.0, read=90.0, retries=False`。
- 单测覆盖（见 §3）：hanging quit 有界 / 90s 超时后锁释放 / 无无限重试 / `state.ready` 间隔有界 / 会话创建与 reinit 新 driver 仍带总预算。
- 353s 空档：无法在本阶段访问远端原始日志进一步定位，保持【待查】；已补阶段观测字段（见 §2）。

### 1.2 M2（#603）`update_playback_info_cache` 的 None TypeError

**Phase 1 证据/复现**

- 巡检：10:23:06 主日志 `[E]update_playback_info_cache:63` Traceback `TypeError: 'NoneType' object does not support item assignment`（`Traceback` 0→1）；10:25:47 `[W]send_playing_message:134 Failed to get song info: 'NoneType' object does not support item assignment`。
- 源码调用链：`broadcaster.py:58` `info = self.music_manager.get_playback_info()` → `music_manager.py:263-264` 直接返回 `get_current_song_info()` → `music_manager.py:219` `@with_driver_recovery(op="read")`，recovery 失败时装饰器返回 `None`（`driver_decorator.py` 失败/重试失败分支）→ `broadcaster.py:60` 对 `None` 执行 `info['state'] = None` 抛 TypeError，被 `:63` 记成 E+Traceback，`str(e)` 进入缓存 error，再由 `send_playing_message:134` 输出误导 W。
- 复现（旧文件加载自 `git show HEAD`）：`cache={'error': "'NoneType' object does not support item assignment", ...}`、`errors=1`、日志含 `Traceback`；告警文本即 `Failed to get song info: 'NoneType' object does not support item assignment`。

**假设/验证**

- 在边界把非 dict 归一为已知错误缓存（不抛异常、不打 Traceback），正常 dict 的 `state` 清除逻辑不变，`send_playing_message` 只在状态变化时输出一次清晰 W。
- `AFTER`：`cache={'error': 'Failed to get playback info', 'song': 'Unknown', 'singer': 'Unknown', 'album': 'Unknown', 'state': None}`、`errors=0`、无 `Traceback`；告警为 `Failed to get song info: Failed to get playback info` 且仅一次。

### 1.3 M3（#604）`diagnose_connection_error` 误导诊断

**Phase 1 证据/复现**

- 巡检：09:11–09:13 / 10:23 `_init_driver:467` 输出「无法连接到 Appium 服务器」；实际 Appium PID 未变、`/status` 200 `ready:true`，异常为 Appium W3C `SessionNotCreatedException`/`UnknownError`（`adb ... getprop ro.build.version.release timed out after 60000ms`）。
- `network_bridge.py:54-85` 对所有异常固定输出连接失败与监听排查建议。
- 本地复现：`SessionNotCreatedException("... adb shell getprop ... timed out after 60000ms")` → `BEFORE` 首行 `[网络连接诊断] 无法连接到 Appium 服务器 (...)`。

**假设/验证**

- 仅当异常是连接级（`OSError`/`ConnectionError`/urllib3 连接错误）才走原连接诊断；Appium/W3C server-side 错误（selenium `WebDriverException` 子类，带 `msg`/`stacktrace`）走设备/ADB 诊断。
- 架构护栏 `tests/test_architecture_boundaries.py` 禁止 `adapters/outbound/system` 导入 `selenium`，因此用异常形状（`hasattr(exc, "msg") and hasattr(exc, "stacktrace")`）判定，不引入违规 import。
- 验证：`AFTER` 首行 `[Appium 会话诊断] Appium 服务器已响应 (...)...`，不含「无法连接到 Appium 服务器」/「请确认 Appium 服务是否已在目标地址」；连接级异常（`OSError(65)`、`ConnectionError`）仍保留原连接文案与 macOS 本地网络分支；既有测试全绿。

---

## 2. 修复 diff 摘要（Surgical，最小改动）

- `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py`
  - 新增 `REINIT_QUIT_TIMEOUT_SECONDS = 5.0` 与构造参数 `quit_timeout`；`reinitialize()` 用 `_quit_bounded()`（daemon 线程 + `Event.wait(quit_timeout)`）替换无界 `self._driver.quit()`。保留 `_reentry` 单飞、`attempt_index`、线性退避、`driver.reinit.start/ok/error` ctx。
  - 未改 `shutdown()`（本轮范围外）。
- `src/ushareiplay/adapters/outbound/appium/driver_decorator.py`
  - 异常捕获时记录 `detected_at`，在 `driver.request_timeout` 事件发出后、调用 `reinitialize_driver` 前计算 `dispatch_s`，加入 `recovery.reinitialized`/`recovery.failed` ctx（保留 `blocked_s`/`elapsed_s`/`retry`/`error`）。用于观测 353s 空档位于“检测→派发”还是“reinit 执行”。
- `src/ushareiplay/bootstrap/container.py`
  - 新增 `_bounded_http_pool_args(timeout_seconds)`：`urllib3.util.Timeout(total=timeout, connect=timeout, read=timeout)` + `retries=False`（connect + read 共享一个总预算）。
  - `_apply_http_timeout()` 改用上述参数；`_init_driver()` 先构造同样有界的 `AppiumConnection(server_url, keep_alive=True, ...)` 作为 `webdriver.Remote(command_executor=...)` 传入（会话创建本身有界），`directConnect` 可能替换执行器后再 `_apply_http_timeout` 兜底。reinit 复用同一 `_init_driver` 工厂，新 driver 同样有界。
  - 未改 `config.yaml` 的 `http_timeout: 90`（保持 `> adbExecTimeout 60s` 的既有设计）。
- `src/ushareiplay/modules/playback/broadcaster.py`
  - `update_playback_info_cache()`：`if not isinstance(info, dict)` 时直接写入已知错误缓存（`error='Failed to get playback info'`，`song/singer/album='Unknown'`，`state=None`）并返回；不执行 `info['state'] = None`，不打日志/Traceback；dict 路径保持不变。
- `src/ushareiplay/adapters/outbound/system/network_bridge.py`
  - 新增 `_is_webdriver_server_error()`（W3C 错误形状判定，无 selenium import）；`diagnose_connection_error()` 分流出设备/ADB 会话诊断文案，连接级分支原样保留。
- **未改**：`invite_user_to_seat` / `_auto_invite_to_isolated_desk` / `seat_panel_driver`（W1 未复现，不做无样本改动）；Timer 线程（W3 未命中；仅新增特征回归测试）；`ui_lock` 语义；`up`/`left` 方向语义。未引入 `getattr(obj, "attr", default)` 兜底、未在轮询/扫描路径新增日志、未写无要求兼容层。

### 2.1 关于“退避/限制连续恢复尝试”的决策（巡检 §7.2 item 2 的“考虑”项）

- 结论：**不新增 attempt cap，也不加大现有线性退避**，理由：
  1. 09:08 事故正是在 attempt 4 成功恢复；限制尝试次数会推迟恢复并**拉长 W4 的 `state.ready` 空窗**，与修复目标相反。
  2. 失败后下一次 reinit 由主循环对失效 driver 的下一次调用驱动（每轮一次 attempt）；即使限制 attempt，循环仍会每秒撞失效 driver 且 `page_source=None` 时不发 `state.ready`，空窗不会消失，反而可能退化为高频失败事件。
  3. 本轮已消除 attempt 1 的约 90s 无效等待（从 151.8s 级降到 ~60s 级），并把单次 WebDriver 请求收紧为一个 `http_timeout` 总预算；剩余 ~60s/attempt 是 Appium 侧 `adbExecTimeout=60s`（设备链路故障时固有），不能靠客户端缩短而不影响合法慢 adb 命令。
  4. 巡检 §7.3 的观测项（`recovery.failed`/`recovery.retry_failed` 计数）依赖现有 ERROR 事件，故保留现有事件级别与计数口径；多次失败 ERROR 的“风暴”作为残余风险在 §6 记录，不在本轮引入降级或去重。
- 说明：`duration_ms`/`attempt_index`/`blocked_seconds`/`dispatch_s`/`elapsed_s` 已足够在下一轮区分“设备线路慢”与“恢复链放大”。

---

## 3. 测试与实测数字

### 3.1 新增回归用例（共 10 个）

| 覆盖项 | 文件 | 用例名 |
|---|---|---|
| W1/W2（90s 超时 + hanging quit 有界 + 释放 ui_lock + 重试成功） | `tests/test_driver_decorator_runtime_context.py` | `test_read_timeout_with_hanging_quit_is_bounded_and_releases_ui_lock` |
| W1/W2（90s 超时 + recovery 失败：单次有界 attempt、无无限重试、释放 ui_lock） | `tests/test_driver_decorator_runtime_context.py` | `test_failed_recovery_makes_single_bounded_attempt_and_releases_ui_lock` |
| W4（长耗时 UI 操作后 `state.ready` 间隔有界 <300s） | `tests/test_driver_decorator_runtime_context.py` | `test_state_ready_gap_stays_bounded_after_long_driver_timeout` |
| Hanging old driver `quit()` 约束 | `tests/test_driver_lifecycle.py` | `test_reinitialize_bounds_a_hanging_old_driver_quit` |
| 会话创建本身受 `http_timeout` 约束 | `tests/test_app_controller_bridge_reuse.py` | `test_init_driver_bounds_session_creation_request` |
| reinit 重建 driver 仍受 `http_timeout` 约束 | `tests/test_app_controller_bridge_reuse.py` | `test_reinitialize_applies_bounded_http_timeout_to_rebuilt_driver` |
| 连接级 vs server-side 诊断分支 | `tests/test_network_bridge.py` | `test_diagnose_connection_error_server_side_w3c_error_is_device_diagnosis` |
| M2：None 不抛异常、无 Traceback/ERROR、缓存含 error | `tests/state/test_playback_broadcaster.py` | `test_update_playback_info_cache_handles_none_without_traceback` |
| M2：`send_playing_message` 一次清晰 W、无 NoneType 文案 | `tests/state/test_playback_broadcaster.py` | `test_send_playing_message_reports_none_info_once_with_clear_message` |
| W3：事件循环阻塞跨整点后逾期 Timer 立即补触发、队列不丢 | `tests/test_timer_pause.py` | `test_overdue_timer_fires_immediately_after_event_loop_unblocks` |

- 同步更新的既有测试（仅契约变化，无行为弱化）：
  - `tests/test_driver_decorator_runtime_context.py`：3 个既有 ctx 测试补充 `dispatch_s` 阶段字段（并多给一个 monotonic tick）。
  - `tests/test_app_controller_bridge_reuse.py`：timeout 断言从 float 字典改为 `Timeout(total/connect/read)` 断言；`_patch_driver_remote` 兼容 `command_executor` 为 `AppiumConnection` 对象（仍记录 `_url` 文本）。

### 3.2 实测命令与结果

```text
$ cd /Volumes/Data/orca/workspaces/UShareIPlay/run63-fix
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest -q \
    tests/test_driver_lifecycle.py tests/test_driver_decorator_runtime_context.py \
    tests/state/test_playback_broadcaster.py tests/test_network_bridge.py \
    tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py \
    tests/test_architecture_boundaries.py tests/test_timer_pause.py
99 passed in 3.19s

$ PYTHONPATH=src .../pytest -v <上述 6 个改动/新增测试文件>
60 passed in 2.07s

$ PYTHONPATH=src .../pytest -q        # 全量回归
3352 passed in 318.61s (0:05:18)
# 通过 3352 / 失败 0 / 跳过 0

$ git diff --check
# 无输出（无空白错误）
```

- 全量回归的数字：**通过 3352、失败 0、跳过 0**（318.61s）。
- 本机实测（非真机）：`_bounded_http_pool_args(1.0)` 对本地 hanging HTTP 服务 `ReadTimeoutError` 1.00s；正常 200 响应正常返回；`SessionNotCreatedException` 走设备/ADB 诊断分支。

---

## 4. 复现验证：修复前 observed vs 期望 vs 修复后 observed

| 项 | 修复前 observed | 期望 | 修复后 observed |
|---|---|---|---|
| M2 `get_playback_info()` 返回 None | `info['state']=None` 抛 `TypeError: 'NoneType' object does not support item assignment`；ERROR 日志含 Traceback；缓存 `error` 即该 TypeError；W 文案同 | 不抛异常、无 Traceback/ERROR；缓存含明确 error；`send_playing_message` 一次清晰 W | 缓存 `{'error': 'Failed to get playback info', 'song': 'Unknown', 'singer': 'Unknown', 'album': 'Unknown', 'state': None}`；errors=0、无 Traceback；W=`Failed to get song info: Failed to get playback info`（仅 1 次） |
| M3 `SessionNotCreatedException`（adb getprop 超时） | 首行 `[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): ...` | 识别为 Appium 已响应、设备/ADB 链路问题；不再提示“无法连接 Appium” | 首行 `[Appium 会话诊断] Appium 服务器已响应 (http://192.168.8.103:4723)，但会话创建/命令失败: ...`；不含原误导句；连接级 `OSError(65)` 仍保留原连接诊断 |
| M1 hanging old driver `quit()` | `reinitialize` 同步等待完整 quit（演示中 0.5s 阻塞 → elapsed **0.510s**；生产 09:08 attempt 1 **151.8s**） | 有界退出（≤ `quit_timeout`），随后正常重建/重试 | `quit_timeout=0.05` 演示 elapsed **0.053s**，`reinit_ok=True`；单测中 hanging quit（10s wait）下 `reinitialize` <0.5s、成功路径重试返回 `ok`、失败路径仅 1 次 attempt 返回 None、`ui_lock` 释放 |
| M1 单请求超时预算 | float 90 → `total=None, connect=90, read=90`（connect+read 可超 90s；复检 105.859s） | 单请求共享一个 `http_timeout` 总预算（+小容差），含会话创建与 reinit 新 driver | `Timeout(total=90, connect=90, read=90)` + `retries=False`；`webdriver.Remote` 收到该 `AppiumConnection`；reinit 后新 driver 仍有界 |
| W4 `state.ready` 间隔 | 09:08 无暂停 gap **447s**；复检 **492s**（含 attempt 1 的额外 ~90s quit 等待） | 90s 超时 + 有界恢复后的间隔有界（<300s），不被 quit 等待放大 | 单测模拟 90s 超时 + hanging quit：`state.ready` gap **90.1s（≤92s，<300s）**，`ui_lock` 释放 |
| W3 逾期 Timer | （本轮未命中；代码路径核查：阻塞解除后下一次循环立即用当前时钟比较 `now >= next_trigger`） | 阻塞跨整点后恢复下一拍立即触发，队列不丢 | `test_overdue_timer_fires_immediately_after_event_loop_unblocks` 通过：释放后 1s 内入队，`/keyword run 专注` 仅 1 条、`sleep_exempt=True`、repeat 推进到未来日期 |

---

## 5. 353s 空档（10:17:03 `driver.request_timeout` → 10:22:56 `driver.reinit.start`）分析

- 代码路径核对：`with_driver_recovery` 在 `emit("driver.request_timeout")` 与 `context.reinitialize_driver(...)` 之间无锁、无线程等待、无 sleep、无重试循环；`DriverLifecycle.reinitialize` 在 `emit("driver.reinit.start")` 之前仅有 `_reentry` 布尔判断与 `_recent_reinits` 列表过滤。唯一同步 I/O 是 `Observability.emit` 向 `events.jsonl` append 一行，以及 `emit` 本身若阻塞会冻结同线程的事件循环（与“期间无任何事件/主日志”现象一致）。
- 现有 ctx 已可推导：`recovery.failed` `elapsed_s=471.802` − `blocked_s=105.859` − reinit `duration_ms=10224` ≈ **355.7s**，即空档发生在“异常检测/事件落盘 → reinit 启动/执行”段。
- 本阶段无法访问远端原始日志/系统负载，**未能确认根因**（可能为外部主机/磁盘 I/O 或调度停顿，也可能与巡检同期本机分析脚本扫 1440 个 artifacts 的磁盘争用有关——仅推断，未证实）。
- 本轮做的可观测性改进：新增 `dispatch_s`（检测→调用 reinit 阶段耗时）。下一轮若再现，可直接判断是“timeout 事件落盘段被拖慢 / 外部暂停”（`dispatch_s` 接近空档）还是“reinit 内部耗时”（`duration_ms` 大，或两者之差落在 `reinitialize` 内部）。该字段不新增日志、不改轮询路径。

---

## 6. 未验证 / 残留项（不宣称“已彻底修复”）

1. **真机未验证**：本阶段仅在本地 worktree 改代码 + 跑单测/本地实验；未部署、未在 `192.168.8.103` 复验。修复效果（无 `broadcaster.py:60` Traceback、attempt 1 不再 151.8s、`elapsed_s ≤ 90s+容差`、`recovery.retry` 正常、`state.ready` 无 >300s 非暂停 gap、Timer 积压补触发）需部署新构建后由后续巡检确认。
2. **W4 残余**：若设备/ADB 链路持续不可用，每次 reinit 仍要等 Appium `adbExecTimeout=60s` 失败后才进入下一轮，连续多轮仍可能使 `state.ready` gap 超过 300s（这是设备不可用期间的固有恢复耗时，不是本轮可消除的 quit 放大；且不限制 attempt 以免推迟恢复）。下一轮需按 `state.ready` gap 归因区分“设备故障”与“代码放大”。
3. **353s 空档根因未确认**（见 §5）；仅新增 `dispatch_s` 阶段观测，未消除外部/未知停顿。
4. **`elapsed_s=105.859 > 90`**：已按“connect+read 共享总预算”收紧并实测 1s 超时在 1.00s 触发；但 urllib3 `TotalTimeout` 对“服务端慢速持续逐字节发送”的极端情况仍按每次 recv 计超时（urllib3 文档限制），未引入 watcher 线程等重度机制。若部署后仍见 `elapsed_s > 90+容差`，需按新样本再查（可能为响应体分片/外部停顿）。
5. **退避/连续尝试**：未新增 attempt cap、未加大线性退避（理由见 §2.1）；多次失败仍每个 attempt 产生 `driver.reinit.error` + `recovery.failed` 两条 ERROR 事件，下一轮继续观测计数。
6. **M3 异常分类**：`network_bridge.py` 受架构护栏禁止 import selenium，采用 `msg`+`stacktrace` 属性的 W3C 形状判定；如未来替换非 selenium 客户端或异常被二次包装（丢掉属性），需重新核对分类。
7. **W1（invite 90s 读超时）未复现**，本轮未改 `invite_user_to_seat`/`_auto_invite_to_isolated_desk`/`seat_panel_driver`；W3（整点 Timer 延迟）本轮未命中，未改 Timer 线程，仅补回归测试。
8. **其它巡检观察项**：`config.yaml`（`http_timeout: 90`）、`config.local.yaml`、`appium.sh`、遗留物、远端 dirty worktree 均未动；P2-A~F 等仍待真机样本；PR 由下一阶段 PR worker 创建。
9. **`state.ready` / `status.json` 的 `playback_info_summary`** 本轮未改（M2 只处理缓存 None 与告警文案）。

---

## 7. 本轮命令与改动文件清单

- 改动源文件（5）：`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py`、`src/ushareiplay/adapters/outbound/appium/driver_decorator.py`、`src/ushareiplay/bootstrap/container.py`、`src/ushareiplay/modules/playback/broadcaster.py`、`src/ushareiplay/adapters/outbound/system/network_bridge.py`。
- 改动测试文件（6）：`tests/test_driver_decorator_runtime_context.py`、`tests/test_driver_lifecycle.py`、`tests/test_app_controller_bridge_reuse.py`、`tests/test_network_bridge.py`、`tests/state/test_playback_broadcaster.py`、`tests/test_timer_pause.py`。
- 本报告：`docs/patrol/run63-fix-report.md`。
- 未跟踪 `.commandcode/` 未提交。
- 主要命令：`git switch -c fix/run63-patrol-recovery`；`gh issue list`（open issue 为空）；`gh issue create`×3（#602/#603/#604）；多次 `PYTHONPATH=src .../pytest` 定向与全量；`git show` 加载修复前模块跑前后对照脚本；本地 `AppiumConnection` 超时/异常实验；`git commit -F <文件>`（代码 + 报告）；`git push origin fix/run63-patrol-recovery`。
- 推送：见下（提交后执行）。

---

> 报告结束：run63 修复链 A 的 3 项必修（#602/#603/#604）已在 `fix/run63-patrol-recovery` 实施并提交，新增 10 个回归用例、全量 `pytest` 3352 passed / 0 failed / 0 skipped；真机复验与部署留给后续阶段。
