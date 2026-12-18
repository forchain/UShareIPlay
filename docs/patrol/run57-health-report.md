# run57 巡检第一步：远端健康检查（进程健康、无停机、未做人工恢复；增量窗口出现 2 次短时 `driver.reinit` 自愈，触发 run56 继承的「≥2 次/窗口」升级口径；自有房 FM15321640 稳定；Timer 仍为停止态，期间操作者 `!stop` 暂停 181s 后恢复）

- 主控 task：`task_07a679440bb5`；dispatch：`ctx_00e27480d1db`；轮次：run57（2026-12-19 05:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-19 05:08:37 CST`**（`/tmp/run57_snap1.out`；脚本采集区间 05:08:37–05:08:50）。
- 满足 ≥5 分钟间隔的复检快照：**远端 `2026-12-19 05:14:42 CST`**（`/tmp/run57_snap2.out`；距首轮 **6m05s** = 365s）。
- 当前构建：**#597（`cd8113a50a2386f1becca41fcb23d5139da567da`，`fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)`，tag/release `v0.347.3`）**；2026-12-18 16:15:37 CST 启动，至快照 1 已连续运行约 **12h53m00s**。
- 关联报告：[run57-patrol-report.md](./run57-patrol-report.md)。
- **重要发现（本轮增量窗口 00:31:58→05:08:37）**：
  1. **进程/Appium/adb 全程健康，无停机、无人工恢复**：PIDs、HEAD、Appium 200/ready、adb 双设备在快照 1/2 均未变；`Application stopped`=0；主日志持续推进。
  2. **`driver.reinit` 复发 2 次（短时自愈，无失败事件、无 W/E/TB）**：`events.jsonl` 显示 **00:39:56 `driver.reinit.start` → 00:40:08 `driver.reinit.ok`（12s）** 与 **00:44:26 `driver.reinit.start` → 00:44:36 `driver.reinit.ok`（10s）**，均为 `get_page_source`（op=read, retry=true）自动恢复；第二次前有约 **130s 读事件停滞**（末条 `state.ready` 00:42:16 → reinit start 00:44:26，00:43 无 `state.*` 事件），`state.ready` 总空窗 142s（→00:44:38）。两处主日志均有 `_on_driver_reinit:478 - Driver reinitialized and propagated to subscribers`（L3397 / L3458）。连同 24h 窗口内 run56 已记录的午夜 623s 事件（00:06:08→00:12:16），全 `events.jsonl` 共 **3 组 reinit（3 start / 3 ok / 0 error / 0 recovery.failed）**；本轮增量窗口内 **2 次 ≥ run56 验收节点写明的「复发 ≥2 次/窗口 → 升 P2、判 A」阈值**（见 patrol §7）。
  3. **操作者控制台 `!stop` 暂停 181s 后恢复**：L3384–L3388 `12-19 00:36:55 !stop / paused: True / Timer manager paused` → L3387–L3396 `00:39:56 !stop / paused: False / Timer manager resumed`（`_skip_expired_repeat_timers` ×7 记录）；进程存活，不计停机。恢复同秒出现上述第 1 次 reinit。
  4. **增量窗口唯一 W（1 条，自愈）**：`12-19 00:51:26 [W]wait_for_element_clickable:119 - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul`（L3689），发生在 `/playlist 微光森林｜深吸一口音乐氧气`（🍪，00:49:22）的 flush 收尾恢复公告时点「关闭公告」；00:51:27 重找 `soul_webview` 成功、00:51:29 `点击了关闭公告按钮`、`成功设置notice`，命令 `command.result success:true`（00:50:00）与 `Playback started: mode=playlist`（00:50:00 L3613）均正常。非周期、非缺陷。
  5. 增量窗口 **W=1 / E=0 / Traceback=0**；唯一 `n>=2` W/E 签名为 0 组 → **无周期性 WARNING/ERROR**。Timer 仍为操作者停止态（`timers_running:false`，01:00–05:00 无 `Triggering timer`；`12-19 15:00` 观测时点尚未到达）；房间 `FM15321640` 稳定（`expected_party_id:null`、无 `Room ID updated` 除启动、无 `end_party`）。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr … pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录；命令清单与计数见 §4。 |
| 2 | 面板按 `pane list` 复核，仅向 `w1:p1`/`w1:pB` 注入恢复命令（如真停机） | **遵守**。`pane list` 复核结果与协调者描述一致（§1）；全程只向 `w1:pA` 注入只读脚本/`cat`/`sed` 短命令，未触碰 `w1:p1`、`w1:pB`、`w1:p9`、`w1:p5`、`w1:pC`、`w1:p3`、`w1:p6`、`w2:p1`（本轮甚至未 `pane read w1:p1`）。 |
| 3 | 长脚本 base64 上传到 `/tmp/run57_*` 再执行；输出重定向到 `/tmp/run57_*.out` 再 `pane read` 取回 | **遵守**。上传 `/tmp/run57_snap.sh`、`/tmp/run57_an.py`；快照/分析/探针输出全部落 `/tmp/run57_*.out`，`pane run` 只发上传、启动、`cat`/`sed`/`grep` 短命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。首次注入前已确认 `w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $` 提示符；后续每条命令均等上一条返回提示符后再执行。 |
| 5 | 健康时不重启任何服务、不 kill 任何进程、不向机器人投递任何命令；停机才按 §2 恢复，仅 adb 硬性失败才终止 | **遵守（未触发恢复）**。各快照进程存活、Appium 200/ready、adb 双设备在线、无 `Application stopped`；未执行 `./appium.sh`、`./run.sh`、kill/restart；未向机器人投递任何 `/` 或 `:` 命令。 |
| 6 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200` / `?? 260` / `?? 300`、不清理遗留物、不覆盖历史 `/tmp/run5x_*` | **遵守**。各次快照 `git status --short` 一致；未 checkout/提交/清理；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 只 `ls` 未读/未删；`data/room_state.json`、`config.local.yaml` 仅只读；未覆盖 `/tmp/run56_*` 等历史产物；`/tmp` 只新增 `run57_*`。 |
| 7 | 本地不改产品代码；只允许新增 `docs/patrol/run57-*.md`；不要 `git add`/`commit`/`push` | **遵守**。本地仅新增 `docs/patrol/run57-health-report.md` 与 `docs/patrol/run57-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 8 | 不制造动作：服务健康就不重启、不拉代码、不合并、不部署 | **遵守**。HEAD 未变（仍 `cd8113a5`）；未拉代码/合并/部署/重启；仅只读探针与本地报告撰写。 |
| 9 | 任何向 Soul 机器人投递的命令一律用静默前缀 `/` | **遵守（未触发）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（05:08:37） | **进程/服务健康；主日志持续推进至 05:03:09（3954 行 / 357329 B）；#597 全段 W=31 E=3 TB=1** | HEAD `cd8113a5`；Appium HTTP 200 `ready:true` v2.13.1；adb 两台 `device`；SharePlay PIDs `3149078/3149106/3149110`（12-18 16:15:23/24 起）；`STOPPED=0`、`PAUSED=2`（控制台 `!stop` 一对，见 §2.6）。 |
| 复检快照 2（05:14:42，间隔 6m05s） | **进程未重启；日志持续推进；W/E/TB 计数不变** | PIDs/HEAD/Appium/adb/git status 均未变；主日志 3956 行 / 357793 B / mtime 05:12:50（+2 行 `Hidden` 播放记录）；chat.log 731 行 / 57407 B（未变）；`W=31 E=3 TB=1` 与快照 1 一致；`events.jsonl` `state.ready` 持续至 05:14:41。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200、adb 双设备、无 `Application stopped`；任务书 §2 停机判定不成立；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 驱动重初始化（核心新发现） | **增量窗口 `driver.reinit` 2 次：00:39:56→00:40:08（12s）与 00:44:26→00:44:36（10s）；均 `get_page_source` 读重试自愈，无失败事件** | `events.jsonl` L32744–32747、L32869–32872；主日志 L3397、L3458 `_on_driver_reinit:478`。第二次前 ~130s 无 `state.*` 事件（末条 `state.ready` 00:42:16 → 恢复 00:44:38，空窗 142s）。全文件 3 组 reinit（含午夜 00:06:08→00:12:16），0 error / 0 recovery.failed / 0 retry_failed。 |
| 控制台暂停 | **操作者 `!stop` 暂停 00:36:55→00:39:56（181s），进程存活，已恢复** | 主日志 L3384–L3388 `!stop`/`toggle_paused:324 paused: True`/`pause:60 Timer manager paused`；L3387–L3396 `!stop`/`paused: False`/`Timer manager resumed`；`toggle_paused` #597 全文件 =2（仅此一对）。 |
| 增量唯一 W/E/TB | **W=1 / E=0 / TB=0** | 00:51:26 `wait_for_element_clickable:119 Stale element reference for soul_webview`（L3689），`/playlist` flush 时点「关闭公告」瞬态，00:51:27 重找成功、00:51:29 公告设置成功；命令 `success:true`。 |
| 当前房间/业务状态 | **自有房 FM15321640 稳定** | `data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime 12-18 11:19:49，未变）；`Room verified at startup: FM15321640`；#597 仅启动 `Room ID updated: None -> FM15321640` 1 次，无 `Expected party ID updated`/`end_party`/`/end`；`status.json` `party_id_current/target=FM15321640`、`ui_lock:unlocked`、`queue_size:0`。 |
| Timer 状态 | **保持停止态（20:00:14 停止；00:36:55–00:39:56 仅暂停/恢复；`timers_running:false`）** | 全 #597：`Timer manager started` 仅 16:15:37、`stopped` 仅 20:00:14；`paused` 00:36:55、`resumed` 00:39:56；`Triggering timer` 仅 17/18/19/20 共 5 次；增量窗口 0 次（01:00–05:00 整点无触发）；`status.json` `timers_running:false`（05:08:50/05:14:56）。`12-19 15:00` 观测时点尚未到达；停止态下预期不会自动触发（除非操作者重新 `/timer` 或进程重启）。 |
| 24h/增量高风险项 | **无周期性 WARNING/ERROR；增量 TB=0；24h TB=2（1 条 #596 历史 + 1 条 00:13:01 #597 run56 已披露滚入）** | 详见 patrol §2–§3、§7；本轮 A 判定触发项为 driver.reinit 复发（增量 2 次，≥ run56 验收阈值）。 |
| 复检窗口（05:08:37–05:14:42） | **无新增 W/E/TB；主日志 +2 行播放记录；events 持续推进** | 快照 2 `W=31 E=3 TB=1` 不变；`events.jsonl` `state.ready` 至 05:14:41；`status.json` ts 05:14:56。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-19 05:08 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是**（实际控制台输入 `!stop` 来自此服务进程 stdin） |
| `w1:p9` | shell（仓库根） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮分析与后续轮次分析面板） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 面板与 run56 一致；本轮所有脚本、分析、探针均在 `w1:pA` 执行；未触碰其他面板内容，未向 `w1:p1`/`w1:pB` 注入任何命令。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-19 05:08:37 CST`，`/tmp/run57_snap1.out`）

```text
=== TS ===
REMOTE 2026-12-19 05:08:37 CST
=== HEAD ===
cd8113a50a2386f1becca41fcb23d5139da567da
main
cd8113a5 fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3149078 Fri Dec 18 16:15:23 2026 bash ./run.sh
3149106 Fri Dec 18 16:15:24 2026 uv run ushareiplay
3149110 Fri Dec 18 16:15:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3319492 Sat Dec 19 05:08:36 2026 grep -E [a]ppium\.sh|[n]ode .*appium|bash \./run\.sh|uv run ushareiplay|[.]venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP_CODE=200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385344
-rw-rw-r-- 1 tony tony   357329 Dec 19 05:03 UShareIPlay.log
-rw-rw-r-- 1 tony tony    57407 Dec 19 04:57 chat.log
-rw-rw-r-- 1 tony tony    39055 Dec 18 16:14 chat_2026-12-18_16-14-13.log
-rw-rw-r-- 1 tony tony   393443 Dec 18 16:13 UShareIPlay_2026-12-18_16-13-16.log
-rw-rw-r-- 1 tony tony    47774 Dec 18 00:04 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony      640 Dec 18 00:04 chat_2026-12-18_00-04-33.log
-rw-rw-r-- 1 tony tony   119588 Dec 17 23:23 UShareIPlay_2026-12-17_23-23-30.log
-rw-rw-r-- 1 tony tony     7402 Dec 17 23:23 chat_2026-12-17_23-23-01.log
-rw-rw-r-- 1 tony tony   458911 Dec 17 22:00 UShareIPlay_2026-12-17_22-00-08.log
-rw-rw-r-- 1 tony tony    36331 Dec 17 21:45 chat_2026-12-17_21-45-12.log
-rw-rw-r-- 1 tony tony   151756 Dec 17 05:48 UShareIPlay_2026-12-17_05-48-58.log
-rw-rw-r-- 1 tony tony     5620 Dec 17 05:02 chat_2026-12-17_05-02-01.log
-rw-rw-r-- 1 tony tony   126268 Dec 17 00:51 chat_2026-12-17_00-51-35.log
-rw-rw-r-- 1 tony tony   905015 Dec 17 00:49 UShareIPlay_2026-12-17_00-49-58.log
-rw-rw-r-- 1 tony tony   508495 Dec 15 23:50 UShareIPlay_2026-12-15_23-50-25.log
=== ROOM STATE ===
{"expected_party_id": null}
27 2026-12-18 11:19:49.777667382 +0800
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3954 357329 /home/tony/github.com/forchain/logs/UShareIPlay.log
357329 2026-12-19 05:03:09.361578593 +0800
=== CHAT LOG WC ===
  731 57407 /home/tony/github.com/forchain/logs/chat.log
57407 2026-12-19 04:57:56.736334838 +0800
=== COUNTS (#597 main log, whole file) ===
W=31 E=3 C=54 D=1482 I=2057 TB=1 STOPPED=0 PAUSED=2
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
67:12-18 16:15:37 [I]start:83 - Timer manager started
73:12-18 16:15:38 [I]room_id:134 - Room ID updated: None -> FM15321640
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
1507:12-18 20:00:14 [I]stop:95 - Timer manager stopped
=== MAIN LOG TAIL ===
12-19 04:28:53 [I]send_playing_message:123 - Hidden "Oasis Wonders - Pink Noise/White Noise Relaxation/Yoga Namaste • Meditation Sleep 2021-02-08"
12-19 04:31:34 [I]send_playing_message:123 - Hidden "A Whiter Shade of Pale - Gregorian • Masters of Chant: Chapter VII 2009-09-25"
12-19 04:31:57 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-19 04:31:57 [D]_scan_missed_history:610 - last_chat=【soul星铲铲记】恭喜宁刮1张银铲铲卡片铲出价值80553soul币价值奖励，赶紧去试试吧！
快去看看>>
12-19 04:31:58 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-19 04:32:01 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-19 04:32:02 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-19 04:32:02 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-19 04:32:03 [D]click_element_at:144 - Clicked element at position (335, 1054)
12-19 04:32:03 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-19 04:32:03 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-19 04:32:03 [D]acquire:101 - [ui_lock] released: chat_backfill
12-19 04:36:22 [I]send_playing_message:123 - Hidden "With an Orchid - Yanni • If I Could Tell You 2000-10-03"
12-19 04:41:19 [I]send_playing_message:123 - Hidden "Forest - Busy • Animals, Classical Lullabies/Active Baby Music Workshop/Spa Zen, 50 Winter Rain Sounds for Ultimate Spa Relaxation 2022-09-10"
12-19 04:43:09 [I]_is_old_song:365 - Skipping old song (1995-04-21 < 2000-01-01): A Winter Story 麗美 (れいみぃ) Love Letter (情书)
12-19 04:43:09 [I]skip_song:207 - Attempting to skip current song
12-19 04:43:11 [I]skip_song:213 - Skipped A Winter Story by 麗美 (れいみぃ)
12-19 04:43:11 [I]handle_song_quality_check:414 - Skipped low quality song: A Winter Story
12-19 04:43:13 [I]send_playing_message:123 - Hidden "骤雨 - Cicada • 走入有雾的森林 2019-10-30"
12-19 04:47:53 [I]send_playing_message:123 - Hidden "Lua - Bright Eyes • I'm Wide Awake, It's Morning 2005-01-25"
12-19 04:52:14 [I]send_playing_message:123 - Hidden "Gay Witchcraft - Claud • Me and the Music (Explicit) 2026-10-23"
12-19 04:55:46 [I]send_playing_message:123 - Hidden "Easy To Love - Aaron Frazer • Into The Blue (Instrumentals) 2025-11-21"
12-19 04:59:27 [I]send_playing_message:123 - Hidden "FLOW THROUGH ME MEDITATION - EuGenius Sol • MANTRA MUSIC, Vol. 3 2022-06-01"
12-19 05:03:09 [I]send_playing_message:123 - Hidden "shanty - Slowdive • everything is alive 2023-09-01"
=== EVENTS ===
DIR=artifacts/20261218-161526-48e41a06/
total 13184
drwxrwxr-x    2 tony tony     4096 Dec 19 05:08 .
drwxrwxr-x 1438 tony tony    69632 Dec 18 16:15 ..
-rw-rw-r--    1 tony tony 13409515 Dec 19 05:08 events.jsonl
-rw-rw-r--    1 tony tony      490 Dec 19 05:08 status.json
-- events tail --
{"schema_version": 1, "ts": "2026-12-19T05:08:35+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_content", "input_box_entry"], "foreground_app": "So
{"schema_version": 1, "ts": "2026-12-19T05:08:35+08:00", "level": "INFO", "event": "automation.post_party_create.signal", "run_id": "20261218-161526-48e41a06", "ctx": {"signal": "command_ready"}}
{"schema_version": 1, "ts": "2026-12-19T05:08:36+08:00", "level": "INFO", "event": "state.snapshot", "run_id": "20261218-161526-48e41a06", "ctx": {"foreground_app": "Soul", "anchors": ["message_content", "input_box_entry"]}}
{"schema_version": 1, "ts": "2026-12-19T05:08:36+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_content", "input_box_entry"], "foreground_app": "So
{"schema_version": 1, "ts": "2026-12-19T05:08:36+08:00", "level": "INFO", "event": "automation.post_party_create.signal", "run_id": "20261218-161526-48e41a06", "ctx": {"signal": "command_ready"}}
-- events driver/recovery recent --
60271:{"schema_version": 1, "ts": "2026-12-19T05:08:18+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60274:{"schema_version": 1, "ts": "2026-12-19T05:08:20+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60277:{"schema_version": 1, "ts": "2026-12-19T05:08:22+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60280:{"schema_version": 1, "ts": "2026-12-19T05:08:23+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60283:{"schema_version": 1, "ts": "2026-12-19T05:08:25+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60286:{"schema_version": 1, "ts": "2026-12-19T05:08:27+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60289:{"schema_version": 1, "ts": "2026-12-19T05:08:28+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60292:{"schema_version": 1, "ts": "2026-12-19T05:08:30+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60295:{"schema_version": 1, "ts": "2026-12-19T05:08:32+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60298:{"schema_version": 1, "ts": "2026-12-19T05:08:33+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60301:{"schema_version": 1, "ts": "2026-12-19T05:08:35+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
60304:{"schema_version": 1, "ts": "2026-12-19T05:08:36+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261218-161526-48e41a06", "ctx": {"name": "CommandReady", "anchors": ["message_conte
-- status.json --
-rw-rw-r-- 1 tony tony 490 Dec 19 05:08 artifacts/20261218-161526-48e41a06//status.json
=== SNAP DONE ===
```

- 说明：快照脚本的 `status.json` 段仅 `ls` 了路径；实际内容在紧随其后的只读读取中取得，`ts=2026-12-19T05:08:50+08:00`，`pipeline.ui_lock="unlocked"`、`queue_size=0`、`business.party_id_current/target="FM15321640"`、`timers_running=false`（见 §2.5）。

### 2.2 满足间隔要求的复检快照（远端 `2026-12-19 05:14:42 CST`，距首轮 6m05s，`/tmp/run57_snap2.out`）

```text
=== TS ===
REMOTE 2026-12-19 05:14:42 CST
=== HEAD ===
cd8113a50a2386f1becca41fcb23d5139da567da
main
cd8113a5 fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3149078 Fri Dec 18 16:15:23 2026 bash ./run.sh
3149106 Fri Dec 18 16:15:24 2026 uv run ushareiplay
3149110 Fri Dec 18 16:15:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3321964 Sat Dec 19 05:14:41 2026 grep -E [a]ppium\.sh|[n]ode .*appium|bash \./run\.sh|uv run ushareiplay|[.]venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP_CODE=200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385344
-rw-rw-r-- 1 tony tony   357793 Dec 19 05:12 UShareIPlay.log
-rw-rw-r-- 1 tony tony    57407 Dec 19 04:57 chat.log
-rw-rw-r-- 1 tony tony    39055 Dec 18 16:14 chat_2026-12-18_16-14-13.log
-rw-rw-r-- 1 tony tony   393443 Dec 18 16:13 UShareIPlay_2026-12-18_16-13-16.log
-rw-rw-r-- 1 tony tony    47774 Dec 18 00:04 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony      640 Dec 18 00:04 chat_2026-12-18_00-04-33.log
-rw-rw-r-- 1 tony tony   119588 Dec 17 23:23 UShareIPlay_2026-12-17_23-23-30.log
-rw-rw-r-- 1 tony tony     7402 Dec 17 23:23 chat_2026-12-17_23-23-01.log
-rw-rw-r-- 1 tony tony   458911 Dec 17 22:00 UShareIPlay_2026-12-17_22-00-08.log
-rw-rw-r-- 1 tony tony    36331 Dec 17 21:45 chat_2026-12-17_21-45-12.log
-rw-rw-r-- 1 tony tony   151756 Dec 17 05:48 UShareIPlay_2026-12-17_05-48-58.log
-rw-rw-r-- 1 tony tony     5620 Dec 17 05:02 chat_2026-12-17_05-02-01.log
-rw-rw-r-- 1 tony tony   126268 Dec 17 00:51 chat_2026-12-17_00-51-35.log
-rw-rw-r-- 1 tony tony   905015 Dec 17 00:49 UShareIPlay_2026-12-17_00-49-58.log
-rw-rw-r-- 1 tony tony   508495 Dec 15 23:50 UShareIPlay_2026-12-15_23-50-25.log
=== ROOM STATE ===
{"expected_party_id": null}
27 2026-12-18 11:19:49.777667382 +0800
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3956 357793 /home/tony/github.com/forchain/logs/UShareIPlay.log
357793 2026-12-19 05:12:50.475155313 +0800
=== CHAT LOG WC ===
  731 57407 /home/tony/github.com/forchain/logs/chat.log
57407 2026-12-19 04:57:56.736334838 +0800
=== COUNTS (#597 main log, whole file) ===
W=31 E=3 C=54 D=1482 I=2059 TB=1 STOPPED=0 PAUSED=2
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
67:12-18 16:15:37 [I]start:83 - Timer manager started
73:12-18 16:15:38 [I]room_id:134 - Room ID updated: None -> FM15321640
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
1507:12-18 20:00:14 [I]stop:95 - Timer manager stopped
=== MAIN LOG TAIL ===
12-19 04:31:57 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-19 04:31:57 [D]_scan_missed_history:610 - last_chat=【soul星铲铲记】恭喜宁刮1张银铲铲卡片铲出价值80553soul币价值奖励，赶紧去试试吧！
快去看看>>
12-19 04:31:58 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-19 04:32:01 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-19 04:32:02 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-19 04:32:02 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-19 04:32:03 [D]click_element_at:144 - Clicked element at position (335, 1054)
12-19 04:32:03 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-19 04:32:03 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-19 04:32:03 [D]acquire:101 - [ui_lock] released: chat_backfill
12-19 04:36:22 [I]send_playing_message:123 - Hidden "With an Orchid - Yanni • If I Could Tell You 2000-10-03"
12-19 04:41:19 [I]send_playing_message:123 - Hidden "Forest - Busy • Animals, Classical Lullabies/Active Baby Music Workshop/Spa Zen, 50 Winter Rain Sounds for Ultimate Spa Relaxation 2022-09-10"
12-19 04:43:09 [I]_is_old_song:365 - Skipping old song (1995-04-21 < 2000-01-01): A Winter Story 麗美 (れいみぃ) Love Letter (情书)
12-19 04:43:09 [I]skip_song:207 - Attempting to skip current song
12-19 04:43:11 [I]skip_song:213 - Skipped A Winter Story by 麗美 (れいみぃ)
12-19 04:43:11 [I]handle_song_quality_check:414 - Skipped low quality song: A Winter Story
12-19 04:43:13 [I]send_playing_message:123 - Hidden "骤雨 - Cicada • 走入有雾的森林 2019-10-30"
12-19 04:47:53 [I]send_playing_message:123 - Hidden "Lua - Bright Eyes • I'm Wide Awake, It's Morning 2005-01-25"
12-19 04:52:14 [I]send_playing_message:123 - Hidden "Gay Witchcraft - Claud • Me and the Music (Explicit) 2026-10-23"
12-19 04:55:46 [I]send_playing_message:123 - Hidden "Easy To Love - Aaron Frazer • Into The Blue (Instrumentals) 2025-11-21"
12-19 04:59:27 [I]send_playing_message:123 - Hidden "FLOW THROUGH ME MEDITATION - EuGenius Sol • MANTRA MUSIC, Vol. 3 2022-06-01"
12-19 05:03:09 [I]send_playing_message:123 - Hidden "Lights Light Up - Fenne Lily • Lights Light Up 2023-01-17"
12-19 05:08:46 [I]send_playing_message:123 - Hidden "Lights Light Up - Fenne Lily • Lights Light Up 2023-01-17"
12-19 05:12:50 [I]send_playing_message:123 - Hidden "舒缓减压催眠曲 三分钟入睡 - 催眠曲 • 轻音乐舒缓放松纯音乐|重度失眠者必听催眠曲|催眠曲 一听就困|帮助睡眠的轻音乐|助眠音乐3分钟入睡|阿尔法脑波音乐|深度睡眠|冥想音乐 疗愈音乐|雨声|助眠|催眠曲|白噪音 2026-04-11"
=== EVENTS ===
DIR=artifacts/20261218-161526-48e41a06/
total 13328
drwxrwxr-x    2 tony tony     4096 Dec 19 05:14 .
drwxrwxr-x 1438 tony tony    69632 Dec 18 16:15 ..
-rw-rw-r--    1 tony tony 13556255 Dec 19 05:14 events.jsonl
-rw-rw-r--    1 tony tony      490 Dec 19 05:14 status.json
-- events tail -- （略，均为 05:14:40–05:14:41 的 state.snapshot/state.ready/automation.post_party_create.signal，anchors message_content+input_box_entry）
-- events driver/recovery recent -- （均为 05:14:23–05:14:41 的 state.ready）
-- status.json --
-rw-rw-r-- 1 tony tony 490 Dec 19 05:14 artifacts/20261218-161526-48e41a06//status.json
=== SNAP DONE ===
```

> 注：快照 2 的 `=== MAIN LOG TAIL ===` 中 05:08:46 与 05:12:50 两条记录为快照 1 之后新增；`05:08:46` 记录的文案与 05:03:09 相同（播放器重复上报同一首 `Lights Light Up`），不影响统计口径（官方窗口终点固定为首轮快照 05:08:37）。

- 快照 2 只读 `status.json`（ts `2026-12-19T05:14:56+08:00`）：`foreground_app:"Soul"`、`soul_ui_state:"InChatReady"`、`anchors:["message_content","input_box_entry"]`、`pipeline.ui_lock:"unlocked"`、`queue_size:0`、`business.party_id_current:"FM15321640"`、`party_id_target:"FM15321640"`、`timers_running:false`。
- 远程最终 `date` 复核（probe7）：`2026-12-19 05:17:31 CST`。

### 2.3 增量窗口事件溯源与异常时间线（`artifacts/20261218-161526-48e41a06/events.jsonl` + `UShareIPlay.log`，只读）

#### 2.3.1 `driver.reinit` / `recovery.*` 全量事件（整份 `events.jsonl`，共 3 组，均 INFO）

```text
30852: 2026-12-19T00:06:08+08:00 driver.reinit.start        (run56 已记录：午夜 623s 事件起点)
30853: 2026-12-19T00:12:16+08:00 driver.reinit.ok
30854: 2026-12-19T00:12:16+08:00 recovery.reinitialized  {"method": "get_page_source", "op": "read", "retry": true}
30855: 2026-12-19T00:12:16+08:00 recovery.retry          {"method": "get_page_source", "op": "read"}
32744: 2026-12-19T00:39:56+08:00 driver.reinit.start        (本轮增量：操作者 resume 同秒)
32745: 2026-12-19T00:40:08+08:00 driver.reinit.ok
32746: 2026-12-19T00:40:08+08:00 recovery.reinitialized  {"method": "get_page_source", "op": "read", "retry": true}
32747: 2026-12-19T00:40:08+08:00 recovery.retry          {"method": "get_page_source", "op": "read"}
32869: 2026-12-19T00:44:26+08:00 driver.reinit.start        (本轮增量：~130s 读事件停滞之后)
32870: 2026-12-19T00:44:36+08:00 driver.reinit.ok
32871: 2026-12-19T00:44:36+08:00 recovery.reinitialized  {"method": "get_page_source", "op": "read", "retry": true}
32872: 2026-12-19T00:44:36+08:00 recovery.retry          {"method": "get_page_source", "op": "read"}
```

- 全文件检索 `driver.reinit.error` / `recovery.failed` / `recovery.retry_failed` 均无匹配（0）；`driver.reinit.start`=3、`driver.reinit.ok`=3，全部成功。
- 增量窗口事件名计数（00:31:58–05:08:37，analyzer `EVENTS_INC`）：`state.snapshot` 9489、`state.ready` 9348、`automation.post_party_create.signal` 9348、`driver.reinit.start` 2、`driver.reinit.ok` 2、`recovery.reinitialized` 2、`recovery.retry` 2、`queue.drain.start` 3、`message.dispatch.screen` 3、`queue.drain.end` 3、`queue.enqueue` 1、`message.dispatch.suppressed` 4、`command.received` 2、`command.dispatch` 2、`command.result` 2；**`NON_INFO=[]`**（无 ERROR/WARN 级事件）。

#### 2.3.2 操作者 `!stop` 暂停/恢复（主日志 L3384–L3396）

```text
3384: 12-19 00:36:55 [C]_console_input:173 - !stop
3385: 12-19 00:36:55 [C]toggle_paused:324 - paused: True
3386: 12-19 00:36:55 [I]pause:60 - Timer manager paused
3387: 12-19 00:39:56 [C]_console_input:173 - !stop
3388: 12-19 00:39:56 [C]toggle_paused:324 - paused: False
3389: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer notice_0 skipped backlog during pause, rescheduled to 2026-12-20 00:00:00
3390: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer keyword_21 skipped backlog during pause, rescheduled to 2026-12-19 21:00:00
3391: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer keyword_22 skipped backlog during pause, rescheduled to 2026-12-19 22:00:00
3392: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer keyword_23_1 skipped backlog during pause, rescheduled to 2026-12-19 23:00:00
3393: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer theme_sleep skipped backlog during pause, rescheduled to 2026-12-19 23:00:00
3394: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer keyword_0 skipped backlog during pause, rescheduled to 2026-12-20 00:00:00
3395: 12-19 00:39:56 [I]_skip_expired_repeat_timers:175 - Timer timer_23 skipped backlog during pause, rescheduled to 2026-12-19 23:00:00
3396: 12-19 00:39:56 [I]resume:66 - Timer manager resumed
```

- 暂停时长 **181s**（00:36:55→00:39:56），进程存活、`Application stopped`=0，属控制台暂停（`toggle_paused` C 级 2 行），不计停机。`Timer manager resumed` 仅日志表述恢复调度器（其底层 `timers_running` 仍为 `false`，见 §2.5）。
- 恢复后 00:39:56 同秒发生第 1 次 `driver.reinit.start`。

#### 2.3.3 `state.ready` 间隔与读停滞（增量窗口）

- analyzer 对 `state.ready`（9348 条，00:31:54–05:10:37——含首尾边界外邻近点）计算 >30s 间隔，共 11 段：
  - `00:36:54 → 00:40:14` **200s**：其中暂停 181s（00:36:55–00:39:56）+ reinit 12s（00:39:56–00:40:08）+ 恢复就绪 ~6s。
  - `00:42:16 → 00:44:38` **142s**：**读停滞**——00:43 整分钟无任何 `state.*` 事件（00:42:10–00:44:40 间仅 5 条 `state.snapshot`），末条 `state.ready` 00:42:16 → `00:44:26 driver.reinit.start` → `00:44:36 ok` → `00:44:38 ready` 恢复。`state.ready` 在 `driver.reinit.start` 前的静默约 130s。
  - `01:48:57 → 01:49:47` 50s：用户 `小阳苏西` 进入/离开刷新在线列表的正常 UI 操作期。
  - `03:32:11 → 03:35:53` **222s**：**非停滞/非异常**——期间 `state.snapshot` 持续输出（03:32–03:36 共 151 条 `state.snapshot`，每分钟 39–52 条事件），只是 `anchors` 仅有 `["input_box_entry"]`（缺 `message_content`，非 `CommandReady`）；03:35:47–03:35:53 `chat_backfill` 关闭聊天窗后 03:35:53 恢复 `CommandReady`（anchors `message_content`+`input_box_entry`）。无 W/E/TB、无 `driver.*` 事件。
  - 其余 7 段（38/48/85/37/52/39/37s）为正常 UI 操作/切歌瞬间；无其他异常长静默。
- 注：03:32–03:35 的 222s 仅影响 `state.ready` 计数，不影响事件循环活性；不计入停滞/不可用扣减，仅在报告中披露。

#### 2.3.4 增量窗口唯一 W 的现场上下文（L3660–L3700 等）

```text
12-19 00:49:22 command.received /playlist 微光森林｜深吸一口音乐氧气 (nickname=𝐎𝐫𝐞𝐨.！🍪, silent=true)
12-19 00:50:00 [I]execute:386 - Playback started: mode=playlist, song=, requester=𝐎𝐫𝐞𝐨.！🍪   (L3613)
12-19 00:50:00 command.result playlist success:true
12-19 00:51:16 [I]edit_row:390 - Updating room title: 听歌｜微光森林
12-19 00:51:19 [I]_restore_notice_if_needed:1712 - Restoring notice to: U Share I Play ...   （flush 收尾恢复公告）
12-19 00:51:21 [D]wait_for_element_clickable:111 - Found clickable element: soul_webview
12-19 00:51:21 [D]click_element_at:144 - Clicked element at position (528, 1420)
12-19 00:51:23 [I]_run_step:533 - 点击了自定义按钮
12-19 00:51:23 [D]wait_for_element_clickable:111 - Found clickable element: edit_notice_input
12-19 00:51:23 [I]edit_row:400 - 输入了notice内容: U Share I Play ...
12-19 00:51:24 [D]wait_for_element_clickable:111 - Found clickable element: edit_notice_confirm
12-19 00:51:24 [I]edit_row:409 - 点击了确认按钮
12-19 00:51:24 [D]wait_for_element_clickable:111 - Found clickable element: soul_webview
12-19 00:51:24 [D]click_element_at:144 - Clicked element at position (190, 1424)
12-19 00:51:25 [D]wait_for_element_clickable:111 - Found clickable element: soul_webview
12-19 00:51:25 [D]click_element_at:144 - Clicked element at position (190, 1424)
12-19 00:51:26 [W]wait_for_element_clickable:119 - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul   (L3689)
12-19 00:51:27 [D]wait_for_element_clickable:111 - Found clickable element: soul_webview
12-19 00:51:28 [D]click_element_at:144 - Clicked element at position (190, 1420)
12-19 00:51:29 [I]_run_step:533 - 点击了关闭公告按钮
12-19 00:51:29 [I]_notice_after_success:192 - 成功设置notice: U Share I Play ...
12-19 00:51:30 [I]update:63 - 标题更新成功: 微光森林
```

- 该 W 是「关闭公告」`click_at_until` 循环（`room_profile.py:490-500`，`attempts=NOTICE_SHEET_RETRY_ATTEMPTS=4`）内一次 stale 后 `element_finder.py:118-120` 返回 `None`、下一轮重找成功；无外围失败、无命令失败（`/playlist` 已 `success:true` 且 `Playback started` 已发生）。非周期、非缺陷；列 P3 观察。

#### 2.3.5 增量窗口业务时间线（00:31:58 → 05:08:37，全部 #597，关键行）

- 00:34:35 首条增量日志 `send_playing_message Hidden "Back At One - Nakala"`；00:35:53 座位观察 `变更去向不明 [(6, 'disappear')]` → 全量重扫（00:35:54 Expanded → 00:36:23 Collapsed，专注人数 6→5，均 INFO）；00:36:30 `User left: 舒夏`。
- 00:36:55–00:39:56 控制台暂停/恢复（§2.3.2）。
- 00:39:56–00:40:14 第 1 次 `driver.reinit`（12s）恢复；00:40:09 `floating_entry`、00:40:14 `collapse_seats` 风险元素正常处理；00:40:16–00:40:49 重扫（专注人数 5）；00:40:59–00:41:02 chat_backfill；00:41:04/00:41:06 出歌。
- 00:41:52 `Gift received from user 'Chainer' (sent to room_owner 'Joyer')`（L3429）→ `handle_gift_receive` ×2、`cumulative_heat` ×1（`#589` 新样本）；00:42:00 `send_message Entered @Chainer 谢谢`；00:42:01 `message.dispatch.screen sent:true`；00:42:04–00:42:09 chat_backfill 正常关闭。
- 00:42:16–00:44:38 读停滞 142s → 第 2 次 `driver.reinit`（00:44:26–00:44:36，10s）自愈（§2.3.3）。
- 00:44:40 出歌；00:44:50–00:45:09 chat_backfill；00:46:19 `User entered: 旬旬、`；00:46:54 自动邀请 `旬旬、` 入座失败 INFO「已在座」；00:47:20 控制台 `/info`（Joyer）→ 00:47:38 `1/1 commands processed` 成功；00:47:36 queue.enqueue `/info`；00:49:22 `/playlist`（🍪）→ 00:50:00 `Playback started` + `success:true`；00:50:02–00:51:30 topic/title/notice 收尾（唯一 stale `soul_webview` W 自愈）；00:54:05 `User left: 旬旬、`；00:55:57 `User left: Chainer`；01:48:57 `User entered: 小阳苏西` → 01:49:47 `User left: 小阳苏西`；此后至 05:03:09 仅切歌/旧歌跳过（`skip_song` 22 次、`send_playing_message` 70 条）与 `chat_backfill` 13 次（每次 `chat_backfill` acq/rel 配对），无新命令/无 W/E/TB。
- 增量窗口事件流确认 2 条命令全部成功：`/info`（00:47:37→00:47:38，`command.result success:true`）、`/playlist 微光森林｜深吸一口音乐氧气`（00:49:22→00:50:00，`success:true`）；`queue.enqueue` 1（`/info`，source console，nickname Joyer）+ console `/playlist` 直接入队；`message.dispatch.screen sent:true` ×3（00:42:01 11 字感谢、00:50:13 26 字 topic 播报、00:51:33 12 字标题播报）。

### 2.4 快照对比与心跳

| 项 | 快照 1（05:08:37） | 快照 2（05:14:42，+6m05s） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `cd8113a50a23…` / `main`，`fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)` | 同 | 【已证实】未变（仍为 #597） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3149078`（16:15:23）/`3149106`（16:15:24）/`3149110`（16:15:24） | 同 | 【已证实】连续运行约 12h53m→12h59m，未重启 |
| 主日志行数/字节/mtime | 3954 行 / 357329 B / 05:03:09 | **3956 行 / 357793 B / 05:12:50（+2 行、+464 B）** | 【已证实】持续推进；+2 行为 `Hidden` 播放记录（05:08:46、05:12:50） |
| chat.log | 731 行 / 57407 B / 04:57:56 | 同（+0） | 【已证实】夜间无聊天消息（正常） |
| 停机/暂停 marker | `Application stopped`=0、`toggle_paused`=2（全文件仅 00:36:55/00:39:56 一对） | 同 | 【已证实】无停机；暂停已恢复 |
| W/E/TB（#597 全文件累计） | W=31 / E=3 / TB=1 | W=31 / E=3 / TB=1 | 【已证实】快照 1→2 零新增（`D` 1482、`I` 2057→2059、`C` 54） |
| events 活性 | 05:08:36 `state.ready`（CommandReady） | 05:14:41 `state.ready`（CommandReady）；events.jsonl 13409515→13556255 B | 【已证实】事件循环持续 |
| 时间间隔 | — | 6m05s（≥5 分钟要求满足） | 【已证实】 |

### 2.5 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `2026-12-18 11:19:49`，未变）。#597 全段启动标记：`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started` / `Room ID updated: None -> FM15321640`（16:15:38，唯一）/ `Room verified at startup: FM15321640`。无 `Expected party ID updated`、`end_party`/`/end`、`enter_party_hall`/`create_party_flow`、无 `Room ID updated` 除启动；`status.json`（05:08:50 与 05:14:56）`party_id_current=party_id_target=FM15321640`、`ui_lock=unlocked`、`queue_size=0`。
- **Timer 状态**：全 #597 `Timer manager started` 仅 16:15:37、`Timer manager stopped` 仅 20:00:14（操作者 `/timer`）；00:36:55 `Timer manager paused`、00:39:56 `Timer manager resumed`（与 `!stop` 暂停/恢复成对）；`Triggering timer` 仅 17:00/18:00/19:00/20:00 共 5 次；增量窗口 0 次（01:00–05:00 整点无触发）。`status.json` 两次读取均 `timers_running: false`。**12-19 15:00 观测时点尚未到达**；按停止态预期 `keyword_15 /keyword run 雷达` 不会自动触发，除非操作者重新 `/timer` 或进程重启。
- `config.local.yaml` 只读 grep：第 3/4 行注释 `#default_party_id: "FM18633292"`、`#party_restart_minutes: 600`，第 6 行 `default_party_id: "FM15321640"`，第 7 行 `party_restart_minutes: 60`；`auto_accept*` 无匹配（未覆盖），保持原样。
- 远端 dirty worktree：` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 保持未动；`logs/160`（131 B，Dec 15 02:25）、`logs/\[W\]`（131 B，Dec 14 10:19）、`温莉搜索结果.txt`（56747 B，Sep 28 17:14）、旧 chat（`chat_2026-07-09_17-30-04.log` 等）仍在，仅 `ls` 未读/未删。
- N2 无守护复查：`crontab -l` = `no crontab for tony`；`systemctl list-unit-files` 与 `systemctl --user list-unit-files` 均无 ushare/shareplay/soul unit（`no-system-units` / `no-user-units`）。

### 2.6 驱动重初始化与本轮增量关键事件时间线（复检追查所得）

- **00:31:58** run56 验收末次快照（主日志 3355 行 / 301550 B / W=30 E=3 TB=1），作为本轮增量起点。
- **00:34:35** 增量首条日志（`Hidden "Back At One - Nakala"`）。
- **00:35:53–00:36:24** 座位观察 `变更去向不明 [(6,'disappear')]` → 全量重扫（Expand 00:35:54 → Collapse 00:36:23，专注人数 6→5，INFO）；00:36:30 `User left: 舒夏`。
- **00:36:55** 控制台 `!stop` 暂停（`toggle_paused paused: True`、`Timer manager paused`）；**00:39:56** `!stop` 恢复（`paused: False`、`_skip_expired_repeat_timers` ×7、`Timer manager resumed`）。暂停 181s，进程存活。
- **00:39:56** 同秒 `events.jsonl` L32744 `driver.reinit.start` → **00:40:08** L32745 `driver.reinit.ok`（**12s**）+ L32746 `recovery.reinitialized`（method=get_page_source, op=read, retry=true）+ L32747 `recovery.retry`；主日志 L3397 `_on_driver_reinit:478 - Driver reinitialized and propagated to subscribers`；`state.ready` 于 00:40:14 恢复。无 W/E/TB、无失败事件。
- **00:40:09–00:42:09** 恢复后业务正常：`floating_entry`/`collapse_seats` 风险元素、重扫（专注人数 5）、chat_backfill、出歌；00:41:52 Chainer→Joyer 礼物处理（`Gift received`=1 / `handle_gift_receive`=2 / `cumulative_heat`=1），00:42:00–00:42:01 感谢消息 `sent:true`。
- **00:42:16 → 00:44:38** 读停滞 142s：末条 `state.ready` 00:42:16，00:43 无任何 `state.*` 事件（00:42:10–00:44:40 仅 5 条 `state.snapshot`）；**00:44:26** L32869 `driver.reinit.start` → **00:44:36** L32870 `driver.reinit.ok`（**10s**）+ L32871 `recovery.reinitialized` + L32872 `recovery.retry`；主日志 L3458 `_on_driver_reinit:478`；00:44:38 `state.ready` 恢复。
- **00:44:40–00:51:33** 恢复后业务正常：出歌、chat_backfill、`User entered: 旬旬、`（00:46:19，自动邀请已在座 INFO 00:46:54）、`/info` 成功（00:47:38，1/1）、`/playlist 微光森林｜深吸一口音乐氧气` 成功（00:50:00，`Playback started: mode=playlist` L3613）、title/topic/notice flush 成功（唯一 stale `soul_webview` W 于 00:51:26 自愈）；00:54:05 旬旬、left、00:55:57 Chainer left、01:48:57–01:49:47 小阳苏西 enter/leave。
- **03:32:11–03:35:53** `state.ready` 空窗 222s 为正常非 CommandReady 状态（`state.snapshot` 持续、anchors 仅 `input_box_entry`，非停滞）；03:35:47–03:53 chat_backfill 关闭聊天窗后恢复 CommandReady。
- **05:03:09** 快照 1 前末条日志；**05:08:37** 首轮快照；**05:08:46 / 05:12:50** 两条后续 `Hidden` 播放记录；**05:14:42** 复检快照；**05:14:56** status.json；**05:17:31** 远程 `date` 复核。
- **性质判定**：两次 reinit 均进程存活、无 `Application stopped`、Appium 200/ready、adb 双设备在线，由应用内 `with_driver_recovery` → `DriverLifecycle.reinitialize()` 自动恢复，无失败事件、无命令/座位/消息失败；但增量窗口内计数为 **2 次（≥ run56 验收节点写明的复发阈值 2 次/窗口）**，且第二次前存在约 130s 读停滞，故在 patrol §6–§7 按 P2 升级并判 A（进入修复链）。

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 各次快照 Appium HTTP 200/ready、adb 双设备、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0；任务书 §2 的停机判定（进程不存在，或主日志出现 `Application stopped`，或 Appium 无响应且 adb 连接建立不了）不成立；adb 双设备在线，也不触发「adb 连接无法建立」硬性终止。
- 两次 `driver.reinit` 均为应用内自动恢复（`with_driver_recovery` → `DriverLifecycle.reinitialize()`），远端未执行任何人工动作；未执行 `./appium.sh`、`./run.sh`、kill/restart；未投递任何 `/` 或 `:` 机器人命令。
- 服务自 00:44:38 起持续健康：主日志持续推进至 05:12:50，events `state.ready` 持续至 05:14:41，快照 2 W/E/TB 零新增。

---

## 4. 本轮执行过的远端命令（共 **52** 次 `herdr --machine ushare-play-103` 调用，全部只读；输出以 `pane read` 取回）

统计：`pane list` ×1、`pane read` ×23、`pane run` ×28。所有注入仅发往 `w1:pA`；未触碰 `w1:p1`/`w1:pB` 等面板；未执行 ssh/scp/rsync/focus/attach/server stop。

```text
# 面板核对与提示符确认（2）
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 15

# 快照脚本上传与首轮快照（4）
herdr … pane run w1:pA "echo <b64 run57_snap.sh> | base64 -d > /tmp/run57_snap.sh && bash /tmp/run57_snap.sh > /tmp/run57_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run57_snap1.done"
herdr … pane run w1:pA "cat /tmp/run57_snap1.done 2>/dev/null; wc -l /tmp/run57_snap1.out"
herdr … pane read w1:pA --source recent-unwrapped --lines 150
herdr … pane run w1:pA "cat /tmp/run57_snap1.out" + pane read --lines 132

# 快照 1 头部/暂停/状态/尾部 W/E 追查（2 次命令 + 2 次 read）
herdr … pane run w1:pA "sed -n '1,18p' /tmp/run57_snap1.out; grep toggle_paused/paused/Application stopped/Timer manager/!stop; cat artifacts/…/status.json; grep ' [W]/[E]' main | tail -12" + pane read --lines 70

# 探针 1：暂停上下文、00:51 stale W 上下文、增量 events、N2 守护、遗留物（3）
herdr … pane run w1:pA "{ sed 3380-3400; sed 3680-3700; events 00:32-05:09 non-state; crontab/systemctl; legacy ls; } > /tmp/run57_probe1.out; cat …" + pane run "cat /tmp/run57_probe1.out" + pane read --lines 110

# 探针 2：reinit/Driver reinit 行、L3350-3410 / 3420-3470 / 3620-3660 上下文（3）
herdr … pane run w1:pA "{ grep reinit|Driver rein|get_page_source|recovery|Error|[W]/[E] L>=3290; sed 3350-3410; sed 3420-3470; sed 3620-3660; } > /tmp/run57_probe2.out" + pane run "sed -n '1,140p' /tmp/run57_probe2.out" + pane read --lines 150

# 分析器上传/执行/分段读取（5 次 run + 5 次 read + 2 次 cat/cmd run）
herdr … pane run w1:pA "echo <b64 run57_an.py> | base64 -d > /tmp/run57_an.py && python3 /tmp/run57_an.py > /tmp/run57_an.out 2>&1 && echo DONE_AN > /tmp/run57_an.done"
herdr … pane run w1:pA "cat /tmp/run57_an.done; wc -l /tmp/run57_an.out; grep -n '^=== ' /tmp/run57_an.out > /tmp/run57_idx.out; cat /tmp/run57_idx.out" + pane read --lines 60
herdr … pane read w1:pA --source recent-unwrapped --lines 80
herdr … pane run w1:pA "sed -n '1,70p' /tmp/run57_an.out" + pane read --lines 78
herdr … pane run w1:pA "sed -n '63,193p' /tmp/run57_an.out" + pane read --lines 135
herdr … pane run w1:pA "{ LOCKSUM/INC_LOCKWE/MARKERS 提取 } > /tmp/run57_show.out; wc -l …" + pane run "cat /tmp/run57_show.out" + pane read --lines 180

# 修正锁统计后重传重跑与读取（1 次上传 + 3 次 run + 3 次 read）
herdr … pane run w1:pA "echo <b64 修正版 run57_an.py> | base64 -d > /tmp/run57_an.py && python3 /tmp/run57_an.py > /tmp/run57_an.out 2>&1 && echo DONE_AN2 > /tmp/run57_an2.done"
herdr … pane run w1:pA "{ LOCKSUM/INC_LOCKWE/SIG24/CHAT 提取 } > /tmp/run57_show.out; wc -l; cat /tmp/run57_show.out" + pane read --lines 180
herdr … pane run w1:pA "sed -n '572,700p' /tmp/run57_an.out" + pane read --lines 140
herdr … pane run w1:pA "wc -l /tmp/run57_an.out; grep -n '^=== ' … tail -5; tail -60 /tmp/run57_an.out" + pane read --lines 75

# 探针 3–6：03:32 空窗、事件分钟计数、读停滞窗口、事件 ctx 抽样（各 1 run + 1 read = 8）
herdr … pane run w1:pA "{ main 03:31-03:37; ev 03:31-03:37 non-state; INC timeline; sed 3660-3680; } > /tmp/run57_probe3.out; cat …" + pane read --lines 140
herdr … pane run w1:pA "{ ev 03:32-03:36 事件计数; snapshot 边界; sed 3860-3876; 每分钟事件数; } > /tmp/run57_probe4.out; cat …" + pane read --lines 110
herdr … pane run w1:pA "{ snapshot 03:33 样本; ready 03:35 样本; last ready before gap; ready 分 10 分钟计数; } > /tmp/run57_probe5.out; cat …" + pane read --lines 80
herdr … pane run w1:pA "{ 00:34-00:46 每分钟事件计数; 00:42-00:44 snapshot 边界/计数; 00:43 样本; } > /tmp/run57_probe6.out; cat …" + pane read --lines 90

# 复检快照 2（1 次 run + 2 次 read + 1 次 run 头部/status）
herdr … pane run w1:pA "bash /tmp/run57_snap.sh > /tmp/run57_snap2.out 2>&1 && echo DONE_SNAP2 > /tmp/run57_snap2.done"
herdr … pane run w1:pA "cat /tmp/run57_snap2.done 2>/dev/null; cat /tmp/run57_snap2.out" + pane read --lines 140
herdr … pane run w1:pA "sed -n '1,4p' /tmp/run57_snap2.out; cat artifacts/…/status.json; echo; grep -nE 'User (left|entered|returned):|Gift received|execute_command_messages| [W]/[E]|Traceback|toggle_paused|_on_driver_reinit' main | awk -F: '$1>3954' | tail -20" + pane read --lines 35

# 探针 7–8 与播放开始行核对（各 1 run + 1 read = 6）
herdr … pane run w1:pA "{ driver events all; counts; legacy ls; date; } > /tmp/run57_probe7.out; cat …" + pane read --lines 60
herdr … pane run w1:pA "{ Playback started/rejected INC; 00:45-00:47 context; play_mode_key 24h lines; } > /tmp/run57_probe8.out; cat …" + pane read --lines 60
herdr … pane run w1:pA "grep -nE 'Playback (started|failed|rejected)|retrying \(' main | tail -8; grep 00:4x/00:5x Playback/成功…" + pane read --lines 30
```

- 本地只读：`gh auth status`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,assignees,createdAt`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --json number,title,labels`；`gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels --limit 50`（时间戳 2026-12-19 05:12:21 CST，活跃账号 `forchain`）。
- 远端 `/tmp` 本轮新增只读辅助文件：`run57_snap.sh`、`run57_snap1.out`–`run57_snap2.out` 及 `.done`、`run57_an.py`、`run57_an.out`、`run57_an.done` / `run57_an2.done`、`run57_idx.out`、`run57_show.out`、`run57_probe1.out`–`run57_probe8.out` 及 `.done`。未删除或覆盖任何历史 `/tmp/run56_*` 等文件。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 PIDs/HEAD/status 不变、Appium 200、adb 双设备、主日志正常 | 【已证实】 | `/tmp/run57_snap1.out`、`/tmp/run57_snap2.out`；主日志持续推进 3954→3956 行；events `state.ready` 至 05:14:41。 |
| 增量窗口 2 次 `driver.reinit`（12s/10s）与 ~130s 读停滞，自愈且无失败事件 | 【已证实】 | `events.jsonl` L32744–32747、L32869–32872；主日志 L3397、L3458；`state.ready` 间隔 200s/142s；全文件 3 组 reinit、0 error / 0 recovery.failed / 0 retry_failed。 |
| 操作者 `!stop` 暂停 181s 并恢复（00:36:55–00:39:56） | 【已证实】 | 主日志 L3384–L3396；`toggle_paused`=2；无 `Application stopped`。 |
| 增量唯一 W（00:51:26 stale `soul_webview`）自愈 | 【已证实】 | L3689；00:51:27 重找成功 → 00:51:29 关闭公告/设置 notice 成功；`/playlist` 00:50:00 `success:true`。 |
| 巡检期间未做人工恢复/未重启/未投递命令 | 【已证实】 | PIDs 未变；远端仅只读探针；本地仅新增两份报告。 |
| 自有房 FM15321640 稳定、`room_state.json` 未变 | 【已证实】 | `{"expected_party_id": null}` mtime 12-18 11:19:49；#597 无 `Room ID updated`（除启动）/`Expected party ID updated`/`end_party`；`status.json` party_id 一致。 |
| Timer 保持停止态、00:36:55–00:39:56 仅 pause/resume | 【已证实】 | `Timer manager started` 仅 16:15:37、`stopped` 仅 20:00:14、`paused`/`resumed` 各 1；`Triggering timer` 全 #597 仅 5 次、增量 0；`timers_running:false`（05:08:50/05:14:56）。 |
| 03:32:11–03:35:53 `state.ready` 222s 空窗非停滞 | 【已证实】 | 期间 `state.snapshot` 持续（03:32–03:36 共 151 条，39–52 事件/分钟）；anchors 仅 `input_box_entry`（非 CommandReady）；03:35:53 恢复。 |
| run54 修复 #1/#2 旧失败未复现 | 【已证实】 | #597 `close_profile_card` 13×I（W=0）、`expand_and_find_desks` E=0、`party_setting_title` E=0、`Failed to open party settings panel`=0；座检收起 80/80；`_toggle 展开` W 3 次均为 run56 段内、增量 0 新发。 |
| run54 #3 radar 与 #1 `AlreadyRoomAdmin` 精确分支 | 【未验证】 | #597 两 marker 均 0；24h 内相关均为 #596 12-18 历史。Timer 停止、15:00 未到，无样本。 |
| #589 收礼去重（增量 1 件样本） | 【已证实（样本正常）】 | 00:41:52 Chainer→Joyer：`Gift received`=1、`handle_gift_receive`=2、`cumulative_heat`=1，感谢消息 00:42:01 `sent:true`，无重复 dispatch。 |
| #592/#593 锁平衡 | 【已证实（状态平衡）】 | 增量 chat_backfill 13/13、ui_lock 29/29、scan_missed 13、LOCK_W_E=0、TB_IN_LOCK=0；24h 83/83、403/403、103、73、TB_IN_LOCK=1（00:13:01 历史 TB）；#597 52/52、229/229、52、29、1。脚本化 AC-E2E 仍未做。 |
| #587 `:next` 正序 | 【未验证（无样本）】 | `Clicked next button`/`正在添加` = 0（24h/增量/#597）。 |
| #596 新功能真机触发 | 【未验证】 | 9 个 marker 在 #597/增量/24h 均 0。 |
| N2 无守护 | 【已证实】 | `no crontab for tony`；system/user unit 均无 ushare/shareplay/soul。 |
| 遗留物 `160` / `\[W\]` / `温莉搜索结果.txt` / 旧 chat | 【已证实（存在，未动）】 | `ls -la` 实测 131 B / 131 B / 56747 B；旧 chat 列表仍在；未读内容/未删。 |
