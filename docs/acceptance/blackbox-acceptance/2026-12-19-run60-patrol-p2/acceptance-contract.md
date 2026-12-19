# Acceptance Contract — run60 巡检两项 P2 修复（PR #600：P2-A 非就绪房间自愈 / P2-B `/admin 资料卡重试与失败清理`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-19
- workflow_id: run60-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/
- source_contract: 用户任务书（Orca brief，run60-accept / task `task_5b94b8160695` / dispatch `ctx_51c1014766c7`，run id `run_231817b3f81d`）+ run60 巡检报告 §6.2/§7.2（判定 A）与 §8（下一轮关注点）+ run60 修复报告 §1/§2/§4
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run60 巡检判定 A（进入修复链）的两项 P2 缺陷经 run60-fix 修复（PR #600）后，验收节点独立确认：
  1. **P2-A 非就绪房间自愈**：Soul 房间外壳在屏（anchors 含 `input_box_entry`）但长期缺 `message_content` 锚点（≥20s）时，即使无关事件持续命中（`triggered_count > 0`）也必须进入恢复流程：先实时 `ensure_chat_window_closed()` 并复检锚点，仍不就绪再 `switch_to_app` + 复检锚点，最后才 `press_back` 兜底；`ui_lock` 忙 / 暂停 / 阈值前 / 就绪页不得误触发；不重复执行本轮事件批次；状态切换与失败才记日志（不逐轮刷屏）。
  2. **P2-B `/admin` 资料卡重试与失败清理**：`open_member_profile` 首次等资料卡超时后必须重新定位行再点一次（最多 2 次尝试），卡片延迟出现时复检即成功不重点；`close()` 只有关闭键确认消失才返回 True；`ManageAdmin.manage_admin` 在 profile 打开失败返回 error 前必须显式收起可能延迟弹出的资料卡（`dismiss_profile_card`），避免残留未知页触发 `react_to_page` 连续 `press_back`。
  3. 修复后单测全量无回归、lint 无新增、PR CI 通过；squash 合并为 1 个提交并自动 tag/release；herdr 面板部署到远端 `ushare-play-103`；部署后只读快照与主干冒烟（启动/房间/座位/消息/定时器）健康；归档与清理完成。
- Why this matters: 当前生产构建 #599（`bddcb926`）在 16:46:32→16:51:36 出现 304s `state.ready` 非就绪空窗（anchors 仅 `input_box_entry` 294s，`ui_lock=none`，非读停滞），并在 17:22:40 出现 `/admin 1` 命令失败 E（`manage_admin:863`，资料卡 5s 超时，随后 `react_to_page` press_back×2）；两项均为当前构建可复现行为异常，需要独立验收后部署，并把真机再触发时序与 `press_back` 兜底风险如实记录。
- Required completion date/context: run60（2026-12-19 CST）黑盒验收 → squash 合并 PR #600 → herdr 部署 → 部署后快照/冒烟 → 归档与清理 → worker_done。

## Scope
- In scope:
  - 独立黑盒探针 `probes/probe_run60_accept.py`（本节点自写，不复用 run60-fix 新增测试）：仅从公开入口驱动被测构建（`EventManager.process_current_screen()`、`SoulOnlineDrawerDriver.open_member_profile()/close()`、`ManageAdmin.manage_admin()`），覆盖 P2-A/P2-B 核心行为与负向控制；**候选（fix worktree `216af3d` / 代码提交 `1b138cf`）应全过，修复前基线（主工作区 main `7ddbc32`）核心探针应失败**。
  - 修复前生产构建基线（远端 #599 `bddcb926`，尚未部署）：只读快照（HEAD/进程/Appium/adb/日志/events/status/room_state）+ 独立日志签名探针（P2-A anchors-only run / `state.ready` gap；P2-B `manage_admin` E / `press_back` 计数）。
  - PR #600 修改测试 + 相关既有测试 + 全量 `pytest`（0 failed）；改动 7 个 py 文件 `ruff check --select F,E9` 与基线对比无新增。
  - PR #600 CI 通过；`gh pr merge 600 --squash --delete-branch` 为单一 squash 提交；核对 PR / mergeCommit / `origin/main` / 合并前只多 1 个提交 / PR head 树 diff 为空；确认自动 tag/release（不手工打 tag）。
  - herdr `ushare-play-103` 面板部署：只读预检（Appium 健康则**不重启 Appium**）→ 仓库 shell 面板 `w1:pA` `git fetch && git pull --ff-only origin main` → SharePlay 服务面板 `w1:pB` 停旧起新（`bash ./run.sh`）→ 部署后 ≥2 次只读快照。
  - 部署后快照记录：远端 HEAD、SharePlay PID/启动时间、Appium HTTP 200/ready、adb 设备、主日志末行时间戳/推进、W·E·Traceback 计数、`status.json`（`timers_running`、`ui_lock`、`queue_size`、`party_id_*`）、`data/room_state.json` 是否未变、启动标记（`logger 设置完成`、`Loaded 33 timers`、`Timer manager started`、`Room verified at startup`）。
  - 部署后主干冒烟（只读日志/事件观察，不投递 `:` 命令）：启动/登录、房间、座位、消息/命令链路、定时器状态；P2-A/P2-B 真机再触发属事件驱动/偶发（下一次礼物公告+chat_backfill 后非就绪、下一次 `/admin 1`），窗口内无样本时如实标注 **DEFER** 与残留风险；部署后若观察到同类缺陷复发如实记录。
  - issue 巡检：`gh issue list` 两查询原始输出 `[]`（本轮无 issue，不关闭/不造 issue）。
  - 归档：`docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/**`、`docs/patrol/run60-deploy-report.md`、`docs/patrol/run60-cleanup-report.md`（巡检两份报告与 `run60-fix-report.md` 已分别未有/随 squash 合并进入 main）；单个 docs 提交 push `origin/main`；不含产品代码/测试/配置/`.commandcode/`。
  - 清理：复制 `run60-fix-report.md` 到主工作区并核对 sha256；删除 `run60-fix` worktree（`git worktree remove --force`）；删除修复分支 `fix/run60-patrol-p2` + 占位分支 `run60-fix`（如存在）；关闭上游 patrol（`ctx_822b7c14956e`）与 fix（`ctx_a4ef13ae6418`）agent（发送退出提示 + `worker-stop` 兜底），记录 worker-list；worktree 与分支列表无 run60 残留；远端遗留物保持原样。
- Out of scope / Non-goals:
  - 修改产品代码/测试/配置（验收节点只读，仅写 docs 产物与报告）。
  - 清理远端遗留物（`M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`；重启健康 Appium；向机器人投递 `:` 命令。
  - 操作者 `Timer manager stopped`（12-19 21:31:05）是否恢复（运营项；部署重启后按启动行为如实记录 `timers_running`，不额外投递命令）。
  - 强制复现事件驱动/偶发真机故障（下一次礼物/chat_backfill 后空窗、下一次 `/admin 1`）；不伪造复现。

## Roles
- User: 通过 Orca 任务书授予验收契约、合并、部署、归档与清理授权（yolo / bypass 免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run60-accept，task `task_5b94b8160695` / dispatch `ctx_51c1014766c7`）。
- Development Agent: 上游 `run60-fix`（task `task_0dd191a89a78` / dispatch `ctx_a4ef13ae6418`），交付 PR #600（分支 `fix/run60-patrol-p2`，代码提交 `1b138cf` + 报告提交 `216af3d`）。
- Patrol Agent: 上游 `run60-patrol`（task `task_f4f2087d3cef` / dispatch `ctx_822b7c14956e`），判定 A，报告 `docs/patrol/run60-patrol-report.md`。
- Isolation note: 单 worker 节点（任务书要求不派子代理）→ 子代理隔离不可用，采用单节点降级黑盒模式：独立于 fix 自述重新采集证据（自写探针、自跑测试、独立远端快照/日志探针），不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `7ddbc32`）；fix worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run60-fix`（`fix/run60-patrol-p2` @ `216af3d`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `bddcb92` = #599），日志 `/home/tony/github.com/forchain/logs`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据；`config.local.yaml` 仅 grep 读取。
- External systems: GitHub PR #600 / CI / tag-release workflow；远端 Appium（`http://127.0.0.1:4723/status`）；herdr 面板 `w1:pA`（仓库 shell，部署脚本目标）、`w1:pB`（SharePlay 服务）、`w1:p1`（Appium）。
- Data access: 本地 git/pytest/gh；远端只读日志、events.jsonl、status.json、room_state.json、ps、curl、adb。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启健康 Appium；不 kill -9；不投递任何机器人命令；不碰远端遗留物与 `.commandcode/`；脚本 base64 上传后 `bash`/`python3` 执行。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-P2A | P2-A 非就绪房间自愈：仅 `input_box_entry` 锚点 + 事件持续命中，≥20s 后先关聊天窗/复检锚点，仍不就绪再 switch/press_back；不重放事件批次；阈值前/就绪/UI busy 不误触发；无事件未知页 back 保留 | 独立探针：核心 2 例 + 负向控制 4 例；候选 6/6 通过、基线核心 2 例失败（triggered_count>0 永久抑制恢复） | `probes/probe_run60_accept.py`、`evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | passed |
| AC-P2B | P2-B `/admin` 资料卡重试 + 诚实 close + 失败清理：超时后重新定位行再点（最多 2 次）；延迟卡片复检不重点；`close()` 未消失返回 False；`manage_admin` 失败返回前显式 `card:dismiss` | 独立探针：核心 5 例 + 负向控制 2 例；候选 7/7 通过、基线核心 5 例失败 | 同上 | passed |
| AC-TESTS | PR 修改测试 + 相关既有测试全绿 | 5 个测试文件 `pytest -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | passed |
| AC-FULL | 全量单测回归 | `pytest tests/ -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | passed |
| AC-LINT | 静态检查无新增 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 个 py 文件：候选 ≤ 基线（均为既有 F541），改动行无新增 | `evidence/ruff.txt` | passed |
| AC-CI | PR #600 CI 通过 | `gh pr checks 600` → Test pass；`gh pr view 600` → CLEAN / MERGEABLE | `evidence/pr-ci.txt` | passed |
| AC-MERGE | squash 合并为单一提交 + 自动 tag/release | `gh pr merge 600 --squash --delete-branch` → MERGED；mergeCommit = `origin/main`；相对合并前新增提交数 = 1；`216af3d`/`1b138cf` 与合并后树 diff 为空；自动 tag/release 结果（不手工打 tag） | `evidence/merge-result.txt`、`run60-deploy-report.md` | passed |
| AC-DEPLOY | herdr 面板部署 + 部署后快照 | 远端 `w1:pA` `git fetch && git pull --ff-only origin main` 到新 HEAD；Appium 预检 200/ready 不重启；`w1:pB` 停旧 → `bash ./run.sh` 起新；≥2 次部署后快照：HEAD=新 SHA、新 PID/启动时间、Appium 200/ready（PID 未变）、adb 双设备、主日志推进、W/E/TB、`status.json`、`room_state.json` | `evidence/pre-deploy-snap.txt`、`evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt` | passed |
| AC-SMOKE | 部署后真机启动/主干冒烟 | 启动标记（`logger 设置完成`、`Loaded 33 timers`、`Timer manager started`、`Room verified at startup`）；`state.ready` 持续推进；`state.snapshot` 锚点含 `message_content`；座位/房间/Timer 状态正常；无新增周期性 W/E/TB、无 `Application stopped`/`toggle_paused` | `evidence/post-deploy-snap*.txt`、`run60-deploy-report.md` | passed |
| AC-LIVE | 真机复验 P2-A/P2-B（基线 vs 部署后观察窗） | 修复前生产基线：16:46 anchors-only 294s、`manage_admin` E=1、`press_back`=2、无 `missing message_content anchor`/`Recovered Soul ready page`；部署后观察窗核对 `missing message_content anchor`/恢复日志、`manage_admin` E、`sender_nickname` 超时、`press_back` 及 anchors-only run；事件驱动/偶发无样本时标注 **DEFER** 与残留风险 | `evidence/pre-deploy-snap.txt`、`evidence/baseline-external-probe.txt`、`evidence/post-deploy-probe*.txt`、`run60-deploy-report.md` §4 | **DEFER**（基线复现；观察窗无复发签名） |
| AC-ISSUE | issue 巡检 | 两个 `gh issue list --json` 查询均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | passed |
| AC-CLEANUP | 收尾清理与归档 | 单个 docs 提交（仅 docs，不含 `.commandcode/`）push `origin/main`；`run60-fix` worktree 与 `fix/run60-patrol-p2`/`run60-fix` 分支删除；上游 patrol（`ctx_822b7c14956e`）与 fix（`ctx_a4ef13ae6418`）dispatch `state=succeeded` / `liveness=exited` / `terminalState=released`；远端遗留物只读确认未变 | `run60-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 任一 AC-P2A/P2B/TESTS/FULL/LINT/CI 失败 → 验收 FAIL，停止合并/部署；不自行改代码。
- 部署阶段 adb 不可用 → 立即终止部署并保留原服务状态（blocker 记录）；Appium 不健康时按任务书先建链再在 Appium 面板恢复，建不起来即终止并报告。
- 真机 P2 复发项无样本：不降低探针判据，按契约标注 DEFER 并写入残留风险；若部署后观察到同类缺陷复发（如持续仅 `[input_box_entry]` 锚点、`missing message_content anchor` 恢复失败、`manage_admin` E / `press_back`×2），如实写入验收报告并评估是否影响 PASS 判定。

## Review
- Reviewed by User: 任务书 yolo / bypass 免审批授权（验收通过后 squash 合并/部署/归档/清理）。
- Approved version/date: v1.0 / 2026-12-19 22:02 CST
- Change history: v1.0 初版。
