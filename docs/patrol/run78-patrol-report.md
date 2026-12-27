# UShareIPlay run78 巡检报告

- **轮次**：run78（Run `run_91df26505b92`，快照 1 = `2026-12-27 09:09:36 CST`，快照 2 = `2026-12-27 09:11:58 CST`）
- **远端构建**：`d7ededad70f504a38d7ca898a4995931eb562cac`（PR #625，起于 `2026-12-25 23:20:54 CST`，运行目录 `artifacts/20261225-232056-6568bb09`）
- **判定**：**B（仅观察，不进入修复链）**
  - ① 周期性/轮询驱动 WARNING/ERROR：**未命中（稳态段）** — 排除外部 Note9 失联窗口后，`ev_before_out1`（114,367 条）与 `ev_between`（9,873 条）均为 **0 W / 0 E**；应用日志无固定间隔轮询告警。
  - ② Traceback 增长 / 当前构建新发 Traceback：**未命中** — 段 A/B/C 全部 **`TB=0`**。
  - ③ 可复现功能缺陷或服务行为异常：**未命中** — 同构建在 `12-26 23:10..12-27 00:53` 的前一次失联后已**实证自动恢复**，代码侧重连与去重机制健全。
  - ④ open `ready-for-agent` issue：**未命中** — 当前仓库 0 open issue / 0 open PR。
  - ⑤ 服务进程健康但行为异常：**未命中** — `events.jsonl` 实时按 120s 退避推进；`timers_running=false` 系 `12-26 13:46:09` 用户点播歌单正常停止 Timer。
  - ⑥ 服务重启风暴 / 自动重启守护缺陷：**未命中** — PR #625 守护在 `02:59:42` **首次真实触发并成功拉起 Appium**（PID `2816179`），`run.sh` 未误重启。
- **运维级事件声明**：当前服务因外部设备 **Note9 失联已功能性停摆 >6 小时**（自 `12-27 02:57:17` 起）。按铁律「adb 建不起连接 → 终止后续步骤」，本轮未做重启，需等待设备恢复网络后按 §7 清单复核。

---

## 1. 日志文件 ↔ 构建映射

| 文件 | 字节数 | 行数 | 首末记录时间 | 归属 |
|---|---:|---:|---|---|
| `../logs/UShareIPlay.log` | `729,516` | `8,214` | `12-25 23:21:10 .. 12-27 03:00:50` | **`d7ededad`（PR #625，当前运行实例）** |
| `artifacts/20261225-232056-6568bb09/events.jsonl` | `28,593,603`（快照 1）→ `28,597,552`（快照 2） | `124,986`+ | `12-25 23:20:56 .. 12-27 09:11:11` | 当前运行实例结构化事件流（**实时活跃**） |

说明：段 A（24h）起于 `2026-12-26 09:09:36`，全部落入当前 `UShareIPlay.log`；未读取更早轮转日志。`../logs/\[W\]`（131 B）与 `../logs/160`（131 B）为历史杂文件，已跳过未触碰。分析耗时 `1.664s`，峰值内存 `maxrss=13,992 kB`。

---

## 2. 三段统计与段 C-1 / C-2 拆分

### 2.1 主日志 `UShareIPlay.log`（截止快照 `2026-12-27 09:09:36 CST`）

| 段 | 时间范围 | D | I | W | E | C | TB | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（24h）** | `12-26 09:09:36 .. 12-27 09:09:36` | 1,771 | 2,452 | 46 | 10 | 57 | **0** | 含前/后两次 Note9 失联 |
| **段 B（增量）** | `12-26 09:13:54 .. 12-27 09:09:36` | 1,757 | 2,442 | 46 | 10 | 57 | **0** | 自 run77 末次快照 |
| **段 C（当前构建）** | `12-25 23:20:54 .. 12-27 09:09:36` | 3,136 | 4,248 | 70 | 11 | 101 | **0** | `d7ededad` 全生命周期 |
| **段 C-稳态（排除 C-1）** | `12-25 23:20:54 .. 12-27 02:57:17` | 3,135 | 4,247 | 70 | 8 | 101 | **0** | 含前一次失联 `12-26 23:10..12-27 00:53`（3 个 `[E]`） |
| **段 C-1（本次故障窗）** | `12-27 02:57:17 .. 12-27 03:00:50` | 1 | 1 | 0 | **3** | 0 | **0** | `_log_init_driver_failure` ×3 + 抑制提示 ×1 |
| **段 C-2（失联后静默段）** | `12-27 03:00:50 .. 12-27 09:09:36` | **0** | **0** | **0** | **0** | **0** | **0** | 预期 0 条；PR #624 去重抑制重复错误日志 |
| **`C_not_B`** | `12-25 23:20:54 .. 12-26 09:13:54` | 1,379 | 1,806 | 24 | 1 | 44 | **0** | 与 run77 段 C 完全一致 |

### 2.2 `events.jsonl` 流式统计（按失联窗细分）

| 子段 | 时间范围 | INFO | WARNING | ERROR | 说明 |
|---|---|---:|---:|---:|---|
| 稳态段 1（`ev_before_out1`） | `12-25 23:20:56 .. 12-26 23:10:00` | **114,367** | **0** | **0** | 零告警！ |
| 失联窗 1（`ev_out1`） | `12-26 23:10:00 .. 12-27 00:54:00` | 4 | 57 | 112 | **外部失联 #1**，含 `00:53:46 driver.reinit.ok` 自动恢复 |
| 稳态段 2（`ev_between`） | `12-27 00:54:00 .. 12-27 02:57:17` | **9,873** | **0** | **0** | 自动恢复后零告警！ |
| 失联窗 2（`ev_c1`） | `12-27 02:57:17 .. 12-27 03:00:50` | 2 | 8 | 14 | **外部失联 #2**（含 `02:59:42 driver.request_timeout`） |
| 静默期重试（`ev_c2`） | `12-27 03:00:50 .. 12-27 09:09:10` | 0 | **184** | **368** | **非 0！** 主日志被去重，但事件流每 ~120s 记 1W+2E（`driver.reinit.start`/`error` + `recovery.failed`） |
| **合计（`events.jsonl`）** | `12-25 23:20:56 .. 12-27 09:09:10` | 124,246 | 248 | 492 | `driver.reinit.start=246`, `error=246`, `recovery.failed=246`, `request_timeout=2` |

---

## 3. 签名聚合表与周期性 WARNING/ERROR 判定

### 3.1 高频 W/E 签名聚合（数字→N）

| 签名 | 级 | A (24h) | B | C-稳态 | C-1 | 时间跨度 | 归因 / 周期性判定 |
|---|---|---:|---:|---:|---:|---|---|
| `_handle_occupied_seat:N - No occupant for seat N` | W | 11 | 11 | 14 | 0 | `12-26 00:29..12-27 01:35` | 事件驱动（进出座竞态），非周期 |
| `wait_for_element_clickable:N - close_button_N ... not found` | W | 11 | 11 | 13 | 0 | `12-26 03:59..12-27 01:09` | 事件驱动（关弹窗/资料卡），非周期 |
| `_log_init_driver_failure:N - 初始化 Appium Remote Driver 失败:` | E | 4 | 4 | 2 | 2 | `12-26 23:10..12-27 03:00` | **外部 Note9 失联 #1/#2**，PR #624 去重生效 |
| `react_to_page:N - No events triggered, pressed back...` | W | 0 | 0 | 3 | 0 | `12-25 23:21..12-26 08:21` | 事件驱动（run77 已计），非周期 |
| `_handle_occupied_seat:N - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | E | 2 | 2 | 3 | 0 | `12-26 08:26..12-27 01:02` | 孤立业务状态冲突，非周期 |
| `_log_init_driver_failure:N - Appium 连接检测失败:` | E | 2 | 2 | 1 | 1 | `12-26 23:11..12-27 02:59` | **外部失联伴随 Appium 崩溃重启**（`Connection refused`） |
| `wait_for_element*` / `query_music` / `_playlist_enter` / `execute`（QQ 音乐 `search_box`） | W | 2 | 2 | 2 | 0 | `12-27 01:21:56..01:22:31` | **单次点歌簇**（`深度专注 官方`），非周期，观察 `run75-OBS-4` |
| `click_element_at:N - Element went stale before click` | W | 1 | 1 | 2 | 0 | `12-26 00:02..12-26 12:02` | 事件驱动，非周期 |
| `sweep:N - scroll_container_until_element: 未找到 message_content` | W | 1 | 1 | 2 | 0 | `12-26 08:23..12-27 00:54` | 失联恢复后补漏锚点，非周期 |
| `expand_and_find_desks:435 - 座位面板按钮不在页面上` | E | 1 | 1 | 1 | 0 | `12-26 19:45:08` | 孤立遮挡，非周期 |
| `send_message:226 - cannot find send button` | E | 1 | 1 | 1 | 0 | `12-27 01:13:49` | `!stop` 暂停前孤立 UI 事件，非周期 |

### 3.2 头号候选签名与周期性判定

1. **`12-27 02:57~03:00` 设备失联三连**：外部 Note9 掉线 + Appium node 崩溃重启导致，非稳态轮询缺陷（**已证实**）。
2. **`adb-watchdog repair failed`（30s 固定周期）**：位于 `w1:p1` `appium.sh` stdout（**不在应用日志内**）。按 `AGENTS.md` 日志静默铁律，它属传输层脚本输出且仅在 `state != device` 故障期间触发（稳态零输出），不是稳态日志噪声；但建议作为低优先级观察项记录（`run78-N4`）。
3. **PR #624 退避与去重（6 小时失联表现）**：**完全生效** — 主日志 `03:00:50` 后抑制了全部重复 `[E]`，`events.jsonl` 以 120s 封顶指数退避持续重试（`09:09:10 → 09:11:11`）。
4. **`_init_driver:474` 周期性 ERROR（run75）**：**未复发**（除外部失联窗外 `0` 次）。
5. **判定结论（已证实）**：当前构建稳态段**不存在**周期性/轮询驱动的 WARNING/ERROR。

---

## 4. 整点 Timer 与业务健康核对

| 时间段 | Timer / 事件 | 结果 |
|---|---|---|
| `12-26 10:00` | `playlist_10`（`/playlist 官方 R&B`） | **成功**（`10:00:53 Playback started`） |
| `12-26 11:00` | `keyword_11`（`/keyword run 欧美`） | **成功** |
| `12-26 12:00` | `keyword_12` + `theme_noon` + `notice_12` | **成功**（`12:01:01 Playback started`） |
| `12-26 13:00` | `keyword_13` + `theme_afternoon` | **成功**（`13:02:15 Playback started`） |
| **`12-26 13:46:09`** | 用户 `𝐎𝐫𝐞𝐨.！🍪` 点播歌单 `不约儿童Sugar` | **触发 `Timer manager stopped`（`stop:95`）** → 此后 `timers_running=false`（真实业务停止，非失联假象） |
| `12-26 14:00 .. 12-27 02:00` | 常规整点（含 `16:00 radio_16`） | **未触发**（因 `13:46:09` 点歌保护停止 Timer；`01:16:24` `!stop` 恢复时日志打印 `_skip_expired_repeat_timers`） |
| `12-27 03:00 .. 09:00`（6 个整点） | 失联期整点 | **未触发**（双重原因：Timer 已于 `13:46:09` 停用 + Note9 于 `02:57` 失联） |

- **`ui_lock` 全量配平（已证实）**：`429` acquired / `429` released（`UI_LOCK_DIFF: {}`）。
- **其他指标（段 C / 段 A）**：`play_mode_key drift=0`、`Online users count mismatch=18/8`（D 级正常重试）、`room_name_in_dialog=23/8`（D 级）、`Application stopped=0`、`logger 设置完成=2`（段 C 初始启动）、`Loaded NN timers=2`、`Timer manager started=1`、`NoneType=0`、`Read timed out=0`、`HTTPConnectionPool=0`、`Radar timeout=0`。
- **静默间隔 >300s**：共 10 处，其中前 9 处为 `302..593s` 的安静房间/暂停时段（均无 `Application stopped`），第 10 处为 `12-26 23:12:56 .. 12-27 00:53:45`（`6,049s`，外部失联 #1，随后自动恢复）。本次 `12-27 03:00:50 .. 09:09:36` 为失联 #2 业务停摆（单列，不计为 `Application stopped`）。

---

## 5. 遗留项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| run75-MUST-1 | PR #624：退避与日志去重 | **已证实持续生效** | `12-26 23:11:51` 抑制 4 次、`12-27 00:53:45` 抑制 49 次、`12-27 02:59:41` 抑制 4 次；`03:00:50` 后主日志静默、`events.jsonl` 120s 重试 |
| run75-OBS-1 | `appium.sh` `Terminated` | **未复现** | `appium.sh` 存活 1d09h50m，无 `Terminated` |
| run75-OBS-2 | `16:00 radio_16` 自然触发 | **未验证** | `12-26 13:46:09` 用户点歌停止 Timer |
| run75-OBS-3 | 座位身份冲突幽灵（`Chainer` `[1,9]`） | **未复现** | `ghost_conflict=0` |
| run75-OBS-4 | `keyword_21` QQ 音乐 `search_box` 未找到 | **部分复现 1 簇（非周期）** | `12-27 01:21:56..01:22:31` 歌单 `深度专注 官方` 失败 2 次，继续观察 |
| run76-N1 | Dec 25 晚间启动序列 | **已定性（无新增）** | 服务自 Dec 25 23:20 未重启 |
| run76-N2 | PR #625 自动重启守护运行态 | **★ 已首次触发并验证生效** | `02:59:42` 自动拉起新 Appium node PID `2816179`，HTTP 200 / `ready:true` |
| run76-N3 | `status.json` 路径 | **已澄清** | `artifacts/20261225-232056-6568bb09/status.json` |
| run76-OBS-5 | 派对关闭伴随 `ensure_synced_on_return` | **未新增** | 段 C 仍为 1 次（run77 旧记录），段 A/B=0 |
| run76-OBS-6 | `query_music:349` 首试超时 | **未新增复现** | `query_music_349=0` |
| run76-OBS-7 | `accompany_user` stale `userRoot` | **未复现** | `snapshot_desks_175=0` |
| run74-DEFER-2 | QQ 音乐「猜你喜欢」XML dump | **本轮不取** | 避免打扰/设备离线 |
| run74-DEFER-3 | `daily` 电台副标题兜底 | **未验证** | `daily_radio=0` |
| run74-DEFER-4 | Soul UI 肉眼截图核对 | **未做** | 可选人工确认 |
| run73-DEFER-1 | Orca `identity_unproven` | **未验证** | 本阶段不触碰 |
| AC-LIVE / AC-CONTENTION / AC-PROD | 资料卡/资源争用/连续性 | **通过（排除外部失联）** | 流式 `1.664s / 13.7 MB`，`Application stopped=0` |
| D4 / M1 / W2 / M2 / M3 / W1 / run69-P1 / run69-P2 | 历史缺陷回归 | **均未复现** | `NoneType=0`, `Read timed out=0`, `HTTPConnectionPool=0`, `Radar timeout=0` |
| **run78-N1** | Note9 失联（Tailscale offline 6h / LAN no route） | **已证实（外部故障）** | `iphone-15-pro-max` 同样 offline 6h，疑手机侧网络/供电故障 |
| **run78-N2** | Appium node 02:59 崩溃（`DELETE /session 404`） | **已证实 + 守护生效** | 属 Appium 服务端会话清理崩溃，非本仓代码；PR #625 自动拉起 `2816179` |
| **run78-N3** | 主日志/`status.json` 冻结 6h，`timers_running=false` | **已澄清** | 日志静默=PR #624 去重（`events.jsonl` 实时活跃）；`timers_running=false`=`13:46:09` 点歌停止 Timer |
| **run78-N4** | `adb-watchdog` 每 30s 打印 `repair failed` | **已证实（非稳态噪声）** | 仅 `appium.sh` stdout 且仅故障期输出（稳态零输出） |
| **run78-N5** | 掉线期间 6 个整点 Timer 是否漏触发 | **已澄清（未触发）** | `13:46:09` 已被点歌停止 Timer，叠加 `02:57` 设备失联 |
| **run78-N6** | Python PID `2173787` 线程数达 `258`（`255 futex_do_wait`） | **新增观察（待查）** | `VmRSS=124 MB`、`socket fd=20`；疑与 `_quit_bounded` `driver-quit` 线程有关，待恢复后验证是否增长 |

---

## 6. GitHub issue 巡检（只读查询，`2026-12-27 09:09 CST`）

```text
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                           → []（空）
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 → []（空）
gh pr list   --repo forchain/UShareIPlay --state open --limit 20                                           → []（空）
```

- **本轮纳入开发计划的 issue 清单**：**无（已查询、当前为空，因此无 issue 需要关闭）**。

---

## 7. A/B 判定与设备恢复后复核清单

**判定：B（仅观察，不进入修复链）**

### 设备恢复后复核清单（交给运维/用户及下一轮 run79）

1. **网络与设备侧**：排查 Note9（`goldens-galaxy-note9`）及同网络下 `iphone-15-pro-max` 的 Wi-Fi/路由器/供电，确认 `tailscale status` 恢复在线且 `adb devices -l` 重新出现 Note9（Android 10）。
2. **自动恢复核验（不重启服务）**：在 `../logs/UShareIPlay.log` 确认出现 `Appium 连接已恢复（期间抑制重复失败日志 N 次）` 与 `Driver reinitialized and propagated to subscribers`，在 `events.jsonl` 确认出现 `driver.reinit.ok`，并确认 `status.json` 的 `ts` 刷新、`soul_ui_state` 回到 `InChatReady`。
3. **Timer 策略确认**：`timers_running` 早在 `12-26 13:46:09` 被点歌停止；若需恢复整点播歌，请在恢复连接后按运营意图发 `/timer start`（或确认是否等待自然状态）。
4. **线程数核验（`run78-N6`）**：记录恢复前后的 `Threads`（当前 `258`）与 `VmRSS`（当前 `124 MB`），确认是否回落或随重连持续增长。
5. **下轮关注点**：`12-27 01:22` QQ 音乐 `search_box` 未找到单次簇（`run75-OBS-4`）是否复发；`radio_16` 自然触发（`run75-OBS-2`）。
