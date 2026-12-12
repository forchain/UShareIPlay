# Acceptance Contract — run 22 黑盒验收（PR #577）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-11-19（本地 skill 副本）
- workflow_id: blackbox-2026-12-12-run22-playlist-playing-indicator-stale
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run22-playlist-playing-indicator-stale/
- source_contract: run 22 编排任务 D1「对 PR #577（N1 修复）做黑盒验收」+ 用户给定 P1–P5 检查清单
- precondition_report: [precondition-report.md](precondition-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 整点 QQ 音乐歌单刷新不再产生 `Playing indicator invisible in playlist playing` WARNING，歌单条目读取与播放启动语义保持不变。
- Why this matters: run 22 公开巡检报告在 #576 当前构建的 12:00:52、13:00:48 观察到该 WARNING 重复出现；两次虽随后启动播放，但告警本身是用户要求修复的残余面。
- Required completion date/context: 2026-12-12 run 22 D1；D2 负责合并部署后的远端整点复核。

## Scope
- In scope: PR #577，分支 `fix/run22-playlist-playing-indicator-stale`，头提交 `ab8842c20d8edd8f4dea44685cb90dd31c227fc1`，base `main` `9f112c220a305014c1312c628132c4146cfa31a0`；公开测试结果、公开巡检日志与生成物。
- Out of scope: 实现源码、PR diff、修复报告的根因/改动章节、开发推理；远端服务部署、重启、房间命令、聊天/座位操作；P5 的部署后观察。
- Non-goals: 不修改产品代码，不制造真机 UI 复现，不把 #576 的远端日志写成 #577 已部署证据。

## Roles
- User: run 22 编排指令发出者与批准方。
- Acceptance Coordinator: 编排协调者，锁定本契约并接收 D1 结果。
- Development Agent: PR #577 的开发 worker；其实现细节不进入 Testing Agent 输入。
- Testing Agent: 本 worker，独立 worktree `run22-accept`，仅使用公开 CLI 输出、测试结果、公开巡检报告与 git 身份。
- Isolation: 当前会话无可用 multi-agent sub-agent 工具；按用户指令采用 degraded mode，严格冻结黑盒输入，不宣称 sub-agent 独立验证。

## Resources And Preconditions
- Environment: 本地 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run22-accept`，测试分支 `test/run22-playlist-indicator-acceptance`；PR head 已 checkout。
- Accounts / permissions: 本地 `gh` 可读取公开 PR 元数据；本地 `git` 可读取 origin；无需远端写权限。
- Credentials / config: 本地项目依赖由 `uv` 管理；不读取或修改远端配置。
- External systems: GitHub PR #577 的公开元数据；`docs/patrol/run22-patrol-report.md` 的公开日志证据。
- Data access: 仅本地测试输出、git/gh CLI 输出与仓库内公开巡检报告；不注入任何远端面板。
- Safety limits: 不读实现 diff/源码判定，不合并、不部署、不重启远端，不操作 Soul 房间，不修改远端文件。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| P1 | 前置条件探针 | `uv`/`pytest` 版本、3203 tests collect、PR #577 公开元数据、公开巡检报告可读 | 命令输出可复核 | passed |
| P2 | 歌单主判据 | 受影响公开测试组通过，验证无 WARNING 语义回归且条目读取/播放语义不变 | `253 passed`，含 `test_playlist_playback_warning.py` | passed |
| P3 | 冒烟与全量回归 | QQ 音乐/歌单/播放及座位/聊天组通过；全量 pytest 通过 | 253 targeted + 3203 full tests 全绿 | passed |
| P4 | 真机整点 RecyclerView 重绘 | run22 现场公开日志 12:00:52、13:00:48；禁止远端房间操作 | 无法在 D1 安全窗口触发 #577 真机路径 | skipped_force_majeure |
| P5 | 部署后远端整点复核 | 合并部署后远端日志中该 WARNING 计数归零 | 由 D2 观察；D1 不冒充已部署 | deferred |

## Cycle Acceptance 条款
用户编排指令已预先授权本次 `/blackbox-acceptance-gate` 验收，并明确允许 cycle acceptance：真机 UI 与整点窗口无法安全取得时，P4 可带明确 `skipped_force_majeure` 标注；P5 保留为 D2 的部署后 deferred gate。P1–P3 必须通过，P4 必须附巡检报告替代证据与残余风险，方可形成 D1 `accepted`（不等同于 P5 完成后的最终生产签收）。

## Approval
- Approval event: 用户 run 22 编排指令（2026-12-12）预先批准「调用 `/blackbox-acceptance-gate` 验收；bug 难复现就做必要冒烟测试确保基本功能没受影响，随后自动合并并部署」。
- Approved by: 用户。
- Locked by: 编排协调者。
- Approved / locked date: 2026-12-12 CST (+0800)。
- Approved version: v1。

## Failure Classification
按 [`references/failures-and-remediation.md`](../../../../../.agents/skills/blackbox-acceptance-gate/references/failures-and-remediation.md) 分类；本轮执行层首次错误的文件参数展开记为 `execution_error`，重试成功，不影响产品判定。

## Review
- Reviewed by User: 是；预授权无需逐条等待人工确认。
- Change history:
  - v1（2026-12-12 15:47 CST +0800）：建立 D1 PR #577 黑盒验收契约。
