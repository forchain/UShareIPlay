# Acceptance Contract — run54 命令可靠性修复（PR #597）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-18
- workflow_id: run54-command-reliability
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/
- source_contract: 用户任务书（Orca brief，run54-accept / task_62d146430ef5）+ 巡检报告 §7.2「复现与验证方式」
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 巡检 run54 发现的 3 项命令/UI 时序缺陷修复后在公开端口与部署后真机日志上验证通过：①已是房管账号同批 `/admin` + `/seat` 不再被悬着的资料卡/抽屉卡住且不盲按返回；②座检展开的座位面板自动收起，同批 `/recommend` 一次打开派对设置面板；③`/radio radar` 在雷达页慢渲染时仍成功、始终不渲染时明确 failed 且不误报 started。
- Why this matters: 这三项在 run54 24h 日志里造成用户可见的命令失败（12:18/12:58、11:30、15:00）。
- Required completion date/context: run54（2026-12-18 CST）验收 → squash 合并 → herdr 面板部署 → 两次部署后快照 → 收尾归档。

## Scope
- In scope:
  - 独立黑盒探针（本节点自写，不复用 run54-fix 新增测试）：A1/A2/A3 在候选（PR head）通过、在修复前（main `4431bf1`）失败。
  - PR #597 新增/修改测试 + 相关既有测试 + 全量 `uv run pytest -q`（失败数 0）；`ruff check --select F,E9` 无新增。
  - PR CI 通过；`gh pr merge 597 --squash --delete-branch` 为单一 squash 提交；验证 PR/mergeCommit/origin/main/本地 main 一致；确认自动 tag/release。
  - herdr `ushare-play-103` 面板部署：拉代码 → SIGTERM 停旧三件套 → `w1:pB` 启动新服务；Appium 健康不重启。
  - 部署后 ≥2 次快照（间隔 ≥5 分钟）：新 PID、HEAD = squash SHA、Appium 200 + ready、adb 两台 device、主日志推进、部署后新增日志 W/E/Traceback = 0、无 `Application stopped`、无 `toggle_paused`。
  - 真机冒烟：启动日志含 `logger 设置完成`、`Room verified`、`Loaded N timers`；主日志前几分钟 W/E/TB = 0。
  - 4 份报告归档 + docs 单提交；issue 复查；关闭 fix agent + 删除 fix worktree。
- Out of scope / Non-goals:
  - 修改产品代码（验收节点只读；仅写 docs/acceptance 与本轮报告）。
  - 清理远端遗留物（`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat、`appium.sh` 修改、`?? 200/260/300`）。
  - 向机器人投递改变房间/权限/定时状态的命令；不使用 `:` 前缀。
  - 端到端真人房管/预约座位的现场重放（依赖真实用户进入房间；以独立探针 + 端口/用例级证据 + 部署后日志冒烟替代，明确标注未直接真机复现）。

## Roles
- User: 通过任务书授予验收契约、合并与部署授权（yolo 模式免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run54-accept，task_62d146430ef5 / dispatch ctx_1544c44a5148）。
- Development Agent: 上游 run54-fix（dispatch ctx_81afa7389aa5），交付 PR #597（3 提交 `28edd77`/`116e333`/`fcfa85b`）。
- Isolation note: 单 worker 节点（任务书要求不派子代理）；以本节点自写探针 + 独立运行候选/修复前对照 + 部署后只读快照为准，不宣称独立 Testing 子代理。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `4431bf1`）；fix worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run54-fix`（`fix/run54-command-reliability` @ `fcfa85b`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`（面板 `w1:p9`/`w1:pB`/`w1:p1`/`w1:pA`）。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据。
- External systems: GitHub PR #597 / CI；远端 Appium（`http://127.0.0.1:4723/status`）；Soul App 现场（只读）。
- Data access: 本地 git/pytest；远端只读日志与 `/tmp` 脚本。
- Safety limits: 不 `kill -9`（仅 SIGTERM）；不重启健康 Appium；不向机器人发改变状态命令；不碰 `.commandcode/` 与远端遗留物。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-A1 | 已是房管同批 `/admin` + `/seat` | 独立探针 3 项：页面内 `close_button_1` 兜底收起资料卡返回 True、`close_profile_card` 持锁重试一次、`AlreadyRoomAdmin` 后资料卡/抽屉均收起且无 back；候选通过 / 修复前失败 | `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt` | pending |
| AC-A2 | 座检后立刻 `/recommend` | 独立探针：座检退出后 `panel.expanded == False`；随后 `set_recommendation(True)` 在面板未展开时一次打开并返回成功；候选通过 / 修复前失败 | 同上 | pending |
| AC-A3 | `/radio radar`（含慢渲染） | 独立探针 4 项：12s 慢渲染合并等待成功、仅 singer 先出现仍成功、始终不渲染明确 failed 且不读队列、缺一节点 failed；候选通过 / 修复前失败 | 同上 | pending |
| AC-TESTS | PR 新增/修改测试 + 相关既有测试全绿 | `uv run pytest` 指定文件 → 全 passed，exit 0 | `evidence/pytest-targeted-candidate.txt` | pending |
| AC-FULL | 全量单测 | `uv run pytest -q` → 0 failed，附 passed 条数与耗时 | `evidence/pytest-full-candidate.txt` | pending |
| AC-LINT | 静态检查无新增 | 改动文件 `ruff check --select F,E9` 与修复前同为 3 条既有；全仓 162 = 基线 | `evidence/ruff.txt` | pending |
| AC-CI | PR #597 CI 通过 | `gh pr checks 597` → Test pass；MERGEABLE | `evidence/pr-ci.txt` | pending |
| AC-MERGE | squash 合并为单一提交 | `gh pr view 597` = MERGED，mergeCommit = `origin/main`；自动 tag/release 结果 | `run54-deploy-report.md` | pending |
| AC-DEPLOY | herdr 面板部署 + 两次快照 | 新三件套 PID；HEAD = squash SHA；Appium 200/ready；adb 双设备；主日志推进；部署后 W/E/TB = 0；无 `Application stopped`/`toggle_paused` | `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt` | pending |
| AC-SMOKE | 真机启动冒烟 | 启动日志 `logger 设置完成`、`Room verified`、`Loaded N timers`；前后几分钟 W/E/TB = 0 | `run54-deploy-report.md` | pending |
| AC-CLEANUP | 收尾清理 | fix agent 关闭；worktree `run54-fix` 删除；issue 复查结果 | `run54-cleanup-report.md` | pending |
| AC-REAL-E2E | 真人现场重放 12:18/11:30/15:00 序列 | 需要真人账号进入房间；本节点以独立探针 + 部署后日志观察替代（未直接真机复现，标注 PARTIAL） | `run54-deploy-report.md` | partial |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。本轮无例外事件；若任何 A1–A3 探针候选失败，按 FAIL 停合并/部署。

## Review
- Reviewed by User: 任务书授权（yolo 免审批；验收通过即可合并部署）
- Approved version/date: v1.0 / 2026-12-18 16:10 CST
- Change history: v1.0 初版。
