# Testing Checklist — run37 #592 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run37-blackbox-acceptance-592
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/
- source_contract: [acceptance-contract.md](acceptance-contract.md)（v1.0 / 2026-12-15 05:50 CST）

## Rules
- 只使用本清单、公开 setup 与已批准的用户可见判据。
- 修复项由 `probes/run37_*.py` 独立取证；同一探针在 pre-fix（`07867f4`）上运行作负向对照；开发者单测只作为回归面，不作为独立证据。
- 每条结果必须有命令输出、日志原文或文件证据。
- 本轮自写探针：`run37_snapshot_probe.py`（公开入口快照）、`run37_pipeline_probe.py`（端到端 `MessageManager`）、`run37_ack_order_probe.py`（#587 顺序）、`run37_differential_probe.py`（prefix/candidate 差分）。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-SHA | AC-SHA | 证明被测的是 PR #593 候选提交 | `git archive 2b5b7fd` 临时检出 | `gh pr view 593`；`git ls-remote`；检查 PR 首行 | 三处一致 `2b5b7fd`；首行 `Closes #592` | candidate-binding.txt | 任一不等即 failed 并停止 | passed |
| TEST-REPRO | AC-REPRO | 证明探针能区分修复前后（负向对照） | prefix `07867f4` 临时检出 + 同一批探针 | 运行 snapshot / pipeline 探针 | prefix 复现 RESIDUAL（快照丢尾部 `[A,B,C]`、heat 38987） | probe-snapshot-prefix.txt / probe-pipeline-prefix.txt | prefix 不复现则探针无判别力 | passed |
| TEST-RESIDUAL-1 | AC-RESIDUAL-1 | 快照探针保留尾部真实新行与 `LIVE` | 候选 `scroll_container_until_element` + 假快照 `[A,B,C]`→`[D,E,A,B,C,LIVE]` | down/right 无 bounds + down 带 bounds | 观测 `['LIVE','C','B','A','E','D','C','B','A']` | probe-snapshot-candidate.txt | 丢尾部块即 failed | passed |
| TEST-RESIDUAL-2 | AC-RESIDUAL-2 | 端到端 down 热力值 74540 | 候选 `MessageManager.process_missed_messages` + `chat_window` | `[G1,G2,G3,D]`→`[G4,G5,ANCHOR,G1,G2,G3,LIVE]`（无 bounds 与带 bounds） | heat=74540；G1/G2/G3 各 2 次、G4/G5 各 1 次；thanks=8 | probe-pipeline-candidate.txt | 少记/多记或丢行即 failed | passed |
| TEST-REG1 | AC-回归-1 | 真实旧重叠仍被正确剔除 | 候选 snapshot + pipeline | 严格边界 down/up/left；带 bounds 位移 down/right；端到端重叠礼物 | 只收集新行；重叠礼物只派发一次（heat 12345/GIFT_count=1） | probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | 重复或误删即 failed | passed |
| TEST-REG2 | AC-回归-2 | `up`/`left` 方向行为不变 | 候选 snapshot + 差分探针 | up/left 无重叠、严格边界、非边界重复；与 prefix 输出逐行比对 | 行为与 prefix 完全一致 | probe-snapshot-candidate.txt / diff-scan.patch | 任一行变化即 failed | passed |
| TEST-REG3 | AC-回归-3 | 合法重复文本仍被保留 | 候选 snapshot + pipeline | 同屏重复 down/up；跨屏合法重复；端到端同屏两礼物与跨批两次 dispatch | 重复行全保留；heat=24690、GIFT_count=2、thanks=2 | probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | 被全局去重即 failed | passed |
| TEST-REG4 | AC-回归-4 | #589 与 #587 不回归 | 候选 pipeline + 独立 ack 探针 + 既有测试 | 重叠礼物只派发一次；`NextCommand.do_process` 事件顺序 | #589 单次派发；`order=['screen','play_next']`；`test_next_command_acknowledgement.py` passed | probe-pipeline-candidate.txt / probe-ack-candidate.txt / pytest-related-candidate.txt | 任一回归即 failed | passed |
| TEST-DIFF | AC-DIFF | 差分扫描只改变应改变的行为 | prefix/candidate 同输入矩阵（16 case） | `run37_differential_probe.py` 双跑并 diff | 仅 RESIDUAL、无 bounds append-live 保守保留、跨屏合法重复变化；其余一致 | diff-prefix.txt / diff-candidate.txt / diff-scan.patch | 出现未预期差异需解释或判 failed | passed |
| TEST-REG1-FULL | AC-REG1 | 候选全量 pytest | 候选临时检出 + venv | `PYTHONPATH=src python -m pytest -q` | 全量 passed、0 failed、exit 0 | pytest-full-candidate.txt | 有 failed 判 failed | passed |
| TEST-SMOKE-TESTS | AC-REG2 | 相关回归与冒烟 | 候选临时检出 | 相关 9 文件 + 冒烟 9 文件 pytest | 相关 127 passed；冒烟 145 passed | pytest-related-candidate.txt / pytest-smoke-candidate.txt | 任一失败判 failed | passed |
| TEST-LINT | AC-LINT | 仓库既有 ruff 静态检查 | 候选临时检出 | `uvx --python 3.13 --isolated ruff check --select F,E9`（改动文件）+ compileall | All checks passed；compileall exit 0 | ruff-compileall.txt | 有新增错误判 failed | passed |
| TEST-STARTUP | AC-STARTUP | 启动自检 | 候选临时检出 | 导入 `ushareiplay.__main__`、加载 `config.yaml` | 全部成功，exit 0 | startup-selfcheck.txt | 失败判 failed | passed |
| TEST-CI | AC-CI | PR #593 CI | `gh pr view 593` | 读取 check rollup / mergeState | Test SUCCESS / CLEAN / MERGEABLE | negative-diff-scan.txt | 失败判 failed；未完成记 deferred | passed |
| TEST-SMOKE-REMOTE | AC-SMOKE | 远端只读基本功能冒烟（pre-fix 生产构建） | herdr 只读读取 w1:pB / w1:p1 | 读进程与日志、检查心跳新鲜 | 服务在跑、日志持续更新（05:47:43） | smoke-remote.txt | 异常记观察 | passed |
| TEST-E2E | AC-E2E | 部署后真机补漏端到端（真实 bounds 位移 / 长时滚动窗口） | 部署后真实房间/设备 | 真实礼物补漏日志 + bounds 位移校准 + 补验方案 | 同批礼物一次、真连发两次、尾部真实新行不丢、无 #589 方向重复 | 下游部署节点报告 | 未部署则 deferred | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本机 `git`/pytest/自写探针/`gh`/`uvx`；远端仅 `herdr --machine ushare-play-103 pane list/read/process-info`。
- Disallowed observations: 不用开发者单测代替独立证据；不改 `src/`；不 ssh/attach/`pane focus`/改远端文件/重启服务/投递命令。
- External side-effect limits: 不合并、不部署、不关 issue、不 force push、不向房间发消息。
- Retry/remediation limits: 探针自身错误修正后重跑一次；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001…RES-009。

## Result Summary（head `2b5b7fd`）
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-SHA | 05:48 CST | 05:48 CST | passed | candidate-binding.txt | `2b5b7fd` ×3；PR 首行 `Closes #592` |
| TEST-REPRO | 05:47 CST | 05:47 CST | passed（复现成立） | probe-snapshot-prefix.txt / probe-pipeline-prefix.txt | prefix 10/14、pipeline 38987（少记 35553） |
| TEST-RESIDUAL-1 | 05:47 CST | 05:47 CST | passed | probe-snapshot-candidate.txt | 14/14；down/right 无 bounds + down 带 bounds 均保留尾部真实新行 |
| TEST-RESIDUAL-2 | 05:47 CST | 05:47 CST | passed | probe-pipeline-candidate.txt | 6 passed；heat=74540；G1/G2/G3 各 2 次、G4/G5 各 1 次、thanks=8（见执行报告 §口径说明） |
| TEST-REG1 | 05:47 CST | 05:47 CST | passed | probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | 严格边界 + bounds 位移旧重叠均剔除；端到端只派发一次 |
| TEST-REG2 | 05:47 CST | 05:47 CST | passed | probe-snapshot-candidate.txt / diff-scan.patch | up/left 与 prefix 逐行一致 |
| TEST-REG3 | 05:47 CST | 05:47 CST | passed | probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | 同屏/跨屏/跨批重复均保留 |
| TEST-REG4 | 05:47 CST | 05:47 CST | passed | probe-ack-candidate.txt / probe-pipeline-candidate.txt | #589 单次派发；#587 顺序 `screen→play_next` |
| TEST-DIFF | 05:47 CST | 05:47 CST | passed | diff-scan.patch | 仅预期行为变化（3 组） |
| TEST-REG1-FULL | 05:48 CST | 05:55 CST | passed | pytest-full-candidate.txt | **3281 passed in 296.98s**，PYTEST_EXIT=0 |
| TEST-SMOKE-TESTS | 05:47 CST | 05:48 CST | passed | pytest-related-candidate.txt / pytest-smoke-candidate.txt | 相关 127 passed；冒烟 145 passed |
| TEST-LINT | 05:48 CST | 05:48 CST | passed | ruff-compileall.txt | F,E9 all checks passed；compileall exit 0 |
| TEST-STARTUP | 05:48 CST | 05:48 CST | passed | startup-selfcheck.txt | import + config ok，exit 0 |
| TEST-CI | 05:48 CST | 05:48 CST | passed | negative-diff-scan.txt | Test SUCCESS / CLEAN / MERGEABLE |
| TEST-SMOKE-REMOTE | 05:48 CST | 05:48 CST | passed | smoke-remote.txt | 远端 pre-fix 构建健康、心跳新鲜（05:47:43） |
| TEST-E2E | — | — | deferred | 下游部署节点 | 本轮不部署，不伪造；补验方案见执行报告 |
