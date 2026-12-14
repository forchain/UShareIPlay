# run36 部署报告（squash 合并 + 远端 herdr 面板部署 + 部署后验证）

- 任务：`task_c34c7bea7848`（dispatch `ctx_0a3463c1b739`）；轮次：run36 修复（#589）。
- 顺序：**门禁 → squash 合并 → 远端部署 → 部署后验证 → AC-E2E 补验**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部经 `herdr --machine ushare-play-103 pane list/run/read/send-keys`，**未 ssh / scp / rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端仓库文件（`appium.sh` 原样）、未 reset/checkout/stash/clean**。

---

## 1. 合并前门禁

| 项 | 证据 | 结果 |
|---|---|---|
| 验收总判定 | `/Volumes/Data/orca/workspaces/UShareIPlay/run36-accept/docs/patrol/run36-accept-report.md` 第 3 轮：**passed-with-deferred（pass 22 / fail 0 / deferred 1，总 23）** | 放行（不阻断合并） |
| PR head == 验收 SHA | PR #591 `headRefOid` = `60e8d737f5bd157e2977d722b7b44a041e12865f`（验收报告被测构建 `60e8d73`） | 一致 ✔ |
| PR CI | `gh pr checks 591` → `Test pass 6m25s` | SUCCESS ✔ |
| PR 可合并 | `mergeable: MERGEABLE` / `mergeStateStatus: CLEAN` / `state: OPEN` | ✔ |

---

## 2. squash 合并

| 项 | 值 |
|---|---|
| PR | `#591` — https://github.com/forchain/UShareIPlay/pull/591 |
| base | `main` |
| head | `fix/gift-receive-backfill-dedup` @ `60e8d737f5bd157e2977d722b7b44a041e12865f` |
| squash SHA | `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c`（`b86fb0e`） |
| mergedAt | `2026-12-14T19:54:48Z` |
| PR 状态 | `MERGED` |
| issue #589 | `CLOSED`，`closedAt` `2026-12-14T19:54:49Z`（PR 正文首行 `Closes #589` 自动关闭）✔ |

### 账号切换记录

1. 合并前：`gh auth switch -h github.com -u forchain` → `gh api user --jq .login` = `forchain`。
2. `gh pr merge 591 --squash --delete-branch` 成功（输出提示当前 worktree 检出该分支，跳过本地分支删除；远端分支已删除 `origin/fix/gift-receive-backfill-dedup`）。
3. 合并后立刻切回：`gh auth switch -h github.com -u OutlierChainer` → `gh api user --jq .login` = `OutlierChainer` ✔。

### 三处 SHA 一致性

- `git log --oneline -3 origin/main`：`b86fb0e fix(run36): 补漏扫描按物理行剔除快照重叠，消除 GIFT_RECEIVE 同批重复 dispatch (#591)` / `e493b7f` / `74d0c44` —— **main 只新增 1 个提交** ✔
- `git ls-remote origin main` = `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c` == `gh pr view 591 --json mergeCommit.oid` ✔

---

## 3. 远端部署（herdr 面板 `ushare-play-103`）

面板角色复核（`pane list`）：`w1:p1`=`./appium.sh`、`w1:pB`=`./run.sh`、`w1:p9`=shell（`~/github.com/forchain/logs`，脚本内显式 `cd /home/tony/github.com/forchain/UShareIPlay`）。

### 3.1 拉代码（`w1:p9`）

- `PRE_HEAD=74d0c44873d15716ee1a1953bcdd1c63a2803f88`
- `git fetch origin`：`74d0c448..b86fb0eb main -> origin/main`（同时拉到 tag `v0.343.4`）
- `git merge --ff-only origin/main`：Fast-forward，8 files changed, 1752 insertions(+), 5 deletions(-)
- `POST_HEAD=b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c` == squash SHA ✔
- 历史遗留原样保留：`M appium.sh` / `?? 200` / `?? 260` / `?? 300`（未清理、未提交、未 reset）。

### 3.2 重启 SharePlay（`w1:pB`）

旧三件套（起 2026-12-14 23:55:13–14）：`1886159`（`bash ./run.sh`）、`1886186`（`uv run ushareiplay`）、`1886189`（`.venv/bin/ushareiplay`）。

1. `pane send-keys w1:pB ctrl+c` → 打印 `KeyboardInterrupt` Traceback，但三件套**未退出**（复现 run35 O17：卡在 `threading._shutdown`）。
2. 按预案 `kill -TERM 1886189 1886186 1886159`（**未用 `kill -9`**）→ `ps -p` 三件套全部消失。
3. `w1:pB` 执行 `cd /home/tony/github.com/forchain/UShareIPlay && ./run.sh`。

新三件套：

| | 旧 | 新 |
|---|---|---|
| `bash ./run.sh` | 1886159（12-14 23:55:13） | **1943209**（12-15 03:57:02） |
| `uv run ushareiplay` | 1886186（12-14 23:55:14） | **1943235**（12-15 03:57:02） |
| `.venv/bin/ushareiplay` | 1886189（12-14 23:55:14） | **1943238**（12-15 03:57:03） |

启动输出：03:57:14 加载 33 个定时器 / 4 个关键字；`Room verified at startup: FM18633292`；`开始主监控循环...`。

### 3.3 Appium（未重启）

- Appium 进程 `1871612`（`/bin/bash ./appium.sh`）/ `1871615`（`node /usr/local/bin/appium`，起 12-14 22:35:47）**保持不变**，未重启（健康，避免打断在途会话）。
- adb 正常，无需执行 `./appium.sh`。

---

## 4. 部署后验证证据

| 项 | 证据 | 结果 |
|---|---|---|
| **Appium /status** | `curl http://127.0.0.1:4723/status` → `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`，HTTP 200 | `ready:true` + Appium `2.13.1` ✔ |
| **adb 两台设备** | `emulator-5554  device`、`goldens-galaxy-note9.tail70818.ts.net:5555  device` | 均 `device` ✔ |
| **新三件套 PID 与启动时间** | `1943209` 03:57:02、`1943235` 03:57:02、`1943238` 03:57:03（`ps -eo pid,ppid,lstart,args`） | ✔ |
| **主日志持续出新行** | 重启时日志轮转，旧文件归档为 `UShareIPlay_2026-12-15_03-56-39.log`（220480 B）；新 `logs/UShareIPlay.log` 从启动开始增长：`03:57:20`（90 行）→ `03:58:13`（127 行，mtime `03:58:13`）→ `03:58:28`（142 行，mtime `03:58:28`）；末行 `12-15 03:58:28 [I]execute_command_messages:439 - 1/1 commands processed` | 持续出新行 ✔ |
| **部署后新增 `[E]` / `Traceback`** | 新日志全文件 `grep -cE '\[E\]\|Traceback'` = **0**（旧日志基线 17 条为历史，已随轮转归档，未计入新日志） | 0 ✔ |
| **远端代码版本** | `git rev-parse HEAD` = `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c` == squash SHA；新进程起于 03:57:02（ff-merge 之后），已加载本轮改动 | ✔ |
| **远端历史遗留** | `git status --short` = `M appium.sh` / `?? 200` / `?? 260` / `?? 300`（原样保留） | ✔ |

---

## 5. AC-E2E 补验（部署后只读核对）

- 观察窗口：新进程启动后 `2026-12-15 03:57:14` 至 `03:58:53`（约 1.5 分钟，本地时间）。
- 核对方法（只读）：在新 `logs/UShareIPlay.log` 检索
  `dispatch_intake...\+[0-9]+ heat`、`handle_gift_receive...cumulative_heat`、`chat_backfill`、`GIFT_RECEIVE`、`补漏`。
- 结果：**命中 0 条** —— 窗口内没有新的礼物事件，也没有 `chat_backfill` 会话，无法观测同一批 `+N heat` 是否重复 / `cumulative_heat` 是否翻倍。
- 结论：**窗口内无礼物事件，无法观测，AC-E2E 补验顺延**。未向房间发消息、未投递任何公屏命令、未注入后台命令。后续在有真实礼物事件的 `chat_backfill` 会话窗口内按验收报告 §4 方案复核（同一 `chat_backfill` 会话内同一 `+N heat` 只应出现 1 次，`cumulative_heat` 增量应等于公告值之和）。

---

## 6. 本地主工作区同步

- 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay` 当前 HEAD = `645d3faf402a057abe7dc0e9bf6afc8e8aef767f`（本地归档提交 `docs: 归档 run36 巡检的健康与复核报告`），其内容已随 PR #591 的 squash 合并进入 `b86fb0e`，两层历史分叉（同内容、不同 SHA）。
- `git fetch origin --prune` 已执行；`git pull --ff-only origin main` 报 `Not possible to fast-forward, aborting`，**未合并、未 reset、未改动**任何本地文件。
- 主工作区仅有未跟踪 `.commandcode/`（历史遗留，未触碰）。
- 说明：主工作区同步需协调者/收尾阶段决定如何处理本地 `645d3fa`（其与 `b86fb0e` 树差异仅为本轮修复文件）。

---

## 7. 未完成与降级项

1. **AC-E2E 真机端到端**：观察窗口内无礼物事件，无法观测，**顺延**（见 §5）。不阻断部署。
2. **AC-RESIDUAL（信息项，验收报告 §2）**：文本身份去重的固有残余局限（屏尾真实新行重复上一屏头段时可能少记），验收按信息项记录、不阻断；建议后续单独开 issue 按滚动位移 / 行号方案跟进。
3. **主工作区 `main` 未 ff 同步**：本地 `645d3fa` 与 `origin/main` 分叉，`--ff-only` 不可用，已保持原状（见 §6）。
4. **`Ctrl+C` 卡 `threading._shutdown`（run35 O17）**：再次复现，`kill -TERM` 兜底成功；既有观察项，本轮未修。
5. **本地 worktree 分支持续存在**：`fix/gift-receive-backfill-dedup` 因当前 worktree 检出未删除本地分支，远端分支已删。

---

## 8. 是否需要回滚

**不需要回滚**。部署后服务健康（Appium ready、adb 双设备 device、新三件套运行、主日志持续出新行、0 错误），代码版本与 squash SHA 一致。若后续出现异常，回滚方式：`git revert b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c` 推 main 后在 `w1:p9` ff 拉取并重启 `w1:pB` `./run.sh`。
