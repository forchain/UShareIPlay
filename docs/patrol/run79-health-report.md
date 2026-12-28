# UShareIPlay run79 远端健康检查报告

- **轮次**：run79（Run `run_29d1e5a0c337`，快照 1 = `2026-12-28 09:15:58 CST`，快照 2 = `2026-12-28 09:17:15 CST`，快照 3 = `2026-12-28 09:18:12 CST`）
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仅向安全面板 `w1:p9` 注入只读脚本）
- **远端基线**：`fc30610058a7abdb9d02d086478820aa2d60d721`（PR #626，tag `v0.365.1`，分支 `main`）
- **健康结论**：**Appium 与 SharePlay 均健康且业务在线，Note9 已恢复直连；本轮未执行任何重启或恢复动作。**

---

## 1. 面板核对（注入前 `pane list`）

| 面板 | 标题 | 操作权限 | 本轮操作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh` | 禁止注入 | 仅只读 `pane read` 200 行 |
| `w1:p3` | `tail -f ../logs/chat.log` | 禁止注入 | 未触碰 |
| `w1:p5` | `watch adb devices` | 禁止注入 | 仅只读 `pane read` 20 行 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...` | 禁止注入 | 未触碰 |
| `w1:pB` | `./run.sh` | 禁止注入 | 仅只读 `pane read` 200 行 |
| `w1:p9` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 可用 | 注入只读检查与流式分析脚本 |
| `w1:pA` / `w1:pC` | 备用 shell / logs shell | 可用 | 未使用 |
| `w2:p1` | `ChainerTrader` | 无关 | 未触碰 |

---

## 2. 进程、git 与设备状态

- **远端仓库状态**：
  - `HEAD`：`fc30610058a7abdb9d02d086478820aa2d60d721`
  - `tag`：`v0.365.1`
  - `branch`：`main`
  - `git status --short`：`?? 200`、`?? 260`、`?? 300`（历史遗留，未动）

| PID | PPID | 起于 | 运行时长 | 角色 | 状态 |
|---|---|---|---|---|---|
| `4183306` | `4183300` | Nov 7 18:39:54 | 50d14h+ | `/usr/bin/zsh`（`w1:p1` 长驻 shell） | 正常 |
| `3090364` | `4183306` | Dec 27 17:56:05 | 15h18m+ | `/bin/bash ./appium.sh` | 正常 |
| `3090374` | `3090364` | Dec 27 17:56:05 | 15h18m+ | `/bin/bash ./appium.sh`（adb 看门狗） | 正常 |
| `3090376` | `3090364` | Dec 27 17:56:05 | 15h18m+ | `node /usr/local/bin/appium` | 正常，17:56 起未再崩 |
| `4183315` | `4183300` | Nov 7 18:39:54 | 50d14h+ | `/usr/bin/zsh`（`w1:pB` 长驻 shell） | 正常 |
| `3092013` | `4183315` | Dec 27 18:01:13 | 15h13m+ | `bash ./run.sh` | 正常 |
| `3092040` | `3092013` | Dec 27 18:01:14 | 15h13m+ | `uv run ushareiplay` | 正常 |
| `3092043` | `3092040` | Dec 27 18:01:14 | 15h13m+ | `.venv/bin/python3 .venv/bin/ushareiplay` | 正常 |
| `3092120` | `3090376` | Dec 27 18:01:18 | 15h13m+ | `adb shell am instrument ... uiautomator2` | 正常 |

- **Appium `/status`**：`HTTP=200`，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`（**已证实**）。
- **ADB 设备**：`adb devices -l`（`w1:p9` 与 `w1:p5` 双重确认）：
  - `emulator-5554 device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device`
  - **`goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:73`**（**已证实 Note9 在线**）
- **Tailscale**：`goldens-galaxy-note9`（`100.82.196.24`）`active; direct [2409:8a55:1090:2904:b5ae:992e:3db0:2c1c]:54472`。同网段 `iphone-15-pro-max` / `iphone-se-gen-2` 仍 `offline, last seen 1d ago`，`iphone-11` 显示 `-`（均非本服务设备端点，属外部事项）。
- **业务状态 `artifacts/20261227-180115-ae3004d8/status.json`**：
  - `ts`: `2026-12-28T09:15:36+08:00`（实时刷新）
  - `foreground_app`: `"Soul"`、`soul_ui_state`: `"InChatReady"`、`anchors`: `["message_content", "input_box_entry"]`
  - `pipeline`: `ui_lock="unlocked"`, `queue_size=0`
  - `business`: `party_id_current == party_id_target == "FM15321640"`, **`timers_running=true`**
- **不重启理由（铁律）**：Appium HTTP 200/`ready:true` 且 adb 在线；SharePlay 进程存活且处于 `InChatReady`、`timers_running=true`、`events.jsonl` 与主日志实时增长。按铁律，重启健康服务属于制造停机，故本轮**未执行任何重启或恢复动作**。

---

## 3. 设备恢复确认链与 `run.sh` 守护实证（含恢复时刻与是否自动恢复）

通过核对 `artifacts/20261227-*` 时间戳（共 `119` 个目录，`09:34:12` → `18:01:15`）及进程父子关系：

| 窗口 / 时刻 | 目录 / 证据 | 间隔 | 说明 |
|---|---|---|---|
| `09:34:12 .. 11:36:50` | `20261227-093412` → `113650` | 2h02m38s | 命中 `SERVICE_UNAVAILABLE_WINDOW_SECONDS=7200` 退出 |
| `11:36:57 .. 13:39:35` | `113650` → `113657`（**+7s**） | 2h02m38s | **`run.sh` 自动重启生效（PR #625）** |
| `13:39:41 .. 15:42:20` | `133935` → `133941`（**+6s**） | 2h02m39s | **`run.sh` 自动重启生效（PR #625）** |
| `15:42:26 .. 17:45:06` | `154220` → 后续 → `174506` | 2h02m40s | **`run.sh` 自动重启生效（PR #625）** |
| `17:45:13 .. 17:57:44` | `174513` → `174543`(+30) → `174643`(+60) → `174843`(+120) → `175243`(+240) → `175744`(+301) | 退避重试 | **`run.sh` 7s 拉起后**按 `30→60→120→240→300`s 退避重试，每个目录仅含 `app.start` + `driver.init.start`（2 行），无 `driver.init.ok` |
| `17:56:05` | `appium.sh` PID `3090364`（PPID `4183306`） | — | **人工在 `w1:p1` 面板重启 `appium.sh`** |
| `18:01:13..15` | `175744` → `180115`（**+211s**，非 300s），`run.sh` PID `3092013`（PPID `4183315`） | 恢复成功 | **人工在 `w1:pB` 面板重启 `run.sh`** → `18:01:15` 建连成功，`18:01:27` `Loaded 33 timers` / `Timer manager started` |

- **关键结论**：
  1. **恢复时刻**：`2026-12-27 18:01:15 CST`（**已证实**，见 `artifacts/20261227-180115-ae3004d8/events.jsonl` 首行与 `UShareIPlay.log` 起始时间）。
  2. **是否纯自动恢复**：**否**。Note9 失联窗口内 `run.sh` 自动重启守护在 `11:36:57` / `13:39:41` / `15:42:26` / `17:45:13` 连续 4 次正常拉起进程（**已证实 PR #625 守护生效**），但最终恢复是 `17:56:05` 与 `18:01:13` 在 panels `w1:p1` / `w1:pB` 人工重启 `appium.sh` 与 `run.sh` 触发（`18:01:15` 距上次退避仅 211s，且两脚本父进程均为 Nov 7 长驻 zsh）。
  3. **稳态面板输出**：`w1:p1` 当前输出为正常 `/source` 与 `dumpsys media_session` HTTP 200 交互，**无 `adb-watchdog` 报错输出**；`w1:pB` 输出为正常业务日志（如 `09:10..09:13` 的标题更新、送礼、管理、座位操作）。

---

## 4. Python 进程 `3092043` 资源采样（3 次 + 预检对照）

| 采样点 | 时间 (CST) | Threads | TASK_COUNT | TOTAL_FD | SOCK_FD | VmRSS | VmSize | 增长 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 编排者预检 | `09:07` | 7 | — | 13 | 3 | `120,152 kB` | — | 基线 |
| **采样 1** | `09:15:58` | **7** | 7 | **13** | **3** | **`120,152 kB`** | `575,548 kB` | `0` |
| **采样 2** | `09:17:15` | **7** | 7 | **13** | **3** | **`120,152 kB`** | `575,548 kB` | `0` |
| **采样 3** | `09:18:12` | **7** | 7 | **13** | **3** | **`120,152 kB`** | `575,548 kB` | `0` |

- **线程名核对**：`/proc/3092043/task/*/comm` 7 个线程（`3092043, 3092045, 3092046, 3092047, 3092165, 3092166, 3297171`）在 Linux `comm` 下均显示为 `ushareiplay`（Python 线程名未透传至 OS 线程 `comm`，故**未验证**单个线程的 Python `name` 属性）。
- **Socket FD 详情**：fd `5`、`6`、`10`（共 3 个，稳态 11 分钟零增长）。
- **对比 run78 部署后基线**：run78 部署后（`2952541` 未建连重试态）为 `Threads=6→7`、`TOTAL_FD=10`、`SOCK_FD=2`、`VmRSS=51 MB`；当前进程**建连并运行 15h+ 后稳定在 `Threads=7 / TOTAL_FD=13 / SOCK_FD=3 / VmRSS=117 MB`**，连续 4 次观测（含预检跨度 ~11 分钟）完全零增长 → **已证实为建连后的正常稳态基线，PR #626 修复持续生效**。

---

## 5. 巡检脚本纪律自检

- **目录扫描**：仅显式读取当前运行目录 `artifacts/20261227-180115-ae3004d8/events.jsonl` 与 7 个失败窗目录（`174506..175744`），以及 `ls -1d artifacts/20261227-*` 统计目录名边界；**未**执行全量 `artifacts/2026*` 内容扫描。
- **流式处理**：`/tmp/run79_analyze.py` 逐行流式读取，未将 `events.jsonl` 全量读入内存。
- **性能与内存**：耗时 `0.741s`、峰值内存 `maxrss_kb=13,224`（`12.9 MiB`）、总读取字节 `19,662,595 B`（`18.75 MiB`）。
- **未触碰文件**：未触碰 `../logs/160`、`../logs/[W]`、`chat_*.log` 及远端未跟踪文件 `200`/`260`/`300`。
