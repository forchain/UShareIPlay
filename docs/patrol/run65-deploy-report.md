# run65 部署报告（验收 GO → squash 合并 894e6185 → herdr 部署 → 部署后复核）

- Run id：`run_a2386d67abe5`；轮次：run65（2026-12-20 CST）。
- 本节点：部署 worker，task `task_477ec589afe0` / dispatch `ctx_97e0d9ffd127`。
- 上游验收：[run65-accept-report.md](./run65-accept-report.md) —— 总判定 **PASS-with-DEFER（PASS；passed 15 / failed 0 / deferred 3）**，建议 **GO（条件性）** 合并 + 部署后复核。
  - deferred 项：`AC-LIVE`（真机修复路径未演练）、`AC-CONTENTION`（争用因果未证实）、`AC-PROD`（部署后运行态复核，即本报告）。
- 被测 PR：**#606** `fix(runtime): run65 修复驱动恢复链派发与请求超时上界`（head `67b1b4c8f9657567dd00980d1f4080a150322fa4`，2 个提交，squash 合并）。
- 合并结果：squash 单提交 **`894e6185d788f8c0967fbf1bd41abfb31e9ff707`**，自动 tag **`v0.353.2`**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`；新 events run `artifacts/20261220-220429-da1c68d2/`。
- 参考：[run63-deploy-report.md](./run63-deploy-report.md)、[run65-fix-report.md](./run65-fix-report.md)、[run65-handoff.md](./run65-handoff.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 前置闸门 | 验收总判定 **PASS-with-DEFER（PASS）** + 编排者条件性 GO；PR #606 `MERGED`/CI `Test pass 5m20s`，`closingIssuesReferences=[]`（无关联 issue） |
| squash 合并 | `gh` 切 `forchain` → `gh pr merge 606 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）"` → **MERGED** `2026-12-20T13:59:19Z`（21:59:19 CST）；合并后切回 `OutlierChainer` |
| 合并核对 | `1a61c63..origin/main` 仅 **1** 个提交 `894e6185`；`git diff --stat 67b1b4c origin/main` 为空（PR head 树 = 合并树）；`origin/main` = `git ls-remote origin refs/heads/main` = PR `mergeCommit` = `894e6185d788f8c0967fbf1bd41abfb31e9ff707`；远端分支 `fix/run65-recovery-dispatch-and-timeout-bound` 已删除 |
| 自动 tag | **`v0.353.2`** → `894e6185`（CI 自动打；`git ls-remote --tags origin 'v0.353*'` 确认 `v0.353.2^{} = 894e6185…`） |
| issue 关闭 | 无关联 issue（PR 正文无 `Closes`，`closingIssuesReferences=[]`）→ **无需关闭/未手动关闭** |
| 部署前快照（22:02:11–12 CST） | HEAD `c0b9bfb6` / tag `v0.352.4`；SharePlay 旧 PIDs `3752640/3752661/3752664`（11:47:05–06 起）；Appium `2880692/2880695`（Dec 17 22:08:50 起）200/ready v2.13.1；adb 双设备；主日志 3030 行 / 274607 B / mtime 22:02:02（W=26 E=1 TB=0，均历史已知）；events 53043（INFO 53042 / WARNING 1 历史 `20:18:16`）；`room_state.json` sha256 `71a68c…` |
| 远端拉取（22:03:20 CST） | `git fetch origin` + `git pull --ff-only origin main`：`PULL_RC=0`；`c0b9bfb6 → 894e6185`；`TAG_POINTS_AT=v0.353.2`；`M appium.sh`、`?? 200/260/300` 保持原样；Appium 200；adb 双设备 |
| 停旧 / 起新 | 旧三件套 `3752640/3752661/3752664` 于 22:03:48–50 逐一 `kill -TERM`（rc=0，无 `-9`）→ `REMAINING=[]`；服务面板 `w1:pB` 执行 `bash ./run.sh` 起新服务 **`3905043`**（22:04:24）/ **`3905078`**（22:04:26）/ **`3905081`**（22:04:26） |
| Appium | 预检与部署后全程 PIDs `2880692/2880695` 未变、HTTP 200/`ready:true` v2.13.1 → **未重启、未执行 `./appium.sh`** |
| 部署后快照 1（22:05:40 CST） | HEAD `894e6185` / tag `v0.353.2`；新三件套 PIDs；Appium 200/ready（原 PID）；adb 双设备；主日志新段 79 行 / 6006 B（W=0 E=0 TB=0）；启动标记 `logger 设置完成=2`、`Application stopped=0`；status.json 尚未生成、events 3 条 INFO（启动瞬态） |
| 部署后快照 2（22:07:18 CST，+98s） | HEAD/tag/PIDs/Appium/adb 同；主日志 118 行 / 9542 B（W=0 E=0 TB=0）；status `InChatReady` + 双锚点 + `ui_lock=unlocked` + `party_id` 一致；`queue_size=1`（真实用户 `/seat 3` 处理中瞬态）；events 10 条全 INFO、`state.ready=1` |
| 部署后快照 3（22:08:49–50 CST，+91s） | HEAD `894e6185` / tag `v0.353.2`；PIDs 未变；Appium 200/ready；adb 双设备；主日志 131 行 / 10741 B（W=0 E=0 TB=0、`Application stopped=0`、`logger 设置完成=2`）；`ui_lock` 3/3 平衡（`end_held=0`）；status `InChatReady` + `[message_content, input_box_entry]` + `ui_lock=unlocked` + `queue_size=0` + `party_id_current=party_id_target=FM15321640`；events 106 条全 INFO、`state.ready=32`（last 22:08:49，gap max 25s / >300s=0） |
| 真机修复路径 | **未验证 / DEFER**：部署后窗口内 `driver.request_timeout` / `driver.reinit.*` / `recovery.*` 全 0（无真实触发样本），不宣称已真机验证；留待下一轮巡检首个真实样本复核 |

---

## 1. 合并（squash 单提交）

### 1.1 合并前核对

- 验收报告 §0/§4：总判定 **PASS-with-DEFER（PASS）**、passed 15 / failed 0 / deferred 3，明确「GO（条件性）：可 squash 合并并部署」。
- PR #606：`state=OPEN`、`mergeable=MERGEABLE`、head `67b1b4c8f9657567dd00980d1f4080a150322fa4`，2 个提交（`ffd48a3` 代码 + `67b1b4c` 报告）；CI `Test pass 5m20s`（run `50632201555`，job `156233324854`）。
- PR 无 `Closes` 行，`closingIssuesReferences=[]`；本轮纳入开发计划 issue 清单为空 ⇒ 无 issue 可关闭。

### 1.2 账号切换与合并

- `origin` = `https://github.com/forchain/UShareIPlay` → `forchain`。
- `gh auth switch -h github.com -u forchain`（成功）。
- 执行：`gh pr merge 606 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）"`（rc=0）。
- 合并后切回：`gh auth switch -h github.com -u OutlierChainer`（`gh auth status` 确认 active = `OutlierChainer`）。

### 1.3 合并后核对（squash 单提交证据）

- `git fetch origin --prune`：`1a61c63..894e618  main -> origin/main`；`- [deleted] origin/fix/run65-recovery-dispatch-and-timeout-bound`。
- `gh pr view 606 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit`：`state=MERGED`、`mergedAt=2026-12-20T13:59:19Z`（21:59:19 CST）、`mergeCommit.oid=894e6185d788f8c0967fbf1bd41abfb31e9ff707`。
- `git rev-list --count 1a61c63..origin/main` = **1**（2 个 PR 提交压成 1 个）。
- `git log --oneline -1 origin/main` = `894e6185 fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）`。
- `git diff --stat 67b1b4c origin/main` 为空（PR head 树与 squash 合并树一致）。
- `git ls-remote origin refs/heads/main` = `894e6185d788f8c0967fbf1bd41abfb31e9ff707`。
- 远端分支 `fix/run65-recovery-dispatch-and-timeout-bound` 已删除（`git ls-remote --heads origin …` 无输出）。
- 自动 tag：`git ls-remote --tags origin 'v0.353*'` → `v0.353.2 = 894e6185d788f8c0967fbf1bd41abfb31e9ff707`（`^{}` peel 一致），且远端 `git tag --points-at HEAD` = `v0.353.2`。

### 1.4 issue 关闭

- `gh pr view 606 --json closingIssuesReferences` = `[]`；PR 正文无 `Closes` 行。
- **本轮无关联 issue**，未调用 `gh issue close`。

---

## 2. 部署过程（herdr machine `ushare-play-103`；仅 `pane list/read/run/wait-output`）

面板实时识别（`herdr --machine ushare-play-103 pane list`，注入前每次复核 `terminal_title` + `cwd`）：

- `w1:p1` 标题 `./appium.sh`、cwd 仓库（Appium 面板，未触碰）
- `w1:pB` 标题 `bash ./run.sh` → 停止旧服务后变为普通 shell 提示符（服务面板，唯一 `bash ./run.sh` 启动目标；仅通过 `pane run w1:pB "bash ./run.sh"` 注入）
- `w1:pA` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（仓库 shell，唯一脚本注入目标）
- `w1:p9` 仓库 shell（未触碰）、`w1:p5`/`w1:pC` logs、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` sqlite_web、`w2:p1` ChainerTrader

纪律：全程未用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"` 启动服务）；未修改远端源码/配置；遗留物 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 保持原样；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`；未投递任何机器人命令。

脚本均 base64 上传 `/tmp/run65_deploy_snap.sh`（7831 B）、`/tmp/run65_deploy_pull.sh`（745 B）、`/tmp/run65_deploy_stop.sh`（928 B），输出落 `/tmp/run65_deploy_{pre,pull,stop,post1,post2,post3}.out` 后分块回读。

### 2.1 部署前快照（远端 22:02:11–12 CST）

- HEAD `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`（main，tag `v0.352.4`）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`git worktree list` 仅主工作区。
- SharePlay 旧进程：`3752640`（bash ./run.sh，11:47:05）、`3752661`（uv run ushareiplay，11:47:06）、`3752664`（python …/bin/ushareiplay，11:47:06）；uiautomator2 adb PID `3880791`（20:22:19）。
- Appium：PIDs `2880692`（`/bin/bash ./appium.sh`，Dec 17 22:08:50）/ `2880695`（node appium，Dec 17 22:08:50）；`/status` HTTP 200 `{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}`。
- adb：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。
- 主日志 `../logs/UShareIPlay.log`：3030 行 / 274607 B / mtime 22:02:02；分级 `D=1341 I=1506 NONE=106 W=26 C=50 E=1`；`Traceback=0`；`Application stopped=0`、`logger 设置完成=2`、`Timer manager started=1/stopped=1`、`toggle_paused=0`、`paused by !stop=0`；W/E 共 27 条全为历史已知事件驱动项。
- 锁：`ui_lock` acquired=184 / released=183 / end_held=1（快照瞬间 `seat_expansion` 进行中，over=0 under=0）、`chat_backfill` 51/51、`LOCK_WE=22`、`LOCK_C=45`、`TB_IN_LOCK=0`。
- 旧 events `artifacts/20261220-114709-6ce7c764/`：total 53043（INFO 53042 / WARNING 1，唯一 WARNING 为已知 `2026-12-20T20:18:16 driver.request_timeout` `get_page_source/op=read/elapsed_s=127.316`）；`state.ready=17587`（last 22:01:37）、`state.snapshot=17611`；`state.ready` gap max 391s（历史 20:16:08→20:22:39，`>300s=1`；`>90s=7`、`>30s=33`）；`driver.reinit.start/ok/error=1/1/0`、`driver.request_timeout=1`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`（均旧构建历史）；`command.received/dispatch/result=36/36/36`（29 ok / 7 业务拒绝，全 INFO）；`queue.drain=23/23`；`message.dispatch.screen=36`（34 true / 2 false 已知 P2-C）；`message.dispatch.suppressed=60`；`automation.post_party_create.signal=17587`、`fired=0`。
- `status.json`（ts 22:01:37）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`、`foreground_app=Soul`、`qqmusic_ui_state=Unknown`。
- `data/room_state.json`：27 B，mtime 12-20 10:23:36，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，内容 `{"expected_party_id": null}`。
- `chat.log`：583 行 / 45971 B / mtime 22:01:15；`config.yaml:719 http_timeout: 90`。

### 2.2 拉取新构建（远端 22:03:20 CST）

- `git fetch origin` + `git pull --ff-only origin main`：`PULL_RC=0`；`HEAD_AFTER=894e6185d788f8c0967fbf1bd41abfb31e9ff707`；`TAG_POINTS_AT=v0.353.2`。
- `git log --oneline -3` 首行 `894e6185 fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）`。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未 reset/checkout/stash/clean）。
- 拉取后 Appium HTTP 200 `ready:true`；adb 双设备在线。

### 2.3 停止旧 SharePlay 服务（远端 22:03:48–50 CST）

- `TARGET_PIDS=3752640 / 3752661 / 3752664`，逐一 `kill -TERM`（rc=0，无 `-9`）。
- 轮询确认 `REMAINING=[]`、`PS CHECK: NONE`。
- 停止后 Appium 仍 HTTP 200 `ready:true`（PIDs 未变）。

### 2.4 启动新构建（服务面板 `w1:pB`）

- `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`（`w1:pB` 在旧进程终止后为仓库 cwd 的普通 shell 提示符，注入前面板列表复核）。
- 新进程（`ps`，快照 1–3 确认 PIDs 稳定）：
  - `3905043`（bash ./run.sh，22:04:24）
  - `3905078`（uv run ushareiplay，22:04:26）
  - `3905081`（python3 …/bin/ushareiplay，22:04:26）
  - uiautomator2 adb 子进程 `3905153`（22:04:36）
- 新 events run：`artifacts/20261220-220429-da1c68d2/`（`app.start`、`driver.init.start/ok`，22:04 起）。

### 2.5 部署后快照 1–3（间隔 ≥1 分钟：快照 1→2 = 98s、2→3 = 91s）

| 项 | 部署前（22:02:12） | 快照 1（22:05:40） | 快照 2（22:07:18） | 快照 3（22:08:49） |
|---|---|---|---|---|
| HEAD / 分支 | `c0b9bfb6` / main | `894e6185` / main | 同 | 同 |
| tag | `v0.352.4` | `v0.353.2` | `v0.353.2` | `v0.353.2` |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同（未动） | 同（未动） | 同（未动） |
| SharePlay PIDs / 启动 | `3752640/3752661/3752664` @ 11:47:05–06 | `3905043/3905078/3905081` @ 22:04:24–26 | 同 | 同 |
| uiautomator2 adb PID | `3880791` @ 20:22:19 | `3905153` @ 22:04:36 | 同 | 同 |
| Appium PIDs / 状态 | `2880692/2880695`，200/ready v2.13.1 | 同（未变），200/ready | 同，200/ready | 同，200/ready |
| adb | 双设备 `device` | 双设备 `device` | 双设备 `device` | 双设备 `device` |
| 主日志行 / 字节 / mtime | 3030 / 274607 / 22:02:02 | 79 / 6006 / 22:05:03 | 118 / 9542 / 22:07:13 | 131 / 10741 / 22:07:39 |
| 主日志分级 | D1341 I1506 NONE106 **W26 E1 C50** | D7 I72 NONE0 **W0 E0** | D23 I92 NONE3 **W0 E0** | D25 I100 NONE6 **W0 E0** |
| 主日志 Traceback | 0 | 0 | 0 | 0 |
| `Application stopped` | 0 | 0 | 0 | 0 |
| `logger 设置完成` | 2 | 2 | 2 | 2 |
| `Timer manager started/stopped` | 1 / 1 | 1 / 0 | 1 / 0 | 1 / 0 |
| `ui_lock` | acq184 / rel183 / held1（over0 under0） | acq1 / rel0 / held1（启动扫描） | acq3 / rel2 / held1（command:seat 进行中） | **acq3 / rel3 / held0**（over0 under0） |
| `chat_backfill` | 51 / 51 | 0 / 0 | 0 / 0 | 0 / 0 |
| `LOCK_WE` / `LOCK_C` / `TB_IN_LOCK` | 22 / 45 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `status.json` | ts 22:01:37 `InChatReady`、双锚点、unlocked、queue 0、FM15321640×2、timers false | **未生成**（启动瞬态） | ts 22:07:11 `InChatReady`、双锚点、unlocked、**queue 1**、FM15321640×2、timers true | ts 22:08:49 `InChatReady`、双锚点、unlocked、**queue 0**、FM15321640×2、timers true |
| events run | `20261220-114709-6ce7c764`（旧构建） | `20261220-220429-da1c68d2`（新构建） | 同 | 同 |
| events total / 级别 | 53043（INFO 53042 / WARNING 1） | 3（全 INFO） | 10（全 INFO） | **106（全 INFO）** |
| events `state.ready` | 17587（last 22:01:37） | 0（尚未开始） | 1（last 22:07:11） | **32（last 22:08:49）** |
| `state.ready` gap | max 391s（历史 >300s=1） | — | — | **max 25s，>30=0 / >90=0 / >300=0** |
| `state.snapshot` 锚点 | 双锚点 17587 + 瞬态 24 | 0 | 1 双锚点 | **32 全双锚点** |
| reinit / timeout / recovery | 历史 1 次 `20:18:16` 超时样本 | 0 / 0 / 0 | 0 / 0 / 0 | **0 / 0 / 0** |
| `chat.log` | 583 行 / 45971 B / 22:01:15 | 589 行 / 46533 B / 22:03:04 | 6 行 / 562 B / 22:06:51 | 6 行 / 562 B / 22:06:51 |
| `room_state.json` | 27 B / sha256 `71a68c…` / 10:23:36 | 同 | 同 | 同 |

### 2.6 部署后快照 3 细项（满足验收契约基础项）

- 新 HEAD `894e6185…` = tag `v0.353.2`；新 SharePlay PIDs 未变（3905043/3905078/3905081）；Appium 原 PIDs `2880692/2880695` 未变且 200/ready v2.13.1；adb 双设备 `device`。
- 主日志新段 79→118→131 行（6006→9542→10741 B）；三次快照 **W=0 / E=0 / Traceback=0**；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=0`、`paused by !stop=0`。
- `status.json`（ts 22:08:49）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`pipeline.queue_size=0`、`party_id_current=party_id_target=FM15321640`、`foreground_app=Soul`。
- events 106 条 **全 INFO**（non-INFO=0）：`app.start=1`、`driver.init.start/ok=1/1`、`state.ready=32`、`state.snapshot=32`（全部双锚点）、`driver.request_timeout=0`、`driver.reinit.start/ok/error=0/0/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=0/0/0/0/0`、`command.received/dispatch/result=1/1/1`、`command.retry=0`、`queue.drain.start/end=1/1`、`message.dispatch.screen=0`、`message.dispatch.suppressed=2`、`automation.post_party_create.signal=32`、`fired=0`。
- 真实用户链路：22:07:12–35 一条真实用户命令 `/seat 3`（`不约儿童~𝓨o🐏🐏`）被接收并执行，`command.result` `success:false`（业务拒绝 `User Macaron has no empty adjacent seat`，INFO），锁释放 3/3 平衡、`queue.drain` 1/1；22:07:39 `send_playing_message` 正常广播播放信息（主日志唯一相关签名=1，I 级）。
- `room_state.json` 27 B / sha256 `71a68c…` / mtime 10:23:36 未变；`config.yaml:719 http_timeout: 90` 未改。

---

## 3. 远端执行的命令清单

所有动作均经 `herdr --machine ushare-play-103 pane list/read/run/wait-output` 完成：

1. `herdr --machine ushare-play-103 pane list`（注入前多次复核面板 title + cwd）
2. base64 上传脚本到 `w1:pA`：
   - `echo '<b64>' | base64 -d > /tmp/run65_deploy_snap.sh`（7831 B）
   - `echo '<b64>' | base64 -d > /tmp/run65_deploy_pull.sh`（745 B）
   - `echo '<b64>' | base64 -d > /tmp/run65_deploy_stop.sh`（928 B）
3. `w1:pA`：`bash /tmp/run65_deploy_snap.sh > /tmp/run65_deploy_pre.out 2>&1`（部署前快照）
4. `w1:pA`：`bash /tmp/run65_deploy_pull.sh > /tmp/run65_deploy_pull.out 2>&1`（`git fetch origin` + `git pull --ff-only origin main` + 状态/Appium/adb 核对）
5. `w1:pA`：`bash /tmp/run65_deploy_stop.sh > /tmp/run65_deploy_stop.out 2>&1`（匹配三件套 → `kill -TERM` → 轮询确认）
6. `w1:pB`：`bash ./run.sh`（启动新构建）
7. `w1:pA`：`bash /tmp/run65_deploy_snap.sh > /tmp/run65_deploy_post{1,2,3}.out 2>&1`（部署后三次快照）
8. `w1:pA`：`cat /tmp/run65_deploy_{pre,pull,stop,post1,post2,post3}.out` 分块回读

本地合并命令：`gh pr merge 606 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）"`；核对命令：`git fetch origin --prune`、`git rev-list --count 1a61c63..origin/main`、`git diff --stat 67b1b4c origin/main`、`git ls-remote --tags origin 'v0.353*'`、`gh pr view 606 --json state,mergedAt,mergeCommit,closingIssuesReferences`。

说明：远端脚本仅做只读快照 / `git fetch`+`git pull --ff-only` / `kill -TERM`；未用 `ssh`/`scp`/`rsync`、`herdr session attach`、`herdr pane focus`、`herdr server stop`；未改远端源码/配置/遗留物；未向机器人投递命令；未启动子 agent。

---

## 4. 异常、瞬态与未验证项

1. **部署后启动瞬态（已自愈）**：
   - 快照 1（启动后约 76s）：`status.json` 尚未生成、events 仅 3 条启动事件、`ui_lock` 1/0（启动 `seat_expansion` 扫描进行中）；主日志新段 79 行。
   - 快照 2：`status.json` `queue_size=1`、`ui_lock` 3/2（真实用户 `/seat 3` 命令处理中）；events 10 条；`state.ready=1`。
   - 快照 3：全部收敛——`queue_size=0`、`ui_lock=unlocked`、`ui_lock` 3/3 平衡、双锚点、`InChatReady`、events 106 全 INFO、`state.ready=32`（max gap 25s）。
2. **Timer 运行态变化（记录/待编排者关注）**：部署前 `timers_running=false`（操作者 13:41:54 `/timer stop` 所致，已知运营态）；重启后重新加载 timer，快照 2–3 `timers_running=true`（`Timer manager started=1`，主日志 `Loaded ... timers`）。本节点未代发 `/timer start` 或 `/timer stop`；如不希望 23:00 触发，需操作者自行决定。属重启默认行为，非故障/不计 FAIL。
3. **主日志与 chat.log 段切换**：重启后主日志为新段（79→131 行，旧基线段 3030 行已被新段覆盖/截断，与 run63 部署一致）；`chat.log` 快照 2 起为新文件 6 行 / 562 B。历史证据以部署前快照为准。
4. **真机修复路径仍未验证（DEFER / AC-LIVE）**：部署后 106 条 events 中 `driver.request_timeout` / `driver.reinit.*` / `recovery.*` 全 0，缺陷难复现，无真实触发样本；不得写「真机已修复/已彻底验证」。下一轮巡检/复核按首个真实 `driver.request_timeout` 样本核对 `dispatch_s` 有界、`blocked_s ≤ 90`、`state.ready` gap <300s、无 `recovery.failed`/Traceback。
5. **既有残余风险（沿修复/验收报告，未在本轮扩大范围）**：设备/ADB 持续不可用导致多 attempt 仍可能 gap>300s；`write_status`/stdlib logging 同步 I/O；异步事件落盘毫秒级延迟；巡检脚本争用因果未证实（AC-CONTENTION）。
6. **业务拒绝样本**：部署后唯一真实用户命令 `/seat 3` 因 `User Macaron has no empty adjacent seat` 业务拒绝（`success=false`，level INFO，无 W/E），属正常业务分支，不影响服务健康；本节点未投递任何机器人命令。
7. **遗留物**：远端 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`、`config.local.yaml`、`data/room_state.json` 保持原样（快照 1–3 一致）；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`；本轮远端新增 `/tmp/run65_deploy_*.sh` 与 `.out`。
8. **报告状态**：本报告写入 `run65-fix` worktree 的 `docs/patrol/run65-deploy-report.md`，**未 `git add`/`commit`/`push`**（按任务书交由收尾节点统一归档）。

---

## 5. 交付与下一轮关注点

- 合并：PR #606 → squash `894e6185`（tag `v0.353.2`）已在 main；PR 分支已删除；无 issue 需关闭。
- 部署：远端 `ushare-play-103` 已拉取 `894e6185` 并重启 SharePlay（新 PIDs `3905043/3905078/3905081`）；Appium 未重启；部署后 3 次快照基础状态全绿。
- 下一轮巡检关注：
  1. 首个真实 `driver.request_timeout` / reinit 样本的 `recovery.reinitialized` ctx（`dispatch_s`、`blocked_s`、`elapsed_s`）与 `state.ready` gap；
  2. `Timers` 运行态（`timers_running=true` 由重启恢复；操作者 13:41:54 的 `/timer stop` 意图是否延续）；
  3. 远端遗留物与 `room_state.json` 保持不变；部署后新 run `20261220-220429-da1c68d2` 的 W/E/Traceback 持续观察。
