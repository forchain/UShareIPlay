# run50 巡检第一步：远端健康检查（两次快照均健康，本轮未做恢复）

- 主控 task：`task_e5184b922a10`；dispatch：`ctx_fc8e9149a659`；run：`run_c7f88082f1f7`；轮次：run50（2026-12-17 20:0x CST）。
- 时间基准：远端首轮快照 `2026-12-17 20:05:28 CST` → 正式复检快照 `2026-12-17 20:10:36 CST`（间隔 **5m08s**，满足 ≥5 分钟）。中途另于 `20:08:22` 加采一次（见 §2.2 注）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`0b4dc2f96ad593790a51e67331b5cb5042ff0d86`**（#594 squash 提交 `fix(timer): 重启动跳过过期重复定时器积压 (#594)`），与任务书基线一致。
- 本地 `HEAD` = `origin/main` = **`4a9c91068f53823c156e54ad4062355dcebabefa`**（`docs: 归档 run49 部署与收尾清理报告`）；远端 HEAD `0b4dc2f` 是本地 `origin/main` 的祖先，远端落后 **9** 个 `docs:` 归档提交；`git diff --name-only 0b4dc2f...origin/main -- src/ tests/ config/ run.sh appium.sh` 为空，无产品代码差异。
- **本轮未执行任何恢复动作**：首轮 `20:05:28`、中途 `20:08:22` 与正式复检 `20:10:36` 均健康，按「服务健康时不得为动作而动作」保持原样（未重启、未 kill、未注入 `w1:p1`/`w1:pB`、未向服务投递命令）。自 12-17 08:02 外部恢复后服务已连续运行约 12h08m（当前 PID 未变）；巡检窗口内无新停机。
- 24h 日志窗口（`12-16 20:05:28 → 12-17 20:05:28`）内仍包含 12-17 `05:48:58–08:02:38` 的 8020s 停机事故（run48 已记录、08:02 外部恢复），详见 [run50-patrol-report.md](./run50-patrol-report.md) §2.4。
- 本轮 24h 日志复核、回归复核、issue 巡检与修复链判定见 [run50-patrol-report.md](./run50-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run50_*` 只读脚本/输出；三次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、`/tmp/run49_analyze.py`、`/tmp/run49_inc.py`、`/tmp/run49_check2.py`、`/tmp/run49_outside.py`、`/tmp/run49_lock.py`，以 base64 上传 `/tmp/run50_mk.sh` 生成 `/tmp/run50_*` 副本；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。每次注入前确认 `w1:p9`/`w1:pA` 停在提示符；只向 idle shell 注入；`w1:pB`/`w1:p1` 未做任何注入或只读触碰。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 日志 | **遵守**。未删除/改名/截断任何日志或历史文件；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、`chat_2026-07-09_17-30-04.log` 实测仍在（§2.3）；未清理 `/tmp/run42_*`–`run49_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run50-*.md`；不改产品代码；不 `git add/commit/push` | **遵守**。仅新增 `docs/patrol/run50-health-report.md`、`docs/patrol/run50-patrol-report.md`；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务当前是否正常 | **是（巡检时刻健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，三次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-17 08:02:24/25` 运行；主日志两次官方快照 mtime/size 推进（快照1：`20:05:13` / 433540 B → 快照2：`20:09:30` / 433791 B，**+251 B**，`I 2362→2364`；`W=45 / E=5 / C=62 / TB=1` 未变）。 |
| 巡检窗口内是否发生停机 | **否（20:05:28–20:10:36 无停机、无重启）** | 三次快照 PID `2670451/2670481/2670484` 与 Appium `2670287/2670290` 一致；当前 `UShareIPlay.log` `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；2026-12-17 08:02:38 起连续运行约 12h08m。 |
| 24h 窗口内是否发生停机 | **是（沿用既有记录）：05:48:58–08:02:38 共 8020s（~2h13m40s），08:02 外部恢复** | 属 run48 已记录事故，发生在 12-17 05:48:58（`UShareIPlay_2026-12-17_05-48-58.log` 末条 `Application stopped`）→ 08:02:38 新段首条；本 24h 窗口（`12-16 20:05:28 → 12-17 20:05:28`）仍包含该事件；增量窗口（`15:05:50 → 20:05:28`）内无停机。 |
| 本轮是否触发恢复 | **否（本轮未做恢复）** | 巡检首轮、中途与复检均健康；未执行 `./appium.sh`、`./run.sh`、kill 或任何注入；三次快照 PID 与启动时间完全一致（§2）。 |
| Appium | **健康（08:02:04 起的新进程）** | `2670287 /bin/bash ./appium.sh`、`2670290 node /usr/local/bin/appium …`，起于 `Thu Dec 17 08:02:04 2026`；`/status` 三次均 200/ready（build 2.13.1）。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（#594 / `0b4dc2f`，08:02 外部重启实例）** | `2670451 bash ./run.sh`（`Thu Dec 17 08:02:24 2026`）、`2670481 uv run ushareiplay`（`08:02:25`）、`2670484 .venv/bin/python3 …/bin/ushareiplay`（`08:02:25`）；三次快照一致。 |
| 日志心跳 | **活跃** | 快照1 `logs/UShareIPlay.log` mtime=`20:05:13`、size=433540 → 快照2 mtime=`20:09:30`、size=433791（**+251 B**，`I 2362→2364`）；段外（>20:05:28）2 条主日志 I + 1 条 chat I，无 W/E/TB（§2.2）。`chat.log` 34021→34187 B（+166 B，mtime 20:03→20:08）。 |
| 远端代码版本 | **`0b4dc2f`（#594 / run46 Timer 修复）** | `git rev-parse HEAD` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`；`git status --short` 三次一致（§2）。与本地 `origin/main`（`4a9c910`）相差 9 个 `docs:` 归档提交，无代码差异。 |
| 当前 run 存活 | **当前运行段自 08:02:38 起运行，当前文件 `Application stopped`=0** | 当前文件级别计数：快照1 `D=2079 / I=2362 / W=45 / E=5 / C=62 / Traceback=1`；快照2 `D=2079 / I=2364 / W=45 / E=5 / C=62 / Traceback=1`。`_init_driver`=0、`Service unavailable`=0、`Timer manager stopped`=0。 |
| 房间状态 | **当前房间 `FM15321640`；09:02 单人满 60 分钟自动重启为既有配置行为，10:04 后无再次重启** | `Room verified at startup: FM15321640`（08:02:39）；09:02:40 自动重启 → 09:03:24 `Room verified at room_id_event: FM15321640`；10:04–20:10 无 `准备重启派对`/`派对关闭成功`/`派对创建成功` 新记录，`Room verified` 无新增。 |
| Timer 生产运行 | **09:00–20:00 每个整点均单次触发** | 当前段 `Loaded 33 timers` 仅 08:02:38 1 次、`Timer manager started` 1 次；17 条 `Triggering timer` 全部落在 09:00–20:00 整点、每个 timer 1 次；无 `Timer manager stopped`、无 `command:timer`、无积压（patrol §3.1）。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run50_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**两次官方快照（20:05:28 / 20:10:36，间隔 5m08s；中途 20:08:22 加采）远端均健康——`0b4dc2f`（#594）由 `12-17 08:02:04`（Appium）/`08:02:24-25`（SharePlay 三件套）启动的同一组进程（PID `2670287/2670290/2670451/2670481/2670484`）运行，Appium 200/ready、adb 两台 device、PID/启动时间/HEAD 未变、主日志 433540→433791 B（+251 B，2 条 I）持续推进、新增 W/E/TB=0；本轮未做恢复、未改远端；24h 窗口仍含先前 05:48:58–08:02:38 的 8020s 停机（08:02 外部恢复，run48 已记录）。**

---

## 1. 面板清单（`pane list`，2026-12-17 20:05 CST 实测）

| 面板 | 标题 / 用途（实测） | cwd | 本轮是否注入 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否（未注入；健康无需重启） |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused） | `/home/tony/github.com/forchain/UShareIPlay` | 否（未注入；健康无需重启） |
| `w1:p9` | 仓库 shell（三次健康快照在此执行） | `/home/tony/github.com/forchain/UShareIPlay` | 是（仅只读快照脚本 3 次） |
| `w1:pA` | logs shell（分析/展示命令在此执行） | `/home/tony/github.com/forchain/logs` | 是（仅只读分析/展示命令） |
| `w1:p5` / `w1:pC` | logs shell（备用；`w1:pC` scroll offset 在底部） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否（未触碰） |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否（未触碰） |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 否（未触碰） |

---

## 2. 当前健康快照（首轮 `20:05:28` / 复检 `20:10:36` CST）

### 2.1 首轮快照（`20:05:28 CST`，`w1:p9`，`/tmp/run50_snap1.out` 节选）

```text
=== DATE ===
Thu Dec 17 08:05:28 PM CST 2026
=== HEAD ===
0b4dc2f96ad593790a51e67331b5cb5042ff0d86
main
0b4dc2f9 fix(timer): 重启动跳过过期重复定时器积压 (#594)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
2670287 4183306 Thu Dec 17 08:02:04 2026 /bin/bash ./appium.sh
2670290 2670287 Thu Dec 17 08:02:04 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2670451 4183315 Thu Dec 17 08:02:24 2026 bash ./run.sh
2670481 2670451 Thu Dec 17 08:02:25 2026 uv run ushareiplay
2670484 2670481 Thu Dec 17 08:02:25 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=433540 mtime=2026-12-17 20:05:13.765512493 +0800
=== MAIN LOG LEVEL COUNTS ===
D=2079
I=2362
W=45
E=5
C=62
Traceback=1
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
```

主日志末段（20:03–20:05）：20:03:23 用户路易.索罗斯离开（在线列表 3 人）；20:03:30–47 房间标题更新为 `O Station`（`ensure_closed` 走 close_drawer 正常关闭房间信息窗）；20:03:51 `Entered message (attempt 1): 标题已更新为: O Station`；20:03:57 Own message skipped；20:05:13 `send_playing_message` 心跳。均为正常业务 I/D。

### 2.2 复检快照（`20:10:36 CST`，距首轮 **5m08s**，`w1:p9`，`/tmp/run50_snap3.out` 节选）

```text
=== DATE ===
Thu Dec 17 08:10:36 PM CST 2026
=== HEAD ===
0b4dc2f96ad593790a51e67331b5cb5042ff0d86
main
0b4dc2f9 fix(timer): 重启动跳过过期重复定时器积压 (#594)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCS ===
2670287 4183306 Thu Dec 17 08:02:04 2026 /bin/bash ./appium.sh
2670290 2670287 Thu Dec 17 08:02:04 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2670451 4183315 Thu Dec 17 08:02:24 2026 bash ./run.sh
2670481 2670451 Thu Dec 17 08:02:25 2026 uv run ushareiplay
2670484 2670481 Thu Dec 17 08:02:25 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=433791 mtime=2026-12-17 20:09:30.353555334 +0800
=== MAIN LOG LEVEL COUNTS ===
D=2079
I=2364
W=45
E=5
C=62
Traceback=1
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
```

主日志新增末段（20:05:13 之后，`/tmp/run50_outside.out` 段外分析 `> 20:05:28`）：

```text
=== OUT UShareIPlay.log total=2 D=0 I=2 W=0 E=0 C=0 TB=0 first=12-17 20:09:30 last=12-17 20:09:30 ===
  12-17 20:09:30 [I] _is_old_song:356 - Accepting old song for whitelisted artist: 天生不是情造 王菲 如风 (AUTUMN VERSION)
  12-17 20:09:30 [I] send_playing_message:123 - Hidden "天生不是情造 - 王菲 • 如风 (AUTUMN VERSION) 1993-11-01"
=== OUT chat.log total=1 D=0 I=1 W=0 E=0 C=0 TB=0 first=12-17 20:08:23 last=12-17 20:08:23 ===
  12-17 20:08:23 [I] 哇塞，恭喜“。”在Soul星游乐场抽中价值52000Soul币的幸运大奖-雪国列车，解锁一枚幸运勋章！
```

- **心跳判断**：快照1 size=433540 / mtime=`20:05:13`；复检 size=433791 / mtime=`20:09:30`（**+251 B**，`I 2362→2364`，`D=2079 / W=45 / E=5 / C=62 / TB=1` 均未变）。`chat.log` 34021 B / mtime 20:03 → 34187 B / mtime 20:08（+166 B，+1 条 I）。段外新增主日志 2 条 I、chat 1 条 I，**无 W/E/C/TB**。
- 三次快照 PID（`2670287/2670290/2670451/2670481/2670484`）、启动时间（`12-17 08:02:04` / `08:02:24-25`）、HEAD（`0b4dc2f`）、`git status --short` 与 Appium/adb 结果完全一致；当前文件 `logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）、`Application stopped`=0。
- 注（中途加采）：`/tmp/run50_snap2.out` 于 `20:08:22 CST` 采集，当时 size=433540、mtime=`20:05:13`、`D=2079 / I=2362 / W=45 / E=5 / C=62 / TB=1`——20:05:13–20:09:30 之间为低活跃间隙（心跳/旧歌播放间隙约 4m17s），并非停机：随后 20:09:30 恢复 2 条 I，且 PID/Appium/adb 全程一致。

### 2.3 心跳与未改动对象确认

| 检查 | 证据 |
|---|---|
| 主日志持续推进 | mtime `20:05:13` → `20:09:30`；size `433540` → `433791`（+251 B，+2 I）；段外至 20:10:36 无 W/E/C/TB。 |
| 当前运行段未重启（巡检期间及 08:02 以来） | 三次快照 PID 与启动时间一致；当前 `UShareIPlay.log` `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；`_init_driver`=0、`Service unavailable`=0、`Timer manager stopped`=0。 |
| 既有 05:48:58–08:02:38 停机（巡检前） | `UShareIPlay_2026-12-17_05-48-58.log` 末条 `05:48:58 Application stopped`；当前段首条 `08:02:38 logger 设置完成`；GAP 8020s；详见 patrol §2.4（run48 已记录，08:02 外部恢复）。 |
| Timer 当前运行段 | 当前 `UShareIPlay.log`：`Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started` 均仅 08:02:38 各 1 次；`Triggering timer` 共 17 条（09:00–20:00 每个 timer 单次）；无 `Timer manager stopped`/`command:timer`。 |
| 遗留物原样 | `logs/160` 131 B `Dec 15 02:25`、`logs/\[W\]` 131 B `Dec 14 10:19`、`温莉搜索结果.txt` 56747 B `Sep 28 17:14`、`chat_2026-07-09_17-30-04.log` 27,433,023 B `Jul 9 17:30` 均仍在（`ls -l` 实测），未删改。 |
| 远端工作树 | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 三次一致；未清理、未提交。 |
| 日志文件轮转 | 12-17 05:48 之后无新轮转文件：`UShareIPlay.log`（当前，433540→433791 B）与 `chat.log`（34021→34187 B）持续追加；`UShareIPlay_2026-12-17_05-48-58.log`（151756 B）等历史文件大小未变。 |

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `20:05:28`、中途 `20:08:22` 与复检 `20:10:36` 均满足：Appium `/status` 200 且 `ready:true`；adb 两台 `device`；SharePlay 三件套进程齐全；主日志继续出新行且 W/E/TB 未增。
- 三次快照进程 PID `2670451/2670481/2670484`（启动 `12-17 08:02:24/25`）与 Appium `2670287/2670290`（`08:02:04`）完全一致，且 HEAD 未变，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未向 `w1:p1`/`w1:pB` 注入。
- 24h 窗口内的 05:48:58–08:02:38 停机发生在巡检开始（20:05:28）之前，且 08:02 已由外部恢复；巡检时刻服务健康，按「服务健康时不得为动作而动作」保持原样。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 12
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 12
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run43_snap.sh"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /tmp/run48_* /tmp/run49_* 2>/dev/null"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run50_snap1.out 2>&1 && echo DONE50_SNAP1"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run49_mk.sh && echo ---LOCK--- && cat /tmp/run49_lock.py && echo ---OUTSIDE--- && cat /tmp/run49_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "ls -lt /home/tony/github.com/forchain/logs/ | head -30"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'WIN_|BUILD|FILES|files =|build_of|UShareIPlay_2026|2026-12-1' /tmp/run49_analyze.py | head -60"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,130p' /tmp/run49_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '130,360p' /tmp/run49_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'WIN_END =|WIN_START =' /tmp/run49_inc.py /tmp/run49_check2.py /tmp/run49_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run49_check2.py"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_snap1.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run50_mk.sh> | base64 -d > /tmp/run50_mk.sh && bash /tmp/run50_mk.sh > /tmp/run50_mk.out 2>&1 && echo DONE50_MK"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_mk.out && echo ==AN== && grep -nE '^=== |^WIN_|^PARSED-MAIN|^(#594|TOTAL|CHAT_TOTAL|chat)' /tmp/run50_an.out | head -60"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_lock.out && echo ==INC== && grep -nE '^=== ' /tmp/run50_inc.out && echo ==OUT== && grep -nE '^=== ' /tmp/run50_outside.out && cat /tmp/run50_outside.out | head -40"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^=== |^WIN_|^PARSED-MAIN|^(#594|TOTAL|CHAT_TOTAL|chat)' /tmp/run50_an.out | head -70"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '574,620p' /tmp/run50_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '613,745p' /tmp/run50_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^=== ' /tmp/run50_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '744,810p' /tmp/run50_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '575,721p' /tmp/run50_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '807,1101p' /tmp/run50_an.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-17 (15:17:3[0-9]|15:21:1[5-9]|15:31:5[0-9]|15:41:4[0-9]|15:53:1[0-9]|16:13:3[0-9])|15:19:52|17:00:17|18:12:3[0-9]' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '3190,3215p;3445,3475p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-17 (15:53:1[0-9]|16:13:2[0-9]|16:13:3[0-9]|17:00:1[0-9]|18:12:[23][0-9])' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -60"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '4236,4275p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '3088,3112p;3925,3945p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '810,826p' /tmp/run50_an.out && grep -n 'retrying (' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log | head -5 && grep -nE 'Triggering timer|Timer .* triggered|Loaded [0-9]+ timers|Timer manager (started|stopped)|command:timer|功能已经在运行中' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -60"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run50_snap2.out 2>&1 && echo DONE50_SNAP2"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_snap2.out | grep -vE '^12-14|^12-15|^total|^drwx' | head -70"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -c 'rejected by song protection' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log /home/tony/github.com/forchain/logs/UShareIPlay.log && grep -c 'Heat contribution received' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/\[W\]' '/home/tony/github.com/forchain/logs/温莉搜索结果.txt' /home/tony/github.com/forchain/logs/chat_2026-07-09_17-30-04.log && grep -c '_init_driver' /home/tony/github.com/forchain/logs/UShareIPlay.log && grep -c 'Service unavailable' /home/tony/github.com/forchain/logs/UShareIPlay.log && grep -c 'Triggering timer' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -c 'Service unavailable' /home/tony/github.com/forchain/logs/UShareIPlay.log || true"
herdr --machine ushare-play-103 pane run w1:pA "grep -c 'Triggering timer' /home/tony/github.com/forchain/logs/UShareIPlay.log || true"
herdr --machine ushare-play-103 pane run w1:pA "grep -c 'Timer manager stopped' /home/tony/github.com/forchain/logs/UShareIPlay.log || true"
herdr --machine ushare-play-103 pane run w1:pA "date && ls -l /tmp/run50_* 2>/dev/null"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run50_snap3.out 2>&1 && echo DONE50_SNAP3"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run50_snap3.out | grep -vE '^12-14|^12-15|^total|^drwx' | head -80"
herdr --machine ushare-play-103 pane run w1:pA "tail -60 /tmp/run50_snap3.out"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run50_outside.py > /tmp/run50_outside.out 2>&1 && cat /tmp/run50_outside.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -c '^SIG n=' /tmp/run50_an.out && grep -c '^N1|' /tmp/run50_an.out && grep -n 'rejected by song protection' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log && grep -n 'Heat contribution received' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -c 'N1|' /tmp/run50_an.out || true"
herdr --machine ushare-play-103 pane run w1:pA "grep -n 'rejected by song protection' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log || true"
herdr --machine ushare-play-103 pane run w1:pA "grep -n 'Heat contribution received' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log || true"
```

- 说明：两条展示命令里 `echo ==AN==` / `echo ==INC==` 在远端 zsh 下把 `==…==` 当成了 `=cmd` 路径展开报 `not found`（命令本身无副作用，随后用带引号的等价命令重跑并读到全部输出）。
- 远端 `/tmp` 只读辅助文件（本轮新增）：`run50_mk.sh`、`run50_mk.out`、`run50_analyze.py`、`run50_inc.py`、`run50_check2.py`、`run50_outside.py`、`run50_lock.py`、`run50_an.out`、`run50_inc.out`、`run50_check2.out`、`run50_outside.out`、`run50_lock.out`、`run50_snap1.out`、`run50_snap2.out`、`run50_snap3.out`；日志原始上下文读取使用 `sed`/`grep`/`ls` 只读命令（见 patrol §10）。未删除任何历史 `/tmp` 文件。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 巡检时刻 Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 20:05:28 / 20:08:22 / 20:10:36 三次快照原始输出（`/tmp/run50_snap1.out`、`run50_snap2.out`、`run50_snap3.out`）；`pane list` 实测（§1）。 |
| 当前构建 #594（08:02:38 起）运行正常、巡检期间无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；三次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次官方快照间隔 ≥5 分钟且心跳已证实 | 【已证实】 | 首轮 20:05:28 → 复检 20:10:36（5m08s）；size 433540 → 433791 B（+251 B）；mtime 20:05:13 → 20:09:30（§2.2）。 |
| 24h 内 05:48:58–08:02:38 停机 8020s，08:02 外部恢复（沿用 run48 记录） | 【已证实（日志边界/PID/启动时间）；恢复操作执行者未验证（沿用 run48 推断为人工外部操作）】 | 前段末条 `05:48:58 Application stopped`，后段首条 `08:02:38`；GAP 8020s；当前三件套 PID 起于 08:02:24/25；无本轮注入记录（patrol §2.4）。 |
| 本轮未做服务恢复 | 【已证实】 | 三次快照均健康；巡检期间未执行任何启动/停止/重启/注入命令；PID/启动时间不变（§3）。 |
| 房间 `FM15321640` | 【已证实】 | `Room verified at startup: FM15321640`（08:02:39）；09:02 配置化单人满 60 分钟自动重启后 09:03:24 再次验证；10:04–20:10 无新房间事件（patrol §3.5）。 |
| 远端 HEAD（`0b4dc2f`）与本地 `origin/main`（`4a9c910`）不一致 | 【已证实】 | 远端落后 9 个 `docs:` 归档提交；`src tests config run.sh appium.sh` 无差异；`0b4dc2f` 是本地 `origin/main` 的祖先，远端代码与 #594 一致。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls -l` 实测仍在（131 B `12-15 02:25`、131 B `12-14 10:19`、56747 B `09-28 17:14`、27,433,023 B `07-09 17:30`）；均未清理、未修改。 |
| 24h 窗口日志统计、W/E 签名、事故/可用性、Timer 修复、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run50-patrol-report.md](./run50-patrol-report.md)（24h n=8022，W=109/E=49/TB=2；增量 n=1812，W=16/E=0/TB=0；无周期性 WARNING；增量 E/TB 均为 0；判定不进入修复链）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run49 观察；`w1:p1`/`w1:pB` 未触碰。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点、真机 `/timer stop→长间隔→timer` 重启路径 | 【未验证/仍缺】 | 24h `rejected by song protection`=0（历史 12-16 11:00:40 样本已滚出 24h 窗口；仍缺第 2 整点）；脚本化 AC-E2E 仍未做；本轮无真实 `/timer stop`→长间隔→`timer` 重启（当前段无 `Timer manager stopped`/`command:timer`）。 |
| Timer 修复（#594）离线验证 | 【已证实（run46-accept）；生产持续验证】 | 09:00–20:00 每个整点 Timer 单次触发（详见 patrol §3.1）。 |
