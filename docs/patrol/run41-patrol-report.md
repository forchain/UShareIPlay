# run41 巡检报告（24h 日志复核 + issue 巡检 + 回归复核 + 修复链判定）

- 主控 task：`task_f87ea6b5b15c`；dispatch：`ctx_4263a191d0f2`；轮次：run41（2026-12-16 00:0x CST）。
- 时间基准：远端 `2026-12-16 00:04:30 CST`（首轮快照，也是 24h 统计窗口终点；复检 `00:16:45 CST`，间隔 12m15s）；远端健康取证见 [run41-health-report.md](./run41-health-report.md)。**本轮未做服务恢复**（巡查前后均健康）。
- 24h 窗口：**`12-15 00:04:30 → 12-16 00:04:30 CST`**（滚动 24h，按记录时间戳裁剪；先按文件名日期映射到窗口内文件，mtime 仅用于确认文件新旧）。窗口起点处于 `#588` 运行段内（12-14 23:55:27 起，前一次 73s 人工停止在窗口前结束），无跨窗停机。
- 当前构建 = **#593（`e7017793a72758ec1bcdd7b8623ae457367f122e`，PR #593，squash 提交标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）**。窗口内 #593 有**两个运行段（同一 HEAD/代码）**：
  - **#593A**：`12-15 06:02:28 → 23:50:25`，文件 `UShareIPlay_2026-12-15_23-50-25.log`（run37 部署启动；`logger 设置完成` 06:02:28，`开始主监控循环` 06:02:28，启动房间 `FM18633292`）。
  - **#593B**：`12-15 23:52:18 → 12-16 00:04:23`，文件 `UShareIPlay.log`（23:50:25 人工控制台 Ctrl+C 停止后、23:52:05 手动 `bash ./run.sh` 重启；`logger 设置完成` 23:52:18；重建新房间 `FM15321640`，23:53:07 `Room verified at room_id_event`）。
- 历史构建：`#588`（`UShareIPlay_2026-12-15_03-56-39.log`，窗口内 `00:04:30→03:56:39`，n=1693）、`#591`（`UShareIPlay_2026-12-15_06-02-04.log`，`03:57:14→06:02:04`，n=526）。`UShareIPlay_2026-12-14_23-54-14.log` 末条 12-14 23:54:14 在窗口前（0 条）；`12-14 21-04-33.log` 及更早日志窗口内 0 条（#586 已完全滚出窗口）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。`Traceback` 计数 = 记录文本含 `Traceback` 即计 1。
- 分档沿用【已证实】/【推断】/【未验证】。

> 关键背景：24h 全窗口 n=8173（W=124 / E=19 / TB=8）；**当前构建 #593 合计 n=5954（W=67 / E=7 / TB=4）**，其中 #593A 5326 条（W58/E3/TB1）、#593B 628 条（W9/E4/TB3）；当前构建**无周期性 WARNING**（聊天窗关闭 W 对仍为 12 次、17:00:34 后无新增；`verify_focus_consistency` W×3 间隔 48s/511s；`_perform_swipe` E×3 集中在 1 秒内 23:52:51–52，均在创建派对滚动座位面板时）。窗口内**无 P2**；服务中断仅 3 段共 172s（部署切换 35s+24s、人工控制台停止/重启 113s），**可用性 ≈99.80%**（严格停机口径 0s → 100.00%）。`Heat contribution received`=0、`rejected by song protection`=0、`retrying (`=0；仓库无 open issue，本轮建议不进入修复链。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**8173**，D=3676 / I=4256 / **W=124 / E=19** / C=98，`Traceback`=**8** | 5 个有窗口内记录的 UShareIPlay 日志文件（§2.1）；chat 日志（4 个现行/近期文件）n=679（I=635 / C=44 / W=0 / E=0 / TB=0）。 |
| 段 B｜当前构建 #593（06:02:28→00:04:23，两段运行） | n=**5954**，D=2734 / I=3084 / **W=67 / E=7** / C=62 / **TB=4** | #593A n=5326（D2496/I2714/W58/E3/C55/TB1）+ #593B n=628（D238/I370/W9/E4/C7/TB3）（§2.2.1）。 |
| 历史构建段 | n=**2219**，D=942 / I=1172 / **W=57 / E=12** / C=36 / TB=4 | #588 n=1693（W57/E12/TB4）、#591 n=526（W0/E0/TB0）。 |
| **周期性 WARNING** | **无：当前构建无周期性 WARNING；全窗口未发现时间/轮询驱动型周期签名** | #593 的 74 条 W/E 全部为事件驱动瞬态或人工操作触发（§2.2.2、§2.3）；聊天窗关闭 W 对 #593 仍为 12 次（17:00:34 后至窗口终点无新增，间隔 2m41s～4h36m45s 不固定）；其余重复签名间隔均不规则；无整点重复。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | 全窗口所有构建 `rejected by song protection`=0、`retrying (`=0；#593 整点 07:00–13:00 Timer playlist 全部成功启动，14:00 为预设定时 `/radio`；重启后 00:00 Timer playlist 也成功。 |
| **#592/#593 回归** | **无回退证据；生产仍未命中热力贡献尾部重复文本·热力少记场景，AC-E2E 顺延** | #593 `chat_backfill`=186 行（93 对 acquire/release，89+4）、`_scan_missed_history`=93，锁配对平衡；补漏路径无 Traceback；`Heat contribution received`=0；16:54:07 的 `Gift received` 为房主礼物（heat_value=0）且仅处理一次（§3.1）。 |
| **#589 回归** | **无回退证据；修复后仍无真实热力贡献（+N heat）礼物事件** | 全窗口 `Heat contribution received`=0、`GIFT_RECEIVE`=0；#593 仅 16:54:07 房主礼物 1 次（§3.2）。 |
| **#587 回归** | **未回退（当前构建 5 次真机样本正序，与 run40 同一批）** | #593 五次 `:next` 的 `正在添加…` 受理确认均先于 `Clicked next button` 13–23s（09:40、09:49、10:45、11:16、16:03）；#593B 无 `:next` 新样本（§3.3）。 |
| 停机 | **窗口内 3 段短时服务中断，合计 172s ≈ 2m52s；无 P2** | 构建切换 03:56:39→03:57:14（35s）、06:02:04→06:02:28（24s）；人工控制台停止 23:50:25→23:52:18（113s，后手动重启并重建房间）。`!stop` 暂停共 808s（进程存活，不计停机）。 |
| **24h 可用性** | **≈99.80%**（全部服务中断口径 172s）；严格停机口径（>300s 且双标记）**0s → 100.00%**；双标记均在窗内 **0s → 100.00%** | 见 §2.4；12-14 22:06 P2（1749s）及 23:12/23:54 人工停止已滚出窗口。 |
| issue 巡检 | **无 open issue（`ready-for-agent` + assignee=forchain 为空；全部 open 也为空）** | 2026-12-16 00:17 CST，`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 空；全部 open 空。 |
| **修复链判定** | **不建议进入修复链** | 无 open ready-for-agent issue、无周期性 WARNING、无代码回归；当前构建健康，新增 W/E/TB 为事件驱动/人工操作触发（§6、§8）。 |

> 一句话：**当前构建 #593（`e7017793`）健康、无周期性 WARNING、无代码回归；窗口内新增 4 条 Traceback（#593A 23:26:48 `check_seats_on_entry` stale、#593B 23:52:51–52 创建派对滚动座位面板 `_perform_swipe` ×3）与操作员 `!stop` 导致的房主落座失败均为孤立事件驱动、自愈/可解释；#587 的 5 次正序样本维持；#589/#592 热力贡献 AC-E2E 仍无 `Heat contribution received` 样本而继续顺延；24h 可用性约 99.80%；仓库无 open issue，本轮建议不进入修复链。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断“修复保持 / 新问题”以**当前构建 #593（06:02:28 起，含 #593A/#593B 两段）**为准，`#588/#591` 作对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不能据此推断发送延迟或断言用户行为。
- **chat 统计文件范围**：本轮窗口内 4 个文件：`chat_2026-12-15_03-43-42.log`、`chat_2026-12-15_06-01-15.log`、`chat_2026-12-15_23-50-14.log`、`chat.log`（`chat_2026-12-14_23-12-15.log` 全部 113 条止于 12-14 23:12:15，窗口内 0 条）。另一个旧文件 `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime `2026-07-09 17:30:04`）内仍含 `12-15/12-16` 等 1233 行，但按文件名与 mtime 早于 2026-12-15，判定为更早年份（2025-12-15 等）历史记录，**不计入本轮 24h 窗口**（见 §8）。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；`!stop` 暂停（进程存活）不计停机。同时列出部署/构建切换与人工控制台停止等短时服务中断，单独归类。窗口起点无跨窗停机。
- 健康报告已确认：`00:04:30 → 00:16:45` 心跳持续，当前进程 PID/启动时间未变，当前 run 无 `Application stopped`。

---

## 2. 段 A｜24h 全窗口（`12-15 00:04:30 → 12-16 00:04:30`）

### 2.1 按文件分布（UShareIPlay 合计 8173 条；chat 合计 679 条）

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-15_03-56-39.log` | #588 | 1693 | 767 | 823 | 57 | 12 | 34 | 4 | 00:04:30→03:56:39 |
| `UShareIPlay_2026-12-15_06-02-04.log` | #591 | 526 | 175 | 349 | 0 | 0 | 2 | 0 | 03:57:14→06:02:04 |
| `UShareIPlay_2026-12-15_23-50-25.log` | **#593A** | 5326 | 2496 | 2714 | 58 | 3 | 55 | 1 | 06:02:28→23:50:25 |
| `UShareIPlay.log` | **#593B** | 628 | 238 | 370 | 9 | 4 | 7 | 3 | 23:52:18→00:04:23 |
| `UShareIPlay_2026-12-14_23-54-14.log` | #588 | 0 | — | — | — | — | — | — | 末条 12-14 23:54:14 在窗口前 |
| `UShareIPlay_2026-12-14_21-04-33.log` 及更早 | #586 | 0 | — | — | — | — | — | — | 全在窗口前 |
| **合计（全窗口）** | — | **8173** | **3676** | **4256** | **124** | **19** | **98** | **8** | — |

- 历史构建小计（#588/#591）：n=**2219**，D=942 / I=1172 / **W=57 / E=12** / C=36 / TB=4；当前构建 #593（#593A+#593B）：n=**5954**，D=2734 / I=3084 / **W=67 / E=7** / C=62 / TB=4。
- chat 日志窗口合计（4 文件）：n=**679**（D=0、I=635、C=44、W=0、E=0、TB=0）。分布：`chat_2026-12-15_03-43-42.log`（135：I129/C6，00:04:50→03:43:42）、`chat_2026-12-15_06-01-15.log`（19：I19，03:57:56→06:01:15）、`chat_2026-12-15_23-50-14.log`（496：I458/C38，06:03:21→23:50:14）、`chat.log`（29：I29，23:53:08→00:04:14）。
- 窗口内 chat 日志无 W/E/TB；`Heat contribution`=0、`GIFT`=0、`+16666`/`+9999`/`+99990`=0、`skip`=0、`cancelled by administrative`=0；窗口内 `送给` 行 **29 条**（含 16:54:07 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer` 房主礼物行；chat.log 23:53:08 以后的 29 条为窗口内部分，窗外 00:05:29 之后的礼物行不计入）。
- 备注：旧文件 `chat_2026-07-09_17-30-04.log`（mtime 2026-07-09 17:30:04）仍有 1233 行匹配 `12-15|12-16`；按文件名/mtime 判为更早年份历史内容【推断】，已排除，未修改。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2 全部列出，按次数排序）

| 签名（数字归一为 N） | 级别 | 24h 次数 | 首末时间（12-15→12-16 CST） | 归属构建 | 是否仍在当前构建 | 定性 |
|---|---|---:|---|---|---|---|
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 16 | 01:12:47 → 17:00:34 | #588:4,#593:12 | **是（12）** | 与下条成对；聊天窗关闭兜底后 press_back 成功；事件驱动，观察 |
| `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 16 | 01:12:48 → 17:00:34 | #588:4,#593:12 | **是（12）** | 与上条成对；12 次间隔 2m41s～4h36m45s 不固定，非周期（§2.3）；观察 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 14 | 00:10:56 → 23:53:06 | #588:10,#593:4 | **是（4）** | 事件驱动导航兜底；#593 四次 20:19:47、23:26:50、23:50:23、23:53:06；观察 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 10 | 00:08:18 → 23:55:14 | #588:3,#593:7 | **是（7）** | 座位时序瞬态（#593 7 次间隔不规则）；观察 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 10 | 00:08:57 → 23:56:41 | #588:4,#593:6 | **是（6）** | 送礼/房管/礼物弹窗关闭按钮瞬态；观察 |
| `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | W | 6 | 00:10:53 → 23:29:18 | #588:5,#593:1 | **是（1）** | 与下条 E 成对；#593 23:29:18 一次；观察 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 6 | 00:10:53 → 23:29:18 | #588:5,#593:1 | **是（1）** | 与上条 W 成对；#593 23:29:18 一次；观察 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 4 | 00:05:22 → 23:35:16 | #588:2,#593:2 | **是（2）** | #593 两次（22:39:38、23:35:16）均在 `chat_backfill` 锁内、随后聊天窗正常关闭；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 4 | 00:09:26 → 23:01:08 | #588:2,#593:2 | **是（2）** | 座位面板瞬态（#593 20:31:41、23:01:08）；观察 |
| `_perform_swipe:N - Error performing swipe: Traceback (most recent call last):` | E | 4 | 00:10:04 → 23:52:52 | #588:1,#593:3 | **是（3）** | 与下条 Traceback 同型；#593 三次集中在 23:52:51–52（1 秒内，创建派对滚动座位面板时）；事件驱动，观察 |
| `handle:N - Failed to find greet button` | W | 4 | 08:52:29 → 23:29:19 | #593:4 | **是（4）** | 欢迎按钮瞬态；#593 四次 08:52:29、16:24:10、17:26:21、23:29:19；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 3 | 00:10:07 → 00:11:15 | #588:3 | 否 | #588 扰动窗口；观察 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 3 | 00:10:53 → 23:57:53 | #588:2,#593:1 | **是（1）** | #593 23:57:53 一次（另有 23:26:48 `admin:Joyer` 变体 n=1）；观察 |
| `verify_focus_consistency:N - Rescan still disagrees with focus count (N seated vs N) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [N, N, N, N]` | W | 3 | 23:27:42 → 23:37:01 | #593:3 | **是（3）** | 专注人数背离重扫的防重复展开保护；触发源为座位变化/专注人数更新（23:27:42、23:28:30、23:37:01），间隔 48s/511s 不规则；事件驱动，观察 |
| `_handle_occupied_seat:N - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | E | 2 | 00:08:35 → 08:52:28 | #588:1,#593:1 | **是（1）** | 事件驱动座位时序瞬态；观察 |
| `expand_rescan_and_collapse:N - Error during expand_rescan_and_collapse: Traceback (most recent call last):` | E | 2 | 00:10:06 → 00:11:15 | #588:2 | 否 | #588 扰动窗口（StaleElementReferenceException）；观察 |
| `wait_for_element_clickable:N - Clickable element message_list:cn.soulapp.android:id/rvMessage not found within N seconds` | W | 2 | 00:10:32 → 00:16:49 | #588:2 | 否 | 聊天页未就绪；观察 |
| `wait_for_element:N - Element message_list:cn.soulapp.android:id/rvMessage not found within N seconds` | W | 2 | 00:10:42 → 00:16:59 | #588:2 | 否 | 与上条成对；观察 |
| `scroll_container_until_element:N - scroll_container_until_element: 容器未找到: message_list` | W | 2 | 00:10:42 → 00:16:59 | #588:2 | 否 | 与上条成组；观察 |
| `wait_for_element_clickable:N - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul` | W | 2 | 12:02:34 → 23:53:17 | #593:2 | **是（2）** | notice 更新流程 stale；两次间隔 11h51m（12:02、23:53），事件驱动自愈；观察 |

- n≥2 签名共 **20 个**、合计 **115 条** W/E 记录；其余 **28 条 n=1 签名**（28 条记录）分布在 #588（15 条）、#593（13 条）；#591 无 n=1。
- 当前构建 #593 的 13 条 n=1 为：08:39 热力兑换入口/福袋入口缺失 4 条（#593A）；23:26:48 `check_seats_on_entry` E Traceback（1 条）+ `drawer_session admin:Joyer` W（1 条）；23:26:57 / 23:27:26 `apply_probe_result` W（2 条）；23:42:06 `_dismiss_card` W（1 条）；23:52:27 `try_enter_existing_party` 派对关闭了 W（1 条）；23:52:52 `wait_for_element_clickable skipped ... paused by !stop` W（1 条）+ `confirm_seat` E（1 条）+ `_after_party_created` Failed to seat owner W（1 条）。
- 全部 20 个 n≥2 签名均无固定间隔/整点重复；旧构建 W/E 集中在 `00:04–00:23` 房间重建/`!stop` 扰动窗口与事件驱动瞬态。

### 2.2.1 当前构建 #593 细节（#593A `UShareIPlay_2026-12-15_23-50-25.log` + #593B `UShareIPlay.log`）

| 项 | 计数值 |
|---|---:|
| 记录 | **5954**（A 5326 + B 628） |
| D / I / W / E / C | 2734 / 3084 / **67 / 7** / 62 |
| Traceback | **4**（A 1 + B 3） |
| `Application stopped` / `logger 设置完成` / `开始主监控循环` | 1（23:50:25 #593A） / 4（2 次启动 ×2 handler：06:02:28、23:52:18） / 2 |
| `toggle_paused` / `paused by !stop` | 6（#593A 4 + #593B 2） / 3（#593A 2 + #593B 1） |
| `Room verified` | 2：06:02:28 startup `FM18633292`（A）；23:53:07 room_id_event `FM15321640`（B） |
| `chat_backfill`（acquire+release 行） / `_scan_missed_history` | 186 行 = **93 对**（A 89 对 + B 4 对） / 93 |
| `Heat contribution received` / `GIFT_RECEIVE` / `handle_gift_receive` / `cumulative_heat` | 0 / 0 / 2（同一房主礼物事件 16:54:07） / 1（同一事件） |
| `dispatch_intake:407 - Gift received from user` | 1（16:54:07，房主礼物，heat_value=0） |
| `正在添加` / `Clicked next button` | 11 / 5（5 次真机 `:next`，见 §3.3） |
| `Online users count mismatch` / `_read_playlist_items:87` / `confirm_seat:653` | 7（全 D） / 0 / 0 |
| `room_name_in_dialog` | 19（窗口内：A 16 + B 3；全部 D 级） |
| `play_mode_key` | 2（07:00:26、23:55:36 均为 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`） |
| `rejected by song protection` / `retrying (` / `Service unavailable` / `retry in` | 0 / 0 / 0 / 0 |
| `Playback started` | 18（8 Timer playlist + 1 Timer radio + 9 用户歌单/歌曲；含 A 16 + B 2） |

**小时分布（#593，含 A+B）**：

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
| 20 | 123 | 161 | 5 | 0 | 3 | 0 |
| 21 | 33 | 41 | 0 | 0 | 2 | 0 |
| 22 | 39 | 74 | 1 | 0 | 3 | 0 |
| 23 | 566 | 562 | 25 | 6 | 23 | 4 |
| 00（12-16，至 00:04:30） | 54 | 98 | 0 | 0 | 2 | 0 |

**全窗口按小时分布（含历史构建，对照；总 n=8173）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-15 00 | 845 | 402 | 361 | 47 | 12 | 23 | 4 |
| 12-15 01 | 323 | 139 | 176 | 4 | 0 | 4 | 0 |
| 12-15 02 | 319 | 132 | 180 | 4 | 0 | 3 | 0 |
| 12-15 03 | 340 | 124 | 210 | 2 | 0 | 4 | 0 |
| 12-15 04 | 114 | 38 | 76 | 0 | 0 | 0 | 0 |
| 12-15 05 | 200 | 72 | 126 | 0 | 0 | 2 | 0 |
| 12-15 06 | 264 | 70 | 193 | 0 | 0 | 1 | 0 |
| 12-15 07 | 106 | 37 | 69 | 0 | 0 | 0 | 0 |
| 12-15 08 | 543 | 251 | 278 | 7 | 1 | 6 | 0 |
| 12-15 09 | 421 | 220 | 198 | 2 | 0 | 1 | 0 |
| 12-15 10 | 192 | 94 | 98 | 0 | 0 | 0 | 0 |
| 12-15 11 | 462 | 233 | 224 | 0 | 0 | 5 | 0 |
| 12-15 12 | 249 | 109 | 138 | 1 | 0 | 1 | 0 |
| 12-15 13 | 131 | 52 | 79 | 0 | 0 | 0 | 0 |
| 12-15 14 | 503 | 247 | 250 | 4 | 0 | 2 | 0 |
| 12-15 15 | 506 | 246 | 249 | 9 | 0 | 2 | 0 |
| 12-15 16 | 543 | 300 | 228 | 10 | 0 | 5 | 0 |
| 12-15 17 | 164 | 65 | 92 | 3 | 0 | 4 | 0 |
| 12-15 18 | 106 | 30 | 74 | 0 | 0 | 2 | 0 |
| 12-15 19 | 21 | 0 | 21 | 0 | 0 | 0 | 0 |
| 12-15 20 | 292 | 123 | 161 | 5 | 0 | 3 | 0 |
| 12-15 21 | 76 | 33 | 41 | 0 | 0 | 2 | 0 |
| 12-15 22 | 117 | 39 | 74 | 1 | 0 | 3 | 0 |
| 12-15 23 | 1182 | 566 | 562 | 25 | 6 | 23 | 4 |
| 12-16 00 | 154 | 54 | 98 | 0 | 0 | 2 | 0 |

**#593 全部 W/E 记录（74 条，逐条）【已证实】**：

```text
#593A（UShareIPlay_2026-12-15_23-50-25.log，61 条）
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
12-15 20:19:31 [W]_handle_occupied_seat:1280 - No occupant for seat 9
12-15 20:19:47 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-15 20:30:27 [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 20:31:23 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 20:31:41 [W]_toggle:289 - 未找到座位面板按钮，无法切到 '展开' 状态
12-15 22:39:38 [W]sweep:518 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content
12-15 23:00:21 [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 23:00:56 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 23:01:08 [W]_toggle:289 - 未找到座位面板按钮，无法切到 '展开' 状态
12-15 23:26:48 [E]check_seats_on_entry:1129 - Error checking seats: Traceback (most recent call last):
12-15 23:26:48 [W]drawer_session:639 - [online_drawer] admin:Joyer 打不开在线用户抽屉
12-15 23:26:50 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-15 23:26:57 [W]apply_probe_result:471 - Seat 1: popup identifies 'Joyer'; seat 7 only inherited them from the previous snapshot, so the move is unresolved there and the full rescan decides
12-15 23:27:26 [W]apply_probe_result:457 - Seat 1: popup shows 'Joyer', who is already read on another seat this round; clearing ghost/residual occupant on seat 1
12-15 23:27:42 [W]verify_focus_consistency:614 - Rescan still disagrees with focus count (4 seated vs 5) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [7, 8, 9, 10]
12-15 23:28:30 [W]verify_focus_consistency:614 - Rescan still disagrees with focus count (4 seated vs 5) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [7, 8, 9, 10]
12-15 23:28:45 [W]_handle_occupied_seat:1280 - No occupant for seat 9
12-15 23:29:18 [W]wait_for_element_clickable:114 - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds
12-15 23:29:18 [E]send_message:161 - cannot find input box entry, might be in loading
12-15 23:29:19 [W]handle:84 - Failed to find greet button
12-15 23:35:16 [W]sweep:518 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content
12-15 23:37:01 [W]verify_focus_consistency:614 - Rescan still disagrees with focus count (4 seated vs 5) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [7, 8, 9, 10]
12-15 23:42:06 [W]_dismiss_card:572 - Seat 1: seat card was already dismissed before close, skipping press_back
12-15 23:50:23 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page

#593B（UShareIPlay.log，13 条）
12-15 23:52:27 [W]try_enter_existing_party:323 - 派对关闭了
12-15 23:52:51 [E]_perform_swipe:286 - Error performing swipe: Traceback (most recent call last):
12-15 23:52:51 [E]_perform_swipe:286 - Error performing swipe: Traceback (most recent call last):
12-15 23:52:52 [E]_perform_swipe:286 - Error performing swipe: Traceback (most recent call last):
12-15 23:52:52 [W]wait_for_element_clickable:102 - UI wait_for_element_clickable skipped for 'confirm_seat': runtime paused by !stop
12-15 23:52:52 [E]confirm_seat:704 - Failed to find confirm button
12-15 23:52:52 [W]_after_party_created:1246 - Failed to seat owner: Failed to find confirm button
12-15 23:53:06 [W]react_to_page:563 - No events triggered, pressed back to exit unknown page
12-15 23:53:17 [W]wait_for_element_clickable:119 - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul
12-15 23:55:14 [W]_handle_occupied_seat:1280 - No occupant for seat 10
12-15 23:56:33 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 23:56:41 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds
12-15 23:57:53 [W]drawer_session:639 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉
```

### 2.2.2 事件上下文与新增观察

- **08:26–17:26（#593A 前半段）**：与 run40 §2.2.1 完全同批记录（无新增）：聊天窗关闭 W 对 ×12（08:26…17:00）；08:39 用户命令触发的热力兑换入口/福袋入口缺失 4 条；08:52 用户 `𝐎𝐫𝐞𝐨.！🍪` 回房/座位检查导致 E seat 10 + greet W；12:02 notice 更新 `soul_webview` stale W；15:36 送礼/房管命令 `close_button_1` W×2；16:24 座位瞬态 + greet W；17:26 greet W。
- **20:19–23:01（run40 窗口之后新增）**：20:19:31/20:30:27/23:00:21 `No occupant for seat 9/10`、20:31:23/23:00:56 `close_button_1`、20:31:41/23:01:08 `_toggle '展开'`、20:19:47 `react_to_page`、22:39:38 `sweep`；均为用户交互/座位事件驱动，无同一秒多条或固定间隔。
- **23:26–23:29（Joyer 进房/座位移动事件）**：23:26:38 `User entered: Joyer` → `check_seats_on_entry` 触发；23:26:48 `check_seats_on_entry:1129` E Traceback = `selenium.common.exceptions.StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`（发生在 `_desk_bounds` 读取 `desk.location` 时）；同秒 `drawer_session admin:Joyer` W（在线用户抽屉打不开），命令仍继续：23:26:48–49 `2/2 commands processed`、自动续订座位成功；23:26:50 `react_to_page`；23:26:57/23:27:26 `apply_probe_result` W（座位 1 popup 识别 Joyer、幽灵占位清理）；23:27:42/23:28:30/23:37:01 `verify_focus_consistency` W（专注人数 5 vs 已落座 4，重扫指纹一致后按设计停止重扫、等待新信息）；23:28:45 `No occupant for seat 9` → 23:29:00 `Found seat 9 with label 9` 自愈；23:29:18 `input_box_entry` W + `send_message` E（单次）与 23:29:19 greet W。**全部为事件驱动、单点/小簇，无周期性**；且 `verify_focus_consistency` 是源码 `ledger.py:582-619` 的防重复展开保护（指纹一致则明确不重扫）。
- **23:35:16 `sweep` W**：`chat_backfill` 锁内（23:35:00 `_scan_missed_history` → 23:35:16 `sweep:518` → 23:35:19 释放），随后聊天窗正常关闭；22:39:38 同型；无 Traceback。
- **23:41–23:50（控制台操作）**：23:41:02–23:41:20 `!stop` / `!stop`（18s 暂停/恢复）；23:42:06–23:49:46 `!stop` 暂停（460s，期间 23:42:06 `_dismiss_card` W）；23:49:59 控制台消息 `宝宝 我…关房了`；23:50:04 `/end` → 23:50:17 入队 `command:end` → 23:50:18–20 结束派对（`Silent command suppressed screen message: Ending party` / `Party ended @Joyer`）→ 23:50:23 `press_back` + `react_to_page` W → 23:50:25 `Entering console mode...` / `Stopping the monitoring...` / `Application stopped`。源码 `runtime_loop.py:365-371` 显示该两行由 `KeyboardInterrupt` 分支触发（人工终端 Ctrl+C）；随后 `23:52:05` 手动 `bash ./run.sh` 启动新进程（`ps`），`23:52:18` logger 完成。
- **23:52–23:57（#593B 新进程）**：23:52:27 `try_enter_existing_party` W `派对关闭了` → 23:52:28–31 创建新派对 → 23:52:35–38 默认 notice 成功 → 23:52:38 `Attempting to seat owner after party creation`；**23:52:48 操作员控制台 `!stop`（paused True）** 恰好落在落座流程中 → 23:52:50–52 `scroll_to_row` 期间 3 次 `_perform_swipe:286` E Traceback（`selenium.common.exceptions.InvalidElementStateException: Unable to perform W3C actions...`，连续 1 秒内）→ 23:52:52 `wait_for_element_clickable:102` W `skipped for 'confirm_seat': runtime paused by !stop` → `confirm_seat:704` E `Failed to find confirm button` → `_after_party_created:1246` W `Failed to seat owner: Failed to find confirm button`（因 `!stop` 为人工暂停，走错误分支而非 operator_deferred 重试，未重试落座）；23:53:04 操作员再次 `!stop` 恢复（paused False）；23:53:06 `react_to_page` W；23:53:07 `Room verified at room_id_event: FM15321640`；23:53:08–20 设置 notice 成功（期间 23:53:17 `soul_webview` stale W 后重试成功）；23:55:14 `No occupant for seat 10` W；23:56:33/41 `close_button_1` W；23:57:53 `drawer_session` W；23:55:51 Joyer 触发的 `Playback started` 正常；00:00:41 Timer playlist 正常。**无周期性；均为操作员 `!stop` / 建新房 / 常规 UI 事件驱动。**
- **C=62**：#593 的 C 级主要为 `update_online_users`/`handle` 进出房与 `_console_input`/`toggle_paused`（#593A 4 次 `!stop` 输入：23:41:02、23:41:20、23:42:06、23:49:46；#593B 2 次：23:52:48、23:53:04）；主日志无 `Heat` 行（`Heat contribution received`=0）。
- **整点 Timer/关键词（#593）**：07:00–13:00 每小时 `Playback started: mode=playlist, requester=Timer` 全部成功；14:00 `Triggering timer radio_14` → `Playback started: mode=radio, requester=Timer`；00:00 `Triggering timer keyword_0` + `notice_0` → 00:00:41 `Playback started: mode=playlist, requester=Timer`；Timer 关键词 09:00 舒缓、11:00 欧美、12:00 专注、13:00 旋律；用户关键词/歌曲 `Bossa Antigua`、`BMF (Explicit)`、`播放`、`旋律`、`舒缓`、`Sugar`、`石径`、`Underneath The Stars`、`Joyer: 旋律` 等全部启动播放。全程无失败、无重试、无歌单保护拒绝。
- **`chat_backfill` 与 #592 路径**：#593 共 93 对 acquire/release（#593A 89 对、#593B 4 对；`_scan_missed_history` 93）。锁内 W/E：#593A 26 条 = 12 对聊天窗关闭 W（24 条）+ 2 条 `sweep` W（22:39:38、23:35:16）；#593B 窗口内 0 条；**无任何 Traceback 落在 `chat_backfill` 锁内**。93 次扫描的 `last_chat=…` 均正常解析；无重复 dispatch/异常证据。窗口外（复检 00:12:56）另有一 `sweep` W 在 chat_backfill 锁内（见 §8）。
- **16:54:07 房主礼物事件**：与 run40 同一事件，仍在窗口内——`dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` → `handle_gift_receive:482 - User '不约儿童~𝓨o🐏🐏' status after gift/heat processing: level=L22, cumulative_heat=5580108` → `handle_gift_receive:489 - Enqueued thank-you message ...`；`Heat contribution received` 未出现（heat_value=0 的 `record_owner_gift` 分支），`GIFT_RECEIVE`=0；仅 1 次 dispatch、1 条感谢消息（16:54:14 发送、16:54:16 `Own message skipped`）。**不是 #589/#592 热力贡献样本**。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #593 是否存在周期性 WARNING | **否【已证实】** | #593 全段 W=67 / E=7 / TB=4；W/E 为事件驱动瞬态与人工操作触发；同签名最多 12 次（聊天窗关闭成对 W，与 run40 同批，17:00:34 后无新增），相邻间隔 2m41s～4h36m45s 不固定；`_toggle`/`drawer_session` 等每类 ≤6 次且间隔不规则；`verify_focus_consistency` 3 次间隔 48s/511s；`_perform_swipe` 3 次为 23:52:51–52 的 1 秒内突发（0s/1s 间隔，创建派对滚动座位面板触发）；无整点重复。 |
| 全窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | #588/#591 的 W/E 全部集中在 `00:04–00:23` 房间重建/`!stop` 扰动窗口与事件驱动瞬态（00 时 W47/E12/TB4 全部来自 #588 前 23 分钟）；无固定间隔、无整点重复。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | #593 07:00–13:00 均成功启动播放；14:00 为预设定时 `/radio` 正常执行；重启后 00:00 Timer 正常；全构建 `rejected by song protection`=0、`retrying (`=0。 |
| 聊天窗关闭兜底 W 对趋势（run40 观察项） | **未继续增长、未恶化【已证实】** | #593 仍为 12 次（08:26:18、09:32:34、14:09:19、14:39:50、15:37:27、15:40:08、15:50:08、16:24:44、16:27:28、16:42:16、16:52:59、17:00:34）；`17:00:34 → 00:04:30` 共 7h03m56s 无新增；间隔 66m16s、4h36m45s、30m31s、57m37s、2m41s、10m00s、34m36s、2m44s、14m48s、10m43s、7m35s 不固定，由 `delta.missed` 补漏扫描/用户消息事件触发（非定时/轮询）；每次 `press_back` 兜底成功。 |
| 新签名 `verify_focus_consistency` W×3 | **非周期【已证实】** | 23:27:42、23:28:30（+48s）、23:37:01（+511s）；由 `[FocusSeatObservation] 专注麦位状态变更（触发源：专注人数背离展开重扫）` 与 `_request_full_scan` 座位变化事件触发；源码 `ledger.py:582-619` 在重扫指纹一致时主动停止重扫并等待新信息；事件驱动、观察。 |
| 新签名 `_perform_swipe` E×3 | **非周期（单秒突发）【已证实】** | 23:52:51、23:52:51、23:52:52（间隔 0s/1s），均在 23:52:48–23:53:04 操作员 `!stop` 暂停期间的新派对座位面板滚动过程中；`InvalidElementStateException: Unable to perform W3C actions`；无后续复发；观察。 |
| P4 / AC-PROD 状态 | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retrying (`=0；无假 W 只能作旁证，拒绝分支未触发。 |

### 2.4 停机时间线与 24h 可用性

窗口 `12-15 00:04:30 → 12-16 00:04:30`（86400s）内的服务中断：

| # | 起（最后记录/stop） | 止（logger 设置完成/首记录） | 窗内时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-15 03:56:39 | 03:57:14 | 35s | #588→#591 构建切换/部署（run36 修复 `b86fb0e` 部署） | `UShareIPlay_2026-12-15_03-56-39.log` 末条 `stop:94 Timer manager stopped` / `stop:407 Application stopped` 03:56:39；`logger 设置完成` 03:57:14 |
| 2 | 12-15 06:02:04 | 06:02:28 | 24s | #591→#593 构建切换/部署（run37 修复 `e701779` 部署） | `UShareIPlay_2026-12-15_06-02-04.log` 末条 06:02:04；无 `Application stopped`（run37 部署 `kill -TERM` 直接终止）；`logger 设置完成` 06:02:28 |
| 3 | 12-15 23:50:25 | 23:52:18 | 113s | **人工控制台停止/手动重启**（23:50:04 `/end` 结束旧派对 → 23:50:25 Ctrl+C 进入 console 并停止 → 23:52:05 手动 `bash ./run.sh`） | `start_monitoring:367`/`370`、`stop:407 Application stopped` 23:50:25；新 `bash ./run.sh` 起始 `23:52:05`（`ps`）；`logger 设置完成` 23:52:18 |

- 分类合计（窗内）：**P2 = 0s**（12-14 22:06 的 Note9/adb P2 1749s 已滚出窗口；窗口内 `_init_driver`=0、`Service unavailable`=0）；**构建切换/部署 = 35 + 24 = 59s**；**人工控制台停止/重启 = 113s**。
- **全部服务中断 = 59 + 113 = 172s ≈ 2m52s（占 24h 0.199%）→ 可用性 ≈ 99.80%**（窗内在线上 86,400−172 = 86,228s ≈ 23h57m08s）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`，按窗内重叠截断）：**0 段 0s → 可用性 100.00%**（窗口内三段中断均 <300s）。若要求两个标记都落在窗口内：同样 **0s → 100.00%**（无跨窗停机）。
- **`!stop` 暂停（进程存活，不计停机）**：窗口内共 **808s**：
  - #588：`00:11:11–00:12:43`（92s）、`00:14:54–00:16:01`（67s）、`00:18:35–00:20:23`（108s）、`00:22:25–00:23:12`（47s），合计 314s；
  - #593：`23:41:02–23:41:20`（18s）、`23:42:06–23:49:46`（460s）、`23:52:48–23:53:04`（16s，导致 `confirm_seat` 失败），合计 494s。
- 多于 300s 的非停机静默间隔（无 `Application stopped`，进程存活；`23:42:06–23:49:46` 460s 为 `!stop` 暂停）：`02:04:10–02:09:52`(342s)、`03:15:55–03:21:12`(317s)、`03:24:45–03:31:31`(406s)、`03:39:31–03:46:00`(389s)、`05:27:51–05:37:45`(594s)、`07:35:25–07:43:15`(470s)、`10:03:31–10:09:39`(368s)、`11:31:04–11:37:13`(369s)、`11:44:12–11:49:15`(303s)、`11:49:15–11:55:38`(383s)、`12:12:48–12:18:22`(334s)、`12:25:08–12:47:45`(1357s)、`12:48:43–13:00:01`(678s)、`13:04:38–13:09:56`(318s)、`13:33:04–13:38:50`(346s)、`16:45:53–16:51:17`(324s)、`17:34:10–17:39:22`(312s)、`17:39:22–17:45:01`(339s)、`18:07:36–18:13:42`(366s)、`19:40:03–19:45:45`(342s)、`20:52:53–20:59:10`(377s)、`21:22:58–21:28:25`(327s)、`21:38:17–21:43:35`(318s)、`22:14:50–22:20:15`(325s)、`22:24:04–22:29:42`(338s)，属事件驱动无记录或 `!stop` 暂停，不计停机。
- 对比 run40（窗口 `12-14 20:05:51→12-15 20:05:51`）：可用性 ≈94.95% → **≈99.80%**。变化原因：`12-14 21:04`(44s)、`22:06 P2`(1749s)、`23:12`(2437s)、`23:54`(73s) 均已滚出窗口；仍留窗内的 `03:56`(35s)、`06:02`(24s) 合计 59s；新增 `23:50` 人工停止/重启 113s。当前构建 #593 自 06:02:28 至 23:50:25 连续约 17h48m，23:52:18 重启后至 00:04:30 约 12m。
- 备注：窗口起点 `00:04:30` 处于 #588 段内（12-14 23:55:27 起），无跨窗停机；窗口内无新的 P2 段。

---

## 2.5 复检窗口外观察（`00:04:34 → 00:16:41`，不计入 24h 统计）

- 复检（00:16:45）时当前 `UShareIPlay.log` 已增长至 999 条（D408/I540/W24/E8/C19/TB5），其中 00:04:34 之后新增 371 条：W 9→24、E 4→8、TB 3→5（`expand_rescan_and_collapse:787` 00:07:32 Traceback、`click_element_at:148` 00:12:31 Traceback、`get_element_text:290` stale 00:13:06、`sweep:518` 00:12:56、`avatar_card:662` E 00:16:25 等）；同时新增操作员 `!stop` 暂停/恢复 `00:07:28–00:08:32`、`00:08:48–00:11:32` 与 `/pack redeem` `/pack open` 控制台命令；无 `Application stopped`、`logger 设置完成`=2 未变、PID 未变。此段位于 24h 窗口终点之后，仅作下一轮关注点，不改变本轮窗口统计/周期性判定。

---

## 3. 当前构建 #593 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | #593A 自 06:02:28 连续运行至 23:50:25（~17h48m，期间无重启）；#593B 自 23:52:18 连续运行至 00:04:30（复检 00:16:45 仍健康）；当前进程无 `Application stopped`；`logger 设置完成`=4、`开始主监控循环`=2 均对应两次预期启动；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **P4 / AC-PROD** | 全窗口 `rejected by song protection`=0、`retrying (`=0；#593 整点 07:00–13:00 Timer playlist 全部成功（14:00 为预设定时 `/radio`；00:00 Timer playlist 正常）；`retry in` 仅在 #588=3（主题更新重试，非 P4） | 无假 W；拒绝分支未触发 → **仍未验证** |
| **#592/#593 回归** | 见 §3.1：HEAD `e7017793` 部署；#593 `chat_backfill`=93 对、`_scan_missed_history`=93，锁内 26 条 W/E（24 条聊天窗关闭 W 对 + 2 条 sweep W）且无 Traceback；`Heat contribution received`=0；16:54:07 房主礼物单次处理 | 无回退证据；未命中热力贡献礼物尾部重复文本场景（AC-E2E 顺延） |
| **#589 回归** | 见 §3.2：窗口内 `Heat contribution received`=0、`GIFT_RECEIVE`=0；16:54:07 为 heat_value=0 的房主礼物，单次 | 无回退证据；修复后真机热力贡献事件仍未命中 |
| **#587 回归 / 命令确认顺序** | 见 §3.3：#593 五次 `正在添加…` 均先于 `Clicked next button` 13–23s；#593B 无新 `:next` 样本（正在添加=0、Clicked next=0） | 未回退（当前构建 5 次真机样本正序通过） |
| 错误面 | #593 W=67 / E=7 / TB=4，全为事件驱动或人工操作触发（08:39/08:52/12:02/15:36/16:24/17:26 既有事件；20:19–23:37 新增座位/座位解释/专注人数/抽屉/stale 事件；23:26:48 单次 `check_seats_on_entry` stale Traceback；23:52:51–52 操作员 `!stop` 暂停期间 3 次 `_perform_swipe` Traceback 与 `confirm_seat`/房主落座失败）；无周期性签名（§2.3） | 通过（观察） |
| P3 在线人数不一致 | `Online users count mismatch` #593=7（12:48:25、14:39:18、16:03:47、18:40:35、23:53:53、23:54:55、00:04:18，均 D 级 `Retrying once...`）；窗口内共 8 条（#593:7 + #588:1） | 保持观察（#593 逐条核级别为 D） |
| run24 `room_name_in_dialog` | #593 窗口内 19 条（A 16 + B 3）全部 D 级 | 通过（保持 D 级） |
| `play_mode_key` | #593 2 条 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`（07:00:26、23:55:36），无 drift 告警 | 通过 |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 房间校验/重建 | #593A `Room verified at startup`=1（06:02:28 FM18633292），无 mismatch；#593B `try_enter_existing_party 派对关闭了` → `create_party_flow` 成功 → `verify_current_room` 23:53:07 FM15321640 | 事件驱动、成功重建（观察） |
| 座位瞬态 | #593 `No occupant for seat N` 7 次 + 08:52:28 E `already in seat 10` 1 次；其中 23:26–23:29 Joyer 进房事件伴随 `check_seats_on_entry` Traceback、`apply_probe_result` W×2、`verify_focus_consistency` W×3、随后 23:29:00 找到 seat 9 自愈 | 事件驱动、观察项 |
| 旧 UI Traceback | #588 TB=4 全在 00:10–00:13 扰动窗口（`_perform_swipe` InvalidElementStateException、`expand_rescan_and_collapse` StaleElementReferenceException ×2、`click_element_at` StaleElementReferenceException）；#593 TB=4：23:26:48 1 条（`check_seats_on_entry` StaleElementReferenceException `userRoot`）+ 23:52:51–52 3 条（`_perform_swipe` InvalidElementStateException）；无周期性 | 事件驱动、已自愈/已越过（观察） |
| 新增观察：`verify_focus_consistency` W×3 | 23:27:42、23:28:30、23:37:01；4 seated vs 5 focus，指纹一致停止重扫；由座位变化/专注人数更新触发 | 事件驱动、观察（防重复展开保护正常） |
| 新增观察：操作员 `!stop` 导致房主落座失败 | 23:52:48 `!stop` 暂停 → 23:52:52 `confirm_seat` 被跳过（`UI wait_for_element_clickable skipped ... runtime paused by !stop`）→ `Failed to seat owner` W；23:53:04 恢复；无重试；新房间仍可用 | 操作员操作 + 建新房流程交叉，单次；观察/风险 |
| 新增观察：16:54:07 房主礼物事件 | 同 run40：`Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 单次；`handle_gift_receive` 处理一次（level=L22, cumulative_heat=5580108）、感谢消息 1 条（16:54:14 发送）；无重复 dispatch | 单次正常（非热力贡献事件） |

### 3.1 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **代码/部署状态【已证实】**：
  - 远端 `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`，`git log -1 --oneline` = `e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`；分支 `main`；本地 `main` 历史包含 `e701779`（`git log --oneline -8` 可见）；run37 部署报告（`docs/patrol/run37-deploy-report.md`）记录 `e7017793` 于 06:02:14 部署启动。
  - 本窗口内 #593 两段进程均为同一 HEAD；#593B 是 23:52:05 手动 `run.sh` 重启（非新版本部署，HEAD 未变）。
- **当前构建生产路径观测【已证实】**：
  - #593 `chat_backfill` 共 186 行 = **93 对** acquire/release（#593A 89 对、#593B 4 对；两文件 acquire=release 计数平衡）；`_scan_missed_history:610` = 93 条（06:03 起至 00:04:05），`last_chat=…` 覆盖普通聊天/进房/指令/系统公告/礼物聊天行（如 16:53:02 `last_chat=souler[𝐎𝐫𝐞𝐨.！🍪]送给Chainer等4人`、16:54:18 `last_chat=souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer`、23:49:59 `last_chat=souler[𝐎𝐫𝐞𝐨.！🍪]说：福袋开吗`）。
  - 锁内 W/E：#593A 26 条（12 对聊天窗关闭 W 共 24 条 + 2 条 `sweep:518` W：22:39:38、23:35:16，均随后聊天窗正常关闭）；#593B 窗口内 0 条；**锁内 Traceback=0**。全部 7 条 E 均不在此路径；`Own message skipped` #593=80（正常抑制，含重复扫到自身消息）。
  - 窗口内 `chat_backfill` 无 `_scan_missed_history`/render/gesture 级 Traceback；#592 修复路径运行正常。
- **新礼物事件（严格区分）**：16:54:07 `dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 走 heat_value=0 的房主礼物分支（`record_owner_gift`），`Heat contribution received`=0、`GIFT_RECEIVE`=0；chat 对应 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer` 仅 1 条；`handle_gift_receive` 处理一次、感谢消息只入队 1 条。**不是 #592 的「尾部重复文本·热力值少记」探针场景**。
- **结论：93 次补漏扫描路径观测无异常/Traceback，未见 #592 修复回退；#592 的原 E2E 场景仍需真实热力贡献礼物事件补验（AC-E2E 顺延）。**

### 3.2 #589 复核（窗口内无热力贡献样本）

- 窗口内全部 `Heat contribution received` = **0**（全构建、含 #593 两段）；`GIFT_RECEIVE`=0；`handle_gift_receive`=2（同一 16:54:07 房主礼物事件，两行）、`cumulative_heat`=1（同一事件，5580108）、`+N heat` 行 0。
- 当前构建 #593：`Heat contribution received`=0、`GIFT_RECEIVE`=0；16:54:07 为 heat_value=0 的房主礼物，单次，不能作为 #589 热力贡献去重样本。
- **结论：未见 #589 回退；修复后仍无真实热力贡献礼物事件，AC-E2E 真机验证仍未命中。**

### 3.3 #587 复核（未回退，当前构建 5 次样本正序）

#593 当前构建 5 次 `:next` 受理确认均先于 `Clicked next button`【已证实】（与 run40 同一批，窗口后移未产生新样本）：

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---|
| 12-15 09:40:28 `The Lemonade Song @蛋蛋` | 09:40:47 | 19s |
| 12-15 09:49:23 `KT Tunstall Suddenly I See @Tate` | 09:49:40 | 17s |
| 12-15 10:45:00 `Down In Flames AJ Mitchell @Tate` | 10:45:13 | 13s |
| 12-15 11:16:25 `A Way Lotte Kestner @Tate` | 11:16:40 | 15s |
| 12-15 16:03:00 `花洒 @蛋蛋` | 16:03:23 | 23s |

- 当前构建 `Clicked next button` 总计 5 次、`正在添加` 受理消息 11 条（5 条 `Entered message (attempt 1)` + 5 条 `Own message skipped` + 1 条 10:01:03 重复扫描到自身 09:49 消息的正常抑制）；五次均单次点击、无同批重复执行；#593B 的 `正在添加`=0、`Clicked next button`=0。
- **结论：#587 未回退，当前构建 5 次真机样本全部正序通过。**

---

## 4. issue 巡检结果（只读）

### 4.1 过程与账号

- 复核时间：**2026-12-16 00:17 CST**（本地 `date` 输出）。
- `gh auth status`：current active account = `forchain`（已与 `origin` 用户名 `forchain` 一致）；`gh api user --jq .login` → `forchain`。本轮**未切换账号**。
- 执行命令（原文）：

```text
gh api user --jq .login
gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent
gh issue list --repo forchain/UShareIPlay --state open --limit 50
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
| **#592/#593** | 快照重叠物理行身份消歧（run37 修复） | **已部署（e7017793）；当前构建两段 93 次补漏扫描锁配对平衡、无锁内 Traceback；仍无热力贡献 `Heat contribution received` 事件，原 E2E 场景尚未生产复测；16:54 房主礼物单次处理 | 否（已修，回归观察） |
| AC-PROD / P4 | #585 非歌单拥有者 + Timer 整点 playlist 拒绝窗口 | **仍未验证**：窗口 `rejected by song protection`=0、`retrying (`=0；当前构建整点 07:00–13:00 Timer playlist 全部成功（14:00 定时 radio；00:00 Timer 正常） | 否（验证项） |
| P2 | Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 | **窗口内 0 段 P2**（12-14 22:06 P2 1749s 已滚出窗口）；`_init_driver`=0、`Service unavailable`=0；窗口内 `Appium` 无重启（PID 1871612/1871615 未变） | 否（本轮无 P2；N2 运维风险仍在） |
| #589 回归 | 修复后同批 `GIFT_RECEIVE` 是否重复 dispatch | **无回退证据；修复后未触发真实热力贡献事件**（全窗口 Heat contribution=0；16:54 房主礼物 heat_value=0 仅处理 1 次） | 否（需真机热力礼物事件补验 AC-E2E） |
| #587 回归 | 受理确认先于 `play_next`（命令确认顺序） | **【已证实】未回退**：#593 5 次正序 13–23s（§3.3）；#593B 无新样本 | 否 |
| `:next` 同批重复执行 | run36 §5 `21:14:50/52` 同命令执行两次 | **当前构建未复现**：#593 5 次 `:next` 均单次执行、`Clicked next button`=5 与受理 5 次一致；根因仍未确认 | 否（观察/待 triage） |
| AC-E2E 真机 | #589/#592 真机热力贡献礼物会话验证 | **仍未命中**：全窗口 `Heat contribution received`=0；chat 有 29 条 `送给` 行（含 16:54:07 房主礼物）但主日志仅 16:54:07 一条 heat_value=0 房主礼物；顺延 | 否（验证项） |
| N4 | Appium 失效重试只写 stdout、停机日志静默 | 窗口内 `Service unavailable`=0、`_init_driver`=0；`retry in`=3 全在 #588（主题/notice 更新重试），#593=0；P2 本窗无样本 | 否（观察） |
| O15 | P2 后密集重试 | 窗口内无 P2，`_init_driver`=0 | 否（观察） |
| O16 | Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal；沿用观察 | 否（观察） |
| O17 | `C-c` 卡 `threading._shutdown` | 23:50:25 的 Ctrl+C 经 `Entering console mode`→`Stopping the monitoring...`→`Application stopped` 正常退出，未出现卡死/挂起日志；窗口内无新卡死样本 | 否（观察） |
| N2 | 无守护（systemd/crontab） | 未复查；23:52:05 重启为人工操作；沿用运维风险 | 否（观察） |
| 新观察 A | #593A 08:39 热力兑换入口/福袋入口 not found | 用户 `@我 兑换福袋` / `@我 房间一共有几个福袋` 触发；两签名各 1 次，事件驱动、无重复 | 否（观察） |
| 新观察 B | #593A 20:19–23:37 座位/抽屉/座卡事件 | `No occupant` 9/10 多次（20:19、20:30、23:00、23:28、23:55）、`close_button_1` W（20:31、23:00、23:56）、`_toggle 展开` W（20:31、23:01）、`react_to_page`（20:19、23:26、23:50、23:53）、`drawer_session`（23:26:48 admin:Joyer、23:57:53 scrape_online_users）；均事件驱动、自愈；无固定间隔 | 否（观察） |
| 新观察 C | #593A `verify_focus_consistency` W×3（23:27:42、23:28:30、23:37:01） | 专注麦位人数 5 vs 已落座 4；重扫指纹一致后按设计停止重扫等待新信息；由座位变化/专注人数更新触发（23:26 Joyer 进房、23:36 座位消失）；间隔 48s/511s 不规则；非周期 | 否（观察/建议后续 triage） |
| 新观察 D | #593A 23:26:48 `check_seats_on_entry` E Traceback（StaleElementReferenceException `userRoot`） | Joyer 进房触发座位检查时 `_desk_bounds` 读取 stale；同秒 `drawer_session` W；命令继续 `2/2 commands processed`、自动续订成功；23:29:00 找到 seat 9 自愈；单次 | 否（观察） |
| 新观察 E | #593A 22:39:38、23:35:16 `sweep:518` W（chat_backfill 锁内） | `scroll_container_until_element` 达到最大滑动次数未找到 `message_content`，随后聊天窗正常关闭；无 Traceback；两次间隔 55m38s，事件驱动 | 否（观察） |
| 新观察 F | #593B 23:52:51–52 `_perform_swipe` E Traceback ×3、`confirm_seat` E、`_after_party_created` W | 23:50:25 人工 Ctrl+C 停止、23:52:05 手动重启后创建新派对（`派对关闭了`→建新房）；操作员 23:52:48 `!stop` 暂停恰落在落座流程 → `wait_for_element_clickable skipped ... runtime paused by !stop` → `confirm_seat:704 Failed to find confirm button` → `Failed to seat owner`；3 次 swipe `InvalidElementStateException` 集中在 1 秒内；23:53:04 恢复；无周期性；单次事件 | 否（观察/风险：暂停会打断房主落座且不重试） |
| 新观察 G | #593B 23:53:17 `soul_webview` stale W、23:55:14 seat 10、23:56:33/41 close_button_1、23:57:53 drawer_session | 新房间 notice 更新/座位/礼物/抽屉事件；均自愈；无重复周期 | 否（观察） |
| 新观察 H | 23:50:04 `/end` + 23:50:25 人工控制台 Ctrl+C + 23:52:05 手动重启，新建房间 `FM15321640` | `end_party_ui` 结束旧派对；`KeyboardInterrupt` 进入 console 并停止（`Application stopped`）；新房间创建成功、notice 设置成功；非代码故障 | 否（人工操作记录） |
| 新观察 I | `Online users count mismatch` #593=7 全 D；`room_name_in_dialog` #593=19 全 D；`play_mode_key` #593=2 INFO 自愈 | 与 run40 相同模式；级别均为 D/I | 否（保持） |
| 旧观察 P3 / run24 / `play_mode_key` / #576 / #577 | 见上；`_read_playlist_items:87`=0、`confirm_seat:653`=0 | 保持观察 | 否（保持） |
| 杂散文件 | `logs/160` 仍存在（131 B，mtime 2026-12-15 02:25:31）；`logs/[W]` 已不存在（`No such file or directory`） | 未查看 `160` 内容、未清理；`[W]` 已被外部移除（非本轮动作） | 否（观察） |
| 旧聊天日志异常 | `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30:04）含 1233 行匹配 `12-15|12-16` | 按 mtime 应属更早年份历史内容【推断】；已从 24h 统计排除；未修改/未清理 | 否（观察） |

---

## 6. 问题分级清单与「本轮不修」清单

### 6.1 问题分级

**P0/P1（本轮必修代码问题）**
- **无**。当前构建 #593 W=67 / E=7 / TB=4 全部为事件驱动或人工操作触发，无周期性 WARNING；无 open ready-for-agent issue；#587/#588/#592/#593 修复无回退证据。

**P2（外部链路/外部设备，非业务代码）**
- **窗口内无 P2**。12-14 22:06 的 Note9 `adbExec`/`getprop` 超时 P2（1749s）已滚出窗口；本轮窗口 `_init_driver`=0、`Service unavailable`=0、Appium PID 未变。N2 无守护（未复查）仍是运维风险。

**P3（观察 / 建议修 / 待 triage）**
- **#593A `verify_focus_consistency` W×3**（23:27:42、23:28:30、23:37:01）：专注人数 5 vs 已落座 4，重扫指纹一致后按设计停止重扫；事件驱动、非周期；观察（若后续高频出现再 triage）。
- **#593A 23:26:48 `check_seats_on_entry` E Traceback**（StaleElementReferenceException `userRoot`）：单次、命令完成、23:29:00 自愈；观察。
- **#593B 23:52:51–52 `_perform_swipe` E Traceback ×3 + `confirm_seat` E/`_after_party_created` W**：操作员 `!stop` 暂停与建新房落座流程交叉导致房主落座失败；单次、房间随后正常（23:53:07 校验、notice 成功）；观察/风险（暂停后无重试）。
- **#593A 23:29:18 `input_box_entry` W + `send_message` E**：单次，同 #588 既有签名；观察。
- **#593A 22:39:38/23:35:16 `sweep` W（chat_backfill 锁内）**：达最大滑动次数未找到 `message_content`，随后正常关闭；观察。
- **#593A/B 座位/抽屉/座卡/stale 瞬态**：`No occupant` 7 次、`close_button_1` 6 次、`_toggle 展开` 2 次、`react_to_page` 4 次、`drawer_session` 2 次、`soul_webview` stale 2 次、greet W 4 次；均事件驱动、自愈；观察。
- **聊天窗关闭兜底 W 对 #593=12 次**（08:26…17:00，17:00:34 后无新增）：与 run40 同批，未增长/未恶化，间隔不固定；观察。
- **`:next` 同批重复执行观察**：当前构建 5 次均单次；根因未确认，待协调者 triage。
- **#588 UI Traceback=4**：`_perform_swipe` InvalidElementStateException×1、`expand_rescan_and_collapse` StaleElementReferenceException×2、`click_element_at` StaleElementReferenceException×1，全在 00:10–00:13 扰动窗口；#593 无同型复发（`_perform_swipe` 仅在 23:52 新一次）；观察。
- **人工 `/end` + Ctrl+C + 重启**：23:50–23:52，非代码故障；新房间 `FM15321640` 运行正常。
- **复检窗外新增（00:04:34–00:16:41）**：`expand_rescan_and_collapse` 00:07:32 Traceback、`click_element_at` 00:12:31 Traceback、`sweep` 00:12:56、`get_element_text` stale 00:13:06、`avatar_card` E 00:16:25 等 + `!stop` 暂停/恢复、`/pack redeem` `/pack open` 命令；不计入本轮 24h 窗口，列入下一轮关注。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | 窗口内无 P2（`_init_driver`=0、`Service unavailable`=0）；`retry in` 3 条全在 #588 | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / 退出 | 23:50:25 Ctrl+C 经 console 流程正常退出（无 `threading._shutdown` 卡死日志） | 观察 |
| O15 P2 失败后密集重试 | 窗口内无 P2，`_init_driver`=0 | 观察 |
| N2 无守护 | 未复查；23:52:05 重启为人工操作 | 观察（运维风险） |
| P3 在线人数不一致 | #593 7 条全 D；窗口 8 条（+ #588 1） | 保持观察 |
| run24 `room_name_in_dialog` | #593 19 条全 D 级，无 W | 保持 |
| `play_mode_key` | 仅 INFO 自愈 `unknown -> random`（2 条：07:00:26、23:55:36） | 保持 |
| #576 / #577 | 0 次（`_read_playlist_items:87`=0、`confirm_seat:653`=0） | 保持 |

**已修复保持**
- **#592（PR #593 / e7017793）**：已部署；当前构建两段补漏路径 93 次运行、锁配对平衡、锁内无 Traceback；未见回退。原热力贡献礼物 E2E 场景未命中，AC-E2E 顺延。
- **#591 / #589**：修复保持部署；窗口内无真实热力贡献事件（`Heat contribution received`=0），16:54 房主礼物单次处理但不能替代热力贡献样本，AC-E2E 仍顺延，无回退证据。
- **#587**：#593 5 次实测正序通过（13–23s），未回退。
- **#585 / #584（P4 歌单保护）**：窗口内 `rejected by song protection`=0、`retrying (`=0；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 6.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 3 段短时服务中断（03:56 部署 35s、06:02 部署 24s、23:50 人工停止/重启 113s） | **不修代码** | 前两段为已知构建切换部署（run36/run37）；第三段为操作员 `/end` + Ctrl+C + 手动重启（`runtime_loop.py` KeyboardInterrupt 分支）；非业务缺陷 |
| 23:52 `!stop` 暂停导致房主落座失败（`confirm_seat` E）与 3 次 `_perform_swipe` Traceback | **不修（观察/风险）** | 操作员误在落座期间暂停；事件驱动、单次；房间随后验证/notice 成功；若后续反复出现再考虑暂停后重试落座 |
| #593A 23:26:48 `check_seats_on_entry` Traceback | **不修（观察）** | 单次 StaleElementReferenceException；命令处理完成、自动续订成功、23:29:00 找到座位；已自愈 |
| #593A `verify_focus_consistency` W×3 | **不修（观察）** | 源码已有防重复展开保护（指纹一致停止重扫）；事件驱动、48s/511s 不规则；非周期 |
| #593A 22:39/23:35 `sweep` W | **不修（观察）** | chat_backfill 达最大滑动次数后正常关闭聊天窗；无 Traceback；事件驱动 |
| #593 聊天窗兜底 W 对 ×12、座位/greet/close_button/stale 瞬态 | **不修（观察）** | 事件驱动、自愈、无固定周期；较 run40 未增长 |
| 23:29:18 input_box W + send_message E | **不修（观察）** | 单次，与 #588 历史签名同型；后续消息正常 |
| 16:54 房主礼物单次事件 | **不修（观察）** | 单次派发、单次处理、感谢消息一条；无重复或异常 |
| `:next` 同批执行两次 | **本轮不修（观察/待 triage）** | 当前构建未复现（5 次均单次）；根因未确认 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #592/#589 AC-E2E、P4/AC-PROD | **不修（验证项）** | 需等待真实热力贡献礼物事件窗口与 P4 拒绝窗口；当前无生产样本 |
| `chat_2026-07-09_17-30-04.log`、`logs/160` | **不动（观察）** | 历史文件/未查看内容；按边界不清理 |
| 复检窗外 00:04–00:16 新增 W/E/TB 与 `!stop`/`/pack` 命令 | **不修（下一轮关注）** | 位于 24h 窗口终点之外；均为用户交互/座位事件驱动，待下一轮观察是否复发 |

---

## 7. 修复链判定

### 7.1 判定：**不建议进入修复链（本轮无必修项）**

理由：
1. **无 open 且 `ready-for-agent` 的 issue**：`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 为空，全部 open issue 亦为空；仓库无待修 issue。
2. **无周期性 WARNING**：当前构建 #593 的 67 W / 7 E / 4 TB 全部为事件驱动或人工操作触发；聊天窗关闭 W 对仍为 12 次且 17:00:34 后无新增；`verify_focus_consistency` W×3 间隔 48s/511s；`_perform_swipe` E×3 为 1 秒内突发；无时间/轮询驱动周期签名。
3. **无代码回归**：#592/#593 补漏路径 93 次运行、锁配对平衡、无锁内 Traceback；#587 在当前构建 5 次实测通过；#589 无新热力贡献样本但无回退证据；P4 拒绝分支未触发（仍未验证）。
4. **当前构建健康**：Appium 200/ready、adb 双设备在线、进程稳定（巡查期间 PID 未变）、主日志持续增长；无恢复动作。窗口内无 P2。
5. **新增 W/E/TB 可解释**：23:26:48 为单次 StaleElementReferenceException 自愈；23:52:51–52 为操作员 `!stop` 暂停与建新房流程交叉导致单次 swipe 失败/房主落座失败；23:50 停止/重启为人工控制台操作；均不是重复性缺陷。

### 7.2 若协调者仍要求进入修复链

- **无可指定必修范围**（无 issue、无周期性告警、无回归）。
- 可选后续验证/观察（非本轮代码修复）：
  - 等待真实热力贡献礼物事件窗口补验 #589 与 #592 的 AC-E2E；
  - 等待 P4 拒绝窗口验证 AC-PROD；
  - 下一轮关注复检窗外 00:04–00:16 新增的 `expand_rescan_and_collapse` / `click_element_at` Traceback、`verify_focus_consistency`、`_perform_swipe` 与 `!stop` 暂停导致房主落座失败是否复发；
  - 运维侧关注 N2 无守护与 Note9 adb 链路（本窗无 P2）。

---

## 8. 未验证 / 疑点与下一轮关注点

| 项 | run40 分档 | run41 状态 | 说明 |
|---|---|---|---|
| #592 修复生产 E2E | 【未验证】 | **仍未验证** | #593 两段 93 对 `chat_backfill`/`_scan_missed_history`，锁内无 Traceback；`Heat contribution received`=0；16:54:07 为 heat_value=0 房主礼物单次处理；需真实热力贡献礼物事件补验 |
| #589 修复后真机复测（AC-E2E） | 【未验证】 | **仍未验证** | #593 `Heat contribution received`=0、`GIFT_RECEIVE`=0；需真实热力贡献事件 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | **仍未验证** | 拒绝分支 0 命中；需命中「非歌单拥有者 + Timer 整点 playlist」窗口 |
| P2 完整诊断段 | 【沿用 run37】 | **窗口内无 P2（本轮未重取）** | 12-14 22:06 P2 1749s 已滚出窗口；窗口内 `_init_driver`=0、`Service unavailable`=0 |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | **未复查（沿用）** | 当前构建 #593 5 次均单次 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | **仍未验证** | 窗口内 chat.log `skip`=0；未见真实 `/skip` 样本 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | **仍未验证** | 窗口内 `cancelled by administrative`=0 |
| N2 / O16 / O17 / O15 等遗留观察项 | 【本轮未复查】 | **仍未复查（沿用）** | N2 systemd/crontab、O16 `~/.appium`/journal 未重取；O17 无卡死样本；O15 无 P2/`_init_driver`=0 |
| `logs/160`、`logs/[W]` 杂散文件 | 【未验证】 | **部分变化：`160` 仍在、`[W]` 已不存在** | `160` 131 B mtime 2026-12-15 02:25:31，未查看内容、未清理；`ls '[W]'` 无此文件（外部移除，非本轮动作） |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` 含 12-15/12-16 行 | 【推断：更早年份历史】 | **判定维持【推断】** | 仍存在 27,433,023 B / mtime 2026-07-09 17:30:04，含 1233 行匹配；仍从 24h 统计排除 |
| n=1 历史 W/E 签名 | 【已统计未逐条定性】 | **已统计（28 个 n=1）** | #588:15、#593:13；#593 的 13 条已在 §2.2 / §5 列明 |
| 24h 可用性口径差异 | 【口径说明】 | **口径更新** | 全部服务中断 172s → 99.80%；严格停机口径（>300s + 双标记）0s → 100.00%；双标记均在窗内 0s → 100.00%；`!stop` 暂停 808s 不计停机 |
| 聊天窗关闭兜底 W 对趋势（run40 遗留 #1） | 【观察】 | **未增长/未恶化【已证实】** | #593 仍 12 次（与 run40 同批），17:00:34 后无新增；间隔不规则（§2.3） |
| `Heat contribution received`（run40 遗留 #2） | 【0】 | **仍为 0** | 全窗口 0；16:54:07 仅房主礼物；无热力贡献样本 |
| `GIFT_RECEIVE` / 房主礼物（run40 遗留 #3） | 【16:54:07 单次】 | **未复现新事件** | 仍仅 16:54:07 一次房主礼物；无新 `Gift received from user` 主日志事件；chat 另有常规礼物行 |
| `rejected by song protection` / `retrying (`（run40 遗留 #4） | 【0】 | **仍为 0** | 全窗口 0；P4 仍未验证 |
| 新观察：`verify_focus_consistency` W×3 | — | **【已证实】事件驱动** | 23:27:42、23:28:30、23:37:01；专注人数 5 vs 已落座 4；指纹一致停止重扫；间隔 48s/511s；下一轮观察是否复发 |
| 新观察：23:26:48 `check_seats_on_entry` Traceback | — | **【已证实】单次自愈** | StaleElementReferenceException `userRoot`；命令完成、自动续订成功、23:29:00 找到 seat 9 |
| 新观察：23:52 操作员 `!stop` 导致房主落座失败 + 3 次 `_perform_swipe` Traceback | — | **【已证实】单次事件** | 23:52:48 暂停 → 23:52:51–52 swipe 异常/`confirm_seat` 跳过/`Failed to seat owner`；23:53:04 恢复；无周期；风险：暂停打断落座且不重试 |
| 新观察：23:50 人工 `/end` + Ctrl+C + 23:52 手动重启、房间 `FM15321640` | — | **【已证实】人工操作** | 旧房结束；新房创建/notice/房间校验成功；非代码故障 |
| 复检窗外 00:04:34–00:16:41 新增 W/E/TB | — | **【已证实】窗外观察，不计 24h** | 含 `expand_rescan_and_collapse` 00:07:32 Traceback、`click_element_at` 00:12:31 Traceback、`sweep` 00:12:56、`get_element_text` stale 00:13:06、`avatar_card` E 00:16:25 等；伴 `!stop` 暂停与 `/pack redeem` `/pack open`；下一轮关注 |

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`e7017793` / #593，Appium 200/ready，adb 两台 device，当前进程 `23:52:05` 起稳定；巡查期间 PID 未变，日志复检 `00:16:41` 活跃）；**本轮未做恢复**；巡查前 `23:50:25` 人工 Ctrl+C 停止 + `23:52:05` 手动重启并新建房间 `FM15321640`。
- **24h 日志**：n=8173（D=3676 / I=4256 / W=124 / E=19 / C=98 / TB=8）；当前构建 #593 n=5954（D=2734 / I=3084 / W=67 / E=7 / C=62 / TB=4），无周期性 WARNING；历史构建 n=2219（W=57 / E=12 / TB=4）；chat n=679（I=635 / C=44）。
- **停机/可用性**：无 P2；3 段短时服务中断共 172s（部署切换 59s + 人工控制台停止/重启 113s）→ **可用性 ≈99.80%**（严格停机口径 0s → 100.00%；双标记窗内 0s → 100.00%）；`!stop` 暂停 808s 不计。
- **回归**：#592/#593 补漏路径 93 对运行、锁配对平衡、无 Traceback（无回退证据；热力贡献 E2E 顺延；16:54 房主礼物单次正常）；#589 无热力贡献新样本（无回退证据）；#587 当前构建 5 次实测正序（13–23s）未回退；P4/AC-PROD 仍未验证。
- **issue**：无 open issue（`ready-for-agent` + assignee=forchain 为空）；未改/未关/未开 issue。
- **修复链**：不建议进入修复链（无必修问题）。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run41-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run41-patrol-report.md`
