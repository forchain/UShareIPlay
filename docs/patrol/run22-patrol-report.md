# 巡检报告 — run 22（2026-12-12 15:10 CST）

- 巡检类型：远端服务健康检查 + 最近 24h 日志复核（只读 triage；未改代码、未重启服务、未操作远端房间、未 commit / push / 部署）
- 远端主机：`tony@192.168.8.103`（herdr machine `ushare-play-103`）；全部远端命令经 `herdr pane run` 注入、`herdr pane read` 取回；未 SSH 直连、未 attach TUI、未 `pane focus`
- 远端仓库：`/home/tony/github.com/forchain/UShareIPlay`，`HEAD 9f112c22`（tag `v0.333.2`，与 `origin/main` 一致）
- 远端工作树：`git status --short` 仍只有 ` M appium.sh`（历史遗留，未触碰）
- 日志目录：`/home/tony/github.com/forchain/logs/`
- 复核窗口：按文件 mtime 最近 24h，`2026-12-11 15:10:20` → `2026-12-12 15:10:20` CST（+0800）
- 对照基线：`docs/patrol/run21-patrol-report.md`，基线 commit `9f112c22`（与本轮远端 HEAD 相同，run21 修复 #576 已部署）
- 报告时间戳：2026-12-12 15:10 CST（+0800）

---

## 1. 健康检查结论

**结论：Appium、adb、SharePlay 服务与主循环均健康；本轮未重启任何服务。**

| 项 | 状态 | 原始证据（2026-12-12 15:09 CST） |
|---|---|---|
| Appium | 健康 | `curl http://127.0.0.1:4723/status` → HTTP `200`，body `ready:true`，build `2.13.1`；进程 `501066`/`501074` 自 2026-12-11 01:06:09 启动 |
| adb | online | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 `offline` / `unauthorized` |
| Appium 会话 | 活跃 | `w1:p1` 有真实 UiAutomator2 `GET /source 200`、`POST /execute/sync 200`；主会话绑定 `goldens-galaxy-note9.tail70818.ts.net:5555` |
| SharePlay 服务 | 在跑 | `1067212 bash ./run.sh`、`1067241 uv run ushareiplay`、`1067244 .../.venv/bin/python3 .../bin/ushareiplay`，自 11:36:33/34 启动 |
| 主循环 | 存活 | 当前 `UShareIPlay.log` 尾部到 15:07:06 有 `send_playing_message` 业务行；15:09 检查时进程仍存活 |
| 远端构建 | 与 HEAD 一致 | `9f112c22 (HEAD -> main, tag: v0.333.2, origin/main, origin/HEAD)`；工作树仅 ` M appium.sh` |

原始输出（健康探针，`w1:pA`）：

```text
== DATE ==
2026-12-12 15:09:22 CST +0800
== APP_STATUS_CODE ==
200
== APP_STATUS_BODY ==
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
== ADB ==
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
== PS ==
501066 Fri Dec 11 01:06:09 2026 /bin/bash ./appium.sh
501074 Fri Dec 11 01:06:09 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1067212 Sat Dec 12 11:36:33 2026 bash ./run.sh
1067241 Sat Dec 12 11:36:34 2026 uv run ushareiplay
1067244 Sat Dec 12 11:36:34 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1067300 Sat Dec 12 11:36:39 2026 ... adb ... -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument ...
== GIT ==
9f112c22 (HEAD -> main, tag: v0.333.2, origin/main, origin/HEAD) fix(run21): 歌单 stale 重找、陪座跳过群主自己的座位，消除整点 WARNING 与 confirm_seat 超时 (#576)
 M appium.sh
== CURRENT_LOG_HEAD ==
12-12 11:36:48 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
12-12 11:36:48 [D]__init__:31 - AppHandler.__init__ 完成: SoulHandler
12-12 11:36:48 [D]__init__:14 - SoulHandler AppHandler 初始化完成
== CURRENT_LOG_TAIL ==
12-12 15:01:01 [I]send_playing_message:123 - Hidden "RAW - Victoria Justice • RAW 2024-04-19"
12-12 15:02:57 [I]send_playing_message:123 - Hidden "还有事情可庆祝 - 杨千嬅 • 还有事情可庆祝 2022-12-20"
12-12 15:07:06 [I]send_playing_message:123 - Hidden "醒 - Mikann耙耙柑 • 生音记忆II·原声 2021-08-23"
```

### 本轮动作表

| pane | 注入命令 | 用途 |
|---|---|---|
| — | `herdr --machine ushare-play-103 pane list`；`tab list` | 复核面板拓扑与标题 |
| `w1:pA` | `echo <base64> \| base64 -d > /tmp/patrol22_probe.sh && bash /tmp/patrol22_probe.sh` | 只读健康探针：时间、Appium `/status`、adb、进程、git、日志清单、当前日志首尾 |
| `w1:pC` | `echo <base64> \| base64 -d > /tmp/patrol22_logs.sh && bash /tmp/patrol22_logs.sh` | 只读按 mtime 统计 24h 服务/chat 文件、级别计数与边界 |
| `w1:pC` | `echo <base64> \| base64 -d > /tmp/patrol22_sig.sh && bash /tmp/patrol22_sig.sh` | 只读聚合 24h `[E]`/`[W]` 签名、当前构建 `[W]`/`[C]`、修复证据 |
| `w1:pC` | `echo <base64> \| base64 -d > /tmp/patrol22_ctx.sh && bash /tmp/patrol22_ctx.sh` | 只读补查 `_init_driver` 的 adb 授权失败上下文 |
| `w1:p1` / `w1:pB` | 仅 `herdr pane read ... --source recent-unwrapped` | 查看 Appium 会话与 SharePlay 主循环尾部 |

所有探针均通过 base64 脚本注入；未执行 `./appium.sh`、`bash ./run.sh`、Ctrl+C、kill、房间聊天或座位命令。

---

## 2. 24h 日志统计表

按日志文件 mtime 纳入窗口。`UShareIPlay_2026-12-12_11-07-43.log` 内容首行早于其 mtime 对应的窗口边界，按要求按文件 mtime 纳入，并在边界中如实保留 `02:11:03` 起始内容。

### 2.1 服务日志 `UShareIPlay*.log`

| 文件 | [D] | [I] | [W] | [E] | [C] | Traceback | 首行 → 末行 |
|---|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-11_15-50-22.log` | 426 | 585 | 18 | 2 | 30 | 0 | 12-11 12:32:06 → 15:50:22 |
| `UShareIPlay_2026-12-11_16-17-15.log` | 82 | 210 | 5 | 1 | 0 | 0 | 12-11 15:52:01 → 16:17:15 |
| `UShareIPlay_2026-12-11_20-22-25.log` | 633 | 815 | 32 | 24 | 31 | 0 | 12-11 16:20:40 → 20:22:25 |
| `UShareIPlay_2026-12-11_22-02-24.log` | 144 | 305 | 14 | 1 | 5 | 0 | 12-11 20:23:55 → 22:02:24 |
| `UShareIPlay_2026-12-12_00-53-11.log` | 557 | 729 | 15 | 12 | 29 | 0 | 12-11 22:03:33 → 12-12 00:53:11 |
| `UShareIPlay_2026-12-12_01-50-50.log` | 106 | 236 | 5 | 0 | 4 | 0 | 12-12 00:55:04 → 01:50:50 |
| `UShareIPlay_2026-12-12_02-09-02.log` | 66 | 167 | 3 | 0 | 0 | 0 | 12-12 01:51:45 → 02:09:02 |
| `UShareIPlay_2026-12-12_11-07-43.log` | 566 | 936 | 20 | 1 | 5 | 0 | 12-12 02:11:03 → 11:07:43 |
| `UShareIPlay_2026-12-12_11-35-00.log` | 200 | 284 | 2 | 0 | 1 | 0 | 12-12 11:09:08 → 11:35:00 |
| **`UShareIPlay.log`（当前 #576）** | **608** | **737** | **6** | **0** | **15** | **0** | **11:36:48 → 15:10:11** |
| **合计** | **3388** | **5004** | **120** | **41** | **120** | **0** | — |

### 2.2 chat 日志 `chat*.log`

`chat` 日志中的 `[W]` / `[C]` 是聊天行分类标签，不是健康告警，不并入服务严重度判断。

| 文件 | [D] | [I] | [W]（聊天分类） | [E] | [C]（聊天分类） |
|---|---:|---:|---:|---:|---:|
| `chat_2026-12-11_15-46-53.log` | 0 | 79 | 21 | 0 | 1 |
| `chat_2026-12-11_16-18-55.log` | 0 | 11 | 0 | 0 | 1 |
| `chat_2026-12-11_20-17-22.log` | 0 | 118 | 19 | 0 | 5 |
| `chat_2026-12-11_21-57-10.log` | 0 | 22 | 9 | 0 | 2 |
| `chat_2026-12-12_00-52-19.log` | 0 | 144 | 58 | 0 | 3 |
| `chat_2026-12-12_01-43-49.log` | 0 | 16 | 0 | 0 | 1 |
| `chat_2026-12-12_02-02-36.log` | 0 | 7 | 0 | 0 | 0 |
| `chat_2026-12-12_11-02-28.log` | 0 | 94 | 5 | 0 | 0 |
| `chat_2026-12-12_11-19-43.log` | 0 | 17 | 3 | 0 | 0 |
| **`chat.log`（当前）** | 0 | 111 | 28 | 0 | 5 |
| **合计** | **0** | **619** | **143** | **0** | **18** |

### 2.3 `[E]` 签名聚合（服务日志，窗口内共 41 条）

以下为原始聚合输出的去重展示；时间均为 CST，文件为涉及该签名的日志文件。

| 签名 | 次数 | 时间点 | 涉及文件 |
|---|---:|---|---|
| `wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:` | 16 | 12-11 14:02:48；16:22:34；20:05:35、20:07:02、20:07:50、20:11:28；22:01:21、22:05:22、22:06:19、22:07:55、22:19:28、22:20:28、22:29:45、22:31:52；23:10:21、23:19:32 | `15-50-22`、`20-22-25`、`22-02-24`、`00-53-11` |
| `_init_driver:421 - 初始化 Appium Remote Driver 失败:` | 13 | 12-11 16:33:22、16:33:23、16:33:25、16:33:26、16:33:28、16:33:30、16:33:32、16:33:33、16:33:35、16:33:37、16:33:39、16:33:40、16:33:42 | `UShareIPlay_2026-12-11_20-22-25.log` |
| `confirm_seat:635 - Failed to find confirm button` | 3 | 12-11 12:34:10、15:54:09、20:11:43 | `15-50-22`、`16-17-15`、`20-22-25` |
| `wait_for_any_element:404 - wait_for_any_element: ['soul_webview'] 超时未找到任何元素: Message:` | 3 | 12-11 17:35:02、17:35:04；12-12 00:03:18 | `20-22-25`、`00-53-11` |
| `send_message:149 - cannot find input box entry, might be in loading` | 2 | 12-11 17:30:17、23:49:28 | `20-22-25`、`00-53-11` |
| `wait_for_any_element:404 - wait_for_any_element: ['edit_notice_confirm'] 超时未找到任何元素: Message:` | 2 | 12-11 17:34:53；12-12 00:03:10 | `20-22-25`、`00-53-11` |
| `confirm_seat:653 - Failed to find confirm button` | 1 | 12-12 08:59:24 | `UShareIPlay_2026-12-12_11-07-43.log` |
| `wait_for_any_element:404 - wait_for_any_element: ['go_back', 'minimize_screen', 'home_nav'] 超时未找到任何元素: Message:` | 1 | 12-11 19:01:41 | `20-22-25` |

所有 `[E]` 签名都已在 run21 §2.3 的历史签名集合中出现；本轮没有新增 `[E]` 签名。当前构建 `UShareIPlay.log` 的 `[E]=0`、traceback=0。

### 2.4 `[W]` 签名聚合与当前构建明细

24h 内 `[W]` 的主要重复签名如下；`_read_playlist_items:87` 的 16 条全部发生在旧构建日志，当前 #576 为 0。

| 签名 | 次数 | 时间点 | 涉及文件 |
|---|---:|---|---|
| `_read_playlist_items:87 - Error getting song/singer text, 7` | 16 | 12-11 18:00:42–18:00:45（5）；23:01:26（2）；12-12 06:00:31（1）、07:00:42–43（4）、08:00:40–41（4） | `20-22-25`、`00-53-11`、`11-07-43` |
| `wait_for_element:55 - Element room_name_in_dialog... not found within 2 seconds` | 14 | 12-11 12:33:28、15:53:30、16:22:03、17:30:38、17:33:42、20:05:21、20:09:20、20:27:34、22:06:41；12-12 00:56:26、01:53:31、02:12:29、11:10:30、11:38:06 | `15-50-22`、`16-17-15`、`20-22-25`、`22-02-24`、`00-53-11`、`01-50-50`、`02-09-02`、`11-07-43`、`11-35-00`、当前 |
| `react_to_page:548 - No events triggered, pressed back to exit unknown page` | 9 | 12-11 12:34:13、15:54:12、17:30:21、20:11:54、21:59:15、22:03:37、22:42:33、22:43:03；12-12 08:59:27 | `15-50-22`、`16-17-15`、`20-22-25`、`22-02-24`、`00-53-11`、`11-07-43` |
| `get_playlist_info:543 - play_mode_key drift detected...` | 6 | 12-11 13:00:49、17:00:35、23:01:10；12-12 01:01:02、02:00:38、03:00:37 | `15-50-22`、`20-22-25`、`00-53-11`、`01-50-50`、`02-09-02`、`11-07-43` |
| `wait_for_element_clickable:105 - Clickable element close_button_1... not found within 1.5 seconds` | 4 | 12-11 14:02:09、14:02:24；12-12 10:32:01、10:32:15 | `15-50-22`、`11-07-43` |
| `wait_for_element_clickable:105 - Clickable element confirm_seat... not found within 10 seconds` | 4 | 12-11 12:34:10、15:54:09、20:11:43；12-12 08:59:24 | `15-50-22`、`16-17-15`、`20-22-25`、`11-07-43` |
| `_do_refresh_online_users:155 - Online users count mismatch: scraped 4, expected 5...` | 3 | 12-11 19:15:04、20:20:19、22:21:01 | `20-22-25`、`00-53-11` |
| `_do_refresh_online_users:155 - Online users count mismatch: scraped 5, expected 6...` | 3 | 12-12 00:48:43、02:57:54、06:17:09 | `00-53-11`、`11-07-43` |
| `get_playlist_info:569 - Playing indicator invisible in playlist playing` | 3 | 12-11 18:00:48；12-12 02:00:44、06:00:36 | `20-22-25`、`02-09-02`、`11-07-43` |
| `sweep:376 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 3 | 12-11 17:33:59、20:10:08、22:53:01 | `20-22-25`、`00-53-11` |
| `_toggle:276 - 未找到座位面板按钮，无法切到 '收起' 状态` | 3 | 12-11 12:34:11、15:54:09、20:11:45 | `15-50-22`、`16-17-15`、`20-22-25` |
| `accompany_user:1606 - No user name found for right seat at desk 5` | 2 | 12-11 16:22:35、20:11:29 | `20-22-25` |
| `_do_refresh_online_users:155 - Online users count mismatch: scraped 4, expected 6...` | 2 | 12-11 13:59:18；12-12 12:24:36 | `15-50-22`、当前 |
| `execute:357 - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` | 2 | 12-11 21:00:39、21:01:10 | `22-02-24` |
| `get_playlist_info:564 - play_mode_key drift detected...` | 2 | 12-12 11:11:52、12:00:47 | `11-35-00`、当前 |
| `get_playlist_info:590 - Playing indicator invisible in playlist playing` | 2 | 12-12 12:00:52、13:00:48 | 当前 |
| `handle:84 - Failed to find greet button` | 2 | 12-11 13:53:01、21:43:55 | `15-50-22`、`22-02-24` |
| `_handle_occupied_seat:1193 - No occupant for seat 10` | 2 | 12-11 21:43:54；12-12 10:31:46 | `22-02-24`、`11-07-43` |
| `navigate_to_home:226 - Unknown page` | 2 | 12-11 19:01:42；12-12 01:01:22 | `20-22-25`、`01-50-50` |
| `_playlist_enter:1136 - Failed to query music in playlist` | 2 | 12-11 21:00:39、21:01:10 | `22-02-24` |
| `_read_playlist_items:87 - Error getting song/singer text, 4` | 2 | 12-12 00:01:10 | `00-53-11` |
| `wait_for_element:55 - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within 20 seconds` | 2 | 12-11 21:00:39、21:01:10 | `22-02-24` |
| `verify_focus_consistency:564 - Rescan is not self-consistent: 4 seats occupied but focus count is 5 (occupied: [9, 10, 11, 12]);...` | 2 | 12-11 13:23:35、14:38:15 | `15-50-22` |
| `verify_focus_consistency:564 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [1, 9, 10, 11, 12]);...` | 2 | 12-11 14:00:23、14:03:50 | `15-50-22` |
| `verify_focus_consistency:564 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [4, 9, 10, 11, 12]);...` | 1 | 12-11 13:48:05 | `15-50-22` |
| `verify_focus_consistency:564 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [7, 9, 10, 11, 12]);...` | 1 | 12-11 13:37:41 | `15-50-22` |

24h 内其余单次 `[W]` 签名（次数、时间、文件）：`accompany_user:1596`（1，12-11 14:02:49，`15-50-22`）；`accompany_user:1606` 左座（1，22:07:56，`00-53-11`）；`_classify:544`（1，17:33:31，`20-22-25`）；`_do_refresh_online_users:155` scraped 3/2（1，21:49:17，`22-02-24`）；scraped 7/8（1，12-12 13:36:05，当前）；`ensure_closed:759`（1，17:33:39，`20-22-25`）；`execute:258`（1，21:00:39，`22-02-24`）；`_flush_row:895`（1，17:33:39，`20-22-25`）；`get_playlist_info:543` random→list（1，12-11 15:00:30，`15-50-22`）；unknown→list（1，16:00:16，`16-17-15`）；`_handle_occupied_seat:1183` seat 10（1，14:01:02，`15-50-22`）；`_handle_occupied_seat:1193` seat 9（1，21:58:31，`22-02-24`）；`manage_admin:843`（1，21:44:20，`22-02-24`）；`_read_first_track:1222` stale（1，01:00:51，`01-50-50`）；`_toggle:278`（1，08:59:25，`11-07-43`）；`try_enter_existing_party:323`（1，17:30:29，`20-22-25`）；`wait_for_any_element:373` paused（1，01:01:21，`01-50-50`）；`wait_for_element:55` close_button_1（1，17:33:39，`20-22-25`）；`wait_for_element:55` room_info_close（1，17:33:35，`20-22-25`）；`wait_for_element_clickable:105` close_button_1 2s（1，17:33:38，`20-22-25`）；`wait_for_element_clickable:105` input_box_entry（1，17:30:17，`20-22-25`）；`wait_for_element_clickable:105` room_info_close（1，17:33:34，`20-22-25`）；`wait_for_element_clickable:110` stale soul_webview（1，00:03:14，`00-53-11`）；`wait_for_element_clickable:93` paused input_box_entry（1，23:49:28，`00-53-11`).

**当前构建 `UShareIPlay.log` 的 `[W]`/`[C]` 原始明细：**

| 类型 | 签名/事件 | 次数 | 时间点 |
|---|---|---:|---|
| W | `wait_for_element:55` room_name_in_dialog | 1 | 11:38:06 |
| W | `get_playlist_info:564` play mode drift | 1 | 12:00:47 |
| W | `get_playlist_info:590` Playing indicator invisible | **2** | 12:00:52、13:00:48 |
| W | `_do_refresh_online_users:155` scraped 4/expected 6 | 1 | 12:24:36 |
| W | `_do_refresh_online_users:155` scraped 7/expected 8 | 1 | 13:36:05 |
| C | `update_online_users:237` 用户进入 | 7 | 11:42:33、12:03:47、12:23:20、13:25:18、13:29:44、14:43:45、14:49:25 |
| C | `update_online_users:231` 用户离开 | 7 | 12:04:59、12:24:44、13:26:29、13:39:54、14:25:18、14:45:12、14:51:32 |
| C | `handle:72` User returned | 1 | 14:50:27 |

当前构建 `[C]=15` 的具体用户事件原始行包括：`Souffle` 进入、`Souler` 进/出、`孤岛` 进/出、`HelloWing` 进/出、`𝕲𝖎𝖗𝖑𝖎𝖘𝖍` 进/出、`Souffle` 离开、`HiGreg` 进/出、`妮可ཐིཋྀ罗绮🌙` 进入/返回/离开；均为正常在线用户变更，不是故障告警。

### 2.5 当前构建关键指标

| 指标 | 结果 | 证据 |
|---|---:|---|
| `Inspecting occupant` | 6 | 11:37:23、11:37:41、11:37:44、11:37:46、11:49:17、14:43:33 |
| 座位名片慢渲染 WARNING | 0 | 当前日志无 `seatcard_slow_warn` |
| 座位名片失败 ERROR | 0 | 当前日志无 `card_fail_err` |
| `confirm_seat` 失败 | 0 | 当前日志无 `Failed to find confirm button`；11:39:01 为 `Confirmed seat selection` |
| `_read_playlist_items:87` | 0 | 当前日志无该 warning |
| `Playing indicator invisible` | 2 | 12:00:52、13:00:48；随后分别 12:01:05、13:01:00 `Playback started` |
| `send_message` ERROR | 0 | 当前日志无该 ERROR |
| `soul_webview` ERROR | 0 | 当前日志无该 ERROR |
| `toggle_paused` | 0 | 当前日志无暂停期 toggle 记录 |
| Traceback | 0 | 当前日志 `grep Traceback` 无输出 |

上轮 #576 的两个修复均有正面证据：三次整点/定时歌单读取均继续 `Found 5/6/7 songs in playlist` 并启动播放，且 `_read_playlist_items:87` 为 0；11:39:01 的陪座路径成功确认入座，`confirm_seat:653` 与失败提示均为 0。当前窗口没有触发“跳过群主座位并返回 Already sitting next to”的专门日志，因此只能正面确认“确认按钮失败归零”，不能据此单独证明该分支被命中。

---

## 3. 问题清单（按严重度排序）

### N1（中低，需协调者决定）/ `Playing indicator invisible` 在当前构建按整点重复出现

- **性质**：既有签名复现，不是 #576 新增回归；本轮是当前构建唯一同一条 warning 重复出现的面。
- **证据**（`UShareIPlay.log`）：`12-12 12:00:52 [W]get_playlist_info:590 - Playing indicator invisible in playlist playing`；`12-12 13:00:48` 同签名各 1 次。两次分别随后出现 `12:01:05`、`13:01:00 [I]execute:386 - Playback started`。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:590`。
- **影响**：播放指示器元素在歌单读取窗口内偶发 stale/不可见；当前两次均未阻止后续读取与播放启动。
- **判定**：既有待办，满足“同一条 warning 反复出现”的本轮修复判据；不是新增签名。

### N2（中，历史既有）/ `_init_driver:421` 在 adb 授权窗口连续失败 13 次

- **性质**：24h 内旧构建的一次性连续失败批次，既有签名；不属于当前运行态。
- **证据**：`UShareIPlay_2026-12-11_20-22-25.log` 的 `12-11 16:33:22`–`16:33:42` 共 13 条 `[E]_init_driver:421`。上下文显示前段为 `Unable to find an active device ... available emulator-5554 (13)`，末段为 `adb: device still authorizing`；`16:34:10 [I]_on_driver_reinit:454 - Driver reinitialized and propagated to subscribers`，服务随后持续至 20:22:25。
- **代码位置**：`src/ushareiplay/bootstrap/container.py:421`。
- **影响**：当时 Appium driver 初始化重试失败，服务有短暂不可用窗口；当前 adb 两台设备均 online，当前构建 `[E]=0`。
- **判定**：既有环境/设备授权事件复现，不是本轮新增；交给协调者作为历史残余风险，不据此重启或修改远端。

### N3（低，既有）/ 在线用户人数抓取不一致后自动重试

- **性质**：两条不同签名各 1 次，不构成同一条 warning 反复刷屏。
- **证据**：当前构建 `12-12 12:24:36 [W]_do_refresh_online_users:155 - ... scraped 4, expected 6`；`13:36:05 ... scraped 7, expected 8`，之后均继续产生正常用户进出事件。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/online_list_source.py:155`（日志行号按当前远端构建）。
- **影响**：一次在线用户刷新结果不一致，代码自动重试；未见崩溃或持续错误。
- **判定**：既有良性重试面，不是新增签名，不单独开修复。

---

## 4. 与 run 21 的差异

### 4.1 当前构建指标对比

| 指标 | run21 当前构建 #575 | run22 当前构建 #576 | 变化与判定 |
|---|---:|---:|---|
| 当前构建日志窗口 | 02:11:03 → 10:35:10 | 11:36:48 → 15:10:11 | 两个构建均为各自进程窗口，时长不同 |
| `[E]` | 1 | **0** | `confirm_seat:653` 归零 |
| `[W]` | 20 | **6** | `_read_playlist_items:87` 9 → **0**；剩余为既有启动、播放指示器、在线人数面 |
| `[C]` | 5 | **15** | 正常用户进出/返回事件增加 |
| Traceback | 0 | **0** | 无变化 |
| `_read_playlist_items:87` | 9（3 个整点） | **0** | #576 修复生效 |
| `confirm_seat` 失败 | 1 | **0** | #576 修复生效；当前陪座成功确认 |
| `Playing indicator invisible` | 1 | **2** | 既有残余面仍在，且本轮同一条 warning 重复 |
| 新增当前构建错误签名 | 0 | **0** | 无新增 `[E]` 签名 |

### 4.2 与 run21 §2.3 / §2.4 的签名判定

- 当前构建的 4 类 `[W]` 签名（启动期 `room_name_in_dialog`、play mode drift、`Playing indicator invisible`、在线人数 mismatch）均已在 run21 §2.4 出现，全部为既有签名复现。
- 当前构建没有 `[E]`；24h 的 41 条 `[E]` 也全部落在 run21 §2.3 已知集合内，没有新增错误签名。
- run21 点名的 `_read_playlist_items:87` 本轮归零；run21 点名的 `confirm_seat:653` 本轮归零。
- run21 的 D1 名片修复继续无失败证据：当前 6 次 `Inspecting occupant`，0 次名片慢渲染 warning、0 次名片失败 error。D2/D3 本轮未产生对应触发条件，不能据日志证明。

---

## 5. 本轮结论

**需要修复（范围限于既有残余面，不是新增回归）。**

依据：

1. 服务、Appium、adb、SharePlay 主循环健康，当前构建 `[E]=0`、traceback=0，且日志持续有正常播放与用户变更业务行。
2. #576 两个目标修复均生效：`_read_playlist_items:87` 从 run21 当前构建 9 次降为 0；`confirm_seat:653` 从 1 次降为 0。
3. 但 `get_playlist_info:590 - Playing indicator invisible in playlist playing` 在当前构建 12:00:52、13:00:48 重复 2 次，符合本轮“同一条 warning 反复出现”的修复判据；这是 run21 fix report 明确留下的残余风险，应由协调者决定是否进入下一修复任务。

**交给协调者的既有待办：**

- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:590` 的 `Playing indicator invisible`：当前构建 2 次，均未阻断播放，但已重复。
- `_init_driver:421` 的 adb 授权失败批次：旧日志 13 次，已自动恢复，当前不复现。
- 在线用户计数不一致自动重试：当前构建两种消息各 1 次，未形成同签名刷屏。

---

## 6. 残余风险

1. `Playing indicator invisible` 的 stale/不可见路径仍可能在整点读取中触发；本轮两次均由后续播放成功收尾，但未在只读巡检中定位 UI 重绘根因。
2. 旧日志的 13 次 `_init_driver` 失败由远端设备 `unauthorized`/`still authorizing` 触发；当前 adb online，不代表下一次物理设备重连不会重现。
3. 当前构建运行约 3.5 小时，样本较 run21 短；`_read_playlist_items` 已观察到多个定时/用户触发播放均为 0 warning，但仍需后续整点窗口持续观察。
4. 远端工作树仍有 ` M appium.sh`，未触碰；后续若修改 Appium 启动脚本，必须先与该历史遗留变更对齐。
5. 本轮未主动操作 Soul 房间，D2/D3 和“跳过群主座位”专门分支只能依赖自然业务日志，不能作强制场景验证。

---

## 7. 协调者判定（run 22 编排协调者，2026-12-12）

**本轮结论（最终）：需修复 —— 范围限定为 N1 一项既有残余面。**

巡检任务 A 的 §5 判定「需要修复（范围限于既有残余面，不是新增回归）」成立，协调者认可：当前构建 `[E]=0`、traceback=0；24h 内 41 条 `[E]` 全部落在 run21 §2.3 的已知签名集合内，**无新增错误签名**；#576 的两个目标修复（`_read_playlist_items:87` 9→0、`confirm_seat:653` 1→0）均有正面证据。

按项目巡检规则——「warning 不停出现即说明出了问题，此时走 /systematic-debugging 解决」——本轮进入修复阶段：

| 编号 | 问题 | 反复证据 | 本轮处理要求 |
|---|---|---|---|
| **N1** | `get_playlist_info:590 - Playing indicator invisible in playlist playing`（`qq_music_handler.py:590`；run21 报告里的旧行号 `:569`） | 当前构建 **2 次 / 2 个整点**（12:00:52、13:00:48），24h 窗口 5 次 | **必须修复**：run 21 fix report 已把它明确列为残余风险并预留「按同一『重找一次』策略单独处理」；本轮已呈现按整点重复的特征 |
| N2 | `_init_driver:421` adb 授权失败批次 | 旧构建 12-11 16:33:22–16:33:42 连续 13 次 | **不修复**：设备 `unauthorized` / `still authorizing` 的一次性环境事件，16:34:10 已 `Driver reinitialized` 自动恢复；当前 adb 两台设备 online、当前构建 `[E]=0`。记为残余风险，**不据此重启远端，也不改远端 ` M appium.sh`** |
| N3 | 在线用户人数抓取不一致后自动重试 | 当前构建两种消息各 1 次（12:24:36、13:36:05） | **不修复**：非同一签名反复刷屏，属既有良性自愈重试 |

判定理由：

1. N1 在当前构建**按整点重复**出现（12:00、13:00 各一次），正落在规则点名的「同一条 warning 反复出现」上；两次虽最终都以 `Playback started` 收尾，但重复告警本身就是规则要治的对象。
2. N1 的处理方式在 run 21 已有既定先例（`_read_playlist_items` 的 stale 「重找一次」），本轮**只按同一策略处理**，禁止引入新机制、禁止扩大改动面。
3. N2/N3 不满足「反复」判据；N2 还牵涉远端 ` M appium.sh` 的历史遗留变更，本轮不碰。

修复阶段的执行要求见 run 22 编排任务 B（修复）。本节由协调者追加，目的是让下游任务（修复 → PR → 验收 → 合并部署）读到与本报告一致的唯一结论。
