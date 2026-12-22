# run71 巡检第一步：远端健康检查（当前构建 99e3e1f / PR #616；看门狗子进程运行中、稳态零输出；两次官方快照间隔 654s）

- 主控 task：`task_b5a3a8ec57fb`；dispatch：`ctx_8a263869c319`；terminal：`term_2bab237b-b964-4f1d-a779-bf10e30c4d78`；run id：`run_93d834dcff67`；轮次：run71（2026-12-22 09:1x–09:2x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-22 09:10:46–50 CST`**（`/tmp/run71_snap1.out`，TS `09:10:46`、SNAP_END `09:10:50`）。
- 早检快照（未满 10 分钟，仅作中间复核，不计官方二次）：远端 `2026-12-22 09:19:00–04 CST`（`/tmp/run71_snap2.out`，TS `09:19:00`；距快照 1 494s）。
- 官方二次快照：**远端 `2026-12-22 09:21:40–43 CST`**（`/tmp/run71_snap3.out`，TS `09:21:40`、SNAP_END `09:21:43`；距快照 1 **654s ≥600s ≥10min**）。
- 当前构建：**`99e3e1f3d9248917cdfbff43659af874b3af82ad`**（分支 `main`；`git tag --points-at HEAD` 无输出；PR #616 squash 合并，`closingIssuesReferences` = 611/612/613/614，未关闭 #610 / #615）。远端 `origin/main` 同 SHA；本地 HEAD 同 SHA。
- 进程连续性：SharePlay 三件套 PID `133784/133811/133814` 起于 **2026-12-22 00:12:28/29 CST**（至快照 1 约 8h58m18s = 32,298s；至快照 3 约 9h09m12s = 32,952s）；Appium 主脚本 PID `134280` 起于 **00:13:50**；看门狗子进程 `134341` 与 node Appium `134342` 起于 **00:14:05**。**本轮无任何人工恢复动作。**
- 关联报告：[run71-patrol-report.md](./run71-patrol-report.md)（判定 **A（进入修复链）**，触发条件为 open issue #610 / #615；当前构建本身健康，详见 patrol §9）。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端只用 `herdr --machine ushare-play-103 pane list/read/run/wait-output`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。仅使用 `pane list`、`pane read`、`pane run`、`pane wait-output`；未使用 ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、直接登录。 |
| 2 | 面板按 `pane list` 实时核对；仅向确认过的仓库 shell 注入；绝不向服务面板（`./appium.sh`、`bash ./run.sh`、`tail -f`、`sqlite_web`）注入 | **遵守**。09:10 与 09:19 `pane list` 确认：`w1:p1` `./appium.sh`（Appium 面板）、`w1:pB` `./run.sh`（SharePlay 服务面板）、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w1:p5` `watch adb devices`（logs shell）、`w1:pC` logs shell、`w1:pA`/`w1:p9` 仓库 shell、`w2:p1` ChainerTrader（未动）。**只向 `w1:pA` 注入只读命令/脚本**；`w1:p1` 仅作只读 `pane read`（确认看门狗无输出）；`w1:pB`/`w1:p3`/`w1:p6`/`w1:p9`/`w1:p5`/`w1:pC` 未注入、未读。 |
| 3 | 长脚本 base64 上传 `/tmp/run71_*` 再执行；不覆盖/删除历史 `/tmp/run5x_*`、`run6x_*`、`run64_*`–`run70_*` | **遵守**。本轮新增 `/tmp/run71_snap.py`、`/tmp/run71_snap2.py`、`/tmp/run71_take_snap.sh`、`/tmp/run71_take_snap2.sh`、`/tmp/run71_snap1.out`、`/tmp/run71_snap2.out`、`/tmp/run71_snap3.out`、`/tmp/run71_appium_status.json`、`/tmp/run71_meta.py/.out`、`/tmp/run71_dirs.py/.out`、`/tmp/run71_an.py/.out`、`/tmp/run71_detail.py/.out`、`/tmp/run71_incident.py/.out`、`/tmp/run71_evdetail.py/.out`、`/tmp/run71_chat.py`、`/tmp/run71_logkeys.py`；未触碰/覆盖/删除 `run70_*` 及任何历史文件。 |
| 4 | 健康时不制造动作：不重启、不 kill、不 `adb connect`/`disconnect`、不 `git pull`/merge/checkout/stash/clean、不部署、不向机器人投递命令 | **遵守**。未执行 `./appium.sh`、`./run.sh`、kill、adb connect/disconnect、git 写操作、部署；未向机器人投递 `/` 或 `:` 命令；未做 #615 破坏性验收；仅做只读进程/文件/日志/events 查询。 |
| 5 | 远端遗留物 `?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样；不改远端源码/配置/脚本 | **遵守**。快照 1/2/3 `git status --short` 恒为 `?? 200`、`?? 260`、`?? 300`（**` M appium.sh` 已消失，见 §0.1/§2.5**）；`config.local.yaml` 2,312 B / mtime 2026-12-21 23:57:30；`config.yaml` 48,277 B / mtime 2026-12-22 00:12:27；`data/room_state.json` 27 B / mtime 2026-12-21 10:23:52 / sha256 `71a68c27…` 未变；`http_timeout: 90`。未修改远端任何文件。 |
| 6 | 不改产品代码/测试/配置；不 `git add`/`commit`/`push`；不建分支/worktree；只新增两份 `docs/patrol/run71-*.md` | **遵守**。本地仅写两份 run71 报告；未 add/commit/push；未建分支/worktree；未触碰 `.commandcode/`。 |
| 7 | 巡检脚本纪律：只读当前构建 run 目录 + 报告列出的少数历史 run 目录；禁止 `glob artifacts/2026*` 全量扫描；逐行流式 | **遵守**。events 仅流式读取 11 个明确列出的 run 目录（见 §4）；主日志 6 文件、chat 6 文件逐个流式读取；`artifacts` 仅做目录名列表（`ls -1dt artifacts/2026* \| head -25`）与 `os.scandir("artifacts")` 取最新目录名；**未读取全量历史 artifacts 内容**、未做历史全量日志 grep。 |
| 8 | 不启动子 agent / helper workers | **遵守**。全部工作由本节点直接完成。 |

---

## 0.1 结论速览

| 项 | 快照 1（09:10:46–50 CST） | 早检快照 2a（09:19:00–04，+494s） | 官方快照 3（09:21:40–43，+654s） | 判定 |
|---|---|---|---|---|
| HEAD / 分支 / tag | `99e3e1f` / main / 无 tag | 同 | 同 | 【已证实】未变；`origin/main` 同 SHA；PR #616 已 squash 合并，CI 未打 tag（仅记录，不造 tag） |
| `git status --short` | `?? 200`、`?? 260`、`?? 300` | 同 | 同 | 【已证实】**` M appium.sh` 脏改动已消失**；遗留物原样 |
| SharePlay 三件套 PID | `133784`（bash ./run.sh）/ `133811`（uv run）/ `133814`（.venv/bin），起于 Dec 22 00:12:28/29 | 同 | 同 | 【已证实】未重启 |
| Appium 进程 / 看门狗 | 主脚本 `134280`（00:13:50，ppid `4183306`）；**子进程 `134341`（00:14:05，ppid `134280`）持续 `sleep 30`（快照 1 时为 `326217` @09:10:40）**；node Appium `134342`（00:14:05，ppid `134280`） | `134341` 子进程 `331091`（09:18:42 `sleep 30`） | `134341` 子进程 `332261`（09:21:13 `sleep 30`） | 【已证实】**看门狗主循环在跑，父子关系确认见 §2.2** |
| Appium PID / `/status` | HTTP 200 `ready:true` v2.13.1 | HTTP 200 `ready:true` v2.13.1 | HTTP 200 `ready:true` v2.13.1 | 【已证实】健康、未重启 |
| adb 设备 / 探活 | `emulator-5554`（transport_id:1）+ `goldens-galaxy-note9…:5555`（transport_id:58）；探活 rc=0（92ms / 70ms） | 双设备；rc=0（119ms / 70ms） | 双设备；rc=0（32ms / 66ms） | 【已证实】恰好一条手机 transport 且等于 `config.local.yaml:43` 配置值；`emulator-5554` 未受影响 |
| 主日志 | 1,855 行 / 173,297 B / mtime 09:10:25；D690 I1048 NONE96 C20 **W1**（E 无）；TB=0 | 1,909 行 / 177,893 B / mtime 09:17:19；D703 I1082 NONE102 C21 W1；TB=0 | 1,910 行 / 178,009 B / mtime 09:20:14；D703 I1083 NONE102 C21 **W1**；TB=0 | 【已证实】快照 1→3 仅增 D/I/NONE/C；W=1 / E=0 / TB=0 未增 |
| `status.json` | 09:11:16 手动只读：`InChatReady`、双锚点、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`×2、`timers_running: true` | 快照脚本旧版未取到状态文件（不计） | ts 09:21:40：同左 + `foreground_app: Soul`、`qqmusic_ui_state: Unknown` | 【已证实】收敛稳定 |
| events | total 53,628，全 INFO | — | total 54,706，全 INFO（文件 12,163,371 B / mtime 09:21:40） | 【已证实】无 WARNING/ERROR |
| `driver.request_timeout` / reinit / recovery | 0 / 0/0/0 / 0/0/0 | — | 0 / 0/0/0 / 0/0/0 | 【已证实】当前构建无恢复/超时样本；旧构建样本见 patrol §2.2 |
| `state.ready` | n=17,821；last 09:10:49；max gap 118.0s（01:01:25→01:03:23）；>30=21、>90=1、>300=0 | — | n=18,178；last 09:21:42；max gap 118.0s；>30=22、>90=1、>300=0 | 【已证实】无暂停/驱动异常；118s 归因为 01:00 Timer 链 + 收尾工作窗（patrol §3.3） |
| `state.snapshot` 锚点 | 分析窗至 09:10:46：both 17,819 / input_only 3 / other 3 | — | both 18,178 / input_only 3 / other 3 | 【已证实】非 both 仅 6 次瞬时态（00:30:12/14 input_only、01:59:26/06:51:25/06:51:29 []、08:29:22 input_only），无伴随 W，无失败 |
| `chat.log` | 219 行 / 16,671 B / mtime 09:10:25 | 同 | 同（09:21 无新聊天行） | 【已证实】无新增 |
| `ui_lock` / `chat_backfill` | 分析窗至 09:10:46：acq=71 rel=71；chat_backfill 15/15 | — | acq=74 rel=74；chat_backfill 15/15；各 reason 逐项配平 | 【已证实】无未释放锁、无锁不平衡 |
| 看门狗稳态输出 | 主日志 `adb-watchdog`=0、`repair start/ok/failed`=0、`probe failed`=0；Appium 面板 visible 无 `adb-watchdog` 行 | 同 | 同（`pane read w1:p1 --source recent-unwrapped --lines 40` 中 0 命中） | 【已证实】稳态零输出；未触发修复 |
| `data/room_state.json` / config | 27 B / `71a68c27…` / 10:23:52；`http_timeout: 90` | 同 | 同 | 【已证实】未变 |
| 人工恢复 | **未做任何人工恢复** | — | — | 【已证实】无停机、无重启 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，09:10 首查 / 09:19 复核）

| 面板 | 标题 / 角色 | cwd | 本轮动作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 面板） | 仓库根 | 仅 `pane read` 只读确认无 `adb-watchdog` 输出；未注入 |
| `w1:pB` | `./run.sh`（SharePlay 服务面板，focused） | 仓库根 | 仅清单核对，未注入/未读 |
| `w1:pA` | 仓库 shell（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`） | 仓库根 | **唯一注入面板**（只读脚本/命令） |
| `w1:p9` | 仓库 shell | 仓库根 | 未注入 |
| `w1:p5` | `watch adb devices`（logs shell） | logs | 未注入 |
| `w1:pC` | logs shell | logs | 未注入 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 未注入/未读 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db …` | 仓库根 | 未注入 |
| `w2:p1` | ChainerTrader（无关） | `…/ChainerTrader` | 未动 |

（对比编排者 09:04 快照：面板 id 仍一致；`w1:pB` 标题由 `bash ./run.sh` 显示为 `./run.sh`，cwd 仍为仓库根，未注入。）

---

## 2. 健康快照

### 2.1 首轮官方快照（远端 `2026-12-22 09:10:46–50 CST`，`/tmp/run71_snap1.out`）

```text
=== TS === 2026-12-22 09:10:46
=== HEAD === 99e3e1f3d9248917cdfbff43659af874b3af82ad / main / 99e3e1f feat(appium): configure ADB endpoint and add transport recovery watchdog (#616) / tag: (无输出)
=== GIT STATUS === ?? 200 / ?? 260 / ?? 300
=== ORIGIN_MAIN === 99e3e1f3d9248917cdfbff43659af874b3af82ad
=== PROCESSES / TREE ===
  133784 4183315 Tue Dec 22 00:12:28 2026 bash ./run.sh
  133811  133784 Tue Dec 22 00:12:29 2026 uv run ushareiplay
  133814  133811 Tue Dec 22 00:12:29 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
  134280 4183306 Tue Dec 22 00:13:50 2026 /bin/bash ./appium.sh
  134341  134280 Tue Dec 22 00:14:05 2026 /bin/bash ./appium.sh     （看门狗子 shell；子进程 326217 sleep 30 @09:10:40）
  134342  134280 Tue Dec 22 00:14:05 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
  136198  134342 Tue Dec 22 00:20:12 2026 adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 logcat -v threadtime
  136235  134342 Tue Dec 22 00:20:14 2026 adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument … io.appium.uiautomator2.server.test/…
=== APPIUM STATUS === HTTP_CODE=200 {"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES === emulator-5554 device … transport_id:1；goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:58
=== ADB PROBES === PROBE emulator-5554: rc=0 elapsed_ms=92；PROBE 无线: rc=0 elapsed_ms=70
=== MAIN LOG STAT === lines=1855 bytes=173297 mtime=2026-12-22 09:10:25 first=12-22 00:20:23 last=12-22 09:10:25
=== MAIN LOG LEVELS === {"D": 690, "I": 1048, "NONE": 96, "C": 20, "W": 1} Traceback=0
=== W/E SIGNATURES === 1 x [W] _handle_occupied_seat:1288 - No occupant for seat 10  (12-22 08:29:19)
=== MARKERS === logger 设置完成=2（准确 grep）、Loaded 33 timers=2、Timer manager started=1、Triggering timer=11、Playback started=9、
  Application stopped=0、_on_driver_reinit=0、初始化 Appium Remote Driver 失败=0、Traceback=0、NoneType=0、
  driver.request_timeout=0、driver.reinit=0、recovery.=0、bounded_connection=0、
  adb-watchdog=0、repair start=0、repair ok=0、repair failed=0、probe failed=0、watchdog=0、adb_repair=0、
  radar_timeout_page_source.xml=0、radio_radar_timeout=0、Radar page did not become ready=0、
  expand_and_find_desk_snapshots=0、退避后就地重找再读=0、座位桌位节点持续被界面重绘=0、
  Cannot seat=0、cannot find input box entry after one retry=0、Error accompanying user=0、Failed to accompany user=0、snapshot_desks=0
=== CONFIG / ROOM === config.local.yaml device:41-43 (#name 10.147.18.245:5555 注释；name "goldens-galaxy-note9.tail70818.ts.net:5555")；
  config.yaml reconnect:739-745 enabled=true interval=30 probe=15 connect=15 verify=30 failure_threshold=2；room_state sha 71a68c27…；http_timeout: 90
=== APPIUM.SH SHA256(16) === 7def062c5811fcd8（与本地 HEAD appium.sh 一致）
=== STATUS JSON（09:11:16 手动只读 artifacts/20261222-002012-de498bfc/status.json） ===
  ts=2026-12-22T09:11:16+08:00；foreground_app=Soul；soul_ui_state=InChatReady；qqmusic_ui_state=Unknown；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；party_id_current=party_id_target=FM15321640；
  timers_running=true；playback_info_summary=null
=== EVENTS（artifacts/20261222-002012-de498bfc） === file 11,923,651 B / mtime 09:10:47；total 53,628 全 INFO；
  state.snapshot=17,827、state.ready=17,821、automation.post_party_create.signal=17,821、message.dispatch.suppressed=40、
  message.dispatch.screen=22（true=22/false=0）、command.received/dispatch/result=20/20/20（ok=17/fail=3，全业务拒绝：
  seat 无相邻空位 ×2、admin 已是管理员 ×1）、queue.drain 17/17、app.start=1、driver.init.start/ok=1/1
  state.ready：first 00:21:38 last 09:10:49 max gap 118.0s；>30=21 >90=1 >300=0
  state.snapshot：both=17,821 input_only=3 other=3；driver/recovery/timeout events 仅 driver.init.start/ok；page_source=0；non-INFO=[]
=== LOCKS（分析窗至 09:10:46） === acq=71 rel=71；各 reason 配平（chat_backfill 15/15）
=== CHAT LOG === chat.log 219 行 / 16,671 B / mtime 2026-12-22 09:10:25
=== SNAP_END === 2026-12-22 09:10:50
```

### 2.2 看门狗进程、父子和稳态输出（本轮重点，四个新问题逐条回答）

1. **看门狗是否在跑？【已证实】是。**
   - `ps -eo pid,ppid,lstart,cmd` 进程树（快照 1 / 早检 / 快照 3 一致）：
     - `134280`（ppid `4183306`，起于 `00:13:50`）= `/bin/bash ./appium.sh` **主脚本**；
     - `134341`（ppid `134280`，起于 `00:14:05`）= `/bin/bash ./appium.sh` **看门狗后台子 shell**（`appium.sh:242-251` 以 `&` 启动 `watchdog_loop`）；
     - `134341` 每 30s 创建一个子进程 `sleep 30`：快照 1 为 `326217` @09:10:40；早检为 `331091` @09:18:42；快照 3 为 `332261` @09:21:13 → 循环持续存活约 9h07m35s，`interval_seconds: 30`（`config.yaml:741`）与配置一致；
     - `134342`（ppid `134280`，起于 `00:14:05`）= `node /usr/local/bin/appium ...` 是主脚本前台的前台 Appium 进程；`136198`/`136235`（ppid `134342`）是 Appium uiautomator2 会话的 adb logcat/am instrument 子进程，**不是看门狗**（136235 就是编排者 09:05 快照里看到的 PID）。
   - `git status --short` 不再有 ` M appium.sh`；远端 `appium.sh` sha256 前 16 位 `7def062c5811fcd8` 与本地 HEAD 文件完全一致 → 远端运行的是 PR #616 合并后的脚本，而非旧的脏改动。
2. **看门狗稳态是否零输出？【已证实】稳态零输出。**
   - 主日志全量 marker：`adb-watchdog`=0、`repair start`=0、`repair ok`=0、`repair failed`=0、`probe failed`=0、`watchdog`=0、`adb_repair`=0（快照 1/3 均为 0）；`UShareIPlay.log` 无任何看门狗修复行为记录。
   - Appium 面板 `w1:p1`：`pane read --source visible`（约 30–60 行窗口）只含 Appium HTTP/AndroidUiautomator2 请求日志，无 `[adb-watchdog]`；`--source recent-unwrapped --lines 40` grep `adb-watchdog` 命中 **0**。未触发过修复，稳态无 stdout 噪音。
   - 对照 `appium.sh`：`watchdog_loop` 仅在 `device` 状态异常（进入 `adb_repair`）或探活连续失败达 `failure_threshold` 时 `echo`（`appium.sh:162-176, 196-208`）；健康时只 `sleep 30` + `adb_state` + `adb_alive`，无输出；首次 `adb connect` 输出被重定向到 `/dev/null`（`appium.sh:229`）。本轮观测与规格 `specs/transport-recovery/spec.md`「Healthy transport produces no action / Steady state is silent」一致。
   - 注：未对面板完整历史 scrollback（12,615 行）做全量读取；结论基于可见尾部 + 主日志修复 marker 全 0 + 无 transport 变化，标 **已证实（观测范围）**。
3. **看门狗有没有误伤？【已证实】没有。**
   - 三次快照 `adb devices -l` 恰好两台：`emulator-5554`（WayDroid x86_64，`transport_id:1`）+ `goldens-galaxy-note9.tail70818.ts.net:5555`（SM_N960F，`transport_id:58`）；手机 transport 恰好一条且等于 `config.local.yaml:43` 的 `device.name`；两台设备探活 `rc=0`（快照 1：92ms/70ms；快照 3：32ms/66ms）；`emulator-5554` 全程在场。
   - 代码核对（本地 HEAD 与远端 sha 一致）：`adb_disconnect` 遇空 serial 拒绝（`appium.sh:144-151`）；`adb_repair` 永远调用 `adb_disconnect "$serial"` → `adb_connect_once "$serial"` → 轮询 `adb_state "$serial"`（`appium.sh:153-177`）；全脚本无裸 `adb disconnect` / `adb kill-server` / `adb reconnect`。
4. **主日志/events 是否有看门狗修复记录？【已证实】无。**
   - 主日志 `adb-watchdog/repair/probe failed` 全 0；当前 events（00:20:12 起）仅 `app.start`/`driver.init.start/ok` 与常规业务事件，无 `driver.request_timeout`/`reinit`/`recovery`；当前 run 目录只有 `events.jsonl`（12.19 MB）+ `status.json`（466 B），无看门狗或 radar 产物。

### 2.3 早检快照 2a（远端 `2026-12-22 09:19:00–04 CST`，`/tmp/run71_snap2.out`；+494s，未满 10min）

- 与快照 1 一致：HEAD `99e3e1f` / 无 tag / `?? 200/260/300`；SharePlay PIDs `133784/133811/133814` 与 Appium `134280/134341/134342` 未变；看门狗 `sleep 30` 子进程 `331091` @09:18:42；`/status` HTTP 200 `ready:true` v2.13.1；adb 双设备，探活 rc=0（119ms / 70ms）。
- 主日志 1,909 行 / 177,893 B / mtime 09:17:19；D703 I1082 NONE102 C21 W1；TB=0；唯一 W 仍 08:29:19 `No occupant for seat 10`。
- 该次使用旧版快照脚本，`status.json` 路径未取到（脚本自身小缺陷，已修正到 `run71_snap2.py`，官方快照 3 正常取到）；events 文件持续增长（见快照 3）。

### 2.4 官方二次快照（远端 `2026-12-22 09:21:40–43 CST`，`/tmp/run71_snap3.out`；+654s）

```text
=== TS / SNAP_END === 2026-12-22 09:21:40 / 09:21:43
=== HEAD / STATUS / ORIGIN === 同快照 1（99e3e1f / main / 无 tag；?? 200/260/300；origin/main 同 SHA）
=== PROCESSES / TREE === 同快照 1（SharePlay 133784/133811/133814 @00:12:28/29；Appium 134280 @00:13:50、看门狗 134341 @00:14:05 + sleep 30 子进程 332261 @09:21:13、node 134342 @00:14:05、adb 136198/136235）
=== APPIUM STATUS === HTTP 200 ready:true v2.13.1
=== ADB === emulator-5554 (transport_id:1) + goldens-galaxy-note9.tail70818.ts.net:5555 (transport_id:58)；PROBE rc=0 32ms / 66ms
=== MAIN LOG STAT === lines=1910 bytes=178009 mtime=2026-12-22 09:20:14 first=12-22 00:20:23 last=12-22 09:20:14
=== MAIN LOG LEVELS === {"D":703,"I":1083,"NONE":102,"C":21,"W":1}；Traceback=0
=== W/E SIGNATURES === 1 x [W] _handle_occupied_seat:1288 - No occupant for seat 10 (12-22 08:29:19)
=== MARKERS === logger 设置完成=2、Loaded 33 timers=2、Timer manager started=1、Triggering timer=11、Playback started=9、
  Application stopped=0、close_profile_card=1、资料卡已收起=1、dismiss_admin_confirm=1、No occupant for seat=1、
  room_name_in_dialog=12、expand_rescan_and_collapse=6、react_to_page=2（无 W）、send_playing_message=216、
  online_users_close=40、在线用户抽屉已关闭=20、press_back=37、keywords=4、greet=4、accompany_user=18、
  ui_lock=150（grep 行计数）、chat_backfill=30（grep 行计数）、invite_user_to_seat=10；
  adb-watchdog/repair/probe failed/watchdog/adb_repair=0；driver.request_timeout/driver.reinit/recovery.=0；
  Traceback/NoneType/HTTPConnectionPool/Read timed out/bounded_connection=0；Application stopped=0
=== CONFIG / ROOM === 同快照 1；appium.sh sha256 16 位 7def062c5811fcd8；config.local.yaml:41-43 同；http_timeout: 90
=== STATUS JSON（artifacts/20261222-002012-de498bfc/status.json） ===
  ts=2026-12-22T09:21:40+08:00；foreground_app=Soul；soul_ui_state=InChatReady；qqmusic_ui_state=Unknown；
  anchors=["message_content","input_box_entry"]；ui_lock=unlocked；queue_size=0；party_id_current=party_id_target=FM15321640；
  timers_running=true；playback_info_summary=null
=== EVENTS === file 12,163,371 B / mtime 09:21:40；total 54,706 全 INFO；levels={"INFO":54706}
  state.snapshot=18,184；state.ready=18,178；automation.post_party_create.signal=18,178；
  message.dispatch.suppressed=42；message.dispatch.screen=22（true=22/false=0）；command.received/dispatch/result=21/21/21（ok=17/fail=4；新增 1 条 seat 业务拒绝，timer 业务见 patrol §4）
  queue.drain 18/18；app.start=1；driver.init.start/ok=1/1；state.ready last=09:21:42；max gap 118.0s；>30=22、>90=1、>300=0
  state.snapshot：both=18,178 / input_only=3 / other=3；driver/recovery/timeout events 仅 driver.init.start/ok；page_source=0；non-INFO=[]
=== LOCKS === acq=74 rel=74；各 reason 配平（chat_backfill 15/15；seat_expansion 6/6；command:seat 3/3 等）
=== CHAT LOG === chat.log 219 行 / 16,671 B / mtime 2026-12-22 09:10:25
```

- 快照 1→3 增量（+55 行主日志 / +1,078 events 全 INFO）：
  - 主日志 +55 行（1,855→1,910）：D+13、I+35、NONE+6、C+1；W=1 / E=0 / TB=0 不变；无新增 W/E。
  - events +1,078 全 INFO（53,628→54,706）：`state.ready` 17,821→18,178（+357）；`state.snapshot` both 17,821→18,178；`message.dispatch.screen` 22→22（全 true）、`suppressed` 40→42；命令 20→21，新增 1 条 seat 业务拒绝（`09:16:56` 静默 `/seat` → `User Macaron has no empty adjacent seat`，09:17:17 释放锁）；`driver.*`/`recovery.*`/`timeout` 仍无；`artifact.page_source` 仍 0。
  - 锁：快照 1 分析窗 acq/rel 71/71；快照 3 74/74（+`command:seat` 1 次与 `seat_expansion` 1 次、`event:refresh_online_users` 1 次，全部释放）。
  - `chat.log` 无新增行（08:54 后至 09:21 无聊天消息）；`status.json` 始终收敛（`InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `FM15321640`×2 + `timers_running: true`）。
- 新 `No occupant for seat 10` W（08:29:19）归因【已证实】：`seat_check:10`（08:29:07–20）检查用户 `𝐎𝐫𝐞𝐨.！🍪` 的 10 号座位时瞬态未读到 occupant（`check_user_specific_seat:1250` → `_handle_occupied_seat:1288`），随后 08:29:20 释放锁并成功点击 greet 按钮、发送问候；无命令失败，属行为/事件驱动自愈，非周期。

---

## 3. 服务恢复

**本轮未做任何人工恢复。** 依据：

- 快照 1/2a/3 的 SharePlay 三件套 PID、Appium 主脚本/看门狗/node PID、adb 子进程 PID 全程一致；当前构建 `Application stopped`=0、`logger 设置完成`=2、`toggle_paused`=0、`paused by !stop`=0；Appium HTTP 200/ready；adb 双设备在线且探活 rc=0；`status.json` 收敛稳定。
- 未执行 `./appium.sh`、`./run.sh`、kill、adb connect/disconnect、git pull/merge/checkout/stash/clean、部署或向机器人投递命令；未做 #615 破坏性验收。
- 关于 **00:12 部署 → 本轮快照** 与 **run70 末次快照（20:23:29）→ 本轮首快照** 的连续性：本轮首快照之前（12-21 20:23–12-22 00:20）发生过旧构建 `8564368` 的 ADB/Appium 事故与操作者手动停止/重启，详见 [run71-patrol-report.md](./run71-patrol-report.md) §3.1；**00:20:20 driver.init.ok 之后至 09:21:43（9h01m20s）**进程/Appium/adb/状态连续健康，无任何 `Application stopped` 或重启，属部署成功后的连续运行窗。

---

## 4. 巡检脚本纪律自检（AC-CONTENTION 对照）

| 项 | 本轮实测 |
|---|---|
| 读取的主日志文件（6 个） | `UShareIPlay_2026-12-21_11-17-38.log`、`UShareIPlay_2026-12-21_16-31-30.log`、`UShareIPlay_2026-12-21_22-41-57.log`、`UShareIPlay_2026-12-21_23-54-53.log`、`UShareIPlay_2026-12-22_00-12-16.log`、`UShareIPlay.log` |
| 读取的 events run 目录（**11 个明确列出**） | `20261221-012522-095e1a05`、`20261221-111917-9aa6eb25`、`20261221-163159-39f73f05`、`20261221-224210-1560c7ea`、`20261221-231814-5910fe10`、`20261221-235741-685f6dbf`、`20261222-001230-2790bc4b`、`20261222-001311-2a907c03`、`20261222-001411-82937964`、`20261222-001612-b03a628f`、`20261222-002012-de498bfc` |
| 读取的 chat 文件（6 个） | `chat_2026-12-21_11-08-57.log`、`chat_2026-12-21_16-31-24.log`、`chat_2026-12-21_22-25-14.log`、`chat_2026-12-21_23-22-41.log`、`chat_2026-12-22_00-10-05.log`、`chat.log` |
| 分析脚本流式统计 | 主日志 6 文件 + events 11 目录：17 文件 / 176,216 行 / **37,498,313 B**；chat 6 文件：~129,139 B；合计 **约 37,627,452 B（35.88 MiB）**；`run71_an.py` elapsed **4.8s**、`self_maxrss_kb=20,952`（约 20.5 MiB）。另：快照脚本 3 次流式读当前 run 的 `events.jsonl`（每次约 12 MB，逐行不驻留内存）。 |
| 是否全量扫 artifacts | **否**。仅 `ls -1dt artifacts/2026* \| head -25`（目录名）与快照脚本 `os.scandir("artifacts")` 取最新目录名；对 11 个列出的目录逐行流式读取 `events.jsonl`；**未读取**其他历史 run 目录内容，**未做历史全量日志 grep**。 |
| 执行窗口 / 负载 | 远端 09:10–09:22 CST（低负载、当前构建稳定、无恢复窗口重叠）；分析脚本 4.8s 单次执行；未发现资源争用迹象。 |
| 额外小范围摘录 | 为归因只读指定日志行段/`grep`：`22-41-57.log` 22:19–22:43、`23-54-53.log` 首尾、`00-12-16.log` 23:57–00:12、当前日志 01:00/03:00/08:29/08:54 窗口与 Timer 行；均为显式文件的行范围读取。 |

---

## 5. 本轮临时文件与证据清单（远端 `/tmp/run71_*`，均未触碰历史文件）

- 快照：`run71_snap.py`、`run71_snap2.py`、`run71_take_snap.sh`、`run71_take_snap2.sh`、`run71_snap1.out`、`run71_snap2.out`、`run71_snap3.out`、`run71_appium_status.json`。
- 元数据/分析：`run71_meta.py/.out`（日志文件首末时间与分级）、`run71_dirs.py/.out`（9 个 run 目录盘点）、`run71_an.py/.out`（三段流式分析）、`run71_logkeys.py`（含续行/TRACE 口径校正）、`run71_detail.py/.out`（当前构建命令/Timer/锁/消息长度明细）、`run71_incident.py/.out`（旧构建事故事件明细）、`run71_evdetail.py/.out`（特殊事件/消息长度）、`run71_chat.py`（chat 分段统计）。
- 本地：仅新增 `docs/patrol/run71-health-report.md` 与本报告 `docs/patrol/run71-patrol-report.md`；未 `git add`/`commit`/`push`；`.commandcode/` 未动。

> 报告结束：run71 当前构建 `99e3e1f`（PR #616）进程/Appium/adb/状态健康；看门狗子进程 `134341` 正在运行且稳态零输出、无修复动作、无误伤；本轮无恢复动作。三段统计、旧构建事故时间线与 #610/#615 落地复核见 [run71-patrol-report.md](./run71-patrol-report.md)。
