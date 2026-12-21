# run68 部署报告（验收 GO → squash 合并 #608 → herdr 部署 → 部署后快照 1/2/3 + 新构建段只读确认）

- Run id：`run_4aa93b473bd1`；轮次：run68（2026-12-21 CST）。
- 本节点：部署 worker，task `task_406af62e9569` / dispatch `ctx_4e96c4b9391e`。
- 上游验收：[run68-accept-report.md](./run68-accept-report.md) —— 总判定 **PASS-with-DEFER（GO，条件性）**：passed 15 / deferred 4 / failed 0；PR #608 可 squash 合并并部署；deferred：AC-FIX-REGRESSION、AC-LIVE、AC-CONTENTION、AC-PROD。
- 被测 PR：**#608** `fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`（https://github.com/forchain/UShareIPlay/pull/608；head `6f44b9191f8fd42db574b49c75215e65a88f5368`，2 提交 `a3b6f44` 代码 + `6f44b91` 修复报告；base `213c92ba752dee8ecdc7edb4dd6bd6630eb0f1b1b`）。
- 合并结果：squash 单提交 **`edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`**，自动 tag **`v0.355.2`**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`；新 events run `artifacts/20261221-111917-9aa6eb25/`。
- 参考：[run65-deploy-report.md](./run65-deploy-report.md)、[run66-deploy-report.md](./run66-deploy-report.md)、[run68-accept-report.md](./run68-accept-report.md)、[run68-fix-report.md](./run68-fix-report.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 前置闸门 | 验收 **GO（条件性）**（PASS-with-DEFER；`failed 0`）；本轮无 issue 纳入开发计划；本节点未向机器人投递任何命令 |
| squash 合并 | `gh` 切 `forchain` → `gh pr merge 608 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）"` → `MERGE_RC=0`；合并后切回 `OutlierChainer`（Active 确认） |
| 合并核对 | `213c92b..origin/main` 仅 **1** 个提交 `edc4b62`；`git diff --stat 6f44b91 origin/main` 为空（PR head 树 = squash 合并树）；`origin/main` = `git ls-remote origin refs/heads/main` = PR `mergeCommit` = `edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`；远端 PR 分支 `fix/online-profile-page-close-cascade` 已删除；`gh pr view 608` → `state=MERGED`、`mergedAt=2026-12-21T03:16:05Z`（11:16:05 CST） |
| 自动 tag | **`v0.355.2`** → `edc4b62`（PR Tag & Release run `50719956586` success 18s；`git ls-remote --tags origin 'v0.355*'`：`7c7cf8fe… v0.355.2`、`edc4b62… v0.355.2^{}`）；**未手工造 tag** |
| 主干 CI | `CI` push `main` run `50719956516` **completed success 6m2s**（03:22:10Z = 11:22:10 CST） |
| issue 关闭 | **无关联 issue，无需关闭**：`closingIssuesReferences=[]`、PR 正文无 `Closes`、`gh issue list --state open` 为空 → 未调用 `gh issue close` |
| 部署前快照（11:17:59–11:18:06 CST） | HEAD `e3f81459` / tag `v0.354.2`；SharePlay 旧 PIDs `3953686/3953714/3953717`；Appium `2880692/2880695` 200/ready v2.13.1；adb 双设备探活 `rc=0`（71ms / 82ms）；主日志 3013 行 / 269959 B / mtime 11:17:38（W31 E1 TB1）；旧 events 57764 全 INFO；`room_state.json` 27 B sha256 `71a68c27…` 未变 |
| 远端拉取（11:18:35 CST） | `FETCH_RC=0`、`PULL_RC=0`；`HEAD_BEFORE=e3f81459` → `HEAD_AFTER=edc4b62c`；tag `v0.355.2`；` M appium.sh`、`?? 200/260/300` 保持原样；Appium 200；adb 双设备探活 `rc=0` |
| 停旧 / 起新 | 旧 PIDs `3953686/3953714/3953717` 逐一 `kill -TERM`（rc=0，无 `-9`）→ `EXITED after ~2s`、`REMAINING=[]`；服务面板 `w1:pB` 执行 `bash ./run.sh` 起新服务 **`4120848`**（11:19:13）/ **`4120877`**（11:19:14）/ **`4120881`**（11:19:14）；uiautomator2 adb `4120951`（11:19:20） |
| Appium | 预检、拉取、停止、启动、快照 1–3 全程 PIDs `2880692/2880695` 未变、HTTP 200/`ready:true` v2.13.1 → **未重启、未执行 `./appium.sh`** |
| 遥测收敛 | 新构建 11:19:13 启动；11:19:29 `Loaded 33 timers` / `Timer manager started`；首个 `state.ready` **11:20:28**；`status.json` 于 11:21 前写出；随后快照 2/3 全项健康 |
| 新构建段日志确认 | 主日志 109（快照 1）→ 153 行（快照 2/3），mtime 11:21:16；快照 2/3 分级 `D33 I111 NONE9`（**W0 / E0 / TB0**）；`Application stopped=0`、`logger 设置完成=2`、`Timer manager started=1`、`toggle_paused=0`、`paused by !stop=0`；无 run68 修复路径新 marker（`dismiss_profile_card`/`profile_page_actions`/`bottomOperationContainer` 均 0） |
| 部署后 events | 快照 1：3 条全 INFO（启动初期）；快照 2：154 条全 INFO；快照 3：**277 条全 INFO**，`nonINFO=0`；`state.ready` 0→48→89（last 11:23:21，gap max 21.0s，`>30=0`、`>300=0`）；`state.snapshot` 89 全双锚点；`driver.request_timeout=0`、reinit/recovery 全 0；`command.received/dispatch/result=1/1/1`（1 成功，见 §5-3）；`message.dispatch.screen=0`、`suppressed=2` |
| `status.json`（快照 2/3） | `InChatReady`、anchors `["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`、`run_id=20261221-111917-9aa6eb25`、ts 11:22:10→11:23:21 |
| 遗留物 | 远端 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`（2258 B / 12-15 23:52:03）、`data/room_state.json`（27 B / sha256 `71a68c27…` / mtime 12-21 10:23:52）均保持原样（部署前 + 快照 1–3 一致） |
| 异常 / 未验证 | 仅快照 1 时 `status.json` 尚未写出（启动中，11:20:28 首条 `state.ready` 后收敛；快照 2/3 正常）；P1 修复真机路径**未演练/未验证**（本节点未投递任何机器人命令；AC-FIX-REGRESSION / AC-LIVE / AC-PROD 维持 DEFER）；观测窗约 4m09s（11:19:13→11:23:22），无整点 Timer 触发 |

---

## 1. 合并（squash 单提交，PR #608）

### 1.1 合并前核对

- 验收报告 §0：总判定 **PASS-with-DEFER（GO，条件性）**，`passed 15 / deferred 4 / failed 0`；明确「PR #608 可 squash 合并；建议合并后部署」。
- PR #608：`state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、base `main`（`213c92ba752dee8ecdc7edb4dd6bd6630eb0f1b1b`）、head `fix/online-profile-page-close-cascade` `6f44b9191f8fd42db574b49c75215e65a88f5368`（2 提交：`a3b6f44` 代码 + `6f44b91` 修复报告 → squash 合并）；PR 分支 CI `Test pass 5m55s`（run `50717762149`，accept 报告）。
- 无关联 issue：`closingIssuesReferences=[]`；PR 正文无 `Closes`。

### 1.2 账号切换与合并

- `origin` = `https://github.com/forchain/UShareIPlay` → `forchain`。
- 合并前 `gh auth status`：Active = `OutlierChainer`。
- `gh auth switch -h github.com -u forchain`（成功，Active = `forchain`）。
- 执行：`gh pr merge 608 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）"` → **`MERGE_RC=0`**。
- 合并后切回：`gh auth switch -h github.com -u OutlierChainer`（`SWITCH_BACK_RC=0`；`gh auth status` 确认 Active = `OutlierChainer`）。

### 1.3 合并后核对（squash 单提交证据）

- `git fetch origin --prune`：`213c92b..edc4b62 main -> origin/main`；`- [deleted] origin/fix/online-profile-page-close-cascade`。
- `git log --oneline -1 origin/main` = `edc4b62 fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`。
- `git rev-list --count 213c92b..origin/main` = **1**；`git log --oneline 213c92b..origin/main` 仅 1 行（PR 的 2 个提交压成 1 个）。
- `git diff --stat 6f44b9191f8fd42db574b49c75215e65a88f5368 origin/main` 为空（PR head 树 = squash 合并树）。
- `git diff --stat 213c92b edc4b62`：8 文件 376+/110-（`config.yaml` +2、`online_drawer_driver.py`、`ports.py`、`use_cases.py`、3 个测试/fake 文件、`docs/patrol/run68-fix-report.md`）。
- `git ls-remote origin refs/heads/main` = `edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`。
- `gh pr view 608 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`：`state=MERGED`、`mergedAt=2026-12-21T03:16:05Z`（11:16:05 CST）、`mergeCommit.oid=edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`、`closingIssuesReferences=[]`。
- 远端分支 `fix/online-profile-page-close-cascade` 已删除（`git ls-remote --heads origin refs/heads/fix/online-profile-page-close-cascade` 无输出）。
- 自动 tag：`git ls-remote --tags origin 'v0.355*'` → `7c7cf8feec485018ea6e9ea57f97f3d1583351ea refs/tags/v0.355.2`、`edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b refs/tags/v0.355.2^{}`（CI 自动打；未手工造 tag）。
- 主干 CI：`gh run list --branch main` → run `50719956516`（`CI` / push / `fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`）**completed success 6m2s**（03:22:10Z = 11:22:10 CST）。
- 本地 worktree：`run68-fix` 分支 `fix/online-profile-page-close-cascade` HEAD 仍为 `6f44b91`（未切分支/未 fast-forward；远端 `origin/main` 已是 `edc4b62`）；本报告写入该 worktree 的 `docs/patrol/run68-deploy-report.md`，**未 `git add`/`commit`/`push`**（按任务书交收尾节点统一归档）。

### 1.4 issue 关闭状态

- PR #608：https://github.com/forchain/UShareIPlay/pull/608
- `closingIssuesReferences=[]`；PR 正文无 `Closes` 行；`gh issue list --repo forchain/UShareIPlay --state open --limit 20` 为空（11:22–11:23 CST 复核仍空）。
- 本轮纳入开发计划的 issue 清单为空 ⇒ **无 issue 可关闭**，未调用 `gh issue close`。

---

## 2. 部署过程（herdr machine `ushare-play-103`，仅 `pane list/read/run/process-info`）

面板实时识别（每次注入前 `herdr --machine ushare-play-103 pane list` 复核 `terminal_title` + `cwd`，id 未凭记忆）：

- `w1:p1` 标题 `./appium.sh`、cwd 仓库（Appium 面板，仅 `pane list`，**未注入任何文本**）
- `w1:pB` 标题 `bash ./run.sh` → 停止旧服务后变为 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`（普通 shell、cwd 仓库）→ **仅**通过 `pane run w1:pB "bash ./run.sh"` 注入一次
- `w1:pA` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（仓库 shell，唯一运行脚本的面板）
- 其余 `w1:p9`（仓库 shell）、`w1:p5`/`w1:pC`（logs）、`w1:p3`（`tail -f ../logs/chat.log`）、`w1:p6`（sqlite_web）、`w2:p1`（ChainerTrader）：未触碰。

纪律：全程未用 `ssh`/`scp`/`rsync`/`herdr session attach`/`herdr pane focus`/`herdr server stop`；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"`）；未修改远端源码/配置；遗留物 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 保持原样；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*` 文件；未投递任何机器人命令或聊天消息；未启动子 agent。

脚本均 base64 上传到 `w1:pA`（上传后远端 `md5sum` 与本地一致）：
- `/tmp/run68_deploy_snap.sh`（8301 B，md5 `10529ca0c1c9aa6f00df58a673a81aea`）→ `/tmp/run68_deploy_{pre,post1,post_early,post2,post3}.out`
- `/tmp/run68_deploy_pull.sh`（1069 B，md5 `457233ebf7004555d0e7568029e7ff57`）→ `/tmp/run68_deploy_pull.out`
- `/tmp/run68_deploy_stop.sh`（945 B，md5 `f40733b0c336006bb61dd52890dfcca3`）→ `/tmp/run68_deploy_stop.out`
输出落 `.out` 文件，分块回读。

### 2.1 部署前快照（远端 11:17:59–11:18:06 CST）

- HEAD `e3f814592f78e2a6c4927d9aa035f3ff929bf200`（main，tag `v0.354.2`）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay 旧进程：`3953686`（`bash ./run.sh`，12-21 01:25:20）/ `3953714`（`uv run ushareiplay`，01:25:21）/ `3953717`（`python3 …/bin/ushareiplay`，01:25:21）；uiautomator2 adb 子进程 `3954614`（01:28:38）。
- Appium：`2880692`（`/bin/bash ./appium.sh`）/ `2880695`（`node /usr/local/bin/appium …`），均 Dec 17 22:08:50；`/status` HTTP 200 `ready:true` v2.13.1（0.004636s）。
- adb：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；探活 `rc=0`（71ms / 82ms，`out=ok`）。
- 主日志 `../logs/UShareIPlay.log`：3013 行 / 269959 B / mtime 11:17:38；分级 `D1197 I1471 C44 E1 NONE269 W31`；`Traceback=1`；`WE_LINES=32`；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=6`、`paused by !stop=4`、`Timer manager started=1`、`Timer manager stopped=0`、`_on_driver_reinit=1`、`初始化 Appium Remote Driver 失败=0`、`cannot find input box entry after one retry=0`、`input_box_entry_notfound_10s=0`；run68 相关 marker：`close_profile_card=3`、`online_users_close=74`、`close_button_1=6`、`close_button=10`、`座位面板展开失败=1`、`press_back=47`（均为旧构建历史），`dismiss_profile_card=0`、`profile_page_actions=0`、`bottomOperationContainer=0`；`Triggering timer`=11 次（03:00–11:00）。
- 锁：`ui_lock_acq=132 / rel=132 / end_held=0 / over=0 / under=0`；`chat_backfill 36/36`；`LOCK_WE=17`、`LOCK_C=36`、`TB_IN_LOCK=1`。
- 旧 events `artifacts/20261221-012522-095e1a05/`：total 57764（全 INFO，nonINFO=0）；`app.start=1`、`driver.init.start/ok=1/1`、`driver.request_timeout=0`、`driver.reinit.start/ok/error=1/1/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`、`state.ready=19164`（first 01:25:52 / last 11:18:04；gaps max 174s，`>30=36`、`>90=4`、`>300=0`；大 gap：174s 01:25:52→01:28:46 外部 `!stop` 暂停、97s 03:00→03:01、105s 10:24:15→10:26:00、108s 10:26:00→10:27:48）、`state.snapshot=19188`（双锚点 19164 / 空 13 / 仅 input_box 3 / 仅 input_box_entry 8）、`command.received/dispatch/result=29/29/27`（24 ok / 3 fail：01:30 `/seat` 业务拒绝、09:56 `/admin` 已是管理员、09:57 `/seat` 面板展开失败）、`queue.enqueue=2`、`queue.drain.start/end=27/27`、`command.retry=0`、`message.dispatch.screen=31`（31 true / 0 false）、`message.dispatch.suppressed=52`、`automation.post_party_create.signal/fired=19165/1`。
- `status.json`（ts `2026-12-21T11:17:59+08:00`）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`pipeline.ui_lock=unlocked`、`pipeline.queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`、`qqmusic_ui_state=Unknown`、`run_id=20261221-012522-095e1a05`、`schema_version=1`。
- `data/room_state.json`：27 B，mtime `2026-12-21 10:23:52`，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，内容 `{"expected_party_id": null}`。
- `config.local.yaml`：2258 B / mtime 12-15 23:52:03；`config.yaml:719 http_timeout: 90`。`chat.log`：420 行 / 32015 B / mtime 11:08:57。

### 2.2 拉取新构建（远端 11:18:35 CST）

- `git fetch origin` + `git pull --ff-only origin main`：`FETCH_RC=0`、`PULL_RC=0`；`HEAD_BEFORE=e3f814592f78e2a6c4927d9aa035f3ff929bf200` → `HEAD_AFTER=edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`；分支 `main`；`git tag --points-at HEAD` = `v0.355.2`。
- `git log --oneline -3`：`edc4b62 fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`、`213c92ba docs: 归档 run67 巡检收尾报告`、`d583f7be docs: 归档 run67 巡检与验收报告`（pull 一并快进 docs 归档提交）。
- `git status --short` 保持 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（未 reset/checkout/stash/clean）。
- 拉取后 Appium HTTP 200 `ready:true`；adb 双设备探活 `rc=0`（`out=ok`）。

### 2.3 停止旧 SharePlay 服务（远端 11:18:59–11:19:01 CST）

- `TARGET_PIDS=3953686 3953714 3953717`，逐一 `kill -TERM`（rc=0 ×3，无 `-9`）。
- 轮询确认 `EXITED after ~2s`、`REMAINING=[]`、`PS CHECK: NONE`。
- 停止后 Appium 仍 HTTP 200 `ready:true`（PIDs `2880692/2880695` 未变）。

### 2.4 启动新构建（服务面板 `w1:pB`，远端 11:19:13 CST）

- 停止后重新 `pane list` 复核：`w1:pB` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库（普通 shell）。
- `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`。
- 启动输出（`pane read w1:pB`）：前置运行环境健康检查通过（Appium 健康）；`config.local.yaml` 元素覆盖 WARNING（既有遗留）；11:19:29 `Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`；`Room verified at startup: FM15321640`；`开始主监控循环...`。
- 新进程（快照 1–3 确认 PIDs 稳定）：
  - `4120848`（`bash ./run.sh`，11:19:13）
  - `4120877`（`uv run ushareiplay`，11:19:14）
  - `4120881`（`python3 …/bin/ushareiplay`，11:19:14）
  - uiautomator2 adb 子进程 `4120951`（11:19:20）
- 新 events run：`artifacts/20261221-111917-9aa6eb25/`（`app.start`、`driver.init.start/ok` 于启动期写入）。

### 2.5 部署后快照 1 / 2 / 3（间隔 ≥1 分钟）与补充早检

- 快照 1 = **11:20:22–23 CST**（启动后约 68s）；补充早检 = 11:21:21（59s，不计入三次快照间隔，仅佐证收敛）；快照 2 = **11:22:10–11 CST**（与快照 1 间隔 **107s**）；快照 3 = **11:23:21–22 CST**（与快照 2 间隔 **71s**）。
- 部署后窗口总长：11:19:13→11:23:22，约 **4m09s**。

| 项 | 部署前（11:17:59） | 快照 1（11:20:22） | 补充早检（11:21:21） | 快照 2（11:22:10） | 快照 3（11:23:21） |
|---|---|---|---|---|---|
| HEAD / 分支 | `e3f81459` / main | `edc4b62c` / main | 同 | 同 | 同 |
| tag | `v0.354.2` | `v0.355.2` | `v0.355.2` | `v0.355.2` | `v0.355.2` |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同（未动） | 同（未动） | 同（未动） | 同（未动） |
| SharePlay PIDs（启动） | `3953686/3953714/3953717` @ 01:25:20–21 | `4120848/4120877/4120881` @ 11:19:13–14 | 同 | 同 | 同 |
| uiautomator2 adb PID | `3954614` @ 01:28:38 | `4120951` @ 11:19:20 | 同 | 同 | 同 |
| Appium PIDs / 状态 | `2880692/2880695`，200/ready v2.13.1 | 同（未变），200/ready | 同，200/ready | 同，200/ready | 同，200/ready |
| adb 双设备 | `emulator-5554 device`、无线 `…:5555 device` | 同 | 同 | 同 | 同 |
| adb 探活（emulator / 无线） | `rc=0` 71ms / 82ms | `rc=0` 77ms / 88ms | `rc=0` 85ms / 97ms | `rc=0` 68ms / 96ms | `rc=0` 109ms / 92ms |
| 主日志行 / 字节 / mtime | 3013 / 269959 / 11:17:38 | 109 / 8570 / 11:20:22 | 153 / 12440 / 11:21:16 | 153 / 12440 / 11:21:16 | 153 / 12440 / 11:21:16 |
| 主日志分级 | D1197 I1471 C44 NONE269 **W31 E1** | D19 I84 NONE6 **W0 E0** | D33 I111 NONE9 **W0 E0** | D33 I111 NONE9 **W0 E0** | D33 I111 NONE9 **W0 E0** |
| 主日志 `Traceback` | 1（旧启动瞬态） | 0 | 0 | 0 | 0 |
| `Application stopped` | 0 | 0 | 0 | 0 | 0 |
| `logger 设置完成` | 2 | 2 | 2 | 2 | 2 |
| `toggle_paused` / `paused by !stop` | 6 / 4 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `Timer manager started` / `stopped` | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| `_on_driver_reinit` / `初始化失败` | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `ui_lock`（acq/rel/held） | 132/132/0（over0 under0） | 2/2/0 | 4/4/0 | 4/4/0 | 4/4/0 |
| `chat_backfill` | 36/36 | 0/0 | 0/0 | 0/0 | 0/0 |
| `LOCK_WE` / `LOCK_C` / `TB_IN_LOCK` | 17 / 36 / 1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| run68 marker：`dismiss_profile_card` / `profile_page_actions` / `bottomOperationContainer` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| run68 marker：`close_profile_card` / `online_users_close` / `close_button_1` / `close_button` / `座位面板展开失败` | 3 / 74 / 6 / 10 / 1（旧） | 0 / 0 / 0 / 0 / 0 | 0 / 2 / 0 / 0 / 0（D 级正常） | 0 / 2 / 0 / 0 / 0 | 0 / 2 / 0 / 0 / 0 |
| `wait_for_element_clickable` / `press_back` | 423 / 47 | 2 / 4 | 5 / 7 | 5 / 7 | 5 / 7 |
| `Triggering timer` | 11（03:00–11:00） | 0 | 0 | 0 | 0 |
| `status.json` ts / 状态 | 11:17:59 `InChatReady`、双锚点、unlocked、queue0、FM15321640×2、timers true | **文件尚未写出**（启动中） | 11:21:22 同左状态 | 11:22:10 同左状态 | 11:23:21 同左状态 |
| events run | `20261221-012522-095e1a05`（旧） | `20261221-111917-9aa6eb25`（新） | 同 | 同 | 同 |
| events total / 级别 | 57764（全 INFO） | 3（全 INFO） | 73（全 INFO） | 154（全 INFO） | **277（全 INFO，nonINFO=0）** |
| events `state.ready`（first / last / gap） | 19164（01:25:52 / 11:18:04；max 174s，>300=0） | 0（—） | 21（11:20:28 / 11:21:22；max 21s，>30=0） | 48（11:20:28 / 11:22:10；max 21s，>30=0） | **89（11:20:28 / 11:23:21；max 21s，>30=0，>300=0）** |
| `state.snapshot` 锚点 | 19188（双 19164 / 空 13 / 单 11） | 0 | 21（全双锚点） | 48（全双锚点） | **89（全双锚点）** |
| `driver.request_timeout` | 0 | 0 | 0 | 0 | 0 |
| `driver.reinit.start/ok/error` | 1 / 1 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `recovery.reinitialized/failed/retry` | 1 / 0 / 1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `command.received/dispatch/result` | 29 / 29 / 27（24 ok / 3 拒） | 0 / 0 / 0 | 1 / 1 / 1（1 ok） | 1 / 1 / 1（1 ok） | 1 / 1 / 1（1 ok） |
| `queue.drain.start/end` | 27 / 27 | 0 / 0 | 1 / 1 | 1 / 1 | 1 / 1 |
| `message.dispatch.screen`（sent true/false） | 31（31 / 0） | 0 | 0 | 0 | 0 |
| `message.dispatch.suppressed` | 52 | 0 | 2 | 2 | 2 |
| `automation.post_party_create.signal/fired` | 19165 / 1 | 0 / 0 | 21 / 0 | 48 / 0 | 89 / 0 |
| `chat.log` | 420 行 / 32015 B / 11:08:57 | 4 / 305 / 11:20:14 | 4 / 305 / 11:20:14 | 4 / 305 / 11:20:14 | 4 / 305 / 11:20:14 |
| `room_state.json` | 27 B / `71a68c…` / 10:23:52 | 同 | 同 | 同 | 同 |

- 注：快照 1 早于首个 `state.ready`（11:20:28），因此 `status.json` 尚未生成、events 仅 3 条启动事件；属正常启动过程（`app.start`、`driver.init.start/ok` 成功），补充早检（11:21:21）与快照 2/3 已收敛。
- `chat.log` 与主日志均于重启时切新段（旧段 3013 行历史保留于部署前快照证据；新段自 11:19 起 109→153 行）。主日志在 11:21:16 后无新增行属日志静默策略（无行为触发），服务存活由 events 73→154→277、`state.ready` 21→48→89、`status.json` ts 11:21:22→11:22:10→11:23:21 佐证。
- 快照 1 主日志 `press_back=4`、`wait_for_element_clickable=2` 均为 D 级正常启动扫描日志（`accompany_user`/`expand`）；快照 2/3 的 `online_users_close=2` 为启动在线用户抽屉抓取（D 级 `Found clickable element`），无 W/E。
- 快照 3 详情（最终状态）：主日志 153 行 / 12440 B（mtime 11:21:16）、`W0 E0 TB0`、`WE_LINES=0`；`ui_lock 4/4`、`end_held=0`、over/under=0；`status.json` ts `2026-12-21T11:23:21+08:00`：`InChatReady`、anchors `["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`、`foreground_app=Soul`；events 277 全 INFO，`state.ready=89`（last 11:23:21，gap max 21.0s），`state.snapshot=89` 全双锚点，`command.retry=0`；Appium 200/ready v2.13.1（原 PID）；adb 双设备 `rc=0`；`config.yaml:721 http_timeout: 90`；`config.local.yaml` 未变。

---

## 3. 新构建段日志只读确认（部署后附加项）

- 只读取新 run 目录 `artifacts/20261221-111917-9aa6eb25/` 与新段主日志/chat.log（另部署前读取旧 run `artifacts/20261221-012522-095e1a05/` 一次作基线；未全量 glob `artifacts/2026*`；events 逐行流式统计）。
- 新构建启动后窗口（11:19:13→11:23:22，约 4m09s）：
  - W/E/TB 计数：**W=0 / E=0 / TB=0**（快照 1 起即无 W/E/TB；`WE_LINES=0`）；无 01:25 类 stale `userRoot` 启动瞬态；`toggle_paused=0`、`paused by !stop=0`（无外部 `!stop` 暂停）。
  - `Application stopped=0`、`logger 设置完成=2`（符合预期）、`Timer manager started=1`、`Loaded 33 timers on startup`。
  - `status.json` 收敛：启动中于 11:20:28 产生首条 `state.ready`，11:21 前写出；快照 2（11:22:10）与快照 3（11:23:21）均为 `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `party_id_current=party_id_target=FM15321640` + `timers_running: true`。
  - events：3→73→154→**277 条全 INFO**（`nonINFO=0`）；`state.ready` 0→21→48→**89**，gap max 21.0s（`>30=0`、`>90=0`、`>300=0`）；`driver.request_timeout=0`、reinit/recovery 全 0。
  - 进程与链路：新 SharePlay PIDs `4120848/4120877/4120881` 稳定；Appium `2880692/2880695` 未重启、200/ready；adb 双设备探活全程 `rc=0`。
  - 遗留物：` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json`（27 B / sha256 `71a68c27…` / mtime 10:23:52）保持原样。
- 结论：**新构建部署干净、服务健康收敛**；本节点未投递任何机器人命令。

---

## 4. 异常、瞬态与未验证项

1. **P1 修复真机路径未演练 / 未验证（重要，维持 DEFER）**：
   - 本节点按任务书与验收报告要求**未替操作者投递** `/recommend` `/admin` `/seat` 等机器人命令主动复现必修项序列；真机回归由下一轮巡检/验收执行。
   - 新构建段 run68 修复 marker 全 0：`dismiss_profile_card=0`、`profile_page_actions=0`、`bottomOperationContainer=0`、`close_profile_card=0`、`close_button_1=0`、`close_button=0`、`座位面板展开失败=0`；`message.dispatch.screen=0`；无同等级返房/资料页触发样本。
   - **不得写「真机已修复」**：AC-FIX-REGRESSION / AC-LIVE / AC-PROD 维持 **deferred（未验证）**，待下一轮以真实用户序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`）复核。
2. **快照 1 时 `status.json` 尚未写出**：快照 1（11:20:22）距启动 68s，正处于启动扫描/在线用户抓取阶段；events 仅 `app.start` + `driver.init.start/ok` 三条 INFO，`state.ready=0`。11:20:28 起 `state.ready` 开始推进，11:21 前 `status.json` 写出；补充早检与快照 2/3 均正常。属正常启动瞬态，非故障。
3. **观测窗内 1 条外部 `/seat` 命令**：11:20:29 启动后主日志 `Silent command suppressed screen message: [11:20:29] seat ... @不约儿童~𝓨o🐏🐏`；events `command.received/dispatch/result=1/1/1`、`success=true`、`response=Successfully took a seat @不约儿童~𝓨o🐏🐏`（11:20:48）；`queue.drain 1/1`、`command.retry=0`、锁正常释放、screen suppressed。可确认为**非本部署节点投递**（本节点除 `pane run w1:pB "bash ./run.sh"` 外未注入任何文本），来自房间外部/用户侧命令；结果成功且无 W/E，属 INFO 业务操作。
4. **`message.dispatch.screen` 与 `chat.log` 见新段**：新构建窗口内未产生公屏派发（`message.dispatch.screen=0`），`chat.log` 新段 4 行 / 305 B（mtime 11:20:14）；旧历史数据保留在部署前快照记录中。
5. **观测窗较短（约 4m09s）且无整点 Timer**：11:19–11:23 未跨整点，`Triggering timer=0`；`Timer manager started=1` 与 `status.json timers_running=true` 确认计时器已加载运行；整点触发行为待下一轮巡检确认。
6. **遗留物与历史 `/tmp` 文件**：远端 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml` 保持原样；未触碰历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*` 与既有 `/tmp/run68_*`（仅新增 `/tmp/run68_deploy_*` 脚本与输出）。
7. **AC-CONTENTION**：部署阶段只读少数目录/流式统计，无全量扫描；因果未验证，维持 DEFER。
8. **本地 worktree 未同步/未归档**：`run68-fix` 分支（`fix/online-profile-page-close-cascade` @ `6f44b91`）未切回 main/未 `git add`/`commit`/`push` 本报告；远端 `origin/main` 已是 `edc4b62`。按任务书不做收尾清理（收尾节点处理）。

---

## 5. 部署命令清单

### 5.1 本地（合并与核对）

1. 前置：`gh pr view 608 --repo forchain/UShareIPlay --json state,mergeable,mergeStateStatus,headRefName,headRefOid,baseRefName,commits,closingIssuesReferences`（OPEN / MERGEABLE / CLEAN）。
2. `gh auth switch -h github.com -u forchain`
3. `gh pr merge 608 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）"`（`MERGE_RC=0`）
4. `gh auth switch -h github.com -u OutlierChainer`（Active = `OutlierChainer` 确认）
5. 核对：`git fetch origin --prune`；`git log --oneline -1 origin/main`；`git rev-list --count 213c92b..origin/main`；`git log --oneline 213c92b..origin/main`；`git diff --stat 6f44b91 origin/main`；`git diff --stat 213c92b edc4b62`；`git ls-remote origin refs/heads/main`；`git ls-remote --heads origin refs/heads/fix/online-profile-page-close-cascade`；`gh pr view 608 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,closingIssuesReferences`；`gh issue list --repo forchain/UShareIPlay --state open --limit 20`；`git ls-remote --tags origin 'v0.355*'`；`gh run list --repo forchain/UShareIPlay --branch main --limit 2`。

### 5.2 远端（全部经 `herdr --machine ushare-play-103`，仅 `pane list/read/run/process-info`）

1. 面板识别/复核：`herdr --machine ushare-play-103 pane list`（注入前复核 `terminal_title` + `cwd`）。
2. base64 上传脚本到 `w1:pA`（`printf '%s' '<b64>' | base64 -d > /tmp/run68_deploy_*.sh && chmod +x …`，md5 核对一致）：
   - `/tmp/run68_deploy_snap.sh`（8301 B）
   - `/tmp/run68_deploy_pull.sh`（1069 B）
   - `/tmp/run68_deploy_stop.sh`（945 B）
3. 部署前快照：`w1:pA` → `bash /tmp/run68_deploy_snap.sh 20261221-012522-095e1a05 > /tmp/run68_deploy_pre.out 2>&1`
4. 拉取：`w1:pA` → `bash /tmp/run68_deploy_pull.sh > /tmp/run68_deploy_pull.out 2>&1`
5. 停旧：`w1:pA` → `bash /tmp/run68_deploy_stop.sh > /tmp/run68_deploy_stop.out 2>&1`
6. 起新：复核 `w1:pB` 为普通 shell 后 `herdr --machine ushare-play-103 pane run w1:pB "bash ./run.sh"`
7. 部署后快照：`w1:pA` → `bash /tmp/run68_deploy_snap.sh > /tmp/run68_deploy_post{1,2,3}.out 2>&1`（另补充早检 `/tmp/run68_deploy_post_early.out`）
8. 回读：`w1:pA` → `cat /tmp/run68_deploy_{pre,pull,stop,post1,post_early,post2,post3}.out`

说明：远端脚本仅做只读快照 / `git fetch` + `git pull --ff-only` / `kill -TERM`；未用 `ssh`/`scp`/`rsync`/`herdr session attach`/`herdr pane focus`/`herdr server stop`；未改远端源码/配置/遗留物；未向 `./appium.sh`、`bash ./run.sh`、`tail -f` 面板注入普通文本（仅 `pane run w1:pB "bash ./run.sh"`）；未投递任何机器人命令。巡检只读明确列出的旧/新两个 run 目录并流式统计 events（未将全部 events 读入内存）；快照脚本仅 `os.scandir` 选最新 run 目录，未全量 glob `artifacts/2026*`。历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*`、`/tmp/run66_*`、`/tmp/run67_*` 未覆盖/删除；本节点未启动子 agent。

---

## 6. 交付与下一轮关注点

- 合并：PR #608 → squash `edc4b62c0d9bfc3e0a3ab2158d47f6f4fa67927b`（tag `v0.355.2`）；PR 分支已删除；主干 CI success（6m2s）；无关联 issue 需关闭。
- 部署：远端 `ushare-play-103` 已拉取 `edc4b62` 并重启 SharePlay（新 PIDs `4120848/4120877/4120881`）；Appium 未重启（`2880692/2880695` 未变）；部署后快照 1/2/3 基础状态健康（快照 1 启动中 `status.json` 未写出为正常瞬态；W/E/TB=0；`status.json` 快照 2/3 收敛；events 全 INFO）。
- 下一轮关注：
  1. **P1 真机回归**：按巡检 §7.2 #1 执行同一序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`），核对 `dismiss_profile_card`/`profile_page_actions`/`bottomOperationContainer` 新 marker、`close_profile_card` 无 W、`message.dispatch.screen sent:true`、无 `座位面板展开失败`/`press_back` 级联；
  2. 整点 Timer 触发（下一整点 12:00）与命令 success；
  3. 外部 `!stop` 暂停/恢复是否复发（本轮窗口内无暂停）；
  4. ADB 双设备链路与 `driver.request_timeout`/reinit/recovery；
  5. 收尾节点统一归档本报告与 run68 制品（并处理 worktree 分支与未提交文档）。
