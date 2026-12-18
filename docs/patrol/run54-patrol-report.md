# run54 巡检报告（24h 日志复核 + 增量复核 + issue 巡检 + 回归复核 + guest 状态更新 + 修复链判定）

- 主控 task：`task_ef02f5f2640d`；dispatch：`ctx_9efc5110fc5c`；轮次：run54（2026-12-18 15:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-18 15:06:25 CST`**（窗口终点）→ 满足间隔的复检快照 **`2026-12-18 15:12:41 CST`**（间隔 6m16s），见 [run54-health-report.md](./run54-health-report.md) §2。
- 本轮 24h 分析窗口：**`12-17 15:06:25 → 12-18 15:06:25 CST`**（86,400s，按日志时间戳裁剪）。
- 本轮增量窗口：**`12-18 10:13:32 → 12-18 15:06:25 CST`**（17,573s，约 4h52m53s；run53 末次快照 → 本轮首轮快照）。
- 当前构建 = **#596（`38a22d7a7979d21d9351b60887fb558ee4b1041d`，PR #596，`feat(ui): 自动接受上座与上麦邀请弹窗 (#596)`，tag `v0.346.2`）**；本项目本轮**无新部署**（远端 HEAD 与 run53 相同，PIDs 自 00:34:18/19 起未重启）。
- 文件映射核对：`UShareIPlay_2026-12-17_22-00-08.log` / `23-23-30.log` = #594 段；`UShareIPlay_2026-12-18_00-04-46.log` = #595 段（23:56:55–00:04:46）；`UShareIPlay.log` = #596 段（00:34:31–当前）。
- **关键结论（本轮）**：
  1. **基础设施/进程健康**：两次快照 Appium 200/ready、adb 双设备、SharePlay PIDs `2913756/2913777/2913780` 与 HEAD `38a22d7` 均未变，主日志 356730→359525 B（+2795 B，+31 行）持续推进，段外 15:17:49 已增至 374263 B / 4065 行；**未做恢复**，无停机/无暂停（#596 段）。
  2. **guest 状态自然结束并重建自有房**：`data/room_state.json` 由 `FM16319751` 变为 `{"expected_party_id": null}`（mtime 11:19:49）；11:19:32–11:20:13 离开 guest（房主 11:18:21 已说「我关房让他开」）、搜索 `FM15321640` 报「派对关闭了」后走 `create_party_flow` 重建，`Room verified at room_id_event: FM15321640`，11:21:03 起自有房正常放歌。本轮无 `end_party`/`/end` 执行。guest 占用约 **11h16m22s**。
  3. **日志统计**：24h 窗口 **n=7451，W=171 / E=29 / Traceback=2**；增量窗口 **n=2306，W=54 / E=5 / Traceback=1**。**无周期性 WARNING/ERROR**（24h 42 个 n≥2 签名全为事件驱动；增量 14 个 n≥2 签名集中在 11:19–12:59 房间重建/命令批次与 15:00 radio radar 两处事件簇）。
  4. **增量 W/E 结构**：54W+5E 全部事件驱动——11:19–11:23 离房重建/首次配置 14W+1E；11:29–11:33 用户进入/座检/`/admin`+`/recommend` 10W+2E；12:03–12:04 notice 编辑 stale + 座位移动 3W；12:18 与 12:58 两个**完全相同的**用户命令批次失败簇各 8W+1E（`/admin` 对已是房管者 → 资料卡收不起来 → 同批 `/seat` 失败）；12:40 入房/`/admin` 4W；15:00 定时命令 `/keyword run 雷达` → `_radio_radar_collect` 两次尝试均找不到 `radar_song`/`radar_singer`（7W）。
  5. **回归**：#589 首次出现真机房主礼物样本（HiGreg 11:27:04 两件、Souffle 14:07:50/14:07:57 两件，4 条 `Gift received from user` 对应 4 件不同礼物，逐件处理一次、各发一次感谢，无重复 dispatch 回退）；#592/#593 无回退（锁内 W/E=25 全 #594 历史 + #596 的 2 条 sweep，TB_IN_LOCK=0）；#587 2 个样本均正序。
  6. **#596 新功能仍未验证**：全部 marker（已接受房主上座邀请/已接受群主上麦邀请/上座/上麦邀请弹窗/seat_invite/mic_invite/invite_accept/auto_accept/InviteAccept 等）main 与 chat 均 **0**。
  7. **修复链判定：进入修复链（A）**——触发条件 ③「可复现的功能缺陷」成立：①`/admin` 已是房管者后同批 `/seat` 必现失败（12:18/12:58 两次完全相同序列，用户收到失败回执，UI 层持续 ~10s 才由 press_back/风险元素恢复）；②`check_user_specific_seat` 检查座位后不收起座位面板，导致随后 `/recommend` 打不开派对设置面板（11:30 失败、11:31 重试成功）；③15:00 定时 `keyword_15 /keyword run 雷达` 走 `_radio_radar_collect` 两次均 10s 超时失败（历史多次复发，12-17 15:00 曾成功）。Traceback 新增 1 条（11:23:26 StaleElementReference，已捕获并 1s 内重试成功）作为 P3 观察。无 open issue（§4）。详见 §7 待修清单。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**7451**，D=2961 / I=4170 / **W=171 / E=29** / C=120，`Traceback`=**2** | #594 n=3359（W80/E17/TB1）+ #595 n=532（W26/E6/TB0）+ #596 n=3560（W65/E6/TB1）（§2.1）。 |
| 增量窗口日志（10:13:32→15:06:25） | n=**2306**，D=1003 / I=1204 / **W=54 / E=5** / C=40，`Traceback`=**1**（全部 #596）；chat n=185（I=169 / C=16） | 首条 10:17:35、末条 15:04:12；按小时 10:W0、11:W24/E3/TB1、12:W23/E2、13:W0、14:W0、15:W7（§2.2）。 |
| 巡检窗口内停机 | **无（15:06:25→15:12:41 无 `Application stopped`/重启/暂停）** | 两次快照 PIDs/HEAD 未变；`UShareIPlay.log` 全段 `Application stopped`=0、`toggle_paused`=0；主日志 +2795 B/+31 行。 |
| 24h 内停机事故 | **1 段既有事故仍在窗口内**：22:00:08–22:04:37 **269s**（#594，Appium/Note9 adb getprop 超时引发，已恢复，无复发）；05:48 事故已出窗口 | 22-00-08 末条 `Application stopped` / 23-23-30 首条 22:04:37 `logger 设置完成`；§2.4/§3.1。 |
| 24h 控制台暂停 | 3 段合计 **3893s**：23:19:33–23:21:13（100s）、23:23:28–23:56:55（2007s）、00:04:45–00:34:31（1786s）；**当前已解除** | `toggle_paused` / `paused by !stop`；#596 段 0 次暂停（§2.4）。 |
| 24h Appium 卡顿 | 22:57:43–23:07:26 **583s**：处理 seat 9 时 `timeout of 240000ms exceeded`（UIA2 proxy）；23:00 三个 timer 延至 23:07:26 各触发一次；进程未退出；本轮无新发 | #594 `_inspect_pending:482`；增量 0（§2.4/§3.2）。 |
| **周期性 WARNING 判定** | **无周期性 WARNING/ERROR【已证实】** | 24h 42 个 n≥2 签名全为事件驱动；增量 14 个 n≥2 签名全部来自 11:19–12:59 离房重建/命令批次与 15:00 radar 失败簇，无定时/轮询周期（§2.3）。 |
| 24h 可用性 | **进程可用性 99.69%**（(86400−269)/86400）；含控制台暂停 **95.18%**（−3893s）；若把 583s Appium 卡顿也计为不可用约 99.01% | §2.4。 |
| 增量可用性 | **进程 100.00%**（17,573s 内无停机、无暂停；唯一 >300s gap 为 10:25:36→10:30:38 302s 歌曲间隔） | §2.4。 |
| 房间/派对事件 | **guest 结束、自有房重建**：00:03:27–11:19:49 guest 约 11h16m22s；11:19:49 `Expected party ID updated: FM16319751 -> None`；11:20:13 `Room ID updated: None -> FM15321640`、`Room verified at room_id_event: FM15321640` | `data/room_state.json` mtime 11:19:49；§5-1。 |
| 24h Timer | **33 次触发**（#594 11、#595 2、#596 20；整点单次，无积压/无重复；23:07:26 三个为历史延迟、00:00:10 两个偏移 10s） | §3.2。 |
| #596 Timer | 20 次触发：guest 期 13 次 = **8 次 guest 拒绝（INFO：theme 2 + keyword 6）+ 5 次 playlist 成功**；自有房期 7 次 = 12:00(3)/13:00(2)/14:00(1) 成功 + **15:00 keyword_15 走 radio radar 失败（7W）** | §3.2/§3.8。 |
| **Traceback 趋势** | 24h=2（22:00 #594 历史 + **11:23:26 #596 新增 StaleElementReference，已捕获并重试成功**）；增量=1；`TB_IN_LOCK=0` | §3.7。 |
| #596 新代码生产观察 | **运行约 14h29m41s（00:34:31→15:04:12），n=3560，W65/E6/TB1；新功能 marker 全 0，仍未验证** | §3.9。 |
| #592/#593 回归 | **无回退证据；脚本化 AC-E2E 仍未做** | 24h chat_backfill acquire/release=76/76、scan_missed=106、LOCK_W_E=25、TB_IN_LOCK=0；增量 25/25、scan_missed=32、LOCK_W_E=2（11:22 sweep ×2）、TB_IN_LOCK=0（§3.3）。 |
| #589 回归 | **首次真机房主礼物样本，无回退/dedupe 正常** | 24h/增量 `Gift received from user`=4、`handle_gift_receive`=8、`cumulative_heat`=4、`Heat contribution received`=0、`GIFT_RECEIVE`=0；4 件礼物=HiGreg×2（11:27:04 两件不同礼物）+ Souffle×2（14:07:50【送你花花】/14:07:57【甜粉之翼】），逐件 dispatch 一次并各发一次感谢（§3.4）。 |
| #587 回归 | **未回退（24h 2 次样本均正序；增量 0 样本）** | 15:07:54→15:08:11（17s）、16:46:30→16:46:43（13s）；`Clicked next button`=2、`正在添加`=4（均 #594）（§3.5）。 |
| P4 / AC-PROD | **24h 0 次拒绝、增量 0；仍缺第 2 整点竞争样本** | `rejected by song protection`=0；24h `Playback started`=19（#594 7/#595 2/#596 10；整点均 requester=Timer 或 Joyer），增量 5；`retrying (`=2（#594 21:01 playlist 历史、#596 15:00 radio）（§3.6）。 |
| `play_mode_key` / D 级项 | 24h `play_mode_key`=5（1 W drift `17:00:17 list→random` + 4 I）；增量 0；`Online users count mismatch` 24h=9（D，#596 2：08:53:58、12:07:55；增量 1）；`room_name_in_dialog` 24h=21（D，#596 9，增量 9） | §3.6。 |
| issue 巡检 | **无 open issue（两个查询均 `[]`）** | 2026-12-18 15:06:31 / 15:23:33 CST 本地只读 `gh issue list`，活跃账号 `forchain`（§4）。 |
| **修复链判定** | **进入修复链（A）** | 触发 ③（可复现功能缺陷）成立；详见 §7 待修清单（3 项 + 1 项 P3 可选）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由时间/轮询驱动（周期性）= 周期性 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项；单次连续事故引发的重试/超时级联单列并按根因判定。**可复现功能缺陷、Traceback 增长、服务行为异常（进程健康）、需修的 open issue** 也构成修复链触发条件（§6/§7）。
- **签名归一化**：数字替换为 `N`，在 W/E 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。Appium `Stacktrace:`/工具超时堆叠不计入 `Traceback`。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，不是消息实际发送时刻；不据此推断发送延迟或用户行为。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；跨文件 transition gap 同判。`!stop` 暂停（进程存活）不计停机，但单列；Appium 超时卡顿（进程存活）单列不计进程停机。
- **guest 回执口径**：`send_screen_message:63 - Silent command suppressed screen message: ... 当前处于他人房间，仅支持点歌功能，群管理功能已禁用` 为 `[I]` 级命令拒绝回执，按被拒绝的命令类型归并；不是 W/E，不计入 W/E 签名表/周期性 W/E 判定。本轮 guest 于 11:19:49 结束（§5-1）。
- **增量窗口新事件簇口径**：11:19–12:59 的 W/E 与 15:00 的 radar 失败均为事件驱动（离房重建、用户进入座检、用户命令批次、每日 15:00 定时命令），不是轮询/定时重试循环；按「事件驱动簇」单列并与周期性 WARNING 区分。
- 文件映射：`UShareIPlay_2026-12-17_22-00-08.log` / `23-23-30.log` = #594；`UShareIPlay_2026-12-18_00-04-46.log` = #595；`UShareIPlay.log` = #596。`UShareIPlay_2026-12-17_05-48-58.log`（mtime 05:48:58）记录早于本轮窗口起点，出 24h 窗口。
- 面板清单见 health-report §1（`w1:p1` appium、`w1:pB` run.sh focused、`w1:p9`/`w1:pA` 仓库/logs shell、`w1:p5`/`w1:pC` logs shell、`w1:p3` tail chat、`w1:p6` sqlite_web、`w2:p1` ChainerTrader）。

---

## 2. 本轮两个窗口

### 2.1 24h 窗口 `12-17 15:06:25 → 12-18 15:06:25`（86,400s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay_2026-12-17_22-00-08.log`（#594） | 2063 | 917 | 1079 | 28 | 3 | 36 | 1 | 12-17 15:07:48 | 12-17 22:00:08 |
| `UShareIPlay_2026-12-17_23-23-30.log`（#594） | 1296 | 530 | 675 | 52 | 14 | 25 | 0 | 12-17 22:04:37 | 12-17 23:23:30 |
| `UShareIPlay_2026-12-18_00-04-46.log`（#595） | 532 | 169 | 324 | 26 | 6 | 7 | 0 | 12-17 23:56:55 | 12-18 00:04:46 |
| `UShareIPlay.log`（#596） | 3560 | 1345 | 2092 | 65 | 6 | 52 | 1 | 12-18 00:34:31 | 12-18 15:04:12 |
| **TOTAL（主日志）** | **7451** | **2961** | **4170** | **171** | **29** | **120** | **2** | — | — |
| chat（4 文件） | 514 | 0 | 469 | 0 | 0 | 45 | 0 | 12-17 15:07:48 | 12-18 15:03:02 |

- #594 合计 n=3359（D1447/I1754/W80/E17/C61/TB1）；#595 n=532（D169/I324/W26/E6/C7/TB0）；#596 n=3560（D1345/I2092/W65/E6/C52/TB1）。
- chat 分文件：`chat_2026-12-17_21-45-12.log` n=148（15:07:48–21:45:12）、`chat_2026-12-17_23-23-01.log` n=63（22:07:28–23:23:01）、`chat_2026-12-18_00-04-33.log` n=8（23:59:53–00:04:33）、`chat.log` n=295（00:35:18–15:03:02）。
- 按小时（主日志，`HOURLY_ALL`）：

| 时段 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-17 15 | 632 | 321 | 286 | 11 | 0 | 14 | 0 |
| 12-17 16 | 246 | 117 | 124 | 2 | 0 | 3 | 0 |
| 12-17 17 | 147 | 57 | 87 | 1 | 0 | 2 | 0 |
| 12-17 18 | 338 | 152 | 176 | 2 | 0 | 8 | 0 |
| 12-17 19 | 359 | 164 | 191 | 0 | 0 | 4 | 0 |
| 12-17 20 | 209 | 77 | 126 | 2 | 0 | 4 | 0 |
| 12-17 21 | 116 | 27 | 78 | 10 | 0 | 1 | 0 |
| 12-17 22 | 526 | 203 | 304 | 8 | 3 | 8 | 1 |
| 12-17 23 | 1010 | 383 | 541 | 54 | 15 | 17 | 0 |
| 12-18 00 | 444 | 145 | 271 | 16 | 5 | 7 | 0 |
| 12-18 01 | 197 | 54 | 131 | 7 | 1 | 4 | 0 |
| 12-18 02 | 72 | 9 | 63 | 0 | 0 | 0 | 0 |
| 12-18 03 | 68 | 15 | 53 | 0 | 0 | 0 | 0 |
| 12-18 04 | 44 | 0 | 44 | 0 | 0 | 0 | 0 |
| 12-18 05 | 42 | 0 | 42 | 0 | 0 | 0 | 0 |
| 12-18 06 | 78 | 15 | 63 | 0 | 0 | 0 | 0 |
| 12-18 07 | 82 | 27 | 55 | 0 | 0 | 0 | 0 |
| 12-18 08 | 294 | 95 | 191 | 4 | 0 | 4 | 0 |
| 12-18 09 | 125 | 43 | 79 | 0 | 0 | 3 | 0 |
| 12-18 10 | 198 | 92 | 104 | 0 | 0 | 2 | 0 |
| 12-18 11 | 965 | 407 | 510 | 24 | 3 | 21 | 1 |
| 12-18 12 | 658 | 284 | 341 | 23 | 2 | 8 | 0 |
| 12-18 13 | 193 | 80 | 111 | 0 | 0 | 2 | 0 |
| 12-18 14 | 372 | 186 | 178 | 0 | 0 | 8 | 0 |
| 12-18 15 | 36 | 8 | 21 | 7 | 0 | 0 | 0 |

- `#596` 段按小时：00 n=136（D30/I106）、01 n=197（W7/E1/C4）、02 n=72、03 n=68、04 n=44、05 n=42、06 n=78、07 n=82、08 n=294（W4/C4）、09 n=125（C3）、10 n=198（C2）、11 n=965（W24/E3/C21/TB1）、12 n=658（W23/E2/C8）、13 n=193（C2）、14 n=372（C8）、15 n=36（W7）。#596 合计 n=3560。

### 2.2 增量窗口 `12-18 10:13:32 → 12-18 15:06:25`（17,573s，约 4h52m53s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay.log`（#596） | 2306 | 1003 | 1204 | 54 | 5 | 40 | 1 | 12-18 10:17:35 | 12-18 15:04:12 |
| chat.log | 185 | 0 | 169 | 0 | 0 | 16 | 0 | 12-18 10:19:31 | 12-18 15:03:02 |

- 按小时：10 n=82（W0/C1）、11 n=965（W24/E3/C21/TB1）、12 n=658（W23/E2/C8）、13 n=193（C2）、14 n=372（C8）、15 n=36（W7）。
- 增量 W/E 共 59 条，全部事件驱动，分簇如下（与 `WE_LIST_ALL` 逐条核对）：

| 簇 | 时间段 | W | E | TB | 触发/说明 |
|---|---|---:|---:|---:|---|
| 离房→重建自有房→首次配置 | 11:19:34–11:23:51 | 14 | 1 | 1 | `react_to_page`×2、`派对关闭了`、`ensure_synced_on_return`、topic 限流×2、room_info 关闭×4、topic flush、sweep×2（lock 内）、greet、`click_element_at` StaleElementReference TB |
| 用户进入/座检/`/admin`+`/recommend` 批次 | 11:29:44–11:33:59 | 10 | 2 | 0 | `No occupant`×4、greet×1、`recommend` 打开设置面板失败（E×2+W×3），11:31:15 重试成功、gift/admin 关闭键回退×2 |
| notice 更新 + 座位移动 | 12:03:00–12:04:27 | 3 | 0 | 0 | `soul_webview` stale W、`apply_probe_result` W、`_apply_snapshot` W |
| 用户命令批次失败（🍪） | 12:18:20–12:18:46 | 8 | 1 | 0 | `No occupant`×1、greet、online_users_close、close_button、close_profile_card、`expand_and_find_desks` E、`_toggle` W、`react_to_page`×2 |
| 入房/`/admin`（Chainer） | 12:40:12–12:41:38 | 4 | 0 | 0 | `No occupant` seat9 ×2、greet、close_button_1 回退 |
| 用户命令批次失败（🍪，与 12:18 同序列） | 12:58:47–12:59:13 | 8 | 1 | 0 | 与 12:18 簇逐条同型（间隔 40m27s） |
| 15:00 定时 `/keyword run 雷达`→radio radar | 15:00:21–15:01:00 | 7 | 0 | 0 | radar_song/radar_singer 10s 超时各×2 + `Playback failed`×2 + `retrying (1/1)` |
| **合计** | — | **54** | **5** | **1** | — |

### 2.3 周期性 WARNING 判定（重点）

- **增量窗口 n≥2 签名：14 个，全部为事件驱动**（无固定间隔/整点重复）：

| # | 级别 | 签名（归一化） | n | 构建 | 时间跨度 | 判定 |
|---:|---|---|---:|---|---|---|
| 1 | W | `_handle_occupied_seat:N - No occupant for seat N` | 8 | #596 | 11:29:44 → 12:58:47 | 进房座检/预约座位瞬态（事件驱动） |
| 2 | W | `react_to_page:N - No events triggered, pressed back to exit unknown page` | 7 | #596 | 11:19:34 → 12:59:13 | 离房/命令批次后退出未知页瞬态 |
| 3 | W | `handle:N - Failed to find greet button` | 5 | #596 | 11:23:51 → 12:58:47 | 进房 greet 瞬态（事件驱动） |
| 4 | W | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N.N seconds` | 3 | #596 | 11:33:48 → 12:40:20 | gift/admin 弹窗关闭键回退瞬态 |
| 5 | W | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | 2 | #596 | 12:18:42 / 12:59:09 | 12:18/12:58 命令批次失败簇 |
| 6 | W | `close_profile_card:N - [online_drawer] 未能通过 ivClose 收起资料卡...` | 2 | #596 | 12:18:34 / 12:59:01 | 同上（已管理员收资料卡失败） |
| 7 | W | `execute:N - Playback failed: mode=radio, query=None, error=Failed to locate radar song or singer elements` | 2 | #596 | 15:00:35 / 15:01:00 | 15:00 radar 定时命令失败（两次尝试） |
| 8 | E | `expand_and_find_desks:N - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | 2 | #596 | 12:18:42 / 12:59:09 | 12:18/12:58 命令批次失败簇 |
| 9 | W | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 2 | #596 | 11:22:13 / 11:22:35 | 离房重建后 chat_backfill 扫描（lock 内） |
| 10 | E | `wait_for_any_element:N - ['party_setting_title', 'party_setting_button'] 超时` | 2 | #596 | 11:30:02 / 11:30:13 | 11:30 `/recommend` 打不开设置面板 |
| 11 | W | `wait_for_element_clickable:N - Clickable element close_button:...ivClose not found within N.N seconds` | 2 | #596 | 12:18:34 / 12:59:01 | 同 #6 |
| 12 | W | `wait_for_element_clickable:N - Clickable element online_users_close:...ivClose not found within N.N seconds` | 2 | #596 | 12:18:32 / 12:58:58 | 同 #6 |
| 13 | W | `wait_for_element_clickable:N - Clickable element radar_singer://... not found within N seconds` | 2 | #596 | 15:00:31 / 15:00:58 | 同 #7 |
| 14 | W | `wait_for_element_clickable:N - Clickable element radar_song://... not found within N seconds` | 2 | #596 | 15:00:21 / 15:00:48 | 同 #7 |

- **24h 窗口 n≥2 签名：42 个，全部为事件驱动**（无固定间隔/整点重复）：

| # | 级别 | 签名（归一化） | n | 构建分布 | 时间跨度 | 判定 |
|---:|---|---|---:|---|---|---|
| 1 | W | `react_to_page:N - No events triggered, pressed back to exit unknown page` | 18 | #594:6,#595:4,#596:8 | 12-17 22:48:27 → 12-18 12:59:13 | 切房/离房/命令批次瞬态 |
| 2 | W | `_handle_occupied_seat:N - No occupant for seat N` | 17 | #594:8,#595:1,#596:8 | 12-17 18:12:32 → 12-18 12:58:47 | 进房座检瞬态 |
| 3 | W | `handle:N - Failed to find greet button` | 11 | #594:4,#595:2,#596:5 | 12-17 15:19:52 → 12-18 12:58:47 | 进房 greet 瞬态 |
| 4 | E | `wait_for_any_element:N - back 元素列表超时` | 9 | #594:6,#595:3 | 12-17 23:10:30 → 12-18 00:03:11 | 切房/回首页瞬态（23:10–00:03） |
| 5 | W | `sweep:N - ...未找到目标元素:message_content` | 7 | #594:4,#595:1,#596:2 | 12-17 23:09:34 → 12-18 11:22:35 | 聊天窗兜底/重建后扫描 |
| 6 | W | `ensure_chat_window_closed:N - Input box still visible after click outside... (attempt N/N)` | 6 | #594:6 | 12-17 15:17:36 → 16:13:34 | 聊天窗兜底 W 对 |
| 7 | W | `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | 6 | #594:6 | 12-17 15:17:36 → 16:13:34 | 与 #6 成对 |
| 8 | W | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | 5 | #594:3,#596:2 | 12-17 23:07:27 → 12-18 12:59:09 | 23:07 历史 + 12:18/12:59 命令簇 |
| 9 | W | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N.N seconds` | 5 | #594:2,#596:3 | 12-17 18:12:38 → 12-18 12:40:20 | 进房/弹窗关闭瞬态 |
| 10 | W | `ensure_closed:N - close_drawer did not close room info window, falling back to press_back` | 4 | #594:2,#595:1,#596:1 | 12-17 23:08:46 → 12-18 11:21:54 | 11:21 topic 限流后关闭回退 |
| 11 | W | `wait_for_element:N - Element close_button_N:...iv_close not found within N seconds` | 4 | #594:2,#595:1,#596:1 | 12-17 23:08:46 → 12-18 11:21:54 | 同 #10 同瞬态 |
| 12 | W | `wait_for_element:N - Element room_info_close:...iv_close not found within N seconds` | 4 | #594:2,#595:1,#596:1 | 12-17 23:08:42 → 12-18 11:21:50 | 同 #10 同瞬态 |
| 13 | W | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N seconds` | 4 | #594:2,#595:1,#596:1 | 12-17 23:08:45 → 12-18 11:21:53 | 同 #10 同瞬态 |
| 14 | W | `wait_for_element_clickable:N - Clickable element room_info_close:...iv_close not found within N seconds` | 4 | #594:2,#595:1,#596:1 | 12-17 23:08:41 → 12-18 11:21:49 | 同 #10 同瞬态 |
| 15 | W | `_classify:N - Update topic too frequently, hide edit topic dialog` | 3 | #594:1,#595:1,#596:1 | 12-17 23:16:28 → 12-18 11:21:46 | 主题频率限制（事件驱动） |
| 16 | W | `_flush_row:N - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | 3 | #594:1,#595:1,#596:1 | 12-17 23:16:36 → 12-18 11:21:54 | 同上；11:27:18 重试成功 |
| 17 | E | `expand_and_find_desks:N - 座位面板按钮不在页面上...无法重扫桌位` | 3 | #594:1,#596:2 | 12-17 23:09:08 → 12-18 12:59:09 | 23:09 历史 + 12:18/12:59 命令簇 |
| 18 | E | `send_message:N - cannot find input box entry, might be in loading` | 3 | #594:1,#595:1,#596:1 | 12-17 23:08:01 → 12-18 01:01:30 | UI 瞬态（#596 仅 01:01:30 历史） |
| 19 | W | `try_enter_existing_party:N - 派对关闭了` | 3 | #594:1,#595:1,#596:1 | 12-17 23:14:05 → 12-18 11:19:45 | 建房流程；11:19 触发重建 |
| 20 | W | `wait_for_element_clickable:N - Clickable element input_box_entry:...tvChat not found within N seconds` | 3 | #594:1,#595:1,#596:1 | 12-17 23:08:01 → 12-18 01:01:30 | 同 #18 同瞬态 |
| 21 | W | `_playlist_enter:N - Failed to query music in playlist` | 2 | #594:2 | 12-17 21:01:37 → 21:02:05 | 21:01 playlist 失败（历史单次） |
| 22 | W | `close_profile_card:N - [online_drawer] 未能通过 ivClose 收起资料卡...` | 2 | #596:2 | 12-18 12:18:34 → 12:59:01 | 新：已管理员收卡失败（§7 #2） |
| 23 | W | `ensure_synced_on_return:N - Room profile not grounded, will retry on next return...` | 2 | #594:1,#596:1 | 12-17 23:14:13 → 12-18 11:19:53 | 建房/重建后握手瞬态 |
| 24 | W | `execute:N - Playback failed: mode=playlist, query=... error=Failed to query music playlist` | 2 | #594:2 | 12-17 21:01:37 → 21:02:05 | 同 #21 |
| 25 | W | `execute:N - Playback failed: mode=radio, query=None, error=Failed to locate radar song or singer elements` | 2 | #596:2 | 12-18 15:00:35 → 15:01:00 | 新：15:00 radar 定时失败（§7 #3） |
| 26 | E | `grab_mic_and_confirm:N - Error grabbing mic: 'NoneType' object has no attribute 'click'` | 2 | #594:1,#595:1 | 12-17 23:11:01 → 12-18 00:03:27 | 进房/切房瞬态 |
| 27 | W | `handle:N - Risk element collapse_seats found in page_source but not clickable` | 2 | #594:1,#596:1 | 12-17 23:08:58 → 12-18 01:00:57 | UI 瞬态（#596 为 01:00 历史簇） |
| 28 | W | `invite_user:N - Target party FMN is closed or not found, restoring previous party` | 2 | #594:2 | 12-17 23:22:03 → 23:22:54 | 操作者命令目标关闭 |
| 29 | W | `scroll_container_until_element:N - scroll_container_until_element: 容器未找到: message_list` | 2 | #594:1,#596:1 | 12-17 23:07:50 → 12-18 01:01:19 | UI 瞬态 |
| 30 | E | `wait_for_any_element:N - ['party_online','room_card','parties_search','party_search_empty','no_party_from_hall'] 超时` | 2 | #594:2 | 12-17 23:22:03 → 23:22:54 | 同 #28 |
| 31 | E | `wait_for_any_element:N - ['party_setting_title','party_setting_button'] 超时` | 2 | #596:2 | 12-18 11:30:02 → 11:30:13 | 新：11:30 recommend 失败（§7 #1） |
| 32 | W | `wait_for_element:N - Element message_list:...rvMessage not found within N seconds` | 2 | #594:1,#596:1 | 12-17 23:07:50 → 12-18 01:01:19 | UI 瞬态 |
| 33 | W | `wait_for_element:N - Element search_entry:...sub_edit_text not found within N seconds` | 2 | #594:2 | 12-17 21:01:37 → 21:02:05 | 同 #21 |
| 34 | W | `wait_for_element_clickable:N - Clickable element close_button:...ivClose not found within N.N seconds` | 2 | #596:2 | 12-18 12:18:34 → 12:59:01 | 同 #22 |
| 35 | W | `wait_for_element_clickable:N - Clickable element collapse_seats:...收起座位 not found within N seconds` | 2 | #594:1,#596:1 | 12-17 23:08:58 → 12-18 01:00:57 | 同 #27 |
| 36 | W | `wait_for_element_clickable:N - Clickable element confirm_end:... not found within N seconds` | 2 | #594:1,#595:1 | 12-17 23:10:50 → 12-18 00:03:17 | 切房/关派对瞬态 |
| 37 | W | `wait_for_element_clickable:N - Clickable element grab_mic:...ivUpSeat not found within N seconds` | 2 | #594:1,#595:1 | 12-17 23:11:01 → 12-18 00:03:27 | 同 #26 |
| 38 | W | `wait_for_element_clickable:N - Clickable element message_list:...rvMessage not found within N seconds` | 2 | #594:1,#596:1 | 12-17 23:07:39 → 12-18 01:01:08 | UI 瞬态 |
| 39 | W | `wait_for_element_clickable:N - Clickable element online_users_close:...ivClose not found within N.N seconds` | 2 | #596:2 | 12-18 12:18:32 → 12:58:58 | 同 #22 |
| 40 | W | `wait_for_element_clickable:N - Clickable element radar_singer://... not found within N seconds` | 2 | #596:2 | 12-18 15:00:31 → 15:00:58 | 同 #25 |
| 41 | W | `wait_for_element_clickable:N - Clickable element radar_song://... not found within N seconds` | 2 | #596:2 | 12-18 15:00:21 → 15:00:48 | 同 #25 |
| 42 | W | `wait_for_element_clickable:N - Stale element reference for soul_webview:...webview_soul` | 2 | #595:1,#596:1 | 12-18 00:02:14 → 12:03:00 | notice 编辑瞬态（#596 12:03 一次） |

- 结论：**无周期性 WARNING/ERROR**。增量 11:19–12:59 簇（47W+5E，其中 1 条 E 含 1 条 Traceback）由一次离房重建 + 多次真实用户进入/`admin`/`recommend`/`seat` 命令批次驱动；12:18 与 12:58 的 40m27s 间隔是同一账号两次入房发送同一批命令，不是时间/轮询驱动。15:00 簇（7W）来自每日 15:00 的 `keyword_15` 定时命令，仅一次触发（两次重试均失败），非周期重试循环。24h 42 个签名全部事件驱动。

### 2.4 停机时间线、暂停与可用性

- **24h 非计划进程停机**：仅 1 段——`12-17 22:00:08 Application stopped` → `12-17 22:04:37 logger 设置完成`，**269s**（#594；22:00:05 Note9 adb `getprop` 60s 超时 → `_init_driver` 失败、`Connection refused`；22:00:05 `broadcaster.py:60` TypeError）。22:04:37 重启后至快照2（15:12:41）约 17h08m 无再次停机；`Application stopped` 在 #595/#596/增量均为 0。
- 05:48:58–08:02:38（8020s）既有停机已**移出**本轮 24h 窗口起点（12-17 15:06:25 前）。
- **24h 控制台暂停（进程存活）**：3 段合计 **3893s**：23:19:33–23:21:13（100s，`toggle_paused: paused: True`→`False`）、23:23:28–23:56:55（2007s，止于 #595 启动）、00:04:45–00:34:31（1786s，止于 #596 启动）；当前（#596 段）无暂停：`toggle_paused`=0、`paused by !stop`=0（全段）。
- **24h Appium 卡顿（进程存活）**：22:57:43 `inspect_occupant` seat 9 → 23:07:26 `timeout of 240000ms exceeded`（UIA2Proxy），形成 **583s** 无事件窗口；23:00 三个 timer 延至 23:07:26 各触发一次（无丢失）。另 21:52:03→22:00:05 有 482s gap 后接 `_init_driver` 失败（22:00 事故前兆）。增量 0。
- **Gaps**：24h 共 30 条 >300s gap（2 条为暂停 2005s/1785s、1 条 583s Appium 卡顿、1 条 482s 事故前兆、其余为 303–381s 歌曲间隔）；增量仅 1 条 302s（10:25:36→10:30:38 歌曲间隔）。
- **可用性核算**：
  - **24h 进程可用性 = (86400−269)/86400 = 99.69%**；
  - 含控制台暂停 = (86400−269−3893)/86400 = 82238/86400 = **95.18%**；
  - 若把 583s Appium 卡顿也计为功能不可用 = (86400−269−583)/86400 = 85548/86400 ≈ **99.01%**（仅参考，沿用 run52/run53 口径不计入进程停机）。
  - **增量窗口（17,573s）进程可用性 = 100.00%**（无停机、无暂停）。
- 注：guest 状态（11:19:49 前）为业务状态，不是进程停机/暂停，不计入可用性扣减。

### 2.5 段外复检窗口（首轮快照后 → 复检快照及之后）

- 15:06:25 → 15:12:41：主日志 356730 → 359525 B（+2795 B）、行数 3866 → 3897（+31），新增均为 D/I（在线用户刷新、聊天窗关闭、出歌记录等）；chat.log 35103 → 35266 B（+163 B，+2 行）；W/E/TB=0（窗内无新增 W/E；15:13 才出现段外新 W）。无重启、无暂停。
- 15:17:49 只读 probe：主日志 374263 B / 4065 行；15:06:25 之后新增 183 行，其中 W 3 条（15:13:46 `_handle_occupied_seat: No occupant for seat 10`；15:13:58、15:14:09 `wait_for_element_clickable close_button_1 not found`）、E/TB=0；15:22:15 复核命令正常，日志继续推进。

---

## 3. 分项分析

### 3.1 停机、重启与 22:00 事件

- 24h 窗口内唯一停机为既有 22:00 事故（#594）：22:00:05 `_init_driver:445` 记录 Note9 `adb … shell getprop ro.build.version.release` 超时 60000ms；同秒 `update_playback_info_cache` 在 `broadcaster.py:60` 抛出 `TypeError: 'NoneType' object does not support item assignment`（Traceback #1）；22:00:07 `_init_driver:434` Appium `Connection refused`；22:00:08 `Application stopped`；22:04:37 重启（`logger 设置完成: SoulHandler/QQMusicHandler`）、22:04:39 `Room verified at startup: FM15321640`、`开始主监控循环`。停机 269s；22:00:05 的 `keyword_22` timer 仍被处理。
- 22:04:37 重启后至 15:12:41 近 17h 无再次停机；`Application stopped` 在 #595/#596/增量均为 0。
- 增量窗口 10:13:32–15:06:25 无 `Application stopped`、无 `logger 设置完成`、无 `开始主监控循环`。

### 3.2 Timer 复核

- #596 启动 `Loaded 33 timers from database` / `Loaded 33 timers on startup`（00:34:31），定时器管理器正常启动。
- **24h 共 33 次 `_timer_loop:126 - Triggering timer`**（整点单次/成组，无积压/无重复）：
  - #594 11 次：16:00（radio_16 /radio guess）、17:00（radio_17 /radio daily）、18:00（keyword_18）、19:00（keyword_19 + theme_home）、20:00（fav_20）、21:00（keyword_21）、22:00:05（keyword_22）、23:07:26 三个（keyword_23_1/theme_sleep/timer_23，因 22:57–23:07 Appium 240s 超时延迟 7m26s，各单次）；
  - #595 2 次：00:00:10（notice_0 + keyword_0，偏移 10s）；
  - #596 20 次（01:00–15:00），明细见下表。
- **#596 段（00:34–15:06）20 次触发全表**：

| 时间 | Timer | 命令 | 级别/结果 |
|---|---|---|---|
| 01:00:00 | theme_1 | `/theme 助眠` | `[I]` guest 拒绝（theme） |
| 01:00:00 | keyword_1 | `/keyword run Lofi` | `[I]` guest 拒绝（keyword） |
| 02:00:00 | keyword_2 | `/keyword run 助眠` | `[I]` guest 拒绝（keyword） |
| 03:00:01 | keyword_3 | `/playlist 官方 纯音乐` | 成功（03:01:05 起播） |
| 04:00:02 | keyword_4 | `/keyword run Lofi` | `[I]` guest 拒绝（keyword） |
| 05:00:01 | keyword_5 | `/keyword run 助眠` | `[I]` guest 拒绝（keyword） |
| 06:00:01 | playlist_6 | `/playlist 官方 纯音乐` | 成功（06:00:48 起播） |
| 07:00:02 | playlist_7 | `/playlist 官方 微醺咖啡厅` | 成功（07:00:51 起播） |
| 08:00:01 | playlist_8 | `/playlist Jazz 官方` | 成功（08:01:02 起播；08:01:08 播放就绪超时 W×2 历史，自愈） |
| 09:00:01 | keyword_9 | `/keyword run 舒缓` | `[I]` guest 拒绝（keyword） |
| 09:00:01 | theme_morning | `/theme 听歌` | `[I]` guest 拒绝（theme） |
| 10:00:01 | playlist_10 | `/playlist 官方 R&B` | 成功（10:00:49 起播） |
| 11:00:01 | keyword_11 | `/keyword run 欧美` | `[I]` guest 拒绝（keyword） |
| 12:00:00 | keyword_12 | `/keyword run 专注` | 成功（12:01:25 playlist 起播，requesters=Timer） |
| 12:00:00 | theme_noon | `/theme 午休` | 成功（12:00:29 verify 午休；标题更新） |
| 12:00:00 | notice_12 | `/notice hello, thank you, are you ok?` | 成功（冷却中排队，12:03:12 实际更新成功） |
| 13:00:00 | keyword_13 | `/keyword run 旋律` | 成功（13:01:02 playlist 起播） |
| 13:00:00 | theme_afternoon | `/theme 听歌` | 成功（13:00:02 verify 听歌） |
| 14:00:00 | radio_14 | `/radio` | 成功（14:00:11 进入精选电台；14:00:32 Playback started mode=radio song=Time Zone） |
| 15:00:00 | keyword_15 | `/keyword run 雷达` → radio radar | **失败**：`_radio_radar_trigger` 15:00:09/15:00:38，`radar_song`/`radar_singer` 各 10s 超时两次（15:00:21–15:01:00，W×7）；回执 `Failed to start radio, because Failed to locate radar song or singer elements`；当前播放未中断（15:01:05 正常 Hidden 王菲） |

- #596 合计 **20 触发**：guest 期 13 次 = **8 次 guest 拒绝（INFO：theme×2、keyword×6）+ 5 次 playlist 成功**；自有房期 7 次 = 6 次成功 + 1 次 radio radar 失败。调度正常（整点单次、无漏排、无积压）；guest 拒绝为白名单行为；**无漏播**。
- 增量窗口（10:13:32 起）8 次触发：11:00（keyword_11 拒绝）、12:00（keyword_12/theme_noon/notice_12 成功）、13:00（keyword_13/theme_afternoon 成功）、14:00（radio_14 成功）、15:00（keyword_15→radio radar 失败）。
- 真实 `/timer stop` → 长间隔 → `timer` 路径仍未验证（本轮未投递命令；11:22:19 用户 `/timer` 命令返回「功能已经在运行中」，不是 stop）。

### 3.3 #592/#593 复核（快照重叠按物理行身份消歧）

- 24h：`chat_backfill` acquire=76 / release=76；`_scan_missed_history`=106（#594 53 + #595 2 + #596 51）；`LOCK_W_E=25`（#594 23 + #596 2：11:22:13/35 sweep），`TB_IN_LOCK=0`。
- 增量：`chat_backfill` acquire=25 / release=25；`_scan_missed_history`=32；`LOCK_W_E=2`（11:22:13 与 11:22:35 的两条 `sweep` W，属离房重建后首次 chat_backfill 扫描），`TB_IN_LOCK=0`。
- #596 的 25/25 与 2 条 lock W：11:22 前 guest 分支不取锁的说明仍成立（run52/run53 口径）；未发现锁内新增异常或 acquire/release 不平衡。
- 结论：**无回退证据**；#592/#593 脚本化真机 AC-E2E 仍未做（本轮无新真机脚本验收样本）。

### 3.4 #589 复核（房主礼物/热力去重）

- 24h/增量 pattern：`Gift received from user`=**4**（全部 #596/增量，首次真机样本）；`handle_gift_receive`=**8**；`cumulative_heat`=**4**；`Heat contribution received`=0；`GIFT_RECEIVE`=0。
- 样本逐条核对：
  - 11:27:04 `HiGreg` 送 `Joyer` 两件**不同**礼物：chat 行 256 `【AWSL】`、行 258 `【怦然心动】`（同一秒两件；不是同一行重复）；bot 两条 `Gift received from user 'HiGreg'`、两条 `handle_gift_receive: level=L4, cumulative_heat=0`、入队两条 `@HiGreg 谢谢`，11:27:09 与 11:27:11 各发送一次；`GIFT_RECEIVE` 无同批重复 dispatch 证据。
  - 14:07:50 `Souffle` 送 `Joyer` `【送你花花】`；14:07:57 再送 `【甜粉之翼】`（两件不同礼物，间隔 7s）；各 dispatch 一次，入队两条 `@Souffle 谢谢`，14:07:59 与 14:08:02 各发送一次。
- chat 分文件：24h 内 `chat.log` 礼物播报 10 条（含上述 4 条 [C]），其余为普通 `送给`；“普通/非房主直送”统计中 24h `送给`=24 条、增量 10 条。
- 结论：**#589 首次获得真机房主礼物/热力样本，去重按设计工作，无回退证据**；脚本化 AC-E2E 仍未做；`Heat contribution received` 仍无样本（累计热力正常为 0）。

### 3.5 #587 复核（`:next` 正序）

- 24h 2 次样本（均 #594，窗口内）：15:07:54 正在添加 → 15:08:11 `Clicked next button`（17s）；16:46:30 正在添加 → 16:46:43 `Clicked next button`（13s）。
- `正在添加`=4、`Clicked next button`=2（均 #594）；增量 0 样本（14:33/10:41 样本已出 24h 窗口）。
- 结论：**未回退（样本均正序）**。

### 3.6 P4 / AC-PROD、`play_mode_key`、D 级项与其他回归

- **P4 / AC-PROD**：24h `rejected by song protection`=0、增量=0；`retrying (`=2（#594 21:01 playlist 历史 + #596 15:00 radio radar 失败重试，§3.2）；24h `Playback started`=19（#594 7、#595 2、#596 10：03:01:05/06:00:48/07:00:51/08:01:02/10:00:49/11:21:03/11:40:34/12:01:25/13:01:02/14:00:32；整点均 Timer，11:21/11:40 requester=Joyer 为操作者点播）；增量 5。**仍无其他用户竞争下的第 2 整点样本**。
- **`play_mode_key`**：24h 5 条 = 12-17 17:00:17 `[W]` drift list→random + `[I]` self-heal；12-17 23:10:03 `[I]` unknown→random；12-17 23:58:48 `[I]` unknown→random；12-18 03:00:39 `[I]` unknown→random；增量 0；无新增 W drift；保持 W/I 观察。
- **D 级项**：`Online users count mismatch` 24h=9（#594 7、#596 2：08:53:58 scraped 5 expected 6；12:07:55 scraped 4 expected 5），增量 1（12:07:55）；`room_name_in_dialog` 24h=21（#594 10、#595 2、#596 9），增量 9（11:19:52、11:21:56、11:24:53、11:41:56、12:00:36、12:10:46、13:00:11、13:10:20、14:01:50）。均保持 D 级。
- **其他计数**：`auto_invite` 24h=68（#594 47、#596 21），`_auto_invite_to_isolated_desk`=22（#594 15、#596 7），增量 21/7；11:26:51 `自动邀请 HiGreg 入座 7 号座位失败: 未在邀请列表中找到 HiGreg` 为 INFO，14:07:01 `已邀请 Souffle 入座 1 号座位` 成功。
- **08:01:08 / 08:26:37 P3 观察**：24h 内各 1 次（原 08:xx 历史，08:01:02 Playback started → 08:01:08 W×2 自愈；08:26:37 W×2 冲突消歧自愈）；**增量 0**（未复现、未变频繁）。
- **01:00:57–01:01:43 UI 瞬态簇（7W+1E）**：24h 内仅历史一次，**增量未复发**。
- **既有历史事件**：21:01 playlist 失败/重试（#594）仍在 24h 窗口内，无新发；`ensure_release_date` HTTP 500 未在新窗口重现（#594 旧记录已出窗口/未列入本轮 patterns）；23:10–23:14 切房/重建等历史事件仍在 24h 窗口内，无新切房（除 11:19 重建）。
- **chat 统计**：24h chat n=514（I=469、C=45），增量 n=185（I=169、C=16）；`送给` 24h=24/增量=10；`邀请` 24h=28/增量=11；`上麦` 24h=23/增量=10；`上座`=0；无 `cancelled`/`取消`。

### 3.7 Traceback 明细（24h=2、增量=1、#596=1）

| # | 时间 | 构建 | 位置 | 摘要 | 本轮判定 |
|---:|---|---|---|---|---|
| 1 | 12-17 22:00:05 | #594 | `update_playback_info_cache:63` / `broadcaster.py:60` | `TypeError: 'NoneType' object does not support item assignment`（`info['state'] = None`，info 为 None） | 既有 22:00 事故 Tail；本轮无新发（历史） |
| 2 | 12-18 11:23:26 | #596 | `gesture_handler.py:126 click_element_at`（`size = element.size`） | `selenium.common.exceptions.StaleElementReferenceException`（`androidx.test.uiautomator.StaleObjectException`；notice 编辑后点击 `soul_webview` 关闭公告按钮） | **新增但已捕获自愈**：11:23:27 重试点击成功，11:23:29 `成功设置notice`；非连续/无聚类；P3 观察，不计入 ②「Traceback 增长」 |

- `Traceback` 计数：24h=2、增量=1、#596 全段=1；`TB_IN_LOCK=0`（两个窗口均 0）。

### 3.8 增量窗口/新事件时间线（10:13:32→15:06:25，全部 #596）

- 10:17:35 起恢复出歌（`send_playing_message` 10:17:35/10:25:36/10:30:38/10:34:31/10:38:14 等）；10:19:32/10:41:39/10:53:32 等仅正常 chat 扫描/老歌跳过。
- 10:53:55 用户 `Outlier` 进入（返回事件）触发 `recommend` 命令 → guest 拒绝（I，1 条）；11:00:01 `keyword_11 /keyword run 欧美` → guest 拒绝（I，1 条）。
- **11:19:32–11:20:13 离房重建**：`close_more_menu` → press_back×2（`react_to_page` W×2）→ 11:19:41 发现首页 → 11:19:45 搜索 `FM15321640` 报「派对关闭了」（W）→ 创建派对（`create_party_flow`×5）→ 11:19:49 `Expected party ID updated: FM16319751 -> None` → 11:19:53 `Room profile not grounded`（W）→ 设置默认 notice → 11:20:11 `Owner successfully seated` → 11:20:13 `Room ID updated: None -> FM15321640`、`Room verified at room_id_event: FM15321640` → 11:20:13 `collapse_seats`；11:20:12/14 Joyer 的 keyword/playlist 命令正常执行；11:21:03 `Playback started: mode=playlist, requester=Joyer`。
- 11:21:41–11:23:35 首次配置：`_flush_row` 更新 topic「有前行感的节奏」被 Soul 限流（`Update topic too frequently` W、`will retry in 5 minutes` W）；room_info 关闭回退（W×4 + ensure_closed W）；chat_backfill 扫描（`sweep` W×2，lock 内）；11:22:41 座位 6 appear 触发全量重扫；11:23:15 notice 更新开始 → 11:23:26 `click_element_at` StaleElementReference **Traceback #2**（soul_webview）→ 11:23:27 重试成功 → 11:23:29 `成功设置notice`；11:23:51 `Failed to find greet button` W。
- 11:26:51 auto invite HiGreg 失败（INFO，未在邀请列表找到）；11:27:04 HiGreg 送两件不同礼物（【AWSL】/【怦然心动】）→ 两条 Gift/handle/感谢；11:27:18 topic 重试成功（`Topic updated successfully`），无新 W。
- 11:29:33 `Outlier` 进入（seat_check:9 预约自动续期，展开座位面板 → 11:29:44 `No occupant for seat 9` W）；11:29:45 `/admin Outlier` 成功（11:29:51）；11:29:51 `/recommend Outlier` → 11:30:02/11:30:13 `wait_for_any_element ['party_setting_title','party_setting_button']` **E×2** → 11:30:18 `party_setting_button` 5s W → `Failed to open party settings panel` W → 回执「设置派对推荐失败: 无法打开派对设置面板」→ 11:30:19 press_back（`react_to_page` W）→ 11:30:21 `collapse_seats` 风险元素收起；11:31:13 seat9 `No occupant` W；11:31:14 greet W；11:31:15 `/recommend Outlier` 重试成功（Inspected True → set 关闭，11:31:26）；11:31:33 `Macaron` 进入 seat_check:10 → 11:31:46 `No occupant` W；11:32:18 seat 命令成功入座 4 号桌左；11:33:04 `🍪` 进入 seat_check:10 → 11:33:16 `No occupant` W；11:33:35–11:34:01 gift/admin 操作，`close_button_1` 1.5s 未找到（W）后回退 `close_button` 成功（11:33:49/11:34:00）；11:33:31 seat 申请因无相邻空位失败（INFO，非 W）。
- 12:00:00 timers（keyword_12/theme_noon/notice_12）全部成功；12:00:28 keyword 执行、12:00:37 theme 成功、notice 冷却排队；12:00:40 playlist 命令 12:01:25 起播；12:03:00 notice 更新时 `soul_webview` stale W → 12:03:04 成功设置 notice；12:04:26/27 座位移动残留 `apply_probe_result`/`_apply_snapshot` W（座位 12 弹窗确认 🍪、清理 seat 10 残留）后全量重扫收敛。
- 12:07:55 `Online users count mismatch` D（scraped 4 expected 5）。
- **12:18:20–12:18:48 与 12:58:47–12:59:15 两个相同失败簇（🍪 两次入房）**：用户进入后同批发送 `recommend`+`admin`+`seat`（12:18:24–34；12:58:51–12:59:01）。`admin` 针对已是房管者：`manage_admin` 读到 `manager_invite` 后走 `AlreadyRoomAdmin` 分支，`dismiss_admin_confirm` 幂等返回 True，`close_profile_card` 报 `online_users_close` 1.5s 未找到 + `close_button` 1.5s 未找到 → `close_profile_card:669` W（资料卡未收起）；随后同批 `seat` 命令 `is_expanded` 读不到座位面板按钮并沿用缓存，`expand_and_find_desks` 4 次尝试均无按钮 → E（`座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位`）→ `_toggle` W（无法切到 '收起'）→ 回执「Failed to apply for seat, because 座位面板按钮不在页面上...」；随后 2 次 press_back（`react_to_page` W×2）→ `collapse_seats` 风险元素收起（12:18:48 / 12:59:15）恢复；12:18:49/12:59:16 后续 chat 扫描正常。两次间隔正好 40m27s，逐条 W/E 同型。
- 12:40:00 `Chainer` 进入（seat_check:9 → 12:40:12 `No occupant` W；seat_check 再次展开面板），12:40:12/18 `/admin Chainer` 成功（`close_button_1` W → `close_button` 回退成功），12:40:22 `/recommend Chainer` 命中缓存 False 成功；12:41:27 `Chainer` 返回事件再次 seat_check:9（12:41:38 `No occupant` W + greet W）；12:41:52 `Chainer成为了管理员` chat。
- 13:00:00 timers（keyword_13/theme_afternoon）成功，13:01:02 playlist 起播（Timer）。
- 14:00:00 `radio_14` `/radio` 成功（14:00:11 进入精选电台、14:00:32 Playback started mode=radio song=Time Zone）。
- 14:06:31 `Souffle` 进入（关注提示）→ 14:07:01 auto invite 成功入座 1 号 → 14:07:50/14:07:57 两件不同礼物（【送你花花】/【甜粉之翼】）→ 各一次 Gift/handle；14:07:04 `已邀请 Souffle 入座 1 号座位`；14:08:13 Souffle 离开。
- **15:00:00–15:01:05 radar 失败**：`keyword_15 /keyword run 雷达` 触发（15:00:01 `Keyword '雷达' executed by Timer`，15:00:03 radio 命令 @Timer）→ 15:00:09 `_radio_radar_trigger` 点击 radar 导航 → 15:00:21 `radar_song` 10s 超时 W → 15:00:31 `radar_singer` 10s 超时 W → 15:00:35 `Playback failed: mode=radio... Failed to locate radar song or singer elements` W + `retrying (1/1)` W；15:00:38 再次点击 radar 导航 → 15:00:48/15:00:58 两次超时 W → 15:01:00 `Playback failed` W、释放锁、回执失败；15:01:05 正常 `Hidden "不无非 - 王菲"`（当前播放未中断）。历史同型失败见 §7 #3。
- 15:04:12 主日志末条（窗口终点）；15:06:25 快照1；15:12:41 快照2。

### 3.9 #596「自动接受上座与上麦邀请弹窗」生产观察（独立小节）

- 运行时长：00:34:31 → 15:04:12（窗口内），约 **14h29m41s**；n=**3560**（D1345/I2092/W65/E6/C52/TB1）。
- **真实触发 marker 全部 0 次**（全 `UShareIPlay.log`、24h、增量、chat 全段检索）：`已接受房主的上座邀请`=0、`已接受群主的上麦邀请`=0、`上座邀请弹窗`=0、`上麦邀请弹窗`=0、`seat_invite`=0、`mic_invite`=0、`invite_accept`=0、`auto_accept`=0、`InviteAccept`=0（另查 `已接受`/`上座邀请`/`上麦邀请`/`邀请弹窗`/`seat_invite_accept`/`mic_invite_accept`/`InviteAcceptDialog`/`invite_dialog` 均 0）。窗口内**无真实上座/上麦邀请弹窗事件**，功能仍未在生产触发。
- **W/E 分布**：W65+E6 = 01:00:57–01:01:43 UI 瞬态簇（7W+1E，run52 历史，**未复发**）+ 08:01:08 播放就绪超时 W×2 + 08:26:37 座位身份冲突 W×2（均历史，**增量未复现**）+ **增量 47W+5E（其中 1 条 E 含 1 条 TB）**（§2.2 分簇：离房重建 14W+1E+1TB；11:29–11:33 命令/座检 10W+2E；12:03/12:04 3W；12:18 8W+1E；12:40 4W；12:58 8W+1E；15:00 radar 7W）。与 #596 自动接受邀请新代码无直接日志关联（markers 0）。
- 座位/麦位术语与布局：可见 `FocusSeatObservation` 正常记录、`grab_mic` 0、`麦位`/`座位` 日志正常；11:22–12:59 的座位事件均为新房间内真实用户进入/预约座检/seat 命令触发，无布局数据错误；12:04 的 `apply_probe_result`/`_apply_snapshot` 是座位移动瞬态并已收敛。
- 结论：**生产稳定但新功能仍未验证**；11:19–12:59 出现新的 UI/命令状态缺陷簇与 15:00 radar 失败簇（§7）。

### 3.10 15:00 radar 失败历史对照（用于 §7 #3）

- 历史 `_radio_radar_trigger` 出现于 11-07、11-08、11-11、11-17、11-19、11-20（×2）、11-29、12-02、12-03、12-04（×2）、12-05、12-09、12-11、12-16（×2）、12-17 15:00、12-18 15:00（×2）。
- 历史 `Failed to locate radar song or singer elements` 失败记录：07-31 15:22、08-31 15:00、09-17 15:00、11-20 23:20、12-03 21:50、12-04 15:00、12-16 23:30、12-18 15:00；**12-17 15:00 成功**（`radar_song` 15:00:17、`radar_singer` 15:00:18，15:00:26 Playback started song=I Didn't Mean to Make You Mine）。说明该路径对 QQ 音乐雷达页渲染/布局敏感，属于反复出现的功能脆弱点（08-31/09-17/12-04/12-17 均落在 15:00 定时槽）。

---

## 4. issue 巡检结果（只读）

```text
$ date '+%Y-%m-%d %H:%M:%S %Z'       # 2026-12-18 15:06:31 CST（首查）/ 15:23:33 CST（复核）
$ gh auth status
github.com
  ✓ Logged in to github.com account forchain (/Users/tonyoutlier/.config/gh/hosts.yml)
  - Active account: true
  ...
  ✓ Logged in to github.com account OutlierChainer (keyring)
  - Active account: false
  ...
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,createdAt
[]
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --json number,title,labels
[]
```

- 活跃账号：`forchain`（`gh auth status` 时间戳 **2026-12-18 15:06:31 CST** 与 **15:23:33 CST**）。
- 结论：**无 open issue，`ready-for-agent` 为空，本轮无纳入开发计划的 issue**；不关闭任何 issue。

---

## 5. 沿 run53 §8 七条关注点逐条结论

### 5.1 guest 房 `FM16319751` 与自有房状态

**结论：guest 状态已于 `11:19:49` 结束（持续约 11h16m22s），自有房 `FM15321640` 已由自动重建流程重新建立并在 11:20:13 验证；本轮未执行 `/end` 或 `end_party`，无待协调运维动作。**

- `data/room_state.json`：`{"expected_party_id": null}`（27 B，mtime `2026-12-18 11:19:49`），较 run53 的 `{"expected_party_id": "FM16319751"}` **已变化**。
- 结束原因：非机器人主动 `/end`。chat 11:18:21 `Macaron` 说「我关房让他开」；11:19:32 机器人处理 `close_more_menu` 风险元素，11:19:34/37 press_back 两次（`react_to_page` W×2），11:19:41 识别首页并 `enter_party_hall_from_home`，11:19:45 按 `default_party_id` 搜索 `FM15321640` 报「派对关闭了」（W），11:19:46–49 `create_party_flow` 新建，11:19:49 `Expected party ID updated: FM16319751 -> None`，11:20:11 `Owner successfully seated`，11:20:13 `Room ID updated: None -> FM15321640`、`Room verified at room_id_event: FM15321640`。`#596` 段 `end_party`=0、`/end`=0。
- 24h guest 拒绝回执 **45 条（全部 `[I]`，无 W/E/TB）**：#594 12、#595 7、#596 26；类型：seat 12、recommend 12、OTHER/generic 9、keyword 6、gift 4、theme 2。增量窗口 **2 条**（10:53:55 `recommend` 被拒；11:00:02 定时 `keyword_11` 被拒），均发生在 guest 结束前；11:20 起自有房命令正常执行，无 guest 拒绝。
- 被拒定时任务：24h 内共 **8 次定时 guest 拒绝**（均 #596 且均发生在 11:19 前）：01:00 `theme_1` + `keyword_1`、02:00 `keyword_2`、04:00 `keyword_4`、05:00 `keyword_5`、09:00 `keyword_9` + `theme_morning`、11:00 `keyword_11`；同期 5 次 playlist 定时成功（03/06/07/08/10）——均为 guest 白名单拒绝，**非漏播/非调度丢失**（每次拒绝后正常 `scheduled for next day`）。自有房期（12:00–15:00）6 次成功 + 1 次 radar 失败（§7 #3）。
- 自有房：`FM15321640` 已重建（11:20:13 验证），11:21:03 起 `Playback started`（requester=Joyer），notice/topic/seat 正常；`expected_party_id` 为 `null`（重建后未写回 expected；与重启后行为下一轮观察）。
- 注：run52/run53 的 `/end` 在 guest 下 UI 效果仍未验证（本轮无 `/end`）。

### 5.2 #596 新功能（自动接受上座/上麦邀请弹窗）

**结论：仍未验证。** 全 `UShareIPlay.log`、24h、增量、chat 中：`已接受房主的上座邀请`=0、`已接受群主的上麦邀请`=0、`上座邀请弹窗`=0、`上麦邀请弹窗`=0、`seat_invite`=0、`mic_invite`=0、`invite_accept`=0、`auto_accept`=0、`InviteAccept`=0（另查 `已接受`/`上座邀请`/`上麦邀请`/`邀请弹窗`/`seat_invite_accept`/`mic_invite_accept`/`InviteAcceptDialog`/`invite_dialog` 均 0）。#596 运行约 14h29m41s，无真实邀请弹窗事件。

### 5.3 新增 P3 观察复现情况

- **08:01:08 播放就绪超时 W 对**：24h 内 1 次（08:01:08 `wait_for_playback_ready timed out after 5.0s: state=None, song=Cosmopolitan Life` + `Playback not ready within timeout, restoring microphone`，随后 `Set mic to 1`、08:01:12 Hidden 自愈）；**增量 0，未复现、未变频繁**。
- **08:26:37 座位身份冲突/幽灵重复 W 对**：24h 内 1 次（`_apply_snapshot:717 Seat identity conflict: '群主' read on seats [2, 6]` + `_apply_snapshot:762 Seat 2: clearing ghost duplicate`，随后重扫自愈）；**增量 0，未复现**。
- **新增 P3**：11:23:26 StaleElementReference Traceback（已捕获并重试成功，§3.7）；11:19–12:59 的离房重建/命令批次瞬态簇（§3.8）。
- **新增 P2 功能缺陷**：12:18/12:58 `/admin`(已是房管)→`/seat` 失败；11:30 `/admin`→`/recommend` 失败；15:00 radar 定时失败（§7）。

### 5.4 设备/Appium 稳定性与 N2 无守护

- 增量窗口：`getprop`=0、`Connection refused`=0、`UIA2`=0、`proxy`=0、`240000ms`=0、`broadcaster.py`=0、`TypeError`=0、`_init_driver`=0、`Service unavailable`=0；**均未复现**。新增 `Traceback`=1（11:23:26 StaleElementReference，非设备/Appium 掉线）。
- 24h 窗口内仍含历史 22:00 与 22:57–23:07 事件（`getprop`=1、`Connection refused`=1、`UIA2`=1、`proxy`=1、`240000ms`=1、`_init_driver`=2、`broadcaster.py`=1、`TypeError`=1，均 #594），已恢复、无复发。
- **N2 无守护仍成立**：`crontab -l` = `no crontab for tony`；`systemctl list-unit-files` 与 `systemctl --user list-unit-files` 均无 ushare/shareplay/soul 相关 unit（`no-system-units`/`no-user-units`）。

### 5.5 Timer

- 24h **33 次**触发（#594 11、#595 2、#596 20），整点单次/成组，无积压、无重复；`Loaded 33 timers from database`/`Loaded 33 timers on startup` 在 #594 22:04:37、#595 23:56:55、#596 00:34:31 各出现一次。
- 21:00/23:00 类延迟：23:07:26 三 timer（keyword_23_1/theme_sleep/timer_23）为 22:57–23:07 Appium 240s 超时后的历史延迟（#594）；00:00:10 两 timer 偏移 10s（#595）；本轮无新延迟。
- guest 下白名单拒绝与漏播：见 §5.1，8 次拒绝均为白名单拒绝，无漏播。
- 15:00 `keyword_15 /keyword run 雷达` 在自有房执行但 `_radio_radar_collect` 失败（两次尝试均 10s 超时，§7 #3）。
- 真机 `/timer stop` → 长间隔 → `timer` 路径仍未验证（本轮无该命令；11:22:19 用户 `/timer` 仅返回「功能已经在运行中」）。

### 5.6 回归与待验证

- **P4/AC-PROD 第 2 整点样本**：`rejected by song protection`=0（24h/增量）；24h `Playback started`=19（整点 requester=Timer，11:21/11:40 requester=Joyer 为操作者点播），增量 5；**仍缺其他用户竞争下的第 2 整点样本**。
- **#589/#592 脚本化真机 AC-E2E**：仍未做；#589 本轮**首次获得真机房主礼物样本**（HiGreg 2 件、Souffle 2 件；4 次 dispatch/4 次感谢，无重复 dispatch 回退）；#592/#593 无回退（锁内 W/E 25/2、TB_IN_LOCK=0、acquire/release 76/76 & 25/25）。
- **#587 `:next` 正序**：24h 2 样本（15:07:54→15:08:11 17s；16:46:30→16:46:43 13s）均正序；增量 0。
- **`play_mode_key`**：保持 W/I 观察；24h 5 条 = 1 W drift（12-17 17:00:17 list→random）+ 4 I self-heal（含 #596 03:00:39）；增量 0。
- **`Online users count mismatch` / `room_name_in_dialog`**：保持 D 级；24h 9/21，增量 1/9（#596 分别 2/9）。
- **01:00:57–01:01:43 UI 瞬态簇**：未复发（增量 0 同型簇）。

### 5.7 遗留观察

- `logs/160`（131 B，Dec 15 02:25）、`logs/\[W\]`（`os.listdir` 字面名 `'\\[W\\]'`，131 B）、`温莉搜索结果.txt`（56747 B，Sep 28 17:14）、旧 chat（`chat_2026-07-09_17-30-04.log` 27433023 B、`chat_2026-12-10_20-20-17.log` 21605 B、`chat_2026-10-15_23-37-50.log` 16079 B）**仍在且未清理/未读**。
- `config.local.yaml` 位于 `/home/tony/github.com/forchain/UShareIPlay/config.local.yaml`（mtime Dec 15 23:52）：`default_party_id: "FM15321640"`、`party_restart_minutes: 60`；`auto_accept_*` 未覆盖，保持原样。
- `logs/` 目录无其他新增遗留物（`ls -lb`/`os.listdir` 复核）。

---

## 6. 遗留观察项对照与问题分级

### 6.1 遗留观察项对照（run53 → run54）

| 编号/项 | run53 状态 | run54 状态与证据 | 判定 |
|---|---|---|---|
| 停机 05:48:58–08:02:38（8020s） | 已出窗口；无复发 | **仍在窗口外；#596/增量无复发** | 已出窗口（未复现） |
| 停机 22:00:08–22:04:37（269s） | 仍在 24h 窗口内；无复发 | **仍在 24h 窗口内**（#594）；22:04 后至 15:12 近 17h 无复发；Appium 仍 Dec 17 22:08:50 启动 | 仍存在（历史已恢复，无复发） |
| 控制台 `!stop` 暂停 | 24h 3 段（3893s）；已解除 | 同 3 段仍在 24h 窗口内（3893s）；当前未暂停；#596 0 暂停 | 状态未变（已解除） |
| **guest 房 FM16319751 占用** | P1 运营状态，持续约 10h10m | **已结束**：00:03:27→11:19:49 约 11h16m22s；房主关房→机器人 11:20:13 重建自有房 FM15321640；24h 45 条 guest 拒绝（全 I；#596 26）、增量 2；#596 8 次定时拒绝（白名单，无漏播）；无 `/end`/`end_party`；`room_state.json` 现 `{"expected_party_id": null}` | **已关闭（转为自有房；无待决策项）** |
| N2 无守护 | 已证实 | 复查：`no crontab for tony`；无 system/user unit | 仍存在（已证实） |
| Timer 跳过过期积压 | 24h 33 次；#596 12 次 | 24h 33 次；#596 20 次（8 guest 拒绝 + 11 成功 + 1 radar 失败）；无积压/重复；真机 stop 仍待验证 | 持续生效；新增 radar 失败（§7 #3） |
| #592/#593 脚本化 AC-E2E | 仍未做；无回退 | 仍未做；24h 锁内 W/E=25、TB_IN_LOCK=0；增量 25/25、scan_missed 32、LOCK_W_E=2；无回退 | 仍存在（未验证）；无回退证据 |
| #589 真机复测 | 仍未做；无样本 | **首次真机样本**：4 条 `Gift received from user`（HiGreg 两件、Souffle 两件）、4 次感谢、无重复 dispatch | 样本已获得（无回退）；脚本化 E2E 仍待做 |
| P4 / AC-PROD（≥2 整点） | 仍只 1 历史样本 | `rejected by song protection`=0、增量 0；24h Playback started 19；仍缺第 2 整点竞争样本 | 仍存在（未验证） |
| 聊天窗关闭兜底 W 对趋势 | 24h 9 对，增量 0 | 24h 6 对（#594 15:17–16:13），增量 0 | 仍存在（事件驱动观察） |
| `play_mode_key` drift | 24h 7（2 W + 5 I）；#596 1 I | 24h 5（1 W 历史 17:00:17 + 4 I）；#596 03:00:39 I；增量 0 | 保持观察（无新劣化） |
| `Online users count mismatch` / `room_name_in_dialog` | 全 D；#596 1/0 | 24h 9/21（全 D）；#596 2/9；增量 1/9 | 保持 D 级 |
| 22:57–23:09 Appium 240s 超时 + Timer 延迟 | 历史单次观察 | 仍在 24h 窗口内（#594 22:57:43–23:07:26，583s）；增量 0 | 未复现 |
| 21:01 playlist 失败重试 / 21:32 HTTP 500 | 历史单次 | 21:01 仍在 24h 窗口内（`retrying (`=1 #594）；增量无；#596 15:00 新 radio retry（§7 #3） | 未复现（旧） |
| #596 新功能生产观察 | 0 触发、未验证 | 14h29m 运行、n=3560、marker 全 0、TB1；仍未验证 | 持续观察（未验证） |
| 08:01:08 播放就绪超时 W×2 | 新增 P3 | 24h 1 次（历史）；**增量 0，未复现** | 未复现（保持 P3） |
| 08:26:37 座位身份冲突 W×2 | 新增 P3 | 24h 1 次（历史）；**增量 0，未复现** | 未复现（保持 P3） |
| 01:00:57–01:01:43 UI 瞬态簇 | 未复发 | 增量 0 同型簇 | 未复发（观察） |
| **11:19 离房/重建 + 11:19–12:59 W/E 簇** | — | 11:19:32 离房 → 11:20:13 自有房重建成功；11:19–12:59 事件簇 52 条 W/E（47W+5E，其中 1 条 E 含 1 条 TB） | **新增：重建成功，命令/UI 缺陷见 §7** |
| **12:18/12:58 `/admin`→`/seat` 失败簇** | — | 两次完全相同序列（间隔 40m27s）：`close_profile_card` 失败 → `expand_and_find_desks` E → `/seat` 回报失败；随后 press_back/风险元素恢复 | **新增 P2 可复现缺陷（§7 #1）** |
| **11:30 `/admin`→`/recommend` 失败** | — | E×2 + W×3，`Failed to open party settings panel`；11:31 重试成功；座检 `check_user_specific_seat` 展开面板未收起 | **新增 P2 功能缺陷（§7 #2）** |
| **15:00 `/keyword run 雷达` radar 失败** | — | `_radio_radar_collect` 两次尝试 `radar_song`/`radar_singer` 10s 超时（W×7）；历史多次复发；12-17 15:00 成功 | **新增 P2 功能缺陷（§7 #3）** |
| 11:23:26 StaleElementReference Traceback | — | notice 编辑中 `soul_webview` stale；已捕获并 1s 后重试成功 | **新增 P3（自愈，可观察/可选加固）** |
| 24h 可用性口径 | 99.69% / 95.18% | 99.69% / 95.18%（含 Appium 卡顿参考 99.01%）；增量 100% | 更新（无变化） |
| 段外复检 | +2497 B | 15:06:25→15:12:41 +2795 B/+31 行；15:17:49 主日志 374263 B/4065 行；3 条段外 W（15:13–15:14） | 更新（健康，无新异常） |

### 6.2 问题分级

- **P0**：无。
- **P1**：无活跃 P1 运营/停机问题；guest 房占用已结束（§5.1）；既有 22:00 停机 269s 仍在 24h 窗口内，已恢复、无复发（沿用历史 P1 运维观察，不计新发）。
- **P2（进入修复链）**：
  1. **`/admin` 已是房管者 → 同批 `/seat` 失败**（12:18 / 12:58 两次相同序列；`close_profile_card:669` W + `expand_and_find_desks:415` E + 用户失败回执；40m27s 复现）。
  2. **`check_user_specific_seat` 展开座位面板后未收起 → 随后 `/recommend` 打不开设置面板**（11:30 E×2 + W×3，11:31 单独重试成功；座检在 11:29:33、12:18/12:58 前均展开面板）。
  3. **15:00 定时 `/keyword run 雷达` → radio radar 失败**（`_radio_radar_collect` 两次尝试各 10s×2 超时，W×7；历史 07-31/08-31/09-17/11-20/12-03/12-04/12-16 同型失败，12-17 成功）。
- **P3（观察/待验证）**：
  - 11:23:26 StaleElementReference Traceback（#596 新增 1 条，已捕获并重试成功，TB_IN_LOCK=0）。
  - 11:19–12:59 其余 UI 瞬态：`react_to_page`、`No occupant`、`greet`、topic 限流/room_info 关闭回退、`close_button_1` 回退、`sweep`、notice stale、座位移动残留等（事件驱动，均已自愈）。
  - #596 新功能自动接受上座/上麦邀请弹窗（14h29m 无真实弹窗触发，未验证）。
  - 08:01:08 / 08:26:37 两对 W 未复现；01:00:57–01:01:43 UI 簇未复发。
  - 历史 22:00 停机/22:57–23:07 Appium 卡顿/21:01 playlist 失败等；`play_mode_key` drift；D 级计数；N2 无守护；P4 第 2 整点；#587/#589/#592 脚本化 E2E；真机 `/timer stop`→`timer`；guest `/end` UI 仍未验证。
  - `logs/160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat 未清理；`config.local.yaml` 未改。

### 6.3 本轮不修清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| guest 房占用（已结束）+ 24h 45 条 INFO 拒绝 + 8 次定时拒绝 | **不修（已自然结束；无需运维动作）** | 11:19:49 guest 结束、11:20:13 自有房重建；拒绝回执始终为 `[I]` 级、非 W/E；按 run52/run53 口径属 `:room` + 持久化 expected 的设计行为；本轮任务不执行 `/end` 或房间动作。 |
| 11:23:26 StaleElementReference Traceback（#596） | **不修（P3 观察；可选加固）** | 单次、已捕获、1s 内重试点击成功并完成 notice 更新；无连续/聚类；TB_IN_LOCK=0；run53 同型 `click_element_at` 亦未触发修复链。 |
| 08:01:08 / 08:26:37 P3 W 对；01:00 簇 | **不修（未复现）** | 增量 0 复发；均为事件驱动、当场自愈。 |
| 22:00 停机 269s / `_init_driver`×2 / `broadcaster.py:60` TypeError / Note9 getprop / Connection refused；22:57–23:07 Appium 240s 卡顿；21:01 playlist 失败 | **不修（历史单次/既有事故，已恢复；观察）** | 均 #594 历史，增量 0 复发；沿用 run48–run53 分类。 |
| `play_mode_key` drift、`Online users count mismatch`、`room_name_in_dialog`、聊天窗 W 对、进房瞬态 | **不修（沿用既有分类）** | 均事件驱动/自愈；D 级项保持 D；无劣化证据。 |
| N2 无守护 / P4 第 2 整点 / #587/#589/#592 脚本化 E2E / 真机 timer stop→start / guest `/end` UI | **不修（验证项）** | 需真实窗口/设备/运维动作；#589 本轮已获真机样本但脚本化 E2E 仍未做；本轮未投递命令。 |
| 遗留物 `160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat；`config.local.yaml` | **不动（观察）** | 任务纪律：不清理遗留物；`config.local.yaml` 只读（auto_accept 未覆盖保持原样）。 |

---

## 7. 修复链判定

### 7.1 判定：**进入修复链（A）**

逐条核对触发条件（任一满足即进入）：

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 周期性重复的 WARNING/ERROR | **否** | 24h 42 个 n≥2 签名全部事件驱动；增量 14 个 n≥2 签名集中在 11:19–12:59 离房重建/用户命令批次与 15:00 单次定时 radar 失败；12:18/12:58 间隔 40m27s 是同一用户两次入房发送同一批命令，不是时间/轮询驱动（§2.3）。guest 拒绝为 `[I]`，非 W/E。 |
| ② Traceback 增长 | **否（按增长/聚类口径）；边界：新增 1 条已捕获自愈 TB** | 24h TB=2（与 run53 持平：22:00 #594 历史 + 11:23:26 #596 新增）；增量=1；无连续/聚类/周期；`TB_IN_LOCK=0`；11:23:26 在第 2 次点击重试成功（§3.7）。若协调者按「#596 TB 0→1 即增长」严格口径，亦应纳入修复范围，但本报告不以 ② 为主触发。 |
| ③ 可复现的功能缺陷 | **是（成立）** | ①`/admin` 对已是房管者后同批 `/seat` 失败：12:18 与 12:58 两次逐条同型（8W+1E/次，间隔 40m27s），用户收到「Failed to apply for seat, because 座位面板按钮不在页面上…」；②11:30 `/admin`→`/recommend` 报「无法打开派对设置面板」（E×2+W×3），11:31 单独重试成功，根因含座检展开面板未收起；③15:00 定时 `/keyword run 雷达` 走 `_radio_radar_collect` 两次尝试均 10s×2 超时失败（W×7），历史多次同型，12-17 15:00 曾成功（§3.2/§3.8/§3.10）。 |
| ④ 需要修的 open issue（含 ready-for-agent） | **否** | 两个 `gh issue list` 查询均 `[]`（§4）。 |
| ⑤ 服务进程健康但行为异常 | **是（伴随 ③）** | 进程/Appium/adb 全程健康（PIDs 未变、日志推进、无停机/暂停），但用户命令与 15:00 定时命令在上述可复现序列下失败/错误回执；不是 guest 设计行为。 |

**结论：本轮进入修复链（A）。** 协调者请据此启动子节点 `run54-fix`（独立 worktree）。主触发为 ③（可复现功能缺陷），伴随 ⑤；② 为已捕获自愈观察项，不单独构成修复项；①/④ 不成立。

### 7.2 可直接交给 `run54-fix` 的待修清单

| # | 问题 / 级别 | 根因文件:行（建议定位） | 最小修复方向 | 复现与验证方式 | 应补测试 | issue |
|---:|---|---|---|---|---|---|
| 1 | `/admin` 已是房管者后同批 `/seat` 失败（P2；12:18/12:58） | `src/ushareiplay/modules/room/use_cases.py:870-913`（`_toggle_on_card` 在 label==`ADMIN_LABEL_DISMISS` 时抛 `AlreadyRoomAdmin`（877-880）；`manage_admin` 的 `finally` 调 `_close_admin_overlays`（910-913）只顺序调 `dismiss_admin_confirm`+`close_profile_card`）；`src/ushareiplay/modules/room/use_cases.py:663-673` `close_profile_card` 失败仅 W 不改道；`src/ushareiplay/adapters/outbound/appium/soul/online_drawer_driver.py:346-384` `dismiss_profile_card` 只试 `CLOSE_KEYS`（`online_drawer_driver.py` 循环 362 行；`modules/room/ports.py:110` = `('online_users_close','close_button')`）；随后 `seat` 在 `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:368-426`（413-416 E）因面板按钮不可见失败（`_toggle` W 在 `seat_panel_driver.py:289`） | 不允许「收不掉就保持原状」直接释放 UI 锁后让下一条命令踩浮层：① 在 `AlreadyRoomAdmin`（及 `close_profile_card` 返回 False）分支确保资料卡/抽屉真正收起后再返回；`dismiss_profile_card` 失败时按当前真机状态补试可用关闭键（含 `close_button_1` 等 `ADMIN_CONFIRM_CLOSE_KEYS`/`BLOCKING_OVERLAY_CLOSE_KEYS` 已有键，仍不盲按 back）或等待 toast/浮层消失；② `expand_and_find_desks` 的 `widget_unreachable` 分支在收不掉遮挡层时把明确失败原因传回调用方并阻止 `_toggle` 再报无效 W（可选）；③ 维持不盲按 back 约束（#426） | 真机/脚本：在自有房以**已是房管**的账号发送同一批 `/admin <该账号>` + `/seat`（或按 MessageQueue 顺序入队两条），观察 `close_profile_card:669` W、`expand_and_find_desks:415` E、用户收到 `Failed to apply for seat...`；修复后同序列应无 E/W，seat 成功或明确「已是房管」不破坏后续命令。对照 12:18、12:58 两段日志复算 | `tests/test_online_drawer_manager.py`：`AlreadyRoomAdmin` 路径 stub driver，资料卡保持打开/仅 `close_button_1` 可用时断言收尾重试并最终 `is_profile_card_open()==False` 后释放锁；`tests/test_seat_use_cases.py` / `tests/test_seat_off_command.py`：构造前序浮层未收起，断言 seat 不再以 `_toggle` 空转或无 W；新增 `ManageAdmin` 批量隔离回归用例 | 无（open issue 为空） |
| 2 | `check_user_specific_seat` 展开座位面板后未收起 → `/recommend` 打不开设置面板（P2；11:30） | `src/ushareiplay/modules/seat/use_cases.py:1239-1260`：`check_user_specific_seat` 1245 调用 `expand_and_find_desks()` 展开面板后在 1247/1258/1260 所有退出路径均无 `collapse_seats()`；`src/ushareiplay/modules/room/room_profile.py:1780-1784` `set_recommendation` 直接 `driver.open()`；`src/ushareiplay/adapters/outbound/appium/soul/room_profile.py:142-161` `is_open()` 在面板百叶/浮层遮挡时 `wait_for_any_element` 两次 timeout 各 10s，再 `wait_for_element_clickable(party_setting_button, 5)`（11:30:02/11:30:13 E + 11:30:18 W） | ① 在 `check_user_specific_seat` 用 `try/finally` 在所有退出路径收起它展开的座位面板（`await self.collapse_seats()`，含 `No occupant` 早退与异常路径；面板会话/锁一致）；② 如需同时防 `set_recommendation` 踩浮层：`SoulPartySettingsDriver.is_open` 改用更短/一次等待，或在 `set_recommendation` 前面板收起/浮层清理（不盲 back）。保持与现有 seat_check 单测及 UI 会话租赁语义一致 | 真机/日志：有预约座位的用户进入 → `check_user_specific_seat` 打印 `expanded seats for check`/`No occupant for seat N` W 后立即发 `/recommend`（或自动化同流程），修复前 11:30:02/13 E + `Failed to open party settings panel`；修复后应无 E/W、面板保持收起、`/recommend` 当次成功。对照 11:29–11:31 日志 | `tests/test_seat_check.py`：在 `No occupant` 与正常检测路径断言 `collapse_seats`/`_panel.collapse` 被调用（fake panel 记录状态）；`tests/test_room_profile.py` 或 recommend 单测：seat_check 展开后 `set_recommendation` 能一次打开设置面板（driver fake 检查无浮层/调用顺序） | 无 |
| 3 | 15:00 定时 `/keyword run 雷达` → radio radar `_radio_radar_collect` 两次 10s×2 超时失败（P2；15:00–15:01，历史多次） | `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py:1098-1105` `_radio_radar_collect` 顺序调用 `wait_for_element_clickable("radar_song")` 与 `wait_for_element_clickable("radar_singer")`（默认 10s/个；15:00:21/31 与 15:00:48/58 超时）；触发端 `_radio_specs` 761-765 与 `_radio_radar_trigger`（1093-1096，仅 click radar nav 后立即 collect，无页面就绪等待）；无针对 radar 通道的测试（`tests/test_radio_seam.py` 覆盖其他通道/`_radar_trigger`） | ① 在 `_radio_radar_trigger` 后等待雷达页稳定（例如 `wait_for_any_element(['radar_song','radar_singer'], timeout=…)` 或有限轮询等待任一出现再读两个，而不是先顺序吃两个 10s）；② 单次内已由 `execute:264` 重试一次；可评估二次重试前重新 `switch_to_app`/回首页再进 radar，或把失败原因保留为可诊断日志；③ 核对当前 QQ Music radar 页真实节点（真机 page_source/dump）确认 `radar_song`/`radar_singer` 定义是否漂移；不改变成功路径的播放/广播语义 | 真机：`/radio radar`（或等待/模拟 15:00 `keyword_15 /keyword run 雷达`）在雷达页渲染慢/布局变化时复现；修复后日志应出现成功 `Playback started: mode=radio,...` 且无 `Failed to locate radar song or singer elements`；用 12-17 15:00 成功日志与 12-18 15:00 失败日志对照；历史失败 07-31/08-31/09-17/11-20/12-03/12-04/12-16 | `tests/test_radio_seam.py`：fake finder 场景——radar_song 延迟 12s（旧实现 10s 超时失败）应改为一次组合等待/重试后成功；radar 页仅 radar_singer 先出现再 song；超时后返回明确 `PlaybackOutcome.failed` 且不误报 started；覆盖 `_radio_radar_enter/_trigger/_collect` | 无 |
| 4（P3 可选） | 11:23:26 `click_element_at` 抛 StaleElementReference Traceback（notice 编辑 soul_webview） | `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:126-148`（`size = element.size` 在 StaleElementReferenceException 时抛出整段 Traceback 并以 `[E]` 记录；当前由调用方下一拍重试成功） | 可选：在 `click_element_at` 内部捕获 `StaleElementReferenceException` 并返回 False/重找一次（日志降为 W 或保持单条，不带整段 Traceback），或在 notice 流程点击 `soul_webview` 前等待可交互/重找元素；不改变其他异常语义 | 真机 notice 更新：输入 notice 确认后点击关闭公告，旧实现会在 11:23:26 打 E Traceback、下一次点击成功；修复后无 E Traceback、notice 成功。对照 11:23:24–11:23:29 日志 | `tests/test_gesture_handler.py`（若存在/新增）：模拟 element.size 抛 StaleElementReferenceException，断言不抛未捕获异常、返回 False/重试一次成功；`tests/test_room_profile.py` notice 更新路径无 Traceback | 无 |

- 修复后请沿用现有测试套件并补上述测试；`run54-accept` 需在真机上重放：
  1. 已是房管账号同批 `/admin` + `/seat`（应无 `close_profile_card:669` W、无 `expand_and_find_desks:415` E、seat 正常）；
  2. 有预约座位用户进房（座检）后立刻 `/recommend`（应无 E/W、一次成功）；
  3. `/radio radar`（或 15:00 `keyword_15` 定时）在雷达页正常/慢加载下均成功（无 `Failed to locate radar song or singer elements`）。

### 7.3 边界说明

- 本轮**没有**把 guest 状态判为代码缺陷：guest 已自然结束，且拒绝回执全程 `[I]` 级、非周期性 W/E；任务书所述「guest 房占用按 run52/run53 口径不判为代码缺陷」继续成立。
- 本轮 A 判定基于真实日志中**用户可见的重复失败**（两次逐条同型 + 历史复发），不是为产出制造修复；修复建议均指向现有代码位置与可复现命令序列，#4 明确标为 P3 可选观察项，不与主修复混为一谈。
- 不应通过「静默吞掉失败」或「盲按返回」来修：`#426` 约束仍在（房间主界面 back 会退出派对）；最小修复应保证 UI 状态收尾/等待就绪后命令能完成，或如实回报失败并在下次命令前清理状态。
- 无 open issue，故待修清单无 issue 编号；不关闭任何 issue。

---

## 8. 下一轮关注点

1. **修复链验证（首要）**：确认协调者启动 `run54-fix`（独立 worktree）并落地 §7.2 三项 P2 修复 + 测试；下一轮在真机日志复核 12:18/12:58 同批 `/admin`+`/seat`、11:30 座检后 `/recommend`、15:00 radar 三类是否存在；关注修复是否引入 `close_profile_card`/`expand_and_find_desks` 新 W/E 或盲 back 退房。
2. **自有房稳定性与 guest 结束后的状态**：持续核查 `data/room_state.json`（现 `null`）、`Room verified`（FM15321640）、重启后 expected 为 null 时的建房/进房行为；若未来再次出现 `:room`/`/end`，按 run53 §5E 机制记录（`/end` 在 guest 下 UI 效果仍未验证）。
3. **#596 新功能**：等待真实上座/上麦邀请弹窗，检索 `已接受房主的上座邀请`/`已接受群主的上麦邀请`、`seat_invite_*`/`mic_invite_*`、弹窗接受/取消按钮；当前 14.5h 仍 0 触发。
4. **P3 观察**：11:23:26 类 `click_element_at` StaleElementReference 是否复发/增多；08:01:08 / 08:26:37 两对 W 是否复发；01:00 UI 簇是否复发；11:19–12:59 其它 UI 瞬态（greet、No occupant、topic 限流、sweep、座位移动残留）是否随修复减少。
5. **设备/Appium**：Note9 adb `getprop` 超时、Appium connection refused、240s UIA2 proxy 超时、`broadcaster.py:60` TypeError、`_init_driver` 掉线是否复现；N2 无守护（crontab/systemd）继续核查。
6. **Timer**：继续核查整点单次触发、`Loaded 33 timers`、21:00/23:00 延迟、15:00 radar 命令；等待真实 `/timer stop` → 长间隔 → `timer` 路径；自有房下 `keyword/theme/notice/playlist/radio` 全量成功率。
7. **回归与待验证**：P4/AC-PROD 第 2 整点竞争样本；#589 真机样本已出现（持续观察，补脚本化 AC-E2E）；#592/#593 脚本化真机 AC-E2E；#587 `:next` 正序；`play_mode_key` 保持 W/I 观察；`Online users count mismatch`/`room_name_in_dialog` 保持 D 级。
8. **遗留物**：`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 不清理；`config.local.yaml` 的 `auto_accept_*` 未覆盖保持原样（现路径为仓库根下 `UShareIPlay/config.local.yaml`）。

---

## 9. 本轮量化总结（一句话）

24h（n=7451）W171/E29/TB2，增量（n=2306）W54/E5/TB1，无周期性 WARNING/ERROR；基础设施健康、无恢复、无停机增长，guest 于 11:19:49 自然结束（约 11h16m22s）并重建自有房 FM15321640；#596 新功能 marker 全 0 仍未验证，#589 首获 4 件真机房主礼物样本且无重复 dispatch；24h 进程可用性 99.69%（含暂停 95.18%，含 Appium 卡顿参考 99.01%）、增量 100%；无 open issue；**判定 A 进入修复链**（2 个可复现命令/UI 缺陷 + 15:00 radar 定时失败历史复发，另 1 条已自愈 Traceback 列为 P3）。

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；完整清单见健康报告 §4）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines <N>
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_snap.sh> | base64 -d > /tmp/run54_snap.sh && bash /tmp/run54_snap.sh > /tmp/run54_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run54_snap1.done"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run54_snap1.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_probe.sh> | base64 -d > /tmp/run54_probe.sh && bash /tmp/run54_probe.sh > /tmp/run54_probe.out 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_probe2.sh> | base64 -d > /tmp/run54_probe2.sh && bash /tmp/run54_probe2.sh > /tmp/run54_probe2.out 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_analysis.py> | base64 -d > /tmp/run54_analysis.py && python3 /tmp/run54_analysis.py > /tmp/run54_an.out 2>&1 && echo DONE_AN > /tmp/run54_an.done"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run54_an.out"（及多区间 sed 256/380/455/548/606/781/918/1015/1160/1263/1330 等）
herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run54_snap.sh > /tmp/run54_snap2.out 2>&1 && echo DONE_SNAP2 > /tmp/run54_snap2.done"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run54_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_ctx.py> | base64 -d > /tmp/run54_ctx.py && python3 /tmp/run54_ctx.py > /tmp/run54_ctx.out 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run54_ctx.out"（及 120-210/210-360/360-510/510-650/650-766/766-998/998-1115/1109-1185）
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_probe3.sh> ... && cat /tmp/run54_probe3.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_probe4.sh> ... && cat /tmp/run54_probe4.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <b64 run54_probe5.sh> ... && cat /tmp/run54_probe5.out"
herdr --machine ushare-play-103 pane run w1:pA "awk 'NR<1015 && /^SIG n=/' /tmp/run54_an.out | wc -l; ... sed -n '918,946p' /tmp/run54_an.out; grep -n 'play_mode_key' ..."
herdr --machine ushare-play-103 pane run w1:pA "sed -n '52,178p' /tmp/run54_an.out | grep -E '^(SIG n=|  TEXT)' > /tmp/run54_sig24.out; cat /tmp/run54_sig24.out"
```

本地只读：`gh auth status`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,createdAt`；`gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --json number,title,labels`。

