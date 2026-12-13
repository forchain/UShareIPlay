# run31 巡检第一步：健康检查（只读取证；分析期间发生 #584 部署重启）

- 主控 task：`task_3df125a23802`；dispatch：`ctx_485108fb1bab`；轮次：run31。
- 时间基准：远端 `2026-12-14 00:06:23 CST`（`date +%Z` = `CST`，UTC+08:00）。本轮共取三次快照 A/B/C（00:06:23 / 00:12:09 / 00:16:31）并做一次实时复查（00:16:49）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未改远端仓库文件（含 `appium.sh`）、未 reset/checkout/stash/clean/`git pull`、未向 `w1:p1`/`w1:pB` 注入任何文本**。
- 远端仓库：分支 `main`。分析起点 HEAD `cf8fed78`（#581）；**分析期间部署为 `768ec45c`（#584）**，详见 §5。
- 分档沿用 run24–run30：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| Appium | **健康，全程未重启** | 快照 A/B/C 三次 `GET http://127.0.0.1:4723/status` 均 HTTP **200**、`{"value":{"ready":true,…,build":{"version":"2.13.1"}}}`；进程 `1550347`(`/bin/bash ./appium.sh`)/`1550357`(`node …/appium`) 三次均为 `22:26:16` 启动，未变。 |
| adb | **online，两台均 `device`** | 三次快照一致：`emulator-5554 device …`、`goldens-galaxy-note9.tail70818.ts.net:5555 device …`；无 offline/unauthorized。 |
| SharePlay 进程（快照 A） | #581，存活但**被 `!stop` 暂停** | `1550459 bash ./run.sh` @22:26:35、`1550483 uv run ushareiplay` @22:26:36、`1550486 python …ushareiplay` @22:26:36；`22:29:22 toggle_paused paused:True` 后日志停在 `22:29:31`。 |
| **分析期间部署** | **是，PR #584 已合并并重启** | `git log` → HEAD `768ec45c fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出 (#584)`；新进程 `1568415`/`1568440`/`1568443` @`00:10:45/46`；新日志首行 `00:10:58`；Appium 未随之重启（同 PID）。 |
| SharePlay 进程（当前） | **#584，运行中（未暂停）** | 快照 C(00:16:31) 同一组新 PID；当前 `UShareIPlay.log` `grep toggle_paused/paused by/Application stopped` = 空；`[W]/[E]/Traceback` 计数 = 0；末记录 `00:12:40 [I]execute_command_messages - 1/1 commands processed`（实时复查 00:16:49 时静默 255s，<300s 阈值）。 |
| 是否触发停机恢复 | **否** | A 段服务是「暂停」不是「停机」；进程一直存活；本轮未在 `w1:p1`/`w1:pB` 下发任何命令。 |
| 本轮是否动进程/改文件 | **否** | 仅只读；远端仅新增 `/tmp` 只读脚本与输出。 |

> 一句话：**分析起点服务进程健康但被人为 `!stop` 暂停（22:29:22 起）；分析期间部署 worker 完成 #584 squash 合并（HEAD `768ec45c`）并在 00:10:45 重启服务，新构建 #584 当前正在运行、Appium 200/ready、adb 两台 `device`、日志已推进且无 W/E/TB。本轮未做任何恢复动作。**

---

## 1. 面板清单（`pane list`，00:04 取，与 run29/run30 一致）

| 面板 | 标题 / 用途 | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（Appium，**未下发命令**） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `./run.sh`（SharePlay 服务，**未下发命令**，仅 `pane read`） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` | 仓库 shell（快照脚本在此执行；**本 pane 分析期间同时被部署 worker 使用**，见 §5 备注） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pA` / `w1:pC` | logs shell（日志分析在 `w1:pC`） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db` | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | `ChainerTrader`（不使用） | `/home/tony/github.com/forchain/ChainerTrader` |

---

## 2. 三次稳定性快照（只读，`w1:p9`）

### 2.1 快照 A（`2026-12-14 00:06:23 CST`，分析起点）

```text
HBSTART
2026-12-14 00:06:23 CST
HEAD=cf8fed78 fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1550347 Sun Dec 13 22:26:16 2026 /bin/bash ./appium.sh
1550357 Sun Dec 13 22:26:16 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1550459 Sun Dec 13 22:26:35 2026 bash ./run.sh
1550483 Sun Dec 13 22:26:36 2026 uv run ushareiplay
1550486 Sun Dec 13 22:26:36 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 …/bin/ushareiplay
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB: emulator-5554 device … ; goldens-galaxy-note9.tail70818.ts.net:5555 device …
LOGSTAT 2026-12-13 22:29:31.430317740 +0800 19298
LOGTAIL … 12-13 22:29:30 [W]handle:84 - Failed to find greet button
        12-13 22:29:30 [I]pause:60 - Timer manager paused
        12-13 22:29:31 [I]_route_text:422 - console message added to queue: /pack redeem
HBSEND
```

要点：HEAD 仍为 #581；进程为 `22:26:16/22:26:35` 启动的一代；日志自 `22:29:31` 起未再增长，根因是 `22:29:22` 的 `!stop` 暂停（见 §3），**不是宕机**。暂停的直接证据是 `22:29:22 [C]toggle_paused:285 - paused: True` 与 `22:29:30 [I]pause:60 - Timer manager paused`；快照时末行恰好是一次 `/pack redeem` 入队，**尚未打印字面量 `runtime is paused by !stop`**（该行由下一轮 `_process_events_once` 在暂停状态下补打，进程随即被部署替换，故本片段未出现）。

### 2.2 快照 B（`2026-12-14 00:12:09 CST`，部署后）

```text
HBSTART
2026-12-14 00:12:09 CST
HEAD=768ec45c fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出 (#584)
GIT_STATUS_BEGIN
 M appium.sh
?? 260
?? 300
GIT_STATUS_END
GIT_LOG
768ec45c fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出 (#584)
149e1f4f docs: 采纳 #582 根因并展开 run30 修复计划
1caf1550 docs: 归档 run30 巡检健康与复核报告
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1550347 Sun Dec 13 22:26:16 2026 /bin/bash ./appium.sh           ← Appium 未重启
1550357 Sun Dec 13 22:26:16 2026 node …/appium
1568415 Mon Dec 14 00:10:45 2026 bash ./run.sh                  ← 新服务进程
1568440 Mon Dec 14 00:10:46 2026 uv run ushareiplay
1568443 Mon Dec 14 00:10:46 2026 …/python3 …/bin/ushareiplay
1568495 Mon Dec 14 00:10:50 2026 adb -P 5037 -s goldens-galaxy-note9…:5555 shell am instrument …UiAutomator2
PROCS_END
APPIUM_CODE=200 ready:true
ADB: emulator-5554 device ; goldens-galaxy-note9…:5555 device
LOGSTAT 2026-12-14 00:12:07 … 10515
LOGTAIL 12-14 00:12:06 [D]acquire:95 [ui_lock] acquired: command:seat
        12-14 00:12:07 [I]expand:349 Expanded seat panel
HBSEND
```

### 2.3 快照 C（`2026-12-14 00:16:31 CST`，分析结束前）

- 与快照 B **同一组 PID**：Appium `1550347/1550357` @22:26:16；服务 `1568415/1568440/1568443` @00:10:45/46。**无二次重启**。
- `APPIUM_CODE=200`、adb 两台 `device` 全部复现。
- `UShareIPlay.log` size `10515 → 13018`、mtime `00:12:07 → 00:12:40`（日志推进）；末段为一次 `command:seat` 完整收尾：`Collapsed seat panel` → `[ui_lock] released: command:seat` → `1/1 commands processed`。
- `git status` 仍为 ` M appium.sh` + `?? 260` + `?? 300`（后两者见 §5 备注）。

### 2.4 实时复查（`2026-12-14 00:16:49 CST`）

```text
NOW=2026-12-14 00:16:49 CST
--STAT--  2026-12-14 00:12:40 … 13018          （距实时检查 255s，<300s）
--TAIL4-- 12-14 00:12:40 [D]acquire:101 - [ui_lock] released: command:seat
          12-14 00:12:40 [I]send_screen_message:63 - … Failed to apply for seat …
          12-14 00:12:40 [I]execute_command_messages:439 - 1/1 commands processed
--PAUSE-- （空：无 toggle_paused / paused by !stop / Application stopped）
--ERR--   0                                    （当前构建日志 [W]/[E]/Traceback = 0）
```

→ **当前 #584 服务 alive、running、未暂停，仅处于低活跃静默（255s < 300s 正常阈值）；Appium 200、adb 两台 device。** 静默未达 gaps>300 判据，非异常。

---

## 3. 运行态与 pause 历史（【已证实】，取自 `UShareIPlay*.log`）

24h 窗口内（截至 00:06:23）的 `_console_input` / `toggle_paused` 记录：

```text
19:56:32 !stop → paused:True     19:56:35 !stop → paused:False
20:00:12 !stop → paused:True     20:45:16 !stop → paused:False   （恢复；暂停约 45min）
20:46:58 !stop → paused:True     20:58:15 !stop → paused:False   （恢复）
21:01:27 !stop → paused:True     21:01:30 !stop → paused:False   （3s 往返）
21:21:46 !stop → paused:True     21:21:50 !stop → paused:False   （4s 往返）
22:29:22 !stop → paused:True     （此后一直暂停，直到 00:10:45 部署重启把进程替换掉）
```

- 分析起点（00:06）服务即处于 `22:29:22` 起的暂停态；`w1:p9` 快照证明是「进程存活 + 事件循环暂停」，**不是停机**。
- 该暂停一直持续到部署重启（00:10:45），期间日志静默 `22:29:31 → 00:12:07`（约 1h42m）。这一段是**人为暂停**，不计入停机。
- 按任务铁律：**未自行发 `!stop`/`!start`**；暂停态只记录并给操作建议（见 §6）。

---

## 4. 恢复判定（按任务 §1 逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| SharePlay 进程是否不存在？ | `bash ./run.sh` / `uv run ushareiplay` / `python …ushareiplay` 三件套自 `22:26:35/36` 存活（快照 A），后于 `00:10:45/46` 被部署替换为新一代 | **不是停机**（暂停态）；未做恢复 |
| Appium 是否在跑？ | `/status` 三次均 200/ready；Appium 两进程自 `22:26:16` 存活 | **在跑**；未在 `w1:p1` 下发 `./appium.sh` |
| Appium 正常但 SharePlay 停？ | SharePlay 三进程存活 | **未停**；未在 `w1:pB` 下发 `./run.sh` |
| adb 链路单独验证 | `adb devices -l` 两台均 `device`（A/B/C 一致） | 正向旁证；不触发恢复 |
| 部署重启算什么？ | 冻结 worker 的 #584 部署（HEAD/进程/日志三方一致） | **计划内分段边界**，非故障；见 §5 |

**结论（【已证实】）：本轮未触发任何恢复动作。** 没有在 `w1:p1`/`w1:pB` 下发命令，没有 kill/启动任何进程，也没有解除或施加 `!stop`。

---

## 5. 分析期间状态变化：PR #584 部署重启（【已证实】）

这是本轮与 run29/run30 最大的不同：**分析窗口内发生了新构建部署**。

| 时间（CST） | 事件 | 证据 |
|---|---|---|
| 12-13 22:01:04–22:02:06 | 旧 #581 进程因 **Appium/设备链路丢失** 连续 35 次 `_init_driver` 失败 | `_init_driver:428 - 初始化 Appium Remote Driver 失败: … Unable to find an active device or emulator with OS 10. The following are available: emulator-5554 (13)`（Note9/Android10 掉线，仅剩 Android13 模拟器） |
| 12-13 22:02:07–08 | `Appium 连接检测失败（Connection refused）` → `Application stopped` | 22-02-08 日志末段 |
| 12-13 22:02:08 → 22:26:54 | **停机 1486s（≈24m46s）** | 无日志 |
| 12-13 22:26:16 | Appium 重启（新 PID `1550347/1550357`） | 快照 A |
| 12-13 22:26:54 | #581 服务重启（新 PID `1550459…`），仅运行 ~2.5min | `logger 设置完成` @22:26:54 |
| 12-13 22:29:22 | 操作员 `!stop` → 暂停；日志停在 22:29:31 | 快照 A |
| **12-14 00:09:15** | **PR #584 合并**（merge commit `768ec45c`） | `gh pr view 584`：MERGED，mergedAt 2026-12-13T16:09:15Z |
| **12-14 00:10:45/46** | **部署重启：新服务进程 `1568415/1568440/1568443`**；旧暂停进程被替换（Appium 未重启） | 快照 B/C |
| 12-14 00:10:58 | #584 首个日志行 `logger 设置完成: SoulHandler` | 新 `UShareIPlay.log` 首行 |
| 12-14 00:12:40 | #584 完成首次 `command:seat`（`1/1 commands processed`）；此后静默 | 快照 C + 实时复查 |
| 12-14 00:13:46 | #582 被关闭（COMPLETED） | `gh issue view 582` |

- **代码生效校验【已证实】**：远端 `runtime_services.py` 含 `has_pending_input`(264)、`route_pending_input`(277)；`event_manager.py:628-630` 在事件批次内调用二者。即 #584 的三层修复（输入检查点 / 队列优先 / 长流程让出）确已进入运行代码。
- **备注（不可归因于本轮巡检）**：`git status` 出现两个未跟踪文件 `?? 260`、`?? 300`，经查为 **curl 的 Netscape cookie 文件**（各 131B，`Dec 14 00:11/00:12`），系部署/他人操作的副产物；本轮**未创建、未修改、未删除**它们，也未触碰历史遗留的 ` M appium.sh`。
- **备注（pane 共享）**：`w1:p9` 在分析期间也承载了部署 worker 的只读/部署命令；本报告只采信自己脚本输出（`/tmp/snap31*.out`、`/tmp/an31*.out`）与 `pane list`。

---

## 6. 操作建议（仅建议，不执行）

1. **当前无需恢复**：#584 运行中、Appium 200、adb 两台 device。若后续巡检发现日志静默 > 300s 且 `grep 'paused by !stop'` 命中，则为人为暂停，应由操作员决定是否 `!stop` 恢复，巡检方不代发。
2. **P2 可用性（见巡检报告 N2）**：24h 内两段停机（`16:35:01→19:54:07` 3h19m、`22:02:08→22:26:54` 24m46s）均由外部 Appium/设备链路（Note9/Android10 掉线、`adbExec` 超时）触发，进程退出后无守护自动拉起。建议运维层加 systemd/supervisor 或外部探活+自动拉起（不属代码修复范围）。
3. `?? 260`/`?? 300` 为 curl cookie 文件，建议运维清理以免污染 `git status`（本轮未处理）。

---

## 7. 日志路径与轮转（沿用 run30 修正）

- 实际日志目录是仓库**同级**的 `/home/tony/github.com/forchain/logs`（仓库内 `logs/` 是空陈旧目录）。
- 记录口径：`^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\](.*)$`（UShareIPlay 日志 `]` 后无空格）；chat 为 `]` 后有空格。
- 本轮窗口相关文件（`mtime ≥ 12-12 20:00`）：
  `UShareIPlay_2026-12-13_01-26-17.log`、`…_16-08-04.log`、`…_16-35-01.log`、`…_19-57-06.log`、`…_22-02-08.log`、`…_22-29-31.log`（部署时由旧 `UShareIPlay.log` 轮转而来，即 22:26:54→22:29:31 的暂停片）、`UShareIPlay.log`（#584，00:10:58 起）。
- **旧 2025 年同名轮转文件会污染「按 MM-DD 硬拼 2026」的解析**；本轮用 **mtime 过滤**（只读近期文件）避免跨年同日期误计（详见巡检报告 §1）。

---

## 8. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| #584 的回归健康度 | 【未验证】 | 新构建自 `00:10:58` 起仅约 1m42s 活跃记录（至 00:12:40），无 W/E/TB；样本远不足以判定回归，需下一轮 soak 继续观察。 |
| P2 的触发根因（设备侧） | 【推断】 | 日志证明 Appium 端「找不到 OS 10 设备、只剩 emulator-5554(13)」，即 Note9 掉线；但无设备侧 adb/Tailscale 日志，`adbExec`/链路层的直接证据缺失。 |
| 22:01 的 35 次重试由哪段循环驱动、是否有退避 | 【未验证】 | 现象【已证实】（22:01:04–22:02:06，间隔约 2s）；代码路径未逐行核对。 |
| `!stop` 的发出者与意图 | 【推断】 | 日志只证明是控制台 `[C]_console_input`；无法判断谁/为何。 |
| 暂停期间是否会自动恢复 | 【未验证】 | 无自动恢复机制；本轮 22:29 的暂停最终由部署重启被动解除。 |
| Appium 进程守护 | 【未验证】 | `appium.sh` 前台启动，无 systemd/supervisor。 |

---

## 9. 本轮实际执行过的远端命令（只读）

全部经 `herdr --machine ushare-play-103 pane run/read`；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**。

```text
herdr ... pane list
herdr ... pane run w1:p9  "echo <b64>|base64 -d > /tmp/snap31.sh && bash /tmp/snap31.sh > /tmp/snap31a.out 2>&1"
herdr ... pane run w1:p9  "bash /tmp/snap31.sh > /tmp/snap31b.out 2>&1"   （部署后）
herdr ... pane run w1:p9  "bash /tmp/snap31.sh > /tmp/snap31c.out 2>&1"   （结束前）
herdr ... pane run w1:p9  "grep -n 'route_pending_input|has_pending_input' runtime_services.py event_manager.py"
herdr ... pane run w1:p9  "ls -l 260 300; file 260 300; head -c 200 260 300; git status --porcelain"
herdr ... pane run w1:pC  "python3 /tmp/bounds31.py"、"/tmp/an31.py"、"/tmp/an31b.py"、"/tmp/an31c.py"
herdr ... pane run w1:pC  "date/stat/tail/grep toggle_paused|paused by|Application stopped|Traceback"
```

远端 `/tmp` 只读分析文件：`/tmp/snap31.sh`、`snap31a/b/c.out`、`appium_body31.json`、`bounds31.py`、`an31.py`、`an31b.py`、`an31c.py` 及各自 `.out`。

## 10. 未做的事（约束）

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留），未 reset/checkout/stash/clean/`git pull`；未创建/删除 `260`、`300`。
- 未重启 Appium / SharePlay；未向 `w1:p1`/`w1:pB` 注入任何文本或命令；未执行 `!stop`/`!start`/`/skip`。
- 未改代码、未提交、未部署、未建/合/关 PR、未关 issue；两份报告仅落盘到本地 `docs/patrol/`，未 commit/push。
