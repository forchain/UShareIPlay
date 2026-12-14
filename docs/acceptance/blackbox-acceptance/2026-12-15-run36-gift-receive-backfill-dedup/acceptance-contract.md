# Acceptance Contract — run36 #589 补漏扫描按物理行剔除快照重叠（GIFT_RECEIVE 同批去重）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run36-blackbox-acceptance-589
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/
- source_contract: PR #591（`fix/gift-receive-backfill-dedup` @ `60e8d73`，第 3 轮）+ `docs/patrol/run36-patrol-report.md` §4/§7 + `docs/patrol/run36-fix-report.md`（§8 第 3 轮）+ 协调者第 1/2/3 轮 dispatch 边界清单
- precondition_report: [precondition-report.md](precondition-report.md)
- testing_checklist: [testing-checklist.md](testing-checklist.md)
- execution_report: [execution-report.md](execution-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 补漏扫描（chat_backfill）不再把同一物理消息行因相邻快照重叠而重复派发；GIFT_RECEIVE 礼物热力值公告同批只计一次，聊天日志不再重复；同一屏上真实出现的两条相同文本（如用户连发两次同一礼物）仍逐条处理，跨批同文本礼物仍再次处理；**重复结构屏与 down/right 兜底路径也不得误删任何真实新行**。
- Why this matters: run36 巡检证实同一 `chat_backfill` 会话内 `+16666`/`+99990` 各派发两次，热力值多计 `116656`；修复动在共享 helper `GestureHandler.scroll_container_until_element`，QQ 音乐 tab 条/伴奏菜单也调用它，**行被误删 = 用户可见功能损坏**（搜不到歌、菜单项丢失/漏消息/少记热力值）。
- Required completion date/context: 合并部署前完成离线黑盒验收并给出独立裁决；真机端到端效果由下游部署节点在部署后复验。

## Scope
- In scope:
  - 候选构建 = PR #591 head `60e8d737f5bd157e2977d722b7b44a041e12865f`（`origin/fix/gift-receive-backfill-dedup` 一致，第 3 轮）。
  - 前两轮全部 22 条 AC 在 head `60e8d73` 逐条重跑（前两轮 18 条 passed 不许回退；第 2 轮失败项 AC-FALLBACK-1/2/3 必须转 pass）。
  - 快照层相邻快照重叠剔除的方向正确性：`up`/`down`/`left`/`right` 四方向；同一屏内相同文本不得合并；非边界重复结构歧义（第 1 轮 AC-AMBIG）。
  - 兜底路径判定（第 2 轮新增，第 3 轮复验）：
    - AC-FALLBACK-1：`down`/`right` 严格边界全部不命中时触发的屏内兜底，不得误删屏内靠头的真实新行（重复公告/连发同文本），即使旧重叠被扫描途中底部追加的 live 行挤离尾部边界。
    - AC-FALLBACK-2：兜底若在屏内找到多处与上一屏头段相同的块，必须优先最靠近尾部的匹配（旧重叠），不得删掉靠头的真实新行。
    - AC-FALLBACK-3：兜底路径不得重新引入 #589 症状——礼物行端到端 `MessageManager.process_missed_messages` 用例：严格边界不命中 + 屏内重复礼物公告行 → 真实新滚入的礼物行不丢、热力值恰好正确（不多不少）。
    - 独立交叉验证：除复跑既有 `probes/run36_fallback_probe.py` / `probes/run36_fallback_pipeline_probe.py` 外，自构造至少一组等价用例（新行文/新礼物值/不同重复块位置）验证兜底「尾近优先 + 同位最长」。
  - **第 3 轮新增信息项 AC-RESIDUAL（不阻断合并）**：
    - 场景：`down` 方向、严格边界不命中、当前屏尾部存在一块与上一屏头段文本相同、但其实是真实新行的内容。
    - 按当前约定（重叠取尾近匹配），实现会把它当作重叠删掉 → 真实新行丢失（热力值少记）。
    - 验证要求：构造该用例给出实际观测；报告写清成因（文本身份无物理行身份）、影响面（少记热力值，方向与 #589 相反）、触发条件；给出后续更强方案建议（如按滚动位移/行号计算重叠行数）。若未复现需如实说明测试构造。
  - 混合批次、扫描途中新增实时消息、跨批同文本再次处理；`#586`/`#583` 既有去重不回退；共享 helper 调用方回归（聊天命令链路 #587、QQ 音乐滚动路径、补漏去重）。
  - 候选全量 pytest + 关键面冒烟 + 静态检查（ruff）+ 启动自检（导入、配置加载）+ 差分负面扫描 + PR CI。
  - 保留 pre-fix 负向对照（`645d3fa`，同一探针），证明探针仍能区分修复前后。
  - 独立复跑全部 6 个验收探针脚本（snapshot / pipeline / ambiguity_pipeline / qqmusic_scroll / fallback / fallback_pipeline），不采信修复 worker 自述。
- Out of scope:
  - 合并、部署、关 issue、修改远端文件、SIGTERM/重启服务、向房间发消息。
  - 真机部署后 `chat_backfill` 端到端日志效果（本轮不部署、不操作真实房间）。
  - 本轮不改的观察项（P2 Note9 adbExec、`:next` 同批重复观察、N2/N4/O15/O16/O17、P4 AC-PROD 等）。
  - 不在验收中改产品代码；发现问题只写报告并给出最小修正建议。
- Non-goals:
  - 不以开发者单测代替独立探针证据（开发者单测只作回归面）。
  - 修正产品代码或提交修复。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（本 dispatch）。
- Development Agent: run36 修复 worker（worktree `run36-fix`，分支 `fix/gift-receive-backfill-dedup`，HEAD `60e8d73`）；已结束，本轮不再启动。
- Testing Agent: 本验收 worker（worktree `run36-accept`，独立写验收产物与探针，只读产品代码）。
- Isolation: dispatch 禁止子代理 → 单 worker degraded isolation（与 run30/run32/run35 相同）；候选源码以只读临时检出（`git archive 60e8d73`）运行，验收判据取自巡检/PR 公开描述、协调者第 3 轮 SPEC 与坐标接缝；判别力由 pre-fix 负向对照（`645d3fa`）保证。

## Resources And Preconditions
- Environment: macOS 本机；候选源码由 `git archive 60e8d73` 解到 `/tmp/run36_accept_work/candidate_r3`；pre-fix 负向对照 `git archive 645d3fa` 解到 `/tmp/run36_accept_work/prefix_r3`；解释器 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3，CI 为 `uv sync` + `uv run pytest`）。
- Accounts / permissions: 本机只读；远端仅经 `herdr --machine ushare-play-103 pane list/read/process-info` 只读观测；不 ssh、不 attach、不 `pane focus`、不改远端文件、不重启、不投递命令。
- Credentials / config: 候选 `.venv`；`config.yaml` 只读（仅加载自检）。
- External systems: GitHub PR #591（`gh pr view`）；远端 `ushare-play-103` 服务日志/面板（只读健康冒烟）。
- Data access: 仅公开接缝（`GestureHandler.scroll_container_until_element` 返回契约、`MessageManager.process_missed_messages`/`dispatch_intake`、服务日志、PR CI）。
- Safety limits: 不合并、不部署、不改 `src/`、不 force push；不向真实房间发消息；远端只读。
- Precheck Status: passed（离线；真机部署后 E2E 项 deferred）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-SHA | 被测构建就是 PR #591 第 3 轮候选提交 | PR head / branch / archive commit 三处一致 = `60e8d73` | evidence/r3-candidate-binding.txt | passed |
| AC-REPRO | 负向对照：pre-fix 同口径复现原症状 | pre-fix 源重叠快照导致礼物重复派发（热力值双计），探针具备判别力 | evidence/r3-probe-direct-prefix.txt / r3-probe-pipeline-prefix.txt | passed |
| AC-DIR-UP | `up` 方向：上一屏后缀仍在新屏头部时只留新滚入行 | 直接 + 端到端相邻快照探针：`up` 重叠剔除方向正确 | evidence/r3-probe-direct-candidate.txt | passed |
| AC-DIR-DOWN | `down` 方向（补漏扫描实际方向）：上一屏前缀仍在新屏尾部时只留新滚入行 | 直接 + 端到端相邻快照探针：`down` 重叠剔除方向正确 | evidence/r3-probe-direct-candidate.txt | passed |
| AC-DIR-HLR | `left`/`right` 方向分支正确；双向兜底切向扫不误删 | `left`/`right` 相邻快照探针 + 反向兜底切向探针 | evidence/r3-probe-direct-candidate.txt | passed |
| AC-SAME | 同一屏真实重复文本保留 | 单屏两行相同文本两条都保留；端到端两条都派发、热力值记两次 | evidence/r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | passed |
| AC-AMBIG | 非边界重复结构不得误删真实行（第 1 轮失败项） | 3 条 `AMBIG_*` snapshot 用例 + 端到端歧义 pipeline 用例 | evidence/r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | passed |
| AC-FALLBACK-1 | 兜底路径不得误删真实新行 | `down`/`right` 严格边界不命中触发兜底；屏内靠头 `[A,B]` 为真实新行、靠尾 `[A,B]` 为旧重叠 → 任何真实新行不得被删（含独立新构造用例） | probes/run36_fallback_probe.py + probes/run36_fallback_crosscheck_probe.py + evidence/r3-probe-direct-candidate.txt | passed |
| AC-FALLBACK-2 | 兜底必须优先最靠近尾部的匹配 | 屏内两处相同块（靠头真实新行 + 靠尾旧重叠），验证删除靠尾匹配、不删靠头真实新行 | probes/run36_fallback_probe.py + probes/run36_fallback_crosscheck_probe.py + evidence/r3-probe-direct-candidate.txt | passed |
| AC-FALLBACK-3 | 兜底不得重新引入 #589 症状 | 礼物行端到端 `process_missed_messages`：严格边界不命中 + 屏内重复礼物公告行 → 真实新滚入礼物行不丢、热力值恰好正确 | probes/run36_fallback_pipeline_probe.py + probes/run36_fallback_crosscheck_pipeline_probe.py + evidence/r3-probe-pipeline-candidate.txt | passed |
| AC-RESIDUAL | 信息项：记录文本身份方案固有残余局限 | `down` + 严格边界不命中 + 屏尾重复块实为真实新行 → 观测实现误删/热力值少记，写明成因、影响面、触发条件与后续更强方案 | probes/run36_residual_probe.py + evidence/r3-probe-direct-candidate.txt / r3-probe-pipeline-candidate.txt | passed（信息项：已复现并记录，不阻断） |
| AC-MIX | 混合批次（重扫重复 + 真连发）结果恰好正确 | 端到端混合批探针 | evidence/r3-probe-pipeline-candidate.txt | passed |
| AC-NEW | 扫描途中新增消息不丢不重 | 端到端探针：中段新消息保留一次、重叠不再重复 | evidence/r3-probe-pipeline-candidate.txt | passed |
| AC-CROSS | 跨批同文本礼物再次处理 | 端到端探针：两次独立 `dispatch_intake` 均计热力值 | evidence/r3-probe-pipeline-candidate.txt | passed |
| AC-586 | #586/#583 既有去重不回退 | 既有去重/回声测试 + 独立行为核对 | evidence/r3-probe-pipeline-candidate.txt / r3-pytest-related-candidate.txt | passed |
| AC-REG1 | 候选全量 pytest | 全量 passed、0 failed、exit 0 | evidence/r3-pytest-full-candidate.txt | passed |
| AC-REG2 | 冒烟三线：① 聊天命令链路 #587 先确认再执行 ② QQ 音乐滚动路径 ③ 补漏去重 | 对应测试 + 离线模拟滚动探针 + 独立冒烟记录 | evidence/r3-pytest-smoke-candidate.txt / r3-probe-*.txt | passed |
| AC-LINT | 仓库既有 ruff 静态检查 | 改动文件检查命令输出 + compileall | evidence/r3-ruff.txt | passed |
| AC-STARTUP | 启动自检：导入自检、配置加载、`--help` | 命令与输出（应用无 argparse `--help`，验证入口 import + run callable） | evidence/r3-startup-selfcheck.txt | passed |
| AC-DIFF | 差分负面扫描 | 仅 2 src + 1 test + docs；无日志噪音/兼容层/getattr/无关改动 | evidence/r3-negative-diff-scan.txt | passed |
| AC-CI | PR #591 CI（head `60e8d73`） | `Test` 检查结论 / mergeState | evidence/r3-pr-ci.txt | passed |
| AC-SMOKE | 远端只读基本功能冒烟（pre-fix 生产构建） | 服务面板日志活跃、无本轮改动影响 | evidence/r3-smoke-remote.txt | passed |
| AC-E2E | 部署后真机补漏端到端：同批礼物不再重复、真连发仍各记一次、兜底不丢新礼物行 | 需已部署候选构建的真实房间/设备 | 下游部署节点复验 | deferred |

## Failure Classification
按 `references/failures-and-remediation.md`：
- 离线可复现失败：`system_defect`（如 AC-FALLBACK-* 误删），记录最小复现与最小修正建议后交回协调者，不改生产代码。
- 真机/部署依赖：`external_dependency_gap` → deferred，明确补验路径。
- 探针自身错误：修正探针后重跑一次。
- AC-RESIDUAL：已知固有局限（信息项），不作为合并阻断项；如实记录观测与后续方案。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v3.0 / 2026-12-15 03:45 CST（第 3 轮复验，head `60e8d73`，新增信息项 AC-RESIDUAL）
- Change history:
  - v1.0（2026-12-15 02:55 CST）：第 1 轮验收（head `d2ad264`）19 条 AC；判定 **failed**（pass 17 / fail 1 [AC-AMBIG] / deferred 1 [AC-E2E]）。
  - v2.0（2026-12-15 03:20 CST）：第 2 轮复验（head `745a1b9`）；新增 AC-FALLBACK-1/2/3 必测项；判定 **failed**（pass 18 / fail 3 [AC-FALLBACK-1/2/3] / deferred 1）。
  - v3.0（2026-12-15 03:45 CST）：第 3 轮复验（head `60e8d73`）；新增信息项 AC-RESIDUAL（不阻断）；全部 22 条既有 AC 逐条重跑；保留前两轮结论作为历史（见 [execution-report.md](execution-report.md) §Round 1 / §Round 2 History）。
