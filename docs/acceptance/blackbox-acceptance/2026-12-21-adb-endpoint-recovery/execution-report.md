# Execution Report — run71 ADB 端点恢复真机破坏性验收（#615 §6.1 / §6.2）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run71-adb-endpoint-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/
- source_contract: acceptance-contract.md（v1.0）
- governed_by_contract_version: v1.0

This report is the User-facing acceptance artifact. Before execution, it defines the evidence schema and manual verification paths. After execution, it contains the concrete evidence needed to verify each accepted or failed item.

## Run Summary
- Run status: **completed — PASS**（核心断链项 T1−T0 = 17.06s ≤ 120s；服务侧自动恢复；`emulator-5554` 未受影响；详见 `docs/patrol/run71-accept-report.md`）
- Started at: 2026-12-22 09:41 CST（本地；首份快照 09:45:22 CST）
- Ended at: 2026-12-22 09:57:14 CST
- Timezone: CST（UTC+8；远端 `date` 同为 CST）
- Command/interface: 本地 `git`/`gh` 只读 + 文件写入验收目录；远端仅 `herdr --machine ushare-play-103 pane list|read|run`；远端只读快照脚本 `probes/run71_accept_snap.py`；授权破坏性场景脚本 `probes/run71_accept_scenario.sh`（仅一次 `adb disconnect goldens-gals…`，精确 serial）；只读明细探针 `probes/run71_accept_detail.py`、`probes/run71_accept_defer.py`
- Environment/account scope: 本机 macOS（darwin）；worktree `run71-fix` @ `8f8d442`（基于 `99e3e1f`）；远端 `ushare-play-103`（`/home/tony/github.com/forchain/UShareIPlay` main @ `99e3e1f`，logs `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261222-002012-de498bfc/`）
- Safety limits: 唯一破坏性动作 = `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（显式 serial，执行 1 次，未重试/未调参）；未裸 `adb disconnect`/`kill-server`/`reconnect`；未触碰 emulator（仅只读探活）；未重启/停止服务；未 git pull/checkout/stash/clean；未改远端源码/配置/遗留物；未合并/未部署；未提交/未 push 本地代码
- Isolation mode: **降级黑盒**（`Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.` 任务书禁止启动子 agent；自写独立只读探针 + 授权动作，不依赖修复自述）
- Agent allocation and closure: 无子 agent / helper worker（按任务书禁止）；仅本验收 worker 完成

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-BUILD | TEST-001 | #616 已合并部署 `99e3e1f`；#617 docs-only | passed | §AC-BUILD |
| AC-T61-CONFIG | TEST-002 | §6.1 生效端点 = 期望无线端点 | passed | §AC-T61 |
| AC-T61-ADB | TEST-003 | §6.1 adb 恰一条手机 transport + emulator 在位 | passed | §AC-T61 |
| AC-T61-GIT | TEST-004 | §6.1 旧 ` M appium.sh` 消失；遗留物原样 | passed | §AC-T61 |
| AC-T61-RUNTIME | TEST-005 | 运行 `99e3e1f` appium.sh + 看门狗进程 + Appium ready | passed | §AC-T61 |
| AC-T62-PRE | TEST-006 | 断链前基线完整、无恢复/看门狗 marker | passed | §AC-T62-PRE |
| AC-T62-TRANSPORT | TEST-007 | **核心**：T0 断链 → 看门狗 ≤120s 修复；T1−T0=17.06s | **passed** | §AC-T62-TRANSPORT |
| AC-T62-EMU | TEST-008 | 全过程 emulator 在位且探活 rc=0 | passed | §AC-T62-EMU |
| AC-T62-SERVICE | TEST-009 | **核心**：`driver.reinit.ok` T2=09:47:01；状态回 InChatReady+双锚点+unlocked | **passed** | §AC-T62-SERVICE |
| AC-T62-POST | TEST-010 | 恢复后多次快照（≥1min、≥5min）推进、无新异常 | passed | §AC-T62-POST |
| AC-SMOKE | TEST-011 | 基础功能健康（Appium/adb/聊天/播放/命令/锁） | passed | §AC-SMOKE |
| AC-DEFER | TEST-012 | 遗留 DEFER 复核 | deferred（未触发项不判已修复） | §AC-DEFER |
| AC-DELIVER | TEST-013 | 制品/报告齐全、零代码改动、未提交/未合并/未部署 | passed | §AC-DELIVER |
| AC-VERDICT | TEST-014 | 判定与 GO/NO-GO | passed → **PASS / GO** | `docs/patrol/run71-accept-report.md` |

## Evidence Sections

### AC-BUILD / TEST-001
- Purpose: 确认被验对象与范围内变更。
- Result: passed。
- Execution timestamp: 2026-12-22 09:42 CST。
- External system/location: 本地 worktree + GitHub。
- Manual verification path: `git -C <worktree> log --oneline -3; git diff --stat 99e3e1f..HEAD; gh pr view 617/616 --repo forchain/UShareIPlay --json …; gh issue view 615`。
- Identifiers: HEAD `8f8d442dd61e9781306484707a6a48e5852c5e26`（`run71-fix`）；`99e3e1f` 为 HEAD 祖先；`docs/patrol/run71-fix-report.md`（+172）与 `openspec/.../tasks.md`（21+/21−）为 99e3e1f..HEAD 全部 diff。
- Observed fields: PR #617 OPEN/MERGEABLE，files 2 个 docs 文件（+193/−21，无 src/tests/appium.sh）；PR #616 MERGED → mergeCommit `99e3e1f3d9248917cdfbff43659af874b3af82ad`（mergedAt 2026-12-21T16:12:11Z = 00:12:11 CST）；issue #615 OPEN；open issue #610/#615。
- Expected fields: #617 docs-only，行为来自 #616 已合并部署的 `99e3e1f`。
- Pass/fail basis: 观测与预期一致。
- Residual risk: 无（#617 尚待合并，属下游节点）。

### AC-T61-CONFIG / AC-T61-ADB / AC-T61-GIT / AC-T61-RUNTIME（TEST-002..005）
- Purpose: 独立复核 #615 §6.1 远端落位（只读）。
- Result: passed（全部已证实）。
- Execution timestamp: 远端 `2026-12-22 09:45:22–23 CST`（快照 `TS_START/TS_END`）；09:40–09:44 面板/文件只读复核。
- External system/location: `tony@192.168.8.103` = herdr `ushare-play-103`；`/home/tony/github.com/forchain/UShareIPlay`。
- Manual verification path: 远端快照脚本 `/tmp/run71_accept_snap.py`（sha16 `c79a2f664fb50c0e…`，11,961B）→ `evidence/precheck-snapshot.txt`；面板 `pane list` → `evidence/precheck-pane-list.txt`。
- Identifiers / observed:
  - HEAD `99e3e1f3d9248917cdfbff43659af874b3af82ad` / branch `main` / `git tag --points-at HEAD` 空 / `origin/main` 同 SHA；
  - `git status --short` 仅 `?? 200`、`?? 260`、`?? 300`（**无 ` M appium.sh`**）；
  - `config.local.yaml:41-43`：`device:` → `#name: "10.147.18.245:5555"`（注释）→ `name: "goldens-galaxy-note9.tail70818.ts.net:5555"`；深合并 `EFFECTIVE_DEVICE_NAME` 同值；
  - `config.yaml:726-745` reconnect：`enabled: true`、`interval_seconds: 30`、`probe_timeout_seconds: 15`、`connect_timeout_seconds: 15`、`verify_timeout_seconds: 30`、`failure_threshold: 2`；
  - `appium.sh` sha256 前 16 位 `7def062c5811fcd8`；
  - `config.local.yaml` 2,312 B mtime 12-21 23:57:30；`room_state.json` 27 B sha16 `71a68c27510a17cc` 内容 `{"expected_party_id": null}`；
  - `adb devices -l`：`emulator-5554`（`transport_id:1`）+ `goldens-galaxy-note9.tail70818.ts.net:5555 device … transport_id:58` → 恰一条手机 transport 且等于配置值；两设备 `get-state=device`、`shell echo ok` rc=0（30ms / 68ms）；
  - 进程：`133784/133811/133814`（SharePlay，00:12:28–29）；appium.sh 主 `134280`（00:13:50）、看门狗子 shell `134341`（00:14:05，子进程 `sleep 30` `341990`@09:45:17）、node `134342`（00:14:05）；
  - Appium `/status` HTTP 200 `ready:true` v2.13.1。
- Expected fields: 上述全部与 #615 §6.1 要求及巡检基线一致。
- Pass/fail basis: 4 项全部已证实；无异常。
- Residual risk: 无。

### AC-T62-PRE / TEST-006
- Purpose: 断链前基线（供 T1/T2 对比）。
- Result: passed。Execution timestamp: 远端 09:45:22–23 CST。
- Evidence: `evidence/precheck-snapshot.txt`、`evidence/precheck-appium-pane.txt`、`evidence/precheck-0925-log-context.txt`。
- Observed:
  - 主日志 2,156 行 / 199,547 B / mtime 09:43:15；levels `C23 D803 E1 I1207 NONE119 W3`；TB=0；`adb-watchdog/repair start|ok|failed/probe failed/adb_repair/driver.reinit/recovery./driver.request_timeout` 全 0；`No occupant for seat`=1（08:29:19 W）；`Playback started`=9；
  - 基线 09:25 新增 1 E + 2 W（用户/事件驱动）：`09:25:27 [E]_handle_occupied_seat:1306 Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`（`seat_check:10` 09:25:09 取锁 → 09:25:28 释放；09:25:29 命令成功）；`09:25:39/49 [W]wait_for_element_clickable:114 close_button_1 … 1.5s`（邀请/关闭资料卡瞬态；09:25:42/51 command.result 成功）——非周期、非看门狗；详见 `precheck-0925-log-context.txt`；
  - events 当前 run `20261222-002012-de498bfc` 56,905 行 / 12,652,592 B，全 INFO；`state.ready`=18,900（max gap 137.0s，>90=2、>300=0）；`message.dispatch.screen`=24 全 `sent:true`；`command.result`=26；`driver.*`/`recovery.*`=0；`artifact.page_source`=0；
  - `status.json`：`InChatReady` + `["message_content","input_box_entry"]` + `ui_lock=unlocked` + `queue_size=0` + `party_id FM15321640`×2 + `timers_running=true`；
  - Appium 面板 `w1:p1`（09:44:42 读取 60 行 + visible）：仅 Appium 会话日志，`adb-watchdog` 命中 **0**。
- Pass/fail basis: 基线完整且健康。

### AC-T62-TRANSPORT / TEST-007（核心）
- Purpose: 证明 #615 §6.2 看门狗在真机上对授权断链 ≤120s 自动修复传输。
- Result: **passed（已证实）**。
- Execution timestamp: T0 = 远端 **09:46:32.334 CST**（EPOCH `1797903992.337`）；T1 = **09:46:49.399 CST**（EPOCH `1797904009.397`）；**T1−T0 = 17.06s**。
- External system/location: 远端 `w1:pA`（注入前 09:46:31 `pane list` 复核：`terminal_title=tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库根）；`adb` 端点 `goldens-galaxy-note9.tail70818.ts.net:5555`。
- Manual verification path: 远端 `/tmp/run71_accept_scenario.out`（脚本 `run71_accept_scenario.sh` sha16 `8b401d73244ae2a9…`，4,218 B，base64 上传校验一致）→ `evidence/t0-disconnect-scenario.txt`；Appium 面板只读 → `evidence/appium-pane-watchdog.txt`（及 `evidence/appium-pane-after-raw.txt`）。
- Observed:
  1. 脚本前置校验：`CONFIG_LOCAL_LINE43=  name: "goldens-galaxy-note9.tail70818.ts.net:5555"`；`PRE_PHONE_TRANSPORT_COUNT=1`；断链前 `adb devices -l` 含 emulator + 手机（transport_id 58）；emulator 预探活 rc=0 out=ok 165ms；
  2. `T0=2026-12-22 09:46:32.334 CST` → `DISCONNECT_DONE rc=0 out=disconnected goldens-galaxy-note9.tail70818.ts.net:5555 at=2026-12-22 09:46:32.371`（仅此一次显式 serial 的 disconnect）；
  3. 断链后立即 `adb devices -l` 仅 `emulator-5554`（手机 transport 消失）；09:46:32.411 `PHONE_STATE_CHANGE state=absent`；
  4. 看门狗 stdout（Appium 面板 `w1:p1` 读取，09:46:58 CST，scrollback 594 行中第 483–484 行）：
     - `[adb-watchdog] repair start: endpoint=goldens-galaxy-note9.tail70818.ts.net:5555 state=missing`
     - `[adb-watchdog] repair ok: endpoint=goldens-galaxy-note9.tail70818.ts.net:5555 elapsed=0s`
     - 上下文：断链前后 Appium 收到 `DELETE /session/57135723-… 404`，09:46:52.312 新 `POST /session`（deviceName 同一端点）；面板稳态此前 0 条 `[adb-watchdog]`；
  5. 09:46:49.275 轮询检测到 `PHONE_STATE_CHANGE i=17 state=device`；`T1=2026-12-22 09:46:49.399 CST`，`DELTA_S=17.06`，`GET_STATE=device`，`PROBE_OUT=ok PROBE_RC=0`；
  6. 断链后 `adb devices -l` 恢复两条 transport：`emulator-5554`（transport_id:1）+ `goldens-galaxy-note9.tail70818.ts.net:5555 device … transport_id:60`；`FINAL_PROBE` 两设备 rc=0（emulator 69ms / phone 73ms）；
  7. 无裸 `adb disconnect` / `kill-server` / `start-server` / `reconnect` 被任何本轮命令调用（场景脚本仅 `adb disconnect "$SERIAL"` 与只读 `devices/get-state/shell echo ok`）。
- Expected fields: 手机 transport 恢复且等于配置 serial；探活 rc=0；看门狗 stdout 出现 `repair start` + `repair ok`；T1−T0 ≤120s；恢复后恰一条手机 transport。
- Pass/fail basis: **17.06s ≤ 120s**（余量 102.94s）；所有可观测证据成立。
- Residual risk: 本次为一次真实断链样本；若网络路径同时失效（Tailscale 不可达），`adb connect` 15s 超时 + verify 30s 预算下仍可能更长；本轮未验证该类复合故障。

### AC-T62-EMU / TEST-008
- Purpose: 证明 `emulator-5554` 全程未受影响。
- Result: passed（已证实）。
- Execution timestamp: 09:46:32.330–09:46:49.590 CST（场景全程）。
- Evidence: `evidence/t0-disconnect-scenario.txt`。
- Observed: `EMU_PRE_PROBE rc=0 out=ok ms=165`；`emu_missing_count=0`（每轮 16 轮检查）；`emu_probes=4`、`emu_probe_fail=0`；`FINAL_PROBE[emulator-5554] rc=0 out=ok ms=69`；`adb devices -l` 全程含 `emulator-5554 … transport_id:1`；断链前后 `transport_id` 仍为 1（未重建）；看门狗 stdout 仅 `endpoint=goldens-galaxy-note9.tail70818.ts.net:5555`，无 emulator。
- Expected fields: 在位、探活 rc=0、无误伤。
- Pass/fail basis: 全部成立。

### AC-T62-SERVICE / TEST-009（核心）
- Purpose: 证明传输层修复后会话层自动恢复（T2），无需人工/机器人命令。
- Result: **passed（已证实）**。
- Execution timestamp: 事件时间（CST）：09:46:33 → 09:47:01（`driver.reinit.ok`）→ 09:47:02（`state.ready` 恢复）。
- Evidence: `evidence/post-snap1-recovery.txt`（快照 09:47:11–12）、`evidence/recovery-detail.txt`（09:47:59 明细探针）、`evidence/defer-markers-snap2.txt`（主日志错误上下文）。
- Manual verification path: `artifacts/20261222-002012-de498bfc/events.jsonl` 过滤 09:45:30–09:49:30；`logs/UShareIPlay.log` 09:46:30–09:47:12；`status.json`。
- Observed timeline:
  - 09:46:33 `driver.reinit.start` INFO（`trigger_method=get_page_source`, `op=read`）→ 09:46:35 `driver.reinit.error` ERROR（duration_ms 2336）+ `recovery.failed` ERROR（blocked_s 0.015）；09:46:35 `driver.reinit.start` WARNING（attempt 2）
  - 09:46:37 / 09:46:41 / 09:46:46 再 3 次 `driver.reinit.error` + `recovery.failed`（duration_ms 2184 / 3103 / 4139；均报 `Unable to find an active device or emulator with OS 10` / `A session is either terminated or not started`）与 09:46:38/42/47 `driver.reinit.start` WARNING
  - 09:47:01 `driver.reinit.ok` INFO（`duration_ms: 14103`）+ `recovery.reinitialized` INFO（`retry:true`, `method:get_page_source`, `elapsed_s:14.109`）+ `recovery.retry` INFO
  - 主日志：4 条 `[E]_init_driver:492 - 初始化 Appium Remote Driver 失败`（09:46:35/37/41/46，含 `[Appium 会话诊断]` 块，属断链期预期失败）；09:47:01 `[I]_on_driver_reinit:527 - Driver reinitialized and propagated to subscribers`；09:47:04 恢复后播放继续（跳旧歌/发送正在播放）
  - `state.ready`：断链前最后一条 09:46:32 → 恢复后第一条 09:47:02（**gap 30.00s**，完全覆盖 T0→T1 的 17s 断链 + reinit 11.6s）；09:47:11 快照 `state.ready` 18,949（基线 18,900 → +49）；无 >90s 新 gap（max 137.0s 仍为 09:25 前旧工作窗）
  - `status.json`（09:47:11）：`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`
  - 无人工动作、无 `/` 机器人命令投递（本轮未写 `.agent/commands`）；服务/Appium/看门狗 PID 未变（SharePlay `133784/133811/133814`；appium `134280/134341/134342`）；仅 Appium 会话子进程按重初始化重建（`343196/343223/343368` @09:46:52+，属正常 reinit）。
- T2 定义与计算：T2 = 首个成功恢复 marker `driver.reinit.ok` @ **09:47:01 CST** → **T2−T0 ≈ 28.7s**（09:46:32.334→09:47:01）、**T2−T1 ≈ 11.6s**（09:46:49.399→09:47:01）；辅助口径：`state.ready` 恢复 @09:47:02 → T2'−T0 ≈ 29.7s、T2'−T1 ≈ 12.6s。
- Expected fields: 出现 `driver.reinit.ok`/`recovery.reinitialized`；`state.ready` 恢复；`status.json` 回到指定状态。
- Pass/fail basis: 全部成立；断链窗口 4 次 `recovery.failed`/`driver.reinit.error` 属于断链期间**预期**失败，非缺陷；恢复后无新增失败。
- Residual risk: 本次恢复耗时由 `recovery_delay`+会话重建决定（11.6s）；若设备/网络恢复更慢，会话侧重试退避（attempt_index 线性）会拉长 T2；本轮未触发。

### AC-T62-POST / TEST-010
- Purpose: 恢复后持续健康验证。
- Result: passed。
- Execution timestamps (remote CST): snap1 **09:47:11–12**；snap2 **09:48:17–18**（+66s ≥1min）；snap3 **09:57:12–14**（距 snap1 **10m01s** ≥5min）。
- Evidence: `evidence/post-snap1-recovery.txt`、`evidence/post-snap2-plus1m.txt`、`evidence/post-snap3-plus5min.txt`。
- Observed:
  - snap1→snap2：主日志 2,223 行不变（mtime 09:47:04，无新事件触发日志）；events 57,068→57,185（**+117 全 INFO**）；`state.ready` 18,949→18,988（+39）；无新增 ERROR/WARNING；`driver.reinit.*`/`recovery.*` 计数不变（ok=1、error=4、failed=4）；status.json 持续 `InChatReady`+双锚点+unlocked；adb 双设备探活 rc=0；Appium 200；无新 `Application stopped`。
  - snap1→snap3：主日志 2,223→2,280 行（+57，E=5/W=3 不变，TB=0）；events 57,068→58,044（+976，全为 INFO 推进，非 INFO 仍仅断链期 8 ERROR+4 WARNING）；`state.ready` 18,949→19,274（+325）；`message.dispatch.screen` 24/24→25/25 `sent:true`；status 持续 `InChatReady`+双锚点+`ui_lock=unlocked`+`queue_size=0`；adb 双设备 `device`、探活 rc=0；Appium HTTP 200 `ready:true`；无新增恢复失败。
- Pass/fail basis: 日志/events 持续推进、恢复后无新 E/TB、无新的恢复失败事件。
- Residual risk: 观察窗口内 10:00 Timer 尚未触发（在 09:5x 结束），未在恢复后覆盖整点 Timer；09:00 Timer 与 09:47:04 播放恢复链正常。

### AC-SMOKE / TEST-011
- Purpose: 基础功能冒烟（服务/Appium/adb/状态/链路/锁/命令）。
- Result: passed。
- Evidence: 上述快照 + `evidence/precheck-0925-log-context.txt` + `evidence/recovery-detail.txt`。
- Observed（验收窗口 09:45–09:5x CST）：
  - 进程连续：SharePlay `133784/133811/133814` 与 Appium `134280/134341/134342` 自 12-22 00:12/00:13 起未变；`Application stopped`=0；看门狗 `134341` 持续 `sleep 30` 循环（快照 `sleep 30` PID 341990/343059/…）；
  - Appium `/status` 全程 HTTP 200 `ready:true` v2.13.1；adb 双设备 `device` 且探活 rc=0（10–79ms）；
  - `status.json` 恢复后持续 `InChatReady` + 双锚点 + `ui_lock=unlocked` + `queue_size=0` + `party_id` 一致 + `timers_running=true`；
  - events 全窗口：`state.ready` 18,900→19,274；`message.dispatch.screen` 25/25 `sent:true`；`suppressed` 52；`command.received/dispatch/result` 26/26/26（17 成功 / 9 业务拒绝，全部为测试前历史，无断链窗口命令）；`queue.drain` 20/20；`artifact.page_source`=0；
  - 主日志锁：`ui_lock` 分析窗平衡（基线 74/74? → 见报告；`chat_backfill` 15/15；无未释放锁告警）；`toggle_paused`/`paused by !stop`/`TogglePaused`=0；
  - 播放链路：`Playback started`=9（均 01:00–09:00 整点 Timer + 09:47:04 恢复后；`Playback failed`=0、`failed on first attempt`=0）；09:47:04 恢复后 `send_playing_message` 继续；
  - 命令链路：断链窗口 09:46:32–09:47:01 无命令到达；恢复后命令计数保持 26（验收期间未触发新命令）；
  - chat.log 255 行 / 18,644 B（mtime 09:40:05；窗口内无新聊天消息）。
- Pass/fail basis: 全部基础链路未受影响；唯一新增异常为授权断链期预期 E/WARNING（4 次 reinit 失败 + 4 次主日志 E）与断链前 09:25 用户驱动 E/W（已归因）。
- Residual risk: 10:00 整点 Timer 在观察窗之后；未验证。

### AC-DEFER / TEST-012
- 见 `docs/patrol/run71-accept-report.md` §遗留 DEFER 与 `evidence/defer-markers-snap2.txt`、`evidence/defer-markers-snap3.txt`。摘要：
  - `AC-LIVE`：`Cannot seat`=0、`cannot find input box entry`=0、`sent:false`=0、`message.dispatch.screen` 24/24 true、无 57 字符样本 → **未触发 / 未验证（DEFER）**；
  - `AC-CONTENTION`：本轮快照只读当前 run 目录（events.jsonl，12.65–12.92 MB ×4 流式）+ 主日志（~200–211 KB ×4）+ chat 尾部；无 artifacts 全量 glob/内容扫描、无历史全量 grep；snap3 脚本耗时 **1.28s**、maxrss **26,456 KB**（实测）；远端低负载窗口 09:45–09:57；→ **按纪律执行已证实；因果未证实（DEFER）**；
  - `AC-PROD`：部署后 `00:20:20→09:57:12` 连续健康，期间本节点授权断链引发 30s `state.ready` gap 与 4 次预期 reinit 失败后自动恢复（T1 17.06s / T2 28.7s）；无重启 → **已证实（含破坏性验收）；恢复后连续段 19,274**；
  - `AC-P1-PROD`（run69 P1 stale 重试）：当前构建新 marker 全 0（`退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0、`Error accompanying user`=0）→ **未触发 / 未验证（DEFER）**；该缺陷难复现，修复路径未被真机演练；
  - `AC-P2-PROD`（run69 P2 `/radio radar`）：`radar_timeout_page_source.xml`=0、`radio_radar_timeout`=0、`Radar page did not become ready`=0、`Playback failed`=0；15:00 未到（当前 09:5x）→ **未触发 / 未验证（DEFER）**；
  - `D4 / M1 / W2`：**区分两类样本** ① 传输层：本轮制造真实 `adb` 断链一次（T0 09:46:32 → 看门狗 T1 17.06s 修复；`[adb-watchdog] repair start/ok`）；② 会话层：`driver.request_timeout`=0（本轮无）；`driver.reinit.error`=4 + `recovery.failed`=4 + `driver.reinit.ok`=1 + `recovery.reinitialized`=1（均为断链期预期与恢复）；旧构建 12-21 22:31–22:41 的 `driver.request_timeout`×31 为历史会话层样本，未与本轮混合；
  - `M2/M3/W1`：`NoneType`/`does not support item assignment`/`Error updating playback info cache`=0；`[Appium 会话诊断]`=4（本轮断链期预期）；`HTTPConnectionPool`/`Read timed out`=0 → **未触发/未验证（DEFER）**；
  - `P2-A~F`、`O1~O8`、run70 三个观察项：markers `avatar_card`=0、`Seat identity conflict`=0、`react_to_page:658/652/584`=0、`expand_rescan_and_collapse`=8（仅 09:24 INFO）、`Cannot seat`/`failed on first attempt`/`HTTPConnectionPool`/`Read timed out`=0；均 **未触发 / 未验证（DEFER）**；基线 09:25 新增 1 E + 2 W 为用户/事件驱动（Oreo 入座 10 号 + 赠送/邀请流程），非周期性、非当前构建缺陷；`react_to_page` 2 行（06:51）为正常日志（W=0）。
- Result: 复核完成；未触发项维持 DEFER，不判「已修复」。

### AC-DELIVER / AC-VERDICT（TEST-013/014）
- Result: passed（见 `docs/patrol/run71-adb-recovery-report.md`、`docs/patrol/run71-accept-report.md`、`evidence/local-status.txt`）。
- 未改产品代码/测试/配置；未 `git add`/`commit`/`push`；未合并/部署；仅新增本验收目录与两份报告。

## Exception Evidence
| Time (CST) | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 12-22 09:25:27 | 基线（TEST-006） | `[E]_handle_occupied_seat:1306 Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`；09:25:39/49 `close_button_1` 1.5s W×2 | 事件驱动（用户入座/邀请），非周期、非看门狗；已自愈（09:25:29/42/51 command.result 成功） | 无（记录为基线，非本轮引入） | 自愈 | 已归因（不是 FAIL） |
| 09:46:35 / 37 / 41 / 46 | TEST-007/009 | 断链期间 4 次 `driver.reinit.error` + `recovery.failed`；主日志 4 条 `_init_driver:492` E；Appium 会话诊断块 | **授权断链期预期失败**（transport 缺失导致新会话失败） | 看门狗 09:46:49 修复传输（T1 17.06s）；服务 09:47:01 reinit 成功（T2 28.7s） | 第 5 次 reinit 成功 | 已恢复（PASS） |
| 09:46:35/38/42/47 | TEST-009 | 4 条 `driver.reinit.start` WARNING（attempt_index ≥2 的退避日志） | 设计内（driver_lifecycle 重试退避告警），断链期预期 | 同上 | 恢复后无新增 | 已归因（不是 FAIL） |

## Chronology
| Time (CST) | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 09:41–09:42 | 验收 worker | 本地构建/PR 只读复核 | TEST-001 | PR #617 docs-only、#616→99e3e1f | `evidence/local-build-pr.txt` |
| 09:44:42 | 验收 worker | 远端只读面板/基线（Appium 面板 60 行+visible） | TEST-006 | 无 `adb-watchdog` | `evidence/precheck-appium-pane.txt` |
| 09:45:22–23 | 验收 worker | 基线快照（只读） | TEST-002..006 | 全部健康、markers=0 | `evidence/precheck-snapshot.txt` |
| 09:46:31 | 验收 worker | `pane list` 复核 w1:pA + 启动 `run71_accept_scenario.sh` 后台 | TEST-007 | pid 342607 | `evidence/t0-disconnect-scenario.txt` |
| **09:46:32.334** | 验收 worker | **T0** `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（显式 serial） | TEST-007 | rc=0；手机 transport 消失；emulator 仍在 | 同上 |
| 09:46:33–09:46:47 | 服务 | 会话层 reinit 重试失败（断链期预期） | TEST-009 | 4×error/failed + 4×warning | `evidence/post-snap1-recovery.txt`、`evidence/recovery-detail.txt` |
| ~09:46:32–49 | 看门狗 `134341` | `repair start` → `adb disconnect/connect` → `repair ok elapsed=0s` | TEST-007 | 看门狗 stdout 2 行 | `evidence/appium-pane-watchdog.txt` |
| **09:46:49.399** | 验收 worker/电脑 | **T1**：手机 transport 恢复 `device`，探活 rc=0 | TEST-007 | **T1−T0=17.06s ≤120s**；transport_id 58→60 | `evidence/t0-disconnect-scenario.txt` |
| 09:47:01 | 服务 | `driver.reinit.ok`（duration 14,103ms）+ `recovery.reinitialized` + `recovery.retry`；`_on_driver_reinit` | TEST-009 | **T2−T0≈28.7s / T2−T1≈11.6s** | `evidence/post-snap1-recovery.txt` |
| 09:47:02 | 服务 | `state.ready` 恢复（gap 30.00s 结束） | TEST-009 | 状态收敛 | `evidence/recovery-detail.txt` |
| 09:47:11–12 | 验收 worker | 快照 1（恢复后） | TEST-009 | 健康；status `InChatReady`+双锚点+unlocked | `evidence/post-snap1-recovery.txt` |
| 09:47:59 | 验收 worker | 明细探针（09:45:30–09:49:30） | TEST-009 | T2/gap 精确值 | `evidence/recovery-detail.txt` |
| 09:48:17–18 | 验收 worker | 快照 2（+66s ≥1min） | TEST-010 | events +117 全 INFO；无新 E/W | `evidence/post-snap2-plus1m.txt` |
| 09:57:12–14 | 验收 worker | 快照 3（距 snap1 +10m01s） | TEST-010 | events/state.ready 持续推进；无新增 E/TB/recovery.failed；双设备/Appium/status 健康 | `evidence/post-snap3-plus5min.txt` |

## Final Decision
- Accepted: PASS（所有必过 gate 通过；核心 T1−T0=17.06s ≤120s、服务自动恢复、emulator 未受影响）
- Failed: none
- Blocked/reopened: none
- Skipped force majeure: none
- Open development demands: 无（本轮无代码缺陷证据；遗留 DEFER 维持）
- Residual risk: ① 15:00 `keyword_15` 雷达 Timer 与 10:00 整点 Timer 未在窗口内（未验证）；② 复合网络故障（Tailscale 同时失效）下看门狗恢复时长未验证；③ 遗留 DEFER 项无真机样本，不宣称已修复。
- User follow-up required: 无（对合并/部署建议见 `docs/patrol/run71-accept-report.md`：**GO**）
