# run52 巡检报告（24h 日志复核 + 增量复核 + issue 巡检 + 回归复核 + §5 A~E 结论 + 修复链判定）

- 主控 task：`task_67f91c27d3b1`；dispatch：`ctx_64443f9ba4a8`；轮次：run52（2026-12-18 05:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-18 05:06:07 CST`**（窗口终点）→ 复检快照 **`2026-12-18 05:15:41 CST`**（间隔 9m34s），见 [run52-health-report.md](./run52-health-report.md) §2。
- 本轮 24h 分析窗口：**`12-17 05:06:07 → 12-18 05:06:07 CST`**（86,400s，按日志时间戳裁剪）。
- 本轮增量窗口：**`12-18 00:55:01 → 12-18 05:06:07 CST`**（15,066s，约 4h11m06s；run51 验收节点最后读取截止点 → 本轮首轮快照）。
- 当前构建 = **#596（`38a22d7a7979d21d9351b60887fb558ee4b1041d`，PR #596，`feat(ui): 自动接受上座与上麦邀请弹窗 (#596)`，提交 12-18 00:33:27，进程 00:34:18 启动/日志 00:34:31 起）**；#595（`e32ed2c`）段为 `23:56:55–00:04:46`；#594（`0b4dc2f`，Timer 修复）为 05-48-58/22-00-08/23-23-30 三段。
- 文件映射核对（相对任务书的修正）：**`UShareIPlay_2026-12-18_00-04-46.log` = #595 段（23:56:55–00:04:46）**；**`UShareIPlay.log` = #596 段（00:34:31–，当前）**，并非 #595 的延续；00:04:46–00:34:18 为 `!stop` 暂停空窗（无日志）。`UShareIPlay_2026-12-17_05-48-58.log`（本窗口内 05:08:12–05:48:58）、`22-00-08.log`、`23-23-30.log` 均为 #594。
- **关键结论（本轮）**：
  1. **基础设施/进程健康**：两次快照 Appium 200/ready、adb 双设备、SharePlay PIDs `2913756/2913777/2913780` 与 HEAD `38a22d7` 均未变，主日志 57892→59219 B（+1327 B）持续推进；**未做恢复**。当前无暂停（#596 段 `toggle_paused`=0）。
  2. 24h 窗口 **n=7236，W=142 / E=65 / Traceback=2**；增量窗口 **n=391，W=7 / E=1 / Traceback=0**。**无周期性 WARNING/ERROR**：#596 的 7W+1E 全部集中在 `01:00:57–01:01:33` 一次 36s 的 UI 瞬态簇（与 23:07–23:08 同型），随后 01:01:35–43 自愈；24h 大批量 E 仍为既有 05:47–05:48 `_init_driver`×36。
  3. **5 小时 guest 状态实锤（§5）**：机器人自 `00:03:27` 进入他人房间 `FM16319751`（Chainer 的 `:room FM16319751`），自有派对 `FM15321640` 于 00:03:05–06 被该流程关闭；`!stop` 暂停后、#596 于 00:34:18 重启时按持久化的 `expected_party_id=FM16319751` 直接 `Room verified at startup: FM16319751`，**留在 guest 是当前设计行为**（非自愈失败、非代码缺陷）。24h guest 拒绝回执共 **34 条**（全 `[I]`）：#594 12（23:12）、#595 7（00:04）、#596 15（00:35–05:00）；#596 期间 6 次定时触发中 **5 次被 guest 拒绝**（theme_1、keyword_1/2/4/5），1 次 playlist 成功（03:01:05），无漏播。自有房间关闭后的重建路径存在且 23:14 已生产验证（`planet_tab`→`join_party`→`派对关闭了`→新建），无「房间关闭后无人重建」死角。
  4. **#596 新代码生产观察**：部署后运行约 4.5h（00:34:31–05:03:41，526 条），`Traceback=0`，新代码 marker（已接受上座/上麦邀请、弹窗按钮不可点）**全部 0 次**（期间无邀请弹窗事件，功能未触发），座位/麦位状态正常、术语正确；01:00:57–01:01:33 的 W/E 与新增事件无关。结论：生产稳定但新功能**未验证**。
  5. **修复链判定：不进入修复链**（无周期性 W/E、Traceback 无增长、无复现缺陷、无 open issue；guest 行为属设计内/运营状态，需协调者/运维决策，不是代码修复项；§7）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**7236**，D=2964 / I=3963 / **W=142 / E=65** / C=102，`Traceback`=**2** | #594 n=6178（W109/E58/TB2；05-48-58 78、22-00-08 4804、23-23-30 1296）+ #595 n=532（W26/E6/TB0）+ #596 n=526（W7/E1/TB0）；chat n=439（I=404 / C=35 / W=0 / E=0 / TB=0）（§2.1）。 |
| 增量窗口日志（00:55:01→05:06:07） | n=**391**，D=78 / I=301 / **W=7 / E=1** / C=4，`Traceback`=**0**（全部 #596） | 首条 00:56:22、末条 05:03:41；chat n=51（I=49 / C=2）（§2.2）。 |
| 巡检窗口内停机 | **无（05:06:07–05:15:41 无 `Application stopped`/重启/暂停）** | 两快照 PIDs/HEAD 未变；#596 段 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1、`toggle_paused`=0。 |
| 24h 内停机事故 | **两段历史非计划停机**：05:48:58–08:02:38 **8020s**（既有 run48）；22:00:08–22:04:37 **269s**（既有 run51）；巡检前均已恢复，本轮无复发 | 05-48-58 末条/22-00-08 首条；22-00-08 末条/23-23-30 首条（§2.4）。 |
| 24h 控制台暂停 | 3 段合计约 **3893s**：23:19:33–23:21:13（100s）、23:23:28–23:56:55（2007s，止于 #595 启动）、00:04:45–00:34:31（1786s，止于 #596 启动）；**当前已解除** | `!stop`/`toggle_paused`/`paused by !stop`；#596 段无暂停（§2.4）。 |
| **周期性 WARNING 判定** | **无周期性 WARNING/ERROR【已证实】** | 24h 35 个 n≥2 签名全为事件驱动（设备掉线、聊天窗兜底、进房座位/greet、Appium 超时级联、主题限流、切房/建房、启动重建）；增量 8 条 W/E 全在 01:00:57–01:01:33 一个簇，之后近 4 小时 0 W/E（§2.3）。 |
| 24h 可用性 | **进程可用性 90.41%**（(86400−8289)/86400）；含控制台暂停约 3893s = **85.90%** | 8020+269=8289s；无单独计划部署停机（#595/#596 重启落在暂停窗口内）（§2.4）。 |
| 增量可用性 | **进程 100.00%**（15,066s 内无停机、无暂停） | 仅 303–381s 歌曲播放间隔 gap（非停机）（§2.4）。 |
| Timer（#594/#596） | #594 修复继续生效；24h 共 **30** 次触发（整点单次，无积压/无重复；23:00 三个仍因既有 Appium 240s 超时延至 23:07:26 单次）；#596 段 6 次：**5 次因 guest 被拒（INFO）、1 次 playlist 成功** | `Loaded 33 timers`（00:34:31）；01/02/03/04/05 整点逐条见 §3.2/§5D。 |
| 房间/派对事件 | #596 启动直接 `Room verified at startup: FM16319751`（guest，按持久化 expected）；当前仍在 guest；自有 `FM15321640` 已关闭；guest 状态见 §5 | `data/room_state.json`=`{"expected_party_id":"FM16319751"}`（mtime 00:03:27）；日志 00:03:05–06 结束自有派对、00:03:27 进入 FM16319751、00:34:32 验证（§5）。 |
| **Traceback 趋势** | **无增长：24h=2（均 #594：12:03:12 既有 + 22:00:05 既有单次）；增量=0；#595=0；#596=0** | `TB_IN_LOCK=0`；StaleElementReferenceException=1（12:03:12 同一事件）；§3.7。 |
| #596 新代码生产观察 | **运行稳定；新功能未触发/未验证** | 526 条（D108/I406/W7/E1/C4/TB0）；7W+1E 为 01:00:57–01:01:33 既有 UI 瞬态（collapse_seats/message_list/input_box）；invite marker 全 0；座位 5 次 FocusSeatObservation 布局正常；§3.9。 |
| 增量新事件 | 01:00 guest 定时失败×2；01:00:57–01:01:43 UI 瞬态簇（7W+1E，自愈）；01:40/01:58/01:59 guest 拒绝；02:00/04:00/05:00 定时失败；02:01:48 自然语言回复正常；03:00 playlist 定时成功；03:00:39 play_mode_key self-heal | 逐条见 §3.8。 |
| #592/#593 回归 | **无回退证据；脚本化 AC-E2E 仍未做** | 24h `chat_backfill` acquire=89/release=89（#594）+1/1（#595）；#596 acquire/release=0 但 `_scan_missed_history`=6（guest 分支 `chat_scan_session` 不取锁，按设计）；锁内 W/E 24h=30（#594B19/#594C11）、增量=0、TB_IN_LOCK=0（§3.3）。 |
| #589 回归 | **无回退证据；24h/增量均无房主礼物/热力样本** | `Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0、`cumulative_heat`=0；chat 礼物播报 14 条（均为普通 `送给` 格式，非房主直送），增量 0（§3.4）。 |
| #587 回归 | **未回退（24h 5 次样本均正序；增量 0 样本）** | 09:27:04→20（16s）、10:41:35→53（18s）、14:33:37→54（17s）、15:07:54→08:11（17s）、16:46:30→43（13s）；`Clicked next button`=5、`正在添加`=10（均 #594）；§3.5。 |
| P4 / AC-PROD | **24h 0 次拒绝、增量 0；`retrying (` 1 次为 #594 21:01 playlist 失败重试；仍缺第 2 整点** | `rejected by song protection`=0；24h `Playback started`=21，所有整点均为 requester=Timer（09–20 整点 + 次日 03:00），无其他用户竞争样本；§3.6。 |
| `play_mode_key` / D 级项 | 24h `play_mode_key`=8（2 次 W drift：15:00:21、17:00:17；6 次 I self-heal）；增量仅 1 条 I（03:00:39）；`Online users count mismatch` 24h=8（全 D、#596=0）；`room_name_in_dialog` 24h=26（全 D、#596=0） | check2 + KEY_PATTERNS（§3.6）。 |
| issue 巡检 | **无 open issue（两个查询均 `[]`）** | 2026-12-18 05:2x CST 本地只读 `gh issue list`，活跃账号 `forchain`（§4）。 |
| **§5 A~E** | A 影响 5h12m、24h 34 回执；B 设计内（非缺陷）；C 无死角（23:14 已证自愈）；D 非 W/E（INFO、1/1 processed），5 次定时被拒但无漏播；E 需运维/协调者决定，本阶段未动手 | §5 逐条。 |
| **修复链判定** | **不进入修复链** | §7。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由时间/轮询驱动（周期性）= 周期性 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项；单次连续事故引发的重试/超时级联单列并按根因判定。可复现功能缺陷、Traceback 增长、服务行为异常（进程健康）也构成修复链触发条件（§7）。
- 签名归一化：数字替换为 `N`，在 W/E 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。Appium `Stacktrace:`/工具超时堆叠不计入 `Traceback`。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，不是消息实际发送时刻；不据此推断发送延迟或用户行为。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；跨文件 transition gap 同判。`!stop` 暂停（进程存活）不计停机，但单列。
- **guest 回执口径**：`send_screen_message:63 - Silent command suppressed screen message: ... 当前处于他人房间，仅支持点歌功能，群管理功能已禁用` 为 `[I]` 级命令拒绝回执，按被拒绝的命令类型归并；不是 W/E，不计入 W/E 签名表/周期性 W/E 判定，但作为行为观察项在 §5 单列。
- 文件映射：`UShareIPlay_2026-12-17_05-48-58.log` / `22-00-08.log` / `23-23-30.log` = #594；`UShareIPlay_2026-12-18_00-04-46.log` = #595（23:56:55–00:04:46）；`UShareIPlay.log` = #596（00:34:31–05:03:41）。文件名截止时刻为写入时刻，窗口按日志时间戳裁剪。
- 面板清单见 health-report §1（`w1:p1` appium、`w1:pB` run.sh focused、`w1:p9`/`w1:pA` 仓库 shell、`w1:p5`/`w1:pC` logs shell、`w1:p3` tail chat、`w1:p6` sqlite_web、`w2:p1` ChainerTrader）。

---

## 2. 本轮两个窗口

### 2.1 24h 窗口 `12-17 05:06:07 → 12-18 05:06:07`（86,400s）

原始输出（`/tmp/run52_an.out` 节选）：

```text
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#596 n=526 D=108 I=406 W=7 E=1 C=4 TB=0 first=12-18 00:34:31 last=12-18 05:03:41
UShareIPlay_2026-12-17_05-48-58.log build=#594 n=78 D=14 I=28 W=0 E=36 C=0 TB=0 first=12-17 05:08:12 last=12-17 05:48:58
UShareIPlay_2026-12-17_22-00-08.log build=#594 n=4804 D=2143 I=2530 W=57 E=8 C=66 TB=2 first=12-17 08:02:38 last=12-17 22:00:08
UShareIPlay_2026-12-17_23-23-30.log build=#594 n=1296 D=530 I=675 W=52 E=14 C=25 TB=0 first=12-17 22:04:37 last=12-17 23:23:30
UShareIPlay_2026-12-18_00-04-46.log build=#595 n=532 D=169 I=324 W=26 E=6 C=7 TB=0 first=12-17 23:56:55 last=12-18 00:04:46
=== BUILD_STATS ===
#594 n=6178 D=2687 I=3233 W=109 E=58 C=91 TB=2
#595 n=532 D=169 I=324 W=26 E=6 C=7 TB=0
#596 n=526 D=108 I=406 W=7 E=1 C=4 TB=0
TOTAL n=7236 D=2964 I=3963 W=142 E=65 C=102 TB=2
=== CHAT_STATS ===
chat.log n=57 D=0 I=55 W=0 E=0 C=2 TB=0 first=12-18 00:35:18 last=12-18 04:51:18
chat_2026-12-17_21-45-12.log n=311 D=0 I=292 W=0 E=0 C=19 TB=0 first=12-17 08:03:24 last=12-17 21:45:12
chat_2026-12-17_23-23-01.log n=63 D=0 I=52 W=0 E=0 C=11 TB=0 first=12-17 22:07:28 last=12-17 23:23:01
chat_2026-12-18_00-04-33.log n=8 D=0 I=5 W=0 E=0 C=3 TB=0 first=12-17 23:59:53 last=12-18 00:04:33
CHAT_TOTAL n=439 D=0 I=404 W=0 E=0 C=35
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 14  [Heat contribution] = 0  [GIFT] = 0  [+16666] = 0  [+9999] = 0  [+99990] = 0  [skip] = 0  [cancelled by administrative] = 0  [souler[] = 153
```

| 文件 | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-17_05-48-58.log` | **#594A** | 78 | 14 | 28 | 0 | 36 | 0 | 0 | 12-17 05:08:12→05:48:58（文件首部 00:52 起在窗外） |
| `UShareIPlay_2026-12-17_22-00-08.log` | **#594B** | 4804 | 2143 | 2530 | 57 | 8 | 66 | 2 | 12-17 08:02:38→22:00:08 |
| `UShareIPlay_2026-12-17_23-23-30.log` | **#594C** | 1296 | 530 | 675 | 52 | 14 | 25 | 0 | 12-17 22:04:37→23:23:30 |
| `UShareIPlay_2026-12-18_00-04-46.log` | **#595** | 532 | 169 | 324 | 26 | 6 | 7 | 0 | 12-17 23:56:55→12-18 00:04:46 |
| `UShareIPlay.log` | **#596（当前）** | 526 | 108 | 406 | 7 | 1 | 4 | 0 | 12-18 00:34:31→05:03:41 |
| **合计** | — | **7236** | **2964** | **3963** | **142** | **65** | **102** | **2** | — |

**小时分布（24h）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-17 05（05:06 起） | 78 | 14 | 28 | 0 | 36 | 0 | 0 |
| 12-17 06–07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 12-17 08 | 157 | 31 | 125 | 0 | 0 | 1 | 0 |
| 12-17 09 | 694 | 345 | 336 | 10 | 0 | 3 | 0 |
| 12-17 10 | 431 | 216 | 207 | 2 | 0 | 6 | 0 |
| 12-17 11 | 471 | 209 | 245 | 6 | 3 | 8 | 0 |
| 12-17 12 | 290 | 118 | 167 | 2 | 1 | 2 | 1 |
| 12-17 13 | 226 | 92 | 129 | 1 | 0 | 4 | 0 |
| 12-17 14 | 400 | 184 | 202 | 7 | 1 | 6 | 0 |
| 12-17 15 | 704 | 352 | 326 | 12 | 0 | 14 | 0 |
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
| 12-18 05（至 05:06） | 9 | 0 | 9 | 0 | 0 | 0 | 0 |

（各小时 n 合计 7236；06/07 为既有 05:48–08:02 停机期；22:00–22:04 停机体现在 22 时内；00 时含 #595 尾部与 #596 重启后。）

**W/E 签名聚合（24h 全部 n≥2 签名，共 35 个；n≥2 合计 175 条，n=1 共 32 条，合计 207 = W142 + E65）**：

| # | 签名（数字归一为 N，过长截断） | 级别 | 24h 次数 | 构建 / 时间（CST） | 定性 | 增量次数 |
|---:|---|---|---:|---|---|---:|
| 1 | `_init_driver:N - 初始化 Appium Remote Driver 失败: ... Unable to find an active device or emulator with OS N` | **E** | **36** | #594 36：12-17 05:47:56–05:48:57（每 1–3s） | 既有 05:48 设备掉线重试风暴（单次事故） | 0 |
| 2 | `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 13 | #594 8（09:02:48…23:21:27）；#595 4（23:57:07–00:03:32）；#596 1（01:01:33） | 未知页/暂停/启动/切房自动返回；事件驱动 | 1 |
| 3 | `_handle_occupied_seat:N - No occupant for seat N` | W | 12 | #594 11（11:21:26…23:17:18）；#595 1（00:00:27） | 进房/座位检查瞬态 | 0 |
| 4 | `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back...` | W | 9 | #594 9：10:43:19–16:13:34 | `chat_backfill` 锁内兜底；事件驱动 | 0 |
| 5 | `handle:N - Failed to find greet button` | W | 9 | #594 7（11:21:26…22:49:36）；#595 2（00:00:27,00:04:33） | 进房 greet 瞬态 | 0 |
| 6 | `wait_for_any_element:N - wait_for_any_element: ['item_left_back', ... 'activity_back'] 超时未找到任何元素` | E | 9 | #594 6（23:10:30–23:22:45）；#595 3（00:02:57–00:03:11） | `room`/切房导航未知页 | 0 |
| 7 | `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 9 | 与 #4 同刻（#594） | 与 #4 成对 | 0 |
| 8 | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 6 | #594 5（11:30:16,23:09:34,23:12:13,23:16:57,23:23:30）；#595 1（00:04:28） | `chat_backfill` 锁内最大滑动自愈 | 0 |
| 9 | `ensure_closed:N - close_drawer did not close room info window, falling back to press_back` | W | 4 | #594 3（09:06:37,23:08:46,23:16:36）；#595 1（00:00:06） | 房间信息窗收起兜底；事件驱动 | 0 |
| 10 | `wait_for_element:N - Element close_button_N:...iv_close not found within N seconds` | W | 4 | 同 #9 时刻 | 与 #9 同批 | 0 |
| 11 | `wait_for_element:N - Element room_info_close:...iv_close not found within N seconds` | W | 4 | 09:06:33,23:08:42,23:16:32,00:00:02 | 与 #9 同批 | 0 |
| 12 | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N seconds` | W | 4 | 09:06:35,23:08:45,23:16:35,00:00:05 | 与 #9 同批 | 0 |
| 13 | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N.N seconds` | W | 4 | #594 4：12:58:39,14:01:44,18:12:38,20:58:37 | 资料卡/确认框收起回退；事件驱动 | 0 |
| 14 | `wait_for_element_clickable:N - Clickable element room_info_close:...iv_close not found within N seconds` | W | 4 | 09:06:32,23:08:41,23:16:31,00:00:01 | 与 #9 同批 | 0 |
| 15 | `_classify:N - Update topic too frequently, hide edit topic dialog` | W | 3 | #594 2（09:06:29,23:16:28）；#595 1（23:59:58） | 主题更新频率限制；事件驱动 | 0 |
| 16 | `_flush_row:N - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | W | 3 | 09:06:37,23:16:36,00:00:06 | 与 #15 成对 | 0 |
| 17 | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 3 | #594 3：23:07:27,23:07:29,23:09:09 | 既有 Appium 240s 超时后 UI 失同步 | 0 |
| 18 | `send_message:N - cannot find input box entry, might be in loading` | E | 3 | #594 1（23:08:01）；#595 1（00:04:45）；#596 1（01:01:30） | 未知页/切房/guest 聊天扫描瞬态；均自愈 | 1 |
| 19 | `try_enter_existing_party:N - 派对关闭了` | W | 3 | #594 2（09:02:56,23:14:05）；#595 1（23:57:47） | 真阳性（自有派已关闭→重建） | 0 |
| 20 | `wait_for_element_clickable:N - Clickable element input_box_entry:...tvChat not found within N seconds` | W | 3 | 与 #18 同刻 | 与 #18 成对 | 1 |
| 21 | `_playlist_enter:N - Failed to query music in playlist` | W | 2 | #594 2：21:01:37,21:02:05 | 21:01 playlist 定时首试+重试失败（单次命令） | 0 |
| 22 | `execute:N - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌...` | W | 2 | 与 #21 同刻 | 与 #21 成对 | 0 |
| 23 | `expand_and_find_desks:N - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | E | 2 | #594 2：14:02:46,23:09:08 | 弹窗/页面覆盖时座位重扫失败；单次事件 | 0 |
| 24 | `grab_mic_and_confirm:N - Error grabbing mic: 'NoneType' object has no attribute 'click'` | E | 2 | #594 1（23:11:01）；#595 1（00:03:27） | guest/未知页抢麦入口缺失；单次 | 0 |
| 25 | `handle:N - Risk element collapse_seats found in page_source but not clickable` | W | 2 | #594 1（23:08:58）；#596 1（01:00:57） | 风险元素收起座位暂不可点；事件驱动 | 1 |
| 26 | `invite_user:N - Target party FMN is closed or not found, restoring previous party` | W | 2 | #594 2：23:22:03,23:22:54 | 旧构建 room 目标判定（#595 前）；单次 | 0 |
| 27 | `scroll_container_until_element:N - scroll_container_until_element: 容器未找到: message_list` | W | 2 | #594 1（23:07:50）；#596 1（01:01:19） | UI 瞬态（切换/聊天扫描）；事件驱动 | 1 |
| 28 | `wait_for_any_element:N - wait_for_any_element: ['party_online', 'room_card', ...] 超时` | E | 2 | #594 2：23:22:03,23:22:54 | 与 #26 成对 | 0 |
| 29 | `wait_for_any_element:N - wait_for_any_element: ['party_setting_title', 'party_setting_button'] 超时` | E | 2 | #594 2：11:20:14,11:20:24（间隔 10s） | 单次 recommend 用户命令首试失败，11:21 重试成功 | 0 |
| 30 | `wait_for_element:N - Element message_list:...rvMessage not found within N seconds` | W | 2 | #594 1（23:07:50）；#596 1（01:01:19） | 与 #27 同批 | 1 |
| 31 | `wait_for_element:N - Element search_entry:...sub_edit_text not found within N seconds` | W | 2 | #594 2：21:01:37,21:02:05 | 与 #21 成对 | 0 |
| 32 | `wait_for_element_clickable:N - Clickable element collapse_seats:... not found within N seconds` | W | 2 | #594 1（23:08:58）；#596 1（01:00:57） | 与 #25 成对 | 1 |
| 33 | `wait_for_element_clickable:N - Clickable element confirm_end:... not found within N seconds` | W | 2 | #594 1（23:10:50）；#595 1（00:03:17） | 退出房间确认框缺失；单次 | 0 |
| 34 | `wait_for_element_clickable:N - Clickable element grab_mic:...ivUpSeat not found within N seconds` | W | 2 | #594 1（23:11:01）；#595 1（00:03:27） | 与 #24 成对 | 0 |
| 35 | `wait_for_element_clickable:N - Clickable element message_list:...rvMessage not found within N seconds` | W | 2 | #594 1（23:07:39）；#596 1（01:01:08） | 与 #27 同批 | 1 |

- **n=1 共 32 条（#594 24 条、#595 8 条、#596 0 条）**；完整清单见 `/tmp/run52_an.out`（`=== SIGS_N=1 ===`）。关键项：
  - **#595 8 条**：23:56:55 `verify_current_room` mismatch W、23:56:55 `leave_and_recreate_party` W、23:57:23 `wait_for_element search_box` W、23:57:24 `未找到搜索框` W、23:57:35 `wait_for_any_element ['create_party_entry','create_room_entry']` E、23:57:35 `未找到派对入口` W、00:02:14 `Stale element reference for soul_webview` W、00:04:45 `drain` 命令被 `!stop` 取消 W。
  - **#594 代表 n=1**：09:02:46 `drawer_session` W；11:19:56 `_handle_occupied_seat` E（已在 9 号座）；11:20:30 `set_recommendation` W + `party_setting_button` W；12:03:12 `click_element_at` E（Traceback）；15:00:21 / 17:00:17 `play_mode_key` drift W；21:01:37 `execute retrying` W；21:32:12 `ensure_release_date` HTTP 500 W；22:00:05 `_init_driver` E、`update_playback_info_cache` E（Traceback）；22:00:07 `_init_driver` E（connection refused）；23:07:26 `_dismiss_card` W；23:08:15 `switch_and_click` E + `ensure_open` W + `chat_room_title` W；23:08:36 `title_edit_entry` W；23:08:39 `go_back` W；23:08:46 `_flush_row title` W；23:09:03 `avatar_card` E；23:09:08 `expand_rescan_and_collapse` W；23:14:13 `ensure_synced_on_return` W；23:19:33 `send_message cannot find input box` E + paused skip W。
- 注意：`_init_driver`×36 的堆叠为 Appium `Stacktrace:`，按口径不计 `Traceback`；`update_playback_info_cache` 含 Python `Traceback`，计 1 TB。

**KEY_PATTERNS（24h，`/tmp/run52_an.out`）**：

```text
Heat contribution received=0 | GIFT_RECEIVE=0 | handle_gift_receive=0 | cumulative_heat=0 | Gift received from user=0 | Heat=0
rejected by song protection=0 | retrying (=1 (#594=1) | 正在添加=10 (#594=10) | Clicked next button=5 (#594=5)
chat_backfill=180 (#594=178 #595=2) | _scan_missed_history=100 (#594=92 #595=2 #596=6)
Application stopped=2 (#594=2) | logger 设置完成=8 (#594=4 #595=2 #596=2) | 开始主监控循环=4 (#594=2 #595=1 #596=1)
toggle_paused=4 (#594=3 #595=1) | paused by !stop=4 (#594=3 #595=1) | Entering console mode=0 | Stopping the monitoring=0
Room verified=6 (#594=4 #595=1 #596=1) | Online users count mismatch=8 (#594=8, all D) | room_name_in_dialog=26 (#594=24 #595=2, all D) | play_mode_key=8 (#594=6 #595=1 #596=1)
_read_playlist_items:87=0 | confirm_seat:653=0 | _init_driver=38 (#594=38) | Service unavailable=0 | retry in=4 (#594=3 #595=1)
Playback started=21 (#594=18 #595=2 #596=1) | Own message skipped=70 (#594=65 #595=2 #596=3) | Failed to seat owner=0 | InvalidElementStateException=0 | StaleElementReferenceException=1 (#594=1)
Traceback=2 (#594=2) | userRoot=0 | dispatch_intake:407=0
```

- **`Traceback`（24h=2，均 #594）**：① `12-17 12:03:12 [E]click_element_at:148` StaleElementReferenceException（`gesture_handler.py:126 size = element.size`；Timer `notice_12` 流程，12:03:14 重试成功）；② `12-17 22:00:05 [E]update_playback_info_cache:63` `TypeError: 'NoneType' object does not support item assignment`（`broadcaster.py:60`；与 22:00 停机同刻，单次）。#595/#596 均 0。
- `Room verified` 6 条 = #594 4（08:02:39 startup、09:03:24 room_id_event、22:04:39 startup、23:14:35 room_id_event）+ #595 1（23:58:17 room_id_event）+ #596 1（00:34:32 startup: FM16319751）。

### 2.2 增量窗口 `12-18 00:55:01 → 12-18 05:06:07`（15,066s，约 4h11m06s）

原始输出（`/tmp/run52_inc.out` 节选）：

```text
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#596 n=391 D=78 I=301 W=7 E=1 C=4 TB=0 first=12-18 00:56:22 last=12-18 05:03:41
=== BUILD_STATS ===
#594 n=0 ... | #595 n=0 ... | #596 n=391 D=78 I=301 W=7 E=1 C=4 TB=0
TOTAL n=391 D=78 I=301 W=7 E=1 C=4 TB=0
=== CHAT_STATS ===
chat.log n=51 D=0 I=49 W=0 E=0 C=2 TB=0 first=12-18 01:00:57 last=12-18 04:51:18
CHAT_TOTAL n=51 D=0 I=49 W=0 E=0 C=2
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 0 ... [souler[] = 11
=== SIGS_N>=2 ===
（无）
=== SIGS_N=1 ===
N1 build=#596 count=8
  N1|W|12-18 01:00:57|handle:N - Risk element collapse_seats found in page_source but not clickable
  N1|W|12-18 01:00:57|wait_for_element_clickable:N - Clickable element collapse_seats:... not found within N seconds
  N1|W|12-18 01:01:08|wait_for_element_clickable:N - Clickable element message_list:... not found within N seconds
  N1|W|12-18 01:01:19|scroll_container_until_element:N - 容器未找到: message_list
  N1|W|12-18 01:01:19|wait_for_element:N - Element message_list:... not found within N seconds
  N1|E|12-18 01:01:30|send_message:N - cannot find input box entry, might be in loading
  N1|W|12-18 01:01:30|wait_for_element_clickable:N - Clickable element input_box_entry:... not found within N seconds
  N1|W|12-18 01:01:33|react_to_page:N - No events triggered, pressed back to exit unknown page
```

**增量窗口小时分布**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-18 00（00:55 起） | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 12-18 01 | 197 | 54 | 131 | 7 | 1 | 4 | 0 |
| 12-18 02 | 72 | 9 | 63 | 0 | 0 | 0 | 0 |
| 12-18 03 | 68 | 15 | 53 | 0 | 0 | 0 | 0 |
| 12-18 04 | 44 | 0 | 44 | 0 | 0 | 0 | 0 |
| 12-18 05（至 05:06） | 9 | 0 | 9 | 0 | 0 | 0 | 0 |
| **合计** | **391** | **78** | **301** | **7** | **1** | **4** | **0** |

- **增量 W/E 签名（窗口内全部为单次事件簇，8 条，W7+E1；无 n≥2 签名）**：全部落在 `01:00:57–01:01:33`（36s），见上表 8 条；对应签名在 24h 跨构建均 n≥2（#594 23:07–23:08 同型），属**事件驱动 UI 瞬态**（见 §3.8/§3.9）；01:01:35–01:01:43 已恢复（`Processed risk element: collapse_seats`、`Found clickable element: message_list/input_box_entry/input_box`、`Chat window closed successfully via click outside`），此后至 05:03:41 无新 W/E。
- **增量 marker**：`Application stopped`=0；`logger 设置完成`=0；`toggle_paused`=0；`paused by !stop`=0；`Room verified`=0；`_init_driver`=0；`Service unavailable`=0；`retrying (`=0；`rejected by song protection`=0；`Heat contribution received`=0；`Gift received from user`=0；`dispatch_intake:407`=0；`chat_backfill`=0（#596 全程 0，guest 分支不取锁）；`_scan_missed_history`=5；`play_mode_key`=1（I 03:00:39 unknown→random）；`Playback started`=1（03:01:05 playlist @Timer）；`Own message skipped`=3（02:01:53 等）；`Online users count mismatch`=0；`room_name_in_dialog`=0；`正在添加`=0；`Clicked next button`=0。
- **增量 gap >300s**（均为歌曲播放/旧歌跳过间隔，非停机）：319s（01:29:16→01:34:35）、381s（02:05:20→02:11:41）、303s（02:22:25→02:27:28）、320s（02:34:31→02:39:51）、379s（03:20:41→03:27:00）、314s（03:49:42→03:54:56）。

### 2.3 周期性 WARNING 判定（重点）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #596 是否存在周期性 WARNING | **否【已证实】** | 窗口内 526 条（00:34:31–05:03:41）：W7/E1 全部在 01:00:57–01:01:33 一次 36s 瞬态簇（collapse_seats 风险点击 + guest 聊天扫描的 message_list/input_box 缺失 + react_to_page），01:01:35–43 自愈；01:01:33 后约 4 小时 0 W/E。两次连续 W/E 簇间隔与固定周期无关（仅一次）。 |
| 增量窗口是否出现时间/轮询驱动周期签名 | **否【已证实】** | 增量 W/E 仅上述 1 个簇、8 条，无 n≥2 同签名重复；其余 383 条全为 D/I/C；无整点重复 W/E。 |
| **单列：guest 拒绝回执是否算周期性 ERROR/WARNING** | **不算 W/E；是 INFO 级功能性拒绝，按行为异常单列（§5 A/D）** | `[I]send_screen_message:63 - Silent command suppressed...` + `[I]execute_command_messages:439 - 1/1 commands processed`；不计入 D/I/W/E/C（它们已计为 I）。出现本身是周期性的（每日整点 keyword 定时器在 guest 下被拒），但非 W/E、非 Traceback、无重试风暴。 |
| 单列：01:00:57–01:01:33 UI 瞬态簇 | **单次事件驱动；自愈；不修（与 #594 23:07–23:08 同型）** | 见 §3.8；#596 仅此一次；无重复。 |
| `_handle_occupied_seat` / `greet` / `close_button` / `play_mode_key` | 24h occupied 12、greet 9、close_button 组 16、drift W 2；增量均 0（仅 play_mode_key I 1） | 均事件驱动，无周期性。 |
| 聊天窗关闭兜底 W 对 / `sweep` 趋势 | 24h 9 对（#594 10:43–16:13），`sweep` 6 次；增量 0 | 锁内 W/E 24h=30、增量=0、TB=0；较 run51（14 对）继续减少。 |

### 2.4 停机时间线、暂停与可用性

窗口 `12-17 05:06:07 → 12-18 05:06:07`（86,400s）内：

| # | 起 | 止 | 时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-17 05:48:58 | 12-17 08:02:38 | **8020s** | **既有非计划停机（run48/51 已记录）**：Note9 掉线 → `_init_driver`×36 → `Application stopped`；08:02 外部恢复 | `05-48-58.log` 末条 `05:48:58 Application stopped`；`22-00-08.log` 首条 `08:02:38 logger 设置完成`；GAP 8020s；06/07 时 0 条。 |
| 2 | 12-17 22:00:08 | 12-17 22:04:37 | **269s** | **既有非计划停机（run51 已记录）**：22:00:05 Note9 adb `getprop` 60s 超时 + `broadcaster.py:60` TypeError → Appium 断连 → `Application stopped`；外部重启恢复 | `22-00-08.log` 末条 `22:00:08 Application stopped`；`23-23-30.log` 首条 `22:04:37 logger 设置完成`；GAP 269s。 |
| — | — | — | **非计划停机 8289s** | — | 8020 + 269 |
| 3 | 12-17 23:19:33 | 12-17 23:21:13 | 100s | 控制台 `!stop` 暂停（进程存活，单列） | `_console_input:173 - !stop` → `toggle_paused: paused: True/False`。 |
| 4 | 12-17 23:23:28 | 12-17 23:56:55 | **2007s** | 控制台 `!stop` 暂停，持续至 #595 部署重启（新进程 23:56:40/55 启动） | 23-23-30 末条 `23:23:30 Timer manager paused`；`UShareIPlay_2026-12-18_00-04-46.log` 首条 `23:56:55 logger 设置完成`；GAP 2005s（按首末行）。 |
| 5 | 12-18 00:04:45 | 12-18 00:34:31 | **1786s** | 控制台 `!stop` 暂停（00:04:45 `paused: True`），持续至 #596 部署重启（新进程 00:34:18，日志 00:34:31 起） | `00-04-46.log` 末条 `00:04:46 runtime is paused by !stop`；`UShareIPlay.log` 首条 `00:34:31 logger 设置完成`；GAP 1785s；#596 段 `toggle_paused`=0。 |
| — | — | — | **暂停合计约 3893s** | 非停机；进程存活口径（当前已解除） | 100 + 2007 + 1786 |

- **24h 进程可用性**（与 run47–run51 同口径）= (86400 − 8289) / 86400 = 90.4063% → **90.41%**。本窗口内无单独的计划部署停机（#595/#596 重启均落在暂停窗口内，暂停期间无日志；旧进程退出时刻未验证）。
- 若把控制台暂停 3893s 计为行为不可用 = (86400 − 8289 − 3893) / 86400 = 74218/86400 = 85.9005% → **85.90%**。
- **增量窗口（00:55:01→05:06:07，15,066s）**：无停机、无暂停 → 进程**100.00%**（15,066/15,066）；行为**100.00%**。303–381s gap 均为歌曲播放间隔。
- 复检窗口（05:06:07→05:15:41）：无 `Application stopped`/W/E；12 条新增全 I。

### 2.5 段外复检窗口（快照1后 → 快照2）

- 复检 `05:15:41 CST`（9m34s 后）：Appium 200/ready、adb 双设备、PIDs `2880692/2880695/2913756/2913777/2913780` 未变、HEAD 未变、日志 57892→59219 B（**+1327 B**）。窗口后记录 12 条（`I`=12、W/E/TB=0），时段 `05:08:02–05:15:23`（歌曲自动跳过旧歌 + `send_playing_message`）。无新命令/房间/暂停事件。详见 health-report §2.2–2.3。

---

## 3. 分项分析

### 3.1 停机、重启与 22:00 事件

- **05:48:58–08:02:38（8020s）与 22:00:08–22:04:37（269s）** 均为窗口内既有事故，本轮无新增停机；22:00 事件的 Note9 adb 超时 → `_init_driver` 失败 → `Application stopped` 链与 run51 记录一致；本轮无复发（22:04 后 `_init_driver`=0，直至快照2）。
- 巡检前最近一次进程重启为 **#596 部署**：00:34:18 `bash ./run.sh` 新进程、00:34:19 uv/wrapper、00:34:31 日志首条、00:34:32 `开始主监控循环`；此前 `00:04:46` 起处于 `!stop` 暂停空窗（#595 段最后一条）。该重启由部署执行，属计划内（上一阶段验收/部署），且清除了暂停状态。
- 本轮巡检（05:06–05:16）**未重启任何服务**（PID 未变）。

### 3.2 #594 Timer 修复复核（run46 修复：`start()` 跳过过期重复定时器积压）

- 24h 窗口 `_timer_loop:126 - Triggering timer` 共 **30 次**（`/tmp/run52_timers_24h.out`）：
  - 09:00–21:00 每个整点 1–3 个，均为单次触发、无重复/积压（09:00 keyword_9+theme_morning；10:00 playlist_10；11:00 keyword_11；12:00 keyword_12+theme_noon+notice_12；13:00 keyword_13+theme_afternoon；14:00 radio_14；15:00 keyword_15；16:00 radio_16；17:00 radio_17；18:00 keyword_18；19:00 keyword_19+theme_home；20:00 fav_20；21:00 keyword_21）。
  - 22:00:05 keyword_22 在 22:00 停机前触发；23:00 三个（keyword_23_1/theme_sleep/timer_23）因 22:57:43 `inspect_occupant` 240s Appium proxy 超时阻塞，延至 23:07:26 各触发 1 次（run51 已记录，非重复）。
  - 00:00:10 notice_0 + keyword_0 各 1 次。
  - 01:00–05:00（#596）见下。
- **#596 段（00:34:31 起）**：`_load_timers:203 - Loaded 33 timers from database`（00:34:31）、`Timer manager started`（00:34:31）；窗口内共 6 次触发：
  | 时间 | Timer | 命令 | 结果 |
  |---|---|---|---|
  | 01:00:00 | theme_1 | `/theme 助眠` | guest 拒绝（theme），回执 INFO；已排明日 01:00 |
  | 01:00:00 | keyword_1 | `/keyword run Lofi` | guest 拒绝（keyword），回执 INFO；已排明日 01:00 |
  | 02:00:00 | keyword_2 | `/keyword run 助眠` | guest 拒绝（keyword）；已排明日 02:00 |
  | 03:00:01 | keyword_3 | `/playlist 官方 纯音乐` | **成功**：03:01:05 `Playback started: mode=playlist, requester=Timer`；03:01:09 回复 `Berlin Song - Ludovico Einaudi` |
  | 04:00:02 | keyword_4 | `/keyword run Lofi` | guest 拒绝（keyword） |
  | 05:00:01 | keyword_5 | `/keyword run 助眠` | guest 拒绝（keyword） |
- 结论：**#594 修复继续生效**（每次触发均单次、`scheduled for next day`、无 `Triggering timer` 积压簇、无重复）；#596 的 5 次失败不是 Timer 调度问题，而是 guest 模式命令白名单拦截（§5D）。真实 `/timer stop` → 长间隔 → `timer` 路径仍未验证。

### 3.3 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- `chat_backfill` acquire/release（24h 窗口内）：`#594 acquire=89 release=89 scan_missed=92`；`#595 acquire=1 release=1 scan_missed=2`；`#596 acquire=0 release=0 scan_missed=6`（#596 处于 guest 模式，`seat/use_cases.py:971-978 chat_scan_session` 在 `is_guest_room` 时直接 yield、不获取 `chat_backfill` UI 锁，故 acquire/release=0；`_scan_missed_history` 仍执行 6 次）。
- 锁内 W/E（`/tmp/run52_lock.out`）：`LOCKWIN 24h LOCK_W_E=30 TB_IN_LOCK=0 #594A=0 #594B=19 #594C=11 #595=0 #596=0`；`LOCKWIN inc LOCK_W_E=0 TB_IN_LOCK=0`。
  - #594B 19：`ensure_chat_window_closed`×9 + `wait_for_element_disappear input_box`×9（成对）+ `sweep message_content`×1；#594C 11：`send_message` E×2、`_toggle` W×1、`scroll_container_until_element` message_list 容器未找到×1、`wait_for_element` message_list×1、`wait_for_element_clickable` input_box_entry×1 + message_list×1 + paused skip×1、`sweep`×3；TB_IN_LOCK=0。
- 结论：**无回退证据**；锁平衡（89/89、1/1），TB=0；#596 锁内为 0（guest 不取锁，按设计）；脚本化 AC-E2E 仍未做。

### 3.4 #589 复核（房主礼物/热力去重）

- 24h/增量 `Gift received from user`=0、`GIFT_RECEIVE`=0、`handle_gift_receive`=0、`cumulative_heat`=0、`Heat contribution received`=0、`dispatch_intake:407`=0；无房主直送/热力触发样本。
- chat 礼物播报 24h 共 14 条 `送给`（均为 `souler[..]送给...` 普通礼物行，如 12-17 09:44 Tate、15:20 Chainer、22:49 Outlier、12-18 00:35 Joyer 等），非房主直送格式；增量 0 条。`GIFT`/`+16666`/`+9999`/`+99990` 均 0。
- 结论：**无回退证据；真机 AC-E2E 仍未做**；本轮无新样本。

### 3.5 #587 复核（`:next` 正序）

- 24h 5 次样本均正序（`正在添加` → `Clicked next button` 间隔 13–18s）：
  - 09:27:04 → 09:27:20（16s）
  - 10:41:35 → 10:41:53（18s）
  - 14:33:37 → 14:33:54（17s）
  - 15:07:54 → 15:08:11（17s）
  - 16:46:30 → 16:46:43（13s）
- `正在添加`=10、`Clicked next button`=5（均 #594）；增量 0 样本（guest 模式 + 用户未点 `:next`）。
- 结论：**未回退**。

### 3.6 P4 / AC-PROD、`play_mode_key`、D 级项与其他回归

- **P4 / AC-PROD**：24h `rejected by song protection`=0、增量 0；`retrying (`=1（#594 21:01:37 playlist 首试失败重试，非 song protection）。24h `Playback started`=21：整点 Timer 09:00、10:00、11:00、12:01、13:00、14:00、15:00、16:00、17:00、18:00、19:01、20:01、次日 03:01 均为 `requester=Timer`（其余为用户点歌 09:04/09:47/10:24/11:32/23:15/23:59）。仍只有历史 1 个整点拒绝样本，**第 2 个整点样本仍缺**（本轮 guest 模式下也无其他用户参与整点）。
- **`play_mode_key`（`/tmp/run52_check2.out`）**：24h 8 条 = 2 次 W drift（#594B 15:00:21 random→list、17:00:17 list→random，均同刻 I self-heal）+ 6 条 I（09:00:36 unknown→random、15:00:21 self-heal、17:00:17 self-heal、23:10:03 unknown→random、23:58:48 unknown→random、03:00:39 unknown→random）；增量仅 1 条（03:00:39 I）。
- **D 级项**：`Online users count mismatch` 24h=8，全 D（#594A 1、#594B 5、#594C 2；#595/#596=0）；`room_name_in_dialog` 24h=26，全 D（#594B 20、#594C 4、#595 2；#596=0）；增量均为 0。保持 D 级。
- `StaleElementReferenceException`=1（#594B 12:03:12 click_element_at，与 Traceback 同一事件）；`InvalidElementStateException`=0；`Failed to seat owner`=0；`Service unavailable`=0。
- `#594` 23:10–23:14 切房/重建（23:10:34 `Target party FM16319751 is open` → 23:11:01 进入 guest → 23:12 用户群管命令被 guest 拒绝 12 条 → 23:14:01 发现首页 → join_party → 23:14:05 `派对关闭了` → 创建自有房 → 23:14:35 `Room verified FM15321640`）本轮完整纳入 24h 窗口，属正常功能行为（§5C 自愈样本）。

### 3.7 Traceback 明细（24h=2、增量=0、#595=0、#596=0）

1. `12-17 12:03:12 [E]click_element_at:148 - Error clicking element: Traceback ...`，`gesture_handler.py:126` `StaleElementReferenceException`（`size = element.size`）；Timer `notice_12` 更新流程；12:03:14 重试成功、12:03:15 更新 notice 成功。既有单次（run50 亦记录同签名 12-16 00:12:31）。
2. `12-17 22:00:05 [E]update_playback_info_cache:63 - Error updating playback info cache: Traceback ...`，`broadcaster.py:60` `info['state'] = None` `TypeError: 'NoneType' object does not support item assignment`；随 22:00 Appium 断连发生，单次、已被 except 捕获并设 error 缓存；与 22:00 停机同刻。
- 结论：**无增长趋势**；#595/#596 段 0；`TB_IN_LOCK=0`。

### 3.8 增量窗口/新事件时间线（00:55:01→05:06:07，全部 #596）

| 时间 | 事件 | 级别/结果 |
|---|---|---|
| 00:55:01–00:56:22 | 增量窗口起点；此前 00:34:31 启动、00:34:32 `Room verified at startup: FM16319751`、00:35:23 用户 seat 命令被 guest 拒绝（这些在 24h 窗口内、增量窗口外） | 正常启动（guest 延续） |
| 01:00:00 | Timer theme_1 + keyword_1 触发 | 01:00:01 均 guest 拒绝（INFO，2 条回执） |
| 01:00:57–01:01:33 | UI 瞬态簇：`collapse_seats` 风险元素不可点 W + `message_list` 不可点/找不到 W×3 + `input_box_entry` 不可点 W + `send_message` E + `react_to_page` W（共 7W+1E） | 01:01:35 `Processed risk element: collapse_seats`；01:01:38–43 `message_list`/`input_box_entry`/`input_box` 找到、聊天窗正常关闭 → **自愈** |
| 01:25:02–01:25:38 | 专注人数背离触发展开重扫；布局显示 5→4 人（Chainer 离开）；未落座 bot | 正常（FocusSeatObservation） |
| 01:40:02–01:40:40 | 再次座位重扫（专注人数 4）；01:40:40 不约儿童 `:seat` 命令被 guest 拒绝 | INFO |
| 01:58:52 | Oreo 发 `:recommend`/`:gift`/`:admin`/`:seat` 4 条命令 | 4/4 全部 guest 拒绝（INFO） |
| 01:59:38–01:59:40 | 不约儿童 `:seat` 1 条；Oreo `:recommend`/`:admin`/`:seat` 3 条 | 全部 guest 拒绝（INFO）；01:59:28 座位重扫布局正常 |
| 02:00:00–02:00:02 | Timer keyword_2 触发 | guest 拒绝（INFO） |
| 02:01:48–02:01:53 | 麦麦 `@我` 自然语言；机器人回复 `[智能] ...` 并发出 | 正常（guest 不阻断 NL 对话） |
| 03:00:01–03:01:09 | Timer keyword_3 `/playlist 官方 纯音乐` 触发 | **成功** 03:01:05 `Playback started`；03:00:39 `play_mode_key unknown->random`（I）；03:01:09 回复 |
| 04:00:02–04:00:03 | Timer keyword_4 触发 | guest 拒绝（INFO） |
| 05:00:01–05:00:02 | Timer keyword_5 触发 | guest 拒绝（INFO） |
| 05:03:41 | 窗口内日志末条（`send_playing_message`） | — |

### 3.9 #596「自动接受上座与上麦邀请弹窗」生产观察（独立小节）

- **部署事实**：commit `38a22d7`（PR #596）于 `00:33:27` 提交；远端进程 `00:34:18` 启动、`00:34:31` 首条日志、`00:34:32` 开始主监控；至窗口终点 `05:06:07` 运行约 **4h31m**（进程 4h31m；完整日志至 05:03:41，4h29m）。改动范围：新增 `seat_invite_accept.py`（`seat_invite_dialog`→点 `seat_invite_agree`）、`mic_invite_accept.py`（`mic_invite_dialog`→点 `mic_invite_accept`）、`event_manager.py` 优先级键、`config.yaml` 元素选择器与 `auto_accept_seat_invite/auto_accept_mic_invite`（默认 true）。
- **生产日志统计（#596 段，`UShareIPlay.log` 00:34:31–05:03:41）**：n=526（D108/I406/W7/E1/C4），`Traceback`=0；`Application stopped`=0；`_init_driver`=0；`Service unavailable`=0。
  - W7+E1 全部是 `01:00:57–01:01:33` 既有 UI 瞬态（§3.8），无一条来自新事件：新事件日志字符串 grep 全为 **0**：`已接受房主的上座邀请`=0、`已接受群主的上麦邀请`=0、`上座邀请弹窗的「同意」按钮不可点击`=0、`上麦邀请弹窗的「接受」按钮不可点击`=0、`seat_invite`/`mic_invite`/`invite_accept`/`auto_accept` 均 0；`上座|上麦|邀请|invite|dialog|弹窗` 在整个 `UShareIPlay.log` 0 命中（说明 4.5h 无邀请弹窗出现，新事件逻辑未被触发）。
  - 座位/麦位状态：`_handle_occupied_seat`=0、`No occupant for seat`=0、`Failed to find greet button`=0、`grab_mic`=0、`join_mic`=0；`FocusSeatObservation`=5 次（00:34:38、00:35:16、01:25:32、01:40:34、01:59:28），布局一致合理（Chainer 2 号→离开；Joyer 5 号、群主 6 号、Oreo 7 号→离开、Outlier 管理 8 号；其余空闲），无座位/麦位错乱；日志术语未混用（`上座`/`上麦` 仅配置语义；运行时 `FocusSeatObservation` 用「专注麦位」标题、座位行用「N号」）。
  - `Processed risk element` #596 仅 `collapse_seats`×2、`new_message_tip`×1；`execute_command_messages`=11；`chat_backfill` acquire/release=0（guest 不取锁）；`_scan_missed_history`=6。
- **结论**：**#596 在生产稳定（无新 W/E/TB、无座位/麦位状态异常、无误触证据）；但新功能在观察期内从未被触发（0 次邀请弹窗、0 次接受），属「代码已上线、行为未验证」**。残余风险：两个 XPath（`tv_title contains 上座/上麦`、`tv_btn == 同意/接受`）未在真机真实弹窗上演练；`wait_for_element_clickable(... timeout=2)` 失败时的 W 分支未触发；`on_element_absent` 复位逻辑仅单测覆盖。下轮若有真实邀请弹窗，需重点核查这四类日志。

---

## 4. issue 巡检结果（只读）

```bash
gh auth status
# ✓ Logged in to github.com account forchain (active)

gh issue list --assignee forchain --state open --json number,title,labels,updatedAt
# []

gh issue list --label ready-for-agent --state open --json number,title,assignees,labels
# []
```

- 结论：**无 open issue（两个查询均 `[]`）**；无需纳入本轮开发计划，无 issue 需要修复节点处理/收尾关闭。复核时间 2026-12-18 05:2x CST（本机）；活跃账号 `forchain` 与 remote 匹配。

---

## 5. 第 5 节 A~E 逐条结论（机器人仍为他人房间 guest，群管理命令被拒）

### A. guest 状态持续多久、影响面多大？

**结论：本轮 guest 状态自 `00:03:27` 起持续至快照2 `05:15:41` 共约 5h12m14s（其中 #596 重启后 00:34:32 起约 4h41m09s）；24h 窗口内共有 34 条 guest 拒绝回执（全部 INFO），#596 段 6 次定时触发中 5 次被拒（theme×1、keyword×4），1 次 playlist 成功，无漏播；用户侧 10 条管理命令被拒。**

- 时间线（日志时钟）：`23:10:34` 第一次 `:room FM16319751`（#594；23:11:01 进入 guest；23:12 用户 12 条命令被拒；23:14:01 发现首页→join_party→建自有房→23:14:35 `Room verified FM15321640`，第一次 guest 约 3m31s，已自愈）。`00:02:03` Chainer 在公屏 `@我 去 FM16319751` → `00:03:00 invite_user: Target party FM16319751 is open...` → `00:03:05–06` 结束自有派对 `FM15321640` → `00:03:27 Expected party ID updated: None -> FM16319751` + `Room ID updated: None -> FM16319751`（第二次 guest 开始）。`00:04:45` 外部 `!stop` → `00:34:31` #596 重启并 `Room verified at startup: FM16319751` → 持续到快照2。
- 24h guest 拒绝回执（`当前处于他人房间，仅支持点歌功能，群管理功能已禁用`）统计：**共 34 条**（全 `[I]send_screen_message:63` 静默回执 + `[I]execute_command_messages:439 - n/n commands processed`）：
  - #594：**12 条**（23:12:29–23:12:34）：seat 3、recommend 4、admin 3、gift 2；
  - #595：**7 条**（00:04:34–00:04:45）：seat 2、recommend 2、admin 2、gift 1（`!stop` 前的排队/进房命令）；
  - #596：**15 条**（00:35:23–05:00:02）：seat 5、keyword 4、recommend 2、admin 2、theme 1、gift 1（其中 timer 来源 5 条 = theme 1 + keyword 4；用户来源 10 条 = seat 5 + recommend 2 + admin 2 + gift 1）。
  - 增量窗口（00:55:01 起）：**14 条**（不含 00:35:23 的 1 条 seat）：theme 1、keyword 4、seat 4、recommend 2、admin 2、gift 1。
  - 首次/末次：24h 内首次 `23:12:29`（#594，第一次 guest），第二次 guest 首次 `00:04:34`（#595），#596 首次 `00:35:23`、末次 `05:00:02`。
- 5 小时内定时任务影响（#596，00:34:32–05:06:07）：`_load_timers` 加载 33 个；实际触发 **6 次**（01:00 theme_1、01:00 keyword_1、02:00 keyword_2、03:00 keyword_3、04:00 keyword_4、05:00 keyword_5）；**5 次被 guest 拒绝**（01:00 theme/keyword、02:00/04:00/05:00 keyword），**1 次成功**（03:00 playlist，03:01:05 `Playback started`）。即每小时 `keyword`/`theme` 定时在 guest 下静默不生效（4/5 个整点 keyword 失败、1 个整点 theme 失败；03:00 因是点歌白名单命令而成功）。**无漏播**（音乐播放正常，03:00 定时歌单正常起播），但存在**漏控**：主题/关键字定时切换不执行（共 5 次 no-op）。用户侧 10 条管理命令（seat/recommend/admin/gift）被拒，其中 01:58–01:59 Oreo/不约儿童的连续尝试全部失败。

### B. 这是「用户/运维有意为之」还是「机器人应当自愈却没自愈」？为什么 00:34:18 重启后没有回到自己的房间？

**结论：属“用户/运维有意为之（`room` 命令）+ 设计上允许 guest 常驻”的组合；不是自愈失败，也不是代码缺陷。**

- 触发源：`00:02:03 chat_2026-12-18_00-04-33.log` `souler[Chainer]说：@我 去 FM16319751`；#595 `invite_user` 执行 `00:03:00 Target party FM16319751 is open`。`room` 命令在 `config.yaml:511-514` 为 `level: 4, guest_allowed: true`，即明确设计为可在 guest 下使用、也明确是操作者切房命令。
- 切房语义：`src/ushareiplay/modules/room/use_cases.py:1098-1151` `invite_user` 先预检目标房间在线（1113），再 `self.end_party()`（1125）关闭当前自有派对（日志 `00:03:05–06 end_party_ui` 退出+确认），进入目标后 `self._room_state.expected_party_id = party_id`、`self._room_state.room_id = party_id`（1145-1146）。因此自有派对 `FM15321640` 被关闭是 `room` 流程的预期副作用。
- 持久化：`src/ushareiplay/adapters/outbound/persistence/room_state_store.py:18-38`（默认 `data/room_state.json`，docstring 明确定位「下次启动优先去哪间房」的提示）；`RoomStateService.__init__`（`use_cases.py:85`）启动加载 `store.load_expected_party_id()`。远端实测 `data/room_state.json` = `{"expected_party_id": "FM16319751"}`（35 B，mtime `00:03:27`）。
- 重启为什么没回自有房：`RuntimeLoop._detect_initial_room_state`（`src/ushareiplay/bootstrap/runtime_loop.py:217-234`，229-231 调用）在启动时**确实调用了** `verify_current_room(room_id_text, source="startup")`；`verify_current_room`（`use_cases.py:1069-1096`）以 `get_expected_party_id()`（优先 `expected_party_id`，回退 `default_party_id`；`domain.py:153-157`）为预期；此时 expected=`FM16319751`、current=`FM16319751`，不满足 1076 的 mismatch 分支，于是走 1091-1095 将 room_id 设为当前并 `logger.info("Room verified at startup: FM16319751")`（日志 `00:34:32` 实锤），**不会调用 `leave_and_recreate_party`**。所以不是「没触发 `verify_current_room`」，也不是「判定对方房间已关闭→重建失败」（对方房间一直在线，bot 一直待在其中）；而是**设计上就允许 expected=guest 常驻**。
- 运行期不自动离开：`PartyService.update()` 在 guest 下直接 `return`（`use_cases.py:1006-1007`），因此 60 分钟自动重启/重建不会在 guest 房触发；`RoomIdEvent`（`adapters/inbound/ui_events/room_id.py:33`）每次扫描都会把当前 `room_id` 交给 `verify_current_room`，但 expected 与 current 相同即静默通过（`tests/test_guest_room_guard.py:447 test_room_id_event_match_updates_state` 明确断言不调用 leave/recreate）；guest 命令守卫（`modules/command/use_cases.py:343-355` `_check_guest_room` → `GuestRoomRestricted`；文案在 `adapters/inbound/runtime/command_manager.py:261-268`）按设计只放行 `guest_allowed` 命令。
- 对照设计文档/测试：`docs/room.md`「Guest Mode & Host Adoption」：current party ID != `soul.default_party_id` 即进入 guest，限制命令；只有房主转让（`adopt_host_room`，`use_cases.py:1077-1082`）或操作者命令可离开；`tests/test_owner_transfer_host_mode.py` 验证期望客房匹配时不退出。结论：**非代码缺陷；为 `:room` 命令 + 持久化 expected 的设计行为。**

### C. 自己派对 FM15321640 已关闭，机器人还有没有自己的房间？是否存在「房间关闭后无人重建」死角？

**结论：目前没有自有房间（`FM15321640` 已于 `00:03:05–06` 被 `room` 流程关闭）；但代码不存在「房间关闭后无人重建」的死角——guest 房关闭后存在两条重建路径且有单测与 23:14 生产样本，当前只是操作者选择留在仍开放的 guest 房 `FM16319751`。**

- 房间状态/持久化来源：配置 `default_party_id` = `FM15321640`（`config.yaml:12`、`config.local.yaml:6`）；`expected_party_id` 持久化在 `data/room_state.json`（当前 `FM16319751`，mtime 00:03:27）。自有 `FM15321640` 在 `00:03:05–06` 关闭后，无任何活跃自有派对。
- 自愈路径（代码）：
  1. **guest 房关闭/当前房间变化** → `RoomIdEvent`（`room_id.py:33`）→ `verify_current_room`：若 reported room_id 变为不是 expected 的其它房间（`use_cases.py:1076-1089`）→ `leave_and_recreate_party`（1153-1167，`end_party` + clear + `join_party`）。`leave_and_recreate_party` 仅在 mismatch 时调用。
  2. **app 回到首页（`planet_tab` 元素出现）** → `PlanetTabEvent.handle`（`adapters/inbound/ui_events/planet_tab.py:26-39`）→ `party_service.join_party()`（`use_cases.py:1169-1213`）：`enter_party_hall_from_home` → `try_enter_existing_party(default_party_id)`；若目标已关闭（`派对关闭了`）→ `create_party_flow(new_party_entry)` → `_after_party_created`（1219-1225）→ `promote_to_host_room`（`domain.py:168-173`，清 expected_party_id、置 host）→ `room_id_event` 验证。关键：`join_party` 里 `_room_state.clear()`（1179）不清 `expected_party_id`，但 `promote_to_host_room` 会清掉它，故重建后回到 host 模式。
  3. `end` 命令在 `config.yaml:614-616` 为 `guest_allowed: true`；`EndCommand`（`adapters/inbound/chat/end.py`）→ `end_party()`：guest 下 `end_party_ui` 点击退出房间/确认，随后 `end_party`（`use_cases.py:1041-1067`）清 `expected_party_id=None` 并 `clear()`；随后首页 `planet_tab`→`join_party` 可重建自有房（单测 `tests/test_party_manager_end_party.py:112 test_exit_guest_party_with_confirm_end` 覆盖 guest 退出）。
- 测试与生产证据：
  - `tests/test_party_manager_invite_room.py:595 test_join_party_recreates_room_after_guest_room_closed`：guest 房关闭后回到首页（planet_tab），`join_party` 清旧客房态→搜 `default_party_id` 不在线→自动建新房，断言 `is_guest_room is False`。
  - 生产实锤：`23:13:53–23:14:01` 第一次 guest 房结束后出现 `发现首页，尝试进入派对`（planet_tab 事件）→ `try_enter_existing_party FM15321640` → `23:14:05 派对关闭了` → `create_party_flow` → `23:14:32 Successfully handled planet_tab event` → `23:14:35 Room ID updated: FM15321640` / `Room verified at room_id_event: FM15321640`。证明该路径生产有效。
- 例外/边界（说明不等于死角）：`PartyService.update()` 在 guest 下早退（`use_cases.py:1006-1007`），因此没有「定时轮询 guest 房是否关闭」的主动重建；guest 下也不自动重启自有派对。若 guest 房被关闭后 app 停在没有任何 `planet_tab`/`room_id` 元素的未知页，则需等 `react_to_page` 返回或操作者；但正常 Soul UI 回到首页会触发 planet_tab（23:14 已证）。另外，**`:room FM15321640` 不能用于重建**，因为 `invite_user` 先预检目标在线（`use_cases.py:1113-1121`），已关闭的自有派对会被判断 `closed or not found` 并 `restore_current_party()` 回到当前 guest 房；操作者需用 `/end` 退出 guest 再触发重建（或让 guest 房关闭）。
- 结论：当前「没有自己的房间」是 `room` 命令关闭自有派对的预期结果；代码层面无「房间关闭后无人重建」死角（有两条事件驱动自愈路径 + 单测 + 23:14 生产样本），但当前 guest 房仍开着且 expected 指向它，因此不会触发重建。

### D. 05:00:02 的定时任务失败算不算「周期性 WARNING」？

**结论：不算 W/E（它是 `[I]` 级静默回执，`execute_command_messages` 记为 `1/1 commands processed`），但属于每天固定时刻的周期性“功能性拒绝”；在 guest 状态持续期间每小时的 keyword/theme 定时都会重复 no-op。按 §8.1 的「周期性 WARNING/ERROR」口径不成立，但作为 §5A 的行为影响已计入 P1 运营状态。**

- 05:00:02 原文：
  - `[I]_timer_loop:126 - Triggering timer keyword_5 at 2026-12-18 05:00:01.301037`
  - `[I]_trigger_timer:141 - Timer keyword_5 triggered: /keyword run 助眠`
  - `[I]_trigger_timer:149 - Timer keyword_5 scheduled for next day: 2026-12-19 05:00:00`
  - `[I]send_screen_message:63 - Silent command suppressed screen message: [05:00:02] keyword ... @Timer`
  - `[I]send_screen_message:63 - Silent command suppressed screen message: 关键字操作失败: 当前处于他人房间，仅支持点歌功能，群管理功能已禁用`
  - `[I]execute_command_messages:439 - 1/1 commands processed`
  记录级别为 `[I]`，无 W/E、无 Traceback、无重试、无积压；Timer 后续仍按明日 05:00 正常排期。
- 24h 逐条时间线与统计：
  | 时间 | Timer | 命令 | 级别/结果 |
  |---|---|---|---|
  | 01:00:00 | theme_1 | `/theme 助眠` | `[I]` guest 拒绝（theme） |
  | 01:00:00 | keyword_1 | `/keyword run Lofi` | `[I]` guest 拒绝（keyword） |
  | 02:00:00 | keyword_2 | `/keyword run 助眠` | `[I]` guest 拒绝（keyword） |
  | 03:00:01 | keyword_3 | `/playlist 官方 纯音乐` | 成功（03:01:05 起播） |
  | 04:00:02 | keyword_4 | `/keyword run Lofi` | `[I]` guest 拒绝（keyword） |
  | 05:00:01 | keyword_5 | `/keyword run 助眠` | `[I]` guest 拒绝（keyword） |
  24h 定时触发共 30 次（见 §3.2），被 guest 拒绝的定时命令 5 次（均为 #596，00:55 后），其余 25 次正常触发（其中 03:00 playlist 成功；23:00 两个因 240s 超时延迟）。
- 判定：从**日志级别**看，非 WARNING/ERROR，无周期性告警签名；从**行为**看，因 `keyword_1/2/4/5` 为每日固定整点，只要处于 guest 状态每小时都会失败（01、02、04、05 已 4 连），属周期性功能失效。它不是「高危/可修复的代码缺陷」，根因仍是 guest 状态本身（§5B/C），故不单独触发修复链，但需随 guest 状态一并由协调者决策。

### E. 需要运维动作吗？

**结论：需要协调者/运维确认并决定是否执行一次性运维动作；本阶段按规范未自行注入命令或改变房间状态。**

- 如果希望机器人恢复自有房间与宿主功能，建议动作（按优先级，供协调者选择，均未执行）：
  1. **确认意图**：先与 Chainer/Outlier 确认 `:room FM16319751` 是否为临时活动安排；若是，则等 guest 活动结束后由操作者执行离开。当前 `data/room_state.json="expected_party_id": "FM16319751"` 会让每次重启都回到该客房（00:34 已发生），应知晓这一行为。
  2. **推荐（设计内是的离开路径）**：由等级 ≥5 的操作者在**静默前缀**下发送 `/end`（`end` 命令 `guest_allowed: true`，`level: 5`；`adapter end.py`→`PartyService.end_party()` 在 guest 下退出房间/确认并把 `expected_party_id` 置 None、清空房间状态，`use_cases.py:1054-1056`）。退出后回到首页会触发 `PlanetTabEvent`→`join_party`：搜索 `FM15321640` 若仍关闭 → `派对关闭了` → 自动 `create_party_flow` 新建自有派对并 `promote_to_host_room`（23:14 已验证同路径；但 guest 下 `/end` 后的实际 UI 落地本轮未实测，需验收节点复检）。
  3. **备选**：让 `FM16319751` 房主（Oreo）关闭该派对或转让房间；房间关闭后回到首页同样会走 `planet_tab`→`join_party` 重建自有房。
  4. **不要用 `:room FM15321640` 试图回自有房**：`invite_user` 预检目标在线，已关闭的自有房会被判 `closed or not found` 并恢复当前客房（`use_cases.py:1113-1121`），不会创建新派对。
- 本阶段为何不动手：① 任务书 §9 明确禁止自行改变房间/派对状态，§5E 只给建议；② guest 状态来源是操作者显式 `:room`（Chainer），不是故障；③ 投递命令/退出派对会改变正在进行中的房间与用户上下文（外部可见），需协调者确认；④ 本阶段只做只读巡检与报告，修复/验收节点由协调者决定是否启动。

---

## 6. 遗留观察项对照与问题分级

### 6.1 遗留观察项对照（run51 → run52）

| 编号/项 | run51 状态 | run52 状态与证据 | 判定 |
|---|---|---|---|
| 停机 05:48:58–08:02:38（8020s） | 窗口内；08:02 恢复；无复发 | **仍在 24h 窗口内**（窗口起点 05:06:07）；08:02 后无 `_init_driver` 错误复发（#596 段 0） | 仍存在（既有已恢复，无复发） |
| 停机 22:00:08–22:04:37（269s） | 新增；外部重启恢复 | **仍在 24h 窗口内**；22:04 后无复发；Appium 进程仍为 Dec 17 22:08:50 启动 | 仍存在（既有已恢复，无复发） |
| 控制台 `!stop` 暂停 | 24h 2 段（100s+2007s）；快照2 仍在暂停 | 24h 3 段：23:19:33–23:21:13（100s）、23:23:28–23:56:55（2007s，止于 #595 启动）、00:04:45–00:34:31（1786s，止于 #596 启动）；**现已解除**（#596 段 toggle_paused=0） | 状态已变化：暂停解除，但停留 guest |
| **当前 guest 房间 + 群管被拒 + 定时失败** | run51 §8.1 第 1 号遗留（当时被 paused，仅见 4 条回执） | **本轮实锤扩大**：#595 00:03:27 进入 FM16319751、00:34 #596 重启后仍 guest；24h 34 条 guest 拒绝回执（#594 12/#595 7/#596 15）；#596 5 次定时被拒、10 条用户命令被拒；自有派对 FM15321640 已关闭；根因为持久化 expected_party_id + `room` 命令（设计行为），重建路径存在（§5） | **P1 运营状态（需协调者/运维决定，不属代码修复链）** |
| N2 无守护（systemd/crontab） | 未复查 | **仍未复查**；本次无停机恢复需求，未验证自动拉起 | 仍存在（未验证） |
| #594 Timer 跳过过期积压 | 生产中；23:00 延迟观察 | #596 `Loaded 33 timers`；24h 30 次触发、无积压/无重复；#596 6 次（5 次 guest 拒绝 INFO、1 次成功）；真实 `timer stop→start` 仍未验证 | 持续生效；guest 拒绝为白名单行为；真机 stop→start 仍待验证 |
| #592/#593 脚本化 AC-E2E | 仍未做 | 仍未做；24h 锁内 W/E=30、TB=0；acquire/release 平衡（#594 89/89、#595 1/1）；#596 guest 不取锁（scan_missed 6） | 仍存在（未验证）；无回退证据 |
| #589 真机复测 | 仍未做；无新样本 | 仍未做；24h/增量无房主礼物/热力样本（相关 pattern 全 0）；chat 礼物 14 条均非房主直送 | 仍存在（未验证） |
| P4 / AC-PROD（≥2 整点） | 仍只 1 历史样本 | 24h `rejected by song protection`=0、增量 0；`retrying (`=1（#594 21:01 playlist，非 P4）；整点均 Timer；仍缺第 2 整点 | 仍存在（≥2 整点未完成） |
| 聊天窗关闭兜底 W 对趋势 | 24h 14 对；增量 6 对 | 24h 9 对（#594 10:43–16:13），增量 0；sweep 6 次；锁内 W/E=30、TB=0 | 仍存在（事件驱动观察；较前轮减少） |
| `play_mode_key` drift | 24h W drift 2；增量 0 W | 24h 2 次 W drift（15:00:21、17:00:17，均 24h 内但非增量）；增量仅 1 条 I（03:00:39 unknown→random） | 保持观察（无新劣化） |
| `Online users count mismatch` / `room_name_in_dialog` | 全 D；增量 5/6 | 24h 8/26（全 D）；增量 0/0；#596 0/0 | 保持 D 级 |
| 22:57–23:09 Appium 240s 超时级联 + Timer 延迟 | 新增观察 | 仍在 24h 窗口内（22:57:43–23:07:26）；23:00 三个 timer 延至 23:07:26 各单次；本轮无新发 | 仍存在（历史单次） |
| 21:01 playlist 失败重试 | 新增观察 | 仍在 24h 窗口内（#594）；本轮无新发；#596 03:00 playlist 成功 | 未复现 |
| `playlist`/`ensure_release_date` HTTP 500 等单次 W | 观察 | 22:01 21:32:12 HTTP 500 在窗口内；本轮无新发 | 未复现 |
| 23:10–23:14 切房/重建（首次 guest） | 新增功能行为 | 仍 24h 内；本轮复核其 23:14:01 planet_tab→join_party→建自有房路径正常（§5C） | 正常行为（也是自愈样本） |
| #595 启动错配重建链（23:56:55–23:58:17） | 一次性瞬态 | 仍在 24h 内；#596 启动无 mismatch（expected=当前 guest） | 未复现 |
| #596 新功能生产观察 | — | **新增**：4.5h 运行稳定、无新 W/E/TB；0 次邀请弹窗/接受事件；座位/麦位正常；功能未验证（§3.9） | 新增（观察/待真机触发验证） |
| 01:00:57–01:01:33 UI 瞬态簇（7W+1E） | — | **新增**：#596 段单次 36s；collapse_seats/message_list/input_box 缺失；01:01:35–43 自愈；与 #594 23:07–23:08 同型 | 新增（事件驱动观察；自愈） |
| 遗留物 `logs/160` / `logs/\[W\]` / `温莉搜索结果.txt` / 旧 chat | 均在 | 实测仍在（131 B / 131 B / 56747 B；`ls -lb` 见 `\\[W\\]` 与旧 chat）；未动 | 仍存在（未动） |
| 24h 可用性口径 | 90.41%/90.24%/87.81% | **90.41%（进程）/85.90%（含暂停 3893s）**；增量 100% | 更新（窗口西移；暂停段变化） |
| 段外复检窗口 | 主日志 +141（00:02:50–00:04:46）；随后暂停 | **主日志 +1327 B，窗口后 12 条全 I（05:08:02–05:15:23，W/E/TB=0）**；无暂停，持续出歌 | 更新（健康，无异常） |

### 6.2 问题分级

- **P0**：无。
- **P1**：①**当前机器人停留 guest 房 `FM16319751`（00:03:27 起约 5h12m）且自有派对 `FM15321640` 已关闭**：24h 34 条 guest 拒绝回执（#596 15 条：用户管理命令 10、定时 5），#596 期间每小时 keyword/theme 定时静默失效（5/6 定时被拒），无漏播但功能降级；根因是操作者 `:room` + 持久化 `expected_party_id` 的设计行为（非代码缺陷），**需协调者/运维确认并决定是否执行离开动作**（建议见 §5E；本阶段未动手）。②既有停机事故 05:48（8020s）与 22:00（269s）：窗口内存在、已恢复、无复发（P1 运维观察，沿用前轮）。
- **P2**：无新增代码级 P2；`Service unavailable`=0、`_init_driver`=0（#596）、`Traceback`=0（#596）。
- **P3（观察/待验证）**：
  - #596 新功能（自动接受上座/上麦邀请弹窗）4.5h 内无真实弹窗触发，未验证（含 XPath 与 `timeout=2` 失败分支）。
  - #596 01:00:57–01:01:33 UI 瞬态簇（7W+1E，与既有 UI 超时/风险元素同型，自愈；与 guest 聊天扫描/座位面板收起并发有关，单次；不修，观察是否频发）。
  - 23:07 三个 timer 因 240s Appium proxy 超时延迟 7m26s（既有单次观察）。
  - `end` 命令在 `config.yaml:614-617` 为 `guest_allowed: true` 且描述写「非他人客房」，本轮日志未触发，需后续验收确认 guest 下 `/end` 的 UI 效果（测试 `test_exit_guest_party_with_confirm_end` 仅 mock 覆盖）。
  - 21:01 playlist 定时首试+重试失败（历史单次）、`ensure_release_date` HTTP 500（历史单次）、聊天窗兜底 W 对/进房瞬态/`play_mode_key` drift/D 级计数、既有 `_init_driver` 设备掉线事故、N2 无守护、P4/AC-PROD 第 2 整点、#589/#592 脚本化 E2E、真机 timer stop→start。

### 6.3 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| guest 房占用 5h+、群管拒绝、定时 keyword/theme 失败 | **不修；P1 运营状态上报协调者** | 根因是 Chainer 的 `:room FM16319751` + 持久化 `expected_party_id` 的设计行为（`invite_user`/`verify_current_room`/`update` 早退/单测均如此）；无代码缺陷；`/end` 或等待房主关闭可恢复；任务书禁止本阶段改房间状态（§5E/§9）。 |
| #596 01:00:57–01:01:33 W/E 瞬态簇（7W+1E） | **不修（单次事件、自愈、与既有 UI 失同步同型）** | 36s 内一次性；01:01:35–43 恢复；此后 ~4h 无 W/E；无 Traceback；无周期性。 |
| #596 新功能未触发 | **不修（无缺陷证据；仅观察）** | 4.5h 无异常，属于未触发/未验证而非缺陷；下一轮真实弹窗出现时再核查。 |
| 05:48 / 22:00 停机与 `_init_driver`×36、22:00 `broadcaster.py:60` Traceback | **不修（既有事故已恢复；观察）** | run48/run51 已单列；本轮无复发（TB 增量 0）。 |
| 22:57–23:09 Appium 240s 超时级联 + Timer 延迟 | **不修（历史单次设备/Appium 事件；观察）** | 沿用 run51；仅历史窗口内。 |
| 21:01 playlist 失败重试、21:32 HTTP 500 | **不修（历史单次；观察）** | 单次命令/外部 HTTP 失败；本轮无新发。 |
| 主题频率限制 W 级联（09:06、23:16、23:59） | **不修（既有模式；事件驱动）** | 均为 24h 窗口内历史事件（#594/#595）；#596 段未触发。 |
| 聊天窗 W 对 / sweep / 进房瞬态 / `play_mode_key` / D 级计数 | **不修（沿用 run43–run51 分类）** | 事件驱动、单次/自愈；本轮无劣化。 |
| 既有 05:48 事故 / N2 无守护 / P4 第 2 整点 / #589/#592 E2E / 真机 timer stop→start | **不修（验证项）** | 需真实窗口/真实设备；本轮未向生产投递命令。 |
| 遗留文件 `160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat | **不动（观察）** | 只在 logs 目录存在，未删/未读内容。 |

---

## 7. 修复链判定

### 7.1 判定：**不进入修复链**

逐条核对触发条件（任一满足即进入）：

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| 24h 窗口内出现周期性重复的 WARNING/ERROR | **否** | 24h 35 个 n≥2 签名均为事件驱动（既有设备掉线、聊天窗兜底、进房/座位瞬态、Appium 超时级联、主题限流、切房/建房、启动重建等），无固定间隔/整点重复 W/E；#596 段 W7+E1 仅 01:00:57–01:01:33 一个 36s 簇，随后 ~4h 为 0；增量无 n≥2 签名（§2.3、§3.8）。guest 拒绝回执为 `[I]`，非 W/E（§5D）。 |
| Traceback 增长 | **否** | 24h TB=2（#594 12:03:12 与 22:00:05，均既有/单次），增量 TB=0，*#595/#596=0*；无连续/聚类/周期；`TB_IN_LOCK=0`（§3.7）。 |
| 发现可复现的功能缺陷 | **否** | §5B：guest 常驻是 `:room` + 持久化 expected 的设计行为（`use_cases.py:1069-1096`, `1006-1007`, `1145-1146`；`room_state_store.py:18-38`；单测 `test_room_id_event_match_updates_state`）；§5C：guest 房关闭重建路径存在且有单测与 23:14 生产样本；#596 新代码无触发无报错；其余为单次事件/既有观察，无稳定复现缺陷。 |
| 需要修的 open issue | **否** | 两个 `gh issue list` 查询均 `[]`（§4）。 |
| 服务进程健康但行为异常（长期卡他人房间无法自愈、群管持续被拒、定时持续失败） | **否（不是缺陷性异常，是操作者意图 + 持久化设计下的 guest 常驻；需运维动作）** | 进程/Appium/adb 健康；`verify_current_room` 启动已执行并判定 expected 匹配；guest 房开着、expected=guest；`PartyService.update()` 按设计在 guest 早退；`room`/`end` 均 `guest_allowed: true` 提供操作出口。24h 34 回执、5 次定时被拒是后果；无代码缺陷可修（改代码反转设计会违背已文档化「persist expected room / guest mode」与单测）。按 §5E 上报协调者决定是否做运维动作（`/end` 或让房主关闭），本阶段不执行。 |

**结论：本轮不进入修复链。** 不创建修复节点所需四项（无「根因文件:行 / 最小修复方向 / 复现验证 / 测试」可交付给代码修复，因为无成立触发条件）；如协调者希望恢复完整宿主功能，请按 §5E 由运维/验收节点确认并执行 guest 退出（建议作为运维动作，而不是代码修复）。另：本轮 #596 已部署新功能未在真实弹窗上触发，建议下一轮或专门验收补验证。

### 7.2 不进入修复链的边界说明

- 本轮没有「为了产出而制造修复」：guest 状态可观测、影响明确，但代码与单测一致表明那是 `room` 命令的预期状态（操作者 Chainer 命令机器人去 FM16319751），且重启后按持久化 expected 返回该房是 `room_state_store.py` 的设计说明（「下次启动优先去哪间房」）。
- 如果产品层面希望「重启后不回到 guest 房」或「guest 房内定时任务失败时告警/跳过」，那属于**设计/需求变更**，不在本轮缺陷修复范围；需协调者/产品确认后另立 issue/PR，不能静默改动。

---

## 8. 下一轮关注点

1. **首要（本轮 P1 运营状态）**：确认协调者/运维对 guest 房 `FM16319751` 与已关闭自有房 `FM15321640` 的处置。若执行 `/end`（静默前缀，等级 ≥5），下一轮核查：`end_party_ui` 在 guest 下的 UI 实际结果、`Expected party ID updated: FM16319751 -> None`、回到首页 `planet_tab` 事件、`try_enter_existing_party`→`派对关闭了`→`create_party_flow`→`Room verified at room_id_event: FM15321640` 全链；若继续留 guest，统计每小时 keyword/theme 拒绝与用户命令拒绝，并确认 `data/room_state.json` 仍为 FM16319751。
2. **#596 新功能验证**：等待真实上座/上麦邀请弹窗出现，核查日志 `已接受房主的上座邀请`/`已接受群主的上麦邀请`（I）、`弹窗的「同意」/「接受」按钮不可点击`（W）、`seat_invite_*`/`mic_invite_*` 元素是否命中；同时看座位/麦位布局是否一致、无误触。
3. **设备/Appium 稳定性**：Note9 adb `getprop` 超时、Appium connection refused、240s UIA2 proxy 超时再发情况；N2 无守护风险仍在；`broadcaster.py:60` TypeError 是否复现。
4. **Timer**：继续核查整点单次触发与 `Loaded 33 timers`、21:00 类延迟；若 guest 状态仍在，区分「调度正常/白名单拒绝」；继续等待真实 `/timer stop` → 长间隔 → `timer` 路径。
5. **回归与待验证**：P4/AC-PROD 第 2 整点样本；#589/#592 脚本化真机 AC-E2E；#587 样本；`play_mode_key` 保持 W/I 观察；`Online users count mismatch`/`room_name_in_dialog` 保持 D；#596 01:00:57 UI 瞬态是否复发（若成为每小时/频繁复现，再单列评估）。
6. **遗留观察**：N2/O16/O17/O15、`logs/160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat 不清理；`config.local.yaml` 的 `auto_accept_*` 未覆盖保持原样。

---

## 9. 本轮量化总结（一句话）

- **远端**：两次快照（05:06:07 / 05:15:41，间隔 9m34s）基础设施健康（#596 `38a22d7`，Appium 200/ready，adb 双设备，SharePlay PID `2913756/2913777/2913780` 未变，主日志 57892→59219 B，+1327 B，窗口后 12 条全 I）；**未做恢复**；当前机器人处于 guest 房 `FM16319751`（`expected_party_id` 持久化于 `data/room_state.json`），自有 `FM15321640` 已关闭，需协调者/运维决定。
- **24h 窗口**（12-17 05:06:07→12-18 05:06:07）：n=**7236**（D=2964 / I=3963 / W=142 / E=65 / C=102 / TB=2）；#594 n=6178（W109/E58/TB2）+ #595 n=532（W26/E6/TB0）+ #596 n=526（W7/E1/TB0）；chat n=439（I404/C35）。**无周期性 WARNING**；新增仅 01:00:57–01:01:33 的 36s UI 瞬态簇（7W+1E，自愈）。
- **增量窗口**（00:55:01→05:06:07，15,066s）：n=**391**（D=78 / I=301 / W=7 / E=1 / C=4 / TB=0，全 #596）；W/E 全在同一 36s 簇；guest 拒绝回执 14 条（I，不计 W/E）；chat n=51。
- **停机/可用性**：24h 非计划停机 8020+269=8289s → 进程可用性 **90.41%**；含控制台暂停 3893s（当前已解除）→ **85.90%**；增量 **100%**。
- **Timer**：24h 30 次触发；#596 6 次（5 次 guest 拒绝 INFO：theme_1、keyword_1/2/4/5；1 次 playlist 成功 03:01:05）；无积压/无重复。
- **§5 结论**：A guest 约 5h12m、24h 34 回执（seat10/recommend8/admin7/gift4/keyword4/theme1），#596 5 次定时被拒无漏播；B 设计内（`room` 命令 + 持久化 expected），非缺陷；C 无自有房但无重建死角（`planet_tab`/`room_id_event` 路径 + 23:14 生产样本）；D 05:00:02 为 INFO+1/1 processed、非 W/E，但每小时 keyword 定时周期性 no-op；E 需运维/协调者决定（建议静默 `/end` 或让房主关房），本阶段未动手。
- **#596 生产观察**：4.5h 稳定，0 Traceback，0 新代码 marker，0 座位/麦位异常；功能未触发未验证。
- **回归**：#592/#593 无回退（lock W/E 24h=30、TB=0）；#589 无样本/无回退；#587 5 样本正序；P4 拒绝 0；D 级保持；issue 无 open。
- **修复链判定**：**不进入修复链**（§7）。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run52-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run52-patrol-report.md`

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；完整清单见健康报告 §4）

```text
全部通过 herdr --machine ushare-play-103 pane run/read w1:pA 执行（只读；展示读取为 pane read --source recent-unwrapped）：
  pane run w1:pA "bash /tmp/run52_snap.sh > /tmp/run52_root_snap1.out 2>&1 && echo DONE52_ROOT_SNAP1"
  pane run w1:pA "ls -l /tmp/run4* /tmp/run5* 2>/dev/null | tail -50 > /tmp/run52_tmp_ls.out 2>&1 && echo DONE52_TMP_LS"
  pane run w1:pA "cat /tmp/run52_root_snap1.out; echo '---TMPLS---'; cat /tmp/run52_tmp_ls.out"
  pane run w1:pA "cat /tmp/run51_mk.sh | nl -ba"
  pane run w1:pA "nl -ba /tmp/run51_analyze.py"
  pane run w1:pA "echo '===DIFF==='; diff /tmp/run51_analyze.py /tmp/run51_inc.py; echo '===CHECK2==='; nl -ba /tmp/run51_check2.py; echo '===LOCK==='; nl -ba /tmp/run51_lock.py; echo '===OUTSIDE==='; nl -ba /tmp/run51_outside.py"
  pane run w1:pA "ls -l --time-style=full-iso /home/tony/github.com/forchain/logs/ | grep -E 'chat|UShareIPlay'; ... head/tail ...; grep -nE '...' UShareIPlay.log | head -80"
  pane run w1:pA "wc -l /tmp/run51_analyze.py ... "
  pane run w1:pA "echo <base64 tar(run52_mk.sh,run52_check2.py,run52_lock.py,run52_outside.py)> | base64 -d | tar xzf - -C /tmp && echo UP52_OK > /tmp/run52_up.out"
  pane run w1:pA "bash /tmp/run52_mk.sh > /tmp/run52_mk.out 2>&1; python3 /tmp/run52_check2.py > ...; python3 /tmp/run52_lock.py > ...; python3 /tmp/run52_outside.py > ...; echo DONE52_ALL > /tmp/run52_all.done"
  pane run w1:pA "cat /tmp/run52_mk.out /tmp/run52_lock.out /tmp/run52_check2.out; grep -n '^===' /tmp/run52_an.out; wc -l ..."
  pane run w1:pA "sed -n '585,835p' /tmp/run52_an.out; sed -n '585,602p' ...; sed -n '627,700p' ...; sed -n '700,800p' ...; sed -n '800,898p' ...; sed -n '897,997p' ...; sed -n '581,702p' /tmp/run52_inc.out"
  pane run w1:pA "echo <base64 run52_fix.py> | base64 -d > /tmp/run52_fix.py && python3 /tmp/run52_fix.py && python3 /tmp/run52_analyze.py > /tmp/run52_an.out 2>&1 && python3 /tmp/run52_inc.py > /tmp/run52_inc.out 2>&1 && echo REFIX_OK > /tmp/run52_refix.out"
  pane run w1:pA "sed -n '115,240p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "echo <base64 run52_extra.py> | base64 -d > /tmp/run52_extra.py && python3 /tmp/run52_extra.py > /tmp/run52_extra.out 2>&1; wc -l /tmp/run52_extra.out; grep -n '^===' /tmp/run52_extra.out"
  pane run w1:pA "sed -n '1,75p' /tmp/run52_extra.out; sed -n '76,170p' ...; sed -n '170,240p' ...; sed -n '236,331p' ...; sed -n '331,471p' ..."
  pane run w1:pA "cd /home/tony/github.com/forchain/UShareIPlay && { echo '=== ROOM_STATE ==='; cat data/room_state.json 2>&1; echo; echo '=== CONFIG LOCAL ==='; grep -nE 'default_party_id|party_restart_minutes|auto_accept' config.local.yaml 2>&1; echo '=== GIT ==='; git log -1 --oneline; git status --short; echo '=== LEFTOVERS ==='; ls -l logs/160 'logs/[W]' 温莉搜索结果.txt 2>&1; } > /tmp/run52_root_state.out 2>&1; bash /tmp/run52_snap.sh > /tmp/run52_root_snap2.out 2>&1; echo DONE52_SNAP2 > /tmp/run52_snap2.done"
  pane run w1:pA "cat /tmp/run52_root_state.out; echo '=== SNAP2 ==='; cat /tmp/run52_root_snap2.out"
  pane run w1:pA "ls -l --time-style=full-iso /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/[W]' /home/tony/github.com/forchain/logs/温莉搜索结果.txt .../data/room_state.json 2>&1; echo '=== WC ==='; wc -l .../UShareIPlay.log"
  pane run w1:pA "ls -lb /home/tony/github.com/forchain/logs/ | grep -E 'W|160|温莉'; awk '/^12-18 05:0[6-9]|^12-18 05:1[0-9]/{n++; lvl[\$3]++} END{print \"AFTER_050607 n=\" n; for (k in lvl) print k, lvl[k]}' .../UShareIPlay.log"
  pane run w1:pA "echo '=== SIGCOUNT ==='; grep -c '^SIG n=' /tmp/run52_an.out; ... GREP 上座/上麦/邀请/invite/dialog/弹窗, 座位/麦位, FocusSeatObservation"
  pane run w1:pA "cd /home/tony/github.com/forchain/logs && grep -h '_timer_loop:126 - Triggering timer' ... | awk '\$2>=\"05:06:07\" || \$1==\"12-18\"' > /tmp/run52_timers_24h.out; wc -l ...; cat ..."
  pane run w1:pA "grep -nE '^12-17 23:1[0-4]' .../UShareIPlay_2026-12-17_23-23-30.log | grep -vE ...; grep -nE '^12-17 23:1[34]' ... | grep -vE ..."
  pane run w1:pA "grep -nE '^12-18 00:04:(2[5-9]|3[0-9]|4[0-6])' .../UShareIPlay_2026-12-18_00-04-46.log | grep -vE ..."
```

- 新增远端 `/tmp/run52_*` 只读辅助文件见健康报告 §4；本地只新增两份报告；未提交、未推送、未修改任何仓库代码或远端状态。
