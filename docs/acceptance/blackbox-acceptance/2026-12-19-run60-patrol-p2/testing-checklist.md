# Testing Checklist — run60 巡检两项 P2 修复（PR #600）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run60-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run60-patrol-p2/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-P2A | AC-P2A | 房间外壳在屏但缺 `message_content` 且事件持续命中时，≥20s 必须恢复；关聊天窗可恢复不 back；阈值前/就绪/UI busy 不误触发；无事件未知页 back 保留 | fix worktree `216af3d`（候选）；主工作区 main `7ddbc32`（修复前基线）；`probes/probe_run60_accept.py` | ①`process_current_screen()` 非就绪+事件命中，时钟 +21s 再跑；②关闭回调后页面变就绪；③阈值 10s；④就绪页 +60s；⑤UI busy +60s；⑥无事件非就绪页 | ①候选 `recovery.attempted=True`、close/switch/press_back 各 1、有 `missing message_content` WARNING；基线不恢复→失败；②候选 close 后 ready_rechecked、不 switch/不 back、有 `Recovered Soul ready page` INFO；基线失败；③④⑤⑥两边均不误触发/保留既有 back | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选失败 → FAIL，停合并/部署；不降低判据 | passed（候选 6/6；基线核心 2 例 failed） |
| TEST-P2B | AC-P2B | 首次资料卡超时后重新定位行再点一次；延迟卡片复检不重点；最多 2 次给 up；`close()` 诚实；`manage_admin` 失败前显式 dismiss 卡片 | 同上；`SoulOnlineDrawerDriver` + 独立屏幕替身；`ManageAdmin` + `InMemoryOnlineDrawerDriver` 子类 | ①首等超时、第二次等到卡片；②首等超时但卡片延迟出现；③两次都无卡片；④正常卡片首点即出；⑤`ivClose` 点了不消失；⑥正常关闭消失；⑦`open_member_profile` 返回 False 但 card_open=True | ①候选 True + 2 次 click + 2 次重新查行；基线 False→失败；②候选 True + 1 次 click；基线 False→失败；③候选 False + 2 次 click；基线 1 次→失败；④两边 True + 1 click；⑤候选 False；基线 True→失败；⑥两边 True；⑦候选 journal 含 `card:dismiss`（且无 back）；基线无→失败 | 同上 | 候选失败 → FAIL | passed（候选 7/7；基线核心 5 例 failed） |
| TEST-TARGETED | AC-TESTS | PR 修改测试 + 相关既有测试全绿 | fix worktree | `PYTHONPATH="$PWD/src:$PWD" .venv/bin/python -m pytest tests/test_event_processing_interface.py tests/test_event_manager_runtime_context.py tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py tests/test_room_admin_use_case.py -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | 失败 → FAIL | passed（178 passed in 3.76s） |
| TEST-FULL | AC-FULL | 全量单测无回归 | fix worktree | `PYTHONPATH="$PWD/src:$PWD" .venv/bin/python -m pytest tests/ -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed（3334 passed in 303.57s；FULL_EXIT=0） |
| TEST-LINT | AC-LINT | ruff F/E9 无新增 | 候选 vs 基线 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 个 py 文件 | 候选告警 ≤ 基线（均为既有 F541）；改动行无新增 | `evidence/ruff.txt` | 新错误 → FAIL | passed（候选 1 = 基线 1，既有 F541，无新增） |
| TEST-CI | AC-CI | PR #600 CI 通过 | GitHub PR #600 | `gh pr checks 600`；`gh pr view 600` | `Test pass`；CLEAN / MERGEABLE | `evidence/pr-ci.txt` | pending/fail → 等待或停 | passed（Test pass 6m30s；CLEAN/MERGEABLE） |
| TEST-MERGE | AC-MERGE | squash 合并单一提交 + 自动 tag/release | GitHub PR #600；gh=forchain | `gh pr merge 600 --squash --delete-branch`；核对 PR / mergeCommit / `origin/main` / 提交数 / 树 diff；等自动 tag/release | MERGED；mergeCommit = `origin/main`；相对合并前新增提交 = 1；PR head 树 diff 空；自动 tag/release（不手工打 tag） | `evidence/merge-result.txt`、`run60-deploy-report.md` §2 | 不一致 → 记录并停 | passed（db32b83；1 commit；树 diff 空；tag/release v0.350.2） |
| TEST-DEPLOY | AC-DEPLOY | herdr 面板部署 + 部署后 ≥2 次快照 | herdr `ushare-play-103` 面板 `w1:pA`/`w1:pB`/`w1:p1` | `w1:pA` `git fetch && git pull --ff-only origin main` → SIGTERM 旧 SharePlay 三件套 → `w1:pB` `bash ./run.sh`（Appium 健康不重启）→ 部署后快照 | 新三件套 PID/启动时间；HEAD=新 SHA；Appium 200/ready（原 PID 未变）；adb 双设备；主日志推进且 W/E/TB；`status.json` `timers_running`/party/ui_lock/queue；`room_state.json` sha 未变 | `evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap*.txt` | adb 不可用即终止并记录；Appium 不健康先建链 | passed（新 PIDs 3562736/3562764/3562768（22:13:18–19）；Appium 未重启；4 次快照；W/E/TB=0） |
| TEST-SMOKE | AC-SMOKE | 部署后真机启动与主干冒烟（登录/房间/座位/消息/定时器） | 部署后主日志、events.jsonl、status.json | 读取启动段与部署后新增日志/事件；只读观察 | 启动标记齐全；`state.ready` 持续推进且快照含 `message_content`；房间/座位/Timer 状态正常；无新增周期性 W/E/TB、无停机标记；`room_state.json` 未变 | `evidence/post-deploy-snap*.txt`、`run60-deploy-report.md` §3 | 异常 → 记录并评估 | passed（state.ready=22；missing_mc=0；/seat 3 业务拒绝 silent INFO；timers_running=true；W/E/TB=0） |
| TEST-LIVE | AC-LIVE | 真机复验 P2-A/P2-B（基线 vs 部署后观察窗） | 部署前后只读日志/events | 独立日志探针 run：锚点/ready gap/恢复日志/`manage_admin` E/`sender_nickname`/press_back | 基线已复现（294s anchors-only run、E=1、press_back=2、`missing message_content anchor`=0、恢复日志=0）；观察窗若出现非就绪应见 WARNING+恢复 INFO 且 ready gap <90s；`/admin 1` 若出现确认 success 且无 E/press_back；无样本 → **DEFER** 并写残留风险；不得伪造复现 | `evidence/baseline-external-probe.txt`、`evidence/post-deploy-probe*.txt`、`run60-deploy-report.md` §4 | 不得伪造证据；观察到复发按实际记录并评估 PASS/FAIL | **deferred**（基线复现；部署后观察窗无复发签名、无触发样本） |
| TEST-ISSUE | AC-ISSUE | issue 巡检 | 本地 gh | `gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json ...`；`--assignee forchain --state open --label ready-for-agent --json ...` | 两次均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | 出现 ready-for-agent issue 且属本轮修复范围 → 评估并报告 | passed（两查询 `[]`） |
| TEST-CLEANUP | AC-CLEANUP | 归档与收尾清理 | 本地 Orca / git / gh | 复制 fix 报告并核对 sha256；删 worktree 与临时分支；提示上游 agent 退出 + `worker-stop` 兜底；归档 docs 单提交 push；复查 issue；远端遗留物只读核对 | worktree/分支无 run60 残留；单个 docs 提交只含 docs；上游 patrol/fix `state=succeeded` 且退出/released；远端遗留物未动 | `run60-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | 残留 → 记录并处理 | passed（worktree/分支无残留；worker-stop；归档 docs 提交） |

## Execution Constraints
- Allowed commands/interfaces: 本地 `.venv/bin/python -m pytest` / `uvx --python 3.13 --isolated ruff` / `git` / `gh` / `orca orchestration`；远端只用 `herdr --machine ushare-play-103 pane list|read|run`。
- Disallowed observations: 不修改产品代码；不读密钥；不触碰远端遗留物/未跟踪文件；不绕过 herdr 直连远端。
- External side-effect limits: 不 `kill -9`；不重启健康 Appium；不投递 `:` 命令；不手工打 tag；不 force push；不 `session attach`/`pane focus`/`server stop`。
- Retry/remediation limits: 探针/测试失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-013 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-P2A | 2026-12-19 22:04 CST | 22:04 CST | passed | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选 6/6 passed；基线核心 2 failed，负向控制 4 passed |
| TEST-P2B | 2026-12-19 22:04 CST | 22:04 CST | passed | 同上 | 候选 7/7 passed；基线核心 5 failed，负向控制 2 passed |
| TEST-TARGETED | 2026-12-19 22:05 CST | 22:05 CST | passed | `evidence/pytest-targeted-candidate.txt` | 178 passed in 3.76s |
| TEST-FULL | 2026-12-19 22:05 CST | 22:10 CST | passed | `evidence/pytest-full-candidate.txt` | 3334 passed in 303.57s；FULL_EXIT=0 |
| TEST-LINT | 2026-12-19 22:05 CST | 22:05 CST | passed | `evidence/ruff.txt` | 候选 1 告警 = 基线 1 告警（既有 F541）；无新增 |
| TEST-CI | 2026-12-19 22:04 CST | 22:04 CST | passed | `evidence/pr-ci.txt` | Test pass 6m30s；CLEAN / MERGEABLE |
| TEST-MERGE | 2026-12-19 22:11 CST | 22:12 CST | passed | `evidence/merge-result.txt` | MERGED db32b83 @ 14:11:24Z；1 commit；树 diff 空；tag/release v0.350.2 |
| TEST-DEPLOY | 2026-12-19 22:12 CST | 22:17 CST | passed | `evidence/deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1/2/3/4.txt` | 新 PIDs 3562736/3562764/3562768（22:13:18–19）；Appium 未重启；4 次快照；W/E/TB=0 |
| TEST-SMOKE | 2026-12-19 22:13 CST | 22:17 CST | passed | `evidence/post-deploy-snap1/2/3/4.txt`、`post-deploy-probe1/2.txt`、`post-deploy-command-check.txt` | state.ready 22；22 次快照含 message_content；/seat 3 业务拒绝 silent INFO；timers_running=true |
| TEST-LIVE | 2026-12-19 22:08 CST | 22:17 CST | **deferred** | `evidence/baseline-external-probe.txt`、`post-deploy-probe1/2.txt` | 基线复现 P2 签名（294s run、E=1、press_back=2）；部署后观察窗无复发签名、无触发样本 |
| TEST-ISSUE | 2026-12-19 22:09 CST | 22:09 CST | passed | `evidence/issue-check.txt` | 两查询 `[]` |
| TEST-CLEANUP | 2026-12-19 22:17 CST | 22:20 CST | passed | `run60-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | worktree/分支无残留；worker-stop alreadySettled；归档 docs 提交 push |
