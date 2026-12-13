# run30 巡检第一步：健康检查（只读取证，无恢复动作）

- 主控 task：`task_16bb925e6ba0`；dispatch：`ctx_2d585624e392`；轮次：run30。
- 时间基准：远端 `2026-12-13 21:38:05 → 21:50:05 CST`（`date +%Z` = `CST`，UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未向 Appium/服务面板注入任何文本、未改远端仓库文件（含 `appium.sh`）、未重启任何进程、未 `git pull`/reset/checkout/stash/clean**。
- 远端仓库 HEAD：`cf8fed78`（`fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)`）；`git status --short` 仅 ` M appium.sh`（历史遗留，原样未 touch）。
- 分档沿用 run24–run29：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据（快照 B/C/D，21:38:41 / 21:44:41 / 21:48:40 CST） |
|---|---|---|
| Appium | **健康，未重启** | 三次快照 `GET http://127.0.0.1:4723/status` 均 HTTP **200**、`{"value":{"ready":true,...}}`；进程 `1521347` (`/bin/bash ./appium.sh`) 与 `1521356` (`node …/appium`) 均起于 `19:53:03` |
| adb | **online，两台均 `device`** | `emulator-5554 device …`、`goldens-galaxy-note9.tail70818.ts.net:5555 device …`；无 offline/unauthorized |
| SharePlay 进程 | **存活，未重启** | `1522176 bash ./run.sh` @ `19:57:16`、`1522202 uv run ushareiplay` @ `19:57:17`、`1522205 python …/ushareiplay` @ `19:57:17`，三次快照一致 |
| SharePlay 运行态 | **运行中（当前未被暂停）** | 主日志持续增长：21:37:42 → 21:44:41 → 21:48:46 → 21:49:27；`21:50:20` 仍在执行 `command:seat` / `seat_check` 并刷新日志 |
| 人为暂停/恢复 | **运行期多次 toggle，当前为运行态** | 控制台记录：`20:00:12 !stop → paused:True`、`20:45:16 !stop → paused:False`、`20:46:58 !stop → True`、`20:58:15 !stop → False`、`21:01:27/30` 一来一回、`21:21:46/50` 一来一回；`21:09:00` / `21:21:32` 的 `!start` 在已运行态为空操作（无 `toggle_paused` 落点） |
| 是否触发停机恢复 | **否** | Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 19:57 存活；未在 `w1:p1` / `w1:pB` 下发任何命令 |
| 本轮是否动进程/改文件 | **否** | 仅只读；远端新增文件都在 `/tmp` |

> 一句话：**服务健康且正在运行：Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 19:57 未重启；20:00:12 的 `!stop` 已在 20:45:16 恢复，之后又有几轮控制台 toggle，当前为运行态。按规则未做任何恢复动作。**

---

## 1. 面板清单（`pane list`，21:38 取，ID 与 run29 一致）

| 面板 | 标题 / 用途 |
|---|---|
| `w1:p1` | `./appium.sh`（Appium） |
| `w1:pB` | `./run.sh`（SharePlay 服务，**本轮未下发命令**） |
| `w1:p9` | 仓库 shell（`~/github.com/forchain/UShareIPlay`，快照脚本在此执行） |
| `w1:p5` / `w1:pA` / `w1:pC` | `~/github.com/forchain/logs` shell（日志分析在此执行） |
| `w1:p3` | `tail -f ../logs/chat.log` |
| `w1:p6` | `sqlite_web ./data/soul_bot.db` |

## 2. 三次稳定性快照（只读，`w1:p9`）

### 2.1 快照 B（`2026-12-13 21:38:41 CST`）

```text
HBSTART
2026-12-13 21:38:41 CST
HEAD=cf8fed78 fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1521347 Sun Dec 13 19:53:03 2026 /bin/bash ./appium.sh
1521356 Sun Dec 13 19:53:03 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1522176 Sun Dec 13 19:57:16 2026 bash ./run.sh
1522202 Sun Dec 13 19:57:17 2026 uv run ushareiplay
1522205 Sun Dec 13 19:57:17 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1533674 Sun Dec 13 20:58:26 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
ADB_END
LOGSTAT
2026-12-13 21:37:42.661164877 +0800 103007
HBSEND
```

### 2.2 快照 C（`2026-12-13 21:44:41 CST`，距 B 6m00s）

```text
HBSTART
2026-12-13 21:44:41 CST
HEAD=cf8fed78 fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1521347 Sun Dec 13 19:53:03 2026 /bin/bash ./appium.sh
1521356 Sun Dec 13 19:53:03 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1522176 Sun Dec 13 19:57:16 2026 bash ./run.sh
1522202 Sun Dec 13 19:57:17 2026 uv run ushareiplay
1522205 Sun Dec 13 19:57:17 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1533674 Sun Dec 13 20:58:26 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
ADB_END
LOGSTAT
2026-12-13 21:44:41.691741079 +0800 110102
HBSEND
```

### 2.3 快照 D（`2026-12-13 21:48:40 CST`，距 C 3m59s）

```text
HBSTART
2026-12-13 21:48:40 CST
HEAD=cf8fed78 fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1521347 Sun Dec 13 19:53:03 2026 /bin/bash ./appium.sh
1521356 Sun Dec 13 19:53:03 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1522176 Sun Dec 13 19:57:16 2026 bash ./run.sh
1522202 Sun Dec 13 19:57:17 2026 uv run ushareiplay
1522205 Sun Dec 13 19:57:17 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1533674 Sun Dec 13 20:58:26 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
ADB_END
LOGSTAT
2026-12-13 21:48:46.812484136 +0800 117312
HBSEND
```

### 2.4 附加快照 E（`2026-12-13 21:50:05 CST`，非正式三次之一）

同一组 PID/启动时间、`APPIUM_CODE=200`、adb 两台 `device` 全部复现；`LOGSTAT` 为 `21:49:27 117897`，`LOGTAIL` 末段为 `21:48:45` 的在线用户刷新与进入命令入队：

```text
12-13 21:48:45 [I]update_online_users:242 - Updated online users list: 5 users
12-13 21:48:45 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-13 21:48:45 [I]user_count:111 - User count updated: 3 -> 5
12-13 21:48:45 [I]_log_info:335 - 进入命令触发 (ctx=无), 为 Outlier 入队 1 条命令
12-13 21:48:45 [D]acquire:95 - [ui_lock] acquired: seat_check:9
```

随后直接核验（21:50:38）：

```text
2026-12-13 21:50:38 CST
-rw-rw-r-- 1 tony tony 119258 Dec 13 21:50 ../logs/UShareIPlay.log
12-13 21:50:20 [D]acquire:101 - [ui_lock] released: command:seat
12-13 21:50:20 [I]execute_command_messages:439 - 1/1 commands processed
12-13 21:50:20 [D]acquire:95 - [ui_lock] acquired: seat_check:9
12-13 21:50:22 [I]expand:349 - Expanded seat panel
```

→ **主日志持续增长、命令持续执行，确认运行态。**

### 2.5 稳定性结论（【已证实】）

- B/C/D 三次快照 **PID 与启动时间完全一致**：Appium `1521347/1521356` @ `19:53:03`；SharePlay `1522176/1522202/1522205` @ `19:57:16/17`。期间**无重启、无崩溃**。
- `/status` 三次均 200/ready；`adb devices -l` 三次两台均 `device`。
- 主日志三次 size 连续增长（103007 → 110102 → 117312），mtime 与快照时间对齐 → 运行循环正常。
- `1533674` 是 Appium UiAutomator2 instrumentation 的常驻 adb 子进程（起于 20:58:26），属正常驱动会话，不是业务进程。

---

## 3. 运行态与 pause 历史（【已证实】）

`_console_input` / `toggle_paused` 在 `../logs/UShareIPlay.log` 的完整记录（本轮窗口内）：

```text
19:58:34 [C] _console_input - /skip
20:00:12 [C] _console_input - !stop      → 20:00:12 toggle_paused paused: True
20:45:16 [C] _console_input - !stop      → 20:45:16 toggle_paused paused: False   （恢复）
20:46:58 [C] _console_input - !stop      → 20:46:58 toggle_paused paused: True
20:47:06     _process_events_once - Stopping event processing: runtime is paused by !stop
20:57:19 [C] _console_input - /info
20:58:15 [C] _console_input - !stop      → 20:58:15 toggle_paused paused: False   （恢复）
21:01:19 [C] _console_input - /info
21:01:27 [C] _console_input - !stop      → 21:01:27 toggle_paused paused: True
21:01:30 [C] _console_input - !stop      → 21:01:30 toggle_paused paused: False
21:01:59 [C] _console_input - /info
21:02:14 [C] _console_input - /playlist
21:06:57 [C] _console_input - /info
21:07:12 [C] _console_input - :info
21:07:45 [C] _console_input - :info
21:09:00 [C] _console_input - !start       （已运行，无 toggle 落点）
21:11:18 [C] _console_input - /info
21:11:32 [C] _console_input - /info
21:18:57 [C] _console_input - /skip
21:20:14 [C] _console_input - /skip
21:21:24 [C] _console_input - /skip
21:21:32 [C] _console_input - !start       （已运行，无 toggle 落点）
21:21:46 [C] _console_input - !stop      → 21:21:46 toggle_paused paused: True
21:21:50 [C] _console_input - !stop      → 21:21:50 toggle_paused paused: False
21:21:57 [C] _console_input - /skip
21:34:13 / 21:34:31 [C] /info；21:35:05 [C] :info
```

- **当前运行态**：最后一次 toggle 为 `21:21:50 paused: False`；之后主日志持续记录命令执行到 `21:50:22`，无 `paused by !stop` 收尾行。
- **与任务背景的差异（【已证实】）**：任务描述称「20:21:32 有人执行 `!start`」，但远端日志在 `20:21:32` **没有**任何控制台输入记录；实际恢复发生在 `20:45:16`（通过 `!stop` toggle 到 `paused: False`）。本报告以日志为准。
- **非停机**：三进程自 19:57 一直存活，期间只是被控制台 toggle 暂停/恢复；`20:46:25` 有 `try_enter_existing_party: 派对关闭了` 与随后的 `_after_party_created`，属**房间业务事件**（重新建房），不是进程重启。

---

## 4. 恢复判定（按任务 §2 顺序逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| 1. SharePlay 进程是否不存在？ | `bash ./run.sh` 1522176、`uv run ushareiplay` 1522202、`python …ushareiplay` 1522205 均在，起于 19:57:16/17 | **不是停机**；日志末行不是 `paused by !stop`（当前运行态） |
| 2. Appium 是否在跑？ | `/status` 200/ready；`1521347/1521356` 存活 | **在跑**，未在 `w1:p1` 下发 `./appium.sh` |
| 3. Appium 正常但 SharePlay 停？ | SharePlay 三进程存活 | **未停**，未在 `w1:pB` 下发 `./run.sh` |
| adb 链路单独验证 | `adb devices -l` 两台均 `device`（三次快照一致） | 正向旁证；不触发恢复 |

**结论（【已证实】）：本轮未触发任何恢复动作。没有在 `w1:p1` / `w1:pB` 下发任何命令，没有 kill/启动任何进程，也没有尝试解除或施加 `!stop`。**

---

## 5. 日志路径修正（本轮新发现，影响后续巡检）

- 远端仓库根目录下的 `logs/` 是**空的陈旧目录**（`drwxr-xr-x 2 tony tony 4096 May 2 2026`），`logs/UShareIPlay*.log` 不存在。
- 实际日志目录是仓库**同级**的 `/home/tony/github.com/forchain/logs`（即仓库内的 `../logs`）；`UShareIPlay.log`、轮转文件、`chat.log` 都在那里。
- 快照 A（21:38:05）因沿用 `logs/` 相对路径，`LOGLIST/LOGSTAT/LOGTAIL` 为空；修正为 `../logs` 后 B/C/D/E 正常。**后续巡检请从仓库 shell 用 `../logs/...`，或直接在 `w1:pC`（cwd 即 logs 目录）用 `./...`。**

---

## 6. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| `!stop` / `!start` 的发出者与意图 | 【推断】 | 日志只证明是控制台输入 `[C]_console_input`，无法判断是谁、为何反复 toggle；未注入、未询问远端终端。 |
| `20:21:32 !start` 的说法 | 【已证实不存在】 | 远端日志无该时间的控制台输入；实际恢复在 20:45:16。 |
| 暂停期间是否会自动恢复 | 【未验证】 | 无自动恢复机制；当前由人工 toggle 恢复。 |
| #581 的功能健康度 | 【未验证】 | 本段虽已运行约 1h53m（19:57:47→21:50），但与 #581 强相关的「窗口重排回声」样本仍未复现；另有 21:34 的同秒重复现象（见巡检报告 N3），机制待定。 |
| Appium 进程守护 | 【未验证】 | `appium.sh` 前台启动，无 systemd/supervisor；本轮未崩溃，未观察拉起行为。 |

---

## 7. 本轮实际执行过的远端命令（只读）

全部经 `herdr --machine ushare-play-103 pane run/read`；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**。

```text
herdr --machine ushare-play-103 pane list
herdr ... pane run w1:p9  "echo <b64> | base64 -d > /tmp/snap30.sh && bash /tmp/snap30.sh > /tmp/snap30a.out 2>&1 && echo DONE30A"
herdr ... pane run w1:p9  "bash /tmp/snap30.sh > /tmp/snap30b.out 2>&1 && echo DONE30B && cat /tmp/snap30b.out"
herdr ... pane run w1:p9  "bash /tmp/snap30.sh > /tmp/snap30c.out 2>&1 && echo DONE30C"
herdr ... pane run w1:p9  "bash /tmp/snap30.sh > /tmp/snap30d.out 2>&1 && echo DONE30D"
herdr ... pane run w1:p9  "bash /tmp/snap30.sh > /tmp/snap30e.out 2>&1 && echo DONE30E"
herdr ... pane run w1:p9  "pwd; ls -ld logs ../logs; ls -lt ../logs/UShareIPlay*.log; stat -c '%y %s' ../logs/UShareIPlay.log; tail -3 ..."
herdr ... pane run w1:p9  "date; ls -lt ../logs/UShareIPlay*.log | head -4; wc -l ../logs/UShareIPlay.log; tail -12 ..."
herdr ... pane run w1:pC  "python3 /tmp/an30.py / /tmp/an30b.py / /tmp/per30.py / /tmp/chat30.py ..."
herdr ... pane read w1:pB --lines 12（仅读取服务面板末屏）
```

远端 `/tmp` 只读分析文件：`/tmp/snap30.sh`、`snap30a-e.out`、`/tmp/appium_body30.json`、`/tmp/an30.py`、`/tmp/an30b.py`、`/tmp/per30.py`、`/tmp/chat30.py` 及各自 `.out`、`/tmp/an30.out`、`/tmp/an30b.out`、`/tmp/chat30.out`。

## 8. 未做的事（约束）

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留）；未 reset/checkout/stash/clean/`git pull`。
- 未重启本已健康的 Appium / SharePlay；未向 `w1:p1` / `w1:pB` 注入普通文本或命令；未执行 `!stop` / `!start`。
- 未改代码、未提交、未部署、未建 PR；本报告与巡检报告仅在本地 `docs/patrol/` 归档（收尾阶段统一 commit）。
