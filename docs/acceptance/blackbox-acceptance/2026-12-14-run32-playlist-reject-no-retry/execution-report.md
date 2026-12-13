# Execution Report — run32 #585 黑盒验收（歌单守护拒绝不重试）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run32-blackbox-acceptance-585
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run32-playlist-reject-no-retry/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-14 05:50 CST

## Run Summary
- Run status: **PASS**（离线候选黑盒验收；允许下游 squash 合并并部署。下游已在报告时合并并停机部署，生产整点效果待部署后复验，见 §AC-PROD）
- Started at: 2026-12-14 05:43 CST
- Ended at: 2026-12-14 06:02 CST（远端 05:55 重启、06:00 整点只读复核）
- Timezone: CST (UTC+08:00)
- Candidate under test: PR #585 head `3462478c948ae9391286fc17f3e4c0f873c9ad99`（worktree `run32-fix`，无 tracked 改动）
- Pre-fix baseline（PR 分叉点 / merge-base）= `6fe4c3aeadbadb19e41174d6b5acee62c7716703`（验收期间 `origin/main` 已前进到合并提交 `1634fc73`，不影响负向对照）
- Deployed build at start (remote): `768ec45c` (#584, pre-fix)；报告时远端仓库已前进到 `1634fc73`（#585 合并，服务停机部署中，尚未重启）
- Command/interface: `.venv/bin/python -m pytest -q`；自写探针 `probes/run32_blackbox_probe.py`；`git`/`gh`；远端 `herdr --machine ushare-play-103 pane run/read`
- Safety limits: 未合并、未部署、未改 `src/`、未 force push、未 ssh/attach/`pane focus`、未重启远端、未触碰 Appium 面板
- Isolation mode: **单 worker degraded isolation**（dispatch 禁止子代理；开发为独立先前 worker；判据取自巡检/PR 公开描述，判别力由 pre-fix 负向对照保证）
- Agent allocation and closure: 无子代理；本 worker 完成后关闭

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-SHA | TEST-SHA | 被测即候选提交 | passed | §AC-SHA |
| AC-REPRO | TEST-REPRO | 负向对照复现原症状 | passed | §AC-REPRO |
| AC-C1 | TEST-C1 | REJECTED 携带 rejected 标记 | passed | §AC-C1 |
| AC-C4 | TEST-C4 | 拒绝不重试/不 W/仍渲染原因 | passed | §AC-C4 |
| AC-C5 | TEST-C5 | 瞬时失败仍重试（防过度修复） | passed | §AC-C5 |
| AC-C6 | TEST-C6 | #584 让位短路不回退 | passed | §AC-C6 |
| AC-C7 | TEST-C7 | retry=false 对照 | passed | §AC-C7 |
| AC-SILENT | TEST-SILENT | 用户可见面不变（仍静默不广播） | passed | §AC-SILENT |
| AC-GUARD | TEST-GUARD | `PlaylistGuard` 未被改 | passed | §AC-GUARD |
| AC-CONSUMER | TEST-CONSUMER | 新键无命令层外消费者 | passed | §AC-CONSUMER |
| AC-REG1 | TEST-REG1 | 候选全量回归 | passed | §AC-REG1 |
| AC-REG2 | TEST-REG2 | 关键面冒烟 | passed | §AC-REG2 |
| AC-DIFF | TEST-DIFF | 差分负面扫描 | passed | §AC-DIFF |
| AC-CI | TEST-CI | PR CI | passed | §AC-CI |
| AC-SMOKE | TEST-SMOKE | 远端基本功能没坏 | passed | §AC-SMOKE |
| AC-PROD | TEST-PROD | 部署后整点效果 | deferred | §AC-PROD |

## Evidence Sections

### AC-SHA / TEST-SHA
- Purpose: 证明被测代码就是 PR #585 的候选提交，避免拿错构建。
- Result: passed
- Execution timestamp: 2026-12-14 05:46 CST（06:00 复核补强代码提交口径）
- Manual verification path: `evidence/candidate-binding.txt`
- Identifiers:
  - 代码+测试提交（brief 标注的被测提交）= `bc201226649c91cf5fe0ff74aa1fba2c0443b325`；
  - 报告提交 / PR head / `origin/fix/run32-playlist-reject-no-retry` / 候选 worktree HEAD = `3462478c948ae9391286fc17f3e4c0f873c9ad99`；
  - `git diff bc201226 3462478` 仅 `docs/patrol/run32-fix-report.md`（+141，docs-only）。
- Observed: 三处 `3462478` 完全一致；被测源码与 `bc201226` 相同（两者仅差报告文件）；候选 worktree `git diff origin/fix/...` 为空。
- Pass/fail basis: 完全一致。
- Residual risk: 无。

### AC-SILENT / TEST-SILENT
- Purpose: 关键回归点——修复不得把静默消息改成会发到房间里。
- Result: passed（候选与 pre-fix 用户可见面一致）
- Execution timestamp: 2026-12-14 05:59 CST
- Manual verification path: `evidence/probe-candidate.txt`、`evidence/probe-prefix.txt`
- Observed（候选）:
  ```text
  PASS|C8_rejected_silent_context|silence_calls=[True] rendered='Failed to play playlist, because Macaron 正在播放歌单，请等待'
  OBS|C9_silent_suppression|sent=[] logs=['Silent command suppressed screen message: Failed to play playlist, because Macaron 正在播放歌单，请等待']
  OBS|C9_control_broadcast|sent=['Failed to play playlist, because Macaron 正在播放歌单，请等待']
  PASS|C9_silent_not_broadcast|suppressed_sent=[] control_sent=[...]
  ```
- 对照（pre-fix）: C8/C9 同为 PASS，`silence_calls=[True]`、静默时 `sent=[]`。即修复前后用户可见面**完全相同**。
- 机制侧：`message_dispatch.py`（`Silent command suppressed screen message` 所在文件）**不在候选 diff**；修复只动 `domain.as_response()` 与 `DispatchCommand` 重试条件。
- Pass/fail basis: 静默时无出站消息、日志抑制生效；非静默对照才会发出（证明探针有判别力）。
- Residual risk: 无。

### AC-GUARD / TEST-GUARD
- Purpose: 守护规则必须不变（拒绝仍发生，只是不再重试）。
- Result: passed
- Execution timestamp: 2026-12-14 05:59 CST
- Manual verification path: `evidence/guard-and-silent-identity.txt`
- Observed:
  ```text
  pre-fix class sha256: d2a95587810915f9221587f57032ffb110d39081bd0d9b515924ec72dd0cbe65
  candidate class sha256: d2a95587810915f9221587f57032ffb110d39081bd0d9b515924ec72dd0cbe65
  IDENTICAL (0 lines differ, 59 lines each)
  ```
- 同一 `domain.py` 的 diff 只有 `PlaybackResult.as_response()` 3 行；`class PlaylistGuard` 区域零改动。
- Pass/fail basis: 类体字节一致，守护规则未变。
- Residual risk: 无。

### AC-CONSUMER / TEST-CONSUMER
- Purpose: 新增 `rejected` 键不得影响命令层之外的调用方。
- Result: passed
- Execution timestamp: 2026-12-14 05:59 CST
- Manual verification path: `evidence/guard-and-silent-identity.txt`
- Observed: `src` 中 `as_response(` 非测试调用方仅 6 个 chat 适配器（album/fav/play/playlist/radio/singer），全部 `return result.as_response()` 直接交给 `DispatchCommand`；无序列化/HTTP/外部接口消费。
- Pass/fail basis: 新键只在命令层被 `.get("rejected")` 读取，不会外泄。
- Residual risk: 新增键出现在 `error_template` 的 `format_kwargs` 合并字典中，但模板不引用它，渲染不变。

### AC-REPRO / TEST-REPRO
- Purpose: 证明同一探针能区分修复前后，避免“怎么写都 PASS”。
- Result: passed（原症状复现）
- Execution timestamp: 2026-12-14 05:45 CST
- External system/location: `PYTHONPATH=<pre-fix>/src`，基线 `6fe4c3a`
- Manual verification path: `evidence/probe-prefix.txt`
- Observed:
  ```text
  FAIL|C1_rejected_shape|rejected={'error': 'Macaron 正在播放歌单，请等待'}
  FAIL|C4_rejected_not_retried|calls=2 sleeps=[0.5] retry_events=1 warnings=["Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)..."] rendered='Failed to play playlist, because Macaron 正在播放歌单，请等待'
  PASS|C5_transient_still_retried|calls=2 sleeps=[0.5] retry_events=1
  PASS|C6_operator_deferred_not_retried|calls=1 retry_events=0 rendered=None
  ```
- Expected: pre-fix 上 REJECTED 被当瞬时失败：执行 2 次、sleep 0.5s、产生 `command.retry`、WARNING 文案与生产 `03/04/05` 整点原文一致。
- Pass/fail basis: 观测与生产日志逐字一致；探针判别力成立。
- Residual risk: 无。

### AC-C1 / TEST-C1
- Purpose: 公开结果契约：REJECTED 携带非重试标记；FAILED/STARTED 形状不变。
- Result: passed
- Execution timestamp: 2026-12-14 05:45 CST
- Manual verification path: `evidence/probe-candidate.txt`
- Observed:
  ```text
  PASS|C1_rejected_shape|rejected={'error': 'Macaron 正在播放歌单，请等待', 'rejected': True}
  PASS|C2_failed_shape|failed={'error': 'boom'}
  PASS|C3_started_shape|started={'song': '', 'singer': '', 'album': '', 'playlist': '小酌旋律'}
  ```
- Pass/fail basis: REJECTED 多出且仅多出 `rejected=True`；FAILED 无该键；STARTED 正常。
- Residual risk: 新增键仅被 `DispatchCommand` 读取（`as_response()` 的非测试调用方仅有 chat 适配器且直接返回给命令层），无其他消费方。

### AC-C4 / TEST-C4
- Purpose: 核心：确定性策略拒绝不再被当作瞬时失败（不重试/不 sleep/无 retry 事件/无 WARNING），且用户仍看到守护原因。
- Result: passed
- Execution timestamp: 2026-12-14 05:45 CST
- Manual verification path: `evidence/probe-candidate.txt`
- Observed:
  ```text
  PASS|C4_rejected_not_retried|calls=1 sleeps=[] retry_events=0 warnings=[] rendered='Failed to play playlist, because Macaron 正在播放歌单，请等待'
  ```
- Expected: 执行 1 次、无 sleep、无 `command.retry`、无 WARNING；`error_template` 仍渲染守护原因。
- Pass/fail basis: 全部满足；与生产 pre-fix `calls=2 / retrying (1/1)` 形成对照。
- Residual risk: 生产事件批次时长由真实 Appium 决定，但重试分类是纯命令层判定，结构一致。

### AC-C5 / TEST-C5
- Purpose: 防过度修复——真正的瞬时失败仍重试一次。
- Result: passed
- Manual verification path: `evidence/probe-candidate.txt`
- Observed:
  ```text
  PASS|C5_transient_still_retried|calls=2 sleeps=[0.5] retry_events=1
  ```
- Pass/fail basis: 瞬时失败路径未被误伤。

### AC-C6 / TEST-C6
- Purpose: `#584` operator 让位短路不回退。
- Result: passed
- Observed: `PASS|C6_operator_deferred_not_retried|calls=1 retry_events=0 rendered=None`
- Pass/fail basis: deferred 仍不重试、不渲染。

### AC-C7 / TEST-C7
- Purpose: 对照——retry=false 时拒绝只执行一次。
- Result: passed
- Observed: `PASS|C7_rejected_retry_disabled|calls=1 retry_events=0`
- Pass/fail basis: retry 开关语义未变。

### AC-REG1 / TEST-REG1
- Purpose: 候选全量回归。
- Result: passed
- Execution timestamp: 2026-12-14 05:45–05:50 CST
- Command: `cd run32-fix && .venv/bin/python -m pytest -q`
- Observed: `3249 passed in 286.88s (0:04:46)`，`EXIT=0`
- Evidence: evidence/pytest-full.txt
- Pass/fail basis: 0 failed；与 fix 报告声称的 3249 一致。

### AC-REG2 / TEST-REG2
- Purpose: 命令/播放/歌单关键面 + 静默/守护专项冒烟。
- Result: passed
- Command:
  - `pytest` 9 个相关文件（含新增回归 `test_rejected_playback_result_is_not_retried`）→ `130 passed in 3.55s`，`EXIT=0`（evidence/pytest-smoke-surfaces.txt）。
  - 静默 + 守护专项：`test_command_manager_silent_commands.py`、`test_message_dispatch.py`、`test_playlist_guardian.py`、`test_command_dispatch_use_case.py`、`test_playback_domain.py` → `51 passed in 1.01s`，`EXIT=0`（evidence/pytest-silent-guard.txt）。

### AC-DIFF / TEST-DIFF
- Purpose: 差分负面扫描，确认最小改动、无新隐患。
- Result: passed
- Evidence: evidence/negative-diff-scan.txt
- Observed:
  - 变更面：`docs/patrol/run32-fix-report.md`、2 个 `src`（`command/use_cases.py` +7/−1、`playback/domain.py` +3）、8 个 `tests`。
  - src 新增仅：重试条件 `and not result.get("rejected")`；`REJECTED` 返回 `{"error":..., "rejected": True}`。
  - 风险 grep（新增行）`print(`/`pdb`/`breakpoint`/`logging.disable`/`setLevel`/`getattr(`/`os.environ`/裸 `except:`/`麦位`：**none**。
- Pass/fail basis: 无双轨/降级/新开关，无调试残留，无术语误用。

### AC-CI / TEST-CI
- Purpose: PR #585 检查。
- Result: passed
- Evidence: evidence/pr-ci.txt
- Observed: `Test` = COMPLETED/SUCCESS；`mergeStateStatus` = `CLEAN`；`state` = OPEN。

### AC-SMOKE / TEST-SMOKE
- Purpose: 确认基本功能没坏（对当前部署的 pre-fix 生产构建做冒烟）。
- Result: passed
- Execution timestamp: 2026-12-14 05:43–05:46 CST
- External system/location: `ushare-play-103`；面板 `w1:pB`（服务）/`w1:p9`（shell）/`w1:p1`（Appium）
- Manual verification path: `evidence/smoke-remote.txt`
- Observed:
  - 服务进程三元组 PID `1568415/1568440/1568443` 两次观测不变（存活）。
  - 静默 `/info` 于 `05:43:57` 返回真实房间状态：`播放模式: 随机播放`、`[歌单] 小酌旋律`、`4人: Joyer(8号), Macaron(12号), Outlier(管理,9号), 𝐎𝐫𝐞𝐨.！🍪(10号)`、`定时器: 运行中，共 33 个`；房间侧被 `Silent command suppressed` 抑制，未打扰用户。
  - Appium `/session/855bd519.../source` → HTTP 200 / 84760 bytes，含「房间/在线」；`/status` 路由在该构建 404（已注明，以 active session 200 等价取证）。
  - 日志：`05:43:46` `E=0 W=3` → `05:45:55` `E=0 W=3`，无新增 W/E；3 条 W 全部是 pre-fix P4 整点原文（`03:00:01/04:00:05/05:00:04`）。
- Pass/fail basis: 基本功能健康；P4 W 的存在证明缺陷曾在生产发生且候选尚未部署，符合预期。
- Residual risk: 冒烟对象是 pre-fix 构建，不能替代候选的生产效果验证（见 AC-PROD）。

### AC-PROD / TEST-PROD
- Purpose: 部署后整点生产效果。
- Result: deferred（拒绝路径的生产样本尚未取得；部署后 06:00 为**成功播放**而非拒绝）
- Why:
  - 验收开始时远端部署 HEAD 为 `768ec45c`(#584，pre-fix)，本轮按边界不部署。
  - 验收期间（远端 `2026-12-14 05:53:17 CST`）PR #585 已被**下游节点** squash 合并（merge commit `1634fc73`），**非本 worker 操作**；`05:54:33` 停机，`05:55:29/40` 新构建重启（PID `1651707`）。
  - 部署后 **06:00 整点**：Timer `/playlist 官方 纯音乐` **播放成功**（`Playback started`），未触发歌单守护拒绝；自部署起 `playlist' failed on first attempt`=0、`Playback rejected by song protection`=0、`E=0 W=0`（evidence/post-deploy-0600.txt）。
  - 因此本次整点**未直接复现 P4 拒绝路径**，不能据此声称“拒绝时不再 retrying”已在生产验证；诚实结论为：部署健康 + 拒绝路径生产样本待取得。
- Manual verification path（下游部署节点执行）:
  1. 部署 #585 并确认服务重启后，跨至少 1 个整点 `grep "playlist' failed on first attempt" logs/UShareIPlay*.log` → 期望 **0 条**；
  2. 同窗口 `grep "Playback rejected by song protection: mode=playlist"` → 拒绝 INFO 仍存在（功能未被吞）；
  3. 确认被拒绝答复仍为 `Silent command suppressed screen message`，未广播到房间；
  4. 若当前播放者非普通用户（守护不触发），整点应正常 `Playback started`。
- Threshold: 部署后跨 ≥1 个整点无 `retrying (1/1)` W，且拒绝行为与用户侧静默保持。
- Residual risk: 若部署后仍出现该 W，说明候选未生效或另有路径，退回开发。

### 下游合并 / 部署现状（只读观察）
- `2026-12-14 05:53:17 CST`：PR #585 `state=MERGED`，merge commit `1634fc73`（由下游节点执行）。
- `2026-12-14 05:54:33 CST`：远端 `UShareIPlay.log` 记录 `stop:94 - Timer manager stopped`、`stop:407 - Application stopped`（部署停机）。
- `2026-12-14 05:55:29/40 CST`：新构建重启，PID `1651679/1651704/1651707`，`logger 设置完成`；远端 HEAD=`1634fc73`。
- `2026-12-14 06:00 CST`：整点 Timer `/playlist` **播放成功**（未触发拒绝）；自部署起 `retrying`=0、`rejected`=0、`E=0 W=0`（evidence/post-deploy-0600.txt）。
- 本 worker 全程未执行合并/部署/重启，仅经 herdr 面板只读观察。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 05:43 CST | TEST-SMOKE | Appium `/status`、`/sessions` 返回 404 `unknown command` | `acceptance_harness_gap`（路由缺失） | 改用 active session `/source`（200）+ 面板 `execute/sync 200` | 取证成功 | resolved |
| 05:46 CST | TEST-CI | 首查 Test=IN_PROGRESS、mergeState=UNSTABLE | `external_dependency_gap`（CI 未跑完） | 全量与冒烟完成后复查 | Test=SUCCESS、CLEAN | resolved |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 05:43 CST | Testing Agent | 确认远端部署 HEAD `768ec45c`、服务 PID、命令投递口 | RES-006/007 | ok | smoke-remote.txt |
| 05:43 CST | Testing Agent | 投递静默 `/info`，读真实答复 | TEST-SMOKE | 真实房间状态 | smoke-remote.txt |
| 05:43 CST | Testing Agent | Appium session `/source` | TEST-SMOKE | HTTP 200 / 84KB | smoke-remote.txt |
| 05:44 CST | Testing Agent | 本地日期/时区对齐 | — | CPS 2026-12-14 05:44 | — |
| 05:45 CST | Testing Agent | 候选 / pre-fix 探针 | C1–C7 + REPRO | 候选 7/7；pre-fix 复现 | probe-candidate/prefix.txt |
| 05:46 CST | Testing Agent | 绑定 SHA + 差分扫描 | AC-SHA/DIFF | 一致 / none | candidate-binding / negative-diff-scan |
| 05:45 CST | Testing Agent | 启动候选全量 pytest | TEST-REG1 | running | pytest-full.txt |
| 05:45–05:50 CST | Testing Agent | 远端 W/E 复查 | TEST-SMOKE | E=0 W=3 无新增 | smoke-remote.txt |
| 05:50 CST | Testing Agent | 全量完成 | TEST-REG1 | 3249 passed | pytest-full.txt |
| 05:51 CST | Testing Agent | 关键面冒烟 | TEST-REG2 | 130 passed | pytest-smoke-surfaces.txt |
| 05:56 CST | Testing Agent | 复查 PR CI | TEST-CI | SUCCESS / CLEAN | pr-ci.txt |
| 05:59 CST | Testing Agent | 补强静默/守护/消费者取证 + 专项测试 | AC-SILENT/GUARD/CONSUMER/REG2 | 9/9 探针 PASS、51 passed | probe-*, guard-and-silent-identity, pytest-silent-guard |
| 05:53 CST | （下游节点） | squash 合并 #585 | — | MERGED `1634fc73` | gh pr view |
| 05:54–05:55 CST | Testing Agent | 只读复核部署现状 | AC-PROD | 旧服务停机、未重启 | 本节 §下游合并/部署现状 |
| 05:55:29 CST | （下游节点） | #585 新构建重启 | — | PID 1651707 | post-deploy-0600.txt |
| 06:00 CST | Testing Agent | 只读复核部署后整点 | AC-PROD | 播放成功、E=0/W=0、retrying=0；未命中拒绝 | post-deploy-0600.txt |

## Final Decision
- **Verdict: PASS**
- **是否允许下游 squash 合并并部署：#585 → 允许。**（下游已在 05:53:17 CST 合并 `1634fc73`，05:54:33 起停机部署；本 worker 未参与合并/部署）
- Accepted: AC-SHA、AC-REPRO、AC-C1、AC-C4、AC-C5、AC-C6、AC-C7、AC-SILENT、AC-GUARD、AC-CONSUMER、AC-REG1、AC-REG2、AC-DIFF、AC-CI、AC-SMOKE。
- Failed: 无。
- Blocked/reopened: 无。
- Skipped force majeure: 0。
- Deferred（未验证项，部署节点复验）:
  1. **部署后整点生产效果（拒绝路径）**：06:00 已确认部署健康、`retrying`=0、`E/W`=0，但该整点 Timer playlist **播放成功（未触发拒绝）**；需在下一次“Timer playlist 被普通用户挡住”的整点确认 0 条 `retrying`，且 `Playback rejected by song protection` 仍在。
  2. **部署后静默仍生效（拒绝路径生产）**：离线已证 C8/C9 前后一致；06:00 成功播放时消息也被 `Silent command suppressed screen message` 抑制，但拒绝分支的生产静默仍需随拒绝样本复核。
  3. Appium `/status ready=true`：该构建无 `/status` 路由，以 active session `/source` 200 + `execute/sync` 200 等价取证；若下游要求字面 `/status`，需另确认 Appium 版本路由。
  4. `skip`/`pause` 的守护拒绝路径**本轮未改**：其 `guard_error` 仍会被当瞬时失败重试一次；巡检判定当前无周期性触发（事件驱动、非整点），属已知遗留、不在本轮范围。若后续出现周期性证据应另立条目。
- Open development demands: 无（本轮修复范围已闭环；遗留项 3 为巡检已明确的“不修/另跟踪”）。
- Residual risk:
  1. 生产环境事件批次含真实 Appium 同步调用，离线探针以内存替身固定状态；但“拒绝 vs 瞬时失败”的重试分类是命令层纯判定，结构一致，且 pre-fix 负向对照逐字复现生产 W。
  2. AC-PROD：部署后 #585 已健康运行（05:55 重启，06:00 整点成功播放、E=0/W=0、retrying=0），但该整点**未触发拒绝**；拒绝路径的生产确认仍需下一轮。

## 部署后追加观察（06:00 窗口）
- 部署构建 #585 启动干净、整点 Timer 正常播放、静默未破、自部署起 `retrying`/`rejected`/`W`/`E` 均为 0（evidence/post-deploy-0600.txt）。
- 但因 06:00 播放成功而非被守护拒绝，**P4 拒绝路径未被生产样本命中**；维持 AC-PROD=deferred，不据此宣称生产已验证修复生效。
- User follow-up required: **部署节点/soak 继续跨整点复验**：在下一次“Timer playlist 被普通用户播放挡住”的整点，确认不再产生 `retrying` WARNING、仍被守护拒绝、消息仍被静默；并把结果回填本报告“未验证项”。06:00 窗口已确认部署健康但未命中拒绝路径。
