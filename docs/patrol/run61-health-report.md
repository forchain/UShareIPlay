# run61 巡检第一步：远端健康检查（服务全程健康、无停机、无人工恢复；#600 持续运行约 1h57m；观测到 2 次 driver.reinit、1 条新 Traceback、3 条 E、操作者暂停造成 1734s ready gap；复检快照 2 仍健康）

- 主控 task：`task_5c3e75504292`；dispatch：`ctx_6777583c8963`；轮次：run61（2026-12-20 00:1x–00:3x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-20 00:10:28 CST`**（`/tmp/run61_snap1.out`）。
- 复检健康快照：**远端 `2026-12-20 00:31:10 CST`**（`/tmp/run61_probe5.out` 的 `SNAP2` 段；距首轮 20m42s = 1242s）。
- 当前构建：**#600（`db32b83be6a81a5de092be3a47e3089aaafda693`，`fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试） (#600)`，tag `v0.350.2`）**；进程 2026-12-19 22:13:18 CST 启动、首条日志 22:13:34；至快照 1 连续运行约 **1h57m10s**（7030s），至快照 2 约 **2h17m52s**。
- 本地 HEAD：`fd7a0b5`（`docs: 归档 run60 巡检报告`）；`git fetch` 后 `origin/main` = `fd7a0b562a572739b143ec2e51b9883e0f8eee4c`；工作区仅未跟踪 `.commandcode/`（未提交）。远端 HEAD `db32b83` 落后 1 个 docs 归档提交，属 run60 归档后才 push 的既定行为，不作改动。
- 关联报告：[run61-patrol-report.md](./run61-patrol-report.md)。
- **重要发现（本轮）**：
  1. **进程/Appium/adb 全程健康、无停机、无人工恢复**：HEAD、PIDs、Appium 200/ready、adb 双设备、`git status --short` 在快照 1/2 一致；`Application stopped`=0；`logger 设置完成` 仅 22:13:34 启动 ×2（#600 无运行期重启用）；`timers_running: true`；`party_id_current/target=FM15321640`；`soul_ui_state=InChatReady`，anchors `["message_content","input_box_entry"]`，`ui_lock: unlocked`，`queue_size: 0`。
  2. **#600 段（22:13:18→00:10:28）出现 2 次 driver.reinit（不是 0）**，均为 INFO 成功恢复、`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 均 0：① `22:39:55→22:40:14` `trigger_method=switch_to_app, op=write, blocked_seconds=0.048, attempt_index=1, duration_ms=19288`（`recovery.reinitialized ... retry:false, blocked_s:0.048`），同秒操作者 `!stop` resume + Chainer `/recommend off`，命令结果 `success:false error=Failed to switch to Soul app`；② `23:10:03→23:10:16` `trigger_method=get_page_source, op=read, blocked_seconds=0.02, attempt_index=1, duration_ms=12546`（`retry:true, blocked_s:0.02`），同秒操作者 `!stop` resume（并 `_skip_expired_repeat_timers` 跳过 3 个过期 timer 后重排到次日）。ctx 字段齐全，`blocked_s ≤ 90s`。
  3. **#600 P2-A（非就绪房间自愈）无合格触发样本**：`Soul room page missing message_content anchor` / `Recovered Soul ready page from non-ready` / `Non-ready Soul page still missing` 三个 #600 新日志 marker 全部 **0**。#600 段唯一 ≥20s 缺 `message_content` 的 snapshot run 为 **22:34:01→22:34:46（45s，4 条 `['input_box_entry']` + 2 条 `[]`）**，落在 `seat_auto_invite:石碘`（22:33:56–22:35:02，占 ui_lock）+ 席板展开/chat_backfill/在线刷新工作期内，main log 22:34:00/22:34:46 明确 `No events triggered, but UI is busy (ui_lock locked). Skip auto press_back.`；不是真读停滞，也不是 P2-A 漏触发。另 22:41:39→22:41:46 7s 为 `[]` 切换瞬态。
  4. **#600 P2-B（/admin 资料卡重试）成功路径已验证**：22:35:31 Command `admin /admin 1` by Chainer → 22:35:54 抽屉打开 → 22:36:03 `sender_nickname` 找到/`Clicked user element for Chainer` → 22:36:06 `command.result success:true`（`Invited Chainer as administrator`）+ `dismiss_admin_confirm` + `close_profile_card`；`重新定位并重试一次`=0、`资料卡没有出现`=0、`未能通过 ivClose`=0、`manage_admin` E=0。随后 22:36:09 出现 1 次 `react_to_page` press_back W（非连续 2 次）。重试/关闭失败分支仍无样本（未验证）。
  5. **#600 段 W=18 / E=3 / C=56 / Traceback=1（main log）**：E/TB 为 22:40:33 `_perform_swipe:294 - Error performing swipe: Traceback ... InvalidElementStateException: Unable to perform W3C actions`（伴随 22:40:33 W `sweep:501 滑动失败，终止:message_content`，操作者 22:40:28 刚 `!stop` 暂停；chat_backfill 正常释放）、22:45:12 `invite_user_to_seat:1492 - 邀请 锦鲤想點 入座 3 号座位失败: StaleObjectException`（操作者 22:45:08 `!stop` 暂停后；伴随 `_toggle 收起` W×2）、23:25:03 `send_message:157 - cannot find input box entry, might be in loading`（伴随 W `input_box_entry tvChat not found within 10 seconds`；随后 press_back/collapse seat panel；W `Failed to find greet button`）。#600 无 `command.result` 在执行新指令上除 22:40:14 `/recommend off` 外无新失败；23:12:36/23:16:57/23:17:54/23:20:59 出现 4 次 W `sweep:526 达到最大滑动次数，未找到目标元素:message_content`（均在 chat_backfill 内，聊天窗随后正常关闭）。
  6. **Timer 状态**：`timers_running: true`（快照 1/2 + status 00:31:08）；#600 仅 00:00:08 触发 `notice_0`（`/notice sorry, hello, excuse me`，result success 00:00:09）与 `keyword_0`（`/playlist 官方 纯音乐`，result success 00:00:50），`Notice set successfully` 00:05:08、topic `舒缓治愈心灵的音乐` 00:01:02 成功；**22:00 未触发**（#599 于 21:31:05 被操作者 Oreo `/timer stop` → `Timer manager stopped`，22:13:34 才重启）；**23:00 未触发**（操作者 `!stop` 暂停 22:45:08–23:10:03，23:10:03 resume 时 `_skip_expired_repeat_timers` 将 `keyword_23_1`/`theme_sleep`/`timer_23` 跳过并重排到 2026-12-20 23:00）。
  7. **#599 遗留段（快照前）异常（在 24h 窗口内）**：21:00 Timer `keyword_21` → `/playlist 粤语经典｜偏偏中意广东歌` 首试与重试均因 QQ 音乐 `search_entry:com.tencent.qqmusic:id/sub_edit_text` 20s 未找到失败（`command.result success:false` 21:01:05；`command.retry` 1）；21:19 `:pack redeem`（Oreo）期间 `get_element_text` W×7（`每日0点清零` 元素 stale，命令最终 success 21:19:47）；21:11:48→21:17:41 353s `state.ready` gap 为两名用户进房 `seat_auto_invite`（最后的轻语./建筑千万的梦）+ chat_backfill 工作期；21:31:05 Oreo `/timer stop` 成功执行 `Timer manager stopped`。
  8. **#599 遗留 & #600 首段状态良**：`UShareIPlay.log` 在 22:12:29 轮转为 `UShareIPlay_2026-12-19_22-12-29.log`（#599 全段 15:49:46–22:12:29，n=2517）；#600 `UShareIPlay.log` 22:13:34 起；#600 artifacts 为 `artifacts/20261219-221321-d292ee55/`（events 4,630 行 / 1,033,030 B @约 00:12；status 00:12:13 InChatReady），#599 为 `artifacts/20261219-154935-4c5b8ea5/`（events 25,392 行 / 5,648,997 B）。
  9. **issue 巡检**：本地 2026-12-20 00:10:08 CST 执行两条 `gh issue list` 均为 `[]` → **无 open issue**（原始输出见 patrol §4）。
  10. **修复链判定：A（进入修复链）**，依据：当前构建 #600 内新发 Traceback（22:40:33 `_perform_swipe` InvalidElementStateException）+ 3 条 E 级功能失败（22:45:12 invite StaleObjectException、23:25:03 send_message:157、22:40:33 同 TB）+ 2 次 driver.reinit 复发（含 22:40:14 `/recommend off` 的 `Failed to switch to Soul app` 失败）；另有 24h 内 #599 段 21:00 Timer playlist 双次失败、`sweep` 达到最大滑动次数在 #600 8 分钟内 4 次复发。详见 [run61-patrol-report.md](./run61-patrol-report.md) §7。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程仅 `herdr --machine ushare-play-103 pane list`、`pane read`、`pane run`；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录。 |
| 2 | 面板按 `pane list` 复核，仅向 `w1:pA` 注入只读脚本；健康时不向 Appium/服务面板注入 | **遵守（未触发恢复）**。`pane list` 实时核对：`w1:p1` `./appium.sh`、`w1:pB` `bash ./run.sh`、`w1:pA` 仓库 shell；所有脚本/命令均只发往 `w1:pA`；未向 `w1:p1`/`w1:pB`/`w1:p9`/`w1:p5`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1` 注入。注入前 `pane read w1:pA` 确认停在 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*?) $` 提示符。 |
| 3 | 长脚本 base64 上传到 `/tmp/run61_*` 再执行；多命令写成脚本避免 `;` 转义坑 | **遵守**。上传/执行 `run61_snap.sh`、`run61_probe.sh`、`run61_probe2.sh`、`run61_probe3.sh`、`run61_probe4.py`、`run61_probe5.sh`、`run61_probe6.py`、`run61_an.py`、`run61_ev.py`、`run61_chat.py`；输出全部落 `/tmp/run61_*.out`；无内联分号多命令。 |
| 4 | 健康时不重启任何服务、不 kill、不向机器人投递命令 | **遵守（未触发恢复）**。进程/Appium/adb 健康；未执行 `./appium.sh`、`./run.sh`、kill/restart；未向机器人投递任何 `/` 或 `:` 命令（日志中 Chainer/Oreo 的 `/timer stop`、`!stop`、`/admin 1` 等均为既有操作者行为，非本轮注入）。 |
| 5 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp/run5x_*` | **遵守**。快照 1/2 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未 checkout/commit/清理；`logs/160`、`data/room_state.json`、`config.local.yaml` 仅只读；未删除/覆盖 `/tmp/run5x_*`，只新增 `/tmp/run61_*`。 |
| 6 | 不改产品代码；只新增 `docs/patrol/run61-*.md`；不要 `git add`/`commit`/`push` | **遵守**。仅写出 `docs/patrol/run61-health-report.md` 与 `docs/patrol/run61-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 7 | 不制造动作：健康就不重启、不拉代码、不合并、不部署 | **遵守**。远端 HEAD 保持 `db32b83`；未拉代码/合并/部署/重启；本地仅 `git fetch`、`git show`、读取报告等只读操作。 |
| 8 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未投递）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（00:10:28 CST） | **进程/服务健康；HEAD `db32b83b`；main log 2000 行 / 168376 B / mtime 00:07:58；chat 213 行 / 17536 B / mtime 00:09:08** | Appium HTTP 200 `ready:true` v2.13.1（PID 2880692/2880695，Dec 17 22:08:50）；adb 双设备 `device`；SharePlay PIDs `3562736/3562764/3562768`（Dec 19 22:13:18–19）；adb uiautomator2 PID `3573905`（23:10:09）；`git status` 恒为 ` M appium.sh`、`?? 200/260/300`；status 00:12:13 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`。 |
| 复检快照 2（00:31:10 CST，间隔 20m42s=1242s） | **进程未重启；日志持续推进；状态仍健康** | PIDs/HEAD/Appium/adb/git status 均未变；main log **2224 行 / 188552 B / mtime 00:31:10（+224 行、+20176 B）**；chat **251 行 / 20646 B / mtime 00:30:07（+38 行、+3110 B）**；status 00:31:08 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`；tail 00:31:07 skip old song / 00:31:10 `Hidden ...`。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200/ready、adb 双设备、`Application stopped`=0；任务书 §3 停机判定不成立；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 当前构建 | **#600（`db32b83b`，tag `v0.350.2`）** 自 22:13:18 启动；至快照 1 约 1h57m，至快照 2 约 2h18m | 首日志 22:13:34 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`；运行期无 `logger 设置完成` 新增。 |
| 日志文件↔构建映射 | **#597 = `UShareIPlay_2026-12-19_06-05-46.log`（12-18 16:15:37–12-19 06:05:46）；#598 = `...15-47-29.log`（06:06:37–15:47:29）；#599 = `...22-12-29.log`（15:49:46–22:12:29）；#600 = `UShareIPlay.log`（22:13:34→）** | 各文件首末时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 标记核对；#599 于 22:12:29 轮转（旧 `UShareIPlay.log` 归档），#600 于 22:13:34 首日志。 |
| 驱动重初始化 | **#600 段 2 次 reinit（不是 0）**；recovery 失败 0；`driver.request_timeout`=0；ctx 字段齐全；`blocked_s` 0.048 / 0.02 | ① 22:39:55→22:40:14 `switch_to_app/write`，`duration_ms=19288`；`/recommend off` 失败 `Failed to switch to Soul app`；② 23:10:03→23:10:16 `get_page_source/read`，`duration_ms=12546`；均因操作者 `!stop` resume 后首次操作；`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed`=0。 |
| `state.ready` 间隔（#600） | **最大 gap 1734s（22:44:20→23:13:14，含操作者 `!stop` 暂停 22:45:08–23:10:03）；>90s 7 段**；无持续非就绪 UI 空窗 | >90s：1734s、288s（22:35:30→22:40:18，`/admin`+暂停+reinit）、261s、152s、150s、147s、92s（22:33:58→22:35:30 `seat_auto_invite` 工作期）；anchors 仅 `['input_box_entry']` 的 ≥20s run 仅 22:34:01→22:34:46 45s（ui_lock 忙），无 304s 型非就绪空窗。 |
| 段 B（22:16:51→00:10:28）W/E | **W=18 / E=3 / C=56 / TB=1** | 3 条 E：22:40:33 `_perform_swipe` (TB)、22:45:12 `invite_user_to_seat` StaleObjectException、23:25:03 `send_message:157` 找不到 input_box_entry；18 W 见 patrol §2.2/§3.11。 |
| 当前房间/业务状态 | **自有房 FM15321640 稳定；Timer 运行态** | `data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime 12-19 10:16:09）；status `party_id_current/target=FM15321640`、`timers_running:true`；#600 的 00:00 Timer（`notice_0` `/notice ...` + `keyword_0` `/playlist 官方 纯音乐`）均 success；22:00/23:00 分别因 21:31 操作者停 Timer 与 22:45–23:10 操作者 `!stop` 暂停而缺失（非漏触发故障）。 |
| #600 P2 修复复验 | **P2-A：无合格样本（未验证）；P2-B：成功路径验证通过（22:35:31 `/admin 1` success；无重试/无 E），重试/关闭失败分支仍无样本（未验证）** | P2-A 新日志 marker 各 0；唯一 45s 无 message_content run 为 `seat_auto_invite` 占锁工作期；P2-B `Clicked user element for Chainer`、`command.result success:true` 22:36:06，`close_profile_card` 22:36:06；`未能通过 ivClose` 0、`重新定位并重试` 0。 |
| 24h 风险评估 | **A 段 W=77 / E=9 / C=134 / TB=3；#600 段新 TB + 3 E + 2 reinit；#599 段 21:00 Timer playlist 双试失败、21:19 pack stale W×7** | 详见 patrol §2/§3/§7。判定 **A**（进入修复链）。 |
| issue 巡检 | **无 open issue** | 2026-12-20 00:10:08 CST 两条查询均 `[]`，原始输出见 patrol §4。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-20 00:10 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是** |
| `w1:pA` | shell（仓库根；本轮全部只读脚本与探针在此执行） | 同上 | 否 |
| `w1:p9` | shell（仓库根；**未注入/未触碰**） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log` | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password` | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

- 所有脚本/分析/探针均在 `w1:pA` 执行；未触碰其他面板内容，未向 `w1:p1`/`w1:pB` 注入任何命令。

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-20 00:10:28 CST`，`/tmp/run61_snap1.out`）

```text
=== TS ===
2026-12-20 00:10:28 CST
=== HEAD ===
db32b83be6a81a5de092be3a47e3089aaafda693
main
db32b83b fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试） (#600)
v0.350.2
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
 331827 Thu Dec 10 16:20:34 2026 io.appium.settings
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3562736 Sat Dec 19 22:13:18 2026 bash ./run.sh
3562764 Sat Dec 19 22:13:19 2026 uv run ushareiplay
3562768 Sat Dec 19 22:13:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3573905 Sat Dec 19 23:10:09 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
=== APPIUM STATUS ===
HTTP_CODE=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG WC ===
  2000 168376 /home/tony/github.com/forchain/logs/UShareIPlay.log
168376 2026-12-20 00:07:58.706707042 +0800
=== CHAT LOG WC ===
  213 17536 /home/tony/github.com/forchain/logs/chat.log
17536 2026-12-20 00:09:08.952348560 +0800
=== MAIN LOG HEAD ===
12-19 22:13:34 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
12-19 22:13:34 [D]__init__:31 - AppHandler.__init__ 完成: SoulHandler
12-19 22:13:34 [D]__init__:15 - SoulHandler AppHandler 初始化完成
12-19 22:13:34 [D]__init__:20 - SoulHandler.__init__ 完成
12-19 22:13:34 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
12-19 22:13:34 [D]__init__:31 - AppHandler.__init__ 完成: QQMusicHandler
12-19 22:13:34 [I]wire_services:517 - 创建 manager 实例...
12-19 22:13:34 [I]wire_services:816 - 初始化命令解析器...
=== MAIN LOG TAIL (00:10:28 时点近旁) ===
12-20 00:07:53 [I]expand_rescan_and_collapse:761 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 专注人数背离展开重扫, 专注人数: 5):
12-20 00:07:54 [I]collapse:370 - Collapsed seat panel
12-20 00:07:54 [D]acquire:101 - [ui_lock] released: seat_expansion
12-20 00:07:54 [D]acquire:95 - [ui_lock] acquired: event:refresh_online_users
12-20 00:07:55 [I]drawer_session:645 - [online_drawer] state:scrape_online_users 已打开在线用户抽屉
12-20 00:07:57 [I]_collect_online_user_names:95 - Detected no_more_data, stop scrolling online users.
12-20 00:07:58 [D]wait_for_element_disappear:142 - Element online_users_close disappeared dynamically
12-20 00:07:58 [I]_ensure_closed:734 - [online_drawer] 在线用户抽屉已关闭
12-20 00:07:58 [C]update_online_users:234 - User left: 𝓐𝓾𝓻𝓸𝓻𝓪✨
12-20 00:07:58 [I]update_online_users:245 - Updated online users list: 4 users
12-20 00:07:58 [D]acquire:101 - [ui_lock] released: event:refresh_online_users
12-20 00:07:58 [I]user_count:114 - User count updated: 5 -> 4
=== ARTIFACTS ===
drwxrwxr-x 2 tony tony 4096 Dec 20 00:10 20261219-221321-d292ee55   (#600)
drwxrwxr-x 2 tony tony 4096 Dec 19 22:13 20261219-154935-4c5b8ea5   (#599)
drwxrwxr-x 2 tony tony 4096 Dec 19 15:49 20261219-060627-94198657   (#598)
drwxrwxr-x 2 tony tony 4096 Dec 19 06:06 20261218-161526-48e41a06   (#597)
=== #600 EVENTS/STATUS ===
events.jsonl 4,630 行 / 1,033,030 B（约 00:12 探测时；最新 status ts=2026-12-20T00:12:13+08:00）
foreground_app=Soul, soul_ui_state=InChatReady,
anchors=["message_content","input_box_entry"],
pipeline={ui_lock: "unlocked", queue_size: 0},
business={party_id_current: "FM15321640", party_id_target: "FM15321640", timers_running: true, playback_info_summary: null}
=== CONFIG ===
719:  http_timeout: 90
config.local.yaml: 无 http_timeout / recovery_delay 覆盖
=== ROOM STATE ===
27 /home/tony/github.com/forchain/UShareIPlay/data/room_state.json  2026-12-19 10:16:09
{"expected_party_id": null}
```

- 日志文件映射核对（首末记录与启动 marker）：`UShareIPlay_2026-12-19_06-05-46.log`（#597，n=3652 记录，12-18 16:15:37–12-19 06:05:46）；`UShareIPlay_2026-12-19_15-47-29.log`（#598，n=2937 记录，06:06:37–15:47:29）；`UShareIPlay_2026-12-19_22-12-29.log`（#599，n=2517 记录，15:49:46–22:12:29）；`UShareIPlay.log`（#600，22:13:34 起；分析时读到 22:18:23 附近记录 n=1806，含续行 raw line 数更多）。`wc -l` 为 raw 行数，records 数为合并续行后的记录数。
- chat 文件映射：`chat_2026-12-19_04-57-56.log`（#597，12-18 16:16:25–12-19 04:57:56）；`chat_2026-12-19_15-47-09.log`（#598，06:07:21–15:47:09）；`chat_2026-12-19_22-12-36.log`（#599，15:50:35–22:12:36）；`chat.log`（#600，22:15:07 起）。
- #599 的 `Timer manager stopped` 21:31:05 来自操作者 Oreo 的 `/timer stop` 指令（主日志有 `command:timer` → `stop:95` → `Screen message: 功能已停止 @Oreo`），不是本轮注入，也非进程停机；#600 启动时 22:13:34 `Timer manager started` 恢复正常。

### 2.2 复检健康快照（远端 `2026-12-20 00:31:10 CST`，`/tmp/run61_probe5.out` / `SNAP2`）

```text
=== SNAP2 ===
2026-12-20 00:31:10 CST
db32b83be6a81a5de092be3a47e3089aaafda693
main
 M appium.sh
?? 200
?? 260
?? 300
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
3562736 Sat Dec 19 22:13:18 2026 bash ./run.sh
3562764 Sat Dec 19 22:13:19 2026 uv run ushareiplay
3562768 Sat Dec 19 22:13:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
3573905 Sat Dec 19 23:10:09 2026 ... adb ... uiautomator2 server ...
HTTP_CODE=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
emulator-5554 device; goldens-galaxy-note9.tail70818.ts.net:5555 device
  2224 188552 /home/tony/github.com/forchain/logs/UShareIPlay.log
188552 2026-12-20 00:31:10.850315019 +0800
  251 20646 /home/tony/github.com/forchain/logs/chat.log
20646 2026-12-20 00:30:07.669365719 +0800
tail:
12-20 00:31:07 Skipping old song ... The Joy of Life Kenny G
12-20 00:31:08 Skipped The Joy of Life by Kenny G / Skipped low quality song
12-20 00:31:10 Hidden "A Dead Leaf Dance - As The Stars Fall ..."
status.json ts=2026-12-20T00:31:08+08:00:
InChatReady, anchors=["message_content","input_box_entry"],
ui_lock="unlocked", queue_size=0, timers_running=true,
party_id_current="FM15321640", party_id_target="FM15321640"
config: 719: http_timeout: 90; config.local.yaml 中 http_timeout 计数=0
```

- 复检说明：仅做健康与配置核对，不计入 patrol §2 的官方 A/B/C 统计；复检窗口内服务/进程/配置/房间状态均未变化，日志持续推进。窗口终点 `00:10:28` 之外观察到事件 `00:13:44` Outlier `/admin 1` → `00:14:08` success（`Invited Outlier as administrator`，`close_profile_card` 00:14:08）以及 00:15 以后继续 play；这些属窗口外后续观察，不计入统计。

### 2.3 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `12-19 10:16:09`）；#600 启动 22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`；status 快照 1/2 `party_id_current/target=FM15321640`。
- **Timer**：`timers_running: true`（快照 1/2 与 00:31:08 status）；#600 `Timer manager started` 22:13:34；`Timer manager stopped` #600 段 0；00:00:08 触发 `notice_0` + `keyword_0` 并最终 success；22:00 缺口（#599 21:31 `/timer stop` + 22:13 才部署新进程）；23:00 缺口（操作者 `!stop` 暂停 22:45:08–23:10:03，resume 时 backlog 重排）；#600 内 23:33:44–23:34:30 另有一次短暂 `!stop` 暂停/恢复。
- **配置**：`config.yaml:719 http_timeout: 90`；`config.local.yaml` 无 `http_timeout`/`recovery_delay` 覆盖（`http_timeout` 计数 0）；`room_owner: "Joyer"`、`default_party_id: "FM15321640"`、`party_restart_minutes: 60`。
- **远端 dirty worktree / 遗留物**：` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 快照 1/2 未动；`logs/160` 等遗留物未动；`config.local.yaml` 含敏感配置原样保留，未回显到本报告。
- **面板/进程延续性**：`w1:pB`（服务面板）focused=true 但未被本轮注入；`w1:pA` 为唯一脚本执行面板；`w1:p9` 未触碰。

### 2.4 快照对比与心跳

| 项 | 快照 1（00:10:28） | 快照 2（00:31:10，+20m42s=1242s） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `db32b83be6a81a5de092be3a47e3089aaafda693` / `main`，tag `v0.350.2` | 同 | 【已证实】未变（#600） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3562736`/`3562764`/`3562768`（22:13:18–19 起） | 同 | 【已证实】连续运行 1h57m→2h18m，未重启 |
| adb uiautomator2 进程 | PID `3573905`（23:10:09 起） | 同 | 【已证实】与 23:10:03→16 第二次 reinit 时间相邻，未再变化 |
| 主日志行数/字节/mtime | 2000 行 / 168376 B / 00:07:58 | **2224 行 / 188552 B / 00:31:10（+224 行、+20176 B）** | 【已证实】持续推进 |
| chat.log | 213 行 / 17536 B / 00:09:08 | **251 行 / 20646 B / 00:30:07（+38 行、+3110 B）** | 【已证实】正常新增 |
| 停机/暂停 marker | `Application stopped`=0；#600 `paused: True`=4（操作者 `!stop`） | 同（快照窗口内无新增停机） | 【已证实】无停机；暂停为操作者行为 |
| status / 房间 | `InChatReady`，anchors 两者，unlocked，queue 0，timers true，FM15321640 | 同（00:31:08） | 【已证实】健康、稳定 |
| 配置 | `http_timeout: 90`；config.local 无覆盖 | 同 | 【已证实】未变 |
| 时间间隔 | — | 20m42s（1242s，≥5 分钟） | 【已证实】 |

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 快照 1/2 Appium HTTP 200/ready、adb 双设备在线、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0；`logger 设置完成` 仅 22:13:34 启动 ×2；任务书 §3 停机判定不成立。
- 未执行 `./appium.sh`、`./run.sh`、kill/restart；未向 `w1:p1`/`w1:pB` 注入任何内容；未投递任何 `/` 或 `:` 机器人命令。
- 远端日志中的操作者行为（`Chainer`/`𝐎𝐫𝐞𝐨.！🍪` 的 `!stop`、`/recommend off`、`/admin 1`、`/info`、`/timer list`、`/playlist`、`/timer stop`、`:pack ...` 等）均发生在本轮巡检开始前或服务既有运行期间，非本轮制造；`Timer manager stopped` 21:31:05 为操作者指令导致，#600 启动后已自动恢复。

---

## 4. 本轮执行过的远端命令（均只读；全部注入仅发往 `w1:pA`）

```text
# 面板核对与提示符确认
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 20

# 快照 1（run61_snap.sh）base64 上传/执行/回读
herdr … pane run w1:pA "echo <b64 run61_snap.sh> | base64 -d > /tmp/run61_snap.sh && bash /tmp/run61_snap.sh > /tmp/run61_snap1.out 2>&1 && echo DONE_SNAP1 > /tmp/run61_snap1.done"
herdr … pane run w1:pA "cat /tmp/run61_snap1.out"；herdr … pane run w1:pA "sed -n '1,75p' /tmp/run61_snap1.out"；herdr … pane read w1:pA --lines 120/200/400

# 探针 1–3（run61_probe.sh / probe2.sh / probe3.sh）核对文件映射、状态、events、窗口上下文
herdr … pane run w1:pA "echo <b64 …> | base64 -d > /tmp/run61_probe*.sh && bash /tmp/run61_probe*.sh > /tmp/run61_probe*.out 2>&1 && echo DONE_* > /tmp/run61_probe*.done"
herdr … pane run w1:pA "wc -l /tmp/run61_probe*.out && grep -n '^===' /tmp/run61_probe*.out"
herdr … pane run w1:pA "sed -n '…p' /tmp/run61_probe*.out | cut -c1-…"；herdr … pane read w1:pA --source recent-unwrapped --lines …

# 主日志分析器 run61_an.py（361 行输出）上传/执行/按节回读
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run61_an.py && python3 /tmp/run61_an.py > /tmp/run61_an.out 2>&1 && echo DONE_AN > /tmp/run61_an.done"
herdr … pane run w1:pA "wc -l /tmp/run61_an.out && grep -n '^=== ' /tmp/run61_an.out"
herdr … pane run w1:pA "sed -n '1,30p' / '31,50p' / '50,80p' / '81,111p' / '112,145p' / '146,190p' / '191,200p' / '201,228p' / '229,268p' / '269,306p' / '307,338p' / '339,361p' /tmp/run61_an.out | cut -c1-…"

# 事件分析器 run61_ev.py（478 行输出）上传/执行/按节回读
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run61_ev.py && python3 /tmp/run61_ev.py > /tmp/run61_ev.out 2>&1 && echo DONE_EV > /tmp/run61_ev.done"
（首次运行 E4 报 strftime AttributeError 后修正 _ts 并重跑）
herdr … pane run w1:pA "sed -n '1,45p' / '45,75p' / '69,105p' / '99,112p' / '99,160p' / '290,348p' / '396,426p' / '457,482p' /tmp/run61_ev.out | cut -c1-…"

# 专项探针 run61_probe4.py（343 行）与 probe5.sh / probe6.py
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run61_probe4.py && python3 /tmp/run61_probe4.py > /tmp/run61_probe4.out 2>&1 && echo DONE_P4 > /tmp/run61_probe4.done"
herdr … pane run w1:pA "sed -n '1,37p' / '38,78p' / '79,92p' / '93,130p' / '131,167p' / '168,224p' / '225,263p' / '264,343p' /tmp/run61_probe4.out | cut -c1-…"
herdr … pane run w1:pA "echo <b64 run61_probe5.sh> | base64 -d > /tmp/run61_probe5.sh && bash /tmp/run61_probe5.sh > /tmp/run61_probe5.out 2>&1 && echo DONE_P5 > /tmp/run61_probe5.done"
herdr … pane run w1:pA "sed -n '1,55p' / '56,103p' /tmp/run61_probe5.out | cut -c1-…"
herdr … pane run w1:pA "echo <b64 run61_probe6.py> | base64 -d > /tmp/run61_probe6.py && python3 /tmp/run61_probe6.py > /tmp/run61_probe6.out 2>&1"
herdr … pane run w1:pA "sed -n '1,14p' /tmp/run61_probe6.out"

# chat 分析器 run61_chat.py（109 行输出）上传/执行/按节回读
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run61_chat.py && python3 /tmp/run61_chat.py > /tmp/run61_chat.out 2>&1 && echo DONE_CHAT > /tmp/run61_chat.done"
herdr … pane run w1:pA "sed -n '1,25p' / '26,60p' / '61,109p' /tmp/run61_chat.out | cut -c1-…"

# 主题更新定位与代码只读核对
herdr … pane run w1:pA "grep -n 'Attempting to update topic\|Topic updated successfully' /home/tony/github.com/forchain/logs/UShareIPlay.log"
```

- 本地只读：`git fetch`、`git log/status/rev-parse/tag`、读取 run60 报告、`git show db32b83`（#600 diff）、读取相关源码（`gesture_handler.py`、`message_manager.py`、`soul_handler.py`、`use_cases.py` 等）、`date`、`gh auth status`、`gh issue list`（2026-12-20 00:10:08 CST，均空/`[]`，见 patrol §4）。
- 远端 `/tmp` 本轮新增只读辅助文件：`run61_snap.sh`、`run61_snap1.out`/`.done`、`run61_probe.sh`/`.out`/`.done`、`run61_probe2.sh`/`.out`/`.done`、`run61_probe3.sh`/`.out`/`.done`、`run61_probe4.py`/`.out`/`.done`、`run61_probe5.sh`/`.out`/`.done`、`run61_probe6.py`/`.out`/`.done`、`run61_an.py`/`.out`/`.done`、`run61_ev.py`/`.out`/`.done`、`run61_chat.py`/`.out`/`.done`、`run61_appium_body.out`、`run61_appium2.out`；未删除或覆盖任何历史 `/tmp/run5x_*` 文件；未执行 ssh/scp/rsync/attach/focus/server stop。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 PIDs/HEAD/status 不变、Appium 200、adb 双设备、主日志持续推进（2000→2224 行、168376→188552 B） | 【已证实】 | `/tmp/run61_snap1.out`、`/tmp/run61_probe5.out`；无停机/重启。 |
| 无人工恢复 | 【已证实】 | 未执行 `./appium.sh`/`./run.sh`/kill；未投递机器人命令。 |
| #600 段 2 次 `driver.reinit`、ctx 齐全、`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed`=0、`blocked_s` 0.048/0.02 ≤90s | 【已证实】 | events #600 8 条 reinit/recovery 记录；主日志 `_on_driver_reinit` 22:40:14/23:10:16 与 `Failed to switch to Soul app` 22:40:14。 |
| #600 段 W=18 / E=3 / C=56 / TB=1；段 B 同 W/E/C/TB；A 段 W=77 / E=9 / C=134 / TB=3 | 【已证实】 | main log 分析器 `run61_an.out`；W/E/TB 明细见 patrol §2/§3.7。 |
| 22:34 45s 无 `message_content` run 为 `seat_auto_invite` 工作期（`ui_lock locked`），非 P2-A 合格样本；#600 无持续非就绪 UI 空窗 | 【已证实（日志/事件）】 | main log 22:33:56–22:35:02 `seat_auto_invite:石碘` + chat_backfill + refresh；events anchors 4×`['input_box_entry']` + 2×`[]`；0 个 P2-A marker。 |
| P2-B `/admin 1` 22:35:31→22:36:06 success；无 retry / 无 E；一次 press_back 22:36:09 | 【已证实】 | main log 22:35:53–22:36:06；events command.received/dispatch/result；`close_profile_card` 22:36:06。 |
| 22:40:33 `_perform_swipe` InvalidElementStateException Traceback、22:45:12 invite StaleObjectException、23:25:03 send_message:157 | 【已证实（日志/事件）】+【推断（由操作者 `!stop` 暂停/席板遮挡触发）】 | 见 patrol §3.11/§3.12/§7.2；暂停时刻 22:40:28/22:45:08 与报错相邻；无截图/page_source 不能完全证明。 |
| 21:00 Timer playlist 双试失败 `search_entry not found within 20 seconds`；21:19 `get_element_text` W×7（`:pack redeem`）；21:31 `/timer stop`；#599 353s ready gap 为 `seat_auto_invite` 工作期 | 【已证实】 | main log/events #599；`run61_probe4.out` P1/P4/P5/P6。 |
| 22:45:13→23:10:03 1490s main log gap 与 22:44:20→23:13:14 1734s ready gap 为操作者 `!stop` 暂停（22:45:08–23:10:03） | 【已证实】 | `_console_input:173 - !stop`/`toggle_paused:324 - paused: True` 22:45:08、`paused: False` 23:10:03；期间无 `Application stopped`。 |
| 22:00/23:00 整点 Timer 未触发的原因（21:31 `/timer stop` + 22:13 新进程；23:10 resume 跳过过期 backlog 重排） | 【已证实】 | #599 `Timer manager stopped` 21:31:05；#600 `Timer manager started` 22:13:34；23:10:03 `_skip_expired_repeat_timers`。 |
| P2-A/P2-B 修复路径（非就绪自愈、资料卡重试/close 失败语义） | 【未验证（无触发样本）】 | P2-A marker 0；P2-B retry/close-failure marker 0；成功路径已验证。 |
| 16:46 历史非就绪空窗（#599，294s）与 #598 历史空窗 | 【已证实（历史，A 段滚入）】 | 见 patrol §2.4/§3.12；本轮 #600 未复现。 |
| 操作者行为归因（`!stop`、`/recommend off`、`/timer stop` 等） | 【已证实（指令来源）】+【推断（与 reinit/Traceback/invite 因果关系）】 | 主日志 `_console_input`、`command.received`、screen message 原文；无操作者现场记录/截图，因果关系标推断。 |
| #589 礼物、#596 markers、run54 #1 `AlreadyRoomAdmin`、#598 有界超时/退避/ctx、脚本化真机 E2E | 【未验证/未做】 | 本轮无对应触发样本/未投递命令。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或进程**：未执行 `./appium.sh`、`./run.sh`、kill/restart（服务健康，无恢复触发）。
- **未改远端源码/配置**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160`、旧 chat 日志。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未做人工触发/验证动作。
- **未做脚本化真机 AC-E2E**（#592/#593、#589、#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端；未向 `w1:p9` 注入任何内容。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run61-health-report.md` 与 `docs/patrol/run61-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`**。
