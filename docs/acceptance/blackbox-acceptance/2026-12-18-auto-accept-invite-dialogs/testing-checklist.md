# Testing Checklist — 自动接受上座 / 上麦邀请弹窗（PR #596）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: feat-accept-invite-dialogs
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-18 00:33 CST

## Execution Items

| # | Checklist ID | AC | Purpose | Setup | Public Actions | Expected Observable Result | Evidence | Human Verification Path | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | TEST-SHA | AC-SHA | 确认被测构建 | feat worktree `/Volumes/Data/orca/workspaces/UShareIPlay/feat-auto-accept-invites` | `gh pr view 596`、`git ls-remote`、`rev-parse HEAD`、`git diff --stat` | PR head = remote 分支 = worktree HEAD = `f96f792`；base `e32ed2c`；6 文件 / 415 行新增 | evidence/candidate-binding.txt | 对照文件内命令输出逐行核验 | stop，回报协调者 | passed |
| 2 | TEST-TARGETED | AC-TEST-TARGETED | 新功能单测全绿 | feat worktree | `uv run pytest tests/test_auto_accept_invite_dialogs.py -q` | 13 passed，exit 0 | evidence/pytest-targeted-candidate.txt | 重跑同命令 | 任一失败 → system_defect | passed |
| 3 | TEST-FULL | AC-TEST-FULL | 全量回归 | feat worktree | `uv run pytest -q` | 全量 passed，0 failed，exit 0 | evidence/pytest-full-candidate.txt | 阅读末尾 summary 与 EXIT | 失败 → system_defect | passed |
| 4 | TEST-NEG | AC-NEG | pre-fix 负向对照（测试判别力） | `/tmp/feat_accept_prefix` = `git archive e32ed2c` + 新测试文件 | 用同 venv 对新测试在 prefix 上跑 pytest | prefix：11 failed / 2 passed（2 个 passed 为开关关闭不点，pre-fix 本就什么都不点） | evidence/prefix-negative-control.txt | 对照 candidate 13 passed | 若 prefix 全过则说明测试无判别力 | passed |
| 5 | TEST-SMOKE-TESTS | AC-SMOKE-TESTS | 基本路径冒烟：服务启动 → 进房 → 座位/在座判定 → 点歌/切歌 → 公告/notice → 正常退出 + 新事件 + 事件路由 | feat worktree | 22 个既有测试文件（列表见 `smoke-files.txt`）+ 新测试，`uv run pytest ... -q` | 全部 passed，exit 0 | evidence/pytest-smoke-candidate.txt、evidence/smoke-files.txt | 同上 | 任一失败即记录并阻断 | passed |
| 6 | TEST-NOMISCLICK | AC-NOMISCLICK | 新事件不误点其它弹窗 | feat worktree 单测；部署后日志 | 新测试：上座弹窗只点 `seat_invite_agree`、上麦只点 `mic_invite_accept`、两弹窗互不串门、开关关闭不点、按钮不可点击不点；部署后检查日志中「已接受…」与其它弹窗点击 | 单测 13 passed；部署后日志无异常同意点击 | evidence/pytest-targeted-candidate.txt、部署后日志快照 | 对照测试名与日志片段 | 出现误点 → hard_fail | passed |
| 7 | TEST-LINT | AC-LINT | 静态 + 启动自检 | feat worktree | ruff `F,E9` 四文件；`compileall -q src`；导入与配置自检（4 新 key、2 开关、事件注册、优先级） | ruff All checks passed；compileall 0；IMPORT_OK，4 key/2 开关/优先级 True | evidence/ruff-compileall.txt、evidence/startup-selfcheck.txt | 同上 | 失败即阻断 | passed |
| 8 | TEST-DIFF | AC-DIFF | 差分负面扫描 | 本地 git | `git diff --name-status` + src 新增行扫描 getattr/print/except/pass/TODO | 仅 6 文件；无 getattr/print/except/TODO | evidence/negative-diff-scan.txt | 同上 | 出现无关改动即阻断 | passed |
| 9 | TEST-CI | AC-CI | PR CI | 本地 gh | `gh pr checks 596`、`gh pr view 596 --json mergeStateStatus` | Test pass 5m38s；CLEAN / MERGEABLE | evidence/pr-ci.txt | 同上 | 未通过不得合并 | passed |
| 10 | TEST-REMOTE-PRE | AC-REMOTE-PRE | 部署前远端只读健康冒烟 | herdr `w1:p9` 上传只读快照脚本 | `/tmp/feat_pre_snap.sh` → `/tmp/feat_pre_snap.out` | HEAD `e32ed2c`；三件套 `2904351/2904371/2904374`；Appium 200/ready；adb 双设备；日志 size 47774 | evidence/smoke-remote-pre.txt | 对照快照输出 | 异常即停并记录 | passed |
| 11 | TEST-MERGE | AC-MERGE | squash 合并 | 本地 git + gh（账号 forchain） | `gh pr merge 596 --squash`（不删分支）；`gh pr view 596 --json mergeCommit`；`git fetch origin`；`git pull --ff-only origin main` | squash SHA = `mergeCommit.oid` = `origin/main` = 本地 HEAD；PR 提交数 1 | docs/patrol/feat-auto-accept-invites-deploy-report.md | 三处 SHA 逐字对比 | 不一致即停 | passed |
| 12 | TEST-DEPLOY | AC-DEPLOY | 远端部署 + 部署后两次快照（间隔 ≥5 分钟） | herdr `w1:p9` 拉代码 + 停旧；`w1:pB` 启新；`w1:p1` 仅 Appium 异常时 | `/tmp/feat_deploy_pull.sh` → `feat_deploy_stop.sh` → `w1:pB` `bash ./run.sh`；快照 1、2 | 远端 HEAD = squash SHA；SharePlay 新 PID；Appium 200/ready；adb 双设备；主日志 mtime/size 推进；新增 W/E/TB=0；部署前并发闸门复查 | evidence/post-deploy-snap1.txt、evidence/post-deploy-snap2.txt；docs/patrol/feat-auto-accept-invites-deploy-report.md | 同快照命令重跑一次 | 不通过则记录 `hard_fail` 并上报 | passed |
| 13 | TEST-E2E | AC-E2E-REAL | 真机邀请弹窗端到端自动同意 | — | （不做）需真人房主/群主在机器人在线时发邀请，无法自动化；不制造邀请、不碰 Note9 现存弹窗 | 记为未验证项；上线后由用户手动实测 | 本清单 + 报告 | — | 不阻塞本轮（用户 2026-12-18 00:18 决定） | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv run pytest`、`git`、`gh`；远端 `herdr --machine ushare-play-103 pane run/read` 在 `w1:p9`/`w1:pB`/`w1:p1` 写入只读脚本/输出到 `/tmp/feat_*`，停旧仅 `kill -TERM`。
- Disallowed observations: 不向运行中服务投递命令（`:`/`/` 前缀均不需要）；不 `kill -9`；不重启健康的 Appium；不制造邀请、不点 Note9 现存弹窗；不改产品代码。
- External side-effect limits: 合并/推送主工作区 `main`；部署替换生产 SharePlay 进程；归档提交仅含 `docs/` 指定路径，不含 `.commandcode/`、`artifacts/`。
- Retry/remediation limits: 测试失败不重试掩盖；部署快照命令失败可只读重跑一次。
- Prerequisite dependencies: AC-SHA、AC-CI 通过后方可合并；合并后方可部署；并发闸门（run51 fix/accept 不 live、生产健康）通过后方可部署。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-SHA | 00:28 | 00:28 | passed | evidence/candidate-binding.txt |  |
| TEST-TARGETED | 00:24 | 00:24 | passed | evidence/pytest-targeted-candidate.txt |  |
| TEST-FULL | 00:26 | 00:31 | passed | evidence/pytest-full-candidate.txt |  |
| TEST-NEG | 00:29 | 00:30 | passed | evidence/prefix-negative-control.txt |  |
| TEST-SMOKE-TESTS | 00:32 | 00:32 | passed | evidence/pytest-smoke-candidate.txt |  |
| TEST-NOMISCLICK | 00:24 | 00:40 | passed | evidence/pytest-targeted-candidate.txt |  |
| TEST-LINT | 00:32 | 00:32 | passed | evidence/ruff-compileall.txt / startup-selfcheck.txt |  |
| TEST-DIFF | 00:32 | 00:32 | passed | evidence/negative-diff-scan.txt |  |
| TEST-CI | 00:35 | 00:35 | passed | evidence/pr-ci.txt |  |
| TEST-REMOTE-PRE | 00:27 | 00:27 | passed | evidence/smoke-remote-pre.txt |  |
| TEST-MERGE | 00:33 | 00:33 | passed | docs/patrol/feat-auto-accept-invites-deploy-report.md |  |
| TEST-DEPLOY | 00:34 | 00:40 | passed | evidence/post-deploy-snap1.txt / post-deploy-snap2.txt |  |
| TEST-E2E | — | — | deferred | — | 真人配合，未做 |

## Sign-off
- Checklist locked at: 2026-12-18 00:33 CST
- Executed by: feat-accept worker（task_8f608a25af6c / ctx_ba8f4451fa8c，yolo 免审批）
- Ended at: 2026-12-18 00:40:14 CST
- Overall: 12 passed / 0 failed / 1 deferred（AC-E2E-REAL，用户明确排除的未验证项）/ 13 total
