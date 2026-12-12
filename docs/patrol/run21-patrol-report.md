# 巡检报告 — run 21（2026-12-12 10:35–10:40 CST）

- 巡检类型：只读 triage（未改代码、未重启健康服务、未 commit / push / 部署）
- 远端主机：`tony@192.168.8.103`（herdr machine `ushare-play-103`），全部远端命令经 `herdr pane run` 注入、`herdr pane read` 取回；未 SSH 直连、未 attach TUI、未 `pane focus`
- 远端仓库：`/home/tony/github.com/forchain/UShareIPlay`，`HEAD ff85aeb9`（`fix(seat): 名片多等渲染再取名… (#575)`，2026-12-12 02:08:02 +0800）
- 远端工作树：`git status --short` 仍只有 ` M appium.sh`（未触碰）
- 日志目录：`/home/tony/github.com/forchain/logs/`
- 复核窗口：最近 24 小时，按文件 mtime 取（2026-12-11 10:35 → 2026-12-12 10:36）
- 对照基线：run20 巡检报告（`docs/patrol/run20-patrol-report.md`，commit `a07f352`，窗口截至 2026-12-12 05:18）
- 所有时间戳为 CST +0800

---

## 1. 健康检查结论

**结论：Appium、adb、SharePlay 服务、主循环全部健康；本轮未重启任何东西。**

| 项 | 状态 | 原始证据（检查时刻 10:36–10:37） |
|---|---|---|
| Appium | 健康 | `curl /status` → `HTTP=200`，body `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`；进程 `501066 /bin/bash ./appium.sh`、`501074 node /usr/local/bin/appium --allow-insecure=…`（启动于 12-11 01:06:09，已运行约 1d09h） |
| Appium 会话 | 活跃 | `w1:p1` 尾部为真实会话请求：`[HTTP] <-- POST /session/.../execute/sync 200`；adb instrumentation 进程 `901382 … io.appium.uiautomator2.server.test` 在跑 |
| adb 设备 | online | `adb devices` → `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 `offline` / `unauthorized`；Appium 会话绑定物理机 `-s goldens-galaxy-note9.tail70818.ts.net:5555` |
| SharePlay 服务 | 在跑 | `901293 bash ./run.sh`、`901320 uv run ushareiplay`、`901323 …/.venv/bin/python3 …/bin/ushareiplay`（均启动于 12-12 02:10:48/49，已运行约 8h26m） |
| 主监控循环 | 存活 | `w1:pB` 最新业务行 `12-12 10:35:10 [I]send_playing_message:123 - Hidden "TIME FLIES - Taj Jackson …"`；当前日志尾行同为 10:35:10；检查时刻 10:37:14，距今约 2 分钟 |
| 远端构建 | 与 HEAD 一致 | 当前日志 `UShareIPlay.log` 起于 `12-12 02:11:03`（02:10:48 进程启动后），持续到 10:35:10，期间无新日志文件、无重启 |
| 远端时间 | — | `2026-12-12 10:36:27 CST` |

关键原始输出：

```
== APP_STATUS ==
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
== ADB ==
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
== PS ==
 501066 Fri Dec 11 01:06:09 2026 /bin/bash ./appium.sh
 501074 Fri Dec 11 01:06:09 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
 901293 Sat Dec 12 02:10:48 2026 bash ./run.sh
 901320 Sat Dec 12 02:10:48 2026 uv run ushareiplay
 901323 Sat Dec 12 02:10:49 2026 .../.venv/bin/python3 .../bin/ushareiplay
== GIT ==
ff85aeb9 (HEAD -> main, tag: v0.332.2, origin/main, origin/HEAD) fix(seat): 名片多等渲染再取名，暂停与重试不再刷假 ERROR (#575)
 M appium.sh
```

### 探测过程中的假结果（如实记录）

第一次直接在 `w1:pA` 注入的命令被 pane 转义：URL 末尾的 `;` 被写成 `status\;`，curl 实际请求 `/status;`，得到 `HTTP=404` + `{"status":9,"value":{"error":"unknown command",…}}`。这是**探测命令被改写造成的假结果，不是 Appium 故障**。改用 base64 写入脚本文件 `/tmp/patrol21_probe.sh` 后重测，得到 `HTTP=200` + `ready:true`。

pane 保留的回滚缓冲里混有 run20 的历史输出（05:09–05:24），本报告一律以带 `2026-12-12 10:3x` 时间戳的新输出为准。

### 本轮动作（which pane / which command）

| pane | 注入命令 | 用途 |
|---|---|---|
| `w1:pA` | `echo <base64> \| base64 -d > /tmp/patrol21_probe.sh && bash /tmp/patrol21_probe.sh` | 只读探测：time、curl /status、adb、ps、git、24h 日志清单、日志首尾 |
| `w1:pC` | `echo <base64> \| base64 -d > /tmp/patrol21_logs.sh && bash /tmp/patrol21_logs.sh` | 只读：逐文件级别计数、E/W 签名聚合、E 原文、当前构建指标 |
| `w1:pC` | `echo <base64> \| base64 -d > /tmp/patrol21_ctx.sh && bash /tmp/patrol21_ctx.sh` | 只读：08:59 / 10:31 上下文、歌单警告上下文、chat 计数 |
| `w1:p1` / `w1:pB` | 仅 `herdr pane read` | 只读查看 Appium 与会话、服务主循环尾部 |

**未执行任何 `./appium.sh`、`bash ./run.sh`、Ctrl+C 或 kill；未停止/启动任何进程。**

---

## 2. 24h 日志统计表

窗口内按 mtime 取到 11 个服务日志 + 10 个 chat 日志。注意 `UShareIPlay_2026-12-11_10-40-22.log` 文件内容起于 06:19（早于窗口起点 10:35），按文件取整统计，属于窗口边界外溢，已如实标注。

### 2.1 服务日志 `UShareIPlay*.log`

| 文件 | [D] | [I] | [W] | [E] | [C] | Traceback | 首行 → 末行 |
|---|---:|---:|---:|---:|---:|---:|---|
| UShareIPlay_2026-12-11_10-40-22.log | 562 | 776 | 45 | 14 | 30 | 2 | 12-11 06:19:08 → 10:40:22 |
| UShareIPlay_2026-12-11_11-33-49.log | 93 | 200 | 7 | 3 | 1 | 0 | 10:45:23 → 11:33:49 |
| UShareIPlay_2026-12-11_12-30-48.log | 144 | 244 | 8 | 5 | 1 | 1 | 11:36:11 → 12:30:48 |
| UShareIPlay_2026-12-11_15-50-22.log | 426 | 585 | 18 | 2 | 30 | 0 | 12:32:06 → 15:50:22 |
| UShareIPlay_2026-12-11_16-17-15.log | 82 | 210 | 5 | 1 | 0 | 0 | 15:52:01 → 16:17:15 |
| UShareIPlay_2026-12-11_20-22-25.log | 633 | 815 | 32 | 24 | 31 | 0 | 16:20:40 → 20:22:25 |
| UShareIPlay_2026-12-11_22-02-24.log | 144 | 305 | 14 | 1 | 5 | 0 | 20:23:55 → 22:02:24 |
| UShareIPlay_2026-12-12_00-53-11.log | 557 | 729 | 15 | 12 | 29 | 0 | 22:03:33 → 00:53:11 |
| UShareIPlay_2026-12-12_01-50-50.log | 106 | 236 | 5 | 0 | 4 | 0 | 00:55:04 → 01:50:50 |
| UShareIPlay_2026-12-12_02-09-02.log | 66 | 167 | 3 | 0 | 0 | 0 | 01:51:45 → 02:09:02 |
| **UShareIPlay.log（当前构建 #575）** | **527** | **876** | **20** | **1** | **5** | **0** | **02:11:03 → 10:35:10** |
| **合计** | **3340** | **5143** | **172** | **63** | **136** | **3** | — |

### 2.2 chat 日志 `chat*.log`

| 文件 | [D] | [I] | [W] | [E] | [C] |
|---|---:|---:|---:|---:|---:|
| chat_2026-12-11_11-30-10.log | 0 | 11 | 0 | 0 | 1 |
| chat_2026-12-11_12-10-35.log | 0 | 17 | 0 | 0 | 0 |
| chat_2026-12-11_15-46-53.log | 0 | 79 | 21 | 0 | 1 |
| chat_2026-12-11_16-18-55.log | 0 | 11 | 0 | 0 | 1 |
| chat_2026-12-11_20-17-22.log | 0 | 118 | 19 | 0 | 5 |
| chat_2026-12-11_21-57-10.log | 0 | 22 | 9 | 0 | 2 |
| chat_2026-12-12_00-52-19.log | 0 | 144 | 58 | 0 | 3 |
| chat_2026-12-12_01-43-49.log | 0 | 16 | 0 | 0 | 1 |
| chat_2026-12-12_02-02-36.log | 0 | 7 | 0 | 0 | 0 |
| chat.log（当前） | 0 | 82 | 5 | 0 | 0 |
| **合计** | **0** | **507** | **112** | **0** | **14** |

> chat 日志的 `[W]`/`[C]` 是聊天行分类标签（`[W]`=补漏扫描到的历史聊天行，`[C]`=命令/礼物/关键词行），**不是健康告警**，不计入 severity。

### 2.3 `[E]` 签名逐文件聚合（窗口内共 63 条）

| 签名 | 10-40 | 11-33 | 12-30 | 15-50 | 16-17 | 20-22 | 22-02 | 00-53 | 01-50 | 02-09 | 当前 | 合计 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| wait_for_any_element:404 `['souler_name','user_name']` | 4 | 1 | 1 | 1 | 0 | 5 | 1 | 9 | 0 | 0 | 0 | 22 |
| wait_for_any_element:404 `['edit_notice_confirm']` | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 4 |
| wait_for_any_element:404 `['soul_webview']` | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 4 |
| wait_for_any_element:404 `['go_back','minimize_screen','home_nav']` | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| confirm_seat（585/623/635/653） | 2 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | **1** | 8 |
| _init_driver:421 | 0 | 0 | 0 | 0 | 0 | 13 | 0 | 0 | 0 | 0 | 0 | 13 |
| expand_and_find_desks（317/350） | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| expand_rescan_and_collapse:734 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| send_message:149 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 3 |
| _restore_mic:313 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| _handle_occupied_seat:1191 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| click_element_at:147 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| **E 小计** | 14 | 3 | 5 | 2 | 1 | 24 | 1 | 12 | 0 | 0 | **1** | **63** |

3 条 Traceback 均出现在旧构建：`10-40-22.log` 2 条（07:23:46、07:45:08 的 `expand_rescan_and_collapse`）、`12-30-48.log` 1 条（12:02:50 `click_element_at`）；当前构建 **0**。

### 2.4 当前构建 `[W]`（20 条）与 `[C]`（5 条）

| W 签名 | 次数 | 时间点 |
|---|---:|---|
| `_read_playlist_items:87`（`Error getting song/singer text, 7`） | **9** | 06:00:31 ×1；07:00:42–43 ×4；08:00:40–41 ×4 |
| `wait_for_element_clickable:105` | 3 | 08:59:24（`confirm_seat` 10s 未到）；10:32:01、10:32:15（`close_button_1` 1.5s 未到） |
| `_do_refresh_online_users:155`（人数不一致，自动重试） | 2 | 02:57:54、06:17:09 |
| `wait_for_element:55`（启动期 `room_name_in_dialog` 2s） | 1 | 02:12:29 |
| `_toggle:278`（座位面板按钮不在页面上） | 1 | 08:59:25 |
| `react_to_page:548`（未知页面按返回兜底） | 1 | 08:59:27 |
| `_handle_occupied_seat:1193`（`No occupant for seat 10`） | 1 | 10:31:46 |
| `get_playlist_info:569`（`Playing indicator invisible`） | 1 | 06:00:36 |
| `get_playlist_info:543`（`play_mode_key drift`） | 1 | 03:00:37 |

当前构建 `[C]` 5 条，全部为良性用户进/退房事件：08:08:59 `User entered: Souffle`、08:32:49 `User left: Souffle`、08:58:45 `User left: 𝐎𝐫𝐞𝐨.！🍪`、09:33:52 `User entered: 🌬️`、10:31:26 `User entered: 𝐎𝐫𝐞𝐨.！🍪`。

**逐文件 W 刷屏扫描（单文件单签名 ≥10）结果为空**；当前构建最高为 `_read_playlist_items:87` 的 9 次（跨 3 次整点歌单刷新），见 3.2。

### 2.5 当前构建关键指标

```
Inspecting occupant: 7      seatcard_slow_warn: 0     card_fail_err: 0
accompany_userno: 0         TIMEOUT_souler: 0        edit_notice: 0
soul_webview_E: 0           send_message_E: 0        toggle_paused: 0
```

run19 的 D1（座位名片昵称超时）在当前构建仍是 **0 次超时 / 0 次慢渲染 WARNING / 0 次打不开名片 ERROR**，7 次 `Inspecting occupant` 全部正常完成，继续支持 #575 的有效性。D2（暂停期 send_message 假 ERROR）与 D3（公告编辑假 ERROR）因本轮窗口内无 `!stop`、无公告编辑事件而**未触发，无法从日志验证**。

---

## 3. 问题清单（按严重度排序）

### 判定口径

与 run20 报告（观察至 05:18）对比，05:18 之后本构建新增的日志内容只有：08:59 的一次 `/seat` 失败、06:00/07:00/08:00 三次整点歌单刷新警告、06:17 一次在线人数重试、10:31–10:32 的座位/送礼/房管事件。**没有任何一个新出现的日志签名**；全部为窗口内已存在的既有签名在新时段的复现。

### N1（中低）/ 08:59 一次 `/seat` 申请失败：`confirm_seat` 10s 未找到确认按钮

- **性质**：历史遗留表面在本轮复现，**不是新签名、不是 #575 引入的回归**（`confirm_seat` 在本窗口 8 个文件中出现 8 次；#575 只改座位名片读取与暂停/公告重试日志，未触碰确认按钮路径）。
- **证据**（`UShareIPlay.log`，行号 1017–1031）：
  ```
  12-12 08:59:14 [I]accompany_user:1621 - Sitting next to Macaron at desk 6, left side
  12-12 08:59:14 [I]_take_seat:1785 - Accompanying Macaron at desk 6, left seat
  12-12 08:59:24 [W]wait_for_element_clickable:105 - Clickable element confirm_seat:cn.soulapp.android:id/tvOperation not found within 10 seconds
  12-12 08:59:24 [E]confirm_seat:653 - Failed to find confirm button
  12-12 08:59:25 [W]_toggle:278 - 未找到座位面板按钮，无法切到 '收起' 状态
  12-12 08:59:25 [I]send_screen_message:60 - Silent command suppressed screen message: Failed to apply for seat, because Failed to find confirm button
  12-12 08:59:27 [W]react_to_page:548 - No events triggered, pressed back to exit unknown page
  ```
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:653`（`logger.error("Failed to find confirm button")`）。
- **影响**：这一次座位申请命令失败（用户侧被静默提示），随后兜底返回；本轮仅 1 次，未造成连续失败或崩溃。
- **判定**：既有已知面复现，可作为既有缺陷的待办，**不属于本轮新增回归**。

### N2（低）/ 整点歌单刷新的 `_read_playlist_items:87` 警告反复出现（9 次）

- **性质**：既有已知「QQ 音乐歌单读取」表面，本轮整点定时 `/playlist` 刷新时持续复现；符合“同一条 warning 反复”的问题信号，但按 run19 契约属于已知歌单面范围。
- **证据**（`UShareIPlay.log`）：
  ```
  12-12 06:00:31 [W]_read_playlist_items:87 - Error getting song/singer text, 7
  12-12 07:00:42 [W]_read_playlist_items:87 - Error getting song/singer text, 7
  12-12 07:00:43 [W]_read_playlist_items:87 - Error getting song/singer text, 7   (×3)
  12-12 08:00:40 [W]_read_playlist_items:87 - Error getting song/singer text, 7   (×2)
  12-12 08:00:41 [W]_read_playlist_items:87 - Error getting song/singer text, 7   (×2)
  ```
  伴随 `06:00:36 [W]get_playlist_info:569 - Playing indicator invisible in playlist playing`。每次刷新最终仍读取到 4–7 首歌并正常开始播放（`Playback started: mode=playlist`）。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:87`（`f"Error getting song/singer text, {len(items)}"`，此处 `len(items)=7`）。
- **影响**：歌单条目文本读取失败，属既有歌单面；不影响本轮播放启动。
- **判定**：既有已知、非本轮新增；但“每小时 4 条重复 WARNING”值得协调者按项目约定决定是否纳入既有歌单缺陷修复。

### N3（良性）/ 10:31 座位 10 预约与在座状态短暂不一致，自动重扫恢复

- **证据**：
  ```
  12-12 10:31:26 [I]check_seats_on_entry:1027 - Found reservation for user 𝐎𝐫𝐞𝐨.！🍪 on seat 10
  12-12 10:31:46 [W]_handle_occupied_seat:1193 - No occupant for seat 10
  12-12 10:32:43 [D]_sync_desks:519 - [seat-obs] 变更去向不明 [(10, 'appear')]
  12-12 10:32:43 [I]_request_full_scan:608 - Seat change with unknown destination [(10, 'appear')]; triggering full rescan.
  12-12 10:33:24 [I]inspect_occupant:371 - Inspecting occupant on seat 10 (right side)
  ```
- **判定**：既有 `_handle_occupied_seat` 世界面，随后按设计触发全量重扫并在 10:33:24 完成座位 10 探测，无 ERROR，**良性**。

### 其他 W 的判定（均为既有 / 良性）

- `wait_for_element_clickable:105 close_button_1` 2×（10:32:01/10:32:15）：1.5s 内未出现，紧接着 `Found clickable element: close_button` 成功收起弹窗、资料卡，**良性**。
- `_do_refresh_online_users:155` 2×：人数不一致自动重试，随后正常收尾，**良性**。
- `react_to_page:548`、`_toggle:278`、`wait_for_element:55`：见 N1 / 启动瞬时，**良性**。
- 当前构建 `[C]` 5 条均为用户进出房行为事件，**良性**。

---

## 4. run20 → run21 差异

| 指标（当前构建 `UShareIPlay.log`） | run20 @05:18 | run21 @10:35 | 变化 |
|---|---:|---:|---|
| 覆盖时段 | 02:11:03 → 05:15:00 | 02:11:03 → 10:35:10 | 同一进程，未重启 |
| `[E]` | 0 | **1** | +1（08:59 `confirm_seat`，既有签名） |
| `[W]` | 3 | **20** | +17（歌单 9 + 08:59 三连 + 10:31/10:32 等） |
| `[C]` | 0 | **5** | +5（均为用户进出房） |
| Traceback | 0 | **0** | 无 |
| 新增日志签名 | — | **0** | 无 |

05:18 之后新增的 1 条 ERROR 与 17 条 WARNING，全部属于 run20 已归类过的既有签名（`confirm_seat`、`_read_playlist_items`、`get_playlist_info`、`_do_refresh_online_users`、`wait_for_element_clickable`、`_toggle`、`react_to_page`、`_handle_occupied_seat`），**没有发现新的错误类型或新的堆栈**。

---

## 5. 本轮结论

**本轮无需修复（无新增回归）。**

依据：

1. 服务 / Appium / adb / 主循环全部健康，当前构建进程自 02:10:48 起未重启，主循环最新业务行在检查前约 2 分钟。
2. 当前构建 `[E]=1`、`[W]=20`、`[C]=5`、Traceback=0：唯一 ERROR 是既有 `confirm_seat` 面在 08:59 的复现，不是新签名，也不是 #575 引入。
3. 当前构建 `[W]` 中最突出的重复项是整点歌单刷新的 `_read_playlist_items:87`（9 次 / 3 个整点），属既有已知歌单面，最终播放均正常启动。
4. run19 的 D1 修复继续有效（7 次在座探测 0 超时、0 慢渲染告警），D2/D3 本轮未触发，无法验证。

**交给协调者的既有待办（非本轮新增，不构成本轮修复请求）**：`confirm_seat` 的“确认按钮 10s 未找到”面（本轮 1 次、窗口内 8 次）与整点歌单文本读取警告（本轮 9 次），均建议按既有缺陷池处理，是否进入修复阶段由协调者决定。

---

## 6. 残余风险

1. **样本仍偏小**：当前构建 8.4 小时仅 7 次在座探测，D1 的 0 失败结论置信度有限，建议白天活跃时段继续观察。
2. **08:59 座位面板按钮缺失的根因无法仅凭日志区分**：可能是弹窗/抽屉遮挡，也可能是面板状态缓存过期（`is_expanded` 沿用缓存），未在只读巡检中复现验证。
3. **歌单面仍会偶发**：`_read_playlist_items` / `get_playlist_info` 仍持续出现，`/info` 可能继续显示“播放模式: 未知 / 暂无活跃歌单”，按 run19 契约不重开。
4. **`/status` 探测曾受 pane 转义影响**：本次已用脚本文件规避；后续巡检应继续优先用脚本注入，避免把命令改写误判为服务故障。
5. **远端工作树仍有 ` M appium.sh`**：部署基线不是纯 `ff85aeb9`，本报告未触碰；若后续修复涉及 `appium.sh`，需先与远端现状对齐。

---

## 7. 协调者判定（run 21 编排协调者，2026-12-12）

**本轮结论（最终）：需修复 —— 范围限定为 N1 与 N2 两项既有遗留面。**

巡检任务 A 的 §5 判定是「本轮无需修复（无新增回归）」，该判定针对**新增回归**，协调者认可这一结论：窗口内 0 条新签名、0 条 traceback、当前构建 0 条新栈。

但 §5 末尾把两个反复出现的既有面交由协调者定夺。按项目巡检规则——「warning 不停出现即说明出了问题，此时走 /systematic-debugging 解决」——协调者判定本轮**进入修复阶段**：

| 编号 | 问题 | 反复证据 | 本轮处理要求 |
|---|---|---|---|
| **N2** | `_read_playlist_items:87`（QQ 音乐歌单条目文本读取失败，`qq_music_handler.py:87`） | 当前构建 **9 次 / 3 个整点刷新**（每小时 3~4 条），24h 窗口 10 次 | **必须修复**：典型的「同一条 warning 反复出现」，由整点定时歌单刷新稳定复现 |
| **N1** | `confirm_seat:653`「Failed to find confirm button」 | 24h 窗口 **8 次**、当前构建 1 次（08:59:24） | **尝试修复**：该面在 run19 / run20 及 3 份 2026-12-11 验收报告中被标为「下一轮另开单」却始终未开单，属累积欠账，本轮结清；若证据不足以定位根因，允许记为 `skipped` 并写明理由，**禁止猜测性改动** |

判定理由：

1. `_read_playlist_items:87` 每小时稳定复现 3~4 次，正落在规则点名的「warning 不停出现」上；即使歌单最终播放正常，重复告警本身就是规则要治的对象。
2. `confirm_seat` 是真实 `[E]`（不是 W），且已被连续三轮推迟，属于「每轮都说下一轮修、实际从不修」的累积欠账，本轮一并结清。
3. 两条均不在 #575 的改动范围内；修复不得借机扩大范围，也不得改动与这两项无关的文件。

修复阶段的执行要求见 run 21 编排任务 B（修复）。本节由协调者追加，目的是让下游任务（修复 → PR → 验收 → 合并部署）读到与本报告一致的唯一结论。
