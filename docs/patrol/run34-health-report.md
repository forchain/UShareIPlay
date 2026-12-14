# run34 巡检第一步：健康检查（本轮发生一次真实停机，已按序恢复）

- 主控 task：`task_e5caed75dc3b`；dispatch：`ctx_6f590cb2a92a`；run id：`run_9d3f3b1f1378`；轮次：run34。
- 时间基准：远端 `2026-12-14 15:07:36 CST`（快照 A，恢复前）→ `15:10:47 CST`（恢复后校验）→ `15:15:41 CST`（收尾）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane list/run/read/wait-output`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未改远端仓库文件、未 reset/checkout/stash/clean/`git pull`、未关 issue**。
- 远端仓库：分支 `main`，HEAD `540da846`（`fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583) (#586)`）；`git status --short` 为 ` M appium.sh` + `?? 260` + `?? 300`（历史遗留，保持原样）。
- 分档沿用 run24–run33：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **否 → 已恢复** | 快照 A：主日志停于 `12:21:27 Application stopped`；Appium 无 `node …/appium`、`127.0.0.1:4723` 无监听（`APPC=000`）。恢复后 `APPC=200 ready:true`、服务三件套新 PID、日志持续推进。 |
| 是否触发恢复 | **是**（按任务 §4 顺序：Appium 先、SharePlay 后） | ① `w1:p1` 执行 `./appium.sh`（`15:09:23`，PID `1768470/1768477`）；② adb 复核两台均 `device`；③ `kill -TERM` 旧三件套（`15:09:47`，1s 内退出）；④ `w1:pB` 执行 `bash ./run.sh`（`15:10:17`，新 PID `1768755/1768783/1768786`，`logger 15:10:30`、`主监控循环 15:10:31`）。 |
| 停机时长 | **10143s ≈ 2h49m03s** | 最后一条 `Application stopped` `12:21:27` → 恢复段首条 `logger 设置完成` `15:10:30`。与 gap 计算（10143s）一致。 |
| 停机根因 | **P2 复发（第 3 次）** | `12:21:24` Note9 `adbExec` 60s `getprop ro.build.version.release` 超时 → `12:21:26` `RemoteDisconnected` → `12:21:27 Application stopped`；Appium `appium.sh` 在 `w1:p1` 回到 shell 提示符（进程退出）。与 run33 的 `08:44` 同一签名。 |
| Appium | **恢复后健康** | `curl /status` = **200**，`{"value":{"ready":true,…, "build":{"version":"2.13.1"}}}`；`1768470`(`/bin/bash ./appium.sh`)、`1768477`(`node …/appium`) 均起于 `15:09:23`。 |
| adb | **两台 online** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；`adb connect` = `already connected`（15:08:19 探针）。 |
| SharePlay | **已重启并运行** | `1768755 bash ./run.sh`、`1768783 uv run ushareiplay`、`1768786 …/python3 …/bin/ushareiplay`，均 `15:10:17`；`15:10:31 开始主监控循环`；至 `15:15:41` 同 PID，无二次重启。 |
| 旧进程处理 | **SIGTERM，1s 内退出** | 旧三件套 `1732114/1732140/1732143`（起于 `11:42:02`）已进入终态（面板最后一行 `[main]Service unavailable for 7200s, exit.`），但进程仍存活（非 daemon 线程阻塞，见 O17）。`kill -TERM` 后 `all-gone`。 |
| 当前日志 | **活跃，W/E/TB=0** | 新 `UShareIPlay.log` mtime `15:13:36`、size `15154`；收尾 `COUNTS total=170 D=48 I=121 W=0 E=0 C=1 TB=0`；末条 `15:13:36`，距收尾 `15:15:41` 静默 125s（<300s）。 |
| 暂停态 | **未暂停** | `grep toggle_paused|paused by !stop|Application stopped` = **0**。 |
| 是否改远端文件 | **否** | 仅 `/tmp` 只读脚本/输出；未触碰 ` M appium.sh`、`260`、`300`、`config.local.yaml`。 |
| 远端 HEAD | `540da846`（#586） | 快照 A 与收尾一致。**较 run33 的 `1634fc73`(#585) 已前进一个构建。** |

> 一句话：**远端 `540da84`(#586) 于 `12:21:27` 因 Appium（Note9 adbExec 60s 超时）失效而 `Application stopped`，形成 10143s（2h49m03s）停机；旧进程虽存活但已到 `Service unavailable for 7200s, exit.` 终态。本轮按序在 `w1:p1` 重启 Appium、`w1:p9` `kill -TERM` 旧三件套、`w1:pB` 重启 SharePlay 后恢复，收尾 `APPC=200/ready`、adb 两台 `device`、日志活跃、W/E/TB=0、未暂停。**

---

## 1. 面板清单（`pane list`，15:07 取）

| 面板 | 标题 / 用途 | cwd |
|---|---|---|
| `w1:p1` | 仓库 shell；**本轮为 Appium 面板**（run33 时标题为 `./appium.sh`，因 appium.sh 已退出，标题已重置为普通 shell） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `cd … && bash ./run.sh`（SharePlay 服务；**本轮用于恢复**）；取快照时 focused | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` | 仓库 shell（快照/分析脚本执行处） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pA` | 仓库 shell（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pC` | logs shell（日志目录，未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db … --port 8888`（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（不使用，未动） | `/home/tony/github.com/forchain/ChainerTrader` |

> 认面板方式：`w1:pB` 的标题匹配 `bash ./run.sh`（服务面板）；Appium 面板本轮无 `./appium.sh` 标题（因进程已退出），依据「run33 在 `w1:p1` 启动 Appium + `w1:p1` 尾部显示 Appium session 创建日志」判定 `w1:p1` 为 Appium 面板。所有只读取数在 `w1:p9`。

---

## 2. 快照 A（恢复前，`2026-12-14 15:07:36 CST`）

```text
HSTART
2026-12-14 15:07:36 CST
UPTIME= 15:07:36 up 180 days, 13:05, 11 users,  load average: 0.15, 0.29, 0.26
HEAD=540da846 fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583) (#586)
GS_BEGIN
 M appium.sh
?? 260
?? 300
GS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1732114 Mon Dec 14 11:42:02 2026 bash ./run.sh
1732140 Mon Dec 14 11:42:03 2026 uv run ushareiplay
1732143 Mon Dec 14 11:42:03 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 .../bin/ushareiplay
PROCS_END
APP_PATHC=000
APP_BODY=
ADB_BEGIN
emulator-5554          device product:lineage_waydroid_x86_64 ...
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F ...
ADB_END
LOGSTAT=2026-12-14 12:21:27.062805219 +0800 80830
LOGTAIL_BEGIN
12-14 12:10:41 [I]send_playing_message:123 - Hidden "我有权投 - 谷祖琳 ..."
12-14 12:21:24 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败: ... getprop ... timed out after 60000ms ...
12-14 12:21:26 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败: ... RemoteDisconnected ...
12-14 12:21:27 [I]stop:407 - Application stopped
LOGTAIL_END
COUNTS total=844 D=352 I=468 W=14 E=2 C=8 TB=0
PAUSE_BEGIN
910:12-14 12:21:27 [I]stop:407 - Application stopped
PAUSE_END
```

- **要点**：SharePlay 三件套进程仍在（`1732114/1732140/1732143`，起于 `11:42:02`），但应用已 `12:21:27 Application stopped`，属"进程残留 + 应用停机"。主日志 mtime 停在 `12:21:27`（静默约 2h46m）。
- `APP_PATHC=000`、`ss -ltnp | grep 4723` = `no-listener-4723`、无 `node …/appium` 进程 → **Appium 确认不在**。
- `uptime` = `up 180 days, 13:05` → 主机未重启，排除整机重启导致进程消失。

### 2.1 精确进程/监听探针（`15:08:19`，`w1:p9`）

```text
PID 1732114 PPID 4183315 STARTED Mon Dec 14 11:42:02 2026 ELAPSED 03:26:16 STAT S+  bash ./run.sh
PID 1732140 PPID 1732114 STARTED Mon Dec 14 11:42:03 2026 ELAPSED 03:26:14 STAT Sl+ uv run ushareiplay
PID 1732143 PPID 1732140 STARTED Mon Dec 14 11:42:03 2026 ELAPSED 03:26:14 STAT Sl+ .../python3 .../bin/ushareiplay
pgrep 'node|appium' → 仅 io.appium.settings（设备侧），无 node appium server
ss :4723 → no-listener-4723
adb connect goldens-galaxy-note9…:5555 → already connected
adb devices -l → emulator-5554 device；goldens-galaxy-note9…:5555 device
appium.sh = #!/bin/bash / adb connect …:5555 / appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload  （单次执行，无循环）
run.sh = 预检后 uv run ushareiplay "$@"（前置检查 + adb 兜底连接）
```

### 2.2 服务面板 stdout（`w1:pB`，只读）

服务面板最后输出为 `Appium 连接检测失败…` → `[main]Service unavailable (…[Errno 111] Connection refused…), retry in 300s` 反复，最终：

```text
[main]Service unavailable for 7200s, exit.
```

- 即 `__main__.py` 的 `ServiceUnavailable` 退避窗口（`SERVICE_UNAVAILABLE_WINDOW_SECONDS=7200`）已耗尽并打印 `exit.`，但进程仍存活（非 daemon 线程阻塞，见巡检报告 O17）。
- 这些重试/退出提示**只写 stdout（面板），不进日志文件**，故 `12:21:27` 后主日志完全静默 —— N4 本轮再次复现。

### 2.3 Appium 面板尾部（`w1:p1`，只读）

```text
[AndroidUiautomator2Driver@7215] Creating session with W3C capabilities: { "appium:platformVersion":"10", "appium:deviceName":"10.147.18.245:5555", "appium:adbExecTimeout":60000, "appium:appPackage":"cn.soulapp.android", … }
[43914e63] Session created with session id: 43914e63-…
[43914e63][ADB] Running '…/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release'
tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $     ← 回到 shell 提示符，appium.sh 已退出
```

- Appium 在创建 Note9 session 时卡在 `getprop`（`adbExecTimeout=60000`），随后进程退出、`4723` 无监听。**Appium 退出原因无独立日志（无 `~/.appium/*.log`、journal 无 appium/OOM），判定为【推断】。**

---

## 3. 恢复过程（严格按任务 §4 顺序）

| 步骤 | 时间（CST） | 面板 | 动作 | 结果 |
|---|---|---|---|---|
| 0 | `15:07:36` | `w1:p9` | 只读快照 A + 探针 | Appium 无进程/无监听；服务三件套存活但 `12:21:27 Application stopped`；adb 两台 `device` |
| 1 | `15:08:19` | `w1:p9` | `adb connect Note9` + `adb devices -l` | `already connected`；两台均 `device` → **adb 正常，允许继续启动** |
| 2 | `15:09:23` | **`w1:p1`** | `./appium.sh` | 新进程 `1768470`(`/bin/bash ./appium.sh`)、`1768477`(`node …/appium`) |
| 3 | `15:09:34` | `w1:p9` | 轮询 `/status` | **200 + `ready:true`**（build 2.13.1），第 1 次尝试即就绪 |
| 4 | `15:09:47` | `w1:p9` | `kill -TERM 1732143 1732140 1732114` | `after TERM` = `all-gone`，`pgrep` = `none`（1s 内退出） |
| 5 | `15:10:17` | **`w1:pB`** | `cd …/UShareIPlay && bash ./run.sh` | 新进程 `1768755`(`15:10:17`)、`1768783`(`15:10:17`)、`1768786`(`15:10:17`) |
| 6 | `15:10:30` / `15:10:31` | 日志 | 新日志轮转 + `logger 设置完成` → `开始主监控循环` | 新 `UShareIPlay.log` 从 `15:10:30` 起；旧日志轮转为 `UShareIPlay_2026-12-14_12-21-27.log` |
| 7 | `15:10:45` / `15:10:47` | `w1:p9` | 校验 | 新日志活跃、`W=0 E=0 C=0 TB=0`、`APPC=200`、adb 两台 device |
| 8 | `15:15:41` | `w1:p9` | 收尾快照 | 同 PID、`APPC=200`、日志活跃（`15:13:36`）、`W=0 E=0 TB=0`、`PAUSE=0` |

> Appium 与 SharePlay 分别只在各自面板（`w1:p1` / `w1:pB`）下发命令；诊断/只读取数与 `kill -TERM` 在 `w1:p9`。未对 `w1:pA`/`w1:p5`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1` 下发命令。

### 3.1 为什么用 SIGTERM（不用 C-c）

- 旧三件套（`11:42` 起的 `1732114/1732140/1732143`）已处于 `Service unavailable for 7200s, exit.` 终态但未真正退出（非 daemon 线程阻塞，O17 特征）。`C-c`(SIGINT) 历史经验会卡在 `threading._shutdown`，故直接用 `kill -TERM`，实测 1s 内 `all-gone`。

---

## 4. 恢复后稳定性（快照 B / C）

### 4.1 快照 B（`2026-12-14 15:10:47 CST`）

```text
PS: 1768470/1768477 appium @15:09:23；1768755/1768783/1768786 @15:10:17
APPC=200  {"value":{"ready":true,…,"build":{"version":"2.13.1"}}}
ADB: emulator-5554 device；goldens-galaxy-note9…:5555 device
LOGSTAT 2026-12-14 15:10:47 6813
LOGHEAD 12-14 15:10:30 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
LOOPSTART 12-14 15:10:31 [I]start_monitoring:330 - 开始主监控循环...
COUNTS total=86 D=11 I=75 W=0 E=0 C=0 TB=0
```

### 4.2 快照 C（收尾，`2026-12-14 15:15:41 CST`）

```text
FSTART
2026-12-14 15:15:41 CST
--- PS ---
1768470 Mon Dec 14 15:09:23 2026 /bin/bash ./appium.sh
1768477 Mon Dec 14 15:09:23 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1768755 Mon Dec 14 15:10:17 2026 bash ./run.sh
1768783 Mon Dec 14 15:10:17 2026 uv run ushareiplay
1768786 Mon Dec 14 15:10:17 2026 …/.venv/bin/python3 …/bin/ushareiplay
APPC=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
--- ADB ---
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
--- LOGSTAT ---
2026-12-14 15:13:36.103756025 +0800 15154
--- TAIL ---
12-14 15:13:34 [I]ensure_chat_window_closed:70 - Chat window closed successfully via click outside
12-14 15:13:34 [D]acquire:101 - [ui_lock] released: chat_backfill
12-14 15:13:36 [I]focus_count:122 - Focus count updated: 5 -> 6
COUNTS total=170 D=48 I=121 W=0 E=0 C=1 TB=0
PAUSE=0
FEND
```

### 4.3 稳定性结论（【已证实】）

- 快照 B/C 同 PID：Appium `1768470/1768477` 自 `15:09:23`、服务 `1768755/1768783/1768786` 自 `15:10:17`，**无二次重启**。
- 恢复后日志持续推进（`15:10:31` 主监控循环 → `15:13:36` 仍在产日志），`W/E/TB` 全 0，未暂停。
- 末条 `15:13:36` 距收尾 `15:15:41` 静默 125s（<300s，活跃）。

---

## 5. 构建 / 部署时间线（`git reflog`，本轮新增证据）

```text
540da846 HEAD@{2026-12-14 11:41:10 +0800}: pull --ff-only origin main: Fast-forward   (#586)
1634fc73 HEAD@{2026-12-14 05:53:48 +0800}: pull --ff-only origin main: Fast-forward   (#585)
768ec45c HEAD@{2026-12-14 00:10:25 +0800}: pull --ff-only origin main: Fast-forward   (#584)
cf8fed78 HEAD@{2026-12-13 16:07:16 +0800}: pull --ff-only origin main: Fast-forward
```

- `540da84` commit 时间 `11:40:19`，`11:41:10` 拉取，`11:42:02` 进程启动 → **当前构建 = #586（`540da84`）**，覆盖 `11:42:16 → 12:21:27`（崩溃前）与 `15:10:30 → 现在`（本轮恢复）。
- run33 的 #585（`1634fc73`）在本轮窗口内完整覆盖：`05:55:40→08:44:11`（主段，崩溃）+ `10:10:04→11:39:35`（run33 恢复段延续）。

---

## 6. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| Appium 退出根因 | 【推断】 | `p1` 卡在 Note9 `getprop`（`adbExecTimeout=60000`）后进程消失；无 `~/.appium/*.log`、journal 无 appium/OOM、无 systemd 单元；无法区分"崩溃 / 被外部终止 / 静默退出"。 |
| Note9 链路为何在 `12:21` 超时 | 【推断】 | `11:48` adb 探针两台正常；`12:21:24` 起 `getprop` 60s 超时；缺设备侧 adb/Tailscale 日志。 |
| 停机期间是否有未处理消息/指令 | 【未验证】 | `12:21:27–15:10:30` 无服务进程；Soul 侧事件与 chat 落盘缺失（chat.log 在 `12:10:48` 后到 `15:11:17` 之间无记录）。 |
| Appium 进程守护 | 【已证实无】 | `no-systemd-unit`、无 crontab；恢复靠人工（N2）。 |
| 进程为何在 `exit.` 后仍存活 | 【推断】 | 非 daemon 线程阻塞（O17）；`kill -TERM` 才退出。 |

---

## 7. 本轮实际执行过的远端命令（只读 + 恢复）

全部经 `herdr --machine ushare-play-103 pane list/run/read/wait-output`：

```text
herdr ... pane list
herdr ... pane run w1:p9 "echo <b64>|base64 -d > /tmp/run34_snap.sh && bash /tmp/run34_snap.sh > /tmp/run34_snap.txt 2>&1 && cat /tmp/run34_snap.txt"   # 快照 A
herdr ... pane read w1:pB --source recent-unwrapped --lines 60        # 服务面板 stdout
herdr ... pane read w1:p1 --source recent-unwrapped --lines 40        # Appium 面板尾
herdr ... pane run w1:p9 "…/probe34.sh > /tmp/probe34.txt …"          # 精确进程/监听/adb
herdr ... pane run w1:p1 "./appium.sh"                                # 恢复：Appium
herdr ... pane run w1:p9 "…/waitappium34.sh …"                        # 轮询 /status
herdr ... pane run w1:p9 "…/kill34.sh …"                              # kill -TERM 旧三件套
herdr ... pane run w1:pB "cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh"   # 恢复：SharePlay
herdr ... pane run w1:p9 "…/verify34.sh …"; "…/verify34b.sh …"        # 恢复后校验
herdr ... pane run w1:p9 "…/gitprobe34.sh …"                          # git reflog / chat 格式
herdr ... pane run w1:p9 "python3 /tmp/an34.py > /tmp/an34.out"       # 24h 日志复核
herdr ... pane run w1:p9 "python3 /tmp/chatfocus34.py …"              # chat 回声聚焦
herdr ... pane run w1:p9 "…/finalcheck34.sh …"                        # 收尾健康快照
```

远端 `/tmp` 只读分析文件：`run34_snap.sh/.txt`、`probe34.sh/.txt`、`waitappium34.sh/.txt`、`kill34.sh/.txt`、`verify34.sh/.txt`、`verify34b.sh/.txt`、`gitprobe34.sh/.txt`、`an34.py/.out`、`chatfocus34.py/.out`、`finalcheck34.sh/.txt`、`appium_body34.json`、`appst34*.json`、`af34.json`。

---

## 8. 未做的事（约束）与异常观察

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留），未 reset/checkout/stash/clean/`git pull`；未创建/删除 `260`、`300`；未改代码、未提交、未推送、未关 issue。
- 恢复仅限：`w1:p1` 启动 Appium、`w1:p9` 对旧三件套 `kill -TERM`、`w1:pB` 启动 SharePlay；未 kill 任何无关进程（orca 自身进程 `831883/832031` 等保持不动）。
- 本轮**未观察到** run33 §9 提到的可疑未跟踪文件（当前 `git status` 仍为 ` M appium.sh` + `?? 260` + `?? 300`，无额外文件）。
