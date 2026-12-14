# Execution Report — run33 恢复后黑盒冒烟

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run33-blackbox-acceptance-recovery-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run33-recovery-smoke/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-14 10:22 CST

## Run Summary
- Run status: **PASS**
- Started at: 2026-12-14 10:22 CST
- Ended at: 2026-12-14 10:27 CST
- Timezone: CST (UTC+08:00)
- System under test: 远端 `tony@192.168.8.103`（`ubuntu-24`）上的 UShareIPlay 服务，HEAD `1634fc73136cf06d6547871451d7aaa12dbd419d`（#585），进程组 `10:09:50/51` 起、Appium `10:08:17` 起。
- Command/interface: 远端仅 `herdr --machine ushare-play-103 pane run/read`（`w1:p9` 取数，`w1:p1`/`w1:pB` 只读确认）；探针 `probes/acc_snap.sh` + `probes/acc_analyze.py`。
- Safety limits: 未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端文件、未重启/kill、未注入命令、未提交/推送/关 issue。
- Isolation mode: **单 worker degraded isolation**（dispatch 禁止子代理；Development Agent 本轮不存在）。
- Agent allocation and closure: 无子代理；本 worker 完成后关闭。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC1 | TEST-01 | Appium 健康 | passed | §AC1 |
| AC2 | TEST-02 | 设备链路 | passed | §AC2 |
| AC3 | TEST-03 | 进程组稳定、未二次重启 | passed | §AC3 |
| AC4 | TEST-04 | 日志健康 | passed | §AC4 |
| AC5 | TEST-05 | 功能性存活 | passed | §AC5 |
| AC6 | TEST-06 | #585 语义在运行树 | passed | §AC6 |
| AC7 | TEST-07 | 落盘链路 | passed | §AC7 |
| AC-PROD | TEST-08 | 生产拒绝窗口 | deferred（未命中，不计 FAIL） | §AC-PROD |
| AC-OBS | TEST-09 | 恢复动作可观测性 | observation（独立结论，不计功能裁决） | §AC-OBS |

## Evidence Sections

### AC1 / TEST-01 — Appium 健康
- Purpose: 确认恢复后的 Appium 能接受连接且版本与基线一致。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:23:50 CST（A）/ 10:25:47 CST（B）
- External system/location: `http://127.0.0.1:4723/status`（远端本机）
- Observed:
  ```text
  APPC=200
  {"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
  PORT4723: LISTEN 0 511 0.0.0.0:4723 0.0.0.0:*
  ```
- Expected: HTTP 200、`value.ready == true`、`build.version == 2.13.1`。
- Pass/fail basis: A/B 两次完全一致，端口处于 LISTEN。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`APPC`、`APPIUM_BODY`）、`evidence/appium-status-A.json` / `appium-status-B.json`。
- Residual risk: 无。

### AC2 / TEST-02 — 设备链路
- Purpose: 确认两台设备仍在线且可执行 adb shell。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:23:50 CST / 10:25:47 CST
- Observed:
  ```text
  adb devices:
  emulator-5554   device
  goldens-galaxy-note9.tail70818.ts.net:5555      device
  SERIAL=emulator-5554 RC=0 REL=13
  SERIAL=goldens-galaxy-note9.tail70818.ts.net:5555 RC=0 REL=10
  ```
- Expected: 两台均 `device`；两次 `getprop` `rc=0` 且返回版本号。
- Pass/fail basis: 两台设备 online、两次探针均 `RC=0`，版本 `13`/`10` 与巡检基线一致。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`ADB_*` 段）。
- Residual risk: Note9 走 Tailscale；本次探针成功，但链路抖动仍是外部风险（见巡检 P2）。

### AC3 / TEST-03 — 服务进程组存活且未二次重启
- Purpose: 证明没有崩溃-重启循环，不只是“某一刻进程在”。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:23:50 CST（A）→ 10:25:47 CST（B），间隔 **117s**（≥60s）
- Observed:
  ```text
  A: 1708031 Mon Dec 14 10:09:50 2026  13:58  bash ./run.sh
     1708051 Mon Dec 14 10:09:51 2026  13:58  uv run ushareiplay
     1708055 Mon Dec 14 10:09:51 2026  13:58  .../bin/ushareiplay
  B: 1708031 Mon Dec 14 10:09:50 2026  15:56  bash ./run.sh
     1708051 Mon Dec 14 10:09:51 2026  15:55  uv run ushareiplay
     1708055 Mon Dec 14 10:09:51 2026  15:55  .../bin/ushareiplay
  Appium: 1707058/1707061 10:08:17，etime 15:32 → 17:29
  ```
- Expected: 三件套均在，两次采样 PID 与启动时刻一致，且 `etime` 随采样间隔推进。
- Pass/fail basis: **PID 与 `lstart` 两次完全相同；`etime` 从 `13:58/15:32` 推进到 `15:56/17:29`，增量 ≈ 采样间隔 117s**。`etime` 本身按设计单调增长，不可能“数值一致”；判定采用等价且更强的口径：PID+启动时刻不变且 `etime` 连续增长 = 同一进程持续运行，无崩溃-重启。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`PROCS_*`、`APPIUM_PROC_*`）。
- Residual risk: 无。

### AC4 / TEST-04 — 日志健康
- Purpose: 确认日志在本轮活跃且恢复段无错误。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:23:50 CST / 10:25:47 CST
- Observed:
  ```text
  A: mtime=2026-12-14 10:21:31 size=11381 LOG_AGE_SEC=139
     RECOVERY(cut=12-14 10:10:04) n=132 D=27 I=105 W=0 E=0 C=0 TB=0
  B: mtime=2026-12-14 10:24:20 size=11494 LOG_AGE_SEC=87
     RECOVERY(cut=12-14 10:10:04) n=133 D=27 I=106 W=0 E=0 C=0 TB=0
  PAT APPLICATION_STOPPED_OR_PAUSED count=0（A/B）
  ```
- Expected: mtime 距采样 <300s；恢复段 `W=0 E=0 Traceback=0`；`Application stopped|paused` = 0。
- Pass/fail basis: 年龄 139s/87s 均 <300s；恢复段两次均 `W=0 E=0 TB=0`；停止/暂停签名 0。
- Literal grep 复核（当前文件，10:27 CST）: `PAUSED_STOPPED=0 TB=0 E=0 W=0`。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`LOGSTAT`、`=== ANALYSIS ===`）、`evidence/ac4-literal-grep.txt`。
- Residual risk: 无。

### AC5 / TEST-05 — 功能性存活（不只是进程活着）
- Purpose: 证明恢复后真实业务动作在跑，而不是只有启动日志。
- Result: **passed**
- Execution timestamp: 恢复后 `10:10:04` – `10:24:20` CST
- Observed（恢复段真实业务动作，≥2 类）:
  ```text
  [命令通道]  10:11:21 [I]execute_command_messages:439 - 1/1 commands processed
  [播放播报]  10:14:14 / 10:18:11 / 10:21:31 / 10:24:20 [I]send_playing_message:123 - Hidden "<曲目>"
  [座位/房间] 10:10:06 _request_full_scan:641 - Focus divergence detected ... Triggering active expansion rescan
              10:10:48 expand_rescan_and_collapse:761 - [FocusSeatObservation] 专注麦位状态变更 ...
              10:11:04 update_online_users:243/244 - Updated online users list: 5 users / Joyer, Macaron, Outlier, 蛋蛋, 𝐎𝐫𝐞𝐨.！🍪
  [座位命令]  10:11:05 / 10:11:21 Silent command suppressed screen message: seat ... / Failed to apply for seat ...
  ```
- Expected: ≥2 类真实业务动作成功；仅 `logger 设置完成` / `Timer manager started` 不算。
- Pass/fail basis: 命中 **命令通道处理、播放状态播报、座位/房间重扫与在线用户同步** 三类以上真实动作，非启动标记。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`PAT EXECUTE_COMMAND_MESSAGES`、`PAT SEND_PLAYING_MESSAGE`、`PAT SEAT_OR_ROOM_FLOW`、`PAT SILENT_SUPPRESS`）。
- Residual risk: 窗口内无新曲目起播命令，故 `Playback started` = 0；但播放状态播报与命令处理已足以证明功能存活（见 §未覆盖/未验证）。

### AC6 / TEST-06 — #585 修复语义仍在运行树
- Purpose: 确认远端跑的就是含 #585 修复的构建，而非旧构建。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:23:50 CST / 10:25:47 CST
- Observed:
  ```text
  src/ushareiplay/modules/playback/domain.py:202:  return {"error": self.error, "rejected": True}
  src/ushareiplay/modules/command/use_cases.py:261:  and not result.get("rejected")
  HEAD=1634fc73136cf06d6547871451d7aaa12dbd419d (#585)
  PAT RETRYING_1_1 count=0；PAT PLAYBACK_REJECTED_GUARD count=0；ALLFILE_RETRYING=0；ALLFILE_REJECTED_GUARD=0
  ```
- Expected: 两处符号命中；恢复段无 `retrying (1/1)`、无 `Playback rejected by song protection` 异常组合。
- Pass/fail basis: 运行树符号命中（强证据）；恢复段与当前文件 `retrying`/`rejected` 均为 0，二者无异常组合。
- Manual verification path: `evidence/snapshot-A.txt` / `snapshot-B.txt`（`FIXCODE`、`PAT RETRYING_1_1`、`ALLFILE_*`）。
- Residual risk: `retrying=0`/`rejected=0` 在无拒绝窗口时是平凡满足，不能单独证明修复路径；强证据是运行树符号 + #585 HEAD（拒绝路径仍待 AC-PROD）。

### AC7 / TEST-07 — 落盘链路存活
- Purpose: 确认消息落盘路径在恢复后可用。
- Result: **passed**
- Execution timestamp: 2026-12-14 10:26:33 CST（只读 `stat`/列表）
- Observed:
  ```text
  -rw-rw-r-- 1 tony tony  113 2026-12-14 10:10 /home/tony/github.com/forchain/logs/chat.log
  12-14 10:10:49 [I] 进来好久了，邀请我上麦吧
  12-14 10:10:49 [I] 蛋蛋 订阅了群主的派对提醒
  ```
- Expected: `chat.log` 在恢复（`10:10:04`）后有新的写入记录。
- Pass/fail basis: `chat.log` mtime `10:10:49`（> `10:10:04`），含两条 `10:10:49` 新记录；文件 size 113，为恢复后新建/续写。
- Manual verification path: `evidence/chat-persistence.txt`、`evidence/snapshot-A.txt` / `snapshot-B.txt`（`CHATSTAT`）。
- Residual risk: 无。

### AC-PROD / TEST-08 — 生产拒绝窗口（deferred，不计 FAIL）
- Purpose: 复验「普通用户持歌单 + Timer 整点 `playlist`」被守护拒绝时不再 `retrying (1/1)`。
- Result: **deferred（未命中窗口）**
- Observed: 恢复段 `PAT PLAYBACK_REJECTED_GUARD=0`、`PAT RETRYING_1_1=0`、`PLAYBACK_STARTED=0`；窗口内无整点（恢复 `10:10:04`，采样至 `10:25:47`，下一次整点 `11:00` 未到）。
- Why not FAIL: 是否命中拒绝窗口不取决于恢复动作，而取决于真实用户/歌单状态；巡检已确认本轮无“普通用户持歌单 + Timer 整点”场景。dispatch 明确要求**不得计 FAIL**。
- Manual verification path（下游 soak/巡检执行）: 下一次“Timer 整点 `playlist` 被普通用户挡住”的整点，`grep "retrying (1/1)"` 期望 0，`grep "Playback rejected by song protection"` 仍存在。
- Residual risk: 拒绝路径的生产行为在本轮仍未观察到。

### AC-OBS / TEST-09 — 恢复动作的可观测性（独立结论）
- Purpose: 独立给出「恢复动作本身」的可观测性缺口，不依赖巡检结论。
- Result: **observation（缺口存在，不影响 PASS）**
- Observed:
  - **能看到**：轮转日志 `UShareIPlay_2026-12-14_08-44-11.log` 尾部 `08:44:10 _init_driver` 失败 → `08:44:11 Timer manager stopped` → `08:44:11 Application stopped`；当前日志首条 `12-14 10:10:04 logger 设置完成`。进程侧 lstart 显示 Appium `10:08:17`、服务 `10:09:50/51`。
  - **看不到**：① 恢复的原因与操作者（日志无“restart/recover”条目，只有隐式的新启动标记）；② `08:44:11→10:10:04`（5153s）不可用期间**日志完全静默**，无法从日志区分“进程仍在退避重试”还是“进程已死”；③ Appium 退出根因（无独立 Appium 日志）；④ 无 supervisor 重启事件。
- Independent conclusion: 恢复**功能上真实成功**（AC1–AC7 全部可观测），但**恢复动作本身不自证**——它只能靠进程表启动时刻与日志边界被外部推断，日志/告警无法在停机期间主动给出健康信号。这是**可观测性缺口**，不是功能缺陷，本轮裁决不受影响。与巡检 N2（无守护）/N4（重试只写 stdout）方向一致，但本结论由本轮独立观测得出。
- 建议（不属本轮修复范围）：为 Appium/服务增加 supervisor 与落盘健康信号，并在启动时记录 restart 原因；这样停机区间可被日志自证。
- Manual verification path: `evidence/recovery-boundary.txt`。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 10:23 CST | TEST-03/04/05/06 | 探针 `PAT` 行重复打印记录时间戳（`x[0]` 前缀 + 原始行已含时间戳） | `acceptance_harness_gap`（展示格式） | 仅影响可读性，计数与原始行不受影响；在 §AC3–AC6 已用原始行口径引用 | 无需重跑 | resolved |

> 除上述展示格式问题外，本轮无探针失败、无权限/网络阻塞、无服务再次停机。

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 10:22 CST | Testing Agent | 加载 skill、读取 run32 产物格式与 run33 巡检报告 | — | 契约成型 | — |
| 10:23 CST | Testing Agent | 确认 herdr 可达、面板分工、HEAD、进程、Appium、adb、日志/chat | RES-001…009 | 全部 passed | snapshot-A.txt |
| 10:23:50 CST | Testing Agent | 采样 A（含进程/Appium/adb/日志/chat/运行树） | TEST-01…07 | 快照 A 完成 | snapshot-A.txt |
| 10:25:47 CST | Testing Agent | 采样 B（间隔 117s，复用同一脚本） | TEST-03 | PID/lstart 不变，etime 推进 | snapshot-B.txt |
| 10:26:33 CST | Testing Agent | 读取轮转日志尾、当前日志头、chat 文件列表与恢复后记录 | TEST-07/09 | 边界与落盘证据 | recovery-boundary.txt、chat-persistence.txt |
| 10:27 CST | Testing Agent | 汇总 AC1–AC7、AC-PROD、AC-OBS 并出具裁决 | 全部 | **PASS** | 本报告 |

## Final Decision
- **Verdict: PASS**
- Accepted: **AC1、AC2、AC3、AC4、AC5、AC6、AC7**
- Failed: 无。
- Blocked/reopened: 无。
- Skipped force majeure: 0。
- Deferred（未验证，非本轮失败）:
  1. **AC-PROD**：普通用户持歌单 + Timer 整点 `playlist` 拒绝窗口本轮仍未命中（`rejected_guard=0`、`retrying=0`；采样窗口内无整点）。巡检已确认这是证据缺口，dispatch 明确不计 FAIL。
- Observation（独立结论，不计功能裁决）:
  1. **AC-OBS**：恢复动作的日志可观测性不足——只能看到“停止边界 + 新启动标记 + 进程 lstart”，看不到恢复原因、不可用期间健康信号、操作者与 supervisor 事件；停机 5153s 期间日志静默。
- Open development demands: 无（本轮无代码变更、不进修复链）。
- Residual risk:
  1. AC-PROD 的拒绝路径生产行为仍未经本轮验证。
  2. Appium 退出 / Note9 链路超时根因未定位（外部设备/运维侧，巡检 P2）。
  3. 恢复机制无守护、无落盘健康信号，后续仍可能长时间静默停机（巡检 N2/N4）。

## 未覆盖 / 未验证清单（显式）
1. **AC-PROD（普通用户持歌单 + Timer 整点 `playlist` 拒绝窗口）本轮仍未命中**。恢复段与当前日志 `rejected_guard=0`、`retrying (1/1)=0`；窗口内无整点（下一次 `11:00` 在采样结束后）。这是巡检已确认的证据缺口，**不计 FAIL**。
2. `Playback started` 在恢复窗口内未出现（无新曲目起播命令）；AC5 由命令通道、播放播报、座位/房间流程三类动作满足，不依赖该行。
3. 停机期间（`08:44:11–10:10:04`）Soul 侧消息/命令是否丢失，无法从服务日志验证；`chat.log` 在 `08:16:12`（轮转）到 `10:10:49` 之间无记录，属于停机后果而非恢复后功能。
4. Appium 退出根因、Note9 `adbExec` 超时根因未定位（缺设备侧/Appium 独立日志）。
5. 恢复动作本身无显式日志（原因/操作者/退避健康信号），仅能由进程 lstart 与日志边界推断（AC-OBS）。
