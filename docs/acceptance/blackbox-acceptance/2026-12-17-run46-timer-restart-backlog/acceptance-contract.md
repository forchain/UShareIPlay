# Acceptance Contract — run46 Timer 管理器重启积压补发风暴（PR #594）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run46-blackbox-acceptance-timer-restart
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-17-run46-timer-restart-backlog/
- source_contract: PR #594（`fix/timer-restart-backlog-cascade` @ `4c1f216`）+ `docs/patrol/run46-patrol-report.md` §7.1 + `docs/patrol/run46-fix-report.md` + `/tmp/orca-run46/fix-handoff.md`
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
- User-visible outcome: 用户 `/timer stop`（进程内定时器管理器停止）后再次发 `timer` 命令重启时，停止期间已过期的重复定时器不再一次性全部补发入队，而是像首次启动/暂停恢复一样重排到下一个未来每日触发时刻；未过期的重复定时器、首次启动加载、暂停恢复、一次性（`repeat=False`）定时器语义不变。
- Why this matters: 生产 12-16 23:26:02–23:26:10 有 18 个过期重复定时器在 stop→start 后一次性触发，11 次 `Playback started` 占满命令队列至 23:34，叠加单人自动重启派对导致房间关闭 505s、32 秒 UI 锁持有与 1 条新增 Traceback。
- Required completion date/context: 合并部署前完成离线黑盒验收并给出独立裁决；部署后运行态复核由部署节点按 AC-PROD 补验。

## Scope
- In scope:
  - 候选构建 = PR #594 head `4c1f216fb55f7ef22b65bf606a76232c153154f6`；base `origin/main` = `b0458ed8e59e68303c9e6143b1925f5ea35b39d9`。
  - AC-REPRO：pre-fix 基线（`b0458ed`）同口径复现原症状（`start → stop → 时钟越过触发时刻 → start` 后过期重复定时器立即入队）。
  - AC-FIX-1 / AC-FIX-2：候选构建上单定时器与多定时器积压均被跳过并入仓储重排到未来。
  - AC-REG-1…5：未过期重复仍触发、首次启动加载过期持久化重复仍重排、`pause/resume` 不变、重启后过期一次性仍触发并删除（沿用既有语义）、运行中重复 `start` 无重复循环。
  - 候选全量 pytest、timer 相关回归与基本功能路径冒烟（启动/进房/座位/点歌切歌/公告 notice/退出相关既有测试）、ruff/compileall、启动自检、差分负面扫描、PR CI、远端部署前只读健康冒烟。
- Out of scope:
  - 合并、部署、关 issue、修改远端文件、重启服务（验收阶段）；远端仅只读快照。
  - 真机重启路径下 `/timer stop` → 长间隔 → `timer` 的真实房间复核（部署后由部署节点按 AC-PROD 观察）。
  - 不在验收中修改产品代码；发现问题只写报告。
- Non-goals:
  - 不以开发者单测代替独立探针证据（开发者单测只作回归面）。
  - 不改变一次性定时器语义、不引入新配置或兼容层。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（本 dispatch）。
- Development Agent: run46-fix worker（worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run46-fix`，分支 `fix/timer-restart-backlog-cascade`，HEAD `4c1f216`）；已结束，本轮不再启动。
- Testing Agent: 本验收 worker（主工作区，独立写验收产物与探针，只读产品代码）。
- Isolation: dispatch 禁止子代理 → 单 worker degraded isolation（与 run30/run32/run35/run36/run37 相同）；候选源码以只读临时检出（`git archive 4c1f216` → `/tmp/run46_accept_work/candidate`）运行，pre-fix 负向对照 `git archive b0458ed` → `/tmp/run46_accept_work/prefix`；判据取自 PR 公开描述、run46 巡检/修复报告；判别力由 pre-fix 负向对照保证。

## Resources And Preconditions
- Environment: macOS 本机；候选源码 `/tmp/run46_accept_work/candidate`（`git archive 4c1f216`）；pre-fix 负向对照 `/tmp/run46_accept_work/prefix`（`git archive b0458ed`）；解释器 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3）。
- Accounts / permissions: 本机只读；远端仅经 `herdr --machine ushare-play-103 pane list/run/read` 只读快照（`w1:p9`）；不 ssh、不 scp、不 attach、不 `pane focus`、不改远端文件、不重启。
- Credentials / config: 候选复用仓库 `.venv`；`config.yaml` 只读（仅加载自检）。
- External systems: GitHub PR #594（`gh pr view/checks`）；远端 `ushare-play-103` 服务面板（只读健康冒烟）。
- Data access: 仅公开接缝（`TimerUseCases` 公共方法 start/stop/pause/resume/create_timer/get_timer、`InMemoryTimerRepository`、`RecordingTimerMessageSink`、服务日志、PR CI）。
- Safety limits: 验收阶段不合并、不部署、不改 `src/`、不 force push、不向真实房间发消息、远端只读。
- Precheck Status: passed（离线验收范围；部署后 AC-PROD 项 deferred）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-SHA | 被测构建就是 PR #594 候选提交 | PR head / branch remote / worktree / archive 四处一致 = `4c1f216`；base = `b0458ed` | evidence/candidate-binding.txt | passed |
| AC-REPRO | pre-fix 同口径复现原症状（探针判别力） | prefix `b0458ed`：R1 触发过期 repeat 消息、R3 三个积压全部入队（5/7 pass，2 fail） | evidence/probe-prefix.txt | passed |
| AC-FIX-1 | 候选：stop→start 跳过单个过期 repeat 定时器 | R1：`messages=[]`，内存与仓储 `next_trigger` 均 > now（次日 13:00） | evidence/probe-candidate.txt | passed |
| AC-FIX-2 | 候选：多定时器积压全部跳过并重排 | R3：3 个过期 repeat 均不入队，内存/仓储 next_trigger 均在未来 | evidence/probe-candidate.txt | passed |
| AC-REG-1 | 未过期 repeat 重启后仍按时触发 | R2：12:30 重启不触发；13:30 触发 1 次并重排次日 13:00 | evidence/probe-candidate.txt | passed |
| AC-REG-2 | 首次启动加载过期持久化 repeat 仍重排 | R4：`_load_timers` 路径 `messages=[]`、next_trigger 未来 | evidence/probe-candidate.txt | passed |
| AC-REG-3 | `pause/resume` 跳过过期 repeat 语义不变 | R5：`resume()` 后 `messages=[]`、next_trigger 未来、`is_paused=False` | evidence/probe-candidate.txt | passed |
| AC-REG-4 | 重启后过期一次性定时器仍触发并删除（既有语义不变） | R6：`messages=[{'content': ':say 时间到', ...}]`，内存/仓储均已删除；prefix/candidate 一致 | evidence/probe-candidate.txt / probe-prefix.txt | passed |
| AC-REG-5 | 运行中重复 `start` 为空操作、无重复循环 | R7：仅 1 条消息；日志 `Timer manager is already running` | evidence/probe-candidate.txt | passed |
| AC-REG6 | 候选全量 pytest | 全量 passed、0 failed、exit 0 | evidence/pytest-full-candidate.txt | passed |
| AC-REG7 | timer 相关回归 + 启动自检 | 9 个 timer 相关文件 + 可观测性冒烟 50 passed；导入 + 配置加载 exit 0 | evidence/pytest-related-candidate.txt / startup-selfcheck.txt | passed |
| AC-SMOKE | 基本功能路径冒烟（启动→进房→座位→点歌/切歌→notice→退出）+ 远端只读健康 | 相关既有测试 345 passed；远端快照：SharePlay 三件套在跑、Appium 200/ready、adb 双设备、日志推进 | evidence/pytest-smoke-candidate.txt / smoke-remote.txt | passed |
| AC-LINT | 仓库既有 ruff 静态检查 + compileall | 改动文件 ruff `--select F,E9`：仅既有 F841（`enabled_timers`，prefix 同位置同样存在）；compileall exit 0 | evidence/ruff-compileall.txt | passed |
| AC-DIFF | 差分负面扫描 | 仅 `use_cases.py` +1 行、`test_timer_pause.py` +83 行、`docs/patrol/run46-fix-report.md` +72 行；新增 src 行无日志/兼容层/getattr/print | evidence/negative-diff-scan.txt | passed |
| AC-CI | PR #594 CI | `Test` SUCCESS（4m51s）；mergeState CLEAN / MERGEABLE | evidence/pr-ci.txt | passed |
| AC-PROD | 部署后运行态复核（HEAD= squash SHA、新 PID、Appium 200/ready、adb 双设备、日志推进、新增 W/E/TB=0，两快照间隔 ≥5 分钟） | 需合并 + herdr 面板部署；验收阶段禁止部署 | 下游部署阶段报告 | deferred |

## Failure Classification
按 `references/failures-and-remediation.md`：
- 离线可复现失败：`system_defect`，记录最小复现与最小修正建议后交回协调者，不改生产代码。
- 部署依赖：`external_dependency_gap` → deferred，明确补验路径。
- 探针自身错误：修正探针后重跑一次。
- 已知残余局限：过期一次性定时器重启仍立即触发（沿用 `_load_timers`/`resume` 既有语义，本轮明确不变）；`_skip_expired_repeat_timers()` 对 `target_time` 解析失败（`ValueError`）的条目跳过不改期（既有代码路径，未改）；真机部署后 Timer 重启路径未在真实房间触发（由部署后观察补足）。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-17 00:47 CST（run46 验收，head `4c1f216`）
- Change history:
  - v1.0（2026-12-17 00:47 CST）：初始契约，16 条 AC（AC-PROD deferred，部署后由部署阶段复核）。
