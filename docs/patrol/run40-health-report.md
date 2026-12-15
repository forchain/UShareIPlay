# run40 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_dd9684583b38`；dispatch：`ctx_0e358feb168f`；轮次：run40（2026-12-15 20:0x CST）。
- 时间基准：远端 `2026-12-15 20:05:51 CST`（首轮快照）→ `2026-12-15 20:10:06 CST`（复检，间隔 4m15s）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端源码、未 reset/checkout/stash/clean、未 `git pull`、未清理历史遗留文件**。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- **本轮未执行任何恢复动作**：开端即健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核与 issue 巡检见 [run40-patrol-report.md](./run40-patrol-report.md)。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1）；adb 两台 `device`；SharePlay 三件套自 `06:02:14` 稳定运行；主日志 `20:04:25` 末条，复检 `20:08:43` 仍在出新行（复检时刻 `20:10:06`，间隔 1m23s）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node …/appium`，起于 `12-14 22:35:47`（沿用旧进程，未变）；`/status` 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中** | `1973528 bash ./run.sh`、`1973557 uv run ushareiplay`、`1973560 .venv/bin/python3 …/bin/ushareiplay`，起于 `12-15 06:02:14`（run37 部署启动，约 14h03m 至首轮快照）；另有 `1973615 adb … am instrument`（`06:02:19`）。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`20:04:25`、size=395097；复检 mtime=`20:08:43`、size=395204（+107 B）；复检末行 `12-15 20:08:43 [I]send_playing_message:123 - Hidden "经过一些秋与冬 - Dear Jane • 101 2016-12-12"`。 |
| 远端代码版本 | **`e7017793`（#593 / run37 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（全部保持原样）。 |
| 当前 run 存活 | **无停机 / 无暂停残留** | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`toggle_paused`=0、`paused by !stop`=0；`logger 设置完成`=2（06:02:28 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（06:02:28）。14:30:19 的 `stop:94 - Timer manager stopped` 经上下文复核是用户 `@我 timer` 关闭定时器命令（`command:timer` → `stop:94` → `功能已停止` → `6/6 commands processed`），**不是进程停止**【已证实】。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run40_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`。 |

> 一句话：**远端当前健康——`e7017793`（#593，run37 #592 修复）自 `06:02:14/06:02:28` 起稳定运行，Appium 200/ready、adb 两台 device、日志持续活跃；本轮未做恢复。**

---

## 1. 面板清单（`pane list`，20:05 取）

| 面板 | 标题 / 用途（已复核） | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（**SharePlay 服务面板**，focused，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` / `w1:pA` | 仓库 shell（首轮只读快照在 `w1:p9`；分析/详情/复检在 `w1:pA`） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pC` | logs shell（未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（未动） | `/home/tony/github.com/forchain/ChainerTrader` |

- 与任务提示面板分工一致；未向 `w1:p1`/`w1:pB` 注入任何输入，未切换焦点。注入前以 `pane read` 确认 `w1:p9`、`w1:pA` 均在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $` 提示符【已证实】。

---

## 2. 当前健康快照（`20:05:51` 首轮 / `20:10:06` 复检，`w1:p9`/`w1:pA`）

### 2.1 首轮快照（`20:05:51 CST`）

```text
=== DATE ===
2026-12-15 20:05:51 CST
=== HEAD ===
e7017793a72758ec1bcdd7b8623ae457367f122e
main
e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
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
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=395097 mtime=2026-12-15 20:04:25.628714196 +0800
=== MAIN LOG TAIL (20, last lines) ===
12-15 19:39:59 [I]handle_song_quality_check:414 - Skipped low quality song: Hooked On A Feeling
12-15 19:40:03 [I]_is_old_song:352 - Release date unknown for 美しい (美丽) (Album Version) ゆらゆら帝国 (Yura Yura Teikoku) 空洞です, accepting song
12-15 19:40:03 [I]send_playing_message:123 - Hidden "美しい (美丽) (Album Version) - ゆらゆら帝国 (Yura Yura Teikoku) • 空洞です"
12-15 19:45:45 [I]send_playing_message:123 - Hidden "6月の天使 (6月的天使) (2022 Yoshinori Sunahara Remastering) - 高桥幸宏 (たかはしゆきひろ) • 薔薇色の明日 +3 (2022 Yoshinori Sunahara Remastering) 2022-03-09"
12-15 19:48:57 [I]send_playing_message:123 - Hidden "Doing It to Death - The Kills • Ash & Ice 2016-06-03"
12-15 19:52:54 [I]send_playing_message:123 - Hidden "Everybody Hurts - Avril Lavigne • Goodbye Lullaby (Expanded Edition) [Explicit] 2011-03-08"
12-15 19:56:25 [I]send_playing_message:123 - Hidden "행복하지 말아요 - M.C the Max (엠씨 더 맥스) • M.C The Max Curtain Call Vol. 1 2007-04-16"
12-15 20:01:24 [I]send_playing_message:123 - Hidden "Think I Pass - Broncho • Natural Pleasure 2025-04-25"
12-15 20:02:35 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-15 20:02:36 [D]_scan_missed_history:610 - last_chat=【超级大汉堡】恭喜 枯木木木木 获得价值 30999 Soul币的奖品，快来试试你的好运吧！
点击前往>>
12-15 20:02:36 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-15 20:02:45 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-15 20:02:47 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-15 20:02:47 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-15 20:02:48 [D]click_element_at:144 - Clicked element at position (335, 490)
12-15 20:02:48 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-15 20:02:48 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-15 20:02:48 [D]acquire:101 - [ui_lock] released: chat_backfill
12-15 20:04:25 [I]send_playing_message:123 - Hidden "无尽 - Supper Moment • 世界变了样 2014-05-16"
=== MAIN LOG LEVEL COUNTS ===
D=1927
I=2152
W=36
E=1
C=29
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== START MARKERS ===
1:12-15 06:02:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-15 06:02:28 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
74:12-15 06:02:28 [I]verify_current_room:1095 - Room verified at startup: FM18633292
75:12-15 06:02:28 [I]start_monitoring:330 - 开始主监控循环...
```

### 2.2 复检快照（`20:10:06 CST`，距首轮 4m15s）

```text
=== NOW ===
2026-12-15 20:10:06 CST
=== HEAD/GIT ===
e7017793a72758ec1bcdd7b8623ae457367f122e
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
1871612 4183306 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 1871612 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1973528 4183315 Tue Dec 15 06:02:14 2026 bash ./run.sh
1973557 1973528 Tue Dec 15 06:02:14 2026 uv run ushareiplay
1973560 1973557 Tue Dec 15 06:02:14 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG ===
size=395204 mtime=2026-12-15 20:08:43.302204695 +0800
12-15 20:02:36 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-15 20:02:45 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-15 20:02:47 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-15 20:02:47 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-15 20:02:48 [D]click_element_at:144 - Clicked element at position (335, 490)
12-15 20:02:48 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-15 20:02:48 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-15 20:02:48 [D]acquire:101 - [ui_lock] released: chat_backfill
12-15 20:04:25 [I]send_playing_message:123 - Hidden "无尽 - Supper Moment • 世界变了样 2014-05-16"
12-15 20:08:43 [I]send_playing_message:123 - Hidden "经过一些秋与冬 - Dear Jane • 101 2016-12-12"
=== MARKERS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== COUNTS ===
D=1927
I=2153
W=36
E=1
C=29
Traceback=0
```

- **心跳判断**：首轮主日志 size=395097/mtime=`20:04:25`；复检 size=395204/mtime=`20:08:43`（+107 B，末条距复检 1m23s），持续增长；无 `Application stopped`、无暂停/重启、进程 PID 与启动时间未变；HEAD 未变。故【已证实】当前构建健康活跃。
- 说明：首轮快照计数（D=1927/I=2152/W=36/E=1/C=29/TB=0）即为 24h 分析脚本按时间戳截点 `<=20:05:51` 的 #593 段计数（n=4145，见 patrol 报告 §2.1/§2.2.1），两者一致；复检新增 1 条 I（20:08:43）。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `20:05:51` 首轮与 `20:10:06` 复检均满足：Appium `/status` 200 且 `ready:true`；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行；当前 run 无 `Application stopped` / 暂停标记。
- 进程起始时间（Appium `12-14 22:35:47`、SharePlay `12-15 06:02:14`）均早于本轮巡检开始（`20:05:51`）；SharePlay 三件套 PID `1973528/1973557/1973560` 与 run37 部署报告 §3.4、run38/run39 健康报告记录一致，证明是 run37 部署启动的进程，**不是本轮动作**。
- 未执行 `ctrl+c`、`kill -TERM`、`./appium.sh`、`./run.sh`，也未打断任何在途会话。
- 14:30:19 的 `stop:94 - Timer manager stopped` 经上下文核实是用户 `@我 timer` 命令（`acquire:95 [ui_lock] acquired: command:timer` → `stop:94` → `silent command suppressed screen message: 功能已停止` → `6/6 commands processed`），进程继续运行、日志接着写入，**不构成停机**；同轮 22:06:59/23:12:32/23:54:14/03:56:39 的同类行属旧构建停机/单人控制台停止【已证实】。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 4
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 4
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run40_snap.sh && bash /tmp/run40_snap.sh > /tmp/run40_snap.out 2>&1 && echo RUN40_SNAP_DONE"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run40_snap.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run40_analyze.py && (python3 /tmp/run40_analyze.py > /tmp/run40_an_out.txt 2>&1 &) && echo RUN40_AN_STARTED"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /tmp/run40_analyze.py /tmp/run40_an_out.txt 2>&1 && echo CHECK40"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run40_an_out.txt && tail -n 3 /tmp/run40_an_out.txt && echo AN_TAIL40"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '^=== ' /tmp/run40_an_out.txt; echo IDX40_DONE"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run40_an_out.txt; echo CHUNK1_END"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '549,700p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '549,598p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '699,760p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '761,813p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '813,870p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '870,940p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '941,1000p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1000,1039p' /tmp/run40_an_out.txt"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run40_recheck.sh && bash /tmp/run40_recheck.sh > /tmp/run40_recheck.out 2>&1 && echo RECHECK40_DONE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run40_recheck.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run40_detail.sh && bash /tmp/run40_detail.sh > /tmp/run40_detail.out 2>&1 && echo DETAIL40_DONE"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,75p' /tmp/run40_detail.out"（及 76-160、808-832 片段）
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run40_ctx.sh && bash /tmp/run40_ctx.sh > /tmp/run40_ctx.out 2>&1 && echo CTX40_DONE"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,85p' /tmp/run40_ctx.out"（及 86-170、171-242）
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run40_q.sh && bash /tmp/run40_q.sh > /tmp/run40_q.out 2>&1 && echo Q40_DONE"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run40_q.out && cat /tmp/run40_q.out"
```

- 远端 `/tmp` 只读辅助文件：`run40_snap.sh/.out`、`run40_app_status.json`、`run40_analyze.py`、`run40_an_out.txt`、`run40_recheck.sh/.out`、`run40_app_status2.json`、`run40_detail.sh/.out`、`run40_ctx.sh/.out`、`run40_q.sh/.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 20:05:51 与 20:10:06 两次快照原始输出（§2）。 |
| 当前 run 自 `06:02:28` 起无停机、无暂停残留 | 【已证实】 | `UShareIPlay.log` 中 `Application stopped`=0、`toggle_paused`=0、`paused by !stop`=0，`logger 设置完成`=2、`开始主监控循环`=1（均 06:02:28）；见 [run40-patrol-report.md](./run40-patrol-report.md) §2.4。 |
| 14:30:19 `Timer manager stopped` 非停机 | 【已证实】 | 上下文为 `/timer` 命令执行（`command:timer` → `stop:94` → 回复 `功能已停止`），同秒 `6/6 commands processed`；进程 PID 与日志心跳不变（§3）。 |
| 当前进程由 run37 部署启动 | 【已证实】 | `ps` 起始时间 `06:02:14` 与 `docs/patrol/run37-deploy-report.md` §3.4 / run38、run39 健康报告记录的 PID `1973528/1973557/1973560` 一致；本 worker 未执行任何恢复命令。 |
| `logs/160`、`logs/\[W\]` 两个 131B 杂散文件 | 【未验证】 | 沿用 run38/run39 观察；按纪律未查看内容、未清理。 |
| 当前构建 W=36 / E=1 的明细 | 【已证实】 | 详见 [run40-patrol-report.md](./run40-patrol-report.md) §2.2.1：全部为事件驱动瞬态（12 对聊天窗关闭兜底、seat/greet 瞬态、08:39 入口缺失、12:02 stale），无周期签名；Traceback=0。 |
| 新增 16:54:07 房主礼物事件 `Gift received` | 【已证实】 | 当前构建 `dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')`（heat_value=0 的 owner gift 分支），`handle_gift_receive` 处理一次、感谢消息一条；无重复派发；不等同于热力贡献（`Heat contribution received`=0）。 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` 含 `12-15` 行 | 【推断】 | 文件 mtime `2026-07-09 17:30:04`（早于 2026-12-15），其内 `12-15 ...` 行按文件名/mtime 应属更早年份（2025-12-15）历史记录，已从本轮 24h 统计中排除；未修改该文件。 |
| O16（Appium 无独立崩溃日志） | 【本轮未复查】 | 本轮健康检查未重取 `~/.appium` / journal；沿用 run35/run36/run38/run39 观察项。 |
