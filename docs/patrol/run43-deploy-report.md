# run43 部署报告（本轮未部署 — 无修复链 / 无合并提交；仅远端只读复核）

- 任务：`task_478e3a85c887`（dispatch `ctx_89f9e7e88b6b`）；轮次：run43（run id `run_43c8a78240dc`）。
- 上游事实：`run43-patrol`（`task_8de44f027c57` / `ctx_219db866c5b2`）判定**不进入修复链**（无 open issue、无周期性 WARNING、无代码回归），见 [run43-patrol-report.md](./run43-patrol-report.md)。`run43-fix`、`run43-accept` 节点已跳过（未启动、无 dispatch、无代码变更、无 PR、无合并）。
- 结论：**本轮未部署，未拉取远端代码，未停止/重启任何进程**。远端 HEAD 保持 `e7017793a72758ec1bcdd7b8623ae457367f122e`（#593），服务健康运行中。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部远端动作只经 `herdr --machine ushare-play-103 pane list/read/run/wait-output`。**未使用** `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
- 复核执行时间：远端 `2026-12-16 10:36:28–10:36:50 CST`（本地 `2026-12-16 10:37 CST`）。

---

## 1. 未部署原因与判定

| 项 | 状态 | 依据 |
|---|---|---|
| 上游修复链判定 | **不进入修复链** | `run43-patrol-report.md` 结论速览与 §7.1：无 open issue、无周期性 WARNING、无回归；建议不进入修复链。 |
| `run43-fix` | **未启动（跳过）** | `orca orchestration task-list --run run_43c8a78240dc`：`task_43b8cff41e4a` status=`failed`（跳过节点），无 `dispatchId`。 |
| `run43-accept` | **未启动（跳过）** | 同上：`task_0cf0be39d01f` status=`failed`（跳过节点），无 `dispatchId`。 |
| 新代码提交 / PR / 合并 | **无** | 无 `run43-fix-report.md` / `run43-accept-report.md`；本轮无 squash SHA（最近一次 squash 合并仍是 run37 的 `e7017793`）。 |
| 远端是否有新构建要拉 | **无** | `origin/main` 自 `e7017793` 之后 11 个提交全部为 `docs: 归档…` 文档提交（`e7017793..385f5f9`），无代码差异；`e7017793` 是 `origin/main` 的祖先（`git merge-base --is-ancestor` = yes）。 |
| 远端服务状态 | **健康运行中** | 快照见 §3：三件套 PID 未变、Appium 200/ready、adb 两台 device、主日志持续推进。 |

**因此本次未执行**：`git fetch` / `git merge --ff-only`、`kill -TERM`、`bash ./run.sh`、`./appium.sh`。严禁为了「有部署动作」而重启服务或拉取代码；以上均未执行。

---

## 2. 面板分工（`herdr --machine ushare-play-103 pane list` 实测，10:36 CST）

| 面板 | 标题 / 用途（实测） | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入（Appium 健康，不重启） |
| `w1:pB` | `./run.sh`（SharePlay 服务面板，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入（仅 `pane read` 观察服务输出） |
| `w1:p9` | 仓库 shell（本报告只读快照执行处） | `/home/tony/github.com/forchain/UShareIPlay` | 注入只读快照脚本（2 次） |
| `w1:pA` | logs shell | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 未触碰 |

---

## 3. 远端只读复核证据（`w1:p9`）

本段全部为只读命令（`/tmp/run43_deploy_ro.sh`、`/tmp/run43_deploy_ro2.sh` base64 上传后 `bash` 执行），未改动远端仓库文件、日志或进程。仅新增自身只读脚本/输出到远端 `/tmp/run43_deploy_ro*`；未清理任何历史 `/tmp` 文件与日志。

### 3.1 快照 1（远端 `Wed Dec 16 10:36:28 AM CST 2026`）

```text
=== REMOTE_DATE ===
Wed Dec 16 10:36:28 AM CST 2026
=== REMOTE_HOST ===
ubuntu-24
=== HEAD ===
e7017793a72758ec1bcdd7b8623ae457367f122e
main
e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)
=== GIT_STATUS ===
## main...origin/main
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
=== APP_STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG ===
size=428459 mtime=2026-12-16 10:34:23.391147659 +0800
12-16 10:27:06 [I]send_playing_message:123 - Hidden "No Good - Kristina Alcordo • No Good 2017-05-23"
12-16 10:30:49 [I]send_playing_message:123 - Hidden "Don't Dream It's Over - Lolo • I Give It A Year (Original Soundtrack) 2013-01-01"
12-16 10:34:23 [I]send_playing_message:123 - Hidden "Helpless (feat. Ja Rule) - Ashanti/Ja Rule • The Hamilton Mixtape 2016-12-02"
=== NOW_EPOCH ===
1797388588
```

### 3.2 快照 2（远端 `Wed Dec 16 10:36:50 AM CST 2026`）

```text
=== RO_DATE ===
Wed Dec 16 10:36:50 AM CST 2026
=== LOG2 ===
size=428459 mtime=2026-12-16 10:34:23.391147659 +0800
12-16 10:30:49 [I]send_playing_message:123 - Hidden "Don't Dream It's Over - Lolo • I Give It A Year (Original Soundtrack) 2013-01-01"
12-16 10:34:23 [I]send_playing_message:123 - Hidden "Helpless (feat. Ja Rule) - Ashanti/Ja Rule • The Hamilton Mixtape 2016-12-02"
=== HEAD2 ===
e7017793a72758ec1bcdd7b8623ae457367f122e
 M appium.sh
?? 200
?? 260
?? 300
```

### 3.3 与 run43 巡检健康快照对照（「未部署即未破坏现状」）

| 项 | 巡检复检（10:18:18，`run43-health-report.md`） | 本次只读复核（10:36:28 / 10:36:50） | 结论 |
|---|---|---|---|
| 远端 HEAD | `e7017793a72758ec1bcdd7b8623ae457367f122e` | 同左 | 未变 ✔ |
| `git status --short` | `M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同左 | 原样保留 ✔ |
| Appium | `1871612` / `1871615`，起于 `Mon Dec 14 22:35:47 2026`；`/status` HTTP 200 / `ready:true`（build 2.13.1） | PID/启动时间同左；`/status` HTTP 200 / `ready:true`（build 2.13.1） | 未重启，健康 ✔ |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 两台均 `device` | 两台 online ✔ |
| SharePlay 三件套 | `2218109`（`bash ./run.sh`，23:52:05）、`2218132`（`uv run ushareiplay`，23:52:06）、`2218136`（`.venv/bin/ushareiplay`，23:52:06） | 同左 | 未重启，运行中 ✔ |
| 主日志 `logs/UShareIPlay.log` | size=424972，mtime=10:16:26，末条 10:16:26 | size=428459，mtime=10:34:23，末条 10:34:23 | +3487 B，持续推进 ✔ |
| 日志文件轮转 | 当前文件 `UShareIPlay.log` | 仍为 `UShareIPlay.log`（无新文件产生） | 未轮转；新日志文件 W/E/Traceback 计数不适用 ✔ |
| 末条距读取秒数 | 112s（健康报告复检口径） | 125s（10:36:28）/ 147s（10:36:50 时值未再变化，属播放心跳间隔，非停滞） | 快照 2 时刻处于两条 `send_playing_message` 心跳之间；PID 与 mtime 前已证明存活，服务健康 ✔ |

- 说明：本次只读复核未重新全量统计主日志 W/E/Traceback；`tail` 所见记录均为 `[I]` 级 `send_playing_message` 心跳。W/E/TB 全量统计以 `run43-patrol-report.md`（窗口终点 10:08:13）与 `run43-health-report.md`（10:18:18 复检：D=1888 / I=2182 / W=59 / E=10 / C=46 / Traceback=5）为准。
- 远端仓库与本地关系：`git merge-base --is-ancestor e7017793 origin/main` = yes；`git rev-list --count e7017793..origin/main` = 11（全部为 docs 归档提交，最新 `385f5f9`）；远端 HEAD 落后但不缺代码。

---

## 4. 命令清单（实发）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane read w1:pB --source visible --lines 12
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run43_deploy_ro.sh && bash /tmp/run43_deploy_ro.sh | tee /tmp/run43_deploy_ro.out"
herdr --machine ushare-play-103 pane wait-output w1:p9 --match "=== END ===" --source recent-unwrapped --timeout 30000
herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run43_deploy_ro2.sh && bash /tmp/run43_deploy_ro2.sh"
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 20
```

本地只读核对：

```text
git merge-base --is-ancestor e7017793a72758ec1bcdd7b8623ae457367f122e origin/main
git rev-list --count e7017793..origin/main
git ls-remote origin refs/heads/main
```

---

## 5. 复核结论

- **本轮未部署**：无修复链、无新合并提交、无新代码构建；远端 HEAD 仍为 `e7017793`（#593），远端服务三件套与 Appium 进程均沿用 run43 巡检时的运行实例（未停止、未重启、未拉代码）。
- 只读复核确认：HEAD / `git status --short` 原样、Appium HTTP 200 + `ready:true`、adb 两台 `device`、主日志自巡检复检（10:18:18）以来继续推进（+3487 B，mtime 10:16:26 → 10:34:23）。
- 未触碰 `w1:p1` / `w1:pB` / `w1:p3` / `w1:p6` / `w1:pA` / `w1:p5` / `w1:pC` / `w2:p1`；未修改远端仓库文件、日志或远端分支；未清理远端历史日志与 `/tmp` 历史文件。
