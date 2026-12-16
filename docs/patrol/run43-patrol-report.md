# run43 巡检报告（24h 日志复核 + issue 巡检 + 回归复核 + 修复链判定）

- 主控 task：`task_8de44f027c57`；dispatch：`ctx_219db866c5b2`；轮次：run43（2026-12-16 10:0x CST）。
- 时间基准：远端 `2026-12-16 10:08:13 CST`（首轮快照，也是 24h 统计窗口终点；复检 `10:18:18 CST`，间隔 10m05s）；远端健康取证见 [run43-health-report.md](./run43-health-report.md)。**本轮未做服务恢复**（巡查前后均健康）。
- 24h 窗口：**`12-15 10:08:13 → 12-16 10:08:13 CST`**（滚动 24h，按记录时间戳裁剪；先按文件名日期 + mtime 筛出窗口内文件，再用记录时间戳裁剪）。
- 当前构建 = **#593（`e7017793a72758ec1bcdd7b8623ae457367f122e`，PR #593，squash 提交标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）**。窗口内 #593 有**两个运行段（同一 HEAD/代码）**：
  - **#593A**：`12-15 10:09:39 → 23:50:25`，文件 `UShareIPlay_2026-12-15_23-50-25.log`（该文件全量自 06:02:28 起，窗口前部分不计入；窗口内末条 23:50:25 `Application stopped`）。
  - **#593B**：`12-15 23:52:18 → 12-16 10:04:37`，文件 `UShareIPlay.log`（23:50:25 人工控制台停止后、23:52:05 手动 `bash ./run.sh` 重启；`logger 设置完成` 23:52:18；重建新房间 `FM15321640`，23:53:07 `Room verified at room_id_event`）。
- 历史构建：`#591`（`UShareIPlay_2026-12-15_06-02-04.log`，mtime `12-15_06:02`，末条 `12-15 06:02:04` 早于窗口起点 `10:08:13`，窗口内 0 条记录）与 `#588` 及更早文件本窗口内 0 条记录，已排除。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。`Traceback` 计数 = 记录文本含 `Traceback` 即计 1。
- 分档沿用【已证实】/【推断】/【未验证】。
- 强制纪律遵守情况与面板清单见健康报告 §0/§1（`pane list` 实测）；本轮只向 `w1:p9`、`w1:pA` 注入只读脚本，未触碰 `w1:p1`/`w1:pB`/`w2:p1` 等，未向服务投递命令。

> 关键背景：24h 全窗口 n=8047（W=108 / E=12 / TB=6）；窗口内全部记录均属**当前构建 #593**（#593A 3974 条 W49/E2/TB1 + #593B 4073 条 W59/E10/TB5）；历史构建 #591/#588 本窗口 0 条。**当前构建无周期性 WARNING**（16 个 n≥2 签名全部事件驱动/人工操作/用户交互触发，间隔均不规则；聊天窗关闭 W 对 19 次，末次 09:40:26，间隔 161s–28250s 不固定；`_handle_occupied_seat` 13 次间隔不规则；`_perform_swipe` E×3 集中在 23:52:51–52 1 秒内）。窗口内**无 P2**；服务中断仅 1 段 113s（人工控制台停止/手动重启 23:50:25→23:52:18），**可用性 ≈99.87%**（严格停机口径 0s → 100.00%）。**命中 2 次生产热力贡献样本**：`12-16 00:05:29 IFF +4995 heat` 与 `09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat`，均单次派发/处理/感谢、数值与 chat 一致——#589/#592 无回退证据；`rejected by song protection`=0、`retrying (`=1（仅为 lyrics 命令 1/1 重试后成功）；仓库无 open issue，本轮建议**不进入修复链**。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口（UShareIPlay） | n=**8047**，D=3736 / I=4099 / **W=108 / E=12** / C=92，`Traceback`=**6** | 2 个有窗口内记录的 UShareIPlay 日志文件（§2.1）；chat 日志（2 个窗口内文件）n=701（I=656 / C=45 / W=0 / E=0 / TB=0）。 |
| 段 B｜当前构建 #593（10:09:39→10:04:37，两段运行） | n=**8047**，D=3736 / I=4099 / **W=108 / E=12** / C=92 / **TB=6** | #593A n=3974（D1908/I1968/W49/E2/C47/TB1）+ #593B n=4073（D1828/I2131/W59/E10/C45/TB5）（§2.2.1）。 |
| 历史构建段 | n=**0**，W/E/TB=0 | #591（末条 06:02:04）与 #588 及更早文件均在窗口起点前结束，本窗 0 条（§2.1）。 |
| **周期性 WARNING** | **无：当前构建无周期性 WARNING；全窗口未发现时间/轮询驱动型周期签名** | #593 的 120 条 W/E 全部为事件驱动瞬态或人工操作/用户交互触发（§2.2.1、§2.2.2、§2.3）；16 个 n≥2 签名间隔均不规则（最大成簇为 1 秒内 `_perform_swipe` ×3、23:52:51–52，及 23:26–00:16 操作员/用户交互簇）；无整点重复。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retry in`=0、`Service unavailable`=0；`retrying (`=1 为 09:23:00 `lyrics` 命令首次失败后重试（1/1）并 09:23:14 成功，非 P4 歌单保护；#593 整点 Timer playlist/radio 全部成功（§3.4）。 |
| **#592/#593 回归** | **无回退证据；命中 2 次生产热力贡献样本（均单次、数值一致）；脚本化真机 AC-E2E 仍未做** | #593 `chat_backfill` 134 对 acquire/release（#593A 67 + #593B 67）、`_scan_missed_history` 134，锁内 W/E 43 条（窗口内 #593A 22 + #593B 21，均为聊天窗关闭 W 对/sweep），锁内 Traceback=0；00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 在 backfill 流程中单次接收与处理（§3.1）。 |
| **#589 回归** | **无回退证据；命中 2 次真实热力贡献礼物事件（均单次派发/处理/感谢）** | 全窗口 `Heat contribution received`=2（#593B 00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314）；`GIFT_RECEIVE`=0；`handle_gift_receive`=10 行 = 5 个事件各 2 行（16:54:07 / 00:05:29 / 09:24:12 / 09:31:39 / 09:33:07）；chat.log 同秒各 1 条 `恭喜…贡献出…热力值` + 1 条 `souler[…]送给…`（§3.2）。 |
| **#587 回归** | **未回退（当前构建窗口内 4 次真机样本正序）** | #593 四次 `:next` 的 `正在添加…` 受理确认均先于 `Clicked next button` 13–23s（#593A 10:45、11:16、16:03；#593B 09:04:56→09:05:13）（§3.3）。 |
| 停机 | **窗口内 1 段短时服务中断，合计 113s ≈ 1m53s；无 P2** | 人工控制台停止 23:50:25→23:52:18（113s，后手动重启并重建房间 `FM15321640`）。`!stop` 暂停共 722s（进程存活，不计停机）。 |
| **24h 可用性** | **≈99.87%**（全部服务中断口径 113s）；严格停机口径（>300s 且双标记）**0s → 100.00%**；双标记均在窗内 **0s → 100.00%** | 见 §2.4；`(86400-113)/86400 = 99.8692%`。窗口内无 P2、无 >300s 停机段（32 处 >300s 间隔均为业务空闲/`!stop` 暂停）。 |
| issue 巡检 | **无 open issue（`ready-for-agent` + assignee=forchain 为空；全部 open 也为空）** | 2026-12-16 10:11 CST，`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 空；全部 open 空；`gh` 活跃账号 `forchain` 与 `origin` 一致（§4）。 |
| **修复链判定** | **不建议进入修复链** | 无 open ready-for-agent issue、无周期性 WARNING、无代码回归；当前构建健康，窗口内 W/E/TB 为事件驱动/人工操作触发（§6、§7、§8）。 |

> 一句话：**当前构建 #593（`e7017793`）健康、无周期性 WARNING、无代码回归；窗口内 Traceback 共 6 条（23:26:48 `check_seats_on_entry` stale `userRoot`、23:52:51–52 `_perform_swipe` ×3、00:07:32 `expand_rescan_and_collapse` stale `userRoot`、00:12:31 `click_element_at` stale `webview_soul`，与 run42 同一批事件）均为孤立事件驱动、可解释；#587 4 次正序样本（含 09:04 新样本）维持；**命中 2 次生产热力贡献样本（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次、数值一致）**，#589/#592 无回退证据；24h 可用性约 99.87%；仓库无 open issue，本轮建议不进入修复链。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h；本轮窗口内全部记录均属当前构建 #593（#593A/#593B 同一 HEAD），无历史构建段（#591/#588 为 0 条），判断“修复保持 / 新问题”直接以 #593 为准。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。注意 00:13:06 `get_element_text` W 的 Appium 报错为 `Stacktrace:`（无 `Traceback` 字样），不计入 Traceback 计数，但包含在 W。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不能据此推断发送延迟或断言用户行为。
- **chat 统计文件范围**：本轮窗口内 2 个文件：`chat_2026-12-15_23-50-14.log`（`10:18:37 → 23:50:14`，n=398）与 `chat.log`（`23:53:08 → 10:07:59`，n=303）。排除：`chat_2026-12-15_06-01-15.log`（mtime `12-15_06:01`，末条 06:01:15 < 窗口起点 10:08:13，窗口内 0 条）；`chat_2026-12-15_03-43-42.log`、`chat_2026-12-14_23-12-15.log` 及更早（窗口前）；`chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime `2026-07-09 17:30:04`，按文件名/mtime 判为更早年份历史内容【推断】，**不计入本轮 24h 窗口**，未修改，见 §8）。
- **UShareIPlay 文件范围**：窗口内有记录的文件 2 个（`UShareIPlay_2026-12-15_23-50-25.log`、`UShareIPlay.log`）。排除示例：`UShareIPlay_2026-12-15_06-02-04.log`（#591，mtime `12-15_06:02`、末条 `12-15 06:02:04`，窗口起点前 0 条）；`UShareIPlay_2026-12-15_03-56-39.log`（#588，mtime `12-15_03:56`，末条 `12-15 03:56:39`，窗口起点前）；`UShareIPlay_2026-12-14_23-54-14.log` 及更早文件（窗口前）。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；`!stop` 暂停（进程存活）不计停机。同时列出人工控制台停止等短时服务中断，单独归类。
- 窗口起点无跨窗停机（起点处于 #593A 运行段内，首条记录 `10:09:39`，此前 #593A 自 06:02:28 连续运行）。
- 健康报告已确认：`10:08:13 → 10:18:18` 心跳持续（+10937 B），当前进程 PID/启动时间未变，当前 run 无 `Application stopped`。
- **面板清单（`pane list` 实测）**：`w1:p1` `./appium.sh`、`w1:pB` `./run.sh`（focused）、`w1:p9` 仓库 shell、`w1:pA`/`w1:p5`/`w1:pC` logs shell、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（无关）。本轮只向 `w1:p9`、`w1:pA` 注入只读脚本，未触碰其他面板（详见健康报告 §1）。

---

## 2. 段 A｜24h 全窗口（`12-15 10:08:13 → 12-16 10:08:13`）

### 2.1 按文件分布（UShareIPlay 合计 8047 条；chat 合计 701 条）

原始输出（`/tmp/run43_an.out`）：

```text
PARSED-MAIN UShareIPlay.log build=#593B total_recs=4074 in_window=4073
PARSED-MAIN UShareIPlay_2026-12-15_23-50-25.log build=#593A total_recs=5326 in_window=3974
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#593B n=4073 D=1828 I=2131 W=59 E=10 C=45 TB=5 first=12-15 23:52:18 last=12-16 10:04:37
UShareIPlay_2026-12-15_23-50-25.log build=#593A n=3974 D=1908 I=1968 W=49 E=2 C=47 TB=1 first=12-15 10:09:39 last=12-15 23:50:25
=== BUILD_STATS ===
#591 n=0 D=0 I=0 W=0 E=0 C=0 TB=0
#593A n=3974 D=1908 I=1968 W=49 E=2 C=47 TB=1
#593B n=4073 D=1828 I=2131 W=59 E=10 C=45 TB=5
TOTAL n=8047 D=3736 I=4099 W=108 E=12 C=92 TB=6
=== CHAT_STATS ===
chat.log n=303 D=0 I=287 W=0 E=0 C=16 TB=0 first=12-15 23:53:08 last=12-16 10:07:59
chat_2026-12-15_23-50-14.log n=398 D=0 I=369 W=0 E=0 C=29 TB=0 first=12-15 10:18:37 last=12-15 23:50:14
CHAT_TOTAL n=701 D=0 I=656 W=0 E=0 C=45
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 46
CHAT_PAT [Heat contribution] = 0
CHAT_PAT [GIFT] = 0
CHAT_PAT [+16666] = 0
CHAT_PAT [+9999] = 0
CHAT_PAT [+99990] = 0
CHAT_PAT [skip] = 1
CHAT_PAT [cancelled by administrative] = 0
CHAT_PAT [souler[] = 415
```

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-15_23-50-25.log` | **#593A** | 3974 | 1908 | 1968 | 49 | 2 | 47 | 1 | 10:09:39→23:50:25 |
| `UShareIPlay.log` | **#593B** | 4073 | 1828 | 2131 | 59 | 10 | 45 | 5 | 23:52:18→10:04:37 |
| `UShareIPlay_2026-12-15_06-02-04.log` | #591 | 0 | — | — | — | — | — | — | 末条 12-15 06:02:04 在窗口起点前（mtime 12-15_06:02） |
| `UShareIPlay_2026-12-15_03-56-39.log` 及更早 | #588 及更早 | 0 | — | — | — | — | — | — | 全在窗口前 |
| **合计（全窗口）** | — | **8047** | **3736** | **4099** | **108** | **12** | **92** | **6** | — |

- 当前构建 #593（#593A+#593B）：n=**8047**，D=3736 / I=4099 / **W=108 / E=12** / C=92 / TB=6；历史构建小计 0。
- chat 日志窗口合计（2 文件）：n=**701**（D=0、I=656、C=45、W=0、E=0、TB=0）。`送给` 行 **46 条**（含 3 条房主礼物 `[C] souler[…]送给Joyer`：12-15 16:54:07、12-16 09:24:12、12-16 09:33:07；热力贡献礼物行：`12-16 00:05:29 souler[IFF]送给Outlier`、`12-16 09:31:39 souler[𝐎𝐫𝐞𝐨.！🍪]送给Macaron`）；`Heat contribution`=0、`GIFT`=0、`+16666`/`+9999`/`+99990`=0、`skip`=1（`12-16 09:05:56 [I] souler[Joyer]说：[09:05:49] skip ... @𝐎𝐫𝐞𝐨.！🍪`，自身回显被抑制的 `/skip` 命令消息）、`cancelled by administrative`=0。
- 排除文件示例及理由：`UShareIPlay_2026-12-15_06-02-04.log`（#591，mtime `12-15_06:02`、末条 `12-15 06:02:04`，早于窗口起点 `10:08:13`）；`UShareIPlay_2026-12-15_03-56-39.log`（#588，mtime `12-15_03:56`、末条 `12-15 03:56:39`）；`chat_2026-12-15_06-01-15.log`（mtime `12-15_06:01`、末条 `12-15 06:01:15`，早于窗口起点）；`chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime `2026-07-09 17:30:04`，按文件名/mtime 判为更早年份历史【推断】）。未修改/未删除任何文件。

### 2.2 段 A 的 W/E 签名聚合（全窗口 n≥2 全部列出，按次数排序）

原始聚类输出（`/tmp/run43_an.out`，节选签名与间隔；完整 TIMES 在远端文件）：

```text
=== SIGS_N>=2 ===
SIG n=19 lvl=W in_current=True builds=#593A:10,#593B:9 first=12-15 14:09:19 last=12-16 09:40:26
  TEXT: ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)
  TIMES: 14:09:19,14:39:50,15:37:27,15:40:08,15:50:08,16:24:44,16:27:28,16:42:16,16:52:59,17:00:34,12-16 00:51:24,07:25:14,08:12:27,08:41:16,08:58:33,09:12:21,09:19:23,09:25:51,09:40:26
  INTERVALS_S: 1831,3457,161,600,2076,164,888,643,455,28250,23630,2833,1729,1037,828,422,388,875
SIG n=19 lvl=W in_current=True builds=#593A:10,#593B:9 first=12-15 14:09:19 last=12-16 09:40:26
  TEXT: wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds
  INTERVALS_S: 1831,3457,161,600,2076,164,888,643,455,28250,23630,2833,1729,1037,828,422,388,875
SIG n=13 lvl=W in_current=True builds=#593A:6,#593B:7 first=12-15 15:36:04 last=12-16 09:19:11
  TEXT: _handle_occupied_seat:N - No occupant for seat N
  TIMES: 12-15 15:36:04,16:24:10,20:19:31,20:30:27,23:00:21,23:28:45,23:55:14,12-16 00:04:34,07:24:40,08:11:08,08:40:38,09:18:12,09:19:11
  INTERVALS_S: 2886,14121,656,8994,1704,1589,560,26406,2788,1770,2254,59
SIG n=11 lvl=W in_current=True builds=#593A:4,#593B:7 first=12-15 15:36:14 last=12-16 09:18:22
  TEXT: wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds
  TIMES: 15:36:14,15:36:22,20:31:23,23:00:56,23:56:33,23:56:41,12-16 07:24:51,08:11:18,08:11:27,08:40:48,09:18:22
  INTERVALS_S: 8,17701,8973,3337,8,26890,2787,9,1761,2254
SIG n=8 lvl=W in_current=True builds=#593A:3,#593B:5 first=12-15 20:19:47 last=12-16 00:16:31
  TEXT: react_to_page:N - No events triggered, pressed back to exit unknown page
  TIMES: 12-15 20:19:47,23:26:50,23:50:23,23:53:06,12-16 00:05:07,00:05:14,00:08:45,00:16:31
  INTERVALS_S: 11223,1413,163,721,7,211,466
SIG n=6 lvl=W in_current=True builds=#593A:3,#593B:3 first=12-15 16:24:10 last=12-16 09:19:11
  TEXT: handle:N - Failed to find greet button
  TIMES: 12-15 16:24:10,17:26:21,23:29:19,12-16 07:24:40,08:40:39,09:19:11
  INTERVALS_S: 3731,21778,28521,4559,2312
SIG n=5 lvl=W in_current=True builds=#593A:2,#593B:3 first=12-15 22:39:38 last=12-16 09:26:07
  TEXT: sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content
  TIMES: 12-15 22:39:38,23:35:16,12-16 00:12:56,09:25:48,09:26:07
  INTERVALS_S: 3338,2260,33172,19
SIG n=3 lvl=E in_current=True builds=#593B:3 first=12-15 23:52:51 last=12-15 23:52:52
  TEXT: _perform_swipe:N - Error performing swipe: Traceback (most recent call last): |   File ".../gesture_handler.py", line N, in _perform_swipe |     self.driver.
  TIMES: 23:52:51,23:52:51,23:52:52
  INTERVALS_S: 0,1
SIG n=3 lvl=W in_current=True builds=#593A:3 first=12-15 23:27:42 last=12-15 23:37:01
  TEXT: verify_focus_consistency:N - Rescan still disagrees with focus count (N seated vs N) with byte-identical readings; not re-scanning — same DOM yields same answer, waiting for new information. seated seats: [N, N, N, N]
  TIMES: 23:27:42,23:28:30,23:37:01
  INTERVALS_S: 48,511
SIG n=2 lvl=W in_current=True builds=#593A:1,#593B:1 first=12-15 23:42:06 last=12-16 00:05:03
  TEXT: _dismiss_card:N - Seat N: seat card was already dismissed before close, skipping press_back
  TIMES: 12-15 23:42:06,12-16 00:05:03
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
=== SIGS_N=1 ===
N1 build=#593A count=4
  N1|E|12-15 23:26:48|check_seats_on_entry:N - Error checking seats: Traceback (most recent call last): | ...
  N1|W|12-15 23:26:48|drawer_session:N - [online_drawer] admin:Joyer 打不开在线用户抽屉
  N1|W|12-15 23:26:57|apply_probe_result:N - Seat N: popup identifies 'Joyer'; seat N only inherited them from the previous snapshot, so the move is unresolved there and the full rescan decides
  N1|W|12-15 23:27:26|apply_probe_result:N - Seat N: popup shows 'Joyer', who is already read on another seat this round; clearing ghost/residual occupant on seat N
N1 build=#593B count=15
  N1|W|12-15 23:52:27|try_enter_existing_party:N - 派对关闭了
  N1|E|12-15 23:52:52|confirm_seat:N - Failed to find confirm button
  N1|W|12-15 23:52:52|_after_party_created:N - Failed to seat owner: Failed to find confirm button
  N1|W|12-15 23:52:52|wait_for_element_clickable:N - UI wait_for_element_clickable skipped for 'confirm_seat': runtime paused by !stop
  N1|W|12-16 00:05:04|drawer_session:N - [online_drawer] admin:Outlier 打不开在线用户抽屉
  N1|W|12-16 00:05:05|drawer_session:N - [online_drawer] admin:Chainer 打不开在线用户抽屉
  N1|E|12-16 00:07:32|expand_rescan_and_collapse:N - Error during expand_rescan_and_collapse: Traceback (most recent call last): | ...
  N1|E|12-16 00:12:31|click_element_at:N - Error clicking element: Traceback (most recent call last): | ...
  N1|W|12-16 00:13:06|get_element_text:N - Error getting element text: Message: The element 'By.xpath: //android.widget.TextView[@text="每日N点清零"]/preceding-sibling::android.widget.TextView' is not linked to the same object in DOM anymore; ...
  N1|W|12-16 00:14:25|wait_for_element_clickable:N - Clickable element lucky_bag_entry://android.widget.FrameLayout[@resource-id="cn.soulapp.android:id/countDownLuckyBagView"] not found within N seconds
  N1|E|12-16 00:16:25|avatar_card:N - Seat N: tapping the avatar did not open a seat card within N.Ns
  N1|E|12-16 09:01:31|send_message:N - cannot find input box, might be in chat screen
  N1|W|12-16 09:01:31|wait_for_element_clickable:N - Stale element reference for input_box:cn.soulapp.android:id/etInputView
  N1|E|12-16 09:23:00|execute:N - Lyrics lookup failed: query=爱爱爱 方大同 爱爱爱, error=No lyrics found for "爱爱爱 方大同 爱爱爱"
  N1|W|12-16 09:23:00|execute:N - Command 'lyrics' failed on first attempt (No lyrics found for "爱爱爱 方大同 爱爱爱"), retrying (N/N)...
```

> 注：上面原始输出中个别 TIMES 行因终端折行省略了日期前缀；完整时间以各签名“首末时间/间隔”和 §2.2.1 全量 W/E 记录为准。

| 签名（数字归一为 N） | 级别 | 24h 次数 | 首末时间（12-15→12-16 CST） | 归属构建 | 是否仍在当前构建 | 相邻间隔（秒） | 定性 |
|---|---|---:|---|---|---|---|---|
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 19 | 14:09:19 → 09:40:26 | #593:19（#593A 10 +#593B 9） | **是（19）** | 1831,3457,161,600,2076,164,888,643,455,28250,23630,2833,1729,1037,828,422,388,875 | 与下条成对；聊天窗关闭兜底后 `press_back` 成功；事件驱动，观察 |
| `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 19 | 14:09:19 → 09:40:26 | #593:19（#593A 10 +#593B 9） | **是（19）** | 1831,3457,161,600,2076,164,888,643,455,28250,23630,2833,1729,1037,828,422,388,875 | 与上条成对；间隔不固定（161s–28250s），非周期（§2.3）；较 run42 窗口（13 次）净增 6 次（滚出 08:26/09:32 两次、新增 07:25–09:40 八次），观察 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 13 | 15:36:04 → 09:19:11 | #593:13（#593A 6 +#593B 7） | **是（13）** | 2886,14121,656,8994,1704,1589,560,26406,2788,1770,2254,59 | 座位时序瞬态（间隔不规则）；事件驱动；观察 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 11 | 15:36:14 → 09:18:22 | #593:11（#593A 4 +#593B 7） | **是（11）** | 8,17701,8973,3337,8,26890,2787,9,1761,2254 | 送礼/房管/礼物弹窗关闭按钮瞬态；观察 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 8 | 20:19:47 → 00:16:31 | #593:8（#593A 3 +#593B 5） | **是（8）** | 11223,1413,163,721,7,211,466 | 导航兜底；与 run42 同一批事件（均在 20:19–00:16 交互簇内）；事件驱动，观察 |
| `handle:N - Failed to find greet button` | W | 6 | 16:24:10 → 09:19:11 | #593:6（#593A 3 +#593B 3） | **是（6）** | 3731,21778,28521,4559,2312 | 欢迎按钮瞬态；07:24/08:40/09:19 为早晨用户指令触发；观察 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 5 | 22:39:38 → 09:26:07 | #593:5（#593A 2 +#593B 3） | **是（5）** | 3338,2260,33172,19 | 均在 `chat_backfill` 锁内，随后聊天窗正常关闭；无 Traceback；观察 |
| `_perform_swipe:N - Error performing swipe: Traceback (most recent call last):` | E | 3 | 23:52:51 → 23:52:52 | #593B:3 | **是（3）** | 0,1 | 操作员 `!stop` 暂停期间建新房滚动座位面板；1 秒内突发（`InvalidElementStateException`）；事件驱动，观察 |
| `verify_focus_consistency:N - Rescan still disagrees with focus count (N seated vs N) with byte-identical readings; ... seated seats: [N, N, N, N]` | W | 3 | 23:27:42 → 23:37:01 | #593A:3 | **是（3）** | 48,511 | 防重复展开保护；由座位变化/专注人数更新触发；与 run42 同批；事件驱动，观察 |
| `_dismiss_card:N - Seat N: seat card was already dismissed before close, skipping press_back` | W | 2 | 23:42:06 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 1377 | 座位卡瞬态；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | 20:31:41 → 23:01:08 | #593A:2 | **是（2）** | 8967 | 座位面板瞬态；观察 |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 2 | 00:07:32 → 00:16:27 | #593B:2 | **是（2）** | 535 | 座位面板瞬态（00:07:32 与 `expand_rescan_and_collapse` Traceback 同秒）；观察 |
| `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 2 | 23:57:53 → 00:05:10 | #593B:2 | **是（2）** | 437 | 在线用户抽屉瞬态；观察 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 2 | 23:29:18 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 2145 | 与下条成对；观察 |
| `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | W | 2 | 23:29:18 → 00:05:03 | #593:2（#593A 1 +#593B 1） | **是（2）** | 2145 | 与上条成对；观察 |
| `wait_for_element_clickable:N - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul` | W | 2 | 12:02:34 → 23:53:17 | #593:2（#593A 1 +#593B 1） | **是（2）** | 42643 | notice 更新流程 stale；事件驱动自愈；观察 |

- n≥2 签名共 **16 个**、合计 **101 条** W/E 记录；其余 **19 条 n=1 签名**（19 条记录）全部属于当前构建（#593A 4 条、#593B 15 条），历史构建无 W/E。
- 当前构建 19 条 n=1 明细（级别 | 时间 | 归属 | 签名）：
  - #593A（4 条）：`E|23:26:48|check_seats_on_entry:1129 - Error checking seats: Traceback ...`；`W|23:26:48|drawer_session:639 - [online_drawer] admin:Joyer 打不开在线用户抽屉`；`W|23:26:57|apply_probe_result:471 - Seat 1: popup identifies 'Joyer'; seat 7 only inherited from the previous snapshot, so the move is unresolved there and the full rescan decides`；`W|23:27:26|apply_probe_result:457 - Seat 1: popup shows 'Joyer', who is already read on another seat this round; clearing ghost/residual occupant on seat 1`。
  - #593B（15 条）：`W|23:52:27|try_enter_existing_party:323 - 派对关闭了`；`E|23:52:52|confirm_seat:704 - Failed to find confirm button`；`W|23:52:52|_after_party_created:1246 - Failed to seat owner: Failed to find confirm button`；`W|23:52:52|wait_for_element_clickable:102 - UI wait_for_element_clickable skipped for 'confirm_seat': runtime paused by !stop`；`W|00:05:04|drawer_session:639 - [online_drawer] admin:Outlier 打不开在线用户抽屉`；`W|00:05:05|drawer_session:639 - [online_drawer] admin:Chainer 打不开在线用户抽屉`；`E|00:07:32|expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback ...`；`E|00:12:31|click_element_at:148 - Error clicking element: Traceback ...`；`W|00:13:06|get_element_text:290 - Error getting element text: ... StaleElementReferenceException ... '每日0点清零' ...`；`W|00:14:25|wait_for_element_clickable:114 - Clickable element lucky_bag_entry://...countDownLuckyBagView not found within 2 seconds`；`E|00:16:25|avatar_card:662 - Seat 6: tapping the avatar did not open a seat card within 4.0s`；`E|09:01:31|send_message:174 - cannot find input box, might be in chat screen`；`W|09:01:31|wait_for_element_clickable:119 - Stale element reference for input_box:cn.soulapp.android:id/etInputView`；`E|09:23:00|execute:586 - Lyrics lookup failed: query=爱爱爱 方大同 爱爱爱, error=No lyrics found for "爱爱爱 方大同 爱爱爱"`；`W|09:23:00|execute:264 - Command 'lyrics' failed on first attempt (...), retrying (1/1)...`。
- 全部 16 个 n≥2 签名均无固定间隔/整点重复；#591/#588 不在本窗口内（0 条），不参与本轮统计。

### 2.2.1 当前构建 #593 细节（#593A `UShareIPlay_2026-12-15_23-50-25.log` + #593B `UShareIPlay.log`）

| 项 | 计数值 |
|---|---:|
| 记录 | **8047**（A 3974 + B 4073） |
| D / I / W / E / C | 3736 / 4099 / **108 / 12** / 92 |
| Traceback | **6**（A 1 + B 5） |
| `Application stopped` / `logger 设置完成` / `开始主监控循环` | 1（23:50:25 #593A） / 2（23:52:18 SoulHandler+QQMusicHandler，均 #593B；窗口起点前的 06:02:28 启动不计入） / 1（23:52:18 #593B） |
| `toggle_paused` / `paused by !stop` | 10（#593A 4 + #593B 6） / 5（#593A 2 + #593B 3） |
| `Room verified` | 1：23:53:07 room_id_event `FM15321640`（B；A 的 startup 校验在窗口起点前 06:02:28） |
| `chat_backfill`（acquire+release 行） / `_scan_missed_history` | 268 行 = **134 对**（A 67 对 + B 67 对） / 134（A 67 + B 67） |
| `Heat contribution received` / `GIFT_RECEIVE` / `handle_gift_receive` / `cumulative_heat` | **2**（#593B 00:05:29 IFF +4995 heat、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat） / 0 / 10（5 事件 × 2 行） / 5 |
| `dispatch_intake:407 - Gift received from user` | 3（16:54:07 房主礼物、09:24:12 蛋蛋→房主、09:33:07 𝐎𝐫𝐞𝐨.！🍪→房主；heat_value=0） |
| `dispatch_intake:403 - Heat contribution received` | **2**（00:05:29 IFF +4995 heat；09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat） |
| `正在添加` / `Clicked next button` | 8 / 4（4 次真机 `:next`，见 §3.3） |
| `Online users count mismatch`（全 D） / `_read_playlist_items:87` / `confirm_seat:653` | 14（#593A 4 + #593B 10） / 0 / 0 |
| `room_name_in_dialog`（窗口内，全 D） | 26（#593A 10 + #593B 16） |
| `play_mode_key` | 1（#593B 23:55:36 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`；全文件另 1 条 07:00:26 在窗口起点前） |
| `rejected by song protection` / `retrying (` / `Service unavailable` / `retry in` | 0 / 1（09:23:00 lyrics 命令 1/1 重试后成功，非 P4） / 0 / 0 |
| `Playback started` | 26（#593A 11 + #593B 15；Timer playlist/radio 全部成功，详见 §3.4） |
| `Own message skipped` | 107（#593A 51 + #593B 56，正常抑制自身消息/重复扫到自身） |
| `Failed to seat owner` | 1（#593B 23:52:52，`!stop` 暂停导致；见 §5） |
| `userRoot` / `StaleElementReferenceException` / `InvalidElementStateException` / `Traceback` | 2（A1+B1） / 4（A1+B3） / 3（B3） / 6（A1+B5） |

**小时分布（#593，含 A+B；全窗口同此，因无历史构建记录）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-15 10 | 96 | 49 | 47 | 0 | 0 | 0 | 0 |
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
| 12-16 05 | 100 | 35 | 65 | 0 | 0 | 0 | 0 |
| 12-16 06 | 92 | 33 | 59 | 0 | 0 | 0 | 0 |
| 12-16 07 | 379 | 158 | 210 | 5 | 0 | 6 | 0 |
| 12-16 08 | 613 | 271 | 324 | 12 | 0 | 6 | 0 |
| 12-16 09 | 1001 | 577 | 401 | 16 | 2 | 5 | 0 |
| 12-16 10 | 74 | 33 | 41 | 0 | 0 | 0 | 0 |

（各小时 n 合计 8047，与 BUILD_STATS 一致；12-15 10 时仅含 10:08:13→10:59:59；12-16 10 时仅含 10:00:00→10:08:13。历史构建段 #591/#588 本窗口 0 条，无对照行。）

原始 KEY_PATTERNS 输出（`/tmp/run43_an.out`）：

```text
=== KEY_PATTERNS ===
PAT [Heat contribution received] total=2 #593B=2
PAT [GIFT_RECEIVE] total=0
PAT [handle_gift_receive] total=10 #593A=2 #593B=8
PAT [cumulative_heat] total=5 #593A=1 #593B=4
PAT [Gift received from user] total=3 #593A=1 #593B=2
PAT [Heat] total=2 #593B=2
PAT [rejected by song protection] total=0
PAT [retrying (] total=1 #593B=1
PAT [正在添加] total=8 #593A=6 #593B=2
PAT [Clicked next button] total=4 #593A=3 #593B=1
PAT [chat_backfill] total=268 #593A=134 #593B=134
PAT [_scan_missed_history] total=134 #593A=67 #593B=67
PAT [Application stopped] total=1 #593A=1
PAT [logger 设置完成] total=2 #593B=2
PAT [开始主监控循环] total=1 #593B=1
PAT [toggle_paused] total=10 #593A=4 #593B=6
PAT [paused by !stop] total=5 #593A=2 #593B=3
PAT [Entering console mode] total=1 #593A=1
PAT [Stopping the monitoring] total=1 #593A=1
PAT [Room verified] total=1 #593B=1
PAT [Online users count mismatch] total=14 #593A=4 #593B=10
PAT [room_name_in_dialog] total=26 #593A=10 #593B=16
PAT [play_mode_key] total=1 #593B=1
PAT [_read_playlist_items:87] total=0
PAT [confirm_seat:653] total=0
PAT [_init_driver] total=0
PAT [Service unavailable] total=0
PAT [retry in] total=0
PAT [Playback started] total=26 #593A=11 #593B=15
PAT [Own message skipped] total=107 #593A=51 #593B=56
PAT [Failed to seat owner] total=1 #593B=1
PAT [InvalidElementStateException] total=3 #593B=3
PAT [StaleElementReferenceException] total=4 #593A=1 #593B=3
PAT [Traceback] total=6 #593A=1 #593B=5
PAT [userRoot] total=2 #593A=1 #593B=1
PAT [dispatch_intake:407] total=3 #593A=1 #593B=2
```

**全部 W/E 记录核对**：16 个 n≥2 签名合计 101 条 + 19 条 n=1（§2.2）= **120 条**，与 BUILD_STATS #593A W49+E2=51、#593B W59+E10=69（合计 W=108 + E=12=120）一致【已证实】。

**Traceback 记录（6 条 = 6 个记录）异常类型定名**：

| 时间 | 归属 | 签名 | 异常类型 / 证据 |
|---|---|---|---|
| 12-15 23:26:48 | #593A | `check_seats_on_entry:1129 - Error checking seats: Traceback` | `StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore` |
| 12-15 23:52:51 | #593B | `_perform_swipe:286 - Error performing swipe: Traceback` | `InvalidElementStateException: Unable to perform W3C actions...` |
| 12-15 23:52:51 | #593B | `_perform_swipe:286 - Error performing swipe: Traceback` | 同上 |
| 12-15 23:52:52 | #593B | `_perform_swipe:286 - Error performing swipe: Traceback` | 同上 |
| 12-16 00:07:32 | #593B | `expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback` | `StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore` |
| 12-16 00:12:31 | #593B | `click_element_at:148 - Error clicking element: Traceback` | `StaleElementReferenceException: The element 'By.id: cn.soulapp.android:id/webview_soul' does not exist in DOM anymore` |

（另：00:13:06 `get_element_text:290` W 记录内含 Appium `Stacktrace: io.appium.uiautomator2.common.exceptions.StaleElementReferenceException ... '每日0点清零'`，因文本无 `Traceback` 未计入 Traceback 计数，属 W 记录。）

### 2.2.2 事件上下文与新增观察

- **清晨交互簇（12-16 07:24–09:40，#593B，run42 结束后新增）**：用户/房管在房内发送指令触发座位检查、房管邀请、点歌、送礼等流程：
  - `07:24:38–07:24:52`：`check_user_specific_seat`（seat 10 for 𝐎𝐫𝐞𝐨.！🍪）→ `_handle_occupied_seat: No occupant for seat 10` → `handle: Failed to find greet button` → 用户指令 `recommend`/`admin`（Invited 𝐎𝐫𝐞𝐨.！🍪 as administrator）→ `close_button_1` 未找到后改用 `close_button` 成功收起资料卡。
  - `08:11:06–08:11:27`：seat 10 for Macaron → 同型瞬态 + `close_button_1` ×2。
  - `08:40:36–08:40:48`：seat 10 for 𝐎𝐫𝐞𝐨.！🍪 → 同型瞬态。
  - `09:18:10–09:19:24`：seat 9 for Chainer/𝐎𝐫𝐞𝐨.！🍪 → `No occupant for seat 9` ×2、`greet` 失败、`close_button_1`、`ensure_chat_window_closed` 兜底（press_back 成功）。
  - `09:25:48–09:26:07`：`sweep:518 达到最大滑动次数` ×2（chat_backfill 锁内，随后聊天窗正常关闭）。
  - `09:40:26`：聊天窗关闭兜底 W 对（press_back 成功）。
  - 全部由用户消息/命令/送礼/房管邀请事件驱动；无固定间隔、无整点重复（§2.3）。
- **09:01:31 输入框瞬态**：`send_message:174 - cannot find input box, might be in chat screen` E + `wait_for_element_clickable:119 - Stale element reference for input_box` W，成对；随后流程恢复；单次。
- **09:23:00 `lyrics` 命令重试（`retrying (` 唯一命中）**：`Lyrics lookup failed: No lyrics found for "爱爱爱 方大同 爱爱爱"` → `Command 'lyrics' failed on first attempt ..., retrying (1/1)...` → 09:23:01 使用当前歌曲信息作为查询 → 09:23:14 `Lyrics found: query=爱爱爱 方大同 爱爱爱, characters=409` → 09:23:19 发送歌词消息成功。**这是原唱歌词查询失败后自愈的命令重试，不是 P4 歌单保护分支**；`rejected by song protection`=0。
- **09:05:49–09:06:05 真实 `/skip` 样本**：main log `09:05:50 Entered message: [09:05:49] skip ... @Oreo` → 09:05:51 `command:skip` → 09:05:52 `Skipped Intro - Origine by B1A4 (비원에이포)` → 09:05:54 回复消息；09:06:05 `Next Queue emptied`；chat.log 落盘 09:05:56（落盘时刻，不代表发送延迟）。单次成功。
- **其余 12-15 白天/晚间事件** 与 run42 记录同型（见 12-15 14:09–17:00 聊天窗关闭兜底、15:36–17:26 greet/close_button、20:19–23:37 座位/抽屉/专注人数/`check_seats_on_entry` Traceback、23:42–23:52 操作员 `!stop` 与建新房落座失败、00:04–00:16 进房/命令/`/pack` 簇、00:51 聊天窗关闭 W 对）。本轮 24h 窗口向后滚 5h 后这些事件仍全部在窗口内；00:51 之后至 07:24 之前无同型事件。

### 2.3 周期性 WARNING 判定（本轮最重要判定项）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #593 是否存在周期性 WARNING | **否【已证实】** | #593 全段 W=108 / E=12 / TB=6；W/E 为事件驱动瞬态与人工操作/用户交互触发；同签名最多 19 次（聊天窗关闭成对 W，新增清晨 8 次），相邻间隔 161s–28250s（7h50m50s）不固定；`_handle_occupied_seat` 13 次间隔 59s–26406s；`react_to_page` 8 次全部在 20:19–00:16 交互簇；`verify_focus_consistency` 3 次间隔 48s/511s；`_perform_swipe` 3 次为 23:52:51–52 的 1 秒内突发（0s/1s）；`sweep` 5 次间隔 19s–33172s；无整点重复。 |
| 全窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | 窗口内全部 W/E 均属 #593，已逐签名给出间隔序列（§2.2），无固定间隔、无整点重复；历史构建 0 条。 |
| 整点 Timer `playlist` 是否产生 WARNING | **否** | #593 整点 Timer 播放（12-15 11:00–14:00、12-16 00:00–10:00；14:00 为预设定时 `/radio`）全部成功；`rejected by song protection`=0、`retry in`=0、`Service unavailable`=0。 |
| 聊天窗关闭兜底 W 对趋势（run40/run41/run42 观察项） | **净增 6 次（19 次），仍非周期【已证实】** | #593A 10 次（14:09:19、14:39:50、15:37:27、15:40:08、15:50:08、16:24:44、16:27:28、16:42:16、16:52:59、17:00:34）+ #593B 9 次（00:51:24、07:25:14、08:12:27、08:41:16、08:58:33、09:12:21、09:19:23、09:25:51、09:40:26）；较 run42 窗口（13 次）滚出 08:26/09:32 两次、新增 07:25–09:40 八次，净增 6；间隔 875,388,422,828,1037,1729,2833,23630,28250 等不固定；由 `delta.missed` 补漏扫描/用户消息事件触发（非定时/轮询）。观察项维持。 |
| 新会话簇 `verify_focus_consistency` W×3 | **非周期【已证实】** | 23:27:42、23:28:30（+48s）、23:37:01（+511s）；由座位变化/专注人数背离触发；源码 `ledger.py:582-619` 在重扫指纹一致时主动停止重扫并等待新信息；事件驱动、观察。 |
| 凌晨/清晨 `_handle_occupied_seat` + `greet`/`close_button_1` W 簇 | **非周期【已证实】** | 07:24:40、08:11:08、08:40:38、09:18:12、09:19:11（间隔 2788s/1770s/2254s/59s）；由用户指令 `seat`/`gift`/`next` 触发的 `check_user_specific_seat` 与房管邀请流程带来；事件驱动，观察。 |
| 成簇 Traceback ×5（#593B） | **非周期【已证实】** | 23:52:51/51/52 `_perform_swipe` ×3（操作员 `!stop` 暂停 + 建新房，0s/1s 突发）；00:07:32 `expand_rescan_and_collapse`（操作员 `!stop` 暂停恰逢座位面板重扫，单次）；00:12:31 `click_element_at`（notice 更新 stale，单次、重试成功）；与 run42 同一批。 |
| P4 / AC-PROD 状态 | **仍未验证（未命中拒绝窗口）** | 全窗口 `rejected by song protection`=0、`retry in`=0；`retrying (`=1 为 lyrics 命令自愈重试；无假 W 只能作旁证，拒绝分支未触发。 |

### 2.4 停机时间线与 24h 可用性

窗口 `12-15 10:08:13 → 12-16 10:08:13`（86400s）内的服务中断：

| # | 起（最后记录/stop） | 止（logger 设置完成/首记录） | 窗内时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-15 23:50:25 | 23:52:18 | **113s** | **人工控制台停止/手动重启**（`/end` 结束派对 → 控制台 Ctrl+C → 23:52:05 手动 `bash ./run.sh`） | 23:50:17 `console message added to queue: /end`；23:50:18 `Silent command suppressed screen message: ... end ...`；23:50:25 `Entering console mode` / `Stopping the monitoring...` / `stop:407 Application stopped`；`ps` 新 `bash ./run.sh` 起始 `Tue Dec 15 23:52:05 2026`；23:52:18 `logger 设置完成`×2 + `开始主监控循环`；23:53:07 `Room verified at room_id_event: FM15321640` |

- 分类合计（窗内）：**P2 = 0s**（`_init_driver`=0、`Service unavailable`=0、Appium PID 未变）；**人工控制台停止/重启 = 113s**；无构建切换/部署（窗口起点 #593A 已于 06:02:28 启动）。
- **全部服务中断 = 113s ≈ 1m53s（占 24h 0.1308%）→ 可用性 ≈ 99.87%**（窗内在线上 86,400−113 = 86,287s ≈ 23h58m07s）。
- **严格停机口径**（相邻记录 >300s 且区间含 `Application stopped` 与下一次 `logger 设置完成`，按窗内重叠截断）：**0 段 0s → 可用性 100.00%**（唯一次中断 113s < 300s）。若要求两个标记都落在窗口内：同样 **0s → 100.00%**。
- **`!stop` 暂停（进程存活，不计停机）**：窗口内共 **722s**，全在 #593：
  - #593A：`23:41:02–23:41:20`（18s）、`23:42:06–23:49:46`（460s），合计 478s；
  - #593B：`23:52:48–23:53:04`（16s，导致 `confirm_seat` 失败）、`00:07:28–00:08:32`（64s）、`00:08:48–00:11:32`（164s），合计 244s。
- 大于 300s 的非停机静默间隔：共 **32 处**（`GAP_COUNT=32`），最大 1357s（`12-15 12:25:08→12:47:45`，`All avatars offline for '晓风叙雨'` → `Focus count updated: 4 -> 3`），其次 835s（02:32:08→02:46:03）、803s（02:46:39→03:00:02）、678s（12:48:43→13:00:01）、539s（02:23:09→02:32:08）、460s（23:42:06→23:49:46，`!stop` 暂停）；全部为业务空闲/暂停，无 `Application stopped`、不计停机。
- 对比 run42（窗口 `12-15 05:07:18→12-16 05:07:18`，137s，≈99.84%）：窗口前移 5h 后，`06:02` 部署切换 24s 滚出，`23:50` 人工停止/重启 113s 保留 → 合计 113s → **99.87%**。当前构建 #593 自 06:02:28 起连续运行（跨两段进程：23:52:18 重启后至今无 `Application stopped`）。
- 备注：窗口起点 `10:08:13` 处于 #593A 段内（06:02:28 起）；#593B 在窗口终点后继续运行（复检 10:18:18 仍健康）。

### 2.5 复检窗口外观察（`12-16 10:08:13 → 10:18:18`，不计入 24h 统计）

- 窗口终点 10:08:13 之后至复检快照（10:18:18）主日志新增 **112 条**，W/E/TB = **0**；chat.log 新增 **13 条**，W/E/TB = **0**：

```text
=== OUT UShareIPlay.log total=112 D=60 I=51 W=0 E=0 C=1 TB=0 first=12-16 10:08:14 last=12-16 10:16:26 ===
=== OUT chat.log total=13 D=0 I=12 W=0 E=0 C=1 TB=0 first=12-16 10:10:54 last=12-16 10:18:19 ===
```

- 主日志窗外内容摘要：10:08:14 `send_playing_message`；10:09:23–10:10:12 在线用户刷新/`User entered: 上帝独享世界`（8→9）/座位自动邀请（`上帝独享世界 已在座`）；10:10–10:16 座位面板与在线用户维护；10:15:54 用户 Tate 说 `@我 下一首播放 山下達郎 的 Hey There Lonely Girl` → 10:16:13 `Clicked next button` / `Next Queue started by: Tate`（`command:next`）→ 10:16:15 `Added Hey There Lonely Girl ... to playlist @Tate` → 10:16:24 关闭聊天窗（click outside 成功）→ 10:16:26 `send_playing_message: Hidden "Leave The Door Open ..."`。
- chat.log 窗外 13 条：10:10:54 礼物/系统消息，10:15:54 `[C] souler[Tate]说：@我 下一首播放 山下達郎 的 Hey There Lonely Girl`，10:16:17 用户/回复，10:16:24 `souler[𝐎𝐫𝐞𝐨.！🍪]送给上帝独享世界` 等；全为正常交互。
- **本轮窗外新增 W/E/TB：无（0 条）**；无 `Application stopped`、无新时事件；不改变本轮窗口统计/周期性判定；下一轮关注点为空（仅保持心跳观察）。窗外 10:16:13 的 `:next` 样本不计入 24h 窗口统计（如协调者需要，可作为下一轮 #587 样本候选）。

---

## 3. 当前构建 #593 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | #593A 窗口起点前已运行（06:02:28 起），在窗口内连续运行至 23:50:25（期间无重启）；#593B 自 23:52:18 连续运行至 10:08:13（复检 10:18:18 仍健康）；当前进程无 `Application stopped`；窗口内 `logger 设置完成`=2、`开始主监控循环`=1 均对应 23:52:18 启动；健康报告 Appium 200/ready、adb 两台 device | 通过 |
| **P4 / AC-PROD** | 全窗口 `rejected by song protection`=0、`retrying (`=1（lyrics 命令 1/1 重试后成功）、`retry in`=0、`Service unavailable`=0；#593 整点 Timer playlist/radio 全部成功（12-15 11:00–13:00 playlist、14:00 radio；12-16 00:00–10:00 playlist）；无假 W | 无假 W；拒绝分支未触发 → **仍未验证** |
| **#592/#593 回归** | 见 §3.1：HEAD `e7017793` 部署；#593 `chat_backfill`=134 对、`_scan_missed_history`=134，窗口内锁内 43 条 W/E（13 对聊天窗关闭 W 对 + 5 条 sweep W）且锁内 Traceback=0；**命中 2 次生产热力贡献样本**（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次接收/处理/感谢、与 chat 数值一致）；16:54:07 / 09:24:12 / 09:33:07 房主礼物单次处理 | 无回退证据；命中 2 次生产热力贡献样本（均单次、数值一致）；脚本化 AC-E2E 仍未做 |
| **#589 回归** | 见 §3.2：全窗口 `Heat contribution received`=2（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次）、`GIFT_RECEIVE`=0；5 个礼物/热力事件均单次 dispatch/处理/感谢；无同批重复 dispatch | 无回退证据；命中 2 次真实热力贡献事件（单次派发/处理/感谢） |
| **#587 回归 / 命令确认顺序** | 见 §3.3：#593 四次 `正在添加…` 均先于 `Clicked next button` 13–23s（#593A 3 次、#593B 1 次新增） | 未回退（当前构建 4 次真机样本正序通过） |
| 错误面 | #593 W=108 / E=12 / TB=6；全为事件驱动或人工操作触发（12-15 12:02/14:09–17:00/15:36/16:24/17:26 既有事件；20:19–23:37 座位/座位解释/专注人数/抽屉/stale 事件；23:26:48 `check_seats_on_entry` stale Traceback；23:52:51–52 操作员 `!stop` 暂停期间 3 次 `_perform_swipe` Traceback 与 `confirm_seat`/房主落座失败；00:04–00:16 用户进房/命令/`!stop` 暂停/`/pack` 福袋簇；00:51:24 聊天窗关闭 W 对；07:24–09:40 清晨用户指令/座位检查/房管邀请/点歌/送礼簇；09:01 输入框瞬态、09:23 lyrics 自愈重试）；无周期性签名（§2.3） | 通过（观察） |
| P3 在线人数不一致 | `Online users count mismatch` 窗口内 #593=14（#593A 4 + #593B 10），check2 级别检查全 D；窗口内仅当前构建有 | 保持观察（逐条核级别为 D） |
| run24 `room_name_in_dialog` | 窗口内 26 条（#593A 10 + #593B 16）全 D 级；check2 全文件级别 `{'D': 36}` | 通过（保持 D 级） |
| `play_mode_key` | 窗口内 #593B 1 条 `[I]note_play_mode:47 - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`（23:55:36；全文件另 1 条 07:00:26 在窗口起点前），无 drift 告警 | 通过 |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 房间校验/重建 | #593A 的 startup `Room verified` 在窗口起点前 06:02:28；#593B `try_enter_existing_party 派对关闭了` → `create_party_flow` 成功 → `verify_current_room` 23:53:07 FM15321640 | 事件驱动、成功重建（观察） |
| 座位瞬态 | #593 `No occupant for seat N` 13 次 + 09:18/09:19 早晨簇；23:26–23:29 Joyer 进房事件伴随 `check_seats_on_entry` Traceback、`apply_probe_result` W×2、`verify_focus_consistency` W×3、随后 23:29:00 找到 seat 9 自愈；00:04:34 `No occupant for seat 9` 后 00:04:46 找到 seat 9 自愈；00:05:03 `_dismiss_card`/`input_box_entry` W + `send_message` E 后消息流程恢复；09:01:31 输入框 stale 后恢复 | 事件驱动、观察项 |
| Traceback 总结 | 6 条记录（与 run42 同批）：23:26:48 `check_seats_on_entry` StaleElementReferenceException `userRoot`（A）；23:52:51–52 `_perform_swipe` InvalidElementStateException ×3（B，`!stop` 暂停+建新房）；00:07:32 `expand_rescan_and_collapse` StaleElementReferenceException `userRoot`（B，`!stop` 暂停恰逢座位重扫）；00:12:31 `click_element_at` StaleElementReferenceException `webview_soul`（B，notice 更新，重试成功）；窗口后段（00:13–10:08）无新增 Traceback | 事件驱动、已自愈/已越过（观察） |
| 新增观察：`00:05:29` / `09:31:39` 热力贡献样本 | 00:05:29 IFF +4995 heat（单次 dispatch、单次 `handle_gift_receive`、感谢消息 1 条 00:05:36）；09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat（单次 dispatch、处理一次、感谢 1 条 09:31:49）；chat.log 同秒各 1 条 `恭喜…贡献出…热力值` + 1 条 `souler[…]送给…` | 2 次生产热力贡献样本，单次正常（详见 §3.1/§3.2） |
| 新增观察：`09:24:12` / `09:33:07` 房主礼物事件 | `Gift received from user '蛋蛋' (sent to room_owner 'Joyer')`、`Gift received from user '𝐎𝐫𝐞𝐨.！🍪' (sent to room_owner 'Joyer')`，各单次；`handle_gift_receive` 各一次；chat 对应 `[C] souler[…]送给Joyer` 各 1 条 | 单次正常（非热力贡献事件） |
| 新增观察：`09:23:00` lyrics 重试 | `retrying (` 唯一命中；首次 `No lyrics found` E → 重试 1/1 → 09:23:14 `Lyrics found ... characters=409` → 09:23:19 发送成功 | 自愈，非问题（非 P4） |
| 新增观察：`09:05:49` 真实 `/skip` | 输入消息 09:05:50 → `command:skip` 09:05:51 → `Skipped Intro - Origine by B1A4` 09:05:52 → 回复 09:05:54；单次成功 | 正常（soak `/skip` 样本观察） |

### 3.1 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **代码/部署状态【已证实】**：
  - 远端 `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`，`git log -1 --oneline` = `e7017793 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`；分支 `main`；该提交为 run37 部署版本，本轮窗口内未变（本地 `origin/main` 仅多 11 个 docs 提交，见健康报告 §0.1）。
  - 本窗口内 #593 两段进程均为同一 HEAD；#593A 窗口起点前已运行，#593B 是 23:52:05 手动 `run.sh` 重启（非新版本部署，HEAD 未变）。
- **当前构建生产路径观测【已证实】**：
  - #593 `chat_backfill` 共 268 行 = **134 对** acquire/release（#593A 67 对、#593B 67 对；两文件 acquire=release 计数平衡）；`_scan_missed_history:610` = 134 条（#593A 67 + #593B 67）。134 次扫描的 `last_chat=…` 均正常解析，覆盖普通聊天/进房/指令/系统公告/礼物聊天行。
  - 锁内 W/E（`/tmp/run42_check2.py` 按整文件统计，本轮复核输出 `/tmp/run43_check2.out`）：#593A 26 条 = 12 对聊天窗关闭 W（24 条）+ 2 条 `sweep:518` W（22:39:38、23:35:16）；#593B 21 条 = 9 对聊天窗关闭 W（18 条）+ 3 条 `sweep:518` W（00:12:56、09:25:48、09:26:07）；**#593A/#593B 锁内 Traceback 均 = 0**。注：#593A 整文件含 2 对窗口起点前的聊天窗关闭 W（08:26、09:32）；**窗口内**锁内 W/E = #593A 22 条（10 对=20 条 + 2 sweep）+ #593B 21 条 = **43 条**。全部 12 条 E 均不在此路径；`Own message skipped` #593=107（#593A 51 + #593B 56；正常抑制）。
  - 窗口内 `chat_backfill` 无 `_scan_missed_history`/render/gesture 级 Traceback；#592 修复路径运行正常。
- **生产热力贡献样本（本轮 2 次，严格核对）**：
  1. `12-16 00:05:29`（#593B）：`dispatch_intake:403 - Heat contribution received from user 'IFF': +4995 heat` → `handle_gift_receive:482 - User 'IFF' status after gift/heat processing: level=L5, cumulative_heat=4995` → `handle_gift_receive:489 - Enqueued thank-you message '@IFF 谢谢' to MessageQueue`；chat.log 同秒仅 1 条 `[C] 恭喜IFF在此房间贡献出4995热力值` + 1 条 `[I] souler[IFF]送给Outlier`；chat.log 00:06:47 出现 1 条 `souler[Joyer]说：@IFF 谢谢`（chat 落盘时刻，仅作单次感谢佐证）。
  2. `12-16 09:31:39`（#593B）：`dispatch_intake:403 - Heat contribution received from user '𝐎𝐫𝐞𝐨.！🍪': +1314 heat` → `handle_gift_receive:482 - User '不约儿童~𝓨o🐏🐏' status after gift/heat processing: level=L22, cumulative_heat=5581422`（前值 5580108 见 16:54:07，+1314 数值一致）→ `handle_gift_receive:489 - Enqueued thank-you message '@𝐎𝐫𝐞𝐨.！🍪 谢谢' to MessageQueue`；chat.log 同秒仅 1 条 `[C] 恭喜𝐎𝐫𝐞𝐨.！🍪在此房间贡献出1314热力值` + 1 条 `[I] souler[𝐎𝐫𝐞𝐨.！🍪]送给Macaron`；chat.log 09:31:49 出现 1 条 `souler[Joyer]说：@𝐎𝐫𝐞𝐨.！🍪 谢谢`。
  - 两样本 `Heat contribution received` 均为单次、无重复 dispatch/重复感谢；数值与 chat 完全一致；发生在 `chat_backfill` 扫描流程附近（锁配对平衡、锁内 Traceback=0）。
  - 结论：2 个生产样本未见 #592 的「尾部重复文本误删 → 热力少记」现象（数值一致）也未见 #589 方向重复计数（单次）；但日志无法证明当时 DOM 是否真的出现尾部重叠，脚本化 AC-E2E 仍未做。
- **另 3 次房主礼物（严格区分）**：16:54:07（`𝐎𝐫𝐞𝐨.！🍪`→房主 Joyer，cumulative_heat=5580108）、09:24:12（`蛋蛋`→房主 Joyer，cumulative_heat=0）、09:33:07（`𝐎𝐫𝐞𝐨.！🍪`→房主 Joyer，cumulative_heat 维持 5581422 不变）均走 heat_value=0 的房主礼物分支（`record_owner_gift`），`Heat contribution received`=0、`GIFT_RECEIVE`=0；chat 对应 `[C] souler[…]送给Joyer` 仅 1 条；`handle_gift_receive` 各处理一次、感谢消息各入队 1 条。
- **结论：134 次补漏扫描路径观测无异常/Traceback，未见 #592 修复回退；命中 2 次生产热力贡献样本且均单次/数值一致；#592 原 AC-E2E 场景（尾部重叠物理行条件）仍需脚本化补验。**

### 3.2 #589 复核（2 次真实热力贡献样本，均单次）

- 窗口内全部 `Heat contribution received` = **2**（#593B 00:05:29 IFF +4995 heat；#593B 09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat）；`GIFT_RECEIVE`=0；`handle_gift_receive`=10 行（= 5 个事件各 2 行：16:54:07 房主礼物、00:05:29 IFF 热力贡献、09:24:12 蛋蛋房主礼物、09:31:39 𝐎𝐫𝐞𝐨.！🍪 热力贡献、09:33:07 𝐎𝐫𝐞𝐨.！🍪 房主礼物）；`cumulative_heat`=5（每事件 1 行）；`dispatch_intake:407 Gift received from user`=3；`dispatch_intake:403 Heat contribution received`=2。
- 当前构建 #593 两个热力贡献事件（同上）：同批 backfill 只派发 1 次、处理 1 次、感谢 1 条；chat.log 同秒 `恭喜…贡献出…热力值` 与 `送给…` 各 1 条，无重复 `Heat contribution received`/重复感谢。
- 3 次房主礼物为 heat_value=0（单次处理），不能作为 #589 热力贡献去重样本，但同样单次处理、无重复。
- **结论：未见 #589 回退；本轮命中 2 次真实热力贡献礼物事件，均单次派发/处理/感谢；样本量仍有限，建议保留观察并等待更多样本/脚本化 AC-E2E。**

### 3.3 #587 复核（未回退，当前构建窗口内 4 次样本正序）

#593 当前构建窗口内 4 次 `:next` 受理确认均先于 `Clicked next button`【已证实】：

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---|
| 12-15 10:45:00 `Down In Flames AJ Mitchell @Tate` | 10:45:13 | 13s |
| 12-15 11:16:25 `A Way Lotte Kestner @Tate` | 11:16:40 | 15s |
| 12-15 16:03:00 `花洒 @蛋蛋` | 16:03:23 | 23s |
| 12-16 09:04:56 `Hate That I Love You (粤语) @𝐎𝐫𝐞𝐨.！🍪` | 09:05:13 | 17s |

- 当前构建 `Clicked next button` 总计 4 次（#593A 3、#593B 1）、`正在添加` 受理消息 8 条（4 条 `Entered message (attempt 1)` + 4 条 `Own message skipped`）；四次均单次点击、无同批重复执行。窗口起点前 #593A 的 09:40:28、09:49:23 两次（run42 报告记录）已滚出窗口，不计入。
- 窗外 10:16:13 新增 1 次 `:next` 样本（`Clicked next button` / `Next Queue started by: Tate`），不计入窗口统计。
- **结论：#587 未回退，当前构建窗口内 4 次真机样本全部正序通过（13–23s）。**

### 3.4 P4 / AC-PROD 复核

- 全窗口 `rejected by song protection`=0、`retry in`=0、`Service unavailable`=0；`retrying (`=1 仅 09:23:00 `lyrics` 命令首次查词失败后 `retrying (1/1)`，09:23:14 成功返回歌词。
- Timer 播放全部成功：`#593A` 12-15 11:00:44、12:00:55、13:00:50 playlist Timer；14:00:23 `radio` Timer；`#593B` 00:00:41、01:00:58、02:00:44、03:01:04、04:00:44、05:00:41、06:00:42、07:00:42、08:00:39、09:00:46、10:00:43 playlist Timer；其余 `Playback started` 为用户点歌/歌单（如 09:01:26、09:06:37、09:22:12 等）。
- **结论：拒绝分支未触发，P4 / AC-PROD 仍未验证；无回退证据（无假 W 只能作旁证）。**

---

## 4. issue 巡检结果（只读）

### 4.1 过程与账号

- 复核时间：**2026-12-16 10:11 CST**（本地 `date` 输出）。
- `gh api user --jq .login` → `forchain`；`git remote get-url origin` → `https://github.com/forchain/UShareIPlay` → **账号与 `origin` 用户名一致，本轮未切换账号**。
- 执行命令（原文）：

```text
date
gh api user --jq .login
gh issue list --repo forchain/UShareIPlay --state open --assignee forchain --label ready-for-agent --json number,title,labels,assignees,createdAt
gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels,assignees
git remote get-url origin
```

### 4.2 查询结果【已证实】

| 查询 | 结果 |
|---|---|
| `gh issue list --repo forchain/UShareIPlay --state open --assignee forchain --label ready-for-agent --json number,title,labels,assignees,createdAt` | **`[]`** |
| `gh issue list --repo forchain/UShareIPlay --state open --json number,title,labels,assignees` | **`[]`** |
| `gh api user --jq .login` | `forchain` |

### 4.3 结论

- **本轮没有 open + `ready-for-agent` + assignee=`forchain` 的 issue；仓库当前没有任何 open issue。**
- **本轮开发计划：无**（无分配给 forchain 且标签 `ready-for-agent` 的 open issue）。
- 本轮**未创建、未关闭、未修改任何 issue**，未切换 `gh` 账号。

---

## 5. 上一轮遗留观察项与当前构建新观察项

| 编号 | 项 | 本轮结论与证据 | 是否进入修复链 |
|---|---|---|---|
| **#592/#593** | 快照重叠物理行身份消歧（run37 修复） | **已部署（e7017793）；当前构建两段 134 对补漏扫描锁配对平衡、锁内 Traceback=0；命中 2 次生产热力贡献样本（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次、数值与 chat 一致）；脚本化 AC-E2E 仍未做 | 否（已修，回归观察） |
| **#589** | GIFT_RECEIVE 同批 backfill 重复 dispatch | **无回退证据；命中 2 次真实热力贡献事件**（00:05:29 +4995、09:31:39 +1314；均单次派发/处理/感谢；chat 同秒各 1 条）；建议继续观察 | 否（已修，回归观察） |
| AC-PROD / P4 | #585 非歌单拥有者 + Timer 整点 playlist 拒绝窗口 | **仍未验证**：窗口 `rejected by song protection`=0、`retry in`=0；`retrying (`=1 为 lyrics 自愈；当前构建整点 Timer 全部成功（12-15 11:00–14:00、12-16 00:00–10:00） | 否（验证项） |
| P2 | Note9 `adbExec`/`getprop` 60s 超时 → Appium 退出 | **窗口内 0 段 P2**；`_init_driver`=0、`Service unavailable`=0；窗口内 Appium 无重启（PID 1871612/1871615 未变） | 否（本轮无 P2；N2 运维风险仍在） |
| #587 回归 | 受理确认先于 `play_next`（命令确认顺序） | **【已证实】未回退**：#593 窗口内 4 次正序 13–23s（§3.3） | 否 |
| `:next` 同批重复执行 | run36 §5 `21:14:50/52` 同命令执行两次 | **当前构建未复现**：#593 窗口内 4 次 `:next` 均单次执行、`Clicked next button`=4 与受理 4 次一致；根因仍未确认 | 否（观察/待 triage） |
| AC-E2E 真机 | #589/#592 真机热力贡献礼物会话验证 | **本轮生产命中 2 次热力贡献事件**（00:05:29 IFF +4995、09:31:39 +1314，均单次/数值一致），但不等于脚本化 AC-E2E；脚本化复测仍未做；建议下一轮关注是否继续出现 | 否（验证项） |
| N4 | Appium 失效重试只写 stdout、停机日志静默 | 窗口内 `Service unavailable`=0、`_init_driver`=0；`retry in`=0；P2 本窗无样本 | 否（观察） |
| O15 | P2 后密集重试 | 窗口内无 P2，`_init_driver`=0 | 否（观察） |
| O16 | Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal；沿用观察 | 否（观察） |
| O17 | `C-c` 卡 `threading._shutdown` | 23:50:25 的 Ctrl+C 经 `Entering console mode`→`Stopping the monitoring...`→`Application stopped` 正常退出，未出现卡死/挂起日志；窗口内无新卡死样本 | 否（观察） |
| N2 | 无守护（systemd/crontab） | 未复查；23:52:05 重启为人工操作；沿用运维风险 | 否（观察） |
| 新观察 A | #593A/B 座位/抽屉/座卡/stale 瞬态 | `No occupant` #593=13、`close_button_1` 11、`_toggle 展开` 2、`_toggle 收起` 2、`react_to_page` 8、`drawer_session` scrape 2（+admin 等 n=1 5 条）、`soul_webview` stale 2、greet 6、`_dismiss_card` 2、`input_box_entry` W + `send_message` E 2 对；均事件驱动、自愈；无固定间隔 | 否（观察） |
| 新观察 B | `verify_focus_consistency` W×3（#593A 23:27:42、23:28:30、23:37:01） | 专注人数 5 vs 已落座 4；重扫指纹一致后按设计停止重扫等待新信息；间隔 48s/511s 不规则；非周期 | 否（观察） |
| 新观察 C | #593A 23:26:48 `check_seats_on_entry` E Traceback（StaleElementReferenceException `userRoot`） | Joyer 进房触发座位检查时 `_desk_bounds` 读取 stale；同秒 `drawer_session` W；命令继续、自动续订成功；23:29:00 找到 seat 9 自愈；单次 | 否（观察） |
| 新观察 D | `sweep:518` W×5（22:39:38、23:35:16、00:12:56、09:25:48、09:26:07） | 均在 `chat_backfill` 锁内；`scroll_container_until_element` 达最大滑动次数未找到 `message_content`，随后聊天窗正常关闭；无 Traceback；间隔 3338s/2260s/33172s/19s，事件驱动 | 否（观察） |
| 新观察 E | #593B 23:52:51–52 `_perform_swipe` E Traceback ×3、`confirm_seat` E、`_after_party_created` W | 23:50:25 人工停止、23:52:05 手动重启后建新房；操作员 23:52:48 `!stop` 暂停恰落在落座流程 → `confirm_seat` 被跳过/`Failed to seat owner`；3 次 swipe `InvalidElementStateException` 集中在 1 秒内；23:53:04 恢复；无周期性；单次事件 | 否（观察/风险：暂停会打断房主落座且不重试） |
| 新观察 F | #593B 23:53:17 `soul_webview` stale W、23:55:14 seat 10、23:56:33/41 close_button_1、23:57:53 drawer_session | 新房间 notice 更新/座位/礼物/抽屉事件；均自愈；无重复周期 | 否（观察） |
| 新观察 G | 23:50 `/end` + 23:50:25 人工控制台 Ctrl+C + 23:52:05 手动重启，新建房间 `FM15321640` | `end_party_ui` 结束旧派对；`KeyboardInterrupt` 进入 console 并停止（`Application stopped`）；新房间创建成功、notice 设置成功；非代码故障 | 否（人工操作记录） |
| 新观察 H | 00:05:29 / 09:31:39 生产热力贡献样本（2 次） | 见 §3.1/§3.2；均单次、数值一致；#589/#592 正向生产观察 | 否（正常样本；#589/#592 回归正向证据） |
| 新观察 I | #593B 00:04:22–00:16:31 用户进房/命令/`!stop`/`/pack` 事件簇 | 同 run42 §5 新观察 J（00:04–00:16 进房、`!stop` 暂停、`/pack`、`expand_rescan_and_collapse` Traceback、`click_element_at` Traceback、`get_element_text` stale、`lucky_bag_entry`、`avatar_card` E 等）；本轮窗口后移仍包含，无新增同型事件；事件驱动 | 否（观察/风险：`!stop` 暂停期间 UI 操作被打断且不重试） |
| 新观察 J | #593B 00:51:24 聊天窗关闭 W 对 | `chat_backfill` 锁内；`press_back` 成功（attempt 1）；为 19 对之一，非周期 | 否（观察） |
| **新观察 K（本轮新增）** | **12-16 07:24–09:40 清晨用户交互簇（#593B）** | 07:24/08:11/08:40/09:18–09:19 `_handle_occupied_seat` seat 10/9 + `greet` 失败 + `close_button_1`（房管邀请流程）；07:25/08:12/08:41/08:58/09:12/09:19/09:25/09:40 聊天窗关闭 W 对；09:25:48/09:26:07 `sweep` W×2；均对应用户指令（seat/recommend/admin/gift/next）与消息事件；间隔不规则、无周期 | 否（事件驱动、观察） |
| **新观察 L（本轮新增）** | **09:01:31 输入框 stale E/W 对；09:23:00 lyrics 重试 `retrying (`=1** | 09:01:31 `send_message:174 cannot find input box, might be in chat screen` + `wait_for_element_clickable:119 Stale input_box`；09:23:00 `Lyrics lookup failed: No lyrics found` + `retrying (1/1)` → 09:23:14 `Lyrics found ... characters=409` 成功；均单次/自愈；非 P4 | 否（观察） |
| **新观察 M（本轮新增）** | **09:05:49 真实 `/skip` 命令样本** | `Entered message (attempt 1): [09:05:49] skip ...` 09:05:50 → `skip_song` 09:05:51–52 `Skipped Intro - Origine by B1A4` → 回复 09:05:54；09:06:05 Next Queue emptied；单次成功（soak `/skip` 样本观察） | 否（正常） |
| **新观察 N（本轮新增）** | **09:24:12 / 09:33:07 房主礼物事件（#593B）** | `Gift received from user '蛋蛋'` / `'𝐎𝐫𝐞𝐨.！🍪'`→房主 Joyer，各单次；handle 各一次、感谢各 1 条；cumulative_heat 分别为 0 / 5581422；chat 各 1 条 `[C] souler[…]送给Joyer` | 否（单次正常） |
| 新观察 O | `Online users count mismatch` #593=14 全 D；`room_name_in_dialog` 窗口内 26 全 D；`play_mode_key` 窗口内 #593=1 INFO 自愈 | 级别均为 D/I；check2 全文件级别检查 `Online users count mismatch` D=14、`room_name_in_dialog` D=36、`play_mode_key` INFO×2（1 条窗口前） | 否（保持） |
| 旧观察 P3 / run24 / `play_mode_key` / #576 / #577 | 见上；`_read_playlist_items:87`=0、`confirm_seat:653`=0 | 保持观察 | 否（保持） |
| 杂散文件 | `logs/160` 仍存在（131 B，mtime 2026-12-15 02:25）；`logs/\[W\]` 存在（131 B，mtime 2026-12-14 10:19）；`温莉搜索结果.txt`（56747 B，mtime 09-28 17:14） | 未查看内容、未清理 | 否（观察） |
| 旧聊天日志异常 | `chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30:04） | 按 mtime 应属更早年份历史内容【推断】；已从 24h 统计排除；未修改/未清理 | 否（观察） |

---

## 6. 问题分级清单与「本轮不修」清单

### 6.1 问题分级

**P0/P1（本轮必修代码问题）**
- **无**。当前构建 #593 W=108 / E=12 / TB=6 全部为事件驱动或人工操作/用户交互触发，无周期性 WARNING；无 open ready-for-agent issue；#587/#588/#589/#592/#593 修复无回退证据。

**P2（外部链路/外部设备，非业务代码）**
- **窗口内无 P2**。`_init_driver`=0、`Service unavailable`=0、Appium PID 未变（1871612/1871615，12-14 22:35:47 起）。N2 无守护（未复查）仍是运维风险；窗口内 1 次人工控制台停止/重启（113s）是非代码故障。

**P3（观察 / 建议修 / 待 triage）**
- **`verify_focus_consistency` W×3**（#593A 23:27:42、23:28:30、23:37:01）：专注人数 5 vs 已落座 4，重扫指纹一致后按设计停止重扫；事件驱动、非周期；观察。
- **`check_seats_on_entry` E Traceback ×1**（#593A 23:26:48，StaleElementReferenceException `userRoot`）：单次、命令完成、23:29:00 自愈；观察。
- **`_perform_swipe` E Traceback ×3 + `confirm_seat` E/`_after_party_created` W**（#593B 23:52:51–52）：操作员 `!stop` 暂停与建新房落座流程交叉导致房主落座失败；单次、房间随后正常；观察/风险（暂停后无重试）。
- **`expand_rescan_and_collapse` E Traceback ×1**（#593B 00:07:32，StaleElementReferenceException `userRoot`）：操作员 `!stop` 暂停恰逢座位面板展开重扫；同秒 `_toggle 收起` 失败；恢复后无复发；观察/风险（暂停期间操作打断座位重扫）。
- **`click_element_at` E Traceback ×1**（#593B 00:12:31，StaleElementReferenceException `webview_soul`）：notice 更新流程 stale，00:12:33 重试成功、00:12:35 notice 成功；观察。
- **`get_element_text` W stale ×1**（#593B 00:13:06，xpath `每日0点清零`；含 Appium `Stacktrace:` 但无 `Traceback` 字样）；**`lucky_bag_entry` W ×1**（00:14:25，派对福袋倒计时后按钮消失、放弃领取）；**`avatar_card` E ×1**（00:16:25，Seat 6 点击头像 4.0s 内未打开座卡）；均为单次交互事件；观察。
- **`sweep` W×5**（22:39:38、23:35:16、00:12:56、09:25:48、09:26:07，均在 `chat_backfill` 锁内，随后正常关闭，无 Traceback）；观察。
- **聊天窗关闭兜底 W 对 ×19**（14:09…09:40，较 run42 13 次净增 6 次：滚出 08:26/09:32 两次，新增 07:25–09:40 八次）：间隔不固定、press_back 兜底成功；观察。
- **座位/抽屉/座卡/stale 瞬态**：`No occupant` 13、`close_button_1` 11、`_toggle 展开` 2、`_toggle 收起` 2、`react_to_page` 8、`drawer_session` scrape 2 + admin 等 n=1 5 条、`soul_webview` stale 2、greet 6、`_dismiss_card` 2、`input_box_entry` W + `send_message` E 2 对；均事件驱动、自愈；观察。
- **`:next` 同批重复执行观察**：当前构建窗口内 4 次均单次；根因未确认，待协调者 triage。
- **人工 `/end` + Ctrl+C + 手动重启**（23:50–23:52）：非代码故障；新房间 `FM15321640` 运行正常；计入可用性中断 113s。
- **生产热力贡献样本 ×2（00:05:29、09:31:39）**：均单次、数值一致、感谢各 1 条；非问题（#589/#592 正向生产样本）；观察是否继续命中。
- **09:23:00 lyrics 重试（`retrying (`=1）**：自愈命令重试；非问题。
- **09:05:49 真实 `/skip` 样本**：单次成功；非问题（soak 观察）。
- **窗外观察（10:08:13→10:18:18）**：主日志新增 112 条（W/E/TB=0），chat 新增 13 条（W/E/TB=0）。

**观察项（继承与保持）**

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试仅写 stdout、停机主日志静默 | 窗口内无 P2（`_init_driver`=0、`Service unavailable`=0）；`retry in`=0 | 观察（沿用；未接入 logger） |
| O16 Appium 无独立崩溃日志 | 本轮未复查 `~/.appium`/journal | 沿用观察 |
| O17 SIGINT 卡死 / 退出 | 23:50:25 Ctrl+C 经 console 流程正常退出（无 `threading._shutdown` 卡死日志） | 观察 |
| O15 P2 失败后密集重试 | 窗口内无 P2，`_init_driver`=0 | 观察 |
| N2 无守护 | 未复查；23:52:05 重启为人工操作 | 观察（运维风险） |
| P3 在线人数不一致 | #593 14 条全 D | 保持观察 |
| run24 `room_name_in_dialog` | 窗口内 26 条全 D 级，无 W | 保持 |
| `play_mode_key` | 窗口内仅 1 条 INFO 自愈 `unknown -> random`（23:55:36） | 保持 |
| #576 / #577 | 0 次（`_read_playlist_items:87`=0、`confirm_seat:653`=0） | 保持 |

**已修复保持**
- **#592（PR #593 / e7017793）**：已部署；当前构建两段补漏路径 134 对运行、锁配对平衡、锁内 Traceback=0；命中 2 次生产热力贡献样本且数值一致；未见回退。脚本化 AC-E2E（尾部重叠条件）仍未做。
- **#591 / #589**：修复保持部署；命中 2 次真实热力贡献事件（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次派发/处理/感谢），未见回退；继续观察。
- **#587**：#593 窗口内 4 次实测正序通过（13–23s），未回退。
- **#585 / #584（P4 歌单保护）**：窗口内 `rejected by song protection`=0、`retry in`=0；`retrying (`=1 为 lyrics 自愈；拒绝分支未触发 → **AC-PROD 仍未验证**，无回退证据。

### 6.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 1 段短时服务中断（23:50 人工停止/重启 113s） | **不修代码** | 操作员 `/end` + Ctrl+C + 手动重启（`runtime_loop.py` KeyboardInterrupt 分支）；非业务缺陷 |
| 23:52 `!stop` 暂停导致房主落座失败（`confirm_seat` E）与 3 次 `_perform_swipe` Traceback | **不修（观察/风险）** | 操作员误在落座期间暂停；事件驱动、单次；房间随后验证/notice 成功；若后续反复出现再考虑暂停后重试落座 |
| 00:07:32 `expand_rescan_and_collapse` Traceback + `_toggle 收起` W（`!stop` 暂停恰逢座位重扫） | **不修（观察/风险）** | 操作员 `!stop` 暂停造成界面重绘时重扫中断；单次，恢复后无复发；风险与上条同类（暂停打断 UI 操作） |
| 00:12:31 `click_element_at` Traceback | **不修（观察）** | notice 更新中 stale 元素；同流程 00:12:33 重试成功、00:12:35 notice 成功；自愈 |
| 00:13:06 `get_element_text` W stale、00:14:25 `lucky_bag_entry` W、00:16:25 `avatar_card` E | **不修（观察）** | 均为 `/pack` 福袋/座卡探测等单次交互事件；无重复、无周期 |
| #593A 23:26:48 `check_seats_on_entry` Traceback | **不修（观察）** | 单次 StaleElementReferenceException；命令处理完成、自动续订成功、23:29:00 找到座位；已自愈 |
| `verify_focus_consistency` W×3 | **不修（观察）** | 源码已有防重复展开保护（指纹一致停止重扫）；事件驱动、48s/511s 不规则；非周期 |
| 07:24–09:40 清晨用户交互簇（`No occupant`/`greet`/`close_button_1`/聊天窗 W 对/`sweep`） | **不修（观察）** | 用户命令/消息触发；座位/欢迎/关闭弹窗瞬态均自愈；间隔不规则非周期 |
| 09:01:31 输入框 stale E/W 对、09:23:00 lyrics 重试 | **不修（观察）** | 单次交互瞬态/命令自愈重试（1/1 成功）；非 P4 |
| `sweep` W×5、聊天窗兜底 W 对 ×19、座位/greet/close_button/stale 瞬态 | **不修（观察）** | 事件驱动、自愈、无固定周期 |
| 00:05:29 / 09:31:39 生产热力贡献样本 | **不修（正常样本）** | 均单次派发/处理/感谢，heat 数值一致；是 #589/#592 的正向生产观察 |
| 16:54:07 / 09:24:12 / 09:33:07 房主礼物单次事件 | **不修（观察）** | 单次派发、单次处理、感谢消息一条；无重复或异常 |
| `:next` 同批执行两次 | **本轮不修（观察/待 triage）** | 当前构建未复现（窗口内 4 次均单次）；根因未确认 |
| N4 / O16 / O17 / O15 / N2 | **不修（观察）** | 可观测性/运维健壮性改进，非本轮代码必修 |
| P3 在线人数不一致 / run24 / `play_mode_key` / #576/#577 | **不修（保持）** | 仅 D/I 级或 0 命中 |
| #592/#589 脚本化 AC-E2E、P4/AC-PROD | **不修（验证项）** | 需真实热力贡献样本/拒绝窗口；本轮命中 2 次生产热力贡献样本，P4 仍 0 命中 |
| `chat_2026-07-09_17-30-04.log`、`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt` | **不动（观察）** | 历史文件/未查看内容；按边界不清理 |
| 窗外 10:08:13–10:18:18 新增 112 条主日志/13 条 chat | **不修（无需关注）** | W/E/TB=0，仅正常交互与心跳 |

---

## 7. 修复链判定

### 7.1 判定：**不建议进入修复链（本轮无必修项）**

理由：
1. **无 open 且 `ready-for-agent` 的 issue**：`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent` 返回 `[]`，全部 open issue 亦 `[]`；仓库无待修 issue。
2. **无周期性 WARNING**：当前构建 #593 的 108 W / 12 E / 6 TB 全部为事件驱动、用户交互或人工操作触发；16 个 n≥2 签名间隔均不规则（§2.2、§2.3）；无时间/轮询驱动周期签名。
3. **无代码回归**：#592/#593 补漏路径 134 对运行、锁配对平衡、锁内 Traceback=0；**命中 2 次生产热力贡献样本**（00:05:29 IFF +4995 heat、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314 heat，均单次派发/处理/感谢、数值与 chat 一致），#589/#592 无回退证据；#587 在当前构建窗口内 4 次实测通过；P4 拒绝分支未触发（仍未验证）。
4. **当前构建健康**：Appium 200/ready、adb 双设备在线、进程稳定（两次快照 PID 未变）、主日志持续增长；无恢复动作。窗口内无 P2。
5. **新增 W/E/TB 可解释**：12-16 07:24–09:40 清晨 W/E 均由用户/房管指令/消息触发并自愈；09:01:31 输入框 stale、09:23:00 lyrics 重试均为单次/自愈；00:07:32 / 00:12:31 两次 stale Traceback 与 23:52 操作员 `!stop` 交叉事件为 run42 已记录同批事件；23:50–23:52 停止/重启为人工控制台操作；均不是重复性缺陷。

### 7.2 若协调者仍要求进入修复链

- **无可指定必修范围**（无 issue、无周期性告警、无回归）。
- 可选后续验证/观察（非本轮代码修复）：
  - 继续收集生产热力贡献事件样本，补验 #589 去重与 #592 数值一致性；安排脚本化 #592 AC-E2E（尾部重叠物理行条件）；
  - 等待 P4 拒绝窗口验证 AC-PROD；
  - 下一轮关注：清晨用户指令簇（07:24–09:40）是否在相似时间段规律复现（当前间隔不规则，判非周期）；`avatar_card` E（00:16:25）、`expand_rescan_and_collapse`/`click_element_at` stale Traceback 是否复发；`!stop` 暂停期间触发 UI 操作的风险（暂停后不重试座位重扫/落座）；
  - 聊天窗关闭 W 对趋势（现 19 次，末次 09:40:26）；
  - 运维侧关注 N2 无守护与 Note9 adb 链路（本窗无 P2）。

---

## 8. 未验证 / 疑点与下一轮关注点

| 项 | run42 分档 | run43 状态 | 说明 |
|---|---|---|---|
| #592 脚本化生产 E2E | 【未验证】 | **仍未做脚本化 E2E（命中 2 次生产热力贡献样本）** | #593 134 对 `chat_backfill`/`_scan_missed_history`，锁内无 Traceback；00:05:29 IFF +4995、09:31:39 +1314 均单次接收、数值与 chat 一致；但日志无法证明当时 DOM 是否存在尾部重叠（#592 复现条件），脚本化 AC-E2E 仍未做 |
| #589 真机复测（AC-E2E） | 【未验证】 | **命中 2 次生产样本（均单次派发/处理/感谢）** | `Heat contribution received` 全窗口 2 次；`GIFT_RECEIVE`=0；样本仍有限，建议继续观察并等待更多样本/脚本化复测 |
| P4 / AC-PROD（#585 修复） | 【仍未验证】 | **仍未验证** | 拒绝分支 0 命中（`rejected by song protection`=0、`retry in`=0）；`retrying (`=1 为 lyrics 自愈；需命中「非歌单拥有者 + Timer 整点 playlist」窗口 |
| P2 完整诊断段 | 【沿用 run37】 | **窗口内无 P2（本轮未重取）** | 窗口内 `_init_driver`=0、`Service unavailable`=0；Appium PID 未变 |
| `:next` 21:14:50/52 重复来源 | 【未验证】 | **未复查（沿用）** | 当前构建窗口内 4 次均单次 |
| soak：真机 `/skip` 输入→入队 <30s | 【仍未验证】 | **本轮命中 1 次真实 `/skip`（09:05:49）** | main log：09:05:50 输入 → 09:05:51 `command:skip` → 09:05:52 `Skipped Intro - Origine by B1A4` → 09:05:54 回复；单次成功；chat.log 落盘 09:05:56（落盘时刻，不据此推断发送延迟）；不构成完整 soak 验收 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | **仍未验证** | 窗口内 `cancelled by administrative`=0 |
| N2 / O16 / O17 / O15 等遗留观察项 | 【本轮未复查】 | **仍未复查（沿用）** | N2 systemd/crontab、O16 `~/.appium`/journal、`appium.sh` 本地修改内容均未重取；O17 无卡死样本（23:50:25 Ctrl+C 正常退出）；O15 无 P2/`_init_driver`=0 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt` | 【未验证】 | **三者均存在** | `160` 131 B mtime 2026-12-15 02:25；`\[W\]` 131 B mtime 2026-12-14 10:19；`温莉搜索结果.txt` 56747 B mtime 09-28 17:14。均未查看内容、未清理 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` 含 12-15/12-16 行 | 【推断：更早年份历史】 | **判定维持【推断】** | 仍存在 27,433,023 B / mtime 2026-07-09 17:30:04；仍从 24h 统计排除 |
| n=1 历史 W/E 签名 | 【已统计未逐条定性】 | **已统计（19 个 n=1，全部 #593）** | #593A 4、#593B 15；已在 §2.2/§5 列明 |
| 24h 可用性口径差异 | 【口径说明】 | **口径更新** | 全部服务中断 113s → 99.87%；严格停机口径（>300s + 双标记）0s → 100.00%；双标记均在窗内 0s → 100.00%；`!stop` 暂停 722s 不计停机 |
| 聊天窗关闭兜底 W 对趋势 | 【观察】 | **净增 6 次（19 次）【已证实】** | #593A 10 次 + #593B 9 次；间隔 161s–28250s 不固定；非周期；每次 press_back 兜底成功 |
| `Heat contribution received` | 【1】 | **本轮 2 次【已证实】** | 00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314；均单次、数值一致 |
| `GIFT_RECEIVE` / 房主礼物 | 【16:54:07 单次】 | **无新 `GIFT_RECEIVE`；`handle_gift_receive` 10 行 = 5 事件** | 16:54:07、09:24:12、09:33:07 房主礼物（heat_value=0）+ 00:05:29、09:31:39 热力贡献各处理一次；无重复 dispatch |
| `rejected by song protection` / `retrying (` | 【0】 | **0 / 1（lyrics 自愈）** | `retrying (` 唯一命中为 09:23:00 lyrics 首次失败→重试 1/1 成功；P4 仍未验证 |
| 新观察：`verify_focus_consistency` W×3 | — | **仍存在（同一批）【已证实】** | 23:27:42、23:28:30、23:37:01；48s/511s；事件驱动 |
| 新观察：23:26:48 `check_seats_on_entry` Traceback | — | **仍存在（同一批）【已证实】** | StaleElementReferenceException `userRoot`；单次自愈 |
| 新观察：23:52 操作员 `!stop` 导致房主落座失败 + 3 次 `_perform_swipe` Traceback | — | **仍存在（同一批）【已证实】** | 23:52:48 暂停 → 23:52:51–52 swipe 异常/`confirm_seat` 跳过/`Failed to seat owner`；23:53:04 恢复；无周期；风险：暂停打断落座且不重试 |
| 新观察：23:50 人工 `/end` + Ctrl+C + 23:52 手动重启、房间 `FM15321640` | — | **仍在窗口内【已证实】** | 停机 113s；人工控制台操作；房间校验/notice 成功；非代码故障 |
| 新观察：00:07:32 `expand_rescan_and_collapse` Traceback + `_toggle 收起` W | — | **仍存在（同一批）【已证实】** | 操作员 00:07:28 `!stop` 暂停恰逢座位面板展开重扫；`StaleElementReferenceException userRoot`；00:08:32 恢复；风险：暂停期间 UI 操作被打断 |
| 新观察：00:12:31 `click_element_at` Traceback | — | **仍存在（同一批）【已证实】** | notice 更新流程 `webview_soul` stale；00:12:33 重试成功、00:12:35 notice 成功；自愈 |
| 新观察：00:04–00:16 W/E 簇 | — | **仍存在（同一批）【已证实】** | 进房/命令/`!stop`/`/pack` 事件驱动、单次/小簇；无固定间隔/整点 |
| 新观察：00:05:29 生产热力贡献样本 | — | **仍存在；本轮同型新增 09:31:39【已证实】** | 均单次、数值一致；见 §3.1/§3.2 |
| **新观察：07:24–09:40 清晨用户交互簇（#593B）** | — | **本轮新增【已证实】事件驱动、无周期** | 用户命令 seat/recommend/admin/gift/next 与聊天消息触发座位检查/房管邀请/点歌/送礼；7 个成对聊天窗 W 对 + 2 sweep W + seat/greet/close_button W；无固定间隔 |
| **新观察：09:01:31 输入框 stale、09:23:00 lyrics 重试、09:05:49 `/skip`** | — | **本轮新增【已证实】单次/自愈** | 09:01:31 E/W 对后恢复；09:23:00 lyrics 重试 1/1 成功（409 字符）；09:05:49 `/skip` 单次成功（`Skipped Intro - Origine by B1A4`）；非 P4、非缺陷 |
| **新观察：09:24:12 / 09:33:07 房主礼物** | — | **本轮新增【已证实】单次正常** | 蛋蛋 / 𝐎𝐫𝐞𝐨.！🍪 → 房主 Joyer；handle 各一次、感谢各 1 条；无重复 |
| 窗外观察 10:08:13–10:18:18 | — | **无新增 W/E/TB** | 主日志 112 条（D60/I51/C1）、chat 13 条（I12/C1）；正常交互与心跳；10:16:13 `:next` 样本在窗外 |

**下一轮关注点**：
1. 生产热力贡献事件是否继续出现及其单次性/数值一致性（#589/#592 正向样本积累）；是否安排脚本化 #592 AC-E2E。
2. `!stop` 暂停期间触发 UI 操作（座位重扫/建新房落座）的 stale Traceback 与失败（23:52 落座失败、00:07:32 座位重扫 stale）是否复发——若反复出现可考虑暂停恢复后的重试或“暂停期间延后 UI 任务”。
3. `avatar_card` E（00:16:25）、`lucky_bag_entry` W（00:14:25）、`get_element_text` stale（00:13:06）是否复发；07:24–09:40 清晨交互簇是否在同时间段（起床后用户活跃）复现，关注其间隔是否固定。
4. 聊天窗关闭兜底 W 对趋势（现 19 次，末次 09:40:26）。
5. P4 拒绝窗口（AC-PROD）、N2 无守护、Note9 adb 链路。

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`e7017793` / #593，Appium 200/ready，adb 两台 device，当前进程 `23:52:05` 起稳定；两次快照 10:08:13→10:18:18 间隔 10m05s，PID/启动时间/HEAD 未变，日志 414035→424972 B 持续增长 / +112 条）；**本轮未做恢复**；远端 HEAD 落后本地 `origin/main` 11 个 docs 提交。
- **24h 日志**：n=8047（D=3736 / I=4099 / W=108 / E=12 / C=92 / TB=6）；当前构建 #593 n=8047（#593A 3974 + #593B 4073），无周期性 WARNING；历史构建本窗 0 条；chat n=701（I=656 / C=45，`送给` 46）。
- **停机/可用性**：无 P2；1 段短时服务中断 113s（人工控制台停止/重启 23:50:25→23:52:18）→ **可用性 ≈99.87%**（严格停机口径 0s → 100.00%；双标记窗内 0s → 100.00%）；`!stop` 暂停 722s 不计。
- **回归**：#592/#593 补漏路径 134 对运行、锁配对平衡、锁内无 Traceback（无回退证据）；**命中 2 次生产热力贡献样本（00:05:29 IFF +4995、09:31:39 𝐎𝐫𝐞𝐨.！🍪 +1314，均单次派发/处理/感谢、数值一致）**，对 #589/#592 为正向证据（脚本化 AC-E2E 仍未做）；#587 窗口内 4 次实测正序（13–23s）未回退；P4/AC-PROD 仍未验证。
- **issue**：无 open issue（`ready-for-agent` + assignee=forchain 为空）；未改/未关/未开 issue；本轮无开发计划。
- **修复链**：不建议进入修复链（无必修问题）。
- **窗外观察**：10:08:13→10:18:18 主日志新增 112 条、chat 新增 13 条，W/E/TB=0。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run43-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run43-patrol-report.md`

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；快照/展示命令同健康报告 §4）

```text
逐条命令均经 herdr --machine ushare-play-103 pane run w1:pA 执行（读取用 pane read --source recent-unwrapped）：
  ls -l /tmp/run42_*
  ls -l /tmp/run42_analyze.py /tmp/run42_check2.py /tmp/run42_outside.sh /tmp/run42_extra.sh /tmp/run42_head.sh /tmp/run42_ctx.sh 2>&1
  grep -nE 'WINDOW|START|END|2026|05:07|build|BUILD|FILES|files' /tmp/run42_analyze.py | head -60
  sed -n '1,105p' /tmp/run42_analyze.py
  sed 's/WIN_END = datetime(2026, 12, 16, 5, 7, 18)/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/' /tmp/run42_analyze.py > /tmp/run43_analyze.py && python3 /tmp/run43_analyze.py > /tmp/run43_an.out 2>&1 && echo DONE43_AN
  wc -l /tmp/run43_an.out && grep -n '^=== ' /tmp/run43_an.out
  sed -n '1,110p' /tmp/run43_an.out
  grep -nE '^=== |^PARSED-MAIN|^UShareIPlay.* n=|^#|^TOTAL|^CHAT_|^SIG ' /tmp/run43_an.out | head -120
  sed -n '570,641p' /tmp/run43_an.out
  sed -n '641,728p' /tmp/run43_an.out
  sed -n '636,645p' /tmp/run43_an.out && echo ---- && sed -n '728,800p' /tmp/run43_an.out
  sed -n '857,909p' /tmp/run43_an.out
  sed -n '909,975p' /tmp/run43_an.out
  sed -n '976,1035p' /tmp/run43_an.out
  sed -n '1030,1400p' /tmp/run43_an.out | grep -E '^#|Exception|Error:|^[A-Za-z].*Error' | head -60
  sed -n '1401,1438p' /tmp/run43_an.out
  grep -n '=== GAPS_GT_300S' /tmp/run43_an.out && grep -c '^GAP ' /tmp/run43_an.out
  sed -n '1402,1419p' /tmp/run43_an.out
  grep '^GAP ' /tmp/run43_an.out | sed -E 's/^GAP ([0-9]+)s \| (12-[0-9-]+ [0-9:]+) .* -> (12-[0-9-]+ [0-9:]+) .*/GAP \1s \2 -> \3/'
  sed -n '909,1030p' /tmp/run43_an.out | grep '^#593A' | sed -E 's/^#593A\|[^|]+\|([0-9-]+ [0-9:]+)\|([WE])\|(.*)\|TRACEBACK_LINES=([0-9]+)/\1 \2 \3 [tb=\4]/' | cut -c1-150
  grep -E '^chat' /tmp/run43_an.out | grep -E 'size='
  grep -E 'chat_2026-07-09|chat\.log' /tmp/run43_an.out | head -4
  grep -nE '^12-16 (07:24:(3[5-9]|4[0-9]|5[0-9])|08:11:0[0-9]|09:18:0[8-9]|09:18:1[0-2])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -70
  grep -nE '^12-16 (08:40:(3[5-9]|4[0-9])|09:19:2[0-9]|09:40:2[0-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40
  grep -nE '^12-16 09:(24:1[0-5]|31:3[5-9]|33:0[5-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40 && echo ----CHAT---- && grep -nE '^12-16 09:(24:0[0-9]|24:1[0-9]|31:3[5-9]|33:0[5-9]|34:0[0-9])' /home/tony/github.com/forchain/logs/chat.log | head -40
  grep -nE '^12-16 09:2[34]:.*(lyrics|Lyrics|retrying|Command)' /home/tony/github.com/forchain/logs/UShareIPlay.log
  ls -la --time-style=+%m-%d_%H:%M /home/tony/github.com/forchain/logs/ | grep -E ' 160$|W\\\]|温莉'
  tail -n 8 /home/tony/github.com/forchain/logs/chat.log
  grep -n '谢谢' /home/tony/github.com/forchain/logs/chat.log | tail -12
  grep -n 'skip' /home/tony/github.com/forchain/logs/chat.log /home/tony/github.com/forchain/logs/chat_2026-12-15_23-50-14.log
  grep -nE '^12-16 09:0[4-7]:' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -Ei 'skip|console|queue|command' | head -30
  grep -n -A 6 '12-16 00:13:06' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -20
  grep -nE '^12-15 (12:25:0[0-9]|12:47:4[0-9]|12:48:4[0-9]|13:00:0[0-9])' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-15_23-50-25.log | head -20
  python3 /tmp/run42_check2.py > /tmp/run43_check2.out 2>&1 && echo DONE43_CHECK2
  cat /tmp/run43_check2.out
  echo <b64> | base64 -d > /tmp/run43_outside.py && echo UPLOADED43_OUTSIDE
  python3 /tmp/run43_outside.py > /tmp/run43_outside.out 2>&1 && echo DONE43_OUTSIDE
  cat /tmp/run43_outside.out
  head -n 40 /tmp/run43_outside.out
```

- 说明：`/tmp/run43_analyze.py` 复用 run42 分析脚本并以 `sed` 仅替换 `WIN_END` 为 `2026-12-16 10:08:13`（`WIN_START` 自动 = 前推 24h）；`/tmp/run43_check2.out` 由 run42 的 `check2.py` 原样运行产出（文件列表为 #593A `UShareIPlay_2026-12-15_23-50-25.log` 与 #593B `UShareIPlay.log`）；`/tmp/run43_outside.py` 由本地上传，统计 `> WIN_END` 的主日志/chat.log 记录。
- issue 巡检为本地只读 `gh` 命令（见 §4）；未做远端写操作。
- 远端 `/tmp/run43_*` 之外未新增/删除任何文件；未改远端源码、未提交、未清理日志。

---

## 11. 强制纪律遵守声明（巡检主控，逐条）

1. **herdr-only**：远端访问全部通过 `herdr --machine ushare-play-103 pane list|read|run`；未 ssh/scp/rsync/attach/focus/server stop。
2. **远端只读**：未改远端源码；未执行 `git reset/checkout/stash/clean/pull`；未删改日志；未提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样。
3. **base64 上传 `/tmp` 后 bash/python3 执行**：快照/分析/外部脚本均按模板执行；长分析脚本在 `w1:pA`；未用 `;` 串联多条命令。
4. **注入前确认提示符**：首轮注入前及每次注入前 `pane read --source recent-unwrapped` 确认 `w1:p9`/`w1:pA` 停在 shell 提示符；只向 idle shell 注入。
5. **面板分工**：按 `pane list` 实测；只向 `w1:p9` 与 `w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。
6. **静默前缀 `/`**：本轮未向运行中的服务投递任何命令（既未用 `/` 也未用 `:`），未写 `.agent/commands`。
7. **不清理**：未清理远端 `/tmp` 历史文件；未删 `logs/` 文件；未动 `160`/`\[W\]` 等遗留物。
8. **本地仅新增两份报告**：`docs/patrol/run43-health-report.md`、`docs/patrol/run43-patrol-report.md`；未 `git add/commit/push`、未建 PR、未合并、未部署。
