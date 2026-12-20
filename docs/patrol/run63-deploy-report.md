# run63 部署报告（验收 PASS-with-DEFER → squash 合并 c0b9bfb → herdr 部署 → 部署后复核）

- Run id：`run_a0ff92a9d953`；轮次：run63（2026-12-20 CST）。
- 本节点：部署 worker，task `task_735cb906127b` / dispatch `ctx_7f6f7543c3c7`。
- 上游巡检：`run63-patrol`，判定 **A（进入修复链）**；报告 [run63-health-report.md](./run63-health-report.md)、[run63-patrol-report.md](./run63-patrol-report.md)。
- 上游修复：PR **#605** `fix(runtime): run63 巡检必修项修复（驱动恢复链有界化、播放信息 None 保护、Appium 诊断分支）`（分支 `fix/run63-patrol-recovery`，PR head `1a08c4d0489f1ef6af97d18e568022e84f922665`，共 4 个提交），修复报告 [run63-fix-report.md](./run63-fix-report.md)。
- 验收结论：[run63-accept-report.md](./run63-accept-report.md) —— **总判定 passed（PASS-with-DEFER；pass 21 / fail 0 / deferred 2）**，**可以进入 squash 合并 + 部署**。
  - deferred 项：`AC-E2E`（真机现场触发：真实外部 ADB 60s 超时、长时滚动、邀请/上麦/发言/音乐、P2-A~F 现场样本）与 `AC-PROD`（部署后运行态复核，即本报告）。
- 被测/部署构建：PR #605 head `1a08c4d0` → squash 单提交 **`c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`**（自动 tag **`v0.352.4`**）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`。
- 参考结构：[run61-deploy-report.md](./run61-deploy-report.md)、[run62-deploy-report.md](./run62-deploy-report.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 合并前检查 | 验收 passed（PASS-with-DEFER，fail 0）；PR #605 `mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、CI `Test pass 6m42s`（run `50576682567`）；PR head `1a08c4d0` 已在远端分支 |
| PR 合并 | `gh` 切到 `forchain` → `gh pr merge 605 --squash`（无 `--delete-branch`，保留远端分支）→ **MERGED** `2026-12-20T03:46:01Z`（11:46:01 CST）；合并后切回 `OutlierChainer` 并 `gh api user` 复核 |
| squash 单提交 | PR 原有 **4 个提交** → `efc015e..origin/main` 仅 **1 个提交** `c0b9bfb`（`fix(runtime): run63 巡检必修项修复（驱动恢复链有界化、播放信息 None 保护、Appium 诊断分支） (#605)`）；PR head 树与合并树 `git diff --stat` 为空 |
| 三处 SHA 一致性 | PR merge commit = `origin/main` = 本地 `main` = `git ls-remote origin refs/heads/main` = **`c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`** |
| 自动 tag | **`v0.352.4`** → `c0b9bfb`（`git tag --points-at HEAD` 远端确认） |
| issue 自动关闭 | #602/#603/#604 已由 GitHub 自动关闭（`CLOSED` @ 03:46:02–03Z），未手动关闭 |
| 部署前快照（11:46:30 CST） | HEAD `a9b5efe`（v0.351.2）；SharePlay 旧 PIDs `3610524/3610552/3610555`（01:40:54–55 起）；Appium PIDs `2880692/2880695`，200/ready v2.13.1；adb 双设备；主日志 3507 行/315103 B/mtime 11:46:02；旧 events run `20261220-014056-7a6c10db` total 54512（INFO 54498 / WARNING 6 / ERROR 8，均为部署前 10:17–10:23 旧构建事件）；`room_state.json` 27 B sha256 `71a68c27…` |
| 远端拉取（11:46:46 CST） | `git fetch origin` + `git pull --ff-only origin main`：`PULL_RC=0`，`a9b5efe → c0b9bfb`；`M appium.sh`、`?? 200/260/300` 保持原样未动；Appium 200；adb 双设备 |
| Appium | 预检与部署后全程 PIDs `2880692/2880695`（Dec 17 22:08:50 起）未变、HTTP 200/`ready:true` v2.13.1 → **未重启、未执行 `./appium.sh`** |
| 停旧 / 起新 | 旧三件套 `3610524/3610552/3610555` 于 11:46:53–54 SIGTERM（无 `-9`）→ `REMAINING=[]`；服务面板 `w1:pB` 执行 `bash ./run.sh` 起新服务 **`3752640`**（bash run.sh，11:47:05）/ **`3752661`**（uv run ushareiplay，11:47:06）/ **`3752664`**（python ushareiplay，11:47:06） |
| 部署后快照 1（11:47:26 CST） | HEAD `c0b9bfb` / tag `v0.352.4`；新三件套 PIDs；Appium 200/ready（原 PID）；adb 双设备；主日志 81 行/6167 B/mtime 11:47:25，W=0 E=0 TB=0；启动标记齐全；status 启动瞬时 `InUnknownPage`（ts 11:47:23），events 4 |
| 部署后快照 2（11:48:21 CST） | HEAD `c0b9bfb`；PIDs 未变；Appium 200/ready；adb 双设备；主日志 119 行/9486 B/mtime 11:48:21，W=0 E=0 TB=0；`ui_lock` 3/2（seat_expansion 进行中）；用户 `/播放` 链路正常（11:48:11 `Keyword '播放' executed by Macaron`） |
| 部署后快照 3（11:49:28 CST） | HEAD `c0b9bfb`；PIDs 未变；Appium 200/ready；adb 双设备；主日志 197 行/16249 B/mtime 11:49:24（末行 11:49:24 `send_playing_message`），W=0 E=0 TB=0，`Application_stopped=0`、`Timer_started=1/stopped=0`、`ui_lock` 6/6 平衡；status `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`（ts 11:49:27） |
| 部署后 events（run `20261220-114709-6ce7c764`） | total 31 全 INFO；`state.ready=5`（last 11:49:27）；`state.snapshot=6`（both anchors 5，启动首帧缺 `message_content` 1，正常启动瞬态）；reinit/recovery/request_timeout 全 0；`command.received/dispatch/result=2/2/2`（ok 1 / fail 1，业务分支，全 INFO）；`queue.drain.start/end=1/1` |
| 补充复核（11:51:04 CST） | HEAD `c0b9bfb` / tag `v0.352.4`；PIDs `3752640/3752661/3752664` 未变；主日志 254 行 / 21433 B / mtime 11:50:48；`NoneType TypeError`=0、`Error updating playback info cache`=0、`driver.reinit.error` events=0、`recovery.failed`=0、`Application stopped`=0；`logger 设置完成`=2（均为本次启动 11:47:20，仅新日志段第 1/5 行：SoulHandler、QQMusicHandler 各 1 条）；events total 141 全 INFO（last 11:51:03），`state.ready=39`、`state.snapshot=40`、reinit/recovery/timeout 全 0，`command.result=3`；唯一 `[W]` 为 11:50:17 `send_message:151 - Chat window was already open at start of send_message, closing it first`（业务分支） |

### 2.6 补充复核要求逐项（对应协调者补充说明第 5 条）

复核时点：远端 `2026-12-20 11:51:04 CST`（`/tmp/run63_extra.out`，只读日志/events/status 扫描）：

| 补充检查项 | 结果 |
|---|---|
| 无 broadcaster `TypeError: 'NoneType' object does not support item assignment` | **通过**：新日志 `NoneType TypeError`=0、`Error updating playback info cache`=0；部署前旧构建 10:23:06 的该 Traceback 未在新 run 复发 |
| 无新的 `driver.reinit.error` / `recovery.failed` 风暴 | **通过**：新 events `driver.reinit.start/ok/error=0/0/0`、`driver.request_timeout=0`、`recovery.reinitialized/failed/retry/retry_failed=0/0/0/0`，total 141 全 `INFO` |
| `Application stopped` = 0 | **通过**：新日志 `Application stopped`=0 |
| `logger 设置完成` 只在本次部署出现一次 | **通过（口径说明）**：新日志段共 2 条，均在 11:47:20 本次启动，分别为 `AppHandler logger 设置完成: SoulHandler`（第 1 行）与 `AppHandler logger 设置完成: QQMusicHandler`（第 5 行）——单次启动每个 AppHandler 一条，无历史/重复启动条目（主日志为新 run 覆盖/新段，`logger_init=2` 与 run61 部署时启动标记一致） |
| 新日志 `[W]`/`[E]`/`Traceback` | **通过（含 1 条业务 W）**：11:49:28 快照 W=0/E=0/TB=0；11:51:04 时 W=1（仅 11:50:17 `send_message:151` 聊天窗已打开的业务分支告警）、E=0、TB=0 |
| 遗留物 | 远端 `M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 均保持原样；未 force push、未删远端分支 |
| 本地提交 | 本报告已写入工作区，**未 `git add`/`commit`/`push`**（收尾节点统一归档） |

---

## 1. 合并前检查与 squash 合并

### 1.1 合并前核对

- 验收结论（`docs/patrol/run63-accept-report.md` §0）：**passed（PASS-with-DEFER；pass 21 / fail 0 / deferred 2）**，明确「可以进入 squash 合并 + 部署」。deferred 仅 `AC-E2E`（真机现场）与 `AC-PROD`（部署后），不阻断合并。
- `git fetch origin`；PR #605：`state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、`headRefOid=1a08c4d0489f1ef6af97d18e568022e84f922665`（`origin/fix/run63-patrol-recovery`）。
- CI：`gh pr checks 605` → `Test pass 6m42s`（run `50576682567`，job `156060539419`）；docs-only 提交 `1a08c4d` 触发的 Test 重跑已等待至 **pass** 后才合并（`mergeStateStatus=CLEAN`），未在红 CI/pending 下合并。
- PR 提交构成（共 **4** 个，合并前 `gh pr view 605 --json commits` 核对）：`2bb3cb1` 代码、`baa7783` 修复报告、`98ddeca` 黑盒验收报告、`1a08c4d` 验收补充推送与账号切回证据（协调者补充说明写作 3 个，实际为 4 个；squash 后均为 1 个）。
- PR body `closes`：`#602`、`#603`、`#604`（`closingIssuesReferences`）。

### 1.2 账号切换与合并

- 远端 `origin` = `https://github.com/forchain/UShareIPlay` → 用户名 `forchain`。
- `gh auth switch -h github.com -u forchain`；`gh api user --jq .login` = `forchain`。
- 执行：`gh pr merge 605 --squash`（**未**使用 `--merge` / `--rebase`，**未**加 `--delete-branch`），`MERGE_RC=0`。
- `gh pr view 605`：`state=MERGED`、`mergedAt=2026-12-20T03:46:01Z`、`mergeCommit=c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`。
- 合并后切回原账号：`gh auth switch -h github.com -u OutlierChainer`；`gh api user --jq .login` = `OutlierChainer`（已复核）。

### 1.3 三处 SHA 一致性与 squash 核对

- `git fetch origin --prune`：`efc015e..c0b9bfb  main -> origin/main`。
- `PR mergeCommit` = `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`
- `git rev-parse origin/main` = `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`
- 本地 `main`（`git pull --ff-only origin main` 后 `git rev-parse main`）= `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`
- `git ls-remote origin refs/heads/main` = `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba refs/heads/main`
- **四者完全一致**。
- PR 原 **4 个提交** → `git rev-list --count efc015edb30ed1558d83c7f0de88c22829909e8c..origin/main` = **1**（squash 单一提交）。
- `git diff --stat 1a08c4d0489f1ef6af97d18e568022e84f922665 origin/main` 为空（PR head 树 = 合并树）。
- 远端分支 `fix/run63-patrol-recovery` 保留在 `1a08c4d0…`（未删远端分支）。

### 1.4 issue 自动关闭

- `#602`：`CLOSED` @ `2026-12-20T03:46:02Z`
- `#603`：`CLOSED` @ `2026-12-20T03:46:02Z`
- `#604`：`CLOSED` @ `2026-12-20T03:46:03Z`

GitHub 已随 PR 合并自动关闭，本节点未手动关闭。

---

## 2. 部署过程（herdr machine `ushare-play-103`；只用 `pane list/read/run`）

面板实时快照（`herdr --machine ushare-play-103 pane list`）：

- `w1:p1` 标题 `./appium.sh`（Appium 面板，未触碰）
- `w1:pB` 标题 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（服务面板，唯一启动目标）
- `w1:pA` cwd 仓库、普通 shell 标题（仓库 shell，脚本注入目标）
- `w1:p9` 仓库 shell（未触碰）、`w1:p5`/`w1:pC` logs、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` sqlite_web、`w2:p1` ChainerTrader

全程未用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未修改远端 `appium.sh`；未向服务面板注入普通文本（仅 `pane run "bash ./run.sh"`）；未向机器人投递任何命令。脚本通过 base64 上传到 `/tmp/run63_snap.sh`、`/tmp/run63_pull.sh`、`/tmp/run63_stop.sh` 后执行，避免 `;` 转义问题。

### 2.1 部署前快照（`/tmp/run63_pre.out`，远端 11:46:30 CST）

- HEAD `a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`（main，tag `v0.351.2`）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay 旧进程：`3610524`（bash ./run.sh，01:40:54）、`3610552`（uv run ushareiplay，01:40:55）、`3610555`（python ushareiplay，01:40:55）。
- Appium：PIDs `2880692`（`/bin/bash ./appium.sh`）/`2880695`（node appium，12-17 22:08:50 起）；`/status` HTTP 200 `{"ready":true,...,"version":"2.13.1"}`。
- adb：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。
- 主日志 `../logs/UShareIPlay.log`：3507 行 / 315103 B / mtime 11:46:02；当前段计数 W=58 E=5 D=1388 I=1760 C=34；`Application_stopped=0`、`logger_init=2`、`Traceback=1`（历史 10:23:06）、`Timer_started=1`、`Timer_stopped=0`、`paused_true=0`；`ui_lock` 160/160 平衡。
- 旧 events `artifacts/20261220-014056-7a6c10db/`：total 54512（INFO 54498 / WARNING 6 / ERROR 8，异常集中在部署前 10:17–10:23 旧构建段）；`state.ready=18002`（last 11:46:28）；`driver.reinit.start/ok/error=6/2/4`、`request_timeout=2`、`recovery.failed=4`、`recovery.reinitialized=2`、`recovery.retry=2`（均为旧构建历史事件，部署后新 run 已重新计数）。
- `status.json`：ts 11:46:28 `InChatReady`、anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`。
- `data/room_state.json`：27 B，mtime 12-20 10:23:36，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，内容 `{"expected_party_id": null}`。

### 2.2 拉取代码（`/tmp/run63_pull.out`，远端 11:46:46 CST）

- `git fetch origin` + `git pull --ff-only origin main`：`PULL_RC=0`；`HEAD_BEFORE=a9b5efe…` → `HEAD_AFTER=c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`；`git log --oneline -3` 首行 `c0b9bfb6 fix(runtime): run63 巡检必修项修复（...） (#605)`。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未 reset/checkout/stash/clean）。
- 拉取后 Appium 仍 HTTP 200、adb 双设备在线。

### 2.3 停旧进程（`/tmp/run63_stop.out`，远端 11:46:53–54 CST）

- `ps` 匹配到 `3610524 / 3610552 / 3610555`，逐一 `kill -TERM`（无 `-9`）。
- 轮询 1–10 秒后 `REMAINING=[]`；`PS CHECK: NONE`。
- 停止后 Appium 仍 HTTP 200 `ready:true`（PIDs 未变）。

### 2.4 启动新构建

- 在服务面板 `w1:pB` 执行：`herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`。
- 新进程（`ps` 复核，远端 11:47:26 CST 快照）：
  - `3752640`（`bash ./run.sh`，11:47:05）
  - `3752661`（`uv run ushareiplay`，11:47:06）
  - `3752664`（`python3 .../bin/ushareiplay`，11:47:06）
- 启动日志（主日志新段，11:47:21）：`Loaded 33 timers from database`、`Loaded 33 timers on startup`、`Timer manager started`、`Room ID updated: None -> FM15321640`、`Room verified at startup: FM15321640`、`开始主监控循环...`。
- 新 events run：`artifacts/20261220-114709-6ce7c764/`（`app.start` 11:47:09、`driver.init.ok` 11:47:18）。

### 2.5 部署后快照 1–3（`/tmp/run63_post1/2/3.out`）

| 快照 | 远端时间 | HEAD / tag | SharePlay PID/启动 | Appium | adb | 主日志 | status.json / events |
|---|---|---|---|---|---|---|---|
| 1 | 11:47:26 | `c0b9bfb` / `v0.352.4` | `3752640/3752661/3752664` @ 11:47:05–06 | PIDs `2880692/2880695` 未变，200/ready | 双设备 `device` | 81 行 / 6167 B / mtime 11:47:25；W=0 E=0 TB=0；`Application_stopped=0`、`logger 设置完成=2`、`Timer_started=1` | events 4；status ts 11:47:23 启动瞬时 `InUnknownPage`（anchors `[input_box_entry]`），`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true` |
| 2 | 11:48:21 | `c0b9bfb` | 同 | 同，200/ready | 双设备 | 119 行 / 9486 B / mtime 11:48:21；W=0 E=0 TB=0；`ui_lock` 3/2（seat_expansion 进行中）；`Keyword '播放' executed by Macaron` 11:48:11 | events 4（启动扫描期）；chat.log 1 行更新 |
| 3 | 11:49:28 | `c0b9bfb` | 同 | 同，200/ready | 双设备 | 197 行 / 16249 B / mtime 11:49:24；W=0 E=0 TB=0；`ui_lock` 6/6 平衡；`Application_stopped=0`、`Timer_started=1/stopped=0`、`paused_true=0` | events total 31 全 INFO；`state.ready=5`（last 11:49:27）；status ts 11:49:27 `InChatReady`、anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true`；`room_state.json` sha256 未变 |

- 快照 3 主日志末行：`12-20 11:49:24 [I]send_playing_message:134 - Hidden "说谎者 - MC 张天赋 • 说谎者 2025-01-01"`；与快照时刻（11:49:28）差约 4s，远小于 455s 的正常空闲上限。
- 部署后 events（`20261220-114709-6ce7c764`）细项：`state.snapshot=6`（both anchors 5；启动首帧缺 `message_content` 1，与重启后首次快照瞬态一致）；`driver.reinit.start/ok/error=0/0/0`、`driver.request_timeout=0`、`recovery.reinitialized/failed/retry/no_retry/retry_failed=0/0/0/0/0`；`command.received/dispatch/result=2/2/2`（`command_result_ok=1`、`command_result_fail=1`，均为真实用户命令的业务分支，level 全 INFO，无 W/E）；`message.dispatch.screen=2`、`message.dispatch.suppressed=2`；`queue.drain.start/end=1/1`。
- 部署后主日志在快照 1–3 内 `[W]`/`[E]`/`Traceback` 计数均为 **0**；11:51:04 补充复核时出现 1 条业务分支 `[W]`（11:50:17 `send_message:151 - Chat window was already open at start of send_message, closing it first`），E=0、Traceback=0。
- 部署后 `chat.log`：7 行 / 526 B / mtime 11:49:21（旧快照 401 行 → 重启后新文件，实时聊天有更新）。
- 用户真实链路：11:48:11 `Keyword '播放' executed by Macaron`；11:48:21 `Initialized room name from UI: theme=听歌, title=欧美乡村`（QQ 音乐播放链路在重启后正常执行）；11:49:13/24 正常播放信息广播。
- Appium：全程未重启（PIDs `2880692/2880695` 自 Dec 17 22:08:50 起未变；每次快照 `/status` 均 HTTP 200 `ready:true` v2.13.1）。**Appium 未重启的原因：预检与部署后均 200/ready 且进程在线，无需执行 `./appium.sh`。**

---

## 3. 远端执行的命令清单

所有动作均经 `herdr --machine ushare-play-103 pane run/read/list` 完成：

1. `herdr --machine ushare-play-103 pane list`（识别面板）
2. 上传脚本（base64，无 `;` 转义问题）：
   - `echo <base64> | base64 -d > /tmp/run63_snap.sh`
   - `echo <base64> | base64 -d > /tmp/run63_pull.sh`
   - `echo <base64> | base64 -d > /tmp/run63_stop.sh`
3. `w1:pA`：`bash /tmp/run63_snap.sh > /tmp/run63_pre.out 2>&1`（部署前快照）
4. `w1:pA`：`bash /tmp/run63_pull.sh > /tmp/run63_pull.out 2>&1`（内含 `git fetch origin`、`git pull --ff-only origin main`、状态/Appium/adb 核对）
5. `w1:pA`：`bash /tmp/run63_stop.sh > /tmp/run63_stop.out 2>&1 &`（`ps` 匹配三件套 → `kill -TERM` → 轮询确认）
6. `w1:pB`：`bash ./run.sh`（启动新构建）
7. `w1:pA`：`bash /tmp/run63_snap.sh > /tmp/run63_post1.out 2>&1`、`...post2.out`、`...post3.out`（部署后三次快照）
8. `w1:pA`：`cat /tmp/run63_{pre,pull,stop,post1,post2,post3}.out` 与 `pane read` 回读

说明：脚本内所有命令为只读快照 / `git fetch`+`git pull --ff-only` / `kill -TERM` / 进程与日志探测；未执行 `ssh`/`scp`/`rsync`、`herdr session attach`、`herdr pane focus`、`herdr server stop`，未修改 `appium.sh`，未向机器人投递命令。

---

## 4. 未验证项与残留

1. **`AC-E2E` 真机现场触发（DEFER）**：真实外部 ADB `getprop` 60s 超时、长时滚动、真实邀请/上麦/发言/音乐完整链路、P2-A~F 现场样本在本次部署复核窗口内未触发；本轮以验收全量 3352 passed + 冒烟 409 passed + 部署后运行态健康替代，不宣称已真机验证。
2. **部署后新修复行为尚无生产触发样本**：M1（`quit_timeout` 有界、`Timeout(total=90)`、`AppiumConnection(retries=False)`、`dispatch_s`）、M2（非 dict 播放信息缓存保护）、M3（W3C server-side 诊断分支）已随 `c0b9bfb` 部署并在远端运行，但 11:47–11:51 观察窗内 events `driver.reinit.*`/`request_timeout`/`recovery.*` 全 0、主日志 E=0/Traceback=0（仅 11:50:17 一条聊天窗已打开业务 W）、无 `NoneType TypeError`，未出现相应异常触发条件 → 留待后续巡检按新增样本复核。
3. **部署前旧构建异常（已记录）**：部署前 10:17–10:23 旧构建 v0.351.2 曾出现 `driver.request_timeout` 2 次、`driver.reinit.error` 4 次、`recovery.failed` 4 次、主日志 10:23:06 `update_playback_info_cache` Traceback 1 次（即本轮 #602/#603 所修场景）；部署后新 run 未复发。若后续再次出现同类事件，将作为新修复的真实生产样本。
4. **重启后启动过渡**：重启后约 30–60s 内 status 曾瞬时为 `InUnknownPage`（仅 `input_box_entry` 锚点、events 暂未刷新），属启动扫描/重连瞬态；11:49:27 已恢复 `InChatReady` 且双锚点齐全、`state.ready` 持续推进至 39（11:51:03）。重启后 E=0/Traceback=0；仅 11:50:17 一条业务分支 `[W]`（`send_message:151` 聊天窗已打开）。
5. **业务命令失败分支**：部署后窗口内 2 条真实用户命令中 1 条 `command.result` 失败（业务分支，level INFO，无 W/E），为正常业务结果，不影响服务健康；本节点未投递任何机器人命令。
6. **遗留物保持原样**：远端 `M appium.sh`、`?? 200`、`?? 260`、`?? 300`、`config.local.yaml`、`data/room_state.json` 均未改动。
7. **报告未提交**：`docs/patrol/run63-deploy-report.md` 已写入本地工作区，未 `git add`/`commit`/`push`，交由收尾节点统一归档到 main。
