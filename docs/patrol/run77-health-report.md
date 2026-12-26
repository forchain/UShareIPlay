# UShareIPlay run77 远端健康检查报告

- **轮次**：run77（Run `run_29c526aeffe7`）
- **快照时间**：`2026-12-26 09:13:54 CST`
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`）
- **远端仓库**：`/home/tony/github.com/forchain/UShareIPlay`（分支 `main`，HEAD `d7ededad70f504a38d7ca898a4995931eb562cac`，tag `v0.364.2`）
- **健康结论**：**健康（Appium 与 SharePlay 均在线且行为正常，本轮不做恢复或重启操作）**

---

## 1. 面板核对（实时 `pane list`）

| 面板 | 前台进程 / 标题 | cwd | 本轮操作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh` | `.../UShareIPlay` | 仅只读 `pane read`（**未注入**） |
| `w1:pB` | `./run.sh` | `.../UShareIPlay` | 仅只读 `pane read`（**未注入**） |
| `w1:p9` | `zsh` | `.../UShareIPlay` | 只读巡检脚本执行面板 |
| `w1:pA` | `zsh` | `.../UShareIPlay` | 未使用 |
| `w1:pC` | `zsh` | `.../forchain/logs` | 未使用 |
| `w1:p5` | `watch adb devices` | `.../forchain/logs` | **禁止注入，未触碰** |
| `w1:p3` | `tail -f ../logs/chat.log` | `.../UShareIPlay` | **禁止注入，未触碰** |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...` | `.../UShareIPlay` | **禁止注入，未触碰** |
| `w2:p1` | `zsh` | `.../ChainerTrader` | 无关项目，未触碰 |

---

## 2. 进程、Appium 与 ADB 健康状态（已证实）

### 2.1 Git 状态

- HEAD：`d7ededad70f504a38d7ca898a4995931eb562cac` — `fix(runtime): run.sh 与 appium.sh 异常退出自动重启守护，除非手动停服 (#625)`
- Tag：`v0.364.2`
- `git status --short`：`?? 200`、`?? 260`、`?? 300`（历史遗留，保持原样）

### 2.2 进程与父子关系

| 服务 | PID | PPID | 启动时间 | 运行时长 | 命令 |
|---|---:|---:|---|---|---|
| Appium 主脚本 | `2173271` | `4183306` | Dec 25 23:19:02 | 09:54:51 | `/bin/bash ./appium.sh` |
| Appium 看门狗子进程 | `2173291` | `2173271` | Dec 25 23:19:03 | 09:54:50 | `/bin/bash ./appium.sh` |
| Appium Node 服务 | `2173292` | `2173271` | Dec 25 23:19:03 | 09:54:50 | `node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload` |
| SharePlay 主脚本 | `2173751` | `4183315` | Dec 25 23:20:54 | 09:52:59 | `bash ./run.sh` |
| SharePlay uv 启动器 | `2173784` | `2173751` | Dec 25 23:20:54 | 09:52:59 | `uv run ushareiplay` |
| SharePlay Python | `2173787` | `2173784` | Dec 25 23:20:54 | 09:52:59 | `.venv/bin/python3 .venv/bin/ushareiplay` |

- **`APPIUM_PPID=4183306` 已查明**：`4183306` 是 `w1:p1` 面板内的交互式 `/usr/bin/zsh`（启动于 `Sat Nov 7 18:39:54 2026`，已运行 48 天）。
- **`SHAREPLAY_PPID=2173751` 已查明**：`2173751` 是运行 PR #625 `run_supervised()` 循环的 `bash ./run.sh`（父进程 `4183315` 为 `w1:pB` 的交互式 shell）。

### 2.3 Appium HTTP 与 ADB 设备

- `curl http://127.0.0.1:4723/status` → **`HTTP=200`**，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`
- `adb devices -l`（双设备在线）：
  - `emulator-5554`（`WayDroid_x86_64_Device`, `transport_id:1`, `device`）
  - `goldens-galaxy-note9.tail70818.ts.net:5555`（`SM_N960F`, `transport_id:68`, `device`）

### 2.4 状态文件与 `status.json` 结论（run76-N3）

- **`data/status.json` 不存在属正常设计，不是缺失（已证实）**：源码 `src/ushareiplay/core/paths.py:88` 定义为 `status_json=run_dir / "status.json"`，由 `src/ushareiplay/core/observability.py:98-111` 原子写入 `artifacts/<run_id>/status.json`。
- 当前运行态 `artifacts/20261225-232056-6568bb09/status.json` 实时存在且新鲜（`ts: 2026-12-26T09:14:22+08:00`）：
  - `foreground_app`: `"Soul"`
  - `soul_ui_state`: `"InChatReady"`
  - `pipeline.ui_lock`: `"unlocked"`, `queue_size`: `0`
  - `business.party_id_current`: `"FM15321640"`, `timers_running`: **`true`**
- `data/room_state.json`（27 B，mtime Dec 26 08:21）：`{"expected_party_id": null}`
- `data/soul_bot.db`（1,368,064 B，mtime Dec 25 22:33）+ `-wal`/`-shm`（mtime Dec 26 09:00）

---

## 3. PR #625 自动重启守护运行态结论（run76-N2，已证实）

1. **实现机制**：PR #625（`d7ededad`）**没有**独立外部 supervisor 守护进程，也没有落盘状态文件，而是直接在脚本内嵌循环：
   - `appium.sh:234-276`：`run_appium_supervised()`（退避 5s→60s；`stop_requested=1` 或 `exit_code==0` 退出；`INT`/`TERM` trap 置位并调用 `cleanup_watchdog`）。
   - `run.sh:420-463`：`run_supervised()`（退避 5s→60s；`exit_code==0` 主动停服或 `exit_code==2` 配置错误不重启；`TERM` trap 置位 `stop_requested=1`，`INT` 用 `:` 避免 Python 继承 `SIG_IGN`）。
   - `src/ushareiplay/__main__.py:57-107`：`main()` 返回退出码（用户主动停服 `0`，异常退出 `1`），`run()` 透传 `sys.exit(asyncio.run(main()))`。
2. **当前运行态**：
   - `2173271`（`./appium.sh`）与 `2173751`（`./run.sh`）均直接运行上述内嵌守护循环；`2173291` 为 ADB 重连看门狗子进程。
   - 所有 `UShareIPlay*.log` 内均未检出 `检测到 ushareiplay 异常退出` / `自动重启`（这些消息仅写到脚本所在终端 stdout，不进入应用日志）。
   - 本轮 `23:20:54` 以来未发生崩溃，守护分支处于待命未触发状态（**未触发 / 未验证**异常自动拉起实效）。

---

## 4. Dec 25 22:32–23:20 启动序列定性（run76-N1，已证实）

实际共有 **7 个** `20261225-22*`~`232056` 的 artifacts 目录（较预检快照多发现 1 个 `223255-89acf2f6`）：

| 时间 / artifacts 目录 | events 行数 | 对应日志 | 退出 / 发生原因（证据） | 定性 |
|---|---:|---|---|---|
| `20261225-115439-d3904630`（`11:54:39..22:31:01`） | 39,621 | `UShareIPlay_2026-12-25_22-11-50.log` | `22:10:44` Note9 离线（仅 `emulator-5554 (13)`），`22:11:50` Appium `Connection refused` | 前一构建故障窗尾段（非 #625） |
| `20261225-223255-89acf2f6`（`22:32:55`） | 2 | 无日志（未过 `driver.init`） | 仅 `app.start` + `driver.init.start`（`d7ededad` 提交时间 `22:31:36` 后 79s） | 部署/启动失败重试（+31s） |
| `20261225-223326-4963d586`（`22:33:26`） | 2 | 无日志 | 仅 `app.start` + `driver.init.start` | 部署/启动失败重试（+60s） |
| `20261225-223426-6007536f`（`22:34:26`） | 2 | 无日志 | 仅 `app.start` + `driver.init.start` | 部署/启动失败重试 |
| `20261225-223637-45ee5ab7`（`22:36:37..22:43:34`） | 160 | `UShareIPlay_2026-12-25_22-42-38.log` | 成功启动后 UiAutomator2 崩溃（`socket hang up` / `instrumentation process is not running`），1 次 `driver.reinit.ok` 后 `22:38:04` 失败 | 环境/UiAutomator2 抖动 |
| `20261225-224345-46935fc5`（`22:43:45..22:48:57`） | 9 | `UShareIPlay_2026-12-25_22-54-20.log` | `22:44:09`/`22:48:57` 两次 `!stop` 暂停，`22:54:20 Application stopped` | **人工正常停服** |
| `20261225-225920-df04d8e1`（`22:59:20..23:17:23`） | 74 | `UShareIPlay_2026-12-25_23-17-23.log` | `23:00` 整点播放正常；`23:07:18` UiAutomator2 崩溃，PR #624 退避重连 10 次后 `23:17:23 Application stopped` | 外部 UiAutomator2 崩溃 + **人工正常停服** |
| `20261225-232056-6568bb09`（`23:20:56..运行中`） | 49,373 | `UShareIPlay.log` | Appium 于 `23:19:02` 重启后，当前构建持续稳定运行 9h53m | **当前健康实例** |

- **定性结论（已证实）**：**不是**无控制的崩溃重启风暴。`22:32:55..22:34:26` 的 3 次短启动为 `#625` 合并部署窗口内 Note9/Appium 未就绪导致的 `driver.init` 失败重试；`22:54:20` 与 `23:17:23` 均为明确的人工优雅停服（`Application stopped`）。

---

## 5. 巡检脚本资源纪律自检

- 未执行 `glob artifacts/2026*` 全量扫描；仅显式读取 **9 个**目录：1 个上一轮基线（`20261224-095157-07728797`）+ 8 个本轮窗口目录（`20261225-115439-*`、`223255-*`、`223326-*`、`223426-*`、`223637-*`、`224345-*`、`225920-*`、`232056-*`）。
- 全程流式逐行解析，统计指标：
  - `ev_lines=207,953`、`ev_bytes=46,289,672`（44.1 MiB）
  - `log_bytes=1,390,066`（1.33 MiB，6 个文件）
  - 总耗时 `2.09s`（events 流式 `1.62s`），`maxrss=14.0 MB`
