# run34 黑盒验收报告（恢复后黑盒冒烟 · 本轮无代码变更）

- run id：`run_9d3f3b1f1378`；本轮 task：`run34 验收`（`task_9dad9cb5e741` / dispatch `ctx_0e45e327d9c1`）。
- 时间基准：远端 `2026-12-14 15:22:15 → 15:26:52 CST`（UTC+08:00）；四次采样 A/B/C/D。
- 远端：`tony@192.168.8.103`（ubuntu-24），herdr machine `ushare-play-103`；HEAD `540da8465295e50b99914aea4e28c86e4f79b634`（`540da84`，#586）。
- 方法：单 worker 黑盒只读验收。全部取数经 `herdr --machine ushare-play-103 pane list/run/read` 在 `w1:p9` 执行只读脚本，结果写远端 `/tmp` 后读回；**未 ssh / scp / rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端仓库文件、未 reset/checkout/stash/clean、未重启或 kill 任何进程、未注入命令、未提交/推送/关 issue**。
- 边界：按协调者 dispatch 覆盖 spec —— 本轮**无代码修复、无 PR、无部署、无 worktree**；本报告是唯一产出，暂不提交，收尾阶段统一归档。
- 被测对象：`12:21:27` 停机后、`15:09:23/15:10:17` 人工恢复的远端服务（Appium `1768470/1768477`，服务三件套 `1768755/1768783/1768786`）。
- 分档沿用 run24–run33：【已证实】/【推断】/【未验证】。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **partially passed**：恢复后的服务基本功能**确实未受影响**（AC1/2/3/5/6/7 pass），但 **AC4 的「新日志 W/E/Traceback 全为 0」硬阈值字面未达成**（W=4、E=1、TB=0），且全部为事件驱动、自愈/单次的 UI 瞬态，非恢复引入的回归。 |
| AC 计数（AC1–AC8） | **passed 6 / failed 1 / deferred 1**（AC4 failed；AC8 deferred） |
| 代码类 AC | **全部 deferred**（本轮无代码变更；按协调者口径不跑 pytest/冒烟基线，也不以冒烟冒充通过） |
| 自写探针数字 | 4 次快照（A/B/C/D）+ 1 次停机边界复核 + 1 次 pre-crash 同构建对照；AC3 采样间隔 B→C **105s**、C→D **118s** |
| pytest / 冒烟 | **deferred**：本轮无代码改动；任务给定基线（全量 3220 passed / 冒烟 112 passed）本轮未重跑，重跑也不构成本轮独立验收证据 |
| 差分负面扫描 | **无 diff 可扫**：本轮零代码改动，远端 `git status` 仅历史遗留 `M appium.sh` + `?? 260` + `?? 300`；未新增日志/双轨兼容/静默降级/环境开关 |
| 是否可进入 squash 合并 + 部署 | **不适用**：本轮无 PR、无部署，**无需 squash 合并与部署**。恢复后的服务可继续运行；AC4 的 4W+1E 为良性瞬态，不构成代码修复项。 |

> 一句话：**恢复是功能上成功的**——Appium 200/ready、两台设备 online、三件套同 PID 持续 16m+ 无重启、日志持续推进、未暂停、HEAD/工作区与基线一致、业务动作（播放播报、3 批命令、座位/在线同步、chat 落盘）正常。唯一未达硬阈值的是 AC4：15:10 后出现了 4 条 W 与 1 条 E，但 4/4 W 签名在崩溃前同一构建的 11:42–12:21 段已重复出现；唯一 E（seat 10 头像卡 4s 未打开）为单次、无 Traceback、后续未复发。故判 **partially passed**，不是恢复失败。

---

## 1. AC 清单与结果

| AC | 描述 | 方法 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC1 | Appium `/status` | `curl /status` + `ss :4723` + `ps` | 200、`ready:true` | `APPC=200`、`ready:true`、build `2.13.1`；`LISTEN 0.0.0.0:4723`；PID `1768470/1768477` 起于 `15:09:23` | **pass** |
| AC2 | 两台设备 online 且 `getprop` 可用 | `adb devices -l`；两台 `getprop ro.build.version.release` | 两台 `device`，`rc=0` | `emulator-5554 device`（REL=13）、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（REL=10），均 `RC=0` | **pass** |
| AC3 | 三件套进程 + 日志活跃 | `ps -eo pid,lstart,etime,cmd` 四次；`stat` 日志；日志级别计数 | 15:10 组同 PID；日志末条距今 <300s | PID `1768755/1768783/1768786` 均 `15:10:17`，A/B/C/D 不变；日志 age A=104s、B=16s、C=0s、D=49s；末条 `15:26:02` | **pass** |
| AC4 | 新日志（15:10 后）W/E/TB 为 0 | 自写解析器按 `12-14 15:10:30` 裁剪 + 逐条 grep | W=0、E=0、TB=0 | **W=4、E=1、TB=0**；全部事件驱动瞬态（见 §2.5），4/4 W 签名在 pre-crash 同构建段复现，E 单次未复发 | **fail（字面阈值）** |
| AC5 | 未处于 `!stop` 暂停态 | `grep -cE 'toggle_paused\|paused by !stop\|Application stopped'` | 0 | 当前日志 `PAUSE_MATCH_COUNT=0`（A/B/C/D 四次一致） | **pass** |
| AC6 | 远端 HEAD 与工作区 | `git rev-parse HEAD`、`git status --short` | `540da84`；`M appium.sh` + `?? 260` + `?? 300` | HEAD `540da846…`（`540da84`）；`GS_COUNT=3`，内容恰为上述三项 | **pass** |
| AC7 | 未被验收污染 / 未重启 | 四快照 PID/lstart 与基线对比；`git status --porcelain` 计数 | PID 不变、无新未跟踪文件 | A/B/C/D 与 health 基线 PID/lstart 完全一致；`GS_COUNT=3` 四次一致；探针只写远端 `/tmp` | **pass** |
| AC8 | （可选）静默前缀 `/` 命令冒烟 | 经 `.agent/commands` 投递 `/info` | 命令被处理且不打扰房间 | **未投递（deferred）**：房间有真实用户与礼物事件；恢复后已自然发生 3 批命令（`1/1`、`1/1`、`4/4 commands processed`），命令通道已被独立观测证明 | **deferred** |

---

## 2. 关键证据

### 2.1 采样与稳定性（AC3 / AC7）

远端四次采样（`/tmp/run34_A|B|C|D.txt`）：

| 采样 | 远端时间 | 服务三件套 PID / lstart / etime | Appium PID / lstart / etime | 日志 mtime / age / lines |
|---|---|---|---|---|
| A | 15:22:15 | `1768755/1768783/1768786` · `15:10:17` · `11:57/11:56` | `1768470/1768477` · `15:09:23` · `12:51` | `15:20:31` · **104s** · 250 |
| B | 15:23:08 | 同上 · `15:10:17` · `12:49/12:48` | 同上 · `15:09:23` · `13:43` | `15:22:52` · **16s** · 251 |
| C | 15:24:53 | 同上 · `15:10:17` · `14:35/14:34` | 同上 · `15:09:23` · `15:29` | `15:24:53` · **0s** · 347 |
| D | 15:26:51 | 同上 · `15:10:17` · `16:33/16:32` | 同上 · `15:09:23` · `17:27` | `15:26:02` · **49s** · 376 |

- **PID 与 lstart 四次完全相同**，且与巡检健康报告基线（服务 `15:10:17`、Appium `15:09:23`）一致 → 恢复后**无二次重启**（AC3/AC7）。
- `etime` 单调推进（服务 `11:57→16:33`，Appium `12:51→17:27`），增量与采样间隔一致。
- 采样间隔：A→B 53s（不足 60s，不用于稳定性判定）、**B→C 105s**、**C→D 118s**。

### 2.2 AC1 — Appium

```text
APPC=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
PORT4723: LISTEN 0 511 0.0.0.0:4723 0.0.0.0:*
1768470 Mon Dec 14 15:09:23 2026 /bin/bash ./appium.sh
1768477 Mon Dec 14 15:09:23 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
```

### 2.3 AC2 — 设备链路

```text
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
SERIAL=emulator-5554 RC=0 REL=13
SERIAL=goldens-galaxy-note9.tail70818.ts.net:5555 RC=0 REL=10
```

### 2.4 AC3 — 服务进程与日志活跃

- 三件套均在：`bash ./run.sh` → `uv run ushareiplay` → `.venv/bin/python3 …/bin/ushareiplay`，均起于 `15:10:17`。
- 四次采样日志 age 分别为 104s / 16s / 0s / 49s，均 **<300s**；行数 250→376 持续推进；末条 `15:26:02 send_playing_message`。

### 2.5 AC4 — 日志级别明细（**字面 fail**）

最终统计（cut `12-14 15:10:30`，`/tmp/run34_final.txt`）：

```text
W=4  E=1  TB=0
ALL_W:
15:20:28 [W] wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
15:20:28 [W] ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
15:23:37 [W] _handle_occupied_seat:1280 - No occupant for seat 10
15:23:51 [W] wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
ALL_E:
15:24:53 [E] avatar_card:662 - Seat 10: tapping the avatar did not open a seat card within 4.0s
```

**逐条性质判定：**

1. `15:20:28` 两条：聊天窗点击外部未在 1.0s 内关闭，**同一秒回退按返回键，`15:20:29` attempt 1 关闭成功**——自愈。
2. `15:23:37`：`No occupant for seat 10`——座位占用时序瞬态。
3. `15:23:51`：弹窗 `close_button_1` 1.5s 未出现——弹窗兜底瞬态。
4. `15:24:53` E：`avatar_card` 点击 seat 10 头像 4s 未打开座位卡——发生在本轮 focus divergence 触发的座位重扫中（15:23:22 Oreo 重新进入 → `focus_count 5→6`）；**无 Traceback、未再复发**，随后 `15:25:1x` 聊天窗正常关闭、`15:26:02` 继续播放播报。

**pre-crash 同构建对照**（`UShareIPlay_2026-12-14_12-21-27.log`，11:42–12:21，同 `540da84` 构建）：

```text
PRE_RECS=844  PRE_W=14  PRE_E=2（均为 12:21 崩溃点的 _init_driver）  PRE_TB=0
PRE_W（节选，与恢复后 4 条同签名）：
11:57:00 _handle_occupied_seat:1280 - No occupant for seat 10
11:57:28 wait_for_element_clickable:114 - close_button_1 … not found within 1.5 seconds
12:04:28 wait_for_element_disappear:145 - input_box did not disappear within 1.0 seconds
12:04:28 ensure_chat_window_closed:76 - Input box still visible … attempt 1/2
12:05:21 wait_for_element_disappear:145 / ensure_chat_window_closed:76（再次）
计数：OCCUPIED_SEAT=2、CLOSEBTN=2、INPUTBOX=2、AVATAR_CARD=0
```

- **4/4 条 W 签名在崩溃前同一构建段均已重复出现**，属正常事件驱动瞬态，不是恢复引入。
- 唯一 E（`avatar_card` seat 10）在 pre-crash 段 0 次，但为**单次、无 Traceback、后续 2 分钟未复发**；同属座位重扫的 UI 瞬态。
- 无 `_init_driver`、无 `retrying (1/1)`、无 `Playback rejected by song protection`、无周期签名。

> AC4 判定：**硬阈值字面 fail（W=4、E=1）**；按「周期性/回归」意图则未见新问题。验收不把字面 fail 改写成 pass，交由协调者按阈值口径裁决。

### 2.6 AC5 — 暂停态

```text
PAUSE_MATCH_COUNT=0   （A/B/C/D 四次一致）
```

当前日志无 `toggle_paused` / `paused by !stop` / `Application stopped`。

### 2.7 AC6 — HEAD 与工作区

```text
HEAD=540da8465295e50b99914aea4e28c86e4f79b634 | fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583) (#586)
 M appium.sh
?? 260
?? 300
GS_COUNT=3
```

与协调者消息、巡检健康报告完全一致；历史遗留未改动。

### 2.8 AC7 — 验收未污染远端

- 四快照 `git status --porcelain` 计数恒为 3，内容不变；未新增任何未跟踪文件。
- 探针脚本与输出全部写远端 `/tmp/run34acc/`、`/tmp/run34_*.txt`；未写仓库、未碰 `.agent/`、未重启/kill 任何进程。
- PID/lstart 与恢复时基线逐项一致（见 §2.1），排除了「验收期间被重启」。

### 2.9 AC8 — 静默命令冒烟（deferred）

未向 `.agent/commands` 投递 `/info`。理由：

1. 房间内有真实用户与连续礼物事件（15:23:26–15:25:08），AC8 为可选且 dispatch 明确「有风险即 deferred，不要硬凑」。
2. **命令通道已被独立观测证明**：恢复后自然发生 3 批 `execute_command_messages`（`15:11:49 1/1`、`15:20:22 1/1`、`15:24:09 4/4 commands processed`），其中 seat/recommend/gift 命令均被处理；静默回声链路也有 12 条 `Silent command suppressed screen message`。
3. 若后续需要补，可在低活跃窗口向 `.agent/commands` 投递单条 `/info`（`.agent/` 已 gitignore），以日志出现 `agent_spool` + 新 `1/1 commands processed` + `Silent command suppressed` 为通过判据。

### 2.10 停机边界独立复核（背景，不计 AC）

```text
ROTATED_TAIL: 12-14 12:21:26 [E]_init_driver … RemoteDisconnected → 12:21:27 [I]stop:407 - Application stopped
CURRENT_HEAD: 12-14 15:10:30 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler …
```

- `12:21:27 → 15:10:30` = **10143s（2h49m03s）**，与巡检健康报告一致（本轮独立从日志边界复核）。
- 恢复段首条 `logger 设置完成` 与 `开始主监控循环` 正常，无 `uncaught`。

### 2.11 功能存活（支撑「基本功能未受影响」）

| 类别 | 观测 | 频次/时间 |
|---|---|---|
| 播放播报 | `send_playing_message` | 6 次：15:12:01 / 15:15:48 / 15:18:56 / 15:20:31 / 15:22:52 / 15:26:02 |
| 命令通道 | `execute_command_messages … commands processed` | 3 批：15:11:49 `1/1`、15:20:22 `1/1`、15:24:09 `4/4` |
| 座位/房间 | 重扫、在线用户同步、入退房 | `_request_full_scan` `15:10:34`/`15:24:10`；`expand_rescan_and_collapse` `15:11:16`；`update_online_users` 多次 |
| chat 落盘 | `chat.log` 持续写入 | mtime `15:25:08`（age 103s），含 15:23:17 / 15:25:08 新记录 |
| 运行树 | #585 修复符号仍在 | `domain.py:202`、`command/use_cases.py:261` 命中 |

---

## 3. 差分负面扫描

- **本轮零代码改动 → 无 diff 可扫**。本地 `git status` 仅有本轮巡检未跟踪报告（`docs/patrol/run34-*.md`、`.commandcode/`）；远端 `git status` 仅历史遗留 3 项。
- 未触碰 `src/`、`config*.yaml`、`tests/`、`appium.sh`；未引入新日志、双轨兼容、静默降级、环境开关、`print`/`pdb`。
- AGENTS.md 日志静默铁律：恢复段无周期性/无条件日志；新增日志全部由真实事件触发（用户进出、命令、座位重扫、播放状态）。

---

## 4. 代码类 AC 处置（全部 deferred）

| 项 | 处置 | 理由 |
|---|---|---|
| 离线全量 `pytest`（基线 3220/3248 passed） | deferred | 本轮无代码变更；按协调者口径不重跑，也不以历史测试结果冒充本轮独立证据 |
| 冒烟测试（基线 112 passed） | deferred | 同上；基本功能已由远端业务动作独立观测 |
| P4 拒绝路径生产复验 | deferred | 需「普通用户持歌单 + Timer 整点 playlist」真实拒绝窗口；本轮窗口内未命中，不能伪造 |
| #584 soak（`/skip` 时延、取消后不落库） | deferred | 需真实人工操作员与长流程竞争窗口 |
| O18 机制 | deferred | 无本轮代码变更，且依赖真实人工窗口 |
| 真机 24h 日志类 AC | deferred | 需部署后长时间运行；本轮仅做恢复后冒烟 |

---

## 5. 未验证 / Deferred / 残留风险

| 项 | 分档 | 说明 |
|---|---|---|
| AC4 硬阈值 | **fail（字面）** | W=4/E=1/TB=0；4/4 W 签名在 pre-crash 同构建段复现，E 单次未复发；属良性瞬态，但未达「全 0」 |
| AC8 静默 `/info` 冒烟 | **deferred** | 保护真实房间；命令通道已由 3 批自然命令与 12 条静默回声证明 |
| pytest / 冒烟基线 | **deferred** | 本轮无代码改动 |
| P4 / #584 soak / O18 / 24h | **deferred** | 需真实人工窗口与长时间运行 |
| Appium 退出根因 | **未验证** | 巡检已判【推断】（Note9 `adbExec` 60s 超时），非本轮验收范围 |
| 无守护 / 恢复不可自证 | **观察（沿用巡检 N2/N4）** | 停机 10143s 期间日志静默；恢复靠人工 |
| 单次 `avatar_card` seat 10 E | **观察** | 无 Traceback、未复发；后续巡检关注是否形成周期签名 |

---

## 6. 结论与建议

1. **恢复功能上成功【已证实】**：Appium 200/ready、两台设备 online、三件套同 PID 16m+ 无重启、日志活跃、未暂停、HEAD/工作区一致、业务动作正常。
2. **AC4 字面未达【已证实】**：15:10 后 W=4、E=1、TB=0。证据显示这些是事件驱动、自愈/单次的 UI 瞬态，且 4/4 W 签名在崩溃前同构建段重复出现；不构成恢复回归，也无周期签名。
3. **总判定 partially passed**：功能验收通过，硬阈值指标未全 0；若协调者以 AC4=0 为绝对门槛，则本轮按 failed 口径记录该唯一失败项，但**不建议**据此进入代码修复链——没有可归因的本轮代码改动。
4. **合并/部署**：本轮**无 PR、无代码变更**，**无需 squash 合并与部署**；保持远端恢复后的运行状态即可。
5. **后续**：AC8 可在低活跃窗口补一次静默 `/info`；P4 / #584 / O18 / 24h 类 AC 由部署后巡检继续；关注 `avatar_card` seat 10 E 是否复现。

---

## 附录 A：四次快照关键原文（节选）

```text
=== A 15:22:15 ===
HEAD=540da846… | fix(run31) … (#586)
 M appium.sh
?? 260
?? 300
1768755 15:10:17 bash ./run.sh ; 1768783/1768786 15:10:17
1768470/1768477 15:09:23 appium
APPC=200 ready:true 2.13.1
emulator-5554 device ; note9…:5555 device ; RC=0 REL=13/10
LOG mtime 15:20:31 age=104s lines=250
PAUSE_MATCH_COUNT=0
ANALYSIS n=230 D=70 I=156 W=2 E=0 C=2 TB=0

=== B 15:23:08 ===
same PIDs/lstart ; etime 12:49/13:43
LOG mtime 15:22:52 age=16s lines=251
ANALYSIS n=231 D=70 I=157 W=2 E=0 C=2 TB=0

=== C 15:24:53 ===
same PIDs/lstart ; etime 14:35/15:29
APPC=200 ; ADB 2 devices ; LOG age=0s lines=347
ANALYSIS n=324 D=107 I=209 W=4 E=1 C=3 TB=0
E: 15:24:53 avatar_card:662 - Seat 10: tapping the avatar did not open a seat card within 4.0s

=== D 15:26:51 ===
same PIDs/lstart ; etime 16:33/17:27
APPC=200 ; ADB 2 devices ; LOG mtime 15:26:02 age=49s lines=376
ANALYSIS n=350 D=124 I=218 W=4 E=1 C=3 TB=0
SEND_PLAYING_MESSAGE 6 ; EXECUTE_COMMAND_MESSAGES 3 ; USER_EVENTS 3 ; UI_LOCK 40
PAUSE_MATCH_COUNT=0 ; GS_COUNT=3
```

> 远端证据文件：`/tmp/run34_A.txt`、`/tmp/run34_B.txt`、`/tmp/run34_C.txt`、`/tmp/run34_D.txt`、`/tmp/run34_A_an.txt`、`/tmp/run34_boundary.txt`、`/tmp/run34_final.txt`、`/tmp/run34_precrash.txt`；探针：`/tmp/run34acc/run34_acc_snap.sh`、`/tmp/run34acc/run34_acc_analyze.py`。均为只读脚本产物。
