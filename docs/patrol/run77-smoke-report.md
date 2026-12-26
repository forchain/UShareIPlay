# UShareIPlay run77 冒烟验收报告

- **轮次**：run77（Run `run_29c526aeffe7`，2026-12-26）
- **目标主机**：`tony@192.168.8.103`（`herdr --machine ushare-play-103`，仅向仓库 shell 面板 `w1:p9` 注入只读检查与 `.agent/commands` 静默探针）
- **远端构建**：`d7ededad70f504a38d7ca898a4995931eb562cac`（`v0.364.2`，PR #625，`fix(runtime): run.sh 与 appium.sh 异常退出自动重启守护，除非手动停服 (#625)`）
- **双快照窗口**：快照 1 `2026-12-26T09:19:08+08:00` → 快照 2 `2026-12-26T09:20:30+08:00`（间隔 **1m 22s**；叠加 run77 健康快照 `09:13:54` 累计观察窗 **6m 36s**，进程连续运行时长 **9h 59m 35s**）
- **总体结论**：**PASS-with-DEFER（基本功能全部正常，建议不进入修复链）**。Appium 与 SharePlay 全程在线且未重启，日志/事件零新增 W/E，业务链路新鲜，静默 `/info` 探针完整闭环；PR #625 异常自动拉起分支未被自然触发，属未验证观察项。

---

## 1. 逐项冒烟结果

| # | 冒烟项 | 状态 | 证据（双快照实测） |
|---|---|---|---|
| 1 | **服务在线** | **已证实（PASS）** | SharePlay 三件套在线（`2173751` `bash ./run.sh` / `2173784` `uv run ushareiplay` / `2173787` `.venv/bin/python3 .venv/bin/ushareiplay`，均起于 `Fri Dec 25 23:20:54 2026`）；Appium 三件套在线（`2173271` `./appium.sh` / `2173291` 看门狗 / `2173292` `node appium`，均起于 `Fri Dec 25 23:19:02..03 2026`）；`uiautomator2` `2176950`（起于 `Fri Dec 25 23:30:56 2026`）；`http://127.0.0.1:4723/status` 返回 `HTTP=200`、`ready: true`、`version: 2.13.1`；`adb devices -l` 双设备在线：`emulator-5554`（`WayDroid_x86_64_Device`, `transport_id:1`）与 `goldens-galaxy-note9.tail70818.ts.net:5555`（`SM_N960F`, `transport_id:68`）。 |
| 2 | **进程连续性**（头号项） | **已证实（PASS）** | 快照 1（`09:19:08`）→ 快照 2（`09:20:30`）期间，Appium 与 SharePlay 全部 7 个进程 PID 及 `lstart` **完全一致**，零重启；`artifacts/` 下名称 `>= 20261225-232056` 的目录数保持 **`COUNT=1`**（仅 `20261225-232056-6568bb09`），**未新增目录**。结合上游 run77 健康报告 §4，直接佐证 Dec 25 晚间序列（run76-N1）已结束，当前构建自 `23:20:54` 以来稳定连续运行近 10 小时。 |
| 3 | **日志健康** | **已证实（PASS）** | 主日志 `../logs/UShareIPlay.log` 持续增长：`309,364 B / 3,549 行`（`09:17:52`）→ `310,242 B / 3,562 行`（`09:19:49`，**+13 行 / +878 B**）；级别增量 `D+3, I+4, W+0, E+0, C+0`；全文件 `W=24 / E=1 / TB=0 / Application stopped=0 / logger 设置完成=2`；`chat.log` 同步增长 `466 → 468 行`（`09:19:39`）。周期性签名数 = **0**（见 §3）。 |
| 4 | **业务链路** | **已证实（PASS）** | `artifacts/20261225-232056-6568bb09/status.json` 实时新鲜（`09:20:30+08:00`）：`foreground_app: "Soul"`、`soul_ui_state: "InChatReady"`、双锚点 `["message_content", "input_box_entry"]`、`pipeline.ui_lock: "unlocked"`、`pipeline.queue_size: 0`、`party_id_current: "FM15321640"`、`timers_running: true`。`ui_lock` 全量配平（`UI_LOCK_IMBALANCE={}`，含本次 `command:info: 1/1`）。最近业务时间戳新鲜：`send_playing_message` `12-26 09:17:52`（`Hidden "夏雪 - 飞轮海 • 飞轮海 首张同名专辑 2006-09-15"`）、`Playback started` `12-26 09:01:05`（`mode=playlist, requester=Timer`）。`events.jsonl` 流式计数 `49,688 → 49,835 行`（**+147 行**），`LEVELS={'INFO': 49835}`、**非 INFO = 0**。 |
| 5 | **命令链路**（静默 `/` 探针） | **已证实（PASS）** | 向 `.agent/commands/1798247988109-1aa7b934.cmd` 原子投递只读静默指令 `/info`（未用 `:`，不打扰房间），**1s 内消费**并输出完整事件链：`agent.inject.received → queue.enqueue → queue.drain.start → command.received → command.dispatch (silent: true) → command.result (success: true, deferred: false, error: null) → queue.drain.end`；真实答复经 `Silent command suppressed screen message` 静默返回，包含：`播放模式: 随机播放`、`[歌单] 摸鱼时间 | 隔绝办公室嘈杂 (by Timer)`、`3人: Joyer(1号), Macaron(管理, 12号), 𝐎𝐫𝐞𝐨.！🍪(管理, 10号)`、`08:21, 58分钟`、`派对推荐: 关闭`、`定时器: 运行中，共 33 个`、`夏雪 - 飞轮海 • 飞轮海 首张同名专辑 • 2006-09-15 @Joyer`。 |
| 6 | **PR #625 守护运行态** | **在线 / 未触发（DEFER）** | 内嵌守护脚本 `2173271`（`./appium.sh`）与 `2173751`（`./run.sh`）均在正常宿主终端运行，父进程分别为交互式 shell `4183306` / `4183315`；`artifacts/` 无重复拉起痕迹（`COUNT=1`）。因本轮 `23:20:54` 以来未发生非 0/2 异常退出，守护自动拉起分支**未被触发/未验证**。 |

---

## 2. 进程连续性结论（本轮头号项）

- **已证实稳定连续，无重启风暴**：
  - `2026-12-26 09:13:54`（健康报告快照）→ `09:19:08`（冒烟快照 1）→ `09:20:30`（冒烟快照 2），SharePlay 三件套（`2173751`/`2173784`/`2173787`）与 Appium 三件套（`2173271`/`2173291`/`2173292`）PID 与 `lstart` 全部保持不变。
  - `artifacts/` 自 `20261225-232056` 起无任何新增目录（`COUNT=1`），`Application stopped=0`，`logger 设置完成=2`。
  - 与 run76-N1（Dec 25 22:32–23:20 部署过渡窗内的启动重试与人工停服）相比，当前实例已持续稳定运行近 10 小时。

---

## 3. 周期性签名结论

- **周期性 WARNING/ERROR 签名计数 = 0（已证实）**：
  - 冒烟窗口增量内 `W+0 / E+0 / TB+0`，`events.jsonl` 非 INFO = `0`。
  - 全运行文件 `UShareIPlay.log`（近 10 小时）中出现 `>= 2` 次的 W/E 归一化签名仅 4 条，均间隔数小时、属事件驱动，无固定周期：
    - `W:react_to_page:N - No events triggered, pressed back to exit unknown page`（3 次：`23:21:12`, `23:31:58`, `08:21:02`）
    - `W:_handle_occupied_seat:N - No occupant for seat N`（3 次：`00:29:08`, `03:59:09`, `08:26:11`）
    - `W:wait_for_element_clickable:N - close_button_N ... not found`（3 次：`03:59:35`, `08:23:32`, `08:27:21`）
    - `W:drawer_session:N - [online_drawer] state:scrape_online_users 打不开在线用户抽屉`（2 次：`01:18:11`, `02:42:32`）

---

## 4. 未验证项

1. **PR #625 异常退出自动拉起分支（run76-N2）**：当前实例运行平稳未崩溃，异常退避重启逻辑未被自然触发。
2. **`16:00 radio_16` 自然触发（run75-OBS-2）**：需等待下一次未被点歌保护拦截的 `16:00` 整点观测。
3. **QQ 音乐「猜你喜欢」XML dump / Soul UI 肉眼截图**：未执行（避免切前台打扰线上房间）。

---

## 5. 对「是否需要进入修复链」的明确建议

- **建议：不进入修复链（维持判定 B，继续观察即可）**。
- 理由：本轮冒烟 5 项实证全通过、零新增 W/E、零重启、零周期性签名、静默 `/info` 探针 1s 响应正常，基本功能未受影响；仓库当前 0 open issue / 0 open PR，无需要立即修复的缺陷。

---

## 6. 远端纪律自检

- 每次注入前均重新核对 `herdr --machine ushare-play-103 pane list`，仅向安全仓库 shell `w1:p9` 注入脚本 `/tmp/run77_smoke_check.py` 与静默 `/info` 探针，输出落 `/tmp/run77_smoke_snap1.out`、`/tmp/run77_smoke_probe.out`、`/tmp/run77_smoke_snap2.out`。
- 未触碰 `w1:p1`（`./appium.sh`）、`w1:pB`（`./run.sh`）、`w1:p3`（`tail -f`）、`w1:p5`（`watch adb`）、`w1:p6`（`sqlite_web`）、`w2:p1`（`ChainerTrader`）。
- 未执行服务重启、部署、git 变更或全量 `glob artifacts/2026*`；遗留物 `?? 200/260/300` 保持原样。
- **未**改代码、**未**合并、**未**启动子 agent。
