# run48 巡检第一步：远端健康检查（当前健康；24h 内曾发生 8020s 停机，已于 08:02 外部恢复，本轮未做恢复）

- 主控 task：`task_a454c094d3f2`；dispatch：`ctx_55932c9d6088`；run：`run_81af8966da4e`；轮次：run48（2026-12-17 10:0x CST）。
- 时间基准：远端首轮快照 `2026-12-17 10:04:51 CST` → 第二轮复检 `2026-12-17 10:12:41 CST`（间隔 **7m50s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`0b4dc2f96ad593790a51e67331b5cb5042ff0d86`**（run46 修复 #594 的 squash 合并提交，标题 `fix(timer): 重启动跳过过期重复定时器积压 (#594)`），与任务书基线一致。
- 本地 `HEAD` = `origin/main` = **`e9adc913334c5b140745fafa4234bc2cb068de6f`**（`docs: 归档 run47 部署与收尾清理报告`）；远端 HEAD `0b4dc2f` 是本地 HEAD 的祖先，远端落后 **5** 个 `docs:` 归档提交（`fc73616`、`2fe7b53`、`134f49b`、`86860e5`、`e9adc91`）；`git diff --stat 0b4dc2f..HEAD -- src tests config run.sh appium.sh` 为空，无代码差异。
- **本轮未执行任何恢复动作**：巡检开始时（10:04:51）即健康，按「服务健康时不要重启」保持原样。**但本轮窗口内 05:48:58–08:02:38 发生过 8020s（约 2h13m40s）停机**：05:47:56 起真机 Android 10（Note9）从 Appium 掉线，36 次 `_init_driver` 失败后 `05:48:58 Application stopped`；`08:02:04` Appium 进程被重新拉起（PID `2670287/2670290`）、`08:02:24/25` SharePlay 三件套被重新拉起（PID `2670451/2670481/2670484`），`08:02:38` 新运行段启动并恢复。**08:02 的恢复是外部操作（非本轮巡检动作、非 run47 部署）**；宿主未重启（`uptime` 183 天，`who -b` 2026-06-17 09:49）。详见 [run48-patrol-report.md](./run48-patrol-report.md) §2.4、§3.6。
- 本轮 24h 日志复核、回归复核、issue 巡检与修复链判定见 [run48-patrol-report.md](./run48-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run48_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、`/tmp/run47_analyze.py`、`/tmp/run47_inc.py`、`/tmp/run47_check2.py`、`/tmp/run47_outside.py`，以 `/tmp/run48_mk.sh` 生成 `/tmp/run48_*` 副本；`sed` 只读上下文读取；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。每次注入前确认 `w1:p9`/`w1:pA` 停在 `tony@ubuntu-24 ... $` 提示符；只向 idle shell 注入。另对 `w1:pB`/`w1:p1` 仅做 `pane read` 只读查看滚动缓冲，未注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`（`w1:p1`/`w1:pB` 仅只读 `pane read`）。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 日志 | **遵守**。未删除/改名/截断任何日志或历史文件；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、`chat_2026-07-09_17-30-04.log` 实测仍在（§2.3）；未清理 `/tmp/run42_*`/`run43_*`/`run44_*`/`run45_*`/`run46_*`/`run47_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run48-*.md`；不改产品代码；不 `git add/commit/push` | **遵守**。仅新增 `docs/patrol/run48-health-report.md`、`docs/patrol/run48-patrol-report.md`；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务当前是否正常 | **是（巡检时刻健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-17 08:02:24/25` 运行；主日志两次快照 mtime/size 推进（快照1：`10:04:48` / 87958 B → 快照2：`10:06:54` / 91169 B，+3211 B）。 |
| 24h 内是否发生停机 | **是：05:48:58–08:02:38 共 8020s（~2h13m40s）** | `UShareIPlay_2026-12-17_05-48-58.log` 末条 `05:48:58 stop:407 Application stopped`；`UShareIPlay.log` 首条 `08:02:38 logger 设置完成`；GAP 8020s；期间 06、07、08 整点无记录。**已在 08:02 由外部恢复，本轮未做恢复**。 |
| 本轮是否触发恢复 | **否（本轮未做恢复）** | 巡检首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。08:02 的进程更换发生在巡检之前，为外部操作。 |
| Appium | **健康（08:02:04 起的新进程）** | `2670287 /bin/bash ./appium.sh`、`2670290 node /usr/local/bin/appium …`，起于 `Thu Dec 17 08:02:04 2026`（run47 基线 PID 为 `1871612/1871615`，来自 12-14 22:35:47）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（#594 / `0b4dc2f`，08:02 外部重启）** | `2670451 bash ./run.sh`（`Thu Dec 17 08:02:24 2026`）、`2670481 uv run ushareiplay`（`08:02:25`）、`2670484 .venv/bin/python3 …/bin/ushareiplay`（`08:02:25`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`10:04:48`、size=87958；复检 mtime=`10:06:54`、size=`91169`（+3211 B；级别 `D 419→439`、`I 509→522`，W/E/C/TB 未变）；段外 33 条无 W/E/TB。延续时间较短（末条距复检 5m47s，属低活跃期）。 |
| 远端代码版本 | **`0b4dc2f`（#594 / run46 Timer 修复）** | `git rev-parse HEAD` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`；`git status --short` 两次一致（§2）。与本地 `origin/main`（`e9adc91`）相差 5 个 docs 归档提交，无代码差异。 |
| 当前 run 存活 | **当前运行段自 08:02:38 起运行，当前文件 `Application stopped`=0** | 当前 `UShareIPlay.log`：`Application stopped`=0、`logger 设置完成`=2（08:02:38 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（08:02:39）、`Room verified at startup: FM15321640`（08:02:39）；快照1 级别计数 D=419 / I=509 / W=10 / E=0 / C=4 / Traceback=0；快照2 `D=439 / I=522 / W=10 / E=0 / C=4 / Traceback=0`。 |
| 房间状态 | **当前房间 `FM15321640`；09:02:40 因仅 1 人满 60 分钟自动重启派对（配置行为）** | `Room verified at startup: FM15321640`（08:02:39）；09:02:40 `检测到只有1人在派对中，准备重启派对...`（运行时间 60.0 分钟）→ 09:02:44 关闭成功 → 09:03:01 新建 → 09:03:24 `Room verified at room_id_event: FM15321640`；之后主题/公告/点歌正常。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run48_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**巡检时刻远端健康——`0b4dc2f`（#594）由 `12-17 08:02:04`（Appium）/`08:02:24-25`（SharePlay 三件套）启动的新进程（PID `2670287/2670290/2670451/2670481/2670484`）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长且 PID/启动时间/HEAD 均未变（间隔 7m50s）；本轮未做任何恢复；但 24h 窗口内 05:47:56 真机掉线→05:48:58 停机→08:02 外部重启，造成 8020s 停机（可用性 90.72%），详见 [run48-patrol-report.md](./run48-patrol-report.md) §2.4/§3.6/§7。**

---

## 1. 面板清单（`pane list`，2026-12-17 10:04 CST 实测）

| 面板 | 标题 / 用途（实测） | cwd | 本轮是否注入 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否（仅只读 `pane read` 查看滚动缓冲） |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否（仅只读 `pane read` 查看滚动缓冲） |
| `w1:p9` | 仓库 shell（首轮/复检快照在此执行） | `/home/tony/github.com/forchain/UShareIPlay` | 是（仅只读脚本/展示命令） |
| `w1:pA` | logs shell（分析/上下文脚本在此执行） | `/home/tony/github.com/forchain/logs` | 是（仅只读脚本/展示命令） |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 否（未触碰） |

---

## 2. 当前健康快照（`10:04:51` 首轮 / `10:12:41` 复检）

### 2.1 首轮快照（`10:04:51 CST`，`w1:p9`，`/tmp/run48_snap1.out`）

```text
=== DATE ===
Thu Dec 17 10:04:51 AM CST 2026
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
size=87958 mtime=2026-12-17 10:04:48.971924313 +0800
=== MAIN LOG TAIL 30（节选） ===
12-17 10:02:34 [I]_detect_notice_reset:1672 - Current room notice: U Share I Play
分享音乐 享受快乐
欢迎@群主点歌
12-17 10:02:35 [I]edit_row:390 - Updating room title: 听歌｜R&B
12-17 10:02:38 [I]_title_after_success:216 - Updated current title to: R&B
12-17 10:02:38 [I]update:63 - 标题更新成功: R&B
12-17 10:02:40 [I]send_message:203 - Entered message (attempt 1): 标题已更新为: R&B
12-17 10:02:43 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: R&B
12-17 10:04:05 [I]send_playing_message:123 - Hidden "Not Afraid Of Love - Skylar Stecker • This Is Me 2016-06-24"
12-17 10:04:47 [I]inspect_occupant:384 - Inspecting occupant on seat 4 (right side)
12-17 10:04:48 [I]_sync_desks:517 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 可视区域变更, 专注人数: 4):
  第一排: [1号: 群主(Joyer)] [2号: 空闲]  |  [3号: 蛋蛋] [4号: 上帝独享世界]
  第二排: [5号: 空闲] [6号: 空闲]  |  [7号: Tate] [8号: 空闲]
  第三排: [9号: 空闲] [10号: 空闲]  |  [11号: 空闲] [12号: 空闲]
=== MAIN LOG LEVEL COUNTS ===
D=419
I=509
W=10
E=0
C=4
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
```

### 2.2 复检快照（`10:12:41 CST`，距首轮 7m50s，`w1:p9`，`/tmp/run48_snap2.out`）

```text
=== DATE ===
Thu Dec 17 10:12:41 AM CST 2026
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
size=91169 mtime=2026-12-17 10:06:54.019153059 +0800
=== MAIN LOG TAIL 5 ===
12-17 10:05:33 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-17 10:05:40 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-17 10:05:40 [D]acquire:101 - [ui_lock] released: chat_backfill
12-17 10:06:54 [I]send_playing_message:123 - Hidden "u know it's real - Ant Saunders • u know it's real 2020-02-28"
=== MAIN LOG LEVEL COUNTS ===
D=439
I=522
W=10
E=0
C=4
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

- **心跳判断**：首轮主日志 size=87958 / mtime=`10:04:48`；复检 size=91169 / mtime=`10:06:54`（**+3211 B**；整文件级别计数 `D 419→439（+20）`、`I 509→522（+13）`，**W/E/C/TB 均未变**）。段外窗口分析（`/tmp/run48_outside.out`，`>= 10:04:51`）实测 `UShareIPlay.log` 33 条（D=20/I=13，W/E/C/TB=0；`10:04:52–10:06:54`），`chat.log` 2 条（I=2）；**无 W/E/TB**。
- 两次快照 PID（`2670287/2670290/2670451/2670481/2670484`）、启动时间（`12-17 08:02:04` / `08:02:24-25`）、HEAD（`0b4dc2f`）完全一致；Appium `/status` 两次均 HTTP 200 / ready:true；adb 两台 device；当前 `UShareIPlay.log` `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；`git status --short` 两次一致（` M appium.sh` / `?? 200` / `?? 260` / `?? 300`）。
- 复检时刻距首轮 **7m50s**（≥5 分钟要求满足）；主日志 mtime/size 推进证实心跳；W/E/TB 在两次快照之间未增加；PID/启动时间/HEAD 未变。
- 说明：末条距复检 5m47s（10:06:54→10:12:41），是低活跃期 `send_playing_message` 心跳间隔；[run48-patrol-report.md](./run48-patrol-report.md) §2.4 另有 406s/413s 同级正常心跳间隔。两次快照期间 10:05:28–10:05:40 有 2 次 `chat_backfill`（正常锁配对，无 W/E）。

### 2.3 心跳与未改动对象确认

| 检查 | 证据 |
|---|---|
| 主日志持续推进 | mtime `10:04:48` → `10:06:54`；size `87958` → `91169`（+3211 B）；段外至 10:06:54 共 +33 条记录（D20/I13），无 W/E/TB。 |
| 当前运行段未重启（巡检期间） | 两次快照 PID 与启动时间一致；当前 `UShareIPlay.log` `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；`_init_driver`=0、`Service unavailable`=0（本运行段）。 |
| 08:02 外部恢复（巡检前） | `UShareIPlay_2026-12-17_05-48-58.log` 末条 `05:48:58 Application stopped`；当前 `UShareIPlay.log` 首条 `08:02:38`；GAP 8020s。当前三件套 PID `2670451/2670481/2670484` 起于 08:02:24/25，Appium PID `2670287/2670290` 起于 08:02:04；宿主未重启（`uptime` 183 天 / `who -b` 2026-06-17 09:49）。 |
| 遗留物原样 | `logs/160` 131 B `Dec 15 02:25`、`logs/\[W\]` 131 B `Dec 14 10:19`、`温莉搜索结果.txt` 56747 B `Sep 28 17:14`、`chat_2026-07-09_17-30-04.log` 27,433,023 B `Jul 9 17:30` 均仍在（`ls -l` 实测），未删改。 |
| 远端工作树 | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 两次一致；未清理、未提交。 |

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `10:04:51` 与复检 `10:12:41` 均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志继续出新行且 W/E/TB 未增。
- 两次快照进程 PID `2670451/2670481/2670484`（启动 `12-17 08:02:24/25`）与 Appium `2670287/2670290`（`08:02:04`）完全一致，且 HEAD 未变，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未向 `w1:p1`/`w1:pB` 注入。
- **本轮窗口内的停机与恢复均发生在巡检开始（10:04:51）之前**：05:48:58 停机、08:02 外部重启；24h 窗口内 `Application stopped`=1（即 05:48:58 那次）；详见 [run48-patrol-report.md](./run48-patrol-report.md) §2.4 与 §3.6。巡检启动时服务已健康，按「服务健康时不得为动作而动作」保持原样。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run48_snap1.out 2>&1 && echo DONE48_SNAP1"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run48_snap1.out"
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 160
herdr --machine ushare-play-103 pane run w1:pA "ls -lt /home/tony/github.com/forchain/logs/ | grep -E 'UShareIPlay|chat' | head -40"
herdr --machine ushare-play-103 pane run w1:pA "head -30 /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "head -5 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "tail -5 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "tail -120 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'Application stopped|_init_driver|Service unavailable|Driver reinitialized|Driver recovery|stop:407|start_monitoring|Device|transport|offline|unauthorized|派对关闭|派对创建|准备重启派对|end_party' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log | head -80"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1180,1245p' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1215,1235p' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -c '_init_driver' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '派对关闭|派对创建|准备重启派对|Room verified|open_party|create_party|关闭成功|end_party|party_ended' /home/tony/github.com/forchain/logs/UShareIPlay.log /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log | tail -40"
herdr --machine ushare-play-103 pane read w1:pB --source recent-unwrapped --lines 60
herdr --machine ushare-play-103 pane read w1:p1 --source recent-unwrapped --lines 40
herdr --machine ushare-play-103 pane read w1:pB --source recent-unwrapped --lines 600
herdr --machine ushare-play-103 pane read w1:p1 --source recent-unwrapped --lines 1500
herdr --machine ushare-play-103 pane read w1:pB --source recent-unwrapped --lines 12000
herdr --machine ushare-play-103 pane read w1:p1 --source recent-unwrapped --lines 12000
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run47_analyze.py /tmp/run47_inc.py /tmp/run47_check2.py /tmp/run47_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run47_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,20p' /tmp/run47_inc.py"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run47_check2.py"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '#593C|#594|2026, 12, 1[67], (5|0),|BUILD_ORDER|files =|label' /tmp/run47_analyze.py /tmp/run47_inc.py /tmp/run47_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run47_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run48_mk.sh> | base64 -d > /tmp/run48_mk.sh && bash /tmp/run48_mk.sh > /tmp/run48_mk.out 2>&1 && cat /tmp/run48_mk.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -n '^=== ' /tmp/run48_an.out /tmp/run48_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run48_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '577,700p' /tmp/run48_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '700,810p' /tmp/run48_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '810,960p' /tmp/run48_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '576,750p' /tmp/run48_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'Timer manager|Loaded [0-9]+ timers|Triggering timer|Timer .* triggered|_timer_loop|_trigger_timer|timer_' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -80"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'Timer manager (stopped|started)|Loaded [0-9]+ timers|command:timer|Timer command|功能已经在运行中' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E '12-16 (1[0-9]|2[0-3])|12-17' | head -40"
herdr --machine ushare-play-103 pane run w1:pA "awk 'NR>=1225 && NR<=1628 && !/^    at / && !/^Stacktrace:/ && !/^UnknownError/ && !/^\\[网络连接诊断\\]/ && !/^【排查建议】/ && !/^[123]\\. / && !/^$/' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log | head -80"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'start_monitoring|too many errors|unknown error|stale element|Console|KeyboardInterrupt|EOF|recovery|Driver reinit|main\\]' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_05-48-58.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '240,360p' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE '^\\s+at |^Stacktrace|^io\\.appium|^  File ' | head -100"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '_flush_row|Topic updated|topic too|Failed to update topic|Updating topic|Attempting to update topic' /home/tony/github.com/forchain/logs/UShareIPlay.log | tail -50"
herdr --machine ushare-play-103 pane run w1:pA "uptime"
herdr --machine ushare-play-103 pane run w1:pA "who -b"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/\\[W\\]' '/home/tony/github.com/forchain/logs/温莉搜索结果.txt' /home/tony/github.com/forchain/logs/chat_2026-07-09_17-30-04.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '09:4[0-9]|09:5[0-9]' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E 'gift|Gift|热力|送|谢谢|dispatch_intake|Heat|handle_gift' | head -60"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,30p' /home/tony/github.com/forchain/logs/chat.log"
herdr --machine ushare-play-103 pane run w1:pA "awk 'NR>=160 && NR<=240' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE '^\\s+at |^Stacktrace|^io\\.appium|^  File ' | head -70"
herdr --machine ushare-play-103 pane run w1:pA "awk 'NR>=920 && NR<=1020' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE '^\\s+at |^Stacktrace|^io\\.appium|^  File ' | head -80"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run48_snap2.out 2>&1 && echo DONE48_SNAP2"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run48_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run48_outside.py > /tmp/run48_outside.out 2>&1 && cat /tmp/run48_outside.out"
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run48_mk.sh`、`run48_analyze.py`、`run48_inc.py`、`run48_check2.py`、`run48_outside.py`、`run48_an.out`、`run48_inc.out`、`run48_check2.out`、`run48_outside.out`、`run48_snap1.out`、`run48_snap2.out`、`run48_mk.out`；日志原始上下文读取使用 `sed`/`grep`/`awk`/`head`/`tail` 只读命令（见 [run48-patrol-report.md](./run48-patrol-report.md) §10）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 巡检时刻 Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 10:04:51 与 10:12:41 两次快照原始输出（`/tmp/run48_snap1.out`、`/tmp/run48_snap2.out`）；`pane list` 实测（§1）。 |
| 当前构建 #594（08:02:38 起）运行正常、巡检期间无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2（08:02:38）、`开始主监控循环`=1（08:02:39）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥5 分钟且心跳已证实 | 【已证实】 | 首轮 10:04:51 → 复检 10:12:41（7m50s）；size 87958 → 91169 B（+3211 B）；mtime 10:04:48 → 10:06:54（§2.2）。 |
| 24h 内 05:48:58–08:02:38 停机 8020s，08:02 外部恢复 | 【已证实（日志边界/PID/启动时间）；恢复操作执行者未验证（推断为人工外部操作）】 | 前段末条 `05:48:58 Application stopped`，后段首条 `08:02:38`；GAP 8020s；旧新 PID 与启动时间；`uptime` 183 天 / `who -b` 2026-06-17 09:49 排除宿主重启；无本轮注入记录。根因初判见 patrol 报告 §3.6。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；巡检期间未执行任何启动/停止/重启/注入命令；PID/启动时间不变（§3）。 |
| 房间 `FM15321640` | 【已证实】 | `Room verified at startup: FM15321640`（08:02:39）；09:02:40 配置化单人满 60 分钟自动重启派对（09:02:44 关闭 → 09:03:01 新建 → 09:03:24 `Room verified at room_id_event: FM15321640`）；详见 patrol 报告 §2.6/§3。 |
| 远端 HEAD（`0b4dc2f`）与本地 `origin/main`（`e9adc91`）不一致 | 【已证实】 | 远端落后 5 个 `docs:` 归档提交（`fc73616`、`2fe7b53`、`134f49b`、`86860e5`、`e9adc91`）；`src tests config run.sh appium.sh` 无差异；`0b4dc2f` 是本地 `origin/main` 的祖先，远端代码与 #594 一致。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls -l` 实测仍在（131 B `12-15 02:25`、131 B `12-14 10:19`、56747 B `09-28 17:14`、27,433,023 B `07-09 17:30`）；均未清理、未修改。 |
| 24h 窗口日志统计、W/E 签名、停机/可用性、Timer 修复、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run48-patrol-report.md](./run48-patrol-report.md)（24h n=7162，W=94/E=44/TB=1；增量 n=1020，W=10/E=36/TB=0；唯一 n≥2 重复 E 为 05:47:56–05:48:57 `_init_driver`×36；判定不进入修复链）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容、05:48:58 停机与 08:02 重启的具体操作人/终端输入 | 【未验证】 | 沿用 run35–run47 观察；05:47–08:02 的 Appium 侧日志无独立文件可查；`w1:p1`/`w1:pB` 滚动缓冲仅保留 08:17/09:05 之后内容。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点、真机 `/timer stop→长间隔→timer` 重启路径 | 【未验证/仍缺】 | 24h `rejected by song protection` 仍仅 12-16 11:00:40 1 次（run44 样本），增量 0；仍缺第 2 个整点；脚本化 AC-E2E 仍未做；本轮无真实 `/timer stop`→长间隔→`timer` 重启（24h 唯一 `/timer stop` 为 12-16 11:00:10，之后 23:26 才重启；#594 仅启动 `Loaded 33 timers`，无 `Timer manager stopped` 用户命令）。 |
| Timer 修复（#594）离线验证 | 【已证实（run46-accept）】 | 候选 7/7 探针、3283 passed、prefix 复现 5/7；生产启动无积压触发、01:00–05:00 与 09:00–10:00 整点单次触发（详见 patrol 报告 §3.1）。 |
