# 巡检报告 — run 19（2026-12-12 00:08–00:15 CST）

- 巡检类型：只读 triage（不改代码、不重启健康服务、不开 PR、不合并、不部署）
- 远端主机：`tony@192.168.8.103`（herdr machine `ushare-play-103`），全部命令经 herdr pane 执行
- 远端仓库：`/home/tony/github.com/forchain/UShareIPlay`（HEAD `f592c393`，`main`，工作树有本地改动 `M appium.sh`）
- 日志目录：`/home/tony/github.com/forchain/logs/`
- 本轮复核窗口：2026-12-11 00:08 → 2026-12-12 00:15（覆盖 run 18 结束的 21:55 之后的全部内容）
- 所有时间戳为 CST +0800

---

## 1. 健康检查结论

**结论：服务与 Appium 均健康，adb 设备在线；本轮刻意没有重启任何东西。**

| 项 | 状态 | 原始证据 |
|---|---|---|
| 主监控循环 | 存活 | `w1:pB` 最新行 `12-12 00:13:12 [I]send_playing_message:123 - Hidden "28 - GONTITI ..."`（距检查时刻 00:15:11 约 2 分钟） |
| 服务进程 | 在跑 | `pgrep -af ushareiplay` → `839839 uv run ushareiplay`、`839843 .../.venv/bin/python3 .../bin/ushareiplay` |
| Appium | 在跑 | `pgrep -af appium` → `501066 /bin/bash ./appium.sh`、`501074 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload`；`curl .../status` → `APPIUM=200` |
| adb 设备 | online | `adb devices` → `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（物理机经 Tailscale MagicDNS 接入，Appium 会话正是 `-s goldens-galaxy-note9.tail70818.ts.net:5555`；不存在 `offline`/`unauthorized`） |
| 远端时间 | — | `date` → `2026-12-12 00:15:11 +0800` |

原始关键输出：

```
=== T1 appium ===
{"status":9,"value":{"error":"unknown command","message":"The requested resource could not be found ..."}}
=== T1 adb ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
```

> 说明：第一次 `curl /status` 的响应体是 `unknown command`（该 Appium 实例未把 `/status` 映射到根路径），但再次以 HTTP 状态码探测得到 `APPIUM=200`，且 Appium 正在执行真实会话（`w1:p1` 有 `dumpsys media_session` 200 响应、`uiautomator2` instrumentation 进程 `849658`），故判定 Appium 在线。`/status` 的 JSON 形状不作为健康判据。

**采取的动作：无。** 服务与 Appium 均健康，按决策表“两者都健康 → 不重启任何东西”，本轮明确未执行 `run.sh`、未执行 `appium.sh`、未停进程。

---

## 2. 日志复核

### 2.1 覆盖文件与级别总量（命令：逐文件 `grep -c "\[X\]"`）

窗口内共 12 个文件（`find ... -newermt "2026-12-11 00:08:00"`）。当前构建日志 `UShareIPlay.log` 起于 `12-11 22:03:33`（run-18 部署 `f592c39` 于 22:01:54 合入）。

| 文件 | D | I | W | E | C |
|---|---:|---:|---:|---:|---:|
| UShareIPlay_2026-12-11_00-53-50.log | 48 | 164 | 0 | 1 | 9 |
| UShareIPlay_2026-12-11_01-16-16.log | 70 | 211 | 0 | 3 | 2 |
| UShareIPlay_2026-12-11_05-38-48.log | 42 | **9611** | 3 | 1 | 0 |
| UShareIPlay_2026-12-11_06-17-48.log | 32 | 157 | 2 | 2 | 0 |
| UShareIPlay_2026-12-11_10-40-22.log | 562 | 776 | 45 | 14 | 30 |
| UShareIPlay_2026-12-11_11-33-49.log | 93 | 200 | 7 | 3 | 1 |
| UShareIPlay_2026-12-11_12-30-48.log | 144 | 244 | 8 | 5 | 1 |
| UShareIPlay_2026-12-11_15-50-22.log | 426 | 585 | 18 | 2 | 30 |
| UShareIPlay_2026-12-11_16-17-15.log | 82 | 210 | 5 | 1 | 0 |
| UShareIPlay_2026-12-11_20-22-25.log | 633 | 815 | 32 | 24 | 31 |
| UShareIPlay_2026-12-11_22-02-24.log | 144 | 305 | 14 | 1 | 5 |
| **UShareIPlay.log（当前构建）** | **520** | **666** | **14** | **12** | **27** |
| **合计** | 2796 | 13944 | 148 | 69 | 136 |

`05-38-48.log` 的 9611 条 INFO 是历史噪音（见 2.5），非本轮新问题。

### 2.2 `[E]` 签名逐文件计数

命令：`for f in ...; do grep -o "\[E\][A-Za-z_]*" "$f" | sort | uniq -c; done`

| 签名 | 00-53 | 01-16 | 05-38 | 06-17 | 10-40 | 11-33 | 12-30 | 15-50 | 16-17 | 20-22 | 22-02 | 当前 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| wait_for_any_element | 1 | 1 | 0 | 1 | 5 | 1 | 3 | 1 | 0 | 9 | 1 | 11 |
| send_message | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| _init_driver | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 0 | 0 |
| update_playback_info_cache | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| _restore_mic | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| confirm_seat | 0 | 0 | 0 | 0 | 2 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| expand_and_find_desks | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| expand_rescan_and_collapse | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| _handle_occupied_seat | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| click_element_at | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **E 小计** | 1 | 3 | 1 | 2 | 14 | 3 | 5 | 2 | 1 | 24 | 1 | **12** |

当前构建的 12 条 `[E]` 原文（全部）：

```
12-11 22:05:22 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:06:19 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:07:55 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:19:28 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:20:28 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:29:45 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 22:31:52 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 23:10:21 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 23:19:32 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
12-11 23:49:28 [E]send_message:149 - cannot find input box entry, might be in loading
12-12 00:03:10 [E]wait_for_any_element:404 - wait_for_any_element: ['edit_notice_confirm'] 超时未找到任何元素: Message:
12-12 00:03:18 [E]wait_for_any_element:404 - wait_for_any_element: ['soul_webview'] 超时未找到任何元素: Message:
```

拆分：`['souler_name','user_name']` 9×，`['edit_notice_confirm']` 1×，`['soul_webview']` 1×，`send_message:149` 1×。与协调者预扫描一致。

### 2.3 每个 `[E]` 签名的判定

| 签名 | 判定 | 依据（实际观测） |
|---|---|---|
| `wait_for_any_element ['souler_name','user_name']` | **PRE-EXISTING（非本轮回归）** | 全 24h 内 11/12 个文件都有；run-18 部署前的旧构建 `20-22-25.log` 有 5×（16:22:34、20:05:35、20:07:02、20:07:50、20:11:28），`10-40-22.log` 有 4×。属于长期存在的座位名片探测超时。详见缺陷 D1。 |
| `wait_for_any_element ['edit_notice_confirm']` | **PRE-EXISTING / 行为自愈（ERROR 级别噪音）** | 旧构建同样出现：12-11 07:49:52、12:02:44、17:34:53，以及本轮 00:03:10；每次超时后 2 秒内都 `Found clickable element: edit_notice_confirm`，公告最终写入成功。见 D3。 |
| `wait_for_any_element ['soul_webview']` | **PRE-EXISTING / 行为自愈（ERROR 级别噪音）** | 旧构建 12-11 12:02:53、17:35:02、17:35:04 同样出现；本轮 00:03:18 超时后 `00:03:19 成功设置notice`。见 D3。 |
| `send_message:149 cannot find input box entry` | **PRE-EXISTING（ERROR 级别误报）** | 跨多日出现（12-08、12-09、12-10 大量；12-11 09:42、17:30、23:49）。本轮 23:49:28 的直接诱因是 `!stop` 暂停（见 D2）。 |
| `_init_driver` | **PRE-EXISTING，当前构建已消失** | 仅旧构建出现（01-16 1×、20-22 13×，集中在 16:33 Appium 初始化失败）；当前构建 0×。`#570`（`758a076` 01:17）已加退避重试。 |
| `_restore_mic` | PRE-EXISTING，当前构建已消失 | 05-38、06-17、10-40 各 1×；当前 0×。瞬时恢复类。 |
| `update_playback_info_cache` | PRE-EXISTING，当前构建已消失 | 仅 01-16 1×；当前 0×。 |
| `confirm_seat` / `expand_and_find_desks` / `expand_rescan_and_collapse` / `_handle_occupied_seat` / `click_element_at` | PRE-EXISTING，当前构建已消失 | 均只出现在部署前文件（10-40、11-33、12-30、15-50、16-17、20-22）；当前构建 0×。 |

**所有 12 条当前构建 `[E]` 都是部署前就已存在的表面，没有一条是 run-18 部署引入的新回归（NEW REGRESSION）。**

### 2.4 `[W]` 签名（当前构建 14 条）与判定

| 签名 | 次数 | 原文摘要 | 判定 |
|---|---:|---|---|
| `react_to_page:548` | 3 | `No events triggered, pressed back to exit unknown page` | **BENIGN**：未知页面兜底返回，跨文件长期存在 |
| `_read_playlist_items:87` | 4 | `Error getting song/singer text, 7` / `, 4`（各 2 条成对） | **PRE-EXISTING 已知歌单表面**：QQ 音乐列表读取时元素 stale，读取随后仍返回 1–2 首歌；属既有“歌单查询失败”面，不重开 |
| `wait_for_element_clickable` | 2 | ①`skipped for 'input_box_entry': runtime paused by !stop`（23:49:28）②`Stale element reference for soul_webview`（00:03:14） | **BENIGN**：①是暂停跳过（见 D2）②是瞬时 stale，随后 00:03:16 重新找到 |
| `get_playlist_info:543` | 1 | `play_mode_key drift ... recorded=unknown, detected=random` | **PRE-EXISTING 已知歌单表面**：对应 `/info` 的“播放模式: 未知” |
| `accompany_user:1606` | 1 | `No user name found for left seat at desk 1` | **D1 的下游症状**（非独立缺陷） |
| `_do_refresh_online_users:155` | 1 | `Online users count mismatch: scraped 4, expected 5. Retrying once...` | **BENIGN**：自动重试，跨文件长期存在 |
| `sweep:376` | 1 | `scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | **BENIGN**：滚动到上限即止 |
| `wait_for_element:55` | 1 | `Element room_name_in_dialog:... not found within 2 seconds` | **BENIGN**：2 秒瞬时未到，后续流程正常 |

### 2.5 `[C]` 行（当前构建 27 条）

`_console_input` 13、`update_online_users` 10、`toggle_paused` 4。全部为**良性运维事件**：人工下发命令（`/skip`、`/pack redeem`、`/pack open`、`!stop`、`!`、`可爱的`）、暂停/恢复、用户进出房间（Souffle/希格瑞/漫天雪/石碘）。无异常。

历史噪音（已修复，非本轮问题）：

- `05-38-48.log`：`[I]guard` 与 `[I]_flush_row` 各 **4653** 条，内容均为 `In guest room, skip topic UI update`（约每 3–4 秒一条），违反“循环轮询禁止无行为触发日志”的约定。该文件结束于 05:38，`2ae7de8`（06:18，“ask the guest-room guard before the budget so heartbeat ticks stay silent”）已修；实测 `20-22-25.log`、`22-02-24.log`、当前 `UShareIPlay.log` 的 `guard` 计数均为 **0**，已消除。
- 旧构建 `20-22-25.log` 的 13× `_init_driver`（16:33）与当前构建 0×，说明 Appium 不可达/初始化失败面已被 `#570` 改善。

### 2.6 回归判定（针对协调者的关键问题）

**结论：不是 run-18 部署引入的回归；是“部署后新文件头两分钟恰好没做座位扫描”造成的表象。**

证据链：

1. run-18 部署提交 `f592c39`（22:01:54）内容为日志锚点降级：`git show --stat f592c39` 仅改 `message_manager.py`（4 行）+ 测试 + 验收文档，属日志级别调整，无法产生 UI 超时。
2. 当前日志 `UShareIPlay.log` 起于 `22:03:33`；第一条 `[E]` 在 `22:05:22`，此前日志内确实 `E=0`——但这是因为 22:03:33–22:05:18 之间尚未发生第一次座位扫描（首个 `Inspecting occupant` 在 22:05:18）。该“E=0”不构成回归证据。
3. 完全相同的签名在部署前的旧构建文件里已存在：`20-22-25.log` 含 `['souler_name','user_name']` 5×、`['edit_notice_confirm']` 1×、`['soul_webview']` 2×、`send_message:149` 1×，且 24h 内 11/12 个文件都出现过 `souler_name` 超时。

---

## 3. 缺陷清单 + 根因假设（按严重度排序）

> 说明：本轮没有“新回归”。以下 D1–D3 是“非已知歌单面、非纯良性”的既有缺陷，值得进入修复任务；D1 是唯一有持续业务影响的项。

### D1（中）/ 座位名片身份探测超时，占在座识别失败约 60%

- **代码位置**
  - 触发点：`src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:583-585`（`avatar_card` 上下文管理器内）
    ```python
    name_key, name_elem = finder.wait_for_any_element(
        list(self.SEAT_CARD_EVIDENCE_KEYS), timeout=SEAT_CARD_TIMEOUT
    )
    ```
  - 常量：同文件 `:44 SEAT_CARD_TIMEOUT = 1.5`、`:46 SEAT_CARD_TAP_SETTLE_SECONDS = 0.3`、`:30 SEAT_CARD_EVIDENCE_KEYS = ("souler_name", "user_name")`
  - 调用链：`modules/seat/use_cases.py:366-377 inspect_occupant()` → `seat_panel_driver.py:607-609 read_occupant()` → `avatar_card()`；日志由 `ui/element_finder.py:404-406` 输出。
- **机理解释**：点击座位头像后只等 `0.3s` 再等 **1.5s** 取名片上的昵称元素。真机名片有动画/渲染/网络延迟，累计 1.8s 常不够；`wait_for_any_element` 超时 → 打 `[E]`，`card.name=None`，`read_occupant` 返回 `None`。`card.opened` 随后用 `card_still_present()` 兜底，但名字已丢失。这不是点击未落地（本轮 `cardfail`=0：无 `avatar tap never landed`、无 `reading seat card failed`、无 `dismissing seat card failed`），纯粹是**等待窗口过短**。
- **影响面（blast radius）**：当前构建 `Inspecting occupant` 共 15 次，其中 9 次该 `[E]`（约 60%）；旧构建 `20-22-25.log` 5 次、`10-40-22.log` 4 次，长期复现。身份未知会：
  - 让 `accompany_user` 在 `use_cases.py:1605-1609` 打 `No user name found for ...` 并 `continue`，无法陪座/找不到目标用户；
  - 让 `_resolve_usernames`/ledger 的座位身份解析不完整，进而触发主动全量 rescan（`_request_full_scan`）与可见带变化判定；
  - 降低座位管理（上下麦/清座）对“谁在座”的准确率。
- **最小修复**：把 `SEAT_CARD_TIMEOUT` 从 1.5s 提到约 3–4s（或先轮询名片容器出现、再取昵称）；并把“名片仍在屏上但昵称未取到”降为 WARNING（`ERROR` 仅保留给真正打不开名片的情况），避免把可恢复的慢渲染当成硬失败。
- **证据**
  ```
  12-11 22:05:18 [I]inspect_occupant:371 - Inspecting occupant on seat 1 (left side)
  12-11 22:05:22 [E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素: Message:
  12-11 22:05:23 [D]press_back:70 - Pressed back button
  ...
  12-11 22:07:56 [W]accompany_user:1606 - No user name found for left seat at desk 1
  ```
  （`Inspecting occupant`=15，`[E] souler_name`=9，`cardfail`=0）

### D2（低）/ 运行时暂停期间 `send_message` 误报 ERROR

- **代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:147-150`
  ```python
  input_box_entry = self.element_finder.wait_for_element_clickable('input_box_entry')
  if not input_box_entry:
      self.logger.error(f'cannot find input box entry, might be in loading')
      return {'error': 'cannot find input box entry, might be in loading'}
  ```
  暂停时 `element_finder.py:92-96` 会返回 `None` 并打 WARNING（`:93`），`send_message` 把它当成“找不到输入框”并打 ERROR。
- **机理**：`!stop` 暂停后仍有消息派发尝试；`wait_for_element_clickable` 因 `is_interrupted()` 直接返回 `None`，`send_message` 未区分“暂停跳过”和“真的找不到”，于是 ERROR。
- **影响面**：仅日志误导；消息确实未发送（符合暂停语义）。每当暂停期间触发一次发送即复现。
- **最小修复**：`send_message`（或上层 MessageDispatch）在动作前检查 `is_interrupted()` 并直接早返回，不进入 `cannot find input box entry` 分支。
- **证据**（严格相邻，证明因果）
  ```
  1114-12-11 23:49:04 [C]_console_input:173 - !stop
  1115-12-11 23:49:04 [C]toggle_paused:285 - paused: True
  1117-12-11 23:49:27 [C]_console_input:173 - !
  1118-12-11 23:49:28 [W]wait_for_element_clickable:93 - UI wait_for_element_clickable skipped for 'input_box_entry': runtime paused by !stop
  1119:12-11 23:49:28 [E]send_message:149 - cannot find input box entry, might be in loading
  ```

### D3（低）/ 公告编辑的重试探测把“预期超时”打成 ERROR

- **代码位置**：`src/ushareiplay/modules/room/row_editor.py:286-296`（`click_until`）与 `src/ushareiplay/modules/room/room_profile.py:470-499`（公告步骤）
  ```python
  for _ in range(attempts):
      if reached():
          return True
      if driver.click_element_at(key, x_ratio=x_ratio, y_ratio=y_ratio):
          driver.wait_for_any((until_key,), timeout=CLICK_RETRY_INTERVAL)   # → element_finder.wait_for_any_element:404
      else:
          time.sleep(CLICK_STALE_SETTLE)
  ```
- **机理**：`click_until` 把 `wait_for_any(until_key)` 当作“点一下、等落地”的节拍。对 `until='appear'`（等 `edit_notice_confirm` 出现），单次未到会重试；对 `until='gone'`（关公告，等 `soul_webview` 消失），**超时本身就是达标信号**，却仍由 `element_finder.py:404` 打 ERROR。于是每次公告编辑都可能产生一条“假 ERROR”。
- **影响面**：日志噪音，污染 ERROR 频道、可能掩盖真故障；业务上自愈（本轮 `00:03:19 成功设置notice`、`00:03:21` 房间信息窗关闭成功）。
- **最小修复**：给重试探测使用不记 ERROR 的短轮询（`try_find_any`/带 `quiet` 标志），仅当 `attempts` 用尽仍未达标时才 ERROR；`until='gone'` 的超时按成功处理。
- **证据**
  ```
  1250-12-12 00:03:08 [D]wait_for_element_clickable:102 - Found clickable element: soul_webview
  1252:12-12 00:03:10 [E]wait_for_any_element:404 - wait_for_any_element: ['edit_notice_confirm'] 超时未找到任何元素: Message:
  1255-12-12 00:03:11 [D]wait_for_element_clickable:102 - Found clickable element: edit_notice_input
  1257-12-12 00:03:12 [D]wait_for_element_clickable:102 - Found clickable element: edit_notice_confirm
  ...
  1261-12-12 00:03:14 [W]wait_for_element_clickable:110 - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul
  1264:12-12 00:03:18 [E]wait_for_any_element:404 - wait_for_any_element: ['soul_webview'] 超时未找到任何元素: Message:
  1267-12-12 00:03:19 [I]_notice_after_success:192 - 成功设置notice: sorry, hello, excuse me
  ```

### 不进入修复清单的项（明确判定）

- **QQ 音乐歌单读取失败面**（`_read_playlist_items:87` 4×、`get_playlist_info:543` 1×）：属 run-18 验收契约里既定的已知表面（`/info` 播放模式未知 / 暂无活跃歌单），**不重开**，仅记录验证。
- **`react_to_page:548`、`_do_refresh_online_users:155`、`sweep:376`、`wait_for_element:55`、`wait_for_element_clickable:110`**：均见上表，**BENIGN**。
- **`05-38` 的 guard/flush 洪水**：**已修复（`2ae7de8`）**，当前构建 `guard=0`。

---

## 4. 建议的下一步

建议 Coordinator 生成的修复任务只做 **D1（首选）**，D2/D3 作为同一任务的低风险附带项：

1. **D1**
   - 将 `SEAT_CARD_TIMEOUT` 提升到 3–4s（或改成“先等名片容器，再取昵称”的两段式等待）。
   - 若名片仍在屏（`card_still_present()`）而昵称未取到，日志降为 WARNING；保留 ERROR 给真正打不开名片/异常。
   - 不改动 `inspect_occupant`/`read_occupant` 的对外签名。

2. **D2**
   - `send_message` 开头加 `is_interrupted()` 早返回（或由 MessageDispatch 统一拦截），消除暂停期假 ERROR。

3. **D3**
   - `click_until` 的重试探测改为静默短轮询；`until='gone'` 的超时按成功；仅重试耗尽时 ERROR。

**黑盒验收应观测到：**

- 连续 ≥30 分钟的真实房间扫描中，`[E]wait_for_any_element ['souler_name','user_name']` 计数显著下降（例如从当前约 60% 的 `Inspecting occupant` 失败降到 <10%），且 `[W]accompany_user ... No user name found` 同步下降；
- `[E]send_message:149 cannot find input box entry` 在 `!stop` 暂停期间**不再出现**（暂停期发送应静默跳过）；
- 公告编辑成功时**不再**出现 `[E]wait_for_any_element ['edit_notice_confirm']` / `['soul_webview']`，且 `_notice_after_success` 仍报成功；
- `UShareIPlay.log` 的 `[C]` 仍只剩良性运维事件，`[W]` 中歌单面数量不劣化。

---

## 5. 残余风险

1. **D1 是“慢渲染”还是“点头像根本没打开名片”无法仅凭日志区分**：本轮 `cardfail`=0 表明没有点击异常，但 `card_still_present()` 的兜底可能把“没打开”误判为“打开了”。若提高超时后 `[E]` 仍不降，说明是 `AvatarTapPolicy.STATE_ONLY` 的点击目标问题，需进一步看名片是否真的弹出。
2. **`/status` 端点非标准**（返回 `unknown command`，但 HTTP=200）：健康判断依赖进程 + 会话执行 + `200`；若后续 Appium 升级改变端口/基路径，需调整探测。
3. **远端工作树存在未提交改动 `M appium.sh`**（Tailscale 设备连接相关），部署基线并非纯 `f592c39`；本报告未改动它。若修复任务涉及 `appium.sh`，需先与远端现状对齐。
4. **歌单失败面无法从本轮日志证伪**：`_read_playlist_items` 与 `get_playlist_info` 仍偶发，`/info` 可能仍显示“播放模式: 未知 / 暂无活跃歌单”；本轮按契约不重开，但它仍是用户可见的残留风险。
5. **`emulator-5554` 与物理机同时在 adb 设备表**：若 Appium 会话意外绑定到模拟器，会出现与物理机不一致的行为；本轮会话明确使用物理机（`-s goldens-galaxy-note9...:5555`），暂未见误绑。
