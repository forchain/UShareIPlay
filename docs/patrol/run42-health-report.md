# run42 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_1c0cf941719d`；dispatch：`ctx_c60b6d7b9c7d`；轮次：run42（2026-12-16 05:0x CST）。
- 时间基准：远端 `2026-12-16 05:07:18 CST`（首轮快照）→ `2026-12-16 05:17:35 CST`（复检，间隔 **10m17s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- **本轮未执行任何恢复动作**：05:07:18 首轮与 05:17:35 复检均健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核与 issue 巡检见 [run42-patrol-report.md](./run42-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run42_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64 上传到 `/tmp` 再 bash 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。所有脚本均 `echo <b64> \| base64 -d > /tmp/run42_*.sh/.py` 后以 `bash`/`python3` 执行；分析/长脚本在 `w1:pA`。一次带 `;` 的只读展示命令未被面板执行（无副作用），随后改为单命令或脚本执行。 |
| 4 | 注入前 `pane read --source recent-unwrapped --lines 5` 确认面板停在 shell 提示符 | **遵守**。首轮注入前确认 `w1:p9` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $`、`w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/logs $`；后续只向同一 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`（ChainerTrader）。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令。 |
| 7 | 不清理远端 `/tmp/run42_*` 之外历史文件；不删 `logs/` 文件 | **遵守**。未删除/改名/截断任何日志或历史文件（`160`、`\[W\]`、旧 chat 均原样）。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run42-health-report.md`、`docs/patrol/run42-patrol-report.md`；不 `git add/commit/push` | **遵守**。仅新增这两份文档；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志两次快照 `mtime` 从 `05:06:32` 推至 `05:17:12`（末条距复检 23s），size `208711 → 209050`（+339 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（PID 与 run41 相同）** | `2218109 bash ./run.sh`（`Tue Dec 15 23:52:05 2026`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`05:06:32`、size=208711；复检 mtime=`05:17:12`、size=209050（+339 B，新 3 条 `send_playing_message` I 级）；复检末条 `12-16 05:17:12 [I]send_playing_message:123 - Hidden "雨 - P' • 雨 2020-03-20"`（距取数 23s）。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（两次快照一致）。 |
| 当前 run 存活 | **当前 run 自 23:52:18 起无停机；`Application stopped`=0** | 当前 `UShareIPlay.log` 两次快照：`Application stopped`=0、`logger 设置完成`=2（23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（23:52:18）、`toggle_paused`=6、`paused by !stop`=3；复检主日志级别计数 D=756 / I=1084 / W=26 / E=8 / C=28 / Traceback=5。 |
| 房间状态 | **新房间 `FM15321640`** | 当前 #593B 日志 `23:53:07 Room verified at room_id_event: FM15321640`（23:52:27 `派对关闭了` → 23:52:28–38 建房 → 23:53:07 校验）；运行正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run42_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`e7017793`（#593）由 `12-15 23:52:05` 启动的进程（PID `2218109/2218132/2218136`，与 run41 记录一致）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长（+339 B）且两次快照 PID/启动时间/HEAD 均未变；本轮未做任何恢复。**（上次人工停止/重启 `23:50:25 → 23:52:18` 发生在 run41 巡查前，已在其报告记录；本 24h 窗口内复核见 patrol 报告 §2.4。）

---

## 1. 面板清单（`pane list`，05:06 CST 取，实测）

| 面板 | 标题 / 用途（实测） | cwd | 本轮是否注入 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p9` | 仓库 shell（首轮/复检快照在此执行） | `/home/tony/github.com/forchain/UShareIPlay` | 是（仅只读脚本/展示命令） |
| `w1:pA` | logs shell（分析/上下文脚本在此执行） | `/home/tony/github.com/forchain/logs` | 是（仅只读脚本/展示命令） |
| `w1:p5` / `w1:pC` | logs shell（备份分析面板） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 否（未触碰） |

---

## 2. 当前健康快照（`05:07:18` 首轮 / `05:17:35` 复检）

### 2.1 首轮快照（`05:07:18 CST`，`w1:p9`，`/tmp/run42_snap1.out`）

```text
=== DATE ===
Wed Dec 16 05:07:18 AM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run42_snap1.out） ===
-rw-rw-r-- 1 tony tony      131 12-15_02:25 160
-rw-rw-r-- 1 tony tony      131 12-14_10:19 \[W\]
-rw-rw-r-- 1 tony tony    10844 12-14_23:12 chat_2026-12-14_23-12-15.log
-rw-rw-r-- 1 tony tony    17957 12-15_03:43 chat_2026-12-15_03-43-42.log
-rw-rw-r-- 1 tony tony     2349 12-15_06:01 chat_2026-12-15_06-01-15.log
-rw-rw-r-- 1 tony tony    49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony    10413 12-16_05:02 chat.log
-rw-rw-r-- 1 tony tony   220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony    50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony   508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony   208711 12-16_05:06 UShareIPlay.log
=== MAIN LOG STAT ===
size=208711 mtime=2026-12-16 05:06:32.833210180 +0800
=== MAIN LOG TAIL 30 ===
12-16 05:00:52 [I]send_message:203 - Entered message (attempt 1): Updating topic to 学习工作必备
12-16 05:00:52 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 05:00:55 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Updating topic to 学习工作必备
12-16 05:00:55 [I]send_playing_message:123 - Hidden "早安，全世界 - 刘捷 • ONE DAY 2017-12-25"
12-16 05:01:53 [D]wait_for_element_clickable:111 - Found clickable element: chat_room_title
12-16 05:01:53 [D]click_element_at:144 - Clicked element at position (157, 82)
12-16 05:01:54 [D]check_and_correct_room_type:1983 - Inspected in-room party type: ''
12-16 05:01:54 [D]check_and_correct_room_type:1987 - Party type already target/different (''), no switch needed
12-16 05:01:54 [I]_detect_notice_reset:1672 - Current room notice: sorry, hello, excuse me
12-16 05:01:54 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_entry
12-16 05:01:55 [D]click_element_at:144 - Clicked element at position (338, 466)
12-16 05:01:55 [I]edit_row:390 - Updating room title: 助眠｜深度专注
12-16 05:01:56 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_input
12-16 05:01:56 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_confirm
12-16 05:01:57 [I]_title_after_success:216 - Updated current title to: 深度专注
12-16 05:01:57 [D]wait_for_element:59 - Found  element: room_name_in_dialog
12-16 05:01:58 [I]ensure_closed:757 - Room info window is open, attempting to close via close_drawer UI action
12-16 05:01:58 [D]wait_for_element_clickable:111 - Found clickable element: room_info_close
12-16 05:01:58 [D]wait_for_element_disappear:142 - Element room_info_close disappeared dynamically
12-16 05:01:58 [I]ensure_closed:759 - Successfully closed room info window via close_drawer
12-16 05:01:58 [I]clear_pending_ui_update:1450 - Cleared pending theme UI update flag
12-16 05:01:58 [I]update:63 - 标题更新成功: 深度专注
12-16 05:01:59 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 05:02:00 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 05:02:00 [I]send_message:203 - Entered message (attempt 1): 标题已更新为: 深度专注
12-16 05:02:00 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 05:02:03 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: 深度专注
12-16 05:02:42 [I]send_playing_message:123 - Hidden "Orange Spice - Leonard Cook • Unique Vol.1 : Piano Expression (piano mood, peaceful piano) 2018-01-30"
12-16 05:05:05 [I]send_playing_message:123 - Hidden "For Stormboy - Rhiannon Bannenberg • Ambrosia (Official Soundtrack) 2015-07-28"
12-16 05:06:32 [I]send_playing_message:123 - Hidden "Home - Toby Fox • UNDERTALE Soundtrack 2015-09-15"
=== MAIN LOG LEVEL COUNTS ===
D=756
I=1081
W=26
E=8
C=28
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- 注：`Traceback` 在本快照为**行计数**（`grep -c Traceback` = 5）；24h 分析脚本按「记录文本含 Traceback 计 1」复核同为 5（见 patrol 报告 §2.1）。

### 2.2 复检快照（`05:17:35 CST`，距首轮 10m17s，`w1:p9`，`/tmp/run42_snap2.out`）

```text
=== DATE ===
Wed Dec 16 05:17:35 AM CST 2026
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
size=209050 mtime=2026-12-16 05:17:12.794928951 +0800
=== MAIN LOG TAIL（末 8 行，逐字节选） ===
12-16 05:02:03 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: 深度专注
12-16 05:02:42 [I]send_playing_message:123 - Hidden "Orange Spice - Leonard Cook • Unique Vol.1 : Piano Expression (piano mood, peaceful piano) 2018-01-30"
12-16 05:05:05 [I]send_playing_message:123 - Hidden "For Stormboy - Rhiannon Bannenberg • Ambrosia (Official Soundtrack) 2015-07-28"
12-16 05:06:32 [I]send_playing_message:123 - Hidden "Home - Toby Fox • UNDERTALE Soundtrack 2015-09-15"
12-16 05:08:25 [I]send_playing_message:123 - Hidden "想和你漫步在午后 - 夏小调 • 没有你的夏天 2020-08-13"
12-16 05:12:12 [I]send_playing_message:123 - Hidden "Walker - Awake (《行者》 - 醒来) - Simeon Walker • Preface 2016-07-07"
12-16 05:17:12 [I]send_playing_message:123 - Hidden "雨 - P' • 雨 2020-03-20"
=== MAIN LOG LEVEL COUNTS ===
D=756
I=1084
W=26
E=8
C=28
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- 复检时刻（05:17:35）附近 `ls -la --time-style=+%m-%d_%H:%M` 关键行：`UShareIPlay.log 209050 12-16_05:17`、`UShareIPlay_2026-12-15_23-50-25.log 508495 12-15_23:50`、`UShareIPlay_2026-12-15_06-02-04.log 50867 12-15_06:02`、`UShareIPlay_2026-12-15_03-56-39.log 220480 12-15_03:56`、`chat.log 10413 12-16_05:02`、`chat_2026-12-15_23-50-14.log 49317 12-15_23:50`、`chat_2026-12-15_06-01-15.log 2349 12-15_06:01`、`chat_2026-12-15_03-43-42.log 17957 12-15_03:43`、`chat_2026-12-14_23-12-15.log 10844 12-14_23:12`、`160 131 12-15_02:25`（旧文件 size/mtime 均未变）。
- **心跳判断**：首轮主日志 size=208711 / mtime=`05:06:32`；复检 size=209050 / mtime=`05:17:12`（+339 B、+3 条 I 级 `send_playing_message`、末条距复检 23s < 60s）；复检前后 PID（`1871612/1871615/2218109/2218132/2218136`）、启动时间（`12-14 22:35:47` / `12-15 23:52:05/06`）、HEAD（`e7017793`）均未变；`Application stopped`=0、`logger 设置完成`=2（23:52:18）、`开始主监控循环`=1（23:52:18）；故【已证实】当前构建与当前进程健康活跃。
- 两轮快照间落在 24h 窗口终点（05:07:18）之后的记录共 **3 条**（05:08:25、05:12:12、05:17:12，全为 I 级 `send_playing_message`；W/E/TB=0），见 patrol 报告 §2.5「窗外观察」。
- 首轮快照主日志计数（D=756/I=1081/W=26/E=8/C=28/TB=5，n=1899）与 24h 分析脚本 #593B 段（`UShareIPlay.log` 23:52:18→05:06:32）完全一致（patrol 报告 §2.1）。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `05:07:18` 首轮与 `05:17:35` 复检均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行；当前 run 自 `23:52:18` 起无 `Application stopped` / 无重启。
- 两次快照进程 PID `2218109/2218132/2218136` 与启动时间 `12-15 23:52:05/06` 完全一致，且 Appium PID `1871612/1871615`（`12-14 22:35:47`）一致，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- （背景，非本轮动作）`12-15 23:50:25` 曾由操作员 `/end` + 控制台 Ctrl+C 停止，`23:52:05` 手动 `bash ./run.sh` 重启，`23:52:18` logger 完成并重建房间 `FM15321640`；该事件在 run41 巡查前发生、已在 run41 报告记录；现在它落入 run42 的 24h 窗口，按停机口径计入（见 patrol 报告 §2.4，人工控制台停止/手动重启 113s）。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run42_snap.sh && bash /tmp/run42_snap.sh > /tmp/run42_snap1.out 2>&1 && echo DONE42_SNAP1"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,45p' /tmp/run42_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '46,140p' /tmp/run42_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "tail -n 40 /tmp/run42_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run42_ls.sh && bash /tmp/run42_ls.sh > /tmp/run42_ls.out 2>&1 && echo DONE42_LS"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run42_ls.out"
herdr --machine ushare-play-103 pane run w1:p9 "date"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run42_snap.sh > /tmp/run42_snap2.out 2>&1 && echo DONE42_SNAP2"
herdr --machine ushare-play-103 pane run w1:p9 "awk '/=== DATE/,/=== LOGS LS/' /tmp/run42_snap2.out && awk '/=== MAIN LOG STAT/,0' /tmp/run42_snap2.out"
herdr --machine ushare-play-103 pane run w1:p9 "ls -la --time-style=+%m-%d_%H:%M /home/tony/github.com/forchain/logs/ | grep -E '12-15|12-16|chat.log|UShareIPlay.log' | grep -v 'chat_2026-07' | tail -25"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_peek.sh && bash /tmp/run42_peek.sh > /tmp/run42_peek.out 2>&1 && echo DONE42_PEEK"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run42_peek.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_analyze.py && python3 /tmp/run42_analyze.py > /tmp/run42_an.out 2>&1 && echo DONE42_AN"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run42_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '^=== ' /tmp/run42_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '<seg>' /tmp/run42_an.out"  （按段读取：573-687、688-836、837-984、1319-1390、1355-1390 等）
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_extra.sh && bash /tmp/run42_extra.sh > /tmp/run42_extra.out 2>&1 && echo DONE42_EXTRA"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run42_extra.out"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run42_extra.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_head.sh && bash /tmp/run42_head.sh > /tmp/run42_head.out 2>&1 && echo DONE42_HEAD"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run42_head.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_ctx.sh && bash /tmp/run42_ctx.sh > /tmp/run42_ctx.out 2>&1 && echo DONE42_CTX"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run42_ctx.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,95p' /tmp/run42_ctx.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '96,176p' /tmp/run42_ctx.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_check2.py && echo UPLOADED42_CHECK2"
herdr --machine ushare-play-103 pane run w1:pA "date"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run42_outside.sh && bash /tmp/run42_outside.sh > /tmp/run42_outside.out 2>&1 && echo DONE42_OUTSIDE"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run42_check2.py > /tmp/run42_check2.out 2>&1 && echo DONE42_CHECK2"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run42_outside.out /tmp/run42_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run42_outside.out && echo ----CHECK2---- && cat /tmp/run42_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '837,844p' /tmp/run42_an.out"
herdr --machine ushare-play-103 pane read w1:p9|w1:pA --source recent-unwrapped --lines <N>   （多次，读回输出）
```

- 远端 `/tmp` 只读辅助文件：`run42_snap.sh`、`run42_snap1.out`、`run42_snap2.out`、`run42_app_status.json`、`run42_ls.sh/.out`、`run42_peek.sh/.out`、`run42_analyze.py`、`run42_an.out`、`run42_idx.out`、`run42_extra.sh/.out`、`run42_head.sh/.out`、`run42_ctx.sh/.out`、`run42_outside.sh/.out`、`run42_check2.py/.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 05:07:18 与 05:17:35 两次快照原始输出（§2）。 |
| 当前 run（23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1（23:52:18）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥10 分钟且心跳已证实 | 【已证实】 | 首轮 05:07:18 → 复检 05:17:35（10m17s）；size 208711→209050（+339 B）；mtime 05:06:32→05:17:12；末条距复检 23s（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3、§4）。 |
| 房间 `FM15321640` | 【已证实】 | #593B `23:53:07 Room verified at room_id_event: FM15321640`；当前进程运行正常。 |
| `logs/160` 仍在（131 B，mtime 12-15_02:25）；`logs/\[W\]` 存在（131 B，mtime 12-14_10:19） | 【已证实（存在性）；内容未查看】 | 本轮 `find` 实测路径 `/home/tony/github.com/forchain/logs/\[W\]`（文件名含字面反斜杠与方括号）；run41 报告的 `ls '[W]'` 未命中是该次查名未转义反斜杠所致。未查看内容、未清理。 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30:04，含 1233 行匹配 `12-15\|12-16`） | 【推断：更早年份历史】 | 按文件名日期与 mtime 早于本轮窗口起点（12-15 05:07:18），判为更早年份历史记录，已从 24h 统计排除；未修改。 |
| 24h 窗口统计、W/E 签名聚类、周期性 WARNING 判定、停机/可用性、回归复核 | 【已证实】 | 详见 [run42-patrol-report.md](./run42-patrol-report.md)（窗口 `12-15 05:07:18 → 12-16 05:07:18`；全窗口 n=7406，W=84 / E=11 / TB=6；无周期性 WARNING；可用性 ≈99.84%；#589/#592 命中 1 次生产热力贡献样本）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run41 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）、无新的 Ctrl+C 卡死样本（该次停止发生于 23:50:25 且经正常 console 流程退出）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD 拒绝窗口 | 【未验证/P4 未命中】 | 本轮命中 1 次生产热力贡献样本（00:05:29 IFF +4995 heat，单次、数值一致），但非脚本化 AC-E2E；P4 拒绝分支仍 0 命中（patrol 报告 §3、§8）。 |
