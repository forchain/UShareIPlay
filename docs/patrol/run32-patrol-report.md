# run32 巡检报告（24h 日志复核 + issue 巡检 + 修复链判定）

- 主控 task：`task_916a61ca8d3b`；dispatch：`ctx_de7754116a89`；轮次：run32。
- 时间基准：远端 `2026-12-14 05:17:16 CST`（`date +%Z` = `CST`，UTC+08:00）；健康取证见 [run32-health-report.md](./run32-health-report.md)。
- **重要背景**：本轮是 **#584 部署后的第一个长样本段**（`00:10:58` 起连续运行约 5h04m，期间无重启、无部署），因此 #584 回归判定从 run31 的【未验证】升级为可判定。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-13 05:17:16 → 2026-12-14 05:17:16 CST`（实际首末记录 `12-13 05:22:15 → 12-14 05:14:52`）。
  - **段 B｜当前构建段（#584）**：`2026-12-14 00:10:58 → 05:14:52`（约 **5h03m54s**，`n=906`）。
  - **段 B′｜上一构建段（#581，主基线）**：`2026-12-13 19:57:47 → 22:02:08`（约 2h04m，`n=1220`）。
  - 附：`#581` 暂停片 `12-13 22:26:54 → 22:29:31`（`n=151`，`22:29:22` 被 `!stop` 暂停，后由 `#584` 部署替换）；已计入段 A。
  - 对照：run31 段 A 窗口为 `12-13 00:06 → 12-14 00:06`，本轮窗口整体后移，**12-13 00:11–00:34 的旧 P1 死循环已移出窗口**，这是 A 段 E/TB 显著下降的主因（见 §2.1）。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；两套正则——`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后**有空格**。
- **解析防污染**：日志目录含大量历史轮转文件（含上一年同名 `MM-DD`），仅按时间戳硬拼年份会把旧年记录误计入窗口。本轮沿用 **mtime 过滤**（只读 `mtime ≥ 12-13 05:17` 的文件），再用时间戳裁剪。
- 分档沿用【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=**4860**，D=1776 / I=2892 / **W=63 / E=51** / C=78，`Traceback`=**5**。E 集中在 `#581` 的 P2 设备掉线突发（36× `_init_driver`）与 `16:35` 的 2× `_init_driver`；TB 全部是 `#581`/暂停片的 5 个单次 StaleElement/UI 栈。 |
| 段 B′｜#581（2h04m） | n=**1220**，D=432 / I=654 / **W=43 / E=46** / C=45，`Traceback`=**4**。与 run31 完全一致（交叉校验通过）；唯一密集项是 `22:01:04–22:02:06` 的 35× `_init_driver` 外部设备掉线突发。 |
| 段 B｜#584（5h04m） | n=**906**，D=326 / I=570 / **W=3 / E=0** / C=7，`Traceback`=**0**。**无重启、无 `Application stopped`、无 P1/P2/P3 回归**；3 条 W 全部是整点 `playlist` 被歌单守护拒绝后的无效重试（P4）。 |
| **#584 回归判定** | **通过（无回归）**【已证实】：5h04m 连续运行，`E=0 / Traceback=0`，无 `Application stopped`，无旧 P1 签名，P2/P3/run24/#576/#577 均未回退；#584 代码符号在远端运行树核实存在。 |
| **新的周期性 WARNING** | **有 1 个（P4）**【已证实】：`03:00:01 / 04:00:05 / 05:00:04` 连续三个整点，`Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)`。时间驱动、反复出现、不自愈。 |
| P1（座位面板/重扫死循环） | **保持**【已证实】：A 中旧 P1 签名（`avatar_card` 旧变体 E、`expand_rescan` E、`ensure_synced` W）全部为 **0**（窗口已越过 12-13 00:11–00:34 死循环）；B/B′ 的 `expand_rescan`/`party_setting`/`drawer_session` 命中均为 D/I 正常流程日志，W/E=0（B′ 仅 1 条 `Stale party_setting_close` W，事件驱动）。 |
| P2（Appium/设备链路丢失） | **B 段未复发**【已证实】：B `_init_driver`=0；24h 内仍有两段历史停机（`16:35:01→19:54:07` 11946s、`22:02:08→22:26:54` 1486s），均在 #584 部署前，触发源为外部设备/adb/Tailscale。 |
| P3 / run24 / #576 / #577 | **全部保持**【已证实】：P3 仅 D 级（A 5 / B 0 / B′ 3，W=0）；`room_name_in_dialog` 仅 D（A 25 / B 5 / B′ 4）；`play_mode_key drift` W 仅 A 2 / B′ 1 / B 0；`Error getting song/singer text` 与 `Playing indicator invisible` 全 0。 |
| O8/O11–O15 | **保持，事件驱动**：O8 `accompany_user` E 仅 B′ 1（20:00:31）；O11–O14 各 B′ 1、B 0；B 段无 StaleElement、无 swipe 失败、无 heat_exchange/avatar 昵称告警。 |
| **N1（#581 去重）** | **保持正向**【已证实】：24h 严格跨路径回声仍为 **5 组，全部早于 #581 部署**；#581 段真实话题/标题更新 0 回声，#584 段 0 回声。 |
| **N3 / #583** | **#584 段未复现**【已证实】：B 段 chat `dt=0` 重复对 = **0**；唯一 2 组重复的 dt 为 850s / 6489s，属真实业务重复。机制仍【未验证】，继续由 #583 跟踪。 |
| chat 重复 | 24h：213 条 / 去重 167 / 重复对 46（**21.6%**），dt=0 10 对；#581：51 / 40 / 11（dt=0 9，N3 复现）；#584：42 / 40 / 2（dt=0 0）。与 run31（244/179/65 = 26.6%）同量级。 |
| **issue 巡检** | **除 #582 外没有新的 `ready-for-agent` issue**。当前仓库 open issue 仅 **#583**（无 assignee、仅 `bug`、非 `ready-for-agent`，状态未变）。 |
| **修复链判定** | **需要进入修复链**，范围仅 **P4**（整点 `playlist` 策略拒绝被当作瞬时失败而重试+打 W）。P1/P2/P3/run24/#576/#577/O8/O11–O15/N1/N2/N3 均**不修**。详见 §8。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，**即使只是 WARNING**。孤立、事件驱动、每次自愈的告警 = 观察项，须给出理由与历史速率对照。
- 段 A 是滚动 24h，含旧构建历史。**段 B′（#581 全段）与段 B（#584）才是判断「修复保持 / 新问题」的依据**。
- 签名归一化：数字替换为 `N` 后，在 `W/E/C` 上聚类（D 级探针单独说明）。
- `Traceback` 计数口径：记录文本（含首行）出现 `Traceback (most recent call last)` 即计 1。
- chat 重复对口径：同一**首行文本**相邻两次出现（k 次记 k−1 对）；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2`、`t2 − R ≤ 90s` 且 `dt > 0`；长 `dt`（如 19h）按 run30 惯例视为误报剔除。

---

## 2. 段 A｜24h 全窗口（`12-13 05:17:16 → 12-14 05:17:16`）

### 2.1 按文件分布（合计 4860 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-13_16-08-04.log` | 2353 | 947 | 1373 | 15 | 2 | 16 | 0 | 05:22:15→16:08:04 |
| `UShareIPlay_2026-12-13_16-35-01.log` | 134 | 25 | 107 | 0 | 2 | 0 | 0 | 16:08:45→16:35:01 |
| `UShareIPlay_2026-12-13_19-57-06.log` | 96 | 9 | 80 | 1 | 0 | 6 | 0 | 19:54:07→19:57:06 |
| `UShareIPlay_2026-12-13_22-02-08.log`（#581） | 1220 | 432 | 654 | 43 | 46 | 45 | 4 | 19:57:47→22:02:08 |
| `UShareIPlay_2026-12-13_22-29-31.log`（#581 暂停片） | 151 | 37 | 108 | 1 | 1 | 4 | 1 | 22:26:54→22:29:31 |
| `UShareIPlay.log`（#584） | 906 | 326 | 570 | 3 | 0 | 7 | 0 | 00:10:58→05:14:52 |
| **合计** | **4860** | **1776** | **2892** | **63** | **51** | **78** | **5** | — |

- `Traceback` 5 条：`20:00:31`（O8 `accompany_user` StaleElement）、`20:46:53`（O11 `find_owner_seat` StaleElement）、`21:05:55`（O12 `_perform_swipe` W3C actions）、`22:01:03`（设备掉线瞬间 `check_seats_on_entry` StaleElement）、`22:29:30`（暂停瞬间 UI 重绘 StaleElement）。
- **与 run31 段 A（n=5667、W=138/E=110/TB=19）的差异**：n −807、W −75、E −59、TB −14。主因是 run31 窗口包含 `12-13 00:11–00:34` 的旧 P1 死循环（14 TB）及其配套 E/W；本轮窗口起点 `05:17` 已越过该段。**#581 段（B′）两轮逐项完全一致**（1220/43/46/4），可排除解析漂移。

### 2.2 可用性与停机（【已证实】）

```text
12-13 05:17 起服务运行中（#580，01:29:27 启动，记录从 05:22:15 开始）
12-13 16:34:58/16:35:00  _init_driver 初始化失败（adbExec 60s 超时）
12-13 16:35:01 Application stopped                    → 停机起点
12-13 19:54:07 logger 设置完成（人工恢复）
12-13 19:56:32/35 !stop 往返
12-13 19:57:06 Application stopped                    （部署 #581 前人工 Ctrl+C）
12-13 19:57:47 logger 设置完成（#581）
12-13 20:00:12 → 22:29:22 多次 !stop toggle（详见健康报告 §3）
12-13 22:01:04–22:02:06 35× _init_driver 失败（Note9/Android10 掉线）
12-13 22:02:08 Application stopped                    → 停机起点
12-13 22:26:54 logger 设置完成（#581 重启，仅 2.5min 后被暂停）
12-13 22:29:22 !stop → paused:True                    （此后暂停到部署重启）
12-14 00:10:58 logger 设置完成（#584）
```

- **进程停机（down）三段**：
  - `16:35:01 → 19:54:07` = **11946s（≈3h19m07s）**；
  - `22:02:08 → 22:26:54` = **1486s（≈24m46s）**；
  - `19:57:06 → 19:57:47` = **41s**（计划内部署重启）。
  - 合计 **13473s ≈ 3h44m33s，占 24h 的 15.6%**（可用性 ≈ **84.4%**）。前两段均由外部 Appium/设备链路触发（P2）；第三段为计划内重启。
- **人为暂停（pause，进程存活，不计停机）**：`20:00:35–20:45:16`（2681s）、`20:47:06–20:57:19`（613s）、`22:29:22–00:10:45`（6083s，部署重启才解除）。
- `#584` 段（`00:10:58→05:14:52`）**无停机、无 `Application stopped`、无暂停**。

### 2.3 段 A 的 W/E 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 首末时间 | 归属 |
|---|---|---:|---|---|
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | **37** | 16:34:58–22:02:06 | **P2**：16:35 两次（60s 超时）+ 22:01 的 35 次（设备掉线） |
| `_init_driver: Appium 连接检测失败` | E | 1 | 22:02:07 | P2：Connection refused，随后退出（与上者合计 `_init_driver`=38） |
| `wait_for_element_clickable: close_button_1 not found` | W | 11 | 08:42:33–21:55:52 | 弹窗兜底，事件驱动 |
| `react_to_page: No events triggered, pressed back` | W | 6 | 19:54:15–21:11:32 | 恢复运行/导航，事件驱动 |
| `_handle_occupied_seat: No occupant for seat N` | W | 5 | 08:41:57–21:49:27 | 座位检查时序 |
| `send_message: cannot find input box entry` | E | 4 | 16:01:57–21:52:20 | UI 瞬态 |
| `wait_for_element_clickable: input_box_entry not found` | W | 4 | 16:01:57–21:52:20 | 与上者成对 |
| `_playlist_enter: Failed to query music in playlist` | W | 3 | 20:47:02–22:01:10 | 播放列表查询/重试，事件驱动 |
| **`execute: Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)`** | **W** | **3** | **03:00:01–05:00:04** | **P4：整点 Timer 被歌单守护拒绝 → 无效重试（周期性）** |
| `check_seats_on_entry: Error checking seats: Traceback` | E | 2 | 22:01:03 / 22:29:30 | 设备掉线/暂停瞬间 StaleElement |
| `_toggle: 未找到座位面板按钮` | W | 2 | 20:00:31 / 22:01:03 | O8 同事件 + 设备掉线 |
| `execute: Command 'playlist' failed on first attempt (Failed to query music playlist)` | W | 2 | 20:47:02 / 22:01:08 | B′ 的查询失败重试 |
| `verify_focus_consistency: Rescan is not self-consistent` | W | 2 | 21:04:30 / 21:29:46 | 10s 重扫自愈 |
| `wait_for_element: heat_exchange_entry not found(10s)` | W | 2 | 21:10:28 / 21:10:38 | 同一入口双次重试 |
| `open_heat_exchange_entry: Heat exchange entry not found` | W | 2 | 21:10:28 / 21:10:38 | 同上 |
| `sweep: 达到最大滑动次数` | W | 2 | 21:21:44 / 21:58:40 | 滚动未命中 |
| `execute: Playback failed … Failed to query music playlist` | W | 2 | 22:01:08 / 22:01:10 | 设备掉线期间 |
| `_handle_occupied_seat: … already in seat N` | E | 2 | 11:37:27 / 21:53:37 | 保护性判定 |

- **旧 P1 签名在 A 中为 0**：`avatar_card: tapping the avatar did not open a seat card`=0、`expand_rescan_and_collapse` 的 E=0、`ensure_synced_on_return`=0（窗口已越过 12-13 00:11–00:34 死循环）。`expand_rescan_and_collapse`/`party_setting_*`/`drawer_session` 的字符串命中均为 D/I 正常流程日志。
- **唯一的时间/周期驱动签名是 P4 的整点 `playlist` 重试 W**；其余全部事件驱动或失败突发（P2）。

### 2.4 段 A 的 gaps>300s（按间隔降序）

| 区间 | 间隔 | 归因 |
|---|---:|---|
| 16:35:01 → 19:54:07 | **11946s** | 停机（P2：60s adbExec 超时后退出，人工恢复） |
| 22:29:31 → 00:10:58 | **6087s** | **暂停**（22:29:22 `!stop`）→ 部署重启替换进程；非停机 |
| 00:12:40 → 01:00:00 | **2840s** | #584 夜间低活跃（无事件，直到整点 Timer）；非停摆 |
| 20:00:35 → 20:45:16 | 2681s | 控制台 `!stop` 暂停（非停机） |
| 22:02:08 → 22:26:54 | 1486s | 停机（P2：设备掉线后退出） |
| 16:24:37 → 16:34:58 | 621s | 停机前低活跃静默 |
| 20:47:06 → 20:57:19 | 613s | 控制台 `!stop` 暂停 |
| 06:21:08 → 06:30:53 | 585s | 清晨低活跃 |
| 12:50:45 → 12:58:50 | 485s | 长曲目/低活跃 |
| 12:42:51 → 12:50:45 | 474s | 长曲目/低活跃 |
| 06:52:58 → 07:00:01 | 423s | 低活跃 → 整点 Timer |
| 02:53:04 → 03:00:00（12-14） | 416s | 低活跃 → 整点 Timer（P4 发生点） |
| 其余 305–410s（13 段） | — | 凌晨/上午低活跃、长曲目间隔 |

- 与 run27–run31 同型；除两段停机与两段暂停外，**无异常停摆**。

---

## 3. 段 B′｜上一构建段（#581，`19:57:47 → 22:02:08`，约 2h04m）

```text
n=1220  D=432  I=654  W=43  E=46  C=45  Traceback=4
```

- 与 run31 的 B′ **逐项完全一致**（同一窗口、同一解析口径），作为本轮基线有效。
- `logger 设置完成` 仅 `19:57:47` 一次；`Application stopped` 一次 `22:02:08`（P2 设备掉线后退出）；无 `uncaught`。
- E（46）：`_init_driver` **36**（35 次初始化失败 + 1 次 `Connection refused`，`22:01:04–22:02:07`）、`accompany_user` 1（O8）、`find_owner_seat` 1（O11）、`_perform_swipe` 1（O12）、`check_seats_on_entry` 1、`query_music` 1（`!stop` 短路）、`handle risk element` 1、`send_message` 3、`already in seat` 1。
- W（43）：`react_to_page` 5、`input_box_entry` 3、`_playlist_enter`/`Playback failed` 重试、`_toggle` 2、`verify_focus` 2、`No occupant` 2、`heat_exchange_entry` 4、`sweep` 2、`close_button_1` 2，其余为事件驱动单例。
- **结论：B′ 没有「反复 + 固定周期」的签名**；唯一密集项是 P2 的外部设备掉线突发（约 2s 间隔、62s 内终止并退出），不是持续轮询告警。

---

## 4. 段 B｜当前构建段（#584，`00:10:58 → 05:14:52`，约 5h04m）

```text
n=906  D=326  I=570  W=3  E=0  C=7  Traceback=0
```

### 4.1 可用性（【已证实】）

- `logger 设置完成` 仅 `00:10:58` 一次（本次进程）；`Application stopped` **0** 次；无 `uncaught`。
- 进程 `1568415/1568440/1568443` 自 `00:10:45/46` 存活到收尾；快照 A/C PID 完全一致，**无重启**。
- 期间**无任何 `!stop` / `pause`**；`C=7` 全部是 `update_online_users` / `handle` 的用户进/退房事件，**没有任何操作员控制台命令（`_console_input` = 0）**。
- 日志持续推进：`05:14:52 → 05:22:09`，期间 `05:17:55` 还完成了一次按歌曲年龄的自动切歌。

### 4.2 段 B 的全部 W/E/C（【已证实】）

```text
01:27:45 C update_online_users:238 - User entered: Nowornever
01:28:21 C handle:72 - User returned: Nowornever
01:29:10 C update_online_users:232 - User left: Nowornever
03:00:01 W execute:259 - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)...
03:03:17 C update_online_users:238 - User entered: 夏白鸽🕊️
03:04:02 C update_online_users:232 - User left: 夏白鸽🕊️
03:19:57 C update_online_users:238 - User entered: 夏白鸽🕊️
03:20:46 C update_online_users:232 - User left: 夏白鸽🕊️
04:00:05 W execute:259 - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)...
05:00:04 W execute:259 - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)...
```

- **E=0、Traceback=0**；3 条 W 是同一签名、同一原因（见 §4.4）。
- 段 B 内 `send_playing_message` / `skip_song` / 话题更新等业务流均正常（如 `01:00/02:00` 整点播放、`02:16` 话题更新、`05:17` 自动切歌）。

### 4.3 #584 回归判定（【已证实】：**通过，无回归**）

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | `00:10:58` 启动后连续 5h04m，无 `Application stopped`、无重启 | 通过 |
| 错误面 | `E=0`、`Traceback=0`；W 仅 3 条且为歌单守护拒绝 | 通过 |
| P1 回归 | `avatar_card` 旧变体 / `expand_rescan` E / `ensure_synced` W = 0 | 通过 |
| P2 回归 | `_init_driver` = 0 | 通过 |
| P3 / run24 / #576 / #577 | 全 0 或仅 D 级 | 通过 |
| chat 回声 | `#584` 严格跨路径回声 0；`dt=0` 重复 0 | 通过 |
| 代码生效 | `runtime_services.py:141/264/277`、`event_manager.py:628-630` 均在远端运行树命中 | 通过 |
| 旧 P1 签名 | `04.2` 无任何旧 P1 循环签名 | 通过 |

> **结论：`#584` 回归判定 = 通过（无回归）。** 5h04m 生产样本足够；未观察到 #584 三层修复（事件边界入队 / operator 优先 / 长流程让出）带来的负面行为。

### 4.4 P4【新增，周期性 WARNING】整点 `playlist` 被歌单守护拒绝后仍重试并打 W

#### 现象（【已证实】）

| 整点 | 命令入队 | 当前播放者 | 结果 | 证据 |
|---|---|---|---|---|
| 01:00:16 | `playlist ... @Timer` | Timer（上一位） | **成功** `Playback started` 01:00:58 | 当前日志 L200/L230 |
| 02:00:03 | `playlist ... @Timer` | Timer（上一位） | **成功** `Playback started` 02:00:41 | L454/L486 |
| 02:15:55 / 02:16:59 | `playlist ... @Macaron` | **Macaron**（普通用户） | 成功，`player_name = Macaron` | L572/L577、L660/L665 |
| **03:00:01** | `playlist ... @Timer` | Macaron | **拒绝** → `retrying (1/1)` → **再次拒绝** → W | L752–757 |
| **04:00:05** | `playlist ... @Timer` | Macaron | **拒绝** → 重试 → **再次拒绝** → W | L892–897 |
| **05:00:04** | `playlist ... @Timer` | Macaron | **拒绝** → 重试 → **再次拒绝** → W | L943–948 |

```text
03:00:01 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=Macaron 正在播放歌单，请等待
03:00:01 [W]execute:259 - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)...
03:00:02 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=Macaron 正在播放歌单，请等待
03:00:02 [I]send_screen_message:63 - Silent command suppressed screen message: Failed to play playlist, because Macaron 正在播放歌单，请等待
```

- 每整点产生 **2 次守护判定 + 1 条 WARNING + 1 次无效重试**；用户侧消息被 `Silent command suppressed` 静默，**不向房间广播**。
- 只要当前播放者仍是 Macaron（普通用户），该模式**每小时重复、不会自愈**。这是本轮唯一的时间/周期驱动 WARNING。

#### 机制与定性（【已证实】现象 + 【已证实】代码）

1. **拒绝本身是设计内行为（已有测试覆盖）**：
   - `PlaylistGuard.check_protection`（`src/ushareiplay/modules/playback/domain.py:374-394`）只对 `is_human_operator(caller)` 放行；`Timer` 是系统角色但**不是**人工操作者，因此当 `player_name=Macaron`（非特权）且 `caller=Timer != player_name` 时返回 `"Macaron 正在播放歌单，请等待"`。
   - 测试明确要求此行为：`tests/test_playlist_guardian.py:71-102`（Timer 的 `/radio` 在普通用户播放时被拦）、`tests/test_timer_batch_guard.py:318-330`（Timer 的 `:playlist` 被拦）。**因此不应修改守护规则。**
2. **缺陷在「策略拒绝 → 通用重试」的分类**：
   - `PlaybackResult.as_response()`（`domain.py:198-201`）对 `REJECTED` 和 `FAILED` 都只返回 `{"error": ...}`，**丢失了 `status`**。
   - `DispatchCommand.execute`（`src/ushareiplay/modules/command/use_cases.py:256-271`）只要结果含 `error` 且命令配置 `retry: true` 就重试并打 W。`playlist` 命令 `config.yaml` 配了 `retry: true`。
   - #584 已为「operator 让位」加了 `is_operator_deferred(result)` 来跳过重试，但**没有为「策略拒绝（REJECTED）」加同类短路**。这是同一类「非瞬时失败被当瞬时失败」的遗漏。
3. **影响**：
   - 功能面：正常（放弃切换用户歌单是设计意图）；用户不可见。
   - 运维面：**每小时稳定一条 WARNING + 一次无效重试**，会长期污染 W 计数、误导巡检/告警，且掩盖真正的播放失败。按本轮 §1「周期性 → 真问题，即使只是 WARNING」，定性为**真问题**。

#### 建议修复落点（本轮只诊断，不实施）

- `src/ushareiplay/modules/playback/domain.py:198-201`：`as_response()` 对 `REJECTED` 增加非重试标记（如 `{"error": ..., "rejected": True}`）；`FAILED` 保持现状。
- `src/ushareiplay/modules/command/use_cases.py:257`：重试条件扩为 `and not is_operator_deferred(result) and not result.get("rejected")`；被拒绝时以 INFO 记录原因（不产生 W、不重试）。
- 测试：新增「`PlaybackStatus.REJECTED` 不触发重试/不产生 W」用例（可扩展 `tests/test_music_playback_engine.py` / `tests/test_timer_batch_guard.py`）。
- **不改** `PlaylistGuard` 规则、不改 `config.yaml` 的 `retry` 语义、不引入双轨兼容层。

### 4.5 #584 soak 三项（run31 遗留）

| 判据 | 状态 | 证据/缺口 |
|---|---|---|
| **真机时延 <30s**（控制台 `/skip` 输入→入队） | **【未验证】** | `#584` 段 `_console_input` = **0**，窗口内无任何操作员控制台命令，无法测 `/skip` 时延。旁证：Timer 命令 `send_screen_message → [ui_lock] acquired` 同秒完成（如 `03:00:01`），说明队列路径不饿，但不等于 `/skip` 判据。**缺一次真实人工 `/skip`。** |
| **30–60min 跨整点 soak** | **满足**【已证实】 | `#584` 连续运行 **5h03m54s**，跨越 `01:00/02:00/03:00/04:00/05:00` 五个整点，无重启；soak 直接暴露了 P4。 |
| **取消/让位后不落库** | **【未验证】** | 窗口内无操作员命令、无 `deferred`/`operator_pending` 日志、无被取消的待发动作，无法核对「取消后 chat.log 无对应记录」。**缺一次真实让位/取消场景。** |

> 备注：三项中 soak 已满足；另两项因生产窗口没有人工交互样本，保持【未验证】——这是**证据缺口**，不是失败。#584 回归判定本身仍为**通过**（见 §4.3）。

---

## 5. chat 日志复核

数据来源：`chat*.log`（**mtime 过滤**到近期文件，再按时间戳裁剪）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`（段 A=26）。

### 5.1 段 A｜24h

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 213 / 167 / **46** |
| 重复率 | **21.6%** |
| 间隔分布 | dt=0 **10**；0<dt≤60 1；60<dt≤300 6；300<dt≤600 3；>600 26 |
| 严格跨路径回声（剔除长 dt 误报后） | **5** |

**5 组真实跨路径回声（全部早于 #581 部署 19:57:47）**：

| t1 | t2 | release | t2−release | dt | 文本 |
|---|---|---:|---:|---:|---|
| 11:01:28 | 11:03:22 | 11:03:20 | 2s | 114s | `souler[Joyer]说：Updating topic to Western Music` |
| 11:01:37 | 11:03:22 | 11:03:20 | 2s | 105s | `兴趣主题已更换为「Western Music」` |
| 12:10:36 | 12:14:58 | 12:14:56 | 2s | 262s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 12:14:58 | 12:18:48 | 12:18:47 | 1s | 230s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 15:03:25 | 15:23:20 | 15:23:18 | 2s | 1195s | `souler[Joyer]说：标题已更新为: 红心雷达` |

- 与 run29/run30/run31 的 5 组**完全一致**，均在 `#580` 构建期间；`#581`/`#584` 段 0 回声 → **N1 保持正向**。

**dt=0 重复对（10 组，N3 候选）**：

```text
12-13 09:07:26  进来好久了，邀请我上麦吧
12-13 21:34:16  【心动糖果铺】多拉 𝓐 温 ×2
12-13 21:34:16  【心动糖果铺】梓  墨 ×2
12-13 21:34:16  哇塞，恭喜“-帕美Panamera” ×2
12-13 21:34:16  【心动糖果铺】陈 长 安 ×2
12-13 21:34:16  【心动糖果铺】初 代 酱 酱 ×2
12-13 21:48:22  进来好久了，邀请我上麦吧
12-13 21:59:44  souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等4人
12-13 22:00:07  souler[HiGreg]送给Outlier
12-13 22:00:07  souler[HiGreg]送给𝐎𝐫𝐞𝐨.！🍪
```

- 核心批次仍是 `21:34:16` 的一次 `chat_backfill` 会话内 5 类系统公告各落盘两次（N3），与 run30/run31 同源。

### 5.2 段 B′｜#581（基线）

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 51 / 40 / **11** |
| dt=0 重复对 | **9** |
| 严格跨路径回声 | **0** |

- 与 run31 的 51 / 40 / 11 / dt0=9 **完全一致**。`dt=0` 9 组即 N3 复现（`21:34:16` 公告批 ×5、`21:48:22`、`21:59:44`、`22:00:07` ×2）。
- N1 正向样本保留：`21:34:16` 有真实话题/标题更新（`Updating topic to 偏偏中意广东歌`、`兴趣主题已更换为「偏偏中意广东歌」`、`标题已更新为: 粤语经典`），**0 跨路径回声**。

### 5.3 段 B｜#584（5h04m，本轮关键新增）

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 42 / 40 / **2** |
| dt=0 重复对 | **0** |
| 严格跨路径回声 | **0** |

- 2 组重复均为**长间隔真实业务重复**，不是 N3：
  - `souler[Joyer]说：标题已更新为: 自然声音`：`02:02:05 → 02:16:15`，dt=850s；
  - 游乐场中奖公告（柯柯…）：`02:22:59 → 04:11:08`，dt=6489s。
- **N3 在 #584 段未复现**（dt=0 = 0）；但机制仍未定论，继续由 #583 跟踪。

### 5.4 高频重复（真实业务，非回声，24h）

```text
x10 进来好久了，邀请我上麦吧
x6  𝐎𝐫𝐞𝐨.！🍪坐着火箭来啦
x5  𝐎𝐫𝐞𝐨.！🍪成为了管理员
x4  souler[Joyer]送给𝐎𝐫𝐞𝐨.！🍪
x4  游乐场中奖公告（南宫春水）
x4  souler[Joyer]说：糖糖，欢迎回家
```

- 均跨小时分布、多个用户/多次事件，属真实业务高频，不是同一次落盘回声。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 【已证实】未回退：A 中 `avatar_card` 旧变体 E=0、`expand_rescan_and_collapse` E=0、`ensure_synced_on_return` W=0（旧死循环 `12-13 00:11–00:34` 已移出窗口）；B/B′ 的 `expand_rescan`/`party_setting`/`drawer_session` 命中均为 D/I 正常日志，W/E=0。
- B′ 仅 `21:10:13` 一条 `Stale element reference for party_setting_close`（W），弹窗关闭瞬态，非循环。

### P2【外部链路，B 段未复发】Appium/设备链路丢失
- 【已证实】24h 内两段停机：`16:35:01→19:54:07`（11946s，60s adbExec 超时）与 `22:02:08→22:26:54`（1486s，Note9/Android10 从 Appium 设备列表消失 → 36× `_init_driver` → 退出）。
- **段 B（#584）未复发**：`_init_driver`=0；当前 Appium 200/ready、adb 两台 `device`。
- 两次停机的触发源均为外部设备/adb/Tailscale 链路，非业务周期缺陷；无守护自动拉起（N2）。

### P3【已修复，保持】在线人数不一致
- 【已证实】A 5 次、B′ 3 次均为 **D 级**（`Online users count mismatch`），W/E=0；B 段 0 次。

### run24 两条【保持】
- `room_name_in_dialog`：A 25 / B 5 / B′ 4，**全部 D 级**，W/E=0。
- `play_mode_key drift`：A 2 / B′ 1（`21:12:37`，recorded=list/detected=random）/ B 0，单次事件驱动。

### #576 / #577【保持】
- `Error getting song/singer text`、`Playing indicator invisible`：A/B/B′ 均 0。

### O8【观察，非问题】`accompany_user` StaleElement
- B′ 1 次（`20:00:31`），`command:seat` 执行中操作员 `!stop` + UI 重绘；B 段 0 次（`accompany_user` 的 D/I 正常日志不计）。单次、事件驱动。

### O11 / O12 / O13 / O14【观察，非问题】
- O11 `find_owner_seat` StaleElement（`20:46:53`）、O12 `_perform_swipe` W3C actions（`21:05:55`）、O13 `heat_exchange_entry` 双次重试（`21:10:28/38`）、O14 `avatar_card` 昵称未渲染（`21:19:11`）：均仅 B′ 1 次，B 段 0 次，事件驱动、自愈。

### O15【观察，风险】P2 失败后的密集重试（35×，~2s 间隔）
- 属 P2 失败模式的一部分（有界、随退出终止）；建议后续评估「有界退避 / 快速失败」，不并入本轮。

### N1【已修复，生产正向】#581 自身消息/系统通知重复落盘
- 24h 严格回声 5 组全部早于 #581；#581 与 #584 段均 0 回声；#581 段真实话题/标题更新 0 回声。**保持正向**。

### N2【残余风险，不修代码】24h 两段停机 / 无守护
- 进程停机合计 ≈3h44m33s（15.6%），可用性 ≈84.4%；均由外部 Appium/设备链路触发；无 systemd/supervisor 自动拉起。建议运维层守护（非代码范围）。

### N3【已立项 #583，待受控复现】系统公告同批重复落盘
- 【已证实】#581 段 `dt=0` 9 组（含 `21:34:16` 公告批 ×5）；**#584 段未复现（dt=0=0）**。机制仍【未验证】，由 **issue #583** 跟踪（`bug`、无 assignee、非 `ready-for-agent`）。

### P4【新增，已证实；周期性 WARNING，低危】整点 `playlist` 被歌单守护拒绝后无效重试并打 W
- 见 §4.4。`03:00/04:00/05:00` 连续三次，时间驱动、反复、不自愈；功能行为正确（守护拒绝是设计内），缺陷在「策略拒绝被当作瞬时失败」的重试分类。**建议进入修复链**。

---

## 7. issue 巡检结果

### 7.1 查询结果（`gh` 临时切到 `forchain`，结束已切回 `OutlierChainer` 并 `gh api user` 复核）

| 查询 | 结果 |
|---|---|
| `state=open && assignee=forchain && label=ready-for-agent` | **空集 `[]`** |
| `state=open`（全部） | 仅 **#583**：`assignees=[]`、`labels=[bug]`、`createdAt=2026-12-13T13:56:52Z`、state OPEN |

- 仓库 open issue 总数 = **1**；无其他已分配 issue，无遗漏。

### 7.2 基线与状态核对

- **#582** `cannot execute command immediately`：**CLOSED（COMPLETED）**，`closedAt=2026-12-13T16:13:46Z`（=00:13:46 CST），assignee=`forchain`，labels `bug`+`ready-for-agent`；由 **PR #584** 收口（`mergedAt=2026-12-13T16:09:15Z`，merge commit `768ec45c`，与远端 HEAD 一致）。
- **#583**：OPEN，**无 assignee、仅 `bug`、非 `ready-for-agent`**，状态与 run31 一致，无变化。

### 7.3 结论

- **除 #582 外，没有新的 `ready-for-agent` issue 需要纳入本轮开发计划。**
- **#583 状态未变**（未标 `ready-for-agent`、未分配 forchain），且 #584 段未复现 N3；**不纳入**本轮修复链，继续由 #583 跟踪。

---

## 8. 修复链判定

### 8.1 最终结论：**需要进入修复链**（范围仅 **P4**，低危）

理由：

1. **存在明确的周期性 WARNING**：`03:00/04:00/05:00` 连续三个整点的同一签名 `Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)`，由整点 Timer 驱动、反复出现、不自愈。按 §1 判定规则（时间/轮询驱动 + 反复 → 真问题，即使只是 WARNING），它不是观察项。
2. **根因可定位且修复面小**：`PlaybackResult.as_response()` 把 `REJECTED` 降级成普通 `error`，`DispatchCommand` 的通用重试逻辑因此对**确定性的策略拒绝**做了一次无效重试并打 W；#584 已为 `deferred` 建立同类短路，缺的是 `rejected` 的对称处理。
3. **不修会持续产生假告警**：只要普通用户持有歌单，每小时都会新增 1 条 W + 1 次无效重试，长期污染巡检与告警。
4. **守护规则本身正确**：测试已固化「Timer/他人不得顶掉普通用户的歌单」，因此修复只做「拒绝不重试、不误报」，不改守护策略。

> 判定边界：若协调者认为「守护拒绝是设计内、用户不可见，W 可接受」，可将 P4 降级为观察项；但按本轮既定判据，诊断结论为**真问题 → 需要修复链**。除此之外，本轮没有任何其他需要修复的代码缺陷。

### 8.2 必须修复清单

| 编号 | 现象 | 判定依据 | 涉及文件 | 建议修复落点 |
|---|---|---|---|---|
| **P4** | 整点 `playlist` 被歌单守护拒绝后仍 `retrying (1/1)` 并打 W；每小时 1 条，3h 连续 | §4.4：`03:00:01/04:00:05/05:00:04` 三连；`Playback rejected by song protection` ×2/时 + `retrying` W ×1/时；设计内拒绝（tests 固化） | `src/ushareiplay/modules/playback/domain.py`（`PlaybackResult.as_response` 198-201）、`src/ushareiplay/modules/command/use_cases.py`（重试条件 256-271） | `as_response()` 对 `REJECTED` 增 `rejected: True`；`use_cases.py:257` 的 `if` 增加 `and not result.get("rejected")`，拒绝以 INFO 记录；补「REJECTED 不重试/不产生 W」单测。**不改 `PlaylistGuard`。** |

### 8.3 明确「不修」清单与理由

| 编号/项 | 本轮处理 | 理由 |
|---|---|---|
| P1 座位面板/重扫死循环 | 不修（保持） | A/B/B′ 均无旧 E 签名；旧死循环已移出窗口 |
| P2 Appium/设备链路丢失（含 35× 重试） | 不修（外部链路；记 N2/O15） | 根因为外部设备/adb/Tailscale 掉线；B 段未复发 |
| P3 在线人数不一致 | 不修（保持） | 仅 D 级，W=0 |
| run24 `room_name_in_dialog` / `play_mode_key drift` | 不修（保持） | 仅 D / 单次 W |
| #576 / #577 | 不修（保持） | 0 次 |
| O8/O11/O12/O13/O14 | 不修（观察） | 单次/重试对，事件驱动，自愈；B 段 0 复发 |
| O15 重试无退避 | 不修（观察，记风险） | 有界、随退出终止；建议后续评估 |
| N1 | 不修（已修，正向） | 回声 0，#581/#584 均无回归 |
| N2 两段停机 / 无守护 | 不修代码（运维风险） | 需 systemd/supervisor/外部探活 |
| N3 / #583 | 不并入（另跟踪） | 机制未定论，非 `ready-for-agent`；#584 段未复现 |
| #584 回归 | 不修（判定通过） | 5h04m 无回归证据；人工 soak 两项为证据缺口 |

### 8.4 与 run30/run31 量化对比

| 指标 | run30 | run31 | run32 | 变化与归因 |
|---|---:|---:|---:|---|
| 段 A（24h）n | 5398 | 5667 | **4860** | 窗口后移近 5h；12-13 00:11–00:34 P1 死循环移出 |
| 段 A W / E / C | 130 / 75 / 70 | 138 / 110 / 75 | **63 / 51 / 78** | W/E 下降主因 P1 死循环移出；E 中仍含 P2 的 37× 初始化失败 + 1× 连接检测失败 |
| 段 A Traceback | 17 | 19 | **5** | P1 的 14 条随窗口移出；余 5 条均为单次 UI StaleElement |
| B′（#581）n / W / E / TB | 787（1h40m） | 1220（2h04m） | **1220 / 43 / 46 / 4** | 与 run31 逐项一致 |
| B（当前构建）n | — | 145（1m42s，#584） | **906（5h04m，#584）** | 样本从不足变为充足 |
| B（#584）W / E / TB | — | 0 / 0 / 0（不足） | **3 / 0 / 0** | 3 W 全为 P4；E/TB 均 0 |
| **#584 回归** | — | 【未验证】 | **通过（无回归）** | 5h04m、0 E、0 TB、无重启 |
| 新周期性 WARNING | 无 | 无 | **P4 ×3（整点 playlist）** | 本轮新增 |
| chat 24h（records/pairs） | 254 / 63 | 244 / 65 | **213 / 46** | 窗口偏移；重复率 21.6% vs 26.6%，同量级 |
| chat #584（records/pairs/dt0） | — | 2 / 0 / 0 | **42 / 2 / 0** | N3 未复现 |
| P3 W / #576 / #577 | 0 / 0 / 0 | 0 / 0 / 0 | **0 / 0 / 0** | 保持 |

> 除 P4 外，run32 与 run30/run31 的分布同量级、无新增周期性签名；#584 已可判定为无回归。

---

## 9. 未验证 / 遗留风险

| 项 | 分档 | 说明 |
|---|---|---|
| #584 真机时延 <30s | 【未验证】 | #584 段无操作员控制台命令（`_console_input`=0）；需一次真实 `/skip` 观测「输入→入队」时延。 |
| #584 取消/让位后不落库 | 【未验证】 | 同上，无让位/取消场景；需真实 operator pending 下核对 chat.log 无对应记录。 |
| N3 的重复机制 | 【未验证】 | 「补漏重派发」vs「屏幕同扫同文本」未定论；#584 段未复现，需受控复现。 |
| P2 的触发根因（设备侧） | 【推断】 | 日志证明 Note9(Android10) 掉线 / adbExec 超时；缺设备侧 adb/Tailscale 直接证据。 |
| 35× 重试的代码路径与退避策略 | 【未验证】 | 现象已证实（~2s×35），循环未逐行核对。 |
| P2 频率趋势 | 【未验证】 | 24h 内两次（16:35、22:01），间隔约 5.4h；是否持续加速需后续观察。 |
| `!stop` 发出者与意图、暂停是否自动恢复 | 【推断】/【未验证】 | 无自动恢复；本轮暂停由部署重启解除。 |
| 可用性（运维缺口） | 【已量化】 | 24h 停机 ≈3h44m33s（15.6%），可用性 ≈84.4%；无守护自动拉起。 |
| P4 的修复后效果 | 【未验证】 | 本轮未改代码；修复需在下一轮 soak 验证「整点不产生 W、命令仍被守护拒绝」。 |

---

## 10. 本轮关键答案（一句话）

- **远端状态**：`#584` 运行中（`00:10:58` 起连续 5h04m 未重启），Appium 200/ready、adb 两台 `device`、日志推进、`E=0/TB=0`、未暂停；本轮未做任何恢复动作。
- **#584 回归**：**通过（无回归）**；5h04m 生产样本，无 P1/P2/P3/run24/#576/#577 回退，无重启、无 `Application stopped`。
- **24h 周期性告警**：**新增 P4** —— 整点 `playlist` 被歌单守护拒绝后仍重试并打 W（`03:00/04:00/05:00` 连续 3 次）；其余 W/E 均事件驱动或 P2 失败突发。
- **issue**：`#582` 已由 `#584` 收口并关闭；**除 #582 外无新的 `ready-for-agent`**；唯一 open 为 `#583`（N3，状态未变、#584 段未复现）。
- **修复链判定**：**需要进入修复链，范围仅 P4**（拒绝不重试、不误报；不改守护规则）。#584 soak 的「真机时延」「取消/让位不落库」仍【未验证】，需一次真实人工 `/skip` 收口。
