# run45 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_b386e8e01bc7`；dispatch：`ctx_b96de6ab2939`；轮次：run45（2026-12-16 20:0x CST）。
- 时间基准：远端首轮快照 `2026-12-16 20:07:13 CST` → 第二轮复检 `20:17:28 CST`（间隔 **10m15s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- 本地 `origin/main` 为 **`bb0b9dadba73255f80fee48044045a9266a08bce`**（`docs: 归档 run44 巡检收尾清理报告`），**远端 HEAD 与本地 `origin/main` 不一致**：远端落后 **15** 个提交（`e7017793..origin/main`，全部为 `docs: 归档/补记 run* 巡检报告` 文档提交，`git log --oneline e7017793..origin/main -- src/ tests/ config/` 为空；`e7017793` 是 `origin/main` 的祖先）；远端代码内容与 #593 一致，无代码差异。
- **本轮未执行任何恢复动作**：首轮与复检均健康，按「服务健康时不要重启」保持原样。
- 本轮窗口日志复核与 issue 巡检见 [run45-patrol-report.md](./run45-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run45_*` 只读脚本/输出；快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、以 `sed` 生成 `/tmp/run45_analyze.py` 与 `/tmp/run45_outside.py`、运行已有 `/tmp/run42_check2.py`；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。首轮与后续注入前确认 `w1:p9`/`w1:pA` 停在 `tony@ubuntu-24 ... $` 提示符；只向 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`\[W\]` 等遗留物 | **遵守**。未删除/改名/截断任何日志或历史文件（`160`、`\[W\]`、`温莉搜索结果.txt`、旧 chat 均原样）；未清理 `/tmp/run42_*`/`run43_*`/`run44_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run45-health-report.md`、`docs/patrol/run45-patrol-report.md`；不 `git add/commit/push` | **遵守**。仅新增这两份文档；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志两次快照 mtime/size 推进（快照1：`20:03:56` / 680744 B → 快照2：`20:14:59` / 681161 B，+417 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（PID 与 run43/run44 相同）** | `2218109 bash ./run.sh`（`Tue Dec 15 23:52:05 2026`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`20:03:56`、size=680744；复检 mtime=`20:14:59`、size=`681161`（+417 B，仅 I 级 +3）；`Application stopped`=0。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` 两次一致（§2）。与本地 `origin/main`（`bb0b9da`）不一致：远端落后 15 个 docs 提交，无代码差异。 |
| 当前 run 存活 | **当前 run 自 12-15 23:52:18 起无停机；`Application stopped`=0** | 当前 `UShareIPlay.log` 快照 marker：`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（12-15 23:52:18）；首轮级别计数 D=3115 / I=3525 / W=79 / E=10 / C=95 / Traceback=5；复检 `D=3115 / I=3528 / W=79 / E=10 / C=95 / Traceback=5`（仅 I +3，W/E/TB 未增）。 |
| 房间状态 | **当前房间 `FM15321640`** | 当前 #593B 日志 `12-15 23:53:07 Room verified at room_id_event: FM15321640`；窗口内 `Room verified`=0（未重建）、运行正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run45_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`e7017793`（#593）由 `12-15 23:52:05` 启动的进程（PID `2218109/2218132/2218136`，与 run43/run44 记录一致）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长且两次快照 PID/启动时间/HEAD 均未变；本轮未做任何恢复。**

---

## 1. 面板清单（`pane list`，20:0x CST 取，实测）

| 面板 | 标题 / 用途（实测） | cwd | 本轮是否注入 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p9` | 仓库 shell（首轮/复检快照在此执行） | `/home/tony/github.com/forchain/UShareIPlay` | 是（仅只读脚本/展示命令） |
| `w1:pA` | logs shell（分析/上下文脚本在此执行） | `/home/tony/github.com/forchain/logs` | 是（仅只读脚本/展示命令） |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 否（未触碰） |

---

## 2. 当前健康快照（`20:07:13` 首轮 / `20:17:28` 复检）

### 2.1 首轮快照（`20:07:13 CST`，`w1:p9`，`/tmp/run45_snap1.out`）

```text
=== DATE ===
Wed Dec 16 08:07:13 PM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run45_snap1.out） ===
-rw-rw-r-- 1 tony tony  49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony 101589 12-16_20:04 chat.log
-rw-rw-r-- 1 tony tony 220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony  50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony 508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony 680744 12-16_20:03 UShareIPlay.log
-rw-rw-r-- 1 tony tony    131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=680744 mtime=2026-12-16 20:03:56.971772445 +0800
=== MAIN LOG TAIL 30 ===
12-16 19:18:44 [I]send_playing_message:123 - Hidden "Today - 梁咏琪 • 我钟意 2004-07-28"
12-16 19:21:57 [I]send_playing_message:123 - Hidden "Needs - Tinashe • Needs (Explicit) 2023-08-18"
12-16 19:24:21 [I]should_skip_low_quality_song:380 - Skipping DJ/Remix song: Rehab (The Clarstone Remix)
12-16 19:24:21 [I]skip_song:207 - Attempting to skip current song
12-16 19:24:22 [I]skip_song:213 - Skipped Rehab (The Clarstone Remix) by The Clarstone/Amy Winehouse
12-16 19:24:22 [I]handle_song_quality_check:414 - Skipped low quality song: Rehab (The Clarstone Remix)
12-16 19:24:26 [I]send_playing_message:123 - Hidden "Bad Dreams - Teddy Swims • Bad Dreams 2024-09-13"
12-16 19:27:34 [I]send_playing_message:123 - Hidden "孤单不要怕 - JW • Tuesday 2023-05-16"
12-16 19:31:35 [I]send_playing_message:123 - Hidden "慕容雪 - 薛凯琪 • Read Me 2009-10-16"
12-16 19:35:31 [I]send_playing_message:123 - Hidden "连自己都不够快乐 - 许靖韵 • 连自己都不够快乐 2026-03-26"
12-16 19:38:50 [I]send_playing_message:123 - Hidden "Y U Gotta B Like That - Audrey Mika • Y U Gotta B Like That 2019-06-02"
12-16 19:41:10 [I]send_playing_message:123 - Hidden "This Time Around (Explicit) - Jaira Burns • Burn Slow (Explicit) 2018-07-20"
12-16 19:43:47 [I]send_playing_message:123 - Hidden "执迷不悟 (粤语版) - 何仟仟 • 执迷不悟 (粤语版) 2025-08-26"
12-16 19:47:19 [I]send_playing_message:123 - Hidden "阿门 - 容祖儿 • Hopelessly Romantic Collection 2013-12-03"
12-16 19:50:06 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-16 19:50:06 [D]_scan_missed_history:610 - last_chat=【soul星铲铲记】恭喜雨中玫瑰🌹🌹🌹刮1张银铲铲卡片铲出价值101150soul币价值奖励，赶紧去试试吧！
快去看看>>
12-16 19:50:07 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-16 19:50:15 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 19:50:18 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 19:50:18 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-16 19:50:19 [D]click_element_at:144 - Clicked element at position (335, 490)
12-16 19:50:19 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-16 19:50:19 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-16 19:50:19 [D]acquire:101 - [ui_lock] released: chat_backfill
12-16 19:50:53 [I]send_playing_message:123 - Hidden "Mean Girls - Rachel Crow • Rachel Crow 2012-06-26"
12-16 19:53:42 [I]send_playing_message:123 - Hidden "Wonderful World - Eternity ∞ • Eternity 2009-06-03"
12-16 19:56:39 [I]send_playing_message:123 - Hidden "伤情路 - 江若琳 • Innocent 2025-07-08"
12-16 19:59:54 [I]send_playing_message:123 - Hidden "戒糖失败 - 洪嘉豪 • 戒糖失败 2026-09-29"
12-16 20:03:56 [I]send_playing_message:123 - Hidden "我们一小时 - 连诗雅 • Moment 2010-11-20"
=== MAIN LOG LEVEL COUNTS ===
D=3115
I=3525
W=79
E=10
C=95
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- 补充核实：`logs/160`（131 B，`12-15_02:25`）、`logs/\[W\]`（131 B，`12-14_10:19`）、`温莉搜索结果.txt`（56747 B，`09-28_17:14`）、`chat_2026-07-09_17-30-04.log`（27,433,023 B，`07-09_17:30`）均原样存在；未查看内容、未清理。

### 2.2 复检快照（`20:17:28 CST`，距首轮 10m15s，`w1:p9`，`/tmp/run45_snap2.out`）

```text
=== DATE ===
Wed Dec 16 08:17:28 PM CST 2026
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
size=681161 mtime=2026-12-16 20:14:59.330396764 +0800
=== MAIN LOG TAIL（末 3 行） ===
12-16 20:08:17 [I]send_playing_message:123 - Hidden "Love's Leftovers（爱之剩菜） - 哇耶 • Love's Leftovers(爱之剩菜） 2026-10-09"
12-16 20:12:23 [I]send_playing_message:123 - Hidden "patience (feat. GANGGA) - Moon Sujin (문수진)/GANGGA • patience (feat. GANGGA) 2026-09-15"
12-16 20:14:59 [I]send_playing_message:123 - Hidden "First Time - Jessie Ware • Glasshouse (Deluxe Edition) 2017-10-20"
=== MAIN LOG LEVEL COUNTS ===
D=3115
I=3528
W=79
E=10
C=95
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

- **心跳判断**：首轮主日志 size=680744 / mtime=`20:03:56`；复检 size=681161 / mtime=`20:14:59`（**+417 B**；级别计数 D 3115→3115、I 3525→3528（+3）、C 95→95，**W=79 / E=10 / TB=5 均未增加**）；新增 3 条全为 `send_playing_message` 心跳（20:08:17、20:12:23、20:14:59）。
- 两次快照 PID（`1871612/1871615/2218109/2218132/2218136`）、启动时间（`12-14 22:35:47` / `12-15 23:52:05/06`）、HEAD（`e7017793`）完全一致；Appium `/status` 两次均 HTTP 200 / ready:true；adb 两台 device；`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18）、`开始主监控循环`=1（12-15 23:52:18）；`git status --short` 两次一致（` M appium.sh` / `?? 200` / `?? 260` / `?? 300`）。
- **段外复检窗口**（`20:07:13 →` 脚本运行到 `20:16:50`，不计入窗口统计）：主日志新增 **3 条**（D=0 / I=3 / C=0 / W=0 / E=0 / TB=0，20:08:17→20:14:59，全为 `send_playing_message` 心跳）；chat.log 新增 **8 条**（D=0 / I=8 / W=0 / E=0 / C=0 / TB=0，20:10:27→20:16:50，全为系统抽奖/刮卡播报）；无 W/E/TB、无 `Application stopped`、无新用户/命令事件。详见 [run45-patrol-report.md](./run45-patrol-report.md) §2.5。

- 心跳已证实：size +417 B、mtime 推进至 `20:14:59`；W/E/TB 在两次快照间未增加（W=79 / E=10 / TB=5）；两次快照 PID/启动时间/HEAD 未变。复检时刻距首轮 10m15s，满足 ≥10 分钟间隔。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `20:07:13` 与复检均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行。
- 两次快照进程 PID `2218109/2218132/2218136` 与启动时间 `12-15 23:52:05/06` 完全一致，且 Appium PID `1871612/1871615`（`12-14 22:35:47`）一致，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- 窗口内无停机、无 P2；仅 run43 报告中记录的 12-15 23:50–23:52 人工控制台停止/手动重启（113s）仍落在滚动 24h 参考范围内，非本轮动作。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 8
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 8
herdr --machine ushare-play-103 pane run w1:p9 "ls -l /tmp/run43_snap.sh /tmp/run42_analyze.py /tmp/run42_check2.py /tmp/run43_outside.py /tmp/run44_analyze.py /tmp/run44_outside.py 2>&1"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run45_snap1.out 2>&1 && echo DONE45_SNAP1"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,45p' /tmp/run45_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '45,135p' /tmp/run45_snap1.out"
...（分析命令见 patrol 报告 §10）...
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 2
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run45_snap2.out 2>&1 && echo DONE45_SNAP2"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 4
herdr --machine ushare-play-103 pane run w1:p9 "awk '/^=== DATE ===/,/^=== LOGS LS ===/ {print} /^=== MAIN LOG STAT ===/,0 {print}' /tmp/run45_snap2.out | head -130"
herdr --machine ushare-play-103 pane run w1:pA "sed 's/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/WIN_END = datetime(2026, 12, 16, 20, 7, 13)/' /tmp/run43_outside.py > /tmp/run45_outside.py && python3 /tmp/run45_outside.py > /tmp/run45_outside.out 2>&1 && echo DONE45_OUTSIDE && cat /tmp/run45_outside.out"
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run45_snap1.out`、`run45_analyze.py`、`run45_an.out`、`run45_check2.out`、`run45_snap2.out`、`run45_outside.py`、`run45_outside.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 20:07:13 与复检两次快照原始输出（§2）。 |
| 当前 run（12-15 23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1（12-15 23:52:18）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥10 分钟且心跳已证实 | 【已证实】 | 首轮 20:07:13 → 复检 20:17:28（10m15s）；size 680744 → 681161 B（+417 B）；mtime 20:03:56 → 20:14:59（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3、§4）。 |
| 房间 `FM15321640` | 【已证实】 | 当前 #593B `12-15 23:53:07 Room verified at room_id_event: FM15321640`；窗口内无重建。 |
| 远端 HEAD（`e7017793`）与本地 `origin/main`（`bb0b9da`）不一致 | 【已证实】 | 远端落后 15 个 `docs:` 提交（全部为巡检报告归档/收尾提交，`src/` 无差异）；`e7017793` 是 `origin/main` 祖先，远端代码等价 #593。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls | grep` 实测仍在（`160` 131 B `12-15_02:25`、`\[W\]` 131 B `12-14_10:19`、`温莉搜索结果.txt` 56747 B `09-28_17:14`、旧 chat 27,433,023 B `07-09_17:30`）；均未清理、未修改。 |
| 窗口日志统计、W/E 签名、周期性 WARNING 判定、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run45-patrol-report.md](./run45-patrol-report.md)（窗口 `12-16 15:06:51 → 20:07:13`；n=1491，W=16/E=0/TB=0；n≥2 签名 3 个均为已知聊天窗关闭兜底/sweep，事件驱动非周期；P4 本窗 0 命中；可用性 100.00%）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run44 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点 | 【未验证/仍缺第 2 整点】 | 本窗无热力贡献样本（`Heat contribution received`=0）；本窗无 Timer 拒绝样本（`rejected by song protection`=0），仍只有 run44 的 1 个整点（patrol 报告 §3、§8）。 |
