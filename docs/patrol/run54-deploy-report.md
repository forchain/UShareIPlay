# run54 部署报告（验收 PASS → squash 合并 cd8113a → herdr 部署 → 部署后 3 次快照 + 真机冒烟）

- 验收节点 task：`task_62d146430ef5`；dispatch：`ctx_1544c44a5148`；轮次：run54（2026-12-18 16:0x CST）。
- 父节点：`run54-fix`（dispatch `ctx_81afa7389aa5` / task `task_6d53b70f1014`），交付 PR **#597**（分支 `fix/run54-command-reliability`，3 提交 `28edd77`、`116e333`、`fcfa85b`）。
- 上游巡检：[run54-patrol-report.md](./run54-patrol-report.md) §7.2 待修清单（3 项 P2：已是房管 `/admin`+`/seat`、座检后 `/recommend`、`/radio radar` 慢渲染）与 [run54-health-report.md](./run54-health-report.md)。
- 验收制品：[docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/](../acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/)（skill `blackbox-acceptance-gate`）。
- 被测构建：PR #597 head `fcfa85baae2fd1953b6e199addaffebb3bc4ff6d` → squash `cd8113a50a2386f1becca41fcb23d5139da567da`（`fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)`）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 验收判定 | **PASS**（A1/A2/A3 独立探针在候选 8 passed、修复前 4431bf1 8 failed）；AC-REAL-E2E 标 **PARTIAL（未直接真机复现，走冒烟路径）** |
| 单测 | 定向 `373 passed in 41.95s`；全量 `3311 passed in 292.52s (0:04:52)`，0 failed；冒烟 `239 passed in 5.32s` |
| 静态检查 | 改动 11 文件与全仓 ruff F/E9 计数与修复前完全一致（3 / 162 既有，无新增） |
| PR 合并 | `gh pr merge 597 --squash --delete-branch` → `MERGED` @ `2026-12-18T08:14:14Z`；mergeCommit = origin/main = 本地 main = `cd8113a50a2386f1becca41fcb23d5139da567da`；`4431bf1..cd8113a` = 1 个提交 |
| 自动 tag / release | tag `v0.347.3` → `cd8113a5`；release `v0.347.3 - fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷`（`2026-12-18T08:14:33Z`）；workflow success 19s |
| 部署前快照（16:14:43） | HEAD `38a22d7`（#596）；旧 PIDs `2913756/2913777/2913780`；Appium 200/ready v2.13.1；adb 双设备；主日志 393443 B / 4286 行；`room_state={"expected_party_id": null}` |
| 停旧 / 起新 | SIGTERM `2913756 2913777 2913780` → 无残留；新 PIDs `3149078`（bash run.sh）/ `3149106`（uv run）/ `3149110`（python）（16:15:23–24） |
| 部署后快照 1（16:15:54） | HEAD `cd8113a5`；Appium PID 未变 200/ready；adb 双设备；新日志 89 行 / 6830 B；W=0 E=0 TB=0；`Application stopped`=0；`toggle_paused`=0 |
| 部署后中间快照（16:20:48） | HEAD `cd8113a5`；PIDs 未变；Appium 200/ready；adb 双设备；日志 145 行 / 11764 B（快照 1 后 +56 行）；W/E/TB=0；`Application stopped`=0；`toggle_paused`=0 |
| 部署后快照 3（16:25:43，距快照 1 **9m49s**） | HEAD `cd8113a5`；PIDs `3149078/3149106/3149110` 未变；Appium 200/ready；adb 双设备；日志 147 行 / 12009 B（16:21:11/16:25:33 新增出歌日志）；W=0 E=0 TB=0；`Application stopped`=0；`toggle_paused`=0 |
| 真机冒烟 | 启动日志含 `AppHandler logger 设置完成: SoulHandler/QQMusicHandler`、`Loaded 33 timers from database`、`Loaded 33 timers on startup`、`Room verified at startup: FM15321640`；日志 W/E/TB=0；座位面板展开/收起正常 |
| Appium | 全程健康（PID `2880692/2880695` 未变），**未重启**、未执行 `./appium.sh` |
| 遗留物 | `M appium.sh`、`?? 200`、`?? 260`、`?? 300`、`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat、`room_state.json`、`config.local.yaml` 均未动 |

---

## 1. 验收结论（blackbox-acceptance-gate）

**总体：PASS（A1–A3 逐条 PASS；AC-REAL-E2E 标 PARTIAL——未直接真机复现，按任务书走冒烟路径）。**

独立探针 `probes/probe_run54_accept.py` 由本节点自写（不复用 run54-fix 新增测试），同时在候选 worktree `fcfa85b` 与修复前 main `4431bf1` 上运行：

| 验收点 | 探针输入 → 可观测输出 | 候选 `fcfa85b` | 修复前 `4431bf1` | 判定 |
|---|---|---|---|---|
| A1 已是房管同批 `/admin`+`/seat` | ①仅 `close_button_1` 存在时 `SoulOnlineDrawerDriver.dismiss_profile_card()` → True、点击该页内键、无 back；②`OnlineDrawer.close_profile_card()` 首次 False 第二次 True → 两次均在 `ui_lock.locked()` 下、返回 True、卡片已关；③`ManageAdmin.manage_admin(enable=True)` 对已是房管目标 → 抛 `AlreadyRoomAdmin`、`dismiss_attempts==2`、`card_open=False`、`drawer_open=False`、journal 无 back | 3/3 通过 | 3/3 失败（返回 False / 不重试不返回 True / 卡片仍开） | **PASS** |
| A2 有预约座位用户座检后立刻 `/recommend` | `SeatService.check_user_specific_seat("Tester", 9)`（6 张空桌位）→ 退出后 `panel.expanded is False`；随后 `RoomProfileManager.set_recommendation(True)`（driver 在面板展开时拒绝 open）→ `open_attempts_while_expanded==0`、`opened==1`、`close_calls==1`、结果 `{'success': True, 'recommendation_enabled': True}` | 通过 | 失败（面板仍展开、settings 打不开） | **PASS** |
| A3 `/radio radar`（含慢渲染） | 虚拟时钟 finder：①song/singer 12s 就绪 → `outcome.ok`、song/singer 正确、`finder.now==12`、有 `wait_any:radar_song/radar_singer`；②仅 singer 先就绪 song 12s → 成功；③均 999s → `ok=False`、错误含 `Failed to locate radar song or singer elements`、无 `queue`、`finder.now==15`；④仅 song 999s → 明确 failed | 4/4 通过 | 4/4 失败（顺序 10s 超时、`finder.now==10`、12s 慢渲染误判失败） | **PASS** |

**判据未降低**：修复前对照全部失败（8/8 failed in 0.67s），候选全部通过（8/8 passed in 1.65s）。A1–A3 在真机上的真人序列（12:18/12:58、11:30、15:00）依赖真实用户进房/定时，本轮**未直接复现**，以独立探针 + 部署后真机日志冒烟替代并标注 PARTIAL，留待下一轮巡检真机日志复核。

**其它门禁**：
- 定向测试（PR 修改 5 文件 + 相关既有 5 文件）→ `373 passed in 41.95s`，EXIT=0（`evidence/pytest-targeted-candidate.txt`）。
- 全量 `uv run pytest -q` → `3311 passed in 292.52s (0:04:52)`，0 failed（`evidence/pytest-full-candidate.txt`）。
- 冒烟集合 9 文件（启动链路/事件运行时/timer 用例与 sink/命令路由/电台/抽屉/座检/推荐）→ `239 passed in 5.32s`，SMOKE_EXIT=0（`evidence/pytest-smoke-candidate.txt`）。
- `ruff check --select F,E9`（`--python 3.13 --isolated`）：改动 11 文件候选 3 条 = 修复前 3 条既有；全仓候选 162 = 修复前 162；无新增（`evidence/ruff.txt`）。
- PR CI：`Test pass 6m39s`（run 50253104731）；`MERGEABLE` / `MERGEABLE` / CLEAN（`evidence/pr-ci.txt`、`evidence/candidate-binding.txt`）。

---

## 2. 合并与自动 tag / release

- `gh` 活跃账号 `forchain`（与 `origin` = `https://github.com/forchain/UShareIPlay` 一致），开工已确认。
- `gh pr merge 597 --squash --delete-branch` → exit 0；`git fetch origin --prune` 显示 `4431bf1..cd8113a main -> origin/main`、`[deleted] -> origin/fix/run54-command-reliability`。
- 合并核对（16:16:06 CST）：
  - `gh pr view 597`：`state=MERGED`，`mergedAt=2026-12-18T08:14:14Z`，`mergeCommit=cd8113a50a2386f1becca41fcb23d5139da567da`；
  - `git rev-parse origin/main` = 本地 `main` = `cd8113a50a2386f1becca41fcb23d5139da567da`；
  - `git rev-list --count 4431bf1..cd8113a` = **1**（squash，单一提交）；
  - `git log --oneline -1 origin/main` = `cd8113a fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)`。
- 自动 tag / release（`.github/workflows/pr-tag-release.yml`）：
  - run `50254917535` `PR Tag & Release` completed success（19s，`2026-12-18T08:14:17Z`）；
  - `gh release list --limit 3`：`v0.347.3 - fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷  Latest  v0.347.3  2026-12-18T08:14:33Z`（上一版 `v0.346.2`）；
  - `git ls-remote --tags origin`：`v0.347.3` → `f26549659b4a2af7b9bf37fe8b8f4fbe9431f470`，`v0.347.3^{}` → `cd8113a50a2386f1becca41fcb23d5139da567da`。
- 未 force push、未直接 push 到 main（仅 PR squash 合并）、未 merge commit。

---

## 3. 部署过程（herdr machine `ushare-play-103`；只用 `pane list/read/run`）

面板：`w1:pA` = 只读脚本/拉代码/快照执行 shell（cwd 仓库根）；`w1:pB` = SharePlay 主服务面板（focused）；`w1:p1` = Appium（未注入，健康）；`w1:p9`/`w1:p5`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1` 未触碰。全程未用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录。

### 3.1 部署前快照（远端 `2026-12-18 16:14:43 CST`，`/tmp/run54_deploy_snap_pre.out`）

```text
=== TS ===
REMOTE 2026-12-18 16:14:43 CST
=== HEAD ===
38a22d7a7979d21d9351b60887fb558ee4b1041d
main
38a22d7a feat(ui): 自动接受上座与上麦邀请弹窗 (#596)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2913756 Fri Dec 18 00:34:18 2026 bash ./run.sh
2913777 Fri Dec 18 00:34:19 2026 uv run ushareiplay
2913780 Fri Dec 18 00:34:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
emulator-5554          device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== MAIN LOG ===
-rw-rw-r-- 1 tony tony 393443 2026-12-18 16:13:16 ... UShareIPlay.log
  4286 393443 ...
=== ROOM STATE ===
{"expected_party_id": null}
```

### 3.2 拉代码（`/tmp/run54_deploy_pull.sh` → `/tmp/run54_deploy_pull.out`）

- `git fetch origin`：`38a22d7a..cd8113a5 main -> origin/main`（同时取到新 tag `v0.347.3`）。
- `git merge --ff-only origin/main` → `Updating 38a22d7a..cd8113a5 Fast-forward`，`MERGE_EXIT=0`。
- `git rev-parse HEAD` = `cd8113a50a2386f1becca41fcb23d5139da567da`；`git log -1 --oneline` = `cd8113a5 fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)`。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未动）。

### 3.3 停旧三件套（`/tmp/run54_deploy_stop.sh` → `/tmp/run54_deploy_stop.out`）

- `kill -TERM 2913756 2913777 2913780`（SIGTERM，未用 `-9`），`KILL_EXIT=0`；等待后 `ps` 复查 `bash ./run.sh|uv run ushareiplay|bin/ushareiplay` 无残留；`w1:pB` 返回提示符。

### 3.4 起新服务（`w1:pB`）

- `pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"`。
- 输出：`[run.sh] 前置检查完成`、`Appium 服务健康 (http://192.168.8.103:4723/status)`、`config.local.yaml` 覆盖元素警告（原有配置，未改）。
- 新进程（快照 1）：`3149078`（Fri Dec 18 16:15:23 2026 `bash ./run.sh`）、`3149106`（16:15:24 `uv run ushareiplay`）、`3149110`（16:15:24 `.venv/bin/python3 .../bin/ushareiplay`）。
- Appium `2880692/2880695` 未变，未重启。

### 3.5 部署后快照 1（远端 `2026-12-18 16:15:54 CST`，`/tmp/run54_post_snap1.out`）

```text
=== TS ===
2026-12-18 16:15:54 CST
=== HEAD ===
cd8113a50a2386f1becca41fcb23d5139da567da
main
cd8113a5 fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3149078 Fri Dec 18 16:15:23 2026 bash ./run.sh
3149106 Fri Dec 18 16:15:24 2026 uv run ushareiplay
3149110 Fri Dec 18 16:15:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
emulator-5554          device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== LOG FILES (recent) ===
6830 B  2026-12-18 16:15:54  UShareIPlay.log
393443 B 2026-12-18 16:13:16 UShareIPlay_2026-12-18_16-13-16.log   (旧段归档)
=== MAIN LOG WC ===
89 6830 UShareIPlay.log
=== COUNT W / E / TRACEBACK / APPLICATION STOPPED / TOGGLE PAUSED ===
0 / 0 / 0 / 0 / 0
=== STARTUP MARKERS ===
1:  16:15:37 [D] AppHandler logger 设置完成: SoulHandler
5:  16:15:37 [D] AppHandler logger 设置完成: QQMusicHandler
65: 16:15:37 [I] Loaded 33 timers from database
66: 16:15:37 [I] Loaded 33 timers on startup
74: 16:15:38 [I] Room verified at startup: FM15321640
=== ROOM STATE ===
{"expected_party_id": null}
```

### 3.6 部署后中间快照（远端 `2026-12-18 16:20:48 CST`，`/tmp/run54_post_snap2.out`）

- 距快照 1 为 4m54s（<5 分钟，仅作中间复核）。HEAD `cd8113a5`（main）；`git status` 保持 ` M appium.sh` / `?? 200/260/300`；PIDs `3149078/3149106/3149110` 与 Appium `2880692/2880695` 未变；Appium HTTP 200 `ready:true`；adb 双 `device`。
- 主日志 145 行 / 11764 B（mtime 16:17:01，较快照 1 **+56 行 / +4934 B**）；W=0 / E=0 / Traceback=0 / `Application stopped`=0 / `toggle_paused`=0；启动标记同上（行 1/5/65/66/74）；尾行为 16:16:57–16:17:01 真人 `command:seat` 座检（`Found user 'Tate' at desk 3, left side`、`Found user 'Macaron' at desk 4, right side`、`Collapsed seat panel`）与 INFO 拒绝回执（`Failed to apply for seat, because User Macaron has no empty adjacent seat`），无 W/E。

### 3.7 部署后快照 3（远端 `2026-12-18 16:25:43 CST`，`/tmp/run54_post_snap3.out`；距快照 1 **9m49s ≥ 5 分钟**）

```text
=== TS ===
2026-12-18 16:25:43 CST
=== HEAD ===
cd8113a50a2386f1becca41fcb23d5139da567da
main
cd8113a5 fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3149078 Fri Dec 18 16:15:23 2026 bash ./run.sh
3149106 Fri Dec 18 16:15:24 2026 uv run ushareiplay
3149110 Fri Dec 18 16:15:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== MAIN LOG WC ===
147 12009 UShareIPlay.log (mtime 16:25:33)
=== COUNT W / E / TRACEBACK / APPLICATION STOPPED / TOGGLE PAUSED ===
0 / 0 / 0 / 0 / 0
=== STARTUP MARKERS ===
1: 16:15:37 AppHandler logger 设置完成: SoulHandler
5: 16:15:37 AppHandler logger 设置完成: QQMusicHandler
65: 16:15:37 Loaded 33 timers from database
66: 16:15:37 Loaded 33 timers on startup
74: 16:15:38 Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-18 16:17:00 [I]collapse:370 - Collapsed seat panel
12-18 16:17:01 [I]send_screen_message:63 - Silent command suppressed screen message: Failed to apply for seat, because User Macaron has no empty adjacent seat
12-18 16:21:11 [I]send_playing_message:123 - Hidden "Life Of The Party (Main Version) - Joe • Ain't Nothin' Like Me 2007-04-20"
12-18 16:25:33 [I]send_playing_message:123 - Hidden "爱德华时代 - 吴雨霏 • Keep Breathing EP 2009-10-16"
=== ROOM STATE ===
{"expected_party_id": null}
```

---

## 4. 真机冒烟结果

- 启动链路：`w1:pB` 启动输出 `[run.sh] 前置检查完成`；新日志 16:15:37 `load_keywords_from_config` 关键字系统初始化、`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`；16:15:38 `Room ID updated: None -> FM15321640`、`Room verified at startup: FM15321640`；16:15:39 起主监控循环、座位巡检正常。
- 面板/布局：座位面板日志 `Expanded seat panel`（16:15:42）、`Found user 'Macaron' at desk 4, right side`（16:16:59）、`Collapsed seat panel`（16:17:00）；日志中无座位/麦位面板布局报错、无 `No occupant for seat` 异常、无 W/E/Traceback。
- 部署后观察窗内新增日志（快照 1→中间快照→快照 3）：W=0 / E=0 / Traceback=0；无 `Application stopped`、无 `toggle_paused`；主日志持续推进（89 行 / 6830 B → 145 行 / 11764 B → 147 行 / 12009 B）。
- 因 Appium 全程健康，未重启 Appium；未出现 adb 不可用（双设备始终 `device`）。
- 未向机器人投递任何命令（含 `/admin`、`/end`、`/room`、`/timer stop` 均未触碰）。

---

## 5. 远端命令清单（本节点执行）

| 面板 | 命令 / 动作 | 结果 |
|---|---|---|
| w1:pA | `bash /tmp/run54_pre_snap.sh > /tmp/run54_deploy_snap_pre.out`（快照 16:14:43） | 成功 |
| w1:pA | `echo <b64> \| base64 -d > /tmp/run54_deploy_pull.sh && bash /tmp/run54_deploy_pull.sh > /tmp/run54_deploy_pull.out` | HEAD cd8113a5，ff-only 成功 |
| w1:pA | `echo <b64> \| base64 -d > /tmp/run54_deploy_stop.sh && bash /tmp/run54_deploy_stop.sh > /tmp/run54_deploy_stop.out` | SIGTERM 成功，无残留 |
| w1:pB | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh` | 新服务启动 16:15:37 |
| w1:pA | `echo <b64> \| base64 -d > /tmp/run54_post_snap.sh && bash /tmp/run54_post_snap.sh > /tmp/run54_post_snap1.out`（16:15:54） | W/E/TB=0，启动标记齐全 |
| w1:pA | `bash /tmp/run54_post_snap.sh > /tmp/run54_post_snap2.out`（16:20:48，中间） | 145 行 / 11764 B；W/E/TB=0 |
| w1:pA | `bash /tmp/run54_post_snap.sh > /tmp/run54_post_snap3.out`（16:25:43，距快照 1 9m49s） | 147 行 / 12009 B；W/E/TB=0；PIDs 未变 |
| w1:pA | `pane read` 读取上述输出、`pane status` 进程/日志状态 | 全程只读核对 |

未使用：`ssh`、`scp`、`rsync`、`session attach`、`pane focus`、`server stop`、直接登录；未覆盖巡检 `/tmp/run54_*` 既有分析产物（仅新增 deploy/post/pre 脚本与输出）。

---

## 6. 未验证项与风险

- **A1–A3 真实现场重放未做（PARTIAL）**：真人已是房管账号、预约座位用户进房与 15:00 雷达定时均无法在本节点自动化；以独立探针（候选 PASS / 修复前 FAIL）+ 部署后日志冒烟替代。下一轮巡检需按 §7.2 复核真实日志中三类旧失败是否消失。
- **15:00 `/radio radar` 定时**：本次部署 16:15 已过当日 15:00，下一次真实触发为明日 15:00（或用户手动 `/radio radar`），本轮日志未覆盖。
- **观察窗约 9m49s**（16:15:37 启动 → 16:25:43 快照 3）：仅验证启动与短期运行无 W/E/TB；长期稳定性、整点 timer 触发、真实用户命令流留待下一轮。
- **worktree 清理**：`run54-fix` worktree 由外部在 16:14 移除，本轮未执行 `orca worktree rm`；fix agent 终端 `term_4c98da6d…` 已由本节点 `orca terminal close` 关闭。
- 远端遗留物、dirty worktree（`M appium.sh`、`?? 200/260/300`）、N2 无守护、#596 邀请弹窗真机样本等按规范未处理，见 [run54-cleanup-report.md](./run54-cleanup-report.md)。
