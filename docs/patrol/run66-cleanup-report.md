# run66 巡检收尾报告（归档 → 清理 → issue 核对 → 远端只读复核）

- Run id：`run_4b5ddb186f80`；轮次：run66（2026-12-21 00:0x–01:4x CST）。
- 本节点：收尾 worker，task `task_20b8dc70342d` / dispatch `ctx_0d69c16505c4`（`minimax-code` 首次成功派发）。
- 上游输入：[run66-health-report.md](./run66-health-report.md)、[run66-patrol-report.md](./run66-patrol-report.md)（判定 **A**，唯一必修项 **P2-C**）、[run66-fix-report.md](./run66-fix-report.md)、[run66-accept-report.md](./run66-accept-report.md)（**PASS-with-DEFER**）、[run66-deploy-report.md](./run66-deploy-report.md)（部署 `e3f8145` / tag `v0.354.2`）。
- 修复链：PR **#607** → squash 单提交 **`e3f814592f78e2a6c4927d9aa035f3ff929bf200`**（`fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`）→ tag `v0.354.2` → 远端 `ushare-play-103` 已部署。
- 口径参考：[run65-cleanup-report.md](./run65-cleanup-report.md)。

---

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 归档提交 | **`345f996`** `docs: 归档 run66 巡检与验收报告`（28 files / 2,832 insertions，**仅 `docs/` 路径**） |
| 归档 push | **成功**：`e3f8145..345f996  main -> main`；`git ls-remote origin refs/heads/main` = `345f99671e7b22aa94c71cfd525e1b07b41efd7c` ✅ |
| 主工作区基线 | 先 `git pull --ff-only origin main` 从 `ef088d2` 快进到 `e3f8145`（squash 合并提交），再归档 |
| worktree 清理 | `run66-fix`（`/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix`）已通过 **Orca** `orca worktree rm --force` 删除；`git worktree list` 仅剩主工作区 `main`（`345f996`）；`orca worktree list` 本仓库仅剩 `main`，`childWorktreeIds: []` |
| 本地分支清理 | `fix/occupied-seat-screen-message-defer`（`93ddf9b`）、`run66-fix`（`ef088d2`）**均已删除**；`git branch -a \| grep -iE "run66\|occupied-seat"` → 无输出；**历史分支未动** |
| 远端分支 | `git ls-remote --heads origin '*occupied-seat*' '*run66*'` → **空**（已随 PR #607 合并删除） |
| issue 关闭 | 本轮**纳入开发计划的 issue 清单为空** ⇒ **无需关闭任何 issue，未调用 `gh issue close`**；`gh issue list --state open` = `[]`、`gh pr list --state open` = `[]`、PR #607 `MERGED` / `closingIssuesReferences=[]` |
| agent 清理 | run66 的 10 个 dispatch 全部 settled：`released=6`、`retained=0`、`reclaimable=0`、`release_pending=0`、`release_unknown=0`；`active=1` = **本收尾 worker 自己**（编排者终端 `term_544c5b58-…` 未动） |
| 远端只读复核（01:43:32–01:43:33 CST） | HEAD `e3f8145` / `main` / tag `v0.354.2`；SharePlay PIDs `3953686/3953714/3953717` **未重启**；Appium `2880692/2880695` HTTP 200 / `ready:true` v2.13.1；adb 双设备探活 `rc=0`（72ms / 91ms）；主日志 257→**334** 行持续增长、**W=0 / E=1 / Traceback=1**（已知启动期瞬态）；`status.json` = `InChatReady` + 双锚点 + `ui_lock=unlocked` + `queue_size=0` + `FM15321640`×2 + **`timers_running=true`** |
| **AC-LIVE** | **未触发 / 未验证** —— 三签名在主日志与新 run events 中**全 0**；**不得写「已修复」** |
| 产品代码 / 部署 / 远端写入 | **未改产品代码、未再部署、未重启服务、未合并 PR、未 force push、未投递机器人命令**；远端仅注入只读脚本到仓库 shell |

---

## 1. 归档（一个 docs 提交）

### 1.1 提交文件清单（28 files, 2,832 insertions）

显式路径 `git add`（**未使用 `git add -A` / `git add .`**；`.commandcode/` 未进入暂存区），`git diff --cached --stat` 仅 `docs/` 路径：

| # | 文件 | 类别 |
|---:|---|---|
| 1 | `docs/patrol/run66-health-report.md` | 巡检（健康快照） |
| 2 | `docs/patrol/run66-patrol-report.md` | 巡检（主报告） |
| 3 | `docs/patrol/run66-accept-report.md` | 验收 |
| 4 | `docs/patrol/run66-deploy-report.md` | 部署 |
| 5 | `docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/acceptance-contract.md` | 验收制品 |
| 6 | 同目录 `precondition-report.md` | 验收制品 |
| 7 | 同目录 `testing-checklist.md` | 验收制品 |
| 8 | 同目录 `execution-report.md` | 验收制品 |
| 9 | 同目录 `probes/run66_probe.py` | 验收制品 |
| 10 | 同目录 `evidence/` 共 **19** 个证据文件（`binding.txt`、`diff-scan.txt`、`final-git-status.txt`、`pr-and-issue-metadata.txt`、`probe-baseline.txt`、`probe-candidate.txt`、`pytest-architecture.txt`、`pytest-full-candidate.txt`、`pytest-seat-check.txt`、`pytest-seat-targeted.txt`、`r1-newtest-baseline.txt`、`r1-newtest-candidate.txt`、`r1-r2-static-evidence.txt`、`r2-soul-handler-retry.txt`、`remote-postsnapshot-incident.txt`、`remote-snap1.txt`、`remote-snap2.txt`、`remote-snap3.txt`、`snapshot-script.sh`） | 验收制品 |

- **说明**：`docs/patrol/run66-fix-report.md` **已随 squash 合并进入 main**（位于 `e3f8145`），**未重复提交**。
- **说明**：`.commandcode/`、`artifacts/` 等无关未跟踪文件**未进入暂存区**（`git status --short` 在提交后仅剩 `?? .commandcode/`）。

### 1.2 快进与提交证据

```text
# 主工作区基线快进（squash 合并后 main 已含新代码）
$ git fetch origin && git log --oneline -3 origin/main
e3f8145 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）
ef088d2 docs: 归档 run65 巡检收尾报告
49aa859 docs: 归档 run65 巡检与验收报告

$ git diff --stat 93ddf9b origin/main      # PR head 树 == squash 合并树
（输出为空）

$ git pull --ff-only origin main
error: The following untracked working tree files would be overwritten by merge:
	docs/patrol/run66-fix-report.md
Aborting

# 处理：主工作区那份未跟踪副本与 origin/main 版本逐字节相同（squash 已带入该文件）
$ diff -u <(git show origin/main:docs/patrol/run66-fix-report.md) docs/patrol/run66-fix-report.md
（无差异 → IDENTICAL；备份保留于 /tmp/run66-fix-report.untracked.bak.md）
$ rm docs/patrol/run66-fix-report.md && git pull --ff-only origin main
Updating ef088d2..e3f8145
Fast-forward
 docs/patrol/run66-fix-report.md           | 143 ++++++++++++++++++++++
 src/ushareiplay/modules/seat/use_cases.py |  48 +++++-----
 tests/test_seat_check.py                  | 128 ++++++++++++++
 3 files changed, 295 insertions(+), 24 deletions(-)
$ diff -q /tmp/run66-fix-report.untracked.bak.md docs/patrol/run66-fix-report.md
→ IDENTICAL（内容完整还原，来自 origin/main）

# 归档提交
$ git add docs/patrol/run66-health-report.md docs/patrol/run66-patrol-report.md \
        docs/patrol/run66-accept-report.md docs/patrol/run66-deploy-report.md \
        docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/
$ git diff --cached --stat
 → 28 files changed, 2832 insertions(+)，仅 docs/ 路径
$ git commit -m "docs: 归档 run66 巡检与验收报告"
[main 345f996] docs: 归档 run66 巡检与验收报告
```

### 1.3 push 证据与账号纪律

```text
# 首次 push 被拒（关键：gh 切账号不足以改变 push 身份）
$ git push origin main
remote: Permission to forchain/UShareIPlay.git denied to OutlierChainer.
fatal: unable to access 'https://github.com/forchain/UShareIPlay/': The requested URL returned error: 403

# 原因：credential.helper 链为 osxkeychain → gh auth git-credential，osxkeychain 优先
$ git config --show-origin --get-all credential.https://github.com.helper
file:/Users/tonyoutlier/.gitconfig  osxkeychain
file:/Users/tonyoutlier/.gitconfig  !/opt/homebrew/bin/gh auth git-credential

# 处置：切 forchain + 本次 push 仅用 gh 凭据（不改动仓库配置）
$ gh auth switch -h github.com -u forchain            # SWITCH_RC=0
$ git -c credential.helper= -c credential.helper='!/opt/homebrew/bin/gh auth git-credential' push origin main
To https://github.com/forchain/UShareIPlay
   e3f8145..345f996  main -> main                      # PUSH_RC=0
$ git ls-remote origin refs/heads/main
345f99671e7b22aa94c71cfd525e1b07b41efd7c	refs/heads/main
$ gh auth switch -h github.com -u OutlierChainer       # 切回
✓ Switched active account for github.com to OutlierChainer
```

- push 走 `origin`（`forchain/UShareIPlay`）；**未 force push、未 rebase、未改远端历史**。
- `gh` 账号最终为 `OutlierChainer`（active）；本轮**无 issue 写操作**，故除 push 外无其它 `gh` 写操作。

---

## 2. worktree / 分支 / agent 清理

### 2.1 agent 关闭 / 释放清单（run66 全部 dispatch）

| dispatch | task | 节点 | 收尾前状态 | 处置 | 终态 |
|---|---|---|---|---|---|
| `ctx_db513450876c` | `task_b7494b1c8cd9` | 巡检 | succeeded / exited / released | 无需处置 | `succeeded · exited · released` |
| `ctx_7c05e80b0bed` | `task_d072bd5e43d9` | 修复 | succeeded / **unverifiable** / **retained** | **`orca orchestration worker-release`** | `succeeded · exited · released` |
| `ctx_928b00a9dafb` | `task_933187470833` | PR | succeeded / exited（`handedOnTo=ctx_9b39dea8a160`） | 无需处置 | `succeeded · exited` |
| `ctx_9b39dea8a160` | `task_fd77f1c920cd` | PR follow-up | succeeded / exited / released | 无需处置 | `succeeded · exited · released` |
| `ctx_638b3f1c5b0a` | `task_a83e93334b07` | 验收 | succeeded / exited（`handedOnTo=ctx_f42178954e73`） | 无需处置 | `succeeded · exited` |
| `ctx_f42178954e73` | `task_8e920f8b84a7` | 验收 follow-up | succeeded / exited / released | 无需处置 | `succeeded · exited · released` |
| `ctx_b2b5bfe119f0` | `task_15d562f0323a` | 部署 | succeeded / exited（`handedOnTo=ctx_bb70a10ecb2f`） | 无需处置 | `succeeded · exited` |
| `ctx_bb70a10ecb2f` | `task_f299e1bab247` | 部署 follow-up | succeeded / exited / released | 无需处置 | `succeeded · exited · released` |
| `ctx_80f759572f12` | `task_20b8dc70342d` | 收尾（首次，command-code） | **stopped / process_stopped / released** | 编排者已 `worker-stop`（见 §6 第 8 条） | `stopped · exited · released` |
| `ctx_0d69c16505c4` | `task_20b8dc70342d` | 收尾（本 worker） | ready / live / active | **不关闭自己** | `ready · live · active`（`worker_done` 后自然结束） |

- 释放结果：`orca orchestration worker-release --dispatch ctx_7c05e80b0bed` → `state=released processAction=closed_agent_terminal`。
- **说明**：`/quit` → `/exit` 路径**未能使用**——`orca orchestration send --to dispatch:ctx_7c05e80b0bed --body "/quit"` 被拒（`task_not_found: Dispatch ctx_7c05e80b0bed is not a helper of Dispatch ctx_0d69c16505c4`，该 worker 由**编排者**而非本 worker 启动，只有协调者/启动者才能派活）。因该 dispatch 已 `succeeded / settled`，按口径直接走 `worker-release`，**未调用 `worker-stop`**。
- 终态桶核对（`--run run_4b5ddb186f80`）：`active=1`（仅本 worker）、`retained=0`、`reclaimable=0`、`release_pending=0`、`release_unknown=0`、`released=6` → **无 `working` / `reclaimable` / live 残留**。
- **未关闭编排者终端**（`term_544c5b58-b2d8-4a60-b24a-1465ef799763`）；未动其它项目终端。

### 2.2 worktree 删除前核对

| 核对项 | 结果 |
|---|---|
| worktree 路径 / 分支 / HEAD | `/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix`；`fix/occupied-seat-screen-message-defer` @ `93ddf9b`（`b592034` 代码 + `93ddf9b` 报告） |
| 是否已合并到 main（squash 树等价） | `git diff --stat 93ddf9b origin/main` **输出为空**（PR head 树 == squash 合并树 `e3f8145`）；`git diff --stat 93ddf9b e3f8145` 同为空 |
| worktree 未提交改动 | `git -C …/run66-fix diff --stat`（未暂存）为空；`git -C …/run66-fix diff --cached --stat`（已暂存）为空 —— **无代码/配置改动** |
| worktree 未跟踪文件 | `.commandcode/taste`（agent 会话数据）；`docs/patrol/run66-{accept,deploy,health,patrol}-report.md` 与 acceptance 目录副本 —— 逐个 `diff` 与主工作区**完全一致**（已随本次归档进入 main），删除**不丢内容** |
| 远端分支 | `git ls-remote --heads origin '*occupied-seat*' '*run66*'` 为空（已随 PR #607 squash 合并删除） |

### 2.3 删除动作与结果

```text
$ orca worktree rm --worktree path:/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix --force --json
→ {"ok": true, "result": {"removed": true, "branchDeleted": false, "branchDeleteOutcome": "skipped"}}

$ git branch -D fix/occupied-seat-screen-message-defer run66-fix
→ Deleted branch fix/occupied-seat-screen-message-defer (was 93ddf9b).
→ Deleted branch run66-fix (was ef088d2).

# 核对
$ git worktree list
/Volumes/Data/github.com/forchain/UShareIPlay 345f996 [main]
$ git worktree prune && git worktree list
/Volumes/Data/github.com/forchain/UShareIPlay 345f996 [main]
$ orca worktree list | grep -A3 UShareIPlay
e47d7c81-…::/Volumes/Data/github.com/forchain/UShareIPlay  refs/heads/main  host=local
displayName: main
childWorktreeIds: []                      ← 无 run66-fix 残留
$ git branch -a | grep -iE "run66|occupied-seat"
→ NONE
$ git ls-remote --heads origin '*occupied-seat*' '*run66*'
→ （空）
$ git status --short
?? .commandcode/                           ← 仅剩 agent 会话数据（永不提交）
```

- 删除使用 **Orca worktree 能力**（`orca worktree rm`），**未手工 `rm -rf` 绕过**；Orca 因 squash 合并（非祖先关系）跳过分支删除属预期，随后 `git branch -D` 显式删除两个本轮产物分支。
- **未删除任何历史分支**（`fix/run63-*`、`fix/run65-*` 等旧轮次分支保持原样）。

---

## 3. issue / PR 关闭核对

| 项 | 结果 |
|---|---|
| 本轮纳入开发计划的 issue 清单 | **空**（巡检 §4 四条只读查询全 `[]`：`assignee=forchain+ready-for-agent` / 全部 open issues / open PR / ready-for-agent 不限 assignee） |
| `gh issue list --repo forchain/UShareIPlay --state open --limit 20` | **空** |
| `gh pr list --repo forchain/UShareIPlay --state open` | **空** |
| PR #607 | `state=MERGED`、`mergedAt=2026-12-20T17:20:47Z`、`mergeCommit.oid=e3f814592f78e2a6c4927d9aa035f3ff929bf200`、`headRefName=fix/occupied-seat-screen-message-defer`、`closingIssuesReferences=[]` |
| 处置 | **未调用 `gh issue close`**（无纳入 issue）；**未关任何不属于本轮的 issue**；PR 正文无 `Closes`，GitHub 自动关闭链路不适用 |

---

## 4. 远端只读复核（收尾前一次）

- 目标：`tony@192.168.8.103` = herdr machine `ushare-play-103`。
- 方式：**仅** `herdr --machine ushare-play-103 pane list / read / run`。先 `pane list` 核对面板身份，**只向仓库 shell `w1:pA`** 注入只读脚本（base64 分块上传 → `/tmp/run66_cleanup_check.sh`、`/tmp/run66_log.py`）。
- 纪律遵守：**未向 `./appium.sh`（`w1:p1`）、`bash ./run.sh`（`w1:pB`）、`tail -f ../logs/chat.log`（`w1:p3`）、`sqlite_web`（`w1:p6`）注入任何文本**；未使用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未 `git pull`/重启/投递机器人命令/修改远端任何文件。
- 巡检脚本纪律：events **只读明确列出的 2 个 run 目录**（`artifacts/20261221-012522-095e1a05` 新、`artifacts/20261220-220429-da1c68d2` 旧基线），**未全量 glob `artifacts/2026*`**、未把全部 events 读进内存（逐行流式）。

### 4.1 快照结果（2026-12-21 01:43:32–01:43:33 CST）

| 项 | 结果 |
|---|---|
| 远端 HEAD / 分支 / tag | `e3f814592f78e2a6c4927d9aa035f3ff929bf200` / `main` / **`v0.354.2`**；`git log -1` = `e3f8145 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）` |
| `git status --short`（遗留物） | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` —— 与部署快照 1–4 **一致，未动** |
| SharePlay 进程 | `3953686`（`bash ./run.sh`，01:25:20）/ `3953714`（`uv run ushareiplay`，01:25:21）/ `3953717`（`.venv/bin/ushareiplay`，01:25:21），etime 18:11 —— **未重启**（与部署快照 1–4 相同） |
| Appium 进程 | `2880692`（`/bin/bash ./appium.sh`，Dec 17 22:08:50）/ `2880695`（`node /usr/local/bin/appium …`，Dec 17 22:08:50），**未重启** |
| Appium HTTP | `HTTP_CODE=200`，`{"value":{"ready":true,"build":{"version":"2.13.1"}}}` |
| uiautomator2 adb 子进程 | `3954614`（01:28:38，`adb … -s goldens-galaxy-note9…:5555 shell am instrument … uiautomator2`）—— 与部署快照 4 相同 |
| adb 设备 | `emulator-5554 device`（WayDroid）+ `goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM_N960F），**双设备** |
| adb 探活（带超时） | emulator `rc=0 elapsed_ms=72`；无线 `rc=0 elapsed_ms=91` —— **双设备链路健康** |
| 主日志 | **334 行 / 28,617 B / mtime 01:41:50**（部署快照 4 为 257 行 / 21,849 B @ 01:30:19 → **持续增长**） |
| 主日志分级 | `D97 I151 C7 E1 NONE78`，**Traceback=1**，**W=0** |
| markers | `logger 设置完成=2`、`toggle_paused=2`、`paused by !stop=1`、`Timer manager started=1`、`_on_driver_reinit=1`、`expand_rescan_and_collapse=3` |
| 唯一 E / Traceback | `12-21 01:25:52 [E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback` → `seat_panel_driver.py:215 find_on_screen_desks` → `:162 snapshot_desks` → `:186 _snapshot_desks`（座位桌位节点被界面重绘顶掉，stale userRoot）。**发生在部署启动期 `seat_expansion` 锁内，与外部 `!stop`（01:25:46）同刻**；锁已释放（`ui_lock 12/12`、`end_held=0`），快照 2–4 与本次复核**均未复发** |
| **AC-LIVE 三签名（主日志，全文件）** | **ALL_ZERO**：`cannot find input box entry after one retry, message not sent` = **0**；`input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds` = **0**；`Cannot seat ` = **0** |
| 锁 | `ui_lock_acq=12 ui_lock_rel=12 end_held=0 over=0 under=0`、`chat_backfill 3/3`、`LOCK_WE=1`、`LOCK_C=4`、`TB_IN_LOCK=1`（即上述唯一 Traceback） |
| `status.json` | ts `2026-12-21T01:43:31+08:00`；`soul_ui_state=InChatReady`；`anchors=["message_content","input_box_entry"]`；`pipeline.ui_lock=unlocked`；`pipeline.queue_size=0`；`business.party_id_current=business.party_id_target=FM15321640`；**`business.timers_running=true`**；`foreground_app=Soul`；`run_id=20261221-012522-095e1a05` |
| 新 run events（`artifacts/20261221-012522-095e1a05`） | total **1,229**，**全部 INFO**（`nonINFO_events=0`） |
| 新 run 关键事件 | `driver.request_timeout=0`；`driver.reinit.start/ok/error=1/1/0`；`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`；`state.ready=404`（first 01:25:52 → last 01:43:33，gap max **174.0s**，`>30=3`、`>90=1`、**`>300=0`**）；`state.snapshot=407`（双锚点 404 / 空 3）；`command.received/dispatch/result=1/1/1`（业务拒绝：`User Macaron has no empty adjacent seat`）；`queue.drain.start/end=1/1`；**`message.dispatch.screen=0`（sent_true 0 / sent_false 0）**；`message.dispatch.suppressed=2` |
| 旧 run events（`artifacts/20261220-220429-da1c68d2`，AC-LIVE 基线） | total 17,280（INFO 17,267 / ERROR 8 / WARNING 5 —— 均为 01:09–01:14 ADB 链路事故）；`driver.request_timeout=0`；`message.dispatch.screen=12`（**sent_true 10 / sent_false 2**：`22:53:41` 与 `22:54:24`，`message_len=57`，即旧构建的 P2-C 样本） |
| `data/room_state.json` | 27 B，sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`，mtime `12-20 10:23:36` —— **未变** |
| `config.local.yaml` | 2,258 B / `12-15 23:52:03` —— **未变**；`config.yaml:719 http_timeout: 90` |
| `chat.log` | 14 行 / 1,071 B / mtime 01:41:41（部署后已轮转） |

**174s gap 归因**：`state.ready` 唯一 `>90s` 空窗 = `01:25:52 → 01:28:46`（174.0s），与外部控制台 `!stop`（01:25:46 暂停 → 01:28:34 恢复，168s）吻合，**非服务停机**（`Application stopped`=0、`logger 设置完成`=2）。

---

## 5. 本轮判定链闭环

| 节点 | 结论 | 证据 |
|---|---|---|
| 巡检 | **判定 A**，唯一必修项 P2-C（座位检查公屏消息在资料卡打开期间发送 → 遮挡 `input_box_entry` → `sent:false`，22:53:41 / 22:54:24 成串） | [run66-patrol-report.md](./run66-patrol-report.md) §6.2/§7 |
| 修复 | `b592034`（代码）+ `93ddf9b`（报告）：三个分支改为 `async with avatar_card(...)` **退出后**再发送；回归用例 `test_occupied_seat_screen_message_waits_for_avatar_card_to_close` | [run66-fix-report.md](./run66-fix-report.md) |
| PR | **#607** squash 合并 → `e3f8145`（tag `v0.354.2`）；CI `Test pass 5m50s`；无关联 issue | [run66-deploy-report.md](./run66-deploy-report.md) §2 |
| 验收 | **PASS-with-DEFER**：passed 16 / deferred 3（`AC-LIVE`、`AC-CONTENTION`、`AC-PROD`）/ PR-scope failed 0；baseline `blocked=1 → sent:false`，candidate `blocked=0 → sent:true`（len 57 与真机样本一致） | [run66-accept-report.md](./run66-accept-report.md) §1/§2.1 |
| 部署 | 旧 SharePlay `3905043/3905078/3905081` `kill -TERM` → 新 `3953686/3953714/3953717`；**Appium 未重启**；部署后快照 1–4 健康 | [run66-deploy-report.md](./run66-deploy-report.md) §3 |
| 收尾 | 归档 `345f996` 已 push；worktree/分支/agent 清理完毕；issue 无需关闭；远端只读复核健康 | 本报告 |

---

## 6. 残留与未验证项

| # | 项 | 状态 / 说明 |
|---:|---|---|
| 1 | **AC-LIVE 未验证** | 部署后至今 **三签名全 0、无触发样本**（`message.dispatch.screen sent:false`=0、`cannot find input box entry after one retry`=0、`input_box_entry … not found within 10 seconds`=0、无 `Cannot seat …`）。**该缺陷需同等级/低等级用户返房到已占座位才触发**，本轮无法自然复现。**结论只能写「未触发 / 未验证」，不得写「已修复」**。下一轮巡检需盯**首个真实** `Cannot seat …` / `message.dispatch.screen sent:false` 样本以完成闭环。 |
| 2 | **AC-CONTENTION 未证实** | 巡检脚本争用因果**未证实**（无主机监控数据）；本轮只读 2 个明确 run 目录、流式解析，未全量 glob `artifacts/2026*`，纪律遵守但因果本身仍未排除。 |
| 3 | **首个真机 `driver.request_timeout` / bounded_connection watchdog 样本仍未出现** | 自 run65 起持续 DEFER：新 run 与旧 run events `driver.request_timeout` 均为 **0**；主日志 `wall-clock budget` / `bounded_connection` 均未命中。**超时上界 / 5s 有界 quit 路径仍未经真机演练**，不得声称已验证。 |
| 4 | 部署期瞬态：外部 `!stop` | 01:25:46 暂停 → 01:28:34 恢复（**168s**），致 `state.ready` gap **174s**（`>300`=0）。属**操作者行为**，不计停机；本次复核未见新增暂停。 |
| 5 | 部署期瞬态：`expand_rescan_and_collapse` stale userRoot | **单条**（01:25:52 E/TB，锁内 `TB_IN_LOCK=1`），发生在启动期 `seat_expansion` + 外部 `!stop` 同刻；锁已释放，快照 2–4 与本次复核**均未复发**。已交下一轮巡检盯复发。 |
| 6 | 无线 ADB 链路稳定性 | 旧构建 01:09:06–01:14:25 曾因 `goldens-galaxy-note9…:5555` 链路超时触发 `driver.reinit.error`×4 / `recovery.failed`×4（253s 就绪空窗），**已自愈**；新 run `driver.reinit.error=0` / `recovery.failed=0`，本次探活双设备 `rc=0`（72ms / 91ms）。**链路可能复发，未根除**。 |
| 7 | `.commandcode/` 未跟踪目录 | 主工作区保持 `?? .commandcode/` —— 按要求**永不提交**；`run66-fix` worktree 内的 `.commandcode/taste` 已随 worktree 删除。 |
| 8 | **本收尾节点第一次派发失败（运维提示）** | 本节点第一次以 `command-code` 启动（dispatch `ctx_80f759572f12`）时，agent 在 1 秒内报 **`Insufficient credits for Command Code`**（`commandcode.ai` 账户额度耗尽，`taste learning failed: POST /v1/generate → 400`），**未产生任何归档/清理动作**；编排者已 `worker-stop`（进程终止、`process_stopped`），并改用 `minimax-code` 重派（`ctx_0d69c16505c4`）。**下一轮巡检建议换 agent（minimax-code / claude / codebuddy）或先充值**，否则 run67 的巡检主控会同样在启动即失败。 |
| 9 | **git push 身份与 `gh auth switch` 不同步（新发现，建议写入 runbook）** | 本机 credential.helper 链为 `osxkeychain` → `gh auth git-credential`，`osxkeychain` 优先 ⇒ **仅 `gh auth switch` 不足以改变 `git push` 身份**，首次 push 被拒（`Permission to forchain/UShareIPlay.git denied to OutlierChainer`）。有效姿势：`gh auth switch -h github.com -u forchain` + `git -c credential.helper= -c credential.helper='!/opt/homebrew/bin/gh auth git-credential' push origin main` → 成功后切回 `OutlierChainer`。 |
| 10 | 远端遗留物 | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`、`config.local.yaml`、`data/room_state.json` **保持原样**（未 reset / stash / clean / 编辑）。 |
| 11 | 远端 `/tmp` 本轮新增 | `/tmp/run66_cleanup_check.{sh,b64,out}`、`/tmp/run66_log.{py,b64,out}`；**未覆盖/删除**历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*`、`/tmp/run65_*` 与上游 `/tmp/run66_deploy_*`。 |
| 12 | `docs/patrol/run66-fix-report.md` 归档口径 | 该文件**已随 squash 合并进入 main**（`e3f8145`），本次归档**未重复提交**；主工作区原未跟踪副本与提交版本逐字节一致（`diff` 无差异），为让 `git pull --ff-only` 通过而删除的副本已由 main 完整还原，备份留存 `/tmp/run66-fix-report.untracked.bak.md`。 |

---

## 7. 纪律遵守

- 只提交 `docs/`；**未使用 `git add -A` / `git add .`**；`.commandcode/`、`artifacts/` 等无关未跟踪文件**未进入暂存区**。
- **未改产品代码、未再部署、未重启服务、未合并 PR、未 force push、未投递机器人命令、未修改远端任何文件**；本节点仅做归档 commit/push、本地 worktree/分支/agent 清理、issue 核对与一次远端只读复核。
- 本地清理使用 **Orca `worktree rm`**（非手工 `rm -rf`）；删除 `fix/occupied-seat-screen-message-defer` 与 `run66-fix` 两个本轮产物分支；**历史分支未动**。
- **未关闭编排者终端**（`term_544c5b58-…`）；**未启动子 agent**。
- 远端仅 `herdr --machine ushare-play-103 pane list/read/run`，且**只写入 `w1:pA` 仓库 shell**；未向 `./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web` 面板注入；未使用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
- `gh` 账号最终为 `OutlierChainer`；本轮**无 issue 写操作**（本轮无纳入 issue）。
