# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run71-adb-endpoint-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/
- source_contract: acceptance-contract.md（v1.0）
- check_timestamp: 2026-12-22 09:41–09:45 CST（本地 09:41–09:45；远端快照 09:45:22–23 CST）

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 15
- Passed: 15
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Local repo | worktree `run71-fix` 状态与基线 | `git rev-parse HEAD; branch --show-current; log --oneline -3; status --short` | HEAD `8f8d442`；分支 `run71-fix`；基于 `99e3e1f`；初始 clean | passed | None |
| RES-002 | GitHub | PR/issue 只读可用 | `gh pr view 617/616`、`gh issue view 615`、`gh issue/pr list`（活跃账号 OutlierChainer，未切） | PR #617 OPEN/MERGEABLE，仅 2 docs 文件（+193/−21）；PR #616 MERGED → `99e3e1f`；issue #615 OPEN；open PR 仅 #617；open issue #610/#615 | passed | None |
| RES-003 | Remote access | herdr machine `ushare-play-103` 面板可列/读/注入 | `herdr --machine ushare-play-103 pane list`（09:40/09:44 两次） | 面板清单稳定；`w1:pA` = `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`，cwd 仓库根 → 唯一注入目标；`w1:p1`=`./appium.sh`、`w1:pB`=`./run.sh`、`w1:p3`=`tail -f ../logs/chat.log` 等仅只读/不注入 | passed | None |
| RES-004 | Remote repo | 远端构建/工作区基线（#615 §6.1） | 远端快照脚本 `run71_accept_snap.py`（`/tmp/run71_accept_pre.out`，`evidence/precheck-snapshot.txt`） | HEAD `99e3e1f3d9…` / `main` / `TAG_AT_HEAD=''`；`origin/main` 同 SHA；`git status --short` 仅 `?? 200`、`?? 260`、`?? 300`（**无 ` M appium.sh`**） | passed | None |
| RES-005 | Remote config | 端点与看门狗配置基线 | 同上（`CONFIG` 段） | `config.local.yaml:41-43`：`device:` → `#name: "10.147.18.245:5555"`（注释）→ `name: "goldens-galaxy-note9.tail70818.ts.net:5555"`；深合并后 `EFFECTIVE_DEVICE_NAME` 同值；`config.yaml` reconnect=`enabled=true interval=30 probe=15 connect=15 verify=30 threshold=2`；`appium.sh` sha16 `7def062c5811fcd8`；`config.local.yaml` 2312B mtime 12-21 23:57:30；`room_state.json` 27B sha16 `71a68c27510a17cc` 内容 `{"expected_party_id": null}`（原样） | passed | None |
| RES-006 | Remote processes | SharePlay / Appium / 看门狗进程在线 | 同上（`PROCESSES` 段，`ps -eo pid,ppid,lstart,args`） | SharePlay `133784/133811/133814`（00:12:28–29）；appium.sh 主脚本 `134280`（00:13:50）；**看门狗子 shell `134341`（00:14:05，子进程 `sleep 30` `341990` @09:45:17）**；node appium `134342`（00:14:05）；adb 子进程 `136198/136235` | passed | None |
| RES-007 | Remote Appium | `/status` HTTP 200 ready | `urllib` GET `http://127.0.0.1:4723/status`（timeout 5s） | `HTTP: 200`；`ready:true`；`version 2.13.1` | passed | None |
| RES-008 | Remote ADB | adb 双设备在线且探活 rc=0 | `adb devices -l` + `get-state` + `shell echo ok`（两设备逐个，均精确 `-s`） | `emulator-5554`（`transport_id:1`，探活 rc=0 30ms）；`goldens-galaxy-note9.tail70818.ts.net:5555`（`transport_id:58`，探活 rc=0 68ms）；恰一条手机 transport 且等于配置值 | passed | None |
| RES-009 | Remote main log | 主日志可读、基线统计 | 流式读 `logs/UShareIPlay.log`（199,547 B） | 2,156 行 / mtime 09:43:15；levels `C23 D803 E1 I1207 NONE119 W3`；TB=0；`adb-watchdog`/`repair start|ok|failed`/`probe failed`/`adb_repair`/`driver.reinit`/`recovery.`/`driver.request_timeout` 全 0 | passed | None |
| RES-010 | Remote events | 当前 run `events.jsonl` 可读、基线统计 | 流式读 `artifacts/20261222-002012-de498bfc/events.jsonl`（12,652,592 B；该目录仅 `events.jsonl`+`status.json`） | 56,905 行，全 `INFO`；`state.ready`=18,900（last 09:45:23，max gap 137.0s，>90=2、>300=0）；`message.dispatch.screen`=24（`sent:true`=24）；`driver.reinit.*`/`recovery.*`/`driver.request_timeout`/`artifact.page_source`=0；仅 `app.start`/`driver.init.start|ok` 各 1 | passed | None |
| RES-011 | Remote state | `status.json` 基线 | 同上（`STATUS_JSON` 段） | `soul_ui_state=InChatReady`；`anchors=["message_content","input_box_entry"]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`timers_running=true`；ts 09:45:23 | passed | None |
| RES-012 | Remote Appium panel | `w1:p1` 基线可见输出无看门狗噪声 | `pane read w1:p1 --source recent-unwrapped --lines 60` + `--source visible` | 仅 Appium 会话请求日志（`getPageSource`/`dumpsys media_session` 等）；`grep -c 'adb-watchdog'`=**0**（`evidence/precheck-appium-pane.txt`） | passed | None |
| RES-013 | Remote script upload | `/tmp` 可写、长脚本 base64 上传可用 | 分块 base64 上传 `run71_accept_snap.py` / `run71_accept_scenario.sh` 后 `sha256sum` | snap：`c79a2f664fb50c0e…` 11,961 B；scenario：`8b401d73244ae2a9…` 4,218 B —— 与本地探针一致 | passed | None |
| RES-014 | Remote chat log | 基础链路日志基线 | 读 `logs/chat.log` 尾部统计 | 255 行 / 18,644 B / mtime 12-22 09:40:05；last `快去看看>>` | passed | None |
| RES-015 | Authorization / safety | 破坏性动作授权与回退路径 | 核对 issue #615 正文、编排者任务书、issue #610 决策 5a | 授权唯一动作 `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（显式 serial，一次）；禁止裸 adb/kill-server/reconnect；回退：看门狗自动修复，若服务不可恢复则通过 `.agent/commands/*.cmd` 投递静默 `/` 命令并记录 | passed | None |

## Baseline Notes（与巡检 09:21 基线对比）
- 巡检 09:21:40 快照后至验收基线 09:45:23（+1,423s）当前 run 持续推进：主日志 1,910→2,156 行；events 54,706→56,905（全 INFO）；`state.ready` 18,178→18,900；`message.dispatch.screen` 22→24 全 true；PID 全部未变（无重启）。
- 新增 1 E + 2 W（均用户/事件驱动，非周期、非看门狗）：
  - `09:25:27 [E]_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` —— 用户入座 10 号触发 `seat_check:10`（09:25:09 取锁）；09:25:28 释放锁，09:25:29 命令成功；上下文见 `evidence/precheck-0925-log-context.txt`。
  - `09:25:39` / `09:25:49 [W]wait_for_element_clickable:114 - close_button_1 … not found within 1.5 seconds` —— 09:25 用户交互（邀请/关闭资料卡）瞬态；随后 `command.result` 09:25:42/51 成功（events）。
- 看门狗稳态零输出保持（主日志相关 marker 全 0；Appium 面板 0 命中）；无 `driver.reinit.*`/`recovery.*`/`driver.request_timeout` 事件。
- 结论：基线健康，可进入 #615 §6.2 授权断链验收；上述基线 W/E 将在验收后复核是否增长及归因。

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无（issue #615、编排者任务书、巡检/修复/健康报告均已就位）

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes (Proceed to Lock Approval — 任务书预先授权)  [ ] No (Blocked)
