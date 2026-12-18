# Execution Report — run54 命令可靠性修复（PR #597）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run54-command-reliability
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-18-run54-command-reliability/
- source_contract: acceptance-contract.md
- governed_by_contract_version: v1.0 / 2026-12-18 16:10 CST

This report is the User-facing acceptance artifact. Before execution, it defined the evidence schema and manual verification paths; this version records the executed evidence.

## Run Summary
- Run status: **passed-with-partial**（A1/A2/A3 独立探针 PASS；AC-REAL-E2E = PARTIAL，未直接真机重放，转部署后日志冒烟路径；其余 gates passed）
- Started at: 2026-12-18 16:05 CST
- Ended at: 2026-12-18 16:27 CST
- Timezone: CST (UTC+8)
- Command/interface: `uv run pytest` / `uvx --python 3.13 --isolated ruff`（fix worktree & main）；`git`/`gh`；远端 `herdr --machine ushare-play-103 pane list/read/run`
- Environment/account scope: 本地 macOS 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `4431bf1` → 合并后 `cd8113a`）+ fix worktree `run54-fix`（`fcfa85b`，16:14 后已不存在）；gh 账号 `forchain`；远端 `tony@192.168.8.103`（`ushare-play-103`）
- Safety limits: 只读候选；不 `kill -9`（SIGTERM only）；不重启健康 Appium；未向机器人投递任何命令；不碰 `.commandcode/` 与远端遗留物
- Isolation mode: 单 worker 节点（任务书明确不派子代理）；以本节点自写探针 + 独立运行候选/修复前对照 + 部署后只读快照为准，不宣称独立 Testing 子代理
- Agent allocation and closure: 无子代理；上游 fix agent dispatch `ctx_81afa7389aa5`（task `task_6d53b70f1014`）state=succeeded，终端 `term_4c98da6d-116f-4302-90fa-dfa121d6c3cc` 已 `orca terminal close`；`pgrep -fl "claude --permission-mode"` 空

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-A1 | TEST-A1 | 已是房管同批 `/admin` + `/seat` 不被悬着的资料卡/抽屉卡住、不盲按返回 | passed | §AC-A1 |
| AC-A2 | TEST-A2 | 座检退出收起座位面板，`/recommend` 一次打开设置面板 | passed | §AC-A2 |
| AC-A3 | TEST-A3 | `/radio radar` 慢渲染成功、失败路径明确 failed | passed | §AC-A3 |
| AC-TESTS | TEST-TARGETED | PR 修改测试 + 相关既有测试全绿 | passed（373 passed） | §AC-TESTS |
| AC-FULL | TEST-FULL | 全量单测 3311 passed / 0 failed | passed | §AC-FULL |
| AC-LINT | TEST-LINT | ruff F/E9 无新增 | passed | §AC-LINT |
| AC-CI | TEST-CI | PR #597 CI Test pass | passed | §AC-CI |
| AC-MERGE | TEST-MERGE | squash 合并单一提交 cd8113a + tag/release | passed | §AC-MERGE |
| AC-DEPLOY | TEST-DEPLOY | 部署 + 快照（3 次；≥5 分钟间隔） | passed | §AC-DEPLOY |
| AC-SMOKE | TEST-SMOKE | 启动冒烟 + W/E/TB=0 | passed | §AC-SMOKE |
| AC-CLEANUP | TEST-CLEANUP | fix agent/worktree 清理 + issue 复查 | passed | §AC-CLEANUP |
| AC-REAL-E2E | TEST-REAL | 真人现场重放 12:18/11:30/15:00 | **partial（未直接复现）** | §AC-REAL-E2E |

## Evidence Sections

### AC-A1 / TEST-A1 — 已是房管同批 `/admin` + `/seat`
- Purpose: 验证独立探针在候选通过、在修复前失败，覆盖「收尾补试页内关闭键」「持锁重试」「AlreadyRoomAdmin 后卡片/抽屉已收起且不盲按返回」。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:07–16:08 CST
- External system/location: fix worktree `run54-fix` @ `fcfa85b`（候选）；main `4431bf1`（修复前对照）
- Manual verification path: `cd /Volumes/Data/orca/workspaces/UShareIPlay/run54-fix && uv run python -m pytest -c pyproject.toml --rootdir . -p no:cacheprovider -v <probe_run54_accept.py>`（main 同理）
- Identifiers: 探针 `probes/probe_run54_accept.py`；A1 三用例
- Observed fields: 候选 `8 passed in 1.65s`（含 A1 3 项）；修复前 `8 failed in 0.67s`（A1 3 项全部失败：`dismiss_profile_card()` 返回 False、`close_profile_card()` 不重试且不返回 True、`dismiss_attempts==1` 卡片仍开）
- Expected fields: 候选全过、修复前全失败；`close_button_1` 兜底点击成功、锁内两次尝试均在 `lock.locked()==True`、无 `back` 事件
- Pass/fail basis: 8 passed vs 8 failed 的清晰差分；候选断言全部成立
- Residual risk: 真机上 `online_users_close`/`close_button` 都缺失、仅 `close_button_1` 存在的时序由 12:18/12:58 日志反推，本节点未在真实房间重放（见 AC-REAL-E2E）
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt`

### AC-A2 / TEST-A2 — 座检后立刻 `/recommend`
- Purpose: 验证座检退出后座位面板确实收起，随后 `/recommend` 只打开设置面板一次并成功。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:07–16:08 CST
- External system/location: 同上
- Manual verification path: 同上探针中 A2 用例
- Identifiers: `SeatService.check_user_specific_seat("Tester", 9)` + `RoomProfileManager.set_recommendation(True)`
- Observed fields: 候选通过：`panel.expanded is False`；`open_attempts_while_expanded == 0`；`opened == 1`；`close_calls == 1`；结果 `{'success': True, 'recommendation_enabled': True}`。修复前失败：面板保持展开，settings driver 拒绝打不开面板，断言失败。
- Expected fields: 面板收起；面板展开期间 open 尝试 0 次；一次打开并成功；关闭一次
- Pass/fail basis: 候选/修复前差分成立
- Residual risk: 真机时序（面板收起动画/步骤）以部署后日志观察补足；未真人重放
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt`

### AC-A3 / TEST-A3 — `/radio radar`（含慢渲染）
- Purpose: 验证雷达页 12s 慢渲染时合并等待成功；仅一个节点先渲染时补等另一个成功；始终不渲染/缺一节点时明确 failed 且不读队列不误报 started。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:07–16:08 CST
- External system/location: 同上；虚拟时钟 finder 驱动 `QQMusicUIDriver.start_playback(PlaybackRequest(mode=RADIO, channel="radar"))`
- Manual verification path: 同上探针中 A3 4 用例
- Identifiers: 虚拟时钟预算 12s / 15s；错误文案 `Failed to locate radar song or singer elements`
- Observed fields: 候选 A3 4 项全过：12s 就绪场景 `outcome.ok` 且 `finder.now == 12.0`、出现 `wait_any:radar_song/radar_singer`；仅 singer 先就绪场景成功且 `finder.now == 12.0`；均 999s 不就绪场景 `ok is False`、未 `queue`、`finder.now == 15.0`；仅 song 缺失同理 failed。修复前 4 项全失败（顺序 10s 超时，`finder.now == 10.0`，12s 慢渲染被判失败）。
- Expected fields: 前两场景成功；后两场景明确 failed、不误报 started；15s 预算
- Pass/fail basis: 候选/修复前差分成立
- Residual risk: 真机雷达页在 15:00 的渲染耗时以部署后日志与真机后续观察为准；`radar_song`/`radar_singer` 元素定义未重新 dump 真机（run54 巡检「复现与验证方式」允许用日志对照）
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt`

### AC-TESTS / TEST-TARGETED
- Purpose: PR 修改的 5 个测试文件 + 5 个相关既有测试文件全绿。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:13 CST
- Manual verification path: `cd .../run54-fix && uv run pytest -q tests/test_online_drawer_manager.py tests/test_party_settings_recommendation.py tests/test_radio_seam.py tests/test_seat_check.py tests/test_seat_panel_driver.py tests/test_seat_use_cases.py tests/test_room_profile_manager.py tests/test_recommend_command.py tests/test_seat_off_command.py tests/test_room_admin_use_case.py`
- Observed fields: `373 passed in 41.95s`，EXIT=0
- Pass/fail basis: exit 0
- Evidence: `evidence/pytest-targeted-candidate.txt`

### AC-FULL / TEST-FULL
- Purpose: 全量回归无失败。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:06–16:12 CST
- Manual verification path: `cd .../run54-fix && time uv run pytest -q`
- Observed fields: `3311 passed in 292.52s (0:04:52)`，EXIT=0
- Expected fields: failed=0
- Pass/fail basis: exit 0；0 failed
- Evidence: `evidence/pytest-full-candidate.txt`

### AC-LINT / TEST-LINT
- Purpose: 静态检查 F/E9 无新增。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:08–16:09 CST
- Manual verification path: `uvx --python 3.13 --isolated ruff check --select F,E9 --output-format concise <11 个改动文件>` 与 `src tests`（候选与 main 对照）
- Observed fields: 改动 11 文件在候选与 main 上均为 **3 条既有**（`qq_music_ui_driver.py` F841 `element_key`；`seat_panel_driver.py` F401 `Tuple` / `MIN_INTERACTABLE_DESK_HEIGHT`，行号因 diff 平移）；全仓候选与 main 均 **162** 条既有。EXIT=1（基线既有）。
- Expected fields: 候选新增 0
- Pass/fail basis: 候选与基线计数/条目一致，无新增
- Evidence: `evidence/ruff.txt`

### AC-CI / TEST-CI
- Purpose: PR #597 CI 通过。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:09 CST
- Manual verification path: `gh pr checks 597`；`gh pr view 597 --json statusCheckRollup`
- Observed fields: `Test pass 6m39s`（run 50253104731 / job 154993026661）；PR `OPEN` / `MERGEABLE` / `MERGEABLE`（mergeStateStatus CLEAN）
- Pass/fail basis: check conclusion SUCCESS
- Evidence: `evidence/pr-ci.txt`、`evidence/candidate-binding.txt`

### AC-MERGE / TEST-MERGE
- Purpose: squash 合并为单一提交并验证 tag/release。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:14:14 CST 合并；16:16 CST 复核
- Manual verification path: `gh pr merge 597 --squash --delete-branch`；`gh pr view 597 --json state,mergedAt,mergeCommit`；`git fetch origin && git rev-parse origin/main`；`gh release list --limit 3`
- Observed fields: PR state `MERGED`，mergedAt `2026-12-18T08:14:14Z`，mergeCommit `cd8113a50a2386f1becca41fcb23d5139da567da`；`origin/main` = 本地 main = `cd8113a50a2386f1becca41fcb23d5139da567da`；`4431bf1..cd8113a` 提交数 = 1；`PR Tag & Release` run 50254917535 completed success (19s)；release `v0.347.3 - fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷` published `2026-12-18T08:14:33Z`；tag `v0.347.3` → `cd8113a5`。
- Pass/fail basis: 三处 SHA 一致、单一提交、tag/release 自动出现
- Evidence: `evidence/merge-result.txt`

### AC-DEPLOY / TEST-DEPLOY
- Purpose: herdr 面板部署并部署后快照复核（快照 1 16:15:54、中间快照 16:20:48、快照 3 16:25:43；快照 1→快照 3 间隔 9m49s ≥5 分钟）。
- Result: **passed**
- Execution timestamp: 部署前快照 16:14:43 CST；拉代码 16:14:5x；SIGTERM 停旧 16:15:0x；启动新服务 16:15:23 CST；部署后快照 1 **16:15:54 CST**、中间快照 16:20:48 CST、快照 3 **16:25:43 CST**（快照 1→快照 3 间隔 **9m49s**）
- External system/location: `herdr --machine ushare-play-103` 面板 `w1:pA`（只读脚本与拉代码）与 `w1:pB`（新服务）
- Manual verification path: `herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run54_pre_snap.sh > /tmp/run54_deploy_snap_pre.out 2>&1"`；上传 `/tmp/run54_deploy_pull.sh`、`/tmp/run54_deploy_stop.sh`、`/tmp/run54_post_snap.sh` 执行；`pane run w1:pB "cd ... && bash ./run.sh"`；`pane read w1:pA/w1:pB`
- Observed fields:
  - 部署前（16:14:43）：HEAD `38a22d7`（#596），`git status` = ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；old PIDs `2913756/2913777/2913780`；Appium HTTP 200 `ready:true` v2.13.1；adb `emulator-5554` + `goldens-galaxy-note9…` 均 `device`；主日志 393443 B / 4286 行；`room_state={"expected_party_id": null}`。
  - 拉代码：`git fetch origin` + `git merge --ff-only origin/main` → `Fast-forward 38a22d7a..cd8113a5`；HEAD = `cd8113a50a2386f1becca41fcb23d5139da567da`；`M appium.sh` 与 `?? 200/260/300` 保持不变。
  - 停旧：`kill -TERM 2913756 2913777 2913780`（SIGTERM，无 `-9`）→ 进程全部退出，`ps` 复查无残留。
  - 起新：`w1:pB` 执行 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`；新 PIDs：`3149078`（16:15:23 `bash ./run.sh`）、`3149106`（16:15:24 `uv run ushareiplay`）、`3149110`（16:15:24 `.venv/bin/python3 .../bin/ushareiplay`）。
  - 快照 1（16:15:54）：Appium PID `2880692/2880695` 未变、HTTP 200 `ready:true`；adb 双 `device`；主日志已轮转为新 `UShareIPlay.log`（旧段归档 `UShareIPlay_2026-12-18_16-13-16.log` 393443 B），新日志 89 行 / 6830 B；W=0 / E=0 / Traceback=0 / `Application stopped`=0 / `toggle_paused`=0；`room_state={"expected_party_id": null}`。
  - 中间快照（16:20:48）：HEAD/PIDs/Appium/adb 未变；新日志 145 行 / 11764 B（较快照 1 +56 行 / +4934 B）；W/E/TB=0；无 `Application stopped`/`toggle_paused`。
  - 快照 3（16:25:43）：HEAD `cd8113a5`、PIDs `3149078/3149106/3149110`、Appium `2880692/2880695` HTTP 200 `ready:true`、adb 双 `device` 均未变；新日志 147 行 / 12009 B（16:21:11、16:25:33 新增出歌日志；较快照 1 +58 行 / +5179 B）；W=0 / E=0 / Traceback=0 / `Application stopped`=0 / `toggle_paused`=0；`room_state={"expected_party_id": null}`。
- Expected fields: HEAD=squash SHA；新 PID 存活；Appium 200/ready 且未重启；adb 两台 device；主日志持续推进；部署后新增 W/E/TB=0；无 `Application stopped`/`toggle_paused`
- Pass/fail basis: 三次快照均满足（间隔 ≥5 分钟由快照 1↔快照 3 满足：9m49s）；Appium 全程健康故未重启（未执行 `./appium.sh`）；未出现 adb 不可用
- Residual risk: 部署后观察窗仅约 9m49s，长期稳定性留待下一轮巡检
- Evidence: `evidence/pre-deploy-snap.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、`evidence/post-deploy-snap3.txt`

### AC-SMOKE / TEST-SMOKE
- Purpose: 真机启动冒烟与基本功能单测。
- Result: **passed**
- Execution timestamp: 16:15:37–16:25:43 CST（部署后）；16:14 CST（基本功能单测）
- Manual verification path: `w1:pA` `/tmp/run54_post_snap.sh` 读取 `UShareIPlay.log` 启动标记；基本功能单测见 `evidence/pytest-smoke-candidate.txt`
- Observed fields:
  - 启动标记：`AppHandler logger 设置完成: SoulHandler`（行 1）、`AppHandler logger 设置完成: QQMusicHandler`（行 5）16:15:37；`Loaded 33 timers from database` / `Loaded 33 timers on startup` 行 65–66；`Room verified at startup: FM15321640` 行 74 于 16:15:38。
  - 部署后 `UShareIPlay.log` 至 16:25:43（147 行 / 12009 B）：W=0 / E=0 / Traceback=0；面板展开/收起日志正常（16:15:42 `Expanded seat panel`、16:16:59-17:00 `Found user 'Macaron'…` + `Collapsed seat panel`），无座位/麦位面板布局异常报错。
  - 基本功能单测（候选）：启动链路 `test_driver_lifecycle.py` / `test_event_manager_runtime_context.py`；timer 载入/触发 `test_timer_use_cases.py` / `test_timer_message_sink.py`；聊天命令路由 `test_command_manager_event_routing.py`；点歌/电台 `test_radio_seam.py`；在线抽屉/座位/推荐 `test_online_drawer_manager.py` / `test_seat_check.py` / `test_party_settings_recommendation.py` → `239 passed in 5.32s`，SMOKE_EXIT=0。
- Pass/fail basis: 启动标记齐全、日志 W/E/TB=0、冒烟集合全绿
- Residual risk: 冒烟集合为离线单测 + 启动日志；真实用户命令路径需下一轮巡检观察
- Evidence: `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、`evidence/post-deploy-snap3.txt`、`evidence/pytest-smoke-candidate.txt`

### AC-CLEANUP / TEST-CLEANUP
- Purpose: 收尾清理与 issue 复查。
- Result: **passed**
- Execution timestamp: 2026-12-18 16:16–16:17 CST
- Manual verification path: `orca terminal list`/`orca terminal show`/`orca terminal close`；`git worktree list`；`pgrep -fl "claude --permission-mode"`；`gh issue list`；`git commit` + `git push origin main`
- Observed fields: fix agent terminal `term_4c98da6d-116f-4302-90fa-dfa121d6c3cc` 已关闭（live list 中计数 0）；`pgrep -fl "claude --permission-mode"` 无输出；`run54-fix` worktree 目录在合并时已不存在（16:14 移除，非本节点执行），`git worktree list` 仅主工作区；issue 查询两个均 `[]`（open issue 总数 0）。
- Pass/fail basis: 无残留进程/工作树；无 open issue 可关闭
- Residual risk: `run54-fix` worktree 由外部（合并触发/Orca 清理）移除，本节点未执行 `orca worktree rm`；已核对分支已随 PR 删除
- Evidence: `evidence/cleanup-check.txt`、`evidence/issue-check.txt`

### AC-REAL-E2E / TEST-REAL
- Purpose: 在真实房间重放 12:18/12:58 `/admin`+`/seat`、11:30 座检后 `/recommend`、15:00 `/radio radar` 序列。
- Result: **partial（未直接复现）**
- Explanation: 三个缺陷依赖真人用户进入自有房并触发对应命令序列（已是房管账号、有预约座位用户入房、真实 15:00 定时）。本节点按任务书 §1 走冒烟路径：以自写端口/用例级独立探针（候选 PASS / 修复前 FAIL）+ 部署后真机日志观察（W/E/TB=0，启动正常）替代；未在真机直接重现缺陷。
- Residual risk: 真机 UI 时序差异（Soul 页面浮层/键位变化）只能由后续真实命令批次日志验证。
- Evidence: `evidence/probe-candidate.txt`、`evidence/probe-prefix-negative-control.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、`evidence/post-deploy-snap3.txt`

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 16:16 CST | AC-CLEANUP | `orca orchestration send --to dispatch:ctx_81afa7389aa5 …` 返回 `task_not_found: … not a helper of Dispatch ctx_1544c44a5148` | actionable（工具权限边界） | 改用 `orca terminal close --terminal term_4c98da6d-116f-4302-90fa-dfa121d6c3cc` 关闭 fix agent 终端；`pgrep` 复查无残留 | 终端已关闭（live list 0）；进程无残留 | passed |
| 16:16 CST | AC-CLEANUP | `/Volumes/Data/orca/workspaces/UShareIPlay/run54-fix` 不存在（16:14 已被外部移除） | informational | 核对 `git worktree list` 仅主工作区、fix dispatch succeeded、分支已随 PR 删除 | `orca worktree rm` 无需执行 | passed |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 16:05 | accept | 读巡逻报告 §7.2、PR #597、fix worktree；gh auth 确认 forchain | 契约 | 8 项前置依赖识别 | contract/precondition |
| 16:07 | accept | 自写 8 项探针；候选跑 8 passed，main 跑 8 failed | TEST-A1/A2/A3 | 差分成立 | probe-*.txt |
| 16:06–16:12 | accept | 候选全量 pytest | TEST-FULL | 3311 passed in 292.52s | pytest-full-candidate.txt |
| 16:08 | accept | ruff F/E9 候选 vs main | TEST-LINT | 3/3 既有；162/162 基线 | ruff.txt |
| 16:09 | accept | PR CI 复核 | TEST-CI | Test pass 6m39s | pr-ci.txt |
| 16:13 | accept | 指定 10 测试文件 | TEST-TARGETED | 373 passed in 41.95s | pytest-targeted-candidate.txt |
| 16:14:00 | accept | 基本功能冒烟 9 文件 | TEST-SMOKE | 239 passed in 5.32s | pytest-smoke-candidate.txt |
| 16:14:14 | accept | `gh pr merge 597 --squash --delete-branch` | TEST-MERGE | MERGED cd8113a | merge-result.txt |
| 16:14:33 | GitHub | PR Tag & Release | tag/release | v0.347.3 published | merge-result.txt |
| 16:14:43 | accept | 部署前快照 | TEST-DEPLOY | HEAD 38a22d7；旧 PIDs；Appium 200 | pre-deploy-snap.txt |
| 16:14:5x | accept | 拉代码 ff-only | TEST-DEPLOY | HEAD cd8113a5；追踪文件保留 | pull out |
| 16:15:0x | accept | SIGTERM 停旧三件套 | TEST-DEPLOY | 无残留 | stop out |
| 16:15:23 | accept | `w1:pB` 起新服务 | TEST-DEPLOY | 新 PID 3149078/3149106/3149110 | post-deploy-snap1.txt |
| 16:15:54 | accept | 部署后快照 1 | TEST-DEPLOY/SMOKE | W/E/TB=0；启动标记齐全 | post-deploy-snap1.txt |
| 16:16 | accept | 关闭 fix 终端；issue 复核；worktree 核对 | TEST-CLEANUP | 无残留；issue=[] | cleanup-check.txt、issue-check.txt |
| 16:20:48 | accept | 部署后中间快照 | TEST-DEPLOY/SMOKE | 145 行 / 11764 B；W/E/TB=0 | post-deploy-snap2.txt |
| 16:25:43 | accept | 部署后快照 3（距快照 1 9m49s） | TEST-DEPLOY/SMOKE | 147 行 / 12009 B；W/E/TB=0；PIDs 未变 | post-deploy-snap3.txt |
| 16:27 | accept | 归档 docs 提交并 push | 报告归档 | 单提交 docs: 归档 run54 巡检报告（仅 docs；SHA 以 git log -1 为准） | git log |

## Final Decision
- Accepted: AC-A1, AC-A2, AC-A3, AC-TESTS, AC-FULL, AC-LINT, AC-CI, AC-MERGE, AC-DEPLOY, AC-SMOKE, AC-CLEANUP
- Failed: 无
- Blocked/reopened: 无
- Skipped force majeure: 无
- Partial（未直接真机复现，转冒烟路径）: AC-REAL-E2E
- Open development demands: 无
- Residual risk: 三个缺陷的真实 UI 时序仅由独立端口/用例探针与部署后日志验证，未真人重放；部署后观察窗较短（~9m49s），长期运行与 15:00 定时 `/radio radar` 的真实日志需下一轮巡检复核。
- User follow-up required: 无（issue 为空；远端遗留物按规范未清理）
