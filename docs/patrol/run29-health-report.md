# run29 巡检第一步：健康检查（只读取证，无恢复动作）

- Run id：`run_111b13b04f37`；主控 task：`task_0343919552b5`；dispatch：`ctx_4620b252a0de`。
- 时间基准：远端 `2026-12-13 20:06:40 → 20:13:09 CST`（`date +%Z` = `CST`，UTC+08:00），共取三次快照（20:06:40 / 20:07:29 / 20:13:09）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未向 Appium/服务面板注入文本、未改远端仓库文件（含 `appium.sh`）、未重启任何进程、未 `git pull`/reset/checkout/stash/clean**。
- 远端仓库 HEAD：`cf8fed78`（`fix(run28): 收口实时窗口重排导致的自身消息/系统通知重复落盘 (#581)`，提交时间 `2026-12-13 15:59:14 +0800`）；`git status --short` 仅 ` M appium.sh`（历史遗留，原样保留）。
- 面板实时快照（`pane list`，20:06 取）：`w1:p1` Appium（标题 `./appium.sh`）、`w1:pB` 服务（`./run.sh`）、`w1:p9` 仓库 shell、`w1:p5`/`w1:pA`/`w1:pC` logs shell、`w1:p3` chat tail、`w1:p6` sqlite_web。**本轮未向 `w1:p1` / `w1:pB` 下发任何命令。**
- 分档口径沿用 run24–run28：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据（三次快照 20:06:40 / 20:07:29 / 20:13:09 CST） |
|---|---|---|
| Appium | **健康，未重启** | `GET http://127.0.0.1:4723/status` → HTTP **200**，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`；进程 `1521347` (`/bin/bash ./appium.sh`) 与 `1521356` (`node …/appium`) 均起于 `19:53:03`，三次快照完全一致 |
| adb | **online，两台均 `device`** | `emulator-5554 device …`、`goldens-galaxy-note9.tail70818.ts.net:5555 device …`；无 offline/unauthorized |
| SharePlay 进程 | **三进程存活，未重启** | `1522176 bash ./run.sh` @ `19:57:16`、`1522202 uv run ushareiplay` @ `19:57:17`、`1522205 python …/bin/ushareiplay` @ `19:57:17`，三次快照一致 |
| SharePlay 运行态 | **被人为 `!stop` 暂停，非停机** | 服务日志末行 `20:00:35 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop`；`20:00:12 [C]_console_input:173 - !stop`、`[C]toggle_paused:285 - paused: True`。`w1:pB` 面板末屏同为 `paused by !stop` |
| 主日志 | **因暂停停止推进**（非崩溃） | `UShareIPlay.log` 20:00:35 后不再增长；三次快照 size 均 `20845`、mtime 均 `20:00:35` |
| 是否触发停机恢复 | **否** | Appium 正常、adb 两台 `device`、SharePlay 三进程存活；未在 `w1:p1`/`w1:pB` 下发任何命令 |
| 本轮是否动进程/改文件 | **否** | 健康检查全部只读；远端仅新增 `/tmp` 只读分析脚本与输出 |

> 一句话：**服务进程健康（Appium 200/ready、adb 两台 `device`、SharePlay 三进程自 19:57 存活且未重启）；运行循环是被人为在控制台执行 `!stop` 暂停（20:00:12），不是停机或崩溃，按规则未做任何恢复/恢复注入。**

---

## 1. 初始健康快照 A（只读，`w1:p9`）

时间戳：`2026-12-13 20:06:40 CST`（脚本内 `date`）。脚本 `/tmp/snap29.sh`（base64 上传，20 行）。

```text
HBSTART
2026-12-13 20:06:40 CST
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
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
LOGSTAT
2026-12-13 20:00:35.682895176 +0800 20845
LOGTAIL
        at java.lang.Thread.run(Thread.java:919)

12-13 20:00:31 [I]execute_command_messages:439 - 1/1 commands processed
12-13 20:00:31 [I]pause:60 - Timer manager paused
12-13 20:00:35 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop
HBSEND
```

要点：

- `APPIUM_CODE=200` 且 body `ready:true` → Appium **健康**。
- `appium.sh`（1521347）与 `node …/appium`（1521356）进程树完整，起于 19:53:03。
- SharePlay 三件套 PID `1522176/1522202/1522205`，启动时间 `19:57:16/17` → 新构建（#581）的部署启动。
- `adb devices -l` 两台目标均 `device`，无 offline/unauthorized。
- `git status --short` 仍为历史遗留 ` M appium.sh`（按约束未 touch）。
- 主日志末行停在 `20:00:35`，原因见 §3。

---

## 2. 稳定性复核：快照 B / C（只读，`w1:p9`）

### 2.1 快照 B（`2026-12-13 20:07:29 CST`）

```text
HBSTART
2026-12-13 20:07:29 CST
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
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
LOGSTAT
2026-12-13 20:00:35.682895176 +0800 20845
LOGTAIL
        at java.lang.Thread.run(Thread.java:919)

12-13 20:00:31 [I]execute_command_messages:439 - 1/1 commands processed
12-13 20:00:31 [I]pause:60 - Timer manager paused
12-13 20:00:35 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop
HBSEND
```

### 2.2 快照 C（`2026-12-13 20:13:09 CST`，距 A 约 6 分 29 秒）

```text
HBSTART
2026-12-13 20:13:09 CST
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
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
LOGSTAT
2026-12-13 20:00:35.682895176 +0800 20845
LOGTAIL
        at java.lang.Thread.run(Thread.java:919)

12-13 20:00:31 [I]execute_command_messages:439 - 1/1 commands processed
12-13 20:00:31 [I]pause:60 - Timer manager paused
12-13 20:00:35 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop
HBSEND
```

- 三次快照 **PID 与启动时间全部一致**（Appium `1521347/1521356` @ 19:53:03；SharePlay `1522176/1522202/1522205` @ 19:57:16/17）→ 期间无重启、无崩溃。
- `/status` 三次均 200/ready；adb 两台三次均 `device`。
- 主日志三次均 `20845` 字节、mtime `20:00:35` → 不是 log 停摆，而是运行时被 `!stop` 暂停后不再产生记录（见 §3）。

---

## 3. 运行态：`!stop` 人为暂停（【已证实】）

服务日志与 `w1:pB` 面板末屏共同证明：运行循环在 `20:00:12` 被人为在控制台执行 `!stop` 暂停，不是崩溃、不是停机。

```text
12-13 19:58:34 [C]_console_input:173 - /skip
...
12-13 20:00:12 [C]_console_input:173 - !stop
12-13 20:00:12 [C]toggle_paused:285 - paused: True
12-13 20:00:31 [I]execute_command_messages:439 - 1/1 commands processed
12-13 20:00:31 [I]pause:60 - Timer manager paused
12-13 20:00:35 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop
```

- `_console_input:173` 是控制台输入（不是房间聊天），`toggle_paused:285 - paused: True` 是 `!stop` 的正常落点。
- 同一窗口内 `19:54:07 → 19:57:06` 还有一轮人工操作：`19:55:22` / `19:56:28` 两次 `/skip`、`19:56:32` `!stop`（pause）、`19:56:35` 再次 `!stop`（resume）、`19:57:06` `Entering console mode …` 后 `Application stopped`；`19:57:47` 新进程启动，即 #581 的部署重启。
- **按任务铁律，未向 `w1:pB` 注入任何命令，也没有尝试恢复（`!stop` 是暂停不是停机；恢复动作仅针对进程停止）**。

---

## 4. 恢复判定（按任务 §3 顺序逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| 1. Appium 停了吗？ | `curl /status` → **200**、`ready:true`；进程 `1521347/1521356` 存活（起于 19:53:03） | **未停**，不在 `w1:p1` 下发 `./appium.sh` |
| 2. Appium 正常但 SharePlay 停了吗？ | 进程表存在 `bash ./run.sh` 1522176 + `uv run ushareiplay` 1522202 + `python …ushareiplay` 1522205 | **未停**，不在 `w1:pB` 下发 `./run.sh` |
| 3. SharePlay 进程活着？ | 是（自 19:57 存活，三次快照未变） | **不重启**；运行循环只是 `!stop` 暂停 |
| adb 建链单独验证 | 仅在「Appium 停」时才需要；Appium 正常，故未触发 | 不适用；`adb devices -l` 两台均 `device` 作为正向旁证 |

**结论（【已证实】）：本轮未触发任何恢复动作。没有在 `w1:p1`/`w1:pB` 下发任何命令，没有 kill/启动任何进程，也没有解除 `!stop` 暂停。**

---

## 5. 部署与代码校验（只读）

- 远端 HEAD `cf8fed78`，提交时间 `2026-12-13 15:59:14 +0800`；`git status --short` 仅 ` M appium.sh`。
- run28 N1 去重修复已进入远端运行代码（`grep` 于 20:13:01 CST）：

```text
354:            if not from_backfill and self._is_own_or_system_echo(content, result, is_own):
505:    def _is_own_or_system_echo(self, content: str, result, is_own: bool) -> bool:
```

- run25 P2 的 `adbExecTimeout` 60s 也仍在运行代码中：

```text
150:APPIUM_ADB_EXEC_TIMEOUT_MS = 60_000
386:        options.set_capability("adbExecTimeout", APPIUM_ADB_EXEC_TIMEOUT_MS)
```

- 结论【已证实】：远端运行的正是 `cf8fed78`，`_is_own_or_system_echo`（#581）与 `APPIUM_ADB_EXEC_TIMEOUT_MS=60_000`（#580）均已生效。

---

## 6. 24h 内与本轮健康相关的重启/停机事实（只读复核，详见巡检报告）

- `logger 设置完成` 6 次启动：`21:12:38`、`00:10:28`、`01:29:27`、`16:08:45`、`19:54:07`、`19:57:47`。
- `Application stopped` 3 次：`23:07:42`（旧构建 adbExec 20s 失败后退出）、`16:35:01`（新构建 adbExec 60s 仍超时后退出）、`19:57:06`（推断为部署前人工 Ctrl+C）。
- 两段停机空档：`23:07:42 → 00:10:28`（3766s ≈ 63min）、`16:35:01 → 19:54:07`（11946s ≈ 3h19m）。
- 均在本轮快照之前，且 `19:54:07` 起已人工恢复；本轮 20:06 后进程稳定。

---

## 7. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| `!stop` 的发出者与意图 | 【推断】 | 日志明确是控制台输入 `[C]_console_input`，但无法从日志判断是谁、为何暂停；未注入、未询问远端终端。 |
| 暂停期间暂停是否会被自动解除 | 【未验证】 | 进程存活，但无自动恢复机制；本轮结束时仍为 paused。 |
| 新构建 #581 的功能健康度 | 【未验证】 | 部署后仅运行 2m48s（19:57:47→20:00:35）即被 `!stop` 暂停，样本不足以判定回归。 |
| 16:35 停机是自动退出还是人工终止 | 【推断】 | 有 2 次 `_init_driver` E（16:34:58 / 16:35:00）+ `stop:401 Application stopped`，无 uncaught traceback；无法区分自动退出与人工 Ctrl+C。 |
| Appium 进程守护 | 【未验证】 | `appium.sh` 前台启动，无 systemd/supervisor；本轮未崩溃，未观察拉起行为。 |

---

## 8. 本轮实际执行过的远端命令清单

全部经 `herdr --machine ushare-play-103 pane run/read`，主要在 `w1:p9`（仓库 shell）、`w1:pC`（logs shell）执行；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**（`w1:pB` 仅 `pane read`）。

```text
herdr --machine ushare-play-103 pane list
herdr ... pane run w1:p9 "echo <b64> | base64 -d > /tmp/snap29.sh && bash /tmp/snap29.sh > /tmp/snap29a.out 2>&1 && echo DONE29A"
herdr ... pane run w1:p9 "bash /tmp/snap29.sh > /tmp/snap29b.out 2>&1 && echo DONE29B"
herdr ... pane run w1:p9 "bash /tmp/snap29.sh > /tmp/snap29c.out 2>&1 && echo DONE29C"
herdr ... pane run w1:pC "echo <b64> | base64 -d > /tmp/ls29.sh && bash /tmp/ls29.sh > /tmp/ls29.out 2>&1"
herdr ... pane run w1:pC "python3 /tmp/an29.py '12-12 20:07:00' '12-13 19:57:47' > /tmp/an29.out 2>&1"
herdr ... pane run w1:pC "echo <b64> | base64 -d > /tmp/ctx29.sh && bash /tmp/ctx29.sh > /tmp/ctx29.out 2>&1"
herdr ... pane run w1:pC "echo <b64> | base64 -d > /tmp/ctx29b.sh && bash /tmp/ctx29b.sh > /tmp/ctx29b.out 2>&1"
herdr ... pane run w1:pC "python3 /tmp/stab29b.py > /tmp/stab29b.out 2>&1"
herdr ... pane run w1:pC "python3 /tmp/chat29.py > /tmp/chat29.out 2>&1"
herdr ... pane run w1:pC "echo <b64> | base64 -d > /tmp/code29.sh && bash /tmp/code29.sh"
herdr ... pane read w1:pB --lines 12
```

写入的临时文件（仅远端 `/tmp`，只读分析用）：`/tmp/snap29.sh`、`/tmp/snap29a.out`、`/tmp/snap29b.out`、`/tmp/snap29c.out`、`/tmp/appium_body29.json`、`/tmp/ls29.sh`、`/tmp/ls29.out`、`/tmp/an29.py`、`/tmp/an29.out`、`/tmp/ctx29.sh`、`/tmp/ctx29.out`、`/tmp/ctx29b.sh`、`/tmp/ctx29b.out`、`/tmp/stab29.py`、`/tmp/stab29.out`、`/tmp/stab29b.py`、`/tmp/stab29b.out`、`/tmp/chat29.py`、`/tmp/chat29.out`、`/tmp/code29.sh`、`/tmp/dbg29.py`。

---

## 9. 未做的事（约束）

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留）；未 reset/checkout/stash/clean/`git pull`。
- 未重启本已健康的 Appium / SharePlay；未向 `w1:p1` / `w1:pB` 注入普通文本或命令；未解除 `!stop` 暂停。
- 未改代码、未提交、未部署、未建 PR；本报告未 `git add` / `git commit`（由收尾阶段统一归档）。
