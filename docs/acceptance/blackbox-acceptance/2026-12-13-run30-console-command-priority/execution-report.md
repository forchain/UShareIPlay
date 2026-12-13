# Execution Report — run30 #582 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run30-blackbox-acceptance-584
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-13 22:53 CST

## Run Summary
- Run status: **PASS**（第 3 轮独立复验通过；R1/R2 用户可见缺陷已消除。上一轮 FAIL 判定保留在下方证据矩阵与 §AC-R1 / §AC-R2 历史中）
- Started at: 2026-12-13 22:45 CST
- Ended at: 2026-12-13 23:06 CST
- Timezone: CST (UTC+08:00)
- Command/interface: `PYTHONPATH=src .venv/bin/python probes/run30_blackbox_probe.py`；`... probes/run30_risk_probe.py`；`pytest -q`；`git diff`；`gh pr view`
- Environment/account scope: worktree HEAD `a8e88f0`（PR #584）；pre-fix `149e1f4`；本机只读
- Safety limits: 未合并、未部署、未改 `src/`、未 force push、未触碰远端
- Isolation mode: 单 worker 独立实现探针（degraded isolation：验收与实现读取在同一会话；证据由自写探针与负向对照保证，不依赖开发者单测）
- Agent allocation and closure: 无子代理；本 worker 完成后关闭

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-A1 | TEST-A1 | 事件批次让出 | passed | §AC-A1 |
| AC-A2 | TEST-A2 | 只路由不执行/不丢不重 | passed | §AC-A2 |
| AC-A3 | TEST-A3 | operator 优先 + FIFO | passed | §AC-A3 |
| AC-A4 | TEST-A4 | 长命令让回 | passed | §AC-A4 |
| AC-A5 | TEST-A5 | 座位重扫 abort | passed | §AC-A5 |
| AC-A6 | TEST-A6 | 公屏发送让位 | passed | §AC-A6 |
| AC-A7 | TEST-A7 | 房名待写让位 | passed | §AC-A7 |
| AC-A8 | TEST-A8 | `!stop` 不回归 | passed | §AC-A8 |
| AC-R1 | TEST-R1 | 让出不得被当失败渲染/上报 | **failed** | §AC-R1 |
| AC-R2 | TEST-R2 | 普通发言只能延迟不能丢 | **failed** | §AC-R2 |
| AC-REPRO | TEST-REPRO | 负向对照 | passed | §AC-REPRO |
| AC-REG1 | TEST-REG1 | 全量回归 | passed | §AC-REG1 |
| AC-REG2 | TEST-REG2 | 冒烟 | passed | §AC-REG2 |
| AC-DIFF | TEST-DIFF | 差分负面扫描 | passed | §AC-DIFF |
| AC-CI | TEST-CI | PR CI | passed | §AC-CI |
| AC-PROD | TEST-PROD | 部署后 24h | deferred | §AC-PROD |

## Evidence Sections

### AC-A1 / TEST-A1
- Purpose: 控制台输入在事件批次中途到达时，批次在下一个事件边界让出并路由。
- Result: passed
- Execution timestamp: 2026-12-13 22:49 CST
- External system/location: 离线 EventManager 接缝（自写事件模块）
- Manual verification path: `PYTHONPATH=src .venv/bin/python docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/probes/run30_blackbox_probe.py`
- Identifiers: `PASS|AC-A1`
- Observed fields: `executed=['chat_messages'] triggered=1 input_pending=False queued=['/skip']`
- Expected fields: 只执行第一个事件；输入已搬进命令队列
- Pass/fail basis: 全部相等
- Residual risk: 生产批次时长大于离线模拟，但结构性差异（批次内是否检查输入）已被负向对照证实

### AC-A2 / TEST-A2
- Purpose: 搬运只路由不执行、不丢不重。
- Result: passed
- Observed: `routed=1 queued=['/skip'] second_route=0 pending=False screen=['[人工] hello']`
- Pass/fail basis: 命令只入队一次，公屏文本只发一次，二次路由不重复搬运。

### AC-A3 / TEST-A3
- Purpose: operator 来源优先，同来源 FIFO。
- Result: passed
- Observed: `cross_source=['/skip', '/info', ':timer batch', ':screen reply'] same_source_fifo=['/skip-one', '/skip-two', ':timer batch']`
- Pass/fail basis: console/agent_spool 排到批量/定时命令之前；同来源顺序不变。

### AC-A4 / TEST-A4
- Purpose: 非 operator 长命令在 operator 输入已到达时让回队列。
- Result: passed
- Observed: `deferred=(0,0) size_after=0 resumed=(1,1) operator=(1,1) received=['/skip']`
- Pass/fail basis: 首次不执行且队列保留；pending 清除后只执行一次；operator 自身不被挡回。

### AC-A5 / TEST-A5
- Purpose: 座位重扫在步骤边界中止，半份扫描不进入 ledger。
- Result: passed
- Observed: `before_lock=(result=False,expanded=False,scrolls=[]) mid_scan=(result=False,apply_calls=0,collapsed=1,scrolls=[0, 0])`
- Pass/fail basis: 取锁前 pending 直接返回；扫描中 pending 时 apply 0 次且面板收起、滚动复位。

### AC-A6 / TEST-A6
- Purpose: `send_message` 在 UI 调用前让位。
- Result: passed
- Observed: `result={'error': 'deferred: operator command pending'} ui_calls=[]`
- Pass/fail basis: 返回 deferred，且 `switch_to_app` / 元素等待均未调用。

### AC-A7 / TEST-A7
- Purpose: 房名待写在 pending 时 skipped，草稿保留。
- Result: passed
- Observed: `result={'skipped': True, 'reason': 'operator_pending'} draft_kept='晚安'`
- Pass/fail basis: 不碰 drawer driver；草稿未清空。

### AC-A8 / TEST-A8
- Purpose: `!stop` / `!start` 同步即时性不回退。
- Result: passed
- Observed: `sync_stop=True paused_blocks_drain=True meta_only_retains=True(retained=['/skip']) pause_precedes_input=True`
- Pass/fail basis: 同步暂停、暂停时不消费、meta-only 保留普通命令、暂停检查先于输入让出。

### AC-R1 / TEST-R1
- Purpose: 操作员让出不得被调用方当失败渲染/上报。
- Result: **failed**
- Execution timestamp: 2026-12-13 23:04 CST
- Command: `PYTHONPATH=src .venv/bin/python docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/probes/run30_risk_probe.py`
- Observed:
  ```text
  DEFECT|R1a find_owner_seat={'error': 'deferred: operator command pending'} rendered='Failed to apply for seat, because deferred: operator command pending' | accompany_user={'error': 'deferred: operator command pending'} rendered='Failed to apply for seat, because deferred: operator command pending'
  DEFECT|R1b after-create warnings=['Failed to seat owner: deferred: operator command pending', ...]
  ```
- Pass/fail basis: `:seat` / `:seat 3` 的 deferred 被套入 `config.yaml:593` 的 error_template 并广播到房间；建房后消费 `find_owner_seat` 打出 WARNING。均为新引入的用户可见错误。
- Residual risk: 若 operator 输入恰在命令执行期间到达，用户会看到「Failed to apply for seat, because deferred: operator command pending」。

### AC-R2 / TEST-R2
- Purpose: 普通公屏发言只能被延迟，不能被吞。
- Result: **failed**
- Execution timestamp: 2026-12-13 23:04 CST
- Observed:
  ```text
  DEFECT|R2a normal utterance result={'error': 'deferred: operator command pending'} recorded_as_own=False retry_store=False ui_calls=[]
  DEFECT|R2b same-batch send observations=[('[人工] hello1', True), ('[人工] hello2', False)]
  DEFECT|R2c non-meta input retained in input_queue during command execution = 1
  ```
- Pass/fail basis: pending 时普通欢迎/回复返回 deferred 且无重试/重排，直接丢失；同批 `hello1` 发送时判据已为真；`/skip` 在命令执行期间持续留在 `input_queue`，使整个命令期间的公屏输出都被抑制。
- Residual risk: 长命令执行中输入 `/skip` 时，命令后续的欢迎/邀请/播报/回复会被吞。

### AC-REPRO / TEST-REPRO
- Purpose: 同一探针在 pre-fix 源码上复现原症状，证明探针能区分修复前后。
- Result: passed（负向对照成立）
- Execution timestamp: 2026-12-13 22:50 CST
- Command: `PYTHONPATH=/Volumes/Data/github.com/forchain/UShareIPlay/src .venv/bin/python .../run30_blackbox_probe.py`
- Observed:
  ```text
  REPRO|AC-A1|pre-fix symptom reproduced: executed=['chat_messages', 'party_setting_button'] input_still_pending=1 queued=[]
  SKIP|AC-A2|route_pending_input API absent (pre-fix)
  FAIL|AC-A3|cross_source=[':timer batch', ':screen reply', '/skip', '/info'] ...
  FAIL|AC-A4|deferred=(1,1) ... received=['/skip']
  SKIP|AC-A5|SeatObservationService.has_pending_input API absent (pre-fix)
  FAIL|AC-A6|result={'error': 'cannot find input box entry, might be in loading'} ui_calls=['switch_to_app', 'is_interrupted', 'try_find_element', 'wait_for_element_clickable']
  SKIP|AC-A7|RoomProfileManager.has_pending_input API absent (pre-fix)
  PASS|AC-A8|...
  SUMMARY|total=8|passed=1|repro=1|failed=3|skipped=3
  ```
- Pass/fail basis: pre-fix 批次跑完两个事件且输入滞留（层 A 原症状）；严格 FIFO（层 B）；send_message 直接碰 UI（层 C 待发取消缺失）。

### AC-REG1 / TEST-REG1
- Purpose: 全量测试回归。
- Result: passed
- Command: `PYTHONPATH=src .venv/bin/python -m pytest -q`
- Observed: `3237 passed in 287.35s (0:04:47)`，exit 0
- Evidence: evidence/pytest-full.txt

### AC-REG2 / TEST-REG2
- Purpose: 8 文件冒烟（进出房、座位、命令、播放、歌单、配置）。
- Result: passed
- Observed: `112 passed in 2.10s`
- Evidence: evidence/pytest-smoke-surfaces.txt

### AC-DIFF / TEST-DIFF
- Purpose: 差分负面扫描。
- Result: passed
- Observed: 仅 7 个 src + 5 个 tests 文件；新增日志全部在行为触发路径（abort / debug）；无 `print`/`pdb`；无 `logging.disable`/`setLevel`/双轨开关/环境变量回退；无「麦位」术语误用；新增 `except` 均有明确处理。
- Evidence: evidence/negative-diff-scan.txt

### AC-CI / TEST-CI
- Purpose: PR 检查。
- Result: passed
- Observed: `Test` = COMPLETED/SUCCESS；`mergeStateStatus` = CLEAN；head = `a8e88f0`
- Evidence: PR #584

### AC-PROD / TEST-PROD
- Purpose: 部署后真机 24h 生产效果。
- Result: deferred
- Why: 远端仍运行 pre-fix 构建；本轮不向生产注入控制台命令，也不能离线复现真实 Appium 长批次与真机 chat.log。
- Manual verification path: 部署任务在部署后按 `docs/patrol/run30-acceptance-report.md` §部署后复核执行。
- Threshold: `/skip` 的 `_console_input` → `console message added to queue` 目标 < 5s（硬上限：下一个阻塞步骤之前）；长流程释放锁后 `command:skip` 立即 acquired；abort 后无对应 `Entered message` / `Topic updated` / 邀请落库，chat.log 无该条；队列含 timer 长命令时 skip 先执行。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-13 22:50 | TEST-REPRO | pre-fix 探针在 A5/A7 构造参数缺失 | test_defect（预期） | 探针加入能力探测，缺失时 SKIP | 完成并输出 SUMMARY | resolved |
| 2026-12-13 22:50 | TEST-REPRO | pre-fix `send_message` 需要更多 UI 属性 | expected behavior | 记录 ui_calls 并判 FAIL | 无需重试 | resolved |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 22:45 CST | Testing Agent | 读取巡检报告与 PR diff | 契约 | done | PR #584 |
| 22:47 CST | Testing Agent | 启动全量 pytest | TEST-REG1 | running | pytest-full.txt |
| 22:49 CST | Testing Agent | 运行自写探针 @ fix | AC-A1..A8 | 8/8 PASS | probe-output-fixed.txt |
| 22:50 CST | Testing Agent | 运行自写探针 @ pre-fix | AC-REPRO | 症状复现 | probe-output-prefix.txt |
| 22:52 CST | Testing Agent | 全量 / 冒烟 / 差分 | REG/DIFF | PASS | evidence/* |
| 22:53 CST | Testing Agent | 检查 CI | AC-CI | SUCCESS/CLEAN | PR #584 |
| 23:04 CST | Testing Agent | 运行 R1/R2 风险探针 | AC-R1/AC-R2 | **DEFECT 复现** | risk-probe-output.txt |
| 23:05 CST | Testing Agent | 复核调用方与丢消息路径 | R1/R2 | 证据链闭合 | seat.py / command use_cases / message_dispatch |

## Final Decision
- Accepted: AC-A1..A8、AC-REPRO、AC-REG1/2、AC-DIFF、AC-CI（offline）
- Failed: **AC-R1、AC-R2**（新引入的用户可见缺陷，阻塞合并/部署）
- Blocked/reopened: R1/R2 相关实现与调用方（修复后需复验）
- Skipped force majeure: 0
- Deferred: AC-PROD（真机 24h，部署后复核）；真机时延 < 30s、30 分钟 soak、取消后不落库的日志判据 → **未验证（需部署后确认）**
- Open development demands:
  1. R1：让出返回非 error 的显式 deferred；`DispatchCommand` 不渲染/不广播；`_after_party_created` 不打 WARNING，改为后续重试。
  2. R2：收窄 `send_message` 守卫，普通发言延迟/补发而非丢弃；命令回显/回复/欢迎/邀请/播报不受影响。
  3. 两条均需新增回归测试并通过本轮 R1/R2 探针复验。
- Residual risk:
  1. 生产事件批次包含真实 Appium 同步调用，离线以 0.2s 模拟；结构差异已由负向对照证实，但绝对时延需部署后实测。
  2. `_resolve_usernames` 的名片探测循环内部没有检查点（与巡检 §7.5.2 的步骤边界口径一致）；若将来名片探测变慢，单步让出粒度可能仍受其影响。
  3. `send_message` 的全局守卫在 R2 修复前会持续吞掉正常发言；本条已判 failed，不是「可接受残留」。
- User follow-up required: **不要合并、不要部署、不要关闭 #582**；把 R1/R2 退回同一 worktree 的同一 worker，修复后重新验收。

## 第 3 轮复验结论

- 复验报告：[reverification-round3.md](reverification-round3.md)（复验 head `4d84855`，证据提交 `4d84855`）。
- 裁决：**PASS（离线独立复验）**；核心 8 项 8/8 PASS、R1_defect=0 / R2_defect=0、契约探针 7/7 PASS、全量 `pytest` 3248 passed。
- 本报告顶部 Run status 已由 FAIL 更新为 PASS；§AC-R1 / §AC-R2 的 FAIL 记录与 Final Decision 为上一轮历史，保留不删除。
- 3 条真机判据仍为 deferred（真机时延 <30s、30–60min 跨整点 soak、取消后不落库），由部署节点复核；部署与复核记录见 `docs/patrol/run30-deploy-report.md`。
