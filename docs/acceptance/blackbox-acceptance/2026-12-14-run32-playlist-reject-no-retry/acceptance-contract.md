# Acceptance Contract — run32 #585 歌单守护拒绝不再触发通用重试与假 WARNING

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run32-blackbox-acceptance-585
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run32-playlist-reject-no-retry/
- source_contract: PR #585 + `docs/patrol/run32-patrol-report.md` §4.4/§8.2 + `docs/patrol/run32-fix-report.md`
- precondition_report: [precondition-report.md](precondition-report.md)
- testing_checklist: [testing-checklist.md](testing-checklist.md)
- execution_report: [execution-report.md](execution-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 整点 Timer 的 `:playlist` 被歌单守护**策略拒绝**时，用户侧仍看到 `Failed to play playlist, because <守护原因>`；但服务端不再把这次**确定性拒绝**当作瞬时失败，因而不再 `retrying (1/1)`、不再打每小时 1 条的 WARNING。真正的瞬时失败仍照常重试一次。
- Why this matters: run32 巡检在 `#584` 段连续三个整点（`03:00:01/04:00:05/05:00:04`）观察到同一签名 W；时间驱动、反复、不自愈，属真问题（低危）。同时守护拒绝本身是设计内行为，**功能正确**，缺陷仅在重试分类。
- Required completion date/context: 合并部署前完成离线黑盒验收并给出独立裁决；真机整点效果由下游部署节点在部署后复验。

## Scope
- In scope:
  - 候选构建 = PR #585 head（`3462478c948ae9391286fc17f3e4c0f873c9ad99`），与远端分支 HEAD 一致。
  - 公开结果契约：`PlaybackResult.as_response()` 对 `REJECTED` 携带 `rejected` 标记，`FAILED`/`STARTED` 形状不变。
  - 命令层行为：`REJECTED + retry=true` 只执行 1 次、不 sleep、不产生 `command.retry` 事件、无 WARNING，且仍按 `error_template` 渲染守护原因给用户。
  - 防过度修复：真正的瞬时失败（`FAILED`/`{"error": ...}`）仍重试一次。
  - 不回退 `#584`：operator 让位短路（`deferred`）仍不重试、不渲染。
  - 候选全量 pytest + 关键面冒烟 + 差分负面扫描 + PR CI。
  - 远端基本功能冒烟（当前 pre-fix 生产构建）：服务在跑、`/info` 真实答复、Appium `/source` 可读房间状态、进程存活、观察窗口无新增周期性 W/E。
- Out of scope:
  - 合并、部署、关 issue、修改远端文件、SIGTERM/重启服务。
  - 真机部署后整点 `playlist` 效果（需下游部署节点复验）。
  - P1/P2/P3/run24/#576/#577/O8/O11–O15/N1/N2/N3（巡检已判定不修或另开 issue）。
  - `skip`/`pause` 的守护拒绝路径（巡检判定当前无周期性触发，未纳入本轮修复）。
- Non-goals:
  - 不把开发者单测当独立验收证据；修复项由自写探针取证并以 pre-fix 负向对照证明判别力。
  - 不为让 AC 通过而修改 `src/`。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（本 dispatch）。
- Development Agent: run32 修复 worker（worktree `run32-fix`，分支 `fix/run32-playlist-reject-no-retry`，HEAD `3462478`）；已结束，本轮不再启动。
- Testing Agent: 本验收 worker（worktree `run32-accept`，独立写验收产物与探针）。
- Isolation: dispatch 明确禁止子代理 → 采用与 run30 相同的**单 worker degraded isolation**；验收判据仅取自巡检/PR 的公开描述与公开接缝，判别力由 pre-fix 负向对照保证，不以开发者单测代替独立证据。

## Resources And Preconditions
- Environment: macOS 本机；候选源码 worktree `run32-fix` @ `3462478`（PR #585 head，`.venv` Python/pytest）；pre-fix 基线 `run32-accept`=origin/main @ `6fe4c3a`；远端 `ushare-play-103`（`tony@192.168.8.103`）当前部署 HEAD `768ec45c`（#584，pre-fix）。
- Accounts / permissions: 本机只读；远端仅经 `herdr --machine ushare-play-103 pane run/read`；不 ssh、不 attach、不 `pane focus`、不改远端文件、不重启。
- Credentials / config: 候选 `.venv`；`uv` 可选；`config.yaml` 只读。
- External systems: GitHub PR #585；远端服务面板 `w1:pB`、仓库 shell `w1:p9`、Appium 面板 `w1:p1`；命令投递口 `~/github.com/forchain/UShareIPlay/.agent/commands/`。
- Data access: 仅公开接缝（命令层 use case、`as_response()` 公开契约、服务日志、Appium session source）。
- Safety limits: 不合并、不部署、不改 `src/`、不 force push；远端后台命令用静默 `/` 前缀；只写 `.agent/commands/*.cmd` 投递口。
- Precheck Status: passed（离线 + 远端冒烟范围；真机整点项 deferred）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-SHA | 被测构建就是 PR #585 候选提交 | 代码提交 `bc201226`；报告提交/PR head = `3462478`；二者仅差 `docs/patrol/run32-fix-report.md` | evidence/candidate-binding.txt | passed |
| AC-REPRO | 负向对照：pre-fix 同口径复现原症状 | pre-fix 探针 `rejected` dispatch：calls=2、sleep=0.5、retry=1、WARNING 原文 | evidence/probe-prefix.txt | passed（复现成立） |
| AC-C1 | `REJECTED.as_response()` 携带 `rejected` 标记，`FAILED`/`STARTED` 形状不变 | 探针 C1/C2/C3 | evidence/probe-candidate.txt | passed |
| AC-C4 | REJECTED+retry=true 不重试/不 sleep/无 retry 事件/无 WARNING，且用户仍看到守护原因 | 探针 C4：calls=1、sleeps=[]、retry_events=0、warnings=[]、rendered 含守护原因 | evidence/probe-candidate.txt | passed |
| AC-C5 | 防过度修复：瞬时失败仍重试一次 | 探针 C5：calls=2、sleeps=[0.5]、retry_events=1 | evidence/probe-candidate.txt | passed |
| AC-C6 | `#584` operator 让位短路不回退 | 探针 C6：calls=1、retry_events=0、rendered=None | evidence/probe-candidate.txt | passed |
| AC-C7 | 对照：retry=false 时拒绝只执行一次 | 探针 C7：calls=1、retry_events=0 | evidence/probe-candidate.txt | passed |
| AC-SILENT | 用户可见面不变：拒绝消息仍被静默、不广播到房间 | 探针 C8（silent 上下文仍 True）+ C9（真实 `MessageDispatch.send_screen_message` 抑制且无出站；silent=False 对照才发出） | evidence/probe-candidate.txt | passed |
| AC-GUARD | `PlaylistGuard` 未被修改（守护规则不变） | 类体 59 行 sha256 修复前后一致；`message_dispatch.py` 不在 diff | evidence/guard-and-silent-identity.txt | passed |
| AC-CONSUMER | `as_response()` 新增 `rejected` 键无命令层之外的消费者 | `src` 中仅 6 个 chat 适配器 `return result.as_response()` 交给命令层 | evidence/guard-and-silent-identity.txt | passed |
| AC-REG1 | 候选全量 pytest | 记录 passed/failed 数、退出码 | evidence/pytest-full.txt | passed（3249 passed / exit 0） |
| AC-REG2 | 命令/播放/歌单关键面冒烟 | 相关文件 pytest 通过 | evidence/pytest-smoke-surfaces.txt | passed（130 passed / exit 0） |
| AC-DIFF | 差分负面扫描 | 仅 2 src + 8 tests + 1 docs；新增日志均为行为触发；无 print/pdb、无双轨/降级/新开关、无 `getattr`、无术语误用 | evidence/negative-diff-scan.txt | passed |
| AC-CI | PR #585 CI | Test 检查通过、mergeState 可合 | evidence/pr-ci.txt | passed（Test SUCCESS / CLEAN） |
| AC-SMOKE | 远端基本功能冒烟（pre-fix 生产构建） | 服务进程存活（PID 不变）、`/info` 真实答复、Appium session `/source` HTTP 200、观察窗口无新增 W/E | evidence/smoke-remote.txt | passed |
| AC-PROD | 部署后整点：`:playlist` 不再出现 `retrying (1/1)` W，且仍被守护拒绝 | 部署后跨整点日志同口径统计 | 下游部署节点复验 | deferred |

## Failure Classification
按 `references/failures-and-remediation.md`：
- 离线可复现失败：`system_defect`，记录后交回协调者，不改生产代码。
- 真机/部署日志依赖：`external_dependency_gap` → `force_majeure`/deferred，明确复核责任方与阈值。
- 探针自身错误：`acceptance_harness_gap`/`test_defect`，修正探针后重跑一次。
- 冒烟中发现用户可见缺陷：判 `failed`，逐条写现象/复现/证据/严重度。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-14 05:50 CST
- Change history:
  - v1.0（2026-12-14）：按巡检 §4.4/§8.2 与 PR #585 建立「契约保持 + 不重试 + 防过度修复 + #584 不回退 + 回归/冒烟/差分/CI + 远端冒烟」AC。
