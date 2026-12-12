# 巡检报告 — run 20（2026-12-12 05:08–05:18 CST）

- 巡检类型：只读 triage；允许重启，但本轮**未重启任何服务**
- 远端主机：`tony@192.168.8.103`（herdr workspace `w1`，label "Soul"）
- 远端仓库：`/home/tony/github.com/forchain/UShareIPlay`，`HEAD ff85aeb9`（`fix(seat): 名片多等渲染再取名… (#575)`，提交时间 2026-12-12 02:08:02 +0800）
- 远端工作树：`git status --short` 仍只有 ` M appium.sh`（本地改动已核对，未触碰）
- 日志目录：`/home/tony/github.com/forchain/logs/`
- 复核窗口：**2026-12-11 05:00 → 2026-12-12 05:18（CST +0800）**，按文件 mtime 取窗口内文件
- 交互方式：全部经 `herdr pane run` / `herdr pane read` 注入与读取；未 attach TUI、未 `pane focus`
- 本轮未修改 `src/`、`tests/`，未 commit / push / 部署

---

## 1. 服务健康状态

**结论：Appium、adb、SharePlay 三者全部健康，主循环存活；本轮无重启动作。**

| 项 | 状态 | 原始证据（检查时刻 05:09–05:18） |
|---|---|---|
| 主监控循环 | **存活** | `w1:pB` 最新行 `12-12 05:15:00 [I]send_playing_message:123 - Hidden "梦里 - Secret Garden …"`，距 05:18:12 约 3 分钟；当前日志最后一行同为 05:15:00 |
| SharePlay 进程 | **在跑** | `901293 bash ./run.sh`、`901320 uv run ushareiplay`、`901323 .../.venv/bin/python3 .../bin/ushareiplay`（均于 `12-12 02:10:48/49` 启动，已运行 3h05m） |
| Appium | **在跑** | `curl /status` → `HTTP=200`，响应体 `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`；进程 `501066 /bin/bash ./appium.sh`、`501074 node /usr/local/bin/appium --allow-insecure=…`（`12-11 01:06:09` 启动，已运行 1d04h）；`w1:p1` 正在执行真实会话（`POST /execute/sync` 200、`mobile: shell dumpsys media_session` 200），adb instrumentation 进程 `901382 … io.appium.uiautomator2.server.test` 在跑 |
| adb 设备 | **online** | `adb devices` → `emulator-5554   device`、`goldens-galaxy-note9.tail70818.ts.net:5555      device`；Appium 会话明确绑定物理机 `-s goldens-galaxy-note9.tail70818.ts.net:5555`，无 `offline`/`unauthorized` |
| 远端时间 | — | `Sat Dec 12 05:18:12 AM CST 2026` |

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
501074 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
901293 bash ./run.sh
901320 uv run ushareiplay
901323 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
== GIT ==
 M appium.sh
ff85aeb9 2026-12-12 02:08:02 +0800 fix(seat): 名片多等渲染再取名，暂停与重试不再刷假 ERROR (#575)
f592c393 2026-12-11 22:01:54 +0800 fix(log): 补漏锚点降到 DEBUG，别占 CRITICAL 频道 (#574)
```

两次探测的说明（如实记录）：

1. 第一次在 `w1:pA` 注入 `curl ... /status` 时，命令被 pane 转义成 `status\;`，响应为 `HTTP=404`；改用脚本文件后重测得到 **`HTTP=200` + `ready:true`**，404 是探测命令被改写造成的假结果，不是 Appium 故障。
2. 在 `w1:p1` 保留的回滚缓冲（读取约 1.4 万行 / 请求 2 万行）中**未找到 Appium 启动 banner**（`Appium REST http interface listener started` / `Welcome to Appium`），故 liveness 以 `/status` 200 + `ready:true` + 进程存活 + 真实会话执行 为依据，而不是 banner。这一点如实说明，未作猜测。

### 本轮动作（which pane / which command）

| pane | 注入命令 | 用途 |
|---|---|---|
| `w1:pA` | `bash /tmp/patrol20_probe.sh` | 只读探测：`date`、`curl /status`、`adb devices`、`pgrep`、`git status/log`、`find` 24h 日志 |
| `w1:pA` | `bash /tmp/patrol20_loc.sh` | 只读：定位部署源码中关键函数的行号 |
| `w1:pC` | `bash /tmp/patrol20_logs.sh` / `…logs2.sh` / `…logs3.sh` / `…logs4.sh` / `…logs5.sh` / `…variants.sh` / `…c.sh` / `…final.sh` | 只读：逐文件级别统计、签名提取、首末时间、上下文取证 |
| `w1:pC` | `grep -h go_back /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-11_20-22-25.log` | 只读取单条签名时间 |
| `w1:p1` / `w1:pB` | 仅 `herdr pane read` | 只读查看面板 |

**未执行任何 `./appium.sh`、`bash ./run.sh`、Ctrl+C 或 kill；未停止/启动任何进程。**

> 观察（非缺陷）：窗口内共观察到 **6 次服务启动**：16:20:40、20:23:55、22:03:33、00:55:04、01:51:45、02:11:03。其中 4 次前一条日志为 `stop:401 - Application stopped`（20:22:25、00:53:11、01:50:50、02:09:02）；另两个文件（`16-17-15`、`22-02-24`）在普通业务行处直接截断、无 stop 行，随后分别在 16:20:40 / 22:03:33 重启。日志中未见 traceback 伴随任何一次重启；02:09 停止与 02:11 启动对应 `#575` 部署（提交 02:08）。这些重启均在本次巡检开始之前发生，**不是本轮操作**。

---

## 2. 24h 日志统计表

窗口内共 25 个文件（13 个服务日志 + 12 个 chat 日志），逐文件 `grep -c` 统计：

### 2.1 服务日志 `UShareIPlay*.log`

| 文件 | [E] | [W] | [C] | [I]（参考） |
|---|---:|---:|---:|---:|
| UShareIPlay_2026-12-11_05-38-48.log | 1 | 3 | 0 | 9611 |
| UShareIPlay_2026-12-11_06-17-48.log | 2 | 2 | 0 | 157 |
| UShareIPlay_2026-12-11_10-40-22.log | 14 | 45 | 30 | 776 |
| UShareIPlay_2026-12-11_11-33-49.log | 3 | 7 | 1 | 200 |
| UShareIPlay_2026-12-11_12-30-48.log | 5 | 8 | 1 | 244 |
| UShareIPlay_2026-12-11_15-50-22.log | 2 | 18 | 30 | 585 |
| UShareIPlay_2026-12-11_16-17-15.log | 1 | 5 | 0 | 210 |
| UShareIPlay_2026-12-11_20-22-25.log | 24 | 32 | 31 | 815 |
| UShareIPlay_2026-12-11_22-02-24.log | 1 | 14 | 5 | 305 |
| UShareIPlay_2026-12-12_00-53-11.log | 12 | 15 | 29 | 729 |
| UShareIPlay_2026-12-12_01-50-50.log | 0 | 5 | 4 | 236 |
| UShareIPlay_2026-12-12_02-09-02.log | 0 | 3 | 0 | 167 |
| **UShareIPlay.log（当前构建 #575）** | **0** | **3** | **0** | **331** |
| **合计** | **65** | **160** | **131** | **14366** |

### 2.2 chat 日志 `chat*.log`

| 文件 | [E] | [W] | [C] | [I]（参考） |
|---|---:|---:|---:|---:|
| chat_2026-12-11_05-40-40.log | 0 | 0 | 0 | 3 |
| chat_2026-12-11_10-30-27.log | 0 | 24 | 13 | 101 |
| chat_2026-12-11_11-30-10.log | 0 | 0 | 1 | 11 |
| chat_2026-12-11_12-10-35.log | 0 | 0 | 0 | 17 |
| chat_2026-12-11_15-46-53.log | 0 | 21 | 1 | 79 |
| chat_2026-12-11_16-18-55.log | 0 | 0 | 1 | 11 |
| chat_2026-12-11_20-17-22.log | 0 | 19 | 5 | 118 |
| chat_2026-12-11_21-57-10.log | 0 | 9 | 2 | 22 |
| chat_2026-12-12_00-52-19.log | 0 | 58 | 3 | 144 |
| chat_2026-12-12_01-43-49.log | 0 | 0 | 1 | 16 |
| chat_2026-12-12_02-02-36.log | 0 | 0 | 0 | 7 |
| **chat.log（当前）** | **0** | **0** | **0** | **36** |
| **合计** | **0** | **131** | **27** | **565** |

> **chat 日志的 `[W]`/`[C]` 不是告警级别，而是聊天行分类标签**（`chat.log` 使用同一套 logging 格式：`%(asctime)s [%(levelname)s] %(message)s`，见 `src/ushareiplay/adapters/outbound/system/runtime_logging.py:165-182`）：
> `[C]` 对应 `chat_logger.critical(...)` 记录的**命令 / 礼物 / 关键词@** 行（`src/ushareiplay/adapters/inbound/runtime/message_manager.py:348,364,372`）；`[W]` 对应**补漏回滚（missed-history backfill）**扫描到的历史聊天行（`message_manager.py:518`）；`[I]` 是普通聊天/入场行。
> 因此 chat 日志的 `[W]`=131、`[C]`=27 **不是服务健康告警**，本报告在问题判定中不计入 severity。

### 2.3 窗口内总量

- 服务日志：`[E]` **65**、`[W]` **160**、`[C]` **131**
- chat 日志：`[E]` 0、`[W]` 131（补漏聊天行）、`[C]` 27（命令/礼物/关键词聊天行）
- 当前部署 `#575` 构建（`UShareIPlay.log`，02:11:03–05:15:00）：`[E]` **0**、`[W]` **3**、`[C]` **0**、traceback **0**；部署前最后一段旧构建 `02-09-02.log`（01:51:45–02:09:02）为 `[E]` 0、`[W]` 3、`[C]` 0

---

## 3. 问题清单（按出现频次降序）

### 3.1 当前部署（#575，02:11:03–05:15:00）的异常

**`[E]` = 0，`[C]` = 0，traceback = 0。** 仅 3 条 `[W]`，全部为既有良性与既有已知歌单面：

| 时间 | 签名 | 原文摘要 | 代码位置 | 判定 |
|---|---|---|---|---|
| 02:12:29 | `wait_for_element:55` | `Element room_name_in_dialog … not found within 2 seconds` | `src/ushareiplay/adapters/outbound/appium/ui/element_finder.py:40`（调用方 `room_profile.py:1483 initialize_from_ui`，日志锚点 `:1506`） | **既有已知 / BENIGN**：启动瞬间 2s 未取到房间名，同一秒 `Initialized room name from UI: theme=助眠, title=自然声音` 成功 |
| 02:57:54 | `_do_refresh_online_users:155` | `Online users count mismatch: scraped 5, expected 6. Retrying once...` | `src/ushareiplay/adapters/outbound/appium/soul/online_list_source.py:139` | **既有已知 / BENIGN**：自动重试，02:57:59 `Detected no_more_data` 正常收尾 |
| 03:00:37 | `get_playlist_info:543` | `play_mode_key drift detected in playlist UI: recorded=unknown, detected=random` | `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:506` | **既有已知歌单面**（run19 契约，不重开） |

`#575` 新增的两条座位名片分级日志在当前构建中的计数均为 **0**：

```
seatcard_slow_warn ([W] seat card is on screen but the nickname had not rendered) = 0
card_fail_err    ([E] tapping the avatar did not open a seat card)                = 0
```

### 3.2 全窗口 `[E]` 签名（含部署前历史）

排名按窗口内出现次数降序；`#575` 之后（02:11 起）**没有任何一条 `[E]`**。

| # | 签名 | 次数 | 首次 → 末次 | 代码位置（部署源码 HEAD `ff85aeb9`） | 严重度 | 判定 |
|---:|---|---:|---|---|---|---|
| 1 | `wait_for_any_element ['souler_name','user_name']` | **23** | 12-11 05:40:30 → 12-11 23:19:32 | `element_finder.py:404`（`quiet=False` 的错误出口）；调用方 `seat_panel_driver.py:583-615`（座位名片） | 中 | **既有已知 D1**；`#575` 已修（1.5s→4s、quiet、分级）。**当前构建 0 次** |
| 2 | `_init_driver` | **13** | 12-11 16:33:22 → 16:33:42 | `src/ushareiplay/bootstrap/container.py:371` | 中 | **既有已知**：16:33 单点 20 秒内连续 13 次 Appium 初始化失败；当前构建 0 |
| 3 | `confirm_seat` | **7** | 12-11 07:49:35 → 20:11:43 | `seat_panel_driver.py:647`（日志锚点 `:585/:623/:635`） | 中低 | **既有已知**：座位面板确认按钮未找到；当前构建 0 |
| 4 | `wait_for_any_element ['soul_webview']` | **4** | 12-11 12:02:53 → 12-12 00:03:18 | `element_finder.py:404`；调用方 `row_editor.click_until`（公告编辑） | 低（行为自愈） | **既有已知 D3**：`until=gone` 的超时被当 ERROR 打；当前构建 0 |
| 5 | `wait_for_any_element ['edit_notice_confirm']` | **4** | 12-11 07:49:52 → 12-12 00:03:10 | 同上 | 低（行为自愈） | **既有已知 D3**；当前构建 0 |
| 6 | `send_message` | **3** | 12-11 09:42:06 → 23:49:28 | `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:132`（错误在 `:149`） | 低 | **既有已知 D2**：`!stop` 暂停期误报；`#575` 已加早返回。当前构建无 `!stop`，未触发 |
| 7 | `_restore_mic` | **3** | 12-11 03:01:45 → 07:01:20 | `src/ushareiplay/modules/playback/use_cases.py:309`（日志锚点 `:313`） | 低 | **既有已知**：播放后恢复麦克风按钮未找到；当前构建 0 |
| 8 | `expand_and_find_desks` | **3** | 12-11 09:04:10 → 10:47:35 | `src/ushareiplay/modules/seat/use_cases.py:873`（日志锚点 `:317/:350`） | 中低 | **既有已知**：展开座位面板取不到桌位/被抽屉遮挡；当前构建 0 |
| 9 | `expand_rescan_and_collapse` | **2** | 12-11 07:23:46 → 07:45:08 | `src/ushareiplay/modules/seat/use_cases.py:678`（日志锚点 `:734`） | 中低 | **既有已知**（异常中断展开重扫）；当前构建 0 |
| 10 | `_handle_occupied_seat` | **1** | 12-11 09:03:52 | `src/ushareiplay/modules/seat/use_cases.py:1175`（日志锚点 `:1191`） | 低 | **既有已知**：`Souler … is already in seat 10` |
| 11 | `click_element_at` | **1** | 12-11 12:02:50 | `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:110`（日志锚点 `:147`） | 低 | **既有已知**：单次点击异常 |
| 12 | `wait_for_any_element ['go_back','minimize_screen','home_nav']` | **1** | 12-11 19:01:41 | `element_finder.py:404`；随后 `navigate_to_home` 判 `Unknown page` | 低 | **既有已知**：未知页面兜底 |

**判定：以上 12 类 `[E]` 全部为“既有已知”，窗口内 `[E]` 合计 65 条中，0 条属于新增回归。**

### 3.3 run 19 验收项复核

| run19 缺陷 | 验收期望 | 本轮实测 |
|---|---|---|
| **D1** 座位名片昵称探测超时（约占在座探测 60%） | `[E]wait_for_any_element ['souler_name','user_name']` 显著下降；`[W]accompany_user … No user name found` 同步下降 | **当前构建 0 次**；窗口内 `accompany_user` 最后一条为 12-11 22:07:56，之后为 0。当前构建 4 次 `Inspecting occupant`（02:11:06/02:12:03/02:12:07/02:12:10）全部在约 2s 内完成并按 back，**0 次超时、0 次慢渲染 WARNING、0 次打不开名片 ERROR** |
| **D2** 暂停期 `send_message` 误报 ERROR | `!stop` 暂停期间不再出现 `[E]send_message:149` | 当前构建无 `!stop` / 无暂停事件（`[C]toggle_paused`=0），**未触发，无法从日志验证**；代码侧 `#575` 已加 `is_interrupted()` 早返回（已核对 `git show`） |
| **D3** 公告编辑重试探测把预期超时打成 ERROR | 公告编辑成功时不再出现 `['edit_notice_confirm']` / `['soul_webview']` 假 ERROR | 当前构建窗口内**没有公告编辑事件**，未触发，**无法从日志验证**；最后一条 `edit_notice_confirm`/`soul_webview` 均为 12-12 00:03（`#575` 之前） |

D1 的定量对照（按 `Inspecting occupant` 次数）：

| 构建 / 文件 | 在座探测次数 | `['souler_name','user_name']` `[E]` | 失败率 |
|---|---:|---:|---:|
| `00-53-11.log`（`f592c39`，22:03–00:53） | 15 | 9 | **60%** |
| `01-50-50.log`（`f592c39`，00:55–01:50） | 4 | 0 | 0% |
| `02-09-02.log`（`f592c39`，01:51–02:09） | 4 | 0 | 0% |
| **`UShareIPlay.log`（`#575`，02:11–05:15）** | **4** | **0** | **0%** |

> 如实说明：失败率在 `#575` 部署**之前**（00:55 那次重启后）就已经归零，因此仅凭日志不能把“归零”完全归因于 `#575` 的 1.5s→4s 改动；可以确认的是——**当前部署没有回归，且 run19 的主签名与新增的慢渲染 WARNING 均为 0**。另外当前构建只有 4 次在座探测（凌晨房间安静），样本偏小，需后续巡检继续观察。

### 3.4 `[W]` 签名（服务日志，按次数降序）

| # | 签名 | 次数 | 首次 → 末次 | 代码位置 | 判定 |
|---:|---|---:|---|---|---|
| 1 | `wait_for_element` | 25 | 12-11 03:01:44 → 12-12 02:12:29 | `element_finder.py:40` | **BENIGN / 既有**：含启动期 `room_name_in_dialog` 2s、`toggle_mic` 10s 等瞬时未到，随后流程正常 |
| 2 | `wait_for_element_clickable` | 20 | 12-11 07:48:19 → 12-12 00:03:14 | `element_finder.py:88` | **BENIGN / 既有**：含暂停跳过与瞬时 `Stale element reference` |
| 3 | `react_to_page` | 18 | 12-11 07:23:49 → 22:43:03 | `event_manager.py:442` | **BENIGN / 既有**：未知页面按返回兜底 |
| 4 | `get_playlist_info` | 17 | 12-11 03:00:52 → 12-12 03:00:37 | `qq_music_handler.py:506` | **既有已知歌单面**（`play_mode_key drift` / `Playing indicator invisible`） |
| 5 | `_do_refresh_online_users` | 13 | 12-11 01:32:08 → 12-12 02:57:54 | `online_list_source.py:139` | **BENIGN / 既有**：人数不一致自动重试 |
| 6 | `_toggle` | 12 | 12-11 07:23:46 → 20:11:45 | `seat_panel_driver.py:275` | **既有已知**：座位面板按钮未找到、无法切“收起”；当前构建 0 |
| 7 | `_read_playlist_items` | 10 | 12-11 07:50:58 → 12-12 00:01:10 | `qq_music_handler.py:60` | **既有已知歌单面**：stale 元素导致个别行读取失败 |
| 8 | `verify_focus_consistency` | 8 | 12-11 09:43:18 → 14:38:15 | `ledger.py:522` | **既有已知**：重扫与专注人数不自洽；16:20 部署 `3843b38` 后未再出现 |
| 9 | `_handle_occupied_seat` | 5 | 12-11 08:45:59 → 21:58:31 | `seat/use_cases.py:1175` | **既有已知**：`No occupant for seat N` |
| 10 | `accompany_user` | 5 | 12-11 07:49:20 → 22:07:56 | `seat/use_cases.py:1551` | **D1 下游症状**（非独立缺陷） |
| 11 | `sweep` | 4 | 12-11 07:48:43 → 22:53:01 | `gesture_handler.py:337` | **BENIGN**：滚动到上限未找到即止 |
| 12 | `handle` | 4 | 12-11 09:03:53 → 21:43:55 | `follower_message.py:84` | **既有已知**：`Failed to find greet button` |
| 13 | `execute` | 3 | 12-11 21:00:39 → 21:01:10 | `modules/playback/use_cases.py`（播放执行） | **既有已知歌单面**：`Failed to query music playlist` |
| 14 | `try_enter_existing_party` | 2 | 12-11 07:45:25 → 17:30:29 | `party_driver.py:323` | **既有已知**：`派对关闭了` |
| 15 | `_playlist_enter` | 2 | 12-11 21:00:39 → 21:01:10 | `qq_music_ui_driver.py:1121` | **既有已知歌单面** |
| 16 | `navigate_to_home` | 2 | 12-11 19:01:42 → 12-12 01:01:22 | 首页导航 | **BENIGN**：`Unknown page` |
| 17 | `_flush_row` | 2 | 12-11 07:48:24 → 17:33:39 | `room_profile.py` | **既有已知**：话题更新过频，5 分钟后重试 |
| 18 | `ensure_closed` | 2 | 12-11 07:48:24 → 17:33:39 | `room_profile.py:760` | **BENIGN**：关闭房间信息失败回退 press_back |
| 19 | `_classify` | 2 | 12-11 07:48:15 → 17:33:31 | `room_profile.py:408` | **既有已知**：话题更新过频隐藏编辑框 |
| 20 | 单次签名（各 1 次，共 4 类） | 1×4 | — | — | `wait_for_any_element`（暂停跳过，12-12 01:01:21）、`_read_first_track`（01:00:51，歌单面）、`manage_admin`（21:44:20，`未找到用户`）、`ensure_synced_on_return`（07:45:32，下次返回重试） | 均为 **BENIGN / 既有已知** |

当前构建 3 条 `[W]`，分属上表第 1/4/5 类，无连续刷屏：`wait_for_element` 1 条（02:12:29 启动期取房间名，随后立即成功）、`_do_refresh_online_users` 1 条（02:57:54，自动重试成功）、`get_playlist_info` 1 条（03:00:37，歌单面 drift）。

### 3.5 `[C]` 签名（服务日志）

| 签名 | 次数 | 首次 → 末次 | 代码位置 | 判定 |
|---|---:|---|---|---|
| `_scan_missed_history` | **55** | 12-11 06:52:35 → 20:13:45 | `message_manager.py:479`（`#574` 后锚点已降到 DEBUG，`:487`） | **既有已知，已修复**：补漏锚点曾占用 CRITICAL 频道；22:03 部署 `#574` 后 **0 次** |
| `update_online_users` | 53 | 12-11 06:52:49 → 12-12 01:09:33 | `modules/room/use_cases.py:220` | **良性运维事件**：用户进/退房（行为触发，符合日志铁律） |
| `_console_input` | 14 | 12-11 17:57:54 → 23:50:21 | `bootstrap/runtime_loop.py:144` | **良性运维事件**：人工命令 `/skip`、`/pack redeem/open`、`!stop` 等 |
| `toggle_paused` | 6 | 12-11 22:43:14 → 12-12 01:04:39 | `runtime_services.py:272` | **良性运维事件**：暂停/恢复 |
| `handle` | 3 | 12-11 09:03:26 → 21:42:18 | `follower_message.py:72` | **良性行为事件**：`User returned: …` |

当前构建 `[C]` = **0**，CRITICAL 频道干净。

### 3.6 历史噪音（已确认修复，非本轮问题）

- `UShareIPlay_2026-12-11_05-38-48.log` 的 **9611 条 `[I]`**：`guard` / `_flush_row` 在客位房的周期性静默日志（run19 已定位），当前构建 `[I]guard` = **0**。
- `_scan_missed_history` 的 55 条 `[C]`：`#574`（22:01）后消失，当前构建 0。
- `_init_driver` 13 条（16:33）：仅旧构建，当前 0。

---

## 4. 结论

**本轮无新增问题。** 当前部署 `#575`（`HEAD ff85aeb9`）自 02:11:03 起至 05:15:00 的 `UShareIPlay.log` 中：

- `[E]` = **0**、`[C]` = **0**、traceback = **0**
- `[W]` = 3，均为启动瞬时 / 自动重试 / 既有歌单面，**无连续重复告警**
- run19 的三条主签名（座位名片昵称超时、暂停期 `send_message` 假 ERROR、公告编辑假 ERROR）在当前构建**均未出现**；其中 D1 有 4 次真实在座探测作正面证据，D2/D3 因当前窗口内**无 `!stop`、无公告编辑事件**而未被触发，其修复无法由本轮日志验证
- 服务、Appium、adb 均健康，**未重启任何组件**

### 已检查的证据清单

1. `w1:pB` 面板尾部（05:15:00 的 `send_playing_message`）与当前日志尾行一致性
2. `pgrep`：`run.sh` / `uv run ushareiplay` / python 子进程 / `appium.sh` / `node appium`
3. `curl http://127.0.0.1:4723/status` → HTTP 200 + `ready:true` + build 2.13.1
4. `adb devices` → 物理机 + 模拟器均 `device`；`w1:p1` 会话请求 200
5. 进程启动时间（`ps -o lstart`）：run.sh 02:10:48、appium 12-11 01:06:09
6. 13 个服务日志 + 12 个 chat 日志的 `[E]/[W]/[C]` 逐文件计数与签名聚合、首末时间
7. `#575` 提交内容（`SEAT_CARD_TIMEOUT = 4.0`、`quiet=True`、新增分级 WARNING/ERROR）与部署源码行号
8. 远端 `git status --short`（` M appium.sh` 仍在）与 `git log -3`

### 残余风险

1. **样本偏小**：当前构建 3 小时内只有 4 次在座探测（凌晨房间无人换座），D1 的“0 失败”统计置信度有限，建议后续巡检在白天活跃时段复核失败率。
2. **D2/D3 未被触发**：暂停与公告编辑在当前窗口均未发生，修复是否生效需等下一次真实事件。
3. **D1 的归零早于 `#575`**：00:55 重启后失败率即为 0，不能排除设备/界面状态因素；若后续复发，需要按 run19 §5 的思路检查名片是否真的弹出。
4. **Appium 启动 banner 不在可读回滚内**：本轮以 `/status` + 进程 + 活会话判定健康；若后续 Appium 升级改变端口/基路径，需调整探测。
5. **歌单失败面仍在**：`get_playlist_info` / `_read_playlist_items` / `execute` 仍偶发（当前构建 1 条 drift），按 run19 契约不重开，但仍是用户可见的残留风险（`/info` 可能显示“播放模式: 未知”）。
