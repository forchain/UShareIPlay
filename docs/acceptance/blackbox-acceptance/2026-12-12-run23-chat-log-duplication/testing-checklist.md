# Testing Checklist — run 23 PR #578

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run23-chat-log-duplication
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）

## Rules
- Testing Agent uses only this checklist, public setup instructions, approved user-visible criteria, public CLI/test output, git/gh identity, the public run23 location report, and read-only remote logs.
- 禁止读取实现源码/diff、`message_manager.py` 的改动内容、`tests/test_chat_backfill_dedup.py`、修复报告「根因/改动」章节或开发推理；不把 #576 远端日志当作 #578 部署证据。
- 每个条目必须记录外部可验证证据、时间、预期与实际结果。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Manual Verification Path | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | P1 | 证明本地依赖、测试收集、PR 身份与远端只读日志通道可用 | PR head worktree；公开定位报告；白名单远端面板 | 运行 `uv/pytest` 版本与 `--collect-only -q`；`gh pr view 578`；`git ls-remote`；`herdr pane list` 后向 `w1:pC` 注入 base64 只读脚本 | 版本可读、3210 collected、head/base 匹配、远端输出 `REMOTE_READ_BEGIN…END` | precondition-report.md RES-001–008 | 复跑同命令并核对 SHA/收集数/远端统计 | 任一失败则停止后续验收并记 failed |
| TEST-002 | P2 | 独立验证两轮补漏不重写/不重派，且同屏同文本两行不被误合并 | PR head；自写探针 `probes/test_chat_log_dedup_blackbox.py`；base 对照 worktree | 用公开 `MessageManager.observe` / `process_missed_messages` 与 `MessageQueue` 驱动：(a) 同一锚点连续两轮扫描同一批 `:info`/`:seat`；(b) 一次扫描返回两条相同文本；记录 chat.log 写入与队列长度 | (a) 每条消息 chat.log 1 次、入队 1 次；第二轮新增 0；`[W]` 0；(b) chat.log 2 次、入队 2 次。base `f294770` 应失败 | `2 passed in 0.02s`；base `2 failed`（第二轮返回非空、同文本队列=1） | `uv run pytest docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/probes -v` | 失败不自行改代码；记录断言与复现命令 | passed |
| TEST-003 | P3 | 验证受影响面与邻近面、全量回归未受影响 | PR head；本地依赖通过 | 跑 3 组 targeted pytest：聊天摄入/补漏/引用/礼物/自己的消息；座位/房间；命令队列/播控；再跑 `uv run pytest -q` | 3 组全绿；全量 3210 passed，退出码 0 | execution-report.md §TEST-003 | 复跑三条命令，核对 pytest 最终摘要 | 任一失败则 P3 failed，不自行修复 |
| TEST-004 | P4 | 真机聊天流触发补漏回扫 | 仅公开定位报告；不触碰远端房间 | 读取报告 §2.2/§2.3/§2.4 的现场日志；不投递任何房间/聊天命令、不重启、不改远端 | D1 不强行制造真机窗口；按契约记 `skipped_force_majeure`，保留现场日志与残余风险 | 报告 §2.2 `16:28:05 [W]×3 + [I]×3`；§2.3 两轮 `chat_backfill`；§2.4 `28/28` | `rg -n '16:28:05|16:27:55|16:28:08|released: chat_backfill' docs/patrol/run23-chat-log-duplication-report.md` | 不得为复现操作远端；说明 force-majeure 原因 |
| TEST-005 | P5 | 部署后远端复核 | D2 合并部署后远端日志 | 由 D2 在部署后观察 ≥1 小时/至少一次补漏回扫窗口，统计下列计数清单 | 部署窗口 `[W]`=0；同文本 90s 内补漏来源 ≤1；`backfill command added to queue` 同内容 120s 重复=0；A 桶≈0 且 C 桶公告保留 | D2 远端只读日志与时间窗口 | D1 不提前判定；未观察到必须写「未验证」 | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv`/`pytest`、`git`、`gh` 只读；`herdr --machine ushare-play-103 pane read/wait-output`；向白名单面板注入 base64 只读脚本。
- Disallowed observations: 实现源码、PR diff、`message_manager.py` 改动、`tests/test_chat_backfill_dedup.py`、修复报告根因/改动章节、开发推理。
- External side-effect limits: 不合并、不部署、不重启远端、不写远端、不发聊天/座位/房间命令；`w1:p1`（`./appium.sh`）与 `w1:pB`（`bash ./run.sh`）只读、禁止注入；探针不得进 `src/`、`tests/`，不得提交到 `.git` 之外的位置。
- Retry/remediation limits: 测试命令首次参数/夹具错误可重试一次；产品测试失败不得改代码。
- Prerequisite dependencies: TEST-001 全部通过后才执行 TEST-002/003；P5 依赖 D2 部署。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-12 18:02:16 CST | 18:08:53 CST | passed | precondition-report.md | 8/8 preconditions passed；远端基线 144 行 / W=17 |
| TEST-002 | 2026-12-12 18:05 CST | 18:07 CST | passed | execution-report.md §TEST-002 | head `2 passed`；base 对照 `2 failed` |
| TEST-003 | 2026-12-12 18:05 CST | 18:09:13 CST | passed | execution-report.md §TEST-003 | 237 + 849 + 316 targeted；3210 full |
| TEST-004 | 2026-12-12 18:08 CST | 18:08 CST | skipped_force_majeure | execution-report.md §TEST-004 | 仅读取定位报告，未操作远端 |
| TEST-005 | 2026-12-12 18:09 CST | D2 | deferred | execution-report.md §TEST-005 | 等待合并部署后观察 |
