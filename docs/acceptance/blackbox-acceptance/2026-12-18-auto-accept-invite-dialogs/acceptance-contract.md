# Acceptance Contract — 自动接受上座 / 上麦邀请弹窗（PR #596）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-18
- workflow_id: feat-accept-invite-dialogs
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/
- source_contract: 本轮用户 2026-12-18 00:18 CST 决定（经 Orca 协调者 brief 下发）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 机器人作为客人在派对房间收到房主的「上座」邀请弹窗或群主的「上麦」邀请弹窗时，自动点「同意」/「接受」，不再让模态弹窗停留挡住房间页其它事件。
- Why this matters: 弹窗此前不被 EventManager 识别，进入未知页面 `press_back` 兜底，房间事件处理受阻。
- Required completion date/context: 本轮（run52 / feat-fix → feat-accept，2026-12-18 CST）合并、部署并复核。

## Scope
- In scope:
  - 本地证据：新增测试 `tests/test_auto_accept_invite_dialogs.py` 全绿；全量 `uv run pytest` 全绿；基本路径冒烟集合通过；pre-fix 负向对照可区分。
  - PR #596 CI 通过；squash 合并为单一提交；本地 / 远端 / mergeCommit 三处 SHA 一致。
  - herdr 面板部署至 `ushare-play-103`：拉代码、SIGTERM 停旧三件套、`w1:pB` 启动新构建；Appium 健康时不重启。
  - 部署后两次快照（间隔 ≥5 分钟）：远端 HEAD = squash SHA、SharePlay 新 PID、Appium 200/ready、adb 双设备、主日志推进、新增 W/E/Traceback = 0。
  - 新增事件不误点其它弹窗（测试 + 部署后日志观测）。
- Out of scope / Non-goals:
  - **端到端真实弹窗自动同意复现**：需要房间内真人房主/群主在机器人在线时发出邀请，无法自动化；本轮不做，也不为此制造邀请、找真人配合或点掉 Note9 上现存弹窗（用户 2026-12-18 00:18 决定记录为未验证项，上线后由用户手动实测）。
  - 修改产品代码（验收阶段只读；发现缺陷走修复链）。

## Roles
- User: 定义验收范围与例外；已通过协调者下达 yolo 免审批指令与本轮范围决定。
- Acceptance Coordinator / Testing Agent: 本节点（task_8f608a25af6c / dispatch ctx_ba8f4451fa8c）。
- Development Agent: 上游 feat-fix（task_3755723b0706 / dispatch ctx_04c68e7824ae），交付实现报告 `docs/feat/auto-accept-invite-dialogs.md`。
- Isolation note: 本轮为单 worker 节点（用户 brief 明确「只做本任务，不派子代理」），Testing 以只读候选 + 独立执行证据为准；不宣称独立 sub-agent 验证。

## Resources And Preconditions
- Environment: 本地 macOS 工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main）+ feat worktree `/Volumes/Data/orca/workspaces/UShareIPlay/feat-auto-accept-invites`（`feat/auto-accept-invite-dialogs` @ `f96f792`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`（面板 `w1:p9` / `w1:pB` / `w1:p1`）。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 一致）；远端 `adb` 可访问 `emulator-5554` 与 `goldens-galaxy-note9.tail70818.ts.net:5555`。
- Credentials / config: 无需新增凭据；不读取/不打印密钥。
- External systems: GitHub PR #596 / CI；生产 Appium（`http://127.0.0.1:4723/status`）；Soul App 现场（只读，不操作弹窗）。
- Data access: 本地 `git`、pytest；远端只读日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log`；远端 `/tmp` 写本节点只读脚本/输出。
- Safety limits: 不 `kill -9`（仅 SIGTERM）；不重启健康 Appium；不向运行中服务投递命令（本轮不需要）；不制造邀请或点掉用户现场弹窗；不碰 `.commandcode/`、`artifacts/`、`.worktrees/`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-SHA | 被测构建 = PR #596 head `f96f792` | PR head = 远端分支 = worktree HEAD = 实现报告所在提交；base `e32ed2c` | `evidence/candidate-binding.txt` | pending |
| AC-TEST-TARGETED | 新增测试全绿 | `uv run pytest tests/test_auto_accept_invite_dialogs.py -q` → 13 passed | `evidence/pytest-targeted-candidate.txt` | pending |
| AC-TEST-FULL | 全量单测全绿 | `uv run pytest -q` → 3299 passed, exit 0 | `evidence/pytest-full-candidate.txt` | pending |
| AC-NEG | pre-fix 负向对照可区分 | 把新测试跑在 `e32ed2c` 归档上：11 failed / 2 passed | `evidence/prefix-negative-control.txt` | pending |
| AC-SMOKE-TESTS | 冒烟集合覆盖：启动→进房→座位/在座判定→点歌/切歌→公告/notice→正常退出 + 新事件 | 22 文件 pytest → 全过 | `evidence/pytest-smoke-candidate.txt`、`evidence/smoke-files.txt` | pending |
| AC-LINT | 静态/启动自检 | ruff F,E9 干净；compileall exit 0；配置 4 新 key + 2 开关 + 事件注册 + 优先级自检 | `evidence/ruff-compileall.txt`、`evidence/startup-selfcheck.txt` | pending |
| AC-DIFF | 差分为预期最小改动 | 6 文件（config +2 事件 + event_manager + 测试 + 报告）；无 getattr/print/except | `evidence/negative-diff-scan.txt` | pending |
| AC-CI | PR #596 CI 通过 | `gh pr checks 596` → Test pass；PR CLEAN / MERGEABLE | `evidence/pr-ci.txt` | pending |
| AC-REMOTE-PRE | 部署前远端只读健康冒烟 | 部署前快照：Appium 200/ready、adb 双设备、SharePlay 三件套存活 | `evidence/smoke-remote-pre.txt` | pending |
| AC-MERGE | squash 合并为单一提交 | PR #596 `--squash`；`mergeCommit.oid` = `origin/main` = 本地 HEAD；提交数 1 | `docs/patrol/feat-auto-accept-invites-deploy-report.md` | pending |
| AC-DEPLOY | herdr 面板部署 + 两次快照复核 | 远端 HEAD = squash SHA；SharePlay 新 PID；Appium 200/ready；adb 双设备；主日志推进；新增 W/E/TB=0 | `docs/patrol/feat-auto-accept-invites-deploy-report.md`、`evidence/post-deploy-snap*.txt` | pending |
| AC-NOMISCLICK | 新事件不误点其它弹窗 | 单测：上座弹窗只点 `seat_invite_agree`、上麦弹窗只点 `mic_invite_accept`、开关关闭不点、不可点击不点；部署后日志无「已接受…」以外的同意点击异常 | `evidence/pytest-targeted-candidate.txt`、部署后日志 | pending |
| AC-E2E-REAL | 真机邀请弹窗端到端自动同意 | （out of scope，未验证项）需真人房主/群主在机器人在线时发邀请，无法自动化 | 用户上线后手动实测 | deferred（explicit user exception, 2026-12-18 00:18） |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）；本轮无例外事件。

## Review
- Reviewed by User: yolo 免审批（协调者 brief 代述用户 2026-12-18 00:18 范围决定：验收依据 = 单测全绿 + 冒烟通过；端到端不做也不阻塞）
- Approved version/date: v1.0 / 2026-12-18 00:33 CST
- Change history: v1.0 初版。
