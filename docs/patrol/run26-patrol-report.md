# run26 巡检报告（24h 日志复核，只读取证）

- Run id：`run_ab6e7a7ffec4`；主控 task：`task_bf5bea1f12e9`；dispatch：`ctx_a5abc1f74a0f`。
- 时间基准：远端 `2026-12-13 05:10:45 CST`（`date +%Z` = `CST`，UTC+08:00）。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-12 05:10:45 → 2026-12-13 05:10:45 CST`（实际首末记录 `12-12 05:11:57 → 12-13 05:09:44`）。
  - **段 B｜run25 部署后的新构建段**：`2026-12-13 01:29:13`（新 PID 1276969 起）`→ 05:09:44 CST`，实际首末记录 `01:29:27 → 05:09:44`，约 **3h40m17s**。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 远端仓库 HEAD：`d3e8feb3`（PR #580 合并部署提交）；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 记录口径沿用 run24/run25：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；服务日志级别写法 `[D]__init__`（`]` 后无空格）、聊天日志 `[I] `（`]` 后有空格），脚本用同一正则 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\] ?` 两者均正确解析。分档沿用【已证实】/【推断】/【未验证】。
- 分析脚本（远端 `/tmp`，只读）：`/tmp/an26.py`（段 A/段 B 分布、签名聚合、chat）、`/tmp/an26b.py`（补漏 release 时间戳、严格跨路径回声、服务日志连续性、段 B 逐条原文）。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=7688，D=3080 / I=4340 / **W=152 / E=67** / C=49，`Traceback`=15。**高位 W/E 全部落在 12-13 01:29 新构建之前**（主要是 00:10–00:34 的 run25 P1 死循环 + 12-12 23:06 的 P2 崩溃 + 旧构建周期性 WARNING），非新问题。 |
| 段 B｜新构建段（3h40m） | n=862，D=288 / I=567 / **W=3 / E=1** / C=3，`Traceback`=**0**。全部异常均为**单次、行为触发、自愈**，无一个签名重复出现。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：段 B `座位面板按钮不在页面`=0、`_toggle 未找到座位面板按钮`=0、`avatar_card`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan`/`_request_full_scan` 仅由专注人数变化触发（6 次/5 次，全部 I 级）。 |
| P2（Appium `adbExec` 20s 崩溃） | **窗口内未复发**【已证实】：段 B `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、`Service unavailable`=0；远端代码 `adbExecTimeout=60_000` 已生效。外部根因【未验证】。 |
| P3（在线人数不一致 WARNING） | **已清零**【已证实】：段 B 同签名 `[W]`=**0**，`[D]`=1（04:17:44），符合降级预期。 |
| run24 两条周期性 WARNING | **未复发**【已证实】：段 B `room_name_in_dialog` W=0（仅 5 次 D 探针）、`play_mode_key drift`=0；`Playing indicator`=0、`playlist songtext`=0。 |
| chat 重复 | 段 A：556 条 / 去重 373 / 重复对 183（32.9%），dt=0 56 对，严格跨路径回声 46，远距>600s 64；段 B：45 条 / 去重 43 / 重复对 2（4.4%），dt=0 1 对，严格跨路径回声 **0**，远距 0。 |
| **修复链判定** | **本轮无真实问题（仅孤立自愈/一次性异常）→ 跳过修复链，直接进入收尾**（无代码改动、无 PR、无部署）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一个签名反复出现（周期性）= 真问题，即使不是 ERROR。孤立的、自愈型的单次告警标为「自愈/可接受」并给出理由。
- 段 A 是**滚动 24 小时**（`12-12 05:10 → 12-13 05:10`），与 run25 的**自然日窗口**（`12-12 00:00 → 12-13 00:00`）不同：run25 窗口**不含** 12-13 00:10–00:34 的 P1 死循环，本段 A **包含**该段，因此段 A 的 W/E/Traceback 天然高于 run25 基线，不能直接对比绝对值，只能看「落在新构建前/后」。
- 段 B 才是判断 run25 修复是否生效的主依据（新构建 `01:29:13` 起）。

---

## 2. 段 A｜24h 全窗口

### 2.1 记录分布（合计 7688 条）

| 文件 | 记录 | D | I | W | E | C | 时段 |
|---|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay.log`（新构建） | 862 | 288 | 567 | 3 | 1 | 3 | 01:29:27→05:09:44 |
| `UShareIPlay_2026-12-12_11-07-43.log` | 1030 | 400 | 607 | 17 | 1 | 5 | 05:11:57→11:07:43 |
| `UShareIPlay_2026-12-12_11-35-00.log` | 487 | 200 | 284 | 2 | 0 | 1 | 11:09:08→11:35:00 |
| `UShareIPlay_2026-12-12_15-52-46.log` | 1400 | 621 | 757 | 6 | 0 | 16 | 11:36:48→15:52:46 |
| `UShareIPlay_2026-12-12_18-14-32.log` | 1237 | 516 | 678 | 33 | 0 | 10 | 15:55:55→18:14:32 |
| `UShareIPlay_2026-12-12_21-10-21.log` | 1170 | 480 | 669 | 12 | 2 | 7 | 18:17:05→21:10:21 |
| `UShareIPlay_2026-12-13_01-26-17.log` | 1502 | 575 | 778 | 79 | 63 | 7 | 21:12:38→01:26:17 |
| **合计** | **7688** | **3080** | **4340** | **152** | **67** | **49** | — |

- `Traceback` 15 条，**全部**在 `UShareIPlay_2026-12-13_01-26-17.log`（新构建前）。
- 对比 run25 自然日基线（7304 = D2906/I4248/W89/E10/C51、Traceback 1）：段 A 的 W/E/Traceback 更高，原因是窗口包含 12-13 00:10–00:34 的旧构建 P1 死循环（见 2.2），**不是新问题**。

### 2.2 段 A 的 W/E/C 来源分解（按签名，count≥2）

| 签名 | 级别 | 次数 | 时间点（节选） | 归属 |
|---|---|---:|---|---|
| `wait_for_any_element ['party_setting_title','party_setting_button'] 超时` | E | 28 | 12-13 00:11:55→00:34:20 | **旧构建 P1 死循环**（新构建前） |
| `react_to_page - No events triggered, pressed back` | W | 24 | 12-12 08:59…22:54 + 12-13 00:10:31→00:34:31 + 01:10:36 | 旧构建 P1 下游（末次 01:10:36 亦新构建前） |
| `_toggle - 未找到座位面板按钮` | W | 18 | 12-12 08:59…22:54 + 12-13 00:11:45→00:33:58 + 01:10:35 | 旧构建 P1 下游 |
| `ensure_synced_on_return - Room profile not grounded` | W | 15 | 12-12 17:31:13 + 12-13 00:12:14→00:34:28 | 旧构建 P1 下游 |
| `avatar_card - Seat 9: tapping avatar did not open seat card` | E | 14 | 12-13 00:11:44→00:33:57 | 旧构建 P1 根因 |
| `expand_rescan_and_collapse - Error ... Traceback` | E | 14 | 12-13 00:11:45→00:33:57 | 旧构建 P1（含 Traceback） |
| `wait_for_element_clickable - party_setting_button 未找到` | W | 14 | 12-13 00:12:12→00:34:25 | 旧构建 P1 下游 |
| `drawer_session - 打不开在线用户抽屉` | W | 14 | 12-13 00:12:15→00:34:29 | 旧构建 P1 下游 |
| `wait_for_element - room_name_in_dialog 未找到(2s)` | W | 10 | 12-12 11:10:30→20:45:57 | run24 遗留（旧构建；新构建已降 DEBUG） |
| `_read_playlist_items - Error getting song/singer text` | W | 9 | 12-12 06:00→08:00 | 旧构建（#576 已修） |
| `_do_refresh_online_users - Online users count mismatch` | W | 7 | 12-12 06:17:09→22:52:19 | 旧构建 P3（新构建前，均已降级） |
| `_init_driver - 初始化 Appium Remote Driver 失败` | E | 3 | 12-12 23:06:59 / 23:07:21 / 23:07:41 | **P2 崩溃（旧构建，新构建前）** |
| `get_playlist_info - Playing indicator invisible` | W | 3 | 12-12 06:00:36 / 12:00:52 / 13:00:48 | 旧构建（#577 已修） |
| `get_playlist_info - play_mode_key drift` | W | 3 | 12-12 11:11:52 / 12:00:47 / 19:00:53 | 旧构建（#579 已修） |
| `_handle_occupied_seat - No occupant for seat N` | W | 3 | 12-12 10:31:46 / 16:03:19 / 17:34:21 | 低频预期路径 |
| `sweep - 达到最大滑动次数` | W | 3 | 12-12 16:04:47 / 17:33:50 / 20:46:23 | 低频预期路径 |
| `handle - Failed to find greet button` | W | 3 | 12-12 17:34:21 / 20:49:29 / 22:53:52 | 低频／P1 下游 |
| `update_online_users - User entered/left`（C） | C | 多数 | 全天 | 正常进出房广播（非告警） |

> **关键事实【已证实】**：上表所有 E/W 高位签名的时间戳**均早于 12-13 01:29:13 新构建部署**（P1 死循环 00:10–00:34、P2 崩溃 23:06–23:07、旧构建周期性 WARNING 覆盖 12-12 全天）。段 A 的高计数是 run25 已修复问题的历史残留，不是本轮新缺陷。

### 2.3 段 A 的可用性事件与连续性

- `app_stopped`（`stop:401 - Application stopped`）出现 4 次：`11:07:43`、`11:35:00`、`15:52:46`（历史轮转/重启）与 **`23:07:42`（P2 崩溃）**；对应 `logger_init` 每次重启成对出现。
- `timed out after 20000ms` = **2**（`23:06:59`、`23:07:21`），`_init_driver` 失败 = 3（`23:06:59`/`23:07:21`/`23:07:41`）——即 run25 报告的 P2 崩溃事件，已由 run25 health 于 `00:06:34` 重启 Appium、`00:10:28` SharePlay 自动重连。
- `gaps>300s` = 19（最大 525s），均为业务空闲静默（音乐/聊天节奏），非停摆。

---

## 3. 段 B｜run25 部署后的新构建段（主判定依据）

窗口 `2026-12-13 01:29:27 → 05:09:44`，约 **3 小时 40 分**。

```
=== SEG_B_NEWBUILD ===
records=862 D=288 I=567 W=3 E=1 C=3 Traceback=0
range=12-13 01:29:27 -> 12-13 05:09:44
```

### 3.1 段 B 全部异常（W/E/C，共 7 条，均为 x1）

| 时间 | 级别 | 原文 | 定性 |
|---|---|---|---|
| 01:39:25 | W | `verify_focus_consistency:624 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [1, 9, 10, 11, 12]); ledger reopened, will re-scan after 10.0s` | 专注人数 4→5 变化瞬间快照领先，单次，随后按 10s 重扫自愈；与 run25 部署报告「残留」一致 |
| 01:48:39 | C | `update_online_users:237 - User entered: Chainer` | 正常进房广播 |
| 01:49:16 | W | `wait_for_element_clickable:114 - Clickable element input_box_entry:...tvChat not found within 10 seconds` | 一次性 UI 瞬态（正处座位/资料卡操作），非周期 |
| 01:49:16 | E | `send_message:154 - cannot find input box entry, might be in loading` | 同上，单次；run25 部署窗口也出现过同类一次 |
| 01:49:26 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:...iv_close not found within 1.5 seconds` | 既有 `dismiss_admin_confirm` 兜底等待，改用 `close_button` 收起成功 |
| 02:10:19 | C | `update_online_users:231 - User left: 𝐎𝐫𝐞𝐨.！🍪` | 正常离房广播 |
| 03:15:18 | C | `update_online_users:231 - User left: Macaron` | 正常离房广播 |

**无任何签名在这 3 小时 40 分内出现 ≥2 次** → 段 B 没有周期性刷屏。

### 3.2 重点签名逐项计数（段 B）

| 签名 | 段 A（24h） | 段 B（新构建） | 段 B 判定 |
|---|---:|---:|---|
| `ensure_synced_on_return`（P1 下游） | 15（W15） | **0** | 未回退 |
| `avatar_card`（P1 根因） | 28（E28） | **0** | 未回退 |
| `座位面板按钮不在页面`（P1 清障失败） | 29（D25/E2/I2） | **0** | 未回退 |
| `_toggle 未找到座位面板按钮`（P1 下游） | 20（W20） | **0** | 未回退 |
| `react_to_page No events triggered`（P4 兜底） | 24（W24） | **0** | P4 兜底不再高频 |
| `expand_rescan_and_collapse` | 50（I36/E14） | 6（I6，E0） | 全部由专注人数变化触发：01:30:26,01:39:24,01:40:18,01:50:33,02:10:11,03:15:11 |
| `_request_full_scan` / `Focus divergence` | 50 / 35（I） | 6 / 5（I） | 同上，由人数变化触发 |
| `drawer_session` | 89（I75/W14） | 8（I8，W0） | 行为触发，无 W |
| `party_setting_button`/`partySettingBtn` | 55 / 14（W14） | 2 / **0**（仅 D2） | 无 W/E |
| `wait_for_element_clickable … not found` | 54（W37/D17） | 3（D1/W2） | 仅 01:30:39/01:49:16/01:49:26 单次 |
| `timed out after 20000ms`（P2） | 2（E2） | **0** | 20s 崩溃未复发 |
| `uncaughtException`（P2） | 0 | **0** | — |
| `初始化 Appium Remote Driver 失败` | 3（E3） | **0** | — |
| `Service unavailable` | 0 | **0** | — |
| `Online users count mismatch`（P3） | 8（W7/D1） | 1（**W0/D1**，04:17:44） | W 已清零，D 有样本，符合降级 |
| `still mismatched after retry` | 0 | **0** | 自愈路径无升级 |
| `room_name_in_dialog` | 57（D47/W10） | 5（**D5/W0**） | run24 WARNING 未复发（仅 D 探针） |
| `play_mode_key drift` | 5（W5） | **0** | run24 WARNING 未复发 |
| `Playing indicator invisible` | 3（W3） | **0** | #577 保持 |
| `Error getting song/singer text` | 9（W9） | **0** | #576 保持 |
| `Traceback` | 15 | **0** | 无异常栈 |

### 3.3 段 B 连续性与重启核查

- `logger_init`（`AppHandler logger 设置完成`）在段 B **只在 01:29:27 出现一次**（启动）→ 期间**无重启**。
- `Application stopped` 段 B **0 次**；`Service unavailable` **0 次**。
- `gaps>300s` = 5：`02:23:54→02:29:16(322s)`、`03:02:58→03:08:42(344s)`、`03:26:51→03:34:26(455s)`、`03:41:34→03:46:43(309s)`、`05:02:32→05:07:35(303s)`，最大 455s，均属业务空闲静默（无日志可写），非停摆。
- 进程侧佐证（health 报告 §1/§3）：SharePlay `1276939/1276966/1276969` 自 01:29:12/13 全程未变；Appium `1258755/1258763` 自 00:06:34/35 未变。

---

## 4. run25 修复项保持性核对（本轮核心）

| 项 | run25 修复 | 段 B 实测 | 判定 |
|---|---|---|---|
| **P1** 座位面板/重扫失败死循环 | 局部降级 + 清障 + 失败退避/背离熔断（d3e8feb） | 清障/`avatar_card`/`_toggle`/`ensure_synced`/`react_to_page`/`Traceback` **全为 0**；`expand_rescan` 仅 6 次且全部由人数变化触发（I 级） | **保持**【已证实】 |
| **P2** Appium `adbExec` 20s 崩溃 | `adbExecTimeout` 20s→60s（`container.py:150/386`，远端代码已含） | `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、窗口内无重启 | **窗口内保持**【已证实】；外部链路根因【未验证】 |
| **P3** 在线人数不一致 WARNING | 降为 DEBUG，保留重试/自愈 | 同签名 `[W]`=0、`[D]`=1（04:17:44） | **保持**【已证实】 |
| **run24** `room_name_in_dialog` | #579 降 DEBUG | `[W]`=0，仅 5 次 D 探针（01:30:39/02:02:25/03:02:49/04:02:25/05:02:23） | **保持**【已证实】 |
| **run24** `play_mode_key drift` | #579 初始化改 INFO | 0 | **保持**【已证实】 |
| #576 `Error getting song/singer text` / #577 `Playing indicator` | 已修 | 0 / 0 | **保持**【已证实】 |

---

## 5. chat 日志复核

### 5.1 段 A｜24h 汇总（滚动窗口）

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 556 / 373 / **183** |
| 重复率 | **32.9%** |
| 分桶 A / B / C（A=间隔≤300s 且含 W；B=间隔≤60s；C=间隔>60s） | 84 / 14 / 85 |
| 同秒 `dt=0` 对 | 56 |
| 严格跨路径回声（release 落在 t1<t2 之间且 t2-release≤90s、dt>0） | **46** |
| 远距回读 `dt>600s` | 64 |
| `released: chat_backfill` 次数（服务日志） | 66 |

> 说明：段 A 为滚动 24h（含 12-12 全天 + 12-13 凌晨），重复/远距计数高于 run25 自然日汇总（557/421/136、回声 42、远距 25）主要因为窗口起点不同且包含补漏高发时段；这些是**旧构建历史 chat 行为**，本轮不据此判定新构建回归。

### 5.2 段 B｜新构建段

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 45 / 43 / **2** |
| 重复率 | **4.4%** |
| 分桶 A / B / C | 0 / 1 / 1 |
| 同秒 `dt=0` 对 | 1 |
| **严格跨路径回声** | **0** |
| 远距回读 `dt>600s` | 0 |
| `released: chat_backfill` | 2（01:44:10、01:50:43） |

- 2 对重复：一对为 `01:30:28` 同秒同批落盘（「游乐场中奖公告」），属既有「同批补漏落盘」设计内行为（run24 已判定不按文本全局去重以免误杀合法同文本公告）；另一对为用户真实重复发言（非 release 回声，dt<600s）。
- **严格跨路径回声 = 0**，与 run25 部署报告「回声 0、重复率 6.5%」方向一致（本轮 4.4%，更低）→ **chat 修复无回退**【已证实】。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 段 B `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到座位面板按钮`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan`/`_request_full_scan` 仅由专注人数变化触发（6/5 次，I 级）。**【已证实】未回退。**
- 段 A 中的 14 轮死循环（00:10–00:34）与各下游签名均为**新构建部署前**旧构建历史，已由 #580 修复。

### P2【已修复，窗口内保持】Appium `adbExec` 20s 超时崩溃
- 段 B 无 `timed out after 20000ms` / `uncaughtException` / `_init_driver` E / 重启；远端 `adbExecTimeout=60_000` 生效。**【已证实】窗口内保持；外部 Tailscale/adb 链路根因【未验证】。**

### P3【已修复，保持】`_do_refresh_online_users - Online users count mismatch`
- 段 B `[W]`=0、`[D]`=1。**【已证实】符合预期。**

### P4–P7【保持】`react_to_page` / `ensure_synced_on_return` / `drawer_session` / `_toggle` 下游
- 段 B 除 `drawer_session` 8 次 I 级（行为触发）外均为 0；作为 P1 下游已随 P1 收敛。**【已证实】。**

### P8【观察】`verify_focus_consistency` 单次 W（01:39:25）
- 专注人数变化瞬间快照领先于 UI 计数，单次、随后 10s 重扫自愈；**自愈/可接受**。若后续轮次频次升高需单独定根因。【已证实】单次。

### P9【观察】`send_message`/`input_box_entry` 单次 E+W、`close_button_1` 单次 W（01:49）
- 一次性 UI 瞬态（正处座位/资料卡操作），非周期；**【已证实】自愈/可接受**（run25 部署窗口亦出现同类一次）。

### P10【信息】段 A 的旧构建周期性 WARNING（`room_name_in_dialog` W10、`play_mode_key drift` W5、`Playing indicator` W3、`songtext` W9、`online mismatch` W7）
- 全部早于新构建；段 B 全部为 0（或降 D）。**【已证实】未复发。**

### P11【信息】常规进出房广播（C 级 `update_online_users`）
- 段 B 3 条（Chainer 进、Oreo 离、Macaron 离），属正常在线状态广播，非告警。

---

## 7. 结论

1. **服务健康**：Appium 200/ready、adb 两台 `device`、SharePlay 新构建三进程自 01:29 存活且未重启、主日志持续输出（详见 `run26-health-report.md`）。
2. **run25 P1/P2/P3 修复在新构建段（3h40m）全部保持**：P1 各类清障/重扫/Traceback 签名归零、P2 的 20s 崩溃未复发、P3 的 WARNING 已清零且 DEBUG 有样本；run24 两条周期性 WARNING 及 #576/#577 均未复发。
3. **本轮没有发现真实问题**：段 B 仅 3 条 W + 1 条 E，全部单次、行为触发、自愈（`verify_focus_consistency` 单次、`input_box_entry`/`send_message` 瞬态、`close_button_1` 兜底），无任何签名重复出现（周期性）。
4. **段 A 的高 W/E/Traceback 是窗口包含旧构建历史**（00:10–00:34 P1 死循环、23:06–23:07 P2 崩溃、旧构建周期性 WARNING），非新缺陷。
5. **处置**：按任务 §3.4「无真实问题 → 跳过修复链」，直接启动收尾子任务（任务 `run26 收尾`）：本轮**无代码改动、无 PR、无部署**，只需归档本报告 + 健康报告 + 清理临时 worktree/agent。

### 换算分档总览
- 【已证实】服务健康；run25 P1/P2(窗口内)/P3 修复保持；run24 WARNING 未复发；chat 回声 0、重复率 4.4%；段 B 无周期签名。
- 【推断】段 A 高位告警的归因为「窗口包含旧构建历史」；`verify_focus_consistency` 单次 W 为人数变化快照领先。
- 【未验证】P2 外部 Tailscale/adb 链路 >60s 停顿的未来复发；Appium 进程守护（远端运维，本轮未改）。
