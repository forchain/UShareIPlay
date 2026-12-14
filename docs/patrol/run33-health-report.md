# run33 巡检第一步：健康检查（本轮发生一次真实停机，已按序恢复）

- 主控 task：`task_e2716f3caec1`；dispatch：`ctx_91e739218424`；轮次：run33。
- 时间基准：远端 `2026-12-14 10:06:52 CST`（快照 A，恢复前）→ `2026-12-14 10:10:29 CST`（快照 B，恢复后）→ `2026-12-14 10:14:14 CST`（快照 C，收尾）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane list/run/read/send-keys`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未改远端仓库文件、未 reset/checkout/stash/clean/`git pull`、未关 issue**。
- 远端仓库：分支 `main`，HEAD `1634fc73136cf06d6547871451d7aaa12dbd419d`（`fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING (#585)`）；`git status --short` 起始为 ` M appium.sh` + `?? 260` + `?? 300`（历史遗留）。
- 分档沿用 run24–run32：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **否 → 已恢复** | 快照 A：主日志停于 `08:44:11 Application stopped`；Appium 无进程、`127.0.0.1:4723` 无监听（`APPC=000`）。恢复后快照 C：`APPC=200 ready:true`、服务三件套新 PID、日志持续推进。 |
| 是否触发恢复 | **是**（按任务 §2 顺序） | ① `w1:p1` 执行 `./appium.sh`（`10:08:17`，PID `1707058/1707061`）；② adb 复核两台均 `device`；③ `w1:pB` 执行 `bash ./run.sh`（`10:09:47` 注入，新 PID `1708031/1708051/1708055`，`10:09:50/51`）。 |
| 停机时长 | **5153s ≈ 85m53s** | 最后一条日志 `08:44:11` → 恢复段首条 `10:10:04`（`logger 设置完成`），与 gap 计算一致。 |
| Appium | **恢复后健康** | `curl /status` = **200**，`{"value":{"ready":true,…,"build":{"version":"2.13.1"}}}`；进程 `1707058`(`/bin/bash ./appium.sh`)、`1707061`(`node …/appium`) 均起于 `10:08:17`。 |
| adb | **两台 online** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；`adb … shell getprop ro.build.version.release` 分别返回 `13` / `10`，`rc=0`（`10:08:07`）。 |
| SharePlay | **已重启并运行** | `1708031 bash ./run.sh` `10:09:50`、`1708051 uv run ushareiplay` `10:09:51`、`1708055 …/.venv/bin/python3 …/bin/ushareiplay` `10:09:51`；`10:10:05 开始主监控循环`；快照 C 与 B 同 PID（无二次重启）。 |
| 当前日志 | **活跃，W/E/TB=0** | 新 `UShareIPlay.log` mtime `10:14:14`、size `11101`；`records=130 D=27 I=103 W=0 E=0 C=0 TB=0`；末条 `10:14:14` 与快照同为 `10:14:14`（静默 0s）。 |
| 暂停态 | **未暂停** | 当前日志 `grep toggle_paused|paused by !stop|Application stopped` = **0**。 |
| 是否改远端文件 | **否** | 仅 `/tmp` 只读脚本/输出；未触碰 `M appium.sh`、`260`、`300`。期间出现 1 个非本轮脚本创建的未跟踪文件（见 §9），按最小改动原则未删除。 |
| 远端 HEAD | `1634fc73`（#585） | 快照 A/B/C 三次一致。 |

> 一句话：**远端 #585 在 `08:44:11` 因 Appium（Note9 adbExec 60s 超时）失效而 `Application stopped`，Appium 进程随后消失且无守护拉起，形成 85m53s 停机；本轮按序在 `w1:p1` 重启 Appium、在 `w1:pB` 重启 SharePlay 后恢复，收尾快照 W/E/TB=0、日志活跃、未暂停。**

---

## 1. 面板清单（`pane list`，10:06 取，与 run29–run32 一致）

| 面板 | 标题 / 用途 | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（Appium；**本轮用于恢复**） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `cd … && bash ./run.sh`（SharePlay 服务；**本轮用于恢复**） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` | 仓库 shell（快照/分析脚本在此执行） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pA` / `w1:pC` | logs shell（日志目录） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db …`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（不使用，未动） | `/home/tony/github.com/forchain/ChainerTrader` |

> `w1:pC` viewport 仍可能停在历史位置；本轮所有取数统一在 `w1:p9` 写 `/tmp` 文件后读取，未对任何 pane 做 focus/scroll。分析期间 `w1:p9` 一度被历史 `less` 分页占用，已用 `send-keys Return q` 退出，不影响数据。

---

## 2. 快照 A（恢复前，`2026-12-14 10:06:52 CST`）

```text
HSTART
2026-12-14 10:06:52 CST
HEAD=1634fc73136cf06d6547871451d7aaa12dbd419d fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING (#585)
GS_BEGIN
 M appium.sh
?? 260
?? 300
GS_END
PROCS_BEGIN
1651679 Mon Dec 14 05:55:29 2026 bash ./run.sh
1651704 Mon Dec 14 05:55:29 2026 uv run ushareiplay
1651707 Mon Dec 14 05:55:29 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 .../bin/ushareiplay
PROCS_END
APPC=000
BODY=（无；curl 无法连接）
ADB_BEGIN
emulator-5554          device product:lineage_waydroid_x86_64 ...
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F ...
ADB_END
LOGSTAT=2026-12-14 08:44:11.548151271 +0800 85716
LOGTAIL_BEGIN
12-14 08:44:08 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败: adbExec 60s 超时 (Note9 getprop)
12-14 08:44:10 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败: Connection aborted / RemoteDisconnected
12-14 08:44:11 [I]stop:94 - Timer manager stopped
12-14 08:44:11 [I]stop:407 - Application stopped
LOGTAIL_END
LOGCOUNTS records=887 D=348 I=526 W=1 E=2 C=10 TB=0
PAUSE_GREP
957:12-14 08:44:11 [I]stop:407 - Application stopped
```

- **注意**：SharePlay 三件套进程仍在，但应用已 `Application stopped`（主监控循环退出），属“进程残留 + 应用停机”，不是健康运行。
- `10:07:25` 复核：`pgrep -af 'node /usr/local/bin/appium'` 无结果（仅 Android 侧 `io.appium.settings`）；`ss -ltnp | grep :4723` = `no-listener-4723`；`APPC=000` → **Appium 确认不在**。
- `uptime` = `up 180 days, 8:05` → 主机未重启，排除整机重启导致的进程消失。

### 2.1 Appium 面板最后输出（`w1:p1`，只读）

```text
[AppiumDriver@7b10] Event 'newSessionRequested' logged at 1797209049902 (08:44:09 GMT+0800)
...
[5a0ab112][ADB] Running 'adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release'
（此后无输出，返回 shell 提示符 → appium.sh 已退出）
```

- Appium 在 `08:44:09` 仍在处理创建 session 的请求，卡在 Note9 的 `getprop`（60s `adbExecTimeout`）；随后进程消失、端口无监听。**Appium 退出原因无独立日志（无 `~/.appium/*.log`、`journal` 无 appium/OOM 记录、无 systemd 单元），判定为【推断】。**

---

## 3. 恢复过程（严格按任务 §2 顺序）

| 步骤 | 时间（CST） | 面板 | 动作 | 结果 |
|---|---|---|---|---|
| 1 | `10:07:25` | `w1:p9` | 诊断 `pgrep appium` / `ss :4723` / `uptime` | 无 appium 进程、无 4723 监听、主机 up 180 天 |
| 2 | `10:08:07` | `w1:p9` | adb 连通性探针 `timeout 20 adb -s … shell getprop` | Note9=`10` `rc=0`；emu=`13` `rc=0`；两台 `device` |
| 3 | `10:08:17` | **`w1:p1`** | `./appium.sh` | 新进程 `1707058`(`/bin/bash ./appium.sh`)、`1707061`(`node …/appium`) |
| 4 | `10:08:25` | `w1:p9` | 轮询 `/status` | 1s 内 **200 + `ready:true`**（build 2.13.1）；adb 两台 `device` |
| 5 | `10:09:18`→`10:09:43` | `w1:pB` / `w1:p9` | 旧进程 `C-c` 两次 → 卡在 `threading._shutdown`；改 `kill -TERM 1651707 1651704 1651679` | TERM 后 **1s 内全部退出** |
| 6 | `10:09:47` | **`w1:pB`** | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh` | 新进程 `1708031`(`10:09:50`)、`1708051`(`10:09:51`)、`1708055`(`10:09:51`) |
| 7 | `10:10:04` | 日志 | `logger 设置完成` → `10:10:05 开始主监控循环`；旧日志轮转为 `UShareIPlay_2026-12-14_08-44-11.log` | 新 `UShareIPlay.log` 从 `10:10:04` 起 |
| 8 | `10:10:29` / `10:14:14` | `w1:p9` | 快照 B / C | 进程稳定、Appium 200、adb 两台、日志活跃、W/E/TB=0 |

> Appium 与 SharePlay 分别只在各自面板（`w1:p1` / `w1:pB`）下发命令；诊断/只读取数在 `w1:p9`。未对 `w1:pA`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1` 下发命令。

### 3.1 为什么必须 TERM 旧进程

- `C-c`（SIGINT）两次均打印 `KeyboardInterrupt` 栈，但进程停在 `threading._shutdown`（非 daemon 线程），未退出；`kill -TERM` 立即生效。
- 旧进程当时处于 `__main__.py` 的 `ServiceUnavailable` 退避循环（`await asyncio.sleep(backoff)`，`SERVICE_UNAVAILABLE_WINDOW_SECONDS=7200`、`MAX_RESTART_BACKOFF_SECONDS=300`），设计上会重试至多 2h；`Application stopped` 之后的重试提示只写到 **stdout（面板）**，不进日志文件，因此日志看起来“静默死亡”。详见巡检报告 §5 的 N4 观察项。

---

## 4. 快照 B / C（恢复后稳定性）

### 4.1 快照 B（`2026-12-14 10:10:29 CST`）

```text
PROCS：1708031/1708051/1708055（10:09:50/51）
APPIUM：1707058/1707061（10:08:17）；APPC=200 ready:true
ADB：emulator-5554 device；goldens-galaxy-note9…:5555 device
LOGSTAT=2026-12-14 10:10:29 6168 bytes / 81 lines
LOGTAIL：10:10:04 Timer manager started … 10:10:05 开始主监控循环
LOGCOUNTS records=81 D=7 I=74 W=0 E=0 C=0 TB=0
PAUSE_GREP（空）
```

### 4.2 快照 C（收尾，`2026-12-14 10:14:14 CST`）

```text
CSTART
2026-12-14 10:14:14 CST
HEAD=1634fc73136cf06d6547871451d7aaa12dbd419d fix(run32): … (#585)
GS_BEGIN
 M appium.sh
?? "-o pid=,stat=,etime=,lstart=,cmd= -p 1651679 -p 1651704 -p 1651707"   ← 非本轮脚本创建，见 §9
?? 260
?? 300
GS_END
PROCS_BEGIN
1707058 Mon Dec 14 10:08:17 2026   /bin/bash ./appium.sh
1707061 Mon Dec 14 10:08:17 2026   node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1708031 Mon Dec 14 10:09:50 2026   bash ./run.sh
1708051 Mon Dec 14 10:09:51 2026   uv run ushareiplay
1708055 Mon Dec 14 10:09:51 2026   …/.venv/bin/python3 …/bin/ushareiplay
PROCS_END
APPC=200
BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
emulator-5554          device ...
goldens-galaxy-note9.tail70818.ts.net:5555 device ...
ADB_END
LOGSTAT=2026-12-14 10:14:14.441024287 +0800 11101
LOGHEAD 12-14 10:10:04 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
LOGTAIL 12-14 10:14:14 [I]send_playing_message:123 - Hidden "雨にぬれても - 小野丽莎 …"
COUNTS records=130 D=27 I=103 W=0 E=0 C=0 TB=0
PAUSE 0
FIXCODE
  domain.py:202:            return {"error": self.error, "rejected": True}
  use_cases.py:261:                    and not result.get("rejected")
UPTIME 10:14:14 up 180 days, 8:12
CEND
```

### 4.3 稳定性结论（【已证实】）

- 快照 B/C 与恢复时间点一致：Appium `1707058/1707061` 自 `10:08:17`、服务 `1708031/1708051/1708055` 自 `10:09:50/51`，**无二次重启**。
- 新进程后日志持续推进（`10:11:21` 完成一次 `seat` 命令、`10:14:14` 与 `10:18:11` 均有 `send_playing_message`），W/E/TB 全 0。
- **最终复核（`10:20:01 CST`）**：`APPC=200 ready:true`、`ADB=2 devices`、`1707061/1708031/1708051/1708055` PID 与启动时间不变、`W=0 E=0 TB=0`；末条日志 `10:18:11`，静默 110s（<300s，活跃）。
- 远端运行树确认 #585 修复符号存在：`domain.py:202` 返回 `{"error":..., "rejected": True}`；`use_cases.py:261` 重试条件含 `and not result.get("rejected")`。

---

## 5. 运行态与 pause 历史（24h 窗口内）

24h 内 `Application stopped` / 启动轮转如下（节选，均【已证实】）：

```text
12-13 16:35:01 Application stopped          （P2：60s adbExec 超时）
12-13 19:54:07 logger 设置完成               （人工恢复）
12-13 19:57:06 Application stopped           （部署 #581 前人工停止）
12-13 19:57:47 logger 设置完成               （#581）
12-13 22:02:08 Application stopped           （P2：Note9 掉线，35× _init_driver）
12-13 22:26:54 logger 设置完成               （#581 重启，2.5min 后被暂停）
12-13 22:29:22 !stop → paused:True           （暂停到部署重启）
12-14 00:10:58 logger 设置完成               （#584）
12-14 05:54:33 Application stopped           （部署 #585 前人工停止）
12-14 05:55:40 logger 设置完成               （#585）
12-14 08:44:11 Application stopped           （P2 复发：Note9 adbExec 60s 超时 → Appium 退出）
12-14 10:10:04 logger 设置完成               （本轮恢复 #585）
```

- 人为 `!stop` 暂停（进程存活、不计停机）：`20:00:35–20:45:16`（2681s）、`20:47:06–20:57:19`（613s）、`22:29:22–00:10:45`（6083s，部署重启解除）。
- 本轮恢复后无任何 `!stop` / `paused` / `Application stopped`。

---

## 6. 恢复判定表（按任务 §2 顺序逐条）

| 判定点 | 事实 | 结论 |
|---|---|---|
| SharePlay 进程是否存在？ | 三件套仍在，但日志 `08:44:11 Application stopped`，主监控循环已退出 | **应用停机**；需重启 SharePlay |
| Appium 是否在跑？ | 无 `node …/appium` 进程、`4723` 无监听、`/status` 连接失败 | **不在**；在 `w1:p1` 执行 `./appium.sh` |
| adb 是否可用？ | 两台均 `device`，Note9/emu `getprop` 分别 `10`/`13`、`rc=0` | **可用**；继续启动 SharePlay |
| SharePlay 是否仍停？ | Appium 200 后仍无主监控循环 | 在 `w1:pB` 执行 `bash ./run.sh` |
| 恢复后是否稳定？ | 快照 B/C 同 PID、日志活跃、W/E/TB=0 | **恢复成功** |
| 是否处于 `!stop`？ | 当前日志 `toggle_paused|paused by !stop` = 0 | 未暂停 |

---

## 7. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 退出根因 | 【推断】 | 面板栈显示卡在 Note9 `getprop`；无 `~/.appium/*.log`、journal 无 appium/OOM、无 systemd 单元；无法区分“进程崩溃 / 被外部终止 / 静默退出”。 |
| Note9 链路为何在 08:44 超时 | 【推断】 | 08:44:07 adb 探针正常；可能是 Tailscale/adb 瞬时抖动；缺设备侧 adb/Tailscale 日志。 |
| 停机期间是否有未处理消息/指令 | 【未验证】 | 08:44–10:10 无服务进程，Soul 侧事件与 chat 落盘缺失；chat.log 在 08:16:12 后到 10:10:49 之间无记录。 |
| Appium 进程守护 | 【已证实无】 | `systemctl list-units | grep -iE 'appium|ushare'` = `no-systemd-unit`；无 crontab。 |

---

## 8. 本轮实际执行过的远端命令（只读 + 恢复）

全部经 `herdr --machine ushare-play-103 pane run/read/send-keys`：

```text
herdr ... pane list
herdr ... pane run w1:p9 "echo <b64>|base64 -d > /tmp/run33_snap.sh && bash /tmp/run33_snap.sh > /tmp/run33_snap.txt 2>&1"
herdr ... pane run w1:p9 "cat /tmp/run33_snap.txt"
herdr ... pane run w1:p9 "bash /tmp/diag33.sh > /tmp/diag33.txt 2>&1"
herdr ... pane run w1:p9 "bash /tmp/adbchk33.sh > /tmp/adbchk33.txt 2>&1"
herdr ... pane run w1:p1 "./appium.sh"                        # 恢复：Appium
herdr ... pane run w1:p9 "bash /tmp/waitappium33.sh > /tmp/waitappium33.txt 2>&1"
herdr ... pane send-keys w1:pB C-c                            # 旧进程 SIGINT（两次，未退出）
herdr ... pane run w1:p9 "bash /tmp/stop33.sh > /tmp/stop33.txt 2>&1"   # kill -TERM 旧进程
herdr ... pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"
herdr ... pane run w1:p9 "python3 /tmp/an33.py > /tmp/an33.out 2>&1"
herdr ... pane run w1:p9 "bash /tmp/snapC33.sh > /tmp/snapC33.txt 2>&1"
herdr ... pane run w1:p9 "bash /tmp/grep33.sh > /tmp/grep33.txt 2>&1"
herdr ... pane run w1:p9 "bash /tmp/pre844_33.sh > /tmp/pre844_33.txt 2>&1"
```

远端 `/tmp` 只读分析文件：`run33_snap.sh`、`run33_snap.txt`、`run33_snapB.txt`、`diag33.sh/.txt`、`adbchk33.sh/.txt`、`waitappium33.sh/.txt`、`stop33.sh/.txt`、`an33.py/.out`、`grep33.sh/.txt`、`grep2_33.sh/.txt`、`snapC33.sh/.txt`、`pre844_33.sh/.txt`、`appium_body33*.json`。

---

## 9. 未做的事（约束）与异常观察

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留），未 reset/checkout/stash/clean/`git pull`；未创建/删除 `260`、`300`；未改代码、未提交、未推送、未关 issue。
- 恢复仅限：`w1:p1` 启动 Appium、`w1:p9` 对旧进程 `kill -TERM`、`w1:pB` 启动 SharePlay；未 kill 任何无关进程。
- **异常观察（非本轮脚本创建）**：快照 A 时 `git status` 仅有 ` M appium.sh` + `?? 260` + `?? 300`；快照 C 时多出未跟踪文件 `?? "-o pid=,stat=,etime=,lstart=,cmd= -p 1651679 -p 1651704 -p 1651707"`。该文件名形似一条 `ps -o …` 参数被误当作重定向目标；本轮脚本只写 `/tmp`，未有任何仓库内重定向，故判定为分析期间**并发操作**产生。按最小改动原则未删除，**留待协调者/运维确认后清理**。
