# Acceptance Contract — run30 #582 控制台命令优先级与步骤级让出

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run30-blackbox-acceptance-584
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/
- source_contract: PR #584 + `docs/patrol/run30-patrol-report.md` §7 + 巡检 #582 根因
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
- User-visible outcome: 操作员在 `Command> ` 输入 `/skip` 等普通命令后，命令在下一个安全边界入队并优先于批量/定时命令执行；长座位 UI 流程在步骤边界让出，待发公屏消息/话题/公告/房名在 UI 调用前取消，不落库；`!stop` / `!start` 的同步即时性不回退。
- Why this matters: 巡检实测首个 `/skip` 延迟 6m20s（3m54s 入队等待 + 2m26s FIFO 队头阻塞）；应急指令失效会让运营干预长期不可用。
- Required completion date/context: 合并部署前完成离线黑盒验收；真机 24h 时序由下游部署任务复核。

## Scope
- In scope:
  - 层 A：事件批次在控制台输入到达时于事件边界让出并路由输入。
  - 层 B：`console` / `agent_spool` 来源优先；非 operator 命令在 operator 输入已到达时让回队列；同来源 FIFO 不变。
  - 层 C：座位重扫、找房主座位、陪座、指定座位检查在步骤边界中止并释放 UI 锁；半份扫描不进入 ledger。
  - 待发动作取消：`send_message` 与 `_flush_row` 在碰 UI 前 deferred/skipped，不落库、不清草稿、不播报。
  - 不丢不重；`!stop` / `!start` 不回归。
  - 受影响面回归（全量 pytest + 8 文件冒烟）与差分负面扫描。
- Out of scope:
  - 真机 24h 生产效果（需部署后观察，记 deferred）。
  - P1/P2/P3/run24/#576/#577/O8/N3（巡检已判定不修或另开 issue）。
  - 合并、部署、修改远端文件。
- Non-goals:
  - 不把开发者的回归测试当作独立验收证据；修复项由自写探针取证。
  - 不为让 AC 通过而修改 `src/`。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（本 dispatch）。
- Development Agent: run30 修复 worker（分支 `fix/run30-console-command-priority`，HEAD `a8e88f0`）。
- Testing Agent: 本验收 worker（独立 worktree，PR head 检出）。

## Resources And Preconditions
- Environment: macOS；worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run30-fix`，HEAD `a8e88f0`（PR #584 head）；pre-fix 对照源码 `/Volumes/Data/github.com/forchain/UShareIPlay` @ `149e1f4`（`origin/main`）。
- Accounts / permissions: 本机只读；不 attach/ssh/focus 远端；不注入远端控制台命令。
- Credentials / config: `.venv`（Python 3.13.5、pytest 9.0.2）；`uv 0.12.23`；`config.yaml` 可读。
- External systems: GitHub PR #584；离线探针不需要 Appium 真机。
- Data access: 只用生产模块的公开对象与运行时接缝做内存探针。
- Safety limits: 不合并、不部署、不改 `src/`、不 force push。
- Precheck Status: passed（离线范围；真机项 deferred）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-A1 | 控制台输入在事件批次中途到达时，批次在下一个事件边界让出并路由输入 | 探针：事件 1 中置入 `/skip`；`executed==["chat_messages"]`、`input_pending=False`、队列含 `/skip` | probe-output-fixed.txt `PASS|AC-A1` | passed |
| AC-A2 | 输入搬运只路由不执行、不丢不重 | 探针：route=1、再次 route=0、队列 `/skip`、公屏文本 1 条 | `PASS|AC-A2` | passed |
| AC-A3 | operator 来源优先、同来源 FIFO | 探针：跨来源顺序 `/skip,/info,:timer batch,:screen reply`；同来源 `/skip-one,/skip-two,:timer batch` | `PASS|AC-A3` | passed |
| AC-A4 | 非 operator 命令在 operator 输入到达时让回队列且不丢；operator 命令不被挡回 | 探针：defer=(0,0)、队列仍为 1；pending 清除后 (1,1)；console 命令 (1,1) | `PASS|AC-A4` | passed |
| AC-A5 | 长座位重扫在步骤边界中止、半份扫描不 apply、面板收起 | 探针：取锁前 pending 直接返回且不展开；扫描中 pending → `apply_calls=0`、`collapsed>=1`、滚动复位 | `PASS|AC-A5` | passed |
| AC-A6 | `send_message` 在 UI 调用前让位 | 探针：返回 `deferred`；`switch_to_app` / `is_interrupted` / `wait_for_element_clickable` 均 0 次 | `PASS|AC-A6` | passed |
| AC-A7 | 房名待写在 pending 时 skipped，不碰 UI、草稿保留 | 探针：`{'skipped': True, 'reason': 'operator_pending'}`；`draft_kept='晚安'`；drawer driver 未触碰 | `PASS|AC-A7` | passed |
| AC-A8 | `!stop` 同步即时、暂停压过普通让出 | 探针：同步 paused=True、暂停时 drain 不消费、`drain_meta_only` 只消费 `!stop` 保留 `/skip`、暂停先于输入检查 | `PASS|AC-A8` | passed |
| AC-R1 | 让出不得被调用方当失败渲染/上报 | 风险探针：`:seat` / `:seat 3` 的 deferred 经 `DispatchCommand` 渲染；建房后 `find_owner_seat` 的消费 | 实测渲染 `Failed to apply for seat, because deferred: ...`；建房后 WARNING `Failed to seat owner: deferred: ...` | **failed** |
| AC-R2 | 普通公屏发言只能延迟、不能丢 | 风险探针：pending 时 `MessageDispatch.send_screen_message` 的结果与重试；同批普通发言发送时的判据；命令执行期间 pending 是否持续 | 实测 deferred 且无重试存储、未被记为已发；同批 `hello1` 发送时 pending=True；`/skip` 命令期间始终留在 input_queue | **failed** |
| AC-REPRO | 修复前同口径复现原症状 | 同一探针跑 pre-fix `149e1f4`：`executed` 两个事件、输入仍滞留、队列空（REPRO）；A3/A4/A6 FAIL | probe-output-prefix.txt | passed（负向对照成立） |
| AC-REG1 | 全量 pytest | `3237 passed`，0 failed，287.35s | evidence/pytest-full.txt | passed |
| AC-REG2 | 8 文件冒烟 | `112 passed`（进出房、座位、命令、播放、歌单、配置） | evidence/pytest-smoke-surfaces.txt | passed |
| AC-DIFF | 差分负面扫描 | 仅 7 个 src + 5 个 tests 文件；新增日志均为行为触发；无 print/pdb、无双轨/降级/新开关、无术语误用 | evidence/negative-diff-scan.txt | passed |
| AC-CI | PR CI | `Test` = SUCCESS，mergeState = CLEAN | PR #584 | passed |
| AC-PROD | 部署后真机 24h：`/skip` 入队 < 秒级、长流程 abort、待发动作不落库 | 部署后日志与 chat.log 同口径统计 | 部署任务复核 | deferred |

## Failure Classification
按 `references/failures-and-remediation.md`：
- 离线可复现失败：`product_defect`，记录后交回协调者，不改生产代码。**本轮 R1/R2 属于此类，已判 failed。**
- 真机/部署日志依赖：`deferred_environment`，明确复核责任方与阈值。
- 探针自身错误：`test_defect`，修正探针后重跑。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-13 22:53 CST
- Change history:
  - v1.0（2026-12-13）：按巡检 §7.5.7 与 PR #584 建立 A/B/C 三层 + 待发取消 + 不丢不重 + 回归/冒烟/负面/CI AC。
