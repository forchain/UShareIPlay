# run46 部署报告（squash 合并 + 远端 herdr 面板部署 + 部署后复核）

- 任务：`task_037969d6a13f`（dispatch `ctx_61316596a27d`）；轮次：run46 修复（Timer 重启积压补发风暴 / PR #594）。
- 顺序：**验收 → 门禁 → squash 合并 → 远端部署 → 部署后复核（两快照 ≥5 分钟）**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部经 `herdr --machine ushare-play-103 pane list/run/read`，**未 ssh / scp / rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端仓库文件（`appium.sh` 原样）、未 reset/checkout/stash/clean**。

---

## 1. 合并前门禁

| 项 | 证据 | 结果 |
|---|---|---|
| 黑盒验收判定 | `docs/patrol/run46-accept-report.md`（PR 分支 commit `4c1f216` 候选）：**passed（passed-with-deferred，不阻断合并）**，pass 15 / fail 0 / deferred 1（仅 AC-PROD 需部署后复核） | 放行 ✔ |
| PR head 包含于分支 | `gh pr view 594` head `4c1f216fb55f7ef22b65bf606a76232c153154f6`；`git ls-remote origin refs/heads/fix/timer-restart-backlog-cascade` 一致 | 一致 ✔ |
| PR CI | `gh pr checks 594` → `Test pass 4m51s`（run 49848640303，completed 2026-12-16T16:43:23Z） | SUCCESS ✔ |
| PR 可合并 | `mergeable: MERGEABLE` / `mergeStateStatus: CLEAN` / `state: OPEN`；base `b0458ed8e59e68303c9e6143b1925f5ea35b39d9` | ✔ |

---

## 2. squash 合并

| 项 | 值 |
|---|---|
| PR | `#594` — https://github.com/forchain/UShareIPlay/pull/594 |
| base | `main` @ `b0458ed8e59e68303c9e6143b1925f5ea35b39d9` |
| head | `fix/timer-restart-backlog-cascade` @ `4c1f216fb55f7ef22b65bf606a76232c153154f6` |
| PR 提交数 | **2 个提交（`50c1858` 修复、`4c1f216` 修复报告）挤成 1 个 squash 提交** |
| squash SHA | `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`（`0b4dc2f9`） |
| mergedAt | `2026-12-16T16:51:02Z`（= 2026-12-17 00:51:02 CST） |
| PR 状态 | `MERGED` |
| 关联 issue | 无（PR 正文「无（本轮巡检发现）」，未创建/关闭 issue） |
| 提交数核对 | `git rev-list --count b0458ed..HEAD` = **1** ✔ |
| 账号 | `gh api user --jq .login` = `forchain`（与 `origin` 一致，未切换账号） |

### 三处 SHA 一致性

- PR merge commit：`gh pr view 594 --json mergeCommit` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`
- 远端 `origin/main`：`git fetch origin && git rev-parse origin/main` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`
- 本地 `main`：`git pull --ff-only origin main` fast-forward `b0458ed..0b4dc2f` → `git rev-parse HEAD` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`
- **三处一致 ✔**；`git log --oneline -1` = `0b4dc2f fix(timer): 重启动跳过过期重复定时器积压 (#594)`。

---

## 3. 远端部署（herdr 面板 `ushare-play-103`）

### 3.1 部署前快照（`w1:p9`，2026-12-17 00:45:34 CST）

- `PRE_HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`（#593，pre-fix），分支 `main`
- `git status --short`：` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（历史遗留，原样保留）
- 旧 SharePlay 三件套：
  - `2218109`（`bash ./run.sh`，12-15 23:52:05）
  - `2218132`（`uv run ushareiplay`，12-15 23:52:06）
  - `2218136`（`.venv/bin/python3 .../ushareiplay`，12-15 23:52:06）
- Appium：`1871612`（`/bin/bash ./appium.sh`）/ `1871615`（`node /usr/local/bin/appium`，12-14 22:35:47）
- Appium `/status`：`HTTP=200`，`{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`（健康，不重启）
- `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`
- 主日志：`size=903086`，`mtime=2026-12-17 00:42:31`；级别 D=4045 / I=4782 / W=134 / E=18 / C=128 / TB=6；启动标记 `logger 设置完成=2`、`开始主监控循环=1`、`Application stopped=0`。

### 3.2 拉代码（`w1:p9`，00:51:31 CST）

- 上传 `/tmp/run46_deploy_pull.sh`（base64），执行 `git fetch origin` + `git merge --ff-only origin/main`。
- 结果：`POST_HEAD=0b4dc2f96ad593790a51e67331b5cb5042ff0d86` == squash SHA ✔
- `git status --short` 仍为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`（原样保留）。
- fast-forward 内容：run41–run46 历史归档 docs 提交 + 本次 squash（`use_cases.py` +1、`test_timer_pause.py` +83、`docs/patrol/run46-fix-report.md` +72）。

### 3.3 停止旧 SharePlay（`w1:p9`，00:51:51 CST）

- 停止前复核 PID 仍为 `2218109/2218132/2218136`。
- 上传 `/tmp/run46_deploy_stop.sh`（base64），`kill -TERM 2218136 2218132 2218109`（SIGTERM，未用 `kill -9`）。
- 输出：`STOPPED after 1s`；`ps` 复查 `run.sh / ushareiplay` 无残留；未出现 `threading._shutdown` 卡死。
- 旧日志轮转为 `UShareIPlay_2026-12-17_00-52-*.log`（新 `UShareIPlay.log` 重新开始）。

### 3.4 启动新构建（`w1:pB`，00:52:03 CST）

- `w1:pB` 执行 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（`pane run` 下发，未注入普通文本）。
- 新三件套：

| | 旧 | 新 |
|---|---|---|
| `bash ./run.sh` | 2218109（12-15 23:52:05） | **2560699**（12-17 00:52:03） |
| `uv run ushareiplay` | 2218132（12-15 23:52:06） | **2560732**（12-17 00:52:04） |
| `.venv/bin/ushareiplay` | 2218136（12-15 23:52:06） | **2560735**（12-17 00:52:04） |

- 启动日志（00:52:18–00:52:19）：
  ```text
  12-17 00:52:18 [I]_load_timers:203 - Loaded 33 timers from database
  12-17 00:52:18 [I]start:78 - Loaded 33 timers on startup
  12-17 00:52:18 [I]start:83 - Timer manager started
  12-17 00:52:19 [I]verify_current_room:1095 - Room verified at startup: FM15321640
  12-17 00:52:19 [I]start_monitoring:330 - 开始主监控循环...
  ```
- **定时器启动观察**：`grep 'Triggering timer|Timer .* triggered'` 新日志命中 **0 条**（启动后无积压补发；`Loaded 33 timers` 后直接进入主监控循环）。

### 3.5 Appium（未重启）

- 进程 `1871612` / `1871615`（起 12-14 22:35:47）**保持不变**，未重启；`/status` 200 + `ready:true`，adb 双设备正常；未向 `w1:p1` 下发任何命令。

---

## 4. 部署后复核证据（两次快照，间隔 ≥5 分钟）

| 项 | 快照 1（00:52:42 CST） | 快照 2（00:58:24 CST） | 结论 |
|---|---|---|---|
| 远端 HEAD | `0b4dc2f96ad593790a51e67331b5cb5042ff0d86` | `0b4dc2f96ad593790a51e67331b5cb5042ff0d86` | == squash SHA ✔ |
| SharePlay 三件套 | `2560699 / 2560732 / 2560735`（00:52:03/04） | `2560699 / 2560732 / 2560735`（同，未变） | 新 PID ✔ |
| Appium /status | `HTTP=200`，`ready:true`，build `2.13.1`；PID `1871612`/`1871615` | `HTTP=200`，`ready:true`，build `2.13.1`；PID `1871612`/`1871615`（未变） | 200/ready ✔ |
| adb | `emulator-5554 device`；`goldens-galaxy-note9...:5555 device` | 同（均 `device`） | 双设备 device ✔ |
| 主日志 mtime/size | `00:52:40` / `6740 B` | `00:56:33` / `13964 B`（+7224 B） | 持续推进 ✔ |
| 新日志级别 | D=10 / I=75 / W=0 / E=0 / C=0 / Traceback=0 | D=47 / I=112 / W=0 / E=0 / C=2 / Traceback=0 | 新增 W/E/TB=0 ✔ |
| 启动标记 | `logger 设置完成=2`、`开始主监控循环=1`、`Application stopped=0` | 同 | ✔ |
| git status | ` M appium.sh` / `?? 200` / `?? 260` / `?? 300` | 同 | 原样保留 ✔ |

- 快照间隔：**00:52:42 → 00:58:24 = 5 分 42 秒（≥5 分钟）**。
- 新日志增量（快照 1→2）：`D +37 / I +37 / C +2`，`W/E/Traceback` 保持 0；日志含正常用户离开/在线刷新/播放隐藏消息（`user_count`、`send_playing_message`）。

---

## 5. AC-PROD 补验说明

- 旧构建为 pre-fix（`e7017793`），已在新构建启动前停止并替换；新构建启动日志显示加载 33 个定时器后未出现任何 `Triggering timer` 积压（与修复预期一致）。
- 生产真实的 `/timer stop` → 长间隔 → `timer` 重启路径本轮未主动触发（不向运行中服务投递命令）；部署后观察窗口内若出现真实操作则按 `docs/patrol/run46-accept-report.md` §4 复核。

---

## 6. 远端执行的命令清单（经 `herdr pane run` + base64 脚本文本上传）

- `w1:p9`：
  - `echo <b64> | base64 -d > /tmp/run46_deploy_snap.sh && bash /tmp/run46_deploy_snap.sh > /tmp/run46_deploy_snap.out 2>&1`（部署前快照）
  - `... > /tmp/run46_deploy_pull.sh && bash /tmp/run46_deploy_pull.sh > /tmp/run46_deploy_pull.out 2>&1`（`git fetch origin` + `git merge --ff-only origin/main`）
  - `ps -eo pid,ppid,lstart,args | grep -E 'run\.sh|ushareiplay' | grep -v grep`（停止前复核 PID）
  - `... > /tmp/run46_deploy_stop.sh && bash /tmp/run46_deploy_stop.sh > /tmp/run46_deploy_stop.out 2>&1`（`kill -TERM 2218136 2218132 2218109` + 等待退出）
  - `... > /tmp/run46_deploy_post1.out 2>&1`（部署后快照 1）
  - 部署后日志检索（`grep -nE 'Timer manager|Loaded [0-9]+ timers|Triggering timer|Timer .* triggered' logs/UShareIPlay.log`）
  - 部署后快照 2（`/tmp/run46_deploy_post2.out`，00:58:24 CST）
  - 仅 `cat` / `pane read` 读取上述输出文件
- `w1:pB`：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（启动新构建）
- 未对 `w1:p1`（Appium 面板）下发任何命令；未修改远端 `appium.sh`；未使用 `;` 拼接命令（全部脚本上传 + bash 执行）。

---

## 7. 未验证项与残留

1. **AC-PROD 运行态**：两快照复核已通过（HEAD/新 PID/Appium/adb/日志推进/新增 W/E/TB=0，间隔 5m42s）；真机 `/timer stop → timer` 重启路径未在本观察窗口内被真实触发（见下）。
2. **真机 `/timer stop` → `timer` 重启路径**：本轮未主动投递命令触发；部署后观察。
3. **远端分支保留**：按任务要求未删远端 `fix/timer-restart-backlog-cascade`（`--delete-branch` 未加）。
4. **本地主工作区**：已 fast-forward 到 `0b4dc2f`；未跟踪的 run46 报告与验收产物由收尾节点归档提交。
5. **`config.local.yaml` 元素覆盖 WARNING**：远端既有配置，按策略仅 WARNING，未处理。
6. **`Ctrl+C` 卡 `threading._shutdown`（O17）**：本轮直接使用 `kill -TERM`，未触发/未复现；既有观察项未修。

---

## 8. 是否需要回滚

**不需要回滚**。部署后服务健康（远端 HEAD 与 squash SHA 一致、Appium `/status` 200/ready、adb 双设备 `device`、新三件套 00:52:03/04 启动、主日志持续推进、新日志 0 W/E/Traceback）。若后续出现异常，回滚方式：`git revert 0b4dc2f96ad593790a51e67331b5cb5042ff0d86` 推 main 后在 `w1:p9` ff 拉取并重启 `w1:pB` `bash ./run.sh`。
