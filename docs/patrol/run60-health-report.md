# run60 巡检第一步：远端健康检查（服务健康、无停机、未做人工恢复；#599 持续运行约 4h23m；观测到 304s `state.ready` 非就绪空窗，快照 2 复核持续运行）

- 主控 task：`task_f4f2087d3cef`；dispatch：`ctx_822b7c14956e`；run id：`run_231817b3f81d`；轮次：run60（2026-12-19 20:1x–20:4x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-19 20:12:54 CST`**（`/tmp/run60_snap1.out`；采集区间 20:12:53–20:12:54）。
- 满足 ≥5 分钟间隔的复检快照：**远端 `2026-12-19 20:40:11 CST`**（`/tmp/run60_snap2.out`；距首轮 **27m17s = 1637s**）。
- 当前构建：**#599（`bddcb926a15d65c4f91f8a49c2805273e134d94a`，`fix(runtime): 修复 run59 巡检三项 P2 缺陷（礼物重排回声、点击 stale、聊天窗收尾） (#599)`，tag `v0.349.2`）**；进程 2026-12-19 15:49:33 CST 启动、首条日志 15:49:46；至快照 1 已连续运行约 **4h23m21s**（15:49:33→20:12:54），至快照 2 约 **4h50m38s**。
- 本地 HEAD：`7ddbc32`（`docs: 归档 run59 巡检报告`）；`origin/main` 核对 `7ddbc32`；`git fetch` 已完成；工作区仅未跟踪 `.commandcode/`（未提交）。
- 关联报告：[run60-patrol-report.md](./run60-patrol-report.md)。
- **重要发现（本轮）**：
  1. **进程/Appium/adb 全程健康，无停机、无人工恢复**：HEAD、PIDs、Appium 200/ready、adb 双设备、`git status --short` 在快照 1/2 均未变；`Application stopped`=0；`PAUSED` 在 #599 段 0；主日志持续增长（1614→1685 行 / 146896→153343 B）；#599 全段 `logger 设置完成`=2（一次启动 15:49:46 ×2 行，运行期无重启）。
  2. **#599 上线约 4h23m `driver.reinit` 仍为 0**：`events.jsonl`（`artifacts/20261219-154935-4c5b8ea5`）#599 全段 `driver.reinit.start/ok/error`=0、`driver.request_timeout`=0、`recovery.*`=0；`NON_INFO`=0；24h 内 3 组 reinit 仍全在 #597（00:06:08→00:12:16、00:39:56→00:40:08、00:44:26→00:44:36，ctx `{}`）。
  3. **#599 段出现 304s `state.ready` 非就绪空窗（16:46:32→16:51:36）**：`state.snapshot` 自 16:46:34 至 16:51:28 持续仅 `["input_box_entry"]`（294s，共 182 条 snapshot；`foreground_app=Soul`、`ui_lock=unlocked`、无 driver 事件、主日志 16:46:16–16:51:30 静默）；16:51:29 新入站系统消息触发 16:51:30–36 `chat_backfill` 关闭聊天窗后恢复。空窗发生在 16:45:47–16:46:16 三条礼物公告 + 两次 `chat_backfill` 关闭聊天窗之后约 18s；**非读停滞、非锁占用**；与 run59 P2-3 的 380s 空窗同一现象类别（但本次不是标题更新消息触发）。详见 §2.3 与 patrol §3.12/§7.2。
  4. **段 B（15:52:31→20:12:54）W=11 / E=1 / C=18 / TB=0**：唯一 E 为 17:22:40 `manage_admin:863 - Failed to click user element: Joyer`（`/admin 1` 由 Joyer 触发，资料卡 `sender_nickname` 5s 未出现，`command.result success=false`）；W 见 patrol §2.2/§3.13。19:00 `playlist` 首次尝试 stale（W×3 + Appium Stacktrace）经 `command.retry` 重试成功。无 Traceback。
  5. **Timer 正常**：`timers_running: true`（快照与当前 status）；16:00 `radio_16`、17:00 `radio_17`、18:00 `keyword_18` + `/playlist 百万收藏`、19:00 `keyword_19` + `theme_home` + `/playlist 古典 官方`（首试失败重试成功）、20:00 `fav_20` 全部触发且最终 `command.result` success。
  6. **#599 三项 P2 修复复验**：P2-3（聊天窗收尾）在标题/主题消息路径**已验证**（16:01/17:01/18:03/19:10/20:02 五次标题更新与 5 次 topic 更新之后均无 >30s 非就绪空窗；`Chat window closed successfully via click outside` 正常）；但 16:46 空窗说明仍存在其他进入非就绪状态的路径（本轮 P2）。P2-1（礼物重排回声）与 P2-2（click stale WARNING）本轮无生产样本（#599 收礼人为房主 Joyer 的礼物 0 件；notice/click_at_until 触发 0 次；`Element went stale before click` 0 次）→ 未验证。
  7. **issue 巡检**：两个 `gh issue list` 查询均为空（2026-12-19 20:11:45 / 20:40:10 CST，原始输出见 patrol §4）→ **无 open issue**。
  8. **修复链判定**：**A（进入修复链）**，依据：当前构建 #599 内可复现行为异常的 304s 非就绪空窗（run59 P2-3 未覆盖路径）+ 新增 E 级 `/admin 1` 命令失败（silent command success:false）。详见 [run60-patrol-report.md](./run60-patrol-report.md) §7。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr --machine ushare-play-103 pane list/read/run`（及 `pane wait-output` 一次超时）；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录。 |
| 2 | 面板按 `pane list` 复核，仅向 `w1:pA` 注入只读脚本；健康时不向 Appium/服务面板注入 | **遵守（未触发恢复）**。`pane list` 实时结果见 §1；所有脚本/命令均发往 `w1:pA`；未触碰 `w1:p1`、`w1:pB`、`w1:p9`、`w1:p5`、`w1:pC`、`w1:p3`、`w1:p6`、`w2:p1`。 |
| 3 | 长脚本 base64 上传到 `/tmp/run60_*` 再执行；输出重定向到 `/tmp/run60_*.out` 再 `pane read` 取回；多命令写成脚本避免 `;` 转义坑 | **遵守**。上传并执行 `run60_snap.sh`、`run60_probe.sh`、`run60_an.py`、`run60_probe2.py`、`run60_probe3.py`、`run60_probe4.py`、`run60_probe5.py`；输出均落 `/tmp/run60_*.out`。一次内联多命令（探针 1）未生效后改为脚本上传；后续无内联分号。 |
| 4 | 注入前确认面板在 shell 提示符 | **遵守**。注入前 `pane read --source recent-unwrapped` 确认 `w1:pA` 位于 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $`。 |
| 5 | 健康时不重启任何服务、不 kill、不向机器人投递命令；停机才恢复，仅 adb 硬性失败终止 | **遵守（未触发恢复）**。进程/Appium/adb 健康；未执行 `./appium.sh`、`./run.sh`、kill/restart；未向机器人投递任何 `/` 或 `:` 命令。 |
| 6 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp/run5x_*` | **遵守**。两次快照 `git status --short` 一致（` M appium.sh`、`?? 200`、`?? 260`、`?? 300`）；未 checkout/提交/清理；`logs/160` 等遗留物未动；`data/room_state.json`、`config.local.yaml` 仅只读；`/tmp` 只新增 `run60_*`。 |
| 7 | 不改产品代码；只新增 `docs/patrol/run60-*.md`；不要 `git add`/`commit`/`push` | **遵守**。仅写出两份 run60 报告；未 add/commit/push；`.commandcode/` 未触碰。 |
| 8 | 不制造动作：健康就不重启、不拉代码、不合并、不部署 | **遵守**。远端 HEAD 未变（`bddcb926`）；未拉代码/合并/部署/重启；本地仅 `git fetch` 只读核对。 |
| 9 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未触发）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（20:12:54） | **进程/服务健康；HEAD `bddcb926`；主日志 1614 行 / 146896 B / mtime 20:09:32；chat.log 257 行 / 19723 B / mtime 20:12:38** | Appium HTTP 200 `ready:true` v2.13.1（PID 2880692/2880695，Dec 17 22:08:50）；adb 双设备 `device`；SharePlay PIDs `3480724/3480750/3480753`（Dec 19 15:49:33）；`3480817` adb uiautomator2（15:49:38）；`git status` 恒为 ` M appium.sh`、`?? 200/260/300`。 |
| 复检快照 2（20:40:11，间隔 27m17s） | **进程未重启；日志持续推进；无新增 W/E/TB** | PIDs/HEAD/Appium/adb/git status 均未变；主日志 1685 行 / 153343 B / mtime 20:40:09（+71 行 / +6447 B）；chat.log 283 行 / 21648 B / mtime 20:40:03（+26 行）；#599 status 20:41:26 `InChatReady`、anchors `[message_content,input_box_entry]`、`ui_lock:unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200/ready、adb 双设备、`Application stopped`=0；任务书 §3 停机判定不成立；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 当前构建 | **#599（`bddcb926`，tag `v0.349.2`）** 自 15:49:33 启动；至快照 1 约 4h23m，至快照 2 约 4h51m | 首日志 15:49:46 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started` / 15:49:47 `Room ID updated: None -> FM15321640`；运行期无 `logger_init` 新增。 |
| 日志文件↔构建映射 | **#598 = `UShareIPlay_2026-12-19_15-47-29.log`（06:06:37–15:47:29）；#599 = `UShareIPlay.log`（15:49:46→）** | `#596` 文件 `12-18 00:34:31–16:13:16`（在 24h 窗口外）；`#597` 文件 `12-18 16:15:37–12-19 06:05:46`；`#598` 文件 `06:06:37–15:47:29`（n=2937）；`#599` 文件至快照 n=1424（15:49:46–20:09:32）。 |
| 驱动重初始化 | **#599 全段 0 次 reinit / 0 次 `driver.request_timeout` / 0 次 recovery 失败** | 快照 1/2 `events.jsonl`（`artifacts/20261219-154935-4c5b8ea5`）reinit.start/ok/error=0、recovery.failed/retry_failed=0；`NON_INFO=0`；24h 3 组 reinit 全属 #597 历史（00:06:08→00:12:16、00:39:56→00:40:08、00:44:26→00:44:36，ctx `{}`）。 |
| `state.ready` 间隔（#599） | **最大 gap 304s（16:46:32→16:51:36，>90s 1 段）；另 19:00:18→19:01:48 恰 90s（playlist 重试工作期）** | 16:46:34→16:51:28 `state.snapshot` 持续仅 `["input_box_entry"]`（294s / 182 条）；期间 `ui_lock=none`、主日志静默、无 driver 事件；16:51:29 新入站系统消息 → 16:51:30–36 `chat_backfill` 关闭聊天窗 → 恢复。 |
| 段 B（15:52:31→20:12:54）W/E | **W=11 / E=1 / C=18 / TB=0** | 唯一 E：17:22:40 `manage_admin:863 - Failed to click user element: Joyer`（`command.result success=false`）；W 见 patrol §2.2/§3.13（含 2 个 n=2 事件驱动签名、playlist 首试 stale 自愈）。 |
| 当前房间/业务状态 | **自有房 FM15321640 稳定；Timer 运行态** | `data/room_state.json` = `{"expected_party_id": null}`（mtime 10:16:09）；status `party_id_current/target=FM15321640`、`timers_running:true`；16/17/18/19/20 点整点 Timer 全部触发且最终成功。 |
| #599 三项修复复验 | **P2-3 标题/主题路径已验证；P2-1 礼物重排回声、P2-2 stale click 无生产样本（未验证）；P2-3 另路径仍发 304s 空窗** | 见 patrol §3.4/§3.7/§3.12/§5①–③。 |
| 24h 风险评估 | **24h W=58 / E=6 / TB=2；新增 E（17:22:40）与 304s 非就绪空窗；无周期性 W/E** | 详见 patrol §2/§3/§7。判定 **A**（进入修复链）。 |
| issue 巡检 | **无 open issue** | 2026-12-19 20:11:45（本地）与 20:40:10（本地）两次查询均 `[]`，原始输出见 patrol §4。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-19 20:11 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是** |
| `w1:p9` | `cd /home/tony/github.com/forchain/UShareIPlay && git log --oneline -1 && date`（**卡在 `less` 分页器中，未注入/未触碰**） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮全部只读脚本与探针在此执行） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 所有脚本/分析/探针均在 `w1:pA` 执行；未触碰其他面板内容，未向 `w1:p1`/`w1:pB` 注入任何命令。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-19 20:12:54 CST`，`/tmp/run60_snap1.out`）

```text
=== TS ===
2026-12-19 20:12:54 CST
=== HEAD ===
bddcb926a15d65c4f91f8a49c2805273e134d94a
main
bddcb926 fix(runtime): 修复 run59 巡检三项 P2 缺陷（礼物重排回声、点击 stale、聊天窗收尾） (#599)
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3480724 Sat Dec 19 15:49:33 2026 bash ./run.sh
3480750 Sat Dec 19 15:49:33 2026 uv run ushareiplay
3480753 Sat Dec 19 15:49:33 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3480817 Sat Dec 19 15:49:38 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
=== APPIUM STATUS ===
HTTP_CODE=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG WC ===
  1614 146896 /home/tony/github.com/forchain/logs/UShareIPlay.log
146896 2026-12-19 20:09:32.659742415 +0800
=== CHAT LOG WC ===
  257 19723 /home/tony/github.com/forchain/logs/chat.log
19723 2026-12-19 20:12:38.700206646 +0800
=== MAIN LOG HEAD ===
12-19 15:49:46 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
12-19 15:49:46 [D]__init__:31 - AppHandler.__init__ 完成: SoulHandler
12-19 15:49:46 [D]__init__:15 - SoulHandler AppHandler 初始化完成
12-19 15:49:46 [D]__init__:20 - SoulHandler.__init__ 完成
12-19 15:49:46 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
=== MAIN LOG TAIL ===
12-19 20:02:01 [I]_title_after_success:216 - Updated current title to: O Station
12-19 20:02:03 [I]update:63 - 标题更新成功: O Station
12-19 20:02:06 [I]send_message:199 - Entered message (attempt 1): 标题已更新为: O Station
12-19 20:02:10 [I]dispatch_intake:389 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: O Station
12-19 20:02:23 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-19 20:02:30 [I]ensure_chat_window_closed:53 - Chat window is open, attempting to close it
12-19 20:02:31 [D]click_element_at:145 - Clicked element at position (335, 490)
12-19 20:02:32 [D]wait_for_element_disappear:142 - Element input_box disappeared dynamically
12-19 20:02:32 [I]ensure_chat_window_closed:66 - Chat window closed successfully via click outside
12-19 20:02:32 [D]acquire:101 - [ui_lock] released: chat_backfill
12-19 20:05:21 [I]_is_old_song:365 - Skipping old song (1995-03-01 < 2000-01-01): 感情梦 陈美凤 繁华拢是梦
12-19 20:05:23 [I]skip_song:213 - Skipped 感情梦 by 陈美凤
12-19 20:05:27 [I]send_playing_message:123 - Hidden "When I'm With You - Westlife • Back Home 2007-10-29"
12-19 20:09:32 [I]send_playing_message:123 - Hidden "坐看云起时 - Jer 柳应廷 • 坐看云起时 2022-12-02"
=== ARTIFACTS ===
drwxrwxr-x 2 tony tony 4096 2026-12-19 20:12 20261219-154935-4c5b8ea5
drwxrwxr-x 2 tony tony 4096 2026-12-19 15:49 20261219-060627-94198657
drwxrwxr-x 2 tony tony 4096 2026-12-19 06:06 20261218-161526-48e41a06
...
=== #599 STATUS (artifacts/20261219-154935-4c5b8ea5/status.json, ts=20:15:14) ===
foreground_app=Soul, soul_ui_state=InChatReady,
anchors=["message_content","input_box_entry"],
pipeline={ui_lock:"unlocked", queue_size:0},
business={party_id_current:"FM15321640", party_id_target:"FM15321640", timers_running:true, playback_info_summary:null}
=== CONFIG YAML ===
715:appium:
719:  http_timeout: 90
=== CONFIG LOCAL ===
1  soul:
6    default_party_id: "FM15321640"
7    party_restart_minutes: 60
（无 http_timeout / recovery_delay 覆盖；其余配置未动）
=== ROOM STATE ===
{"expected_party_id": null}   27 2026-12-19 10:16:09.123139980 +0800
```

- 注：`logs/status.json` 不存在；`status.json` 位于 `artifacts/<run>/status.json`（本轮为 `artifacts/20261219-154935-4c5b8ea5/status.json`）。
- 快照 1 时 artifacts 目录 `20261219-154935-4c5b8ea5/` 含 `events.jsonl`（4,676,158 B / 21,020 行，mtime 20:15）与 `status.json`；#598 目录 `20261219-060627-94198657/` 为上一段（events 12,021,496 B，mtime 15:49）。

### 2.2 复检快照（远端 `2026-12-19 20:40:11 CST`，距首轮 27m17s，`/tmp/run60_snap2.out`）

```text
=== TS ===
2026-12-19 20:40:11 CST
=== HEAD / GIT STATUS ===
bddcb926a15d65c4f91f8a49c2805273e134d94a  (main)
 M appium.sh / ?? 200 / ?? 260 / ?? 300   （与快照 1 完全一致）
=== PROCESSES ===
2880692/2880695  Thu Dec 17 22:08:50 2026  appium（未变）
3480724/3480750/3480753  Sat Dec 19 15:49:33 2026  SharePlay（未变）
3480817  Sat Dec 19 15:49:38 2026  adb uiautomator2（未变）
=== APPIUM STATUS / ADB ===
HTTP 200, ready:true, v2.13.1；emulator-5554 device；goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG ===
  1685 153343 UShareIPlay.log   mtime 2026-12-19 20:40:09  （较快照 1：+71 行、+6447 B）
  tail：... 20:40:05 Hidden "电灯胆 - 邓丽欣 ..."
        20:40:06 [D] acquire:95 - [ui_lock] acquired: chat_backfill
        20:40:08 [D] _scan_missed_history:640 - last_chat=【soul星铲铲记】恭喜小娜刮1张银铲铲卡片铲出价值77541soul币价值奖励...
        20:40:09 [D] wait_for_element_clickable:111 - Found clickable element: message_list
=== CHAT LOG ===
  283 21648 chat.log   mtime 2026-12-19 20:40:03  （较快照 1：+26 行、+1925 B）
=== STATUS NOW（20:41:26，probe4 只读读取） ===
foreground_app=Soul, soul_ui_state=InChatReady, anchors=["message_content","input_box_entry"],
pipeline={ui_lock:"unlocked", queue_size:0}, business={party_id_current/target:"FM15321640", timers_running:true}
```

### 2.3 复检增量（20:12:55→20:40:10）与 `state.ready` 观测

- 主日志增量 n=67（D=24 / I=42 / C=1），**W=0 / E=0 / TB=0**；`gaps>300s`=0；唯一 C 为 20:22:10 `User left: Souffle`。
- events 增量 n=1446（全 INFO）：`state.snapshot` 482、`state.ready` 482、`automation.post_party_create.signal` 482；`NON_INFO=0`；anchors 分布 482 条全为 `[message_content, input_box_entry]`；`state.ready` 在 20:19:43→20:22:10 有 1 段 147s 无 snapshot/ready（落在复检窗口外，时段内主日志无 W/E；同日 20:21:53 `seat_expansion` 释放、20:22:10 `refresh_online_users` 释放，属工作期占用），其余连续。
- 复检窗口无新 W/E/TB、无 reinit、无服务重启；主日志/chat.log/events 持续推进。

### 2.4 #599 段 `state.ready` 与 `state.snapshot` 证据（首轮快照终点 20:12:54）

- `events.jsonl`（#599，15:49:36–20:12:53）：total 20,903 条（全 INFO）；`state.snapshot`=7,055，`state.ready`=6,871，`automation.post_party_create.signal`=6,871；`message.dispatch.suppressed`=26；commands 14/14/14；`message.dispatch.screen`=12；`queue.drain.start/end`=11/11；`app.start`=1、`driver.init.start/ok`=1；`command.retry`=1；`driver.reinit.*`/`driver.request_timeout`/`recovery.*`=0；`NON_INFO`=0。
- `state.ready` 间隔（#599 至快照）：n=6,871，first 15:50:50，last 20:12:53；**max gap = 304s（16:46:32→16:51:36）**；>30s 19 段，>90s **1 段**（304s）；另有恰 90s 段 19:00:18→19:01:48。其余 >30s 段均为 16:00/17:00/18:00/19:00/20:00 Timer 工作期、用户进入自动邀请（16:15、16:30、16:58、17:20、17:25、17:54、18:42、20:00 等）或 `chat_backfill` 收尾。
- `state.snapshot` anchors 分布：`[message_content,input_box_entry]` 6,871；`[input_box_entry]` 182；`[]` 2；缺 `message_content` 的连续 run 共 4 段，**唯一 ≥5s 的 run：16:46:34→16:51:28（294s，anchors=`['input_box_entry']`，ui_lock=none）**；其余 3 段为状态切换瞬间（<5s）。
- **16:46 空窗时间线（只读证据）**：
  - 16:45:47/16:45:56/16:46:08：chat.log 三条 [I] 礼物公告（Outlier→🍪【Say hi】、Outlier→蛋蛋【甜粉之翼】、Outlier→Tate【甜粉之翼】；均非房主受礼，主日志无 `Gift received`/`handle_gift_receive`）。
  - 16:45:57–16:46:08 `chat_backfill` #1（`_scan_missed_history last_chat=souler[Outlier]送给🍪`；send_message("") 打开 input_box → `ensure_chat_window_closed` 16:46:08 点击关闭成功 → release）。
  - 16:46:11–16:46:16 `chat_backfill` #2（`last_chat=...送给蛋蛋`；input_box 16:46:15 打开 → 16:46:16 关闭成功 → release）。
  - 16:46:26/28/30/32 `state.ready` 正常（anchors 两者齐全）；**16:46:34 起 `state.snapshot` 骤降为仅 `["input_box_entry"]`**；主日志 16:46:16–16:51:30 静默；`ui_lock` 空闲；无 `driver.*`/`recovery.*` 事件；snapshots 每 ~2s 持续（190 条 in 16:46:16–16:51:36）。
  - 16:51:29 chat.log 新入站 `【soul星铲铲记】恭喜╰°爱绵绵づ...` → 16:51:30 `acquire: chat_backfill`（`last_chat=...送给Tate`）→ 16:51:34 `input_box_entry` → 16:51:35 `Chat window is open, attempting to close it` → 16:51:36 `Chat window closed successfully via click outside` / release → 16:51:36 `state.ready` 恢复（gap 304s）。
  - 分类：**非驱动读停滞、非 `ui_lock` 工作期占用**；是 `InUnknownPage` 类非兼容/非就绪 UI 状态（仅 `input_box_entry`），与 run59 P2-3 的 15:02–15:08（380s）同现象类别，但此次发生在礼物公告 + `chat_backfill` 关闭聊天窗之后而非标题消息之后。
- 标题/主题消息后的就绪性（#599 验证）：标题更新消息 16:01:45、17:01:58、18:03:13、19:10:33、20:02:06；topic 消息 16:00:35、17:00:48、18:02:01、19:01:47、20:00:51；每次之后均无 >30s `state.ready` gap（16:00:35→16:00:36、17:00:48→17:00:49、18:02:01→18:02:02、19:01:47→19:01:48、20:00:51→20:00:53 即恢复）。#599 的 `ensure_chat_window_closed` 在标题/主题路径生效；16:46 空窗为另一路径。

### 2.5 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `12-19 10:16:09`）；#599 启动标记 `15:49:46 Loaded 33 timers / Timer manager started`、`15:49:47 Room ID updated: None -> FM15321640 / Room verified at startup`；快照 1 status `party_id_current/target=FM15321640`。
- **Timer**：快照 1/2 status `timers_running: true`；#599 段 6 次 `Triggering timer`：16:00:02 `radio_16`、17:00:01 `radio_17`、18:00:00 `keyword_18`、19:00:02 `keyword_19` + `theme_home`、20:00:01 `fav_20`；对应命令最终全 success（19:00 `/playlist 古典 官方` 首试 stale W，`command.retry` 后 19:01:33 成功）。
- **配置**：`config.yaml` `715:appium:`、`719:http_timeout: 90`；`config.local.yaml` 无 `http_timeout`/`recovery_delay` 覆盖；`room_owner: "Joyer"`、`default_party_id: "FM15321640"`。
- **远端 dirty worktree / 遗留物**：` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 快照 1/2 未动；`logs/160` 等遗留物未动。

### 2.6 快照对比与心跳

| 项 | 快照 1（20:12:54） | 快照 2（20:40:11，+27m17s） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `bddcb926a15d65c4f91f8a49c2805273e134d94a` / `main`，tag `v0.349.2` | 同 | 【已证实】未变（仍为 #599） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3480724`/`3480750`/`3480753`（15:49:33 起） | 同 | 【已证实】连续运行 4h23m→4h51m，未重启 |
| 主日志行数/字节/mtime | 1614 行 / 146896 B / 20:09:32 | **1685 行 / 153343 B / 20:40:09（+71 行、+6447 B）** | 【已证实】持续推进 |
| chat.log | 257 行 / 19723 B / 20:12:38 | **283 行 / 21648 B / 20:40:03（+26 行）** | 【已证实】正常新增 |
| 停机/暂停 marker | `Application stopped`=0；#599 `paused`=0 | 同 | 【已证实】无停机/暂停 |
| W/E/TB（#599 全段累计） | W=11 / E=1 / C=18 / TB=0 | 复检增量（20:12:55–20:40:10）W=0 / E=0 / TB=0 | 【已证实】复检无新增 |
| events 活性 | #599 events 20,903（至 20:12:53 截止）；status 20:15:14 InChatReady | events 至 20:40:01（ready 末条 20:40:01），status 20:41:26 InChatReady；复检增量 1446 条全 INFO | 【已证实】事件循环持续；16:46 空窗已恢复且未复发 |
| 时间间隔 | — | 27m17s（1637s，≥5 分钟要求满足） | 【已证实】 |

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 快照 1/2 Appium HTTP 200/ready、adb 双设备在线、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0；任务书 §3 的停机判定不成立。
- 未执行 `./appium.sh`、`./run.sh`、kill/restart；未向 `w1:p1`/`w1:pB` 注入任何内容；未投递任何 `/` 或 `:` 机器人命令。
- 16:46:32→16:51:36 的 304s `state.ready` 非就绪空窗未人工干预，由 16:51:29 新入站系统消息触发的 `chat_backfill` 自行关闭聊天窗后恢复（16:51:36）。

---

## 4. 本轮执行过的远端命令（均只读；全部注入仅发往 `w1:pA`）

```text
# 面板核对与提示符确认
herdr --machine ushare-play-103 machine list / pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 12

# 快照 1 上传/执行/回读
herdr … pane run w1:pA "echo <b64 run60_snap.sh> | base64 -d > /tmp/run60_snap.sh && bash /tmp/run60_snap.sh > /tmp/run60_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run60_snap1.done"
herdr … pane run w1:pA "cat /tmp/run60_snap1.out"；herdr … pane run w1:pA "sed -n '1,95p' /tmp/run60_snap1.out"
herdr … pane read w1:pA --source recent-unwrapped --lines 120/140

# 探针 run60_probe.sh（文件映射/聊天文件/artifacts/status/启动 markers）上传/执行/回读
herdr … pane run w1:pA "echo <b64 run60_probe.sh> | base64 -d > /tmp/run60_probe.sh && bash /tmp/run60_probe.sh > /tmp/run60_probe.out 2>&1 && echo DONE_P > /tmp/run60_probe.done"
herdr … pane run w1:pA "cat /tmp/run60_probe.out"

# 主分析器 run60_an.py（1317 行输出；三段窗口统计/签名聚类/gaps/events/ready/anchors/chat/lock）上传/执行/分节回读
herdr … pane run w1:pA "echo <b64 run60_an.py> | base64 -d > /tmp/run60_an.py && python3 /tmp/run60_an.py > /tmp/run60_an.out 2>&1 && echo DONE_AN > /tmp/run60_an.done"
herdr … pane run w1:pA "wc -l /tmp/run60_an.out && grep -n '^=== SECTION' /tmp/run60_an.out"
herdr … pane run w1:pA "sed -n '1,116p' ... / '116,346p' / '346,606p' / '606,857p' / '857,1016p' / '1016,1136p' / '1136,1317p' / '116,145p' /tmp/run60_an.out"

# 专项探针 run60_probe2.py（16:46–16:52 与 17:21–17:23 主/chat/events 上下文、命令列表、command.retry、status）上传/执行/回读
herdr … pane run w1:pA "echo <b64 run60_probe2.py> | base64 -d > /tmp/run60_probe2.py && python3 /tmp/run60_probe2.py > /tmp/run60_probe2.out 2>&1 && echo DONE_P2 > /tmp/run60_probe2.done"
herdr … pane run w1:pA "wc -l /tmp/run60_probe2.out && grep -n '^===' /tmp/run60_probe2.out"
herdr … pane run w1:pA "sed -n '1,60p' ... / '301,350p' / '51,163p' / '163,240p' /tmp/run60_probe2.out"

# 专项探针 run60_probe3.py（#598 10:24/15:23/15:38/17:02 上下文、#599 16:15/17:00/17:21/19:00 上下文、#596 markers）上传/执行/回读
herdr … pane run w1:pA "echo <b64 run60_probe3.py> | base64 -d > /tmp/run60_probe3.py && python3 /tmp/run60_probe3.py > /tmp/run60_probe3.out 2>&1 && echo DONE_P3 > /tmp/run60_probe3.done"
herdr … pane run w1:pA "wc -l /tmp/run60_probe3.out && grep -n '^===' /tmp/run60_probe3.out"
herdr … pane run w1:pA "sed -n '1,75p' ... / '76,198p' / '198,357p' /tmp/run60_probe3.out"

# 复检快照 2 执行/回读
herdr … pane run w1:pA "bash /tmp/run60_snap.sh > /tmp/run60_snap2.out 2>&1 && echo DONE_SNAP2 > /tmp/run60_snap2.done"
herdr … pane run w1:pA "sed -n '1,100p' ... / '100,170p' /tmp/run60_snap2.out"

# 复检增量 run60_probe4.py 与命令失败统计 run60_probe5.py 上传/执行/回读
herdr … pane run w1:pA "echo <b64 run60_probe4.py> | base64 -d > /tmp/run60_probe4.py && python3 /tmp/run60_probe4.py > /tmp/run60_probe4.out 2>&1 && echo DONE_P4 > /tmp/run60_probe4.done"
herdr … pane run w1:pA "cat /tmp/run60_probe4.out"
herdr … pane run w1:pA "echo <b64 run60_probe5.py> | base64 -d > /tmp/run60_probe5.py && python3 /tmp/run60_probe5.py > /tmp/run60_probe5.out 2>&1 && echo DONE_P5 > /tmp/run60_probe5.done"
herdr … pane run w1:pA "cat /tmp/run60_probe5.out"；herdr … pane run w1:pA "head -2 /tmp/run60_probe5.out"
herdr … pane run w1:pA "sed -n '/^12-19 20:19:30/,/^12-19 20:22:20/p' /home/tony/github.com/forchain/logs/UShareIPlay.log"（空输出）
```

- 本地只读：`git fetch`、`git log/status/tag`、读取 run59 两份报告与 #599 diff/相关源码（`event_manager.py`、`soul_handler.py`、`message_manager.py`、`use_cases.py`、`online_drawer_driver.py`、`admin.py`、`runtime_services.py`、`runtime_loop.py`、`runtime_services.py` 等）、`gh auth status`、`gh issue list` 查询（20:11:45 与 20:40:10 CST，均空/`[]`，见 patrol §4）。
- 远端 `/tmp` 本轮新增只读辅助文件：`run60_snap.sh`、`run60_snap1.out`/`.done`、`run60_snap2.out`/`.done`、`run60_probe.sh`、`run60_probe.out`/`.done`、`run60_an.py`、`run60_an.out`/`.done`、`run60_probe2.py`、`run60_probe2.out`/`.done`、`run60_probe3.py`、`run60_probe3.out`/`.done`、`run60_probe4.py`、`run60_probe4.out`/`.done`、`run60_probe5.py`、`run60_probe5.out`/`.done`；未删除或覆盖任何历史 `/tmp/run5x_*` 文件；未执行 ssh/scp/rsync/attach/focus/server stop。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 PIDs/HEAD/status 不变、Appium 200、adb 双设备、主日志持续推进（1614→1685 行） | 【已证实】 | `/tmp/run60_snap1.out`、`/tmp/run60_snap2.out`；#599 段 W/E/TB 计数复检无新增（W=11/E=1/TB=0）。 |
| 无停机、无 `Application stopped`、无人工恢复 | 【已证实】 | PIDs/HEAD 未变；`Application stopped`=0；#599 `paused`=0；两次快照一致；未执行 `./appium.sh`/`./run.sh`/kill。 |
| #599 全段约 4h23m 零 `driver.reinit`、零 `driver.request_timeout`、零 recovery 失败事件 | 【已证实】 | `events.jsonl`（#599）reinit.start/ok/error=0、`recovery.*`=0、`driver.request_timeout`=0；`NON_INFO`=0；#598 全段 0（run59 已记录）。 |
| #599 `state.ready` 最大 gap 304s（16:46:32→16:51:36；>90s 1 段）；anchors 仅 `["input_box_entry"]` 294s | 【已证实】 | 182 条 snapshot 记录；`ui_lock=none`、`state.snapshot` 持续、无 driver 事件；由 16:51:29 新入站消息 → `chat_backfill` 16:51:30–36 关闭聊天窗恢复；见 §2.3。 |
| 标题/主题消息后无 >30s 非就绪空窗（#599 P2-3 路径验证） | 【已证实】 | 5 次标题消息 + 5 次 topic 消息后至下一次 ready 均 <2s；`ensure_chat_window_closed` 日志无提前返回。 |
| #599 段唯一 E：17:22:40 `manage_admin` Failed to click user element: Joyer | 【已证实（日志/事件）】+【推断（UI 卡未弹出原因）】 | `command.result success=false`；伴随 sender_nickname 5s 超时 W、资料卡未出现 W、`react_to_page` press_back ×2；见 patrol §3.13。 |
| 19:00 playlist 首试 stale（W×3 + Appium Stacktrace）经 `command.retry` 成功 | 【已证实】 | 19:00:49 `command.retry` 1 → 19:01:33 `/playlist` result success、`Playback started`、topic 更新成功；非 Traceback 记录。 |
| #599 P2-1 礼物重排回声修复复验 | 【未验证（无样本）】 | #599 段 `Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0、感谢=0；chat.log 5 条非房主受礼 [I] 礼物公告；无 `to room_owner` 礼物。 |
| #599 P2-2 stale click WARNING 复验 | 【未验证（无样本）】 | #599 无 notice/click_at_until 触发；`Element went stale before click; skip this click attempt`=0；`click_element_at` E/TB=0；`Notice set successfully`=0。 |
| #598 有界超时（90s）/退避/结构化 ctx 的实际运行触发 | 【未验证（无样本）】 | #599 约 4h23m、#598 约 9h41m 累计仍 0 次 `driver.request_timeout`/reinit/recovery；`config.yaml:719 http_timeout: 90`、`config.local.yaml` 无覆盖。 |
| Timer 随部署重启恢复运行（true）；16–20 点整点全部触发并成功 | 【已证实】 | `Triggering timer` #599 6 次（16:00 radio_16、17:00 radio_17、18:00 keyword_18、19:00 keyword_19+theme_home、20:00 fav_20）；`command.result` 最终全 success。 |
| `topic` 更新限频重试（本轮） | 【已证实：本轮无新重试；常规更新成功】 | #599 `Update topic too frequently`=0、`Failed to update topic`=0；5 次 `Attempting to update topic` 全成功；24h 内 run59 10:18–10:25 历史重试成功仍在窗口。 |
| #592/#593 锁平衡 | 【已证实（状态平衡）】 | #599 `[ui_lock]` 73/73；`chat_backfill` 19/19；`scan_missed_history` 19；`LOCK_W_E`=10；`TB_IN_LOCK`=0；B 70/70、19/19、10、0；24h 356/356、103/103、46、1（#597 历史）。 |
| #596 markers / run54 #1 `AlreadyRoomAdmin` | 【未验证（无样本）】 | 主+chat markers 全 0；`AlreadyRoomAdmin`/`你已经是管理员` 0；`expand_and_find_desks` 0、`close_profile_card` W 0。 |
| 16:46:34 的非就绪触发根因（16:46:16 chat_backfill 关闭成功后 18s 进入仅 input_box_entry） | 【推断，未验证】 | 主日志无动作、无锁、无 driver 事件；推测为礼物动画/浮层或 Soul 页面切换遮挡 `message_content`，因无当时截图/page_source 无法确证；需下一轮/修复节点核查。 |
| 24h 历史项（#597 reinit×3、#597 00:13:01 seat TB、#598 12:02:34 stale TB、#598 15:02 380s、#598 10:27 礼物重复、10:18 topic 重试等） | 【已证实（历史记录，本轮无新发）】 | 见 patrol §3.7/§6.1。 |
| 脚本化真机 AC-E2E、#587 `:next` 新样本、#589 收礼新样本、#596 自动接受邀请 | 【未验证/未做】 | 本阶段只读，未投递任何机器人命令，未触发人工动作。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或进程**：未执行 `./appium.sh`、`./run.sh`、kill/restart（服务健康，无恢复触发）。
- **未改远端源码/配置**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160`、旧 chat 日志。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未做人工触发/验证动作（未触发 `/radio radar`、未点礼物、未测 `:next`、未改房间）。
- **未做脚本化真机 AC-E2E**（#592/#593、#589、#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端；未向 `w1:p9` 注入任何内容。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run60-health-report.md` 与 `docs/patrol/run60-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`**。
