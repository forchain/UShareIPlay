# run82 远端健康快照报告（2027-01-01）

- **结论**：**HEALTHY（运行正常，未执行恢复，不重启服务）**
- **采集时刻**：`2027-01-01 09:08:23 CST`（采样 1）、`09:09:41 CST`（采样 2）、`09:10:39 CST`（采样 3）
- **目标主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`）
- **远端仓库**：`/home/tony/github.com/forchain/UShareIPlay`（分支 `main`，HEAD `95249d44786f07ade0d07a58599c82c08a19893b` = `fix(run81): click home_nav on missing search_entry and downgrade self-seat log (#628)`，`git tag --points-at HEAD` 为空）
- **远端 `git status --short`**：`?? 200`、`?? 260`、`?? 300`（历史遗留，未触碰）

## 1. 面板盘点表（`herdr pane list` 实测）

| 面板 | cwd | terminal_title | 用途 / 操作 |
| --- | --- | --- | --- |
| `w1:p1` | `/home/tony/github.com/forchain/UShareIPlay` | `./appium.sh` | Appium 面板（只读 `pane read`，未注入） |
| `w1:pB` | `/home/tony/github.com/forchain/UShareIPlay` | `./run.sh` | SharePlay 面板（只读 `pane read`，未注入） |
| `w1:p9` | `/home/tony/github.com/forchain/UShareIPlay` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 仓库 shell（已注入只读脚本） |
| `w1:pA` | `/home/tony/github.com/forchain/UShareIPlay` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 仓库 shell（已注入只读脚本） |
| `w1:pC` | `/home/tony/github.com/forchain/logs` | `tony@ubuntu-24:~/github.com/forchain/logs` | logs shell（未注入） |
| `w1:p5` | `/home/tony/github.com/forchain/logs` | `watch adb devices` | 禁止注入 |
| `w1:p3` | `/home/tony/github.com/forchain/UShareIPlay` | `tail -f ../logs/chat.log` | 禁止注入 |
| `w1:p6` | `/home/tony/github.com/forchain/UShareIPlay` | `sqlite_web ./data/soul_bot.db ...` | 禁止注入 |
| `w2:p1` | `/home/tony/github.com/forchain/ChainerTrader` | `tony@ubuntu-24:~/github.com/forchain/ChainerTrader` | 其他项目，未触碰 |

## 2. 进程表（`ps -eo pid,ppid,lstart,etime,stat,pcpu,pmem,cmd`）

| PID | PPID | 启动时间 | 已运行 | 状态 | 进程 |
| --- | --- | --- | --- | --- | --- |
| `3090364` | `4183306` | `Sun Dec 27 17:56:05 2026` | `4-15:12:17` | `S+` | `/bin/bash ./appium.sh` |
| `3090374` | `3090364` | `Sun Dec 27 17:56:05 2026` | `4-15:12:16` | `S+` | `/bin/bash ./appium.sh`（adb 看门狗） |
| `691194` | `3090364` | `Thu Dec 31 06:10:07 2026` | `1-02:58:15` | `Sl+` | `node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload` |
| `1072431` | `691194` | `Fri Jan  1 00:00:45 2027` | `09:07:36` | `Sl+` | `adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument ... uiautomator2` |
| `306912` | `4183315` | `Wed Dec 30 11:59:43 2026` | `1-21:08:38` | `S+` | `bash ./run.sh` |
| `764417` | `306912` | `Thu Dec 31 09:32:06 2026` | `23:36:16` | `Sl+` | `uv run ushareiplay` |
| `764420` | `764417` | `Thu Dec 31 09:32:06 2026` | `23:36:16` | `Sl+` | `.venv/bin/python3 .venv/bin/ushareiplay` |

## 3. Appium / adb / Tailscale / `status.json`

- **Appium `/status`**：`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`
- **`adb devices -l`**：
  - `emulator-5554`：`device`（`WayDroid_x86_64_Device`, `transport_id:1`）
  - `goldens-galaxy-note9.tail70818.ts.net:5555`：`device`（`SM_N960F`, `transport_id:92`）
- **Tailscale**：`100.82.196.24 goldens-galaxy-note9 android active; direct [2409:8a55:1092:c9d4:88ce:7ee7:f9d8:d74d]:54472`
- **`status.json`**：`artifacts/20261231-093208-8badd391/status.json`
  - `ts`: `2027-01-01T09:08:23+08:00`（秒级新鲜）
  - `foreground_app`: `Soul`, `soul_ui_state`: `InChatReady`, `anchors`: `["message_content", "input_box_entry"]`
  - `pipeline`: `ui_lock="unlocked"`, `queue_size=0`
  - `business`: `party_id_current="FM15321640"`, `party_id_target="FM15321640"`, `timers_running=true`（run80 已裁定接受，未投递任何 timer 命令）
- **日志实时推进**：尾部至 `01-01 09:08:23 [I]send_playing_message:134 - Hidden "Lotus - Perfect Sleep ... 2015-01-01"`，无异常。

## 4. 资源连续 3 次采样（稳态零增长）

| PID | 进程 | Threads (S1/S2/S3) | TOTAL_FD (S1/S2/S3) | SOCK_FD (S1/S2/S3) | VmRSS kB (S1/S2/S3) |
| --- | --- | --- | --- | --- | --- |
| `306912` | `bash ./run.sh` | 1 / 1 / 1 | 4 / 4 / 4 | 0 / 0 / 0 | 4312 / 4312 / 4232 |
| `3090364` | `appium.sh` | 1 / 1 / 1 | 4 / 4 / 4 | 0 / 0 / 0 | 3732 / 3732 / 3652 |
| `3090374` | `appium.sh` 看门狗 | 1 / 1 / 1 | 3 / 3 / 3 | 0 / 0 / 0 | 2556 / 2556 / 2556 |
| `691194` | `node appium` | 11 / 11 / 11 | 32 / 32 / 32 | 9 / 9 / 9 | 249484 / 249644 / 231768 |
| `764417` | `uv run ushareiplay` | 2 / 2 / 2 | 10 / 10 / 10 | 3 / 3 / 3 | 31652 / 31652 / 17284 |
| `764420` | `ushareiplay` | 7 / 7 / 7 | 13 / 13 / 13 | 3 / 3 / 3 | 126640 / 126592 / 115180 |

判定：3 次采样间隔 ~2 分 16 秒，所有关键进程的 `Threads`、`TOTAL_FD`、`SOCK_FD` 完全恒定，`VmRSS` 平稳/略降。

## 5. 24h 日志文件边界与 `/tmp` 遗留

- **24h 窗口**：`2026-12-31 09:03:47` ~ `2027-01-01 09:03:47` CST
- 仅读取以下 2 个文件，并按时间戳严格过滤（未 glob `artifacts/2026*`）：

| 文件 | 大小 | 窗口前行数 | 窗口内行数 | 窗口后行数 | 窗口内续行 |
| --- | --- | --- | --- | --- | --- |
| `/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-31_09-32-01.log` | 809K | 8,319 | 265 | 0 | 20 |
| `/home/tony/github.com/forchain/logs/UShareIPlay.log` | 1.2M | 0 | 12,734 | 1 | 817 |

- **远端 `/tmp` 检查**：
  - `/tmp/r81*`、`/tmp/run81*`：**已不存在**（`No such file or directory`，run81 收尾已清理）。
  - 本轮及预检文件：`/tmp/run82.b64`、`run82_snap.{py,out}`、`run82_inspect.{b64,py,out}`、`run82_logs.{b64,py,out}`、`run82_detail.{b64,py,out}`（未删除，留待后续需要时清理）。

## 6. 本阶段注入面板与执行脚本清单

- `w1:p9`（仓库 shell）：base64 上传并执行 `/tmp/run82_inspect.py`（后因 `journalctl` 全量扫描耗时过长中止，改由 `w1:pA` 清理并运行轻量脚本）、`/tmp/run82_detail.py`（输出落 `/tmp/run82_detail.out`）。
- `w1:pA`（仓库 shell）：终止耗时 `journalctl` 进程（PID `1278325`/`1278287`），base64 上传并执行 `/tmp/run82_logs.py`（输出落 `/tmp/run82_logs.out`）。
- 未向 `w1:p1`、`w1:pB`、`w1:p3`、`w1:p5`、`w1:p6`、`w2:p1` 注入任何命令；未向机器人投递任何消息或 `/timer` 命令。
