# run29 巡检报告（24h 日志复核，只读取证）

- Run id：`run_111b13b04f37`；主控 task：`task_0343919552b5`；dispatch：`ctx_4620b252a0de`。
- 时间基准：远端 `2026-12-13 20:06:40 CST`（`date +%Z` = `CST`，UTC+08:00）；健康快照 20:06:40 / 20:07:29 / 20:13:09。
- 日志取数窗口（**滚动最近 24 小时**，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-12 20:07:00 → 2026-12-13 20:07:00 CST`（实际首末记录 `12-12 20:10:15 → 12-13 20:00:35`）。
  - **段 B｜当前构建段**：`2026-12-13 19:57:47`（#581 部署新进程首行）`→ 20:00:35 CST`。**仅 2m48s，且 20:00:12 起被控制台 `!stop` 暂停**。
  - **段 B′｜上一构建段（补充判据）**：`2026-12-13 01:29:27 → 16:35:01 CST`，即 `d3e8feb`（run25 #580）构建的完整运行段（约 15h05m，TB=0）。因段 B 样本不足，**回归/复发判定改用段 B′ 作为主依据，并在每条结论中注明**。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未重启、未提交。
- 远端仓库 HEAD：`cf8fed78`（`fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)`，提交 `12-13 15:59:14`）；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；正则 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([A-Z])\] ?(.*)$`（日志中 `]` 后无空格）。分档沿用【已证实】/【推断】/【未验证】。
- 分析脚本（远端 `/tmp`，只读）：`/tmp/an29.py`（段 A/B 分布、签名、gaps、可用性事件）、`/tmp/stab29b.py`（段 B′ 精确统计）、`/tmp/chat29.py`（chat 重复与严格跨路径回声）。远端 logs 目录共 534 个 `UShareIPlay*.log`；按 `mtime >= 窗口起点-6h` 只读最近 9 个文件，其中 6 个在窗口内有记录。
- 说明：段 A 的统计曾因脚本只比较「日」而被 10 月同名日期文件污染，已修正为 `(月,日,时,分,秒)` 五元组后重跑；本报告数字均为修正后结果。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 段 A｜24h 全窗口 | n=5636，D=2116 / I=3305 / **W=109 / E=71** / C=35，`Traceback`=16。高位 W/E 集中在 12-13 00:10–00:34 的旧构建 P1 死循环（14 条 Traceback）与 12-12 23:06 的旧构建 adbExec 崩溃；另有一次 12-12 20:47 的座位 StaleElement Traceback。 |
| 段 B｜当前构建（#581，2m48s） | n=123，D=26 / I=92 / **W=1 / E=1** / C=3，`Traceback`=1。**样本不足且随即被 `!stop` 暂停，不能作为回归判据**。 |
| 段 B′｜上一构建（#580，15h05m） | n=3350，D=1260 / I=2048 / **W=18 / E=5** / C=19，`Traceback`=**0**。无时间驱动的周期性签名。 |
| P1（座位面板/重扫死循环） | **未回退**【已证实】：段 B′ `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan_and_collapse` 15 次全部 I 级、由专注人数变化触发。 |
| P2（Appium `adbExec` 超时崩溃） | **窗口内复发（外部链路）**【已证实事件】：12-12 23:06:59–23:07:41 旧构建 20s 超时 3 次后退出（停机 63min）；12-13 16:34:58/16:35:00 **已升到 60s 仍超时** 2 次后退出（停机 **3h19m**，至 19:54:07 人工恢复）。非周期性，触发源是 Tailscale 设备 adb 链路。 |
| P3（在线人数不一致 WARNING） | **保持**【已证实】：段 B′ 同签名 `[W]`=0、`[D]`=3。 |
| run24 两条周期性 WARNING | **保持**【已证实】：段 B′ `room_name_in_dialog` W=0（20 次均为 D）；`play_mode_key drift` W=1（16:00:21，非周期）。 |
| #576/#577 | **保持**【已证实】：段 B′ `Error getting song/singer text`=0、`Playing indicator invisible`=0。 |
| 段 B′ 可用性 | 无重启（`logger 设置完成` 仅 01:29:27 一次），`Application stopped` 在 16:35:01 一次（端到端由 adb 超时触发）。`gaps>300s` 除两段停机外最大 621s，其余为长曲目/低活跃间隔。 |
| 段 B 可用性 | `logger 设置完成` 19:57:47 一次；20:00:12 控制台 `!stop` → `paused: True`；20:00:35 后无记录。 |
| chat 重复 | 段 A：299 条 / 去重 226 / 重复对 73（24.4%），dt=0 10，严格跨路径回声 **5**（全部早于 #581 部署），`released: chat_backfill` 30；段 B：1 条，无重复对、无回声。 |
| **修复链判定** | **不需要修复**：无「反复 + 周期性」签名；P1/P3/run24/#576/#577 均保持；P2 复发由外部 adb 链路触发且非周期；#581 已部署但生产样本不足（【未验证】）。详见 §7。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）**= 真问题，即使只是 WARNING。孤立、事件驱动且每次自愈的告警 = 观察项，须给出理由与历史速率对照。
- 段 A 是滚动 24h，包含旧构建（run25 部署前）的历史：`21:12:38 → 01:26:17` 的旧构建 P1 死循环（00:10–00:34）与 23:06 的 adbExec 崩溃。**段 B/B′ 才是判断修复保持与新问题的依据**。
- 由于段 B（#581）只有 2m48s 且被暂停，本报告以 **段 B′（#580，15h05m，TB=0）** 作为「上一构建基线」，并单独列出 #581 的部署验证状态。
- 签名归一化：数字替换为 `N`；仅在 `W/E/C` 上聚合（D 级探针单独说明）。
- chat 重复对口径：**同一文本相邻两次出现**（k 次出现记 k−1 对），与 run26/run27/run28 一致；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2`、`t2 − R ≤ 90s` 且 `dt > 0`。

---

## 2. 段 A｜24h 全窗口

### 2.1 记录分布（合计 5636 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-12_21-10-21.log` | 565 | 246 | 307 | 10 | 2 | 0 | 1 | 20:10:15→21:10:21 |
| `UShareIPlay_2026-12-13_01-26-17.log` | 1502 | 575 | 778 | 79 | 63 | 7 | 14 | 21:12:38→01:26:17 |
| `UShareIPlay_2026-12-13_16-08-04.log` | 3216 | 1235 | 1941 | 18 | 3 | 19 | 0 | 01:29:27→16:08:04 |
| `UShareIPlay_2026-12-13_16-35-01.log` | 134 | 25 | 107 | 0 | 2 | 0 | 0 | 16:08:45→16:35:01 |
| `UShareIPlay_2026-12-13_19-57-06.log` | 96 | 9 | 80 | 1 | 0 | 6 | 0 | 19:54:07→19:57:06 |
| `UShareIPlay.log`（当前） | 123 | 26 | 92 | 1 | 1 | 3 | 1 | 19:57:47→20:00:35 |
| **合计** | **5636** | **2116** | **3305** | **109** | **71** | **35** | **16** | — |

- `Traceback` 16 条：14 条在 `00:11:45–00:33:57`（旧构建 P1 `expand_rescan_and_collapse` 栈），1 条在 `12-12 20:47:11`（`accompany_user` 座位 StaleElement），1 条在 `12-13 20:00:31`（当前构建的同类 StaleElement）。
- 与 run28 段 A（n=6843、W147/E66/TB15）量级一致；窗口整体后移约 5 小时。

### 2.2 段 A 的可用性事件

```text
12-12 21:12:38 logger 设置完成 SoulHandler / QQMusicHandler   （启动）
12-12 23:07:42 Application stopped                            （退出）
12-13 00:10:28 logger 设置完成                                 （启动）
12-13 01:29:27 logger 设置完成                                 （启动，#580 部署）
12-13 16:08:45 logger 设置完成                                 （启动，同 #580 代码）
12-13 16:35:01 Application stopped                            （退出，adb 60s 超时后）
12-13 19:54:07 logger 设置完成                                 （启动，人工）
12-13 19:56:32 paused: True / 19:56:35 paused: False           （控制台 !stop 往返）
12-13 19:57:06 Application stopped                            （人工 Ctrl+C）
12-13 19:57:47 logger 设置完成                                 （启动，#581 部署）
12-13 20:00:12 控制台 !stop → paused: True                     （暂停至今）
```

- `logger 设置完成` 共 6 次启动；`Application stopped` 3 次。
- 两段停机空档：`23:07:42 → 00:10:28` = **3766s（63min）**；`16:35:01 → 19:54:07` = **11946s（3h19m）**。两段都在 24h 窗口内，详见 §4.2。

### 2.3 段 A 的 W/E/C 签名（count≥2，归一化）

| 签名 | 级别 | 次数 | 首末时间 | 归属 |
|---|---|---:|---|---|
| `wait_for_any_element: ['party_setting_title','party_setting_button'] 超时` | E | 28 | 00:11:55–00:34:20 | **旧构建 P1 死循环** |
| `react_to_page: No events triggered, pressed back` | W | 19 | 12-12 20:38:49–12-13 19:54:15 | 旧构建 P1 下游（末尾 1 次在 19:54 测试启动） |
| `_toggle: 未找到座位面板按钮，无法切到 '收起'` | W | 18 | 12-12 20:47:11–12-13 20:00:31 | 旧构建 P1 下游 + 当前构建 1 次（见 §3） |
| `avatar_card: Seat N: tapping the avatar did not open a seat card` | E | 14 | 00:11:44–00:33:57 | **旧构建 P1 根因** |
| `expand_rescan_and_collapse: Error … Traceback` | E | 14 | 00:11:45–00:33:57 | **旧构建 P1（含 Traceback）** |
| `wait_for_element_clickable: party_setting_button … not found` | W | 14 | 00:12:12–00:34:25 | 旧构建 P1 下游 |
| `ensure_synced_on_return: Room profile not grounded` | W | 14 | 00:12:14–00:34:28 | 旧构建 P1 下游 |
| `drawer_session: … 打不开在线用户抽屉` | W | 14 | 00:12:15–00:34:29 | 旧构建 P1 下游 |
| `wait_for_element_clickable: close_button_1 … not found(1.5s)` | W | 11 | 01:10:19–16:02:26 | 既有弹窗兜底（事件驱动） |
| `_init_driver: 初始化 Appium Remote Driver 失败` | E | 5 | 12-12 23:06:59 / 23:07:21 / 23:07:41（20s）；12-13 16:34:58 / 16:35:00（**60s**） | **P2 复发（外部 adb 链路）** |
| `wait_for_element_clickable: input_box_entry … not found(10s)` | W | 3 | 20:38:42、01:49:16、16:01:57 | UI 瞬态 |
| `send_message: cannot find input box entry` | E | 3 | 同上 | 同一瞬态 |
| `_do_refresh_online_users: Online users count mismatch` | W | 3 | 20:46:35–22:52:19 | 旧构建 P3（已降 D） |
| `handle: Failed to find greet button` | W | 3 | 20:49:29–09:05:49 | 低频预期路径 |
| `_handle_occupied_seat: Souler … is already in seat N` | E | 3 | 22:53:52–11:37:27 | 保护性判定 |
| `_handle_occupied_seat: No occupant for seat N` | W | 3 | 08:41:57–09:07:48 | 座位检查时序（事件驱动） |
| `accompany_user: Error accompanying user: Traceback` | E | 2 | 12-12 20:47:11、12-13 **20:00:31** | 座位面板 StaleElement（预存，见 §3.2） |
| `expand_and_find_desks: 座位面板按钮不在页面上…` | E | 2 | 22:54:43、01:10:34 | 旧构建 P1 下游 |
| `wait_for_element: room_name_in_dialog … not found` | W | 2 | 20:39:10–20:45:57 | run24 遗留（旧构建） |

> 说明：上表为 count≥2 的签名；**所有旧构建 P1 的高位 W/E 时间戳均早于 12-13 01:29 的 #580 部署**。另有 W/E 单例见 §4.3。

### 2.4 段 A 的 gaps>300s（27 个）

最大三个与停机/长曲目相关：

| 区间 | 间隔 | 归因 |
|---|---:|---|
| 16:35:01 → 19:54:07 | **11946s** | adb 60s 超时后进程退出，人工恢复前停机 |
| 23:07:42 → 00:10:28 | **3766s** | adb 20s 超时后进程退出，人工恢复前停机 |
| 16:24:37 → 16:34:58 | 621s | 停机前的低活跃静默 |

其余 303–585s 集中在清晨/上午低活跃时段与长曲目播放间隔（如 `06:21:08 → 06:30:53` 585s、`12:50:45 → 12:58:50` 485s），与 run27/run28 同口径，非停摆。

---

## 3. 段 B｜当前构建（#581，2m48s）

窗口 `12-13 19:57:47 → 20:00:35`。

```text
n=123 D=26 I=92 W=1 E=1 C=3 Traceback=1
range=12-13 19:57:47 -> 12-13 20:00:35
B 19:58:34 [C]_console_input:173 - /skip
B 20:00:12 [C]_console_input:173 - !stop
B 20:00:12 [C]toggle_paused:285 - paused: True
B 20:00:31 [E]accompany_user:1681 - Error accompanying user: Traceback (most recent call last):
B 20:00:31 [W]_toggle:289 - 未找到座位面板按钮，无法切到 '收起' 状态
```

### 3.1 可用性

- `logger 设置完成` 仅 19:57:47（一次启动）；`Application stopped` 0 次；`uncaughtException` 0 次。
- `20:00:12` 控制台 `!stop` → `paused: True`；`20:00:35` 主循环记录 `runtime is paused by !stop` 后停止写日志。
- **本段只有 2m48s 的活跃运行**，不足以判断 #581 是否引入回归；`#581` 的 5 条 chat 回声修复在生产环境**尚无样本**（见 §5）。

### 3.2 唯一 E/Traceback 的根因与定性（【已证实】现象，【推断】触发链）

时间线（`UShareIPlay.log`）：

```text
19:59:43 [I] acquire:95 - [ui_lock] acquired: command:seat
19:59:47 [I] expand:349 - Expanded seat panel
20:00:12 [C] _console_input:173 - !stop
20:00:12 [C] toggle_paused:285 - paused: True
20:00:30 [D] snapshot_desks:166 - 座位桌位节点已被界面重绘顶掉，就地重找后重读
20:00:31 [E] accompany_user:1681 - Error accompanying user: Traceback (most recent call last):
    … use_cases.py:1602 accompany_user → use_cases.py:898 expand_and_find_desks
    → seat_panel_driver.py:432 expand_and_find_desk_snapshots → :162 snapshot_desks
    → :186 _snapshot_desks → seat_panel_reader.py:202 _desk_bounds
    → selenium webelement.py:285 location
    StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore
20:00:31 [D] is_expanded:270 - 座位面板按钮不在页面上，沿用缓存状态
20:00:31 [W] _toggle:289 - 未找到座位面板按钮，无法切到 '收起' 状态
20:00:31 [I] send_screen_message:60 - Silent command suppressed screen message: Failed to apply for seat, because … StaleElementReferenceException
```

- **触发链【推断】**：`command:seat` 在 19:59:43 取得 UI 锁并展开面板；43s 后（19:59:47→20:00:30）操作员在 20:00:12 执行 `!stop`，期间 Soul UI 重绘，`snapshot_desks` 的「就地重找」之后再次读取 `desk.location` 时命中 stale；随后面板按钮不在页面上，`_toggle` 只能沿用缓存状态，座位命令以失败信息收尾。
- **定性**：单次、事件驱动（操作员暂停 + UI 重绘），**不是周期性**；同一签名在 12-12 20:47:11（旧构建）已出现过一次。`#581` 只改 `message_manager.py`（`git show cf8fed78 --stat` 仅该文件 + 测试 + docs），**与座位代码无关，不是 #581 回归**。
- **是否要求修复**：否。该路径每次遇到 UI 重绘会失败一次并由外层释放锁；没有反复循环，也没有用户可见的重复发言。见 O8。

---

## 4. 段 B′｜上一构建（#580，15h05m，补充判据）

窗口 `12-13 01:29:27 → 16:35:01`，跨 `16-08-04`（01:29→16:08）与 `16-35-01`（16:08:45→16:35:01）两个文件。

```text
n=3350 D=1260 I=2048 W=18 E=5 C=19 Traceback=0
range=12-13 01:29:27 -> 12-13 16:35:01
```

### 4.1 段 B′ 全部 W/E 明细（23 条）

| 时间 | 级别 | 原文（首行） | 定性 |
|---|---|---|---|
| 01:39:25 | W | `verify_focus_consistency: Rescan is not self-consistent: 5 seats occupied but focus count is 4 …` | 专注人数 4→5 变化瞬间快照领先；10s 重扫自愈，与 run26/27/28 同一事件 |
| 01:49:16 | W | `wait_for_element_clickable: input_box_entry … not found within 10 seconds` | UI 瞬态，单次 |
| 01:49:16 | E | `send_message: cannot find input box entry, might be in loading` | 同一瞬态，后续发送成功 |
| 01:49:26 | W | `close_button_1 … not found within 1.5 seconds` | 弹窗兜底，`close_button` 随后成功 |
| 08:41:57 | W | `_handle_occupied_seat: No occupant for seat 10` | 进房座位检查时序；08:42:14 `accompany_user` 找到该用户 |
| 08:42:33 | W | `close_button_1 … not found(1.5s)` | 送礼弹窗兜底，08:42:36 成功 |
| 08:42:47 | W | `close_button_1 … not found(1.5s)` | 房管确认框兜底，08:42:50 成功 |
| 09:05:49 | W | `_handle_occupied_seat: No occupant for seat 10` | 返房座位检查时序，自愈 |
| 09:05:49 | W | `handle: Failed to find greet button` | 低频预期路径，单次 |
| 09:06:05 | W | `close_button_1 … not found(1.5s)` | 房管确认框兜底，09:06:08 成功 |
| 09:07:48 | W | `_handle_occupied_seat: No occupant for seat 10` | 座位命令后检查时序，09:08:05 找到，自愈 |
| 09:08:26 | W | `close_button_1 … not found(1.5s)` | 送礼弹窗兜底，09:08:28 成功 |
| 09:08:38 | W | `close_button_1 … not found(1.5s)` | 房管确认框兜底，09:08:40 成功 |
| 11:37:27 | E | `_handle_occupied_seat: Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` | 已在座位的保护性判定，随后 `press_back`、释放锁、继续 `command:recommend` |
| 11:37:40 | W | `close_button_1 … not found(1.5s)` | 送礼弹窗兜底，11:37:43 成功 |
| 11:37:52 | W | `close_button_1 … not found(1.5s)` | 房管确认框兜底，11:37:54 成功 |
| 16:00:21 | W | `get_playlist_info: play_mode_key drift detected in playlist UI: recorded=random, detected=list` | 播放模式 UI 漂移，单次；run24 #579 已把初始化降为 INFO |
| 16:01:57 | W | `wait_for_element_clickable: input_box_entry … not found(10s)` | UI 瞬态 |
| 16:01:57 | E | `send_message: cannot find input box entry` | 同一瞬态 |
| 16:02:13 | W | `close_button_1 … not found(1.5s)` | 弹窗兜底 |
| 16:02:26 | W | `close_button_1 … not found(1.5s)` | 弹窗兜底 |
| 16:34:58 | E | `_init_driver: 初始化 Appium Remote Driver 失败`（60s adbExec 超时） | **P2 复发（外部链路）** |
| 16:35:00 | E | `_init_driver: 初始化 Appium Remote Driver 失败`（Connection aborted） | 随后 16:35:01 `Application stopped` |

### 4.2 16:35 停机与 3h19m 空档（【已证实】事件，【推断】原因）

```text
16:34:58 [E]_init_driver:428  Error getting device platform version … adb -s goldens-galaxy-note9…:5555 shell getprop ro.build.version.release' timed out after 60000ms
16:35:00 [E]_init_driver:428  Connection aborted / RemoteDisconnected
16:35:01 [I]stop:94  Timer manager stopped
16:35:01 [I]stop:401 Application stopped
（16:35:01 → 19:54:07 无任何日志）
19:54:07 [D]__init__:24  AppHandler logger 设置完成: SoulHandler
```

- **已证实**：60s 的 `adbExecTimeout` 仍然被 Tailscale 设备上的 `adb shell getprop` 超过；两次 `_init_driver` E 后应用退出，停机 11946s，直到 19:54:07 人工启动。
- **推断**：退出走的是 `stop()` 的正常收尾路径（无 uncaught traceback），无法从日志区分「代码自动退出」与「人工 Ctrl+C」。无论是哪种，**根因都是远端 adb/Tailscale 链路停顿**，不是业务逻辑周期性缺陷。
- 同一签名在 `12-12 23:06:59–23:07:41`（旧构建，20s 超时）已出现 3 次，并造成 63min 停机；两次事件相隔约 17.5h，**不满足「周期性」判据**。

### 4.3 段 B′ 重点签名逐项计数

| 签名 | 段 A（24h） | 段 B′（15h05m） | 段 B（#581，2m48s） | 判定 |
|---|---:|---:|---:|---|
| `座位面板按钮不在页面`（P1 清障） | 28 | **0** | 0 | 未回退 |
| `avatar_card`（P1 根因） | 14 | **0** | 0 | 未回退 |
| `_toggle 未找到座位面板按钮` | 18 | **0** | 1 | 段 B 的 1 次为操作员暂停时 UI 重绘，事件驱动（O8） |
| `ensure_synced_on_return` | 14 | **0** | 0 | 未回退 |
| `react_to_page No events` | 19 | **0** | 0 | 未回退 |
| `expand_rescan_and_collapse` | 14 E / 28 I | 15（**I15/E0**） | 0 | 未回退 |
| `timed out after 20000ms`（P2） | 2 | 0 | 0 | 20s 崩溃未复发（已改 60s） |
| `_init_driver 失败`（P2） | 5 | **2（60s）** | 0 | **60s 仍会超时**，见 §4.2 |
| `uncaughtException` / `Service unavailable` | 0 | 0 | 0 | — |
| `Online users count mismatch`（P3） | W3（旧构建） | 3（**D3/W0**） | 0 | 保持 |
| `room_name_in_dialog`（run24） | W2（旧构建） | 20（**D20/W0**） | 0 | 保持 |
| `play_mode_key drift`（run24） | 1 W | **1 W**（16:00:21） | 0 | 单次，非周期（O7） |
| `Error getting song/singer text`（#576） | 0 | **0** | 0 | 保持 |
| `Playing indicator invisible`（#577） | 0 | **0** | 0 | 保持 |
| `close_button_1 not found` | 11 | **10** | 0 | 事件驱动兜底（O1） |
| `_handle_occupied_seat - No occupant` | 3 | **3** | 0 | 事件驱动（O2） |
| `_handle_occupied_seat - already in seat` | 3 | **1** | 0 | 保护性判定（O3） |
| `verify_focus` | 1 | **1** | 0 | 单次自愈（O4） |
| `input_box_entry not found`（W） | 3 | **2** | 0 | 单次瞬态（O5） |
| `send_message cannot find input box`（E） | 3 | **2** | 0 | 单次瞬态（O5） |
| `Failed to find greet button` | 3 | **1** | 0 | 低频预期（O6） |
| `Traceback` | 16 | **0** | 1 | 段 B 的 1 条为 O8 |
| `StaleElementReferenceException` | 3 | **0** | 1 | 同上 |

### 4.4 段 B′ 的 gaps>300s

除 16:35 停机外，段 B′ 的最大空档为 621s（16:24:37→16:34:58，停机前低活跃），其余 303–455s 为清晨/上午低活跃时段与长曲目间隔；`06:21:08 → 06:30:53` 585s、`12:50:45 → 12:58:50` 485s 等与 run27/run28 同一事实，非停摆。

---

## 5. chat 日志复核

数据来源：`chat.log` 及其轮转文件（按 mtime 过滤到窗口内，记录按时间戳裁剪）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`。

### 5.1 段 A｜24h

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 299 / 226 / **73** |
| 重复率 | **24.4%**（73 / 299） |
| 间隔分布（重复对） | dt=0 **10**；0<dt≤60 4；60<dt≤300 10；300<dt≤600 5；>600 44 |
| 严格跨路径回声 | **5** |
| `released: chat_backfill` | 30 |

**严格跨路径回声 5 条（全部在 #581 部署之前）**：

| t1 | t2 | release | t2−release | dt | 文本 |
|---|---|---|---:|---:|---|
| 11:01:28 | 11:03:22 | 11:03:20 | 2s | 114s | `souler[Joyer]说：Updating topic to Western Music` |
| 11:01:37 | 11:03:22 | 11:03:20 | 2s | 105s | `兴趣主题已更换为「Western Music」` |
| 12:10:36 | 12:14:58 | 12:14:56 | 2s | 262s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 12:14:58 | 12:18:48 | 12:18:47 | 1s | 230s | `souler[Joyer]说：标题已更新为: 冥想瑜伽` |
| 15:03:25 | 15:23:20 | 匹配到 release | 2s | 1195s | `souler[Joyer]说：标题已更新为: 红心雷达` |

- 前 4 条与 run28 的 N1 完全同型（自身消息/系统通知在补漏 release 后再次落盘）；第 5 条是同一预存行为在 15:03 的又一次实例（run28 窗口截止 15:05，第二次落盘 15:23 已滑出，故 run28 未计入）。
- 这 5 条**全部发生在 `d3e8feb`（#580）构建**；`cf8fed78`（#581）的 `_is_own_or_system_echo` 正是针对它们，部署后段 B 只有 1 条 chat 记录（`12-13 19:58:24 souler[𝐎𝐫𝐞𝐨.！🍪]说：有啦`），**尚无重复样本，修复效果【未验证】**。

**高频重复（真实业务，非回声）**：

```text
x13 进来好久了，邀请我上麦吧           12-12 20:49:17 .. 12-13 16:03:39
x7  𝐎𝐫𝐞𝐨.！🍪坐着火箭来啦             12-12 20:49:17 .. 12-13 11:36:49
x6  𝐎𝐫𝐞𝐨.！🍪成为了管理员             12-12 22:55:22 .. 12-13 12:17:39
x4  souler[Joyer]说：Welcome 𝐎𝐫𝐞𝐨.！🍪! 12-12 22:55:01 .. 12-13 11:39:24
x4  游乐场中奖公告（南宫春水）           12-13 01:27:05 .. 01:30:28
x4  souler[Joyer]说：糖糖，欢迎回家       12-13 08:44:05 .. 16:04:03
```

### 5.2 段 B｜当前构建

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 1 / 1 / **0** |
| 严格跨路径回声 | **0** |

唯一记录 `12-13 19:58:24 [I] souler[𝐎𝐫𝐞𝐨.！🍪]说：有啦` 是正常入站消息。样本不足。

---

## 6. 问题分级清单

### P1【已修复，保持】座位面板/重扫失败死循环
- 段 B′ `座位面板按钮不在页面`=0、`avatar_card`=0、`_toggle 未找到`=0、`ensure_synced_on_return`=0、`react_to_page No events`=0、`Traceback`=0；`expand_rescan_and_collapse` 15 次全部 I 级、由专注人数变化触发。**【已证实】未回退。**
- 段 A 的 28 条 `wait_for_any_element` E、14 条 `avatar_card` E、14 条 `expand_rescan` E（含 Traceback）全部落在 12-13 01:29 的 #580 部署之前。

### P2【已修复，但窗口内复发；外部链路】Appium `adbExec` 超时导致退出
- 60s 能力已在运行代码（`container.py:150/386`），但 12-13 16:34:58 的 `adb shell getprop` 仍超过 60s，两次 `_init_driver` E 后应用退出，停机 3h19m（至 19:54:07 人工恢复）。**【已证实】事件；触发源为 Tailscale/adb 链路【推断】。**
- 12-12 23:06 同签名（20s）已发生 3 次并停机 63min；两次事件相隔约 17.5h，**非周期性**。
- 无 systemd/supervisor 守护，退出后不会自动拉起；这是可用性风险，不是周期性代码缺陷（N2）。

### P3【已修复，保持】`_do_refresh_online_users - Online users count mismatch`
- 段 B′ `[W]`=0、`[D]`=3。**【已证实】符合预期。**

### N1【已修复，生产待验证】#581 自身消息/系统通知重复落盘
- 段 A 仍有 5 条严格跨路径回声，全部早于 #581 部署（19:57:47）；部署后段 B 仅 1 条 chat 记录，无重复样本。**【未验证】**修复是否在生产成立。
- 代码已确认：远端 `message_manager.py:354/505` 含 `_is_own_or_system_echo`。

### N2【残余风险，不修代码】24h 内两段停机（63min + 3h19m）
- 均由 Tailscale 设备 adb 链路停顿触发 `_init_driver` 失败后退出；无守护自动拉起。属于外部偶发 + 运维缺口，按巡检规则「外部偶发 → 不修复，只记风险」处理。

### O1【观察，非问题】`close_button_1` 兜底 WARNING ×10（段 B′）
- 10/10 均由 `close_button` 成功收起，事件驱动；速率 10/15h≈0.67/h，与 run27（0.70/h）、run28（0.59/h）同量级。**自愈/可接受。**

### O2【观察，非问题】`_handle_occupied_seat - No occupant for seat 10` ×3（段 B′）
- 均发生在 Oreo 进/返房后的座位检查，随后 `accompany_user` 或后续路径成功；速率 3/15h=0.20/h，低于 run27/run28。**事件驱动、自愈。**

### O3【观察，非问题】`already in seat 10` ×1（11:37:27，段 B′）
- 保护性判定，随后 `press_back`、释放锁、继续 recommend。**事件驱动、无功能失败。**

### O4【观察，非问题】`verify_focus_consistency` 单次 W（01:39:25，段 B′）
- 专注人数 4→5 变化瞬间快照领先，10s 重扫自愈；与 run26/27/28 同一事件。

### O5【观察，非问题】`input_box_entry` W + `send_message` E 成对瞬态（01:49:16、16:01:57，段 B′）
- 各两次，后续发送成功；**自愈/可接受。**

### O6【观察，非问题】`Failed to find greet button` 单次 W（09:05:49，段 B′）
- 低频预期路径，单次。

### O7【观察，非问题】`play_mode_key drift` W ×1（16:00:21，段 B′）
- 单次，事件驱动（播放列表 UI 漂移），不是 run24 那种重复周期告警；run24 #579 的修复仍有效（初始化走 INFO）。

### O8【观察，非问题】当前构建 `accompany_user` StaleElement E/TB ×1（20:00:31）
- 触发链见 §3.2：`command:seat` 执行中操作员 `!stop` + UI 重绘 → `_desk_bounds` 读 `location` 命中 stale；随后 `_toggle` 兜底失败。
- 单次、事件驱动、预存签名（12-12 20:47:11 已出现），非 #581 回归；命令失败但不重复循环。**不修复。**

### O9【信息】chat `dt=0` 10 对
- 中奖公告同批落盘、同一入站短句同秒多条等；严格回声 0 路径无关。**不构成问题。**

### O10【观察，规则备注】`seat_panel_reader.py:202` 的 `getattr(desk, "location", None)`
- 属 AGENTS.md「禁止动态属性反射」的字面形态；该处 `desk` 可在 `ElementWrapper` / raw `WebElement` / 测试替身间多态，可归入规则允许的「明确的动态多态或测试 mock 场景」。本轮未改，仅记录。**不计为本轮问题。**

---

## 7. 协调者判定（run29 编排协调者，2026-12-13）

### 7.1 最终结论

**不需要修复。** 服务侧 24h 内没有出现「反复 + 周期性」的新签名；上一构建段（#580，15h05m）P1/P3/run24/#576/#577 全部保持、Traceback=0；唯一的 P2 复发（adb 60s 超时→退出，停机 3h19m）由外部 Tailscale/adb 链路触发且非周期，按规则只记残余风险；#581 已部署但生产样本只有 2m48s，属【未验证】，不能据此判定回归或新问题。

### 7.2 问题编号表

| 编号 | 问题 | 反复证据（次数 / 时间戳） | 本轮处理要求 |
|---|---|---|---|
| P1 | 座位面板/重扫失败死循环 | 段 B′ 0 次（15h05m）；段 A 的高位 P1 签名（`wait_for_any_element` 28、`avatar_card` 14、`expand_rescan` 14 E）全部在 01:29 之前 | **不修复**（保持；已由 #580 修复） |
| P2 | `_init_driver` adbExec 超时退出 | 12-12 23:06:59 / 23:07:21 / 23:07:41（20s，3 次）；12-13 16:34:58 / 16:35:00（60s，2 次）；两次事件相隔约 17.5h | **不修复**（外部 adb/Tailscale 链路；代码侧 60s 已生效，继续加大超时无依据） |
| P3 | 在线人数不一致 WARNING | 段 B′ W=0、D=3；段 A 仅旧构建 3 次 W | **不修复**（保持） |
| N1 | chat 自身消息/系统通知重复落盘（#581） | 段 A 严格回声 5 次（11:01/11:03、12:10/12:14、12:14/12:18、15:03/15:23），全部在 #581 部署前；段 B 0 次 | **不修复**（已由 #581 代码修复；生产效果待后续巡检验证） |
| N2 | 24h 两段停机 63min + 3h19m | `23:07:42→00:10:28`、`16:35:01→19:54:07` | **不修复**（外部偶发 + 无守护；运维风险，非本轮代码范围） |
| O1 | `close_button_1` 兜底 W | 段 B′ 10 次（01:49/08:42/09:06/09:08/11:37/16:02），事件驱动 | **不修复**（自愈，速率低于/等于历史） |
| O2 | seat 10 `No occupant` | 段 B′ 3 次（08:41:57、09:05:49、09:07:48） | **不修复**（事件驱动、自愈） |
| O3 | `already in seat 10` | 段 B′ 1 次（11:37:27） | **不修复**（保护性判定） |
| O4 | `verify_focus_consistency` | 段 B′ 1 次（01:39:25） | **不修复**（10s 重扫自愈） |
| O5 | `input_box_entry`/`send_message` 瞬态 | 段 B′ 各 2 次（01:49:16、16:01:57） | **不修复**（后续发送成功） |
| O6 | `Failed to find greet button` | 段 B′ 1 次（09:05:49） | **不修复**（低频预期） |
| O7 | `play_mode_key drift` | 段 B′ 1 次（16:00:21） | **不修复**（非周期、单次） |
| O8 | 当前构建 StaleElement Traceback | 段 B 1 次（20:00:31，操作员 `!stop` + UI 重绘） | **不修复**（事件驱动、预存） |
| O9 | chat dt=0 | 段 A 10 对 | **不修复**（真实业务/同批落盘） |
| O10 | `_desk_bounds` 的 `getattr` | 静态代码 1 处（`seat_panel_reader.py:202`） | **不修复**（多态/测试替身场景，规则允许的例外；仅记录） |

### 7.3 判定理由（引用前文证据）

1. **P1 未回退**：段 B′（§4.1）15h05m 内 `座位面板按钮不在页面`/`avatar_card`/`_toggle`/`ensure_synced_on_return`/`react_to_page No events` 均为 0，`Traceback`=0；15 次 `expand_rescan_and_collapse` 全为 I 级。段 A 的高位 E 全部集中在 00:11–00:34（§2.3），即 #580 部署前。
2. **P2 复发但不满足周期性**：§4.2 给出 16:34:58/16:35:00 两次 60s 超时与 11946s 停机；§2.2 给出 23:06 的 20s 超时与 3766s 停机。两次事件相隔约 17.5h，既非固定间隔轮询，也非每次自愈（都需要人工恢复）；触发点都是 Tailscale 设备 `adb shell getprop`。按判定原则属于「外部偶发（adb/网络）→ 不修复，只记风险」，同时作为 N2 的可用性风险上报。
3. **P3/run24/#576/#577 保持**：§4.3 中 `Online users count mismatch` W=0/D=3、`room_name_in_dialog` W=0/D=20、`play_mode_key drift` 仅 16:00:21 单次、#576/#577 均为 0。
4. **#581 不能判定**：§3.1 显示当前构建只有 2m48s 活跃记录，且 §3.2 的唯一 E 来自操作员 `!stop` 引发的 UI 重绘；`git show cf8fed78 --stat` 只改 `message_manager.py`、测试与 docs，与座位路径无关。§5.1 的 5 条 chat 回声全部早于 19:57:47，部署后无样本。故 N1 = 【未验证】，不是回归。
5. **没有周期性 WARNING**：段 B′ 18 条 W 全部为事件驱动且可逐条对上业务事件（§4.1），没有任何固定间隔重复；`close_button_1` 10 次是 10 次弹窗，`No occupant` 3 次是 3 次进/返房，`verify_focus` 1 次，`play_mode_key drift` 1 次。按「反复 + 周期性」判据不成立。
6. **可用性风险独立于代码问题**：§4.2 的 3h19m 空档说明退出后无人拉起；这需要运维层面的守护（systemd/supervisor/外部探活），不属于本轮「修代码」范围，且会与远端历史遗留 ` M appium.sh` 的运维方式耦合，故只记 N2，不擅自改远端。

### 7.4 是否进入修复链

**不进入修复链。** 本轮不启动 `run29 修复 → PR → 验收 → 部署` 子树，直接进入 `run29 收尾`。`#581` 的修复效果与 P2 的外部复发留待后续巡检继续观察；N2 的守护缺口作为运维风险移交上层协调者。
