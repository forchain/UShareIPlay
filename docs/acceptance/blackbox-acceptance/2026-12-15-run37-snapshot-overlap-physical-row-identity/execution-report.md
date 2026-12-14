# Execution Report — run37 #592 黑盒验收（PR #593 head `2b5b7fd`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run37-blackbox-acceptance-592
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-15 05:50 CST

## Run Summary
- Run status: **PASSED-WITH-DEFERRED**（AC pass 15 / fail 0 / deferred 1，总 16；不阻断合并）
- Round: 第 1 轮验收
- Started at: 2026-12-15 05:44 CST
- Ended at: 2026-12-15 05:55 CST
- Timezone: CST (UTC+08:00)
- Candidate under test: PR #593 head `2b5b7fddaf71ae9ac4b72dee3a78ce7ffa7756c2`（`fix/snapshot-overlap-physical-row-identity`；以 `git archive 2b5b7fd` 解到 `/tmp/run37_accept_work/candidate` 只读运行）
- Pre-fix baseline（负向对照）: `07867f46b7136d12bcb6e0311368ac08a9cab269`（`origin/main`；`git archive 07867f4` 解到 `/tmp/run37_accept_work/prefix`）
- Deployed build at start (remote): pre-fix 生产构建运行中；未部署、未改远端
- Command/interface: `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q`；自写探针 `probes/run37_{snapshot,pipeline,ack_order,differential}_probe.py`；`git`/`gh`/`uvx ruff`；远端 `herdr --machine ushare-play-103 pane list/read/process-info`
- Safety limits: 未合并、未部署、未改 `src/`、未 force push、未 ssh/scp/attach/`pane focus`、未重启远端、未向房间发消息、未投递命令
- Isolation mode: **单 worker degraded isolation**（dispatch 禁止子代理；开发为独立先前 worker；判据取自 PR 公开描述、run36 验收报告 §2 与协调者 dispatch SPEC；判别力由 pre-fix 负向对照保证）
- Agent allocation and closure: 无子代理；本 worker 完成后关闭

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-SHA | TEST-SHA | 被测即 PR #593 候选提交 | passed | §AC-SHA |
| AC-REPRO | TEST-REPRO | pre-fix 负向对照复现原症状 | passed | §AC-REPRO |
| AC-RESIDUAL-1 | TEST-RESIDUAL-1 | 快照探针保留尾部真实新行与 LIVE | passed | §AC-RESIDUAL-1 |
| AC-RESIDUAL-2 | TEST-RESIDUAL-2 | 端到端 down 热力值 74540 | passed | §AC-RESIDUAL-2 |
| AC-回归-1 | TEST-REG1 | 真实旧重叠仍被正确剔除 | passed | §AC-回归-1 |
| AC-回归-2 | TEST-REG2 | up/left 方向行为不变 | passed | §AC-回归-2 |
| AC-回归-3 | TEST-REG3 | 合法重复文本仍被保留 | passed | §AC-回归-3 |
| AC-回归-4 | TEST-REG4 | #589 / #587 不回归 | passed | §AC-回归-4 |
| AC-DIFF | TEST-DIFF | 差分扫描 | passed | §AC-DIFF |
| AC-REG1 | TEST-REG1-FULL | 候选全量 pytest | passed | §AC-REG1 |
| AC-REG2 | TEST-SMOKE-TESTS | 相关回归与冒烟 | passed | §AC-REG2 |
| AC-LINT | TEST-LINT | ruff + compileall | passed | §AC-LINT |
| AC-STARTUP | TEST-STARTUP | 导入/配置加载自检 | passed | §AC-STARTUP |
| AC-CI | TEST-CI | PR #593 CI | passed | §AC-CI |
| AC-SMOKE | TEST-SMOKE-REMOTE | 远端只读冒烟 | passed | §AC-SMOKE |
| AC-E2E | TEST-E2E | 部署后真机端到端 | **deferred** | §AC-E2E |

**计数：pass 15 / fail 0 / deferred 1（总 16）**

## Evidence Sections

### AC-SHA / TEST-SHA
- Purpose: 证明被测代码是 PR #593 候选提交。
- Result: passed
- Execution timestamp: 2026-12-15 05:48 CST
- Manual verification path: `evidence/candidate-binding.txt`
- Observed: PR #593 head、origin 分支 remote、`git archive 2b5b7fd` 三处均为 `2b5b7fddaf71ae9ac4b72dee3a78ce7ffa7756c2`；base `07867f46b7136d12bcb6e0311368ac08a9cab269`；PR body 首行 `Closes #592`。
- Residual risk: 无。

### AC-REPRO / TEST-REPRO
- Purpose: pre-fix 负向对照，证明探针具备判别力。
- Result: passed（复现成立）
- Execution timestamp: 2026-12-15 05:46-05:47 CST
- Manual verification path: `evidence/probe-snapshot-prefix.txt`、`evidence/probe-pipeline-prefix.txt`
- Observed:
  ```text
  # prefix 07867f4
  RESIDUAL-SNAP|reproduced=True|observed=['LIVE', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
  AC-RESIDUAL-2|observed_heat=38987|expected_heat=74540|delta=-35553|counts={'G1': 1, 'G2': 1, 'G3': 1, 'G4': 1, 'G5': 1}|thanks=5
  前缀快照探针：12 passed / 4 failed（AC_RESIDUAL_1_DOWN/RIGHT/带 bounds、AC_REG3_CROSS_SCREEN_REPEAT）
  ```
- Decision: 探针能区分修复前后。
- Residual risk: 无。

### AC-RESIDUAL-1 / TEST-RESIDUAL-1
- Purpose: `previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]`（尾部 `[A,B,C]` 为真实新行）→ 期望保留尾部真实新行与 `LIVE`。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:51 CST
- Manual verification path: `evidence/probe-snapshot-candidate.txt`（16/16 passed）
- Observed:
  ```text
  PASS|AC_RESIDUAL_1_DOWN_NO_BOUNDS|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
  PASS|AC_RESIDUAL_1_RIGHT_NO_BOUNDS|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
  PASS|AC_RESIDUAL_1_DOWN_WITH_BOUNDS_DISTINCT|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
  ```
- 结论：尾部真实新行与 `LIVE` 全部保留；run36 buggy 输出 `['LIVE','E','D','C','B','A']` 已在 prefix 复现、candidate 消失。
- Residual risk: 同文本 + 同几何位移的固有歧义见 §残留风险。

### AC-RESIDUAL-2 / TEST-RESIDUAL-2
- Purpose: 端到端 down 方向热力值从 38987 恢复为 74540。
- Result: passed
- Execution timestamp: 2026-12-15 05:47 CST
- Manual verification path: `evidence/probe-pipeline-candidate.txt`（`6 passed in 0.15s`）
- Observed:
  ```text
  AC-RESIDUAL-2|observed_heat=74540|expected_heat=74540|delta=0|counts={'G1': 2, 'G2': 2, 'G3': 2, 'G4': 1, 'G5': 1}|thanks=8
  AC-RESIDUAL-2-BOUNDS|observed_heat=74540|expected_heat=74540|G1=2 G2=2 G3=2 G4=1 G5=1
  ```
- **口径说明（协调者请阅）**：任务书原文写「修复后必须等于 74540，且 G1/G2/G3 各 critical 1 次（不是 0 次、不是 2 次）」。该文字与 74540 的算术互相矛盾：`74540 = 2*(16666+9999+8888) + 2222 + 1212`，要求 G1/G2/G3 **各处理 2 次**（首屏 1 次 + 当前屏尾部真实新行 1 次），因此实测 critical 计数为 G1/G2/G3 各 **2** 次、感谢消息 8 条。run36 缺陷态（38987）才是各 1 次、感谢消息 5 条；run36 报告 §2 原句「G1/G2/G3 critical 各 1 次而非 2 次」描述的正是缺陷态。本验收按主判据「热力值 74540 + 尾部真实新行未被删除（各处理 2 次）」判 passed，并如实记录该文字口径差异。
- Residual risk: 见 §残留风险（真机 bounds 位移容差未校准）。

### AC-回归-1 / TEST-REG1
- Purpose: 真实旧重叠仍被正确剔除（严格边界匹配路径未破坏；带 bounds 位移路径也有效）。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:51 CST
- Manual verification path: `evidence/probe-snapshot-candidate.txt`、`evidence/probe-pipeline-candidate.txt`
- Observed:
  ```text
  PASS|AC_REG1_DOWN_STRICT_BOUNDARY|observed=['E', 'D', 'C', 'B', 'A']
  PASS|AC_REG1_UP_STRICT_BOUNDARY|observed=['A', 'B', 'C', 'D', 'E', 'F']
  PASS|AC_REG1_LEFT_STRICT_BOUNDARY|observed=['A', 'B', 'C', 'D', 'E', 'F']
  PASS|AC_REG1_DOWN_BOUNDS_SHIFTED_OVERLAP|observed=['live', 'ANCHOR', 'B', 'A']
  PASS|AC_REG1_RIGHT_BOUNDS_SHIFTED_OVERLAP|observed=['live', 'ANCHOR', 'B', 'A']
  PASS|AC_REG1_DOWN_BOUNDS_TAIL_OVERLAP_HEAD_REPEAT|observed=['live', 'X', 'B', 'A', 'B', 'A']
  PASS|AC_REG1_DOWN_BOUNDS_DOUBLE_REPEAT|observed=['live', 'X', 'C', 'B', 'A', 'C', 'B', 'A']
  AC-REG1-STRICT|observed_heat=12345|GIFT_count=1|thanks=1
  AC-REG1-BOUNDS|observed_heat=12345|GIFT_count=1|live_count=1
  ```
- Residual risk: 无 bounds 时不再做文本兜底去重（见 §残留风险）。

### AC-回归-2 / TEST-REG2
- Purpose: `up`/`left` 行为不变。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:51 CST
- Manual verification path: `evidence/probe-snapshot-candidate.txt`、`evidence/diff-scan.patch`
- Observed: up/left 无重叠、严格边界、非边界重复用例全部通过；差分扫描中 `UP_STRICT_OVERLAP`、`LEFT_STRICT_OVERLAP`、`UP_NO_OVERLAP`、`LEFT_NO_OVERLAP`、`AMBIG_UP_REPEAT` 输出与 prefix 完全一致。
- Residual risk: 无。

### AC-回归-3 / TEST-REG3
- Purpose: 合法重复文本仍被保留。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:51 CST
- Manual verification path: `evidence/probe-snapshot-candidate.txt`、`evidence/probe-pipeline-candidate.txt`
- Observed:
  ```text
  PASS|AC_REG3_SAME_SCREEN_DUP_DOWN|observed=['Carol', 'G', 'G']
  PASS|AC_REG3_SAME_SCREEN_DUP_UP|observed=['G', 'G', 'Carol']
  PASS|AC_REG3_CROSS_SCREEN_REPEAT|observed=['X', 'G', 'G', 'D', 'Carol', 'G']
  AC-REG3-SAME-SCREEN|observed_heat=24690|GIFT_count=2|thanks=2
  AC-REG3-CROSS-BATCH|observed_heat=24690|GIFT_count=2
  ```
- Residual risk: 无。

### AC-回归-4 / TEST-REG4
- Purpose: #589 同批礼物去重与 #587 受理确认顺序不回归。
- Result: passed
- Execution timestamp: 2026-12-15 05:47 CST
- Manual verification path: `evidence/probe-pipeline-candidate.txt`、`evidence/probe-ack-candidate.txt`、`evidence/pytest-related-candidate.txt`
- Observed:
  ```text
  AC-REG1-STRICT|observed_heat=12345|GIFT_count=1|thanks=1       # 同批重叠礼物只派发一次（#589）
  PASS|AC_REG4_ACK_BEFORE_PLAY_NEXT|order=['screen', 'play_next']  # #587
  ```
  既有 `tests/test_next_command_acknowledgement.py` 包含在相关 9 文件 `127 passed` 中。
- Residual risk: 无。

### AC-DIFF / TEST-DIFF
- Purpose: 差分扫描确认只改变应改变的行为。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:51 CST
- Manual verification path: `evidence/diff-prefix.txt`、`evidence/diff-candidate.txt`、`evidence/diff-scan.patch`
- Observed: 16 case 公共入口输出逐行 diff，仅 4 个 case 发生变化：
  ```text
  CROSS_SCREEN_REPEAT_NO_OVERLAP: ["X","G","D","Carol","G"] → ["X","G","G","D","Carol","G"]   # 修复合法重复被文本兜底误删
  RESIDUAL_DOWN_NO_BOUNDS:        ["LIVE","E","D","C","B","A"] → ["LIVE","C","B","A","E","D","C","B","A"]  # AC-RESIDUAL-1
  RESIDUAL_RIGHT_NO_BOUNDS:       ["LIVE","E","D","C","B","A"] → ["LIVE","C","B","A","E","D","C","B","A"]  # AC-RESIDUAL-1
  DOWN_APPEND_LIVE_NO_BOUNDS:     ["live","ANCHOR","B","A"] → ["live","B","A","ANCHOR","B","A"]  # 无 bounds 时移除文本兜底→保守保留全部当前行
  ```
  其余 strict 四方向、同屏重复、AMBIG、up/left、带 bounds 的 append-live、bounds tail/head repeat 全部与 prefix 一致。
- Analysis: 4 处变化均可追溯到 #592 修复意图；其中 `DOWN_APPEND_LIVE_NO_BOUNDS` 是无 bounds 保守策略的取舍（无物理位置证据时不再按文本猜重叠），有 bounds 的同形场景输出未变。
- Residual risk: 无 bounds 路径重复收集风险见 §残留风险。

### AC-REG1 / TEST-REG1-FULL
- Purpose: 候选全量 pytest。
- Result: passed
- Execution timestamp: 2026-12-15 05:48-05:55 CST
- Manual verification path: `evidence/pytest-full-candidate.txt`
- Observed: `3281 passed in 296.98s (0:04:56)`，`PYTEST_EXIT=0`（较 run36 全量 3276 增加 PR #593 新增/更新测试 5 条）。
- Residual risk: 无。

### AC-REG2 / TEST-SMOKE-TESTS
- Purpose: 相关回归与冒烟。
- Result: passed
- Execution timestamp: 2026-12-15 05:47-05:48 CST
- Manual verification path: `evidence/pytest-related-candidate.txt`、`evidence/pytest-smoke-candidate.txt`、`evidence/probe-*.txt`
- Observed:
  - 相关 9 文件（`test_backfill_gift_receive_dedup.py`、`test_chat_backfill_dedup.py`、`test_backfill_anchor_log_level.py`、`test_gesture_handler.py`、`test_next_command_acknowledgement.py`、`test_message_content_gift.py`、`test_app_handler_ui_delegates.py`、`test_qq_music_playlist_info.py`、`test_qqmusic_ui_driver.py`）：**127 passed in 3.50s**（exit 0）。
  - 冒烟 9 文件（#587 链路 + QQ 音乐滚动 + 补漏去重）：**145 passed in 4.81s**（exit 0）。
  - 自写探针：snapshot 16/16、pipeline 6 passed、ack 1/1。
- Residual risk: 无。

### AC-LINT / TEST-LINT
- Result: passed
- Execution timestamp: 2026-12-15 05:48 CST
- Manual verification path: `evidence/ruff-compileall.txt`
- Observed: `uvx --python 3.13 --isolated ruff check --select F,E9 src/.../gesture_handler.py tests/test_backfill_gift_receive_dedup.py` → `All checks passed!`（`RUFF_EXIT=0`）；`python -m compileall -q src` → `COMPILEALL_EXIT=0`。
- Residual risk: 无。

### AC-STARTUP / TEST-STARTUP
- Result: passed
- Execution timestamp: 2026-12-15 05:48 CST
- Manual verification path: `evidence/startup-selfcheck.txt`
- Observed:
  ```text
  import ushareiplay.__main__ ok; run callable: True
  config load ok; top-level keys: ['appium', 'commands', 'device', 'llm', 'logging', 'lyrics', 'old_song_filter', 'qq_music', 'sleep', 'soul']
  STARTUP_EXIT=0
  ```
- Residual risk: 无。

### AC-CI / TEST-CI
- Result: passed
- Execution timestamp: 2026-12-15 05:48 CST
- Manual verification path: `evidence/negative-diff-scan.txt`
- Observed: head `2b5b7fd`；`Test` = COMPLETED/SUCCESS（started 2026-12-14T21:32:46Z，completed 21:38:13Z）；`mergeStateStatus=CLEAN`、`mergeable=MERGEABLE`。
- Residual risk: 无。

### AC-SMOKE / TEST-SMOKE-REMOTE
- Result: passed
- Execution timestamp: 2026-12-15 05:48:37 CST
- Manual verification path: `evidence/smoke-remote.txt`
- Observed: `herdr machine list` 可达；`w1:pB` 进程 `bash ./run.sh` / `uv run ushareiplay` / `.venv/bin/python3 ... ushareiplay` 存活；`pane read w1:pB --lines 12` 最新日志 `12-15 05:47:43 [I]send_playing_message:123 - Hidden "Gentle Thunder Rolls By..."`（读取 05:48:37，心跳新鲜）；`w1:p1` Appium 进程存活。远端仍运行 pre-fix 生产构建。
- Residual risk: 无（本轮未部署，远端行为不变）。

### AC-E2E / TEST-E2E — 真机端到端（**deferred**）
- Result: deferred（`external_dependency_gap`：需部署候选 + 真实房间/设备；本轮边界禁止部署/改远端/操作房间，**未伪造通过**）
- 已做的冒烟覆盖：本地离线端到端 pipeline 探针 6 passed（无 bounds 与带 bounds）；相关/冒烟 pytest 127+145 passed；远端只读服务健康冒烟；AC-RESIDUAL-1/2 与 AC-回归-1/2/3/4 全过。
- 部署后补验方案（由部署节点执行）：
  1. 部署候选（`2b5b7fd` 或其后继）到 `ushare-play-103`，记录构建 SHA/启动时间。
  2. 真实房间触发 `chat_backfill` 且窗口内有带热力值礼物公告；在主日志检索：
     ```bash
     grep -nE "Heat contribution received from user '.*': \+[0-9]+ heat|handle_gift_receive:.*status after gift/heat|cumulative_heat" ~/github.com/forchain/logs/UShareIPlay.log
     ```
     核对同一 `chat_backfill` 会话内同一 `+N heat` 只出现 1 次、`cumulative_heat` 增量等于公告值之和、`chat.log` 对应行不重复。
  3. 同一用户连续两次相同礼物/公告（后台注入用静默前缀 `/`，不发公屏），确认两次都记、`cumulative_heat` 累加两次。
  4. 扫描途中尾部追加实时消息（严格边界不命中）的真实场景下，确认尾部真实新礼物行不丢（热力值不少记）、旧重叠不重复派发。
  5. 观察真机 `message_content` 节点 `bounds` 像素位移是否落在 `expected_shift ± max(4, expected_shift // 5)` 内；若快照缺 bounds 或位移偏差超容差，确认是否出现 #589 方向重复收集并记录。
  6. 放行标准：2-4 全过且 5 仅记录观察；任一失败回滚。
- Residual risk: 见 §残留风险。

## 未验证与残留风险
1. **真机 bounds 位移未校准（deferred）**：离线探针按 `expected_shift = (ey - sy)` 构造 bounds；真机 Soul `message_content` 节点在 300ms swipe 后的实际滚动像素位移是否等于触摸位移、页源是否始终带 bounds，本轮无部署环境无法验证。若不一致导致候选位移被容差过滤，`down`/`right` 严格边界不命中时会退回「保留全部当前行」——方向是重复收集（#589 多记方向）而非少记。
2. **无 bounds 快照保守策略**：移除文本兜底后，无 bounds 时严格边界未命中不再去重，可能重复收集旧重叠行（差分扫描 `DOWN_APPEND_LIVE_NO_BOUNDS` 已明确显示 `["live","ANCHOR","B","A"] → ["live","B","A","ANCHOR","B","A"]`）。生产 Android page_source 预期带 bounds；合成/裁剪页源需注明此限制。
3. **同文本 + 同几何位移固有歧义**：真实新行文本与上一屏头段相同且其 bounds 位移恰好等于本次滑动位移时，纯 bounds 仍无法区分为旧重叠（fix report 已自述）；未引入节点 id/index/持久行号。
4. **严格边界仍为文本匹配**：`current[-size:] == previous[:size]` 等路径保留原语义；边界完全相等但无真实重叠的理论场景仍可能被文本误判。
5. **共享 helper 其他调用方**：QQ 音乐滚动路径已由相关测试与冒烟覆盖（`test_music_adapter_tab_navigation.py`、`test_qqmusic_ui_driver.py`、`test_qq_music_playlist_info.py`）；`luck_pack_driver.py` 不调用该 helper。真机 QQ 音乐长列表滚动未单独验证。
