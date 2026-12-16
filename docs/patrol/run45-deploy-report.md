# run45 部署报告（本轮未部署 — 无修复链 / 无合并提交；仅远端只读复核）

- 任务：`task_3206632ef9ae`（dispatch `ctx_f64f978afe6f`；run id `run_8ca8662c6479`；节点 `run45-deploy-nofix`）；父任务/根巡检主控 `task_b386e8e01bc7`（`ctx_b96de6ab2939`，父 run `run_b7ec0d29ceb1`）。
- 上游事实：`run45-patrol`（`task_b386e8e01bc7` / `ctx_b96de6ab2939`）判定**不进入修复链**（无 open issue、无周期性 WARNING、无代码回归），见 [run45-patrol-report.md](./run45-patrol-report.md) §7.1。本轮无 `run45-fix` / `run45-accept` 节点，无代码变更、无 PR、无合并。
- 结论：**本轮未部署，未拉取远端代码，未停止/重启任何进程**。远端 HEAD 保持 `e7017793a72758ec1bcdd7b8623ae457367f122e`（#593），服务健康运行中。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部远端动作只经 `herdr --machine ushare-play-103 pane list/read/run`。**未使用** `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
- 复核执行时间：远端第一次快照 `2026-12-16 20:22:37 CST`，第二次快照 `2026-12-16 20:28:05 CST`（间隔 **5m28s**，满足 ≥5 分钟）。

---

## 1. 未部署原因与判定

| 项 | 状态 | 依据 |
|---|---|---|
| 上游修复链判定 | **不进入修复链** | `run45-patrol-report.md` 结论速览与 §7.1：无 open issue、无周期性 WARNING、无回归；判定不进入修复链。 |
| `run45-fix` | **不存在（未启动）** | `orca orchestration task-list --run run_8ca8662c6479 --json` 仅返回本任务 `task_3206632ef9ae`；`task-list --run run_b7ec0d29ceb1 --json` 仅返回根巡检 `task_b386e8e01bc7`。协调者 handoff 说明本任务另建子 Run（`run_8ca8662c6479`），无 fix/accept/deploy 兄弟节点。 |
| `run45-accept` | **不存在（未启动）** | 同上；无验收报告、无 dispatch。 |
| `run45-deploy` | **不存在（未执行）** | 同上（无修复链路径不执行部署）。 |
| 新代码提交 / PR / 合并 | **无** | 无 `run45-fix-report.md` / `run45-accept-report.md`；本轮无 squash SHA（最近一次 squash 合并仍是 run37 的 `e7017793`）。 |
| 远端是否有新构建要拉 | **无** | `origin/main`（本地 `bb0b9da`）自 `e7017793` 之后 15 个提交全部为 `docs: 归档/补记 run* 巡检报告` 文档提交（`git rev-list --count e7017793..origin/main` = 15；`git diff --name-only e7017793..origin/main -- src/ tests/ config/ run.sh appium.sh` 为空）；`e7017793` 是 `origin/main` 的祖先（`git merge-base --is-ancestor` = yes）。 |
| 远端服务状态 | **健康运行中** | 快照见 §3：三件套 PID 未变、Appium 200/ready、adb 两台 device、主日志持续推进。 |

**因此本次未执行**：`git fetch` / `git merge --ff-only`、`kill -TERM`、`bash ./run.sh`、`./appium.sh`。严禁为了「有部署动作」而重启服务或拉取代码；以上均未执行。

---

## 2. 面板分工（`herdr --machine ushare-play-103 pane list` 实测，20:22 CST）

| 面板 | 标题 / 用途（实测） | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入（Appium 健康，不重启） |
| `w1:pB` | `./run.sh`（SharePlay 服务面板，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入、未触碰 |
| `w1:p9` | 仓库 shell（本报告只读快照执行处） | `/home/tony/github.com/forchain/UShareIPlay` | 注入只读快照脚本（2 次）并读取输出 |
| `w1:pA` | logs shell | `/home/tony/github.com/forchain/logs` | 仅注入 `cat /tmp/run45_cleanup_snap1.out` 展示快照 1 输出（只读） |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 未触碰 |

---

## 3. 远端只读复核证据（`w1:p9`）

本段全部为只读命令（复用已有只读脚本 `/tmp/run43_snap.sh`，两次输出写入 `/tmp/run45_cleanup_snap1.out`、`/tmp/run45_cleanup_snap2.out` 后读取），未改动远端仓库文件、日志或进程；未清理任何历史 `/tmp` 文件与日志。

### 3.1 快照 1（远端 `Wed Dec 16 08:22:37 PM CST 2026`）

```text
=== DATE ===
Wed Dec 16 08:22:37 PM CST 2026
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
size=681443 mtime=2026-12-16 20:22:06.282352878 +0800
=== MAIN LOG TAIL（末 3 行） ===
12-16 20:14:59 [I]send_playing_message:123 - Hidden "First Time - Jessie Ware • Glasshouse (Deluxe Edition) 2017-10-20"
12-16 20:19:04 [I]send_playing_message:123 - Hidden "Love The Permission To Rest(爱之休息) - 哇泽 • Love The Permission To Rest (爱之休息) 2026-11-04"
12-16 20:22:06 [I]send_playing_message:123 - Hidden "nuits d'été - Oscar Anton/Clementine • April Pack 2020-04-24"
=== MAIN LOG LEVEL COUNTS ===
D=3115
I=3530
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

### 3.2 快照 2（远端 `Wed Dec 16 08:28:05 PM CST 2026`）

```text
=== DATE ===
Wed Dec 16 08:28:05 PM CST 2026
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
size=684122 mtime=2026-12-16 20:27:58.299806891 +0800
=== MAIN LOG TAIL（末 3 行） ===
12-16 20:27:56 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-16 20:27:57 [D]_scan_missed_history:610 - last_chat=【soul星铲铲记】恭喜伍拾贰｛亦宸｝刮1张木铲铲卡片铲出价值25555soul币价值奖励，赶紧去试试吧！
快去看看>>
12-16 20:27:58 [D]wait_for_element_clickable:111 - Found clickable element: message_list
=== MAIN LOG LEVEL COUNTS ===
D=3129
I=3544
W=79
E=10
C=96
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

### 3.3 与 run45 巡检健康快照对照（「未部署即未破坏现状」）

| 项 | 巡检复检（20:17:28，`run45-health-report.md`） | 本次只读复核（20:22:37 / 20:28:05） | 结论 |
|---|---|---|---|
| 远端 HEAD | `e7017793a72758ec1bcdd7b8623ae457367f122e` | 同左（两次一致） | 未变 ✔ |
| `git status --short` | `M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同左（两次一致） | 原样保留 ✔ |
| Appium | `1871612` / `1871615`，起于 `Mon Dec 14 22:35:47 2026`；`/status` HTTP 200 / `ready:true`（build 2.13.1） | PID/启动时间同左；`/status` 两次均 HTTP 200 / `ready:true`（build 2.13.1） | 未重启，健康 ✔ |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 两台均 `device`（两次一致） | 两台 online ✔ |
| SharePlay 三件套 | `2218109`（`bash ./run.sh`，23:52:05）、`2218132`（`uv run ushareiplay`，23:52:06）、`2218136`（`.venv/bin/ushareiplay`，23:52:06） | 同左（两次一致） | 未重启，运行中 ✔ |
| 主日志 `logs/UShareIPlay.log` | size=681161，mtime=20:14:59 | 快照1：size=681443，mtime=20:22:06；快照2：size=684122，mtime=20:27:58 | 自巡检复检 +2961 B；两次快照间 +2679 B，持续推进 ✔ |
| 日志级别计数 | D=3115 / I=3528 / W=79 / E=10 / C=95 / TB=5 | 快照1：D=3115 / I=3530 / W=79 / E=10 / C=95 / TB=5；快照2：D=3129 / I=3544 / W=79 / E=10 / C=96 / TB=5 | 仅 D/I/C 增长；W/E/TB 未增加 ✔ |
| 当前 run 存活标记 | `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1 | 两次快照同左 | 当前 run 无停机/无重启 ✔ |
| 日志文件轮转 | 当前文件 `UShareIPlay.log` | 仍为 `UShareIPlay.log`（无新文件产生） | 未轮转 ✔ |

- 说明：本次只读复核未重新全量统计窗口日志；W/E/TB 窗口统计以 `run45-patrol-report.md` 为准。
- 远端仓库与本地关系：`git merge-base --is-ancestor e7017793 origin/main` = yes；`git rev-list --count e7017793..origin/main` = 15（全部为 docs 归档/补记提交）；远端 HEAD 落后但不缺代码。

---

## 4. 命令清单（实发）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 3
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run45_cleanup_snap1.out 2>&1 && echo DONE45_CLEANUP_SNAP1"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run45_cleanup_snap1.out"
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 120
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 2
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run45_cleanup_snap2.out 2>&1 && echo DONE45_CLEANUP_SNAP2"
herdr --machine ushare-play-103 pane run w1:p9 "cat /tmp/run45_cleanup_snap2.out"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 200
herdr --machine ushare-play-103 pane run w1:p9 "tail -n 3 /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 5
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '/^=== MAIN LOG TAIL 30 ===/,/^=== MAIN LOG LEVEL COUNTS ===/p' /tmp/run45_cleanup_snap2.out | tail -n 5"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 8
```

本地只读核对：

```text
git merge-base --is-ancestor e7017793a72758ec1bcdd7b8623ae457367f122e origin/main
git rev-list --count e7017793..origin/main
git diff --name-only e7017793..origin/main -- src/ tests/ config/ run.sh appium.sh
git ls-remote origin refs/heads/main
```

- 远端 `/tmp` 新增只读输出文件：`run45_cleanup_snap1.out`、`run45_cleanup_snap2.out`（复用既有 `/tmp/run43_snap.sh`，未上传新脚本）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 复核结论

- **本轮未部署**：无修复链、无新合并提交、无新代码构建；远端 HEAD 仍为 `e7017793`（#593），远端服务三件套与 Appium 进程均沿用 run45 巡检时的运行实例（未停止、未重启、未拉代码）。
- 只读复核确认：HEAD / `git status --short` 原样、Appium HTTP 200 + `ready:true`、adb 两台 `device`、主日志自巡检复检（20:14:59）以来继续推进（+2961 B，两次快照间 +2679 B，mtime 20:22:06 → 20:27:58）、PID 与启动时间两次一致。
- 未触碰 `w1:p1` / `w1:pB` / `w1:p3` / `w1:p6` / `w1:p5` / `w1:pC` / `w2:p1`；未修改远端仓库文件、日志或远端分支；未清理远端历史日志与 `/tmp` 历史文件。
