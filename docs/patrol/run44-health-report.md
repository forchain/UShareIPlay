# run44 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_0a0d4e21f492`；dispatch：`ctx_9f6a978f256b`；轮次：run44（2026-12-16 15:0x CST）。
- 时间基准：远端首轮快照 `2026-12-16 15:06:51 CST` → 第二轮复检 `15:17:14 CST`（间隔 **10m23s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- 本地 `origin/main` 为 **`8c2822a78a5f39cc348b07fffd88d32ff62dd643`**（`docs: 归档 run43 巡检收尾清理报告`），**远端 HEAD 与本地 `origin/main` 不一致**：远端落后 **13** 个提交（`e7017793..origin/main`，全部为 `docs: 归档/补记 run* 巡检报告` 文档提交，`git log --oneline e7017793..origin/main -- src/ tests/ config/` 为空；`e7017793` 是 `origin/main` 的祖先）；远端代码内容与 #593 一致，无代码差异。
- **本轮未执行任何恢复动作**：首轮与复检均健康，按「服务健康时不要重启」保持原样。
- 本轮窗口日志复核与 issue 巡检见 [run44-patrol-report.md](./run44-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run44_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、以 `sed` 生成 `/tmp/run44_analyze.py` 与 `/tmp/run44_outside.py`、运行已有 `/tmp/run42_check2.py`；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。首轮与后续注入前确认 `w1:p9`/`w1:pA` 停在 `tony@ubuntu-24 ... $` 提示符；只向 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`\[W\]` 等遗留物 | **遵守**。未删除/改名/截断任何日志或历史文件（`160`、`\[W\]`、`温莉搜索结果.txt`、旧 chat 均原样）；未清理 `/tmp/run42_*`/`run43_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run44-health-report.md`、`docs/patrol/run44-patrol-report.md`；不 `git add/commit/push` | **遵守**。仅新增这两份文档；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志两次快照 mtime/size 推进（快照1：`15:05:50` / 537572 B → 快照2：`15:17:03` / `545862` B，+8290 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（PID 与 run43 相同）** | `2218109 bash ./run.sh`（`Tue Dec 15 23:52:05 2026`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`15:05:50`、size=537572；复检 mtime=`15:17:03`、size=`545862`（详情 §2.2）；末条距复检 11s；`Application stopped`=0。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` 两次一致（§2）。与本地 `origin/main`（`8c2822a`）不一致：远端落后 13 个 docs 提交，无代码差异。 |
| 当前 run 存活 | **当前 run 自 12-15 23:52:18 起无停机；`Application stopped`=0** | 当前 `UShareIPlay.log` 两次快照 marker：`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（12-15 23:52:18）；首轮级别计数 D=2393 / I=2800 / W=63 / E=10 / C=67 / Traceback=5；复检 `D=2433 / I=2842 / W=63 / E=10 / C=69 / Traceback=5`。 |
| 房间状态 | **当前房间 `FM15321640`** | 当前 #593B 日志 `12-15 23:53:07 Room verified at room_id_event: FM15321640`；窗口内 `Room verified`=0（未重建）、运行正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run44_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`e7017793`（#593）由 `12-15 23:52:05` 启动的进程（PID `2218109/2218132/2218136`，与 run43 记录一致）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长且两次快照 PID/启动时间/HEAD 均未变；本轮未做任何恢复。**

---

## 1. 面板清单（`pane list`，15:06 CST 取，实测）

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

## 2. 当前健康快照（`15:06:51` 首轮 / `15:17:14` 复检）

### 2.1 首轮快照（`15:06:51 CST`，`w1:p9`，`/tmp/run44_snap1.out`）

```text
=== DATE ===
Wed Dec 16 03:06:51 PM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run44_snap1.out） ===
-rw-rw-r-- 1 tony tony 49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony 60312 12-16_15:06 chat.log
-rw-rw-r-- 1 tony tony 220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony 50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony 508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony 537572 12-16_15:05 UShareIPlay.log
-rw-rw-r-- 1 tony tony      131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=537572 mtime=2026-12-16 15:05:50.943031990 +0800
=== MAIN LOG TAIL 30 ===
12-16 15:05:12 [I]record_next:95 - Next Queue started by: Tate
12-16 15:05:12 [D]acquire:101 - [ui_lock] released: command:next
12-16 15:05:15 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 15:05:17 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 15:05:17 [I]send_message:203 - Entered message (attempt 1): Added Rehab (The Clarstone Remix) by The Clarstone/Amy Winehouse in Rehab (The Clarstone Remix) •  to playlist @Tate
12-16 15:05:18 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-16 15:05:19 [I]execute_command_messages:439 - 1/1 commands processed
12-16 15:05:21 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Added Rehab (The Clarstone Remix) by The Clarstone/Amy Winehouse in Rehab (The Clarstone Remix) •  to playlist @Tate
12-16 15:05:21 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-16 15:05:22 [D]_scan_missed_history:610 - last_chat=souler[Tate]说：@我 下一首 播放 The Clarstone/Amy Winehouse的 Rehab
12-16 15:05:23 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-16 15:05:33 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 15:05:34 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 15:05:34 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-16 15:05:35 [D]click_element_at:144 - Clicked element at position (335, 490)
12-16 15:05:36 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-16 15:05:36 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-16 15:05:36 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：正在添加 Rehab The Clarstone/Amy Winehouse 到待播列表 @Tate
12-16 15:05:36 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：[15:04:44] next ... @Tate
12-16 15:05:36 [D]acquire:101 - [ui_lock] released: chat_backfill
12-16 15:05:38 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-16 15:05:39 [D]_scan_missed_history:610 - last_chat=souler[Tate]说：哈哈哈
12-16 15:05:40 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-16 15:05:47 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-16 15:05:49 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-16 15:05:49 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-16 15:05:49 [D]click_element_at:144 - Clicked element at position (335, 490)
12-16 15:05:50 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-16 15:05:50 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-16 15:05:50 [D]acquire:101 - [ui_lock] released: chat_backfill
=== MAIN LOG LEVEL COUNTS ===
D=2393
I=2800
W=63
E=10
C=67
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
```

- 补充核实（快照脚本之外）：`ls -la --time-style=+%m-%d_%H:%M /home/tony/github.com/forchain/logs/ | grep -E ' 160$|W\\\]|温莉|chat_2026-07-09'` 实测 `160` 131 B `12-15_02:25`、`\[W\]` 131 B `12-14_10:19`、`温莉搜索结果.txt` 56747 B `09-28_17:14`、`chat_2026-07-09_17-30-04.log` 27,433,023 B `07-09_17:30` 均原样存在；未查看内容、未清理。

### 2.2 复检快照（`15:17:14 CST`，距首轮 10m23s，`w1:p9`，`/tmp/run44_snap2.out`）

```text
=== DATE ===
Wed Dec 16 03:17:14 PM CST 2026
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
=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run44_snap2.out） ===
-rw-rw-r-- 1 tony tony 49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony 61364 12-16_15:16 chat.log
-rw-rw-r-- 1 tony tony 220480 12-15_03:56 UShareIPlay_2026-12-15_03-56-39.log
-rw-rw-r-- 1 tony tony 50867 12-15_06:02 UShareIPlay_2026-12-15_06-02-04.log
-rw-rw-r-- 1 tony tony 508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony 545862 12-16_15:17 UShareIPlay.log
-rw-rw-r-- 1 tony tony      131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=545862 mtime=2026-12-16 15:17:03.895269526 +0800
=== MAIN LOG TAIL 30 ===
12-16 15:16:14 [D]acquire:101 - [ui_lock] released: chat_backfill
12-16 15:16:14 [D]acquire:95 - [ui_lock] acquired: event:refresh_online_users
12-16 15:16:19 [I]drawer_session:643 - [online_drawer] state:scrape_online_users 已打开在线用户抽屉
12-16 15:16:20 [D]wait_for_element:59 - Found  element: online_users
12-16 15:16:24 [D]find_child_element:342 - Failed to find child element online_user
12-16 15:16:32 [I]_collect_online_user_names:95 - Detected no_more_data, stop scrolling online users.
12-16 15:16:33 [D]wait_for_element_clickable:111 - Found clickable element: online_users_close
12-16 15:16:35 [D]wait_for_element_disappear:142 - Element online_users_close disappeared dynamically
12-16 15:16:35 [I]_ensure_closed:722 - [online_drawer] 在线用户抽屉已关闭
12-16 15:16:35 [C]update_online_users:238 - User entered: Souffle
12-16 15:16:35 [I]update_online_users:243 - Updated online users list: 7 users
12-16 15:16:35 [I]update_online_users:244 - Online users: Joyer, Macaron, Outlier, Souffle, Tate, 蛋蛋, 𝐎𝐫𝐞𝐨.！🍪
12-16 15:16:35 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-16 15:16:35 [I]user_count:112 - User count updated: 6 -> 7
12-16 15:16:35 [D]check_seats_on_entry:1085 - Starting seat check for user Souffle
12-16 15:16:35 [D]check_seats_on_entry:1090 - No reservation found for user Souffle
12-16 15:16:35 [D]acquire:95 - [ui_lock] acquired: seat_auto_invite:Souffle
12-16 15:16:37 [I]expand:349 - Expanded seat panel
12-16 15:16:39 [D]handle:69 - Risk element collapse_seats skipped: UI 锁被持有，面板归持锁流程所有
12-16 15:16:39 [D]_resolve_usernames:471 - UI 锁被外部任务持有，本轮座位名片探测跳过
12-16 15:16:39 [D]_sync_desks:541 - [seat-obs] 变更去向不明 [(1, 'appear'), (6, 'appear')]
12-16 15:16:39 [I]_request_full_scan:641 - Seat change with unknown destination [(1, 'appear'), (6, 'appear')]; triggering full rescan.
12-16 15:16:54 [I]scroll_to_row:493 - Scrolled seat panel to row 1 for desk 1
12-16 15:16:58 [I]sync_current_viewport:834 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 视口同步, 专注人数: 5):
  第一排: [1号: 已占用] [2号: 空闲]  |  [3号: 空闲] [4号: 空闲]
  第二排: [5号: Tate] [6号: 已占用]  |  [7号: 空闲] [8号: 空闲]
  第三排: [9号: Outlier] [10号: 管理(𝐎𝐫𝐞𝐨.！🍪)]  |  [11号: 群主(Joyer)] [12号: 管理(Macaron)]
12-16 15:16:58 [I]_find_verified_isolated_empty_desk:1535 - 缓存座次表已过期：1 号桌现场有人在座，改核验下一张候选桌
12-16 15:16:59 [I]scroll_to_row:493 - Scrolled seat panel to row 1 for desk 1
12-16 15:17:03 [I]_find_verified_isolated_empty_desk:1529 - 选定独立空桌：2 号桌（3/4 号座位都空），推荐座位 3
=== MAIN LOG LEVEL COUNTS ===
D=2433
I=2842
W=63
E=10
C=69
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

- **心跳判断**：首轮主日志 size=537572 / mtime=`15:05:50`；复检 size=545862 / mtime=`15:17:03`（**+8290 B**；级别计数 D 2393→2433（+40）、I 2800→2842（+42）、C 67→69（+2），**W=63 / E=10 / TB=5 均未增加**）；复检末条 `12-16 15:17:03 [I]_find_verified_isolated_empty_desk:1529 - 选定独立空桌：2 号桌（3/4 号座位都空），推荐座位 3`（距复检 11s）；复检后脚本继续读到 15:17:23（§2.5）。
- 两次快照 PID（`1871612/1871615/2218109/2218132/2218136`）、启动时间（`12-14 22:35:47` / `12-15 23:52:05/06`）、HEAD（`e7017793`）完全一致；Appium `/status` 两次均 HTTP 200 / ready:true；adb 两台 device；`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18）、`开始主监控循环`=1（12-15 23:52:18）；`chat.log` 60312→61364 B（+1052 B）。
- **段外复检窗口**（`15:06:51 →` 脚本运行到 `15:17:23`，不计入窗口统计）：主日志新增 **85 条**（D=40 / I=43 / C=2 / W=0 / E=0 / TB=0，`15:07:12→15:17:23`）；chat.log 新增 **10 条**（I=9 / C=1 / W=0 / E=0 / TB=0，`15:07:09→15:16:14`）；内容为 `蛋蛋` 进房自动邀请入座 1 号座位（15:15:55 成功）、`Souffle` 进房（15:16:35）、在线用户刷新、座位重扫/自动邀请、智能回复（15:08:58 `@我 在吗` → 15:09:07 回复）、低质量歌曲跳过（15:07:12 `Rehab (The Clarstone Remix)`）、`send_playing_message` 心跳与系统抽奖消息；无 W/E/TB、无 `Application stopped`、无新时事件。详见 [run44-patrol-report.md](./run44-patrol-report.md) §2.5。

- 心跳已证实：size +8290 B、mtime 推进至 `15:17:03`；W/E/TB 在两次快照间未增加（W=63 / E=10 / TB=5）；两次快照 PID/启动时间/HEAD 未变。

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `15:06:51` 与复检 `15:17:14` 均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行（size 537572 → 545862 B）；当前 run 无 `Application stopped` / 无重启。
- 两次快照进程 PID `2218109/2218132/2218136` 与启动时间 `12-15 23:52:05/06` 完全一致，且 Appium PID `1871612/1871615`（`12-14 22:35:47`）一致，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- 窗口内无停机、无 P2；仅 run43 报告中记录的 12-15 23:50–23:52 人工控制台停止/手动重启（113s）仍落在滚动 24h 参考范围内，非本轮动作。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 30
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 15
herdr --machine ushare-play-103 pane run w1:p9 "ls -l /tmp/run43_snap.sh /tmp/run42_analyze.py /tmp/run42_check2.py /tmp/run43_outside.py 2>&1"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run44_snap1.out 2>&1 && echo DONE44_SNAP1"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,140p' /tmp/run44_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run43_snap.sh"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run44_snap2.out 2>&1 && echo DONE44_SNAP2"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,140p' /tmp/run44_snap2.out"
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines ...
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run42_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "sed -e 's/WIN_END = datetime(2026, 12, 16, 5, 7, 18)/WIN_END = datetime(2026, 12, 16, 15, 6, 51)/' -e 's/WIN_START = WIN_END - timedelta(hours=24)/WIN_START = datetime(2026, 12, 16, 10, 18, 18)/' /tmp/run42_analyze.py > /tmp/run44_analyze.py && python3 /tmp/run44_analyze.py > /tmp/run44_an.out 2>&1 && echo DONE44_AN"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run44_an.out && grep -n '^=== ' /tmp/run44_an.out && sed -n '1,100p' /tmp/run44_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '560,695p' /tmp/run44_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -n 'rejected by song protection' /home/tony/github.com/forchain/logs/UShareIPlay.log"
...（完整分析与上下文只读命令见 patrol 报告 §10）...
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run44_snap1.out`、`run44_snap2.out`、`run44_analyze.py`、`run44_an.out`、`run44_check2.out`、`run44_outside.py`、`run44_outside.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 15:06:51 与 15:17:14 两次快照原始输出（§2）。 |
| 当前 run（12-15 23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1（12-15 23:52:18）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥10 分钟且心跳已证实 | 【已证实】 | 首轮 15:06:51 → 复检 15:17:14（10m23s）；size 537572 → 545862 B；mtime 15:05:50 → 15:17:03（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3、§4）。 |
| 房间 `FM15321640` | 【已证实】 | 当前 #593B `12-15 23:53:07 Room verified at room_id_event: FM15321640`；窗口内无重建。 |
| 远端 HEAD（`e7017793`）与本地 `origin/main`（`8c2822a`）不一致 | 【已证实】 | 远端落后 13 个 `docs:` 提交（全部为巡检报告归档/收尾提交，`src/` 无差异）；`e7017793` 是 `origin/main` 祖先，远端代码等价 #593。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls | grep` 实测仍在（`160` 131 B `12-15_02:25`、`\[W\]` 131 B `12-14_10:19`、`温莉搜索结果.txt` 56747 B `09-28_17:14`、旧 chat 27,433,023 B `07-09_17:30`）；均未清理、未修改。 |
| 窗口日志统计、W/E 签名、周期性 WARNING 判定、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run44-patrol-report.md](./run44-patrol-report.md)（窗口 `12-16 10:18:18 → 15:06:51`；n=1148，W=4/E=0/TB=0；无 n≥2 签名、无周期性 WARNING；P4 首次命中拒绝窗口 1 次；可用性 100.00%）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run43 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点 | 【未验证/P4 命中 1 整点】 | 本窗无热力贡献样本（`Heat contribution received`=0）；P4 拒绝分支首次命中 1 次（11:00:40），AC-PROD 仍需第 2 个整点（patrol 报告 §3、§8）。 |
