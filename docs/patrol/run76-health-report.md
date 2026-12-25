# UShareIPlay run76 远端健康检查报告

- **轮次**：run76（Run `run_85f2bfad49ca`）
- **目标主机**：`tony@192.168.8.103`（`herdr --machine ushare-play-103`）
- **远端仓库**：`/home/tony/github.com/forchain/UShareIPlay`
- **检查时间**：2026-12-25 09:11:00 CST（快照 1）→ 09:21:52 CST（快照 2，间隔 10m 52s）
- **判定**：**B（仅观察，无必修项）** —— Appium 与 SharePlay 全程健康、无需任何恢复动作；当前构建 `9922aa0`（PR #624，`v0.363.2`）连续运行 23h 30m，**零 `_init_driver` 错误、零 `Traceback`、零周期性 WARNING/ERROR**。

---

## 1. 面板映射与安全核对

每次注入前均通过 `herdr --machine ushare-play-103 pane list` 核对 `terminal_title` 与 `cwd`：

| 面板 | 前台 / 标题 | cwd | 用途与操作 |
|---|---|---|---|
| `w1:p1` | `bash ./appium.sh` | `.../forchain/UShareIPlay` | **Appium 面板**（健康在跑，**禁止注入**，未操作） |
| `w1:pB` | `bash ./run.sh` | `.../forchain/UShareIPlay` | **SharePlay 服务面板**（健康在跑，**禁止注入**，未重启） |
| `w1:p9` | `tony@ubuntu-24:...` | `.../forchain/UShareIPlay` | **仓库 shell**（只读快照与流式日志/events 分析） |
| `w1:pA` | `tony@ubuntu-24:...` | `.../forchain/UShareIPlay` | 仓库 shell（未使用） |
| `w1:pC` | `tony@ubuntu-24:...` | `.../forchain/logs` | logs shell（未使用） |
| `w1:p5` | `watch adb devices` | `.../forchain/logs` | 禁止注入（未动） |
| `w1:p3` | `tail -f ../logs/chat.log` | `.../forchain/UShareIPlay` | 禁止注入（未动） |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...` | `.../forchain/UShareIPlay` | 禁止注入（未动） |
| `w2:p1` | `tony@ubuntu-24:...` | `.../forchain/ChainerTrader` | 无关仓库（未动） |

---

## 2. 远端基线与双快照对比

| 检查项 | 快照 1（09:11:00 CST） | 快照 2（09:21:52 CST） | 证据 / 结论 |
|---|---|---|---|
| `git rev-parse HEAD` | `9922aa04d304d91ffe9bbe13a410ef649d21fb63` | 同左 | **已证实** |
| `git log -1 --oneline` | `9922aa04 fix(appium): 连续重连失败指数退避与重复诊断日志去重 (#624)` | 同左 | **已证实** |
| `git tag --points-at HEAD` | `v0.363.2` | 同左 | **已证实**（CI 自动打 tag） |
| `git status --short` | `?? 200`, `?? 260`, `?? 300` | 同左 | **已证实**（历史遗留，未动） |
| Appium PID（主脚本 / 看门狗 / node） | `1354236` / `1354252` / `1354254`（起于 `12-24 09:17:49/51`，运行时长 `23:53:11`） | 同左（运行时长 `1-00:04:02`） | **已证实**（看门狗子进程正常在跑） |
| `curl 127.0.0.1:4723/status` | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` | **已证实** |
| SharePlay PID（`run.sh` / `uv` / `ushareiplay`） | `1367865` / `1367897` / `1367900`（起于 `12-24 09:51:53/55`，运行时长 `23:19:06`） | 同左（运行时长 `23:29:57`） | **已证实**（全程未重启） |
| `uiautomator2` 会话 PID | `1671179`（PPID `1354254`，起于 `12-25 00:18:47`，时长 `08:52:12`） | 同左（时长 `09:03:04`） | **已证实**（随 `00:18:42` `!stop` 恢复重连拉起） |
| `adb devices -l` | 两条均为 `device`：`emulator-5554`（`transport_id:1`）+ `goldens-galaxy-note9.tail70818.ts.net:5555`（`SM_N960F`, `transport_id:62`） | 同左 | **已证实** |
| Tailscale Note9 | `100.82.196.24 goldens-galaxy-note9 android active; direct` | —（快照 1 已确认） | **已证实** |
| `status.json`（真实路径 `artifacts/20261224-095157-07728797/status.json`） | `ts=09:11:00+08:00`, `InChatReady`, `anchors=[message_content, input_box_entry]`, `ui_lock=unlocked`, `queue_size=0`, `FM15321640`, `timers_running=false` | `ts=09:21:50+08:00`, 同左 | **已证实**（见 §3） |
| `UShareIPlay.log` | `6,643 行 / 594,391 B`（mtime `09:10:01`） | `6,715 行 / 600,788 B`（mtime `09:19:36`） | **已证实**（持续增长） |
| `chat.log` | `1,488 行 / 115,927 B`（mtime `09:08:24`） | `1,493 行 / 116,191 B`（mtime `09:17:32`） | **已证实** |
| `events.jsonl`（当前构建 `20261224-095157-07728797`） | `115,709 行 / 25,684,787 B`；`WARNING=1`, `ERROR=0` | `116,336 行 / 25,824,857 B`；`WARNING=1`, `ERROR=0` | **已证实** |
| `Application stopped` / `logger 设置完成` / `Traceback` | `0` / `2` / `0` | `0` / `2` / `0` | **已证实** |
| `_on_driver_reinit` / `_init_driver` / `Appium 连接检测失败` / `初始化 Appium Remote Driver 失败` | `3` / `0` / `0` / `0` | `3` / `0` / `0` / `0` | **已证实** |
| `09:11:00..09:21:52` 新增 W/E/C | — | `C=1`（用户 `Tate` 进房）、`W=1`（`09:17:26 sweep:553` 补漏锚点）、`E=0` | **已证实** |

---

## 3. 健康与恢复结论 + `status.json` 路径核实

1. **Appium 与 SharePlay 健康结论（已证实）**：
   - Appium 持续健康（`HTTP=200`, `ready: true`, `2.13.1`，看门狗子进程 `1354252` 在跑，连续运行超 24 小时），adb 双设备在线。
   - SharePlay 服务持续健康（三件套 `1367865/1367897/1367900` 连续运行 23h 30m，未重启）。
   - 按 §6.2 规定，**本轮不执行任何恢复或重启操作**。
2. **`status.json` 缺失核实（已证实）**：
   - 预检快照中提示「远端 `status.json` 不存在」，原因是检查了仓库根目录 `UShareIPlay/status.json` 与 `logs/status.json`。
   - 经查源码 [paths.py](file:///Volumes/Data/github.com/forchain/UShareIPlay/src/ushareiplay/core/paths.py#L76-L88) 与 [observability.py](file:///Volumes/Data/github.com/forchain/UShareIPlay/src/ushareiplay/core/observability.py#L98-L110)，`status.json` 的真实写入路径是 `artifacts/<run_id>/status.json`（原子写入替换）。
   - 当前构建的 `artifacts/20261224-095157-07728797/status.json` **存在且实时更新**（快照 1 `09:11:00`、快照 2 `09:21:50`，490 B）。**不是异常**。
   - 其中 `timers_running: false` 经查日志为**操作者主动停用**：`12-24 11:25:50` 用户 `𝐎𝐫𝐞𝐨.！🍪` 执行静默命令 `/timer` → `stop:95 - Timer manager stopped`。

---

## 4. PR #624 修复效果与周期性 ERROR 判定

### 修复前后对比（**已证实**）

| 指标 | 修复前：段 C-1 故障窗（`3081bc5a`，`12-24 05:49:12..09:17:43`，3h 28m） | 修复后：段 C 全窗（`9922aa0`，`12-24 09:51:53..12-25 09:21:52`，23h 30m） |
|---|---|---|
| `[E]_init_driver:474` 计数 | **500**（稳态 ~25s 固定间隔） | **0** |
| `[E]_init_driver:492` 计数 | **10** | **0** |
| `events.jsonl` `driver.reinit.start` | **510**（故障窗内；目录全量 `512`，gap p50=`25.0s`, p90=`26.0s`） | **3**（全部在 `!stop` 恢复后触发） |
| `events.jsonl` `driver.reinit.ok` | 故障窗内 0（`09:18:17` 恢复后 1） | **3**（`21:36:31` 29.6s、`00:08:56` 12.0s、`00:18:54` 12.5s） |
| `events.jsonl` `driver.reinit.error` | **510** | **0** |
| `events.jsonl` `recovery.failed` | **510** | **0** |
| `events.jsonl` `driver.request_timeout` | **500** | **0** |
| `events.jsonl` 非 INFO 总量 | **2,030**（`E=1,020`, `W=1,010`） | **1**（`W: driver.reinit.start` × 1，`attempt_index=2`） |

### 段 C 内 3 次 `driver.reinit` 明细（**已证实**）

1. `2026-12-24T21:36:01+08:00`（`!stop` 解除暂停后，`attempt_index=1`，`INFO`）→ `21:36:31` `driver.reinit.ok`（`duration_ms=29608`）。
2. `2026-12-25T00:08:44+08:00`（`!stop` 解除暂停后，`attempt_index=1`，`INFO`）→ `00:08:56` `driver.reinit.ok`（`duration_ms=12028`）。
3. `2026-12-25T00:18:42+08:00`（`!stop` 解除暂停后，距上次 `598s < 600s` 滑窗，`attempt_index=2`，`WARNING`）→ `00:18:54` `driver.reinit.ok`（`duration_ms=12453`）。

### 严谨判定口径

- **周期性 ERROR 现状（已证实）**：当前构建段 C（23h 30m）与段 A（24h）均**无**任何周期性/轮询驱动的 WARNING/ERROR。
- **PR #624 退避与去重分支验证状态（未触发 / 未验证）**：因本轮 23h 30m 内 Appium 未停机，且 3 次 `!stop` 后重连均首试成功（`driver.reinit.error=0`），**指数退避间隔曲线与重复诊断模板去重逻辑在线上尚未遇到真实连续失败样本，因此标记为「未触发 / 未验证」**，不得仅因「未看到错误」就声称线上已证实修复。

---

## 5. 巡检脚本资源纪律自检（`AC-CONTENTION`）

- **未做** `glob artifacts/2026*` 全量目录扫描。
- **统一流式脚本**（`/tmp/run76_analyze.py`，显式列出 2 个日志文件与 2 个 run 目录）：
  - 日志文件数：**2**（`UShareIPlay_2026-12-24_09-49-18.log` 669,242 B、`UShareIPlay.log` 594,391 B；共 15,119 行 / 1,263,633 B）。
  - `events.jsonl` 目录数：**2**（`20261224-095157-07728797`、`20261223-212900-1f3d8d2d`）。
  - 总 `events` 行数：**166,182**；总字节数：**37,288,877 B**（35.56 MB）；耗时：**2.24s**；`maxrss`：**14,452 KB**（14.1 MB）。
- **铁约束遵守**：全程仅使用 `herdr --machine ushare-play-103 pane list/read/run/wait-output`；未重启健康服务；未向服务/`watch`/`tail` 面板注入文本；未改远端源码/配置/遗留文件 `?? 200/260/300`；未向机器人投递命令；未使用 `git add`/`commit`/`push`。
