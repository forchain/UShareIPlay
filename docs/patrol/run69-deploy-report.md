# run69 部署报告（验收 GO → squash 合并 #609 → herdr 部署 → 部署后快照 1/2/3 + 新构建段只读确认）

- Run id：`run_2e7d31e5f6fa`；轮次：run69（2026-12-21 CST）。
- 本节点：部署 worker，task `task_5a8e7c5f6415` / dispatch `ctx_04a316755536` / terminal `term_ca18b191-66f9-43ce-bf5b-f5ee6f7c1520`。
- 上游验收：[run69-accept-report.md](./run69-accept-report.md) —— 总判定 **PASS-with-DEFER（GO，条件性）**：passed 22 / deferred 5 / failed 0；PR #609 可 squash 合并并部署；deferred：AC-P1-PROD、AC-P2-PROD、AC-LIVE、AC-CONTENTION、AC-PROD。
- 被测 PR：**#609** `fix(seat): 座位桌位重绘退避重试 + 雷达电台超时放宽与现场取证（run69 P1/P2）`（https://github.com/forchain/UShareIPlay/pull/609；head `0faa49df45b6bde71e874b8579e5b62772a1b081`，2 提交 `a5936fe` 代码 + `0faa49d` 修复报告；base `5333e03cff5354619859a0d274a38889c8270d88`）。
- 合并结果：squash 单提交 **`8564368fc470886618cacfddc6d5593415103ff9`**，自动 tag **`v0.356.2`**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`；新 events run `artifacts/20261221-163159-39f73f05/`。
- 参考：[run68-deploy-report.md](./run68-deploy-report.md)、[run69-accept-report.md](./run69-accept-report.md)、[run69-fix-report.md](./run69-fix-report.md)、[run69-patrol-report.md](./run69-patrol-report.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 前置闸门 | 验收 **GO（条件性）**（PASS-with-DEFER；`failed 0`）；本轮无 issue 纳入开发计划；本节点未向机器人投递任何命令 |
| squash 合并 | `gh` 切 `forchain` → `gh pr merge 609 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证"` → `MERGE_RC=0`；合并后切回 `OutlierChainer`（Active 确认） |
| 合并核对 | `5333e03..origin/main` 仅 **1** 个提交 `8564368`；`git diff --stat 0faa49d origin/main` 为空（PR head 树 = squash 合并树）；`origin/main` = `git ls-remote origin refs/heads/main` = PR `mergeCommit` = `8564368fc470886618cacfddc6d5593415103ff9`；远端 PR 分支 `fix/seat-panel-stale-retry` 已删除；`gh pr view 609` → `state=MERGED`、`mergedAt=2026-12-21T08:29:25Z`（16:29:25 CST） |
| 自动 tag | **`v0.356.2`** → `8564368f`（PR Tag & Release run `50760498306` success；`git ls-remote --tags origin 'v0.356*'`：`6b71a437… v0.356.2`、`8564368f… v0.356.2^{}`）；**未手工造 tag** |
| 主干 CI | `CI` push `main` run `50760498664` **completed success 6m50s**（2026-12-21T08:29:28Z 创建） |
| issue 关闭 | **无关联 issue，无需关闭**：`closingIssuesReferences=[]`、PR 正文无 `Closes`、`gh issue list --state open` 为空 → 未调用 `gh issue close` |
| 部署前快照（16:30:48–49 CST） | HEAD `edc4b62` / tag `v0.355.2`；SharePlay 旧 PIDs `4120848/4120877/4120881`（11:19:13–14）；Appium `2880692/2880695` 200/ready v2.13.1；adb 双设备探活 `rc=0`（73ms / 94ms）；主日志 3636 行 / 323,781 B / mtime 16:29:10（W32 E1 TB1）；旧 events run `20261221-111917-9aa6eb25` 27,284 条全 INFO；`status.json` `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + party_id `FM15321640`（`timers_running: false`，15:15:12 用户停用维持）；`room_state.json` 27 B sha256 `71a68c27…` 未变 |
| 远端拉取（16:31:10–16:31:17 CST） | `FETCH_RC=0`、`PULL_RC=0`；`HEAD_BEFORE=edc4b62c` → `HEAD_AFTER=8564368f`；分支 `main`；tag `v0.356.2`；` M appium.sh`、`?? 200/260/300` 保持原样；Appium 200/ready；adb 双设备探活 `rc=0` |
| 停旧 / 起新 | 旧 PIDs `4120848/4120877/4120881` 逐一 `kill -TERM`（rc=0，无 `-9`）→ `EXITED after ~2s`、`REMAINING=[]`；服务面板 `w1:pB` 执行 `bash ./run.sh` → 新服务 **`11695`**（`bash ./run.sh`，16:31:56）/ **`11722`**（`uv run ushareiplay`，16:31:56）/ **`11725`**（`python3 …/bin/ushareiplay`，16:31:56）；uiautomator2 adb `11790`（16:32:04） |
| Appium | 预检、拉取、停止、启动、快照 1–3 全程 PIDs `2880692/2880695` 未变、HTTP 200/`ready:true` v2.13.1 → **未重启、未执行 `./appium.sh`** |
| 遥测收敛 | 新进程 16:31:56 启动；`logger 设置完成=2`；`Timer manager started=1`；`driver.init.ok` 16:32:10；首个 `state.ready` **16:33:58**；`status.json` 随后写出（快照 1 时尚未写出）；快照 2/3 全项健康 |
| 新构建段日志确认 | 主日志 129（快照 1）→ 201（快照 2）→ 243 行（快照 3），mtime 16:35:33；快照 3 分级 `D86 I146 NONE9 C2`（`C2` 为 `User left` 正常业务日志）**W0 / E0 / TB0**；`Application stopped=0`、`logger 设置完成=2`、`Timer manager stopped=0`、`toggle_paused=0`、`paused by !stop=0`；run69 新 marker 全 0（`座位桌位节点持续被界面重绘` / `退避后就地重找再读` / `expand_and_find_desk_snapshots` / `radar_timeout_page_source.xml` / `radio_radar_timeout` / `Radar page did not become ready` / `Error accompanying user` 均 0） |
| 部署后 events | 快照 1：3 条全 INFO（启动初期）；快照 2：13 条全 INFO；快照 3：**67 条全 INFO**，`nonINFO=0`；`state.ready` 1（16:33:58）→ 19（first 16:33:58 / last 16:35:58；gap max 55.0s，>30=1、>90=0、>300=0）；`state.snapshot` 1→19 全双锚点；`driver.request_timeout=0`、reinit/recovery 全 0；`command.received/dispatch/result=1/1/1`（1 业务拒绝，见 §4-3）；`message.dispatch.screen=0`、`suppressed=2`；`post_party_create.signal/fired=19/0` |
| `status.json`（快照 2/3） | `InChatReady`、anchors `["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`（快照 3；快照 2 瞬态 1）、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`、`run_id=20261221-163159-39f73f05`、ts 16:33:58 → 16:35:58 |
| 遗留物 | 远端 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`（2258 B / 12-15 23:52:03）、`data/room_state.json`（27 B / sha256 `71a68c27…` / mtime 12-21 10:23:52）均保持原样（部署前 + 快照 1–3 一致） |
| 异常 / 未验证 | 快照 1 时 `status.json` 尚未写出、`state.ready=0`（正常启动瞬态；16:33:58 起收敛）；快照 2 `queue_size: 1` 瞬态（外部 `/seat` 命令在途，快照 3 归 0）；重启后 `timers_running` 恢复为 `true`（部署前 `false` 为用户 15:15:12 `/timer stop` 所致，启动加载 33 个 timer）；P1/P2 真机修复路径**未演练/未验证**（本节点未投递任何机器人命令；AC-P1-PROD / AC-P2-PROD / AC-LIVE / AC-CONTENTION / AC-PROD 维持 DEFER）；观测窗约 4m03s（16:31:56→16:35:59），无整点 Timer 触发 |

---

## 1. 合并（squash 单提交，PR #609）

### 1.1 合并前核对

- 验收报告 §0：总判定 **PASS-with-DEFER（GO，条件性）**，`passed 22 / deferred 5 / failed 0`；明确「PR #609 可 squash 合并；建议合并后部署」。
- PR #609：`state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、base `main`（`5333e03cff5354619859a0d274a38889c8270d88`）、head `fix/seat-panel-stale-retry` `0faa49df45b6bde71e874b8579e5b62772a1b081`（2 提交：`a5936fe` 代码 + `0faa49d` 修复报告 → squash 合并）；PR 分支 CI `Test pass 5m28s`（run `50757334041`，验收报告）。
- 无关联 issue：`closingIssuesReferences=[]`；PR 正文无 `Closes`。

### 1.2 账号切换与合并

- `origin` = `https://github.com/forchain/UShareIPlay` → `forchain`。
- 合并前 `gh auth status`：Active = `OutlierChainer`。
- `gh auth switch -h github.com -u forchain`（成功，Active = `forchain`）。
- 执行：`gh pr merge 609 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证"` → **`MERGE_RC=0`**。
- 合并后切回：`gh auth switch -h github.com -u OutlierChainer`（`SWITCH_BACK_RC=0`；`gh auth status` 确认 Active = `OutlierChainer`）。

### 1.3 合并后核对（squash 单提交证据）

- `git fetch origin --prune`：`5333e03..8564368 main -> origin/main`；`- [deleted] origin/fix/seat-panel-stale-retry`。
- `git log --oneline -3 origin/main`：`8564368 fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证`、`5333e03 docs: 归档 run68 巡检收尾报告`、`7ae2540 docs: 归档 run68 巡检与验收报告`。
- `git rev-list --count 5333e03..origin/main` = **1**；`git log --oneline 5333e03..origin/main` 仅 1 行（PR 的 2 个提交压成 1 个）。
- `git diff --stat 0faa49d origin/main` 为空（PR head 树 = squash 合并树）。
- `git ls-remote origin refs/heads/main` = `8564368fc470886618cacfddc6d5593415103ff9`。
- `gh pr view 609 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`：`state=MERGED`、`mergedAt=2026-12-21T08:29:25Z`（16:29:25 CST）、`mergeCommit.oid=8564368fc470886618cacfddc6d5593415103ff9`、`closingIssuesReferences=[]`。
- 远端分支 `fix/seat-panel-stale-retry` 已删除（`git ls-remote --heads origin refs/heads/fix/seat-panel-stale-retry` 无输出）。
- 自动 tag：`git ls-remote --tags origin 'v0.356*'` → `6b71a43754c7b309e0f1ef006141098876240082 refs/tags/v0.356.2`、`8564368fc470886618cacfddc6d5593415103ff9 refs/tags/v0.356.2^{}`（CI 自动打；未手工造 tag）。
- 主干 CI：`gh run list --branch main` → run `50760498664`（`CI` / push / `fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证`）**completed success 6m50s**；`PR Tag & Release` run `50760498306` completed success。
- 本地 worktree：`run69-fix` 分支 `fix/seat-panel-stale-retry` HEAD 仍为 `0faa49d`（未切分支/未 fast-forward；远端 `origin/main` 已是 `8564368`）；本报告写入该 worktree 的 `docs/patrol/run69-deploy-report.md`，**未 `git add`/`commit`/`push`**（按任务书交收尾节点统一归档）。

### 1.4 issue 关闭状态

- PR #609：https://github.com/forchain/UShareIPlay/pull/609
- `closingIssuesReferences=[]`；PR 正文无 `Closes` 行；`gh issue list --repo forchain/UShareIPlay --state open --limit 20` 为空。
- 本轮纳入开发计划的 issue 清单为空 ⇒ **无 issue 可关闭**，未调用 `gh issue close`。

---

## 2. 部署过程（herdr machine `ushare-play-103`，仅 `pane list/read/run/wait-output/process-info`）

面板实时识别（每次注入前 `herdr --machine ushare-play-103 pane list` 复核 `terminal_title` + `cwd`，id 未凭记忆）：

- `w1:p1` 标题 `./appium.sh`、cwd 仓库（Appium 面板，仅 `pane list`，**未注入任何文本**）
- `w1:pB` 标题 `bash ./run.sh` → 停止旧服务后变为 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`（普通 shell、cwd 仓库）→ **仅**通过 `pane run w1:pB "bash ./run.sh"` 注入一次
- `w1:pA` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（仓库 shell，唯一运行脚本的面板）
- 其余 `w1:p9`（仓库 shell）、`w1:p5`/`w1:pC`（logs）、`w1:p3`（`tail -f ../logs/chat.log`）、`w1:p6`（sqlite_web）、`w2:p1`（ChainerTrader）：未触碰。

纪律：全程未用 `ssh`/`scp`/`rsync`/`herdr session attach`/`herdr pane focus`/`herdr server stop`；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"`）；未修改远端源码/配置；遗留物 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 保持原样；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*`、`/tmp/run68_*` 文件；未投递任何机器人命令或聊天消息；未启动子 agent。

脚本均 base64 上传到 `w1:pA`（上传后远端 `md5sum` 与本地一致）：
- `/tmp/run69_deploy_snap.sh`（8540 B，md5 `283a38d5c9cbee099a235007deb39665`）→ `/tmp/run69_deploy_{pre,post1,post2,post3}.out`
- `/tmp/run69_deploy_pull.sh`（1069 B，md5 `457233ebf7004555d0e7568029e7ff57`）→ `/tmp/run69_deploy_pull.out`
- `/tmp/run69_deploy_stop.sh`（945 B，md5 `f40733b0c336006bb61dd52890dfcca3`）→ `/tmp/run69_deploy_stop.out`
输出落 `.out` 文件，分块回读。`run69_deploy_snap.sh` 对比 run68 模板仅新增 run69 marker 计数（`座位桌位节点持续被界面重绘`、`退避后就地重找再读`、`expand_and_find_desk_snapshots`、`radar_timeout_page_source.xml`、`radio_radar_timeout`、`Radar page did not become ready`、`Error accompanying user`），其余逻辑与 run68 相同。

### 2.1 部署前快照（远端 16:30:48–49 CST）

- HEAD `edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`（main，tag `v0.355.2`）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay 旧进程：`4120848`（`bash ./run.sh`，12-21 11:19:13）/ `4120877`（`uv run ushareiplay`，11:19:14）/ `4120881`（`python3 …/bin/ushareiplay`，11:19:14）；uiautomator2 adb 子进程 `4120951`（11:19:20）。
- Appium：`2880692`（`/bin/bash ./appium.sh`）/ `2880695`（`node /usr/local/bin/appium …`），均 Dec 17 22:08:50；`/status` HTTP 200 `ready:true` v2.13.1（0.004501s）。
- adb：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；探活 `rc=0`（73ms / 94ms，`out=ok`）。
- 主日志 `../logs/UShareIPlay.log`：3636 行 / 323,781 B / mtime 16:29:10；分级 `D1729 I1556 NONE282 C36 W32 E1`；`Traceback=1`；`WE_LINES=33`；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=0`、`paused by !stop=0`、`Timer manager started=1`、`Timer manager stopped=1`、`_on_driver_reinit=0`、`初始化 Appium Remote Driver 失败=0`、`cannot find input box entry after one retry=0`、`input_box_entry_notfound_10s=0`；markers：`close_profile_card=5`、`online_users_close=62`、`close_button_1=3`、`close_button=6`、`press_back=61`、`wait_for_element_clickable=589`、`座位面板展开失败=0`、`dismiss_profile_card=0`、`profile_page_actions=0`、`bottomOperationContainer=0`、`expand_and_find_desk_snapshots=2`（旧构建源码行引用，非新行为）、`Radar page did not become ready=2`（15:00 旧构建历史）、`Error accompanying user=1`（14:10 旧构建历史）、run69 新 marker 均 0；`Triggering timer`=7（12:00–15:00）。
- 锁：`ui_lock_acq=230 / rel=230 / end_held=0 / over=0 / under=0`；`chat_backfill 93/93`；`LOCK_WE=22`、`LOCK_C=29`、`TB_IN_LOCK=1`。
- 旧 events `artifacts/20261221-111917-9aa6eb25/`：total 27284（全 INFO，nonINFO=0）；`app.start=1`、`driver.init.start/ok=1/1`、`driver.request_timeout=0`、`driver.reinit.*=0`、`recovery.*=0`、`state.ready=8953`（first 11:20:28 / last 16:30:48；max gap 181.0s 15:13:46→15:16:47；`>30=45`、`>90=1`、`>300=0`）、`state.snapshot=9038`（双锚点 8953 / 仅 input_box 7 / 仅 input_box_entry 71 / 空 7）、`command.received/dispatch/result=46/46/46`（39 ok / 7 fail）、`command.retry=2`、`queue.enqueue=1`、`queue.drain.start/end=38/38`、`message.dispatch.screen=50`（50 true / 0 false）、`message.dispatch.suppressed=70`、`automation.post_party_create.signal/fired=8953/0`。
- `status.json`（ts `2026-12-21T16:30:48+08:00`）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`pipeline.queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`、`foreground_app=Soul`、`qqmusic_ui_state=Unknown`、`run_id=20261221-111917-9aa6eb25`、`schema_version=1`。
- `data/room_state.json`：27 B，mtime `2026-12-21 10:23:52`，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，内容 `{"expected_party_id": null}`。
- `config.local.yaml`：2258 B / mtime 12-15 23:52:03；`config.yaml:721 http_timeout: 90`。`chat.log`：517 行 / 40,102 B / mtime 16:29:29。

### 2.2 拉取新构建（远端 16:31:10–16:31:17 CST）

- `git fetch origin` + `git pull --ff-only origin main`：`FETCH_RC=0`、`PULL_RC=0`；`HEAD_BEFORE=edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b` → `HEAD_AFTER=8564368fc470886618cacfddc6d5593415103ff9`；分支 `main`；`git tag --points-at HEAD` = `v0.356.2`。
- `git log --oneline -3`：`8564368f fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证`、`5333e03c docs: 归档 run68 巡检收尾报告`、`7ae25406 docs: 归档 run68 巡检与验收报告`（pull 一并快进 docs 归档提交）。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未 reset/checkout/stash/clean）。
- 拉取后 Appium HTTP 200 `ready:true`；adb 双设备探活 `rc=0`（`out=ok`）。

### 2.3 停止旧 SharePlay 服务（远端 16:31:41–42 CST）

- `TARGET_PIDS=4120848 4120877 4120881`，逐一 `kill -TERM`（rc=0 ×3，无 `-9`）。
- 轮询确认 `EXITED after ~2s`、`REMAINING=[]`、`PS CHECK: NONE`。
- 停止后 Appium 仍 HTTP 200 `ready:true`（PIDs `2880692/2880695` 未变）。

### 2.4 启动新构建（服务面板 `w1:pB`，远端 16:31:56 CST）

- 停止后重新 `pane list` 复核：`w1:pB` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（普通 shell）。
- `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`。
- 启动输出（`pane read w1:pB`）：`[run.sh] 执行前置运行环境健康检查...` → `Appium 服务健康 (http://192.168.8.103:4723/status)` → `前置检查完成`；`config.local.yaml` 元素覆盖 WARNING（既有遗留）；主日志首行 16:32:12 `logger 设置完成: SoulHandler` / `QQMusicHandler`（共 2）、`Command parser initialized`、`Handlers and managers initialized successfully`、`Timer manager started=1`；`Room verified` / `开始主监控循环`（events `app.start`、`driver.init.start/ok` 16:32:10）。
- 新进程（快照 1–3 确认 PIDs 稳定）：
  - `11695`（`bash ./run.sh`，16:31:56）
  - `11722`（`uv run ushareiplay`，16:31:56）
  - `11725`（`python3 …/bin/ushareiplay`，16:31:56）
  - uiautomator2 adb 子进程 `11790`（16:32:04）
- 新 events run：`artifacts/20261221-163159-39f73f05/`。

### 2.5 部署后快照 1 / 2 / 3（间隔 ≥1 分钟）

- 快照 1 = **16:33:24–25 CST**（启动后约 88s）；快照 2 = **16:34:45–46 CST**（与快照 1 间隔 **81s**）；快照 3 = **16:35:58–59 CST**（与快照 2 间隔 **73s**）。
- 部署后窗口总长：16:31:56→16:35:59，约 **4m03s**。

| 项 | 部署前（16:30:48） | 快照 1（16:33:24） | 快照 2（16:34:45） | 快照 3（16:35:58） |
|---|---|---|---|---|
| HEAD / 分支 | `edc4b62c` / main | `8564368f` / main | 同 | 同 |
| tag | `v0.355.2` | `v0.356.2` | `v0.356.2` | `v0.356.2` |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同（未动） | 同（未动） | 同（未动） |
| SharePlay PIDs（启动） | `4120848/4120877/4120881` @ 11:19:13–14 | `11695/11722/11725` @ 16:31:56 | 同 | 同 |
| uiautomator2 adb PID | `4120951` @ 11:19:20 | `11790` @ 16:32:04 | 同 | 同 |
| Appium PIDs / 状态 | `2880692/2880695`，200/ready v2.13.1 | 同（未变），200/ready | 同，200/ready | 同，200/ready |
| adb 双设备 | `emulator-5554 device`、无线 `…:5555 device` | 同 | 同 | 同 |
| adb 探活（emulator / 无线） | `rc=0` 73ms / 94ms | `rc=0` 36ms / 80ms | `rc=0` 74ms / 110ms | `rc=0` 79ms / 80ms |
| 主日志行 / 字节 / mtime | 3636 / 323781 / 16:29:10 | 129 / 10263 / 16:33:24 | 201 / 16652 / 16:34:44 | 243 / 20731 / 16:35:33 |
| 主日志分级 | D1729 I1556 NONE282 C36 **W32 E1** | D30 I93 NONE6 **W0 E0** | D66 I126 NONE9 **W0 E0** | D86 I146 NONE9 **C2 W0 E0**（C2=`User left` 正常业务日志） |
| 主日志 `Traceback` | 1（14:10 旧构建历史） | 0 | 0 | 0 |
| `Application stopped` | 0 | 0 | 0 | 0 |
| `logger 设置完成` | 2 | 2 | 2 | 2 |
| `toggle_paused` / `paused by !stop` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `Timer manager started` / `stopped` | 1 / 1 | 1 / 0 | 1 / 0 | 1 / 0 |
| `_on_driver_reinit` / `初始化失败` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `ui_lock`（acq/rel/held） | 230/230/0（over0 under0） | 3/2/1 | 6/5/1 | 8/8/0（over0 under0） |
| `chat_backfill` | 93/93 | 0/0 | 1/1 | 1/1 |
| `LOCK_WE` / `LOCK_C` / `TB_IN_LOCK` | 22 / 29 / 1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 2 / 0 |
| run69 新 marker（`座位桌位节点持续被界面重绘` / `退避后就地重找再读` / `expand_and_find_desk_snapshots` / `radar_timeout_page_source.xml` / `radio_radar_timeout` / `Radar page did not become ready` / `Error accompanying user`） | 0 / 0 / **2**（旧源码行引用） / 0 / 0 / **2**（15:00 旧历史） / **1**（14:10 旧历史） | 全 0 | 全 0 | 全 0 |
| run68 marker：`close_profile_card` / `online_users_close` / `close_button_1` / `close_button` / `座位面板展开失败` | 5 / 62 / 3 / 6 / 0（旧构建历史） | 0 / 0 / 0 / 0 / 0 | 0 / 4 / 0 / 0 / 0（D 级启动抓取） | 0 / 10 / 0 / 0 / 0（D 级启动抓取） |
| `wait_for_element_clickable` / `press_back` | 589 / 61 | 2 / 11 | 7 / 18 | 10 / 18 |
| `Triggering timer` | 7（12:00–15:00） | 0 | 0 | 0 |
| `status.json` ts / 状态 | 16:30:48 `InChatReady`、双锚点、unlocked、queue0、FM15321640×2、timers false | **文件尚未写出**（启动中） | 16:33:58 `InChatReady`、双锚点、unlocked、**queue1**（瞬态）、FM15321640×2、timers true | 16:35:58 `InChatReady`、双锚点、unlocked、**queue0**、FM15321640×2、timers true |
| events run | `20261221-111917-9aa6eb25`（旧） | `20261221-163159-39f73f05`（新） | 同 | 同 |
| events total / 级别 | 27284（全 INFO） | 3（全 INFO） | 13（全 INFO） | **67（全 INFO，nonINFO=0）** |
| events `state.ready`（first / last / gap） | 8953（11:20:28 / 16:30:48；max 181.0s，>30=45，>90=1，>300=0） | 0（—） | 1（16:33:58 / 16:33:58；—） | **19（16:33:58 / 16:35:58；max 55.0s，>30=1，>90=0，>300=0）** |
| `state.snapshot` 锚点 | 8953 双 / 7 空 / 71 仅 input_box_entry / 7 仅 input_box | 0 | 1（双锚点） | **19（全双锚点）** |
| `driver.request_timeout` | 0 | 0 | 0 | 0 |
| `driver.reinit.start/ok/error` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `recovery.reinitialized/failed/retry` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `command.received/dispatch/result` | 46 / 46 / 46（39 ok / 7 fail） | 0 / 0 / 0 | 1 / 1 / 1（1 fail 业务拒绝） | 1 / 1 / 1（1 fail 业务拒绝，见 §4-3） |
| `command.retry` | 2 | 0 | 0 | 0 |
| `queue.drain.start/end` | 38 / 38 | 0 / 0 | 1 / 1 | 1 / 1 |
| `message.dispatch.screen`（sent true/false） | 50（50 / 0） | 0 | 0 | 0 |
| `message.dispatch.suppressed` | 70 | 0 | 2 | 2 |
| `automation.post_party_create.signal/fired` | 8953 / 0 | 0 / 0 | 1 / 0 | 19 / 0 |
| `chat.log` | 517 行 / 40102 B / 16:29:29 | 1 / 187 B / 16:33:12 | 9 / 868 B / 16:34:37 | 9 / 868 B / 16:34:37 |
| `room_state.json` | 27 B / `71a68c27…` / mtime 10:23:52 | 同 | 同 | 同 |
| `config.local.yaml` | 2258 B / 12-15 23:52:03 | 同 | 同 | 同；`config.yaml:721 http_timeout: 90` |

- 注：快照 1（16:33:24，启动后约 88s）早于首个 `state.ready`（16:33:58），因此 `status.json` 尚未生成、events 仅 3 条启动事件；属正常启动过程（`app.start`、`driver.init.start/ok` 成功；主日志 `W0 E0 TB0`、`logger 设置完成=2`、`Timer manager started=1`）；快照 2/3 已收敛。
- 快照 2 `status.json` 的 `pipeline.queue_size=1` 为外部 `/seat` 命令（16:33:59–16:34:24）在途瞬态，`ui_lock` 已 `unlocked` 且快照 3（16:35:58）`queue_size=0`。
- 快照 3 `state.ready` gap 最大 55.0s（16:33:58→16:34:53）对应上述外部 `/seat` 命令执行 + 座位面板展开/扫描窗口，`>90=0`、`>300=0`；主日志 `C2` 为 16:35:13 `User left: 鹿晗.`、16:35:31 `User left: 哥斯拉baby` 正常 CRITICAL 业务日志。
- `chat.log` 与主日志均于重启时切新段（旧段 3636 行历史保留于部署前快照证据；新段自 16:32:12 起 129→201→243 行）。

---

## 3. 新构建段日志只读确认（部署后附加项）

- 只读新 run 目录 `artifacts/20261221-163159-39f73f05/` 与新段主日志/chat.log（另部署前读取旧 run `artifacts/20261221-111917-9aa6eb25/` 一次作基线；未全量 glob `artifacts/2026*`；events 逐行流式统计；`state.ready` gap 分解仅读 67 条新 events）。不覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*`、`/tmp/run68_*` 文件。
- 新构建启动后窗口（16:31:56→16:35:59，约 4m03s）：
  - W/E/TB 计数：**W=0 / E=0 / TB=0**（快照 1 起即无 W/E/TB；`WE_LINES=0`）；无 14:10 类 stale `userRoot` Traceback。
  - `Application stopped=0`、`logger 设置完成=2`（符合预期）、`Timer manager stopped=0`、`toggle_paused=0`、`paused by !stop=0`、`Timer manager started=1`。
  - `status.json` 收敛：启动中于 16:33:58 产生首条 `state.ready` 并写出；快照 3（16:35:58）为 `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `party_id_current=party_id_target=FM15321640` + `timers_running: true`。
  - events：3→13→**67 条全 INFO**（`nonINFO=0`）；`state.ready` 1→19，gap max 55.0s（`>90=0`、`>300=0`）；`state.snapshot=19` 全双锚点；`driver.request_timeout=0`、reinit/recovery 全 0。
  - 进程与链路：新 SharePlay PIDs `11695/11722/11725` 稳定；Appium `2880692/2880695` 未重启、200/ready；adb 双设备探活全程 `rc=0`。
  - 遗留物：` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json`（27 B / sha256 `71a68c27…` / mtime 10:23:52）保持原样。
- 结论：**新构建部署干净、服务健康收敛**；本节点未投递任何机器人命令。

---

## 4. 异常、瞬态与未验证项

1. **P1/P2 修复真机路径未演练 / 未验证（重要，维持 DEFER）**：
   - 本节点按任务书与验收报告要求**未替操作者投递** `/recommend` `/admin` `/seat` 或 `/radio radar` 等机器人命令主动复现必修项序列；真机回归由下一轮巡检/验收执行。
   - 新构建段 run69 修复 marker 全 0：`座位桌位节点持续被界面重绘=0`、`退避后就地重找再读=0`（DEBUG 级）、`expand_and_find_desk_snapshots=0`、`radar_timeout_page_source.xml=0`、`radio_radar_timeout=0`、`Radar page did not become ready=0`、`Error accompanying user=0`；无 `accompany_user`/雷达页触发样本。
   - **不得写「真机已修复」**：AC-P1-PROD / AC-P2-PROD / AC-LIVE / AC-CONTENTION / AC-PROD 维持 **deferred（未验证）**。下一轮应关注：下一次 `/seat`（`accompany_user`）是否无 `snapshot_desks` 二次 stale Traceback；下一次 `/radio radar` 成功则 `Playback started: mode=radio`，失败则读取 `artifacts/<run_id>/radar_timeout_page_source.xml` 与 WARNING `evidence:` 摘要定根因。
2. **快照 1 时 `status.json` 尚未写出、`state.ready=0`**：快照 1（16:33:24）距启动 88s，正处于启动扫描阶段（events 仅 `app.start` + `driver.init.start/ok` 三条 INFO）；16:33:58 起 `state.ready` 开始推进，快照 2/3 均正常。属正常启动瞬态，非故障（run68 同形）。
3. **观测窗内 1 条外部 `/seat` 命令**：16:33:59 主日志 `Silent command suppressed screen message: [16:33:59] seat ... @不约儿童~𝓨o🐏🐏`；events `command.received/dispatch/result=1/1/1`，16:34:24 `prefix=seat success=False`、`response=Failed to apply for seat, because User Macaron has no empty adjacent seat`（业务拒绝）；`queue.drain 1/1`、`command.retry=0`、锁正常释放（快照 3 `end_held=0`）、screen suppressed。可确认为**非本部署节点投递**（本节点除 `pane run w1:pB "bash ./run.sh"` 外未注入任何文本），来自房间外部/用户侧；业务拒绝无 W/E。此为快照 2 `queue_size=1` 与 `state.ready` 55s gap 的直接来源。
4. **重启后 `timers_running` 由 `false` 恢复为 `true`**：部署前 `timers_running=false` 为用户 15:15:12 `/timer stop` 的关键字操作结果；新进程按启动流程加载 33 个 timer（`Timer manager started=1`、`Loaded 33 timers` 属于启动日志），`status.json` 快照 2/3 显示 `timers_running=true`。这是重启的预期行为（run68 同形），但**不是**本节点主动恢复 timer；下一整点（17:00）Timer 是否触发及 `/radio radar` 是否成功待下一轮巡检确认（观测窗 16:31–16:36 未跨整点，`Triggering timer=0`）。
5. **主日志 `C2`（CRITICAL）**：16:35:13 `User left: 鹿晗.`、16:35:31 `User left: 哥斯拉baby`，为 `update_online_users` 正常业务 CRITICAL 日志，非异常；W/E/TB 均为 0。
6. **`state.ready` gap 55s / 20s / 18s**：均伴随外部 `/seat` 命令执行/在线用户变化；`>90=0`、`>300=0`，快照 3 状态 `InChatReady` + 双锚点。
7. **遗留物与历史 `/tmp` 文件**：远端 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml` 保持原样；未触碰历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*`、`/tmp/run68_*`（仅新增 `/tmp/run69_deploy_*` 脚本与输出）。
8. **AC-CONTENTION**：部署阶段只读少数目录/流式统计，无全量扫描；因果未验证，维持 DEFER。
9. **本地 worktree 未同步/未归档**：`run69-fix` 分支（`fix/seat-panel-stale-retry` @ `0faa49d`）未切回 main/未 `git add`/`commit`/`push` 本报告；远端 `origin/main` 已是 `8564368`。按任务书不做收尾清理（收尾节点处理）。
10. **观测窗较短（约 4m03s）且无整点 Timer**：16:31–16:36 未跨整点，`Triggering timer=0`；运行连续性待下一轮巡检确认。

---

## 5. 部署命令清单

### 5.1 本地（合并与核对）

1. 前置：`gh pr view 609 --repo forchain/UShareIPlay --json number,state,mergeable,mergeStateStatus,headRefName,headRefOid,baseRefName,commits,closingIssuesReferences,title`（OPEN / MERGEABLE / CLEAN）。
2. `gh auth switch -h github.com -u forchain`
3. `gh pr merge 609 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证"`（`MERGE_RC=0`）
4. `gh auth switch -h github.com -u OutlierChainer`（Active = `OutlierChainer` 确认）
5. 核对：`git fetch origin --prune`；`git log --oneline -3 origin/main`；`git rev-list --count 5333e03..origin/main`；`git log --oneline 5333e03..origin/main`；`git diff --stat 0faa49d origin/main`；`git ls-remote origin refs/heads/main`；`git ls-remote --heads origin refs/heads/fix/seat-panel-stale-retry`；`gh pr view 609 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`；`gh issue list --repo forchain/UShareIPlay --state open --limit 20`；`git ls-remote --tags origin 'v0.356*'`；`gh run list --repo forchain/UShareIPlay --branch main --limit 3`；`gh run list --repo forchain/UShareIPlay --limit 6 --json databaseId,displayTitle,workflowName,status,conclusion,createdAt,headBranch`。

### 5.2 远端（全部经 `herdr --machine ushare-play-103`，仅 `pane list/read/run/wait-output/process-info`）

1. 面板识别/复核：`herdr --machine ushare-play-103 pane list`（注入前复核 `terminal_title` + `cwd`）。
2. base64 上传脚本到 `w1:pA`（`printf '%s' '<b64>' | base64 -d > /tmp/run69_deploy_*.sh && chmod +x …`，md5 核对一致）：
   - `/tmp/run69_deploy_snap.sh`（8540 B，md5 `283a38d5c9cbee099a235007deb39665`）
   - `/tmp/run69_deploy_pull.sh`（1069 B，md5 `457233ebf7004555d0e7568029e7ff57`）
   - `/tmp/run69_deploy_stop.sh`（945 B，md5 `f40733b0c336006bb61dd52890dfcca3`）
3. 部署前快照：`w1:pA` → `bash /tmp/run69_deploy_snap.sh 20261221-111917-9aa6eb25 > /tmp/run69_deploy_pre.out 2>&1`
4. 拉取：`w1:pA` → `bash /tmp/run69_deploy_pull.sh > /tmp/run69_deploy_pull.out 2>&1`
5. 停旧：`w1:pA` → `bash /tmp/run69_deploy_stop.sh > /tmp/run69_deploy_stop.out 2>&1`
6. 起新：重新 `pane list` 复核 `w1:pB` 为普通 shell 后 `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`
7. 部署后快照：`w1:pA` → `bash /tmp/run69_deploy_snap.sh > /tmp/run69_deploy_post{1,2,3}.out 2>&1`（首次无参自动取最新 run 目录 `artifacts/20261221-163159-39f73f05`）
8. 回读：`w1:pA` → `wc -l /tmp/run69_deploy_{pre,pull,stop,post1,post2,post3}.out; cat /tmp/run69_deploy_{pre,pull,stop,post1,post2,post3}.out`
9. 只读核对：`w1:pA` → `grep -n '\[C\]' /home/tony/github.com/forchain/logs/UShareIPlay.log | cut -c1-200`、`grep -nE '\[(W|E)\]' …`、`head -n 25 …`、读取新 events 的 `state.ready` gap 与 `Silent command` 行（只读新 run 文件，不写）。

说明：远端脚本仅做只读快照 / `git fetch` + `git pull --ff-only` / `kill -TERM`；未用 `ssh`/`scp`/`rsync`/`herdr session attach`/`herdr pane focus`/`herdr server stop`；未改远端源码/配置/遗留物；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"`）；未投递任何机器人命令。巡检只读明确列出的旧/新两个 run 目录并流式统计 events（未将全部 events 读入内存）；快照脚本仅 `os.scandir` 选最新 run 目录，未全量 glob `artifacts/2026*`。历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*`、`/tmp/run68_*` 未覆盖/删除；本节点未启动子 agent。

---

## 6. 交付与下一轮关注点

- 合并：PR #609 → squash `8564368fc470886618cacfddc6d5593415103ff9`（tag `v0.356.2`，自动；CI run `50760498664` success 6m50s；PR Tag & Release run `50760498306` success）；PR 分支已删除；无关联 issue 需关闭。
- 部署：远端 `ushare-play-103` 已拉取 `8564368` 并重启 SharePlay（新 PIDs `11695/11722/11725` @ 16:31:56；uiautomator2 adb `11790` @ 16:32:04）；Appium 未重启（`2880692/2880695` 未变、200/ready）；部署后快照 1/2/3 基础状态健康（快照 1 启动中 `status.json` 未写出为正常瞬态；W/E/TB=0；快照 3 `status.json` 收敛 `queue_size 0`、双锚点、unlocked、party_id 一致；events 全 INFO）。
- 下一轮关注：
  1. **P1 真机回归**：`/seat`（`accompany_user`）时核对无 `snapshot_desks` 二次 stale Traceback / `Error accompanying user`；若持续重绘应看到可读扫描失败（`座位桌位节点持续被界面重绘，未能读取桌位`）而非 Traceback；
  2. **P2 真机回归**：下一整点 `keyword_15`（Timer 已随重启恢复 `timers_running: true`）或静默 `/radio radar`，成功则 `Playback started: mode=radio`，失败则读 `artifacts/<run_id>/radar_timeout_page_source.xml` 与 WARNING `evidence:` 摘要定根因；
  3. 17:00 Timer 触发与命令 success、`state.ready` gap、外部 `/seat` 类命令结果；
  4. 收尾节点统一归档本报告与 run69 制品（并处理 worktree 分支与未提交文档）。
