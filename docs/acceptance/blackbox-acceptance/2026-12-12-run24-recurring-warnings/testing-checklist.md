# Testing Checklist — run 24 PR #579

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run24-recurring-warnings
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run24-recurring-warnings/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）

## Rules
- Testing Agent 只用本清单、公开 setup、公开用户可见判据、自写探针、pytest/git/gh 输出与远端只读日志。
- 禁止把实现源码、PR diff、模块私有变量、开发方新增测试内容作为证据或判据。
- 每条结果必须记录外部可验证证据、时间、预期与实际；无证据不得写 passed。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | 全部 | 证明本地运行时、PR 身份、独立 worktree、测试可收集、远端只读通道可用 | 独立 worktree `run24-accept`；本地 `uv`；`gh`；`herdr` | `uv/pytest --version`；`pytest --collect-only -q`；`gh pr view 579`；`git rev-parse`/`ls-remote`；`herdr pane list` 后向 `w1:p9` 注入只读脚本 | 版本可读、3215 collected、head/base 匹配、远端输出带起止标记 | precondition-report.md RES-001–006 | 任一失败则停止并记 blocked/failed | passed |
| TEST-002 | AC-001 | 补漏派发后的历史行被实时再次观察时不重复写 chat 日志 | PR head；自写探针；临时 chat 日志文件 | 用公开 `MessageManager.observe`/`process_missed_messages`/`dispatch_intake` 驱动：补漏记录 `:info`/`:seat` 两条，再实时观察同一批行并派发 | 两条文本在 chat 日志各 1 次；总行数不增加；无 WARNING | 探针断言 + 日志文件片段 | 失败记录实际计数，不改代码 | passed |
| TEST-003 | AC-002 | 实时自身重发不被过度去重 | 同上 | 同一句实时新行连续 `dispatch_intake` 两次 | chat 日志出现 2 次 | 探针断言 + 日志文件片段 | 失败记录实际计数 | passed |
| TEST-004 | AC-003 | 补漏路径仍派发新历史行 | 同上 | 一次补漏扫描两条未记账历史行 | 两条各记录 1 次 | 探针断言 + 日志文件片段 | 失败记录实际计数 | passed |
| TEST-005 | AC-004 | `unknown` 初值不被当成漂移 | PR head；自写探针；真实 logging 文件 | 构造歌单 UI 检测为 `random`、已记录为 `unknown`，调用 `get_playlist_info()` | 无 `play_mode_key drift` WARNING；返回歌单可读 | 探针断言 + 日志文件片段 | 失败记录实际日志行 | passed |
| TEST-006 | AC-005 | 已知模式真实漂移仍告警 | 同上，已记录 `list`、检测 `random` | 调用 `get_playlist_info()` | 1 条含 `recorded=list, detected=random` 的 WARNING | 探针断言 + 日志文件片段 | 失败记录实际日志行 | passed |
| TEST-007 | AC-006 | 抽屉关闭时读房名静默并回退 | PR head；真实 `ElementFinder` + 真实配置段；stub driver 对 `tv_room_name` 抛 NoSuchElement | 调用 `read_room_title()` | 日志有 `room_name_in_dialog` DEBUG、无 WARNING；stub 记录到主界面 `tvChatRoomTitle` 回退请求 | 探针断言 + 日志文件片段 | 失败记录实际日志 | passed |
| TEST-008 | AC-007 | 非静默探测仍告警（防全局静音） | 同上 | `wait_for_element('room_name_in_dialog', timeout=0, quiet=False)` | 产生 1 条 `room_name_in_dialog ... not found` WARNING | 探针断言 + 日志文件片段 | 失败记录实际日志 | passed |
| TEST-009 | AC-008 | 受影响面与全量回归 | PR head | 跑 4 个受影响测试文件；跑座位面板冒烟测试；跑 `uv run pytest -q` | 受影响 79 passed；座位冒烟 passed；全量 3215 passed，退出码 0 | pytest 摘要 | 任一失败记 product_failure，不改代码 | passed |
| TEST-010 | AC-009 | 记录修复前生产基线 | 远端只读 `w1:p9` | 对 24h 文件清单统计两类 WARNING、当前构建 3 条 WARNING、chat 重复对、部署 HEAD | 计数与时间戳可复核 | precondition-report.md RES-006 | 只读失败则记 blocked；不得写远端 | passed |
| TEST-011 | AC-010 | 部署后生产复核 | 需合并部署（本任务禁止） | 不执行 | 不写成 passed | execution-report.md | 记 deferred | deferred |
| TEST-012 | AC-R1 | P1 对 C 已知残余 | 公开 PR 摘要/巡检报告 | 记录未修范围 | 不作为通过条件 | execution-report.md | out_of_scope | out_of_scope |

## Execution Constraints
- Allowed commands/interfaces: 本地 `uv`/`pytest`、`git`、`gh` 只读；自写 pytest 探针；`herdr --machine ushare-play-103 pane read/run` 的只读脚本。
- Disallowed observations: 实现源码/diff、模块私有变量、开发方新增测试内容；不把私有状态返回值当证据。
- External side-effect limits: 不合并、不部署、不重启远端、不写远端、不发聊天/座位/房间命令、不创建 Appium 会话；`w1:p1`/`w1:pB` 禁止注入。
- Retry/remediation limits: 探针夹具错误可修正重试一次；产品失败不得改代码。
- Prerequisite dependencies: TEST-001 全部通过后才执行其余；TEST-011 依赖部署，D1 保持 deferred。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-12 20:48 CST | 20:53 CST | passed | precondition-report.md | 8/8 preconditions passed |
| TEST-002 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-002 | head 2 行；base 4 行 |
| TEST-003 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-003 | 实时重发 2 行 |
| TEST-004 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-004 | 补漏 2 行 |
| TEST-005 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-005 | head 无 drift WARNING；base 有 |
| TEST-006 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-006 | `recorded=list, detected=random` WARNING |
| TEST-007 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-007 | DEBUG + fallback title；base WARNING |
| TEST-008 | 2026-12-12 20:52 CST | 20:52 CST | passed | execution-report.md §TEST-008 | quiet=False 仍 WARNING |
| TEST-009 | 2026-12-12 20:53 CST | 20:58 CST | passed | execution-report.md §TEST-009 | 79 + 14 targeted；3215 full |
| TEST-010 | 2026-12-12 20:49 CST | 20:50 CST | passed | precondition-report.md RES-006 | 24h RN=20、PM=10（9 unknown） |
| TEST-011 | — | — | deferred | execution-report.md §TEST-011 | 任务禁止部署 |
| TEST-012 | — | — | out_of_scope | execution-report.md §TEST-012 | PR 已声明 P1 对 C 未修 |
