# run25 巡检报告（只读取证）

- 时间基准：远端 `2026-12-13 00:24:54 CST`（`date +%Z` = `CST`，UTC+08:00；本机时钟与远端一致）。
- 日志窗口：`2026-12-12 00:00:00 → 2026-12-13 00:00:00 CST`（按记录时间戳裁剪；`chat.log` 为活跃文件，另给快照时刻）。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端仓库文件、未重启 SharePlay、未提交。
- 远端仓库 HEAD：`d96a8b7f (HEAD -> main, origin/main, origin/HEAD) fix(run24): 消除补漏/实时跨路径回声与两条周期性 WARNING (#579)`；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。
- 分档口径沿用 `docs/patrol/run24-patrol-report.md`：【已证实】/【推断】/【未验证】；统计口径沿用：一条记录 = 以 `MM-DD HH:MM:SS [L] ` 起算，续行并入上一条；重复 = 多行合并后的消息体出现 >1 次。**注意**：服务日志级别标签实际写作 `[D]__init__`（`]` 后无空格），聊天日志写作 `[I] `（`]` 后有空格），两者均已正确解析。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 服务健康 | **Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 21:11:39 存活、主循环持续输出**（00:24:54 快照） |
| 本窗口最大问题（P1） | **当前构建自 00:11 起陷入约 90 秒一轮的座位面板/重扫失败死循环**；00:33:27 复核已 13 轮且仍在继续，当前构建 W=45 / E=37 / Traceback 多次 |
| 可用性事件（P2） | **Appium 于 23:06–23:07 因 `adbExec` 20s 超时 `uncaughtException` 崩溃**，23:07→00:10 服务不可用约 1 小时；本巡检未重启（此前 health 任务已于 00:06:34 重启） |
| run24 两项周期性 WARNING | `room_name_in_dialog`（W 13 次 / 当前构建 0）、`play_mode_key drift`（8 次 / 当前构建 0）——**#579 修复在新构建保持** |
| chat 重复 | 24h 557 条 / 去重 421 / 重复 136（24.4%）；跨路径回声（严格 straddle）42 对；同秒 dt=0 53 对（51 对落在补漏 release 同秒）；>600s 远距 25 对 |
| 结论 | **有 1 个当前正在发生的真实缺陷（P1）+ 1 个可用性缺陷（P2），必须走修复链**；其余为周期性自愈/回退型告警或已修复观察项 |

---

## 1. 服务健康

**结论：【已证实】服务当前健康，且不是 adb 建链失败。Appium 曾在 23:06 崩溃，由本轮之前的 health 任务于 00:06:34 重启（本巡检未再动任何进程）。**

| 项 | 状态 | 证据（`2026-12-13 00:24:54 CST` 快照） |
|---|---|---|
| Appium | 健康 | `curl http://127.0.0.1:4723/status` → HTTP **200**，`{"value":{"ready":true,...}}`，build `2.13.1`；进程 `1258755/1258763` 起于 `00:06:34/35` |
| adb | online | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 offline/unauthorized |
| SharePlay | 在跑 | `1225048` `bash ./run.sh`、`1225074` `uv run ushareiplay`、`1225077` `python …/bin/ushareiplay`，均起于 `12-12 21:11:39`（#579 部署） |
| 主循环 | 存活 | `UShareIPlay.log` 持续输出到 `00:24:39`（`Expanded seat panel` / `focus_count=5, known_seated=0` 死循环仍在推进） |
| 远端时钟 | 一致 | `2026-12-13 00:24:54 CST`，`+0800` |

原始关键输出：

```text
=== TS 2026-12-13 00:24:54 CST ===
curl_code=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
emulator-5554          device ...
goldens-galaxy-note9.tail70818.ts.net:5555 device ...
1225048 Sat Dec 12 21:11:39 2026 bash ./run.sh
1225074 Sat Dec 12 21:11:39 2026 uv run ushareiplay
1225077 Sat Dec 12 21:11:39 2026 .../.venv/bin/python3 .../bin/ushareiplay
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
git: d96a8b7f ... ; status:  M appium.sh
```

> 停机事实见 `docs/patrol/run25-health-report.md`：`23:06–23:07` Appium 侧对 Tailscale 设备 `adbExec` 连续 20s 超时 → `uncaughtException` → node 退出；SharePlay 进入 `Service unavailable` 退避，`00:10:28` 自动重连。**本巡检未重启、未修复。**

---

## 2. 日志记录分布

### 2.1 服务日志（24h 裁剪，合计 7304 条）

| 文件 | 记录 | D | I | W | E | C | 时段 |
|---|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-12_00-53-11.log` | 243 | 98 | 137 | 4 | 2 | 2 | 00:00:02→00:53:11 |
| `UShareIPlay_2026-12-12_01-50-50.log` | 351 | 106 | 236 | 5 | 0 | 4 | 00:55:04→01:50:50 |
| `UShareIPlay_2026-12-12_02-09-02.log` | 236 | 66 | 167 | 3 | 0 | 0 | 01:51:45→02:09:02 |
| `UShareIPlay_2026-12-12_11-07-43.log` | 1528 | 566 | 936 | 20 | 1 | 5 | 02:11:03→11:07:43 |
| `UShareIPlay_2026-12-12_11-35-00.log` | 487 | 200 | 284 | 2 | 0 | 1 | 11:09:08→11:35:00 |
| `UShareIPlay_2026-12-12_15-52-46.log` | 1400 | 621 | 757 | 6 | 0 | 16 | 11:36:48→15:52:46 |
| `UShareIPlay_2026-12-12_18-14-32.log` | 1237 | 516 | 678 | 33 | 0 | 10 | 15:55:55→18:14:32 |
| `UShareIPlay_2026-12-12_21-10-21.log` | 1170 | 480 | 669 | 12 | 2 | 7 | 18:17:05→21:10:21 |
| **`UShareIPlay.log`（#579，裁剪至 24:00）** | **652** | **253** | **384** | **4** | **5** | **6** | **21:12:38→23:07:42** |
| 合计 | 7304 | 2906 | 4248 | 89 | 10 | 51 | — |

- `[C]` 绝大多数是正常用户进出 / `User returned`（`update_online_users`），不是故障告警。
- 24h 内 `Traceback` 完整记录 **1** 条（`20:47:11 accompany_user`，见 §3）。
- **停机空窗（必须注明）**：`UShareIPlay.log` 停机前最后一条为 `12-12 23:07:42 [C]stop:401 - Application stopped`，下一条为 `12-13 00:10:28`（Appium 于 `00:06:34` 重启、SharePlay 于 `00:10:28` 自愈重连）。即 **`23:07:42 → 00:10:28` 约 63 分钟无任何服务日志写入**；该段计数为 0 是「没有采样」，不是「没有异常」，不能据此判定健康。
- 当前构建（`UShareIPlay.log`，`21:11:39` 起，含 12-13 重连段）：**n=974，D=362 I=524 W=45 E=37 C=6，区间 21:12:38→00:24:39**（00:33:27 复核：n=1123，循环已 13 轮且仍在继续；§3 明细以 00:24:54 快照为准）。

### 2.2 chat 日志（24h 裁剪；`[W]/[C]` 是聊天分类标签，不是级别）

| 文件 | 记录 | 去重 | 重复 | 重复率 | D/I/W/E/C（标签） | 分桶 A/B/C | 时段 |
|---|---:|---:|---:|---:|---|---:|---|
| `chat_2026-12-12_00-52-19.log` | 14 | 12 | 2 | 14.3% | 0/14/0/0/0 | 0/0/2 | 00:02:02→00:52:19 |
| `chat_2026-12-12_01-43-49.log` | 17 | 15 | 2 | 11.8% | 0/16/0/0/1 | 0/0/2 | 00:56:14→01:43:49 |
| `chat_2026-12-12_02-02-36.log` | 7 | 7 | 0 | 0.0% | 0/7/0/0/0 | 0/0/0 | 01:53:17→02:02:36 |
| `chat_2026-12-12_11-02-28.log` | 99 | 83 | 16 | 16.2% | 0/94/5/0/0 | 8/0/8 | 02:12:16→11:02:28 |
| `chat_2026-12-12_11-19-43.log` | 20 | 16 | 4 | 20.0% | 0/17/3/0/0 | 4/0/0 | 11:10:16→11:19:43 |
| `chat_2026-12-12_15-19-20.log` | 153 | 91 | 62 | 40.5% | 0/120/28/0/5 | 45/2/15 | 11:37:53→15:19:20 |
| `chat_2026-12-12_18-15-53.log` | 98 | 70 | 28 | 28.6% | 0/75/17/0/6 | 24/0/4 | 15:57:05→18:15:53 |
| `chat_2026-12-12_21-10-24.log` | 95 | 79 | 16 | 16.8% | 0/91/0/0/4 | 0/10/6 | 18:18:16→21:10:24 |
| **`chat.log`（活跃，快照 00:24:54）** | **54** | **48** | **6** | **11.1%** | 0/51/0/0/3 | 0/2/4 | 21:17:20→22:58:13 |
| 合计 | 557 | 421 | 136 | 24.4% | 0/485/53/0/19 | 81/14/41 | — |

- 分桶口径同 run24：A = 间隔 ≤300s 且组内含 `[W]`；B = 间隔 ≤60s 无 `[W]`；C = 间隔 >60s。
- `chat.log` 为活跃文件，本报告为 **00:24:54 快照（54 条，末条 22:58:13）**；`00:10` 重连后尚无新聊天写入（`chat.log` mtime 00:11，大小 8318 未变）。
- 已排除 `chat_2026-07-09_17-30-04.log`（27MB 历史遗留文件，mtime 2026-07-09，内含旧年份 `12-13 23:56` 等未来时间戳，非本窗口；详见 §9）。

---

## 3. 当前构建异常明细（#579，`21:11:39` 起至 `00:24:39`）

当前构建共 **88 条异常**（W=45 / E=37 / C=6），去重为 **19 个原始文本签名**；下表按语义归并为 14 行，时间点列出全部：

| # | 级别 | 签名（原文首行，截断） | 次数 | 时间点 |
|---|---|---|---:|---|
| 1 | W | `_do_refresh_online_users:155 - Online users count mismatch: scraped 3, expected 2. Retrying once...` | 1 | 22:52:19 |
| 2 | E | `_handle_occupied_seat:1225 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` | 1 | 22:53:52 |
| 3 | W | `handle:84 - Failed to find greet button` | 1 | 22:53:52 |
| 4 | E | `expand_and_find_desks:364 - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | 1 | 22:54:43 |
| 5 | W | `_toggle:278 - 未找到座位面板按钮，无法切到 '收起' 状态` | **9** | 22:54:43, 00:11:45, 00:13:31, 00:15:19, 00:17:01, 00:18:54, 00:20:41, 00:22:26, 00:24:02 |
| 6 | W | `react_to_page:548 - No events triggered, pressed back to exit unknown page` | **10** | 22:54:45, 00:10:31, 00:12:18, 00:14:04, 00:15:52, 00:17:33, 00:19:27, 00:21:14, 00:23:00, 00:24:34 |
| 7 | E | `_init_driver:421 - 初始化 Appium Remote Driver 失败:` | 3 | 23:06:59, 23:07:21, 23:07:41 |
| 8 | E | `avatar_card:611 - Seat 9: tapping the avatar did not open a seat card within 4.0s` | **8** | 00:11:44, 00:13:30, 00:15:17, 00:16:59, 00:18:53, 00:20:40, 00:22:25, 00:24:00 |
| 9 | E | `expand_rescan_and_collapse:735 - Error during expand_rescan_and_collapse: Traceback (most recent call last):` | **8** | 00:11:45, 00:13:30, 00:15:18, 00:17:00, 00:18:53, 00:20:40, 00:22:26, 00:24:01 |
| 10 | E | `wait_for_any_element:416 - wait_for_any_element: ['party_setting_title', 'party_setting_button'] 超时未找到任何元素` | **16** | 00:11:55, 00:12:06, 00:13:41, 00:13:52, 00:15:30, 00:15:41, 00:17:11, 00:17:22, 00:19:04, 00:19:15, 00:20:52, 00:21:03, 00:22:37, 00:22:47, 00:24:13, 00:24:23 |
| 11 | W | `wait_for_element_clickable:114 - Clickable element party_setting_button:…:id/partySettingBtn not found within 5 seconds` | **8** | 00:12:12, 00:13:57, 00:15:46, 00:17:27, 00:19:21, 00:21:08, 00:22:53, 00:24:28 |
| 12 | W | `ensure_synced_on_return:1945 - Room profile not grounded, will retry on next return: Room title element or text not found` | **8** | 00:12:14, 00:14:00, 00:15:49, 00:17:29, 00:19:23, 00:21:11, 00:22:56, 00:24:31 |
| 13 | W | `drawer_session:638 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | **8** | 00:12:15, 00:14:02, 00:15:50, 00:17:30, 00:19:24, 00:21:12, 00:22:57, 00:24:31 |
| 14 | C | `update_online_users - User entered/left/returned: …`（正常在线状态广播） | 6 | 21:25:10, 21:40:25, 22:20:25, 22:22:09, 22:53:20, 22:56:55 |

> 注意：#8–#13 在采样（00:24）后仍在以约 90–105s 的节奏重复，`r25b` 复核到 `00:25:36 / 00:26:16` 仍在发生（见 §8 P1）。

**原文摘录（关键异常）：**

Appium 崩溃（`container.py:421`）：
```text
12-12 23:06:59 [E]_init_driver:421 - 初始化 Appium Remote Driver 失败:
[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): ... Original error: Error executing adbExec. Original error: 'Command '/home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release' timed out after 20000ms'...
```
（23:07:21、23:07:41 同样两条；随后 Appium node 进程 `uncaughtException` 退出。）

重扫失败 Traceback（`use_cases.py:735`，指向 `seat_panel_driver.py`）：
```text
12-13 00:11:45 [E]expand_rescan_and_collapse:735 - Error during expand_rescan_and_collapse: Traceback (most recent call last):
  File ".../src/ushareiplay/modules/seat/use_cases.py", line 702, in expand_rescan_and_collapse
    observed = await self._scan_all_rows_expanded(seat_desks)
  File ".../seat/use_cases.py", line 655, in _scan_all_rows_expanded
    await self._resolve_usernames(bottom_observed)
  File ".../seat/use_cases.py", line 467, in _resolve_usernames
    await _inspect_pending()
  File ".../seat/use_cases.py", line 463, in _inspect_pending
    username = await self.inspect_occupant(desk, side, seat_num)
  File ".../seat/use_cases.py", line 377, in inspect_occupant
    return await self._panel.read_occupant(desk_id, side, seat_number)
  File ".../adapters/.../seat/seat_panel_driver.py", line 626, in read_occupant
    async with self.avatar_card(desk, side, seat_number) as card:
  File ".../seat/seat_panel_driver.py", line 572, in avatar_card
    if not self._tap_avatar(resolved_desk, side, target_element):
  File ".../seat/seat_panel_driver.py", line 491, in _tap_avatar
    if not self.is_desk_interactable(desk):
```

座位面板被遮挡（`seat_panel_driver.py:364`）：
```text
12-12 22:54:43 [E]expand_and_find_desks:364 - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位
```

---

## 4. 周期性 WARNING 签名聚合（24h）

以下为 **24h 窗口内出现 ≥2 次** 的 WARNING/ERROR 签名（分组已按语义归并跨行号变体）。这是判定「warning 不停出现」的依据。

| 签名 | 24h 次数 | 时间点（部分/全部） | 当前构建是否仍发生 |
|---|---:|---|---|
| `room_name_in_dialog … not found within 2 seconds`（W） | 13 | 00:56:26,01:53:31,02:12:29,11:10:30,11:38:06,15:57:17,16:01:43,16:04:29,17:31:11,17:33:34,18:18:29,20:39:10,20:45:57 | **0（#579 已降为 DEBUG；当前仅 D 探针 2 次）** |
| `_read_playlist_items - Error getting song/singer text`（W） | 11 | 00:01:10×2,06:00:31,07:00:42,07:00:43×3,08:00:40×3,08:00:41 | **0（#576 已修）** |
| `_do_refresh_online_users - Online users count mismatch … Retrying once`（W） | 9 | 00:48:43,02:57:54,06:17:09,12:24:36,13:36:05,17:33:57,20:46:35,20:55:20,22:52:19 | **1（22:52:19）** |
| `react_to_page - No events triggered, pressed back`（W） | 8 | 08:59:27,16:04:09,16:04:12,17:30:54,17:30:57,17:35:13,20:38:49,22:54:45 | **1（22:54:45）+ 12-13 循环内 9 次** |
| `_toggle - 未找到座位面板按钮`（W） | 5 | 08:59:25,16:04:06,17:35:11,20:47:11,22:54:43 | **1（22:54:43）+ 循环内 8 次** |
| `get_playlist_info - play_mode_key drift`（W，跨 543/564/578） | 8 | 01:01:02,02:00:38,03:00:37,11:11:52,12:00:47,16:00:28,17:00:21,19:00:53 | **0（#579 初始化改 INFO）** |
| `get_playlist_info - Playing indicator invisible`（W，569/590） | 4 | 02:00:44,06:00:36,12:00:52,13:00:48 | **0（#577 字符串已移除）** |
| `sweep - 达到最大滑动次数，未找到 message_content`（W） | 3 | 16:04:47,17:33:50,20:46:23 | 0 |
| `handle - Failed to find greet button`（W） | 3 | 17:34:21,20:49:29,22:53:52 | **1（22:53:52）** |
| `_init_driver - 初始化 Appium Remote Driver 失败`（E） | 3 | 23:06:59,23:07:21,23:07:41 | **3（当前构建，Appium 崩溃）** |
| `wait_for_any_element ['souler_name','user_name']` 类超时（E，404） | 2 | 00:03:10,00:03:18 | 0 |
| `wait_for_element_clickable - close_button not found`（W，105） | 2 | 10:32:01,10:32:15 | 0 |
| `_handle_occupied_seat - No occupant for seat N`（W，1193/1206） | 3 | 10:31:46,16:03:19,17:34:21 | 0 |
| `try_enter_existing_party - 派对关闭了`（W） | 2 | 17:31:05,20:39:00 | 0 |

**24h 内仅出现 1 次（非周期性，列出备查）**：`verify_focus_consistency:564 Rescan not self-consistent`（17:33:16）、`_classify:555 Update topic too frequently`（17:33:23）、`room_info_close/close_button 超时`（17:33:26–31，4 条）、`ensure_closed:760 close_drawer did not close`（17:33:31）、`_flush_row:896 update topic too frequently`（17:33:32）、`wait_for_element_clickable Stale soul_webview`（00:03:14）、`_read_first_track:1222 读取歌单第一行失败(stale)`（01:00:51）、`wait_for_any_element skipped !stop`（01:01:21）、`navigate_to_home Unknown page`（01:01:22）、`confirm_seat not found`（08:59:24）、`confirm_seat Failed to find confirm button`（08:59:24）、`input_box_entry not found`（20:38:42，W+E）、`send_message cannot find input box`（20:38:42）、`accompany_user Error Traceback`（20:47:11）、`_handle_occupied_seat:1225 already in seat`（22:53:52）、`expand_and_find_desks:364 座位面板按钮不在页面上`（22:54:43）。

**12-13 00:10 重连后的新循环（超出 24h 窗口，属当前构建，单独列出）**——约 90–105s 一轮；下面计数为 **00:33:27 复核**（较 00:24 采样已增长，说明仍在继续），共 13 个完整轮次：

| 签名 | 次数（00:10–00:33） | 时间点 |
|---|---:|---|
| `wait_for_any_element ['party_setting_title','party_setting_button']`（E，416） | 26 | 00:11:55…00:32:41（每轮 2 次） |
| `react_to_page No events triggered`（W，548） | 14 | 00:10:31…00:32:52 |
| `avatar_card Seat 9 未开卡`（E，611） | 13 | 00:11:44…00:32:19 |
| `expand_rescan_and_collapse Traceback`（E，735） | 13 | 00:11:45…00:32:20 |
| `_toggle 未找到座位面板按钮`（W，278） | 13 | 00:11:45…00:32:20 |
| `party_setting_button not found`（W，114） | 13 | 00:12:12…00:32:46 |
| `ensure_synced_on_return Room profile not grounded`（W，1945） | 13 | 00:12:14…00:32:49 |
| `drawer_session 打不开在线用户抽屉`（W，638） | 13 | 00:12:15…00:32:49 |
| `_request_full_scan Focus divergence (focus_count=5,known_seated=0)`（I，608） | 14 | 00:10:33…00:32:56 |

### 4.1 协调者点名：Appium 重启后 3 条新 WARNING（逐条统计）

这三条即 `docs/patrol/run25-health-report.md §5.2` 中 `00:17:27 / 00:17:29 / 00:17:30` 的 WARNING；复核确认它们并非一次性，而是 **P1 死循环里每轮固定出现、且重试从不成功**。统计口径：24h 窗口 = `12-12 00:00:00→12-13 00:00:00`；当前构建 = `21:11:39` 起（含 12-13 重连段，故包含 00:12+ 的循环）。

| 签名 | 24h 窗口次数 | 当前构建次数 / 时间点 | 当前仍在发生 | 代码位置 file:line | 判定 |
|---|---:|---|---|---|---|
| `wait_for_element_clickable:114 - Clickable element party_setting_button:…:id/partySettingBtn not found within 5 seconds`（W） | **0**（均在 12-13 00:12+，不在 24h 窗口内） | **13**：00:12:12,00:13:57,00:15:46,00:17:27,00:19:21,00:21:08,00:22:53,00:24:28,00:26:02,00:27:49,00:29:32,00:31:10,00:32:46 | **是（约 90s 一次，持续）** | `src/ushareiplay/modules/room/room_profile.py:151-152`（`PartySettingDialog.open` 调 `wait_for_element_clickable(PARTY_SETTING_BUTTON_KEY,5)`）；`element_finder.py:115`（告警文案） | **真实缺陷连锁**：面板按钮确实不在页面上，非自愈 |
| `ensure_synced_on_return:1945 - Room profile not grounded, will retry on next return: Room title element or text not found`（W） | **1**（17:31:13） | **13**（同上节奏）：00:12:14,00:14:00,00:15:49,00:17:29,00:19:23,00:21:11,00:22:56,00:24:31,00:26:05,00:27:51,00:29:34,00:31:14,00:32:49 | **是（约 90s 一次，持续）** | `src/ushareiplay/modules/room/room_profile.py:1945` | **回退型告警，但从未真正自愈**（"next return" 每次都失败）→ 实为缺陷症状 |
| `drawer_session:638 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉`（W） | **0**（均在 12-13 00:12+，不在 24h 窗口内） | **13**（同上节奏）：00:12:15,00:14:02,00:15:50,00:17:30,00:19:24,00:21:12,00:22:57,00:24:31,00:26:06,00:27:52,00:29:35,00:31:15,00:32:49 | **是（约 90s 一次，持续）** | `src/ushareiplay/modules/room/use_cases.py:638` | **回退型**（打不开即跳过本轮抓取），但与 P1 同源、持续复现 → 按用户规则须处理 |

> 结论：这 3 条**不是**「偶发、可自愈的正常路径」，而是同一个 P1 根因（房间被遮挡 / Seat 9 头像卡打不开）在每轮重扫失败后的连锁表现；24h 窗口内计数偏低只是因为它们只出现在 12-13 00:12 之后的重连段。

---

## 5. 老问题复发核对（逐项对照 run24 §2.4）

| 老问题 | 24h 次数与时间 | 当前构建（#579） | 判定 |
|---|---|---|---|
| run22 `Playing indicator invisible` | 4：02:00:44、06:00:36、12:00:52、13:00:48（均为旧构建） | **0**；当前源码已无该日志字符串 | 未复发（#577 生效） |
| run21/22 `confirm_seat - Failed to find confirm button` | 2（E + I）：12-12 08:59:24、08:59:25（旧构建） | **0** | 未复发（观察） |
| run21 `_read_playlist_items - Error getting song/singer text` | 11：00:01–08:00，均旧构建 | **0**；当前源码该处已为 DEBUG stale 分支 | 未复发（#576 生效） |
| playlist stale / `StaleElementReference` | 1（W）+ 1（`_read_first_track` stale）：00:03:14、01:00:51 | **0** | 未复发 |
| 补漏锚点 WARNING | `锚点`=0；chat `[W]` 标签共 53（均为聊天分组标签，非锚点告警） | 0 | 未复发 |
| 旧构建 `wait_for_any_element ['souler_name','user_name']` ERROR 集群 | 2（00:03:10、00:03:18）；12-11 那轮 14 次已在窗口外 | **0** | 未复发（该签名） |
| 新增：`wait_for_any_element ['party_setting_title','party_setting_button']` ERROR 循环 | 24h 窗口内 0；**12-13 00:11 起 26 次并在继续（00:33 复核）** | **是（新问题，P1）** | 复发/新发，见 §8 P1 |

补充（run24 已列的两条周期性 WARNING）：
- `room_name_in_dialog`：24h 13 次，但**当前构建 0 次 W**（仅剩 2 次 D 探针）→ **#579 修复保持**【已证实】。
- `play_mode_key drift`：24h 8 次，**当前构建 0 次**；当前首次歌单读取为 `INFO play_mode_key updated: unknown -> random (reason=mode_ui_detect)` → **#579 修复保持**【已证实】。

---

## 6. chat.log 重复专项

口径同 run24 部署报告 §4.1。`chat.log` 为活跃文件，本节数字为 **00:24:54 快照（54 条，末条 22:58:13）**；24h 汇总为各轮转文件裁剪后相加。

### 6.1 24h 汇总（557 条 / 去重 421 / 重复 136）

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重后 / 重复行 | 557 / 421 / 136 |
| 重复率 | 24.4% |
| 分桶 A / B / C | 81 / 14 / 41 |
| 同秒 `dt=0` 对 | **53**（其中 **51 对**落在某次 `released: chat_backfill` 的同一秒 → 同批/同扫描重复） |
| 跨路径回声（严格：release 落在 t1 与 t2 之间，且 `t2-release ≤90s`，`dt>0`） | **42** |
| 跨路径回声（宽松：`t2` 在任一 release 后 ≤90s，`dt>0`） | 45 |
| `0 < dt ≤ 90s` 的高频重复对（不区分是否贴 release） | 42 |
| 远距回读 `dt > 600s`（TTL 外） | **25** |

> 24h 内 `released: chat_backfill` 共 **66** 次（当前构建 6 次：21:19:24、21:21:08、21:23:42、22:02:32、22:53:14、22:55:01）。跨路径回声与补漏轮次高度相关，且多数集中在 13:30–13:36（上一轮 `午后` 高峰）。

### 6.2 当前构建（`chat.log`，21:17:20→22:58:13）全部 6 对重复

| # | dt | 是否贴 release | 文本 | 时刻 |
|---|---:|---|---|---|
| 1 | 0s | 同批（21:19:24 为 release 秒） | `哇塞，恭喜“biubiubiu”…时光的情书…` | 21:19:24 → 21:19:24 |
| 2 | 0s | 同批（同上） | `【心动糖果铺】恭喜「流莽…」…30501soul币…` | 21:19:24 → 21:19:24 |
| 3 | 2253s | 否（远距，>TTL 600s） | `souler[Joyer]说：标题已更新为: 专注陪伴` | 21:24:59 → 22:02:32 |
| 4 | 5255s | 否（远距，>TTL 600s） | `进来好久了，邀请我上麦吧` | 21:25:30 → 22:53:05 |
| 5 | 89s | 否（无 release straddle） | `哇塞，恭喜“比比”…一鹿蹦迪…` | 22:25:30 → 22:26:59 |
| 6 | 197s | 否（无 release straddle） | `哇塞，恭喜“酱酱酱酱”…一鹿蹦迪…` | 22:32:20 → 22:35:37 |

**判定：**
- 【已证实】当前构建**跨路径回声（严格 straddle）= 0**；与 run24 部署报告「A/B 目标达成」一致。
- 【已证实】当前构建仍有 **2 对同秒同批**（21:19:24），紧贴该轮 release；属设计内保留的「同批补漏重复」（PR #579 不按文本全局去重，避免误杀合法同文本公告）。
- 【已证实】P1 对 C（TTL 过期远距回读）仍存在：`标题已更新为: 专注陪伴` 于 22:02:32 被重新读入（dt=2253s > 600s），与 PR 声明的 out_of_scope 一致。
- 【推断】第 4 对（5255s）为玩家真实重复发言「进来好久了…」的可能性较高（间隔 87 分钟，且该文本全天反复出现），不宜直接判为缺陷；第 5/6 对为不同玩家中同一奖品模板，非 release 回声。

---

## 7. 结论分级清单

- **【已证实】服务当前健康**：Appium HTTP 200/`ready:true`（00:24:54）、两台 adb `device`、SharePlay 三进程自 21:11:39 存活、主循环持续输出。
- **【已证实】当前构建存在正在发生的真实缺陷（P1）**：`00:11` 起约 90s 一轮的座位面板/重扫失败循环（当前构建 W=45/E=37；00:33 复核 13 轮并在继续）；根因链路为「座位 9 头像卡打不开 + 座位面板按钮不在页面（被抽屉/弹窗遮挡）→ 重扫 Traceback → toggle/party_setting/ensure_synced/drawer 连锁失败 → `react_to_page` 按返回 → 再触发 `Focus divergence` 重扫」。该症状最早出现在 **22:53–22:54（Appium 崩溃之前）**，重连后持续，**不是单纯重启抖动**。
- **【已证实】可用性事件（P2）**：`23:06:59–23:07:41` Appium 因 Tailscale 设备 `adbExec` 20s 超时触发 `uncaughtException` 崩溃，`23:07→00:10` 服务不可用约 1 小时；`00:06:34` 由前序 health 任务重启，`00:10:28` SharePlay 自动重连。
- **【已证实】run24 两项周期性 WARNING 已消除**：`room_name_in_dialog` W=0、`play_mode_key drift` W=0（当前构建）；`_read_playlist_items`/`Playing indicator`/`confirm_seat` 在当前构建均为 0。
- **【已证实】chat 跨路径回声（严格）当前为 0；P1 对 C（TTL 外远距回读）仍在**（2253s）。
- **【推断】P1 根因是房间内某抽屉/弹窗遮挡座位面板 + 座位 9 头像卡不可点**，使整轮重扫在 `read_occupant → avatar_card → _tap_avatar → is_desk_interactable` 处抛异常；代码已能识别「房间可能被抽屉或弹窗盖住」，但缺少自动清障/自愈。
- **【推断】同秒重复（21:19:24 两对）为同批补漏写入**，非实时/补漏跨路径回声（严格 straddle=0，且 51/53 同秒对落在 release 同秒）。
- **【未验证】P1 的 UI 触发源**（哪个弹窗/抽屉、是否 Soul 端活动弹窗或 Seat 9 动画未完成）——见 §9。

---

## 8. 待修清单（核心产出）

> 分级：P1/P2 为**真实缺陷**，必须进入修复链；P3–P7 为**周期性反复出现的告警**（按用户规则「warning 不停出现 = 出问题」也需处理，但先判定是自愈/回退型还是缺陷）；P8 起为已修复观察项/低频预期项。所有项均给 24h 次数、当前构建状态、代码位置与证据。

### P1【真实缺陷，P1 最高优先级】座位面板/重扫失败死循环（当前仍在发生）
- **现象**：每约 90–105s 重复一轮：`avatar_card Seat 9 未开卡(E)` → `expand_rescan_and_collapse Traceback(E)` → `_toggle 未找到座位面板按钮(W)` → `wait_for_any_element ['party_setting_title','party_setting_button'] 超时(E×2)` → `party_setting_button 5s 未找到(W)` → `ensure_synced_on_return 房间档未落地(W)` → `drawer_session 打不开在线用户抽屉(W)` → `react_to_page No events 按返回(W)`；伴随 `Focus divergence (focus_count=5, known_seated=0)` 反复触发主动展开重扫。
- **24h 次数**：24h 窗口内与本项相关的 E/W 合计 19（`react_to_page` 8、`_toggle` 5、`greet` 3、`occupied_seat` 1、`expand_and_find_desks` 1、`ensure_synced_on_return` 1）；**12-13 00:10 重连后到 00:33 已 13 轮、>80 条 E/W，采样后仍在继续**。
- **当前构建是否仍在发生**：**是（00:11→00:32:56，活跃；00:33:27 复核仍在滚动）**。
- **协调者点名的 3 条新 WARNING（§4.1 逐条统计）**：`party_setting_button not found`（当前构建 13 次，00:12:12→00:32:46）、`ensure_synced_on_return Room profile not grounded`（13 次，00:12:14→00:32:49）、`drawer_session 打不开在线用户抽屉`（13 次，00:12:15→00:32:49）——均为此循环每轮固定出现、重试从不成功，属真实缺陷连锁，非可自愈路径。
- **影响面**：座位重扫无法完成 → 房间档不落地、在线用户抽屉不可用、用户进座/打招呼失败；机器人实际上处于半瘫状态，持续刷错误日志。
- **代码位置**：
  - `src/ushareiplay/modules/seat/use_cases.py:570`（Focus divergence 文案）、`:599/:608/:609`（`_request_full_scan` 触发重扫）、`:702`（`_scan_all_rows_expanded`）、`:735`（异常日志）
  - `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:611-612`（Seat 9 头像卡未开）、`:478/:491`（`is_desk_interactable`/`_tap_avatar`）、`:572`（`avatar_card`）、`:626`（`read_occupant`）、`:278`（`_toggle` 告警）、`:363-364`（面板被遮挡）
  - `src/ushareiplay/adapters/outbound/appium/ui/element_finder.py:417`（`wait_for_any_element` 超时）、`:115`（`partySettingBtn` 5s）
  - `src/ushareiplay/modules/room/room_profile.py:143-144`（`PartySettingDialog.is_open` 的 `wait_for_any_element([party_setting_title, party_setting_button])`）、`:151-152`（`open` 的 `party_setting_button` 5s 点击）、`:1945`（`ensure_synced_on_return`）
  - `src/ushareiplay/modules/room/use_cases.py:638`（`drawer_session`）
  - `src/ushareiplay/adapters/inbound/ui_events/event_manager.py:548`（`react_to_page` 按返回）
- **证据**：§3 全量时间点；§4 的 00:10–00:33 循环表与 §4.1 三条点名 WARNING；完整 Traceback 见 §3。`seat_panel_driver.py:364` 原文「座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住」即代码自身给出的根因线索；该现象最早 22:54:43（Appium 崩溃前）。
- **建议方向**：在 `expand_rescan_and_collapse` / `expand_and_find_desks` 检测到「面板按钮不在页面」时执行**主动清障**（关闭抽屉/弹窗、`press_back` 后重开面板，或强制 `navigate_to_home` 回房再展开），并对单个座位（Seat 9）头像卡失败做**局部降级**（跳过该座位、不中断整轮重扫），避免整轮 abort。`focus_count=5, known_seated=0` 的背离应设**退避/熔断**，防止无限重扫。

### P2【真实缺陷，可用性】Appium `adbExec` 20s 超时导致进程崩溃（已重启，根因未验证）
- **现象**：`23:06:59/23:07:21/23:07:41` 连续 3 次 `初始化 Appium Remote Driver 失败`，根因 `adb … getprop ro.build.version.release timed out after 20000ms`；Appium node `uncaughtException` 后退出，服务不可用约 1 小时。
- **24h 次数**：3（均在 23:06–23:07）。
- **当前构建是否仍在发生**：否（`00:06:34` 已重启，`00:07:38` 起 200/ready；主日志 00:10:28 重连）。
- **影响面**：整机自动化停摆约 60 分钟（23:07→00:10）。
- **代码位置**：`src/ushareiplay/bootstrap/container.py:421`（`_init_driver` 失败）；`appium.sh`（`adb connect …` + `appium --allow-insecure=…`，当前工作区有历史 `M appium.sh`，未改）。
- **证据**：§3 原文；`docs/patrol/run25-health-report.md` §1.1/§2（Appium 面板 `uncaughtException` 与 adbExec 超时）。
- **建议方向**：提高 `adbExecTimeout` 或对 `getprop` 加超时重试；给 Appium 进程加**守护/自动重启**（当前 `uncaughtException` 直接退出无托管）；对 Tailscale 设备加 `adb reconnect`/健康探测。根因（网络抖动 / 设备卡顿 / adb server）需在故障瞬间取证，本轮未取得。

### P3【周期性告警，自愈型】`_do_refresh_online_users - Online users count mismatch … Retrying once`
- **现象**：抓取在线人数与期望不一致时告警并重试一次（自愈）。
- **24h 次数**：9（00:48:43、02:57:54、06:17:09、12:24:36、13:36:05、17:33:57、20:46:35、20:55:20、22:52:19）。
- **当前构建**：**是（1 次 22:52:19）**。
- **影响面**：一次重试内自愈，未观察到功能失败；但属周期性 WARNING。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/online_list_source.py:139`（`_do_refresh_online_users`），告警 `:156-157`。
- **证据**：§4 签名表。
- **建议方向**：判定该不一致是否为「默认在线列表存在延迟/隐藏成员」的正常探测差异；若是预期路径，按 AGENTS.md《Logging Policy》降级为 Info/Debug 并保留重试；若为真实抓取错位，修抓取逻辑。

### P4【周期性告警，回退型】`react_to_page - No events triggered, pressed back`
- **现象**：未知页面无可用事件时按返回退出（回退自愈）。
- **24h 次数**：8（08:59:27、16:04:09、16:04:12、17:30:54、17:30:57、17:35:13、20:38:49、22:54:45）；**12-13 重连后循环内另 10 次**。
- **当前构建**：**是（22:54:45 + 00:10–00:26 共 10 次）**。
- **影响面**：与 P1 强耦合，是循环的下游症状；单独看似回退型，但在 P1 中说明页面持续处于未知态。
- **代码位置**：`src/ushareiplay/adapters/inbound/ui_events/event_manager.py:548`。
- **证据**：§3/§4。
- **建议方向**：P1 修复后复查；若仍高频出现，需定位「未知页面」的实际页面栈，而非继续无脑 `press_back`。

### P5【周期性告警，回退型】`ensure_synced_on_return - Room profile not grounded`
- **现象**：返回房间时房间档（标题）读取失败，下个返回再重试。
- **24h 次数**：24h 窗口 1（17:31:13）；**12-13 循环内 9 次**（00:12:14…）。
- **当前构建**：**是（循环内 9 次）**。
- **影响面**：房间档状态未落地，影响在线/座位判断；与 P1 同源。
- **代码位置**：`src/ushareiplay/modules/room/room_profile.py:1945`。
- **证据**：§3/§4。
- **建议方向**：并入 P1 清障修复；在房间被遮挡时先恢复页面再读房间档。

### P6【周期性告警，回退型】`drawer_session - [online_drawer] 打不开在线用户抽屉`
- **现象**：在线用户抽屉无法打开，本轮抓取跳过。
- **24h 次数**：24h 窗口 0（仅 12-13 循环内 9 次，00:12:15…）。
- **当前构建**：**是（9 次）**。
- **影响面**：在线列表不可用；与 P1 同源。
- **代码位置**：`src/ushareiplay/modules/room/use_cases.py:638`。
- **证据**：§4。
- **建议方向**：并入 P1。

### P7【周期性告警，回退型】`_toggle - 未找到座位面板按钮`
- **现象**：无法把座位面板切到 '收起'/'展开' 状态。
- **24h 次数**：5（08:59:25、16:04:06、17:35:11、20:47:11、22:54:43）；**12-13 循环内另 9 次**。
- **当前构建**：**是（22:54:43 + 循环内 9 次）**。
- **影响面**：面板状态不可控，直接导致重扫失败；与 P1 同源。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:278`。
- **证据**：§4。
- **建议方向**：并入 P1；面板按钮缺失时应先关闭遮挡层。

### P8【已修复观察】`room_name_in_dialog` 2 秒超时 WARNING（#579）
- **现象**：房档读取探针 2s 内找不到 `room_name_in_dialog`，回退到 `chat_room_title`。
- **24h 次数**：13（W），另 32 次 DEBUG 探针。当前构建 **W=0**（2 次 D 探针）。
- **当前构建是否发生**：否（WARNING 已降为 DEBUG）。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/room_profile.py:235`（已 `quiet=True`）。
- **建议方向**：保持观察，无需改动。

### P9【已修复观察】`play_mode_key drift` WARNING（#579）
- **现象**：歌单 UI 播放模式与记录值漂移。
- **24h 次数**：8（跨 543/564/578 行号变体）。当前构建 **0**；首次读取为 `INFO play_mode_key updated: unknown -> random`。
- **当前构建是否发生**：否。
- **代码位置**：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:581`。
- **建议方向**：保持观察；已知值真实漂移分支本轮无事件触发【未验证】。

### P10【已修复/低频】`_read_playlist_items` Error getting song/singer text（#576）与 `Playing indicator invisible`（#577）
- **24h 次数**：`Error getting song/singer text` 11 次；`Playing indicator invisible` 4 次（均旧构建）。当前构建 0。
- **代码位置**：`qq_music_handler.py:60-88`（当前已无上述 WARNING 文案，stale 分支为 DEBUG）。
- **建议方向**：无需改动。

### P11【低频，预期路径】`sweep 达到最大滑动次数`（3）、`No occupant for seat`（3）、`派对关闭了`（2）、`close_button/room_info_close 超时`（4，均 17:33）、`_classify/_flush_row update topic too frequently`（各 1）
- **当前构建是否发生**：均 0（除个别属 P1 下游）。
- **判定**：预期路径/一次性事件（快速连发被平台限频、座位竞态、房间关闭），不建议修；若后续复发再评估。

### P12【信息】`confirm_seat Failed to find confirm button`（2，08:59:24–25，旧构建）
- **当前构建**：0。判定：未复发，观察。

### P13【信息】`send_message cannot find input box entry` / `accompany_user Error Traceback`（20:38–20:47，各 1）
- **当前构建**：0（均在窗口内旧段）。判定：一次性，观察。

---

## 9. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| P1 的 UI 触发源（哪个弹窗/抽屉遮挡座位面板、Seat 9 头像卡为何打不开） | 【未验证】 | 仅从代码文案与 Traceback 定位到 `is_desk_interactable`/`avatar_card`，未 dump `page_source`/截图，无法确认遮挡层身份或是否为 Soul 端活动弹窗。 |
| P1 是否为 Soul 客户端 UI 状态还是本服务定位符失效 | 【未验证】 | 未在远端交互式观察当前屏幕；只读日志。 |
| Appium `adbExec` 20s 超时的外部根因（Tailscale 抖动 / 设备卡顿 / adb server） | 【未验证】 | 只保留 Appium 侧异常与应用侧断连；故障瞬间的 `adb -s … get-state` / 网络往返未取证（见 run25-health §6）。 |
| `repeat 5255s`（`进来好久了…`）是玩家真实重发还是远距回读 | 【推断】 | 间隔 87 分钟且该文本全天反复出现，倾向真实发言；无稳定行 ID 无法证明。 |
| 同秒重复（21:19:24 两对）是 UI 列表真重复还是滚动重叠重读 | 【推断】 | 与 run24 结论一致：属同一批补漏内同文本两行，PR 保留该行为；无稳定行 ID。 |
| `chat_2026-07-09_17-30-04.log` 的性质 | 【未验证】 | 27MB、mtime `2026-07-09`，但含旧年份 `12-13 23:56`（未来时间戳）等内容；`inode` 独立、非当前进程 fd（`1225077` 仅打开 `UShareIPlay.log` 与 `chat.log`）。判定为**历史遗留文件**，未纳入统计；未深究其成因。 |
| **`23:07:42 → 00:10:28` 服务日志空窗** | **【已证实】** | 停机前最后一条 `12-12 23:07:42 [C]stop:401 - Application stopped`，恢复首条 `12-13 00:10:28`；约 63 分钟**无任何服务日志写入**。该段 0 条 ≠ 健康，只是没有采样（Appium 崩溃导致）。 |
| 已知 `play_mode_key` 真实漂移（非 unknown）的告警分支 | 【未验证】 | 本轮无事件触发。 |
| `chat.log` 后续增长 | — | 活跃文件，本报告所有百分比为 **00:24:54 快照（54 条）**；`00:10` 重连后暂无新聊天写入。 |

---

## 10. 本轮执行过的只读命令（摘要）

远端（`w1:pA`，均经 `herdr pane run`，脚本 base64 传输到 `/tmp`，未写入仓库）：

```text
date / date +%z / stat / ls -l / wc -l
python3 解析脚本（r25.py / r25b.py / r25c.py）读取 logs/UShareIPlay*.log 与 chat*.log，输出计数、签名、重复对
grep -c / grep -n / tail / head（日志只读）
curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:4723/status ; curl -s …/status
adb devices -l
ps -eo pid,lstart,cmd | grep -E 'appium|run.sh|ushareiplay'
git -C … log --oneline -1 ; git -C … status --short
ls -l /proc/1225077/fd | grep -E 'chat|\.log'
```

- 未做：`ssh`/`scp`/`rsync`、`herdr session attach`、`pane focus`、`git pull`、reset/checkout/stash/clean、改远端 `appium.sh`、重启任何进程、向 `w1:p1`/`w1:pB` 注入普通文本、提交本报告。

---

## 11. 待修清单摘要（供协调者）

| 编号 | 一句话现象 | 24h 次数 | 当前构建 |
|---|---|---:|---|
| **P1** | 座位面板被遮挡 + Seat 9 头像卡打不开 → 约 90s 一轮的重扫失败死循环（E/W/Traceback 刷屏） | 窗口内 19；重连后 13 轮 /80+ 条（仍在发生） | **是，活跃** |
| **P2** | Appium `adbExec` 20s 超时 `uncaughtException` 崩溃，停摆约 1 小时 | 3 | 否（00:06 重启后恢复） |
| **P3** | 在线人数抓取不一致（自愈重试） | 9 | 是（1，22:52:19） |
| P4 | `react_to_page` 未知页面按返回 | 8 | 是（循环内 10） |
| P5 | 房间档未落地 `ensure_synced_on_return` | 1 | 是（循环内 9） |
| P6 | 在线抽屉打不开 `drawer_session` | 0（窗口内） | 是（循环内 9） |
| P7 | 座位面板按钮找不到 `_toggle` | 5 | 是（循环内 9） |
| P8 | `room_name_in_dialog` 2s 超时 WARNING（已降 DEBUG） | 13 | 否 |
| P9 | `play_mode_key drift` WARNING（已修） | 8 | 否 |
| P10 | `_read_playlist_items` / `Playing indicator`（已修） | 11 / 4 | 否 |
| P11 | sweep 上限 / No occupant / 派对关闭 等低频预期项 | 3/3/2 | 否 |
| P12/P13 | confirm_seat 失败（2）/ send_message&accompany 一次性 | 2 / 各 1 | 否 |

**本轮判定：存在当前活跃的真实缺陷（P1）与可用性缺陷（P2），必须进入修复链；P3–P7 为周期性自愈/回退型告警，按用户规则也纳入待修，但建议先随 P1 一并根治。**

---

## 12. 协调者修复范围裁定（Outlier/mavis，2026-12-13 00:3x CST）

**本轮修复的唯一范围界定见 `docs/patrol/run25-fix-scope.md`**（已与本报告一并放入修复 worktree）。

- **必须修**：P1（座位面板/重扫失败死循环，当前活跃）、P2（Appium `adbExec` 超时导致崩溃/无守护，限仓库内客户端侧）、P3（在线人数 mismatch 周期性 WARNING，按 Logging Policy 判定降级或修根因）。
- **随 P1 复查**：P4–P7（巡检判定为 P1 下游症状；只有证明与 P1 无因果关系时才单独处理）。
- **明确不修**：P8–P13（当前构建为 0 或属一次性预期路径，越界）。
