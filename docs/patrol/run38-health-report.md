# run38 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_67065558f866`；dispatch：`ctx_cdb6f8408773`；轮次：run38（2026-12-15 11:1x CST）。
- 时间基准：远端 `2026-12-15 11:10:40 CST`（首轮快照）→ `2026-12-15 11:17:03 CST`（复检）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端源码、未 reset/checkout/stash/clean、未 `git pull`、未清理历史遗留文件**。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- **本轮未执行任何恢复动作**：开端即健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核与 issue 巡检见 [run38-patrol-report.md](./run38-patrol-report.md)。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1）；adb 两台 `device`；SharePlay 三件套自 `06:02:14` 稳定运行；主日志 `11:16:53` 仍在出新行（复检时刻 `11:17:03`，间隔 10s）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node …/appium`，起于 `12-14 22:35:47`（沿用旧进程，未变）；`/status` 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`；`goldens-galaxy-note9.tail70818.ts.net:5555 device`。 |
| SharePlay 三件套 | **运行中** | `1973528 bash ./run.sh`、`1973557 uv run ushareiplay`、`1973560 .venv/bin/python3 …/bin/ushareiplay`，起于 `12-15 06:02:14`（run37 部署启动，约 5h08m 至首轮快照）；另有 `1973615 adb … am instrument`（`06:02:19`）。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`11:10:40`、size=159338；复检 mtime=`11:16:53`、size=173888（+14550 B）；复检末行 `12-15 11:16:53 [I]send_playing_message:123 - Hidden "My Mouth Is Lonely For You - Anne Hathaway …"`。 |
| 远端代码版本 | **`e7017793`（#593 / run37 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（全部保持原样）。 |
| 当前 run 存活 | **无停机 / 无暂停残留** | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`toggle_paused`=0、`paused by !stop`=0；`logger 设置完成`=2（06:02:28 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（06:02:28）。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run38_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`。 |

> 一句话：**远端当前健康——`e7017793`（#593，run37 #592 修复）自 `06:02:14/06:02:28` 起稳定运行，Appium 200/ready、adb 两台 device、日志持续活跃；本轮未做恢复。**

---

## 1. 面板清单（`pane list`，11:10 取）

| 面板 | 标题 / 用途（已复核） | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `cd …/UShareIPlay && bash ./run.sh`（**SharePlay 服务面板**，focused，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` / `w1:pA` | 仓库 shell（首轮只读快照在 `w1:p9`；后续分析/复检在 `w1:pA`） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pC` | logs shell（未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（未动） | `/home/tony/github.com/forchain/ChainerTrader` |

---

## 2. 当前健康快照（`11:10:40` 首轮 / `11:17:03` 复检，`w1:p9`/`w1:pA`）

### 2.1 首轮快照（`11:10:40 CST`）

```text
=== DATE ===
2026-12-15 11:10:40 CST
=== HEAD ===
e7017793a72758ec1bcdd7b8623ae457367f122e
main
e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)
07867f46 docs: 归档 run36 巡检收尾清理报告
f915211f docs: 归档 run36 巡检的健康、复核、修复、验收与部署报告
b86fb0eb fix(run36): 补漏扫描按物理行剔除快照重叠，消除 GIFT_RECEIVE 同批重复 dispatch (#591)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
 331827 2069012 Thu Dec 10 16:15:39 2026 io.appium.settings
1871612 4183306 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 1871612 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1973528 4183315 Tue Dec 15 06:02:14 2026 bash ./run.sh
1973557 1973528 Tue Dec 15 06:02:14 2026 uv run ushareiplay
1973560 1973557 Tue Dec 15 06:02:14 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1973615 1871615 Tue Dec 15 06:02:19 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES ===
total 382280
-rw-rw-r-- 1 tony tony   159338 Dec 15 11:10 UShareIPlay.log
-rw-rw-r-- 1 tony tony    10646 Dec 15 11:10 chat.log
-rw-rw-r-- 1 tony tony    50867 Dec 15 06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony     2349 Dec 15 06:01 chat_2026-12-15_06-01-15.log
-rw-rw-r-- 1 tony tony   220480 Dec 15 03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony    17957 Dec 15 03:43 chat_2026-12-15_03-43-42.log
-rw-rw-r-- 1 tony tony      131 Dec 15 02:25 160
-rw-rw-r-- 1 tony tony     7640 Dec 14 23:54 UShareIPlay_2026-12-14_23-54-14.log
-rw-rw-r-- 1 tony tony   125995 Dec 14 23:12 UShareIPlay_2026-12-14_23-12-32.log
-rw-rw-r-- 1 tony tony    10844 Dec 14 23:12 chat_2026-12-14_23-12-15.log
-rw-rw-r-- 1 tony tony    74025 Dec 14 22:06 UShareIPlay_2026-12-14_22-06-59.log
-rw-rw-r-- 1 tony tony     4762 Dec 14 21:56 chat_2026-12-14_21-56-09.log
-rw-rw-r-- 1 tony tony   403064 Dec 14 21:04 UShareIPlay_2026-12-14_21-04-33.log
-rw-rw-r-- 1 tony tony    30912 Dec 14 21:03 chat_2026-12-14_21-03-49.log
...
=== MAIN LOG STAT ===
  Size: 159338
  Modify: 2026-12-15 11:10:40.499317761 +0800
=== MAIN LOG TAIL (20 records, ends) ===
12-15 11:10:12 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-15 11:10:12 [D]acquire:101 - [ui_lock] released: chat_backfill
12-15 11:10:14 [I]send_playing_message:123 - Hidden "Fall in Love - VetLove/Mike Drozdov/Natune • Feelings of Calm, Vol. 4 2019-06-09"
12-15 11:10:30 [I]execute_keyword:818 - Keyword '播放' executed by 蛋蛋
12-15 11:10:32 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-15 11:10:33 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-15 11:10:33 [I]send_message:203 - Entered message (attempt 1): [11:10:31] play ... @蛋蛋
12-15 11:10:33 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-15 11:10:33 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-15 11:10:34 [D]click_element_at:144 - Clicked element at position (335, 490)
12-15 11:10:34 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-15 11:10:34 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-15 11:10:34 [D]acquire:95 - [ui_lock] acquired: command:play
12-15 11:10:34 [I]query_music:314 - Switched to QQ Music app
12-15 11:10:34 [I]navigate_to_element:54 - 开始导航到目标元素: search_box
12-15 11:10:35 [D]press_back:70 - Pressed back button
12-15 11:10:35 [D]navigate_to_element:58 - 导航尝试 1/10
12-15 11:10:38 [I]navigate_to_element:105 - 已回到首页: home_nav，无法继续返回
12-15 11:10:38 [D]wait_for_element:59 - Found  element: search_entry
12-15 11:10:40 [D]wait_for_element_clickable:111 - Found clickable element: search_box
=== MAIN LOG GREP COUNTS ===
D=751
I=906
W=9
E=1
C=9
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== PAUSE/STOP MARKERS ===
1:12-15 06:02:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-15 06:02:28 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
75:12-15 06:02:28 [I]start_monitoring:330 - 开始主监控循环...
```

### 2.2 复检快照（`11:17:03 CST`，距首轮 6m23s）

```text
=== NOW 2026-12-15 11:17:03 CST ===
e7017793a72758ec1bcdd7b8623ae457367f122e
 M appium.sh
?? 200
?? 260
?? 300
1871612 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1973528 Tue Dec 15 06:02:14 2026 bash ./run.sh
1973557 Tue Dec 15 06:02:14 2026 uv run ushareiplay
1973560 Tue Dec 15 06:02:14 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
APP_HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

MAIN_LOG mtime=2026-12-15 11:16:53.191585688 +0800 size=173888
12-15 11:16:51 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Chainer]说：[11:16:20] next ... @Tate
12-15 11:16:51 [D]acquire:101 - [ui_lock] released: chat_backfill
12-15 11:16:52 [I]consume_track:99 - Next Queue emptied
12-15 11:16:53 [I]send_playing_message:123 - Hidden "My Mouth Is Lonely For You - Anne Hathaway • My Mouth Is Lonely For You 2026-04-01"
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
```

- **心跳判断**：首轮主日志 size=159338/mtime=`11:10:40`；复检 size=173888/mtime=`11:16:53`（+14550 B，末条距复检 10s），持续增长；无 `Application stopped`、无暂停/重启、进程 PID 与启动时间未变；HEAD 未变。故【已证实】当前构建健康活跃。
- 说明：首轮快照的 `grep` 计数（D=751/I=906/W=9/E=1/C=9/TB=0）与 24h 分析脚本按时间戳截点 `<=11:10:40` 的计数（D=752/I=907/W=9/E=1/C=9/TB=0，见 patrol 报告 §2）差 1 条 D + 1 条 I，原因是快照与脚本执行有数秒时差、日志在 11:10:40 边界继续落盘；两者 W/E/C/TB 一致，不影响结论。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `11:10:40` 首轮与 `11:17:03` 复检均满足：Appium `/status` 200 且 `ready:true`；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行；当前 run 无 `Application stopped` / 暂停标记。
- 进程起始时间（Appium `12-14 22:35:47`、SharePlay `12-15 06:02:14`）均早于本轮巡检开始（`11:10:40`），且 SharePlay 三件套 PID `1973528/1973557/1973560` 与 run37 部署报告 §3.4 记录的新进程一致，证明是 run37 部署启动的进程，**不是本轮动作**。
- 未执行 `ctrl+c`、`kill -TERM`、`./appium.sh`、`./run.sh`，也未打断任何在途会话。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run38_snap.sh && bash /tmp/run38_snap.sh > /tmp/run38_snap.txt 2>&1 && echo SNAP38_DONE"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run38_snap.txt"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run38_analyze.py && python3 /tmp/run38_analyze.py > /tmp/run38_an_out.txt 2>&1; echo AN38_RC=$?"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '<range>p' /tmp/run38_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run38_detail.sh && bash /tmp/run38_detail.sh > /tmp/run38_detail_out.txt 2>&1; echo DETAIL_RC=$?"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '<range>p' /tmp/run38_detail_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run38_recheck.sh && bash /tmp/run38_recheck.sh > /tmp/run38_recheck.txt 2>&1; echo RECHECK_RC=$?"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run38_recheck.txt"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run38_verify2.sh && bash /tmp/run38_verify2.sh > /tmp/run38_verify2.txt 2>&1; echo V38_2_RC=$?"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run38_verify2.txt"
```

- 远端 `/tmp` 只读辅助文件：`run38_snap.sh/.txt`、`run38_app_status.json`、`run38_analyze.py`、`run38_an_out.txt`、`run38_detail.sh/.txt`、`run38_recheck.sh/.txt`、`run38_app_status2.json`、`run38_verify2.sh/.txt`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`、重启任何进程、向 `w1:p1`/`w1:pB` 注入输入、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 11:10:40 与 11:17:03 两次快照原始输出（§2）。 |
| 当前 run 自 `06:02:28` 起无停机、无暂停残留 | 【已证实】 | `UShareIPlay.log` 中 `Application stopped`=0、`toggle_paused`=0、`paused by !stop`=0，`logger 设置完成`=2、`开始主监控循环`=1（均 06:02:28）；见 [run38-patrol-report.md](./run38-patrol-report.md) §2。 |
| 当前进程由 run37 部署启动 | 【已证实】 | `ps` 起始时间 `06:02:14` 与 `docs/patrol/run37-deploy-report.md` §3.4 记录的新三件套 PID（1973528/1973557/1973560）完全一致；§3.3 记录旧进程 `1943238/1943235/1943209` 于 `06:02:04` 被 `kill -TERM`；本 worker 未执行任何恢复命令。 |
| `logs/160`、`logs/\[W\]` 两个 131B 杂散文件 | 【未验证】 | `ls -lt` 显示 `160` 生成于 `12-15 02:25`、`\[W\]` 生成于 `12-14 10:19`（早于本轮，疑似历史命令重定向误留）；按纪律未查看内容、未清理。 |
| `UShareIPlay.log` 11:10:40 之后无记录区间 | 【推断】 | 本轮复检相隔 6m23s、多条日志持续写入；若出现 >300s 静默，按 run38 patrol §2.4 口径无 `Application stopped` 不计停机。 |
| O16（Appium 无独立崩溃日志） | 【本轮未复查】 | 本轮健康检查未重取 `~/.appium` / journal；沿用 run35/run36 观察项。 |
