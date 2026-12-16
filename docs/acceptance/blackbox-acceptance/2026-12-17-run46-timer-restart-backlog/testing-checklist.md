# Testing Checklist — run46 Timer 管理器重启积压补发风暴（PR #594）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run46-blackbox-acceptance-timer-restart
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-17-run46-timer-restart-backlog/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-17 00:47 CST

## Execution Items

| # | Checklist ID | AC | Purpose | Setup | Public Actions | Expected Observable Result | Evidence | Human Verification Path | Failure Handling | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | TEST-SHA | AC-SHA | 确认被测构建 | `git archive 4c1f216` → candidate；`git archive b0458ed` → prefix | `gh pr view 594`、`git ls-remote`、`rev-parse`、`git diff --stat` | PR head = branch remote = worktree = archive = `4c1f216`；base = `b0458ed`；仅 3 文件变化 | evidence/candidate-binding.txt | 对照文件内命令输出逐行核验 | stop，回报协调者 | passed |
| 2 | TEST-REPRO | AC-REPRO | 证明探针能区分修复前后 | prefix 目录 `PYTHONPATH=src:. python probes/run46_timer_restart_probe.py` | 公开 TimerUseCases start/stop/create_timer | R1 触发 `'/keyword run 专注'`、R3 触发 3 条；summary passed=5 failed=2 | evidence/probe-prefix.txt | 同上命令重跑 | 探针错误则修正重跑一次 | passed |
| 3 | TEST-FIX-1 | AC-FIX-1 | 单定时器 restart 跳过 | candidate 目录同命令 | 同 R1 | `messages=[]`；mem/repo next_trigger = 次日 13:00 > now | evidence/probe-candidate.txt | 同上 | 失败即 system_defect，不改代码 | passed |
| 4 | TEST-FIX-2 | AC-FIX-2 | 多定时器积压全部跳过 | candidate | 同 R3 | `messages=[]`；a/b/c next_trigger 均次日 | evidence/probe-candidate.txt | 同上 | 同上 | passed |
| 5 | TEST-REG-1 | AC-REG-1 | 未过期重复仍触发 | candidate | 同 R2 | 12:30 不触发；13:30 触发 1 条并重排次日 13:00 | evidence/probe-candidate.txt | 同上 | 同上 | passed |
| 6 | TEST-REG-2 | AC-REG-2 | 首次启动加载仍重排过期 repeat | candidate | 同 R4 | `messages=[]`；next_trigger 次日 11:00 | evidence/probe-candidate.txt | 同上 | 同上 | passed |
| 7 | TEST-REG-3 | AC-REG-3 | pause/resume 不变 | candidate | 同 R5 | `messages=[]`；paused=False；next_trigger 未来 | evidence/probe-candidate.txt | 同上 | 同上 | passed |
| 8 | TEST-REG-4 | AC-REG-4 | 一次性语义不变 | prefix + candidate | 同 R6 | 两版本均触发 `:say 时间到` 一次并从内存/仓储删除 | evidence/probe-{candidate,prefix}.txt | 两文件对比 | 任一偏差即记录 | passed |
| 9 | TEST-REG-5 | AC-REG-5 | 运行中重复 start 无重复循环 | candidate | 同 R7 | 仅 1 条消息；输出 `Timer manager is already running` | evidence/probe-candidate.txt | 同上 | 同上 | passed |
| 10 | TEST-REG6 | AC-REG6 | 候选全量回归 | candidate 目录 | `python -m pytest -q` | 全量 passed、0 failed、exit 0 | evidence/pytest-full-candidate.txt | 阅读末尾 summary 与 exit code | 失败即 system_defect | passed |
| 11 | TEST-REG7 | AC-REG7 | timer 相关回归 + 启动自检 | candidate | pytest 9 个 timer/observability 文件；导入 + `ConfigLoader.load_config('config.yaml')` | 50 passed；import ok；config 10 keys；STARTUP_EXIT=0 | evidence/pytest-related-candidate.txt / startup-selfcheck.txt | 同上 | 同上 | passed |
| 12 | TEST-SMOKE | AC-SMOKE | 基本功能路径冒烟 + 远端只读健康 | candidate：22 个覆盖启动/进房/座位/点歌切歌/notice/退出的既有测试文件；远端 `w1:p9` 只读快照 | 本地 pytest；`herdr ... pane run w1:p9` 上传 base64 快照脚本 | 345 passed；远端三件套/Appium/adb/日志正常 | evidence/pytest-smoke-candidate.txt / smoke-remote.txt | 同上 | 远端异常则记录并停止 | passed |
| 13 | TEST-LINT | AC-LINT | 静态检查 | candidate | `uvx --python 3.13 --isolated ruff check --select F,E9 ...`；`python -m compileall -q src`；prefix 对照 | 仅既有 F841（prefix 同位置同样存在）；compileall exit 0 | evidence/ruff-compileall.txt | 同上 | 新告警即阻断 | passed |
| 14 | TEST-DIFF | AC-DIFF | 差分负面扫描 | 本地 git | `git diff b0458ed 4c1f216` | 仅 1 行 src + 测试 + 文档；src 新增行仅 `_skip_expired_repeat_timers()` | evidence/negative-diff-scan.txt | 同上 | 出现无关改动即阻断 | passed |
| 15 | TEST-CI | AC-CI | PR CI | 本地 gh | `gh pr checks 594` / `gh pr view 594 --json statusCheckRollup` | Test SUCCESS；CLEAN / MERGEABLE | evidence/pr-ci.txt | 同上 | 未通过不得合并 | passed |
| 16 | TEST-PROD | AC-PROD | 部署后运行态复核 | 合并后 herdr 面板部署 | 部署后两次快照（间隔 ≥5 分钟） | 远端 HEAD = squash SHA；新 PID；Appium 200/ready；adb 双设备；日志推进；新增 W/E/TB=0 | docs/patrol/run46-deploy-report.md | 部署报告 | 失败回滚/上报 | deferred（验收阶段未部署） |

## Sign-off
- Checklist locked at: 2026-12-17 00:47 CST
- Executed by: run46-accept worker（Testing Agent）
- Overall: 15 passed / 0 failed / 1 deferred（AC-PROD）/ 16 total
