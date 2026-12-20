# Testing Checklist — run66 验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run66-occupied-seat-screen-message-defer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/
- source_contract: acceptance-contract.md (v1.0)

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-DIFF | 差分范围与静态纪律 | `git diff ef088d2..HEAD`；baseline/candidate worktree | 查看 name-status/stat、`diff --check`、扫描新增 src 行（日志/`getattr`）、`py_compile` | 仅 3 个预期文件；config/脚本未改；无新增轮询日志/`getattr`；语法通过 | `evidence/diff-scan.txt` | 若越界或含违规 → FAIL 并报编排者 | passed |
| TEST-002 | AC-FIX-P2C | 同级占座分支（run66 57 字符消息）延迟至资料卡关闭后 | 两个独立 worktree（baseline `ef088d2` / candidate `b592034`），同一探针 `probes/run66_probe.py` | 以替身 DOM 挂载资料卡并模拟遮挡（卡在屏时 `send_message` 返回 error）；经 `SeatService.check_user_specific_seat("Chainer", 9)` 公共入口驱动；同级 L9/L9 | baseline：`blocked_send_attempts=1`、`Cannot seat ...` 在 `card_attached=true` 时发送、`sent:false`；candidate：`blocked_send_attempts=0`、发送时 `card_attached=false`、`sent:true`（`message_len=57`） | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | 若 candidate 仍出现 blocked/`sent:false` → FAIL 并报编排者 | pending |
| TEST-003 | AC-FIX-NONAME | 昵称未渲染分支延迟至卡关闭后 | 同 TEST-002 | 资料卡 `opened=true` 但昵称 `None`；驱动公共入口 | baseline：`Failed to verify occupant on seat 9` 在卡挂载时发送、`sent:false`；candidate：卡关闭后发送、`sent:true` | 同 TEST-002 | 同上 | pending |
| TEST-004 | AC-FIX-MANAGE | `click_seat_off_button` 失败分支延迟至卡关闭后 | 同 TEST-002 | `wait_for_element_clickable("seat_off")` 返回 None；驱动公共入口 | baseline：`Unable to manage seat 9 for Chainer` 卡挂载时发送、`sent:false`；candidate：卡关闭后发送、`sent:true` | 同 TEST-002 | 同上 | pending |
| TEST-005 | AC-FIX-INVARIANT | 顺序与副作用不变量 | 同 TEST-002 | 检查 3 用例探针字段 | 卡先关后发；同级分支 `seat_off_clicked=false`；`Welcome` 在卡打开前；`back_sources=["seat_flow"]`；`collapse_calls=1`；`ui_lock_locked_after=false` | 同 TEST-002 | 任一不变量偏离 → FAIL 并报编排者 | pending |
| TEST-020 | AC-R2-FALLBACK | 旧 P2-C 一次重试降级未被破坏 | candidate worktree | diff 静态核对 `soul_handler.py`/`message_dispatch.py` + `pytest tests/test_soul_handler_chat_window.py -q` | 两文件相对 base 无改动；`send_message` 二次 `wait_for_element_clickable` 与 warning/error 返回保持；测试全通过 | 原始输出 `evidence/r1-r2-static-evidence.txt`、`evidence/r2-soul-handler-retry.txt` | 若降级路径变化或测试失败 → FAIL | pending |
| TEST-006 | AC-REGRESS-SEAT | 座位检查定向回归 | candidate worktree | `.venv/bin/python -m pytest tests/test_seat_check.py -q` | 全部通过（7 passed） | `evidence/pytest-seat-check.txt` | 失败 → FAIL | pending |
| TEST-007 | AC-REGRESS-ARCH | 架构护栏不回归 | candidate worktree | `.venv/bin/python -m pytest tests/test_architecture_boundaries.py -q` | 全部通过（31 passed） | `evidence/pytest-architecture.txt` | 失败 → FAIL | pending |
| TEST-008 | AC-REGRESS-FULL | 全量回归 | candidate worktree | `.venv/bin/python -m pytest -q` | 0 failed（期望 3356 passed） | `evidence/pytest-full-candidate.txt` | 失败 → FAIL | pending |
| TEST-009 | AC-CI | PR #607 CI 与可合并性 | GitHub 只读 | `gh pr checks 607`；`gh pr view 607 --json …` | `Test pass`；OPEN/MERGEABLE/CLEAN；head `93ddf9b` | `evidence/pr-and-issue-metadata.txt`、`evidence/binding.txt` | 未通过/未完成 → 记录状态，不得假装通过 | pending |
| TEST-010 | AC-SCOPE | PR 范围、提交数、无关联 issue | GitHub 只读 | `gh pr view 607`；issue/PR 列表 | 2 commits（合并需 squash）；无关联 issue；仅 #607 open | 同 TEST-009 | 越界 → 报告编排者 | pending |
| TEST-011 | AC-REMOTE-HEALTH | 远端只读健康两次快照（间隔 ≥5min） | 远端 `w1:pA` 上传只读脚本，输出 `/tmp/run66_accept_snap1/2.out` | 运行 `snapshot-script.sh` 两次；核对 HEAD/PIDs/Appium/adb/日志推进 | HEAD 仍 `894e6185`（未部署）；PIDs 不变；Appium 200/ready；adb 双设备；主日志/chat 推进 | `evidence/remote-snap1.txt`、`evidence/remote-snap2.txt` | 服务异常/重启 → 立即报告，不擅自恢复 | pending |
| TEST-012 | AC-REMOTE-STATE | 基础冒烟状态/锁/遗留物 | 两次快照 | 读取 `status.json`、锁统计、`Traceback`、room_state sha256、git status | `InChatReady`+双锚点；`ui_lock=unlocked`；`queue_size=0`；party_id 一致；锁平衡（`end_held=0/over=0/under=0`）；`Traceback=0`；room_state/遗留物未变 | 同 TEST-011 | 任一偏离 → 记录并报告 | pending |
| TEST-013 | AC-REMOTE-EVENTS | 事件流与就绪连续性 | 两次快照 | 流式统计当前 run `events.jsonl` 与主日志 W/E | events 全 INFO；无新 W/E/TB；`driver.request_timeout=0`；`state.ready` max gap <90s、`>300=0` | 同 TEST-011 | 出现新 W/E/TB → 记录并报告 | pending |
| TEST-014 | AC-REMOTE-CHAIN | 聊天/播放/命令链路未受影响 | 两次快照 | 核对 `chat.log` 行数、`send_playing_message`、`Playback*`、`command.result`、`message.dispatch.screen` | chat 推进；播放 started、rejected 仅业务保护；命令成功或既有业务拒绝；screen 仅旧构建既有 2 条 `sent:false` | 同 TEST-011 | 链路中断 → 记录并报告 | pending |
| TEST-019 | AC-REMOTE-INCIDENT | 快照后追加只读观察：ADB 设备链路故障 | 远端只读 `grep`/`tail`/`cat`/`adb devices`（不干预） | 在快照 2 后观察 events/主日志/status | 记录任何新 ERROR/恢复失败并归因 | `evidence/remote-postsnapshot-incident.txt` | 若为环境异常 → 记录并上报，不擅自恢复 | pending |
| TEST-015 | AC-LIVE | run65 DEFER：真机修复路径复核 | 核对远端 HEAD 与事件 | 检查远端是否部署 PR #607 及是否出现新同场景样本 | 本轮未部署 → 仍未触发/未验证（写明「该缺陷难复现，修复路径未被真机演练」） | `evidence/remote-snap1/2.txt` | 不得判定「真机已修复」 | pending |
| TEST-016 | AC-CONTENTION | run65 DEFER：巡检脚本争用因果复核 | 复核 run66 巡检报告 §4 + 本轮纪律 | 核对读取 run 目录数、流式、耗时 | 本轮按纪律（4 run 目录、流式、30.1MB、~3.3s）；因果仍无法证实 | `docs/patrol/run66-health-report.md` §4 | 标 deferred/未证实 | pending |
| TEST-017 | AC-PROD | run65 DEFER：部署后运行态复核 | 阶段限制 | 核对是否执行合并/部署 | 验收阶段未合并/未部署 → deferred | — | 标 deferred | pending |
| TEST-018 | AC-ARCHIVE | 制品齐全、未改代码/未提交 | 本地目录与 `git status` | 核对验收目录、报告、`git status --short` | 制品与报告齐全；产品代码零改动；未 commit/push/merge/deploy | `evidence/final-git-status.txt` | 若有越权改动 → FAIL | pending |

## Execution Constraints
- Allowed commands/interfaces: 本地只读 git / pytest / 独立探针；GitHub 只读 `gh pr view/checks/list`、`gh issue list`；远端仅 `herdr --machine ushare-play-103 pane list|read|run`（只向核对过的 `w1:pA` 注入只读脚本）。
- Disallowed observations: 不向服务/Appium/tail/sqlite 面板注入；不使用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；不全量扫 `artifacts/2026*`；不读取未列出的 run 目录；不合并/部署/改代码/改遗留物。
- External side-effect limits: 远端只读；不重启服务、不 `adb connect`、不投递机器人命令、不 `git pull`/checkout/stash/clean；产物只落 `/tmp/run66_accept_*`（不覆盖历史文件）。
- Retry/remediation limits: 远端快照一次失败即停止排查，不反复重试；本地 pytest 失败即保留原始输出并报告。
- Prerequisite dependencies: 本地 git/gh/`.venv`；远端 herdr 可达 + 仓库 shell `w1:pA`。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 01:04 CST | 01:04 CST | passed | `evidence/diff-scan.txt` | 3 预期文件；diff-check 干净；py_compile ok |
| TEST-002 | 01:03 CST | 01:03 CST | passed | `evidence/probe-*.txt` | baseline blocked=1 / sent:false → candidate blocked=0 / sent:true（57）；新回归用例 baseline 失败（AssertionError）/ candidate 通过 |
| TEST-003 | 01:03 CST | 01:03 CST | passed | `evidence/probe-*.txt` | baseline blocked=1 / sent:false → candidate blocked=0 / sent:true（35） |
| TEST-004 | 01:03 CST | 01:03 CST | passed | `evidence/probe-*.txt` | baseline blocked=1 / sent:false → candidate blocked=0 / sent:true（35） |
| TEST-005 | 01:03 CST | 01:03 CST | passed | `evidence/probe-*.txt` | 卡先关后发、seat_off 未点、锁释放、面板收起 |
| TEST-020 | 01:16 CST | 01:16 CST | passed | `evidence/r1-r2-static-evidence.txt`、`evidence/r2-soul-handler-retry.txt`、`evidence/r1-newtest-*.txt` | soul_handler/message_dispatch 相对 base 无改动；18 passed；R1 新用例 baseline 1 failed / candidate 1 passed |
| TEST-006 | 01:04 CST | 01:04 CST | passed | `evidence/pytest-seat-check.txt` | 7 passed |
| TEST-007 | 01:04 CST | 01:04 CST | passed | `evidence/pytest-architecture.txt` | 31 passed |
| TEST-008 | 01:03 CST | 01:08 CST | passed | `evidence/pytest-full-candidate.txt` | 3356 passed in 304.81s，FULL_EXIT=0；7 文件切片 174 passed |
| TEST-009 | 01:06 CST | 01:06 CST | passed | `evidence/pr-and-issue-metadata.txt` | Test pass 5m50s；CLEAN/MERGEABLE |
| TEST-010 | 01:06 CST | 01:06 CST | passed | 同 TEST-009 | 2 commits；无关联 issue；仅 #607 open |
| TEST-011 | 01:04 CST | 01:09 CST | passed | `evidence/remote-snap1/2.txt` | 快照 1 = 01:04:47；快照 2 = 01:09:53 |
| TEST-012 | 01:04 CST | 01:09 CST | passed | 同上 | 状态/锁/遗留物/room_state 一致 |
| TEST-013 | 01:04 CST | 01:09 CST | passed | 同上 | 窗口内 events 全 INFO、无新 W/E/TB；快照 2 已见 01:09:06 进行中 reinit |
| TEST-014 | 01:04 CST | 01:09 CST | passed | 同上 | 链路在位；screen 12（10 true/2 false 旧构建已知） |
| TEST-019 | 01:10 CST | 01:17 CST | failed → 已自愈（环境，非 PR 回归） | `evidence/remote-postsnapshot-incident.txt`、`evidence/remote-snap3.txt` | 01:10–01:13 ADB getprop/dumpsys 超时 → reinit.error ×4、recovery.failed ERROR ×4、E=4；01:14:18 uiautomator2 会话重建、01:14:25 recovery.reinitialized（ok=2）、state.ready 恢复（gap 253s）；SharePlay PID 未变、无人工干预；01:17:18 状态健康但 W14/E4、request_timeout=0 |
| TEST-015 | 01:04 CST | 01:17 CST | deferred | `evidence/remote-snap3.txt` | 修复未部署，`driver.request_timeout=0`；**该缺陷难复现，修复路径未被真机演练** |
| TEST-016 | 01:04 CST | 01:04 CST | deferred | 巡检报告 §4 | 纪律已遵守；因果未证实 |
| TEST-017 | — | — | deferred | — | 验收阶段未合并/部署 |
| TEST-018 | 01:12 CST | 01:12 CST | passed | `evidence/final-git-status.txt` | 见执行报告 |
