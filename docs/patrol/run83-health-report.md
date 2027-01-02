# run83 远端健康快照报告（2027-01-02）

- **结论**：**HEALTHY（运行正常，未执行恢复，不重启服务）**
- **采集时刻**：`2027-01-02 09:09:57 CST`（采样 0：`09:09:58`、采样 1：`09:10:03`、采样 2：`09:10:08`）
- **目标主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`）
- **远端仓库**：`/home/tony/github.com/forchain/UShareIPlay`（分支 `main`，HEAD `95249d44786f07ade0d07a58599c82c08a19893b` = `fix(run81): click home_nav on missing search_entry and downgrade self-seat log (#628)`，`git tag --points-at HEAD` 为空）
- **远端 `git status --short`**：`?? 200`、`?? 260`、`?? 300`（历史遗留，未触碰）

## 1. 面板盘点表（`herdr pane list` 实测）

| 面板 | cwd | terminal_title | 用途 / 操作 |
| --- | --- | --- | --- |
| `w1:p1` | `/home/tony/github.com/forchain/UShareIPlay` | `./appium.sh` | Appium 面板（只读 `pane read` / `process-info`，未注入） |
| `w1:pB` | `/home/tony/github.com/forchain/UShareIPlay` | `./run.sh` | SharePlay 面板（只读 `pane read` / `process-info`，未注入） |
| `w1:p9` | `/home/tony/github.com/forchain/UShareIPlay` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 仓库 shell（已注入只读脚本） |
| `w1:pA` | `/home/tony/github.com/forchain/UShareIPlay` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 仓库 shell（未注入） |
| `w1:pC` | `/home/tony/github.com/forchain/logs` | `tony@ubuntu-24:~/github.com/forchain/logs` | logs shell（未注入） |
| `w1:p5` | `/home/tony/github.com/forchain/logs` | `watch adb devices` | 禁止注入 |
| `w1:p3` | `/home/tony/github.com/forchain/UShareIPlay` | `tail -f ../logs/chat.log` | 禁止注入 |
| `w1:p6` | `/home/tony/github.com/forchain/UShareIPlay` | `sqlite_web ./data/soul_bot.db ...` | 禁止注入 |
| `w2:p1` | `/home/tony/github.com/forchain/ChainerTrader` | `tony@ubuntu-24:~/github.com/forchain/ChainerTrader` | 其他项目，未触碰 |

## 2. 进程表（`ps -eo pid,ppid,lstart,etime,rss,args`）

| PID | PPID | 启动时间 | 已运行 | RSS (kB) | 进程 |
| --- | --- | --- | --- | --- | --- |
| `3090364` | `4183306` | `Sun Dec 27 17:56:05 2026` | `5-15:13:51` | `3624` | `/bin/bash ./appium.sh` |
| `3090374` | `3090364` | `Sun Dec 27 17:56:05 2026` | `5-15:13:51` | `2556` | `/bin/bash ./appium.sh`（adb 看门狗） |
| `1668915` | `3090364` | `Sat Jan  2 03:26:53 2027` | `05:43:03` | `262756` | `node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload` |
| `1671832` | `1668915` | `Sat Jan  2 03:36:02 2027` | `05:33:54` | `5096` | `adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 logcat -v threadtime` |
| `1671858` | `1668915` | `Sat Jan  2 03:36:04 2027` | `05:33:52` | `5084` | `adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument ... uiautomator2` |
| `306912` | `4183315` | `Wed Dec 30 11:59:43 2026` | `2-21:10:13` | `4204` | `bash ./run.sh` |
| `764417` | `306912` | `Thu Dec 31 09:32:06 2026` | `1-23:37:50` | `17840` | `uv run ushareiplay` |
| `764420` | `764417` | `Thu Dec 31 09:32:06 2026` | `1-23:37:50` | `117016` | `.venv/bin/python3 .venv/bin/ushareiplay` |

> 注：相比 run82 快照，`appium.sh`（`3090364`/`3090374`）与 SharePlay（`306912`/`764417`/`764420`）均未重启；仅 `node appium` 由 `691194` 变为 `1668915`（`Sat Jan 2 03:26:53 2027`），根因见 [run83-patrol-report.md](run83-patrol-report.md) 第 2 节。

## 3. Appium / adb / Tailscale / `status.json`

- **Appium `/status`**：HTTP `200`，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`
- **`adb devices -l`**：
  - `emulator-5554`：`device`（`WayDroid_x86_64_Device`, `transport_id:1`）
  - `goldens-galaxy-note9.tail70818.ts.net:5555`：`device`（`SM_N960F`, `transport_id:97`；run82 为 `92`）
- **Tailscale**：`100.82.196.24 goldens-galaxy-note9 outliertony@ android active; direct [2409:8a55:1092:c9d4:52f:65c0:625a:c08a]:54472, tx 89292760 rx 1447571600`
- **`status.json`**：`artifacts/20261231-093208-8badd391/status.json`
  - `ts`: `2027-01-02T09:09:56+08:00`（秒级新鲜）
  - `foreground_app`: `Soul`, `soul_ui_state`: `InChatReady`, `qqmusic_ui_state`: `Unknown`, `anchors`: `["message_content", "input_box_entry"]`
  - `pipeline`: `ui_lock="unlocked"`, `queue_size=0`
  - `business`: `party_id_current="FM15321640"`, `party_id_target="FM15321640"`, `timers_running=true`（run80 已裁定接受，未投递任何 timer 命令）
- **日志实时推进**：尾部至 `01-02 09:08:31 [I]send_playing_message:134 - Hidden "Afterglow - S.E.N.S. Project (神思者工作室) • 第三极 CCTV纪录片原声带 - Roof of the World 2019-01-01"`，无异常。

## 4. 资源连续 3 次采样（重启后新基线，稳态零增长）

| PID | 进程 | Threads (S0/S1/S2) | TOTAL_FD (S0/S1/S2) | SOCK_FD (S0/S1/S2) | VmRSS kB (S0/S1/S2) |
| --- | --- | --- | --- | --- | --- |
| `764420` | `ushareiplay` | 7 / 7 / 7 | 13 / 13 / 13 | 3 / 3 / 3 | 117016 / 117016 / 117016 |
| `1668915` | `node appium`（新基线） | 11 / 11 / 11 | 32 / 32 / 32 | 9 / 9 / 9 | 262924 / 263800 / 263764 |

判定：3 次采样间隔 5 秒（`09:09:58` / `09:10:03` / `09:10:08`），`Threads`、`TOTAL_FD`、`SOCK_FD` 完全恒定，`VmRSS` 平稳；新 `node appium` 进程 `1668915` 已建立基线（与 run82 旧进程 `691194` 的 `11 / 32 / 9` 完全一致）。

## 5. 24h 日志文件边界与 `/tmp` 遗留

- **24h 窗口**：`2027-01-01 09:09:57` ~ `2027-01-02 09:09:57` CST
- 仅读取 `UShareIPlay.log`（两层过滤：指定文件 + 按时间戳裁剪；未 glob `artifacts/2026*`）：

| 文件 | 大小 | mtime | 覆盖范围 | 窗口内行数 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-31_09-32-01.log` | 809K | `Dec 31 09:32` | `12-31 09:32:01` 之前 | 0（未计入） | 完全在 24h 窗口外 |
| `/home/tony/github.com/forchain/logs/UShareIPlay.log` | 1.8M | `Jan 2 09:11` | `2026-12-31 09:32:19` .. `2027-01-02 09:10:22` | 6,776（`01-01 09:10:38` .. `01-02 09:08:31`） | 总行数 20,330，唯一计数文件 |

- **远端 `/tmp` 只读检查**：
  - `/tmp/r81*`、`/tmp/run81*`：**已不存在**（`No such file or directory`）。
  - `/tmp/run82*`：**共 18 个文件**（只读列清单，未删除）：
    - `run82_accept_s1.{b64,out,py}`、`run82_accept_s2.{b64,out,py}`、`run82.b64`、`run82_cleanup_verify.{out,py}`、`run82_detail.{b64,out,py}`、`run82_inspect.{b64,out,py}`、`run82_logs.{b64,out,py}`、`run82_snap.{out,py}`。
- **宿主机无关噪声**：`journalctl` 可见 `cloudflared.service` 因缺少 `/etc/cloudflared/token` 每 5 秒重启一次（`restart counter is at 2400794`），与 UShareIPlay 无关。

## 6. 本阶段注入面板与执行脚本清单

- 仅向 `w1:p9`（仓库 shell）base64 分块上传并执行只读脚本：
  - `/tmp/run83_inspect.py` → `/tmp/run83_inspect.out`（EXIT=0）
  - `/tmp/run83_detail.py` → `/tmp/run83_detail.out`（EXIT=0）
  - 另在 `w1:p9` 执行只读 `sed` / `grep` / `ls` / `journalctl` 回读上述结果与 `19:16`、`08:11` 上下文。
- 未向 `w1:p1`、`w1:pB`、`w1:p3`、`w1:p5`、`w1:p6`、`w1:pA`、`w1:pC`、`w2:p1` 注入任何命令；未向机器人投递任何消息或 `/timer` 命令；未重启任何服务。
