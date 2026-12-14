# run36 巡检报告（24h 日志复核 + issue 巡检 + #589 复核 + 修复链判定）

- 主控 task：`task_9c888feef809`；dispatch：`ctx_9c8b921852b4`；轮次：run36（2026-12-15 02:1x CST）。
- 时间基准：远端 `2026-12-15 02:11:09 CST`（24h 统计窗口终点）；远端健康取证见 [run36-health-report.md](./run36-health-report.md)。**本轮未做服务恢复**（开端及复检均健康）。
- 24h 窗口：**`12-14 02:11:09 → 12-15 02:11:09 CST`**（滚动 24h，按记录时间戳裁剪；`mtime` 过滤只读取近 25h 文件）。
- 当前构建 = **#588（`74d0c448`，squash 提交标题 `fix(command): 命令确认消息先于命令执行立即回复 (#587)`）**，共 4 段 run：`21:05:17→22:06:59`、`22:36:08→23:12:32`、`23:53:09→23:54:14`、`23:55:27→现在`。
- 历史构建：`#584`（`05-54-33` 段）、`#585`（`08-44-11`、`11-39-35` 段）、`#586`（`12-21-27`、`16-27-04`、`21-04-33` 段）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后**有空格**。
- 分档沿用【已证实】/【推断】/【未验证】。

> 关键背景：窗口内发生 **4 次 P2 停机**（`08:44`、`12:21`、`16:27`、`22:06`，均为 Note9 `adbExec` 超时）与两次人工控制台停止（`23:12`、`23:54`）。当前 run 自 `23:55:27` 起稳定健康（详见健康报告）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**11969**，D=5494 / I=6093 / **W=202 / E=32** / C=148，`Traceback`=**7** | 9 个 UShareIPlay 日志段（§2.1）；chat 日志 n=742（I=666 / C=76 / TB=0）。 |
| 当前构建 #588（4 段合计） | n=**3797**，W=**119** / E=**23** / TB=**7** | `22-06-59` / `23-12-32` / `23-54-14` / `UShareIPlay.log`（§2.1）。 |
| 当前构建最后稳定段（23:55→02:11） | n=**1678**，W=**79** / E=**17** / TB=**5** | 全部 W/E 集中在 `23:55–00:22` 的房间/UI 扰动窗口；`00:22:20` 后仅 4 条 UI 瞬态 W（01:12、01:56 各一对）。 |
| **周期性 WARNING** | **当前构建无任何周期性签名** | 整点/固定间隔重复仅见于旧构建 #584 的 P4（`03:00/04:00/05:00 retrying`，已修）；#585/#586/#588 段 `rejected by song protection`=0、`retrying (`=0（§2.3）。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | #585/#586/#588 段 `rejected by song protection`=0、`retrying (1/1)`=0；无假 W，但拒绝分支未触发。 |
| **#587 修复** | **【已证实】当前构建生产日志生效** | `21:15–21:35` 四次 `next`：受理确认 `正在添加…` 均先于 `play_next` 返回 25–49s 发出（§3.1）。 |
| **#589 复核** | **【已证实】仍成立，保持 OPEN** | 18:55 同批 backfill 对 `+16666`/`+99990` 各处理 2 次；热力值多计 `116656`；`message_manager.py` 在 #586→#588 间无改动（§4）。 |
| 新观察：同一 `:next` 命令执行两次 | `21:14:50/52` 同一 `chat_backfill` 会话出现两条相同用户命令 → 两次 `command:next` | 根因路径：带 `souler[…]:` 包裹的发言被同批去重排除（`message_manager.py:344-347, 534-543`）；【未验证】是用户真连发两条还是屏幕重扫重复（§5）。 |
| 停机 | **9 段服务中断，合计 20315s** | 4 次 P2（17533s）+ 部署/构建切换（272s）+ 人工控制台停止/重启（2510s）；`!stop` 暂停 653s（进程存活，不计停机）。 |
| **24h 可用性** | **≈76.5%**（严格口径 ≈76.9%） | 全部中断 20315s ≈ 5h38m35s；严格口径（>300s 且含 `Application stopped`+`logger 设置完成`）19970s ≈ 5h32m50s（§2.4）。 |
| issue 巡检 | **仅 `#589` 一条 open**（bug+ready-for-agent，assignee=forchain） | 三次 `gh issue list` 均只返回 #589；#587 已 CLOSED（`2026-12-14T13:03:22Z`）。 |
| **修复链判定** | **建议进入修复链，范围仅 #589** | #589 证据仍成立、代码未修、热力值二次计数有功能影响；其余无必修代码回归（§7）。 |

> 一句话：**当前构建 #588 健康、无回归、无周期性 WARNING，且 #587 受理确认修复在生产日志中已验证；但 `#589`（GIFT_RECEIVE 同批 backfill 重复 dispatch）证据仍成立、代码未变，热力值实测多计 `116656`，建议进入修复链修复它。窗口内 4 次 P2 停机（新增 `22:06` 1749s）与两次人工控制台停止拉低可用性至约 76.5%。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断「修复保持 / 新问题」以**当前构建 #588 的四段 run**为准；#584/#585/#586 作对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback (most recent call last)` 即计 1。
- **chat.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**（run35 §1 已澄清）；不能据此推断发送延迟或断言用户行为。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成`；`!stop` 暂停（进程存活）不计停机。本轮同时列出部署/构建切换与人工控制台停止等短时服务中断，单独归类，避免与严格口径混淆。
- 健康报告已确认：`02:04:10→02:09:52` 的 342s 静默无 `Application stopped`/重启，不计停机。

---

## 2. 段 A｜24h 全窗口（`12-14 02:11:09 → 12-15 02:11:09`）

### 2.1 按文件分布（UShareIPlay 合计 11969 条）

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-14_05-54-33.log` | #584 | 418 | 156 | 255 | 3 | 0 | 4 | 0 | 02:15:13→05:54:33 |
| `UShareIPlay_2026-12-14_08-44-11.log` | #585 | 887 | 348 | 526 | 1 | 2 | 10 | 0 | 05:55:40→08:44:11 |
| `UShareIPlay_2026-12-14_11-39-35.log` | #585 | 611 | 235 | 372 | 0 | 0 | 4 | 0 | 10:10:04→11:39:35 |
| `UShareIPlay_2026-12-14_12-21-27.log` | #586 | 844 | 352 | 468 | 14 | 2 | 8 | 0 | 11:42:16→12:21:27 |
| `UShareIPlay_2026-12-14_16-27-04.log` | #586 | 1081 | 543 | 510 | 18 | 3 | 7 | 0 | 15:10:30→16:27:04 |
| `UShareIPlay_2026-12-14_21-04-33.log` | #586 | 4331 | 2201 | 2035 | 47 | 2 | 46 | 0 | 16:35:12→21:04:33 |
| `UShareIPlay_2026-12-14_22-06-59.log` | **#588** | 769 | 341 | 420 | 4 | 2 | 2 | 0 | 21:05:17→22:06:59 |
| `UShareIPlay_2026-12-14_23-12-32.log` | **#588** | 1254 | 607 | 589 | 28 | 4 | 26 | 2 | 22:36:08→23:12:32 |
| `UShareIPlay_2026-12-14_23-54-14.log` | **#588** | 96 | 12 | 76 | 8 | 0 | 0 | 0 | 23:53:09→23:54:14 |
| `UShareIPlay.log` | **#588** | 1678 | 699 | 842 | 79 | 17 | 41 | 5 | 23:55:27→02:09:52 |
| **合计（全窗口）** | — | **11969** | **5494** | **6093** | **202** | **32** | **148** | **7** | — |

- 历史构建小计：#584/#585/#586 合计 n=8172，W=83 / E=9 / TB=0；其中 E=9 为 6 次 `_init_driver`（三个 P2 停机点）+ 3 次单次 UI 异常。
- 当前构建 #588 小计：n=**3797**，D=1659 / I=1927 / **W=119 / E=23 / C=69 / TB=7**。
- chat 日志窗口合计：n=**742**（I=666、C=76、W=0、E=0、TB=0）；其中 `chat.log` 119、`chat_2026-12-14_21-03-49.log` 295、`chat_2026-12-14_23-12-15.log` 113 等 9 个文件，均为正常房间聊天记录。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2，按次数排序）

| 签名（归一化，截断） | 级别 | 次数 | 首末 | 归属 / 定性 |
|---|---|---:|---|---|
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 22 | 11:57–00:22 | 导航兜底；当前构建集中在 22:37–00:22 |
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 18 | 12:04–01:56 | 聊天窗收尾瞬态（旧构建 16、当前 2） |
| `ensure_chat_window_closed:N - Input box still visible after click outside …` | W | 18 | 12:04–01:56 | 与上者成对 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 16 | 15:43–00:14 | 消息列表滚动未命中，事件驱动 |
| `wait_for_element_clickable:N - Clickable element close_button_N:…/iv_close not found within N.N seconds` | W | 12 | 11:57–00:18 | 弹窗关闭按钮瞬态 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 11 | 11:57–00:17 | **座位时序瞬态（含 seat 9/10）** |
| `wait_for_element_clickable:N - Clickable element input_box_entry:…/tvChat not found within N seconds` | W | 8 | 20:46–00:21 | 当前构建 7 次，全部在 22:41–00:21 扰动窗口 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 8 | 20:46–00:21 | 与上者成对（旧 1、当前 7） |
| `_init_driver:N - 初始化 Appium Remote Driver 失败:` | E | 8 | 08:44–22:06 | **4 个 P2 停机点，每点 2 次** |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 6 | 11:57–00:16 | 座位面板瞬态 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 6 | 19:26–00:11 | 座位面板瞬态 |
| `_perform_swipe:N - Error performing swipe: Traceback …` | E | 4 | 23:04–00:10 | 当前构建 `InvalidElementStateException`（W3C actions），事件驱动 |
| `handle:N - Failed to find greet button` | W | 4 | 07:03–23:01 | 欢迎按钮瞬态 |
| `_sweep_packs:N - 福袋列表扫描达到 N 屏上限` | W | 4 | 20:09–23:09 | 扫描上限提示 |
| `wait_for_element_clickable:N - Clickable element party_hall_entry:… not found within N seconds` | W | 4 | 23:53–23:54 | `party_hall_entry` 入口缺失（仅 23:53–23:54 重试段） |
| `enter_party_hall_from_home:N - 未找到派对大厅入口` | W | 4 | 23:53–23:54 | 与上者成对 |
| `execute:N - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (N/N)...` | **W** | **3** | **03:00–05:00** | **P4（#584，修复前），见 §2.3** |
| `wait_for_element_clickable:N - Clickable element room_topic:… not found within N seconds` | W | 3 | 23:56–00:10 | 房间信息入口瞬态 |
| `switch_and_click:N - Failed to find clickable element: room_topic` | E | 3 | 23:56–00:10 | 与上者成对 |
| `ensure_open:N - Room info window entry 'room_topic' failed, trying next entry` | W | 3 | 23:56–00:10 | 与上者成对 |
| `wait_for_element_clickable:N - Clickable element message_list:… not found within N seconds` | W | 3 | 22:41–00:16 | 聊天页未就绪瞬态 |
| `wait_for_element:N - Element message_list:… not found within N seconds` | W | 3 | 22:41–00:16 | 与上者成对 |
| `scroll_container_until_element:N - scroll_container_until_element: 容器未找到: message_list` | W | 3 | 22:41–00:16 | 与上者成对 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 3 | 22:37–00:17 | 在线抽屉瞬态 |
| `try_enter_existing_party:N - 派对关闭了` | W | 3 | 20:47–00:03 | 派对重建窗口；自愈 |
| `ensure_synced_on_return:N - Room profile not grounded …` | W | 2 | 23:56–00:03 | 房间信息未就绪，随重进恢复 |
| `_flush_row:N - Failed to update topic: … Will retry in N minute(s).` | W | 2 | 23:57–00:10 | 房间信息窗口未就绪 |
| `verify_current_room:N - Room ID mismatch detected … Exiting room and recreating party...` | W | 2 | 00:03:06–00:03:24 | 房间 ID 不符（`FM13515566` vs 期望 `FM18633292`），自愈重建 |
| `leave_and_recreate_party:N - Leaving unexpected/unauthorized room …` | W | 2 | 00:03:06–00:03:24 | 与上者成对 |
| `expand_rescan_and_collapse:N - Error during expand_rescan_and_collapse: Traceback …` | E | 2 | 00:10:06–00:11:15 | 当前构建 `StaleElementReferenceException`，事件驱动 |
| `_handle_occupied_seat` / `send_message` 等其余单次签名 30 条 | 混合 | 1 次/条 | — | 不逐条列出 |

- 单次关键项：`00:03:09 [E] send_message cannot find input box`、`00:08:35 [E] _handle_occupied_seat: Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`、`00:13:55 [E] click_element_at: StaleElementReferenceException`、`00:16:31 [E] wait_for_any_element … 超时未找到任何元素`、`23:55:58 [E] switch_and_click chat_room_title`、`01:12:47/01:56:13 [W] input_box/ensure_chat_window_closed`。

### 2.2.1 当前构建 #588 的 W/E 明细与判定

**当前构建 E=23 全量分布**（`22-06-59` 2 + `23-12-32` 4 + `UShareIPlay.log` 17）：

| 签名 | 次数 | 时间 | 归类 |
|---|---:|---|---|
| `_init_driver:445 - 初始化 Appium Remote Driver 失败:` | 2 | 22:06:56 / 22:06:58 | **P2 停机点**（Note9 adbExec 60000ms 超时） |
| `send_message:161 - cannot find input box entry, might be in loading` | 7 | 22:41:35、22:46:51、00:10:53、00:17:10、00:20:46、00:21:04、00:21:18 | 房间/UI 扰动窗口（与 `wait_for_element_clickable input_box_entry` 成对） |
| `send_message:174 - cannot find input box, might be in chat screen` | 1 | 00:03:09 | 房间重进瞬间 stale |
| `_perform_swipe:172 - Error performing swipe: Traceback`（`InvalidElementStateException`） | 4 | 23:04:34、23:06:11、23:57:58、00:10:04 | `23:04–00:10` UI 扰动；Traceback=4 |
| `expand_rescan_and_collapse:787 - Error … Traceback`（`StaleElementReferenceException`） | 2 | 00:10:06、00:11:15 | 座位面板重扫 stale；Traceback=2 |
| `click_element_at:147 - Error clicking element: Traceback`（`StaleElementReferenceException`） | 1 | 00:13:55 | Traceback=1 |
| `switch_and_click:22 - Failed to find clickable element`（`chat_room_title`×1、`room_topic`×3） | 4 | 23:55:58、23:56:09、23:57:22、00:10:20 | 房间信息入口瞬态 |
| `_handle_occupied_seat:1299 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` | 1 | 00:08:35 | 座位时序瞬态 |
| `wait_for_any_element:416 - wait_for_any_element: [...] 超时未找到任何元素` | 1 | 00:16:31 | 编辑 topic 入口瞬态 |

> 当前构建 **TB=7 全部**集中在 `23:04–00:13`（4 `InvalidElementStateException` + 3 `StaleElementReferenceException`），无一条发生在 `00:13:55` 之后；当前 run `00:22:20` 之后无 E、无 TB，仅有 01:12/01:56 两对 `input_box` 收尾 W。判定为**事件驱动 UI 噪声、已自愈**，非周期缺陷。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建是否存在周期性 WARNING | **否【已证实】** | #588 四段中所有重复 W/E 的时间分布均为「扰动窗口聚集」：`react_to_page` 22:37–00:22、`input_box_entry/send_message` 22:41–00:21、`close_button_1` 21:54–00:18、`_toggle` 21:54–00:16、`sweep message_content` 22:47–00:14、`room_topic` 23:56–00:10；`00:22:20` 之后无连续重复签名（仅 01:12/01:56 两对聊天窗收尾）。无固定间隔/整点重复。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | 当前构建整点执行：`23:00:02` 关键字助眠→`23:00:04` playlist 成功（23:00:43 播放启动）；`00:00` 处于 `!stop` 暂停（23:58:59–00:02:56），恢复时 `_skip_expired_repeat_timers` 将 notice_0/keyword_0 顺延（非 W）；`01:00:01` theme→`01:00:19` playlist 成功；`02:00:02` keyword→`02:00:05` playlist 成功。全程无 `retrying (`。 |
| 全窗口唯一的周期性重复签名 | **旧构建 #584 的 P4**（已修） | `execute:N - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (N/N)...` 于 `03:00:01 / 04:00:05 / 05:00:04` 各 1 次（#584 段）；对应 `Playback rejected by song protection` =6（3 个整点各 2 次）。`#585`（2 段）、`#586`（3 段）、`#588`（4 段）均 `rejected=0 / retrying=0`。 |
| 近似定周期但非周期缺陷 | `party_hall_entry`/`enter_party_hall_from_home` ×4（每 ~15s，23:53:28→23:54:12） | 发生在 23:53:09 启动后找不到派对大厅入口的房间重建窗口；23:54:14 人工控制台停止后消失，属**有界重试循环**（随停止终止），非持续周期性告警。 |
| P4 / AC-PROD 状态 | **仍未验证** | 当前构建及 #585/#586 从未来命中「非歌单拥有者 + Timer 整点 playlist 拒绝」窗口；`rejected by song protection`=0、`retrying (1/1)`=0。无假 W 只能作旁证。 |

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
| 8 | 12-14 23:12:32 | 23:53:09 | 2437s | 人工控制台停止（`Entering console mode. Press Ctrl+C to exit...` → 停止监控）【推断：人工操作】 | `start_monitoring:367/370`、`stop:407` 23:12:32；下一 run `logger 设置完成` 23:53:09 |
| 9 | 12-14 23:54:14 | 23:55:27 | 73s | 人工控制台停止/重启（同上，运行仅 ~65s） | `start_monitoring:367/370`、`stop:407` 23:54:14；`logger 设置完成` 23:55:27 |

- 分类合计：**P2 = 5153 + 10143 + 488 + 1749 = 17533s**（4 次）；部署/构建切换 = 67 + 161 + 44 = **272s**；人工控制台停止/重启 = 2437 + 73 = **2510s**。
- **全部服务中断 = 17533 + 272 + 2510 = 20315s ≈ 5h38m35s（占 24h 23.51%）→ 可用性 ≈ 76.5%**（18h21m25s 在线）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`）：P2 4 次 17533s + `23:12:32→23:53:09` 2437s = **19970s ≈ 5h32m50s → 可用性 ≈ 76.9%**；短时停止合计 345s（67+161+44+73）。
- **`!stop` 暂停（进程存活，不计停机）**：`22:47:24–22:48:18`（54s）、`23:56:08–23:56:10`（2s）、`23:57:54–23:58:40`（46s）、`23:58:59–00:02:56`（237s）、`00:11:11–00:12:43`（92s）、`00:14:54–00:16:01`（67s）、`00:18:35–00:20:23`（108s）、`00:22:25–00:23:12`（47s），合计 **653s**（所有暂停后均 `paused: False` 恢复，当前无暂停残留）。
- 对比 run35：窗口滚动后 run35 的 `12-13 22:02` P2 已滚出，但新增 `22:06` 一次 P2（1749s）与两次人工控制台停止（2510s）；可用性由 79.9% 降至 76.5%。

#### 22:06 停机原始证据（`UShareIPlay_2026-12-14_22-06-59.log`）

```text
12-14 22:06:56 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): ... Original error: Error getting device platform version. Original error: Error executing adbExec. Original error: '
Command '/home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net\:5555 shell getprop ro.build.version.release' timed out after 60000ms'. ...
12-14 22:06:58 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
[网络连接诊断] ... ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))
12-14 22:06:59 [I]stop:94 - Timer manager stopped
12-14 22:06:59 [I]stop:407 - Application stopped
```

- 与 `08:44`、`12:21`、`16:27` 完全同签名（Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 → `_init_driver` 失败 → `Application stopped`）。**非代码回归，属外部设备/adb 链路**。

#### 23:12 / 23:54 人工控制台停止原始证据

```text
12-14 23:12:32 [I]start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...
12-14 23:12:32 [I]start_monitoring:370 - Stopping the monitoring...
12-14 23:12:32 [I]stop:94  - Timer manager stopped
12-14 23:12:32 [I]stop:407 - Application stopped
12-14 23:54:14 [I]start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...
12-14 23:54:14 [I]start_monitoring:370 - Stopping the monitoring...
12-14 23:54:14 [I]stop:407 - Application stopped
```

- 23:53:09 启动的短 run 在 `23:53:10→23:54:12` 反复 `未找到派对大厅入口`（×4），随后于 23:54:14 被控制台停止；23:55:27 新 run 启动后 `23:55:52 Room verified at room_id_event: FM18633292`。**属人工干预/房间重建操作，非代码缺陷。**

---

## 3. 当前构建 #588 回归判定（【已证实】：无代码回归，且 #587 修复生效）

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | 当前 run 自 `23:55:27` 连续运行 ~2h16m（至 `02:11`），无重启；`UShareIPlay.log` 中 `Application stopped`=0、`paused:True` 已全部恢复 False；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **#587 受理确认先于执行** | 见 §3.1：4 次 `next` 的 `正在添加…` 均在 `play_next` 点击前 25–49s 进入发送 | **通过（修复生效）** |
| 错误面 | E=23：2 次 22:06 P2 `_init_driver` + 21 次 22:41–00:21 UI/房间扰动瞬态；`00:22:20` 后无 E；TB=7 全在 23:04–00:13，00:13:55 后 TB=0 | 通过（无代码级新 E） |
| #586 P4 回归 | `rejected by song protection`=0、`retrying (`=0（4 段合计）；整点 playlist 均成功 | 通过（拒绝分支未触发，AC-PROD 仍未验证） |
| P1 回归 | 旧死循环签名 0；`expand_rescan_and_collapse` 2 次 Traceback 为 `StaleElementReferenceException`（事件驱动，非旧死循环）；当前 run 无重复 | 通过 |
| P3 在线人数不一致 | `Online users count mismatch` 仅 DEBUG 级（`21:10/21:23/21:30/21:39/22:37/23:10/00:05`），W=0 | 通过（保持 D 级） |
| run24 `room_name_in_dialog` | `wait_for_element:64 Element room_name_in_dialog not found within 2 seconds` 仅 DEBUG 级，W=0 | 通过（保持 D 级） |
| `play_mode_key drift` | 仅 `play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)` INFO 级自愈（22:49:31、23:56:37），无 drift 告警 | 通过 |
| #576 / #577 | 0 命中 | 通过 |
| 房间校验/重建 | `23:55:52 Room verified at room_id_event: FM18633292`；`00:03:06/24` 两次 `Room ID mismatch current=FM13515566 expected=FM18633292` → `leave_and_recreate_party` → `00:04:11 Room verified at room_id_event: FM18633292` | 事件驱动、自愈成功（观察项） |
| seat 10 相关 | `00:08:35 [E] _handle_occupied_seat: Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` + `No occupant for seat 9/10` W×5（21:54–00:17）；事件驱动、后续座位操作正常 | 观察项（不构成本轮必修） |
| O18 同类回声 | 当前构建 `chat.log` 00:21:48 `souler[Chainer]送给Macaron` 同秒×2；`chat_2026-12-14_23-12-15.log` 22:40/22:42 相同游乐场公告、22:46/22:47 建群成功等重复落盘；当前构建主日志 `dispatch_intake: Own message skipped` 正常抑制自身消息 | 观察项（与 #589 同源，见 §4.5） |

### 3.1 #587 修复生效证据（当前构建 #588，`UShareIPlay_2026-12-14_22-06-59.log`）

```text
12-14 21:15:03 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:15:10 [I]send_message:203 - Entered message (attempt 1): 正在添加 そばにいるね 青山テルマ/SoulJa 到待播列表 @Tate
12-14 21:15:59 [I]play_next:533 - Clicked next button
12-14 21:15:59 [I]record_next:95 - Next Queue started by: Tate
12-14 21:16:05 [I]send_message:203 - Entered message (attempt 1): Added そばにいるね (留在我身边) by 青山黛玛/SoulJa in そばにいるね •  to playlist @Tate
12-14 21:16:17 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:16:21 [I]send_message:203 - Entered message (attempt 1): 正在添加 そばにいるね 青山テルマ/SoulJa 到待播列表 @Tate
12-14 21:17:06 [I]play_next:533 - Clicked next button
12-14 21:17:17 [I]send_message:203 - Entered message (attempt 1): Added そばにいるね …  to playlist @Tate
12-14 21:24:23 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:24:30 [I]send_message:203 - Entered message (attempt 1): 正在添加 太聪明 陈绮贞 到待播列表 @Tate
12-14 21:24:57 [I]play_next:533 - Clicked next button
12-14 21:25:10 [I]send_message:203 - Entered message (attempt 1): Added 太聪明 by 陈绮贞 in Groupies 吉他手 •  to playlist @Tate
12-14 21:35:05 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:35:09 [I]send_message:203 - Entered message (attempt 1): 正在添加 Crush Yuna/Usher 到待播列表 @Tate
12-14 21:35:34 [I]play_next:533 - Clicked next button
12-14 21:35:40 [I]send_message:203 - Entered message (attempt 1): Added Crush by Yuna/Usher in Chapters •  to playlist @Tate
```

- 4 次 `next` 的受理确认均**先于** `play_next` 点击：`21:15:10 vs 21:15:59`（早 49s）、`21:16:21 vs 21:17:06`（早 45s）、`21:24:30 vs 21:24:57`（早 27s）、`21:35:09 vs 21:35:34`（早 25s）；结果 `Added …` 在 `play_next` 之后补发。代码位置：`src/ushareiplay/adapters/inbound/chat/next.py:12-21`（`do_process` 在 `play_next.execute` 前调用 `send_screen_message`）。
- run35 部署报告留下的「真机 #587 端到端时延 deferred」现在有生产日志证据（`21:15–21:35` 4 次），可视为**已验证**。
- 注意：`21:14:50` 与 `21:14:52` 两条相同用户命令导致了 `21:15:03` 与 `21:16:17` 两次 `next` 执行；这是独立的同批重复观察项（§5），不影响「确认先于执行」的验证。

---

## 4. issue #589 复核（必纳入）

### 4.1 issue 元数据

- `#589`：`[BUG] GIFT_RECEIVE 同批 backfill 重复 dispatch，热力值存在二次计数风险`；`state=OPEN`；labels=`bug, ready-for-agent`；assignee=`forchain`；createdAt=`2026-12-14T13:16:42Z`；comments=0。
- 正文声称：`18:55:31→18:55:42` 同一 `chat_backfill` 会话内 `+16666 heat` 出现 2 次、`+99990 heat` 出现 2 次，`chat.log` 重复；根因是 `#586` 的同批去重仅覆盖无包裹 `PLAIN_CHAT` 系统公告，`GIFT_RECEIVE` 分支绕过 `backfill_system_seen`。

### 4.2 远端日志复核（【已证实】仍成立）

`/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-14_21-04-33.log`（#586，run35 同一文件）：

```text
12-14 18:55:31 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-14 18:55:31 [D]_scan_missed_history:610 - last_chat=souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat
12-14 18:55:42 [I]handle_gift_receive:482 - User '喜欢宫百万' status after gift/heat processing: level=L6, cumulative_heat=75554
12-14 18:55:42 [I]handle_gift_receive:489 - Enqueued thank-you message '@喜欢宫百万 谢谢' to MessageQueue
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat
12-14 18:55:42 [I]handle_gift_receive:482 - User '喜欢宫百万' status after gift/heat processing: level=L6, cumulative_heat=92220
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +9999 heat
12-14 18:55:42 [I]handle_gift_receive:482 - User '喜欢宫百万' status after gift/heat processing: level=L7, cumulative_heat=102219
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat
12-14 18:55:42 [I]handle_gift_receive:482 - User '喜欢宫百万' status after gift/heat processing: level=L7, cumulative_heat=202209
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat
12-14 18:55:42 [I]handle_gift_receive:482 - User '喜欢宫百万' status after gift/heat processing: level=L7, cumulative_heat=302199
12-14 18:55:42 [D]acquire:101 - [ui_lock] released: chat_backfill
```

`/home/tony/github.com/forchain/logs/chat_2026-12-14_21-03-49.log` 同批对应：

```text
12-14 18:55:30 [I] souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪
12-14 18:55:42 [C] 恭喜喜欢宫百万在此房间贡献出16666热力值
12-14 18:55:42 [I] souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪
12-14 18:55:42 [C] 恭喜喜欢宫百万在此房间贡献出16666热力值
12-14 18:55:42 [C] 恭喜喜欢宫百万在此房间贡献出9999热力值
12-14 18:55:42 [C] 恭喜喜欢宫百万在此房间贡献出99990热力值
12-14 18:55:42 [C] 恭喜喜欢宫百万在此房间贡献出99990热力值
12-14 18:56:13 [C] 恭喜喜欢宫百万在此房间贡献出30222热力值
```

- **量化影响**：18:53:46 最后一次正常累计为 `58888`；同批礼物合法值应为 `16666 + 9999 + 99990 = 126655`，期望 `58888 + 126655 = 185543`；实际累计到 **`302199`**，**多计 `116656` = `16666 + 99990`**（恰好是重复的两次）。

### 4.3 代码复核（【已证实】根因仍在）

- `git diff 540da846 74d0c44 -- src/ushareiplay/adapters/inbound/runtime/message_manager.py` **为空**（#586→#588 未改该文件；`git log -1 -- message_manager.py` 仍是 `540da84 fix(run31)…#586`）。
- 当前文件 `/Volumes/Data/github.com/forchain/UShareIPlay/src/ushareiplay/adapters/inbound/runtime/message_manager.py`：
  - `344-347`：`backfill_system_seen` 仅针对「无发送者包裹系统公告」；
  - `364-371`：`from_backfill` 同批去重条件 `if self._is_unwrapped_system_line(content, result)`；
  - `533-543`：`_is_unwrapped_system_line` 要求 `result.kind == ChatIntakeKind.PLAIN_CHAT and strip_sender_wrapper(content) == content`；
  - `399-411`：`GIFT_RECEIVE` 分支直接 `chat_logger.critical` → 记录 `+heat` 日志 → `await self.handle_gift_receive(result)`；
  - `467-477`：`handle_gift_receive` 每次 `await users.record_heat_contribution(username, heat_value)`（热力值累加），并在 `:487-489` 每次入队感谢消息。
- 礼物热力值公告（`恭喜…在此房间贡献出N热力值`）被分类为 `GIFT_RECEIVE`，不满足 `kind == PLAIN_CHAT`，因此**同批重复文本不会进入 `backfill_system_seen`**，同一批扫描中的同文本行会被处理两次。
- issue 正文行号核对：`344-371`、`399-410`、`467-495` 与当前代码一致；`_is_unwrapped_system_line` 实际为 `533-543`（含装饰器 `533`、函数体 `534-543`），与 issue 所写 `533-543` 一致，**无漂移**。

### 4.4 当前构建（#588）是否再次观测

- 当前构建四段日志 `grep -c 'Heat contribution\|handle_gift_receive\|GIFT_RECEIVE'` = **0/0/0/0**：`21:05` 之后没有带热力值的礼物公告被处理，故本轮**无新的 #589 复现事件**。
- 但当前构建 `chat.log` 仍见同批重扫的礼物**原始行**重复：`12-15 00:21:48` `souler[Chainer]送给Macaron` 出现 2 次（`chat.log` 第 53、55 行，同秒）；证明同批重扫重复的输入源仍在，只是该条礼物未附带热力值公告，未触发 `GIFT_RECEIVE` 分支。

### 4.5 结论与建议

- **【已证实】#589 正文与复现证据（18:55 那批 `16666`/`99990` 各两次）仍成立**；根因代码路径未变；当前构建无修复代码；**不应关闭 issue**。
- 本轮**未关闭、未修改、未新建任何 issue**；保持 `OPEN`。
- 建议下一阶段修复链按 §7 处理 #589（最小改动、同批去重扩展到 `GIFT_RECEIVE`，保留合法连发）。

---

## 5. 新观察：同一 `:next` 命令在同批 backfill 中执行两次（非周期、根因待确认）

### 5.1 现象（【已证实】日志行为）

- 当前构建 #588 `UShareIPlay_2026-12-14_22-06-59.log`，`21:14:14→21:14:55` 一次 `chat_backfill` 会话内：

```text
12-14 21:14:14 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-14 21:14:50 [I]_resolve_natural_language:892 - Natural language resolution (command) executed for Tate: :next そばにいるね 青山テルマ/SoulJa
12-14 21:14:52 [I]_resolve_natural_language:892 - Natural language resolution (command) executed for Tate: :next そばにいるね 青山テルマ/SoulJa
12-14 21:14:55 [D]acquire:101 - [ui_lock] released: chat_backfill
...
12-14 21:15:03 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:15:59 [I]play_next:533 - Clicked next button
...
12-14 21:16:17 [D]acquire:95 - [ui_lock] acquired: command:next
12-14 21:17:06 [I]play_next:533 - Clicked next button
```

- `chat_2026-12-14_21-56-09.log` 同秒附近存在两条完全相同的 `[C]` 用户命令：`21:14:50` 与 `21:14:52` 的 `souler[Tate]说：@我   下一首 播放 青山テルマ/SoulJa的 そばにいるね (留在我身边)`。
- 结果：同一首歌被两次加入待播（两次 `正在添加`/`Added` 回执），用户可见重复执行。

### 5.2 根因定位（代码路径，【已证实】为何能被派发两次）

| 层 | 文件:行 | 说明 |
|---|---|---|
| 补漏扫描 | `src/ushareiplay/adapters/inbound/runtime/message_manager.py:641-648` | `_scan_missed_history` 将扫描结果中非 anchor、非账本已知的行全部 `missed_lines.append(chat)`；注释明确「同一次扫描里的同文本行可能是屏幕上的两条真实消息，不能按文本合并」。 |
| 同批去重 | `src/ushareiplay/adapters/inbound/runtime/message_manager.py:344-347, 364-371` | 同批去重只对 `_is_unwrapped_system_line` 生效；带 `souler[…]:` 包裹的用户发言刻意排除。 |
| 分类条件 | `src/ushareiplay/adapters/inbound/runtime/message_manager.py:533-543` | `_is_unwrapped_system_line` 要求 `kind == ChatIntakeKind.PLAIN_CHAT` 且无发送者包裹；用户命令被分类为 `COMMAND`，永不进入同批去重。 |
| 执行 | 命令入队后由 `RuntimeQueueDrainer` 串行执行 | 两条 `:next` 命令各执行一次，产生两次 ack 与两次 `play_next`。 |

- **【已证实】** 设计上不按文本合并同一批中的带包裹用户发言，因此同批出现两条相同用户命令就会执行两次。
- **【未验证】** 这两条相同命令究竟是用户真的连发两条，还是聊天窗口扫描/重扫把同一气泡读了两遍；`chat*.log` 时间戳是落盘时刻，无法据此区分。若是扫描重扫，则属于 `#583/#589` 同类问题在「带包裹用户命令行」上的延伸（但当前设计刻意允许用户重复发言，不能简单按文本全局去重）。
- **定性**：观察项 / 待 triage；**本轮不改代码、不擅自开 issue**。如需处理，最小方向是「按物理行身份（元素位置/行去重）判断同批重复，而非跨批文本全局去重」。

---

## 6. issue 巡检结果（只读）

### 6.1 过程与账号

- `gh auth status`：当前 active 账号 `OutlierChainer`；`forchain` 已登录（inactive）。本轮全部只读查询，**未切换账号**。

### 6.2 查询结果

| 查询 | 结果 |
|---|---|
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open` | **仅 `#589`**（`[BUG] GIFT_RECEIVE 同批 backfill 重复 dispatch，热力值存在二次计数风险`，labels=`bug, ready-for-agent`，createdAt=`2026-12-14T13:16:43Z`） |
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --state open` | **仅 `#589`** |
| `gh issue list --repo forchain/UShareIPlay --state open` | **仅 `#589`**（无其它漏网 open issue） |
| `gh issue view 587 --json state,closedAt` | `state=CLOSED`，`closedAt=2026-12-14T13:03:22Z`（已随 PR #588 合并关闭） |

### 6.3 结论

- **本轮必纳入/唯一 open issue：`#589`**，复核结论见 §4（仍成立，保持 OPEN）。
- 本轮**未关闭、未修改、未新建 issue**；新发现（§5 的 `:next` 重复执行观察）只写报告，由协调者决定是否另立 issue。

---

## 7. 问题分级清单与「本轮不修」清单

### 7.1 问题分级

**P0/P1（本轮必修代码问题）**
- **无新增已证实必修复项**。当前构建 #588 无代码回归、无周期性 WARNING；#587 修复已生效。

**P2（外部链路/外部设备，必修但不在业务代码范围）**
- **Note9 `adbExec` 超时导致 Appium 退出 ×4**：`08:44`（5153s）、`12:21`（10143s）、`16:27`（488s）、**`22:06`（1749s，新增）**；均为 `goldens-galaxy-note9…:5555 shell getprop ro.build.version.release timed out after 60000ms` → `_init_driver` 失败 → `Application stopped`。根因在外部 Note9/adb/Tailscale 链路；恢复靠人工/运维重启 Appium + SharePlay（N2 无守护，沿用 run35 结论，本轮未复查 systemd/crontab）。

**P3（观察 / 建议修 / 待 triage）**
- **#589（GIFT_RECEIVE 同批 backfill 重复 dispatch）**：功能影响为热力值二次计数（多计 `116656`）；代码未修；建议**进入下一阶段修复链**（§8）。
- **`:next` 同批重复执行观察（§5）**：`21:14:50/52` 同一命令执行两次；待确认是用户连发还是扫描重扫；暂列观察，建议协调者 triage。
- **当前构建 UI Traceback=7**：`_perform_swipe` `InvalidElementStateException`×4、`expand_rescan_and_collapse` `StaleElementReferenceException`×2、`click_element_at` `StaleElementReferenceException`×1，集中在 `23:04–00:13` 的房间重建/`!stop` 扰动窗口，00:13:55 后无复发 → 观察，不修。
- **房间重建/自愈事件**：`00:03:06/24` Room ID mismatch（`FM13515566` vs `FM18633292`）→ `leave_and_recreate_party` → `00:04:11` 验证通过；`23:55–00:10` `room_topic`/`ensure_synced_on_return`/`_flush_row` 瞬态随之自愈 → 观察。
- **seat 9/10 瞬时**：`No occupant for seat 9/10`×5、`Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`×1（00:08:35）；事件驱动、自愈 → 观察（run35 已记录 seat 10 聚集项）。
- **O18 回声/重复落盘**：自身消息已抑制发送（`Own message skipped`）；当前构建 `chat.log` 仍有同批重扫重复行（如 00:21:48 `Chainer送给Macaron`×2、22:40/22:42 相同游乐场公告） → 观察；其中 GIFT 热力值面已由 #589 跟踪。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | `22:06:59→22:36:08` 停机 1749s 期间主日志静默（与 run35 同）；`23:12`/`23:54` 人工停止期间同样无记录 | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / `exit.` 后存活 | 本轮无 SIGINT 停止操作；两次停止为 console 自身停止日志 | 无新增证据；观察 |
| O15 P2 失败后密集重试 | 当前构建 22:06 仅 2 次 `_init_driver`（有界、随退出终止）；旧构建 08:44/12:21/16:27 同为 2 次 | 历史段 22:01 35× 已滚出；观察 |
| N2 无守护 | 沿用 run35（本轮未复查 systemctl/crontab）；4 次 P2 恢复均靠人工 | 观察（运维风险） |
| P3 在线人数不一致 | `Online users count mismatch` 全部 D 级，W=0 | 保持 |
| run24 `room_name_in_dialog` | 全部 D 级，W=0 | 保持 |
| `play_mode_key` | 仅 INFO 自愈 `unknown -> random` | 保持 |
| #576 / #577 | 0 次 | 保持 |

**已修复保持**
- **#587**：当前构建 #588 生产日志 4 次 `next` 受理确认均先于 `play_next`（§3.1） → **已修保持**。
- **#586 / #583（PLAIN_CHAT 同批去重）**：`Own message skipped` 正常，无包裹系统公告未见重复派发；仅 `GIFT_RECEIVE` 未覆盖（即 #589）。
- **#585 / #584（P4 歌单保护）**：`rejected by song protection`=0、`retrying (`=0；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 7.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 4 次 P2 Appium/设备链路停机 | **不修代码** | 根因在外部 Note9 `adbExec`/getprop 60s 超时 + Appium 退出；非业务周期缺陷；需运维/设备侧处理（N2/O15/O16） |
| 23:12 / 23:54 人工控制台停止与 23:53 启动后 `party_hall_entry` 缺失 | **不修代码** | 人工干预/房间重建窗口；重启后 23:55:27 已自愈并验证房间 |
| 当前构建 TB=7（`InvalidElementStateException` / `StaleElementReferenceException`） | **不修（观察）** | 事件驱动、集中在 23:04–00:13 扰动窗口、00:13:55 后无复发、已自愈 |
| 00:03 房间 ID 不符与重建 | **不修** | 自愈流程成功（00:04:11 验证 FM18633292） |
| `!stop` 暂停 653s | **不修** | 操作者控制台行为，进程存活，不计停机 |
| `:next` 同批执行两次（§5） | **本轮不修（观察/待 triage）** | 未确认用户连发还是扫描重复；若需修复须保留合法连发，按物理行去重；不擅自开 issue/改代码 |
| seat 9/10 瞬态、`ensure_synced_on_return`、`_flush_row`、`room_topic` | **不修（观察）** | 事件驱动、自愈，非周期告警 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #589 | **本轮巡检阶段不改代码；建议纳入下一阶段修复链** | 见 §8；本阶段按任务约束只读、不修代码 |

---

## 8. 修复链判定与给下一阶段的修复指令

### 8.1 判定：**建议进入修复链（范围：仅 #589）**

理由：
1. **#589 是唯一 open 且 `bug` + `ready-for-agent` 的 issue**；本轮复核证据仍成立（§4.2），代码路径未变（§4.3），热力值二次计数有真实功能影响（`+116656`），应闭环。
2. **无其它已证实的代码回归/周期性 WARNING 需要本轮修复**；#587 已在当前构建验证生效（§3.1）；P2 为外部链路（不修代码）。
3. 当前构建新观察 `:next` 重复执行（§5）待 triage，不阻塞 #589；可由协调者决定是否另立 issue。
4. 若协调者决定本轮不修任何代码，也无需回滚/干预：当前构建健康。

### 8.2 给下一阶段修复 worker 的指令（#589）

- **现象**：同一 `chat_backfill` 会话（18:55:31→18:55:42）内，同文本礼物热力值公告 `+16666`/`+99990` 各被 dispatch 两次；`chat.log` 重复；热力值累计多计 `116656`（`58888 → 302199`，期望 `185543`）。
- **根因（文件:行）**：
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:344-371`：补漏同批去重仅对 `_is_unwrapped_system_line` 生效；
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:533-543`：`_is_unwrapped_system_line` 要求 `kind == ChatIntakeKind.PLAIN_CHAT`，`GIFT_RECEIVE` 不满足；
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:399-411`：`GIFT_RECEIVE` 分支在去重判断之后直接 `chat_logger.critical` + 热力日志 + `handle_gift_receive`；
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:467-477`：`handle_gift_receive` 每次调用 `record_heat_contribution`，导致二次计数；`:487-489` 每次入队感谢消息。
- **最小修复方向**：
  - 在 `dispatch_intake` 的 `from_backfill` 同批去重处（`:364-371`），将同批去重覆盖到 `GIFT_RECEIVE` 礼物公告（同批内相同文本只派发一次，`backfill_system_seen` 复用 `strip_quoted_segment(content)` 键）；**不得**做跨批/跨会话的文本全局去重（用户真的连发两次礼物必须仍被处理）。
  - 注意保留现有 PLAIN_CHAT 去重与 #587 受理确认行为；不要改动无关路径。
  - 优先按物理行位置/同批扫描重读判定同批重复（issue 正文要求），以区分真实重复礼物。
- **验收/测试要求（建议）**：
  - 新增同批重复 `GIFT_RECEIVE` 用例：同一 batch 两条相同 `恭喜…贡献出N热力值` → `record_heat_contribution` 只调用一次、感谢消息只入队一次、`chat.log` 只落一次；
  - 跨批/两次独立扫描的同文本礼物 → 仍处理两次（合法连发）；
  - 现有 `PLAIN_CHAT` 同批去重与 `test_*` 全量回归通过。
- **本轮不改代码**：本报告仅为巡检取证与根因/方向，供下一阶段修复 worker 直接使用。

### 8.3 未验证 / 需后续补验

| 项 | 分档 | 说明 |
|---|---|---|
| #589 在当前构建的新复现 | 【未验证】 | 当前构建 `21:05` 后无带热力值的礼物公告，`Heat contribution`=0；旧证据（#586 18:55）仍成立、代码未变。 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | 拒绝分支 0 命中；需命中「非歌单拥有者 + Timer 整点 playlist」窗口。 |
| 真机 #587 时延 | 【已证实验证】 | 当前构建 `21:15–21:35` 4 次 ack 先于 `play_next` 25–49s；生产日志证据，可关闭 run35 deploy deferred 项。 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | 当前窗口仅 `22:44:30` 一条静默 `skip` 命令成功（`Skipped 취해줘요…`，1s 完成），非真实用户 `/skip` 场景；无其它真实用户 `/skip`。 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | 当前构建无 `cancelled by administrative !stop`、无 `operator_deferred`/`flush_pending`/让位场景。 |
| 22:06 Appium 退出根因细节 | 【推断】 | 主日志明确 Note9 `getprop` `adbExec` 60000ms 超时；Appium 无独立崩溃日志（O16 沿用），无法区分 Appium 自身崩溃/被终止；`ps` 显示新 Appium 起于 22:35:47。 |
| 11:39→11:42 中断性质 | 【推断】 | 无 `Application stopped`（记录断档 161s）；按上下构建切换（#585→#586 部署）计为构建切换中断。 |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | 无法从 chat.log 落盘时间区分用户连发 vs 屏幕重扫重复（§5）。 |
| N2 / O16 等遗留观察项 | 【本轮未复查】 | 沿用 run35 结论；需要时下一轮补查。 |

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`74d0c44`，Appium 200/ready，adb 两台 device，三件套 `23:55:13/14` 起稳定，日志 `02:17:34` 活跃）；**本轮未做恢复**。
- **24h 日志**：n=11969（W=202 / E=32 / TB=7）；当前构建 #588 n=3797（W=119 / E=23 / TB=7），无周期性 WARNING（唯一周期签名是 #584 修复前 P4）。
- **停机/可用性**：4 次 P2（17533s）+ 部署/构建切换 272s + 人工控制台停止 2510s = 20315s ≈ 5h38m35s → **可用性 ≈76.5%**（严格口径 19970s → ≈76.9%）；`!stop` 暂停 653s 不计。
- **#587**：当前构建生产日志证实受理确认先于执行（4 次，早 25–49s）。
- **#589**：证据仍成立（18:55 `16666`/`99990` 各 2 次，多计 `116656`），代码未变（`message_manager.py:344-371, 399-411, 467-477, 534-543`），保持 OPEN；**建议进入修复链**。
- **issue**：唯一 open = #589；未改/未关/未开 issue。
- **新观察**：`21:14:50/52` 同一条带包裹 `:next` 用户命令在同批 backfill 中派发两次（根因路径见 §5），待 triage。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run36-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run36-patrol-report.md`
