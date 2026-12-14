# run37 巡检报告（24h 日志复核 + issue 巡检 + #592 复核 + 修复链判定）

- 主控 task：`task_57b145b9ed47`；dispatch：`ctx_17e481fac037`；轮次：run37（2026-12-15 05:0x CST）。
- 时间基准：远端 `2026-12-15 05:05:22 CST`（24h 统计窗口终点；复检 `05:10:48 CST`）；远端健康取证见 [run37-health-report.md](./run37-health-report.md)。**本轮未做服务恢复**（开端及复检均健康）。
- 24h 窗口：**`12-14 05:05:22 → 12-15 05:05:22 CST`**（滚动 24h，按记录时间戳裁剪；`mtime` 过滤只读取近 25h 文件）。
- 当前构建 = **#591（`b86fb0eb`，squash 提交标题 `fix(run36): 补漏扫描按物理行剔除快照重叠，消除 GIFT_RECEIVE 同批重复 dispatch (#591)`）**，部署启动于 `12-15 03:57:02`，logger `03:57:14`，当前 `UShareIPlay.log` 段 `03:57:14 → 05:02:25`（窗口截点 `05:05:22`）。
- 历史构建：`#584`（`05-54-33` 段尾）、`#585`（`08-44-11`、`11-39-35` 段）、`#586`（`12-21-27`、`16-27-04`、`21-04-33` 段）、`#588`（`22-06-59`、`23-12-32`、`23-54-14`、`03-56-39` 段）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。
- 分档沿用【已证实】/【推断】/【未验证】。

> 关键背景：窗口内有 **4 次 P2 停机**（`08:44`、`12:21`、`16:27`、`22:06`，均为 Note9 `adbExec` 超时）、两次人工控制台停止（`23:12`、`23:54`）与一次构建部署切换（`03:56→03:57`，#588→#591）。当前构建 #591 自 `03:57:14` 起运行，W/E/TB 全 0（详见健康报告）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**12292**，D=5611 / I=6295 / **W=205 / E=32** / C=149，`Traceback`=**7** | 11 个 UShareIPlay 日志段（§2.1）；chat 日志 n=768（I=693 / C=75 / W=0 / E=0 / TB=0）。 |
| 段 B｜当前构建 #591（03:57:14→05:02:25） | n=**344**，D=107 / I=237 / **W=0 / E=0 / C=0 / TB=0** | 仅新 `UShareIPlay.log`；全段无 W/E/Traceback；`Application stopped`=0、暂停标记=0；复检 `05:10:48` 日志仍增长至 `05:09:42`。 |
| **周期性 WARNING** | **当前构建无周期性 WARNING；全窗口无时间/轮询驱动型周期签名** | #591 W/E=0；#588 的 W/E 全为扰动窗口聚集（21:54–00:22）与事件驱动瞬态（01:12–03:06）；#584 的整点 P4（03:00/04:00/05:00）已随窗口滚动移出（§2.3）。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | 全窗口（所有构建）`rejected by song protection`=0、`retrying (`=0；当前构建整点 Timer 04:00 keyword、05:00 keyword+playlist 均成功启动播放。无假 W，但拒绝分支未触发。 |
| **#589 回归** | **无回退证据；#591 修复在真机礼物事件上仍未实测** | 当前构建 #591 `Heat contribution received`=0、`chat_backfill`=0；窗口内 8 条 `Heat contribution` 全部在 #586（含 18:55 修复前的历史重复批：`+16666`×2 / `+99990`×2，即 #589 原证据）；无修复后新礼物事件（§3.1）。 |
| **#587 回归** | **未回退（#588 段 4 次重现；#591 段无 `next` 样本）** | #588 `21:15–21:35` 4 次 `正在添加…` 均先于 `play_next` 25–49s；#591 段 `正在添加`=0 / `play_next`=0；`b86fb0e` 未改 `next.py`（§3.2）。 |
| **#592（本轮唯一 open ready issue）** | **【已证实】代码路径仍在当前构建，纳入开发计划** | `gesture_handler.py:153-183`，兜底分支 `178-182`；远端 HEAD `b86fb0e` 未修；当前构建未触发 `chat_backfill` / 礼物事件，无新增生产证据（§4）。 |
| 停机 | **10 段服务中断，合计 20350s** | 4 次 P2（17533s）+ 部署/构建切换（307s）+ 人工控制台停止/重启（2510s）；`!stop` 暂停 653s（进程存活，不计停机）。 |
| **24h 可用性** | **≈76.45%**（严格口径 ≈76.9%） | 全部中断 20350s ≈ 5h39m10s；严格口径（>300s 且含 `Application stopped`+`logger 设置完成`）19970s ≈ 5h32m50s（§2.4）。 |
| issue 巡检 | **仅 `#592` 一条 open**（bug+ready-for-agent，assignee=forchain） | 三次 `gh issue list` 均只返回 #592；#589 CLOSED（`2026-12-14T19:54:49Z`）、#587 CLOSED（`2026-12-14T13:03:22Z`）。 |
| **修复链判定** | **建议进入修复链，范围仅 #592** | #592 是唯一 open ready-for-agent bug，根因代码仍在当前部署构建，热力值少记风险有功能影响；当前构建健康且无回归/周期 WARNING（§8）。 |

> 一句话：**当前构建 #591（`b86fb0e`）健康、无周期性 WARNING、无代码回归；#589/#587 修复未见回退，但 #589 修复后窗口内无真实礼物事件、真机端到端仍未命中；唯一 open ready issue #592（快照重叠文本兜底可能误删真实新行导致热力值少记）代码未修、仍在当前构建，建议进入修复链只修 #592。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断「修复保持 / 新问题」以**当前构建 #591（03:57:14 起）**为准，`#584/#585/#586/#588` 作对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback (most recent call last)` 即计 1。
- **chat.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不能据此推断发送延迟或断言用户行为。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成`；`!stop` 暂停（进程存活）不计停机。同时列出部署/构建切换与人工控制台停止等短时服务中断，单独归类。
- 健康报告已确认：`05:02:25→05:07:06` 的 281s 静默无 `Application stopped`/重启，不计停机。

---

## 2. 段 A｜24h 全窗口（`12-14 05:05:22 → 12-15 05:05:22`）

### 2.1 按文件分布（UShareIPlay 合计 12292 条）

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-14_05-54-33.log` | #584 | 29 | 3 | 26 | 0 | 0 | 0 | 0 | 05:06:45→05:54:33 |
| `UShareIPlay_2026-12-14_08-44-11.log` | #585 | 887 | 348 | 526 | 1 | 2 | 10 | 0 | 05:55:40→08:44:11 |
| `UShareIPlay_2026-12-14_11-39-35.log` | #585 | 611 | 235 | 372 | 0 | 0 | 4 | 0 | 10:10:04→11:39:35 |
| `UShareIPlay_2026-12-14_12-21-27.log` | #586 | 844 | 352 | 468 | 14 | 2 | 8 | 0 | 11:42:16→12:21:27 |
| `UShareIPlay_2026-12-14_16-27-04.log` | #586 | 1081 | 543 | 510 | 18 | 3 | 7 | 0 | 15:10:30→16:27:04 |
| `UShareIPlay_2026-12-14_21-04-33.log` | #586 | 4331 | 2201 | 2035 | 47 | 2 | 46 | 0 | 16:35:12→21:04:33 |
| `UShareIPlay_2026-12-14_22-06-59.log` | #588 | 769 | 341 | 420 | 4 | 2 | 2 | 0 | 21:05:17→22:06:59 |
| `UShareIPlay_2026-12-14_23-12-32.log` | #588 | 1254 | 607 | 589 | 28 | 4 | 26 | 2 | 22:36:08→23:12:32 |
| `UShareIPlay_2026-12-14_23-54-14.log` | #588 | 96 | 12 | 76 | 8 | 0 | 0 | 0 | 23:53:09→23:54:14 |
| `UShareIPlay_2026-12-15_03-56-39.log` | #588 | 2046 | 862 | 1036 | 85 | 17 | 46 | 5 | 23:55:27→03:56:39 |
| `UShareIPlay.log` | **#591** | 344 | 107 | 237 | 0 | 0 | 0 | 0 | 03:57:14→05:02:25 |
| **合计（全窗口）** | — | **12292** | **5611** | **6295** | **205** | **32** | **149** | **7** | — |

- 历史构建小计：#584/#585/#586 合计 n=7783，W=80 / E=9 / TB=0；#588 合计 n=4165，W=125 / E=23 / TB=7；当前构建 #591 n=**344**，W=0 / E=0 / TB=0。
- chat 日志窗口合计：n=**768**（I=693、C=75、W=0、E=0、TB=0）；10 个文件：`chat_2026-12-14_04-11-08.log`（窗口内 0 条）、`08-16-12`(26)、`11-34-16`(17)、`12-10-48`(24)、`16-16-02`(82)、`21-03-49`(295)、`21-56-09`(51)、`23-12-15`(113)、`chat_2026-12-15_03-43-42`(146)、`chat.log`(14)。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2，按次数排序）

| 签名（归一化，截断） | 级别 | 次数 | 首末 | 归属 / 定性 |
|---|---|---:|---|---|
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 22 | 11:57–00:22 | 导航兜底；全部集中在 22:37–00:22 扰动窗口，00:22:20 后无 |
| `wait_for_element_disappear:N - Element input_box did not disappear within N seconds` | W | 20 | 12:04–03:06 | 聊天窗收尾瞬态，事件驱动；#588 末次 03:06:34 |
| `ensure_chat_window_closed:N - Input box still visible after click outside …` | W | 20 | 12:04–03:06 | 与上者成对 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 16 | 15:43–00:14 | 消息列表滚动未命中，事件驱动 |
| `wait_for_element_clickable:N - Clickable element close_button_N:…/iv_close not found within N seconds` | W | 15 | 11:57–02:35 | 弹窗关闭按钮瞬态（末次 02:35:11） |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 12 | 11:57–02:34 | **座位时序瞬态（含 seat 10 末次 02:34:54）** |
| `send_message:N - cannot find input box entry, might be in loading` | E | 8 | 20:46–00:21 | 与 `input_box_entry` 成对 |
| `_init_driver:N - 初始化 Appium Remote Driver 失败:` | E | 8 | 08:44–22:06 | **4 个 P2 停机点，每点 2 次** |
| `wait_for_element_clickable:N - Clickable element input_box_entry:…/tvChat not found within N seconds` | W | 8 | 20:46–00:21 | 与上者成对 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 6 | 11:57–00:16 | 座位面板瞬态 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 6 | 19:26–00:11 | 座位面板瞬态 |
| `handle:N - Failed to find greet button` | W | 4 | 07:03–23:01 | 欢迎按钮瞬态 |
| `_sweep_packs:N - 福袋列表扫描达到 N 屏上限，结果可能不完整` | W | 4 | 20:09–23:09 | 扫描上限提示 |
| `_perform_swipe:N - Error performing swipe: Traceback …` | E | 4 | 23:04–00:10 | #588 `InvalidElementStateException`（W3C actions），事件驱动 |
| `wait_for_element_clickable:N - Clickable element party_hall_entry:… not found within N seconds` | W | 4 | 23:53–23:54 | 仅 23:53–23:54 房间重建窗口 |
| `enter_party_hall_from_home:N - 未找到派对大厅入口` | W | 4 | 23:53–23:54 | 与上者成对 |
| `try_enter_existing_party:N - 派对关闭了` | W | 3 | 20:47–00:03 | 自愈 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 3 | 22:37–00:17 | 在线抽屉瞬态 |
| `wait_for_element_clickable/N - … message_list:… not found within N seconds` | W | 3 | 22:41–00:16 | 聊天页未就绪瞬态 |
| `scroll_container_until_element:N - 容器未找到: message_list` | W | 3 | 22:41–00:16 | 与上者成对 |
| `wait_for_element_clickable/N - … room_topic:… not found within N seconds` / `switch_and_click … room_topic` / `ensure_open … 'room_topic' failed` | W/E/W | 3/3/3 | 23:56–00:10 | 房间信息入口瞬态，三签名成对 |
| `_classify … Update topic too frequently`、`room_info_close` 相关（W×2×4）、`_flush_row … update topic too frequently`、`ensure_synced_on_return …`、`_flush_row … Failed to find room topic` | W | 2 各 | 20:51–00:10 | 房间信息/主题瞬态 |
| `verify_current_room:N - Room ID mismatch detected … Exiting room and recreating party...` | W | 2 | 00:03:06–00:03:24 | 房间 ID 不符（`FM13515566` vs 期望 `FM18633292`），自愈重建 |
| `leave_and_recreate_party:N - Leaving unexpected/unauthorized room …` | W | 2 | 00:03:06–00:03:24 | 与上者成对 |
| `expand_rescan_and_collapse:N - Error … Traceback` | E | 2 | 00:10:06–00:11:15 | #588 `StaleElementReferenceException`，事件驱动 |
| 其余单次 W/E 签名（30 条） | 混合 | 1 次/条 | — | 不逐条列出 |

- 单次关键项：`12-14 15:24:53 [E] avatar_card: Seat N: tapping the avatar did not open a seat card`、`15:55:41 [W] verify_focus_consistency`、`19:26:01 [E] expand_and_find_desks`、`22:41:02 [W] Stale element reference for collapse_seats`、`23:55:51 [W] Failed to seat owner`、`00:03:09 [E] send_message cannot find input box`、`00:08:35 [E] _handle_occupied_seat: Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`、`00:13:55 [E] click_element_at: StaleElementReferenceException`、`00:16:31 [E] wait_for_any_element … 超时未找到任何元素`。

### 2.2.1 当前构建 #591 与 #588 分段细节

**当前构建 #591（`UShareIPlay.log`，03:57:14→05:02:25）**：

| 项 | 计数值 |
|---|---:|
| 记录 | 344 |
| D / I / W / E / C | 107 / 237 / **0 / 0** / 0 |
| Traceback | **0** |
| `Application stopped` / `toggle_paused` / `paused by !stop` | 0 / 0 / 0 |
| `Room verified at startup` | 1（03:57:14 启动后） |
| `Own message skipped` | 4（标题更新等自身消息正常抑制） |
| 早晨 Timer 执行 | 04:00:02 `keyword_4` → 04:00:49 `Playback started: mode=singer, requester=Timer`；05:00:01 `keyword_5` → 05:00:17 playlist tab → 05:00:41 `Playback started: mode=playlist, requester=Timer`；均无失败/重试 |

**#588 的 W/E 在 `00:22:20` 之后仅剩 10 条事件驱动 W（无 E、无 TB）**：

```text
12-15 01:12:47/48 input_box did not disappear / ensure_chat_window_closed (×2)
12-15 01:56:13    input_box did not disappear / ensure_chat_window_closed (×2)
12-15 02:34:54    [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 02:35:11    [W]wait_for_element_clickable:114 - close_button_1 … not found within 1.5 seconds
12-15 02:36:07/08 input_box did not disappear / ensure_chat_window_closed (×2)
12-15 03:06:34/35 input_box did not disappear / ensure_chat_window_closed (×2)
```

- 当前构建 **TB=0**；#588 的 TB=7 全在 `23:04–00:13`（4 `InvalidElementStateException` + 3 `StaleElementReferenceException`），`00:13:55` 之后无 E/TB。判定为**事件驱动 UI 噪声、已自愈**，非周期缺陷。
- #588 全段（含新增 `03-56-39` 尾段）W=125 / E=23 / TB=7；`00:22:20` 后无连续重复签名，无固定间隔/整点重复。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #591 是否存在周期性 WARNING | **否【已证实】** | #591 全段 W=0 / E=0 / TB=0（344 条记录）。 |
| 全窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | #588 W/E 分两类：①`21:54–00:22` 房间重建/`!stop` 扰动窗口聚集（`react_to_page`、`input_box`/`ensure_chat_window_closed`、`close_button_1`、`_toggle`、`sweep`、`_handle_occupied_seat` 等）；②`00:22` 后零散事件驱动单次/成对（01:12、01:56、02:34–02:36、03:06）。无固定间隔、无整点重复。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | 当前构建：04:00 `keyword_4` 成功（04:00:49 播放启动）；05:00 `keyword_5` + `playlist` 成功（05:00:41 播放启动）；全段无 `retrying (`、无 `rejected by song protection`。 |
| 旧构建 #584 的 P4 整点 WARNING | **已滚出当前 24h 窗口，窗口内无命中** | run36 引用的 #584 `03:00/04:00/05:00 retrying` 发生在 05:05:22 之前；本轮窗口内所有构建 `rejected by song protection`=0、`retrying (`=0。 |
| 近似定周期但非周期缺陷 | `party_hall_entry` / `enter_party_hall_from_home` ×4（23:53:28/43/58、23:54:12，约 15s 间隔） | 23:53:09 启动后找不到派对大厅入口的有界重试窗口，23:54:14 人工控制台停止后消失；非持续周期告警。 |
| P4 / AC-PROD 状态 | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retrying (`=0；无假 W 只能作旁证，拒绝分支未触发。 |

### 2.4 停机时间线与 24h 可用性

| # | 起（最后记录/stop） | 止（logger 设置完成/首记录） | 时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-14 05:54:33 | 05:55:40 | 67s | #584→#585 部署重启 | `Application stopped` 05:54:33；`logger 设置完成` 05:55:40 |
| 2 | 12-14 08:44:11 | 10:10:04 | 5153s | **P2**：Note9 `adbExec` 超时 → Appium 退出 | `_init_driver` 08:44:08/10 ×2；`Application stopped` 08:44:11 |
| 3 | 12-14 11:39:35 | 11:42:16 | 161s | #585→#586 构建切换【推断：部署停止】 | 该文件末条 11:39:35；无 `Application stopped`（记录断档），下一段 `logger 设置完成` 11:42:16 |
| 4 | 12-14 12:21:27 | 15:10:30 | 10143s | **P2**：同签名 | `_init_driver` 12:21:24/26 ×2；`Application stopped` 12:21:27 |
| 5 | 12-14 16:27:04 | 16:35:12 | 488s | **P2**：同签名 | `_init_driver` 16:27:02/03 ×2；`Application stopped` 16:27:04 |
| 6 | 12-14 21:04:33 | 21:05:17 | 44s | #586→#588 部署（run35 squash 合并后部署） | `Application stopped` 21:04:33；新进程/logger 21:05:17 |
| 7 | 12-14 22:06:59 | 22:36:08 | 1749s | **P2**：Note9 `getprop` `adbExec` 60000ms 超时 → RemoteDisconnected → Appium 退出；Appium 于 22:35:47 重启 | `_init_driver` 22:06:56/58；`Application stopped` 22:06:59；`ps` Appium 起于 22:35:47；`logger 设置完成` 22:36:08 |
| 8 | 12-14 23:12:32 | 23:53:09 | 2437s | 人工控制台停止（`Entering console mode…` → 停止监控）【推断：人工操作】 | `start_monitoring:367/370`、`stop:407` 23:12:32；下一 run `logger 设置完成` 23:53:09 |
| 9 | 12-14 23:54:14 | 23:55:27 | 73s | 人工控制台停止/重启（同上，运行仅 ~65s） | `start_monitoring:367/370`、`stop:407` 23:54:14；`logger 设置完成` 23:55:27 |
| 10 | 12-15 03:56:39 | 03:57:14 | 35s | #588→#591 部署切换（run36 修复 b86fb0e 部署） | 旧日志归档 `03-56-39`；`Application stopped` 03:56:39；新进程 `ps` 03:57:02；`logger 设置完成` 03:57:14 |

- 分类合计：**P2 = 5153 + 10143 + 488 + 1749 = 17533s**（4 次）；部署/构建切换 = 67 + 161 + 44 + 35 = **307s**；人工控制台停止/重启 = 2437 + 73 = **2510s**。
- **全部服务中断 = 17533 + 307 + 2510 = 20350s ≈ 5h39m10s（占 24h 23.55%）→ 可用性 ≈ 76.45%**（在线 18h20m50s）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`）：P2 4 次 17533s + `23:12:32→23:53:09` 2437s = **19970s ≈ 5h32m50s → 可用性 ≈ 76.9%**；短时停止合计 380s（67+161+44+73+35）。
- **`!stop` 暂停（进程存活，不计停机）**：`22:47:24–22:48:18`（54s）、`23:56:08–23:56:10`（2s）、`23:57:54–23:58:40`（46s）、`23:58:59–00:02:56`（237s）、`00:11:11–00:12:43`（92s）、`00:14:54–00:16:01`（67s）、`00:18:35–00:20:23`（108s）、`00:22:25–00:23:12`（47s），合计 **653s**（所有暂停后均 `paused: False` 恢复；当前构建无暂停残留）。
- 多于 300s 的非停机静默间隔（无 `Application stopped`、进程存活）：`06:17–06:24`(385s)、`06:24–06:29`(322s)、`06:35–06:40`(307s)、`06:46–06:52`(372s)、`07:15–07:21`(405s)、`07:32–07:37`(327s)、`08:16–08:22`(390s)、`10:24–10:32`(500s)、`16:49–16:55`(370s)、`02:04–02:09`(342s)、`03:15–03:21`(317s)、`03:24–03:31`(406s)、`03:39–03:46`(389s)，属事件驱动无记录，不计停机。
- 对比 run36：窗口前滚约 2h54m，P2 4 次与人工控制台停止 2510s 仍在窗口内；新增第 10 段 `#588→#591` 部署中断 35s；可用性由 run36 ≈76.5% 略降至 ≈76.45%。

#### 22:06 停机原始证据（`UShareIPlay_2026-12-14_22-06-59.log`，与 run36 一致）

```text
12-14 22:06:56 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): ... Original error: Error getting device platform version. Original error: Error executing adbExec. Original error: '
Command '/home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net\:5555 shell getprop ro.build.version.release' timed out after 60000ms'. ...
12-14 22:06:58 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
[网络连接诊断] ... ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))
12-14 22:06:59 [I]stop:407 - Application stopped
```

- 与 `08:44`、`12:21`、`16:27` 完全同签名（Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 → `_init_driver` 失败 → `Application stopped`）。**非代码回归，属外部设备/adb 链路**。

#### 23:12 / 23:54 人工控制台停止原始证据

```text
12-14 23:12:32 [I]start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...
12-14 23:12:32 [I]start_monitoring:370 - Stopping the monitoring...
12-14 23:12:32 [I]stop:407 - Application stopped
12-14 23:54:14 [I]start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...
12-14 23:54:14 [I]start_monitoring:370 - Stopping the monitoring...
12-14 23:54:14 [I]stop:407 - Application stopped
```

- 23:53:09 启动的短 run 在 `23:53:10→23:54:12` 反复 `未找到派对大厅入口`（×4），随后于 23:54:14 被控制台停止；23:55:27 新 run 启动后房间验证恢复。**属人工干预/房间重建操作，非代码缺陷。**

---

## 3. 当前构建 #591 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | 当前 run 自 `03:57:14` 连续运行 ~1h08m（至首轮 05:05:22；复检 05:10:48 仍健康），无重启；`Application stopped`=0、暂停标记=0；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **P4 / AC-PROD** | 全窗口 `rejected by song protection`=0、`retrying (`=0；#591 整点 04:00/05:00 Timer 均成功（§2.2.1） | 无假 W；拒绝分支未触发 → **仍未验证** |
| **#589 回归** | 见 §3.1：A=8 条 `Heat contribution received` 全在 #586（其中 18:55 批次为修复前重复），#591 B=0 | 无回退证据；修复后真机礼物事件未命中 |
| **#587 回归** | 见 §3.2：#588 段 4 次确认先于 `play_next`（25–49s）；#591 段无 `next` 样本；`b86fb0e` 未改 `next.py` | 未回退 |
| **#592 当前构建** | `gesture_handler.py:153-183` 兜底仍在部署代码 `b86fb0e`；#591 段 `chat_backfill`=0、无礼物事件，未见误删新行生产样本 | 待修（§4） |
| 错误面 | #591 段 W=0 / E=0 / TB=0 | 通过 |
| P3 在线人数不一致 | `Online users count mismatch` A=37 全 D 级（B=0），W=0 | 通过（保持 D 级） |
| run24 `room_name_in_dialog` | A=36（B=3）均 D/I 级；窗口内无 `room_name_in_dialog not found` W | 通过（保持 D 级） |
| `play_mode_key` | A=8（B=1）仅 INFO 自愈（如 04:00:33 `play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`），无 drift 告警 | 通过 |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 房间校验/重建 | #588 `00:03:06/24` Room ID mismatch（`FM13515566` vs `FM18633292`）→ `leave_and_recreate_party` → 自愈；当前构建 `Room verified at startup`=1、无 mismatch | 事件驱动、自愈成功（观察项） |
| seat 9/10 相关 | #588 `00:08:35 [E] Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` + `No occupant for seat N`（末次 02:34:54 seat 10）；#591 0 | 事件驱动、观察项 |

### 3.1 #589 复核（当前构建无新样本）

窗口内全部 8 条 `Heat contribution received`（全在 #586 构建）：

```text
12-14 11:57:55 +4276  (Joyer, cumulative_heat=129278)  单次正常
12-14 18:53:46 +58888 (喜欢宫百万, cumulative_heat=58888)  单次正常
12-14 18:55:42 +16666 (75554)   ← 同一批
12-14 18:55:42 +16666 (92220)   ← 重复（#589 历史证据）
12-14 18:55:42 +9999  (102219)
12-14 18:55:42 +99990 (202209)
12-14 18:55:42 +99990 (302199)  ← 重复（#589 历史证据）
12-14 18:56:13 +30222 (332421)  单次正常
```

- 18:55:42 批次即 run36 #589 报告中的**修复前**证据（#586，PR #591 之前），仍处于当前 24h 窗口内；**不是 #591 的回归**。`chat_2026-12-14_21-03-49.log` 同批 `+16666`/`+99990` 重复行仍在。
- 当前构建 #591：#591 段 `Heat contribution received`=0、`handle_gift_receive`=0、`cumulative_heat`=0、`chat_backfill`=0；#588 段（含 `03-56-39`）同样 0。**结论：未见 #589 回退；但 #591 修复后也没有真实礼物事件可供复测，AC-E2E 真机验证仍未命中。**
- 代码核实：`b86fb0e` 仍为当前远端 HEAD；`message_manager.py` 的补漏扫描注释与 `gesture_handler.py` 的物理行剔除均在（`git show b86fb0e --stat`）；#589 已 CLOSED（`2026-12-14T19:54:49Z`）。

### 3.2 #587 复核（未回退）

`#588` 段（含 #587 修复）4 次 `next` 受理确认均先于 `play_next`：

| 受理确认 `正在添加…` | `play_next` 点击 | 领先 |
|---|---|---|
| 21:15:10 | 21:15:59 | 49s |
| 21:16:21 | 21:17:06 | 45s |
| 21:24:30 | 21:24:57 | 27s |
| 21:35:09 | 21:35:34 | 25s |

- #591 段 `正在添加`=0、`Clicked next button`=0（窗口内无真实 `:next` 用户事件）；`b86fb0e` 未改 `next.py` 或受理确认路径，**无回退证据**。
- run35 部署遗留的「真机 #587 端到端时延 deferred」沿用 run36 结论：已由 #588 生产日志 4 次验证，可视为已验证。

---

## 4. issue #592 复核（本轮唯一 open ready-for-agent，必纳入）

### 4.1 issue 元数据

- `#592`：`[BUG] 快照重叠按文本匹配仍可能误删真实新行（AC-RESIDUAL），热力值存在少记风险`；`state=OPEN`；labels=`bug, ready-for-agent`；assignee=`forchain`；createdAt=`2026-12-14T20:02:03Z`；comments=0；https://github.com/forchain/UShareIPlay/issues/592 。
- run36 已记录：`#589` 已修复并关闭（PR #591 squash = `b86fb0e`）；`#592` 是黑盒验收 AC-RESIDUAL 新立的残余边界，不是 #589 未完成部分。

### 4.2 代码复核（【已证实】根因仍在当前部署代码）

- 远端 HEAD = `b86fb0e`；本地 HEAD `07867f4`（仅在其后追加 docs 提交），`gesture_handler.py` 最后一次改动就是 `b86fb0e`。
- 根因位置：
  - `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:153-183` `_rows_new_in_snapshot`：严格边界匹配 `172-177`；**兜底分支 `178-182`**（down/right 从右向左找 `previous[:size]` 并删除 `current[start:start+size]`）。
  - `gesture_handler.py:248-254` `append_snapshot` 在每次快照调用该 helper；补漏路径 `message_manager.py:612-621` 以 `direction='down', bidirectional=False` 调用 `scroll_container_until_element`，返回前 `gesture_handler.py:325` 对 down/right 做 `_reversed_if_needed`。
- 缺陷本质：兜底仅靠**文本内容身份**判断旧重叠；`#592` 探针 `previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]`（尾部 `[A,B,C]` 为真实新滚入行）会命中 `start=2` 的 `[A,B,C]` 并删除，observed `['LIVE','E','D','C','B','A']`；端到端 down 窗口热力值观测 `38987` vs 期望 `74540`（**少记 35553 = G1+G2+G3**）。这是与 #589「多记」相反的少记方向。
- 现有测试已把文本兜底当作预期行为固化：`tests/test_backfill_gift_receive_dedup.py:205-209` `test_down_live_message_at_tail_keeps_shifted_overlap_deduped`（`previous=[A,B]`, `current=[ANCHOR,A,B,live]` → 期望剔除 A/B）与 `326-353` `test_fallback_prefers_tailmost_match_over_head_repeat`；二者与 #592 形状在纯文本下不可区分，说明仅靠调整文本启发式无法根治。

### 4.3 当前构建是否命中

- #591 段 `chat_backfill`=0、`_scan_missed_history`=0、`Heat contribution received`=0、`GIFT_RECEIVE`=0；`chat.log` 仅游乐场公告与自身标题/主题更新，无礼物事件。
- **本轮无新增生产复现证据；但 #592 的实现缺陷与 run36 验收探针证据仍然有效，且代码路径完整留在当前部署构建中。**

---

## 5. 上一轮遗留观察项逐条结论

| 编号 | 遗留项 | 本轮结论与证据 | 是否进入修复链 |
|---|---|---|---|
| **#592** | 快照重叠文本兜底误删真实新行 → 热力值少记 | **【已证实】代码仍在 `gesture_handler.py:153-183`（兜底 178-182），运行于远端 `b86fb0e`；本轮无新生产样本（#591 无 backfill/礼物）** | **是（本轮唯一修复项）** |
| AC-PROD / P4 | #585 非歌单拥有者 + Timer 整点 playlist 拒绝窗口 | **仍未验证**：窗口内 `rejected by song protection`=0、`retrying (`=0；当前构建 04:00/05:00 Timer 成功且无 W | 否 |
| P2 | Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 | **4 次（08:44 5153s / 12:21 10143s / 16:27 488s / 22:06 1749s），合计 17533s；22:06 后无新增；属外部链路，非业务代码** | 否（运维/设备侧） |
| #589 回归 | #591 修复后同批 `GIFT_RECEIVE` 是否重复 dispatch | **无回退证据；修复后未触发真实礼物事件**（#591 B=0；窗口 18:55 重复批是 #586 修复前历史证据，多计 116656） | 否（需真机事件补验 AC-E2E） |
| #587 回归 | 受理确认先于 `play_next` | **【已证实】未回退**：`#588` 21:15–21:35 四次早 25–49s（§3.2）；#591 无新样本 | 否 |
| `:next` 同批重复执行 | run36 §5 `21:14:50/52` 同命令执行两次 | **未复现**：窗口内仍只有 run36 记录的 21:14:50/52 这一次；其余 `Natural language resolution` 无同秒重复；#591 0 条 NL 命令。**根因仍未确认**（用户连发 vs 扫描重扫） | 否（观察/待 triage） |
| AC-E2E 真机 | #589/#592 真机礼物会话验证 | **仍未命中**：当前构建无礼物事件、无 `chat_backfill`；顺延 | 否（验证项） |
| N4 | Appium 失效重试只写 stdout、停机日志静默 | 窗口内 `Service unavailable`=0；`retry in`=6 全为 `_flush_row` 房间主题/notice 消息（非 Appium 重试）；4 次 P2 停机期间主日志静默与上轮一致 | 否（观察） |
| O15 | P2 后密集重试 | 窗口内 `_init_driver` 每个 P2 2 次（共 8 次），无 35× 密集重试 | 否（观察） |
| O16 | Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 否（观察） |
| O17 | `C-c` 卡 `threading._shutdown` | 03:56 部署再次复现（run36 部署报告 §3.2：ctrl+c 后需 `kill -TERM`）；窗口内无新 SIGINT 样本 | 否（观察） |
| N2 | 无守护（systemd/crontab） | 未复查；4 次 P2 恢复 + 1 次部署均人工，沿用运维风险 | 否（观察） |
| P3 / run24 / `play_mode_key` / #576 / #577 | 旧观察项 | P3 全 D 级（37，W=0）；run24 无 W（D/I=36）；`play_mode_key` 仅 INFO 自愈（8）；#576/#577 0 命中 | 否（保持） |

---

## 6. issue 巡检结果（只读）

### 6.1 过程与账号

- `gh auth status`：当前 active 账号 `OutlierChainer`；`forchain` 已登录（inactive）。本轮全部只读查询，**未切换账号**。

### 6.2 查询结果

| 查询 | 结果 |
|---|---|
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open` | **仅 `#592`**（`[BUG] 快照重叠按文本匹配仍可能误删真实新行（AC-RESIDUAL），热力值存在少记风险`，labels=`bug, ready-for-agent`，createdAt=`2026-12-14T20:02:03Z`） |
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --state open` | **仅 `#592`** |
| `gh issue list --repo forchain/UShareIPlay --state open` | **仅 `#592`**（无其它 open issue） |
| `gh issue view 592 --json …` | `state=OPEN`，`assignees=[forchain]`，`labels=[bug, ready-for-agent]`，url https://github.com/forchain/UShareIPlay/issues/592 ，comments=0 |
| `gh issue view 589 --json state,closedAt` | `CLOSED`，`closedAt=2026-12-14T19:54:49Z`（PR #591 自动关闭） |
| `gh issue view 587 --json state,closedAt` | `CLOSED`，`closedAt=2026-12-14T13:03:22Z` |

### 6.3 结论

- **本轮纳入开发计划的 issue 清单：`#592`（且仅此一条）**。
  - 原因：唯一 open 且带 `bug` + `ready-for-agent`、assignee=`forchain` 的 issue；根因代码仍在部署构建中；存在热力值少记的功能影响；run36 已给出探针与端到端证据。
- 本轮**未关闭、未修改、未新建任何 issue**。

---

## 7. 问题分级清单与「本轮不修」清单

### 7.1 问题分级

**P0/P1（本轮必修代码问题）**
- **#592**：`gesture_handler.py:153-183` 快照重叠兜底按文本匹配，`down/right` 扫描在“尾部真实新行重复上一屏头段且无真正边界重叠”时误删真实新行 → 热力值/礼物/消息少记（AC-RESIDUAL）。代码未修，仍在远端 `b86fb0e`。

**P2（外部链路/外部设备，非业务代码）**
- **Note9 `adbExec` 超时导致 Appium 退出 ×4**：`08:44`（5153s）、`12:21`（10143s）、`16:27`（488s）、`22:06`（1749s）；均为 `goldens-galaxy-note9…:5555 shell getprop ro.build.version.release timed out after 60000ms` → `_init_driver` 失败 → `Application stopped`。根因在外部 Note9/adb/Tailscale 链路；恢复靠人工/运维重启 Appium + SharePlay（N2 无守护，沿用 run35/run36 结论，本轮未复查 systemd/crontab）。

**P3（观察 / 建议修 / 待 triage）**
- **`:next` 同批重复执行观察**：仅 run36 的 `21:14:50/52` 一次，本轮无新增复现；根因未确认（用户连发 vs 扫描重扫）；待协调者 triage，不阻塞 #592。
- **#588 UI Traceback=7**：`_perform_swipe` `InvalidElementStateException`×4、`expand_rescan_and_collapse` `StaleElementReferenceException`×2、`click_element_at` `StaleElementReferenceException`×1，全在 `23:04–00:13` 房间重建/`!stop` 扰动窗口，`00:13:55` 后无复发；#591 段 0 → 观察，不修。
- **房间重建/自愈事件**：`00:03:06/24` Room ID mismatch（`FM13515566` vs `FM18633292`）→ `leave_and_recreate_party` → 自愈；`23:55–00:10` `room_topic`/`ensure_synced_on_return`/`_flush_row` 瞬态随之自愈 → 观察。
- **seat 9/10 瞬时**：`No occupant for seat 10`（02:34:54 末次）+ `Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`（00:08:35）；事件驱动、自愈 → 观察。
- **O18 回声/重复落盘**：`Own message skipped` 正常抑制（A=143、B=4）；窗口 chat 日志仍见 00:21:48 `Chainer送给Macaron` 同秒重复原始行（未带热力值公告） → 观察。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | P2 停机期间主日志静默；`Service unavailable`=0，`retry in` 6 条均为 `_flush_row` | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / 退出 | 03:56 部署复现（ctrl+c 卡 `threading._shutdown`，`kill -TERM` 兜底）；本轮巡检未触发 | 观察 |
| O15 P2 失败后密集重试 | `_init_driver` 每 P2 2 次（共 8），无密集重试 | 观察 |
| N2 无守护 | 未复查；4 次 P2 + 1 次部署恢复均人工 | 观察（运维风险） |
| P3 在线人数不一致 | `Online users count mismatch` 全 D 级（37），W=0 | 保持 |
| run24 `room_name_in_dialog` | 全 D/I 级（36），无 `not found` W | 保持 |
| `play_mode_key` | 仅 INFO 自愈 `unknown -> random`（8） | 保持 |
| #576 / #577 | 0 次 | 保持 |

**已修复保持**
- **#591 / #589**：修复已部署（`b86fb0e`），当前构建运行中；但修复后窗口无真实礼物事件，`#589` 的“同批重复”未在 #591 上实测，AC-E2E 顺延（无回退证据）。
- **#587**：`#588` 段 4 次受理确认先于 `play_next`，未回退。
- **#585 / #584（P4 歌单保护）**：窗口内 `rejected by song protection`=0、`retrying (`=0；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 7.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 4 次 P2 Appium/设备链路停机 | **不修代码** | 根因在外部 Note9 `adbExec`/getprop 60s 超时 + Appium 退出；非业务周期缺陷；需运维/设备侧处理（N2/O15/O16） |
| 23:12 / 23:54 人工控制台停止与 23:53 `party_hall_entry` 缺失 | **不修代码** | 人工干预/房间重建窗口；重启后已自愈 |
| #588 UI Traceback=7（`InvalidElementStateException` / `StaleElementReferenceException`） | **不修（观察）** | 事件驱动、集中在 23:04–00:13 扰动窗口、00:13:55 后无复发、已自愈；#591 段 0 |
| 00:03 房间 ID 不符与重建 | **不修** | 自愈流程成功 |
| `!stop` 暂停 653s | **不修** | 操作者控制台行为，进程存活，不计停机 |
| `:next` 同批执行两次 | **本轮不修（观察/待 triage）** | 本轮未复现；根因（用户连发 vs 扫描重发）未确认；若需修复必须保留合法连发，按物理行去重 |
| seat 9/10 瞬态、`ensure_synced_on_return`、`_flush_row`、`room_topic` | **不修（观察）** | 事件驱动、自愈，非周期告警 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #592 | **本轮巡检阶段不改代码；建议纳入下一阶段修复链** | 见 §8；本阶段按任务约束只读、不修代码 |

---

## 8. 修复链判定与给下一阶段的修复指令

### 8.1 判定：**建议进入修复链（范围：仅 #592）**

理由：
1. **#592 是唯一 open 且 `bug` + `ready-for-agent` 的 issue**；根因代码完整留在当前部署构建 `b86fb0e`（`gesture_handler.py:153-183` 兜底分支 `178-182`）；热力值少记有真实功能影响（run36 验收探针：期望 74540、观测 38987，少记 35553）。
2. **无其它已证实的代码回归/周期性 WARNING 需要本轮修复**；当前构建 #591 W/E/TB=0、#587/#589 未见回退；P2 为外部链路（不修代码）；`:next` 重复观察本轮未复现且待 triage。
3. 若协调者决定本轮不进入修复链，也无需回滚/干预：当前构建健康。

### 8.2 给下一阶段修复 worker 的指令（#592）

- **现象（issue 原证据）**：`down/right` 扫描、严格边界匹配不命中时，`_rows_new_in_snapshot` 的兜底按文本从右向左找 `previous[:size]` 并删除 `current[start:start+size]`。探针 `previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]`（尾部 `[A,B,C]` 为真实新滚入行）→ 返回 `['LIVE','E','D','C','B','A']`，尾部真实新行被删；端到端 down：上一屏 `[G1=+16666, G2=+9999, G3=+8888, D]`，当前屏 `[G4=+2222, G5=+1212, ANCHOR, G1, G2, G3, LIVE]`，尾部 `G1/G2/G3` 为真实新滚入礼物公告 → 热力值观测 **38987 vs 期望 74540（少记 35553 = G1+G2+G3）**，G1/G2/G3 critical 各 1 次而非 2 次。
- **根因（文件:行，当前 HEAD `07867f4` / 远端 `b86fb0e`）**：
  - `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:153-183` `_rows_new_in_snapshot`：边界匹配 `172-177`；**兜底分支 `178-182`**（文本内容身份，无物理行身份）。
  - `gesture_handler.py:248-254` `append_snapshot`（第 `251` 行调用 helper）；`scroll_container_until_element` 的补漏调用方为 `src/ushareiplay/adapters/inbound/runtime/message_manager.py:612-621`（`direction='down', bidirectional=False`）；down/right 返回前 `gesture_handler.py:325` `_reversed_if_needed`。
  - 共享 helper 的其他调用方（改动接口时需同步）：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:489`、`qq_music_ui_driver.py:1039`、`qq_music_ui_driver.py:1621`。
- **最小修复方向**：
  1. **不要只改文本启发式**：`previous=[A,B]`, `current=[ANCHOR,A,B,live]`（旧重叠被底部新消息挤离边界，应剔除 A/B）与 #592 的 `previous=[A,B,C]`, `current=[D,E,A,B,C,LIVE]`（尾部 A/B/C 是真实新行）在纯文本下不可区分（现有 `test_down_live_message_at_tail_keeps_shifted_overlap_deduped` 把前者固化为预期）。必须引入**物理行身份**。
  2. 在 `target_values`（`gesture_handler.py:264-281`，已用 lxml 解析每个 node）收集每行值时一并保留 node 的 `bounds`（或列表 `index`/y 坐标）；把带物理位置的行序列传给 `_rows_new_in_snapshot`（或替换为新的版本），按滚动位移 / bounds y 对齐计算真正重叠的物理行数，只删除真实旧重叠行；文本只作校验/兜底，不再作为唯一身份。
  3. 保持既有契约：同一屏内重复文本行全部保留（真实连发）；跨批不按文本全局合并（`message_manager._scan_missed_history` 的账本逻辑不动）；up/left 与 down/right 的边界语义与 `_reversed_if_needed` 返回顺序不变；保留 `test_new_message_arriving_mid_scan_does_not_duplicate_overlap` 场景（扫描途中底部追加新消息仍去重旧重叠）。
  4. 改动只限 `gesture_handler.py`（可能 `message_manager.py` 调用处如需传 bounds）+ 测试；不要顺手改 `message_manager` 的 #586/#591 去重与 `next.py`。
- **测试要求**：
  - 新增 #592 精确回归：`GestureHandler._rows_new_in_snapshot`/扫描入口在 down/right、`previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]`（带真实 bounds 的 XML fixture）下，必须保留尾部 `A,B,C,LIVE`；不得丢行。
  - 保留对照：`previous=[A,B]`、`current=[ANCHOR,A,B,live]` 仍只保留 `ANCHOR,live`（旧重叠被底部新消息挤离边界时去重）。
  - 端到端 down 回归（对应 #592 E2E 探针）：`previous=[G1(+16666),G2(+9999),G3(+8888),D]`、`current=[G4(+2222),G5(+1212),ANCHOR,G1,G2,G3,LIVE]`（尾部 G1–G3 为真实新行）→ 总热力值 **74540**，G1/G2/G3 critical 各 2 次、感谢消息按真实礼物次数入队。
  - 现有 `tests/test_backfill_gift_receive_dedup.py` 全量回归：boundary 四方向（130-169）、AMBIG（172-202）、overlap once（213-230）、同屏双同文本（233-248）、mixed batch（252-268）、扫描中新消息（271-288）、跨批再发（291-300）、pipeline AMBIG（303-323）、fallback tailmost（326-353）、pipeline fallback 71106（356-…）；`205-209` 的纯文本假设用例需按新物理行身份 fixture 重写；全量测试必须全绿。
- **真机验收（AC-E2E，如获真实礼物窗口）**：同一 `chat_backfill` 会话内同一 `+N heat` 只应出现 1 次、`cumulative_heat` 增量等于公告值之和；同时按 #592 探针补验 down 尾部重复文本场景不少记。

### 8.3 未验证 / 需后续补验

| 项 | 分档 | 说明 |
|---|---|---|
| #592 修复 | 【未开始】 | 本轮巡检只取证；等待下一阶段修复 worker。 |
| #589 修复后真机复测（AC-E2E） | 【未验证】 | #591 段 `Heat contribution received`=0、`chat_backfill`=0，无真实礼物事件；窗口内 18:55 重复批是 #586 修复前历史证据。 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | 拒绝分支 0 命中；需命中「非歌单拥有者 + Timer 整点 playlist」窗口。 |
| #592 生产复现 | 【未验证】 | #591 段无 `chat_backfill` 与礼物事件；仅 run36 验收探针/端到端证据。 |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | 无法从 chat.log 落盘时间区分用户连发 vs 屏幕重扫；本轮未复现。 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | 窗口内无真实用户 `/skip`。 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | 窗口内无 `cancelled by administrative !stop`/让位场景。 |
| P2 根因细节 | 【推断】 | 主日志明确 Note9 `getprop` `adbExec` 60000ms 超时；Appium 无独立崩溃日志（O16），无法区分 Appium 自身崩溃/被终止。 |
| 11:39→11:42 中断性质 | 【推断】 | 无 `Application stopped`（记录断档 161s）；按上下构建切换（#585→#586 部署）计为构建切换中断。 |
| N2 / O16 等遗留观察项 | 【本轮未复查】 | 沿用 run35/run36 结论；需要时下一轮补查。 |
| `logs/160`、`logs/\[W\]` 杂散文件 | 【未验证】 | 非本轮生成（02:25 / 10:19），未查看内容、未清理。 |

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`b86fb0e` / #591，Appium 200/ready，adb 两台 device，三件套 `03:57:02/03` 起稳定，日志 `05:09:42` 活跃）；**本轮未做恢复**。
- **24h 日志**：n=12292（W=205 / E=32 / TB=7）；当前构建 #591 n=344（W=0 / E=0 / TB=0），无周期性 WARNING（窗口内无时间/轮询驱动签名）。
- **停机/可用性**：4 次 P2（17533s）+ 部署/构建切换 307s + 人工控制台停止 2510s = 20350s ≈ 5h39m10s → **可用性 ≈76.45%**（严格口径 19970s → ≈76.9%）；`!stop` 暂停 653s 不计。
- **#589/#587**：#589 修复（#591）无回退证据但修复后无真机礼物窗口，AC-E2E 顺延；#587 在 #588 段 4 次验证（早 25–49s），未回退。
- **#592**：唯一 open ready-for-agent issue；根因 `gesture_handler.py:153-183`（兜底 178-182）仍在部署代码，**建议进入修复链只修 #592**。
- **issue**：唯一 open = #592；未改/未关/未开 issue。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run37-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run37-patrol-report.md`
