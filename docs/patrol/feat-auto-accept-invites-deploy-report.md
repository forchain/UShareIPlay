# feat-accept 部署报告（squash 合并 + 远端 herdr 面板部署 + 部署后复核）— PR #596

- 任务：`task_8f608a25af6c`（dispatch `ctx_ba8f4451fa8c`）；Run `run_58419f79fe4c`；上游 feat-fix `task_3755723b0706`（dispatch `ctx_04c68e7824ae`）。
- 功能：自动接受上座 / 上麦邀请弹窗（PR #596，`feat/auto-accept-invite-dialogs`，实现报告 `docs/feat/auto-accept-invite-dialogs.md`）。
- 顺序：**验收（`docs/patrol/feat-auto-accept-invites-accept-report.md`）→ 门禁 → squash 合并 → 并发闸门 → 远端部署 → 部署后两次快照（间隔 ≥5 分钟）**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部经 `herdr --machine ushare-play-103 pane run/read`，**未 ssh / scp / rsync、未 `session attach`、未 `pane focus`、未 `kill -9`、未重启 Appium、未向运行中服务投递命令、未改远端仓库文件**。

---

## 1. 合并前门禁

| 项 | 证据 | 结果 |
|---|---|---|
| 黑盒验收判定 | `docs/patrol/feat-auto-accept-invites-accept-report.md`：**passed-with-deferred**（13 AC 中 12 pass，唯一非 pass 为用户 2026-12-18 00:18 明确排除的 AC-E2E-REAL 未验证项，不阻断合并） | 放行 ✔ |
| PR head 包含于分支 | `gh pr view 596` head `f96f792dc0bfba5cec48935b8a59f566d9fbaf86`；`git ls-remote origin refs/heads/feat/auto-accept-invite-dialogs` 一致；feat worktree HEAD 一致 | 一致 ✔ |
| PR CI | `gh pr checks 596` → `Test pass 5m38s`（run 50100487729 / job 154470486674）；`evidence/pr-ci.txt` | SUCCESS ✔ |
| PR 可合并 | `mergeable: MERGEABLE` / `mergeStateStatus: CLEAN` / `state: OPEN`；base `main` @ `e32ed2cd65fe854ef8a60d40707b629081af0e0e` | ✔ |
| 静态/测试 | 新测试 13 passed；全量 3299 passed；冒烟 398 passed；ruff/compileall/自检/差分扫描全过 | ✔ |

---

## 2. squash 合并

| 项 | 值 |
|---|---|
| PR | `#596` — https://github.com/forchain/UShareIPlay/pull/596 |
| base | `main` @ `e32ed2cd65fe854ef8a60d40707b629081af0e0e` |
| head | `feat/auto-accept-invite-dialogs` @ `f96f792dc0bfba5cec48935b8a59f566d9fbaf86` |
| PR 提交数 | **2 个提交（`c376f6b` 功能实现、`f96f792` 实现报告）挤成 1 个 squash 提交** |
| squash SHA | `38a22d7a7979d21d9351b60887fb558ee4b1041d`（`38a22d7a`） |
| mergedAt | `2026-12-17T16:33:27Z`（= 2026-12-18 00:33:27 CST） |
| PR 状态 | `MERGED`（`--delete-branch` 未使用，远端分支保留） |
| 提交数核对 | `git rev-list --count e32ed2c..HEAD` = **1** ✔ |
| 账号 | `gh api user --jq .login` = `forchain`（与 `origin` `https://github.com/forchain/UShareIPlay` 一致，未切换账号） |

### 三处 SHA 一致性

- PR merge commit：`gh pr view 596 --json mergeCommit` = `38a22d7a7979d21d9351b60887fb558ee4b1041d`
- 远端 `origin/main`：`git fetch origin && git rev-parse origin/main` = `38a22d7a7979d21d9351b60887fb558ee4b1041d`
- 本地 `main`：`git pull --ff-only origin main` fast-forward `e32ed2c..38a22d7` → `git rev-parse HEAD` = `38a22d7a7979d21d9351b60887fb558ee4b1041d`
- **三处一致 ✔**；`git log --oneline -1` = `38a22d7 feat(ui): 自动接受上座与上麦邀请弹窗 (#596)`。
- 合并后 `git diff HEAD origin/feat/auto-accept-invite-dialogs --stat` 为空（内容一致）；tree 均为 `5cc946eb981f69fbe06f143044617904c4e23485`。

---

## 3. 并发闸门（部署前复核，协调者 2026-12-18 00:2x 细化规则）

规则（协调者消息 `msg_527891536b4f`，优先于 brief §2 字面）：仅当 (a) run51 的 fix/accept 节点（task_9053f6b05030 或 task_8edd2a87b195）live；(b) `w1:p1`/`w1:pB` 正在跑 `./appium.sh` / `./run.sh` 重启中；(c) 生产停机（Appium/adb/三件套不通）——才阻塞部署。run51 巡检主控自身存活不阻塞。

| 检查 | 实测（00:25 / 00:33:47 CST） | 结论 |
|---|---|---|
| run51 fix/accept 节点 | `worker-list --run run_0ca59db01cd4` 仅巡检主控 `task_446ca7d83d57`（dispatch `ctx_d92be79b52ac`）live；`task_9053f6b05030` / `task_8edd2a87b195` 均未 live | 条件 (a) 不成立 |
| 远端面板重启中 | `w1:pB` 为既有 `bash ./run.sh`（00:01:35 起）日志输出；`w1:p1` 为既有 `./appium.sh`（22:08:50 起）运行中，均在正常服务非重启 | 条件 (b) 不成立 |
| 生产健康 | 00:27:52 快照：SharePlay 三件套存活、Appium 200/ready、adb 双设备（见 §3.1） | 条件 (c) 不成立 |
| **判定** | **不阻塞，按 brief 正常合并 + 部署** | ✔ |

证据：`docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/evidence/gate-before-deploy.txt`

---

## 4. 远端部署（herdr 面板 `ushare-play-103`）

### 4.1 部署前快照（`w1:p9`，2026-12-18 00:27:52 CST）

- `PRE_HEAD` = `e32ed2cd65fe854ef8a60d40707b629081af0e0e`（#595），分支 `main`；`git status --short`：` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（历史遗留，原样保留）
- 旧 SharePlay 三件套：
  - `2904351`（`bash ./run.sh`，12-18 00:01:35）
  - `2904371`（`uv run ushareiplay`，00:01:36）
  - `2904374`（`.venv/bin/python3 .../ushareiplay`，00:01:36）
- Appium：`2880692`（`/bin/bash ./appium.sh`）/ `2880695`（`node /usr/local/bin/appium`，12-17 22:08:50）
- Appium `/status`：`HTTP=200`，`{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`（健康，不重启）
- `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`
- 主日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log`：`size=47774`，`mtime=2026-12-18 00:04:46`；D=169 / I=324 / W=26 / E=6 / C=7 / TB=0（运行段累计；机器人 00:04:45 被 `!stop` 暂停）
- 证据：`docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/evidence/smoke-remote-pre.txt`

### 4.2 拉代码（`w1:p9`，2026-12-18 00:33:5x–00:34:0x CST）

- base64 上传 `/tmp/feat_deploy_pull.sh`，执行 `git fetch origin` + `git merge --ff-only origin/main`。
- 输出：`Updating e32ed2cd..38a22d7a Fast-forward`，6 files changed, 415 insertions(+)；`MERGE_EXIT=0`
- `POST_HEAD` = `38a22d7a7979d21d9351b60887fb558ee4b1041d` == squash SHA ✔
- `git status --short` 仍为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（原样保留）

### 4.3 停止旧 SharePlay（`w1:p9`，00:34:10 CST）

- 停止前复核 PID 仍为 `2904351/2904371/2904374`。
- base64 上传 `/tmp/feat_deploy_stop.sh`，`kill -TERM 2904351 2904371 2904374`（**SIGTERM，未用 kill -9**）。
- 输出：`STOPPED after 1 checks`；`PS_AFTER` 仅剩 `io.appium.settings` / `appium.sh`(2880692) / `node appium`(2880695) / 既有 adb instrument(2907466)，SharePlay 三件套无残留。
- 未触碰 Appium；主日志轮转（新 `UShareIPlay.log` 从 0 重新写入）。

### 4.4 启动新构建（`w1:pB`，00:34:18–00:34:32 CST）

- `herdr --machine ushare-play-103 pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"`
- `run.sh` 前置健康检查：`Appium 服务健康 (http://192.168.8.103:4723/status)`、`前置检查完成`；输出既有提示「检测到 config.local.yaml 中覆盖了元素定义: soul.elements, soul.risk_elements, qq_music.elements」（本地覆盖既有行为，非本轮变更）。
- 新 SharePlay 三件套：

| | 旧 | 新 |
|---|---|---|
| `bash ./run.sh` | 2904351（00:01:35） | **2913756**（00:34:18） |
| `uv run ushareiplay` | 2904371（00:01:36） | **2913777**（00:34:19） |
| `.venv/bin/python3 .../ushareiplay` | 2904374（00:01:36） | **2913780**（00:34:19） |

- 启动日志（12-18 00:34:31–00:34:32）：
  ```text
  12-18 00:34:31 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
  12-18 00:34:31 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
  12-18 00:34:31 [I]_load_timers:203 - Loaded 33 timers from database
  12-18 00:34:31 [I]start:78 - Loaded 33 timers on startup
  12-18 00:34:31 [I]start:83 - Timer manager started
  12-18 00:34:32 [I]verify_current_room:1095 - Room verified at startup: FM16319751
  12-18 00:34:32 [I]start_monitoring:330 - 开始主监控循环...
  ```

### 4.5 Appium（未重启）

- 进程 `2880692` / `2880695`（12-17 22:08:50 起）保持不变；`/status` HTTP 200 + `ready:true`，build 2.13.1；adb 双设备正常；未向 `w1:p1` 下发任何命令。

---

## 5. 部署后复核（两次快照，间隔 ≥5 分钟）

| 项 | 快照 1（2026-12-18 00:34:39 CST） | 快照 2（2026-12-18 00:40:14 CST） | 结论 |
|---|---|---|---|
| 远端 HEAD | `38a22d7a7979d21d9351b60887fb558ee4b1041d` | 同 | == squash SHA ✔ |
| SharePlay 三件套 | `2913756 / 2913777 / 2913780`（00:34:18/19） | 同 | 新 PID ✔ |
| Appium `/status` | `HTTP=200`，`ready:true`，build `2.13.1`；PID `2880692`/`2880695` | 同（未重启） | 200/ready ✔ |
| adb | `emulator-5554 device`；`goldens-galaxy-note9…:5555 device` | 同 | 双设备 device ✔ |
| 主日志 mtime/size | `00:34:39` / `7036 B` | `00:40:06` / `11190 B`（+4154 B） | 持续推进 ✔ |
| 新日志级别 | D=13 / I=75 / W=0 / E=0 / C=0 / Traceback=0 | D=28 / I=101 / W=0 / E=0 / C=0 / Traceback=0 | 新增 W/E/TB = 0 ✔ |
| 启动标记 | `logger 设置完成=2`、`开始主监控循环=1`、`Application stopped=0` | 同 | 单次正常启动 ✔ |
| git status | ` M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同 | 原样保留 ✔ |

- 快照间隔：**00:34:39 → 00:40:14 = 5 分 35 秒（≥5 分钟）**。
- 新日志增量（快照 1→2）：`D +15 / I +26 / W +0 / E +0 / C +0 / Traceback +0`，包含正常房间事件（`send_playing_message`、`skip_song` 低质量切歌、聊天窗关闭、在线用户刷新）。
- 快照命令：`/tmp/feat_post_snap.sh`（只读）→ `/tmp/feat_post_snap1.out`、`/tmp/feat_post_snap2.out`；证据 `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`。

---

## 6. 观察与残留

- **弹窗自动同意端到端（未验证项，仅作观察）**：两次快照 `已接受房主的上座邀请=0`、`已接受群主的上麦邀请=0`、两条「按钮不可点击」warning=0；本轮观测窗口内未出现自动同意记录（也未见误点 / 其它弹窗同意点击）。按用户 2026-12-18 00:18 决定不因此阻塞，端到端记为未验证项，上线后由用户手动实测；若发现 bug 另开修复轮次。
- **机器人运行状态**：重启后此前内存中的 `!stop` 暂停态清零（暂停仅在进程内），新构建正常运行；00:35:23 处理了排队中的一条 `seat ...` 命令并按 guest guard 静默（日志 `当前处于他人房间，仅支持点歌功能，群管理功能已禁用`），与本次功能无关；00:39–00:40 正常 `send_playing_message` / `skip_song`（低质量歌曲跳过）/ 聊天窗关闭。
- **Appium**：未重启（`2880692/2880695` 起于 12-17 22:08:50）；`w1:p1` 未下发任何命令。
- **远端仓库文件**：`git status --short` 三次一致（`M appium.sh` / `?? 200` / `?? 260` / `?? 300`），未改远端源码/配置/历史遗留文件；仅 `/tmp/feat_*` 新文件。
- **远端历史日志**：部署时旧 `UShareIPlay.log` 随旧进程停止由程序自身轮转，未手动删改日志。
