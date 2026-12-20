# run65 巡检第一步：远端健康检查（当前构建 c0b9bfb / v0.352.4 两次快照；复检窗口出现 driver.request_timeout→reinit 恢复样本与 391s state.ready gap）

- 主控 task：`task_f4005f1c6f86`；dispatch：`ctx_876049bb789b`；run id：`run_a2386d67abe5`；轮次：run65（2026-12-20 20:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-20 20:11:59 CST`**（`/tmp/run65_snap1.out`）。
- 复检健康快照：**远端 `2026-12-20 20:30:12 CST`**（`/tmp/run65_snap2.out`；距首轮 **18m13s = 1,093s** ≥10min）。
- 当前构建：**`c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba`（tag `v0.352.4`，PR #605）**，远端进程自 **2026-12-20 11:47:05 CST** 起未重启（SharePlay PIDs `3752640/3752661/3752664`）；至快照 1 约 8h24m54s（30,294s），至快照 2 约 8h43m07s（31,387s）。当前日志 `logger 设置完成`=2、`Application stopped`=0，**无进程重启**。
- 本地 HEAD：`1a61c63`（`docs: 归档 run64 巡检报告`）= `origin/main`；本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。远端 HEAD 为 `c0b9bfb`（落后 docs 归档提交，属既定行为），**未改动远端**。
- 关联报告：[run65-patrol-report.md](./run65-patrol-report.md)。
- **重要发现（复检窗口 20:11:59 → 20:30:12）**：
  1. 服务进程/Appium/adb/状态全程正常，**无人工恢复**（SharePlay PIDs `3752640/3752661/3752664` 与 Appium PIDs `2880692/2880695` 快照 1/2 完全一致、Appium HTTP 200/`ready:true` v2.13.1、adb 双设备 `device`）。
  2. **20:18:16 `driver.request_timeout` WARNING（events）**：`method=get_page_source, op=read, elapsed_s=127.316`（> `config.yaml:719 http_timeout: 90`）。
  3. **20:21:59 → 20:22:34 自动 reinit 成功**：`driver.reinit.start`（attempt_index=1, blocked_seconds=127.316）→ `driver.reinit.ok`（duration_ms=35102）；`recovery.reinitialized`（retry=true, blocked_s=127.316, **dispatch_s=222.278**, elapsed_s=384.697）→ `recovery.retry`；无 `reinit.error`/`recovery.failed`/`retry_failed`，无 Traceback/ERROR；主日志 20:22:34 `_on_driver_reinit:525` INFO；uiautomator2 adb 进程由 `3752720`（11:47:12）换为 `3880791`（20:22:19）。
  4. **`state.ready` gap = 391s（20:16:08 → 20:22:39，无暂停：`toggle_paused=0`、`paused by !stop=0`）**，为复检窗口唯一 >300s gap；恢复后主日志 20:22:43 起恢复正常播放/在线刷新/用户进入/邀请等动作，快照 2 状态健康。
  5. **来源存疑（推断，未证实）**：该复检窗口与本节点巡检自身失控的临时分析进程（`run65_an.py` 约 20:13–20:22 扫描全部 1,441 个 `artifacts/2026*` 目录并在内存中累积 events；已于约 20:22 被 Ctrl-C 终止）时间完全重叠；run63 修复报告 §5 对同类 353s 空档也提出过同一疑点。**无法确认 127.316s / 222.278s / 391s 中有多少来自巡检自身的主机资源争用**，必须与产品链路退化区分；但客观计数上 W2（`driver.request_timeout` WARNING）与 W4（无暂停 `state.ready` gap >300s）已命中。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run/process-info/wait-output`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **基本遵守；有 3 项越界操作需披露**：为防止本轮自建临时分析进程失控影响生产主机，使用了 `herdr pane send-keys w1:pA ctrl+c` 与 `herdr pane send-keys w1:p9 ctrl+c`（仅终止自己的 `python3 /tmp/run65_an.py` 与 `du -sh artifacts`，未触碰任何服务/机器人/源码/配置）；另使用 1 次 `herdr pane get w1:pA` 读取面板元数据、1 次 `herdr pane send-keys --help` 查看语法。**未使用** ssh/scp/rsync、`herdr session attach`、`pane focus`、`herdr server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`）注入 | **遵守**。20:10 / ~20:22 两次 `pane list` 一致：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:pA` 仓库 shell（主注入）、`w1:p9` 仓库 shell（仅少量只读命令）、`w1:p5`/`w1:pC` logs shell、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（未动）。**未注入** `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 3 | 长脚本 base64 上传 `/tmp/run65_*` 再执行；多命令写脚本 | **遵守**。上传/执行 `run65_snap.sh`（snap1/snap2）、`run65_an.py`、`run65_an_events.py`、`run65_chat.py`、`run65_ev_cmd.py`、`run65_ctx.sh`、`run65_late.py`、`run65_late2.sh`；输出全部为 `/tmp/run65_*.out` / `.done`；未覆盖或删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`。 |
| 4 | 健康时不重启服务、不 kill 服务、不 adb connect、不投递命令 | **遵守**。未执行 `./appium.sh`、`./run.sh`、adb connect、kill 任何服务/应用进程；唯一的 kill 行为是对本轮自建临时分析进程/du 的 Ctrl-C（见 #1）。未向机器人投递任何 `/` 或 `:` 命令。 |
| 5 | 不改远端源码/配置/遗留物；` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不 pull/merge/checkout/stash/clean | **遵守**。快照 1/2 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`room_state.json` 27 B / sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5` / mtime 10:23:36 未变；`config.local.yaml` mtime 12-15 23:52:03 未变；未执行任何 git 写操作。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；只新增两份 `docs/patrol/run65-*.md` | **遵守**。本地仅读取报告/源码、写两份 run65 报告；未 add/commit/push；未触碰 `.commandcode/`。 |
| 7 | 不制造动作：健康就不重启、不拉代码、不部署 | **遵守**。远端 HEAD 保持 `c0b9bfb`；未 git pull/合并/部署；未重启任何服务；未人工触发 driver reinit（20:22:34 的 reinit 是服务自身恢复逻辑在 20:18:16 读超时后自动执行的）。 |
| 8 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未投递）**。本轮未向 Soul 机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（20:11:59 CST） | **健康**；HEAD `c0b9bfb`；main log 2,677 行 / 241,639 B / mtime 20:11:18；chat 447 行 / 35,034 B / mtime 20:09:21；events 47,460 全 INFO；status ts 20:11:58 `InChatReady`、锚点双、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`、`timers_running: false` | `/tmp/run65_snap1.out`；Appium HTTP 200 `ready:true` v2.13.1（PIDs 2880692/2880695）；adb 双设备 `device`；SharePlay PIDs 3752640/3752661/3752664（11:47:05–06）；uiautomator2 PID 3752720（11:47:12）；markers `Application stopped=0`、`logger 设置完成=2`、`Traceback=0`、`_on_driver_reinit=0`、`初始化 Appium Remote Driver 失败=0`。 |
| 快照 2（20:30:12 CST，+1,093s） | **进程/Appium/adb 健康；出现 1 次自动 driver reinit（成功）**；main log 2,834 行 / 255,860 B / mtime 20:30:06；chat 480 行 / 37,760 B / mtime 20:30:03；events 47,779（INFO 47,778 / WARNING 1 / ERROR 0）；status ts 20:30:01 同快照 1（`timers_running:false`） | SharePlay/Appium PID 未变；uiautomator2 PID 变 `3880791`（20:22:19）；markers `Application stopped=0`、`logger 设置完成=2`、`Traceback=0`、`_on_driver_reinit=1`、`初始化 Appium Remote Driver 失败=0`。 |
| 人工恢复 | **未做任何人工恢复** | 未执行 `./appium.sh`、`./run.sh`、adb connect、kill 服务；进程/Appium/adb 健康；20:22:34 reinit 为服务自身恢复逻辑自动执行。 |
| 复检窗口事件 | **20:18:16 driver.request_timeout WARNING（127.316s）→ 20:21:59 reinit.start → 20:22:34 reinit.ok（35,102ms）→ recovery.reinitialized（dispatch_s=222.278s, elapsed_s=384.697s）；state.ready gap 391s（20:16:08→20:22:39，无暂停）** | `/tmp/run65_late.out`、`/tmp/run65_ev.out`、snapshot 2；详见 §3。**来源存疑：与本轮巡检自身失控分析脚本（1,441 artifacts）时间重叠 [推断]**。 |
| issue 巡检 | 4 条 issue 查询 + 1 条 PR 查询全部为空/`[]` | 2026-12-20 20:10 CST 本地只读 `gh`；active `OutlierChainer`（§patrol §4）。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-20 20:10 / 20:22 CST）

| 面板 | 标题 / 内容 | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh` | `/home/tony/github.com/forchain/UShareIPlay` | 仅清单核对，未注入/未读 |
| `w1:pB` | `bash ./run.sh` | 同上 | 仅清单核对，未注入/未读 |
| `w1:pA` | shell（仓库根） | 同上 | **主注入面板**（脚本/分析器/探针） |
| `w1:p9` | shell（仓库根） | 同上 | 仅少量只读命令（artifacts 目录数/输出文件大小/快照核对）；未改动任何文件 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 未注入 |
| `w1:pC` | shell（logs） | 同上 | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 未注入/未读 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password` | 仓库根 | 未动 |
| `w2:p1` | ChainerTrader（无关） | `/home/tony/github.com/forchain/ChainerTrader` | 未动 |

---

## 2. 健康快照

### 2.1 首轮官方快照（远端 `2026-12-20 20:11:59 CST`，`/tmp/run65_snap1.out`）

```text
=== TS === 2026-12-20 20:11:59 CST
=== HEAD === c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba / main / v0.352.4
  c0b9bfb6 fix(runtime): run63 巡检必修项修复（...） (#605)
  origin/main ref = c0b9bfb62f5b3f4c2ca7e035b51e5704d7719bba
=== GIT STATUS ===  M appium.sh / ?? 200 / ?? 260 / ?? 300
=== WORKTREE === /home/tony/github.com/forchain/UShareIPlay c0b9bfb6 [main]
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3752640 Sun Dec 20 11:47:05 2026 bash ./run.sh
3752661 Sun Dec 20 11:47:06 2026 uv run ushareiplay
3752664 Sun Dec 20 11:47:06 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
3752720 Sun Dec 20 11:47:12 2026 adb ... -s goldens-galaxy-note9... shell am instrument ... uiautomator2 ...
=== APPIUM STATUS === {"ready":true,"message":"...","build":{"version":"2.13.1"}} HTTP_CODE=200
=== ADB DEVICES === emulator-5554 device；goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG STAT === 2677 行 / 241639 B / mtime 2026-12-20 20:11:18
=== CHAT LOG STAT === 447 行 / 35034 B / mtime 2026-12-20 20:09:21
=== MARKERS === Application stopped=0, logger 设置完成=2, toggle_paused=0, paused by !stop=0,
  Timer manager started=1, Timer manager stopped=1, Traceback=0, _on_driver_reinit=0,
  初始化 Appium Remote Driver 失败=0
=== LATEST ARTIFACTS === artifacts/20261220-114709-6ce7c764
=== STATUS JSON === ts=20:11:58 InChatReady, anchors=[message_content,input_box_entry], ui_lock=unlocked,
  queue_size=0, party_id_current/target=FM15321640, timers_running=false
=== ROOM STATE === 27 B / 2026-12-20 10:23:36 / sha256 71a68c27… / {"expected_party_id": null}
=== CONFIG === config.yaml:719 http_timeout: 90；config.local.yaml 2258 B mtime 12-15 23:52:03
=== EVENTS === total 47460 levels {INFO: 47460}；app.start 1；driver.init.start/ok 1/1；
  request_timeout 0；reinit.start/ok/error 0/0/0；recovery.* 0；state.ready 15729；
  state.snapshot 15751；message.dispatch.screen 34
=== MAIN LOG TAIL === 12-20 20:11:18 [I]send_playing_message:134 - Hidden "爱爱爱 - 方大同 • 爱爱爱 2006-12-29"
```

### 2.2 复检快照（远端 `2026-12-20 20:30:12 CST`，`/tmp/run65_snap2.out`）

```text
=== TS === 2026-12-20 20:30:12 CST
=== HEAD / GIT STATUS === c0b9bfb / main / v0.352.4； M appium.sh / ?? 200 / ?? 260 / ?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium ...
3752640 Sun Dec 20 11:47:05 2026 bash ./run.sh
3752661 Sun Dec 20 11:47:06 2026 uv run ushareiplay
3752664 Sun Dec 20 11:47:06 2026 .../.venv/bin/ushareiplay
3880791 Sun Dec 20 20:22:19 2026 adb ... uiautomator2 ...        ← 新 PID（原 3752720）
=== APPIUM STATUS === HTTP_CODE=200 {"ready":true,"version":"2.13.1"}
=== ADB DEVICES === emulator-5554 device；goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG STAT === 2834 行 / 255860 B / mtime 2026-12-20 20:30:06
=== CHAT LOG STAT === 480 行 / 37760 B / mtime 2026-12-20 20:30:03
=== MARKERS === Application stopped=0, logger 设置完成=2, toggle_paused=0, paused by !stop=0,
  Timer manager started=1, Timer manager stopped=1, Traceback=0, _on_driver_reinit=1,
  初始化 Appium Remote Driver 失败=0
=== LATEST ARTIFACTS === artifacts/20261220-114709-6ce7c764
=== STATUS JSON === ts=20:30:01 InChatReady, anchors=[message_content,input_box_entry], ui_lock=unlocked,
  queue_size=0, party_id_current/target=FM15321640, timers_running=false
=== ROOM STATE / CONFIG === 同快照 1（room_state.json sha256 71a68c27… 未变；http_timeout: 90）
=== EVENTS === total 47779 levels {INFO: 47778, WARNING: 1}；app.start 1；driver.init.start/ok 1/1；
  driver.request_timeout 1；driver.reinit.start 1 / ok 1 / error 0；recovery.reinitialized 1 /
  failed 0 / retry 1 / retry_failed 0 / no_retry 0；state.ready 15833；state.snapshot 15856；
  message.dispatch.screen 35
=== MAIN LOG TAIL === 20:30:04 [D][ui_lock] acquired: chat_backfill；20:30:06 _scan_missed_history ...（正在收尾）
```

- 说明：快照 2 的 `status.json` 写入时点 20:30:01 早于主日志 20:30:04 的 `chat_backfill` 锁获取；日志尾部显示正在执行周期性 chat_backfill（未泄漏），`ui_lock` 在状态文件里为 `unlocked`（20:30:01）。

### 2.3 快照对比

| 项 | 快照 1（20:11:59） | 快照 2（20:30:12，+1,093s） | 判定 |
|---|---|---|---|
| HEAD / 分支 / tag | `c0b9bfb` / main / v0.352.4 | 同 | 【已证实】未变 |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同 | 【已证实】未动 |
| Appium | HTTP 200 `ready:true` 2.13.1；PID 2880692/2880695（Dec 17） | 同 | 【已证实】健康、未重启 |
| adb | 双设备 `device` | 同 | 【已证实】在线 |
| SharePlay 进程 | 3752640/3752661/3752664（11:47:05–06） | 同 | 【已证实】连续运行、未重启 |
| uiautomator2 进程 | 3752720（11:47:12） | **3880791（20:22:19）** | 【已证实】20:22:19 会话重建（与 driver reinit 对应） |
| 主日志行数/字节/mtime | 2,677 行 / 241,639 B / 20:11:18 | **2,834 行 / 255,860 B / 20:30:06** | 【已证实】推进 +157 行 |
| chat.log | 447 行 / 35,034 B / 20:09:21 | **480 行 / 37,760 B / 20:30:03** | 【已证实】+33 行 |
| 停机/暂停 marker | `Application stopped`=0；`logger 设置完成`=2；`toggle_paused`=0；`paused by !stop`=0 | 同 | 【已证实】进程无停机、无暂停 |
| `Traceback` | 0 | 0 | 【已证实】无 Traceback |
| `_on_driver_reinit` | 0 | **1**（主日志 20:22:34） | 【已证实】1 次自动 reinit |
| `初始化 Appium Remote Driver 失败` | 0 | 0 | 【已证实】无会话创建失败 |
| Timer | `Timer manager started`=1、`stopped`=1；status `timers_running:false` | 同 | 【已证实】仍为操作者 13:41:54 `/timer stop` 停用 |
| status / 房间 | `InChatReady`、双锚点、unlocked、queue 0、`FM15321640`（20:11:58） | 同（20:30:01） | 【已证实】稳定 |
| events | 47,460 全 INFO | **47,779（INFO 47,778 / WARNING 1）** | 【已证实】+319 事件，+1 WARNING |
| 快照间隔 | — | 1,093s（18m13s ≥10min） | 【已证实】 |

---

## 3. 复检窗口事件（20:11:59 → 20:30:12）：driver 读超时与自动 reinit 时间线

> 全部事实来自 `/tmp/run65_late.out`（events 20:10–20:30 探针）、`/tmp/run65_late2.out`（主日志探针）与快照 2。时间均为远端 CST。

| 时间 | 事件/日志 | 内容 | 性质 |
|---|---|---|---|
| 20:16:08 | events `state.ready` | 复检窗口最后一个就绪心跳（此后至 20:22:39 无 ready） | 【已证实】gap 起点 |
| 20:16:09（反推） | `get_page_source` 调用开始 | 由 `elapsed_s=384.697` 与结束时刻反推；`state.ready` 同拍停止 | 【推断】按 ctx 反推 |
| 20:16:09→20:22:19（重叠） | 本轮巡检自建 `run65_an.py` 在 `w1:pA` 运行 | 该脚本 `glob(artifacts/2026*)` = **1,441 个目录** 并累积内存；同时 `du -sh artifacts` 在 `w1:p9` 运行；约 20:22 被 Ctrl-C 终止（`/tmp/run65_an.done` = `AN_FAIL`，mtime 20:22） | 【推断】可能的主机资源争用来源（见下） |
| 20:18:16 | events **WARNING** `driver.request_timeout` | `{"method":"get_page_source","op":"read","elapsed_s":127.316}` | 【已证实】W2 命中；官方 C 段（≤20:11:59）为 0 |
| 20:21:59 | events `driver.reinit.start`（INFO） | `{"trigger_method":"get_page_source","op":"read","blocked_seconds":127.316,"attempt_index":1}` | 【已证实】检测到派发的 `dispatch_s=222.278s` 之后 |
| 20:22:19 | 进程列表 | uiautomator2 adb 进程 `3880791` 启动 | 【已证实】新会话重建 |
| 20:22:34 | events `driver.reinit.ok`（INFO） | `{"attempt_index":1,"blocked_seconds":127.316,"duration_ms":35102}` | 【已证实】有界 quit + 新会话 35.1s 成功 |
| 20:22:34 | events `recovery.reinitialized`（INFO） | `{"method":"get_page_source","op":"read","retry":true,"blocked_s":127.316,"dispatch_s":222.278,"elapsed_s":384.697}` | 【已证实】恢复成功（无 failed/error） |
| 20:22:34 | events `recovery.retry`（INFO） | `{"method":"get_page_source","op":"read"}` | 【已证实】重试一次，无 `retry_failed` |
| 20:22:34 | 主日志 `_on_driver_reinit:525` | `Driver reinitialized and propagated to subscribers` | 【已证实】`初始化 Appium Remote Driver 失败`=0、Traceback=0 |
| 20:22:39 | events `state.ready` | 恢复就绪；gap 20:16:08→20:22:39 = **391s** | 【已证实】**W4 命中（无暂停，>300s）** |
| 20:22:43+ | 主日志 | 正常播放隐藏曲目 / 在线刷新 / 用户进入 / 邀请入座 | 【已证实】恢复后业务正常 |
| 20:23:04→20:24:42 / 20:24:42→20:26:59 / 20:26:59→20:29:10 | events `state.ready` gap | 98s / 137s / 131s（<300s；用户进入/邀请/聊天窗工作期） | 【已证实】非 >300s |

**关于 391s 的归因（重要）**
- **已证实**：`dispatch_s=222.278s` 位于 `driver_decorator.py:55-70` 的“异常检测 `detected_at` → `emit(driver.request_timeout)` → 计算 `dispatch_s` → 调用 `reinitialize_driver`”阶段；reinit 本身 `duration_ms=35102`（35.1s，attempt 1 成功），无失败重试。`blocked_s=127.316s`（读超时）亦超过 `config.yaml http_timeout: 90`（`container.py:157-173` 的 `total=90` 预算）。
- **推断（未证实）**：20:16–20:22 恰与本轮巡检自身错误地扫描 1,441 个 `artifacts/2026*` 目录（并把全部 events 累积到内存）的时间重叠；该脚本被 Ctrl-C 终止时（~20:22）reinit 随即于 20:22:34 完成，且 run63 修复报告 §5 把同类 353s 空档（10:17:03→10:22:56）也怀疑为“巡检同期分析脚本扫 1440 个 artifacts 的磁盘争用/外部主机停顿”。因此不能排除 127.3s（超时放大）、222.3s（检测→派发）与 391s gap 由巡检自身资源争用诱发或放大。
- **不能据此直接断言产品链路退化**；但按巡检口径，W2 与 W4 的客观阈值已被命中，M1 也取得了首个真实恢复样本（且 `blocked_s>90`、`dispatch_s` 巨大、reinit 成功），需在修复链/复核阶段隔离验证。

---

## 4. 服务恢复

**本轮未做任何人工恢复。** 依据：

- 快照 1/2 的 SharePlay 三件套 PID 全程未变（`3752640/3752661/3752664`，11:47:05 起）、Appium PID 未变（`2880692/2880695`，Dec 17 22:08:50 起）、Appium HTTP 200/ready、adb 双设备在线、`Application stopped`=0、`logger 设置完成` 恒为 2。
- 未执行 `./appium.sh`、`./run.sh`、kill 服务/应用进程、adb connect；未写入 Appium/服务面板；未投递任何 `/` 或 `:` 命令。
- 20:22:34 的 driver reinit 是服务自身 `with_driver_recovery` 逻辑在 20:18:16 `get_page_source` 读超时后自动执行的（`driver.reinit.start/ok`、`_on_driver_reinit`），不是巡检触发的重启；uiautomator2 PID `3752720`→`3880791` 为会话重建结果。
- 远端日志中的操作者行为（13:41:54 `/timer stop`、`/admin 1`、`/seat 3`、`/recommend off`、`:play 王菲的暧昧`、`:next`、`/gift` 等）均为服务既有交互，非本轮巡检注入。

---

## 5. 本轮执行过的远端命令（脚本均在 `w1:pA`，少量只读在 `w1:p9`）

```text
# 面板核对
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane process-info --pane w1:pA / w1:p9
herdr --machine ushare-play-103 pane get w1:pA         （越界披露，见 §0 #1）
herdr --machine ushare-play-103 pane send-keys w1:pA ctrl+c；w1:p9 ctrl+c（仅中止自建临时进程，越界披露）

# 快照（run65_snap.sh；输出 /tmp/run65_snap1.out、/tmp/run65_snap2.out）
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run65_snap.sh && bash /tmp/run65_snap.sh > /tmp/run65_snap1.out 2>&1 && echo SNAP1_OK > /tmp/run65_snap1.done"
herdr … pane run w1:pA "... && bash /tmp/run65_snap.sh > /tmp/run65_snap2.out 2>&1 && echo SNAP2_OK > /tmp/run65_snap2.done"

# 日志/事件分析（时间裁剪窗口）
run65_an.py            → /tmp/run65_an.out（主日志 A/B/C/C_not_B 统计完成；events 全量扫描 1,441 目录前被 Ctrl-C 中止 → AN_FAIL）
run65_an_events.py     → /tmp/run65_ev.out（仅 5 个相关 run 目录）
run65_chat.py          → /tmp/run65_chat.out
run65_ev_cmd.py        → /tmp/run65_cmd.out（15:40 后 command/screen 事件）
run65_ctx.sh           → /tmp/run65_ctx.out（15:49–15:52、16:17–16:21、12:29–12:30、13:15、13:41 主日志上下文）
run65_late.py          → /tmp/run65_late.out（20:10–20:30 events/ready/recovery 探针）
run65_late2.sh         → /tmp/run65_late2.out（20:11–20:30 主日志）
w1:p9 只读             ls -d artifacts/2026* | wc -l（=1441）、du -sh artifacts（后被 Ctrl-C）、ls -l /tmp/run65_an.out

# 本地只读
date; git rev-parse HEAD; git log; git status --short; git ls-remote origin refs/heads/main;
gh auth status; gh api user; gh issue list ×3; gh pr list ×1
```

- 远端 `/tmp` 本轮新增：`run65_snap.sh`、`run65_snap1.out`/`.done`、`run65_snap2.out`/`.done`、`run65_an.py`/`.out`/`.done`、`run65_an_events.py`/`run65_ev.out`/`.done`、`run65_chat.py`/`.out`/`.done`、`run65_ev_cmd.py`/`run65_cmd.out`、`run65_ctx.sh`/`.out`/`.done`、`run65_late.py`/`.out`/`.done`、`run65_late2.sh`/`.out`/`.done`。**未覆盖/删除任何历史 `/tmp/run5x_*`、`/tmp/run6x_*`、`/tmp/run64_*` 文件。**
- 分析脚本误扫 `artifacts/2026*` 共 1,441 个目录造成主机资源压力（推断与 20:16–20:22 事件有关），已中止；后续应只扫描当前 5 个相关 run 目录（`20261219-060627-94198657`、`20261219-154935-4c5b8ea5`、`20261219-221321-d292ee55`、`20261220-014056-7a6c10db`、`20261220-114709-6ce7c764`）。**本轮未删除任何 artifacts 或日志文件。**

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**：未执行 `./appium.sh`、`./run.sh`、kill 服务、adb connect；20:22:34 的 reinit 为服务自身恢复逻辑自动执行。
- **未改远端源码/配置/遗留物**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160` 等。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未代发 `/timer start` 或 `/admin`、`/seat`、`:play` 等。
- **未做脚本化真机 AC-E2E**（#589/#592/#593/#587）；仅做生产只读观察与事件/日志对账。
- **未做本地提交**：未 `git add`/`commit`/`push`；未改产品代码/测试/配置；仅新增 `docs/patrol/run65-health-report.md` 与 `docs/patrol/run65-patrol-report.md`；未触碰 `.commandcode/`。
- **未做任何人工恢复**；未向服务/Appium/chat tail/sqlite/ChainerTrader 面板注入。

---

## 7. 健康结论与标注

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 进程/Appium/adb/HEAD/status/遗留物一致性 | 【已证实】 | `/tmp/run65_snap1.out`、`/tmp/run65_snap2.out` |
| 无人工恢复 / 无进程重启 | 【已证实】 | SharePlay/Appium PID 未变；`Application stopped`=0；`logger 设置完成`=2 |
| 20:18:16 driver.request_timeout WARNING（127.316s） | 【已证实】 | `/tmp/run65_late.out`、events `driver.request_timeout` |
| 20:21:59→20:22:34 reinit 成功（attempt 1, 35,102ms） | 【已证实】 | `driver.reinit.start/ok`、`recovery.reinitialized`、`_on_driver_reinit` |
| `dispatch_s=222.278s`、`blocked_s=127.316s`、`elapsed_s=384.697s` | 【已证实】 | `recovery.reinitialized` ctx；位于 `driver_decorator.py:55-70` 与 `container.py:157-189` |
| `state.ready` gap 391s（无暂停） | 【已证实】 | `/tmp/run65_late.out`；`toggle_paused=0`、`paused by !stop=0`（快照 2） |
| 391s/127s/222s 与本轮巡检自建分析脚本（1,441 artifacts）资源争用的因果关系 | **【推断 / 未验证】** | 时间重叠 + run63 §5 同类假设；无主机监控数据；不能证实也不能排除 |
| 恢复后健康（`InChatReady`、双锚点、unlocked、queue 0、FM15321640） | 【已证实】 | 快照 2 status ts 20:30:01 |
| 远端 `/tmp` 辅助文件新增、未删除旧文件 | 【已证实】 | §5；`run65_*` 前缀 |
| 本轮无产品代码/测试/配置改动、无提交、无部署 | 【已证实】 | `git status` 本地仅 `?? .commandcode/`；远端同上 |

---

> 健康报告结束：run65 两次快照（20:11:59 / 20:30:12 CST，间隔 1,093s）显示 SharePlay/Appium/adb 进程与遗留物未变、无人工恢复；官方首快照窗口健康（events 47,460 全 INFO）；**复检窗口出现 `driver.request_timeout` WARNING（127.316s）→ 自动 reinit 成功（35.1s）→ `recovery.reinitialized`（dispatch_s=222.278s, elapsed_s=384.697s）与 391s `state.ready` gap（无暂停）**；该窗口与本轮巡检自建分析脚本误扫 1,441 个 artifacts 的时间重叠（推断来源，run63 §5 同类假设）；已披露为中止自建临时进程使用了 `pane send-keys ctrl-c`，其余严格遵守只读/面板纪律。
