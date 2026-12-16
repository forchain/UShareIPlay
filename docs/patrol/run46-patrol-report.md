# run46 巡检报告（24h 日志复核 + issue 巡检 + 回归复核 + 修复链判定）

- 主控 task：`task_8ecb81615a32`；dispatch：`ctx_5745f541ae68`；run：`run_8ea1ea20bd21`；轮次：run46（2026-12-17 00:0x CST）。
- 时间基准：远端首轮快照 `2026-12-17 00:07:46 CST`（本轮增量窗口终点），第二轮复检快照 `2026-12-17 00:14:13 CST`（见 [run46-health-report.md](./run46-health-report.md) §2.2）；**本轮未做服务恢复**（两次快照均健康）。
- 本轮 24h 分析窗口（按任务书定义）：**`12-16 00:00:00 → 12-17 00:07:46 CST`**（24h07m46s = 86,866s，按记录时间戳裁剪）。
- 重点增量窗口（按任务书定义）：**`12-16 20:07:13 → 12-17 00:07:46 CST`**（4h00m33s = 14,433s；上轮 run45 首轮快照/终点 → 本轮首轮快照）。
- 当前构建 = **#593（`e7017793a72758ec1bcdd7b8623ae457367f122e`，PR #593，squash 提交标题 `fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`）**。窗口内全部记录属于当前构建 #593 的运行段 **#593B**（`UShareIPlay.log`，进程 `12-15 23:52:18` 启动，至本轮快照未重启）；`#593A`（`UShareIPlay_2026-12-15_23-50-25.log`，末条 12-15 23:50:25）在窗口起点前结束，窗口内 0 条；历史构建 #591/#588 及更早文件窗口内 0 条。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后有空格。`Traceback` 计数 = 记录文本含 `Traceback` 即计 1。
- 分档沿用【已证实】/【推断】/【未验证】。
- 强制纪律遵守情况与面板清单见健康报告 §0/§1（`pane list` 实测）；本轮只向 `w1:p9`、`w1:pA` 注入只读脚本/展示命令，未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p5`/`w1:p6`/`w1:pC`/`w2:p1`，未向服务投递命令。

> 关键背景：**本轮结论 = 进入修复链。** 远端服务进程健康（Appium 200/ready、adb 双设备、SharePlay 三件套 PID `2218109/2218132/2218136` 未变、主日志持续增长、`Application stopped`=0），但 24h 窗口出现可复现功能缺陷：**Timer 管理器 `stop` 后再次 `start` 未跳过过期重复定时器，积压的 18 个定时器在 23:26:02–23:26:10 一次灌入命令队列**；叠加 23:26:03 房主自动重启派对逻辑（检测到仅 1 人在房 → 23:26:08 关房），导致 23:26–23:34 期间命令队列被 Timer 级联占满、事件处理与建房延迟，房间 `23:26:08→23:34:33` 处于关闭状态（505s），23:35–23:42 产生一串 W/E 并含 1 条新 Traceback（`_perform_swipe` InvalidElementStateException，23:37:38），期间还有控制台 `!stop` 暂停（23:37:30–23:39:58、23:46:30–23:50:31）。本地 `/tmp/repro_timer_backlog.py` 已独立复现：`start→stop→advance→start` 后过期重复定时器立即触发。24h 窗口统计：主日志 n=8240（D=3668 / I=4327 / W=117 / E=14 / C=114 / TB=3），增量窗口 n=1890（D=737 / I=1074 / W=47 / E=8 / C=24 / TB=1）；W/E 签名 n≥2 共 21 个均为事件驱动（无周期性 WARNING）；`#592/#593` 24h 补漏 145 对平衡、锁内 TB=0；`#589` 24h 2 次热力贡献 + 7 次房主礼物均单次处理无重复；`#587` 5 次真机样本正序（17/14/17/20/16s）；`P4/AC-PROD` 仅 11:00:40 1 个整点拒绝（run44 已记录，增量窗口 0 命中，仍缺第 2 整点）；仓库无 open issue。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**8240**，D=3668 / I=4327 / **W=117 / E=14** / C=114，`Traceback`=**3** | 仅 `UShareIPlay.log`（#593B）有窗口内记录（§2.1）；chat.log n=905（I=861 / C=44 / W=0 / E=0 / TB=0）。 |
| 增量窗口日志（20:07:13→00:07:46） | n=**1890**，D=737 / I=1074 / **W=47 / E=8** / C=24，`Traceback`=**1** | 仅 #593B；chat.log n=143（I=137 / C=6 / W=0 / E=0 / TB=0）（§2.2）。 |
| 当前构建 #593 | 两窗口全部属 **#593B** | 历史构建窗口内 0 条；判断无回退直接以 #593B 为准。 |
| **周期性 WARNING** | **无【已证实】** | 24h n≥2 签名 21 个（合计 102 条）+ n=1 29 条；均为用户命令/进房/页面切换/`!stop`/Timer 级联等事件驱动，无固定间隔、无整点重复（§2.2/§2.3）。 |
| **可复现功能缺陷** | **有：Timer `stop→start` 积压补发风暴（P1）** | 23:26:02–23:26:10 加载 18 个过期 Timer 全部触发；11 次 Playback started（23:26:43–23:34:12）；房间 505s 无房；1 条 Traceback；本地复现见 §7.1。 |
| **P4 / AC-PROD** | **24h 1 次拒绝（11:00:40，run44 已记录）；增量 0；仍缺第 2 整点** | `rejected by song protection` 24h=1、增量=0；`retrying (` 24h=3（lyrics 09:23、skip 13:59:50、radio 23:30:08），增量=1（radio，Timer 级联内）。 |
| **#592/#593 回归** | **无回退证据；脚本化 AC-E2E 仍未做** | 24h `chat_backfill` 145 对平衡、`_scan_missed_history`=145；`check2` #593B 全文件锁内 W/E=42、锁内 TB=0（增量 +7 均在 23:36 补漏会话内）；#593A 26/TB=0 不变。 |
| **#589 回归** | **无回退证据；24h 新增 2 次热力贡献 + 7 次房主礼物均单次处理** | `Heat contribution received` 24h=2（00:05:29 IFF +4995；09:31:39 𝐎𝐫𝐞𝐨 +1314）、`Gift received from user`=7、`handle_gift_receive`=18（9 事件 ×2）、`dispatch_intake:407`=7；增量 0 热力贡献、1 次房主礼物（23:50:46 Joyer）。 |
| **#587 回归** | **未回退（5 次真机样本均正序）** | 09:04:56→09:05:13（17s）、10:15:59→10:16:13（14s）、15:04:55→15:05:12（17s）、16:46:03→16:46:23（20s）、16:53:55→16:54:11（16s）；`Clicked next button`=5、`正在添加`=10；增量 0 样本。 |
| 停机 | **进程窗口内 0 段停机、无重启；4 段控制台 `!stop` 暂停共 617s；房间缺失 505s** | `Application stopped`=0、`logger 设置完成`=0、`开始主监控循环`=0；两次快照 PID/启动时间/HEAD 不变；房间 `23:26:08→23:34:33` 无房见 §2.4/§7.1。 |
| **24h 可用性** | **进程可用性 100.00%**；业务房间缺失 505s（0.58%） | 86,866s 无进程停机/重启；业务异常见 §2.4/§7.1。 |
| issue 巡检 | **无 open issue（`ready-for-agent` + assignee=forchain 为空；全部 open 也为空）** | 2026-12-17 00:08 CST 前后本地只读 `gh api`；账号 `forchain` 与 origin 一致（§4）。 |
| **修复链判定** | **进入修复链** | 可复现功能缺陷（Timer restart backlog storm）+ 服务行为异常（505s 无房）+ 24h Traceback 增长（3 条，增量 +1）；无周期性 WARNING、无 open issue（§7.1）。 |

> 一句话：**远端当前构建 #593（`e7017793`）进程健康；24h 窗口 n=8240（W=117/E=14/TB=3）、增量窗口 n=1890（W=47/E=8/TB=1），无周期性 WARNING；但 23:26–23:34 的 Timer `stop→start` 积压级联风暴（18 个过期定时器一次触发、11 次播放启动、房间关闭 505s、1 条 Traceback）构成可复现功能缺陷与服务行为异常，判定进入修复链，由子节点 `run46-fix` 在独立 worktree 修复；#592/#593/#589/#587 无回退证据，P4/AC-PROD 仍缺第 2 整点，仓库无 open issue。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 周期性 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。**此外**：可复现功能缺陷、Traceback 增长、服务行为异常（进程健康）也构成修复链触发条件（§7.1）。
- 本轮两个窗口全部记录属当前构建 #593B（同一 HEAD `e7017793`）。24h 窗口覆盖整日（含历史构建已结束的 0 条）。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类；`Traceback` 计数 = 记录文本出现 `Traceback` 即计 1（续行并入记录）。
- **chat*.log 时间戳口径**：`chat*.log` 的时间戳是扫描/补漏落盘时刻，**不是消息实际发送时刻**；不据此推断发送延迟或断言用户行为。
- **chat 统计文件范围**：24h 窗口内 1 个文件：`chat.log`（`00:00:56 → 00:04:07`，n=905）；增量窗口同一文件 n=143（`20:10:27 → 00:04:07`）。排除：`chat_2026-12-15_23-50-14.log`（mtime `12-15_23:50` < 窗口起点，窗口内 0 条）；`chat_2026-12-15_06-01-15.log` 及更早（窗口前）；`chat_2026-07-09_17-30-04.log`（27,433,023 B，mtime 2026-07-09 17:30:04，按文件名/mtime 判为更早年份历史内容【推断】，未修改、未计入）。
- **UShareIPlay 文件范围**：窗口内有记录的文件 1 个（`UShareIPlay.log`）。排除：`UShareIPlay_2026-12-15_23-50-25.log`（#593A，mtime `12-15_23:50`，末条 12-15 23:50:25，窗口起点前）；`UShareIPlay_2026-12-15_06-02-04.log`（#591，mtime `12-15_06:02`）及更早文件（窗口前）。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；`!stop` 暂停（进程存活）不计停机，但单列。另列业务异常（房间/事件队列）时段。
- 窗口起点 `12-16 00:00:00` 处于 #593B 运行段内（当前进程自 `12-15 23:52:05` 启动、`23:52:18` logger 就绪）；窗口首条主日志 `12-16 00:00:02`。窗口终点 `12-17 00:07:46` 对应首轮快照时刻；复检快照见健康报告 §2.2 与本文 §2.5。
- 健康报告已确认：首轮快照 `00:07:46` 与第二轮复检 `00:14:13` 相隔 6m27s，PID/启动时间/HEAD 未变、主日志持续增长、Appium 200/ready、adb 两台 device（见 [run46-health-report.md](./run46-health-report.md) §2）。
- **面板清单（`pane list` 实测）**：`w1:p1` `./appium.sh`、`w1:pB` `./run.sh`（focused）、`w1:p9` 仓库 shell、`w1:pA`/`w1:p5`/`w1:pC` logs shell、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（无关）。本轮只向 `w1:p9`、`w1:pA` 注入只读脚本，未触碰其他面板。

---

## 2. 本轮两个窗口

### 2.1 24h 窗口 `12-16 00:00:00 → 12-17 00:07:46`（86,866s）

原始输出（`/tmp/run46_an.out` 节选）：

```text
=== WINDOW ===
WIN_START=2026-12-16 00:00:00 WIN_END=2026-12-17 00:07:46
PARSED-MAIN UShareIPlay.log build=#593B total_recs=8714 in_window=8240
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#593B n=8240 D=3668 I=4327 W=117 E=14 C=114 TB=3 first=12-16 00:00:02 last=12-17 00:04:36
=== BUILD_STATS ===
#591 n=0 D=0 I=0 W=0 E=0 C=0 TB=0
#593A n=0 D=0 I=0 W=0 E=0 C=0 TB=0
#593B n=8240 D=3668 I=4327 W=117 E=14 C=114 TB=3
TOTAL n=8240 D=3668 I=4327 W=117 E=14 C=114 TB=3
=== CHAT_STATS ===
chat.log n=905 D=0 I=861 W=0 E=0 C=44 TB=0 first=12-16 00:00:56 last=12-17 00:04:07
CHAT_TOTAL n=905 D=0 I=861 W=0 E=0 C=44
=== CHAT_PATTERNS ===
CHAT_PAT [送给] = 41
CHAT_PAT [Heat contribution] = 0
CHAT_PAT [GIFT] = 0
CHAT_PAT [+16666] = 0
CHAT_PAT [+9999] = 0
CHAT_PAT [+99990] = 0
CHAT_PAT [skip] = 3
CHAT_PAT [cancelled by administrative] = 0
CHAT_PAT [souler[] = 261
```

| 文件（`/home/tony/github.com/forchain/logs/`） | 构建 | 窗口内记录 | D | I | W | E | C | TB | 窗口内时段 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay.log` | **#593B（当前 #593）** | 8240 | 3668 | 4327 | 117 | 14 | 114 | 3 | 00:00:02→00:04:36 |
| `UShareIPlay_2026-12-15_23-50-25.log` | #593A | 0 | — | — | — | — | — | — | 末条 12-15 23:50:25 在窗口起点前 |
| `UShareIPlay_2026-12-15_06-02-04.log` 及更早 | #591/#588 及更早 | 0 | — | — | — | — | — | — | 全在窗口前 |
| **合计（窗口）** | — | **8240** | **3668** | **4327** | **117** | **14** | **114** | **3** | — |

- chat 24h 合计：n=**905**（D=0、I=861、C=44、W=0、E=0、TB=0）；`送给` 行 **41 条**；其中房主礼物/热力相关：`12-16 00:05:29 [C] 恭喜IFF在此房间贡献出4995热力值`、`12-16 09:31:39 [C] 恭喜𝐎𝐫𝐞𝐨.！🍪在此房间贡献出1314热力值`；`[C] ...送给Joyer` 有 09:24:12、10:55:05、11:09:44、13:55:13、18:50:14、23:50:46 等。`Heat contribution`=0（chat 行不带此英文短语）、`GIFT`=0、`skip`=3（全部在 20:07 前）。
- 文件大小/时间（首轮快照）：`UShareIPlay.log` 865416 B / mtime 00:04:36；`chat.log` 122407 B / mtime 00:04。未修改/未删除任何日志文件。
- 24h 窗口内全文件 marker（`/tmp/run46_an.out`）：`Application stopped`=0、`logger 设置完成`=0、`开始主监控循环`=0、`Entering console mode`=0、`Stopping the monitoring`=0、`Room verified`=2（22:05:15、23:35:00）、`toggle_paused`=8、`paused by !stop`=3。

**小时分布（24h，全部 #593B）**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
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
| 12-16 10 | 408 | 199 | 203 | 0 | 0 | 6 | 0 |
| 12-16 11 | 247 | 104 | 138 | 0 | 0 | 5 | 0 |
| 12-16 12 | 128 | 58 | 67 | 0 | 0 | 3 | 0 |
| 12-16 13 | 339 | 144 | 186 | 4 | 0 | 5 | 0 |
| 12-16 14 | 133 | 51 | 80 | 0 | 0 | 2 | 0 |
| 12-16 15 | 514 | 239 | 261 | 6 | 0 | 8 | 0 |
| 12-16 16 | 530 | 283 | 230 | 7 | 0 | 10 | 0 |
| 12-16 17 | 298 | 142 | 148 | 0 | 0 | 8 | 0 |
| 12-16 18 | 193 | 92 | 95 | 3 | 0 | 3 | 0 |
| 12-16 19 | 34 | 8 | 26 | 0 | 0 | 0 | 0 |
| 12-16 20 | 94 | 40 | 52 | 0 | 0 | 2 | 0 |
| 12-16 21 | 227 | 100 | 122 | 1 | 1 | 3 | 0 |
| 12-16 22 | 469 | 203 | 249 | 8 | 1 | 8 | 0 |
| 12-16 23 | 969 | 329 | 585 | 38 | 6 | 11 | 1 |
| 12-17 00 | 132 | 65 | 67 | 0 | 0 | 0 | 0 |

（各小时 n 合计 8240，与 FILE_STATS 一致；24h 窗口起于 12-16 00:00，止于 12-17 00:07:46。）

### 2.2 重点增量窗口 `12-16 20:07:13 → 12-17 00:07:46`（14,433s）

原始输出（`/tmp/run46_inc.out` 节选）：

```text
=== FILE_STATS (main, in-window records) ===
UShareIPlay.log build=#593B n=1890 D=737 I=1074 W=47 E=8 C=24 TB=1 first=12-16 20:08:17 last=12-17 00:04:36
=== BUILD_STATS ===
#593B n=1890 D=737 I=1074 W=47 E=8 C=24 TB=1
TOTAL n=1890 D=737 I=1074 W=47 E=8 C=24 TB=1
=== CHAT_STATS ===
chat.log n=143 D=0 I=137 W=0 E=0 C=6 TB=0 first=12-16 20:10:27 last=12-17 00:04:07
CHAT_PATTERNS: [送给]=3 [Heat contribution]=0 [GIFT]=0 [skip]=0 [cancelled by administrative]=0 [souler[]=18
```

**增量窗口小时分布**：

| 小时 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-16 20（20:07:13 起） | 93 | 40 | 51 | 0 | 0 | 2 | 0 |
| 12-16 21 | 227 | 100 | 122 | 1 | 1 | 3 | 0 |
| 12-16 22 | 469 | 203 | 249 | 8 | 1 | 8 | 0 |
| 12-16 23 | 969 | 329 | 585 | 38 | 6 | 11 | 1 |
| 12-17 00（至 00:07:46） | 132 | 65 | 67 | 0 | 0 | 0 | 0 |
| **合计** | **1890** | **737** | **1074** | **47** | **8** | **24** | **1** |

- 增量窗口全文件 marker（`/tmp/run46_inc.out`）：`Application stopped`=0、`logger 设置完成`=0、`开始主监控循环`=0、`Room verified`=2（22:05:15、23:35:00）、`toggle_paused`=4、`paused by !stop`=1、`Playback started`=12、`Playback rejected by song protection`=0、`retrying (`=1（23:30:08 radio）、`Heat contribution received`=0、`Gift received from user`=1（23:50:46 Joyer）、`handle_gift_receive`=2、`chat_backfill`=42（21 对）、`_scan_missed_history`=21、`Oncline users count mismatch`=1（D）、`room_name_in_dialog`=9（D）、`play_mode_key`=4（W×2 + I×2）。
- 增量窗口 `W=47 / E=8 / TB=1`；与全文件快照差一致（run45 末 `W=79/E=10/TB=5` → 本轮快照1 `W=126/E=18/TB=6`，即 +47/+8/+1）。

**W/E 签名聚合（24h 窗口全部 n≥2 签名，按次数排序）**：

| # | 签名（数字归一为 N） | 级别 | 24h 次数 | 时间（12-16 CST，除注明） | 相邻间隔（秒） | 触发上下文/定性 | 增量窗口次数 |
|---:|---|---|---:|---|---|---|---:|
| 1 | `ensure_chat_window_closed:N - Input box still visible after click outside, pressing back to close chat window (attempt N/N)` | W | 15 | 00:51:24, 07:25:14, 08:12:27, 08:41:16, 08:58:33, 09:12:21, 09:19:23, 09:25:51, 09:40:26, 15:44:34, 15:47:09, 16:26:41, 16:58:01, 16:59:30, 18:02:29 | 23630,2833,1729,1037,828,422,388,875,21848,155,2372,1880,89,3779 | 与下条成对；均在 `chat_backfill` 锁内；用户消息/进房触发的补漏会话，`press_back` attempt 1 自愈 | 0 |
| 2 | `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 15 | 上条各时间早 1s（00:51:24…18:02:29） | 同 #1 | 上条成对（click outside 1.0s 未消失） | 0 |
| 3 | `_handle_occupied_seat:N - No occupant for seat N` | W | 10 | 00:04:34(seat9), 07:24:40(seat10), 08:11:08(seat10), 08:40:38(seat10), 09:18:12(seat9), 09:19:11(seat9), 15:43:11(seat10), 22:07:58(seat10), 23:41:35(seat9), 23:42:01(seat9) | 26406,2788,1770,2254,59,23040,23087,5617,26 | 进房/座位预约检查瞬态；seat 检查时现场无占用，单次自愈 | 3（22:07:58、23:41:35、23:42:01） |
| 4 | `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 7 | 00:05:07, 00:05:14, 00:08:45, 00:16:31, 22:04:03, 23:34:17, 23:36:43 | 7,211,466,78452,5414,146 | 未知页/页面切换自动返回；含 22:03 `:end` 后、23:34 重建恢复、23:36 级联中 | 3（22:04:03、23:34:17、23:36:43） |
| 5 | `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | W | 7 | 07:24:51, 08:11:18, 08:11:27, 08:40:48, 09:18:22, 15:44:05, 23:42:23 | 2787,9,1761,2254,23143,28698 | 资料卡/管理邀请确认框收起流程；单次事件 | 1（23:42:23） |
| 6 | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 6 | 00:07:32, 00:16:27, 23:35:43, 23:35:51, 23:36:08, 23:37:38 | 535,83956,8,17,90 | 座位面板按钮不在页面（被抽屉/弹窗或其他页面覆盖）；23:35–23:37 属 Timer 级联恢复期 | 4（23:35:43、23:35:51、23:36:08、23:37:38） |
| 7 | `handle:N - Failed to find greet button` | W | 6 | 07:24:40, 08:40:39, 09:19:11, 13:59:27, 22:07:58, 23:41:17 | 4559,2312,16816,29311,5599 | 进房 greeter 流程未找到按钮，单次事件 | 0 |
| 8 | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 6 | 00:12:56, 09:25:48, 09:26:07, 16:57:58, 18:02:26, 22:12:51 | 33172,19,27111,3868,15025 | 均在 `chat_backfill` 锁内补漏扫描到最大次数；随会话结束自愈 | 1（22:12:51） |
| 9 | `drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 3 | 00:05:10, 23:26:10, 23:36:40 | 84060,630 | 页面切换/关房瞬间抽屉打不开；单次 | 2（23:26:10、23:36:40） |
| 10 | `ensure_synced_on_return:N - Room profile not grounded, will retry on next return: Room title element or text not found` | W | 3 | 22:04:22, 23:34:33, 23:36:06 | 5411,93 | 建房后资料页未就绪（标题元素未找到）；重试/后续正常 | 3（全部） |
| 11 | `send_message:N - cannot find input box entry, might be in loading` | E | 3 | 00:05:03, 22:03:51, 23:36:39 | 79128,5568 | 页面加载中发消息；每次会话恢复后自愈 | 2（22:03:51、23:36:39） |
| 12 | `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | W | 3 | 00:05:03, 22:03:51, 23:36:39 | 同上 | 与 #11 成对；loading/页面切换 | 2 |
| 13 | `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | 21:21:03, 22:09:13 | 2890 | 同 #6，展开方向；事件驱动 | 2 |
| 14 | `avatar_card:N - Seat N: tapping the avatar did not open a seat card within N.Ns` | E | 2 | 00:16:25(seat6), 21:21:00(seat1) | 75875 | 座位头像点击未弹卡（UI 瞬态）；单次 | 1（21:21:00） |
| 15 | `ensure_open:N - Room info window entry 'room_topic' failed, trying next entry` | W | 2 | 23:27:55, 23:36:03 | 488 | 房间信息入口回退；Timer 级联中/恢复时 | 2 |
| 16 | `switch_and_click:N - Failed to find clickable element: room_topic` | E | 2 | 23:27:55, 23:36:03 | 488 | 与 #15 同批 | 2 |
| 17 | `try_enter_existing_party:N - 派对关闭了` | W | 2 | 22:04:12, 23:34:25 | 5413 | 用户 `:end`（22:03）后与 23:26 关房后尝试进入发现已关闭，随后新建派对 | 2 |
| 18 | `execute:N - Playback failed: mode=radio, query=None, error=Failed to locate radar song or singer elements` | W | 2 | 23:30:08, 23:30:35 | 27 | Timer 级联内 `/radio` 两次失败并重试（1/1） | 2 |
| 19 | `wait_for_element_clickable:N - Clickable element radar_singer://… not found…` | W | 2 | 23:30:06, 23:30:33 | 27 | 与 #18 同批 | 2 |
| 20 | `wait_for_element_clickable:N - Clickable element radar_song://… not found…` | W | 2 | 23:29:56, 23:30:21 | 25 | 同上 | 2 |
| 21 | `wait_for_element_clickable:N - Clickable element room_topic:cn.soulapp.android:id/tvStudyRoomTitle not found within N seconds` | W | 2 | 23:27:55, 23:36:03 | 488 | 与 #15/#16 同批 | 2 |

- n≥2 签名共 **21 个**（合计 102 条：W=95、E=7）；n=1 签名 **29 个**（W=22、E=7）；合计 W=**117**、E=**14**，与 `FILE_STATS` 一致。`Traceback`=3。
- n=1 的 29 条（逐条时间与签名，摘自 `SIGS_N=1`）：00:05:03 `_dismiss_card` seat card already dismissed；00:05:04/00:05:05 `drawer_session` admin:Outlier / admin:Chainer 打不开抽屉；00:07:32 E `expand_rescan_and_collapse` Traceback（StaleElementReference userRoot）；00:12:31 E `click_element_at` Traceback（StaleElementReference webview_soul）；00:13:06 `get_element_text` StaleElementReference；00:14:25 `lucky_bag_entry` not found；09:01:31 E `send_message` cannot find input box + 09:01:31 `wait_for_element_clickable` Stale input_box；09:23:00 E `execute` Lyrics lookup failed + 09:23:00 `execute` Command 'lyrics' failed retrying(1/1)；13:15:29 `handle` Failed to find send button + `wait_for_element_clickable` button_send；13:59:50 `execute` Command 'skip' failed first attempt (𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待) retrying(1/1)；23:27:45 E `switch_and_click` chat_room_title + `ensure_open` chat_room_title + `wait_for_element_clickable` chat_room_title；23:27:55 `_flush_row` Failed to update title retry 10 min；23:28:08 `get_playlist_info` play_mode_key drift random→list；23:28:48 `get_playlist_info` play_mode_key drift list→random；23:30:08 `execute` Command 'radio' failed first attempt retrying(1/1)；23:35:50 E `expand_and_find_desks` 座位面板按钮不在页面上（无法重扫桌位）；23:35:51 `expand_rescan_and_collapse` Failed to expand seats；23:36:03 `_flush_row` Failed to update topic retry 5 min；23:36:18 `wait_for_element_clickable` message_list；23:36:28 `scroll_container_until_element` 容器未找到 message_list + `wait_for_element` message_list；23:37:38 E `_perform_swipe` Traceback（InvalidElementStateException W3C actions）；23:40:28 `wait_for_element_clickable` Stale soul_webview。

**KEY_PATTERNS（24h 窗口，`/tmp/run46_an.out`）**：

```text
Heat contribution received=2 | GIFT_RECEIVE=0 | handle_gift_receive=18 | cumulative_heat=9 | Gift received from user=7
rejected by song protection=1 | retrying (=3 | 正在添加=10 | Clicked next button=5
chat_backfill=290 | _scan_missed_history=145 | Application stopped=0 | logger 设置完成=0 | 开始主监控循环=0
toggle_paused=8 | paused by !stop=3 | Entering console mode=0 | Stopping the monitoring=0
Room verified=2 | Online users count mismatch=13 | room_name_in_dialog=23 | play_mode_key=4
_read_playlist_items:87=0 | confirm_seat:653=0 | _init_driver=0 | Service unavailable=0 | retry in=2（均为 _flush_row 标题/话题重试，非 P2）
Playback started=28 | Own message skipped=98 | Failed to seat owner=0 | InvalidElementStateException=1 | StaleElementReferenceException=4
Traceback=3 | userRoot=2 | dispatch_intake:407=7
```

- **周期判定**：上述 21 个 n≥2 签名全部发生在事件触发的集中时段（00:04–00:16 早间操作/`!stop`、07:24–09:40 进房/补漏、15:43–18:02 用户互动补漏、21:21–22:12 用户 `:end`/进房、23:26–23:42 Timer 级联/关房重建/`!stop`）；无整点重复、无固定间隔、无纯时间/轮询驱动签名。
- **P4 / AC-PROD 在 24h 窗口**：`rejected by song protection`=1（`12-16 11:00:40 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`，**run44 已记录的同一个整点样本**；11:00:10 用户 `/timer stop` 后无后续整点 Timer）。增量窗口 `rejected by song protection`=0。`Playback started` 24h=28：00:00–10:00 整点 Timer playlist（含 11:00:09 用户点歌 playlist、09:01/09:06/09:22/16:28 用户点歌 song）、23:26–23:34 级联 11 次（radio×3/favorites×1/playlist×7）、12-17 00:00:50 整点 Timer playlist（成功，无拒绝）。
- **整点 Timer 记录（24h）**：00:00:02、01:00:01、02:00:00、03:00:02、04:00:03、05:00:00、06:00:01、07:00:01、08:00:02、09:00:00、10:00:00、11:00:09 正常触发（每次仅 I 级触发/播放记录，无 W/E）；11:00:10 `Timer manager stopped`（用户 `/timer stop`）；其后 12:00–22:00 无 Timer；23:26:02 `Timer manager started`（用户 `timer` 命令）后级联触发 18 个；12-17 00:00:03 `notice_0`/`keyword_0` 正常触发。
- **`:next` 样本（#587）**：`Clicked next button`=5、`正在添加`=10（5 条 Entered message + 5 条 Own message skipped）；5 组均 `正在添加` 受理先于 `Clicked next button`：09:04:56→09:05:13（17s）、10:15:59→10:16:13（14s）、15:04:55→15:05:12（17s）、16:46:03→16:46:23（20s）、16:53:55→16:54:11（16s）；`Next Queue started by: Tate` 等单次。增量窗口 `:next` 0 次。
- **#589 样本（24h）**：`Heat contribution received`=2：
  - 00:05:29 `Heat contribution received from user 'IFF': +4995 heat` → `handle_gift_receive:482 User 'IFF' status after gift/heat processing: level=L5, cumulative_heat=4995` → `Enqueued thank-you message '@IFF 谢谢'`；chat.log 00:05:29 `[C] 恭喜IFF在此房间贡献出4995热力值`、`[I] souler[IFF]送给Outlier`、00:06:47 `@IFF 谢谢`。
  - 09:31:39 `Heat contribution received from user '𝐎𝐫𝐞𝐨.！🍪': +1314 heat` → `handle_gift_receive:482 User '不约儿童~𝓨o🐏🐏' ... level=L22, cumulative_heat=5581422` → `@𝐎𝐫𝐞𝐨.！🍪 谢谢`；chat.log 09:31:39 `[C] 恭喜𝐎𝐫𝐞𝐨.！🍪在此房间贡献出1314热力值`。
  - `Gift received from user`=7（09:24:12 蛋蛋、09:33:07 𝐎𝐫𝐞𝐨、10:55:05 上帝独享世界、11:09:44 蛋蛋、13:55:13 Chainer、18:50:14 ✨️南觅💞、23:50:46 Joyer），每次各 1 条 `dispatch_intake:407` + 2 条 `handle_gift_receive`（`status after gift/heat processing` + `Enqueued thank-you message`）；`handle_gift_receive`=18 = 9 事件 ×2；无重复派发/处理。增量窗口 `Heat contribution received`=0、`Gift received from user`=1（23:50:46 Joyer 房主礼物，单次处理 + 感谢）。
- **#592/#593 补漏路径**：24h `chat_backfill` 290 行 = **145 对** acquire/release；`_scan_missed_history:610`=145；增量 42 行 = **21 对**、21 条。`check2` #593B 全文件锁内 W/E=**42**（`ensure_chat_window_closed`×15 + `wait_for_element_disappear`×15 + `sweep`×6 + 23:36 补漏会话内 `_toggle`×1 + `scroll_container_until_element`×1 + `wait_for_element`×1 + `wait_for_element_clickable message_list`×1 + `wait_for_element_clickable input_box_entry`×1 + E `send_message`×1）、`TB_IN_LOCK=0`；#593A 仍 26 条、`TB_IN_LOCK=0`。24h 窗口内锁内 W/E 与增量 +7（run45 末全文件 35 → 42）一致（其余锁内记录均在 20:07 前）。
- **Traceback 记录（24h，全部 #593B）**：
  1. `12-16 00:07:32 [E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback ...`（`seat_panel_reader.py:202 _desk_bounds` → `StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`；00:07:28 控制台 `!stop` 暂停后瞬间；`TB_IN_LOCK=0`）。
  2. `12-16 00:12:31 [E]click_element_at:148 - Error clicking element: Traceback ...`（`gesture_handler.py:126` → `StaleElementReferenceException: The element 'By.id: cn.soulapp.android:id/webview_soul' does not exist in DOM anymore`；控制台 `/pack redeem` 前后；`TB_IN_LOCK=0`）。
  3. `12-16 23:37:38 [E]_perform_swipe:286 - Error performing swipe: Traceback ...`（`gesture_handler.py:283` → `InvalidElementStateException: Unable to perform W3C actions...`；Timer 级联/`!stop`（23:37:30）期间；`TB_IN_LOCK=0`）。
  - 相对 run45 全文件 TB=5：+1（即 23:37:38 这一条；00:07/00:12 两条在 run45 全文件 5 条内已存在）。24h 窗口统计含这 3 条。

### 2.3 周期性 WARNING 判定（重点）

| 判定项 | 结果 | 证据 |
|---|---|---|
| 当前构建 #593（#593B）是否存在周期性 WARNING | **否【已证实】** | n≥2 签名 21 个（102 条）全部有明确用户/进房/命令/页面切换/`!stop`/Timer 级联触发；间隔不规则；无固定间隔、无整点重复（§2.2 表）。 |
| 全 24h 窗口是否存在时间/轮询驱动周期签名 | **否（未发现）【已证实】** | 整点 Timer 00:00–11:00 仅产生 I 级触发/播放；11:00:40 为 INFO 拒绝（无 W、无 retry）；23:26 级联由用户 `timer` 命令手动启动触发（非周期）；chat_backfill 由 `delta.missed` 事件驱动。 |
| 整点 Timer 是否产生 WARNING | **否** | 11:00:40 `Playback rejected by song protection` 为 I 级，且无 `retrying (1/1)`；12-17 00:00:03 Timer notice_0/keyword_0 → 00:00:50 Playback started 成功，无 W/E。 |
| Timer 手动 `stop→start` 是否导致集中补发 | **是（非周期缺陷；进入修复链）** | 11:00:10 `Timer manager stopped` → 23:26:02 `Timer manager started` → 23:26:02–23:26:10 18 个过期定时器全部触发（§7.1）；本地复现成立。 |
| 聊天窗关闭兜底 W 对 / `sweep` W 趋势 | **24h 15 对 + 6 次；增量窗口 0 对 + 1 次** | 15 对全部 ≤18:02:29（含 run45 已记录的 6 对）；增量窗口仅 22:12:51 一次 `sweep` W；均为 `chat_backfill` 锁内事件驱动自愈。 |
| `_handle_occupied_seat` / `greet` / `close_button_1` 等 | **24h 10 / 6 / 7 次；增量 3 / 0 / 1 次** | 进房/座位命令/管理邀请事件的瞬态；n=1 类同；无固定间隔。 |

### 2.4 停机时间线、暂停与可用性

窗口 `12-16 00:00:00 → 12-17 00:07:46`（86,866s）内：

| # | 起 | 止 | 时长 | 归因 | 证据 |
|---:|---|---|---:|---|---|
| — | — | — | **0s 进程停机** | 无进程停止/重启 | `Application stopped`=0、`logger 设置完成`=0、`开始主监控循环`=0、`Entering console mode`=0、`Stopping the monitoring`=0；两次快照 PID/启动时间/HEAD 不变（健康报告 §2） |
| 1 | 12-16 00:07:28 | 00:08:32 | 64s | 控制台 `!stop` 暂停（事件处理暂停，进程存活） | `_console_input:173 - !stop`、`toggle_paused:324 - paused: True/False`、`paused by !stop` 00:07:32、`pause/resume Timer manager` |
| 2 | 12-16 00:08:48 | 00:11:32 | 164s | 控制台 `!stop` 暂停（进程存活） | 同上，`paused by !stop` 00:08:48；`Driver reinitialized` 00:08:43/00:11:41 |
| 3 | 12-16 23:37:30 | 23:39:58 | 148s | 控制台 `!stop` 暂停（进程存活） | `!stop`、`toggle_paused True/False`、`paused by !stop` 23:37:38、`Timer manager paused/resumed` |
| 4 | 12-16 23:46:30 | 23:50:31 | 241s | 控制台 `!stop` 暂停（进程存活） | `!stop`、`toggle_paused True/False`、`Timer manager paused/resumed`（无 `paused by !stop` 行因暂停期间无事件 tick） |
| — | — | — | **617s 暂停合计** | 非停机（进程存活） | 4 段 `toggle_paused`；事件处理暂停期间无新用户/命令事件 |
| — | 23:26:08 | 23:34:33 | **505s 无房** | 业务异常：Timer 级联占满命令队列 + 23:26:03 自动关房（仅 1 人）后未及时重建 | `派对关闭成功` 23:26:08 → `派对创建成功` 23:34:33；`Room verified` 23:35:00（§7.1） |

- **进程可用性 = 100.00%**（86,866s 无进程停机/重启；`!stop` 为控制台操作暂停，按口径不计停机）；业务房间缺失 505s（约 0.58%）。
- `GAPS_GT_300S`（主日志相邻记录 >300s）：00:42–00:48（350s）、01:13–01:19（359s）、02:23–02:32（539s）、02:32–02:46（835s）、02:46–03:00（803s）、03:33–03:40（454s）、03:40–03:46（330s）、05:29–05:35（354s）、06:07–06:15（443s）、06:21–06:26（334s）、06:29–06:34（316s）、07:09–07:15（323s）、08:43–08:49（362s）、23:54–00:00（361s）；均为低活跃期心跳间隔，无 `Application stopped` 伴随，非停机。
- 无 P2：`_init_driver`=0、`Service unavailable`=0、`retry in`=2 仅匹配 `_flush_row` 的 “Will retry in 10/5 minute(s)”；`Playback started` 正常；Appium PID `1871612/1871615` 未变。

### 2.5 段外复检窗口（第二轮快照 / outside）

- 复检快照 `12-17 00:14:13 CST`（距首轮 `00:07:46` **6m27s**）见健康报告 §2.2：Appium 200/ready、adb 两台 device、三件套 PID/启动时间未变、主日志 size 865416→870949 B（+5533 B）、mtime 00:04:36→00:12:41、整文件 W/E/TB 未增加（W=126 / E=18 / TB=6）。
- 段外分析（`/tmp/run46_outside.out`，`WIN_END = 2026-12-17 00:07:46`，读取至 00:19:07）：

```text
=== OUT UShareIPlay.log total=57 D=26 I=29 W=0 E=0 C=2 TB=0 first=12-17 00:08:52 last=12-17 00:19:07 ===
=== OUT chat.log total=0 D=0 I=0 W=0 E=0 C=0 TB=0 first=- last=- ===
```

- 新增 57 条记录包括：00:10:23 用户 `软心揽温柔` 进入（`User entered`、`user_count 3->4`、无预约）、00:10:24–00:11:12 独立空桌自动邀请流程（`I1 自动邀请 软心揽温柔 入座 3 号座位失败: 未在邀请列表中找到 软心揽温柔`，I 级）、00:11:17 离开（`User left`、`user_count 4->3`）、00:12:37–39 跳过旧歌、00:16:04/00:19:07 `send_playing_message` 心跳；**无 W/E/TB**，不改变本轮结论。

### 2.6 本轮事件时间线摘要（关键上下文）

- `12-16 00:00:02–00:05:33`：整点 Timer 正常触发；用户进房/热力贡献（IFF +4995，00:05:29）；早间控制台 `!stop`（00:07:28、00:08:48）与 `/pack redeem`（00:12:37）/`/pack open`（00:13:15）；伴随 stale element W/E/TB（00:04–00:16）。
- `01:00–11:00`：整点 Timer 逐小时触发（仅 I 级）；07:24–09:40 进房/补漏事件簇（chat-close W 对、seat/greet/close_button_1 W、sweep W）；09:23 `lyrics` 无歌词重试 1 次；09:24–09:33 房主礼物 + 09:31:39 𝐎𝐫𝐞𝐨 热力贡献 +1314。
- `11:00:09–11:00:40`：Timer `keyword_11` 触发 → 11:00:09 playlist 播放（𝐎𝐫𝐞𝐨 歌单）→ 11:00:10 用户 `/timer stop`（`Timer manager stopped`）→ 11:00:37 `keyword 欧美` → 11:00:40 Timer playlist 被 song protection 拒绝（I 级，无重试 W；run44 记录的 1 个整点样本）。
- `13:15` `button_send` W；`13:59:27` greet W；`13:59:50` 用户 `skip` 被歌单守护拒绝触发 `retrying (1/1)` W（run32 已知遗留分支，单次）。
- `15:43–18:02`：用户互动/补漏 W 对（6 对）+ sweep（2 次）；`18:50:14` 房主礼物（✨️南觅💞→Joyer，单次处理）。
- `20:07:13` 本轮增量窗口起点（run45 首轮快照）。
- `21:21:00` 座位头像点击失败 E（seat 1）+ `_toggle` 展开 W（21:21:03）。
- `22:03:23` 用户 `𝐎𝐫𝐞𝐨.！🍪` 执行 `:end` 命令（`end_party_ui`）→ `22:03:54` party_ended → `22:04:03` react_to_page → `22:04:07–22:04:19` 尝试进原房（派对关闭了）→ 新建派对（`22:04:19`）→ `22:05:15` Room verified；期间 22:03:51 input box E/W、22:04:22 room profile W、22:07:58 seat 10 W、22:12:51 sweep W。属命令驱动的正常重建（约 2m）。
- `23:26:01` 用户 `不约儿童~𝓨o🐏🐏` 发送 `timer` 命令（23:26:01 silent screen message；23:26:02 `Timer manager started`）→ 23:26:02–23:26:10 **18 个过期 Timer 全部触发**（keyword_12/theme_noon/notice_12/keyword_13/theme_afternoon/radio_14/keyword_15/radio_16/radio_17/keyword_18/keyword_19/theme_home/fav_20/keyword_21/keyword_22/keyword_23_1/theme_sleep/timer_23）；同时 `23:26:03 update:1023 检测到只有1人在派对中，准备重启派对...` → `23:26:08 派对关闭成功`；命令队列依次执行（`/keyword`、`/theme`、`/notice`、`/radio`、`/fav`、`/playlist`、`/timer start`），23:26:43–23:34:12 共 11 次 `Playback started`（radio×3、favorites×1、playlist×7，全部 requester=Timer），事件处理与建房被拖延至 23:34:17 才恢复；期间 23:27:45 chat_room_title W/E、23:27:55 room_topic W/E、23:28:08/48 play_mode_key drift W、23:30:08/35 radio 重试 W、23:35:50–23:37:38 座位面板/消息列表/滑屏异常。
- `23:34:17–23:35:00` 事件处理恢复 → 尝试进原房（派对关闭了 23:34:25）→ 23:34:30 新建派对 → 23:34:33 派对创建成功 → 23:35:00 Room verified（无房 505s 结束）。
- `23:37:30–23:39:58`、`23:46:30–23:50:31`：控制台 `!stop` 两次暂停/恢复（共 389s；另早间 2 次 228s，合计 617s）；23:37:38 `_perform_swipe` Traceback；23:40:11/23:50:42 `Driver reinitialized`；23:42:12–23:43:52 房主命令 recommend/admin/topic/title 正常更新；23:50:46 房主礼物 Joyer（单次处理）→ 23:50:56 感谢消息。
- `23:54:02` 心跳；`12-17 00:00:03` Timer notice_0/keyword_0 正常触发 → 00:00:50 Playback started playlist → 00:01:10 topic 更新成功 → 00:02:29 notice 更新成功 → 00:03:48 title 更新为 纯音乐 → 00:04:15 chat window 正常关闭 → 00:04:36 心跳（首轮快照前最后一条）；00:08:52 之后见 §2.5。

---

## 3. 当前构建 #593 回归判定

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | #593B 进程自 12-15 23:52:05 起运行，窗口内无 `Application stopped`/重启标记；`logger 设置完成`=0、`开始主监控循环`=0；首轮与复检快照 PID/启动时间/HEAD 未变；Appium 200/ready、adb 两台 device（健康报告 §2） | 通过 |
| **P4 / AC-PROD** | 24h 命中 1 次：11:00:40 Timer playlist 被 song protection 拒绝（I 级、无 `retrying (1/1)`，run44 已记录）；增量窗口 0 命中；`Playback started` 24h=28，00:00:50 整点 Timer playlist 成功无拒绝 | 本轮无新样本；AC-PROD ≥2 整点仍未完成 |
| **#592/#593 回归** | 24h `chat_backfill` 145 对平衡、`_scan_missed_history`=145；锁内 TB=0；`check2` #593B 全文件锁内 W/E=42（run45 末 35+增量 7），锁内 TB=0；#593A 26/TB=0 不变（§3.1） | 无回退证据；脚本化 AC-E2E 仍未做 |
| **#589 回归** | 24h `Heat contribution received`=2、`Gift received from user`=7、`handle_gift_receive`=18（9 事件×2）、`dispatch_intake:407`=7，无重复；增量 0 热力贡献、1 房主礼物单次处理（§3.2） | 无回退证据；有 2 个热力贡献样本 |
| **#587 回归 / 命令确认顺序** | 24h 5 次真机样本均正序（17/14/17/20/16s）；`Clicked next button`=5、`正在添加`=10；增量 0 样本（§3.3） | 未回退（5 次样本正序通过） |
| 错误面 | 24h W=117 / E=14 / TB=3；增量 W=47 / E=8 / TB=1；n≥2 签名 21 个均为事件驱动/级联，新增缺陷见 §7.1；无周期性 WARNING | 通过（观察）+ 修复链缺陷 |
| P3 在线人数不一致 | `Online users count mismatch` 24h=13、全部 D（`check2` 全文件 `{'D': 19}`） | 保持观察（全 D） |
| run24 `room_name_in_dialog` | 24h=23、增量=9、全部 D（`check2` 全文件 `{'D': 46}`） | 通过（保持 D 级） |
| `play_mode_key` | 24h `play_mode_key` 记录 4：增量 2 条 W `get_playlist_info drift detected`（23:28:08 random→list、23:28:48 list→random，均 `playlist_ui_self_heal` 自愈）；`check2` 全文件含 12-15 23:55:36 / 12-15 07:00:26 历史 I 级 | 观察（自愈） |
| #576 / #577 | `_read_playlist_items:87`=0、`confirm_seat:653`=0 | 通过 |
| 座位/专注人数 | 24h 多次进房/座位检查（`_handle_occupied_seat`=10 等）；无 Failed to seat owner；专注人数背离重扫为 I/D 级 | 事件驱动、观察 |
| Traceback 总结 | 24h TB=3（00:07:32、00:12:31、23:37:38），增量 +1；`StaleElementReferenceException`=4、`InvalidElementStateException`=1、`userRoot`=2；`TB_IN_LOCK=0`（#593A 亦 0） | 增长（触发修复链；见 §7.1） |
| 新观察：Timer stop→start 级联风暴 | 23:26:02–23:26:10 18 个过期 Timer 全部触发；11 次 Playback started；房间 505s 无房；W/E 簇 + 1 TB | **进入修复链（§7.1）** |
| 新观察：`:end` 命令重建派对（22:03:23） | 用户命令结束派对 → 22:04:19 新建 → 22:05:15 Room verified（约 2 分钟）；流程正常 | 正常（非缺陷） |
| 新观察：自动重启派对（23:26:03） | 仅 1 人在房 81.7 分钟触发 → 23:26:08 关房；正常路径应立即重建，但被 Timer 级联占满队列拖延到 23:34:33 | 根因是 Timer 级联（§7.1） |
| 新观察：控制台 `!stop` 暂停 | 00:07–00:11 两次、23:37–23:50 两次，共 617s；进程存活 | 外部操作（非缺陷） |

### 3.1 #592/#593 复核（run37 修复：快照重叠按物理行身份消歧）

- **代码/部署状态【已证实】**：远端 `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`（`fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`），分支 `main`；窗口内 HEAD 未变、无重启。
- **生产路径观测【已证实】**：
  - 24h 窗口 `chat_backfill` 共 290 行 = **145 对** acquire/release 平衡；`_scan_missed_history:610`=145；增量窗口 21 对、21 条。
  - 24h 窗口锁内 Traceback=0；`check2` `#593B LOCK_W_E COUNT=42`、`TB_IN_LOCK=0`；`#593A COUNT=26`、`TB_IN_LOCK=0`。42 条构成为：15 `ensure_chat_window_closed` + 15 `wait_for_element_disappear` + 6 `sweep` + 6 条 23:36 补漏会话内（`_toggle` 1、`scroll_container_until_element` 1、`wait_for_element` 1、`wait_for_element_clickable message_list` 1、`wait_for_element_clickable input_box_entry` 1、E `send_message` 1）；相对 run45 末值 35 净增 7 条，全部落在增量窗口 23:35–23:37（Timer 级联恢复期，非正常补漏兜底对）。
  - 24h 删除过度兜底 W 对（聊天窗关闭）15 对全部 ≤18:02:29；增量窗口 0 对；`sweep` 24h 6 次、增量 1 次（22:12:51）。
- **结论：145 对补漏会话锁配对平衡、锁内无 Traceback；无回退证据；脚本化 AC-E2E（尾部重叠物理行条件）仍未做。**

### 3.2 #589 复核

- 24h 窗口 `Heat contribution received` = **2**；`GIFT_RECEIVE` = **0**；`handle_gift_receive` = **18 行** = 9 事件 × 2 行（`User ... status after gift/heat processing` + `Enqueued thank-you message`）；`cumulative_heat`=9；`Gift received from user`=7；`dispatch_intake:407`=7。
- 2 个热力贡献事件（00:05:29 IFF +4995 → L5/cumulative_heat=4995；09:31:39 𝐎𝐫𝐞𝐨 +1314 → L22/cumulative_heat=5581422）均单次 `dispatch_intake:403` + 单次 `handle_gift_receive:482` + 单次感谢入队；chat.log 各 1 条 `[C] 恭喜...热力值` 与感谢回复对应。
- 7 个房主礼物事件（名单见 §2.2）：每个 1 条 `dispatch_intake:407` + 2 条 `handle_gift_receive`；无重复派发/处理。增量窗口 `Heat contribution received`=0；23:50:46 Joyer 房主礼物（`sent to room_owner 'Joyer'`）单次处理 `level=L9, cumulative_heat=129278` + 感谢入队 `@Joyer 谢谢`；chat 对应 `[C] souler[Joyer]送给Joyer`。
- **结论：24h 窗口出现 2 个热力贡献样本 + 7 个房主礼物样本，全部单次派发/处理/感谢，无重复；未见 #589 回退证据（脚本化 AC-E2E 仍未做，真实热力大额样本量仍有限）。**

### 3.3 #587 复核（未回退，5 次样本正序）

| 受理确认 `正在添加…` | `Click next` 点击 | 领先 |
|---|---|---:|
| 12-16 09:04:56 `Entered message (attempt 1): 正在添加 Hate That I Love You (粤语) 到待播列表 @𝐎𝐫𝐞𝐨.！🍪` | 09:05:13 `Clicked next button` / `Next Queue started by: …` | 17s |
| 12-16 10:15:59 `Entered message (attempt 1): 正在添加 山下達郎 的 Hey There Lonely Girl 到待播列表 @Tate` | 10:16:13 `Clicked next button` | 14s |
| 12-16 15:04:55 `Entered message (attempt 1): 正在添加 Rehab The Clarstone/Amy Winehouse 到待播列表 @Tate` | 15:05:12 `Clicked next button` | 17s |
| 12-16 16:46:03 `Entered message (attempt 1): 正在添加 Rehab The Clarstone/Amy Winehouse 到待播列表 @Tate` | 16:46:23 `Clicked next button` | 20s |
| 12-16 16:53:55 `Entered message (attempt 1): 正在添加 nuits d'été Oscar Anton/Clementine 到待播列表 @Tate` | 16:54:11 `Clicked next button` | 16s |

- 24h `Clicked next button`=5、`正在添加`=10（5 条 Entered message + 5 条 Own message skipped）；增量窗口 0 样本。均单次执行、无同批重复。
- **结论：#587 未回退，5 次真机样本正序通过（受理确认先于 play_next 14–20s）。**

### 3.4 P4 / AC-PROD 复核

- 24h `rejected by song protection`=**1**：`12-16 11:00:40 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`；同一命令块 `1/1 commands processed`，无 `retrying (1/1)`、无 W。该样本 run44 已记录（11:00 首个整点）。
- 上下文：10:59:28 用户 𝐎𝐫𝐞𝐨 执行关键字 → 11:00:09 `Playback started: mode=playlist, requester=𝐎𝐫𝐞𝐨`（歌单 `不约儿童Sugar`）；11:00:09 Timer `keyword_11` 触发 `/keyword run 欧美` → 11:00:37 执行 → 11:00:40 Timer 的 playlist 被拒；11:00:10 用户 `/timer stop`（`Timer manager stopped`），此后至 23:26 无整点 Timer。
- 增量窗口 `rejected by song protection`=0、`retrying (`=1（23:30:08 `radio` 失败重试，Timer 级联内，非 song protection 拒绝）；24h `retrying (`=3：09:23:00 `lyrics` 无歌词（用户命令）、13:59:50 `skip` 守护拒绝（run32 已知遗留分支，单次）、23:30:08 `radio`（级联）。
- 12-17 00:00:03 Timer `notice_0`/`keyword_0` 触发 `/playlist 官方 纯音乐` → 00:00:50 `Playback started: mode=playlist, requester=Timer` 成功（当时无其他人占用歌单保护）→ 无拒绝。
- **结论：AC-PROD 仍只有 1 个整点拒绝（11:00，run44 记录），本轮无新增整点拒绝，≥2 整点仍未完成；P4 语义（拒绝→无重试 W）保持正向。**

---

## 4. issue 巡检结果（只读）

### 4.1 过程与账号

- 复核时间：**2026-12-17 00:08 CST 前后**（本地 `date`）。
- `gh api user --jq .login` → `forchain`；`git remote get-url origin` → `https://github.com/forchain/UShareIPlay` → **账号与 `origin` 用户名一致，本轮未切换账号**。
- 执行命令（原文）：

```text
gh api "repos/forchain/UShareIPlay/issues?state=open&assignee=forchain&per_page=50" --jq '[.[] | {number, title, labels: [.labels[].name]}]'
gh api "repos/forchain/UShareIPlay/issues?state=open&labels=ready-for-agent&per_page=50" --jq '[.[] | {number, title, assignees: [.assignees[].login]}]'
gh api user --jq .login
```

### 4.2 查询结果【已证实】

| 查询 | 结果 |
|---|---|
| `gh api "repos/forchain/UShareIPlay/issues?state=open&assignee=forchain&per_page=50" --jq '[.[] | {number, title, labels: [.labels[].name]}]'` | **`[]`** |
| `gh api "repos/forchain/UShareIPlay/issues?state=open&labels=ready-for-agent&per_page=50" --jq '[.[] | {number, title, assignees: [.assignees[].login]}]'` | **`[]`** |
| `gh api user --jq .login` | `forchain` |

### 4.3 结论

- **本轮没有 open + `ready-for-agent` + assignee=`forchain` 的 issue；仓库当前没有任何 open issue。**
- **本轮开发计划：无 issue 可纳入**；修复链仅针对本轮日志复核发现的可复现缺陷（§7.1）。
- 本轮**未创建、未关闭、未修改任何 issue**，未切换 `gh` 账号。

---

## 5. 遗留观察项复核（run45 §8 对照）与本轮新观察

| 编号/项 | run45 状态 | run46 状态与证据 | 判定 |
|---|---|---|---|
| #592 脚本化生产 E2E | 仍未做脚本化 E2E | **仍未做**；24h 补漏 145 对平衡、锁内 TB=0；增量 21 对；无锁内 Traceback | 仍存在（未验证） |
| #589 真机复测（AC-E2E） | 本窗 0 次 `Heat contribution received` | 24h **2 次热力贡献**（IFF +4995、𝐎𝐫𝐞𝐨 +1314）+ 7 次房主礼物，`handle_gift_receive`=18=9×2，无重复；增量 0 热力贡献、1 房主礼物单次处理 | 样本已出现（无重复）；脚本化 E2E 仍存在（未做） |
| P4 / AC-PROD（#585 修复） | 本窗 0 命中；run44 命中 1 整点（11:00:40）；≥2 未完成 | 24h 含同一 11:00:40 拒绝（1 次，无重试 W）；增量 0 命中；00:00:50 Timer 正常；仍只 1 个整点 | 仍存在（≥2 整点未完成） |
| skip 守护拒绝重试 W | 本窗 0 次 | 24h 1 次：13:59:50 `Command 'skip' failed on first attempt (𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待), retrying (1/1)`；增量 0 次 | 仍存在（run32 已知遗留分支、单次事件） |
| 聊天窗关闭兜底 W 对趋势 | 回升至 6 对（+ sweep 2 次） | 24h 15 对 + sweep 6 次（均在 ≤18:02:29）；**增量窗口 0 对 + sweep 1 次（22:12:51）** | 增量已消除；24h 历史累计仍观察 |
| P2 完整诊断段 | 窗口内无 P2 | 窗口内无 P2：`_init_driver`=0、`Service unavailable`=0；`retry in`=2 均为 `_flush_row` 标题/话题重试（非 P2）；Appium PID 未变 | 仍无 P2（观察） |
| `:next` 同批重复执行 | 未复现（本窗 2 次单次执行） | 24h 5 次样本均单次正序（17/14/17/20/16s）；增量 0 样本 | 未复现 |
| soak：真机 `/skip` 输入→入队 <30s | 本窗 0 次 `/skip` | 24h chat `skip`=3（全部在 20:07 前），增量 0；未做定时测量 | 未验证 |
| soak：取消/让位后 chat.log 无对应落库 | 仍未验证 | `cancelled by administrative`=0（24h 与增量） | 仍未验证 |
| N2 / O16 / O17 / O15 等遗留观察项 | 仍未复查（沿用） | 仍未复查（本轮未查 systemd/crontab、`~/.appium`/journal、`appium.sh` 修改内容；本窗无 P2，O17 无 Ctrl+C 退出操作） | 沿用观察 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt` | 三者均仍在 | 均仍在：`160` 131 B `12-15_02:25`、`\[W\]` 131 B `12-14_10:19`、`温莉搜索结果.txt` 56747 B `09-28_17:14`；未查看内容、未清理 | 仍存在（未动） |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` | 判定维持【推断：更早年份历史】 | 27,433,023 B / mtime `07-09 17:30` 仍在；仍从窗口统计排除 | 仍存在（未动） |
| 24h 可用性口径 | 窗口 100.00%；滚动 24h 99.87% | 进程可用性 100.00%（无停机/重启）；4 段 `!stop` 暂停共 617s；业务房间缺失 505s（23:26:08–23:34:33） | 进程可用性 100%；业务异常 505s |
| 段外复检窗口 | 主日志 +3/chat +8、无 W/E/TB | 00:07:46→00:19:07：主日志 +57（D=26/I=29/C=2，W/E/TB=0）；chat +0 | 无新增 W/E/TB |
| **新观察：Timer `stop→start` 积压风暴** | — | 11:00:10 stop → 23:26:02 start → 18 个过期 Timer 全部触发；11 次 Playback started（23:26:43–23:34:12）；房间 505s 无房；W/E 簇 + TB 23:37:38；本地复现 §7.1 | **进入修复链（P1）** |
| **新观察：用户 `:end` 后重建派对** | — | 22:03:23 `:end` → 22:04:19 新建 → 22:05:15 Room verified | 正常流程（非缺陷） |
| **新观察：自动重启派对（仅 1 人）** | — | 23:26:03 触发（81.7 分钟）→ 23:26:08 关房；被 Timer 级联拖延至 23:34:33 才重建 | 根因在 Timer 级联（§7.1） |
| **新观察：控制台 `!stop` 暂停** | — | 4 段：00:07:28–00:08:32（64s）、00:08:48–00:11:32（164s）、23:37:30–23:39:58（148s）、23:46:30–23:50:31（241s）；共 617s；进程存活 | 外部操作（记录） |
| **新观察：`play_mode_key` drift W×2** | — | 23:28:08 random→list、23:28:48 list→random，`note_play_mode` self-heal；Timer 级联快速切歌单期间 | 观察（自愈） |
| **新观察：Traceback 增长** | 24h 0 vs run45 窗口 0 | 24h TB=3：00:07:32 StaleElementReference userRoot、00:12:31 StaleElementReference webview_soul、23:37:38 InvalidElementStateException `_perform_swipe`；增量 +1；`TB_IN_LOCK=0` | **进入修复链依据之一** |
| **新观察：`room_name_in_dialog` / `Online users count mismatch`** | D 级观察 | 24h 23 / 13 条、增量 9 / 1 条，全部 D 级（check2 全文件 `{'D': 46}` / `{'D': 19}`） | 保持观察 |

---

## 6. 问题分级清单与「本轮不修」清单

### 6.1 问题分级

**P0/P1（本轮修复链）**
- **P1 — Timer 管理器 `stop` 后 `start` 未跳过过期重复定时器，导致积压补发风暴**：23:26:02 `Timer manager started` 后 23:26:02–23:26:10 一次性触发 18 个过期 Timer；11 次 `Playback started` 占满命令队列 8 分钟；与 23:26:03 自动重启派对（23:26:08 关房）叠加导致房间 505s 无房（23:26:08–23:34:33）；期间 23:27–23:42 W/E 簇 + 1 条 Traceback；本地复现成立（§7.1）。**修复由子节点 `run46-fix` 执行。**

**P2（外部链路/外部设备，非业务代码）**
- **无**。窗口内 `_init_driver`=0、`Service unavailable`=0、Appium PID `1871612/1871615` 未变；两次快照 200/ready + adb 两台 device。N2 无守护未复查，仍为运维风险。

**P3（观察 / 建议修 / 待 triage）**
- 聊天窗关闭兜底 W 对 ×15（24h；增量 0） / `sweep` W ×6（增量 1，22:12:51）：`chat_backfill` 锁内、用户消息/进房事件触发、间隔不规则、`press_back` attempt 1 自愈、`TB_IN_LOCK=0`；run43 已归类为事件驱动观察项。
- `_handle_occupied_seat`=10、`greet`=6、`close_button_1`=7、`react_to_page`=7、`_toggle`=6 等进房/座位/管理邀请/页面切换瞬态：每次单次事件或级联伴随，自愈；23:35–23:37 的 `_toggle`/空缺座位/抽屉/消息列表 W/E 为 Timer 级联恢复期症状。
- `play_mode_key` drift W ×2（23:28:08/48）自愈。
- `room_name_in_dialog`=23、`Online users count mismatch`=13 全 D 级。
- P4/AC-PROD 仍缺第 2 个整点；#589/#592 脚本化真机 AC-E2E 未做；N2/O16/O17/O15 沿用观察；遗留文件未动。

**已知修复保持**
- **#592（PR #593 / `e7017793`）**：145 对补漏锁配对平衡、锁内 TB=0；未见回退；脚本化 AC-E2E 仍未做。
- **#589**：24h 2 热力贡献 + 7 房主礼物全部单次处理，无重复；未见回退。
- **#587**：5 次真机样本正序（14–20s）；未回退。
- **#585 / #584（P4 歌单保护）**：11:00:40 拒绝无重试 W（run44 样本）；本窗无新增拒绝样本；AC-PROD ≥2 整点仍未完成。

### 6.2 明确「本轮不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| **Timer `stop→start` 积压补发风暴** | **本轮修复链（run46-fix）** | 可复现功能缺陷 + 505s 无房 + TB 增长（§7.1） |
| 聊天窗关闭兜底 W 对 ×15 / `sweep` ×6 | **不修（观察）** | 事件驱动、间隔不规则、每次自愈；run43 已归类 |
| `_handle_occupied_seat` / `greet` / `close_button_1` / `react_to_page` / `_toggle` 等瞬态 W/E | **不修（观察）** | 单次事件/级联伴随，无固定间隔；非周期 |
| `play_mode_key` drift W×2 | **不修（观察）** | `note_play_mode` 自愈；Timer 级联快速切歌单期间 |
| 2 次热力贡献 + 7 次房主礼物（24h） | **不修（正常样本）** | 均单次派发/处理/感谢；无重复 |
| 00:07:32 / 00:12:31 Traceback（早间 StaleElement） | **不修（观察）** | 早间控制台操作/页面切换瞬态；`TB_IN_LOCK=0`；非本轮新增（run45 全文件已含） |
| 23:37:38 `_perform_swipe` Traceback | **随 Timer 缺陷修复复审** | 级联/`!stop` 期间 UI 状态瞬态；不单独修，修复后观察是否复现 |
| P4/AC-PROD 第 2 个整点 | **不修（验证项）** | 需等待 Timer 重新运行后的下一个整点 + 其他用户占用歌单窗口 |
| #592/#589 脚本化 AC-E2E | **不修（验证项）** | 本窗 24h 有 2 个热力贡献样本可参考，但脚本化 E2E 未做 |
| N2 / O16 / O17 / O15 | **不修（观察）** | 本轮无 P2；可观测性/运维健壮性沿用观察 |
| P3 在线人数不一致 / run24 / `play_mode_key` 历史 I | **不修（保持）** | 全 D 级 / 历史记录 |
| `chat_2026-07-09_17-30-04.log`、`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt` | **不动（观察）** | 历史文件/未查看内容；按边界不清理 |

---

## 7. 修复链判定

### 7.1 判定：**进入修复链**

满足触发条件（任一）：**发现可复现的功能缺陷** ✓、**服务行为异常但进程健康** ✓、**24h 窗口内 Traceback 增长** ✓（24h TB=3、增量 TB=+1；全文件 5→6）；同时确认无周期性 WARNING、无 open issue、其余回归项无回退。具体证据：

1. **可复现功能缺陷（根因初判）**：
   - 代码：`src/ushareiplay/modules/timer/use_cases.py:68-82` `TimerUseCases.start()` —— 仅当 `not self._initialized` 时调用 `await self._load_timers()`（`_load_timers` 会跳过过期 repeat 定时器，见 `:176-202`）；`stop()`（`:84-94`）只设 `_running=False`、不清 `_timers` 也不重置 `_initialized`；`_skip_expired_repeat_timers()`（`:157-174`）只在 `resume()`（`:62-66`）里调用，`start()` 再次启动时**未调用**。`_timer_loop`（`:103-132`）对每个 `current_time >= timer.next_trigger` 的 timer 调用 `_trigger_timer`（`:134-155`），全部排队。
   - 生产证据（`UShareIPlay.log`）：
     - `11:00:10 [I]stop:94 - Timer manager stopped`（用户 `/timer stop`；`_initialized` 保持 True，`_timers` 中 keyword_12…timer_23 的 `next_trigger` 为 12:00–23:00）。
     - `23:26:01–23:26:02` 用户 `不约儿童~𝓨o🐏🐏` 发送 `timer` 命令 → `23:26:02 [I]start:82 - Timer manager started`。
     - `23:26:02–23:26:10` `_timer_loop:125 Triggering timer ...` 逐个触发 **18 个**：keyword_12、theme_noon、notice_12、keyword_13、theme_afternoon、radio_14、keyword_15、radio_16、radio_17、keyword_18、keyword_19、theme_home、fav_20、keyword_21、keyword_22、keyword_23_1、theme_sleep、timer_23（`_trigger_timer:140` 全部有对应 `Timer ... triggered` / `Timer message added to queue`，随后 scheduled for next day）。
     - 23:26:43–23:34:12 共 **11 次** `Playback started`（radio×3、favorites×1、playlist×7，requester=Timer），命令队列串行消费 8 分钟；23:26:03 `update:1023 检测到只有1人在派对中，准备重启派对...` → 23:26:08 `派对关闭成功` 后，事件处理/重建被队列阻塞，直到 23:34:17 `react_to_page` 才恢复 → 23:34:25 `派对关闭了` → 23:34:30 点击新建 → 23:34:33 `派对创建成功` → 23:35:00 `Room verified at room_id_event: FM15321640`；房间关闭 **505s**（23:26:08→23:34:33）。
     - 级联期间产生 23:27:45 `chat_room_title` W/E、23:27:55 `room_topic` W/E、23:27:55 `_flush_row title` W、23:28:08/48 `play_mode_key drift` W×2、23:29:56–23:30:35 `radar_song/radar_singer` W×4 + `radio` 重试 W×2、23:35:43–23:37:38 `_toggle`/座位面板/消息列表/滑屏 W/E（含 23:37:38 `_perform_swipe` Traceback）。
   - **本地复现（已执行）**：`/tmp/repro_timer_backlog.py`（不写入仓库，使用 `tests/fakes` FakeClock/InMemoryTimerRepository/RecordingTimerMessageSink；`FakeClock.sleep` 替换为让出事件循环且不推进时间）：
     ```text
     create_timer(key="k12", target_time="12:00", repeat=True) at 11:00
     start → stop → advance(12h) → start
     输出：messages: [{'content': '/keyword run 专注', 'nickname': 'Timer', 'sleep_exempt': True}]
           next_trigger: 2026-12-17 12:00:00
     ```
     过期重复定时器在第二次 `start` 后立即触发（预期修复后应 `messages: []` 且 `next_trigger` 为未来）。`resume()` 路径已有 `test_timer_manager_resume_skips_expired_repeat_timers` 覆盖，但 `start→stop→start` 路径无测试。
2. **服务行为异常但进程健康**：房间 505s 无房、队列被 Timer 级联占满，而进程 PID `2218109/2218132/2218136` 与 Appium `1871612/1871615` 两次快照未变、`Application stopped`=0。
3. **Traceback 增长**：24h TB=3（00:07:32、00:12:31、23:37:38），全文件 TB 5→6（增量 +1）；虽非周期性 WARNING，但属增长。
4. **无周期性 WARNING、无 open issue**：见 §2.3 与 §4；修复链范围聚焦上述 Timer 缺陷，不扩大到已裁定观察项。

### 7.2 修复范围与交接（供 `run46-fix` 子节点）

- **缺陷**：Timer 管理器 `stop()` 后再 `start()` 时不跳过已过期的重复定时器，`_timer_loop` 首轮把当日所有过期 repeat 定时器一次性入队，形成 8 分钟命令级联并阻塞房间重建/事件处理。
- **涉及文件（根因初判）**：
  - `src/ushareiplay/modules/timer/use_cases.py:68-82`（`start`）、`:62-66`（`resume` 对照）、`:157-174`（`_skip_expired_repeat_timers`）、`:103-132`（`_timer_loop`）。
  - 测试：`tests/test_timer_use_cases.py` / `tests/test_timer_pause.py`（新增 `start→stop→advance→start` 回归用例；参照 `test_timer_manager_resume_skips_expired_repeat_timers` 与 `test_load_reschedules_expired_repeat_timers_but_not_one_shots`）。
- **修复方向（最小）**：让 `start()` 在启动 `_timer_loop` 前对已加载的过期重复定时器执行与 `resume()`/`_load_timers()` 相同的跳过/改期（例如在 `_initialized` 为 True 的重启路径调用 `await self._skip_expired_repeat_timers()`，或无条件调用并保留一次性定时器语义）；不改变 `resume`/`reload`/一次性定时器的既有行为。
- **验证要求**：新增回归测试先红灯后绿灯；运行 `tests/test_timer_use_cases.py`、`tests/test_timer_pause.py` 及与 timer/runtime loop 相关测试；全量 `pytest` 通过；ruff 按仓库约定执行（本机 `uvx --python 3.13 --isolated ruff`）。不修改远端、不部署、不合并、不推送；产出 `docs/patrol/run46-fix-report.md` 记录修复内容/测试结果/残余风险。
- **交接文件**：`/tmp/orca-run46/fix-handoff.md` 记录完整缺陷描述、日志证据、根因初判与修复方向；`/tmp/orca-run46/accept-handoff.md` 记录巡检结论与归档交接。

### 7.3 不进入修复链的部分

- P4/AC-PROD 第 2 整点、#592/#589 脚本化 AC-E2E：验证项，继续观察。
- 聊天窗兜底 W 对/`sweep`、进房/座位/管理邀请瞬态 W/E、`play_mode_key` drift：已归类事件驱动观察项，不修。
- N2/O16/O17/O15、遗留文件：沿用观察。

---

## 8. 未验证 / 疑点与下一轮关注点

| 项 | run45 状态 | run46 状态 | 说明 |
|---|---|---|---|
| #592 脚本化生产 E2E | 【未验证】 | **仍未做脚本化 E2E** | 24h 补漏 145 对平衡、锁内 TB=0；增量 21 对；无锁内 TB |
| #589 真机复测（AC-E2E） | 【未验证】 | **仍未做脚本化 E2E；24h 有 2 个热力贡献样本（IFF +4995、𝐎𝐫𝐞𝐨 +1314）+ 7 房主礼物均单次无重复** | 增量 0 热力贡献；继续收集大额热力样本 |
| P4 / AC-PROD（#585 修复） | 【命中 1 整点；≥2 未完成】 | **仍只 1 整点（11:00:40，run44）；增量 0 命中；≥2 仍未完成** | 11:00:10 用户 `/timer stop` 后 23:26 才重启；00:00:50 playlist 成功无拒绝 |
| skip 守护拒绝重试 W | 【生产首次观测 1 次】 | **24h 1 次（13:59:50，run44 已见）；增量 0** | `retrying (`=3（lyrics/skip/radio），均单次已知分支 |
| 聊天窗关闭兜底 W 对趋势 | 【run43 19 对 → run44 0 对 → run45 6 对】 | **增量 0 对；24h 累计 15 对 + sweep 6 次** | 均 ≤18:02:29；事件驱动自愈 |
| P2 完整诊断段 | 【窗口内无 P2】 | **窗口内无 P2** | `_init_driver`=0、`Service unavailable`=0；`retry in`=2 为标题/话题重试 |
| `:next` 同批重复执行 | 【未复现】 | **5 次样本均单次正序** | 14–20s；增量 0 |
| soak：真机 `/skip` 输入→入队 <30s | 【本窗 0 次】 | **24h chat `skip`=3（20:07 前），增量 0** | 未做定时测量 |
| soak：取消/让位后 chat.log 无对应落库 | 【仍未验证】 | **仍未验证** | `cancelled by administrative`=0 |
| N2 / O16 / O17 / O15 等遗留观察项 | 【未复查（沿用）】 | **仍未复查（沿用）** | systemd/crontab、`~/.appium`/journal、`appium.sh` 内容；本窗无 P2/无 Ctrl+C 停止 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt` | 【存在】 | **三者均仍在** | 131 B `12-15_02:25`、131 B `12-14_10:19`、56747 B `09-28_17:14`；未查看、未清理 |
| 旧聊天日志 `chat_2026-07-09_17-30-04.log` | 【推断：更早年份历史】 | **判定维持【推断】** | 27,433,023 B / mtime `07-09 17:30`；仍排除出窗口 |
| 24h 可用性口径 | 【窗口 100.00%；滚动 99.87%】 | **进程可用性 100.00%；业务房间缺失 505s；暂停 617s** | 无进程停机/重启；`!stop` 为控制台暂停 |
| 段外复检窗口 | （见 §2.5） | **主日志 +57（W/E/TB=0）；chat +0** | 至 00:19:07 |
| **Timer 重启积压缺陷** | — | **复现成立；待 run46-fix 修复** | 见 §7.1；根因 `TimerUseCases.start` |

**下一轮关注点**：
1. 核实 `run46-fix` 修复与回归用例；验证下次 `/timer stop` → 长间隔 → `/timer start` 不再级联（仅触发到期/不触发过期积压）。
2. AC-PROD 第 2 个整点（Timer 现运行中；关注下个整点且存在其他用户播放歌单时的拒绝样本）。
3. 房间重建/事件队列在 Timer 修复后是否恢复正常时序（23:26 类事件不再拖 8 分钟）。
4. Traceback 趋势（00:07/00:12/23:37 三条是否复现；尤其 23:37:38 `_perform_swipe`）。
5. `play_mode_key` drift W 是否再发（当前 2 次自愈）；`Online users count mismatch`/`room_name_in_dialog` D 级计数。
6. 遗留观察项 N2/O16/O17/O15、`logs/160` 等不清理、旧 chat 排除口径维持。
7. 运行中 `!stop` 控制台暂停的来源/影响（4 段 617s）在下一轮继续观察（非本轮动作）。

---

## 9. 本轮量化总结（一句话）

- **远端**：健康（`e7017793` / #593，Appium 200/ready，adb 两台 device，SharePlay PID `2218109/2218132/2218136` 与 Appium `1871612/1871615` 两次快照未变；首轮快照 `00:07:46`，复检 `00:14:13` 间隔 6m27s；主日志 865416→870949 B）。**本轮未做恢复**；远端 HEAD 落后本地 `origin/main`（`b0458ed`）17 个 docs 提交（`src/` 无差异）。
- **24h 窗口**（00:00:00→00:07:46）：n=8240（D=3668 / I=4327 / W=117 / E=14 / C=114 / TB=3）；增量窗口（20:07:13→00:07:46）：n=1890（D=737 / I=1074 / W=47 / E=8 / C=24 / TB=1）；无周期性 WARNING；n≥2 签名 21 个均为事件驱动。
- **关键缺陷**：Timer `stop→start` 过期重复定时器积压风暴（18 个定时器一次触发、11 次 Playback started、房间 505s 无房、1 条新 TB）；**进入修复链**。
- **回归**：#592/#593 24h 补漏 145 对平衡、锁内 TB=0；#589 24h 2 热力贡献 + 7 房主礼物均单次无重复；#587 5 次样本正序（14–20s）；P4/AC-PROD 仅 11:00:40 一个整点拒绝（run44 已记录），仍缺第 2 整点；skip 重试 W 1 次（13:59:50，已知遗留）。
- **issue**：两个 open 查询均 `[]`，无 issue 可纳入、未改/未关/未开 issue。
- **报告绝对路径**：
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run46-health-report.md`
  - `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run46-patrol-report.md`

---

## 10. 本轮执行过的远端命令清单（巡检分析部分；快照/展示命令见健康报告 §4）

```text
逐条命令均经 herdr --machine ushare-play-103 pane run w1:p9 / w1:pA 执行（读取用 pane read --source recent-unwrapped）：
  pane run w1:pA "sed -n '1,80p' /tmp/run45_analyze.py"
  pane run w1:pA "grep -nE 'WIN_|datetime\\(|BUILD|build' /tmp/run45_analyze.py | head -40"
  pane run w1:pA "sed -e 's/WIN_END = datetime(2026, 12, 16, 20, 7, 13)/WIN_END = datetime(2026, 12, 17, 0, 7, 46)/' -e 's/WIN_START = datetime(2026, 12, 16, 15, 6, 51)/WIN_START = datetime(2026, 12, 16, 0, 0, 0)/' /tmp/run45_analyze.py > /tmp/run46_analyze.py && python3 /tmp/run46_analyze.py > /tmp/run46_an.out 2>&1 && echo DONE46_AN"
  pane run w1:pA "wc -l /tmp/run46_an.out && grep -n '^=== ' /tmp/run46_an.out"
  pane run w1:pA "sed -n '1,20p;565,760p' /tmp/run46_an.out"
  pane run w1:pA "sed -n '749,940p' /tmp/run46_an.out"
  pane run w1:pA "sed -n '938,1100p' /tmp/run46_an.out"
  pane run w1:pA "sed -n '1100,1271p' /tmp/run46_an.out"
  pane run w1:pA "sed -e 's/WIN_END = datetime(2026, 12, 16, 20, 7, 13)/WIN_END = datetime(2026, 12, 17, 0, 7, 46)/' -e 's/WIN_START = datetime(2026, 12, 16, 15, 6, 51)/WIN_START = datetime(2026, 12, 16, 20, 7, 13)/' /tmp/run45_analyze.py > /tmp/run46_inc.py && python3 /tmp/run46_inc.py > /tmp/run46_inc.out 2>&1 && echo DONE46_INC"
  pane run w1:pA "wc -l /tmp/run46_inc.out && grep -n '^=== ' /tmp/run46_inc.out"
  pane run w1:pA "sed -n '571,760p' /tmp/run46_inc.out"
  pane run w1:pA "grep -nE '^12-16 22:0[0-9]' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40"
  pane run w1:pA "sed -n '7982,8120p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "grep -nE '^12-16 23:(2[4-9]|3[0-9]|4[0-9]|5[0-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -30"
  pane run w1:pA "sed -n '8496,8650p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "awk '/^12-16 23:(29|3[0-9]|4[0-9]|5[0-9])/ && /\\[(I|C|W|E)\\]/' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE 'send_playing_message|wait_for_element|Found |Silent command' | head -230"
  pane run w1:pA "grep -nE '准备重启派对|_console_input|pause|resume|Driver reinitialized|派对关闭成功|派对创建成功' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E '^([0-9]+):12-16 (2[0-3]|00)'"
  pane run w1:pA "sed -n '9125,9165p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "sed -n '9080,9125p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "awk '/^12-16 23:(42-...)/'（23:42–23:59 非 D 事件提取）"
  pane run w1:pA "grep -nE 'rejected by song protection|Timer manager|timer_loop|_trigger_timer:140|Command .timer| command:timer' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E '^([0-9]+):12-1[67]' | head -120"
  pane run w1:pA "sed -n '5058,5130p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
  pane run w1:pA "grep -nE 'play_mode_key|Online users count mismatch|room_name_in_dialog|Proactive|title_after|Auto-restart|自动重启' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E '^([0-9]+):12-1[67]' | head -90"
  pane run w1:pA "grep -nE '^12-16 23:3[5-7]:.*(ui_lock|chat_backfill|_toggle|message_list|send_message:161|wait_for_element)' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -60"
  pane run w1:pA "awk '/^12-17 00:0/ && /\\[(I|C|W|E)\\]/' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE 'wait_for_element|Found |Silent command' | head -110"
  pane run w1:pA "python3 /tmp/run42_check2.py > /tmp/run46_check2.out 2>&1 && echo DONE46_CHECK2"
  pane run w1:pA "cat /tmp/run46_check2.out"
  pane run w1:pA "sed -n '1,120p' /tmp/run42_check2.py"
  pane run w1:pA "ls -l /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/\\[W\\]' '/home/tony/github.com/forchain/logs/温莉搜索结果.txt' /home/tony/github.com/forchain/logs/chat_2026-07-09_17-30-04.log 2>&1"
  pane run w1:pA "sed 's/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/WIN_END = datetime(2026, 12, 17, 0, 7, 46)/' /tmp/run43_outside.py > /tmp/run46_outside.py && python3 /tmp/run46_outside.py > /tmp/run46_outside.out 2>&1 && echo DONE46_OUTSIDE"
  pane run w1:pA "cat /tmp/run46_outside.out"
```

- 本轮远端 `/tmp/run46_*` 之外未新增/删除任何文件；未改远端源码、未提交、未清理日志。
- **本地复现（非远端、写 /tmp、不入库）**：`.venv/bin/python /tmp/repro_timer_backlog.py` → `messages: [{'content': '/keyword run 专注', ...}]`、`next_trigger: 2026-12-17 12:00:00`（Timer stop→start 积压复现；见 §7.1）。
- 说明：`/tmp/run46_analyze.py` 基于 run45 分析脚本以 `sed` 替换 `WIN_END`/`WIN_START`；`/tmp/run46_inc.py` 同源替换为增量窗口；`/tmp/run46_check2.out` 由 run42 `check2.py` 原样运行；`/tmp/run46_outside.py`/`run46_outside.out` 由 run43 outside 脚本替换 `WIN_END` 产出。

---

## 11. 强制纪律遵守声明（巡检主控，逐条）

1. **herdr-only**：远端访问全部通过 `herdr --machine ushare-play-103 pane list|read|run`；未 ssh/scp/rsync/attach/focus/server stop。
2. **远端只读**：未改远端源码；未执行 `git reset/checkout/stash/clean/pull`；未删改日志；未提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样。
3. **base64/sed 脚本在远端 `/tmp` 执行；不用 `;` 串联命令；长分析放 `w1:pA`**：复用既有只读脚本与 `sed` 副本；未用 `;` 串联命令。
4. **注入前确认提示符**：每次注入前 `pane read --source recent-unwrapped` 确认 `w1:p9`/`w1:pA` 停在 shell 提示符；只向 idle shell 注入。
5. **面板分工**：按 `pane list` 实测；只向 `w1:p9` 与 `w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。
6. **静默前缀 `/`**：本轮未向运行中的服务投递任何命令（既未用 `/` 也未用 `:`），未写 `.agent/commands`。
7. **不清理**：未清理远端 `/tmp` 历史文件；未删 `logs/` 文件；未动 `160`/`\[W\]`/`温莉搜索结果.txt`/旧 chat 等遗留物。
8. **本地仅新增两份报告**：`docs/patrol/run46-health-report.md`、`docs/patrol/run46-patrol-report.md`；未 `git add/commit/push`、未建 PR、未合并、未部署。
