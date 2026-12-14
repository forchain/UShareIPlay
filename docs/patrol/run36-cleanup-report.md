# run36 收尾清理报告（归档 + issue 闭环 + worktree/agent 清理 + 远端复核）

- 任务：`task_69f71dd46ed3`（dispatch `ctx_f33b9c37bfcf`）；轮次：run36（#589 修复，PR #591）。
- 范围：主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（`main`）。
- 基线：`origin/main` = `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c`（PR #591 squash 提交）。

---

## 1. 同步 main（历史分叉处理）

- 收尾开始时本地 `main` 在 `645d3fa`（本地归档提交 `docs: 归档 run36 巡检的健康与复核报告`），与 `origin/main` `b86fb0e` 历史分叉。
- 复核 `git diff 645d3fa b86fb0e -- docs/patrol/run36-health-report.md docs/patrol/run36-patrol-report.md` → **空**（两份报告已逐字节一致地包含在 `b86fb0e` 中）；`git show --stat b86fb0e` 为 6 文件：三份报告 + `message_manager.py` + `gesture_handler.py` + `tests/test_backfill_gift_receive_dedup.py`。
- 执行 `git fetch origin && git reset --hard origin/main` → `HEAD` = `b86fb0e`；`git ls-remote origin main` = `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c`，本地与远端一致。
- 工作区除未跟踪 `.commandcode/` 外无任何改动；`.commandcode/` 未提交、未删除。

---

## 2. 归档文档

### 2.1 已在 main 中（未重复复制）

| 报告 | 所在提交 |
|---|---|
| `docs/patrol/run36-health-report.md`、`run36-patrol-report.md` | `b86fb0e`（原 `645d3fa` 内容一致） |
| `docs/patrol/run36-fix-report.md` | `b86fb0e`（与 `run36-fix` worktree 内版本 `diff -q` 一致） |

### 2.2 本次归档（从 worktree 复制并逐字节比对）

| 来源 | 目标 | 核对 |
|---|---|---|
| `run36-accept` worktree：`docs/patrol/run36-accept-report.md` | `docs/patrol/run36-accept-report.md` | `diff -q` 一致 |
| `run36-accept` worktree：`docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/`（57 文件：契约/清单/前置/执行报告 + `evidence/` + `probes/`，含 `run36_residual_probe.py`） | 同路径 | `diff -r` 递归一致 |
| `run36-fix` worktree：`docs/patrol/run36-deploy-report.md` | `docs/patrol/run36-deploy-report.md` | `diff -q` 一致 |

### 2.3 归档提交

- **归档提交 SHA**：`f915211fade925341eed2b86f7f71b7fc191f8f2`（`f915211`，`docs: 归档 run36 巡检的健康、复核、修复、验收与部署报告`），已推送 `origin/main`。
- 推送账号：按 AGENTS.md 临时 `gh auth switch -h github.com -u forchain` 推送（`OutlierChainer` 被 origin 拒绝 403），完成后已切回 `OutlierChainer`。

---

## 3. issue 闭环

### 3.1 #589（已关闭）

- `gh issue view 589 --json state,closedAt,url`：`state=CLOSED`，`closedAt=2026-12-14T19:54:49Z`，`url=https://github.com/forchain/UShareIPlay/issues/589`。
- 关联 PR：**#591**（https://github.com/forchain/UShareIPlay/pull/591，`state=MERGED`，`mergedAt=2026-12-14T19:54:48Z`，正文首行 `Closes #589` 触发自动关闭；无额外评论需要补发）。

### 3.2 新立 issue（验收残余项 AC-RESIDUAL）

- **#592**：https://github.com/forchain/UShareIPlay/issues/592
- 标题：`[BUG] 快照重叠按文本匹配仍可能误删真实新行（AC-RESIDUAL），热力值存在少记风险`
- labels：`bug` + `ready-for-agent`；assignee：`forchain`。
- 内容：验收第 3 轮信息项 AC-RESIDUAL——`down` 方向、严格边界不命中、当前屏尾部存在与上一屏头段文本相同的真实新行时被误删；端到端热力值 `38987` vs 期望 `74540`（少记 `35553`，方向与 #589 相反）；成因（文本身份无物理行身份）、复现条件、影响面、后续按滚动位移/行号方案建议；引用 `docs/patrol/run36-accept-report.md` §2 与 `docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/`。
- 说明：#589 本身已修复并关闭，#592 为另立的边界问题。

---

## 4. worktree 清理

- 清理前 `git worktree list`：主工作区 + `run36-accept`（分支 `run36-accept`，HEAD `e493b7f`）+ `run36-fix`（分支 `fix/gift-receive-backfill-dedup`，HEAD `60e8d73`）。
- 内容确认：
  - `run36-fix`：`git diff --stat main -- src tests` 为空（修复改动已在 `b86fb0e`）；未提交项仅有已归档的 `docs/patrol/run36-deploy-report.md`。
  - `run36-accept`：未提交项仅有已归档的 `docs/patrol/run36-accept-report.md` 与验收产物目录（已整体复制并 `diff -r` 一致）。
  - 无未合并且非 docs 的未提交改动。
- 清理方式：`orca worktree rm --worktree "path:..." --force --json`，两个均返回 `removed: true`（`branchDeleteOutcome: skipped`，本地分支 `fix/gift-receive-backfill-dedup`、`run36-accept` 保留，与既往 run 做法一致）。
- 清理后确认：
  - `git worktree list` 仅剩 `/Volumes/Data/github.com/forchain/UShareIPlay  f915211 [main]`；
  - 磁盘目录 `run36-fix`、`run36-accept` 均 `No such file or directory`。
- 未触碰其它工作区（ChainerTrader / bramble、boss-agent-mobile、polyglot-singer 等）与主工作区常驻终端。

---

## 5. agent 退出结果

`orca orchestration worker-list --environment local --run run_562d4951e248 --json` 共 14 个 dispatch：

| dispatch | 任务 | 终态 | liveness | terminalState | 处理 |
|---|---|---|---|---|---|
| `ctx_f33b9c37bfcf` | `task_69f71dd46ed3`（本收尾 worker） | ready / in_progress | live | active | 本 worker 自身 |
| `ctx_0a3463c1b739` | `task_c34c7bea7848`（部署） | succeeded | exited | released | 复查时已退出，未动 |
| `ctx_a1681a953fa4`、`ctx_40562baaa06b`、`ctx_83dd0b3eb278`、`ctx_d955b68afeaf`、`ctx_92c0b02d9b34` | `task_c9ec34ed5378` / `task_dedff9bd1168`（run36-fix 各轮） | succeeded | exited（`ctx_92c0b02d9b34` 初始 unverifiable/retained） | released（`ctx_92c0b02d9b34` 经 release 后 released） | 初始已 released 的未动；`ctx_92c0b02d9b34` 经 `worker-release` 关闭终端 |
| `ctx_f14770568879`、`ctx_1e41721e1ec6`、`ctx_32ca7218a1cb` | `task_d9e349742a71`（run36-accept 各轮） | succeeded | exited（`ctx_32ca7218a1cb` 初始 unverifiable/retained） | released（`ctx_32ca7218a1cb` 经 release 后 released） | 初始已 released 的未动；`ctx_32ca7218a1cb` 经 `worker-release` 关闭终端 |
| `ctx_ddf3aca13ba8` | `task_dedff9bd1168` | succeeded | exited | released | 未动 |
| `ctx_580fad1357d4`、`ctx_cdb66be90129`、`ctx_9c8b921852b4` | run36 巡检/PR 相关历史 dispatch | stopped / succeeded | exited | released / none | 未动 |

- 初始发现两个 `state=succeeded`、`terminalState=retained`、`liveness=unverifiable` 的终端仍持有 live Claude 进程：
  - `ctx_32ca7218a1cb` → `term_2e1a9928-9b2f-4b6e-b303-30873807778b`（`run36-accept`，PID 22601）；
  - `ctx_92c0b02d9b34` → `term_38ed1c7b-0757-4ecf-b375-4a3aec516c4b`（`run36-fix`，PID 87722）。
- 使用 `orca orchestration worker-release --dispatch <id> --json` 释放（未对已 settled worker `send`，避免重新打开）：
  - 两者均返回 `state=released`、`processAction=closed_agent_terminal`、`archive=transcript [captured]`；
  - 复查 `ps`：PID 22601、87722 均已消失；`worker-list` 中两者变为 `liveness=exited`、`terminalState=released`。
- 复查后 `run_562d4951e248` 内仅本 worker（`ctx_f33b9c37bfcf`）为 live；其余全部 exited/released 或 stopped，**已无残留 agent 占用资源**。

---

## 6. 远端只读复核（herdr 面板 `w1:p9`，未改任何状态）

- 复核时间：本地 `2026-12-15 04:02:24 CST` / 日志复核 `04:02:45 CST`。
- 命令方式：`herdr --machine ushare-play-103 pane run w1:p9 ...` / `pane read w1:p9`；仅只读查询（第一次用相对路径 `logs/UShareIPlay.log` 不存在，改用绝对路径 `/home/tony/github.com/forchain/logs/UShareIPlay.log` 复测）。未 ssh/scp、未改远端仓库/进程/房间。

| 项 | 读数 | 判定 |
|---|---|---|
| Appium `/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | ready ✔ |
| adb 设备 | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 两台 device ✔ |
| Appium 进程 | `1871612`（`/bin/bash ./appium.sh`）、`1871615`（`node /usr/local/bin/appium ...`），起 `Mon Dec 14 22:35:47 2026` | 保持运行（未重启） ✔ |
| SharePlay 三件套 | `1943209`（`bash ./run.sh`、03:57:02）、`1943235`（`uv run ushareiplay`、03:57:02）、`1943238`（`.venv/bin/python3 .../ushareiplay`、03:57:03） | 三件套齐全在跑 ✔ |
| 远端 HEAD | `b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c`（== squash SHA） | ✔ |
| 远端 git status | `M appium.sh` / `?? 200` / `?? 260` / `?? 300`（历史遗留，未触碰） | ✔ |
| 主日志 | `/home/tony/github.com/forchain/logs/UShareIPlay.log`：mtime `2026-12-15 04:02:14 +0800`，239 行；末行 `12-15 04:02:14 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Chainer]说：标题已更新为: Lofi Girl` | 末行时间距复核 ~31s ✔ |
| 部署后 `[E]` / `Traceback` | `grep -cE "\[E\]|Traceback"` = **0** | 0 ✔ |

---

## 7. 遗留与未完成项

1. **AC-E2E 真机端到端补验**：部署报告 §5 记录观察窗口内无礼物事件，顺延；不阻断部署，待有真实礼物 `chat_backfill` 会话窗口按验收报告 §4 方案复核。
2. **本地 worktree 分支保留**：`fix/gift-receive-backfill-dedup`、`run36-accept` 因 `orca worktree rm` 的 `branchDeleteOutcome=skipped` 保留本地分支（与既往 run 做法一致；远端分支已删）。
3. 本轮新立 issue 仅 #592（AC-RESIDUAL）；#589 已 CLOSED。
