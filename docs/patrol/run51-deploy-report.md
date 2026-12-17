# run51 部署报告（本轮未部署 — 无修复链 / 无合并提交；远端只读复核与并发 #596 部署后状态）

- 任务：`task_afc0db3cdb92`（dispatch `ctx_2e4d0d219c3d`；节点 `run51-accept`）。父任务/根巡检主控：`task_446ca7d83d57`（dispatch `ctx_d92be79b52ac`）。
- 上游事实：`run51-patrol` 判定**不进入修复链**（24h 窗口 n=8104、W=145 / E=59 / TB=2；增量窗口 n=1936、W=83 / E=18 / TB=1；无周期性 WARNING、无复现功能缺陷、无 open issue），见 [run51-patrol-report.md](./run51-patrol-report.md) §7.1。本轮无 `run51-fix` 节点、无代码变更、无 PR、无合并。
- 结论：**本轮巡检未部署**，未拉取远端代码，未停止/重启任何进程，未修改任何远端文件。**但复核发现远端状态相对巡检快照发生了两处变化**：① SharePlay 已于 00:34:18 被另一条 #596 部署链重启（进程 `2913756/2913777/2913780`，日志 `00:34:31` 起），原先 00:04:45 的外部 `!stop` 暂停随之清除；② 远端 HEAD 已由任务书预期 `e32ed2c`（#595）变为 `38a22d7a`（#596，`feat(ui): 自动接受上座与上麦邀请弹窗 (#596)`，提交时间 2026-12-18 00:33:27），与本地 main 的 PR #596 合并提交一致（本地验收/部署归档见 `docs/patrol/feat-auto-accept-invites-accept-report.md`、`docs/patrol/feat-auto-accept-invites-deploy-report.md` 及提交 `d1928af`）。该变化属 PR #596 验收/部署节点，不是本巡检节点的动作。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部远端动作只经 `herdr --machine ushare-play-103 pane list/read/run`。**未使用** `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
- 复核执行时间：第一次只读快照 `2026-12-18 00:49:43 CST`，第二次只读快照 `2026-12-18 00:55:01 CST`（间隔 **5m18s**，满足 ≥5 分钟）。另于 `00:49:44`–`00:52:58` 读取最终日志状态。

---

## 1. 未部署原因与判定

| 项 | 状态 | 依据 |
|---|---|---|
| 上游修复链判定 | **不进入修复链** | [run51-patrol-report.md](./run51-patrol-report.md) §7.1：无周期性重复 WARNING/ERROR；增量 W=83 / E=18 / TB=1 全为事件驱动（22:00 停机、22:57–23:09 Appium 240s 超时级联、23:10–23:14 切房/重建、23:16–23:23 主题限流/room 命令、23:56–23:58 #595 启动重建链）；24h TB=2 为既有/单次瞬态；无复现功能缺陷；无 open issue。 |
| `run51-fix` | **不存在（未启动）** | 上游报告无 run51-fix 报告/任务/分支；本轮无代码提交。 |
| 新代码提交 / PR / 合并 | **无（本巡检节点）** | 本节点未创建 PR、未合并、无 squash SHA；本地归档仅提交 `docs/patrol/run51-*.md`。 |
| 远端构建变化 | **有，但属并发 #596 部署链** | 远端 HEAD `e32ed2c` → `38a22d7a`（#596，提交时间 00:33:27）；SharePlay 进程 `2913756/2913777/2913780` 起于 00:34:18/19，日志 00:34:31 启动；与本地 `docs/patrol/feat-auto-accept-invites-deploy-report.md` 的 #596 部署一致。非本轮巡检部署。 |
| 远端服务状态 | **健康运行中** | 两次只读快照见 §3：HEAD 未再变；Appium 200/ready、adb 两台 `device`、SharePlay 三件套 PID 未变；主日志持续推进；当前日志 W=0 / E=0 / TB=0。 |
| issue 变更 | **无** | 巡检阶段（2026-12-18 00:26:06 CST）两个查询均 `[]`；本次复核 `gh issue list --repo forchain/UShareIPlay --state open --limit 20` 为空；未创建/修改/关闭任何 issue。 |

**因此本次未执行**：远端 `git fetch` / `git pull` / `git merge` / `git checkout`、`kill -TERM`、`bash ./run.sh`、`./appium.sh`；未向运行中服务投递任何命令；未触碰 `w1:p1` / `w1:pB`。严禁为了「有部署动作」而重启服务或拉取代码；以上均未执行。

---

## 2. 面板分工（`herdr --machine ushare-play-103 pane list` 实测，00:49 CST）

| 面板 | 标题 / 用途（实测） | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入（Appium 健康，不重启） |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 服务面板，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 未注入、未触碰 |
| `w1:p9` | 仓库 shell（只读快照执行处） | `/home/tony/github.com/forchain/UShareIPlay` | 注入只读快照脚本（2 次）并写入 `/tmp/run51_accept_snap*.out` |
| `w1:pA` | logs shell（只读展示/分析） | `/home/tony/github.com/forchain/logs` | 仅注入只读命令与 `python3 /tmp/run51_accept_inc.py`（只读扫描日志） |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 未触碰 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 未触碰 |

> 注：`w1:p9` 上一次 `git log -1` 未加 `--no-pager` 触发了 `less` 分页（显示 `(END)`），随即用 `pane send-keys w1:p9 q` 退出回到 shell 提示符，无副作用；后续命令均在提示符下执行。

---

## 3. 远端只读复核证据（`w1:p9` + `w1:pA`）

本段全部为只读命令（复用既有只读脚本 `/tmp/run43_snap.sh`，两次输出分别写入 `/tmp/run51_accept_snap1.out`、`/tmp/run51_accept_snap2b.out`；增量分析脚本 `/tmp/run51_accept_inc.py` 输出 `/tmp/run51_accept_inc.out` / `/tmp/run51_accept_inc2.out`），未改动远端仓库文件、日志或进程；未清理任何历史 `/tmp` 文件与日志。

### 3.1 快照 1（远端 `Fri Dec 18 12:49:43 AM CST 2026`）

```text
=== DATE ===
Fri Dec 18 12:49:43 AM CST 2026
=== HEAD ===
38a22d7a7979d21d9351b60887fb558ee4b1041d
main
38a22d7a feat(ui): 自动接受上座与上麦邀请弹窗 (#596)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
2880692 4183306 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 2880692 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2913756 4183315 Fri Dec 18 00:34:18 2026 bash ./run.sh
2913777 2913756 Fri Dec 18 00:34:19 2026 uv run ushareiplay
2913780 2913777 Fri Dec 18 00:34:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=11482 mtime=2026-12-18 00:47:46.747286434 +0800
=== MAIN LOG LEVEL COUNTS ===
D=28
I=103
W=0
E=0
C=0
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

### 3.2 快照 2（远端 `Fri Dec 18 12:55:01 AM CST 2026`，间隔 5m18s）

```text
=== DATE ===
Fri Dec 18 12:55:01 AM CST 2026
=== HEAD ===
38a22d7a7979d21d9351b60887fb558ee4b1041d
main
38a22d7a feat(ui): 自动接受上座与上麦邀请弹窗 (#596)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
2880692 4183306 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 2880692 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2913756 4183315 Fri Dec 18 00:34:18 2026 bash ./run.sh
2913777 2913756 Fri Dec 18 00:34:19 2026 uv run ushareiplay
2913780 2913777 Fri Dec 18 00:34:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=11872 mtime=2026-12-18 00:52:58.892818721 +0800
=== MAIN LOG LEVEL COUNTS ===
D=30
I=105
W=0
E=0
C=0
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

### 3.3 两次快照对比

| 项 | 快照 1（00:49:43） | 快照 2（00:55:01） | 结论 |
|---|---|---|---|
| 远端 HEAD | `38a22d7a7979d21d9351b60887fb558ee4b1041d` (#596) | 同左 | 未变（非任务书预期的 `e32ed2c`，见 §1/§3.7） |
| `git status --short` | ` M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同左 | 原样保留（未清理、未提交） |
| Appium | HTTP 200 / `ready:true`（build 2.13.1） | 同左 | 健康；进程 `2880692/2880695`（Dec 17 22:08:50）未变 |
| adb | 双设备 `device`（transport_id 1 / 35） | 同左 | 在线 |
| SharePlay 三件套 | `2913756`（00:34:18）/ `2913777`（00:34:19）/ `2913780`（00:34:19） | 同左 | 未再重启 |
| 主日志 size / mtime | 11482 B / 00:47:46 | 11872 B / 00:52:58 | **持续推进**（+390 B） |
| 主日志级别（当前文件） | D=28 / I=103 / W=0 / E=0 / C=0 / TB=0 | D=30 / I=105 / W=0 / E=0 / C=0 / TB=0 | 新增 +4 条（`00:49:44` `new_message_tip` D×2+I×1、`00:52:58` `send_playing_message` I×1）；**新增 W/E/TB = 0** |
| 当前段标记 | `Application stopped`=0、`toggle_paused`=0、`paused by !stop`=0、`logger 设置完成`=2、`开始主监控循环`=1 | 同左 | 无停机、无暂停 |

补充：`00:54:53` 之后 `tail` 曾读取到 `00:52:58` 最后一条 `send_playing_message`（Hidden "星風 - 中川砂仁 …"）；日志心跳正常（两次快照之间 5m18s 内推进 390 B）。

### 3.4 暂停已解除

- **当前日志 `UShareIPlay.log`**（`00:34:31` 起）标记：
  - `paused by`=**0**、`toggle_paused`=**0**、`administrative`=**0**、`Application stopped`=**0**、`Stopping event processing`=**0**。
  - 快照标记：`paused by !stop=0`、`toggle_paused=0`、`Application stopped=0`、`logger 设置完成=2`、`开始主监控循环=1`。
- **旧暂停标记已随日志轮转**：`UShareIPlay_2026-12-18_00-04-46.log`（47774 B，mtime `2026-12-18 00:04:46.063`，记录 532 条）末尾为：
  ```text
  12-18 00:04:45 [I]pause:60 - Timer manager paused
  12-18 00:04:45 [W]drain:167 - Command '/recommend off;/gift;/admin 1;/seat 3;糖糖，欢迎回家' cancelled by administrative !stop
  12-18 00:04:46 [I]_process_events_once:626 - Stopping event processing: runtime is paused by !stop
  ```
- **新实例启动（00:34:31 起）**：
  ```text
  12-18 00:34:31 [I]initialize_party:979 - 派对管理器已初始化，触发时间: 60分钟
  12-18 00:34:31 [I]_load_timers:203 - Loaded 33 timers from database
  12-18 00:34:31 [I]start:78 - Loaded 33 timers on startup
  12-18 00:34:31 [I]start:83 - Timer manager started
  12-18 00:34:32 [I]room_id:132 - Room ID updated: None -> FM16319751
  12-18 00:34:32 [I]verify_current_room:1095 - Room verified at startup: FM16319751
  12-18 00:34:32 [I]start_monitoring:330 - 开始主监控循环...
  ```
- **结论：当前实例无 paused 状态、无 `!stop` 残留**；旧暂停由 00:34:18 的 #596 重启清除。

### 3.5 房间语义（事实记录，非缺陷）

- 旧日志 `UShareIPlay_2026-12-18_00-04-46.log`：
  - `00:03:00 [I]invite_user:1123 - Target party FM16319751 is open. Restoring and closing current party...`
  - `00:03:05/06 end_party_ui` 退出房间并确认结束 → `00:03:06 [I]invite_user:1127 - Current party closed. Navigating to hall to enter target party FM16319751...`
  - `00:03:27 [I]expected_party_id:143 - Expected party ID updated: None -> FM16319751`
  - `00:03:27 [I]room_id:132 - Room ID updated: None -> FM16319751`
- 新实例重启后：`00:34:32 Room ID updated: None -> FM16319751` + `Room verified at startup: FM16319751`（`expected_party_id` 已持久化为 FM16319751，重启核对通过）。
- 当前在线用户（`00:35:22` `update_online_users`）：`Chainer, Joyer, Macaron, Outlier, 𝐎𝐫𝐞𝐨.！🍪`（5 人）；协调者另观测座位面板 8 号 `管理(Outlier)`、群主在座——**房主 Outlier 本人在此房间**。
- `00:35:23` 一条 `seat` 命令回执：`Failed to apply for seat, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用`（guest 模式）。
- **结论**：00:03:00 的 `invite_user` 目标是 FM16319751，机器人按邀请语义关闭**自有**派对 FM15321640，以 guest 身份进入 FM16319751；所以 00:34 重启后 `Room verified at startup: FM16319751` 是正常结果，并非错配漏判。**不要把机器人移出 FM16319751**。只记录事实：自有派对 FM15321640 当前关闭；机器人在他人房间以 guest 模式运行（群管理功能已禁用，仅支持点歌）；定时器/播放会在该房间发生。

### 3.6 增量复核（`00:04:46 → 00:55:01`，数据读至 `00:52:58`）

- 文件：`UShareIPlay_2026-12-18_00-04-46.log`（532 条，`23:56:55–00:04:46`）+ `UShareIPlay.log`（135 条，`00:34:31–00:52:58`）。
- 窗口 `>= 00:04:46` 共 **136 条**（旧文件 1 条 `00:04:46 paused by !stop` + 当前文件 135 条）：D=30 / I=106 / **W=0 / E=0 / C=0 / TB=0**。
- 无 W/E 记录、无 Traceback；无周期性 WARNING/ERROR。
- 标记：`Triggering timer`=**0**、`Loaded 33 timers`=**2**（from database + on startup，均 00:34:31）、`Timer manager started`=1、`_init_driver`=**0**、`Service unavailable`=**0**、`Application stopped`=**0**、`Room verified`=1、`Room ID updated`=1、`Playback started`=**0**（尚未到下一个整点触发；当前至 00:52 无 `Triggering timer`，无积压）。
- 相邻记录间隔 >300s：仅 **`1785s`（`00:04:46 → 00:34:31`）**，即 `!stop` 暂停 + #596 部署重启窗口（旧实例进程存活、`Application stopped=0`；新实例 00:34:31 启动），**不是崩溃停机**；之后无 >300s GAP。
- 当前 `chat.log` 656 B（12-18 00:51），`UShareIPlay.log` 11872 B / 00:52:58（快照 2 读数）。

### 3.7 远端 git 状态与 HEAD 变化

- `git status --short` 两次均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（**保持原样，未清理、未提交**）。
- `HEAD` = `38a22d7a7979d21d9351b60887fb558ee4b1041d`（`main`），`git log -1` = `38a22d7a feat(ui): 自动接受上座与上麦邀请弹窗 (#596)`，提交时间 `2026-12-18 00:33:27 +0800`。**与任务书预期的 `e32ed2c` 不同**：远端已经在 00:34 由 PR #596 验收/部署链升级到 #596（本地 main 同期包含 `38a22d7` 与 `d1928af` 归档提交；详见 `docs/patrol/feat-auto-accept-invites-deploy-report.md`）。本节点未对远端做任何 git 写操作。

---

## 4. 验收结论（情形 B：无验收对象）

- **无修复链、无候选提交、无 PR、无新构建由本巡检产生**：不生成 acceptance contract，不新建 `docs/acceptance/blackbox-acceptance/…` 目录，未执行冒烟测试或任何生产命令投递。
- **回归结论**：巡检阶段结论（#595/#594 无回退证据、无周期性 WARNING）维持；本次两次只读快照确认当前构建 `38a22d7a`（#596）运行健康——Appium 200/ready、adb 双设备、SharePlay PID 稳定、主日志推进、当前文件 W=0 / E=0 / TB=0、无暂停残留。无新 P0/P1/P2 运维事故（00:04:46–00:34:31 的 1785s 间隔为既有 `!stop` + 部署重启，非故障）。
- **当前房间状态**：机器人位于 FM16319751（邀请语义正常结果，房主 Outlier 在座），不属缺陷、不迁移房间。

---

## 5. issue 闭环复核（只读）

- 复核：巡检阶段 2026-12-18 00:26:06 CST 两次查询均 `[]`；本次 `gh issue list --repo forchain/UShareIPlay --state open --limit 20` 为空（0 条）。
- **本轮纳入开发计划的 issue：无；关闭的 issue：无；未创建/修改任何 issue。** 本轮无修复链、无 PR，因此无 issue 可挂/可关。

---

## 6. 未发生事项（情形 B）

- 未在远端 `w1:p9` 执行 `git fetch` / `git pull` / `git merge` / `git checkout`，未拉取远端代码。
- 未执行 `kill -TERM`，未停止任何 SharePlay 进程；未在 `w1:pB` 启动新构建，未在 `w1:p1` 执行 `./appium.sh`。
- 未向运行中的服务投递任何机器人命令（未用 `/` 也未用 `:`）。
- 未修改任何远端仓库文件、日志、配置或进程。
- 未创建 PR、未合并、未部署、未新建/关闭/修改 issue。
- 未移动机器人离开 FM16319751，未关闭/清理远端 `appium.sh`、`200`、`260`、`300` 或历史日志/临时文件。

---

## 7. 下一轮关注点（含本轮遗留）

1. **自有派对与 guest 房间**：自有派对 FM15321640 已于 00:03:06 被机器人按 `invite_user` 语义主动关闭；机器人当前在他人房间 FM16319751 以 **guest 模式**运行（`群管理功能已禁用`，仅支持点歌；`seat` 等管理命令会被拒绝）。定时器与播放会在该房间触发；需关注 01:00 及后续整点 timer 在该房间的行为。不要擅自把机器人移出该房间（房主 Outlier 在座，邀请流程既定结果）。
2. **`!stop` 遗留**：00:04:45 的外部控制台 `!stop` 暂停已由 00:34:18 的 #596 部署重启清除（当前日志 `paused by !stop=0`、`toggle_paused=0`）；但 00:04:45 注入 `!stop` 的操作者仍未知，建议后续留意是否再次出现。
3. **远端版本变化**：远端已由 `e32ed2c`（#595）升级为 `38a22d7a`（#596，自动接受上座/上麦邀请弹窗）；后续巡检以 `38a22d7a` +#596 为基线。远端 ` M appium.sh` 与 `?? 200/260/300` 仍未清理、未提交。
4. **设备/Appium 稳定性**：继续关注 Note9 adb `getprop` 60s 超时、Appium connection refused、240s UIA2 proxy 超时（22:00、22:57）是否复发；N2 无守护风险仍在；`broadcaster.py:60` NoneType Traceback 是否重复。
5. **既有待验证项**：P4/AC-PROD 第 2 整点样本、真机 `/timer stop → 长间隔 → timer`、#589/#592 脚本化真机 AC-E2E、`logs/160` 等遗留文件（未动）、旧 chat 排除口径。
