# run43 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_8de44f027c57`；dispatch：`ctx_219db866c5b2`；轮次：run43（2026-12-16 10:0x CST）。
- 时间基准：远端 `2026-12-16 10:08:13 CST`（首轮快照）→ `2026-12-16 10:18:18 CST`（复检，间隔 **10m05s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- 本地 `origin/main` 为 **`385f5f9c30c0eb5b731a33867fa2d1a7638bc447`**（`docs: 补记 run42 收尾 worker 释放结果`），**远端 HEAD 与本地 `origin/main` 不一致**：远端落后 11 个提交（`e7017793..origin/main`，全部为 `docs: 归档/补记 run* 巡检报告` 文档提交；`e7017793` 是 `origin/main` 的祖先）；远端代码内容与 #593 一致，无代码差异。
- **本轮未执行任何恢复动作**：10:08:13 首轮与 10:18:18 复检均健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核与 issue 巡检见 [run43-patrol-report.md](./run43-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run43_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64 上传到 `/tmp` 再 bash/python3 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。所有脚本均 `echo <b64> \| base64 -d > /tmp/run43_*.sh/.py` 后以 `bash`/`python3` 执行；分析脚本在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped --lines 5` 确认面板停在 shell 提示符 | **遵守**。首轮注入前确认 `w1:p9` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $`、`w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/logs $`；后续只向同一 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`（ChainerTrader）。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`\[W\]` 等遗留物 | **遵守**。未删除/改名/截断任何日志或历史文件（`160`、`\[W\]`、`温莉搜索结果.txt`、旧 chat 均原样）；未清理 `/tmp/run42_*` 等历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run43-health-report.md`、`docs/patrol/run43-patrol-report.md`；不 `git add/commit/push` | **遵守**。仅新增这两份文档；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志两次快照 `mtime` 从 `10:04:37` 推至 `10:16:26`（末条距复检 112s），size `414035 → 424972`（+10937 B，新增 112 条记录：D+60 / I+51 / C+1）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（PID 与 run42 相同）** | `2218109 bash ./run.sh`（`Tue Dec 15 23:52:05 2026`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`10:04:37`、size=414035；复检 mtime=`10:16:26`、size=424972（+10937 B，新 112 条记录）；复检末条 `12-16 10:16:26 [I]send_playing_message:123 - Hidden "Leave The Door Open - Bruno Mars/Anderson .Paak/Silk Sonic • An Evening With Silk Sonic (Clean)"`（距取数 112s）。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` = ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（两次快照一致）。与本地 `origin/main`（`385f5f9`）不一致：远端落后 11 个 docs 提交。 |
| 当前 run 存活 | **当前 run 自 23:52:18 起无停机；`Application stopped`=0** | 当前 `UShareIPlay.log` 两次快照：`Application stopped`=0、`logger 设置完成`=2（23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（23:52:18）、`toggle_paused`=6、`paused by !stop`=3；复检主日志级别计数 D=1888 / I=2182 / W=59 / E=10 / C=46 / Traceback=5（W/E/TB 与首轮完全一致）。 |
| 房间状态 | **当前房间 `FM15321640`** | 当前 #593B 日志 `23:53:07 Room verified at room_id_event: FM15321640`；运行正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run43_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`e7017793`（#593）由 `12-15 23:52:05` 启动的进程（PID `2218109/2218132/2218136`，与 run42 记录一致）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长（+10937 B / +112 条记录）且两次快照 PID/启动时间/HEAD 均未变；本轮未做任何恢复。**

---

## 1. 面板清单（`pane list`，10:06 CST 取，实测）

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

## 2. 当前健康快照（`10:08:13` 首轮 / `10:18:18` 复检）

### 2.1 首轮快照（`10:08:13 CST`，`w1:p9`，`/tmp/run43_snap1.out`）

```text
=== DATE ===
Wed Dec 16 10:08:13 AM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run43_snap1.out） ===
-rw-rw-r-- 1 tony tony     2084 12-14_08:16 chat_2026-12-14_08-16-12.log
-rw-rw-r-- 1 tony tony     1169 12-14_11:34 chat_2026-12-14_11-34-16.log
-rw-rw-r-- 1 tony tony     1978 12-14_12:10 chat_2026-12-14_12-10-48.log
-rw-rw-r-- 1 tony tony     8343 12-14_16:16 chat_2026-12-14_16-16-02.log
-rw-rw-r-- 1 tony tony    30912 12-14_21:03 chat_2026-12-14_21-03-49.log
-rw-rw-r-- 1 tony tony     4762 12-14_21:56 chat_2026-12-14_21-56-09.log
-rw-rw-r-- 1 tony tony    10844 12-14_23:12 chat_2026-12-14_23-12-15.log
-rw-rw-r-- 1 tony tony    17957 12-15_03:43 chat_2026-12-15_03-43-42.log
-rw-rw-r-- 1 tony tony     2349 12-15_06:01 chat_2026-12-15_06-01-15.log
-rw-rw-r-- 1 tony tony    49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony    33313 12-16_10:07 chat.log
-rw-rw-r-- 1 tony tony    89669 12-14_05:54 UShareIPlay_2026-12-14_05-54-33.log
-rw-rw-r-- 1 tony tony    85716 12-14_08:44 UShareIPlay_2026-12-14_08-44-11.log
-rw-rw-r-- 1 tony tony    56436 12-14_11:39 UShareIPlay_2026-12-14_11-39-35.log
-rw-rw-r-- 1 tony tony    80830 12-14_12:21 UShareIPlay_2026-12-14_12-21-27.log
-rw-rw-r-- 1 tony tony   102633 12-14_16:27 UShareIPlay_2026-12-14_16-27-04.log
-rw-rw-r-- 1 tony tony   403064 12-14_21:04 UShareIPlay_2026-12-14_21-04-33.log
-rw-rw-r-- 1 tony tony    74025 12-14_22:06 UShareIPlay_2026-12-14_22-06-59.log
-rw-rw-r-- 1 tony tony   125995 12-14_23:12 UShareIPlay_2026-12-14_23-12-32.log
-rw-rw-r-- 1 tony tony     7640 12-14_23:54 UShareIPlay_2026-12-14_23-54-14.log
-rw-rw-r-- 1 tony tony   220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony    50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony   508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony   414035 12-16_10:04 UShareIPlay.log
-rw-rw-r-- 1 tony tony      131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=414035 mtime=2026-12-16 10:04:37.359363680 +0800
=== MAIN LOG TAIL 30 ===
12-16 10:00:53 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 10:00:54 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 10:00:54 [I]send_message:203 - Entered message (attempt 1): Updating topic to 尽享丝滑时刻
12-16 10:00:55 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 10:00:57 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Updating topic to 尽享丝滑时刻
12-16 10:00:57 [I]send_playing_message:123 - Hidden "Love Over and Over Again - Switch • Shaft (Original Motion Picture Soundtrack) [Explicit] 2019-06-07"
12-16 10:01:54 [D]wait_for_element_clickable:111 - Found clickable element: chat_room_title
12-16 10:01:55 [D]click_element_at:144 - Clicked element at position (184, 82)
12-16 10:01:56 [D]check_and_correct_room_type:1983 - Inspected in-room party type: ''
12-16 10:01:56 [D]check_and_correct_room_type:1987 - Party type already target/different (''), no switch needed
12-16 10:01:56 [I]_detect_notice_reset:1672 - Current room notice: sorry, hello, excuse me
12-16 10:01:56 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_entry
12-16 10:01:56 [D]click_element_at:144 - Clicked element at position (405, 466)
12-16 10:01:56 [I]edit_row:390 - Updating room title: 听歌｜R&B
12-16 10:01:57 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_input
12-16 10:01:58 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_confirm
12-16 10:02:00 [I]_title_after_success:216 - Updated current title to: R&B
12-16 10:02:00 [D]wait_for_element:59 - Found  element: room_name_in_dialog
12-16 10:02:01 [I]ensure_closed:757 - Room info window is open, attempting to close via close_drawer UI action
12-16 10:02:02 [D]wait_for_element_clickable:111 - Found clickable element: room_info_close
12-16 10:02:03 [D]wait_for_element_disappear:142 - Element room_info_close disappeared dynamically
12-16 10:02:03 [I]ensure_closed:759 - Successfully closed room info window via close_drawer
12-16 10:02:03 [I]clear_pending_ui_update:1450 - Cleared pending theme UI update flag
12-16 10:02:03 [I]update:63 - 标题更新成功: R&B
12-16 10:02:04 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 10:02:05 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 10:02:05 [I]send_message:203 - Entered message (attempt 1): 标题已更新为: R&B
12-16 10:02:06 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 10:02:08 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: R&B
12-16 10:04:37 [I]send_playing_message:123 - Hidden "Because Of You - Ne-Yo • Promo Only Mainstream Radio: March 07 2007-03-01"
=== MAIN LOG LEVEL COUNTS ===
D=1828
I=2131
W=59
E=10
C=45
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- 补充核实（快照脚本 `tail -25` 未包含的旧文件）：`ls -la --time-style=+%m-%d_%H:%M /home/tony/github.com/forchain/logs/ | grep -E ' 160$|W\\\]|温莉'` → `160` 131 B `12-15_02:25`、`\[W\]` 131 B `12-14_10:19`、`温莉搜索结果.txt` 56747 B `09-28_17:14`，均原样未动。

### 2.2 复检快照（`10:18:18 CST`，距首轮 10m05s，`w1:p9`，`/tmp/run43_snap2.out`）

```text
=== DATE ===
Wed Dec 16 10:18:18 AM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选） ===
-rw-rw-r-- 1 tony tony     2084 12-14_08:16 chat_2026-12-14_08-16-12.log
-rw-rw-r-- 1 tony tony     1169 12-14_11:34 chat_2026-12-14_11-34-16.log
-rw-rw-r-- 1 tony tony     1978 12-14_12:10 chat_2026-12-14_12-10-48.log
-rw-rw-r-- 1 tony tony     8343 12-14_16:16 chat_2026-12-14_16-16-02.log
-rw-rw-r-- 1 tony tony    30912 12-14_21:03 chat_2026-12-14_21-03-49.log
-rw-rw-r-- 1 tony tony     4762 12-14_21:56 chat_2026-12-14_21-56-09.log
-rw-rw-r-- 1 tony tony    10844 12-14_23:12 chat_2026-12-14_23-12-15.log
-rw-rw-r-- 1 tony tony    17957 12-15_03:43 chat_2026-12-15_03-43-42.log
-rw-rw-r-- 1 tony tony     2349 12-15_06:01 chat_2026-12-15_06-01-15.log
-rw-rw-r-- 1 tony tony    49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony    34576 12-16_10:17 chat.log
-rw-rw-r-- 1 tony tony    89669 12-14_05:54 UShareIPlay_2026-12-14_05-54-33.log
-rw-rw-r-- 1 tony tony    85716 12-14_08:44 UShareIPlay_2026-12-14_08-44-11.log
-rw-rw-r-- 1 tony tony    56436 12-14_11:39 UShareIPlay_2026-12-14_11-39-35.log
-rw-rw-r-- 1 tony tony    80830 12-14_12:21 UShareIPlay_2026-12-14_12-21-27.log
-rw-rw-r-- 1 tony tony   102633 12-14_16:27 UShareIPlay_2026-12-14_16-27-04.log
-rw-rw-r-- 1 tony tony   403064 12-14_21:04 UShareIPlay_2026-12-14_21-04-33.log
-rw-rw-r-- 1 tony tony    74025 12-14_22:06 UShareIPlay_2026-12-14_22-06-59.log
-rw-rw-r-- 1 tony tony   125995 12-14_23:12 UShareIPlay_2026-12-14_23-12-32.log
-rw-rw-r-- 1 tony tony     7640 12-14_23:54 UShareIPlay_2026-12-14_23-54-14.log
-rw-rw-r-- 1 tony tony   220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony    50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony   508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony   424972 12-16_10:16 UShareIPlay.log
-rw-rw-r-- 1 tony tony      131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=424972 mtime=2026-12-16 10:16:26.282619823 +0800
=== MAIN LOG TAIL 30 ===
12-16 10:16:09 [I]query_music:337 - Clicked search box
12-16 10:16:09 [D]set_clipboard_text:110 - Copied '山下達郎 的 Hey There Lonely Girl' to clipboard
12-16 10:16:09 [D]paste_text:116 - Pressed paste key
12-16 10:16:11 [D]wait_for_element:59 - Found  element: list_title
12-16 10:16:13 [I]_prepare_music_playback:417 - Found playing info: {'song': 'Hey There Lonely Girl', 'singer': '山下達郎', 'album': "IT'S A POPPIN' TIME"}
12-16 10:16:13 [D]wait_for_element_clickable:111 - Found clickable element: next_button
12-16 10:16:13 [I]play_next:533 - Clicked next button
12-16 10:16:13 [I]record_next:95 - Next Queue started by: Tate
12-16 10:16:13 [D]acquire:101 - [ui_lock] released: command:next
12-16 10:16:15 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 10:16:15 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 10:16:15 [I]send_message:203 - Entered message (attempt 1): Added Hey There Lonely Girl by 山下達郎 in IT'S A POPPIN' TIME •  to playlist @Tate
12-16 10:16:16 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 10:16:16 [I]execute_command_messages:439 - 1/1 commands processed
12-16 10:16:17 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Added Hey There Lonely Girl by 山下達郎 in IT'S A POPPIN' TIME •  to playlist @Tate
12-16 10:16:17 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-16 10:16:17 [D]_scan_missed_history:610 - last_chat=souler[Tate]说：@我 下一首播放 山下達郎 的 Hey There Lonely Girl
12-16 10:16:18 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-16 10:16:23 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 10:16:23 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 10:16:23 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-16 10:16:24 [D]click_element_at:144 - Clicked element at position (335, 490)
12-16 10:16:24 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-16 10:16:24 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-16 10:16:24 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：[10:15:55] next ... @Tate
12-16 10:16:24 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：正在添加 山下達郎 的 Hey There Lonely Girl 到待播列表 @Tate
12-16 10:16:24 [D]acquire:101 - [ui_lock] released: chat_backfill
12-16 10:16:26 [I]consume_track:99 - Next Queue emptied
12-16 10:16:26 [I]_is_old_song:352 - Release date unknown for Leave The Door Open Bruno Mars/Anderson .Paak/Silk Sonic An Evening With Silk Sonic (Clean), accepting song
12-16 10:16:26 [I]send_playing_message:123 - Hidden "Leave The Door Open - Bruno Mars/Anderson .Paak/Silk Sonic • An Evening With Silk Sonic (Clean)"
=== MAIN LOG LEVEL COUNTS ===
D=1888
I=2182
W=59
E=10
C=46
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- **心跳判断**：首轮主日志 size=414035 / mtime=`10:04:37`（末条距首轮 216s，处于主题/点歌操作后的静默间歇）；复检 size=424972 / mtime=`10:16:26`（+10937 B、+112 条记录：D+60 / I+51 / C+1；W/E/TB 均未增加：W=59/E=10/TB=5）；末条距复检 112s；复检前后 PID（`1871612/1871615/2218109/2218132/2218136`）、启动时间（`12-14 22:35:47` / `12-15 23:52:05/06`）、HEAD（`e7017793`）均未变；`Application stopped`=0、`logger 设置完成`=2（23:52:18）、`开始主监控循环`=1（23:52:18）；故【已证实】当前构建与当前进程健康活跃。
- **窗外观察**（`10:08:13 → 复检`）：主日志新增 112 条（D=60 / I=51 / C=1 / W=0 / E=0 / TB=0，`10:08:14→10:16:26`），chat.log 新增 13 条（I=12 / C=1 / W=0 / E=0 / TB=0，`10:10:54→10:18:19`）；内容为在线用户刷新、自动邀请、`@我 下一首播放` 命令（10:15:55 输入 → 10:16:13 `Clicked next button`）、主题/礼物等正常交互；详见 [run43-patrol-report.md](./run43-patrol-report.md) 的窗外观察段。
- 首轮快照主日志计数（D=1828/I=2131/W=59/E=10/C=45/TB=5，n=4073 窗口内 10:04:37 截止）与 24h 分析脚本 #593B 段完全一致；复检多出的 112 条与窗外分析一致（主日志当前总记录 4185 条）。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- `10:08:13` 首轮与 `10:18:18` 复检均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行；当前 run 自 `23:52:18` 起无 `Application stopped` / 无重启。
- 两次快照进程 PID `2218109/2218132/2218136` 与启动时间 `12-15 23:52:05/06` 完全一致，且 Appium PID `1871612/1871615`（`12-14 22:35:47`）一致，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- （背景，非本轮动作）`12-15 23:50:25` 的停止与 `23:52:05` 的手动重启、`23:52:18` 重建房间 `FM15321640` 发生在 run42 巡查之前，已由 run42 记录；它仍落在本轮 24h 窗口内，按口径计入 113s 服务中断（见 patrol 报告 §2.4）。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 5（及 2/3/4/60/66/120/130）
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 3（及 2/8/12/16/22/26/36/44/46/58/65/70/76/86/88/92/110/114/125）
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run43_snap.sh && bash /tmp/run43_snap.sh > /tmp/run43_snap1.out 2>&1 && echo DONE43_SNAP1"
  （首次脚本用相对路径 logs/UShareIPlay.log 未找到该文件，仅 stderr 写入 /tmp/run43_snap1.out；随后改为绝对路径 /tmp/run43_snap.sh 重跑并覆盖输出）
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run43_snap.sh && bash /tmp/run43_snap.sh > /tmp/run43_snap1.out 2>&1 && echo DONE43_SNAP1B"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,75p' /tmp/run43_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run43_snap2.out 2>&1 && echo DONE43_SNAP2"
  （10:11:37 因距首轮仅 3m24s 的中间试跑输出被 10:18:18 有效复检覆盖，未采用）
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run43_snap2.out 2>&1 && echo DONE43_SNAP2B"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,55p' /tmp/run43_snap2.out"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '56,120p' /tmp/run43_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /tmp/run42_*"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /tmp/run42_analyze.py /tmp/run42_check2.py /tmp/run42_outside.sh /tmp/run42_extra.sh /tmp/run42_head.sh /tmp/run42_ctx.sh 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'WINDOW|START|END|2026|05:07|build|BUILD|FILES|files' /tmp/run42_analyze.py | head -60"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,105p' /tmp/run42_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "sed 's/WIN_END = datetime(2026, 12, 16, 5, 7, 18)/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/' /tmp/run42_analyze.py > /tmp/run43_analyze.py && python3 /tmp/run43_analyze.py > /tmp/run43_an.out 2>&1 && echo DONE43_AN"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run43_an.out && grep -n '^=== ' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,110p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^=== |^PARSED-MAIN|^UShareIPlay.* n=|^#|^TOTAL|^CHAT_|^SIG ' /tmp/run43_an.out | head -120"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '570,641p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '641,728p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '636,645p' /tmp/run43_an.out && echo ---- && sed -n '728,800p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '857,909p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '909,975p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '976,1035p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1030,1400p' /tmp/run43_an.out | grep -E '^#|Exception|Error:|^[A-Za-z].*Error' | head -60"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1401,1438p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '=== GAPS_GT_300S' /tmp/run43_an.out && grep -c '^GAP ' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1402,1419p' /tmp/run43_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep '^GAP ' /tmp/run43_an.out | sed -E 's/^GAP ([0-9]+)s \\| (12-[0-9-]+ [0-9:]+) .* -> (12-[0-9-]+ [0-9:]+) .*/GAP \\1s \\2 -> \\3/'"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '909,1030p' /tmp/run43_an.out | grep '^#593A' | sed -E 's/^#593A\\|[^|]+\\|([0-9-]+ [0-9:]+)\\|([WE])\\|(.*)\\|TRACEBACK_LINES=([0-9]+)/\\1 \\2 \\3 [tb=\\4]/' | cut -c1-150"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-16 (07:24:(3[5-9]|4[0-9]|5[0-9])|08:11:0[0-9]|09:18:0[8-9]|09:18:1[0-2])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -70"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-16 (08:40:(3[5-9]|4[0-9])|09:19:2[0-9]|09:40:2[0-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-16 09:(24:1[0-5]|31:3[5-9]|33:0[5-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40 && echo ----CHAT---- && grep -nE '^12-16 09:(24:0[0-9]|24:1[0-9]|31:3[5-9]|33:0[5-9]|34:0[0-9])' /home/tony/github.com/forchain/logs/chat.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-16 09:2[34]:.*(lyrics|Lyrics|retrying|Command)' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "ls -la --time-style=+%m-%d_%H:%M /home/tony/github.com/forchain/logs/ | grep -E ' 160$|W\\\\\\]|温莉'"
herdr --machine ushare-play-103 pane run w1:pA "tail -n 8 /home/tony/github.com/forchain/logs/chat.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -E 'chat_2026-07-09|chat\\.log' /tmp/run43_an.out | head -4"
herdr --machine ushare-play-103 pane run w1:pA "grep -E '^chat' /tmp/run43_an.out | grep -E 'size='"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '谢谢' /home/tony/github.com/forchain/logs/chat.log | tail -12"
herdr --machine ushare-play-103 pane run w1:pA "grep -n 'skip' /home/tony/github.com/forchain/logs/chat.log /home/tony/github.com/forchain/logs/chat_2026-12-15_23-50-14.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-16 09:0[4-7]:' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -Ei 'skip|console|queue|command' | head -30"
herdr --machine ushare-play-103 pane run w1:pA "grep -n -A 6 '12-16 00:13:06' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -20"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run42_check2.py > /tmp/run43_check2.out 2>&1 && echo DONE43_CHECK2"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run43_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64> | base64 -d > /tmp/run43_outside.py && echo UPLOADED43_OUTSIDE"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run43_outside.py > /tmp/run43_outside.out 2>&1 && echo DONE43_OUTSIDE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run43_outside.out"
herdr --machine ushare-play-103 pane run w1:pA "head -n 40 /tmp/run43_outside.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-15 (12:25:0[0-9]|12:47:4[0-9]|12:48:4[0-9]|13:00:0[0-9])' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-15_23-50-25.log | head -20"
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run43_snap.sh`、`run43_snap1.out`、`run43_snap2.out`、`run43_app_status.json`、`run43_analyze.py`、`run43_an.out`、`run43_check2.out`、`run43_outside.py`、`run43_outside.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 10:08:13 与 10:18:18 两次快照原始输出（§2）。 |
| 当前 run（23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1（23:52:18）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥10 分钟且心跳已证实 | 【已证实】 | 首轮 10:08:13 → 复检 10:18:18（10m05s）；size 414035→424972（+10937 B，+112 条）；mtime 10:04:37→10:16:26；末条距复检 112s（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3、§4）。 |
| 房间 `FM15321640` | 【已证实】 | #593B `23:53:07 Room verified at room_id_event: FM15321640`；当前进程运行正常。 |
| 远端 HEAD（`e7017793`）与本地 `origin/main`（`385f5f9`）不一致 | 【已证实】 | 远端落后 11 个 `docs:` 提交（全部为巡检报告归档/收尾提交）；`e7017793` 是 `origin/main` 祖先，远端代码等价 #593。 |
| `logs/160` 仍在（131 B，mtime 12-15_02:25）；`logs/\[W\]` 存在（131 B，mtime 12-14_10:19）；`温莉搜索结果.txt`（56747 B，09-28_17:14） | 【已证实（存在性）；内容未查看】 | 本轮 `ls` 实测；均未清理、未修改。 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30） | 【推断：更早年份历史】 | 按文件名日期与 mtime 早于本轮窗口起点（12-15 10:08:13），判为更早年份历史记录，已从 24h 统计排除；未修改。 |
| 24h 窗口统计、W/E 签名聚类、周期性 WARNING 判定、停机/可用性、回归复核 | 【已证实】 | 详见 [run43-patrol-report.md](./run43-patrol-report.md)（窗口 `12-15 10:08:13 → 12-16 10:08:13`；全窗口 n=8047，W=108 / E=12 / TB=6；无周期性 WARNING；可用性 ≈99.87%；#589 命中 2 次生产热力贡献样本，见 patrol 报告）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run42 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD 拒绝窗口 | 【未验证/P4 未命中】 | 本轮命中 2 次生产热力贡献样本（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次、数值一致），但非脚本化 AC-E2E；P4 拒绝分支仍 0 命中（patrol 报告 §3、§8）。 |
