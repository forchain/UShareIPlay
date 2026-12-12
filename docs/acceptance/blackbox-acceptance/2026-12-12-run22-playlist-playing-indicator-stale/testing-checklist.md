# Testing Checklist — run 22 PR #577

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run22-playlist-playing-indicator-stale
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run22-playlist-playing-indicator-stale/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）

## Rules
- Testing Agent uses only this checklist, public setup instructions, approved user-visible criteria, public CLI/test output, git/gh identity, and the public run22 patrol report.
- 不读 `src/`、PR diff、根因/改动章节或开发推理；不把 #576 远端日志当作 #577 部署证据。
- 每个条目必须记录外部可验证证据、时间、预期与实际结果。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Manual Verification Path | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | P1 | 证明本地依赖、测试收集、PR 与公开日志通道可用 | PR head worktree；公开巡检报告 | 运行 `uv --version`、`uv run pytest --version`、`--collect-only -q`；`gh pr view 577`；检查报告可读 | 版本、3203 collected、PR head/base 匹配、报告可读 | precondition-report.md RES-001–007 | 复跑同命令并核对 SHA/收集数 | 任一失败则停止后续验收并记 failed |
| TEST-002 | P2 | 验证歌单 WARNING 判据与条目/播放语义 | PR head；受影响公开测试文件 | 运行 playlist/music/playback targeted pytest，含 `tests/test_playlist_playback_warning.py` | 全组绿；无测试层 WARNING 回归；歌单读取与播放行为断言保持通过 | `253 passed in 9.79s` | 复跑 targeted 命令；查看 pytest 最终摘要 | 失败不改代码，记录失败用例与复现命令 |
| TEST-003 | P3 | 验证邻近座位/聊天与全量回归 | PR head；本地依赖通过 | 运行 14 个核心公开测试文件，再运行 `uv run pytest -q` | targeted `253 passed`；full `3203 passed`；退出码 0 | execution-report.md §TEST-003 | 复跑两条 pytest 命令，核对真实耗时 | 任一失败则 P3 failed，不自行修复 |
| TEST-004 | P4 | 真机整点 RecyclerView 重绘 | 仅公开 run22 巡检报告；不触碰远端 | 读取报告中的 12:00:52、13:00:48 及后续播放行；不投递命令、不重启、不改房间 | D1 不强行制造真机窗口；按契约记 skipped_force_majeure，并保留两次历史观察与风险 | 报告行 204、234–239、296 | `rg -n '12:00:52|13:00:48|Playback started' docs/patrol/run22-patrol-report.md` | 不得为复现而操作远端；说明 force-majeure 原因 |
| TEST-005 | P5 | 部署后远端整点归零 | D2 合并部署后远端日志 | 由 D2 在合并部署后观察至少一个整点，统计目标 WARNING、歌单条目数、播放启动 | 目标 WARNING=0；条目数合理；播放启动存在 | D2 远端只读日志与时间窗口 | D1 不提前判定；未观察到则保持 deferred/未验证 |

## Execution Constraints
- Allowed commands/interfaces: `uv`/`pytest`、`git`、`gh`、本地公开报告读取。
- Disallowed observations: 实现源码、diff、修复报告根因/改动章节、开发推理；任何远端注入或房间操作。
- External side-effect limits: 不合并、不部署、不重启、不写远端、不发聊天/座位命令；本地仅生成验收文档。
- Retry/remediation limits: 测试组首次参数展开错误可重试一次；产品测试失败不得改代码。
- Prerequisite dependencies: TEST-001 全部通过后才执行 TEST-002/003；P5 依赖 D2。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-12 15:33:54 CST | 15:46:59 CST | passed | precondition-report.md | 7/7 preconditions passed |
| TEST-002 | 2026-12-12 15:34:xx CST | 15:35:xx CST | passed | execution-report.md §TEST-002 | 253 passed in 9.79s |
| TEST-003 | 2026-12-12 15:39:xx CST | 15:46:59 CST | passed | execution-report.md §TEST-003 | 3203 passed in 284.72s |
| TEST-004 | 2026-12-12 15:46:xx CST | 15:47:xx CST | skipped_force_majeure | execution-report.md §TEST-004 | 仅读取现场日志，未操作远端 |
| TEST-005 | 2026-12-12 15:47 CST | D2 | deferred | execution-report.md §TEST-005 | 等待合并部署后整点观察 |
