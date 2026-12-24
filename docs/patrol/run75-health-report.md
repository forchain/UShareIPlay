# UShareIPlay run75 远端健康检查报告

- **轮次**：run75（Run `run_5da30fde05a1`）
- **目标主机**：`tony@192.168.8.103`（`herdr --machine ushare-play-103`）
- **远端仓库**：`/home/tony/github.com/forchain/UShareIPlay`
- **检查时间**：2026-12-24 09:17 CST（快照 1）→ 09:28 CST（快照 2，间隔 >10 分钟）
- **判定**：**A（进入修复链）** —— 虽在恢复 Appium 后已恢复稳态，但本轮窗口内存在 3h 27m 的固定周期 ERROR（`_init_driver:474`，500 次，约 25s 间隔，违反日志静默原则）以及 4 个整点 Timer 因 Appium 停机失败。

---

## 1. 面板映射与安全核对

每次注入前均通过 `herdr --machine ushare-play-103 pane list` 核对 `terminal_title` 与 `cwd`：

| 面板 | 前台 / 标题 | cwd | 用途与操作 |
|---|---|---|---|
| `w1:p1` | `tony@ubuntu-24:...`（`appium.sh` 已退出，scrollback 含 `Terminated`） | `.../forchain/UShareIPlay` | **Appium 面板**（仅在本轮按 §6.2 恢复执行 `bash ./appium.sh`） |
| `w1:pB` | `bash ./run.sh` | `.../forchain/UShareIPlay` | **SharePlay 服务面板**（严禁注入文本，本轮未重启） |
| `w1:p9` | `tony@ubuntu-24:...` | `.../forchain/UShareIPlay` | **仓库 shell**（只读快照与流式日志分析） |
| `w1:pA` | `tony@ubuntu-24:...` | `.../forchain/UShareIPlay` | 仓库 shell（未使用） |
| `w1:pC` | `tony@ubuntu-24:...` | `.../forchain/logs` | logs shell（未使用） |
| `w1:p5` | `watch adb devices` | `.../forchain/logs` | 禁止注入（未动） |
| `w1:p3` | `tail -f ../logs/chat.log` | `.../forchain/UShareIPlay` | 禁止注入（未动） |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...` | `.../forchain/UShareIPlay` | 禁止注入（未动） |
| `w2:p1` | `tony@ubuntu-24:...` | `.../forchain/ChainerTrader` | 无关仓库（未动） |

---

## 2. 远端基线与快照对比

| 检查项 | 快照 1（09:17 CST，恢复前） | 恢复后核查（09:18:22 CST） | 快照 2（09:28:12 CST） | 状态 |
|---|---|---|---|---|
| `git rev-parse HEAD` | `3081bc5ab72950b6a63ccbd7117f0fb38df09c11` | 同左 | 同左 | **已证实** |
| `git log -1 --oneline` | `3081bc5a fix(seat): 跳过邀请入座弹窗中读 text 时已失效的行 (#623)` | 同左 | 同左 | **已证实** |
| `git tag --points-at HEAD` | 无输出（未手工造 tag） | 同左 | 同左 | **已证实** |
| `git status --short` | `?? 200`, `?? 260`, `?? 300`（历史遗留，未动） | 同左 | 同左 | **已证实** |
| SharePlay PID（`run.sh` / `uv` / `ushareiplay`） | `1114429` / `1114463` / `1114466`（Dec 23 21:28:57/58） | **未重启**，同左 | **未重启**，同左 | **已证实** |
| Appium PID（主脚本 / 看门狗 / node） | **无**（已停机） | `1354236` / `1354252` / `1354254`（09:17:49/51） | 同左 | **已证实** |
| `curl 127.0.0.1:4723/status` | `HTTP=000`（Connection refused） | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` | **已证实** |
| `adb devices -l` | 仅 `emulator-5554`（transport_id:1） | 两条：`emulator-5554` + `goldens-galaxy-note9.tail70818.ts.net:5555`（transport_id:62, `device`） | 同左，`ADB_PROBE=OK` | **已证实** |
| Tailscale Note9 | `100.82.196.24 goldens-galaxy-note9 android`（在线） | 同左 | 同左 | **已证实** |
| `config.local.yaml` `device.name` | `goldens-galaxy-note9.tail70818.ts.net:5555` | 与 `adb devices` 完全匹配 | 完全匹配 | **已证实** |
| `status.json`（位于 `artifacts/20261223-212900-1f3d8d2d/status.json`） | 根目录 `./status.json` 不存在（未处于就绪态） | `artifacts/.../status.json` 恢复更新 | `InChatReady`, `anchors: [message_content, input_box_entry]`, `ui_lock: unlocked`, `queue_size: 0`, `FM15321640`, `timers_running: true` | **已证实** |
| `UShareIPlay.log` | 616,507 B（09:17） | 617,702 B（09:18） | 633,205 B / 8,084 行（09:27） | **已证实** |
| `chat.log` | 16,616 B（05:48） | — | 17,197 B / 237 行（09:21） | **已证实** |
| `Application stopped` | 0 | 0 | 0 | **已证实** |
| `logger 设置完成` | 2 | 2 | 2 | **已证实** |
| 恢复后 `_init_driver` 错误数（`>= 09:18:17`） | 持续每 25s 一次（累计 500） | `0` | **`0`** | **已证实** |

---

## 3. Appium 停机事件与按序恢复全过程

### 3.1 停机时间线（**已证实**）

1. **`12-24 05:49:12`**：`gesture_handler.py:291` 执行 swipe 时 UiAutomator2 server 崩溃/退出：`Original error: 'POST /actions' cannot be proxied to UiAutomator2 server because the instrumentation process is not running (probably crashed)`（`_perform_swipe:299` 打印 ERROR traceback）。
2. **`12-24 05:49:14 .. 05:50:15`**（共 10 次）：SharePlay 触发 `DriverLifecycle.reinitialize()`，此时 Appium HTTP 仍在监听，但 `_init_driver:492` 报错：`Unable to find an active device or emulator with OS 10. The following are available: emulator-5554 (13)` —— 表明当时手机 adb transport `goldens-galaxy-note9.tail70818.ts.net:5555` 已缺失。
3. **`12-24 05:50:15 .. 05:50:26`**：Appium 面板（`w1:p1`）输出 `DELETE /session/... 404` 后打印 **`Terminated`** 并退出至 zsh。
   - 经检查本地 `appium.sh`（第 222-224 行），首次 `adb connect` 失败只会打印 `[adb-watchdog] initial connect failed ... (continuing)` 而**不会退出**；`watchdog_loop` 为 `while true` 循环也**不会退出**。
   - 因此 `Terminated` 来自外部 SIGTERM（或宿主机/会话信号）—— **推断（具体发信号方未验证）**。
4. **`12-24 05:50:26 .. 09:17:43`**（持续 **3h 27m 17s = 12,437s**）：Appium 不在监听，`_init_driver:474` 连续打印 **500 次** `Appium 连接检测失败: ... Connection refused` + 3 行【排查建议】模板。

### 3.2 按序恢复操作（**已证实**）

严格按任务 §6.2 顺序执行：

1. **步骤 1（Appium 恢复）**：在核对过的 Appium 面板 `w1:p1` 执行 `bash ./appium.sh`（`09:17:49 CST`）。
   - **adb 连接结论**：`./appium.sh` 启动时**未打印** `[adb-watchdog] initial connect failed`，`09:18:22` 复核 `adb devices -l` **立即出现两条 `device`**（含 `goldens-galaxy-note9.tail70818.ts.net:5555`，`transport_id:62`），`ADB_PROBE=OK` → **adb 连接可以建立，未触发本轮终止条件**。
   - **Appium 启动**：`Welcome to Appium v2.13.1`，加载 `uiautomator2@3.9.3`，监听 `http://0.0.0.0:4723`，`HTTP=200` / `ready: true`。
   - **进程确认**：`1354236`（主脚本 `bash ./appium.sh`）、`1354252`（看门狗子进程 `bash ./appium.sh`）、`1354254`（`node /usr/local/bin/appium`）。
2. **步骤 2（SharePlay 服务判定）**：SharePlay 三件套 `1114429` / `1114463` / `1114466` 一直在跑，因此**未重启服务**。
   - 服务在 **`09:18:17`** 自动重连成功：`12-24 09:18:17 [I]_on_driver_reinit:527 - Driver reinitialized and propagated to subscribers`。
   - 随后正常恢复房间事件处理（`09:18:19 collapse_seats`、`09:18:21 focus_count: 4 -> 3`、`09:18:21 Expanded seat panel`、`09:18:53 released: seat_expansion`）。
   - `09:18:17 .. 09:28:12` 连续 **~10 分钟内 `_init_driver` 错误为 0**。

---

## 4. 25s 周期 ERROR（`_init_driver:474`）根因与判定

- **现象（已证实）**：`12-24 05:50:26 .. 09:17:43` 共 **500 次** `[E]_init_driver:474 - Appium 连接检测失败`（每次附带 6 行【排查建议】模板）。
- **时间间隔分布（已证实）**：
  - `first10`: `[13.0, 13.0, 15.0, 15.0, 17.0, 18.0, 19.0, 19.0, 21.0, 21.0]` 秒（线性递增）
  - `last10`: `[25.0, 24.0, 25.0, 25.0, 25.0, 24.0, 26.0, 24.0, 25.0, 24.0]` 秒（稳定在固定 ~25s 周期）
  - `min=13.0s`, `max=35.0s`
- **根因（已证实）**：
  - `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:29,124-126,140`：`REINIT_REPEAT_WINDOW_SECONDS = 600.0`，每次重试都在 600s 滑窗内累积 `attempt_index`，线性退避 `recovery_delay * attempt_index`（默认 `1.0 * attempt_index`）在 `600s / 25s ≈ 24` 次处达到稳态均衡（~24s sleep + ~1s connect refused = **25s 固定周期**）。
  - `src/ushareiplay/bootstrap/container.py:474` 与 `492`：每次失败都无节流地打印完整多行 `ERROR` 诊断模板。
- **恢复后对比（已证实）**：`09:18:17` 自动重连成功后，`09:18:17 .. 09:28:12` **零复发**。
- **判定（已证实）**：按判定规则属**周期性/轮询驱动的 ERROR**（虽然只在 Appium 停机时触发，但一旦停机就会以固定 25s 周期无限刷屏，3.5 小时产生 500 条 ERROR 与 2,030 条非 INFO events，违反 AGENTS.md 日志静默/降噪要求），因此列入**必修项**。

---

## 5. 巡检脚本资源纪律自检（`AC-CONTENTION`）

- **未做** `glob artifacts/2026*` 全量目录扫描。
- **日志文件流式统计**（`/tmp/run75_analyze.py`，显式列出 4 个文件）：
  - 文件数：**4**（`16-37-27.log`, `21-25-57.log`, `21-27-40.log`, `UShareIPlay.log`）
  - 总行数：**15,328**；总字节：**1,278,549 B**（1.22 MB）；耗时：**0.21s**；`maxrss`：**11.8 MB**。
- **events 流式统计**（`/tmp/run75_events.py`，显式列出 4 个 run 目录）：
  - 目录数：**4**（`20261223-212900-1f3d8d2d`, `212653-3daf92b8`, `163844-7e82d1bb`, `002618-ed8e4114`）
  - 总行数：**166,930**；总字节：**37,492,861 B**（35.8 MB）；耗时：**2.00s**；`maxrss`：**12.1 MB**。
- **铁约束遵守**：全程仅使用 `herdr --machine ushare-play-103 pane list/read/run`；未重启健康 SharePlay；未向服务/watch/tail 面板注入文本；未改远端源码/配置/遗留文件 `?? 200/260/300`；未向机器人投递命令；未使用 `git add`/`commit`/`push`。
