# Precondition Check Report — run65 验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run65-recovery-dispatch-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/
- source_contract: acceptance-contract.md
- check_timestamp: 2026-12-20 21:40–21:47 CST

## Precheck Summary
- Overall Status: **passed**
- Total Dependencies: 10
- Passed: 10
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Repo | 验收 worktree 与 PR head 就绪 | `git -C .../run65-fix rev-parse HEAD origin/main`、`git branch --show-current`、`git status --short` | HEAD `67b1b4c8f9657567dd00980d1f4080a150322fa4`（branch `fix/run65-recovery-dispatch-and-timeout-bound`）；`origin/main`=`1a61c637b809f5a750c4fe7f26bf590560d77836`；仅 untracked `.commandcode/`、巡检只读副本、验收目录；`evidence/preconditions.txt` | passed | None |
| RES-002 | GitHub | PR #606 元数据与 CI 可读 | `gh pr view 606 --json ...`、`gh pr checks 606`、`gh auth status` | OPEN / MERGEABLE / CLEAN；head `67b1b4c`；base `1a61c63`；`Test pass 5m20s`（run 50632201555）；活跃账号 `OutlierChainer`（未切账号）；`evidence/pr-metadata.txt` | passed | None |
| RES-003 | GitHub | issue/PR 只读查询 | `gh issue list --state open` / `--label ready-for-agent`；`gh pr list --state open` | open issues `[]`；ready-for-agent `[]`；open PR 仅 #606；`evidence/issue-check.txt` | passed | None |
| RES-004 | Local toolchain | 候选/基线 pytest 与解释器 | `.../.venv/bin/python --version`、`pytest --version` | Python 3.13.3；pytest 9.0.2；`evidence/preconditions.txt` | passed | None |
| RES-005 | Local comparison | baseline worktree（`origin/main`）创建与清理 | `git worktree add --detach /tmp/run65-acc-old origin/main`；`git -C /tmp/run65-acc-old rev-parse HEAD` | 成功；HEAD `1a61c637b809f5a750c4fe7f26bf590560d77836`；`evidence/preconditions.txt`；验收结束移除 | passed | None |
| RES-006 | Remote host | herdr machine `ushare-play-103` 可达 + 安全面板识别 | `herdr --machine ushare-play-103 pane list`（注入前重查） | `w1:pA` 标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库根（safe）；另确认 `w1:pC`/`w1:p5` 为 logs shell；避开 `./appium.sh`(p1)、`bash ./run.sh`(pB)、`tail -f ../logs/chat.log`(p3)、`sqlite_web`(p6)；`evidence/remote-snap1.txt`（见 pane 核对记录） | passed | None |
| RES-007 | Remote repo | 远端 HEAD / 分支 / 遗留物只读可见 | herdr `w1:pA` 运行只读快照脚本（`/tmp/run65_accept_probe.sh`，base64 上传） | HEAD `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`（main，tag `v0.352.4`）；`git status --short` = ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`git worktree list` 仅主工作区；`evidence/remote-snap1.txt` | passed | None（保持原样） |
| RES-008 | Remote service | SharePlay/Appium/uiautomator2 进程 + Appium HTTP 200/ready + adb 双设备 | 远端只读快照 1（2026-12-20 21:42:52 CST） | SharePlay `3752640/3752661/3752664`（Sun Dec 20 11:47:05/06 起）；Appium `2880692/2880695`（Dec 17 22:08:50 起）；uiautomator2 `3880791`（20:22:19）；Appium `ready=true` v2.13.1 + `HTTP_CODE=200`；adb `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device`；`evidence/remote-snap1.txt` | passed | None |
| RES-009 | Remote logs/state | 主日志/chat 日志/events/status/room_state 只读可读 | 远端只读快照 1；`wc -l`/`stat`/python 解析 `UShareIPlay.log`、`chat.log`、`artifacts/20261220-114709-6ce7c764/{events.jsonl,status.json}`、`data/room_state.json` | 主日志 2970 行 / 269221 B / mtime 21:40:27；chat 576 行 / 45400 B / mtime 21:42:04；events 51996 条（INFO 51995 / WARNING 1）；`status.json` `InChatReady` + 双锚点、`ui_lock=unlocked`、`queue_size=0`；`room_state.json` 27 B sha256 `71a68c…` mtime 10:23:36；`evidence/remote-snap1.txt` | passed | None |
| RES-010 | Safety boundary | 远端只读纪律、禁止注入面板与破坏性动作 | 全程仅 `herdr --machine ushare-play-103 pane list/read/run`；注入前核对 `terminal_title`+cwd；脚本/输出仅 `/tmp/run65_accept_*` | 仅向 `w1:pA` 注入；未 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未重启服务；未投递机器人命令；未改动远端遗留物与历史 `/tmp` 文件 | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无。
- Unclear scope / requirements: 无（任务书范围、边界与交付物明确；PR #606 与上游报告齐全）。

## Baseline Snapshot (before acceptance execution)
- 验收开始前远端基线（2026-12-20 21:42:52 CST，`evidence/remote-snap1.txt`）：
  - 远端构建：`c0b9bfb`（main，`v0.352.4`）——**PR #606 修复未部署**（符合任务书与修复报告声明）。
  - PIDs：SharePlay `3752640/3752661/3752664`；Appium `2880692/2880695`；uiautomator2 `3880791`。
  - Appium HTTP 200 / `ready:true` v2.13.1；adb 双设备 `device`。
  - 主日志 2970 行 / 269221 B / mtime `2026-12-20 21:40:27`；级别 `D=1316 I=1474 NONE=105 W=26 C=48 E=1`；`Traceback=0`；`Application stopped=0`；`logger 设置完成=2`；`toggle_paused=0`。
  - 既有 27 条 W/E（26W+1E）均为巡检已归因的事件驱动项（11:50–16:20 七个簇；含 12:30:01 `avatar_card:670` E、P2-C 两次、15:51 `/admin` 失败分支等），游标 20:30 后无新增。
  - events（run `20261220-114709-6ce7c764`）：`total=51996`，levels `INFO=51995 / WARNING=1`；该 WARNING 为已知 `2026-12-20T20:18:16` `driver.request_timeout`（`get_page_source`/`op=read`/`elapsed_s=127.316`）；`driver.reinit.start/ok/error = 1/1/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry = 1/0/1/0/0`；`state.ready=17238`（first 11:48:30，last 21:42:52；max gap 391s@20:16:08→20:22:39，`>300s=1` 即历史样本）；`state.snapshot` anchors 双锚点 17238 / 缺 `input_box_entry` 3 / 空 19 / `input_box` 2（短瞬态）。
  - `status.json`（ts 21:42:52）：`foreground_app=Soul`、`soul_ui_state=InChatReady`、`anchors=[message_content,input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`（操作者 13:41:54 `/timer stop` 已知停用态）。
  - 锁：`ui_lock 179/179`、`chat_backfill 50/50`、`end_held=0`、`over=0`、`under=0`、`LOCK_WE=22`、`LOCK_C=43`、`TB_IN_LOCK=0`。
  - 命令链路：`command.received/dispatch/result=36`，`command.result` 29 success / 7 fail（均为既有业务拒绝，如无相邻空位、播放歌单保护、已是管理员等）；`message.dispatch.screen=36`（34 true / 2 false 已知 P2-C）；`queue.drain.start/end=23/23`。
  - 主日志播放链路：`Playback started=5`、`Playback rejected=1`（13:00:16 业务保护）、`Playback failed=0`、`send_playing_message=170`；chat.log 576 行（mtime 21:42:04）。
  - `data/room_state.json`：27 B、sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5`、mtime `2026-12-20 10:23:36`、`{"expected_party_id": null}`。
  - `config.yaml:719 http_timeout: 90`；`config.local.yaml` 无 `http_timeout` 覆盖。
- 本地基线：PR #606 head `67b1b4c`；base `origin/main` `1a61c63`；CI `Test pass 5m20s`；open issue/ready-for-agent `[]`。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes (Proceed to Lock Approval)  [ ] No (Blocked)
- 注：本任务书为单节点预授权交付（任务书即契约审批），未单独等待交互式人工审批；验收过程按契约记录全部证据与判定，交由编排者裁决。
