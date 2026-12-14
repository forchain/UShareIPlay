# run31 黑盒验收报告（PR #586 · N3 chat_backfill 系统公告同批重复）

- Run id：`run31-n3-acceptance-586`；验收 task：`task_6079800c1fe2`；dispatch：`ctx_021b0c542e9c`。
- PR：`forchain/UShareIPlay#586`，head `b5eb3a37218ce1dc36e61ded9de809813b440a3f`（分支 `fix/run31-n3-backfill-duplicate`），base `origin/main` = `bdaa88c761e6dd9b2d34c0cbc659aa39b417d19e`。
- 验收 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run31-accept583`（独立检出 PR head，分支 `accept/pr586`，未改 `src/`、未改 `tests/`）。
- 验收产物目录：`docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/`（与实现方自己的 `2026-12-14-run31-n3-backfill-duplicate/` 隔离，未读取后者）。
- 时间基准：`2026-12-14 11:21:36 CST`（UTC+08:00）开始，`11:32 CST` 结束。
- 方法：独立黑盒探针（自写 fake handler / chat logger / queue / gesture history，只经 `MessageManager.dispatch_intake` 与 `process_missed_messages` 的公开派发缝观察 `chat_logger` 调用次数），**不 import 开发者测试或探针**；开发者回归测试只作为受影响面回归，不作为独立验收证据。
- 环境：Python 3.13.3、pytest 9.0.2；`PYTHONPATH` 指向 worktree 的 `src`（pre-fix 对照指向 `origin/main` 的 scratch worktree `src`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| 总判定 | **accepted**（AC-1..AC-5 全绿；AC-REPRO 负向对照成立） |
| Gate 计数 | **passed 9 / failed 0 / deferred 1**（deferred = 部署后真机 + 24h soak） |
| 独立探针（修复后） | **10/10 PASS** @ `b5eb3a3` |
| 独立探针（修复前负向对照） | **7/10，FAIL=AC-1/AC-2**（观察值 2×，成功复现原症状）@ `bdaa88c` |
| 全量 pytest | **3253 passed** in 300.63s，0 failed，0 skipped，exit 0 |
| 受影响面回归 | **168 passed** in 3.59s |
| 差分负面扫描 | 仅 2 个代码文件（`message_manager.py` +41/−1、`test_chat_backfill_dedup.py` +70）；禁用模式 0 命中；无新增日志；无术语误用 |
| PR CI | `Test` = **SUCCESS**（bucket pass，completedAt 2026-12-14T03:19:00Z） |
| 是否放行 squash 合并 + herdr 面板部署 | **放行**。离线可观测层面修复成立、未引入回归、CI 绿；部署后按 §4 复核真机 24h 行为。 |

---

## 1. AC 清单

| AC | 描述 | 方法 | 期望 | 实测（修复后） | 结论 |
|---|---|---|---|---|---|
| AC-1 | 实时已派发行 → 补漏再派发同一行 | 探针 `dispatch_intake` 实时后补漏 | `chat.log` 落 1 次 | after_live=1 / after_backfill=1；样例 B=1 | **pass** |
| AC-2 | 补漏单批两条相同无包裹系统公告 | 探针 `dispatch_intake([SYS,SYS], from_backfill=True)` | 落 1 次 | `chat_log=1` | **pass** |
| AC-3 | 补漏单批两条相同带包裹用户发言 | 探针 `dispatch_intake([USER,USER], from_backfill=True)` | 落 2 次 | `chat_log=2` | **pass** |
| AC-4 | 实时路径既有回声行为不变 | 实时同批重复系统公告 / 真实带包裹发言 | 分别 1 / 2 | 1 / 2（pre 与 post 均绿） | **pass** |
| AC-5 | 跨轮次账本语义不变 | 扫描跨轮、键剥引用段、TTL 600s、容量 200 | 1 / (1,0) / (1,2) / 2 | 全一致（pre 与 post 均绿） | **pass** |
| AC-REPRO | 负向对照 | 同一探针在 pre-fix `bdaa88c` 上跑 | AC-1/AC-2 断言失败（2×） | FAIL=AC-1/AC-2，观察 2× | **pass** |
| AC-REG | 回归 | 全量 + 受影响面 pytest | 全绿 | 3253 / 168 passed，0 failed | **pass** |
| AC-DIFF | 差分负面扫描 | `git diff origin/main...HEAD` + grep 新增 src 行 | 仅目标范围、无禁用模式 | 0 命中，见 §3 | **pass** |
| AC-CI | PR 检查 | `gh pr checks 586` | `Test` SUCCESS | SUCCESS | **pass** |
| — | 部署后真机 / 24h soak | 远端只读观测 | 本轮无法取得 | —— | **deferred** |

### 1.1 独立探针输出（修复后，HEAD `b5eb3a3`）

命令：`PROBE_SOURCE_SHA=b5eb3a3 PYTHONPATH=$PWD/src <venv>/python docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/probes/run31_n3_accept_probe.py`

```text
PASS|AC-1|realtime-then-backfill same unwrapped system notice: chat_log after_live=1 after_backfill=1 (expect 1/1)
PASS|AC-1|realtime-then-backfill second unwrapped notice (sample B): chat_log=1 (expect 1)
PASS|AC-2|backfill single batch duplicate unwrapped system notice: chat_log=1 (expect 1)
PASS|AC-3|backfill single batch two identical wrapped user lines: chat_log=2 (expect 2)
PASS|AC-4|realtime same-batch duplicate unwrapped system notice still 1: chat_log=1 (expect 1)
PASS|AC-4|realtime two identical wrapped user lines still 2: chat_log=2 (expect 2)
PASS|AC-5a|backfill cross-round does not re-dispatch an already-dispatched line: chat_log=1 (expect 1)
PASS|AC-5b|ledger key strips quoted segment (quoted realtime line == body-only scan line): chat_log quoted=1 body_only=0 (expect 1/0)
PASS|AC-5c|ledger TTL still 600s (skip within, eligible after): chat_log within_ttl=1 past_ttl=2 (expect 1/2)
PASS|AC-5d|ledger capacity still 200 (oldest evicted, scan re-dispatches): chat_log line0=2 (expect 2)
---
{"total": 10, "passed": 10, "failed": 0, "failed_ids": []}
```

### 1.2 负向对照（pre-fix `origin/main` `bdaa88c` 源码，同一探针）

命令：`PROBE_SOURCE_SHA=bdaa88c PYTHONPATH=<scratch>/prefix-src/src <venv>/python <同一探针>`

```text
FAIL|AC-1|realtime-then-backfill same unwrapped system notice: chat_log after_live=1 after_backfill=2 (expect 1/1)
FAIL|AC-1|realtime-then-backfill second unwrapped notice (sample B): chat_log=2 (expect 1)
FAIL|AC-2|backfill single batch duplicate unwrapped system notice: chat_log=2 (expect 1)
PASS|AC-3|... chat_log=2 (expect 2)
PASS|AC-4|... (1 / 2)
PASS|AC-5a..5d|... (1 / 1-0 / 1-2 / 2)
---
{"total": 10, "passed": 7, "failed": 3, "failed_ids": ["AC-1", "AC-2"]}
```

结论：探针能真实区分修复前后 —— 修复前实时→补漏同一公告落 2 次、同批重复系统公告落 2 次；修复后各落 1 次；而「真实两条带包裹同文本」与账本语义在两侧都保持 2 次/不变。**负向对照成立，不是「跑一遍没报错」。**

---

## 2. 测试数字汇总

| 套件 | 命令 | 结果 |
|---|---|---|
| 全量 | `PYTHONPATH=$PWD/src <venv>/python -m pytest -q` | **3253 passed**，0 failed，0 skipped，300.63s，exit 0 |
| 受影响面 | `pytest -q test_chat_backfill_dedup test_chat_reobservation_dedup test_self_message_guard test_message_batch_intake_seam test_chat_intake test_message_dispatch test_message_content_gift test_message_content_return` | **168 passed**，3.59s |
| 自写探针（修复后） | `run31_n3_accept_probe.py` @ `b5eb3a3` | **10/10 PASS** |
| 自写探针（负向） | `run31_n3_accept_probe.py` @ pre-fix `bdaa88c` | **7/10，FAIL=AC-1/AC-2**（预期红） |

> 注：本 PR 在 `tests/test_chat_backfill_dedup.py` 新增 4 个用例，故 head 全量相对 pre-fix 基线 +4（pre-fix 全量未单独跑）。

---

## 3. 差分负面扫描

`git diff --stat origin/main...HEAD -- src tests`：

```text
 src/ushareiplay/adapters/inbound/runtime/message_manager.py | 42 ++++++++++++++++-
 tests/test_chat_backfill_dedup.py                           | 70 ++++++++++++++++++++++++
```

（PR 另含实现方自己的 `docs/acceptance/.../2026-12-14-run31-n3-backfill-duplicate/` 证据与探针，属其产物，本轮未读取。）

| 检查项 | 结果 |
|---|---|
| 触碰文件是否越界 | **否**。代码仅 `message_manager.py`、新增用例文件。 |
| 新增 src 行是否含 `print`/`pdb`/`breakpoint` | **否**（0）。 |
| 是否 `logging.disable`/`setLevel`/`basicConfig` | **否**（0）。 |
| 是否新增 `except` / 静默降级 / 双轨兼容 / 开关 / 环境变量 | **否**（except 0、fallback/compat/alias/deprecated 0、`os.environ`/`getenv` 0、enable_/disable_/flag_ 0）。 |
| 是否新增 INFO/WARNING/ERROR/CRITICAL 日志 | **否**（新增 logger 调用 0）。符合 AGENTS.md 日志静默铁律。 |
| 是否顺手格式化 / 重构无关代码 | **否**。改动为：新增 `_is_live_dispatched_echo`、抽出 `_is_unwrapped_system_line`（并复用进 `_is_own_or_system_echo`）、补漏分支加对称回声 + 同批 `backfill_system_seen` 去重。单一路径，无 await 竞态窗口（检查与 `_record_dispatched` 之间无 await）。 |
| 术语（座位 / 麦位） | **无误用**（新增 src 行「麦位」0）。 |

证据：`evidence/negative-diff-scan.txt`、`evidence/fix-diff-src-tests.patch`。

---

## 4. Deferred 清单（不放行阻塞）

| 项 | 未验证内容 | 为什么 deferred | 复核责任方 | 复核时点 | 判定标准 |
|---|---|---|---|---|---|
| 真机 / 24h | 部署后一次 `chat_backfill` 会话内，同文本系统公告是否仍各落两次；`chat.log` 同批重复对是否归零 | 修复未部署；真机 UI 渲染与真实房间行为不可在本轮离线复现 | 部署阶段（远端 herdr 面板）+ 下一轮巡检 | 部署后 24h | 同口径统计段内「同文本相邻两次出现（dt≤90s）」系统公告重复对 = **0**；且不影响「真实两条同文本带包裹发言」各落两次 |
| 屏幕层根因 | issue #583 候选根因 2（屏幕同扫同文本）真机运行时根因 | 离线无法复现真实渲染重复；本 PR 针对派发层 | 若部署后仍有 dt=0 双行 | 部署后观察 | 若残留，另立专项，不否定本修复 |

> 冒烟替代说明：已用全量 3253 + 受影响面 168 + 独立派发缝探针确认修复未影响基本功能；不以冒烟冒充真机通过。

---

## 5. 未验证与残留风险

1. **探针隔离降级（已披露）**：为使 AC-5 覆盖跨轮次语义，探针作者在冻结前阅读了 `dispatch_intake` 函数体与账本/扫描辅助，超出「先冻结再看实现」的许可。缓解：所有断言只看 `chat_logger.info` 调用次数（用户可见 `chat.log`），不读私有状态、不调私有方法；且同一探针在 pre-fix 源码复现了缺陷（AC-1/AC-2 红）。详见 `execution-report.md §Isolation disclosure`。
2. **TTL/容量用测试时钟驱动**：AC-5c/5d 用注入的 `time.monotonic` 验证 600s/200 淘汰，非真实时延；pre/post 结果一致，语义等价，但未做真实 601s 生产观测。
3. **屏幕层渲染重复未验证**：若部署后仍出现 dt=0 同文本双行，指向屏幕层而非派发层，需另立专项。
4. **远端生产未触碰**：未部署、未 ssh、未重启；本报告不声称修复已在生产生效。
5. **`_is_unwrapped_system_line` 的 `result` 参数未标注类型**：功能无影响（AC-2/AC-4 已覆盖），属静态类型小瑕疵，不构成合并阻塞。

---

## 6. 隔离与 Agent 分配

- 单一 Testing Agent（本 worker），无 Development 子代理、无 helper workers。
- 严格的「先冻结探针再读实现」未完全满足（见 §5.1，已披露）。探针断言为行为级、负向对照成立，验收证据成立；是否接受该隔离降级由编排/用户决定（证据本身不依赖实现内部）。
- 未合并、未部署、未改 issue、未 push、未动远端；产物写在验收 worktree，未提交。

---

## 7. 六份产物路径（绝对路径）

1. `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/acceptance-contract.md`
2. `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/precondition-report.md`
3. `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/testing-checklist.md`
4. `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/execution-report.md`
5. `docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/evidence/{post-fix-probe.txt,pre-fix-probe.txt,pytest-full.txt,pytest-affected.txt,negative-diff-scan.txt,fix-diff-stat.txt,fix-diff-src-tests.patch,ci-status.txt}`
6. `docs/patrol/run31-accept583-report.md`（本文件）

（绝对前缀：`/Volumes/Data/orca/workspaces/UShareIPlay/run31-accept583/`）
