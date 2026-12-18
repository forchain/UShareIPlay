# Testing Checklist — run54 命令可靠性修复（PR #597）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run54-command-reliability
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-A1 | AC-A1 | 已是房管同批 `/admin` + `/seat` 不被悬着的资料卡/抽屉卡住 | fix worktree @ `fcfa85b`；main `4431bf1` 作修复前对照；自写探针 `probes/probe_run54_accept.py` | 运行 A1 三探针：①`dismiss_profile_card` 仅 `close_button_1` 可用；②`close_profile_card` 首次失败第二次成功且全程持锁；③`ManageAdmin.manage_admin(enable=True)` 目标已是房管 | 候选全过；修复前全失败；无盲按返回；资料卡/抽屉已收起 | `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt` | 任一候选失败 → FAIL，停合并/部署 | passed |
| TEST-A2 | AC-A2 | 座检退出后收起座位面板，`/recommend` 一次打开设置面板 | 同上；自写探针 | `SeatService.check_user_specific_seat("Tester", 9)`（6 空桌位）后立即 `RoomProfileManager.set_recommendation(True)`（面板展开时 driver 拒绝 open） | `panel.expanded == False`；setting driver 在面板展开时 open 尝试 0 次；result 成功；opened=1、close_calls=1 | 同上 | 任一候选失败 → FAIL | passed |
| TEST-A3 | AC-A3 | `/radio radar` 慢渲染成功、始终不就绪明确 failed | 同上；自写虚拟时钟 finder 探针 | 4 个场景：song/singer 12s 就绪；仅 singer 先就绪 song 12s；均 999s 不就绪；仅 song 999s 不就绪 | 前两场景 `outcome.ok` 且 song/singer 正确、finder.now=12；后两场景 ok=False、错误文案含 `Failed to locate radar song or singer elements`、未读队列、finder.now=15 | 同上 | 任一候选失败 → FAIL | passed |
| TEST-TARGETED | AC-TESTS | PR 新增/修改测试 + 相关既有测试全绿 | fix worktree | `uv run pytest` 指定 5 个修改测试文件 + `test_seat_use_cases.py`、`test_room_profile_manager.py`、`test_recommend_command.py`、`test_seat_off_command.py`、`test_room_admin_use_case.py` | 0 failed，exit 0 | `evidence/pytest-targeted-candidate.txt` | 失败 → FAIL | passed |
| TEST-FULL | AC-FULL | 全量单测无回归 | fix worktree | `uv run pytest -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed |
| TEST-LINT | AC-LINT | ruff F/E9 无新增 | 候选 vs main | 改动 11 文件与全仓分别 `uvx --python 3.13 --isolated ruff check --select F,E9` | 改动文件候选/修复前同为 3 条既有；全仓 162 = 基线 | `evidence/ruff.txt` | 新错误 → FAIL | passed |
| TEST-CI | AC-CI | PR CI 通过 | GitHub PR #597 | `gh pr checks 597` | `Test pass`；MERGEABLE | `evidence/pr-ci.txt` | pending/fail → 等待或停 | passed |
| TEST-MERGE | AC-MERGE | squash 合并单一提交 | GitHub PR #597；gh=forchain | `gh pr merge 597 --squash --delete-branch`；核对 PR / origin/main / 本地 main；等待自动 tag/release | MERGED，三处 SHA 一致，单一提交 | `run54-deploy-report.md` | 不一致 → 记录并停 | passed |
| TEST-DEPLOY | AC-DEPLOY | 部署到远端并两次快照复核 | herdr `ushare-play-103` 面板 | 快照 → `git fetch && merge --ff-only origin/main` → SIGTERM 停旧三件套 → `w1:pB` `bash ./run.sh` → ≥2 次快照（≥5min 间隔） | 新 PID；HEAD=squash SHA；Appium 200/ready；adb 双设备；日志推进；新增 W/E/TB=0；无 `Application stopped`/`toggle_paused` | `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt` | 异常按任务书 §4 处理（adb 不可用即停） | passed |
| TEST-SMOKE | AC-SMOKE | 真机启动冒烟 | 部署后主日志 | 读取启动段与首几分钟日志 | `logger 设置完成`、`Room verified`、`Loaded N timers`；W/E/TB=0 | `run54-deploy-report.md` | 异常 → 记录，必要时回报 | passed |
| TEST-CLEANUP | AC-CLEANUP | 收尾清理与归档 | 本地 Orca / git / gh | 关闭 fix agent；删除 fix worktree；文档提交 push；issue 复查 | agent 退出无残留；worktree 删除；docs 提交只含 4 报告；无 open issue | `run54-cleanup-report.md` | 残留 → 记录 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv run pytest` / `uvx ruff` / `git` / `gh`；远端只用 `herdr --machine ushare-play-103 pane list|read|run`；机器人投递仅允许 `/` 只读低副作用命令（本轮预计不投递）。
- Disallowed observations: 不修改产品代码；不读密钥；不触碰远端遗留物与未跟踪文件。
- External side-effect limits: 不 `kill -9`；不重启健康 Appium；不从本地直接 ssh/scp。
- Retry/remediation limits: 探针/测试失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-009 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-A1 | 2026-12-18 16:07 CST | 16:08 CST | passed | evidence/probe-candidate.txt、evidence/probe-prefix-negative-control.txt | 候选 3/3 通过；修复前 3/3 失败 |
| TEST-A2 | 2026-12-18 16:07 CST | 16:08 CST | passed | evidence/probe-candidate.txt、evidence/probe-prefix-negative-control.txt | 候选 1/1 通过；修复前失败 |
| TEST-A3 | 2026-12-18 16:07 CST | 16:08 CST | passed | evidence/probe-candidate.txt、evidence/probe-prefix-negative-control.txt | 候选 4/4 通过；修复前 4/4 失败 |
| TEST-TARGETED | 2026-12-18 16:13:02 CST | 16:13:44 CST | passed | evidence/pytest-targeted-candidate.txt | 373 passed in 41.95s |
| TEST-FULL | 2026-12-18 16:06 CST | 16:12:41 CST | passed | evidence/pytest-full-candidate.txt | 3311 passed in 292.52s |
| TEST-LINT | 2026-12-18 16:08 CST | 16:09 CST | passed | evidence/ruff.txt | 改动文件 3/162 与基线同，无新增 |
| TEST-CI | 2026-12-18 16:09 CST | 16:09 CST | passed | evidence/pr-ci.txt | Test pass 6m39s |
| TEST-MERGE | 2026-12-18 16:14:14 CST | 16:16:06 CST | passed | evidence/merge-result.txt | MERGED cd8113a；tag v0.347.3 |
| TEST-DEPLOY | 2026-12-18 16:14:43 CST | 16:25:43 CST | passed | evidence/post-deploy-snap1.txt、post-deploy-snap2.txt、post-deploy-snap3.txt | 3 次快照，snap1→snap3 间隔 9m49s |
| TEST-SMOKE | 2026-12-18 16:15:37 CST | 16:25:43 CST | passed | evidence/pytest-smoke-candidate.txt、post-deploy-snap1.txt | 启动标记齐全；W/E/TB=0；239 passed |
| TEST-CLEANUP | 2026-12-18 16:16 CST | 16:17 CST | passed | evidence/cleanup-check.txt、issue-check.txt | fix 终端已关；worktree 已移除；issue=[] |
