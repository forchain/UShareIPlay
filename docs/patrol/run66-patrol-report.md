# run66 巡检报告（24h 日志复核 + 增量/构建段复核 + 周期性 WARNING 判定 + D1–D3 / M1–M3 / W1–W4 / P2-A~F / O1–O6 复验 + issue 巡检 + 修复链判定）

- 主控 task：`task_b7494b1c8cd9`；dispatch：`ctx_db513450876c`；run id：`run_4b5ddb186f80`；轮次：run66（2026-12-21 00:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-21 00:09:24 CST`**（官方窗口终点）→ 复检健康快照 **`2026-12-21 00:26:47 CST`**（间隔 **17m23s = 1,043s** ≥10min）；详见 [run66-health-report.md](./run66-health-report.md)。
- 本轮窗口：
  - **段 A（24h 全窗口）**：`12-20 00:09:24 → 12-21 00:09:24 CST`（86,400s，按日志记录时间戳裁剪）。
  - **段 B（增量窗口）**：run65 末次只读快照 `12-20 22:19:13 CST` → 本轮首轮快照，即 `12-20 22:19:13 → 12-21 00:09:24 CST`（**6,611s = 1h50m11s**）。
  - **段 C（当前构建段）**：当前构建启动 `12-20 22:04:24 CST` → 本轮首轮快照，即 `12-20 22:04:24 → 12-21 00:09:24 CST`（**7,500s = 2h05m00s**；首日志 22:04:52）。运行构建 = **`894e6185d788f8c0967fbf1bd41abfb31e9ff707`（tag `v0.353.2`；`fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）`）**。**段 B 是段 C 的子集**；`C_not_B = 22:04:24 → 22:19:13`（15m - 1s = **889s**）。
  - **复检窗口（T1→T2）**：`00:09:24 → 00:26:47 CST`（1,043s）单列，不混入官方 A/B/C 统计，作为健康与观察证据。
- 构建分段与文件↔构建映射（按文件首末记录时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 核对）：
  - `UShareIPlay_2026-12-19_22-12-29.log`（#599）：末条 12-19 22:12:29，**不在 A 窗口内**。
  - `UShareIPlay_2026-12-20_01-39-00.log`（#600）：n=2,608，`12-19 22:13:34–12-20 01:39:00`；A 窗口内取 `00:09:24–01:39:00` **n=608**（首条 00:10:46）。
  - `UShareIPlay_2026-12-20_11-46-44.log`（#601）：n=3,535，`12-20 01:41:07–11:46:44`；**A 内全量 n=3,535**。
  - `UShareIPlay_2026-12-20_22-03-14.log`（v0.352.4 / #605）：n=3,062，`12-20 11:47:20–22:03:14`；**A 内全量 n=3,062**。
  - `UShareIPlay.log`（当前 894e6185 / v0.353.2）：`12-20 22:04:52–`；A 窗口内 `22:04:52–00:06:52` **n=931**（= C 931 = B 796 + C_not_B 135；分析时文件已增长到 1,012 行，按 `00:09:24` 裁剪）。
  - chat 分段：`chat_2026-12-20_01-39-47.log`（#600）、`chat_2026-12-20_11-46-37.log`（#601）、`chat_2026-12-20_22-03-04.log`（v0.352.4）、`chat.log`（894e6185）。chat A n=713、C n=52、B n=49、C_not_B n=3；C/B/C_not_B W/E/TB 全 0。
- events 文件↔构建映射（**仅 4 个相关 run 目录**，逐行流式）：
  - `artifacts/20261219-221321-d292ee55/events.jsonl`（#600；11,657 行 / 2,595,464 B）→ A 内取 `≥00:09:24` 部分。
  - `artifacts/20261220-014056-7a6c10db/events.jsonl`（#601；54,525 行 / 12,131,875 B）→ A 内全量。
  - `artifacts/20261220-114709-6ce7c764/events.jsonl`（v0.352.4；53,091 行 / 11,804,120 B）→ A 内全量。
  - `artifacts/20261220-220429-da1c68d2/events.jsonl`（894e6185；11,446 行 / 2,544,736 B）→ A / C / B / C_not_B。
- 基线核对：HEAD `894e6185`、tag `v0.353.2`、Appium PID `2880692/2880695`、SharePlay PID `3905043/3905078/3905081`（22:04:24–26 起）、adb 双设备、dirty ` M appium.sh` / `?? 200/260/300` 与 run65 一致；本地 HEAD `ef088d2` = `origin/main`。

---

## 0. 关键结论（本轮）

1. **当前构建 C/B 官方统计**：主日志 C **n=931，D=360 / I=512 / NONE=27 / C=19 / W=13 / E=0 / Traceback=0**；B **n=796，D=335 / I=408 / NONE=21 / C=19 / W=13 / E=0 / Traceback=0**；C_not_B **n=135，D=25 / I=104 / NONE=6 / W=0 / E=0 / TB=0**。events C **10,873 全 INFO**（B 10,085 全 INFO；C_not_B 788 全 INFO，non-INFO 全 0）。**无周期性/轮询驱动 W/E，无当前构建 Traceback**。
2. **段 A（24h）**：主日志 **n=8,136，D=3,352 / I=4,081 / NONE=474 / C=114 / W=108 / E=7 / Traceback=1**；events **125,798（INFO 125,782 / WARNING 8 / ERROR 8）**。A 的 WARNING/ERROR 与 1 条 Traceback 全部来自旧构建（#600/#601/c0b9bfb）；`driver.request_timeout` 4 条均为旧构建历史，`state.ready` >300s=4 均为历史/旧构建，当前构建 C/B 为 0。A 还有 3 次既有构建/部署切换（01:39、11:46、22:03；`logger 设置完成` A=6 = 3 启动×2），非计划停机。
3. **D1 `driver.request_timeout` 真机样本：未触发 / 未验证**。当前构建 894e6185 的 C/B `driver.request_timeout`=0，无 op/elapsed_s/目标方法样本；主日志 `wall-clock budget`=0、`bounded_connection`=0、`Failed to write observability event`=0。唯一当前构建恢复样本是 **22:14:08–22:14:34**（C_not_B；`driver.reinit.start`→`driver.reinit.ok` duration_ms=25940 →`recovery.reinitialized` **dispatch_s=0.0**、blocked_s=58.001≤90、elapsed_s=83.941、retry=true →`recovery.retry`；run65 收尾已记录；无 `driver.request_timeout` WARNING，非 Urllib3TimeoutError 路径）。`state.ready` 无暂停 gap C max **87s**、B max **80s**（>90=0、>300=0）；`driver.reinit.start/ok/error` C=1/1/0；`recovery.failed/retry_failed/no_retry`=0/0/0。**不得写「超时上界/watchdog 已验证」**。
4. **D2 巡检纪律**：本轮只读 4 个明确列出的 run 目录 events（140,719 行 / 29,076,195 B）+ 4 个主日志（10,152 行 / 912,201 B）+ 4 个 chat（1,447 行 / 113,599 B），全程逐行流式、内存有界，分析共 ~3.3s（main 0.16s / events 3.06s / ctx 0.05s）；未全量扫描 `artifacts/2026*` 内容（仅目录名 `ls`），未在远端恢复窗口跑重活。
5. **D3 部署后运行态连续性（B，22:19:13→00:09:24）**：主日志 W=13 / E=0 / TB=0、events 全 INFO、`status.json` 收敛（`InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `FM15321640`×2 + `timers_running: true`）、SharePlay/Appium/uiautomator2 PID 未变、`Application stopped`=0、`logger 设置完成`=2；B 内发生 1 次操作者 `!stop` 暂停 57s（23:21:25–23:22:22，`Timer manager paused/resumed`，不计停机；对应 59s `state.ready` gap）；其余 13 条 W 全为事件驱动簇，无新异常。
6. **重点异常（本轮判定 A 的唯一必修项）：P2-C 在 43s 内成串复发且公屏消息未发送**：22:53:41 与 22:54:24 两次 `[W] send_message:164 - cannot find input box entry after one retry, message not sent`，伴随 `input_box_entry ... not found within 10 seconds` W×4（22:53:30/41、22:54:13/24）与 events `message.dispatch.screen {"message_len": 57, "sent": false}`×2；消息长度 57 与 `Cannot seat Chainer: Seat 9 occupied by higher level user` 精确吻合。根因：`_handle_occupied_seat` 在 `async with avatar_card(...)` 打开 9 号资料卡期间调用 `_send_screen_message(...)`（`src/ushareiplay/modules/seat/use_cases.py:1295-1324` 的 1303 / 1316-1318 / 1323），`soul_handler.send_message` 找不到被资料卡遮挡的 `input_box_entry`，等待 2×10s 后返回 `message not sent`（`soul_handler.py:149-165`）。两次均由 Chainer（L9）返房触发、座位 9 为同等级 Outlier（L9）；两次各阻塞事件循环 ~45s（`state.ready` gap 45s/44s）。按 §2.1 O2 规则「成串 / 伴随用户可见未发送即升级」→ **升级进修复链**。
7. **Timer 运营态**：`timers_running: true`；`Timer manager started` C=1、`Timer manager stopped` C=0；`Triggering timer` C=5（23:00:11 keyword_23_1 / theme_sleep / timer_23；00:00:02 notice_0 / keyword_0），均准点（延迟 11s / 2s）；命令 keyword / theme / timer / notice 全部 `success:true`；00:00:03 `keyword_0` 派生 `/playlist 官方 纯音乐` 因歌曲保护被业务拒绝（`𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`，INFO；`Playback rejected by song protection`），非 Timer 延迟/失败。23:21:25–23:22:22 操作者 `!stop` 期间 Timer manager 暂停/恢复，不在整点。
8. **issue 巡检**：4 条只读查询全部 `[]`（open issue、ready-for-agent、open PR 全部为空）；**本轮纳入开发计划的 issue 清单为空**；未切 gh 账号、未做 issue 写操作。
9. **判定：A（进入修复链）**，唯一必修项 = **P2-C 成串未发送（22:53:41 / 22:54:24）**。其它 12 条 W、D 级项、`!stop` 暂停、业务拒绝、无 request_timeout 样本等均为观察项/未验证项。

---

## 1. 判定规则与口径（沿用 run64/run65 §1）

- **A 触发条件（任一）**：① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR；② Traceback 增长 / 当前构建新发 Traceback；③ 可复现功能缺陷或服务行为异常；④ 需要修的 open issue（含 ready-for-agent）；⑤ 服务进程健康但行为异常。**本轮重新判定，不沿用 run65 结论。**
- 签名归一化：数字替换为 `N`（如 `1.5` → `N.N`）；`Traceback` = 记录文本出现 `Traceback` 计 1（续行合并到上一时间戳）；事件级别按 `events.jsonl` 的 `level` 字段。
- 窗口边界：官方 A/B/C 统计终点固定为**首轮快照 00:09:24**；`00:09:24→00:26:47` 为复检窗口，单列不混入官方统计。
- 操作者行为：`/timer stop`、`/admin`、`/seat`、`/recommend`、`:play`、`:next`、`/gift`、`_console_input` 的 `!stop` 等为服务既有交互，非本轮巡检注入；因果标【已证实/推断】。
- 停机口径：相邻记录间隔 >300s 且含 `Application stopped` 与下一次 `logger 设置完成` 为停机；`!stop` 暂停不计停机；`driver reinit` 不计进程停机；构建/部署切换单列。`logger 设置完成` 每启动 2 行；>2 表示恢复/重启。
- 暂停口径：`toggle_paused` / `_console_input !stop` / `Timer manager paused/resumed`；C/B 本轮有 1 次 57s `!stop` 暂停（见 §2.4）。
- `LOCK_W_E`/`TB_IN_LOCK`：按时间顺序追踪 `[ui_lock] acquired/released`，W/E 或含 Traceback 记录落在持锁计数 >0 时计数；跨进程构建重启不沿用持锁状态（#601 在 11:46:44 切换时结束于 `end_held=1`，属进程重启边界，非泄漏）。

---

## 2. 窗口统计

### 2.1 段 A（24h：`12-20 00:09:24 → 12-21 00:09:24`，86,400s）

| 来源/构建 | n | D | I | NONE | C | W | E | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay_2026-12-20_01-39-00.log` (#600，A 内部分) | 608 | — | — | — | — | — | — | 0 | 12-20 00:10:46 | 12-20 01:39:00 |
| `UShareIPlay_2026-12-20_11-46-44.log` (#601，A 内全量) | 3,535 | — | — | — | — | — | — | 0 | 12-20 01:41:07 | 12-20 11:46:44 |
| `UShareIPlay_2026-12-20_22-03-14.log` (v0.352.4，A 内全量) | 3,062 | — | — | — | — | — | — | 0 | 12-20 11:47:20 | 12-20 22:03:14 |
| `UShareIPlay.log` (894e6185，A 内 = C) | 931 | 360 | 512 | 27 | 19 | 13 | 0 | 0 | 12-20 22:04:52 | 12-21 00:06:52 |
| **TOTAL（主日志 A，按时间裁剪）** | **8,136** | **3,352** | **4,081** | **474** | **114** | **108** | **7** | **1** | 12-20 00:10:46 | 12-21 00:06:52 |

- 说明：逐文件 D/I/NONE 明细仅当前文件在快照脚本里完整输出；A 合计按逐行统计（`/tmp/run66_an_main.out`）。A 的 1 条 Traceback 为旧构建 #601 `12-20 10:23:06 update_playback_info_cache`（见 §3.7）；当前构建 C/B=0。
- **A 段 W/E 签名聚合表**（归一化；按 A 计数降序；"C 计数"=当前构建 C 是否在出现，B 与 C 的 13 条 W 计数相同）：

| # | 级别 | 归一化签名（func - msg） | A 次数 | 时间点（前若干 / 分布） | **C 计数** | 归因/判定 |
|---:|---|---|---:|---|---:|---|
| 1 | W | `wait_for_element_clickable - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | 15 | 00:14:06, 10:35:16, 10:35:29, …, **22:52:02** | **1** | admin/资料卡关闭回退等待；事件驱动；自愈 |
| 2 | W | `wait_for_element_clickable - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within NN seconds` | 10 | 11:25:28, 13:15:18, 16:19:16, …, **22:53:30/41, 22:54:13/24** | **4** | 座位检查资料卡遮挡输入框（含 P2-C 事件）；事件驱动 |
| 3 | W | `react_to_page - Soul room page missing message_content anchor for NNs (anchors=['input_box_entry']); attempting recovery` | 9 | 10:23:57, 11:04:37, 11:05:07, …（全 #601） | **0** | 旧构建 #601 非就绪恢复循环；历史 |
| 4 | W | `_handle_occupied_seat - No occupant for seat N` | 7 | 00:13:57, 10:40:09, 13:13:52, 16:20:24, **22:51:53**, … | **1** | 用户进/返房座位检查瞬态；事件驱动 |
| 5 | W | `react_to_page - Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page` | 7 | 11:04:40…11:07:31（全 #601） | **0** | 旧构建历史，伴随 #3 |
| 6 | W | `react_to_page - No events triggered, pressed back to exit unknown page` | 7 | 11:14:42, 12:30:07, 15:51:05, 16:19:??, **23:21:03/08** | **2** | 未知页/handover 善后 press_back；事件驱动 |
| 7 | W | `handle - Failed to find greet button` | 5 | 00:15:10, 10:39:55, 16:20:25, **22:48:43, 22:54:26** | **2** | 用户进/返房 greet 瞬态；事件驱动 |
| 8 | W | `_handle_occupied_seat - No occupant for seat NN` | 5 | 10:34:49, 10:37:08, 11:14:13, 14:41:35, 15:50:36 | **0** | 旧构建历史（seat 10/11/etc） |
| 9 | W | `send_message - cannot find input box entry after one retry, message not sent` | 5 | 11:25:38, 13:15:28, 16:19:27, **22:53:41, 22:54:24** | **2** | **P2-C 新 marker**；本轮成串+未发送 → 必修（§6.2） |
| 10 | E | `_init_driver - 初始化 Appium Remote Driver 失败:` | 4 | 09:11:01, 09:12:04, 09:13:08, 10:23:06（全 #601） | **0** | 旧构建驱动故障历史（run63 必修） |
| 11 | W | `wait_for_element_clickable - Clickable element online_users_close:cn.soulapp.android:id/ivClose not found within N.N seconds` | 4 | 11:14:26, 11:14:34, 15:50:49, 15:50:57 | **0** | #601/v0.352.4 历史；事件驱动 |
| 12 | W | `wait_for_element_clickable - Clickable element close_button:cn.soulapp.android:id/ivClose not found within N.N seconds` | 4 | 11:14:28, 11:14:36, 15:50:52, 15:50:59 | **0** | 同上（#601 历史） |
| 13 | W | `_toggle - 未找到座位面板按钮，无法切到 '收起' 状态` | 3 | 00:58:12, 01:01:12, 01:05:42（全 #600） | **0** | #600 历史；当前构建改 DEBUG（C 0） |
| 14 | W | `_toggle - 未找到座位面板按钮，无法切到 '展开' 状态` | 3 | 11:14:40, 11:25:59, 15:51:02 | **0** | #601/v0.352.4 历史 |
| 15 | W | `sweep - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 2 | 01:08:01, 10:26:16 | **0** | 历史 chat_backfill；旧构建 |
| 16 | W | `click_element_at - Element went stale before click; skip this click attempt` | 2 | 10:27:25, **00:00:21** | **1** | **run59-P2-2 新样本**：stale 跳过并重试成功（§3.6 O5） |
| 17 | W | `send_message - Chat window was already open at start of send_message, closing it first` | 2 | 10:46:42, 11:50:17 | **0** | 业务分支告警；历史 |
| 18 | W | `close_profile_card - [online_drawer] 未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复` | 2 | 11:14:39, 15:51:02 | **0** | #600 P2-B 失败分支历史；当前构建 0（C `close_profile_card` 命中的是 I 行“资料卡已收起”） |
| 19 | E | `invite_user_to_seat - 邀请 星靥★ 入座 N 号座位失败: HTTPConnectionPool(host='NNN.NNN.N.NNN', port=NNNN): Read timed out. (read timeout=NN.N)` | 1 | 00:55:12 | **0** | #600 历史（W1 历史样本） |
| 20 | W | `_read_first_track - 读取歌单第一行失败: … StaleObjectException …` | 1 | 01:08:38 | **0** | #600 历史 |
| 21 | W | `_classify - Update title too frequently, hide edit title dialog` | 1 | 01:18:23 | **0** | #600 历史 |
| 22 | W | `_flush_row - Failed to update title: Update failed - still in cooldown period. Will retry in NN minute(s).` | 1 | 01:18:24 | **0** | #600 历史 |
| 23 | E | `update_playback_info_cache - Error updating playback info cache: Traceback (most recent call last):` | 1 | 10:23:06 | **0** | 旧构建 #601 Traceback（A 唯一 TB；run63 必修 M2） |
| 24 | W | `try_enter_existing_party - 派对关闭了` | 1 | 10:23:33 | **0** | #601 历史 |
| 25 | W | `ensure_synced_on_return - Room profile not grounded, will retry on next return: Room title element or text not found` | 1 | 10:23:39 | **0** | #601 历史 |
| 26 | W | `send_playing_message - Failed to get song info: 'NoneType' object does not support item assignment` | 1 | 10:25:47 | **0** | #601 历史（M2 修复前） |
| 27 | W | `_classify - Update topic too frequently, hide edit topic dialog` | 1 | 10:25:53 | **0** | #601 历史 |
| 28 | W | `wait_for_element_clickable - Clickable element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 10:25:56 | **0** | #601 历史 |
| 29 | W | `wait_for_element - Element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 10:25:57 | **0** | #601 历史 |
| 30 | W | `wait_for_element_clickable - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 10:25:59 | **0** | #601 历史 |
| 31 | W | `wait_for_element - Element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 10:26:00 | **0** | #601 历史 |
| 32 | W | `ensure_closed - close_drawer did not close room info window, falling back to press_back` | 1 | 10:26:00 | **0** | #601 历史 |
| 33 | W | `_flush_row - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | 1 | 10:26:01 | **0** | #601 历史 |
| 34 | W | `_apply_snapshot - Seat identity conflict: '𝐎𝐫𝐞𝐨.！🍪' read on seats [N, NN] in one observation; resolving to seat with stronger evidence` | 1 | 10:42:55 | **0** | #601 历史 |
| 35 | W | `_apply_snapshot - Seat N: clearing ghost duplicate of '𝐎𝐫𝐞𝐨.！🍪' (retained on seat NN)` | 1 | 10:42:55 | **0** | #601 历史 |
| 36 | W | `verify_focus_consistency - Rescan is not self-consistent: N seats occupied but focus count is N (occupied: [N, N, N, N, NN]); ledger reopened, will re-scan after NN.Ns` | 1 | 10:42:57 | **0** | #601 历史 |
| 37 | E | `avatar_card - Seat N: tapping the avatar did not open a seat card within N.Ns` | 1 | 12:30:01 | **0** | v0.352.4 孤立 E（O1，未复发） |

- 合计核对：A W/E = 108 W + 7 E = 115；表内 W 求和 108、E 求和 7；C W 计数 1+4+1+2+2+2+1 = 13 = C W 总数（E=0）。

- **A 段 events**（4 个 run 目录，按 ts 裁剪）：total **125,798**（INFO 125,782 / **WARNING 8 / ERROR 8**）；非 INFO 16 条全在旧构建：
  - WARNING 8 = `driver.request_timeout` 4（01:07:13 wait_for_element_clickable 90.091；09:08:29 get_page_source 90.09；10:17:03 get_current_song_info 105.859；20:18:16 get_page_source 127.316）+ `driver.reinit.start` attempt≥2 4（09:11:01 / 09:12:05 / 09:13:08 / 10:23:07）。
  - ERROR 8 = `driver.reinit.error` 4（09:11:01 / 09:12:04 / 09:13:08 / 10:23:06）+ `recovery.failed` 4（同 4 次）。
  - 事件计数：`driver.request_timeout` 4、`driver.reinit.start/ok/error` 9/5/4、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 5/4/5/0/0；`state.ready` 41,616、`state.snapshot` 41,778、`command.received/dispatch/result` 103/103/103、`message.dispatch.screen` 94（true 89 / false 5）、`queue.drain.start/end` 75/75、`app.start` 3、`automation fired` 1。
  - `state.ready` A：n=41,616，first 00:09:24，last 00:09:23，**max gap 888s**（00:53:17→01:08:05 #600 历史）、`>300=4`：888s、492s（10:14:54→10:23:06 #601）、447s（09:06:58→09:14:25 #601）、391s（20:16:08→20:22:39 c0b9bfb）；另有 **205s**（22:03:46→22:07:11，run65 部署重启边界）与 **108s**（11:46:42→11:48:30，v0.352.4 切换边界）；`>30=97`、`>90=18`。**全部历史/构建切换，C/B=0 个 >90s**。
  - `state.snapshot` A anchors：both 41,616；missing/failed 组合 `()` 42、`input_box` 3、`input_box_entry` only 117。
  - A 命令 103 条（85 ok / 18 fail）：fail 为历史业务拒绝/失败（`/seat` 无相邻空位、`座位面板展开失败`、`你已经是管理员了`、playlist 业务保护、历史 `Playback failed` 等）；screen false 5（11:25:38、13:15:28、16:19:27 + 本轮 22:53:41、22:54:24）。
  - A 恢复事件 36 条：历史 01:07:13→01:07:45 成功（attempt 1，32,501ms）；09:08:29→09:11:01/09:12:04/09:13:08 连续失败（attempt1 151,820ms→attempt2 62,187→attempt3 63,186）→ 09:14:12 ok（attempt4 64,238ms）；10:17:03→10:22:56 start→10:23:06 error（attempt1 10,224ms）→10:23:07 attempt2 →10:23:21 ok（13,913ms）；20:18:16→20:21:59 start→20:22:34 ok（attempt1 35,102ms，dispatch_s=222.278）；22:14:08→22:14:34 ok（attempt1 25,940ms，dispatch_s=0.0）。**仅 22:14 属当前构建**。

### 2.2 段 B / 段 C / C_not_B（官方，至 00:09:24）

| 范围/来源 | n | D | I | NONE | C | W | E | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **段 B** `UShareIPlay.log`（22:19:13→00:09:24） | **796** | 335 | 408 | 21 | 19 | **13** | **0** | **0** | 12-20 22:21:37 | 12-21 00:06:52 |
| **段 C** `UShareIPlay.log`（22:04:24→00:09:24） | **931** | 360 | 512 | 27 | 19 | **13** | **0** | **0** | 12-20 22:04:52 | 12-21 00:06:52 |
| **C_not_B**（22:04:24→22:19:13） | **135** | 25 | 104 | 6 | 0 | **0** | **0** | **0** | 12-20 22:04:52 | 12-20 22:18:11 |
| chat.log 段 B / C / C_not_B | 49 / 52 / 3 | — | — | — | — | 0 | 0 | 0 | — | — |

- **当前构建 C 段全部 13 条 W/E 明细（B 同 13 条；C_not_B 无 W/E）**：

| # | 时间（CST） | 级别 | 位置 | 摘要 | 归因/伴随 |
|---:|---|---|---|---|---|
| 1 | 12-20 22:48:43 | W | `handle:84` | Failed to find greet button | Souffle 进房→自动邀请→返房 greet 瞬态；22:48:45–51 chat_backfill 关窗自愈；无 TB |
| 2 | 22:51:53 | W | `_handle_occupied_seat:1288` | No occupant for seat 9 | Chainer（L9 预约）进房座位 9 检查瞬态；22:52:05 `/admin 1` success |
| 3 | 22:52:02 | W | `wait_for_element_clickable:114` | close_button_1:…iv_close not found within 1.5 seconds | `/admin 1` 确认/资料卡关闭回退；22:52:03 close_button 成功、22:52:05 资料卡收起 |
| 4 | 22:53:30 | W | `wait_for_element_clickable:114` | input_box_entry:…tvChat not found within 10 seconds | **P2-C 簇第 1 次**：`seat_check:9` 资料卡打开遮挡输入框（Chainer 22:52:59 返房） |
| 5 | 22:53:41 | W | `wait_for_element_clickable:114` | 同上（第 2 次等待） | 同上重试仍不可用 |
| 6 | 22:53:41 | W | `send_message:164` | cannot find input box entry after one retry, message not sent | **P2-C marker 第 1 次**；events screen `sent:false` len 57（`Cannot seat Chainer: Seat 9 occupied by higher level user`）；press_back + collapse + 22:53:42 释放锁 |
| 7 | 22:54:13 | W | `wait_for_element_clickable:114` | input_box_entry:…tvChat not found within 10 seconds | **P2-C 簇第 2 次**：Chainer 22:53:46 再次返房→`seat_check:9` 资料卡再次打开 |
| 8 | 22:54:24 | W | `wait_for_element_clickable:114` | 同上（第 2 次等待） | 同上重试仍不可用 |
| 9 | 22:54:24 | W | `send_message:164` | cannot find input box entry after one retry, message not sent | **P2-C marker 第 2 次**；events screen `sent:false` len 57；22:54:24 press_back、22:54:25 collapse、22:54:26 释放 `seat_check:9` |
| 10 | 22:54:26 | W | `handle:84` | Failed to find greet button | 同一返房流程 greet 瞬态；随后 22:54:36 新用户正常进入/自动邀请，自愈 |
| 11 | 23:21:03 | W | `react_to_page:658` | No events triggered, pressed back to exit unknown page | 未知页 press_back 第 1 次（事件驱动） |
| 12 | 23:21:08 | W | `react_to_page:658` | 同上（第 2 次） | 第 2 次；23:21:20–24 跳旧歌/播放消息；23:21:25 操作者 `!stop` 暂停（→23:22:22），23:22:23 `collapse_seats` 处理、chat_backfill 正常；自愈 |
| 13 | 12-21 00:00:21 | W | `click_element_at:151` | Element went stale before click; skip this click attempt | 00:00 整点 notice 编辑关闭公告按钮 stale（**run59-P2-2 样本**）；00:00:23 重试点击成功、00:00:30 `Notice set successfully`；无失败 |

- **段 C/B/C_not_B events**（`artifacts/20261220-220429-da1c68d2/events.jsonl`，按 ts 裁剪）：
  - **C**：total **10,873**，**全 INFO**（WARNING 0 / ERROR 0）；`app.start` 1、`driver.init.start/ok` 1/1、`state.ready` 3,589、`state.snapshot` 3,599、`command.received/dispatch/result` 12/12/12、`command.retry` 0、`queue.enqueue` 0、`queue.drain.start/end` 9/9、`message.dispatch.screen` 11（true 9 / false 2）、`message.dispatch.suppressed` 24、`automation.post_party_create.signal` 3,589 / `fired` 0、`driver.request_timeout` 0、`driver.reinit.start/ok/error` 1/1/0、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 1/0/1/0/0。
  - **B**（22:19:13 起）：total **10,085**，**全 INFO**；`state.ready` 3,331、`state.snapshot` 3,341、`command.*` 11/11/11、`queue.drain` 8/8、`message.dispatch.screen` 11（true 9 / false 2）、`suppressed` 22、`signal` 3,331、`fired` 0；**无任何 driver/recovery 事件**（22:14 恢复在 B 之前）。
  - **C_not_B**（22:04:24–22:19:13）：total **788**，**全 INFO**；`app.start` 1、`driver.init.*` 1/1、`driver.reinit.start/ok/error` 1/1/0、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 1/0/1/0/0、`state.ready` 258（last 22:19:11）、`state.snapshot` 258（全双锚点）、`command.*` 1/1/1（22:07:35 `/seat 3` 业务拒绝）、`queue.drain` 1/1、`message.dispatch.screen` 0。
  - **C 命令结果 12 = 10 success + 2 fail**：`22:07:35 /seat 3`（C_not_B，`User Macaron has no empty adjacent seat` 业务拒绝）；`00:00:03 /playlist 官方 纯音乐`（Timer，`Failed to play playlist, because 𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待` 歌曲保护业务拒绝）。B 的 11 条 = 10 success + 1 fail（仅 00:00 playlist）。命令明细见 `/tmp/run66_detail.out`。
  - **screen sent:false（C=2）**：22:53:41、22:54:24，均 `{"message_len": 57, "sent": false}`，与 P2-C marker 同一时刻；snap2 时 total=12（true 10 / false 2，新增 00:00:33 `sent:true` len 42）。
  - **C 关键启动**：22:04:29 `app.start`/`driver.init.start`，22:04:49 `driver.init.ok`，22:04:52 `logger 设置完成`×2、`Loaded 33 timers`×2、`Timer manager started`，首条 `state.ready` 22:07:11（22:07:05 有一条 `room_name_in_dialog ... not found within 2 seconds` D 级瞬态）。**C 无 restart**（`logger 设置完成` 恒 2）。
  - **C `state.ready` 分布**：n=3,589，first 22:07:11，last 00:09:23，max gap **87s**（22:13:09→22:14:36，与 22:14 恢复同窗），`>30=12`、`>90=0`、`>300=0`。>30s gaps：87s（22:14 reinit）、80s（22:47:23→22:48:43 Souffle 进房+自动邀请+greet）、59s（23:21:24→23:22:23 `!stop` 暂停）、51s（23:00:11→23:01:02 Timer 工作）、45s（22:52:57→22:53:42 P2-C #1）、45s（22:45:14→22:45:59 叶子进房/座位检查/chat_backfill）、44s（22:53:42→22:54:26 P2-C #2）、44s（22:45:59→22:46:43 叶子返房/自动邀请）、43s（23:43:34→23:44:17）、42s（23:04:11→23:04:53）、40s（23:26:37→23:27:17）、31s（00:00:02→00:00:33 notice 编辑）。**P2-C 两次各造成 ~45s/44s 事件循环空窗**（可归因于 2×10s 阻塞等待）。
  - **C `state.snapshot` 锚点**：双锚点 3,589；仅 `input_box_entry` 4；空 6（短瞬态；无持续非就绪；B 同 3,331 / 4 / 6）。
  - **B `state.ready`**：n=3,331，first 22:19:13，last 00:09:23，max gap 80s（22:47:23→22:48:43），>30=11、>90=0、>300=0。
  - **C_not_B `state.ready`**：n=258，first 22:07:11，last 22:19:11，max gap 87s（22:13:09→22:14:36），>30=1、>90=0、>300=0。

### 2.3 周期性 WARNING 判定（重点）

- **官方当前构建 C/B：无任何固定间隔/轮询驱动的 WARNING/ERROR【已证实】**。
  - C/B 的 13 条 W 全部落在 **3 个事件驱动簇**：
    1. 22:48:43–22:54:26（10 条 W）：`greet` (22:48:43)、`No occupant seat 9` (22:51:53)、`close_button_1` (22:52:02)、`input_box_entry` ×4 + P2-C marker ×2 (22:53:30/41/41、22:54:13/24/24)、`greet` (22:54:26)。由 Souffle 进房/自动邀请/greet、Chainer 进房与两次返房（22:52:59、22:53:46）、`/admin 1`、`seat_check:9` 资料卡触发；簇内秒级，事件驱动。
    2. 23:21:03、23:21:08（2 条 W）：`react_to_page` 未知页 press_back ×2，随后跳旧歌/播放消息、操作者 `!stop` 暂停（23:21:25–23:22:22）、23:22:23 `collapse_seats` 收尾；事件驱动。
    3. 00:00:21（1 条 W）：`click_element_at` stale skip，仅在 00:00 整点 Timer notice 编辑关闭公告按钮时出现 1 次，00:00:23 重试点击成功、00:00:30 notice 成功；事件驱动、自愈。
  - 簇起点间隔：22:48:43 → 23:21:03（32m20s）→ 00:00:21（39m18s），无固定周期/无轮询对齐；events C/B **non-INFO=0**（全 INFO）。
  - 跨事件重复签名（`greet`、`No occupant`、`input_box_entry`、`react_to_page`）时间点对应具体用户/命令事件，不是固定间隔。
- **A（24h）W/E 判定**：A 的 115 条 W/E = C 13 条 + 历史 #600/#601/v0.352.4 的 102 条；历史签名均为事件驱动/旧构建故障/暂停/业务告警。唯一成串等间隔是旧构建 #601 11:04:37–11:07:57 的 `react_to_page` 非就绪恢复循环（事件驱动，11:07:57 恢复后停止；当前构建 0）。**无周期性/轮询驱动 W/E【已证实】**。
- **复检窗口（00:09:24→00:26:47）**：主日志 W 仍 13 条（无新增 W/E）；events 仍全 INFO（10,873→12,266）；新增 `Online users count mismatch` D 级 1 次（2→3）；新增 `state.ready` >30s gap 50s（00:16:18→00:17:08）与 60s（00:25:12→00:26:12），均 <90s。
- **判定：A 条件①（官方窗口内周期性/轮询驱动 W/E）不成立。**

### 2.4 停机、暂停、可用性与 `state.ready`

- **非计划停机**：C/B 无（`Application stopped`=0；SharePlay PIDs 3905043/3905078/3905081 自 22:04:24–26 未变；`logger 设置完成`=2；Appium PIDs 未变）。C 段可用性 7,500s 内 100.00%；扩展至快照 2（8,543s）仍 100.00%。A 的 3 次构建/部署切换（01:39 #600→#601、11:46 #601→v0.352.4、22:03 v0.352.4→894e6185）为单列构建切换（`logger 设置完成` A=6 = 3 启动×2），非计划停机。
- **暂停**：C/B `toggle_paused`=2（C 级，23:21:25 `paused: True`、23:22:22 `paused: False`，`_console_input:173 - !stop`；`Timer manager paused`/`resumed` 同刻）；暂停时长 57s；`paused by !stop` 子串 0（新路径未打印 `_process_events_once` 行）；按口径 **`!stop` 暂停不计停机**。对应 `state.ready` gap 59s（23:21:24→23:22:23），非故障。A 内 `toggle_paused`=2、`_console_input`=3（另 1 条 12:05:24 `宝宝 好听不` 为操作者控制台聊天输入，v0.352.4 历史）。
- **Timer**：`Timer manager started` C=1（22:04:52）、`stopped` C=0；A `stopped`=1（v0.352.4 13:41:54 `/timer stop` 历史，run65 已知）；`Loaded 33 timers` C=2（启动加载 + startup 各 1 行，非重启）；A=6（3 启动×2）。`timers_running: true`（两次快照）；23:00:11（3 个）与 00:00:02（2 个）整点准点触发（延迟 11s / 2s），命令见 §0 第 7 条。
- **`state.ready` 汇总**：

| 范围 | n | first | last | max gap | >30s | >90s | >300s |
|---|---:|---|---|---:|---:|---:|---:|
| A（24h） | 41,616 | 12-20 00:09:24 | 12-21 00:09:23 | **888s**（#600 历史） | 97 | 18 | **4**（全历史/旧构建） |
| C（22:04:24→00:09:24） | 3,589 | 22:07:11 | 00:09:23 | **87s**（22:13:09→22:14:36） | 12 | **0** | **0** |
| B（22:19:13→00:09:24） | 3,331 | 22:19:13 | 00:09:23 | **80s**（22:47:23→22:48:43） | 11 | **0** | **0** |
| C_not_B（22:04:24→22:19:13） | 258 | 22:07:11 | 22:19:11 | **87s** | 1 | 0 | 0 |
| 复检窗口累计至快照 2（00:26:12） | 4,052 | 22:07:11 | 00:26:12 | **87s** | 15 | **0** | **0** |

- C/B 的 >90s gap = 0；>30s 中除 87s（22:14 恢复）、80s（Souffle 进房工作窗）、59s（`!stop` 暂停）外，其余多为用户进出/座位检查/命令工作窗（43–51s），其中 45s/44s 两次为 P2-C 阻塞。

### 2.5 新签名扫描（B/C + 复检窗口）

| 时间 / 签名 | 级别 | 归因 / 定性 |
|---|---|---|
| `driver.request_timeout`（events） | — | **C/B=0**；A 4 条均旧构建历史（见 §2.1） |
| `driver.reinit.start/ok`、`recovery.reinitialized/retry`（22:14:08–34，C_not_B） | INFO | 当前构建唯一恢复样本；dispatch_s=0.0、blocked_s=58.001、elapsed_s=83.941；无 error/failed/retry_failed（run65 收尾已记录） |
| 22:48:43–22:54:26 W 簇（见 §2.2 第 1–10 行） | W ×10 | 事件驱动（Souffle/Chainer/`/admin`/`seat_check:9`）；其中 P2-C ×2 成串未发送 → **必修**；其余自愈 |
| 23:21:03/08 `react_to_page` W ×2 | W ×2 | 未知页 press_back；随后操作者 `!stop` 暂停 57s、`collapse_seats` 恢复；自愈 |
| 00:00:21 `click_element_at` stale skip | W ×1 | run59-P2-2 新样本；00:00:23 重试成功，自愈 |
| `message.dispatch.screen sent:false` ×2（22:53:41、22:54:24） | INFO | P2-C 同事件；见 §6.2 |
| `Online users count mismatch`（D，C=2：23:43:29、23:44:58；快照 2 增至 3） | D | 正常重试；D 级观察 |
| `room_name_in_dialog`（D，C=3：22:07:05 not found 2s；23:00:19、23:10:27 found；B=2） | D | 正常瞬态；D 级观察 |
| `_toggle_on_card`（I ×2，22:52:00/01） | I | `/admin 1` 成功路径；非 W；`_toggle` W C=0 |
| `Failed to write observability event` / `wall-clock budget` / `bounded_connection` / `observability-writer` | — | 全 0（无触发样本）；代码已核对，无新事件名/新常规日志（见健康报告 §2.4） |

- **无当前构建全新（A 内未出现过）的归一化 W/E 签名**；C/B 的 7 个 W 签名均在 A 历史出现。无未知 event 前缀（`unknown=[]`）。

### 2.6 chat 日志复核

- 段 A chat n=713（W0/E0/TB0）；段 C n=52、B n=49、C_not_B n=3（W/E/TB 全 0）。C/B 内 `礼物|Gift|谢谢` 命中 0 行；无礼物致谢/回声重复样本；C/B 无机器人自身回声重复证据（未做全量重复对分析；报告按计数与抽样）。chat 增长正常（快照 1 91 行 → 快照 2 114 行）。

---

## 3. 分项分析

### 3.0 D1–D3 遗留项（run65 DEFER / 连续性）

| 编号 | 本轮要验证的可观测点 | 官方 C/B 结果 | C_not_B / A | 结论（标注） |
|---|---|---|---|---|
| **D1** `AC-LIVE`：894e6185 上首个真实 `driver.request_timeout` 样本 | 是否出现真实 `driver.request_timeout`（op/elapsed_s/目标方法）；`recovery.reinitialized.dispatch_s` 是否仍 ≈0；`state.ready` 无暂停 gap <300s；`driver.reinit.*`/`recovery.failed`/`retry_failed` 计数 | **`driver.request_timeout`=0**；`driver.reinit.start/ok/error`=1/1/0（仅 22:14，在 C_not_B）；`recovery.reinitialized/failed/retry/retry_failed/no_retry`=1/0/1/0/0；`state.ready` C max 87s / B max 80s，>300=0；`wall-clock budget`=0、`bounded_connection`=0 | 22:14:08–22:14:34：`driver.reinit.start` → `ok` duration_ms=25940 → `recovery.reinitialized` **dispatch_s=0.0**、blocked_s=58.001、elapsed_s=83.941、retry=true → `recovery.retry`；主日志 `_on_driver_reinit`=1；`初始化 Appium Remote Driver 失败`=0 | **`driver.request_timeout` 未触发/未验证（禁止写已验证）**；唯一当前构建恢复样本 dispatch_s=0.0（已证实有界，run65 收尾已记录）；watchdog/超时上界未验证；`state.ready` 无暂停 gap <300s【已证实】；reinit 1 次成功、无 failed/retry_failed【已证实】 |
| **D2** `AC-CONTENTION`：巡检自身争用 | §3 硬纪律；扫描目录、内存口径 | 见健康报告 §4：仅 4 个 run 目录（列出）+ 4 主日志 + 4 chat；events 140,719 行/29,076,195 B；主日志 10,152 行/912,201 B；chat 1,447 行/113,599 B；合计 30,101,995 B；流式逐行、内存有界；耗时 0.16s/3.06s/0.05s；无全量 `glob artifacts/2026*` 内容读取 | — | **已证实按纪律执行**；本轮未发现争用迹象（分析时窗无远端恢复/停滞） |
| **D3** `AC-PROD`：部署后运行态连续性（22:19:13→00:09:24） | 主日志 W/E/TB、events 非 INFO、`status.json` 收敛、PID 未重启、有无 `Application stopped` | B：主日志 W=13 / E=0 / TB=0；events 10,085 全 INFO；`status.json`（00:09:23）`InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `FM15321640`×2 + `timers_running: true`；SharePlay/Appium/uiautomator2 PID 未变；`Application stopped`=0；`logger 设置完成`=2；仅 1 次 57s 操作者 `!stop` 暂停 | 快照 2（00:26:12）同状态；B 新增 W/E=0 | **已证实**：部署后运行态连续健康（除 P2-C W 簇外无新异常，见 §6.2） |

### 3.1 M1（#602，驱动恢复链有界化）

- 官方 C/B：`driver.request_timeout`=0、`driver.reinit.*`=1/1/0（22:14，C_not_B）、`recovery.*`=1/0/1/0/0；主日志 `_on_driver_reinit`=1、`初始化 Appium Remote Driver 失败`=0；`state.ready` C/B >300=0（C max 87s，B max 80s）。
- 当前构建真实样本（22:14）：reinit duration_ms=25940（attempt 1 成功）、`blocked_s=58.001 ≤ http_timeout 90`、`dispatch_s=0.0`（有界）、`elapsed_s=83.941`、`retry=true`、无 `recovery.failed`/`retry_failed`；对应 `state.ready` gap 87s（<300s）；uiautomator2 PID 由 3905153→3907489（22:14:27，会话重建）。
- 结论：**dispatch_s 有界 / 恢复成功 / 无失败重试 / gap<300s 已实证**；**`driver.request_timeout`（Urllib3TimeoutError）路径与 BoundedAppiumConnection watchdog 超时上界无真机样本 → 未触发/未验证**。不写「M1 已完成真机验证」。

### 3.2 M2（#603，`update_playback_info_cache` None 保护）

- 官方 C/B：`NoneType`=0、`does not support item assignment`=0、`Error updating playback info cache`=0、`Failed to get song info`=0、`Failed to get playback info`=0；Traceback=0。A=2/2/1/1/0 均 #601 10:23:06/10:25:47 历史。
- 结论：**未复发（当前构建签名全 0）；无触发样本 → 未验证**。

### 3.3 M3（#604，`diagnose_connection_error` 区分 W3C）

- 官方 C/B：`无法连接到 Appium 服务器`=0、`Appium 会话诊断`=0、`设备/ADB 链路`=0、`初始化 Appium Remote Driver 失败`=0；A=4（`无法连接到 Appium 服务器`）均 #601 09:11–10:23 历史。22:14 reinit 成功，无会话创建失败样本。
- 结论：**未复现 / 未验证（无会话创建失败样本）**。

### 3.4 W1–W4

| 编号 | 触发条件 | 官方 C/B | A / 复检 | 本轮结论 |
|---|---|---|---|---|
| **W1** | `invite_user_to_seat` HTTP 90s Read timeout | C/B `HTTPConnectionPool`=0、`Read timed out`=0 | A=2 均历史（含 00:55:12 #600 E） | **未复现** |
| **W2** | `driver.request_timeout` WARNING（op=read，elapsed≈90s） | **C/B=0** | A=4（events：01:07:13 wait_for_element_clickable 90.091；09:08:29 get_page_source 90.09；10:17:03 get_current_song_info 105.859；20:18:16 get_page_source 127.316），均旧构建；非周期 | **本轮未命中；无周期性** |
| **W3** | 整点 Timer 延迟 >2 分钟 | `Triggering timer`=5：23:00:11（keyword_23_1/theme_sleep/timer_23，延迟 11s）、00:00:02（notice_0/keyword_0，延迟 2s）；命令 keyword/theme/timer/notice 全部 success；00:00:03 playlist 业务保护拒绝（INFO） | `timers_running: true`；操作者 13:41:54 `/timer stop` 为上一构建历史；23:21:25–23:22:22 `!stop` 暂停 57s（不在整点） | **已核验（准点触发；命令成功；playlist 为业务拒绝）；无延迟 >2 分钟** |
| **W4** | 无暂停 `state.ready` gap >300s | C max 87s、B max 80s；>90=0、>300=0 | A >300=4 均历史（888s/492s/447s/391s）；C/B 的 59s gap 属 `!stop` 暂停 | **未命中（无暂停 gap <300s【已证实】）** |

### 3.5 六项 P2（run61 #601 修复）复验

| 项 | 新 marker（当前构建 C） | 旧签名（当前构建 C） | 本轮结论 |
|---|---|---|---|
| **P2-A** 暂停/swipe 降级 | `Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0；`!stop` 暂停 23:21:25–23:22:22（57s）未触发扫描中止 | `Error performing swipe`=0、`_perform_swipe`=0（A 也无，22:40:33 #600 在 A 窗口外） | **暂停发生且正常恢复；swipe 降级 marker 未复现/未验证**；`runtime is paused by !stop` 无 `_process_events_once` 行（本路径未刷） |
| **P2-B** 邀请 stale 重试 | `点击邀请按钮失败，重新定位后重试一次`=0、`重试点击邀请按钮失败`=0；`StaleObjectException`=0 | `未找到座位面板按钮` C=0（A W=6：`_toggle 收起` 3 + `展开` 3 历史）；`_toggle` 命中 2 条为 I 级 `_toggle_on_card`（22:52:00/01） | **retry 路径未验证（无 stale 样本）；`_toggle` W=0【已证实】** |
| **P2-C** 输入框入口重试 | **`cannot find input box entry after one retry, message not sent`=2（22:53:41、22:54:24，W）**；`runtime paused, message not sent`=0 | 旧 E `cannot find input box entry, might be in loading`=0；`input_box_entry…not found within 10 seconds`=4（22:53:30/41、22:54:13/24）；`message.dispatch.screen sent:false`=2（均 len 57） | **已复现且成串（2 次 / 43s）+ 公屏消息未发送 → 升级为必修项（§6.2）**；自愈、锁释放 |
| **P2-D** resume 重连重试 | `runtime paused, message not sent`=0；`Failed to switch to Soul app`=0；C/B `recovery.retry`=0（22:14 的 `recovery.retry` 在 C_not_B，属 get_page_source 恢复） | 无 `switch_to_app` 失败样本；`!stop` 暂停/恢复（23:21:25→23:22:22）正常，无 resume 重试 | **未复现 / 未验证（无 resume 重试样本）**；`!stop`/resume 本身正常 |
| **P2-E** QQ 音乐搜索入口回退 | `Opened QQ Music search page via search box`=0、`Search entry not found on QQ Music home page`=0 | `Element search_entry`=0、`Failed to query music in playlist`=0；`Playback started` C=2（Timer 23:01:00、Oreo 23:04:51）、`Playback rejected`=1（00:00 业务保护）、`Playback failed`=0 | **未复现（首试成功）/ 未验证回退分支** |
| **P2-F** 补漏锚点归一 | `补漏锚点未找到，保留已派发账本`=0（A=1 #601 10:26:19 历史） | `达到最大滑动次数`=0（A=2 #600 01:08:01、#601 10:26:16 历史）；`chat_backfill` C 8/8、B 8/8、A 113/113（平衡） | **未复现 / 未验证（无锚点丢失样本）** |

### 3.6 O1–O6 遗留观察项

| 编号 | 本轮结果 | 结论 |
|---|---|---|
| **O1** `avatar_card:670` E 是否复发/周期化 | C/B=0；A=1（12:30:01，v0.352.4，与 run64/65 同一事件）；12:30 后至 00:09 无新增；无持续非就绪/座位识别异常；无 TB | **未再复发；观察项维持（不升级）** |
| **O2** P2-C 新 marker 频率 | C=2（22:53:41、22:54:24，**43s 内成串**）；`message.dispatch.screen sent:false` C=2（同两点，len 57，消息内容 `Cannot seat Chainer: Seat 9 occupied by higher level user`）；`input_box_entry not found within 10s` C=4；伴随 `state.ready` 45s/44s 空窗；随后 press_back/collapse/释放 `seat_check:9` 自愈；无旧 E、无 TB、`runtime paused`=0 | **成串 + 公屏消息未发送 → 按规则升级为必修项（§6.2）** |
| **O3** Timer 运营态 | `timers_running: true`；`Timer manager started` C=1 / stopped=0；`Triggering timer` C=5：23:00:11 ×3（延迟 11s）、00:00:02 ×2（延迟 2s）；keyword/theme/timer/notice 命令 success；00:00:03 playlist 业务保护拒绝；23:21:25–23:22:22 `!stop` 期间 Timer manager paused/resumed（不在整点） | **正常；整点触发准点（W3 已核验）；playlist 业务拒绝为 INFO** |
| **O4** run59-P2-1 礼物同款跨批去重 | C `Gift received from user`=0、`Enqueued thank-you`=0、`Own message skipped` 8（均为普通/回复消息）、chat 含礼物/谢谢 0 行；A 历史 3 条（v0.352.4 等旧构建） | **当前构建无新 gift 样本；跨批去重仍未验证**（单次致谢沿 run65 通过） |
| **O5** 其它验证项 | ① run59-P2-2 stale click skip：**新样本 00:00:21 W `Element went stale before click; skip this click attempt`** → 00:00:23 重试点击成功、00:00:30 `Notice set successfully`（自愈）；② `#600 P2-B /admin` 失败分支：当前构建无样本（A 历史 11:14:39/15:51:02 `你已经是管理员了`；C 22:52:05 `/admin 1` Chainer success）；③ `#598` 10 分钟退避多轮：C reinit 仅 attempt 1（22:14 success），无多轮/retry_failed → 无样本；④ run54 #1 `AlreadyRoomAdmin`：当前构建无 `你已经是管理员了` 样本（A 2 历史）→ 未复现/未验证；⑤ `#596` markers（9 个 + 事件前缀）当前主日志/events 全 0 → 未验证；⑥ 脚本化真机 E2E（#589/#592/#593/#587）未做 | **run59-P2-2 拿到有效新样本；其余无样本/未验证** |
| **O6** D 级与常规核对 | `play_mode_key drift` C/A=0；`Online users count mismatch` C=2（23:43:29、23:44:58，D；快照 2 增至 3），B=2，A=9（历史）；`room_name_in_dialog` C=3（22:07:05 not found 2s [C_not_B]；23:00:19、23:10:27 found，D），B=2；`ui_lock` C 46/46、B 43/43、end_held=0、over/under=0；`chat_backfill` C 8/8、B 8/8；`LOCK_WE` C 8、`LOCK_C` C 11、`TB_IN_LOCK`=0；A acq 427/rel 426（#601 11:46:44 进程重启边界 end_held=1，非泄漏；逐文件 over/under=0）；`_toggle` W C=0（2 条为 I 级 `_toggle_on_card`）；`Application stopped`=0；`logger 设置完成` C=2；`Traceback` C/B=0；`:next` 正向样本 C/B=0（A：11:50:38 v0.352.4 `next success`；13:14:31 skip success）；`:play` C/B=0（A：11:49:09、16:35:07 success）；`Playback started` C=2、`Playback rejected` C=1（00:00 业务保护）、`Playback failed` 0；`send_playing_message` C 49→56；gift 见 O4 | **D 级/无回归；锁平衡；`:next`/`:play` 本轮 B/C 无新样本（A 历史正向保留）；gift 跨批未验证** |

### 3.7 Traceback 明细

- A=1：`12-20 10:23:06` #601 `modules/playback/broadcaster.py:60 update_playback_info_cache`（`TypeError: 'NoneType' object does not support item assignment`），旧构建历史（run63 M2 修复前；12-19 22:40:33 `_perform_swipe` #600 Traceback 在本轮 A 起点 00:09:24 之前，不计入 A）。
- B/C/C_not_B/复检 = **0**；当前构建无新发 Traceback。`StaleObjectException` 历史记录未计入 Traceback（C/B 0）。

### 3.8 新签名/新 marker 扫描

- 当前构建 C/B 无全新归一化 W/E 签名（均见于 A 历史或上一轮已知）；无未知 event 前缀。
- 新 marker（run65 修复引入）：`bounded_connection.*` 实际无日志/事件（仅在超时异常文案 `Read timed out. (wall-clock budget=…)`，经既有 `driver.request_timeout` 事件暴露）；`observability.*` 实际仅异常日志 `Failed to write observability event` 与线程名 `observability-writer-{run_id}`；实测 C/B 均为 0，无触发样本。
- 本轮新出现（当前构建样本）的已知 marker：`click_element_at - Element went stale before click; skip this click attempt`（00:00:21，run59-P2-2 新样本）；`message.dispatch.screen sent:false` ×2（P2-C）；`Online users count mismatch` ×2（D）；`room_name_in_dialog` ×3（D）。

---

## 4. issue 巡检结果（只读）

```text
# 2026-12-21 00:10–00:11 CST 本地只读（默认 active 账号 OutlierChainer；forchain 已登录但非 active；未切账号）
$ gh auth status → github.com；✓ Logged in to github.com account OutlierChainer (keyring)；Active account: true
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 --json number,title,url,assignees,labels → []
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,url,assignees,labels → []
$ gh pr list --repo forchain/UShareIPlay --state open --json number,title,url,author,headRefName → []
$ gh issue list --repo forchain/UShareIPlay --label ready-for-agent --state open --limit 50 --json number,title,url,assignees,labels → []
```

- **本轮纳入开发计划的 issue 清单：空**（分配给 forchain 且带 ready-for-agent 的 open issue = 0；open issue 总数 0；无 `ready-for-agent`；open PR 0）。本轮未切 gh 账号、未改/关/建 issue。
- run65 PR #606 已 MERGED（894e6185）；当前 open PR 0（已核对）。

---

## 5. 遗留项逐条结论（run65 §2.1 对照）

| 编号 | 本轮要验证的可观测点 | 官方 C/B 结果 | 本轮结论（标注） |
|---|---|---|---|
| **D1** | 首个真实 `driver.request_timeout`；dispatch_s≈0；gap<300s；reinit/recovery 计数 | request_timeout=0；reinit 1/1/0；recovery 1/0/1/0/0；gap max 87s/80s | **request_timeout 未触发/未验证**；dispatch_s=0.0（唯一 22:14 样本）【已证实】；gap<300s【已证实】；watchdog/超时上界未验证 |
| **D2** | 巡检争用纪律 | 4 run 目录+4 主日志+4 chat，流式 30.1 MB，~3.3s，无全量 glob | **已证实按纪律执行** |
| **D3** | 22:19:13→00:09:24 运行态连续性 | B W13/E0/TB0；events 全 INFO；status 收敛；PID 未重启；`Application stopped`=0 | **已证实健康连续** |
| **M1** #602 | timeout/reinit/recovery；state.ready >300s | request_timeout 0；reinit 1/1/0；recovery 1/0/1/0/0；gap 无 >90s | **部分证实（dispatch_s=0.0、无失败重试、gap<300s）；request_timeout/超时上界未触发/未验证** |
| **M2** #603 | NoneType/item assignment/缓存错误/歌曲告警 | 全 0；TB 0 | **未复发 / 未验证（无触发样本）** |
| **M3** #604 | 诊断文案/初始化失败 | 全 0（A=4 历史） | **未复现 / 未验证** |
| **W1** | HTTPConnectionPool / Read timed out | 0 | **未复现** |
| **W2** | `driver.request_timeout` WARNING 计数/分布 | 0（A=4 旧构建历史；非周期） | **本轮未命中** |
| **W3** | 整点 Timer 延迟 >2 分钟 | 23:00:11（3）/00:00:02（2）准点；命令 success（playlist 业务拒绝） | **已核验（无延迟 >2 分钟）** |
| **W4** | 无暂停 `state.ready` gap >300s | max 87s/80s；>90=0、>300=0 | **未命中（无暂停 gap <300s）** |
| **P2-A** | swipe 降级/暂停 marker | 新 marker 0；`!stop` 暂停发生但未触扫描中止 | **未复现 / 未验证** |
| **P2-B** | 邀请 stale 重试 | retry marker 0；`_toggle` W 0；`_toggle_on_card` I×2 | **retry 未验证；`_toggle` W 0** |
| **P2-C** | 输入框入口重试 marker 频率 | **2（22:53:41、22:54:24，43s 成串）+ sent:false 2（len 57）** | **已复现且成串未发送 → 必修（§6.2）** |
| **P2-D** | resume 重连重试 | `Failed to switch to Soul app`=0；无 resume `recovery.retry` | **未复现 / 未验证** |
| **P2-E** | QQ 音乐 search_entry 回退 | 0；Playback started C=2、rejected=1、failed=0 | **未复现（首试成功）/ 未验证回退** |
| **P2-F** | 补漏锚点归一 | 0；chat_backfill C 8/8、B 8/8 | **未复现 / 未验证** |
| **O1** avatar_card E | 复发/周期化 | C=0；A=1（12:30:01 历史） | **未再复发；观察** |
| **O2** P2-C 频率 | marker 与 sent:false | 2 次成串（43s）、sent:false 2 | **升级为必修** |
| **O3** Timer 运营态 | timers_running / 整点 | true；5 次触发，命令成功（playlist 业务拒绝） | **正常/已核验** |
| **O4** 礼物跨批去重 | 单次/跨批 | C/B gift 0；chat gift 0 | **未验证（无新样本）** |
| **O5** 其它验证项 | 见 §3.6 | run59-P2-2 新样本（00:00:21 自愈）；其余 0 | **部分获样本；其余未验证** |
| **O6** D 级与常规 | 见 §3.6 | Online mismatch C2（D、snap2 3）；room_name C3（D）；锁平衡；`_toggle` W0；`:next` B/C 无样本；gift；TB0 | **保持 D 级/无回归** |

---

## 6. 问题分级与必修项清单

### 6.1 分级

- **P0**：无（进程全程存活，无 `Application stopped`，无重启）。
- **P1**：无（22:14 恢复自愈、23:21 操作者暂停、00:00 业务拒绝均为自愈/正常分支）。
- **必修（进入修复链）**：**1 项** —— P2-C 成串复发 + 公屏消息未发送（22:53:41、22:54:24）。
- **观察项（不升级）**：
  1. 22:48:43–22:54:26 簇内除 P2-C 外的 8 条 W（greet×2、No occupant seat 9、close_button_1、input_box_entry 重试等待×4 已并入 P2-C 归因）：事件驱动、自愈、无 TB/锁泄漏；
  2. 23:21:03/08 `react_to_page` unknown page ×2 + 操作者 `!stop` 暂停 57s（Timer manager paused/resumed）；自愈；
  3. 00:00:21 `click_element_at` stale skip（**run59-P2-2 正向样本**，重试成功）；
  4. D 级：`Online users count mismatch` C=2（快照 2 增至 3）、`room_name_in_dialog` C=3；
  5. 00:00:03 Timer playlist 业务保护拒绝（`Playback rejected by song protection`，INFO）；
  6. `driver.request_timeout`/bounded watchdog 无样本（未验证，非异常）；
  7. 操作者 `!stop` 暂停/恢复与 Timer manager 暂停（运营态，非缺陷）。

### 6.2 必修项清单（判定 A）

| # | 现象（已证实，CST） | 根因文件:行 | 建议修复范围 |
|---:|---|---|---|
| 1 | **P2-C 成串复发 + 公屏消息未发送（当前构建 894e6185）**：22:53:41 与 22:54:24 两次 `[W] send_message:164 - cannot find input box entry after one retry, message not sent`（43s 内成串）；伴随 `[W] wait_for_element_clickable:114 input_box_entry:...tvChat not found within 10 seconds` ×4（22:53:30、22:53:41、22:54:13、22:54:24）与 events `message.dispatch.screen {"message_len": 57, "sent": false}` ×2（22:53:41、22:54:24）。57 字符消息与 `Cannot seat Chainer: Seat 9 occupied by higher level user` 精确吻合；同期 `Welcome Chainer!`（len 16）两次 `sent:true`（22:53:16、22:53:59）；两次各造成 `state.ready` 空窗 45s（22:52:57→22:53:42）/44s（22:53:42→22:54:26）；最终 press_back + collapse + 22:53:42 / 22:54:26 释放 `seat_check:9`，无 Traceback/ERROR | **`src/ushareiplay/modules/seat/use_cases.py:1270-1328`**（`_handle_occupied_seat`：1295-1297 `async with self._panel.avatar_card(...)` 打开 9 号资料卡后，在卡片打开期间调用 `_send_screen_message(...)` —— **1303**、**1316-1318**（`Cannot seat ...`，`user.level <= souler.level` 分支 1312-1319）、**1323**）<br>**`src/ushareiplay/modules/seat/use_cases.py:1239-1268`**（`check_user_specific_seat`：1243 `_ui_session("seat_check:{seat}")` 持有 UI 锁，1261 调 `_handle_occupied_seat`）<br>**`src/ushareiplay/adapters/outbound/appium/soul/message_dispatch.py:59-97`**（`send_screen_message`：同步调用 `handler.send_message`，88-96 发 `message.dispatch.screen sent:false`）<br>**`src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:129-165`**（`send_message`：149-152 收聊天窗后，155-165 `wait_for_element_clickable('input_box_entry')` 找不到被资料卡遮挡的输入框，重试一次后 164 warning 并返回 `message not sent`） | 在 `_handle_occupied_seat` 中**不要在 `async with avatar_card(...)` 资料卡打开期间调用 `_send_screen_message`**：把 1303 / 1316-1318 / 1323 的公屏消息延后到 `async with` 退出（资料卡关闭/收起）之后再发送（或发送前确保资料卡已关闭），保留 P2-C 的一次重试降级作为兜底，不扩为跨模块强制收起覆盖层。补回归测试：模拟 `seat_check:9` 打开资料卡并命中 `user.level <= souler.level` 分支，断言 `Cannot seat ...` 在资料卡关闭后发送、无 2×10s `input_box_entry` 等待、无 `message.dispatch.screen sent:false`。触发条件：同等级/低等级用户返房到已占座位（L9 Chainer 两次返房 → seat 9 Outlier L9）。 |

- 说明：22:14 恢复样本 `dispatch_s=0.0`、无 `recovery.failed`、gap 87s<300s 属正常自愈；23:21 `!stop` 暂停与 00:00 playlist 业务拒绝均非必修。`bounded_connection` watchdog 本轮无样本，不在本轮必修。

---

## 7. 判定与下一阶段指令

### 7.1 判定：**A（进入修复链）**

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/轮询驱动 W/E | **不成立**：C/B 13 条 W 全在 3 个事件驱动簇；events C/B non-INFO=0；无固定间隔/整点 | §2.3 |
| ② Traceback 增长 / 当前构建新发 Traceback | **不成立**：C/B=0；A=1 均 #601 旧构建历史（10:23:06） | §3.7 |
| ③ 可复现功能缺陷或服务行为异常 | **成立**：P2-C 在 43s 内成串 2 次、公屏消息（len 57）`sent:false` 2 次、每次阻塞 ~44–45s；根因明确（资料卡打开期间同步发公屏消息） | §2.2、§6.2 |
| ④ 需要修的 open issue（含 ready-for-agent） | **不成立**：4 条 issue 查询 + PR 查询全 `[]` | §4 |
| ⑤ 服务进程健康但行为异常 | **成立**：进程/Appium/adb/状态健康（无重启/无人工恢复），但出现 2 次用户可见公屏消息未发送（成串） | §0、§6.2 |

**结论：本轮判定 A（进入修复链），必修项 1 项 = P2-C 成串未发送（22:53:41 / 22:54:24）**。修复阶段按 §6.2 最小改动修复（延后资料卡期间的公屏消息发送）；不要扩大范围；保留 P2-C 降级兜底；修复/验收后需确认真机下一次同等级用户返房/座位检查时 `Cannot seat ...` 发出、无 `sent:false`、无 2×10s 等待。

### 7.2 下一轮关注点

1. **P2-C 修复真机验证**：同用户再返房/座位检查时 `message.dispatch.screen sent:false`=0、`cannot find input box entry after one retry`=0、`Cannot seat ...` 在卡关闭后发出；若再有 `sent:false`/marker 成串，继续修复。
2. **M1 / W2 / D1 继续等首个真实 `driver.request_timeout` 样本**：核对 `op/method/elapsed_s`、`recovery.reinitialized.dispatch_s≈0`、`blocked_s ≤ 90`、`state.ready` gap<300s、`recovery.failed`/`retry_failed`=0；关注 `bounded_connection` watchdog 首次触发（`wall-clock budget=...`）与 `Failed to write observability event`/`observability-writer` 是否出现。
3. **Timer 运营态**：`timers_running=true` 是否维持；下一整点（01:00…）`Triggering timer` 与命令 success；若整点派生 playlist 再被用户歌单保护拒绝，记录为业务保护（INFO）并观察是否影响 Timer 后续；操作者 `!stop` 暂停/恢复记录（本次 23:21:25–23:22:22 57s）。
4. **观察项**：`avatar_card` E 是否复发（C=0）；`click_element_at stale skip` 新样本（00:00:21）后续样本；`react_to_page` 未知页 ×2 是否复发；`close_profile_card`/`_toggle` W 是否出现；D 级 Online/room_name 频率。
5. **未验证项继续盯**：M2 playback None（`NoneType` 等 0）；M3 会话创建失败；W1；P2-A/B/D/E/F；run59-P2-1 礼物跨批去重；run59-P2-2（已有 1 新样本）；#600 P2-B `/admin` 失败分支；#598 10 分钟退避多轮；run54 #1 `AlreadyRoomAdmin`；#596 markers；脚本化真机 E2E（#589/#592/#593/#587）。
6. **D 级/常规**：`Online users count mismatch`（D）、`room_name_in_dialog`（D）、`ui_lock`/`chat_backfill` 锁平衡、`_toggle` W、`:next`/`:play` 正向样本（本轮 B/C 无）、`Playback` 业务保护、`Application stopped`=0、`logger 设置完成`=2、`Traceback`=0。
7. **巡检纪律**：保持只读 4 个明确列出的 run 目录 + 流式处理；禁止全量 `glob artifacts/2026*`；不向服务/Appium/tail/sqlite 面板注入；保留远端遗留物与历史 `/tmp/run6x_*` 文件。

---

## 8. 本轮量化总结与证据文件

- 官方（终点 00:09:24）：A 24h n=8,136 W108/E7/TB1；B n=796 W13/E0/TB0；C n=931 W13/E0/TB0；C_not_B n=135 W0/E0/TB0；events A 125,798（WARNING 8 / ERROR 8 均旧构建）、B 10,085 全 INFO、C 10,873 全 INFO、C_not_B 788 全 INFO。
- 复检窗口 00:09:24→00:26:47（1,043s）：events 10,873→12,266（全 INFO）；主日志 931→1,147 行（W 13 不变、E 0、TB 0）；`state.ready` 3,589→4,052（max gap 87s，>90=0，>300=0；新 50s/60s gaps）；`Online users count mismatch` 2→3（D）；screen 11→12（sent:true 9→10、sent:false 2 不变）；PIDs/Appium/adb/status/遗留物全部一致。
- 本轮命令与证据：本地只读（date/git/gh）；远端仅 `herdr --machine ushare-play-103 pane list/read/run/wait-output`（仅注入 `w1:pA`）；所有输出 `/tmp/run66_*`：`run66_snap1.out`、`run66_snap2.out`、`run66_an_main.out`、`run66_an_events.out`、`run66_an_ctx.out`、`run66_detail.out`、`run66_check2.out`、`run66_locksA.out`；脚本 `run66_snap.sh`、`run66_an.py`、`run66_detail.py`、`run66_check2.py`、`run66_locksA.py`。未改远端源码/配置/遗留物；未 `git add`/`commit`/`push`；本地仅新增 `docs/patrol/run66-health-report.md` 与本报告；`.commandcode/` 保持未跟踪。

> 报告结束：run66 判定 **A（进入修复链）**。唯一必修项：P2-C 成串复发且公屏消息未发送（22:53:41、22:54:24，43s 内 2 次，`message_len 57 sent:false` ×2；`Cannot seat Chainer: Seat 9 occupied by higher level user`；`seat/use_cases.py:1295-1324` 在资料卡打开期间发公屏消息 + `soul_handler.py:149-165` 2×10s 找不到 input_box_entry；两次各阻塞事件循环 44–45s）。其余：当前构建无周期性 W/E、无 Traceback、无 request_timeout 真机样本（dispatch_s 唯一 22:14 样本 0.0、gap<300s 已证实）、events 全 INFO、Timer 23:00/00:00 准点触发（playlist 业务保护拒绝）、`!stop` 暂停 57s 不计停机、issue 清单空（4 查询全 `[]`）。
