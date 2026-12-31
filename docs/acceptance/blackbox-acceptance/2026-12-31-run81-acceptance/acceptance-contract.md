# Acceptance Contract — run81 PR #628 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run81-accept-pr-628
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-31-run81-acceptance/
- source_contract: PR #628 (`https://github.com/forchain/UShareIPlay/pull/628`, commit `07cf2aa`) & run81 patrol (`docs/acceptance/blackbox-acceptance/2026-12-31-run81-patrol/execution-report.md`)
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-31-run81-acceptance/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立验证 PR #628（`fix/run81-patrol-defects`，`07cf2aa`）消除 run81 巡检确认的 2 项代码缺陷（DEF-81-1、DEF-81-2），且未破坏 UShareIPlay 现有基本功能、线上运行服务稳定、具备合并与后续部署条件。
- Why this matters: DEF-81-1 导致 QQ 音乐 `:playlist` / `:next` 在 `home_nav` 非首页/已下滑态下确定性 2/2 失败；DEF-81-2 导致用户已坐在自己预订座位上时误报 `[E]` 污染巡检告警。
- Required completion date/context: `2026-12-31`（run81 巡检独立验收节点，`run81-accept`）。

## Scope
- In scope:
  - 在本机独立 worktree（`/Volumes/Data/orca/workspaces/UShareIPlay/run81-accept`，checkout `07cf2aa`）验证 PR #628 候选构建的回归测试与相关模块测试。
  - 只读观测远端 `ushare-play-103`（`w1:p1` Appium、`w1:pB` `ushareiplay`、Appium HTTP `/status` 与 `/sessions`）基线健康与观察窗口日志。
  - 核查 PR #628 CI 状态与可合并性（`gh pr view 628`）。
- Out of scope:
  - 源码修改、PR 合并、远端部署、服务重启、修改远端文件或房间设置。
  - 向线上房间发送公屏前缀 `:` 命令。
- Non-goals:
  - 解决非代码缺陷 OBS-81-1（Tailscale/adb 夜间断链）、OBS-81-2（面板读空）、OBS-81-3（低频瞬态噪声）。
  - 在真机上破坏性复现 QQ 音乐首页下滑/切 tab 或占座弹窗竞态（标记为 deferred）。

## Roles
- User: Tony（审批与最终决策）
- Acceptance Coordinator: `run81-accept` worker (`term_3b752758-0c67-459d-873c-45e77bacb893`)
- Development Agent: `run81-fix`（已完成 PR #628，与本验收工作目录隔离）
- Testing Agent: `run81-accept` worker（独立 worktree 降级直跑模式：当前任务指令明确禁止启动 subagents，仅依赖公开接口、测试结果与远端只读观测）

## Resources And Preconditions
- Environment: 本机 macOS 独立 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run81-accept`（detached HEAD `07cf2aa`）；远端 `ushare-play-103`（只读）。
- Accounts / permissions: 本地 `uv`、`gh`（只读查询）、`herdr --machine ushare-play-103`（只读 pane/process-info）、Appium HTTP `192.168.8.103:4723`（只读 `/status`、`/sessions`）。
- Credentials / config: 复用本机已有 CLI 登录态与远端已运行服务。
- External systems: GitHub PR #628、GitHub Actions CI、远端 `ushare-play-103`。
- Data access: 只读。
- Safety limits: 不 ssh/scp/rsync、不 attach、不改远端文件、不重启服务、不改房间设置、不发送公屏 `:` 命令。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-1 | 缺陷根因消除（DEF-81-1 与 DEF-81-2） | 候选构建 `07cf2aa` 定向回归测试输出（`test_query_music_clicks_home_nav_when_search_entry_missing`、`test_occupied_seat_same_user_logs_info_not_error`）及 `test_occupied_seat_screen_message_waits_for_avatar_card_to_close` 通过记录；并明确标注真机未复现原 bug 及原因 | pytest 实测终端输出与 PR #628 before/after 证据核对 | passed |
| AC-2 | 基本功能未受影响（远端服务冒烟与观察窗口稳定性） | 远端 `w1:p1`/`w1:pB` 两次采样 PID 一致、Appium HTTP `/status` `ready: true`、`/sessions` 活跃会话、观察窗口内 `w1:pB` 业务推进正常且无**新增** `[E]`/`Traceback`/轮询刷屏 | `herdr pane process-info`、`pane read` 日志原文与 `curl` 输出 | passed |
| AC-3 | 远端部署前候选构建基本功能健康 | 候选构建 `07cf2aa` 的 QQ Music + Seat 模块测试套件实测通过；PR #628 CI 状态检查与 `mergeable` 状态核对；真机破坏性项明确 deferred | pytest 全量输出、`gh pr view 628` 输出与未覆盖项清单 | passed (CI pending) |

## Failure Classification
按 `blackbox-acceptance-gate` 的 `references/failures-and-remediation.md` 分类；当前未启动子代理（任务规定“no subagents or helper workers”），按 degraded single-agent mode 执行并冻结输入。

## Review
- Reviewed by User: 编排器任务书（`task_04def56caf2b`）下发验收目标与约束
- Approved version/date: v1.0 / `2026-12-31T09:26:10+08:00`
- Change history: 初始版本，绑定 PR #628（`07cf2aa`）与 run81 巡检报告
