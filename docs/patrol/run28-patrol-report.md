# run28 巡检报告（24h 日志复核，只读取证）

- Run id：`run_15a74339a5a2`；主控 task：`task_ce99acc0f0d2`；dispatch：`ctx_a47066486aa8`。
- 时间基准：远端 `2026-12-13 15:05:42 CST`（`date +%Z` = `CST`，UTC+08:00）；健康快照取 15:05:32 / 15:08:26。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-12 15:05:42 → 2026-12-13 15:05:42 CST`（实际首末记录 `12-12 15:07:06 → 12-13 15:04:35`）。
  - **段 B｜当前构建段**：`2026-12-13 01:29:13`（run25 部署新 PID 1276969 起）`→ 15:04:35 CST`，实际首末记录 `01:29:27 → 15:04:35`，约 **13h35m08s**。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 远端仓库 HEAD：`d3e8feb3`（`fix(run25): 收口座位面板重扫死循环与周期性 WARNING (#580)`）；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；正则 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\] ?(.*)$`。分档沿用【已证实】/【推断】/【未验证】。
- 分析脚本（远端 `/tmp`，只读）：`/tmp/an28.py`（段 A/B 分布、签名计数、gaps、段 B 逐条 W/E/C、close_button 上下文）、`/tmp/ctx28.py`/`/tmp/echo28*.sh`（占座与弹窗/chat 补漏上下文）、`/tmp/chat28b.py`（chat 复核，重复对按「同文本相邻两次出现」口径，与 run26/run27 一致）。
- 补充说明：远端 logs 目录共 531 个 `UShareIPlay*.log`；本轮按 `mtime >= 窗口起点-6h` 只读最近 9 个文件（含当前活跃文件），不做全量扫描。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=6843，D=2702 / I=3896 / **W=138 / E=67** / C=40，`Traceback`=15。高位 W/E 全部落在 12-13 01:29 新构建之前（旧构建 P1 死循环 + 旧构建周期性 WARNING），非新问题。 |
| 段 B｜新构建段（13h35m） | n=2888，D=1110 / I=1747 / **W=14 / E=2** / C=15，`Traceback`=**0**。无时间驱动的周期性签名；14 W 中 8 为 `close_button_1` 兜底、3 为 seat10 `No occupant`，均事件驱动且每次自愈。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：段 B `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan_and_collapse` 12 次全部 I 级、由专注人数变化触发。 |
| P2（Appium `adbExec` 20s 崩溃） | **窗口内未复发**【已证实】：段 B `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、`Service unavailable`=0；远端 `adbExecTimeout=60_000` 生效。外部根因【未验证】。 |
| P3（在线人数不一致 WARNING） | **保持**【已证实】：段 B 同签名 `[W]`=0，`[D]`=3。 |
| run24 两条周期性 WARNING | **未复发**【已证实】：段 B `room_name_in_dialog` W=0（18 次均为 D）；`play_mode_key drift`=0。 |
| #576/#577 | **保持**【已证实】：`Error getting song/singer text`=0、`Playing indicator invisible`=0。 |
| 可用性 | **无重启**：段 B `logger 设置完成` 仅 01:29:27（SoulHandler+QQMusicHandler 各 1 行=一次启动），`Application stopped`=0；`gaps>300s` 21 个、最大 585s（长曲目间隔，非停摆）。 |
| chat 重复 | 段 A：440 条 / 去重 325 / 重复对 115（26.1%），dt=0 21，严格跨路径回声 **8**，>600s 58，`released: chat_backfill` 47；段 B：151 条 / 去重 123 / 重复对 28（18.5%），dt=0 2，**严格跨路径回声 4**，>600s 18，`released: chat_backfill` 14。 |
| **修复链判定** | **服务运行侧无真实问题**；chat 侧发现 **1 个低危 P3**：backfill 重扫把已记录的「机器人自身消息/系统通知」再次落盘（段 B 4 条，均为 `Own message skipped, not dispatched`，无重复派发、无用户可见影响，且旧构建段 A 同样有 4 条，属**预存行为、非 d3e8feb 回归**）。是否修复由协调者按低优先级裁定。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一个签名反复出现且由**时间/轮询驱动（周期性）**= 真问题，即使不是 ERROR。孤立或**事件驱动且每次自愈**的告警标为「自愈/可接受」，并给出理由与历史速率对照。
- 段 A 是滚动 24 小时，包含 run25 部署前的旧构建历史（12-12 旧构建周期性告警 + 12-13 00:10–00:34 P1 死循环），因此 W/E/Traceback 天然高于新构建段；**段 B 才是判断修复保持与新问题的唯一主依据**。
- 签名计数按归一化原文聚合（数字替换为 `N`）；`wait_for_element_clickable` 等包含大量 D 级探针，W/E 单独统计。
- chat 重复对口径：**同一文本相邻两次出现**（k 次出现记 k-1 对），与 run26/run27 一致；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2` 且 `t2 - R ≤ 90s` 且 `dt > 0`。

---

## 2. 段 A｜24h 全窗口

### 2.1 记录分布（合计 6843 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay.log`（新构建） | 2888 | 1110 | 1747 | 14 | 2 | 15 | 0 | 01:29:27→15:04:35 |
| `UShareIPlay_2026-12-12_15-52-46.log` | 46 | 21 | 24 | 0 | 0 | 1 | 0 | 15:07:06→15:52:46 |
| `UShareIPlay_2026-12-12_18-14-32.log` | 1237 | 516 | 678 | 33 | 0 | 10 | 0 | 15:55:55→18:14:32 |
| `UShareIPlay_2026-12-12_21-10-21.log` | 1170 | 480 | 669 | 12 | 2 | 7 | 1 | 18:17:05→21:10:21 |
| `UShareIPlay_2026-12-13_01-26-17.log` | 1502 | 575 | 778 | 79 | 63 | 7 | 14 | 21:12:38→01:26:17 |
| **合计** | **6843** | **2702** | **3896** | **138** | **67** | **40** | **15** | — |

- `Traceback` 15 条**全部**在新构建前：14 条落在 `01-26-17` 文件（P1 死循环的 `expand_rescan_and_collapse` 栈），1 条落在 `21-10-21` 文件。
- 与 run27 段 A（7887 条、W147/E66/TB15）量级一致；窗口整体后移约 5 小时，12-12 10:00–15:05 的历史已滑出、12-13 10:05–15:05 的历史新入。

### 2.2 段 A 的 W/E 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 归属 |
|---|---|---:|---|
| `wait_for_any_element: ['party_setting_title','party_setting_button'] 超时` | E | 28 | **旧构建 P1 死循环（00:10–00:34）** |
| `react_to_page: No events triggered, pressed back` | W | 23 | 旧构建 P1 下游 |
| `_toggle: 未找到座位面板按钮，无法切到 '收起'` | W | 17 | 旧构建 P1 下游 |
| `ensure_synced_on_return: Room profile not grounded` | W | 15 | 旧构建 P1 下游 |
| `avatar_card: Seat N: tapping the avatar did not open a seat card` | E | 14 | **旧构建 P1 根因** |
| `expand_rescan_and_collapse: Error … Traceback` | E | 14 | **旧构建 P1（含 Traceback）** |
| `wait_for_element_clickable: party_setting_button … not found` | W | 14 | 旧构建 P1 下游 |
| `drawer_session: … 打不开在线用户抽屉` | W | 14 | 旧构建 P1 下游 |
| `wait_for_element_clickable: close_button_1 … not found(1.5s)` | W | 9 | 既有弹窗兜底（事件驱动） |
| `wait_for_element: room_name_in_dialog … not found` | W | 8 | run24 遗留（旧构建，已降 D） |
| `_handle_occupied_seat: No occupant for seat N` | W | 5 | 既有座位检查时序（事件驱动） |
| `_do_refresh_online_users: Online users count mismatch` | W | 4 | 旧构建 P3（已降 D） |
| `handle: Failed to find greet button` | W | 4 | 低频预期路径 |
| `sweep: 达到最大滑动次数` | W | 3 | 低频预期路径 |
| `_handle_occupied_seat: Souler … is already in seat N` | E | 3 | 低频预期路径（已在座位保护） |
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | 3 | **P2 崩溃（旧构建）** |
| `_toggle: 未找到座位面板按钮，无法切到 '展开'` | W | 2 | 旧构建 P1 下游 |
| `try_enter_existing_party: 派对关闭了` | W | 2 | 低频预期路径 |
| `wait_for_element_clickable: input_box_entry … not found` | W | 2 | UI 瞬态 |
| `send_message: cannot find input box entry` | E | 2 | UI 瞬态 |
| `expand_and_find_desks: 座位面板按钮不在页面上` | E | 2 | 旧构建 P1 下游 |

> 说明：上表为 count≥2 的签名；**所有高位 W/E 的时间戳均早于 12-13 01:29:13 新构建部署**。

### 2.3 段 A 的可用性事件与连续性

- `logger 设置完成` 共 10 行 = **5 次进程启动**：`15:55:55`、`18:17:05`、`21:12:38`、`00:10:28`、`01:29:27`（每次 SoulHandler + QQMusicHandler 各 1 行）。
- `Application stopped` 2 次：`15:52:46`、`23:07:42`（后者为旧构建 P2 崩溃；之后 00:10:28 重启）。
- `timed out after 20000ms` = 0（窗口内旧构建 23:06 那两次已滑出）；`_init_driver` 失败 = 3 次仍在（23:06–23:07 旧构建 P2 事件）。
- `gaps>300s` 存在于旧构建时段，最大为空档（P2 崩溃后 23:07:42→00:10:28 等），非新构建问题。

---

## 3. 段 B｜当前构建段（主判定依据）

窗口 `12-13 01:29:27 → 15:04:35`，约 **13 小时 35 分**。

```
records=2888 D=1110 I=1747 W=14 E=2 C=15 Traceback=0
range=12-13 01:29:27 -> 12-13 15:04:35
```

### 3.1 段 B 全部 W/E/C 明细（31 条）

| 时间 | 级别 | 原文（首行） | 定性 |
|---|---|---|---|
| 01:39:25 | W | `verify_focus_consistency:624 - Rescan is not self-consistent: 5 seats occupied but focus count is 4 (occupied: [1, 9, 10, 11, 12]); ledger reopened, will re-scan after 10.0s` | 专注人数 4→5 变化瞬间快照领先；单次，10s 重扫自愈（与 run26/run27 同一事件） |
| 01:48:39 | C | `update_online_users:237 - User entered: Chainer` | 正常进房广播 |
| 01:49:16 | W | `wait_for_element_clickable:114 - Clickable element input_box_entry:…tvChat not found within 10 seconds` | UI 瞬态（资料卡操作期），单次 |
| 01:49:16 | E | `send_message:154 - cannot find input box entry, might be in loading` | 同一瞬态事件，单次；后续发送成功 |
| 01:49:26 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`close_button` 01:49:28 成功收起 |
| 02:10:19 | C | `update_online_users:231 - User left: 𝐎𝐫𝐞𝐨.！🍪` | 正常离房广播 |
| 03:15:18 | C | `update_online_users:231 - User left: Macaron` | 正常离房广播 |
| 08:41:41 | C | `update_online_users:237 - User entered: 𝐎𝐫𝐞𝐨.！🍪` | 正常进房广播 |
| 08:41:57 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 进房座位检查时序；08:42:14 `accompany_user` 找到该用户，自愈 |
| 08:42:33 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 送礼弹窗兜底，`dismiss_gift_popup` 08:42:36 成功 |
| 08:42:47 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`dismiss_admin_confirm` 08:42:50 成功 |
| 09:05:32 | C | `handle:72 - User returned: 𝐎𝐫𝐞𝐨.！🍪` | 正常返房 |
| 09:05:49 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 返房座位检查时序；随后消息发送成功，自愈 |
| 09:05:49 | W | `handle:84 - Failed to find greet button` | 低频预期路径，单次 |
| 09:06:05 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`dismiss_admin_confirm` 09:06:08 成功 |
| 09:07:31 | C | `update_online_users:237 - User entered: Macaron` | 正常进房广播 |
| 09:07:48 | W | `_handle_occupied_seat:1230 - No occupant for seat 10` | 座位命令后检查时序；09:08:05 `accompany_user` 找到，自愈 |
| 09:08:26 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 送礼弹窗兜底，`dismiss_gift_popup` 09:08:28 成功 |
| 09:08:38 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`dismiss_admin_confirm` 09:08:40 成功 |
| 10:47:52 | C | `update_online_users:231 - User left: Chainer` | 正常离房广播 |
| 11:02:13 | C | `update_online_users:237 - User entered: *z程肖宇` | 正常进房广播 |
| 11:03:43 | C | `update_online_users:231 - User left: *z程肖宇` | 正常离房广播 |
| 11:23:10 | C | `update_online_users:231 - User left: 𝐎𝐫𝐞𝐨.！🍪` | 正常离房广播 |
| 11:36:55 | C | `update_online_users:237 - User entered: 𝐎𝐫𝐞𝐨.！🍪` | 正常进房广播 |
| 11:37:27 | E | `_handle_occupied_seat:1249 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` | 用户已在座位的保护性判定；随后 `press_back`、释放锁、继续 recommend 命令，无功能失败 |
| 11:37:40 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 送礼弹窗兜底，`dismiss_gift_popup` 11:37:43 成功 |
| 11:37:52 | W | `wait_for_element_clickable:114 - Clickable element close_button_1:…iv_close not found within 1.5 seconds` | 房管确认框兜底，`dismiss_admin_confirm` 11:37:54 成功 |
| 12:13:59 | C | `update_online_users:237 - User entered: 微笑🙂` | 正常进房广播 |
| 12:15:04 | C | `update_online_users:231 - User left: 微笑🙂` | 正常离房广播 |
| 12:17:37 | C | `update_online_users:237 - User entered: 微笑🙂` | 正常进房广播 |
| 12:19:00 | C | `update_online_users:231 - User left: 微笑🙂` | 正常离房广播 |

**`[E]` 仅 2 条（01:49:16 `send_message`、11:37:27 `already in seat 10`），无任何 `Traceback`。**

### 3.2 重点签名逐项计数

| 签名 | 段 A（24h） | 段 B（13h35m） | 段 B 判定 |
|---|---:|---:|---|
| `座位面板按钮不在页面`（P1 清障） | 28（W0/E2） | **0** | 未回退 |
| `avatar_card`（P1 根因） | 14（E14） | **0** | 未回退 |
| `_toggle 未找到座位面板按钮`（P1 下游） | 19（W19） | **0** | 未回退 |
| `ensure_synced_on_return - Room profile not grounded` | 15（W15） | **0** | 未回退 |
| `react_to_page - No events triggered` | 29（W23） | **0** | 未回退 |
| `expand_rescan_and_collapse` | 42（E14） | 12（**I12/E0**） | 全部由专注人数变化触发，无 ERROR |
| `timed out after 20000ms`（P2） | 0 | **0** | 20s 崩溃未复发 |
| `uncaughtException`（P2） | 0 | **0** | — |
| `初始化 Appium Remote Driver 失败`（P2） | 3（E3） | **0** | — |
| `Service unavailable` | 0 | **0** | — |
| `Online users count mismatch`（P3） | 7（W4） | 3（**D3/W0**） | W 已清零，符合降级 |
| `room_name_in_dialog`（run24） | 54（W8） | 18（**D18/W0**） | WARNING 未复发 |
| `play_mode_key drift`（run24） | 3（W3） | **0** | 未复发 |
| `Error getting song/singer text`（#576） | 0 | **0** | 保持 |
| `Playing indicator invisible`（#577） | 0 | **0** | 保持 |
| `wait_for_element_clickable` 总 | — | W9（`close_button_1` 8 + `input_box_entry` 1），其余为 D 探针 | 见下 |
| `close_button_1 not found` | 11（W11） | **8（W8）** | 事件驱动兜底，见 §3.5 |
| `_handle_occupied_seat - No occupant` | 5（W5） | **3（W3）** | W 全为 seat 10，事件驱动 |
| `_handle_occupied_seat - already in seat N` | 3（E3） | **1（E1）** | 事件驱动（本轮新增于段 B），见 §3.5 |
| `verify_focus` | 2（W2） | **1（W1）** | 单次，10s 重扫自愈 |
| `input_box_entry not found` | 395（W2） | 158（**D157/W1**） | 单次 |
| `send_message` | 85（E2） | 39（**E1**） | 单次 |
| `greet` | 10（W4） | 3（**W1**） | 单次 |
| `Traceback` | 15 | **0** | 无异常栈 |
| `released: chat_backfill` | 47 | 14 | chat 补漏释放 |

### 3.3 段 B 连续性与重启核查

- `logger 设置完成` 段 B **仅 01:29:27 出现 2 行**（SoulHandler + QQMusicHandler，同一次启动）→ 期间**无重启**。
- `Application stopped` 段 B **0 次**；`Service unavailable` **0 次**；`uncaughtException` **0 次**。
- 进程侧佐证（健康报告 §1/§3）：SharePlay `1276939/1276966/1276969` 自 01:29:12/13 全程未变；Appium `1258755/1258763` 自 00:06:34/35 未变。

### 3.4 `gaps>300s`（段 B，21 个，最大 585s）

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
| **12:42:51 → 12:50:45** | **474s** |
| **12:50:45 → 12:58:50** | **485s** |

- 最大 585s **已证实为一条长曲目播放间隔**（`06:21:08 "Mendelssohn: Violin Concerto…" → 06:30:53 "When The Love Falls…"`），与 run27 同一事实，不是停摆。
- 超过 run26/run27 观察正常上限 455s 的还有 474s、485s：`12:42:51 "Murasaki Reibo - Shakuhachi Meditation Music" → 12:50:45 "Space Meditation" → 12:58:50 "Weightless Breath Rhythms"`，均为 7–8 分钟的冥想长曲，中间无可记录行为，属**长曲目播放间隔**，非停摆。
- 其余 303–455s 集中在清晨/上午低活跃时段，均为业务空闲静默。

### 3.5 事件驱动重复签名的时间线核对

- **`close_button_1` 8 次**：`01:49:26`、`08:42:33`、`08:42:47`、`09:06:05`、`09:08:26`、`09:08:38`、`11:37:40`、`11:37:52`。逐条核对上下文：
  - 段 B 的 8 次弹窗关闭（`dismiss_gift_popup` ×3 + `dismiss_admin_confirm` ×5 = 8）**8/8 都先经历 `close_button_1` 未找到 → 下一行 `Found clickable element: close_button` → 点击 → 弹窗消失**。
  - 结论：**既有双选择器兜底**，每次行为触发、每次 1–2s 内自愈；段 B 速率 8/13.6h≈0.59/h，低于 run27 的 6/8.6h≈0.70/h，**非周期性回归**。
  - 对 run27 未验证项的答复：本窗口出现的**两类弹窗（送礼弹窗、房管确认框）100% 缺 `close_button_1`（8/8）**；其他弹窗类型本窗口未出现，故不能说「所有弹窗都缺」，只能说「目前观察到的两类都缺」。
- **`_handle_occupied_seat - No occupant for seat 10` 3 次**：`08:41:57`（Oreo 进房）、`09:05:49`（Oreo 返房）、`09:07:48`（座位命令后检查）。三次都是 **seat 10**；每次之后都有成功兜底（`08:42:14`/`09:08:05` `accompany_user` 找到用户；`09:05:49` 后续消息发送成功）。段 B 速率 3/13.6h≈0.22/h，低于 run27 的 3/8.6h≈0.35/h，**事件驱动、自愈**。
  - 对 run27 未验证项的答复：**占用者识别不是稳定失败**——`11:37:27` 的 `already in seat 10` 证明系统能识别到「Oreo 已在 seat 10」；「No occupant」是展开面板后立即检查、占用者视图尚未稳定的瞬时时序（【推断】），随后较慢的 `accompany_user` 路径总能找回。
- **`_handle_occupied_seat:1249 - Souler … is already in seat 10` 1 次（11:37:27，段 B 新增签名）**：Oreo 11:36:55 返房后，座位命令指向 seat 10，系统识别到其已在座，`press_back` → 释放 `seat_check:10` 锁 → 继续 `command:recommend`（`Recommendation already at False; skipping`）→ 静默返回。**保护性判定、无功能失败**，单次、非周期。
- `verify_focus_consistency` 1 次（01:39:25）与 run26/run27 同一事件重合，10s 重扫自愈；**未变多**。
- `input_box_entry` W + `send_message` E 各 1（01:49:16）为同一一次性 UI 瞬态，后续发送成功；**未复发**。
- `Failed to find greet button` 1 次（09:05:49），低频预期路径，单次；**未复发**。

---

## 4. run25 / run24 / #576/#577 保持性核对

| 项 | run25 修复 | 段 B 实测 | 判定 |
|---|---|---|---|
| **P1** 座位面板/重扫失败死循环 | 局部降级 + 清障 + 失败退避/背离熔断（d3e8feb） | 清障/`avatar_card`/`_toggle`/`ensure_synced`/`react_to_page`/`Traceback` **全为 0**；`expand_rescan` 12 次全部 I 级、由人数变化触发 | **保持**【已证实】 |
| **P2** Appium `adbExec` 20s 崩溃 | `adbExecTimeout` 20s→60s（`container.py:150/386`，远端代码已含） | `timed out after 20000ms`=0、`uncaughtException`=0、`_init_driver` E=0、窗口内无重启 | **窗口内保持**【已证实】；外部链路根因【未验证】 |
| **P3** 在线人数不一致 WARNING | 降为 DEBUG，保留重试/自愈 | 同签名 `[W]`=0、`[D]`=3 | **保持**【已证实】 |
| **run24** `room_name_in_dialog` | #579 降 DEBUG | `[W]`=0，18 次 D | **保持**【已证实】 |
| **run24** `play_mode_key drift` | #579 初始化改 INFO | 0 | **保持**【已证实】 |
| #576 `Error getting song/singer text` | 已修 | 0 | **保持**【已证实】 |
| #577 `Playing indicator invisible` | 已修 | 0 | **保持**【已证实】 |

---

## 5. chat 日志复核

数据来源：`chat.log` 及其轮转文件 `chat_2026-12-12_15-19-20.log` … `chat_2026-12-13_01-28-17.log`（按 mtime 过滤到窗口内，记录按时间戳裁剪）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`。

### 5.1 段 A｜24h 汇总

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 440 / 325 / **115** |
| 重复率 | **26.1%**（115 / 440） |
| 间隔分布（重复对） | dt=0 **21**；0<dt≤60 17；60<dt≤300 15；300<dt≤600 4；>600 58 |
| 严格跨路径回声 | **8** |
| `released: chat_backfill` 次数 | 47 |

> 段 A 的 8 条严格回声：4 条来自旧构建 12-12 时段（dt 3644–19157s，均已超 600s 账本 TTL，属旧构建历史），4 条来自新构建 12-13 时段（见 §5.2）。段 A 的 dt=0/远距重复主要来自真实用户的重复短句与系统公告（如 `进来好久了，邀请我上麦吧` 多次），这些是**入站真实消息**，非机器人回声。

### 5.2 段 B｜新构建段

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 151 / 123 / **28** |
| 重复率 | **18.5%**（28 / 151） |
| 间隔分布（重复对） | dt=0 **2**；0<dt≤60 0；60<dt≤300 6；300<dt≤600 2；>600 18 |
| **严格跨路径回声** | **4** |
| `released: chat_backfill` 次数 | 14 |

- **dt=0 的 2 对**（与 run27 段 B 完全相同的两对）：`01:30:28` 游乐场中奖公告同秒同批落盘（设计内）；`09:07:26` 同一入站短句 `进来好久了，邀请我上麦吧` 同秒两条。
- **>600s 的 18 对**：主题/标题定时器每 3 小时重复（`03:01→06:01`、`13:01→14:01`）、Oreo 多次进/返房（`坐着火箭来啦`、`成为了管理员`）、真实用户定式短句。均为真实业务重复。
- **严格跨路径回声 4 条（本轮需重点说明）**：

| t1 | t2 | release | t2−release | dt | 文本 | 路径 |
|---|---|---|---|---|---:|---|
| 11:01:28 | 11:03:22 | 11:03:20 | 2s | 114s | `souler[Joyer]说：Updating topic to Western Music` | 自身消息重复落盘 |
| 11:01:37 | 11:03:22 | 11:03:20 | 2s | 105s | `兴趣主题已更换为「Western Music」` | 系统通知重复落盘 |
| 12:10:36 | 12:14:58 | 12:14:56 | 2s | 262s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` | 自身消息重复落盘 |
| 12:14:58 | 12:18:48 | 12:18:47 | 1s | 230s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` | 自身消息重复落盘 |

  - 逐条核对：每次 `_scan_missed_history` 在 `acquired/released: chat_backfill` 之后，`dispatch_intake` 立刻又打出一次同文本行，且首次出现时均已 `chat.logger.info` 落盘（见 `chat.log` 164/165/167/168/206/209/213 行）。
  - 这 4 条**自身的文本**均属「机器人自己发出的消息」或「机器人改主题产生的系统通知」，且自身消息的重复行明确是 `dispatch_intake:354 - Own message skipped, not dispatched`（**未重新派发、未重新入队、未重发到房间**）。系统通知重复行无命令入队（非 COMMAND 类型）。
  - 根因【推断】：补漏路径 `_scan_missed_history` 以 `last_chat` 为锚点回扫，但锚点字符串与屏幕 `content-desc|text` 的格式不完全一致（或屏幕存在同文本的占位行），导致 `scroll_anchor == stripped` 的跳过不生效，同一行被当作 missed 再次派发；跨轮次去重账本 `_backfilled`（`BACKFILL_LEDGER_TTL_SECONDS=600`、`MAXLEN=200`，`message_manager.py:68/72`）对这 4 例本应仍然有效（dt 105–262s < 600s），说明是**去重键/锚点归一化**问题而非单纯 TTL 过期。
  - 严重度：**低危**。仅 chat.log 出现重复行，无重复派发、无用户可见重复发言、无事件重复处理。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 段 B `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到座位面板按钮`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan` 12 次全部 I 级、由专注人数变化触发。**【已证实】未回退。**
- 段 A 的 28 条 `wait_for_any_element` E、14 条 `avatar_card` E、14 条 `expand_rescan` E（含 Traceback）全部落在 12-13 01:29 新构建之前。

### P2【已修复，窗口内保持】Appium `adbExec` 20s 超时崩溃
- 段 B 无 `timed out after 20000ms` / `uncaughtException` / `_init_driver` E / 重启；远端 `adbExecTimeout=60_000` 生效。**【已证实】窗口内保持；外部 Tailscale/adb 链路根因【未验证】。**

### P3【已修复，保持】`_do_refresh_online_users - Online users count mismatch`
- 段 B `[W]`=0、`[D]`=3。**【已证实】符合预期。**

### N1【低危，预存，非本轮回归】chat_backfill 重扫导致自身消息/系统通知重复落盘（严格跨路径回声 4）
- 段 B 4 条，均为机器人自身消息或系统改主题通知的重复 chat.log 行（见 §5.2）；段 A 同样 8 条（含旧构建 4 条），说明该行为**自旧构建即存在**，不是 d3e8feb 引入。
- 影响面：仅 chat.log 重复；自身消息重复行是 `Own message skipped, not dispatched`，**无重复派发/入队/重发**；系统通知非命令、无事件副作用。
- 根因【推断】：补漏锚点/去重键在实时路径与屏幕回读路径间格式不一致，导致 `_backfilled` 账本未命中，即使 dt 仍在 600s 内。
- 建议修复边界（若协调者决定修复）：仅动 `src/ushareiplay/adapters/inbound/runtime/message_manager.py` 的补漏去重——统一 `strip_quoted_segment` 之外的发送者前缀/格式归一化，或在 `_scan_missed_history` 中对 `from_backfill=True` 的自身消息/系统通知跳过重复 `chat_logger.info`；不改业务逻辑、不引入新机制。

### O1【观察，非问题】`close_button_1` 双选择器兜底 WARNING ×8
- 事件驱动，8/8 均由 `close_button` 成功收起；速率低于 run27。**自愈/可接受。**（根因确认：本窗口两类弹窗 8/8 缺 `iv_close`；`close_button_1` 选择器对这两类弹窗实际已失效，仅剩兜底价值。）

### O2【观察，非问题】`_handle_occupied_seat - No occupant for seat 10` ×3
- 均发生在 Oreo 进/返房后的座位检查，随后 `accompany_user` 或后续路径成功；速率低于 run27。**事件驱动、自愈。** 根因假设：展开面板后立即检查、占用者视图未稳定（【推断】）。

### O3【观察，非问题】`_handle_occupied_seat - already in seat 10` ×1（11:37:27）
- 已在座位的保护性判定，随后正常收尾并继续 recommend 命令。**事件驱动、无功能失败。**（该签名 run27 段 B 未出现，属本轮新入窗口的偶发事件，非周期。）

### O4【观察，非问题】`verify_focus_consistency` 单次 W（01:39:25）
- 专注人数 4→5 变化瞬间快照领先，10s 重扫自愈；与 run26/run27 同一事件。**自愈/可接受。**

### O5【观察，非问题】`input_box_entry` 单次 W + `send_message` 单次 E（01:49:16）
- 一次性 UI 瞬态，后续发送成功。**自愈/可接受。**

### O6【观察，非问题】`Failed to find greet button` 单次 W（09:05:49）
- 低频预期路径，单次。**自愈/可接受。**

### O7【信息】chat `dt=0` 2 对
- 中奖公告同批落盘 + 同一入站短句同秒两条；严格回声 0 路径无关。**不构成问题。**

---

## 7. 结论与判定

1. **服务健康**：Appium 200/ready、adb 两台 `device`、SharePlay 新构建三进程自 01:29 存活且未重启、主日志持续输出（详见 `run28-health-report.md`）。
2. **run25 P1/P2/P3 在新构建段（13h35m）全部保持**：P1 各类清障/重扫/Traceback 签名归零、P2 的 20s 崩溃未复发、P3 的 WARNING 已清零且 DEBUG 有样本；run24 两条周期性 WARNING 及 #576/#577 均未复发。
3. **服务日志侧段 B 只有 14 W + 2 E + 15 C，Traceback 0，无时间驱动的周期性签名**；重复出现的 `close_button_1`（8 次）、`seat10 No occupant`（3 次）与 `already in seat 10`（1 次）均为事件驱动、每次自愈，且速率不高于历史，不构成回归。
4. **chat 侧段 B 严格跨路径回声 = 4（段 A = 8）**，均为机器人自身消息/系统通知的重复 chat.log 落盘，无重复派发、无用户可见影响；该行为在旧构建段 A 亦存在，属**预存、非 d3e8feb 回归**。
5. **本轮判定：服务运行侧无真实问题；chat 侧存在 1 个低危 P3（N1）**。N1 不涉及业务功能，建议由协调者按低优先级裁定：做一次 scoped 去重修复，或明确接受为已知残留。除此以外**不走修复链**（无其他代码改动、无 PR、无部署需要）。
6. **残留与未验证**：N1 的精确根因（锚点/去重键格式 vs 屏幕重复占位行）需在修复时用复现验证【推断】；`close_button_1` 在全部弹窗类型的缺失情况【部分证实，仅两类 8/8】；seat 10 占用者视图稳定性的运行时根因【未验证】；P2 外部 Tailscale/adb >60s 停顿的未来复发【未验证】；Appium 进程守护【未验证】。均不在本阶段修复范围。
