# Testing Checklist — run63 巡检必修项修复验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run63-patrol-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-M1-1 | AC-M1-1 | 证明失效 driver `quit()` 不再拖满恢复 | `/tmp/run63-old`、`/tmp/run63-cand`；同探针 | 构造 hanging `quit()`（5s），分别 `reinitialize`，测墙钟 | baseline 阻塞完整 quit；candidate 有界（<0.5s） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | 无法区分 → FAIL | passed |
| TEST-M1-2 | AC-M1-2 | 证明单请求共享 `http_timeout` 总预算 | 同探针；`_apply_http_timeout(90)` | 读取池参数并解释 urllib3 语义 | baseline float→total=None；candidate `Timeout(total=90,connect=90,read=90)`+`retries=False` | `evidence/probe-*.txt` | 未达预期 → FAIL | passed |
| TEST-M1-3 | AC-M1-3 | 证明会话创建本身有界 | 同探针；fake `webdriver.Remote` | 捕获 `command_executor` | baseline str；candidate `AppiumConnection` 有界 | `evidence/probe-*.txt` | 未达预期 → FAIL | passed |
| TEST-M1-3b | AC-M1-3b | 证明 reinit 重建 driver 仍有界 | 同探针 + `DriverLifecycle` | reinit 后检查新 driver 执行器 | candidate total=90；baseline total=None | `evidence/probe-*.txt` | 未达预期 → FAIL | passed |
| TEST-M1-4 | AC-M1-4 | 证明 `dispatch_s` 阶段观测存在 | 同探针；fake recovery ctx | 触发 timeout，检查成功/失败 ctx | candidate 两分支均有 `dispatch_s`；baseline 均无 | `evidence/probe-*.txt` | 缺失 → FAIL | passed |
| TEST-M1-5 | AC-M1-5 | 量化 W4 gap 的 cleanup 增量 | 同探针 + 默认 5s 边界检查 | 90s 超时模型 + 实测 cleanup | candidate cleanup ≤5s（实测默认 5.011s）；gap 远 <300s | `evidence/probe-*.txt`、`evidence/quit-bound-default.txt` | cleanup 仍按 90s 放大 → FAIL | passed（真机 gap deferred） |
| TEST-M1-6 | AC-M1-6 | 恢复失败单次有界且释放锁 | 定向 pytest + 锁探针 | 运行 candidate 定向用例 + `UISessionLease` 异常释放 | 单次 attempt、锁释放；无无限重试 | `evidence/pytest-targeted-candidate.txt`、`evidence/probe-*.txt` | 锁泄漏/无限重试 → FAIL | passed |
| TEST-M1-7 | AC-M1-7 | 正常读路径无副作用 | 同探针 | 正常函数返回 | 返回原值、无 recovery 事件 | `evidence/probe-*.txt` | 行为改变 → FAIL | passed |
| TEST-M2-1 | AC-M2-1 | 复现/修复 None TypeError | 同探针；fake music manager 返回 None | `update_playback_info_cache` + `update` ×2 | baseline TypeError/Traceback/NoneType 文案；candidate 已知错误缓存、0 ERROR、1 条清晰 W | `evidence/probe-*.txt` | 仍有 Traceback → FAIL | passed |
| TEST-M2-2 | AC-M2-2 | 正常 dict 路径不变 | 同探针 | 正常曲目变更 | state 被清空、一次广播 | `evidence/probe-*.txt` | 正常路径回归 → FAIL | passed |
| TEST-M3-1 | AC-M3-1 | 复现/修复误导诊断 | 同探针；`SessionNotCreatedException` | 调用 `diagnose_connection_error` | baseline「无法连接 Appium」；candidate「Appium 会话诊断/设备/ADB」 | `evidence/probe-*.txt` | 仍误导 → FAIL | passed |
| TEST-M3-2 | AC-M3-2 | 连接级错误不回归 | 同探针；`ConnectionError`/`OSError(65)` | 调用诊断 | 两版本均保留连接诊断 | `evidence/probe-*.txt` | 误分类 → FAIL | passed |
| TEST-M3-3 | AC-M3-3 | 架构护栏 | candidate 定向 pytest | `test_architecture_boundaries.py` | 通过（system adapter 未 import selenium） | `evidence/pytest-targeted-candidate.txt` | 违规 → FAIL | passed |
| TEST-REG-1 | AC-REG-1 | 全量回归 | candidate worktree | `pytest -q` | 0 failed / 0 skipped | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed |
| TEST-REG-2 | AC-REG-2 | 定向回归 + 新用例 | 两 worktree | 8 个测试文件 | baseline 89 passed；candidate 99 passed（+10 新用例） | `evidence/pytest-targeted-*.txt` | 失败 → FAIL | passed |
| TEST-REG-3 | AC-REG-3 | 正常成功路径冒烟 | candidate | 31 个测试文件（邀请/上麦/消息/Timer/补漏/QQ 音乐） | 全绿 | `evidence/pytest-smoke-candidate.txt` | 失败 → FAIL | passed |
| TEST-REG-P2 | AC-REG-P2 | P2-A~F 旧签名不回归 | diff + 全量/冒烟 + architecture | 检查改动路径与 marker 所在文件 | 未改 P2 代码路径；测试全绿 | `evidence/diff-scan.txt`、`evidence/pytest-*.txt` | 改到相关路径且无复验 → FAIL | passed（真机样本 deferred） |
| TEST-LOG | AC-LOG | 日志静默 | 差分扫描 | 扫描新增 src 行 | 无新增 logger/emit/print/sleep/poll | `evidence/diff-log-silence.txt` | 新增轮询日志 → FAIL | passed |
| TEST-LOCK | AC-LOCK | 锁平衡/语义不变 | diff + 探针 + 定向测试 | `ui_session_lease.py` 未改；异常后锁释放 | 未改；`locked=False` | `evidence/diff-scan.txt`、`evidence/probe-*.txt` | 泄漏 → FAIL | passed |
| TEST-DIFF | AC-DIFF | 差分仅预期变更 | 本地 git | diff stat/name-only/check/config | 仅 5 src + 6 test + 修复报告；config/scripts 未改；`diff --check` 干净 | `evidence/diff-scan.txt` | 非预期改动 → FAIL | passed |
| TEST-CI | AC-CI | PR CI 与可合并性 | `gh` | `gh pr checks` / `gh pr view` | Test pass；MERGEABLE/CLEAN | `evidence/pr-metadata.txt` | CI 失败 → FAIL | passed |
| TEST-E2E | AC-E2E | 真机现场触发 | 需真实设备/房间 | 不执行（环境限制） | — | 本契约 §Deferred | 不伪造 | deferred |
| TEST-PROD | AC-PROD | 部署后运行态 | 需合并部署 | 不执行（验收阶段禁止部署） | — | 本契约 §Deferred | 不伪造 | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本地 `git`、`gh`（只读 + 推送报告到 PR 分支）、pytest、自写 Python 探针；`/tmp` 临时 worktree。
- Disallowed observations: 不修改 PR 源实现；不部署；不重启远端服务；不投递机器人命令；不 force push；不 push 到 `main`。
- External side-effect limits: 仅新增验收制品与 `docs/patrol/run63-accept-report.md`，fast-forward 推送到 `fix/run63-patrol-recovery`；`/tmp` worktree 验收后移除。
- Retry/remediation limits: 探针失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-009 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-M1-1 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-baseline.txt、evidence/probe-candidate.txt | baseline 5.010s → candidate 0.052s |
| TEST-M1-2 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | float(total=None) → Timeout(total=90) |
| TEST-M1-3 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | str → AppiumConnection(total=90) |
| TEST-M1-3b | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | rebuilt total=None → total=90 |
| TEST-M1-4 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | dispatch_s absent → present (both ctx) |
| TEST-M1-5 | 2026-12-20 11:34 CST | 11:35 CST | passed | evidence/quit-bound-default.txt | 默认 5s 实测 5.011s |
| TEST-M1-6 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/pytest-targeted-candidate.txt、evidence/probe-*.txt | 单次 attempt + 锁释放 |
| TEST-M1-7 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | 正常读返回 ok、无事件 |
| TEST-M2-1 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | Traceback → 0 ERROR/清晰 W |
| TEST-M2-2 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | 正常广播保持 |
| TEST-M3-1 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | 连接失败 → 会话诊断 |
| TEST-M3-2 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/probe-*.txt | 连接级文案不变 |
| TEST-M3-3 | 2026-12-20 11:30 CST | 11:31 CST | passed | evidence/pytest-targeted-candidate.txt | architecture passed |
| TEST-REG-1 | 2026-12-20 11:29 CST | 11:34 CST | passed | evidence/pytest-full-candidate.txt | 3352 passed / 318.13s |
| TEST-REG-2 | 2026-12-20 11:31 CST | 11:32 CST | passed | evidence/pytest-targeted-*.txt | 89 → 99 passed |
| TEST-REG-3 | 2026-12-20 11:35 CST | 11:36 CST | passed | evidence/pytest-smoke-candidate.txt | 409 passed / 19.32s |
| TEST-REG-P2 | 2026-12-20 11:31 CST | 11:36 CST | passed（真机样本 deferred） | evidence/diff-scan.txt | P2 代码路径未改 |
| TEST-LOG | 2026-12-20 11:31 CST | 11:31 CST | passed | evidence/diff-log-silence.txt | 无新增日志/轮询 |
| TEST-LOCK | 2026-12-20 11:31 CST | 11:31 CST | passed | evidence/diff-scan.txt、evidence/probe-*.txt | 锁文件未改、异常释放 |
| TEST-DIFF | 2026-12-20 11:31 CST | 11:31 CST | passed | evidence/diff-scan.txt | 仅预期文件 |
| TEST-CI | 2026-12-20 11:31 CST | 11:31 CST | passed | evidence/pr-metadata.txt | Test pass / CLEAN |
| TEST-E2E | — | — | deferred | — | 真机环境限制 |
| TEST-PROD | — | — | deferred | — | 验收阶段不部署 |
