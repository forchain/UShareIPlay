# run73 巡检第一步：远端健康检查（当前构建 8c066ab / #620 已部署；看门狗稳态零输出；官方快照间隔 721s ≥600s；全程无恢复动作）

- 主控 task：`task_2f44e305b81b`；dispatch：`ctx_1b07970b7891`；terminal：`term_e01530fb-6961-4a48-b401-e72b52decff7`；run id：`run_4fa5cd795cb9`；轮次：run73（2026-12-23 09:2x–09:4x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 官方快照 1：**远端 `2026-12-23 09:20:38–40 CST`**（`/tmp/run73_snap1.out`）。
- 中间复核快照 2：**远端 `2026-12-23 09:29:28–30 CST`**（`/tmp/run73_snap2.out`，距快照 1 **530s**，未满 600s，不计官方二次）。
- 中间复核快照 3：**远端 `SNAP_END 2026-12-23 09:30:39 CST`**（`/tmp/run73_snap3.out`，距快照 1 **599s**，差 1s，仍不计官方二次）。
- 官方快照 4（**二次官方快照**）：**远端 `2026-12-23 09:32:39–40 CST`**（`/tmp/run73_snap4.out`，距快照 1 **721s ≥600s ≥10min**）。
- 当前构建：**`8c066ab604aa9ff7de935da76930f97843c9e0e2`**（分支 `main`；`git tag --points-at HEAD` **无输出**；`origin/main` 同 SHA；PR #620 squash 合并）。远端 `git status --short` = `?? 200` / `?? 260` / `?? 300`（历史遗留物，保持原样）。CI 未打 tag —— 仅记录，**未手工造 tag**。
- 进程连续性：SharePlay 三件套 `662260`（bash ./run.sh，Wed Dec 23 **00:26:15**）→ `662290`（uv run ushareiplay，00:26:16）→ `662293`（.venv/bin/python3 .venv/bin/ushareiplay，00:26:16）；Appium 主脚本 `134280`（Tue Dec 22 **00:13:50**）→ 看门狗子 shell `134341`（00:14:05）→ node Appium `134342`（00:14:05）；会话子进程 `662369`（adb uiautomator2 instrument，ppid 134342，Dec 23 00:26:20）。**本轮无任何人工恢复动作，未重启/未 kill/未 adb connect|disconnect/未 git 写操作/未部署/未向机器人投递命令。**
- 关联报告：[run73-patrol-report.md](./run73-patrol-report.md)（判定 **B（仅观察，无必修项）**，详见 patrol §8）。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端只用 `herdr --machine ushare-play-103 pane list/read/run/wait-output`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程仅用 `pane list`、`pane read`、`pane run`；未使用 ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web`、`watch adb devices`）注入 | **遵守**。09:18 首查 `pane list` 确认：`w1:p1` `./appium.sh`（Appium 面板）、`w1:pB` `bash ./run.sh`（SharePlay 服务面板）、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web …`、`w1:p5` `watch adb devices`（logs shell，命令运行中）、`w1:pC` logs 普通 shell、`w1:pA`/`w1:p9` 仓库普通 shell、`w2:p1` ChainerTrader（未动）。**只向 `w1:pA`（仓库普通 shell）注入**只读命令/脚本；`w1:p1` 仅 `pane read` 只读确认无看门狗输出；其余面板未注入、未读。 |
| 3 | 长脚本 base64 上传 `/tmp/run73_*` 再执行；不覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`–`run72_*` | **遵守**。本轮新增 `/tmp/run73_snap.sh`、`run73_snap1.out`、`run73_snap2.out`、`run73_snap3.out`、`run73_snap4.out`、`run73_appium_status.json`、`run73_an.py/.out`、`run73_ev.py/.out`、`run73_ready.py`；未触碰/覆盖/删除任何历史 `run5x/6x/64–72` 文件。 |
| 4 | 健康时不制造动作：不重启、不 kill、不 `adb connect`/`disconnect`、不 `git pull`/merge/checkout/stash/clean、不部署、不向机器人投递命令 | **遵守**。服务全绿，未执行 `./appium.sh` / `./run.sh` / kill / adb connect|disconnect / git 写操作 / 部署；未向机器人投递 `/` 或 `:` 命令；未做破坏性验收（`adb disconnect` 未执行）。仅只读查询进程/文件/日志/events。 |
| 5 | 远端遗留物 `?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不改远端源码/配置/脚本 | **遵守**。4 次快照 `git status --short` 恒为 `?? 200`/`?? 260`/`?? 300`；`config.local.yaml` sha256 `9e6b40bd…` / 2,312 B / mtime 2026-12-21 23:57:30（4 次一致）；`data/room_state.json` sha256 `71a68c27…` / 27 B / mtime 2026-12-22 23:23:53（4 次一致）；未修改远端任何文件。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；不建分支/worktree；只新增两份 `docs/patrol/run73-*.md` | **遵守**。本地仅新增两份 run73 报告；未 add/commit/push；未建分支/worktree；未触碰未跟踪目录 `.commandcode/`。 |
| 7 | 巡检脚本纪律：只读当前构建 run 目录 + 报告列出的少数历史 run 目录；禁止 `glob artifacts/2026*` 全量扫描；逐行流式、内存有界 | **遵守**。明细见 §6（AC-CONTENTION 口径）：events 仅流式读取显式列出的 **3 个** run 目录；主日志 3 个 + chat 4 个逐文件流式；`artifacts` 只做**目录名列表**（`ls -1dt artifacts/2026* \| head -30`）与目录**计数**（1,455），**未读取任何历史 artifacts 内容**。 |
| 8 | 不启动子 agent / helper workers | **遵守**。全部工作由本节点直接完成；未调用 `worker-start`。 |

---

## 0.1 结论速览

| 项 | 快照 1（09:20:38–40） | 快照 2（09:29:28–30，中间） | 快照 3（SNAP_END 09:30:39，中间） | 快照 4（09:32:39–40，官方二次） | 判定 |
|---|---|---|---|---|---|
| HEAD / 分支 / tag | `8c066ab6` / main / 无 tag | 同 | 同 | 同 | 【已证实】未变；`origin/main` 同 SHA |
| `git status --short` | `?? 200`/`?? 260`/`?? 300` | 同 | 同 | 同 | 【已证实】遗留物原样 |
| SharePlay 三件套 | `662260`（00:26:15）/ `662290` / `662293`（00:26:16） | 同 | 同 | 同 | 【已证实】**未重启**（至快照 4 已连续 9h06m24s） |
| Appium 进程 / 看门狗 | 主 `134280`（00:13:50，1d09:06:47）；子 `134341`（00:14:05，ppid 134280）；node `134342`（00:14:05） | 同 | 同 | 同（1d09:15:37） | 【已证实】**看门狗主循环在跑**（§2.3） |
| 看门狗子进程 | — | — | — | `852553 sleep 30`（ppid 134341） | 【已证实】间隔 30s，与 `config.yaml` reconnect.interval=30 一致 |
| Appium `/status` | HTTP 200 `ready:true` v2.13.1 | 同 | 同 | 同 | 【已证实】健康、未重启 |
| adb 设备 | `emulator-5554`（transport_id 1）+ `goldens-galaxy-note9…:5555`（transport_id 60）；探活 rc=0（65/90 ms） | 同（探活 106 ms） | 同 | 同 | 【已证实】**恰好一条手机 transport**；`emulator-5554` 未受影响 |
| 主日志 `UShareIPlay.log` | 2,318 行 / 209,139 B / mtime 09:18:41 | — | 2,379 行 / 214,501 B / mtime 09:29:48 | — | 【已证实】持续增长，服务在工作 |
| `chat.log` | 254 行 / 19,593 B / mtime 09:20:24 | — | 263 行 / 20,248 B / mtime 09:30:26 | — | 【已证实】持续增长（有人发言） |
| `status.json` | 09:20:39：`InChatReady`、anchors 双锚点、`ui_lock: unlocked`、`queue_size: 0`、`timers_running: true`、`FM15321640`=target | — | 09:30:39：同左 | — | 【已证实】收敛稳定 |
| events 非 INFO | C 段（当前构建）**0 WARNING / 0 ERROR** | — | 同 | — | 【已证实】当前构建事件流全 INFO |
| 看门狗稳态输出 | 主日志 `adb-watchdog`/`repair *`/`probe failed`/`watchdog`/`adb_repair` **全 0**；Appium 面板 0 命中 | 同 | 同 | 同 | 【已证实】**稳态零输出** |
| 人工恢复 | **未做任何人工恢复** | — | — | — | 【已证实】无停机、无重启 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，09:18 首查；本轮未再变）

| 面板 | 标题 / 角色 | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | 仓库根 | 仅 `pane read --source visible` 只读确认无看门狗输出（grep `watchdog\|adb repair\|probe failed\|transport\|disconnect\|connect` = 0 命中）；**未注入** |
| `w1:pB` | `bash ./run.sh`（SharePlay 服务面板） | 仓库根 | 仅清单核对；**未注入/未读** |
| `w1:pA` | 仓库普通 shell（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`） | 仓库根 | **唯一注入面板**（只读脚本/命令） |
| `w1:p9` | 仓库普通 shell | 仓库根 | 未注入 |
| `w1:p5` | `watch adb devices`（命令运行中） | logs | **未注入** |
| `w1:pC` | logs 普通 shell | logs | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 未注入/未读 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password` | 仓库根 | 未注入 |
| `w2:p1` | ChainerTrader（与本项目无关） | `…/ChainerTrader` | **未动** |

（与编排者 09:04 预检快照一致：面板 id、标题、cwd 均未变。）

---

## 2. 健康快照

### 2.1 官方快照 1（远端 `2026-12-23 09:20:38–40 CST`，`/tmp/run73_snap1.out`）

```text
=== TS === 2026-12-23 09:20:38 CST
=== HEAD === 8c066ab604aa9ff7de935da76930f97843c9e0e2 / main / 8c066ab6 fix(events): 安静房间有 message_list 时不再误判非就绪并按 back (#620) / tag: (无输出)
=== GIT STATUS === ?? 200 / ?? 260 / ?? 300
=== ORIGIN_MAIN === 8c066ab604aa9ff7de935da76930f97843c9e0e2
=== PROCESSES ===
 134280 4183306 Tue Dec 22 00:13:50 2026  1-09:06:47 /bin/bash ./appium.sh
 134341  134280 Tue Dec 22 00:14:05 2026  1-09:06:32 /bin/bash ./appium.sh
 134342  134280 Tue Dec 22 00:14:05 2026  1-09:06:32 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
 662260 4183315 Wed Dec 23 00:26:15 2026    08:54:22 bash ./run.sh
 662290  662260 Wed Dec 23 00:26:16 2026    08:54:21 uv run ushareiplay
 662293  662290 Wed Dec 23 00:26:16 2026    08:54:21 .venv/bin/python3 .venv/bin/ushareiplay
 662369  134342 Wed Dec 23 00:26:20 2026    08:54:17 adb -P 5037 -s goldens-galaxy-note9…:5555 shell am instrument -w … io.appium.uiautomator2.server.test/…
=== APPIUM STATUS === HTTP_CODE=200 {"value":{"ready":true,…,"build":{"version":"2.13.1"}}}
=== ADB DEVICES === emulator-5554 device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device transport_id:1
                       goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F transport_id:60
=== ADB PROBES === PROBE emulator-5554 rc=0 elapsed_ms=65 / PROBE 无线 rc=0 elapsed_ms=90
=== MAIN LOG === 2318 行 / 209,139 B / mtime 2026-12-23 09:18:41
=== CHAT LOG === 254 行 / 19,593 B / mtime 2026-12-23 09:20:24
=== ARTIFACT DIR COUNT === 1455
=== ARTIFACT DIRS (newest 5) === 20261223-002618-ed8e4114 / 20261222-151235-84522bd7 / 20261222-002012-de498bfc / 20261222-001612-b03a628f / 20261222-001411-82937964
=== STATUS JSON (09:20:39) === foreground_app=Soul；soul_ui_state=InChatReady；qqmusic_ui_state=Unknown；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；
  party_id_current=FM15321640；party_id_target=FM15321640；timers_running=true；playback_info_summary=null
=== ROOM STATE === sha256 71a68c27… / 27 B / mtime 2026-12-22 23:23:53
=== CONFIG LOCAL === sha256 9e6b40bd… / 2,312 B / mtime 2026-12-21 23:57:30
=== SNAP_END === 2026-12-23 09:20:40 CST
```

### 2.2 官方快照 4（二次官方快照，远端 `2026-12-23 09:32:39–40 CST`，`/tmp/run73_snap4.out`，距快照 1 **721s**）

与快照 1 逐项一致，唯一变化是运行态推进：

| 项 | 快照 1（09:20:38） | 快照 4（09:32:39） | 变化 |
|---|---|---|---|
| HEAD / 分支 / tag | `8c066ab6` / main / 无 tag | 同 | 未变 |
| `git status --short` | `?? 200`/`?? 260`/`?? 300` | 同 | 未变 |
| SharePlay PID | 662260 / 662290 / 662293（00:26:15–16） | 同（etime 09:03:11） | **未重启** |
| Appium PID | 134280 / 134341 / 134342（12-22 00:13:50 / 00:14:05 / 00:14:05） | 同（etime 1-09:15:37 / 1-09:15:21） | **未重启** |
| Appium `/status` | HTTP 200 ready:true v2.13.1 | 同 | 健康 |
| adb 设备 | emulator-5554 (t1) + 手机 (t60) | 同 | transport 稳定 |
| 主日志 | 2,318 行 / 209,139 B | 2,379 行 / 214,501 B（+61 行 / +5,362 B） | 持续增长 |
| `chat.log` | 254 行 / 19,593 B | 263 行 / 20,248 B | 持续增长 |
| `status.json` | 09:20:39 InChatReady / unlocked / queue 0 / timers true | 09:30:39 同左 | 收敛稳定 |
| `room_state.json` | sha `71a68c27…` / 27 B / 12-22 23:23:53 | 同 | 未变 |
| `config.local.yaml` | sha `9e6b40bd…` / 2,312 B / 12-21 23:57:30 | 同 | 未变 |
| 人工恢复 | 无 | 无 | **无停机、无重启** |

> 中间复核快照 2（09:29:28）与快照 3（SNAP_END 09:30:39）内容与上表一致，仅用于在两次官方快照之间确认无抖动；因与快照 1 的间隔分别为 530s / 599s（均 <600s），按本轮口径**不计为官方二次快照**，官方二次以快照 4（721s）为准。

### 2.3 看门狗进程、父子和稳态输出（本轮重点）

**四问逐条回答：**

1. **看门狗进程是否存在且在跑？** —— 【已证实】`appium.sh` 的看门狗子 shell `134341`（ppid=`134280`，起于 2026-12-22 00:14:05）持续存在；其当前子进程为 `852553 sleep 30`（ppid=`134341`），即 `watchdog_loop` 的 `sleep "$interval"`（`appium.sh:195`）正在周期性轮转，`interval` 与 `config.yaml` 的 `reconnect.interval_seconds: 30` 一致。看门狗已连续运行 **1 天 09:16**。
2. **稳态是否零输出？** —— 【已证实】24h 主日志中 `adb-watchdog`=**0**、`repair start`=**0**、`repair ok`=**0**、`repair failed`=**0**、`probe failed`=**0**、`watchdog`=**0**、`adb_repair`=**0**；Appium 面板（`w1:p1`）visible 输出 200 行内 `watchdog|adb repair|probe failed|transport|disconnect|connect` **0 命中**（面板只显示正常会话 element 查找流量）。→ **看门狗稳态零输出，未触发任何修复，符合 AGENTS.md 日志静默。**
3. **`adb devices` 是否始终只有一条手机 transport？** —— 【已证实】4 次快照恒为 `emulator-5554`（transport_id **1**）+ `goldens-galaxy-note9.tail70818.ts.net:5555`（transport_id **60**），**恰好一条手机 transport**，且等于 `config.local.yaml` 配置的无线端点；24h 日志内无 `adb disconnect` / `adb connect` 记录。
4. **`emulator-5554` 是否被误伤？** —— 【已证实】transport_id 恒为 1，探活 rc=0（65 ms / 106 ms），未受影响。

**标记：看门狗的修复路径（`adb_repair`）在本轮 24h 内一次都没有被触发 —— 修复逻辑本身仍属「未验证」（与 run71 同一口径，必须由破坏性验收节点回答，本阶段不执行 `adb disconnect`）。**

---

## 3. 12-23 00:26 重启性质判定（部署切换 vs 异常停机）

任务书专项问题，证据链如下（全部来自远端日志文件本身）：

| 证据 | 内容 | 出处 |
|---|---|---|
| 提交时间 | `8c066ab` authored **2026-12-23 00:25:44 +0800** | `git log -1`（远端 HEAD） |
| 日志轮转 | `UShareIPlay.log` → `UShareIPlay_2026-12-23_00-25-43.log`，**轮转时刻 00:25:43**（与提交时间相差 1s） | `ls -la ../logs/` |
| 旧构建日志尾 | 最后一条记录 `12-23 00:25:43 [I]send_playing_message:134 - Hidden "whole heart - m6ke/Shiloh • when in doubt 2017-10-19"` —— **普通 INFO，无异常** | `UShareIPlay_2026-12-23_00-25-43.log` 尾行 |
| 旧构建日志尾**无** | 无 `Application stopped`、无 `Timer manager stopped`、无 `Stopping the monitoring...`、**无 Traceback** | 同文件 grep（`Application stopped` 全窗口计数 = 0） |
| 新进程起点 | `bash ./run.sh` PID `662260` 起于 **Wed Dec 23 00:26:15**；`uv run ushareiplay` `662290` 00:26:16；`.venv/bin/ushareiplay` `662293` 00:26:16 | `ps -eo lstart` |
| 新构建启动标记 | `12-23 00:26:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler` / `[I]_load_timers:203 - Loaded 33 timers from database` / `[I]start:83 - Timer manager started` | `UShareIPlay.log` 头 67 行 |
| 新会话进程 | `662369` = uiautomator2 instrument（ppid `134342`），起于 00:26:20 | `ps` |

**判定【已证实】：12-23 00:26:15 的重启是「拉取新构建（`8c066ab`）+ 重启服务」的部署切换，不是崩溃、也不是人工控制台停止。**

- 崩溃排除：旧构建尾部无 Traceback、无异常堆栈、无 `Unknown page recovery failed`，最后一行是正常业务 INFO。
- 人工控制台停止排除：`Application stopped` / `Stopping the monitoring...` / `Timer manager stopped` 三个优雅停止标记在旧构建文件中**全部不存在**（这三次标记只在 12-22 00:12:16 的 #616 部署日志 `UShareIPlay_2026-12-22_00-12-16.log:755-758` 出现过一次）。
- 停机窗口：末条日志 00:25:43 → 新进程 00:26:15 = **32s**，远小于 300s 停机阈值；按 run64–71 口径，**部署/构建切换单列，不计停机**。

**同类对照：12-22 15:10 的 `ac66fe3` 部署**（run72 节点）—— 同样是硬切换（`UShareIPlay.log` 于 15:11:09 轮转为 `UShareIPlay_2026-12-22_15-11-09.log`，新构建日志首行 `12-22 15:12:44`），同样**无优雅停止标记、无 Traceback**。

### 3.1 人工暂停（不计停机）

| 时刻 | 标记 | 说明 |
|---|---|---|
| 12-22 23:58:59 | `[C]toggle_paused:324 - paused: True` + `[I]_process_events_once:721 - Stopping event processing: runtime is paused by !stop` | 操作者 `!stop` 暂停 |
| 12-23 00:07:22 | `[C]toggle_paused:324 - paused: False` + `[I]resume:66 - Timer manager resumed` | 解除暂停 |
| 12-23 00:07:22 | `[I]_skip_expired_repeat_timers:175 - Timer notice_0 skipped backlog during pause, rescheduled to 2026-12-24 00:00:00`（同条另有 `keyword_0`） | **12-23 00:00 整点 Timer 未触发的原因：人工暂停期间到期，按设计顺延到 12-24 00:00:00** |

→ 按 run64–71 口径，`!stop` 暂停不计停机、不计缺陷。

### 3.2 恢复动作

**无。** 本轮远端全绿（Appium HTTP 200 `ready:true`、adb 双设备在线、SharePlay 自 00:26:15 存活、主日志与 chat.log 持续增长、status.json 收敛），按 §6.2 的停机判定顺序**未触发任何一级恢复**（未在 Appium 面板执行 `./appium.sh`，未在 SharePlay 面板执行 `./run.sh`，未 kill 任何进程）。

---

## 4. 整点 Timer 逐时核对（24h 窗口）

`timers_running: true`（status.json，4 次快照一致）→ 适用。逐条核对结果（来源：主日志 `Triggering timer` / `Timer X triggered` / `executed by Timer` / `Playback started|failed|rejected`）：

| 时段 | Timer | 结果 | 证据 |
|---|---|---|---|
| 12-22 09:00 | `keyword_9` + `theme_morning` | ✅ 成功 | 09:00:00 触发 → 09:00:52 `Playback started: mode=playlist, requester=Timer` |
| 12-22 10:00 | `playlist_10` | ✅ 成功 | 10:00:43 `Playback started: mode=playlist` |
| 12-22 11:00 | `keyword_11` | ⚠️ 业务拒绝 | 11:00:04 `Playback rejected by song protection: … 正在点歌，请等待`（**业务占用，非缺陷**） |
| 12-22 12:00 | `keyword_12` + `theme_noon` + `notice_12` | ✅ 成功 | 12:00:38 `Keyword '专注' executed by Timer` → 12:01:29 `Playback started` |
| 12-22 13:00 | `keyword_13` + `theme_afternoon` | ✅ 成功 | 13:00:59 `Playback started` |
| 12-22 14:00 | `radio_14` | ✅ 成功 | 14:00:18 `Playback started: mode=radio, song=Second Date` |
| **12-22 15:00** | **`keyword_15`（/keyword run 雷达）** | ✅ **成功** | 15:00:00 触发 → 15:00:01 `Keyword '雷达' executed by Timer` → 15:00:36 `Playback started: mode=playlist, requester=Timer`（详见 patrol §5 run69-P2） |
| 12-22 16:00 | `radio_16`（/radio guess） | ✅ 成功 | 16:00:24 `Playback started: mode=radio, song=猜你喜欢` |
| 12-22 17:00 | `radio_17`（/radio daily） | ✅ 成功 | 17:01:22 `Playback started: mode=radio, song=面对面` |
| 12-22 18:00 | `keyword_18` | ✅ 成功 | 18:00:43 `Playback started` |
| 12-22 19:00 | `keyword_19` + `theme_home` | ✅ 成功 | 19:00:58 `Playback started` |
| 12-22 20:00 | `fav_20`（/fav） | ✅ 成功 | 20:00:38 `Playback started: mode=favorites` |
| 12-22 21:00 | `keyword_21` | ✅ 成功 | 21:01:32 `Playback started` |
| 12-22 22:00 | `keyword_22` | ✅ 成功 | 22:01:12 `Playback started` |
| 12-22 23:00 | `keyword_23_1` + `theme_sleep` + `timer_23` | ✅ 成功 | 23:00:02 `Keyword '助眠' executed by Timer` → 23:00:56 `Playback started` |
| **12-23 00:00** | `notice_0` + `keyword_0` | ⚠️ **人工暂停顺延** | 23:58:59 起 `!stop` 暂停；00:07:22 恢复时 `Timer notice_0/keyword_0 skipped backlog during pause, rescheduled to 2026-12-24 00:00:00` → **不是缺陷**（§3.1） |
| 12-23 01:00 | `theme_1` + `keyword_1` | ✅ 成功 | 01:00:06 `Keyword 'Lofi' executed by Timer` → 01:00:55 `Playback started: mode=singer` |
| 12-23 02:00 | `keyword_2` | ✅ 成功 | 02:00:44 `Playback started` |
| 12-23 03:00 | `keyword_3`（/playlist 官方 纯音乐） | ✅ 成功 | 03:01:01 `Playback started` |
| 12-23 04:00 | `keyword_4` | ✅ 成功 | 04:00:41 `Playback started` |
| 12-23 05:00 | `keyword_5` | ✅ 成功 | 05:00:44 `Playback started` |
| 12-23 06:00 | `playlist_6` | ✅ 成功 | 06:00:43 `Playback started` |
| 12-23 07:00 | `playlist_7` | ✅ 成功 | 07:00:44 `Playback started` |
| 12-23 08:00 | `playlist_8` | ✅ 成功 | 08:00:43 `Playback started` |
| 12-23 09:00 | `keyword_9` + `theme_morning` | ✅ 成功 | 09:00:01 `Keyword '舒缓' executed by Timer` → 09:00:52 `Playback started` |

**24h 内 24 个整点时隙：23 个成功、1 个因人工暂停顺延（12-23 00:00）、0 个功能失败。**

---

## 5. 业务健康核对（D 级 / 锁平衡）

| 项 | 24h 窗口（A 段） | 当前构建（C 段） | 判定 |
|---|---|---|---|
| `ui_lock` acquire/release 配平 | — | acquire **105** = release **105**；按 reason 逐项配平：event 33/33、command 22/22、chat_backfill 22/22、seat_expansion 13/13、seat_auto_invite 12/12、seat_inspect 2/2、seat_check 1/1 | 【已证实】**无未释放锁、无锁不平衡** |
| `Application stopped` | **0** | 0 | 【已证实】本轮两次部署均为硬切换，无优雅停止记录 |
| `logger 设置完成` | 4 | 2 | 【已证实】= 3 个构建 × 2 个 handler（SoulHandler/QQMusicHandler），与 3 次启动一致 |
| `Loaded 33 timers` / `Timer manager started` | 4 / 2 | 2 / 1 | 【已证实】与构建数一致 |
| `Traceback (most recent call last)` | **0** | **0** | 【已证实】24h 全窗口零 Traceback |
| `_on_driver_reinit`（成功） | 2 | 0 | 12-22 09:46（旧构建自愈）+ 12-23 00:07:33（旧构建恢复后） |
| `初始化 Appium Remote Driver 失败` | 4 | 0 | 全在 12-22 09:46（旧构建，同一事故） |
| `play_mode_key drift`（D 级核对） | 2（12-22 16:00:18 / 17:01:13） | 0 | 【已证实】旧构建各 1 次 |
| `room_name_in_dialog`（D 级核对） | 35 | 12 | 【已证实】D 级记录，非 W/E |
| `Online users count mismatch`（D 级核对） | 17 | 3 | 【已证实】D 级记录，非 W/E |
| `toggle_paused` / `paused by !stop` | 2 / 1 | 0 | 人工暂停（§3.1） |
| `_toggle` = 0 | 0 | 0 | 【已证实】未出现「切到展开失败」计数异常 |
| `chat.log` | 4 文件 1,440 行，**W=0 / E=0 / Traceback=0** | 同 | 【已证实】聊天日志无告警 |

---

## 6. 巡检脚本资源口径（AC-CONTENTION，来自 run65 DEFER）

**本轮显式列出的扫描对象（报告内可复现）：**

主日志（3 个，窗口内）：
- `../logs/UShareIPlay_2026-12-22_15-11-09.log`（478,592 B；含 12-22 09:20→15:11）
- `../logs/UShareIPlay_2026-12-23_00-25-43.log`（464,594 B；含 12-22 15:11→12-23 00:25:43）
- `../logs/UShareIPlay.log`（当前构建）

chat 日志（4 个）：`chat_2026-12-22_00-10-05.log`、`chat_2026-12-22_15-11-06.log`、`chat_2026-12-23_00-23-16.log`、`chat.log`

events（**3 个**，均为本轮构建归属所需）：
- `artifacts/20261222-002012-de498bfc/events.jsonl`（19,834,051 B，构建 `99e3e1f`）
- `artifacts/20261222-151235-84522bd7/events.jsonl`（9,815,799 B，构建 `ac66fe3`）
- `artifacts/20261223-002618-ed8e4114/events.jsonl`（11,937,311 B，构建 `8c066ab`）

**实测资源口径：**

| 脚本 | 文件数 | read_lines | read_bytes | 耗时 | self_maxrss |
|---|---|---|---|---|---|
| `/tmp/run73_an.py`（日志 + 签名聚合 + Timer 抽取） | 7 | 14,059 | 1,267,272 B（**1.21 MB**） | **0.8 s** | 12,844 KB（**12.5 MB**） |
| `/tmp/run73_ev.py`（events 流式统计） | 3 | 187,199 | 41,637,853 B（**39.7 MB**） | **8.3 s** | 38,224 KB（**37.3 MB**） |
| `/tmp/run73_ready.py`（非就绪连续段分析，只重扫同 3 个 events 目录） | 3 | ≈187,199 | ≈39.7 MB | ≈8 s | ≈37 MB |

**纪律声明：**
- **未**执行 `glob artifacts/2026*` 全量内容扫描；对 `artifacts/` 只做了两件低成本事：`ls -1dt artifacts/2026* | head -30`（**只列目录名**）与目录**计数**（1,455 个）。历史 run 目录的内容一律未读取。
- events 采用逐行 `json.loads` 流式处理，**未把全部事件读进内存**；内存口径如上表 `maxrss`。
- 执行窗口 09:2x–09:4x，属低负载窗口，与远端恢复窗口无重叠（本轮无恢复动作）。
- 参考对照：run71 同口径为 17 文件 / 37.5 MB / 4.8 s / maxrss 20.9 MB —— 本轮规模相当。

---

## 7. 遗留物与「不该出现的东西」核对

| 对象 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 远端 `?? 200` / `?? 260` / `?? 300` | 保持原样 | 4 次快照恒定 | ✅ 未变 |
| `config.local.yaml` | 保持原样 | sha `9e6b40bd…` / 2,312 B / mtime 12-21 23:57:30（4 次一致） | ✅ 未变 |
| `data/room_state.json` | 保持原样 | sha `71a68c27…` / 27 B / mtime 12-22 23:23:53（4 次一致） | ✅ 未变 |
| `git tag --points-at HEAD` | 无输出（CI 未打 tag） | 无输出 | ✅ 记录，**未造 tag** |
| 远端源码/配置/脚本 | 不改 | 本轮只读；新增文件全部在 `/tmp/run73_*` | ✅ 未改 |
| 历史 `/tmp/run5x_*`…`run72_*` | 不覆盖/不删除 | 未触碰 | ✅ 未触碰 |
| `artifacts/` 目录数 | 不异常膨胀 | 1,455（最新 3 个为 12-22 00:20 / 12-22 15:12 / 12-23 00:26，均为已知部署对应 run） | ✅ 无异常 |

---

## 8. 健康检查结论

**远端健康，无需恢复。** 判定要点：

1. 【已证实】当前构建 `8c066ab`（#620）已部署并持续运行 9h06m，进程未重启。
2. 【已证实】Appium 已连续运行 1 天 09:16（自 12-22 00:13:50，跨两次部署未重启），`/status` HTTP 200 `ready:true` v2.13.1。
3. 【已证实】看门狗子进程 `134341` 持续轮转（`sleep 30`），**稳态零输出**，未触发任何修复；adb 恒为 `emulator-5554` + 恰好一条手机 transport，探活全通。
4. 【已证实】12-23 00:26 的重启是**部署切换**（提交 00:25:44 → 日志轮转 00:25:43 → 新进程 00:26:15），无 Traceback、无优雅停止标记，停机窗口 32s（不超 300s 阈值）。
5. 【已证实】12-23 00:00 整点 Timer 未触发系**人工 `!stop` 暂停**（23:58:59–00:07:22）导致的按设计顺延，非缺陷。
6. 【已证实】24h 主日志 / chat.log **零 Traceback**；`ui_lock` 105/105 全配平；24 个整点时隙 23 成功 + 1 暂停顺延 + 0 功能失败。
7. 【已证实】巡检脚本资源有界（峰值 maxrss 37.3 MB，39.7 MB 流式扫描 8.3 s），未做全量 artifacts 内容扫描。

→ 健康检查侧无必修项。日志复核与遗留项逐条结论见 [run73-patrol-report.md](./run73-patrol-report.md)。
