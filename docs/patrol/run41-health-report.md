# run41 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_f87ea6b5b15c`；dispatch：`ctx_4263a191d0f2`；轮次：run41（2026-12-16 00:0x CST）。
- 时间基准：远端 `2026-12-16 00:04:30 CST`（首轮快照）→ `2026-12-16 00:16:45 CST`（复检，间隔 12m15s）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端源码、未 reset/checkout/stash/clean、未 `git pull`、未清理历史遗留文件**。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- **本轮未执行任何恢复动作**：00:04:30 首轮与 00:16:45 复检均健康，按「服务健康时不要重启」保持原样。远端 **23:50:25 曾发生一次人工控制台停止、23:52:05 已由外部手动重启**（`ps` 启动时间 `23:52:05`；日志 `Entering console mode`/`Stopping the monitoring...`/`Application stopped` → 下一次 `logger 设置完成` `23:52:18`）；该重启发生在巡查开始前，**不是本轮动作**。
- 本轮 24h 日志复核与 issue 巡检见 [run41-patrol-report.md](./run41-patrol-report.md)。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志 `00:04:23` 末条，复检 `00:16:41` 持续出新行（size 72907→122906，+49999 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话。`23:50:25` 停止 / `23:52:05` 重启均非本轮动作（见 §3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node …/appium`，起于 `12-14 22:35:47`（沿用旧进程，未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（新 PID）** | `2218109 bash ./run.sh`（`12-15 23:52:05`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）。**与 run40 基线 PID `1973528/1973557/1973560`（06:02:14 起）不同**，原因见 §3。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`00:04:23`、size=72907；复检 mtime=`00:16:41`、size=122906（+49999 B）；复检末行 `12-16 00:16:41 [D]acquire:101 - [ui_lock] released: chat_backfill`（查询时 00:17:01 又出新行）。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（全部保持原样）。 |
| 当前 run 存活 | **当前 run 自 23:52:18 起无停机；当前日志仅有操作员 `!stop` 暂停记录** | 当前 `UShareIPlay.log` 首轮快照：`Application stopped`=0、`toggle_paused`=2、`paused by !stop`=1、`logger 设置完成`=2（23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（23:52:18）；复检 `toggle_paused`=6、`paused by !stop`=3（新增为窗外 00:07–00:11 的控制台 `!stop` 暂停/恢复），仍 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1。 |
| 房间状态 | **新房间 `FM15321640`** | 23:50:04 控制台 `/end` 结束旧房间；23:52:05 重启后 23:52:27 `派对关闭了`、23:52:31–38 重新创建派对、23:53:07 `Room verified at room_id_event: FM15321640`（旧房间 `FM18633292` 不再使用）。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run41_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`。 |

> 一句话：**远端当前健康——`e7017793`（#593，run37 #592 修复）当前由 `23:52:05` 手动重启的进程运行（PID `2218109/2218132/2218136`），Appium 200/ready、adb 两台 device、日志持续活跃；巡查前约 12 分钟曾由人工 `/end` + 控制台 Ctrl+C 停止并于 `23:52:05` 重启，本轮未做任何恢复。**

---

## 1. 面板清单（`pane list`，00:04 取）

| 面板 | 标题 / 用途（已复核） | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` | 仓库 shell（首轮快照 / 复检在此执行） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pA` | logs shell（分析/详情脚本在此执行） | `/home/tony/github.com/forchain/logs` |
| `w1:p5` / `w1:pC` | logs shell（未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` |

- 与任务提示面板分工基本一致；仅向 `w1:p9` 与 `w1:pA` 注入过命令，未向 `w1:p1`/`w1:pB` 注入任何输入，未切换焦点。注入前以 `pane read` 确认 `w1:p9` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $`、`w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/logs $` 提示符【已证实】。

---

## 2. 当前健康快照（`00:04:30` 首轮 / `00:16:45` 复检）

### 2.1 首轮快照（`00:04:30 CST`，`w1:p9`）

```text
=== DATE ===
2026-12-16 00:04:30 CST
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
2218109 4183315 Tue Dec 15 23:52:05 2026 bash ./run.sh
2218132 2218109 Tue Dec 15 23:52:06 2026 uv run ushareiplay
2218136 2218132 Tue Dec 15 23:52:06 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=72907 mtime=2026-12-16 00:04:23.587184928 +0800
=== MAIN LOG TAIL 20 ===
12-16 00:04:22 [C]update_online_users:238 - User entered: Outlier
12-16 00:04:22 [C]update_online_users:238 - User entered: Chainer
12-16 00:04:22 [I]update_online_users:243 - Updated online users list: 5 users
12-16 00:04:22 [I]update_online_users:244 - Online users: Chainer, Joyer, Macaron, Outlier, 𝐎𝐫𝐞𝐨.！🍪
12-16 00:04:22 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-16 00:04:22 [I]user_count:112 - User count updated: 3 -> 4
12-16 00:04:22 [I]_log_info:336 - 进入命令触发 (ctx=无), 为 Outlier 入队 1 条命令
12-16 00:04:22 [D]check_seats_on_entry:1085 - Starting seat check for user Outlier
12-16 00:04:22 [I]_log_info:336 - 进入命令触发 (ctx=无), 为 Chainer 入队 1 条命令
12-16 00:04:22 [D]check_seats_on_entry:1085 - Starting seat check for user Chainer
12-16 00:04:22 [I]check_seats_on_entry:1094 - Found reservation for user Outlier on seat 9
12-16 00:04:22 [I]check_seats_on_entry:1116 - Auto-renewing reservation for user Outlier (level 9) with duration 9 hours
12-16 00:04:22 [I]check_seats_on_entry:1094 - Found reservation for user Chainer on seat 9
12-16 00:04:22 [I]check_seats_on_entry:1116 - Auto-renewing reservation for user Chainer (level 9) with duration 9 hours
12-16 00:04:22 [I]check_seats_on_entry:1120 - Successfully auto-renewed reservation for user Outlier
12-16 00:04:22 [D]acquire:95 - [ui_lock] acquired: seat_check:9
12-16 00:04:22 [I]check_user_specific_seat:1244 - expanding seats for check
12-16 00:04:23 [I]expand:349 - Expanded seat panel
12-16 00:04:23 [I]check_seats_on_entry:1120 - Successfully auto-renewed reservation for user Chainer
12-16 00:04:23 [I]send_screen_message:63 - Silent command suppressed screen message: [00:04:23] admin ... @Outlier
=== MAIN LOG LEVEL COUNTS ===
D=238
I=370
W=9
E=4
C=7
Traceback=3
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=2
paused by !stop=1
logger 设置完成=2
开始主监控循环=1
```

- 当前日志起始标记：`12-15 23:52:18 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler`（第 1 行）、`QQMusicHandler`（第 5 行）；`12-15 23:52:18 [I]start_monitoring:330 - 开始主监控循环...`（第 73 行）。

### 2.2 复检快照（`00:16:45 CST`，距首轮 12m15s，`w1:p9`）

```text
=== NOW ===
2026-12-16 00:16:45 CST
=== HEAD/GIT ===
e7017793a72758ec1bcdd7b8623ae457367f122e
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
1871612 4183306 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 1871612 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2218109 4183315 Tue Dec 15 23:52:05 2026 bash ./run.sh
2218132 2218109 Tue Dec 15 23:52:06 2026 uv run ushareiplay
2218136 2218132 Tue Dec 15 23:52:06 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== LOG STAT ===
size=122906 mtime=2026-12-16 00:16:41.493398201 +0800
=== LOG TAIL 8 ===
12-16 00:16:36 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-16 00:16:40 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 00:16:40 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 00:16:40 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-16 00:16:41 [D]click_element_at:144 - Clicked element at position (335, 490)
12-16 00:16:41 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-16 00:16:41 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-16 00:16:41 [D]acquire:101 - [ui_lock] released: chat_backfill
=== COUNTS ===
D=408
I=540
W=24
E=8
C=19
Traceback=5
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== W/E AFTER 00:04:30 (REPRESENTATIVE) ===
12-16 00:04:34 [W]_handle_occupied_seat:1280 - No occupant for seat 9
12-16 00:05:03 [W]wait_for_element_clickable:114 - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds
12-16 00:05:03 [E]send_message:161 - cannot find input box entry, might be in loading
12-16 00:05:03 [W]_dismiss_card:572 - Seat 9: seat card was already dismissed before close, skipping press_back
12-16 00:05:04 [W]drawer_session:639 - [online_drawer] admin:Outlier 打不开在线用户抽屉
12-16 00:05:05 [W]drawer_session:639 - [online_drawer] admin:Chainer 打不开在线用户抽屉
12-16 00:05:07 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-16 00:05:10 [W]drawer_session:639 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉
12-16 00:05:14 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-16 00:07:32 [E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback (most recent call last):
12-16 00:07:32 [W]_toggle:289 - 未找到座位面板按钮，无法切到 '收起' 状态
12-16 00:08:45 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-16 00:12:31 [E]click_element_at:148 - Error clicking element: Traceback (most recent call last):
12-16 00:12:56 [W]sweep:518 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content
12-16 00:13:06 [W]get_element_text:290 - Error getting element text: Message: The element 'By.xpath: //android.widget.TextView[@text="每日0点清零"]/preceding-sibling::android.widget.TextView' is not linked to the same object in DOM anymore; … stale-element-reference-exception
```

- **心跳判断**：首轮主日志 size=72907 / mtime=`00:04:23`；复检 size=122906 / mtime=`00:16:41`（+49999 B，末条距复检 4s），持续增长；复检前后 PID、启动时间、HEAD 均未变；`Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1；故【已证实】当前构建与当前进程健康活跃。
- 复检期间的新增 W/E（`00:04:34` 之后，**位于 24h 统计窗口终点 `00:04:30` 之外**）记录在 §5 与 patrol 报告 §2.5；不纳入 24h 统计。
- 说明：首轮快照计数（D=238/I=370/W=9/E=4/C=7/TB=3，n=628）与 24h 分析脚本当前构建 B 段（`UShareIPlay.log` 23:52:18→00:04:23）完全一致（见 [run41-patrol-report.md](./run41-patrol-report.md) §2.1/§2.2.1）。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `00:04:30` 首轮与 `00:16:45` 复检均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行；当前 run 自 `23:52:18` 起无 `Application stopped` / 无重启。
- 巡查期间进程 PID `2218109/2218132/2218136` 与启动时间 `12-15 23:52:05/06` 两次快照未变，证明本轮未重启、未打断在途会话。
- **23:50:25→23:52:18 的停止/重启（巡查前）**：
  - `23:50:04` 控制台输入 `/end`（`_console_input:173 - /end`）→ `23:50:18–20` `end_party_ui` 结束派对 → `23:50:25` `start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...` → `start_monitoring:370 - Stopping the monitoring...` → `stop:407 - Application stopped`。源码 `src/ushareiplay/bootstrap/runtime_loop.py:365-371` 中该两行来自 `except KeyboardInterrupt` 分支（即人工终端中断信号），与 run40 记录的 23:12/23:54 人工控制台停止同型。
  - `ps` 显示新 `bash ./run.sh` 起始于 `12-15 23:52:05`，日志 `logger 设置完成` `23:52:18`；随后 `try_enter_existing_party` 23:52:27 `派对关闭了` → 23:52:31–38 创建新派对 → 23:53:07 `Room verified at room_id_event: FM15321640`。进程停止至新 logger 间隔 **113s**，属人工控制台停止/手动重启；**不是本轮动作**。
- 未执行 `ctrl+c`、`kill -TERM`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run41_snap.sh && bash /tmp/run41_snap.sh > /tmp/run41_snap.out 2>&1 && echo RUN41_SNAP_DONE"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run41_snap.out"
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run41_ls.sh && bash /tmp/run41_ls.sh > /tmp/run41_ls.out 2>&1 && echo RUN41_LS_DONE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run41_ls.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_detail.sh && bash /tmp/run41_detail.sh > /tmp/run41_detail.out 2>&1 && echo RUN41_DETAIL_DONE"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run41_detail.out" / "sed -n '1,120p' …" / "sed -n '121,240p' …" / "tail -n 45 …"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_analyze.py && (python3 /tmp/run41_analyze.py > /tmp/run41_an.out 2>&1 &) && echo RUN41_AN_STARTED"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run41_an.out; grep -n '^=== ' /tmp/run41_an.out" 及多段 sed 读取
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_q.sh && bash /tmp/run41_q.sh > /tmp/run41_q.out 2>&1 && echo Q41_DONE"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,125p' /tmp/run41_q.out" / "sed -n '126,272p' …"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_q2.sh && bash /tmp/run41_q2.sh > /tmp/run41_q2.out 2>&1 && echo Q42_DONE"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,130p' /tmp/run41_q2.out" / "sed -n '131,275p' …"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_q3.sh && (bash /tmp/run41_q3.sh > /tmp/run41_q3.out 2>&1 &) && echo Q43_STARTED"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,110p' /tmp/run41_q3.out" / "sed -n '111,201p' …"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_q4.sh && bash /tmp/run41_q4.sh > /tmp/run41_q4.out 2>&1 && echo Q44_DONE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run41_q4.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run41_q5.sh && bash /tmp/run41_q5.sh > /tmp/run41_q5.out 2>&1 && echo Q45_DONE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run41_q5.out"
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run41_recheck.sh && bash /tmp/run41_recheck.sh > /tmp/run41_recheck.out 2>&1 && echo RECHECK41_DONE"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run41_recheck.out"
```

- 远端 `/tmp` 只读辅助文件：`run41_snap.sh/.out`、`run41_app_status.json`、`run41_app_status2.json`、`run41_ls.sh/.out`、`run41_detail.sh/.out`、`run41_analyze.py`、`run41_an.out`、`run41_q.sh/.out`、`run41_q2.sh/.out`、`run41_q3.sh/.out`、`run41_q4.sh/.out`、`run41_q5.sh/.out`、`run41_recheck.sh/.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 00:04:30 与 00:16:45 两次快照原始输出（§2）。 |
| 当前 run（23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1（23:52:18），两次快照 PID/启动时间未变（§2）。 |
| 23:50:25 停止为人工控制台 Ctrl+C；23:52:05 为手动重启 | 【已证实】 | 日志 `Entering console mode` / `Stopping the monitoring...` / `Application stopped` 23:50:25；`runtime_loop.py:365-371` 该分支由 `KeyboardInterrupt` 触发；新 `bash ./run.sh` 起始 `23:52:05`，`logger 设置完成` `23:52:18`；本轮未执行任何恢复命令（§3）。 |
| 23:50:04 的 `/end` 命令结束旧房间；23:52:31–38 创建新房间 `FM15321640` | 【已证实】 | `_console_input:173 - /end`、`end_party_ui:40/45/63`、`create_party_flow`、`verify_current_room:1095 - Room verified at room_id_event: FM15321640`（23:53:07）【已证实】。 |
| 当前日志 23:52 后 W/E/TB 明细（3 次 `_perform_swipe` Traceback、1 次 `confirm_seat` E、`!stop` 暂停导致房主落座失败等） | 【已证实】 | 见 [run41-patrol-report.md](./run41-patrol-report.md) §2.2.1/§2.2.2；均为事件驱动（创建派对时操作员 `!stop`、滚动座位面板等），非周期性（§2.3）。 |
| 复检窗口外（00:04:34–00:16:41）新增 W/E | 【已证实（窗外观察，不计入 24h 统计）】 | W 9→24、E 4→8、TB 3→5；新增 `expand_rescan_and_collapse` 00:07:32 Traceback、`click_element_at` 00:12:31 Traceback、`sweep` 00:12:56、`get_element_text` stale 00:13:06、`avatar_card` E 00:16:25 等；伴 00:07:28–00:11:32 控制台 `!stop` 暂停/恢复、`/pack redeem` `/pack open` 命令。仅作下一轮关注点，不计入本轮 24h 窗口。 |
| `logs/160` 仍存在；`logs/[W]` 已不存在 | 【已证实（存在性）；160 内容未查看】 | `ls -la 160` → 131 B，mtime `2026-12-15 02:25:31`；`ls -la '[W]'` → `No such file or directory`（相比 run40 的「两文件均在」，`[W]` 已被外部移除；非本轮动作）。按纪律未查看 `160` 内容、未清理。 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` | 【推断：更早年份历史】 | 文件仍存在：27,433,023 B，mtime `2026-07-09 17:30:04`；`grep -c '12-15\|12-16'` = 1233 行；按文件名/mtime 早于 2026-12-15，判定为更早年份（如 2025-12-15）历史记录，已从 24h 统计排除；未修改。 |
| N2（无守护）/ O16（Appium 无独立崩溃日志）/ O17（Ctrl+C 卡 `threading._shutdown`）/ O15（P2 后密集重试） | 【本轮未复查】 | 沿用 run35–run40 观察：本轮无 P2（`_init_driver`=0）；`23:50:25` 的 KeyboardInterrupt 经正常 console 流程停止，未触发 `threading._shutdown` 卡死（O17）；N2/O16 未重取 `systemd/crontab` 或 `~/.appium`/journal。 |
| 24h 窗口统计与周期性 WARNING 判定 | 【已证实】 | 详见 [run41-patrol-report.md](./run41-patrol-report.md) §2（全窗口 n=8173，当前构建 #593 n=5954 W=67/E=7/TB=4；无周期性 WARNING）。 |
| #592/#589 热力贡献真机 E2E、P4/AC-PROD | 【未验证】 | 见 patrol 报告 §3、§8；窗口内 `Heat contribution received`=0、`rejected by song protection`=0、`retrying (`=0。 |
