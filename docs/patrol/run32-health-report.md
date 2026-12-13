# run32 巡检第一步：健康检查（只读取证；本轮无部署、无恢复动作）

- 主控 task：`task_916a61ca8d3b`；dispatch：`ctx_de7754116a89`；轮次：run32。
- 时间基准：远端 `2026-12-14 05:17:16 CST`（快照 A）→ `2026-12-14 05:22:09 CST`（快照 C，日志 mtime）→ `2026-12-14 05:24:22 CST`（收尾复核 `date`）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未改远端仓库文件（含 `appium.sh`）、未 reset/checkout/stash/clean/`git pull`、未向 `w1:p1`/`w1:pB` 注入任何文本**。
- 远端仓库：分支 `main`，HEAD `768ec45c`（#584）；`git status --short` = ` M appium.sh` + `?? 260` + `?? 300`（历史遗留，本轮未触碰）。
- 分档沿用 run24–run31：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| Appium | **健康，未重启** | 快照 A/C 两次 `GET http://127.0.0.1:4723/status` 均 HTTP **200**、`{"value":{"ready":true,…,build":{"version":"2.13.1"}}}`；进程 `1550347`(`/bin/bash ./appium.sh`)/`1550357`(`node …/appium`) 均起于 `12-13 22:26:16`，间隔 5h 未变。 |
| adb | **online，两台均 `device`** | 快照 A/C 一致：`emulator-5554 device …`、`goldens-galaxy-note9.tail70818.ts.net:5555 device …`；无 offline/unauthorized。 |
| SharePlay 进程 | **#584，运行中，未暂停** | 服务三件套 `1568415 bash ./run.sh` @`00:10:45`、`1568440 uv run ushareiplay` @`00:10:46`、`1568443 python …ushareiplay` @`00:10:46`；A/C 同组 PID。主日志 `UShareIPlay.log` 末记录 `05:22:09`（距收尾复核 `05:24:22` 仅 133s，<300s）；`grep toggle_paused/paused by !stop/Application stopped` 在当前日志为空。 |
| 是否触发停机恢复 | **否** | Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 `00:10:45/46` 存活；本轮未在 `w1:p1`/`w1:pB` 下发任何命令，未 kill/启动任何进程，未施加或解除 `!stop`。 |
| 分析期间状态变化 | **无重启、无部署；日志持续推进；发现一个新的整点周期性 WARNING** | 日志 size `86590 → 87294`、records `906 → 912`、mtime `05:14:52 → 05:22:09`；Appium/服务 PID 完全不变。`#584` 段在 `03:00/04:00/05:00` 连续三次 `playlist` 被歌单守护拒绝并触发重试 WARNING（详见巡检报告 P4）。 |
| 本轮是否动进程/改文件 | **否** | 仅只读；远端仅在 `/tmp` 新增只读脚本与输出。 |

> 一句话：**远端 #584 已连续运行约 5h（00:10:58 起未重启），Appium 200/ready、adb 两台 `device`、日志持续推进且 E=0/TB=0；本轮未做任何恢复动作。分析期间唯一新发现是每小时整点 `playlist` 被歌单守护拒绝后仍触发一次无效重试与 WARNING（3h 连续），属既有重试分类缺陷，不影响服务可用性。**

---

## 1. 面板清单（`pane list`，05:17 取，与 run29–run31 一致）

| 面板 | 标题 / 用途 | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（Appium，**未下发命令**） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `cd … && bash ./run.sh`（SharePlay 服务，**未下发命令**，仅只读快照脚本经 `w1:p9`） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` | 仓库 shell（快照/分析脚本在此执行） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pA` / `w1:pC` | logs shell（日志目录） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db …`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（不使用） | `/home/tony/github.com/forchain/ChainerTrader` |

> 备注：`w1:pC` 在读取时 viewport 被滚到历史位置（`offset_from_bottom = max`），`pane read` 返回的是旧屏内容；因此本轮所有分析输出改写为文件后统一在位于底部的 `w1:p9` 读取。未对任何 pane 执行 focus/scroll 操作。

---

## 2. 两次稳定性快照（只读，`w1:p9`）

### 2.1 快照 A（`2026-12-14 05:17:16 CST`）

```text
HBSTART
2026-12-14 05:17:16 CST
HEAD=768ec45c fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出 (#584)
GIT_STATUS_BEGIN
 M appium.sh
?? 260
?? 300
GIT_STATUS_END
GIT_LOG_BEGIN
768ec45c fix(run30): 控制台命令在事件边界入队、优先执行并在长流程步骤处让出 (#584)
149e1f4f docs: 采纳 #582 根因并展开 run30 修复计划
1caf1550 docs: 归档 run30 巡检健康与复核报告
GIT_LOG_END
PROCS_BEGIN
    PID                  STARTED COMMAND
1550347 Sun Dec 13 22:26:16 2026 /bin/bash ./appium.sh
1550357 Sun Dec 13 22:26:16 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1568415 Mon Dec 14 00:10:45 2026 bash ./run.sh
1568440 Mon Dec 14 00:10:46 2026 uv run ushareiplay
1568443 Mon Dec 14 00:10:46 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 …/bin/ushareiplay
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
ADB_END
LOGSTAT
2026-12-14 05:14:52.705426411 +0800 86590
LOGTAIL_BEGIN
12-14 05:00:05 [I]execute_command_messages:439 - 1/1 commands processed
12-14 05:04:58 [I]send_playing_message:123 - Hidden "Afloat Again - mell-ø/Ambulo • Afloat Again 2020-03-15"
12-14 05:06:45 [I]send_playing_message:123 - Hidden "Torii - FatB • 2 Am. Study Session 2020-03-31"
12-14 05:08:36 [I]send_playing_message:123 - Hidden "Mornin' - Nino Tempo • Tenor Saxophone 2009-04-14"
12-14 05:12:19 [I]send_playing_message:123 - Hidden "28th Of May - Hoogway • Equation Of Time 2022-08-22"
12-14 05:14:52 [I]send_playing_message:123 - Hidden "Gloomy Sunday - Billie Holiday • Billie Holiday 2015-03-30"
LOGTAIL_END
LOGCOUNTS
records=906 D=326 I=570 W=3 E=0 C=7 TB=0
PAUSE_GREP
（空）
HBSEND
```

### 2.2 快照 C（`2026-12-14 05:22:09 CST`，收尾前）

```text
HEAD=768ec45c fix(run30): … (#584)
GIT_STATUS_BEGIN
 M appium.sh
?? 260
?? 300
GIT_STATUS_END
PROCS_BEGIN
1550347 Sun Dec 13 22:26:16 2026 /bin/bash ./appium.sh      ← Appium 未重启
1550357 Sun Dec 13 22:26:16 2026 node …/appium
1568415 Mon Dec 14 00:10:45 2026 bash ./run.sh             ← 服务未重启
1568440 Mon Dec 14 00:10:46 2026 uv run ushareiplay
1568443 Mon Dec 14 00:10:46 2026 …/python3 …/bin/ushareiplay
PROCS_END
APPIUM_CODE=200 ready:true build 2.13.1
ADB: emulator-5554 device ; goldens-galaxy-note9…:5555 device
LOGSTAT 2026-12-14 05:22:09 … 87294
LOGTAIL
12-14 05:17:55 [I]_is_old_song:365 - Skipping old song (1998-07-16 < 2000-01-01): 彼女に言って …
12-14 05:17:55 [I]skip_song:207 - Attempting to skip current song
12-14 05:17:56 [I]skip_song:213 - Skipped 彼女に言って (Diz A Ela) by 小野丽莎 (小野リサ)
12-14 05:17:56 [I]handle_song_quality_check:414 - Skipped low quality song: 彼女に言って (Diz A Ela)
12-14 05:17:58 [I]send_playing_message:123 - Hidden "アイ・ウィッシュ・ユー・ラヴ …"
12-14 05:22:09 [I]send_playing_message:123 - Hidden "hope - Bcalm/Purrple Cat • Elements 2021-09-07"
LOGCOUNTS records=912 D=326 I=576 W=3 E=0 C=7 TB=0
PAUSE_GREP（空）
```

### 2.3 收尾复核（`2026-12-14 05:24:22 CST`）

- `date` 返回 `2026-12-14 05:24:22 CST`；最后一条日志 `05:22:09`，静默 133s（<300s 正常阈值）。
- 与快照 A 相比：**PID 完全一致，无二次重启**；日志 records `906 → 912`（新增 6 条，含 `05:17:55` 的按年龄自动切歌）。

### 2.4 稳定性结论（【已证实】）

- Appium `1550347/1550357` 自 `12-13 22:26:16`、服务 `1568415/1568440/1568443` 自 `12-14 00:10:45/46`，两次快照与收尾复核三次一致。
- `/status` 两次均 200/ready；`adb devices -l` 两次两台均 `device`。
- 当前 `#584` 日志 `W=3 / E=0 / Traceback=0`；3 条 W 全部是同一整点 `playlist` 保护拒绝的重试告警（见巡检报告 §4.4），不是进程/设备故障。

---

## 3. 运行态与 pause 历史（【已证实】，24h 窗口内）

```text
19:56:32 !stop → paused:True     19:56:35 !stop → paused:False
20:00:12 !stop → paused:True     20:00:35 Stopping event processing: runtime is paused by !stop
20:45:16 !stop → paused:False
20:46:58 !stop → paused:True     20:47:06 Stopping event processing: runtime is paused by !stop
20:58:15 !stop → paused:False
21:01:27 !stop → paused:True     21:01:30 !stop → paused:False   （3s 往返）
21:21:46 !stop → paused:True     21:21:50 !stop → paused:False   （4s 往返）
22:29:22 !stop → paused:True     （此后一直暂停，直到 00:10:45 部署重启替换进程）
```

- `#584` 当前日志（`00:10:58` 起）**没有任何 `!stop` / `toggle_paused` / `paused by !stop` / `Application stopped`**；服务自部署起持续运行。
- 24h 内停机只有两段（`16:35:01→19:54:07`、`22:02:08→22:26:54`）与一次计划内部署重启（`19:57:06→19:57:47`），均发生在 `#584` 部署之前；`#584` 段无停机。

---

## 4. 恢复判定（按任务 §2 顺序逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| SharePlay 进程是否不存在？ | `bash ./run.sh` / `uv run ushareiplay` / `python …ushareiplay` 三件套自 `00:10:45/46` 存活，快照 A/C 一致 | **在运行**；未触发恢复 |
| Appium 是否在跑？ | `/status` 两次 200/ready；`1550347/1550357` 自 `22:26:16` 存活 | **在跑**；未在 `w1:p1` 下发 `./appium.sh` |
| Appium 正常但 SharePlay 停？ | SharePlay 三进程存活且日志推进到 `05:22:09` | **未停**；未在 `w1:pB` 下发 `./run.sh` |
| adb 链路单独验证 | `adb devices -l` 两台均 `device`（A/C 一致） | 正向旁证；不触发恢复 |
| 是否处于 `!stop` 暂停？ | 当前日志 `grep toggle_paused/paused by !stop` = 空；末记录为播放活动 | **未暂停** |

**结论（【已证实】）：本轮未触发任何恢复动作。** 未在 `w1:p1`/`w1:pB` 下发命令，未 kill/启动进程，未施加或解除 `!stop`。

---

## 5. 分析期间状态变化（本轮：无部署、无重启）

| 时间（CST） | 事件 | 证据 |
|---|---|---|
| 12-14 00:10:58 | `#584` 启动（`logger 设置完成: SoulHandler/QQMusicHandler`） | 当前日志首行 |
| 01:00 / 02:00 | Timer 整点 `playlist` 正常执行（`Playback started`） | `01:00:58` / `02:00:41` |
| 02:15:55 / 02:16:59 | 用户 **Macaron** 主动切歌单，`player_name = Macaron` | `player_name:71` / `current_playlist_name:80` |
| **03:00:01 / 04:00:05 / 05:00:04** | Timer 整点 `playlist` 被歌单守护拒绝（`Macaron 正在播放歌单，请等待`），随后 `retrying (1/1)` 再次被拒 → 每小时 1 条 W | `execute:344` / `execute:259`（每条整点 3 行） |
| 05:17:55 | 按歌曲年龄自动切歌（`Skipped old song`），服务活跃 | 快照 C |
| 05:22:09 | 最后一条 `send_playing_message`；此后至收尾复核静默 133s | 快照 C / `date` |

- **无部署、无进程替换**：HEAD、PID、启动时间在 A/C 完全一致；与 run31「分析期间部署 #584」不同。
- **代码生效校验【已证实】**：远端运行树存在 `runtime_services.py:141`（drain 前检查）、`:264 has_pending_input`、`:277 route_pending_input`，以及 `event_manager.py:628-630` 的让出逻辑，与 #584 修复一致。
- **新发现（P4）**：`03:00/04:00/05:00` 连续三次整点 `playlist` 被 `PlaylistGuard` 拒绝并重试。机制与判定详见 [run32-patrol-report.md](./run32-patrol-report.md) §4.4 / §6 P4。

---

## 6. 操作建议（仅建议，不执行）

1. **当前无需恢复**：服务运行中、Appium 200、adb 两台 `device`、日志持续推进；非暂停态。
2. **P4 处置**：歌单守护的拒绝行为本身是**设计内且已有测试覆盖**（见巡检报告 §4.4），不建议改守护规则；建议只修复「策略拒绝被当作瞬时失败而重试并打 WARNING」的重试分类（落在 `command/use_cases.py:257` + `playback/domain.py:198-201`）。
3. **P2/N2 可用性**：24h 内两段停机（`16:35:01→19:54:07` 3h19m、`22:02:08→22:26:54` 24m46s）均由外部 Appium/设备链路触发，进程退出后无守护自动拉起；建议运维层加 systemd/supervisor 或外部探活（不属代码修复范围）。
4. `?? 260`/`?? 300` 仍是 curl Netscape cookie 文件（历史遗留），建议运维清理，本轮未处理。

---

## 7. 日志路径与轮转（沿用 run30/run31）

- 实际日志目录是仓库**同级**的 `/home/tony/github.com/forchain/logs`（仓库内 `logs/` 是空陈旧目录）。
- 记录口径：`^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\](.*)$`（UShareIPlay 日志 `]` 后**无空格**）；chat 为 `]` 后**有空格**。
- 本轮窗口相关文件（`mtime ≥ 12-13 05:17`）：
  `UShareIPlay_2026-12-13_16-08-04.log`、`…_16-35-01.log`、`…_19-57-06.log`、`…_22-02-08.log`、`…_22-29-31.log`、`UShareIPlay.log`。
- **旧 2025 年同名轮转文件会污染「按 MM-DD 硬拼 2026」的解析**；本轮用 **mtime 过滤**（只读 `mtime ≥ 分析起点 - 24h`）后再用时间戳裁剪（详见巡检报告 §1）。

---

## 8. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| `#584` 人工验收三项（真机时延 <30s、取消/让位后不落库） | 【未验证】 | `#584` 段无任何操作员控制台命令（`_console_input` = 0），无法测 `/skip` 入队时延或让位后落库行为；需一次真实人工 `/skip`。 |
| P2 的触发根因（设备侧） | 【推断】 | 日志证明 Appium 端 Note9(Android10) 掉线 / `adbExec` 超时；缺设备侧 adb/Tailscale 日志。 |
| `!stop` 的发出者与意图、暂停是否自动恢复 | 【推断】/【未验证】 | 日志只证明是控制台 `[C]_console_input`；无自动恢复机制。 |
| Appium 进程守护 | 【未验证】 | `appium.sh` 前台启动，无 systemd/supervisor。 |
| P4 是否在更早构建出现 | 【已证实未出现于本窗口旧文件】 | `song protection` 拒绝只出现在当前 `#584` 日志；旧文件 `16-08/16-35/19-57/22-02/22-29` 均 0 命中。 |

---

## 9. 本轮实际执行过的远端命令（只读）

全部经 `herdr --machine ushare-play-103 pane run/read`；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**。

```text
herdr ... pane list
herdr ... pane run w1:p9 "echo <b64>|base64 -d > /tmp/snap32.sh && bash /tmp/snap32.sh > /tmp/snap32a.out 2>&1"
herdr ... pane run w1:p9 "cat /tmp/snap32a.out; sed -n 'N,Mp' /tmp/an32.out"
herdr ... pane run w1:p9 "bash /tmp/snap32.sh > /tmp/snap32c.out 2>&1"
herdr ... pane run w1:p9 "grep -nE 'has_pending_input|route_pending_input' runtime_services.py event_manager.py"
herdr ... pane run w1:pC "date; ls -lt UShareIPlay*.log; ls -lt chat*.log"
herdr ... pane run w1:pC "grep -nE '\[W\]|\[C\]|\[E\]|Traceback' UShareIPlay.log"
herdr ... pane run w1:pC "grep ... song protection / playlist / player_name / current_playlist_name"
herdr ... pane run w1:p9 "python3 /tmp/an32.py > /tmp/an32.out 2>&1"
```

远端 `/tmp` 只读分析文件：`/tmp/snap32.sh`、`snap32a.out`、`snap32c.out`、`/tmp/appium_body32.json`、`/tmp/an32.py`、`/tmp/an32.out`、`/tmp/code32.out`。

## 10. 未做的事（约束）

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留），未 reset/checkout/stash/clean/`git pull`；未创建/删除 `260`、`300`。
- 未重启 Appium / SharePlay；未向 `w1:p1`/`w1:pB` 注入任何文本或命令；未执行 `!stop`/`!start`/`/skip`。
- 未改代码、未提交、未部署、未建/合/关 PR、未关 issue；两份报告仅落盘到本地 `docs/patrol/`，未 commit/push。
