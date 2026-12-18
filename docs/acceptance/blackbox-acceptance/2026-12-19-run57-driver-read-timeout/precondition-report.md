# Precondition Check Report — run57 driver 读超时与 driver.reinit 上下文/退避（PR #598）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run57-driver-read-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run57-driver-read-timeout/acceptance-contract.md
- check_timestamp: 2026-12-19 05:58–06:05 CST

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 10
- Passed: 10
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Local toolchain | uv / pytest 在 fix worktree 可运行 | `uv run python -c "import selenium, appium, urllib3"`；`uv run pytest`（探针/定向） | selenium 4.15.2 / urllib3 2.0.7；探针候选 8 passed in 0.90s；定向 36 passed in 0.74s | passed | None |
| RES-002 | Git / PR | PR #598 OPEN，head 与远端分支/worktree 一致 | `gh pr view 598`；`git ls-remote`；worktree `rev-parse HEAD` | 三处均 `4055b283af3df6bc75641e66eba6b619d27c5688`；base `main`；worktree 仅 untracked `docs/patrol/run57-fix-report.md`；`evidence/pr-ci.txt` | passed | None |
| RES-003 | GitHub account | `gh` 活跃账号 = origin 用户 `forchain` | `gh auth status` | active `forchain`（另一账号 `OutlierChainer` 非活跃）；origin = `https://github.com/forchain/UShareIPlay` | passed | None |
| RES-004 | CI | PR #598 `Test` 检查 | `gh pr checks 598`；`gh pr view 598 --json mergeStateStatus` | `Test pass 5m27s`（run 50396543405）；MERGEABLE / CLEAN；`evidence/pr-ci.txt` | passed | None |
| RES-005 | Remote access | herdr machine `ushare-play-103` 面板可读 | `herdr --machine ushare-play-103 pane list` | `w1:p1`(Appium `./appium.sh`)、`w1:pB`(SharePlay `bash ./run.sh`, focused)、`w1:pA`(shell)、`w1:p9`/`w1:p5`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1` 可见（10 面板与预期一致） | passed | None |
| RES-006 | Production service | SharePlay 三件套 + Appium + adb 健康 | `w1:pA` 只读脚本 `/tmp/run57acc_pre_snap.sh` → `/tmp/run57acc_pre_snap.out`（2026-12-19 06:00:40 CST） | HEAD `cd8113a5`；SharePlay PIDs `3149078/3149106/3149110`；Appium PIDs `2880692/2880695`；Appium HTTP 200 `ready:true` v2.13.1；adb `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device`；主日志 3973 行 / 359963 B；W=31 E=3 TB=1；events 65894 行（reinit 3/3/0，recovery.reinitialized=3，failed/retry_failed=0，request_timeout=0）；`status.json` `timers_running:false`、`party_id_current/target=FM15321640`；`room_state.json={"expected_party_id": null}`；`evidence/pre-deploy-snap.txt` | passed | None |
| RES-007 | Issue tracker | open issue / `ready-for-agent` 查询可用 | `gh issue list --repo forchain/UShareIPlay --state open --limit 50`；`--assignee forchain --state open --label ready-for-agent` | 两个查询均空（总数 0） | passed | None |
| RES-008 | Local repo | 主工作区 main 基线可跑探针（修复前对照） | `uv run python -m pytest ... probe_run57_accept.py` | 8 failed in 0.32s（修复前全部不通过）；`RemoteConnection.get_timeout() = None`；`APPIUM_HTTP_TIMEOUT_SECONDS` 不存在；`config.yaml appium keys=['host','port']`；`evidence/probe-baseline-negative-control.txt`、`evidence/connection-binding.txt` | passed | None |
| RES-009 | Fix worktree | `run57-fix` HEAD = PR head；fix 报告可读 | `git -C .../run57-fix status --short`；`rev-parse HEAD`；`cat docs/patrol/run57-fix-report.md` | 仅 `?? docs/patrol/run57-fix-report.md`（12338 B）；HEAD `4055b283af3df6bc75641e66eba6b619d27c5688` | passed | None |
| RES-010 | Remote dirty files | 远端既有脏文件只读确认 | 预检快照 `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`（保持原样，不清理） | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无；真机侧 `/source` 偶发挂起不可控复现已由任务书/契约明确以独立探针 + 部署后只读观察窗替代，AC-LIVE 标注 DEFER 口径。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes（任务书 yolo 免审批，按 brief 自行判定）  [ ] No (Blocked)
