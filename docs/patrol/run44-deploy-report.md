# run44 部署报告（本轮未部署 — 无修复链 / 无合并提交；仅远端只读复核）

- 任务：`task_1cfa6ff5955d`（dispatch `ctx_4a5e2a043078`；run id `run_7224b6a7537c`；节点 `run44-deploy-nofix`）。
- 上游事实：`run44-patrol`（`task_0a0d4e21f492` / `ctx_9f6a978f256b`）判定**不进入修复链**（无 open issue、无周期性 WARNING、无代码回归），见 [run44-patrol-report.md](./run44-patrol-report.md)。`run44-fix`（`task_8b49403be7c1`）、`run44-accept`（`task_426be71e9ea4`）节点为 failed 跳过（未启动、无 dispatch、无代码变更、无 PR、无合并）。
- 结论：**本轮未部署，未拉取远端代码，未停止/重启任何进程**。远端 HEAD 保持 `e7017793a72758ec1bcdd7b8623ae457367f122e`（#593），服务健康运行中。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部远端动作只经 `herdr --machine ushare-play-103 pane list/read/run`。**未使用** `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
- 复核执行时间：远端第一次快照 `2026-12-16 15:21:12 CST`，第二次快照 `2026-12-16 15:27:03 CST`（间隔 **5m51s**，满足 ≥5 分钟）。

---

## 1. 未部署原因与判定

| 项 | 状态 | 依据 |
|---|---|---|
| 上游修复链判定 | **不进入修复链** | `run44-patrol-report.md` 结论速览与 §7.1：无 open issue、无周期性 WARNING、无回归；判定不进入修复链。 |
| `run44-fix` | **未启动（跳过）** | `orca orchestration task-list --run run_7224b6a7537c --json`：`task_8b49403be7c1` status=`failed`（跳过节点），无 `dispatchId`。 |
| `run44-accept` | **未启动（跳过）** | 同上：`task_426be71e9ea4` status=`failed`（跳过节点），无 `dispatchId`。 |
| `run44-deploy` | **未执行** | 同上：`task_6146bacc01ea` status=`pending`（无修复链路径不执行）。 |
| 新代码提交 / PR / 合并 | **无** | 无 `run44-fix-report.md` / `run44-accept-report.md`；本轮无 squash SHA（最近一次 squash 合并仍是 run37 的 `e7017793`）。 |
| 远端是否有新构建要拉 | **无** | `origin/main` 自 `e7017793` 之后 13 个提交全部为 `docs: 归档/补记…` 文档提交（`e7017793..origin/main`，`git diff --name-only e7017793..origin/main -- src/ tests/ config/ run.sh appium.sh` 为空）；`e7017793` 是 `origin/main` 的祖先（`git merge-base --is-ancestor` = yes）。 |
| 远端服务状态 | **健康运行中** | 快照见 §3：三件套 PID 未变、Appium 200/ready、adb 两台 device、主日志持续推进。 |

**因此本次未执行**：`git fetch` / `git merge --ff-only`、`kill -TERM`、`bash ./run.sh`、`./appium.sh`。严禁为了「有部署动作」而重启服务或拉取代码；以上均未执行。

---

## 2. 面板分工（`herdr --machine ushare-play-103 pane list` 实测，15:20 CST）

| 面板 | 标题 / 用途（实测） | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入（Appium 健康，不重启） |
| `w1:pB` | `./run.sh`（SharePlay 服务面板，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入、未触碰 |
| `w1:p9` | 仓库 shell（本报告只读快照执行处） | `/home/tony/github.com/forchain/UShareIPlay` | 注入只读快照脚本（2 次）并读取输出 |
| `w1:pA` | logs shell | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 未触碰 |

---

## 3. 远端只读复核证据（`w1:p9`）

本段全部为只读命令（复用已有只读脚本 `/tmp/run43_snap.sh`，两次输出写入 `/tmp/run44_cleanup_snap1.out`、`/tmp/run44_cleanup_snap2.out` 后读取），未改动远端仓库文件、日志或进程；未清理任何历史 `/tmp` 文件与日志。

### 3.1 快照 1（远端 `Wed Dec 16 03:21:12 PM CST 2026`）

```text
=== DATE ===
Wed Dec 16 03:21:12 PM CST 2026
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
size=551039 mtime=2026-12-16 15:21:05.052881580 +0800
=== MAIN LOG TAIL（末 3 行） ===
12-16 15:21:01 [D]acquire:95 - [ui_lock] acquired: seat_auto_invite:Oi
12-16 15:21:03 [I]expand:349 - Expanded seat panel
12-16 15:21:05 [D]handle:69 - Risk element collapse_seats skipped: UI 锁被持有，面板归持锁流程所有
=== MAIN LOG LEVEL COUNTS ===
D=2467
I=2866
W=63
E=10
C=70
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

### 3.2 快照 2（远端 `Wed Dec 16 03:27:03 PM CST 2026`）

```text
=== DATE ===
Wed Dec 16 03:27:03 PM CST 2026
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
size=557426 mtime=2026-12-16 15:25:13.320547579 +0800
=== MAIN LOG TAIL（末 3 行） ===
12-16 15:24:43 [I]user_count:112 - User count updated: 7 -> 6
12-16 15:24:43 [I]_log_info:336 - All avatars offline for 'Souffle' → triggering user_leave as canonical 'Souffle'
12-16 15:25:13 [I]send_playing_message:123 - Hidden "执迷不悟 (粤语版) - 何仟仟 • 执迷不悟 (粤语版) 2025-08-26"
=== MAIN LOG LEVEL COUNTS ===
D=2499
I=2900
W=63
E=10
C=72
Traceback=5
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=6
paused by !stop=3
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

### 3.3 与 run44 巡检健康快照对照（「未部署即未破坏现状」）

| 项 | 巡检复检（15:17:14，`run44-health-report.md`） | 本次只读复核（15:21:12 / 15:27:03） | 结论 |
|---|---|---|---|
| 远端 HEAD | `e7017793a72758ec1bcdd7b8623ae457367f122e` | 同左（两次一致） | 未变 ✔ |
| `git status --short` | `M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同左（两次一致） | 原样保留 ✔ |
| Appium | `1871612` / `1871615`，起于 `Mon Dec 14 22:35:47 2026`；`/status` HTTP 200 / `ready:true`（build 2.13.1） | PID/启动时间同左；`/status` 两次均 HTTP 200 / `ready:true`（build 2.13.1） | 未重启，健康 ✔ |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 两台均 `device`（两次一致） | 两台 online ✔ |
| SharePlay 三件套 | `2218109`（`bash ./run.sh`，23:52:05）、`2218132`（`uv run ushareiplay`，23:52:06）、`2218136`（`.venv/bin/ushareiplay`，23:52:06） | 同左（两次一致） | 未重启，运行中 ✔ |
| 主日志 `logs/UShareIPlay.log` | size=545862，mtime=15:17:03 | 快照1：size=551039，mtime=15:21:05；快照2：size=557426，mtime=15:25:13 | 自巡检复检 +11564 B；两次快照间 +6387 B，持续推进 ✔ |
| 日志级别计数 | D=2433 / I=2842 / W=63 / E=10 / C=69 / TB=5 | 快照1：D=2467 / I=2866 / W=63 / E=10 / C=70 / TB=5；快照2：D=2499 / I=2900 / W=63 / E=10 / C=72 / TB=5 | 仅 D/I/C 增长；W/E/TB 未增加 ✔ |
| 当前 run 存活标记 | `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1 | 两次快照同左 | 当前 run 无停机/无重启 ✔ |
| 日志文件轮转 | 当前文件 `UShareIPlay.log` | 仍为 `UShareIPlay.log`（无新文件产生） | 未轮转 ✔ |

- 说明：本次只读复核未重新全量统计窗口日志；W/E/TB 窗口统计以 `run44-patrol-report.md` 为准。
- 远端仓库与本地关系：`git merge-base --is-ancestor e7017793 origin/main` = yes；`git rev-list --count e7017793..origin/main` = 13（全部为 docs 归档/补记提交）；远端 HEAD 落后但不缺代码。

---

## 4. 命令清单（实发）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 30
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 60
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run44_cleanup_snap1.out 2>&1 && echo DONE44_CLEANUP_SNAP1"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '1,80p' /tmp/run44_cleanup_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '81,200p' /tmp/run44_cleanup_snap1.out"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run44_cleanup_snap2.out 2>&1 && echo DONE44_CLEANUP_SNAP2"
herdr --machine ushare-play-103 pane run w1:p9 "awk '/^=== DATE ===/,/^=== LOGS LS ===/' /tmp/run44_cleanup_snap2.out && sed -n '/^=== MAIN LOG STAT ===/,\$p' /tmp/run44_cleanup_snap2.out | head -45"
herdr --machine ushare-play-103 pane run w1:p9 "sed -n '/^=== MARKER COUNTS ===/,\$p' /tmp/run44_cleanup_snap2.out && tail -n 3 /home/tony/github.com/forchain/logs/UShareIPlay.log"
```

本地只读核对：

```text
git merge-base --is-ancestor e7017793a72758ec1bcdd7b8623ae457367f122e origin/main
git rev-list --count e7017793..origin/main
git diff --name-only e7017793..origin/main -- src/ tests/ config/ run.sh appium.sh
git ls-remote origin refs/heads/main
```

- 远端 `/tmp` 新增只读输出文件：`run44_cleanup_snap1.out`、`run44_cleanup_snap2.out`（复用既有 `/tmp/run43_snap.sh`，未上传新脚本）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 复核结论

- **本轮未部署**：无修复链、无新合并提交、无新代码构建；远端 HEAD 仍为 `e7017793`（#593），远端服务三件套与 Appium 进程均沿用 run44 巡检时的运行实例（未停止、未重启、未拉代码）。
- 只读复核确认：HEAD / `git status --short` 原样、Appium HTTP 200 + `ready:true`、adb 两台 `device`、主日志自巡检复检（15:17:03）以来继续推进（+11564 B，两次快照间 +6387 B，mtime 15:21:05 → 15:25:13）、PID 与启动时间两次一致。
- 未触碰 `w1:p1` / `w1:pB` / `w1:p3` / `w1:p6` / `w1:pA` / `w1:p5` / `w1:pC` / `w2:p1`；未修改远端仓库文件、日志或远端分支；未清理远端历史日志与 `/tmp` 历史文件。
