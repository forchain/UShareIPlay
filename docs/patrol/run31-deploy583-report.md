# Run31 — #583 修复（PR #586）并入产物 + squash 合并 + 远端部署 + 部署后复核 + issue 收口报告

- Run id：`run31-n3-deploy-586`
- 执行角色：Orca worker（task `task_fc38b06774d8`，dispatch `ctx_8e18b0aacf64`），2026-12-14 CST
- 目标：把 #583 修复（PR #586）的独立验收产物并入 PR 分支 → squash 合并（N→1）→ 远端 herdr 面板（`ushare-play-103`）部署 → 部署后复核 → 关闭 issue #583
- 前置放行：`docs/patrol/run31-accept583-report.md` 总判定 **accepted**（gates passed 9 / failed 0 / deferred 1），明确放行 squash 合并 + 部署。
- 使用 worktree：`run31-fix583`（分支 `fix/run31-n3-backfill-duplicate`，PR head）、`run31-accept583`（分支 `accept/pr586`，验收产物）。主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main）。

## 结论速览

| 项 | 结论 |
|---|---|
| 产物并入 + 推送 | 已并入 15 个文件并推送（提交 `7abb61c`）；该 push 触发的 CI `Test` = **SUCCESS**（5m30s） |
| squash 合并 | PR #586 = **MERGED**；合并 SHA **`540da8465295e50b99914aea4e28c86e4f79b634`**；N→1（2→1）成立，三处 SHA 一致 |
| 远端部署 | 远端 HEAD `1634fc73` → **`540da84`**；旧三件套 1708031/1708051/1708055 退出，新三件套 1732114/1732140/1732143 @ 11:42:02–03 CST |
| 部署后复核 | Appium 未重启（PID 1707058，`ready:true`）；adb 两台 `device`；主日志持续推进；新增段 `[W]`=0 / `[E]`=0 / `Traceback`=0；未暂停 |
| issue 收口 | #583 = **CLOSED**（COMPLETED），评论含 PR 链接、合并 SHA、部署时间、验收结论、未验证项 |
| 仍未验证（deferred） | 真机时延、24h `chat.log` soak、屏幕层渲染候选根因 |

## 1. 并入产物与 squash 合并

### 1.1 并入 PR 分支

从 `run31-accept583` / `run31-fix583` 复制下列未提交产物至 `run31-fix583`，用 `diff -r`/`shasum` 校验与源一致后，**仅** `git add` 这些具体路径（未 `git add -A`，未带入 `.commandcode/`、`artifacts/`）：

- `docs/patrol/run31-fix583-report.md`（修复报告，源 shasum `ed492a64…`）
- `docs/patrol/run31-accept583-report.md`（验收报告，源 shasum `64d9313d…`）
- `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/`（整目录 13 文件：`acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`evidence/` 9 件、`probes/run31_n3_accept_probe.py`）

提交信息：`docs(run31): 归档 #583 修复报告与独立黑盒验收产物 (#583)`（提交 `7abb61c`），推送 `fix/run31-n3-backfill-duplicate` 成功（`b5eb3a3..7abb61c`）。该 push 触发的 CI `Test`：**pass 5m30s**（run 49206225394 / job 151375130274）。

### 1.2 Squash 合并

| 项 | 值 |
|---|---|
| PR | **#586** `fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘` |
| base / head 分支 | `main` / `fix/run31-n3-backfill-duplicate` |
| 合并前 PR head | `7abb61cbeaa33ea011c99e065d59a6581538dd8a` |
| PR 内提交数（合并前） | **2**：`b5eb3a37` fix + `7abb61cb` docs |
| 合并前 `mergeStateStatus` | **CLEAN**（`mergeable=MERGEABLE`），CI `Test` = SUCCESS |
| 合并方式 | `gh pr merge 586 --squash`（未 `--merge`/`--rebase`，未 `--delete-branch`，未 force push） |
| 合并结果 | `state=MERGED`，`mergedAt=2026-12-14T03:40:20Z`（= 11:40:20 CST），`mergedBy=forchain` |
| **合并 SHA** | **`540da8465295e50b99914aea4e28c86e4f79b634`** |

N→1 证据【已证实】：

- 合并前 PR 提交清单（2 条）：`b5eb3a37218ce1dc36e61ded9de809813b440a3f`（修复）、`7abb61cbeaa33ea011c99e065d59a6581538dd8a`（docs）→ 合并后单提交 `540da8465295e50b99914aea4e28c86e4f79b634`。
- `git rev-list --count bdaa88c..540da84` = **1**（PR 的 2 个提交被挤成一个）。
- `git rev-list --parents -1 origin/main` = `540da846… bdaa88c761…`，父提交即合并前 `main`。

三处 SHA 一致【已证实】：

| 位置 | SHA |
|---|---|
| PR `mergeCommit`（`gh pr view 586`） | `540da8465295e50b99914aea4e28c86e4f79b634` |
| `origin/main`（`git fetch && git rev-parse origin/main`） | `540da8465295e50b99914aea4e28c86e4f79b634` |
| 本地 `main`（`git merge --ff-only origin/main` 后） | `540da8465295e50b99914aea4e28c86e4f79b634` |

本地主工作区 `git merge --ff-only origin/main` 成功（`bdaa88c` → `540da84`）；未跟踪 `.commandcode/` 与其它巡检报告原样保留，未提交。

## 2. 远端部署（herdr 面板）

- 远端 `tony@192.168.8.103`，machine `ushare-play-103`。全部操作只走 `herdr --machine ushare-play-103 pane run` / `pane read` / `pane list`；未 ssh/scp/rsync、未 attach、未 `pane focus`、未 `herdr server stop`，未动 Appium 面板 `w1:p1`、未改远端 `appium.sh`。
- 面板分工（`pane list` 复核一致）：`w1:p1`=./appium.sh、`w1:pB`=`bash ./run.sh`（服务启停）、`w1:p9`=仓库 shell、`w1:p5`/`w1:pA`/`w1:pC`=logs shell、`w1:p3`=`tail -f ../logs/chat.log`（占用，未使用）、`w2:p1`=ChainerTrader（未使用）。
- **拉取**（`w1:p9`）：`git -c http.version=HTTP/1.1 pull --ff-only origin main` **成功**，远端 HEAD `1634fc73` → **`540da846…`**（当前分支与 `origin/main` 均指向合并 SHA）。
- **停旧进程**（`w1:p9`）：旧三件套 `bash ./run.sh 1708031` / `uv run ushareiplay 1708051` / `python …/bin/ushareiplay 1708055`（起于 10:09:50/51）→ `kill -TERM 1708055`，5s 后 `pgrep` 输出 **`NONE-REMAINING`**，`w1:pB` 回到 shell 提示符。
- **启动**（`w1:pB`）：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`；11:42:16 完成命令模块 / 关键字（4 个）/ 定时器（33 timers）/ 记忆管理器初始化，输出「开始主监控循环…」并进入主循环、`Focus count updated: None -> 5` 开始巡座。
- **Appium 不主动重启**：部署前 `GET /status` = 200 且 `ready:true`、进程在 → 未重启 `w1:p1`。
- 远端历史遗留 ` M appium.sh` 与未跟踪 `260`/`300` cookie 文件：**原样保留**，未 reset/checkout/stash/clean。

### 部署前 / 后进程与 SHA 对比【已证实】

| 项 | 部署前 | 部署后 |
|---|---|---|
| 远端 HEAD | `1634fc73136cf06d6547871451d7aaa12dbd419d` | **`540da8465295e50b99914aea4e28c86e4f79b634`** |
| `bash ./run.sh` | 1708031 @ 2026-12-14 10:09:50 | **1732114 @ 2026-12-14 11:42:02** |
| `uv run ushareiplay` | 1708051 @ 2026-12-14 10:09:51 | **1732140 @ 2026-12-14 11:42:03** |
| `python …/bin/ushareiplay` | 1708055 @ 2026-12-14 10:09:51 | **1732143 @ 2026-12-14 11:42:03** |
| Appium `appium.sh` | 1707058 @ 10:08:17 | **1707058 @ 10:08:17（未变）** |
| 主日志 `UShareIPlay.log` | 旧 run（末段到 11:39:35） | 新 run 首行 11:42:16；旧文件归档为 `UShareIPlay_2026-12-14_11-39-35.log` |

## 3. 部署后复核

- **远端 HEAD**：`git rev-parse HEAD` = **`540da8465295e50b99914aea4e28c86e4f79b634`**（== 合并 SHA）。
- **新三件套**：`bash ./run.sh` **1732114** @ 11:42:02、`uv run ushareiplay` **1732140** @ 11:42:03、`python …/bin/ushareiplay` **1732143** @ 11:42:03；旧 PID 1708031/1708051/1708055 已消失。
- **Appium**：`GET http://127.0.0.1:4723/status` → `{"value":{"ready":true,"message":"…","build":{"version":"2.13.1"}}}`；进程 `/bin/bash ./appium.sh` **1707058**（12-14 10:08:17）**自部署前起未重启**。
- **adb**：`adb devices` → `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（两台均 `device`）。
- **主日志推进**【已证实】：末行时间戳 `11:42:58 → 11:43:36`，文件 6828B → 11552B（mtime 11:42:32 → 11:43:36）；旧文件已轮转为 `UShareIPlay_2026-12-14_11-39-35.log`（56436B）。
- **新增日志段错误计数**：`grep -cF '[W]'` = **0**、`grep -cF '[E]'` = **0**、`grep -cF 'Traceback'` = **0**（无 Traceback，无需分析）。
- **暂停态**：`grep -cF 'paused by'` = **0**，服务未处于 `!stop` 暂停态，主循环正常处理命令（末段可见 `execute_command_messages: 1/1 commands processed`）。

## 4. issue 收口

`gh issue close 583 --repo forchain/UShareIPlay --comment "<…>"` → **CLOSED**（stateReason `COMPLETED`）。

评论含：PR 链接 `https://github.com/forchain/UShareIPlay/pull/586`；合并 SHA `540da8465295e50b99914aea4e28c86e4f79b634`；部署时间 `2026-12-14 11:42 CST` 与远端 HEAD；独立黑盒验收结论（accepted；9 passed / 0 failed / 1 deferred；负向对照：修复前 `bdaa88c` 上 AC-1/AC-2 落盘 2 次 → 修复后 1 次）与验收报告路径 `docs/patrol/run31-accept583-report.md`；部署后复核结论；仍未验证项（真机时延、24h `chat.log` soak、屏幕层渲染候选根因）。

## 5. 遗留与未验证项

| 项 | 状态 | 说明 |
|---|---|---|
| **真机时延** | **未验证** | 部署后即时复核，未做端到端时延测量。 |
| **24h `chat.log` soak** | **未验证** | 需在部署后 24h 统计同批系统公告是否仅落 1 次；本轮未声称通过。 |
| **屏幕层渲染候选根因** | **未验证** | 未复现同批渲染证据，本 issue 按补漏重复落盘路径修复处理。 |
| 远端 ` M appium.sh` + `260`/`300` | 原样保留 | 历史遗留未提交改动，未 reset/checkout/stash/clean。 |
| 本地未跟踪 `.commandcode/` | 未提交 | 保持未跟踪，收尾阶段统一归档。 |
| worktree / 分支清理 | 交收尾节点 | 本 worker 未删除任何 worktree/分支；PR head 分支未删除。 |

## 6. 远端执行的命令清单（全部经 `herdr pane run`）

- 仓库 shell `w1:p9`：`git rev-parse HEAD` / `git status --short` / `pgrep -af 'run.sh|ushareiplay'` / `ps -o pid,lstart,cmd`（部署前后快照）；`curl -s http://127.0.0.1:4723/status`；`pgrep -af appium.sh`；`adb devices`；`ls -la …/UShareIPlay*.log`；`git -c http.version=HTTP/1.1 pull --ff-only origin main`；`kill -TERM 1708055` + `pgrep`（NONE-REMAINING）；`tail -n` 主日志；`grep -cF` / `awk` 统计 `[W]`/`[E]`/`Traceback`/`paused by`。
- 服务面板 `w1:pB`：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（启动新构建，前台常驻）。

## 7. 收尾约定

- 本报告**只写不提交**（归档由收尾节点统一处理）。
- 未改动 `src/`、未新建 PR、未关别的 issue、未重启 Appium、未改远端 `appium.sh`、未删分支、未 force push。
