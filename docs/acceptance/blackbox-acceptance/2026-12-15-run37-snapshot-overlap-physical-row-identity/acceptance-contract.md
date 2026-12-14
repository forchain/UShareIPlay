# Acceptance Contract — run37 #592 快照重叠按物理行身份消歧（PR #593）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run37-blackbox-acceptance-592
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run37-snapshot-overlap-physical-row-identity/
- source_contract: PR #593（`fix/snapshot-overlap-physical-row-identity` @ `2b5b7fd`）+ `docs/patrol/run36-accept-report.md` §2 AC-RESIDUAL + run37 验收 dispatch brief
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
- User-visible outcome: 补漏扫描（chat_backfill）的相邻快照重叠去重在 `down`/`right` 方向严格边界未命中时，不再用文本匹配兜底误删真实新行；AC-RESIDUAL 场景（上一屏 `[A,B,C]`，当前屏 `[D,E,A,B,C,LIVE]` 尾部 `[A,B,C]` 为真实新行）保留尾部真实新行与 `LIVE`；端到端热力值从 38987（少记 35553）恢复为 74540；同时真实旧重叠仍被剔除、`up`/`left` 行为不变、合法重复文本仍保留、#589/#587 不回归。
- Why this matters: 少记热力值/礼物/消息；修复动在共享 helper `GestureHandler.scroll_container_until_element`，聊天补漏与 QQ 音乐滚动均依赖其返回契约，误删/重复都会直接影响用户可见功能。
- Required completion date/context: 合并部署前完成离线黑盒验收并给出独立裁决；真机 bounds 位移校准与部署后端到端效果由部署节点在部署后复验。

## Scope
- In scope:
  - 候选构建 = PR #593 head `2b5b7fddaf71ae9ac4b72dee3a78ce7ffa7756c2`；base `origin/main` = `07867f46b7136d12bcb6e0311368ac08a9cab269`；PR 首行 `Closes #592`。
  - AC-RESIDUAL-1（快照探针）：`previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]`（尾部 `[A,B,C]` 为真实新行）→ 保留尾部真实新行与 `LIVE`；`down`/`right` 与带 bounds 变体均验证。
  - AC-RESIDUAL-2（端到端 down 热力值）：上一屏 `[G1=+16666, G2=+9999, G3=+8888, D]`，当前屏 `[G4=+2222, G5=+1212, ANCHOR, G1, G2, G3, LIVE]` → 期望热力值 **74540**；run36 实测 38987（少记 35553）；验证 G1/G2/G3 各被真实处理两次（首屏 1 次 + 尾部真实新行 1 次）、G4/G5 各 1 次、感谢消息 8 条。
  - AC-回归-1：真实旧重叠仍被正确剔除（严格边界匹配路径未被破坏；带 bounds 的位移对齐真实旧重叠也剔除）。
  - AC-回归-2：`up` / `left` 方向行为不变。
  - AC-回归-3：合法重复文本仍被保留（同屏连发两次同一礼物→处理两次；跨批同文本再次处理；跨屏合法重复不被文本兜底误删）。
  - AC-回归-4：#589 修复不回归（同一 `chat_backfill` 批内相同礼物公告只派发一次）；#587 修复不回归（受理确认先于 `play_next`）。
  - 差分扫描：`origin/main` 版本（prefix `07867f4`）vs PR 分支版本（candidate `2b5b7fd`）在同一批输入上的输出差分，确认只改变应改变的行为。
  - 候选全量 pytest + 相关回归 + 冒烟 + ruff/compileall + 启动自检 + 差分负面扫描 + PR CI；远端只读健康冒烟。
- Out of scope:
  - 合并、部署、关 issue、修改远端文件、重启服务、向房间发消息。
  - 真机部署后 `chat_backfill` 长时滚动窗口与 bounds 像素位移实测（本轮不部署、不操作房间）。
  - 不在验收中改产品代码；发现问题只写报告并给出最小修正建议。
- Non-goals:
  - 不以开发者单测代替独立探针证据（开发者单测只作回归面）。
  - 修正产品代码或提交修复。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（本 dispatch）。
- Development Agent: run37 修复 worker（worktree `run37-fix`，分支 `fix/snapshot-overlap-physical-row-identity`，HEAD `2b5b7fd`）；已结束，本轮不再启动。
- Testing Agent: 本验收 worker（worktree `run37-accept`，独立写验收产物与探针，只读产品代码）。
- Isolation: dispatch 禁止子代理 → 单 worker degraded isolation（与 run30/run32/run35/run36 相同）；候选源码以只读临时检出（`git archive 2b5b7fd`）运行，判据取自 PR 公开描述、run36 验收报告 §2 与协调者 dispatch SPEC；判别力由 pre-fix 负向对照（`07867f4`）保证。

## Resources And Preconditions
- Environment: macOS 本机；候选源码 `/tmp/run37_accept_work/candidate`（`git archive 2b5b7fd`）；pre-fix 负向对照 `/tmp/run37_accept_work/prefix`（`git archive 07867f4`）；解释器 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3）。
- Accounts / permissions: 本机只读；远端仅经 `herdr --machine ushare-play-103 pane list/read/process-info` 只读观测；不 ssh、不 scp、不 attach、不 `pane focus`、不改远端文件、不重启、不投递命令。
- Credentials / config: 候选复用仓库 `.venv`；`config.yaml` 只读（仅加载自检）。
- External systems: GitHub PR #593（`gh pr view`）；远端 `ushare-play-103` 服务面板（只读健康冒烟）。
- Data access: 仅公开接缝（`GestureHandler.scroll_container_until_element` 返回契约、`MessageManager.process_missed_messages`/`dispatch_intake`、`NextCommand.do_process`、服务日志、PR CI）。
- Safety limits: 不合并、不部署、不改 `src/`、不 force push；不向真实房间发消息；远端只读。
- Precheck Status: passed（离线；真机部署后 E2E 项 deferred）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-SHA | 被测构建就是 PR #593 候选提交 | PR head / branch remote / archive commit 三处一致 = `2b5b7fd`；PR 首行 `Closes #592` | evidence/candidate-binding.txt | passed |
| AC-REPRO | pre-fix 同口径复现原症状（探针判别力） | prefix `07867f4`：快照丢 `[A,B,C]`；端到端 heat 38987（少记 35553） | evidence/probe-snapshot-prefix.txt / probe-pipeline-prefix.txt | passed |
| AC-RESIDUAL-1 | 快照探针保留尾部真实新行与 `LIVE`（AC-RESIDUAL-1） | `down`/`right` 无 bounds + `down` 带 bounds：观测 `['LIVE','C','B','A','E','D','C','B','A']` | evidence/probe-snapshot-candidate.txt | passed |
| AC-RESIDUAL-2 | 端到端 down 热力值 74540，无少记/多记 | `MessageManager.process_missed_messages`：heat=74540；G1/G2/G3 各 2 次（首屏 + 尾部真实新行）、G4/G5 各 1 次；thanks=8 | evidence/probe-pipeline-candidate.txt | passed |
| AC-回归-1 | 真实旧重叠仍被正确剔除 | 严格边界 down/up/left + 带 bounds 位移对齐 down/right 均只收集新行；端到端重叠礼物只派发一次（heat 12345/GIFT_count=1） | evidence/probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | passed |
| AC-回归-2 | `up`/`left` 方向行为不变 | 无重叠全保留、严格边界剔除、非边界重复结构不误删；差分扫描与 prefix 完全一致 | evidence/probe-snapshot-candidate.txt / diff-scan.patch | passed |
| AC-回归-3 | 合法重复文本仍被保留 | 同屏两条 G 均保留；跨屏合法重复保留；端到端同屏两礼物 heat=24690/GIFT=2；跨批两次 dispatch heat=24690/GIFT=2 | evidence/probe-snapshot-candidate.txt / probe-pipeline-candidate.txt | passed |
| AC-回归-4 | #589 同批礼物去重不回归；#587 确认先于 play_next 不回归 | 端到端重叠礼物只派发一次；独立探针 `AC_REG4_ACK_BEFORE_PLAY_NEXT order=['screen','play_next']`；既有测试通过 | evidence/probe-pipeline-candidate.txt / probe-ack-candidate.txt / pytest-related-candidate.txt | passed |
| AC-DIFF | 差分扫描只改变应改变的行为 | prefix vs candidate 逐 case 差分：strict/up/left/同屏重复/带 bounds 一致；仅 RESIDUAL、无 bounds append-live 保守保留、跨屏合法重复按预期改变 | evidence/diff-scan.patch / diff-prefix.txt / diff-candidate.txt | passed |
| AC-REG1 | 候选全量 pytest | 全量 passed、0 failed、exit 0（数字见执行报告） | evidence/pytest-full-candidate.txt | passed |
| AC-REG2 | 相关回归与冒烟 | 相关 9 文件 + 冒烟集合 passed；独立探针全过 | evidence/pytest-related-candidate.txt / pytest-smoke-candidate.txt / probe-*.txt | passed |
| AC-LINT | 仓库既有 ruff 静态检查 | `ruff check --select F,E9` 改动文件 All checks passed；compileall exit 0 | evidence/ruff-compileall.txt | passed |
| AC-STARTUP | 导入与配置加载自检 | `import ushareiplay.__main__` + `ConfigLoader.load_config('config.yaml')` exit 0 | evidence/startup-selfcheck.txt | passed |
| AC-CI | PR #593 CI | `Test` SUCCESS；mergeState CLEAN / MERGEABLE | evidence/negative-diff-scan.txt | passed |
| AC-SMOKE | 远端只读基本功能冒烟（pre-fix 生产构建） | w1:pB `bash ./run.sh` / `uv run ushareiplay` 存活，日志最新 05:47:43；w1:p1 Appium 存活 | evidence/smoke-remote.txt | passed |
| AC-E2E | 部署后真机补漏端到端（真实 bounds 位移 / 长时滚动窗口） | 需部署候选 + 真实房间/设备；本轮禁止部署 | 下游部署节点复验 | deferred |

## Failure Classification
按 `references/failures-and-remediation.md`：
- 离线可复现失败：`system_defect`，记录最小复现与最小修正建议后交回协调者，不改生产代码。
- 真机/部署依赖：`external_dependency_gap` → deferred，明确补验路径。
- 探针自身错误：修正探针后重跑一次。
- 已知残余局限（同文本 + 同几何位移固有歧义、无 bounds 保守路径、真机位移容差未校准）如实记录为残留风险，不伪造通过。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-15 05:50 CST（run37 第 1 轮验收，head `2b5b7fd`）
- Change history:
  - v1.0（2026-12-15 05:50 CST）：初始契约，16 条 AC（AC-E2E deferred）。
