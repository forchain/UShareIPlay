# run36 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_9c888feef809`；dispatch：`ctx_9c8b921852b4`；轮次：run36（2026-12-15 02:1x CST）。
- 时间基准：远端 `2026-12-15 02:11:07 CST`（首轮快照）→ `2026-12-15 02:17:43 CST`（复检）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端源码、未 reset/checkout/stash/clean、未 `git pull`、未清理历史遗留文件**。
- 远端仓库：分支 `main`，HEAD **`74d0c44873d15716ee1a1953bcdd1c63a2803f88`**（#588，run35 的 squash 合并提交）。
- **本轮未执行任何恢复动作**：开端即健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核与 issue 巡检见 [run36-patrol-report.md](./run36-patrol-report.md)。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1）；adb 两台 `device`；SharePlay 三件套自 `23:55:13/14` 稳定运行；主日志 `02:17:34` 仍在出新行。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node …/appium`，起于 `12-14 22:35:47`；`/status` 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`；`goldens-galaxy-note9.tail70818.ts.net:5555 device`。 |
| SharePlay 三件套 | **运行中** | `1886159 bash ./run.sh`、`1886186 uv run ushareiplay`、`1886189 .venv/bin/python3 …/bin/ushareiplay`，起于 `12-14 23:55:13/14`（约 2h22m 至快照）。 |
| 日志心跳 | **活跃** | `logs/UShareIPlay.log` mtime=`02:17:34`（复检时刻 `02:17:43`，间隔 9s）；末行 `12-15 02:17:34 [I]send_playing_message:123 - Hidden "卡农 (Canon) - 纯音乐 • Korean Lovers (韩剧恋人) 2003-09-01"`。 |
| 远端代码版本 | **`74d0c44`（#588）** | `git rev-parse HEAD` = `74d0c44873d15716ee1a1953bcdd1c63a2803f88`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（全部保持原样）。 |
| 当前 run 存活 | **无停机 / 无暂停残留** | 当前 `UShareIPlay.log` 中 `Application stopped`=0；`logger 设置完成` 起于 `23:55:27`，`开始主监控循环` `23:55:30`。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`。 |

> 一句话：**远端当前健康——#588（`74d0c44`）自 `23:55:13/27` 起稳定运行，Appium 200/ready、adb 两台 device、日志持续活跃；本轮未做恢复。首轮快照前最近一次启动由前序人工/运维完成（22:06:59 P2 停机与 23:12/23:54 控制台停止见巡检报告）。**

---

## 1. 面板清单（`pane list`，02:11 取）

| 面板 | 标题 / 用途（已复核） | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` / `w1:pA` | 仓库 shell（本轮只读命令在 `w1:p9` 执行） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pC` | logs shell（未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（未动） | `/home/tony/github.com/forchain/ChainerTrader` |

> 命令面板实际 pane id 为 `w1:p9` 形态（任务简写 `w1.p9` 在 herdr 中不存在，以 `pane list` 返回的 `pane_id` 为准）。

---

## 2. 当前健康快照（`02:11:07` 首轮 / `02:17:43` 复检，`w1:p9`）

### 2.1 首轮快照（`02:11:07 CST`）

```text
=== DATE ===
2026-12-15 02:11:07 CST
=== HEAD ===
74d0c44873d15716ee1a1953bcdd1c63a2803f88
main
74d0c448 fix(command): 命令确认消息先于命令执行立即回复 (#587)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
1871612   12919 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615   12919 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1886159    8153 Mon Dec 14 23:55:13 2026 bash ./run.sh
1886186    8152 Mon Dec 14 23:55:14 2026 uv run ushareiplay
1886189    8152 Mon Dec 14 23:55:14 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== LOG FILES (logs/) ===
-rw-rw-r-- 1 tony tony   184951 2026-12-15 02:09 UShareIPlay.log
-rw-rw-r-- 1 tony tony    14091 2026-12-15 02:07 chat.log
-rw-rw-r-- 1 tony tony     7640 2026-12-14 23:54 UShareIPlay_2026-12-14_23-54-14.log
-rw-rw-r-- 1 tony tony   125995 2026-12-14 23:12 UShareIPlay_2026-12-14_23-12-32.log
-rw-rw-r-- 1 tony tony    74025 2026-12-14 22:06 UShareIPlay_2026-12-14_22-06-59.log
-rw-rw-r-- 1 tony tony   403064 2026-12-14 21:04 UShareIPlay_2026-12-14_21-04-33.log
...
=== MAIN LOG STAT ===
/home/tony/github.com/forchain/logs/UShareIPlay.log mtime=2026-12-15 02:09:52.363707254 +0800 size=184951
=== MAIN LOG TAIL ===
12-15 02:04:10 [I]update_online_users:244 - Online users: Chainer, Outlier, 好柿🍅花生🥜, 𝐎𝐫𝐞𝐨.！🍪
12-15 02:04:10 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-15 02:04:10 [I]user_count:112 - User count updated: 5 -> 4
12-15 02:04:10 [I]_log_info:336 - All avatars offline for '瑶瑶' → triggering user_leave as canonical '瑶瑶'
12-15 02:09:52 [I]send_playing_message:123 - Hidden "千と千尋の神隠し:いつも何度でも (千与千寻：永远同在) - DAISHI DANCE (ダイシ・ダンス) • the ジブリ set 2013-12-18"
```

### 2.2 复检快照（`02:17:43 CST`）

```text
=== NOW ===
2026-12-15 02:17:43 CST
=== HEAD ===
74d0c44873d15716ee1a1953bcdd1c63a2803f88
 M appium.sh
?? 200
?? 260
?? 300
=== APP ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== PROCS ===
1871612   13315 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615   13315 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1886159    8548 Mon Dec 14 23:55:13 2026 bash ./run.sh
1886186    8548 Mon Dec 14 23:55:14 2026 uv run ushareiplay
1886189    8548 Mon Dec 14 23:55:14 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== LOG ===
/home/tony/github.com/forchain/logs/UShareIPlay.log mtime=2026-12-15 02:17:34.586802306 +0800 size=185190
12-15 02:04:10 [I]user_count:112 - User count updated: 5 -> 4
12-15 02:04:10 [I]_log_info:336 - All avatars offline for '瑶瑶' → triggering user_leave as canonical '瑶瑶'
12-15 02:09:52 [I]send_playing_message:123 - Hidden "千と千尋の神隠し:いつも何度でも (千与千寻：永远同在) - DAISHI DANCE (ダイシ・ダンス) • the ジブリ set 2013-12-18"
12-15 02:14:52 [I]send_playing_message:123 - Hidden "η - α·Pav • Pavonis ~ Piano Collection II ~ 2013-10-01"
12-15 02:17:34 [I]send_playing_message:123 - Hidden "卡农 (Canon) - 纯音乐 • Korean Lovers (韩剧恋人) 2003-09-01"
```

- **心跳判断**：主日志记录本身是事件驱动（当前为播放状态 `send_playing_message`），并非固定秒级心跳；`02:04:10 → 02:09:52` 之间有 **342s** 无记录，但无 `Application stopped`/重启、进程存活、Appium 200/ready，故按停机口径**不是停机**，属无事件静默期；随后 `02:09:52 → 02:14:52 → 02:17:34` 持续出新行，心跳活跃。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `02:11:07` 首轮与 `02:17:43` 复检均满足：Appium `/status` 200 且 `ready:true`；adb 两台 `device`；SharePlay 三件套进程齐全；主日志在 `02:17:34`  freshest（距复检 9s）；当前 run 无 `Application stopped`。
- 进程起始时间（Appium `22:35:47`、SharePlay `23:55:13/14`）均早于本轮巡检开始（`02:11`），证明是前序人工/运维启动，**不是本轮动作**。
- 未执行 `ctrl+c`、`kill -TERM`、`./appium.sh`、`./run.sh`，也未打断任何在途会话。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run36_snap.sh && bash /tmp/run36_snap.sh > /tmp/run36_snap.txt && echo SNAP_DONE_... "
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run36_snap.txt"
herdr --machine ushare-play-103 pane read w1:p9 --lines 120
herdr --machine ushare-play-103 pane read w1:p1 --lines 40      # Appium 面板可见输出（只读）
herdr --machine ushare-play-103 pane read w1:pB --lines 40      # SharePlay 面板可见输出（只读）
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run36_final.sh && bash /tmp/run36_final.sh > /tmp/run36_final.txt"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run36_final.txt"
```

- 远端 `/tmp` 只读辅助文件：`run36_snap.sh/.txt`、`run36_app_status.json`、`run36_app2.json`、`run36_final.sh/.txt`，以及巡检报告用的 `an36*.py/.out`（见 patrol report）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`、重启任何进程、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 02:11:07 与 02:17:43 两次快照原始输出（§2）。 |
| 当前 run 自 `23:55:27` 起无停机 | 【已证实】 | `UShareIPlay.log` 中 `Application stopped`=0，`logger 设置完成` 仅 23:55:27 一次；见 [run36-patrol-report.md](./run36-patrol-report.md) §2。 |
| 当前进程由前序人工/运维启动 | 【已证实】 | `ps` 起始时间 `22:35:47` / `23:55:13/14` 早于本轮 02:11 开始；本 worker 未执行任何恢复命令。 |
| `?? 200` 未跟踪文件的来源与内容 | 【未验证】 | `git status --short` 在历史遗留 ` M appium.sh`、`?? 260`、`?? 300` 之外多出 `?? 200`；按纪律未查看、未清理、未提交。 |
| `02:04:10→02:09:52` 静默 342s 原因 | 【推断】 | 无事件（播放中无新状态变化），进程未停；主日志 02:09:52 后恢复出行为活跃。 |
| O16（Appium 无独立崩溃日志） | 【本轮未复查】 | 本轮健康检查未重取 `~/.appium` / journal；沿用 run35 观察项。 |
