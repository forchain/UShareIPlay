# run61 部署报告（验收 PASS-with-DEFER → squash 合并 a9b5efe → herdr 部署 → 部署后复核）

- 验收节点 task：`task_17ff0ebddfcf`；dispatch：`ctx_2c641c273b41`；轮次：run61（2026-12-20 01:24–01:47 CST）；Run：`run61`。
- 上游巡检：`run61-patrol`（task `task_5c3e75504292` / dispatch `ctx_6777583c8963`），判定 **A（进入修复链，P2-A~P2-F）**；报告 [run61-health-report.md](./run61-health-report.md)、[run61-patrol-report.md](./run61-patrol-report.md) §6.2/§7.2/§8。
- 上游修复：`run61-fix`（task `task_ef31a7df571b` / dispatch `ctx_b4e7038383ba`），交付 PR **#601**（分支 `fix/run61-patrol-p2`，提交 `e097b0d` 代码 + `da36951` 修复报告），报告 [run61-fix-report.md](./run61-fix-report.md)（14838 B，sha256 `ed7de407…`，已随 squash 合并进入 main）。
- 验收制品：[docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/](../acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/)（skill `blackbox-acceptance-gate`；contract / precondition / checklist / execution / probes / evidence）。
- 被测构建：PR #601 head `da369510339f35d8905d1a076e226b95b90b817e` → squash `a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`（`fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一） (#601)`，tag/release `v0.351.2`）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志 `/home/tony/github.com/forchain/logs`。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 验收判定 | **PASS-with-DEFER**（独立探针候选 19 passed / 修复前基线 12 failed + 7 负向控制 passed；定向 212 passed；全量 3342 passed；ruff 候选 18 / 基线 20 无新增；CI pass；六项 P2 真机再触发为事件驱动/偶发 → DEFER，以修复前生产基线 + 部署后只读冒烟/观察窗替代，不伪造复现） |
| PR 合并 | `gh pr merge 601 --squash --delete-branch` → MERGED @ `2026-12-19T17:38:39Z`；`origin/main` = **`a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`**；`fd7a0b5..origin/main` = **1 个提交**；`da36951` 与合并树 diff 为空 |
| 自动 tag / release | tag **`v0.351.2`** → `a9b5efe`；release `v0.351.2 - fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一）`（`2026-12-19T17:38:55Z`）；workflow run `50518474641` success（未手工打 tag） |
| 部署前快照（01:34:35 CST） | HEAD `db32b83`（#600）；SharePlay PIDs `3562736/3562764/3562768`（12-19 22:13:18–19 起）；Appium PIDs `2880692/2880695`；Appium HTTP 200/ready v2.13.1；adb 双设备；主日志 2606 行 / 223478 B / mtime 01:33:40；TOTAL=2133 W=29 E=4 C=66 TB=1 STOPPED=0 PAUSED=8；events run `20261219-221321-d292ee55`：reinit 3/3/0、recovery.reinitialized=3、recovery.failed=0、request_timeout=1、`state.ready=3628`、`command.result=20`；`timers_running=true`、`party_id_*=FM15321640`；`room_state.json` 27 B sha256 `71a68c27…` |
| 修复前生产基线探针（01:36:02 CST） | 当前构建 #600：`Error performing swipe`=**1**、`Traceback`=**1**、`cannot find input box entry`=**1**、`Failed to switch to Soul app`=**1**、`达到最大滑动次数`=**5**、`未找到座位面板按钮`=6、`Driver reinitialized`=3、`Failed to find greet button`=3、`pressed back to exit unknown page`=4；#599 段轮转日志 `Search entry not found`=**2**、`Failed to query music in playlist`=**2**、`Playback failed ... 粤语经典`=2；六项新修复 marker 全 0 |
| 远端拉取（01:39:45 CST） | `git fetch origin` + `git pull --ff-only origin main` → `db32b83..a9b5efe`（含 #601 squash + tag `v0.351.2`），`PULL_RC=0`；dirty `M appium.sh`、`?? 200/260/300` 未动；Appium 仍 200/ready；adb 双设备 |
| Appium | 预检 200/ready，**未重启**、未执行 `./appium.sh`；部署后仍为 PIDs `2880692/2880695`、HTTP 200 |
| 停旧 / 起新 | 旧三件套 `3562736/3562764/3562768` 01:40:28 CST SIGTERM（无 `-9`）→ `REMAINING=[]`；`w1:pB` `bash ./run.sh` 起新服务 **`3610524`**（bash run.sh）/ **`3610552`**（uv run ushareiplay）/ **`3610555`**（python ushareiplay）（01:40:54–55 CST） |
| 部署后快照 1（01:41:51 CST） | HEAD `a9b5efe`；新三件套 PIDs；Appium 200/ready（原 PID）；adb 双设备；主日志新段 8121 B，TOTAL=98 W=0 E=0 C=0 TB=0 STOPPED=0 PAUSED=0；启动标记齐全（01:41:07 `logger 设置完成` ×2、`Loaded 33 timers` ×2、`Timer manager started`、`Room verified at startup: FM15321640`）；新 events run `artifacts/20261220-014056-7a6c10db/`（初始 `seat_expansion` 至 01:41:51 释放） |
| 部署后快照 2（01:42:17 CST） | HEAD `a9b5efe`；PIDs 未变；Appium 200/ready；主日志 121 行级 TOTAL=121 W=0 E=0 TB=0；`state.ready=1`；`status.json` ts 01:42:06 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=1`、`party_id_*=FM15321640`、`timers_running=true` |
| 部署后快照 3（01:43:48 CST） | HEAD `a9b5efe`；PIDs 未变；Appium 200/ready；TOTAL=134 W=0 E=0 C=0 TB=0 STOPPED=0 PAUSED=0；`state.ready=48`；`status.json` ts 01:43:47 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true`；`room_state.json` 未变；主日志末行 01:43:47 |
| 部署后探针（01:43:15 / 01:44:36 CST） | run `20261220-014056-7a6c10db` events=238、snapshots=76（anchors 全 both）、ready=76（first 01:42:06，last 01:44:35，max gap 20.0s，>90s=0）；reinit/recovery/timeout 全 0；`command.result=1`（真实 `/seat` 业务拒绝 silent INFO）；主日志 W=0 E=0 TB=0；旧签名与新 marker 全 0 |
| 真机冒烟 | 启动标记齐全；`state.ready` 持续推进至 01:44:35（76 次）；76 次 `state.snapshot` 均含 `message_content`；真实 `/seat` 命令链路正常（展开座检→找到 Macaron→业务拒绝 silent INFO `User Macaron has no empty adjacent seat`）；`timers_running:true`；主日志 W=0 E=0 TB=0、无 `Application stopped`/`toggle_paused`；`room_state.json` 未变 |
| issue | 无 open issue（两查询均 `[]`），无需关闭 |
| 遗留物 | `M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`room_state.json` 均未动 |

---

## 1. 验收结论（blackbox-acceptance-gate）

**总体：PASS-with-DEFER（可执行门禁全部通过；六项 P2 真机再触发为事件驱动/偶发，标注 DEFER）。**

- 模式：existing implementation（PR #601 候选 = 现有构建修复）；单 worker 节点、任务书要求不派子代理 → 子代理隔离不可用，按单节点降级黑盒模式执行：**独立于 run61-fix 自述**，本节点自写探针、自跑测试/ruff、自采远端基线/部署后快照与日志探针，不采信 fix 报告结论。
- 独立探针 `probes/probe_run61_accept.py`（19 个测试，从不复用 fix 新增测试）：候选 `da36951` **19 passed in 0.35s**；修复前基线（主工作区 main `fd7a0b5`）**12 failed, 7 passed in 0.25s**。证据：`evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`。

| 验收点 | 独立探针输入 → 可观测输出 | 候选 `da36951` | 基线 `fd7a0b5` | 判定 |
|---|---|---|---|---|
| AC-P2A 手势降级 / 暂停守卫 / 锚点归一 | `swipe()` 瞬态 W3C 异常；滚动前 paused；`normalize_match=True` 空白折叠；默认精确匹配 | 只 W 无 E；paused 0 swipe + INFO；折叠命中；默认不命中 | E+Traceback；2 次 swipe；TypeError（3 核心 FAIL）；负向通过 | **PASS**（真机复验 DEFER） |
| AC-P2B 邀请 stale 重试 / 收起无面板不刷 W | `click_invite()` stale 后重读行；两次 stale；`collapse()`/`expand()` 无按钮 | 重试成功/两次上限/正常单点/collapse DEBUG 无 W/expand 仍 W | 首次 stale 直接 False；仅 1 次点击；collapse 刷 W（3 核心 FAIL）；负向通过 | **PASS**（真机复验 DEFER） |
| AC-P2C `send_message` 入口重试 | 首次缺入口、次等成功；两次都缺；暂停 | 收窗重试成功；再失败 W 无 E；暂停不等待 | 1 次等待直接 E（2 核心 FAIL）；暂停通过 | **PASS**（真机复验 DEFER） |
| AC-P2D `switch_to_app` 恢复后重试 | activate 失败→reinit→重试；正常单次 | True + 2 次激活 + `recovery.retry` | None + `no_retry`（1 核心 FAIL）；负向通过 | **PASS**（真机复验 DEFER） |
| AC-P2E QQ 音乐搜索入口回退 | 首页 `search_entry` 缺→搜索框→二次等待；双失败；正常直入 | `home_nav` + 2 次等待 + 回退点击；双失败 W；正常直入 | 首次缺即返回 None；无回退无 W（2 核心 FAIL）；负向通过 | **PASS**（真机复验 DEFER） |
| AC-P2F 补漏锚点归一 + 账本保留 | `_scan_missed_history` 锚点丢失；锚点找到 | 传 `normalize_match=True` + 账本保留 + INFO；找到路径回底 | 无 kwarg + 账本清空（1 核心 FAIL）；负向通过 | **PASS**（真机复验 DEFER） |
| AC-TESTS 定向测试 | 10 个测试文件（候选） | `212 passed in 43.06s` | — | **PASS** |
| AC-FULL 全量单测 | `pytest tests/ -q`（候选） | `3342 passed in 316.90s (0:05:16)`，FULL_EXIT=0 | — | **PASS** |
| AC-LINT | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 源 + 9 测试 | 18 告警（既有类型） | 20 告警（既有类型；候选 ≤ 基线、无新增） | **PASS** |
| AC-CI | `gh pr checks 601` / `gh pr view 601` | `Test pass 5m56s`（run 50516108228）；MERGEABLE / CLEAN | — | **PASS** |
| AC-MERGE | squash 合并与单一提交 | MERGED `a9b5efe`；`fd7a0b5..origin/main`=1；树 diff 空；tag `v0.351.2` | — | **PASS** |
| AC-DEPLOY | herdr 部署 + 部署后快照 | 见 §3 与 `evidence/deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1/2/3.txt` | — | **PASS** |
| AC-SMOKE | 部署后启动/主干冒烟 | 见 §3/§4 | — | **PASS** |
| AC-LIVE | 真机复验 P2-A~F | 部署前基线复现旧签名；部署后观察窗旧签名/新 marker 无复发（无触发样本） | — | **DEFER**（见 §4） |
| AC-ISSUE | issue 巡检 | 两查询 `[]` | — | **PASS**（无 issue） |
| AC-CLEANUP | 收尾清理与归档 | 见 [run61-cleanup-report.md](./run61-cleanup-report.md) | — | **PASS** |

**判据未降低**：修复前对照核心探针全部失败（12 例覆盖 P2-A~P2-F 六项），候选全部通过（19/19 含 7 个负向控制）。六项 P2 的真机再触发均为事件驱动/偶发（`!stop` 中断扫描、用户进房 auto-invite、用户返回 greet、`!stop` resume、整点 playlist 派生、chat_backfill 锚点丢失），观察窗内无对应样本且未投递任何机器人命令 → 标注 **DEFER** 并留待下一轮 24h 巡检日志复核，不宣称真机复现。

---

## 2. 合并与自动 tag / release

- `gh` 活跃账号 `forchain`（与 `origin` = `https://github.com/forchain/UShareIPlay` 一致）；无需切换，操作后保持 `forchain`。
- `gh pr merge 601 --squash --delete-branch` → MERGE_RC=0；`gh pr view 601`：`state=MERGED`，`mergedAt=2026-12-19T17:38:39Z`，`mergeCommit=a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`。
- 合并核对（`evidence/merge-result.txt`）：
  - `git fetch origin --prune`：`fd7a0b5..a9b5efe main -> origin/main`、`[deleted] origin/fix/run61-patrol-p2`；
  - `git rev-list --count fd7a0b5..origin/main` = **1**（squash 单一提交：`a9b5efe fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一） (#601)`）；
  - `git diff --stat da36951 origin/main` = 空（PR head 树与合并树一致）；
  - 远端 `fix/run61-patrol-p2` refs = 0（已随 `--delete-branch` 删除）；本地 main fast-forward 到 `a9b5efe`（`git pull --ff-only origin main`）。
- 自动 tag / release（`.github/workflows/pr-tag-release.yml`，**未手工打 tag**；`evidence/tag-release.txt`）：
  - run `50518474641` `PR Tag & Release` completed success（`2026-12-19T17:38:42Z` 起）；
  - tag `v0.351.2` → `a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`（`git ls-remote --tags` 确认 `v0.351.2^{}` = `a9b5efe…`；上一版 `v0.350.2`）；
  - `gh release list`：`v0.351.2 - fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一）`（Latest，`2026-12-19T17:38:55Z`）。

---

## 3. 部署过程（herdr machine `ushare-play-103`；只用 `pane list/read/run`）

面板复核（01:24 CST）：`w1:p1` 标题 `./appium.sh`（Appium）、`w1:pB` 标题 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 服务，focused）、`w1:pA` cwd `~/github.com/forchain/UShareIPlay` 标题普通 shell（仓库 shell，部署脚本目标）、`w1:p3` tail chat.log、`w1:p5`/`w1:pC` logs、`w1:p6` sqlite_web、`w1:p9` 同目录普通 shell（按任务书禁止注入）、`w2:p1` ChainerTrader，共 10 面板与预期一致。全程未用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录；只向 `w1:pA` 注入只读/拉取/停旧/快照脚本、向 `w1:pB` 注入启动命令 `bash ./run.sh`；未向 `w1:p1` 注入（Appium 健康）；未向机器人投递任何命令。

### 3.1 部署前快照（远端 `2026-12-20 01:34:35 CST`，`evidence/pre-deploy-snap.txt`）

- HEAD `db32b83be6a81a5de092be3a47e3089aaafda693`（main，#600）；`git status --short`：` M appium.sh`、`?? 200`、`?? 260`、`?? 300`。
- SharePlay PIDs `3562736/3562764/3562768`（12-19 22:13:18–19 CST 起）；Appium PIDs `2880692/2880695`（12-17 22:08:50 起）。
- Appium HTTP 200 `ready:true` v2.13.1；adb `emulator-5554` + `goldens-galaxy-note9…:5555`，均 `device`。
- 主日志 2606 行 / 223478 B / mtime `01:33:40`；TOTAL=2133 W=29 E=4 C=66 D=978 I=1056 TB=1 STOPPED=0 PAUSED=8。
- 启动标记：12-19 22:13:34 `logger 设置完成` ×2、`Loaded 33 timers from database`、`Loaded 33 timers on startup`、`Timer manager started`；22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup`；`Timer manager paused/resumed` 各 4 次（操作者 `!stop` 暂停/恢复，无 stopped）。
- events run `20261219-221321-d292ee55`：`reinit.start=3 reinit.ok=3 reinit.error=0 recovery.reinitialized=3 recovery.failed=0 recovery.retry_failed=0 request_timeout=1 state.ready=3628 command.result=20`。
- `status.json`：ts 01:34:34 `InChatReady`、anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`。
- `data/room_state.json` 27 B，mtime 12-19 10:16:09，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`；`config.local.yaml` 第 6/7 行 `default_party_id: "FM15321640"` / `party_restart_minutes: 60`。

### 3.2 独立修复前生产基线探针（`evidence/baseline-external-probe.txt`，远端 01:36:02 CST）

- 当前构建 #600 `UShareIPlay.log`：`Error performing swipe`=1、`Swipe action rejected by driver`=0、`座位失败`=13、`invite_user_to_seat`=15、`cannot find input box entry`=1、`cannot find input box entry after one retry`=0、`Failed to switch to Soul app`=1、`Search entry not found`=0、`Opened QQ Music search page via search box`=0、`达到最大滑动次数`=5、`补漏锚点未找到`=0、`missing message_content anchor`=0、`Recovered Soul ready page`=0、`运行时已暂停，中止扫描`=0、`未找到座位面板按钮`=6、`重新定位并重试一次`=0、`Driver reinitialized`=3、`Failed to find greet button`=3、`pressed back to exit unknown page`=4、`Application stopped`=0、`Traceback`=1。
- 末 15 条 E/W 显示：23:25:03 `send_message:157` E；00:55:12 `invite_user_to_seat:1492` E `HTTPConnectionPool ... Read timed out (read timeout=90.0)`（非 stale 分支）；00:58/01:01/01:05 `_toggle` W×3；01:08:01 `sweep` 达到最大滑动次数；01:08:38 `_read_first_track` StaleObjectException W；01:18:23/24 标题更新限频 W×2（均部署前 #600 段）。
- `#599` 段轮转日志 `UShareIPlay_2026-12-19_22-12-29.log`：`Search entry not found`=2、`Failed to query music in playlist`=2、`Playback failed: mode=playlist, query=粤语经典`=2、`Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found`=2。
- 结论：修复前生产构建 #600/#599 独立复现六项 P2 历史签名，且六项新修复 marker 全 0。

### 3.3 拉代码、Appium 预检与停旧起新

- 拉取（`evidence/deploy-pull.txt`，01:39:45 CST）：`w1:pA` 执行脚本 `git fetch origin` + `git pull --ff-only origin main`：`db32b83b..a9b5efe6`，`PULL_RC=0`，HEAD `a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`（tag `v0.351.2`）；`git status --short` 保持 ` M appium.sh`、`?? 200/260/300`；Appium 仍 HTTP 200/ready；adb 双设备。
- Appium：`curl http://127.0.0.1:4723/status` → `{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`、`HTTP_CODE=200`；健康 → **未重启**、未执行 `./appium.sh`；部署后 PIDs `2880692/2880695` 未变。未执行 adb connect（双设备均在线）。
- 停旧（`evidence/deploy-stop.txt`，01:40:28 CST）：对 `3562736 3562764 3562768` 发 `SIGTERM`（无 `-9`）：三条 `SIGTERM sent`；`REMAINING=[]`；`ps` 无 SharePlay 进程；Appium 仍 200/ready。
- 起新：`herdr pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"` → 新服务 **`3610524`**（bash run.sh，01:40:54）/ **`3610552`**（uv run ushareiplay，01:40:55）/ **`3610555`**（python ushareiplay，01:40:55）CST；启动日志 01:41:07 `logger 设置完成` ×2、`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`、`Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`。

### 3.4 部署后快照 1–3 与探针（`evidence/post-deploy-snap1/2/3.txt`、`post-deploy-probe1/2.txt`）

| 快照 | 远端时间 | HEAD | SharePlay PID/启动 | Appium | 主日志 | events / status.json |
|---|---|---|---|---|---|---|
| 1 | 01:41:51 | `a9b5efe` | `3610524/3610552/3610555` @ 01:40:54–55 | PIDs `2880692/2880695`，200/ready | 8121 B，TOTAL=98 W0 E0 C0 TB0 STOPPED0 PAUSED0；启动标记齐全 | 新 run `20261220-014056-7a6c10db`（`state.ready=0`，初始 `seat_expansion` 至 01:41:51 释放）；status 尚无；`room_state.json` sha 未变 |
| 2 | 01:42:17 | `a9b5efe` | 同 | 同，200/ready | TOTAL=121 W0 E0 C0 TB0 | `state.ready=1`；status ts 01:42:06 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=1`、`party_id_*=FM15321640`、`timers_running=true` |
| 3 | 01:43:48 | `a9b5efe` | 同 | 同，200/ready | TOTAL=134 W0 E0 C0 TB0 STOPPED0 PAUSED0 | `state.ready=48`；status ts 01:43:47 `InChatReady` anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_*=FM15321640`、`timers_running=true`；`room_state.json` sha `71a68c27…` 未变；末行 01:43:47 |

- 部署后探针 1（01:43:15）：run `20261220-014056-7a6c10db` events=97；snapshots=29（anchors 全 both）、ready=29（first 01:42:06，last 01:43:13，max gap 20.0s）；reinit/recovery/timeout 全 0；`command.result=1`（seat 业务拒绝）；主日志 W0 E0 TB0。
- 部署后探针 2（01:44:36）：events=238；snapshots=76（anchors 全 both）、ready=76（first 01:42:06，last 01:44:35，max ready gap 20.0s，>90s=0）；reinit/recovery/timeout 全 0；`command.result=1`；主日志 TOTAL=134 W0 E0 TB0 STOPPED0 PAUSED0（mtime 01:43:47）；旧签名与新 marker 全 0；最后一条日志 01:43:47 `send_playing_message`（末行时间戳自启动 01:41:07 推进）。
- 命令链路：真实用户 silent `/seat` 01:42:07 接收 → 01:42:08 展开座位面板 → 01:42:23/24 检查 4 号桌找到 Macaron → 01:42:24 收起 → 01:42:25 `command.result {"prefix":"seat","success":false,"error":"User Macaron has no empty adjacent seat",...}`（既有业务拒绝，silent INFO，非 W/E）；在线用户刷新（01:42:03–06 `Updated online users list: 5 users`）正常。
- 房间/座位：启动首次 `focus_count: None -> 5` 触发 `seat_expansion`（01:41:09–01:41:51），输出第一/二/三排座位（2号 星靥★、7号 Macaron、8号 群主(Joyer)、9号 管理(Outlier)、10号 管理(𝐎𝐫𝐞𝐨.！🍪)），专注人数联动命令入队，01:41:51 收起并释放 `ui_lock`。
- 定时器：重启后 `timers_running: true`（快照 2/3、status 01:43:47），`Timer manager started` 01:41:07；`Timer manager stopped` 0；本节点未投递命令。
- 房间状态：`party_id_current=party_id_target=FM15321640`、`room_state.json` sha256 `71a68c27…` 未变、`config.local.yaml` 未动；`git status` 保持 ` M appium.sh`、`?? 200/260/300`。

---

## 4. 真机复验与残留风险（AC-LIVE）

- **六项 P2 真机复验（DEFER）**：修复前生产基线（`evidence/baseline-external-probe.txt`）在 #600 段复现 `Error performing swipe`=1（Traceback=1）、`cannot find input box entry`=1、`Failed to switch to Soul app`=1、`达到最大滑动次数`=5、`未找到座位面板按钮`=6、`Driver reinitialized`=3、`request_timeout`=1；在 #599 段复现 `Search entry not found`=2、`Failed to query music in playlist`=2、`Playback failed ... 粤语经典`=2。部署后观察窗（01:41–01:44 CST）旧签名与六项新修复 marker（`Swipe action rejected by driver`、`运行时已暂停，中止扫描`、`重新定位并重试一次`、`cannot find input box entry after one retry`、`Opened QQ Music search page via search box`、`补漏锚点未找到`、`missing message_content anchor`、`Recovered Soul ready page`）全部 0——窗口内没有对应触发事件（无 `!stop` 暂停/恢复、无用户进房 auto-invite、无用户返回 greet、无整点 Timer 派生、无 chat_backfill 锚点丢失），且本节点未投递任何命令，故六项均 **DEFER**，不伪造复现。
- **P2-A 残留风险**：`InvalidElementStateException` 之外异常仍 E+Traceback；暂停中止扫描可能少补几条历史（与暂停语义一致）；`normalize_match` 只折叠空白，不处理 emoji/截断/系统公告前缀差异；下一轮在 `!stop` 中断 `chat_backfill` 时确认 INFO `运行时已暂停，中止扫描`、无 Traceback、`ui_lock` 释放。
- **P2-B 残留风险**：只重试一次；连续两次 stale 仍 E；暂停中断 invite 的入口守卫未加入 use case；`collapse` 无按钮不再 W（面板实际仍展开时靠下一轮展开检测）；下一轮在用户进房 auto-invite 时确认重定位重试、无 `_toggle 收起` W×2。
- **P2-C 残留风险**：`send_message` 未主动收起席板/资料卡/抽屉，只收聊天窗重试一次；覆盖层长时间独占仍返回可恢复错误 W（非 E）；下一轮 follower/greet 路径确认 `after one retry` 与消息成功。
- **P2-D 残留风险**：仅放宽 `switch_to_app`；`close_app` 等写操作仍 `retry=False`；`driver.request_timeout` 与线性退避仍无样本；下一轮 `!stop` resume 确认 `recovery.retry` 且 `/recommend off` 不再 `success:false`。
- **P2-E 残留风险**：只覆盖 `home_nav` 分支（5s+5s），未改 `navigate_to_element` 通用行为与既有超时层级；下一轮整点 playlist/keyword 派生确认 `Opened QQ Music search page via search box` 与双试同路径超时消失。
- **P2-F 残留风险**：真实锚点未命中根因未被生产 DOM 证实；保留账本后重进房间 10 分钟 TTL 内同文本补漏行会被抑制（实时路径不受影响）；`bidirectional=False` 未变；下一轮 `sweep` 仍出现时应见 INFO `补漏锚点未找到，保留已派发账本…` 且账本不再清空。
- **部署前基线额外观察（超出 PR #601 范围）**：修复前 #600 段另有 `invite_user_to_seat` E `HTTPConnectionPool ... Read timed out (90.0)`（00:55:12，非 stale；events `request_timeout=1`）、`_toggle` W×3（00:58/01:01/01:05）、`sweep` 1 次（01:08:01，累计 5）、`_read_first_track` StaleObjectException W（01:08:38）、标题更新限频 W×2（01:18:23/24）；留待下一轮巡检分类。
- **既有验证缺口**：run59-P2-1/P2-2 仍无生产样本；#600 P2-A 恢复分支/P2-B 重试关闭分支未触发；#598 超时/退避/ctx 无样本；P3 观察项（`get_element_text` W×7、事件驱动瞬态 W、`play_mode_key` drift、`Online users count mismatch`）未动；#587/#589/#592/#593 脚本化真机 E2E、#596 markers、run54 #1 `AlreadyRoomAdmin` 仍未验证/未做。观察窗无复发样本不构成「已真机修复」证据，由下一轮巡检日志复核。
