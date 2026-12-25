# UShareIPlay run76 巡检报告

- **轮次**：run76（Run `run_85f2bfad49ca`，2026-12-25 09:11–09:22 CST）
- **远端构建**：`9922aa04d304d91ffe9bbe13a410ef649d21fb63`（`fix(appium): 连续重连失败指数退避与重复诊断日志去重 (#624)`，tag `v0.363.2`，PID `1367865`/`1367897`/`1367900`，起于 `2026-12-24 09:51:53 CST`）
- **判定**：**B（仅观察，不进入修复链）**
  - 触发条件①（周期性/轮询驱动 WARNING/ERROR）：**未命中** —— 段 A / 段 B / 段 C 均无周期性 WARNING/ERROR。
  - 触发条件②（Traceback 增长 / 当前构建新发 Traceback）：**未命中** —— `A/B/C` 均为 **`TB=0`**。
  - 触发条件③（可复现功能缺陷 / 服务行为异常）：**未命中** —— 双进程连续运行 23h 30m~24h，adb 双设备在线，`status.json` 处于 `InChatReady`，`ui_lock` 全量配平。
  - 触发条件④（open `ready-for-agent` issue）：**未命中** —— 当前仓库 0 open issue / 0 open PR。
  - 触发条件⑤（健康进程但行为异常）：**未命中** —— `timers_running: false` 为 `12-24 11:25:50` 操作者主动 `/timer` 停用所致。

---

## 1. 日志文件 ↔ 构建映射

| 日志文件 | 字节数 | 行数 | 时间范围 | 对应构建 / 归属 |
|---|---:|---:|---|---|
| `UShareIPlay_2026-12-24_09-49-18.log` | 669,242 | 8,476 | `12-23 21:29:37 .. 12-24 09:49:18` | **`3081bc5a`（PR #623，段 C-1，含 run75 故障窗 `12-24 05:49:12..09:17:43`）** |
| `UShareIPlay.log` | 594,391（快照 1）/ 600,788（快照 2） | 6,643 / 6,715 | `12-24 09:52:07 .. 12-25 09:19:36` | **`9922aa0`（PR #624，段 C，当前构建）** |

说明：已轮转文件 `UShareIPlay_2026-12-24_09-49-18.log` 覆盖段 C-1 全部及段 A 的 `09:11:00..09:49:18`；其早先的 `05:49..09:17` 故障窗已与段 C 严格分开统计，不计入修复后构建头上。

---

## 2. 三段日志与 `events.jsonl` 统计（截止快照 1 `2026-12-25 09:11:00`）

| 段 | 时间范围 | D | I | W | E | C | TB | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（24h）** | `12-24 09:11:00 .. 12-25 09:11:00` | 3,102 | 3,529 | 64 | 26 | 132 | **0** | 24h 全窗口（含故障窗尾段 `09:11..09:17`） |
| **段 B（增量）** | `12-24 09:28:00 .. 12-25 09:11:00` | 3,028 | 3,445 | 62 | 9 | 126 | **0** | 自 run75 末次快照 |
| **段 C-1（前一构建）** | `12-23 21:28:57 .. 12-24 09:49:18` | 1,916 | 2,390 | 72 | 514 | 81 | 2 | `3081bc5a` 全段（含 2 次 `05:49:12` swipe TB） |
| **└─ C-1 故障窗** | `12-24 05:49:12 .. 12-24 09:17:43` | 29 | 64 | 29 | 511 | 0 | 0 | run75 Appium 停机故障簇 |
| **└─ C-1 恢复后** | `12-24 09:17:44 .. 12-24 09:49:18` | 247 | 278 | 7 | 2 | 16 | 0 | 恢复后至切换前 |
| **段 C（当前构建）** | `12-24 09:51:53 .. 12-25 09:11:00` | 2,855 | 3,251 | **57** | **7** | 116 | **0** | `9922aa0`（PR #624，`v0.363.2`） |
| **`C_not_B`** | — | 0 | 0 | 0 | 0 | 0 | 0 | 段 C 完全是段 B 子集 |

快照 1→2 增量（`09:11:00..09:21:52`）：新增 `W=1`（`09:17:26 sweep:553`）、`E=0`、`C=1`（用户 `Tate` 进房）、`TB=0`。

### `events.jsonl` 流式统计（2 个显式目录，166,182 行 / 35.56 MB / 2.24s / maxrss 14.1 MB）

| 段 / 目录 | 行数 | 字节数 | INFO | WARNING | ERROR | 非 INFO 明细 |
|---|---:|---:|---:|---:|---:|---|
| **C (`20261224-095157-07728797`)** | 115,709 | 25,684,787 | 115,708 | **1** | **0** | `WARNING:driver.reinit.start: 1`（`12-25 00:18:42`，`!stop` 后 `attempt_index=2`，12.5s 成功） |
| **C-1 (`20261223-212900-1f3d8d2d`)** | 50,473 | 11,604,090 | 48,443 | 1,010 | 1,020 | `driver.reinit.error: 510`, `recovery.failed: 510`, `driver.reinit.start: 510`, `driver.request_timeout: 500`（合计 **2,030**，gap p50=`25.0s`, p90=`26.0s`） |

---

## 3. 签名聚合表与周期性 WARNING/ERROR 判定（段 C `W=57 / E=7` 逐条归因）

| 签名（数字→N） | 级别 | A (24h) | B | C-1 | C | 段 C 时间跨度 | 归因与周期性判定 |
|---|---|---:|---:|---:|---:|---|---|
| `wait_for_element_clickable:114 - close_button_N not found` | W | 11 | 11 | 8 | 9 | `12-24 14:09..12-25 04:38` | 事件驱动（用户资料卡/邀请弹窗关闭），非周期 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 8 | 8 | 9 | 6 | `12-24 15:05..12-25 04:38` | 事件驱动（用户进出座竞态），非周期 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 6 | 6 | 1 | 6 | `12-24 10:47..12-25 08:20` | 事件驱动（未知弹窗/页面兜底返回），非周期 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 5 | 4 | 4 | 4 | `12-24 13:32..12-25 08:23` | 事件驱动（聊天补漏锚点），非周期 |
| `wait_for_element_clickable:N - Clickable element input_box_entry:... not found` | W | 4 | 4 | 2 | 4 | `12-24 17:50..12-25 08:20` | 外部状态（派对关闭离房 2 次×重试 1 次），非周期 |
| `handle:N - Failed to find greet button` | W | 5 | 4 | 4 | 3 | `12-24 12:27..17:54` | 事件驱动（进房欢迎），非周期 |
| `avatar_card:690 - Seat N: tapping the avatar did not open a seat card within N.0s` | E | 3 | 3 | 0 | **3** | `12-24 10:47, 20:13, 21:39` | 孤立/事件驱动（点击头像未弹出卡片），非周期 |
| `_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | E | 2 | 2 | 1 | **2** | `12-24 14:08, 12-25 04:31` | 业务拒绝/状态同步（已在 10 号座），非周期 |
| `send_message:164 - cannot find input box entry after one retry` | W | 2 | 2 | 2 | 2 | `12-24 17:50, 12-25 08:20` | 同上（派对关闭导致），非周期 |
| `try_enter_existing_party:350 - 派对关闭了` | W | 2 | 2 | 1 | 2 | `12-24 17:50, 12-25 08:20` | 外部房间关闭，非周期 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 2 | 2 | 1 | 2 | `12-24 10:51, 20:14` | 事件驱动，非周期 |
| `ensure_synced_on_return:N - Room profile not grounded` | W | 2 | 2 | 0 | 2 | `12-24 17:50, 12-25 08:20` | 派对关闭重返伴生，非周期 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | 2 | 0 | 2 | `12-24 20:13, 21:39` | 事件驱动（被抽屉/弹窗遮挡），非周期 |
| `expand_rescan_and_collapse:N - Failed to expand seats for full rescan` | W | 2 | 2 | 0 | 2 | `12-24 20:13, 12-25 00:09` | 同上，非周期 |
| `expand_and_find_desks:435 - 座位面板按钮不在页面上...` | E | 1 | 1 | 1 | **1** | `12-25 00:09:33` | 孤立（`!stop` 恢复前后被遮挡），非周期 |
| `query_music:349 - failed to find search box` | E | 1 | 1 | 0 | **1** | `12-24 10:00:17` | 孤立（QQ 音乐首试未找到，`10:00:29` 重试成功！），非周期 |
| `_playlist_enter:1267` / `execute:264` / `execute:357` | W | 1 | 1 | 8/4/8 | 1+1+1 | `12-24 10:00:17` | 同上（首试失败重试成功），非周期 |
| `_classify` / `room_info_close` (×2) / `ensure_closed` / `_flush_row` | W | 5 | 5 | 5 | 5 | `12-24 17:52:15..22` | 外部限流（修改话题太频繁，1 分钟后自动重试），非周期 |
| `verify_focus_consistency:614` | W | 1 | 1 | 2 | 1 | `12-24 21:33:34` | 事件驱动（byte-identical 读取未重复扫），非周期 |
| `click_element_at:N - Element went stale before click` | W | 1 | 1 | 1 | 1 | `12-25 08:22:33` | 孤立（竞态跳过），非周期 |
| `_init_driver:474 - Appium 连接检测失败:` | E | **17** | **0** | **500** | **0** | 段 A 仅 `09:11:05..09:17:43`（恢复前） | **当前构建归零**（退避/去重分支未触发→未验证） |
| `_init_driver:492 - 初始化 Appium Remote Driver 失败:` | E | 0 | 0 | 10 | **0** | — | **当前构建归零** |

注：段 C `E=7` 明细与上表完全闭合（`avatar_card:690` ×3 + `_handle_occupied_seat:1306` ×2 + `expand_and_find_desks:435` ×1 + `query_music:349` ×1 = **7**）。

**周期性判定结论（已证实）**：段 C（`9922aa0`）及段 B（`12-24 09:28` 起）均**不存在**任何周期性/轮询驱动的 WARNING/ERROR。

---

## 4. 整点 Timer 与业务健康核对

- **`12-24 10:00 playlist_10`**（`/playlist 官方 R&B`）：首试 `10:00:17` QQ 音乐 `search_box` 超时，自动重试成功 → `10:01:00 Playback started: mode=playlist, requester=Timer`（房名 `助眠｜R&B`，话题 `尽享丝滑时刻`）。
- **`12-24 11:00 keyword_11`**（`/keyword run 欧美`）：准点触发 → `11:00:50 Playback started: mode=playlist, requester=Timer`（房名 `助眠｜漫步时刻`，话题 `享受独处的宁静美好`）。
- **`12-24 11:25:50`**：用户 `𝐎𝐫𝐞𝐨.！🍪` 执行静默 `/timer` 命令 → **`Timer manager stopped`**。
- **`12-24 12:00 ~ 12-25 09:00`（含 `12-24 16:00 radio_16`）**：**操作者停用（`timers_running: false`），不适用**。在 `12-24 21:36:01`、`12-25 00:08:43` 两次 `!stop` 解除暂停时，`_skip_expired_repeat_timers:175` 正常跳过积压并重排至次日（含 `radio_16 → 2026-12-25 16:00:00`）。
- **`ui_lock` 全量配平（逐文件核对，已证实）**：
  - `UShareIPlay_2026-12-24_09-49-18.log`：`chat_backfill 56/56`、`command 65/65`、`event 74/74`、`seat_auto_invite 28/28`、`seat_check 13/13`、`seat_expansion 22/22`、`seat_inspect 12/12`（全部 OK）。
  - `UShareIPlay.log`：`chat_backfill 119/119`、`command 76/76`、`event 92/92`、`seat_auto_invite 34/34`、`seat_check 8/8`、`seat_expansion 29/29`、`seat_inspect 6/6`（全部 OK）。
- **`_toggle` / 其他 D 级指标**：`play_mode_key drift=0`、`Online users count mismatch=12`（D，正常重试）、`room_name_in_dialog=14`（D）、`rescan_band_changed/FocusSeatObservation=16`（I，含段 C-1 尾段 4 次）。

---

## 5. 遗留项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run75-MUST-1** | PR #624 必修项：`_init_driver:474/492` 25s 刷屏 + 指数退避 | **本轮零复现；退避/去重分支未触发 → 未验证** | 段 C 23h 30m 内 `_init_driver=0`, `driver.reinit.error=0`, `recovery.failed=0`, `driver.request_timeout=0`；3 次 `!stop` 后重连均首试成功 |
| **run75-OBS-1** | `w1:p1` `appium.sh` 曾输出 `Terminated` | **本轮未复现** | Appium 连续运行超 24h，看门狗子进程 `1354252` 正常在跑 |
| **run75-OBS-2** | `12-24 16:00 radio_16` 自然触发验证（#621） | **未触发 / 未验证（操作者停用 timer）** | `11:25:50` `Timer manager stopped`；`21:36:01` 重排至 `2026-12-25 16:00:00` |
| **run75-OBS-3** | 座位身份冲突幽灵（`Chainer` `[1, 9]`） | **本轮未复现** | 段 A/C `ghost_conflict=0`（仅段 C-1 有旧样本） |
| **run75-OBS-4** | `keyword_21` QQ 音乐 `search_box`/`search_entry` 失败 | **部分复现（1 次，已自愈）** | `12-24 10:00:17 query_music:349` 超时，`10:00:29` 自动重试成功播放 |
| **run74-DEFER-2** | QQ 音乐「猜你喜欢」卡片 XML dump 未取 | **本轮不取** | 避免切前台打扰线上房间 |
| **run74-DEFER-3** | 其他电台（`daily`）副标题兜底与 `daily_topic` XPath | **未触发 / 未验证** | 段 A/C `daily_radio=0`（timer 已停用） |
| **run74-DEFER-4** | Soul UI 肉眼截图核对 | **未做**（可选人工确认） | 本阶段无截图动作 |
| **run73-DEFER-1** | `ctx_937dc57f5834` Orca `identity_unproven` 无法释放 | **未验证** | 本阶段不触碰 Orca 运行时 |
| **run74-N1 / N2** | 新进程（现为 `1367865/1367897/1367900`）events 与日志零 W/E/TB | **部分通过（TB=0, events E=0, 仅业务/环境 W/E）** | 段 C 日志 `W=57 E=7 TB=0`（均非周期），events `W=1 E=0` |
| **run69-P1** | `accompany_user` stale `userRoot` 退避重试 | **已复现 2 次（D 级正常退避）** | `12-25 00:09:14`、`00:09:28` `snapshot_desks:175` |
| **run69-P2** | `/radio radar` 超时 30s + 取证 | **未触发 / 未验证** | 段 A/C `Radar page did not become ready=0` |
| **AC-LIVE** | 资料卡关闭 / 公屏发送 / `Cannot seat` | **部分复现（事件/外部关闭）** | `cannot_seat=0`, `input_box_retry=2`（派对关闭） |
| **AC-CONTENTION** | 巡检脚本资源争用 | **遵守并量化** | 2 目录 / 35.56 MB / 2.24s / maxrss 14.1 MB |
| **AC-PROD** | 部署后运行态连续性 | **通过** | 连续运行 23h 30m，`Application stopped=0`, `logger 设置完成=2` |
| **D4 / M1 / W2** | `driver.request_timeout` / bounded_connection | **本轮未复现** | 段 C `driver.request_timeout=0`, `recovery.failed=0` |
| **M2 / M3 / W1** | #603 `NoneType` / #604 会话诊断 / 90s 超时 | **均未复现** | `NoneType=0`, `Read timed out=0`, `HTTPConnectionPool=0` |

---

## 6. GitHub issue 巡检（只读查询，2026-12-25 09:10 CST）

已重新执行三条查询，结果均为空：

```text
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open  → []
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                   → []
gh pr list   --repo forchain/UShareIPlay --state open                                               → []
```

- **本轮纳入开发计划的 issue 清单**：**无（为空）**，因此无 issue 需要关闭。

---

## 7. A/B 判定与下一轮关注点

**判定：B（仅观察，不进入修复链）**

### 下一轮关注点（非阻塞观察项）

1. **run75-MUST-1（PR #624 退避/去重）**：若未来发生真实 Appium 短暂断开，检查 `events.jsonl` 的 `driver.reinit.start` 间隔分布与重复诊断日志是否按预期退避去重。
2. **run75-OBS-2（`radio_16`）**：若操作者重新开启 Timer，验证 `16:00 radio_16` 自然触发时房名/话题是否拆分为 `听歌｜猜你喜欢` + `沉浸刷歌`。
3. **派对关闭恢复链**：`12-24 17:50` 与 `12-25 08:20` 两次派对关闭伴随 `ensure_synced_on_return` 未 ground，但均属外部房间关闭事件，继续观察频率。
4. **`query_music:349` 首试超时**：`12-24 10:00:17` 发生 1 次后重试成功，留意是否演变为高频。
