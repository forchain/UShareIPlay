# run67 巡检第一步：远端健康检查（当前构建 e3f8145 / v0.354.2；服务全程健康、无人工恢复）

- 主控 task：`task_88f7ae08e344`；dispatch：`ctx_60ee813ec7ff`；run id：`run_f366bc761925`；轮次：run67（2026-12-21 08:3x–09:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-21 08:41:57 CST`**（`/tmp/run67_snap1.out`；脚本开始 08:41:56、结束 08:41:57）。
- 终轮复检快照：**远端 `2026-12-21 08:52:10 CST`**（`/tmp/run67_snap4.out`；距首轮 **613s = 10m13s ≥10min**）。
- 中间只读快照（不计入「两次间隔 ≥10min」）：快照 2 `08:46:15 CST`（`/tmp/run67_snap2.out`，+258s）；快照 3 `08:49:31 CST`（`/tmp/run67_snap3.out`，+454s）。
- 当前构建：**`e3f814592f78e2a6c4927d9aa035f3ff929bf200`（tag `v0.354.2`，run66 PR #607 squash）**；远端进程自 **2026-12-21 01:25:20 CST** 起未重启（SharePlay PIDs `3953686/3953714/3953717`）；至快照 1 约 7h16m37s（26,197s），至快照 4 约 7h27m+。`logger 设置完成`=2、`Application stopped`=0，**无进程重启**。
- 本地 HEAD：`d98a3e3`（`docs: 归档 run66 巡检收尾报告`）= `origin/main`；本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。远端 HEAD `e3f8145` = 本地 `origin/main`。
- 关联报告：[run67-patrol-report.md](./run67-patrol-report.md)。
- **本轮健康检查结论（已证实）**：
  1. 服务进程 / Appium / adb / `status.json` / 遗留物所有快照完全一致，**无人工恢复**，未重启任何服务。
  2. 当前构建 e3f8145 主日志：快照 1–3 **W=1 / E=1 / Traceback=1** 恒定；快照 4（08:52:10）**W=3 / E=1 / Traceback=1**——新增 2 条事件驱动自愈 W（08:51:36 `_handle_occupied_seat:1288 - No occupant for seat 9`；08:51:44 `wait_for_element_clickable:114 - close_button_1 … not found within 1.5 seconds`，均由 Chainer 08:51:24 进房 `seat_check:9` 与 `/admin 1` 确认卡关闭触发，随后自愈）；E/TB 仍为同一 `01:25:52 expand_rescan_and_collapse` 部署启动期已知瞬态、未复发。events 快照 1→4 **全 INFO**（43,127 → 44,082，non-INFO 0）。
  3. `driver.request_timeout`=0、`recovery.failed`=0、`recovery.retry_failed`=0、`driver.reinit.error`=0；`driver.reinit.start/ok/error`=1/1/0（唯一当前构建恢复样本 = 01:28:34–44 外部 `!stop` 恢复后 `get_page_source` 恢复，`dispatch_s=0.0`、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`）。
  4. `state.ready` 无暂停 gap：C max **174s**（01:25:52→01:28:46，外部 `!stop` 暂停窗），`>90=2`（另一 97s = 03:00 Timer 工作窗）、`>300=0`；B（01:43:33 起）max 97s、`>300=0`。
  5. `status.json` 稳定 `InChatReady` + `[message_content, input_box_entry]` + `ui_lock: unlocked` + `queue_size: 0` + `party_id_current=party_id_target=FM15321640` + **`timers_running: true`**。
  6. `message.dispatch.screen`=15 全部 `sent:true`、`sent:false`=0；无 `Cannot seat ...` / 无 `cannot find input box entry after one retry` 样本（AC-LIVE 未触发）。
  7. 外部控制台 `!stop` 暂停 01:25:46 → 01:28:34（168s），`toggle_paused`×2、`Timer manager paused/resumed`；按口径 `!stop` 暂停不计停机；期间 174s `state.ready` gap 非故障。
  8. Timer：`timers_running: true`；02:00–08:00 共 7 次整点触发（延迟 0.5–2.0s），对应 10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）全部 success；01:30:02 用户 `/seat` 业务拒绝（INFO）；复检窗口 08:51:46–47 用户 Chainer `/admin 1`（`Invited Chainer as administrator @Chainer`）与 `/recommend off`（`派对推荐已设置为: 关闭 @Chainer`）均 success，08:51:48 greet 发送成功。
  9. 复检窗口新增 W ×2（均事件驱动、自愈）：08:51:36 `No occupant for seat 9`（Chainer 进房自动续约座位 9 后 `seat_check:9` 瞬态；随后 collapse、锁释放）；08:51:44 `close_button_1 … not found within 1.5 seconds`（`/admin 1` 确认框收起走 `close_button` 兜底成功；08:51:46 资料卡已收起、命令 success）。非周期。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。仅使用 `pane list`、`pane read`、`pane run`（及脚本内 `curl`/`adb`/`ps`/`git` 只读子命令）；未使用 ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web`）注入 | **遵守**。08:39 `pane list` 确认：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w1:p5`/`w1:pC` logs shell、`w1:p9`/`w1:pA` 仓库 shell（标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库根）、`w2:p1` ChainerTrader。**只向 `w1:pA`** 注入只读脚本/命令；其余面板未注入、未读。 |
| 3 | 长脚本 base64 上传 `/tmp/run67_*` 再执行；多命令写脚本；不覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`、`run65_*`、`run66_*` | **遵守**。仅新增 `/tmp/run67_*`（清单见 §5）；未覆盖/删除任何历史文件。 |
| 4 | 健康时不制造动作：不重启、不 kill、不 `adb connect`、不 `git pull`/merge/checkout/stash/clean、不部署、不投递机器人命令 | **遵守**。未执行 `./appium.sh`、`./run.sh`、任何 kill、adb connect、git 写操作、部署；未向机器人投递 `/` 或 `:` 命令。 |
| 5 | 远端遗留物 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不改远端源码/配置/脚本 | **遵守**。所有快照 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`data/room_state.json` 27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36 未变；`config.local.yaml` 2,258 B / mtime 2026-12-15 23:52:03 未变；`config.yaml:719 http_timeout: 90`。未修改远端任何文件。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；不建分支/worktree；只新增两份 `docs/patrol/run67-*.md` | **遵守**。本地仅写两份 run67 报告；未 add/commit/push；未建分支/worktree；未触碰 `.commandcode/`。 |
| 7 | 巡检脚本纪律：只读当前构建 run 目录 + 报告列出的少数历史 run 目录；禁止 `glob artifacts/2026*` 全量扫描；逐行流式，禁止全量 events 读入内存 | **遵守**。详见 §4：仅读 4 个明确列出的 run 目录 events、4 个主日志、5 个 chat；全程逐行流式；未读取其他 run 目录文件；仅对 artifacts 做目录名列表（`ls -1dt artifacts/2026* \| head -12` 与快照脚本 `os.scandir("artifacts")` 取最新目录名）。 |
| 8 | 不启动子 agent / helper workers | **遵守**。全部工作由本节点直接完成。 |

---

## 0.1 结论速览

| 项 | 快照 1（08:41:57 CST） | 快照 2（08:46:15，+258s） | 快照 3（08:49:31，+454s） | 快照 4（08:52:10，+613s） | 判定 |
|---|---|---|---|---|---|
| HEAD / 分支 / tag | `e3f81459` / main / `v0.354.2` | 同 | 同 | 同 | 【已证实】未变；`origin/main` 同 SHA |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同 | 同 | 同 | 【已证实】遗留物未动 |
| SharePlay 三件套 PID | `3953686`（bash ./run.sh，01:25:20）/ `3953714`（uv run，01:25:21）/ `3953717`（.venv/bin，01:25:21） | 同 | 同 | 同 | 【已证实】未重启 |
| uiautomator2 adb PID | `3954586`（logcat，01:28:35）/ `3954614`（instrument，01:28:38） | 同 | 同 | 同 | 【已证实】未变 |
| Appium PID / `/status` | `2880692/2880695`（Dec 17 22:08:50）；HTTP 200 `ready:true` v2.13.1 | 同 | 同 | 同 | 【已证实】健康、未重启 |
| adb 设备 / 探活 | `emulator-5554 device`、`goldens-galaxy-note9…:5555 device`；rc=0（78ms / 80ms） | 双设备；rc=0（71ms / 95ms） | 双设备；rc=0（75ms / 87ms） | 双设备；rc=0（66ms / 98ms） | 【已证实】双设备在线、链路健康 |
| 主日志 | 1,648 行 / 150,328 B / mtime 08:41:31；D615 I830 C27 E1 NONE174 **W1**；Traceback=1 | 1,649 行 / 150,451 B / mtime 08:44:53；D615 I831 C27 E1 NONE174 W1；TB1 | 1,650 行 / 150,565 B / mtime 08:48:58；D615 I832 C27 E1 NONE174 W1；TB1 | 1,768 行 / 160,847 B / mtime 08:51:58；D672 I887 C30 E1 NONE175 **W3**；TB1 | 【已证实】快照 1–3 仅 +2 条 I；快照 4 新增 Chainer 进房/`/admin` 行为日志与 2 条事件驱动自愈 W；E/TB 不变 |
| `status.json` | ts 08:41:56：`InChatReady`、双锚点、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`×2、`timers_running: true` | ts 08:46:14 同 | ts 08:49:29 同 | ts 08:52:10 同 | 【已证实】收敛稳定 |
| events | total 43,127，**全 INFO** | 43,592，全 INFO | 43,937，全 INFO | 44,082，**全 INFO**（non-INFO 0；command 13/13/13：12 ok / 1 业务拒绝；screen 15 true / 0 false；suppressed 26；queue.drain 12/12） | 【已证实】无 WARNING/ERROR |
| `driver.request_timeout` / reinit / recovery | 0 / start 1, ok 1, error 0 / reinitialized 1, failed 0, retry 1, retry_failed 0 | 同 | 同 | 同 | 【已证实】仅 01:28 恢复样本；无 request_timeout 样本 |
| `state.ready` | 14,341；last 08:41:56；max gap 174s；>30=21、>90=2、>300=0 | 14,496；last 08:46:14；max gap 174s | 14,611；last 08:49:29；max gap 174s | 14,655；last 08:52:10；max gap 174s；>30=22、>90=2、>300=0 | 【已证实】无 >300s gap |
| `chat.log` | 225 行 / 17,277 B / mtime 08:37:29 | 233 行 / 17,932 B / mtime 08:45:29 | 233 行 / 17,932 B / 08:45:29 | 236 行 / 18,154 B / mtime 08:51:50 | 【已证实】持续推进 |
| `data/room_state.json` / config | 27 B / `71a68c27…` / 10:23:36；`http_timeout: 90` | 同 | 同 | 同 | 【已证实】未变 |
| 人工恢复 | **未做任何人工恢复** | — | — | — | 【已证实】无停机、无重启 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-21 08:39 CST）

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

### 2.1 首轮官方快照（远端 `2026-12-21 08:41:57 CST`，`/tmp/run67_snap1.out`）

```text
=== TS === 2026-12-21 08:41:57
=== HEAD === e3f814592f78e2a6c4927d9aa035f3ff929bf200 / main / v0.354.2
  log: e3f81459 fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）
  origin/main ref = e3f814592f78e2a6c4927d9aa035f3ff929bf200
=== GIT STATUS ===  M appium.sh / ?? 200 / ?? 260 / ?? 300
=== PROCESSES ===
  2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
  2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
  3953686 Mon Dec 21 01:25:20 2026 bash ./run.sh
  3953714 Mon Dec 21 01:25:21 2026 uv run ushareiplay
  3953717 Mon Dec 21 01:25:21 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
  3954586 Mon Dec 21 01:28:35 2026 adb … -s goldens-galaxy-note9…:5555 logcat -v threadtime
  3954614 Mon Dec 21 01:28:38 2026 adb … -s goldens-galaxy-note9…:5555 shell am instrument … uiautomator2 …
=== APPIUM STATUS === HTTP_CODE=200 {"value":{"ready":true,…,"build":{"version":"2.13.1"}}}
=== ADB DEVICES === emulator-5554 device (transport_id:1)；goldens-galaxy-note9.tail70818.ts.net:5555 device (transport_id:35)
  PROBE emulator-5554 rc=0 78ms ok；PROBE 无线 rc=0 80ms ok
=== MAIN LOG STAT === 1,648 行 / 150,328 B / mtime 2026-12-21 08:41:31 / first 12-21 01:25:32 / last 12-21 08:41:31
=== MAIN LOG LEVELS === {"D": 615, "I": 830, "C": 27, "E": 1, "NONE": 174, "W": 1}；Traceback=1
=== MARKERS === logger 设置完成=2, toggle_paused=2, paused by !stop=1, Timer manager started=1,
  Timer manager stopped=0, Loaded 33 timers=2, _on_driver_reinit=1, _console_input=2,
  Triggering timer=7, Playback started=7, send_playing_message=121, 未找到座位面板按钮=1,
  room_name_in_dialog=8, expand_rescan_and_collapse=5, userRoot=2；Application stopped=0,
  初始化 Appium Remote Driver 失败=0, Failed to write observability event=0, wall-clock budget=0,
  bounded_connection=0, observability-writer=0, Cannot seat=0, cannot find input box entry after one retry=0
=== W/E SIGNATURES ===
  1 x [E] expand_rescan_and_collapse - Error during expand_rescan_and_collapse: Traceback (most recent call last):  (01:25:52)
  1 x [W] _read_first_track - 读取歌单第一行失败: … com.tencent.qqmusic:id/item_layout … StaleElementReferenceException  (04:00:28)
=== LOCKS === ui_lock acq=67 rel=67 end_held=0 over=0 under=0；chat_backfill 17/17
=== CHAT LOG === chat.log: 225 行 / 17,277 B / mtime 08:37:29
=== RUN DIR === 20261221-012522-095e1a05
=== STATUS JSON === ts=2026-12-21T08:41:56+08:00；soul_ui_state=InChatReady；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；
  party_id_current=party_id_target=FM15321640；foreground_app=Soul；qqmusic_ui_state=Unknown；timers_running=true
=== ROOM STATE === 27 B / mtime 2026-12-20 10:23:36 / sha256 71a68c27… / {"expected_party_id": null}
=== CONFIG === config.yaml 47243 B / mtime 2026-12-19 06:05:53；config.local.yaml 2258 B / mtime 2026-12-15 23:52:03；config.yaml:719 http_timeout: 90
=== EVENTS (artifacts/20261221-012522-095e1a05，至 08:41:57) === total 43,127，全部 INFO（nonINFO=0）
  counts: app.start=1；driver.init.start/ok=1/1；driver.reinit.start/ok/error=1/1/0；
  recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0；state.ready=14,341；
  state.snapshot=14,346；command.received/dispatch/result=11/11/11（10 ok / 1 fail）；command.retry=0；
  queue.drain.start/end=11/11；queue.enqueue=0；message.dispatch.screen=15（sent_true 15 / sent_false 0）；
  message.dispatch.suppressed=22；automation.post_party_create.signal=14,341 / fired=0；
  driver.request_timeout=0
  state.ready: first 01:25:52, last 08:41:56, max gap 174.0s, >30=21, >90=2, >300=0
  top_gaps(>30s): 174.0s (01:25:52→01:28:46), 97.0s (03:00:01→03:01:38), 89.0s (08:00:00→08:01:29),
    80.0s (08:02:56→08:04:16), 59.0s (01:28:46→01:29:45), 58.0s (04:00:04→04:01:02), 57.0s (02:00:03→02:01:00),
    54.0s (05:00:02→05:00:56), 53.0s (07:00:01→07:00:54), 53.0s (06:00:01→06:00:54), 50.0s (01:40:49→01:41:39), 46.0s (02:02:39→02:03:25)
  state.snapshot: both=14,341, input_only=0, other=5
  reinit/recovery: 01:28:34 driver.reinit.start {get_page_source/read, blocked_seconds=0.009, attempt_index=1}
    01:28:44 driver.reinit.ok {duration_ms=9871}；recovery.reinitialized {dispatch_s=0.0, blocked_s=0.009, elapsed_s=9.881, retry=true}；recovery.retry
  err_samples: []
=== SNAP_END === 2026-12-21 08:41:57
```

- `message.dispatch.screen` 15 条全部 `sent:true`，`message_len` = 24, 12, 19, 27, 11, 23, 17, 27, 12, 27, 11, 24, 13, 23, 12；无 57 字符 / `Cannot seat ...` 样本。
- `toggle_paused=2`：`01:25:46 [C]_console_input:173 - !stop` → `toggle_paused:324 - paused: True` + `Timer manager paused`；`01:28:34 !stop` → `paused: False` + `Timer manager resumed`，共 168s；`paused by !stop` 子串 1（`01:25:52 [I]_process_events_once:721 - Stopping event processing: runtime is paused by !stop`）。
- 官方窗口（快照 1 时）唯一 W：`12-21 04:00:28 [W]_read_first_track:1257 - 读取歌单第一行失败: Message: The element 'By.id: com.tencent.qqmusic:id/item_layout' does not exist in DOM anymore; …`（04:00 `keyword_4` Timer 歌手模式；04:00:49 `Playback started: mode=singer, requester=Timer` 成功；可选信息降级，见 patrol §2.2/§3.6）。快照 4（08:52:10）新增 2 条事件驱动自愈 W，见 §2.4。
- 唯一 E/TB：`12-21 01:25:52 [E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback (most recent call last):` → `use_cases.py:750` → `_scan_all_rows_expanded:664` → `seat_panel_driver.py:215/162/186` → `seat_panel_reader.py:202 _desk_bounds`（stale `userRoot`）；启动期 `seat_expansion` + 外部 `!stop`（01:25:46）同刻；锁 01:25:52 已释放；此后未复发。

### 2.2 中间只读快照 2（远端 `2026-12-21 08:46:15 CST`，`/tmp/run67_snap2.out`；+258s，不计入 ≥10min）

```text
=== TS === 2026-12-21 08:46:15
=== HEAD / GIT STATUS / ORIGIN === 同快照 1（e3f8145 / main / v0.354.2；遗留物不变）
=== PROCESSES === 同快照 1（2880692/2880695；3953686/3953714/3953717；3954586/3954614）
=== APPIUM STATUS === HTTP 200 ready v2.13.1
=== ADB === 双设备 device；PROBE emulator rc=0 71ms；PROBE 无线 rc=0 95ms
=== MAIN LOG STAT === 1,649 行 / 150,451 B / mtime 2026-12-21 08:44:53 / first 01:25:32 / last 08:44:53
=== MAIN LOG LEVELS === {"D":615,"I":831,"C":27,"E":1,"NONE":174,"W":1}；Traceback=1
=== MARKERS === logger 设置完成=2, toggle_paused=2, paused by !stop=1, Timer manager started=1,
  Loaded 33 timers=2, _on_driver_reinit=1, _console_input=2, Triggering timer=7, Playback started=7,
  send_playing_message=122, 未找到座位面板按钮=1, room_name_in_dialog=8, expand_rescan_and_collapse=5, userRoot=2
=== LOCKS === ui_lock 67/67 end_held=0 over=0 under=0；chat_backfill 17/17
=== CHAT LOG === chat.log: 233 行 / 17,932 B / mtime 08:45:29
=== STATUS JSON === ts 2026-12-21T08:46:14+08:00；InChatReady、双锚点、unlocked、queue_size=0、FM15321640×2、timers_running=true
=== ROOM STATE / CONFIG === 同快照 1（sha 71a68c27…；http_timeout 90）
=== EVENTS === file bytes 9,692,723；total 43,592，全 INFO
  counts 同快照 1（state.ready=14,496；state.snapshot=14,501；command 11/11/11（10 ok / 1 fail）；
  message.dispatch.screen=15 true / 0 false；reinit 1/1/0；recovery 1/0/1/0/0；request_timeout=0）
  state.ready: last 08:46:14，max gap 174.0s，>30=21，>90=2，>300=0；snapshot both=14,496 / other=5
=== SNAP_END === 2026-12-21 08:46:15
```

- 快照 2 与快照 1 对照：仅主日志 +1 行 I、events +465 条（全 INFO）、`state.ready` 14,341→14,496、`status.json` ts 08:41:56→08:46:14；PIDs/Appium/adb/遗留物完全一致；W/E/TB 计数不变（仍为那 1 W + 1 E/TB）。

### 2.3 中间只读快照 3（远端 `2026-12-21 08:49:31 CST`，`/tmp/run67_snap3.out`；+454s）

```text
=== TS === 2026-12-21 08:49:30（SNAP_END 08:49:31）
=== HEAD / GIT STATUS === 同快照 1（e3f8145 / v0.354.2；遗留物不变）
=== PROCESSES === 同快照 1（2880692/2880695；3953686/3953714/3953717；3954586/3954614）
=== APPIUM === HTTP 200 ready v2.13.1
=== ADB === 双设备；PROBE emulator rc=0 75ms；PROBE 无线 rc=0 87ms
=== MAIN LOG STAT === 1,650 行 / 150,565 B / mtime 2026-12-21 08:48:58 / first 01:25:32 / last 08:48:58
=== MAIN LOG LEVELS === {"D":615,"I":832,"C":27,"E":1,"NONE":174,"W":1}；Traceback=1
=== MARKERS === 同快照 2（logger=2, toggle_paused=2, paused by !stop=1, Timer started=1,
  Loaded 33 timers=2, _on_driver_reinit=1, Triggering timer=7, Playback started=7, send_playing_message=123,
  未找到座位面板按钮=1, room_name_in_dialog=8, expand_rescan_and_collapse=5, userRoot=2；W/E sig 同快照 1）
=== LOCKS === ui_lock 67/67 end_held=0；chat_backfill 17/17
=== CHAT === chat.log 233 行 / 17,932 B / mtime 08:45:29
=== STATUS JSON === ts 2026-12-21T08:49:29+08:00；InChatReady、双锚点、unlocked、queue_size=0、FM15321640×2、timers_running=true
=== EVENTS === file bytes 9,769,428；total 43,937，全 INFO
  counts: state.ready=14,611；state.snapshot=14,616；command 11/11/11（10 ok / 1 fail）；
  message.dispatch.screen=15 true / 0 false；reinit 1/1/0；recovery 1/0/1/0/0；request_timeout=0
  state.ready: last 08:49:29，max gap 174.0s，>30=21，>90=2，>300=0；snapshot both=14,611 / other=5
=== ROOM STATE / CONFIG === 同快照 1（sha 71a68c27…；http_timeout 90）
=== SNAP_END === 2026-12-21 08:49:31
```

### 2.4 终轮复检快照 4（远端 `2026-12-21 08:52:10 CST`，`/tmp/run67_snap4.out`；距快照 1 **613s = 10m13s ≥10min**）

```text
=== TS === 2026-12-21 08:52:10（SNAP_END 08:52:11）
=== HEAD / GIT STATUS / ORIGIN === 同快照 1（e3f8145 / main / v0.354.2； M appium.sh、?? 200/260/300）
=== PROCESSES === 同快照 1（Appium 2880692/2880695；SharePlay 3953686/3953714/3953717；
  uiautomator2 3954586/3954614）+ 4069247（08:52:09 adb … dumpsys media_session，瞬时子进程）
=== APPIUM STATUS === HTTP 200 {"value":{"ready":true,…,"build":{"version":"2.13.1"}}}
=== ADB === 双设备 device；PROBE emulator rc=0 66ms；PROBE 无线 rc=0 98ms
=== MAIN LOG STAT === 1,768 行 / 160,847 B / mtime 2026-12-21 08:51:58 / first 12-21 01:25:32 / last 12-21 08:51:58
=== MAIN LOG LEVELS === {"D": 672, "I": 887, "C": 30, "E": 1, "NONE": 175, "W": 3}；Traceback=1
=== MARKERS === logger 设置完成=2, toggle_paused=2, paused by !stop=1, Timer manager started=1,
  Loaded 33 timers=2, _on_driver_reinit=1, _console_input=2, Triggering timer=7, Playback started=7,
  send_playing_message=123, 未找到座位面板按钮=1, No occupant for seat=1, room_name_in_dialog=8,
  expand_rescan_and_collapse=5, userRoot=2；Application stopped=0、初始化失败=0、observability 相关=0
=== W/E SIGNATURES ===
  1 x [E] expand_rescan_and_collapse - Error during expand_rescan_and_collapse: Traceback … (01:25:52)
  1 x [W] _read_first_track - 读取歌单第一行失败: … com.tencent.qqmusic:id/item_layout … (04:00:28)
  1 x [W] _handle_occupied_seat - No occupant for seat N  (08:51:36)
  1 x [W] wait_for_element_clickable - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds  (08:51:44)
=== LOCKS === ui_lock acq=76 rel=76 end_held=0 over=0 under=0；chat_backfill acq=19 rel=19
=== CHAT LOG === chat.log: 236 行 / 18,154 B / mtime 2026-12-21 08:51:50
=== RUN DIR === 20261221-012522-095e1a05
=== STATUS JSON === ts=2026-12-21T08:52:10+08:00；soul_ui_state=InChatReady；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；
  party_id_current=party_id_target=FM15321640；timers_running=true；foreground_app=Soul；qqmusic_ui_state=Unknown
=== ROOM STATE / CONFIG === 同快照 1（sha256 71a68c27… / mtime 12-20 10:23:36；http_timeout 90）
=== EVENTS === file bytes 9,801,646；total 44,082，全部 INFO（nonINFO=0）
  counts: app.start=1；driver.init.start/ok=1/1；driver.reinit.start/ok=1/1；recovery.reinitialized=1；
  recovery.retry=1；driver.request_timeout=0；recovery.failed=0；state.ready=14,655；state.snapshot=14,661；
  command.received/dispatch/result=13/13/13（12 ok / 1 业务拒绝）；command.retry=0；queue.drain.start/end=12/12；
  message.dispatch.screen=15（sent_true 15 / sent_false 0）；message.dispatch.suppressed=26；
  automation.post_party_create.signal=14,655 / fired=0
  state.ready: first 01:25:52, last 08:52:10, max gap 174.0s, >30=22, >90=2, >300=0
  state.snapshot: both=14,655, input_only=0, other=6
  reinit/recovery: 同快照 1（唯一 01:28:34–44；dispatch_s=0.0、blocked_s=0.009、elapsed_s=9.881）
  err_samples: []
=== SNAP_END === 2026-12-21 08:52:11
```

- **快照 3→4（08:49:31→08:52:10）新增活动（事件驱动、自愈）**：
  - 08:50:36 `[C]update_online_users:234 - User left: 希格瑞`；08:51:24 `[C]update_online_users:240 - User entered: Chainer`（在线 5→6）→ 自动续约座位 9（level 9，9h）→ `seat_check:9` → 展开面板 → 08:51:36 `[W]_handle_occupied_seat:1288 - No occupant for seat 9` → 收起面板、08:51:37 释放 `seat_check:9`。
  - 08:51:37–46 用户 Chainer 发送 `/admin 1`（silent）：在线抽屉 → 点击 Chainer → `manager_invite` → `confirm_invite` → 08:51:44 `[W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds` → 08:51:45 点击 `close_button` → 08:51:46 `dismiss_admin_confirm:714 房管确认框已收起` + `close_profile_card:676 [online_drawer] 资料卡已收起` → `command.result` success（`Invited Chainer as administrator @Chainer`）；08:51:46–47 `/recommend off` success（`派对推荐已设置为: 关闭 @Chainer`）。
  - 08:51:48 greet 成功（`Clicked greet button` / `Sent greeting message`）；08:51:51–55 `chat_backfill` 19/19；08:51:56–58 `input_drawer` 关闭。
  - 事件增量（快照 3→4）：events +145（43,937→44,082，全 INFO）；command 11→13（+2 成功：`admin`、`recommend`）；`message.dispatch.suppressed` 22→26（+4：`/admin`/`/recommend` 静默回执与命令回显）；`message.dispatch.screen` 仍 15 true / 0 false；`state.ready` 14,611→14,655（`>30=21→22`）；locks `ui_lock` 67→76 对（+9 对：`seat_check:9`、`command:admin`、`command:recommend`、`chat_backfill`×2 等，均平衡）；chat 233→236 行。
- 快照 4 的 2 条新增 W 与 1 条 04:00:28 W 均**孤立、事件驱动、自愈**；`state.ready` >90s 仍仅 2 条（174s 外部 `!stop` 暂停、97s 03:00 Timer 工作窗），`>300=0`。

### 2.5 与 run66 末次快照（01:43:33）的连续性对照（D3）

| 项 | run66 收尾快照（01:43:33 CST） | 本轮快照 1（08:41:57 CST） | 判定 |
|---|---|---|---|
| HEAD / tag | `e3f8145` / `v0.354.2` | 同 | 【已证实】未变 |
| SharePlay PIDs | `3953686/3953714/3953717`（01:25:20–21） | 同 | 【已证实】7h16m 未重启 |
| Appium PIDs | `2880692/2880695`（Dec 17 22:08:50），200/ready | 同 | 【已证实】未重启 |
| adb / 探活 | 双设备；rc=0 72ms / 91ms | 双设备；rc=0 78ms / 80ms | 【已证实】健康 |
| 主日志 | 334 行 / 28,617 B / 01:41:50；W0 / E1 / TB1 | 1,648 行 / 150,328 B / 08:41:31；**W1** / E1 / TB1 | 【已证实】+1,314 行；新增 W=04:00:28 `_read_first_track`（自愈）；E/TB 仍为同一 01:25:52 启动瞬态（复检窗口另新增 2 条事件驱动自愈 W，见 §2.4） |
| events | 1,229 全 INFO | 43,127 全 INFO | 【已证实】+41,898 条，仍全 INFO |
| `status.json` | ts 01:43:31；InChatReady、双锚点、unlocked、queue0、FM15321640×2、timers true | ts 08:41:56；同 | 【已证实】收敛稳定 |
| `Application stopped` / `logger 设置完成` | 0 / 2 | 0 / 2 | 【已证实】无停机/无重启 |
| 遗留物 / room_state / config | 未变 | 未变（sha `71a68c27…`） | 【已证实】保持原样 |

---

## 3. 服务恢复

**本轮未做任何人工恢复。** 依据：

- 快照 1/2/3/4 SharePlay 三件套 PID、Appium PID、uiautomator2 adb PID 全程一致；`Application stopped`=0、`logger 设置完成`=2；Appium HTTP 200/ready；adb 双设备在线且探活 rc=0；`status.json` 收敛稳定。
- 未执行 `./appium.sh`、`./run.sh`、kill、adb connect、git pull/merge/checkout/stash/clean、部署或向机器人投递命令。
- 01:25:46–01:28:34 的 `!stop` 暂停/恢复及 01:28:34–44 的 `driver.reinit.*` 是部署后外部控制台既有操作 + 服务自身恢复（run66 部署报告已记录），非本轮触发。
- 停机时间线口径：A（24h）内 3 次构建/部署切换（#601 已在运行；11:47 v0.352.4；22:04 894e6185；01:25 e3f8145）对应日志文件切换（`logger 设置完成` A=6 = 3 次启动×2）；C/B `logger 设置完成`=2。属既定构建/部署切换，不列非计划停机。外部 `!stop` 暂停 3 次（23:21:25–23:22:22 57s；01:20:15–01:21:46 91s；01:25:46–01:28:34 168s）不计停机。

---

## 4. 巡检脚本纪律自检（AC-CONTENTION 对照）

| 项 | 本轮实测 |
|---|---|
| 读取的 run 目录（**仅 4 个**） | `artifacts/20261220-014056-7a6c10db`（#601）、`artifacts/20261220-114709-6ce7c764`（v0.352.4）、`artifacts/20261220-220429-da1c68d2`（894e6185）、`artifacts/20261221-012522-095e1a05`（当前 e3f8145） |
| 读取的主日志文件（4 个） | `UShareIPlay_2026-12-20_11-46-44.log`（#601）、`UShareIPlay_2026-12-20_22-03-14.log`（v0.352.4）、`UShareIPlay_2026-12-21_01-22-02.log`（894e6185）、`UShareIPlay.log`（e3f8145） |
| 读取的 chat 文件（5 个） | `chat_2026-12-20_01-39-47.log`、`chat_2026-12-20_11-46-37.log`、`chat_2026-12-20_22-03-04.log`、`chat_2026-12-21_01-14-55.log`、`chat.log` |
| 总行数 / 总字节 | events 168,254 行 / 37,431,655 B；主日志 9,646 行 / 876,637 B；chat 1,737 行 / 136,028 B；**合计 38,444,320 B（≈36.7 MiB）** |
| 是否全量扫 artifacts | **否**。仅 `ls -1dt artifacts/2026* \| head -12`（目录名）、`os.scandir("artifacts")` 取最新目录名；**未读取**其他 ~1,440 个目录的任何文件 |
| 内存口径 | 全部 `for line in open(...)` 逐行流式；events 不累积、不 `read()`/`splitlines()`；仅保留 per-segment 计数、截断样本列表（≤40 条）、Top-15 gaps；主日志/chat 亦流式 |
| 耗时 | `run67_an.py`：**5.37s**（单进程，08:44:04 CST 执行）；`maxrss_kb=15,216`（≈14.9 MiB）；快照脚本每次 ~1–2s |
| 与远端恢复窗口错开 | 执行时窗（08:44 前后）内无远端恢复/停滞：C/B 无新增 `driver.reinit.*`/`recovery.*`（唯一恢复 01:28）；`state.ready` 持续推进（快照 1→2→3 正常增长）；未执行重负载命令；早间低负载窗口 |
| 异常/争用观测 | 本轮分析期间无服务异常；各快照均正常；无迹象表明巡检造成远端扰动 |

---

## 5. 本轮执行过的远端命令与 `/tmp` 文件

所有远端动作均经 `herdr --machine ushare-play-103 pane list/read/run`，仅向 `w1:pA` 注入：

```text
# 只读/脚本（均在 w1:pA）
herdr --machine ushare-play-103 pane list
herdr … pane run w1:pA "date …; git rev-parse HEAD; git log -1; git tag; git status --short; ls -la ../logs; ls -1dt artifacts/2026* | head -12" → /tmp/run67_survey.out
herdr … pane run w1:pA "head -n 16 …；ls … chat*.log；ls … UShareIPlay*.log"
herdr … pane run w1:pA "{ head UShareIPlay.log; tail; head events.jsonl; … }" → /tmp/run67_peek.out
herdr … pane run w1:pA "ls status.json …；find … -name status.json"；"{ cat status.json; ls run dir; }" → /tmp/run67_peek2.out
herdr … pane run w1:pA "{ head chat.log; grep [W]/[E]; grep 未找到座位面板按钮; grep Triggering timer; grep message.dispatch.screen }" → /tmp/run67_peek3.out
herdr … pane run w1:pA "{ sed -n 908,970p UShareIPlay.log; grep chat gift; grep -o prefix events }" → /tmp/run67_peek4.out
herdr … pane run w1:pA "{ grep Triggering timer / Timer manager / :next / send_screen_message across 4 main logs }" → /tmp/run67_peek5.out
herdr … pane run w1:pA "{ grep [W]/[E]; grep 1650..1770; grep events command.result 08:51+ }" → /tmp/run67_peek6.out；"{ grep [W]; sed 1700,1768p main log }" → /tmp/run67_peek7.out
# 脚本（base64 上传 → /tmp/run67_*，输出独立 .out）
run67_snap.py → /tmp/run67_snap1.out、/tmp/run67_snap2.out（+ snap2.ts）、/tmp/run67_snap3.out（+ snap3.ts）、/tmp/run67_snap4.out（+ snap4.ts）
run67_an.py   → /tmp/run67_an.out
```

- 远端 `/tmp` 本轮新增：`run67_survey.out`、`run67_peek.out`、`run67_peek2.out`、`run67_peek3.out`、`run67_peek4.out`、`run67_peek5.out`、`run67_peek6.out`、`run67_peek7.out`、`run67_snap.b64`、`run67_snap.py`、`run67_snap1.out`、`run67_snap2.out`、`run67_snap2.ts`、`run67_snap3.out`、`run67_snap3.ts`、`run67_snap4.out`、`run67_snap4.ts`、`run67_an.b64`、`run67_an.py`、`run67_an.out`。**未覆盖/删除任何历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`、`run65_*`、`run66_*` 文件；未修改远端仓库/日志/artifact 任何文件。**
- 本地只读：`date`、`git rev-parse HEAD`、`git status --short`、`git log -1`、`git tag`、`gh auth status`、4 条 `gh issue/pr list` 查询（只读、未切账号）、读 6 份 run66 报告。

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**，未执行 `./appium.sh` / `./run.sh` / `adb connect` / git 写操作。
- **未改远端源码/配置/遗留物**，未清理 ` M appium.sh`、`?? 200/260/300` 等。
- **未向机器人投递任何命令**（无 `/` 或 `:` 消息），未代发 `/timer`、`/admin`、`/seat` 等。
- **未做脚本化真机 E2E**（#589/#592/#593/#587）。
- **未改产品代码/测试/配置；未 `git add`/`commit`/`push`；未建分支/worktree**；仅新增本报告与 `run67-patrol-report.md`；`.commandcode/` 未触碰。
- **未读取非列出的 run 目录文件**；未运行全量 artifacts 扫描。

---

## 7. 健康结论与标注

| 项 | 分档 | 说明 / 证据 |
|---|---|---|
| 快照 1/2/3/4 PID、Appium 200/ready、adb 双设备探活 rc=0、HEAD/tag、遗留物一致 | 【已证实】 | `/tmp/run67_snap{1,2,3,4}.out`；快照 4 探活 66ms / 98ms |
| 无人工恢复、无进程重启、`Application stopped`=0、`logger 设置完成`=2 | 【已证实】 | 各次快照与主日志 markers |
| 当前构建主日志：快照 1–3 W=1 / E=1 / TB=1；快照 4 W=3 / E=1 / TB=1（新增 08:51:36 `No occupant for seat 9`、08:51:44 `close_button_1` 等待 1.5s，均事件驱动自愈） | 【已证实】 | `/tmp/run67_an.out`、各快照；主日志行 1725 / 1737 |
| 官方窗口唯一 W `_read_first_track` 04:00:28（Timer 歌手模式，可选信息降级，04:00:49 播放成功）；复检窗口 +2 W（08:51:36 `No occupant for seat 9`、08:51:44 `close_button_1` 1.5s 等待） | 【已证实】 | 主日志 12-21 04:00:14–04:00:49；行 914/1725/1737；`qq_music_ui_driver.py:1237-1258` |
| 唯一 E/TB `expand_rescan_and_collapse` 01:25:52（部署启动期 + 外部 `!stop` 同刻；未复发） | 【已证实】 | 主日志行 84/155；run66 部署报告 §5-2 |
| events 全 INFO（43,127→43,592→43,937→快照 4）；无 `driver.request_timeout`/`recovery.failed`/`retry_failed` | 【已证实】 | 各快照、`/tmp/run67_an.out` |
| 唯一当前构建恢复样本 01:28:34–44（外部 `!stop` 恢复后；dispatch_s=0.0、blocked_s=0.009、elapsed_s=9.881、retry=true） | 【已证实】 | events；**非 request_timeout 样本** |
| `state.ready` 无暂停 gap <300s（C max 174s 暂停窗；B max 97s Timer 窗；>300=0） | 【已证实】 | events；`/tmp/run67_an.out` |
| 外部 `!stop` 暂停 01:25:46–01:28:34（168s）；不计停机 | 【已证实】 | main log C 行、`Timer manager paused/resumed` |
| Timer `timers_running:true`；02:00–08:00 7 次准点触发（0.5–2.0s），10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）全部 success；01:30 `/seat` 业务拒绝；复检窗口 `/admin 1`、`/recommend off` success | 【已证实】 | 快照 status、主日志 `Triggering timer`、events command.result |
| AC-LIVE 当前构建无样本（`Cannot seat`=0、`sent:false`=0、`cannot find input box entry after one retry`=0） | 【未验证（无触发样本）】 | events `message.dispatch.screen` 15 全 true；patrol §3.0 |
| `bounded_connection` watchdog / 异步事件落盘失败路径 | 【未验证（无触发样本）】 | 相关 marker 全 0；代码已核对（无新事件名/无新常规日志） |
| 巡检扫描纪律 / 争用（AC-CONTENTION） | 【已证实按纪律执行；因果未证实】 | §4：4 run 目录、流式、38.4 MB、5.37s、maxrss 15,216 KB；未全量扫 artifacts |
| 远端遗留物与 `room_state.json` | 【已证实】 | 各次快照一致 |

> 健康报告结束：run67 快照 1（08:41:57 CST）与快照 4（08:52:10 CST，间隔 613s ≥10min）显示当前构建 **e3f8145 / v0.354.2** 服务进程、Appium、adb、状态与遗留物全程健康、无人工恢复、无新增 E/Traceback、events 全 INFO、`state.ready` 无 >300s gap；当前构建 W=3（04:00:28 `_read_first_track`、08:51:36 `No occupant for seat 9`、08:51:44 `close_button_1` 1.5s 等待）均事件驱动、自愈，E/TB=1 为 01:25:52 启动期瞬态且未复发；AC-LIVE 无新样本（08:51 Chainer 进房走 `No occupant` 而非 `Cannot seat`）；本轮巡检判定 **B（仅观察）**。
