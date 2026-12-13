# Testing Checklist — run30 #582 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run30-blackbox-acceptance-584
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/
- source_contract: [acceptance-contract.md](acceptance-contract.md)

## Rules
- 只使用本清单、公开 setup 与已批准的用户可见判据。
- 修复项由 `probes/run30_blackbox_probe.py` 独立取证；开发者单测只作为回归面，不作为独立证据。
- 每条结果必须有命令输出或文件证据。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-A1 | AC-A1 | 事件批次在输入到达时让出 | 自写 EventManager + 两个事件模块；事件 1 中向 input_queue 放 `/skip` | `await _process_events_once(<两个元素>)` | `executed==['chat_messages']`、`triggered==1`、input_queue 空、message_queue 含 `/skip` | probe-output-fixed.txt | 记 failed 交回 | passed |
| TEST-A2 | AC-A2 | 只路由不执行、不丢不重 | 自写 RuntimeInputPipeline + MessageQueue | `route_pending_input()` 两次 | 第一次 1 条命令 + 1 条公屏；第二次 0；队列空 | 同上 | 同上 | passed |
| TEST-A3 | AC-A3 | operator 优先 + 同来源 FIFO | 自写 recording CommandManager | 入队 timer/screen/console/agent 后 `drain()` | 顺序 `/skip,/info,:timer batch,:screen reply`；同来源保持 FIFO | 同上 | 同上 | passed |
| TEST-A4 | AC-A4 | 非 operator 长命令让回、不丢 | 自写 `_PendingInput` | pending=True 时 drain；清除后重试；console 命令单测 | 首次 (0,0) 且队列仍 1；清除后 (1,1)；console 命令 (1,1) | 同上 | 同上 | passed |
| TEST-A5 | AC-A5 | 座位重扫步骤边界中止 | 自写 FakeSeatPanel（6 desk） | 取锁前 pending；扫描第一次滚动后 pending | 前者不展开不滚动；后者 apply=0、collapse>=1、滚动复位 | 同上 | 同上 | passed |
| TEST-A6 | AC-A6 | 公屏发送先让位 | `SoulHandler.__new__` + recording key_actions/finder | pending 时 `send_message('hello')` | 返回 `deferred`；UI 调用 0 次 | 同上 | 同上 | passed |
| TEST-A7 | AC-A7 | 房名待写先让位、草稿保留 | 真实 `RoomProfileManager` + exploding drawer driver | pending 时 `set_title` 后 `update_title()` | `skipped/operator_pending`；草稿 `晚安` 保留；driver 未触碰 | 同上 | 同上 | passed |
| TEST-A8 | AC-A8 | `!stop` 不回归 | 自写 pipeline / drainer | 同步 toggle、暂停时 drain、`drain_meta_only`、暂停+pending 同存 | 4 个子断言全过 | 同上 | 同上 | passed |
| TEST-REPRO | AC-REPRO | 负向对照 | pre-fix 源码 `149e1f4` + 同一探针 | 同 TEST-A1/A3/A4/A6 | A1 复现原症状（两事件执行、输入滞留）；A3/A4/A6 FAIL；A5/A7 API 缺失 SKIP | probe-output-prefix.txt | 不成立则说明探针无法区分 | passed |
| TEST-R1 | AC-R1 | 让出是否被当失败渲染/上报 | 真实 `SeatCommand` + `PartyService._after_party_created` + 记录 logger | deferred 时渲染 `:seat` / `:seat 3`；建房后消费 `find_owner_seat` | 渲染出房间错误；建房后打 WARNING `Failed to seat owner: deferred: ...` | evidence/risk-probe-output.txt | 判 failed 并交回 | failed |
| TEST-R2 | AC-R2 | 普通发言是否被吞 | 真实 `MessageDispatch` + `SoulHandler` 守卫；`route_pending_input`；`drain_meta_only` | pending 时发普通发言；同批命令后普通发言；命令执行期 pending | deferred 且无重试；同批 hello1 发送时 pending=True；`/skip` 保留在 input_queue | evidence/risk-probe-output.txt | 判 failed 并交回 | failed |
| TEST-REG1 | AC-REG1 | 全量回归 | `PYTHONPATH=src .venv/bin/python -m pytest -q` | 运行全量套件 | `3237 passed`，0 failed | evidence/pytest-full.txt | 记 failed 交回 | passed |
| TEST-REG2 | AC-REG2 | 冒烟面 | 8 个既有冒烟文件 | pytest | `112 passed` | evidence/pytest-smoke-surfaces.txt | 同上 | passed |
| TEST-DIFF | AC-DIFF | 差分负面扫描 | `git diff origin/main...HEAD` + grep | 检查日志/异常/双轨/格式化/术语 | 见 evidence/negative-diff-scan.txt | evidence/negative-diff-scan.txt | 同上 | passed |
| TEST-CI | AC-CI | PR CI | `gh pr view 584` | 读取 check rollup | Test SUCCESS、CLEAN | PR #584 | 记 failed 交回 | passed |
| TEST-PROD | AC-PROD | 部署后真机 24h | 部署后环境 | 按 execution-report 的 deferred 口径 | 见 execution-report | 部署任务报告 | 未达阈值回到开发 | deferred |

## Execution Constraints
- Allowed commands/interfaces: `git`、pytest、自写探针、`gh pr view`。
- Disallowed observations: 不用开发者单测代替独立证据；不 attach/ssh/focus 远端；不改 `src/`。
- External side-effect limits: 只允许提交/推送验收产物到 PR head；不合并、不部署、不 force push。
- Retry/remediation limits: 探针自身错误修正后重跑一次；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001～RES-006。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-A1～A8 | 2026-12-13 22:49 CST | 2026-12-13 22:50 CST | 8/8 passed | probe-output-fixed.txt | 单进程探针 |
| TEST-REPRO | 2026-12-13 22:50 CST | 2026-12-13 22:50 CST | 原症状复现 | probe-output-prefix.txt | pre-fix `149e1f4` |
| TEST-R1 / TEST-R2 | 2026-12-13 23:04 CST | 2026-12-13 23:05 CST | **failed（缺陷复现）** | risk-probe-output.txt | R1_defect=1、R2_defect=1 |
| TEST-REG1 | 2026-12-13 22:47 CST | 2026-12-13 22:52 CST | passed | pytest-full.txt | 3237 passed / 287.35s |
| TEST-REG2 | 2026-12-13 22:52 CST | 2026-12-13 22:52 CST | passed | pytest-smoke-surfaces.txt | 112 passed |
| TEST-DIFF / CI | 2026-12-13 22:52 CST | 2026-12-13 22:53 CST | passed | negative-diff-scan.txt / PR #584 | |
