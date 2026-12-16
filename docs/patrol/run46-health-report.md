# run46 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_8ecb81615a32`；dispatch：`ctx_5745f541ae68`；run：`run_8ea1ea20bd21`；轮次：run46（2026-12-17 00:0x CST）。
- 时间基准：远端首轮快照 `2026-12-17 00:07:46 CST` → 第二轮复检 `2026-12-17 00:14:13 CST`（间隔 **6m27s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`e7017793a72758ec1bcdd7b8623ae457367f122e`**（run37 修复 #592 的 squash 合并提交，PR #593，标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）。
- 本地 `origin/main` 为 **`b0458ed8e59e68303c9e6143b1925f5ea35b39d9`**（`docs: 归档 run45 巡检收尾清理报告`），**远端 HEAD 与本地 `origin/main` 不一致**：远端落后 **17** 个提交（`e7017793..HEAD`，全部为 `docs: 归档/补记 run* 巡检报告` 文档提交；`git log --oneline e7017793..HEAD -- src/ tests/ config/ run.sh appium.sh` 为空，`git diff --stat e7017793..HEAD -- src tests config run.sh appium.sh` 为空；`e7017793` 是 `origin/main` 的祖先）；远端代码内容与 #593 一致，无代码差异。
- **本轮未执行任何恢复动作**：首轮与复检均健康，按「服务健康时不要重启」保持原样。
- 本轮 24h 日志复核、回归复核、issue 巡检与修复链判定见 [run46-patrol-report.md](./run46-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run46_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、`/tmp/run42_check2.py`、`/tmp/run43_outside.py` 与 `/tmp/run45_analyze.py`（以 `sed` 生成本轮副本 `/tmp/run46_*`）；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。每次注入前确认 `w1:p9`/`w1:pA` 停在 `tony@ubuntu-24 ... $` 提示符；只向 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 日志 | **遵守**。未删除/改名/截断任何日志或历史文件；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、`chat_2026-07-09_17-30-04.log` 实测仍在（§2.3）；未清理 `/tmp/run42_*`/`run43_*`/`run44_*`/`run45_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run46-*.md`；不 `git add/commit/push` | **遵守**。仅新增 `docs/patrol/run46-health-report.md`、`docs/patrol/run46-patrol-report.md`；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-15 23:52:05` 运行；主日志两次快照 mtime/size 推进（快照1：`00:04:36` / 865416 B → 快照2：`00:12:41` / 870949 B，+5533 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（PID 与 run43/run44/run45 相同）** | `2218109 bash ./run.sh`（`Tue Dec 15 23:52:05 2026`）、`2218132 uv run ushareiplay`（`23:52:06`）、`2218136 .venv/bin/python3 …/bin/ushareiplay`（`23:52:06`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`00:04:36`、size=865416；复检 mtime=`00:12:41`、size=`870949`（+5533 B；总记录 +55：D+26 / I+27 / C+2）；`Application stopped`=0。 |
| 远端代码版本 | **`e7017793`（#593 / #592 修复）** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`；`git status --short` 两次一致（§2）。与本地 `origin/main`（`b0458ed`）不一致：远端落后 17 个 docs 提交，无代码差异。 |
| 当前 run 存活 | **当前 run 自 12-15 23:52:18 起无停机；`Application stopped`=0** | 当前 `UShareIPlay.log` 快照 marker：`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1；快照1 级别计数 D=3852 / I=4599 / W=126 / E=18 / C=119 / Traceback=6；快照2 `D=3878 / I=4626 / W=126 / E=18 / C=121 / Traceback=6`（仅 D+26 / I+27 / C+2，W/E/TB 未增）。 |
| 房间状态 | **当前房间 `FM15321640`** | 最近 `Room verified at room_id_event: FM15321640`：`12-16 23:35:00`（第三次重建后）；随后 23:42:37 topic / 23:43:49 title / 12-17 00:03:48 title 更新成功，运行正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run46_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`e7017793`（#593）由 `12-15 23:52:05` 启动的进程（PID `2218109/2218132/2218136`，与 run43/run44/run45 记录一致）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长且两次快照 PID/启动时间/HEAD 均未变；本轮未做任何恢复。** 但 24h 日志显示一次可复现的 Timer 重启积压风暴（23:26–23:34），已判定进入修复链，详见 [run46-patrol-report.md](./run46-patrol-report.md) §7。

---

## 1. 面板清单（`pane list`，2026-12-17 00:07 CST 实测）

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

## 2. 当前健康快照（`00:07:46` 首轮 / `00:14:13` 复检）

### 2.1 首轮快照（`00:07:46 CST`，`w1:p9`，`/tmp/run46_snap1.out`）

```text
=== DATE ===
Thu Dec 17 12:07:46 AM CST 2026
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

=== LOGS LS（关键近文件行，逐字节选；完整输出在远端 /tmp/run46_snap1.out） ===
-rw-rw-r-- 1 tony tony  49317 12-15_23:50 chat_2026-12-15_23-50-14.log
-rw-rw-r-- 1 tony tony 122407 12-17_00:04 chat.log
-rw-rw-r-- 1 tony tony 508495 12-15_23:50 UShareIPlay_2026-12-15_23-50-25.log
-rw-rw-r-- 1 tony tony 865416 12-17_00:04 UShareIPlay.log
-rw-rw-r-- 1 tony tony    131 12-14_10:19 \[W\]
=== MAIN LOG STAT ===
size=865416 mtime=2026-12-17 00:04:36.267111172 +0800
=== MAIN LOG TAIL 30（节选） ===
12-17 00:03:55 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: 纯音乐
12-17 00:04:07 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-17 00:04:15 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-17 00:04:15 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-17 00:04:15 [D]acquire:101 - [ui_lock] released: chat_backfill
12-17 00:04:36 [I]send_playing_message:123 - Hidden "O Gato - Paul desmond/Jim Hall • Greatest Hits Series--Paul Desmond 2016-04-22"
=== MAIN LOG LEVEL COUNTS ===
D=3852
I=4599
W=126
E=18
C=119
Traceback=6
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=10
paused by !stop=4
logger 设置完成=2
开始主监控循环=1
```

- 补充核实（`00:16` 许，只读 `ls -l`）：`logs/160`（131 B，`12-15_02:25`）、`logs/\[W\]`（131 B，`12-14_10:19`）、`温莉搜索结果.txt`（56747 B，`09-28_17:14`）、`chat_2026-07-09_17-30-04.log`（27,433,023 B，`07-09_17:30`）均原样存在；未查看内容、未清理。

### 2.2 复检快照（`00:14:13 CST`，距首轮 6m27s，`w1:p9`，`/tmp/run46_snap2.out`）

```text
=== DATE ===
Thu Dec 17 12:14:13 AM CST 2026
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
size=870949 mtime=2026-12-17 00:12:41.519899092 +0800
=== MAIN LOG TAIL 30（节选） ===
12-17 00:11:17 [I]user_count:112 - User count updated: 4 -> 3
12-17 00:12:37 [I]_is_old_song:365 - Skipping old song (1992-11-16 < 2000-01-01): Forever in Love Kenny G Breathless
12-17 00:12:39 [I]skip_song:213 - Skipped Forever in Love by Kenny G
12-17 00:12:39 [I]handle_song_quality_check:414 - Skipped low quality song: Forever in Love
12-17 00:12:41 [I]send_playing_message:123 - Hidden "You - M.Graveyard • PCゲーム「ひぐらしのなく頃に 解」オリジナルサウンドトラック (PC游戏《寒蝉鸣泣之时 解》原声带) 2007-08-17"
=== MAIN LOG LEVEL COUNTS ===
D=3878
I=4626
W=126
E=18
C=121
Traceback=6
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=10
paused by !stop=4
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

- **心跳判断**：首轮主日志 size=865416 / mtime=`00:04:36`；复检 size=870949 / mtime=`00:12:41`（**+5533 B**；整文件级别计数 `D 3852→3878（+26）`、`I 4599→4626（+27）`、`C 119→121（+2）`，**W=126 / E=18 / TB=6 均未增加**）。新增记录共 55 条（D+I+C），窗口外分析（`/tmp/run46_outside.out`，`00:07:46 → 00:19:07`）实测 `UShareIPlay.log` 57 条（D=26 / I=29 / C=2 / W=0 / E=0 / TB=0），`chat.log` 0 条；包含 00:10:23 `软心揽温柔` 进入、00:11:12 自动邀请失败 I 级（未在邀请列表中找到）、00:11:17 离开、00:12:37–39 跳过旧歌等正常事件，无 W/E/TB。
- 两次快照 PID（`1871612/1871615/2218109/2218132/2218136`）、启动时间（`12-14 22:35:47` / `12-15 23:52:05/06`）、HEAD（`e7017793`）完全一致；Appium `/status` 两次均 HTTP 200 / ready:true；adb 两台 device；`Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18）、`开始主监控循环`=1（12-15 23:52:18）；`git status --short` 两次一致（` M appium.sh` / `?? 200` / `?? 260` / `?? 300`）。
- 复检时刻距首轮 **6m27s**（≥5 分钟要求满足）；主日志 mtime/size 推进证实心跳；W/E/TB 在两次快照间未增加；PID/启动时间/HEAD 未变。

### 2.3 心跳与未改动对象确认

| 检查 | 证据 |
|---|---|
| 主日志持续推进 | mtime `00:04:36` → `00:12:41`；size `865416` → `870949`（+5533 B）；`Out` 窗口（至 00:19:07）继续增长至 57 条记录，最后 `00:19:07` `send_playing_message`。 |
| 当前 run 未重启 | PID 与启动时间两次一致；主日志 `Application stopped`=0、`logger 设置完成` 窗口内 0（整文件 2 为 12-15 23:52 启动）、`开始主监控循环` 窗口内 0（整文件 1）；`_init_driver`=0、`Service unavailable`=0。 |
| 遗留物原样 | `logs/160` 131 B `Dec 15 02:25`、`logs/\[W\]` 131 B `Dec 14 10:19`、`温莉搜索结果.txt` 56747 B `Sep 28 17:14`、`chat_2026-07-09_17-30-04.log` 27,433,023 B `Jul 9 17:30` 均仍在（§2.1 补充核实），未删改。 |
| 远端工作树 | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 两次一致；未清理、未提交。 |

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `00:07:46` 与复检 `00:14:13` 均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行且 W/E/TB 未增。
- 两次快照进程 PID `2218109/2218132/2218136`（启动 `12-15 23:52:05/06`）与 Appium `1871612/1871615`（`12-14 22:35:47`）完全一致，且 HEAD 未变，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- 24h 窗口内 `Application stopped`=0、无进程重启；有一次人工控制台 `!stop` 暂停（进程存活，非停机）与一次 Timer 重启积压风暴（详见 [run46-patrol-report.md](./run46-patrol-report.md) §2.4/§7），均不是本轮恢复动作触发的（本轮在 00:07 之后仅只读检查，未向服务投递任何命令）。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane run w1:p9 "ls -l /tmp/run43_snap.sh /tmp/run42_analyze.py /tmp/run42_check2.py /tmp/run43_outside.py /tmp/run44_analyze.py /tmp/run44_outside.py /tmp/run45_analyze.py /tmp/run45_outside.py 2>&1"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run46_snap1.out 2>&1 && echo DONE46_SNAP1"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run46_snap1.out"
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 140
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,80p' /tmp/run45_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'WIN_|datetime\\(|BUILD|build' /tmp/run45_analyze.py | head -40"
herdr --machine ushare-play-103 pane run w1:pA "sed -e 's/WIN_END = datetime(2026, 12, 16, 20, 7, 13)/WIN_END = datetime(2026, 12, 17, 0, 7, 46)/' -e 's/WIN_START = datetime(2026, 12, 16, 15, 6, 51)/WIN_START = datetime(2026, 12, 16, 0, 0, 0)/' /tmp/run45_analyze.py > /tmp/run46_analyze.py && python3 /tmp/run46_analyze.py > /tmp/run46_an.out 2>&1 && echo DONE46_AN"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run46_an.out && grep -n '^=== ' /tmp/run46_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '749,940p' /tmp/run46_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '938,1100p' /tmp/run46_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1100,1271p' /tmp/run46_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '571,760p' /tmp/run46_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '938,1150p' /tmp/run46_an.out"（及分段读取）
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run46_snap2.out 2>&1 && echo DONE46_SNAP2"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run46_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run42_check2.py > /tmp/run46_check2.out 2>&1 && echo DONE46_CHECK2"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run42_check2.py"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/\\[W\\]' '/home/tony/github.com/forchain/logs/温莉搜索结果.txt' /home/tony/github.com/forchain/logs/chat_2026-07-09_17-30-04.log 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "sed 's/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/WIN_END = datetime(2026, 12, 17, 0, 7, 46)/' /tmp/run43_outside.py > /tmp/run46_outside.py && python3 /tmp/run46_outside.py > /tmp/run46_outside.out 2>&1 && echo DONE46_OUTSIDE"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run46_outside.out"
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run46_snap1.out`、`run46_analyze.py`、`run46_an.out`、`run46_inc.py`、`run46_inc.out`、`run46_check2.out`、`run46_snap2.out`、`run46_outside.py`、`run46_outside.out`；日志原始上下文读取使用 `sed`/`grep`/`awk` 只读命令（见 [run46-patrol-report.md](./run46-patrol-report.md) §10）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 00:07:46 与 00:14:13 两次快照原始输出（§2）。 |
| 当前 run（12-15 23:52:18 起）无停机、无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2（12-15 23:52:18）、`开始主监控循环`=1；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥5 分钟且心跳已证实 | 【已证实】 | 首轮 00:07:46 → 复检 00:14:13（6m27s）；size 865416 → 870949 B（+5533 B）；mtime 00:04:36 → 00:12:41（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3、§4）。 |
| 房间 `FM15321640` | 【已证实】 | 最近 `Room verified at room_id_event: FM15321640` 于 `12-16 23:35:00`；此后房间标题/话题正常更新。 |
| 远端 HEAD（`e7017793`）与本地 `origin/main`（`b0458ed`）不一致 | 【已证实】 | 远端落后 17 个 `docs:` 提交（全部为巡检报告归档/收尾提交，`src/` 无差异）；`e7017793` 是 `origin/main` 祖先，远端代码等价 #593。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls -l` 实测仍在（131 B `12-15_02:25`、131 B `12-14_10:19`、56747 B `09-28_17:14`、27,433,023 B `07-09_17:30`）；均未清理、未修改。 |
| 24h 窗口日志统计、W/E 签名、Timer 重启积压风暴、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run46-patrol-report.md](./run46-patrol-report.md)（24h 窗口 n=8240，W=117/E=14/TB=3；增量窗口 20:07:13→00:07:46 n=1890，W=47/E=8/TB=1；判定进入修复链：Timer stop→start 积压补发缺陷）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run45 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点 | 【未验证/仍缺第 2 整点】 | AC-PROD 24h 窗口内仅 11:00:40 1 次拒绝（run44 已记录）；增量窗口 0 次拒绝，仍缺第 2 个整点；脚本化 AC-E2E 仍未做（patrol 报告 §3、§8）。 |
| Timer 重启积压缺陷根因/修复 | 【已复现；待修复链】 | 本地 `/tmp/repro_timer_backlog.py` 复现：`start→stop→advance→start` 后过期重复定时器立即触发；根因见 patrol 报告 §7.1；修复由子节点 `run46-fix` 在独立 worktree 执行。 |
