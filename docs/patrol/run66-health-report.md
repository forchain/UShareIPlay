# run66 巡检第一步：远端健康检查（当前构建 894e6185 / v0.353.2 两次快照；服务全程健康、无人工恢复、无新 W/E）

- 主控 task：`task_b7494b1c8cd9`；dispatch：`ctx_db513450876c`；run id：`run_4b5ddb186f80`；轮次：run66（2026-12-21 00:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-21 00:09:24 CST`**（`/tmp/run66_snap1.out`）。
- 复检健康快照：**远端 `2026-12-21 00:26:47 CST`**（`/tmp/run66_snap2.out`；距首轮 **17m23s = 1,043s** ≥10min）。
- 当前构建：**`894e6185d788f8c0967fbf1bd41abfb31e9ff707`（tag `v0.353.2`，run65 PR #606 squash）**；远端进程自 **2026-12-20 22:04:24 CST** 起未重启（SharePlay PIDs `3905043/3905078/3905081`）；至快照 1 约 2h05m00s（7,500s），至快照 2 约 2h22m23s（8,543s）。`logger 设置完成`=2、`Application stopped`=0，**无进程重启**。
- 本地 HEAD：`ef088d2`（`docs: 归档 run65 巡检收尾报告`）= `origin/main`；本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。远端 HEAD `894e6185` 与本地 `origin/main` 一致（本地仅多 docs 归档提交）。
- 关联报告：[run66-patrol-report.md](./run66-patrol-report.md)。
- **本轮健康检查结论（已证实）**：
  1. 服务进程 / Appium / adb / `status.json` / 遗留物两次快照完全一致，**无人工恢复**，未重启任何服务。
  2. 当前构建 894e6185 主日志两次快照 **W=13 / E=0 / Traceback=0**（13 条 W 全为已知事件驱动簇，快照 1→2 无新增 W/E）；events 两次均**全 INFO**（10,873 → 12,266，non-INFO 0）。
  3. `driver.request_timeout`=0、`recovery.failed`=0、`recovery.retry_failed`=0；`driver.reinit.start/ok/error=1/1/0`（唯一当前构建恢复样本为 22:14:08–22:14:34，`dispatch_s=0.0`、`blocked_s=58.001`、`elapsed_s=83.941`、`retry=true`，run65 收尾已记录；**不含 `driver.request_timeout` WARNING 样本**）。
  4. `state.ready` 无暂停 gap：C/B max **87s / 80s**，`>90s=0`、`>300s=0`；快照 2 复检窗口新增 50s / 60s（<90s，均 <300s）。
  5. `status.json` 稳定 `InChatReady` + `[message_content, input_box_entry]` + `ui_lock: unlocked` + `queue_size: 0` + `party_id_current=party_id_target=FM15321640` + **`timers_running: true`**。
  6. **重点观察项**：22:53:41 与 22:54:24 两次 `[W] send_message:164 - cannot find input box entry after one retry, message not sent`（43s 内成串），伴随 `message.dispatch.screen {"message_len": 57, "sent": false}` ×2；根因与日志证据见 [run66-patrol-report.md](./run66-patrol-report.md) §6.2（本轮判定 **A** 的唯一必修项）。
  7. 23:21:25–23:22:22 操作者控制台 `!stop` 暂停/恢复 57s（`toggle_paused` C×2、`Timer manager paused/resumed`）；按口径 `!stop` 暂停不计停机；暂停期间 59s `state.ready` gap 非故障。
  8. Timer：`timers_running: true`；23:00:11（3 个）与 00:00:02（2 个）整点准点触发；`keyword/theme/timer/notice` 命令成功，00:00:03 `playlist` 因歌曲保护业务拒绝（INFO）。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端只用 `herdr --machine ushare-play-103 pane list/read/run/wait-output`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。仅使用 `pane list`、`pane read`、`pane run`、`wait-output`；未使用 ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web`）注入 | **遵守**。00:08 `pane list` 与 00:08 读屏确认：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w1:p5`/`w1:pC` logs shell、`w1:pA`/`w1:p9` 仓库 shell、`w2:p1` ChainerTrader。**只向 `w1:pA`**（标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库根）注入只读脚本/命令；其余面板未注入、未读。 |
| 3 | 长脚本 base64 上传 `/tmp/run66_*` 再执行；多命令写脚本；不覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`、`run65_*` | **遵守**。仅新增 `/tmp/run66_*`（清单见 §5）；未覆盖/删除任何历史文件。 |
| 4 | 健康时不制造动作：不重启、不 kill、不 `adb connect`、不 `git pull`/merge/checkout/stash/clean、不部署、不投递机器人命令 | **遵守**。未执行 `./appium.sh`、`./run.sh`、任何 kill、adb connect、git 写操作；未向机器人投递 `/` 或 `:` 命令。 |
| 5 | 远端遗留物 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不改远端源码/配置/脚本 | **遵守**。两次快照 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`data/room_state.json` 27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36 未变；`config.local.yaml` 2258 B / mtime 2026-12-15 23:52:03 未变；`config.yaml:719 http_timeout: 90`。未修改远端任何文件。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；不建分支/worktree；只新增两份 `docs/patrol/run66-*.md` | **遵守**。本地仅写两份 run66 报告；未 add/commit/push；未建分支/worktree；未触碰 `.commandcode/`。 |
| 7 | 巡检脚本纪律：只读当前构建 run 目录 + 报告列出的少数历史 run 目录；禁止 `glob artifacts/2026*` 全量扫描；逐行流式，禁止全量 events 读入内存 | **遵守**。详见 §4：仅读 4 个明确列出的 run 目录 events 与 4 个主日志文件，全程逐行流式；无其他 run 目录文件读取；仅对 artifacts 做目录名列表（`ls`）。 |
| 8 | 不启动子 agent / helper workers | **遵守**。全部工作由本节点直接完成。 |

---

## 0.1 结论速览

| 项 | 快照 1（00:09:24 CST） | 快照 2（00:26:47 CST，+1,043s） | 判定 |
|---|---|---|---|
| HEAD / 分支 / tag | `894e6185` / main / `v0.353.2` | 同 | 【已证实】未变；`origin/main` ref 同为 `894e6185` |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】遗留物未动 |
| SharePlay 三件套 PID | `3905043`（bash ./run.sh，22:04:24）/ `3905078`（uv run，22:04:26）/ `3905081`（.venv/bin，22:04:26） | 同 | 【已证实】未重启 |
| uiautomator2 adb PID | `3907489`（22:14:27） | 同 | 【已证实】未变（22:14 会话重建） |
| Appium PID / `/status` | `2880692/2880695`（Dec 17 22:08:50）；HTTP 200 `ready:true` v2.13.1 | 同 | 【已证实】健康、未重启 |
| adb 设备 | `emulator-5554 device`、`goldens-galaxy-note9…:5555 device` | 同 | 【已证实】双设备在线 |
| 主日志 | 931 行 / 85,986 B / mtime 00:06:52；D360 I512 NONE27 C19 **W13 E0** | 1,147 行 / 105,764 B / mtime 00:26:43；D469 I607 NONE31 C27 **W13 E0** | 【已证实】推进 +216 行，**无新增 W/E** |
| `Traceback` | 0 | 0 | 【已证实】无 Traceback |
| `Application stopped` / `logger 设置完成` | 0 / 2 | 0 / 2 | 【已证实】无停机、无重启 |
| `status.json` | ts 00:09:23：`InChatReady`、双锚点、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`×2、`timers_running: true` | ts 00:26:12：同 | 【已证实】收敛稳定 |
| events | total 10,873，**全 INFO**（non-INFO 0） | total 12,266，**全 INFO**（non-INFO 0） | 【已证实】无 WARNING/ERROR |
| `driver.request_timeout` / reinit / recovery | 0 / start 1, ok 1, error 0 / reinitialized 1, failed 0, retry 1, retry_failed 0 | 同 | 【已证实】仅 22:14 恢复样本；无 request_timeout 样本 |
| `state.ready` | 3,589；last 00:09:23；max gap **87s**；>90=0、>300=0 | 4,052；last 00:26:12；max gap **87s**；>90=0、>300=0 | 【已证实】无 >90s/>300s gap |
| `chat.log` | 91 行 / 7,052 B / mtime 00:05:28 | 114 行 / 8,818 B / mtime 00:25:58 | 【已证实】持续推进 |
| `data/room_state.json` / config | 27 B / sha256 `71a68c27…` / 10:23:36；`http_timeout: 90` | 同 | 【已证实】未变 |
| 人工恢复 | **未做任何人工恢复** | — | 【已证实】无停机、无重启 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-21 00:08 CST）

| 面板 | 标题 / 角色 | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | 仓库根 | 仅清单核对，未注入/未读 |
| `w1:pB` | `bash ./run.sh`（SharePlay 服务面板） | 仓库根 | 仅清单核对，未注入/未读 |
| `w1:pA` | 仓库 shell（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`） | 仓库根 | **唯一注入面板**（只读脚本/命令） |
| `w1:p9` | 仓库 shell | 仓库根 | 未注入 |
| `w1:p5` / `w1:pC` | logs shell（`…/forchain/logs`） | logs | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 未注入/未读 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db …` | 仓库根 | 未注入 |
| `w2:p1` | ChainerTrader（无关） | `…/ChainerTrader` | 未动 |

---

## 2. 健康快照

### 2.1 首轮官方快照（远端 `2026-12-21 00:09:24 CST`，`/tmp/run66_snap1.out`）

```text
=== TS === 2026-12-21 00:09:24 CST
=== HEAD === 894e6185d788f8c0967fbf1bd41abfb31e9ff707 / main / v0.353.2
  log: 894e6185 fix(runtime): run65 巡检必修项修复（恢复事件异步入队 + WebDriver 请求总预算 watchdog）
  origin/main ref = 894e6185d788f8c0967fbf1bd41abfb31e9ff707
=== GIT STATUS ===  M appium.sh / ?? 200 / ?? 260 / ?? 300
=== WORKTREE === /home/tony/github.com/forchain/UShareIPlay 894e6185 [main]
=== PROCESSES ===
  2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
  2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium ...
  3905043 Sun Dec 20 22:04:24 2026 bash ./run.sh
  3905078 Sun Dec 20 22:04:26 2026 uv run ushareiplay
  3905081 Sun Dec 20 22:04:26 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
  3907489 Sun Dec 20 22:14:27 2026 adb … uiautomator2 …
=== APPIUM STATUS === HTTP_CODE=200 {"ready":true,"message":"…","build":{"version":"2.13.1"}}
=== ADB DEVICES === emulator-5554 device (transport_id:1)；goldens-galaxy-note9.tail70818.ts.net:5555 device (transport_id:35)
=== MAIN LOG STAT === 931 行 / 85,986 B / mtime 2026-12-21 00:06:52.393
=== CHAT LOG STAT === 91 行 / 7,052 B / mtime 2026-12-21 00:05:28.446
=== MAIN LOG LEVELS === {'D': 360, 'I': 512, 'NONE': 27, 'C': 19, 'W': 13}（E=0）；Traceback=0
=== MARKERS === Application stopped=0, logger 设置完成=2, toggle_paused=2, paused by !stop=0,
  _console_input=2, Timer manager started=1, Timer manager stopped=0, Loaded 33 timers=2,
  _on_driver_reinit=1, Driver reinitialized and propagated to subscribers=1,
  初始化 Appium Remote Driver 失败=0, Failed to write observability event=0,
  wall-clock budget=0, bounded_connection=0, observability-writer=0
=== SIGNATURES (非零) ===
  cannot find input box entry after one retry, message not sent = 2
  input_box_entry:cn.soulapp.android:id/tvChat not found = 4
  attempt 1 = 9；Entered message (attempt 1) = 9；Own message skipped = 8
  Playback started = 2；Playback rejected = 1；send_playing_message = 49
  Online users count mismatch = 2；room_name_in_dialog = 3；_toggle = 2
  Failed to find greet button = 2；No occupant for seat = 1；close_profile_card = 1
  Triggering timer = 5
=== LOCKS === ui_lock 46/46 end_held=0 over=0 under=0；chat_backfill 8/8；
  LOCK_WE=8, LOCK_C=11, TB_IN_LOCK=0
=== STATUS JSON === ts=2026-12-21T00:09:23+08:00；soul_ui_state=InChatReady；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；
  party_id_current=party_id_target=FM15321640；foreground_app=Soul；
  qqmusic_ui_state=Unknown；timers_running=true
=== ROOM STATE === 27 B / mtime 2026-12-20 10:23:36 / sha256 71a68c27… / {"expected_party_id": null}
=== CONFIG === config.yaml:719 http_timeout: 90；config.local.yaml 2258 B / mtime 2026-12-15 23:52:03
=== EVENTS (artifacts/20261220-220429-da1c68d2) === total 10,873，全部 INFO（nonINFO=0）
  app.start=1；driver.init.start=1；driver.init.ok=1；driver.request_timeout=0
  driver.reinit.start=1；driver.reinit.ok=1；driver.reinit.error=0
  recovery.reinitialized=1；recovery.failed=0；recovery.retry=1；
  recovery.retry_failed=0；recovery.no_retry=0
  state.ready=3,589 (first 22:07:11, last 00:09:23, max gap 87s, >30=12, >90=0, >300=0)
  state.snapshot=3,599（双锚点 3,589；input_box_entry only 4；空 6）
  command.received/dispatch/result=12/12/12（10 ok / 2 fail）；
  command.retry=0；queue.drain.start/end=9/9；queue.enqueue=0
  message.dispatch.screen=11（sent_true 9 / sent_false 2）；suppressed=24
  automation.post_party_create.signal=3,589；fired=0
=== EVENTS 恢复事件 ===
  22:14:08 driver.reinit.start {trigger_method=get_page_source, op=read, blocked_seconds=58.001, attempt_index=1}
  22:14:34 driver.reinit.ok {…, duration_ms=25940}
  22:14:34 recovery.reinitialized {method=get_page_source, op=read, retry=true, blocked_s=58.001, dispatch_s=0.0, elapsed_s=83.941}
  22:14:34 recovery.retry {method=get_page_source, op=read}
=== WE_LINES=13（明细见 patrol 报告 §2.2）===
```

- 快照 1 的 2 条 `screen sent:false`：`22:53:41 {"message_len": 57, "sent": false}`、`22:54:24 {"message_len": 57, "sent": false}`（与 2 次 `cannot find input box entry after one retry, message not sent` 同一事件，见 patrol §6.2）。
- 快照 1 的 `toggle_paused=2`：`12-20 23:21:25 [C] _console_input:173 - !stop` → `toggle_paused:324 - paused: True`（+`Timer manager paused`）；`23:22:22 !stop` → `paused: False`（+`Timer manager resumed`），共 57s；`paused by !stop` 子串 0（本构建走 `_console_input` 路径）。`!stop` 暂停不计停机。
- `Timer manager started=1`（22:04:52）+ `Loaded 33 timers` 2 行（22:04:52 启动内加载/startup 各一条，非重启）；`Timer manager stopped=0`（本构建未 `/timer stop`）。

### 2.2 复检快照（远端 `2026-12-21 00:26:47 CST`，`/tmp/run66_snap2.out`）

```text
=== TS === 2026-12-21 00:26:47 CST
=== HEAD / GIT STATUS / WORKTREE === 同快照 1（894e6185 / main / v0.353.2；遗留物不变）
=== PROCESSES === 三件套 3905043/3905078/3905081、Appium 2880692/2880695、
  uiautomator2 3907489 —— 全部与快照 1 完全一致
=== APPIUM STATUS === HTTP_CODE=200 {"ready":true,"build":{"version":"2.13.1"}}
=== ADB DEVICES === emulator-5554 device；goldens-galaxy-note9…:5555 device
=== MAIN LOG STAT === 1,147 行 / 105,764 B / mtime 2026-12-21 00:26:43.831
=== CHAT LOG STAT === 114 行 / 8,818 B / mtime 2026-12-21 00:25:58.935
=== MAIN LOG LEVELS === {'D': 469, 'I': 607, 'NONE': 31, 'C': 27, 'W': 13}（E=0）；Traceback=0
=== MARKERS === 同快照 1（Application stopped=0, logger 设置完成=2, toggle_paused=2,
  Timer manager started=1, _on_driver_reinit=1, 初始化 Appium Remote Driver 失败=0,
  Failed to write observability event=0, wall-clock budget=0, bounded_connection=0,
  observability-writer=0, Loaded 33 timers=2）
=== SIGNATURES === 同快照 1，新增仅 D/INFO 类：Online users count mismatch 2→3（D）、
  attempt 1 9→10、Entered message (attempt 1) 9→10、Own message skipped 8→9、
  send_playing_message 49→56；W 类签名完全不变（13 条同一组）
=== LOCKS（实时尾部）=== ui_lock 61/60 end_held=1 over=0 under=0；chat_backfill 12/12；
  LOCK_WE=8, LOCK_C=19, TB_IN_LOCK=0
=== STATUS JSON === ts=2026-12-21T00:26:12+08:00；同快照 1（InChatReady、双锚点、unlocked、
  queue_size=0、FM15321640、timers_running=true）
=== ROOM STATE / CONFIG === 同快照 1（sha256 71a68c27…，mtime 10:23:36；http_timeout 90）
=== EVENTS === total 12,266，全部 INFO（nonINFO=0）
  关键计数完全同快照 1（request_timeout=0；reinit start/ok/error=1/1/0；
  recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0；
  command 12/12/12（10 ok / 2 fail）；queue.drain 9/9；automation fired=0）
  state.ready=4,052（first 22:07:11，last 00:26:12，max gap 87s，>30=15，>90=0，>300=0）
  state.snapshot=4,065（双锚点 4,052；input_box_entry only 5；空 8）
  message.dispatch.screen=12（sent_true 10 / sent_false 2，仍为 22:53:41/22:54:24）
=== 复检窗口新增 state.ready >30s gap（均 <90s）===
  50.0s 00:16:18 -> 00:17:08；60.0s 00:25:12 -> 00:26:12
=== SNAP_END === 2026-12-21 00:26:48 CST
```

- 锁说明（【已证实】）：快照 2 实时尾部 `end_held=1` 是 `chat_backfill` 进行中（快照后只读 tail 见 `00:27:13 acquired: chat_backfill` → `00:27:19 released`；随后 `event:refresh_online_users` `00:27:19 acquired` → `00:27:24 released`），**非锁泄漏**；`over=0/under=0`。
- 快照 2 之后（仅只读 tail 观察，不属官方快照）：00:27:24 后主日志继续正常 `send_playing_message`（00:27:28、00:29:33），无新 W/E；00:30:45 远端正常。
- 两次快照均在 `/tmp/run66_snap2.out` / `/tmp/run66_snap1.out` 留档。

### 2.3 快照对比

| 项 | 快照 1（00:09:24） | 快照 2（00:26:47，+1,043s） | 判定 |
|---|---|---|---|
| HEAD / tag / status / 遗留物 | `894e6185` / v0.353.2 / 同 run65 部署 | 同 | 【已证实】未变 |
| SharePlay / Appium / uiautomator2 PIDs | 3905043/3905078/3905081；2880692/2880695；3907489 | 同 | 【已证实】无重启 |
| Appium / adb | 200 ready v2.13.1；双设备 `device` | 同 | 【已证实】健康 |
| 主日志 | 931 行 / 85,986 B / 00:06:52；D360 I512 NONE27 C19 W13 E0 TB0 | 1,147 行 / 105,764 B / 00:26:43；D469 I607 NONE31 C27 W13 E0 TB0 | 【已证实】推进 +216 行，无新 W/E |
| 主日志 markers | Application stopped=0；logger 设置完成=2；toggle_paused=2；_on_driver_reinit=1；初始化失败=0 | 同 | 【已证实】无停机/重启/新失败 |
| chat.log | 91 行 / 7,052 B / 00:05:28 | 114 行 / 8,818 B / 00:25:58 | 【已证实】+23 行 |
| `status.json` | ts 00:09:23；InChatReady、双锚点、unlocked、queue 0、FM15321640、timers true | ts 00:26:12；同 | 【已证实】稳定 |
| events total / non-INFO | 10,873 / 0 | 12,266 / 0 | 【已证实】全 INFO |
| `driver.request_timeout` / reinit / recovery | 0 / 1·1·0 / 1·0·1·0·0 | 同（无新增恢复事件） | 【已证实】无新恢复事件 |
| `state.ready` / max gap / >300s | 3,589 / 87s / 0 | 4,052 / 87s / 0 | 【已证实】无 >90s/>300s gap |
| `state.snapshot` 锚点 | 双 3,589；only-input_box_entry 4；空 6 | 双 4,052；only-input_box_entry 5；空 8 | 【已证实】短瞬态、无持续非就绪 |
| 命令 / screen | 12 条（10 ok / 2 fail）；11（9 true / 2 false） | 12 条（10 ok / 2 fail）；12（10 true / 2 false） | 【已证实】新增 1 条成功 screen；失败仍为 P2-C 2 条 |
| 锁（官方 C 窗口 vs 实时尾） | C 窗口 46/46，end_held 0，over/under 0 | 实时尾 61/60 end_held 1（chat_backfill 进行中，后释）；over/under 0 | 【已证实】无泄漏 |
| 房间 / 配置 / 遗留物 | FM15321640×2；room_state sha 71a68c…；http_timeout 90 | 同 | 【已证实】未变 |

---

## 2.4 新 marker（run65 修复引入）核对

- 代码核对（已读源码）：`src/ushareiplay/adapters/outbound/appium/bounded_connection.py:164-177` 不产生新日志/事件，超时时把异常转为 `ReadTimeoutError(None, self._url, f"Read timed out. (wall-clock budget={self._request_timeout}s)")`，由既有 `driver_decorator.py:60` 以 `driver.request_timeout` WARNING 事件暴露；`src/ushareiplay/core/observability.py:82-90` 的异步 writer 线程仅异常分支 `logging.getLogger(__name__).exception("Failed to write observability event")`（线程名 `observability-writer-{run_id}`），无新事件名。
- 实测（C/B，快照 1/2 主日志与 events）：`Failed to write observability event`=0、`wall-clock budget`=0、`bounded_connection`=0、`observability-writer`=0；events 无未知事件前缀（全部为 `state./app./driver./recovery./command./queue./message./automation.`）；`driver.request_timeout`=0。**结论：无新增异常 marker 出现；`bounded_connection` watchdog 与异步事件落盘失败路径本轮均无触发样本（未验证）**。

---

## 3. 服务恢复

**本轮未做任何人工恢复。** 依据：

- 快照 1/2 SharePlay 三件套 PID、Appium PID、uiautomator2 PID 全程一致；`Application stopped`=0、`logger 设置完成`=2；Appium HTTP 200/ready；adb 双设备在线；`status.json` 收敛稳定。
- 未执行 `./appium.sh`、`./run.sh`、kill、adb connect、git pull/merge/checkout/stash/clean、部署或向机器人投递命令。
- 22:14:08–22:14:34 的 `driver.reinit.*` 是服务在 run65 部署启动后自身的恢复逻辑（run65 收尾已记录），非本轮触发；23:21:25–23:22:22 的 `!stop` 暂停/恢复是操作者既有控制台交互（`_console_input`），非本轮注入。
- 停机时间线口径：C/B 无 `Application stopped`、无进程重启；A（24h）只存在 3 次既有构建切换（01:39 #600→#601、11:46 #601→v0.352.4、22:03 v0.352.4→894e6185 部署）对应的日志文件切换（`logger 设置完成` A=6 = 3 次启动×2）；C/B `logger 设置完成`=2。属既定构建/部署切换，不列非计划停机。

---

## 4. 巡检脚本纪律自检（AC-CONTENTION 对照）

| 项 | 本轮实测 |
|---|---|
| 读取的 run 目录（**仅 4 个**） | `artifacts/20261219-221321-d292ee55`（#600）、`artifacts/20261220-014056-7a6c10db`（#601）、`artifacts/20261220-114709-6ce7c764`（v0.352.4）、`artifacts/20261220-220429-da1c68d2`（v0.353.2 / 894e6185） |
| 读取的主日志文件（4 个） | `UShareIPlay_2026-12-20_01-39-00.log`（#600）、`UShareIPlay_2026-12-20_11-46-44.log`（#601）、`UShareIPlay_2026-12-20_22-03-14.log`（v0.352.4）、`UShareIPlay.log`（894e6185） |
| 读取的 chat 文件（4 个） | `chat_2026-12-20_01-39-47.log`、`chat_2026-12-20_11-46-37.log`、`chat_2026-12-20_22-03-04.log`、`chat.log` |
| 总行数 / 总字节 | events 140,719 行 / 29,076,195 B；主日志 10,152 行 / 912,201 B；chat 1,447 行 / 113,599 B；合计 30,101,995 B（≈28.7 MiB） |
| 是否全量扫 artifacts | **否**。仅 `ls -1dt artifacts/2026* \| head -15`（目录名）与快照脚本 `ls -1d artifacts/2026* \| sort \| tail -1`（取最新 run 目录名）；**未读取**其他 1,400+ 目录的任何文件 |
| 内存口径 | 全部 `for line in open(...)` 逐行流式；events 不累积、不 `read()`/`splitlines()`；仅保留 per-segment 计数、截断样本列表（≤120 条）、每 segment top-12 gap；主日志/chat 亦流式 |
| 耗时 | run66_an.py：main 0.16s + events 3.06s + ctx 0.05s ≈ **3.3s**（单进程，约 00:14–00:16 CST 执行） |
| 与远端恢复窗口错开 | 该时窗内无远端恢复/停滞：C/B `state.ready` 持续推进、无 `driver.reinit`/`recovery.*` 事件（唯一恢复在 22:14，早于窗口）；未执行重负载命令 |
| 异常/争用观测 | 本轮分析期间无服务异常；两次快照均正常；无迹象表明巡检造成远端扰动 |

（`run66_snap.sh` 内的主日志/events 统计也是逐行流式；`ls` 仅列目录名。）

---

## 5. 本轮执行过的远端命令与 `/tmp` 文件

所有远端动作均经 `herdr --machine ushare-play-103 pane list/read/run/wait-output`，仅向 `w1:pA` 注入：

```text
# 只读/脚本（均在 w1:pA）
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA …
herdr --machine ushare-play-103 pane run w1:pA "ls -la --time-style=long-iso ../logs && ls -1dt artifacts/2026* | head -15"
herdr … pane run w1:pA "head -n 2 ../logs/UShareIPlay.log && grep -n 'Loaded 33 timers' … && grep -n 'toggle_paused' …"
herdr … pane run w1:pA "head -n 3 ../logs/chat.log && head -n 2 ../logs/UShareIPlay_2026-12-20_22-03-14.log … && grep -n '\[C\]' ../logs/UShareIPlay.log | head -25"
# 脚本（base64 上传 → /tmp/run66_*，输出独立 .out）
run66_snap.sh   → /tmp/run66_snap1.out（+ .done）、/tmp/run66_snap2.out（+ .done）
run66_an.py     → /tmp/run66_an_main.out、/tmp/run66_an_events.out、/tmp/run66_an_ctx.out
run66_detail.py → /tmp/run66_detail.out
run66_check2.py → /tmp/run66_check2.out
run66_locksA.py → /tmp/run66_locksA.out
# 只读 tail（快照 2 之后）
grep -n '\[ui_lock\]' ../logs/UShareIPlay.log | tail -4；tail -n 12 ../logs/UShareIPlay.log；date
```

- 远端 `/tmp` 本轮新增：`run66_snap.sh`、`run66_snap1.out`、`run66_snap1.done`、`run66_snap2.out`、`run66_snap2.done`、`run66_ctx.out`、`run66_an.py`、`run66_an_main.out`、`run66_an_events.out`、`run66_an_ctx.out`、`run66_detail.py`、`run66_detail.out`、`run66_check2.py`、`run66_check2.out`、`run66_locksA.py`、`run66_locksA.out`。**未覆盖/删除任何历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`、`run65_*` 文件；未修改远端仓库/日志/artifact 任何文件。**
- 本地只读：`date`、`git rev-parse HEAD`、`git log -1`、`git status --short`、`gh auth status`、4 条 `gh issue/pr list` 查询（只读、未切账号）。

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**，未执行 `./appium.sh` / `./run.sh` / `adb connect` / git 写操作。
- **未改远端源码/配置/遗留物**，未清理 `?? 200/260/300`、` M appium.sh` 等。
- **未向机器人投递任何命令**（无 `/` 或 `:` 消息），未代发 `/timer`、`/admin`、`/seat` 等。
- **未做脚本化真机 E2E**（#589/#592/#593/#587）。
- **未改产品代码/测试/配置；未 `git add`/`commit`/`push`；未建分支/worktree**；仅新增本报告与 `run66-patrol-report.md`；`.commandcode/` 未触碰。
- **未读取非列出的 run 目录文件**；未运行全量 artifacts 扫描。

---

## 7. 健康结论与标注

| 项 | 分档 | 说明 / 证据 |
|---|---|---|
| 快照 1/2 PID、Appium 200/ready、adb 双设备、HEAD/tag、遗留物一致 | 【已证实】 | `/tmp/run66_snap1.out`、`/tmp/run66_snap2.out` |
| 无人工恢复、无进程重启、`Application stopped`=0、`logger 设置完成`=2 | 【已证实】 | 两次快照与主日志 markers |
| 当前构建主日志 W=13 / E=0 / Traceback=0（快照 1→2 无新增 W/E） | 【已证实】 | `/tmp/run66_an_main.out`、两次快照 |
| events 全 INFO（10,873→12,266）；无 `driver.request_timeout`/`recovery.failed`/`retry_failed` | 【已证实】 | `/tmp/run66_an_events.out`、两次快照 |
| 22:14 当前构建恢复样本（dispatch_s=0.0、blocked_s=58.001、elapsed_s=83.941、retry=true） | 【已证实】 | events；run65 收尾已记录；**非 request_timeout 样本** |
| `state.ready` 无暂停 gap <300s（C max 87s，B max 80s；>90=0） | 【已证实】 | events；`/tmp/run66_an_events.out` |
| P2-C 成串未发送（22:53:41、22:54:24，sent:false ×2，msg_len 57） | 【已证实】 | main log W×2、events screen sent:false×2、`/tmp/run66_an_ctx.out`；根因见 patrol §6.2 |
| 23:21:25–23:22:22 操作者 `!stop` 暂停/恢复 57s；不计停机 | 【已证实】 | main log C 行、`Timer manager paused/resumed` 行 |
| Timer `timers_running:true`；23:00 / 00:00 准点触发，命令成功（00:00 playlist 业务拒绝） | 【已证实】 | 快照 status、`Triggering timer`、command.result |
| `bounded_connection` watchdog / 异步事件落盘失败路径 | 【未验证（无触发样本）】 | 相关 marker 全 0；代码已核对（无新事件名/无新常规日志） |
| 巡检扫描纪律 / 争用（AC-CONTENTION） | 【已证实（本轮按纪律执行）】 | §4：4 run 目录、流式、30.1 MB、~3.3s；未全量扫 artifacts |
| 远端遗留物与 `room_state.json` | 【已证实】 | 两次快照一致 |

> 健康报告结束：run66 两次快照（00:09:24 / 00:26:47 CST，间隔 1,043s）显示当前构建 **894e6185 / v0.353.2** 服务进程、Appium、adb、状态与遗留物全程健康、无人工恢复、无 W/E 新增、events 全 INFO、`state.ready` 无 >90s/>300s gap；唯一新的行为异常是 22:53:41/22:54:24 两次 P2-C 公屏消息未发送（43s 成串，见 patrol §6.2）；本轮判定 **A**。
