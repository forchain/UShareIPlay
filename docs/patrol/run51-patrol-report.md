# run51 巡检报告（24h 日志复核 + 增量复核 + issue 巡检 + 回归复核 + §5 A~D 结论 + 修复链判定）

- 主控 task：`task_446ca7d83d57`；dispatch：`ctx_d92be79b52ac`；轮次：run51（2026-12-18 00:0x CST）。
- 时间基准：远端首轮快照 **`2026-12-18 00:02:47 CST`**（远端旧时钟；本轮窗口终点）→ 正式复检 **`2026-12-18 00:18:31 CST`**（远端时钟已校正；同 PID lstart 差 +4m55s 说明时钟校正而非重启；实际间隔约 10m49s），见 [run51-health-report.md](./run51-health-report.md) §2。
- 本轮 24h 分析窗口：**`12-17 00:02:47 → 12-18 00:02:47 CST`**（86,400s，按日志时间戳裁剪）。
- 重点增量窗口：**`12-17 20:10:36 → 12-18 00:02:47 CST`**（13,931s，约 3h52m11s；run50 首轮快照 → 本轮首轮快照）。
- 当前构建 = **#595（`e32ed2cd65fe854ef8a60d40707b629081af0e0e`，PR #595，squash `fix(invite): 搜索派对前切到「派对」标签，避免把在线派对误判为已关闭 (#595)`，提交时间 12-18 00:00:22）**。
- 文件映射修正（相对任务书）：除 `UShareIPlay_2026-12-17_05-48-58.log`=#594A、`UShareIPlay.log`=#595（当前段 23:56:55 起）外，增量窗口内新增两次日志轮转：**`UShareIPlay_2026-12-17_22-00-08.log`=#594B**（08:02:38–22:00:08）与 **`UShareIPlay_2026-12-17_23-23-30.log`=#594C**（22:04:37–23:23:30）。`BUILD_STATS` 将 #594A/#594B/#594C 合并记为 `#594`，`FILE_STATS`/`check2` 分文件单列。
- **关键结论（本轮）**：
  1. **基础设施/进程健康**：两次快照 Appium 200/ready、adb 双设备、SharePlay PIDs 未变、HEAD `e32ed2c` 未变；**未做恢复**。但快照2 时运行期处于**外部控制台 `!stop` 暂停**（日志 00:04:45 起，`Application stopped=0`，进程存活）且处于他人房间 `FM16319751`，日志停更但非停机；
  2. 增量窗口新增 **W=83 / E=18 / Traceback=1**（#594 W64/E17/TB1 + #595 W19/E1/TB0）；24h 窗口 **W=145 / E=59 / Traceback=2**。**无周期性 WARNING**；增量增长来自 22:00 设备/Appium 停机（269s）、22:57–23:09 Appium 240s proxy 超时引发的 UI 级联、23:10–23:14 房间切换/重建、23:16–23:23 主题限流/room 命令、23:56–23:58 #595 启动房间重建链，均为单次事件驱动。
  3. 新发现 `22:00:08–22:04:37` 269s 非计划停机（Note9 adb `getprop` 60s 超时 → Appium 连接拒绝 → `Application stopped`；外部重启 Appium/SharePlay 恢复）；24h 进程可用性由 run50 的 90.72% 降为 **90.41%**（含计划部署 140s 为 **90.24%**）；另有两段控制台 `!stop` 暂停（23:19:33–23:21:13 100s、23:23:28–23:56:55 2007s）。
  4. **§5 四条结论**：A 一次性启动恢复瞬态（非可复现功能缺陷）；B `派对关闭了` 为**真阳性**（FM15321640 当时已关闭，非 #595 漏改）；C 82s 属**房间能力降级/启动重建窗口**（非不可用；期间无命令处理，23:58:18/20 起恢复处理）；D 房间错配退出重建为设计内行为，24h 4 次启动中仅 1 次走 missmatch→重建→`room_id_event` 自愈，`Room verified at room_id_event` 3 次均为新建/重建后标准确认路径。
  5. **修复链判定：不进入修复链**（无周期性 WARNING/ERROR；Traceback 无增长趋势（24h=2、增量=1 为单次瞬态）；无复现功能缺陷；无 open issue；行为异常项为外部 `!stop` 暂停/当前 guest 房间，需协调者确认，不属代码修复链）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**8104**，D=3447 / I=4336 / **W=145 / E=59** / C=117，`Traceback`=**2** | #593C n=438（W8/E0/TB0）+ #594 n=7275（W118/E58/TB2；#594A 1175、#594B 4804、#594C 1296）+ #595 n=391（W19/E1/TB0）（§2.1）；chat n=458（I=420 / C=38 / W=0 / E=0 / TB=0）。 |
| 增量窗口日志（20:10:36→00:02:47） | n=**1936**，D=719 / I=1086 / **W=83 / E=18** / C=30，`Traceback`=**1** | #594 n=1545（W64/E17/TB1：20:13–22:00 249 条 + 22:04–23:23 1296 条）+ #595 n=391（W19/E1/TB0，23:56:55–00:02:46）（§2.2）；chat n=81（I=67 / C=14）。 |
| 巡检窗口内停机 | **无（00:02:47–00:18:31 无 `Application stopped`/重启）** | 两次快照 PIDs `2904351/2904371/2904374` 与 HEAD 未变；当前段 `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1；快照2 日志停更因外部 `!stop` 暂停（`toggle_paused=1`、`paused by !stop=1`、进程存活）。 |
| 24h 内停机事故 | **两段非计划 + 一段计划**：05:48:58–08:02:38 **8020s**（既有 run48）；**22:00:08–22:04:37 269s（新增）**；00:49:58–00:52:18 140s 计划部署（#593→#594） | 05-48-58 末条/22-00-08 首条；22-00-08 末条/23-23-30 首条；00-49-58 末条/05-48-58 首条（§2.4）。 |
| **周期性 WARNING 判定** | **无周期性 WARNING/ERROR【已证实】** | 24h 25 个 n≥2 签名除 `_init_driver`×36（既有 05:48 设备掉线）外均为事件驱动；增量 83 W/18 E 全部集中在 22:00 停机、22:57–23:09 Appium 超时级联、23:10–23:14 房间切换/重建、23:16–23:23 主题限流/room 命令、23:56–23:58 #595 启动链；无固定间隔、无整点重复（§2.3）。 |
| 24h 可用性 | **进程可用性 90.41%（含计划部署 140s 为 90.24%）**；另记录控制台暂停 100s+2007s（进程存活，不计停机） | (86400−8020−269)/86400=90.41%；(86400−8020−269−140)/86400=90.24%；若将控制台暂停 2107s 计为行为不可用 = **87.81%**（§2.4）。 |
| 增量可用性 | 进程 98.07%（仅 22:00–22:04 269s）；若计控制台暂停 2107s 为 82.94% | 窗口 13,931s；(13931−269)/13931；见 §2.4。 |
| Timer 修复（#594）生产生效 | **是（01:00–22:00 整点单次触发；23:00 三 timer 延迟 7m26s 但各单次；无积压/无重复）** | 24h `Triggering timer` 30 条（01–22 整点单次；23:07:26 keyword_23_1/theme_sleep/timer_23 因 22:57:43 `inspect_occupant` 240s Appium proxy 超时阻塞事件循环而延迟；00:00:10 notice_0+keyword_0）；`Loaded 33 timers` 4 次（00:52:18/08:02:38/22:04:37/23:56:55）无启动积压；无 `/timer stop`（§3.1）。 |
| 房间/派对事件 | 正常自愈；24h `Room verified` 6 次（startup 3 + room_id_event 3）；`Room ID mismatch` 1 次（23:56:55 startup）；当前（窗口外 00:03:27 起）被 `room` 命令带入 `FM16319751` guest 后被暂停 | 07:44–23:59 详见 §2.1/§3.2/§5；当前状态见 health-report §2.3。 |
| **Traceback 趋势** | **增量 TB=1（22:00:05 broadcaster TypeError，单次瞬态）；24h TB=2（+ 12:03:12 click_element_at 既有）** | 无 #595 Traceback；无连续/周期出现；`TB_IN_LOCK=0`（§3.7）。 |
| 增量新事件 | **22:00 停机、21:01 playlist 首试双失败、22:57–23:09 Appium 超时级联+Timer 延迟、23:10–23:14 切房/重建、23:16–23:23 主题限流/room 命令、23:56–23:58 #595 启动链、23:59–00:00 主题限流** | 逐条见 §3.8；均为事件驱动，均自愈或单次失败。 |
| #592/#593 回归 | **无回退证据；脚本化 AC-E2E 仍未做** | 24h `chat_backfill` 104 对平衡 + #595 边界 1 次未释放（快照后释放）；锁内 W/E 24h=40（#593C 6/#594A 4/#594B 19/#594C 11）、`TB_IN_LOCK=0`；增量 17 对 + 边界 1、锁内 W/E=11（#594C）、TB=0（§3.3）。 |
| #589 回归 | **无回退证据；24h 与增量均无房主礼物/热力触发样本** | 24h `Gift received from user`=0、`handle_gift_receive`=0、`dispatch_intake:407`=0、`Heat contribution received`=0；chat 礼物播报 13 条（增量 4 条 Outlier 送礼），均非房主直送格式；历史 12-16 23:50:46 已滚出窗口（§3.4）。 |
| #587 回归 | **未回退（24h 5 次样本均正序；增量 0 样本）** | 09:27:04→20（16s）、10:41:35→53（18s）、14:33:37→54（17s）、15:07:54→08:11（17s）、16:46:30→43（13s）；`Clicked next button`=5、`正在添加`=10；增量两指标均 0（§3.5）。 |
| P4 / AC-PROD | **24h 0 次拒绝、增量 0；`retrying (` 增量 1 次为 21:01 playlist 失败重试（非 song protection）；仍缺第 2 整点** | 24h `rejected by song protection`=0；09:00–20:00 整点 `Playback started` 均 `requester=Timer`，无其他用户占用样本；21:01:37 `execute:264 retrying (1/1)`（§3.6）。 |
| `play_mode_key` / D 级项 | `play_mode_key` 24h 8 条（W drift 2 次：15:00:21、17:00:17，均立即 I self-heal；增量仅 2 条 I self-heal：23:10:03、23:58:48）；`Online users count mismatch` 24h=10（全 D）、增量 2；`room_name_in_dialog` 24h=34（全 D）、增量 6 | check2 全文件等级皆 D；窗口内计数来自 KEY_PATTERNS（§3.6）。 |
| issue 巡检 | **无 open issue（两个查询均 `[]`）** | 2026-12-18 00:26:06 CST 本地只读 `gh issue list`；活跃账号 `forchain`（§4）。 |
| **修复链判定** | **不进入修复链** | 无周期性重复 WARNING/ERROR；Traceback 无增长；B 结论为真阳性/非漏改分支；无 open issue；服务基础设施健康（当前 `!stop` 暂停属运维状态，见 §7 边界说明）（§7）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由时间/轮询驱动（周期性）= 周期性 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项；单次连续事故引发的重试/超时级联单列并按根因判定。可复现功能缺陷、Traceback 增长、服务行为异常（进程健康）也构成修复链触发条件（§7）。
- 签名归一化：数字替换为 `N`，在 W/E 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。Appium `Stacktrace:`/工具超时堆叠不计入 `Traceback`（如 23:57:35 `wait_for_any_element` E 的 `Message:`/`Stacktrace:` 体不计 TB）。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，不是消息实际发送时刻；不据此推断发送延迟或用户行为。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；跨文件 transition gap 同判。`!stop` 暂停（进程存活）不计停机，但单列；配置化派对重启（单人满 60 分钟）单列；启动房间重建窗口（82s）单列为房间能力降级。
- **时钟校正口径**：快照1 远端时钟比本机慢 4m55s；快照2 已校正（与本地一致）。文档中的窗口与日志时间均按**日志时间戳**口径；快照2 的 `ps lstart` 已随系统时钟校正 +4m55s（同 PID）。精确校正时刻无日志直接记录（【推断】在两次快照之间，可能在 00:04:46 暂停之后）。
- 文件映射：`UShareIPlay_2026-12-17_00-49-58.log`=#593C（文件内含 12-15/12-16 记录，窗口按 ts 裁剪）；`UShareIPlay_2026-12-17_05-48-58.log`=#594A；`UShareIPlay_2026-12-17_22-00-08.log`=#594B；`UShareIPlay_2026-12-17_23-23-30.log`=#594C；`UShareIPlay.log`=#595（23:56:55 起）。`BUILD_STATS` 中 #594A/#594B/#594C 合并记 `#594`。
- 面板清单（`pane list` 实测）：`w1:p1` `./appium.sh`、`w1:pB` `run.sh`（focused）、`w1:p9` 仓库 shell、`w1:pA`/`w1:p5`/`w1:pC` logs shell、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（无关）。

---

## 2. 本轮两个窗口

### 2.1 24h 窗口 `12-17 00:02:47 → 12-18 00:02:47`（86,400s）

原始输出（`/tmp/run51_an.out` 节选）：

```text
=== WINDOW ===
WIN_START=2026-12-17 00:02:47 WIN_END=2026-12-18 00:02:47
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#595 n=391 D=125 I=245 W=19 E=1 C=1 TB=0 first=12-17 23:56:55 last=12-18 00:02:46
UShareIPlay_2026-12-17_00-49-58.log build=#593C n=438 D=215 I=206 W=8 E=0 C=9 TB=0 first=12-17 00:03:42 last=12-17 00:49:58
UShareIPlay_2026-12-17_05-48-58.log build=#594 n=1175 D=434 I=680 W=9 E=36 C=16 TB=0 first=12-17 00:52:18 last=12-17 05:48:58
UShareIPlay_2026-12-17_22-00-08.log build=#594 n=4804 D=2143 I=2530 W=57 E=8 C=66 TB=2 first=12-17 08:02:38 last=12-17 22:00:08
UShareIPlay_2026-12-17_23-23-30.log build=#594 n=1296 D=530 I=675 W=52 E=14 C=25 TB=0 first=12-17 22:04:37 last=12-17 23:23:30
=== BUILD_STATS ===
#593C n=438 D=215 I=206 W=8 E=0 C=9 TB=0
#594 n=7275 D=3107 I=3885 W=118 E=58 C=107 TB=2
#595 n=391 D=125 I=245 W=19 E=1 C=1 TB=0
TOTAL n=8104 D=3447 I=4336 W=145 E=59 C=117 TB=2
=== CHAT_STATS ===
chat.log n=3 D=0 I=1 W=0 E=0 C=2 TB=0 first=12-17 23:59:53 last=12-18 00:02:03
chat_2026-12-17_00-51-35.log n=30 D=0 I=27 W=0 E=0 C=3 TB=0 first=12-17 00:03:55 last=12-17 00:51:35
chat_2026-12-17_05-02-01.log n=51 D=0 I=48 W=0 E=0 C=3 TB=0 first=12-17 00:53:04 last=12-17 05:02:01
chat_2026-12-17_21-45-12.log n=311 D=0 I=292 W=0 E=0 C=19 TB=0 first=12-17 08:03:24 last=12-17 21:45:12
chat_2026-12-17_23-23-01.log n=63 D=0 I=52 W=0 E=0 C=11 TB=0 first=12-17 22:07:28 last=12-17 23:23:01
CHAT_TOTAL n=458 D=0 I=420 W=0 E=0 C=38
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 13  [Heat contribution] = 0  [GIFT] = 0  [+16666] = 0  [+9999] = 0  [+99990] = 0  [skip] = 0  [cancelled by administrative] = 0  [souler[] = 159
```

| 文件 | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-17_00-49-58.log` | **#593C** | 438 | 215 | 206 | 8 | 0 | 9 | 0 | 12-17 00:03:42→00:49:58 |
| `UShareIPlay_2026-12-17_05-48-58.log` | **#594A** | 1175 | 434 | 680 | 9 | 36 | 16 | 0 | 12-17 00:52:18→05:48:58 |
| `UShareIPlay_2026-12-17_22-00-08.log` | **#594B** | 4804 | 2143 | 2530 | 57 | 8 | 66 | 2 | 12-17 08:02:38→22:00:08 |
| `UShareIPlay_2026-12-17_23-23-30.log` | **#594C** | 1296 | 530 | 675 | 52 | 14 | 25 | 0 | 12-17 22:04:37→23:23:30 |
| `UShareIPlay.log` | **#595（当前）** | 391 | 125 | 245 | 19 | 1 | 1 | 0 | 12-17 23:56:55→12-18 00:02:46 |
| **合计** | — | **8104** | **3447** | **4336** | **145** | **59** | **117** | **2** | — |

**小时分布（24h）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-17 00（00:02 起） | 600 | 262 | 319 | 8 | 0 | 11 | 0 |
| 12-17 01 | 297 | 127 | 162 | 3 | 0 | 5 | 0 |
| 12-17 02 | 315 | 126 | 177 | 5 | 0 | 7 | 0 |
| 12-17 03 | 136 | 51 | 83 | 0 | 0 | 2 | 0 |
| 12-17 04 | 104 | 34 | 69 | 1 | 0 | 0 | 0 |
| 12-17 05 | 161 | 49 | 76 | 0 | 36 | 0 | 0 |
| 12-17 06 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 12-17 07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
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
| 12-18 00（至 00:02） | 167 | 71 | 86 | 9 | 0 | 1 | 0 |

（各小时 n 合计 8104，与 FILE_STATS 一致；06/07 无记录 = 既有 05:48–08:02 停机期；08 为 08:02 重启后；22:00–22:04 停机体现在 22 时内。）

**W/E 签名聚合（24h 窗口全部 n≥2 签名，共 25 个；n≥2 合计 160 条，n=1 共 44 条，合计 204 = W145 + E59）**：

| # | 签名（数字归一为 N） | 级别 | 24h 次数 | 构建 / 时间（CST；除注明 12-17） | 定性 | 增量次数 |
|---:|---|---|---:|---|---|---:|
| 1 | `_init_driver:N - 初始化 Appium Remote Driver 失败: ... Unable to find an active device or emulator with OS N ...` | **E** | **36** | #594A 36：12-17 05:47:56–05:48:57（每 1–3s） | 单次设备掉线恢复重试风暴（非周期；run48 已记录，单列判定不修，§3.6） | 0 |
| 2 | `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 14 | #593C 3（00:25:01,00:27:01,00:32:01）；#594 11（01:11:15,02:10:25,10:43:19,14:04:57,14:26:15,15:17:36,15:21:21,15:31:55,15:41:48,15:53:15,16:13:34） | `chat_backfill` 锁内；click-outside 1.0s 未消失，press_back attempt 1 自愈 | 0 |
| 3 | `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 14 | 与 #2 同刻（00:25:00 → 16:13:34） | 与 #2 成对 | 0 |
| 4 | `_handle_occupied_seat:N - No occupant for seat N` | W | 13 | #594 12 + #595 1：02:02:35,11:21:26,12:58:33,14:01:37,18:12:32,20:58:25,21:00:57,22:07:56,22:48:18,22:49:36,22:56:50,23:17:18,00:00:27 | 进房/座位检查瞬态；单次自愈；含 Outlier/Chainer 等进房座位检查 | 8 |
| 5 | `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 13 | #593C 1（00:28:40）；#594 9（01:02:12,09:02:48,11:20:31,22:48:27,22:56:57,23:13:53,23:13:57,23:19:26,23:21:27）；#595 3（23:57:07,23:57:37,23:57:40） | 未知页/页面切换自动返回；单次事件 | 9 |
| 6 | `handle:N - Failed to find greet button` | W | 9 | #593C 1（00:26:53）；#594 7（11:21:26,13:40:07,14:02:46,15:19:52,21:00:58,22:08:22,22:49:36）；#595 1（00:00:27） | 进房/新粉丝 greeter 流程未找到按钮；单次事件 | 4 |
| 7 | `wait_for_any_element:N - wait_for_any_element: ['item_left_back', 'titlebar_back_ivbtn', 'go_back', 'go_back_N', 'hN_back', 'group_back', 'close_button', 'close_btn', 'activity_back'] 超时未找到任何元素` | E | 6 | #594 6：23:10:30,23:10:43,23:10:45,23:21:54,23:22:42,23:22:45 | `room`/invite 流程导航回大厅时未知页面；单次事件（命令最终成功/按预期失败） | 6 |
| 8 | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 5 | #594 5：11:30:16,23:09:34,23:12:13,23:16:57,23:23:30 | `chat_backfill` 锁内补漏扫描到最大次数；会话结束自愈 | 4 |
| 9 | `ensure_closed:N - close_drawer did not close room info window, falling back to press_back` | W | 4 | #594 3（09:06:37,23:08:46,23:16:36）；#595 1（00:00:06） | 主题/title 更新后的房间信息窗收起兜底；事件驱动 | 3 |
| 10 | `wait_for_element:N - Element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | W | 4 | 09:06:36,23:08:46,23:16:36,00:00:06 | 与 #9 同批 | 3 |
| 11 | `wait_for_element:N - Element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | W | 4 | 09:06:33,23:08:42,23:16:32,00:00:02 | 与 #9 同批 | 3 |
| 12 | `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | W | 4 | 09:06:35,23:08:45,23:16:35,00:00:05 | 与 #9 同批 | 3 |
| 13 | `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 4 | 12:58:39,14:01:44,18:12:38,20:58:37 | 资料卡/管理邀请确认框收起；单次事件（回退 close_button 成功） | 1 |
| 14 | `wait_for_element_clickable:N - Clickable element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | W | 4 | 09:06:32,23:08:41,23:16:31,00:00:01 | 与 #9 同批 | 3 |
| 15 | `_classify:N - Update topic too frequently, hide edit topic dialog` | W | 3 | #594 2（09:06:29,23:16:28）；#595 1（23:59:58） | 主题更新频率限制；事件驱动（用户/命令短时间多次更新）；单次自愈 | 2 |
| 16 | `_flush_row:N - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | W | 3 | #594 2（09:06:37,23:16:36）；#595 1（00:00:06） | 与 #15 同批；后续重试成功（23:23:08/00:04 前完成） | 2 |
| 17 | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 3 | #594 3：23:07:27,23:07:29,23:09:09 | Appium 240s 超时后 UI 状态失同步（§3.8） | 3 |
| 18 | `try_enter_existing_party:N - 派对关闭了` | W | 3 | #594 2（09:02:56,23:14:05）；#595 1（23:57:47） | 派对已关闭时重建自己的派对（`room_card` 在但 `party_online` 缺）；单次 | 2 |
| 19 | `_playlist_enter:N - Failed to query music in playlist` | W | 2 | #594 2（21:01:37,21:02:05） | 用户/Timer playlist 命令在 QQMusic 首页 `search_entry` 20s 超时；重试 1/1 后仍失败（单次命令失败） | 2 |
| 20 | `execute:N - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` | W | 2 | 与 #19 同刻 | 与 #19 同批 | 2 |
| 21 | `expand_and_find_desks:N - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | E | 2 | 14:02:46,23:09:08 | 弹窗/页面覆盖时座位重扫失败；单次事件（命令仍成功/后续恢复） | 1 |
| 22 | `invite_user:N - Target party FMN is closed or not found, restoring previous party` | W | 2 | #594 2（23:22:03 FM13510843；23:22:54 FM16319751） | `room` 命令目标派对判定不可用（旧构建 `_check_target_party_online` 全标签超时，§5B）；已恢复原房 | 2 |
| 23 | `wait_for_any_element:N - wait_for_any_element: ['party_online', 'room_card', 'parties_search', 'party_search_empty', 'no_party_from_hall'] 超时未找到任何元素` | E | 2 | #594 2（23:22:03,23:22:54） | 与 #22 成对（旧构建 5s 超时） | 2 |
| 24 | `wait_for_any_element:N - wait_for_any_element: ['party_setting_title', 'party_setting_button'] 超时未找到任何元素` | E | 2 | #594 2（11:20:14,11:20:24，间隔 10s） | 单次用户 `recommend` 命令首试失败（2 次等待），11:21:27 重试成功 | 0 |
| 25 | `wait_for_element:N - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within N seconds` | W | 2 | #594 2（21:01:37,21:02:05） | 与 #19 成对 | 2 |

- **n=1 共 44 条（#594 37 条、#595 7 条）**；完整清单见 `/tmp/run51_an.out`（`=== SIGS_N=1 ===`）。关键项：
  - **#595 新增 n=1（7 条）**：23:56:55 `verify_current_room` mismatch W、23:56:55 `leave_and_recreate_party` W、23:57:23 `wait_for_element search_box` W、23:57:24 `未找到搜索框` W、23:57:35 `wait_for_any_element ['create_party_entry','create_room_entry']` E、23:57:35 `未找到派对入口` W、00:02:14 `Stale element reference for soul_webview` W。
  - **#594 代表 n=1**：02:02:38/40 `未找到用户` W×2；04:00:27 `_read_first_track` W；09:02:46 `drawer_session` W；11:19:56 `_handle_occupied_seat` E（已在 9 号座）；11:20:30 `set_recommendation` W + `wait_for_element_clickable party_setting_button` W；12:03:12 `click_element_at` E（Traceback，§3.7）；15:00:21 / 17:00:17 `play_mode_key` drift W；21:01:37 `execute retrying` W；21:32:12 `ensure_release_date` HTTP 500 W；22:00:05 `_init_driver` E、`update_playback_info_cache` E（Traceback）、22:00:07 `_init_driver` E（Appium 连接检测失败）；23:07–23:23 的 UI 超时/房间切换/暂停相关 W/E（23:07:26 `_dismiss_card` W、23:07:39/50 message_list W×3、23:08:01 `send_message` E、23:08:15 `switch_and_click` E + ensure_open W + wait clickable W、23:08:36/39 title/go_back W、23:08:46 `_flush_row` W、23:08:58 collapse_seats W×2、23:09:03 avatar_card E、23:09:08 expand W、23:10:50 confirm_end W、23:11:01 grab_mic W+E、23:14:13 ensure_synced W、23:16:57 sweep W?（已归 #8）、23:19:33 send_message E + paused skip W、23:19:26/23:21:27 react W 已在 #5、23:17:18 occupied 已在 #4 等）；详见 inc 表。
- 注意：`_init_driver`×36 的堆叠为 Appium `Stacktrace:`，按口径不计 `Traceback`（其 TB=0）；22:00:05 `update_playback_info_cache` 含 Python `Traceback`，计 1 TB。

**KEY_PATTERNS（24h，`/tmp/run51_an.out`）**：

```text
Heat contribution received=0 | GIFT_RECEIVE=0 | handle_gift_receive=0 | cumulative_heat=0 | Gift received from user=0 | Heat=0
rejected by song protection=0 | retrying (=1 (#594=1) | 正在添加=10 (#594=10) | Clicked next button=5 (#594=5)
chat_backfill=209 (#593C=16 #594=192 #595=1) | _scan_missed_history=108 (#593C=8 #594=99 #595=1)
Application stopped=2 (#594=2) | logger 设置完成=8 (#594=6 #595=2) | 开始主监控循环=4 (#594=3 #595=1)
toggle_paused=3 (#594=3) | paused by !stop=3 (#594=3) | Entering console mode=0 | Stopping the monitoring=0
Room verified=6 (#594=5 #595=1) | Online users count mismatch=10 (#593C=2 #594=8, all D) | room_name_in_dialog=34 (#593C=1 #594=31 #595=2, all D) | play_mode_key=8 (#594=7 #595=1)
_read_playlist_items:87=0 | confirm_seat:653=0 | _init_driver=38 (#594=38) | Service unavailable=0 | retry in=4 (#594=3 #595=1)
Playback started=25 (#594=23 #595=2) | Own message skipped=80 (#593C=3 #594=77) | Failed to seat owner=0 | InvalidElementStateException=0 | StaleElementReferenceException=2 (#594=2)
Traceback=2 (#594=2) | userRoot=0 | dispatch_intake:407=0
```

- **`Traceback`（24h=2）**：① `12-17 12:03:12 [E]click_element_at:148` StaleElementReferenceException（`gesture_handler.py:126` `size = element.size`；Timer `notice_12` 更新流程，12:03:14 重试成功、12:03:15 成功设置 notice；run50 已记录，同签名 12-16 00:12:31 也出现过）；② `12-17 22:00:05 [E]update_playback_info_cache:63` `TypeError: 'NoneType' object does not support item assignment`（`broadcaster.py:60` `info['state'] = None`；`get_playback_info()` 在 Appium 断连时返回 None；已由 except 捕获并设置 error 缓存；与 22:00 事件同刻，单次）。
- **`StaleElementReferenceException`=2（#594）**：04:00:27 `_read_first_track`（DOM 元素不再存在，W）+ 12:03:12 `click_element_at`（E，Traceback）；无 #595 计数。
- **关键 #594/#593C 事件（24h 内前段，沿用 run49/50 分类）**：00:25–00:32/01:11/02:10/10:43/14:04/14:26/15:17–16:13/01 `chat_backfill` 聊天窗关闭兜底 W 对（共 14 对）；00:26/02:02/11:21/13:40/14:02/15:19/18:12/20:58–22:49 greet/seat 检查瞬态；09:02 单人满 60 分钟自动重启（约 44s 进程存活）→ 09:06 主题频率限制 W×7；11:19–11:21 Outlier 回房 admin/recommend 首试失败重试成功 + 12:03 notice 单次 TB；12-17 21:01 playlist 失败重试（详见增量）；22:57–23:09 Appium 超时级联（增量）；23:10–23:14 切房/重建；23:16 主题频率限制；23:56–23:58 #595 启动重建链（§5）。
- **注意**：`Room verified` 6 条对应 `#594` 5 条（00:52:19 startup、08:02:39 startup、09:03:24 room_id_event、22:04:39 startup、23:14:35 room_id_event）+ `#595` 1 条（23:58:17 room_id_event）；`00-49-58.log` 中 3 条 `Room verified` 时间均在 12-15/12-16 23:35（早于本窗口起点），不计入。

### 2.2 重点增量窗口 `12-17 20:10:36 → 12-18 00:02:47`（13,931s，约 3h52m11s）

原始输出（`/tmp/run51_inc.out` 节选）：

```text
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#595 n=391 D=125 I=245 W=19 E=1 C=1 TB=0 first=12-17 23:56:55 last=12-18 00:02:46
UShareIPlay_2026-12-17_22-00-08.log build=#594 n=249 D=64 I=166 W=12 E=3 C=4 TB=1 first=12-17 20:13:38 last=12-17 22:00:08
UShareIPlay_2026-12-17_23-23-30.log build=#594 n=1296 D=530 I=675 W=52 E=14 C=25 TB=0 first=12-17 22:04:37 last=12-17 23:23:30
=== BUILD_STATS ===
#593C n=0 D=0 I=0 W=0 E=0 C=0 TB=0
#594 n=1545 D=594 I=841 W=64 E=17 C=29 TB=1
#595 n=391 D=125 I=245 W=19 E=1 C=1 TB=0
TOTAL n=1936 D=719 I=1086 W=83 E=18 C=30 TB=1
=== CHAT_STATS ===
chat.log n=3 D=0 I=1 W=0 E=0 C=2 TB=0 first=12-17 23:59:53 last=12-18 00:02:03
chat_2026-12-17_21-45-12.log n=15 D=0 I=14 W=0 E=0 C=1 TB=0 first=12-17 20:11:50 last=12-17 21:45:12
chat_2026-12-17_23-23-01.log n=63 D=0 I=52 W=0 E=0 C=11 TB=0 first=12-17 22:07:28 last=12-17 23:23:01
CHAT_TOTAL n=81 D=0 I=67 W=0 E=0 C=14
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 4  [Heat contribution] = 0  [GIFT] = 0  [+16666] = 0  [skip] = 0  [cancelled by administrative] = 0  [souler[] = 24
```

**增量窗口小时分布**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-17 20（20:10 起） | 117 | 35 | 77 | 2 | 0 | 3 | 0 |
| 12-17 21 | 116 | 27 | 78 | 10 | 0 | 1 | 0 |
| 12-17 22 | 526 | 203 | 304 | 8 | 3 | 8 | 1 |
| 12-17 23 | 1010 | 383 | 541 | 54 | 15 | 17 | 0 |
| 12-18 00（至 00:02） | 167 | 71 | 86 | 9 | 0 | 1 | 0 |
| **合计** | **1936** | **719** | **1086** | **83** | **18** | **30** | **1** |

- **增量 W/E 签名（n≥2 共 19 个；n≥2 合计 65 条，n=1 共 36 条，合计 101 = W83 + E18）**：

| # | 签名 | 级别 | 增量次数 | 构建 / 时间（CST） | 定性 |
|---:|---|---|---:|---|---|
| 1 | `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 9 | #594 6（22:48:27,22:56:57,23:13:53,23:13:57,23:19:26,23:21:27）+ #595 3（23:57:07,23:57:37,23:57:40） | 未知页自动返回；事件驱动 |
| 2 | `_handle_occupied_seat:N - No occupant for seat N` | W | 8 | #594 7（20:58:25,21:00:57,22:07:56,22:48:18,22:49:36,22:56:50,23:17:18）+ #595 1（00:00:27） | 用户进房/座位检查瞬态 |
| 3 | `wait_for_any_element:N - wait_for_any_element: ['item_left_back', ...] 超时未找到任何元素` | E | 6 | #594 6（23:10:30,43,45；23:21:54；23:22:42,45） | `room`/invite 导航未知页 |
| 4 | `handle:N - Failed to find greet button` | W | 4 | #594 3（21:00:58,22:08:22,22:49:36）+ #595 1（00:00:27） | 进房 greet 流程瞬态 |
| 5 | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 4 | #594 4（23:09:34,23:12:13,23:16:57,23:23:30） | `chat_backfill` 锁内（锁内统计 §3.3） |
| 6 | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 3 | #594 3（23:07:27,23:07:29,23:09:09） | Appium 超时后 UI 失同步 |
| 7 | `ensure_closed:N - close_drawer did not close room info window, falling back to press_back` | W | 3 | #594 2（23:08:46,23:16:36）+ #595 1（00:00:06） | 房间信息窗收起兜底；事件驱动 |
| 8 | `wait_for_element:N - Element close_button_N:.../iv_close not found within N seconds` | W | 3 | 同 #7 时刻 | 与 #7 同批 |
| 9 | `wait_for_element:N - Element room_info_close:.../iv_close not found within N seconds` | W | 3 | 23:08:42,23:16:32,00:00:02 | 与 #7 同批 |
| 10 | `wait_for_element_clickable:N - Clickable element close_button_N:.../iv_close not found within N seconds` | W | 3 | 23:08:45,23:16:35,00:00:05 | 与 #7 同批 |
| 11 | `wait_for_element_clickable:N - Clickable element room_info_close:.../iv_close not found within N seconds` | W | 3 | 23:08:41,23:16:31,00:00:01 | 与 #7 同批 |
| 12 | `_classify:N - Update topic too frequently, hide edit topic dialog` | W | 2 | #594 1（23:16:28）+ #595 1（23:59:58） | 主题频率限制（同 09:06 模式） |
| 13 | `_flush_row:N - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | W | 2 | #594 1（23:16:36）+ #595 1（00:00:06） | 与 #12 成对 |
| 14 | `try_enter_existing_party:N - 派对关闭了` | W | 2 | #594 1（23:14:05）+ #595 1（23:57:47） | 真阳性（§5B） |
| 15 | `_playlist_enter:N - Failed to query music in playlist` | W | 2 | #594 2（21:01:37,21:02:05） | 21:01 playlist 命令 QQMusic 首页超时 |
| 16 | `execute:N - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` | W | 2 | #594 2（同 #15） | 与 #15 同批 |
| 17 | `invite_user:N - Target party FMN is closed or not found, restoring previous party` | W | 2 | #594 2（23:22:03 FM13510843；23:22:54 FM16319751） | 旧构建 room 命令目标判定不可用（§5B 对照） |
| 18 | `wait_for_any_element:N - wait_for_any_element: ['party_online', 'room_card', 'parties_search', 'party_search_empty', 'no_party_from_hall'] 超时未找到任何元素` | E | 2 | #594 2（23:22:03,23:22:54） | 与 #17 成对 |
| 19 | `wait_for_element:N - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within N seconds` | W | 2 | #594 2（21:01:37,21:02:05） | 与 #15 成对 |

- **增量 n=1 共 36 条（#594 29 条、#595 7 条）**；关键项：21:01:37 `execute retrying (1/1)` W；21:32:12 `ensure_release_date` HTTP 500 W；22:00:05 `_init_driver` E + `update_playback_info_cache` E（Traceback）+ 22:00:07 `_init_driver` E；23:07:26 `_dismiss_card` W；23:07:39/50 `message_list` 相关 W×3；23:08:01 `send_message` E；23:08:15 `switch_and_click` E + `ensure_open` W + wait clickable W；23:08:36/39 W；23:08:46 `_flush_row` W；23:08:58 collapse_seats W×2；23:09:03 `avatar_card` E；23:09:08 `expand_and_find_desks` E（与 14:02:46 成 n=2 归 #21）；23:10:50 confirm_end W；23:11:01 `grab_mic_and_confirm` E + wait grab_mic W；23:14:13 `ensure_synced_on_return` W；23:17:18 occupied 已在 #2；23:19:33 `send_message` E + paused skip W；23:19:26/23:21:27 react 已在 #1；23:23:30 sweep 已在 #5；#595 7 条同 §2.1。
- **增量 marker**：`Application stopped`=1（22:00:08，#594）；`logger 设置完成`=4（#594 2 [22:04:37] + #595 2 [23:56:55]）；`开始主监控循环`=2（22:04:39、23:57:02）；`toggle_paused`=3（23:19:33 True、23:21:13 False、23:23:28 True）；`paused by !stop`=3；`Room verified`=3（22:04:39 startup、23:14:35 room_id_event、23:58:17 room_id_event）；`_init_driver`=2（22:00:05/07）；`Service unavailable`=0；`rejected by song protection`=0；`retrying (`=1（21:01:37 playlist）；`Heat contribution received`=0；`Gift received from user`=0；`dispatch_intake:407`=0；`Playback started`=4（#594 23:10:22 Timer playlist、23:15:22 Joyer playlist；#595 23:59:10 Joyer playlist、00:01:13 Timer playlist）；`chat_backfill`=35（#594 34、#595 1）；`_scan_missed_history`=21（#594 20、#595 1）；`Own message skipped`=9（#594 9）；`正在添加`=0、`Clicked next button`=0；`play_mode_key`=2（#594 1 I 23:10:03 unknown→random；#595 1 I 23:58:48 unknown→random）；`Online users count mismatch`=2（#594 2，D）；`room_name_in_dialog`=6（#594 4、#595 2，D）。
- **增量 gap >300s**：315s?（实际列出如下）`482s`（21:52:03→22:00:05）、`331s`（22:30:02→22:35:33）、`583s`（22:57:43→23:07:26）、`2005s`（23:23:30→23:56:55）；另有文件间 `269s`（22:00:08→22:04:37）。具体含义见 §3.1/§3.8。

### 2.3 周期性 WARNING 判定（重点，含强制单列签名）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #595 是否存在周期性 WARNING | **否【已证实】** | #595 在窗口内 391 条记录（23:56:55–00:02:46）：W19/E1 全集中在 23:56:55–23:58:17 启动房间重建链（9W+1E）、23:59:58–00:00:06 主题频率限制级联（7W）、00:00:27 进房座位/greet 瞬态（2W）、00:02:14 stale soul_webview（1W）；无固定间隔、无整点重复；窗口外 00:02:50–00:04:46 为 Chainer `room` 命令切房（W7/E5，见 §2.5）。 |
| 增量窗口（#594 + #595）是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | 19 个 n≥2 签名全部为进房/座位检查、`chat_backfill` 补漏、UI 导航、Appium 240s 超时后的 UI 级联、主题频率限制、旧构建 room 命令搜索失败、#595 启动重建链；时间戳不规则（间隔从 3s 到 40m+），无整点/固定周期；增量 83 W 中约 22 W（23:07–23:09 超时级联）+ 15 W（23:16–23:23 主题限流/room 命令）+ 19 W（#595 启动/主题/进房）= 56 条归入 3 个单次事件簇，其余为进房/补漏瞬态。 |
| **单列：22:00:08–22:04:37 停机 269s（新增）** | **单次设备/Appium 事件；非周期性；不修（沿用 run48 对设备掉线类判定）** | 22:00:05 `_init_driver` E（Note9 adb `getprop ro.build.version.release` 60s 超时）+ `update_playback_info_cache` TB（`broadcaster.py:60` NoneType）；22:00:07 `_init_driver` E（Appium connection refused）；22:00:08 `Application stopped`。下一段 22:04:37 启动（Appium 进程校正后 lstart 22:08:50 = 旧钟 22:03:55），恢复无 `_init_driver` 错误。 |
| **单列：22:57:43–23:07:26 583s Appium 240s proxy 超时阻塞（新增）** | **单次 Appium/UIA2 超时事件；UI 级联 W/E 26 条；Timer 延迟 7m26s 但各单次；观察不修** | 22:57:43 `inspect_occupant` 检查 seat 9 → 23:07:26 返回 `Could not proxy command to the remote server. Original error: timeout of 240000ms exceeded`；`[D]_inspect_pending`（不计 W/E；非 Traceback 词面），期间日志静默 583s，23:00 三个 timer 延迟至 23:07:26 各触发 1 次；随后 23:07–23:09 出现 UI 元素缺失/收起失败级联（§3.8）。 |
| 聊天窗关闭兜底 W 对 / `sweep` 趋势 | 24h 锁内 W/E=40（#593C 6、#594A 4、#594B 19、#594C 11），TB=0；增量 11（#594C），TB=0 | 24h 聊天窗 W 对 14（同 run50，时间均在 00:25–16:13，增量 0）；增量 `sweep` 4 次（23:09–23:23，另 5 次中 11:30:16 在 24h 非增量）均为 `chat_backfill` 锁内单次扫描到最大次数，无 Traceback。 |
| `_handle_occupied_seat` / `greet` / `close_button` / `play_mode_key` | 增量 occupied 8、greet 4、close_button_1 10（含 23:08/23:16/#595）、drift W 0 | 均事件驱动；`play_mode_key` 增量仅 2 条 I self-heal（23:10:03、23:58:48）；无周期性。 |

### 2.4 停机时间线、暂停与可用性

窗口 `12-17 00:02:47 → 12-18 00:02:47`（86,400s）内：

| # | 起 | 止 | 时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| 1 | 12-17 05:48:58 | 08:02:38 | **8020s** | **既有非计划停机（run48 已记录）**：Note9 Android 10 掉线 → 36 次 `_init_driver` 失败 → 停机；08:02 外部恢复 | `UShareIPlay_2026-12-17_05-48-58.log` 末条 `05:48:58 Application stopped`；`UShareIPlay_2026-12-17_22-00-08.log` 首条 `08:02:38 logger 设置完成`；GAP 8020s；06/07 小时 0 条。 |
| 2 | 12-17 00:49:58 | 00:52:18 | 140s | 计划部署切换（#593→#594，run46-accept；窗口内） | `UShareIPlay_2026-12-17_00-49-58.log` 末条 00:49:58、`UShareIPlay_2026-12-17_05-48-58.log` 首条 00:52:18。 |
| 3 | 12-17 22:00:08 | 22:04:37 | **269s** | **新增非计划停机**：22:00:05 Note9 adb `getprop` 60s 超时 → Appium 异常/连接拒绝 → `Application stopped`；Appium 约 22:03:55（校正时钟 22:08:50）与 SharePlay 22:04:37 外部重启 | `UShareIPlay_2026-12-17_22-00-08.log` 末条 `22:00:08 Application stopped`；`UShareIPlay_2026-12-17_23-23-30.log` 首条 `22:04:37 logger 设置完成`；快照2 Appium 进程 lstart。 |
| — | — | — | **非计划停机 8289s** | — | 8020 + 269 |
| 4 | 12-17 23:19:33 | 23:21:13 | 100s | 控制台 `!stop` 暂停（进程存活，单列不计停机） | `[C]_console_input:173 - !stop` → `toggle_paused: paused: True/False`；暂停期间 23:19:33 有 `input_box` skip W + `send_message` E 各 1 条（见 §3.8）。 |
| 5 | 12-17 23:23:28 | 23:56:55 | **2007s** | 控制台 `!stop` 暂停（进程存活）持续至 #595 部署重启（新进程 23:56:40/55 启动；旧进程退出时刻未验证） | 23-23-30 末条 `23:23:30 Timer manager paused`；`UShareIPlay.log` 首条 `23:56:55 logger 设置完成`；GAP 2005s（按首末行）。 |
| — | — | — | **2107s 暂停合计** | 非停机；进程存活口径 | 另 09:02:40–09:03:24 约 44s 配置化单人满 60 分钟自动重启（进程未停）见 §3.2。 |

- **24h 进程可用性（与 run47–run50 同口径：计划部署不计非计划停机）= (86400−8289)/86400 = 90.4063% → 90.41%**；若计入计划部署 140s = (86400−8289−140)/86400 = **90.2442% → 90.24%**。若把控制台 `!stop` 暂停 2107s 也计为行为不可用 = (86400−8289−140−2107)/86400 = **87.81%**（87.8056%）。
- **增量窗口（20:10:36→00:02:47，13,931s）**：非计划停机 269s（22:00:08–22:04:37）→ 进程可用性 (13931−269)/13931 = **98.07%**（98.0691%）；若计控制台暂停 100+2007=2107s → (13931−269−2107)/13931 = **82.94%**（82.9444%）。16:27–17:09 等 303–330s gap 均为 `send_playing_message` 心跳/旧歌播放间隔，不是停机。
- **24h 可用性对比 run50**：run50 报 90.72%/90.56%（仅 05:48 事故）；本轮窗口西移且新增 22:00 269s 停机 → 90.41%/90.24%。

### 2.5 段外复检窗口（快照1后 → 快照2）

- 复检快照 `00:18:31 CST`（实际约 10m49s 后）见健康报告 §2.2：Appium 200/ready、adb 两台 device、SharePlay 三件套 PIDs 未变、HEAD 未变；主日志 `33906 → 47774 B`（**+13,868 B**），记录 `391 → 532`（**+141 条**：D44/I79/W7/E5/C6/TB0），日志时间 `00:02:50–00:04:46`。
- 段外分析（`/tmp/run51_outside.out`，`WIN_END = 2026-12-18 00:02:47`，读取至 00:04:46）：

```text
=== OUT UShareIPlay.log total=141 D=44 I=79 W=7 E=5 C=6 TB=0 first=12-18 00:02:50 last=12-18 00:04:46 ===
  关键事件：00:02:52 Chainer 消息触发 room 命令 → 00:02:55 command:room
  00:03:00 invite_user: Target party FM16319751 is open（#595 is_target_party_online 成功）
  00:03:03–06 结束自有派对 FM15321640 → 00:03:07–27 导航并进入 FM16319751
  00:03:27 Expected party ID updated: None -> FM16319751；Room ID updated: None -> FM16319751
  00:03:17 confirm_end W（2s 未找到）；00:03:27 grab_mic W + E（guest 无法上麦）
  00:03:32 react_to_page W；00:04:28 sweep W；00:04:33 greet W
  00:04:34/45 命令回执「当前处于他人房间，仅支持点歌功能，群管理功能已禁用」
  00:04:45 [C] _console_input: !stop → paused: True → Timer manager paused
  00:04:45 drain: Command '/recommend off;/gift;/admin 1;/seat 3;糖糖，欢迎回家' cancelled by administrative !stop
  00:04:46 runtime is paused by !stop
=== OUT chat.log total=5 D=0 I=4 W=0 E=0 C=1 TB=0 first=12-18 00:02:51 last=12-18 00:04:33 ===
```

- 段外事件属 #595 启动成功后的第一个 `room` 邀请（成功进入 guest 房间），随后被外部 `!stop` 暂停；此后至快照2（00:18:31）及 00:31:06 复核无新日志。段外 W/E 不计入 24h/增量窗口统计，但作为当前状态上报（health-report §2.3、§3）。

---

## 3. 分项分析

### 3.1 停机、重启与 22:00 事件

- **22:00:08–22:04:37 停机 269s（新增，增量窗口内）【已证实（现象）；原因归因【推断-高置信】，操作者未验证】**：
  - 21:52:03 最后一条正常心跳 `send_playing_message`（Hidden "尘埃落定 - 张敬轩…"）后进入 482s gap。
  - 22:00:05 `[E]_init_driver:445 - 初始化 Appium Remote Driver 失败:`「Error getting device platform version… adb … goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release timed out after 60000ms」。
  - 22:00:05 `[E]update_playback_info_cache:63 - Error updating playback info cache: Traceback …`（`broadcaster.py:60 info['state'] = None` → `TypeError: 'NoneType' object does not support item assignment`；已被 except 捕获设置 error 缓存）。
  - 22:00:05 `_timer_loop` 仍触发 `keyword_22` 并 1/1 执行；22:00:07 `[E]_init_driver:434 - Appium 连接检测失败: [Errno 111] Connection refused`；22:00:08 `[I]stop:95 - Timer manager stopped`、`[I]stop:407 - Application stopped`。
  - 新段 `UShareIPlay_2026-12-17_23-23-30.log` 首条 `22:04:37 logger 设置完成`；快照2 显示 Appium 进程 lstart 校正后 `22:08:50`（校正前旧钟 `22:03:55`），即 Appium 先于 SharePlay 约 42s 被外部拉起；22:04:39 `Room verified at startup: FM15321640`、开始主监控。恢复后 `_init_driver`=0、`Service unavailable`=0。
  - 结论：与 05:47–05:48 事故同类（真机/Appium 链路掉线 → 应用停止），但过程只有 1 次 init 失败（不是 36 次重试风暴）；`Application stopped` 走的是正常 stop 路径，具体是谁/什么触发主循环退出与外部重启未验证。按既有 run48 口径列为运维/设备层事件，不作为代码修复链触发项（但 `broadcaster.py:60` None 保护可作观察项）。
- **05:48:58–08:02:38 停机 8020s（既有，run48 已记录）**：36 次 `_init_driver` E（05:47:56–05:48:57，每 1–3s）→ `05:48:58 Application stopped`；08:02:38 新段；恢复后 `_init_driver`=0；本轮重复验证无复发（05:48 之后至 22:00 前无停机）。
- **00:49:58–00:52:18 计划部署 140s（#593→#594）**：窗口内既有切换，无异常。
- **09:02–09:03 配置化派对自动重启**：约 44s 进程存活；09:03:24 `Room verified at room_id_event: FM15321640`（详见 §3.2）。
- **23:19:33–23:21:13 100s 与 23:23:28–23:56:55 2007s 控制台 `!stop` 暂停**：`[C]_console_input:173 - !stop` 切换 `toggle_paused`；第一段恢复 `resumed`，第二段持续到 #595 部署重启（新进程 23:56:40/55 启动）；暂停期间进程存活，不计入停机；操作者未验证（控制台输入，非聊天）。
- **巡检查时刻状态（快照2，窗口外）**：`UShareIPlay.log` 在 00:04:45 再被 `!stop` 暂停，00:04:46 起无日志；进程与 Appium 健康，不属停机；当前在 guest 房间 `FM16319751`。本轮未解除暂停、未恢复。

### 3.2 #594 Timer 修复复核（run46 修复：`start()` 跳过过期重复定时器积压）

- **部署/code 状态【已证实】**：远端 `git rev-parse HEAD` = `e32ed2c`（#595，包含 #594 及其之前代码）；`origin/main` 同；`src/` 无差异；本地与远端 HEAD 一致。
- **窗口内 Timer 生命周期**：`Loaded 33 timers from database` + `Loaded 33 timers on startup` + `Timer manager started` 共 4 组：00:52:18（#594A 启动）、08:02:38（#594B 启动）、22:04:37（#594C 启动）、23:56:55（#595 启动）；`Timer manager stopped` 仅出现在 05:48:58 与 22:00:08（停机）；`Timer manager paused` 出现在 23:19:33/23:23:28/00:04:45（`!stop`），23:21:13 `resumed`。
- **整点触发（24h 窗口内共 30 条 `Triggering timer`）**：
  - 01:00:00 `theme_1` + `keyword_1`；02:00:01 `keyword_2`；03:00:00 `keyword_3`；04:00:00 `keyword_4`；05:00:00 `keyword_5`（06/07/08 因 05:48–08:02 停机无触发，08:02 重启后无补发积压）。
  - 09:00:00 `keyword_9` + `theme_morning`；10:00:00 `playlist_10`；11:00:01 `keyword_11`；12:00:01 `keyword_12` + `theme_noon` + `notice_12`；13:00:00 `keyword_13` + `theme_afternoon`；14:00:00 `radio_14`；15:00:00 `keyword_15`；16:00:01 `radio_16`；17:00:01 `radio_17`；18:00:02 `keyword_18`；19:00:01 `keyword_19` + `theme_home`；20:00:01 `fav_20`；21:00:02 `keyword_21`；22:00:05 `keyword_22`（均在整点单次触发）。
  - 23:00 组：**`keyword_23_1`、`theme_sleep`、`timer_23` 三条在 23:07:26 才触发**（延迟约 7m26s）：22:57:43 `inspect_occupant` 检查 seat 9 的 Appium 代理命令卡住 240s（`timeout of 240000ms exceeded`），整个事件循环被阻塞到 23:07:26；三条 timer 各触发 1 次，无重复/无 `Triggering timer` 积压簇；随后 23:08:02 执行 `/keyword run 助眠`、`/theme 助眠`；23:08:46 `/timer start` 回「功能已经在运行中」。
  - 00:00:10（12-18）`notice_0` + `keyword_0` 各 1 次（#595 首个小时；`/playlist 官方 纯音乐` 于 00:01:13 `Playback started: mode=playlist, requester=Timer`）。
- **无真实 `/timer stop → 长间隔 → timer`**：24h `command:timer` 出现在 02:03:01、23:08:46、23:17:42×2，均为用户/命令 `/timer` 交互；无 `Timer manager stopped` 由 `/timer stop` 触发；23:19/23:23 是全局 `!stop` 暂停。真机 `/timer stop→start` 仍未验证。
- **结论：#594 修复生产无回退**；整点单次触发、重启不补发积压；新增观察：事件循环被 Appium 240s 代理超时阻塞时，整点 Timer 可延迟 7m26s 才触发（单次、无重复），列 §6/§8 观察。

### 3.3 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **增量窗口**：`chat_backfill` 34 条 = **17 对** acquire/release 平衡（另有 #595 边界 1 次 acquire 于 00:02:45，窗口内未 release，00:02:50 窗口外释放，属边界截断）；`_scan_missed_history`=21（#594 20、#595 1）；锁内 W/E=**11**（#594C：`_toggle` W×1、`scroll_container...` W×1、`sweep` W×3、`message_list` wait W×1、pause skip W×1、`send_message` E×2、`wait_for_element_clickable message_list` W×1、`wait_for_element message_list` W×1），`TB_IN_LOCK=0`（`/tmp/run51_lock.out`）。
- **24h 窗口**：`chat_backfill` 209 条 = **104 对**（#593C 8 对、#594 96 对；#595 边界 1 次 acquire）；`_scan_missed_history`=108（#593C 8、#594 99、#595 1）；锁内 W/E=**40**（#593C 6 + #594A 4 + #594B 19 + #594C 11），`TB_IN_LOCK=0`。
- **结论：补漏锁配对平衡、锁内无 Traceback；无回退证据；脚本化 AC-E2E 仍未做。**

### 3.4 #589 复核（房主礼物/热力去重）

- 24h 窗口：`Gift received from user`=0、`handle_gift_receive`=0、`cumulative_heat`=0、`Heat contribution received`=0、`dispatch_intake:407`=0（run50 中 12-16 23:50:46 的 1 次房主礼物已滚出本 24h 窗口）。
- 增量窗口：上述指标全 0；chat 礼物播报 4 条（`Outlier 送给 dio🤐` 22:49:41、`Outlier 送给 𝓐𝓾𝓻𝓸𝓻𝓪✨` 22:53:47/22:53:59、`Outlier 送给 Emily艾米丽` 22:54:28），非房主直送格式，不触发 handler；24h chat 礼物播报共 13 条（CHAT_GIFT_LINES 列表）。
- **结论：无 #589 回退证据；本轮无新热力/房主礼物样本；脚本化 AC-E2E 仍未做。**

### 3.5 #587 复核（未回退，24h 5 次样本正序）

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---:|
| 12-17 09:27:04 `Entered message (attempt 1): 正在添加 石径…` | 09:27:20 `Clicked next button` | 16s |
| 12-17 10:41:35 `…正在添加 Say You Love Me feat. Tamala…` | 10:41:53 | 18s |
| 12-17 14:33:37 `…正在添加 Lipstick On The Glass Wolf Alice…` | 14:33:54 | 17s |
| 12-17 15:07:54 `…正在添加 Whatever Happens Michael Jackson…` | 15:08:11 | 17s |
| 12-17 16:46:30 `…正在添加 モノクローム (Monochrome) 具島直子…` | 16:46:43 | 13s |

- 24h `Clicked next button`=5、`正在添加`=10（5 条 Entered + 5 条 Own skipped）；增量窗口两指标均为 0（20:10 以后无样本）。
- **结论：#587 未回退；增量无新样本。**

### 3.6 P4 / AC-PROD、`play_mode_key`、D 级项与其他回归

- **P4 / AC-PROD**：24h `rejected by song protection`=0；增量=0；历史仍仅 12-16 11:00:40 1 个整点（早于本窗口）。24h `retrying (`=1：12-17 21:01:37 `execute:264 - Command 'playlist' failed on first attempt (Failed to query music playlist), retrying (1/1)...`（用户/Timer？`[21:01:07] playlist ... @Timer` 来自 Timer；QQMusic 首页 `search_entry` 20s 超时，21:02:05 再失败，最终回复「Failed to play playlist, because Failed to query music playlist」）；非 song protection、非 Timer 级联；仍缺第 2 个整点拒绝样本。
- **`play_mode_key`**：24h 共 8 条（#594 7、#595 1）：`01:00:41 I unknown→random`、`09:00:36 I unknown→random`、`15:00:21 W drift recorded=random, detected=list + I self-heal`、`17:00:17 W drift recorded=list, detected=random + I self-heal`、`23:10:03 I unknown→random`（#594C）；`23:58:48 I unknown→random`（#595）。增量 W drift=0（17:00 在增量起点之前）；无新 drift。
- **D 级项**：`Online users count mismatch` 24h=10（#593C 2、#594 8，全部 D）、增量=2（#594 2，D）；`room_name_in_dialog` 24h=34（#593C 1、#594 31、#595 2，全部 D）、增量=6（#594 4、#595 2，D）；check2 全文件等级统计皆只有 D（Online users count mismatch D×25、room_name_in_dialog D×59，覆盖含窗口外记录）。保持 D 级、无升级。
- **`_init_driver` / `Service unavailable`**：24h `_init_driver`=38（36 在 05:47:56–05:48:57，2 在 22:00:05/07）；增量 2（22:00）；`Service unavailable`=0；`InvalidElementStateException` 24h=0（此前 #593C 旧记录已滚出）；`StaleElementReferenceException` 24h=2（#594：04:00:27 W `_read_first_track` DOM 不存在、12:03:12 E Traceback）；`Failed to seat owner`=0；`_read_playlist_items:87`=0、`confirm_seat:653`=0；`userRoot`=0。
- **#593C 窗口内 W/E（8W）**：00:25–00:32/01:11/02:10/10:43/14:04/14:26 的部分 `chat_backfill` 聊天窗兜底 W 对、greet 失败等（与前日连续，均为事件驱动；#593C 在 00:49:58 结束）。

### 3.7 Traceback 明细（24h=2、增量=1、#595=0）

1. **`12-17 12:03:12 [E]click_element_at:148`**（#594B）：`Error clicking element: Traceback (most recent call last): … File "…/adapters/outbound/appium/ui/gesture_handler.py", line 126, in click_element_at / size = element.size … StaleElementReferenceException`。Timer `notice_12` 公告更新流程；12:03:14 重试点击成功、12:03:15 `成功设置notice`；单次瞬态（run50 已记录；更早 12-16 00:12:31 同签名也在历史）。非增量（12:03 早于 20:10）。
2. **`12-17 22:00:05 [E]update_playback_info_cache:63`**（#594B，**增量 TB=1**）：`Error updating playback info cache: Traceback (most recent call last): File "…/modules/playback/broadcaster.py", line 60, in update_playback_info_cache / info['state'] = None … TypeError: 'NoneType' object does not support item assignment`。与 22:00 Appium/设备断连同刻（`get_playback_info()` 返回 None）；已由 except 分支捕获并设置 error 缓存；与 `_init_driver` 两 E 同属单次 22:00 事件，不是独立/重复模式。
- `TB_IN_LOCK=0`；#595 窗口内 `Traceback`=0（23:57:35 `wait_for_any_element` E 的记录体为 `Message:`/`Stacktrace:`，按口径不计 `Traceback` 词面）。

### 3.8 增量窗口事件时间线（20:10:36 → 00:02:47）

1. **20:58–21:00 进房/座位检查瞬态**：20:58:25 `No occupant for seat 9` W + 20:58:37 `close_button_1` W；21:00:57 `No occupant for seat 9` W + 21:00:58 `Failed to find greet button` W（进房事件，与 run49/50 同类）。
2. **21:01:07–21:02:05 Timer `/playlist` 查询失败重试**：`[21:01:07] playlist ... @Timer` → QQMusic 首页导航 `navigate_to_element: 已回到首页: home_nav，无法继续返回` → `wait_for_element search_entry (qqmusic)` 20s 超时 W → `_playlist_enter` W → `execute Playback failed` W → `retrying (1/1)` W → 21:02:05 同样失败（再 3 W）→ 回复失败；单次命令，非周期。
3. **21:32:12 发行日期查询外部 HTTP 500**：`ensure_release_date` W（HTTP 500），随后 `Release date unknown … accepting song` 正常放行；单次外部依赖错误。
4. **22:00:05–22:04:37 设备/Appium 停机 269s**（§3.1）：3 E（含 TB1），`Application stopped`，22:04:37 重启并 `Room verified at startup FM15321640`。
5. **22:04–22:57 房间活跃期**：22:07:56 occupied W、22:08:22 greet W、22:48:18 occupied W、22:48:27 react W、22:49:36 occupied+greet W、22:56:50 occupied W、22:56:57 react W；对应多用户进出房/座位检查。22:48–22:57 chat 礼物播报 4 条（Outlier）。
6. **22:57:02–23:09:34 Appium 240s proxy 超时与 UI 级联（新增，单次）**：22:57:02 `Focus divergence detected` 触发 `seat_expansion` 重扫 → 22:57:43 `inspect_occupant` 检查 seat 9 → 23:07:26 返回 `timeout of 240000ms exceeded`（`[D]_inspect_pending`，不计 W/E；非 Traceback 词面）+ `_dismiss_card` W；期间 583s 无日志，23:00 三个 timer 延迟到 23:07:26 单次触发。随后 23:07:27–23:09:34 UI 失同步级联（`_toggle` 收起失败 W×2、`message_list` 缺失 W×3、`send_message` E、`chat_room_title` E/W、title edit W×2、room_info_close/close_button 系列 W×6、`_flush_row` title W、collapse_seats 不可点 W×2、`avatar_card` E、`expand_and_find_desks` E+W、`_toggle` W、`sweep` W）。全部集中在 2m08s 内；该事件后 23:09:34 下一 `sweep` 至 23:12 逐渐恢复。
7. **23:10:26–23:14:35 `room` 邀请切房与重建自有派对**：`command:room`（用户邀请去 FM16319751）→ `invite_user` 发现目标 open → 恢复当前派对并 `end_party` 关闭自有 FM15321640（23:10:40）→ 导航失败 E×3（未知页 back-keys 23:10:30/43/45）→ 23:10:50 confirm_end W → 23:11:01 进入 FM16319751（`Expected party ID updated: None -> FM16319751`、`Room ID updated: None -> FM16319751`；grab_mic W+E 无法上麦）→ guest 期间 23:12:26–23:12:34 命令被「当前处于他人房间，仅支持点歌功能，群管理功能已禁用」拒绝 → 23:13:50 `close_more_menu` 后 `react_to_page` W×2/press back 回首页 → 23:14:03 `try_enter_existing_party` 搜索自己的 FM15321640 → 23:14:05 `派对关闭了` W（**真阳性**，派对已在 23:10:40 被自己关闭）→ 23:14:10 创建新派对（`Expected party ID updated: FM16319751 -> None`）→ 23:14:13 `ensure_synced_on_return` W → 23:14:35 `Room ID updated: None -> FM15321640` + `Room verified at room_id_event`。
8. **23:16:28–23:23:30 主题频率限制、room 命令失败与暂停**：23:16:28 `Update topic too frequently` W → close room info 兜底 W×6 + `_flush_row` retry 5min W（与 09:06 同型单次）→ 23:16:57 `sweep` W → 23:17:18 occupied W → 23:19:26 react W → 23:19:33 `!stop` 暂停（skip W + `send_message` E）；23:21:13 恢复；23:21:54–23:22:54 两条 `room` 命令目标 FM13510843 / FM16319751 在 #594 旧 `_check_target_party_online` 下 5s 超时（`wait_for_any_element ['party_online',...]` E×2 + `invite_user Target party ... closed or not found` W×2）并恢复原房；23:22:42/45 back-keys E；23:23:28 `!stop` 暂停、23:23:30 `sweep` W + `runtime is paused by !stop`。**注意**：23:22 的 FM16319751 失败是 #595 修复所引用的「一成一败」场景；随后 00:03:00（窗口外，在 #595 运行时）同一房间被 #595 成功判定 open（`Target party FM16319751 is open`），支持 #595 部署生效；FM16319751 在 23:22 是否确实关闭无法单独证实（无截图/服务端证据）。
9. **23:23:28–23:56:55 暂停 + #595 部署重启**：2005s 日志空窗；新进程启动于 23:56:40/41（`bash ./run.sh`、`uv`、`venv`），日志 23:56:55 起。
10. **23:56:55–23:58:17 #595 启动房间重建链**（见 §5 A~D）：mismatch W×2（verify + leave）→ end party/start monitor (23:57:02) → back/react W → 23:57:13 首次 search entry → 23:57:23 `search_box` 10s 超时 W → 23:57:24 `未找到搜索框` W → 23:57:35 `create_party_flow` 入口超时 E/W（`create_party_entry/create_room_entry`）→ react W×2 → 23:57:43 second `enter_party_hall_from_home` → search FM15321640 → 23:57:46 `_switch_to_party_search_tab`（#595 新逻辑成功）→ 23:57:47 `room_card` found + `派对关闭了` W → 23:57:48–51 create party → 23:57:55 派对创建成功 → 23:58:17 `Room ID updated: None -> FM15321640` + `Room verified at room_id_event: FM15321640`。
11. **23:59:58–00:00:27 主题频率限制 + 进房瞬态（#595）**：23:59:58 `Update topic too frequently` W → close room info 系列 W×6 + `_flush_row` retry 5min W（00:00:06）→ 00:00:27 `No occupant for seat 9` W + `Failed to find greet button` W（进房事件）；00:02:14 `Stale element reference for soul_webview` W。全程 `TB=0`。

---

## 4. issue 巡检结果（只读）

- 复核时间：**2026-12-18 00:26:06 CST**（本地 `date`）。
- `gh auth status` → 活跃账号 `forchain`（`origin = https://github.com/forchain/UShareIPlay`）；快照后未切换账号。
- 执行命令（原文）与结果：

```text
gh issue list --assignee forchain --state open --json number,title,labels,updatedAt
→ []

gh issue list --label ready-for-agent --state open --json number,title,assignees,labels
→ []
```

- **结论：本轮没有 open + `ready-for-agent` + assignee=`forchain` 的 issue；仓库当前没有任何 open issue。** 本轮开发计划无 issue 可纳入；未创建、未关闭、未修改任何 issue。

---

## 5. 第 5 节 A~D 逐条结论（#595 部署后的启动房间错配链）

> 时间线（日志时钟）：`23:56:55` 新 #595 进程启动 → `verify_current_room:1084` 检测 `current=FM16319751, expected=FM15321640` → `leave_and_recreate_party` → `23:56:58–23:57:02` end_party + 开始主监控 → 首次导航 `23:57:13–23:57:40`（search_box 10s 超时 / 未找到搜索框 / 未找到派对入口 / react×2）→ 第二次 `23:57:43–23:57:47`（搜索 FM15321640、`_switch_to_party_search_tab` 成功、找到 `room_card`、`派对关闭了`）→ `23:57:48–23:57:58` 创建新派对并设默认 notice/seat owner → `23:58:17` `Room ID updated: None -> FM15321640` + `Room verified at room_id_event: FM15321640`。

### A. 一次性部署瞬态 vs 可复现功能缺陷？历史对照与重启相关性

**结论：一次性启动恢复瞬态（非周期性、非可复现功能缺陷）；与「启动/暂停恢复时当前房间已变」强相关，而非稳态运行缺陷。**

- **24h 窗口统计**：`Room ID mismatch` 仅 **1 次**（`23:56:55`，source=startup）；`leave_and_recreate_party` 仅 **1 次**（同刻）。`未找到搜索框` 1 次（23:57:24）、`未找到派对入口` 1 次（23:57:35），且二者在 12-13～12-18 全部日志中**仅出现于本次**。
- **历史对照（更早日志）**：在 12-13～12-18 日志中此前仅 2 次 `Room ID mismatch`（`UShareIPlay_2026-12-15_03-56-39.log` 的 `12-15 00:03:06 [W]verify_current_room:1084 - ... at room_id_event: current=FM13515566, expected=FM18633292` 与 `12-15 00:03:24` 同型再次触发）。其链路：
  - 12-15 `00:03:06` mismatch → `leave_and_recreate` → end_party_ui 失败/关闭抽屉 → `00:03:24` 第二次 mismatch → leave → `end_party_ui` exit → press back ×2 → `00:03:39 enter_party_hall_from_home` → `00:03:41` search entry（**搜索框正常找到**）→ 搜索 FM18633292 → `00:03:43` 找到 `room_card` → `00:03:44 派对关闭了` → `00:03:44 create_party_flow` → `00:03:47` 创建成功 → `00:04:11 Room verified at room_id_event: FM18633292`。**没有** `未找到搜索框`/`未找到派对入口`。
  - 更早 10–11 月日志中 `leave_and_recreate_party` 也多次出现（旧行号 495/510/513/1149），说明该「退出意外房间并重建」自愈链是长期存在的设计路径，并非 #595 引入或独有。
- **是否与服务重启/暂停强相关**：两次历史 mismatch 均发生在 `!stop` 暂停后恢复时（12-14 23:58:59 暂停 → 12-15 00:02:56 `!stop` 恢复 → 00:03:05 driver reinit → 00:03:06 mismatch）；本次发生在暂停 33 分钟后新进程启动时（23:23:28 暂停 → 23:56:55 启动 → mismatch）。4 次启动中 3 次在 FM15321640 正常 `Room verified at startup`（00:52:19、08:02:39、22:04:39），仅本次因暂停期间房间变为 FM16319751 而走重建。故：**每次重启都会在「当时不在预期房间」时走该链，但不是每次重启都走**；属启动/恢复时状态核对逻辑，非稳态轮询。
- **`未找到搜索框` / `未找到派对入口` 的定位**：仅在本次首次导航尝试出现（23:57:13 搜索入口→搜索框 10s 超时；之后 `create_party_flow` 入口超时；press back 两次后 23:57:43 重新进入成功）。历史同型事件无此二告警；24h 其余时段无此二告警。**一次性启动恢复期 UI 导航瞬态**，无复现证据；不构成功能缺陷。

### B. `派对关闭了`（23:57:47）是真阳性还是假阳性？#595 判定分支核对

**结论：真阳性（高置信；无服务端/截图直接证据，属日志推断）；#595 未漏掉关键分支。**

- **代码判定分支核对**（`src/ushareiplay/adapters/outbound/appium/soul/party_driver.py`）：
  - `try_enter_existing_party`（行 298–352）：搜索 FM15321640 后执行 `self._switch_to_party_search_tab()`（行 336）；`room_card = wait_for_element('room_card')`（行 338）→ 找到后 `party_online = try_find_element('party_online')`（行 344，selector `cn.soulapp.android:id/tvOnline`）→ **仅当 `party_online` 存在**才 `room_card.click()` 返回 True；否则行 350 `logger.warning("派对关闭了")` 并返回 False。即「找到 room_card 之后」仍有一个条件：`party_online` 元素必须存在；缺失即判关闭。
  - `_check_target_party_online`（行 197–231）同样返回 `(room_card, party_online)`；`is_target_party_online` = `bool(room_card and party_online)`；若默认标签下 `wait_for_any_element` 无结果则 `_switch_to_party_search_tab` 后再找；找不到标签抛 `PartySearchTabNotFound`。#595 只新增了「切到派对标签」；`room_card + 无 party_online = 已关闭` 的分支保持不变。
- **FM15321640 当时在不在（推断依据）**：
  1. 23:56:55 启动时 `verify_current_room` 读到 `current=FM16319751`（`room_id` 元素 `tvRoomId` 文本），说明机器人当时已在他人房间 `FM16319751`，**不在自己的 `FM15321640`**；它在 23:57:00 结束了当前房间后尝试进入自有 `FM15321640`。
  2. 已知已关闭派对的页面形态：`tests/test_party_manager_invite_room.py:219-253`（`test_invite_user_target_party_closed_card_with_no_party_online_restores_room`）明确「搜索 FM13515566 时页面显示 `room_card`（提示“派对已结束~”），但 `party_online` 不存在」——与日志「`Found element: room_card` 后无 `party_online` → 派对关闭了」一致。
  3. 同分支真阳性对照：`23:14:05`（#594 旧代码）搜索 FM15321640 同样 `Found element: room_card` → `派对关闭了`；当时 FM15321640 已被 bot 在 `23:10:40` 主动 `end_party` 关闭（`end_party_ui` 成功），确定是关闭的。
  4. 重建后同一 ID 恢复在线：23:57:51 创建新派对，23:58:17 `room_id` 报告 `FM15321640` 并 `Room verified at room_id_event`；00:03:00（窗口外）`is_target_party_online` 对 FM16319751 返回 `Target party FM16319751 is open`，证明 #595 运行时 `party_online` 检测对开放派对有效（该次未记录 `_switch_to_party_search_tab` 行，说明默认视图已找到开放派对元素）。
  5. 因此 23:57:47 的 `room_card` 应为已结束派对卡片（无 `party_online`），`派对关闭了` 为**真阳性**；#595 的「切派对标签」在该次已成功执行（`_switch_to_party_search_tab:194` 日志），不是「漏掉找到卡片但判定离线分支」的假阳性。无证据表明 #595 在此事件上存在漏改分支；后续若在开放派对搜索中反复出现「找到 room_card 但无 party_online」才需复查 selector/布局变化（本轮无样本）。

### C. 退化窗口（23:56:55→23:58:17，约 82s）的性质与可用性影响

**结论：属「房间能力降级 / 启动重建窗口」，不是服务不可用（进程/设备层始终可用）；期间无命令处理，验证后恢复处理。**

- 82s（`23:56:55` mismatch 到 `23:58:17` Room verified）：进程存活、Appium/UI 自动化持续执行结束旧房、回大厅、搜索、创建新派对、设默认 notice、seat owner 等步骤；`开始主监控循环` 已于 23:57:02 输出；无崩溃、无重启。
- 经复核日志，**23:56:55–23:58:17 期间没有 command 处理记录**（第一个命令在 `23:58:18` `keyword 旋律 @Joyer`，随后 `23:58:20` `playlist @Joyer` 在 `23:58:17` 验证后 3s 开始；任务书所称「期间仍能处理 Joyer 的 command:playlist」实际落点在验证之后 3s，可视为恢复窗口末尾/之后）。即期间用户命令会排队/不被处理，但进程与自动化在线。
- 对可用性口径：不计入进程停机（无 `Application stopped`/重启）；属于 #595 启动（23:56:40/55）后的启动恢复期，且该启动本身发生在 23:23:28–23:56:55 的暂停/部署空窗内。若单列「房间可用性」，扣除 82s 房间降级；若按进程可用性口径，不扣减。历史同类（12-15 00:03:06→00:04:11 65s、00:03:24→00:04:11 47s）也是同一性质。

### D. 房间 ID 不匹配是否合理？自愈路径统计（24h 窗口）

**结论：合理，属设计内行为；`room_id_event` 自愈路径不是每次重启都走（4 次启动中 1 次），而是每次「派对新建/重建」后的标准验证路径（24h 共 3 次 `Room verified at room_id_event`，均紧随建房/重建）。**

- 设计：启动 `_detect_initial_room_state()` 读取 `room_id` 元素文本交给 `verify_current_room(source="startup")`；`expected_id` 为 `expected_party_id` 或 default_party_id `FM15321640`。`current=FM16319751 != expected` 且不匹配 default → 走 `leave_and_recreate_party()`：结束当前房间 → 回首页/大厅 → `try_enter_existing_party(FM15321640)` → 若已关闭则 `create_party_flow` 新建 → `_after_party_created`（`promote_to_host_room`）+ `room_id_event` 读到 `FM15321640` → `verify_current_room(source="room_id_event")` 记录 `Room verified at room_id_event`。这是合理的「不在自己房时重建」逻辑；历史 10–11 月已有同类代码路径。
- **24h 窗口内统计（按日志）**：
  - `verify_current_room` 日志行共 **7**：`Room verified at startup` **3**（00:52:19、08:02:39、22:04:39，FM15321640）；`Room verified at room_id_event` **3**（09:03:24 配置化自动重启后、23:14:35 切房后重建、23:58:17 本次错配重建）；`Room ID mismatch detected at startup` **1**（23:56:55，FM16319751→FM15321640）。
  - `leave_and_recreate_party` = **1**（23:56:55）。
  - `Room ID updated` 共 **7**：→ FM15321640 共 6 次（00:52:19、08:02:39、09:03:24、22:04:39、23:14:35、23:58:17）；→ FM16319751 1 次（23:11:01）。分段：startup 验证 3 次（00:52:19/08:02:39/22:04:39）、room_id_event 验证 3 次、room 命令切房 1 次。
  - `Expected party ID updated` 共 **2**：23:11:01 `None -> FM16319751`（room 命令切到客方房）、23:14:10 `FM16319751 -> None`（重建自有房）；窗口外 00:03:27 再次 `None -> FM16319751`（另一次 room 命令，随后被暂停）。
  - **4 次启动中 3 次直接 `Room verified at startup`，仅 1 次（23:56:55）走 mismatch→重建→`room_id_event` 自愈**；历史上 12-15 两次 mismatch（room_id_event 来源）同样走重建→`room_id_event` 验证。因此该自愈路径是**偶发（当当前房间不是预期房间时）+ 每次建房后标准确认**，不是每次重启必走；在 24h 窗口内 `Room verified at room_id_event` 恰为每次建房/自动重启后出现（09:03、23:14、23:58）。

---

## 6. 遗留观察项对照与问题分级

### 6.1 遗留观察项对照（run50 → run51）

| 编号/项 | run50 状态 | run51 状态与证据 | 判定 |
|---|---|---|---|
| 停机 8020s（05:48:58–08:02:38） | 24h 窗口内；08:02 外部恢复 | **仍在 24h 窗口内**（窗口起点 00:02:47）；08:02 后无复发；`_init_driver`=0 至 22:00 | 仍存在（既有已恢复）；无复发 |
| **新增：22:00:08–22:04:37 停机 269s** | — | **新增**：Note9 adb `getprop` 60s 超时 → `_init_driver` E×2 + `broadcaster.py:60` NoneType Traceback → Appium connection refused → `Application stopped` → 外部重启 Appium（22:03:55 旧钟）/SharePlay（22:04:37）；恢复后无错 | 新增（单次设备/Appium 事件；P1/运维观察，不修代码） |
| 控制台 `!stop` 暂停 | 24h 2 段 389s（12-16），增量 0 | 24h 2 段：23:19:33–23:21:13 100s、23:23:28–23:56:55 2007s（进程存活）；**窗口外 00:04:45 又暂停，快照2 仍 paused** | 仍存在（观察；当前暂停状态需协调者确认） |
| N2 无守护（systemd/crontab） | 仍存在（未复查） | **仍未复查**；22:00 停机自动恢复依赖外部重启（与 N2 风险一致） | 仍存在（未验证） |
| #594 Timer 重启跳过过期积压 | 09–20 整点单次；stop→start 未验证 | 01–22 整点单次；23:00 三 timer 延迟 7m26s（Appium 240s 超时代理阻塞）但各 1 次；`Loaded 33 timers` 4 次无积压；00:00:10 单次；真实 `/timer stop→start` 仍未触发 | 已消除（持续验证）；新增「阻塞延迟」观察 |
| #592 脚本化生产 E2E | 仍未做 | **仍未做**；24h 补漏 104 对 + 边界 1、锁内 W/E=40、TB=0；增量 17 对 + 边界 1、锁内 W/E=11、TB=0 | 仍存在（未验证） |
| #589 真机复测（AC-E2E） | 仍未做；24h 1 房主礼物 | **仍未做**；24h/增量均无 `Gift received from user`/`Heat contribution` 样本（旧样本滚出）；chat 礼物 13/4 条非房主直送 | 仍存在（未验证）；本轮无新样本 |
| P4 / AC-PROD（≥2 整点） | 仍只 1 整点（12-16 11:00:40） | 24h 拒绝=0、增量=0；09:00–20:00 整点 `Playback started` 均 requester=Timer；仍只 1 个历史整点 | 仍存在（≥2 整点未完成） |
| 聊天窗关闭兜底 W 对趋势 | 24h 14 对；增量 6 对 | 24h 14 对（同 run50，00:25–16:13）；增量 0；权限内 TB=0 | 仍存在（事件驱动观察；增量无新增） |
| `play_mode_key` drift | 24h W drift 4 条（历史）；增量 1（17:00） | 24h W drift 2 条（15:00:21、17:00:17，均 24h 内但非增量）；增量 0 W drift、仅 2 条 I self-heal（23:10:03、23:58:48） | 仍存在（观察） |
| `Online users count mismatch` / `room_name_in_dialog` | 全 D 级；增量 5/6 | 24h 10/34（全 D）；增量 2/6（全 D） | 保持 D 级 |
| `_read_first_track` W / 未找到用户 W×2 | 单次（04:00:27 / 02:02:38/40） | 仍在 24h 窗口内（02:02/04:00），10:04 后 0 条 | 未复现 |
| 09:06 主题频率限制 W×7 | 单次事件 | 仍 24h 内；**新增同类 23:16:28–36（8 个 W，含 close 级联）与 23:59:58–00:00:06（7 个 W）**；均事件驱动（主题短时多次更新）、后续 23:23:08 成功更新 | 仍存在（事件驱动观察；非周期） |
| Chainer/Outlier 进房座位瞬态 | 多次单次事件 | 24h occupied×13、greet×9（含 20:58/21:00/22:07/22:48/22:49/22:56/23:17/00:00）；单次自愈 | 仍存在（观察） |
| 21:01 playlist 失败重试（新增） | — | Timer `/playlist`（21:01:07）QQMusic 首页 `search_entry` 20s 超时，`retrying (1/1)` 后仍失败并回复失败；单次 Timer 命令失败 | 新增（观察；非周期；非 P4） |
| 22:57–23:09 Appium 240s 超时级联（新增） | — | `inspect_occupant` 阻塞 583s；`timeout of 240000ms exceeded`；23:07–23:09 UI 失同步 W/E 26 条；Timer 23:00 延迟 7m26s 单次触发 | 新增（单次设备/Appium 超时事件；观察） |
| 23:10–23:14 room 命令切房/重建（新增） | — | `room FM16319751` 成功进入 guest，23:12 命令被 guest 限制拒绝；23:14 退出并重建自有 FM15321640（23:14:05 `派对关闭了` 真阳性）；进程/布局如常 | 新增（功能行为，正常） |
| 23:22 两条 room 命令失败 vs #595 | — | #594 旧代码对 FM13510843/FM16319751 报 closed/not found（5s 超时）；00:03:00 #595 对 FM16319751 判 open（窗口外） | 已有修复（#595 部署）；本轮无新 issue |
| #595 启动错配链（23:56:55–23:58:17） | — | **新增**：一次性启动恢复（mismatch→重建→`room_id_event` 自愈）；B 真阳性；见 §5 | 新增（观察；非修复链） |
| 当前（快照2）外部 `!stop` 暂停 + guest 房间 | — | 00:04:45 日志 `!stop`，进程存活；00:03:27 进入 FM16319751；`Application stopped=0`；日志停更至 00:31:06 | 新增（运维状态；需协调者确认是否恢复） |
| 遗留物 `logs/160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat | 均在 | 实测仍在（131 B / 131 B / 56747 B / 27,433,023 B）；未动 | 仍存在（未动） |
| 24h 可用性口径 | 90.72%/90.56% | **90.41%/90.24%**（新增 269s 停机）；含控制台暂停为 87.81% | 更新（窗口变化+新增停机） |
| 段外复检窗口 | 主日志 +2（I2）；chat +1（I1） | **主日志 +141（D44/I79/W7/E5/C6，TB0）00:02:50–00:04:46；chat +5（I4/C1）**；随后 paused 停更 | 更新（含 #595 首次 room 命令/暂停） |

### 6.2 问题分级

**P0**：无。

**P1**：①既有 05:48:58–08:02:38 停机 8020s（run48 已上报，08:02 外部恢复）；②**新增 22:00:08–22:04:37 停机 269s**（Note9 adb 超时/Appium 不可用，外部重启恢复）；③当前（快照2）运行期被外部 `!stop` 暂停且在 `FM16319751` guest 房间（非故障，但服务当前不接单，需协调者确认）。

**P2**：无新增代码级 P2；`Service unavailable`=0；当前段 `_init_driver`=0（22:00 后新进程正常）；Appium/ADB 快照健康。

**P3（观察 / 待验证）**：
- `22:00:05 update_playback_info_cache` Traceback（`broadcaster.py:60` `info['state']` 在 `get_playback_info()` 返回 None 时 TypeError；已捕获并设 error 缓存）——单次、随 Appium 断连发生，列为潜在健壮性观察项（本轮不修）。
- 22:57:43–23:07:26 Appium 代理 240s 超时阻塞导致 Timer 23:00 延迟 7m26s（各单次、无重复）与 23:07–23:09 UI 级联（单次）。
- 23:16–23:36 / 23:59–00:00 主题频率限制 W 级联（同 09:06；用户/命令短时多次更新；事件驱动）。
- 21:01:07 Timer `/playlist` QQMusic 首页 `search_entry` 20s 超时两次失败（单次命令失败）。
- 23:10–23:14 `room` 切房到 guest FM16319751 后返回重建；23:22 两条 room 命令目标不可用（旧构建；#595 后 00:03:00 成功判 open）。
- 23:56:55–23:58:17 #595 启动房间错配重建链（§5 A~D：一次性瞬态、B 真阳性、82s 能力降级、设计内自愈）。
- 24h 其它既有事件驱动 W（聊天窗兜底 14 对、进房 occupied/greet、`play_mode_key` drift、D 级计数等）。
- 遗留：P4/AC-PROD 第 2 整点、真机 `/timer stop→start`、#589/#592 脚本化 AC-E2E、N2/O16/O17/O15、旧文件未动、`!stop` 观察。

### 6.3 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| 23:56:55–23:58:17 启动房间错配重建链（含 `未找到搜索框`/`未找到派对入口`/`派对关闭了`） | **不修（一次性瞬态；真阳性）** | 24h 仅 1 次 mismatch；历史 2 次同型无该导航告警；`派对关闭了` 与已知已关闭形态一致且 23:14 真阳性对照；82s 后自愈；无复现/漏改证据（§5A/B/C）。 |
| 22:00 停机 + `update_playback_info_cache` TypeError | **不修（单次设备事件；观察）** | 与 Note9 adb 60s 超时/Appium 不可用同刻；Traceback 已捕获；24h TB 无增长（2 条：既有 12:03 + 本单次）；不满足周期/增长/可复现缺陷门槛。 |
| 22:57–23:09 Appium 240s 超时级联 + Timer 延迟 | **不修（单次设备/Appium 阻塞事件；观察）** | `inspect_occupant` 同步 UI 操作卡住 240s；#594 无重复触发/无积压；非周期性；记录为观察项（若后续频发再评估异步化/超时收敛）。 |
| 23:16 / 23:59 主题频率限制 W 级联 | **不修（观察）** | 同 09:06 既有模式；事件驱动；重试/后续更新成功。 |
| 21:01 playlist 首试+重试失败 | **不修（观察）** | 单次 Timer playlist 命令因 QQMusic 首页状态超时；非 P4；不影响后续定时播放。 |
| 23:10–23:14 切房/重建、23:22 两条 room 命令失败 | **不修（观察）** | 用户 room 命令触发的正常切房/guest 限制/重建；#595 部署后 00:03:00 对 FM16319751 判 open 成功。 |
| 既有 05:48 停机 8020s / `_init_driver`×36 | **不修（事故已恢复；P1 运维观察）** | run48 已单列；08:02 后无复发。 |
| 聊天窗 W 对 / sweep / 进房瞬态 / `play_mode_key` / D 级计数 | **不修（沿用 run43–run50 分类）** | 事件驱动、自愈/单次，无周期。 |
| P4/AC-PROD 第 2 整点、真机 stop→start、#592/#589 脚本化 E2E | **不修（验证项）** | 需真实窗口；本轮不向生产投递命令。 |
| N2/O16/O17/O15、日志遗留物 | **不动（观察）** | 沿用 run35–run50 边界；不清理、不查看内容。 |
| 当前外部 `!stop` 暂停/guest 房间 | **不擅自恢复（上报）** | 非进程停机；属外部流程控制台注入；按规范不向 `w1:pB` 注入、不重启健康服务；需协调者决定是否恢复。 |

---

## 7. 修复链判定

### 7.1 判定：**不进入修复链**

逐条核对触发条件（任一满足即进入）：

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| 24h 窗口内出现周期性重复的 WARNING/ERROR | **否** | 24h 25 个 n≥2 签名中 W 类全部事件驱动、无固定间隔/整点重复；唯一大批量 E（`_init_driver`×36）为既有 05:48 设备掉线单次事故窗口；增量 83 W/18 E 全集中在 22:00 停机、22:57–23:09 超时级联、23:10–23:14 切房/重建、23:16–23:23 主题限流/room 命令、23:56–23:58 #595 启动链（§2.3、§3.8）。 |
| Traceback 增长 | **否（增量 TB=1、24h TB=2，均单次瞬态；#595 TB=0）** | 24h：12:03:12 `click_element_at`（既有单次）+ 22:00:05 `update_playback_info_cache`（单次，随 Appium 断连）；增量仅后者；无连续/聚类/周期出现；`TB_IN_LOCK=0`（§3.7）。 |
| 发现可复现的功能缺陷 | **否** | §5B 为真阳性（非 #595 漏改分支）；§5A 为一次性启动恢复瞬态；21:01 playlist 为单次外部 UI 状态失败；23:16/23:59 主题限流与 09:06 同型事件驱动；22:00/22:57 为单次设备/Appium 事件；#587/#592/#589 无回退证据；无稳定复现缺陷证据。 |
| 需要修的 open issue | **否** | 两个 `gh issue list` 查询均为空（§4）。 |
| 服务进程健康但行为异常（如房间错配无法自愈、反复重建失败） | **否（就代码行为而言）** | 房间错配 82s 自愈（`Room verified at room_id_event: FM15321640`）；无反复重建失败；两次快照 Appium 200/ready、adb 双设备、进程 PID 未变；当前日志停更为外部 `!stop` **暂停**（`Application stopped=0`、进程存活），非业务代码异常；已作为 P1 运维状态上报协调者，不属修复链。 |

**结论：本轮不进入修复链。** 不创建 `run50`/`run51-fix` 修复节点（无「根因文件:行 / 最小修复方向 / 复现验证 / 测试」可交付，因为无成立触发条件）；协调者可在同一 Run 中按情形 B 安排只读复核、归档与收尾，并确认是否解除当前外部 `!stop` 暂停。

### 7.2 不进入修复链的边界说明

- **启动错配链**：mismatch 1 次、`未找到搜索框`/`未找到派对入口` 各 1 次、`派对关闭了` 1 次且为真阳性；重建成功 82s 自愈；历史 12-15 两次同型自愈无这些导航告警。观察即可，不修。
- **22:00 设备/Appium 事件**：观察到的根因在设备 adb/Appium 链路（Note9 `getprop` 60s 超时 → Appium 不可用），应用侧 `broadcaster.py:60` 在 None 输入下抛 TypeError 但已被 except 捕获并写入错误缓存；无 P0/P2 代码回归，按 run48 既有「设备掉线不修」口径处理；若后续 `update_playback_info_cache` Traceback 重复或影响播放，再单独评估。
- **22:57 Appium 240s 超时阻塞**：单次 `inspect_occupant` 等待；#594 Timer 只延迟不重复/不积压；列观察项。
- **23:16/23:59 主题限流与聊天窗/进房瞬态**：run43–run50 已归类事件驱动、自愈；不扩大修复范围。
- **当前 `!stop` 暂停**：日志直接显示 `[C]_console_input:173 - !stop`（外部控制台注入，非本轮操作）；非代码缺陷、非进程停机；维持「不重启健康服务、不触碰 w1:pB」原则并上报。

---

## 8. 下一轮关注点

1. **首要（本轮新增状态）**：确认当前外部 `!stop` 暂停（日志 00:04:45 起）与 guest 房间 `FM16319751` 状态；若协调者/运维决定恢复，需明确何时解除暂停并让机器人回到自有 `FM15321640`（或验证 guest 模式下是否需切回）。同时核实 22:00 与 23:23–23:56 两段外部操作（谁重启 Appium/SharePlay、谁在暂停期间把房间切到 FM16319751）。
2. **设备/Appium 稳定性**：关注 Note9 adb `getprop` 超时、Appium connection refused、240s UIA2 proxy 超时（22:00、22:57）是否再发；N2 无守护风险仍在（未有自动拉起）；`broadcaster.py:60` NoneType Traceback 是否重复。
3. **#595 生产观察**：跟踪 `_switch_to_party_search_tab` 是否在真实 `room`/invite 流程稳定工作；关注「找到 `room_card` 但无 `party_online`」是否在目标派对实际开放时再现（若是，则复查 selector/布局）；当前 00:03:00 已有一次 `Target party FM16319751 is open` 成功样本（窗口外）。
4. **Timer**：观察后续整点是否保持单次；特别关注事件循环被长 UI 超时阻塞时 23:00 型延迟是否再发（本轮延迟 7m26s 无重复）；继续等待真实 `/timer stop` → 长间隔 → `timer` 路径。
5. **22:00/22:57 级联后续**：`inspecting seat` 超时后的 UI 状态恢复、`sweep`/`chat_backfill` 锁内 W 是否收敛；23:16/23:59 主题限流事件是否再聚簇。
6. **回归与待验证**：P4/AC-PROD 第 2 整点样本；#589/#592 脚本化真机 AC-E2E；#587 后续样本；`play_mode_key` drift 保持 D/W 观察；`Online users count mismatch` 与 `room_name_in_dialog` 保持 D。
7. **遗留观察**：N2/O16/O17/O15、`logs/160` 等不清理、旧 chat 排除口径；`!stop` 暂停继续观察，不主动干预（除非协调者指示）。

---

## 9. 本轮量化总结（一句话）

- **远端**：两次快照（远端 00:02:47 旧钟 / 00:18:31 校正钟，实际间隔约 10m49s）基础设施健康（`e32ed2c` / #595，Appium 200/ready，adb 两台 device，SharePlay PID `2904351/2904371/2904374` 未变；主日志 33906→47774 B，+13868 B，`+141` 条 D44/I79/W7/E5/C6/TB0）；**未做恢复**；快照2 时运行期处于外部控制台 `!stop` 暂停（00:04:45 起，`Application stopped=0`）且处于 guest 房间 `FM16319751`；远端时钟在两次快照之间校正 +4m55s（同 PID lstart 相应变化，非重启）。
- **24h 窗口**（12-17 00:02:47→12-18 00:02:47）：n=8104（D=3447 / I=4336 / W=145 / E=59 / C=117 / TB=2）；**增量窗口**（20:10:36→00:02:47）：n=1936（D=719 / I=1086 / W=83 / E=18 / C=30 / TB=1）；**无周期性 WARNING**；唯一大批量 E 为既有 05:47–05:48 `_init_driver`×36；新增是 22:00 设备/Appium 269s 停机（含 `broadcaster.py:60` 单次 Traceback）与 22:57–23:09 240s 超时级联/23:10–23:14 切房/23:16–23:23 主题限流/23:56–23:58 启动重建链等单次事件。
- **停机/可用性**：24h 非计划 8020s + 269s = 8289s，进程可用性 **90.41%**（含计划部署 140s **90.24%**；若含控制台暂停 2107s 为 87.81%）；增量 98.07%（含暂停 82.94%）。
- **Timer #594**：01–22 整点单次；23:00 三 timer 因 Appium 240s 超时阻塞延迟至 23:07:26（各单次，无积压）；`Loaded 33 timers` 4 次无启动积压；真机 stop→start 未验证。
- **§5 结论**：A 一次性启动恢复瞬态（非可复现缺陷）；B `派对关闭了` 真阳性（FM15321640 当时已关闭，非 #595 漏改分支）；C 82s 为房间能力降级/启动重建窗口（非不可用；验证前无命令处理，23:58:18/20 起处理）；D 启动错配重建合理，24h 4 次启动仅 1 次走该链，`Room verified at room_id_event` 3 次均为建房/重建后标准确认（09:03、23:14、23:58）。
- **回归**：#592 增量 17 对 + 边界 1、锁内 W/E=11、TB=0；24h 104 对 + 边界 1、锁内 W/E=40、TB=0；#589 无新样本/无回退；#587 5 次样本正序（13–18s）、增量 0；P4/AC-PROD 拒绝=0、仍缺第 2 整点。
- **issue**：两个查询均为 `[]`，无 open issue。
- **修复链判定**：**不进入修复链**（§7.1）。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run51-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run51-patrol-report.md`

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；完整清单见健康报告 §4）

```text
逐条均经 herdr --machine ushare-play-103 pane run w1:p9 / w1:pA 执行（读取用 pane read --source recent-unwrapped）：
  pane run w1:p9 \"{ echo TS/HEAD/...; } > /tmp/run51_snap1.out 2>&1 && echo DONE51_SNAP1\"
  pane run w1:p9 \"curl -s -w '\\nHTTP %{http_code}\\n' 'http://127.0.0.1:4723/status' > /tmp/run51_appium.out 2>&1 && echo DONE51_APPIUM\"
  pane run w1:p9 \"bash /tmp/run43_snap.sh > /tmp/run51_snap2.out 2>&1 && echo DONE51_SNAP2\"
  pane run w1:pA \"cat /tmp/run51_snap1.out\" / \"head -45 /tmp/run51_snap1.out\" / \"cat /tmp/run51_appium.out\" / \"cat /tmp/run51_snap2.out\"
  pane run w1:pA \"ls -la --time-style=full-iso /home/tony/github.com/forchain/logs/ | grep -E '2026-12-17|2026-12-18|chat.log' | tail -20\"
  pane run w1:pA \"for f in UShareIPlay_2026-12-17_22-00-08.log UShareIPlay_2026-12-17_23-23-30.log UShareIPlay.log; do head -3; tail -3; wc -l; done\"
  pane run w1:pA \"ls -l /tmp/run4* /tmp/run5* 2>/dev/null | tail -40\"
  pane run w1:pA \"cat /tmp/run50_mk.sh\" / \"grep -nE ... /tmp/run50_analyze.py\" / \"sed -n '1,120p' /tmp/run50_analyze.py\" / \"sed -n '120,360p' /tmp/run50_analyze.py\"
  pane run w1:pA \"grep -nE 'WIN_END|WIN_START|build_of|...' /tmp/run50_inc.py; diff /tmp/run50_analyze.py /tmp/run50_inc.py\"
  pane run w1:pA \"cat /tmp/run50_check2.py; cat /tmp/run50_lock.py; cat /tmp/run50_outside.py\"
  pane run w1:pA \"echo <base64 run51_mk.sh> | base64 -d > /tmp/run51_mk.sh && bash /tmp/run51_mk.sh > /tmp/run51_mk.out 2>&1 && echo DONE51_MK\"
  pane run w1:pA \"cat /tmp/run51_mk.out; grep -nE '^=== |^WIN_|^PARSED-MAIN|^#593C|^#594|^#595|^TOTAL|^CHAT_TOTAL|^chat' /tmp/run51_an.out | head -80\"
  pane run w1:pA \"sed -n '583,624p' /tmp/run51_an.out\" / \"sed -n '625,810p' ...\" / \"sed -n '810,984p' ...\"
  pane run w1:pA \"sed -n '548,640p' /tmp/run51_inc.out\" / \"sed -n '620,853p' ...\"
  pane run w1:pA \"cat /tmp/run51_lock.out; cat /tmp/run51_outside.out | head -40; cat /tmp/run51_check2.out\" / \"tail -20 /tmp/run51_outside.out\"
  pane run w1:pA \"tail -40 UShareIPlay_2026-12-17_22-00-08.log\" / \"head -40 UShareIPlay_2026-12-17_23-23-30.log\"
  pane run w1:pA \"grep -nE 'verify_current_room|Room ID|leave_and_recreate|...' UShareIPlay_2026-12-17_23-23-30.log | tail -60\"
  pane run w1:pA \"sed -n '1,200p' UShareIPlay.log\"
  pane run w1:pA \"grep -nE '^(12-17 23:5[6-8]|12-18 00:0[0-4]).*(command:|...)' UShareIPlay.log | head -80\"
  pane run w1:pA \"sed -n '420,500p' UShareIPlay.log; sed -n '500,560p' UShareIPlay.log\"
  pane run w1:pA \"sed -n '690,760p;870,960p' UShareIPlay_2026-12-17_23-23-30.log\"
  pane run w1:pA \"sed -n '760,870p' ... | grep ...; sed -n '5080,5145p' UShareIPlay_2026-12-17_22-00-08.log\"
  pane run w1:pA \"sed -n '845,895p' UShareIPlay_2026-12-17_23-23-30.log\"
  pane run w1:pA \"sed -n '500,620p' UShareIPlay_2026-12-17_23-23-30.log\"
  pane run w1:pA \"sed -n '320,440p' UShareIPlay_2026-12-15_03-56-39.log\"
  pane run w1:pA \"for pat in 'Room ID mismatch' ...; do echo ...; grep -cE ...; done\"
  pane run w1:pA \"grep -nH 'Room ID mismatch' UShareIPlay_2026-12-1*.log | head -40; grep -nH 'verify_current_room:1095' ...; grep -nH '派对关闭了' ...\"
  pane run w1:pA \"grep -nHE 'Room ID updated|Expected party ID updated|verify_current_room|leave_and_recreate_party' ...\"
  pane run w1:pA \"grep -nH 'Room ID mismatch' UShareIPlay_2026-12-1[3-8]*.log UShareIPlay.log; ... 未找到搜索框 ... 未找到派对入口\"
  pane run w1:pA \"grep -nHE 'Triggering timer|Loaded [0-9]+ timers|Timer manager (started|stopped|paused|resumed)|command:timer|_skip_expired' ... | tail -80\"
  pane run w1:pA \"grep -nE '^12-17 2[2-3]:[0-9:]{5} \\[[WE]\\]' UShareIPlay_2026-12-17_23-23-30.log\"
  pane run w1:pA \"grep -nE '^(12-17 (2[0-3]):[0-9:]{5}) \\[[WE]\\]' UShareIPlay_2026-12-17_22-00-08.log | tail -30\"
  pane run w1:pA \"ls -l /home/tony/github.com/forchain/logs/160 ... chat_2026-07-09_17-30-04.log\"
  pane run w1:pA \"date '+REMOTE %F %T %Z'; stat -c 'size=%s mtime=%y' UShareIPlay.log; tail -n 3 UShareIPlay.log; grep -c 'paused by !stop' UShareIPlay.log\"
```

- 新增远端 `/tmp/run51_*`：`run51_mk.sh`、`run51_analyze.py`、`run51_inc.py`、`run51_check2.py`、`run51_lock.py`、`run51_outside.py`、`run51_an.out`、`run51_inc.out`、`run51_check2.out`、`run51_lock.out`、`run51_outside.out`、`run51_snap1.out`、`run51_appium.out`、`run51_snap2.out`、`run51_mk.out`。
- `run51_analyze.py`/`run51_inc.py`/`run51_outside.py`/`run51_lock.py`/`run51_check2.py` 由 `run51_mk.sh` 基于远端既有 `run50_*` 以 Python 字符串替换生成（窗口改为 24h `12-17 00:02:47 → 12-18 00:02:47` 与增量 `12-17 20:10:36 → 12-18 00:02:47`；build 映射加入 `22-00-08`/`23-23-30` 为 #594、`UShareIPlay.log` 为 #595）。未删除任何历史 `/tmp` 文件。
- 未做本地产品代码改动（按纪律 §1）；本地仅新增两份 `docs/patrol/run51-*.md`（未 `git add`/`git commit`/`git push`）。

---

## 11. 强制纪律遵守声明（巡检主控，逐条）

1. **herdr-only**：远端访问全部通过 `herdr --machine ushare-play-103 pane list|read|run`；未 ssh/scp/rsync/attach/focus/server stop。
2. **远端只读**：未改远端源码；未执行 `git reset/checkout/stash/clean/pull`；未删改日志；未提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样。
3. **base64/sed 脚本在远端 `/tmp` 执行；长分析放 `w1:pA`**：复用既有只读脚本并以 base64 上传 `run51_mk.sh` 生成副本；未用 `;` 串联多条命令。
4. **注入前确认提示符**：`w1:p9`/`w1:pA` 注入前均确认在 shell 提示符；只向 idle shell 注入。
5. **面板分工**：按 `pane list` 实测；只向 `w1:p9` 与 `w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`（`w1:p1` 仅只读 `pane read` 一次）。
6. **静默前缀 `/`**：本轮未向运行中的服务投递任何命令（既未用 `/` 也未用 `:`），未写 `.agent/commands`。
7. **不清理**：未清理远端 `/tmp` 历史文件；未删 `logs/` 文件；未动 `160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat 等遗留物。
8. **本地仅新增两份报告**：`docs/patrol/run51-health-report.md`、`docs/patrol/run51-patrol-report.md`；未 `git add/commit/push`、未建 PR、未合并、未部署。
