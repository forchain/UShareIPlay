# run40 巡检报告（24h 日志复核 + issue 巡检 + 回归复核 + 修复链判定）

- 主控 task：`task_dd9684583b38`；dispatch：`ctx_0e358feb168f`；轮次：run40（2026-12-15 20:0x CST）。
- 时间基准：远端 `2026-12-15 20:05:51 CST`（首轮快照，也是 24h 统计窗口终点；复检 `20:10:06 CST`）；远端健康取证见 [run40-health-report.md](./run40-health-report.md)。**本轮未做服务恢复**（开端及复检均健康）。
- 24h 窗口：**`12-14 20:05:51 → 12-15 20:05:51 CST`**（滚动 24h，按记录时间戳裁剪；先按文件名日期映射到窗口内文件，mtime 仅用于确认文件新旧）。窗口起点处于正常运行段中（前一次 P2 停机 16:27→16:35 已结束），无跨窗停机。
- 当前构建 = **#593（`e7017793a72758ec1bcdd7b8623ae457367f122e`，squash 提交标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）**，部署启动于 `12-15 06:02:14`，logger `06:02:28`，当前 `UShareIPlay.log` 段 `06:02:28 → 20:04:25`（截点后日志仍在增长，复检 `20:08:43`）。
- 历史构建：`#586`（`12-14 21-04-33` 段，窗口内 `20:05:56→21:04:33`）、`#588`（`22-06-59`、`23-12-32`、`23-54-14`、`03-56-39` 段，`21:05:17→03:56:39`）、`#591`（`06-02-04` 段，`03:57:14→06:02:04`）。`12-14 16-27-04` 及更早文件窗口内 0 条（#585 已滚出窗口；12-14 16:27 的 P2 停机也滚出窗口）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。`Traceback` 计数 = 记录文本含 `Traceback` 即计 1。
- 分档沿用【已证实】/【推断】/【未验证】。

> 关键背景：窗口内服务中断共 **6 段、4362s ≈ 1h12m42s**（P2 22:06 `1749s`、人工控制台停止 `2437+73=2510s`、构建切换/部署 `44+35+24=103s`）；当前构建 #593 自 `06:02:28` 起已连续运行约 14h03m，W/E/TB 为 **36/1/0**，全部事件驱动瞬态，无周期性 WARNING；16:54:07 出现 1 次房主礼物事件（`Gift received`，heat_value=0），单次处理无重复，但不构成 #589/#592 的热力贡献 `Heat contribution received` 样本；#587 当前构建新增 5 次正序样本；P4 拒绝分支仍 0 命中；仓库无 open issue，本轮建议不进入修复链。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**10088**，D=4537 / I=5231 / **W=179 / E=25** / C=116，`Traceback`=**7** | 7 个有记录的 UShareIPlay 日志段（§2.1）；chat 日志（现行轮转文件+`chat.log`）n=777（I=717 / C=60 / W=0 / E=0 / TB=0）。 |
| 段 B｜当前构建 #593（06:02:28→20:05:51） | n=**4145**，D=1927 / I=2152 / **W=36 / E=1** / C=29 / **TB=0** | 当前 `UShareIPlay.log`（§2.2.1）；全段无周期签名；`Application stopped`=0、暂停标记=0；复检 `20:08:43` 日志仍增长至 size=395204。 |
| 历史构建段 | n=**5943**，D=2610 / I=3079 / **W=143 / E=24** / C=87 / TB=7 | #586 n=1252（W18/E1）、#588 n=4165（W125/E23/TB7）、#591 n=526（W0/E0/TB0）。 |
| **周期性 WARNING** | **无：当前构建无周期性 WARNING；全窗口未发现时间/轮询驱动型周期签名** | #593 的 37 条 W/E 为事件驱动瞬态（08:26/08:39/08:52/09:32/12:02/14:09/14:39/15:36/15:37/15:40/15:50/16:24/16:27/16:42/16:52/17:00/17:26）；同签名最多 12 次（聊天窗关闭 W 对），相邻间隔 2m41s～4h36m45s 不固定（§2.3）。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | 全窗口所有构建 `rejected by song protection`=0、`retrying (`=0；当前构建 07:00–13:00 整点 Timer playlist 播放均成功启动（14:00 为预设定时 `/radio`，模式 radio）。 |
| **#592/#593 回归** | **无回退证据；生产仍未命中热力贡献尾部重复文本·热力少记场景，AC-E2E 顺延** | 当前构建 #593/e7017793；`chat_backfill`=150（75 对 acquire/release）、`_scan_missed_history`=75，全部无 W/E/TB；`Heat contribution received`=0；16:54:07 的 `Gift received` 为房主礼物（heat_value=0）且仅处理一次（§3.1）。 |
| **#589 回归** | **无回退证据；修复后仍无真实热力贡献（+N heat）礼物事件** | 全窗口 `Heat contribution received`=0（#586 修复前的 18:53–18:56 重复批已滚出本窗口 20:05:51 起点）；#591/#593=0；当前构建仅 16:54:07 房主礼物 1 次（§3.2）。 |
| **#587 回归** | **未回退（当前构建新增 5 次真机样本）** | #593 五次 `:next` 的 `正在添加…` 受理确认均先于 `Clicked next button` 13–23s（09:40、09:49、10:45、11:16、16:03）（§3.3）。 |
| 停机 | **6 段服务中断（窗内），合计 4362s ≈ 1h12m42s** | 窗内 P2（1749s）+ 构建切换/部署（103s）+ 人工控制台停止（2510s）；`!stop` 暂停 653s（进程存活，不计停机）。 |
| **24h 可用性** | **≈94.95%**（严格截窗口径 4186s → ≈95.16%；双标记均在窗内口径 4186s → ≈95.16%） | 全部中断 4362s；严格口径见 §2.4。 |
| issue 巡检 | **无 open issue（`ready-for-agent` + assignee=forchain 为空，全部 open 也为空）** | 2026-12-15 20:05 / 20:14 CST，`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 空；全部 open 空。 |
| **修复链判定** | **不建议进入修复链** | 无 open ready-for-agent issue、无周期性 WARNING、无代码回归；当前构建健康，仅有事件驱动观察项（§6、§8）。 |

> 一句话：**当前构建 #593（`e7017793`）健康、零 Traceback、无周期性 WARNING、无代码回归；#587 当前构建 5 次实测正序通过；16:54 房主礼物事件单次处理无重复，但 #589/#592 热力贡献 AC-E2E 仍无 `Heat contribution received` 样本而继续顺延；24h 可用性约 94.95%；仓库无 open issue，本轮建议不进入修复链。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断“修复保持 / 新问题”以**当前构建 #593（06:02:28 起）**为准，`#586/#588/#591` 作对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不能据此推断发送延迟或断言用户行为。
- **chat 统计文件范围**：本轮取 `chat_2026-12-14_21-03-49.log`、`chat_2026-12-14_21-56-09.log`、`chat_2026-12-14_23-12-15.log`、`chat_2026-12-15_03-43-42.log`、`chat_2026-12-15_06-01-15.log`、`chat.log` 共 6 个现行/近期文件。另一旧文件 `chat_2026-07-09_17-30-04.log`（27MB，mtime `2026-07-09 17:30:04`）内含 `12-14/12-15` 等行，但按文件名与 mtime 早于 2026-12-15，应为更早年份（2025-12-15 等）历史记录，**不计入本轮 24h 窗口**（见 §2.1 备注与 §8）。`UShareIPlay*.log` 同理按文件名年份映射，旧目录文件中没有 12-14/12-15 窗口内 2026 年记录。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成`；`!stop` 暂停（进程存活）不计停机。同时列出部署/构建切换与人工控制台停止等短时服务中断，单独归类。窗口起点无跨窗停机。
- 健康报告已确认：`20:05:51 → 20:10:06` 心跳持续，无 `Application stopped`/重启。

---

## 2. 段 A｜24h 全窗口（`12-14 20:05:51 → 12-15 20:05:51`）

### 2.1 按文件分布（UShareIPlay 合计 10088 条）

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-14_21-04-33.log` | #586 | 1252 | 613 | 609 | 18 | 1 | 11 | 0 | 20:05:56→21:04:33 |
| `UShareIPlay_2026-12-14_22-06-59.log` | #588 | 769 | 341 | 420 | 4 | 2 | 2 | 0 | 21:05:17→22:06:59 |
| `UShareIPlay_2026-12-14_23-12-32.log` | #588 | 1254 | 607 | 589 | 28 | 4 | 26 | 2 | 22:36:08→23:12:32 |
| `UShareIPlay_2026-12-14_23-54-14.log` | #588 | 96 | 12 | 76 | 8 | 0 | 0 | 0 | 23:53:09→23:54:14 |
| `UShareIPlay_2026-12-15_03-56-39.log` | #588 | 2046 | 862 | 1036 | 85 | 17 | 46 | 5 | 23:55:27→03:56:39 |
| `UShareIPlay_2026-12-15_06-02-04.log` | #591 | 526 | 175 | 349 | 0 | 0 | 2 | 0 | 03:57:14→06:02:04 |
| `UShareIPlay.log` | **#593** | 4145 | 1927 | 2152 | 36 | 1 | 29 | 0 | 06:02:28→20:04:25 |
| `UShareIPlay_2026-12-14_16-27-04.log` | #586 | 0 | — | — | — | — | — | — | 末条 16:27:04 在窗口前 |
| `UShareIPlay_2026-12-14_12-21-27.log` / `11-39-35.log` / 更早日志 | #585/#586 | 0 | — | — | — | — | — | — | 全在窗口前 |
| **合计（全窗口）** | — | **10088** | **4537** | **5231** | **179** | **25** | **116** | **7** | — |

- 历史构建小计（#586/#588/#591）：n=**5943**，D=2610 / I=3079 / **W=143 / E=24** / C=87 / TB=7；当前构建 #593：n=**4145**，D=1927 / I=2152 / **W=36 / E=1** / C=29 / TB=0。
- chat 日志窗口合计（现行 6 文件）：n=**777**（D=0、I=717、C=60、W=0、E=0、TB=0）；分布：`chat_2026-12-14_21-03-49.log`(53：I48/C5)、`chat_2026-12-14_21-56-09.log`(51：I45/C6)、`chat_2026-12-14_23-12-15.log`(113：I106/C7)、`chat_2026-12-15_03-43-42.log`(146：I140/C6)、`chat_2026-12-15_06-01-15.log`(19：I19/C0)、`chat.log`(395：I359/C36；窗口时段 06:03:21→20:02:48)。
- 按构建 chat：`#586` 53（I48/C5）、`#588` 310（I291/C19）、`#591` 19（I19）、`#593` 395（I359/C36）。
- 窗口内 chat 日志无 W/E/TB；`chat.log` 中 `Heat contribution`/`GIFT`/`+16666`/`+9999`/`+99990` 计数 0；`chat.log` 无 `skip` 命中；窗口内 `送给` 行 54 条（现行 6 文件口径，含 16:52–16:55 连续礼物爆发与 16:54:07 的 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer 【冒个泡】`；其中少量为主题更新文案行）。
- 备注：旧文件 `chat_2026-07-09_17-30-04.log` 含 565 条 `12-14/12-15` 时间戳行（均 I 级；含 5 条 `送给`），若按 MM-DD 直配会被误算进窗口；其 mtime `2026-07-09` 早于窗口 5 个月，判定为更早年份历史内容【推断】，已排除；未修改该文件。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2 全部列出，按次数排序）

| 签名（数字归一为 N） | 级别 | 24h 次数 | 首末时间（12-14→12-15 CST） | 归属构建 | 是否仍在当前构建 | 定性 |
|---|---|---:|---|---|---|---|
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 19 | 20:46:53 → 00:22:20 | #586:1,#588:18 | 否 | 事件驱动导航兜底，集中在扰动窗口；观察 |
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 16 | 01:12:47 → 17:00:34 | #588:4,#593:12 | **是（12）** | 与下条成对；聊天窗关闭兜底后 press_back 成功；事件驱动，观察 |
| `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 16 | 01:12:48 → 17:00:34 | #588:4,#593:12 | **是（12）** | 与上条成对；12 次间隔 2m41s～4h36m45s 不规则，非周期（§2.3）；观察 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 11 | 20:06:28 → 00:14:55 | #586:4,#588:7 | 否 | 滚动未命中，事件驱动；观察 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 10 | 20:56:59 → 15:36:22 | #586:1,#588:7,#593:2 | **是（2）** | 15:36:14/22 送礼+房管流程关闭按钮瞬态；观察 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 9 | 20:56:10 → 16:24:10 | #586:1,#588:6,#593:2 | **是（2）** | 座位时序瞬态（#593 15:36:04/16:24:10 seat 10）；观察 |
| `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | W | 8 | 20:46:42 → 00:21:18 | #586:1,#588:7 | 否 | 与下条 E 成对，事件驱动；观察 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 8 | 20:46:42 → 00:21:18 | #586:1,#588:7 | 否 | 与上条 W 成对；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 5 | 21:04:33 → 00:11:15 | #586:1,#588:4 | 否 | 座位面板瞬态；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 5 | 21:54:57 → 00:16:01 | #588:5 | 否 | 座位面板瞬态；观察 |
| `_sweep_packs:N - 福袋列表扫描达到 N 屏上限，结果可能不完整` | W | 4 | 20:09:51 → 23:09:18 | #586:1,#588:3 | 否 | 扫描上限提示；观察 |
| `handle:N - Failed to find greet button` | W | 4 | 23:01:27 → 17:26:21 | #588:1,#593:3 | **是（3）** | 欢迎按钮瞬态（#593 08:52:29、16:24:10、17:26:21）；观察 |
| `_perform_swipe:N - Error performing swipe: Traceback … InvalidElementStateException` | E | 4 | 23:04:34 → 00:10:04 | #588:4 | 否 | `Unable to perform W3C actions`，扰动窗口；观察 |
| `wait_for_element_clickable:N - Clickable element party_hall_entry:cn.soulapp.android:id/ivMoreParty not found within N seconds` | W | 4 | 23:53:28 → 23:54:12 | #588:4 | 否 | 房间重建窗口；观察 |
| `enter_party_hall_from_home:N - 未找到派对大厅入口` | W | 4 | 23:53:28 → 23:54:12 | #588:4 | 否 | 与上条成对；观察 |
| `try_enter_existing_party:N - 派对关闭了` | W | 3 | 20:47:14 → 00:03:44 | #586:1,#588:2 | 否 | 自愈；观察 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 3 | 22:37:27 → 00:17:13 | #588:3 | 否 | 在线抽屉瞬态；观察 |
| `wait_for_element_clickable:N - Clickable element message_list:cn.soulapp.android:id/rvMessage not found within N seconds` | W | 3 | 22:41:13 → 00:16:49 | #588:3 | 否 | 聊天页未就绪；观察 |
| `wait_for_element:N - Element message_list:cn.soulapp.android:id/rvMessage not found within N seconds` | W | 3 | 22:41:24 → 00:16:59 | #588:3 | 否 | 与上条成对；观察 |
| `scroll_container_until_element:N - scroll_container_until_element: 容器未找到: message_list` | W | 3 | 22:41:24 → 00:16:59 | #588:3 | 否 | 与上条成组；观察 |
| `wait_for_element_clickable:N - Clickable element room_topic:cn.soulapp.android:id/tvStudyRoomTitle not found within N seconds` | W | 3 | 23:56:09 → 00:10:20 | #588:3 | 否 | 房间信息入口瞬态；观察 |
| `switch_and_click:N - Failed to find clickable element: room_topic` | E | 3 | 23:56:09 → 00:10:20 | #588:3 | 否 | 与 `ensure_open` W 成组；观察 |
| `ensure_open:N - Room info window entry 'room_topic' failed, trying next entry` | W | 3 | 23:56:09 → 00:10:20 | #588:3 | 否 | 与上条成组；观察 |
| `_classify:N - Update topic too frequently, hide edit topic dialog` | W | 2 | 20:51:30 → 00:04:56 | #586:1,#588:1 | 否 | 主题频控保护；观察 |
| `wait_for_element_clickable:N - Clickable element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | W | 2 | 20:51:35 → 00:04:59 | #586:1,#588:1 | 否 | 同一房间信息关闭流程；观察 |
| `wait_for_element:N - Element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | W | 2 | 20:51:37 → 00:05:00 | #586:1,#588:1 | 否 | 与上条成对；观察 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | W | 2 | 20:51:39 → 00:05:02 | #586:1,#588:1 | 否 | 同一房间信息关闭流程；观察 |
| `wait_for_element:N - Element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | W | 2 | 20:51:41 → 00:05:03 | #586:1,#588:1 | 否 | 与上条成对；观察 |
| `ensure_closed:N - close_drawer did not close room info window, falling back to press_back` | W | 2 | 20:51:41 → 00:05:04 | #586:1,#588:1 | 否 | 关闭兜底自愈；观察 |
| `_flush_row:N - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | W | 2 | 20:51:41 → 00:05:04 | #586:1,#588:1 | 否 | 重试计划；观察 |
| `ensure_synced_on_return:N - Room profile not grounded, will retry on next return: Room title element or text not found` | W | 2 | 23:56:09 → 00:03:51 | #588:2 | 否 | 房间重建窗口；观察 |
| `_flush_row:N - Failed to update topic: Failed to find room topic. Will retry in N minute(s).` | W | 2 | 23:57:22 → 00:10:20 | #588:2 | 否 | 与房间重建窗口成组；观察 |
| `verify_current_room:N - Room ID mismatch detected at room_id_event: current=FMN, expected=FMN. Exiting room and recreating party...` | W | 2 | 00:03:06 → 00:03:24 | #588:2 | 否 | 房间 ID 不符，自愈重建；观察 |
| `leave_and_recreate_party:N - Leaving unexpected/unauthorized room and returning to home to recreate party...` | W | 2 | 00:03:06 → 00:03:24 | #588:2 | 否 | 与上条成对；观察 |
| `_handle_occupied_seat:N - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | E | 2 | 00:08:35 → 08:52:28 | #588:1,#593:1 | **是（1）** | 事件驱动座位时序瞬态；观察 |

- n≥2 签名共 **35 个**、合计 **175 条** W/E 记录；其余 **29 条 n=1 签名**（29 条记录）分布在 #588（24 条）、#593（5 条）；#586/#591 无 n=1。当前构建的 5 条 n=1 为 08:39 热力兑换入口/福袋入口缺失 4 条 + 12:02 `soul_webview` stale 1 条（见 §2.2.1）。
- 全部 35 个 n≥2 签名均无固定间隔/整点重复；`_handle_occupied_seat`（`already in seat`）两次相隔约 8h44m；旧构建 W/E 集中在 `20:46–00:22` 房间重建/`!stop` 扰动窗口。

### 2.2.1 当前构建 #593 细节（`UShareIPlay.log`，06:02:28→20:05:51）

| 项 | 计数值 |
|---|---:|
| 记录 | 4145 |
| D / I / W / E / C | 1927 / 2152 / **36 / 1** / 29 |
| Traceback | **0** |
| `Application stopped` / `toggle_paused` / `paused by !stop` | 0 / 0 / 0 |
| `Room verified at startup` | 1（06:02:28，FM18633292） |
| `chat_backfill`（acquire+release） / `_scan_missed_history` | 150（75 对） / 75 |
| `Heat contribution received` / `GIFT_RECEIVE` / `handle_gift_receive` / `cumulative_heat` | 0 / 0 / 2（同一事件 2 行） / 1（同一事件） |
| `dispatch_intake:407 - Gift received from user` | 1（16:54:07，房主礼物，heat_value=0） |
| `正在添加` / `Clicked next button` | 11 / 5（5 次真机 `:next`，见 §3.3） |
| `Online users count mismatch` / `_read_playlist_items:87` / `confirm_seat:653` | 4（全 D） / 0 / 0 |
| `room_name_in_dialog` | 16（全为 D 级 `wait_for_element` Found/not found） |
| `play_mode_key` | 1（07:00:26 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`） |
| `rejected by song protection` / `retrying (` / `Service unavailable` / `retry in` | 0 / 0 / 0 / 0 |
| `Playback started`（Timer playlist / 用户歌单 / 用户歌曲 / Timer radio） | 16（7 Timer playlist + 4 用户歌单 keyword + 4 用户歌曲 + 1 Timer radio） |

**小时分布（#593）**：

| 小时 | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|
| 06 | 35 | 150 | 0 | 0 | 1 | 0 |
| 07 | 37 | 69 | 0 | 0 | 0 | 0 |
| 08 | 251 | 278 | 7 | 1 | 6 | 0 |
| 09 | 220 | 198 | 2 | 0 | 1 | 0 |
| 10 | 94 | 98 | 0 | 0 | 0 | 0 |
| 11 | 233 | 224 | 0 | 0 | 5 | 0 |
| 12 | 109 | 138 | 1 | 0 | 1 | 0 |
| 13 | 52 | 79 | 0 | 0 | 0 | 0 |
| 14 | 247 | 250 | 4 | 0 | 2 | 0 |
| 15 | 246 | 249 | 9 | 0 | 2 | 0 |
| 16 | 300 | 228 | 10 | 0 | 5 | 0 |
| 17 | 65 | 92 | 3 | 0 | 4 | 0 |
| 18 | 30 | 74 | 0 | 0 | 2 | 0 |
| 19 | 0 | 21 | 0 | 0 | 0 | 0 |
| 20 | 8 | 4 | 0 | 0 | 0 | 0 |

**#593 全部 W/E 记录（37 条，逐条）【已证实】**：

```text
12-15 08:26:18 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 08:26:19 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 08:39:05 [W]wait_for_element:66 - Element heat_exchange_entry:cn.soulapp.android:id/tvStepInfo not found within 10 seconds
12-15 08:39:05 [W]open_heat_exchange_entry:306 - Heat exchange entry not found
12-15 08:39:51 [W]wait_for_element:66 - Element pack_entry:cn.soulapp.android:id/tvLbLabelPackNormal not found within 10 seconds
12-15 08:39:51 [W]open_pack_drawer:51 - 未找到福袋入口
12-15 08:52:28 [E]_handle_occupied_seat:1299 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10
12-15 08:52:29 [W]handle:84 - Failed to find greet button
12-15 09:32:34 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 09:32:34 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 12:02:34 [W]wait_for_element_clickable:119 - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul
12-15 14:09:19 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 14:09:19 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 14:39:50 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 14:39:50 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 15:36:04 [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 15:36:14 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 15:36:22 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 15:37:27 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 15:37:27 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 15:40:08 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 15:40:08 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 15:50:08 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 15:50:08 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 16:24:10 [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 16:24:10 [W]handle:84 - Failed to find greet button
12-15 16:24:44 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 16:24:44 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 16:27:28 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 16:27:28 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 16:42:16 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 16:42:16 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 16:52:59 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 16:52:59 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 17:00:34 [W]wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds
12-15 17:00:34 [W]ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back to close chat window (attempt 1/2)
12-15 17:26:21 [W]handle:84 - Failed to find greet button
```

- 事件上下文：
  - 聊天窗关闭 W 对 ×12（08:26、09:32、14:09、14:39、15:37、15:40、15:50、16:24、16:27、16:42、16:52、17:00）：均由 `chat_backfill` 补漏扫描/关闭聊天窗时点击外边 1.0s 内未消失触发，随后 `press_back` 兜底成功（如 16:52:59 `Chat window closed successfully via press_back (attempt 1)`）；属事件驱动自愈，间隔不规则（§2.3）。
  - 08:39 为用户 `@我 兑换福袋` / `@我 房间一共有几个福袋` 命令回复流程（两签名各 1 次）；08:52 为用户 `𝐎𝐫𝐞𝐨.！🍪` 回房/座位事件（08:52:10 `User returned`，随后 E seat 10 + greet W）。
  - 12:02:34 为用户 `@我 notice` 更新房间公告流程中 `soul_webview` Stale element reference（12:02:36 重查成功、12:02:38 `成功设置notice`），仅 1 次。
  - 15:36 为用户 `@我 recommend`/`gift`/`admin`/`seat` 连续命令：15:36:04 `No occupant for seat 10`（`seat_check:10`）；15:36:14/22 `close_button_1` 未在 1.5s 内出现，随后发现 `close_button` 收起送礼弹窗/房管确认框（`dismiss_gift_popup`/`dismiss_admin_confirm`）；15:36:12 `已点击赠送, gift_name: 怦然心动 soul_points: +12灵魂力`。
  - 16:24 用户 `@我` 礼物/房管/座位命令与 `𝐎𝐫𝐞𝐨.！🍪` 座位检查（seat 10 无 occupant + greet W）；17:26 为 `Souffle` 回房 create user + greet W。
- C=29 为 `update_online_users`/`handle` 的进出房/回归/创建用户记录事件（非主日志热力公告；主日志 C 级无 `Heat` 行）。
- 整点 Timer 与用户关键词（#593）：07:00:41 / 08:00:39 / 09:00:55 / 10:00:41 / 11:00:44 / 12:00:55 / 13:00:50 `Playback started: mode=playlist, song=, requester=Timer`；14:00:01 `Triggering timer radio_14` → 14:00:23 `Playback started: mode=radio, song=明明很爱你, requester=Timer`；09:00:02 `Keyword '舒缓' executed by Timer`、11:00:01 `Keyword '欧美'`、12:00:03 `Keyword '专注'`、13:00:02 `Keyword '旋律'`；09:08:02 `Keyword '播放' executed by 蛋蛋` → 09:08:24 `Playback started: mode=song, song=Bossa Antigua`；11:10:30 `Keyword '播放' executed by 蛋蛋` → 11:10:50 `Playback started: mode=song, song=BMF (Explicit)`；14:10:59/15:41:13/15:44:42 `𝐎𝐫𝐞𝐨.！🍪` 触发 `旋律`/`舒缓`/`旋律` 歌单；14:29:43 `Sugar` → 14:30:19 歌单；15:51:58 `石径`（Tate）、16:11:54 `Underneath The Stars`（Tate）。全程无失败、无重试、无歌单保护拒绝。
- 14:30:19 `stop:94 - Timer manager stopped` 为用户 `@我 timer` 命令（14:29:44–14:30:19 `6/6 commands processed`，回复 `功能已停止`），非进程停止；随后 14:30:20–30 正常更新主题/公告。
- **16:54:07 房主礼物事件（新观测）**：`[I]dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` → `[I]handle_gift_receive:482 - User '不约儿童~𝓨o🐏🐏' status after gift/heat processing: level=L22, cumulative_heat=5580108` → `[I]handle_gift_receive:489 - Enqueued thank-you message '@𝐎𝐫𝐞𝐨.！🍪 谢谢' to MessageQueue`；16:54:14 `send_message` 发送感谢，16:54:16 `Own message skipped`。仅 1 次 dispatch、`Heat contribution received` 未出现（heat_value=0 的 `record_owner_gift` 分支）；chat.log 同事件仅 1 条 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer 【冒个泡】`；无重复派发。
- `chat_backfill` 75 对（06:03 起至 20:02:35）均正常 acquire/release，`_scan_missed_history` 75 条 `last_chat=…` 均正常解析；无该路径 W/E/TB（#592/#593 修复后的主要生产观测窗口，详见 §3.1）。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #593 是否存在周期性 WARNING | **否【已证实】** | #593 全段 W=36 / E=1 / TB=0；W/E 为事件驱动瞬态（聊天窗关闭成对 W ×12、08:39 入口缺失、08:52/15:36/16:24 座位瞬态、12:02 stale、17:26 greet）；同签名最多 12 次（聊天窗关闭成对），相邻间隔：66m16s、4h36m45s、30m31s、57m37s、2m41s、10m00s、34m36s、2m44s、14m48s、10m43s、7m35s，不固定、无整点重复。 |
| 全窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | #586/#588 的 W/E 全部集中在 `20:46–00:22` 房间重建/`!stop` 扰动窗口与事件驱动瞬态；无固定间隔、无整点重复。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | 当前构建 07:00–13:00 均成功启动播放；14:00 为预设定时 `/radio` 正常执行；全构建 `rejected by song protection`=0、`retrying (`=0。 |
| 旧构建 #584 的 P4 整点 WARNING | **已滚出当前 24h 窗口，窗口内无命中** | 窗口起点 `12-14 20:05:51`；全窗口拒绝/重试计数 0。 |
| 近似定周期但非周期缺陷 | 聊天窗关闭 W 对在 `15:37–17:00` 集中于 7 次（间隔 2m41s/10m00s/34m36s/2m44s/14m48s/10m43s/7m35s） | 由 `delta.missed` 事件触发补漏扫描（`message_content.handle`），非定时器/轮询；`press_back` 兜底均成功，无连续失败，无固定周期；观察项。 |
| P4 / AC-PROD 状态 | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retrying (`=0；无假 W 只能作旁证，拒绝分支未触发。 |

### 2.4 停机时间线与 24h 可用性

窗口 `12-14 20:05:51 → 12-15 20:05:51`（86400s）内的服务中断：

| # | 起（最后记录/stop） | 止（logger 设置完成/首记录） | 窗内时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-14 21:04:33 | 21:05:17 | 44s | #586→#588 部署切换（run35 合并后部署，沿用 run37/run38/run39 记录） | `Application stopped` 21:04:33；`logger 设置完成` 21:05:17 |
| 2 | 12-14 22:06:59 | 22:36:08 | 1749s | **P2**：Note9 `getprop` `adbExec` 60000ms 超时 → RemoteDisconnected → Appium 退出；Appium 于 22:35:47 重启 | `_init_driver` 22:06:56/58 ×2；`Application stopped` 22:06:59；`logger 设置完成` 22:36:08 |
| 3 | 12-14 23:12:32 | 12-14 23:53:09 | 2437s | 人工控制台停止（`Entering console mode…` → 停止监控）【推断：人工操作】 | `start_monitoring:367/370`、`stop:407` 23:12:32；下一 run `logger 设置完成` 23:53:09 |
| 4 | 12-14 23:54:14 | 23:55:27 | 73s | 人工控制台停止/重启（短 run 仅 ~65s） | `start_monitoring:367/370`、`stop:407` 23:54:14；`logger 设置完成` 23:55:27 |
| 5 | 12-15 03:56:39 | 03:57:14 | 35s | #588→#591 部署切换（run36 修复 b86fb0e 部署） | `Timer manager stopped`/`Application stopped` 03:56:39；`logger 设置完成` 03:57:14 |
| 6 | 12-15 06:02:04 | 06:02:28 | 24s | #591→#593 部署切换（run37 修复 e701779 部署） | `UShareIPlay_2026-12-15_06-02-04.log` 末条 06:02:04；`docs/patrol/run37-deploy-report.md` §3.3 记录 06:02:04 `kill -TERM`；无 `Application stopped`（SIGTERM 直接终止）；`logger 设置完成` 06:02:28 |

- 分类合计（窗内）：**P2 = 1749s**；部署/构建切换 = 44 + 35 + 24 = **103s**；人工控制台停止/重启 = 2437 + 73 = **2510s**。
- **全部服务中断 = 1749 + 103 + 2510 = 4362s ≈ 1h12m42s（占 24h 5.05%）→ 可用性 ≈ 94.95%**（窗内在线上 86,400−4,362=82,038s ≈ 22h47m18s）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`，按窗内重叠截断）：22:06 P2 1749s + 23:12 人工停止 2437s = **4186s ≈ 1h09m46s → 可用性 ≈ 95.16%**。若要求 `Application stopped` 与 `logger 设置完成` 两个标记都落在窗口内：本窗口无跨窗中断，同样 **4186s → 可用性 ≈ 95.16%**。
- **`!stop` 暂停（进程存活，不计停机）**：`22:47:24–22:48:18`（54s）、`23:56:08–23:56:10`（2s）、`23:57:54–23:58:40`（46s）、`23:58:59–00:02:56`（237s）、`00:11:11–00:12:43`（92s）、`00:14:54–00:16:01`（67s）、`00:18:35–00:20:23`（108s）、`00:22:25–00:23:12`（47s），合计 **653s**（全部在 #588；每次均 `paused: False` 恢复；当前构建 #593 无暂停）。
- 多于 300s 的非停机静默间隔（无 `Application stopped` 或为停机前静默，进程存活）：`12-14 21:55:52–22:06:56`(664s，停机前静默，随后 `_init_driver` 失败)、`12-15 02:04:10–02:09:52`(342s)、`03:15:55–03:21:12`(317s)、`03:24:45–03:31:31`(406s)、`03:39:31–03:46:00`(389s)、`05:27:51–05:37:45`(594s)、`07:35:25–07:43:15`(470s)、`10:03:31–10:09:39`(368s)、`11:31:04–11:37:13`(369s)、`11:44:12–11:49:15`(303s)、`11:49:15–11:55:38`(383s)、`12:12:48–12:18:22`(334s)、`12:25:08–12:47:45`(1357s)、`12:48:43–13:00:01`(678s)、`13:04:38–13:09:56`(318s)、`13:33:04–13:38:50`(346s)、`16:45:53–16:51:17`(324s)、`17:34:10–17:39:22`(312s)、`17:39:22–17:45:01`(339s)、`18:07:36–18:13:42`(366s)、`19:40:03–19:45:45`(342s)，属事件驱动无记录，不计停机。
- 对比 run39（窗口 `12-14 15:06:23→12-15 15:06:23`）：可用性 ≈94.10% → ≈94.95%。变化原因：`12-14 12:21` P2 尾段 247s 与 `16:27` P2 488s 已滚出窗口（−735s）；`21:04` 44s、`22:06` 1749s、`23:12` 2437s、`23:54` 73s、`03:56` 35s、`06:02` 24s 仍在窗口内。当前构建 #593 已有约 14h03m 健康在线。
- 备注：窗口起点 `20:05:51` 处于正常运行段（`12-14 16:35:12` 起的 #586 段内，首条窗内记录 `20:05:56`），无跨窗停机重叠。

#### 22:06 P2 原始证据（窗口内唯一 P2）

- `UShareIPlay_2026-12-14_22-06-59.log` 尾部 `_init_driver:445` 22:06:56/58 ×2（`初始化 Appium Remote Driver 失败: [网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723) … Error getting device platform version` / `Connection aborted. RemoteDisconnected`）→ `stop:407 - Application stopped` 22:06:59 → 下一段 `logger 设置完成` 22:36:08。
- 与 run38/run39 一致，为外部 Note9/adb 链路超时导致 Appium 不可用，非业务代码回归；本轮未重取完整 adb 诊断全文（沿用 run37/run38）。

---

## 3. 当前构建 #593 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | 当前 run 自 `06:02:28` 连续运行 ~14h03m（至 20:05:51 首轮；复检 20:10:06 仍健康），无重启；`Application stopped`=0、暂停标记=0；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **P4 / AC-PROD** | 全窗口 `rejected by song protection`=0、`retrying (`=0；#593 整点 07:00–13:00 Timer playlist 均成功（14:00 为预设定时 `/radio`）（§2.2.1） | 无假 W；拒绝分支未触发 → **仍未验证** |
| **#592/#593 回归** | 见 §3.1：HEAD `e7017793` 部署；#593 `chat_backfill`=150（75 对）、`_scan_missed_history`=75，无 W/E/TB；`Heat contribution received`=0；16:54:07 房主礼物单次处理 | 无回退证据；未命中热力贡献礼物尾部重复文本场景（AC-E2E 顺延） |
| **#589 回归** | 见 §3.2：窗口内 `Heat contribution received`=0；#591/#593=0；16:54:07 为 heat_value=0 的房主礼物，单次 | 无回退证据；修复后真机热力贡献事件仍未命中 |
| **#587 回归** | 见 §3.3：#593 五次 `正在添加…` 均先于 `Clicked next button` 13–23s（含新增 16:03 一次） | 未回退（当前构建新增 5 次真机样本通过） |
| 错误面 | #593 段 W=36 / E=1 / TB=0，全为事件驱动瞬态（§2.2.1）；无 E Traceback | 通过 |
| P3 在线人数不一致 | `Online users count mismatch` #593=4（12:48:25、14:39:18、16:03:47、18:40:35，均 D 级 `Retrying once...`）；窗口内共 26 条（#593:4，其余在历史构建） | 保持观察（#593 已逐条核级别为 D） |
| run24 `room_name_in_dialog` | #593 共 16 条全部 D 级（本轮逐条级别复核）；窗口 38 条 | 通过（保持 D 级） |
| `play_mode_key` | #593 1 条 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`（07:00:26），无 drift 告警 | 通过 |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 房间校验/重建 | #593 `Room verified at startup`=1（06:02:28 FM18633292），无 mismatch；#588 00:03:06/24 Room ID mismatch → `leave_and_recreate_party` → 自愈（仍在窗口内） | 事件驱动、自愈成功（观察项） |
| 座位瞬态 | #588 `No occupant for seat N`（6 次）+ 00:08:35 E `Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`；#593 08:52:28 同用户同座位 E 1 次 + greet W、15:36:04/16:24:10 `No occupant for seat 10` ×2 + greet W ×1（16:24:10） | 事件驱动、观察项 |
| 旧 UI Traceback | #588 TB=7 全在 `23:04–00:16`（4 `_perform_swipe` InvalidElementStateException + 2 `expand_rescan_and_collapse` StaleElementReferenceException + 1 `click_element_at` StaleElementReferenceException），`00:16:38` 后无 E/TB；#593 TB=0 | 事件驱动、已自愈（观察） |
| 新增观察：soul_webview stale W | #593 12:02:34 `wait_for_element_clickable:119 - Stale element reference for soul_webview`（notice 更新流程），2s 后重查成功、12:02:38 `成功设置notice`；仅 1 次 | 事件驱动、自愈（观察） |
| 新增观察：16:54:07 房主礼物事件 | `Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 单次；`handle_gift_receive` 处理一次（level=L22, cumulative_heat=5580108）、感谢消息 1 条（16:54:14 发送）；无重复 dispatch | 单次正常（非热力贡献事件） |

### 3.1 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **代码/部署状态【已证实】**：
  - 远端 `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`，`git log -1 --oneline` = `e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`；分支 `main`。
  - 本地仓库 `main`（`a5656a3` docs 归档提交）已包含 `e701779`（`git merge-base --is-ancestor e701779 HEAD` 通过）；`git show -s e701779` 提交时间 `2026-12-15 06:00:57 +0800`。
  - run37 部署报告（`docs/patrol/run37-deploy-report.md` §3.4/§4）记录 `e7017793` 于 06:02:14 部署，新进程 PID `1973528/1973557/1973560` 与本次 `ps` 完全一致。
- **当前构建生产路径观测【已证实】**：
  - #593 段 `chat_backfill` = 150 条（75 对 `[ui_lock] acquired/released: chat_backfill`），`_scan_missed_history:610` = 75 条（06:03 起至 20:02:36，最新条 `last_chat=【超级大汉堡】恭喜 枯木木木木 获得价值 30999 Soul币的奖品，快来试试你的好运吧！`）；扫描消息覆盖普通聊天/进房/指令/系统公告/礼物聊天行（如 16:53:02 `last_chat=souler[𝐎𝐫𝐞𝐨.！🍪]送给Chainer等4人`、16:54:18 `last_chat=souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer`）；期间 37 条 W/E 均与本路径无关（聊天窗关闭、热力兑换入口、福袋入口、座位时序、soul_webview stale、greet button），**无 `_scan_missed_history` / `render` / `gesture` 相关 W/E/TB**。
  - 75 次扫描期间未出现重复 dispatch 报错或异常；`dispatch_intake:377 - Own message skipped` 为自身消息正常抑制（含 16:54:16 对 16:54:14 感谢消息的抑制）；无重复执行证据。
  - 窗口内无 `chat_backfill` 相关 Traceback。
- **新礼物事件（严格区分）**：16:54:07 `dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 走的是 heat_value=0 的房主礼物分支（`record_owner_gift`），`Heat contribution received`=0、`GIFT_RECEIVE`=0；chat.log 对应 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer 【冒个泡】` 只有 1 条，`handle_gift_receive` 只处理一次、感谢消息只入队 1 条。**这不是 #592 的「尾部重复文本·热力值少记」探针场景，也不是 #589 的热力贡献重复 dispatch 场景**；可视为「房主礼物路径单次处理正常」的旁证。
- **结论：75 次补漏扫描路径观测均无错误，未见 #592 修复回退；#592 的原 E2E 场景仍需真实热力贡献礼物事件补验（AC-E2E 顺延）。**

### 3.2 #589 复核（窗口内无热力贡献样本）

- 窗口内全部 `Heat contribution received` = **0**（全构建、含 #593）；`GIFT_RECEIVE`=0、`handle_gift_receive` 仅 16:54:07 房主礼物 2 行（同一事件，heat_value=0，`cumulative_heat=5580108`），无 `+N heat` 行。
- run39 窗口内 12-14 18:53–18:56 的 `#586` 7 条热力贡献（含 `+16666`/`+99990` 重复批）已在本次 24h 窗口起点 `12-14 20:05:51` 之前，全部滚出。
- 当前构建 #593：`Heat contribution received`=0、`handle_gift_receive`=2（同一房主礼物事件）、`cumulative_heat`=1（同一事件）、`GIFT_RECEIVE`=0；#591 段同样 0；#588 段同样 0。**结论：未见 #589 回退；但修复后仍无真实热力贡献礼物事件，AC-E2E 真机验证仍未命中。**

### 3.3 #587 复核（未回退，当前构建 5 次新样本通过）

#593 当前构建 5 次 `:next` 受理确认均先于 `Clicked next button`【已证实】：

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---|
| 12-15 09:40:28 `The Lemonade Song @蛋蛋` | 09:40:47 | 19s |
| 12-15 09:49:23 `KT Tunstall Suddenly I See @Tate` | 09:49:40 | 17s |
| 12-15 10:45:00 `Down In Flames AJ Mitchell @Tate` | 10:45:13 | 13s |
| 12-15 11:16:25 `A Way Lotte Kestner @Tate` | 11:16:40 | 15s |
| 12-15 16:03:00 `花洒 @蛋蛋` | 16:03:23 | 23s |

- 当前构建 `Clicked next button` 总计 5 次、`正在添加` 受理消息 5 次（11 条含自身消息回落抑制行），五次均 `clicked next` 仅 1 次，无同批重复执行；前 4 次与 run39 记录一致，第 5 次（16:03）为 run39 窗口后新增样本。
- **结论：#587 未回退，当前构建新增 5 次真机样本全部正序通过。**

---

## 4. issue 巡检结果（只读）

### 4.1 过程与账号

- 复核时间：**2026-12-15 20:05 / 20:14 CST**（本地 `date` 输出）。
- `gh auth status`：current active account = `forchain`（已与 `origin` 用户名 `forchain` 一致）；`gh api user --jq .login` → `forchain`。本轮**未切换账号**。
- 执行命令（原文）：

```text
gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent
gh issue list --repo forchain/UShareIPlay --state open --limit 50
gh api user --jq .login
```

### 4.2 查询结果【已证实】

| 查询 | 结果 |
|---|---|
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` | **空（无输出，RC=0）** |
| `gh issue list --repo forchain/UShareIPlay --state open --limit 50` | **空（无输出，RC=0）** |
| `gh api user --jq .login` | `forchain` |

### 4.3 结论

- **本轮没有 open + `ready-for-agent` + assignee=`forchain` 的 issue；仓库当前没有任何 open issue。**
- 本轮**未创建、未关闭、未修改任何 issue**。

---

## 5. 上一轮遗留观察项与当前构建新观察项

| 编号 | 项 | 本轮结论与证据 | 是否进入修复链 |
|---|---|---|---|
| **#592/#593** | 快照重叠物理行身份消歧（run37 修复） | **已部署（e7017793）；当前构建 75 次补漏扫描无异常/W/E/TB；仍无热力贡献 `Heat contribution received` 事件，原 E2E 场景尚未生产复测；16:54 房主礼物单次处理 | 否（已修，回归观察） |
| AC-PROD / P4 | #585 非歌单拥有者 + Timer 整点 playlist 拒绝窗口 | **仍未验证**：窗口 `rejected by song protection`=0、`retrying (`=0；当前构建整点 07:00–13:00 Timer playlist 全部成功（14:00 为定时 radio） | 否（验证项） |
| P2 | Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 | **窗口内仅 1 段 P2（12-14 22:06，1749s）；此后约 22h 无新增；属外部链路，非业务代码** | 否（运维/设备侧） |
| #589 回归 | 修复后同批 `GIFT_RECEIVE` 是否重复 dispatch | **无回退证据；修复后未触发真实热力贡献事件**（#591/#593=0；窗口内 Heat contribution=0）；16:54 房主礼物 heat_value=0，仅处理 1 次 | 否（需真机热力礼物事件补验 AC-E2E） |
| #587 回归 | 受理确认先于 `play_next` | **【已证实】未回退**：#593 5 次新样本 13–23s（§3.3） | 否 |
| `:next` 同批重复执行 | run36 §5 `21:14:50/52` 同命令执行两次 | **当前构建未复现**：#593 5 次 `:next` 均单次执行、`Clicked next button`=5 与受理 5 次一致；根因仍未确认 | 否（观察/待 triage） |
| AC-E2E 真机 | #589/#592 真机热力贡献礼物会话验证 | **仍未命中**：当前构建 `Heat contribution received`=0；chat 有大量 `送给` 礼物行（16:52–16:55 爆发等）但主日志仅 16:54:07 一条 heat_value=0 房主礼物；顺延 | 否（验证项） |
| N4 | Appium 失效重试只写 stdout、停机日志静默 | 窗口内 `Service unavailable`=0；`retry in`=6（全在历史构建，#593=0），沿用历史 `_flush_row` 主题/notice 消息；P2 期间主日志静默与上轮一致 | 否（观察） |
| O15 | P2 后密集重试 | `_init_driver` 每个 P2 2 次（窗口内 22:06 共 2 次），无密集重试 | 否（观察） |
| O16 | Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal；沿用观察 | 否（观察） |
| O17 | `C-c` 卡 `threading._shutdown` | 本轮巡检未触发；run37 部署 06:02:04 直接用 `kill -TERM`；窗口内无新 SIGINT 样本 | 否（观察） |
| N2 | 无守护（systemd/crontab） | 未复查；P2 恢复 + 部署均人工，沿用运维风险 | 否（观察） |
| 新观察 A | #593 08:39 热力兑换入口/福袋入口 not found | 用户 `@我 兑换福袋` / `@我 房间一共有几个福袋` 触发；两签名各 1 次，事件驱动、无重复 | 否（观察） |
| 新观察 B | #593 聊天窗关闭兜底 W 成对 ×12（08:26…17:00）；08:52 座位已占用 E + greet W；15:36/16:24 seat 10 无 occupant + close_button_1 W ×2 | 各次均 `press_back` 后成功关闭、无重复周期；座位瞬态均由用户命令/回房事件驱动 | 否（观察） |
| 新观察 C | #593 12:02:34 `soul_webview` Stale element reference W | 12:02 notice 更新流程中 1 次，12:02:36 重查成功、12:02:38 `成功设置notice`；事件驱动自愈 | 否（观察） |
| 新观察 D | #593 14:30:19 `Timer manager stopped` 无 `Application stopped` | 用户 `@我 timer` 命令正常关闭定时器（`command:timer` → `功能已停止`），非停机；同轮 22:06:59 等旧构建同类为停机/人工控制台操作 | 否（观察） |
| 新观察 E | #593 16:54:07 房主礼物事件 `Gift received`（heat_value=0） | `dispatch_intake:407` 单次；`handle_gift_receive` 处理一次、感谢消息一条、16:54:14 发送；无重复派发；非热力贡献事件 | 否（观察） |
| 新观察 F | 15:36 `close_button_1` W ×2（1.5s 未出现） | 随后 `close_button` 找到并关闭送礼弹窗/房管确认框（`dismiss_gift_popup`/`dismiss_admin_confirm`）；事件驱动自愈 | 否（观察） |
| 旧观察 P3 / run24 / `play_mode_key` / #576 / #577 | P3 #593 4 条全 D；run24 #593 16 条全 D；`play_mode_key` 仅 INFO 自愈（1 条）；#576/#577 0 命中 | 保持观察 | 否（保持） |
| 杂散文件 | `logs/160`、`logs/\[W\]` 仍存在（131B，历史遗留） | 未查看、未清理 | 否（观察） |
| 旧聊天日志异常 | `chat_2026-07-09_17-30-04.log`（27MB，mtime 2026-07-09）含 `12-15 …` 行 | 按 mtime 应属更早年份历史内容；已从 24h 统计排除；未修改/未清理 | 否（观察） |

---

## 6. 问题分级清单与「本轮不修」清单

### 6.1 问题分级

**P0/P1（本轮必修代码问题）**
- **无**。当前构建 #593 W=36/E=1/TB=0 全部为事件驱动瞬态，无周期性 WARNING；无 open ready-for-agent issue；#587/#588/#592/#593 修复无回退证据。

**P2（外部链路/外部设备，非业务代码）**
- **Note9 `adbExec`/`getprop` 超时导致 Appium 退出**：窗内 `12-14 22:06`（1749s），窗口内合计 1749s；此前 `16:27`（488s）已滚出窗口。根因在外部 Note9/adb/Tailscale 链路；恢复靠人工/运维重启 Appium + SharePlay（N2 无守护，沿用 run35/run36 结论，本轮未复查 systemd/crontab）。

**P3（观察 / 建议修 / 待 triage）**
- **#593 08:39 热力兑换入口/福袋入口缺失**（用户命令触发，事件驱动，bot 已回复未找到入口；两签名各 1 次）。
- **#593 聊天窗关闭兜底 W ×12 对**（08:26…17:00，均由 `chat_backfill`/关闭收尾触发，`press_back` 成功后关闭；间隔不固定；15:37–17:00 较集中）。
- **#593 座位/greet 瞬态**：08:52 座位已占用 E + greet W；15:36:04/16:24:10 seat 10 无 occupant W；15:36:14/22 `close_button_1` W；16:24:10/17:26:21 greet W（均自愈）。
- **#593 12:02 `soul_webview` stale W ×1**（notice 更新流程，2s 后重查成功）。
- **#593 16:54:07 房主礼物事件**：单次处理正常（非热力贡献）；观察后续是否有热力贡献事件。
- **`:next` 同批重复执行观察**：当前构建 5 次均单次；根因未确认，待协调者 triage。
- **#588 UI Traceback=7**：`_perform_swipe` `InvalidElementStateException`×4、`expand_rescan_and_collapse` `StaleElementReferenceException`×2、`click_element_at` `StaleElementReferenceException`×1，全在 `23:04–00:16` 扰动窗口，`00:16:38` 后无复发；#593 段 0 → 观察。
- **房间重建/自愈事件**：00:03:06/24 Room ID mismatch → `leave_and_recreate_party` → 自愈；23:55–00:10 `room_topic`/`ensure_synced_on_return`/`_flush_row` 瞬态随之自愈 → 观察。
- **seat 9/10 瞬时**：#588 `No occupant for seat N` 6 次 + 00:08:35 E already in seat 10；#593 08:52:28 同用户同座位 E 1 次、15:36:04/16:24:10 seat 10 无 occupant W ×2 → 事件驱动、观察。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | 窗内 P2 期间主日志静默；`Service unavailable`=0，`retry in` 6 条全在历史构建 | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / 退出 | run37 部署 06:02:04 用 `kill -TERM`；本轮巡检未触发 | 观察 |
| O15 P2 失败后密集重试 | `_init_driver` 每 P2 2 次（窗口内 2 次），无密集重试 | 观察 |
| N2 无守护 | 未复查；P2 + 部署恢复均人工 | 观察（运维风险） |
| P3 在线人数不一致 | #593 4 条全 D；窗口 26 条 | 保持观察（#593 已逐条核级别） |
| run24 `room_name_in_dialog` | #593 16 条全 D 级，无 W | 保持 |
| `play_mode_key` | 仅 INFO 自愈 `unknown -> random`（1 条） | 保持 |
| #576 / #577 | 0 次 | 保持 |

**已修复保持**
- **#592（PR #593 / e7017793）**：已部署；当前构建补漏路径 75 次运行无 W/E/TB、无 Traceback；未见回退。原热力贡献礼物 E2E 场景未命中，AC-E2E 顺延。
- **#591 / #589**：修复保持部署；当前窗口无真实热力贡献事件（`Heat contribution received` #593=0），16:54 房主礼物单次处理但不能替代热力贡献样本，AC-E2E 仍顺延，无回退证据。
- **#587**：#593 新增 5 次实测正序通过，未回退。
- **#585 / #584（P4 歌单保护）**：窗口内 `rejected by song protection`=0、`retrying (`=0；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 6.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 1 段 P2 Appium/设备链路停机（22:06 1749s） | **不修代码** | 根因在外部 Note9 `adbExec`/getprop 60s 超时 + Appium 退出；非业务周期缺陷；需运维/设备侧处理（N2/O15/O16） |
| 23:12 / 23:54 人工控制台停止与 23:53 `party_hall_entry` 缺失 | **不修代码** | 人工干预/房间重建窗口；重启后已自愈 |
| #588 UI Traceback=7（`InvalidElementStateException` / `StaleElementReferenceException`） | **不修（观察）** | 事件驱动、集中在 23:04–00:16 扰动窗口、00:16:38 后无复发、已自愈；#593 段 0 |
| 00:03 房间 ID 不符与重建 | **不修** | 自愈流程成功 |
| `!stop` 暂停 653s | **不修** | 操作者控制台行为，进程存活，不计停机 |
| 14:30 `Timer manager stopped` | **不修** | 用户 `@我 timer` 正常停定时器，非进程停止 |
| #593 08:39 入口缺失、聊天窗兜底 W×12 对、座位/greet 瞬态、12:02 stale W、15:36 close_button_1 W | **不修（观察）** | 事件驱动、无固定周期、已自愈/已有回复 |
| 16:54 房主礼物单次事件 | **不修（观察）** | 单次派发、单次处理、感谢消息一条；无重复或异常 |
| `:next` 同批执行两次 | **本轮不修（观察/待 triage）** | 当前构建未复现（5 次均单次）；根因（用户连发 vs 扫描重发）未确认 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #592/#589 AC-E2E | **不修（验证项）** | 需等待真实热力贡献礼物事件窗口；当前无生产样本 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` | **不动（观察）** | 历史文件（mtime 2026-07-09），与本轮 24h 窗口无关；按边界不清理 |

---

## 7. 修复链判定

### 7.1 判定：**不建议进入修复链（本轮无必修项）**

理由：
1. **无 open 且 `ready-for-agent` 的 issue**：`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 为空，全部 open issue 亦为空；`#592` 已由 run37 PR #593 修复、合并、关闭，仓库无待修 issue。
2. **无周期性 WARNING**：当前构建 #593 的 36 W / 1 E 是事件驱动瞬态（同签名最多 12 次、间隔 2m41s–4h36m45s 不固定），无时间/轮询驱动周期签名；Traceback=0。
3. **无代码回归**：#592/#593 补漏路径在当前构建 75 次运行无异常；#587 在当前构建 5 次实测通过；#589 无新热力贡献样本但无回退证据；P4 拒绝分支未触发（仍未验证）。
4. **当前构建健康**：Appium 200/ready、adb 双设备在线、三件套进程稳定、主日志持续增长；无恢复动作。
5. **16:54 房主礼物为正常单次处理**，不构成新缺陷，也不满足 AC-E2E 热力贡献场景。

### 7.2 若协调者仍要求进入修复链

- **无可指定修复范围**（无 issue、无周期性告警、无回归）。
- 可选后续验证（非代码修复）：等待真实热力贡献礼物事件窗口补验 #589 与 #592 的 AC-E2E；等待 P4 拒绝窗口验证 AC-PROD；运维侧关注 Note9 adb 链路与 N2 无守护；观察聊天窗关闭兜底 W 对频率趋势。

---

## 8. 未验证 / 疑点与下一轮关注点

| 项 | run39 分档 | run40 状态 | 说明 |
|---|---|---|---|
| #592 修复生产 E2E | 【未验证】 | **仍未验证** | #593 有 75 次 `chat_backfill`/`_scan_missed_history`，但 `Heat contribution received`=0；16:54:07 为 heat_value=0 房主礼物单次处理；需真实热力贡献礼物事件补验 |
| #589 修复后真机复测（AC-E2E） | 【未验证】 | **仍未验证** | #593 `Heat contribution received`=0、`GIFT_RECEIVE`=0；窗口内已无 18:55 重复批（滚出窗口）；需真实热力贡献事件 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | **仍未验证** | 拒绝分支 0 命中；需命中「非歌单拥有者 + Timer 整点 playlist」窗口 |
| 22:06 P2 完整诊断段 | 【沿用 run37】 | **仍未验证（沿用）** | 本轮复核计数/标记（`_init_driver` ×2 + `Application stopped` + logger）+ 窗口内 1749s；未重取完整 adb 诊断全文 |
| #591→#593 为 `kill -TERM` 停止 | 【已证实（跨文档）】 | **已验证（沿用跨文档）** | 本轮窗口内 06:02:04→06:02:28 24s；日志无 `Application stopped`，run37-deploy-report §3.3 记载 06:02:04 `kill -TERM` |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | **未复查（沿用）** | 本轮未复核该历史样本；当前构建 #593 5 次均单次 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | **仍未验证** | 窗口内无真实用户 `/skip`（当前 log `!skip`=0、`/skip`=0，chat.log `skip`=0） |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | **仍未验证** | 窗口内 `cancelled by administrative`=0 |
| N2 / O16 / O17 / O15 等遗留观察项 | 【本轮未复查】 | **仍未复查（沿用）** | 沿用 run35–run39 结论；需要时下一轮补查 |
| `logs/160`、`logs/\[W\]` 杂散文件 | 【未验证】 | **仍未验证** | 仍存在（131B），未查看内容、未清理 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` 含 12-15 行 | —（新发现） | **【推断：更早年份历史】** | 文件 27MB、mtime 2026-07-09；按 mtime 早于 2026-12-15，应属 2025-12-15 等旧记录；已从窗口统计排除，未修改 |
| n=1 历史 W/E 签名 | 【已统计未逐条定性】 | **已统计（29 个 n=1）** | #588:24、#593:5；当前构建 5 条已在 §2.2.1 列明 |
| 可用性口径差异 | 【口径说明】 | **口径说明（更新）** | 全中断口径 4362s→94.95%；严格截窗 4186s→95.16%；双标记均在窗内 4186s→95.16%；差异为构建切换 103s（44+35+24）与人工短重启 73s 等短时中断 |
| 新增：16:54:07 房主礼物事件 | —（新发现） | **【已证实】单次正常** | heat_value=0，非热力贡献；`handle_gift_receive` 一次、感谢消息一条；不能作为 #589/#592 热力贡献 AC-E2E 证据 |
| 新增：聊天窗关闭兜底 W 对 ×12 | —（新发现/趋势） | **【已证实】事件驱动自愈** | 12 次间隔不规则；15:37–17:00 集中于 7 次；与 `chat_backfill` 扫描相关，非定时轮询；下一轮观察频率 |
| 新增：15:36 `close_button_1` W ×2 | —（新发现） | **【已证实】自愈** | 送礼/房管流程中 1.5s 内未出现，随后找到 `close_button` 收起弹窗 |

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`e7017793` / #593，Appium 200/ready，adb 两台 device，三件套 `06:02:14` 起稳定，日志复检 `20:08:43` 活跃）；**本轮未做恢复**。
- **24h 日志**：n=10088（W=179 / E=25 / TB=7）；当前构建 #593 n=4145（D=1927 / I=2152 / W=36 / E=1 / C=29 / TB=0），无周期性 WARNING；历史构建 n=5943（W=143 / E=24 / TB=7）。
- **停机/可用性**：1 段 P2（1749s）+ 构建切换/部署 103s + 人工控制台停止 2510s = 4362s ≈ 1h12m42s → **可用性 ≈94.95%**（严格截窗口径 4186s → ≈95.16%；双标记窗内 4186s → ≈95.16%）；`!stop` 暂停 653s 不计。
- **回归**：#592/#593 补漏路径 75 次运行无异常（无回退证据；热力贡献 E2E 顺延；16:54 房主礼物单次正常）；#589 无热力贡献新样本（无回退证据）；#587 当前构建 5 次实测正序（13–23s）未回退；P4/AC-PROD 仍未验证。
- **issue**：无 open issue（`ready-for-agent` + assignee=forchain 为空）；未改/未关/未开 issue。
- **修复链**：不建议进入修复链（无必修问题）。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run40-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run40-patrol-report.md`
