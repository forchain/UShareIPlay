# run26 巡检第一步：健康检查（只读取证，无恢复动作）

- Run id：`run_ab6e7a7ffec4`；主控 task：`task_bf5bea1f12e9`；dispatch：`ctx_a5abc1f74a0f`。
- 时间基准：远端 `2026-12-13 05:09:37 → 05:13:41 CST`（`date +%Z` = `CST`，UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部操作只走 `herdr --machine ushare-play-103 pane run/read`；**未 ssh / scp / rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未向 Appium/服务面板注入普通文本、未改远端任何文件（含 `appium.sh`）、未重启任何进程、未 `git pull`/reset/checkout/stash/clean**。
- 远端仓库 HEAD：`d3e8feb3`（= run25 合并部署提交 `d3e8feb34df6a715a45942849c48f82bea111101`，PR #580）；`git status --short` 仅 ` M appium.sh`（历史遗留，原样保留）。
- 分档口径沿用 run24/run25：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据（快照 05:09:37 / 05:13:41 CST） |
|---|---|---|
| Appium | **健康，未重启** | `GET http://127.0.0.1:4723/status` → HTTP **200**，`{"value":{"ready":true,...}}`，build `2.13.1`；进程 `1258755` (`/bin/bash ./appium.sh`) 起于 `00:06:34`、`1258763` (`node …/appium`) 起于 `00:06:35`，两次快照一致 |
| adb | **online，两台均 `device`** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 offline/unauthorized |
| SharePlay | **在跑，未重启、未启动** | `1276939 bash ./run.sh` @ `01:29:12`、`1276966 uv run ushareiplay` @ `01:29:13`、`1276969 python …/bin/ushareiplay` @ `01:29:13`，两次快照 PID/时间一致 |
| 主日志 | **在推进** | `UShareIPlay.log` 末行 `12-13 05:09:44`，mtime `05:09:44 +0800`，size 已增至 82581 字节；距取数时约 4 分钟属正常空闲（观测到的正常空闲最长 455s） |
| 是否触发终止条件 | **未触发** | Appium 本就正常、adb 建链正常，无需恢复；无终止理由 |
| 本轮是否动进程 | **否** | 健康检查全部只读；Appium/SharePlay 均原样运行 |

> 一句话：**服务当前健康，Appium 200/ready、adb 两台 device、SharePlay 新构建三进程自 01:29 存活，主循环持续输出；本轮无需任何恢复动作。**

---

## 1. 初始健康快照（只读，`w1:pA`）

时间戳：`2026-12-13 05:09:37 CST`（脚本内 `date`）。脚本 `/tmp/snap26.sh`（base64 上传，20 行）。

原始输出：

```text
HBSTART
2026-12-13 05:09:37 CST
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
1277002 Sun Dec 13 01:29:15 2026 .../adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 logcat -v threadtime
1277027 Sun Dec 13 01:29:18 2026 .../adb ... shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
1461651 Tue Sep 22 16:33:22 2026 adb -L tcp:5037 fork-server server --reply-fd 4
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
ADB_BEGIN
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

ADB_END
HBEND
```

要点：

- `APPIUM_CODE=200` 且 body `ready:true` → Appium **健康**（非 `000`、非 404）。
- `ps` 中同时存在 `appium.sh`（1258755）与 `node …/appium`（1258763）→ Appium 进程树完整，未崩溃。
- SharePlay 三件套 `bash ./run.sh` / `uv run ushareiplay` / `python …/bin/ushareiplay` PID `1276939/1276966/1276969`，启动时间 `01:29:12/13`，与 run25 部署报告记录完全一致 → **未重启**。
- `adb devices -l` 两台目标均 `device`，无 offline/unauthorized。
- `git status --short` 仍为历史遗留 ` M appium.sh`（按约束未 touch）。

---

## 2. 恢复判定（按任务 §3.1 顺序逐条判定）

| 判定点 | 事实 | 结论 |
|---|---|---|
| 1. Appium 停了吗？ | `curl /status` → **200**、`ready:true`；进程 `1258755/1258763` 存活 | **未停**，**不重启 Appium**，也不需要在 `w1:p1` 下发 `./appium.sh` |
| 2. Appium 正常但 SharePlay 停了吗？ | 进程表存在 `bash ./run.sh` 1276939 + `uv run ushareiplay` 1276966 + `python …ushareiplay` 1276969 | **未停**，**不启动 SharePlay**（未在 `w1:pB` 下发 `./run.sh`） |
| 3. SharePlay 进程活着？ | 是（三进程自 01:29 存活，主日志持续推进） | **不重启**；本任务无需观察退避重连 |
| adb 建链单独验证 | 本步骤仅在「Appium 停」时才需要；Appium 正常，故未触发 | 不适用；但 `adb devices -l` 两台均 `device` 作为正向旁证 |

**结论（【已证实】）：本轮未触发任何恢复动作。没有在 `w1:p1`/`w1:pB` 下发任何命令，没有 kill/启动任何进程。**

---

## 3. 恢复后 / 事后复核（只读，`w1:pA`）

时间戳：`2026-12-13 05:13:41 CST`。

```text
HBSTART
2026-12-13 05:13:41 CST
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
1276969 Sun Dec 13 01:29:13 2026 .../.venv/bin/python3 .../bin/ushareiplay
...
PROCS_END
APPIUM_CODE=200
APPIUM_BODY={"value":{"ready":true,...}}
ADB_BEGIN
emulator-5554          device ...
goldens-galaxy-note9.tail70818.ts.net:5555 device ...
ADB_END
```

主日志推进（`tail -n 2`）：

```text
12-13 05:07:35 [I]send_playing_message:123 - Hidden "Kreisler - Schön Rosmarin ..."
12-13 05:09:44 [I]send_playing_message:123 - Hidden "4 Impromptus - D. 935 ..."
2026-12-13 05:09:44.187677001 +0800 82581
```

- 两次快照 `05:09:37` vs `05:13:41`：**PID 与启动时间全部一致**（Appium `1258755/1258763`、SharePlay `1276939/1276966/1276969`）→ 期间无重启、无崩溃。
- `/status` 仍 200/ready。
- 主日志末行 `05:09:44`，mtime 同步；距取数约 4 分钟。对照本轮新构建段的服务日志连续性分析（§run26-patrol-report §2.3）最大正常空闲 **455s（7.5 分钟）**，因此这段空闲属正常静默，不是停摆。

---

## 4. 部署代码校验（只读，佐证 P2 修复在远端生效）

时间戳：`2026-12-13 05:10:45 CST`，`grep` 远端 `src/ushareiplay/bootstrap/container.py`：

```text
2026-12-13 05:10:45 CST
146:# Appium 的 adbExecTimeout 默认只有 20s。2026-12-12 23:06 对 Tailscale 设备的一条
150:APPIUM_ADB_EXEC_TIMEOUT_MS = 60_000
386:        options.set_capability("adbExecTimeout", APPIUM_ADB_EXEC_TIMEOUT_MS)
2026-12-13 05:09:44.187677001 +0800 82581
```

结论【已证实】：run25 P2 的客户端修复（`adbExecTimeout` 20s → 60s）**确实在远端运行代码中**，与 HEAD `d3e8feb3` 一致。

---

## 5. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| 远端 Appium 若 `uncaughtException` 退出后是否有守护拉起 | 【未验证】 | `appium.sh` 直接前台启动，无 systemd/supervisor；本轮 Appium 未崩溃，未观察到拉起行为，也未改远端。 |
| 未来是否还会发生 >60s 的 adb 慢命令 | 【未验证】 | 仅确认阈值已抬到 60s；外部 Tailscale/adb 链路抖动不可控。 |
| 4–5 分钟日志空闲期间是否发生过瞬时重试 | 【推断】 | 仅能从服务日志/进程表判断无重启；面板级瞬时输出未逐条取证。 |

---

## 6. 本轮实际执行过的远端命令清单

全部经 `herdr --machine ushare-play-103 pane run/read`，在 `w1:pA`（仓库 shell）/`w1:pC`（logs shell）执行；`w1:p1`（Appium）、`w1:pB`（服务）**未下发任何命令**。

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read  w1:pA --source recent-unwrapped --lines N
herdr --machine ushare-play-103 pane read  w1:pB --source recent-unwrapped --lines 30
herdr --machine ushare-play-103 pane read  w1:pC --source recent-unwrapped --lines N
# 转义探针（确认只有 `;` 会被转义、管道可用）
herdr ... pane run w1:pA "echo probe_alpha | tr a-z A-Z"
# 上传只读快照脚本并执行
herdr ... pane run w1:pA "echo <base64> | base64 -d > /tmp/snap26.sh && wc -l /tmp/snap26.sh"
herdr ... pane run w1:pA "bash /tmp/snap26.sh"
herdr ... pane run w1:pA "bash /tmp/inv26.sh"          # 日志目录/代码/尾部清单
herdr ... pane run w1:pA "date '+%F %T %Z'; grep -n 'adbExecTimeout\|APPIUM_ADB_EXEC_TIMEOUT_MS' src/ushareiplay/bootstrap/container.py; stat -c '%y %s' .../UShareIPlay.log"
herdr ... pane run w1:pA "tail -n 2 .../UShareIPlay.log; stat -c '%y %s' .../UShareIPlay.log"
```

写入的临时文件（仅 `/tmp`，只读分析用）：`/tmp/snap26.sh`、`/tmp/inv26.sh`、`/tmp/an26.py`、`/tmp/an26b.py`、`/tmp/an26.out`、`/tmp/an26b.out`。

未做的事（约束）：未 ssh/scp/rsync、未 `herdr session attach`、未 `pane focus`、未 `herdr server stop`、未改远端 `appium.sh`、未 `git pull`、未 reset/checkout/stash/clean、未重启本已健康的进程、未向 `w1:p1`/`w1:pB` 注入普通文本、未提交本报告。
