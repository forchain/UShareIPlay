# run27 巡检报告（24h 日志复核，只读取证）

- Run id：`run_4adedfd89b`；主控 task：`task_ddd66eae0213`；dispatch：`ctx_b25073869770`。
- 时间基准：远端 `2026-12-13 10:11:21 CST`（`date +%Z` = `CST`，UTC+08:00）。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-12 10:06:42 → 2026-12-13 10:06:42 CST`（实际首末记录 `12-12 10:09:48 → 12-13 10:05:06`）。
  - **段 B｜当前构建段**：`2026-12-13 01:29:13`（run25 部署新 PID 1276969 起）`→ 10:05:06 CST`，实际首末记录 `01:29:27 → 10:05:06`，约 **8h35m39s**。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 远端仓库 HEAD：`d3e8feb3`（`fix(run25): 收口座位面板重扫死循环与周期性 WARNING (#580)`）；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；正则 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\] ?(.*)$`（兼容服务日志 `[D]__init__` 无空格、chat.log `[I] ` 有空格）。分档沿用【已证实】/【推断】/【未验证】。
- 分析脚本（远端 `/tmp`，只读）：`/tmp/an27.py`（段 A/B 分布、签名计数、gaps、段 B 逐条 W/E/C）、`/tmp/an27b.py`（段 A 的 W/E 签名聚合、logger/stop 时间点）、`/tmp/chat27.py`（跨全部 `chat*.log` 轮转文件 + release 时间戳 / 回声）。
- 补充说明：远端 logs 目录共有 531 个 `UShareIPlay*.log` / 372MB；本轮按 `mtime >= 窗口起点-6h` 只读最近 7 个文件（含当前活跃文件），不做全量扫描。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=7887，D=3176 / I=4450 / **W=147 / E=66** / C=48，`Traceback`=15。高位 W/E 全部落在 12-13 01:29 新构建之前（00:10–00:34 旧构建 P1 死循环 + 12-12 23:06 P2 崩溃 + 旧构建周期性 WARNING），非新问题。 |
| 段 B｜新构建段（8h35m） | n=1833，D=679 / I=1135 / **W=12 / E=1** / C=6，`Traceback`=**0**。无任何时间驱动的周期性签名；重复出现的两类 W 均为**事件驱动、每次都有成功兜底/后续成功路径**。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：段 B `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan` 9 次全部 I 级、由专注人数变化触发。 |
| P2（Appium `adbExec` 20s 崩溃） | **窗口内未复发**【已证实】：段 B `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、`Service unavailable`=0；远端 `adbExecTimeout=60_000` 已生效。外部根因【未验证】。 |
| P3（在线人数不一致 WARNING） | **保持**【已证实】：段 B 同签名 `[W]`=0，`[D]`=2（04:17:44、05:22:21，均 `scraped 3, expected 4` 后重试）。 |
| run24 两条周期性 WARNING | **未复发**【已证实】：段 B `room_name_in_dialog` W=0（11 次均为 D，其中 1 次 2s 未找到、10 次定时探针 Found）；`play_mode_key drift`=0。 |
| #576/#577 | **保持**【已证实】：`Error getting song/singer text`=0、`Playing indicator invisible`=0。 |
| 可用性 | **无重启**：段 B `logger 设置完成` 仅 01:29:27（SoulHandler+QQMusicHandler 各 1 行=一次启动），`Application stopped`=0；`gaps>300s` 19 个、最大 585s（一条长曲目播放间隔，非停摆）。 |
| chat 重复 | 段 A：577 条 / 去重 392 / 相邻重复对 185（32.1%），dt=0 55，严格跨路径回声 14，>600s 69，`released: chat_backfill` 68；段 B：104 条 / 去重 91 / 重复对 13（12.5%），dt=0 2，**严格跨路径回声 0**，>600s 10，`released: chat_backfill` 7。 |
| **修复链判定** | **本轮无真实问题（仅事件驱动/自愈型告警）→ 跳过修复链，直接进入收尾**（无代码改动、无 PR、无部署）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一个签名反复出现且由**时间/轮询驱动（周期性）**= 真问题，即使不是 ERROR。孤立或**事件驱动且每次自愈**的告警标为「自愈/可接受」，并给出理由与历史速率对照。
- 段 A 是滚动 24 小时，包含 run25 部署前的旧构建历史（00:10–00:34 P1 死循环、23:06–23:07 P2 崩溃），因此 W/E/Traceback 天然高于新构建段；**段 B 才是判断修复保持与新问题的唯一主依据**。
- 签名计数按归一化原文聚合（数字替换为 `N`）；`wait_for_element_clickable` 等包含大量 D 级探针，W/E 单独统计。

---

## 2. 段 A｜24h 全窗口

### 2.1 记录分布（合计 7887 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay.log`（新构建） | 1833 | 679 | 1135 | 12 | 1 | 6 | 0 | 01:29:27→10:05:06 |
| `UShareIPlay_2026-12-12_11-07-43.log` | 258 | 105 | 149 | 3 | 0 | 1 | 0 | 10:09:48→11:07:43 |
| `UShareIPlay_2026-12-12_11-35-00.log` | 487 | 200 | 284 | 2 | 0 | 1 | 0 | 11:09:08→11:35:00 |
| `UShareIPlay_2026-12-12_15-52-46.log` | 1400 | 621 | 757 | 6 | 0 | 16 | 0 | 11:36:48→15:52:46 |
| `UShareIPlay_2026-12-12_18-14-32.log` | 1237 | 516 | 678 | 33 | 0 | 10 | 0 | 15:55:55→18:14:32 |
| `UShareIPlay_2026-12-12_21-10-21.log` | 1170 | 480 | 669 | 12 | 2 | 7 | 1 | 18:17:05→21:10:21 |
| `UShareIPlay_2026-12-13_01-26-17.log` | 1502 | 575 | 778 | 79 | 63 | 7 | 14 | 21:12:38→01:26:17 |
| **合计** | **7887** | **3176** | **4450** | **147** | **66** | **48** | **15** | — |

- `Traceback` 15 条**全部**在新构建前：14 条落在 `01-26-17` 文件（P1 死循环的 `expand_rescan_and_collapse` 栈），1 条落在 `21-10-21` 文件。
- 与 run26 段 A（7688 条、W152/E67/TB15）相比量级一致；窗口整体后移约 5 小时，12-12 05:11–10:00 的历史已滑出。

### 2.2 段 A 的 W/E 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 归属 |
|---|---|---:|---|
| `react_to_page: No events triggered, pressed back` | W | 23 | 旧构建 P1 下游 / 早期路径 |
| `_toggle: 未找到座位面板按钮，无法切到 '收起'` | W | 17 | 旧构建 P1 下游 |
| `ensure_synced_on_return: Room profile not grounded` | W | 15 | 旧构建 P1 下游 |
| `wait_for_element_clickable: party_setting_button … not found` | W | 14 | 旧构建 P1 下游 |
| `drawer_session: … 打不开在线用户抽屉` | W | 14 | 旧构建 P1 下游 |
| `wait_for_element: room_name_in_dialog … not found(2s)` | W | 10 | run24 遗留（旧构建，已降 D） |
| `wait_for_element_clickable: close_button_1 … not found(1.5s)` | W | 9 | 既有弹窗兜底（事件驱动） |
| `_handle_occupied_seat: No occupant for seat N` | W | 6 | 既有座位检查时序（事件驱动） |
| `_do_refresh_online_users: Online users count mismatch` | W | 6 | 旧构建 P3（已降 D） |
| `handle: Failed to find greet button` | W | 4 | 低频预期路径 |
| `get_playlist_info: play_mode_key drift` | W | 3 | run24 遗留（旧构建） |
| `sweep: 达到最大滑动次数` | W | 3 | 低频预期路径 |
| `get_playlist_info: Playing indicator invisible` | W | 2 | #577（旧构建） |
| `_toggle: 未找到座位面板按钮，无法切到 '展开'` | W | 2 | 旧构建 P1 下游 |
| `try_enter_existing_party: 派对关闭了` | W | 2 | 低频预期路径 |
| `wait_for_element_clickable: input_box_entry … not found` | W | 2 | UI 瞬态 |
| `wait_for_any_element: ['party_setting_title','party_setting_button'] 超时` | E | 28 | **旧构建 P1 死循环（00:10–00:34）** |
| `avatar_card: Seat N: tapping the avatar did not open a seat card` | E | 14 | **旧构建 P1 根因** |
| `expand_rescan_and_collapse: Error … Traceback` | E | 14 | **旧构建 P1（含 Traceback）** |
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | 3 | **P2 崩溃（23:06–23:07）** |
| `send_message: cannot find input box entry` | E | 2 | UI 瞬态 |
| `_handle_occupied_seat: Souler … is already in seat N` | E | 2 | 低频预期路径 |
| `expand_and_find_desks: 座位面板按钮不在页面上` | E | 2 | 旧构建 P1 下游 |

> 说明：上表为 count≥2 的签名；段 A 另有 15 条单次 W、1 条单次 E 未列出。**所有高位 W/E 的时间戳均早于 12-13 01:29:13 新构建部署**（P1 死循环 00:10–00:34、P2 崩溃 23:06–23:07、旧构建周期性 WARNING 覆盖 12-12 全天）。

### 2.3 段 A 的可用性事件与连续性

- `logger 设置完成` 共 14 行 = **7 次进程启动**：`11:09:08`、`11:36:48`、`15:55:55`、`18:17:05`、`21:12:38`、`00:10:28`、`01:29:27`（每次 SoulHandler + QQMusicHandler 各 1 行）。
- `Application stopped` 4 次：`11:07:43`、`11:35:00`、`15:52:46`、`23:07:42`。其中 `23:07:42` 为 P2 崩溃，之后 `00:10:28` 重启；`01:29:27` 为 run25 部署新构建启动。
- `timed out after 20000ms` = 2（`23:06:59`、`23:07:21`），`_init_driver` 失败 = 3（`23:06:59/23:07:21/23:07:41`），即 run25 报告的 P2 崩溃事件（旧构建）。
- `gaps>300s` = 30，最大 **3766s**（`12-12 23:07:42 → 12-13 00:10:28`，P2 崩溃后的恢复空档）；其余 ≥300s 空档为业务空闲（音乐/聊天节奏），非新构建问题。

---

## 3. 段 B｜当前构建段（主判定依据）

窗口 `12-13 01:29:27 → 10:05:06`，约 **8 小时 35 分**。

```
records=1833 D=679 I=1135 W=12 E=1 C=6 Traceback=0
range=12-13 01:29:27 -> 12-13 10:05:06
```

### 3.1 段 B 全部 W/E/C 明细（19 条）

| 时间 | 级别 | 原文（首行） | 定性 |
|---|---|---|---|
| 01:39:25 | W | `verify_focus_consistency:624 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [1, 9, 10, 11, 12]); ledger reopened, will re-scan after 10.0s` | 专注人数 4→5 变化瞬间快照领先；单次，10s 重扫自愈（与 run26 同一事件） |
| 01:48:39 | C | `update_online_users:237 - User entered: Chainer` | 正常进房广播 |
| 01:49:16 | W | `wait_for_element_clickable:114 - Clickable element input_box_entry:…tvChat not found within 10 seconds` | UI 瞬态（座位/资料卡操作期），单次 |
| 01:49:16 | E | `send_message:154 - cannot find input box entry, might be in loading` | 同上，单次；后续发送成功 |
| 01:49:26 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 既有弹窗兜底，随后 `close_button` 收起成功 |
| 02:10:19 | C | `update_online_users:231 - User left: 𝐎𝐫𝐞𝐨.！🍪` | 正常离房广播 |
| 03:15:18 | C | `update_online_users:231 - User left: Macaron` | 正常离房广播 |
| 08:41:41 | C | `update_online_users:237 - User entered: 𝐎𝐫𝐞𝐨.！🍪` | 正常进房广播 |
| 08:41:57 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 进房座位检查时序；`08:42:14 accompany_user` 找到该用户，自愈 |
| 08:42:33 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 送礼弹窗兜底，`close_button` 成功 |
| 08:42:47 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`close_button` 成功 |
| 09:05:32 | C | `handle:72 - User returned: 𝐎𝐫𝐞𝐨.！🍪` | 正常返房 |
| 09:05:49 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 返房座位检查时序；自愈 |
| 09:05:49 | W | `handle:84 - Failed to find greet button` | 单次，低频预期路径 |
| 09:06:05 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`close_button` 成功 |
| 09:07:31 | C | `update_online_users:237 - User entered: Macaron` | 正常进房广播 |
| 09:07:48 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 座位命令后的检查时序；自愈 |
| 09:08:26 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 弹窗兜底，`close_button` 成功 |
| 09:08:38 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 弹窗兜底，`close_button` 成功 |

**无 `[E]` 除 01:49:16 的 `send_message` 1 条；无任何 `Traceback`。**

### 3.2 重点签名逐项计数

| 签名 | 段 A（24h） | 段 B（8h35m） | 段 B 判定 |
|---|---:|---:|---|
| `座位面板按钮不在页面`（P1 清障） | 28（D24/I2/E2） | **0** | 未回退 |
| `avatar_card`（P1 根因） | 14（E14） | **0** | 未回退 |
| `_toggle 未找到座位面板按钮`（P1 下游） | 19（W19） | **0** | 未回退 |
| `ensure_synced_on_return - Room profile not grounded` | 15（W15） | **0** | 未回退 |
| `react_to_page - No events triggered` | 30（D7/W23） | **0** | 未回退 |
| `expand_rescan_and_collapse` | 50（I36/E14） | 9（**I9/E0**） | 全部由专注人数变化触发：01:30:26、01:39:24、01:40:18、01:50:33、02:10:11、03:15:11、08:41:33、09:06:26、09:07:14 |
| `timed out after 20000ms`（P2） | 2（E2） | **0** | 20s 崩溃未复发 |
| `uncaughtException`（P2） | 0 | **0** | — |
| `初始化 Appium Remote Driver 失败`（P2） | 3（E3） | **0** | — |
| `Service unavailable` | 0 | **0** | — |
| `Online users count mismatch`（P3） | 8（D2/W6） | 2（**D2/W0**） | W 已清零，D 有样本，符合降级 |
| `still mismatched after retry` | 0 | **0** | 自愈路径无升级 |
| `room_name_in_dialog`（run24） | 57（D47/W10） | 11（**D11/W0**） | WARNING 未复发；1 次 2s 未找到（01:30:39）+ 10 次定时 Found 探针 |
| `play_mode_key drift`（run24） | 5（W5） | **0** | 未复发 |
| `Error getting song/singer text`（#576） | 0 | **0** | 保持 |
| `Playing indicator invisible`（#577） | 2（W2） | **0** | 保持 |
| `wait_for_element_clickable` 总 | 1064（D1035/W29） | 246（**D239/W7**） | 7 条 W = close_button_1 6 + input_box_entry 1 |
| `close_button_1 not found` | 11（W11） | 6（**W6**） | 事件驱动兜底，见 §3.5 |
| `_handle_occupied_seat` | 15（D7/W6/E2） | 6（**D3/W3/E0**） | W 全为 seat 10 "No occupant"，事件驱动 |
| `Failed to find greet button` | 4（W4） | 1（W1） | 单次 |
| `input_box_entry not found` | 170（D168/W2） | 32（**D31/W1**） | 单次 |
| `Traceback` | 15 | **0** | 无异常栈 |
| `released: chat_backfill` | 68 | 7 | chat 补漏释放 |

### 3.3 段 B 连续性与重启核查

- `logger 设置完成` 段 B **仅 01:29:27 出现 2 行**（SoulHandler + QQMusicHandler，同一次启动）→ 期间**无重启**。
- `Application stopped` 段 B **0 次**；`Service unavailable` **0 次**；`uncaughtException` **0 次**。
- 进程侧佐证（健康报告 §1/§3）：SharePlay `1276939/1276966/1276969` 自 01:29:12/13 全程未变；Appium `1258755/1258763` 自 00:06:34/35 未变。

### 3.4 `gaps>300s`（段 B，19 个，最大 585s）

| 区间 | 间隔 |
|---|---:|
| 02:23:54 → 02:29:16 | 322s |
| 03:02:58 → 03:08:42 | 344s |
| 03:26:51 → 03:34:26 | 455s |
| 03:41:34 → 03:46:43 | 309s |
| 05:02:32 → 05:07:35 | 303s |
| 05:09:44 → 05:15:19 | 335s |
| 05:15:19 → 05:22:15 | 416s |
| 05:44:54 → 05:50:27 | 333s |
| 05:50:27 → 05:56:05 | 338s |
| 06:07:00 → 06:12:07 | 307s |
| 06:16:03 → 06:21:08 | 305s |
| **06:21:08 → 06:30:53** | **585s（最大）** |
| 06:34:06 → 06:40:24 | 378s |
| 06:52:58 → 07:00:01 | 423s |
| 07:22:43 → 07:29:33 | 410s |
| 07:33:51 → 07:39:55 | 364s |
| 07:44:54 → 07:50:30 | 336s |
| 08:24:04 → 08:29:34 | 330s |
| 08:45:23 → 08:50:51 | 328s |

- 最大 585s **已证实为一条长曲目播放间隔**：`06:21:08 send_playing_message - Hidden "Mendelssohn: Violin Concerto …"` → `06:30:53 send_playing_message - Hidden "When The Love Falls …"`，中间无可记录行为，不是停摆。
- 其余 303–455s 空档集中在清晨/上午低活跃时段，均为业务空闲静默（run26 观测正常上限 455s，本轮 585s 已由长曲目解释）。

### 3.5 事件驱动重复签名的时间线核对

- **`close_button_1` 6 次**：`01:49:26`、`08:42:33`、`08:42:47`、`09:06:05`、`09:08:26`、`09:08:38`。逐条核对上下文：
  - `08:42:33` 送礼弹窗关闭 → 下一行 `Found clickable element: close_button` → `dismiss_gift_popup 送礼弹窗已收起`；
  - `08:42:47` 房管确认框关闭 → `close_button` 点击 → `dismiss_admin_confirm 房管确认框已收起`；
  - `09:06:05` 房管确认框、`09:08:26/09:08:38` 同类弹窗，均在 1–2s 内由 `close_button` 成功收起。
  - 结论：**既有双选择器兜底**，每次行为触发、每次自愈；段 A 历史 11 次（≈0.46/h），段 B 6 次（≈0.70/h），同量级，**非新回归**。
- **`_handle_occupied_seat - No occupant for seat 10` 3 次**：`08:41:57`（Oreo 进房）、`09:05:49`（Oreo 返房）、`09:07:48`（座位命令后检查）。每次之后均有 `accompany_user: Found user '𝐎𝐫𝐞𝐨.！🍪' at desk 5, right side` 或后续成功路径；段 A 历史 6 次（≈0.25/h），段 B 3 次（≈0.35/h），同量级。
  - 根因假设【推断】：`check_user_specific_seat` 展开座位面板后立即滚动并检查座位，占用者视图尚未稳定，导致 `_handle_occupied_seat` 判定 "No occupant"；随后较慢的 `accompany_user` 路径能正确找到用户。无功能失败。
- `verify_focus_consistency` 1 次（01:39:25）与 run26 段 B 的同一事件重合，10s 重扫自愈。
- `input_box_entry` W+E 各 1（01:49:16）为一次性 UI 瞬态，后续 `send_message` 成功。

---

## 4. run25 / run24 / #576/#577 保持性核对

| 项 | run25 修复 | 段 B 实测 | 判定 |
|---|---|---|---|
| **P1** 座位面板/重扫失败死循环 | 局部降级 + 清障 + 失败退避/背离熔断（d3e8feb） | 清障/`avatar_card`/`_toggle`/`ensure_synced`/`react_to_page`/`Traceback` **全为 0**；`expand_rescan` 9 次全部 I 级、由人数变化触发 | **保持**【已证实】 |
| **P2** Appium `adbExec` 20s 崩溃 | `adbExecTimeout` 20s→60s（`container.py:150/386`，远端代码已含） | `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、窗口内无重启 | **窗口内保持**【已证实】；外部链路根因【未验证】 |
| **P3** 在线人数不一致 WARNING | 降为 DEBUG，保留重试/自愈 | 同签名 `[W]`=0、`[D]`=2（04:17:44、05:22:21） | **保持**【已证实】 |
| **run24** `room_name_in_dialog` | #579 降 DEBUG | `[W]`=0，11 次 D（1 次未找到 + 10 次定时 Found） | **保持**【已证实】 |
| **run24** `play_mode_key drift` | #579 初始化改 INFO | 0 | **保持**【已证实】 |
| #576 `Error getting song/singer text` | 已修 | 0 | **保持**【已证实】 |
| #577 `Playing indicator invisible` | 已修 | 0 | **保持**【已证实】 |

---

## 5. chat 日志复核

数据来源：`chat.log` 及其轮转文件 `chat_2026-12-12_11-02-28.log` … `chat_2026-12-13_01-28-17.log`（按 mtime 过滤到窗口内）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`。

### 5.1 段 A｜24h 汇总

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 相邻重复对 | 577 / 392 / **185** |
| 重复率 | **32.1%**（185 / 577） |
| 间隔分布（相邻重复对） | dt=0 **55**；0<dt≤60s 36；60<dt≤300s 18；>300s 76；>600s **69** |
| 严格跨路径回声 | **14** |
| `released: chat_backfill` 次数 | 68 |

> 段 A 的 dt=0/远距重复主要来自旧构建历史与真实用户重复短句（如 `进来好久了，邀请我上麦吧` 24h 内 23 次）；服务日志中该文本仅以 `_scan_missed_history last_chat=` 的 D 级形式出现，说明是**入站真实消息**，不是机器人回声。回声 14 集中在旧构建时段。

### 5.2 段 B｜新构建段

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 相邻重复对 | 104 / 91 / **13** |
| 重复率 | **12.5%**（13 / 104） |
| 间隔分布（相邻重复对） | dt=0 **2**；0<dt≤60s 0；60<dt≤300s 0；>300s 11；>600s **10** |
| **严格跨路径回声** | **0** |
| `released: chat_backfill` 次数 | 7 |

- dt=0 的 2 对：`01:30:28` 游乐场中奖公告同秒同批落盘（既有设计内行为）；`09:07:26` 同一入站短句同秒两条（真实消息重复/同秒投递，非 release 回声）。
- >600s 的 10 对来源：Oreo 多次进/返房（`坐着火箭来啦`、`成为了管理员`）、定时器每 3 小时重复主题/标题命令（`03:01` vs `06:01`）、同一用户反复发送的定式短句。均为真实业务重复。
- **严格跨路径回声 = 0**，与 run25 部署报告「回声 0」一致 → **chat 修复无回退**【已证实】。重复率 12.5% 高于 run26 的 4.4%，但样本窗口从 3h40m 扩到 8h35m 且含大量真实重复事件，回声仍为 0，不构成回归。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 段 B `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到座位面板按钮`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan` 9 次全部 I 级、由专注人数变化触发。**【已证实】未回退。**
- 段 A 的 28 条 `wait_for_any_element` E、14 条 `avatar_card` E、14 条 `expand_rescan` E（含 Traceback）全部落在 12-13 01:29 新构建之前。

### P2【已修复，窗口内保持】Appium `adbExec` 20s 超时崩溃
- 段 B 无 `timed out after 20000ms` / `uncaughtException` / `_init_driver` E / 重启；远端 `adbExecTimeout=60_000` 生效。**【已证实】窗口内保持；外部 Tailscale/adb 链路根因【未验证】。**

### P3【已修复，保持】`_do_refresh_online_users - Online users count mismatch`
- 段 B `[W]`=0、`[D]`=2。**【已证实】符合预期。**

### O1【观察，非问题】`close_button_1` 双选择器兜底 WARNING ×6
- 事件驱动、每次均由 `close_button` 成功收起；段 A/B 速率同量级；无功能失败。**自愈/可接受。** 若后续希望降噪，可把该兜底日志降为 D 或按弹窗类型区分选择器（本轮不建议动代码）。

### O2【观察，非问题】`_handle_occupied_seat - No occupant for seat 10` ×3
- 均发生在 Oreo 进/返房后的座位检查，随后 `accompany_user` 正确找到用户；段 A 历史同签名 6 次。**事件驱动、自愈。** 根因假设：展开面板后立即检查，占用者视图未稳定（【推断】）；未来若频次显著升高再单独定根因。

### O3【观察，非问题】`verify_focus_consistency` 单次 W（01:39:25）
- 专注人数 4→5 变化瞬间快照领先，10s 重扫自愈；与 run26 同一事件。**自愈/可接受。**

### O4【观察，非问题】`input_box_entry` 单次 W + `send_message` 单次 E（01:49:16）
- 一次性 UI 瞬态，后续发送成功。**自愈/可接受。**

### O5【观察，非问题】`Failed to find greet button` 单次 W（09:05:49）
- 低频预期路径，单次。**自愈/可接受。**

### O6【信息】chat `dt=0` 2 对
- 中奖公告同批落盘 + 同一入站短句同秒两条；严格跨路径回声 0。**不构成问题。**

---

## 7. 结论与判定

1. **服务健康**：Appium 200/ready、adb 两台 `device`、SharePlay 新构建三进程自 01:29 存活且未重启、主日志持续输出（详见 `run27-health-report.md`）。
2. **run25 P1/P2/P3 在新构建段（8h35m）全部保持**：P1 各类清障/重扫/Traceback 签名归零、P2 的 20s 崩溃未复发、P3 的 WARNING 已清零且 DEBUG 有样本；run24 两条周期性 WARNING 及 #576/#577 均未复发。
3. **段 B 只有 12 W + 1 E + 6 C，Traceback 0，无时间驱动的周期性签名**；重复出现的 `close_button_1`（6 次）与 `_handle_occupied_seat`（3 次）均为事件驱动、每次自愈，且速率与段 A 历史同量级，不构成回归。
4. **本轮判定：无真实问题 → 不走修复链。** 无代码改动、无 PR、无部署；直接进入收尾（归档两份报告）。所有孤立/重复告警已在上文 O1–O6 给出「自愈/可接受」理由。
5. **残留与未验证**：`close_button_1` 是否在所有弹窗中缺失、seat 10 占用者识别时序的运行时根因、P2 外部 Tailscale/adb >60s 停顿的未来复发、Appium 进程守护，均【未验证】，不在本轮修复范围。
