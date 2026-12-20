# run64 巡检第一步：远端健康检查（当前构建 c0b9bfb / v0.352.4 两次快照全程健康、无人工恢复；官方段 W=9/E=1/TB=0、events 全 INFO、无驱动 reinit/超时；Timer 于 13:41:54 被操作者 `/timer stop` 停止）

- 主控 task：`task_da82e702b4db`；dispatch：`ctx_83721c2db180`；run id：`run_4a06368f6f1f`；轮次：run64（2026-12-20 15:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-20 15:09:02 CST`**（`/tmp/run64_snap1.out`）。
- 复检健康快照：**远端 `2026-12-20 15:20:00 CST`**（`/tmp/run64_snap2.out`；距首轮 **10m58s = 658s** ≥10min）。
- 追加状态核对：`15:25:37 CST`（main log 1,638 行；status 仍 `InChatReady` / 双锚点 / `ui_lock: unlocked` / `queue_size: 0` / `FM15321640` / `timers_running: false`）；不计入官方 A/B/C 统计。
- 当前构建：**PR #605 squash 合并 `c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`（tag `v0.352.4`）**，远端部署于 **2026-12-20 11:47:05 CST** 启动（`3752640/3752661/3752664`），首条日志 11:47:20；至首轮快照约 **3h21m57s**（12,117s），至复检快照约 **3h32m55s**（12,775s）。**进程全程未重启**（当前日志 `logger 设置完成`=2）。
- 本地 HEAD：`40a6a68`（`docs: 归档 run63 巡检的健康、复核与部署报告`）= `origin/main`；远端 HEAD 为 `c0b9bfb`（落后 1 个 docs 归档提交，属既定行为），**未改动远端**。本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。
- 关联报告：[run64-patrol-report.md](./run64-patrol-report.md)。
- **重要发现（本轮）**：
  1. **进程 / Appium / adb 全程健康，无人工恢复**：HEAD `c0b9bfb`、SharePlay PIDs `3752640/3752661/3752664`（11:47:05–06）、Appium PIDs `2880692/2880695`（Dec 17 22:08:50 起未变）、uiautomator2 adb 进程 `3752720`（11:47:12）、Appium HTTP 200 / `ready:true` v2.13.1、adb 双设备（`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`）、`git status --short`（` M appium.sh`、`?? 200`、`?? 260`、`?? 300`）在快照 1 与快照 2 完全一致。**未执行** `./appium.sh`、`./run.sh`、kill、adb connect；未向任何机器人投递命令。
  2. **当前构建 c0b9bfb 官方段（11:47:05→15:09:02）运行平稳**：主日志 n=1,560（D704 / I827 / **W=9 / E=1** / C19 / **Traceback=0**）；events 19,413 条**全 INFO**（WARNING/ERROR=0）；仅有启动 `app.start`/`driver.init.start`（11:47:09）/`driver.init.ok`（11:47:18），**无 `driver.request_timeout`、无 `driver.reinit.*`、无 `recovery.*`**；`state.ready` 最大 gap 103s（12:00:16→12:01:59 Timer 工作期），**无 >300s gap**。
  3. **当前构建 10 条 W/E 全部为事件驱动/瞬态、无 Traceback**：1 条 E = `avatar_card:670`（12:30:01，座位 6 名片 4s 未弹出，随后的座位重扫/`press_back` 自愈，12:30:06 后恢复，无复发）；9 条 W = 11:50:17 `send_message` 聊天窗已打开（C_not_B）、12:30:07 `react_to_page` 未知页 press_back、13:13:52 `No occupant for seat 9`、13:14:00 `close_button_1` 1.5s、13:15:18/13:15:28 `input_box_entry` 10s、13:15:28 **P2-C 新 marker `cannot find input box entry after one retry, message not sent`**（随后 press_back/collapse，13:15:30 释放锁，13:15:39 恢复；`message.dispatch.screen sent:false` 1 条）、14:41:35 `No occupant for seat 10`、14:41:52 `close_button_1` 1.5s。无锁泄漏（ui_lock 91/91、chat_backfill 24/24）。
  4. **Timer 状态（需操作者注意，非故障）**：12:00:01 `keyword_12`/`theme_noon`/`notice_12` 准点触发并全部 success；13:00:02 `keyword_13`/`theme_afternoon` 准点触发成功，`playlist_13` 于 13:00:16 被歌曲保护业务拒绝（`𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`）；**13:41:54 房间用户 `𝐎𝐫𝐞𝐨.！🍪` 发送静默命令 `/timer stop`（command.result `success:true`）→ `Timer manager stopped`**，此后 `timers_running: false`（快照 1/2 均如此），14:00/15:00 整点未触发（Timer 已停止，不适用/不计入 W3）。本轮未投递 `/timer start`。
  5. **健康结论**：**服务进程/Appium/adb 健康、无人工恢复**；当前构建未再出现 run63 的 `driver.request_timeout`→reinit 链、`broadcaster.py:60` `NoneType` Traceback、或误导性 Appium 诊断；W2/W4 未复现。详细日志复核、周期性 WARNING 判定、M1–M3 / W1–W4 / P2-A~F 复验与修复链判定见 [run64-patrol-report.md](./run64-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程仅 `pane list`、`pane read`、`pane run`；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录。 |
| 2 | 面板按 `pane list` 实时核对；服务面板/Appium 面板仅允许启停命令（本轮健康，未触碰） | **遵守（未触发恢复）**。`pane list` 核对：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:pA`/`w1:p9` 仓库 shell、`w1:p5`/`w1:pC` logs、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（未动）。**仅向 `w1:pA` 注入**；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p9`/`w2:p1`。 |
| 3 | 长脚本 base64 上传 `/tmp/run64_*` 再执行；多命令写脚本避免 `;` 转义坑 | **遵守**。上传/执行 `run64_snap.sh`（snap1/snap2）、`run64_probe1.sh`–`run64_probe5.sh`、`run64_an.py`、`run64_chat.py`；输出全部落 `/tmp/run64_*.out`；未覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run63_*`。 |
| 4 | 健康时不重启任何服务、不 kill 服务、不向机器人投递命令 | **遵守**。进程/Appium/adb 健康；未执行 `./appium.sh`/`./run.sh`/adb connect；未 kill 任何服务或应用进程；未投递任何 `/` 或 `:` 命令。 |
| 5 | 不改远端源码/配置、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp` 文件 | **遵守**。快照 1/2 的 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未 pull/merge/checkout/stash/clean；未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；仅只读读取；未删除/覆盖历史 `/tmp/run5x_*`、`run6x_*`、`run63_*`。 |
| 6 | 不改产品代码；只新增 `docs/patrol/run64-*.md`；不要 `git add`/`commit`/`push` | **遵守**。仅写出 `docs/patrol/run64-health-report.md` 与 `docs/patrol/run64-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 7 | 不制造动作：健康就不重启、不拉代码、不合并、不部署 | **遵守**。远端 HEAD 保持 `c0b9bfb`；未拉代码/合并/部署；本地仅只读 `git status/log`、`date`、读取报告/源码、`gh` 只读查询。 |
| 8 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未投递）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（15:09:02 CST） | **进程/服务健康；HEAD `c0b9bfb`；main log 1,633 行 / 145,301 B / mtime 15:08:21；chat 206 行 / 16,127 B / mtime 15:08:58** | Appium HTTP 200 `ready:true` v2.13.1（PID 2880692/2880695，Dec 17 22:08:50）；adb 双设备 `device`；SharePlay PIDs `3752640/3752661/3752664`（11:47:05–06）；uiautomator2 PID `3752720`（11:47:12）；`git status` 恒为 ` M appium.sh`、`?? 200/260/300`；status ts 15:09:01 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`party_id_current/target=FM15321640`、`timers_running:false`（操作者 13:41:54 `/timer stop`）；markers `Application stopped=0`、`logger 设置完成=2`、`Traceback=0`、`_on_driver_reinit=0`、`init_driver_fail=0`。 |
| 复检快照 2（15:20:00 CST，间隔 658s=10m58s） | **进程未重启；服务健康；日志持续推进** | PIDs/HEAD/Appium/adb/git status 全部未变；main log **1,636 行 / 145,639 B / mtime 15:16:09（+3 行）**；chat **214 行 / 16,736 B / mtime 15:19:40（+8 行）**；status ts 15:20:01 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:false`、party `FM15321640`；markers 同快照 1（`stop=0 logger=2 tb=0 reinit=0 initfail=0`）。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | SharePlay/Appium PID 全程未变、Appium 200/ready、adb 双设备、`Application stopped`=0；未执行 `./appium.sh`、`./run.sh`、kill、adb connect。 |
| 当前构建 | **v0.352.4（`c0b9bfb`，PR #605）** 自 11:47:05 启动；至快照 1 约 3h21m57s（12,117s），至快照 2 约 3h32m55s（12,775s） | 11:47:20 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；运行期无新增 `logger 设置完成`（恒 2）；无 `Application stopped`。 |
| 日志文件↔构建映射 | **#598=`UShareIPlay_2026-12-19_15-47-29.log`；#599=`..._22-12-29.log`；#600=`..._2026-12-20_01-39-00.log`；#601=`..._11-46-44.log`；v0.352.4=`UShareIPlay.log`（11:47:20→）** | 按文件首末记录与启动 marker 核对；chat 对应 `chat_2026-12-19_15-47-09.log`、`..._22-12-36.log`、`chat_2026-12-20_01-39-47.log`、`..._11-46-37.log`、`chat.log`（11:48:11→）。 |
| 当前构建官方段（C）W/E/TB | **W=9 / E=1 / C=19 / TB=0，n=1,560**（B 增量 n=1,315：W8/E1/C19/TB0；C_not_B n=245：W1/E0/C0/TB0） | 10 条 W/E 明细见 patrol §2.2；events C 19,413 全 INFO、B 19,272 全 INFO；无 WARNING/ERROR、无 Traceback。 |
| 驱动恢复链 | **当前构建 C/B 全部 0** | events C/B `driver.request_timeout`=0、`driver.reinit.start/ok/error`=0、`recovery.*`=0；仅 `driver.init.start` 11:47:09 / `driver.init.ok` 11:47:18；主日志 `_on_driver_reinit`=0、`初始化 Appium Remote Driver 失败`=0。 |
| `state.ready` 间隔 | **C max 103s（12:00:16→12:01:59，Timer 工作期）、>300s=0；B max 103s、>300s=0** | C n=6,401、>30s=17、>90s=1；B n=6,362、>30s=15、>90s=1；详见 patrol §2.4。 |
| Timer | **12:00:01 / 13:00:02 准点触发；13:41:54 操作者 `/timer stop` 成功 → `Timer manager stopped`、`timers_running:false`** | 13:41:54 `command.received/dispatch/result prefix=timer raw=/timer stop nick=𝐎𝐫𝐞𝐨.！🍪 success:true`；12:00 keyword/theme/notice success；13:00 keyword/theme success、playlist 13:00:16 业务拒绝（歌曲保护）；14:00/15:00 无触发（Timer 已停）。 |
| 新 E（当前构建） | **1 条孤立 E：`avatar_card:670`（12:30:01，座位 6 名片 4s 未弹出）→ 随后重扫/`press_back` 自愈；无复发** | 12:29:56 `Inspecting occupant on seat 6` → 12:30:01 E → 12:30:02–11 scroll/rescan、12:30:07 press_back、12:30:07 `react_to_page No events triggered` W、12:30:09 collapse_seats、12:30:11 full rescan；无 Traceback、锁释放。 |
| 房间/业务状态 | **自有房 FM15321640；`InChatReady` + 双锚点；`ui_lock: unlocked`；`queue_size: 0`** | status 快照 1/2 均 `party_id_current/target=FM15321640`；`room_state.json` = `{"expected_party_id": null}`（27 B，mtime 仍 10:23:36）；config `http_timeout: 90`、config.local 无覆盖。 |
| issue 巡检 | **无 open issue、无 open PR；本轮无纳入 issue** | 2026-12-20 15:06–15:07 与 15:23:49 两次只读 `gh` 查询（4 条 issue + 1 条 PR）均 `[]`；活跃账号 `OutlierChainer`（详见 patrol §4）。 |
| **修复链判定** | **B（不建议进入修复链；仅观察项）** | 当前构建 M1–M3 未复发（无触发样本）、W1–W4 未命中（W3 因 Timer 停止不适用 14/15）、无周期性 W/E、无 Traceback、无 open issue；仅 1 条孤立 E `avatar_card` 与 P2-C 路径样本等观察项。详见 patrol §7。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-20 15:06 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `bash ./run.sh`（SharePlay 主服务；未注入） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮全部脚本/分析器/探针在此执行） | 同上 | 否 |
| `w1:p9` | shell（仓库根；**未注入/未触碰**） | 同上 | 否 |
| `w1:p5` | shell（logs；未注入/未触碰） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs；未注入/未触碰） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（未注入/未读） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（未动） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 所有脚本（snap/probe1–5/an/chat）均在 `w1:pA` 执行；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p9`/`w1:p5`/`w1:pC`/`w2:p1` 内容。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-20 15:09:02 CST`，`/tmp/run64_snap1.out`）

```text
=== TS ===
2026-12-20 15:09:02 CST
=== HEAD ===
c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba
main
c0b9bfb6 fix(runtime): run63 巡检必修项修复（驱动恢复链有界化、播放信息 None 保护、Appium 诊断分支） (#605)
v0.352.4
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3752640 Sun Dec 20 11:47:05 2026 bash ./run.sh
3752661 Sun Dec 20 11:47:06 2026 uv run ushareiplay
3752664 Sun Dec 20 11:47:06 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
3752720 Sun Dec 20 11:47:12 2026 adb ... -s goldens-galaxy-note9... shell am instrument ... uiautomator2 ...
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP_CODE=200
=== ADB DEVICES ===
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG STAT ===
1633 /home/tony/github.com/forchain/logs/UShareIPlay.log
145301 2026-12-20 15:08:21.020070383 +0800
=== CHAT LOG STAT ===
206 /home/tony/github.com/forchain/logs/chat.log
16127 2026-12-20 15:08:58.009919975 +0800
=== MARKERS ===
Application stopped=0
logger 设置完成=2
toggle_paused=0
paused by !stop=0
Timer manager started=1
Timer manager stopped=1
Traceback=0
_on_driver_reinit=0
init_driver_fail=0
=== LATEST STATUS ===
LATEST=artifacts/20261220-114709-6ce7c764/
{
  "foreground_app": "Soul", "soul_ui_state": "InChatReady", "qqmusic_ui_state": "Unknown",
  "anchors": ["message_content", "input_box_entry"],
  "pipeline": {"ui_lock": "unlocked", "queue_size": 0},
  "business": {"party_id_current": "FM15321640", "party_id_target": "FM15321640",
               "timers_running": false, "playback_info_summary": null},
  "schema_version": 1, "run_id": "20261220-114709-6ce7c764",
  "ts": "2026-12-20T15:09:01+08:00"
}
=== MAIN LOG TAIL（节选）===
12-20 14:58:00 [I]send_playing_message:134 - Hidden "Say It's Mine - Larissa Lambert • Yearning (Explicit) 2026-09-18"
12-20 15:00:38 [I]send_playing_message:134 - Hidden "有情有义 - 小肥 • The First Album Of Siu Fay 2007-11-13"
12-20 15:04:54 [I]send_playing_message:134 - Hidden "Back at One - Shayne Ward • Shayne Ward 2006-04-17"
12-20 15:08:21 [I]send_playing_message:134 - Hidden "STFU & Hold Me (Explicit) - Liz Huett • STFU & Hold Me (Explicit) 2017-08-11"
=== CONFIG / ROOM STATE ===
719:  http_timeout: 90
config.local http_timeout count=0
27 2026-12-20 10:23:36.705490377 +0800
{"expected_party_id": null}
```

- 日志文件映射：`UShareIPlay_2026-12-19_15-47-29.log`（#598，mtime 15:47:29）、`UShareIPlay_2026-12-19_22-12-29.log`（#599，mtime 22:12:29）、`UShareIPlay_2026-12-20_01-39-00.log`（#600，mtime 01:39:00）、`UShareIPlay_2026-12-20_11-46-44.log`（#601 收尾，mtime 11:46:44，3,535 行）、`UShareIPlay.log`（v0.352.4，11:47:20→；快照 1 raw 1,633 行/145,301 B）。chat 对应 `chat_2026-12-19_15-47-09.log`、`chat_2026-12-19_22-12-36.log`、`chat_2026-12-20_01-39-47.log`、`chat_2026-12-20_11-46-37.log`、`chat.log`（v0.352.4）。
- 注意：uiautomator2 adb 进程 PID `3752720` 启动于 11:47:12，对应当前构建启动时的首次会话（非 reinit；当前构建无 reinit）；Appium 进程 PID `2880692/2880695` 自 Dec 17 22:08:50 未变。
- `timers_running: false` 原因见下文：13:41:54 操作者 `/timer stop` 成功触发 `Timer manager stopped`（`Timer manager started`=1、`stopped`=1）。

### 2.2 复检健康快照（远端 `2026-12-20 15:20:00 CST`，`/tmp/run64_snap2.out`）

```text
=== TS ===
2026-12-20 15:20:00 CST
=== HEAD / GIT STATUS ===
c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba / main / v0.352.4
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium ...
3752640 Sun Dec 20 11:47:05 2026 bash ./run.sh
3752661 Sun Dec 20 11:47:06 2026 uv run ushareiplay
3752664 Sun Dec 20 11:47:06 2026 .../bin/ushareiplay
3752720 Sun Dec 20 11:47:12 2026 adb ... uiautomator2 ...
=== APPIUM STATUS ===
HTTP_CODE=200 {"value":{"ready":true,... "version":"2.13.1"}}
=== ADB DEVICES ===
emulator-5554 device; goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG STAT ===
1636 /home/tony/github.com/forchain/logs/UShareIPlay.log
145639 2026-12-20 15:16:09.844829740 +0800
=== CHAT LOG STAT ===
214 /home/tony/github.com/forchain/logs/chat.log
16736 2026-12-20 15:19:40.389541087 +0800
=== MARKERS ===
Application stopped=0
logger 设置完成=2
toggle_paused=0
paused by !stop=0
Timer manager started=1
Timer manager stopped=1
Traceback=0
_on_driver_reinit=0
init_driver_fail=0
=== LATEST STATUS（ts=2026-12-20T15:20:01+08:00）===
InChatReady, anchors=["message_content","input_box_entry"], ui_lock="unlocked", queue_size=0,
timers_running=false, party_id_current/target="FM15321640"
=== MAIN LOG TAIL（节选）===
12-20 15:08:21 [I]send_playing_message:134 - Hidden "STFU & Hold Me ..."
12-20 15:12:08 [I]_is_old_song:356 - Accepting old song for whitelisted artist: 萤 郑秀文 萤
12-20 15:12:08 [I]send_playing_message:134 - Hidden "萤 - 郑秀文 • 萤 2021-08-11"
12-20 15:16:09 [I]send_playing_message:134 - Hidden "アイ・ミス・ユー - 石井明子 (Akiko Ishii) • ムード・インディゴ 2004-06-23"
=== CONFIG / ROOM STATE ===
719: http_timeout: 90; config.local http_timeout count=0
27 B, mtime 2026-12-20 10:23:36, {"expected_party_id": null}
```

### 2.3 快照对比

| 项 | 快照 1（15:09:02） | 快照 2（15:20:00，+658s） | 判定 |
|---|---|---|---|
| HEAD / 分支 / tag | `c0b9bfb` / main / v0.352.4 | 同 | 【已证实】未变 |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200 `ready:true` 2.13.1；PID `2880692/2880695` | 同 | 【已证实】健康、未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9... device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3752640/3752661/3752664`（11:47:05–06） | 同 | 【已证实】连续约 3h22m→3h33m，未重启 |
| uiautomator2 进程 | `3752720`（11:47:12） | 同 | 【已证实】未重建（无 reinit） |
| 主日志行数/字节/mtime | 1,633 行 / 145,301 B / 15:08:21 | **1,636 行 / 145,639 B / 15:16:09** | 【已证实】持续推进 |
| chat.log | 206 行 / 16,127 B / 15:08:58 | **214 行 / 16,736 B / 15:19:40** | 【已证实】持续推进 |
| 停机/暂停 marker | `Application stopped`=0；`logger 设置完成`=2；`toggle_paused`=0；`paused by !stop`=0；`Traceback`=0 | 同 | 【已证实】无停机、无暂停、无 Traceback |
| Timer | `Timer manager started`=1、`stopped`=1；status `timers_running:false` | 同 | 【已证实】Timer 已被操作者 13:41:54 `/timer stop` 停止 |
| status / 房间 | `InChatReady`，双锚点，unlocked，queue 0，`FM15321640`（15:09:01） | `InChatReady`，双锚点，unlocked，queue 0，`FM15321640`（15:20:01） | 【已证实】稳定 |
| 配置 / room_state | `http_timeout: 90`；`{"expected_party_id": null}` | 同 | 【已证实】未变 |
| 快照间隔 | — | 658s（10m58s ≥10min） | 【已证实】 |

- 追加核对 15:25:37：main log 1,638 行；status 仍 `InChatReady` / 双锚点 / `ui_lock: unlocked` / `queue_size: 0` / `FM15321640` / `timers_running:false`；无新 marker。

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 快照 1/2 的 SharePlay 三件套 PID 全程未变（`3752640/3752661/3752664`）、Appium PID 未变（`2880692/2880695`）、Appium HTTP 200/ready、adb 双设备在线、`Application stopped`=0、`logger 设置完成` 恒为 2（11:47:20 启动）；任务书 §4 停机判定不成立。
- 未执行 `./appium.sh`、`./run.sh`、kill 服务/应用进程、adb connect 或写入 Appium/服务面板；未投递任何 `/` 或 `:` 命令。
- 远端日志中的操作者行为（13:41:54 `/timer stop`、`/admin`、`/seat`、`/gift`、`/recommend`、`:next`、`/playlist` 等）均为服务既有交互，非本轮巡检注入。
- 说明：13:41:54 的 `/timer stop` 使 Timer 停止（`timers_running:false`），属于操作者主动命令、非服务停机/故障；本轮遵守只读，不代发 `/timer start`。

---

## 4. 本轮执行过的远端命令（全部只读，脚本在 `w1:pA`）

```text
# 面板核对与快照
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 12

# 快照 1/2（run64_snap.sh）
herdr … pane run w1:pA "echo <b64 run64_snap.sh> | base64 -d > /tmp/run64_snap.sh && bash /tmp/run64_snap.sh > /tmp/run64_snap1.out 2>&1 && echo SNAP1_OK > /tmp/run64_snap1.done"
herdr … pane run w1:pA "bash /tmp/run64_snap.sh > /tmp/run64_snap2.out 2>&1 && echo SNAP2_OK > /tmp/run64_snap2.done"
herdr … pane run w1:pA "sed -n '/=== TS ===/,/=== LOG FILES ===/p' /tmp/run64_snap2.out | cut -c1-230; sed -n '/=== MAIN LOG STAT ===/,$p' /tmp/run64_snap2.out | cut -c1-230"

# 探针（run64_probe1.sh – run64_probe5.sh）
# probe1：12-20 日志文件首末、Timer 上下文、events 结构/行数
# probe2：sent:false、缺失锚点 snapshot、avatar_card/input_box/seat/gift 窗口、#601 11:04–11:26 历史段、A >300s gap
# probe3：chat 日志分析（A/B/C 计数、重复对、礼物行）、13:00/13:18/13:32 上下文、缺失锚点连续 run
# probe4：invite/Playback/Entered message 明细、:next 样本、LOCK_W_E/TB_IN_LOCK、最终统计
# probe5：A/B/C command success/fail 计数、A ui_lock 平衡
herdr … pane run w1:pA "echo <b64 run64_probeN.sh> | base64 -d > /tmp/run64_probeN.sh && bash /tmp/run64_probeN.sh > /tmp/run64_probeN.out 2>&1 && echo Pn_OK > /tmp/run64_probeN.done"

# 分析器
herdr … pane run w1:pA "echo <b64 run64_an.py> | base64 -d > /tmp/run64_an.py && (python3 /tmp/run64_an.py > /tmp/run64_an.out 2>&1; echo AN_RC=\$? > /tmp/run64_an.done)"
herdr … pane run w1:pA "echo <b64 run64_chat.py> | base64 -d > /tmp/run64_chat.py && python3 /tmp/run64_chat.py > /tmp/run64_chat.out 2>&1 && echo CHAT_OK > /tmp/run64_chat.done"
herdr … pane run w1:pA "ls -1 /tmp/run64_* ..."  # 复核临时文件清单

# 本地只读
date; git status --short; git log -1 --oneline
gh api user --jq .login; gh issue list/pr list（15:06–15:07 与 15:23:49 两次只读查询）
```

- 远端 `/tmp` 本轮新增：`run64_snap.sh`、`run64_snap1.out`/`.done`、`run64_snap2.out`/`.done`、`run64_probe1.sh`–`run64_probe5.sh` 及各自 `.out`/`.done`、`run64_an.py`/`.out`/`.done`、`run64_chat.py`/`.out`/`.done`。**未覆盖/删除任何历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run63_*` 文件**。
- 未使用 ssh/scp/rsync、`herdr session attach`、`pane focus`、`herdr server stop`；未直接登录远端。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 进程/Appium/adb/HEAD/status 一致、日志持续推进（1,633→1,636 行；chat 206→214） | 【已证实】 | `/tmp/run64_snap1.out`、`/tmp/run64_snap2.out`；15:25:37 追加核对。 |
| 无人工恢复 | 【已证实】 | 未执行 `./appium.sh`/`./run.sh`/kill/adb connect；PIDs 未变。 |
| 当前构建官方段 C main W=9/E=1/TB=0、events 19,413 全 INFO | 【已证实】 | `run64_an.out`；B 同样 W8/E1/TB0、events 19,272 全 INFO。 |
| M1（#602）不复发 / W2、W4 未复现 | 【已证实（无事件）】+【未验证修复路径（无触发样本）】 | C/B `driver.request_timeout`=0、`driver.reinit.*`=0、`recovery.*`=0；`state.ready` >300s=0；但本轮未发生驱动超时，无法真机演练 5s 有界 quit/超时上界/dispatch_s。 |
| M2（#603）/ M3（#604） | 【未复现 / 未验证（无触发样本）】 | B/C `NoneType`/`does not support item assignment`/`Error updating playback info cache`/`Failed to get song info` 全 0；`无法连接到 Appium 服务器` 0、`Appium 会话诊断` 0；无 `get_playback_info()=None` 或会话创建失败样本。 |
| 新 E `avatar_card:670`（12:30:01） | 【已证实（单次）/观察】 | 事件驱动、自愈、无 Traceback、锁释放；不判必修（详见 patrol §6.2）。 |
| P2-C 新 marker 命中（13:15:28） | 【已证实（单次样本）】 | `cannot find input box entry after one retry, message not sent`；旧 E 0；随后恢复、锁释放；`sent:false` 1 条。 |
| 其它 P2-A/B/D/E/F 与 run59/#600/#598/run54/#596/E2E 等 | 【未复现 / 未验证】 | 详见 patrol §5。 |
| Timer 停止原因 | 【已证实（操作者命令）】 | 13:41:54 `command.received prefix=timer raw=/timer stop nick=𝐎𝐫𝐞𝐨.！🍪` → `command.result success:true` → `Timer manager stopped`。 |
| 外部设备/ADB 链路 | 【本轮无需验证】 | Appium 200/ready、adb 双设备、无 timeout；未做网络诊断/重启。 |
| 真机脚本化 AC-E2E（#589/#592/#593/#587） | 【未做】 | 本阶段只读观察，不投递命令。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**：未执行 `./appium.sh`、`./run.sh`、kill、adb connect（健康，无恢复触发）。
- **未改远端源码/配置/遗留物**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160` 等。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未代发 `/timer start` 或人工触发。
- **未做脚本化真机 AC-E2E**（#589/#592/#593/#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端；未向 `w1:p1`/`w1:pB`/`w1:p9`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1` 注入。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run64-health-report.md` 与 `docs/patrol/run64-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run63_*`**。
