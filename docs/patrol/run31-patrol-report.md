# run31 巡检报告（24h 日志复核 + issue 巡检 + 修复链判定）

- 主控 task：`task_3df125a23802`；dispatch：`ctx_485108fb1bab`；轮次：run31。
- 时间基准：远端 `2026-12-14 00:06:23 CST`（`date +%Z` = `CST`，UTC+08:00）；健康取证见 [run31-health-report.md](./run31-health-report.md)。
- **重要背景**：分析期间部署 worker 完成 **PR #584 squash 合并并重启服务**（HEAD `cf8fed78`(#581) → `768ec45c`(#584)，服务进程 `00:10:45/46` 换新）。本轮把这次重启作为**分段边界**，不当作故障。
- 日志取数窗口（滚动最近 24h，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-13 00:06:23 → 2026-12-14 00:06:23 CST`（实际首末记录 `12-13 00:10:28 → 12-13 22:29:31`；`00:06:23–00:10:28` 是上一段 63min 停机的尾部）。
  - **段 B′｜上一构建段（主基线，#581）**：`12-13 19:57:47 → 22:02:08 CST`（约 2h04m，`n=1220`）。
  - **段 B｜当前构建段（#584，部署后）**：`12-14 00:10:58 → 00:12:40 CST`（部署后仅约 1m42s 活跃，**样本不足**）。
  - 附：分析起点还有一段 **#581 暂停片** `12-13 22:26:54 → 22:29:31`（`n=151`，`22:29:22` 被 `!stop` 暂停，后由部署替换）；已计入段 A。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；两套正则——`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后**有空格**。
- **解析防污染**：日志目录含大量历史轮转文件（含上一年同名 `MM-DD`），仅按时间戳硬拼 2026 会把旧年记录误计入窗口。本轮改用 **mtime 过滤**（只读 `mtime ≥ 12-12 20:00` 的文件），再用时间戳裁剪；chat 侧因此校正为 `244` 条（对照未过滤时的 `874` 条，后者是把 2025 年文件误计）。
- 分档沿用【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=**5667**，D=2060 / I=3284 / **W=138 / E=110** / C=75，`Traceback`=**19**。高位 W/E 仍集中在 `00:11–00:34` 的旧构建 P1 死循环（14 TB）与 **22:01 的 Appium/设备链路丢失**（35× `_init_driver` + 相关）。 |
| 段 B′｜#581 完整段（2h04m） | n=**1220**，D=432 / I=654 / **W=43 / E=46** / C=45，`Traceback`=**4**。**唯一“密集”项是 22:01:04–22:02:06 的 35× `_init_driver` 失败突发（外部设备掉线）**，其余 W/E 全部事件驱动、可逐条对上操作员动作/UI 事件。 |
| 段 B｜#584（部署后 1m42s） | n=**145**，D=33 / I=112 / **W=0 / E=0** / C=0，`Traceback`=**0**。启动干净，但样本不足，**回归判定【未验证】**。 |
| **新的周期性 WARNING/ERROR** | **没有**【已证实】。段 A/B′ 的重复签名中，除 P2 的 35× 突发（外部链路、约 2s 间隔、62s 内终止并退进程）外，**无固定周期的时间/轮询驱动签名**。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：`avatar_card` 旧变体 E=14、`expand_rescan` E=14、`ensure_synced` W=14 全部在 `00:11–00:34`（#580 部署前）；B′/B 全 0。 |
| P2（Appium/设备链路丢失） | **复发 1 次**【已证实事件】：`22:01:04–22:02:06` Note9(Android10) 从 Appium 设备列表消失 → 35× `_init_driver` 失败 → `22:02:07 Connection refused` → `22:02:08 Application stopped` → **停机 1486s(≈24m46s)** → `22:26:54` 人工/部署前重启。触发源为外部设备/adb 链路。 |
| P3（在线人数不一致） | **保持**【已证实】：段 A/B′ 均 **仅 D 级**（A D=6、B′ D=3），W/E=0。 |
| run24 两条 / #576 / #577 | **全部保持**【已证实】：`room_name_in_dialog` 仅 D（A D=42、B′ D=4）；`play_mode_key drift` 仅单次 W（21:12:37）；`Error getting song/singer text` / `Playing indicator invisible` 均 0。 |
| O8/O11/O12（座位 StaleElement / swipe） | **保持，事件驱动**：`accompany_user` 20:00:31、`find_owner_seat` 20:46:53、`_perform_swipe` 21:05:55 各 1 次；22:01:03 与 22:29:30 的 `check_seats_on_entry` StaleElement 亦为 UI 重绘/设备掉线所致，单次非循环。 |
| **N1（#581 去重）** | **有正向样本，可信度上调**：段 A 24h 严格跨路径回声 **5 组，全部早于 #581 部署**；#581 段（B′）在 21:34:16 有**真实的话题/标题更新**却 **0 跨路径回声** → 与 #580 时期“话题/标题更新必回声”形成对照。仍标【样本有限】而非定论。 |
| **N3（系统公告同批重复）** | **复现【已证实】**：`#581` 段 `dt=0` 重复对 9 组（21:34:16 公告批 ×5、21:48:22/21:59:44/22:00:07 各 ×2）；机制仍【未验证】，已由 **issue #583** 跟踪（非 `ready-for-agent`）。 |
| chat 重复 | 24h：244 条 / 去重 179 / 重复对 65（**26.6%**），dt=0 13 对；#581：51 / 40 / 11（21.6%），dt=0 9 对；#584：2 条无重复。与 run30（254/191/63，24.8%）量级一致。 |
| **#582** | **已关闭（COMPLETED）**，`closedAt 2026-12-13T16:13:46Z`（=00:13:46 CST），由 **PR #584**（merge commit `768ec45c`）收口；#584 代码符号已在远端运行树核实。 |
| **issue 巡检结论** | **除 #582 外没有新的 `ready-for-agent` issue**。当前仓库 **open issue 仅 #583（N3）**，无 assignee、仅 `bug` 标签、**非 `ready-for-agent`**。 |
| **修复链判定** | **本轮不需要进入修复链**（§8）。#582 的修复已由 #584 完成并部署；本轮无新增周期性代码缺陷；唯一新增告警量来自外部 P2 设备掉线；N3 由 #583 单独跟踪。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）**= 真问题，即使只是 WARNING。孤立、事件驱动、每次自愈的告警 = 观察项，须给出理由与历史速率对照。
- 段 A 是滚动 24h，含旧构建（#580 部署前）历史。**段 B′（#581 全段）与段 B（#584）才是判断“修复保持 / 新问题”的依据**。
- 签名归一化：数字替换为 `N` 后，仅在 `W/E/C` 上聚类（D 级探针单独说明）。
- `Traceback` 计数口径：记录文本（含首行）出现 `Traceback (most recent call last)` 即计 1；**本轮已修正**“仅侦察续行”导致的漏计。
- chat 重复对口径：同一文本相邻两次出现（k 次记 k−1 对）；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2`、`t2 − R ≤ 90s` 且 `dt > 0`。长 `dt`（如 19h）命中按 run30 惯例视为误报剔除。

---

## 2. 段 A｜24h 全窗口（`12-13 00:06:23 → 12-14 00:06:23`）

### 2.1 按文件分布（合计 5667 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-13_01-26-17.log` | 850 | 322 | 394 | 75 | 58 | 1 | 14 | 00:10:28→01:26:17 |
| `UShareIPlay_2026-12-13_16-08-04.log` | 3216 | 1235 | 1941 | 18 | 3 | 19 | 0 | 01:29:27→16:08:04 |
| `UShareIPlay_2026-12-13_16-35-01.log` | 134 | 25 | 107 | 0 | 2 | 0 | 0 | 16:08:45→16:35:01 |
| `UShareIPlay_2026-12-13_19-57-06.log` | 96 | 9 | 80 | 1 | 0 | 6 | 0 | 19:54:07→19:57:06 |
| `UShareIPlay_2026-12-13_22-02-08.log` | 1220 | 432 | 654 | 43 | 46 | 45 | 4 | 19:57:47→22:02:08 |
| `UShareIPlay_2026-12-13_22-29-31.log`（旧活动文件轮转而来，暂停片） | 151 | 37 | 108 | 1 | 1 | 4 | 1 | 22:26:54→22:29:31 |
| **合计** | **5667** | **2060** | **3284** | **138** | **110** | **75** | **19** | — |

- `Traceback` 19 条：14 条在 `00:11:45–00:33:57`（旧构建 P1 `expand_rescan_and_collapse` 栈）；4 条在 #581 段（`20:00:31` O8、`20:46:53` O11、`21:05:55` O12、`22:01:03` 设备掉线时 StaleElement）；1 条在暂停片 `22:29:30`（暂停瞬间 UI 重绘 StaleElement）。
- 与 run30 段 A（n=5398、W130/E75/TB17）相比：**n/W 同量级；E +35、TB +2，几乎全部来自 22:01 的 P2 设备掉线突发**。

### 2.2 可用性与停机（【已证实】）

```text
12-12 23:07:42 Application stopped                     （窗口前；63min 停机的起点）
12-13 00:10:28 logger 设置完成                         （恢复，窗口内首记录）
12-13 01:29:27 logger 设置完成（#580 部署）
12-13 16:08:45 logger 设置完成（同 #580）
12-13 16:35:01 Application stopped                     （60s adbExec 超时后退出）
12-13 19:54:07 logger 设置完成（人工恢复）
12-13 19:56:32/35 !stop 往返
12-13 19:57:06 Application stopped                     （部署 #581 前的人工 Ctrl+C）
12-13 19:57:47 logger 设置完成（#581）
12-13 20:00:12 → 22:29:22 多次 !stop toggle（详见健康报告 §3）
12-13 22:01:04–22:02:06 35× _init_driver 失败
12-13 22:02:08 Application stopped                     （设备链路丢失后退出）
12-13 22:26:54 logger 设置完成（#581 重启，仅 2.5min 后被暂停）
12-14 00:10:58 logger 设置完成（#584，窗口截止后）
```

- **窗口内进程停机（down）三段**：
  - `00:06:23 → 00:10:28` = **245s**（上一段 63min 停机的尾部，停机起点 `12-12 23:07:42` 在窗口外）；
  - `16:35:01 → 19:54:07` = **11946s（≈3h19m）**；
  - `22:02:08 → 22:26:54` = **1486s（≈24m46s）**。
  - 合计 **13677s ≈ 3h48m，占 24h 的 15.8%**（可用性 ≈84.2%）。三段均由外部 Appium/设备链路触发（P2），非业务逻辑周期性缺陷。
- **窗口内人为暂停（pause，进程存活）**：`20:00:35–20:45:16`（2681s）、`20:46:58–20:58:15`（≈677s）、`22:29:22–00:10:45`（跨窗口边界，部署重启才解除）。暂停不等于停机。

### 2.3 段 A 的 W/E 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 首末时间 | 归属 |
|---|---|---:|---|---|
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | **37** | 16:34:58–22:02:06 | **P2**：16:35 两次(60s) + 22:01 35 次(设备掉线) |
| `wait_for_any_element: ['party_setting_title','party_setting_button'] 超时` | E | 28 | 00:11–00:34 | **旧构建 P1** |
| `react_to_page: No events triggered, pressed back` | W | 22 | 00:10–21:11 | 旧 P1 下游 + 事件驱动 |
| `_toggle: 未找到座位面板按钮` | W | 17 | 00:11–22:01 | 旧 P1 下游 + O8 + 22:01 |
| `wait_for_element_clickable: party_setting_button` | W | 14 | 00:12–00:34 | 旧 P1 下游 |
| `ensure_synced_on_return: Room profile not grounded` | W | 14 | 00:12–00:34 | 旧 P1 下游 |
| `drawer_session: 打不开在线用户抽屉` | W | 14 | 00:12–00:34 | 旧 P1 下游 |
| `expand_rescan_and_collapse: Error … Traceback` | E | 14 | 00:11–00:33 | **旧 P1 根因** |
| `avatar_card: tapping the avatar did not open a seat card` | E | 14 | 00:11–00:33 | **旧 P1 根因** |
| `wait_for_element_clickable: close_button_1` | W | 13 | 01:10–21:55 | 弹窗兜底（事件驱动） |
| `input_box_entry not found` | W | 5 | 01:49–21:52 | UI 瞬态 |
| `_handle_occupied_seat: No occupant for seat N` | W | 5 | 08:41–21:49 | 座位检查时序 |
| `send_message: cannot find input box entry` | E | 5 | 01:49–21:52 | 同上瞬态 |
| `_handle_occupied_seat: … is already in seat N` | E | 3 | 01:09–21:53 | 保护性判定 |
| `check_seats_on_entry: Error … Traceback` | E | 2 | 22:01:03 / 22:29:30 | UI 重绘 StaleElement |

- 上表高位 E/W 中，**旧 P1 部分（party_setting / avatar_card / expand_rescan / ensure_synced / drawer_session / react_to_page）全部落在 `00:11–00:34`，即 #580 部署前**；B′/B 中这些签名均为 0（见 §3/§4）。
- 单次 E/W（O 类）见 §6。

### 2.4 段 A 的 gaps>300s

- **停机**：`16:35:01→19:54:07`=11946s、`22:02:08→22:26:54`=1486s（+窗口前 63min 停机尾部）。
- **暂停**：`20:00:35→20:45:16`=2681s、`20:47:06→20:57:19`=613s。
- **低活跃/长曲目**：`16:24:37→16:34:58`=621s（停机前静默）、`06:21:08→06:30:53`=585s、`12:50:45→12:58:50`=485s、`12:42:51→12:50:45`=474s，另有多段 303–455s（凌晨/清晨）。与 run27–run30 同型，非停摆。

---

## 3. 段 B′｜上一构建段（#581，`19:57:47 → 22:02:08`，约 2h04m）

```text
n=1220  D=432  I=654  W=43  E=46  C=45  Traceback=4
```

### 3.1 可用性

- `logger 设置完成` 仅 `19:57:47` 一次（同一进程）；`Application stopped` 一次 `22:02:08`（P2 设备掉线后退出）；无 `uncaught`。
- 本段跨越 run30 的 B 窗口（19:57:47–21:37:42）并延长约 24.5min 至 `22:02:08`；**延长部分的核心新事件就是 22:01 的 P2 突发**。
- 期间 4 次 `!stop` 往返（20:00/20:45、20:46/20:58、21:01、21:21），均为暂停/恢复，不是重启；`20:46:25` `派对关闭了` → 重建房（业务事件）。

### 3.2 B′ 全部 W/E 归并

**E（46 条）**：

| 类别 | 次数 | 时间 | 定性 |
|---|---:|---|---|
| `_init_driver: 初始化 Appium Remote Driver 失败` | **35** | 22:01:04–22:02:06 | **P2**：Note9(Android10) 掉线，Appium 只剩 emulator-5554(Android13)；约 2s 一次密集重试 |
| `_init_driver: Appium 连接检测失败` | 1 | 22:02:07 | P2：Connection refused，随后退出 |
| `accompany_user: Error accompanying user: Traceback`（StaleElement） | 1 | 20:00:31 | **O8**：`command:seat` 执行中操作员 `!stop` + UI 重绘 |
| `find_owner_seat: Error finding seat: Traceback`（StaleElement） | 1 | 20:46:53 | **O11**：重建房后找房主座位 |
| `_perform_swipe: Error performing swipe: Traceback`（W3C actions） | 1 | 21:05:55 | **O12**：滚动聊天区失败后终止本轮 |
| `check_seats_on_entry: Error checking seats: Traceback`（StaleElement） | 1 | 22:01:03 | 设备掉线瞬间 UI 重绘 |
| `query_music: failed to find search box` | 1 | 20:47:02 | 20:46:58 `!stop` 后 UI wait 被暂停短路（同秒 W 明确 `skipped … paused`） |
| `handle: Error processing risk element floating_entry` | 1 | 20:59:03 | 恢复后风控浮层 StaleElement |
| `send_message: cannot find input box entry` | 3 | 21:11:06/20、21:52:20 | UI 瞬态，后续成功 |
| `_handle_occupied_seat: … is already in seat 10` | 1 | 21:53:37 | 保护性判定 |

**W（43 条）分组**：

| 签名 | 次数 | 时间 | 定性 |
|---|---:|---|---|
| `react_to_page: No events … pressed back` | 5 | 20:45–21:11 | 恢复运行后未知页/建房/`/info` 导航，间隔非固定 |
| `wait_for_element_clickable: input_box_entry` | 3 | 21:11–21:52 | 与 `send_message` E 成对 |
| `_playlist_enter: Failed to query music in playlist`（含 `execute Playback failed`/`retry`） | 8 | 20:47–22:01 | 播放列表查询/重试，事件驱动 |
| `_toggle: 未找到座位面板按钮` | 2 | 20:00:31、22:01:03 | O8 同一事件 + 设备掉线 |
| `verify_focus_consistency: Rescan is not self-consistent` | 2 | 21:04:30、21:29:46 | 10s 重扫自愈 |
| `_handle_occupied_seat: No occupant for seat N` | 2 | 21:07:18、21:49:27 | 进/返房座位检查时序 |
| `heat_exchange_entry` 未找到（`wait_for_element`+`open_` 各 2） | 4 | 21:10:28/38 | 同一次热力入口的双次 10s 重试 |
| `sweep: 达到最大滑动次数` | 2 | 21:21:44、21:58:40 | 滚动未命中，单次 |
| `close_button_1 not found` | 2 | 21:55:18/52 | 弹窗兜底 |
| 单例 W：`派对关闭了`、`_after_party_created`、`wait_for_any_element skipped`、`navigate_to_element`、`search_box skipped`、`drain cancelled by !stop`、`swipe 滑动失败`、`Failed to find greet button`、`Stale party_setting_close`、`play_mode_key drift`、`avatar_card 昵称未渲染`、`apply_probe_result`、`_apply_snapshot` | 13 | 20:46–21:29 | 全部事件驱动 |

> **结论：B′ 没有“反复 + 固定周期”的签名。** 唯一的密集重复是 22:01 的 35× `_init_driver`，属 **P2 外部设备掉线的失败重试突发**（~62s 内终止并退进程），不是持续的时间/轮询告警。其余每条 W/E 均可对上操作员动作、`!stop` 暂停或单次 UI 事件。

### 3.3 22:01 P2 事件时间线（【已证实现象 / 推断根因】）

```text
22:01:03 [D] is_expanded:270 - 座位面板按钮不在页面上，沿用缓存状态
22:01:03 [W] _toggle:289 - 未找到座位面板按钮，无法切到 '收起' 状态
22:01:03 [D] acquire:101 - [ui_lock] released: seat_auto_invite:HiGreg
22:01:03 [E] check_seats_on_entry:1086 - Error checking seats: Traceback
            → use_cases.py:1048/1103/1453/1464 → expand_and_find_desks → seat_panel_reader.py:202 _desk_bounds
            → StaleElementReferenceException: userRoot do not exist in DOM anymore
22:01:03 [I] execute_keyword:805 - Keyword 'Lofi' executed by Timer
22:01:04 [E] _init_driver:428 - 初始化 Appium Remote Driver 失败:
            [网络连接诊断] … Unable to find an active device or emulator with OS 10.
            The following are available: emulator-5554 (13)          ← Note9/Android10 掉线
22:01:04–22:02:06  → 35 次同签名（约 2s 间隔）
22:02:07 [E] _init_driver:417 - Appium 连接检测失败: [Errno 111] Connection refused
22:02:08 [I] stop:401 - Application stopped                     ← 进程退出，停机开始
```

- **【已证实】**：Appium 端报告“找不到 OS 10 设备，只剩 emulator-5554(Android13)”，即目标 Note9 掉线；随后 Appium 连接也被拒。
- **【推断】**：根因是外部设备/adb/Tailscale 链路丢失（与 16:35 的 `adbExec 60s timeout` 同类，只是表现从“getprop 超时”变成“设备从列表消失”）。
- **新观察（P2 子项）**：失败后出现 **35 次近乎无退避的重试**（~2s 一次）才退出。这是 P2 失败模式的一部分（有界、最终退出），**不单独构成周期性告警**；建议后续评估“有界退避 / 快速失败”以缩短无效重试，但不属本轮修复项。

---

## 4. 段 B｜当前构建段（#584，`00:10:58 → 00:12:40`，约 1m42s）

```text
n=145  D=33  I=112  W=0  E=0  C=0  Traceback=0
```

- 启动序列干净：`logger 设置完成: SoulHandler/QQMusicHandler` → `wire_services` → `load_all_commands` → 首次 `command:seat` 完成 `1/1 commands processed`（00:12:40）。
- **零 W/E/TB**；`00:12:40` 后至实时复查（00:16:49）静默 255s，未命中 `toggle_paused`/`paused by !stop`/`Application stopped`，属低活跃静默（<300s）。
- #584 代码已在远端运行树核实：`runtime_services.py` 有 `has_pending_input`(264)/`route_pending_input`(277)，`event_manager.py:628-630` 在事件批次内调用。
- **回归判定【未验证】**：仅约 1m42s 活跃样本，不足以下结论；需下一轮 soak 覆盖长事件批次 + 控制台 `/skip` 及时性验收。

---

## 5. chat 日志复核

数据来源：`chat*.log`（**mtime 过滤**到近期文件，再按时间戳裁剪）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`（段 A=25）。

### 5.1 段 A｜24h

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 244 / 179 / **65** |
| 重复率 | **26.6%** |
| 间隔分布 | dt=0 **13**；0<dt≤60 1；60<dt≤300 8；300<dt≤600 4；>600 39 |
| 严格跨路径回声（剔除长 dt 误报后） | **5** |

**5 组真实跨路径回声（全部早于 #581 部署 19:57:47）**：

| t1 | t2 | release | t2−release | dt | 文本 |
|---|---|---|---:|---:|---|
| 11:01:28 | 11:03:22 | 11:03:20 | 2s | 114s | `souler[Joyer]说：Updating topic to Western Music` |
| 11:01:37 | 11:03:22 | 11:03:20 | 2s | 105s | `兴趣主题已更换为「Western Music」` |
| 12:10:36 | 12:14:58 | 12:14:56 | 2s | 262s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 12:14:58 | 12:18:48 | 12:18:47 | 1s | 230s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 15:03:25 | 15:23:20 | 15:23:18 | 2s | 1195s | `souler[Joyer]说：标题已更新为: 红心雷达` |

- 与 run29/run30 的 5 组**完全一致**，均在 `#580` 构建期间。
- 规则另命中 1 组 `01:43:57 → 21:06:32`（同一入场通知，dt≈19h），按惯例判为**误报剔除**（19 小时不可能是同一次窗口重排）。

### 5.2 段 B′｜#581

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 51 / 40 / **11** |
| 重复率 | **21.6%** |
| 间隔分布 | dt=0 **9**；0<dt≤60 1；>600 1 |
| 严格跨路径回声 | **0** |

- **N1 正向样本【已证实现象】**：本段 `21:34:16` 发生了真实的话题/标题更新（`Updating topic to 偏偏中意广东歌`、`兴趣主题已更换为「偏偏中意广东歌」`、`标题已更新为: 粤语经典`），**未产生任何跨路径回声**；而 `#580` 时期同类更新（11:01/12:10/12:14/15:03）均回声。→ **#581 的 `_is_own_or_system_echo` 在实际生产中表现符合预期**（仍标【样本有限】：本段仅一组更新）。
- **N3 复现【已证实现象】**：`#581` 段 `dt=0` 重复对 **9 组**：
  - `21:34:16` 系统公告批：`【心动糖果铺】…`×5 类各 2 次（「多拉 𝓐 温」「梓  墨」「陈 长 安」「初 代 酱 酱」+「-帕美Panamera 游乐场」）——**即 run30 N3 的同批重复**；
  - `21:48:22` `进来好久了，邀请我上麦吧` ×2；
  - `21:59:44` `souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等4人` ×2；
  - `22:00:07` `souler[HiGreg]送给Outlier` ×2、`souler[HiGreg]送给𝐎𝐫𝐞𝐨.！🍪` ×2。
  - **机制仍【未验证】**：run30 提出的两种解释（补漏重派发 vs 屏幕同扫同文本）尚未定论。已由 **issue #583** 跟踪，未并入修复链。

### 5.3 段 B｜#584（部署后）

- 记录数 2、去重 2、重复对 0、严格回声 0（样本极小）。

### 5.4 高频重复（真实业务，非回声，24h）

```text
x10 进来好久了，邀请我上麦吧          12-13 01:11 .. 21:48
x6  𝐎𝐫𝐞𝐨.！🍪坐着火箭来啦            12-13 01:09 .. 21:48
x5  𝐎𝐫𝐞𝐨.！🍪成为了管理员            12-13 01:38 .. 12:17
x4  souler[Joyer]送给𝐎𝐫𝐞𝐨.！🍪         12-13 01:12 .. 11:39
x4  游乐场中奖公告（南宫春水）          12-13 01:27 .. 01:30
x4  souler[Joyer]说：糖糖，欢迎回家     12-13 08:44 .. 16:04
```

- 均跨小时分布、多个用户/多次事件，属真实业务高频，不是同一次落盘回声。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 【已证实】未回退：`avatar_card` 旧变体 E=14、`expand_rescan` E=14、`ensure_synced` W=14、`party_setting` E/W 全部在 `00:11–00:34`（#580 部署前）；#581/#584 段均为 0。
- 22:01:03 的 `座位面板按钮不在页面上` 是 **D 级**（`is_expanded:270 沿用缓存状态`），伴随 `_toggle` W，属设备掉线瞬间 UI 重绘，非 P1 循环。

### P2【复发 1 次，外部链路】Appium/设备链路丢失导致退出
- 【已证实】`22:01:04–22:02:06` Note9(Android10) 掉线 → 35× `_init_driver` 失败 → 22:02:08 退出 → 停机 **1486s**；`22:26:54` 恢复。
- 与 12-13 `16:34:58/16:35:00`（60s `adbExec` 超时 → 停机 11946s）同属外部 Appium/adb/Tailscale 链路事件；两事件间隔约 5.4h（16:35→22:01），更早 `12-12 23:06` 为 20s 超时。**非固定周期**，但**频率有上升迹象**，属可用性风险（N2），非代码周期缺陷。

### P3【已修复，保持】在线人数不一致
- 【已证实】段 A/B′ 均仅 **D 级**（A D=6、B′ D=3），W/E=0。

### run24 两条【保持】
- `room_name_in_dialog`：A D=42、B′ D=4，W/E=0。
- `play_mode_key drift`：A W=2、B′ W=1（21:12:37，recorded=list/detected=random），单次事件驱动。

### #576 / #577【保持】
- `Error getting song/singer text`、`Playing indicator invisible`：A/B′/B 均 0。

### O8【观察，非问题】`accompany_user` StaleElement（20:00:31）
- 与 run29/run30 同一事件：`command:seat` 执行中操作员 `!stop` + UI 重绘，`_desk_bounds` 命中 `userRoot` StaleElement；单次、事件驱动、预存签名。

### O11【观察，非问题】`find_owner_seat` StaleElement（20:46:53）
- 重建房后找房主座位，`_desk_bounds` 命中 StaleElement；单次，随后继续建房。

### O12【观察，非问题】`_perform_swipe` W3C actions 失败（21:05:55）
- `InvalidElementStateException: Unable to perform W3C actions`，伴随 `sweep 滑动失败，终止`；单次，正常退出本轮。

### O13【观察，非问题】`heat_exchange_entry` 未找到（21:10:28/38）
- 同一次热力兑换入口的双次 10s 重试；单次事件。

### O14【观察，非问题】`avatar_card` 昵称未渲染变体（21:19:11）
- `Seat 9: seat card is on screen but the nickname had not rendered within 4.0s`，W 级，单次；与旧 P1 的 E 级“avatar 点击未开卡”不同。

### O15【观察，新】P2 失败后的密集重试（35×，~2s 间隔）
- 见 §3.3。属 P2 失败模式的一部分（有界、最终退出），不是持续周期性告警；建议后续评估“有界退避 / 快速失败”，不并入本轮。

### N1【已修复，生产有正向样本】#581 自身消息/系统通知重复落盘
- 段 A 的 5 组严格回声全部早于 #581 部署；**#581 段在 21:34:16 有真实话题/标题更新却 0 回声**（与 #580 时期形成对照）。可信度上调，但仍标【样本有限】，继续在后续巡检验证。

### N2【残余风险，不修代码】24h 两段停机（3h19m + 24m46s）
- 均由外部 Appium/设备链路触发进程退出；无 systemd/supervisor 自动拉起。**可用性风险**，建议运维层守护（非代码范围）。

### N3【已立项 #583，待受控复现】系统公告同批重复落盘
- 【已证实】#581 段 `dt=0` 重复对 9 组（含 21:34:16 公告批 ×5）；机制仍【未验证】。已由 **issue #583** 跟踪，`bug` 标签、非 `ready-for-agent`，不并入本轮。

---

## 7. issue 巡检结果

### 7.1 全量 open issue（`gh issue list --state open`）

| 编号 | 标题 | 状态 | assignee | labels |
|---|---|---|---|---|
| **#583** | 系统公告在一次 chat_backfill 会话内同批重复落盘（N3，待受控复现） | OPEN | （无） | `bug` |

- 仓库 issue 总数 221，**open=1（#583）**，closed=220。
- `assignee=forchain && label=ready-for-agent && state=open` 查询结果：**空集**。

### 7.2 #582 状态核对

- **#582 `cannot execute command immediately`：CLOSED（COMPLETED）**，`closedAt 2026-12-13T16:13:46Z`（=00:13:46 CST），assignee=forchain，labels `bug`+`ready-for-agent`。
- 由 **PR #584** 收口：`gh pr view 584` → MERGED，mergedAt `16:09:15Z`、merge commit `768ec45c`，与远端 HEAD 一致；#584 代码符号已在远端运行树核实。

### 7.3 结论

- **除 #582 外，没有新的 `ready-for-agent` issue 需要纳入本轮开发计划。**
- 唯一 open 的 #583 是 N3（待受控复现、修法未定），**不应**在本轮当作可执行修复项；由协调者决定后续是否推进受控复现并加 `ready-for-agent`。

---

## 8. 修复链判定

### 8.1 最终结论：**本轮不需要进入修复链**

理由：

1. **没有新的周期性问题**：段 A/B′ 的 W/E 重复签名，除 P2 的外部设备掉线突发外，全部是事件驱动/重试对，没有“反复 + 固定周期”的签名（满足 run30 §1 观察项判据）。
2. **既有修复全部保持**：P1、P3、run24 两条、#576、#577 均未见回退（B′/B 为 0 或仅 D 级）。
3. **#582 已收口**：PR #584 合并并部署，issue 已关闭；本轮无需再排修复。
4. **唯一新增 E 量来自 P2**：35× `_init_driver` + 一次退出，根因是外部 Appium/设备链路（Note9 掉线），按既定规则“外部偶发 → 不修复，只记风险（N2）”，不新增代码修复项。
5. **N3 已立项 #583**：机制未定论、非 `ready-for-agent`，不并入本轮修复链。
6. **#584 回归属【未验证】**：样本仅约 1m42s，够不上“需要修复”的证据；应进入下一轮 soak，而非现在开修复链。

### 8.2 与 run30 逐项对比（量化“无需修复”依据）

| 指标 | run30 | run31 | 变化与归因 |
|---|---:|---:|---|
| 段 A（24h）n | 5398 | 5667 | +269（窗口后移） |
| 段 A W / E / C | 130 / 75 / 70 | 138 / 110 / 75 | W+8、C+5 正常波动；**E+35 几乎全是 22:01 的 35× `_init_driver`（P2）** |
| 段 A Traceback | 17 | 19 | +2（22:01:03、22:29:30 的 `check_seats` StaleElement） |
| #581 段（run30 B / run31 B′）n | 787（1h40m） | 1220（2h04m） | 同进程延长 +24.5min |
| #581 W / E / Traceback | 32 / 7 / 3 | 43 / 46 / 4 | **E+39 中 35 为 22:01 突发**；其余为已归类的单次事件 |
| #581 严格跨路径回声 | 0 | **0** | 保持；且新增“话题/标题更新 0 回声”正向样本 |
| #584 新构建 | — | n=145，W0/E0/TB0（1m42s） | 新部署，启动干净，**回归【未验证】** |
| chat 24h（records/pairs） | 254 / 63 | 244 / 65 | 量级一致（26.6% vs 24.8%） |
| P3 W（关键） | 0 | 0（仅 D） | 保持 |
| #576/#577 | 0 | 0 | 保持 |

> 除 P2 外部事件外，run31 与 run30 的分布同量级、无新增周期性签名。

### 8.3 明确“不修”清单与理由

| 编号/项 | 本轮处理 | 理由 |
|---|---|---|
| P1 座位面板/重扫死循环 | 不修（保持） | B′/B 全 0，旧签名均在 #580 前 |
| P2 Appium/设备链路丢失（含 35× 重试突发） | 不修（外部链路；记 N2/O15） | 根因为外部设备/adb/Tailscale 掉线；超时/重试属机制表现，非代码周期缺陷 |
| P3 在线人数不一致 | 不修（保持） | 仅 D 级，W=0 |
| run24 `room_name_in_dialog` / `play_mode_key drift` | 不修（保持） | 仅 D / 单次 W |
| #576 / #577 | 不修（保持） | 0 次 |
| O8/O11/O12/O13/O14 | 不修（观察） | 单次/重试对，事件驱动，自愈 |
| O15 重试无退避 | 不修（观察，记风险） | 有界、随退出终止；建议后续评估，不进本轮 |
| N2 两段停机 / 无守护 | 不修代码（运维风险） | 需 systemd/supervisor/外部探活，不属代码范围 |
| N3 / #583 | 不并入（另跟踪） | 机制未定论，非 `ready-for-agent`，需受控复现 |
| #584 回归 | 不修（观察） | 样本不足，进入下一轮 soak |

---

## 9. 未验证 / 遗留风险

| 项 | 分档 | 说明 |
|---|---|---|
| #584 的回归健康度 | 【未验证】 | 部署后仅约 1m42s 活跃样本（00:10:58–00:12:40），无 W/E/TB；需下一轮 soak + 控制台 `/skip` 及时性验收。 |
| N3 的重复机制 | 【未验证】 | 「补漏重派发」vs「屏幕同扫同文本」两种解释都能产生同秒两条；已在 #583 要求受控复现。 |
| P2 的触发根因（设备侧） | 【推断】 | 日志证明 Appium 端 Note9(Android10) 掉线；缺设备侧 adb/Tailscale 直接证据。 |
| 35× 重试的代码路径与退避策略 | 【未验证】 | 现象【已证实】（~2s×35），具体循环未逐行核对。 |
| P2 频率趋势 | 【未验证】 | 24h 内两次（16:35、22:01），间隔约 5.4h；是否持续加速需后续巡检观察。 |
| `!stop` 的发出者与意图、暂停是否自动恢复 | 【推断】/【未验证】 | 无自动恢复；本轮 22:29 的暂停由部署重启被动解除。 |
| 可用性（运维缺口） | 【已量化】 | 24h 内进程停机合计 ≈3h48m（15.8%），均由外部链路触发；无守护自动拉起。 |

---

## 10. 本轮关键答案（一句话）

- **远端状态**：#584 已部署并**运行中**（Appium 200/ready、adb 两台 `device`、日志推进、0 W/E/TB），未暂停；分析起点曾被人为 `!stop` 暂停（22:29:22），由部署重启被动解除；本轮未做任何恢复动作。
- **24h 周期性告警**：**没有新的周期性 WARNING/ERROR**；唯一密集重复是 22:01 外部 P2 设备掉线的 35× 重试突发（有界、随退出终止）；其余全部事件驱动。
- **issue**：#582 已由 #584 收口并关闭；**除 #582 外无新的 `ready-for-agent`**；唯一 open 为 #583（N3，待受控复现）。
- **修复链判定**：**不需要进入修复链**；#582 修复已完成部署，#584 回归待下一轮 soak 验证，P2/N2 记运维风险，N3 由 #583 跟踪。
