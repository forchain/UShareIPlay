# run66 部署报告（验收 GO → ADB 闸门通过 → squash 合并 e3f8145 → herdr 部署 → 部署后复核）

- Run id：`run_4b5ddb186f80`；轮次：run66（2026-12-21 CST）。
- 本节点：部署 worker，task `task_15d562f0323a` / dispatch `ctx_b2b5bfe119f0`。
- 上游验收：[run66-accept-report.md](./run66-accept-report.md) —— 总判定 **PASS-with-DEFER（PASS；passed 15 / deferred 3 / PR-scope failed 0）**，建议 **GO（条件性）**：PR #607 可 squash 合并；**部署前须通过 ADB 设备链路健康闸门**；部署后复核 AC-LIVE / AC-PROD。
- 被测 PR：**#607** `fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`（https://github.com/forchain/UShareIPlay/pull/607；2 提交 `b592034` + `93ddf9b`，squash 合并）。
- 合并结果：squash 单提交 **`e3f814592f78e2a6c4927d9aa035f3ff929bf200`**，自动 tag **`v0.354.2`**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`；新 events run `artifacts/20261221-012522-095e1a05/`。
- 参考：[run65-deploy-report.md](./run65-deploy-report.md)、[run66-accept-report.md](./run66-accept-report.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 前置闸门 | 验收 **PASS-with-DEFER → 条件性 GO**；**ADB 健康闸门（部署前、最高优先级）通过**：两台设备带超时探活均 `rc=0`；Appium 200/`ready:true`；旧构建已于 01:14:24 恢复（attempt 5 `driver.reinit.ok`），部署前 `status.json` 与 `state.ready` 持续更新 |
| squash 合并 | `gh` 切 `forchain` → `gh pr merge 607 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）"` → **MERGED** `2026-12-20T17:20:47Z`（2026-12-21 01:20:47 CST）；合并后切回 `OutlierChainer` |
| 合并核对 | `ef088d2..origin/main` 仅 **1** 个提交 `e3f8145`；`git diff --stat 93ddf9b origin/main` 为空（PR head 树 = 合并树）；`origin/main` = `git ls-remote origin refs/heads/main` = PR `mergeCommit` = `e3f814592f78e2a6c4927d9aa035f3ff929bf200`；远端分支 `fix/occupied-seat-screen-message-defer` 已删除 |
| 自动 tag | **`v0.354.2`** → `e3f8145`（CI 自动打；`git ls-remote --tags origin 'v0.354*'` 确认 `v0.354.2^{} = e3f8145…`）；**未手工造 tag** |
| issue 关闭 | **无需关闭**：`closingIssuesReferences=[]`；PR 正文无 `Closes`；`gh issue list --repo forchain/UShareIPlay --state open` 为空 → 未调用 `gh issue close` |
| 部署前快照（01:23:23–25 CST） | HEAD `894e6185` / tag `v0.353.2`；SharePlay 旧 PIDs `3905043/3905078/3905081`；Appium `2880692/2880695` 200/ready v2.13.1；adb 双设备探活 `rc=0`（77ms / 114ms）；主日志 1401 行 / 131214 B / mtime 01:22:02（W15 E4 TB0，E 全为 01:10–01:13 ADB 链路历史）；旧 events 17124 条；`room_state.json` sha256 `71a68c…` |
| 远端拉取（01:24:40–45 CST） | `PULL_RC=0`；`HEAD_BEFORE=894e6185` → `HEAD_AFTER=e3f81459`；tag `v0.354.2`；` M appium.sh`、`?? 200/260/300` 保持原样；Appium 200；adb 双设备探活 `rc=0` |
| 停旧 / 起新 | 旧三件套 `3905043/3905078/3905081` 于 01:24:56–58 逐一 `kill -TERM`（rc=0，无 `-9`）→ `REMAINING=[]`；服务面板 `w1:pB` 执行 `bash ./run.sh` 起新服务 **`3953686`**（01:25:20）/ **`3953714`**（01:25:21）/ **`3953717`**（01:25:21） |
| Appium | 预检、拉取、停止、启动、快照 1–4 全程 PIDs `2880692/2880695` 未变、HTTP 200/`ready:true` v2.13.1 → **未重启、未执行 `./appium.sh`** |
| 部署后快照 1（01:26:48 CST） | HEAD `e3f8145` / tag `v0.354.2`；新 PIDs；Appium 200/ready（原 PID）；adb 探活 `rc=0`；主日志 158 行 / 13239 B（W0 **E1 TB1**）；`logger 设置完成=2`、`Application stopped=0`；`status.json` `InChatReady` + 双锚点 + unlocked + queue 0 + party FM15321640；events 6 条全 INFO；**外部控制台 `!stop` 已于 01:25:46 暂停运行时** |
| 部署后快照 2（01:29:13 CST，+146s） | 外部 `!stop` 于 01:28:34 解除（暂停 168s），01:28:44 driver reinit；PIDs/Appium/adb 同上；主日志 172 行 / 14301 B（W0 E1 TB1，仍为 01:25:52 单条）；`status.json` 同上；events 13 条全 INFO，`state.ready=2`（gap 174s=外部暂停空窗） |
| 部署后快照 3（01:31:01 CST，+108s） | HEAD/PIDs/Appium/adb 同上；主日志 257 行 / 21849 B（W0 E1 TB1）；`ui_lock` 7/7 平衡（`end_held=0`）；`status.json` `InChatReady` + 双锚点 + unlocked + queue 0 + party FM15321640；events 102 条全 INFO，`state.ready=29`（last 01:31:02），真实用户 `/seat` 业务拒绝 1 条 INFO；AC-LIVE 三签名全 0 |
| 部署后附加快照 4（01:33:27 CST，+146s） | PIDs/Appium/adb 同上；主日志 257 行（无行为触发日志暂停增长，mtime 01:30:19）；events 348 条全 INFO，`state.ready=111`（last 01:33:26，max gap 174s 仅来自外部暂停，`>300=0`）；`status.json` ts 01:33:26 同前；无新 W/E/TB |
| AC-LIVE | **未触发 / 未验证**（部署后窗口 `message.dispatch.screen=0`、`cannot find input box entry after one retry=0`、`input_box_entry ... not found within 10 seconds=0`、无 `Cannot seat ...` 样本）；**不宣称「已修复」**。ADB 链路在新 run 中 `driver.reinit.error=0` / `recovery.failed=0`，探活全 `rc=0`，`status.json` ts 持续更新 |
| AC-PROD | `state.ready` gap：仅 01:25:52→01:28:46 的 174s 外部 `!stop` 暂停空窗（`>300=0`）；`ui_lock` 7/7、`chat_backfill` 2/2、`over/under=0`；`Application stopped=0`；events 非 INFO=0；**异常**：主日志 W0 / E1 / TB1（01:25:52 启动座位重扫 stale `userRoot`，与外层 `!stop` 暂停同刻，已知历史模式、单次、锁已释放、后续无复发） |
| 遗留物 | 远端 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样（快照 1–4 一致）；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*` |

---

## 1. 部署前 ADB 健康闸门（最高优先级）

### 1.1 闸门步骤与结果（远端 01:18:54–55 CST，全部在 herdr 面板内读取/执行）

1. **Appium 面板**（`w1:p1`，标题 `./appium.sh`，cwd 仓库）：
   - `pane process-info --pane w1:p1`：`/bin/bash ./appium.sh` PID `2880692`（Dec 17 22:08:50）、`node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload` PID `2880695`（Dec 17 22:08:50）；均在运行。
   - `w1:p1` 面板只读输出显示 Appium 正在处理 `execute/sync` 200 与 `/source` 请求（正常轮询）。
   - 仓库 shell `curl http://127.0.0.1:4723/status`：**HTTP 200**，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`，`TIME_TOTAL=0.004359`。
2. **设备链路探活**（仓库 shell，带超时；不只依赖 `adb devices` 列表）：
   - `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。
   - `timeout 15 adb -s emulator-5554 shell echo ok` → **`rc=0 elapsed_ms=79 out=ok`**。
   - `timeout 20 adb -s goldens-galaxy-note9.tail70818.ts.net:5555 shell echo ok` → **`rc=0 elapsed_ms=88 out=ok`**。
3. **恢复路径**：
   - 运维/设备侧在验收到部署之间已自行恢复：旧 run `20261220-220429-da1c68d2` 在 01:13:24 attempt 5 启动后，**01:14:24 `driver.reinit.ok`（duration 60684ms）→ `recovery.reinitialized`（elapsed_s=60.69）→ `recovery.retry`**，随后 `_on_driver_reinit` 传播；主日志不再新增 `初始化 Appium Remote Driver 失败`（E 停在 4 条，最后一条 01:13:24）。
   - 01:18:54 `status.json` ts=`2026-12-21T01:18:54+08:00`、`state.ready` last=`01:18:54`，持续更新；`/status` 200/ready；双设备探活 `rc=0`。
   - **本次未执行 `adb connect` / `adb reconnect`、未重启 Appium、未重启旧服务**（无需恢复写操作）。
4. **闸门结论**：**PASS** —— ADB 设备链路已恢复且健康，进入合并与部署。
   - 备注：合并后在 01:20:15–01:21:46 又出现一次外部控制台 `!stop` 暂停/恢复（旧构建，主日志 `[C]_console_input`），造成 `state.ready` 108s 空窗（01:20:14→01:22:02）；01:21:57 `driver.reinit.ok`（10469ms）成功；01:23:23 部署前快照确认 `status.json` 当前、双设备探活 `rc=0`、`ui_lock` 74/74 平衡。该暂停非设备链路故障。

### 1.2 部署前旧构建 ADB 故障与恢复证据（供对照）

- 故障窗口：01:09:06 `driver.reinit.start` → 01:13:24 attempt 4 error；旧 run events 合计 `driver.reinit.start=7 / ok=3 / error=4`、`recovery.reinitialized=3 / failed=4 / retry=3`；主日志 E=4（01:10:12、01:11:15、01:12:18、01:13:24，`初始化 Appium Remote Driver 失败`）；`state.ready` 最大 gap 253s（01:10:12→01:14:25）。
- 恢复点：01:14:24 attempt 5 `driver.reinit.ok`；01:21:46 外部 `!stop` 恢复触发 reinit，01:21:57 `driver.reinit.ok`（10.5s）；01:23:23 快照 `status.json` 当前（`InChatReady` + 双锚点 + unlocked + queue 0 + party FM15321640）。
- 归因：ADB/无线设备链路超时（环境/设备链路），非 PR #607 回归（当时修复尚未部署）。

---

## 2. 合并（squash 单提交）

### 2.1 合并前核对

- 验收报告 §0/§4：总判定 **PASS-with-DEFER（PASS）**、passed 15 / deferred 3 / PR-scope failed 0，明确 **GO（条件性）**；ADB 闸门已通过（§1）。
- PR #607：`state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、base `main`（`ef088d2`）、head `fix/occupied-seat-screen-message-defer` `93ddf9b`（2 提交：`b592034` 代码 + `93ddf9b` 修复报告）；CI `Test pass 5m50s`。
- 无关联 issue：`closingIssuesReferences=[]`；PR 正文无 `Closes`。

### 2.2 账号切换与合并

- `origin` = `https://github.com/forchain/UShareIPlay` → `forchain`。
- 合并前 `gh auth status`：Active = `OutlierChainer`。
- `gh auth switch -h github.com -u forchain`（`SWITCH_TO_FORCHAIN_RC=0`，Active = `forchain`）。
- 执行：`gh pr merge 607 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）"`（`MERGE_RC=0`）。
- 合并后切回：`gh auth switch -h github.com -u OutlierChainer`（`SWITCH_BACK_RC=0`；`gh auth status` 确认 Active = `OutlierChainer`）。

### 2.3 合并后核对（squash 单提交证据）

- `git fetch origin --prune`：`ef088d2..e3f8145 main -> origin/main`；`- [deleted] origin/fix/occupied-seat-screen-message-defer`。
- `git log --oneline -1 origin/main` = `e3f8145 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`。
- `git rev-list --count ef088d2..origin/main` = **1**；`git log ef088d2..origin/main --oneline` 仅 1 行（PR 的 2 个提交压成 1 个）。
- `git diff --stat 93ddf9b origin/main` 为空（PR head 树 = squash 合并树）。
- `git ls-remote origin refs/heads/main` = `e3f814592f78e2a6c4927d9aa035f3ff929bf200`。
- `gh pr view 607 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`：`state=MERGED`、`mergedAt=2026-12-20T17:20:47Z`（01:20:47 CST）、`mergeCommit.oid=e3f814592f78e2a6c4927d9aa035f3ff929bf200`、`closingIssuesReferences=[]`。
- 远端分支 `fix/occupied-seat-screen-message-defer` 已删除（`git ls-remote --heads origin …` 无输出）。
- 自动 tag：`git ls-remote --tags origin 'v0.353*' 'v0.354*'` → `v0.354.2 = 1a17930…`，peel `v0.354.2^{} = e3f814592f78e2a6c4927d9aa035f3ff929bf200`；远端 `git tag --points-at HEAD` = `v0.354.2`。

### 2.4 issue 关闭

- `gh pr view 607 --json closingIssuesReferences` = `[]`；PR 正文无 `Closes` 行。
- `gh issue list --repo forchain/UShareIPlay --state open --limit 20` 输出为空。
- **本轮无关联 issue**，未调用 `gh issue close`。

---

## 3. 部署过程（herdr machine `ushare-play-103`）

面板实时识别（每次注入前 `herdr --machine ushare-play-103 pane list` 复核 `terminal_title` + `cwd`）：

- `w1:p1` 标题 `./appium.sh`、cwd 仓库（Appium 面板，仅 `pane read`/`pane process-info`，**未注入任何文本**）
- `w1:pB` 标题 `bash ./run.sh` → 停止旧服务后变为普通 shell 提示符（服务面板；**仅**通过 `pane run w1:pB "bash ./run.sh"` 注入一次）
- `w1:pA` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（仓库 shell，唯一脚本注入目标）
- 其余 `w1:p5`/`w1:pC` logs、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` sqlite_web、`w1:p9` 仓库 shell、`w2:p1` ChainerTrader：未触碰。

纪律：全程未用 `ssh`/`scp`/`rsync`/`herdr session attach`/`herdr pane focus`/`herdr server stop`；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"`）；未修改远端源码/配置；遗留物 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 保持原样；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`；未投递任何机器人命令或聊天消息。

脚本均 base64 上传到 `w1:pA`：
- `/tmp/run66_deploy_gate.sh`（3295 B）→ `/tmp/run66_deploy_gate1.out`
- `/tmp/run66_deploy_snap.sh`（8090 B）→ `/tmp/run66_deploy_{pre,post1,post2,post3,post4}.out`
- `/tmp/run66_deploy_pull.sh`（1069 B）→ `/tmp/run66_deploy_pull.out`
- `/tmp/run66_deploy_stop.sh`（945 B）→ `/tmp/run66_deploy_stop.out`
输出落 `.out` 文件，分块回读。

### 3.1 部署前快照（远端 01:23:23–25 CST）

- HEAD `894e6185d788f8c0967fbf1bd41abfb31e9ff707`（main，tag `v0.353.2`）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay 旧进程：`3905043`（`bash ./run.sh`，12-20 22:04:24）/ `3905078`（`uv run ushareiplay`，22:04:26）/ `3905081`（`python3 …/bin/ushareiplay`，22:04:26）；uiautomator2 adb 子进程 `3952397`（01:21:50）。
- Appium：`2880692` / `2880695`（Dec 17 22:08:50）；`/status` HTTP 200 `ready:true` v2.13.1（0.010152s）。
- adb：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；探活 `rc=0`（77ms / 114ms）。
- 主日志 `../logs/UShareIPlay.log`：1401 行 / 131214 B / mtime 01:22:02；分级 `D543 I708 NONE97 C34 W15 E4`；`Traceback=0`；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=4`、`_on_driver_reinit=3`、`初始化 Appium Remote Driver 失败=4`、`cannot find input box entry after one retry=2`、`input_box_entry not found within 10 seconds=4`（均旧构建历史）；W/E 19 条含 01:10–01:13 ADB 事故 E×4。
- 锁：`ui_lock` acq74 / rel74 / `end_held=0` / over0 / under0；`chat_backfill` 16/16；`LOCK_WE=8`、`LOCK_C=22`、`TB_IN_LOCK=0`。
- 旧 events `artifacts/20261220-220429-da1c68d2/`：total 17124（INFO 17111 / ERROR 8 / WARNING 5）；`driver.request_timeout=0`；`driver.reinit.start/ok/error=7/3/4`；`recovery.reinitialized/failed/retry/retry_failed/no_retry=3/4/3/0/0`；`state.ready=5658`（last 01:23:23，gap max 253s，`>90=2`、`>300=0`）；`state.snapshot=5672`（双锚点 5658 / 仅 input_box 5 / 空 9）；`command.received/dispatch/result=15/15/15`（12 ok / 3 业务拒绝）；`queue.drain 11/11`；`message.dispatch.screen=12`（10 true / 2 false，旧构建 22:53:41、22:54:24）；`message.dispatch.suppressed=30`。
- `status.json`（ts 01:23:23）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`pipeline.queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`、`qqmusic_ui_state=Unknown`。
- `data/room_state.json`：27 B，mtime 12-20 10:23:36，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，内容 `{"expected_party_id": null}`。
- `chat.log`：160 行 / 12544 B / mtime 01:14:55；`config.local.yaml` 2258 B / 12-15 23:52:03；`config.yaml:719 http_timeout: 90`。

### 3.2 拉取新构建（远端 01:24:40–45 CST）

- `git fetch origin` + `git pull --ff-only origin main`：`FETCH_RC=0`、`PULL_RC=0`；`HEAD_BEFORE=894e6185d788f8c0967fbf1bd41abfb31e9ff707` → `HEAD_AFTER=e3f814592f78e2a6c4927d9aa035f3ff929bf200`；`TAG_POINTS_AT=v0.354.2`。
- `git log --oneline -3` 首行 `e3f81459 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未 reset/checkout/stash/clean）。
- 拉取后 Appium HTTP 200 `ready:true`；adb 双设备探活 `rc=0`（`out=ok`）。

### 3.3 停止旧 SharePlay 服务（远端 01:24:56–58 CST）

- `TARGET_PIDS=3905043 / 3905078 / 3905081`，逐一 `kill -TERM`（rc=0，无 `-9`）。
- 轮询确认 `EXITED after ~2s`、`REMAINING=[]`、`PS CHECK: NONE`。
- 停止后 Appium 仍 HTTP 200 `ready:true`（PIDs 未变）。

### 3.4 启动新构建（服务面板 `w1:pB`，远端 01:25:20–21 CST）

- 停止后重新 `pane list`：`w1:pB` 标题变为 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（普通 shell）。
- `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`。
- 新进程（快照 1–4 确认 PIDs 稳定）：
  - `3953686`（`bash ./run.sh`，01:25:20）
  - `3953714`（`uv run ushareiplay`，01:25:21）
  - `3953717`（`python3 …/bin/ushareiplay`，01:25:21）
  - uiautomator2 adb 子进程 `3953776`（01:25:25）→ 恢复重初始化后 `3954614`（01:28:38）
- 新 events run：`artifacts/20261221-012522-095e1a05/`（`app.start`、`driver.init.start/ok`，01:25:22 起）。

### 3.5 部署后快照 1–4（间隔 ≥1 分钟）

间隔：pre→post1（启动后约 87s）；post1→post2 = 146s；post2→post3 = 108s；post3→post4 = 146s。

| 项 | 部署前（01:23:23） | 快照 1（01:26:48） | 快照 2（01:29:13） | 快照 3（01:31:01） | 附加快照 4（01:33:27） |
|---|---|---|---|---|---|
| HEAD / 分支 | `894e6185` / main | `e3f81459` / main | 同 | 同 | 同 |
| tag | `v0.353.2` | `v0.354.2` | `v0.354.2` | `v0.354.2` | `v0.354.2` |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同（未动） | 同（未动） | 同（未动） | 同（未动） |
| SharePlay PIDs（启动） | `3905043/3905078/3905081` @ 22:04:24–26 | `3953686/3953714/3953717` @ 01:25:20–21 | 同 | 同 | 同 |
| uiautomator2 adb PID | `3952397` @ 01:21:50 | `3953776` @ 01:25:25 | `3954614` @ 01:28:38 | 同 | 同 |
| Appium PIDs / 状态 | `2880692/2880695`，200/ready v2.13.1 | 同（未变），200/ready | 同，200/ready | 同，200/ready | 同，200/ready |
| adb 双设备 | `emulator-5554 device`、无线 `…:5555 device` | 同 | 同 | 同 | 同 |
| adb 探活（emulator / 无线） | `rc=0` 77ms / `rc=0` 114ms | `rc=0` 138ms / `rc=0` 132ms | `rc=0` 74ms / `rc=0` 101ms | `rc=0` 145ms / `rc=0` 213ms | `rc=0` 66ms / `rc=0` 93ms |
| 主日志行 / 字节 / mtime | 1401 / 131214 / 01:22:02 | 158 / 13239 / 01:25:52 | 172 / 14301 / 01:29:13 | 257 / 21849 / 01:30:19 | 257 / 21849 / 01:30:19 |
| 主日志分级 | D543 I708 NONE97 C34 **W15 E4** | D11 I75 C2 NONE69 **W0 E1** | D15 I83 C4 NONE69 **W0 E1** | D56 I119 C4 NONE77 **W0 E1** | 同快照 3 |
| 主日志 Traceback | 0 | **1**（01:25:52 stale） | 1（同） | 1（同） | 1（同） |
| `Application stopped` | 0 | 0 | 0 | 0 | 0 |
| `logger 设置完成` | 2 | 2 | 2 | 2 | 2 |
| `toggle_paused` / `paused by !stop` | 4 / 0 | 1 / 1 | 2 / 1 | 2 / 1 | 2 / 1 |
| `_on_driver_reinit` / `初始化失败` | 3 / 4 | 0 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| `ui_lock` | acq74 / rel74 / held0（over0 under0） | acq1 / rel1 / held0 | acq2 / rel1 / held1（启动重扫中） | **acq7 / rel7 / held0**（over0 under0） | **acq7 / rel7 / held0** |
| `chat_backfill` | 16/16 | 0/0 | 0/0 | 2/2 | 2/2 |
| `LOCK_WE`/`LOCK_C`/`TB_IN_LOCK` | 8 / 22 / 0 | 1 / 2 / 1 | 1 / 2 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |
| AC-LIVE 计数：`cannot find input box entry after one retry` | 2（旧） | 0 | 0 | 0 | 0 |
| AC-LIVE 计数：`input_box_entry not found within 10 seconds` | 4（旧） | 0 | 0 | 0 | 0 |
| `status.json` ts / 状态 | 01:23:23 `InChatReady`、双锚点、unlocked、queue0、FM15321640×2、timers true | 01:25:52 同 | 01:28:46 同 | 01:31:02 同 | 01:33:26 同 |
| events run | `20261220-220429-da1c68d2`（旧） | `20261221-012522-095e1a05`（新） | 同 | 同 | 同 |
| events total / 级别 | 17124（INFO 17111 / E8 / W5） | 6（全 INFO） | 13（全 INFO） | **102（全 INFO）** | **348（全 INFO）** |
| events `state.ready` | 5658（last 01:23:23） | 1（last 01:25:52） | 2（last 01:28:46） | 29（last 01:31:02） | **111（last 01:33:26）** |
| `state.ready` gap | max 253s（旧事故）；>300=0 | — | max 174s（外部暂停）；>300=0 | max 174s；>30=2 / >90=1 / >300=0 | max 174s；>30=2 / >90=1 / >300=0 |
| `state.snapshot` 锚点 | 双 5658 / 单 5 / 空 9 | 双 1 | 双 2 | 双 29 / 空 1（共 30） | 双 111 / 空 1（共 112） |
| `driver.reinit.start/ok/error` | 7 / 3 / 4 | 0 / 0 / 0 | 1 / 1 / 0 | 1 / 1 / 0 | 1 / 1 / 0 |
| `recovery.reinitialized/failed/retry` | 3 / 4 / 3 | 0 / 0 / 0 | 1 / 0 / 1 | 1 / 0 / 1 | 1 / 0 / 1 |
| `driver.request_timeout` | 0 | 0 | 0 | 0 | 0 |
| `command.received/dispatch/result` | 15/15/15（12 ok / 3 拒） | 0/0/0 | 0/0/0 | 1/1/1（0 ok / 1 业务拒） | 1/1/1（同） |
| `queue.drain.start/end` | 11/11 | 0/0 | 0/0 | 1/1 | 1/1 |
| `message.dispatch.screen`（sent true/false） | 12（10 / 2，旧） | 0 | 0 | 0 | 0 |
| `message.dispatch.suppressed` | 30 | 0 | 0 | 2 | 2 |
| events 非 INFO | 13 | 0 | 0 | 0 | 0 |
| `chat.log` | 160 行 / 12544 B / 01:14:55 | 160 / 12544 / 01:14:55 | 160 / 12544 / 01:14:55 | 8 / 602 / 01:30:14 | 8 / 602 / 01:30:14 |
| `room_state.json` | 27 B / `71a68c…` / 12-20 10:23:36 | 同 | 同 | 同 | 同 |

### 3.6 部署后快照 3/4 细项

- 新 HEAD `e3f814592f78e2a6c4927d9aa035f3ff929bf200` = tag `v0.354.2`；SharePlay 新 PIDs `3953686/3953714/3953717` 未变；Appium 原 PIDs `2880692/2880695` 未变且 200/ready v2.13.1。
- `status.json`（快照 3 ts `01:31:02+08:00`，快照 4 ts `01:33:26+08:00`）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`pipeline.queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`、`qqmusic_ui_state=Unknown`。
- 锁：快照 3/4 `ui_lock` acq7 / rel7 / `end_held=0` / over0 / under0；`chat_backfill` 2/2；`LOCK_WE=1`、`LOCK_C=2`、`TB_IN_LOCK=1`（均来自 01:25:52 单条 E）。
- events（快照 4，348 条全 INFO）：`app.start=1`、`driver.init.start/ok=1/1`、`driver.request_timeout=0`、`driver.reinit.start/ok/error=1/1/0`、`recovery.reinitialized=1 / failed=0 / retry=1 / retry_failed=0 / no_retry=0`、`state.ready=111`、`state.snapshot=112`（双锚点 111 / 空 1）、`command.received/dispatch/result=1/1/1`、`command.retry=0`、`queue.enqueue=0`、`queue.drain.start/end=1/1`、`message.dispatch.screen=0`、`message.dispatch.suppressed=2`、`automation.post_party_create.signal=111`、`fired=0`、`nonINFO_events=0`。
- 真实用户链路：01:30:02 一条真实用户 `/seat` 命令被接收并执行，`command.result` `success:false`（业务拒绝 `User Macaron has no empty adjacent seat`，level INFO），`queue.drain` 1/1、锁正常释放；无 W/E。
- 主日志在快照 3→4 保持 257 行（mtime 01:30:19）：期间无行为触发日志（符合日志静默策略）；存活以 events 102→348、`state.ready` 29→111、`status.json` ts 01:31:02→01:33:26 佐证。
- `room_state.json` sha256 `71a68c…` 未变；`config.yaml:719 http_timeout: 90`；`config.local.yaml` 2258 B / 12-15 23:52:03 未变。

---

## 4. AC-LIVE / AC-PROD 复核

### 4.1 AC-LIVE（PR #607 修复真机路径）

| 指标 | 部署后窗口（快照 1–4） | 结论 |
|---|---|---|
| `message.dispatch.screen` 中 `sent:false` | **0**（该事件总数 0） | 无触发样本 |
| `cannot find input box entry after one retry, message not sent` | **0** | 无触发样本 |
| `wait_for_element_clickable … input_box_entry … not found within 10 seconds` | **0**（`input_box_entry_notfound_10s=0`） | 无触发样本 |
| `Cannot seat …`（同等级占座）真机样本 | **0** | 未触发 |
| `state.ready` gap | max **174s**（01:25:52→01:28:46，来源：外部控制台 `!stop` 暂停 01:25:46→01:28:34）；`>300s=0`；其余 gap 均正常（`>30` 共 2 次含该暂停） | 无 44–45s P2-C 遮挡空窗可归因；暂停空窗为外部操作 |
| ADB 链路 | 新 run `driver.reinit.error=0`、`recovery.failed=0`、`driver.request_timeout=0`；快照 1–4 双设备探活全 `rc=0`；`status.json` ts 持续更新（01:25:52→01:28:46→01:31:02→01:33:26） | 链路恢复且稳定 |

**结论：AC-LIVE = 未触发 / 未验证。** 该缺陷需同等级/低等级用户返房到已占座位才会触发，部署后观察窗口内无该场景样本；**不得写「已修复」**。下一轮巡检/复核按首个真实 `Cannot seat ...` / `message.dispatch.screen` 样本核对 `sent:true`、无 `cannot find input box entry after one retry`、无 `input_box_entry … not found within 10 seconds` 成簇、`state.ready` 无对应 44–45s 遮挡空窗。

### 4.2 AC-PROD（部署后运行态基础项）

| 项 | 结果 | 结论 |
|---|---|---|
| `state.ready` gap | max 174s（外部 `!stop` 暂停，`>300=0`）；无外部暂停时正常推进（快照 3→4 `state.ready` 29→111） | 通过（附外部暂停说明） |
| `ui_lock` / `chat_backfill` 平衡 | `ui_lock` 7/7、`end_held=0`、over0/under0；`chat_backfill` 2/2 | 通过 |
| `Application stopped` | 0（快照 1–4） | 通过 |
| events 非 INFO | 0（348 条全 INFO） | 通过 |
| 主日志 W/E/TB | 快照 1–4 均 **W0 / E1 / TB1**（同一单条 01:25:52 `expand_rescan_and_collapse` stale `userRoot`，见 §5-1） | **异常（已知历史瞬态，非 PR 回归）** |
| `status.json` | `InChatReady` + 双锚点 + `ui_lock=unlocked` + `queue_size=0` + `party_id_current=party_id_target=FM15321640` + `timers_running=true` | 通过 |
| `logger 设置完成` / `Application stopped` | 2 / 0 | 通过 |
| 遗留物 / `room_state.json` / `config` | ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 均未变 | 通过 |
| 业务拒绝样本 | `/seat` `User Macaron has no empty adjacent seat`（success=false，INFO） | 正常业务分支 |

---

## 5. 异常、瞬态与未验证项

1. **外部控制台 `!stop` 暂停（部署后窗口，最重要）**：
   - 新构建启动后 25s（01:25:46）服务面板 stdin（`_console_input:173`）收到 `!stop` → `toggle_paused: paused: True`、`Timer manager paused`，运行时于 01:25:52 停止事件处理（`_process_events_once:721 - Stopping event processing: runtime is paused by !stop`）。
   - 01:28:34 控制台再次收到 `!stop` → `paused: False`、`Timer manager resumed`；01:28:44 `_on_driver_reinit:527 - Driver reinitialized and propagated to subscribers`（events `driver.reinit.start/ok=1/1`，`recovery.reinitialized=1`）；01:28:46 恢复 `state.ready`。
   - 影响：暂停约 168s；`state.ready` gap 01:25:52→01:28:46 = **174s**（`>90=1`，`>300=0`）；快照 1 `status.json` ts 停在 01:25:52、events 仅 6 条、主日志停在 158 行。
   - 来源：`_console_input` 读取服务面板 stdin（见 `bootstrap/runtime_loop.py`）；部署前旧构建亦出现同类外部 `!stop` 切换（01:20:15→01:21:46，108s 空窗）。本节点未向任何面板注入普通文本（仅 `w1:pB` 注入 `bash ./run.sh`），该暂停由外部输入触发，非本部署节点操作。
   - 处置：未干预运行时暂停状态（按铁律不向服务面板注入文本），继续只读快照观察；01:28:34 外部恢复后状态收敛。
2. **启动期 `expand_rescan_and_collapse` stale `userRoot`（E + Traceback ×1，已知历史瞬态）**：
   - 01:25:52 主日志 `[E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback` → `use_cases.py:750` → `_scan_all_rows_expanded:664` → `seat_panel_driver.py:215/162/186` → `seat_panel_reader.py:202 _desk_bounds` → `StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`。
   - 直接背景：01:25:34 专注人数背离触发 seat panel 展开重扫（`ui_lock acquired: seat_expansion`）；01:25:46 外部 `!stop` 暂停恰逢 UI 重绘（01:25:52 `snapshot_desks:166 座位桌位节点已被界面重绘顶掉，就地重找后重读`）；外层捕获返回 False、01:25:52 `ui_lock released: seat_expansion`；01:28:48 恢复后重扫正常并于 01:29:29–30 成功结束。
   - 与 PR #607 关系：合并 diff 仅改 `use_cases.py` `_handle_occupied_seat` 的消息发送时机（+ `tests/test_seat_check.py`、修复报告），未触及 `expand_rescan_and_collapse`/`_scan_all_rows_expanded`/`seat_panel_reader`；历史 run36/41/42/43/46/56/57/59/60 均记录过同签名（操作员 `!stop` 暂停与座位重扫交叉导致，单次自愈、锁释放）。**判定：已知历史瞬态 + 外部暂停交叉，非 PR #607 回归；快照 2–4 无复发。**
   - 影响记录：主日志 W0 / **E1 / TB1**（因此部署后主日志 W/E/TB 未达到 0 基线）；`LOCK_WE=1`、`LOCK_C=2`、`TB_IN_LOCK=1`；events 仍全 INFO（该错误未落 events）。
3. **主日志在快照 3→4 不增长**：257 行 / 21849 B / mtime 01:30:19 → 01:33:27 未变。原因为 01:30:19 后无行为触发日志（符合日志静默策略）；同时 events 102→348、`state.ready` 29→111、`status.json` ts 01:31:02→01:33:26 持续更新，服务存活正常。
4. **部署后旧 events/main log 与 chat.log 段切换**：新 run `artifacts/20261221-012522-095e1a05/`；主日志重启后为新段（158→257 行，旧基线段 1401 行已截断/覆盖，与 run63/run65 部署一致）；`chat.log` 在快照 3 起为新文件 8 行 / 602 B。历史证据以 §3.1 部署前快照为准。
5. **真机修复路径未验证（AC-LIVE）**：见 §4.1；缺陷难复现，部署后无 `Cannot seat ...`/`message.dispatch.screen` 样本；不得写「真机已修复」。Tier 3 未验证项（资料卡关闭到输入框可点击真机时序、另两条延后分支真机样本）同样未验证。
6. **Timer 运行态**：重启后 `timers_running=true`（`Loaded 33 timers on startup`、`Timer manager started`）；期间外部 `!stop` 暂停/恢复后仍 true；未代发 `/timer start`、`/timer stop`。
7. **报告状态**：本报告写入 `run66-fix` worktree 的 `docs/patrol/run66-deploy-report.md`，**未 `git add`/`commit`/`push`**（按任务书交由收尾节点统一归档）；未做收尾清理。

---

## 6. 部署命令清单

### 6.1 本地（合并与核对）

1. 前置：`git fetch origin --prune`；`gh pr view 607 --repo forchain/UShareIPlay --json state,mergeable,mergeStateStatus,headRefName,headRefOid,baseRefName,commits,closingIssuesReferences`。
2. `gh auth switch -h github.com -u forchain`
3. `gh pr merge 607 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）"`
4. `gh auth switch -h github.com -u OutlierChainer`（最后确认 Active = `OutlierChainer`）
5. 核对：`git fetch origin --prune`；`git log --oneline -1 origin/main`；`git rev-list --count ef088d2..origin/main`；`git log ef088d2..origin/main --oneline`；`git diff --stat 93ddf9b origin/main`；`git ls-remote origin refs/heads/main`；`git ls-remote --heads origin refs/heads/fix/occupied-seat-screen-message-defer`；`gh pr view 607 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`；`gh issue list --repo forchain/UShareIPlay --state open --limit 20`；`git ls-remote --tags origin 'v0.353*' 'v0.354*'`。

### 6.2 远端（全部经 `herdr --machine ushare-play-103`，仅 `pane list/read/run/process-info`）

1. 面板识别/复核：`herdr --machine ushare-play-103 pane list`（每次注入前核对 `terminal_title` + `cwd`）；`pane process-info --pane w1:p1`；`pane read w1:p1`（只读 Appium 面板）。
2. base64 上传脚本到 `w1:pA`：
   - `/tmp/run66_deploy_gate.sh`（3295 B）
   - `/tmp/run66_deploy_snap.sh`（8090 B）
   - `/tmp/run66_deploy_pull.sh`（1069 B）
   - `/tmp/run66_deploy_stop.sh`（945 B）
3. ADB 闸门：`w1:pA` → `bash /tmp/run66_deploy_gate.sh > /tmp/run66_deploy_gate1.out 2>&1`
4. 部署前快照：`w1:pA` → `bash /tmp/run66_deploy_snap.sh 20261220-220429-da1c68d2 > /tmp/run66_deploy_pre.out 2>&1`
5. 拉取：`w1:pA` → `bash /tmp/run66_deploy_pull.sh > /tmp/run66_deploy_pull.out 2>&1`
6. 停旧：`w1:pA` → `bash /tmp/run66_deploy_stop.sh > /tmp/run66_deploy_stop.out 2>&1`
7. 起新：`herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`（注入前复核 `w1:pB` 为普通 shell、cwd 仓库）
8. 部署后快照：`w1:pA` → `bash /tmp/run66_deploy_snap.sh > /tmp/run66_deploy_post{1,2,3,4}.out 2>&1`
9. 回读：`w1:pA` → `cat /tmp/run66_deploy_{gate1,pre,pull,stop,post1,post2,post3,post4}.out`

说明：远端脚本仅做只读快照 / `git fetch` + `git pull --ff-only` / `kill -TERM`；未用 `ssh`/`scp`/`rsync`、`herdr session attach`、`herdr pane focus`、`herdr server stop`；未改远端源码/配置/遗留物；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本；未投递任何机器人命令。巡检只读明确的两个 run 目录（部署前 `artifacts/20261220-220429-da1c68d2`、部署后 `artifacts/20261221-012522-095e1a05`），逐行流式统计（未将 events 全量读入内存）；快照脚本仅通过 `os.scandir` 选择最新目录名，未全量 glob `artifacts/2026*` 内容；历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*` 未覆盖/删除；本节点未启动子 agent。

---

## 7. 交付与下一轮关注点

- 合并：PR #607 → squash `e3f814592f78e2a6c4927d9aa035f3ff929bf200`（tag `v0.354.2`）已在 main；PR 分支已删除；无关联 issue 需关闭。
- 部署：远端 `ushare-play-103` 已拉取 `e3f8145` 并重启 SharePlay（新 PIDs `3953686/3953714/3953717`）；Appium 未重启（PIDs `2880692/2880695` 未变）；部署后 4 次快照基础状态健康（除外部 `!stop` 暂停与单条已知 stale E/TB 外全绿）。
- 下一轮巡检关注：
  1. 首个真实 `Cannot seat ...` / `message.dispatch.screen` 样本（AC-LIVE）；确认 `sent:true`、无 `cannot find input box entry after one retry`、无 `input_box_entry … not found within 10 seconds` 成簇、`state.ready` 无 44–45s 遮挡空窗；
  2. 外部控制台 `!stop` 暂停/恢复是否复发（尤其启动/重扫期间）；关注 `expand_rescan_and_collapse` stale `userRoot` 是否再次出现；
  3. ADB 无线设备链路（`goldens-galaxy-note9…:5555`）是否稳定、无 `driver.reinit.error`/`recovery.failed` 新增；
  4. 远端遗留物与 `room_state.json` 保持不变；部署后新 run `20261221-012522-095e1a05` 的 W/E/Traceback 持续观察（当前 E/TB 停在 01:25:52 单条）。
