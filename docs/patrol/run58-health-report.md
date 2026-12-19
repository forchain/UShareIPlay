# run58 巡检第一步：远端健康检查（进程/Appium/adb 全程健康、无停机、未做人工恢复；当前构建 #598 运行约 3h59m，增量窗口 0 次 `driver.reinit` / 0 次超时；Timer 随 #598 重启恢复运行并整点触发 5 次）

- 主控 task：`task_d222e9206283`；dispatch：`ctx_7a5e32b4cad4`；轮次：run58（2026-12-19 10:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-19 10:05:31 CST`**（`/tmp/run58_snap1.out`；采集区间 10:05:30–10:05:31）。
- 满足 ≥5 分钟间隔的复检快照：**远端 `2026-12-19 10:14:08 CST`**（`/tmp/run58_snap2.out`；距首轮 **8m37s = 517s**）。
- 当前构建：**#598（`52e2f00f154c25c1f41e8eb6b9196290e27c913a`，`fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避 (#598)`，tag/release `v0.348.1`）**；2026-12-19 06:06:37 CST 启动，至快照 1 已连续运行约 **3h58m54s**（进程 06:06:23/24 起，见 §2.1）。
- 关联报告：[run58-patrol-report.md](./run58-patrol-report.md)。
- **重要发现（本轮增量窗口 05:14:42→10:05:31）**：
  1. **进程/Appium/adb 全程健康，无停机、无人工恢复**：PIDs、HEAD、Appium 200/ready、adb 双设备在快照 1/2 均未变；`Application stopped`=0；主日志持续推进（972 行→977 行）；#598 增量段 `W=3 / E=0 / TB=0`。
  2. **#598 上线后 `driver.reinit` 未复发**：增量窗口 05:14:42→10:05:31 内 `driver.reinit.start/ok/error`、`driver.request_timeout`、`recovery.*` 均为 **0**；`recovery.failed`/`recovery.retry_failed` 全 24h 为 **0**。24h 窗口内 3 组 reinit（#597 午夜 `00:06:08→00:12:16` 623s、`00:39:56→00:40:08` 12s、`00:44:26→00:44:36` 10s）均为 run57 已记录的历史事件，全部早于 #598 部署（06:06）。
  3. **增量窗口只有 3 条 W（同一事件簇、自愈）**：`07:34:46 [W]_handle_occupied_seat:1288 - No occupant for seat 10`、`07:34:57` 与 `07:35:07 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds`。三者均发生在 `𝐎𝐫𝐞𝐨.！🍪` 07:34:31 进房后的 4 命令批次（`/recommend off`、`/gift`、`/admin 1`、`/seat 3`）内；`close_button` 紧随成功点击（07:34:58、07:35:07）、命令全部处理（`4/4 commands processed` 07:35:22），无失败回执、无 Traceback。
  4. **`state.ready` 增量窗口相邻间隔最大值 96s**（`07:34:31→07:36:07`，1 次 >90s），全程落在该进房批次 + 座位重扫 + `chat_backfill` 的 `ui_lock` 工作期间（主日志持续输出、无 `driver.*`/超时事件）；非驱动读停滞。其余 >30s 间隔 9 段，均为整点 Timer 命令、进房自动命令/座检或 `chat_backfill`（§2.3）。
  5. **Timer 随 #598 进程重启恢复运行**：`06:06:37 Loaded 33 timers from database / Loaded 33 timers on startup / Timer manager started`；`status.json` `timers_running: true`（10:05:30 / 10:14:00）。`07:00`、`08:00`、`09:00`、`10:00` 均触发：`playlist_7`、`playlist_8`、`keyword_9`+`theme_morning`、`playlist_10`（共 5 次 `Triggering timer`），对应命令均 `success:true`（`Playback started` 4 次）。操作者 12-18 20:00:14 `/timer` 停止不跨进程持久化 —— 这一点已由本轮重启直接观察，列为 P3 运营观察项（详见 patrol §3.2）。
  6. **增量唯一待看业务样本**：09:42:09 `蛋蛋` 自然语言 `:next F**k This Job` → `正在添加 …` → 09:42:28 `Clicked next button` → `Next Queue emptied` 09:43:31，`#587 :next` 首次获得真机样本且正序；无 W/E/TB。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list/read/run`（另有 `herdr machine list` 核对）；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录；命令清单见 §4。 |
| 2 | 面板按 `pane list` 复核，仅向 `w1:p1`/`w1:pB` 注入恢复命令（如真停机） | **遵守（未触发恢复）**。`pane list` 复核结果与 run57 一致（§1）；全程只向 `w1:pA` 注入只读脚本/`cat`/`sed`/`grep` 短命令；未触碰 `w1:p1`、`w1:pB`、`w1:p9`、`w1:p5`、`w1:pC`、`w1:p3`、`w1:p6`、`w2:p1`。 |
| 3 | 长脚本 base64 上传到 `/tmp/run58_*` 再执行；输出重定向到 `/tmp/run58_*.out` 再 `pane read` 取回 | **遵守**。上传 `/tmp/run58_snap.sh`、`/tmp/run58_an.py`、`/tmp/run58_probe0.sh`–`probe4.sh`；输出全部落 `/tmp/run58_*.out`，`pane run` 只发上传、启动、`cat`/`sed`/`grep` 短命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。首次注入前确认 `w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $`；后续每条命令均等待返回提示符后再执行。 |
| 5 | 健康时不重启任何服务、不 kill 任何进程、不向机器人投递任何命令；停机才按 §2 恢复，仅 adb 硬性失败才终止 | **遵守（未触发恢复）**。各快照进程存活、Appium 200/ready、adb 双设备在线、`Application stopped`=0；未执行 `./appium.sh`、`./run.sh`、kill/restart；未向机器人投递任何 `/` 或 `:` 命令。 |
| 6 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp/run5x_*` | **遵守**。两次快照 `git status --short` 一致（` M appium.sh`、`?? 200`、`?? 260`、`?? 300`）；未 checkout/提交/清理；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 仅列目录未读/未删；`data/room_state.json`、`config.local.yaml` 仅只读；`/tmp` 只新增 `run58_*`。 |
| 7 | 不改产品代码；只新增 `docs/patrol/run58-*.md`；不要 `git add`/`commit`/`push` | **遵守**。本地仅新增 `docs/patrol/run58-health-report.md` 与 `docs/patrol/run58-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 8 | 不制造动作：服务健康就不重启、不拉代码、不合并、不部署 | **遵守**。HEAD 未变（仍 `52e2f00`）；未拉代码/合并/部署/重启；仅只读探针与本地报告撰写。 |
| 9 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未触发）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（10:05:31） | **进程/服务健康；主日志推进至 10:04:53（972 行 / 85313 B）；#598 全段 W=3 E=0 TB=0** | HEAD `52e2f00`；Appium HTTP 200 `ready:true` v2.13.1；adb 两台 `device`；SharePlay PIDs `3334672/3334700/3334703`（06:06:23/24 起）；`STOPPED=0`、`PAUSED=0`。 |
| 复检快照 2（10:14:08，间隔 8m37s） | **进程未重启；日志持续推进；W/E/TB 计数不变** | PIDs/HEAD/Appium/adb/git status 均未变；主日志 977 行 / 85851 B / mtime 10:14:03（+5 条记录：2 条 `Hidden` 播放记录 + 10:14:02 `request_full_scan`/`acquire` + 10:14:03 `expand`）；chat.log 123 行 / 9174 B（+6 行，正常聊天/多行记录）；`W=3 E=0 TB=0` 与快照 1 一致；`events.jsonl` `state.ready` 持续至 10:14:00。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200/ready、adb 双设备、无 `Application stopped`；任务书 §3 停机判定不成立；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 当前构建 | **#598（`52e2f00`）** 自 12-19 06:06:37 运行约 3h58m54s，至复检时 4h07m23s | 启动日志 06:06:37 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started` / `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`。 |
| 驱动重初始化 | **#598 后增量窗口 0 次 reinit / 0 次 `driver.request_timeout` / 0 次 recovery 失败事件** | 24h 窗口内的 3 组 reinit（00:06:08→00:12:16、00:39:56→00:40:08、00:44:26→00:44:36）全部属于 #597（run57 已记录、旧 `ctx={}`）；`events.jsonl`（#598）= `reinit.start=0 ok=0 error=0 recovery.failed=0 recovery.retry_failed=0`。 |
| `state.ready` 间隔（增量） | **最大 96s（07:34:31→07:36:07），1 次 >90s；为进房 4 命令批次 + 座检重扫 + `chat_backfill` 的 `ui_lock` 工作期，非读停滞** | `events.jsonl` `state.ready` n=9920（05:14:43–10:05:30）；>30s 间隔 10 段（§2.3/patrol §2.4）；该段主日志 07:34:31–07:36:07 连续输出命令/弹窗/重扫/chat_backfill 记录，无 `driver.*`/timeout 事件。 |
| 增量窗口唯一 W/E/TB | **W=3 / E=0 / TB=0** | 07:34:46 `No occupant for seat 10`、07:34:57 / 07:35:07 `close_button_1` 1.5s 未找到（随后 `close_button` 成功点击）；同一进房命令批次内自愈。 |
| 当前房间/业务状态 | **自有房 FM15321640 稳定** | `data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime 12-18 11:19:49 未变）；#598 仅启动 `Room ID updated: None -> FM15321640` 1 次、`Room verified at startup`；无 `Expected party ID updated`/`end_party`/`enter_party_hall`/`create_party_flow`；`status.json` `party_id_current/target=FM15321640`、`ui_lock:unlocked`、`queue_size:0`。 |
| Timer 状态 | **true（随 #598 重启恢复）；07/08/09/10 整点共 5 次触发** | `06:06:37 Timer manager started`；`status.json timers_running:true`（10:05:30 / 10:14:00）；`Triggering timer`：07:00 `playlist_7`、08:00 `playlist_8`、09:00 `keyword_9`+`theme_morning`、10:00 `playlist_10`；对应命令均 `success:true`。 |
| 24h/增量高风险项 | **无周期性 WARNING/ERROR；#598 段 0 新 Traceback；24h TB=2 均为历史滚入** | 详见 patrol §2–§3；#598 后无 reinit/超时，判定 B（不进入修复链，见 patrol §7）。 |
| 复检窗口（10:05:31–10:14:08） | **无新增 W/E/TB；主日志 +5 条；events 持续推进** | 快照 2 `W=3 E=0 TB=0` 不变；`events.jsonl` `state.ready` 至 10:14:00；`status.json` ts `2026-12-19T10:14:00+08:00`。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-19 10:05 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是** |
| `w1:p9` | `cd /home/tony/github.com/forchain/UShareIPlay && git log --oneline -1 && date`（shell） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮全部只读脚本与探针在此执行） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 面板与 run57 一致；本轮所有脚本、分析、探针均在 `w1:pA` 执行；未触碰其他面板内容，未向 `w1:p1`/`w1:pB` 注入任何命令。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-19 10:05:31 CST`，`/tmp/run58_snap1.out`）

```text
=== TS ===
REMOTE 2026-12-19 10:05:31 CST
=== HEAD ===
52e2f00f154c25c1f41e8eb6b9196290e27c913a
main
52e2f00f fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避 (#598)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3334672 Sat Dec 19 06:06:23 2026 bash ./run.sh
3334700 Sat Dec 19 06:06:24 2026 uv run ushareiplay
3334703 Sat Dec 19 06:06:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3389764 Sat Dec 19 10:05:30 2026 grep -E [a]ppium\.sh|[n]ode .*appium|bash \./run\.sh|uv run ushareiplay|[.]venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP_CODE=200
=== ADB DEVICES ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== LOG FILES (recent) ===
total 385440
-rw-rw-r-- 1 tony tony    85313 2026-12-19 10:04 UShareIPlay.log
-rw-rw-r-- 1 tony tony     8702 2026-12-19 10:02 chat.log
-rw-rw-r-- 1 tony tony   360567 2026-12-19 06:05 UShareIPlay_2026-12-19_06-05-46.log
-rw-rw-r-- 1 tony tony    57407 2026-12-19 04:57 chat_2026-12-19_04-57-56.log
-rw-rw-r-- 1 tony tony    39055 2026-12-18 16:14 chat_2026-12-18_16-14-13.log
-rw-rw-r-- 1 tony tony   393443 2026-12-18 16:13 UShareIPlay_2026-12-18_16-13-16.log
-rw-rw-r-- 1 tony tony    47774 2026-12-18 00:04 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony      640 2026-12-18 00:04 chat_2026-12-18_00-04-33.log
...（其余历史文件与 run57 一致；`160` 131 B、旧 chat 等均在）
=== ROOM STATE ===
{"expected_party_id": null}
27 2026-12-18 11:19:49.777667382 +0800
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  972 85313 UShareIPlay.log
85313 2026-12-19 10:04:53.146569989 +0800
=== CHAT LOG WC ===
 117 8702 chat.log
8702 2026-12-19 10:02:20.905994535 +0800
=== COUNTS (main log, whole file) ===
TOTAL=904 W=3 E=0 C=5 D=343 I=553 TB=0 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
1:12-19 06:06:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-19 06:06:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-19 06:06:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-19 06:06:37 [I]start:78 - Loaded 33 timers on startup
67:12-19 06:06:37 [I]start:83 - Timer manager started
73:12-19 06:06:38 [I]room_id:134 - Room ID updated: None -> FM15321640
74:12-19 06:06:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-19 10:02:11 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_entry
12-19 10:02:12 [D]click_element_at:144 - Clicked element at position (405, 466)
12-19 10:02:12 [I]edit_row:390 - Updating room title: 听歌｜R&B
12-19 10:02:13 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_input
12-19 10:02:13 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_confirm
12-19 10:02:15 [I]_title_after_success:216 - Updated current title to: R&B
12-19 10:02:15 [D]wait_for_element:59 - Found  element: room_name_in_dialog
12-19 10:02:15 [I]ensure_closed:757 - Room info window is open, attempting to close via close_drawer UI action
12-19 10:02:15 [D]wait_for_element_clickable:111 - Found clickable element: room_info_close
12-19 10:02:16 [D]wait_for_element_disappear:142 - Element room_info_close disappeared dynamically
12-19 10:02:16 [I]ensure_closed:759 - Successfully closed room info window via close_drawer
12-19 10:02:16 [I]clear_pending_ui_update:1450 - Cleared pending theme UI update flag
12-19 10:02:16 [I]update:63 - 标题更新成功: R&B
12-19 10:02:17 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-19 10:02:18 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-19 10:02:18 [I]send_message:203 - Entered message (attempt 1): 标题已更新为: R&B
12-19 10:02:18 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-19 10:02:20 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: R&B
12-19 10:04:48 [I]_is_old_song:365 - Skipping old song (1997-01-18 < 2000-01-01): Come a Little Closer (Album Version) Brandy Full Moon
12-19 10:04:48 [I]skip_song:207 - Attempting to skip current song
12-19 10:04:50 [I]skip_song:213 - Skipped Come a Little Closer (Album Version) by Brandy
12-19 10:04:50 [I]handle_song_quality_check:414 - Skipped low quality song: Come a Little Closer (Album Version)
12-19 10:04:53 [I]send_playing_message:123 - Hidden "In Love Again - Jessica Mauboy • Beautiful 2013-10-07"
=== EVENTS ===
DIR=artifacts/20261219-060627-94198657/
total 5376
-rw-rw-r-- 1 tony tony 5418557 Dec 19 10:05 events.jsonl
-rw-rw-r-- 1 tony tony     489 Dec 19 10:05 status.json
-- events tail --
{"schema_version": 1, "ts": "2026-12-19T10:05:28+08:00", "level": "INFO", "event": "automation.post_party_create.signal", "run_id": "20261219-060627-94198657", "ctx": {"signal": "command_ready"}}
{"schema_version": 1, "ts": "2026-12-19T10:05:30+08:00", "level": "INFO", "event": "state.snapshot", "run_id": "20261219-060627-94198657", "ctx": {"foreground_app": "Soul", "anchors": ["message_content", "input_box_entry"]}}
{"schema_version": 1, "ts": "2026-12-19T10:05:30+08:00", "level": "INFO", "event": "state.ready", "run_id": "20261219-060627-94198657", "ctx": {"name": "CommandReady", "anchors": ["message_content", "input_box_entry"], "foreground_app": "Soul"}}
{"schema_version": 1, "ts": "2026-12-19T10:05:30+08:00", "level": "INFO", "event": "automation.post_party_create.signal", "run_id": "20261219-060627-94198657", "ctx": {"signal": "command_ready"}}
-- events driver/recovery recent --
（无）
-- events reinit counts --
reinit.start=0 reinit.ok=0 reinit.error=0 recovery.failed=0 recovery.retry_failed=0
-- status.json --
{
  "foreground_app": "Soul",
  "soul_ui_state": "InChatReady",
  "qqmusic_ui_state": "Unknown",
  "anchors": ["message_content", "input_box_entry"],
  "pipeline": {"ui_lock": "unlocked", "queue_size": 0},
  "business": {
    "party_id_current": "FM15321640",
    "party_id_target": "FM15321640",
    "timers_running": true,
    "playback_info_summary": null
  },
  "schema_version": 1,
  "run_id": "20261219-060627-94198657",
  "ts": "2026-12-19T10:05:30+08:00"
}
=== SNAP DONE ===
```

### 2.2 满足间隔要求的复检快照（远端 `2026-12-19 10:14:08 CST`，距首轮 8m37s，`/tmp/run58_snap2.out`）

```text
=== TS ===
REMOTE 2026-12-19 10:14:08 CST
=== HEAD ===
52e2f00f154c25c1f41e8eb6b9196290e27c913a
main
52e2f00f fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避 (#598)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3334672 Sat Dec 19 06:06:23 2026 bash ./run.sh
3334700 Sat Dec 19 06:06:24 2026 uv run ushareiplay
3334703 Sat Dec 19 06:06:24 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3393079 Sat Dec 19 10:14:07 2026 grep -E [a]ppium\.sh|[n]ode .*appium|bash \./run\.sh|uv run ushareiplay|[.]venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP_CODE=200
=== ADB DEVICES ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== LOG FILES (recent) ===
total 385440
-rw-rw-r-- 1 tony tony    85851 2026-12-19 10:14 UShareIPlay.log
-rw-rw-r-- 1 tony tony     9174 2026-12-19 10:12 chat.log
（其余文件与快照 1 一致）
=== ROOM STATE ===
{"expected_party_id": null}
27 2026-12-18 11:19:49.777667382 +0800
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  977 85851 UShareIPlay.log
85851 2026-12-19 10:14:03.345850105 +0800
=== CHAT LOG WC ===
 123 9174 chat.log
9174 2026-12-19 10:12:08.375064711 +0800
=== COUNTS (main log, whole file) ===
TOTAL=909 W=3 E=0 C=5 D=344 I=557 TB=0 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
（与快照 1 相同：1/5/65/66/67/73/74 行）
=== MAIN LOG TAIL ===
...（10:04:53 之后新增）
12-19 10:08:11 [I]send_playing_message:123 - Hidden "By Your Side - Sade • Lovers Rock 2000-11-07"
12-19 10:12:38 [I]send_playing_message:123 - Hidden "Lifetime (From "Star" Season 2) - Star Cast/Ryan Destiny/Quavo • Lifetime (From "Star" Season 2) 2018-04-05"
12-19 10:14:02 [I]_request_full_scan:641 - Visible seat band changed while seat identity is unknown (no numeric seat label anchor); triggering full rescan.
12-19 10:14:02 [D]acquire:95 - [ui_lock] acquired: seat_expansion
12-19 10:14:03 [I]expand:355 - Expanded seat panel
=== EVENTS ===
DIR=artifacts/20261219-060627-94198657/
-rw-rw-r-- 1 tony tony 5613321 Dec 19 10:14 events.jsonl
-rw-rw-r-- 1 tony tony     489 Dec 19 10:14 status.json
-- events tail -- （10:13:58–10:14:00 的 state.snapshot/state.ready/automation.post_party_create.signal；anchors message_content+input_box_entry）
-- events reinit counts --
reinit.start=0 reinit.ok=0 reinit.error=0 recovery.failed=0 recovery.retry_failed=0
-- status.json --
ts=2026-12-19T10:14:00+08:00，foreground_app=Soul，soul_ui_state=InChatReady，
ui_lock=unlocked，queue_size=0，party_id_current=target=FM15321640，timers_running=true
=== SNAP DONE ===
```

- 快照 2 仅比快照 1 新增 5 条主日志记录（2 条 `Hidden` 播放记录、10:14:02 `request_full_scan`/`acquire: seat_expansion`、10:14:03 `expand:355`），W/E/TB 计数不变；chat.log 从 117 行/8702 B → 123 行/9174 B（mtime 10:02:20 → 10:12:08），为正常多行聊天记录。

### 2.3 增量窗口 `state.ready` 间隔与工作期（`events.jsonl`，只读）

- 增量 05:14:42–10:05:31：`state.ready` n=9920，`state.snapshot` n=9921；相邻 `state.ready` 间隔 **>30s 共 10 段，>90s 仅 1 段，最大值 96s**：

```text
06:06:12 → 06:07:35  83s   # 部署重启边界（#597 → #598，06:06:23–06:06:37 切换 + 启动首扫）
07:00:00 → 07:00:54  54s   # Timer playlist_7 执行（/playlist 07:00:01→07:00:42，Playback started 07:00:42）
07:28:42 → 07:29:24  42s   # /seat 3 命令执行（07:29:25→07:29:38，seat_expansion/在线列表刷新）
07:34:31 → 07:36:07  96s   # 用户 🍪 进房后 4 命令批次 + 座位展开重扫 + chat_backfill（§2.4）
08:00:01 → 08:00:55  54s   # Timer playlist_8 执行（08:00:02→08:00:43，Playback started 08:00:43）
08:11:53 → 08:13:05  72s   # 蛋蛋 进房自动邀请 + 座位重扫 + chat_backfill
09:00:15 → 09:00:56  41s   # Timer 09:00 的 playlist 结果收尾（09:00:16→09:00:54）
09:14:41 → 09:16:01  80s   # Tate 进房自动邀请 + 座位重扫 + chat_backfill
09:40:01 → 09:40:34  33s   # focus divergence 座位展开重扫（09:40:03→09:40:34）
10:00:01 → 10:01:07  66s   # Timer playlist_10 执行（10:00:02→10:00:54，Playback started 10:00:54）
```

- 上述 10 段期间主日志均持续有 `ui_lock` 工作日志（命令/座位面板/`chat_backfill`），**无任何 `driver.reinit.*` / `driver.request_timeout` / `recovery.*` 事件**，无读取停滞证据；其中 96s 段完整覆盖 07:34:31–07:35:22 的 4 命令批次（`/recommend off`、`/gift`、`/admin 1`、`/seat 3`）与 07:35:23–07:36:07 的座位展开重扫/`chat_backfill`。

### 2.4 用户进房命令批次与增量 3 条 W 的现场（`UShareIPlay.log` 只读）

- 07:34:31 `User entered: 𝐎𝐫𝐞𝐨.！🍪` → `check_seats_on_entry` 找到座位 10 预约并自动续期 22h → `acquire: seat_check:10` → 07:34:46 `[W]_handle_occupied_seat:1288 - No occupant for seat 10`（座检瞬态）→ 07:34:47 `Collapsed seat panel`/释放锁。
- 同批 4 条进房联动命令：`/recommend off`（07:34:48 result success）、`/gift`（07:34:59 success `love U 送你啦 @𝐎𝐫𝐞𝐨.！🍪`）、`/admin 1`（07:35:08 success `Invited 𝐎𝐫𝐞𝐨.！🍪 as administrator`）、`/seat 3`（07:35:22 result success=false，业务回执 `User 𝐎𝐫𝐞𝐨.！🍪 has no empty adjacent seat`，INFO 级静默；非故障）。礼物弹窗/房管确认框关闭各出现一次 `close_button_1` 1.5s 未找到 W（07:34:57、07:35:07），随后 `Found clickable element: close_button` 并点击成功（07:34:58、07:35:07）、`资料卡已收起`（07:34:59、07:35:08）、`4/4 commands processed`（07:35:22）。无失败回执、无 Traceback。
- 07:35:23–07:36:07：`focus_count 3->4` 背离 → `seat_expansion` 展开重扫（发现座位 10 `管理(𝐎𝐫𝐞𝐨.！🍪)`）→ `chat_backfill`（`Own message skipped, not dispatched: souler[Joyer]说：糖糖，欢迎回家`）正常关闭。07:36:07 `state.ready` 恢复。
- 结论：增量唯一 W 簇为**同一用户进房事件的瞬态**，当场自愈、非周期、非缺陷。

### 2.5 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `12-18 11:19:49` 未变）。#598 启动标记：`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started` / `Room ID updated: None -> FM15321640`（06:06:38，唯一）/ `Room verified at startup: FM15321640`。无 `Expected party ID updated`、`end_party`/`/end`、`enter_party_hall`/`create_party_flow`、无 `Room ID updated` 除启动；`status.json`（10:05:30 与 10:14:00）`party_id_current=party_id_target=FM15321640`、`ui_lock=unlocked`、`queue_size=0`。
- **Timer 状态**：`06:06:37` 启动 `Loaded 33 timers` + `Timer manager started`，`timers_running:true`；`Triggering timer` 共 5 次（07:00 `playlist_7`、08:00 `playlist_8`、09:00 `keyword_9`+`theme_morning`、10:00 `playlist_10`），均成功；操作者 12-18 20:00:14 的 `/timer` 停止**未跨进程持久化**（重启后恢复运行）。15:00 `keyword_15` 时点尚未到达；当前运行态下预期 15:00 会自动触发。
- `config.local.yaml` 只读 grep：第 3/4 行注释 `#default_party_id: "FM18633292"`、`#party_restart_minutes: 600`，第 6 行 `default_party_id: "FM15321640"`，第 7 行 `party_restart_minutes: 60`；无 `http_timeout`/`recovery_delay` 覆盖（appium 配置取 `config.yaml:719 http_timeout: 90`）。
- 远端 dirty worktree：` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 两次快照一致未动；`logs/160`（131 B，Dec 15 02:25）等遗留物未动。

### 2.6 快照对比与心跳

| 项 | 快照 1（10:05:31） | 快照 2（10:14:08，+8m37s） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `52e2f00f154c25c1f41e8eb6b9196290e27c913a` / `main`，`fix(appium): 驱动读请求有界超时并为 driver.reinit 补充上下文与退避 (#598)` | 同 | 【已证实】未变（仍为 #598） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3334672`（06:06:23）/`3334700`（06:06:24）/`3334703`（06:06:24） | 同 | 【已证实】连续运行约 3h59m→4h08m，未重启 |
| 主日志行数/字节/mtime | 972 行 / 85313 B / 10:04:53 | **977 行 / 85851 B / 10:14:03（+5 行、+538 B）** | 【已证实】持续推进；+5 行为 2 条 `Hidden` + 3 条座位展开记录 |
| chat.log | 117 行 / 8702 B / 10:02:20 | **123 行 / 9174 B / 10:12:08（+6 行、+472 B）** | 【已证实】正常新增聊天记录 |
| 停机/暂停 marker | `Application stopped`=0、`toggle_paused`=0 | 同 | 【已证实】无停机/暂停 |
| W/E/TB（#598 全文件累计） | W=3 / E=0 / TB=0 | W=3 / E=0 / TB=0 | 【已证实】快照 1→2 零新增（D 343→344、I 553→557、C=5） |
| events 活性 | 10:05:30 `state.ready`（CommandReady） | 10:14:00 `state.ready`（CommandReady）；events.jsonl 5418557→5613321 B | 【已证实】事件循环持续 |
| 时间间隔 | — | 8m37s（517s，≥5 分钟要求满足） | 【已证实】 |

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 各次快照 Appium HTTP 200/ready、adb 双设备在线、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0；任务书 §3 的停机判定（Appium 停、SharePlay 停、主日志出现 `Application stopped`、adb 建链失败）不成立。
- 未执行 `./appium.sh`、`./run.sh`、kill/restart；未向 `w1:p1`/`w1:pB` 注入任何内容；未投递任何 `/` 或 `:` 机器人命令。
- #598 自 06:06:37 起持续健康：主日志推进至 10:14:03、events `state.ready` 持续至 10:14:00，两次快照 W/E/TB 零新增。

---

## 4. 本轮执行过的远端命令（共 **58** 次 `herdr --machine ushare-play-103` 调用：`pane list` ×1、`pane read` ×28、`pane run` ×29；另有 `herdr machine list` ×1 核对 machine 状态）

所有注入仅发往 `w1:pA`；未触碰 `w1:p1`/`w1:pB` 等面板；未执行 ssh/scp/rsync/focus/attach/server stop。执行时段：远端 `2026-12-19 10:05:31–10:14:08 CST`（session 内顺序执行）。

```text
# 面板核对与提示符确认（2）
herdr machine list
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 12

# 快照 1 上传/执行/取回（3）
herdr … pane run w1:pA "echo <b64 run58_snap.sh> | base64 -d > /tmp/run58_snap.sh && bash /tmp/run58_snap.sh > /tmp/run58_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run58_snap1.done"
herdr … pane run w1:pA "cat /tmp/run58_snap1.out"
herdr … pane read w1:pA --source recent-unwrapped --lines 200

# 探针 0：文件首末条/W-E-C/Timer/reinit/chat 样本/artifacts 列表（pane run 上传+执行、cat 输出）
herdr … pane run w1:pA "echo <b64 run58_probe0.sh> | base64 -d > /tmp/run58_probe0.sh && bash /tmp/run58_probe0.sh > /tmp/run58_probe0.out 2>&1 && echo DONE_P0 > /tmp/run58_probe0.done"
herdr … pane run w1:pA "cat /tmp/run58_probe0.out"

# 分析器：上传（两次：初版正则修正后重传）/执行/分节 sed 取回（764 行输出）
herdr … pane run w1:pA "echo <b64 run58_an.py> | base64 -d > /tmp/run58_an.py && python3 /tmp/run58_an.py > /tmp/run58_an.out 2>&1 && echo DONE_AN2 > /tmp/run58_an2.done"
herdr … pane run w1:pA "sed -n '1,100p' /tmp/run58_an.out"（及 100–210 / 203–340 / 340–478 / 478–612 / 612–764 同法）
herdr … pane run w1:pA "grep -n '^=====' /tmp/run58_an.out"

# 探针 1：07:29–07:36 / 06:59–07:02 / 09:39–09:45 主日志、`:next` 与 WEC 上下文、各时间窗 events 明细
herdr … pane run w1:pA "echo <b64 run58_probe1.sh> | base64 -d > /tmp/run58_probe1.sh && bash /tmp/run58_probe1.sh > /tmp/run58_probe1.out 2>&1 && echo DONE_P1 > /tmp/run58_probe1.done"
herdr … pane run w1:pA "sed -n '1,118p' /tmp/run58_probe1.out"（及 118–225 / 225–353 同法）

# 探针 2：state.ready 间隔上下文主日志（07:35/08:11/09:14/09:40）与 startup 日志
herdr … pane run w1:pA "echo <b64 run58_probe2.sh> | base64 -d > /tmp/run58_probe2.sh && bash /tmp/run58_probe2.sh > /tmp/run58_probe2.out 2>&1 && echo DONE_P2 > /tmp/run58_probe2.done"
herdr … pane run w1:pA "sed -n '1,140p' /tmp/run58_probe2.out"（及 141–203）

# 探针 3：`抓住糖糖`/`舒夏` 回声候选上下文、config.yaml/local http_timeout、增量窗口命令事件明细
herdr … pane run w1:pA "echo <b64 run58_probe3.sh> | base64 -d > /tmp/run58_probe3.sh && bash /tmp/run58_probe3.sh > /tmp/run58_probe3.out 2>&1 && echo DONE_P3 > /tmp/run58_probe3.done"
herdr … pane run w1:pA "sed -n '1,80p' /tmp/run58_probe3.out"

# 探针 4：24h/增量 Timer 触发与 #596 feature markers（chat 文件）+ chat 各文件记录数
herdr … pane run w1:pA "echo <b64 run58_probe4.sh> | base64 -d > /tmp/run58_probe4.sh && bash /tmp/run58_probe4.sh > /tmp/run58_probe4.out 2>&1 && echo DONE_P4 > /tmp/run58_probe4.done"
herdr … pane run w1:pA "cat /tmp/run58_probe4.out"

# 复检快照 2 执行/取回
herdr … pane run w1:pA "bash /tmp/run58_snap.sh > /tmp/run58_snap2.out 2>&1 && echo DONE_SNAP2 > /tmp/run58_snap2.done"
herdr … pane run w1:pA "cat /tmp/run58_snap2.out"
herdr … pane run w1:pA "sed -n '1,30p' /tmp/run58_snap2.out"
```

- 本地只读：`date`、`git log/status`、读取 run57 两份报告与 run54/run56/run33/run34 历史口径；`gh auth status`（活跃 `forchain`）；三条 `gh issue list --repo forchain/UShareIPlay …` 查询（10:13:58 CST，输出均 `[]`，见 patrol §4）。
- 远端 `/tmp` 本轮新增只读辅助文件：`run58_snap.sh`、`run58_snap1.out`/`.done`、`run58_snap2.out`/`.done`、`run58_an.py`、`run58_an.out`/`.done`/`run58_an2.done`、`run58_probe0.sh`–`probe4.sh` 及其 `.out`/`.done`。未删除或覆盖任何历史 `/tmp/run56_*`/`run57_*` 文件。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 PIDs/HEAD/status 不变、Appium 200、adb 双设备、主日志持续推进（972→977 行） | 【已证实】 | `/tmp/run58_snap1.out`、`/tmp/run58_snap2.out`；events `state.ready` 至 10:14:00；W/E/TB 计数不变（W=3/E=0/TB=0）。 |
| 无停机、无 `Application stopped`、无人工恢复 | 【已证实】 | PIDs/HEAD 未变；`STOPPED=0 PAUSED=0`；两次快照一致；未执行 `./appium.sh`/`./run.sh`/kill。 |
| #598 后增量窗口 0 次 `driver.reinit`、0 次 `driver.request_timeout`、0 次 recovery 失败事件 | 【已证实】 | `events.jsonl`（#598）reinit.start=0/ok=0/error=0/recovery.failed=0/retry_failed=0；增量窗口同 0。 |
| 增量 3 条 W（07:34:46 `No occupant for seat 10`；07:34:57/07:35:07 `close_button_1` 1.5s 未找到）为同一进房批次瞬态、当场自愈 | 【已证实】 | 主日志 07:34:31–07:35:22 进房 4 命令批次：`close_button` 紧随成功点击（07:34:58、07:35:07）、`资料卡已收起`、`4/4 commands processed`；#598 W=3/E=0/TB=0。 |
| `state.ready` 增量最大间隔 96s（07:34:31→07:36:07）为 `ui_lock` 工作期、非读停滞 | 【已证实】 | 期间主日志连续（命令/座位重扫/`chat_backfill`），无 driver/timeout/reinit 事件；events `state.ready` n=9920、>30s 10 段。 |
| Timer 随 #598 重启恢复运行（true）；07/08/09/10 整点 5 次触发全部成功 | 【已证实】 | 06:06:37 `Loaded 33 timers` / `Timer manager started`；`Triggering timer` 5 次；`status.json timers_running:true`；对应命令 `success:true`、`Playback started`×4。 |
| 操作者 12-18 20:00:14 `/timer` 停止不跨进程持久化 | 【已证实】 | 重启后自动恢复运行；列为 P3 运营观察（是否持久化停止态待决策）。 |
| 自有房 FM15321640 稳定、`room_state.json` 未变 | 【已证实】 | `{"expected_party_id": null}`（mtime 12-18 11:19:49）；#598 无 `Room ID updated` 除启动、无 `Expected party ID updated`/`end_party`。 |
| 远端 dirty worktree / 遗留物 / `config.local.yaml` 未动 | 【已证实】 | 两次快照 `git status --short` 一致（` M appium.sh`、`?? 200/260/300`）；`room_state.json`/config 未变；遗留物仅列未删。 |
| #598 有界超时（90s）/退避/结构化 ctx 的实际运行触发 | 【未验证（无样本）】 | 远端 HEAD 52e2f00、`config.yaml:719 http_timeout: 90`、进程 06:06:23 启动晚于提交 06:04:51（接线已核实）；但 ~4h 运行内 0 次 `driver.request_timeout`/reinit/recovery，无法观察真实超时中断、退避与新增 ctx 字段。 |
| `driver.reinit.start/ok` 新 ctx 字段产出（#598） | 【未验证（无样本）】 | 24h 内 3 组 reinit 均属 #597（旧代码 `ctx={}`）；#598 0 组。 |
| run54 #3 radar / run54 #1 `AlreadyRoomAdmin` 精确分支 | 【未验证（无样本）】 | 增量/#598 markers 全 0；24h 相关均为 #596 历史；15:00 `keyword_15` 时点未到（当前 Timer 运行中，预期自动触发）。 |
| #596 自动接受邀请特征 markers | 【未验证（无样本）】 | main 24h/增量/#598 与 chat 三文件均 0。 |
| #587 `:next` 正序（本轮新样本） | 【已证实（样本正序）】 | 09:42:15 `正在添加` → 09:42:28 `Clicked next button` → `Next Queue started by: 蛋蛋` → result `success:true` → 09:43:31 `Next Queue emptied`；`:skip` 09:43:52 正常。 |
| #589 收礼去重 | 【已证实（无新样本，无回退证据）】 | #598/增量 0 件；24h 9 件全历史，`handle_gift_receive`=18、`cumulative_heat`=9；`Heat contribution received`=0。 |
| #592/#593 锁平衡 | 【已证实（状态平衡）】 | 增量 chat_backfill 7/7、ui_lock 37/37、scan 7、LOCK_W_E=3、TB_IN_LOCK=0；24h 90/90、416/416、100、72、1；脚本化 E2E 未做。 |
| N2 无守护（沿用 run57 结论） | 【已证实（未重新探测）】 | 本轮未重跑 crontab/systemd 检查，沿用 run57 `no crontab for tony` / 无 unit 结论；未做任何变更。 |
| run54 #1/#2 旧失败签名 | 【已证实（本轮 0 新增）】 | #598 `close_profile_card` 2I、`expand_and_find_desks` 0、`party_setting_title` 2D、`Failed to open party settings panel` 0；座检 2 次后均收起（13/13）。 |
| #589/#592/#593/#587 脚本化真机 AC-E2E、人工 `/radio radar`、`AlreadyRoomAdmin` 重放 | 【未验证/未做】 | 本阶段只读，未投递任何机器人命令，未触发人工动作。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或进程**：未执行 `./appium.sh`、`./run.sh`、kill/restart（服务健康，无恢复触发）。
- **未改远端源码/配置**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 日志。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未做人工触发/验证动作（未触发 `/radio radar`、未点礼物、未测 `:next`、未改房间）。
- **未做脚本化真机 AC-E2E**（#592/#593、#589、#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run58-health-report.md` 与 `docs/patrol/run58-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`**。
