# Testing Checklist — run36 #589 黑盒验收（第 3 轮）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run36-blackbox-acceptance-589
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/
- source_contract: [acceptance-contract.md](acceptance-contract.md)（v3.0 / 2026-12-15 03:45 CST）

## Rules
- 只使用本清单、公开 setup 与已批准的用户可见判据。
- 修复项由 `probes/run36_*.py` 独立取证；同一探针在 pre-fix（`645d3fa`）上运行作负向对照；开发者单测只作为回归面，不作为独立证据。
- 每条结果必须有命令输出、日志原文或文件证据。
- 第 3 轮新增 `run36_fallback_crosscheck_probe.py`、`run36_fallback_crosscheck_pipeline_probe.py`（独立交叉验证 AC-FALLBACK-1/2/3）与 `run36_residual_probe.py`（AC-RESIDUAL 信息项），并重跑前两轮全部探针与 AC。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-SHA | AC-SHA | 证明被测的是第 3 轮候选提交 | `git archive 60e8d73` 临时检出 | `gh pr view 591`；`git ls-remote`；`git rev-parse FETCH_HEAD` | 三处一致 `60e8d73` | r3-candidate-binding.txt | 任一不等即 failed 并停止 | passed |
| TEST-REPRO | AC-REPRO | 证明探针能区分修复前后（负向对照） | pre-fix `645d3fa` 临时检出 + 同一批探针 | 运行 snapshot / pipeline / fallback / crosscheck / qqmusic 探针 | pre-fix 复现原症状（无快照去重致重复收集/多计），探针有判别力 | r3-probe-direct-prefix.txt / r3-probe-pipeline-prefix.txt | pre-fix 不复现则探针无判别力 | passed |
| TEST-DIR-UP | AC-DIR-UP | `up` 方向重叠剔除正确 | 候选 `GestureHandler` + 假快照 | snapshot 探针 `DIR_UP_*` | 上一屏后缀在头部时只收集新行 | r3-probe-direct-candidate.txt | 结果不符判 failed | passed |
| TEST-DIR-DOWN | AC-DIR-DOWN | `down` 方向重叠剔除正确 | 同上 | snapshot 探针 `DIR_DOWN_*` + pipeline 重叠用例 | 上一屏前缀在尾部时只收集新行 | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | 重复/丢行判 failed | passed |
| TEST-DIR-HLR | AC-DIR-HLR | `left`/`right` 分支正确 | 同上 | snapshot 探针 `DIR_LEFT_*`/`DIR_RIGHT_*` | 对应方向只收集新行、顺序一致 | r3-probe-direct-candidate.txt | 结果不符判 failed | passed |
| TEST-SAME | AC-SAME | 同屏重复文本保留、真连发两条都处理 | 候选 snapshot + pipeline | `SAME_SCREEN_*`；pipeline 同屏两行礼物 | 两条都保留/派发、热力值 33332 | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | 被合并判 failed | passed |
| TEST-AMBIG | AC-AMBIG | 非边界重复结构不误删真实行 | 候选 snapshot + ambiguity pipeline 探针 | `AMBIG_UP_*`、`AMBIG_DOWN_*`；端到端 down 重复结构 | 3 条 AMBIG snapshot 用例全过；端到端热力值 53330 | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | 误删即 failed | passed |
| TEST-FALLBACK-1 | AC-FALLBACK-1 | 兜底路径不得误删真实新行 | 候选 `GestureHandler` + 假快照（`down`/`right`） | `FALLBACK1_*` + 独立交叉验证 `CC1_*`（不同行数/单靠尾重叠） | 真实新行全保留并经扫描序返回 | r3-probe-direct-candidate.txt | 误删即 failed | passed |
| TEST-FALLBACK-2 | AC-FALLBACK-2 | 兜底必须优先最靠近尾部的匹配 | 候选（`down`/`right`） | `FALLBACK2_*` + 独立交叉验证 `CC2_*`（4 行块头尾重复）与 `CC3_*`（同位部分前缀） | 删除靠尾匹配，保留靠头真实新行；同位置取最长匹配 | r3-probe-direct-candidate.txt | 删掉靠头真实新行即 failed | passed |
| TEST-FALLBACK-3 | AC-FALLBACK-3 | 兜底不得重新引入 #589 症状（礼物端到端） | 候选 pipeline（`MessageManager.process_missed_messages`） | 既有礼物用例（71106）+ 独立交叉验证 `run36_fallback_crosscheck_pipeline_probe.py`（新礼物值 57978） | 真实新滚入礼物行不丢；热力值恰好正确、各公告 critical 2 次 | r3-probe-pipeline-candidate.txt | 丢行/少记 heat 即 failed | passed |
| TEST-RESIDUAL | AC-RESIDUAL（信息项，不阻断） | 记录文本身份方案固有残余局限 | 候选 snapshot + pipeline | `RESIDUAL-SNAP`（`[D,E,A,B,C,LIVE]` 尾部块实为新行）+ `RESIDUAL-PIPE`（真实新滚入 G1/G2/G3 位于屏尾） | 如实记录实际观测（预期为误删真实新行/热力值少记），写清成因、影响面、触发条件与后续方案 | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | 未复现则如实说明测试构造 | passed（已复现并记录） |
| TEST-MIX | AC-MIX | 混合批次精确正确 | 候选 pipeline | 重扫重复 + 真连发混合 | 16666×2 + 9999 = 43331 且计数正确 | r3-probe-pipeline-candidate.txt | 不符判 failed | passed |
| TEST-NEW | AC-NEW | 扫描途中新消息不丢不重 | 候选 pipeline | 中段新增实时行 | 新行一次、重叠不重复 | r3-probe-pipeline-candidate.txt | 不符判 failed | passed |
| TEST-CROSS | AC-CROSS | 跨批同礼物再次处理 | 候选 pipeline | 两次 `dispatch_intake` | 热力值 33332、critical 2 | r3-probe-pipeline-candidate.txt | 被全局去重误杀判 failed | passed |
| TEST-586 | AC-586 | #586/#583 既有去重不回退 | 候选 pipeline + 既有测试 | 无包裹系统公告同批去重、实时回声检查、带包裹用户同批两条 | 行为保持：公告 1 条、回声 1 条、用户两行 2 条 | r3-probe-pipeline-candidate.txt / r3-pytest-related-candidate.txt | 回退判 failed | passed |
| TEST-REG1 | AC-REG1 | 候选全量 pytest | 候选临时检出 + venv | `PYTHONPATH=src python -m pytest -q` | 全量 passed、0 failed、exit 0（3276） | r3-pytest-full-candidate.txt | 有 failed 判 failed | passed |
| TEST-REG2 | AC-REG2 | 三线冒烟：聊天命令/#587、QQ 音乐滚动、补漏去重 | 候选临时检出 | 既有测试子集 + snapshot/qqmusic 离线模拟 + pipeline 礼物去重 | 三线均 passed（冒烟 140 passed） | r3-pytest-smoke-candidate.txt / r3-probe-*.txt | 任一失败判 failed | passed |
| TEST-LINT | AC-LINT | 仓库既有 ruff 静态检查 | 候选临时检出 | `uvx --python 3.13 --isolated ruff check --select F,E9`（改动文件）+ compileall | All checks passed；compileall exit 0 | r3-ruff.txt | 有新增错误判 failed | passed |
| TEST-STARTUP | AC-STARTUP | 启动自检 | 候选临时检出 | 导入入口模块、加载 `config.yaml` | 全部成功 | r3-startup-selfcheck.txt | 失败判 failed | passed |
| TEST-DIFF | AC-DIFF | 差分负面扫描 | `git diff e493b7f 60e8d73` | 检查文件面、新增日志、调试残留、双轨/降级、`getattr`、无关改动 | 仅 2 src + 1 test + 3 docs；新增 src 行无违规 | r3-negative-diff-scan.txt | 异常判 failed | passed |
| TEST-CI | AC-CI | PR #591 CI（head `60e8d73`） | `gh pr view 591` | 读取 check rollup / mergeState | Test SUCCESS / CLEAN | r3-pr-ci.txt | 失败判 failed；未完成记 deferred | passed |
| TEST-SMOKE | AC-SMOKE | 远端只读基本功能冒烟（pre-fix 生产构建） | herdr 只读读取 `w1:pB` / `w1:p1` | 读面板日志、检查心跳新鲜 | 服务在跑、日志持续更新 | r3-smoke-remote.txt | 异常记观察 | passed |
| TEST-E2E | AC-E2E | 部署后真机补漏端到端 | 部署后真实房间/设备 | 真实礼物补漏日志 + 兜底场景 + 补验方案（见 execution-report.md §AC-E2E） | 同批礼物一次、真连发两次、兜底不丢新礼物行 | 下游部署节点报告 | 未部署则 deferred | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本机 `git`/pytest/自写探针/`gh`/`uvx`；远端仅 `herdr --machine ushare-play-103 pane list/read/process-info`。
- Disallowed observations: 不用开发者单测代替独立证据；不改 `src/`；不 ssh/attach/`pane focus`/改远端文件/重启服务/投递命令。
- External side-effect limits: 不合并、不部署、不关 issue、不 force push、不向房间发消息。
- Retry/remediation limits: 探针自身错误修正后重跑一次；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001…RES-009。

## Result Summary（第 3 轮，head `60e8d73`）
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-SHA | 03:48 CST | 03:48 CST | passed | r3-candidate-binding.txt | 60e8d73 ×3 |
| TEST-REPRO | 03:47 CST | 03:48 CST | passed（复现成立） | r3-probe-direct-prefix.txt / r3-probe-pipeline-prefix.txt | pre-fix 直接探针 10/10、4/4、6/6、2/2 均 fail；pipeline 8 failed/5 passed |
| TEST-DIR-UP/DOWN/HLR | 03:47 CST | 03:47 CST | passed | r3-probe-direct-candidate.txt | snapshot 10/10（含 4 方向 + 反向兜底） |
| TEST-SAME | 03:47 CST | 03:47 CST | passed | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | snapshot 2 例 + pipeline 33332 |
| TEST-AMBIG | 03:47 CST | 03:47 CST | passed | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | 3 条 AMBIG snapshot 通过；ambiguity pipeline 53330 通过 |
| TEST-FALLBACK-1 | 03:47 CST | 03:47 CST | **passed**（第 2 轮失败已修复） | r3-probe-direct-candidate.txt | FALLBACK1 down/right + CC1 down/right 全 PASS |
| TEST-FALLBACK-2 | 03:47 CST | 03:47 CST | **passed**（第 2 轮失败已修复） | r3-probe-direct-candidate.txt | FALLBACK2 + CC2 + CC3 down/right 全 PASS |
| TEST-FALLBACK-3 | 03:47 CST | 03:47 CST | **passed**（第 2 轮失败已修复） | r3-probe-pipeline-candidate.txt | 既有 71106 通过；交叉验证 57978 通过 |
| TEST-RESIDUAL | 03:47 CST | 03:47 CST | passed（信息项：已复现并记录） | r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | SNAP 丢 `[A,B,C]`；PIPE heat 38987 vs 74540（少记 35553） |
| TEST-MIX/NEW/CROSS | 03:47 CST | 03:47 CST | passed | r3-probe-pipeline-candidate.txt | pipeline 8 passed（含 MIX/NEW/CROSS/586） |
| TEST-586 | 03:47 CST | 03:48 CST | passed | r3-probe-pipeline-candidate.txt / r3-pytest-related-candidate.txt | 既有去重不回退；相关 9 文件 108 passed |
| TEST-REG1 | 03:44 CST | 03:49 CST | passed | r3-pytest-full-candidate.txt | 3276 passed in 296.92s，exit 0 |
| TEST-REG2 | 03:48 CST | 03:48 CST | passed | r3-pytest-smoke-candidate.txt / r3-probe-*.txt | 冒烟 140 passed；qqmusic 2/2；snapshot 10/10 |
| TEST-LINT | 03:48 CST | 03:48 CST | passed | r3-ruff.txt | F,E9 all checks passed；compileall exit 0 |
| TEST-STARTUP | 03:48 CST | 03:48 CST | passed | r3-startup-selfcheck.txt | import + config ok，exit 0 |
| TEST-DIFF | 03:48 CST | 03:48 CST | passed | r3-negative-diff-scan.txt | 范围外零改动；新增 src 无日志/兼容/getattr |
| TEST-CI | 03:48 CST | 03:48 CST | passed | r3-pr-ci.txt | Test SUCCESS / CLEAN |
| TEST-SMOKE | 03:48 CST | 03:48 CST | passed | r3-smoke-remote.txt | pre-fix 构建健康、心跳新鲜（03:48:44） |
| TEST-E2E | — | — | deferred | 下游部署节点 | 本轮不部署，不伪造；补验方案见执行报告 |

## Round 2 History（2026-12-15 03:20-03:33 CST，head `745a1b9`）
第 2 轮 22 条 AC：**pass 18 / fail 3 [AC-FALLBACK-1/2/3] / deferred 1 [AC-E2E]**，总判定 **failed**（阻断合并）。`745a1b9` 修复了第 1 轮 AC-AMBIG，但兜底路径误删真实新行（端到端 heat 62218 vs 71106）。证据保留在 `evidence/r2-*`。

## Round 1 History（2026-12-15 02:52-03:05 CST，head `d2ad264`）
第 1 轮 19 条 AC：**pass 17 / fail 1 [AC-AMBIG 非边界重复块误删真实行] / deferred 1 [AC-E2E]**，总判定 **failed**（阻断合并）。详细逐条记录见 [execution-report.md](execution-report.md) §Round 1 History 与第 1 轮证据文件（`probe-candidate.txt` / `probe-prefix.txt` / `pytest-full.txt` 等）。
