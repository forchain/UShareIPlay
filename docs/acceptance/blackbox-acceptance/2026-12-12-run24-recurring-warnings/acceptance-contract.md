# Acceptance Contract — run 24 黑盒验收（PR #579 跨路径回声与两条周期性 WARNING）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-11-19（本地 skill 副本）
- workflow_id: blackbox-2026-12-12-run24-recurring-warnings
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run24-recurring-warnings/
- source_contract: Orca 派发任务「对本次修复的 PR 做黑盒验收（独立 worktree，不合并）」+ PR #579 标题/摘要与验证范围 + `docs/patrol/run24-patrol-report.md` 的公开现场日志
- precondition_report: [precondition-report.md](precondition-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle
- contract_timestamp: 2026-12-12 20:52 CST +0800

## Goal
- User-visible outcome:
  1. 补漏（回溯扫描历史聊天区）刚派发过的历史行，不再被随后的实时观察当成新行重复写进 `chat.log`（P1 对 A、对 B 的跨路径回声消失）。
  2. 实时路径自己派发的同一句文本再说一遍，仍会被记录与派发，不被过度去重。
  3. 进程启动后第一次读歌单时，`play_mode_key` 从 `unknown` 学习到真实模式不再产生 `play_mode_key drift` WARNING；两个已知模式之间的真实漂移仍告警。
  4. 房间信息抽屉未打开、`room_name_in_dialog` 元素本就不在屏上时，读房名的可选探测不再产生 WARNING，但仍请求主界面 `chat_room_title` 回退。
- Why this matters: run24 巡检在当前生产构建（`main@253a862` / #578）实测 `chat.log` 仍有 3 对跨事件重复、24h 内 `room_name_in_dialog` WARNING 15–20 条、`play_mode_key drift` WARNING 10 条；这些是「把正常分支当成异常」与「两条摄入路径各记各的账」造成的周期性 WARNING/重复记录。
- Required completion date/context: 2026-12-12 run24 D1；PR #579 未部署，本轮只做本地黑盒验收，不做生产签收。

## Scope
- In scope:
  - PR #579，分支 `fix/run24-recurring-warnings`，head `7e1d2bee6cde1c7bf28753499cb1b941108b15af`，base `main` `253a8625c1c5fba2885e8a86ce40b084abb799e1`。
  - 独立验收 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run24-accept`，分支 `test/run24-recurring-warnings-acceptance`，已 checkout PR head；与被测分支 worktree `run24-fix` 分离。
  - 自写黑盒探针（`probes/`，pytest），证据只取真实日志文件行、命令输出、git/gh 身份与公开巡检报告。
  - 受影响面与邻近面的公开测试、全量 `uv run pytest -q`、基本功能冒烟。
  - 远端 `herdr --machine ushare-play-103` 只读日志取证（`stat`/`wc`/`grep`/`date`/`git log`），用于记录**修复前生产基线**。
- Out of scope:
  - 实现源码、PR diff、模块私有变量、开发方新增测试内容作为证据或判据。
  - 合并 PR、部署、重启远端、操作 Soul 房间/聊天/座位、创建 Appium 会话、向 `w1:p1`/`w1:pB` 注入文本。
  - P1 的「对 C」：24 分钟旧行在 `BACKFILL_LEDGER_TTL_SECONDS=600` 过期后被补漏再次读入。PR 明确声明本轮不修、留档下一轮；本契约不把它作为通过条件，只作为已知残余记录。
  - P4/P5（旧构建 `wait_for_any_element` ERROR 集群、在线人数 mismatch / `Failed to find singer` INFO）。
- Non-goals: 不修改产品代码；不把修复前生产日志冒充修复后证据；不声称真机 UI 已复现。

## Roles
- User: run24 Orca 派发任务发出者与验收目标批准方。
- Acceptance Coordinator: Orca 协调者，锁定本契约并接收 worker_done。
- Development Agent: PR #579 开发 worker（`run24-fix` worktree，另一会话）；其实现细节不进入本验收的证据链。
- Testing Agent: 本 worker，独立 worktree `run24-accept`。
- Isolation: 派发任务明确「Do only this task, yourself: no subagents or helper workers」，故记 `Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.` 采用 **degraded strict-black-box**：编排层开发/验收角色分离，Testing 输入冻结为 PR 摘要、公开巡检报告与公开接口；不宣称 sub-agent 独立验证。

## Resources And Preconditions
- Environment: 本地 macOS arm64、CPython 3.13.5、`uv 0.12.23`、`pytest 9.0.2`；无本地 adb 设备、无本地 Appium。
- Accounts / permissions: 本地 `gh` 可读 PR 元数据；本地 `git` 可读 origin；`herdr` 可只读远端 `ushare-play-103` 面板。
- Credentials / config: 项目依赖由 `uv` 管理；不读取或修改远端配置；不读取 SQLite 用户数据。
- External systems: GitHub PR #579；远端 `/home/tony/github.com/forchain/logs/` 的只读日志；远端仓库 `main@253a862`（当前部署构建）。
- Data access: 本地日志文件（探针写临时目录）、pytest 输出、git/gh CLI 输出、公开巡检报告、远端只读日志统计。
- Safety limits: 不创建 Appium 会话、不操作真机、不重启/部署、不合并；远端只允许 `w1:p9`/`w1:pC` 的只读脚本，`w1:p1`/`w1:pB` 永不注入。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | P1 对 A/B：补漏后实时回声不重复记录 | 独立探针：补漏派发 2 条历史行后，实时再观察/派发同一批行，chat 日志文件对该两条各只出现 1 次 | `probes/test_run24_p1_cross_path_echo.py`；真实日志文件行计数 | passed |
| AC-002 | P1 不过度去重：实时自身重发仍记录 | 独立探针：同一句实时新行连续派发两次，chat 日志出现 2 次 | 同上 | passed |
| AC-003 | P1 补漏路径仍派发新历史行 | 独立探针：补漏对未记账历史行各记录 1 次（不被回声过滤器误杀） | 同上 | passed |
| AC-004 | P2 `unknown` 初始化不告警 | 独立探针：`recorded=unknown` → `detected=random` 的歌单读取不产生 `play_mode_key drift` WARNING；歌单仍可读 | `probes/test_run24_p2_play_mode_warning.py`；真实日志文件行 | passed |
| AC-005 | P2 已知值真实漂移仍告警 | 独立探针：`recorded=list` → `detected=random` 产生 1 条含 `recorded=list, detected=random` 的 WARNING | 同上 | passed |
| AC-006 | P3 可选抽屉探测静默且可回退 | 独立探针：抽屉关闭（元素不存在）时日志只有 DEBUG、无该元素 WARNING，且后续请求主界面 `tvChatRoomTitle` 回退 | `probes/test_run24_p3_optional_dialog_quiet.py`；真实日志文件行 + stub 记录的回退 locator 请求 | passed |
| AC-007 | P3 非静默探测仍告警（全局静音对照） | 独立探针：同一元素探测 `quiet=False` 超时仍产生 WARNING | 同上 | passed |
| AC-008 | 冒烟与回归：基本功能未受影响 | 全量 `uv run pytest -q` 全绿；受影响 4 个测试文件全绿；座位面板冒烟测试全绿；一条普通聊天经派发缝记录 1 次且不入命令队列 | pytest 摘要 + 探针 | passed |
| AC-009 | 修复前生产基线（用于对照，不作为通过条件） | 远端当前构建 `main@253a862` 只读日志：chat 重复对、两类 WARNING 计数与时间戳 | `precondition-report.md` RES-006 | passed |
| AC-010 | 修复后生产/真机复核 | 部署后新构建日志中两类 WARNING 归零、跨事件重复消失 | 本任务禁止部署；记 `deferred`，不写成 passed | deferred |
| AC-R1 | P1 对 C（TTL 过期远距回读） | PR 明确本轮不修；仅记录已知残余 | 不作为通过条件 | out_of_scope |

## Failure Classification
按 [`references/failures-and-remediation.md`](../../../../../.agents/skills/blackbox-acceptance-gate/references/failures-and-remediation.md) 分类：
- 探针夹具/参数错误：`execution_error`，允许修正后重试一次。
- 无本地真机/禁止部署：`force_majeure` / `external_dependency_gap`，记 `deferred` 或 `skipped_force_majeure`，不得伪造 passed。
- 产品测试失败：`product_failure`，不自行改代码，报告给协调者。

## Cycle Acceptance 条款
Orca 派发任务预授权本次 `/blackbox-acceptance-gate` 黑盒验收，并明确「不要合并 PR、不要部署、不要改实现代码」。因此本契约允许 **local cycle acceptance**：
- AC-001–AC-008 必须全部 passed，方可在本地契约层判 `accepted`。
- AC-009 只作修复前基线对照；AC-010 因未部署保持 `deferred`；AC-R1 为 PR 已声明的已知残余、`out_of_scope`。
- 最终结论必须区分【已证实】（本地日志/探针/测试可复核）、【推断】（基于代码路径与公开日志，但未真机复现）、【未验证】（生产部署后 / 真机 UI）。

## Approval
- Approval event: Orca 协调者 2026-12-12 派发任务正文（含「使用 /blackbox-acceptance-gate」「先写验收契约再黑盒执行」「产物四件套」「判定标准」与「不要合并/部署/改代码」）。
- Approved by: Orca 协调者（代表用户）。
- Locked by: 本 worker 在开始执行前锁定。
- Approved / locked date: 2026-12-12 CST (+0800)。
- Approved version: v1。

## Review
- Reviewed by User: 是；派发任务即预授权，无需逐条等待人工确认。
- Change history:
  - v1（2026-12-12 20:52 CST +0800）：建立 PR #579 本地黑盒验收契约；P1 对 C 记为 out_of_scope，生产复核 deferred。
