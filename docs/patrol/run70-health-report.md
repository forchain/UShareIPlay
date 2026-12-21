# run70 巡检第一步：远端健康检查（当前构建 8564368 / v0.356.2；服务进程全程健康、无人工恢复；两次官方快照间隔 630s）

- 主控 task：`task_1e3de4e18f4a`；dispatch：`ctx_f23b20973081`；terminal：`term_c76b0f86-7416-47ca-ba9b-239cfc3700c0`；run id：`run_a97b9c3ee6e2`；轮次：run70（2026-12-21 20:1x–20:2x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-21 20:12:59 CST`**（`/tmp/run70_snap1.out`，脚本 TS `20:12:59`、SNAP_END `20:12:59`）。
- 官方二次快照：**远端 `2026-12-21 20:23:28–29 CST`**（`/tmp/run70_snap2b.out`，TS `20:23:28`、SNAP_END `20:23:29`；距快照 1 **630s ≥600s ≥10min**）。另有一次早检快照 2a：远端 `2026-12-21 20:21:27–28 CST`（`/tmp/run70_snap2.out`；距快照 1 508s，未满 10min，仅作中间健康复核，不计官方二次快照）。
- 当前构建：**`8564368fc470886618cacfddc6d5593415103ff9`（tag `v0.356.2`，run69 PR #609 squash）**；远端进程自 **2026-12-21 16:31:56 CST** 起未重启（SharePlay PIDs `11695/11722/11725`）；至官方快照 1 约 3h41m03s（13,263s），至官方快照 2 约 3h51m32s（13,892s）。`Application stopped`=0、`logger 设置完成`=2（每启动 2 行），**无进程重启/无人工恢复**。
- 本地 HEAD：`fd230f9`（`docs: 归档 run69 巡检收尾报告`）；本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。远端 HEAD `8564368` = `origin/main`。
- 关联报告：[run70-patrol-report.md](./run70-patrol-report.md)（判定 **B（无修复链）**，本轮无必修项，观察项见 patrol §6）。
- **本轮健康检查结论（已证实）**：
  1. SharePlay 三件套 / Appium / adb / `/status` / `status.json` / 遗留物在快照 1、2a、2 完全一致，**无人工恢复**，未重启任何服务。进程连续性自 run69 收尾只读复核（16:46:16）起未中断：PIDs `11695/11722/11725` 与 Appium `2880692/2880695` 均未变。
  2. 当前构建主日志快照 1 为 **2,261 行 / 206,388 B，W=21 / E=0 / Traceback=0**；快照 2a 为 2,281 行 / 208,209 B（W21/E0/TB0）；官方快照 2 为 **2,313 行 / 211,200 B，W=21 / E=0 / Traceback=0**（快照 1→2 只增 D/I/NONE/C，W/E/TB 未增长）。21 条 W 全部事件驱动（react_to_page 非就绪恢复 9、No occupant 3、Seat identity conflict/ghost duplicate 6、close_button_1 1、StaleObjectException 1、greet 1），无 E、无 Traceback、无周期性/轮询驱动 WARNING，详见 patrol §2.3。
  3. events（显式当前 run 目录 `artifacts/20261221-163159-39f73f05`）快照 1 **17,607 条全 INFO**，快照 2 为 **18,043 条全 INFO**（nonINFO=0）；`driver.request_timeout`=0、`driver.reinit.*`=0、`recovery.*`=0；`state.ready` max gap **313.0s**（20:00:02→20:05:15，`/fav` Timer 命令 + 全量座位重扫 + 标题更新连续持锁工作窗），`>90=2`（+117s 20:21:19→20:23:16 进房自动邀请入座工作窗）、`>300=1`；均经日志逐段归因为正常持锁工作窗，无暂停、无驱动异常。
  4. `status.json`：`InChatReady` + 双锚点 `["message_content","input_box_entry"]` + `ui_lock: unlocked` + `queue_size: 0` + `party_id_current=party_id_target=FM15321640` + `timers_running: true` + `foreground_app=Soul`；快照 1/2a/2 一致。
  5. 当前构建 19 条命令结果：**15 ok / 4 fail**，4 条 fail 全为业务拒绝（`/seat` 无相邻空位 ×3：16:34:24、18:28:35、19:04:29；`/admin` 已是管理员 ×1：18:28:20），**功能失败 0 条**；静默/非静默回执均正常（`message.dispatch.screen` 快照 1 31 条 → 快照 2 32 条，全部 `sent:true`、`sent:false`=0）。
  6. Timer（33 个已加载，`timers_running=true`）：当前构建共 5 次触发，全部成功——17:00:01 `radio_17` `/radio daily`（17:00:51 `Playback started: mode=radio, song=I Hate Love`，经 `_daily_radio_trigger:845 已进入每日 30 首电台`）、18:00:01 `keyword_18` `/keyword run 热门`（18:00:44 `Playback started: mode=playlist`）、19:00:01 `keyword_19` `/keyword run 古典`（19:00:59 `Playback started: mode=playlist`）、19:00:01 `theme_home` `/theme 回家`（19:00:16 主题已更新）、20:00:02 `fav_20` `/fav`（20:02:16 `Playback started: mode=favorites, song=Stranger to Me`）。`Playback started`=4、`Playback failed`=0、`Playback rejected`=0。**15:00 `keyword_15` 雷达未在本构建触发（部署 16:31:56 已过 15:00）**。
  7. **run69 P1/P2 修复真机路径未触发（维持 DEFER）**：新 marker `退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0、`expand_and_find_desk_snapshots`=0、`radar_timeout_page_source.xml`=0、`radio_radar_timeout`=0、`Radar page did not become ready`=0；旧签名 `snapshot_desks`=0、`Error accompanying user`=0、`Failed to accompany user`=0。当前 run 目录仅 `events.jsonl` + `status.json`（无 `radar_timeout_page_source.xml`）。`/seat` 的 `accompany_user` 扫描在本构建执行 3 次（16:34、18:28、19:04），均在无重绘场景下正常完成并返回业务拒绝（无相邻空位），未演练到 stale 重绘分支。
  8. **run68 P1 资料卡收尾级联在新构建继续生效**：`close_profile_card:676 资料卡已收起`=2（16:50:57、18:28:20），`资料页在屏但缺少底栏判据`=0；16:50:52–16:50:57 完整链路（`close_button_1` 1.5s 兜底 W → `close_button` 成功 → `dismiss_admin_confirm:714 房管确认框已收起` → `close_profile_card:676 资料卡已收起` → `command.result admin success=true`）。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。仅使用 `pane list`、`pane read`、`pane run`、`pane wait-output`；未使用 ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web`）注入 | **遵守**。20:10 `pane list` 确认：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`（focused）、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w1:p5`/`w1:pC` logs shell、`w1:p9`/`w1:pA` 仓库 shell（标题 `tony@ubuntu-24:~/github.com/forchain/UShareIPlay`、cwd 仓库根）、`w2:p1` ChainerTrader（未动）。**只向 `w1:pA`** 注入只读脚本/命令；其余面板未注入、未读。 |
| 3 | 长脚本 base64 上传 `/tmp/run70_*` 再执行；多命令写脚本；不覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`–`run69_*` 以及编排者预检 `/tmp/run70_snap.sh` | **遵守**。本轮新增 `/tmp/run70_snap.py`、`/tmp/run70_snap1.out`、`/tmp/run70_snap2.out`、`/tmp/run70_snap2b.out`、`/tmp/run70_an.py`、`/tmp/run70_an.out`、`/tmp/run70_an_time.out`、`/tmp/run70_detail.py`、`/tmp/run70_detail.out`、`/tmp/run70_snap_b64.txt`、`/tmp/run70_snap.b64`、`/tmp/run70_an.b64`（未触碰/覆盖/删除既有 `run69_*`、`run70_snap.sh` 与所有历史文件）。 |
| 4 | 健康时不制造动作：不重启、不 kill、不 `adb connect`、不 `git pull`/merge/checkout/stash/clean、不部署、不投递机器人命令 | **遵守**。未执行 `./appium.sh`、`./run.sh`、任何 kill、adb connect、git 写操作、部署；未向机器人投递 `/` 或 `:` 命令；仅做只读文件/日志/events 查询。 |
| 5 | 远端遗留物 ` M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不改远端源码/配置/脚本 | **遵守**。快照 1/2a/2 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；`data/room_state.json` 27 B / sha256 `71a68c27…` / mtime 12-21 10:23:52 未变；`config.local.yaml` 2,258 B / mtime 12-15 23:52:03 未变；`config.yaml` 47,439 B / mtime 12-21 11:18:34；`http_timeout: 90`（`config.yaml:721`）。未修改远端任何文件。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；不建分支/worktree；只新增两份 `docs/patrol/run70-*.md` | **遵守**。本地仅写两份 run70 报告；未 add/commit/push；未建分支/worktree；未触碰 `.commandcode/`。 |
| 7 | 巡检脚本纪律：只读当前构建 run 目录 + 报告列出的少数历史 run 目录；禁止 `glob artifacts/2026*` 全量扫描；逐行流式 | **遵守**：events 仅读 5 个明确列出的 run 目录（逐行流式）；仅对 `artifacts` 做目录名列表（`ls -1dt artifacts/2026* \| head -8`）与快照脚本 `os.scandir("artifacts")` 取最新目录名。**未做任何历史全量日志 grep**（run69 的 562 文件 / 160 MB ×2 扫描未重复）；额外上下文摘录均为对显式文件的 `sed -n`/`grep` 范围读取（详见 §4 与 patrol §0.8）。 |
| 8 | 不启动子 agent / helper workers | **遵守**。全部工作由本节点直接完成。 |

---

## 0.1 结论速览

| 项 | 快照 1（20:12:59 CST） | 快照 2a（20:21:27–28，早检，+508s） | 官方快照 2（20:23:28–29，+630s） | 判定 |
|---|---|---|---|---|
| HEAD / 分支 / tag | `8564368` / main / `v0.356.2` | 同 | 同 | 【已证实】未变；`origin/main` 同 SHA |
| `git status --short` | ` M appium.sh`、`?? 200/260/300` | 同 | 同 | 【已证实】遗留物未动 |
| SharePlay 三件套 PID | `11695`（bash ./run.sh）/`11722`（uv run）/`11725`（.venv/bin），起于 Dec 21 16:31:56 | 同 | 同 | 【已证实】未重启 |
| adb 子进程 | `11755`（logcat，16:31:59）/`11790`（uiautomator2，16:32:04） | 同 | 同 | 【已证实】未变 |
| Appium PID / `/status` | `2880692/2880695`（Dec 17 22:08:50）；HTTP 200 `ready:true` v2.13.1 | 同 | 同 | 【已证实】健康、未重启 |
| adb 设备 / 探活 | `emulator-5554 device`、`goldens-galaxy-note9…:5555 device`；rc=0（32ms / 229ms） | 双设备；rc=0（130ms / 522ms） | 双设备；rc=0（105ms / 111ms） | 【已证实】双设备在线、链路健康 |
| 主日志 | 2,261 行 / 206,388 B / mtime 20:12:22；D1046 I1008 NONE151 C35 **W21**（E 无）；TB=0 | 2,281 行 / 208,209 B / 20:21:21；D1055 I1018 NONE151 C36 **W21**；TB0 | 2,313 行 / 211,200 B / 20:23:23；D1070 I1030 NONE156 C36 **W21**；TB0 | 【已证实】快照 1→2 只增 D/I/NONE/C；W/E/TB 未增长 |
| `status.json` | ts 20:12:59：`InChatReady`、双锚点、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`×2、`timers_running: true` | ts 20:21:19 同 | ts 20:23:16 同 | 【已证实】收敛稳定 |
| events | total 17,607，**全 INFO**（command 19：15 ok / 4 fail；screen 31 true / 0 false；suppressed 28；queue.drain 23/23） | 18,039 全 INFO（command 19/19/19；screen 31） | 18,043 全 INFO（command 19/19/19；screen 32 true / 0 false） | 【已证实】无 WARNING/ERROR |
| `driver.request_timeout` / reinit / recovery | 0 / 0/0/0 / 0/0/0 | 同 | 同 | 【已证实】当前构建无恢复/超时样本 |
| `state.ready` | n=5,790；first 16:33:58；last 20:12:59；max gap 313.0s（20:00:02→20:05:15）；>30=23、>90=1、>300=1 | n=5,934；last 20:21:19；max 313.0s；>30=23、>90=1、>300=1 | n=5,935；last 20:23:16；max 313.0s；>30=24、>90=2（+117s 20:21:19→20:23:16）、>300=1 | 【已证实】313s 与 117s 均为持锁工作窗（见 §2.4）；无暂停/驱动异常 |
| `state.snapshot` 锚点 | both 5,790 / input_only 62 / other 10 | — | both 5,935 / input_only 62 / other 10 | 【已证实】非 both 样本集中在 react_to_page 非就绪空窗（patrol §2.3） |
| `chat.log` | 327 行 / 24,521 B / mtime 20:12:55 | 331 行 / 24,862 B / 20:20:45 | 341 行 / 25,667 B / 20:23:18 | 【已证实】持续推进 |
| `ui_lock` | acq=121 rel=121 end_held=0 over=0 under=0；chat_backfill 42/42 | acq=123 rel=122 end_held=1 over=0 under=0；chat_backfill 42/42 | acq=125 rel=124 end_held=1 over=0 under=0；chat_backfill 44/43 | 【已证实】无 under/over；快照瞬间 1 把锁在途（chat_backfill）为瞬时态 |
| `data/room_state.json` / config | 27 B / `71a68c27…` / 10:23:52；`http_timeout: 90` | 同 | 同 | 【已证实】未变 |
| 人工恢复 | **未做任何人工恢复** | — | — | 【已证实】无停机、无重启 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-21 20:10 CST）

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

### 2.1 首轮官方快照（远端 `2026-12-21 20:12:59 CST`，`/tmp/run70_snap1.out`）

```text
=== TS === 2026-12-21 20:12:59
=== HEAD ===
8564368fc470886618cacfddc6d5593415103ff9
main
8564368f fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证
v0.356.2
=== GIT STATUS ===  M appium.sh / ?? 200 / ?? 260 / ?? 300
=== ORIGIN_MAIN === 8564368fc470886618cacfddc6d5593415103ff9
=== PROCESSES ===
  11695 Mon Dec 21 16:31:56 2026 bash ./run.sh
  11722 Mon Dec 21 16:31:56 2026 uv run ushareiplay
  11725 Mon Dec 21 16:31:56 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
  11755 Mon Dec 21 16:31:59 2026 adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 logcat -v threadtime
  11790 Mon Dec 21 16:32:04 2026 adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument … uiautomator2 …
  2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
  2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
=== APPIUM STATUS === HTTP_CODE=200 {"value":{"ready":true,…,"build":{"version":"2.13.1"}}}
=== ADB DEVICES === emulator-5554 device；goldens-galaxy-note9.tail70818.ts.net:5555 device
  PROBE emulator-5554: rc=0 elapsed_ms=32 out=ok；PROBE 无线: rc=0 elapsed_ms=229 out=ok
=== MAIN LOG STAT === 2,261 行 / 206,388 B / mtime 2026-12-21 20:12:22 / first 12-21 16:32:12 / last 12-21 20:12:22
=== MAIN LOG LEVELS === {"D": 1046, "I": 1008, "NONE": 151, "C": 35, "W": 21}；Traceback=0（无 E 级记录）
=== MARKERS === logger 设置完成=2、Timer manager started=1、Loaded 33 timers=2、Triggering timer=10（脚本 marker 键重复计为 2×；grep 实测 5）、
  Playback started=4、send_playing_message=50、No occupant for seat=3、Failed to find greet button=1、
  Online users count mismatch=4、room_name_in_dialog=6、expand_rescan_and_collapse=12、
  close_profile_card=2、资料卡已收起=2、online_users_close=78、在线用户抽屉已关闭=39、react_to_page=13、
  press_back=43、message_content=9、keywords=4；
  Application stopped=0、toggle_paused=0、paused by !stop=0、_console_input=0、Timer manager stopped=0、
  _on_driver_reinit=0、初始化 Appium Remote Driver 失败=0、Failed to write observability event=0、
  wall-clock budget=0、bounded_connection=0、observability-writer=0、Playback rejected=0、Playback failed=0、
  cannot find input box entry after one retry=0、input_box_entry…10 seconds=0、Cannot seat=0、
  HTTPConnectionPool=0、Read timed out=0、NoneType=0；
  run69 新 marker：退避后就地重找再读=0、座位桌位节点持续被界面重绘=0、expand_and_find_desk_snapshots=0、
  radar_timeout_page_source.xml=0、radio_radar_timeout=0、Radar page did not become ready=0、
  Error accompanying user=0、snapshot_desks=0、_record_radar_timeout_evidence=0、
  Failed to locate radar song or singer elements=0、Failed to accompany user=0、座位面板展开失败=0；
  run68 marker：close_profile_card=2、资料卡已收起=2、资料页在屏但缺少底栏判据=0、dismiss_profile_card=0、
  dismiss_admin_confirm（日志文本 16:50:56 命中“房管确认框已收起”）
=== W/E SIGNATURES (10 sigs / 21 records，全 W，无 E) ===
  5 x [W] react_to_page - Soul room page missing message_content anchor for Ns (anchors=['input_box_entry']); attempting recovery
      (18:45:03, 18:45:33, 19:39:55, 20:09:14, 20:09:49)
  4 x [W] react_to_page - Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page
      (18:45:07, 18:45:35, 19:40:00, 20:09:22)
  3 x [W] _handle_occupied_seat - No occupant for seat N  (18:14:44, 18:15:31, 18:28:07)
  2 x [W] _apply_snapshot - Seat identity conflict: 'Joyer' read on seats [N, N] in one observation; resolving to seat with stronger evidence  (19:04:08, 20:04:11)
  2 x [W] _apply_snapshot - Seat N: clearing ghost duplicate of 'Joyer' (retained on seat N)  (19:04:08, 20:04:11)
  1 x [W] wait_for_element_clickable - Clickable element close_button_N:…iv_close not found within N seconds  (16:50:54)
  1 x [W] get_element_text - Error getting element text: … StaleObjectException  (16:58:33)
  1 x [W] handle - Failed to find greet button  (18:15:32)
  1 x [W] _apply_snapshot - Seat identity conflict: 'Macaron' read on seats [N, N] in one observation; resolving to seat with stronger evidence  (19:04:08)
  1 x [W] _apply_snapshot - Seat N: clearing ghost duplicate of 'Macaron' (retained on seat N)  (19:04:08)
=== LOCKS === ui_lock acq=121 rel=121 end_held=0 over=0 under=0；chat_backfill acq=42 rel=42
=== CHAT LOG === chat.log: 327 行 / 24,521 B / mtime 2026-12-21 20:12:55
=== RUN DIR === 20261221-163159-39f73f05
=== STATUS JSON === ts=2026-12-21T20:12:59+08:00；soul_ui_state=InChatReady；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；
  party_id_current=party_id_target=FM15321640；foreground_app=Soul；timers_running=true
=== ROOM STATE === 27 B / mtime 2026-12-21 10:23:52 / sha256 71a68c27… / {"expected_party_id": null}
=== CONFIG === config.yaml 47439 B / mtime 2026-12-21 11:18:34；config.local.yaml 2258 B / mtime 2026-12-15 23:52:03；config.yaml:721 http_timeout: 90
=== EVENTS (artifacts/20261221-163159-39f73f05，至 20:12:59) === total 17,607，全部 INFO（levels={"INFO":17607}）
  counts: app.start=1；driver.init.start/ok=1/1；state.ready=5,790；state.snapshot=5,862；
  command.received/dispatch/result=19/19/19（15 ok / 4 fail）；queue.drain.start/end=23/23；
  message.dispatch.screen=31（true=31 / false=0）；message.dispatch.suppressed=28；
  automation.post_party_create.signal=5,790 / fired=0
  state.ready: first 16:33:58, last 20:12:59, max gap 313.0s（20:00:02→20:05:15）, >30=23, >90=1, >300=1
  top_gaps: 313.0s (20:00:02→20:05:15), 82.0s (20:08:49→20:10:11), 70.0s (17:17:18→17:18:28),
    69.0s (18:25:35→18:26:44), 68.0s (18:44:40→18:45:48), 61.0s (19:00:01→19:01:02),
    60.0s (18:38:11→18:39:11), 59.0s (17:00:19→17:01:18), 55.0s (16:33:58→16:34:53),
    54.0s (18:00:03→18:00:57), 52.0s (19:39:33→19:40:25), 51.0s (17:26:53→17:27:44)
  state.snapshot: both=5,790 / input_only=62 / other=10；err_samples=[]
  reinit/recovery/timeout events: []；err_samples: []
=== SNAP_END === 2026-12-21 20:12:59
```

### 2.2 官方二次快照（远端 `2026-12-21 20:23:28–29 CST`，`/tmp/run70_snap2b.out`；+630s）

```text
=== TS === 2026-12-21 20:23:28
=== HEAD / GIT STATUS / ORIGIN === 同快照 1（8564368 / main / v0.356.2； M appium.sh、?? 200/260/300；origin/main 同 SHA）
=== PROCESSES === 同快照 1（Appium 2880692/2880695；SharePlay 11695/11722/11725 @ 16:31:56；adb 11755/11790）
=== APPIUM STATUS === HTTP 200 ready v2.13.1
=== ADB === 双设备 device；PROBE emulator rc=0 105ms；PROBE 无线 rc=0 111ms
=== MAIN LOG STAT === 2,313 行 / 211,200 B / mtime 20:23:23 / first 12-21 16:32:12 / last 12-21 20:23:23
=== MAIN LOG LEVELS === {"D":1070,"I":1030,"NONE":156,"C":36,"W":21}；Traceback=0
=== MARKERS === 同快照 1 的 W/E 与 run69/run68 marker 均不变；send_playing_message 50→52、online_users_close 78→80、
  在线用户抽屉已关闭 39→40、expand_rescan_and_collapse=12、close_profile_card=2、资料卡已收起=2、react_to_page=13
=== LOCKS === ui_lock acq=125 rel=124 end_held=1 over=0 under=0；chat_backfill acq=44 rel=43（快照瞬间 chat_backfill 在途，瞬时态）
=== CHAT LOG === chat.log: 341 行 / 25,667 B / mtime 2026-12-21 20:23:18
=== STATUS JSON === ts 2026-12-21T20:23:16+08:00；InChatReady、双锚点、unlocked、queue_size=0、
  party_id_current=party_id_target=FM15321640、foreground_app=Soul、timers_running=true、qqmusic_ui_state=Unknown
=== ROOM STATE / CONFIG === 同快照 1（sha 71a68c27…；config.yaml:721 http_timeout 90）
=== EVENTS === file bytes 4,009,918 / mtime 20:23:16；total 18,043，全 INFO（levels={"INFO":18043}）
  counts: app.start=1；driver.init.start/ok=1/1；state.ready=5,935；state.snapshot=6,007；
  command.received/dispatch/result=19/19/19（15 ok / 4 fail）；queue.drain.start/end=23/23；
  message.dispatch.screen=32（true=32 / false=0）；message.dispatch.suppressed=28；
  automation.post_party_create.signal=5,935 / fired=0
  state.ready: first 16:33:58, last 20:23:16, max gap 313.0s, >30=24, >90=2, >300=1
  top_gaps: 313.0s (20:00:02→20:05:15), 117.0s (20:21:19→20:23:16), 82.0s (20:08:49→20:10:11), …
  state.snapshot: both=5,935 / input_only=62 / other=10
=== SNAP_END === 2026-12-21 20:23:29
```

### 2.3 早检快照 2a（远端 `2026-12-21 20:21:27–28 CST`，`/tmp/run70_snap2.out`；+508s，未满 10min）

- 与快照 1 完全一致：HEAD/遗留物/PIDs/Appium 200/双设备 adb 探活 rc=0（130ms / 522ms）。
- 主日志 2,281 行 / 208,209 B / mtime 20:21:21；D1055 I1018 NONE151 C36 W21；TB0；W/E 签名同快照 1。
- events total 18,039 全 INFO；`state.ready` 5,934（last 20:21:19；max gap 313.0s；>300=1）；`message.dispatch.screen`=31 全 true。
- `status.json` ts 20:21:19 同快照 1；`chat.log` 331 行 / 24,862 B；`ui_lock` acq=123 rel=122 end_held=1（快照瞬间在途）；chat_backfill 42/42。

### 2.4 快照 1→2 增量与工作窗归因

- **快照 1→官方快照 2（+630s）**：PIDs/Appium/adb/HEAD/遗留物/`status.json` 一致；主日志 +52 行（2,261→2,313；D+24、I+22、NONE+5、C+1；W=21/E=0/TB=0 不变）；events +436 全 INFO（17,607→18,043；`state.ready` 5,790→5,935；`message.dispatch.screen` 31→32 均 `sent:true`；command 19 不变；`driver.*`/`recovery.*` 全 0）；`chat.log` +14 行（327→341）。
- **313.0s `state.ready` gap（20:00:02→20:05:15）归因【已证实】**：连续持锁工作窗，非停滞/非暂停——
  1. 20:00:02 Timer `fav_20` 触发 `/fav`（静默）；20:00:03 `command:fav` 锁 → 20:00:04 切 QQ 音乐 → 20:00:14 点击「全部播放」 → 20:01:54 扫描歌单（Found 7 songs）→ 20:02:12 回首页 + `current_playlist_name=O Station` → 20:02:16 `Playback started: mode=favorites, song=Stranger to Me, requester=Timer` 并释放 `command:fav`；
  2. 20:02:20 `_request_full_scan`（视口座位带变化且无数字座位标签锚点）→ 20:02:25 展开座位面板 → 20:03:07–20:04:11 扫描（期间 20:04:11 记录一次 Seat identity conflict 并清 seat 7 幽灵）→ 20:04:13 收起、释放 `seat_expansion`；
  3. 20:04:14–20:05:04 标题/主题更新（`Just in Case`）与 `chat_backfill` → 20:05:04–20:05:15 `event:refresh_online_users` → 20:05:15 释放锁，首个 `state.ready` 20:05:15；随后 20:05:40–20:05:57 标题更新为 `O Station` 并发送公屏回执。
  4. 该窗口内 `state.snapshot` 无 `input_only`/空锚点记录（锚点丢失样本只出现在 react_to_page 空窗），`toggle_paused`=0、`paused by !stop`=0、无 driver/recovery 事件、无 W/E；主循环因持锁/切到 QQ 音乐而不发 `state.ready`（`StatusReporter.update` 仅在 `foreground_app == "Soul" and soul_ui_state == "InChatReady"` 时 emit `state.ready`，`runtime_services.py:590`）。
- **117.0s `state.ready` gap（20:21:19→20:23:16，出现在快照 2a→2 之间）归因【已证实】**：新用户 `舒戴拿Steiner` 进房 → 20:21:19 `seat_auto_invite:舒戴拿Steiner` 加锁 → 20:21:20 展开座位面板 → 20:21:53/20:22:24 滚动与选桌（1 号桌 1/2 号座位空，推荐座位 1）→ 20:22:40 邀请入座 1 号座位 → 20:22:48 收起面板 → 20:22:49 释放锁并发送「已邀请 舒戴拿Steiner 入座 1 号座位」→ 20:23:02–20:23:16 `chat_backfill` 收尾 → 20:23:16 首个 `state.ready`。属正常自动邀请入座工作窗（run69 同类 59s gap）。
- **其他 >30s gap** 同 run69 已知模式：82s（20:08:49→20:10:11，20:08:49 火箭入场致非就绪、20:09:51 恢复）、70s（17:17:18→17:18:28，chat_backfill/在线抽屉）、69s（18:25:35→18:26:44）、68s（18:44:40→18:45:48，火箭入场恢复窗）、61s（19:00:01→19:01:02，19:00 keyword/theme/playlist Timer）、60s（18:38:11→18:39:11）、59s（17:00:19→17:01:18，17:00 radio Timer）、55s（16:33:58→16:34:53，外部 `/seat` 命令）等；均 <300s 或已单独归因，`>300=1` 即上述 313s 工作窗。

---

## 3. 服务恢复

**本轮未做任何人工恢复。** 依据：

- 快照 1/2a/2 的 SharePlay 三件套 PID、Appium PID、adb 子进程 PID 全程一致；`Application stopped`=0、`logger 设置完成`=2；Appium HTTP 200/ready；adb 双设备在线且探活 rc=0；`status.json` 收敛稳定（`InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `timers_running: true`）。
- 未执行 `./appium.sh`、`./run.sh`、kill、adb connect、git pull/merge/checkout/stash/clean、部署或向机器人投递命令。
- 16:31:56 起的 `8564368` 为 run69 部署 worker 启动的新进程；本轮未重启。自 run69 收尾只读复核（16:46:16）至快照 2（20:23:29）约 3h37m 无重启、无停机。
- 停机口径：当前构建段 `Application stopped`=0、`logger 设置完成`=2、`toggle_paused`=0、`paused by !stop`=0、`Timer manager stopped`=0；无暂停、无非计划停机。

---

## 4. 巡检脚本纪律自检（AC-CONTENTION 对照）

| 项 | 本轮实测 |
|---|---|
| 读取的 run 目录（**events，仅 5 个明确列出**） | `artifacts/20261220-114709-6ce7c764`（v0.352.4）、`artifacts/20261220-220429-da1c68d2`（894e6185）、`artifacts/20261221-012522-095e1a05`（e3f8145）、`artifacts/20261221-111917-9aa6eb25`（edc4b62）、`artifacts/20261221-163159-39f73f05`（当前 8564368） |
| 读取的主日志文件（5 个） | `UShareIPlay_2026-12-20_22-03-14.log`、`UShareIPlay_2026-12-21_01-22-02.log`、`UShareIPlay_2026-12-21_11-17-38.log`、`UShareIPlay_2026-12-21_16-31-30.log`、`UShareIPlay.log` |
| 读取的 chat 文件（6 个） | `chat_2026-12-20_11-46-37.log`、`chat_2026-12-20_22-03-04.log`、`chat_2026-12-21_01-14-55.log`、`chat_2026-12-21_11-08-57.log`、`chat_2026-12-21_16-31-24.log`、`chat.log` |
| 分析脚本流式统计字节/行 | events 173,383 行 / 38,568,664 B；主日志 13,384 行 / 1,209,783 B；chat 2,419 行 / 185,958 B；**合计 39,964,405 B（≈38.11 MiB）** |
| 是否全量扫 artifacts | **否**。仅 `ls -1dt artifacts/2026* \| head -8`（目录名）与快照脚本 `os.scandir("artifacts")` 取最新目录名；`ls -la artifacts/20261221-163159-39f73f05/` 仅列当前 run 目录两个文件；**未读取**其他历史 run 目录的任何文件 |
| 是否全量历史日志 grep | **否**。本轮未对 `../logs/UShareIPlay*.log` 或 `chat*.log` 做历史全量 grep（run69 的 562 文件 / 160 MB 扫描未重复）；额外上下文均为对显式文件的小范围 `sed -n`/`grep -n` 摘录：当前 `UShareIPlay.log` 若干行段（约 435–460、700–725、1775–1815、1935–1960、2030–2060、2100–2268、2258–2313 等，合计约 400 行）；旧构建 `UShareIPlay_2026-12-21_16-31-30.log` 15:51–15:58 片段（`grep -n` 约 80 行）；`chat_2026-12-21_16-31-24.log` 15:53–15:56 片段（约 12 行）；`chat.log` 三段（18:43–18:46、19:38–19:41、20:08–20:10，约 15 行）。**这些为范围受限的只读摘录，特此披露** |
| 内存口径 / 耗时 | `run70_an.py`：**elapsed 3.68s**，`maxrss=15,660 KB`（`/usr/bin/time -v`：15,800 KB）；两次快照脚本各 ~1.5s；`run70_detail.py` 单次 events 流式约 1s |
| 执行窗口与远端恢复窗口错开 | 分析执行 `20:16:47–20:16:51 CST`（脚本 now=20:16:47）；处于 20:00 Timer 之后、21:00 之前，非整点；当前构建 C 无 `driver.reinit.*`/`recovery.*` 事件；分析窗口内（20:16:43–20:16:51）主日志仅 `send_playing_message`（20:16:43）与正常 `state.snapshot`/`state.ready`，**无 W/E 新增、无 state.ready 停滞**；快照 2 复核 `state.ready` 持续推进（20:16:51→20:21:19 无异常 gap）。 |
| 异常/争用观测 | 无迹象表明巡检造成远端扰动；但 AC-CONTENTION 的因果（无主机监控数据）**未证实 / 未排除**，维持 DEFER |

---

## 5. 本轮执行过的远端命令与 `/tmp` 文件

所有远端动作均经 `herdr --machine ushare-play-103 pane list/read/run/wait-output`，仅向 `w1:pA` 注入：

```text
herdr --machine ushare-play-103 pane list
herdr … pane run w1:pA "ls -la /tmp/run69_snap.py /tmp/run69_an.py /tmp/run69_an.out; date; …"（survey）
herdr … pane run w1:pA "base64 -w0 /tmp/run69_snap.py > /tmp/run70_snap_b64.txt; wc -c …"（模板读回）
herdr … pane run w1:pA "clear; cat /tmp/run69_snap.py; …"（读回模板源码，本地打补丁 run70 marker）
herdr … pane run w1:pA "printf '%s' '<chunk>' >> /tmp/run70_snap.b64; …"（分块上传）→ base64 -d → md5sum/py_compile → /tmp/run70_snap.py
herdr … pane run w1:pA "python3 /tmp/run70_snap.py > /tmp/run70_snap1.out 2>&1"（首轮官方快照 20:12:59）
herdr … pane run w1:pA "clear; wc -l /tmp/run69_an.py; cat /tmp/run69_an.py; …"（读回模板源码，本地打补丁为 run70_an.py）
herdr … pane run w1:pA "printf '%s' '<chunk>' >> /tmp/run70_an.b64; …"（分块上传）→ base64 -d → md5sum/py_compile → /tmp/run70_an.py
herdr … pane run w1:pA "/usr/bin/time -v python3 /tmp/run70_an.py > /tmp/run70_an.out 2> /tmp/run70_an_time.out"（20:16:47 执行）
herdr … pane run w1:pA "printf '%s' '<b64>' | base64 -d > /tmp/run70_detail.py && python3 /tmp/run70_detail.py > /tmp/run70_detail.out"（当前 run 命令/锚点明细）
herdr … pane run w1:pA "grep -n '\[W\]\|\[E\]' ../logs/UShareIPlay.log" 等多段 sed/grep 只读摘录
herdr … pane run w1:pA "ls -la ../logs/UShareIPlay*.log ../logs/chat*.log; ls -1dt artifacts/2026* | head -8"
herdr … pane run w1:pA "ls -la artifacts/20261221-163159-39f73f05/"
herdr … pane run w1:pA "python3 /tmp/run70_snap.py > /tmp/run70_snap2.out 2>&1"（早检快照 2a 20:21:27）
herdr … pane run w1:pA "sleep 75; python3 /tmp/run70_snap.py > /tmp/run70_snap2b.out 2>&1; …"（官方快照 2 20:23:28–29）
```

- 远端 `/tmp` 本轮新增（均为 `run70_` 前缀，未覆盖/删除既有 `/tmp/run69_*`、编排者预检 `/tmp/run70_snap.sh` 及所有历史 `run5x_*`/`run6x_*`/`run64_*`–`run68_*`）：`run70_snap.py`（md5 `3aa3d32cad4efa1b751429c7f4fe608d`）、`run70_an.py`（md5 `031b59666d3bc1246a81f9507b95bbe6`）、`run70_detail.py`（md5 `3ff4844c2a71f525823f35e27da61763`）、`run70_snap1.out`、`run70_snap2.out`、`run70_snap2b.out`、`run70_an.out`、`run70_an_time.out`、`run70_detail.out`、`run70_snap_b64.txt`、`run70_snap.b64`、`run70_an.b64`。
- 本地只读：`date`、`git status/rev-parse/log`、`gh auth status`、4 条 `gh issue/pr list` 查询（只读、未切账号）、读 run69 六份报告与相关源码（`event_manager.py`、`ledger.py`、`use_cases.py`、`runtime_services.py`、`seat_panel_driver.py`、`qq_music_ui_driver.py` 等）与历史 patrol 报告（`grep` 只读）。

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**，未执行 `./appium.sh` / `./run.sh` / `adb connect` / git 写操作。
- **未改远端源码/配置/遗留物**，未清理 ` M appium.sh`、`?? 200/260/300` 等。
- **未向机器人投递任何命令**（无 `/` 或 `:` 消息），未代发 `/timer`、`/admin`、`/seat` 等。
- **未做脚本化真机 E2E**。
- **未改产品代码/测试/配置；未 `git add`/`commit`/`push`；未建分支/worktree**；仅新增本报告与 `run70-patrol-report.md`；`.commandcode/` 未触碰。
- **未读取非列出的 run 目录文件**；未运行全量 artifacts 扫描；未做历史全量日志 grep（仅披露的显式范围摘录）。

---

## 7. 健康结论与标注

| 项 | 分档 | 说明 / 证据 |
|---|---|---|
| 快照 1/2a/2 PID、Appium 200/ready、adb 双设备探活 rc=0、HEAD/tag、遗留物一致 | 【已证实】 | `/tmp/run70_snap{1,2,2b}.out` |
| 无人工恢复、无进程重启、`Application stopped`=0、`logger 设置完成`=2 | 【已证实】 | 各次快照与主日志 markers；自 16:31:56 起至 20:23:29 约 3h51m 未重启 |
| 服务进程/Appium/adb/status 层面健康 | 【已证实】 | 各快照 |
| 当前构建主日志快照 1→2：W=21 / E=0 / TB=0 未增长 | 【已证实】 | 主日志行级统计（`run70_an.out`、`run70_snap2b.out`） |
| events 快照 1/2 全 INFO（17,607 → 18,043）；无 `driver.request_timeout`/reinit/recovery | 【已证实】 | 各快照、`run70_an.out` |
| 21 条 W 全部事件驱动：react_to_page 非就绪恢复 9（3 次火箭入场触发）、No occupant 3、Seat identity conflict/ghost 6（19:04、20:04 重扫）、close_button_1 1（/admin）、StaleObjectException 1（/pack）、greet 1；无周期性/轮询 W/E | 【已证实】 | patrol §2.3/§3；旧构建同型 react_to_page 15:54–15:57 已有 |
| `state.ready` 313s gap（20:00:02→20:05:15）为 `/fav`+全量重扫+标题更新持锁工作窗；117s gap（20:21:19→20:23:16）为进房自动邀请入座工作窗；无暂停/无驱动异常 | 【已证实】 | 主日志 2100–2229、2258–2313；events 无 pause/recovery |
| Timer 5 次触发全部成功（17:00 radio daily、18:00/19:00 keyword+playlist、19:00 theme、20:00 fav；Playback started=4 / failed=0） | 【已证实】 | 主日志 835/862/875、1315–1356、1825–1896、2107–2131；events `command.result` |
| 当前构建 19 条命令：15 ok / 4 业务拒绝、功能失败 0；`message.dispatch.screen` 31→32 全 true、0 false | 【已证实】 | `run70_detail.out`；events |
| run69 P1/P2 修复真机路径：新 marker 0、旧签名 0、当前 run 无 `radar_timeout_page_source.xml`；`accompany_user` 扫描 3 次未遇重绘（业务拒绝 3 次）；17:00 `radio_17` 为 `/radio daily`（每日30首电台）非 radar | 【已证实】 | `run70_snap1.out` markers；`run70_detail.out`；主日志 835–875 |
| run68 P1 资料卡收尾级联：`close_profile_card:676 资料卡已收起`=2（16:50:57、18:28:20）、`资料页在屏但缺少底栏判据`=0；16:50 `dismiss_admin_confirm:714 房管确认框已收起` | 【已证实】 | 主日志 446–460、1637 附近；markers |
| AC-LIVE 当前构建无样本（`Cannot seat`=0、retry marker=0、sent:false=0、无 57 字符） | 【未验证（无触发样本）】 | events `message.dispatch.screen` 32 全 true；旧构建 894e6185 12-20 22:53/22:54 的 2 条 sent:false（message_len=57）为历史样本 |
| 巡检脚本纪律 / 争用（AC-CONTENTION） | 【已证实按纪律执行；因果未证实】 | §4：5 run 目录 + 5 主日志 + 6 chat，流式 38.11 MiB，3.68s，maxrss 15,660 KB；无历史全量 grep；小范围上下文摘录已披露 |
| 远端遗留物与 `room_state.json` | 【已证实】 | 各次快照一致（sha `71a68c27…`） |
| 座位账本 20:21:57 视口同步布局打印出现 `7号: 群主(Joyer)` 与 `9号: 群主(Joyer)` 并存（无用户可见失败、未伴随 conflict W） | 【观察，未升级】 | 主日志 2283–2287；见 patrol §6 观察项 2 |

> 健康报告结束：run70 三次快照（官方 20:12:59 与 20:23:28–29 CST，间隔 630s ≥10min；早检 20:21:27）显示当前构建 **8564368 / v0.356.2** 服务进程、Appium、adb、状态与遗留物全程健康，无人工恢复，无停机/重启，当前构建主日志 W=21 / E=0 / Traceback=0，events 全 INFO，无 `driver.*`/`recovery.*` 异常；21 条 W 全部事件驱动（其中 9 条为火箭入场触发的 react_to_page 非就绪恢复，全部自愈），313s/117s `state.ready` gap 均为正常持锁工作窗；命令 19 条中 15 ok / 4 业务拒绝、功能失败 0；Timer 5 次触发全部成功；run69 P1/P2 修复真机路径与 AC-LIVE 均未触发（维持 DEFER）；run68 P1 资料卡收尾级联在新构建继续生效。本轮巡检判定 **B（无修复链）**，详见 patrol §7。
