# run47 巡检第一步：远端健康检查（当前健康，本轮未做恢复）

- 主控 task：`task_67946f7d29f6`；dispatch：`ctx_13e86a6645fc`；run：`run_86d6da0d8888`；轮次：run47（2026-12-17 05:0x CST）。
- 时间基准：远端首轮快照 `2026-12-17 05:08:01 CST` → 第二轮复检 `2026-12-17 05:13:41 CST`（间隔 **5m40s**）。远端 `date` 时区为 `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/read/run`。
- 远端仓库：分支 `main`，HEAD **`0b4dc2f96ad593790a51e67331b5cb5042ff0d86`**（run46 修复 #594 的 squash 合并提交，标题 `fix(timer): 重启动跳过过期重复定时器积压 (#594)`），与任务书基线一致。
- 本地 `HEAD` / `origin/main` 为 **`134f49b11ede6acc22db98bdb976ee56d7769eb4`**（`docs: 归档 run46 巡检收尾清理报告`）；远端 HEAD `0b4dc2f` 是本地 HEAD 的祖先，远端落后 **3** 个 `docs:` 归档提交（`fc73616`、`2fe7b53`、`134f49b`）；`git diff --stat 0b4dc2f..HEAD -- src tests config run.sh appium.sh` 为空，无代码差异。
- **本轮未执行任何恢复动作**：首轮与复检均健康，按「服务健康时不要重启」保持原样。本轮增量窗口内的进程更替（00:49:58–00:52:18）是上一轮 `run46-accept` 的计划内部署（#593 → #594），**不是**本轮恢复动作。
- 本轮 24h 日志复核、回归复核、issue 巡检与修复链判定见 [run47-patrol-report.md](./run47-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端只读：不改源码；不执行 `git reset/checkout/stash/clean/pull`；不删改日志；不提交远端文件；`M appium.sh` 与 `?? 200/260/300` 保持原样 | **遵守**。仅在远端 `/tmp` 写 `run47_*` 只读脚本/输出；两次快照 `git status --short` 均为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，HEAD 未变。 |
| 3 | 远端脚本一律 base64/复用已有只读脚本在 `/tmp` 执行，不用 `;` 串多条命令；长脚本放 `w1:pA` | **遵守**。复用 `/tmp/run43_snap.sh`、`/tmp/run42_check2.py`、`/tmp/run43_outside.py` 与 `/tmp/run45_analyze.py`（以 `/tmp/run47_mk.py` 生成 `/tmp/run47_analyze.py`、`/tmp/run47_inc.py`）；另上传 `/tmp/run47_check2.py`；分析在 `w1:pA`；未用 `;` 串联命令。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符 | **遵守**。每次注入前确认 `w1:p9`/`w1:pA` 停在 `tony@ubuntu-24 ... $` 提示符；只向 idle shell 注入。 |
| 5 | 面板分工以 `pane list` 实测为准；`w1:p3`/`w1:p6`/`w2:p1` 等占用或无关面板不动 | **遵守**。`pane list` 实测见 §1；只向 `w1:p9`、`w1:pA` 注入；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 6 | 往运行中的服务投递命令必须用静默前缀 `/` | **遵守（本轮未投递）**。本轮健康，未向服务面板或 `.agent/commands` 投递任何命令（既未用 `/` 也未用 `:`）。 |
| 7 | 不清理远端 `/tmp` 历史文件；不删 `logs/` 文件；不动 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat 日志 | **遵守**。未删除/改名/截断任何日志或历史文件；`logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、`chat_2026-07-09_17-30-04.log` 实测仍在（§2.3）；未清理 `/tmp/run42_*`/`run43_*`/`run44_*`/`run45_*`/`run46_*` 历史文件。 |
| 8 | 本地仓库只允许新增 `docs/patrol/run47-*.md`；不改产品代码；不 `git add/commit/push` | **遵守**。仅新增 `docs/patrol/run47-health-report.md`、`docs/patrol/run47-patrol-report.md`；未执行任何 git 写操作（`git status --short` 仅见未跟踪 `?? .commandcode/` 与本轮两份报告）。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康）** | Appium `/status` = **HTTP 200 / `ready:true`**（build 2.13.1，两次快照一致）；adb 两台 `device`；SharePlay 三件套自 `12-17 00:52:03/04` 运行；主日志两次快照 mtime/size 推进（快照1：`05:06:06` / 108366 B → 快照2：`05:11:26` / 108585 B，+219 B）。 |
| 是否触发恢复 | **否（本轮未做恢复）** | 首轮与复检均健康；未重启、未 kill、未中断在途会话；两次快照 PID 与启动时间完全一致（§2/§3）。 |
| Appium | **健康（未重启）** | `1871612 /bin/bash ./appium.sh`、`1871615 node /usr/local/bin/appium …`，起于 `Mon Dec 14 22:35:47 2026`（沿用旧进程，两次快照未变）；`/status` 两次均 200/ready。 |
| adb | **两台 online** | `emulator-5554 device`（WayDroid x86_64，transport_id:1）；`goldens-galaxy-note9.tail70818.ts.net:5555 device`（SM-N960F `crownlte`，transport_id:35）。 |
| SharePlay 三件套 | **运行中（run46 部署的新构建）** | `2560699 bash ./run.sh`（`Thu Dec 17 00:52:03 2026`）、`2560732 uv run ushareiplay`（`00:52:04`）、`2560735 .venv/bin/python3 …/bin/ushareiplay`（`00:52:04`）；两次快照一致。 |
| 日志心跳 | **活跃** | 首轮 `logs/UShareIPlay.log` mtime=`05:06:06`、size=108366；复检 mtime=`05:11:26`、size=`108585`（+219 B；级别 `I 652→654`，D/W/E/C/TB 未变）；`Application stopped`=0。 |
| 远端代码版本 | **`0b4dc2f`（#594 / run46 Timer 修复）** | `git rev-parse HEAD` = `0b4dc2f96ad593790a51e67331b5cb5042ff0d86`；`git status --short` 两次一致（§2）。与本地 `origin/main`（`134f49b`）相差 3 个 docs 归档提交，无代码差异。 |
| 当前 run 存活 | **当前构建 #594 自 00:52:18 起运行，`Application stopped`=0** | 当前 `UShareIPlay.log` 快照 marker：`Application stopped`=0、`logger 设置完成`=2（00:52:18 SoulHandler+QQMusicHandler）、`开始主监控循环`=1（00:52:19）；快照1 级别计数 D=420 / I=652 / W=9 / E=0 / C=16 / Traceback=0；快照2 `D=420 / I=654 / W=9 / E=0 / C=16 / Traceback=0`。 |
| 房间状态 | **当前房间 `FM15321640`** | `Room verified at startup: FM15321640`（`00:52:19`，启动验证）；#594 运行期内无 `派对关闭`/`派对创建`/重建事件，无房间缺失；05:00 整点后房间标题/话题正常更新（05:00:47 topic、05:01:56 title）。 |
| 是否改远端文件 | **否** | 仅在远端 `/tmp` 写只读脚本/输出（`run47_*`）；未触碰 `appium.sh`、`200`、`260`、`300`、`config.local.yaml`、`logs/`。 |

> 一句话：**远端当前健康——`0b4dc2f`（#594）由 `12-17 00:52:03/04` 启动的进程（PID `2560699/2560732/2560735`）运行，Appium 200/ready、adb 两台 device、主日志两次快照持续增长且 PID/启动时间/HEAD 均未变（间隔 5m40s）；本轮未做任何恢复；24h 与增量窗口均无周期性 WARNING、无 Traceback 增长，未进入修复链，详见 [run47-patrol-report.md](./run47-patrol-report.md) §7。**

---

## 1. 面板清单（`pane list`，2026-12-17 05:07 CST 实测）

| 面板 | 标题 / 用途（实测） | cwd | 本轮是否注入 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（**SharePlay 服务面板**） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p9` | 仓库 shell（首轮/复检快照在此执行） | `/home/tony/github.com/forchain/UShareIPlay` | 是（仅只读脚本/展示命令） |
| `w1:pA` | logs shell（分析/上下文脚本在此执行） | `/home/tony/github.com/forchain/logs` | 是（仅只读脚本/展示命令） |
| `w1:p5` / `w1:pC` | logs shell（备用） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 否（未触碰） |

---

## 2. 当前健康快照（`05:08:01` 首轮 / `05:13:41` 复检）

### 2.1 首轮快照（`05:08:01 CST`，`w1:p9`，`/tmp/run47_snap1.out`）

```text
=== DATE ===
Thu Dec 17 05:08:01 AM CST 2026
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
1871612 4183306 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 1871612 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2560699 4183315 Thu Dec 17 00:52:03 2026 bash ./run.sh
2560732 2560699 Thu Dec 17 00:52:04 2026 uv run ushareiplay
2560735 2560732 Thu Dec 17 00:52:04 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

=== MAIN LOG STAT ===
size=108366 mtime=2026-12-17 05:06:06.111745874 +0800
=== MAIN LOG TAIL 30（节选） ===
12-17 05:00:52 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：Updating topic to 提效凝神专用BGM
12-17 05:01:53 [I]edit_row:390 - Updating room title: 助眠｜高效专注
12-17 05:01:56 [I]_title_after_success:216 - Updated current title to: 高效专注
12-17 05:01:57 [I]update:63 - 标题更新成功: 高效专注
12-17 05:02:01 [I]dispatch_intake:377 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: 高效专注
12-17 05:02:24 [I]send_playing_message:123 - Hidden "悲傷 - 鋼琴BGM • 流行鋼琴曲 - 2019最火的鋼琴輕音樂 2019-07-23"
12-17 05:06:06 [I]send_playing_message:123 - Hidden "The Cocktail Helps - Relax α Wave • Holiday Naptime Piano Bgm 2021-06-23"
=== MAIN LOG LEVEL COUNTS ===
D=420
I=652
W=9
E=0
C=16
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
```

### 2.2 复检快照（`05:13:41 CST`，距首轮 5m40s，`w1:p9`，`/tmp/run47_snap2.out`）

```text
=== DATE ===
Thu Dec 17 05:13:41 AM CST 2026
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
1871612 4183306 Mon Dec 14 22:35:47 2026 /bin/bash ./appium.sh
1871615 1871612 Mon Dec 14 22:35:47 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2560699 4183315 Thu Dec 17 00:52:03 2026 bash ./run.sh
2560732 2560699 Thu Dec 17 00:52:04 2026 uv run ushareiplay
2560735 2560732 Thu Dec 17 00:52:04 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APP STATUS ===
HTTP=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG STAT ===
size=108585 mtime=2026-12-17 05:11:26.605934623 +0800
=== MAIN LOG TAIL 5 ===
12-17 05:02:24 [I]send_playing_message:123 - Hidden "悲傷 - 鋼琴BGM • 流行鋼琴曲 - 2019最火的鋼琴輕音樂 2019-07-23"
12-17 05:06:06 [I]send_playing_message:123 - Hidden "The Cocktail Helps - Relax α Wave • Holiday Naptime Piano Bgm 2021-06-23"
12-17 05:08:12 [I]send_playing_message:123 - Hidden "Blue Sky (Original Mix) - GYVUS • Blue Sky 2025-08-18"
12-17 05:11:26 [I]send_playing_message:123 - Hidden "Luv Letter (情书) - DJ OKAWARI • MIRROR 2009-06-24"
=== MAIN LOG LEVEL COUNTS ===
D=420
I=654
W=9
E=0
C=16
Traceback=0
=== MARKER COUNTS ===
Application stopped=0
toggle_paused=0
paused by !stop=0
logger 设置完成=2
开始主监控循环=1
=== END SNAP ===
```

- **心跳判断**：首轮主日志 size=108366 / mtime=`05:06:06`；复检 size=108585 / mtime=`05:11:26`（**+219 B**；整文件级别计数 `I 652→654（+2）`，**D/W/E/C/TB 均未变**）。段外窗口分析（`/tmp/run47_outside.out`，`>= 05:08:01`）实测 `UShareIPlay.log` 仅 2 条 I 记录（05:08:12、05:11:26 `send_playing_message`），`chat.log` 0 条，**无 W/E/TB**。
- 两次快照 PID（`1871612/1871615/2560699/2560732/2560735`）、启动时间（`12-14 22:35:47` / `12-17 00:52:03/04`）、HEAD（`0b4dc2f`）完全一致；Appium `/status` 两次均 HTTP 200 / ready:true；adb 两台 device；`Application stopped`=0、`logger 设置完成`=2（00:52:18）、`开始主监控循环`=1（00:52:19）；`git status --short` 两次一致（` M appium.sh` / `?? 200` / `?? 260` / `?? 300`）。
- 复检时刻距首轮 **5m40s**（≥5 分钟要求满足）；主日志 mtime/size 推进证实心跳；W/E/TB 在两次快照之间未增加；PID/启动时间/HEAD 未变。

### 2.3 心跳与未改动对象确认

| 检查 | 证据 |
|---|---|
| 主日志持续推进 | mtime `05:06:06` → `05:11:26`；size `108366` → `108585`（+219 B）；段外至 05:11:26 共 +2 条 I 记录。 |
| 当前 run 未重启（本轮） | PID 与启动时间两次一致；主日志 `Application stopped`=0、`logger 设置完成` 24h 内仅 00:52:18 启动 2 条、`开始主监控循环` 仅 1 条（00:52:19，run46 计划内部署启动）；`_init_driver`=0、`Service unavailable`=0。 |
| 遗留物原样 | `logs/160` 131 B `Dec 15 02:25`、`logs/\[W\]` 131 B `Dec 14 10:19`、`温莉搜索结果.txt` 56747 B `Sep 28 17:14`、`chat_2026-07-09_17-30-04.log` 27,433,023 B `Jul 9 17:30` 均仍在（`ls -l` 实测），未删改。 |
| 远端工作树 | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 两次一致；未清理、未提交。 |

---

## 3. 服务恢复

**本轮未做恢复。** 判断依据：

- 首轮 `05:08:01` 与复检 `05:13:41` 均满足：Appium `/status` 200 且 `ready:true`（两次）；adb 两台 `device`；SharePlay 三件套进程齐全；主日志持续出新行且 W/E/TB 未增。
- 两次快照进程 PID `2560699/2560732/2560735`（启动 `12-17 00:52:03/04`，run46 部署）与 Appium `1871612/1871615`（`12-14 22:35:47`）完全一致，且 HEAD 未变，证明本轮未重启、未打断在途会话。
- 未执行 `ctrl+c`、`kill`、`./appium.sh`、`./run.sh`，未触碰 `w1:p1`/`w1:pB`。
- 24h 窗口内 `Application stopped`=0；增量窗口内 00:49:58–00:52:18 的进程更换为上一轮 `run46-accept` 计划内部署（#593 → #594，`run46-deploy-report.md` §3），**不是本轮恢复动作**。24h 窗口内的 2 段控制台 `!stop` 暂停（12-16 23:37–23:50，共 389s）发生在部署前，详见 [run47-patrol-report.md](./run47-patrol-report.md) §2.4。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p9 --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 6
herdr --machine ushare-play-103 pane run w1:p9 "ls -l /tmp/run43_snap.sh /tmp/run45_analyze.py /tmp/run42_check2.py /tmp/run43_outside.py 2>&1"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run47_snap1.out 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run47_snap1.out"
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 160
herdr --machine ushare-play-103 pane run w1:pA "ls -lt /home/tony/github.com/forchain/logs/ | grep -E 'UShareIPlay|chat' | head -30"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,120p' /tmp/run45_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run45_analyze.py && sed -n '120,340p' /tmp/run45_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '340,355p' /tmp/run45_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run47_mk.py> | base64 -d > /tmp/run47_mk.py && python3 /tmp/run47_mk.py && python3 /tmp/run47_analyze.py > /tmp/run47_an.out 2>&1 && python3 /tmp/run47_inc.py > /tmp/run47_inc.out 2>&1 && echo DONE47_AN"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run47_an.out /tmp/run47_inc.out && grep -n '^=== ' /tmp/run47_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '574,742p' /tmp/run47_an.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '741,929p' /tmp/run47_an.out"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run47_inc.out && grep -n '^=== ' /tmp/run47_inc.out && sed -n '1,20p' /tmp/run47_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '574,711p' /tmp/run47_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'Timer manager|Loaded [0-9]+ timers|Triggering timer|Timer .* triggered|_timer_loop|_trigger_timer|timer_0|timer_' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -120"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'Timer manager|Loaded [0-9]+ timers|Triggering timer|Timer .* triggered|_timer_loop|_trigger_timer' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log | grep -E '^([0-9]+):12-17 00:([0-5][0-9])' | head -120"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '950,1005p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'play_mode_key|Online users count mismatch|room_name_in_dialog' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -30"
herdr --machine ushare-play-103 pane run w1:pA "awk 'NR>=1005 && NR<=1070' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE '^\s+at |^Stacktrace|^io\.appium'"
herdr --machine ushare-play-103 pane run w1:pA "awk '/^12-17 05:00/ && /\\[(I|C|W|E)\\]/' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE 'send_playing_message|wait_for_element|Found |Silent command' | head -80"
herdr --machine ushare-play-103 pane run w1:pA "awk '/^12-17 00:/ && /\\[(I|C|W|E)\\]/' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log | grep -vE 'send_playing_message|wait_for_element|Found |Silent command|update_online_users|user_count|drawer|_collect_online|_ensure_closed|avatar' | head -160"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '派对关闭|派对创建|准备重启派对|end_party|party_ended|Room verified|open_party|create_party|关闭成功' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "awk '/^12-17 (01:0[0-9]|01:1[0-9]|02:0[0-9]|02:1[0-9])/ && /\\[(I|C|W|E)\\]/' /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -vE 'send_playing_message|wait_for_element|Found |Silent command|update_online_users|user_count|drawer|_collect_online|_ensure_closed|avatar|scroll_to_row|invite_user_to_seat|expand:|collapse:|_find_verified' | head -140"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'open_user_profile_from_online_list|manage_admin|未找到用户|_read_first_track' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log /home/tony/github.com/forchain/logs/UShareIPlay.log | head -40"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE 'chat_backfill|ensure_chat_window_closed:57|ensure_chat_window_closed:76' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -60"
herdr --machine ushare-play-103 pane run w1:pA "python3 /tmp/run42_check2.py > /tmp/run47_check2.out 2>&1 && cat /tmp/run47_check2.out"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run42_check2.py"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run47_check2.py> | base64 -d > /tmp/run47_check2.py && python3 /tmp/run47_check2.py > /tmp/run47_check2.out 2>&1 && cat /tmp/run47_check2.out"
herdr --machine ushare-play-103 pane run w1:p9 "bash /tmp/run43_snap.sh > /tmp/run47_snap2.out 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run47_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "sed 's/WIN_END = datetime(2026, 12, 16, 10, 8, 13)/WIN_END = datetime(2026, 12, 17, 5, 8, 1)/' /tmp/run43_outside.py > /tmp/run47_outside.py && python3 /tmp/run47_outside.py > /tmp/run47_outside.out 2>&1 && cat /tmp/run47_outside.out"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/\\[W\\]' '/home/tony/github.com/forchain/logs/温莉搜索结果.txt' /home/tony/github.com/forchain/logs/chat_2026-07-09_17-30-04.log 2>&1"
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '_console_input|toggle_paused|paused by !stop|Timer manager (stopped|started)|command:timer|Timer command|timer stop' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-17_00-49-58.log /home/tony/github.com/forchain/logs/UShareIPlay.log | grep -E '12-1[67] (0[5-9]|1[0-9]|2[0-3]|00:|01:|02:|03:|04:|05:)' | head -40"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '630,675p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
```

- 远端 `/tmp` 只读辅助文件（本轮新增）：`run47_mk.py`、`run47_analyze.py`、`run47_an.out`、`run47_inc.py`、`run47_inc.out`、`run47_check2.py`、`run47_check2.out`、`run47_outside.py`、`run47_outside.out`、`run47_snap1.out`、`run47_snap2.out`；日志原始上下文读取使用 `sed`/`grep`/`awk` 只读命令（见 [run47-patrol-report.md](./run47-patrol-report.md) §10）。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、删除或提交 `appium.sh`/`200`/`260`/`300`/`logs/`、重启任何进程、向 `w1:p1`/`w1:pB` 输入、向服务投递命令、关闭或新建 issue。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 200/ready、adb 两台 device、三件套进程、日志心跳、HEAD 值 | 【已证实】 | 05:08:01 与 05:13:41 两次快照原始输出（`/tmp/run47_snap1.out`、`/tmp/run47_snap2.out`）；`pane list` 实测（§1）。 |
| 当前构建 #594（00:52:18 起）无停机、本轮无重启 | 【已证实】 | 当前 `UShareIPlay.log` 中 `Application stopped`=0、`logger 设置完成`=2（00:52:18）、`开始主监控循环`=1（00:52:19）；两次快照 PID/启动时间/HEAD 未变（§2）。 |
| 两次快照间隔 ≥5 分钟且心跳已证实 | 【已证实】 | 首轮 05:08:01 → 复检 05:13:41（5m40s）；size 108366 → 108585 B（+219 B）；mtime 05:06:06 → 05:11:26（§2.2）。 |
| 本轮未做服务恢复 | 【已证实】 | 两次快照均健康；未执行任何启动/停止/重启命令；PID/启动时间不变（§3）。 |
| 房间 `FM15321640` | 【已证实】 | `Room verified at startup: FM15321640` 于 `00:52:19`；#594 运行期无派对重建、无房间缺失。 |
| 远端 HEAD（`0b4dc2f`）与本地 `origin/main`（`134f49b`）不一致 | 【已证实】 | 远端落后 3 个 `docs:` 归档提交（`fc73616`、`2fe7b53`、`134f49b`）；`src tests config run.sh appium.sh` 无差异；`0b4dc2f` 是本地 `origin/main` 的祖先，远端代码与 #594 一致。 |
| `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat `chat_2026-07-09_17-30-04.log` | 【已证实（存在性）；内容未查看】 | 本轮 `ls -l` 实测仍在（131 B `12-15 02:25`、131 B `12-14 10:19`、56747 B `09-28 17:14`、27,433,023 B `07-09 17:30`）；均未清理、未修改。 |
| 24h 窗口日志统计、W/E 签名、Timer 修复生效、回归复核、P4/AC-PROD | 【已证实】 | 详见 [run47-patrol-report.md](./run47-patrol-report.md)（24h 窗口 n=8316，W=117/E=10/TB=1；增量窗口 00:07:46→05:08:01 n=1501，W=17/E=0/TB=0；无周期性 WARNING；判定不进入修复链）。 |
| 本轮**未查/未验**：N2 无守护（systemd/crontab）、O16 Appium 无独立崩溃日志（`~/.appium`/journal）、O15 P2 后密集重试样本、O17 Ctrl+C 卡 `threading._shutdown` 复现、`logs/160` 与 `logs/\[W\]` 内容、`appium.sh` 本地修改内容 | 【未验证】 | 沿用 run35–run46 观察；本轮窗口无 P2（`_init_driver`=0、`Service unavailable`=0）。 |
| #592/#589 脚本化真机 AC-E2E、P4/AC-PROD ≥2 整点、真机 `/timer stop→长间隔→timer` 重启路径 | 【未验证/仍缺】 | AC-PROD 24h 仅 11:00:40 1 次拒绝（run44 已记录）；增量窗口 0 次拒绝，仍缺第 2 个整点；脚本化 AC-E2E 仍未做；生产本轮未发生 `/timer stop`（无 `Timer manager stopped`），真机 stop→start 路径未触发（部署后 01:00–05:00 整点单次触发正常、02:03:01 运行中 `timer` 命令为 no-op）。 |
| Timer 修复（#594）离线验证 | 【已证实（run46-accept）】 | 候选 7/7 探针、3283 passed、prefix 复现 5/7；生产启动无积压触发、01:00–05:00 整点单次触发（详见 patrol 报告 §3.1）。 |
