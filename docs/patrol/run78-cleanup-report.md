# run78 巡检收尾报告

- 轮次：**run78**（2026-12-27）
- 仓库：`/Volumes/Data/github.com/forchain/UShareIPlay`（主工作区，分支 `main`）
- 本轮结果：A 轮；PR **#626** 已 squash 合并（单提交 `fc30610058a7abdb9d02d086478820aa2d60d721`，tag `v0.365.1`），已部署到远端 `192.168.8.103`。
- 收尾时间：2026-12-27T09:44+08:00

## 1. 产出归档（提交 + 推送）

### 1.1 收集与拷回

从修复 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run78-fix` 拷回主工作区对应路径（删除 worktree 前完成）：

- `docs/patrol/run78-accept-report.md`（6,663 B）
- `docs/patrol/run78-pr-report.md`（4,637 B）
- `docs/acceptance/blackbox-acceptance/2026-12-27-run78-pr-626/`（共 6 个文件：`acceptance-contract.md`、`execution-report.md`、`independent_probe.out.json`、`independent_probe.py`、`precondition-report.md`、`testing-checklist.md`）

核对主工作区已有报告：

- `docs/patrol/run78-health-report.md`（10,384 B）
- `docs/patrol/run78-patrol-report.md`（15,047 B）
- `docs/patrol/run78-smoke-report.md`（9,101 B）
- `docs/patrol/run78-fix-report.md`（5,159 B，与 worktree 副本 `diff -q` 一致，已在主提交树中）
- `docs/patrol/run78-deploy-report.md`（7,719 B）

### 1.2 归档提交与推送证据

- 仅显式 `git add` 上述 8 项路径（未使用 `git add -A` / `git add .`，未触碰未跟踪目录 `.commandcode/`）。
- 提交信息：`docs: 归档 run78 巡检、验收与部署报告`
- 归档提交 hash：`68efc8fe4ba4e56954dfe74a89424265cddcf029`（`12 files changed, 1240 insertions(+)`）
- 推送账号切换记录：
  1. `gh auth switch -h github.com -u forchain` → `✓ Switched active account for github.com to forchain`
  2. `git push origin main` → `fc30610..68efc8f  main -> main`
  3. `gh auth switch -h github.com -u OutlierChainer` → `✓ Switched active account for github.com to OutlierChainer`
- 远端核验：`git ls-remote origin refs/heads/main` = `68efc8fe4ba4e56954dfe74a89424265cddcf029`，与本地 `HEAD` 完全一致。
- 本收尾报告 `docs/patrol/run78-cleanup-report.md` 将以单独一次提交（`docs: 归档 run78 巡检收尾报告`）推送。

## 2. Issue 与 PR 关闭核查

- `gh issue list --repo forchain/UShareIPlay --state open --limit 50` → `no open issues in forchain/UShareIPlay`
- `gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50` → `no issues match your search in forchain/UShareIPlay`
- `gh pr list --repo forchain/UShareIPlay --state open --limit 20` → `no open pull requests in forchain/UShareIPlay`
- 本轮纳入开发计划的 issue 清单 = **空** → 已查询、当前为空、无 issue 需要关闭，未新建 issue。
- `gh pr view 626 --repo forchain/UShareIPlay --json number,state,mergedAt,mergeCommit,headRefName`：
  - `state`: `MERGED`
  - `mergedAt`: `2026-12-27T01:32:56Z`
  - `mergeCommit.oid`: `fc30610058a7abdb9d02d086478820aa2d60d721`
  - `headRefName`: `fix/appium-reinit-watchdog-leak`

## 3. Worktree 与分支清理

- `git worktree remove --force /Volumes/Data/orca/workspaces/UShareIPlay/run78-fix` → 成功
- `git branch -D fix/appium-reinit-watchdog-leak` → `Deleted branch fix/appium-reinit-watchdog-leak (was a01aa46).`
- `git fetch --prune origin` → 修剪远端引用 `origin/fix/appium-reinit-watchdog-leak`（及 `origin/fix/run-sh-auto-restart`），并拉取新 tag `v0.365.1`。
- 核验证据：
  - `git worktree list` → 仅剩 `/Volumes/Data/github.com/forchain/UShareIPlay 68efc8f [main]`
  - `git branch -a | grep -i run78` → 无输出
  - `git branch -a | grep -i watchdog` → 无输出
- 未手工打 tag（`v0.365.1` 已由 CI 创建）。

## 4. Agent 关闭清单

通过 `orca orchestration worker-list --json` 核查本轮（run78）dispatch：

| Dispatch ID | Task ID | Workspace | 操作前状态 | 处理结果 |
|---|---|---|---|---|
| `ctx_56b8f8561ec2` | `task_5b7d45186f0b` | `run78-fix` | `succeeded` / `live` / `retained` | `worker-release --dispatch ctx_56b8f8561ec2` → `state=released processAction=closed_agent_terminal` |
| `ctx_9ddecb346558` | `task_6adbd10cebc0` | `run78-fix` | `succeeded` / `exited` / `released` | 已释放，无需操作 |
| `ctx_5a084136c366` | `task_7071edca6bef` | `run78-fix` | `succeeded` / `exited` | 已退出，无需操作 |
| `ctx_69e7a02c321b` | `task_cf60cf281c2b` | `run78-fix` | `succeeded` / `exited` / `released` | 已释放，无需操作 |
| `ctx_1e6a728ebdd8` | `task_83033d83f2e1` | `run78-fix` | `succeeded` / `exited` | 已退出，无需操作 |
| `ctx_704c4a2d5a26` | `task_30895a56a943` | `UShareIPlay` | `ready` / `live` / `active`（本收尾节点） | 汇报 `worker_done` 后由编排者关闭 |

备注：未尝试释放历史轮次（run61/run69/run71/run75 等）中状态为 `unverifiable` / `retained` 的旧 dispatch，仅按本轮范围处理。

## 5. 远端只读终检（`192.168.8.103`，仅安全面板 `w1:p9`）

检查时间：`2026-12-27T09:43:45+08:00`；输出落 `/tmp/run78_cleanup_check.out`。未触碰 `w1:p1` / `w1:pB` / `w1:p3` / `w1:p6`，未重启任何服务，未执行 `adb connect` / `disconnect`。

- **远端 HEAD**：`fc30610058a7abdb9d02d086478820aa2d60d721`
- **远端 tag**：`v0.365.1`
- **远端 `git status --short`**：存在未跟踪文件 `?? 200`、`?? 260`、`?? 300`（未动）
- **进程与起止时间**：
  - `2173271` `/bin/bash ./appium.sh`（启动 `Fri Dec 25 23:19:02 2026`，运行时长 `1-10:24:42`）
  - `2816179` `node /usr/local/bin/appium ...`（启动 `Sun Dec 27 02:59:42 2026`，运行时长 `06:44:02`）
  - `2173751` `bash ./run.sh`（启动 `Fri Dec 25 23:20:54 2026`，运行时长 `1-10:22:50`）
  - `2952538` `uv run ushareiplay`（启动 `Sun Dec 27 09:34:09 2026`，运行时长 `09:35`）
  - `2952541` `ushareiplay` Python 主进程（启动 `Sun Dec 27 09:34:09 2026`，运行时长 `09:35`）
- **SharePlay 主进程（PID `2952541`）指标**：
  - `Threads`: `7`（09:41:33 为 `6`，09:41:43 新建退避重试目录后增至 `7`）
  - `TOTAL_FD`: `10`
  - `SOCK_FD`: `2`
  - `VmRSS`: `52260 kB`
- **Appium `/status`**：`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`
- **adb devices**：仅 `emulator-5554`（WayDroid `device`），Note9 仍未在线。
- **主日志 `../logs/UShareIPlay.log`**：`729516` 字节，`8214` 行，mtime `Dec 27 03:00`；`grep "^2026-12-27"` 无匹配行（无新增增长）。
- **Observability artifacts**：
  - `artifacts/status.json` 不存在。
  - 最新目录：`artifacts/20261227-094143-bb2f2254/`（`events.jsonl` 共 `2` 行，无 `status.json`）。
  - 近期目录序列：`09:34:12` → `09:34:42`（+30s）→ `09:35:42`（+60s）→ `09:37:43`（+121s）→ `09:41:43`（+240s），与指数退避 `30→60→120→240` 一致。

## 6. 留给 run79 的遗留项

| 编号 | 主题 | 证据 | 状态 |
|---|---|---|---|
| **run78-N7**（本轮新发现） | **启动退避重试路径的 observability writer 线程泄漏**：`src/ushareiplay/core/observability.py:68-90` 的 `Observability._ensure_writer()` 每次实例化都启动一个 `observability-writer-<run_id>` daemon 线程，`_write_loop` 是 `while True` 且**没有 `stop()`**；而 `src/ushareiplay/bootstrap/container.py:212-213` 每次 `AppContainer.__init__` 都 `new_run_id()` + 新建 `Observability`，`src/ushareiplay/__main__.py:62-80` 的 `ServiceUnavailable` 分支在**同一进程内**无限重试且 `run_count` 不递增 → **每次失败重试遗留 1 个线程 + 1 个 artifacts 目录** | 实测（部署后）：进程 2952541（09:34:09 起）到 09:41:33 `threads=6`/`fd=2`，09:43:45 增至 `Threads=7`/`TOTAL_FD=10`/`SOCK_FD=2`；artifacts 目录 `09:34:12` / `09:34:42` / `09:35:42` / `09:37:43` / `09:41:43`（间隔 30s→60s→121s→240s，与 `RESTART_BACKOFF_SECONDS=30` 倍增一致）；**修复前的 reinit 泄漏已由 PR #626 消除（`SOCK_FD` 2→2→2 / `TOTAL_FD` 10→10→10 零增长）** | **已定性、有界、留给 run79**：退避封顶 `MAX_RESTART_BACKOFF_SECONDS=300`，且 `SERVICE_UNAVAILABLE_WINDOW_SECONDS=7200` 到点后进程退出、线程随之消失 → 单进程生命周期内约 **≤30 个线程**，且**不泄漏 fd**、不触碰线程上限。修复方向：给 `Observability` 加幂等 `stop()`（置哨兵 + join），并在 `AppContainer` 创建新的 `Observability` 前停掉旧的；配一个「N 次失败重试后线程数不增长」的离线测试（与 PR #626 的测试同构） |
| **run78-N1** | Note9 失联（tailscale offline 6h / LAN no route）→ 服务功能性停摆 | tailscale/ping/adb 三重证据；终检 `adb devices` 仍仅见 `emulator-5554` | **外部故障，需人工**：开机 Note9 + 恢复网络（同网络 iPhone 15 Pro Max 亦离线，疑似路由器/Wi-Fi 侧） |
| **run78-N2** | Appium node 02:59 崩溃（DELETE /session 404 + express 栈）→ PR #625 守护自动拉起 | 面板日志 + PID `2816179`（`02:59:42` 启动至今稳定） | **已证实守护生效**，无必修项 |
| **run78-N3** | 主日志静默 6h = PR #624 去重设计（相同签名静默）；`timers_running=false` 是 12-26 13:46:09 用户点歌停用 | 日志 12-27 00:53:45「抑制 49 次 + 连接已恢复」 | 已澄清；设备恢复后需人工 `/timer start` |
| **run78-N5** | 失联期 6 个整点未触发 | — | 由 Timer 停用 + 设备失联共同导致，非缺陷 |
| **run78-N6** | 失败重连路径泄漏（+1 线程/+1 fd per 121s 周期） | 258/20 → 260/22 → 262/24 → 266/267 | **本轮已修**：PR #626 → `fc306100`，tag `v0.365.1`，已部署；部署后 `SOCK_FD`/`TOTAL_FD` 零增长 |
| **AC-008** | 真机功能验收 + 部署后生产进程 Threads/SOCK_FD 曲线复验 | 验收报告 §3 | **DEFER**：待 Note9 恢复后按验收报告 §3 清单执行（连续 3 次采样） |

## 7. 残余与未验证项

- Note9 物理/网络未恢复，真机端到端功能验收（AC-008）尚未执行。
- 远端工作区存在 3 个未跟踪文件（`200`、`260`、`300`），与本轮无关，未做处理。
- 主工作区存在未跟踪目录 `.commandcode/`，按规范未提交。
- `artifacts/status.json` 在当前无活跃 session 的重试阶段未生成，待设备恢复后复验新鲜度。
