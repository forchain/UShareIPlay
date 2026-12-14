# run36 黑盒验收报告（第 3 轮复验 · #589 补漏扫描快照重叠 / PR #591 head `60e8d73`）

- 主控 task：`task_d9e349742a71`；阶段：run36 验收（第 3 轮复验，dispatch `ctx_f14770568879` handoff `msg_fe5e95ef6d99`）。
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run36-accept`（独立 worktree，验收只读）；候选源码 `git archive 60e8d73` → `/tmp/run36_accept_work/candidate_r3`；pre-fix 负向对照 `git archive 645d3fa` → `/tmp/run36_accept_work/prefix_r3`。
- 被测对象：PR **#591** `fix(run36): 补漏扫描按物理行剔除快照重叠，消除 GIFT_RECEIVE 同批重复 dispatch (#589)`
  - head（第 3 轮）：`60e8d737f5bd157e2977d722b7b44a041e12865f`（`origin/fix/gift-receive-backfill-dedup` 一致）。
  - base：`e493b7f`；修复报告：`docs/patrol/run36-fix-report.md`（§8 第 3 轮）。
  - 第 3 轮改动：`_rows_new_in_snapshot` 的 `down`/`right` 兜底改为从右向左扫 `start`（尾近优先）、同一 `start` 取最长匹配；严格边界匹配与 `up`/`left` 路径不变。
- 方法：单 worker 黑盒只读验收；独立探针 `probes/run36_{snapshot,pipeline,ambiguity_pipeline,qqmusic_scroll,fallback,fallback_pipeline,fallback_crosscheck,fallback_crosscheck_pipeline,residual}_probe.py`（不采信修复 worker 自述）；候选全量/冒烟/lint/启动自检；diff 负面扫描；远端仅 `herdr pane read/process-info` 只读观测。
- 解释器：`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3）。
- 产物目录：`docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/`（`acceptance-contract.md` v3.0、`testing-checklist.md`、`precondition-report.md`、`execution-report.md`、`probes/`、`evidence/r3-*` 与前两轮证据）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed-with-deferred（不阻断合并）** |
| AC 计数 | **pass 22 / fail 0 / deferred 1（总 23）**；其中 **AC-RESIDUAL** 为信息项（已验证并如实记录残余局限，不阻断） |
| 第 2 轮失败项 | **AC-FALLBACK-1/2/3 全部转 passed**：既有 fallback 探针 4/4、独立交叉验证 6/6 + 礼物交叉验证 57978、既有礼物端到端 71106 全过 |
| 第 1 轮失败项 | **AC-AMBIG 保持 passed**（3 条 AMBIG snapshot + 端到端 53330） |
| 前两轮 18 项通过项 | 全部无回退（snapshot 10/10、pipeline/ambiguity+586 8/8、qqmusic 2/2） |
| AC-RESIDUAL（信息项） | **已复现并记录**：`down`+严格边界不命中+屏尾真实新行重复上一屏头段 → 误删真实新行；snapshot 丢 `[A,B,C]`；端到端 heat **38987 vs 74540（少记 35553）**，方向与 #589 相反；成因/触发条件/后续方案见 §2 |
| deferred 项 | **AC-E2E**：真机端到端需部署候选 + 真实房间，本轮禁止部署/操作房间，未伪造通过；部署后补验方案见下方 §4 |
| 全量 pytest | **3276 passed**（296.92s，exit 0；候选临时检出，CI 同口径） |
| 相关回归/冒烟 | 相关 9 文件 **108 passed**；冒烟 9 文件 **140 passed**；snapshot 探针 **10/10**；fallback **4/4**；crosscheck **6/6**；qqmusic **2/2**；pipeline 系（既有 8 + ambiguity 1 + fallback 1 + crosscheck 1 + residual 2）**13 passed** |
| pre-fix 负向对照 | 直接探针 0/10、0/4、0/6、0/2；pipeline 系 8 failed/5 passed；探针判别力保持 |
| 静态/启动自检 | ruff `F,E9` All checks passed；compileall exit 0；导入 + 配置加载 ok（exit 0） |
| 差分扫描 | 全量 2 src（`message_manager.py` 注释 + `gesture_handler.py` 目标改动）+ 1 test + 3 docs；第 3 轮增量仅 `gesture_handler.py` 10 行 + test 60 行 + fix report；新增 src 无日志噪音/兼容层/getattr |
| PR CI | head `60e8d73`；`Test` SUCCESS（19:47:32Z）；mergeState CLEAN / MERGEABLE |
| 远端只读冒烟 | pre-fix 构建运行健康、主日志心跳 03:48:44（读取 03:48:45）；本轮未改远端 |
| **是否阻断合并** | **不阻断**（AC fail 0；AC-RESIDUAL 为信息项；AC-E2E 待部署后补验） |

> 一句话：**第 3 轮把兜底改为「尾近优先 + 同位最长」，第 2 轮三条阻断项 AC-FALLBACK-1/2/3 全部转 pass（含独立新构造交叉验证），前两轮通过项无回退、全量 3276/冒烟/静态/CI/远端冒烟全绿；同时复现并记录文本身份方案的固有残余局限 AC-RESIDUAL（尾部新行重复头段会被误删、少记热力值），按 SPEC 作为信息项不阻断，总判定 passed-with-deferred。**

---

## 1. AC 清单与结果（23 条）

| AC | 描述 | 方法/证据 | 结果 |
|---|---|---|---|
| AC-SHA | 被测构建 = PR #591 `60e8d73` | `evidence/r3-candidate-binding.txt` | **pass** |
| AC-REPRO | pre-fix 同口径复现原症状（探针判别力） | `evidence/r3-probe-direct-prefix.txt` / `r3-probe-pipeline-prefix.txt` | **pass** |
| AC-DIR-UP | `up` 方向重叠剔除正确 | snapshot `DIR_UP_*` | **pass** |
| AC-DIR-DOWN | `down` 方向重叠剔除正确 | snapshot `DIR_DOWN_*` + pipeline | **pass** |
| AC-DIR-HLR | `left`/`right` 分支正确 | snapshot `DIR_LEFT_*`/`DIR_RIGHT_*` + 反向兜底 | **pass** |
| AC-SAME | 同屏重复文本保留 | snapshot `SAME_SCREEN_*` + pipeline 33332 | **pass** |
| AC-AMBIG | 非边界重复结构不得误删真实行 | snapshot 3 条 `AMBIG_*` + ambiguity pipeline 53330 | **pass** |
| AC-FALLBACK-1 | 兜底不得误删真实新行 | `run36_fallback_probe.py` 4/4 + 独立 `run36_fallback_crosscheck_probe.py` CC1（down/right） | **pass**（第 2 轮 fail 已修复） |
| AC-FALLBACK-2 | 兜底必须优先最靠近尾部的匹配 | `run36_fallback_probe.py` FALLBACK2 + 独立 CC2（4 行块）/CC3（同位部分前缀） | **pass**（第 2 轮 fail 已修复） |
| AC-FALLBACK-3 | 兜底不得重新引入 #589 症状 | `run36_fallback_pipeline_probe.py`（71106）+ 独立 `run36_fallback_crosscheck_pipeline_probe.py`（新值 57978） | **pass**（第 2 轮 fail 已修复） |
| AC-RESIDUAL | 信息项：记录文本身份方案固有残余局限 | `run36_residual_probe.py`：SNAP 丢 `[A,B,C]`；PIPE heat 38987 vs 74540（少记 35553） | **pass（信息项，已复现并记录，不阻断）** |
| AC-MIX | 混合批次精确正确 | pipeline mixed 43331 | **pass** |
| AC-NEW | 扫描途中新消息不丢不重 | pipeline new_live_message | **pass** |
| AC-CROSS | 跨批同礼物再次处理 | pipeline cross_batch 33332 | **pass** |
| AC-586 | #586/#583 既有去重不回退 | pipeline `test_586_*`/`test_583_*` + 相关 108 passed | **pass** |
| AC-REG1 | 候选全量 pytest | `evidence/r3-pytest-full-candidate.txt`：**3276 passed**（exit 0） | **pass** |
| AC-REG2 | 三线冒烟：① #587 ② QQ 音乐滚动 ③ 补漏去重 | 冒烟 140 passed + qqmusic 2/2 + pipeline 系 13 passed | **pass** |
| AC-LINT | 仓库既有静态检查 | `evidence/r3-ruff.txt`（ruff F/E9 + compileall） | **pass** |
| AC-STARTUP | 导入/配置加载自检 | `evidence/r3-startup-selfcheck.txt` | **pass** |
| AC-DIFF | 差分负面扫描 | `evidence/r3-negative-diff-scan.txt` | **pass** |
| AC-CI | PR #591 CI（head `60e8d73`） | `evidence/r3-pr-ci.txt`（Test SUCCESS / CLEAN） | **pass** |
| AC-SMOKE | 远端只读基本功能冒烟（pre-fix） | `evidence/r3-smoke-remote.txt` | **pass** |
| AC-E2E | 部署后真机补漏端到端 | 需部署候选 + 真实房间；本轮禁止部署 | **deferred** |

**计数：pass 22 / fail 0 / deferred 1（总 23；AC-RESIDUAL 为信息项）**

---

## 2. 信息项：AC-RESIDUAL（文本身份方案的固有残余局限，不阻断）

**场景**：`down` 方向、严格边界不命中、当前屏尾部存在一块与上一屏头段文本相同、但其实是真实新行的内容（屏内没有真正旧重叠）。

**实际观测（局限已复现）**：

```text
RESIDUAL-SNAP|reproduced=True|observed=['LIVE', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
RESIDUAL-PIPE|observed_heat=38987|expected_heat=74540|delta=-35553|G1=1 G2=1 G3=1 G4=1 G5=1
```

- Snapshot：previous `[A,B,C]`；current `[D,E,A,B,C,LIVE]`，尾部 `[A,B,C]` 为真实新行（如重复公告）。严格边界因尾部 `LIVE` 不命中 → 兜底从右向左删除尾部 `[A,B,C]` → 新行只剩 `[D,E,LIVE]`，真实新行丢失。
- 端到端（down）：上一屏 `[G1=+16666, G2=+9999, G3=+8888, D]`；当前屏 `[G4=+2222, G5=+1212, ANCHOR, G1, G2, G3, LIVE]`，尾部 `[G1,G2,G3]` 为真实新滚入礼物公告。兜底删掉尾部 `[G1,G2,G3]` → 热力值 **38987 vs 期望 74540，少记 35553（G1+G2+G3）**，G1/G2/G3 critical 各 1 次而非 2 次。

**成因**：去重依赖**文本内容身份**而非物理行身份（无稳定行号/节点 id/滚动位移）；兜底假设「最靠尾的 previous 头段匹配 = 旧重叠」，当真实新行恰好重复上一屏头段文本且无真正旧重叠（或旧重叠不在最靠尾）时无法区分，误删真实新行。

**影响面**：**少记**（热力值/礼物/消息漏记），方向与 #589 的「多记」相反；共享 helper 调用方（QQ 音乐滚动）同形重复文本场景也可能丢项。

**触发条件**（需同时满足）：① `down`/`right` 扫描；② 相邻两屏严格边界匹配全部落空（典型：尾部追加实时消息把旧重叠挤离边界，或滚动无重叠）；③ 当前屏靠尾新行文本恰好等于上一屏头段前缀（连发相同礼物公告、重复系统文案等）。

**后续更强方案建议（单独开 issue 跟踪）**：
1. 按**滚动位移 / 视口行数**计算重叠行数（滑动距离 ÷ 行高 → 每屏滚过 k 行，直接丢弃 k 行重叠，不依赖文本匹配）；
2. 利用 UI 节点稳定结构属性（`bounds` y 坐标、`index`/列表位置）做前后屏行对齐消歧；
3. 仅保留文本兜底时，可要求连续两屏一致重叠才触发（降低误删概率但仍保留部分风险）；从根本上消除歧义需第 1/2 项。

**说明**：按协调者 SPEC 不作为合并阻断项（备选「完全不去重」会直接重新引入 #589 多记，更糟）；建议后续单独开 issue 跟进。

---

## 3. 证据与命令

- 目录：`docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/`
  - `acceptance-contract.md`（v3.0，23 条 AC，含前两轮历史）
  - `precondition-report.md`（第 3 轮 8 passed / 1 deferred）
  - `testing-checklist.md`
  - `execution-report.md`（逐 AC 观测、命令、输出片段；含 Round 1/2 History）
  - `probes/run36_fallback_crosscheck_probe.py`（第 3 轮新增：独立兜底交叉验证 CC1/CC2/CC3）
  - `probes/run36_fallback_crosscheck_pipeline_probe.py`（第 3 轮新增：新礼物值端到端兜底验证）
  - `probes/run36_residual_probe.py`（第 3 轮新增：AC-RESIDUAL 信息项）
  - 既有探针 `run36_{snapshot,pipeline,ambiguity_pipeline,qqmusic_scroll,fallback,fallback_pipeline}_probe.py`
  - 第 3 轮证据 `evidence/r3-*`（candidate-binding、direct/probe candidate+prefix、pipeline candidate+prefix、pytest full/related/smoke、ruff、startup、negative-diff、pr-ci、smoke-remote）
- 关键命令（候选临时检出内）：
  - `PYTHONPATH=src .venv/bin/python -m pytest -q` → **3276 passed in 296.92s**（exit 0）
  - `PYTHONPATH=src .venv/bin/python probes/run36_snapshot_probe.py` → **10/10 passed**
  - `PYTHONPATH=src .venv/bin/python probes/run36_fallback_probe.py` → **4/4 passed**
  - `PYTHONPATH=src .venv/bin/python probes/run36_fallback_crosscheck_probe.py` → **6/6 passed**
  - `PYTHONPATH=src .venv/bin/python probes/run36_qqmusic_scroll_probe.py` → **2/2 passed**
  - `PYTHONPATH=src .venv/bin/python probes/run36_residual_probe.py` → `RESIDUAL-SNAP reproduced=True`
  - `PYTHONPATH=src .venv/bin/python -m pytest -q tests/_acceptance_run36_{probe,ambiguity_probe,fallback_probe,cc_probe,residual_probe}.py` → **13 passed**（含 RESIDUAL-PIPE heat 38987）
  - 相关 9 文件 `108 passed`；冒烟 9 文件 `140 passed`
  - `uvx --python 3.13 --isolated ruff check --select F,E9 <3 changed files>` → **All checks passed!**；`compileall -q src` exit 0；启动自检 exit 0
  - pre-fix（`645d3fa`）同口径：直接探针 0/10、0/4、0/6、0/2；pipeline 系 8 failed/5 passed

---

## 4. Deferred 与残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| AC-E2E 真机端到端 | **deferred** | 本轮未部署（禁止部署/改远端/向房间发消息），远端仍运行 pre-fix 构建。**部署后补验方案**（由部署节点执行）：① 部署候选（`60e8d73` 或后继）并记录构建 SHA/启动时间；② 真实房间触发 `chat_backfill` 且窗口内有带热力值礼物公告，在主日志检索 `grep -nE "Heat contribution received from user '.*': \+[0-9]+ heat\|handle_gift_receive:.*status after gift/heat\|\[C\] 恭喜.*在此房间贡献出[0-9]+热力值"`，核对同一 `chat_backfill` 会话内同一 `+N heat` 只出现 1 次、`cumulative_heat` 增量等于公告值之和、`chat.log` 对应行不重复；③ 同一用户连续两次相同礼物/公告（后台注入用静默前缀 `/`，不发公屏），确认两次都记、`cumulative_heat` 累加两次；④ 扫描途中尾部追加实时消息使严格边界不命中的真实场景下，确认兜底不丢真实新礼物行（热力值无少记）；⑤ 观察是否出现 AC-RESIDUAL 型少记（`cumulative_heat` 小于公告之和），记录归入后续 issue；⑥ 放行标准：②-④ 全过且 ⑤ 仅观察；任一失败回滚。 |
| AC-RESIDUAL | 信息项（不阻断） | 已复现并记录；见 §2。后续按滚动位移/行号方案单独开 issue。 |
| 远端状态 | 观察 | pre-fix 构建健康运行，本轮无改动；部署节点按 §4 方案复验。 |

---

## 5. 结论与建议

1. **第 3 轮修复有效且无回退**：兜底「尾近优先 + 同位最长」使 AC-FALLBACK-1/2/3 全部转 pass（既有 4/4、独立交叉验证 6/6 + 57978、既有端到端 71106）；前两轮通过项全部保持（snapshot 10/10、pipeline 系 13 passed、qqmusic 2/2、全量 3276、相关 108、冒烟 140、ruff/compileall/启动自检/差分扫描/CI SUCCESS+CLEAN/远端冒烟）。
2. **AC-RESIDUAL 已如实记录**：文本身份无物理行身份的固有局限可复现（少记热力值，方向与 #589 相反）；按 SPEC 不阻断合并，建议后续单独立项按滚动位移/行号方案消除。
3. **裁决：passed-with-deferred（pass 22 / fail 0 / deferred 1，总 23；不阻断合并）**。建议推进合并部署，并由部署节点按 §4 方案补验 AC-E2E；本轮未部署、未操作房间、未修改产品代码或远端状态。

---

## Round 2 History（2026-12-15 第 2 轮，head `745a1b9`）

- 判定：**failed**（pass 18 / fail 3 / deferred 1，总 22）；失败项 **AC-FALLBACK-1/2/3**（down/right 兜底取第一个匹配且最长块优先，误删靠头真实新行；端到端 heat 62218 vs 71106）。
- 第 2 轮修复了第 1 轮 AC-AMBIG 且前 18 项无回退（全量 3271、冒烟 135、CI SUCCESS/CLEAN），证据保留在 `evidence/r2-*`。

## Round 1 History（2026-12-15 第 1 轮，head `d2ad264`）

- 判定：**failed**（pass 17 / fail 1 / deferred 1，总 19）；失败项 **AC-AMBIG**（全位置扫描在重复结构屏命中非边界块，误删真实新行；端到端 heat 43331 vs 53330）。
- 第 1 轮其余 17 项 pass（全量 3262、冒烟 206、ruff/启动/差分/CI/远端冒烟），AC-E2E deferred；证据为 `evidence/` 无前缀文件。
