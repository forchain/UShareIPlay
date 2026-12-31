# Testing Checklist — run81 PR #628 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run81-accept-pr-628
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-31-run81-acceptance/
- source_contract: acceptance-contract.md

## Rules
- 仅基于公开接口、单元测试输出、GitHub PR/CI 状态与远端只读观测下结论。
- 每条用例必须有可复核的时间戳与证据原文。
- 未能真机复现的原 bug 必须如实记录原因，严禁伪造复现证据。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-1 | 验证 DEF-81-1 回归修复：`home_nav` 返回但 `search_entry` 缺失时点击 `home_nav` 并重查 | 独立 worktree `run81-accept` 位于 `07cf2aa` | 运行 `uv run pytest tests/test_qq_music_playlist_info.py -v` | 全部 17 项通过，含 `test_query_music_clicks_home_nav_when_search_entry_missing`、`test_query_music_opens_the_search_page_when_home_has_no_search_entry` | pytest 输出原文 | 失败则判 AC-1 FAIL，不可合并 | passed |
| TEST-002 | AC-1 | 验证 DEF-81-2 回归修复：同用户已在预订座位时记录 INFO 而非 ERROR，且保持 Welcome 时序契约 | 独立 worktree `run81-accept` 位于 `07cf2aa` | 运行 `uv run pytest tests/test_seat_check.py -v` | 全部 8 项通过，含 `test_occupied_seat_same_user_logs_info_not_error` 与 `test_occupied_seat_screen_message_waits_for_avatar_card_to_close` | pytest 输出原文 | 失败则判 AC-1 FAIL，不可合并 | passed |
| TEST-003 | AC-2 | 验证远端服务进程稳定性（无重启、PID 恒定） | 远端 `ushare-play-103` 在线 | 在观察窗起始与结束两次执行 `herdr --machine ushare-play-103 pane process-info --pane w1:p1` 与 `w1:pB` | `appium.sh` `3090364`/`3090374`、`node appium` `691194`、`run.sh` `306912`、`ushareiplay` `306945` PID 全程未变 | 两次 `process-info` JSON 原文 | 若 PID 变化则排查重启原因 | passed |
| TEST-004 | AC-2 | 验证远端业务日志持续推进、无新增 `[E]`/`Traceback`/轮询刷屏 | 远端 `ushare-play-103` 在线 | `herdr --machine ushare-play-103 pane read w1:pB --lines 80 --source recent-unwrapped` 多次采样 | 房间事件、切歌、入座核验、命令（`recommend`/`gift`）正常推进，无新增 `[E]` 或 `Traceback` | `pane read` 日志原文与时间戳 | 出现新增 `[E]` 或 `Traceback` 则升级排查 | passed |
| TEST-005 | AC-3 | 验证候选构建 `07cf2aa` QQ Music 与 Seat 全量模块测试健康 | 独立 worktree `run81-accept` 位于 `07cf2aa` | 运行 `uv run pytest tests/test_*qq_music*.py tests/test_*seat*.py -q` | 全部通过，0 failed | pytest 汇总输出原文 | 失败则判 AC-3 FAIL | passed |
| TEST-006 | AC-3 | 核查 PR #628 CI 状态与可合并性 | GitHub PR #628 | 运行 `gh pr view 628 --json statusCheckRollup,mergeable,state` | `mergeable: MERGEABLE`，记录 CI `Test` 检查最新状态（若仍 `IN_PROGRESS` 则明确列为 pending） | `gh pr view` JSON 原文 | 若 CI FAIL 则不可合并 | pending (IN_PROGRESS) |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv run pytest`、`gh pr view`、`git` 只读命令、`herdr --machine ushare-play-103 pane process-info` / `pane read`、只读 HTTP `curl http://192.168.8.103:4723/status` 与 `/sessions`。
- Disallowed observations: 不读取/修改 `run81-fix` 目录；不 ssh/scp/rsync；不 attach；不改远端文件；不重启服务；不改房间设置；不发送公屏 `:` 命令。
- External side-effect limits: 零远端副作用。
- Retry/remediation limits: 只读探测最多重试 2 次。
- Prerequisite dependencies: `precondition-report.md` 7/7 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-31T09:26:15+08:00 | 2026-12-31T09:26:16+08:00 | passed | execution-report.md#ac-1--test-001 | 17/17 passed |
| TEST-002 | 2026-12-31T09:26:15+08:00 | 2026-12-31T09:26:16+08:00 | passed | execution-report.md#ac-1--test-002 | 8/8 passed |
| TEST-003 | 2026-12-31T09:26:10+08:00 | 2026-12-31T09:28:45+08:00 | passed | execution-report.md#ac-2--test-003 | PID 全程零变化 |
| TEST-004 | 2026-12-31T09:26:10+08:00 | 2026-12-31T09:28:45+08:00 | passed | execution-report.md#ac-2--test-004 | 零新增 `[E]`/`Traceback` |
| TEST-005 | 2026-12-31T09:26:41+08:00 | 2026-12-31T09:28:41+08:00 | passed | execution-report.md#ac-3--test-005 | 509 passed in 119.30s |
| TEST-006 | 2026-12-31T09:26:10+08:00 | 2026-12-31T09:28:45+08:00 | pending | execution-report.md#ac-3--test-006 | OPEN / MERGEABLE，CI `Test` 仍 `IN_PROGRESS` |
