# run67 巡检报告（24h 日志复核 + 增量/构建段复核 + 周期性 WARNING 判定 + D1–D4 / M1–M3 / W1–W4 / P2-A~F / O1–O8 复验 + issue 巡检 + 修复链判定）

- 主控 task：`task_88f7ae08e344`；dispatch：`ctx_60ee813ec7ff`；run id：`run_f366bc761925`；轮次：run67（2026-12-21 08:3x–09:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-21 08:41:57 CST`**（官方窗口终点）→ 复检健康快照 **`2026-12-21 08:52:10 CST`**（间隔 **613s = 10m13s ≥10min**；详见 [run67-health-report.md](./run67-health-report.md)）。
- 本轮窗口：
  - **段 A（24h 全窗口）**：`12-20 08:41:57 → 12-21 08:41:57 CST`（86,400s，按日志记录时间戳裁剪）。
  - **段 B（增量窗口）**：run66 末次只读快照 `12-21 01:43:33 CST` → 本轮首轮快照，即 `12-21 01:43:33 → 08:41:57 CST`（**25,104s = 6h58m24s**）。
  - **段 C（当前构建段）**：当前构建启动 `12-21 01:25:20 CST` → 本轮首轮快照，即 `12-21 01:25:20 → 08:41:57 CST`（**26,197s = 7h16m37s**；首日志行 01:25:32、首事件 01:25:22）。运行构建 = **`e3f814592f78e2a6c4927d9aa035f3ff929bf200`（tag `v0.354.2`；`fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`）**。**段 B 是段 C 的子集**；`C_not_B = 01:25:20 → 01:43:33`（**1,093s = 18m13s**）。
  - **复检窗口（T1→T4）**：`08:41:57 → 08:52:10 CST`（**613s = 10m13s**）单列，不混入官方 A/B/C 统计，仅作健康与连续性证据（含中间只读快照 2 `08:46:15`、快照 3 `08:49:31`）。
- 构建分段与文件↔构建映射（按文件首末记录时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 核对）：
  - `UShareIPlay_2026-12-20_11-46-44.log`（#601）：全文件 3,535 行，`12-20 01:41:07 → 11:46:44`；A 内取 `08:41:57 → 11:46:44`（首条 08:4x，末条 11:46:44）。全文件分级 D1,406 / I1,770 / NONE262 / C34 / W58 / E5，TB 1（10:23:06 旧构建）。
  - `UShareIPlay_2026-12-20_22-03-14.log`（v0.352.4）：全文件 3,062 行，`12-20 11:47:20 → 22:03:14`，**A 内全量**；D1,355 / I1,519 / NONE110 / W26 / C51 / E1，TB 0。
  - `UShareIPlay_2026-12-21_01-22-02.log`（894e6185 / v0.353.2）：全文件 1,401 行，`12-20 22:04:52 → 12-21 01:22:02`，**A 内全量**；D543 / I708 / NONE97 / C34 / W15 / E4，TB 0。
  - `UShareIPlay.log`（当前 e3f8145 / v0.354.2）：`12-21 01:25:32 → 08:41:31`（快照 1 时 1,648 行）；**A 内全量 = C**；D615 / I830 / C27 / E1 / NONE174 / W1，TB 1（01:25:52 启动期已知瞬态）。
  - chat 分段：`chat_2026-12-20_01-39-47.log`（#600/#601 边界，A 内部分）、`chat_2026-12-20_11-46-37.log`（#601）、`chat_2026-12-20_22-03-04.log`（v0.352.4）、`chat_2026-12-21_01-14-55.log`（894e6185）、`chat.log`（当前 e3f8145）。
- events 文件↔构建映射（**仅 4 个明确列出的 run 目录**，逐行流式）：
  - `artifacts/20261220-014056-7a6c10db/events.jsonl`（#601；54,525 行 / 12,131,875 B，`12-20 01:40:56 → 11:46:42`）→ A 内取 `≥08:41:57` 部分 **13,648** 条。
  - `artifacts/20261220-114709-6ce7c764/events.jsonl`（v0.352.4；53,091 行 / 11,804,120 B，`12-20 11:47:09 → 22:03:46`）→ A 内全量 **53,091** 条。
  - `artifacts/20261220-220429-da1c68d2/events.jsonl`（894e6185；17,280 行 / 3,855,630 B，`12-20 22:04:29 → 12-21 01:24:56`）→ A 内全量 **17,280** 条（其中 C_not_B 不含该 run；跨构建边界 22:04 在 A 内）。
  - `artifacts/20261221-012522-095e1a05/events.jsonl`（当前 e3f8145；分析时 43,358 行 / 9,640,030 B，`12-21 01:25:22 → 08:44:04`）→ 按 `ts ≤ 08:41:57` 裁剪：A = C = **43,127**，C_not_B = **1,229**，B = **41,901**。
- 基线核对：远端 HEAD `e3f8145` / `main` / tag `v0.354.2` = `origin/main`；SharePlay PIDs `3953686/3953714/3953717`（01:25:20–21 起，**未重启**）；Appium PIDs `2880692/2880695`（Dec 17 22:08:50，未重启）；adb 双设备在线且探活 `rc=0`；远端遗留物 ` M appium.sh`、`?? 200/260/300` 保持原样；`room_state.json` 27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36 未变；`config.local.yaml` 2,258 B / 12-15 23:52:03 未变；`config.yaml:719 http_timeout: 90`。本地 HEAD `d98a3e3` = `origin/main`；仅未跟踪 `.commandcode/`（未触碰、未提交）。

---

## 0. 关键结论（本轮）

1. **周期性 WARNING 判定（核心）**：**无周期性/轮询驱动的 W/E【已证实】**。
   - 当前构建 C（7h16m37s）：主日志仅 **W=1 / E=1 / Traceback=1**；B（6h58m24s）：主日志 **W=1 / E=0 / TB=0**；C_not_B：**E=1 / TB=1 / W=0**；events C/B **全部 INFO**（C 43,127、B 41,901、C_not_B 1,229，non-INFO 全 0）。
   - C 的 **W=1** = `12-21 04:00:28 [W]_read_first_track:1257 - 读取歌单第一行失败: … 'By.id: com.tencent.qqmusic:id/item_layout' does not exist in DOM anymore`（04:00 `keyword_4` Timer 歌手模式读取歌单首行时 stale；`qq_music_ui_driver.py:1237-1258` 设计为可选信息降级，捕获后返回 `("","")`；随后 04:00:49 `Playback started: mode=singer, requester=Timer` 正常，**21s 内自愈**）。**孤立 1 次、非固定间隔、非轮询**（其余 6 个整点 Timer 02/03/05/06/07/08 均未出现）；判为**新观察项**，不满足 A 的周期性触发条件。
  - **复检窗口（08:41:57→08:52:10）新增 W ×2（均事件驱动、自愈，不影响判定）**：① `08:51:36 [W]_handle_occupied_seat:1288 - No occupant for seat 9`（Chainer 08:51:24 进房、座位 9 自动续约后 `seat_check:9` 瞬态；随后 collapse、锁释放）；② `08:51:44 [W]wait_for_element_clickable:114 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds`（`/admin 1` 确认框收起走 `close_button` 兜底成功：08:51:46 资料卡已收起、命令 success）。主日志 W 1→3、E/TB 仍 1；events 43,127→44,082 仍全 INFO；命令 11→13（+`/admin 1`、`/recommend off` 均 success）；`message.dispatch.screen` 仍 15 true / 0 false（新增 4 条 `suppressed`）。
   - C 的 **E/TB=1** = `12-21 01:25:52 [E]expand_rescan_and_collapse:787 - Error during expand_rescan_and_collapse: Traceback`（stale `userRoot`），仅出现在启动期 `seat_expansion` + 外部 `!stop` 暂停同刻（01:25:46 暂停 → 01:28:34 恢复）；run66 部署报告 §5-2 已记录；锁已释放（`end_held=0`），**此后 7h16m 无复发**；O7 = 未复发。
   - 段 A（24h）：主日志 W=100 / E=11 / TB=2、events 127,146（INFO 127,118 / WARNING 12 / ERROR 16）；全部 W/E/TB 落在旧构建历史（#601 / v0.352.4 / 894e6185 的 10:23–10:26 驱动故障、11:04–11:07 非就绪恢复循环、01:10–01:14 ADB 链路超时事故）或当前构建的上述 01:25:52 启动瞬态 + 04:00:28 单次 W；逐签名归一化后**无固定间隔/整点/轮询对齐**（见 §2.3）。
2. **段 A（24h）量化**：主日志 **n=8,403，D=3,498 / I=4,087 / NONE=572 / C=135 / W=100 / E=11 / Traceback=2**；events **127,146（INFO 127,118 / WARNING 12 / ERROR 16）**。events 非 INFO：`driver.request_timeout` WARNING ×3（09:08:29 / 10:17:03 / 20:18:16，均旧构建、非周期）、`driver.reinit.start` WARNING ×9、`driver.reinit.error` ERROR ×8、`recovery.failed` ERROR ×8；均对应旧构建历史故障/ADB 链路事故，#601/旧构建历史，**当前构建 C/B 全 0**。
3. **D1 / AC-LIVE（run66 P2-C 修复真机路径）：未触发 / 未验证**。当前构建 A/B/C：`Cannot seat ` = **0**；`cannot find input box entry after one retry, message not sent` = **0**；`input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds` = **0**；events `message.dispatch.screen` C=**15（全部 `sent:true`，`sent:false`=0）**，B 同 15/0；`message_len` 分布 `{24×2, 12×3, 19, 27×3, 11×2, 23×2, 17, 13}`，**无 57 字符 / `Cannot seat ...` 样本**；无对应 44–45s 遮挡空窗。旧构建 A 内 `sent:false`=5（11:25:38 len58、13:15:28 len57、16:19:27 len57、22:53:41 len57、22:54:24 len57；后两条为 run66 必修 P2-C 历史样本）。**不得写「已验证 / 已修复」**；资料卡关闭与公屏发送先后顺序因无样本亦**未验证**。复检窗口 08:51:24 Chainer 再次进房触发 `seat_check:9`，结果为 `No occupant for seat 9`（W，非 P2-C `Cannot seat` 分支），`message.dispatch.screen` 仍 15 true / 0 false，无 `cannot find input box entry after one retry`。
4. **D4 / M1 / W2（首个真机 `driver.request_timeout` + bounded_connection watchdog 样本）**：**仍未触发 / 未验证**。当前构建 C `driver.request_timeout`=0；主日志 `wall-clock budget`=0、`bounded_connection`=0、`Failed to write observability event`=0、`observability-writer`=0；`driver.reinit.start/ok/error`=1/1/0（唯一当前构建样本 = **01:28:34→01:28:44**，外部 `!stop` 恢复后 `get_page_source` reinit，`duration_ms=9871`，`recovery.reinitialized` **dispatch_s=0.0**、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`）；`recovery.failed/retry_failed/no_retry`=0/0/0。B 无任何 driver/recovery 事件。`state.ready` 无暂停 gap >300s（C max 174s 来自外部 `!stop`、B max 97s，`>300=0`）。**超时上界/5s 有界 quit 路径仍无真机样本**。
5. **D2（巡检脚本纪律 / 争用）**：本轮只读 **4 个明确列出的 run 目录 events**（168,254 行 / 37,431,655 B）+ **4 个主日志**（9,646 行 / 876,637 B）+ **5 个 chat**（1,737 行 / 136,028 B），合计 **38,444,320 B（≈36.7 MiB）**；全程逐行流式、内存有界（`maxrss=15,216 KB`），分析总耗时 **5.37s**（单进程，08:44:04 CST 执行）；**未全量 `glob artifacts/2026*` 内容**（仅 `ls -1dt artifacts/2026* | head -12` 取目录名 + 快照脚本经 `os.scandir("artifacts")` 取最新目录名）。执行窗口为早间低负载时段，窗口内无远端恢复/停滞（08:41–08:46 无 `driver.reinit.*`/`recovery.*` 新增、`state.ready` 持续推进）。争用因果无主机监控数据，仍**未证实/未排除**。
6. **D3（部署后运行态连续性，run66 末次只读快照 01:43:33 → 本轮快照 1 08:41:57）**：主日志 W 0→1（新增 04:00:28 `_read_first_track` 单次自愈 W）、E 1→1、TB 1→1（同一 01:25:52 已知启动瞬态）；events 1,229→43,127 **全 INFO**；`status.json` 收敛 `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `FM15321640`×2 + `timers_running: true`；SharePlay/Appium/uiautomator2 PID 未变（未重启）；`Application stopped`=0；`logger 设置完成`=2。**已证实连续健康（除新增单次自愈 W）**。
7. **Timer 运营态**：`timers_running: true`（快照 1–4）；当前构建 C `Triggering timer`=7：`keyword_2` 02:00:00.907、`keyword_3` 03:00:01.794、`keyword_4` 04:00:02.040、`keyword_5` 05:00:00.794、`playlist_6` 06:00:01.343、`playlist_7` 07:00:01.427、`playlist_8` 08:00:00.543（延迟 0.5–2.0s，均准点）；对应 10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）全部 `success:true`；C 另有 01:30:02 用户 `/seat` 业务拒绝（INFO，`User Macaron has no empty adjacent seat`）。A 内 23 次 `Triggering timer`（09:00–13:00、23:00–01:00、02:00–08:00；13:41:54 操作者 `/timer stop` 至 22:04 构建重启期间无整点触发；23:00:11 延迟 11s、其余 ≤3.3s），**无 >2 分钟延迟**。
8. **issue 巡检**：4 条只读查询全部 `[]`（open issue、带 `ready-for-agent` 不限 assignee、`assignee=forchain`+`ready-for-agent`、open PR 全部为空）；**本轮纳入开发计划的 issue 清单为空**；未切 gh 账号、未做 issue 写操作。
9. **判定：B（仅观察）**，**无必修项**。A 的 5 个触发条件均不成立（详见 §7.1）。

---

## 1. 判定规则与口径（沿用 run64/run65/run66 §1）

- **A 触发条件（任一）**：① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR；② Traceback 增长 / 当前构建新发 Traceback；③ 可复现功能缺陷或服务行为异常；④ 需要修的 open issue（含 ready-for-agent）；⑤ 服务进程健康但行为异常。**本轮重新判定，不沿用 run66 结论。**
- 签名归一化：数字替换为 `N`（`1.5` → `N.N`）；`Traceback` = 记录文本出现 `Traceback` 计 1（续行合并到上一时间戳）；事件级别按 `events.jsonl` 的 `level` 字段。
- 窗口边界：官方 A/B/C 统计终点固定为**首轮快照 08:41:57**；`08:41:57 → 复检快照` 为复检窗口，单列不混入官方统计。
- 操作者行为：`_console_input` 的 `!stop` 暂停/恢复、`/timer stop`、`/seat`、`/admin`、`:play` 等为服务既有交互，非本轮巡检注入；因果标【已证实/推断】。
- 停机口径：相邻记录间隔 >300s 且含 `Application stopped` 与下一次 `logger 设置完成` 为停机；`!stop` 暂停不计停机；`driver reinit` 不计进程停机；构建/部署切换单列。`logger 设置完成` 每启动 2 行；>2 表示恢复/重启。
- 暂停口径：`toggle_paused` / `_console_input !stop` / `Timer manager paused/resumed`；A 本轮共 3 次外部 `!stop` 暂停（23:21:25–23:22:22 57s；01:20:15–01:21:46 91s 旧构建；01:25:46–01:28:34 168s 当前构建），均不计停机。C_not_B `toggle_paused`=2 = 01:25:46 / 01:28:34。
- `LOCK_W_E`/`TB_IN_LOCK`：按时间顺序追踪 `[ui_lock] acquired/released`，W/E 或含 Traceback 记录落在持锁计数 >0 时计数；跨进程构建重启不沿用持锁状态（#601 文件在 11:46:44 结束于 `end_held=1`，属进程重启边界，非泄漏）。

---

## 2. 窗口统计

### 2.1 段 A（24h：`12-20 08:41:57 → 12-21 08:41:57`，86,400s）

| 来源/构建 | n | D | I | NONE | C | W | E | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay_2026-12-20_11-46-44.log` (#601，A 内部分 2,292 行) | — | — | — | — | — | — | — | — | 08:4x | 12-20 11:46:44 |
| `UShareIPlay_2026-12-20_22-03-14.log` (v0.352.4，A 内全量) | — | — | — | — | — | — | — | — | 12-20 11:47:20 | 12-20 22:03:14 |
| `UShareIPlay_2026-12-21_01-22-02.log` (894e6185，A 内全量) | — | — | — | — | — | — | — | — | 12-20 22:04:52 | 12-21 01:22:02 |
| `UShareIPlay.log` (e3f8145，A 内全量 = C) | 1,648 | 615 | 830 | 174 | 27 | 1 | 1 | 1 | 12-21 01:25:32 | 12-21 08:41:31 |
| **TOTAL（主日志 A，按时间裁剪）** | **8,403** | **3,498** | **4,087** | **572** | **135** | **100** | **11** | **2** | 12-20 08:4x | 12-21 08:41:31 |

- 说明：逐文件明细仅展示当前文件完整分级（快照脚本输出全量分级；前三个旧文件快照亦给了全文件分级见文首）；A 合计按逐行统计（`/tmp/run67_an.out`）。
- **A 段 W/E 签名聚合表**（归一化；按 A 计数降序；"C 计数"= 当前构建 C 是否仍出现；B 与 C 相同的 2 条 W/E 分别标出）：

| # | 级别 | 归一化签名（func - msg） | A 次数 | 时间点（分布） | **C 计数** | 归因/判定 |
|---:|---|---|---:|---|---:|---|
| 1 | W | `wait_for_element_clickable - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | 15 | 10:25:59, 10:35:16, 10:35:29, 10:37:27, 10:40:18, 10:43:41, 11:14:31, 11:14:39, 11:25:51, 13:14:00, 14:41:52, 15:50:54… | **0** | 旧构建用户进/返房与资料卡关闭回退；事件驱动；自愈 |
| 2 | W | `_handle_occupied_seat - No occupant for seat N` | 10 | 10:34:49, 10:37:08, 10:40:09, 10:43:16, 11:14:13, 13:13:52, 14:41:35, 15:50:36, 16:20:24, 22:51:53 | **0** | 旧构建座位检查瞬态；事件驱动 |
| 3 | W | `wait_for_element_clickable - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | 10 | 11:25:28, 11:25:38, 13:15:18, 13:15:28, 16:19:16, 16:19:27, 22:53:30, 22:53:41, 22:54:13, 22:54:24 | **0** | 旧构建 P2-C 资料卡遮挡输入框；事件驱动；run66 已修并部署 |
| 4 | W | `react_to_page - Soul room page missing message_content anchor for Ns (anchors=['input_box_entry']); attempting recovery` | 9 | 10:23:57, 11:04:37, 11:05:07, 11:05:36, 11:06:04, 11:06:33, 11:07:00, 11:07:29, 11:07:56 | **0** | 旧构建 #601 非就绪恢复循环；历史 |
| 5 | E | `_init_driver - 初始化 Appium Remote Driver 失败:` | 8 | 09:11:01, 09:12:04, 09:13:08, 10:23:06（#601）; 01:10:12, 01:11:15, 01:12:18, 01:13:24（894e ADB 事故） | **0** | 旧构建驱动故障历史（#601 + run66 验收记录的 ADB 链路事故）；当前构建 0 |
| 6 | W | `react_to_page - No events triggered, pressed back to exit unknown page` | 8 | 11:14:42, 11:14:44, 12:30:07, 15:51:05, 15:51:07, 23:21:03, 23:21:08, 01:21:58 | **0** | 旧构建未知页 press_back；事件驱动 |
| 7 | W | `react_to_page - Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page` | 7 | 11:04:40, 11:05:10, 11:05:38, 11:06:07, 11:06:35, 11:07:03, 11:07:31 | **0** | 旧构建 #601 历史，伴随 #4 |
| 8 | W | `send_message - cannot find input box entry after one retry, message not sent` | 5 | 11:25:38, 13:15:28, 16:19:27, 22:53:41, 22:54:24 | **0** | run66 P2-C 历史样本（旧构建）；当前构建 B/C=0 |
| 9 | W | `handle - Failed to find greet button` | 4 | 10:39:55, 16:20:25, 22:48:43, 22:54:26 | **0** | 旧构建事件驱动瞬态 |
| 10 | W | `wait_for_element_clickable - Clickable element online_users_close:cn.soulapp.android:id/ivClose not found within N seconds` | 4 | 11:14:26, 11:14:34, 15:50:49, 15:50:57 | **0** | 旧构建（#601/v0.352.4）事件驱动 |
| 11 | W | `wait_for_element_clickable - Clickable element close_button:cn.soulapp.android:id/ivClose not found within N seconds` | 4 | 11:14:28, 11:14:36, 15:50:52, 15:50:59 | **0** | 旧构建历史 |
| 12 | W | `_toggle - 未找到座位面板按钮，无法切到 '展开' 状态` | 3 | 11:14:40, 11:25:59, 15:51:02 | **0** | 旧构建历史（当前构建 `_toggle` 仅有 1 条 D 级「收起」01:25:52） |
| 13 | W | `click_element_at - Element went stale before click; skip this click attempt` | 2 | 10:27:25, 00:00:21 | **0** | run59-P2-2 历史样本（当前构建无新样本） |
| 14 | W | `send_message - Chat window was already open at start of send_message, closing it first` | 2 | 10:46:42, 11:50:17 | **0** | 旧构建业务分支告警 |
| 15 | W | `close_profile_card - [online_drawer] 未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复` | 2 | 11:14:39, 15:51:02 | **0** | 旧构建 #600 P2-B 失败分支历史 |
| 16 | E | `update_playback_info_cache - Error updating playback info cache: Traceback (most recent call last):` | 1 | 12-20 10:23:06 | **0** | 旧构建 #601 Traceback（run63 M2 修复前历史） |
| 17 | W | `try_enter_existing_party - 派对关闭了` | 1 | 12-20 10:23:33 | **0** | #601 历史 |
| 18 | W | `ensure_synced_on_return - Room profile not grounded, will retry on next return: Room title element or text not found` | 1 | 12-20 10:23:39 | **0** | #601 历史 |
| 19 | W | `send_playing_message - Failed to get song info: 'NoneType' object does not support item assignment` | 1 | 12-20 10:25:47 | **0** | #601 历史（M2 修复前） |
| 20 | W | `_classify - Update topic too frequently, hide edit topic dialog` | 1 | 12-20 10:25:53 | **0** | #601 历史 |
| 21 | W | `wait_for_element_clickable - Clickable element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 12-20 10:25:56 | **0** | #601 历史 |
| 22 | W | `wait_for_element - Element room_info_close:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 12-20 10:25:57 | **0** | #601 历史 |
| 23 | W | `wait_for_element - Element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | 1 | 12-20 10:26:00 | **0** | #601 历史 |
| 24 | W | `ensure_closed - close_drawer did not close room info window, falling back to press_back` | 1 | 12-20 10:26:00 | **0** | #601 历史 |
| 25 | W | `_flush_row - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | 1 | 12-20 10:26:01 | **0** | #601 历史 |
| 26 | W | `sweep - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 1 | 12-20 10:26:16 | **0** | #601 历史 |
| 27 | W | `_apply_snapshot - Seat identity conflict: '𝐎𝐫𝐞𝐨.！🍪' read on seats [N, N] in one observation; resolving to seat with stronger evidence` | 1 | 12-20 10:42:55 | **0** | #601 历史 |
| 28 | W | `_apply_snapshot - Seat N: clearing ghost duplicate of '𝐎𝐫𝐞𝐨.！🍪' (retained on seat N)` | 1 | 12-20 10:42:55 | **0** | #601 历史 |
| 29 | W | `verify_focus_consistency - Rescan is not self-consistent: N seats occupied but focus count is N (occupied: [N, N, N, N, N]); ledger reopened, will re-scan after Ns` | 1 | 12-20 10:42:57 | **0** | #601 历史 |
| 30 | E | `avatar_card - Seat N: tapping the avatar did not open a seat card within Ns` | 1 | 12-20 12:30:01 | **0** | v0.352.4 孤立 E（O1，未复发） |
| 31 | W | `send_playing_message - Failed to get song info: Failed to get playback info` | 1 | 12-21 01:14:25 | **0** | 894e6185 在 ADB 链路事故自愈时的伴随 W（旧构建，非当前构建） |
| 32 | E | `expand_rescan_and_collapse - Error during expand_rescan_and_collapse: Traceback (most recent call last):` | 1 | 12-21 01:25:52 | **1** | 当前构建 e3f8145 部署启动期瞬态（外部 `!stop` 同刻；O7 未复发） |
| 33 | W | `_read_first_track - 读取歌单第一行失败: Message: The element 'By.id: com.tencent.qqmusic:id/item_layout' does not exist in DOM anymore; …` | 1 | 12-21 04:00:28 | **1**（B=1） | **当前构建官方段唯一 W**：04:00 `keyword_4` Timer 歌手模式读歌单首行 stale；降级自愈（04:00:49 Playback started）；孤立非周期（复检窗口另有 08:51:36 `No occupant for seat N`、08:51:44 `close_button_N` 两条事件驱动 W×1，不在官方 A/C 统计内） |

- 合计核对：A W/E = 100 W + 11 E = 111；表内 W 求和 100、E 求和 11。C W 计数 = 2 条（#32 E + #33 W）；B = 仅 #33 W（01:25:52 的 #32 不在 B：B 起点 01:43:33）。
- **A 段 events**（4 个 run 目录，按 ts 裁剪）：total **127,146**（INFO 127,118 / **WARNING 12 / ERROR 16**）；非 INFO 28 条全在旧构建或当前构建启动窗口：
  - WARNING 12 = `driver.request_timeout` 3（09:08:29 `get_page_source` elapsed 90.09；10:17:03 `get_current_song_info` elapsed 105.859；20:18:16 `get_page_source` elapsed 127.316）+ `driver.reinit.start`（attempt≥2）9。
  - ERROR 16 = `driver.reinit.error` 8 + `recovery.failed` 8（#601 09:11–10:23 4 次 + 894e6185 01:10–01:13 ADB 链路事故 4 次）。
  - 事件计数：`app.start` 3、`driver.init.start/ok` 3/3、`driver.request_timeout` 3、`driver.reinit.start/ok/error` 15/7/8、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 7/8/7/0/0；`state.ready` 42,064、`state.snapshot` 42,230；`command.received/dispatch/result` 100/100/100（81 ok / 19 业务拒绝或历史失败）；`queue.drain.start/end` 73/73；`message.dispatch.screen` 94（true 89 / false 5）；`message.dispatch.suppressed` 182；`automation.post_party_create.signal` 42,065 / `fired` 1。
  - `state.ready` A：n=42,064，first 12-20 08:41:57，last 12-21 08:41:56，**max gap 492s**（10:14:54→10:23:06 #601 历史）、`>300=3`：492s、447s（09:06:58→09:14:25 #601）、391s（20:16:08→20:22:39 v0.352.4）；另有 253s（01:10:12→01:14:25 ADB 事故，旧构建 894e6185）、232s（11:04:14→11:08:06 #601）、205s（22:03:46→22:07:11 部署切换边界）、174s（01:25:52→01:28:46 当前构建外部 `!stop`）、145s（10:24:01→10:26:26 #601）等；`>90=19`、`>30=107`。**全部 >90s 均属旧构建故障/构建切换/外部暂停**。
  - `state.snapshot` A anchors：both 42,064；only `input_box_entry` 118；other（空）48。
  - A 命令 100 条（81 ok / 19 fail）：fail 为历史业务拒绝/失败（`/seat` 无相邻空位、座位面板展开失败、`你已经是管理员了` 等）；screen false 5 见上。

### 2.2 段 B / 段 C / C_not_B（官方，至 08:41:57）

| 范围/来源 | n | D | I | NONE | C | W | E | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **段 B** `UShareIPlay.log`（01:43:33→08:41:57） | **1,314** | 518 | 679 | 96 | 20 | **1** | **0** | **0** | 12-21 01:43:4x | 12-21 08:41:31 |
| **段 C** `UShareIPlay.log`（01:25:20→08:41:57） | **1,648** | 615 | 830 | 174 | 27 | **1** | **1** | **1** | 12-21 01:25:32 | 12-21 08:41:31 |
| **C_not_B**（01:25:20→01:43:33） | **334** | 97 | 151 | 78 | 7 | **0** | **1** | **1** | 12-21 01:25:32 | 12-21 01:43:33 |
| chat.log 段 B / C / C_not_B（行） | 211 / 225 / 14 | — | — | — | — | 0 | 0 | 0 | — | — |

- **当前构建 C 段全部 2 条 W/E 明细（B 仅含 #2）**：

| # | 时间（CST） | 级别 | 位置 | 摘要 | 归因/伴随 |
|---:|---|---|---|---|---|
| 1 | 12-21 01:25:52 | E | `expand_rescan_and_collapse:787` | Error during expand_rescan_and_collapse: Traceback | 启动期 `seat_expansion` + 外部 `!stop`（01:25:46 暂停）同刻；stale `userRoot`；锁已释放（`end_held=0`）；快照 2/3 无复发（O7） |
| 2 | 12-21 04:00:28 | W | `_read_first_track:1257` | 读取歌单第一行失败: QQ 音乐 `item_layout` StaleElementReferenceException | 04:00 `keyword_4` Timer 歌手模式（Lofi Girl）「全部播放」后读首行；可选信息降级（`qq_music_ui_driver.py:1237-1258` 捕获返回空串）；04:00:49 `Playback started: mode=singer` 成功；孤立 1 次、自愈 |

- **C/B/C_not_B events**（`artifacts/20261221-012522-095e1a05/events.jsonl`，按 ts 裁剪）：
  - **C**：total **43,127**，**全 INFO**（WARNING 0 / ERROR 0）；`app.start` 1、`driver.init.start/ok` 1/1、`state.ready` 14,341、`state.snapshot` 14,346、`command.received/dispatch/result` 11/11/11（10 ok / 1 业务拒绝）、`command.retry` 0、`queue.drain.start/end` 11/11、`queue.enqueue` 0、`message.dispatch.screen` 15（true 15 / false 0）、`message.dispatch.suppressed` 22、`automation.post_party_create.signal` 14,341 / `fired` 0、`driver.request_timeout` 0、`driver.reinit.start/ok/error` 1/1/0、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 1/0/1/0/0。
  - **B**（≥01:43:33）：total **41,901**，**全 INFO**；`state.ready` 13,938、`state.snapshot` 13,940、`command.*` 10/10/10（10 ok）、`queue.drain` 10/10、`message.dispatch.screen` 15（true 15 / false 0）、`suppressed` 20、`signal` 13,938 / `fired` 0；**无任何 driver/recovery 事件**（唯一恢复 01:28 在 B 之前）。

#### C_not_B（01:25:20→01:43:33）
- total **1,229**，**全 INFO**；`app.start` 1、`driver.init.start/ok` 1/1、`driver.reinit.start/ok/error` 1/1/0、`recovery.reinitialized/failed/retry/retry_failed/no_retry` 1/0/1/0/0、`state.ready` 404（first 01:25:52，last 01:43:33，max gap 174s，`>30=3`、`>90=1`、`>300=0`）、`state.snapshot` 407（both 404 / other 3）、`command.*` 1/1/1（01:30:02 `/seat` 业务拒绝，INFO）、`queue.drain` 1/1、`message.dispatch.screen` 0、`suppressed` 2。

#### 当前构建关键事件与样本
- **启动**：01:25:22 `app.start` / `driver.init.start`，`driver.init.ok` 后 01:25:32 `logger 设置完成`×2、`Loaded 33 timers`×2、`Timer manager started`；01:25:34 `ui_lock acquired: seat_expansion`；01:25:46 外部 `_console_input:173 - !stop` → `toggle_paused:324 - paused: True` + `Timer manager paused`；01:25:52 `_process_events_once:721 - Stopping event processing: runtime is paused by !stop` + `expand_rescan_and_collapse` E/TB + `[D]_toggle:295 - 未找到座位面板按钮，无法切到 '收起' 状态`（01:25:52）；01:25:52 `ui_lock released: seat_expansion`；01:28:34 外部 `!stop` → `paused: False` + `Timer manager resumed`；01:28:34 `driver.reinit.start {trigger_method=get_page_source, op=read, blocked_seconds=0.009, attempt_index=1}`；01:28:44 `driver.reinit.ok {duration_ms=9871}` → `recovery.reinitialized {method=get_page_source, op=read, retry=true, blocked_s=0.009, dispatch_s=0.0, elapsed_s=9.881}` → `recovery.retry` → `_on_driver_reinit:527 Driver reinitialized and propagated to subscribers`；01:28:46 `state.ready` 恢复；01:28:48 `ui_lock acquired: seat_expansion`，01:29:29–30 重扫成功结束。
- **C `state.ready` 分布**：n=14,341，first 01:25:52，last 08:41:56，max gap **174s**（01:25:52→01:28:46，外部 `!stop` 暂停窗），`>30=21`、`>90=2`（174s、97s 03:00:01→03:01:38 Timer 工作窗）、`>300=0`。其余 >30s gaps：89s（08:00:00→08:01:29）、80s（08:02:56→08:04:16）、59s（01:28:46→01:29:45 重扫）、58s（04:00:04→04:01:02）、57s（02:00:03→02:01:00）、54s（05:00:02→05:00:56）、53s（06:00:01→06:00:54）、53s（07:00:01→07:00:54）、50s（01:40:49→01:41:39）、46s、45s×3、44s、43s、42s 等 —— 均为整点 Timer / 用户进出 / 座位重扫工作窗，**无 44–45s 的 P2-C 遮挡空窗可归因**（同期无 `input_box_entry` 警告）。
- **C `state.snapshot` 锚点**：both 14,341；only `input_box_entry` 0；other 5（短瞬态；无持续非就绪）。
- **B `state.ready`**：n=13,938，first 01:43:33，last 08:41:56，max gap **97s**（03:00:01→03:01:38），`>30=18`、`>90=1`、`>300=0`。top gaps 全为整点 Timer（97/89/80/58/57/54/53/53s）及用户/聊天窗口 42–46s。
- **C `message.dispatch.screen`**：**15 条全部 `sent:true`，`sent:false`=0**；`message_len` = 24, 12, 19, 27, 11, 23, 17, 27, 12, 27, 11, 24, 13, 23, 12（无 57）。**无 `Cannot seat ...` 样本**。
- **C 命令**：11 条 = 10 ok / 1 fail；fail = 01:30:02 `/seat` `User Macaron has no empty adjacent seat`（业务拒绝，INFO）；Timer 命令 10 条（3 keyword + 6 playlist + 1 singer）全部 success；`command.retry`=0。

#### 复检窗口增量（快照 1→4：08:41:57→08:52:10，613s；单列不混入官方 A/B/C）
- 快照 1→2→3：主日志 1,648→1,649→1,650 行（+2 行 I；mtime 08:44:53/08:48:58）；events 43,127→43,592→43,937 全 INFO；`state.ready` 14,341→14,496→14,611。
- 快照 3→4（08:49:31→08:52:10）：主日志 1,650→1,768 行 / 160,847 B / mtime 08:51:58；levels D672 I887 C30 E1 NONE175 **W3**（+2 W）、TB1；events 43,937→44,082 全 INFO；commands 11→13（12 ok / 1 fail；新增 `08:51:46 admin` `Invited Chainer as administrator @Chainer`、`08:51:47 recommend` `派对推荐已设置为: 关闭 @Chainer`）；`message.dispatch.suppressed` 22→26；`message.dispatch.screen` 仍 15 true / 0 false；`state.ready` 14,611→14,655（last 08:52:10，max gap 174s，`>30=22`、`>90=2`、`>300=0`）；`state.snapshot` 14,661（both 14,655 / other 6）；locks `ui_lock` 67→76 对（76/76，`end_held=0`）、`chat_backfill` 17→19 对（19/19）；chat 233→236 行（18,154 B，mtime 08:51:50）。
- 触发链：08:51:24 在线用户 5→6，`Chainer` 进房 → 自动续约座位 9（level 9，9h）→ `seat_check:9` 展开面板 → 08:51:36 `[W]_handle_occupied_seat:1288 - No occupant for seat 9` → collapse/释放锁 → 08:51:37–46 `/admin 1`（`manager_invite`→`confirm_invite`；08:51:44 `close_button_1` 1.5s 等待超时 W → 08:51:45 点击 `close_button` 兜底 → 08:51:46 `dismiss_admin_confirm`、`close_profile_card:676 资料卡已收起` → admin success）→ `/recommend off` success → 08:51:48 greet 成功（`Sent greeting message`）→ 08:51:51–55 `chat_backfill` → 08:51:56–58 `input_drawer` 关闭。无 ERROR/Traceback/失败命令。
- **锁**：C `ui_lock` 67/67、`end_held=0`、`over=0`、`under=0`；`chat_backfill` 17/17；B `ui_lock` 55/55、`chat_backfill` 14/14；`we_in_lock` C=2（E 01:25:52 + W 04:00:28，均在工作锁内）、B=1（W 04:00:28）；无锁泄漏。
- **C Traceback/TB**：仅 01:25:52 启动期 `expand_rescan_and_collapse` stale `userRoot`（`use_cases.py:750` → `_scan_all_rows_expanded:664` → `seat_panel_driver.py:215/162/186` → `seat_panel_reader.py:202 _desk_bounds`：`StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`）；此后 7h16m 未复发。

### 2.3 周期性 WARNING 判定（重点）

- **官方当前构建 C/B：无任何固定间隔/轮询驱动的 WARNING/ERROR【已证实】**。
  - C 仅 1 条 W（04:00:28 `_read_first_track`）与 1 条 E（01:25:52 `expand_rescan_and_collapse`）；B 仅 1 条 W（04:00:28）。events C/B/C_not_B **全部 INFO**（non-INFO=0）。
  - 04:00:28 W 由 04:00 整点 `keyword_4` Timer 触发（`_timer_loop:126 - Triggering timer keyword_4 at 2026-12-21 04:00:02.040065` → QQ 音乐搜 Lofi Girl → 选歌手 tab → 点「全部播放」→ 读首行 stale），其余 6 个整点 Timer（02:00/03:00/05:00/06:00/07:00/08:00）均未触发同签名；**单次、事件驱动、无固定间隔/轮询对齐**。
  - 01:25:52 E/TB 由部署启动期 `seat_expansion` 重扫与外部 `!stop`（01:25:46）交叉触发；**单次、自愈**。
  - C 的 `state.ready` >30s gaps 与整点 Timer/用户进出一一对应（整点 53–97s 工作窗），非轮询 W。
- **A（24h）W/E 判定**：A 的 111 条 W/E（100 W + 11 E）= 当前构建 C 2 条 + 旧构建历史 109 条；历史签名均为事件驱动/旧构建故障/业务告警（逐个见 §2.1 表）。旧构建 #601 11:04:37–11:07:56 的 `react_to_page` 非就绪恢复循环是历史事件驱动簇（恢复后停止；当前构建 0），其余无等间隔成串。**A 无周期性/轮询驱动 W/E【已证实】**。
- **复检窗口（08:41:57 → 快照 2 08:46:15 → 快照 3 08:49:31 → 快照 4 08:52:10）**：快照 1–3 主日志 W=1 / E=1 / TB=1；快照 4 W=3（+08:51:36 `No occupant for seat 9`、+08:51:44 `close_button_1` 1.5s 等待；均为单次事件驱动、自愈）E=1 / TB=1；events 43,127→43,592→43,937→44,082（全 INFO）；`state.ready` 推进正常（14,341→14,496→14,611→14,655）；`Online users count mismatch` C/B=0。新增 2 条 W 与 04:00:28 W 相同——**同签名历史反复出现但由用户进房/命令事件触发，非固定间隔/整点/轮询**。
- **判定：A 条件①（官方窗口内周期性/轮询驱动 W/E）不成立。**

### 2.4 停机、暂停、可用性与 `state.ready`

- **非计划停机**：A/B/C 均**无**（`Application stopped`=0；SharePlay PIDs `3953686/3953714/3953717` 自 01:25:20–21 未变；Appium PIDs `2880692/2880695` 未变；`logger 设置完成` C=2、A=6=3 次启动×2）。C 段可用性 26,197s 内 100.00%。A 的 3 次构建/部署切换（#601 运行中进入窗口；11:46→v0.352.4；22:04→894e6185；01:25→e3f8145；`logger 设置完成` A=6 = 3 次新启动×2）为单列构建切换，非计划停机。
- **暂停（外部操作者 `!stop`）**：A 内 3 次：23:21:25–23:22:22（57s，894e6185）、01:20:15–01:21:46（91s，894e6185）、01:25:46–01:28:34（168s，当前构建 e3f8145；`_console_input`+`toggle_paused`+`Timer manager paused/resumed`）；C_not_B/C 仅 01:25:46 那次；按口径**不计停机**。C 的 174s `state.ready` gap 与暂停窗口吻合。
- **Timer**：`timers_running: true`（快照 1/2/3）；`Timer manager started` A=3、stopped A=1（12-20 13:41:54 操作者 `/timer stop`，历史）、C=1 / stopped=0；`Loaded 33 timers` C=2（启动加载 + startup 各 1 行，非重启）。C `Triggering timer`=7 全部准点（延迟 0.5–2.0s）；A 23 次整点触发（见 §0 第 7 条，23:00:11 延迟 11s 为当日唯一 >3.3s；无 >2 分钟）。
- **`state.ready` 汇总**：

| 范围 | n | first | last | max gap | >30s | >90s | >300s |
|---|---:|---|---|---:|---:|---:|---:|
| A（24h） | 42,064 | 12-20 08:41:57 | 12-21 08:41:56 | **492s**（#601 10:14:54→10:23:06 历史） | 107 | 19 | **3**（全旧构建历史） |
| C（01:25:20→08:41:57） | 14,341 | 01:25:52 | 08:41:56 | **174s**（外部 `!stop`） | 21 | **2**（174s 暂停、97s Timer） | **0** |
| B（01:43:33→08:41:57） | 13,938 | 01:43:33 | 08:41:56 | **97s**（03:00 Timer 工作窗） | 18 | **1**（97s） | **0** |
| C_not_B（01:25:20→01:43:33） | 404 | 01:25:52 | 01:43:33 | **174s**（外部 `!stop`） | 3 | 1 | 0 |
| 复检窗口至快照 4（累计自 01:25:52，08:41:57→08:52:10 新增 314 条；含中间快照 2/3） | 14,655 | 01:25:52 | 08:52:10 | **174s**（暂停） | 22 | **2**（174s、97s） | **0** |

### 2.5 新签名扫描（B/C + 复检窗口）

| 时间 / 签名 | 级别 | 归因 / 定性 |
|---|---|---|
| `08:51:36 _handle_occupied_seat - No occupant for seat N` | W ×1（复检窗口） | Chainer 进房座位检查瞬态；历史同签名（A=10 旧构建）；自愈（collapse/锁释放） |
| `08:51:44 wait_for_element_clickable - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N seconds` | W ×1（复检窗口） | `/admin 1` 确认/资料卡关闭 1.5s 等待超时 → `close_button` 兜底成功；历史同签名（A=15 旧构建）；自愈 |
| `04:00:28 _read_first_track - 读取歌单第一行失败: ... 'By.id: com.tencent.qqmusic:id/item_layout' ...` | W ×1 | **当前构建新签名变体**（历史 #600 同函数为 StaleObjectException）：Timer 歌手模式读歌单首行 stale，可选信息降级，04:00:49 播放成功；孤立、自愈；**观察项** |
| `01:25:52 expand_rescan_and_collapse - Error during ...: Traceback`（stale `userRoot`） | E ×1 / TB ×1 | 部署启动期 + 外部 `!stop` 交叉；锁已释放；未复发（O7）；**观察项** |
| `driver.request_timeout` / `bounded_connection` / `wall-clock budget` / `Failed to write observability event` / `observability-writer` | — | C/B=0（A 仅旧构建 request_timeout 3）；无 watchdog 样本 |
| `driver.reinit.start/ok`、`recovery.reinitialized/retry`（01:28:34–44） | INFO | 当前构建唯一恢复样本（外部 `!stop` 恢复后），`dispatch_s=0.0`、`blocked_s=0.009`、`elapsed_s=9.881`；无 error/failed/retry_failed |
| `message.dispatch.screen sent:false` | — | C/B=0（A=5 全旧构建历史，含 run66 P2-C 两点） |
| `room_name_in_dialog`（C=8，B=7） | D | 正常瞬态（01:29:41 not found 2s；其余 found）；D 级观察 |
| `_toggle:295 未找到座位面板按钮，无法切到 '收起' 状态`（C=1，01:25:52） | D | 启动/暂停同刻瞬态；`_toggle` W C/B=0 |
| `Online users count mismatch`（C/B=0，A=11） | D | 本轮当前构建未出现；A 旧构建历史 |
| `未找到座位面板按钮`、`StaleElementReferenceException`、`userRoot` | — | 见上（C 3 条 StaleElement = 2 条 userRoot 异常链 + `_read_first_track` 的 stale 文本；B=1） |

- **无当前构建全新（run66 未出现过）的 events 事件名/未知前缀**（`unknown_prefix=[]`）；官方 C/B 无新增 W/E 签名（复检窗口新增 3 条 W：`_read_first_track` 04:00:28、`No occupant for seat N` 08:51:36、`close_button_N` 08:51:44，均为历史同名函数签名/变体，事件驱动自愈）。

### 2.6 chat 日志复核

- 段 A chat n=1,189（I659 / C38，W=0 / E=0）；段 C n=225（I127 / C3，W/E 0）；段 B n=211（I120 / C2）；段 C_not_B n=14。chat.log 持续增长（快照 1 225 行 / 17,277 B / mtime 08:37:29 → 快照 2 233 行 / 17,932 B / 08:45:29 → 快照 3 同 → 快照 4 236 行 / 18,154 B / mtime 08:51:50）。
- C/B 内 `礼物|Gift|谢谢` 仅 1 行：`08:23:51 [I] 【派对通行证】您已完成收到1个大于等于8soul币的礼物，获得经验值10…`（系统通行证提示，非用户礼物/机器人致谢）；主日志 C/B `Gift received`=0、`Enqueued thank-you`=0。**O4 跨批去重无样本（未验证）**。

---

## 3. 分项分析

### 3.0 D1–D4 遗留项

| 编号 | 本轮要验证的可观测点 | 官方 C/B 结果 | A / 复检 | 结论（标注） |
|---|---|---|---|---|
| **D1** | `AC-LIVE`：P2-C 修复真机路径（`Cannot seat ...` 卡关闭后发出；`sent:true`；无 `cannot find input box entry after one retry` / `sent:false`；无 44–45s 空窗） | `Cannot seat `=0；`cannot find input box entry after one retry`=0；`input_box_entry … not found within 10 seconds`=0；`message.dispatch.screen` C/B=15 全 `sent:true`、`sent:false`=0；`message_len` 无 57；无 44–45s 遮挡空窗 | A 旧构建 `sent:false`=5（11:25:38/13:15:28/16:19:27/22:53:41/22:54:24）、`cannot find…`=5、`input_box_entry`=10 | **未触发 / 未验证**：当前构建无同等级/低等级返房占座样本；08:51 Chainer 进房走 `No occupant`（非 `Cannot seat`）；**不得写「已验证/已修复」**；资料卡关闭→发送顺序未验证 |
| **D2** | `AC-CONTENTION`：巡检脚本纪律 | 见 §4/健康报告 §4：4 run 目录 + 4 主日志 + 5 chat；events 168,254 行 / 37,431,655 B、主日志 9,646 行 / 876,637 B、chat 1,737 行 / 136,028 B，合计 **38,444,320 B**；流式、`maxrss=15,216 KB`；耗时 5.37s；未全量 glob 内容 | 08:44 执行；窗口内无远端恢复/停滞 | **已证实按纪律执行**；争用因果无主机监控，**未证实/未排除** |
| **D3** | `AC-PROD`：run66 末次快照 01:43:33 → 本轮快照 1 连续性 | 主日志 W 0→1（04:00:28 单次自愈）、E 1→1、TB 1→1；events 1,229→43,127 全 INFO；`status.json` 收敛 `InChatReady`+双锚点+unlocked+queue0+FM15321640×2+timers true；PIDs 未重启；`Application stopped`=0；`logger 设置完成`=2 | 快照 2/3 同状态；无新 W/E | **已证实连续健康**；复检窗口 T1→T4 events 43,127→44,082 全 INFO、W 1→3（+2 事件驱动自愈 W）、commands 11→13（+2 ok）、locks 76/76、chat_backfill 19/19 |
| **D4** | 首个真机 `driver.request_timeout` / `bounded_connection` watchdog 样本 | C `driver.request_timeout`=0；`wall-clock budget`=0、`bounded_connection`=0、`Failed to write observability event`=0、`observability-writer`=0；C `driver.reinit.start/ok/error`=1/1/0；`recovery.reinitialized/failed/retry/retry_failed/no_retry`=1/0/1/0/0；B 无 driver/recovery 事件 | A `driver.request_timeout`=3（旧构建 09:08:29 / 10:17:03 / 20:18:16，90.09 / 105.859 / 127.316s）；唯一当前构建恢复 01:28:44 `dispatch_s=0.0`、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`；C `state.ready` 无暂停 gap >300s（max 174s 外部暂停；B max 97s） | **未触发 / 未验证（禁止写已验证）**；纯外部 `!stop` 恢复样本 `dispatch_s=0.0`【已证实】；watchdog/超时上界未验证 |

### 3.1 M1（#602，驱动恢复链有界化）

- C/B：`driver.request_timeout`=0、`recovery.failed/retry_failed/no_retry`=0/0/0；当前构建唯一真实恢复样本（01:28:34–44，由外部 `!stop` 恢复触发）`driver.reinit.start`（attempt 1，`blocked_seconds=0.009`）→ `driver.reinit.ok`（`duration_ms=9871`）→ `recovery.reinitialized`（**`dispatch_s=0.0`**、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`）→ `recovery.retry`；`state.ready` gap 174s 属暂停窗（非故障），B max 97s；无 >300s。
- 结论：**恢复成功 / dispatch_s≈0 / 无 failed/retry_failed / gap<300s 已证实**（仅外部暂停触发的普通 reinit）；**`driver.request_timeout`（Urllib3TimeoutError）路径与 BoundedAppiumConnection watchdog 超时上界无真机样本 → 未触发/未验证**。

### 3.2 M2（#603，`update_playback_info_cache` None 保护）

- C/B：`NoneType`=0、`does not support item assignment`=0、`Error updating playback info cache`=0、`Failed to get song info`=0、`Failed to get playback info`=0；Traceback=0（B）。A=2 / 2 / 1 / 2 / 1 均旧构建历史（#601 10:23:06、10:25:47；894e6185 01:14:25 伴随 ADB 事故）。
- 结论：**未复发（当前构建全 0）；无触发样本 → 未验证**。

### 3.3 M3（#604，`diagnose_connection_error` 区分 W3C）

- C/B：`无法连接到 Appium 服务器`=0、`Appium 会话诊断`=0、`设备/ADB 链路`=0、`初始化 Appium Remote Driver 失败`=0；A=4/4/4/8 均旧构建历史（#601 09:11–10:23 + 894e6185 01:10–01:13 ADB 事故）。01:28 reinit 成功，无会话创建失败样本。
- 结论：**未复现 / 未验证（无会话创建失败样本）**。

### 3.4 W1–W4

| 编号 | 触发条件 | 官方 C/B | A / 复检 | 本轮结论 |
|---|---|---|---|---|
| **W1** | `invite_user_to_seat` HTTP 90s Read timeout | C/B `HTTPConnectionPool`=0、`Read timed out`=0 | A=0（该签名历史样本 00:55:12 已在 A 窗口外） | **未复现（本轮 24h 无样本）** |
| **W2** | `driver.request_timeout` WARNING（op=read，elapsed≈90s） | **C/B=0** | A=3（events：09:08:29 get_page_source 90.09；10:17:03 get_current_song_info 105.859；20:18:16 get_page_source 127.316），均旧构建；非周期 | **本轮未命中；无周期性** |
| **W3** | 整点 Timer 延迟 >2 分钟 | `Triggering timer` C=7：02:00:00.907 / 03:00:01.794 / 04:00:02.040 / 05:00:00.794 / 06:00:01.343 / 07:00:01.427 / 08:00:00.543（延迟 0.5–2.0s）；对应 10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）全部 success；01:30 `/seat` 业务拒绝（INFO） | `timers_running: true`；A 23 次整点触发全部 ≤11s（23:00:11），13:41:54–22:04 操作者停用 Timer 期间无触发；无 >2 分钟 | **已核验（准点触发；命令 success）；无延迟 >2 分钟** |
| **W4** | 无暂停 `state.ready` gap >300s | C max 174s（外部 `!stop` 暂停窗）/ B max 97s（Timer 工作窗）；`>300=0` | A >300=3 均旧构建历史（492/447/391s）；当前构建 174s 属 `!stop` 暂停 | **未命中（无暂停 gap <300s【已证实】）** |

### 3.5 六项 P2（run61 #601 修复）复验

| 项 | 新 marker（当前构建 C/B） | 旧签名（当前构建 C/B） | 本轮结论 |
|---|---|---|---|
| **P2-A** 暂停/swipe 降级 | `Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0；C 外部 `!stop` 暂停 01:25:46–01:28:34（168s）未触发扫描中止 | `Error performing swipe`=0、`_perform_swipe`=0（A=0） | **暂停发生且正常恢复；swipe 降级 marker 未出现 → 未复现/未验证** |
| **P2-B** 邀请 stale 重试 | `点击邀请按钮失败，重新定位后重试一次`=0、`重试点击邀请按钮失败`=0；`StaleObjectException`=0 | `未找到座位面板按钮` C=1（01:25:52，**D 级** `_toggle:295`，非 W）；`_toggle` W C/B=0 | **retry 路径无样本 → 未验证；`_toggle` W=0【已证实】** |
| **P2-C** 输入框入口重试 | **`cannot find input box entry after one retry, message not sent`=0**；`runtime paused, message not sent`=0；`message.dispatch.screen sent:false`=0 | 旧 E `cannot find input box entry, might be in loading`=0；`input_box_entry … not found within 10 seconds`=0 | **当前构建未复发（A 旧构建 5 次历史）；复检窗口 Chainer 进房走 `No occupant` 分支、无 P2-C marker；修复真机路径未触发 → 未验证（见 D1）** |
| **P2-D** resume 重连重试 | `runtime paused, message not sent`=0；`Failed to switch to Soul app`=0；01:28:34 外部 `!stop` 恢复后 `driver.reinit.start/ok`（attempt 1，9,871ms）+ `recovery.retry` | 无 `switch_to_app` 失败样本 | **resume 触发的 reinit 成功样本存在（01:28，INFO）；失败/重试降级 marker 未复现 → 未验证** |
| **P2-E** QQ 音乐搜索入口回退 | `Opened QQ Music search page via search box`=0、`Search entry not found on QQ Music home page`=0 | `Element search_entry`=0、`Failed to query music in playlist`=0；C `Playback started`=7（均 requester=Timer）、`Playback failed`=0、`Playback rejected`=0 | **未复现（首试成功）/ 回退分支未验证** |
| **P2-F** 补漏锚点归一 | `补漏锚点未找到，保留已派发账本`=0 | `达到最大滑动次数` C/B=0（A=1 旧构建）；`chat_backfill` C 17/17、B 14/14 平衡 | **未复现 / 未验证（无锚点丢失样本）** |

### 3.6 O1–O8 遗留观察项

| 编号 | 本轮结果 | 结论 |
|---|---|---|
| **O1** `avatar_card` E 是否复发/周期化 | C/B=0；A=1（12-20 12:30:01，v0.352.4 旧构建）；无伴随持续非就绪/座位识别异常；无 TB 关联 | **未再复发；观察项维持（不升级）** |
| **O2** P2-C 新 marker 频率 | C/B=0（`cannot find input box entry after one retry`=0、`sent:false`=0、`input_box_entry` 10s=0）；A=5 全旧构建（含 run66 两点 22:53:41/22:54:24）；复检窗口 Chainer 进房走 `No occupant` 分支、screen 仍 15 true / 0 false、suppressed +4（静默 /admin /recommend 回执） | **当前构建无复发；不升级** |
| **O3** Timer 运营态 | `timers_running: true`；`Timer manager started` C=1 / stopped=0；7 次整点触发准点；10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）全部 success；01:30 `/seat` 业务拒绝 INFO；外部 `!stop` 暂停/恢复正常 | **正常；整点触发准点** |
| **O4** run59-P2-1 礼物同款跨批去重 | C/B `Gift received`=0、`Enqueued thank-you`=0；chat C/B 仅系统通行证提示 1 行；A `Gift received`=3、`Enqueued thank-you`=3（旧构建历史） | **当前构建无 gift 样本；跨批去重仍未验证** |
| **O5** 其它验证项 | ① run59-P2-2 stale click skip：A=2（10:27:25、00:00:21 旧构建），C/B=0 → 无新样本；② #600 P2-B `/admin` 失败分支：A=2 `你已经是管理员了`（旧构建），C/B=0；但**复检窗口 08:51:46 `/admin 1` 成功样本**（`Invited Chainer as administrator @Chainer`；中途 `close_button_1` 1.5s 等待后 `close_button` 兜底成功）→ 成功路径有样本、失败分支无样本；③ #598 10 分钟退避多轮：C 仅 attempt 1 成功，无多轮/`retry_failed` → 无样本；④ run54 #1 `AlreadyRoomAdmin`：无样本；⑤ `#596` markers：全 0；⑥ 脚本化真机 E2E（#589/#592/#593/#587）：未做 | **`/admin` 成功与 close_button 兜底拿到有效样本；其余无样本 / 未验证** |
| **O6** D 级与常规核对 | `play_mode_key drift`=0；`Online users count mismatch` C/B=0（A=11 旧构建）；`room_name_in_dialog` C=8、B=7（D）；`ui_lock` C 67/67、B 55/55、快照 4 累计 76/76、`end_held=0`、over/under=0；`chat_backfill` C 17/17、B 14/14、快照 4 累计 19/19；`_toggle` W=0；`Application stopped`=0；`logger 设置完成`=2；`Traceback` C=1（01:25:52 已知）/ B=0 / 快照 4 仍 1；`:next` A 历史样本（12-20 11:50:20 `command:next` 锁获取/释放），C/B=0；`:play` 无直接命令样本（C/B 11 条命令 = 3 keyword + 6 playlist + 1 singer + 1 seat 业务拒绝；Timer 10 条全 success）；`Playback started` C=7、`Playback rejected/failed` C=0；`Notice set` C=0；gift 见 O4 | **D 级/无回归；锁平衡；当前构建无 `:next`/`:play` 正向样本（A 历史保留）；复检窗口 `/admin 1`、`/recommend off`、greet 成功；gift 跨批未验证** |
| **O7** run66 部署期 `expand_rescan_and_collapse` stale `userRoot` | C=1（仅 01:25:52 启动期，与 run66 报告同一条；快照 4 仍 1，未复发）；`expand_rescan_and_collapse` 其余 4 行均为 I 级正常重扫（01:29:29、08:04:08、08:29:51 等）；快照 2/3/4 无新增 E/TB | **未复发；单次已自愈；不升级** |
| **O8** 无线 ADB 链路稳定性 | 快照 1 探活 `rc=0`（emulator 78ms / 无线 80ms）；快照 2 `rc=0`（71ms / 95ms）；快照 3 `rc=0`（75ms / 87ms）；快照 4 `rc=0`（66ms / 98ms）；adb `emulator-5554 device` + `goldens-galaxy-note9…:5555 device`；C `driver.reinit.error`=0、`recovery.failed`=0、`timed out after`=0；旧构建 A 有 01:09–01:14 ADB 事故 ERROR 8（已自愈并部署前恢复） | **当前构建 7h16m 链路稳定；事故未复发；链路风险未根除** |

### 3.7 Traceback 明细

- A=2：① `12-20 10:23:06` #601 `update_playback_info_cache:63`（`TypeError: 'NoneType' object does not support item assignment`，旧构建 M2 修复前历史）；② `12-21 01:25:52` 当前构建 `expand_rescan_and_collapse:787`（stale `userRoot`，部署启动期瞬态）。
- B=0；C=1；C_not_B=1（均为上述 ②）。**当前构建 B/C 无新发 Traceback**（② 发生于部署后 32s、在 B 起点之前，且为 run66 已记录的启动瞬态）。

### 3.8 新签名/新 marker 扫描

- 当前构建 C/B 新增的已知模式新变体：`_read_first_track - 读取歌单第一行失败: ... com.tencent.qqmusic:id/item_layout ...`（04:00:28，W×1，自愈）。
- run65 修复 marker：`bounded_connection.*` / `observability.*` 无实际新事件名；实测 `Failed to write observability event`=0、`wall-clock budget`=0、`bounded_connection`=0、`observability-writer`=0（无触发样本）。
- 其余当前构建 event 前缀全部为已知集合（`app/driver/recovery/state/command/queue/message/automation`），`unknown_prefix=[]`。

---

## 4. issue 巡检结果（只读）

```text
# 2026-12-21 08:39 CST 本地只读（默认 active 账号 OutlierChainer；未切账号）
$ gh auth status → Active account: OutlierChainer；forchain 已登录但非 active
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 --json number,title,url,assignees,labels → []
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,url,assignees,labels → []
$ gh pr list --repo forchain/UShareIPlay --state open --json number,title,url,author,headRefName → []
$ gh issue list --repo forchain/UShareIPlay --label ready-for-agent --state open --limit 50 --json number,title,url,assignees,labels → []
```

- **本轮纳入开发计划的 issue 清单：空**（无 open issue、无 ready-for-agent、无 open PR）。本轮未切 gh 账号、未改/关/建 issue。
- run66 的 PR #607 已 MERGED（`e3f8145` / v0.354.2，已部署）。

---

## 5. 遗留项逐条结论（汇总）

| 编号 | 本轮结论 | 关键证据 |
|---|---|---|
| **D1** AC-LIVE | **未触发 / 未验证** | C/B `Cannot seat `=0、`cannot find input box entry after one retry`=0、`message.dispatch.screen` 15 全 true / 0 false、无 57 字符；复检窗口 Chainer 进房为 `No occupant` 分支，仍无样本 |
| **D2** AC-CONTENTION | **已证实按纪律执行；因果未证实** | 4 run 目录 + 4 主日志 + 5 chat，38.44 MB，5.37s，maxrss 15,216 KB，流式 |
| **D3** AC-PROD | **已证实连续健康** | 01:43:33→08:41:57：W 0→1（单次自愈）、E/TB 1→1、events 全 INFO、PID 未变、status 收敛；复检至 08:52:10：W 3（+2 事件驱动自愈）、E/TB 仍 1、events 44,082 全 INFO、commands 13（12 ok） |
| **D4** request_timeout/watchdog | **未触发 / 未验证** | C `driver.request_timeout`=0、watchdog marker 全 0；唯一恢复 01:28 由外部 `!stop` 恢复触发，`dispatch_s=0.0` |
| **M1** #602 | **部分证实；timeout 路径未验证** | reinit 1/1/0、`dispatch_s=0.0`、`elapsed_s=9.881`、无 failed/retry_failed、gap<300s |
| **M2** #603 | **未复发 / 未验证** | `NoneType`/缓存错误等 C/B 全 0；A 旧构建历史 |
| **M3** #604 | **未复现 / 未验证** | 诊断/初始化失败 C/B 全 0（A 旧构建 4/4） |
| **W1** HTTP 90s | **未复现** | `HTTPConnectionPool`/`Read timed out` A/B/C=0 |
| **W2** request_timeout W | **本轮未命中（非周期）** | C/B=0；A=3 旧构建 |
| **W3** Timer 延迟 | **已核验无 >2 分钟** | 7 次整点触发 0.5–2.0s；10 条 Timer 命令（3 keyword + 6 playlist + 1 singer）success |
| **W4** ≥300s gap | **未命中** | C max 174s（暂停）、B max 97s；>300=0 |
| **P2-A** | **暂停恢复；swipe marker 未复现** | 01:25:46–01:28:34 `!stop` 暂停/恢复；新 marker 0 |
| **P2-B** | **retry 未验证；`_toggle` W=0** | 新 marker 0；C 仅 D 级 `_toggle:295` |
| **P2-C** | **当前构建未复发；修复真机路径未验证** | C/B marker 0、`sent:false` 0；A 旧构建 5 |
| **P2-D** | **resume reinit 成功样本；失败 marker 未复现** | 01:28:34–44 `driver.reinit.start/ok`+`recovery.retry`；`Failed to switch to Soul app`=0 |
| **P2-E** | **未复现（首试成功）** | 回退 marker 0；`Playback started` C=7、failed=0 |
| **P2-F** | **未复现 / 未验证** | 新 marker 0；chat_backfill 平衡 |
| **O1** avatar_card E | **未再复发** | C/B=0；A=1 旧构建 12:30:01 |
| **O2** P2-C 频率 | **不升级** | 同 P2-C |
| **O3** Timer 运营态 | **正常** | 见 W3；复检窗口 `/admin`、`/recommend` success |
| **O4** 礼物跨批去重 | **未验证** | C/B gift receipt 0；chat 仅系统提示 |
| **O5** 其它验证项 | **`/admin` 成功与 close_button 兜底有样本；其余未验证** | 见 §3.6 |
| **O6** D 级与常规 | **D 级/无回归；锁平衡（快照 4 76/76、chat_backfill 19/19）** | 见 §3.6 |
| **O7** stale userRoot | **未复发** | 仅 01:25:52 一条 |
| **O8** 无线 ADB 链路 | **当前构建稳定；事故未复发** | 探活 rc=0；C reinit.error=0 / recovery.failed=0 |

---

## 6. 问题分级与必修项清单

### 6.1 分级

- **P0**：无（进程全程存活，无 `Application stopped`，无重启）。
- **P1**：无。
- **必修（进入修复链）**：**无**。
- **观察项（不升级）**：
  1. **新增（复检窗口）**：`08:51:36 [W]_handle_occupied_seat:1288 - No occupant for seat 9`（Chainer 进房自动续约座位 9 后 `seat_check:9` 瞬态）与 `08:51:44 [W]wait_for_element_clickable:114 - close_button_1 … not found within 1.5 seconds`（`/admin 1` 确认/资料卡关闭走 `close_button` 兜底成功）。均单次、事件驱动、自愈；历史同签名（A=10 / A=15 旧构建）；若成串或伴随命令失败 → 升级。
  2. **新增（官方窗口）**：`04:00:28 [W]_read_first_track:1257`：04:00 `keyword_4` Timer 歌手模式读 QQ 音乐歌单首行 stale `item_layout`；可选信息降级返回空串，04:00:49 `Playback started: mode=singer` 成功；孤立 1 次、非周期、自愈。下轮盯是否在歌手/专辑模式复发或成串（若成串或影响标题/歌名 → 升级）。
  3. **已知**：`01:25:52 [E]expand_rescan_and_collapse` stale `userRoot`（部署启动期 + 外部 `!stop` 同刻；锁已释放；未复发）。
  4. D 级：`room_name_in_dialog` C=8/B=7；`_toggle:295` D 级 1 条（01:25:52）。
  5. 外部操作者 `!stop` 暂停/恢复 3 次（57s / 91s / 168s，非本轮注入，不计停机）；操作者 `/timer stop`（12-20 13:41:54，旧构建历史）。
  6. 业务拒绝 INFO：01:30:02 `/seat`（`User Macaron has no empty adjacent seat`）。
  7. `driver.request_timeout` / bounded watchdog 无样本（未验证，非异常）；M2/M3/W1/P2-A/B/D/E/F/O4/O5 等无样本项维持未验证。
  8. 旧构建 ADB 链路事故（01:09–01:14）已自愈；当前构建链路稳定但风险未根除。

### 6.2 必修项清单（判定 A）

**无**（判定 B）。

---

## 7. 判定与下一阶段指令

### 7.1 判定：**B（仅观察）**

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/轮询驱动 W/E | **不成立**：C 仅 1 W（04:00:28 孤立自愈）+ 1 E（01:25:52 启动瞬态）；B 仅 1 W；复检窗口 +2 W（08:51:36 / 08:51:44，事件驱动自愈）；events 全 INFO；无固定间隔/轮询对齐 | §2.3 |
| ② Traceback 增长 / 当前构建新发 Traceback | **不成立**：B TB=0；C TB=1 = 01:25:52 部署启动期已知瞬态（run66 部署报告已记录，未复发）；A TB=2 = 该条 + 旧构建 10:23:06 历史 | §3.7 |
| ③ 可复现功能缺陷或服务行为异常 | **不成立**：无当前构建 P2-C/失败样本；04:00:28 W 为可选信息降级且播放成功；08:51 两条 W 自愈且 `/admin`/`/recommend`/greet 成功 | §2.2、§3.5 |
| ④ 需要修的 open issue（含 ready-for-agent） | **不成立**：4 条查询全 `[]` | §4 |
| ⑤ 服务进程健康但行为异常 | **不成立**：无用户可见失败、无未发送公屏消息、无新失败命令（复检窗口 2 条命令均 success） | §0、§2.2 |

**结论：本轮判定 B（仅观察）——不进入修复链**。无需修复/PR/验收/部署；仅归档本轮两份报告。下一轮按 §7.2 继续盯。

### 7.2 下一轮关注点

1. **当前构建 W 观察（`_read_first_track` 04:00:28；`No occupant for seat N` 08:51:36；`close_button_N` 08:51:44）**：均单次事件驱动自愈；核对下一轮是否在整点 Timer（尤其歌手/专辑/歌单模式）复发或成串；若成串/伴随 `Playback failed` 或歌名/标题异常 → 升级修复链（`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py:1237-1258` 的 `try_find_element("result_item")` stale 未重试直接降级）。
2. **D1 / AC-LIVE**：继续等首个真实「同等级/低等级用户返房 → `Cannot seat ...`」样本；核对 `message.dispatch.screen sent:true`（57 字符）在 `avatar_card` 关闭后发出、无 `cannot find input box entry after one retry`、无 `input_box_entry ... not found within 10 seconds`、无 44–45s 遮挡空窗。
3. **D4 / M1 / W2**：等首个真机 `driver.request_timeout` / bounded_connection watchdog 样本（核对 op/method/elapsed_s、`recovery.reinitialized.dispatch_s≈0`、`blocked_s≤90`、`recovery.failed/retry_failed`=0、`state.ready` gap<300s、`wall-clock budget=...`、`Failed to write observability event`）。
4. **O7 / O8**：`expand_rescan_and_collapse` stale `userRoot` 是否复发；无线 ADB 探活与 `driver.reinit.error`/`recovery.failed`；外部 `!stop` 暂停是否在启动/重扫期间复发。
5. **Timer 运营态**：`timers_running=true` 维持；整点触发与命令 success；若 `playlist` 被歌曲保护拒绝记录为 INFO 业务拒绝。
6. **未验证项**：M2 / M3 / W1 / P2-A~F 各自无样本分支、O4 礼物跨批去重、O5（run59-P2-2 / #600 P2-B / #598 多轮退避 / run54 #1 / #596 / 脚本化 E2E）。
7. **D 级/常规**：`room_name_in_dialog`（D）、`Online users count mismatch`、锁平衡、`_toggle` W=0、`Application stopped`=0、`logger 设置完成`=2、`Traceback`、gift 去重；远端遗留物与 `room_state.json` 保持原样。
8. **巡检纪律**：只读明确列出的少数 run 目录 + 流式处理；禁止全量 `glob artifacts/2026*`；不向服务/Appium/tail/sqlite 面板注入；保留历史 `/tmp/run6x_*` 文件。

---

## 8. 本轮量化总结与证据文件

- 官方（终点 08:41:57）：A 24h 主日志 n=8,403（D3,498 / I4,087 / NONE572 / C135 / W100 / E11 / TB2）；B n=1,314（D518 / I679 / NONE96 / C20 / W1 / E0 / TB0）；C n=1,648（D615 / I830 / C27 / E1 / NONE174 / W1 / TB1）；C_not_B n=334（D97 / I151 / C7 / E1 / NONE78 / W0 / TB1）；events A 127,146（WARNING 12 / ERROR 16 均旧构建）、B 41,901 全 INFO、C 43,127 全 INFO、C_not_B 1,229 全 INFO。
- 复检窗口：08:41:57→08:46:15（快照 2，+258s）→08:49:31（快照 3，+454s）→08:52:10（快照 4，**+613s = 10m13s ≥10min**）：主日志 1,648→1,649→1,650→1,768 行（快照 4 W=3、E=1、TB=1；新增 08:51:36 `No occupant for seat 9`、08:51:44 `close_button_1` 1.5s 等待，均事件驱动自愈）；events 43,127→43,592→43,937→44,082 全 INFO；commands 11→13（12 ok / 1 fail；新增 `/admin 1`、`/recommend off` success）；`state.ready` 14,341→14,496→14,611→14,655（last 08:52:10，max gap 174s，`>30=22`、`>90=2`、`>300=0`）；`message.dispatch.screen` 15 true / 0 false 恒定；locks 快照 4 `ui_lock` 76/76、`chat_backfill` 19/19；PIDs/Appium/adb/status/遗留物全部一致（快照 4 adb 探活 66ms / 98ms）。
- 本轮命令与证据：本地只读（date/git/gh 4 条/读 run66 报告）；远端仅 `herdr --machine ushare-play-103 pane list/read/run`（仅注入 `w1:pA`）；输出 `/tmp/run67_*`：`run67_snap.py`、`run67_snap1.out`、`run67_snap2.out`、`run67_snap2.ts`、`run67_snap3.out`/`run67_snap3.ts`、`run67_snap4.out`/`run67_snap4.ts`、`run67_an.py`、`run67_an.out`、`run67_peek*.out`（peek/peek2–7）、`run67_survey.out`、`run67_snap.b64`、`run67_an.b64`。未改远端源码/配置/遗留物；未 `git add`/`commit`/`push`；本地仅新增 `docs/patrol/run67-health-report.md` 与本报告；`.commandcode/` 保持未跟踪。

> 报告结束：run67 判定 **B（仅观察）**。当前构建 `e3f8145` / `v0.354.2` 运行 7h16m（复检至 08:52:10 约 7h26m）健康：无周期性 W/E、无新发 Traceback（唯一 TB 为 01:25:52 部署启动期已知瞬态且未复发）、events 全 INFO、无 `driver.request_timeout` 样本、`state.ready` 无暂停 gap >300s、Timer 7 次整点准点且 10 条命令成功、4 条 issue/PR 查询全空；W 观察项 3 条均单次事件驱动自愈：04:00:28 `_read_first_track`（QQ 音乐歌单首行 stale，降级后播放成功）、08:51:36 `No occupant for seat 9`（Chainer 进房座位检查瞬态）、08:51:44 `close_button_1` 1.5s 等待（`/admin 1` 兜底成功）；run66 P2-C 的真机修复路径（`Cannot seat ...` / `sent:false`=0）仍**未触发 / 未验证**。
