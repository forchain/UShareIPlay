# run73 巡检报告（24h / 增量 / 当前构建 三段复核 + 构建分段归属 + #620 效果复核）

- 主控 task：`task_2f44e305b81b`；dispatch：`ctx_1b07970b7891`；run id：`run_4fa5cd795cb9`；轮次：run73（2026-12-23 09:2x–09:4x CST）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main，HEAD `8c066ab`）。
- 关联：[run73-health-report.md](./run73-health-report.md)（远端健康检查：全绿、无恢复动作）。
- **判定：B（仅观察，无必修项）** —— 详见 §8。

---

## 1. 三段窗口与构建分段定义

### 1.1 窗口边界（以远端时钟为准）

| 段 | 含义 | 起 | 止 |
|---|---|---|---|
| **A** | 24h 全窗口 | 2026-12-22 **09:20:38** | 2026-12-23 **09:20:38** |
| **B** | 增量窗口（run71 末次远端只读快照 → 本轮首快照） | 2026-12-22 **09:21:43** | 2026-12-23 **09:20:38** |
| **C** | 当前构建段 | 2026-12-23 **00:26:15** | 2026-12-23 **09:20:38** |
| **C-1** | 前一构建段 | 2026-12-22 **15:10:00** | 2026-12-23 **00:26:15** |

> B 的起点取自 `docs/patrol/run71-patrol-report.md` §3.1/§3.2 记录的 run71 末次远端只读快照时间（2026-12-22 09:21:43 CST）。

### 1.2 构建分段归属（本轮必须按构建标注）

| 构建段 | 提交 | 部署时刻 | 日志文件（远端 `../logs/`） | events 目录 | 本轮窗口覆盖 |
|---|---|---|---|---|---|
| 更早 | `99e3e1f`（#616 看门狗） | 12-22 00:12 | `UShareIPlay_2026-12-22_00-12-16.log`（止于 00:12:16）+ `UShareIPlay_2026-12-22_15-11-09.log`（00:20:23→15:11:09） | `20261222-002012-de498bfc` | A 段只覆盖 09:20:38→15:10 |
| **C-1** | `ac66fe3`（#618 控制台中文退格） | 12-22 15:10 | `UShareIPlay_2026-12-23_00-25-43.log`（15:12:44→00:25:43） | `20261222-151235-84522bd7` | A 段全覆盖 |
| **C** | `8c066ab`（#620 安静房间非就绪误判） | 12-23 00:26:15 | `UShareIPlay.log`（00:26:28→now） | `20261223-002618-ed8e4114` | A 段全覆盖 |

**构建归属的两条硬规则在本轮的应用：**
1. 12-22 15:00 的 `keyword_15` 雷达 Timer 落在 **`99e3e1f`** 段（15:00 < 15:10 部署），不计入 C-1。
2. 12-22 15:10–12-23 00:26 的全部告警落在 **`ac66fe3`** 段；12-23 00:26 之后的告警落在 **`8c066ab`** 段。**旧构建签名不得记到当前构建头上**（下表逐条标注）。

### 1.3 包含关系

- **C ⊆ B**（C 起点 12-23 00:26:15 晚于 B 起点 12-22 09:21:43）→ **`C_not_B` = 0**（当前构建不存在落在增量窗口之外的记录）。
- **B ⊃ C**，反向差集 `B_not_C` = 132,115 − 53,539 = **78,576** 条 events / 10,036 − 2,129 = **7,907** 行日志（全部来自 `ac66fe3` 与 `99e3e1f` 两段）。
- A 与 B 仅差 65s（09:20:38→09:21:43），该区间内**无任何日志行**（A 与 B 的各级别计数完全相同），故 A ≡ B。

---

## 2. 三段统计

### 2.1 主日志（`UShareIPlay*.log`，行级）

| 段 | 行数 | 字节 | D | I | C | **W** | **E** | **Traceback** |
|---|---|---|---|---|---|---|---|---|
| **A**（24h） | 10,036 | 928,308 | 4,646 | 5,162 | 126 | **91** | **11** | **0** |
| **B**（增量） | 10,036 | 928,308 | 4,646 | 5,162 | 126 | **91** | **11** | **0** |
| **C**（`8c066ab`，当前构建） | 2,129 | 197,226 | 855 | 1,235 | 25 | **12** | **2** | **0** |
| **C-1**（`ac66fe3`） | 4,908 | 449,350 | 2,268 | 2,493 | 74 | **71** | **2** | **0** |
| `99e3e1f`（整段，含窗口外 00:12→09:20） | 4,807 | 453,841 | 2,226 | 2,517 | 48 | 9 | 7 | **0** |

### 2.2 chat 日志（4 个文件）

| 文件 | 行数 | 字节 | I | C | W | E | Traceback |
|---|---|---|---|---|---|---|---|
| `chat_2026-12-22_00-10-05.log` | 35 | 2,797 | 29 | 1 | 0 | 0 | 0 |
| `chat_2026-12-22_15-11-06.log` | 556 | 46,797 | 350 | 35 | 0 | 0 | 0 |
| `chat_2026-12-23_00-23-16.log` | 595 | 45,658 | 347 | 32 | 0 | 0 | 0 |
| `chat.log`（当前） | 254 | 19,593 | 150 | 2 | 0 | 0 | 0 |
| **合计** | **1,440** | **114,845** | 876 | 70 | **0** | **0** | **0** |

### 2.3 events（`events.jsonl`，流式统计）

| 段 | total | INFO | **WARNING** | **ERROR** |
|---|---|---|---|---|
| **A** | 132,232 | 132,220 | **4** | **8** |
| **B** | 132,115 | 132,103 | **4** | **8** |
| **C**（`8c066ab`） | 53,539 | 53,539 | **0** | **0** |
| **C-1**（`ac66fe3`） | 44,341 | 44,341 | **0** | **0** |
| `99e3e1f`（整段） | 88,941 | 88,929 | 4 | 8 |

**A/B 段的全部 12 条非 INFO 事件集中在同一处：12-22 09:46:35–09:46:47（12 秒内），属 `99e3e1f` 构建（窗口内旧构建）。** 明细见 §3.3。`ac66fe3` 与 `8c066ab` 两段的 events **全 INFO**。

### 2.4 `state.ready` 间隔（run70 观察项③）

| 段 | n | max gap | >30s | **>90s** | **>300s** | 最大 gap 归因 |
|---|---|---|---|---|---|---|
| A | 43,622 | **517.0s** | 125 | **13** | **2** | 见下 |
| B | 43,583 | 517.0s | 125 | 13 | 2 | 同上 |
| **C**（`8c066ab`） | 17,774 | **82.0s** | 30 | **0** | **0** | 82s = 12-23 03:00:02→03:01:24（03:00 `keyword_3` 歌单 Timer 持 UI 锁工作窗） |
| **C-1**（`ac66fe3`） | 14,541 | **517.0s** | 57 | **11** | **2** | 517s = 12-22 23:58:59→12-23 00:07:36（**人工 `!stop` 暂停**）；414s = 12-23 00:14:22→00:21:16（**非就绪风暴 + 强制关闭 Soul**） |
| `99e3e1f`（整段） | 29,446 | 137.0s | 59 | 3 | 0 | 137s = 09:22:52→09:25:09（driver 事故 + 座位核查工作窗） |

**C 段其余 top gap**：71s(08:40:26→08:41:37)、71s(01:09:14→01:10:25)、70s(09:09:41→09:10:51，房间资料窗标题更新窗)、68s(04:16:35→04:17:43)、64s(00:38:59→00:40:03)、59s(01:00:09→…)。

> **对比 run71**：run71 的当前构建（`99e3e1f`）max gap 118s、>90=1、>300=0。**run73 的当前构建（`8c066ab`）max gap 82s、>90=0、>300=0 —— 为历轮最优**（run69/run70 曾见 2185s、391s、>300 多次）。

### 2.5 `state.snapshot` 锚点分布（非就绪态的量化口径，#620 复核用）

| 段 | `message_content,input_box_entry` | 仅 `input_box_entry` | `input_box`（聊天窗打开） | 空 |
|---|---|---|---|---|
| A | 43,853 | **208** | 3 | 20 |
| B | 43,814 | 208 | 3 | 20 |
| **C**（`8c066ab`） | 17,774 | **38** | 3 | 2 |
| C-1（`ac66fe3`） | 14,541 | **141** | 0 | 14 |

---

## 3. 签名聚合表（数字归一化后按时间分布聚类）

> 统计口径：`A` = 24h 窗口计数；`C` = 当前构建 `8c066ab`；`C-1` = 前一构建 `ac66fe3`；`99e3e1f` 整段单列。**当前构建是否仍在出现** 一列是本轮周期判定与 #620 复核的核心。

### 3.1 W/E 全部签名（24h 窗口共 29 类，W 91 条 + E 11 条）

| # | 签名（数字→N） | 级别 | 24h(A) | C | C-1 | `99e3e1f` | 时间分布 | 当前构建仍在出现 | 归因 |
|---:|---|:--:|---:|---:|---:|---:|---|:--:|---|
| 1 | `react_to_page:584 - Soul room page missing message_content anchor for Ns (anchors=['input_box_entry']); attempting recovery` | W | 15 | **0** | 14 | 1 | 10:38:36, 17:37:54, 19:38:14, 19:38:48, 00:14:45…00:20:09（10 条连续） | **否** | #620 的目标症状；旧构建 12-23 00:14–00:20 风暴 |
| 2 | `wait_for_element_clickable:114 - Clickable element close_button_1:…/iv_close not found within N seconds` | W | 15 | 1 | 11 | 3 | 成对出现（X, X+10s）：09:25:39/49、12:56:48、22:15:03、22:23:27/37、22:51:36/45、23:25:40、23:29:03/36/44、23:47:38、00:08:36、07:29:51 | 是（1 次） | 资料卡关闭的两个候选按钮，事件驱动 |
| 3 | `react_to_page:652 - Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page` | W | 14 | **0** | 13 | 1 | 10:38:38, 17:37:57, 19:38:19/52, 00:14:49…00:18:22（10 条连续） | **否** | #620 的目标症状（旧构建按 back 链） |
| 4 | `_handle_occupied_seat:1288 - No occupant for seat N` | W | 8（+1 窗口外 = 9） | 1 | 7 | 1 | 08:29:19(窗口外), 19:23:41, 20:23:23, 22:14:54, 22:23:15, 22:51:24, 23:28:06, 23:47:30, 07:29:38 | 是（1 次） | 用户进房触发的座位核查，事件驱动 |
| 5 | `react_to_page:658 - No events triggered, pressed back to exit unknown page` | W | 5 | **0** | 4 | 1 | 10:40:58, 20:52:30/38/43, 23:23:41 | 否 | 通用未知页分支（旧构建） |
| 6 | `handle:84 - Failed to find greet button` | W | 3 | 0 | 3 | 0 | 22:15:36, 22:36:31, 23:26:06 | 否 | 旧构建 greet 按钮未找到 |
| 7 | `_toggle:309 - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | 0 | 2 | 0 | 19:38:52, 19:38:54（间隔 2s） | 否 | 旧构建座位面板切换 |
| 8 | `drawer_session:641 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 2 | **2** | 0 | 0 | 02:41:47, 03:29:33（间隔 2,876s） | **是** | 抽屉打不开，**+4s 后即成功打开**（02:41:51 / 03:29:37），自愈 |
| 9 | `sweep:553 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 2 | 0 | 1 | 1 | 14:54:30, 23:25:57 | 否 | 旧构建滑动降级 |
| 10 | `wait_for_element_clickable:114 - Clickable element input_box:…/etInputView not found within N seconds` | W | 2 | 0 | 2 | 0 | 12-23 00:15:25, 00:16:36 | 否 | **#620 事故窗内**（聊天窗未打开） |
| 11 | `_apply_snapshot:717 - Seat identity conflict: 'Outlier' read on seats [N, N] …` | W | 1 | 0 | 1 | 0 | 12-23 00:11:19 | 否 | run70 观察项②，旧构建 1 次 |
| 12 | `_apply_snapshot:762 - Seat N: clearing ghost duplicate of 'Outlier'` | W | 1 | 0 | 1 | 0 | 12-23 00:11:19 | 否 | run70 观察项②，同上 |
| 13 | `apply_probe_result:471 - Seat N: popup identifies '…'; seat N only inherited them …` | W | 1 | 0 | 1 | 0 | 12-23 00:08:41 | 否 | 座位归属未决 |
| 14 | `_read_first_track:1308 - 读取歌单第一行失败: element item_layout does not exist in DOM` | W | 1 | **1** | 0 | 0 | 12-23 01:00:30 | **是** | 01:00 `keyword_1` 歌单读取时元素失效；01:00:55 播放仍成功 |
| 15 | `ensure_open:742 - Room info window entry 'chat_room_title' failed, trying next entry` | W | 1 | **1** | 0 | 0 | 12-23 00:41:03 | **是** | 房间资料窗入口降级 |
| 16 | `ensure_open:742 - Room info window entry 'room_topic' failed, trying next entry` | W | 1 | **1** | 0 | 0 | 12-23 00:41:14 | **是** | 同上，第二个入口也失败 |
| 17 | `_classify:555 - Update topic too frequently, hide edit topic dialog` | W | 1 | 0 | 1 | 0 | 12-22 23:25:34 | 否 | 旧构建主题更新限频 |
| 18 | `_flush_row:904 - Failed to update title: Failed to find room title. Will retry in N minute(s).` | W | 1 | **1** | 0 | 0 | 12-23 00:41:14 | **是** | 标题更新失败 → 10 分钟退避重试（自愈；09:10:47 已成功更新） |
| 19 | `_flush_row:904 - Failed to update topic: update topic too frequently…` | W | 1 | 0 | 1 | 0 | 12-22 23:25:42 | 否 | 旧构建主题限频 |
| 20 | `_maybe_force_close:439 - 连续 N 次返回失败，强制关闭 Soul 应用以恢复` | W | 1 | **0** | 1 | 0 | 12-23 00:18:22 | **否** | **#620 事故链终点**（旧构建强制关闭 App） |
| 21 | `ensure_closed:762 - close_drawer did not close room info window, falling back to press_back` | W | 1 | 0 | 1 | 0 | 12-22 23:25:42 | 否 | 旧构建 |
| 22 | `ensure_synced_on_return:1953 - Room profile not grounded, will retry on next return…` | W | 1 | 0 | 1 | 0 | 12-22 23:23:56 | 否 | 旧构建 |
| 23 | `get_playlist_info:590 - play_mode_key drift detected: recorded=list, detected=random` | W | 1 | 0 | 1 | 0 | 12-22 17:01:13 | 否 | D 级核对项，旧构建 |
| 24 | `get_playlist_info:590 - play_mode_key drift detected: recorded=random, detected=list` | W | 1 | 0 | 1 | 0 | 12-22 16:00:18 | 否 | D 级核对项，旧构建 |
| 25 | `react_to_page:685 - No events triggered, pressed back to exit unknown page` | W | 1 | **1** | 0 | 0 | 12-23 00:41:16 | **是** | **通用未知页分支**（非 #620 的非就绪分支），一次性 |
| 26 | `try_enter_existing_party:350 - 派对关闭了` | W | 1 | 0 | 1 | 0 | 12-22 23:23:49 | 否 | 旧构建 |
| 27 | `verify_focus_consistency:614 - Rescan still disagrees with focus count (5 seated vs 4) with byte-identical readings; not re-scanning` | W | 1 | **1** | 0 | 0 | 12-23 08:55:25 | **是** | 座位身份未知（无数字座位标签）→ 5s 后 focus_count 5→4 自洽 |
| 28 | `verify_focus_consistency:624 - Rescan is not self-consistent: N seats occupied but focus count is N…` | W | 1 | 0 | 0 | 1 | 12-22 10:58:17 | 否 | 旧构建 |
| 29 | `wait_for_element:66 - Element close_button_1:…/iv_close not found within N seconds` | W | 1 | 0 | 1 | 0 | 12-22 23:25:42 | 否 | 旧构建 |
| 30 | `wait_for_element:66 - Element room_info_close:…/iv_close not found within N seconds` | W | 1 | 0 | 1 | 0 | 12-22 23:25:38 | 否 | 旧构建 |
| 31 | `wait_for_element_clickable:114 - Clickable element room_info_close:…/iv_close not found within N seconds` | W | 1 | 0 | 1 | 0 | 12-22 23:25:37 | 否 | 旧构建 |
| 32 | `wait_for_element_clickable:114 - Clickable element room_topic:…/tvStudyRoomTitle not found within N seconds` | W | 1 | **1** | 0 | 0 | 12-23 00:41:14 | **是** | 房间资料窗主题入口不存在 |
| 33 | `wait_for_element_clickable:119 - Stale element reference for chat_room_title:…/tvChatRoomTitle` | W | 1 | **1** | 0 | 0 | 12-23 00:41:03 | **是** | UI 重绘导致 stale |
| 34 | `_init_driver:492 - 初始化 Appium Remote Driver 失败:` | **E** | 4 | **0** | 0 | 4 | 09:46:35, 09:46:37, 09:46:41, 09:46:46 | 否 | 与 §3.3 同一事故（`99e3e1f` 段） |
| 35 | `_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | **E** | 2 | 0 | 0 | 2 | 09:25:27, 12:56:30 | 否 | 旧构建，重复邀请业务错误 |
| 36 | `send_message:177 - cannot find input box, might be in chat screen` | **E** | 2 | 0 | 2 | 0 | 12-23 00:15:25, 00:16:36 | 否 | **#620 事故窗内** |
| 37 | `avatar_card:690 - Seat N: tapping the avatar did not open a seat card within Ns` | **E** | 1 | 0 | 0 | 1 | 12-22 10:40:53 | 否 | O1 avatar_card 复发，旧构建 |
| 38 | `switch_and_click:22 - Failed to find clickable element: chat_room_title` | **E** | 1 | **1** | 0 | 0 | 12-23 00:41:03 | **是** | 房间资料窗标题入口失败 |
| 39 | `switch_and_click:22 - Failed to find clickable element: room_topic` | **E** | 1 | **1** | 0 | 0 | 12-23 00:41:14 | **是** | 同上 |

### 3.2 周期性 WARNING 判定（本轮最重要的判定项之一）

**判定方法**：签名归一化（数字→N）后逐条统计时间分布，判断是「扰动窗口聚集」还是「固定间隔/整点重复」。

| 签名 | 24h 计数 | 时间分布形态 | 判定 |
|---|---:|---|---|
| #1 `Soul room page missing message_content anchor` | 15 | 4 个孤立点 + 12-23 00:14–00:20 的 10 条连续 | **扰动窗口聚集**（旧构建事故） |
| #2 `close_button_1 not found` | 15 | 严格成对（X, X+10s），共 8 对 + 1 孤立 | **同一操作的两候选按钮**，事件驱动 |
| #3 `Non-ready … pressed back` | 14 | 与 #1 同步 | 扰动窗口聚集 |
| #4 `No occupant for seat N` | 8 | 间隔 50min–8h 不等（19:23, 20:23, 22:14, 22:23, 22:51, 23:28, 23:47, 07:29） | **事件驱动**（用户进房） |
| #5 `No events triggered, pressed back` | 5 | 10:40:58、20:52:30/38/43（3 条连发）、23:23:41 | 事件驱动 |
| #6 `Failed to find greet button` | 3 | 22:15、22:36、23:26 | 事件驱动 |
| #7 `_toggle 未找到座位面板按钮` | 2 | 19:38:52 / 19:38:54 | 事件驱动 |
| **#8 `drawer_session 打不开在线用户抽屉`** | **2** | 02:41:47 / 03:29:33（间隔 2,876s = 47.9min） | **非周期**（间隔不等价，且各 +4s 自愈） |
| #9 `sweep 达到最大滑动次数` | 2 | 14:54:30 / 23:25:57 | 事件驱动 |
| #10 `input_box not found` | 2 | 00:15:25 / 00:16:36（间隔 71s，同一事故窗内） | 扰动窗口聚集 |
| 其余 29 类 | 各 1 | 全部孤立 | 事件驱动 |

**结论【已证实】：24h 官方窗口内不存在「由时间/轮询驱动」的周期性 WARNING 或 ERROR。**
- 所有重复签名（≥2 次）均为**事件驱动**（用户进房 / 资料卡关闭 / 座位面板展开 / 房间资料窗 / 在线用户抽屉 / 整点 Timer），或**同一操作内部的成对重试**。
- 唯一「看起来像周期」的候选（#4 `No occupant for seat N` 8 次）间隔从 50 分钟到 8 小时不等，且每次都紧随一次用户进房事件 —— **不构成轮询驱动**。
- **看门狗稳态零输出**（`adb-watchdog` / `repair start|ok|failed` / `probe failed` / `watchdog` / `adb_repair` 全为 0；Appium 面板 0 命中）→ **不违反 AGENTS.md「日志静默」铁律**。
- 当前构建（`8c066ab`）的 14 条非 INFO 分布在 6 个互不相邻的时刻（00:41、01:00、02:41、03:29、07:29、08:55），**每一条都孤立且自愈**，无聚集无周期。

### 3.3 旧构建的事故簇（不计入当前构建）

**（a）12-22 09:46:35–09:46:47（`99e3e1f` 构建，12 秒内）—— uiautomator2 会话失效自愈**

events 原文（`driver.reinit.error` / `recovery.failed`）：

```text
12-22 09:46:35 ERROR driver.reinit.error  {"trigger_method":"get_page_source","op":"read","attempt_index":1,"duration_ms":2336,
   "error":"Message: An unknown server-side error occurred while processing the command"}
12-22 09:46:35 ERROR recovery.failed     {"method":"get_page_source","op":"read",
   "error":"Message: 'GET /session/57135723-…/source' cannot be proxied to UiAutomator2 server because the instrumentation process is not running"}
12-22 09:46:35 WARNING driver.reinit.start {"attempt_index":2}
12-22 09:46:37 ERROR driver.reinit.error  {"attempt_index":2,"duration_ms":2184,
   "error":"Message: A session is either terminated or not started\nStacktrace:\nNoSuchDriverError: A session is either terminated or not started"}
… （attempt 3 / 4 同形）…
12-22 09:46:47 WARNING driver.reinit.start {"attempt_index":5}
```

对应当前构建口径：
- `driver.request_timeout` = **0**（24h 日志）、`recovery.` = **0**、`bounded_connection` = **0**；
- events：`driver.reinit.error` = 4、`recovery.failed` = 4、`driver.reinit.start` = 5、**`driver.reinit.ok` = 1**（自愈成功）；
- 日志侧 `初始化 Appium Remote Driver 失败` = 4（09:46:35/37/41/46）、`_on_driver_reinit`（成功）= 1；
- **后续 24 小时内零复发**：`ac66fe3` 段只有 1 次 `driver.reinit.ok`（12-23 00:07:33，暂停恢复后），`8c066ab` 段 **driver 事件只有 `driver.init.start/ok` = 1/1，reinit = 0、recovery.failed = 0**。
- **判定**：孤立、事件驱动、12 秒内自愈 → **观察项**（OBS-1），非必修项；**看门狗的 `adb_repair` 路径本轮一次都没被触发，修复逻辑本身仍属「未验证」**（须由破坏性验收节点回答）。

**（b）12-23 00:14–00:20（`ac66fe3` 构建）—— #620 的事故本体**

非就绪链（非就绪持续段来自 `state.snapshot` 锚点序列，见 §2.5）：

| 连续非就绪段 | 时长 | 结果 |
|---|---|---|
| 00:14:24 → 00:15:12 | 48s | `Soul room page missing message_content anchor` → `press_back` |
| 00:15:27 → 00:16:23 | 56s | 同上 + `cannot find input box, might be in chat screen` (E) + `message.dispatch.screen sent:false`（message_len 10 / 7） |
| 00:16:39 → 00:18:22 | 103s | 同上，末端 `_maybe_force_close` 「连续 N 次返回失败，**强制关闭 Soul 应用以恢复**」 |

→ 该簇是 #620 的直接成因，**已由 12-23 00:26 的 `8c066ab` 部署修复**（§4）。**不得**把它记到当前构建头上。

---

## 4. #620 修复效果复核（本轮重点）

### 4.1 修复内容与生效条件

`8c066ab fix(events): 安静房间有 message_list 时不再误判非就绪并按 back (#620)`，改动 `src/ushareiplay/adapters/inbound/ui_events/event_manager.py`：

- 新增 `_has_message_list(page_source)`：用 `config.maybe_element("message_list")` 取选择器，`etree.fromstring` 解析后判断元素在屏；
- `_is_non_ready_room(screen, page_source)`：当 `"input_box"` 不在锚点里、但 `message_list` 仍在屏时，**返回 False**（不再判定为非就绪房间），从而不会走 `ensure_chat_window_closed → press_back`；
- `_is_ready_page_source(page_source)`：对称地把「Soul 前台 + 有 `input_box_entry` + 无 `input_box` + 有 `message_list`」视为就绪。

生效前提【已证实】：
- `NON_READY_RECOVERY_TIMEOUT = 20.0`（`event_manager.py:57`）—— 非就绪需**持续 ≥20s** 才会触发告警与恢复；
- `config.yaml:106` 有 `message_list: "cn.soulapp.android:id/rvMessage"` → `maybe_element("message_list")` 能解析到元素，修复分支**非空转**；
- 部署已生效：远端 HEAD = `8c066ab`，进程 `662260` 起于 12-23 00:26:15。

### 4.2 旧构建（`ac66fe3`）的实测症状

| 症状 | 计数（C-1 段） |
|---|---|
| `Soul room page missing message_content anchor … attempting recovery` | **14** |
| `Non-ready Soul page still missing message_content after recovery; pressed back` | **13** |
| `_maybe_force_close` 强制关闭 Soul 应用 | **1**（12-23 00:18:22） |
| `Recovered Soul ready page from non-ready state` | 1 |
| `cannot find input box, might be in chat screen` (E) | 2 |
| `Clickable element input_box … not found within N seconds` | 2 |
| `message.dispatch.screen sent:false` | 2（message_len 10 / 7） |
| `Unknown page recovery failed` | **0** |

### 4.3 当前构建（`8c066ab`）的实测结果

| 症状 | 计数（C 段） | 结论 |
|---|---:|---|
| `Soul room page missing message_content anchor … attempting recovery` | **0** | 已消除 |
| `Non-ready Soul page still missing message_content after recovery; pressed back` | **0** | 已消除 |
| `_maybe_force_close` 强制关闭 Soul | **0** | 已消除 |
| `Recovered Soul ready page from non-ready state` | **0** | 无「误判就绪」的补偿动作 |
| `Unknown page recovery failed` | **0** | 无恢复异常 |
| `No events triggered, pressed back`（通用未知页分支） | 1（12-23 00:41:16） | 与 #620 的非就绪分支**无关**，属房间资料窗残留导致的通用分支 |
| **#620 是否引入新的 W/E** | **否** | 当前构建 14 条非 INFO 逐条归因见 §3.1 第 8/14/15/16/18/25/27/32/33/38/39 行，**无一条来自 `_has_message_list` / `_is_non_ready_room` / `_is_ready_page_source` 新代码路径** |

### 4.4 直接对照实验（关键证据）

当前构建存在一段 **58 秒**的连续非就绪窗口：

```text
12-23 09:09:42 → 12-23 09:10:40   anchors ≠ {message_content, input_box_entry}   （58s）
（对应 state.ready gap 70s：09:09:41 → 09:10:51）
```

- 该窗口时长 **远超** 20s 阈值（`NON_READY_RECOVERY_TIMEOUT`），在旧代码路径下**必然**打出 `Soul room page missing message_content anchor` 并 `press_back`；
- **对照事实**：旧构建 `ac66fe3` 的 48s / 56s / 103s 三段非就绪窗口**全部**打出了该告警并按 back（§3.3(b)）；
- **当前构建实测**：该 58s 窗口内 **0 条告警、0 次 press_back**，业务流程正常走完：

```text
12-23 09:09:32 [I]ensure_chat_window_closed:66 - Chat window closed successfully via click outside
12-23 09:10:44 [I]_detect_notice_reset:1672 - Current room notice: U Share I Play
12-23 09:10:45 [I]edit_row:390 - Updating room title: 听歌｜小酌旋律
12-23 09:10:47 [I]_title_after_success:216 - Updated current title to: 小酌旋律
12-23 09:10:48 [I]ensure_closed:759 - Successfully closed room info window via close_drawer
12-23 09:10:50 [I]send_message:206 - Entered message (attempt 1): 标题已更新为: 小酌旋律
```

### 4.5 #620 判定

| 维度 | 判定 | 依据 |
|---|---|---|
| 是否消除 run70 观察项①（非就绪空窗 + 误判按 back） | **是（已证实）** | 旧构建 14+13+1 次症状链，当前构建 **0/0/0**；且当前构建存在一段 58s 的真实非就绪窗口未被误判（§4.4） |
| 是否引入新的 W/E | **否（已证实）** | 当前构建 14 条非 INFO 逐条归因，均与 #620 新代码路径无关 |
| 是否产生「误判就绪」的副作用（把安静房间当就绪而漏处理事件） | **未发现（已证实，行为层）** | C 段 `state.ready` = 17,774 且锚点**全部**为 `{message_content, input_box_entry}`；`state.snapshot` 中「非双锚点」仅 38 次（均为瞬时）；事件处理量与旧构建同量级（`automation.post_party_create.signal` 17,774 vs 14,542） |
| 修复分支的**内部**判定路径（究竟是 `_has_message_list()` 返回 True 还是走了 `input_box` 分支） | **推断（未验证）** | 当前构建 `artifact.page_source` = **0**，无该时刻的 DOM 快照可回放，无法逐字复核分支内部条件 |
| 长期回归 | **未验证** | 当前构建仅运行 8h54m（00:26:15→09:20:38）；非就绪持续 ≥20s 的样本仅 1 段 |

---

## 5. 遗留项逐条结论（沿用 run71 §6 口径：「无样本 → 未触发 / 未验证」，不得写「已修复」）

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run69-P1** | `accompany_user` 座位 stale `userRoot` 退避重试 | **未复现**（24h 零样本） | 新 marker `退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0、`expand_and_find_desk_snapshots`=0；旧签名 `snapshot_desks`=0、`Error accompanying user`=0、`Failed to accompany user`=0。`accompany_user` 在窗口内出现 **105** 次（C-1 65 / C 10），全部无退避重试 |
| **run69-P2** | `/radio radar` 超时 15→30s + 取证 | **happy path 已真机验证；超时取证分支仍未触发（未验证）** | ①`RADAR_PAGE_READY_TIMEOUT = 30`（`qq_music_ui_driver.py:83`，来自 commit `cd8113a`/#597）→ 30s 已随部署生效；②12-22 14:00 `radio_14`、16:00 `radio_16`、17:00 `radio_17` 三次真机 `/radio` 全部成功（`Playback started: mode=radio`）；③**12-22 15:00 的 `keyword_15`（/keyword run 雷达）也成功**：15:00:00 触发 → 15:00:01 `Keyword '雷达' executed by Timer` → 15:00:36 `Playback started: mode=playlist, requester=Timer`；④超时取证分支 24h 零样本：`radar_timeout_page_source.xml`=0、`radio_radar_timeout`=0、`Radar page did not become ready within 30s`=0、`Failed to locate radar song or singer elements`=0 → **不能写「已修复」**；⑤artifacts 目录内 12-23 00:20 的 `page_source.xml` / `screenshot.png` 属于 **`reason=agent_spool` 的探针取证**（events `artifact.page_source` ctx.reason=agent_spool），**不是**雷达超时取证 |
| **AC-LIVE** | 资料卡关闭与公屏发送顺序 / `Cannot seat` / 57 字符 | **部分复现（在 `ac66fe3` 构建）；当前构建未复现** | `Cannot seat `=7，**全部在 `ac66fe3`**（12-22 12:56:48 / 19:24:16 / 22:52:05 / 23:29:24 / 23:30:00、12-23 00:09:43 / 00:11:41），且均为 `seat` 命令的业务拒绝「no empty adjacent seat」（events `command.result` success=false）；`cannot find input box entry after one retry`=0；`message.dispatch.screen sent:false`=2（12-23 00:15:26 message_len 10 / 00:16:37 message_len 7，**均在 #620 事故窗内**）；**24h 内最大 message_len = 215，无 57 字符样本**；当前构建 C：`message.dispatch.screen` true=24 / **false=0** |
| **AC-CONTENTION** | 巡检脚本自身资源争用 | **遵守，已量化** | 见 health report §6：日志分析 files=7 / 14,059 行 / **1.21 MB** / **0.8s** / maxrss **12.5 MB**；events 分析 files=3 / 187,199 行 / **39.7 MB** / **8.3s** / maxrss **37.3 MB**；**未做 `glob artifacts/2026*` 全量内容扫描**（只列目录名 + 只计数 1,455） |
| **AC-PROD** | 部署后运行态连续性 | **通过** | 覆盖 12-22 15:10（`ac66fe3`）→ 12-23 00:26:15（`8c066ab`）→ 4 次快照；PID `662260/662290/662293` 自 00:26:15 起**未重启**；两次部署的日志中 `Application stopped` 均为 **0**（硬切换，非优雅停止）；**无 Traceback 尾段**；status.json 4 次快照均 `InChatReady` / `ui_lock: unlocked` / `queue_size: 0` / `timers_running: true` / `FM15321640`=target；events 非 INFO：`ac66fe3` 段 **0**、`8c066ab` 段 **0**；`ui_lock` acquire/release **105/105** 全配平 |
| **D4 / M1 / W2** | `driver.request_timeout` / bounded_connection watchdog 样本 | **旧构建出现 1 次自愈事故（12-22 09:46，`99e3e1f` 段）；当前构建 0** | 见 §3.3(a)。日志 `driver.request_timeout`=0、`recovery.`=0、`bounded_connection`=0；events `driver.reinit.error`=4、`recovery.failed`=4、`driver.reinit.start`=5、`driver.reinit.ok`=1（均在 `99e3e1f` 段）；`ac66fe3` 段 `driver.reinit.ok`=1（12-23 00:07:33）；`8c066ab` 段 **0 reinit / 0 recovery.failed** |
| **M2 / M3 / W1** | #603 `NoneType` 保护 / #604 Appium 会话诊断 / `invite_user_to_seat` 90s 超时 | **未复现** | `NoneType`=0、`does not support item assignment`=0、`Error updating playback info cache`=0、`HTTPConnectionPool`=0、`Read timed out`=0；`初始化 Appium Remote Driver 失败`=4（12-22 09:46:35–09:46:46，`99e3e1f` 段，与 §3.3(a) 同一事故，非独立缺陷） |
| **P2-A~F** | 暂停/swipe 降级 / 邀请 stale 重试 / 输入框入口重试 / resume 重连 / QQ 音乐搜索回退 / 补漏锚点归一 | **暂停/恢复路径本轮真实发生并验证；其余未复现** | 暂停：`12-22 23:58:59 !stop → paused: True` + `Stopping event processing: runtime is paused by !stop`；恢复：`12-23 00:07:22 !stop → paused: False` + `Timer manager resumed`；补跑：`_skip_expired_repeat_timers` → `Timer notice_0 / keyword_0 skipped backlog during pause, rescheduled to 2026-12-24 00:00:00`（**这就是 12-23 00:00 整点 Timer 未触发的唯一原因**）；swipe 降级 `sweep:553`=2（旧构建）；其余 P2-A~F 旧签名 24h 内 0 命中 |
| **O1~O8** | avatar_card 复发 / P2-C marker 频率 / Timer 运营态 / 礼物去重 / 其它 / D 级核对 / rescan stale `userRoot` / 无线 ADB 链路稳定性 | **O1 旧构建复发 1 次；O2/O4 发生但自愈；O7 无线 ADB 链路仍稳态** | O1：`avatar_card:690 Seat N: tapping the avatar did not open a seat card within Ns`=1（12-22 10:40:53，`99e3e1f` 段）；O2（`verify_focus_consistency`）=2（12-22 10:58:17 旧构建；12-23 08:55:25 当前构建，5s 后自洽）；O3 Timer 运营态：`timers_running: true`，24h 整点 23 成功 + 1 暂停顺延（§health 4）；O5 D 级核对：`room_name_in_dialog`=35、`Online users count mismatch`=17、`play_mode_key drift`=2（均为 D/I 级记录，非 W/E）；O7 rescan：`Visible seat band changed while seat identity is unknown`=5（01:37:22 / 02:18:22 / 03:30:47 / 08:54:19 / 08:54:54）→ **事件驱动，非周期**；`expand_rescan_and_collapse`=13；O8 无线 ADB：4 次快照恒为 1 条手机 transport，Appium 已连续运行 1 天 09:16，看门狗 0 输出 |
| **run70 观察项①** | `react_to_page` 非就绪空窗 | **已消除（#620 生效，已证实）** | 见 §4：旧构建 14 次告警 + 13 次 press_back + 1 次强制关闭；当前构建 **0/0/0**，且 09:09:42–09:10:40 的 58s 真实非就绪窗口未触发误判 |
| **run70 观察项②** | 座位身份冲突幽灵（seat 7 / seat 9 同显一人） | **本轮在旧构建复现 1 次；当前构建未复现** | `_apply_snapshot:717 Seat identity conflict: 'Outlier' read on seats [N, N]`=1、`_apply_snapshot:762 Seat N: clearing ghost duplicate of 'Outlier'`=1，**均 12-23 00:11:19（`ac66fe3`）**；关联 `apply_probe_result:471`=1（00:08:41，同一窗口）；当前构建 C 段 **0**；未见对 `get_user_seat` / `accompany_user` 的功能影响（该窗口的命令失败均为业务拒绝） |
| **run70 观察项③** | `state.ready` gap | **当前构建为历轮最优；旧构建两段长空窗已归因** | C：n=17,774、max 82.0s、>30=30、**>90=0、>300=0**（run71 为 118s / >90=1；run69/run70 曾见 2185s、391s）；C-1：max 517.0s（= 人工 `!stop` 暂停 23:58:59→00:07:36）、414s（= 非就绪风暴 + 强制关闭 00:14:22→00:21:16）、>90=11、>300=2；A：n=43,622、max 517.0s、>30=125、>90=13、>300=2 |
| **run71 §9 第 6 项** | 12-21 22:26–22:41 旧构建 ADB transport 失效根因未完全证实 | **12-22 09:46 出现同类但成因不同的一次会话失效并自愈；此后 24h 未再复现** | 见 §3.3(a)：错误原文是「uiautomator2 instrumentation process is not running」→「A session is either terminated or not started」，**与 12-21 的 ADB transport 失效并非同一签名**；根因仍未完全证实（**未验证**），但看门狗的 `adb_repair` 路径 24h 内零触发，故「看门狗是否真能修复」仍属**未验证** |

---

## 6. 整点 Timer 与业务健康核对（详见 health report §4）

- 24h 窗口 24 个整点时隙：**23 成功 + 1 个因人工 `!stop` 暂停顺延（12-23 00:00）+ 0 功能失败**。
- `timers_running: true`（4 次快照一致）→ 核对适用。
- `Application stopped` = 0（两次部署均为硬切换）；`logger 设置完成` = 4（= 3 个构建 × 2 个 handler）；`Loaded 33 timers` = 4；`Timer manager started` = 2。
- `play_mode_key drift`（D 级）= 2（均旧构建）；`room_name_in_dialog`（D 级）= 35；`Online users count mismatch`（D 级）= 17；`_toggle` = 0。
- `ui_lock` / `chat_backfill` 锁平衡：105 acquire = 105 release，7 种 reason 逐项配平（event 33/33、command 22/22、chat_backfill 22/22、seat_expansion 13/13、seat_auto_invite 12/12、seat_inspect 2/2、seat_check 1/1）。

---

## 7. GitHub issue 巡检（只读查询）

查询时间：**2026-12-23 09:18:07 CST**（本地时钟；远端首快照 09:20:38 之前）。

```text
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open
（空输出）
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50
（空输出）
$ gh pr list --repo forchain/UShareIPlay --state open
（空输出）
```

**结论【已证实】：本轮 issue 清单为空，open PR 清单也为空。**
- run71 的 #610 / #611–#615 已全部关闭；#618 已由 PR #619 关闭；#620 已合并（`8c066ab`）。
- 本阶段仅做只读查询：**未**切账号、**未**改/关 issue、**未**新建 issue、**未**合并 PR、**未**创建 issue。
- 因此判定条件 ④（需要修的 open issue）**不成立**。

---

## 8. 判定

### 8.1 A 触发条件逐条核对（run71 §1 口径）

| # | 触发条件 | 本轮结论 | 依据 |
|---:|---|---|---|
| ① | 官方窗口内存在**周期性/轮询驱动**的 WARNING/ERROR | **不成立** | §3.2：29 类签名逐条时间分布聚类，**无固定间隔/整点重复**；重复项均为事件驱动或同一操作内成对重试；看门狗稳态零输出 |
| ② | Traceback 增长 / 当前构建新发 Traceback | **不成立** | 24h 主日志、chat 日志、三个构建段 **Traceback 全部 = 0** |
| ③ | 可复现功能缺陷或服务行为异常 | **不成立** | 当前构建 14 条非 INFO 全部孤立（00:41 / 01:00 / 02:41 / 03:29 / 07:29 / 08:55）且自愈；24h 命令失败 23 条**全部为业务拒绝**（`no empty adjacent seat` / `已经是管理员了` / `not found on any seat` / 歌单占用）；当前构建命令 ok=20 / fail=2（2 条均为业务拒绝） |
| ④ | 需要修的 open issue（含 ready-for-agent） | **不成立** | §7：三类查询全空 |
| ⑤ | 服务进程健康但行为异常 | **不成立** | health report §8：进程连续、Appium ready、adb 双设备、status.json 收敛、锁平衡、24 个整点时隙 23 成功 |
| ⑥ | #620 引入新缺陷或未真正消除原观察项 | **不成立** | §4：#620 消除了观察项①（旧 14+13+1 → 当前 0/0/0），且 58s 真实非就绪窗口未被误判；当前构建 0 条新签名可归因于 #620 新代码路径 |

### 8.2 判定

> ## **判定：B（仅观察，无必修项）**
>
> 当前构建 `8c066ab`（#620）部署后运行 8h54m：主日志 2,129 行 / W=12 / E=2 / Traceback=0；events 53,539 条 **全 INFO**；`state.ready` max gap 82s（>90=0、>300=0，历轮最优）；24 个整点时隙 23 成功 + 1 个人工暂停顺延；看门狗连续 1 天 09:16 稳态零输出；GitHub issue/PR 清单为空。**无任何必修项进入修复链。**

**⇒ 编排者本轮应跳过「修复 / PR / 验收 / 部署 / 收尾」中的代码修复链，仅保留必要的归档/结项动作。**

### 8.3 观察项（不进入修复链，下一轮跟踪）

| 编号 | 现象 | 频次 | 跟踪要点 |
|---|---|---|---|
| **OBS-1** | uiautomator2 会话失效 4 连击后自愈（`instrumentation process is not running` → `NoSuchDriverError`） | 12-22 09:46 一次（`99e3e1f` 段），此后 24h 零复发 | 是否复发；与 12-21 22:26 ADB transport 事故的根因是否同一 |
| **OBS-2** | 房间资料窗标题/主题入口连续失败（`switch_and_click` E×2 + `ensure_open` W×2 + `wait_for_element_clickable` W×2 + `_flush_row` W×1） | 12-23 00:41 一次（当前构建，唯一 E 来源） | 是否形成周期性；标题退避重试 10 分钟是否成功（09:10:47 已成功） |
| **OBS-3** | `drawer_session 打不开在线用户抽屉` | 当前构建 2 次（02:41:47、03:29:33），均 +4s 自愈 | 频率是否上升 |
| **OBS-4** | 座位身份未知（无数字座位标签）触发全量重扫 + `verify_focus_consistency` 背离告警 | 当前构建 5 次重扫 + 1 次 W（08:55:25 自洽） | 与「座位编号身份脆弱」这一已知结构性问题相关，关注频次 |
| **OBS-5** | run69-P2 雷达 30s 超时取证分支仍无真机样本 | happy path 已 3 次成功，超时分支 0 样本 | 需要一次真实的雷达页卡死才能验证取证链路 |

---

## 9. 下一轮关注点

1. **#620 长期回归**：持续跟踪 `Soul room page missing message_content anchor` 与 `Non-ready … pressed back` 在当前构建的计数（本轮均为 0）；一旦出现即为回归信号，必须立刻升级为必修。当前构建仅 8h54m，样本不足。
2. **12-23 00:00 顺延的 `notice_0` / `keyword_0`**：已 rescheduled 到 2026-12-24 00:00:00，下一轮确认是否按时执行。
3. **无线 ADB 链路**：Appium 自 12-22 00:13:50 起已连续运行 1 天 09:16，看门狗的 `adb_repair` 一次都没触发 → 修复路径仍**未验证**，需专门的破坏性验收节点回答（#615 T6.2 同口径）。
4. **OBS-1~OBS-5 的复发频次**（尤其是 OBS-2 的房间资料窗失败是否周期化）。
5. **整点 Timer 保持逐时核对**：`timers_running` 为 true 时适用；人工 `!stop` 造成的顺延不计缺陷但需在报告里写明。
6. **构建分段口径继续沿用**：每次部署后必须按构建归属统计，禁止把旧构建签名记到当前构建头上。

---

## 10. 报告纪律自检

| 项 | 状态 |
|---|---|
| 每条结论标注 **已证实 / 推断 / 未验证** | ✅ §4.5 逐维度标注；§5 每行给出「结论 + 证据」 |
| 未把「无样本」写成「已修复」 | ✅ run69-P1 / P2 / M2/M3/W1 / run71 §9-6 均写「未复现 / 未触发 / 未验证」；run69-P2 明确写「超时取证分支仍未触发」 |
| 周期性 WARNING 判定重新做、不沿用 run70/run71 结论 | ✅ §3.2 逐签名时间分布聚类（29 类） |
| 三段统计 + 构建分段归属 | ✅ §1.1 / §1.2 / §2 |
| `C_not_B` 计数 | ✅ §1.3：**C_not_B = 0**（C ⊆ B）；另给出 `B_not_C` = 78,576 events / 7,907 行日志 |
| #620 修复效果复核 | ✅ §4（含 58s 非就绪窗口的直接对照） |
| issue 清单（编号 + 标题 + URL，或明确写「本轮为空」） | ✅ §7：**本轮为空**，附三条查询命令与时间戳 |
| 巡检脚本资源口径 | ✅ health report §6（files / 行数 / 字节 / 耗时 / maxrss / 目录清单） |
| 未 `git add` / `git commit` / `git push` / 未建分支 worktree / 未碰 `.commandcode/` | ✅ 本阶段仅新增两份 `docs/patrol/run73-*.md` |
