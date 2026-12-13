# Run28 E — PR #581 squash 合并 + 远端部署 + 部署后复核报告

- Run id：`run_15a74339a5a2`
- 执行角色：Orca worker `run28 部署`（task `task_fb09760bc6d7`，dispatch `ctx_c962cbe87e49`），2026-12-13 CST
- 目标：squash 合并 PR #581 → 远端 herdr 面板（`ushare-play-103`）部署 → 部署后复核 AC8 相关证据
- 前置放行：`docs/patrol/run28-accept-report.md` 总判定 **partially passed**（passed 7 / failed 0 / deferred 1），明确「可以进入 squash 合并 + 部署」，AC8（真机 / 24h 日志）为 deferred、需部署后复核。
- 工作目录：主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main）。两个未跟踪巡检报告（`run28-health-report.md`、`run28-patrol-report.md`）原样保留，未提交。

## 1. Squash 合并

| 项 | 值 |
|---|---|
| PR | **#581** `fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘` |
| base / head | `main` / `fix/run28-patrol-regressions`（head SHA `4f105f4f0bdcc0a73ddafb22024171c60fa5d1be`） |
| PR 内提交数 | **2**：`a917f7c` fix + `4f105f4` docs(accept report) |
| 合并前 CI | `CI` / `Test` = **SUCCESS**（5m3s，run 49084153550 / job 150985621796） |
| 合并前 `mergeStateStatus` | **CLEAN**（首次快照曾为 `UNSTABLE`，系该 head 上 CI 重跑进行中；跑绿后转 CLEAN 再合并） |
| 账号 | 远端 `forchain/UShareIPlay` → `gh auth switch -h github.com -u forchain`；合并后**已切回 `OutlierChainer`**（`gh api user` 复核 = `OutlierChainer`） |
| 合并方式 | `gh pr merge 581 --squash`（未 `--merge`/`--rebase`，未 `--delete-branch`，未 force push，未改写已合并历史） |
| 合并结果 | `state=MERGED`，`mergedAt=2026-12-13T07:59:15Z`（= 15:59:15 CST），`mergedBy=forchain` |
| **合并 SHA** | **`cf8fed7879b889b0d78a8602259b3df0d42d7882`** |

N→1 证据【已证实】：

- `git rev-list --count 17f30ac..cf8fed7` = **1**（PR 的 2 个提交被挤成一个）。
- `git rev-list --parents -1 origin/main` = `cf8fed7… 17f30ac…`，父提交即合并前 `main`（`17f30ac`）。
- 三处 SHA 一致【已证实】：

| 位置 | SHA |
|---|---|
| PR `mergeCommit`（`gh pr view 581`） | `cf8fed7879b889b0d78a8602259b3df0d42d7882` |
| `origin/main`（`git fetch && git rev-parse origin/main`） | `cf8fed7879b889b0d78a8602259b3df0d42d7882` |
| 本地 `main`（`git merge --ff-only origin/main` 后） | `cf8fed7879b889b0d78a8602259b3df0d42d7882` |

- 本地主工作区 `git merge --ff-only origin/main` 成功（`17f30ac` → `cf8fed7`，10 文件变更）；
  未跟踪的 `.commandcode/`、`run28-health-report.md`、`run28-patrol-report.md` 原样保留，未提交。

## 2. 远端部署（herdr 面板）

- 远端：`tony@192.168.8.103`，machine `ushare-play-103`。全部操作只走 `herdr pane run` / `pane read`；
  未 ssh / scp / rsync、未 attach、未 `pane focus`、未 `herdr server stop`，未向面板注入普通文本，未动 Appium 面板 `w1:p1`、未改远端 `appium.sh`。
- 面板实时快照（`pane list`）与分工：
  - `w1:p1` title `./appium.sh` → **Appium 面板**（未操作）
  - `w1:pB` title `bash ./run.sh` → **服务面板**（部署启停）
  - `w1:p9` cwd `.../UShareIPlay` 普通 shell → **仓库 shell**（拉取/快照/健康检查）
  - `w1:p5` cwd `.../forchain/logs` → logs shell（仅做网络诊断）
  - `w1:p3` 为 `tail -f ../logs/chat.log` 占用面板，未使用
- **拉取**（`w1:p9`）：首次 `git pull --ff-only origin main` 因 GitHub SSL 连接卡死后超时
  （`fatal: unable to access … SSL connection timeout`，连接停在某个后端约 5 分钟后断开）；
  诊断确认 `curl -4` 到 `…/info/refs?service=git-upload-pack` 为 HTTP 200 / 1.6s、无 IPv6；
  改用 **`git -c http.version=HTTP/1.1 pull --ff-only origin main`** 重试 **成功**，
  远端 HEAD `d3e8feb` → **`cf8fed7`**（fast-forward，10 files）。
  `git status --short` 仍为历史遗留 **` M appium.sh`**（原样保留，未 reset / checkout / stash / clean）。
- **停旧进程**（`w1:p9` 脚本）：旧三件套 `bash ./run.sh 1276939` / `uv run ushareiplay 1276966` /
  `python …/bin/ushareiplay 1276969`（起于 2026-12-13 01:29:12/13）→ `kill -TERM 1276969`，
  3s 后核对 **`NONE-REMAINING` / `SCAN-EMPTY`**，`w1:pB` 回到 shell 提示符。
- **启动**（`w1:pB` 服务面板）：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`；
  16:08:46 完成命令模块 / 关键字 / 定时器（33 timers） / 记忆管理器初始化并进入主监控循环。
- **Appium 不主动重启**：部署前 `GET /status` = 200 且 `ready:true`、进程在 → 未重启 `w1:p1`。

### 部署前 / 后进程与 SHA 对比【已证实】

| 项 | 部署前 | 部署后 |
|---|---|---|
| 远端 HEAD | `d3e8feb34df6a715a45942849c48f82bea111101`（pre-fix，run25 merge） | **`cf8fed7879b889b0d78a8602259b3df0d42d7882`**（run28 merge） |
| `bash ./run.sh` | 1276939 @ 2026-12-13 01:29:12 | **1475358 @ 2026-12-13 16:08:29** |
| `uv run ushareiplay` | 1276966 @ 2026-12-13 01:29:13 | **1475392 @ 2026-12-13 16:08:29** |
| `python …/bin/ushareiplay` | 1276969 @ 2026-12-13 01:29:13 | **1475396 @ 2026-12-13 16:08:30** |
| 主日志 `UShareIPlay.log` | 旧 run（末段到 16:08:04） | 新 run 首行 **16:08:45**；旧文件归档为 `UShareIPlay_2026-12-13_16-08-04.log` |

## 3. 部署后复核

- **Appium**：`GET http://127.0.0.1:4723/status` → **HTTP 200**，`{"value":{"ready":true,…,"build":{"version":"2.13.1"}}}`（16:09:19、16:11:15 两次一致）。
  Appium 进程 `/bin/bash ./appium.sh` **1258755**（12-13 00:06:34）与 `node …/appium` **1258763**（00:06:35）
  **自部署前起未重启**，无需重启、未重启。
- **adb**：`adb devices -l` → `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（两台均 `device`）。
- **SharePlay 新进程**：`bash ./run.sh` **1475358** @ 16:08:29、`uv run ushareiplay` **1475392** @ 16:08:29、
  `python …/bin/ushareiplay` **1475396** @ 16:08:30（对比旧 PID 1276939/1276966/1276969，确认换构建）。
- **主日志推进**【已证实】：末行时间戳 `16:09:03 → 16:10:22 → 16:11:38`，文件从 6084B 增长到 10902B；
  16:12:50 CST 复核时末行 `16:11:38`，与当前时间差 **≈72s**（< 正常空闲上限 455s）。
  新日志首行 `12-13 16:08:45`，与旧 run 归档文件名 `…_16-08-04.log` 衔接。
- **chat.log**：末条 `12-13 16:09:43`（`Macaron成为了管理员` / `标题已更新为: 猜你喜欢-沉浸刷歌`），窗口内为事件驱动写入，无异常。

## 4. 结论与残留

- **合并**：PR #581 squash 为 **`cf8fed7`**，主干 +1 提交（2→1），PR / 远端 / 本地三处 SHA 一致。
- **部署**：远端 `pull --ff-only` 至 `cf8fed7`；新服务 **PID 1475396 @ 2026-12-13 16:08:30**；
  Appium `/status` 200 `ready:true` 且进程未重启；两台 adb 设备 `device`；主日志时间戳持续推进。

### 残留 / 待办（本阶段不假装通过）

| 项 | 状态 | 说明 |
|---|---|---|
| **AC8 真机 / 24h 日志复核** | **deferred → 下一轮巡检** | 严格跨路径回声应为 0、自身消息/系统通知不再各落 2 行，需在**部署后 24h** 统计 chat.log；本轮仅完成构建切换与即时健康复核，**未声称 AC8 已通过**。 |
| GitHub SSH/SSL 连接抖动 | 已规避 | 远端直连 GitHub 偶发 `SSL connection timeout`；本次改用 HTTP/1.1 重试成功。后续若复现，优先 `git -c http.version=HTTP/1.1` 重试。 |
| 远端 ` M appium.sh` | 原样保留 | 历史遗留未提交改动，按约定未 reset/checkout/stash/clean，未修改远端 `appium.sh`。 |
| 本地未跟踪巡检报告 | 未提交 | `run28-health-report.md`、`run28-patrol-report.md` 与 `.commandcode/` 保持未跟踪，收尾阶段统一归档。 |
| 本地 worktree / 分支清理 | 交协调者 | 本次 worker 位于主工作区，未删除任何 worktree/分支；PR head 分支未删除。 |

## 5. 远端执行的命令清单（全部经 `herdr pane run`）

- 仓库 shell `w1:p9`：
  - base64 上传脚本并执行：`date` / `git rev-parse HEAD` / `git status --short` / `ps -eo pid,lstart,args | grep -E 'run\.sh|ushareiplay'`（部署前快照）
  - `git pull --ff-only origin main`（首次，SSL timeout 失败）
  - `git -c http.version=HTTP/1.1 pull --ff-only origin main`（重试，成功）
  - `kill -TERM 1276969` + `ps` 校验（NONE-REMAINING）
  - `curl -s http://127.0.0.1:4723/status` / `ps … appium` / `adb devices -l` / `ls -la …/UShareIPlay.log` / `head` / `tail`
- 服务面板 `w1:pB`：
  - `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（启动新构建，前台常驻）
- logs shell `w1:p5`（仅诊断）：
  - `ps -eo pid,etime,args | grep -E 'git (pull|fetch)|git-remote'`、`ss -tni …`、
    `getent ahosts github.com`、`curl -4/-6 … /info/refs?service=git-upload-pack`

## 6. 收尾约定

- 本报告**先不提交**（收尾阶段统一归档到 main）。
- gzip/临时脚本均在远端 `/tmp/run28_*.sh` 与本地 scratchpad，无仓库副作用。
