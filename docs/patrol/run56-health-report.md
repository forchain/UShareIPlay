# run56 巡检第一步：远端健康检查（进程健康；快照时点实为 Appium 驱动卡顿/重初始化中，00:12:16 自愈；未做人工恢复；自有房 FM15321640 稳定；Timer 保持停止态）

- 主控 task：`task_8eef7fbe46a3`；dispatch：`ctx_9fc84784adab`；轮次：run56（2026-12-19 00:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-19 00:06:43 CST`**（`/tmp/run56_snap1.out`）。
- 满足 ≥5 分钟间隔的复检快照：**远端 `2026-12-19 00:11:58 CST`**（`/tmp/run56_snap6.out`；距首轮 **5m15s**）。
- 补充快照（复检后追查）：00:09:25、00:10:10、00:10:59、00:11:41（均与快照 2 同态）；**00:15:15**（`/tmp/run56_snap7.out`，恢复后）与 **00:16:11**（`/tmp/run56_snap8.out`，最终确认）。
- 当前构建：**#597（`cd8113a50a2386f1becca41fcb23d5139da567da`，`fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)`，tag/release `v0.347.3`）**；2026-12-18 16:15:37 CST 启动，至快照 1 已连续运行约 **7h51m06s**。
- 关联报告：[run56-patrol-report.md](./run56-patrol-report.md)。
- **重要发现（复检揭露）**：快照 1 与快照 2（00:06:43 / 00:11:58）时，SharePlay 进程存活、Appium HTTP 200、adb 双设备均正常，但主日志自 `00:00:19` 起未推进；`artifacts/20261218-161526-48e41a06/events.jsonl` 显示主循环最后一次正常 `state.ready` 在 **00:01:53**，随后 `get_page_source` 读请求阻塞约 4m15s，**00:06:08 `driver.reinit.start`**，**00:12:16 `driver.reinit.ok` / `recovery.reinitialized`（method=get_page_source, retry=true）**，主日志恢复推进（首条 `00:12:16 _on_driver_reinit:478 - Driver reinitialized and propagated to subscribers`）。这是一次**进程存活的 Appium/驱动卡顿 623s（00:01:53→00:12:16），由驱动自动重初始化自愈**，不是停机；未做人工恢复。恢复后 00:13:01 出现 #597 首条 Traceback（post-window，已捕获、服务继续），详见 §2.6 与 patrol §3.1/§3.7。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr … pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录；命令清单见 §4。 |
| 2 | 面板按 `pane list` 复核（`w1:p1` Appium、`w1:pB` run.sh focused、`w1:pA` 分析 shell 等），仅向 `w1:p1`/`w1:pB` 注入恢复命令（如真停机） | **遵守**。`pane list` 复核结果与协调者描述一致（§1）；全程只向 `w1:pA` 注入只读脚本，另只读 `pane read w1:p1` 查看 Appium 输出；未触碰 `w1:pB`、`w1:p9`、`w1:p5`、`w1:pC`、`w1:p3`、`w1:p6`、`w2:p1`。 |
| 3 | 后台注入优先：命令输出重定向 `/tmp/run56_*.out`，再 `pane read` 取回 | **遵守**。快照、分析、探针输出全部重定向到 `/tmp/run56_*.out`；`pane run` 只发脚本上传/启动/`cat`/`sed` 短命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。注入前已确认 `w1:pA` 停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $` 提示符；后续脚本均在上一条命令返回提示符后执行。 |
| 5 | 健康时不重启任何服务、不 kill 任何进程、不向机器人投递任何命令 | **遵守**。两次官方快照及补充快照 Appium 200/ready、adb 双设备、SharePlay 三件套 PID 未变；进程存活且无 `Application stopped`，驱动由系统自动重初始化，未执行 `./appium.sh`、`./run.sh`、kill/restart；未投递任何 `/` 或 `:` 命令。 |
| 6 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200` / `?? 260` / `?? 300`、不清理遗留物 | **遵守**。各次快照 `git status --short` 一致；未 checkout/提交/清理；未删/读 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat；`data/room_state.json`、`config.local.yaml` 仅只读。 |
| 7 | 本地不改产品代码；只允许新增 `docs/patrol/run56-*.md`；不要 `git add`/`commit`/`push` | **遵守**。本地仅新增 `docs/patrol/run56-health-report.md` 与 `docs/patrol/run56-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 8 | 远端脚本用 base64 上传到 `/tmp` 再执行；长分析放 `w1:pA`；不用 `;` 串无关命令 | **遵守**。base64 上传 `/tmp/run56_snap.sh`、`/tmp/run56_an.py`；分析全在 `w1:pA`；分段内 `;` 仅作只读分段输出，未跨面板/跨任务；未覆盖 `/tmp/run55_*` 或历史产物。 |
| 9 | 任何向 Soul 机器人投递的命令一律用静默前缀 `/` | **遵守（未触发）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（00:06:43） | **进程/服务健康；主日志自 00:00:19 起未推进（实为驱动卡顿/重初始化中）** | HEAD `cd8113a5`（#597）；Appium HTTP 200 `ready:true` v2.13.1；adb 两台 `device`；SharePlay PIDs `3149078/3149106/3149110`（16:15:23/24 起）；主日志 274572 B / 3051 行 / mtime 00:00:19（#597 段 W=25/E=0/TB=0）；chat.log 40850 B / 512 行 / mtime 23:58:49。 |
| 复检快照 2（00:11:58，间隔 5m15s） | **进程未重启；日志仍停在 00:00:19（驱动重初始化中）** | HEAD/status/PIDs/Appium/adb 全部未变；主日志 `274572 B / 3051 行 / mtime 00:00:19` 与快照 1 完全一致（+0 B）；`events.jsonl` 显示 00:06:08 `driver.reinit.start`、00:06:43 与 00:11:58 均处于重初始化中。 |
| 驱动卡顿与自愈 | **00:01:53→00:12:16 卡顿 623s（Appium/驱动读阻塞 + 重初始化）；00:12:16 自动恢复，无进程重启** | `events.jsonl`：末条正常 `state.ready` 00:01:53；00:06:08 `driver.reinit.start`；00:12:16 `driver.reinit.ok` + `recovery.reinitialized`（method=get_page_source, retry=true）+ `recovery.retry`；主日志首条恢复记录 `00:12:16 _on_driver_reinit:478 - Driver reinitialized and propagated to subscribers`。PIDs 全程未变，`Application stopped`=0。 |
| 恢复后状态（00:15:15 / 00:16:11） | **服务已恢复并持续处理业务** | 主日志 293326 B / 3263 行（00:15:15）→ 295605 B / 3288 行（00:16:11）；`00:15:35` 歌曲恢复 `Hidden "复杂事情简单化 - JC 陈咏桐..."`；00:13–00:15 完成 Outlier/Chainer 进入座检、欢迎语、`/admin`+`/recommend` 批次与专注人数背离重扫；Appium 200、PIDs 未变。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、无 `Application stopped`；任务书 §2 的停机判定不成立；驱动由应用自身自动重初始化；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 当前房间/业务状态 | **自有房 FM15321640 稳定** | `data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `2026-12-18 11:19:49`，未变）；各次快照 `Room verified at startup: FM15321640`；无 `Room ID updated`（除启动）、无 `Expected party ID updated`、无 `end_party`/`/end`、无重建。 |
| Timer 状态 | **保持停止中（12-18 20:00:14 操作者 `/timer` 停止；无重启、无重新启用）** | 全 #597 段：`Timer manager started` 仅 16:15:37 一条、`Timer manager stopped` 仅 20:00:14 一条；`Triggering timer` 仅 17:00/18:00/19:00/20:00 共 5 次，**21:00/22:00/23:00 无触发**（属预期）；20:13:31 以后无 `/timer` 命令。 |
| 24h/增量高风险项 | 无周期性 WARNING、无停机、无新增人工暂停；**新增 1 次 Appium 驱动卡顿 623s** | 增量窗口 W=15/E=0/TB=0 全部事件驱动；24h 无 `Application stopped`；窗口内处于 #595 末段 `!stop` 暂停态重叠 1668s（00:06:43–00:34:31）；详情见 patrol §2–§3、§7。 |
| 段外新事件（快照后） | **#597 首条 Traceback（00:13:01，已捕获）+ 3 条 E + 新增 W（+5）；均为事件驱动/恢复后瞬态，已列 P3 观察** | 00:13:01 `[E] expand_rescan_and_collapse:787` Traceback（StaleElementReferenceException on userRoot）；00:13:02 `_toggle` 收起 W；00:13:21 `sweep` W；00:13:52 `_handle_occupied_seat:1307` E（Outlier 已在 9 号座）；00:14:26 `send_message:161` W+E（并发进入时未找到 input_box_entry 10s）；00:14:37/00:14:48 `close_button_1` 1.5s W；随后 `/admin`/`/recommend` 批次成功（2/2、2/2）。详见 patrol §2.5/§3.7/§3.8。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-19 00:06 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；仅只读 `pane read` 查日志） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是** |
| `w1:p9` | shell（仓库根） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮分析面板） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 与 run55 一致；分析脚本全部在 `w1:pA` 执行；仅额外只读查看了 `w1:p1` 的 Appium 输出。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-19 00:06:43 CST`，`/tmp/run56_snap1.out`）

```text
=== TS ===
REMOTE 2026-12-19 00:06:43 CST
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
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385244
-rw-rw-r-- 1 tony tony   274572 2026-12-19 00:00:19.467697911 +0800 UShareIPlay.log
-rw-rw-r-- 1 tony tony    40850 2026-12-18 23:58:49.783557734 +0800 chat.log
-rw-rw-r-- 1 tony tony    39055 2026-12-18 16:14:13.213455995 +0800 chat_2026-12-18_16-14-13.log
-rw-rw-r-- 1 tony tony   393443 2026-12-18 16:13:16.878029602 +0800 UShareIPlay_2026-12-18_16-13-16.log
-rw-rw-r-- 1 tony tony    47774 2026-12-18 00:04:46.063367821 +0800 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony      640 2026-12-18 00:04:33.139695406 +0800 chat_2026-12-18_00-04-33.log
-rw-rw-r-- 1 tony tony   119588 2026-12-17 23:23:30.950639641 +0800 UShareIPlay_2026-12-17_23-23-30.log
-rw-rw-r-- 1 tony tony     7402 2026-12-17 23:23:01.555469271 +0800 chat_2026-12-17_23-23-01.log
-rw-rw-r-- 1 tony tony   458911 2026-12-17 22:00:08.225868434 +0800 UShareIPlay_2026-12-17_22-00-08.log
-rw-rw-r-- 1 tony tony    36331 2026-12-17 21:45:12.649056304 +0800 chat_2026-12-17_21-45-12.log
=== ROOM STATE ===
{"expected_party_id": null}
-rw-rw-r-- 1 tony tony 27 2026-12-18 11:19:49.777667382 +0800 data/room_state.json
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3051 274572 /home/tony/github.com/forchain/logs/UShareIPlay.log
-rw-rw-r-- 1 tony tony 274572 2026-12-19 00:00:19.467697911 +0800 /home/tony/github.com/forchain/logs/UShareIPlay.log
=== CHAT LOG WC ===
  512 40850 /home/tony/github.com/forchain/logs/chat.log
-rw-rw-r-- 1 tony tony 40850 2026-12-18 23:58:49.783557734 +0800 /home/tony/github.com/forchain/logs/chat.log
=== COUNTS ===
W=25 E=0 TB=0 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-18 23:55:36 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-18 23:55:36 [I]user_count:114 - User count updated: 3 -> 4
12-18 23:55:38 [D]acquire:95 - [ui_lock] acquired: event:refresh_online_users
12-18 23:55:39 [I]drawer_session:645 - [online_drawer] state:scrape_online_users 已打开在线用户抽屉
12-18 23:55:39 [D]wait_for_element:59 - Found  element: online_users
12-18 23:55:40 [I]_collect_online_user_names:95 - Detected no_more_data, stop scrolling online users.
12-18 23:55:41 [D]wait_for_element_clickable:111 - Found clickable element: online_users_close
12-18 23:55:41 [D]wait_for_element_disappear:142 - Element online_users_close disappeared dynamically
12-18 23:55:41 [I]_ensure_closed:734 - [online_drawer] 在线用户抽屉已关闭
12-18 23:55:41 [I]update_online_users:245 - Updated online users list: 3 users
12-18 23:55:41 [I]update_online_users:246 - Online users: Joyer, Macaron, 𝐎𝐫𝐞𝐨.！🍪
12-18 23:55:41 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-18 23:55:41 [I]user_count:114 - User count updated: 4 -> 3
12-18 23:57:07 [I]send_playing_message:123 - Hidden "Back at One - Shayne Ward • Shayne Ward 2006-04-17"
12-19 00:00:19 [I]send_playing_message:123 - Hidden "只眼闭 - 冯曦妤 • A Little Love 2008-05-26"
=== SNAP DONE ===
```

### 2.2 满足间隔要求的复检快照（远端 `2026-12-19 00:11:58 CST`，距首轮 5m15s，`/tmp/run56_snap6.out`）

```text
=== TS ===
REMOTE 2026-12-19 00:11:58 CST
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
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385244
-rw-rw-r-- 1 tony tony   274572 2026-12-19 00:00:19.467697911 +0800 UShareIPlay.log
-rw-rw-r-- 1 tony tony    40850 2026-12-18 23:58:49.783557734 +0800 chat.log
-rw-rw-r-- 1 tony tony    39055 2026-12-18 16:14:13.213455995 +0800 chat_2026-12-18_16-14-13.log
-rw-rw-r-- 1 tony tony   393443 2026-12-18 16:13:16.878029602 +0800 UShareIPlay_2026-12-18_16-13-16.log
-rw-rw-r-- 1 tony tony    47774 2026-12-18 00:04:46.063367821 +0800 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony      640 2026-12-18 00:04:33.139695406 +0800 chat_2026-12-18_00-04-33.log
-rw-rw-r-- 1 tony tony   119588 2026-12-17 23:23:30.950639641 +0800 UShareIPlay_2026-12-17_23-23-30.log
-rw-rw-r-- 1 tony tony     7402 2026-12-17 23:23:01.555469271 +0800 chat_2026-12-17_23-23-01.log
-rw-rw-r-- 1 tony tony   458911 2026-12-17 22:00:08.225868434 +0800 UShareIPlay_2026-12-17_22-00-08.log
-rw-rw-r-- 1 tony tony    36331 2026-12-17 21:45:12.649056304 +0800 chat_2026-12-17_21-45-12.log
=== ROOM STATE ===
{"expected_party_id": null}
-rw-rw-r-- 1 tony tony 27 2026-12-18 11:19:49.777667382 +0800 data/room_state.json
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3051 274572 /home/tony/github.com/forchain/logs/UShareIPlay.log
-rw-rw-r-- 1 tony tony 274572 2026-12-19 00:00:19.467697911 +0800 /home/tony/github.com/forchain/logs/UShareIPlay.log
=== CHAT LOG WC ===
  512 40850 /home/tony/github.com/forchain/logs/chat.log
-rw-rw-r-- 1 tony tony 40850 2026-12-18 23:58:49.783557734 +0800 /home/tony/github.com/forchain/logs/chat.log
=== COUNTS ===
W=25 E=0 TB=0 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-18 23:55:36 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-18 23:55:36 [I]user_count:114 - User count updated: 3 -> 4
12-18 23:55:38 [D]acquire:95 - [ui_lock] acquired: event:refresh_online_users
12-18 23:55:39 [I]drawer_session:645 - [online_drawer] state:scrape_online_users 已打开在线用户抽屉
12-18 23:55:39 [D]wait_for_element:59 - Found  element: online_users
12-18 23:55:40 [I]_collect_online_user_names:95 - Detected no_more_data, stop scrolling online users.
12-18 23:55:41 [D]wait_for_element_clickable:111 - Found clickable element: online_users_close
12-18 23:55:41 [D]wait_for_element_disappear:142 - Element online_users_close disappeared dynamically
12-18 23:55:41 [I]_ensure_closed:734 - [online_drawer] 在线用户抽屉已关闭
12-18 23:55:41 [I]update_online_users:245 - Updated online users list: 3 users
12-18 23:55:41 [I]update_online_users:246 - Online users: Joyer, Macaron, 𝐎𝐫𝐞𝐨.！🍪
12-18 23:55:41 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-18 23:55:41 [I]user_count:114 - User count updated: 4 -> 3
12-18 23:57:07 [I]send_playing_message:123 - Hidden "Back at One - Shayne Ward • Shayne Ward 2006-04-17"
12-19 00:00:19 [I]send_playing_message:123 - Hidden "只眼闭 - 冯曦妤 • A Little Love 2008-05-26"
=== SNAP DONE ===
```

补充中间心跳（均为 `/tmp/run56_snap{2,3,4,5}.out`）：00:09:25、00:10:10、00:10:59、00:11:41 四次快照与快照 2 同态（主日志 274572 B / 3051 行 / mtime 00:00:19；chat.log 40850 B / 512 行；`W=25 E=0 TB=0 STOPPED=0 PAUSED=0`；PIDs/HEAD/status 未变）。快照 5（00:11:41）距首轮 4m58s，未达 5 分钟，故不采用为首轮复检快照；官方复检采用 00:11:58（5m15s）。

### 2.3 复检后追查与恢复后补充快照

#### 2.3.1 事件溯源（`artifacts/20261218-161526-48e41a06/events.jsonl`，只读）

```text
（最后正常业务事件）
2026-12-19T00:01:53+08:00 state.snapshot / state.ready / automation.post_party_create.signal
（4m15s 无事件）
2026-12-19T00:06:08+08:00 driver.reinit.start
（6m08s）
2026-12-19T00:12:16+08:00 driver.reinit.ok
2026-12-19T00:12:16+08:00 recovery.reinitialized  {"method": "get_page_source", "op": "read", "retry": true}
2026-12-19T00:12:16+08:00 recovery.retry  {"method": "get_page_source", "op": "read"}
```

- 00:00–00:15 事件名计数：`state.snapshot` 56、`state.ready` 56、`automation.post_party_create.signal` 56（均止于 00:01:53）；其后仅 `driver.reinit.start` 1、`driver.reinit.ok` 1、`recovery.reinitialized` 1、`recovery.retry` 1；00:13:31 起 `command.received`/`queue.drain.start`/`message.dispatch.suppressed`/`command.dispatch` 恢复（用户命令 `/admin 1`）。
- 该 run（`20261218-161526-48e41a06`）此前无任何 `driver.reinit` 事件；`recovery.failed`/`retry_failed`/`driver.reinit.error` 均为 0。
- 快照 1 与快照 2 均落在这段 `reinit` 期间（00:06:08–00:12:16），因此主日志“未推进”不是停止运行，而是驱动读阻塞 + 重建会话；应用进程、Appium 服务与 adb 均存活。

#### 2.3.2 恢复后快照 A（远端 `2026-12-19 00:15:15 CST`，`/tmp/run56_snap7.out`）

```text
=== TS ===
REMOTE 2026-12-19 00:15:15 CST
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
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385264
-rw-rw-r-- 1 tony tony   293326 2026-12-19 00:15:04.999112456 +0800 UShareIPlay.log
-rw-rw-r-- 1 tony tony    41112 2026-12-19 00:13:02.101861917 +0800 chat.log
（其余历史文件同快照 1，无新增/删除）
=== ROOM STATE ===
{"expected_party_id": null}
-rw-rw-r-- 1 tony tony 27 2026-12-18 11:19:49.777667382 +0800 data/room_state.json
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3263 293326 /home/tony/github.com/forchain/logs/UShareIPlay.log
-rw-rw-r-- 1 tony tony 293326 2026-12-19 00:15:04.999112456 +0800 /home/tony/github.com/forchain/logs/UShareIPlay.log
=== CHAT LOG WC ===
  516 41112 /home/tony/github.com/forchain/logs/chat.log
-rw-rw-r-- 1 tony tony 41112 2026-12-19 00:13:02.101861917 +0800 /home/tony/github.com/forchain/logs/chat.log
=== COUNTS ===
W=30 E=3 TB=1 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-19 00:14:50 [I]dismiss_admin_confirm:714 - [online_drawer] 房管确认框已收起
12-19 00:14:50 [I]close_profile_card:676 - [online_drawer] 资料卡已收起
12-19 00:14:50 [D]acquire:101 - [ui_lock] released: command:admin
12-19 00:14:50 [I]send_screen_message:63 - Silent command suppressed screen message: Invited Chainer as administrator @Chainer
12-19 00:14:50 [I]send_screen_message:63 - Silent command suppressed screen message: [00:14:50] recommend ... @Chainer
12-19 00:14:50 [D]acquire:95 - [ui_lock] acquired: command:recommend
12-19 00:14:51 [D]set_recommendation:1773 - Recommendation already at False; skipping the settings panel
12-19 00:14:51 [D]acquire:101 - [ui_lock] released: command:recommend
12-19 00:14:51 [I]send_screen_message:63 - Silent command suppressed screen message: 派对推荐已设置为: 关闭 @Chainer
12-19 00:14:51 [I]execute_command_messages:439 - 2/2 commands processed
12-19 00:14:51 [D]_sync_desks:541 - [seat-obs] 变更去向不明 [(9, 'appear')]
12-19 00:14:51 [I]_request_full_scan:641 - Focus divergence detected: focus_count=5, known_seated=4. Triggering active expansion rescan.
12-19 00:14:51 [D]acquire:95 - [ui_lock] acquired: seat_expansion
12-19 00:14:52 [I]expand:355 - Expanded seat panel
12-19 00:15:04 [I]scroll_to_row:499 - Scrolled seat panel to row 1 for desk 1
=== SNAP DONE ===
```

#### 2.3.3 恢复后快照 B（远端 `2026-12-19 00:16:11 CST`，最终确认，`/tmp/run56_snap8.out`）

```text
=== TS ===
REMOTE 2026-12-19 00:16:11 CST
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
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device

=== LOG FILES (recent) ===
total 385268
-rw-rw-r-- 1 tony tony   295605 2026-12-19 00:15:45.706570773 +0800 UShareIPlay.log
-rw-rw-r-- 1 tony tony    41709 2026-12-19 00:15:43.690937862 +0800 chat.log
（其余历史文件同快照 1，无新增/删除）
=== ROOM STATE ===
{"expected_party_id": null}
-rw-rw-r-- 1 tony tony 27 2026-12-18 11:19:49.777667382 +0800 data/room_state.json
=== CONFIG LOCAL ===
3:  #default_party_id: "FM18633292"
4:  #party_restart_minutes: 600
6:  default_party_id: "FM15321640"
7:  party_restart_minutes: 60
=== MAIN LOG WC ===
  3288 295605 /home/tony/github.com/forchain/logs/UShareIPlay.log
-rw-rw-r-- 1 tony tony 295605 2026-12-19 00:15:45.706570773 +0800 /home/tony/github.com/forchain/logs/UShareIPlay.log
=== CHAT LOG WC ===
  525 41709 /home/tony/github.com/forchain/logs/chat.log
-rw-rw-r-- 1 tony tony 41709 2026-12-19 00:15:43.690937862 +0800 /home/tony/github.com/forchain/logs/chat.log
=== COUNTS ===
W=30 E=3 TB=1 STOPPED=0 PAUSED=0
=== STARTUP MARKERS ===
1:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
5:12-18 16:15:37 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
65:12-18 16:15:37 [I]_load_timers:203 - Loaded 33 timers from database
66:12-18 16:15:37 [I]start:78 - Loaded 33 timers on startup
74:12-18 16:15:38 [I]verify_current_room:1107 - Room verified at startup: FM15321640
=== MAIN LOG TAIL ===
12-19 00:15:35 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Welcome Outlier!
12-19 00:15:35 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Welcome Chainer!
12-19 00:15:35 [I]send_playing_message:123 - Hidden "复杂事情简单化 - JC 陈咏桐 • 复杂事情简单化 2023-01-20"
12-19 00:15:36 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-19 00:15:36 [D]_scan_missed_history:610 - last_chat=【soul星铲铲记】恭喜Sandy.刮1张银铲铲卡片铲出价值36765soul币价值奖励，赶紧去试试吧！
快去看看>>
12-19 00:15:36 [D]wait_for_element_clickable:111 - Found clickable element: message_list
12-19 00:15:41 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-19 00:15:42 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-19 00:15:42 [I]ensure_chat_window_closed:57 - Chat window is open, attempting to close it
12-19 00:15:43 [D]click_element_at:144 - Clicked element at position (335, 1054)
12-19 00:15:43 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-19 00:15:43 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-19 00:15:43 [D]acquire:101 - [ui_lock] released: chat_backfill
12-19 00:15:45 [I]send_playing_message:123 - Hidden "最好的我 - 龚芝怡/房祖名 • 55:38:07 2010-05-14"
=== SNAP DONE ===
```

恢复后最终复核（`/tmp/run56_probe14.out`，远端 00:20:53 CST，只读）：主日志 3289 行 / 295701 B，`W=30 E=3 TB=1 STOPPED=0 PAUSED=0`；00:15 后无新增 W/E/TB；末条 `00:19:32 send_playing_message:123 - Hidden "RAW - Victoria Justice • RAW 2024-04-19"`（切歌恢复，约 4 分钟一首），服务持续稳定。

### 2.4 快照对比与心跳

| 项 | 快照1（00:06:43） | 快照2（00:11:58，+5m15s） | 恢复后快照B（00:16:11） | 判定 |
|---|---|---|---|---|
| HEAD / 分支 | `cd8113a50a23…` / `main`，`fix(ui): 修复 run54 巡检发现的 3 项命令失败缺陷 (#597)` | 同 | 同 | 【已证实】未变（run54 部署的 #597） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 同 | 【已证实】服务健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3149078`（16:15:23）/`3149106`（16:15:24）/`3149110`（16:15:24） | 同 | 同 | 【已证实】连续运行约 7h51m→7h56m→8h01m，未重启 |
| 主日志大小/行数/mtime | 274572 B / 3051 行 / 00:00:19 | **274572 B / 3051 行 / 00:00:19（+0）** | 295605 B / 3288 行 / 00:15:45 | 快照1→2 未推进（驱动卡顿/重初始化中）；00:12:16 恢复后持续推进（+21033 B / +237 行） |
| chat.log | 40850 B / 512 行 / 23:58:49 | 同（+0） | 41709 B / 525 行 / 00:15:43 | 同主日志节奏；恢复后推进 |
| 本段暂停/停机 marker | `Application stopped`=0、`toggle_paused`=0 | 同 | 同 | 【已证实】无停机/无暂停 |
| W/E/TB（#597 段累计） | W=25 / E=0 / TB=0 | W=25 / E=0 / TB=0 | W=30 / E=3 / TB=1 | 快照1→2 无新增；恢复后新增 5W/3E/1TB（全部 post-window，见 patrol §2.5） |
| 状态快照（events） | 00:06:08 `driver.reinit.start`，00:06:43 处于 reinit 中 | 00:11:58 仍处于 reinit 中 | 00:12:16 `driver.reinit.ok` 后持续 `state.*` 正常输出 | 【已证实】Appium 驱动卡顿 623s 后自动恢复 |
| 时间间隔 | — | 5m15s（≥5 分钟要求满足） | 距快照 1 为 9m28s | 【已证实】 |

### 2.5 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `2026-12-18 11:19:49`，自 run54 起未变）。各次快照启动标记均为 `Loaded 33 timers` / `Loaded 33 timers on startup` / `Room verified at startup: FM15321640`；除 16:15:38 启动的 `Room ID updated: None -> FM15321640` 外无 `Room ID updated`、无 `Expected party ID updated`、无 `end_party`/`/end`、无 `enter_party_hall_from_home`/`create_party_flow`。
- **Timer 保持停止态**：全 #597 段 `Timer manager started` 仅 16:15:37 一条；`Timer manager stopped` 仅 20:00:14 一条（操作者 `/timer`，回执「功能已停止」，20:02:54 再次 `/timer` 回执「功能已经停止」）；此后至快照 3（00:16:11）无 `/timer` 命令、无进程重启、无 `Loaded N timers` 新记录。`Triggering timer` 仅 17:00:00 `radio_17`、18:00:03 `keyword_18`、19:00:00 `keyword_19`+`theme_home`、20:00:10 `fav_20` 共 5 次；**21:00/22:00/23:00 均无触发**（属停止态预期）。`status.json` 中 `timers_running: false`。
- `config.local.yaml` 只读 grep 到第 3/4 行注释 `#default_party_id: "FM18633292"`、`#party_restart_minutes: 600`，第 6 行 `default_party_id: "FM15321640"`，第 7 行 `party_restart_minutes: 60`；`auto_accept*` 未覆盖（grep 无匹配），保持原样。
- 恢复后 00:13:30 用户 `Outlier`、`Chainer` 进入（在线用户 3→5）；00:13:48/00:14:11 分别发送 `Welcome Outlier!`/`Welcome Chainer!`；00:14:39 `Invited Outlier as administrator`、00:14:50 `Invited Chainer as administrator`；00:15:33 专注人数背离重扫成功（布局 5 人：`1号: 管理(Chainer)`、`7号: 群主(Joyer)`、`8号: Macaron`、`9号: 管理(Outlier)`、`10号: 管理(𝐎𝐫𝐞𝐨.！🍪)`）。未向服务投递任何命令；未改变房间或暂停状态。

### 2.6 午夜驱动卡顿时间线（复检追查所得）

- **00:00:19** 主日志最后一条正常记录：`send_playing_message:123 - Hidden "只眼闭 - 冯曦妤 • A Little Love 2008-05-26"`。
- **00:01:53** `events.jsonl` 最后一批正常事件：`state.snapshot` / `state.ready` / `automation.post_party_create.signal`（anchors `message_content`,`input_box_entry`；Soul `InChatReady`）。
- **00:01:53 → 00:06:08（255s）** 无任何事件/主日志记录；对应 `get_page_source`（op=read）请求阻塞直至 WebDriver 错误，触发 `with_driver_recovery`。
- **00:06:08** `driver.reinit.start`（`DriverLifecycle.reinitialize()`：quit 旧 driver → 重建新会话）。快照 1（00:06:43）与快照 2（00:11:58）均在该阶段内。
- **00:12:16** `driver.reinit.ok`（重初始化耗时 368s）；`recovery.reinitialized`（`method=get_page_source, op=read, retry=true`）；`recovery.retry`；主日志首条 `_on_driver_reinit:478 - Driver reinitialized and propagated to subscribers`。
- **00:12:16 → 00:16:11** 主循环恢复：00:12:17 座位检视（`seat_inspect`；发现 `focus_count=5, known_seated=4` 触发全量重扫）；00:12:50 重扫；00:13:01 重扫遇 stale element 抛 Traceback（已捕获，见 patrol §3.7）；00:13:02 收起面板；00:13:05 chat_backfill；00:13:30–00:15:45 用户进入/座检/命令/歌曲恢复（`Hidden "复杂事情简单化..."` 00:15:35）。
- **性质判定**：进程存活（PIDs 未变）、无 `Application stopped`、Appium 进程 200/ready、adb 双设备在线；属**Appium/驱动读卡顿 623s（00:01:53→00:12:16），由应用自身 driver 重初始化自愈**，不是停机。窗口内（≤00:06:43）重叠 290s，完整卡顿 623s；其余部分落在段外复检时段。

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 各次快照 Appium HTTP 200/ready、adb 双设备、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0、`toggle_paused`=0（#597 段）；任务书 §2 的停机判定（进程不存在，或 `Application stopped`）不成立。
- 主日志未推进的原因经 `events.jsonl` 确认为 `get_page_source` 阻塞触发的**应用内驱动自动重初始化**（00:06:08 start → 00:12:16 ok），无需也不应人工重启 Appium/SharePlay；恢复后 `00:12:16` 起主日志持续推进、Appium 200、歌曲于 00:15:35 恢复。
- 未执行 `./appium.sh`、`./run.sh`、kill/restart；未投递任何 `/` 或 `:` 命令。

---

## 4. 本轮执行过的远端命令（全部只读；输出以 `pane read` 取回）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 8/45/80/110/125/160/165/180/230/110/150/95/60/75/80/35/100/110/60/90/70/40/45/75/80/60/45/110/65/45/60
herdr --machine ushare-play-103 pane read w1:p1 --source recent-unwrapped --lines 40   # 仅只读查看 Appium 输出
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run56_snap.sh> | base64 -d > /tmp/run56_snap.sh && bash /tmp/run56_snap.sh > /tmp/run56_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run56_snap1.done"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run56_snap1.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run56_an.py> | base64 -d > /tmp/run56_an.py && python3 /tmp/run56_an.py > /tmp/run56_an.out 2>&1 && echo DONE_AN > /tmp/run56_an.done"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '^=== SECTION\\|^--- ' /tmp/run56_an.out > /tmp/run56_idx.out; cat /tmp/run56_idx.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '<ranges>' /tmp/run56_an.out > /tmp/run56_show.out; cat /tmp/run56_show.out"（1-158、159-330、358-470、471-620、618-760、331-357）
herdr --machine ushare-play-103 pane run w1:pA "{ grep -nE 'manage_admin|未找到用户|Timer manager|Triggering timer|sweep:|message_content|_toggle:|...' $L; } > /tmp/run56_probe1.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ sed -n '1660,1730p' $L; sed -n '1895,1985p' $L; } > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ sed -n '2075,2130p;2345,2390p;2700,2750p;2920,2970p' $L; } > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ grep -nE 'Gift received from user|handle_gift_receive|cumulative_heat|...'; grep -nE 'User (entered|returned|left):'; grep -nE 'Online users count mismatch|play_mode_key'; } > /tmp/run56_probe2.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ sed -n '2385,2445p' $L; grep -nE '^12-18 22:4[4-9]|^12-18 22:5[0-2]' chat.log; } > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run56_snap.sh > /tmp/run56_snap2.out ...; { N2 crontab/systemd; legacy ls; timer events; } > /tmp/run56_probe3.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "awk '/^12-18 (20:1[3-9]|2[0-3]:)|^12-19 00:/' $L > /tmp/run56_inc.log; { command acquisitions/receipts stats; } > /tmp/run56_probe4.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ sed -n '300,340p' /tmp/run56_inc.log; grep -nE 'execute_command_messages|Successfully took a seat|Failed to apply for seat' /tmp/run56_inc.log; } > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run56_snap.sh > /tmp/run56_snap3..snap8.out ...; cat /tmp/run56_snapN.out"
herdr --machine ushare-play-103 pane run w1:pA "{ tail/head 595/596 logs; grep 送给 in past chat; } > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ grep -nE '你已经是管理员|AlreadyRoomAdmin|_radio_radar_trigger|Failed to locate radar' 596/597; } > /tmp/run56_probe5.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "curl -s -w ' HTTP_CODE=%{http_code}' http://127.0.0.1:4723/status > /tmp/run56_appium.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ grep -nE 'send_playing_message|Playback (started|failed)|_is_old_song|skip_song|pause|resume' $L | awk -F: '$1>2200'; } > /tmp/run56_probe6.out; ..."
herdr --machine ushare-play-103 pane run w1:pA "{ ls artifacts; tail events.jsonl; cat status.json; date; } > /tmp/run56_probe7.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ grep events 23:45-00:13; } > /tmp/run56_probe8.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ tail events; wc/tail main; recovery events; counts; appium; proc; } > /tmp/run56_probe9.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ events 00:00-00:15 names; non-state events; main now; WE after 3051; } > /tmp/run56_probe10.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "curl ... http://127.0.0.1:4723/status > /tmp/run56_appium.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ date; wc/tail main; counts; W/E since 3051; } > /tmp/run56_probe11.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ date; wc/tail main; counts; W/E since 3051; events tail; } > /tmp/run56_probe12.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "sed -n '3145,3250p' $L > /tmp/run56_show.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "{ sed -n '3195,3225p' $L; date; wc/tail; counts; } > /tmp/run56_probe13.out; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '...' /tmp/run56_snap8.out; sed -n '20,36p' /tmp/run56_snap8.out"
```

本地只读：`gh auth status`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,createdAt`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --json number,title,labels`；`gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels --limit 50`（时间戳 2026-12-19 00:06:29 与 00:06:33 CST，活跃账号 `forchain`）。

远端 `/tmp` 本轮新增只读辅助文件：`run56_snap.sh`、`run56_snap1.out`–`run56_snap8.out` 及对应 `.done`、`run56_an.py`、`run56_an.out`、`run56_an.done`、`run56_idx.out`、`run56_idx_show.out`、`run56_show.out`、`run56_probe1.out`–`run56_probe13.out`、`run56_probe3.done`、`run56_inc.log`、`run56_appium.out`。未删除或覆盖任何历史 `/tmp/run55_*` 文件。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 两次官方快照 PIDs/HEAD/status 不变、Appium 200、adb 双设备 | 【已证实】 | `/tmp/run56_snap1.out`、`/tmp/run56_snap6.out`；`pane list/read` 实测。 |
| 快照 1/2 期间主日志未推进（+0 B）且驱动处于重初始化中 | 【已证实】 | 主日志 mtime 00:00:19（两次快照一致）；`events.jsonl` 00:06:08 `driver.reinit.start`、00:12:16 `driver.reinit.ok`；快照 2 在 00:11:58 仍处于 reinit 期间。 |
| 午夜 Appium/驱动卡顿 623s（00:01:53→00:12:16）并自动恢复 | 【已证实】 | `events.jsonl`：末条 `state.ready` 00:01:53；`recovery.reinitialized` method=get_page_source；主日志 00:12:16 起恢复；`Appium` 服务 200/ready、进程 PID 未变。 |
| 恢复后服务处理业务 | 【已证实】 | 00:13:30–00:15:45 主日志持续：座检、欢迎语、`/admin`+`/recommend` 2/2 批次、专注人数重扫成功、歌曲恢复；00:16:11 快照 W=30/E=3/TB=1。 |
| 巡检期间未做人工恢复/未重启/未投递命令 | 【已证实】 | PIDs 未变；远端无 kill/重启/注入；本地仅新增两份报告。 |
| 自有房 FM15321640 稳定、`room_state.json` 未变 | 【已证实】 | `{"expected_party_id": null}` mtime 11:19:49；各快照 `Room verified at startup: FM15321640`；#597 段无 Room ID/Expected party ID/end_party/enter_party_hall/create_party_flow。 |
| Timer manager 自 20:00:14 停止，21/22/23 整点无触发 | 【已证实】 | `Timer manager started` 仅 16:15:37；`stopped` 仅 20:00:14；`Triggering timer` 仅 17:00/18:00/19:00/20:00 共 5 次；`status.json` `timers_running:false`。 |
| #597 官方窗口 W/E/TB | 【已证实】 | 至快照 1：W=25 / E=0 / TB=0；窗口内增量 W=15 / E=0 / TB=0。 |
| 恢复后新 W/E/TB（post-window） | 【已证实】 | 00:13:01 Traceback（`expand_rescan_and_collapse`）；00:13:02 `_toggle` 收起 W；00:13:21 `sweep` W；00:13:52 `already in seat` E；00:14:26 `send_message` W+E；00:14:37/00:14:48 `close_button_1` W。 |
| run54 修复 #1/#2/#3 真机复验 | 【已证实（部分路径）/ 未验证（radar、已房管精确分支）】 | 见 patrol §3.10/§5.1/§5.2：旧失败签名未复现；`_toggle` 展开 W 在 #597 共 3 次（均自愈）；`AlreadyRoomAdmin` 精确分支 0 样本；radar 0 样本。 |
| #596 新功能真机触发 | 【未验证】 | markers 全 0（patrol §3.9/§5.7）。 |
| N2 无守护 | 【已证实】 | `crontab -l` = `no crontab for tony`；`systemctl list-unit-files` 与 `systemctl --user list-unit-files` 均无 ushare/shareplay/soul unit。 |
| 遗留物 `160` / `\[W\]` / `温莉搜索结果.txt` / 旧 chat | 【已证实（存在，未动）】 | `os.listdir` repr 含 `'\\[W\\]'`、`'温莉搜索结果.txt'`、`'160'`（131 B，Dec 15 02:25）；旧 chat 文件均仍在。 |
