# Testing Checklist — run65 验收（PR #606）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run65-recovery-dispatch-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-DIFF | AC-DIFF | 确认 PR 差分仅预期文件、配置/脚本未改、无新增轮询日志/`getattr` | 本地 worktree `run65-fix`（HEAD `67b1b4c`） | `git diff --name-status/--stat/--check origin/main...HEAD`；扫描新增 `src/` 行；`py_compile` | 仅 3 src + 3 tests + 修复报告；config/脚本/巡检副本未改；diff --check 无输出；新增 src 无轮询日志/`getattr`；编译通过 | `diff-scan.txt`、`diff-log-silence.txt` | 任何预期外文件或护栏违反 → FAIL 并报告编排者 | passed |
| TEST-PROBE-BASE | AC-FIX-DISPATCH / AC-FIX-BUDGET / AC-EVENT-CONTRACT / AC-REGRESS-CONN / AC-REGRESS-RECOVERY | 证明探针能在修复前（baseline）复现两处缺陷并确认回归不变量 | baseline worktree `/tmp/run65-acc-old` @ `origin/main` `1a61c63` | `PYTHONPATH=src .../python probes/run65_probe.py` | `AC-FIX-1` PRE-FIX（`dispatch_s≈0.62s`、慢写 5 次阻塞总耗时≈1.55s）；`AC-FIX-2` PRE-FIX（0.4s 预算实测≈1.87s）；`AC-EVENT-CONTRACT`/`AC-REGRESS-*` PASS | `probe-baseline.txt` | baseline 若不能复现 → 对应 AC FAIL（探针判别力不足） | passed |
| TEST-PROBE-CAND | AC-FIX-DISPATCH / AC-FIX-BUDGET / AC-EVENT-CONTRACT / AC-REGRESS-CONN / AC-REGRESS-RECOVERY | 验证 candidate 修复后行为：派发有界、读有墙钟预算、事件契约与正常路径保持 | candidate worktree `run65-fix` @ `67b1b4c` | 同一 `probes/run65_probe.py`（不改脚本） | `AC-FIX-1` PASS（`dispatch_s≈0.0003s`、调用总耗时≈0.0003s、flush 前 0 次慢写）；`AC-FIX-2` PASS（0.4s 预算实测≈0.41s、`ReadTimeoutError`、`BoundedAppiumConnection`）；`AC-EVENT-CONTRACT`/`AC-REGRESS-*` PASS | `probe-candidate.txt` | 任一 AC 失败 → FAIL，报告编排者由修复节点处理 | passed |
| TEST-PYTEST-TARGETED | AC-PYTEST-TARGETED | 定向回归 + 架构护栏 + 观测冒烟 | candidate/baseline worktree；venv pytest 9.0.2 | 运行 10 文件（candidate）/ 同子集 9 文件（baseline，新文件不存在） | candidate `91 passed`；baseline `88 passed`；含 `test_architecture_boundaries.py` | `pytest-targeted-candidate.txt`、`pytest-targeted-baseline.txt` | 任一 failed → FAIL | passed |
| TEST-PYTEST-FULL | AC-PYTEST-FULL | 候选全量回归无失败 | candidate worktree | `PYTHONPATH=src .../pytest -q`（后台，记录 `FULL_EXIT`） | `0 failed / 0 skipped`；`FULL_EXIT=0` | `pytest-full-candidate.txt` | 任一 failed → FAIL | passed |
| TEST-PR-CI | AC-CI / AC-SCOPE | PR 元数据、CI 与范围核对（只读） | `gh`（活跃账号 `OutlierChainer`，不切账号） | `gh pr checks 606`、`gh pr view 606 --json ...`、`gh issue list`（open / ready-for-agent）、`gh pr list --state open` | `Test pass 5m20s`；OPEN/MERGEABLE/CLEAN；head `67b1b4c`、base `1a61c63`；open issues `[]`、ready-for-agent `[]`；open PR 仅 #606；PR 含 2 提交（合并须 squash）且无 `Closes` | `pr-metadata.txt`、`issue-check.txt` | CI 失败/非 CLEAN → NO-GO 并报告；有无关联 issue 需如实记录 | passed |
| TEST-REMOTE-SNAP1 | AC-REMOTE-HEALTH / AC-REMOTE-STATE / AC-REMOTE-CHAIN / AC-REMOTE-REGRESSION | 验收前远端基线 + 只读健康/状态/事件核查 | herdr `ushare-play-103`，`w1:pA`（仓库 shell，注入前核对 title+cwd）；脚本 `/tmp/run65_accept_probe.sh` | 运行只读快照脚本（base64 上传）→ 输出 `/tmp/run65_accept_snap1.out` | 21:42:52 CST：HEAD `c0b9bfb`（main/v0.352.4，修复未部署）；PIDs `3752640/3752661/3752664`、Appium `2880692/2880695`、uiautomator2 `3880791`；Appium 200/ready；adb 双设备；主日志 2970 行 W=26 E=1 TB=0；events 51996（WARNING 1 为已知 20:18:16）；`status.json` `InChatReady`+双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id 一致、`timers_running=false`；锁 179/179、cbf 50/50、TB_IN_LOCK=0；room_state 未变 | `remote-snap1.txt` | 健康异常/新 W/E/TB → 如实记录并评估判定；不自行修复 | passed |
| TEST-REMOTE-SNAP2 | AC-REMOTE-HEALTH / AC-REMOTE-STATE / AC-REMOTE-CHAIN / AC-REMOTE-REGRESSION | 5+ 分钟后第二次快照：日志/状态/事件推进，观察窗无新增异常 | 同上；间隔 383s（21:42:52→21:49:15） | 同一脚本 → `/tmp/run65_accept_snap2.out` | 21:49:15 CST：PIDs/Appium/adb 全部不变；主日志 2972 行 (+2 行，仅 2 条 I)，W/E 计数不变，TB=0；chat 576→578；events 51996→52374（仍仅 1 条 WARNING=同一 20:18:16），reinit/recovery 计数不变（1/1/1/0），`state.ready` 17238→17364（last 21:49:14），`state.snapshot` 同步推进；`status.json` ts 21:49:14 同字段；锁/room_state 不变；`>300s=1` 仍为历史 391s | `remote-snap2.txt` | 观察窗出现新 W/E/TB/`recovery.failed`/空窗 → 记录并评估 | passed |
| TEST-REMOTE-GAPS | AC-REMOTE-REGRESSION | 确认恢复后无新 >300s `state.ready` 空窗；>90s 空窗仅已知项 | 远端最新 run `events.jsonl`（只读） | python 提取 `state.ready` 相邻间隔 >90s | 6 条 >90s：103s(12:00 Timer)、96s(16:18)、**391s(20:16→20:22 历史样本)**、98/137/131s(20:23–20:29 恢复后窗口)；20:29 后无新增；`>300s` 仅 1 条历史 | `remote-ready-gaps.txt` | 出现新 >300s → 记录并评估对 GO/NO-GO 影响 | passed |
| TEST-LIVE | AC-LIVE / AC-CONTENTION / AC-PROD | 说明真机路径未演练、争用归因未证实、部署后复核未执行 | 远端仍 `c0b9bfb`（修复未部署）；无主机监控；验收阶段禁止部署 | 核对远端 HEAD/tag、既有 20:18:16 样本仍在 events、状态/日志无修复版特征 | 修复的 `dispatch_s`/墙钟预算行为只能在本地 baseline/candidate 差分中观察；远端无修复版真实样本 → **DEFER**，写「该缺陷难复现，修复路径未被真机演练」 | 本清单、`remote-snap1.txt`、`remote-snap2.txt` | 不得因此宣称真机已修复 | deferred |
| TEST-ARCHIVE | AC-ARCHIVE | 交付制品与报告（不改代码/不提交） | 本地 worktree | 检查目录与 `git status --short` | `acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/run65_probe.py`、`evidence/*`、`docs/patrol/run65-accept-report.md`；产品代码无改、无 commit/push | 目录清单、执行报告 | 若误改产品代码或提交 → 立即报告编排者 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地只读 git / pytest / 自写探针（baseline/candidate worktree）；`gh` 只读；远端 `herdr --machine ushare-play-103 pane list|read|run` 仅注入已核对 title+cwd 的 `w1:pA`，脚本/输出落 `/tmp/run65_accept_*`。
- Disallowed observations: 不 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；不向 `./appium.sh`(p1)、`bash ./run.sh`(pB)、`tail -f ../logs/chat.log`(p3)、`sqlite_web`(p6) 注入；不读其他 1,440 个 artifacts run；不投递机器人命令；不 `adb connect`。
- External side-effect limits: 远端零写入（仅 `/tmp/run65_accept_*`）；不改 `data/room_state.json`/`config*.yaml`/`appium.sh`/遗留物；不重启服务；不合并/部署/提交；不代操作者 `/timer start`。
- Retry/remediation limits: 探针/测试失败则如实记录并分类；不自行修改产品代码；最多重跑一次同一探针验证偶发（本轮未需要）。
- Prerequisite dependencies: RES-001..RES-010 全部 passed（见 `precondition-report.md`）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-DIFF | 21:46 CST | 21:46 CST | passed | `evidence/diff-scan.txt`、`evidence/diff-log-silence.txt` | 7 files (574+/5-)；config/scripts 未改；`diff --check` 干净；新增 `while True` 为 daemon 线程循环非轮询；无 `getattr`；py_compile ok |
| TEST-PROBE-BASE | 21:44 CST | 21:44 CST | passed（PRE-FIX 复现） | `evidence/probe-baseline.txt` | `dispatch_s=0.6239s`、`call_elapsed=1.5456s`；chunked `1.8726s`/0.4s；`AppiumConnection`；契约/回归 PASS |
| TEST-PROBE-CAND | 21:45 CST | 21:45 CST | passed | `evidence/probe-candidate.txt` | `dispatch_s=0.0003s`、`call_elapsed=0.0003s`；chunked `0.4070s`/0.4s；`BoundedAppiumConnection`；契约/回归 PASS |
| TEST-PYTEST-TARGETED | 21:45 CST | 21:45 CST | passed | `evidence/pytest-targeted-candidate.txt`、`evidence/pytest-targeted-baseline.txt` | candidate 91 passed / baseline 88 passed（同子集） |
| TEST-PYTEST-FULL | 21:46 CST | 21:51 CST（见 evidence） | passed（见证据） | `evidence/pytest-full-candidate.txt` | 全量结果以该文件为准 |
| TEST-PR-CI | 21:46 CST | 21:46 CST | passed | `evidence/pr-metadata.txt`、`evidence/issue-check.txt` | `Test pass 5m20s`；CLEAN/MERGEABLE；open issues `[]` |
| TEST-REMOTE-SNAP1 | 21:42:52 CST | 21:42:53 CST | passed | `evidence/remote-snap1.txt` | 基线健康；旧构建 `c0b9bfb`；仅 1 条已知 WARNING |
| TEST-REMOTE-SNAP2 | 21:49:15 CST | 21:49:16 CST | passed | `evidence/remote-snap2.txt` | 383s 后 PIDs/状态不变，日志/事件推进，无新 W/E/TB |
| TEST-REMOTE-GAPS | 21:50 CST | 21:50 CST | passed | `evidence/remote-ready-gaps.txt` | 6 条 >90s；`>300s=1` 仅历史 391s |
| TEST-LIVE | 21:52 CST | 21:52 CST | **deferred** | 本清单、执行报告 | 该缺陷难复现，修复路径未被真机演练 |
| TEST-ARCHIVE | 21:52 CST | 21:52 CST | passed | 本目录、`docs/patrol/run65-accept-report.md` | 未改产品代码、未 commit/push |
