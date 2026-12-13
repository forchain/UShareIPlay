# Run30 — PR #584 squash 合并 + 远端部署 + 部署后复核报告

- Run：run30（控制台命令优先级 / #582）；本节点 task `task_782af191d734`，dispatch `ctx_e1f035251901`，2026-12-14 CST
- 目标：squash 合并 PR #584 → 远端 herdr 面板（`ushare-play-103`）部署 → 部署后复核 → 关闭 issue #582
- 前置放行：黑盒验收第 3 轮独立复验 **PASS**（`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/reverification-round3.md`，证据提交 `4d84855`；核心 8/8、R1_defect=0、R2_defect=0、契约 7/7、全量 3248 passed），裁决原文「允许下游 squash 合并并部署」。
- 未验证项（仅 3 条，部署后复核）：真机时延 <30s、30–60min 跨整点 soak、取消/让位后不落库。
- 工作目录：主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main）。未跟踪的 `.commandcode/` 原样保留，未提交。

## 结论速览

| 项 | 结论 |
|---|---|
| PR #584 | **MERGED**（squash，7 → 1） |
| 合并 SHA | **`768ec45cbe0d1778ea4546a6496d432397acf213`** |
| N→1 | `git rev-list --count 149e1f4..768ec45` = **1** |
| 三处 SHA 一致 | PR `mergeCommit` = `origin/main` = 本地 `main` = `768ec45` |
| 远端 HEAD | `cf8fed7` → **`768ec45`** |
| 新服务进程 | python **1568443 @ 2026-12-14 00:10:46**（旧 1550486 @ 12-13 22:26:36） |
| Appium | `GET /status` **200 / `ready:true`**，进程 **未重启**（1550347 / 1550357 @ 22:26:16） |
| adb | `emulator-5554`、`goldens-galaxy-note9.tail70818.ts.net:5555` 均 `device` |
| 主日志 | 新文件自 `00:10:58` 起写入；事件段推进至 `00:12:40`；进程存活由 CPU tick 增量证实 |
| 当前日志错误 | `[E]`=0、`[W]`=0、Traceback=0；未处于 `!stop` 暂停态 |
| issue #582 | **CLOSED**（`2026-12-13T16:13:46Z`） |
| 未验证 | 真机时延 <30s、30–60min soak、取消后不落库（见 §5） |

## 1. Squash 合并 PR #584

| 项 | 值 |
|---|---|
| PR | **#584** `fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出` |
| base / head | `main` / `fix/run30-console-command-priority`（head `4d8485524b5b40d9be7e3807f7ead089480cddce`） |
| 合并前 `main` | `149e1f4ff09a73f9736bb83b646e66fa94393045` |
| PR 内提交数 | **7** |
| 合并前 CI | `CI` / `Test` = **SUCCESS**（4m58s，run 49131602151 / job 151135730606） |
| 合并前 `mergeStateStatus` | **CLEAN**（`mergeable=MERGEABLE`） |
| 账号 | `gh auth switch -h github.com -u forchain`（`gh api user` = `forchain`）；合并及关单后**已切回 `OutlierChainer`**复核 |
| 合并方式 | `gh pr merge 584 --squash`（未 `--merge`/`--rebase`，未 `--delete-branch`，未 force push） |
| 合并结果 | `state=MERGED`，`mergedAt=2026-12-13T16:09:15Z`（= 2026-12-14 00:09:15 CST），`mergedBy=forchain` |
| **合并 SHA** | **`768ec45cbe0d1778ea4546a6496d432397acf213`** |

合并前 PR 内 7 个提交（`gh pr view 584`）：

| # | SHA | 标题 |
|---|---|---|
| 1 | `0b756038` | fix(run30): 控制台命令在事件批次边界入队并优先于批量队列 (#582) |
| 2 | `a8e88f03` | fix(run30): 为普通命令补齐步骤级让出与待发送取消 (#582) |
| 3 | `b9029115` | docs(acceptance): run30 #582 黑盒验收通过（PR #584） |
| 4 | `eaa06ecd` | docs(acceptance): run30 #582 复验判定 FAIL（R1/R2 用户可见缺陷） |
| 5 | `316257d5` | fix(run30): 让位结果不再当失败渲染，普通发言延迟后补发 (#582) |
| 6 | `9a023f35` | fix(run30): 删除让位旧形状兼容层，统一走显式 deferred 契约 (#582) |
| 7 | `4d848552` | docs(acceptance): run30 #582 第 3 轮复验判定 PASS（R1/R2 缺陷消除） |

合并后对照：7 个提交 → **单个** `768ec45`。

N→1 证据【全部来自实际命令输出】：

- `git rev-list --count 149e1f4..768ec45` = **1**。
- `git rev-list --parents -1 origin/main` = `768ec45… 149e1f4…`，父提交即合并前 `main`。
- 三处 SHA 一致：

| 位置 | SHA |
|---|---|
| PR `mergeCommit`（`gh pr view 584`） | `768ec45cbe0d1778ea4546a6496d432397acf213` |
| `origin/main`（`git fetch && git rev-parse origin/main`） | `768ec45cbe0d1778ea4546a6496d432397acf213` |
| 本地 `main`（`git merge --ff-only origin/main`） | `768ec45cbe0d1778ea4546a6496d432397acf213` |

- 本地 `git merge --ff-only origin/main`：`149e1f4..768ec45` 快进，38 files changed，3296 insertions(+)，27 deletions(-)。

## 2. 远端部署（herdr 面板）

- 远端：`tony@192.168.8.103`，machine `ushare-play-103`。全部操作只走 `herdr pane run` / `pane read`；未 ssh / scp / rsync、未 attach、未 `pane focus`、未 `herdr server stop`。
- 面板分工（`pane list` 复核）：`w1:p1` = `./appium.sh`（未操作）、`w1:pB` = `./run.sh`（启停）、`w1:p9` = 仓库 shell（拉取/快照/核对）、`w1:p3` 为 `tail -f chat.log` 占用面板（未使用）。
- 远端 `git status --short` 始终只有历史遗留 **` M appium.sh`**（未 reset / checkout / stash / clean / touch）。
- 远端另观察到两个未跟踪文件 `260`、`300`（非本节点创建，原样保留，未删除）。

**拉取**（`w1:p9`）：`git -c http.version=HTTP/1.1 pull --ff-only origin main` → `PULL_EXIT=0`，远端 HEAD `cf8fed7879b889b0d78a8602259b3df0d42d7882` → **`768ec45cbe0d1778ea4546a6496d432397acf213`**（fast-forward）。

**停旧进程**（`w1:p9`）：旧三件套 `bash ./run.sh 1550459` @ 22:26:35、`uv run ushareiplay 1550483` @ 22:26:36、`python …/bin/ushareiplay 1550486` @ 22:26:36 → `kill -TERM 1550486` → 3s 后核对 **`NONE-REMAINING`**，`w1:pB` 回到 shell 提示符。

**启动**（`w1:pB`）：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`；日志显示 `00:10:58` 完成 handlers/managers、命令模块、定时器、记忆管理器、控制台线程，`00:10:59` **`开始主监控循环...`**。

**Appium 不主动重启**：部署前 `GET http://127.0.0.1:4723/status` = HTTP 200 `ready:true`（build 2.13.1），进程 `1550347 / 1550357` @ 22:26:16 在；未在 `w1:p1` 执行任何命令。

### 部署前 / 后对比【已证实】

| 项 | 部署前 | 部署后 |
|---|---|---|
| 远端 HEAD | `cf8fed7879b889b0d78a8602259b3df0d42d7882`（run28 merge） | **`768ec45cbe0d1778ea4546a6496d432397acf213`**（run30 merge） |
| `bash ./run.sh` | 1550459 @ 2026-12-13 22:26:35 | **1568415 @ 2026-12-14 00:10:45** |
| `uv run ushareiplay` | 1550483 @ 2026-12-13 22:26:36 | **1568440 @ 2026-12-14 00:10:46** |
| `python …/bin/ushareiplay` | 1550486 @ 2026-12-13 22:26:36 | **1568443 @ 2026-12-14 00:10:46** |
| 主日志 `UShareIPlay.log` | 旧 run（末段到 22:29:31） | 新 run 首行 **00:10:58**；旧文件归档为 `UShareIPlay_2026-12-13_22-29-31.log` |

## 3. 部署后复核

| 项 | 证据 |
|---|---|
| Appium `/status` | `CODE=200`，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`（00:13 时段两次一致） |
| Appium 进程 | `/bin/bash ./appium.sh` **1550347** @ 12-13 22:26:16；`node …/appium` **1550357** @ 22:26:16；**未重启** |
| adb | `emulator-5554 device product:lineage_waydroid_x86_64`；`goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F` |
| 新 SharePlay 进程 | `bash ./run.sh` **1568415** @ 00:10:45、`uv run ushareiplay` **1568440** @ 00:10:46、`python …` **1568443** @ 00:10:46（对比旧 PID，确认换构建） |
| 远端 HEAD | `768ec45cbe0d1778ea4546a6496d432397acf213`（= 合并 SHA） |
| 主日志推进 | 00:11:06.734 / 7136B（末行 00:11:06）→ 00:12:07.207 / 10515B（末行 00:12:07）→ 00:13:15 / 13018B（末行 00:12:40） |
| 日志静默期 | 00:12:40 之后无新行直到 00:17:30；**非卡死**：python 1568443 `Sl+` 存活，`/proc` utime+stime **882→933**（00:16:06→00:16:26，20s 内 51 ticks ≈ 2.5% CPU），循环仍在轮询。静默符合项目「无行为触发不写日志」策略。 |
| 当前日志错误计数 | `[E]`=**0**、`[W]`=**0**、`Traceback`=**0**（截至 00:17:30 采样） |
| 暂停态 | `runtime is paused by !stop` 命中 **0**；未暂停。未发送任何 `!stop`/`!start`。 |
| 旧日志归档 | `UShareIPlay_2026-12-13_22-29-31.log`（19298B），当前 `UShareIPlay.log` 为 00:10:58 起的新 run |

说明：部署后即时日志段（00:10:58–00:12:40）内的 `Failed to apply for seat, because User Macaron has no empty adjacent seat` 属于 `:seat` 的**真实业务失败**（相邻座位已满），不是 R1 的「让位被当失败」回归；R1 的新形状为 `{"deferred": "operator_pending"}`，与 error_template 无关。该条为业务分支的静默命令结果，未广播到房间（`Silent command suppressed screen message`）。

## 4. Issue #582 收口

- `gh issue close 582 --repo forchain/UShareIPlay --comment "…"` → **CLOSED**，`closedAt=2026-12-13T16:13:46Z`（= 2026-12-14 00:13:46 CST），`stateReason=COMPLETED`。
- 评论包含：验收裁决（PASS，第 3 轮）+ 报告路径 + PR 链接 `https://github.com/forchain/UShareIPlay/pull/584` + squash 合并 SHA + 部署时间戳 + 部署后复核结论 + 仍【未验证】的 3 条。
- 操作后已 `gh auth switch -h github.com -u OutlierChainer`，`gh api user` 复核 = `OutlierChainer`。

## 5. 遗留与未验证项

| 项 | 状态 | 说明 |
|---|---|---|
| **真机时延 < 30s** | **未验证** | 需在部署后的真实房间观测 `/skip` 从控制台输入到 `console message added to queue` 的时延；本轮不向生产注入命令。 |
| **30–60min 跨整点 soak** | **未验证** | 需持续运行并跨整点观察；本轮仅完成构建切换与即时复核。 |
| **取消/让位后不落库** | **未验证** | 需在真实让位场景核对 chat.log 无对应 `Entered message` / `Topic updated` / 邀请落库记录。 |
| 远端 ` M appium.sh` | 原样保留 | 历史遗留未提交改动，未重置/未修改。 |
| 远端未跟踪 `260`、`300` | 原样保留 | 非本节点创建，未删除；收尾时可核查。 |
| PR head 分支 | 未删除 | 未使用 `--delete-branch`。 |
| 本地未跟踪 `.commandcode/` | 未提交 | 按约定保持未跟踪。 |
| 本报告与 execution-report 更新 | 只写不提交 | 归档由收尾 task 统一处理。 |

## 6. 远端执行的命令清单（全部经 `herdr pane run`）

- 仓库 shell `w1:p9`：`date` / `git rev-parse HEAD` / `git status --short` / `ps -eo pid,lstart,args`（部署前快照）；`git -c http.version=HTTP/1.1 pull --ff-only origin main`；`kill -TERM 1550486` + `NONE-REMAINING` 校验；`curl -s http://127.0.0.1:4723/status`；`adb devices -l`；`stat` / `head` / `tail` / `grep` 日志计数；`/proc/1568443/stat` CPU tick 采样。
- 服务面板 `w1:pB`：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（启动新构建，前台常驻）。
- 多行脚本均以 base64 经 `w1:p9` 执行，避免面板命令拼接转义问题；临时脚本只在 `/tmp`，无仓库副作用。
