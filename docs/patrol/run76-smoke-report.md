# UShareIPlay run76 冒烟验收报告

- **轮次**：run76（Run `run_85f2bfad49ca`，2026-12-25）
- **目标主机**：`tony@192.168.8.103`（`herdr --machine ushare-play-103`，仅向安全 shell 面板 `w1:p9` 注入只读脚本）
- **远端构建**：`9922aa04d304d91ffe9bbe13a410ef649d21fb63`（`v0.363.2`，PR #624，起于 `2026-12-24 09:51:53 CST`）
- **双快照窗口**：快照 1 `2026-12-25T09:24:33+08:00` → 快照 2 `2026-12-25T09:30:19+08:00`（间隔 **5m 46s** ≥ 5 分钟）
- **总体结论**：**基本功能未受影响（正常）**。Appium 与 SharePlay 全程健康稳定，业务链路与静默命令实时处理正常；周期性 `_init_driver:474` 缺陷本轮未触发，**修复路径未被真机演练**（不得据此判「已修复」，亦不判 FAIL）。

---

## 1. 远端服务面双快照对比

| 检查项 | 快照 1（09:24:33 CST） | 快照 2（09:30:19 CST） | 结论 |
|---|---|---|---|
| `git rev-parse HEAD` | `9922aa04d304d91ffe9bbe13a410ef649d21fb63` | 同左 | **正常** |
| `git status --short` | `?? 200`, `?? 260`, `?? 300` | 同左 | **正常**（历史遗留未动） |
| Appium `/status` | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` | **正常** |
| Appium PID（脚本/看门狗/node） | `1354236` / `1354252` / `1354254`（`1-00:06:43`） | 同左（`1-00:12:29`） | **正常** |
| SharePlay 三件套 PID | `1367865` / `1367897` / `1367900`（`23:32:38`） | 同左（`23:38:24`） | **正常**（未重启） |
| `uiautomator2` PID | `1671179`（PPID `1354254`，`09:05:44`） | 同左（`09:11:30`） | **正常** |
| `adb devices -l` | `emulator-5554` (`device`, `transport_id:1`) + `goldens-galaxy-note9.tail70818.ts.net:5555` (`SM_N960F`, `device`, `transport_id:62`) | 同左 | **正常** |
| `status.json`（`artifacts/20261224-095157-07728797/status.json`） | `ts=09:24:33+08:00`, `InChatReady`, `anchors=[message_content, input_box_entry]`, `ui_lock=unlocked`, `queue_size=0`, `FM15321640`, `timers_running=false` | `ts=09:29:49+08:00`, `InChatReady`, 同双锚点, `ui_lock=unlocked`, `queue_size=1`（见 §3，为在途 `/seat` 命令，09:30:20 已消费完毕） | **正常** |
| `UShareIPlay.log` | `6,716 行 / 600,909 B`（mtime `09:22:48`） | `6,765 行 / 605,058 B`（mtime `09:30:18`） | **正常**（+49 行 / +4,149 B，持续增长） |
| `UShareIPlay.log` 级别 | `D=2887 I=3284 C=117 W=58 E=7` | `D=2901 I=3315 C=118 W=58 E=7` | **正常**（增量窗口 **W+0, E+0, TB+0**） |
| `Traceback` / `Application stopped` / `logger 设置完成` | `0` / `0` / `2` | `0` / `0` / `2` | **正常** |
| `chat.log` | `1,493 行 / 116,191 B`（mtime `09:17:32`） | `1,493 行 / 116,191 B`（mtime `09:17:32`） | **正常**（窗口内无新公屏消息） |
| `events.jsonl`（`20261224-095157-07728797`） | `116,570 行 / 25,876,883 B`；`INFO=116,569`, `WARNING=1`, `ERROR=0` | `116,949 行 / 25,960,430 B`；`INFO=116,948`, `WARNING=1`, `ERROR=0` | **正常**（+379 行，新增非 INFO 为 **0**） |

---

## 2. 周期性签名复核（run75-MUST-1 / PR #624）

修复后窗口（当前构建 `9922aa0`，起于 `2026-12-24 09:51:53` 至 `2026-12-25 09:30:19`，运行 23h 38m）：

| 签名 / 事件 | 修复前（`3081bc5a` 故障窗 `12-24 05:49..09:17`） | 修复后（`9922aa0` 全窗截止 `12-25 09:30:19`） | 时间戳分布 |
|---|---:|---:|---|
| `_init_driver:474 - Appium 连接检测失败` | **500**（~25s 固定间隔） | **0** | 无 |
| `_init_driver:492 - 初始化 Appium Remote Driver 失败` | **10** | **0** | 无 |
| `_on_driver_reinit` | — | **3** | `12-24 21:36:31`、`12-25 00:08:56`、`12-25 00:18:54`（均首试成功） |
| `events.jsonl` 非 INFO | **2,030**（`E=1,020, W=1,010`） | **1**（`WARNING:driver.reinit.start`） | 仅 `2026-12-25T00:18:42+08:00`（距上次 598s 滑窗 `attempt_index=2`） |
| `events.jsonl` `driver.reinit.error` / `recovery.failed` / `driver.request_timeout` | `510` / `510` / `500` | **0** / **0** / **0** | 无 |

**严谨口径**：**该缺陷难复现 / 本轮未触发，修复路径未被真机演练**（PR #624 的指数退避与重复诊断去重分支未遇到连续失败样本）。不得据此判「已修复」，也不得据此判 FAIL。

---

## 3. 业务链路与命令链路只读观察

当前构建 `UShareIPlay.log` 业务 marker 证据（未向机器人发送任何主动命令）：

- `edit_row`：**15** 次（最新 `12-25 08:22:30` 成功设置房规 notice `U Share I Play`；`00:56:40` 更新房名 `听歌｜小酌旋律`）。
- `send_message`：**101** 次（最新 `12-25 09:08:08` 邀请入座公屏提示、`08:25:30` 入座成功、`08:22:47` notice 更新确认）。
- `_title_after_success`：**9** 次（最新 `12-25 00:56:42` 更新当前标题为 `小酌旋律`）。
- `Playback started`：**9** 次（最新 `12-25 00:49:48` `mode=playlist`）。
- `online_users`：**895 → 904** 次（快照 1→2 之间持续更新；`09:29:49 [C]User left: 𝐎𝐫𝐞𝐨.！🍪`）。
- **实时命令链路（被动观测）**：快照 2 捕获到 `status.json` `queue_size: 1`（`09:29:49`），随即在 `09:30:20` 日志中观察到完整闭环：
  - `collapse:384 - Collapsed seat panel`
  - `_log_seating_layout:26 - [FocusSeatObservation] ... 触发源: seat命令执行, 专注人数: 4`
  - `acquire:101 - [ui_lock] released: command:seat`
  - `send_screen_message:63 - Silent command suppressed screen message: Successfully took a seat @不约儿童~𝓨o🐏🐏`
  - `execute_command_messages:439 - 1/1 commands processed`
  - 随后 `09:30:21` 正常触发 `seat_expansion` 全量重扫。

注：`timers_running: false` 经查上游报告为 `12-24 11:25:50` 操作者主动执行静默 `/timer` 停用，非服务异常。

---

## 4. 远端纪律自检

- 仅向 `w1:p9`（仓库 shell）注入脚本 `/tmp/run76_smoke_check.py`，输出 `/tmp/run76_smoke_snap1.out` 与 `/tmp/run76_smoke_snap2.out`。
- 未向 `w1:p1`（`appium.sh`）、`w1:pB`（`run.sh`）、`w1:p3`（`tail -f`）、`w1:p5`（`watch adb`）、`w1:p6`（`sqlite_web`）注入任何内容。
- 未重启服务、未部署、未改远端文件或遗留物 `?? 200/260/300`。
- 未执行主动命令触发，未动代码/git。

---

## 5. 未验证项

1. **PR #624 退避与去重分支**：本轮未发生 Appium 断连/重连失败，**该缺陷难复现，修复路径未被真机演练**。
2. **定时任务 `radio_16` / `daily`**：因操作者已主动停用 timer（`timers_running: false`），未触发、未验证。
3. **主动 `/` 命令端到端触发**：本轮已通过真实用户的静默 `/seat` 命令被动验证命令闭环，未额外人工注入测试命令以免打扰线上房间。
4. **QQ 音乐「猜你喜欢」卡片 XML / Soul UI 肉眼截图**：未执行（避免切前台打扰线上房间）。
