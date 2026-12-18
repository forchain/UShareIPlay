# Acceptance Contract — run57 driver 读超时与 driver.reinit 上下文/退避（PR #598）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-19
- workflow_id: run57-driver-read-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/
- source_contract: 用户任务书（Orca brief，run57-accept / task_69cdac480024）+ run57 巡检报告 §11（FS-1 P2 / FS-2 P3）+ 协调者输入邮件（PR #598）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 巡检 run57 增量窗口复发的 `driver.reinit`（2 次/窗口，P2 判 A）修复后在部署前独立验收与部署后真机冒烟中确认：①WebDriver 客户端 HTTP 读请求有界超时（不再无限同步阻塞）；②`driver.reinit.*` / `recovery.*` 事件带结构化上下文与耗时，短时重复 reinit 有 WARNING 与线性退避且不阻断首次恢复；③既有读写重试策略不变；④部署后服务启动、日志推进、座位/房间/Timer 状态正常，无新增周期性 W/E/TB。
- Why this matters: 增量窗口 00:39:56→00:40:08、00:44:26→00:44:36 两次 `driver.reinit` 触发 run56 继承阈值（≥2 次/窗口）升级 P2；第二组前出现约 130–142s 读事件停滞（`state.ready` 00:42:16→00:44:38）。
- Required completion date/context: run57（2026-12-19 CST）验收 → squash 合并 → herdr 面板部署 → 部署后快照复核 → 收尾归档。

## Scope
- In scope:
  - 独立黑盒探针（本节点自写 `probes/probe_run57_accept.py`，不复用 run57-fix 新增测试）：真实挂起本地 HTTP 服务验证客户端读超时与单次连接；事件/恢复路径契约；候选通过 / 修复前（main `bd4efc7`，代码同 `7cf8567`）失败。
  - PR #598 修改测试 + 相关既有测试 + 全量 `uv run pytest -q`（失败数 0）；`ruff check --select F,E9` 无新增。
  - PR CI 通过；`gh pr merge 598 --squash --delete-branch` 为单一 squash 提交；核对 PR/mergeCommit/origin/main 与合并前只多 1 个提交；按仓库惯例确认自动 tag/release。
  - herdr `ushare-play-103` 面板部署：只读预检（Appium 健康则**不重启 Appium**）→ `w1:pA` 拉代码（`git fetch && git pull`）→ `w1:pB` `bash ./run.sh` 重启 SharePlay（不先 kill 旧进程）→ ≥2 次部署后快照。
  - 部署后快照记录：远端 HEAD / 新 PID / Appium HTTP 200 / adb devices / 主日志推进 / W·E·Traceback 计数 / `status.json`（`timers_running`、`party_id_*`）/ `data/room_state.json`；启动冒烟标记；部署后事件中 reinit/recovery 计数与 ctx。
  - 归档：`run57-deploy-report.md`、`run57-cleanup-report.md`、复制 fix 报告 `run57-fix-report.md`、验收目录 4 份文档 + probes/evidence；单个 docs 提交 push `origin/main`；清理 `run57-fix` worktree 与分支；核对各 dispatch 退出状态；issue 复查。
- Out of scope / Non-goals:
  - 修改产品代码/测试/配置（验收节点只读；仅写 docs 验收产物与本轮报告）。
  - 清理远端遗留物（`M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）；重启健康 Appium；恢复操作者已停止的 Timer；向机器人投递改变房间/权限/定时状态的命令。
  - 端到端重放「设备/UiAutomator2 侧 `/source` 真实挂起」：该故障为偶发设备侧事件，部署前无法可控触发；以独立探针（本地真实挂起 HTTP 服务）+ 部署后只读观察窗替代，明确标注 DEFER 项与原因。

## Roles
- User: 通过任务书授予验收契约、合并与部署授权（yolo 免审批模式，免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run57-accept，task_69cdac480024 / dispatch ctx_6831569b9956）。
- Development Agent: 上游 run57-fix（dispatch ctx_4c997fdeb06e，outcome succeeded），交付 PR #598（分支 `fix/driver-read-timeout`，提交 `4055b28`）。
- Isolation note: 单 worker 节点（任务书要求不派子代理）→ 子代理隔离不可用，采用单节点降级黑盒模式：独立于 fix 自述重新采集证据（自写探针、自跑测试、独立远端快照），不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `bd4efc7`，未 push）；fix worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run57-fix`（`fix/driver-read-timeout` @ `4055b28`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据；`config.local.yaml` 只读。
- External systems: GitHub PR #598 / CI；远端 Appium（`http://127.0.0.1:4723/status`）；Soul App 现场（只读）。
- Data access: 本地 git/pytest；远端只读日志、events.jsonl、status.json、room_state.json。
- Safety limits: adb 无法建立即终止部署；不重启健康 Appium；不 `kill -9`；不碰 `.commandcode/` 与远端遗留物；远端仅 `herdr --machine ushare-play-103 pane list|read|run`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-TIMEOUT | WebDriver 客户端读请求有界超时 | 独立探针：本地挂起 HTTP 服务上 `_apply_http_timeout(driver, 0.4)` 后请求在阈值内抛 `urllib3` 超时、仅 1 条连接；基线 `RemoteConnection.get_timeout() is None` 且无该机制 | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt`、`evidence/connection-binding.txt` | pending |
| AC-CONFIG | `appium.http_timeout` 默认 90s 可配置 | 探针读取 `config.yaml` (`http_timeout: 90`)、`APPIUM_HTTP_TIMEOUT_SECONDS == 90.0` 且大于 `APPIUM_ADB_EXEC_TIMEOUT_MS`(60s)、`docs/config.md` 登记 | 同上 | pending |
| AC-REINIT | `driver.reinit.*` 结构化 ctx + 重复 WARNING/线性退避 + 窗口复位 + error ctx | 探针：首试 attempt_index=1 INFO sleep=1.0；10 分钟内二次 attempt_index=2 WARNING sleep=2.0；>600s 后复位 attempt_index=1；`duration_ms` 数值正确；失败路径 `driver.reinit.error` ERROR 带 ctx | 同上 | pending |
| AC-RECOVERY | 装饰器捕获 urllib3 超时/HTTPError、带触发上下文与耗时、读写重试策略不变 | 探针：超时先发 `driver.request_timeout` WARNING(method/op/elapsed_s)，`recovery.reinitialized` 含 `blocked_s/elapsed_s/retry=True` 并单次重试；非超时 HTTPError 不误报 timeout 事件；失败路径 `recovery.failed` ERROR 带耗时；`retry=False, op="write"` 不重试并走 `recovery.no_retry` | 同上 | pending |
| AC-TESTS | PR 修改测试 + 相关既有测试全绿 | `uv run pytest` 6 文件 → 36 passed，exit 0 | `evidence/pytest-targeted-candidate.txt` | pending |
| AC-FULL | 全量单测回归 | `uv run pytest -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | pending |
| AC-LINT | 静态检查无新增 | 改动 8 个 py 文件 F/E9：候选 1 = 基线 1（既有 F401）；全仓候选 169 = 基线 169 | `evidence/ruff.txt` | pending |
| AC-CI | PR #598 CI 通过 | `gh pr checks 598` → Test pass 5m27s；MERGEABLE / CLEAN | `evidence/pr-ci.txt` | pending |
| AC-MERGE | squash 合并为单一提交 | `gh pr merge 598 --squash --delete-branch` → MERGED；mergeCommit = `origin/main` = 本地 main；相对合并前新增提交数 = 1；自动 tag/release 结果 | `run57-deploy-report.md`、`evidence/merge-result.txt` | pending |
| AC-DEPLOY | herdr 面板部署 + 部署后复检 | 远端 `git fetch && git pull` 到新 HEAD；Appium 预检健康不重启；`w1:pB` `bash ./run.sh` 新三件套 PID；≥2 次部署后快照：HEAD=新 SHA、Appium 200/ready、adb 双设备、主日志推进、W/E/TB、`status.json`、`room_state.json` | `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt` | pending |
| AC-SMOKE | 部署后真机冒烟 | 启动日志含 `AppHandler logger 设置完成`、`Loaded N timers`、`Room verified`；启动后 W/E/TB=0；状态循环 `state.ready` 持续推进；座位/房间/Timer 状态正常；无新增周期性 W/E/TB | `run57-deploy-report.md`、`evidence/post-deploy-snap*.txt` | pending |
| AC-LIVE | 真机断言（reinit 复发、ctx、长空窗、命令成功） | 部署前基线栏（`events.jsonl` 全文件 3 组 reinit ctx 全空、recovery.failed=0、driver.reinit.error=0）与部署后观察窗栏分列；若窗口内未出现实际 reinit/慢请求，标注 **DEFER（设备侧偶发故障不可控复现，留待下一轮 24h 巡检日志复核）**；`/info`、`/playlist` 命令成功与 `state.ready` 长空窗同口径 | `evidence/pre-deploy-snap.txt`、`evidence/post-deploy-snap*.txt`、`run57-deploy-report.md` | pending |
| AC-CLEANUP | 收尾清理 | 复制 fix 报告、归档 docs 单提交 push；`run57-fix` worktree 与临时分支移除；巡检/修复 dispatch `liveness=exited` / `terminalState=released`（或记录实际状态）；issue 复查结果 | `run57-cleanup-report.md` | pending |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。任何 AC-TIMEOUT/CONFIG/REINIT/RECOVERY/TESTS/FULL/LINT/CI 失败 → 验收 FAIL，停止合并/部署；部署阶段 adb 不可用 → 立即终止部署并保留原服务状态（force_majeure/blocker 记录）。

## Review
- Reviewed by User: 任务书 yolo 免审批授权（验收通过即可自动 squash 合并与部署）
- Approved version/date: v1.0 / 2026-12-19 06:05 CST
- Change history: v1.0 初版。
