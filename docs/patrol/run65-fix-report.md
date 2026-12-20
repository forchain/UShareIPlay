# run65 修复报告（驱动恢复链派发非阻塞 + WebDriver 请求总预算 watchdog）

- 上游巡检：`docs/patrol/run65-patrol-report.md` §6.2/§7、`docs/patrol/run65-health-report.md` §3、`docs/patrol/run65-fix-briefing.md`（编排者只读副本，按 briefing 未提交）。
- Run id：`run_a2386d67abe5`；轮次：run65；修复 task：`task_b7afbd541cdf`；dispatch：`ctx_9c87513034b3`。
- 分支：`fix/run65-recovery-dispatch-and-timeout-bound`（基于 `1a61c63`，本 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run65-fix`）。
- 代码提交：`ffd48a3304c49d43fa0cd56db02dd756a6dd9109`（本报告为其后第二个提交）。
- 本轮纳入开发计划的 issue 清单：**空**（巡检 §4 查询：`gh issue list` / `gh pr list` 均为 `[]`）；无关联 issue 可关闭。
- 范围：仅修复唯一必修项 **M1/W2/W4 复检窗口恢复链无界**；观察项（avatar_card、P2-C、`/admin` 簇、Timer 停用、D 级）均未改动。
- 远端：未部署、未重启服务、未改 `config.yaml`/`config.local.yaml`/`appium.sh`、未清理遗留物；仅 `herdr --machine ushare-play-103` 只读取证（详细披露见 §1.1）。

---

## 1. 方法：`/systematic-debugging`（隔离取证 → 根因 → 最小改动 → 验证）

### 1.1 ① 先隔离复核：远端只读取证与争用重叠

复检窗口样本（当前构建 c0b9bfb / v0.352.4）事实（认领巡检 §2.5，且本次远端只读重查 `artifacts/20261220-114709-6ce7c764/events.jsonl` 20:15:50–20:23:30 确认）：

- 全部 events 从 **20:16:08** 最后一条 `state.snapshot`/`state.ready`/`automation.post_party_create.signal` 后完全静默：`20:16:08 → 20:18:16`（128s）→ `20:18:16 → 20:21:59`（223s）→ `20:21:59 → 20:22:34`（35s）→ 20:22:39 才恢复 `state.snapshot`/`state.ready`（gap 391s，无暂停）。
- 窗口内仅 41 条 events：`driver.request_timeout` 1（20:18:16 WARNING，`get_page_source`/`op=read`/`elapsed_s=127.316`）→ `driver.reinit.start` 1（20:21:59，`blocked_seconds=127.316`，`attempt_index=1`）→ `driver.reinit.ok` 1（20:22:34，`duration_ms=35102`）→ `recovery.reinitialized`（`blocked_s=127.316`，`dispatch_s=222.278`，`elapsed_s=384.697`）→ `recovery.retry`；无 `reinit.error`/`recovery.failed`/`retry_failed`/Traceback/ERROR。
- 远端 `artifacts/2026*` 目录数 **1441**；`/tmp/run65_an.py` mtime `20:14:45`、`/tmp/run65_an.done` mtime `20:22:00`（内容 `AN_FAIL`）；脚本第 157 行 `glob(REPO + '/artifacts/2026*')`、第 162 行逐 run 读取 `events.jsonl`。该脚本运行区间 **20:14:45–20:22:00** 与上述 20:16:08–20:22:34 静默/恢复窗口完全重叠，且 `run65_an.py` 被中止后 reinit 随即完成（20:22:34）。
- 归因判断：**时间重叠成立**，指向巡检自身资源争用（磁盘/CPU）作为诱发/放大源（与 run63 §5 同类怀疑一致）；**无主机监控/历史 load 数据，无法证实或排除** 127.316s / 222.278s / 391s 中有多少来自争用。远端无干扰复测需要重启/负载注入或部署新构建，超出本阶段只读约束，未执行。
- 纪律披露：远端仅使用 `herdr --machine ushare-play-103 pane list/read/run`；每次注入前 `pane list` 核对 `p1/pB/p3/p5/pC/p6/p9/pA`，仅向确认的仓库 shell `w1:pA` 注入只读命令；脚本/输出仅写 `/tmp/run65_fix_probe.py`、`/tmp/run65_fix_probe.out`。除了读取当前 run 的 `events.jsonl` 外，探针只对 `artifacts/2026*` 做了一次**目录名 glob 计数**（未读取其余 1,440 目录的 events），未修改/删除任何 artifacts、日志、配置或 `/tmp/run65_*`/`/tmp/run64_*` 历史文件；未注入服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`）。

### 1.2 ② 排除外部争用后仍存在的产品侧缺陷（本地隔离复现）

即使把巡检争用视为诱发/放大源，产品代码自身存在两处**可独立复现的无界缺陷**（本地无巡检负载，旧构建代码路径，实测见 §4.1）：

1. **读超时 `blocked_s` 可超 `http_timeout`（`127.316 > 90` 的成因类）**
   - 根因：`src/ushareiplay/bootstrap/container.py:160-173` 的 `_bounded_http_pool_args` 把 urllib3 `Timeout(total=90, connect=90, read=90)` + `retries=False` 挂在 pool 上；但 urllib3 2.0.7 的 `read`/`total` 是**单次 socket 读之间的超时**（文档亦明示），`total` 只在读请求开始前按已用 connect 时长折算一次 `read_timeout`；响应分片/慢速流每收到数据就重置 socket 读等待，所以多个分片/头部+体分阶段可累计超过 90s（本地 0.4s 预算实测 1.891s，见 §4.1）。这与样本 `127.316s ≈ 37.3s + 90s` 的形态一致（具体 37.3s 是否来自争用未证实）。
2. **检测→reinit 派发被同步日志写阻塞（`dispatch_s=222.278` 的成因类）**
   - 根因：`src/ushareiplay/adapters/outbound/appium/driver_decorator.py:55-76` 在 `detected_at` 后、调用 `reinitialize_driver` 前同步调用 `context.emit("driver.request_timeout")`；`src/ushareiplay/core/observability.py:35-57`（修复前）在 `emit` 内同步执行 `self.paths()`（含 `repo_root()`/`mkdir`）与 `open(...,"a")` 写 `events.jsonl`。任何文件系统停顿（或同线程 CPU/调度停顿）都直接计入无上界的 `dispatch_s`；本地模拟慢写 0.4s 实测 `dispatch_s=0.412s`、3 条事件阻塞 `1.218s`（见 §4.1）。同理 `driver.reinit.*`/`recovery.*` 事件也在恢复关键路径上同步写盘。

**结论**：不是纯「运维/工具纪律项」——虽然争用重叠成立，但两处无界路径均为可复现产品缺陷，按 briefing ② 实施产品侧有界化修复；巡检脚本全量扫 artifacts 的纪律问题已由巡检侧在 §7.2 记录，本修复不涉及巡检工具代码。

---

## 2. 修复 diff 摘要（Surgical，最小改动）

1. **`src/ushareiplay/core/observability.py:30-96`（事件异步入队）**
   - `Observability.emit`：仍在调用时刻计算 `ts` 并序列化 JSON 行（保持事件时间戳/顺序语义不变），随后 `_ensure_writer()` + 入内存 FIFO `queue`；不再在调用线程触碰文件系统/`paths()`/`mkdir`/`open`。
   - 新增单个 lazy 启动的 daemon writer 线程 `observability-writer-{run_id}`：顺序搬运队列 → `_append_line()` 追加 `events.jsonl`；写失败保持线程存活并 `logging.exception`（避免静默丢线程）。
   - 新增 `flush()`（`queue.join()`）；`AppContainer.shutdown()` 末尾调用 `self.obs.flush()`，保证正常停机前事件落盘。
   - 效果：`driver_decorator.py:59` 的 `context.emit("driver.request_timeout")`、`driver_lifecycle.py:136-160` 的 `driver.reinit.start/ok/error` 以及 `recovery.*` 事件全部非阻塞入队；`dispatch_s` 只含内存序列化+入队（实测 ~0.001s），恢复派发不再受磁盘停顿影响；事件顺序与 `ts` 保持。
   - `write_status()`（`observability.py:98-110`）未改（仍同步原子替换），避免扩修范围外状态文件语义。

2. **`src/ushareiplay/adapters/outbound/appium/bounded_connection.py`（新增，WebDriver 请求墙钟 watchdog）**
   - `BoundedAppiumConnection(AppiumConnection)`：每次 `execute()` 以 `time.monotonic() + request_timeout` 设置墙钟截止（`begin/end`，`finally end` 清理）；通过自定义 `_BoundedHTTPConnectionPool`/`_BoundedHTTPSConnectionPool` 与连接 `connect()/request()` 把当前 socket 注册进 `_RequestWatchdog`；后台 watchdog 线程在截止点对注册 socket 执行 `shutdown(SHUT_RDWR)` 打断阻塞读；若 `super().execute` 因此在截止后抛错，转换为 `urllib3.exceptions.ReadTimeoutError`（`Urllib3TimeoutError` 子类，含 `wall-clock budget=...` 文案），使 `driver_decorator.py:57-65` 照常输出 `driver.request_timeout` WARNING 并进入既有单次 recovery。
   - `pool_classes_by_scheme` 与 `_new_pool` 注入 `request_watchdog`（不污染 `PoolKey`，支持 PoolManager/ProxyManager）；`total/connect/read` 池参数仍保留为第一道超时。
   - 保留 `_quit_bounded`（`driver_lifecycle.py:177-192`，5s）与 reinit 35.1s 成功路径；`recovery.*` 字段/语义不变。

3. **`src/ushareiplay/bootstrap/container.py:184-190, 481-486, 902-913`**
   - `_apply_http_timeout()` 与 `_init_driver()` 改用 `BoundedAppiumConnection(..., init_args_for_pool_manager=_bounded_http_pool_args(http_timeout), request_timeout=http_timeout)`：会话创建（`webdriver.Remote`）、directConnect 重套执行器、reinit 重建 driver 以及后续所有 WebDriver HTTP 调用均获得同一墙钟预算。
   - 移除未再使用的 `AppiumConnection` 导入；`_bounded_http_pool_args` 未改（`http_timeout: 90` 配置未改）；`shutdown()` 增加 `self.obs.flush()`。

4. **未改**：`driver_decorator.py` 逻辑与 `ctx` 字段（`blocked_s`/`dispatch_s`/`elapsed_s`/`retry`/`error`）原样保留；`driver_lifecycle.py` 原样保留（复核确认 `_quit_bounded` 有界、reentry 单飞、线性退避与 35.1s 成功路径语义不变）；未改 `config.yaml`、`config.local.yaml`、定时器/观察项/UI 代码；未引入 `getattr` 兜底、未在轮询路径新增日志、未写兼容层。

---

## 3. 复核：`driver_lifecycle.py` / `recovery.*` 语义

- `reinitialize()`（`driver_lifecycle.py:104-175`）：`_reentry` 单飞、`REINIT_REPEAT_WINDOW_SECONDS=600`、attempt_index 计算与线性退避不变；`driver.reinit.start`（attempt≥2 WARNING）→ `_quit_bounded`（5s；旧 driver 不阻塞满 `http_timeout`）→ `sleep(1*attempt)` → `factory()` → `update_settings` → `_propagate` → `_on_driver_reinit`（`switch_to_app` + 主日志）→ `driver.reinit.ok{...duration_ms}`；异常分支 `driver.reinit.error` 返回 False。
- 本次样本 reinit 35,102ms（attempt 1）成功路径保留；watchdog 只约束单个 WebDriver HTTP 请求（会话创建/`/source`/quit 等），不改变 5s quit 上限和 reinit 顺序；`Observability` 异步化后 `driver.reinit.*` 写盘不再拖慢 reinit 及后续 retry。
- `recovery.*` 语义：`driver.request_timeout` 仅在 `Urllib3TimeoutError` 时 WARNING；`recovery.reinitialized`/`failed`/`no_retry`/`retry`/`retry_failed` 的 `blocked_s`/`dispatch_s`/`elapsed_s`/`retry` 字段不变；`dispatch_s` 现为真实检测→派发耗时的有界观测（改前含同步日志写）。

---

## 4. 测试与实测

### 4.1 修复前后本地隔离对照（同一脚本，无巡检负载）

| 场景 | 修复前 observed | 期望 | 修复后 observed |
|---|---|---|---|
| 慢/分片读超时（`http_timeout` 预算 0.4s；server 每 0.05s 发 1 字节持续 1.5s） | 旧 `AppiumConnection(total=connect=read=0.4, retries=False)`：`ReadTimeoutError` 发生在 **1.891s**（4.7× 预算） | 单请求墙钟预算内中止 | `BoundedAppiumConnection(request_timeout=0.4)`：**0.411s** 抛 `ReadTimeoutError`（`wall-clock budget=0.4s`） |
| `emit` 慢写阻塞（模拟每条 `events.jsonl` append 慢 0.4s） | 修复前同步 `emit`：`dispatch_s=0.412s`，3 条事件总耗时 **1.218s** | 慢写期间仍按时派发 reinit、`dispatch_s≈0`、总耗时≈0 | 修复后异步入队：**`dispatch_s=0.000s`、总耗时 0.000s**；`obs.flush()` 后 3 条事件顺序写入 `['driver.request_timeout','recovery.reinitialized','recovery.retry']` |

### 4.2 新增/更新回归用例

| 覆盖项 | 文件 | 用例 |
|---|---|---|
| 慢/分片读超时（墙钟预算） | `tests/test_bounded_appium_connection.py` | `test_chunked_slow_response_is_bounded_by_wall_clock_budget` |
| 正常响应仍通过 bounded connection | `tests/test_bounded_appium_connection.py` | `test_bounded_connection_returns_normal_response` |
| emit 慢时不阻塞恢复派发/重试、`dispatch_s` 有界、事件顺序保持 | `tests/test_driver_decorator_runtime_context.py` | `test_slow_observability_write_does_not_block_recovery_dispatch` |
| 异步事件落盘（测试适配 `flush()`） | `tests/test_agent_observability_smoke.py` | 既有 `test_observability_writes_events_and_status` 补 `obs.flush()`，其余断言不变 |

### 4.3 命令与结果（本 worktree，venv `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest`）

```text
$ cd /Volumes/Data/orca/workspaces/UShareIPlay/run65-fix
$ PYTHONPATH=src .../pytest -q \
    tests/test_bounded_appium_connection.py tests/test_driver_decorator_runtime_context.py \
    tests/test_driver_lifecycle.py tests/test_agent_observability_smoke.py \
    tests/test_app_controller_bridge_reuse.py tests/test_app_controller_driver_subscribers.py \
    tests/test_architecture_boundaries.py tests/test_review_regressions.py \
    tests/test_runtime_context.py tests/test_event_manager_runtime_context.py
91 passed in 3.16s

$ PYTHONPATH=src .../pytest -q tests/test_bounded_appium_connection.py \
    tests/test_driver_decorator_runtime_context.py tests/test_app_controller_bridge_reuse.py \
    tests/test_agent_observability_smoke.py
22 passed in 1.29s

$ PYTHONPATH=src .../pytest -q          # 全量回归
3355 passed in 317.88s (0:05:17)
```

- 本地隔离复现脚本（前后对照，均在 `/tmp/run65_fix_scratch/`，不落入仓库）：见 §4.1 数字；旧/新路径使用同一 slow server 与同一 `Path.open` 慢写 monkeypatch。
- 架构护栏 `tests/test_architecture_boundaries.py` 通过：新模块在 `adapters/outbound/appium`，未引入 `bootstrap`/持久化/系统适配器依赖；`core/observability.py` 仅新增 stdlib `queue`/`threading`/`logging`。

---

## 5. 未验证项与残余风险（不宣称「已彻底修复」）

1. **真机路径未验证**：本阶段未部署新构建、未重启/扰动远端服务、未人工触发 reinit；修复后的 `blocked_s ≤ http_timeout`、`dispatch_s` 有界、`state.ready` gap <300s 需部署后由下一轮巡检按真实超时样本确认（当前样本 391s 不能在本阶段复验）。
2. **远端争用因果未证实**：20:14:45–20:22:00 `run65_an.py` 重叠仅为强时间相关；无主机监控数据、未做无干扰远端复测。即使完全排除争用，§1.2 的两处产品无界缺陷仍成立并已修复。
3. **多 attempt / 设备不可用**：watchdog 只约束单个 WebDriver HTTP 请求；按 run63 决策保留 attempt 多次重试，若设备/ADB 持续不可用，多轮 reinit 仍可能使状态空窗超过 300s（属设备故障固有恢复耗时，不是本次派发/单请求放大）。若部署后仍见无暂停 gap >300s，需按 `blocked_s`/`dispatch_s`/`duration_ms` 分段归因。
4. **非请求路径同步 I/O**：`Observability.write_status()`（状态文件原子替换）与 stdlib logging 文件 handler 仍同步写在主循环；本轮范围外未改。极端磁盘争用下它们仍可能阻塞主循环（建议下一轮观察，不属本轮必修扩修）。
5. **多请求装饰函数累计耗时**：`blocked_s` 是装饰函数整体耗时；`get_page_source` 等单请求路径已被 watchdog 限制在 `http_timeout`，若某装饰函数串联多个 WebDriver 调用，累计值仍可能超过单请求预算（合法 UI 等待语义，未改动）。
6. **异常归类/边界**：watchdog 在截止后把 `super().execute` 任意异常统一转 `ReadTimeoutError`；本地 IPv4 HTTP 实测正常。TLS/directConnect/代理路径未做真实网络验证；DNS 解析若发生且不可中断，可能超出预算（生产 Appium 端点为 IP/本地桥，风险低）。
7. **异步事件落盘时机**：正常停机关闭路径已 `flush()`；进程被强杀（SIGKILL）时最多丢失队列中少量最近事件（队列仅内存）。巡检/脚本实时读取 `events.jsonl` 可能有毫秒级延迟；无同步写保证。
8. **观察项未验证（沿巡检，不做本轮修复）**：avatar_card E、P2-C 第 3 次频度、`/admin` 已管理员失败路径、Timer 操作者停用（不得写已修复）、M2/M3、W1、P2-A/B/D/E/F、run59 跨批去重、#596、脚本化真机 E2E。
9. **远端遗留物**：` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；本阶段远端新增仅 `/tmp/run65_fix_probe.py` 与 `.out`。

---

## 6. 提交与 PR 草案

- 代码提交：`ffd48a3304c49d43fa0cd56db02dd756a6dd9109`；报告提交：本文件所在提交。
- 建议的 squash 提交标题：`fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）`
- 建议的 PR 标题：`fix(runtime): run65 修复驱动恢复链派发与请求超时上界`
- PR 正文草案：

```markdown
## 背景
run65 巡检判定 A（唯一必修项 M1/W2/W4）：复检窗口 20:18:16 `driver.request_timeout`（`get_page_source`/read，elapsed_s=127.316 > http_timeout 90）→ 20:21:59 `reinit.start`（dispatch_s=222.278）→ 20:22:34 `reinit.ok`（35.1s）→ `state.ready` gap 391s（无暂停）。远端取证确认 20:14:45–20:22:00 与巡检自身脚本 `run65_an.py`（全量扫 1,441 个 artifacts）重叠（推断放大源，未证实）；但本地隔离复现证明两处产品侧无界：

- `Observability.emit` 同步写盘放在 timeout→reinit 派发路径上（慢写 0.4s → dispatch_s 0.412s）。
- urllib3 `Timeout(total/connect/read=90)` 只约束单次 recv；慢/分片响应实测 0.4s 预算耗时 1.891s（blocked_s 可超 http_timeout）。

## 修复
- `core/observability.py`：`emit` 改为 `ts`/JSON 行计算后异步入 FIFO 队列，单 daemon writer 线程按序追加 `events.jsonl`；新增 `flush()`，`AppContainer.shutdown()` flush 清空。
- 新增 `adapters/outbound/appium/bounded_connection.py`：`BoundedAppiumConnection` + 请求墙钟 watchdog（deadline 到点 shutdown 读 socket，转换为 `ReadTimeoutError`/`Urllib3TimeoutError`）。
- `bootstrap/container.py`：会话创建、directConnect 重套执行器与 reinit 重建 driver 统一使用 `BoundedAppiumConnection`（沿用 `_bounded_http_pool_args(http_timeout)`）；`shutdown` flush 事件。
- 复核 `driver_lifecycle.py`：`_quit_bounded` 5s 与 35.1s 成功路径、`recovery.*` 字段语义保留，无需改动；`driver_decorator.py` 字段/逻辑不变。

## 测试
- 新增 `tests/test_bounded_appium_connection.py`（慢/分片读墙钟超时 + 正常响应）。
- 新增 `tests/test_driver_decorator_runtime_context.py::test_slow_observability_write_does_not_block_recovery_dispatch`。
- `tests/test_agent_observability_smoke.py` 适配 `obs.flush()`。
- 定向 91 passed；全量 `3355 passed in 317.88s (0:05:17)`。

## 未验证 / 残余
- 真机/部署后复验未做（本阶段不部署/不重启）；装置不可用多 attempt 仍可能使 gap>300s；`write_status`/logging 仍同步。
- 本轮无关联 issue（本轮纳入开发计划的 issue 清单为空）。

PR body 无 Closes 行（无关联 issue）。
```

---

## 7. 本轮命令与文件清单

- 改动/新增源文件（3）：`src/ushareiplay/core/observability.py`、`src/ushareiplay/adapters/outbound/appium/bounded_connection.py`、`src/ushareiplay/bootstrap/container.py`。
- 改动/新增测试（3）：`tests/test_bounded_appium_connection.py`、`tests/test_driver_decorator_runtime_context.py`、`tests/test_agent_observability_smoke.py`。
- 报告（1）：`docs/patrol/run65-fix-report.md`。
- 未提交的编排者只读副本（按 briefing 禁止提交，保持未跟踪）：`docs/patrol/run65-fix-briefing.md`、`docs/patrol/run65-health-report.md`、`docs/patrol/run65-patrol-report.md`；`.commandcode/` 保持未跟踪。
- 主要命令：`git switch -c fix/run65-recovery-dispatch-and-timeout-bound`；`herdr --machine ushare-play-103 pane list/read/run` 只读探针；本地 `/tmp/run65_fix_scratch/repro.py` 与 `repro_after.py` 前后对照；定向/全量 `PYTHONPATH=src .../pytest`；`git diff --check`；`python -m py_compile`；`git add <显式路径>` + `git commit`；未 push / 未开 PR / 未合并 / 未部署。
