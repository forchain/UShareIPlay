# run65 节点交接信息（编排者维护 · 只读参考 · 不要提交）

> 本文件由编排者维护，供 PR / 验收 / 部署节点读取。**只读，不要提交到任何分支**（归档由收尾节点在 main 统一做）。

## 修复节点结果（task_b7afbd541cdf / ctx_9c87513034b3）

- **分支**：`fix/run65-recovery-dispatch-and-timeout-bound`（worktree `run65-fix`；基线 `run65-fix` 分支仍存在，收尾时一并删）
- **提交**：`ffd48a3`（代码）→ `67b1b4c`（`docs/patrol/run65-fix-report.md`）
- **改动文件**：
  - 新增 `src/ushareiplay/adapters/outbound/appium/bounded_connection.py`
  - 新增 `tests/test_bounded_appium_connection.py`
  - 改 `src/ushareiplay/core/observability.py`
  - 改 `src/ushareiplay/bootstrap/container.py`
  - 改 `tests/test_driver_decorator_runtime_context.py`
  - 改 `tests/test_agent_observability_smoke.py`
  - `driver_decorator.py` / `driver_lifecycle.py` 逻辑与 `recovery.*` ctx **未改**；`_quit_bounded` 5s 与 35.1s 成功路径已复核

### 根因与修复（两处，均已本地复现并修复）
**(a) timeout→reinit 之间的同步事件写盘无上界**
- 复现：模拟慢写 0.4s → `dispatch_s=412ms`、3 个事件共 1.218s
- 修复：`Observability.emit` 只在内存里算 ts / 组 JSON 行入 FIFO，**单 daemon writer 线程**按序追加 `events.jsonl`，shutdown 时 flush
- 复测：`dispatch_s=0.000s`、总耗时 `0.000s`

**(b) urllib3 `Timeout(total/connect/read)` 只约束单次 recv，慢/分片响应会超预算**
- 复现：0.4s 预算实测 1.891s
- 修复：新增 `BoundedAppiumConnection` 墙钟 watchdog（deadline 到点 `shutdown` socket），异常转 `ReadTimeoutError` / `Urllib3TimeoutError` 进入既有 recovery；用于会话创建 / directConnect / reinit
- 复测：0.411s

### 争用归因（推断，未证实）
- 远端只读取证确认：`run65_an.py` 于 20:14:45–20:22:00 全量 glob **1,441** 个 artifacts 目录，与 events 完全静默 / 恢复窗口完全重叠。
- 争用是**推断的放大源**，无主机监控数据 → **未证实**。但**在无巡检负载的本地隔离复现下，两处产品无界缺陷确实存在并已修复**。

### 测试
- 定向：**91 passed**
- 全量：**pytest 3355 passed in 317.88s**（本 worktree）

### 未验证（验收必须盯住）
- 真机 / 部署后路径**未验证**（修复阶段未部署、未重启、未人工触发 reinit）
- 127.3s / 222.3s / 391s 与巡检脚本争用的**因果关系无主机监控证实**
- 设备不可用导致多 attempt 时，`state.ready` gap **仍可能 >300s**
- `write_status` / logging **仍是同步**

### PR
- **PR 标题**：`fix(runtime): run65 修复驱动恢复链派发与请求超时上界`
- **PR 号 / URL**：**#606** — https://github.com/forchain/UShareIPlay/pull/606
  - base `main` · head `fix/run65-recovery-dispatch-and-timeout-bound` · 状态 OPEN / MERGEABLE（编排者 21:37 CST 独立复核）
  - PR 含 2 个提交（`ffd48a3` 代码 + `67b1b4c` 报告）→ **合并时必须 squash 成单个提交**
  - 无 auto-merge
- **本轮关联 issue：无**（纳入开发计划 issue 清单为空 —— 20:10 CST 四条 issue 查询 + PR 查询全部 `[]`；PR 正文无 `Closes` 行）

## 验收结论（task_db7acc8f58b3 / ctx_f71bbb8ce402）→ **编排者授权：条件性 GO**

- 判定：**PASS-with-DEFER**（passed **15** / failed **0** / deferred **3**）
- 证据：独立 baseline/candidate 差分探针；定向 **91 passed**；全量 **3355 passed**；CI Test pass；远端两次只读快照（间隔 383s）
- 修复效果实测：
  - `dispatch_s` **0.6239s → 0.0003s**
  - 0.4s 墙钟预算下慢/分片读 **1.8726s → 0.4070s**
- PR #606：CLEAN / MERGEABLE，无关联 issue
- 制品：`docs/patrol/run65-accept-report.md` + `docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/**`（已由编排者同步到主工作区 `docs/`）

### 3 项 DEFER（不得写成「已验证」）
1. **远端仍运行旧构建 `c0b9bfb`（未部署）→ 真机修复路径未被演练**（该缺陷难复现）。**部署后由本部署节点复核基础状态**；首个真实 `driver.request_timeout` 样本的复核留给下一轮巡检。
2. **巡检争用因果关系未证实**（无主机监控数据）→ 下一轮巡检继续盯。
3. **部署后复核未执行** → **本部署节点负责执行**（部署后快照 1/2/3 + 基础状态）。

## 部署节点必须完成
1. **squash 合并 #606 成单个提交**（`gh auth switch -h github.com -u forchain` → `gh pr merge 606 --repo forchain/UShareIPlay --squash --delete-branch` → 切回 `OutlierChainer`）；合并后核对 `origin/main` 只多 **1** 个提交。
2. **远端 herdr 面板 `ushare-play-103`**：`git fetch origin` + `git pull --ff-only origin main` → `kill -TERM` 旧 SharePlay → **在 SharePlay 服务面板执行 `bash ./run.sh`**（Appium 正常则**不**重启；Appium 挂了才在 Appium 面板跑 `bash ./appium.sh`，adb 建不起来立即终止并报告）。
3. **部署后快照 1/2/3**：新 HEAD/tag、新 PID、Appium 200/ready、adb 双设备、主日志增长且 W/E/TB=0、`Application stopped`=0、`logger 设置完成`=2、`status.json` = `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `FM15321640`、events 全 INFO、`state.ready` gap 正常。
4. 写 `docs/patrol/run65-deploy-report.md`（**写在 `run65-fix` worktree 里**，编排者会在收尾前同步到主工作区）。

## 部署结果（task_477ec589afe0 / ctx_97e0d9ffd127）→ 编排者已独立复核

- **squash 合并**：PR #606 → **单提交 `894e6185`**（`fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）`）；mergedAt 2026-12-20 21:59:19 CST；CI 自动 tag **`v0.353.2`** → `894e6185`；`git log 1a61c63..origin/main` **恰好 1 个提交** ✓
- **远端**：`origin/main` = `894e6185`；旧 SharePlay 三件套 SIGTERM → **新三件套 PID `3905043/3905078/3905081`**；**Appium 未重启**（200/ready）；adb 双设备在线
- **部署后快照 1/2/3**：主日志 **W/E/TB=0**、events 106 全 INFO、`status` = `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + party `FM15321640`
- **快照 1 `status.json` 缺失、快照 2 `queue_size=1`** = 启动 / 真实命令瞬态，**快照 3 已收敛**
- **Timer**：`timers_running` 由操作者停用的 `false` **恢复为 `true`**（服务重启后自动恢复，**本轮未代发任何 `/timer` 命令**）
- **仍 DEFER**：真机修复路径**无触发样本**（`request_timeout`/`reinit`/`recovery` 全 0）→ 下一轮巡检复核**首个真实超时样本**

---

# 收尾节点指令（编排者 → run65 收尾）

本节与上面的节点交接信息一起构成收尾节点的完整输入。

## A. 归档（**一个** docs 提交，随后再单独提交收尾报告）
主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（HEAD `894e6185`）里待归档的**未跟踪**文件：

1. `docs/patrol/run65-health-report.md`
2. `docs/patrol/run65-patrol-report.md`
3. `docs/patrol/run65-accept-report.md`
4. `docs/patrol/run65-deploy-report.md`
5. `docs/patrol/run65-handoff.md`（本文件）
6. `docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/**`

`docs/patrol/run65-fix-report.md` **已随 squash 合并进入 main**（在 `894e6185` 里），**不要**再提交。
`.commandcode/` 是 agent 会话数据，**永远不要提交**；只 `git add <显式路径>`，**禁止** `git add -A` / `git add .`。
提交信息：`docs: 归档 run65 巡检报告`；push 目标 `origin`（`forchain/UShareIPlay`）；push 后用 `git ls-remote origin refs/heads/main` 核对 hash。
最后把 `docs/patrol/run65-cleanup-report.md` **单独**再提交并 push（`docs: 归档 run65 巡检收尾报告`）。

## B. 清理（**两个**本地分支 + **一个** worktree）
- worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run65-fix`（Orca 名 `run65-fix`）—— 删除前确认它无未提交改动（`.commandcode/` 除外，先清后删）
- 本地分支（**两个都要删**）：
  1. `fix/run65-recovery-dispatch-and-timeout-bound`（合并后仍存在，被该 worktree 占用 → 先删 worktree 再删分支）
  2. `run65-fix`（Orca 建 worktree 时的基线分支，同样是本轮产物 → 一并删）
- 远端 `fix/run65-recovery-dispatch-and-timeout-bound` **已随合并删除**（`git ls-remote --heads origin "*run65*"` 为空），核对即可
- **历史分支不要删**（如 `fix/run6x-*` 等旧轮次分支一律保留）

## C. issue / PR 核对
- 本轮纳入开发计划的 issue 清单 = **空** → **没有需要关闭的 issue**，不要凭空 close 任何 issue
- 核对 `gh issue list --repo forchain/UShareIPlay --state open` 与 `gh pr list --repo forchain/UShareIPlay --state open` 的最终状态并在报告里贴出
- PR #606 已 MERGED（合并提交 `894e6185`）

## D. agent 关闭
本轮 5 个 worker dispatch 都应已 settled：`ctx_876049bb789b`（巡检）、`ctx_9c87513034b3`（修复）、`ctx_585bcc17d3e7`（PR）、`ctx_f71bbb8ce402`（验收）、`ctx_97e0d9ffd127`（部署）。
用 `orca orchestration worker-list` 核对；对仍占资源的 worker：先 `orca orchestration send --to dispatch:<id> --body "/quit"`，不生效再试 `/exit`，仍不生效 → `orca orchestration worker-stop --dispatch <id>` 兜底并如实报告。
**不要**关闭编排者自己的终端。

## E. 远端只读复核（收尾前一次）
`herdr --machine ushare-play-103 pane list/read/run/process-info/wait-output`；**禁止** `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
复核：远端 HEAD = `894e6185` / tag `v0.353.2`；SharePlay PID `3905043/3905078/3905081` 未重启；Appium 200/ready 且 PID 未变；adb 双设备；主日志持续增长且 `Traceback`=0；`status.json` 仍 `InChatReady` + 双锚点；`timers_running` 当前值（可能是 `true`）。
**绝不向标题含 `./appium.sh` / `bash ./run.sh` / `tail -f` 的面板注入文本**；远端遗留物 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样。

## F. 收尾报告必须写清的残留与未验证项
- `.commandcode/` 保持未跟踪（不提交）
- 远端遗留物 ` M appium.sh` / `?? 200/260/300` 保持原样
- **M1–M3 真机路径仍未演练**（无真实触发样本）：M1 的 5s 有界 quit / 超时上界 / dispatch 路径本轮**未**被真机触发
- **P2-A~F 仍未验证**（无触发样本）
- 巡检争用因果关系（1,441 artifacts 全量扫描）**未证实**
- 部署后 `request_timeout`/`reinit`/`recovery` 仍为 0 → 修复路径**未被真机演练**，下一轮巡检需盯首个真实样本

## 验收契约要点（验收节点已用，部署后复核同口径）
1. `dispatch_s` 必须**有界**（修复后应接近 0；旧值 222.278s）
2. 恢复链总耗时 `recovery.reinitialized.elapsed_s` 有界（旧值 384.697s）
3. 慢写 / 慢 / 分片读场景下，`blocked_s ≤ http_timeout`（旧值 127.316s > 预算 90）
4. `state.ready` 无暂停 gap **<300s**（旧值 391s）
5. 无 `recovery.failed` / `retry_failed` / Traceback
6. 基础功能未受影响：服务健康、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock` 平衡、`queue_size: 0`
