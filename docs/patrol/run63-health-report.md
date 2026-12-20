# run63 巡检第一步：远端健康检查（进程/Appium/adb 全程健康、无人工恢复；#601 运行中发生两次驱动读超时自愈（09:08–09:14、10:14–10:23）+ 1 个新 Traceback；快照 1/2 服务均存活）

- 主控 task：`task_a6784c5015ec`；dispatch：`ctx_f65cab050a0e`；run id：`run_a0ff92a9d953`；轮次：run63（2026-12-20 10:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-20 10:07:56 CST`**（`/tmp/run63_snap1.out`）。
- 复检健康快照：**远端 `2026-12-20 10:25:47 CST`**（`/tmp/run63_snap2.out`；距首轮 **17m51s = 1071s**）。
- 追加健康复核：**`10:28:02 CST`**（`/tmp/run63_probe5.out`）、**`10:32:02 CST`**（`/tmp/run63_probe6.out`，status `10:32:00`）、**`10:36:49 CST`**（`/tmp/run63_snap_final.out`，status `10:38:02`）。复检与追加复核不计入官方 A/B/C 统计。
- 当前构建：**#601（`a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`，`fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一） (#601)`，tag `v0.351.2`）**；进程 **2026-12-20 01:40:54 CST** 启动、首条日志 01:41:07；快照 1 已连续运行约 **8h27m02s**（30,422s），快照 2 约 **8h44m53s**（31,493s），最终复核约 **8h55m55s**（32,155s）。**进程全程未重启**（`logger 设置完成`=2、`Application stopped`=0）。
- 本地 HEAD：`efc015e`（`docs: 归档 run62 巡检报告`）= `origin/main`；远端 HEAD `a9b5efe` 落后 2 个 docs 归档提交（run62 归档后才 push 的既定行为），**未改动远端**。本地工作区仅未跟踪 `.commandcode/`（未触碰、未提交）。
- 关联报告：[run63-patrol-report.md](./run63-patrol-report.md)。
- **重要发现（本轮）**：
  1. **进程 / Appium / adb 全程健康，无人工恢复**：HEAD、SharePlay PIDs（`3610524/3610552/3610555`）、Appium PIDs（`2880692/2880695`）、Appium HTTP 200/ready v2.13.1、adb 双设备（`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`）、`git status --short`（` M appium.sh`、`?? 200`、`?? 260`、`?? 300`）在快照 1/2/final 全部一致；`Application stopped`=0；`logger 设置完成` 恒为 2（01:41:07 启动，无运行期进程重启）；`timers_running: true`；`party_id_current/target=FM15321640`。**未执行** `./appium.sh`、`./run.sh`、kill、adb connect，未向任何机器人投递命令。
  2. **官方段 #601（C：01:40:54→10:07:56）出现首例当前构建驱动恢复链**：**09:08:29 `driver.request_timeout` WARNING（`get_page_source` / `read` / `elapsed_s=90.09`）→ `driver.reinit.start` attempt 1 → 09:11:01 `driver.reinit.error`/`recovery.failed`（attempt 1 duration 151,820ms）→ attempt 2（09:11:01→09:12:04，62.2s）失败 → attempt 3（09:12:05→09:13:08，63.2s）失败 → attempt 4（09:13:08→09:14:12，`reinit.ok` 64,238ms）成功 + `recovery.reinitialized`（retry:true，elapsed_s 64.245）+ `recovery.retry`**。主日志 3 条 `[E]_init_driver:467 初始化 Appium Remote Driver 失败` 对应 3 次失败尝试；`state.ready` gap **447s（09:06:58→09:14:25，无暂停）**。底层错误为外部设备/ADB 链路：`adb -P 5037 -s goldens-galaxy-note9... shell getprop ro.build.version.release timed out after 60000ms` → Appium 会话创建报 `Error getting device platform version`；Appium 进程 PID 未变、`/status` 200/ready，uiautomator2 进程于 **09:14:06** 重启为 PID `3716190`。官方 C 段 main log **n=1,374，W=0 / E=3 / C=11 / Traceback=0**；events **48,407 条，WARNING 4 / ERROR 6（NON_INFO=10，全部集中于 09:08–09:14 单次故障）**。
  3. **复检窗口（10:07:56→10:25:47）发生第二起同型驱动超时 + 新 Traceback + 房间重入/重建**：**10:14:54** 最后一条 `state.ready`；**10:17:03** `driver.request_timeout` WARNING（`get_current_song_info` / `read` / **`elapsed_s=105.859` > 配置 90s**）；**10:22:56** `driver.reinit.start`（attempt 1，`blocked_seconds=105.859`；与 timeout 事件相隔 **353s** 无任何事件/日志，原因待查）；**10:23:06** attempt 1 失败（`driver.reinit.error` duration 10,224ms、`recovery.failed`（原异常 `HTTPConnectionPool ... Read timed out (read timeout=90.0)`，`elapsed_s=471.802`））+ 主日志 `[E]_init_driver` 与 **新 Traceback：`update_playback_info_cache`（`src/ushareiplay/modules/playback/broadcaster.py:60`）`TypeError: 'NoneType' object does not support item assignment`**；**10:23:07** attempt 2（`get_page_source`，WARNING）→ **10:23:21** `reinit.ok`（13,913ms）+ `recovery.reinitialized`/`recovery.retry`，uiautomator2 于 **10:23:15** 重启为 PID `3732494`。`state.ready` gap **492s（10:14:54→10:23:06，无暂停）**。随后 10:23:27–10:23:42 发现首页 → 搜索 FM15321640 返回 **10:23:33 `[W] 派对关闭了`** → `create_party_flow` 创建新派对（`reset_party_time 10:23:36`、默认 notice 成功、群主上座成功）→ **10:23:57** 触发 `automation.post_party_create.fired`（`/keyword run 旋律`）→ **10:23:57 `[W] Soul room page missing message_content anchor for 32s ...; attempting recovery` → 10:23:58 `[I] Recovered Soul ready page from non-ready state after closing chat window`（1s 自愈）** → 10:24:00 `Room ID updated: None -> FM15321640` / `Room verified`。10:24:01–10:26:26 期间进入恢复重扫/公告/话题更新流程：10:25:47 `[W] send_playing_message:134 Failed to get song info: 'NoneType' object does not support item assignment`（与 broadcaster Traceback 同源）；10:25:53 话题限频 `[W]`（10:26:01 `Will retry in 5 minute(s)`）；10:25:56–10:26:00 `room_info_close`/`close_button_1` 等待 W×4 与 `close_drawer did not close room info window` 回退 `press_back`；10:26:16 `[W] sweep 达到最大滑动次数`；**10:26:19 `[I] 补漏锚点未找到，保留已派发账本并等待下一轮重建锚点`（P2-F 新 marker 首次生产命中）**，同时 `chat_backfill` 锁释放；10:26:26 `state.ready` 恢复（gap 145s = 10:24:01→10:26:26，工作期）。10:26:27/10:26:59 操作者 `/timer start`（两次）均 `success:true`（「功能已经在运行中」）。10:27:09 首次 to-room_owner 礼物：`[I] Gift received from user '亖卐冇卌' (sent to room_owner 'Joyer')`、`handle_gift_receive` 单次（level L5/cumulative_heat=0）、感谢消息入队并于 10:27:14 发送；**10:27:25 `[W] click_element_at:151 Element went stale before click; skip this click attempt`（run59-P2-2 新路径首次生产命中）→ 10:27:27 重试点击成功 → 10:27:29 `成功设置notice`**。复检窗口 T1→T2：主日志 **n=127（D35/I86/W4/E2/C0/TB1）**；events **699 条（INFO 695 / WARNING 2 / ERROR 2）**；命令 2/2 success；无进程重启。
  4. **最终健康复核（10:28:02 / 10:32:02 / 10:36:49）**：主日志 1,837→2,080 行、chat 212→229 行持续增长；status 最新 `10:38:02` **`InChatReady`、anchors=`["message_content","input_box_entry"]`、`ui_lock: unlocked`、`queue_size: 0`、`timers_running: true`、`party_id_current/target=FM15321640`**；`_on_driver_reinit`=2（09:14:12、10:23:21）、`_init_driver` 失败=4（09:11:01、09:12:04、09:13:08、10:23:06）；`Traceback`=1（仅 broadcaster）；`logger 设置完成`=2、`Application stopped`=0；10:27:57–10:31:30 chat 显示标题「时光乐匣」、话题「刻在心底的旋律」更新成功，10:32 后 10:34:49/10:37:08 `No occupant for seat 10`、10:35:16/10:35:29/10:37:27 `close_button_1` 1.5s W 均为事件驱动瞬态（既有签名）。
  5. **健康结论**：**服务进程/Appium/adb 健康、无人工恢复、两次超时均已自动恢复**；但当前构建 #601 在 09:08–09:14 与 10:14–10:23 出现两次 `driver.request_timeout`→`driver.reinit` 恢复链（命中 run62 的 W2/W4），并在复检窗口出现 **1 个新 Traceback（`broadcaster.py:60`）** 与 1 个新 W（`send_playing_message` TypeError 文案）。详细日志复核与修复链判定见 [run63-patrol-report.md](./run63-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run/process-info`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程仅 `pane list`、`pane read`、`pane run`、`pane process-info`（pane process-info 用于确认自己启动的 `/tmp/run63_*.py` 是否结束）；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录。 |
| 2 | 面板按 `pane list` 实时核对；服务面板/Appium 面板仅允许启停命令（本轮健康，未触碰） | **遵守（未触发恢复）**。`pane list` 核对：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:pA`/`w1:p9` 仓库 shell、`w1:p5`/`w1:pC` logs、`w1:p3` `tail -f ../logs/chat.log`、`w1:p6` `sqlite_web`、`w2:p1` ChainerTrader（未动）。未向 `w1:p1`/`w1:pB`/`w2:p1` 注入任何内容。 |
| 3 | 长脚本 base64 上传 `/tmp/run63_*` 再执行；多命令写脚本避免 `;` 转义坑 | **遵守**。上传/执行 `run63_snap.sh`（snap1/snap2/final）、`run63_probe1.sh`–`run63_probe7.sh`、`run63_an.py`、`run63_ev.py`（误扫 1440 个 artifacts 被停）、`run63_ev2.py`、`run63_post.py`；输出全部落 `/tmp/run63_*.out`；未覆盖旧 `/tmp/run5x_*`/`/tmp/run6x_*`。 |
| 4 | 健康时不重启任何服务、不 kill 服务、不向机器人投递命令 | **遵守**。进程/Appium/adb 健康；未执行 `./appium.sh`/`./run.sh`/adb connect；未 kill 任何服务或应用进程；未投递 `/`/`:` 命令。仅终止了本轮自己启动的误扫脚本 `run63_ev.py` 与一次 `du`（在 `w1:pC`/`w1:p5` 用 `kill`），`w1:pA` 的旧 `run63_ev.py` 已由 SIGKILL 清理并通过 `pane process-info` 复核为仅 zsh。 |
| 5 | 不改远端源码/配置、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp` 文件 | **遵守**。快照 1/2/final `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未 pull/merge/checkout/stash/clean；未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；仅只读读取；未删除/覆盖历史 `/tmp/run5x_*`、`run6x_*`。 |
| 6 | 不改产品代码；只新增 `docs/patrol/run63-*.md`；不要 `git add`/`commit`/`push` | **遵守**。仅写出 `docs/patrol/run63-health-report.md` 与 `docs/patrol/run63-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 7 | 不制造动作：健康就不重启、不拉代码、不合并、不部署 | **遵守**。远端 HEAD 保持 `a9b5efe`；未拉代码/合并/部署；本地仅只读 `git fetch --prune`/`log`/`status`/`rev-parse`、读取报告/源码、`gh` 只读查询。 |
| 8 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未投递）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（10:07:56 CST） | **进程/服务健康；HEAD `a9b5efe`；main log 1,487 行 / 135,655 B / mtime 10:05:31；chat 196 行 / 15,284 B / mtime 10:02:07** | Appium HTTP 200 `ready:true` v2.13.1（PID 2880692/2880695，Dec 17 22:08:50）；adb 双设备 `device`；SharePlay PIDs `3610524/3610552/3610555`（01:40:54–55）；uiautomator2 PID `3716190`（09:14:06）；`git status` 恒为 ` M appium.sh`、`?? 200/260/300`；status 10:07:56 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`；markers `Application stopped=0`、`logger 设置完成=2`、`Traceback=0`。 |
| 复检快照 2（10:25:47 CST，间隔 17m51s=1071s） | **进程未重启；服务存活；`Traceback=1`（新 broadcaster）；处于 10:14–10:26 自动恢复/重入流程中** | PIDs 主进程/Appium/adb 未变；uiautomator2 PID `3732494`（10:23:15，因 10:23 reinit）；main log **1,647 行 / 148,403 B / mtime 10:25:47**；chat 199 行 / 15,557 B / mtime 10:25:47；status.json ts 10:24:01 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:1`、`timers_running:true`、party `FM15321640`；markers `Application stopped=0`、`logger 设置完成=2`、`Traceback=1`；`room_state.json` mtime 10:23:36（内容仍 `{"expected_party_id": null}`）。 |
| 追加复核（10:28:02 / 10:32:02 / 10:36:49；status 至 10:38:02） | **恢复完成且持续健康** | 10:28:02 main 1,837 行/165,102 B、chat 212 行；status 10:27:55 `queue_size:0`；10:32:02 status 10:32:00 `queue_size:0`、events last 10:32:03；10:36:49 main 2,080 行/186,623 B/mtime 10:36:49、chat 229 行/17,544 B/mtime 10:36:32；status `10:38:02` `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`；`stop=0 logger=2 tb=1 reinit=2 initfail=4`。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200/ready、adb 双设备、`Application stopped`=0；两次驱动超时均由应用自身 `with_driver_recovery`/`DriverLifecycle` 自动恢复（09:14:12、10:23:21）；未执行 `./appium.sh`、`./run.sh`、kill、adb connect。 |
| 当前构建 | **#601（`a9b5efe`，tag `v0.351.2`）** 自 01:40:54 启动；至快照 1 约 8h27m02s，至快照 2 约 8h44m53s，至最终复核约 8h55m55s | 01:41:07 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；运行期无新增 `logger 设置完成`（恒 2）；无 `Application stopped`。 |
| 日志文件↔构建映射 | **#598 = `UShareIPlay_2026-12-19_15-47-29.log`；#599 = `...22-12-29.log`；#600 = `...2026-12-20_01-39-00.log`；#601 = `UShareIPlay.log`（01:41:07→）** | 按文件首末时间与 `logger 设置完成`/`Loaded 33 timers`/`Timer manager started` 核对；#598 在 A 窗口内从 10:08:11 起（n=2033）；#601 官方 C 至 10:05:31（n=1374）。 |
| 官方 #601 段（C）W/E/TB | **W=0 / E=3 / C=11 / TB=0，n=1,374**（B 增量 n=579 同为 W0/E3/C3/TB0） | 3 条 E 为 `_init_driver:467`（09:11:01/09:12:04/09:13:08）；events C/B NON_INFO=10（WARNING 4 + ERROR 6，全为 09:08–09:14 单次恢复链）；events C 启动 `driver.init.start/ok` 01:40:56/01:41:04、`app.start` 1。 |
| 驱动恢复链（当前构建） | **C：1 次 `driver.request_timeout`（90.09s）、4 次 reinit（3 失败/1 成功）；复检：1 次 `driver.request_timeout`（105.859s）、2 次 reinit（1 失败/1 成功）** | C 事件：request_timeout 09:08:29；reinit.start 4 / ok 1 / error 3；recovery.reinitialized 1 / failed 3 / retry 1；09:14:12 ok（attempt_index 4，64,238ms）；复检 10:17:03 timeout → 10:23:06 attempt 1 失败（duration 10,224ms；`elapsed_s=471.802`）→ 10:23:21 attempt 2 ok（13,913ms）。日志原文错误为 `adb shell getprop ro.build.version.release timed out after 60000ms` / `Error getting device platform version`。 |
| `state.ready` 间隔 | **C 官方最大 447s（09:06:58→09:14:25，无暂停）；复检最大 492s（10:14:54→10:23:06，无暂停）；10:26:26 后连续** | C ready n=16,089，>30s=17、>90s=2（447s + 04:00 105s）、>300s=1（447s）；B n=9,012，max 447s；A n=37,888，max 1734s（#600 操作者暂停）、>300s=6。 |
| 新 Traceback（复检窗口） | **1 个：`update_playback_info_cache`（`broadcaster.py:60`）`TypeError: 'NoneType' object does not support item assignment`（10:23:06）** | 主日志 `[E]update_playback_info_cache:63` 含 Python Traceback；`get_current_song_info` 恢复失败返回 `None` 时对 None 赋值。对应 10:25:47 `[W]send_playing_message:134 Failed to get song info: 'NoneType' object does not support item assignment`。 |
| 房间/业务状态 | **自有房 FM15321640 恢复稳定；Timer 运行态；复检/追加健康** | status 快照 1/2/3/10:32/10:38 均 `party_id_current/target=FM15321640`、`timers_running:true`；`room_state.json` = `{"expected_party_id": null}`（最终 mtime 10:23:36）；复检中 `派对关闭了` → `create_party_flow` 重建派对（10:23:36 reset_party_time）并恢复；10:26:59 `/timer start`×2 success「功能已经在运行中」；10:27:09 礼物感谢、10:27:29 notice 成功、10:29:05 标题、10:31:30 话题成功。 |
| issue 巡检 | **无 open issue、无 open PR；本轮无纳入 issue** | 2026-12-20 10:07:26 与 10:36:34 两次只读 `gh` 查询（4 条 issue + 1 条 PR）均 `[]`；活跃账号 `forchain`（见 patrol §4）。 |
| **修复链判定** | **A（建议进入修复链）** | 命中 W2（`driver.request_timeout` 90.09s / 105.859s）与 W4（无暂停 `state.ready` gap 447s / 492s）；当前构建新增 E（`_init_driver`×3、`driver.reinit.error`×3、`recovery.failed`×3）与 1 个新 Traceback（`broadcaster.py:60`）；W1（invite 90s timeout）与 W3（整点 Timer 延迟 >2 分钟）未命中。详见 patrol §7。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-20 10:07 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | 是 |
| `w1:pA` | shell（仓库根；本轮全部脚本/分析器/探针在此执行） | 同上 | 否 |
| `w1:p9` | shell（仓库根；**未注入/未触碰**） | 同上 | 否 |
| `w1:p5` | shell（logs；仅一次只读 `ls`/`du` 检查与清理本轮 `du`） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs；仅用于 `kill` 本轮自启的 `run63_ev.py` 与误启 `du`，并读 `ps`） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password` | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 所有报告分析脚本（snap/probe/an/ev2/post）均在 `w1:pA` 执行；未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p9`/`w2:p1` 内容。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-20 10:07:56 CST`，`/tmp/run63_snap1.out`）

```text
=== TS ===
2026-12-20 10:07:56 CST
=== HEAD ===
a9b5efe6235427bf5a0b5c8e73af45f511f3b70d
main
a9b5efe6 fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一） (#601)
v0.351.2
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
 331827 Thu Dec 10 16:20:34 2026 io.appium.settings
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3610524 Sun Dec 20 01:40:54 2026 bash ./run.sh
3610552 Sun Dec 20 01:40:55 2026 uv run ushareiplay
3610555 Sun Dec 20 01:40:55 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3716190 Sun Dec 20 09:14:06 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
=== APPIUM STATUS ===
HTTP_CODE=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG STAT ===
1487 /home/tony/github.com/forchain/logs/UShareIPlay.log
135655 2026-12-20 10:05:31.544976092 +0800
=== CHAT LOG STAT ===
196 /home/tony/github.com/forchain/logs/chat.log
15284 2026-12-20 10:02:07.151312936 +0800
=== MARKERS ===
Application stopped=0
logger 设置完成=2
toggle_paused=0
paused by !stop=0
Timer manager started=1
Timer manager stopped=0
Traceback=0
=== LATEST STATUS ===
LATEST=artifacts/20261220-014056-7a6c10db/
status.json（ts=2026-12-20T10:07:56+08:00）:
{
 "foreground_app": "Soul",
 "soul_ui_state": "InChatReady",
 "qqmusic_ui_state": "Unknown",
 "anchors": ["message_content", "input_box_entry"],
 "pipeline": {"ui_lock": "unlocked", "queue_size": 0},
 "business": {"party_id_current": "FM15321640", "party_id_target": "FM15321640",
              "timers_running": true, "playback_info_summary": null},
 "schema_version": 1, "run_id": "20261220-014056-7a6c10db",
 "ts": "2026-12-20T10:07:56+08:00"
}
=== MAIN LOG TAIL（节选） ===
12-20 10:01:57 [I]edit_row:390 - Updating room title: 听歌｜R&B
12-20 10:02:02 [I]update:63 - 标题更新成功: R&B
12-20 10:02:07 [I]dispatch_intake:389 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: R&B
12-20 10:05:27 [I]skip_song:207 - Attempting to skip current song
12-20 10:05:29 [I]handle_song_quality_check:414 - Skipped low quality song: That's What Friends Are For
12-20 10:05:31 [I]send_playing_message:123 - Hidden "Yesterday - Leona Lewis • Spirit 2008-04-30"
=== CONFIG / ROOM STATE ===
719:  http_timeout: 90
config.local http_timeout count=0
27 /home/tony/github.com/forchain/UShareIPlay/data/room_state.json  2026-12-19 10:16:09.123139980 +0800
{"expected_party_id": null}
```

- 日志文件映射核对（文件首末记录 + 启动 marker）：`UShareIPlay_2026-12-19_15-47-29.log`（#598，mtime 15:47:29）；`UShareIPlay_2026-12-19_22-12-29.log`（#599，22:12:29）；`UShareIPlay_2026-12-20_01-39-00.log`（#600，01:39:00）；`UShareIPlay.log`（#601，01:41:07→；快照 1 raw 1,487 行/135,655 B）。chat：`chat_2026-12-19_15-47-09.log`（#598）、`chat_2026-12-19_22-12-36.log`（#599）、`chat_2026-12-20_01-39-47.log`（#600）、`chat.log`（#601，196 行）。
- 注意：uiautomator2 PID `3716190` 启动于 **09:14:06**（非 01:40 的初始会话），对应 09:08–09:14 驱动超时后 reinit attempt 4 重建会话；Appium 进程本身 PID `2880692/2880695` 自 Dec 17 22:08:50 未变。

### 2.2 复检健康快照（远端 `2026-12-20 10:25:47 CST`，`/tmp/run63_snap2.out`）

```text
=== TS ===
2026-12-20 10:25:47 CST
=== HEAD / GIT STATUS ===
a9b5efe6235427bf5a0b5c8e73af45f511f3b70d / main / v0.351.2
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium ...
3610524 Sun Dec 20 01:40:54 2026 bash ./run.sh
3610552 Sun Dec 20 01:40:55 2026 uv run ushareiplay
3610555 Sun Dec 20 01:40:55 2026 .../bin/ushareiplay
3732494 Sun Dec 20 10:23:15 2026 adb ... uiautomator2 ...
=== APPIUM STATUS ===
HTTP_CODE=200 {"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
emulator-5554 device; goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG STAT ===
1647 /home/tony/github.com/forchain/logs/UShareIPlay.log
148403 2026-12-20 10:25:47.775138746 +0800
=== CHAT LOG STAT ===
199 /home/tony/github.com/forchain/logs/chat.log
15557 2026-12-20 10:25:47.774138854 +0800
=== MARKERS ===
Application stopped=0
logger 设置完成=2
toggle_paused=0
paused by !stop=0
Timer manager started=1
Timer manager stopped=0
Traceback=1
=== LATEST STATUS（status.json ts=2026-12-20T10:24:01+08:00）===
InChatReady, anchors=["message_content","input_box_entry"], ui_lock="unlocked", queue_size=1,
timers_running=true, party_id_current/target="FM15321640", playback_info_summary=null
=== ROOM STATE ===
27 B, mtime 2026-12-20 10:23:36, {"expected_party_id": null}
=== CONFIG ===
719: http_timeout: 90; config.local http_timeout count=0
```

- 复检说明：快照 2 时间点（10:25:47）正处于 10:17–10:26 自动恢复/房间重入的尾声：`Traceback=1`（10:23:06 broadcaster）、uiautomator2 PID 已因 10:23 的 reinit 换为 `3732494`（10:23:15）；`status.json` 最后写入 10:24:01（`queue_size:1`，反映 `chat_backfill`/公告流程进行中），随后 10:26:26 `state.ready` 恢复、10:26:59 队列清空。
- 快照 2 之后追加复核：见 §2.3。

### 2.3 追加健康复核（10:28:02 / 10:32:02 / 10:36:49；状态至 10:38:02）

| 项 | 10:28:02（probe5） | 10:32:02（probe6） | 10:36:49（snap_final） |
|---|---|---|---|
| TS | `2026-12-20 10:28:02 CST` | `2026-12-20 10:32:02 CST` | `2026-12-20 10:36:49 CST` |
| HEAD / 分支 / tag | `a9b5efe` / main / v0.351.2 | 同 | 同 |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 同 |
| Appium | HTTP 200 `ready:true` v2.13.1；PID `2880692/2880695` | 同 | 同 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9...:5555 device` | 同 | 同 |
| SharePlay PIDs | `3610524/3610552/3610555`（01:40:54–55） | 同 | 同 |
| uiautomator2 PID | `3732494`（10:23:15） | 同 | 同 |
| main log | 1,837 行 / 165,102 B / mtime 10:28:03 | tail 10:31:17 | **2,080 行 / 186,623 B / mtime 10:36:49** |
| chat.log | 212 行 / 16,327 B / mtime 10:27:57 | — | 229 行 / 17,544 B / mtime 10:36:32 |
| markers | `stop=0 logger=2 Traceback=1` | `stop=0 logger=2 tb=1`；`Element went stale before click`=1、`补漏锚点未找到`=1、`达到最大滑动次数`=1、`Gift received`=1、`handle_gift_receive`=2 | `stop=0 logger=2 tb=1 reinit=2 initfail=4` |
| status | ts 10:27:55 `InChatReady`，anchors 两，`ui_lock: unlocked`，`queue_size: 0`，`timers_running: true`，`FM15321640` | ts 10:32:00 同（queue 0） | **ts 10:38:02 同（queue 0）** |
| events | mtime 10:27:55；last ready 10:27:55 | last 10:32:03（`state.ready`=125/125 在 10:26 后） | —（probe7 显示 10:34:19 `command_ready`，events 持续写入） |
| 业务/房间 | 10:24:39 播放列表成功、10:25–26 恢复公告/话题/座位重扫中 | 10:26:59 `/timer start`×2 success；10:27:09 礼物致谢；10:27:29 notice 成功；10:29:05 标题更新；10:31:30 话题更新 | 10:34–10:37 座位/在线用户活动正常；tail 10:36:19 专注麦位状态变更、10:36:21 `chat_backfill` 获取锁 |

- 说明：10:34:49/10:37:08 `[W]_handle_occupied_seat:1288 No occupant for seat 10`、10:35:16/10:35:29/10:37:27 `[W]wait_for_element_clickable:114 close_button_1 ... not found within 1.5 seconds` 均为事件驱动瞬态（历史同签名，非周期性），无新增 E/TB。
- 结论：**服务已完全恢复并稳定运行**（无人工干预）。

### 2.4 快照对比与心跳

| 项 | 快照 1（10:07:56） | 快照 2（10:25:47，+17m51s=1071s） | 最终复核（10:36:49，+10m52s=652s） | 判定 |
|---|---|---|---|---|
| HEAD / 分支 | `a9b5efe` / `main`，tag `v0.351.2` | 同 | 同 | 【已证实】未变（#601） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 同 | 【已证实】未动 |
| Appium | HTTP 200 `ready:true` 2.13.1；PID `2880692/2880695` | 同 | 同 | 【已证实】健康、未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9... device` | 同 | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3610524`/`3610552`/`3610555`（01:40:54–55） | 同 | 同 | 【已证实】连续运行 8h27m→8h44m→8h55m，未重启 |
| uiautomator2 进程 | `3716190`（09:14:06） | `3732494`（10:23:15，10:23 reinit） | `3732494`（10:23:15） | 【已证实】随两次 driver reinit 重建（非进程重启） |
| 主日志行数/字节/mtime | 1,487 行 / 135,655 B / 10:05:31 | **1,647 行 / 148,403 B / 10:25:47** | **2,080 行 / 186,623 B / 10:36:49** | 【已证实】持续推进 |
| chat.log | 196 行 / 15,284 B / 10:02:07 | **199 行 / 15,557 B / 10:25:47** | **229 行 / 17,544 B / 10:36:32** | 【已证实】持续推进 |
| 停机/暂停 marker | `Application stopped`=0；`paused`=0；`logger 设置完成`=2 | 同；`Traceback=1` | 同 | 【已证实】无停机、无暂停；1 个新 Traceback |
| status / 房间 | `InChatReady`，anchors 两，unlocked，queue 0，timers true，`FM15321640`（10:07:56） | `InChatReady`，anchors 两，unlocked，queue 1，timers true，`FM15321640`（10:24:01） | `InChatReady`，anchors 两，unlocked，queue 0，timers true，`FM15321640`（10:38:02） | 【已证实】恢复稳定 |
| 配置 | `http_timeout: 90`；config.local 无覆盖 | 同 | 同 | 【已证实】未变 |
| 快照间隔 | — | 17m51s（1071s ≥ 5min） | 10m52s（652s） | 【已证实】 |

- 注：快照 2 与最终复核之间发生过 10:26:26 状态恢复、10:26:59 队列排空、10:27:09 礼物/10:27:25 stale click 自愈、10:27:29 notice/10:29:05 标题/10:31:30 话题更新；详见 patrol §2.5/§3.8。

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 快照 1/2/final 的 SharePlay 三件套 PID 全程未变（`3610524/3610552/3610555`）、Appium PID 未变（`2880692/2880695`）、Appium HTTP 200/ready、adb 双设备在线、`Application stopped`=0、`logger 设置完成` 恒为 2（01:41:07 启动）；任务书 §4 停机判定不成立。
- 两次驱动超时均由应用自身 `with_driver_recovery` → `DriverLifecycle.reinitialize` 自动恢复：
  - **09:08:29 → 09:14:12**（attempt 1–3 失败、attempt 4 成功；09:14:25 `state.ready` 恢复；uiautomator2 PID 09:14:06 重建）；
  - **10:17:03 → 10:23:21**（attempt 1 失败、attempt 2 成功；10:23:15 uiautomator2 重建；10:23:27–10:23:57 大厅重入/新建派对/非就绪自愈；10:26:26 `state.ready` 完全恢复）。
- 未执行 `./appium.sh`、`./run.sh`、kill 应用进程、adb connect 或写入 Appium/服务面板；未投递任何 `/` 或 `:` 命令。
- 远端日志中的操作者行为（`/timer start`、`/keyword`、`/playlist`、`/admin` 等）均为服务既有交互，非本轮巡检注入。

---

## 4. 本轮执行过的远端命令（全部只读，脚本都在 `w1:pA`；仅两个额外只读/清理动作经 `w1:pC`/`w1:p5`）

```text
# 面板核对与提示符确认
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 8

# 快照 1/2/final（run63_snap.sh）
herdr … pane run w1:pA "echo <b64 run63_snap.sh> | base64 -d > /tmp/run63_snap.sh && bash /tmp/run63_snap.sh > /tmp/run63_snap1.out 2>&1 && echo SNAP1_OK > /tmp/run63_snap1.done"
herdr … pane run w1:pA "sed -n '1,80p' /tmp/run63_snap1.out | cut -c1-260"  # 分块回读（1–80 / 80–118）
herdr … pane run w1:pA "bash /tmp/run63_snap.sh > /tmp/run63_snap2.out 2>&1; echo SNAP2_OK > /tmp/run63_snap2.done"
herdr … pane run w1:pA "bash /tmp/run63_snap.sh > /tmp/run63_snap_final.out 2>&1 && echo SNAPF_OK > /tmp/run63_snap_final.done"

# 探针（run63_probe1.sh ~ run63_probe7.sh）：事件结构/09 窗口/10:14–10:23 窗口/关键查证
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run63_probeN.sh && bash /tmp/run63_probeN.sh > /tmp/run63_probeN.out 2>&1 && echo Pn_OK > /tmp/run63_probeN.done"
# run63_probe1：事件类型、driver/recovery 事件、main log reinit/09:1x/W/E/C
# run63_probe2：ui_lock 格式、09:00–09:20 主日志、09:00–09:25 events、state.ready gap/anchors
# run63_probe3：全部 driver/recovery 事件、09:05–09:16 非 state 事件、原始 error 续行、E/W 上下文、Timer
# run63_probe4：10:07:56 之后 W/E/TB、events、state.ready gap、snapshot2 status
# run63_probe5：10:28:02 状态（HEAD/进程/Appium/adb/log/status）、10:14 后非-D 主日志、P2-F/sweep 上下文
# run63_probe6：礼物 / stale click 上下文、chat 10:07:56 后、最终 status、10:26 后事件、markers
# run63_probe7：10:14 前主日志、05:26–05:30、10:14:30–10:23:30 事件序列、events 末条

# 分析器（python）
herdr … pane run w1:pA "echo <b64 run63_an.py> | base64 -d > /tmp/run63_an.py && echo <b64 run63_ev.py> | base64 -d > /tmp/run63_ev.py && (python3 /tmp/run63_an.py > /tmp/run63_an.out 2>&1; echo AN_RC=$? > /tmp/run63_an.done; python3 /tmp/run63_ev.py > /tmp/run63_ev.out 2>&1; echo EV_RC=$? > /tmp/run63_ev.done)"
# AN_RC=0（/tmp/run63_an.out 332 行）；EV_RC=143（run63_ev.py 误扫全部 1440 个 artifacts，被 kill -9）
# 改为有界版 run63_ev2.py（只扫 mtime≥A_START 的 4 个 artifacts）：
herdr … pane run w1:pA "echo <b64 run63_ev2.py> | base64 -d > /tmp/run63_ev2.py && python3 /tmp/run63_ev2.py > /tmp/run63_ev2.out 2>&1; echo EV2_RC=$? > /tmp/run63_ev2.done; echo EV2_DONE"
# run63_post.py（复检 T1->T2 / T1->T3 分析）
herdr … pane run w1:pA "echo <b64 run63_post.py> | base64 -d > /tmp/run63_post.py && python3 /tmp/run63_post.py > /tmp/run63_post.out 2>&1 && echo POST_OK > /tmp/run63_post.done"

# 仅用于处理本轮自启卡住的脚本（pane process-info 复核已回到 zsh；未触碰服务/应用）
herdr … pane process-info --pane w1:pA
herdr … pane run w1:pC "kill -9 3730815; echo KILL9_DONE"   # 结束 run63_ev.py（EV_RC=143）
herdr … pane run w1:pC "kill -9 3732169 2>/dev/null; echo DU_KILLED"  # 结束 w1:p5 上误启的 du
```

- 本地只读：`git fetch origin --prune`、`git log/status/rev-parse`、读取 run62 报告、读取源码（`driver_decorator.py`、`driver_lifecycle.py`、`container.py`、`network_bridge.py`、`event_manager.py`、`broadcaster.py`、`music_manager.py` 等）、`date`、`gh auth status`、`gh issue list` / `gh pr list`（10:07:26 与 10:36:34 两次）。
- 远端 `/tmp` 本轮新增：`run63_snap.sh`、`run63_snap1.out`/`.done`、`run63_snap2.out`/`.done`、`run63_snap_final.out`/`.done`、`run63_appium_body.out`、`run63_appium3.out`、`run63_probe1.sh`–`run63_probe7.sh` 及各自 `.out`/`.done`、`run63_an.py`/`.out`/`.done`、`run63_ev.py`（未完成，仅部分 `.out`/`.done`）、`run63_ev2.py`/`.out`/`.done`、`run63_post.py`/`.out`/`.done`。**未覆盖/删除任何历史 `/tmp/run5x_*`、`/tmp/run6x_*` 文件**。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2/final 进程/Appium/adb/HEAD/status 一致、主日志持续推进（1,487→1,647→2,080 行） | 【已证实】 | `/tmp/run63_snap1.out`、`snap2.out`、`snap_final.out`、`run63_probe5.out`、`run63_probe6.out`。 |
| 无人工恢复 | 【已证实】 | 未执行 `./appium.sh`/`./run.sh`/kill 应用进程；两次超时由应用自身恢复。 |
| #601 官方段（C）main W=0/E=3/TB=0、events NON_INFO=10（WARNING 4/ERROR 6） | 【已证实】 | `run63_an.out`、`run63_ev2.out`；3 条 E 为 `_init_driver` 09:11/09:12/09:13。 |
| 09:08–09:14 驱动恢复链（request_timeout 90.09s、attempt 1–4、attempt 4 成功、447s state.ready gap、无暂停） | 【已证实（事件/日志）】+【推断（根因外部 Note9 adb getprop 60s 超时）】 | `run63_probe2/3.out`、`run63_ev2.out`；主日志 `_init_driver` E 续行含 `adb ... getprop ro.build.version.release timed out after 60000ms`；Appium PID 未变。 |
| 10:07:56→10:25:47 第二起超时（10:17:03 get_current_song_info 105.859s、reinit 10:22:56→10:23:21、492s gap）、`update_playback_info_cache` Traceback、`派对关闭了`→重建派对 | 【已证实（日志/事件）】+【未解释（10:17:03→10:22:56 间隔 353s）】 | `run63_probe4/5/7.out`、`run63_post.out`；Traceback 位于 `broadcaster.py:60`；`status` 10:32/10:38 已恢复。 |
| 10:26:19 `补漏锚点未找到，保留已派发账本`（P2-F 新 marker）、10:23:57 #600 P2-A marker、10:27:09 礼物、10:27:25 stale click | 【已证实（单次样本）】 | `run63_post.out`、`run63_probe6.out`、`run63_probe5.out`；细节见 patrol §3.14 / §5。 |
| 外部 adb/Tailscale 设备链路根因（Note9 `getprop` 60s 超时） | 【未验证（不可从远端进一步触碰）】 | 只读观察到的错误原文；Appium 200/ready、adb 后续 `device`；未做网络诊断/重启。 |
| 六项 P2（run61 #601）修复路径在官方 C 段 | 【未验证（无触发样本）】 | C 段 W/E/TB=0 对应新/旧 marker 全 0；复检中 P2-F marker 首次命中（见上）。 |
| run59-P2-1 礼物去重 / run59-P2-2 stale click / #600 P2-A/P2-B / #596 / #589 / #592/#593 / #587 / run54 #1 / #598 退避多轮 | 【部分样本 / 其余未验证】 | 10:27:09 礼物（单次 to room_owner）、10:27:25 stale skip、10:23:57 #600 P2-A 自愈有样本；其余见 patrol §5。 |
| 真机脚本化 AC-E2E（#589/#592/#593/#587） | 【未做】 | 本阶段只读观察，不投递命令。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或应用进程**：未执行 `./appium.sh`、`./run.sh`、kill 应用进程、adb connect（健康，无恢复触发）。仅终止本轮自己启动的误扫 `run63_ev.py` 与 `du`。
- **未改远端源码/配置/遗留物**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160`、旧 chat 日志。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未做人工触发/验证动作。
- **未做脚本化真机 AC-E2E**（#589/#592/#593/#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端；未向 `w1:p1`/`w1:pB`/`w1:p9`/`w1:p3`/`w1:p6`/`w2:p1` 注入。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run63-health-report.md` 与 `docs/patrol/run63-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`、`/tmp/run6x_*`**。
