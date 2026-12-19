# run62 巡检第一步：远端健康检查（服务全程健康、无停机、无人工恢复；#601 自 01:40:54 连续运行 3h40m；快照 1/2 一致）

- 主控 task：`task_f3aca99e8c28`；dispatch：`ctx_9c9b80be75f5`；轮次：run62（2026-12-20 05:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）；日志目录 `/home/tony/github.com/forchain/logs`。
- 首轮官方快照：**远端 `2026-12-20 05:07:52 CST`**（`/tmp/run62_snap1.out`）。
- 复检健康快照：**远端 `2026-12-20 05:21:38 CST`**（`/tmp/run62_snap2.out`；距首轮 13m46s = 826s）。
- 当前构建：**#601（`a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`，`fix(runtime): 修复 run61 巡检六项 P2 缺陷（暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一） (#601)`，tag `v0.351.2`）**；进程 2026-12-20 01:40:54 CST 启动、首条日志 01:41:07；至快照 1 连续运行约 **3h26m58s**（12,418s），至快照 2 约 **3h40m44s**（13,244s）。
- 本地 HEAD：`17c1467`（`docs: 归档 run61 巡检报告`）；`git fetch origin --prune` 后 `origin/main` = `17c1467765be76327bc603736a906e01834dff5b`；工作区仅未跟踪 `.commandcode/`（未提交）。远端 HEAD `a9b5efe` 落后 1 个 docs 归档提交，属 run61 归档后才 push 的既定行为，不作改动。
- 关联报告：[run62-patrol-report.md](./run62-patrol-report.md)。
- **重要发现（本轮）**：
  1. **进程/Appium/adb 全程健康、无停机、无人工恢复**：HEAD、PIDs、Appium 200/ready、adb 双设备、`git status --short` 在快照 1/2 一致；主日志 `Application stopped`=0；`logger 设置完成` 仅 01:41:07 启动 ×2（#601 无运行期重启用）；`timers_running: true`；`party_id_current/target=FM15321640`；`soul_ui_state=InChatReady`，anchors `["message_content","input_box_entry"]`，`ui_lock: unlocked`，`queue_size: 0`。
  2. **#601 段（01:40:54→05:07:52，3h26m58s）日志完全干净**：主日志 n=741，**W=0 / E=0 / Traceback=0**（D=267 / I=468 / C=6）；增量段 B（01:43:48→05:07:52，12,244s）n=607，**W=0 / E=0 / C=6 / TB=0**；events（`artifacts/20261220-014056-7a6c10db/`）C 段 n=20,000、**NON_INFO=0**；`driver.reinit`=0、`recovery.*`=0、`driver.request_timeout`=0；`state.snapshot` 6645 条中 6644 条 anchors 双锚点（1 条瞬时 `['input_box']` @02:01:10），无 ≥2 连拍缺 `message_content` run；`state.ready` 6644 条，最大 gap **105s（04:00:04→04:01:49）**，>90s 仅 1 段、>30s 8 段全部为 Timer/自动邀请/chat_backfill/seat_expansion 工作期；`ui_lock` acquire/release 28/28、`chat_backfill` 5/5。
  3. **六项 P2 新 marker 在 A/B/C 全部为 0，旧签名在 B/C 全部为 0**：`Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0、`点击邀请按钮失败，重新定位后重试一次`=0、`重试点击邀请按钮失败`=0、`cannot find input box entry after one retry`=0、`runtime paused, message not sent`=0、`Opened QQ Music search page via search box`=0、`Search entry not found on QQ Music home page`=0、`补漏锚点未找到，保留已派发账本`=0；旧签名 `Error performing swipe`/`_perform_swipe` TB、`未找到座位面板按钮` W、`cannot find input box entry` E、`Failed to switch to Soul app`、`Element search_entry`、`Failed to query music in playlist`、`达到最大滑动次数` 在 B/C 全部为 0（A 段仅存 #598/#599/#600 历史）。#601 内无 `!stop`/`paused: True`，无 `reinit`、无 `request_timeout`；六项 P2 均为**未复现/无触发样本（【未验证】修复路径）**（详见 patrol §3.12/§5）。
  4. **#601 夜间运营正常**：`Timer manager started` 01:41:07，`Timer manager stopped`=0；整点 `02:00 keyword_2`（`/keyword run 助眠` → `/playlist 高效专注提效凝神专用BGM`）、`03:00 keyword_3`（`/playlist 官方 纯音乐`）、`04:00 keyword_4`（`/keyword run Lofi` → `:singer Lofi Girl`）、`05:00 keyword_5`（`/keyword run 助眠` → `/playlist 高效专注提效凝神专用BGM`）全部触发且命令 `success:true`（events B 7/7 success；C 8 条结果 = 7 success + 01:42:07 `/seat 3` 业务拒绝 `User Macaron has no empty adjacent seat`，silent INFO）；`Topic updated successfully`×8（4 次 topic 各 2 行）、`标题更新成功`×4，均无频率限制；`play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)` 1 次（02:00:31，自愈，无 drift）。
  5. **#601 两次 auto-invite 均为正常 I 级结果**：03:30:20 夏白鸽🕊️ 进房 → 03:31:02 `自动邀请 夏白鸽🕊️ 入座 1 号座位失败: 未在邀请列表中找到 夏白鸽🕊️`、`invite_user_to_seat:1500 已关闭邀请入座弹窗`；03:56:09 🌬️ 进房 → 03:56:46 弹窗关闭、03:56:48 `自动邀请 🌬️ 入座 3 号座位失败: 🌬️ 已在座`；无 E/W、无 stale。
  6. **A 窗口内 #600 尾段（00:10:28→01:39:00，部署前）遗留异常已定位（非当前构建）**：00:53:17 星靥★ 进房 → auto-invite 占锁（00:53:20–01:01:12）→ **00:55:12 `[E] invite_user_to_seat:1492 邀请 星靥★ 入座 3 号座位失败: HTTPConnectionPool(host='192.168.8.103', port=4723): Read timed out. (read timeout=90.0)`** → `_toggle 收起` W×3（00:58:12、01:01:12、01:05:42）→ chat_backfill 期间 **01:07:13 WARNING event `driver.request_timeout`（`wait_for_element_clickable`/`op=read`/`elapsed_s=90.091`）** → 第 3 次 `driver.reinit` 01:07:13→01:07:45（`duration_ms=32501`，`recovery.reinitialized retry:true blocked_s 90.091 elapsed_s 122.599`）→ 01:08:01 `sweep` 达到最大滑动次数（#600 第 5 次）→ 01:08:05 01:00 整点 Timer `theme_1`/`keyword_1`（延迟 8 分钟）触发并 success → 01:08:38 `_read_first_track` StaleObjectException W → 01:18:23/24 标题更新限频 W×2（`Update title too frequently`/`Will retry in 10 minute(s)`）→ 01:28:33 重试标题更新成功 `Lofi Girl`；state.ready gap 888s（00:53:17→01:08:05）。以上均在 #600（01:39:00 末条，01:40:28 被 SIGTERM），#601 部署后未复现。
  7. **issue 巡检**：本地 2026-12-20 05:21:37 CST 执行查询，活跃账号 `forchain`，`open issue` / `ready-for-agent` / `open PR` 全部 `[]` → **无 open issue、无 open PR**（原始输出见 patrol §4）。
  8. **修复链判定：B（不建议进入修复链，观察/等待样本）**：当前构建 #601 零 W/E/TB、零 reinit/超时、零周期性/轮询驱动 WARNING、无 open issue；24h 窗口内 W/E/TB 全部落在 #598/#599/#600（已被 #601/#600 修复或为历史/已闭环）；六项 P2 修复路径无触发样本，维持【未验证】。详见 [run62-patrol-report.md](./run62-patrol-report.md) §7。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程仅 `herdr --machine ushare-play-103 pane list`、`pane read`、`pane run`；未使用 ssh/scp/rsync/attach/focus/server stop/直接登录。 |
| 2 | 面板按 `pane list` 复核，只向 `w1:pA` 注入只读脚本；健康时不向 Appium/服务面板注入 | **遵守（未触发恢复）**。`pane list` 实时核对：`w1:p1` `./appium.sh`、`w1:pB` `cd ... && bash ./run.sh`、`w1:pA`/`w1:p9` 仓库 shell、`w1:p5`/`w1:pC` logs、`w1:p3` chat tail、`w1:p6` sqlite_web、`w2:p1` ChainerTrader；所有脚本/命令仅发往 `w1:pA`；未向其他面板注入。 |
| 3 | 长脚本 base64 上传到 `/tmp/run62_*` 再执行；多命令写成脚本避免 `;` 转义坑 | **遵守**。上传/执行 `run62_snap.sh`、`run62_probe1.sh`、`run62_an.py`、`run62_ev.py`、`run62_probe2.py`、`run62_probe3.py`、`run62_probe4.py`；输出全部落 `/tmp/run62_*.out`；无内联分号多命令。 |
| 4 | 健康时不重启任何服务、不 kill、不向机器人投递命令 | **遵守（未触发恢复）**。进程/Appium/adb 健康；未执行 `./appium.sh`、`./run.sh`、kill/restart、adb connect；未投递任何 `/` 或 `:` 机器人命令。 |
| 5 | 不改远端源码、不动 ` M appium.sh` 与 `?? 200/260/300`、不清理遗留物、不覆盖历史 `/tmp/run5x_*`/`/tmp/run6x_*` | **遵守**。快照 1/2 `git status --short` 恒为 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未 checkout/commit/清理；`logs/160`、`data/room_state.json`、`config.local.yaml` 仅只读；未删除/覆盖历史 `/tmp/run5x_*`、`/tmp/run61_*`，只新增 `/tmp/run62_*`。 |
| 6 | 不改产品代码；只新增 `docs/patrol/run62-*.md`；不要 `git add`/`commit`/`push` | **遵守**。仅写出 `docs/patrol/run62-health-report.md` 与 `docs/patrol/run62-patrol-report.md`；未 add/commit/push；`.commandcode/` 未触碰。 |
| 7 | 不制造动作：健康就不重启、不拉代码、不合并、不部署 | **遵守**。远端 HEAD 保持 `a9b5efe`；未拉代码/合并/部署/重启；本地仅 `git fetch --prune`、`git log/status/rev-parse`、读取报告、`gh` 只读查询。 |
| 8 | 任何向机器人投递的命令一律用静默前缀 `/` | **遵守（未投递）**。本轮未向机器人发送任何命令。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 快照 1（05:07:52 CST） | **进程/服务健康；HEAD `a9b5efe6`；main log 793 行 / 71288 B / mtime 05:05:00；chat 174 行 / 13871 B / mtime 05:02:01** | Appium HTTP 200 `ready:true` v2.13.1（PID 2880692/2880695，Dec 17 22:08:50）；adb 双设备 `device`；SharePlay PIDs `3610524/3610552/3610555`（01:40:54–55）；adb uiautomator2 PID `3610611`（01:40:59）；`git status` 恒为 ` M appium.sh`、`?? 200/260/300`；status 05:07:51 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`。 |
| 复检快照 2（05:21:38 CST，间隔 13m46s=826s） | **进程未重启；日志持续推进；状态仍健康** | PIDs/HEAD/Appium/adb/git status 均未变；main log **848 行 / 76469 B / mtime 05:21:31（+55 行、+5181 B）**；chat **177 行 / 14013 B / mtime 05:12:14（+3 行、+142 B）**；status 05:21:36 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`；tail 05:12:19 `User left: 芒果冰沙` / 05:21:31 hidden song。 |
| 人工恢复 | **未做恢复（无需人工恢复）** | 进程存活、Appium 200/ready、adb 双设备、`Application stopped`=0；任务书 §4 停机判定不成立；未执行 `./appium.sh`、`./run.sh`、kill。 |
| 当前构建 | **#601（`a9b5efe`，tag `v0.351.2`）** 自 01:40:54 启动；至快照 1 约 3h27m，至快照 2 约 3h41m | 首日志 01:41:07 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；01:41:07 `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`；运行期无 `logger 设置完成` 新增。 |
| 日志文件↔构建映射 | **#597 = `UShareIPlay_2026-12-19_06-05-46.log`；#598 = `...15-47-29.log`；#599 = `...22-12-29.log`；#600 = `UShareIPlay_2026-12-20_01-39-00.log`（22:13:34–01:39:00，n=2135）；#601 = `UShareIPlay.log`（01:41:07→）** | 各文件首末时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 标记核对；#600 于 01:39:00 末条（rotate 文件命名=末条时间），进程 01:40:28 SIGTERM；#601 01:41:07 首日志。 |
| #601 段（C）W/E/TB | **W=0 / E=0 / C=6 / TB=0，n=741**（B 增量 n=607 同为 W0/E0/C6/TB0） | 主日志分析器 `run62_an.out` §2/§4；旧签名与新 P2 marker 全部 0（§9）；events C 段 20,000 条全 INFO。 |
| 事件/驱动恢复 | **#601 C/B：reinit=0、recovery.*=0、driver.request_timeout=0、NON_INFO=0**；#600 段 A：reinit 3 次（含 01:07:13→01:07:45 第 3 次，ctx 齐全、retry 成功）、`driver.request_timeout` WARNING 1 条（90.091s） | events 分析器 `run62_ev.out` §1–§3；`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed`=0。 |
| `state.ready` 间隔（#601） | **最大 105s（04:00:04→04:01:49）；>90s 仅 1 段；>30s 8 段全部工作期** | events `#601` 6644 条 ready（01:42:06→05:07:51）；>90s=1（Timer keyword_4/singer + 莉莎进房 + topic/title 更新）；>30s 8 段逐段归因见 patrol §2.4。 |
| 房间/业务状态 | **自有房 FM15321640 稳定；Timer 运行态** | `data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime 12-19 10:16:09）；status `party_id_current/target=FM15321640`、`timers_running:true`；#601 4 个整点 Timer（02:00/03:00/04:00/05:00）全部触发且 success；`Timer manager stopped`=0。 |
| #601 P2 复验 | **P2-A~F 旧签名与旧行为在 B/C 全部 0；新修复 marker 全部 0（无触发样本）→ 六项均未复现/未验证（不可宣称已真机修复）** | 无 `!stop` 暂停、无 stale invite、无 input_box 失败、无 resume reinit、无 search_entry 缺失、无 max-swipe/锚点丢失；但 5 次 chat_backfill 锚点均为系统公告类且 5s 内匹配成功（与 P2-F 同型）、2 次 auto-invite 正常 I 收尾、8 次 send_message 全 success、4 次整点音乐查询首试找到 `search_entry`。 |
| 24h（A）风险评估 | **A 段 W=82 / E=7 / C=135 / TB=2；异常全部位于 #598/#599/#600（当前构建前）；#600 尾段 00:10–01:39 有 1 条新 E（invite HTTP 90s timeout）+ reinit #3 + 标题限频（重试成功）+ sweep 1 次** | 详见 patrol §2/§3/§7。判定 **B**（不建议进入修复链）。 |
| issue 巡检 | **无 open issue、无 open PR** | 2026-12-20 05:21:37 CST 本地只读 `gh` 查询均 `[]`，原始输出见 patrol §4。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-20 05:07 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务；本轮仅清单核对，未注入/未读） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | 是 |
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

### 2.1 首轮官方快照（远端 `2026-12-20 05:07:52 CST`，`/tmp/run62_snap1.out`）

```text
=== TS ===
2026-12-20 05:07:52 CST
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
3610611 Sun Dec 20 01:40:59 2026 /home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell am instrument -w -e disableAnalytics true io.appium.uiautomator2.server.test/androidx.test.runner.AndroidJUnitRunner
=== APPIUM STATUS ===
HTTP_CODE=200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
=== MAIN LOG STAT ===
793 /home/tony/github.com/forchain/logs/UShareIPlay.log
71288 2026-12-20 05:05:00.432707685 +0800
=== CHAT LOG STAT ===
174 /home/tony/github.com/forchain/logs/chat.log
13871 2026-12-20 05:02:01.697438151 +0800
=== MAIN LOG TAIL ===
12-20 05:01:51 [D]wait_for_element_clickable:111 - Found clickable element: chat_room_title
12-20 05:01:52 [D]click_element_at:145 - Clicked element at position (180, 82)
12-20 05:01:52 [D]check_and_correct_room_type:1983 - Inspected in-room party type: ''
12-20 05:01:52 [D]check_and_correct_room_type:1987 - Party type already target/different (''), no switch needed
12-20 05:01:53 [I]_detect_notice_reset:1672 - Current room notice: sorry, hello, excuse me
12-20 05:01:53 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_entry
12-20 05:01:53 [D]click_element_at:145 - Clicked element at position (395, 466)
12-20 05:01:53 [I]edit_row:390 - Updating room title: 助眠｜高效专注
12-20 05:01:54 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_input
12-20 05:01:55 [D]wait_for_element_clickable:111 - Found clickable element: title_edit_confirm
12-20 05:01:56 [I]_title_after_success:216 - Updated current title to: 高效专注
12-20 05:01:56 [D]wait_for_element:59 - Found  element: room_name_in_dialog
12-20 05:01:56 [I]ensure_closed:757 - Room info window is open, attempting to close via close_drawer UI action
12-20 05:01:56 [D]wait_for_element_clickable:111 - Found clickable element: room_info_close
12-20 05:01:57 [D]wait_for_element_disappear:142 - Element room_info_close disappeared dynamically
12-20 05:01:57 [I]ensure_closed:759 - Successfully closed room info window via close_drawer
12-20 05:01:57 [I]clear_pending_ui_update:1450 - Cleared pending theme UI update flag
12-20 05:01:57 [I]update:63 - 标题更新成功: 高效专注
12-20 05:01:58 [D]wait_for_element_clickable:111 - Found clickable element: input_box_entry
12-20 05:01:58 [D]wait_for_element_clickable:111 - Found clickable element: input_box
12-20 05:01:58 [I]send_message:206 - Entered message (attempt 1): 标题已更新为: 高效专注
12-20 05:01:59 [D]wait_for_element_clickable:111 - Found clickable element: button_send
12-20 05:02:01 [I]dispatch_intake:389 - Own message skipped, not dispatched: souler[Joyer]说：标题已更新为: 高效专注
12-20 05:02:58 [I]send_playing_message:123 - Hidden "夜的钢琴曲五 - 石进 • 石进原创作品--夜的钢琴曲31首Demo集 2009-06-06"
12-20 05:05:00 [I]send_playing_message:123 - Hidden "火宵の月・テーマ (火宵之月・主题音乐) (ピアノソロ) - 中村由利子 (なかむら ゆりこ) • 火宵の月 オリジナル・サウンドトラック (火宵之月 原声带) 2021-08-22"
=== MARKERS ===
Application stopped=0
logger 设置完成=2
toggle_paused=0
paused by !stop=0
Timer manager started=1
Timer manager stopped=0
Traceback=0
=== ARTIFACTS ===
（artifacts/ 最新目录）
drwxrwxr-x 2 tony tony  4096 Dec 20 01:40 20261219-221321-d292ee55   (#600)
drwxrwxr-x 2 tony tony  4096 Dec 20 05:07 20261220-014056-7a6c10db   (#601)
=== LATEST STATUS ===
LATEST=/home/tony/github.com/forchain/UShareIPlay/artifacts/20261220-014056-7a6c10db/
events.jsonl 4,446,982 B
status.json（ts=2026-12-20T05:07:51+08:00）:
{
 "foreground_app": "Soul",
 "soul_ui_state": "InChatReady",
 "qqmusic_ui_state": "Unknown",
 "anchors": ["message_content", "input_box_entry"],
 "pipeline": {"ui_lock": "unlocked", "queue_size": 0},
 "business": {"party_id_current": "FM15321640", "party_id_target": "FM15321640", "timers_running": true, "playback_info_summary": null},
 "schema_version": 1,
 "run_id": "20261220-014056-7a6c10db",
 "ts": "2026-12-20T05:07:51+08:00"
}
=== CONFIG ===
719:  http_timeout: 90
config.local http_timeout count=0
=== ROOM STATE ===
27 /home/tony/github.com/forchain/UShareIPlay/data/room_state.json  2026-12-19 10:16:09
{"expected_party_id": null}
```

- 日志文件映射核对（首末记录与启动 marker）：`UShareIPlay_2026-12-19_06-05-46.log`（#597，12-18 16:15:37–12-19 06:05:46，n=3652；窗口内 05:07:52–06:05:46 裁为 n=25，全 I）；`UShareIPlay_2026-12-19_15-47-29.log`（#598，06:06:37–15:47:29，n=2937）；`UShareIPlay_2026-12-19_22-12-29.log`（#599，15:49:46–22:12:29，n=2517）；`UShareIPlay_2026-12-20_01-39-00.log`（#600，22:13:34–01:39:00，n=2135；末条 01:39:00 `Frostline ...`）；`UShareIPlay.log`（#601，01:41:07 起；快照 1 时 raw 793 行/71288 B，分析读取时 845 行/792 records 到 05:12:19）。
- chat 文件映射：`chat_2026-12-19_15-47-09.log`（#598，06:07:21–15:47:09，n=257）；`chat_2026-12-19_22-12-36.log`（#599，15:50:35–22:12:36，n=289）；`chat_2026-12-20_01-39-47.log`（#600，22:15:07–01:39:47，n=208）；`chat.log`（#601，01:41:51 起，快照 1 时 n=96/174 行；分析时到 05:12:14）。
- #600 的 `logger 设置完成`×2 于 22:13:34、#601 的 ×2 于 01:41:07；两者之间无重启。

### 2.2 复检健康快照（远端 `2026-12-20 05:21:38 CST`，`/tmp/run62_snap2.out`）

```text
=== TS ===
2026-12-20 05:21:38 CST
=== HEAD ===
a9b5efe6235427bf5a0b5c8e73af45f511f3b70d / main / v0.351.2
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node .../appium ...
3610524 Sun Dec 20 01:40:54 2026 bash ./run.sh
3610552 Sun Dec 20 01:40:55 2026 uv run ushareiplay
3610555 Sun Dec 20 01:40:55 2026 .../bin/ushareiplay
3610611 Sun Dec 20 01:40:59 2026 adb ... uiautomator2 ...
=== APPIUM STATUS ===
HTTP_CODE=200  {"value":{"ready":true,...,"build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
emulator-5554 device; goldens-galaxy-note9.tail70818.ts.net:5555 device
=== MAIN LOG STAT ===
848 /home/tony/github.com/forchain/logs/UShareIPlay.log
76469 2026-12-20 05:21:31.648633373 +0800
=== CHAT LOG STAT ===
177 /home/tony/github.com/forchain/logs/chat.log
14013 2026-12-20 05:12:14.134159786 +0800
tail: 05:12:10–19 chat_backfill/release + refresh_online_users + User left: 芒果冰沙 (6->5); 05:14:51/05:18:04/05:21:31 hidden songs
=== MARKERS ===
Application stopped=0 / logger 设置完成=2 / toggle_paused=0 / paused by !stop=0 / Timer manager started=1 / Timer manager stopped=0 / Traceback=0
status.json ts=2026-12-20T05:21:36+08:00:
InChatReady, anchors=["message_content","input_box_entry"], ui_lock="unlocked", queue_size=0,
timers_running=true, party_id_current="FM15321640", party_id_target="FM15321640"
events.jsonl 4,735,793 B
room_state.json 27 B, mtime 12-19 10:16, {"expected_party_id": null}
config: 719: http_timeout: 90; config.local http_timeout count=0
```

- 复检说明：仅做健康与配置核对，不计入 patrol §2 的官方 A/B/C 统计；复检窗口（05:07:52→05:21:38）内观察到 `05:12:10–05:12:19` 一次 chat_backfill（自身标题通知 `标题已更新为: 高效专注` 补漏）+ 在线用户刷新 + 芒果冰沙 离开（6→5），随后 05:14:51–05:21:31 正常跳歌/隐藏曲目播放；五条记录均无 W/E。

### 2.3 当前房间/运营状态（只读观察）

- **自有房 `FM15321640` 稳定**：`data/room_state.json` = `{"expected_party_id": null}`（27 B，mtime `12-19 10:16:09`）；#601 启动 01:41:07 `Room ID updated: None -> FM15321640` / `Room verified at startup: FM15321640`；status 快照 1/2 `party_id_current/target=FM15321640`。
- **Timer**：`timers_running: true`（快照 1/2 与 05:07:51 / 05:21:36 status）；#601 `Loaded 33 timers from database` ×1 / `Loaded 33 timers on startup` ×1 / `Timer manager started` 01:41:07；`Timer manager stopped`=0；整点 02:00 `keyword_2`、03:00 `keyword_3`、04:00 `keyword_4`、05:00 `keyword_5` 全部触发且命令 `success:true`（events B 7/7 success；C 8 结果=7 success+1 `/seat 3` 业务拒绝 silent INFO）；topic/title 每次更新均成功。
- **配置**：`config.yaml:719 http_timeout: 90`；`config.local.yaml` 无 `http_timeout`/`recovery_delay` 覆盖（`http_timeout` 计数 0）；`room_owner: "Joyer"`、`default_party_id: "FM15321640"`、`party_restart_minutes: 60`。
- **远端 dirty worktree / 遗留物**：` M appium.sh`、`?? 200`、`?? 260`、`?? 300` 快照 1/2 未动；`logs/160` 等遗留物未动；`config.local.yaml` 含敏感配置原样保留，未回显到本报告。
- **面板/进程延续性**：`w1:pB`（服务面板）focused=true 但未被本轮注入；`w1:pA` 为唯一脚本执行面板；`w1:p9` 未触碰。

### 2.4 快照对比与心跳

| 项 | 快照 1（05:07:52） | 快照 2（05:21:38，+13m46s=826s） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `a9b5efe6235427bf5a0b5c8e73af45f511f3b70d` / `main`，tag `v0.351.2` | 同 | 【已证实】未变（#601） |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（Dec 17 22:08:50 起） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `3610524`/`3610552`/`3610555`（01:40:54–55 起） | 同 | 【已证实】连续运行 3h27m→3h41m，未重启 |
| adb uiautomator2 进程 | PID `3610611`（01:40:59 起） | 同 | 【已证实】与启动时间一致，未变 |
| 主日志行数/字节/mtime | 793 行 / 71288 B / 05:05:00 | **848 行 / 76469 B / 05:21:31（+55 行、+5181 B）** | 【已证实】持续推进 |
| chat.log | 174 行 / 13871 B / 05:02:01 | **177 行 / 14013 B / 05:12:14（+3 行、+142 B）** | 【已证实】正常新增 |
| 停机/暂停 marker | `Application stopped`=0；`paused: True`=0 | 同（复检窗口无新增停机/暂停） | 【已证实】无停机、无暂停 |
| status / 房间 | `InChatReady`，anchors 两者，unlocked，queue 0，timers true，FM15321640 | 同（05:21:36） | 【已证实】健康、稳定 |
| 配置 | `http_timeout: 90`；config.local 无覆盖 | 同 | 【已证实】未变 |
| 时间间隔 | — | 13m46s（826s，≥5 分钟） | 【已证实】 |

---

## 3. 服务恢复

**本轮未做人工恢复。** 依据：

- 快照 1/2 Appium HTTP 200/ready、adb 双设备在线、SharePlay 三件套 PID 全程未变、HEAD 未变；`Application stopped`=0；`logger 设置完成` 仅 01:41:07 启动 ×2；任务书 §4 停机判定不成立。
- 未执行 `./appium.sh`、`./run.sh`、kill/restart、adb connect；未向 `w1:p1`/`w1:pB` 注入任何内容；未投递任何 `/` 或 `:` 机器人命令。
- 远端日志中的操作者行为（#599 21:31 `/timer stop`、#600 4 次 `!stop` 暂停、Chainer/Oreo/Outlier/Joyer 的命令等）均发生在本轮巡检开始前或服务既有运行期间，非本轮制造。

---

## 4. 本轮执行过的远端命令（均只读；全部注入仅发往 `w1:pA`）

```text
# 面板核对与提示符确认
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 15

# 快照 1（run62_snap.sh）与快照 2（复用同一脚本）
herdr … pane run w1:pA "echo <b64 run62_snap.sh> | base64 -d > /tmp/run62_snap.sh && bash /tmp/run62_snap.sh > /tmp/run62_snap1.out 2>&1 && echo SNAP1_OK > /tmp/run62_snap1.done"
herdr … pane run w1:pA "sed -n '1,90p' /tmp/run62_snap1.out | cut -c1-300"
herdr … pane run w1:pA "sed -n '90,166p' /tmp/run62_snap1.out | cut -c1-300"
herdr … pane run w1:pA "bash /tmp/run62_snap.sh > /tmp/run62_snap2.out 2>&1 && echo SNAP2_OK > /tmp/run62_snap2.done"
herdr … pane run w1:pA "sed -n '1,45p' /tmp/run62_snap2.out | cut -c1-220"
herdr … pane run w1:pA "sed -n '46,166p' /tmp/run62_snap2.out | cut -c1-220"

# 格式探针（run62_probe1.sh）：日志/事件文件清单与格式
herdr … pane run w1:pA "echo <b64 run62_probe1.sh> | base64 -d > /tmp/run62_probe1.sh && bash /tmp/run62_probe1.sh > /tmp/run62_probe1.out 2>&1 && echo OK > /tmp/run62_probe1.done"

# 事件结构抽查（grep -m1 state.snapshot / state.ready / command.result）

# 主日志分析器 run62_an.py（564 行输出）与事件分析器 run62_ev.py（191 行输出）
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run62_an.py && echo <b64> | base64 -d > /tmp/run62_ev.py && (python3 /tmp/run62_an.py > /tmp/run62_an.out 2>&1; echo AN_RC=$? > /tmp/run62_an.done; python3 /tmp/run62_ev.py > /tmp/run62_ev.out 2>&1; echo EV_RC=$? > /tmp/run62_ev.done)"
# run62_ev.py 首次因 _ts datetime 不能 json.dumps 失败（EV_RC=1）；修正后重跑 EV_RC=0
herdr … pane run w1:pA "sed -n '…p' /tmp/run62_an.out | cut -c1-330"  # 分段回读 §1–§19
herdr … pane run w1:pA "sed -n '…p' /tmp/run62_ev.out | cut -c1-380"  # 分段回读全部 8 节

# 专项探针 run62_probe2.py（193 行输出；第三节因 tz-aware 比较异常中止，前两节已出）
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run62_probe2.py && python3 /tmp/run62_probe2.py > /tmp/run62_probe2.out 2>&1; echo P2_RC=$? > /tmp/run62_probe2.done"
herdr … pane run w1:pA "sed -n '1,120p' /tmp/run62_probe2.out | cut -c1-320"
herdr … pane run w1:pA "sed -n '120,188p' /tmp/run62_probe2.out | cut -c1-320"

# 修正时区后的探针 run62_probe3.py（371 行输出：P3_RC=0）
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run62_probe3.py && python3 /tmp/run62_probe3.py > /tmp/run62_probe3.out 2>&1; echo P3_RC=$? > /tmp/run62_probe3.done"
herdr … pane run w1:pA "sed -n '1,32p' /tmp/run62_probe3.out | cut -c1-330; echo -----; sed -n '180,212p' /tmp/run62_probe3.out | cut -c1-330"
herdr … pane run w1:pA "sed -n '212,371p' /tmp/run62_probe3.out | cut -c1-330"
herdr … pane run w1:pA "sed -n '32,180p' /tmp/run62_probe3.out | grep -v 'send_playing_message\|Found clickable element\|Found element:\|Element .* disappeared' | cut -c1-280"

# 补充计数探针 run62_probe4.py（155 行输出：P4_RC=0）
herdr … pane run w1:pA "echo <b64> | base64 -d > /tmp/run62_probe4.py && python3 /tmp/run62_probe4.py > /tmp/run62_probe4.out 2>&1; echo P4_RC=$? > /tmp/run62_probe4.done"
herdr … pane run w1:pA "sed -n '1,99p' /tmp/run62_probe4.out | cut -c1-320"
herdr … pane run w1:pA "sed -n '99,155p' /tmp/run62_probe4.out | cut -c1-320"

# 首尾窗口核对
herdr … pane run w1:pA "grep -E '^12-20 02:0[56]:' ../logs/UShareIPlay.log | cut -c1-240; echo ---; grep -E '^12-20 04:0[34]:' ../logs/UShareIPlay.log | cut -c1-240"
```

- 本地只读：`git fetch origin --prune`、`git log/status/rev-parse`、读取 run61 四份报告、`git show a9b5efe`（#601 diff 与日志文案）、读取 `src/` 相关文件 grep、`date`、`gh auth status`、`gh issue list`（2026-12-20 05:21:37 CST，4 条均空/`[]`）、`gh pr list`（`[]`）。
- 远端 `/tmp` 本轮新增只读辅助文件：`run62_snap.sh`、`run62_snap1.out`/`.done`、`run62_snap2.out`/`.done`、`run62_appium_body.out`、`run62_probe1.sh`/`.out`/`.done`、`run62_an.py`/`.out`/`.done`、`run62_ev.py`/`.out`/`.done`、`run62_probe2.py`/`.out`/`.done`、`run62_probe3.py`/`.out`/`.done`、`run62_probe4.py`/`.out`/`.done`；未删除或覆盖任何历史 `/tmp/run5x_*`、`/tmp/run61_*` 文件；未执行 ssh/scp/rsync/attach/focus/server stop。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 快照 1/2 PIDs/HEAD/status 不变、Appium 200、adb 双设备、主日志持续推进（793→848 行、71288→76469 B） | 【已证实】 | `/tmp/run62_snap1.out`、`/tmp/run62_snap2.out`；无停机/重启。 |
| 无人工恢复 | 【已证实】 | 未执行 `./appium.sh`/`./run.sh`/kill；未投递机器人命令。 |
| #601 段（C）W=0 / E=0 / TB=0，n=741；B（n=607）W0/E0/C6/TB0 | 【已证实】 | main log 分析器 `run62_an.out` §2/§4；events C 20,000 条全 INFO。 |
| #601 段 reinit=0、recovery.*=0、driver.request_timeout=0；state.ready 6644、max gap 105s、>90s 1、>30s 8 全部工作期 | 【已证实】 | `run62_ev.out` §1–§5；`run62_probe3.out` §#601 EVENTS + 主日志对应工作期。 |
| #601 整点 Timer 4/4 触发且命令 success；topic/title 更新成功；`Timer manager stopped`=0 | 【已证实】 | `run62_an.out` §10、`run62_ev.out` 命令区、`run62_probe4.out` §C/B timer。 |
| 六项 P2 修复路径（暂停守卫/swipe 降级、stale 重试、输入框入口重试、resume 重试、搜索入口回退、锚点归一/lost-anchor） | 【未验证（无触发样本）】+【已证实旧签名在 B/C 0 次】 | 新 marker 全 0；无 `!stop`、无 stale、无 input_box 失败、无 reinit、无 search_entry 缺失、无 max-swipe/锚点丢失；见 patrol §3.14/§5。 |
| #600 尾段（00:10:28–01:39:00，pre-#601，在 A 窗口内）的 E/W/reinit/timeout | 【已证实（日志/事件）】+【推断（由 Appium 90s 读超时引发的连锁）】 | 00:55:12 invite E `HTTPConnectionPool ... Read timed out (90.0)`；`_toggle` 收起 W×3；01:07:13 `driver.request_timeout` WARNING（90.091s）+ reinit 32.501s + retry；01:08:01 sweep W；01:08:38 `_read_first_track` stale W；01:18:23/24 title cooldown W×2 → 01:28:33 重试成功；state.ready gap 888s（00:53:17→01:08:05）；01:00 Timer 延迟到 01:08:05；均 #600、#601 未复现。见 patrol §3.11/§3.12。 |
| #600 部署前（run61 期间）的 22:40:33 Traceback、22:45:12 invite stale、23:25:03 send_message:157 | 【已证实（历史，A 段滚入）】+【推断（与操作者 `!stop` 相邻）】 | 均在 #600，run61 已记录并纳入 #601 修复；#601 未复现。 |
| #598/#599 历史项（10:27 礼物、10:18 topic 限频、12:02:34 stale TB、17:22:40 admin E、19:00 stale playlist、21:00 playlist 双试失败、21:19 get_element_text W×7、21:31 `/timer stop`、16:46/15:02/10:21 等非就绪长窗） | 【已证实（历史，A 段滚入）】 | 见 patrol §2/§3/§5；B/C 0 复发。 |
| 操作者行为归因（`!stop` ×4、`/timer stop` 等） | 【已证实（指令来源）】+【推断（与暂停期 action 的因果关系）】 | 主日志 `_console_input`/`toggle_paused`/`command.received` 原文；无操作者现场记录/截图。 |
| 真机脚本化 E2E（#589/#592/#593/#587）、#596 markers、run54 #1 `AlreadyRoomAdmin`、#600 P2-A/P2-B 重试分支、run59-P2-1/P2-2、#598 10 分钟退避多轮 | 【未验证/未做】 | 本轮无对应触发样本/未投递命令。 |

---

## 6. 未做的事（明确清单）

- **未重启 / 未 kill 任何服务或进程**：未执行 `./appium.sh`、`./run.sh`、kill/restart、adb connect（服务健康，无恢复触发）。
- **未改远端源码/配置**：未编辑 `config.yaml`/`config.local.yaml`/`appium.sh`/`data/room_state.json`；未 pull/merge/checkout/stash/clean；未清理 `?? 200/260/300`、`logs/160`、旧 chat 日志。
- **未向机器人投递任何命令**（无 `/` 或 `:` 前缀消息），未做人工触发/验证动作。
- **未做脚本化真机 AC-E2E**（#592/#593、#589、#587）；仅做生产只读观察与事件/日志对账。
- **未执行被禁动作**：无 `ssh`/`scp`/`rsync`、无 `herdr session attach`、无 `pane focus`、无 `herdr server stop`、未直接登录远端；未向 `w1:p9` 注入任何内容。
- **未做本地提交**：未 `git add`/`commit`/`push`，未改产品代码/测试；仅新增 `docs/patrol/run62-health-report.md` 与 `docs/patrol/run62-patrol-report.md`；未触碰 `.commandcode/`。
- **未删除/覆盖历史 `/tmp/run5x_*`、`/tmp/run61_*`**。
