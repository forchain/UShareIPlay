# run42 巡检报告（24h 日志复核 + issue 巡检 + 回归复核 + 修复链判定）

- 主控 task：`task_1c0cf941719d`；dispatch：`ctx_c60b6d7b9c7d`；轮次：run42（2026-12-16 05:0x CST）。
- 时间基准：远端 `2026-12-16 05:07:18 CST`（首轮快照，也是 24h 统计窗口终点；复检 `05:17:35 CST`，间隔 10m17s）；远端健康取证见 [run42-health-report.md](./run42-health-report.md)。**本轮未做服务恢复**（巡查前后均健康）。
- 24h 窗口：**`12-15 05:07:18 → 12-16 05:07:18 CST`**（滚动 24h，按记录时间戳裁剪；先按文件名日期 + mtime 筛出窗口内文件，再用记录时间戳裁剪）。
- 当前构建 = **#593（`e7017793a72758ec1bcdd7b8623ae457367f122e`，PR #593，squash 提交标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）**。窗口内 #593 有**两个运行段（同一 HEAD/代码）**：
  - **#593A**：`12-15 06:02:28 → 23:50:25`，文件 `UShareIPlay_2026-12-15_23-50-25.log`（run37 部署启动；`logger 设置完成` 06:02:28，`开始主监控循环` 06:02:28，启动房间 `FM18633292`）。
  - **#593B**：`12-15 23:52:18 → 12-16 05:06:32`，文件 `UShareIPlay.log`（23:50:25 人工控制台停止后、23:52:05 手动 `bash ./run.sh` 重启；`logger 设置完成` 23:52:18；重建新房间 `FM15321640`，23:53:07 `Room verified at room_id_event`）。
- 历史构建：`#591`（`UShareIPlay_2026-12-15_06-02-04.log`，窗口内 `05:09:42→06:02:04`，n=181，W/E/TB=0）。`#588`（`UShareIPlay_2026-12-15_03-56-39.log`，mtime 12-15_03:56，末条 03:56:39 在窗口起点 05:07:18 之前）及更早文件本窗口内 0 条记录，已排除。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。`Traceback` 计数 = 记录文本含 `Traceback` 即计 1。
- 分档沿用【已证实】/【推断】/【未验证】。
- 强制纪律遵守情况与面板清单见健康报告 §0/§1（`pane list` 实测）；本轮只向 `w1:p9`、`w1:pA` 注入只读脚本，未触碰 `w1:p1`/`w1:pB`/`w2:p1` 等，未向服务投递命令。

> 关键背景：24h 全窗口 n=7406（W=84 / E=11 / TB=6）；**当前构建 #593 合计 n=7225（W=84 / E=11 / TB=6）**，其中 #593A 5326 条（W58/E3/TB1）、#593B 1899 条（W26/E8/TB5）；历史 #591 n=181（W/E/TB=0）。**当前构建无周期性 WARNING**（16 个 n≥2 签名全部事件驱动/人工操作触发，间隔均不规则；聊天窗关闭 W 对 13 次，末次 00:51:24，距上次 7h50m50s；`verify_focus_consistency` W×3 间隔 48s/511s；`_perform_swipe` E×3 集中在 1 秒内 23:52:51–52）。窗口内**无 P2**；服务中断仅 2 段共 137s（#591→#593A 部署切换 24s、人工控制台停止/重启 113s），**可用性 ≈99.84%**（严格停机口径 0s → 100.00%）。**首次命中生产热力贡献样本**：`12-16 00:05:29 Heat contribution received from user 'IFF': +4995 heat`（单次派发、单次处理、感谢消息 1 条、数值与 chat `贡献出4995热力值` 一致）——#589/#592 无回退证据（单样本）；`rejected by song protection`=0、`retrying (`=0（P4 仍未验证）；仓库无 open issue，本轮建议**不进入修复链**。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**7406**，D=3320 / I=3906 / **W=84 / E=11** / C=85，`Traceback`=**6** | 3 个有窗口内记录的 UShareIPlay 日志文件（§2.1）；chat 日志（3 个窗口内文件）n=595（I=556 / C=39 / W=0 / E=0 / TB=0）。 |
| 段 B｜当前构建 #593（06:02:28→05:06:32，两段运行） | n=**7225**，D=3252 / I=3795 / **W=84 / E=11** / C=83 / **TB=6** | #593A n=5326（D2496/I2714/W58/E3/C55/TB1）+ #593B n=1899（D756/I1081/W26/E8/C28/TB5）（§2.2.1）。 |
| 历史构建段 | n=**181**，D=68 / I=111 / **W=0 / E=0** / C=2 / TB=0 | 仅 #591（05:09:42→06:02:04）；#588 及更早本窗内 0 条。 |
| **周期性 WARNING** | **无：当前构建无周期性 WARNING；全窗口未发现时间/轮询驱动型周期签名** | #593 的 95 条 W/E 全部为事件驱动瞬态或人工操作触发（§2.2.1、§2.2.2、§2.3）；16 个 n≥2 签名间隔均不规则（最大成簇为 1 秒内 `_perform_swipe` ×3 与 00:05/00:07/00:12/00:16 用户/操作员交互簇）；无整点重复。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retrying (`=0；#593 整点 07:00–13:00 Timer playlist 全部成功，14:00 为预设定时 `/radio`；#591 06:00 Timer、#593B 00:00–05:00 Timer playlist 也成功。 |
| **#592/#593 回归** | **无回退证据；命中 1 次生产热力贡献样本（单次、数值一致）；脚本化真机 AC-E2E 仍未做** | #593 `chat_backfill` 104 对 acquire/release（#593A 89 + #593B 15）、`_scan_missed_history` 104，锁内 W/E 29 条（#593A 26 + #593B 3，均为聊天窗关闭 W 对/sweep），锁内 Traceback=0；`12-16 00:05:29 IFF +4995 heat` 在 backfill 锁内单次接收与处理（§3.1）。 |
| **#589 回归** | **无回退证据；首次命中真实热力贡献礼物事件（单样本，单次派发/处理/感谢）** | 全窗口 `Heat contribution received`=1（#593B 00:05:29 IFF +4995 heat）；`GIFT_RECEIVE`=0；`handle_gift_receive`=4 行 = 2 个事件各 2 行（16:54:07 房主礼物 + 00:05:29 IFF 热力贡献）；chat.log 同秒仅 1 条 `恭喜IFF在此房间贡献出4995热力值` + 1 条 `souler[IFF]送给Outlier`（§3.2）。 |
| **#587 回归** | **未回退（当前构建 5 次真机样本正序，与 run40/run41 同一批）** | #593A 五次 `:next` 的 `正在添加…` 受理确认均先于 `Clicked next button` 13–23s（09:40、09:49、10:45、11:16、16:03）；#593B 无 `:next` 新样本（§3.3）。 |
| 停机 | **窗口内 2 段短时服务中断，合计 137s ≈ 2m17s；无 P2** | 构建切换 06:02:04→06:02:28（24s，#591→#593A）；人工控制台停止 23:50:25→23:52:18（113s，后手动重启并重建房间 `FM15321640`）。`!stop` 暂停共 722s（进程存活，不计停机）。 |
| **24h 可用性** | **≈99.84%**（全部服务中断口径 137s）；严格停机口径（>300s 且双标记）**0s → 100.00%**；双标记均在窗内 **0s → 100.00%** | 见 §2.4；`(86400-137)/86400 = 99.8414%`。窗口内无 P2、无 >300s 停机段（29 处 >300s 间隔均为业务空闲/`!stop` 暂停）。 |
| issue 巡检 | **无 open issue（`ready-for-agent` + assignee=forchain 为空；全部 open 也为空）** | 2026-12-16 05:06 CST，`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 空；全部 open 空；`gh` 活跃账号 `forchain` 与 `origin` 一致（§4）。 |
| **修复链判定** | **不建议进入修复链** | 无 open ready-for-agent issue、无周期性 WARNING、无代码回归；当前构建健康，窗口内 W/E/TB 为事件驱动/人工操作触发（§6、§7、§8）。 |

> 一句话：**当前构建 #593（`e7017793`）健康、无周期性 WARNING、无代码回归；窗口内 Traceback 共 6 条（较 run41 窗口新增 00:07:32 `expand_rescan_and_collapse` stale `userRoot`、00:12:31 `click_element_at` stale `webview_soul` 两条，另 23:52:51–52 操作员 `!stop` 期间的 `_perform_swipe` ×3 与 run41 同批、23:26:48 `check_seats_on_entry` 与 run41 同批）均为孤立事件驱动、可解释；#587 5 次正序样本维持；**首次命中生产热力贡献样本（00:05:29 IFF +4995 heat，单次处理、数值一致）**，#589/#592 无回退证据；24h 可用性约 99.84%；仓库无 open issue，本轮建议不进入修复链。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断“修复保持 / 新问题”以**当前构建 #593（06:02:28 起，含 #593A/#593B 两段）**为准，`#591` 作对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不能据此推断发送延迟或断言用户行为。
- **chat 统计文件范围**：本轮窗口内 3 个文件：`chat_2026-12-15_06-01-15.log`、`chat_2026-12-15_23-50-14.log`、`chat.log`。排除：`chat_2026-12-15_03-43-42.log`（mtime `12-15_03:43` < 窗口起点 `05:07:18`，末条 `12-15 03:43:42`，窗口内 0 条）；`chat_2026-12-14_23-12-15.log`（mtime `12-14_23:12`，窗口前）；`chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime `2026-07-09 17:30:04`，含 1233 行匹配 `12-15|12-16`，按文件名/mtime 判为更早年份历史内容【推断】，**不计入本轮 24h 窗口**，未修改，见 §8）。
- **UShareIPlay 文件范围**：窗口内有记录的文件 3 个（`UShareIPlay_2026-12-15_06-02-04.log`、`UShareIPlay_2026-12-15_23-50-25.log`、`UShareIPlay.log`）。排除示例：`UShareIPlay_2026-12-15_03-56-39.log`（mtime `12-15_03:56` < 窗口起点；末条 `12-15 03:56:39`，窗口内 0 条）、`UShareIPlay_2026-12-14_23-54-14.log`（末条 12-14 23:54:14）及更早文件（0 条）。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；`!stop` 暂停（进程存活）不计停机。同时列出部署/构建切换与人工控制台停止等短时服务中断，单独归类。窗口起点无跨窗停机（起点处于 #591 运行段内）。
- 健康报告已确认：`05:07:18 → 05:17:35` 心跳持续，当前进程 PID/启动时间未变，当前 run 无 `Application stopped`。
- **面板清单（`pane list` 实测）**：`w1:p1` `./appium.sh`、`w1:pB` `./run.sh`（focused）、`w1:p9` 仓库 shell、`w1:pA`/`w1:p5`/`w1:pC` logs shell、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（无关）。本轮只向 `w1:p9`、`w1:pA` 注入只读脚本，未触碰其他面板（详见健康报告 §1）。

---

## 2. 段 A｜24h 全窗口（`12-15 05:07:18 → 12-16 05:07:18`）

### 2.1 按文件分布（UShareIPlay 合计 7406 条；chat 合计 595 条）

原始输出（`/tmp/run42_an.out`）：

```text
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#593B n=1899 D=756 I=1081 W=26 E=8 C=28 TB=5 first=12-15 23:52:18 last=12-16 05:06:32
UShareIPlay_2026-12-15_06-02-04.log build=#591 n=181 D=68 I=111 W=0 E=0 C=2 TB=0 first=12-15 05:09:42 last=12-15 06:02:04
UShareIPlay_2026-12-15_23-50-25.log build=#593A n=5326 D=2496 I=2714 W=58 E=3 C=55 TB=1 first=12-15 06:02:28 last=12-15 23:50:25
=== BUILD_STATS ===
#591 n=181 D=68 I=111 W=0 E=0 C=2 TB=0
#593A n=5326 D=2496 I=2714 W=58 E=3 C=55 TB=1
#593B n=1899 D=756 I=1081 W=26 E=8 C=28 TB=5
TOTAL n=7406 D=3320 I=3906 W=84 E=11 C=85 TB=6
=== CHAT_STATS ===
chat.log n=94 D=0 I=93 W=0 E=0 C=1 TB=0 first=12-15 23:53:08 last=12-16 05:02:03
chat_2026-12-15_06-01-15.log n=5 D=0 I=5 W=0 E=0 C=0 TB=0 first=12-15 05:19:44 last=12-15 06:01:15
chat_2026-12-15_23-50-14.log n=496 D=0 I=458 W=0 E=0 C=38 TB=0 first=12-15 06:03:21 last=12-15 23:50:14
CHAT_TOTAL n=595 D=0 I=556 W=0 E=0 C=39
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 25
CHAT_PAT [Heat contribution] = 0
CHAT_PAT [GIFT] = 0
CHAT_PAT [+16666] = 0
CHAT_PAT [+9999] = 0
CHAT_PAT [+99990] = 0
CHAT_PAT [skip] = 0
CHAT_PAT [cancelled by administrative] = 0
CHAT_PAT [souler[] = 381
```

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-15_06-02-04.log` | #591 | 181 | 68 | 111 | 0 | 0 | 2 | 0 | 05:09:42→06:02:04 |
| `UShareIPlay_2026-12-15_23-50-25.log` | **#593A** | 5326 | 2496 | 2714 | 58 | 3 | 55 | 1 | 06:02:28→23:50:25 |
| `UShareIPlay.log` | **#593B** | 1899 | 756 | 1081 | 26 | 8 | 28 | 5 | 23:52:18→05:06:32 |
| `UShareIPlay_2026-12-15_03-56-39.log` | #588 | 0 | — | — | — | — | — | — | 末条 12-15 03:56:39 在窗口起点前（mtime 12-15_03:56） |
| `UShareIPlay_2026-12-14_23-54-14.log` 及更早 | #588 及更早 | 0 | — | — | — | — | — | — | 全在窗口前 |
| **合计（全窗口）** | — | **7406** | **3320** | **3906** | **84** | **11** | **85** | **6** | — |

- 历史构建小计（#591）：n=**181**，D=68 / I=111 / **W=0 / E=0** / C=2 / TB=0；当前构建 #593（#593A+#593B）：n=**7225**，D=3252 / I=3795 / **W=84 / E=11** / C=83 / TB=6。
- chat 日志窗口合计（3 文件）：n=**595**（D=0、I=556、C=39、W=0、E=0、TB=0）。`送给` 行 **25 条**（含 12-15 16:54:07 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer` 房主礼物行与 12-16 00:05:29 `[I] souler[IFF]送给Outlier` 热力贡献礼物行）；`Heat contribution`=0、`GIFT`=0、`+16666`/`+9999`/`+99990`=0、`skip`=0、`cancelled by administrative`=0。
- 排除文件示例及理由：`UShareIPlay_2026-12-15_03-56-39.log`（mtime `12-15_03:56`、末条 `12-15 03:56:39`，早于窗口起点 `05:07:18`）；`chat_2026-12-15_03-43-42.log`（mtime `12-15_03:43`、末条 `12-15 03:43:42`，早于窗口起点）；`chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime `2026-07-09 17:30:04`，含 1233 行匹配 `12-15|12-16`，按文件名/mtime 判为更早年份历史【推断】）。未修改/未删除任何文件。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2 全部列出，按次数排序）

原始聚类输出（`/tmp/run42_an.out`，节选签名与间隔；完整 TIMES 在远端文件）：

```text
=== SIGS_N>=2 ===
SIG n=13 lvl=W in_current=True builds=#593A:12,#593B:1 first=12-15 08:26:19 last=12-16 00:51:24
  TEXT: ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)
  TIMES: 08:26:19,09:32:34,14:09:19,14:39:50,15:37:27,15:40:08,15:50:08,16:24:44,16:27:28,16:42:16,16:52:59,17:00:34,12-16 00:51:24
  INTERVALS_S: 3975,16605,1831,3457,161,600,2076,164,888,643,455,28250
SIG n=13 lvl=W in_current=True builds=#593A:12,#593B:1 first=12-15 08:26:18 last=12-16 00:51:24
  TEXT: wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds
  INTERVALS_S: 3976,16605,1831,3457,161,600,2076,164,888,643,455,28250
SIG n=8 lvl=W in_current=True builds=#593A:6,#593B:2 first=12-15 15:36:04 last=12-16 00:04:34
  TEXT: _handle_occupied_seat:N - No occupant for seat N
  INTERVALS_S: 2886,14121,656,8994,1704,1589,560
SIG n=8 lvl=W in_current=True builds=#593A:3,#593B:5 first=12-15 20:19:47 last=12-16 00:16:31
  TEXT: react_to_page:N - No events triggered, pressed back to exit unknown page
  INTERVALS_S: 11223,1413,163,721,7,211,466
SIG n=6 lvl=W in_current=True builds=#593A:4,#593B:2 first=12-15 15:36:14 last=12-15 23:56:41
  TEXT: wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds
  INTERVALS_S: 8,17701,8973,3337,8
SIG n=4 lvl=W in_current=True builds=#593A:4 first=12-15 08:52:29 last=12-15 23:29:19
  TEXT: handle:N - Failed to find greet button
  INTERVALS_S: 27101,3731,21778
SIG n=3 lvl=E in_current=True builds=#593B:3 first=12-15 23:52:51 last=12-15 23:52:52
  TEXT: _perform_swipe:N - Error performing swipe: Traceback (most recent call last): | ...
  INTERVALS_S: 0,1
SIG n=3 lvl=W in_current=True builds=#593A:2,#593B:1 first=12-15 22:39:38 last=12-16 00:12:56
  TEXT: sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content
  INTERVALS_S: 3338,2260
SIG n=3 lvl=W in_current=True builds=#593A:3 first=12-15 23:27:42 last=12-15 23:37:01
  TEXT: verify_focus_consistency:N - Rescan still disagrees with focus count (N seated vs N) with byte-identical readings; ... seated seats: [N, N, N, N]
  INTERVALS_S: 48,511
SIG n=2 lvl=W in_current=True builds=#593A:1,#593B:1 first=12-15 23:42:06 last=12-16 00:05:03
  TEXT: _dismiss_card:N - Seat N: seat card was already dismissed before close, skipping press_back
  INTERVALS_S: 1377
SIG n=2 lvl=W in_current=True builds=#593A:2 first=12-15 20:31:41 last=12-15 23:01:08
  TEXT: _toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态
  INTERVALS_S: 8967
SIG n=2 lvl=W in_current=True builds=#593B:2 first=12-16 00:07:32 last=12-16 00:16:27
  TEXT: _toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态
  INTERVALS_S: 535
SIG n=2 lvl=W in_current=True builds=#593B:2 first=12-15 23:57:53 last=12-16 00:05:10
  TEXT: drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉
  INTERVALS_S: 437
SIG n=2 lvl=E in_current=True builds=#593A:1,#593B:1 first=12-15 23:29:18 last=12-16 00:05:03
  TEXT: send_message:N - cannot find input box entry, might be in loading
  INTERVALS_S: 2145
SIG n=2 lvl=W in_current=True builds=#593A:1,#593B:1 first=12-15 23:29:18 last=12-16 00:05:03
  TEXT: wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds
  INTERVALS_S: 2145
SIG n=2 lvl=W in_current=True builds=#593A:1,#593B:1 first=12-15 12:02:34 last=12-15 23:53:17
  TEXT: wait_for_element_clickable:N - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul
  INTERVALS_S: 42643
```

| 签名（数字归一为 N） | 级别 | 24h 次数 | 首末时间（12-15→12-16 CST） | 归属构建 | 是否仍在当前构建 | 相邻间隔（秒） | 定性 |
|---|---|---:|---|---|---|---|---|
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 13 | 08:26:18 → 00:51:24 | #593:13（#593A 12 +#593B 1） | **是（13）** | 3976,16605,1831,3457,161,600,2076,164,888,643,455,28250 | 与下条成对；聊天窗关闭兜底后 `press_back` 成功；事件驱动，观察 |
| `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 13 | 08:26:19 → 00:51:24 | #593:13（#593A 12 +#593B 1） | **是（13）** | 3975,16605,1831,3457,161,600,2076,164,888,643,455,28250 | 与上条成对；间隔不固定，非周期（§2.3）；较 run40/run41 新增 1 次（00:51:24），观察 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 8 | 15:36:04 → 00:04:34 | #593:8（#593A 6 +#593B 2） | **是（8）** | 2886,14121,656,8994,1704,1589,560 | 座位时序瞬态（间隔不规则）；观察 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 8 | 20:19:47 → 00:16:31 | #593:8（#593A 3 +#593B 5） | **是（8）** | 11223,1413,163,721,7,211,466 | 导航兜底；#593B 新增 00:05:07/00:05:14/00:08:45/00:16:31 均在用户/操作员交互簇内；事件驱动，观察 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 6 | 15:36:14 → 23:56:41 | #593:6（#593A 4 +#593B 2） | **是（6）** | 8,17701,8973,3337,8 | 送礼/房管/礼物弹窗关闭按钮瞬态；观察 |
| `handle:N - Failed to find greet button` | W | 4 | 08:52:29 → 23:29:19 | #593A:4 | **是（4）** | 27101,3731,21778 | 欢迎按钮瞬态；观察 |
| `_perform_swipe:N - Error performing swipe: Traceback (most recent call last):` | E | 3 | 23:52:51 → 23:52:52 | #593B:3 | **是（3）** | 0,1 | 操作员 `!stop` 暂停期间建新房滚动座位面板；1 秒内突发；事件驱动，观察 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 3 | 22:39:38 → 00:12:56 | #593:3（#593A 2 +#593B 1） | **是（3）** | 3338,2260 | 均在 `chat_backfill` 锁内，随后聊天窗正常关闭；无 Traceback；观察 |
| `verify_focus_consistency:N - Rescan still disagrees with focus count (N seated vs N) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [N, N, N, N]` | W | 3 | 23:27:42 → 23:37:01 | #593A:3 | **是（3）** | 48,511 | 防重复展开保护；由座位变化/专注人数更新触发；事件驱动，观察 |
| `_dismiss_card:N - Seat N: seat card was already dismissed before close, skipping press_back` | W | 2 | 23:42:06 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 1377 | 座位卡瞬态；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | 20:31:41 → 23:01:08 | #593A:2 | **是（2）** | 8967 | 座位面板瞬态；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 2 | 12-16 00:07:32 → 00:16:27 | #593B:2 | **是（2）** | 535 | 座位面板瞬态（00:07:32 与 `expand_rescan_and_collapse` Traceback 同秒）；观察 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 2 | 23:57:53 → 00:05:10 | #593B:2 | **是（2）** | 437 | 在线用户抽屉瞬态；观察 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 2 | 23:29:18 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 2145 | 与下条成对；观察 |
| `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | W | 2 | 23:29:18 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 2145 | 与上条成对；观察 |
| `wait_for_element_clickable:N - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul` | W | 2 | 12:02:34 → 23:53:17 | #593:2（#593A 1 +#593B 1） | **是（2）** | 42643 | notice 更新流程 stale；事件驱动自愈；观察 |

- n≥2 签名共 **16 个**、合计 **75 条** W/E 记录；其余 **20 条 n=1 签名**（20 条记录）全部属于当前构建（#593A 9 条、#593B 11 条），#591 无 W/E。
- 当前构建 20 条 n=1 明细（级别 | 时间 | 归属 | 签名）：
  - #593A（9 条）：`W|08:39:05|open_heat_exchange_entry:N - Heat exchange entry not found`；`W|08:39:05|wait_for_element:N - Element heat_exchange_entry:cn.soulapp.android:id/tvStepInfo not found within N seconds`；`W|08:39:51|open_pack_drawer:N - 未找到福袋入口`；`W|08:39:51|wait_for_element:N - Element pack_entry:cn.soulapp.android:id/tvLbLabelPackNormal not found within N seconds`；`E|08:52:28|_handle_occupied_seat:N - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N`；`E|23:26:48|check_seats_on_entry:N - Error checking seats: Traceback ...`；`W|23:26:48|drawer_session:N - [online_drawer] admin:Joyer 打不开在线用户抽屉`；`W|23:26:57|apply_probe_result:N - Seat N: popup identifies 'Joyer'; seat N only inherited them from the previous snapshot, so the move is unresolved there and the full rescan decides`；`W|23:27:26|apply_probe_result:N - Seat N: popup shows 'Joyer', who is already read on another seat this round; clearing ghost/residual occupant on seat N`。
  - #593B（11 条）：`W|23:52:27|try_enter_existing_party:N - 派对关闭了`；`W|23:52:52|wait_for_element_clickable:N - UI wait_for_element_clickable skipped for 'confirm_seat': runtime paused by !stop`；`E|23:52:52|confirm_seat:N - Failed to find confirm button`；`W|23:52:52|_after_party_created:N - Failed to seat owner: Failed to find confirm button`；`W|00:05:04|drawer_session:N - [online_drawer] admin:Outlier 打不开在线用户抽屉`；`W|00:05:05|drawer_session:N - [online_drawer] admin:Chainer 打不开在线用户抽屉`；`E|00:07:32|expand_rescan_and_collapse:N - Error during expand_rescan_and_collapse: Traceback ...`；`E|00:12:31|click_element_at:N - Error clicking element: Traceback ...`；`W|00:13:06|get_element_text:N - Error getting element text: ... StaleElementReferenceException ... '每日N点清零' ...`；`W|00:14:25|wait_for_element_clickable:N - Clickable element lucky_bag_entry://android.widget.FrameLayout[@resource-id="cn.soulapp.android:id/countDownLuckyBagView"] not found within N seconds`；`E|00:16:25|avatar_card:N - Seat N: tapping the avatar did not open a seat card within N.Ns`。
- 全部 16 个 n≥2 签名均无固定间隔/整点重复；#588 已滚出窗口（旧构建扰动窗口的 4 个签名与 4 条 TB 不再计入）。

### 2.2.1 当前构建 #593 细节（#593A `UShareIPlay_2026-12-15_23-50-25.log` + #593B `UShareIPlay.log`）

| 项 | 计数值 |
|---|---:|
| 记录 | **7225**（A 5326 + B 1899） |
| D / I / W / E / C | 3252 / 3795 / **84 / 11** / 83 |
| Traceback | **6**（A 1 + B 5） |
| `Application stopped` / `logger 设置完成` / `开始主监控循环` | 1（23:50:25 #593A） / 4（2 次启动 ×2 handler：06:02:28、23:52:18） / 2 |
| `toggle_paused` / `paused by !stop` | 10（#593A 4 + #593B 6） / 5（#593A 2 + #593B 3） |
| `Room verified` | 2：06:02:28 startup `FM18633292`（A）；23:53:07 room_id_event `FM15321640`（B） |
| `chat_backfill`（acquire+release 行） / `_scan_missed_history` | 208 行 = **104 对**（A 89 对 + B 15 对） / 104 |
| `Heat contribution received` / `GIFT_RECEIVE` / `handle_gift_receive` / `cumulative_heat` | **1**（#593B 00:05:29 IFF +4995 heat） / 0 / 4（2 事件 × 2 行：16:54:07 房主礼物、00:05:29 IFF 热力贡献） / 2 |
| `dispatch_intake:407 - Gift received from user` | 1（16:54:07 房主礼物，heat_value=0） |
| `dispatch_intake:403 - Heat contribution received` | **1**（00:05:29 IFF +4995 heat） |
| `正在添加` / `Clicked next button` | 11 / 5（5 次真机 `:next`，见 §3.3） |
| `Online users count mismatch`（全 D） / `_read_playlist_items:87` / `confirm_seat:653` | 10 / 0 / 0 |
| `room_name_in_dialog`（窗口内，全 D） | 27（#591 1 + #593A 16 + #593B 10） |
| `play_mode_key` | 2（07:00:26、23:55:36，均为 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`） |
| `rejected by song protection` / `retrying (` / `Service unavailable` / `retry in` | 0 / 0 / 0 / 0 |
| `Playback started` | 24（#591 1 + #593A 16 + #593B 7；Timer playlist/radio 06:00、07:00–13:00、14:00 radio、00:00–05:00 全部成功） |
| `Own message skipped` | 100（#591 3 + #593A 76 + #593B 21，正常抑制自身消息/重复扫到自身） |

**小时分布（#593，含 A+B）**：

| 小时 | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|
| 12-15 06 | 35 | 150 | 0 | 0 | 1 | 0 |
| 12-15 07 | 37 | 69 | 0 | 0 | 0 | 0 |
| 12-15 08 | 251 | 278 | 7 | 1 | 6 | 0 |
| 12-15 09 | 220 | 198 | 2 | 0 | 1 | 0 |
| 12-15 10 | 94 | 98 | 0 | 0 | 0 | 0 |
| 12-15 11 | 233 | 224 | 0 | 0 | 5 | 0 |
| 12-15 12 | 109 | 138 | 1 | 0 | 1 | 0 |
| 12-15 13 | 52 | 79 | 0 | 0 | 0 | 0 |
| 12-15 14 | 247 | 250 | 4 | 0 | 2 | 0 |
| 12-15 15 | 246 | 249 | 9 | 0 | 2 | 0 |
| 12-15 16 | 300 | 228 | 10 | 0 | 5 | 0 |
| 12-15 17 | 65 | 92 | 3 | 0 | 4 | 0 |
| 12-15 18 | 30 | 74 | 0 | 0 | 2 | 0 |
| 12-15 19 | 0 | 21 | 0 | 0 | 0 | 0 |
| 12-15 20 | 123 | 161 | 5 | 0 | 3 | 0 |
| 12-15 21 | 33 | 41 | 0 | 0 | 2 | 0 |
| 12-15 22 | 39 | 74 | 1 | 0 | 3 | 0 |
| 12-15 23 | 566 | 562 | 25 | 6 | 23 | 4 |
| 12-16 00 | 277 | 338 | 17 | 4 | 16 | 2 |
| 12-16 01 | 48 | 86 | 0 | 0 | 0 | 0 |
| 12-16 02 | 70 | 104 | 0 | 0 | 1 | 0 |
| 12-16 03 | 107 | 150 | 0 | 0 | 6 | 0 |
| 12-16 04 | 35 | 81 | 0 | 0 | 0 | 0 |
| 12-16 05 | 35 | 50 | 0 | 0 | 0 | 0 |

（#593 各小时 n 合计 7225，与 BUILD_STATS 一致；#593A 自 06:02:28 起，06 时仅含 06:02:28→06:59:59。）

**全窗口按小时分布（含历史构建 #591，对照；总 n=7406）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-15 05 | 103 | 33 | 68 | 0 | 0 | 2 | 0 |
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
| 12-16 00 | 652 | 277 | 338 | 17 | 4 | 16 | 2 |
| 12-16 01 | 134 | 48 | 86 | 0 | 0 | 0 | 0 |
| 12-16 02 | 175 | 70 | 104 | 0 | 0 | 1 | 0 |
| 12-16 03 | 263 | 107 | 150 | 0 | 0 | 6 | 0 |
| 12-16 04 | 116 | 35 | 81 | 0 | 0 | 0 | 0 |
| 12-16 05 | 85 | 35 | 50 | 0 | 0 | 0 | 0 |

**#593 全部 W/E 记录核对（95 条 = 84 W + 11 E）**：§2.2 的 16 个 n≥2 签名合计 75 条（上述 TIMES/INTERVALS 已逐条给出），加上本页列出的 20 条 n=1（#593A 9 + #593B 11），合计 95 条，与 BUILD_STATS 的 W+E 一致【已证实】。

原始 KEY_PATTERNS 输出（`/tmp/run42_an.out`）：

```text
=== KEY_PATTERNS ===
PAT [Heat contribution received] total=1 #593B=1
PAT [GIFT_RECEIVE] total=0
PAT [handle_gift_receive] total=4 #593A=2 #593B=2
PAT [cumulative_heat] total=2 #593A=1 #593B=1
PAT [Gift received from user] total=1 #593A=1
PAT [Heat] total=2 #593A=1 #593B=1
PAT [rejected by song protection] total=0
PAT [retrying (] total=0
PAT [正在添加] total=11 #593A=11
PAT [Clicked next button] total=5 #593A=5
PAT [chat_backfill] total=210 #591=2 #593A=178 #593B=30
PAT [_scan_missed_history] total=105 #591=1 #593A=89 #593B=15
PAT [Application stopped] total=1 #593A=1
PAT [logger 设置完成] total=4 #593A=2 #593B=2
PAT [开始主监控循环] total=2 #593A=1 #593B=1
PAT [toggle_paused] total=10 #593A=4 #593B=6
PAT [paused by !stop] total=5 #593A=2 #593B=3
PAT [Entering console mode] total=1 #593A=1
PAT [Stopping the monitoring] total=1 #593A=1
PAT [Room verified] total=2 #593A=1 #593B=1
PAT [Online users count mismatch] total=10 #593A=4 #593B=6
PAT [room_name_in_dialog] total=27 #591=1 #593A=16 #593B=10
PAT [play_mode_key] total=2 #593A=1 #593B=1
PAT [_read_playlist_items:87] total=0
PAT [confirm_seat:653] total=0
PAT [_init_driver] total=0
PAT [Service unavailable] total=0
PAT [retry in] total=0
PAT [Playback started] total=24 #591=1 #593A=16 #593B=7
PAT [Own message skipped] total=100 #591=3 #593A=76 #593B=21
PAT [Failed to seat owner] total=1 #593B=1
PAT [InvalidElementStateException] total=3 #593B=3
PAT [StaleElementReferenceException] total=4 #593A=1 #593B=3
PAT [Traceback] total=6 #593A=1 #593B=5
PAT [userRoot] total=2 #593A=1 #593B=1
PAT [dispatch_intake:407] total=1 #593A=1
```

原始 `PAT_DETAIL_SPECIAL` 输出（窗口内停止/启动/暂停标记）：

```text
-- toggle_paused --
  #593B UShareIPlay.log 12-15 23:52:48 | toggle_paused:324 - paused: True
  #593B UShareIPlay.log 12-15 23:53:04 | toggle_paused:324 - paused: False
  #593B UShareIPlay.log 12-16 00:07:28 | toggle_paused:324 - paused: True
  #593B UShareIPlay.log 12-16 00:08:32 | toggle_paused:324 - paused: False
  #593B UShareIPlay.log 12-16 00:08:48 | toggle_paused:324 - paused: True
  #593B UShareIPlay.log 12-16 00:11:32 | toggle_paused:324 - paused: False
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:41:02 | toggle_paused:324 - paused: True
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:41:20 | toggle_paused:324 - paused: False
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:42:06 | toggle_paused:324 - paused: True
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:49:46 | toggle_paused:324 - paused: False
-- Application stopped --
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:50:25 | stop:407 - Application stopped
-- logger 设置完成 --
  #593B UShareIPlay.log 12-15 23:52:18 | __init__:24 - AppHandler logger 设置完成: SoulHandler
  #593B UShareIPlay.log 12-15 23:52:18 | __init__:24 - AppHandler logger 设置完成: QQMusicHandler
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 06:02:28 | __init__:24 - AppHandler logger 设置完成: SoulHandler
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 06:02:28 | __init__:24 - AppHandler logger 设置完成: QQMusicHandler
-- 开始主监控循环 --
  #593B UShareIPlay.log 12-15 23:52:18 | start_monitoring:330 - 开始主监控循环...
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 06:02:28 | start_monitoring:330 - 开始主监控循环...
-- Entering console mode --
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:50:25 | start_monitoring:367 - Entering console mode. Press Ctrl+C to exit...
-- Stopping the monitoring --
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 23:50:25 | start_monitoring:370 - Stopping the monitoring...
-- Room verified --
  #593B UShareIPlay.log 12-15 23:53:07 | verify_current_room:1095 - Room verified at room_id_event: FM15321640
  #593A UShareIPlay_2026-12-15_23-50-25.log 12-15 06:02:28 | verify_current_room:1095 - Room verified at startup: FM18633292
```

**当前构建 Traceback 记录（6 条，异常类型逐条核对）**：

| # | 时间 | 归属 | 记录 | 异常 |
|---:|---|---|---|---|
| 1 | 12-15 23:26:48 | #593A | `[E]check_seats_on_entry:1129 - Error checking seats: Traceback` | `selenium.common.exceptions.StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`（Joyer 进房触发座位检查；命令继续 `2/2 commands processed`、自动续订成功、23:29:00 找到 seat 9 自愈；同秒 `drawer_session admin:Joyer` W） |
| 2 | 12-15 23:52:51 | #593B | `[E]_perform_swipe:286 - Error performing swipe: Traceback` | `InvalidElementStateException: Unable to perform W3C actions...`（操作员 23:52:48 `!stop` 暂停期间建新房滚动座位面板） |
| 3 | 12-15 23:52:51 | #593B | `[E]_perform_swipe:286` | 同上（1 秒内 ×3 的第 2 条） |
| 4 | 12-15 23:52:52 | #593B | `[E]_perform_swipe:286` | 同上（第 3 条；同秒 `wait_for_element_clickable ... skipped for 'confirm_seat': runtime paused by !stop` W、`confirm_seat:704 Failed to find confirm button` E、`_after_party_created:1246 Failed to seat owner` W） |
| 5 | 12-16 00:07:32 | #593B | `[E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback` | `StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`（操作员 00:07:28 `!stop` 暂停恰逢座位面板展开重扫；`snapshot_desks:166 座位桌位节点已被界面重绘顶掉，就地重找后重读`；同秒 `_toggle 收起` W） |
| 6 | 12-16 00:12:31 | #593B | `[E]click_element_at:148 - Error clicking element: Traceback` | `StaleElementReferenceException: The element 'By.id: cn.soulapp.android:id/webview_soul' does not exist in DOM anymore`（notice 更新流程；00:12:33 重试成功、00:12:35 `成功设置notice: sorry, hello, excuse me`） |

- 另有 00:13:06 `[W]get_element_text:290 - Error getting element text: ... StaleElementReferenceException ... '每日0点清零' ...`（W 级，记录文本不含 `Traceback` 字面，含 `Stacktrace:`，故不计入 TB=6）；00:16:25 `[E]avatar_card:662 - Seat 6: tapping the avatar did not open a seat card within 4.0s`（无 Traceback 的 E）。

### 2.2.2 事件上下文与新增观察

- **00:04:22–00:05:16（用户进房 + 命令/弹窗交互）**：`00:04:22 User entered: Outlier`、`User entered: Chainer` → `check_seats_on_entry`（两人均命中 seat 9 预约并自动续订）；00:04:34 `No occupant for seat 9` W（Outlier 检查时座位瞬态）→ 00:04:46 `Found seat 9 with label 9` 自愈；00:04:47 `Entered message (attempt 1): Welcome Chainer!` → 00:05:03 `input_box_entry ... not found within 10 seconds` W + `send_message:161 cannot find input box entry, might be in loading` E + `_dismiss_card:572 Seat 9: seat card was already dismissed before close, skipping press_back` W；00:05:04/00:05:05 `command:admin`（Outlier/Chainer）在线用户抽屉打不开 W ×2；00:05:05 `recommend` 命令（`派对推荐已设置为: 关闭`）；00:05:07 / 00:05:14 `react_to_page` W ×2；00:05:10 `drawer_session state:scrape_online_users` W；00:05:16 `Processed risk element: collapse_seats`。均为用户进房/命令/弹窗事件驱动。
- **00:05:18–00:05:29（chat_backfill 锁内热力贡献事件）**：`00:05:18 [ui_lock] acquired: chat_backfill`、`_scan_missed_history:610 - last_chat=兴趣主题已更换为「舒缓治愈心灵的音乐」`；00:05:27–29 关闭聊天窗；00:05:29 `Own message skipped ... souler[Joyer]说：Welcome Chainer!` 后紧接 **`dispatch_intake:403 - Heat contribution received from user 'IFF': +4995 heat`** → `handle_gift_receive:482 - User 'IFF' status after gift/heat processing: level=L5, cumulative_heat=4995` → `handle_gift_receive:489 - Enqueued thank-you message '@IFF 谢谢' to MessageQueue` → 00:05:29 `[ui_lock] released: chat_backfill`。00:05:33 IFF 进房（`User entered: IFF`）→ 座位检查无预约 → 自动邀请失败 `未在邀请列表中找到 IFF`（00:06:13）→ 00:07:04 `User left: IFF`；00:05:36 `Entered message (attempt 1): @IFF 谢谢`。
- **00:07:20–00:11:32（座位命令 + 操作员 `!stop` 暂停）**：00:07:20–22 `command:seat`（`Found user '𝐎𝐫𝐞𝐨.！🍪' at desk 5, right side`；`Failed to apply for seat, because User Macaron has no empty adjacent seat`）；00:07:23 `_request_full_scan` → `seat_expansion`；**00:07:28 操作员控制台 `!stop`（paused True）** 恰落在座位面板重扫中 → 00:07:31 `snapshot_desks:166` 节点重绘 → 00:07:32 `expand_rescan_and_collapse` Traceback + `_toggle 收起` W → `Stopping event processing: runtime is paused by !stop`；00:08:32 恢复、00:08:48 再暂停、00:11:32 恢复。
- **00:12:20–00:15:07（专注重扫 + notice 更新 + `/pack` 命令 + 派对福袋）**：00:12:20 `expand_rescan_and_collapse:761 [FocusSeatObservation] 专注麦位状态变更 (触发源: 专注人数背离展开重扫, 专注人数: 5)`；00:12:21–35 notice 更新 → 00:12:31 `click_element_at` Traceback（webview_soul stale）→ 重试成功；00:12:37 操作员 `/pack redeem` → 00:13:01–07 `Redeemed 2 luck packs, remaining heat 0`；00:12:56 `sweep:518` W（`chat_backfill` 锁内，随后正常关闭）；00:13:06 `get_element_text` W（stale xpath `每日0点清零`）；00:13:15 `/pack open` → 00:13:21 `已开启 1 级福袋`；00:13:31 `检测到派对福袋，启动 10.0 秒安全防封倒计时...` → 00:14:25 `lucky_bag_entry ... not found within 2 seconds` W → `_claim_lucky_bag:134 倒计时结束后福袋按钮已不可点击或消失，放弃领取`；00:15:07 `派对福袋已从界面完全消失，重置状态`。
- **00:16:25–00:16:31（座位名片探测）**：`avatar_card:662 Seat 6: tapping the avatar did not open a seat card within 4.0s` E；00:16:27 `_toggle 收起` W（与 00:07:32 构成 n=2，间隔 535s）；00:16:31 `react_to_page` W；同批 00:05:07/00:05:14/00:08:45 亦为 `react_to_page`（#593B 共 5 次）。
- **00:51:18–00:51:25（chat_backfill 锁内聊天窗关闭兜底）**：`00:51:18 [ui_lock] acquired: chat_backfill`；00:51:24 `wait_for_element_disappear` + `ensure_chat_window_closed` W 对 → `press_back` → 00:51:25 `Chat window closed successfully via press_back (attempt 1)` → 释放锁。为聊天窗关闭 W 对第 13 次（上次 12-15 17:00:34，间隔 7h50m50s）；无 Traceback。
- **00:51:25 → 05:07:18**：无任何 W/E/TB 记录（hourly 01–05 的 W/E/TB 全为 0）；仅有 Timer playlist（00:00–05:00 每小时成功）、用户点歌（23:55:51 Joyer playlist）、`send_playing_message` 与进出房等常规记录。
- **C=83**：主要为 `update_online_users` 进出房与 `_console_input`/`toggle_paused`（#593B 控制台输入 8 条：`!stop` ×6、`/pack redeem`、`/pack open`；#593A `toggle_paused` ×4 + `/end` 23:50:17 入队）。
- **整点 Timer/关键词（#593）**：Timer playlist 07:00–13:00 全部成功（07:00:41、08:00:39、09:00:55、10:00:41、11:00:44、12:00:55、13:00:50，requester=Timer）；14:00:23 `Playback started: mode=radio, song=明明很爱你, requester=Timer`；#593B 00:00:41、01:00:58、02:00:44、03:01:04、04:00:44、05:00:41 playlist Timer 成功；#591 06:00:38 Timer 成功。全程无失败、无重试、无歌单保护拒绝。
- **`chat_backfill` 与 #592 路径**：#593 共 104 对 acquire/release（#593A 89 对、#593B 15 对；#591 1 对；合计 210 行），`_scan_missed_history` 105（含 #591 1）；锁内 W/E 计数（`check2` 原始输出）：#593A 26 条 = 12 对聊天窗关闭 W（24 条）+ 2 条 `sweep:518` W（22:39:38、23:35:16），`TB_IN_LOCK=0`；#593B 3 条 = 1 对聊天窗关闭 W（00:51:24 两条）+ 1 条 `sweep:518` W（00:12:56），`TB_IN_LOCK=0`。104 次扫描的 `last_chat=…` 均正常解析；无重复 dispatch/异常证据；#593B 的 00:05:29 热力贡献样本也在该锁内被单次处理（见 §3.1/§3.2）。
- **16:54:07 房主礼物事件（#593A，仍在本轮窗口）**：`dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` → `handle_gift_receive:482 - User '不约儿童~𝓨o🐏🐏' status after gift/heat processing: level=L22, cumulative_heat=5580108` → `handle_gift_receive:489 - Enqueued thank-you message '@𝐎𝐫𝐞𝐨.！🍪 谢谢' to MessageQueue`；`Heat contribution received` 未出现（heat_value=0 的 `record_owner_gift` 分支），`GIFT_RECEIVE`=0；仅 1 次 dispatch、1 条感谢消息。与 run40/run41 同一事件。
- **00:05:29 热力贡献礼物事件（#593B，本轮新命中）**：见上；`Heat contribution received` 全窗口唯一 1 次、`handle_gift_receive` 处理 1 次、感谢消息 1 条（00:05:36 发送）。chat.log 同秒 `[C] 恭喜IFF在此房间贡献出4995热力值` + `[I] souler[IFF]送给Outlier` 各 1 条（`grep` 确认无重复）；00:06:59 另有 `souler[IFF]送给𝐎𝐫𝐞𝐨.！🍪`（常规礼物行，非热力贡献 dispatch）。**这是巡检历史上首次命中生产 `Heat contribution received` 样本**。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #593 是否存在周期性 WARNING | **否【已证实】** | #593 全段 W=84 / E=11 / TB=6；W/E 为事件驱动瞬态与人工操作触发；同签名最多 13 次（聊天窗关闭成对 W，与 run40/run41 同批 + 12-16 00:51:24 一次），相邻间隔 161s～28250s（7h50m50s）不固定；`react_to_page` 8 次中 4 次集中在 00:05–00:16 用户/操作员交互簇；`verify_focus_consistency` 3 次间隔 48s/511s；`_perform_swipe` 3 次为 23:52:51–52 的 1 秒内突发（0s/1s）；`sweep` 3 次间隔 3338s/2260s；无整点重复。 |
| 全窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | #591（05:09:42→06:02:04）W/E/TB=0；全部 W/E 均在 #593，已逐签名给出间隔序列（§2.2），无固定间隔、无整点重复。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | #593 07:00–13:00 均成功启动播放；14:00 为预设定时 `/radio` 正常执行；#593B 00:00–05:00、#591 06:00 Timer playlist 均成功；全构建 `rejected by song protection`=0、`retrying (`=0。 |
| 聊天窗关闭兜底 W 对趋势（run40/run41 观察项） | **新增 1 次（13 次），仍非周期【已证实】** | #593A 12 次（08:26:18、09:32:34、14:09:19、14:39:50、15:37:27、15:40:08、15:50:08、16:24:44、16:27:28、16:42:16、16:52:59、17:00:34）+ #593B 1 次（12-16 00:51:24，在 `chat_backfill` 锁内，press_back 成功）；相邻间隔 3976s、16605s、1831s、3457s、161s、600s、2076s、164s、888s、643s、455s、28250s，不固定；由 `delta.missed` 补漏扫描/用户消息事件触发（非定时/轮询）。观察项维持。 |
| 新会话簇 `verify_focus_consistency` W×3 | **非周期【已证实】** | 23:27:42、23:28:30（+48s）、23:37:01（+511s）；由座位变化/专注人数背离触发；源码 `ledger.py:582-619` 在重扫指纹一致时主动停止重扫并等待新信息；事件驱动、观察。 |
| 新签名/成簇 Traceback ×5（#593B） | **非周期【已证实】** | 23:52:51/51/52 `_perform_swipe` ×3（操作员 `!stop` 暂停 + 建新房，0s/1s 突发）；00:07:32 `expand_rescan_and_collapse`（操作员 `!stop` 暂停恰逢座位面板重扫，单次）；00:12:31 `click_element_at`（notice 更新 stale，单次、重试成功）。 |
| P4 / AC-PROD 状态 | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retrying (`=0；无假 W 只能作旁证，拒绝分支未触发。 |

### 2.4 停机时间线与 24h 可用性

窗口 `12-15 05:07:18 → 12-16 05:07:18`（86400s）内的服务中断：

| # | 起（最后记录/stop） | 止（logger 设置完成/首记录） | 窗内时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-15 06:02:04 | 06:02:28 | **24s** | #591→#593A 构建切换/部署（run37 修复 `e701779` 部署） | `UShareIPlay_2026-12-15_06-02-04.log` 末条 06:02:04 `[I]ensure_chat_window_closed:57`（进程被部署 kill 直接终止，无 `Application stopped`）；`UShareIPlay_2026-12-15_23-50-25.log` 首条 `06:02:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler` |
| 2 | 12-15 23:50:25 | 23:52:18 | **113s** | **人工控制台停止/手动重启**（`/end` 结束派对 → 控制台 Ctrl+C → 23:52:05 手动 `bash ./run.sh`） | 23:50:17 `console message added to queue: /end`；23:50:25 `Entering console mode` / `Stopping the monitoring...` / `stop:407 Application stopped`；`ps` 新 `bash ./run.sh` 起始 `Tue Dec 15 23:52:05 2026`；23:52:18 `logger 设置完成`×2 + `开始主监控循环`；23:53:07 `Room verified at room_id_event: FM15321640` |

- 分类合计（窗内）：**P2 = 0s**（`_init_driver`=0、`Service unavailable`=0、Appium PID 未变）；**构建切换/部署 = 24s**；**人工控制台停止/重启 = 113s**。
- **全部服务中断 = 24 + 113 = 137s ≈ 2m17s（占 24h 0.1586%）→ 可用性 ≈ 99.84%**（窗内在线上 86,400−137 = 86,263s ≈ 23h57m43s）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`，按窗内重叠截断）：**0 段 0s → 可用性 100.00%**（窗口内两段中断均 <300s）。若要求两个标记都落在窗口内：同样 **0s → 100.00%**。
- **`!stop` 暂停（进程存活，不计停机）**：窗口内共 **722s**，全在 #593：
  - #593A：`23:41:02–23:41:20`（18s）、`23:42:06–23:49:46`（460s），合计 478s；
  - #593B：`23:52:48–23:53:04`（16s，导致 `confirm_seat` 失败）、`00:07:28–00:08:32`（64s）、`00:08:48–00:11:32`（164s），合计 244s。
- 多于 300s 的非停机静默间隔：共 **29 处**（`GAP_COUNT=29`），最大 1357s（`12-15 12:25:08→12:47:45`，`All avatars offline` → `Focus count updated: 4 -> 3`），其次 835s（02:32:08→02:46:03）、803s（02:46:39→03:00:02）、678s（12:48:43→13:00:01）、594s（05:27:51→05:37:45）；`23:42:06→23:49:46` 460s 为 `!stop` 暂停。全部为业务空闲/暂停，无 `Application stopped`、不计停机。
- 对比 run41（窗口 `12-15 00:04:30→12-16 00:04:30`，≈99.80%）：窗口前移 5h 后，`03:56` 部署 35s 滚出、`06:02` 部署 24s 保留、`23:50` 人工停止/重启 113s 保留，合计 137s → **99.84%**。当前构建 #593 自 06:02:28 至 23:50:25 连续约 17h48m；23:52:18 重启后至 05:07:18 连续约 5h15m 无 `Application stopped`。
- 备注：窗口起点 `05:07:18` 处于 #591 段内（12-15 03:57:14 起）；#593B 在窗口终点后继续运行（复检 05:17:35 仍健康）。

### 2.5 复检窗口外观察（`12-16 05:07:18 → 05:17:53`，不计入 24h 统计）

- 窗口终点 05:07:18 之后至复检（05:17:35 / 05:17:53）主日志新增 **3 条 I 级记录**，W/E/TB = **0**：

```text
=== AFTER_WINDOW_RECORDS (ts > 12-16 05:07:18) ===
OUT n=3 D=0 I=3 W=0 E=0 C=0 TB=0 first=12-16 05:08:25 last=12-16 05:17:12
OUT_DETAIL_LINES:
12-16 05:08:25 [I] send_playing_message:123 - Hidden "想和你漫步在午后 - 夏小调 • 没有你的夏天 2020-08-13"
12-16 05:12:12 [I] send_playing_message:123 - Hidden "Walker - Awake (《行者》 - 醒来) - Simeon Walker • Preface 2016-07-07"
12-16 05:17:12 [I] send_playing_message:123 - Hidden "雨 - P' • 雨 2020-03-20"
```

- **本轮窗外新增 W/E/TB：无（0 条）**；无 `Application stopped`、无新时事件；仅心跳类 `send_playing_message` I 级记录。不改变本轮窗口统计/周期性判定；下一轮关注点为空（仅保持心跳观察）。

---

## 3. 当前构建 #593 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | #593A 自 06:02:28 连续运行至 23:50:25（~17h48m，期间无重启）；#593B 自 23:52:18 连续运行至 05:07:18（复检 05:17:35 仍健康）；当前进程无 `Application stopped`；`logger 设置完成`=4、`开始主监控循环`=2 均对应两次预期启动；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **P4 / AC-PROD** | 全窗口 `rejected by song protection`=0、`retrying (`=0；#593 整点 07:00–13:00 Timer playlist 全部成功（14:00 为预设定时 `/radio`；#593B 00:00–05:00 Timer playlist 正常；#591 06:00 Timer 正常）；`retry in`=0、`Service unavailable`=0 | 无假 W；拒绝分支未触发 → **仍未验证** |
| **#592/#593 回归** | 见 §3.1：HEAD `e7017793` 部署；#593 `chat_backfill`=104 对、`_scan_missed_history`=104，锁内 29 条 W/E（13 对聊天窗关闭 W 对 + 3 条 sweep W）且锁内 Traceback=0；**首次命中生产热力贡献样本** 00:05:29 IFF +4995 heat（单次接收/处理/感谢、与 chat 4995 一致）；16:54:07 房主礼物单次处理 | 无回退证据；命中 1 次生产热力贡献样本（单次、数值一致）；脚本化 AC-E2E 仍未做 |
| **#589 回归** | 见 §3.2：全窗口 `Heat contribution received`=1（#593B 00:05:29 IFF +4995 heat，单次）、`GIFT_RECEIVE`=0；16:54:07 为 heat_value=0 的房主礼物，单次；00:05:29 同批 backfill 未出现重复 dispatch | 无回退证据；首次命中真实热力贡献事件（单样本、单次派发/处理/感谢） |
| **#587 回归 / 命令确认顺序** | 见 §3.3：#593 五次 `正在添加…` 均先于 `Clicked next button` 13–23s（#593A）；#593B 无新 `:next` 样本（正在添加=0、Clicked next=0） | 未回退（当前构建 5 次真机样本正序通过，与 run40/run41 同批） |
| 错误面 | #593 W=84 / E=11 / TB=6；全为事件驱动或人工操作触发（08:39/08:52/12:02/15:36/16:24/17:26 既有事件；20:19–23:37 座位/座位解释/专注人数/抽屉/stale 事件；23:26:48 单次 `check_seats_on_entry` stale Traceback；23:52:51–52 操作员 `!stop` 暂停期间 3 次 `_perform_swipe` Traceback 与 `confirm_seat`/房主落座失败；00:04–00:16 用户进房/命令/`!stop` 暂停/`/pack` 福袋簇的 `expand_rescan_and_collapse` Traceback、`click_element_at` Traceback、`get_element_text` stale、`lucky_bag_entry`、`avatar_card` E；00:51:24 聊天窗关闭 W 对）；无周期性签名（§2.3） | 通过（观察） |
| P3 在线人数不一致 | `Online users count mismatch` #593=10（#593A 4 + #593B 6），check2 级别检查 `{'D': 10}` 全 D 级 `Retrying once...`；窗口内仅当前构建有 | 保持观察（#593 逐条核级别为 D） |
| run24 `room_name_in_dialog` | 窗口内 27 条（#591 1 + #593A 16 + #593B 10）全部 D 级 | 通过（保持 D 级） |
| `play_mode_key` | #593 2 条 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`（07:00:26、23:55:36），无 drift 告警 | 通过 |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 房间校验/重建 | #593A `Room verified at startup`=1（06:02:28 FM18633292），无 mismatch；#593B `try_enter_existing_party 派对关闭了` → `create_party_flow` 成功 → `verify_current_room` 23:53:07 FM15321640 | 事件驱动、成功重建（观察） |
| 座位瞬态 | #593 `No occupant for seat N` 8 次 + 08:52:28 E `already in seat 10` 1 次；23:26–23:29 Joyer 进房事件伴随 `check_seats_on_entry` Traceback、`apply_probe_result` W×2、`verify_focus_consistency` W×3、随后 23:29:00 找到 seat 9 自愈；00:04:34 `No occupant for seat 9` 后 00:04:46 找到 seat 9 自愈；00:05:03 `_dismiss_card`/`input_box_entry` W + `send_message` E 后消息流程恢复 | 事件驱动、观察项 |
| Traceback 总结 | 6 条记录：23:26:48 `check_seats_on_entry` StaleElementReferenceException `userRoot`（A）；23:52:51–52 `_perform_swipe` InvalidElementStateException ×3（B，`!stop` 暂停+建新房）；00:07:32 `expand_rescan_and_collapse` StaleElementReferenceException `userRoot`（B，`!stop` 暂停恰逢座位重扫）；00:12:31 `click_element_at` StaleElementReferenceException `webview_soul`（B，notice 更新，重试成功） | 事件驱动、已自愈/已越过（观察） |
| 新增观察：`00:05:29` 热力贡献样本 | `Heat contribution received from user 'IFF': +4995 heat`；单次 dispatch、单次 `handle_gift_receive`、感谢消息 1 条（00:05:36 发送）；chat.log 同秒 1 条 `恭喜IFF在此房间贡献出4995热力值` + 1 条 `souler[IFF]送给Outlier`；发生在 `chat_backfill` 锁内 | 首次生产热力贡献样本，单次正常（详见 §3.1/§3.2） |
| 新增观察：`00:07:32` / `00:12:31` Traceback 与 `!stop`/`/pack` 簇 | 00:07:28 `!stop` 暂停恰逢座位面板展开重扫 → 00:07:32 `expand_rescan_and_collapse` stale `userRoot` + `_toggle 收起` W；00:12:31 notice 更新 `webview_soul` stale → 重试成功；00:12:37 `/pack redeem`（兑换 2 福袋、剩余热力 0）、00:13:15 `/pack open`（开启 1 级福袋）、00:13:31 派对福袋 10s 倒计时 → 00:14:25 `lucky_bag_entry` 未找到 → 放弃领取；00:16:25 `avatar_card` Seat 6 未弹出座卡 E | 操作员/用户交互事件驱动、单次；观察/风险（`!stop` 暂停会打断座位重扫且不重试） |
| 新增观察：`00:51:24` 聊天窗关闭 W 对 | 在 `chat_backfill` 锁内（00:51:18 acquire → 00:51:25 release），`press_back` 成功（attempt 1）；第 13 次（前 12 次与 run40 同批），间隔 7h50m50s 不规则 | 事件驱动、观察 |
| 新增观察：`16:54:07` 房主礼物事件 | 同 run40/run41：`Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 单次；`handle_gift_receive` 处理一次（level=L22, cumulative_heat=5580108）、感谢消息 1 条；无重复 dispatch | 单次正常（非热力贡献事件） |

### 3.1 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **代码/部署状态【已证实】**：
  - 远端 `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`，`git log -1 --oneline` = `e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`；分支 `main`；run37 部署报告（`docs/patrol/run37-deploy-report.md`）记录 `e7017793` 于 06:02:14 部署启动。
  - 本窗口内 #593 两段进程均为同一 HEAD；#593B 是 23:52:05 手动 `run.sh` 重启（非新版本部署，HEAD 未变）。
- **当前构建生产路径观测【已证实】**：
  - #593 `chat_backfill` 共 208 行 = **104 对** acquire/release（#593A 89 对、#593B 15 对；#591 另有 1 对 2 行；两文件 acquire=release 计数平衡）；`_scan_missed_history:610` = 105 条（#591 1 + #593A 89 + #593B 15）。104 次扫描的 `last_chat=…` 均正常解析，覆盖普通聊天/进房/指令/系统公告/礼物聊天行。
  - 锁内 W/E（`check2` 实测）：#593A 26 条 = 12 对聊天窗关闭 W（24 条）+ 2 条 `sweep:518` W（22:39:38、23:35:16）；#593B 3 条 = 1 对聊天窗关闭 W（00:51:24 两条）+ 1 条 `sweep:518` W（00:12:56）；**#593A/#593B 锁内 Traceback 均 = 0**。全部 11 条 E 均不在此路径；`Own message skipped` #593=97（#593A 76 + #593B 21；正常抑制）。
  - 窗口内 `chat_backfill` 无 `_scan_missed_history`/render/gesture 级 Traceback；#592 修复路径运行正常。
- **生产热力贡献样本（本轮首次命中，严格核对）**：
  - `12-16 00:05:29`（#593B，`chat_backfill` 锁内 00:05:18 acquire → 00:05:29 release）：`dispatch_intake:403 - Heat contribution received from user 'IFF': +4995 heat` → `handle_gift_receive:482 - User 'IFF' status after gift/heat processing: level=L5, cumulative_heat=4995` → `handle_gift_receive:489 - Enqueued thank-you message '@IFF 谢谢' to MessageQueue`；00:05:36 `Entered message (attempt 1): @IFF 谢谢`。
  - chat.log 同秒仅 1 条 `[C] 恭喜IFF在此房间贡献出4995热力值` + 1 条 `[I] souler[IFF]送给Outlier`（`grep` 确认无重复）；`Heat contribution received` 全窗口仅此 1 次；数值 `+4995` 与 chat `4995热力值` 完全一致；无重复 dispatch/重复感谢。
  - 结论：这一生产样本未见 #592 的「尾部重复文本误删 → 热力少记」现象（数值一致）也未见 #589 方向重复计数（单次）；但单样本且日志无法证明当时 DOM 是否真的出现尾部重叠，脚本化 AC-E2E 仍未做。
- **另 16:54:07 房主礼物（严格区分）**：`dispatch_intake:407 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')` 走 heat_value=0 的房主礼物分支（`record_owner_gift`），`Heat contribution received`=0、`GIFT_RECEIVE`=0；chat 对应 `[C] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer` 仅 1 条；`handle_gift_receive` 处理一次、感谢消息只入队 1 条。
- **结论：104 次补漏扫描路径观测无异常/Traceback，未见 #592 修复回退；首次命中生产热力贡献样本且单次/数值一致；#592 原 AC-E2E 场景（尾部重叠物理行条件）仍需脚本化补验。**

### 3.2 #589 复核（首次命中真实热力贡献样本，单样本）

- 窗口内全部 `Heat contribution received` = **1**（#593B 00:05:29 IFF +4995 heat）；`GIFT_RECEIVE`=0；`handle_gift_receive`=4 行（= 2 个事件各 2 行：16:54:07 房主礼物、00:05:29 IFF 热力贡献）；`cumulative_heat`=2（同一两事件各 1 行）；`+N heat` 行 1（+4995）。
- 当前构建 #593 的 00:05:29 事件（同上）：同批 backfill 只派发 1 次、处理 1 次、感谢 1 条；chat.log 同秒 `恭喜IFF...4995` 与 `送给Outlier` 各 1 条，无重复 `Heat contribution received`/重复感谢。
- 16:54:07 为 heat_value=0 的房主礼物（`Gift received from user`，单次），不能作为 #589 热力贡献去重样本，但同样单次处理。
- **结论：未见 #589 回退；本轮首次命中真实热力贡献礼物事件（1 次），表现为单次派发/处理/感谢；因仅 1 样本，建议保留观察并等待更多样本/脚本化 AC-E2E。**

### 3.3 #587 复核（未回退，当前构建 5 次样本正序）

#593 当前构建 5 次 `:next` 受理确认均先于 `Clicked next button`【已证实】（与 run40/run41 同一批，窗口后移未产生新样本）：

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---|
| 12-15 09:40:28 `The Lemonade Song @蛋蛋` | 09:40:47 | 19s |
| 12-15 09:49:23 `KT Tunstall Suddenly I See @Tate` | 09:49:40 | 17s |
| 12-15 10:45:00 `Down In Flames AJ Mitchell @Tate` | 10:45:13 | 13s |
| 12-15 11:16:25 `A Way Lotte Kestner @Tate` | 11:16:40 | 15s |
| 12-15 16:03:00 `花洒 @蛋蛋` | 16:03:23 | 23s |

- 当前构建 `Clicked next button` 总计 5 次（#593A 5、#593B 0）、`正在添加` 受理消息 11 条（5 条 `Entered message (attempt 1)` + 5 条 `Own message skipped` + 1 条 10:01:03 重复扫描到自身 09:49 消息的正常抑制）；五次均单次点击、无同批重复执行；#593B 的 `正在添加`=0、`Clicked next button`=0。
- **结论：#587 未回退，当前构建 5 次真机样本全部正序通过。**

### 3.4 P4 / AC-PROD 复核

- 全窗口 `rejected by song protection`=0、`retrying (`=0、`retry in`=0、`Service unavailable`=0。
- Timer 播放全部成功：`#591` 06:00:38 playlist Timer；`#593A` 07:00:41、08:00:39、09:00:55、10:00:41、11:00:44、12:00:55、13:00:50 playlist Timer，14:00:23 radio Timer；`#593B` 00:00:41、01:00:58、02:00:44、03:01:04、04:00:44、05:00:41 playlist Timer。
- **结论：拒绝分支未触发，P4 / AC-PROD 仍未验证；无回退证据（无假 W 只能作旁证）。**

---

## 4. issue 巡检结果（只读）

### 4.1 过程与账号

- 复核时间：**2026-12-16 05:06 CST**（本地 `date` 输出，脚本开始阶段）。
- `gh auth status`：active account = `forchain`（另一账号 `OutlierChainer` 为非活跃）；`gh api user --jq .login` → `forchain`；`git remote get-url origin` → `https://github.com/forchain/UShareIPlay` → **账号与 `origin` 用户名一致，本轮未切换账号**。
- 执行命令（原文）：

```text
gh auth status
gh api user --jq .login
git remote get-url origin
gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,assignees,createdAt
gh issue list --repo forchain/UShareIPlay --state open --json number,title,assignees,labels
```

### 4.2 查询结果【已证实】

| 查询 | 结果 |
|---|---|
| `gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,assignees,createdAt` | **`[]`** |
| `gh issue list --repo forchain/UShareIPlay --state open --json number,title,assignees,labels` | **`[]`** |
| `gh api user --jq .login` | `forchain` |

### 4.3 结论

- **本轮没有 open + `ready-for-agent` + assignee=`forchain` 的 issue；仓库当前没有任何 open issue。**
- 本轮**未创建、未关闭、未修改任何 issue**，未切换 `gh` 账号。

---

## 5. 上一轮遗留观察项与当前构建新观察项

| 编号 | 项 | 本轮结论与证据 | 是否进入修复链 |
|---|---|---|---|
| **#592/#593** | 快照重叠物理行身份消歧（run37 修复） | **已部署（e7017793）；当前构建两段 104 次补漏扫描锁配对平衡、锁内 Traceback=0；首次命中生产热力贡献样本（00:05:29 IFF +4995 heat，单次、数值与 chat 一致）；脚本化 AC-E2E 仍未做 | 否（已修，回归观察） |
| **#589** | GIFT_RECEIVE 同批 backfill 重复 dispatch | **无回退证据；首次命中真实热力贡献事件**（00:05:29 +4995 heat；单次派发/处理/感谢；chat 同秒各 1 条）；单样本，建议继续观察 | 否（已修，回归观察） |
| AC-PROD / P4 | #585 非歌单拥有者 + Timer 整点 playlist 拒绝窗口 | **仍未验证**：窗口 `rejected by song protection`=0、`retrying (`=0；当前构建整点 07:00–13:00 Timer playlist 全部成功（14:00 定时 radio；00:00–05:00 Timer 正常；#591 06:00 正常） | 否（验证项） |
| P2 | Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 | **窗口内 0 段 P2**（12-14 22:06 P2 已滚出窗口）；`_init_driver`=0、`Service unavailable`=0；窗口内 Appium 无重启（PID 1871612/1871615 未变） | 否（本轮无 P2；N2 运维风险仍在） |
| #587 回归 | 受理确认先于 `play_next`（命令确认顺序） | **【已证实】未回退**：#593 5 次正序 13–23s（§3.3）；#593B 无新样本 | 否 |
| `:next` 同批重复执行 | run36 §5 `21:14:50/52` 同命令执行两次 | **当前构建未复现**：#593 5 次 `:next` 均单次执行、`Clicked next button`=5 与受理 5 次一致；根因仍未确认 | 否（观察/待 triage） |
| AC-E2E 真机 | #589/#592 真机热力贡献礼物会话验证 | **本轮生产首次命中 1 次热力贡献事件**（00:05:29 IFF +4995 heat，单次/数值一致），但不等于脚本化 AC-E2E；脚本化复测仍未做；建议下一轮关注是否继续出现 | 否（验证项） |
| N4 | Appium 失效重试只写 stdout、停机日志静默 | 窗口内 `Service unavailable`=0、`_init_driver`=0；`retry in`=0；P2 本窗无样本 | 否（观察） |
| O15 | P2 后密集重试 | 窗口内无 P2，`_init_driver`=0 | 否（观察） |
| O16 | Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal；沿用观察 | 否（观察） |
| O17 | `C-c` 卡 `threading._shutdown` | 23:50:25 的 Ctrl+C 经 `Entering console mode`→`Stopping the monitoring...`→`Application stopped` 正常退出，未出现卡死/挂起日志；窗口内无新卡死样本 | 否（观察） |
| N2 | 无守护（systemd/crontab） | 未复查；23:52:05 重启为人工操作；沿用运维风险 | 否（观察） |
| 新观察 A | #593A 08:39 热力兑换入口/福袋入口 not found | 用户触发；两签名各 1 次，事件驱动、无重复 | 否（观察） |
| 新观察 B | #593A/B 座位/抽屉/座卡/stale 瞬态 | `No occupant` #593=8、`close_button_1` 6、`_toggle 展开` 2、`_toggle 收起` 2、`react_to_page` 8、`drawer_session` scrape 2（+admin 3 条 n=1）、`soul_webview` stale 2、greet 4；均事件驱动、自愈；无固定间隔 | 否（观察） |
| 新观察 C | `verify_focus_consistency` W×3（#593A 23:27:42、23:28:30、23:37:01） | 专注人数 5 vs 已落座 4；重扫指纹一致后按设计停止重扫等待新信息；间隔 48s/511s 不规则；非周期 | 否（观察） |
| 新观察 D | #593A 23:26:48 `check_seats_on_entry` E Traceback（StaleElementReferenceException `userRoot`） | Joyer 进房触发座位检查时 `_desk_bounds` 读取 stale；同秒 `drawer_session` W；命令继续 `2/2 commands processed`、自动续订成功；23:29:00 找到 seat 9 自愈；单次 | 否（观察） |
| 新观察 E | #593A/B `sweep:518` W×3（22:39:38、23:35:16、00:12:56） | 均在 `chat_backfill` 锁内；`scroll_container_until_element` 达最大滑动次数未找到 `message_content`，随后聊天窗正常关闭；无 Traceback；间隔 3338s/2260s，事件驱动 | 否（观察） |
| 新观察 F | #593B 23:52:51–52 `_perform_swipe` E Traceback ×3、`confirm_seat` E、`_after_party_created` W | 23:50:25 人工停止、23:52:05 手动重启后建新房；操作员 23:52:48 `!stop` 暂停恰落在落座流程 → `confirm_seat` 被跳过/`Failed to seat owner`；3 次 swipe `InvalidElementStateException` 集中在 1 秒内；23:53:04 恢复；无周期性；单次事件 | 否（观察/风险：暂停会打断房主落座且不重试） |
| 新观察 G | #593B 23:53:17 `soul_webview` stale W、23:55:14 seat 10、23:56:33/41 close_button_1、23:57:53 drawer_session | 新房间 notice 更新/座位/礼物/抽屉事件；均自愈；无重复周期 | 否（观察） |
| 新观察 H | 23:50 `/end` + 23:50:25 人工控制台 Ctrl+C + 23:52:05 手动重启，新建房间 `FM15321640` | `end_party_ui` 结束旧派对；`KeyboardInterrupt` 进入 console 并停止（`Application stopped`）；新房间创建成功、notice 设置成功；非代码故障 | 否（人工操作记录） |
| **新观察 I（本轮新命中）** | **#593B 12-16 00:05:29 生产热力贡献样本：`Heat contribution received from user 'IFF': +4995 heat`** | 在 `chat_backfill` 锁内（00:05:18→00:05:29）单次派发、`handle_gift_receive` 处理一次（level=L5，cumulative_heat=4995）、感谢消息 1 条（00:05:36 发送）；chat.log 同秒 1 条 `恭喜IFF在此房间贡献出4995热力值` + 1 条 `souler[IFF]送给Outlier`；数值一致、无重复 | 否（正常样本；#589/#592 回归正向证据） |
| **新观察 J（本轮新增 W/E/TB 簇）** | **#593B 12-16 00:04:22–00:16:31 用户进房/命令/`!stop`/`/pack` 事件簇** | Outlier+Chainer 进房 → 00:04:34 `No occupant for seat 9`（自愈）、00:05:03 `input_box_entry` W + `send_message` E + `_dismiss_card` W、00:05:04/05 `admin` 抽屉 W×2、00:05:07/14 `react_to_page` W×2、00:05:10 `drawer` scrape W；IFF 进房 00:05:33 → 自动邀请失败（未在邀请列表中找到 IFF）；00:07:28 `!stop` 暂停恰逢座位展开重扫 → 00:07:32 `expand_rescan_and_collapse` stale `userRoot` Traceback + `_toggle 收起` W；00:11:32 恢复；00:12:20 专注人数背离重扫；00:12:21–35 notice 更新 → 00:12:31 `click_element_at` stale `webview_soul` Traceback → 重试成功；00:12:37 `/pack redeem`（兑换 2 福袋，剩余热力 0）、00:13:15 `/pack open`（已开启 1 级福袋）、00:13:31 派对福袋 10s 倒计时 → 00:14:25 `lucky_bag_entry` 未见 → 放弃领取；00:13:06 `get_element_text` stale W；00:16:25 `avatar_card` Seat 6 未弹出座卡 E；00:16:27 `_toggle 收起` W；00:16:31 `react_to_page` W | 否（操作员/用户交互事件驱动、单次/小簇、无周期性；观察/风险：`!stop` 暂停打断座位重扫会产生 Traceback 且 `_toggle 收起` 失败） |
| **新观察 K** | **#593B 00:51:24 聊天窗关闭 W 对（第 13 次）** | `chat_backfill` 锁内（00:51:18 acquire → 00:51:25 release）；00:51:24 `wait_for_element_disappear` + `ensure_chat_window_closed` W → `press_back` 成功（attempt 1）；距上次 17:00:34 为 7h50m50s，非周期 | 否（观察） |
| 新观察 L | `Online users count mismatch` #593=10 全 D；`room_name_in_dialog` 窗口内 27 全 D；`play_mode_key` #593=2 INFO 自愈 | 级别均为 D/I；check2 全量级别检查 `Online users count mismatch` D=10、`room_name_in_dialog` D=30 | 否（保持） |
| 旧观察 P3 / run24 / `play_mode_key` / #576 / #577 | 见上；`_read_playlist_items:87`=0、`confirm_seat:653`=0 | 保持观察 | 否（保持） |
| 杂散文件 | `logs/160` 仍存在（131 B，mtime 2026-12-15 02:25）；`logs/\[W\]` 存在（131 B，mtime 2026-12-14 10:19；文件名含字面反斜杠） | 未查看内容、未清理；run41 的 `ls '[W]'` 未命中是其查名未转义反斜杠所致（本轮 `find` 实测路径 `.../logs/\[W\]`） | 否（观察） |
| 旧聊天日志异常 | `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30:04）含 1233 行匹配 `12-15\|12-16` | 按 mtime 应属更早年份历史内容【推断】；已从 24h 统计排除；未修改/未清理 | 否（观察） |

---

## 6. 问题分级清单与「本轮不修」清单

### 6.1 问题分级

**P0/P1（本轮必修代码问题）**
- **无**。当前构建 #593 W=84 / E=11 / TB=6 全部为事件驱动或人工操作触发，无周期性 WARNING；无 open ready-for-agent issue；#587/#588/#589/#592/#593 修复无回退证据。

**P2（外部链路/外部设备，非业务代码）**
- **窗口内无 P2**。`_init_driver`=0、`Service unavailable`=0、Appium PID 未变（1871612/1871615，12-14 22:35:47 起）。N2 无守护（未复查）仍是运维风险；窗口内 1 次人工控制台停止/重启（113s）是非代码故障。

**P3（观察 / 建议修 / 待 triage）**
- **`verify_focus_consistency` W×3**（#593A 23:27:42、23:28:30、23:37:01）：专注人数 5 vs 已落座 4，重扫指纹一致后按设计停止重扫；事件驱动、非周期；观察。
- **`check_seats_on_entry` E Traceback ×1**（#593A 23:26:48，StaleElementReferenceException `userRoot`）：单次、命令完成、23:29:00 自愈；观察。
- **`_perform_swipe` E Traceback ×3 + `confirm_seat` E/`_after_party_created` W**（#593B 23:52:51–52）：操作员 `!stop` 暂停与建新房落座流程交叉导致房主落座失败；单次、房间随后正常；观察/风险（暂停后无重试）。
- **`expand_rescan_and_collapse` E Traceback ×1**（#593B 00:07:32，StaleElementReferenceException `userRoot`）：操作员 `!stop` 暂停恰逢座位面板展开重扫（`snapshot_desks:166` 节点被界面重绘顶掉）；同秒 `_toggle 收起` 失败；恢复后无复发；观察/风险（暂停期间操作打断座位重扫）。
- **`click_element_at` E Traceback ×1**（#593B 00:12:31，StaleElementReferenceException `webview_soul`）：notice 更新流程 stale，00:12:33 重试成功、00:12:35 notice 成功；观察。
- **`get_element_text` W stale ×1**（#593B 00:13:06，xpath `每日0点清零`）；**`lucky_bag_entry` W ×1**（00:14:25，派对福袋倒计时后按钮消失、放弃领取）；**`avatar_card` E ×1**（00:16:25，Seat 6 点击头像 4.0s 内未打开座卡）；均为单次交互事件；观察。
- **`sweep` W×3**（22:39:38、23:35:16、00:12:56，均在 `chat_backfill` 锁内，随后正常关闭，无 Traceback）；观察。
- **聊天窗关闭兜底 W 对 ×13**（08:26…00:51，较 run40 新增 1 次 @00:51:24）：间隔不固定、press_back 兜底成功；观察。
- **座位/抽屉/座卡/stale 瞬态**：`No occupant` 8、`close_button_1` 6、`_toggle 展开` 2、`_toggle 收起` 2、`react_to_page` 8、`drawer_session` scrape 2 + admin 3 条 n=1、`soul_webview` stale 2、greet 4、`_dismiss_card` 2、`input_box_entry` W + `send_message` E 2 对；均事件驱动、自愈；观察。
- **`:next` 同批重复执行观察**：当前构建 5 次均单次；根因未确认，待协调者 triage。
- **人工 `/end` + Ctrl+C + 手动重启**（23:50–23:52）：非代码故障；新房间 `FM15321640` 运行正常；计入可用性中断 113s。
- **生产热力贡献样本 00:05:29**：单次、数值一致、感谢 1 条；非问题（#589/#592 正向生产样本）；观察是否继续命中。
- **窗外观察（05:07:18→05:17:53）**：新增 3 条 I 级 `send_playing_message`，**无 W/E/TB**。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | 窗口内无 P2（`_init_driver`=0、`Service unavailable`=0）；`retry in`=0 | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / 退出 | 23:50:25 Ctrl+C 经 console 流程正常退出（无 `threading._shutdown` 卡死日志） | 观察 |
| O15 P2 失败后密集重试 | 窗口内无 P2，`_init_driver`=0 | 观察 |
| N2 无守护 | 未复查；23:52:05 重启为人工操作 | 观察（运维风险） |
| P3 在线人数不一致 | #593 10 条全 D；窗口仅 #593 有 | 保持观察 |
| run24 `room_name_in_dialog` | 窗口内 27 条全 D 级，无 W | 保持 |
| `play_mode_key` | 仅 INFO 自愈 `unknown -> random`（2 条：07:00:26、23:55:36） | 保持 |
| #576 / #577 | 0 次（`_read_playlist_items:87`=0、`confirm_seat:653`=0） | 保持 |

**已修复保持**
- **#592（PR #593 / e7017793）**：已部署；当前构建两段补漏路径 104 对运行、锁配对平衡、锁内 Traceback=0；首次命中生产热力贡献样本且数值一致；未见回退。脚本化 AC-E2E（尾部重叠条件）仍未做。
- **#591 / #589**：修复保持部署；首次命中真实热力贡献事件（00:05:29 IFF +4995 heat，单次派发/处理/感谢），未见回退；单样本，继续观察。
- **#587**：#593 5 次实测正序通过（13–23s），未回退。
- **#585 / #584（P4 歌单保护）**：窗口内 `rejected by song protection`=0、`retrying (`=0；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 6.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 2 段短时服务中断（06:02 部署 24s、23:50 人工停止/重启 113s） | **不修代码** | 第一段为已知构建切换部署（run37 部署 `e7017793`）；第二段为操作员 `/end` + Ctrl+C + 手动重启（`runtime_loop.py` KeyboardInterrupt 分支）；非业务缺陷 |
| 23:52 `!stop` 暂停导致房主落座失败（`confirm_seat` E）与 3 次 `_perform_swipe` Traceback | **不修（观察/风险）** | 操作员误在落座期间暂停；事件驱动、单次；房间随后验证/notice 成功；若后续反复出现再考虑暂停后重试落座 |
| 00:07:32 `expand_rescan_and_collapse` Traceback + `_toggle 收起` W（`!stop` 暂停恰逢座位重扫） | **不修（观察/风险）** | 操作员 `!stop` 暂停造成界面重绘时重扫中断；单次，恢复后无复发；风险与上条同类（暂停打断 UI 操作） |
| 00:12:31 `click_element_at` Traceback | **不修（观察）** | notice 更新中 stale 元素；同流程 00:12:33 重试成功、00:12:35 notice 成功；自愈 |
| 00:13:06 `get_element_text` W stale、00:14:25 `lucky_bag_entry` W、00:16:25 `avatar_card` E | **不修（观察）** | 均为 `/pack` 福袋/座卡探测等单次交互事件；无重复、无周期 |
| #593A 23:26:48 `check_seats_on_entry` Traceback | **不修（观察）** | 单次 StaleElementReferenceException；命令处理完成、自动续订成功、23:29:00 找到座位；已自愈 |
| `verify_focus_consistency` W×3 | **不修（观察）** | 源码已有防重复展开保护（指纹一致停止重扫）；事件驱动、48s/511s 不规则；非周期 |
| `sweep` W×3、聊天窗兜底 W 对 ×13、座位/greet/close_button/stale 瞬态 | **不修（观察）** | 事件驱动、自愈、无固定周期；聊天窗 W 对较 run40 仅新增 1 次 |
| 00:05:29 生产热力贡献样本 | **不修（正常样本）** | 单次派发/处理/感谢，heat 数值一致；是 #589/#592 的正向生产观察 |
| 16:54:07 房主礼物单次事件 | **不修（观察）** | 单次派发、单次处理、感谢消息一条；无重复或异常 |
| `:next` 同批执行两次 | **本轮不修（观察/待 triage）** | 当前构建未复现（5 次均单次）；根因未确认 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #592/#589 脚本化 AC-E2E、P4/AC-PROD | **不修（验证项）** | 需求真实热力贡献样本/拒绝窗口；本轮命中 1 次生产热力贡献样本，P4 仍 0 命中 |
| `chat_2026-07-09_17-30-04.log`、`logs/160`、`logs/\[W\]` | **不动（观察）** | 历史文件/未查看内容；按边界不清理 |
| 窗外 05:07:18–05:17:53 新增 3 条 I 级记录 | **不修（无需关注）** | W/E/TB=0，仅心跳类 `send_playing_message` |

---

## 7. 修复链判定

### 7.1 判定：**不建议进入修复链（本轮无必修项）**

理由：
1. **无 open 且 `ready-for-agent` 的 issue**：`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 返回 `[]`，全部 open issue 亦 `[]`；仓库无待修 issue。
2. **无周期性 WARNING**：当前构建 #593 的 84 W / 11 E / 6 TB 全部为事件驱动、用户交互或人工操作触发；16 个 n≥2 签名间隔均不规则（§2.2、§2.3）；无时间/轮询驱动周期签名。
3. **无代码回归**：#592/#593 补漏路径 104 对运行、锁配对平衡、锁内 Traceback=0；**首次命中生产热力贡献样本**（00:05:29 IFF +4995 heat，单次派发/处理/感谢、数值与 chat 一致），#589/#592 无回退证据；#587 在当前构建 5 次实测通过；P4 拒绝分支未触发（仍未验证）。
4. **当前构建健康**：Appium 200/ready、adb 双设备在线、进程稳定（两次快照 PID 未变）、主日志持续增长；无恢复动作。窗口内无 P2。
5. **新增 W/E/TB 可解释**：00:07:32 / 00:12:31 两次 stale Traceback 为操作员 `!stop` 暂停/notice 更新单次事件并已恢复/自愈；23:52:51–52 为操作员 `!stop` 暂停与建新房流程交叉（run41 已记录）；23:50–23:52 停止/重启为人工控制台操作；00:04–00:16 的 W/E 为进房/命令/`/pack` 交互簇；均不是重复性缺陷。

### 7.2 若协调者仍要求进入修复链

- **无可指定必修范围**（无 issue、无周期性告警、无回归）。
- 可选后续验证/观察（非本轮代码修复）：
  - 继续收集生产热力贡献事件样本，补验 #589 去重与 #592 数值一致性；安排脚本化 #592 AC-E2E（尾部重叠物理行条件）；
  - 等待 P4 拒绝窗口验证 AC-PROD；
  - 下一轮关注：`avatar_card` E（00:16:25）、`expand_rescan_and_collapse`/`click_element_at` stale Traceback 是否复发，尤其 `!stop` 暂停期间触发 UI 操作的风险（暂停后不重试座位重扫/落座）；
  - 聊天窗关闭 W 对趋势（现 13 次，末次 00:51:24，距上次 7h50m50s）；
  - 运维侧关注 N2 无守护与 Note9 adb 链路（本窗无 P2）。

---

## 8. 未验证 / 疑点与下一轮关注点

| 项 | run41 分档 | run42 状态 | 说明 |
|---|---|---|---|
| #592 脚本化生产 E2E | 【未验证】 | **仍未做脚本化 E2E（首次命中 1 次生产热力贡献样本）** | #593 104 对 `chat_backfill`/`_scan_missed_history`，锁内无 Traceback；00:05:29 IFF +4995 heat 单次接收、数值与 chat 4995 一致；但日志无法证明当时 DOM 是否存在尾部重叠（#592 复现条件），脚本化 AC-E2E 仍未做 |
| #589 真机复测（AC-E2E） | 【未验证】 | **首次命中生产样本 1 次（单次派发/处理/感谢）** | 00:05:29 `Heat contribution received` 全窗口唯一 1 次；`GIFT_RECEIVE`=0；单样本，建议继续观察并等待更多样本/脚本化复测 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | **仍未验证** | 拒绝分支 0 命中（`rejected by song protection`=0、`retrying (`=0）；需命中「非歌单拥有者 + Timer 整点 playlist」窗口 |
| P2 完整诊断段 | 【沿用 run37】 | **窗口内无 P2（本轮未重取）** | 12-14 22:06 P2 已滚出窗口；窗口内 `_init_driver`=0、`Service unavailable`=0；Appium PID 未变 |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | **未复查（沿用）** | 当前构建 #593 5 次均单次 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | **仍未验证** | 窗口内 chat.log `skip`=0；未见真实 `/skip` 样本 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | **仍未验证** | 窗口内 `cancelled by administrative`=0 |
| N2 / O16 / O17 / O15 等遗留观察项 | 【本轮未复查】 | **仍未复查（沿用）** | N2 systemd/crontab、O16 `~/.appium`/journal、`appium.sh` 本地修改内容均未重取；O17 无卡死样本（23:50:25 Ctrl+C 正常退出）；O15 无 P2/`_init_driver`=0 |
| `logs/160`、`logs/\[W\]` 杂散文件 | 【未验证】 | **两者均存在** | `160` 131 B mtime 2026-12-15 02:25:31；`\[W\]` 131 B mtime 2026-12-14 10:19（`find` 实测路径 `/home/tony/github.com/forchain/logs/\[W\]`；文件名含字面反斜杠，run41 的 `ls '[W]'` 未命中系查名问题）。均未查看内容、未清理 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` 含 12-15/12-16 行 | 【推断：更早年份历史】 | **判定维持【推断】** | 仍存在 27,433,023 B / mtime 2026-07-09 17:30:04，含 1233 行匹配；仍从 24h 统计排除 |
| n=1 历史 W/E 签名 | 【已统计未逐条定性】 | **已统计（20 个 n=1，全部 #593）** | #593A 9、#593B 11；已在 §2.2/§5 列明 |
| 24h 可用性口径差异 | 【口径说明】 | **口径更新** | 全部服务中断 137s → 99.84%；严格停机口径（>300s + 双标记）0s → 100.00%；双标记均在窗内 0s → 100.00%；`!stop` 暂停 722s 不计停机 |
| 聊天窗关闭兜底 W 对趋势 | 【观察】 | **新增 1 次（13 次）【已证实】** | #593A 12 次 + #593B 00:51:24 1 次；间隔 7h50m50s 不固定；非周期；每次 press_back 兜底成功 |
| `Heat contribution received` | 【0】 | **首次命中 1 次【已证实】** | 12-16 00:05:29 #593B `Heat contribution received from user 'IFF': +4995 heat`；单次、数值一致 |
| `GIFT_RECEIVE` / 房主礼物 | 【16:54:07 单次】 | **无新 `GIFT_RECEIVE`；`handle_gift_receive` 4 行 = 2 事件** | 16:54:07 房主礼物（heat_value=0）+ 00:05:29 热力贡献（+4995）各处理一次；无重复 dispatch |
| `rejected by song protection` / `retrying (` | 【0】 | **仍为 0** | 全窗口 0；P4 仍未验证 |
| 新观察：`verify_focus_consistency` W×3 | — | **仍存在（同一批）【已证实】** | 23:27:42、23:28:30、23:37:01；48s/511s；事件驱动 |
| 新观察：23:26:48 `check_seats_on_entry` Traceback | — | **仍存在（同一批）【已证实】** | StaleElementReferenceException `userRoot`；单次自愈 |
| 新观察：23:52 操作员 `!stop` 导致房主落座失败 + 3 次 `_perform_swipe` Traceback | — | **仍存在（同一批）【已证实】** | 23:52:48 暂停 → 23:52:51–52 swipe 异常/`confirm_seat` 跳过/`Failed to seat owner`；23:53:04 恢复；无周期；风险：暂停打断落座且不重试 |
| 新观察：23:50 人工 `/end` + Ctrl+C + 23:52 手动重启、房间 `FM15321640` | — | **落入本轮 24h 窗口【已证实】** | 停机 113s；人工控制台操作；房间校验/notice 成功；非代码故障 |
| **新观察：00:07:32 `expand_rescan_and_collapse` Traceback + `_toggle 收起` W** | （run41 窗外） | **【已证实】单次事件，落入本轮窗口** | 操作员 00:07:28 `!stop` 暂停恰逢座位面板展开重扫（`snapshot_desks:166` 节点重绘）；`StaleElementReferenceException userRoot`；00:08:32 恢复；风险：暂停期间 UI 操作被打断 |
| **新观察：00:12:31 `click_element_at` Traceback** | （run41 窗外） | **【已证实】单次事件，落入本轮窗口** | notice 更新流程 `webview_soul` stale；00:12:33 重试成功、00:12:35 notice 成功；自愈 |
| **新观察：00:04–00:16 W/E 簇（`No occupant`/`input_box_entry` W+`send_message` E/`admin` 抽屉 W×2/`react_to_page`/`get_element_text` stale/`lucky_bag_entry`/`avatar_card` E/`sweep` 00:12:56）** | （run41 窗外） | **【已证实】事件驱动、单次/小簇** | 进房（Outlier/Chainer/IFF）、命令（admin/recommend/seat）、`!stop` 暂停、`/pack redeem` `/pack open`、派对福袋倒计时、座卡探测；无固定间隔/整点 |
| **新观察：00:05:29 生产热力贡献样本** | — | **【已证实】单次、数值一致** | 见 §3.1/§3.2；#589/#592 正向生产观察 |
| 窗外观察 05:07:18–05:17:53 | — | **无新增 W/E/TB** | 3 条 I 级 `send_playing_message`（05:08:25、05:12:12、05:17:12）；心跳正常 |

**下一轮关注点**：
1. 生产热力贡献事件是否继续出现及其单次性/数值一致性（#589/#592 正向样本积累）；是否安排脚本化 #592 AC-E2E。
2. `!stop` 暂停期间触发 UI 操作（座位重扫/建新房落座）的 stale Traceback 与失败（23:52 落座失败、00:07:32 座位重扫 stale）是否复发——若反复出现可考虑暂停恢复后的重试或“暂停期间延后 UI 任务”。
3. `avatar_card` E（00:16:25）、`lucky_bag_entry` W（00:14:25）、`get_element_text` stale（00:13:06）是否复发。
4. 聊天窗关闭兜底 W 对趋势（现 13 次，末次 00:51:24）。
5. P4 拒绝窗口（AC-PROD）、N2 无守护、Note9 adb 链路。

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`e7017793` / #593，Appium 200/ready，adb 两台 device，当前进程 `23:52:05` 起稳定；两次快照 05:07:18→05:17:35 间隔 10m17s，PID/启动时间/HEAD 未变，日志 208711→209050 B 持续增长）；**本轮未做恢复**。
- **24h 日志**：n=7406（D=3320 / I=3906 / W=84 / E=11 / C=85 / TB=6）；当前构建 #593 n=7225（D=3252 / I=3795 / W=84 / E=11 / C=83 / TB=6），无周期性 WARNING；历史构建 #591 n=181（W/E/TB=0）；chat n=595（I=556 / C=39，`送给` 25）。
- **停机/可用性**：无 P2；2 段短时服务中断共 137s（部署切换 24s + 人工控制台停止/重启 113s）→ **可用性 ≈99.84%**（严格停机口径 0s → 100.00%；双标记窗内 0s → 100.00%）；`!stop` 暂停 722s 不计。
- **回归**：#592/#593 补漏路径 104 对运行、锁配对平衡、锁内无 Traceback（无回退证据）；**首次命中生产热力贡献样本 00:05:29 IFF +4995 heat（单次派发/处理/感谢、数值一致）**，对 #589/#592 为正向证据（单样本，脚本化 AC-E2E 仍未做）；#587 当前构建 5 次实测正序（13–23s）未回退；P4/AC-PROD 仍未验证。
- **issue**：无 open issue（`ready-for-agent` + assignee=forchain 为空）；未改/未关/未开 issue。
- **修复链**：不建议进入修复链（无必修问题）。
- **窗外观察**：05:07:18→05:17:53 新增 3 条 I 级记录，W/E/TB=0。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run42-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run42-patrol-report.md`

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；快照/展示命令同健康报告 §4）

```text
逐条命令均经 herdr --machine ushare-play-103 pane run w1:pA 执行（读取用 pane read --source recent-unwrapped）：
  echo <b64> | base64 -d > /tmp/run42_peek.sh && bash /tmp/run42_peek.sh > /tmp/run42_peek.out 2>&1 && echo DONE42_PEEK
  cat /tmp/run42_peek.out
  echo <b64> | base64 -d > /tmp/run42_analyze.py && python3 /tmp/run42_analyze.py > /tmp/run42_an.out 2>&1 && echo DONE42_AN
  wc -l /tmp/run42_an.out
  grep -n '^=== ' /tmp/run42_an.out
  sed -n '1,4p;1076,1160p' /tmp/run42_an.out
  sed -n '573,687p' /tmp/run42_an.out
  sed -n '688,836p' /tmp/run42_an.out
  sed -n '837,984p' /tmp/run42_an.out
  sed -n '1355,1390p' /tmp/run42_an.out
  sed -n '837,844p' /tmp/run42_an.out
  echo <b64> | base64 -d > /tmp/run42_extra.sh && bash /tmp/run42_extra.sh > /tmp/run42_extra.out 2>&1 && echo DONE42_EXTRA
  wc -l /tmp/run42_extra.out
  cat /tmp/run42_extra.out
  echo <b64> | base64 -d > /tmp/run42_head.sh && bash /tmp/run42_head.sh > /tmp/run42_head.out 2>&1 && echo DONE42_HEAD
  cat /tmp/run42_head.out
  echo <b64> | base64 -d > /tmp/run42_ctx.sh && bash /tmp/run42_ctx.sh > /tmp/run42_ctx.out 2>&1 && echo DONE42_CTX
  wc -l /tmp/run42_ctx.out
  sed -n '1,95p' /tmp/run42_ctx.out
  sed -n '96,176p' /tmp/run42_ctx.out
  echo <b64> | base64 -d > /tmp/run42_check2.py && echo UPLOADED42_CHECK2
  date
  echo <b64> | base64 -d > /tmp/run42_outside.sh && bash /tmp/run42_outside.sh > /tmp/run42_outside.out 2>&1 && echo DONE42_OUTSIDE
  python3 /tmp/run42_check2.py > /tmp/run42_check2.out 2>&1 && echo DONE42_CHECK2
  wc -l /tmp/run42_outside.out /tmp/run42_check2.out
  cat /tmp/run42_outside.out && echo ----CHECK2---- && cat /tmp/run42_check2.out
```

- issue 巡检为本地只读 `gh` 命令（见 §4）；未做远端写操作。
- 远端 `/tmp/run42_*` 之外未新增/删除任何文件；未改远端源码、未提交、未清理日志。

---

## 11. 强制纪律遵守声明（巡检主控，逐条）

1. **herdr-only**：远端访问全部通过 `herdr --machine ushare-play-103 pane list|read|run`；未 ssh/scp/rsync/attach/focus/server stop。
2. **远端只读**：未改远端源码；未执行 `git reset/checkout/stash/clean/pull`；未删改日志；未提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样。
3. **base64 上传 `/tmp` 后 bash 执行**：全部脚本按模板执行；长分析脚本在 `w1:pA`；未用 `;` 串联多条命令（一次带 `;` 的只读展示命令未被面板执行、无副作用，随后改为单命令/脚本）。
4. **注入前确认提示符**：首轮注入前 `pane read` 确认 `w1:p9`/`w1:pA` 停在 shell 提示符；后续只向 idle shell 注入。
5. **面板分工**：按 `pane list` 实测；只向 `w1:p9` 与 `w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。
6. **静默前缀 `/`**：本轮未向运行中的服务投递任何命令（既未用 `/` 也未用 `:`），未写 `.agent/commands`。
7. **不清理**：未清理 `/tmp/run42_*` 之外历史文件；未删 `logs/` 文件。
8. **本地仅新增两份报告**：`docs/patrol/run42-health-report.md`、`docs/patrol/run42-patrol-report.md`；未 `git add/commit/push`、未建 PR、未合并、未部署。

