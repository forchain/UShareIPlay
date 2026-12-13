# run30 巡检报告（24h 日志复核 + #582 评估）

- 主控 task：`task_16bb925e6ba0`；dispatch：`ctx_2d585624e392`；轮次：run30。
- 时间基准：远端 `2026-12-13 21:38:05 CST`（`date +%Z` = `CST`，UTC+08:00）；健康快照见 [run30-health-report.md](./run30-health-report.md)。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-12 21:38:05 → 2026-12-13 21:38:05 CST`（实际首末记录 `12-12 21:38:23 → 12-13 21:37:42`）。
  - **段 B｜当前构建段**：`2026-12-13 19:57:47`（#581 部署新进程首行）`→ 21:37:42 CST`（约 1h40m）。
  - **段 B′｜上一构建段（主基线）**：`2026-12-13 01:29:27 → 16:35:01 CST`，即 `d3e8feb`（run25 #580）构建的完整运行段（约 15h05m，TB=0）。与 run29 的 B′ 完全同窗口。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 远端仓库 HEAD：`cf8fed78`（`fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)`，`12-13 15:59:14`）；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；正则 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\](.*)$`（UShareIPlay 日志 `]` 后无空格；`chat.log` 有空格）。分档沿用【已证实】/【推断】/【未验证】。
- 日志路径：仓库内 `logs/` 是空目录，实际日志在 `../logs`（`/home/tony/github.com/forchain/logs`），详见健康报告 §5。
- 分析脚本（远端 `/tmp`，只读）：`/tmp/an30.py`（段 A/B/B′ 分布与签名）、`/tmp/an30b.py`（B/B′ 的 W/E 明细与时间分布）、`/tmp/per30.py`（按文件分布）、`/tmp/chat30.py`（chat 重复与回声）。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=5398，D=1982 / I=3141 / **W=130 / E=75** / C=70，`Traceback`=17。高位 W/E 集中在 12-13 00:11–00:34 的旧构建 P1 死循环（14 条 TB）与 23:06 / 16:35 的 adbExec 崩溃；其余为事件驱动的单次告警。 |
| 段 B｜当前构建（#581，1h40m） | n=787，D=263 / I=446 / **W=32 / E=7** / C=39，`Traceback`=3。**无可复现的周期性签名**；W/E 全部可逐条对上操作员动作或单次 UI 事件。 |
| 段 B′｜上一构建（#580，15h05m） | n=3350，D=1260 / I=2048 / **W=18 / E=5** / C=19，`Traceback`=**0**（与 run29 完全一致）。 |
| **新的周期性 WARNING / ERROR** | **没有**【已证实】。B 中重复签名（`react_to_page`×5、`verify_focus`×2、`heat_exchange_entry`×2、`input_box_entry`/`send_message`×2）间隔分别为 9s/50s/708s/767s、1516s、10s、14s，均为事件驱动/重试对，不是固定周期。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：B′ 全 0；B 仅 20:00:31 的 O8 同型事件（`座位面板按钮不在页面` D + `_toggle` W），无循环；旧 P1 的 28/14/14 条 E 全部在 #580 部署前。 |
| P2（Appium `adbExec` 超时） | **B 段未复发**；A 段 12-12 23:06（20s，3 次）与 12-13 16:34:58/16:35:00（60s，2 次）为已知外部 adb/Tailscale 链路事件，非周期。 |
| P3 / run24 两条 / #576 / #577 | **全部保持**【已证实】：B 中 P3 仅 D 级 ×2，`room_name_in_dialog` 仅 D 级 ×4，`play_mode_key drift` W×1（21:12:37），`Error getting song/singer text` / `Playing indicator invisible` 均 0。 |
| O8（accompany_user 座位 StaleElement） | **复现 1 次**（20:00:31，与 run29 同一个 `!stop` + UI 重绘事件），单次、事件驱动、非 #581 回归。 |
| chat 重复 | A：254 条 / 去重 191 / 重复对 63（24.8%），严格回声 5 组（全部早于 #581 部署）；B：29 条 / 23 去重 / 6 对（20.7%），其中 **21:34:14–16 有 6 条系统公告各落盘两次**（新观察 N3，机制待定）。 |
| **#582 评估** | **真缺陷，进入本轮修复链**【已证实现象 + 代码定位】。三层根因：①控制台输入只在主循环顶部入队，被长事件批次饿住（实测 3m54s，一轮约 7m33s）；②命令队列 FIFO 队头阻塞（再等 2m26s）；③缺少步骤级检查点，普通命令没有 `!stop` 那样的即时旁路。修复方案含输入检查点、长流程 abort、待发动作 deferred（不落库）与 operator 优先。 |
| **修复链判定** | **需要修复**，范围仅 #582（含单元测试与远端验收）。P1/P2/P3/run24/#576/#577/O8 均**不修复**；N3 另开 issue 跟踪，不并入本轮。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）**= 真问题，即使只是 WARNING。孤立、事件驱动、每次自愈的告警 = 观察项，必须给出理由与历史速率对照。
- 段 A 是滚动 24h，包含旧构建（#580 部署前）的历史。**段 B/B′ 才是判断修复保持与新问题的依据**。
- 签名归一化：数字替换为 `N`；仅在 `W/E/C` 上聚合（D 级探针单独说明）。
- chat 重复对口径：**同一文本相邻两次出现**（k 次出现记 k−1 对），与 run26–run29 一致；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2`、`t2 − R ≤ 90s` 且 `dt > 0`。
- 本次额外修正：run29 的按文件统计在 `]` 后空格上曾出错；本轮对 UShareIPlay（无空格）与 chat（有空格）使用两套正则，数字均已复核。

---

## 2. 段 A｜24h 全窗口

### 2.1 按文件分布（合计 5398 条）

| 文件 | 记录 | D | I | W | E | C | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay.log`（当前） | 787 | 263 | 446 | 32 | 7 | 39 | 19:57:47→21:37:42 |
| `UShareIPlay_2026-12-13_01-26-17.log` | 1165 | 450 | 567 | 79 | 63 | 6 | 21:38:23→01:26:17 |
| `UShareIPlay_2026-12-13_16-08-04.log` | 3216 | 1235 | 1941 | 18 | 3 | 19 | 01:29:27→16:08:04 |
| `UShareIPlay_2026-12-13_16-35-01.log` | 134 | 25 | 107 | 0 | 2 | 0 | 16:08:45→16:35:01 |
| `UShareIPlay_2026-12-13_19-57-06.log` | 96 | 9 | 80 | 1 | 0 | 6 | 19:54:07→19:57:06 |
| **合计** | **5398** | **1982** | **3141** | **130** | **75** | **70** | — |

- `Traceback` 17 条：14 条在 `00:11:45–00:33:57`（旧构建 P1 `expand_rescan_and_collapse` 栈），1 条 `20:00:31`（O8 座位 StaleElement），1 条 `20:46:53`（`find_owner_seat`，重建房时），1 条 `21:05:55`（`_perform_swipe`，W3C actions 失败）。
- 与 run29 段 A（n=5636、W109/E71/TB16）量级一致；窗口整体后移约 1.5 小时，旧构建 P1 段仍留在窗口内。

### 2.2 段 A 的可用性事件（【已证实】）

```text
12-12 23:07:42 Application stopped                         （旧构建 20s adbExec 超时后退出）
12-13 00:10:28 logger 设置完成（启动）
12-13 01:29:27 logger 设置完成（启动，#580 部署）
12-13 16:08:45 logger 设置完成（启动，同 #580 代码）
12-13 16:35:01 Application stopped                         （60s adbExec 仍超时后退出）
12-13 19:54:07 logger 设置完成（启动，人工）
12-13 19:56:32 paused: True / 19:56:35 paused: False        （控制台 !stop 往返）
12-13 19:57:06 Application stopped                         （人工 Ctrl+C）
12-13 19:57:47 logger 设置完成（启动，#581 部署）
12-13 20:00:12 paused: True                                （run29 结束时的 !stop）
12-13 20:45:16 paused: False                               （恢复）
12-13 20:46:58 paused: True → 20:58:15 paused: False        （再次暂停/恢复）
12-13 21:01:27 paused: True → 21:01:30 paused: False
12-13 21:21:46 paused: True → 21:21:50 paused: False
```

- `Application stopped` 3 次（23:07、16:35、19:57）；两段停机空档：`23:07:42→00:10:28` = **3766s（63min）**，`16:35:01→19:54:07` = **11946s（3h19m）**。
- 本轮窗口内的 `!stop` 往返均为**暂停**，不是停机；当前为运行态（详见健康报告 §3）。任务背景所称 `20:21:32 !start` 在日志中不存在，实际恢复时间为 `20:45:16`。

### 2.3 段 A 的 W/E 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 首末时间 | 归属 |
|---|---|---:|---|---|
| `wait_for_any_element: ['party_setting_title','party_setting_button'] 超时` | E | 28 | 00:11:55–00:34:20 | **旧构建 P1 死循环** |
| `react_to_page: No events triggered, pressed back` | W | 23 | 12-12 22:54:45–12-13 21:11:32 | 旧 P1 下游 + 当前事件 |
| `_toggle: 未找到座位面板按钮` | W | 17 | 22:54:43–20:00:31 | 旧 P1 下游 + O8 |
| `avatar_card: … tapping the avatar did not open a seat card` | E | 14 | 00:11:44–00:33:57 | **旧 P1 根因** |
| `expand_rescan_and_collapse: Error … Traceback` | E | 14 | 00:11:45–00:33:57 | **旧 P1** |
| `wait_for_element_clickable: party_setting_button …` | W | 14 | 00:12:12–00:34:25 | 旧 P1 下游 |
| `ensure_synced_on_return: Room profile not grounded` | W | 14 | 00:12:14–00:34:28 | 旧 P1 下游 |
| `drawer_session: … 打不开在线用户抽屉` | W | 14 | 00:12:15–00:34:29 | 旧 P1 下游 |
| `wait_for_element_clickable: close_button_1 …` | W | 11 | 01:10:19–16:02:26 | 既有弹窗兜底（事件驱动） |
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | 5 | 23:06:59/21/41（20s）；16:34:58/35:00（60s） | **P2（外部 adb 链路）** |

- 上表高位 E/W **全部落在 #580 部署（01:29:27）之前**；B/B′ 中这些签名均不再成环（见 §3/§4）。
- 单次 E/W：`find_owner_seat`（20:46:53）、`_perform_swipe`（21:05:55）、`handle risk element floating_entry`（20:59:03）、`query_music`（20:47:02）、`accompany_user`（20:00:31）、`avatar_card` 新变体（21:19:11）、`heat_exchange_entry`（21:10:28/38）等，详见 §3.3。

### 2.4 段 A 的 gaps>300s（前 10）

| 区间 | 间隔 | 归因 |
|---|---:|---|
| 16:35:01 → 19:54:07 | **11946s** | 60s adbExec 超时后退出，人工恢复前停机 |
| 23:07:42 → 00:10:28 | **3766s** | 20s adbExec 超时后退出，人工恢复前停机 |
| 20:00:35 → 20:45:16 | **2681s** | 控制台 `!stop` 暂停（非停机） |
| 16:24:37 → 16:34:58 | 621s | 停机前低活跃静默 |
| 20:47:06 → 20:57:19 | 613s | 控制台 `!stop` 暂停 |
| 06:21:08 → 06:30:53 | 585s | 清晨低活跃 / 长曲目 |
| 22:57:56 → 23:06:59 | 543s | 停机前静默 |
| 12:50:45 → 12:58:50 | 485s | 长曲目间隔 |
| 12:42:51 → 12:50:45 | 474s | 长曲目间隔 |
| 03:26:51 → 03:34:26 | 455s | 清晨低活跃 |

- 其余 303–455s 与 run27/28/29 同型（清晨/上午低活跃与长曲目），非停摆。

---

## 3. 段 B｜当前构建（#581，19:57:47 → 21:37:42，约 1h40m）

```text
n=787 D=263 I=446 W=32 E=7 C=39 Traceback=3
```

### 3.1 可用性

- `logger 设置完成` 仅 19:57:47 一次（同一进程）；`Application stopped` 0 次；无 `uncaughtException`。
- 期间只有控制台 `!stop` 暂停/恢复（20:00:12 / 20:45:16 / 20:46:58 / 20:58:15 / 21:01:27 / 21:01:30 / 21:21:46 / 21:21:50），进程未重启。
- 20:46:25 `try_enter_existing_party: 派对关闭了`，随后 `_after_party_created`（20:46:53）→ **房间被重建**，属业务事件，不是进程重启；这也解释 20:46–20:47 的一簇告警。

### 3.2 段 B 的 W/E 重复签名（count≥2）

| 签名 | 级别 | 次数 | 时间戳 | 判定 |
|---|---|---:|---|---|
| `react_to_page: No events triggered, pressed back` | W | 5 | 20:45:58、20:46:07、20:46:57、20:58:45、21:11:32 | 事件驱动：恢复运行后的未知页、建房、`/info` 导航；间隔 9s/50s/708s/767s，**非周期** |
| `verify_focus_consistency: Rescan is not self-consistent` | W | 2 | 21:04:30、21:29:46 | 座位快照与专注人数瞬时背离，10s 重扫自愈；间隔 1516s，**非周期** |
| `wait_for_element: heat_exchange_entry … not found(10s)` | W | 2 | 21:10:28、21:10:38 | 同一次「打开热力兑换入口」的双次重试，10s 一对 |
| `open_heat_exchange_entry: Heat exchange entry not found` | W | 2 | 21:10:28、21:10:38 | 同上 |
| `wait_for_element_clickable: input_box_entry … not found(10s)` | W | 2 | 21:11:06、21:11:20 | 同一次发消息的两次尝试，14s 一对 |
| `send_message: cannot find input box entry` | E | 2 | 21:11:06、21:11:20 | 同上；后续发送成功 |

> 结论：**段 B 没有「反复 + 固定周期」的签名**。最大重复数 5 的 `react_to_page` 中位间隔 379s，且每条都能对上操作员动作；`verify_focus` 间隔 25min；其余都是单次事件的重试对（10s/14s）。

### 3.3 段 B 的 7 条 E（逐条定性）

| 时间 | 级别 | 原文（首行） | 定性 |
|---|---|---|---|
| 20:00:31 | E | `accompany_user: Error accompanying user: Traceback` | **O8**：`command:seat` 执行中操作员 `!stop` + UI 重绘，`_desk_bounds` 读 `location` 命中 StaleElement；单次，预存签名（12-12 20:47:11 已出现），非 #581 回归 |
| 20:46:53 | E | `find_owner_seat: Error finding seat: Traceback` | 重建房后找房主座位，`_desk_bounds` 同样命中 StaleElement；单次事件驱动，随后 `_after_party_created` 继续 |
| 20:47:02 | E | `query_music: failed to find search box` | 22s 前（20:46:58）操作员 `!stop`，UI wait 被暂停短路（同秒 W 明确写 `skipped … runtime paused by !stop`），`/playlist` 被 `drain:151` 取消；非缺陷 |
| 20:59:03 | E | `handle: Error processing risk element floating_entry: … background does not exist in DOM anymore` | 恢复运行后风控浮层已消失的 StaleElement；单次，事件驱动 |
| 21:05:55 | E | `_perform_swipe: Error performing swipe: Traceback` | Appium `InvalidElementStateException: Unable to perform W3C actions`，同秒 `sweep:352 滑动失败，终止:message_content`；单次，滚动聊天区失败后终止该轮 |
| 21:11:06 | E | `send_message: cannot find input box entry` | UI 瞬态；与 21:11:20 成对，后续发送成功 |
| 21:11:20 | E | `send_message: cannot find input box entry` | 同上 |

> `Traceback`=3 对应 20:00:31 / 20:46:53 / 21:05:55，**没有任何一条是周期性或多轮重复**。

### 3.4 段 B 的其余 W（32 条中的事件簇）

| 时间簇 | 条数 | 内容 | 触发源 |
|---|---:|---|---|
| 20:00:31 | 1 | `_toggle: 未找到座位面板按钮` | O8 同一事件 |
| 20:45:58–20:47:02 | 12 | `react_to_page`×3、`try_enter_existing_party 派对关闭了`、`_after_party_created`、`wait_for_any_element skipped`、`navigate_to_element`、`wait_for_element_clickable skipped(search_box)`、`_playlist_enter`、`execute Playback failed`、`execute retrying`、`drain cancelled by !stop` | 恢复运行 + 重建房 + 中途 `!stop` |
| 20:58:45 | 1 | `react_to_page` | 恢复运行后的未知页 |
| 21:04:30 | 1 | `verify_focus_consistency` | 座位快照背离 |
| 21:05:55 | 1 | `sweep:352 滑动失败，终止:message_content` | 伴随 `_perform_swipe` E |
| 21:07:18 | 2 | `_handle_occupied_seat: No occupant for seat 9`、`Failed to find greet button` | Chainer 进房（21:06:32）后的座位检查 |
| 21:10:13 | 1 | `wait_for_element_clickable: Stale element party_setting_close` | 弹窗关闭时的 UI 瞬态 |
| 21:10:28/38 | 4 | `heat_exchange_entry` ×2 + `open_heat_exchange_entry` ×2 | 同一次热力入口尝试的双次重试 |
| 21:11:06/20 | 2 | `input_box_entry not found(10s)` ×2 | 与 E 成对 |
| 21:11:32 | 1 | `react_to_page` | `/info` 后的导航 |
| 21:12:37 | 1 | `play_mode_key drift recorded=list, detected=random` | 播放模式 UI 漂移，单次 |
| 21:19:11 | 1 | `avatar_card: Seat 9: seat card is on screen but the nickname had not rendered within 4.0s` | `/skip` 后座位卡昵称渲染超时；**新变体**（旧 P1 是“tapping avatar did not open a seat card”），单次 |
| 21:21:44 | 1 | `sweep:376 达到最大滑动次数，未找到 message_content` | 滚动聊天区未命中；单次 |
| 21:29:43/44/46 | 3 | `apply_probe_result: Seat 9 popup identifies 'Outlier'…`、`_apply_snapshot: Seat 10 residual render…`、`verify_focus_consistency` | 一次座位重扫的归位过程；10s 重扫自愈 |

**没有任何固定间隔的重复组**；全部是「一次业务事件 → 一组伴随日志」。

---

## 4. 段 B′｜上一构建（#580，15h05m）

窗口 `12-13 01:29:27 → 16:35:01`，与 run29 的 B′ **完全同窗口**，结果逐项复现：

```text
n=3350 D=1260 I=2048 W=18 E=5 C=19 Traceback=0
```

- 18 条 W / 5 条 E 的逐条明细与 run29 巡检报告 §4.1 完全一致（`close_button_1` 兜底 ×10、`No occupant for seat 10` ×3、`already in seat 10` ×1、`verify_focus` ×1、`input_box`/`send_message` 各 ×2、`play_mode_key drift` ×1、`_init_driver` ×2），全部事件驱动，`Traceback`=0。
- 因 B′ 与 run29 同窗口，本报告不再重复抄录 23 条明细；**本轮新增信息全部来自段 B**。

---

## 5. chat 日志复核

数据来源：`chat.log` 及其轮转文件（按 mtime 过滤，记录按时间戳裁剪）；release 时间戳取自 `UShareIPlay*.log` 的 `[ui_lock] released: chat_backfill`。

### 5.1 段 A｜24h

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 254 / 191 / **63** |
| 重复率 | **24.8%**（63 / 254） |
| 间隔分布 | dt=0 **9**；0<dt≤60 1；60<dt≤300 10；300<dt≤600 4；>600 39 |
| 严格规则命中 | 6 组（逐条核对后 **5 组为真**，全部早于 #581 部署；第 6 组为长间隔误报） |

**5 组真实跨路径回声（全部在 #581 部署之前）**：

| t1 | t2 | release | t2−release | dt | 文本 |
|---|---|---|---:|---:|---|
| 11:01:28 | 11:03:22 | 11:03:20 | 2s | 114s | `souler[Joyer]说：Updating topic to Western Music` |
| 11:01:37 | 11:03:22 | 11:03:20 | 2s | 105s | `兴趣主题已更换为「Western Music」` |
| 12:10:36 | 12:14:58 | 12:14:56 | 2s | 262s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 12:14:58 | 12:18:48 | 12:18:47 | 1s | 230s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 15:03:25 | 15:23:20 | 15:23:18 | 2s | 1195s | `souler[Joyer]说：标题已更新为: 红心雷达` |

- 与 run29 的 5 组完全相同；**部署后段 B 无此类回声**，但样本仍不足，`#581` 生产效果维持【未验证】。
- 规则误报 1 组：`01:43:57 → 21:06:32`（同一入场通知，dt≈19h）；虽有一个 release 落在区间内，但 19 小时不可能是同一次窗口重排，已排除。

**高频重复（真实业务，非回声）**：

```text
x9  进来好久了，邀请我上麦吧            12-12 22:53:05 .. 12-13 16:03:39
x6  𝐎𝐫𝐞𝐨.！🍪坐着火箭来啦              12-12 22:53:14 .. 12-13 11:36:49
x6  𝐎𝐫𝐞𝐨.！🍪成为了管理员              12-12 22:55:22 .. 12-13 12:17:39
x4  souler[Joyer]说：Welcome 𝐎𝐫𝐞𝐨.！🍪! 12-12 22:55:01 .. 12-13 11:39:24
x4  游乐场中奖公告（南宫春水）           12-13 01:27:05 .. 01:30:28
x4  souler[Joyer]说：糖糖，欢迎回家      12-13 08:44:05 .. 16:04:03
```

### 5.2 段 B｜当前构建

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 29 / 23 / **6** |
| 重复率 | **20.7%**（6 / 29） |
| 间隔分布 | dt=0 **5**；0<dt≤60 1 |
| 严格回声 | **0** |

**但 21:34 出现一次「同批公告重复落盘」突发（N3）**：

| 文本（去重） | t1 | t2 | dt |
|---|---|---|---:|
| `【心动糖果铺】恭喜「攸」…227821soul币…` | 21:34:14 | 21:34:16 | 2s |
| `【心动糖果铺】恭喜「多拉 𝓐 温」…73931…` | 21:34:16 | 21:34:16 | 0s |
| `【心动糖果铺】恭喜「梓  墨」…33530…` | 21:34:16 | 21:34:16 | 0s |
| `哇塞，恭喜“-帕美Panamera”…78888…` | 21:34:16 | 21:34:16 | 0s |
| `【心动糖果铺】恭喜「陈 长 安」…20197…` | 21:34:16 | 21:34:16 | 0s |
| `【心动糖果铺】恭喜「初 代 酱 酱」…52464…` | 21:34:16 | 21:34:16 | 0s |

- **【已证实】**：6 条系统公告在 `chat.log` 中各出现两次（含续行 `快去看看>>` / `速去沾沾喜气>>`），全部落在 `21:33:32–21:34:16` 的唯一一次 `chat_backfill` 会话内。
- **【推断】**：`process_missed_messages`（`message_manager.py:528`）在补漏扫描结束后以 `from_backfill=True` 再派发；`_scan_missed_history` 的 `known_chats = set(self._backfilled)` 是扫描期快照（`message_manager.py:597-599`），扫描期间由实时路径记账的行可能不在其中；而 `_is_own_or_system_echo` 只在 `not from_backfill` 时生效（`message_manager.py:354`），补漏路径没有对称的回声检查。也可能是屏幕层同一公告被渲染两次（代码注释明确允许同扫同文本为真实两条），**需受控复现才能定论**。
- **非周期性**：单次突发，由一次 backfill 触发，不构成周期性 WARNING/ERROR。

### 5.3 chat 结论

- 段 A 的 5 组回声全部早于 #581；段 B 无 90s 内的严格回声。
- 21:34 的同秒重复是**新观察 N3**，与 #582 不同域，建议另开 issue 跟踪（先做受控复现，区分「补漏重派发」与「屏幕重复渲染」），不并入本轮修复链。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环

- **【已证实】未回退**：B′ 15h05m 内 `座位面板按钮不在页面`=0、`avatar_card` 旧变体=0、`_toggle`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0。
- 段 B 仅 20:00:31 出现 1 次 `座位面板按钮不在页面`（D）+ `_toggle`（W），与 run29 O8 同一个 `!stop` + UI 重绘事件；`avatar_card` 在 21:19:11 出现的是**新变体 W**（昵称 4s 未渲染），单次、非循环。
- 段 A 的 28/14/14 条 E 全部在 #580 部署（01:29:27）之前。

### P2【已修复，B 段未复发；外部链路】Appium `adbExec` 超时退出

- A 段：12-12 23:06:59/21/41（20s，3 次）→ 停机 63min；12-13 16:34:58/16:35:00（60s，2 次）→ 停机 3h19m。均为 `_init_driver` 前的 `adb shell getprop` 超时，触发源是 Tailscale 设备 adb 链路。
- 段 B（19:57:47 起）：`init_driver`=0、`timed out after`=0。**本轮未复发**。
- 两次事件相隔约 17.5h，非周期；无 systemd/supervisor 守护，属可用性风险（N2）。

### P3【已修复，保持】在线人数不一致

- 段 B：`Online users count mismatch` 仅 D 级 ×2（21:06:22 scraped 5/expected 4；21:22:35 scraped 4/expected 5），随后各重试一次并成功；W=0。B′：D×3、W=0。**【已证实】保持。**

### run24 两条周期性 WARNING【保持】

- `room_name_in_dialog`：段 B 仅 D 级 ×4（19:58:58、20:46:36、21:05:29 三次 not found，21:33:12 一次 Found），W=0；B′ D×20、W=0。
- `play_mode_key drift`：段 B W×1（21:12:37，recorded=list/detected=random）；B′ W×1（16:00:21）。均为单次事件驱动，非周期。

### #576 / #577【保持】

- `Error getting song/singer text`：A/B/B′ 均 0。
- `Playing indicator invisible`：A/B/B′ 均 0。

### O8【观察，非问题】`accompany_user` 座位 StaleElement

- 段 B 1 次（20:00:31），与 run29 完全同一事件：操作员 `!stop` + UI 重绘，`seat_panel_reader.py:202` 读 `location` 命中 stale；单次、事件驱动、预存签名。

### O11【观察，新】`find_owner_seat` StaleElement（20:46:53）

- 重建房后找房主座位，`_desk_bounds` 同样命中 `userRoot` StaleElement；单次，随后继续建房流程。与 O8 同根因（UI 重绘），非周期。

### O12【观察，新】`_perform_swipe` W3C actions 失败（21:05:55）

- `InvalidElementStateException: Unable to perform W3C actions`，伴随 `scroll_container_until_element` 终止；单次，滚动聊天区失败后正常退出本轮。属于 Appium/UiAutomator2 瞬态，非周期。

### O13【观察，新】`heat_exchange_entry` 未找到（21:10:28/38）

- 同一次热力兑换入口尝试的两次 10s 重试；单次事件，非周期。若后续频繁出现可按 UI 选择器漂移排查。

### O14【观察，新】`avatar_card` 昵称未渲染变体（21:19:11）

- `Seat 9: seat card is on screen but the nickname had not rendered within 4.0s`，W 级，单次；与旧 P1 的 E 级「avatar 点击未开卡」不同，不构成 P1 回退。

### N1【已修复，生产待验证】#581 自身消息/系统通知重复落盘

- 段 A 的 5 组严格回声全部早于 19:57:47 部署；段 B 无严格回声。**生产效果仍为【未验证】**（本次约 1h40m 样本，仍需后续巡检继续观察）。

### N2【残余风险，不修代码】两段停机（63min + 3h19m）

- 均由外部 adb/Tailscale 链路停顿触发 `_init_driver` 失败后退出；无守护自动拉起。按「外部偶发 → 不修复，只记风险」处理。

### N3【新观察，待受控复现】21:34 系统公告同批重复落盘

- 见 §5.2。**不进入本轮修复链**；建议另开 issue，先复现区分「补漏重派发」与「屏幕重复渲染」。

---

## 7. issue #582 评估与修复计划

### 7.1 issue 现状

- `gh issue list --label ready-for-agent --state open` → **#582**「cannot execute command immediately」（`bug` + `ready-for-agent`，2026-12-13 13:27:58Z 创建）。
- 期望：执行 `/skip` 后立即生效；实际：约 3 分钟后才进入队列。

### 7.2 证据复核（【已证实】）

远端 `UShareIPlay.log` 完整链路（行号为协调者读取的行号，时间戳本轮已独立复核一致）：

```text
960:      12-13 21:18:57 [C] _console_input:173 - /skip      ← 控制台线程读入，put 进 input_queue
990:      12-13 21:20:14 [C] _console_input:173 - /skip
994:      12-13 21:21:24 [C] _console_input:173 - /skip
995:      12-13 21:21:57 [C] _console_input:173 - /skip
1031-1034: 12-13 21:22:51 [I] _route_text:422 - console message added to queue: /skip  ×4
              → 4 条命令在 input_queue 里躺了 3m54s，直到 21:22:51 才被一次性路由出去
          12-13 21:22:51 [D] acquire:95 - [ui_lock] acquired: command:seat    ← 队列头部是长命令
          12-13 21:25:17 [D] acquire:101 - [ui_lock] released: command:seat   ← 2m26s
1051-1069: 12-13 21:25:17 起 [I] skip_song:207 - Attempting to skip current song 才真正执行
```

- 第 1 个 `/skip` 总延迟 **6m20s**（3m54s 入队 + 2m26s 队头阻塞）；其余 3 个因排队/合并执行也晚于输入 2m30s–3m50s。
- **主循环单轮跨度**：`21:15:18 expand_rescan_and_collapse` → `21:19:19 [ui_lock] released: seat_expansion` → `21:19:20 _flush_row` 改话题 → `21:20:05 send_message` 发消息 → `21:22:51` 才 drain 出队列，**一轮 ≈ 7m33s**。这 7m33s 就是命令在 `input_queue` 里的实际等待窗口。
- **两段式输入（附带事实，不必改）**：`runtime_loop.py:164-175` 先 `input("")` 隐形提示、再 `input("Command> ")`；远端日志绝大多数命令记在 `_console_input:173`（第二段），仅 2 条在 `:178`（第一段直入）。即用户要先敲一个空回车召唤 `Command> ` 提示符，验收脚本需按此交互输入。
- 同类但较轻：`/info` 21:34:13 → 21:34:38 入队（25s）；21:34:31 → 21:34:38（7s）；21:11:18 → 21:11:33（15s）。

### 7.3 根因定位（代码 + 日志对齐）

**层 A｜控制台输入只在主循环顶部入队，被长事件批次饿住**

- `src/ushareiplay/bootstrap/runtime_loop.py:335-358`：每轮主循环依次 `runtime_input.drain()`（338）→ `runtime_queue_drainer.drain()`（345）→ `event_manager.process_current_screen()`（347）。
- `src/ushareiplay/adapters/inbound/ui_events/event_manager.py:608-644`：`_process_events_once` 在一个 `for element_key` 批次里**串行**执行多个事件处理器，每个处理器都可能做同步 Appium I/O；批次只在事件之间检查 `!stop`（609-611），**不检查是否有待处理的控制台输入**。
- 实测：`seat_expansion` 从 21:15:18 持锁到 21:19:19，随后同一批次继续话题更新、发消息、`chat_backfill`（21:20:42–21:22:15）等，直到 21:22:51 主循环才回到顶部 `runtime_input.drain()`，四个 `/skip` 才入队。

**层 B｜命令队列 FIFO 队头阻塞**

- `src/ushareiplay/adapters/inbound/runtime/runtime_services.py:108-181`：`RuntimeQueueDrainer.drain()` 取出全部消息后按 `MessageQueue` 的 FIFO 顺序逐条执行。
- 21:22:51 队头是 `command:seat`（由焦点/定时器入队），运行 2m26s；四个 `/skip` 只能等它结束（21:25:17）。

**层 C｜只有 `!stop` 有旁路，普通命令没有同等即时待遇**

- 对照 `runtime_loop.py:136-142`（`toggle_paused` 在控制台线程同步落标志，事件循环被同步 Appium 堵住也能立即生效）与 `runtime_services.py:189`（命令执行期间 `_watch_active_command` 调 `drain_meta_only`，只消费 `!stop`/`!start`）：注释原话是「QQ Music 的 UI 编排全是同步 Appium 调用，会把事件循环整段堵住；暂停标志若留给循环里的协程去写，!stop 就形同虚设」。
- 普通命令（`/skip` 等）没有这样的旁路：既不在事件批次之间被消费，也不在长 UI 步骤之间被检查。**这是同一架构缺陷的普通命令版本**，只是 run30 之前没有 issue 覆盖。

**结论**：这不是「命令没被解析」，而是**调度公平性 + 输入排空时机 + 缺少步骤级检查点**的三层问题。`/skip` 本身解析正确（`chat_intake.py:27-31` 的前缀规则生效），只是排不进去、也轮不到、且中途没有任何检查点能让它插到待发动作之前。

### 7.4 是否进入本轮修复链

**是。** 理由：
1. 有可复现的日志证据（同一构建、同一操作员动作、4 次输入全部延迟）；
2. 期望行为明确（「立即」= 在下一个安全边界执行，而不是等完整事件批次 + 长命令）；
3. issue 已带 `ready-for-agent`，修复面集中、可单元测试；
4. 不修会让操作员的应急指令（如 `/skip`、`!stop` 之外的运营干预）长期失效。

不关闭 issue；关闭由下游「修复 → PR → 验收 → 部署」完成后进行。

### 7.5 精确修复计划

#### 7.5.0 目标与不变量

**目标**：控制台输入 `/skip` 后，命令在「它要取消的待发动作」执行之前生效——待发公屏消息不再发出、待写话题/公告/房名不再落库、正在跑的长扫描在下一个安全步骤边界中止并释放 UI 锁；命令本身不丢、不重复执行。

**不变量（验收硬约束）**：
1. **命令不丢**：`input_queue` → `message_queue` 只做搬运；任何 abort/暂停都不清空队列，未执行项由 `RuntimeQueueDrainer.drain()` 的 `finally` 放回。
2. **不重复执行**：每个 `MessageInfo` 只被 `get_nowait` 取出一次、只被 `execute_runtime_queue_messages` 消费一次；abort 只影响“尚未开始的派生动作”，不重放已执行命令。
3. **`!stop`/`!start` 即时性不回退**：仍走 `runtime_loop.py:136-142` 的同步 `toggle_paused` + `runtime_services.py:189` 的 `drain_meta_only`；新增检查点排在暂停检查之后。
4. **空队列零开销**：检查点首行 `if self.input_queue.empty(): return 0`；`queue.Queue.empty()` 是 O(1)。
5. **不做中途抢占**：只在两个 Appium 原子动作之间检查；已发出的 tap/swipe 让其完成。

#### 7.5.1 修复 A：统一的「输入检查点」（层 A）

- **文件 / 函数 / 行号**：
  - `src/ushareiplay/adapters/inbound/runtime/runtime_services.py`，`RuntimeInputPipeline`（200-248）：
    - 新增 `def has_pending_input(self) -> bool: return not self.input_queue.empty()`。
    - 新增 `async def route_pending_input(self) -> int`：复用 `drain()` 的 `_handle_item` 语义，把 `input_queue` 条目取出；`!stop`/`!start` 仍按 meta 处理，其余走 `_route_text` 进入 `message_queue`；返回本次路由出的**命令条数**；空队列立即返回 0。**只路由，不执行**（执行需要 UI 锁）。
  - `src/ushareiplay/core/runtime_context.py`，`EventRuntimeContext`（20-34）：增加 `route_pending_input: Callable[[], Awaitable[int]]` 与 `has_pending_input: Callable[[], bool]`。
  - `src/ushareiplay/bootstrap/container.py`（259-268）：注入
    `route_pending_input=lambda: self.runtime_loop.runtime_input.route_pending_input()`、
    `has_pending_input=lambda: bool(self.runtime_loop.runtime_input and self.runtime_loop.runtime_input.has_pending_input())`。
    既有 `container.py:328` 的 `runtime_input` 只读属性已可供 handler 层使用；新增代码用直接属性访问，不新增 `getattr` 反射（AGENTS.md Direct Attribute Access）。
  - `src/ushareiplay/adapters/inbound/ui_events/event_manager.py`，`_process_events_once`（593-644）：在 `for element_key` 循环内、暂停检查（609-611）之后插入：
    ```python
    routed = await self.runtime.route_pending_input()
    if routed or self.runtime.has_pending_input():
        self.logger.debug("Operator input pending; yielding event batch")
        break
    ```
    只在**两个事件处理器之间** break，绝不打断处理器内部。
  - `src/ushareiplay/bootstrap/runtime_loop.py`（335-358）：主循环顶部的 `runtime_input.drain()` 保留；事件批次让出后，下一轮先 `drain` 再 `runtime_queue_drainer.drain()` 执行。
- **效果**：事件批次不再“整轮 7m33s”后才回到输入排空；`/skip` 在下一个事件边界（通常秒级）进入 `message_queue`。

#### 7.5.2 修复 B：长 UI 流程的 abort 检查点（层 C）

- **文件 / 函数 / 行号**：
  - `src/ushareiplay/modules/seat/use_cases.py`，`_scan_all_rows_expanded`（638-700）：在每次 `scroll_to_row` + `find_on_screen_desks` + `_resolve_usernames` 的**步骤边界**检查 `has_pending_input()`；命中则抛 `OperatorPreemption`（或返回 `None`），**不把半份 `observed` 应用进 ledger**。
  - 同文件，`expand_rescan_and_collapse`（702-776）：
    - 进入 `async with self._panel.session("seat_expansion")`（711）**之前**先检查，命中直接 `return False`（不取锁）；
    - 捕获 `OperatorPreemption`：走现有 `finally` 的 `collapse()`（763-767），释放锁后返回 `False`；
    - ledger 的 `observe/apply`（730-735）在完整扫描之后，abort 路径不会执行 → 不会留下半套座位状态；
    - `finally` 补一次 `scroll_to_row(0)`（失败仅 debug），避免面板停在中间行。
  - 同文件的其他多步 UI 流程（`find_owner_seat`（1528 起）、`accompany_user`（1637 起）、`check_user_specific_seat`（1198 起））在**每个座位 / 每次滚动之间**加同一检查，命中即中止并释放锁。
- **关键时序**：长扫描持有 UI 锁时，检查点只做“停工”判断，**既不执行 `/skip`，也不路由/发送公屏**；锁释放后由主循环的 `drain()` 路由、drainer 执行。这样 `/skip` 在“下一次要做的动作”之前生效，而不会在 Appium 原子调用中途抢锁。

#### 7.5.3 修复 C：待发动作的取消（“不落库”）

- **文件 / 函数 / 行号**：
  - `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py`，`send_message`（132 起）：在 `switch_to_app()` / UI 定位**之前**加同步守卫：
    ```python
    if self.controller.runtime_input.has_pending_input():
        return {'error': 'deferred: operator command pending'}
    ```
    返回值沿用现有错误形状（调用方已按“未发送”处理）。**不点输入框、不写 chat.log、不落库。**
  - `src/ushareiplay/modules/room/room_profile.py`，`_flush_row`（846-900）/ `_edit_row`（844）：在 `_edit_row` 之前（`mark_attempted` 之前，885）检查「是否有待处理操作员输入」；命中则返回 deferred / `SKIPPED` 形状：**不 `mark_attempted`、不 `clear` 草稿、不播报、不写 UI**，草稿留到下一拍。这样话题/公告/房名不会在 `/skip` 之前抢着落库。依赖注入建议：`RoomProfileManager.__init__`（592-602）增加 `has_pending_input: Callable[[], bool]` 参数（测试可传 fake），生产由容器注入；不在模块内部新增反射。
  - 说明：`send_message` 与 `_flush_row` 都是同步路径，用同步 `has_pending_input()`，不需要 await；handler 侧通过既有的 `controller.runtime_input` 访问（与 `element_finder.is_interrupted` 同一接法，但新代码用直接属性）。
- **效果**：21:22:51–21:25:17 期间那条 `send_message("")`/话题刷新，如果 `/skip` 已在 `input_queue`，会在 UI 调用前返回 deferred，不产生 `Entered message` / `Topic updated successfully` / chat.log 行。

#### 7.5.4 修复 D：队列优先 + 执行前再检查（层 B）

- **文件**：`src/ushareiplay/adapters/inbound/runtime/runtime_services.py`
- **函数**：`RuntimeQueueDrainer.drain`（108-181）
- **改动点**：
  1. 取出 `items` 后、`deque(items)` 之前做稳定排序：
     ```python
     items.sort(key=lambda m: 0 if m.source in ("console", "agent_spool") else 1)
     ```
     `MessageInfo.source` 已存在（`message_info.py`），控制台消息由 `route_queue_text(..., source="console")` 打标，Agent 为 `"agent_spool"`；同类内部保持 FIFO（Python `sort` 稳定）。
  2. `while ordered_items` 循环内、`execute_runtime_queue_messages` **之前**：若 `self.runtime_input.has_pending_input()` 且当前 `message_info.source` 不是 operator 来源，则把当前项与剩余项放回队列并 `break`，让下一轮先执行 operator 命令。这样长 `command:seat` 不会在 `/skip` 已到达时抢先启动。
- **效果**：21:22:51 场景中，四个 `/skip` 排在 `command:seat` 之前先执行，不再多等 2m26s；即使队列头部已取出长命令，执行前检查也会把它让回。

#### 7.5.5 明确不做的事（边界）

- **不抢占已开始的 Appium 原子操作**：已发出的 tap/swipe 无法安全撤回；当前 `command:seat` 若已在执行，`/skip` 只能在它结束后的第一个边界生效。验收不要把「立即」理解为「打断当前 UI 动作」。
- **不修改两段式控制台输入**（`runtime_loop.py:164-175`）：那是交互体验问题，不是本 issue 根因。
- **不引入双轨/静默降级**：检查点是新的单一机制；`drain_meta_only` 只保留给 `!stop`/`!start` 的暂停语义，普通命令不再需要额外旁路，符合 AGENTS.md「No Unsolicited Compatibility Shim」。

#### 7.5.6 回归风险（含“命令在 UI 步骤中途被消费”）

| 风险 | 说明 | 处理 |
|---|---|---|
| **命令在 UI 步骤中途到达** | 已发出的 tap/swipe 无法撤回；原动作可能执行了一半 | 只在两个原子步骤之间检查，已开始的原子动作让其完成；业务层的“半套状态”由两点避免：座位扫描的 ledger `apply` 在全量扫描之后（abort 不 apply），row edit 的账本推进在 UI 写成功之后（defer 不推进）。已在执行的命令不强行打断，`/skip` 在它结束后的第一个边界生效。 |
| abort 后 UI 停在中间态 | 面板展开/滚动到一半 | `finally` 必做 `collapse()` + `scroll_to_row(0)`；异常只记录不抛出 |
| 事件批次被频繁让出 | 控制台输入密集时后台事件延后 | 输入队列通常为空；只在有输入时让出；事件可下一轮重入（处理器已完成） |
| 定时/批量命令被插队 | 频繁人工操作时定时任务延后 | 同类 FIFO 不变；operator 命令通常短 |
| 命令丢失/重复 | 检查点搬运与 drain 并发 | 只用 `get_nowait` 单向搬运；`drain()` 的 `finally` 仍把未执行项放回；新增“不丢不重”单测 |
| `!stop` 回退 | 检查点与暂停竞争 | 检查点排在 `is_paused()` 之后；`toggle_paused` 仍在控制台线程同步执行；单测覆盖 |
| 空队列开销 | 每步都检查 | `queue.Queue.empty()` O(1)，首行短路；soak 观察 CPU |
| 既有测试依赖 FIFO | 排序改变顺序 | 只在跨 source 生效；同 source 稳定；新增顺序测试 |
| deferred 被误记为失败 | `_flush_row` 返回新形状可能被调用方当失败 | 复用现有 `SKIPPED` 语义 + 明确 `deferred` 标记；只在 pending 时触发，下一拍自然重试 |

#### 7.5.7 验收方法（端到端 + 日志判据 + 单测）

**可复现步骤**（远端 `w1:pB` 服务控制台，由操作员/验收者输入）：
1. 确认服务运行、未 paused（`paused: False`）。
2. 制造长动作：在 `Command> ` 输入 `/seat`（或等待 focus divergence 触发 `seat_expansion`），或先入队一条会触发 `_flush_row` / `send_message` 的 `/info`。
3. 在日志出现 `[ui_lock] acquired: seat_expansion` 或 `command:seat` 后 1–2 秒内，进入 `Command> ` 输入 `/skip`（注意两段式提示：先按一次空回车召唤 `Command> `）。
4. 记录：`_console_input ... /skip`、`console message added to queue: /skip`、`[ui_lock] released: seat_expansion`（或 `command:seat`）、`[ui_lock] acquired: command:skip`、`skip_song:213 - Skipped ...`。

**通过判据（端到端）**：
- `_console_input` → `console message added to queue` ≤ 一个事件处理器边界（目标 < 5s；硬上限：下一个阻塞步骤之前，而非 3–4min）。
- 长流程在下一个步骤边界打出 abort 日志（如 `Operator command pending; aborting seat rescan`），`released: seat_expansion` 及时出现，`collapse` 完成。
- `command:skip` 在长流程释放锁后立即 `acquired`，`skip_song:213` 出现。
- **待发动作被取消且不落库**：abort 之后不再出现对应的 `Entered message (...)`、`Topic updated successfully to ...`、`已邀请...` 等；`chat.log` 没有该条；`drafts` 未被清空/推进（下一次心跳可看到同一草稿重试）。
- 队列里同时有 `timer` 长命令时，`command:skip` 的 `acquired` 早于该长命令。

**单元测试**（`tests/`，参考 `tests/test_stop_command_interruption.py` 的 `_process_events_once` 构造）：
- `test_event_manager_yields_batch_when_console_input_pending`：事件 1 执行中 `input_queue.put` → 事件 2 不执行，`triggered_count==1`。
- `test_runtime_input_pipeline_has_pending_input` / `test_route_pending_input_moves_without_dropping`。
- `test_seat_rescan_aborts_without_ledger_apply`：扫描中途置 pending → `expand_rescan_and_collapse` 返回 False、ledger 未 apply、`collapse` 被调用。
- `test_flush_row_defers_without_mark_or_announce`：pending 时 `_flush_row` 不 `mark_attempted`、不 `clear`、不 announce。
- `test_send_message_defers_before_ui_when_operator_pending`：`send_message` 在 UI 调用前返回 deferred。
- `test_runtime_queue_drainer_operator_commands_first`：先入队 `source="timer"`、再入队 `source="console"`，断言 console 先被消费；长命令执行前遇到 pending 会放回队列。
- `test_commands_not_lost_or_duplicated_on_abort`：abort/暂停后队列数量与内容不变。
- `test_stop_command_still_immediate`：确认 `!stop` 仍同步落标志、仍能取消执行中的命令。

**回归 soak**：30 分钟常规流量 + 若干次人工 `/skip`/`/info`；确认 P1 签名仍 0、`!stop` 仍即时、chat 重复行为无变化；全量 `uv run pytest`。

### 7.6 若不修复的替代方案（不推荐）

- 只在文档/操作说明里写「`/skip` 可能延迟数分钟」：不满足「expected immediately」，且掩盖了调度公平性问题。
- 加大 `ui_lock` 超时或缩短 `seat_expansion`：治标不治本，且会引入座位扫描不完整的新风险。
- 因此建议按 §7.5 修复，而不是关 issue。

---

## 8. 修复链判定

| 编号 | 问题 | 证据 | 本轮处理 |
|---|---|---|---|
| **#582** | 控制台命令延迟入队/执行 | 4 次 `/skip` 21:18:57–21:21:57 → 21:22:51 入队 → 21:25:17 执行 | **进入修复链**（§7.5） |
| P1 | 座位面板/重扫死循环 | B′ 全 0；B 仅 O8 同型 | 不修复（保持） |
| P2 | adbExec 超时退出 | B 段 0；A 段已知外部事件 | 不修复（外部链路，记 N2） |
| P3 | 在线人数 WARNING | B 仅 D×2、B′ D×3 | 不修复（保持） |
| run24 | `room_name_in_dialog` / `play_mode_key drift` | B 均 D/W 单次 | 不修复（保持） |
| #576/#577 | 歌曲文本 / Playing indicator | A/B/B′ 全 0 | 不修复（保持） |
| O8 | `accompany_user` StaleElement | B 1 次（20:00:31） | 不修复（事件驱动） |
| O11–O14 | 新单次 W/E（find_owner、swipe、heat_entry、avatar 昵称） | 均单次/重试对 | 不修复（观察） |
| N1 | #581 生产效果 | 部署后无严格回声样本 | 不修复（已修，待验证） |
| N2 | 两段停机 / 无守护 | 63min + 3h19m | 不修复（运维风险） |
| N3 | 21:34 公告同批重复 | 6 条 ×2，单次突发 | **另开 issue**，不并入本轮 |

**最终判定：本轮修复链只做 #582。** 不启动 P1/P2/P3/run24/#576/#577/O8 的修复子树；N3 由协调者决定是否单独开 issue。

---

## 9. 未做 / 跳过 / 未验证

### 未做

- 未改任何产品代码；未在 main 工作区做任何 source 修改；未创建分支/PR。
- 未关闭 #582；未对远端执行 `!stop` / `!start` / `/skip` 等任何注入。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留）；未 reset/checkout/stash/clean/`git pull`。
- 未 push 任何非 `docs/patrol/run30-*.md` 文件。

### 跳过

- 段 B′ 的 23 条 W/E 明细未重复抄录（与 run29 同窗口、同结果，已交叉引用）。
- 段 A 未做按小时的热力分布图（工具只读、无必要）。

### 未验证

| 项 | 分档 | 说明 |
|---|---|---|
| #581 修复在生产的长期效果 | 【未验证】 | 段 B 只有约 1h40m，且五组历史回声均早于部署；无部署后的严格回声样本。 |
| N3 的重复机制 | 【未验证】 | 「补漏重派发」与「屏幕重复渲染」两种解释都能产生同秒两条；需受控复现（暂停轮询/构造 backfill 竞争）。 |
| `find_owner_seat` / `_perform_swipe` 是否为稳定单次 | 【推断】 | 各 1 次，事件驱动；本轮样本不足以排除低频重复。 |
| P2 的外部 adb 链路何时再发 | 【未验证】 | 无可观测前置指标；仅知历史上 23:06 与 16:35 两次，间隔约 17.5h。 |
| `20:21:32 !start` 的说法 | 【已证实不存在】 | 远端日志无该时间控制台输入；实际恢复在 20:45:16。 |
| 暂停期间是否会自愈 | 【未验证】 | 无自动恢复；当前由人工 toggle。 |

---

## 10. 本轮关键答案（一句话）

- **远端服务**：健康且运行中；Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 19:57 未重启；未执行任何恢复。
- **24h 周期性告警**：**没有新的周期性 WARNING 或 ERROR**；B/B′ 的 W/E 全部可逐条对上事件；高位的 P1 旧签名都在 #580 部署前。
- **#582**：**真缺陷，需修复**；根因是「控制台输入只在主循环顶部入队（一轮约 7m33s）」+「命令队列 FIFO 队头阻塞」+「缺少步骤级检查点」，修复见 §7.5（输入检查点、长流程 abort、待发动作 deferred 不落库、operator 优先）。
- **N3**：21:34 有 6 条系统公告同批重复，单次突发、非周期，建议另开 issue 受控复现。
