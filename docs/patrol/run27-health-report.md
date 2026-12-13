# run27 巡检第一步：健康检查（只读取证，无恢复动作）

- Run id：`run_4adedfd89b`；主控 task：`task_ddd66eae0213`；dispatch：`ctx_b25073869770`。
- 时间基准：远端 `2026-12-13 10:06:42 → 10:11:21 CST`（`date +%Z` = `CST`，UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未向 Appium/服务面板注入普通文本、未改远端仓库文件（含 `appium.sh`）、未重启任何进程、未 `git pull`/reset/checkout/stash/clean**。
- 远端仓库 HEAD：`d3e8feb3`（`fix(run25): 收口座位面板重扫死循环与周期性 WARNING (#580)`，即 run25 合并部署提交 `d3e8feb34df6a715a45942849c48f82bea111101`）；`git status --short` 仅 ` M appium.sh`（历史遗留，原样保留）。
- 面板实时快照（`pane list`）：`w1:p1` Appium（标题 `./appium.sh`）、`w1:pB` 服务（`bash ./run.sh`）、`w1:p9` 仓库 shell、`w1:pA`/`w1:pC`/`w1:p5` logs shell、`w1:p3` chat tail、`w1:p6` sqlite_web。**本轮未向 `w1:p1` / `w1:pB` 下发任何命令。**
- 分档口径沿用 run24/run25/run26：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据（快照 10:06:42 / 10:11:21 CST） |
|---|---|---|
| Appium | **健康，未重启** | `GET http://127.0.0.1:4723/status` → HTTP **200**，`{"value":{"ready":true,...,"version":"2.13.1"}}`；进程 `1258755` (`/bin/bash ./appium.sh`) 起于 `00:06:34`、`1258763` (`node …/appium`) 起于 `00:06:35`，两次快照完全一致 |
| adb | **online，两台均 `device`** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 offline/unauthorized |
| SharePlay | **在跑，未重启、未启动** | `1276939 bash ./run.sh` @ `01:29:12`、`1276966 uv run ushareiplay` @ `01:29:13`、`1276969 python …/bin/ushareiplay` @ `01:29:13`，两次快照 PID/时间一致 |
| 主日志 | **在推进** | `UShareIPlay.log` 末行 `10:05:06` → `10:08:06`，size `177539` → `177687` 字节，mtime 同步；距第二次取数约 3m15s，属正常空闲 |
| 是否触发终止条件 | **未触发** | Appium 本就正常、adb 两台 `device`，无需恢复 |
| 本轮是否动进程/改文件 | **否** | 健康检查全部只读；远端仅新增 `/tmp` 分析脚本与输出 |

> 一句话：**服务当前健康，Appium 200/ready、adb 两台 `device`、SharePlay 新构建三进程自 01:29 存活且未重启，主循环持续输出；本轮未触发任何恢复动作。**

---

## 1. 初始健康快照（只读，`w1:p9`）

时间戳：`2026-12-13 10:06:42 CST`（脚本内 `date`）。脚本 `/tmp/snap27.sh`（base64 上传，22 行）。

原始输出：

```text
HBSTART
2026-12-13 10:06:42 CST
HEAD=d3e8feb3
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1276939 Sun Dec 13 01:29:12 2026 bash ./run.sh
1276966 Sun Dec 13 01:29:13 2026 uv run ushareiplay
1276969 Sun Dec 13 01:29:13 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1277027 Sun Dec 13 01:29:18 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
1461651 Tue Sep 22 16:33:22 2026 adb -L tcp:5037 fork-server server --reply-fd 4
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
LOGSTAT
2026-12-13 10:05:06.497948921 +0800 177539
LOGTAIL
12-13 10:02:39 [I]dispatch_intake:354 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: R&B
12-13 10:05:06 [I]send_playing_message:123 - Hidden "필요해 (Need You) (需要你) (solo ver.) - aiiyh • 필요해 (solo ver.)(Need You) (需要你) 2007-03-22"
HBSEND
```

要点：

- `APPIUM_CODE=200` 且 body `ready:true` → Appium **健康**（非 `000`、非 404）。
- `ps` 同时存在 `appium.sh`（1258755）与 `node …/appium`（1258763）→ Appium 进程树完整。
- SharePlay 三件套 PID `1276939/1276966/1276969`，启动时间 `01:29:12/13`，与 run25 部署记录一致 → **未重启**。
- `adb devices -l` 两台目标均 `device`，无 offline/unauthorized。
- `git status --short` 仍为历史遗留 ` M appium.sh`（按约束未 touch）。

---

## 2. 恢复判定（按任务 §3.1 顺序逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| 1. Appium 停了吗？ | `curl /status` → **200**、`ready:true`；进程 `1258755/1258763` 存活 | **未停**，不重启 Appium，未在 `w1:p1` 下发 `./appium.sh` |
| 2. Appium 正常但 SharePlay 停了吗？ | 进程表存在 `bash ./run.sh` 1276939 + `uv run ushareiplay` 1276966 + `python …ushareiplay` 1276969 | **未停**，未在 `w1:pB` 下发 `./run.sh` |
| 3. SharePlay 进程活着？ | 是（三进程自 01:29 存活，主日志持续推进） | **不重启**；本任务无需观察退避重连 |
| adb 建链单独验证 | 仅在「Appium 停」时才需要；Appium 正常，故未触发 | 不适用；`adb devices -l` 两台均 `device` 作为正向旁证 |

**结论（【已证实】）：本轮未触发任何恢复动作。没有在 `w1:p1`/`w1:pB` 下发任何命令，没有 kill/启动任何进程。**

---

## 3. 事后复核（只读，`w1:p9`）

时间戳：`2026-12-13 10:11:21 CST`。

```text
HBSTART
2026-12-13 10:11:21 CST
HEAD=d3e8feb3
GIT_STATUS_BEGIN
 M appium.sh
GIT_STATUS_END
PROCS_BEGIN
 331827 Thu Dec 10 16:15:39 2026 io.appium.settings
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
1276939 Sun Dec 13 01:29:12 2026 bash ./run.sh
1276966 Sun Dec 13 01:29:13 2026 uv run ushareiplay
1276969 Sun Dec 13 01:29:13 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1277027 Sun Dec 13 01:29:18 2026 .../adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument ...
1461651 Tue Sep 22 16:33:22 2026 adb -L tcp:5037 fork-server server --reply-fd 4
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
LOGSTAT
2026-12-13 10:08:06.170733595 +0800 177687
LOGTAIL
12-13 10:05:06 [I]send_playing_message:123 - Hidden "필요해 (Need You) (需要你) (solo ver.) - aiiyh • 필요해 (solo ver.)(Need You) (需要你) 2007-03-22"
12-13 10:08:06 [I]send_playing_message:123 - Hidden "Happy - Pharrell Williams • Despicable Me 2 (Original Motion Picture Soundtrack) 2013-12-16"
HBSEND
```

- 两次快照（10:06:42 vs 10:11:21）：**PID 与启动时间全部一致**（Appium `1258755/1258763`、SharePlay `1276939/1276966/1276969`）→ 期间无重启、无崩溃。
- `/status` 仍 200/ready；adb 两台仍 `device`。
- 主日志由 `10:05:06`（177539 B）推进到 `10:08:06`（177687 B）；距取数约 3m15s。对照本轮段 B 最大空闲 **585s（9m45s，已证实为一条长曲目播放间隔）**，该空闲属正常静默。

---

## 4. 部署代码校验（只读，佐证 P2 修复在远端生效）

时间戳：`2026-12-13 10:11:20 CST`，`grep` 远端 `src/ushareiplay/bootstrap/container.py`：

```text
2026-12-13 10:11:20 CST
146:# Appium 的 adbExecTimeout 默认只有 20s。2026-12-12 23:06 对 Tailscale 设备的一条
150:APPIUM_ADB_EXEC_TIMEOUT_MS = 60_000
386:        options.set_capability("adbExecTimeout", APPIUM_ADB_EXEC_TIMEOUT_MS)
```

结论【已证实】：run25 P2 的客户端修复（`adbExecTimeout` 20s → 60s）**确实在远端运行代码中**，与 HEAD `d3e8feb3` 一致。

---

## 5. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| 远端 Appium 若 `uncaughtException` 退出后是否有守护拉起 | 【未验证】 | `appium.sh` 直接前台启动，无 systemd/supervisor；本轮 Appium 未崩溃，未观察到拉起行为，也未改远端。 |
| 未来是否还会发生 >60s 的 adb 慢命令 | 【未验证】 | 仅确认阈值已抬到 60s；外部 Tailscale/adb 链路抖动不可控。 |
| 两次快照之间（5 分钟内）是否发生过瞬时重试 | 【推断】 | 仅能从进程表与服务日志判断无重启；面板级瞬时输出未逐条取证。 |
| `close_button_1` 是否在所有弹窗类型中都缺失 | 【未验证】 | 本轮段 B 6/6 均回退 `close_button` 成功，但未取 UI dump 判断是选择器漂移还是设计内变体。 |
| 段 B `_handle_occupied_seat` seat 10 未识别占用者的运行时根因 | 【未验证】 | 仅有日志时序（展开后立即检查 → "No occupant"，随后 `accompany_user` 找到同一用户）；未做 UI dump。 |

---

## 6. 本轮实际执行过的远端命令清单

全部经 `herdr --machine ushare-play-103 pane run/read/send-keys`，主要在 `w1:p9`（仓库 shell）、`w1:pA`/`w1:pC`（logs shell）执行；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**。

```text
herdr --machine ushare-play-103 pane list
herdr ... pane read w1:p9 --source recent-unwrapped --lines 15/20/5
herdr ... pane read w1:pA --source recent-unwrapped --lines N     # 多次回读
herdr ... pane read w1:pC --source recent-unwrapped --lines N     # 多次回读
# 上传只读快照脚本并执行两次
herdr ... pane run w1:p9 "echo <base64> | base64 -d > /tmp/snap27.sh && wc -l /tmp/snap27.sh"
herdr ... pane run w1:p9 "bash /tmp/snap27.sh"                    # 10:06:42 / 10:11:21
# 日志分析脚本（上传到 /tmp，输出重定向到 /tmp）
herdr ... pane run w1:pA "echo <base64> | base64 -d > /tmp/an27.py && wc -l /tmp/an27.py"
herdr ... pane run w1:pA "python3 /tmp/an27.py > /tmp/an27.out"
herdr ... pane run w1:pA "cat /tmp/an27.out"
herdr ... pane run w1:pA "echo <base64> | base64 -d > /tmp/an27b.py && python3 /tmp/an27b.py > /tmp/an27b.out"
herdr ... pane run w1:pA "cat /tmp/an27b.out"
herdr ... pane run w1:pC "echo <base64> | base64 -d > /tmp/chat27.py && python3 /tmp/chat27.py > /tmp/chat27.out"
herdr ... pane run w1:pC "cat /tmp/chat27.out"
# 取证 / 交叉验证
herdr ... pane run w1:pC "pgrep -af an27.py"
herdr ... pane run w1:pC "pkill -f an27.py"        # 终止首版全量扫描（531 文件/372MB，过慢）
herdr ... pane run w1:pC "pkill -f chat27.py"
herdr ... pane run w1:pC "ls -lh /home/tony/github.com/forchain/logs | tail -5"
herdr ... pane run w1:pC "du -sh /home/tony/github.com/forchain/logs; ls /home/tony/github.com/forchain/logs/UShareIPlay*.log | wc -l"
herdr ... pane run w1:pC "wc -l /home/tony/github.com/forchain/logs/chat.log"
herdr ... pane run w1:pC "ls -lh /home/tony/github.com/forchain/logs/chat*"
herdr ... pane run w1:pA "head -3 /home/tony/github.com/forchain/logs/chat.log"
herdr ... pane run w1:pA "grep -n 'avatar\|ensure_synced\|react_to_page\|_toggle\|Room profile\|No events triggered\|座位面板' /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-13_01-26-17.log | head -30"
herdr ... pane run w1:pC "grep -n 'logger' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -6"
herdr ... pane run w1:pA "grep -nE '12-13 08:4[0-9]|12-13 09:0[0-9]' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -100"
herdr ... pane run w1:pA "grep -nE '12-13 09:0[5-9]' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -70"
herdr ... pane run w1:pC "grep -nE '12-13 06:2[0-9]|12-13 06:3[0-2]' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -50"
herdr ... pane run w1:pA "grep -n 'Online users count mismatch' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr ... pane run w1:pC "grep -n 'room_name_in_dialog' /home/tony/github.com/forchain/logs/UShareIPlay.log | head -20"
herdr ... pane run w1:pA "date '+%F %T %Z' && grep -n 'adbExecTimeout\|APPIUM_ADB_EXEC_TIMEOUT_MS' /home/tony/github.com/forchain/UShareIPlay/src/ushareiplay/bootstrap/container.py"
herdr ... pane run w1:p9 "git -C /home/tony/github.com/forchain/UShareIPlay log --oneline -1"
herdr ... pane send-keys w1:p9 q                    # 退出 git pager
herdr ... pane run w1:pA "herdr --version 2>/dev/null; echo ok"   # 误入的无害探针（仅打印版本/ok，无副作用）
```

写入的临时文件（仅远端 `/tmp`，只读分析用）：`/tmp/snap27.sh`、`/tmp/appium_body27.json`、`/tmp/an27.py`、`/tmp/an27.out`、`/tmp/an27b.py`、`/tmp/an27b.out`、`/tmp/chat27.py`、`/tmp/chat27.out`。

---

## 7. 未做的事（约束）

- 未 ssh/scp/rsync；未 `herdr session attach`；未 `pane focus`；未 `herdr server stop`。
- 未修改远端 `appium.sh`（`M appium.sh` 原样保留）；未 reset/checkout/stash/clean/`git pull`。
- 未重启本已健康的 Appium / SharePlay；未向 `w1:p1` / `w1:pB` 注入普通文本或命令。
- 未改代码、未提交、未部署、未建 PR；本报告未 `git add` / `git commit`（由收尾阶段统一归档）。
