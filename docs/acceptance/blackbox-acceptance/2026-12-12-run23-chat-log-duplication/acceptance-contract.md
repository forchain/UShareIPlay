# Acceptance Contract — run 23 黑盒验收（PR #578 chat.log 重复）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-11-19（本地 skill 副本）
- workflow_id: blackbox-2026-12-12-run23-chat-log-duplication
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/
- source_contract: run 23 编排任务 D1「对 PR #578（chat.log 重复修复）做黑盒验收」+ 用户给定 P1–P5 检查清单
- precondition_report: [precondition-report.md](precondition-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle
- contract_timestamp: 2026-12-12 18:09:42 CST +0800

## Goal
- User-visible outcome: 机器人补漏（回溯扫描历史聊天区）时，同一条聊天消息不再被重复写进 `chat.log`，也不再被重复入队执行；同时 Soul 真实重发的同文本系统公告（心动糖果铺、派对通行证、`进来好久了，邀请我上麦吧` 等）必须仍然被完整记录与派发。
- Why this matters: run 23 定位报告在 12-12 的活跃文件中测得 23.5%–40.5% 的记录重复率，其中 50%–100% 属于「同一屏幕消息被重复记录」的补漏回声（A 桶）；两轮补漏还会造成命令真实重复入队（定位报告 §3.2d 给出 34 次同内容 ≤120s 重复入队）。
- Required completion date/context: 2026-12-12 run 23 D1；D2 负责合并部署后的 P5 远端复核。本轮只做 D1 验收，不冒充部署后签收。

## Scope
- In scope: PR #578，分支 `fix/run23-chat-log-duplication`，head `6d8187335b50683e715dc814a40879ec7774c39f`，base `main` `f294770fc4b1ea492ac6a72d5b530aca0451e1d6`；独立本地验收分支 `test/run23-chat-log-dedup-acceptance`；公开 pytest 结果、公开定位报告、公开生成物与 git/gh 身份。
- Out of scope: 实现源码与 PR diff、`src/ushareiplay/adapters/inbound/runtime/message_manager.py` 的改动内容、开发方新增用例 `tests/test_chat_backfill_dedup.py`、修复报告的「根因/改动」章节、任何开发推理；远端服务部署/重启、房间与聊天/座位命令、远端文件修改；P5 的部署后观察。
- Non-goals: 不修改产品代码；不为制造 P4 而操作远端房间；不把 #576 构建的远端日志写成 #578 已部署证据；不做按文本的全局去重（会误杀合法公告）。

## Roles
- User: run 23 编排指令发出者与批准方。
- Acceptance Coordinator: 编排协调者，锁定本契约并接收 D1 结果。
- Development Agent: PR #578 的开发 worker（另一个 Command Code 会话）；其实现细节不进入 Testing Agent 输入。
- Testing Agent: 本 worker，独立 worktree `run23-accept`，仅使用公开 CLI/测试输出、公开定位报告、公开日志只读面与 git/gh 身份。
- Isolation: `Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.` 本 worker 受 Orca 单 worker 约束不启用 helper sub-agent，按 degraded strict-black-box 执行；编排层面已有角色分离（开发 = 另一 Command Code 会话，验收 = 本会话），并冻结 Testing 输入，不宣称 sub-agent 独立验证。

## Resources And Preconditions
- Environment: 本地 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run23-accept`，独立验收分支 `test/run23-chat-log-dedup-acceptance`，已 checkout PR head；`uv 0.12.23`、CPython `3.13.5`、`pytest 9.0.2`。
- Accounts / permissions: 本地 `gh` 可读公开 PR 元数据；本地 `git` 可读 origin；远端 `herdr --machine ushare-play-103` 只读 pane 通道可用；无需远端写权限。
- Credentials / config: 本地项目依赖由 `uv` 管理；不读取或修改远端配置。
- External systems: GitHub PR #578 的公开元数据；远端 `/home/tony/github.com/forchain/logs/` 的只读日志面板 `w1:pC`；仓库内公开定位报告 `docs/patrol/run23-chat-log-duplication-report.md`。
- Data access: 仅本地测试输出、git/gh CLI 输出、仓库内公开报告与只读 `chat.log` 统计；不读取 SQLite 用户数据。
- Safety limits: 不读实现源码/diff/开发用例/根因章节；不合并、不部署、不重启远端；不操作 Soul 房间、聊天或座位；远端只允许只读取证，注入仅限白名单面板 `w1:p9` / `w1:pA` / `w1:pC`，且只注入 base64 只读脚本；`w1:p1`（`./appium.sh`）与 `w1:pB`（`bash ./run.sh`）永远只读、禁止注入。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| P1 | 前置条件探针 | `uv`/`pytest` 可运行、测试可收集、PR #578 可读且 head/base 匹配、远端日志只读通道可用 | precondition-report.md RES-001–008 的命令输出可复核 | passed |
| P2 | 独立黑盒探针 | 自写公开 seam 探针：两轮补漏对同一消息只写 1 次、只入队 1 次；同一次扫描两条同文本不同位置行派发 2 次；base 对照应失败 | `probes/test_chat_log_dedup_blackbox.py`，head `2 passed`、base `2 failed` | passed |
| P3 | 冒烟与全量回归 | 受影响面（聊天摄入/补漏/引用/礼物/自己的消息）与邻近面（座位/房间/命令队列/播控）全绿；全量 `uv run pytest -q` 全绿 | 237 + 849 + 316 targeted tests；3210 full tests | passed |
| P4 | 真机复现 | 真实聊天滚动 + 多人发言触发补漏回扫 | D1 无法安全取得；用定位报告现场日志替代，记 `skipped_force_majeure` | skipped_force_majeure |
| P5 | 部署后远端复核 | 部署后 ≥1h：`[W]` 计数、同文本 90s 内出现次数、`backfill command added to queue` 同内容 120s 重复数、补漏回声桶与合法公告桶 | 由 D2 观察；D1 保持 deferred，未观察到必须写「未验证」 | deferred |

## Cycle Acceptance 条款
用户 run 23 编排指令（2026-12-12）已预授权：调用 `/blackbox-acceptance-gate` 验收；bug 难复现就做必要冒烟测试确保基本功能没受影响，随后自动合并并部署。据此本契约允许 **cycle acceptance**：P4 在无法安全取得真机聊天流时，可带明确 `skipped_force_majeure` 标注并附定位报告现场日志；P5 保留为 D2 的部署后 deferred gate。P1–P3 必须通过，P4 必须附替代证据与残余风险，方可形成 D1 `accepted`；该结论不等同于 P5 完成后的最终生产签收。

## Approval
- Approval event: 用户 run 23 编排指令（2026-12-12）预先批准本次 `/blackbox-acceptance-gate` 验收与后续自动合并部署，无需逐条人工确认。
- Approved by: 用户。
- Locked by: 编排协调者。
- Approved / locked date: 2026-12-12 CST (+0800)。
- Approved version: v1。

## Failure Classification
按 [`references/failures-and-remediation.md`](../../../../../.agents/skills/blackbox-acceptance-gate/references/failures-and-remediation.md) 分类；本轮执行期唯一的测试参数错误记为 `execution_error` 并重试成功，不影响产品判定。P4 属 `force_majeure`，P5 属外部依赖未到位而 `deferred`。

## Review
- Reviewed by User: 是；预授权无需逐条等待人工确认。
- Change history:
  - v1（2026-12-12 18:09 CST +0800）：建立 D1 PR #578 黑盒验收契约并完成 P1–P5 判定。
