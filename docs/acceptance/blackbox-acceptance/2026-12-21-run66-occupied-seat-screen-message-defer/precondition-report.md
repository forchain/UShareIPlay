# Precondition Check Report — run66 验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run66-occupied-seat-screen-message-defer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/
- source_contract: acceptance-contract.md (v1.0)
- check_timestamp: 2026-12-21 01:04 CST（远端基线快照）/ 2026-12-21 01:02–01:08 CST（本地前置探测）

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 12
- Passed: 12
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Local repo | worktree on PR branch / HEAD 绑定 | `git rev-parse HEAD`, `git log -1`, `git status --short` | HEAD `93ddf9baa5e59c85127cde895599bd87b9d01ae7`（`docs: run66 修复报告`）；branch `fix/occupied-seat-screen-message-defer`；仅 untracked `.commandcode/`、`docs/patrol/run66-health-report.md`、`docs/patrol/run66-patrol-report.md` | passed | None |
| RES-002 | Local repo | PR base `ef088d2` 可读、baseline worktree 可建 | `git rev-parse main origin/main`; `git worktree add --detach /tmp/run66-acc-old ef088d2` | main = origin/main = `ef088d2f97b4de35a97b09fbd59fad4705671ac1`；baseline worktree HEAD `ef088d2` | passed | None |
| RES-003 | Python env | pytest / 依赖可用 | `.venv/bin/python --version`; `.venv/bin/python -m pytest --version` | Python 3.13.5；pytest 9.0.2 | passed | None |
| RES-004 | GitHub | `gh` 认证与 PR #607 读取 | `gh auth status`; `gh pr view 607` | active `OutlierChainer`（未切账号）；PR #607 OPEN，head `93ddf9b`，base `ef088d2` | passed | None |
| RES-005 | GitHub | PR CI 与可合并性 | `gh pr checks 607`; `gh pr view --json mergeable,mergeStateStatus` | `Test pass 5m50s`（run 50653687087）；`MERGEABLE` / `CLEAN`；仅 1 个 open PR | passed | None |
| RES-006 | GitHub | issue 查询（关联 issue 核对） | `gh issue list --state open`; `--label ready-for-agent`; `closingIssuesReferences` | open issues `[]`；ready-for-agent `[]`；closingIssuesReferences `[]` | passed | None |
| RES-007 | Remote access | herdr machine `ushare-play-103` 可达 | `herdr --machine ushare-play-103 pane list` | 9 panes；`w1:pA` = `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`（cwd 仓库根），已核对标题+cwd | passed | None |
| RES-008 | Remote baseline | 远端 HEAD/tag/工作树/遗留物基线 | 只读快照 1（`/tmp/run66_accept_snap1.out`） | HEAD `894e6185d788f8c0967fbf1bd41abfb31e9ff707` / main / `v0.353.2`；` M appium.sh`、`?? 200/260/300` | passed | None |
| RES-009 | Remote service | SharePlay / Appium / uiautomator2 进程基线 | 快照 1 `ps` | SharePlay `3905043/3905078/3905081`（22:04:24–26）；Appium `2880692/2880695`（Dec 17 22:08:50）；uiautomator2 `3907489`（22:14:27） | passed | None |
| RES-010 | Remote service | Appium HTTP 200/ready、adb 双设备 | 快照 1 `curl 127.0.0.1:4723/status`; `adb devices -l` | HTTP 200 `ready:true` v2.13.1；`emulator-5554 device`、`goldens-galaxy-note9…:5555 device` | passed | None |
| RES-011 | Remote logs | 主日志/chat 日志/events 可读、基线计数 | 快照 1 流式统计 | 主日志 1,306 行 / 120,854 B（mtime 01:02:54），D535 I692 NONE37 C29 **W13 E0**、`Traceback=0`；chat 156 行 / 12,205 B（mtime 01:04:26）；events total 15,966 全 INFO | passed | None |
| RES-012 | Remote state | `status.json`、锁、room_state、config | 快照 1 | `InChatReady` + `["message_content","input_box_entry"]`；`ui_lock=unlocked`；`queue_size=0`；party_id `FM15321640`×2；`timers_running=true`；`ui_lock 73/73 end_held=0 over=0 under=0`；`chat_backfill 16/16`；room_state 27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36；`config.yaml:719 http_timeout: 90`；config.local 2258 B / mtime 12-15 23:52:03 | passed |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无（验收范围与判定标准由任务书明确）

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes (Proceed to Lock Approval)  [ ] No (Blocked)

## 验收开始前远端基线快照摘要（快照 1，2026-12-21 01:04:47 CST）
- 远端构建：`894e6185` / main / `v0.353.2`（run65 PR #606 squash）；**PR #607 修复未部署**；`origin/main` ref 同 `894e6185`。
- 进程：SharePlay `3905043/3905078/3905081`、Appium `2880692/2880695`、uiautomator2 `3907489`（与 run66 巡检快照 00:09:24 / 00:26:47 完全一致，无重启）。
- 服务：Appium HTTP 200 / ready v2.13.1；adb 双设备 `device`。
- 主日志：1,306 行 / 120,854 B / mtime 2026-12-21 01:02:54；D535 I692 NONE37 C29 W13 **E0**；`Traceback=0`；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=2`、`_on_driver_reinit=1`、`初始化 Appium Remote Driver 失败=0`、`Failed to write observability event=0`、`wall-clock budget=0`、`bounded_connection=0`、`observability-writer=0`。
- 主日志签名（W/E 明细同 run66 巡检）：`cannot find input box entry after one retry, message not sent`=2（22:53:41 / 22:54:24，旧构建 P2-C 已知）；`input_box_entry … tvChat not found`=4；`Playback started=2` / `Playback rejected=2` / `send_playing_message=70`；`Online users count mismatch=4`（D）；`room_name_in_dialog=3`（D）；`Triggering timer=7`（23:00 / 00:00 / 01:00）。
- chat 日志：156 行 / 12,205 B（mtime 01:04:26）。
- 锁：`ui_lock_acq=73 ui_lock_rel=73 end_held=0 over=0 under=0`；`chat_backfill_acq=16 rel=16`；`LOCK_WE=8`、`LOCK_C=21`、`TB_IN_LOCK=0`。
- `status.json`（ts `2026-12-21T01:04:46+08:00`）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`foreground_app=Soul`、`timers_running=true`。
- events（`artifacts/20261220-220429-da1c68d2`）：total 15,966，全部 INFO（nonINFO=0）；`driver.request_timeout=0`；`driver.reinit.start/ok/error=1/1/0`；`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`；`command.received/dispatch/result=15/15/15`（12 ok / 3 业务拒绝）；`queue.drain 11/11`；`message.dispatch.screen=12`（10 true / 2 false，仍为旧构建 22:53:41 / 22:54:24）；`state.ready=5,279`（first 22:07:11，last 01:04:48，max gap 87s，`>90=0`、`>300=0`）；`state.snapshot=5,292`（双锚点 5,279；only input_box_entry 5；空 8；均短瞬态）。
- 遗留物：`data/room_state.json` 27 B / sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5` / mtime 12-20 10:23:36；`config.local.yaml` 2258 B / mtime 12-15 23:52:03；`config.yaml:719 http_timeout: 90`；`git status --short` 仅遗留物。

> 证据：`evidence/remote-snap1.txt`（原始快照输出，142 行）。
