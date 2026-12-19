# Testing Checklist — run59 巡检三项 P2 修复（PR #599）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run59-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run59-patrol-p2/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-19-run59-patrol-p2/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-P21 | AC-P21 | 补漏回底重排后实时重读同一条礼物行不重复派发；AC-SAME 与窗口外跨批不受误伤 | fix worktree `ebe2378`（候选）；主工作区 main `e2cd57b`（修复前基线）；自写探针 `probes/probe_run59_accept.py` | ①`observe(["anchor"])` → `dispatch_intake([GIFT])` → `process_missed_messages(anchor)`（回底）→ `observe(["anchor", GIFT])` → `dispatch_intake`；②同批 `[GIFT, GIFT]`；③受控时钟推进 11s 后再次 `dispatch_intake([GIFT])` | ①候选：`critical` 日志 1 次、`@🍪 谢谢` 1 条；基线应为 2/2 失败；②两边均 2 次/2 条；③两边均 2 次/2 条 | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选失败 → FAIL，停合并/部署；不降低判据 | passed（候选 9/9；基线 P2-1 核心 1 failed） |
| TEST-P22 | AC-P22 | `click_element_at` 遇 stale 返回 False、无 ERROR+Traceback、只记 1 条 WARNING；非 stale 异常仍 ERROR；正常点击 True | 同上；`GestureHandler` + 假 driver/logger/element（`size` 或 `location` 抛 `StaleElementReferenceException`） | ①stale `size`；②stale `location`；③`RuntimeError`；④正常元素 | ①/②候选：`False`、`errors == []`、`warnings == 1`；基线：`False` 但 `errors == 1`（含 Traceback）→ 失败；③两边均 `errors == 1`；④两边均 `True` | 同上 | 候选失败 → FAIL | passed（候选 4/4；基线 stale 2 例 failed） |
| TEST-P23 | AC-P23 | 发送后旧 `input_box` 隐藏但聊天窗仍开 → 收尾按实时查询关闭；常规路径仍关闭 | 同上；`SoulHandler.__new__` + 假 UI（`wait_for_element_clickable('input_box')` 返回 displayed=False 的旧元素，`is_chat_window_open()` 实时查询为 True） | ①`send_message("hello")` with stale held input box；②常规 `send_message("hello")` | ①候选：`is_chat_window_open() is False` 且出现 `click_element_at:live_input_box`；基线：聊天窗仍 True → 失败；②两边均 `False` | 同上 | 候选失败 → FAIL | passed（候选 2/2；基线 stale 1 failed） |
| TEST-TARGETED | AC-TESTS | PR 修改测试 + 相关既有测试全绿 | fix worktree | `PYTHONPATH="$PWD/src" .venv/bin/python -m pytest tests/test_chat_reobservation_dedup.py tests/test_gesture_handler.py tests/test_soul_handler_chat_window.py tests/test_backfill_gift_receive_dedup.py tests/test_chat_backfill_dedup.py tests/test_room_profile_notice.py -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | 失败 → FAIL | passed（134 passed in 13.60s） |
| TEST-FULL | AC-FULL | 全量单测无回归 | fix worktree | `PYTHONPATH="$PWD/src" .venv/bin/python -m pytest tests/ -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed（3324 passed in 307.44s） |
| TEST-LINT | AC-LINT | ruff F/E9 无新增 | 候选 vs 基线 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 6 个 py 文件 | 候选告警 ≤ 基线（均为既有 F541/F401）；改动行无新增 | `evidence/ruff.txt` | 新错误 → FAIL | passed（候选 5 = 基线 6 减 1 既有 F401，无新增） |
| TEST-CI | AC-CI | PR #599 CI 通过 | GitHub PR #599 | `gh pr checks 599`；`gh pr view 599` | `Test pass`；MERGEABLE / CLEAN | `evidence/pr-ci.txt` | pending/fail → 等待或停 | passed（Test pass 5m37s；CLEAN/MERGEABLE） |
| TEST-MERGE | AC-MERGE | squash 合并单一提交 + 自动 tag/release | GitHub PR #599；gh=forchain | `gh pr merge 599 --squash --delete-branch`；核对 PR / mergeCommit / `origin/main` / 提交数 / 树 diff；等自动 tag/release | MERGED；mergeCommit = `origin/main`；相对合并前新增提交 = 1；PR head 树 diff 空；自动 tag/release（不手工打 tag） | `evidence/merge-result.txt`、`run59-deploy-report.md` §2 | 不一致 → 记录并停 | passed（bddcb92；1 commit；tag v0.349.2） |
| TEST-DEPLOY | AC-DEPLOY | herdr 面板部署 + 部署后 ≥2 次快照 | herdr `ushare-play-103` 面板 `w1:pA`/`w1:pB`/`w1:p1` | `w1:pA` `git fetch && git pull --ff-only origin main` → SIGTERM 旧 SharePlay 三件套 → `w1:pB` `bash ./run.sh`（Appium 健康不重启）→ 3 次快照（15:49:56 / 15:52:31 / 16:00:55） | 新三件套 `3480724/3480750/3480753`（15:49:33 CST）；HEAD=`bddcb92`；Appium 200/ready（PID `2880692/2880695` 未变）；adb 双设备；主日志 79→136→182 行，W=0 E=0 TB=0；`status.json` `timers_running:true`、`party_id_*=FM15321640`、`ui_lock=unlocked`、`queue_size=0`；`room_state.json` sha256 `71a68c27…` 未变 | `evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap1/2/3.txt` | adb 不可用即终止并记录；Appium 不健康先建链 | passed |
| TEST-SMOKE | AC-SMOKE | 部署后真机启动与主干冒烟（登录/房间/座位/消息/定时器） | 部署后主日志、events.jsonl、status.json | 读取启动段与部署后新增日志/事件；只读观察 | 启动标记齐全；`state.ready`=395（15:50:50→16:03:25）且 395 次 `state.snapshot` 均含 `message_content`；真实 `seat` 命令链路（业务拒绝 silent INFO）与 16:00 `radio_16` Timer 成功；标题/主题更新成功；W=0 E=0 TB=0、无停机标记；`room_state.json` 未变 | `evidence/post-deploy-snap1/2/3.txt`、`post-deploy-probe-1600/1602/1603.txt`、`run59-deploy-report.md` §3 | 异常 → 记录并评估 | passed |
| TEST-LIVE | AC-LIVE | 真机复验 P2-1/P2-2/P2-3 | 部署前后只读日志/events | 部署前基线 vs 部署后观察窗分列；检查是否出现下一条礼物事件、`notice_12` 公告、标题/主题消息或 16:00 Timer | 观察窗（15:49–16:03）无新礼物（P2-1）、无公告更新（P2-2）→ **DEFER**；16:00:35 主题消息与 16:01:45 标题消息后 `state.ready` 持续恢复、无仅 `[input_box_entry]` 空窗（唯一 35s gap 为 `command:radio` 工作期）→ P2-3 正向 PASS / 边界 DEFER；不伪造复现 | `evidence/pre-deploy-snap.txt`、`evidence/post-deploy-snap*.txt`、`post-deploy-probe-1600/1602/1603.txt`、`run59-deploy-report.md` §4 | 不得伪造证据；观察到复发按实际记录并评估 PASS/FAIL | **deferred**（P2-1/P2-2 无样本；P2-3 正向样本通过） |
| TEST-ISSUE | AC-ISSUE | issue 巡检 | 本地 gh | `gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json ...`；`--assignee forchain --state open --label ready-for-agent --json ...` | 两次均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | 出现 ready-for-agent issue 且属本轮修复范围 → 评估并报告 | passed（两查询 `[]`） |
| TEST-CLEANUP | AC-CLEANUP | 归档与收尾清理 | 本地 Orca / git / gh | 复制 fix 报告并核对 sha256；删 worktree 与临时分支；归档 docs 单提交 push；`worker-list` 核对上游 dispatch；复查 issue；远端遗留物只读核对 | worktree/分支无 run59 残留；单个 docs 提交只含 docs；上游 patrol exited/released，fix worker-stop `alreadySettled` 且 terminal NOT_FOUND；远端遗留物未动 | `run59-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | 残留 → 记录并处理 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `.venv/bin/python -m pytest` / `uvx --python 3.13 --isolated ruff` / `git` / `gh` / `orca orchestration`；远端只用 `herdr --machine ushare-play-103 pane list|read|run`。
- Disallowed observations: 不修改产品代码；不读密钥；不触碰远端遗留物/未跟踪文件；不绕过 herdr 直连远端。
- External side-effect limits: 不 `kill -9`；不重启健康 Appium；不投递 `:` 命令；不手工打 tag；不 force push。
- Retry/remediation limits: 探针/测试失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-012 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-P21 | 2026-12-19 15:39 CST | 15:39 CST | passed | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选 9/9 passed；基线 4 failed/5 passed；核心 P2-1 1 例基线失败 |
| TEST-P22 | 2026-12-19 15:39 CST | 15:39 CST | passed | 同上 | 候选 stale 2 例通过；基线 stale 2 例 ERROR+Traceback 失败；负向控制两边通过 |
| TEST-P23 | 2026-12-19 15:39 CST | 15:39 CST | passed | 同上 | 候选 stale held 收尾通过；基线聊天窗残留失败；常规路径两边通过 |
| TEST-TARGETED | 2026-12-19 15:39 CST | 15:40 CST | passed | `evidence/pytest-targeted-candidate.txt` | 134 passed in 13.60s |
| TEST-FULL | 2026-12-19 15:40 CST | 15:46 CST | passed | `evidence/pytest-full-candidate.txt` | 3324 passed in 307.44s (0:05:07)；FULL_EXIT=0 |
| TEST-LINT | 2026-12-19 15:40 CST | 15:40 CST | passed | `evidence/ruff.txt` | 候选 5 告警 / 基线 6 告警，无新增 |
| TEST-CI | 2026-12-19 15:40 CST | 15:46 CST | passed | `evidence/pr-ci.txt` | Test pass 5m37s；CLEAN / MERGEABLE |
| TEST-MERGE | 2026-12-19 15:47 CST | 15:48 CST | passed | `evidence/merge-result.txt` | MERGED bddcb92 @ 07:47:47Z；1 commit；树 diff 空；tag/release v0.349.2 |
| TEST-DEPLOY | 2026-12-19 15:48 CST | 16:01 CST | passed | `evidence/deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1/2/3.txt` | 新 PIDs 3480724/3480750/3480753（15:49:33）；Appium 未重启；3 次快照；W/E/TB=0 |
| TEST-SMOKE | 2026-12-19 15:49 CST | 16:03 CST | passed | `evidence/post-deploy-snap1/2/3.txt`、`post-deploy-probe-1600/1602/1603.txt` | state.ready 395；16:00 radio_16 Timer 成功；主题/标题更新成功；anchors missing=0 |
| TEST-LIVE | 2026-12-19 15:49 CST | 16:03 CST | **deferred**（P2-3 正向 PASS） | `evidence/pre-deploy-snap.txt`、`post-deploy-snap1/2/3.txt`、`post-deploy-probe-1600/1602/1603.txt` | P2-1/P2-2 无样本；P2-3 标题消息后无 380s 空窗（正向） |
| TEST-ISSUE | 2026-12-19 15:42 CST | 15:42 CST | passed | `evidence/issue-check.txt` | 两查询 `[]` |
| TEST-CLEANUP | 2026-12-19 15:53 CST | 16:06 CST | passed | `run59-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | worktree/分支无残留；worker-stop 已执行；归档 docs 提交 push |
