# run37 黑盒验收报告（#592 快照重叠按物理行身份消歧 / PR #593 head `2b5b7fd`）

- 主控 task：`task_0f61757aad9a`；阶段：run37 验收（dispatch `ctx_2491fd1ea96c`）。
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run37-accept`（独立 worktree，验收只读）；候选源码 `git archive 2b5b7fd` → `/tmp/run37_accept_work/candidate`；pre-fix 负向对照 `git archive 07867f4` → `/tmp/run37_accept_work/prefix`。
- 被测对象：PR **#593** `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592)`
  - head：`2b5b7fddaf71ae9ac4b72dee3a78ce7ffa7756c2`（`origin/fix/snapshot-overlap-physical-row-identity` 一致）；base：`07867f46b7136d12bcb6e0311368ac08a9cab269`；PR 首行 `Closes #592`。
  - 修复报告：`docs/patrol/run37-fix-report.md`（commit `2b5b7fd`）。
  - 改动：`gesture_handler.py` 移除 down/right 文本兜底，新增 `_parse_bounds` / `_kept_row_indices` 按 bounds 位移对齐物理行；无 bounds 保守保留全部当前行；`tests/test_backfill_gift_receive_dedup.py` 补充 bounds/残差用例。
- 方法：单 worker 黑盒只读验收；自写独立探针 `probes/run37_{snapshot,pipeline,ack_order,differential}_probe.py`（不采信修复 worker 自述）；候选全量/相关/冒烟/lint/启动自检；prefix vs candidate 差分扫描；远端仅 `herdr pane list/read/process-info` 只读观测。
- 解释器：`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3）。
- 产物目录：`docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/`（`acceptance-contract.md` v1.0、`testing-checklist.md`、`precondition-report.md`、`execution-report.md`、`probes/`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed（passed-with-deferred；不阻断合并）** |
| AC 计数 | **pass 15 / fail 0 / deferred 1（总 16）**；仅 **AC-E2E**（真机部署后）deferred |
| AC-RESIDUAL-1（快照探针） | **passed**：`down`/`right` 无 bounds 与 `down` 带 bounds 均观测 `['LIVE','C','B','A','E','D','C','B','A']`（保留尾部真实新行与 LIVE）；prefix 复现 buggy `['LIVE','E','D','C','B','A']` |
| AC-RESIDUAL-2（端到端 down 热力值） | **passed**：实测 **74540**（期望 74540；run36/prefix 实测 38987，少记 35553）；G1/G2/G3 各处理 2 次（首屏 1 + 尾部真实新行 1）、G4/G5 各 1 次、感谢消息 8 条；带 bounds 变体同样 74540 |
| AC-回归-1（真实旧重叠剔除） | **passed**：四方向严格边界 + 带 bounds 位移旧重叠（含头尾同形重复）均正确剔除；端到端重叠礼物只派发一次（heat 12345） |
| AC-回归-2（up/left 不变） | **passed**：差分扫描与 prefix 逐行一致 |
| AC-回归-3（合法重复保留） | **passed**：同屏 down/up、跨屏合法重复、端到端同屏两礼物 heat=24690、跨批两次 heat=24690 |
| AC-回归-4（#589 / #587 不回归） | **passed**：同批重叠礼物只派发一次（heat 12345/GIFT=1）；`AC_REG4_ACK_BEFORE_PLAY_NEXT order=['screen','play_next']`；既有 `test_next_command_acknowledgement.py` 通过 |
| 差分扫描 | **passed**：16 case 逐行 diff 仅 4 处变化，均可追溯到 #592 意图（RESIDUAL down/right、跨屏合法重复、无 bounds append-live 保守保留）；其余 strict/up/left/同屏重复/带 bounds 全部一致 |
| 全量 pytest | **3281 passed**（296.98s，exit 0；`evidence/pytest-full-candidate.txt`） |
| 相关/冒烟 pytest | 相关 9 文件 **127 passed**；冒烟 9 文件 **145 passed**；自写探针 snapshot **16/16**、pipeline **6 passed**、ack **1/1** |
| pre-fix 负向对照 | prefix snapshot 12/16（4 条失败均 RESIDUAL/跨屏真实重复）；prefix pipeline 2 failed/4 passed（heat 38987、thanks=5）；探针判别力成立 |
| 静态/启动自检 | ruff `F,E9` All checks passed；compileall exit 0；导入 + 配置加载 ok（exit 0） |
| 差分负面扫描 | 仅 `gesture_handler.py` + `test_backfill_gift_receive_dedup.py` + `docs/patrol/run37-fix-report.md`；新增 src 行无日志噪音/兼容层/getattr/print/TODO |
| PR CI | head `2b5b7fd`；`Test` SUCCESS（2026-12-14T21:38:13Z）；mergeState CLEAN / MERGEABLE |
| 远端只读冒烟 | pre-fix 构建健康：w1:pB `bash ./run.sh`/`uv run ushareiplay` 存活，日志心跳 05:47:43（读取 05:48:37）；w1:p1 Appium 存活；本轮未改远端 |
| **是否可进入 squash 合并 + 部署** | **可以**（AC fail 0；AC-E2E 待部署后按 §4 方案补验） |

> 一句话：**PR #593 移除了 `down`/`right` 文本兜底，改用 bounds 位移对齐物理行；AC-RESIDUAL-1/2 均已复现并修复（热力值 74540、尾部真实新行保留），AC-回归-1/2/3/4、差分扫描、相关/冒烟/静态/CI/远端冒烟全绿；仅真机部署后端到端（含 bounds 位移实测）deferred，总判定 passed-with-deferred，不阻断合并。**

---

## 1. AC 清单与结果（16 条）

| AC | 描述 | 方法/证据 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC-SHA | 被测构建 = PR #593 `2b5b7fd` | `evidence/candidate-binding.txt` | PR head = branch = archive = `2b5b7fd`；首行 `Closes #592` | 三处一致；首行 `Closes #592` | **pass** |
| AC-REPRO | pre-fix 同口径复现原症状（探针判别力） | `evidence/probe-snapshot-prefix.txt` / `probe-pipeline-prefix.txt` | prefix 复现少记/误删 | snapshot 丢尾部块；heat=38987（少记 35553） | **pass** |
| AC-RESIDUAL-1 | 快照探针保留尾部真实新行与 LIVE | `probes/run37_snapshot_probe.py` → `evidence/probe-snapshot-candidate.txt` | `['LIVE','C','B','A','E','D','C','B','A']` | down/right 无 bounds + down 带 bounds 均一致 | **pass** |
| AC-RESIDUAL-2 | 端到端 down 热力值 74540 | `probes/run37_pipeline_probe.py` → `evidence/probe-pipeline-candidate.txt` | heat=74540；尾部真实新行不丢 | heat=74540；G1/G2/G3 各 2 次、G4/G5 各 1 次、thanks=8（口径见 §2） | **pass** |
| AC-回归-1 | 真实旧重叠仍被正确剔除 | snapshot + pipeline 探针 | 严格边界四方向 + bounds 位移旧重叠只收集新行；重叠礼物单次派发 | 16/16 snapshot；端到端 heat=12345/GIFT=1 | **pass** |
| AC-回归-2 | `up`/`left` 行为不变 | snapshot + 差分扫描 | 与 prefix 输出逐行一致 | strict/no-overlap/non-boundary repeat 全部一致 | **pass** |
| AC-回归-3 | 合法重复文本仍被保留 | snapshot + pipeline 探针 | 同屏/跨屏/跨批重复均保留处理 | 同屏 down/up 保留；跨屏保留；端到端 heat=24690/GIFT=2 | **pass** |
| AC-回归-4 | #589 / #587 不回归 | pipeline + ack 探针 + 相关测试 | 同批重叠礼物单次派发；确认先于 play_next | GIFT_count=1；`order=['screen','play_next']` | **pass** |
| AC-DIFF | 差分扫描只改变应改变的行为 | `probes/run37_differential_probe.py` → `evidence/diff-scan.patch` | 仅 #592 相关输出变化 | 16 case 仅 4 处预期变化；其余一致 | **pass** |
| AC-REG1 | 候选全量 pytest | `evidence/pytest-full-candidate.txt` | 全量 passed、0 failed、exit 0 | **3281 passed in 296.98s**，PYTEST_EXIT=0 | **pass** |
| AC-REG2 | 相关回归与冒烟 | `evidence/pytest-related-candidate.txt` / `pytest-smoke-candidate.txt` / `probe-*.txt` | 全部 passed | 相关 127 passed；冒烟 145 passed；snapshot 16/16、pipeline 6 passed、ack 1/1 | **pass** |
| AC-LINT | ruff + compileall | `evidence/ruff-compileall.txt` | All checks passed；compileall exit 0 | RUFF_EXIT=0；COMPILEALL_EXIT=0 | **pass** |
| AC-STARTUP | 导入/配置加载自检 | `evidence/startup-selfcheck.txt` | 导入 + config load ok | 导入 ok；10 个顶层键；STARTUP_EXIT=0 | **pass** |
| AC-CI | PR #593 CI | `evidence/negative-diff-scan.txt` | Test SUCCESS / CLEAN | Test COMPLETED/SUCCESS；CLEAN / MERGEABLE | **pass** |
| AC-SMOKE | 远端只读基本功能冒烟（pre-fix） | `evidence/smoke-remote.txt` | 服务存活、日志更新 | 进程存活、日志 05:47:43、Appium 存活 | **pass** |
| AC-E2E | 部署后真机端到端（真实 bounds 位移 / 长时窗口） | 需部署候选 + 真实房间/设备 | 同批礼物一次、真连发两次、尾部新行不丢 | 未部署，未伪造 | **deferred** |

**计数：pass 15 / fail 0 / deferred 1（总 16）**

---

## 2. AC-RESIDUAL 修复验证与口径说明

### AC-RESIDUAL-1 / 2 实测

```text
# prefix 07867f4（修复前）
RESIDUAL-SNAP|reproduced=True|observed=['LIVE', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
AC-RESIDUAL-2|observed_heat=38987|expected_heat=74540|delta=-35553|counts={'G1': 1, 'G2': 1, 'G3': 1, 'G4': 1, 'G5': 1}|thanks=5

# candidate 2b5b7fd（修复后）
PASS|AC_RESIDUAL_1_DOWN_NO_BOUNDS|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
PASS|AC_RESIDUAL_1_RIGHT_NO_BOUNDS|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
PASS|AC_RESIDUAL_1_DOWN_WITH_BOUNDS_DISTINCT|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
AC-RESIDUAL-2|observed_heat=74540|expected_heat=74540|delta=0|counts={'G1': 2, 'G2': 2, 'G3': 2, 'G4': 1, 'G5': 1}|thanks=8
AC-RESIDUAL-2-BOUNDS|observed_heat=74540|expected_heat=74540|G1=2 G2=2 G3=2 G4=1 G5=1
```

### 任务书「G1/G2/G3 各 critical 1 次」口径说明

任务书原文：修复后热力值必须等于 74540，且「G1/G2/G3 各 critical 1 次（不是 0 次、不是 2 次）」。该文字与 74540 的算术矛盾：

- `74540 = 2 × (16666 + 9999 + 8888) + 2222 + 1212`，即 G1/G2/G3 必须**各处理 2 次**（上一屏 1 次 + 当前屏尾部真实新行 1 次），对应 critical 计数 G1/G2/G3 各 **2** 次、感谢消息 8 条。
- run36 缺陷态（38987）才是 G1/G2/G3 各 critical 1 次、感谢消息 5 条；run36 验收报告 §2 原句「G1/G2/G3 critical 各 1 次而非 2 次」描述的是缺陷态。
- 本验收按主判据「热力值 74540 + 尾部真实新行未被删除（各处理 2 次）」判 AC-RESIDUAL-2 **pass**，并如实记录该文字口径差异。

---

## 3. 证据与命令

- 目录：`docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/`
  - `acceptance-contract.md`（v1.0，16 条 AC）
  - `precondition-report.md`（8 passed / 1 deferred）
  - `testing-checklist.md`
  - `execution-report.md`（逐 AC 观测、命令、输出片段）
  - `probes/run37_snapshot_probe.py`（公开入口快照：RESIDUAL-1 + 回归 1/2/3）
  - `probes/run37_pipeline_probe.py`（端到端 `MessageManager`：RESIDUAL-2 + 回归 1/3/4）
  - `probes/run37_ack_order_probe.py`（#587 受理确认先于 play_next）
  - `probes/run37_differential_probe.py`（prefix/candidate 16 case 差分）
  - `evidence/`：`candidate-binding.txt`、`probe-snapshot-{candidate,prefix}.txt`、`probe-pipeline-{candidate,prefix}.txt`、`probe-ack-{candidate,prefix}.txt`、`diff-{prefix,candidate}.txt`、`diff-scan.patch`、`pytest-{full,related,smoke}-candidate.txt`、`ruff-compileall.txt`、`startup-selfcheck.txt`、`negative-diff-scan.txt`、`smoke-remote.txt`
- 关键命令（候选临时检出内）：
  - `PYTHONPATH=src .venv/bin/python -m pytest -q` → **3281 passed in 296.98s (0:04:56)**（exit 0）
  - 相关 9 文件 `PYTHONPATH=src python -m pytest -q ...` → **127 passed in 3.50s**（exit 0）
  - 冒烟 9 文件 → **145 passed in 4.81s**（exit 0）
  - `PYTHONPATH=src python probes/run37_snapshot_probe.py` → **16/16 passed**
  - `PYTHONPATH=src python -m pytest -q -s tests/_acceptance_run37_pipeline_probe.py` → **6 passed**
  - `PYTHONPATH=src python probes/run37_ack_order_probe.py` → **PASS**
  - `run37_differential_probe.py` prefix/candidate 双跑 → diff 仅 4 处预期变化
  - `uvx --python 3.13 --isolated ruff check --select F,E9 <changed files>` → **All checks passed!**；`compileall -q src` exit 0
  - 既有 run36 探针复跑（候选）：快照探针 10/10；QQ 音乐滚动探针 2/2（`evidence/extra-probes-candidate.txt`）
  - pre-fix（`07867f4`）同口径：snapshot 12/16；pipeline 2 failed / 4 passed（heat 38987）

---

## 4. Deferred 与残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| AC-E2E 真机端到端 | **deferred** | 本轮未部署（禁止部署/改远端/向房间发消息），远端仍运行 pre-fix 构建。**已做冒烟覆盖**：本地离线端到端 pipeline 6 passed（无/带 bounds）、相关与冒烟 pytest 127+145 passed、远端只读健康冒烟、AC-RESIDUAL/回归全过。**部署后补验**：① 部署 `2b5b7fd` 或后继并记录 SHA/启动时间；② 真实房间触发 `chat_backfill` 且窗口内有带热力值礼物公告，核对主日志同一会话同一 `+N heat` 只出现 1 次、`cumulative_heat` 增量等于公告之和、`chat.log` 行不重复；③ 同一用户连发相同礼物（静默前缀 `/` 注入）确认两次都记；④ 扫描途中尾部追加实时消息的严格边界不命中场景，确认真实新礼物行不丢且旧重叠不重复；⑤ 观察真机 `message_content` bounds 位移是否落在 `expected_shift ± max(4, expected_shift // 5)`；⑥ 放行标准 ②-④ 全过且 ⑤ 仅观察，任一失败回滚。 |
| 真机 bounds 位移未校准 | 残留风险（deferred 验证项） | 离线按 `expected_shift = ey - sy` 构造；真机 300ms swipe 实际滚动像素是否等于触摸位移、页源是否始终带 bounds 未验证。若不一致/缺 bounds，会退回「保留全部当前行」→ 重复收集（#589 多记方向）而非少记；需部署后第 ⑤ 步确认。 |
| 无 bounds 快照保守策略 | 残留风险 | 移除文本兜底后，无 bounds 且严格边界未命中时不再去重（差分 `DOWN_APPEND_LIVE_NO_BOUNDS` 已明确显示）；合成/裁剪页源需注意此限制。 |
| 同文本 + 同几何位移固有歧义 | 残留风险 | 真实新行与上一屏头段文本相同且 bounds 位移恰等于本次滑动位移时，纯 bounds 仍无法区分；未引入节点 id/index/持久行号。 |
| 严格边界仍为文本匹配 | 残留风险 | `current[-size:] == previous[:size]` 等路径保留原语义；理论边界全等但无真实重叠的场景仍可能被文本误判。 |
| QQ 音乐长列表真机滚动 | 观察 | 共享 helper 其他调用方由相关/冒烟测试离线覆盖；真机长列表滚动未单独验证。 |

---

## 5. 结论与建议

1. **#592 修复有效**：`down`/`right` 严格边界未命中时不再用文本兜底误删真实新行；AC-RESIDUAL-1 快照探针与 AC-RESIDUAL-2 端到端热力值均从 prefix 的缺陷态恢复为期望值（74540，尾部真实新行与 LIVE 保留）。
2. **回归项全部保持**：真实旧重叠剔除（严格边界 + bounds 位移）、`up`/`left` 不变、合法重复文本保留（同屏/跨屏/跨批）、#589 同批去重与 #587 确认顺序不回归；差分扫描仅 4 处预期变化，均由 #592 意图解释。
3. **裁决：passed-with-deferred（pass 15 / fail 0 / deferred 1，总 16；不阻断合并）**。**可以进入 squash 合并 + 部署**；真机 bounds 位移与部署后端到端由部署节点按 §4 方案补验。本轮未合并、未部署、未操作房间、未改产品代码或远端状态。
