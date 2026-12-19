# Testing Checklist — run61 巡检六项 P2 修复（PR #601）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run61-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-P2A | AC-P2A | swipe 瞬态 W3C 异常只 W 无 E/Traceback；暂停扫描不调 swipe；锚点空白折叠匹配；默认精确匹配 | fix worktree `da36951`/`e097b0d`（候选）；主工作区 main `fd7a0b5`（基线）；`probes/probe_run61_accept.py` | ①`swipe()` 抛 `InvalidElementStateException`；②滚动容器前 `is_interrupted()=True`；③page source `"hello   world"` 对 anchor `"hello world"` + `normalize_match=True`；④同输入不传 `normalize_match` | ①候选 False + W `Swipe action rejected` + 无 E；基线 E+Traceback→失败；②候选 0 swipe + INFO `运行时已暂停，中止扫描`；基线 2 次 swipe→失败；③候选命中返回元素；基线 TypeError→失败；④两边均不命中 | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选失败 → FAIL，停合并/部署；不降低判据 | passed |
| TEST-P2B | AC-P2B | 邀请 stale 后重定位重试一次；重试仍失败给 up；正常单点；收起无面板 DEBUG（无 W）；展开仍 W | 同上；`SeatInviteDriver.find_row()/click_invite()`、`SeatPanelDriver.collapse()/expand()` | ①首行 operation 在 click 抛 stale，重读行返回新鲜行；②重读行同样 stale；③正常行；④`expanded=True` 且无按钮时 `collapse()`；⑤`expanded=False` 且无按钮时 `expand()` | ①候选 True + 新旧各 1 次点击 + W `重新定位后重试一次`；基线 False→失败；②候选 False + 2 次点击 + W `重试点击邀请按钮失败`；基线 1 次→失败；③两边 True + 1 次；④候选无 W + debug；基线 W→失败；⑤两边 W | 同上 | 候选失败 → FAIL | passed |
| TEST-P2C | AC-P2C | 首次缺 `input_box_entry` 先收聊天窗重试；再失败 W（非 E）；暂停期不等待 | 同上；`SoulHandler.__new__` + 公开 `send_message()` | ①首等 None、次等入口、输入框/发送按钮就绪；②两次都 None；③`is_interrupted()=True` | ①候选返回 None + entry 等待 2 次 + 已发送；基线返回 error→失败；②候选 2 次等待 + W `after one retry` + 无 E；基线 1 次 + E→失败；③两边 paused 错误 + 0 次等待 | 同上 | 候选失败 → FAIL | passed |
| TEST-P2D | AC-P2D | `switch_to_app` 在 reinit 成功后重试一次并返回 True | 同上；`KeyActions.switch_to_app()` + 伪 recovery context | ①首次 `activate_app` 抛 `WebDriverException`、reinit 成功；②正常一次成功 | ①候选 True + 2 次激活 + `recovery.reinitialized`/`recovery.retry`；基线 None + 1 次 + `no_retry`→失败；②两边 True + 1 次 + 无事件 | 同上 | 候选失败 → FAIL | passed |
| TEST-P2E | AC-P2E | `query_music` 首页缺 `search_entry` 先点 `search_box` 再等一次；双失败 W；正常直入 | 同上；`QQMusicHandler.__new__` + `query_music("粤语经典")`，navigator 返回 `home_nav` | ①首次 `search_entry` 等 20s None、回退后 5s quiet 命中；②两次都 None；③首次直接命中 | ①候选返回 `home_nav` + 2 次等 entry + 2 次点 search_box；基线 None→失败；②候选 W `Search entry not found on QQ Music home page` + 2 次 entry 等；基线 1 次无 W→失败；③两边 `home_nav` + 各 1 次 | 同上 | 候选失败 → FAIL | passed |
| TEST-P2F | AC-P2F | `_scan_missed_history` 传 `normalize_match=True`；锚点丢失保留账本 + INFO；找到路径仍回底 | 同上；`MessageManager(handler=...)` + `_scan_missed_history("anchor")` | ①spy 返回 `(None,None,[])` 且账本预置一条；②spy 返回 `("message_content", obj, ["anchor"])` | ①候选 kwargs `normalize_match=True` + `bidirectional=False` + 账本保留 + INFO `保留已派发账本` + 返回 None + `send_message("")`；基线无 kwarg + 账本清空→失败；②两边返回 `set()` + `send_message("")` | 同上 | 候选失败 → FAIL | passed |
| TEST-TARGETED | AC-TESTS | PR 修改测试 + 相关既有测试全绿 | fix worktree | `PYTHONPATH="$PWD/src:$PWD" .venv/bin/python -m pytest tests/test_gesture_handler.py tests/test_chat_backfill_dedup.py tests/test_seat_invite_driver.py tests/test_soul_handler_chat_window.py tests/test_driver_decorator_runtime_context.py tests/test_qq_music_playlist_info.py tests/test_ui_component_boundaries.py tests/test_backfill_gift_receive_dedup.py tests/test_seat_management_interface.py tests/test_seat_panel_driver.py -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | 失败 → FAIL | passed |
| TEST-FULL | AC-FULL | 全量单测无回归 | fix worktree | `PYTHONPATH="$PWD/src:$PWD" .venv/bin/python -m pytest tests/ -q` | 0 failed，exit 0，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | passed |
| TEST-LINT | AC-LINT | ruff F/E9 无新增 | 候选 vs 基线 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 源 + 9 测试 | 候选告警 ≤ 基线（均为既有 F541/F841/F401）；改动行无新增 | `evidence/ruff.txt` | 新错误 → FAIL | passed |
| TEST-CI | AC-CI | PR #601 CI 通过 | GitHub PR #601 | `gh pr checks 601`；`gh pr view 601` | `Test pass`；CLEAN / MERGEABLE | `evidence/pr-ci.txt` | pending/fail → 等待或停 | passed |
| TEST-MERGE | AC-MERGE | squash 合并单一提交 + 自动 tag/release | GitHub PR #601；gh=forchain | `gh pr merge 601 --squash --delete-branch`；核对 PR / mergeCommit / `origin/main` / 提交数 / 树 diff；等自动 tag/release | MERGED；mergeCommit = `origin/main`；相对合并前新增提交 = 1；PR head 树 diff 空；自动 tag/release（不手工打 tag） | `evidence/merge-result.txt`、`evidence/tag-release.txt`、`run61-deploy-report.md` | 不一致 → 记录并停 | passed |
| TEST-DEPLOY | AC-DEPLOY | herdr 面板部署 + 部署后 ≥2 次快照 | herdr `ushare-play-103` 面板 `w1:pA`/`w1:pB`/`w1:p1` | `w1:pA` `git fetch && git pull --ff-only origin main` → SIGTERM 旧 SharePlay 三件套 → `w1:pB` `bash ./run.sh`（Appium 健康不重启）→ 部署后快照 | 新三件套 PID/启动时间；HEAD=新 SHA；Appium 200/ready（原 PID 未变）；adb 双设备；主日志推进且 W/E/TB；`status.json` `timers_running`/party/ui_lock/queue；`room_state.json` sha 未变 | `evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap*.txt` | adb 不可用即终止并记录；Appium 不健康先建链 | passed |
| TEST-SMOKE | AC-SMOKE | 部署后真机启动与主干冒烟（登录/房间/座位/消息/定时器） | 部署后主日志、events.jsonl、status.json | 读取启动段与部署后新增日志/事件；只读观察 | 启动标记齐全；`state.ready` 持续推进且快照含 `message_content`；房间/座位/Timer 状态正常；无新增周期性 W/E/TB、无停机标记；`room_state.json` 未变 | `evidence/post-deploy-snap*.txt`、`evidence/post-deploy-probe*.txt`、`run61-deploy-report.md` §3 | 异常 → 记录并评估 | passed |
| TEST-LIVE | AC-LIVE | 真机复验 P2-A~F（基线 vs 部署后观察窗） | 部署前后只读日志/events | 独立日志计数探针：旧签名与修复 marker 计数；锚点/ready/命令结果 | 基线已复现旧签名（新修复 marker 全 0）；观察窗若出现对应事件应见新行为（W/Swipe 降级、暂停中止、stale 重试、收窗重试、recovery.retry、search_box 回退、normalize+保留账本）；无样本 → **DEFER** 并写残留风险；不得伪造复现 | `evidence/baseline-external-probe.txt`、`evidence/post-deploy-probe*.txt`、`run61-deploy-report.md` §4 | 不得伪造证据；观察到复发按实际记录并评估 PASS/FAIL | deferred |
| TEST-ISSUE | AC-ISSUE | issue 巡检 | 本地 gh | `gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json ...`；`--assignee forchain --state open --label ready-for-agent --json ...` | 两次均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | 出现 ready-for-agent issue 且属本轮修复范围 → 评估并报告 | passed |
| TEST-CLEANUP | AC-CLEANUP | 归档与收尾清理 | 本地 Orca / git / gh | 复制 fix 报告并核对 sha256；删 worktree 与临时分支；提示上游 agent 退出 + `worker-stop` 兜底；归档 docs 单提交 push；复查 issue；远端遗留物只读核对 | worktree/分支无 run61 残留；单个 docs 提交只含 docs；上游 patrol/fix 退出/停止并记录 worker-list；远端遗留物未动 | `run61-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | 残留 → 记录并处理 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `.venv/bin/python -m pytest` / `uvx --python 3.13 --isolated ruff` / `git` / `gh` / `orca orchestration`；远端只用 `herdr --machine ushare-play-103 pane list|read|run`。
- Disallowed observations: 不修改产品代码；不读密钥；不触碰远端遗留物/未跟踪文件；不绕过 herdr 直连远端。
- External side-effect limits: 不 `kill -9`；不重启健康 Appium；不投递 `:` 或 `/` 命令；不手工打 tag；不 force push；不 `session attach`/`pane focus`/`server stop`。
- Retry/remediation limits: 探针/测试失败按 FAIL 处理，不调整判据。
- Prerequisite dependencies: RES-001..RES-013 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-P2A | 2026-12-20 01:27 CST | 01:27 CST | passed | `evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | 候选 4/4 passed；基线核心 3 failed，负向控制 1 passed |
| TEST-P2B | 2026-12-20 01:27 CST | 01:27 CST | passed | 同上 | 候选 4/4 passed；基线核心 3 failed，负向控制 2 passed |
| TEST-P2C | 2026-12-20 01:27 CST | 01:27 CST | passed | 同上 | 候选 3/3 passed；基线核心 2 failed，负向控制 1 passed |
| TEST-P2D | 2026-12-20 01:27 CST | 01:27 CST | passed | 同上 | 候选 2/2 passed；基线核心 1 failed，负向控制 1 passed |
| TEST-P2E | 2026-12-20 01:27 CST | 01:27 CST | passed | 同上 | 候选 3/3 passed；基线核心 2 failed，负向控制 1 passed |
| TEST-P2F | 2026-12-20 01:27 CST | 01:27 CST | passed | 同上 | 候选 2/2 passed；基线核心 1 failed，负向控制 1 passed |
| TEST-TARGETED | 2026-12-20 01:30 CST | 01:31 CST | passed | `evidence/pytest-targeted-candidate.txt` | 212 passed in 43.06s；TARGETED_EXIT=0 |
| TEST-FULL | 2026-12-20 01:32 CST | 01:38 CST | passed | `evidence/pytest-full-candidate.txt` | 3342 passed in 316.90s；FULL_EXIT=0 |
| TEST-LINT | 2026-12-20 01:29 CST | 01:29 CST | passed | `evidence/ruff.txt` | 候选 18 告警 / 基线 20 告警（既有 F541/F841/F401；无新增） |
| TEST-CI | 2026-12-20 01:28 CST | 01:28 CST | passed | `evidence/pr-ci.txt` | Test pass 5m56s；CLEAN / MERGEABLE |
| TEST-MERGE | 2026-12-20 01:38 CST | 01:39 CST | passed | `evidence/merge-result.txt`、`evidence/tag-release.txt` | MERGED a9b5efe @ 17:38:39Z；1 commit；树 diff 空；tag/release v0.351.2 |
| TEST-DEPLOY | 2026-12-20 01:39 CST | 01:44 CST | passed | `evidence/deploy-pull.txt`、`deploy-stop.txt`、`post-deploy-snap1/2/3.txt` | 新 PIDs 3610524/3610552/3610555（01:40:54–55）；Appium 未重启；3 次快照；W/E/TB=0 |
| TEST-SMOKE | 2026-12-20 01:41 CST | 01:45 CST | passed | `evidence/post-deploy-snap1/2/3.txt`、`evidence/post-deploy-probe1/2.txt` | state.ready 76；76 快照含 message_content；/seat 业务拒绝 silent INFO；timers_running=true |
| TEST-LIVE | 2026-12-20 01:34 CST | 01:45 CST | **deferred** | `evidence/baseline-external-probe.txt`、`post-deploy-probe1/2.txt` | 基线复现旧签名（Error performing swipe=1、Traceback=1、request_timeout=1 等）；部署后观察窗旧签名/新 marker 均 0、无触发样本 |
| TEST-ISSUE | 2026-12-20 01:37 CST | 01:37 CST | passed | `evidence/issue-check.txt` | 两查询 `[]` |
| TEST-CLEANUP | 2026-12-20 01:45 CST | 01:47 CST | passed | `run61-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | worktree/分支无残留；worker-stop alreadySettled；归档 docs 提交 push |
