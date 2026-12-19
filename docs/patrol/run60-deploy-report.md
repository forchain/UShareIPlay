# run60 部署报告（验收 PASS-with-DEFER → squash 合并 db32b83 → herdr 部署 → 部署后复核）

- 验收节点 task：`task_5b94b8160695`；dispatch：`ctx_51c1014766c7`；轮次：run60（2026-12-19 22:00–22:17 CST）；Run：`run_231817b3f81d`。
- 上游巡检：`run60-patrol`（task `task_f4f2087d3cef` / dispatch `ctx_822b7c14956e`），判定 **A（进入修复链，P2-A/P2-B）**；报告 [run60-health-report.md](./run60-health-report.md)、[run60-patrol-report.md](./run60-patrol-report.md) §6.2/§7.2/§8。
- 上游修复：`run60-fix`（task `task_0dd191a89a78` / dispatch `ctx_a4ef13ae6418`），交付 PR **#600**（分支 `fix/run60-patrol-p2`，提交 `1b138cf` 代码 + `216af3d` 修复报告），报告 [run60-fix-report.md](./run60-fix-report.md)（12643 B，sha256 `1aa16992…`，已随 squash 合并进入 main）。
- 验收制品：[docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/](../acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/)（skill `blackbox-acceptance-gate`；contract / precondition / checklist / execution / probes / evidence）。
- 被测构建：PR #600 head `216af3d153859c437968261ea27931814a606164` → squash `db32b83be6a81a5de092be3a47e3089aaafda693`（`fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试） (#600)`，tag/release `v0.350.2`）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 验收判定 | **PASS-with-DEFER**（独立探针候选 13 passed / 修复前基线 7 failed；定向 178 passed；全量 3334 passed；ruff 无新增；CI pass；真机 P2-A/P2-B 再触发为事件驱动/偶发 → DEFER，以修复前生产基线 + 部署后只读冒烟/观察窗替代，不伪造复现） |
| PR 合并 | `gh pr merge 600 --squash --delete-branch` → MERGED @ `2026-12-19T14:11:24Z`；`origin/main` = **`db32b83be6a81a5de092be3a47e3089aaafda693`**；`7ddbc32..origin/main` = **1 个提交**；`216af3d` 与合并树 diff 为空 |
| 自动 tag / release | tag **`v0.350.2`** → `db32b83`；release `v0.350.2 - fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试）`（`2026-12-19T14:11:44Z`）；workflow run `50497271576` success（未手工打 tag） |
| 部署前快照（22:06:16 CST） | HEAD `bddcb92`（#599）；SharePlay PIDs `3480724/3480750/3480753`（15:49:33 起）；Appium PIDs `2880692/2880695`；Appium HTTP 200/ready v2.13.1；adb 双设备；主日志 2982 行 / 275111 B / mtime 22:05:51；TOTAL=2475 W=27 E=1 C=33 TB=0 STOPPED=0 PAUSED=0；events run `20261219-154935-4c5b8ea5`：reinit 0/0/0、recovery.failed=0、request_timeout=0、`state.ready=8191`、`command.result=26`；`timers_running=false`（操作者 21:31:05 `Timer manager stopped`）、`party_id_*=FM15321640`；`room_state.json` 27 B sha256 `71a68c27…` |
| 修复前生产基线探针（22:08 CST） | `events`：snapshots=8431、ready=8246、missing_message_content=185、anchors-only runs=3（最大 16:46:34→16:51:28 **294.0s** n=180）、max ready gap **353.0s**（21:11:48→21:17:41）；main log：`manage_admin:863 - Failed to click user element`=**1**、`sender_nickname`=2、`pressed back to exit unknown page`=**2**、`Non-ready Soul page`=0、`missing message_content anchor`=0、`Recovered Soul ready page`=0 |
| 远端拉取（22:12–22:13 CST） | `git fetch origin && git pull --ff-only origin main` → `bddcb926..db32b83`（含 #600 squash），`PULL_RC=0`；dirty `M appium.sh`、`?? 200/260/300` 未动；Appium 仍 200/ready |
| Appium | 预检 200/ready，**未重启**、未执行 `./appium.sh`；部署后仍为 PIDs `2880692/2880695`、HTTP 200 |
| 停旧 / 起新 | 旧三件套 `3480724/3480750/3480753` 22:13:10 CST SIGTERM（无 `-9`）→ `REMAINING=[]`；`w1:pB` `bash ./run.sh` 起新服务 **`3562736`**（bash run.sh）/ **`3562764`**（uv run ushareiplay）/ **`3562768`**（python ushareiplay）（22:13:18–19 CST） |
| 部署后快照 1（22:13:43 CST） | HEAD `db32b83`；新三件套 PIDs；Appium 200/ready（原 PID）；adb 双设备；主日志新段 79 行 / 6006 B，W=0 E=0 C=0 TB=0；启动标记齐全（22:13:34 `logger 设置完成` ×2、`Loaded 33 timers` ×2、`Timer manager started`、22:13:35 `Room verified at startup: FM15321640`）；新 events run `20261219-221321-d292ee55`（`app.start`/`driver.init.start/ok`） |
| 部署后快照 2（22:14:36 CST） | HEAD `db32b83`；PIDs 未变；Appium 200/ready；主日志 83 行 / 6299 B；W=0 E=0 TB=0；首次 `seat_expansion` 工作期（`ui_lock` acquired 22:13:37；逐座检查）中，`status.json` 尚未生成 |
| 部署后快照 3（22:15:47 CST） | HEAD `db32b83`；PIDs 未变；主日志 118 行 / 9517 B（mtime 22:15:32）W=0 E=0 C=0 TB=0；`state.ready=1`；`status.json` ts 22:15:30 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=1`、`party_id_*=FM15321640`、`timers_running=true`；chat.log 4 行（重启重建） |
| 部署后快照 4（22:16:51 CST） | HEAD `db32b83`；PIDs 未变 `3562736/3562764/3562768`；Appium 200/ready（PID 未变）；adb 双设备；主日志 142 行 / 11623 B（mtime 22:16:13），W=0 E=0 C=0 TB=0 STOPPED=0 PAUSED=0；`state.ready=21`、`command.result=1`；`status.json` ts 22:16:49 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true`；`room_state.json` 未变 |
| 部署后探针（22:15:59 / 22:16:54 CST） | run `20261219-221321-d292ee55` snapshots=22、ready=22、`missing_message_content=0`、anchors-only runs=0、max ready gap=38.0s（22:15:30→22:16:08 工作期）；reinit/recovery/timeout 全 0；main log `manage_admin:863` E=0、`sender_nickname`=0、`pressed back`=0、`missing message_content anchor`=0、`Recovered Soul ready page`=0 |
| 真机冒烟 | 启动标记齐全；`state.ready` 持续推进至 22:16:49（21/22 次）；22 次 `state.snapshot` 均含 `message_content`；真实 `/seat 3` 命令链路正常（展开座检→找到 Macaron→业务拒绝 silent INFO `User Macaron has no empty adjacent seat`）；`timers_running:true`（重启后 `Loaded 33 timers`）；主日志 W=0 E=0 TB=0、无 `Application stopped`/`toggle_paused`；`room_state.json` 未变 |
| issue | 无 open issue（两查询均 `[]`），无需关闭 |
| 遗留物 | `M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`room_state.json` 均未动 |

---

## 1. 验收结论（blackbox-acceptance-gate）

**总体：PASS-with-DEFER（可执行门禁全部通过；真机 P2-A/P2-B 再触发为事件驱动/偶发，标注 DEFER）。**

- 模式：existing implementation（PR #600 候选 = 现有构建修复）；单 worker 节点、任务书要求不派子代理 → 子代理隔离不可用，按单节点降级黑盒模式执行：**独立于 run60-fix 自述**，本节点自写探针、自跑测试/ruff、自采远端基线/部署后快照与日志探针，不采信 fix 报告结论。
- 独立探针 `probes/probe_run60_accept.py`（13 个测试，从不复用 fix 新增测试）：候选 `216af3d` **13 passed in 0.11s**；修复前基线（主工作区 main `7ddbc32`）**7 failed, 6 passed in 0.11s**。证据：`evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`。

| 验收点 | 独立探针输入 → 可观测输出 | 候选 `216af3d` | 基线 `7ddbc32` | 判定 |
|---|---|---|---|---|
| AC-P2A 非就绪房间自愈 | `process_current_screen()` 非就绪（仅 `input_box_entry`）+ 持续事件命中，时钟推进 ≥20s；另一例关聊天窗后锚点就绪 | 阈值后 recovery attempted、close/switch/press_back 各 1、WARNING；关窗即恢复不 back、INFO；负向控制 4 例符合 | 非就绪 2 核心例不恢复（**FAIL**）；负向控制通过 | **PASS**（真机复验 DEFER） |
| AC-P2B `/admin` 重试/诚实关闭/失败清理 | `open_member_profile()` 首等超时再定位重试；延迟卡片复检；`close()` 不消失；`manage_admin` 迟弹卡片清理 | 重试 2 点击/2 查行；延迟卡片 True 1 点击；两次失败 2 点击 False；close 未消失 False；失败路径 `card:dismiss` | 单次失败×3、close True、无 `card:dismiss`（**FAIL**）；负向控制通过 | **PASS**（真机复验 DEFER） |
| AC-TESTS 定向测试 | fix worktree 5 文件 | `178 passed in 3.76s` | — | **PASS** |
| AC-FULL 全量单测 | `pytest tests/ -q`（fix worktree） | `3334 passed in 303.57s (0:05:03)`，FULL_EXIT=0 | — | **PASS** |
| AC-LINT | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 py 文件 | 1 告警（既有 F541） | 1 告警（同一处既有 F541） | **PASS**（无新增） |
| AC-CI | `gh pr checks 600` / `gh pr view 600` | `Test pass 6m30s`（run 50495727309）；MERGEABLE / CLEAN | — | **PASS** |
| AC-MERGE | squash 合并与单一提交 | MERGED `db32b83`；`7ddbc32..origin/main`=1；树 diff 空；tag `v0.350.2` | — | **PASS** |
| AC-DEPLOY | herdr 部署 + 部署后快照 | 见 §2/§3 与 `evidence/deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1/2/3/4.txt` | — | **PASS** |
| AC-SMOKE | 部署后启动/主干冒烟 | 见 §3/§4 | — | **PASS** |
| AC-LIVE | 真机复验 P2-A/P2-B | 部署前基线复现签名；部署后观察窗无复发签名（无触发样本） | — | **DEFER**（见 §4） |
| AC-ISSUE | issue 巡检 | 两查询 `[]` | — | **PASS**（无 issue） |
| AC-CLEANUP | 收尾清理与归档 | 见 [run60-cleanup-report.md](./run60-cleanup-report.md) | — | **PASS** |

**判据未降低**：修复前对照核心探针全部失败（P2-A 2 例、P2-B 5 例），候选全部通过（13/13）。真机两项 P2 的再触发属事件驱动/偶发（下一次礼物公告/chat_backfill 后非就绪、下一次 `/admin 1`），观察窗内无对应样本或无「先有 bug 条件再有修复行为」的可控注入 → 标注 **DEFER** 并留待下一轮 24h 巡检日志复核，不宣称真机复现。

---

## 2. 合并与自动 tag / release

- `gh` 活跃账号 `forchain`（与 `origin` = `https://github.com/forchain/UShareIPlay` 一致）；无需切换，操作后保持 `forchain`。
- `gh pr merge 600 --squash --delete-branch` → exit 0；`gh pr view 600`：`state=MERGED`，`mergedAt=2026-12-19T14:11:24Z`，`mergeCommit=db32b83be6a81a5de092be3a47e3089aaafda693`。合并时本地 worktree 有 untracked `.commandcode/` 导致 `gh` 跳过本地 worktree/分支清理并给出警告（远端分支已删除），本地清理在收尾阶段完成（见 cleanup 报告）。
- 合并核对（`evidence/merge-result.txt`）：
  - `git fetch origin --prune`：`7ddbc32..db32b83 main -> origin/main`、`[deleted] -> origin/fix/run60-patrol-p2`；
  - `git rev-list --count 7ddbc32..origin/main` = **1**（squash 单一提交：`db32b83 fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试） (#600)`）；
  - `git diff --stat 216af3d origin/main` = 空（PR head 树与合并树一致）；
  - 远端 `fix/run60-patrol-p2` refs = 0（已随 `--delete-branch` 删除）；本地 main fast-forward 到 `db32b83`（`git pull --ff-only origin main`）。
- 自动 tag / release（`.github/workflows/pr-tag-release.yml`，**未手工打 tag**）：
  - run `50497271576` `PR Tag & Release` completed success（`2026-12-19T14:11:27Z` 起）；
  - tag `v0.350.2` → `db32b83be6a81a5de092be3a47e3089aaafda693`（`git ls-remote --tags` 确认 `v0.350.2^{}` = `db32b83…`；上一版 `v0.349.2`）；
  - `gh release list`：`v0.350.2 - fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试）`（Latest，`2026-12-19T14:11:44Z`）。

---

## 3. 部署过程（herdr machine `ushare-play-103`；只用 `pane list/read/run`）

面板复核（22:06 CST）：`w1:p1` 标题 `./appium.sh`（Appium）、`w1:pB` 标题 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 服务，focused）、`w1:pA` cwd `~/github.com/forchain/UShareIPlay` 标题普通 shell（仓库 shell，部署脚本目标）、`w1:p3` tail chat.log、`w1:p5`/`w1:pC` logs、`w1:p6` sqlite_web、`w1:p9` 同目录普通 shell（按任务书禁止注入）、`w2:p1` ChainerTrader，共 10 面板与预期一致。全程未用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录；只向 `w1:pA` 注入只读/拉取/停旧/快照脚本、向 `w1:pB` 注入启动命令 `bash ./run.sh`；未向 `w1:p1` 注入（Appium 健康）；未向机器人投递任何命令。

### 3.1 部署前快照（远端 `2026-12-19 22:06:16 CST`，`evidence/pre-deploy-snap.txt`）

- HEAD `bddcb926a15d65c4f91f8a49c2805273e134d94a`（main，#599）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay PIDs `3480724/3480750/3480753`（15:49:33 CST 起）；Appium PIDs `2880692/2880695`（12-17 22:08:50 起）。
- Appium HTTP 200 `ready:true` v2.13.1；adb `emulator-5554` + `goldens-galaxy-note9…:5555`，均 `device`。
- 主日志 2982 行 / 275111 B / mtime `22:05:51`；TOTAL=2475 W=27 E=1 C=33 D=1144 I=1270 TB=0 STOPPED=0 PAUSED=0。
- 启动标记：15:49:46 `logger 设置完成` ×2、`Loaded 33 timers from database`、`Loaded 33 timers on startup`、`Timer manager started`（line 67）、15:49:47 `Room ID updated: None -> FM15321640` / `Room verified at startup`（line 74）；`Timer manager stopped` 1 次 @ 21:31:05（line 2414，操作者停止）。
- events run `20261219-154935-4c5b8ea5`：`reinit.start=0 reinit.ok=0 reinit.error=0 recovery.reinitialized=0 recovery.failed=0 recovery.retry_failed=0 request_timeout=0 state.ready=8191 command.result=26`。
- `status.json`：`InChatReady`、anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`；ts 22:06:14。
- `data/room_state.json` 27 B，mtime 10:16:09，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`；`config.local.yaml` 第 6/7 行 `default_party_id: "FM15321640"` / `party_restart_minutes: 60`。

### 3.2 独立修复前生产基线探针（`evidence/baseline-external-probe.txt`，远端 22:08 CST）

- run `20261219-154935-4c5b8ea5`：snapshots=8431、ready=8246、`missing_message_content=185`、anchors-only runs=3、max ready gap=353.0s（21:11:48→21:17:41，其中 16:46:34→16:51:28 为 **294.0s n=180** 仅 `input_box_entry` 的非就绪 run）。
- 主日志签名：`manage_admin:863 - Failed to click user element`=1（17:22:40 P2-B 历史样本）、`sender_nickname`=2、`pressed back to exit unknown page`=2、`Non-ready Soul page`=0、`missing message_content anchor`=0、`Recovered Soul ready page`=0、`Timer manager stopped`=1、`Timer manager started`=1、`Loaded 33 timers on startup`=1。
- 结论：修复前生产构建 #599 独立复现 P2-A/P2-B 可观测签名，且无新修复的恢复日志。

### 3.3 拉代码、Appium 预检与停旧起新

- 拉取（`evidence/deploy-pull.txt`，22:12–22:13 CST）：`w1:pA` 执行脚本 `git fetch origin` → `git pull --ff-only origin main`：`bddcb926..db32b83`，`PULL_RC=0`，HEAD `db32b83be6a81a5de092be3a47e3089aaafda693`，`git log -1` 显示 `db32b83b (HEAD -> main, tag: v0.350.2, origin/main, origin/HEAD)`；`git status --short` 保持 ` M appium.sh`、`?? 200/260/300`；Appium 仍 HTTP 200 ready。
- Appium：`curl http://127.0.0.1:4723/status` → `{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`、`HTTP_CODE=200`；健康 → **未重启**、未执行 `./appium.sh`；部署后 PIDs `2880692/2880695` 未变。未执行 adb connect（双设备均在线）。
- 停旧（`evidence/deploy-stop.txt`，22:13:10 CST）：对 `3480724 3480750 3480753` 发 `SIGTERM`（无 `-9`）：`SIGTERM 3480724 sent`、`SIGTERM 3480750 sent`、`pid 3480753 not running`；`REMAINING=[]`；`ps` 无 SharePlay 进程；Appium 仍 200/ready。
- 起新：`herdr pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"` → 新服务 **`3562736`**（bash run.sh）/ **`3562764`**（uv run ushareiplay）/ **`3562768`**（python ushareiplay），启动时间 `Sat Dec 19 22:13:18–19 2026` CST；启动日志 22:13:34 `logger 设置完成` ×2、`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`，22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`。

### 3.4 部署后快照 1–4 与探针（`evidence/post-deploy-snap1/2/3/4.txt`、`post-deploy-probe1/2.txt`、`post-deploy-command-check.txt`）

| 快照 | 远端时间 | HEAD | SharePlay PID/启动 | Appium | 主日志 | events / status.json |
|---|---|---|---|---|---|---|
| 1 | 22:13:43 | `db32b83` | `3562736/3562764/3562768` @ 22:13:18–19 | PIDs `2880692/2880695`，200/ready | 79 行 / 6006 B，W0 E0 C0 TB0；启动标记齐全 | run `20261219-221321-d292ee55` 初始 3 行（`app.start`/`driver.init.start/ok`）；status 尚无 |
| 2 | 22:14:36 | `db32b83` | 同 | 同，200/ready | 83 行 / 6299 B（mtime 22:14:34），W0 E0 TB0 | 首次 `seat_expansion` 工作期（`ui_lock` acquired 22:13:37；逐座 `inspect_occupant` 22:14:30/56）；状态尚无 |
| 3 | 22:15:47 | `db32b83` | 同 | 同，200/200 | 118 行 / 9517 B（mtime 22:15:32），W0 E0 C0 TB0 | `state.ready=1`、`command.result=0`；status ts 22:15:30 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=1`、`party_id_*=FM15321640`、`timers_running=true` |
| 4 | 22:16:51 | `db32b83` | 同 | 同，200/ready | 142 行 / 11623 B（mtime 22:16:13），W0 E0 C0 TB0 STOPPED0 PAUSED0 | `state.ready=21`、`command.result=1`；status ts 22:16:49 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true` |

- 部署后探针 1（22:15:59）：run `20261219-221321-d292ee55` snapshots=1 ready=1 missing_mc=0 anchors_only=0；main log `manage_admin` E=0、`sender_nickname`=0、`pressed back`=0、`missing message_content anchor`=0、`Recovered Soul ready page`=0，`Timer manager started`=1，`Loaded 33 timers on startup`=1。
- 部署后探针 2（22:16:54）：snapshots=22 ready=22 missing_mc=0 anchors_only=0 max_ready_gap=38.0s（22:15:30→22:16:08，`command:seat` + `chat_backfill` 工作期）；reinit/recovery/timeout 全 0；main log 上述各签名均 0；last log ts 22:16:13。
- 命令链路（`evidence/post-deploy-command-check.txt`）：真实用户 `/seat 3`（silent）22:15:31 接收 → 22:15:32 展开座位面板 → 22:15:55/56 找到 Macaron → 22:15:57 收起 → `command.result {"prefix":"seat","success":false,"error":"User Macaron has no empty adjacent seat",...}`（既有业务拒绝，silent INFO，非 W/E）；22:15:59–22:16:08 `chat_backfill` `Chat window is open`→`input_box disappeared`→`Chat window closed successfully`，`ui_lock` 释放；部署后 W/E 行 0 条；chat.log 8 行 / 655 B（重启后重建）。
- 房间/座位：启动后首次 `focus_count=4` 触发 `seat_expansion` 展开重扫（22:13:37–22:15:06），输出「专注麦位状态变更（触发源: 专注人数背离展开重扫，专注人数: 4）」第一/二/三排座位（7号 Macaron、8号群主(Joyer)、9号 Outlier、10号 𝐎𝐫𝐞𝐨.！🍪），22:15:06 收起并释放 `ui_lock`；`seat_expansion` 工作期 22:13:37→22:15:06 属启动首次全展开。
- 定时器：重启后 `timers_running: true`（快照 3/4），`Timer manager started` 22:13:34；修复前 21:31:05 的操作者 `Timer manager stopped` 不跨进程持久化，按既有行为重启后恢复运行（本节点未投递命令；如实记录供下一轮运营确认）。
- 房间状态：`party_id_current=party_id_target=FM15321640`、`room_state.json` sha256 `71a68c27…` 未变、`config.local.yaml` 未动；`git status` 保持 ` M appium.sh`、`?? 200/260/300`。

---

## 4. 真机复验与残留风险（AC-LIVE）

- **P2-A（DEFER）**：修复前生产基线有 294s anchors-only run（16:46:34→16:51:28）与 missing_message_content=185；部署后观察窗 missing_message_content=0、anchors-only=0、max ready gap 38s（工作期，含 message_content 无缺失），无 `missing message_content anchor` 或 `Recovered Soul ready page` 日志——窗口内未出现「房间外壳在屏但缺 message_content 持续 ≥20s」的可控触发样本，故 **DEFER**。下一轮需在礼物公告/chat_backfill/标题/主题/Timer 场景核对 20s 阈值触发 WARNING 与恢复后 `state.ready` gap <90s。
- **P2-A 残留风险**：①`press_back` 兜底若真实页面是房间主界面（仅消息列表未渲染），按返回可能触发退出派对/重进（fix 报告 §4；若观测到误退房，下一轮应优先页内刷新）；②20s 阈值内合法长转场可能误触发（目前仅脚本模拟，无真机样本）；③16:46 的 UI 触发源仍无法确证；`chat_backfill` 收尾即时锚点校验未实现。
- **P2-B（DEFER）**：修复前生产基线 `manage_admin:863 - Failed to click user element`=1、`sender_nickname`=2、`pressed back`=2；部署后观察窗均 0——窗口内无 `/admin 1` 命令（无触发样本），故 **DEFER**。下一轮需在 `/admin 1`（含刚重进用户、自目标、房管目标）核对 `command.result success:true`、无 E、无 `sender_nickname` 5s 超时 W、失败路径无 press_back×2，并覆盖 `AlreadyRoomAdmin` 精确分支。
- **P2-B 残留风险**：`close()` 改为按消失结果如实返回，若真机点击无效会从「已关闭」变为 WARNING；在线列表一致性（`Online users count mismatch` D 级）未在本轮修改。
- **基线额外观察**：修复前生产基线另见 353.0s ready gap（21:11:48→21:17:41）与 21:31:05 `Timer manager stopped`（操作者停止）；均非本轮 P2 契约样本，留待下一轮巡检确认。
- **既有验证缺口**：run59-P2-1/P2-2 本轮仍无 to-room_owner 礼物/notice 样本；#598 超时/退避/ctx 无样本；19:00 playlist 首试 stale（自愈）、事件驱动瞬态 W、`play_mode_key` drift 维持 P3；#587/#589/#592/#593 脚本化真机 E2E、#596 markers、run54 #1 `AlreadyRoomAdmin` 仍未验证/未做。观察窗无复发样本不构成「已真机修复」证据，由下一轮巡检日志复核。
