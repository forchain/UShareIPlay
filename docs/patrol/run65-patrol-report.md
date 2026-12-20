# run65 巡检报告（24h 日志复核 + 增量/构建段复核 + 周期性 WARNING 判定 + M1–M3 / W1–W4 / P2-A~F / O1–O6 复验 + issue 巡检 + 修复链判定）

- 主控 task：`task_f4005f1c6f86`；dispatch：`ctx_876049bb789b`；run id：`run_a2386d67abe5`；轮次：run65（2026-12-20 20:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-20 20:11:59 CST`**（官方窗口终点）→ 复检健康快照 **`2026-12-20 20:30:12 CST`**（间隔 **18m13s = 1,093s**）；详见 [run65-health-report.md](./run65-health-report.md)。
- 本轮窗口：
  - **段 A（24h 全窗口）**：`12-19 20:11:59 → 12-20 20:11:59 CST`（86,400s，按日志记录时间戳裁剪）。
  - **段 B（增量窗口）**：`12-20 15:54:53 → 20:11:59 CST`（run64 末次只读复核 `15:54:53` / 主日志 1720 行 / mtime 15:52:19 → 本轮首轮快照；**15,426s = 4h17m06s**）。
  - **段 C（当前构建段）**：`12-20 11:47:05 → 20:11:59 CST`（运行构建启动 → 首轮快照；**30,294s = 8h24m54s**，首日志 11:47:20）；运行构建 = **v0.352.4（`c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`，#605 `fix(runtime): run63 巡检必修项修复（...）`）**。**段 B 是段 C 的子集**；C_not_B = `11:47:05 → 15:54:53`（16,668s = 4h37m48s）。
  - **复检窗口（T1→T2）**：`20:11:59 → 20:30:12 CST`（1,093s）；单列，不混入官方 A/B/C 统计，但作为本轮判定与复验证据。
- 构建分段与文件↔构建映射（按文件首末记录 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 核对；快照 1/2 期间无日志轮转）：
  - `UShareIPlay_2026-12-19_06-05-46.log`（#598 收尾）：全文件 3,979 行，`12-18 16:15:37–12-19 06:05:46`，**不在 A 窗口内**（A 起点 12-19 20:11:59）。
  - `UShareIPlay_2026-12-19_15-47-29.log`（#598）：n=3198，`12-19 06:06:37–15:47:29`；A 窗口内无记录（末条早于 A 起点）。
  - `UShareIPlay_2026-12-19_22-12-29.log`（#599）：n=3025，`12-19 15:49:46–22:12:29`；A 窗口内取 `20:11:59–22:12:29`。
  - `UShareIPlay_2026-12-20_01-39-00.log`（#600）：n=2608，`12-19 22:13:34–12-20 01:39:00`。
  - `UShareIPlay_2026-12-20_11-46-44.log`（#601）：n=3535，`12-20 01:41:07–11:46:44`。
  - `UShareIPlay.log`（v0.352.4，当前进程；快照 2 为 2,834 行 / 255,860 B / mtime 20:30:06；含 20:11:59 之后的复检增量）：C 窗口内 `11:47:20–20:11:18` **n=2677**；B 窗口 `15:54:53–20:11:59` **n=957**；C_not_B `11:47:05–15:54:53` **n=1720**。
  - chat：`chat_2026-12-19_22-12-36.log`、`chat_2026-12-20_01-39-47.log`、`chat_2026-12-20_11-46-37.log`、`chat.log`（当前进程 n=286 至 20:30:03；C 窗口内 n=268，B n=122，C_not_B n=146）。
- 基线核对：HEAD `c0b9bfb`、tag `v0.352.4`、Appium PID 2880692/2880695、SharePlay PID 3752640/3752661/3752664、adb 双设备、dirty ` M appium.sh`/`?? 200/260/300` 与 run64 一致；本地 HEAD `1a61c63` = `origin/main`。

---

## 0. 关键结论（本轮）

1. **官方窗口（A/B/C，至 20:11:59）**：当前构建 C 主日志 **n=2677，W=26 / E=1 / Traceback=0**（B 增量 n=957 **W=6/E=0/TB=0**；C_not_B n=1720 **W=20/E=1/TB=0**）；events C **47,460 全 INFO**（B 23,160 全 INFO）。**无周期性/轮询驱动 W/E**；C 的 27 条 W/E 分属 7 个事件驱动簇（§2.3/§2.2）。A（24h）n=10,231 W=129/E=10/TB=2（`Traceback` 2 条均为 #600 22:40:33 `_perform_swipe` 与 #601 10:23:06 `broadcaster.py:60` 旧构建历史）。
2. **复检窗口（20:11:59→20:30:12）出现当前构建首个真实 driver 恢复样本**：20:18:16 `driver.request_timeout` WARNING（`get_page_source`, `op=read`, **elapsed_s=127.316**）→ 20:21:59 `driver.reinit.start`（attempt_index=1）→ 20:22:34 `driver.reinit.ok`（**duration_ms=35102**）→ `recovery.reinitialized`（retry=true, blocked_s=127.316, **dispatch_s=222.278**, **elapsed_s=384.697**）→ `recovery.retry`；无 `reinit.error`/`recovery.failed`/`retry_failed`、无 Traceback/ERROR。uiautomator2 adb PID 3752720→3880791（20:22:19）；SharePlay/Appium PIDs 未变、服务未重启。
3. **`state.ready` gap 391s（20:16:08→20:22:39，无暂停）** —— **W4 命中**；官方 C 段（至 20:11:59）仍 max 103s、>300s=0。该 gap 与 W2 同一事件；恢复后服务状态健康（`InChatReady`、双锚点、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`、`timers_running:false`）。
4. **重要归因（推断，未证实）**：20:16–20:22 与**本轮巡检自身失控的临时分析脚本**（`run65_an.py` 约 20:13–20:22 扫描全部 **1,441** 个 `artifacts/2026*` 目录并在内存累积 events，已于 ~20:22 被 Ctrl-C 终止）时间完全重叠；run63 修复报告 §5 对同类 353s 空档也有同一怀疑。**不排除 127.3s / 222.3s / 391s 由巡检自身主机资源争用诱发或放大**；但客观计数上 **W2 与 W4 命中、M1 真实样本出现且 `blocked_s>90`、`dispatch_s` 巨大、`state.ready` gap>300s**，按 run64 §7.2 升级条件与 §1 判定规则构成修复链触发。
5. **其它观察项（非必修）**：
   - `avatar_card:670` E 仅 1 次（12:30:01，与 run64 同一事件），自 12:30 后至 20:30 未复发；
   - **P2-C 新 marker 第 2 次命中**（16:19:27，第二次在 13:15:28）；两次均设计内 2×10s 重试降级、`message.dispatch.screen sent:false`（message_len 57）、随后 press_back/collapse/释放锁并恢复；相隔 3h04m，未成串；
   - 15:50:36–15:51:07 与 16:19:16–16:20:25 两个事件驱动 W 簇（分别由房间用户 `/admin 1`（已是管理员）+ `/seat 3`、以及 Chainer 进入 + `/admin 1` 触发），**含 run54 #1 `AlreadyRoomAdmin` 首个当前构建样本**（15:51:02 `你已经是管理员了`）与 #600 P2-B `/admin` 失败分支样本（`close_profile_card` `未能通过 ivClose` W）；均自愈、锁平衡、无 Traceback/ERROR。
6. **Timer**：`timers_running:false`（快照 1/2）；操作者 13:41:54 `/timer stop` 停止（command.result `success:true`、`Timer manager stopped`）；无 `/timer start`；C 仅 12:00（3）与 13:00（2）共 5 次 `Triggering timer`，B / 复检窗口 0 次 → **W3 不适用（操作者停用），不得写「已修复」**。
7. **issue**：20:10 CST 只读查询 4 条 issue + 1 条 PR **全部为空/`[]`**；本轮纳入开发计划 issue 清单为空（§4）。
8. **判定：A（进入修复链）**：触发于复检窗口的 W2+W4 命中、M1 真实恢复样本（恢复链总耗时 384.7s、dispatch_s 222.3s、blocked_s 127.3s、`state.ready` gap 391s>300s）构成服务行为异常；**并附关键前提**：该样本可能由巡检自身分析脚本资源争用诱发/放大【推断】，修复阶段须先隔离复核再确认产品根因（§6/§7）。

---

## 1. 判定规则与口径（沿用 run64 §1）

- **A 触发条件（任一）**：① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR；② Traceback 增长/当前构建新发 Traceback；③ 可复现功能缺陷或服务行为异常；④ 需要修的 open issue（含 ready-for-agent）；⑤ 服务进程健康但行为异常。**本轮重新判定，不沿用 run64 结论。**
- 签名归一化：数字替换为 `N`；`Traceback` = 记录文本出现 `Traceback` 计 1（续行合并到上一时间戳）；Appium `Stacktrace`/`StaleObjectException` 等不计 Traceback，另行计数。
- 窗口边界：官方 A/B/C 统计终点固定为**首轮快照 20:11:59**；`20:11:59→20:30:12` 为复检窗口，单列不混入官方统计，但作为判定/复验证据。
- 操作者行为：`/timer stop`、`/admin`、`/seat`、`/recommend`、`:play`、`:next`、`/gift` 等为服务既有交互，非本轮巡检注入；因果标【推断】。
- 停机口径：相邻记录间隔 >300s 且含 `Application stopped` 与下一次 `logger 设置完成` 为停机；`/timer stop` 停用不计停机；驱动 reinit 不计进程停机。`logger 设置完成` 每启动 2 行；>2 表示恢复/重启。
- 暂停口径：`toggle_paused` / `paused by !stop`；C/B/复检窗口均为 0。
- `LOCK_W_E`/`TB_IN_LOCK`：按时间顺序追踪 `[ui_lock] acquired/released`，W/E 或含 Traceback 记录落在持锁计数 >0 时计数。

---

## 2. 窗口统计

### 2.1 段 A（24h：`12-19 20:11:59 → 12-20 20:11:59`，86,400s）

| 来源/构建 | n | D | I | NONE | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| #599（A 内 `20:11:59–22:12:29` 部分） | 1411 | 553 | 509 | 318 | 16 | 0 | 15 | 0 | 12-19 20:14:41 | 12-19 22:12:29 |
| `UShareIPlay_2026-12-20_01-39-00.log`（#600，A 内全量） | 2608 | 978 | 1058 | 473 | 29 | 4 | 66 | 1 | 12-19 22:13:34 | 12-20 01:39:00 |
| `UShareIPlay_2026-12-20_11-46-44.log`（#601，A 内全量） | 3535 | 1406 | 1770 | 262 | 58 | 5 | 34 | 1 | 12-20 01:41:07 | 12-20 11:46:44 |
| `UShareIPlay.log`（v0.352.4，C） | **2677** | 1179 | 1330 | 101 | **26** | **1** | 40 | **0** | 12-20 11:47:20 | 12-20 20:11:18 |
| **TOTAL（主日志 A，按时间裁剪）** | **10231** | **4116** | **4667** | **1154** | **129** | **10** | **155** | **2** | — | — |

- 注：#599 部分 = A 总计减去 #600/#601/C 的逐级差（n=1411，D=553，I=509，NONE=318，W=16，E=0，C=15，TB=0）。A 的 2 条 Traceback 均为旧构建历史：#600 `12-19 22:40:33 _perform_swipe`、#601 `12-20 10:23:06 broadcaster.py:60 update_playback_info_cache`；**当前构建 C/B=0**。
- **A 段 W/E 签名聚合表**（归一化；按 A 计数降序；"C 计数"=当前构建官方段是否仍在出现）：

| # | 级别 | 归一化签名（func - msg） | A 次数 | 时间点（前若干/分布） | **C 计数** | 归因/判定 |
|---:|---|---|---:|---|---:|---|
| 1 | W | `_handle_occupied_seat - No occupant for seat N` | 14 | 13:13:52, 14:41:35, 15:50:36, 16:20:24, 22:35:52, 22:37:42, … | **4** | 用户命令`/admin`/`/seat`与进入检查触发；事件驱动；自愈 |
| 2 | W | `wait_for_element_clickable - Clickable element close_button_N:...iv_close not found within N.N seconds` | 14 | 13:14:00, 14:41:52, 15:50:54, 15:51:01, 16:19:35, 00:14:06, … | **5** | admin/资料卡关闭回退等待；事件驱动 |
| 3 | W | `react_to_page - No events triggered, pressed back to exit unknown page` | 9 | 12:30:07, 15:51:05, 15:51:07, 22:36:09, 22:41:39, 22:41:46, … | **3** | 未知页/handover 善后 press_back；事件驱动 |
| 4 | W | `react_to_page - Soul room page missing message_content anchor for Ns (...); attempting recovery` | 9 | 10:23:57, 11:04:37, 11:05:07, …（全 #601） | **0** | 旧构建 #601 非就绪恢复循环（11:04–11:07，11:07:57 恢复）；事件驱动、非轮询 |
| 5 | W | `sweep - 达到最大滑动次数，未找到目标元素:message_content` | 8 | 21:17:25, 21:36:12, 23:12:36, 23:16:57, …（#599/#600/#601） | **0** | chat_backfill 历史；旧构建 |
| 6 | W | `get_element_text - Error getting element text: ...` | 7 | 21:19:03, 21:19:07, 21:19:18, …（#599 单命令 42s burst） | **0** | `:pack redeem` 单命令历史；最终 success |
| 7 | W | `react_to_page - Non-ready Soul page still missing message_content after recovery; pressed back...` | 7 | 11:04:40…11:07:31（全 #601） | **0** | 同 #4 伴随；旧构建 |
| 8 | W | `wait_for_element_clickable - Clickable element input_box_entry:...tvChat not found within N seconds` | 7 | 13:15:18, 13:15:28, 16:19:16, 16:19:27, 23:25:03, 11:25:28, … | **4** | 座位检查/名片遮挡输入框；事件驱动（两次 P2-C 事件） |
| 9 | W | `_toggle - 未找到座位面板按钮，无法切到 '收起' 状态` | 6 | 22:37:42, 22:45:13×2, 00:58:12, 01:01:12, 01:05:42（全 #600） | **0** | #600 历史；当前构建改为 DEBUG（12:30:04 `[D]`） |
| 10 | W | `handle - Failed to find greet button` | 5 | 16:20:25, 22:44:20, 23:25:05, 00:15:10, 10:39:55 | **1** | 用户进入 greet 瞬态；事件驱动 |
| 11 | E | `_init_driver - 初始化 Appium Remote Driver 失败:` | 4 | 09:11:01, 09:12:04, 09:13:08, 10:23:06（全 #601） | **0** | 旧构建驱动故障历史（run63 必修）；当前构建 0 |
| 12 | W | `wait_for_element_clickable - Clickable element close_button:...ivClose not found within N.N seconds` | 4 | 15:50:52, 15:50:59, 11:14:28, 11:14:36 | **2** | 15:51 admin 收尾回退（当前）；#601 历史 |
| 13 | W | `wait_for_element_clickable - Clickable element online_users_close:...ivClose not found within N.N seconds` | 4 | 15:50:49, 15:50:57, 11:14:26, 11:14:34 | **2** | 同上 |
| 14 | W | `_toggle - 未找到座位面板按钮，无法切到 '展开' 状态` | 3 | 15:51:02, 11:14:40, 11:25:59 | **1** | `/seat 3` 时面板按钮不可用（当前）；#601 历史 |
| 15 | W | `send_message - cannot find input box entry after one retry, message not sent` | 3 | 13:15:28, 16:19:27, 11:25:38 | **2** | **P2-C 新 marker**（设计内降级；当前 2 次，#601 1 次） |
| 16 | W | `_playlist_enter - Failed to query music in playlist` | 2 | 12-19 21:00:36, 21:01:05 | **0** | #599 历史 Timer 命令失败 |
| 17 | W | `close_profile_card - [online_drawer] 未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复` | 2 | 15:51:02, 11:14:39 | **1** | #600 P2-B 失败分支；当前拿到 1 样本，自愈 |
| 18 | W | `execute - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=...` | 2 | 12-19 21:00:36, 21:01:05 | **0** | 同 #16，历史 |
| 19 | W | `send_message - Chat window was already open at start of send_message, closing it first` | 2 | 11:50:17, 10:46:42 | **1** | 业务分支告警；当前 1（C_not_B） |
| 20 | W | `wait_for_element - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within N seconds` | 2 | 12-19 21:00:36, 21:01:05 | **0** | #599 历史 |
| 21 | E | `_perform_swipe - Error performing swipe: Traceback (most recent call last):` | 1 | 12-19 22:40:33 | **0** | #600 旧构建 Traceback |
| 22 | E | `avatar_card - Seat N: tapping the avatar did not open a seat card within N.Ns` | 1 | 12-20 12:30:01 | **1** | 当前构建唯一 E；孤立、事件驱动、自愈（O1） |
| 23 | E | `invite_user_to_seat - 邀请 星靥★ ... HTTPConnectionPool(...): Read timed out. (read timeout=N.N)` | 1 | 12-20 00:55:12 | **0** | #600 历史（W1 历史样本） |
| 24 | E | `invite_user_to_seat - 邀请 锦鲤想點 ... StaleObjectException` | 1 | 12-19 22:45:12 | **0** | #599 历史（P2-B 修复前） |
| 25 | E | `send_message - cannot find input box entry, might be in loading` | 1 | 12-19 23:25:03 | **0** | #599 历史（P2-C 修复前） |
| 26 | E | `update_playback_info_cache - Error updating playback info cache: Traceback (most recent call last):` | 1 | 12-20 10:23:06 | **0** | #601 旧构建 Traceback（run63 必修 M2） |
| 27 | W | `_apply_snapshot - Seat N: clearing ghost duplicate of '𝐎𝐫𝐞𝐨.！🍪' (retained on seat N)` | 1 | 12-20 10:42:55 | **0** | #601 历史 |
| 28 | W | `_apply_snapshot - Seat identity conflict: ... read on seats [N, N] ...` | 1 | 12-20 10:42:55 | **0** | #601 历史 |
| 29 | W | `_classify - Update title too frequently, hide edit title dialog` | 1 | 12-20 01:18:23 | **0** | #600 历史 |
| 30 | W | `_classify - Update topic too frequently, hide edit topic dialog` | 1 | 12-20 10:25:53 | **0** | #601 历史 |
| 31 | W | `_flush_row - Failed to update title: Update failed - still in cooldown period. Will retry in N minute(s).` | 1 | 12-20 01:18:24 | **0** | #600 历史 |
| 32 | W | `_flush_row - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | 1 | 12-20 10:26:01 | **0** | #601 历史 |
| 33 | W | `_read_first_track - 读取歌单第一行失败: ... StaleObjectException` | 1 | 12-20 01:08:38 | **0** | #600 历史 |
| 34 | W | `click_element_at - Element went stale before click; skip this click attempt` | 1 | 12-20 10:27:25 | **0** | #601 历史（run59-P2-2 样本） |
| 35 | W | `ensure_closed - close_drawer did not close room info window, falling back to press_back` | 1 | 12-20 10:26:00 | **0** | #601 历史 |
| 36 | W | `ensure_synced_on_return - Room profile not grounded, will retry on next return: Room title element or text not found` | 1 | 12-20 10:23:39 | **0** | #601 历史 |
| 37 | W | `execute - Command 'playlist' failed on first attempt (...), retrying (N/N)...` | 1 | 12-19 21:00:36 | **0** | #599 历史 |
| 38 | W | `send_playing_message - Failed to get song info: 'NoneType' object does not support item assignment` | 1 | 12-20 10:25:47 | **0** | #601 历史（M2 修复前） |
| 39 | W | `sweep - scroll_container_until_element: 滑动失败，终止:message_content` | 1 | 12-19 22:40:33 | **0** | #600 历史（与 #21 同事件） |
| 40 | W | `try_enter_existing_party - 派对关闭了` | 1 | 12-20 10:23:33 | **0** | #601 历史 |
| 41 | W | `verify_focus_consistency - Rescan is not self-consistent: ...` | 1 | 12-20 10:42:57 | **0** | #601 历史 |
| 42 | W | `wait_for_element - Element close_button_N:...iv_close not found within N seconds` | 1 | 12-20 10:26:00 | **0** | #601 历史 |
| 43 | W | `wait_for_element - Element room_info_close:...iv_close not found within N seconds` | 1 | 12-20 10:25:57 | **0** | #601 历史 |
| 44 | W | `wait_for_element_clickable - Clickable element close_button_N:...iv_close not found within N seconds` | 1 | 12-20 10:25:59 | **0** | #601 历史 |
| 45 | W | `wait_for_element_clickable - Clickable element room_info_close:...iv_close not found within N seconds` | 1 | 12-20 10:25:56 | **0** | #601 历史 |

- 合计核对：A 计数 = 114（多行）+ 25 单行 = 139 = W129 + E10；C 计数 W26+E1 = 27。**无固定间隔/轮询驱动的签名**（§2.3）。
- **A 段 events**（5 个相关 run 目录：`20261219-060627-94198657`、`20261219-154935-4c5b8ea5`、`20261219-221321-d292ee55`、`20261220-014056-7a6c10db`、`20261220-114709-6ce7c764`；按 ts 裁剪）：total **118,188**（INFO 118,173 / **WARNING 7 / ERROR 8**）；`state.ready` 39,047 / `state.snapshot` 39,212 / `command.*` 各 117 / `message.dispatch.screen` 108（true 103 / false 5）/ `driver.request_timeout` 3 / `driver.reinit.start` 9、`ok` 5、`error` 4 / `recovery.reinitialized` 5、`failed` 4、`retry` 4、`no_retry` 1 / `queue.drain` 84/84 / `app.start` 3 / `driver.init.start/ok` 3/3。
  - A 的 15 条 NON-INFO 全在旧构建 #600/#601：`driver.request_timeout` 3（01:07:13 `wait_for_element_clickable` 90.091s、09:08:29 `get_page_source` 90.09s、10:17:03 `get_current_song_info` 105.859s）；`driver.reinit.error` 4 / `recovery.failed` 4（09:11–09:13、10:23:06）；`driver.reinit.start` WARNING 4（attempt≥2，09:11:01、09:12:05、09:13:08、10:23:07）。**C/B 无一条。**
  - A 段 `state.ready` n=39,047，first 12-19 20:11:59，last 12-20 20:11:58，**max 1734s**（22:44:20→23:13:14 操作者暂停）>30=126、>90=32、**>300=5**：353s（21:11:48→21:17:41）、1734s（22:44:20→23:13:14）、888s（00:53:17→01:08:05）、447s（09:06:58→09:14:25）、492s（10:14:54→10:23:06），**全部历史 #599–#601，C/B 均不在其中**。
  - A 段 `state.snapshot` 39,212：both 39,047；missing message_content 165（`()` 46、`input_box_entry` 116、`input_box` 3）；missing runs 32、max_run 114（11:04:16→11:07:57，#601 旧构建非就绪循环）。**C 官方 max_run=3**。
  - A 段命令 117 条（98 success / 19 fail：playlist 失败、seat 无相邻空位、`Failed to switch to Soul app`、11:14:39 与 15:51:02 `你已经是管理员了`、11:14:41/15:51:04 座位面板展开失败等）；screen 108（103 true / 5 false：#600 22:41:34、#599 23:25:03、#601 11:25:38、当前 13:15:28 与 16:19:27）。**当前 build C 的 2 个 sent_false 均为 P2-C 事件**。

### 2.2 段 B / 段 C / C_not_B（官方）

| 范围/来源 | n | D | I | NONE | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **段 B** `UShareIPlay.log`（15:54:53→20:11:59） | **957** | 444 | 462 | 25 | **6** | **0** | 20 | **0** | 12-20 15:55:45 | 12-20 20:11:18 |
| **段 C** `UShareIPlay.log`（11:47:05→20:11:59） | **2677** | 1179 | 1330 | 101 | **26** | **1** | 40 | **0** | 12-20 11:47:20 | 12-20 20:11:18 |
| **C_not_B**（11:47:05→15:54:53） | **1720** | 735 | 868 | 76 | **20** | **1** | 20 | **0** | 12-20 11:47:20 | 12-20 15:52:19 |
| chat.log 段 B | 122 | 0 | 120 | 0 | 0 | 0 | 2 | 0 | — | — |
| chat.log 段 C | 268 | 0 | 252 | 0 | 0 | 0 | 16 | 0 | — | — |
| chat.log C_not_B | 146 | 0 | 132 | 0 | 0 | 0 | 14 | 0 | — | — |

- **当前构建官方 C 段全部 27 条 W/E 明细（B 为第 22–27 行 6 条；C_not_B 为第 1–21 行 20W+1E）**：

| # | 时间 | 级别 | 位置 | 摘要 | 归因/伴随 |
|---:|---|---|---|---|---|
| 1 | 11:50:17 | W | `send_message:151` | Chat window was already open at start of send_message, closing it first | 业务分支（C_not_B）；随后正常 |
| 2 | 12:30:01 | **E** | `avatar_card:670` | Seat 6: tapping the avatar did not open a seat card within 4.0s | 孤立、事件驱动；12:30:02–11 滚动/重扫、12:30:07 press_back、12:30:09 `collapse_seats`、12:30:11 full rescan；自愈 |
| 3 | 12:30:07 | W | `react_to_page:658` | No events triggered, pressed back to exit unknown page | 同 #2 善后；自愈 |
| 4 | 13:13:52 | W | `_handle_occupied_seat:1288` | No occupant for seat 9 | 用户 `/admin 1`（Chainer）座位检查正常瞬态；命令 13:14:02 success |
| 5 | 13:14:00 | W | `wait_for_element_clickable:114` | close_button_1:...iv_close not found within 1.5 seconds | `/admin` 关闭回退；13:14:02 close_button 成功 |
| 6 | 13:15:18 | W | `wait_for_element_clickable:114` | input_box_entry:...tvChat not found within 10 seconds | 座位 9 名片打开（13:15:07）期间输入框不可用（第 1 次） |
| 7 | 13:15:28 | W | `wait_for_element_clickable:114` | 同上（第 2 次） | 重试后仍不可用 |
| 8 | 13:15:28 | W | `send_message:164` | cannot find input box entry after one retry, message not sent | **P2-C marker**；screen `sent:false`（len 57）；13:15:29 press_back、13:15:30 collapse/释放 `seat_check:9`、13:15:36 input_box_entry 找到、13:15:39 关闭 input_drawer |
| 9 | 14:41:35 | W | `_handle_occupied_seat:1288` | No occupant for seat 10 | 用户 `/seat 3` 检查座位 10 正常空座瞬态 |
| 10 | 14:41:52 | W | `wait_for_element_clickable:114` | close_button_1:...iv_close not found within 1.5 seconds | `/admin`（𝐎𝐫𝐞𝐨）确认框关闭回退；随后 `close_button` 成功、14:41:54 资料卡收起 |
| 11 | 15:50:36 | W | `_handle_occupied_seat:1288` | No occupant for seat 10 | 15:50:25 用户 𝐎𝐫𝐞𝐨 返回 → 座位 10 检查（预约续期）空座瞬态 |
| 12 | 15:50:49 | W | `wait_for_element_clickable:114` | online_users_close:...ivClose not found within 1.5 seconds | 15:50:42 `/admin 1`（𝐎𝐫𝐞𝐨 已是管理员）→ 打开在线抽屉/资料卡后关闭；见 #18 |
| 13 | 15:50:52 | W | `wait_for_element_clickable:114` | close_button:...ivClose not found within 1.5 seconds | 同上 |
| 14 | 15:50:54 | W | `wait_for_element_clickable:114` | close_button_1:...iv_close not found within 1.5 seconds | 同上（`close_profile_card:679` 重试收尾） |
| 15 | 15:50:57 | W | `wait_for_element_clickable:114` | online_users_close:...ivClose not found within 1.5 seconds | 同上（第 2 轮） |
| 16 | 15:50:59 | W | `wait_for_element_clickable:114` | close_button:...ivClose not found within 1.5 seconds | 同上 |
| 17 | 15:51:01 | W | `wait_for_element_clickable:114` | close_button_1:...iv_close not found within 1.5 seconds | 同上 |
| 18 | 15:51:02 | W | `close_profile_card:681` | [online_drawer] 未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复 | **#600 P2-B 失败分支样本**；admin result 15:51:02 fail `你已经是管理员了`（run54 #1 `AlreadyRoomAdmin` 首样本）；随后 `/seat 3` 15:51:04 失败 `座位面板展开失败：面板按钮不可用` |
| 19 | 15:51:02 | W | `_toggle:297` | 未找到座位面板按钮，无法切到 '展开' 状态 | 同 #18 后 `/seat 3` 展开面板时（`seat_panel_driver.py:353/384`）；命令结果 15:51:04 fail |
| 20 | 15:51:05 | W | `react_to_page:658` | No events triggered, pressed back to exit unknown page | 未知页 press_back（第 1 次）；15:51:09–16 chat_backfill 关闭聊天窗恢复 |
| 21 | 15:51:07 | W | `react_to_page:658` | No events triggered, pressed back to exit unknown page | 同上（第 2 次） |
| 22 | 16:19:16 | W | `wait_for_element_clickable:114` | input_box_entry:...tvChat not found within 10 seconds | 16:18:49 Chainer 进入 → 座位 9 检查打开名片（16:19:06）→ 输入框不可用（第 1 次） |
| 23 | 16:19:27 | W | `wait_for_element_clickable:114` | 同上（第 2 次） | 重试后仍不可用 |
| 24 | 16:19:27 | W | `send_message:164` | cannot find input box entry after one retry, message not sent | **P2-C marker 第 2 次**；screen `sent:false`（len 57）；16:19:27 press_back、16:19:28 collapse/释放 `seat_check:9`；16:19:28 `/admin 1` 成功（16:19:37） |
| 25 | 16:19:35 | W | `wait_for_element_clickable:114` | close_button_1:...iv_close not found within 1.5 seconds | `/admin` 关闭回退；16:19:36 close_button 成功、资料卡收起 |
| 26 | 16:20:24 | W | `_handle_occupied_seat:1288` | No occupant for seat 9 | 16:20:12 用户返回再次座位 9 检查（16:20:13 展开）→ 空座瞬态 |
| 27 | 16:20:25 | W | `handle:84` | Failed to find greet button | 用户返回后 greet 瞬态；16:20:26–27 `/recommend off` 成功；恢复 |

- **段 C/B events**（`artifacts/20261220-114709-6ce7c764/events.jsonl`，按 ts 裁剪）：
  - **C**：total **47,460**（INFO 47,460 / WARNING 0 / ERROR 0）；`state.snapshot` 15,751、`state.ready` 15,729、`automation.post_party_create.signal` 15,729、`message.dispatch.suppressed` 60、`command.received/dispatch/result` 各 36、`message.dispatch.screen` 34（true 32 / false 2）、`queue.drain.start/end` 23/23、`queue.enqueue` 0、`app.start` 1、`driver.init.start/ok` 1/1；**无 `driver.reinit.*`/`driver.request_timeout`/`recovery.*`/`command.retry`**（官方 C）。
  - **B**：total **23,160**（全 INFO）；`state.snapshot` 7,716、`state.ready` 7,706、`signal` 7,706、`suppressed` 6、`command.*` 各 4、`message.dispatch.screen` 8（true 7 / false 1 @16:19:27）、`queue.drain` 3/3；无 `app.start`/`driver.init.*`（起点在启动后）；无 driver/recovery 事件。
  - **C_not_B**：total **24,300** 全 INFO；`state.snapshot` 8,035、`state.ready` 8,023、`signal` 8,023、`suppressed` 54、`command.*` 各 32、`message.dispatch.screen` 26（true 25 / false 1 @13:15:28）、`queue.drain` 20/20、`app.start` 1、`driver.init.start/ok` 1/1。
  - **C 命令结果 36 = 29 success + 7 fail**：失败为 11:48:47 `/seat 3`（无相邻空位）、13:00:16 `playlist`（歌曲保护 `𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`）、14:41:12 `/seat 3`、14:42:07 `/seat 3`、14:42:59 `/seat 3`（以上为座位业务拒绝）、**15:51:02 `/admin 1` fail `你已经是管理员了`**、**15:51:04 `/seat 3` fail `座位面板展开失败：面板按钮不可用`**；无 500/系统错误、无 retry。B 4 条（16:19 admin、16:19 recommend、16:20 recommend、16:34:42 `:play 王菲的暧昧` 16:35:07 success）全 success。
  - **screen sent_false（C=2）**：13:15:27？实际 13:15:28 `{message_len:57}`、16:19:27 `{message_len:57}`，分别与两次 P2-C 同事件（推断为座位 9 检查提示 `Cannot seat ...: Seat 9 occupied by higher level user`，与 run64 13:15 同源）。
  - **C/B 关键启动**：11:47:09 `app.start`/`driver.init.start`、11:47:18 `driver.init.ok`、11:47:20 `logger 设置完成`×2、11:47:21 `Loaded 33 timers`/`Timer manager started`、首条 `state.ready` 11:48:30。**C 无 restart**（`logger 设置完成` 恒 2）。

- **段 C 关键分布（events）**：
  - `state.ready` C: n=15,729, first 11:48:30, last 20:11:58, **maxgap 103s**（12:00:16→12:01:59 Timer 工作期）、>30=27、>90=2（103s；96s 16:18:49→16:20:25）、**>300=0**。B: n=7,706、first 15:54:54、last 20:11:58、maxgap 96s（16:18:49→16:20:25）、>30=9、>90=1、>300=0。C_not_B: n=8,023、maxgap 103s、>30=18、>90=1、>300=0。
  - `state.snapshot` C anchors：both 15,729；`()` 18；`input_box_entry` only 2；`input_box` 2；missing message_content runs 14 / total 22 / **max_run 3**（15:50:39→15:51:07，3 拍）；其余短瞬态：11:47:23(1)、11:54:53–11:55:00(2)、12:06:35–12:06:41(2)、12:30:07(1)、13:00:15(1)、13:15:39(1)、13:18:04(1)、17:46:47(1)、18:14:08–18:14:14(2)、18:19:55–18:20:01(2)、18:20:51(1)、18:25:11–18:25:16(2)、19:08:22–19:08:28(2)。B runs 6 / total 10 / max_run 2（17:46、18:14、18:19、18:20、18:25、19:08）。**无持续非就绪循环**。

### 2.3 周期性 WARNING 判定（重点）

- **官方当前构建 C/B：无任何固定间隔/轮询驱动的 WARNING/ERROR【已证实】**。
  - C 的 27 条 W/E 全部落在 **7 个事件驱动簇**：11:50:17（1）；12:30:01/07（2）；13:13:52/13:14:00（2）；13:15:18/28×2（3）；14:41:35/52（2）；15:50:36–15:51:07（11）；16:19:16–16:20:25（6）。每簇由具体用户命令/进入/界面瞬态触发，簇内间隔 1–11s，簇间起点间隔依次约 39m44s、43m51s、1m26s、1h26m17s、1h09m01s、28m40s（无固定周期/整点对齐），无轮询触发。
  - events C/B **NON-INFO=0**（全 INFO）；无 `driver.request_timeout`/`reinit`/`recovery`。
  - 两个跨事件重复签名 `No occupant` 与 `close_button_1` 的 C 时间点为 12–16 时多个不同用户操作事件，非固定间隔；A 的时间点（13:13、14:41、15:50、16:20、22:35、22:37…）分散。
- **A（24h）W/E 判定**：A 的 139 条 W/E = C 27 条 + #599/#600/#601 历史 112 条。历史签名均为命令/用户/驱动故障/暂停等事件驱动。唯一成串等间隔为旧构建 #601 **11:04:37–11:07:57** 的 `react_to_page` 非就绪恢复循环（约 21s/30s 间隔，11:07:57 `Recovered` 后停止）——由单次界面异常驱动，**不是轮询/时间驱动**，当前构建 0 次。**结论：无周期性/轮询驱动 W/E【已证实】**。
- **复检窗口**：1 条 WARNING `driver.request_timeout`（20:18:16），单次事件，非周期性；另无其它 W/E。
- **判定**：A 条件①（官方窗口内周期性/轮询 W/E）**不成立**。

### 2.4 停机、暂停、可用性与 `state.ready`

- **非计划停机**：A/B/C/recheck 均无；`Application stopped`=0（快照 1/2）；`logger 设置完成` 当前日志恒 2；SharePlay PIDs `3752640/3752661/3752664` 自 11:47:05 未变；Appium PIDs `2880692/2880695` 自 Dec 17 22:08:50 未变。C 段可用性 100.00%（30,294s）；扩展至快照 2（31,387s）进程可用性仍 100.00%，但含 1 次 391s 自动恢复空窗。
- **暂停**：C/B/复检 `toggle_paused`=0、`paused by !stop`=0（A 历史 #600 有暂停/`!stop`，与 22:44→23:13 1734s gap 对应）。
- **Timer**：`Timer manager started` C=1（11:47:21）、`stopped`=1（13:41:54 `/timer stop`，command.result success，`功能已停止 @𝐎𝐫𝐞𝐨.！🍪`）；`timers_running:false` 快照 1/2。C `Triggering timer`=5（12:00:01 keyword_12/theme_noon/notice_12；13:00:02 keyword_13/theme_afternoon）；B=0；复检=0。无 `/timer start`（A：21:31:05 stop、23:21:03 list、10:26:59 `功能已经在运行中`、13:41:54 stop）。**W3 不适用（操作者 13:41:54 停用）；未代发 `/timer start`。**
- **驱动恢复（官方）**：C/B 官方 events `driver.request_timeout`=0、`driver.reinit.*`=0、`recovery.*`=0；主日志 `_on_driver_reinit`=0、`初始化 Appium Remote Driver 失败`=0；uiautomator2 PID 3752720 自 11:47:12 未变（官方窗口内）。**复检窗口见 §2.5。**
- **`state.ready` 汇总**：

| 范围 | n | first | last | max gap | >30s | >90s | >300s |
|---|---:|---|---|---:|---:|---:|---:|
| A（24h） | 39,047 | 12-19 20:11:59 | 12-20 20:11:58 | **1734s**（操作者暂停） | 126 | 32 | **5**（全历史） |
| B（15:54:53→20:11:59） | 7,706 | 12-20 15:54:54 | 12-20 20:11:58 | **96s**（16:18:49→16:20:25） | 9 | 1 | **0** |
| C（11:47:05→20:11:59） | 15,729 | 12-20 11:48:30 | 12-20 20:11:58 | **103s**（12:00:16→12:01:59） | 27 | 2 | **0** |
| **复检窗口（20:11:59→20:30:12，探针 20:10–20:30）** | （20:10–20:30 n=143） | 20:10:01 | 20:30:19 | **391s**（20:16:08→20:22:39） | 4 | 4 | **1** |
| 构建全段（11:47:05→20:30:12） | 15,833（快照 2 events 计数） | 11:48:30 | — | **391s**（20:16:08→20:22:39） | — | — | **1** |

- 复检窗口恢复后 gap：20:23:04→20:24:42 98s、20:24:42→20:26:59 137s、20:26:59→20:29:10 131s（用户进入/邀请/聊天窗工作期，均 <300s）。
- C/B 的 >90s gap：C 103s（12:00 Timer）与 96s（16:18:49→16:20:25 座位检查/名片遮挡/P2-C/admin/重扫）；B 96s（同一段）。均工作期/事件驱动。

### 2.5 复检窗口（`20:11:59 → 20:30:12`，1,093s）：当前构建首个真实 driver 恢复样本

- 快照差分：events 47,460 → **47,779**（+319）；levels INFO 47,778 / **WARNING 1** / ERROR 0；main log 2,677 → 2,834（**+157 行**；复检窗口 `20:11:59–20:30:12` 主日志 n=157、首条 20:14:17、末条 20:30:06）；chat 447 → 480（+33 行）；`_on_driver_reinit` 0 → 1；`Traceback` 0；`Application stopped` 0；`初始化 Appium Remote Driver 失败` 0；SharePlay/Appium PIDs 不变；uiautomator2 PID 3752720 → **3880791**（20:22:19）。
- 事件时间线（`/tmp/run65_late.out`、`/tmp/run65_late2.out`）：
  - **20:16:08** 最后一个 `state.ready`；`get_page_source`（read）调用约 20:16:09 开始（由 `elapsed_s` 反推【推断】）。
  - **20:18:16** `driver.request_timeout` WARNING：`{"method":"get_page_source","op":"read","elapsed_s":127.316}`。
  - **20:21:59** `driver.reinit.start` INFO：`{"trigger_method":"get_page_source","op":"read","blocked_seconds":127.316,"attempt_index":1}`。
  - **20:22:19** 新 uiautomator2 adb 进程 PID 3880791。
  - **20:22:34** `driver.reinit.ok` INFO：`{"attempt_index":1,"blocked_seconds":127.316,"duration_ms":35102}`；`recovery.reinitialized`：`{"method":"get_page_source","op":"read","retry":true,"blocked_s":127.316,"dispatch_s":222.278,"elapsed_s":384.697}`；`recovery.retry`；主日志 `_on_driver_reinit:525 Driver reinitialized and propagated to subscribers`。
  - **20:22:39** 恢复 `state.ready`，gap **391s**（20:16:08→20:22:39，无暂停）。
  - **20:22:43+** 正常：`send_playing_message Hidden "我歌... 故我在"` 20:22:43、在线用户抽屉 20:22:56–20:23:04、20:23:04 用户 Laughable 进入、座位自动邀请/邀请成功（20:26:14 `已邀请 ღ໊是梦梦呀🌺 入座 1 号座位`）、20:26:15 screen sent true、20:26:27 recommend 等。
- 含义（按 run63 修复 #602 的指标）：
  - **5s 有界 quit 路径**：reinit 自身 35.1s 成功（attempt_index 1，无 `reinit.error`/`recovery.failed`，无 151.8s 级旧现象）；旧 `quit()` 有界化疑似生效。
  - **超时上界**：`blocked_s=127.316s` 仍 > `http_timeout: 90`（+37.3s）；run63 修复 §6.4 曾规定“部署后若仍见 elapsed_s > 90+容差，需按新样本再查”。
  - **检测→派发阶段**：`dispatch_s=222.278s`（与 20:18:16→20:21:59 相符）；这正是 run63 修复 §5 的未决 353s 空档同类问题（当时无法定位，现 `dispatch_s` 字段证实其落在“timeout 事件发出/被检测 → 调用 reinit”段，而非 reinit 内部）。
  - **W4**：`state.ready` gap 391s >300s（无暂停）——命中。
- **来源归因（关键）**：
  - **已证实**：上述时间点、ctx 数值、日志与 PID 变化均可在 `/tmp/run65_late.out`、`/tmp/run65_late2.out`、快照 2 中复核。
  - **推断（未证实）**：20:16–20:22 与**本轮巡检自身**的失控临时分析进程时间完全重叠：`run65_an.py` 于约 20:13 启动，`glob(artifacts/2026*)` = **1,441 个目录** 且把全部 events 读入内存累积（同时 `/tmp/run65_an.py` 逐文件解析 560 个主日志），于 ~20:22 被 Ctrl-C 终止（`/tmp/run65_an.done`=`AN_FAIL`、mtime 20:22）；`w1:p9` 上的 `du -sh artifacts` 亦被 Ctrl-C。run63 修复报告 §5 对同类 353s 空档也怀疑“巡检同期本机分析脚本扫 1440 个 artifacts 的磁盘争用/外部主机停顿”。**无主机监控数据，无法证实或排除**；因此不能把 127.3s/222.3s/391s 全部当作产品链路退化。后续分析必须只扫 5 个相关 run 目录，避免再次扰动主机。
  - 分类：**已复现（W2/W4/M1 样本客观存在）**，根因**未验证（混入巡检自身资源争用）**；不能写「已彻底修复」，也不能因来源存疑而忽略 W2/W4 命中。

### 2.6 chat 日志复核

- 口径：续行合并；`chat*.log` 时间戳为落盘时刻。段 A n=873（I830/C43，TB0）；段 B n=122（I120/C2，TB0）；段 C n=268（I252/C16，TB0）；C_not_B n=146（I132/C14，TB0）。
- 段 B 重复对 9 组全部 `dt>600s`（系统模板“进来好久了，邀请我上麦吧”/“一寻坐着火箭来啦”/入场），无机器人回声、无礼物致谢重复；礼物/致谢相关行仅系统播报模板与用户 `谢谢，到处溜达`。
- 段 C 重复对 23 组：22 组 `dt>600s`（系统模板），1 组 `0<dt<=60`（13:30:12→13:31:06 54s，用户 `可可爱爱✌︎㋡` 进出）；礼物相关 10 行（与 run64 同：13:32:08 `𝐎𝐫𝐞𝐨→Joyer` 单次、13:32:18 `Joyer: @𝐎𝐫𝐞𝐨.！🍪 谢谢` 单次、13:31:52/13:32:59/14:42:38 等其余非 room_owner 或 bot 命令）；无回声/重复。
- 段 B/C 无 W/E/Traceback；无机器人自身回声。

---

## 3. 分项分析

### 3.1 M1（#602，驱动恢复链有界化）—— 已出现首个真实样本

- 官方 C/B：`driver.request_timeout`=0、`driver.reinit.*`=0、`recovery.*`=0；主日志 `_on_driver_reinit`=0、`初始化 Appium Remote Driver 失败`=0；`state.ready` C max 103s、>300s=0；uiautomator2 PID 未变。
- 复检窗口（§2.5）：**真实触发样本**：timeout WARNING（127.316s）→ reinit.start（attempt 1）→ reinit.ok（35,102ms）→ reinitialized（retry true, dispatch_s 222.278, elapsed_s 384.697）→ recovery.retry；无 error/failed/retry_failed；无 Traceback；state.ready gap 391s（>300s）；uiautomator2 PID 3752720→3880791；服务进程/Appium 未重启；恢复后健康。
- 结论：**已有触发样本**。5s 有界 quit 的修复初现成效（reinit 35.1s 成功 vs 旧 151.8s attempt1 失败），但：`blocked_s` 127.316 > 90（超时预算未守住）、`dispatch_s` 222.278s（检测→派发长阻塞未消除）、`state.ready` gap 391s >300s（W4 命中）、`elapsed_s` 384.697s。**不可写「已修复/已彻底验证」**；来源混入巡检自身脚本争用【推断】。归入修复链复核。

### 3.2 M2（#603，`update_playback_info_cache` None 保护）

- 官方 C/B：`NoneType`=0、`does not support item assignment`=0、`Error updating playback info cache`=0、`Failed to get song info`=0、`Failed to get playback info`=0（实时 grep 至 20:40 亦 0）；`Traceback`=0。A=2/2/1/1/0 均 #601 10:23:06/10:25:47 历史。
- 结论：**未复发（当前构建签名全 0）；无触发样本 → 未验证**（无 `get_playback_info()=None` 触发）。

### 3.3 M3（#604，`diagnose_connection_error` 区分 W3C）

- 官方 C/B/复检：`无法连接到 Appium 服务器`=0、`Appium 会话诊断`=0、`设备/ADB 链路`=0、`初始化 Appium Remote Driver 失败`=0；A=4 均 #601 历史。复检 reinit 成功，无会话创建失败样本。
- 结论：**未复现 / 未验证（无会话创建失败样本）**。

### 3.4 W1–W4

| 编号 | 触发条件 | 官方 C/B | 复检窗口 | 本轮结论 |
|---|---|---|---|---|
| **W1** | `invite_user_to_seat` HTTP 90s Read timeout | C `HTTPConnectionPool`=0、`Read timed out`=0；A=2均 #600 00:55:12 | 无 | **未复现** |
| **W2** | `driver.request_timeout` WARNING（op=read，elapsed≈90s） | C/B=0；A=3 均旧构建 #600/#601 | **命中 1 条：20:18:16 `get_page_source` op=read elapsed_s=127.316**（events WARNING） | **命中（复检窗口；当前构建首个）**；非周期性；与巡检自身脚本争用重叠 [推断] |
| **W3** | 整点 Timer 延迟 >2 分钟 | C 12:00:01（3）/13:00:02（2）准点触发；13:41:54 `/timer stop` → 14:00–20:00 无触发；B=0 | 0 | **不适用（操作者停用，`timers_running:false`）**；不可写已修复 |
| **W4** | 无暂停 `state.ready` gap >300s | C max 103s、>300=0；B max 96s、>300=0 | **命中 1 段：391s（20:16:08→20:22:39，无暂停）** | **命中（复检窗口；与 W2 同一事件）**；来源归因同上 |

### 3.5 六项 P2（run61 #601 修复）复验

| 项 | 新 marker（当前构建 C） | 旧签名（当前构建 C） | 本轮结论 |
|---|---|---|---|
| **P2-A** 暂停/swipe 降级 | `Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0；无暂停 | `Error performing swipe`=0、`_perform_swipe`=0（A #600 历史） | **未复现 / 未验证（无触发样本）** |
| **P2-B** 邀请 stale 重试 | `点击邀请按钮失败，重新定位后重试一次`=0、`重试点击邀请按钮失败`=0；`StaleObjectException` C=0 | `未找到座位面板按钮` C 子串=2：1×W `_toggle:297` 展开（15:51:02）+1×`[D]_toggle:295` 收起（12:30:04，W=0）；A W=10 历史 | **未验证 retry 路径（无 stale 样本）；`收起` W→DEBUG 已验证；新增 `展开` W 1 次（事件驱动，见 #18/#19）** |
| **P2-C** 输入框入口重试 | **`cannot find input box entry after one retry, message not sent`=2（13:15:28、16:19:27，W）**；`runtime paused, message not sent`=0 | 旧 E `cannot find input box entry, might be in loading`=0；`input_box_entry...not found within 10s`=4（两事件各 2 次）；`message.dispatch.screen sent:false`=2（均 len 57） | **已复现（2 次，设计内降级并自愈）**；非成串；见 O2 |
| **P2-D** resume 重连重试 | `runtime paused, message not sent`=0；`Failed to switch to Soul app`=0（A=1 #600 22:40:14 历史）；官方 C `recovery.retry`=0 | 无 `switch_to_app` 样本；无暂停 | **未复现 / 未验证**；复检 `recovery.retry` 为 driver timeout 读重试，不是 resume 路径 |
| **P2-E** QQ 音乐搜索入口回退 | `Opened QQ Music search page via search box`=0、`Search entry not found on QQ Music home page`=0 | `Element search_entry`=0、`Failed to query music in playlist`=0（A=2 #599 21:00 历史）；`Playback started` C=5/B=1 | **未复现（首试成功）/ 未验证回退分支** |
| **P2-F** 补漏锚点归一 | `补漏锚点未找到`=0（A=1 #601 10:26:19 历史） | `达到最大滑动次数`=0（A=8 历史）；`chat_backfill` 43/43（B 18/18）平衡 | **未复现 / 未验证（无锚点丢失样本）** |

### 3.6 O1–O6 遗留观察项

| 编号 | 本轮结果 | 结论 |
|---|---|---|
| **O1** `avatar_card:670` E 是否复发/周期化 | C 仅 1 次（**12:30:01**，与 run64 同一事件）；12:30:01 后至 20:30 无新增；B=0、复检=0；无持续非就绪（仅 12:30:07 单拍 missing anchor）；伴随 `react_to_page` W 1 次；随后 12:30:09 `collapse_seats`/12:30:11 full rescan 自愈；无 Traceback/锁泄漏 | **未再复发（观察项维持，不升级）** |
| **O2** P2-C 新 marker 频率 | C=2（13:15:28、16:19:27）；`message.dispatch.screen sent:false` C=2（同两点，len 57）；相隔 3h04m，非成串；两次均在座位检查名片打开时发送屏幕消息→2×10s 等待→放弃；随后 press_back/collapse/释放锁并恢复（13:15:30/36/39；16:19:28/37）；无旧 E、无 Traceback、`runtime paused`=0 | **2 次样本；设计内降级；观察，暂不升级** |
| **O3** Timer 运营态 | 快照 1/2 `timers_running:false`；13:41:54 `/timer stop`（`command.result` success `功能已停止 @𝐎𝐫𝐞𝐨.！🍪`；`Timer manager stopped`）；无 `/timer start`；C `Triggering timer`=5（12:00/13:00 准点），B/复检=0 | **操作者停用；14:00–20:00 不适用；未代发 `/timer start`** |
| **O4** run59-P2-1 礼品跨批去重 | C `Gift received from user`=1（13:32:08 `𝐎𝐫𝐞𝐨.！🍪 → room_owner Joyer`）、`Enqueued thank-you`=1、13:32:16 `Entered message (attempt 1)`、13:32:18 `Own message skipped`；chat 13:32:08/13:32:18 各 1；B 无新 gift；no duplicate/echo | **单次样本通过；同款跨批/多批去重仍未验证** |
| **O5** 其它验证项 | ① `Element went stale before click` C=0（A=1 #601 10:27:25 历史）→ 未复现/未验证；② `#600 P2-B /admin 失败分支`：**拿到样本** 15:51:02（`close_profile_card:681 未能通过 ivClose 收起资料卡` W；async `dismiss_admin_confirm` 后未关；`你已经是管理员了`；`/seat 3` 随后失败；press_back×2 react_to_page W；15:51:09–16 chat_backfill 关闭聊天窗恢复）；`重新定位并重试一次`/`资料卡没有出现`=0；成功路径 13:13:42/14:41:46/16:19:28 正常；③ `#598` 10 分钟退避多轮：仍无多轮（复检 attempt_index=1 成功，无 retry_failed）→ 未复现/未验证；④ `run54 #1 AlreadyRoomAdmin`：**首当前构建样本 15:51:02** `/admin 1`（已是管理员）返回 `你已经是管理员了`（`admin.py:36`，success=false；A 另有 #601 11:14:39 历史）→ 已验证（属业务拒绝；伴随 UI 收尾失败见②，自愈）；⑤ `#596` markers（上座/上麦邀请/接受/seat_invite/mic_invite/invite_accept/auto_accept）C 全部 0（实时 grep 至 20:40）→ 未验证；⑥ 脚本化真机 E2E（#589/#592/#593/#587）未做 | 逐项如上；**部分拿到样本，其余未验证** |
| **O6** D 级与常规核对 | `play_mode_key drift` C/A=0；`Online users count mismatch` C=4（D 级：12:22:19、18:18:12、18:52:48、19:34:27；C_not_B 1、B 3）；`room_name_in_dialog` C=5（D 级：11:48:20 2s 未找到、12:00:13/12:10:33/13:00:12/13:43:08 找到；全 C_not_B）；`ui_lock` C 160/160、chat_backfill 43/43、end_held=0、over/under=0、LOCK_WE=22（全流程内持锁）、LOCK_C=35、TB_IN_LOCK=0；B 64/64、cbf 18/18、LOCK_WE=5；A 534/533（窗口边界）end_held=1、TB_IN_LOCK=1（10:23:06 历史 Traceback 持锁）；`_toggle` W C=1（15:51:02 展开）；`Application stopped`=0、`logger 设置完成`=2、`Traceback`=0；`:next` 正向样本 11:50:20→11:50:38（`正在添加 于梓贝-加州梦游 到待播列表 @晓风叙雨`、`Next Queue started by: 晓风叙雨`、11:53:09 emptied）；B `:play 王菲的暧昧` 16:34:42→16:35:07 success（`Playback started` B=1）；C `Playback started`=5、`Playback rejected`=1（13:00:16 歌曲保护，业务）、`Playback failed`=0；gift 去重见 O4 | 保持 D 级/无回归；`:next` 正向样本维持；gift 跨批未验证 |

### 3.7 Traceback 明细

- A=2：① `12-19 22:40:33` #600 `gesture_handler.py:294 _perform_swipe`（`Error performing swipe: Traceback ... InvalidElementStateException`）；② `12-20 10:23:06` #601 `modules/playback/broadcaster.py:60 update_playback_info_cache`（`TypeError: 'NoneType' object does not support item assignment`）。两者均为旧构建历史。
- B/C/复检 = **0**；当前构建无新发 Traceback。`StaleObjectException`/`StaleElementReferenceException` 未计入 Traceback（当前构建 A 有历史，#600/#601）。

### 3.8 新签名扫描（B/C + 复检）

| 时间/签名 | 级别 | 归因/定性 |
|---|---|---|
| `driver.request_timeout`（20:18:16，events） | WARNING | 当前构建首个；`get_page_source/read/127.316s` → 自动 reinit 成功；事件驱动非周期；与巡检分析脚本争用重叠 [推断] |
| `driver.reinit.start/ok`、`recovery.reinitialized/retry`（20:21:59–20:22:34） | INFO | 恢复成功（attempt 1，35.1s）；`dispatch_s=222.278`；无 error/failed |
| 15:50:36–15:51:07 簇（`No occupant seat 10`、`online_users_close`×2、`close_button`×2、`close_button_1`×2、`close_profile_card`、`_toggle 展开`、`react_to_page`×2） | W ×11 | 由 𝐎𝐫𝐞𝐨 用户返回座位检查 + `/admin 1`（已是管理员）+ `/seat 3` 触发；自愈（15:51:09–16 chat_backfill 关窗）；无 Traceback/ERROR/锁泄漏 |
| 16:19:16–16:20:25 簇（`input_box_entry`×2、P2-C、`close_button_1`、`No occupant seat 9`、`Failed to find greet button`） | W ×6 | 由 Chainer 进入座位检查 + `/admin 1` 成功；自愈（16:19:28 release、16:19:37 admin success、16:20:27 done）；无 Traceback/ERROR |
| P2-C `cannot find input box entry after one retry, message not sent`（13:15:28 与 16:19:27） | W ×2 | 设计内重试降级；见 O2 |
| `avatar_card` E（12:30:01） | E ×1 | 孤立自愈；见 O1 |

- B/C 无全新（归一化后此前未出现过的）主日志 W/E 签名；上述签名均在 A 历史或 run64 当前构建出现过。无匿名/未知归因。

---

## 4. issue 巡检结果（只读）

```text
# 2026-12-20 20:10:34 CST 本地只读（默认 active 账号 OutlierChainer；forchain 已登录但非 active；未切账号）
$ gh auth status        → OutlierChainer (Active: true) / forchain (Active: false)
$ gh api user --jq .login → OutlierChainer
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 --json ... → []
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json ... → []
$ gh pr list --repo forchain/UShareIPlay --state open --json ... → []
$ gh issue list --repo forchain/UShareIPlay --label ready-for-agent --state open --limit 50 --json ... → []
```

- **本轮纳入开发计划的 issue 清单：空**（分配给 forchain 且带 ready-for-agent 的 open issue = 0；open issue 总数 0；open PR 0）。本轮未切 gh 账号、未改/关/建 issue。
- 既有关闭项 #602/#603/#604 仍 CLOSED（run63 期间关闭，非本轮变化）。

---

## 5. 遗留项逐条结论（run64 §2.1 对照）

| 编号 | 本轮要验证的可观测点 | 官方 C/B 结果 | 复检窗口 | 结论（标注） |
|---|---|---|---|---|
| **M1** #602 | `driver.request_timeout`/`reinit.*`/`recovery.*`；`state.ready` >300s | 全 0；state.ready C max 103s、>300=0 | **timeout W 127.316s → reinit start/ok（35.1s）→ reinitialized（dispatch_s 222.278, elapsed 384.697）→ retry；gap 391s >300s** | **已有真实样本**；恢复成功但总阻塞仍长（blocked>90、dispatch_s 大、W4>300）；来源混入巡检脚本争用【推断】；**不可写已修复**，进修复链复核 |
| **M2** #603 | NoneType/item assignment/缓存错误/歌曲信息告警 | 全 0；Traceback 0 | 0 | **未复发 / 未验证（无触发样本）** |
| **M3** #604 | 诊断文案/初始化失败 | 全 0 | 0 | **未复现 / 未验证** |
| **W1** | HTTPConnectionPool / Read timed out | 0（A=2 历史） | 0 | **未复现** |
| **W2** | `driver.request_timeout` WARNING 计数/时间分布 | 0 | **1 条 @20:18:16（elapsed 127.316s，op=read）** | **命中（复检窗口，当前构建首个；非周期）**；来源存疑 [推断] |
| **W3** | 整点 Timer 延迟 >2 分钟 | 12:00/13:00 准点；13:41:54 操作者 stop 后 14–20 无触发 | 0 | **不适用（操作者停用）**，不得写已修复 |
| **W4** | 无暂停 `state.ready` gap >300s | C max 103s、>300=0；B max 96s | **391s（20:16:08→20:22:39，无暂停）** | **命中（与 W2 同一事件）**；来源存疑 [推断] |
| **P2-A** | swipe 降级 / 暂停 marker | 0；无暂停 | 0 | **未复现 / 未验证** |
| **P2-B** | 邀请 stale 重试 | retry marker=0；`_toggle 收起` DEBUG 已验证；`_toggle 展开` W 1 | — | **retry 未验证；新增 1 次 `_toggle 展开` W（事件驱动）** |
| **P2-C** | 输入框入口重试 marker | **2（13:15:28、16:19:27）+ sent:false 2** | — | **已复现 2 次（设计内降级、自愈、非成串）** |
| **P2-D** | resume 重连重试 | 0；无暂停 | — | **未复现 / 未验证** |
| **P2-E** | QQ 音乐 search_entry 回退 | 0；Playback started C5/B1 | — | **未复现（首试成功）/ 未验证回退** |
| **P2-F** | 补漏锚点归一 | 0；chat_backfill 43/43 | — | **未复现 / 未验证** |
| **O1** avatar_card E | 复发/周期化 | C=1（12:30:01，run64 已知） | 0 | **未再复发；观察** |
| **O2** P2-C 频率 | marker 与 sent:false | C=2 | — | **2 次样本；未成串；观察** |
| **O3** Timer 运营态 | timers_running/整点 | false；C 5 次触发仅 12/13；B 0 | 0 | **操作者停用，不适用** |
| **O4** 礼物跨批去重 | 单次/跨批 | C 13:32:08 单次、13:32:16 单次致谢，无回声；B 无新 gift | — | **单次通过；跨批未验证** |
| **O5** 其它验证项 | 见 §3.6 | `#600 P2-B /admin` 失败分支与 `AlreadyRoomAdmin` 获样本；stale click/退避多轮/#596/E2E 无样本 | — | **部分获样本；其余未验证** |
| **O6** D 级与常规 | 见 §3.6 | Online mismatch C4（D）；room_name C5（D）；锁 160/160、cbf 43/43、TB_IN_LOCK 0；`:next` 正向 11:50；gift 单次 | — | **保持 D 级 / 无回归** |

---

## 6. 问题分级与必修项清单

### 6.1 分级

- **P0**：无（进程全程存活，无 `Application stopped`）。
- **P1**：无（复检窗口 20:16–20:22 无用户命令；recovery 自愈；恢复后服务健康；其它期间命令仅既有业务拒绝）。
- **必修（进入修复链）**：**1 项**（M1/W2/W4 复检窗口事件）。
- **观察项（不升级）**：
  1. `avatar_card:670` E（12:30:01，孤立自愈，仅 run64 同一事件，无复发）；
  2. P2-C 2 次（13:15:28、16:19:27，设计内 2×10s 重试降级、sent:false、自愈、未成串）；
  3. 15:50:36–15:51:07 事件簇（`/admin` 已是管理员 → 资料卡/抽屉关闭失败 W×6 + `close_profile_card` W；随后 `/seat 3` `_toggle 展开` W + `座位面板展开失败：面板按钮不可用`、`你已经是管理员了`；press_back×2 后 chat_backfill 关窗恢复）；
  4. 16:19:16–16:20:25 事件簇（Chainer 进入座位检查 + P2-C + `No occupant seat 9` + greet 缺失；`/admin 1`/`/recommend off` 成功；96s ready gap）；
  5. D 级：Online users count mismatch C4（12:22:19、18:18:12、18:52:48、19:34:27）、room_name_in_dialog C5；
  6. Timer 操作者停用（`timers_running:false`）。

### 6.2 必修项清单（判定 A）

| # | 现象（已证实，时间/CST） | 根因文件:行 | 建议修复范围 |
|---:|---|---|---|
| 1 | **M1/W2/W4 复检窗口事件（当前构建 c0b9bfb）**：20:18:16 `driver.request_timeout` WARNING（`get_page_source/op=read/elapsed_s=127.316` > `http_timeout: 90`）→ 20:21:59 `reinit.start`（attempt_index=1）→ 20:22:34 `reinit.ok`（35,102ms）→ `recovery.reinitialized`（retry=true, blocked_s=127.316, **dispatch_s=222.278**, elapsed_s=384.697）→ `recovery.retry`；`state.ready` gap **391s**（20:16:08→20:22:39，无暂停）；uiautomator2 PID 3752720→3880791（20:22:19）；无 error/failed/Traceback；恢复后健康 | **`src/ushareiplay/adapters/outbound/appium/driver_decorator.py:55-76`**（`detected_at` → `emit(driver.request_timeout)` → `dispatch_s` → `reinitialize_driver`；`dispatch_s=222.278s` 全部落在此段；`blocked_s=127.316s` 由 `call_started_at` 起算）<br>**`src/ushareiplay/bootstrap/container.py:157-189`**（`APPIUM_HTTP_TIMEOUT_SECONDS=90`、`_bounded_http_pool_args(timeout)` total/connect/read=90、`retries=False`；实际 `elapsed/blocked=127.316s` 超预算 37.3s）<br>**`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:104-161, 177-192`**（`_quit_bounded` 5s；本次 reinit 35.1s 成功）<br>**巡检自身工具（非产品代码）**：本轮 `run65_an.py` 误扫 1,441 个 `artifacts/2026*` 目录并把 events 累积入内存（约 20:13–20:22，Ctrl-C 终止）；run63 §5 同类假设 | ① 先隔离复核：确认 127.3s/222.3s/391s 与巡检自身资源争用的因果关系（主机监控/无干扰复测）；巡检/分析脚本限定只读 5 个相关 run 目录，禁止全量 artifacts 扫描。<br>② 产品侧：审查并收紧 `driver_decorator.py` 的超时检测→reinit 派发路径（`Observability.emit` 同步日志写不得阻塞恢复派发；当前 `dispatch_s` 阶段无上界）；使恢复派发具备可观测/有界机制（如先派发/异步入队后再写事件，或增加 watchdog），并确保 `blocked_s ≤ http_timeout`（排查 `total=90` 在慢源/外部停顿下为何被放大到 127.3s）。<br>③ 复核 `driver_lifecycle.py` 的 `_quit_bounded`（35.1s 成功路径保留）与 `recovery.*` 语义；补回归测试覆盖“timeout→派发上界”“慢/分片读超时”“emit 慢时仍按时派发 reinit”。<br>④ 明确验收：`state.ready` 无暂停 gap <300s（对 B2/L1 当前样本 391s 须压回阈值内）、`recovery.reinitialized.elapsed_s` 有界、`dispatch_s` 显著有界、无 `recovery.failed`/Traceback。 |

- 说明：15:50 / 16:19 两个 W 簇与 `AlreadyRoomAdmin`/`/admin` 失败分支样本均属事件驱动、自愈、无 Traceback/ERROR/锁泄漏，**不列为必修**；若修复阶段有余力可按观察项评估 `/admin` 已管理员路径的 UI 收尾（避免后续 `/seat` 受影响），但非本轮触发条件。
- 备注：判定 A 主要依据 W2/W4 命中 + M1 样本呈现的服务行为异常（391s 无暂停就绪空窗、384.7s 恢复链）；若修复链调查确认 127.3s/222.3s 完全由巡检自身资源争用造成且排除后无产品缺陷，可如实收敛为运维/工具纪律项（本次根因**未证实**，不能预先宣称）。

---

## 7. 判定与下一阶段指令

### 7.1 判定：**A（进入修复链）**

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/轮询驱动 W/E | **不成立**：C 27 条 W/E 全为 7 个事件驱动簇；events C/B NON-INFO=0；无固定间隔 | §2.3 |
| ② Traceback 增长 / 当前构建新发 Traceback | **不成立**：C/B/复检=0（A=2 均旧构建） | §3.7 |
| ③ 可复现功能缺陷或服务行为异常 | **成立（需归因复核）**：复检窗口当前构建 driver.request_timeout WARNING（127.316s）→ 恢复链 384.7s、dispatch_s 222.3s、`state.ready` gap 391s（无暂停）；与 run63 修复目标（总预算/间隔有界）不符；但时间与巡检自身分析脚本争用重叠【推断】 | §2.5/§3.1 |
| ④ 需要修的 open issue（含 ready-for-agent） | **不成立**：4 条 issue + PR 查询均 `[]` | §4 |
| ⑤ 服务进程健康但行为异常 | **成立**：进程/Appium/adb 健康（无重启/无人工恢复），但出现 391s 无暂停就绪空窗与恢复链长耗时 | §2.5 |

**结论：本轮判定 A（进入修复链）**。关键前提必须随修复任务传递：**该样本与 root 巡检自身误扫 1,441 artifacts 的分析脚本重叠（推断原因，未证实）**；修复阶段须先隔离复核，避免把巡检工具争用误判为产品缺陷，同时按 §6.2 对 `driver_decorator.py:55-76` / `container.py:157-189` 的恢复链做有界化审查与回归测试。除该必修项外，其余均为观察项。

### 7.2 下一轮关注点

1. **M1/W2/W4 复核**：复测（无巡检重负载）是否仍出现 `driver.request_timeout`→reinit、`dispatch_s` 大、`blocked_s>90`、`state.ready` gap >300s；检查修复后的超时预算与派发路径是否受限；更新 `driver_decorator.py`/`container.py` 的观测与测试。
2. **Timer 运营态**：`timers_running` 是否仍 false（操作者 13:41:54 stop）；如操作者 `/timer start`，核对 21:00（及后续整点）触发与命令 success；W3 继续不代发。
3. **`avatar_card` E / P2-C**：O1 是否复发；O2 第 3 次及频率；若成串/伴随未发送消息或持续非就绪再升级。
4. **15:51 `/admin` 已是管理员 + 资料卡/抽屉关闭失败路径**：是否复发；是否导致后续 `/seat` 命令失败；观察 `_toggle 展开` W 与 `close_profile_card` W。
5. **未验证项**：M2/M3 触发样本（playback None、会话创建失败）；W1；P2-A/B/D/E/F；run59-P2-1 跨批去重、run59-P2-2、#600 P2-A/B 失败路径、#598 退避多轮、#596 markers、脚本化真机 E2E（#589/#592/#593/#587）。
6. **D 级/常规**：Online mismatch（D）、room_name_in_dialog（D）、`ui_lock`/`chat_backfill` 锁平衡、`_toggle` W、`:next`/`:play` 正向样本、`Playback rejected` 业务保护、`Application stopped`=0、`logger 设置完成`=2、Traceback=0。
7. **巡检纪律**：**后续分析脚本必须限制 artifact 扫描到当前 5 个相关 run 目录**（本轮误扫 1,441 目录导致主机资源争用疑点）；不向服务/Appium/tail/sqlite 面板注入；不寻找 `logs/status.json`（以 artifacts status 为准）；保留远端遗留物与 `/tmp/run6x_*` 历史文件。

---

## 8. 本轮量化总结与命令

- 官方（终点 20:11:59）：A 24h n=10231 W129/E10/TB2；B n=957 W6/E0/TB0；C n=2677 W26/E1/TB0；C_not_B n=1720 W20/E1/TB0；events A 118,188（WARNING7/ERROR8 均旧构建）、B 23,160 全 INFO、C 47,460 全 INFO、C_not_B 24,300 全 INFO。
- 复检窗口 20:11:59→20:30:12（1,093s）：events +319（47,460→47,779，WARNING 1/ERROR 0）；`driver.request_timeout` 1（127.316s）→ `reinit.start` 1 → `reinit.ok` 1（35.1s）→ `recovery.reinitialized` 1（dispatch_s 222.278, elapsed 384.697）→ `recovery.retry` 1；`state.ready` gap 391s（无暂停）>300=1；`_on_driver_reinit` 1；无 error/failed/Traceback；uiautomator2 PID 3752720→3880791；服务/Appium PIDs 未变。
- 官方 C 段命令 36（29 success + 7 fail）；screen 34（32 true/2 false）；锁 C 160/160、cbf 43/43；Timer stopped；无保留 issue/PR。
- 本轮执行命令：本地只读（date/git/gh 查询）；远端仅 `herdr pane list/read/run/process-info/wait-output`（+披露的 `pane get` 1 次、`pane send-keys ctrl+c` 2 次用于中止自建临时进程）；脚本与输出均为 `/tmp/run65_*`；未改远端源码/配置/遗留物；未 `git add`/`commit`/`push`；本地仅新增 `docs/patrol/run65-health-report.md` 与本报告。

---

> 报告结束：run65 判定 **A（进入修复链；附归因前提）**。官方窗口当前构建 C W=26/E=1/TB=0、events 47,460 全 INFO、无周期性 W/E、无 Traceback、无 open issue；复检窗口（20:11:59→20:30:12）当前构建首个真实 driver 恢复样本：`driver.request_timeout` WARNING 127.316s → reinit 35.1s 成功 → `recovery.reinitialized`（dispatch_s 222.278s, elapsed 384.697s）→ `state.ready` gap 391s（无暂停，W2/W4 命中）；该窗口与本轮 root 巡检误扫 1,441 artifacts 的自建分析脚本时间完全重叠（推断来源，未证实；run63 §5 同类假设）。必修项：恢复链 `driver_decorator.py:55-76` / `container.py:157-189` 的派发与超时预算有界化 + 隔离复核巡检自身争用；其余为观察项（avatar_card 未复发、P2-C 2 次设计内降级、15:51 `/admin` 已管理员失败分支样本自愈等）。无纳入开发计划 issue。
