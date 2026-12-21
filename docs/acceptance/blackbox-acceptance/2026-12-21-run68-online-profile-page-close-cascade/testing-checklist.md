# Testing Checklist — run68 验收（PR #608）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run68-online-profile-page-close-cascade
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run68-online-profile-page-close-cascade/
- source_contract: acceptance-contract.md (v1.0)

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-BUILD | 构建绑定：PR head/base、提交、远端未部署 | 本地 worktree + GitHub 只读 | `git rev-parse HEAD origin/main`、`git log`、`git branch`、`gh pr view 608`；远端快照 HEAD/tag/status | PR #608 head `6f44b91`（`a3b6f44` 代码 + `6f44b91` 报告）；base `213c92b`；远端 HEAD `e3f8145` / `v0.354.2`（修复未部署） | `evidence/local-main-check.txt`、`evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt` | 远端 HEAD 意外变化 → 停止并报告 | passed |
| TEST-002 | AC-DIFF | 差分范围与静态纪律 | `git diff 213c92b..6f44b91`；新增行扫描；`py_compile`；ruff | 查看 name/stat、`diff --check`、新增 src/config 行扫描、静态检查 | 仅 8 个预期文件；无轮询日志/无新动态反射风格；`diff --check` 干净；`py_compile` 通过；ruff 仅既有 F541 | `evidence/diff-scan.txt` | 越界或违规 → FAIL 并报编排者 | passed |
| TEST-003 | AC-PROBE-CLOSE | 已管理员路径收尾行为差分（run68 必修复现形态） | baseline worktree `/tmp/run68-acc-baseline`（`213c92b`）+ candidate worktree（`6f44b91`），同一探针 `probes/run68_probe.py` | 替身 DOM：资料页在屏（`sender_nickname` + `profile_page_actions`，无 `ivClose`/`iv_close`），抽屉仍在后面；经 `OnlineDrawer.close_profile_card` 公共入口驱动 | baseline：`result=false`、2 轮 3 键共 6 次等关闭键、资料页+抽屉仍开着、`press_backs=0`；candidate：`result=true`、`press_backs=1`、资料页关闭、`online_users_close` 点击关抽屉、`close_key_clicks=["online_users_close"]` | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | candidate 仍失败或 baseline 未复现 → FAIL 并报编排者 | passed |
| TEST-004 | AC-PROBE-SAFETY | 安全不变量：不盲按返回 / 幂等 / 按返回无效 | 同 TEST-003 | 探针 `AC-FIX-NO-MARKER` / `AC-FIX-IDEMPOTENT` / `AC-FIX-BACK-STICKS` | 缺底栏判据：`result=false`、`press_backs=0`；房间态：`result=true`、`press_backs=0`、无点击；按返回后资料页仍在：`result=false`、`press_backs=1` | 同 TEST-003 | 任一偏离（盲按/假成功）→ FAIL | passed |
| TEST-005 | AC-REGRESS-TARGETED | 定向回归 | candidate worktree | `.venv/bin/python -m pytest tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py tests/test_gift_via_online_drawer.py tests/test_username_identity_resolution.py tests/test_private_reply_sender.py tests/test_online_lookup_seat_fallback.py tests/test_config_loader.py -q` | 全部通过（期望 210 passed） | `evidence/pytest-targeted.txt` | 失败 → FAIL | passed |
| TEST-006 | AC-REGRESS-ARCH | 架构护栏不回归 | candidate worktree | `.venv/bin/python -m pytest tests/test_architecture_boundaries.py -q` | 全部通过（期望 31 passed） | `evidence/pytest-architecture.txt` | 失败 → FAIL | passed |
| TEST-007 | AC-REGRESS-FULL | 全量回归 | candidate worktree | `.venv/bin/python -m pytest -q` | 0 failed（期望 ≥3357 passed） | `evidence/pytest-full.txt` | 失败 → FAIL | passed |
| TEST-008 | AC-CI | PR #608 CI 与可合并性 | GitHub 只读 | `gh pr checks 608`；`gh pr view 608 --json state,mergeable,mergeStateStatus,statusCheckRollup` | `Test pass`；OPEN/MERGEABLE/CLEAN；head `6f44b91` | `evidence/local-main-check.txt` | 未通过/未完成 → 记录状态，不得假装通过 | passed |
| TEST-009 | AC-SCOPE | PR 范围、提交数、无关联 issue、唯一 open PR | GitHub 只读 | `gh pr view 608`；`gh issue list`（open / ready-for-agent）；`gh pr list --state open` | 2 commits（合并须 squash）；issue 全 `[]`；open PR 仅 #608；PR body 无 `Closes` | 同上 | 越界 → 报告编排者 | passed |
| TEST-010 | AC-REMOTE-HEALTH | 远端只读健康两次快照（间隔 ≥5min） | 远端 `w1:pA` 上传只读脚本 `/tmp/run68_accept_snap.sh`，输出 `/tmp/run68_accept_snap1/2.out` | 运行脚本两次；核对 HEAD/PIDs/Appium/adb/日志推进 | HEAD 仍 `e3f8145`（未部署）；PIDs 不变；Appium 200/ready；adb 双设备探活 rc=0；主日志/chat 推进 | `evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt` | 服务异常/重启 → 立即报告，不擅自恢复 | passed |
| TEST-011 | AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/party_id/Traceback/遗留物 | 两次快照 | 读取 `status.json`、锁统计、`Traceback`、room_state sha256、`git status` | `InChatReady`+双锚点；`ui_lock=unlocked`；`queue_size=0`；party_id 一致；`timers_running=true`；锁平衡（`end_held=0/over=0/under=0`）；`Traceback=1`（仅 01:25:52 已知启动瞬态）；room_state 内容/sha 不变、遗留物未变 | 同 TEST-010 | 任一偏离 → 记录并报告 | passed |
| TEST-012 | AC-REMOTE-EVENTS | 观测窗口事件流、就绪连续性、新事件归因 | 两次快照 + 只读日志摘录 | 流式统计当前 run `events.jsonl` 与主日志 W/E；检查 `state.ready` gap；核对 10:23–10:35 事件 | 观测窗内 events 全 INFO、无新增 W/E/TB、`driver.request_timeout=0`、`recovery` 1/0/1/0/0；`state.ready` 推进、>300s gap=0；10:23–10:35 新 W 已归因（派对关闭/重建 + 修复节点取证） | 同 TEST-010、`evidence/remote-peek-postpatrol-1022-1026.txt` | 出现无法归因的新 W/E/TB → 记录并报告 | passed（窗口内） |
| TEST-013 | AC-SMOKE-CHAIN | 聊天/播放/命令链路未受影响 | 两次快照 | 核对 `chat.log`、`send_playing_message`、`Playback*`、`command.result`、`message.dispatch.screen`、Timer 触发 | chat 推进；`Playback started=11`、`Playback failed/rejected=0`；`command.result` 24 ok / 3 已知 fail；`screen` 30→31 全 `sent:true`、`sent_false=0`；11:00 Timer `keyword_11`+`playlist` success | 同 TEST-010 | 链路中断或新增不可解释失败 → 记录并报告 | passed |
| TEST-014 | AC-FIX-REGRESSION | 必修项 1 回归签名远端复核（旧构建未部署） | 两次快照主日志 markers/signatures | 统计观察窗（11:01:29→11:06:48）新增级联签名与修复新 marker；核对 09:56 历史集群仍在 | 观察窗内无新增 `online_users_close`/`close_button`/`close_button_1` 超时、无新 `close_profile_card` W、无新 `_toggle`/`react_to_page`/`座位面板展开失败`；修复新 marker 全 0（旧构建）；09:56 历史集群留存 → **截至快照 2 无复发；但该缺陷难复现，修复路径未被真机演练** | 同 TEST-010 | 不判「已修复」；标 deferred | deferred |
| TEST-015 | AC-LIVE | run65/66/67 DEFER：D1 首个真机 `driver.request_timeout` 样本 + P2-C 真机路径 | 核对远端 HEAD 与事件 | 检查远端是否部署 PR #608 及是否出现 `Cannot seat`/`sent:false`/`cannot find input box entry after one retry` 样本 | 远端仍 `e3f8145`（修复未部署）；`Cannot seat=0`、`cannot find input box entry after one retry=0`、`sent:false=0`、无 57 字符消息 → **未触发 / 未验证** | 同 TEST-010 | 不得判定「真机已验证」 | deferred |
| TEST-016 | AC-CONTENTION | run65/66/67 DEFER：巡检脚本争用因果 | 复核巡检报告 §4 + 本轮纪律 | 核对读取 run 目录数、流式、耗时 | 只读 1 个当前 run 目录 + 主日志/chat（流式）；未全量 glob；争用因果仍无主机监控数据 → 未证实 | `docs/patrol/run68-health-report.md` §4 | 标 deferred/未证实 | deferred |
| TEST-017 | AC-PROD | run65/66/67 DEFER：部署后运行态连续性 | 阶段限制 | 核对是否执行合并/部署 | 验收阶段未合并/未部署；仅旧构建观察窗连续性已证 → 部署后连续性 deferred | — | 标 deferred | deferred |
| TEST-018 | AC-ISSUE | 纳入开发计划的 issue 验收 | GitHub 只读 | `gh issue list`（open / ready-for-agent）；`gh pr list --state open` | 全部 `[]`；本轮无纳入开发计划的 issue（不适用，无 issue 验收证据） | `evidence/local-main-check.txt` | 若有 issue 未覆盖 → 报告编排者 | passed |
| TEST-019 | AC-ARCHIVE | 制品齐全、未改代码/未提交 | 本地目录与 `git status` | 核对验收目录、报告、`git status --short`、`git worktree list` | 制品与报告齐全；产品代码零改动；仅新增未跟踪验收目录/报告；未 commit/push/merge/deploy；baseline worktree 已移除 | `evidence/final-git-status.txt` | 若有越权改动 → FAIL | passed |
| TEST-020 | AC-REMOTE-EVENTS（补充） | 巡检结束→验收开始之间远端活动归因（非验收操作、非 PR 回归） | 远端只读日志摘录（`sed` 主日志 2240–2400 / 2750–2870 / 2890–2982；grep gift/admin） | 读取 10:22–10:36 主日志与 gift/chat 行 | 10:23:48 `派对关闭了` W → 10:23:52 自动新建同 ID 派对、10:24:13 房主入座；10:25:28–10:25:51 主题更新过频/`room_info_close`/`close_button_1` 超时/`scroll_container_until_element` 达最大滑动 共 9 W；10:32:50 礼物 1 次；10:33:53 `𝐎𝐫𝐞𝐨.！🍪成为了管理员`（修复节点 probe1，§8 已披露）；10:33:47–10:35:52 修复节点取证 8 条 W（§8 已披露） | `evidence/remote-peek-postpatrol-1022-1026.txt` | 若发现无法归因的异常 → 记录并报告 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地只读 git / pytest / 独立探针；GitHub 只读 `gh pr view/checks/list`、`gh issue list`；远端仅 `herdr --machine ushare-play-103 pane list|read|run`（只向核对过的 `w1:pA` 注入只读脚本）。
- Disallowed observations: 不向服务/Appium/tail/sqlite 面板注入；不使用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；不全量扫 `artifacts/2026*`；不读取未列出的 run 目录；不合并/部署/改代码/改遗留物。
- External side-effect limits: 远端只读；不重启服务、不 `adb connect`、不投递机器人命令、不 `git pull`/checkout/stash/clean；产物只落 `/tmp/run68_accept_*`（不覆盖历史文件）；本地不提交、不合并、不部署。
- Retry/remediation limits: 远端快照一次失败即停止排查，不反复重试；本地 pytest 失败即保留原始输出并报告；修复节点问题不自行修复，只报告编排者。
- Prerequisite dependencies: 本地 git/gh/`.venv`；远端 herdr 可达 + 仓库 shell `w1:pA`。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 11:03 CST | 11:07 CST | passed | `evidence/local-main-check.txt`、`evidence/remote-snap1-110129.txt` | PR #608 head `6f44b91` / base `213c92b`；远端仍 `e3f8145` / `v0.354.2`（未部署） |
| TEST-002 | 11:03 CST | 11:03 CST | passed | `evidence/diff-scan.txt` | 8 预期文件；diff --check 干净；py_compile OK；ruff 仅既有 F541（`tests/test_admin_via_online_drawer.py:240`） |
| TEST-003 | 11:04 CST | 11:05 CST | passed | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | baseline `result=false`、6 次关闭键等待、资料页+抽屉仍开、backs=0；candidate `result=true`、backs=1、`online_users_close` 点击关抽屉 |
| TEST-004 | 11:04 CST | 11:05 CST | passed | 同 TEST-003 | 缺判据 backs=0 / 房间态幂等 backs=0 / 按返回无效 backs=1 且 False |
| TEST-005 | 11:02 CST | 11:02 CST | passed | `evidence/pytest-targeted.txt` | **210 passed in 9.68s** |
| TEST-006 | 11:03 CST | 11:03 CST | passed | `evidence/pytest-architecture.txt` | **31 passed in 0.90s** |
| TEST-007 | 11:02 CST | 11:08 CST | passed | `evidence/pytest-full.txt` | 见 execution-report §1（全量 pytest 结果） |
| TEST-008 | 10:58 CST | 11:07 CST | passed | `evidence/local-main-check.txt` | 10:57 首查 pending → 11:07 复检 **Test pass 5m55s**、OPEN/MERGEABLE/CLEAN |
| TEST-009 | 11:03 CST | 11:07 CST | passed | 同 TEST-008 | 2 commits；无关联 issue；仅 #608 open |
| TEST-010 | 11:01 CST | 11:06 CST | passed | `evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt` | 快照 1 = 11:01:29；快照 2 = 11:06:48（间隔 319s ≥5min） |
| TEST-011 | 11:01 CST | 11:06 CST | passed | 同上 | 状态/锁/遗留物/room_state（内容与 sha 不变；mtime 12-21 10:23:52，见执行报告 §2.4） |
| TEST-012 | 11:01 CST | 11:06 CST | passed（窗口内） | 同上、`evidence/remote-peek-postpatrol-1022-1026.txt` | 窗口内 events 全 INFO、W31/E1/TB1 不变；巡检后 10:23–10:35 新 W 已归因 |
| TEST-013 | 11:01 CST | 11:06 CST | passed | 同上 | screen 30→31 全 true；Playback started=11 / failed=0 / rejected=0；11:00 Timer 命令 success |
| TEST-014 | 11:01 CST | 11:06 CST | deferred | 同上 | 窗口内无新增级联签名；旧构建仍有 09:56 历史集群；修复新 marker=0；**该缺陷难复现，修复路径未被真机演练** |
| TEST-015 | 11:01 CST | 11:06 CST | deferred | 同上 | 远端仍 `e3f8145`；`driver.request_timeout=0`、`Cannot seat=0`、`sent_false=0`；未触发/未验证 |
| TEST-016 | 10:58 CST | 11:06 CST | deferred | 巡检报告 §4 | 本轮纪律：仅当前 run 目录 + 主日志/chat 流式；因果未证实 |
| TEST-017 | — | — | deferred | — | 验收阶段未合并/部署 |
| TEST-018 | 11:03 CST | 11:07 CST | passed | `evidence/local-main-check.txt` | open/ready-for-agent issue 全 `[]`；无纳 issue |
| TEST-019 | 11:08 CST | 11:08 CST | passed | `evidence/final-git-status.txt` | 见执行报告 §6 |
| TEST-020 | 11:03 CST | 11:07 CST | passed | `evidence/remote-peek-postpatrol-1022-1026.txt` | 10:23 派对关闭→自动重建；10:32 礼物；10:33–10:35 修复节点取证 8 W（§8 已披露） |
