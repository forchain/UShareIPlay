# run34 巡检报告（24h 日志复核 + issue 巡检 + 修复链判定）

- 主控 task：`task_e5caed75dc3b`；dispatch：`ctx_6f590cb2a92a`；run id：`run_9d3f3b1f1378`；轮次：run34。
- 时间基准：远端 `2026-12-14 15:12:07 CST`（24h 分析起点）；健康取证见 [run34-health-report.md](./run34-health-report.md)。
- **重要背景（本轮与 run33 不同）**：远端 HEAD 已由 run33 的 `1634fc73`(#585) 前进到 **`540da846`(#586)**（`11:40:19` commit，`11:41:10` pull，`11:42:02` 进程启动）。因此**当前构建 = #586**。本轮窗口内 #585 的完整生命期（`05:55:40→08:44:11` 主段 + `10:10:04→11:39:35` run33 恢复段延续）也一并复核。
- #586 进程于 `12:21:27` 因 Appium（Note9 adbExec 60s 超时）失效停机 10143s，`15:10:30` 由本轮恢复（见健康报告 §3）。**停机段不计为服务健康。**
- 日志取数窗口（滚动最近 24 小时，按记录时间戳裁剪）：
  - **段 A｜24h 全窗口**：`2026-12-13 15:12:07 → 2026-12-14 15:12:07 CST`。
  - **段 B｜当前构建 #586**：`11:42:16→12:21:27`（n=844）+ `15:10:30→现在`（n=134@15:12，后续继续增长）。
  - 对照段：**#585 主段** `05:55:40→08:44:11`；**#585 恢复段** `10:10:04→11:39:35`；**#584** `00:10:58→05:54:33`；**#581** `12-13 19:57:47→22:02:08`。
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改源码、未提交。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后**有空格**。
- **解析防污染**：沿用 **mtime 过滤**（只读 `mtime ≥ 起点-1h` 的文件），再用记录时间戳裁剪；旧年份同名轮转文件不参与。本轮覆盖 10 个 `UShareIPlay*` 文件 + 9 个 `chat*` 文件。
- 分档沿用【已证实】/【推断】/【未验证】。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口 | n=**5335**，D=1922 / I=3204 / **W=67 / E=54** / C=88，`Traceback`=**5** | 10 个日志段合计（§2.1）。E 主体仍是 P2 的 `_init_driver`（41 次）；W 无新增周期签名。 |
| 段 B｜#586 崩溃前（2h39m） | n=**844**，D=352 / I=468 / **W=14 / E=2** / C=8，`Traceback`=**0** | 14 条 W 全为 `11:57–12:05` 操作突发期间的 UI 瞬态；E=2 为 `12:21` 停机点。 |
| 段 B｜#586 恢复后 | n=**134@15:12**（现增至 ~170），D=30 / I=104 / **W=0 / E=0** / C=0，`Traceback`=**0** | `15:10:30` 起，日志活跃至 `15:13:36`。 |
| #585 主段（2h48m） | n=**887**，W=**1**（greet）、E=**2**（停机点）、TB=**0** | 与 run33 段 B 逐项一致。 |
| #585 恢复段（1h29m） | n=**611**，W=**0**、E=**0**、TB=**0** | `10:10:04→11:39:35`，run33 恢复后的延续运行。 |
| #584（5h44m） | n=**931**，W=**3**、E=**0**、TB=**0** | 3 条 W 全为 P4（`03:00/04:00/05:00` 整点拒绝后重试，修复前）；`rejected by song protection`×**6**。 |
| #581（基线） | n=**1220**，W=**43**、E=**46**、TB=**4** | 与 run33 一致，基线有效。 |
| **P4 修复后效果** | **#585/#586 段 `rejected by song protection`=0、`retrying (1/1)`=0 → 拒绝窗口仍未命中，AC-PROD 仍【未验证】** | 拒绝分支不可达，不能据"没触发"判定修复路径已验证。正向旁证：无假 W。 |
| **周期性 WARNING** | **本轮当前构建无新增周期签名** | 24h 内唯一整点周期签名是 #584 的 P4（`03:00/04:00/05:00`，修复前），#585/#586 段 0。 |
| **停机** | **P2 复发（第 3 次）：`12:21:27→15:10:30` = 10143s（2h49m03s），已恢复** | Note9 `adbExec` 60s 超时 → Appium 退出 → `_init_driver` 失败 → `Application stopped`；无守护拉起。 |
| **24h 可用性** | **≈66.6%** | 进程停机合计 28836s ≈ 8h00m36s（4 次 P2 + 2 次部署停）。 |
| P1（座位面板/重扫死循环） | **保持（旧错误签名 0）** | `expand_rescan` 命中 26 次均为 D/I 正常流程；`ensure_synced`=0；`avatar_card` 仅 1 次事件（O14）。 |
| P2（Appium/设备链路丢失） | **复发（24h 内 3 次真实停机）** | `16:35→19:54`、`22:02→22:26`、`08:44→10:10`、`12:21→15:10`。均外部设备/adb/Tailscale。 |
| P3 / run24 / #576 / #577 | **全部保持** | P3 仅 D 级（10 次，W=0）；`room_name_in_dialog` 仅 D（22 次，W=0）；`play_mode_key drift` 单次×2；`#576/#577`=0。 |
| **N1 严格跨路径回声** | **跨批 backfill 回声仍存在（新观察 O18），但 dispatch 已抑制、非本轮新回归** | 见 §5.3；#586 run1 有 8 次 `chat_backfill` release，topic 更新类自身消息被 backfill 重放二次落 chat.log。 |
| **N3 / #583** | **#583 已 CLOSED（`11:44:54 CST`，随 #586 上线）；#584/#585/#586 `dt=0` 重复对=0（未复现）** | 见 §6。 |
| **issue 巡检** | **无 open issue；无 `ready-for-agent`+forchain 待办** | `state=open` 全量=`[]`；`#583` 已 CLOSED（assignee=forchain，labels=bug+ready-for-agent）。 |
| **修复链判定** | **不需要进入代码修复链** | 无新周期签名、无新代码回归、P4 修复保持、#583 已修并关闭；本轮故障为既有 P2 外部链路 + N2 无守护。见 §9。 |

> 一句话：**#586 崩溃前段 W=14/E=2 全为操作突发 UI 瞬态与停机点，恢复后 W/E=0，无回归；最严重事件是 `12:21` P2 复发导致 2h49m 停机（已恢复），24h 因 3 次设备/adb 停机 + 2 次部署停，可用性仅 ≈66.6%。P4 因未命中拒绝窗口仍待验收，N3/#583 已修复关闭。本轮无需进入代码修复链，但无守护的 N2 运维风险显著升级。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，**即使只是 WARNING**。孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史。**段 B（#586）与 #585 全段、#584 才是判断"修复保持 / 新问题"的依据**；#581 作为跨轮基线。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类（`D` 级探针单独说明）。
- `Traceback` 计数口径：记录文本（含首行）出现 `Traceback (most recent call last)` 即计 1。
- chat 重复对口径：同一**首行文本**按时间排序后相邻两次出现（k 次记 k−1 对）；严格跨路径回声 = 存在 `released: chat_backfill` 时间 R 满足 `t1 < R < t2`、`t2 − R ≤ 90s` 且 `dt > 0`。
- 停机口径：相邻记录间隔 > 300s，且区间内出现 `Application stopped` 与下一次 `logger 设置完成`。人为 `!stop` 暂停（进程存活）**不计停机**。

---

## 2. 段 A｜24h 全窗口（`12-13 15:12:07 → 12-14 15:12:07`）

### 2.1 按文件分布（合计 5335 条）

| 文件 | 记录 | D | I | W | E | C | Traceback | 窗口内时段 / 构建 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-13_16-08-04.log` | 327 | 125 | 193 | 4 | 1 | 4 | 0 | 15:12→16:08（旧构建） |
| `UShareIPlay_2026-12-13_16-35-01.log` | 134 | 25 | 107 | 0 | 2 | 0 | 0 | 16:08:45→16:35:01（P2 停机前） |
| `UShareIPlay_2026-12-13_19-57-06.log` | 96 | 9 | 80 | 1 | 0 | 6 | 0 | 19:54:07→19:57:06 |
| `UShareIPlay_2026-12-13_22-02-08.log`（#581） | 1220 | 432 | 654 | 43 | 46 | 45 | 4 | 19:57:47→22:02:08 |
| `UShareIPlay_2026-12-13_22-29-31.log`（暂停片） | 151 | 37 | 108 | 1 | 1 | 4 | 1 | 22:26:54→22:29:31 |
| `UShareIPlay_2026-12-14_05-54-33.log`（#584） | 931 | 329 | 592 | 3 | 0 | 7 | 0 | 00:10:58→05:54:33 |
| `UShareIPlay_2026-12-14_08-44-11.log`（#585 主段） | 887 | 348 | 526 | 1 | 2 | 10 | 0 | 05:55:40→08:44:11 |
| `UShareIPlay_2026-12-14_11-39-35.log`（#585 恢复段） | 611 | 235 | 372 | 0 | 0 | 4 | 0 | 10:10:04→11:39:35 |
| `UShareIPlay_2026-12-14_12-21-27.log`（#586 崩溃前） | 844 | 352 | 468 | 14 | 2 | 8 | 0 | 11:42:16→12:21:27 |
| `UShareIPlay.log`（#586 恢复段） | 134 | 30 | 104 | 0 | 0 | 0 | 0 | 15:10:30→15:12（+增长） |
| **合计** | **5335** | **1922** | **3204** | **67** | **54** | **88** | **5** | — |

- `Traceback` 5 条：`20:00:31`（O8 `accompany_user` StaleElement）、`20:46:53`（O11 `find_owner_seat` StaleElement）、`21:05:55`（O12 `_perform_swipe` W3C actions）、`22:01:03`（设备掉线瞬间 `check_seats_on_entry` StaleElement）、`22:29:30`（暂停瞬间 `check_seats_on_entry` StaleElement）。全部为 #581/暂停片，**#584/#585/#586 段 Traceback=0**。

### 2.2 可用性与停机（【已证实】）

```text
12-13 16:08:45 logger 设置完成
12-13 16:35:01 Application stopped        → 停机（P2：Note9 adbExec 60s）
12-13 19:54:07 logger 设置完成             → 恢复（11946s ≈ 3h19m07s）
12-13 19:57:06 Application stopped         → 计划部署停
12-13 19:57:47 logger 设置完成             → 恢复（41s）
12-13 22:02:08 Application stopped         → 停机（P2：Note9 掉线，35× _init_driver）
12-13 22:26:54 logger 设置完成             → 恢复（1486s ≈ 24m46s）
12-13 22:29:22 !stop → paused:True         → 暂停（进程存活，不计停机）
12-14 00:10:58 logger 设置完成             → #584 部署（暂停解除）
12-14 05:54:33 Application stopped         → 计划部署停
12-14 05:55:40 logger 设置完成             → 恢复（67s，#585）
12-14 08:44:11 Application stopped         → 停机（P2：Note9 adbExec 60s → Appium 退出）
12-14 10:10:04 logger 设置完成             → 恢复（5153s ≈ 1h25m53s，run33）
12-14 11:42:16 logger 设置完成             → #586 部署（#585 于 11:39:35 停）
12-14 12:21:27 Application stopped         → 停机（P2 复发：Note9 adbExec 60s → Appium 退出）
12-14 15:10:30 logger 设置完成             → 恢复（10143s ≈ 2h49m03s，本轮）
```

- **进程停机（down）6 段**：`11946 + 41 + 1486 + 67 + 5153 + 10143 = 28836s ≈ 8h00m36s`，占 24h 的 **33.4%**，可用性 ≈ **66.6%**。
  - 其中 P2 外部停机 4 段：`11946 + 1486 + 5153 + 10143 = 28728s`；部署停 2 段：`41 + 67 = 108s`。
- **人为暂停（pause，进程存活，不计停机）**：`20:00:35–20:45:16`（2681s）、`20:47:06–20:57:19`（613s）、`22:29:22–00:10:45`（6083s，部署重启解除）。
- `logger 设置完成`（SoulHandler）= **9 次**（⇒ 期间启动/重启 9 次）；`Application stopped` = **6 次**。

### 2.3 段 A 的 gaps>300s（按间隔降序，前 12）

| 区间 | 间隔 | 归因 |
|---|---:|---|
| 12-13 16:35:01 → 19:54:07 | **11946s** | 停机（P2：60s adbExec 超时后退出，人工恢复） |
| 12-14 12:21:27 → 15:10:30 | **10143s** | **停机（P2 复发：Appium 退出；本轮恢复）** |
| 12-13 22:29:31 → 12-14 00:10:58 | **6087s** | 暂停 + 部署重启（非停机） |
| 12-14 08:44:11 → 10:10:04 | **5153s** | 停机（P2：Appium 退出；run33 恢复） |
| 12-14 00:12:40 → 01:00:00 | 2840s | 夜间低活跃（直到整点 Timer）；非停摆 |
| 12-13 20:00:35 → 20:45:16 | 2681s | `!stop` 暂停（非停机） |
| 12-13 22:02:08 → 22:26:54 | 1486s | 停机（P2：设备掉线后退出） |
| 12-14 08:32:39 → 08:44:08 | 689s | 停机前低活跃，随后 `_init_driver` 失败 |
| 12-14 12:10:41 → 12:21:24 | 643s | 停机前低活跃，随后 `_init_driver` 失败（本轮） |
| 12-13 16:24:37 → 16:34:58 | 621s | 停机前低活跃静默 |
| 12-13 20:47:06 → 20:57:19 | 613s | `!stop` 暂停 |
| 12-13 16:11:38 → 16:17:05 | 327s | 长曲目/低活跃 |

- 其余 305–416s 多段均为凌晨/上午低活跃或长曲目间隔；除停机/暂停外无异常停摆。

---

## 3. 段 B｜当前构建 #586（`11:42:16 → 12:21:27` + `15:10:30 → 现在`）

```text
run1（崩溃前）n=844  D=352  I=468  W=14  E=2  C=8  Traceback=0
run2（恢复后）n=134  D=30   I=104  W=0   E=0  C=0  Traceback=0（@15:12，后续增长）
```

### 3.1 段 B run1 全部 W / E 明细（逐条）

```text
# W（14 条，全部集中在 11:56–12:05 的操作突发窗口）
11:57:00 [W] _handle_occupied_seat:1280 - No occupant for seat 10                                   # 座位时序瞬态
11:57:28 [W] wait_for_element_clickable:114 - Clickable element close_button_1 ... not found within 1.5 seconds   # 弹窗关闭按钮瞬态
11:57:40 [W] wait_for_element:66 - Element online_users:...rvBannedUsers not found within 10 seconds             # 在线抽屉未落定
11:57:40 [W] drawer_session:647 - [online_drawer] admin:𝐎𝐫𝐞𝐨.！🍪 抽屉打开后未能落定，收尾关闭            # 同上，收尾自愈
11:57:41 [W] _toggle:289 - 未找到座位面板按钮，无法切到 '展开' 状态                                  # 面板态瞬态
11:57:44 [W] react_to_page:563 - No events triggered, pressed back to exit unknown page             # 导航兜底
11:57:56 [W] send_message:155 - Chat window was already open at start of send_message, closing it first           # 聊天窗态瞬态
12:04:28 [W] wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds # 收聊天窗瞬态
12:04:28 [W] ensure_chat_window_closed:76 - Input box still visible after click outside, pressing back ... (attempt 1/2)   # 同上，退避关闭
12:04:46 [W] _handle_occupied_seat:1280 - No occupant for seat 10                                   # 座位时序瞬态
12:04:46 [W] handle:84 - Failed to find greet button                                               # 欢迎按钮瞬态
12:04:57 [W] wait_for_element_clickable:114 - Clickable element close_button_1 ... not found within 1.5 seconds   # 弹窗瞬态
12:05:21 [W] wait_for_element_disappear:145 - Element input_box did not disappear within 1.0 seconds # 同上
12:05:21 [W] ensure_chat_window_closed:76 - Input box still visible after click outside ... (attempt 1/2)          # 同上
# E（2 条，停机点）
12:21:24 [E] _init_driver:445 - 初始化 Appium Remote Driver 失败: ... adbExec 60s 超时 (Note9 getprop)             # P2
12:21:26 [E] _init_driver:445 - 初始化 Appium Remote Driver 失败: ... RemoteDisconnected                           # P2
# C（8 条，用户事件）11:57:00–12:05 期间的用户进出/管理员授予等，略（非错误）。
```

- **结论**：段 B run1 的 14 条 W 全部是 `11:57–12:05` 一段密集人机交互（授予 Oreo 管理员、开在线抽屉、`@我 关闭推荐`、改 topic、开关聊天窗）产生的 UI 瞬态，逐条自愈；**无周期、无新增代码级错误**。E=2 为 `12:21` 停机点。run2 恢复后 W/E=0。

### 3.2 段 B 回归判定（【已证实】：**无回归**）

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活（崩溃前） | `11:42:16` 启动，连续 2h39m 无重启（直到外部 P2 停机） | 通过 |
| 错误面 | W=14（全 UI 瞬态）、E=2（停机点）、Traceback=0 | 通过 |
| P1 回归 | `expand_rescan` E=0、`ensure_synced`=0 | 通过 |
| P2 回归 | 仅在 `12:21` 因外部 Note9 链路触发 | 外部 |
| P3 / run24 / #576 / #577 | P3 仅 D、drift 单次、#576/#577=0 | 通过 |
| P4 | `rejected by song protection`=0、`retrying (1/1)`=0 | 未触发（§4.2） |
| chat dt=0 | #586 run1 `dt=0` 重复对=0 | 通过 |

> **结论：#586 崩溃前段无代码回归。** 唯一 E 是外部 Appium 失效，W 均为短时 UI 瞬态。恢复段（run2）更长窗口仍在继续观察，当前 W/E=0。

## 4. 段 A 的签名聚合与周期性判定

### 4.1 W/E 签名归一化聚合（count ≥ 2）

| 签名 | 级别 | 次数 | 首末时间 | 归属 / 定性 |
|---|---|---:|---|---|
| `_init_driver:N - 初始化 Appium Remote Driver 失败:` | E | **41** | 16:34:58–12:21:26 | **P2**：16:35×2 + 22:01–22:02 的 35 次 + 08:44×2 + 12:21×2 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 7 | 19:54:15–11:57:44 | 导航兜底，事件驱动 |
| `wait_for_element_clickable:N - Clickable element close_button_N ... not found within N.N seconds` | W | 6 | 16:02:13–12:04:57 | 弹窗关闭按钮瞬态 |
| `wait_for_element_clickable:N - Clickable element input_box_entry ... not found within N seconds` | W | 4 | 16:01:57–21:52:20 | 输入框瞬态 |
| `send_message:N - cannot find input box entry, might be in loading` | E | 4 | 16:01:57–21:52:20 | 与上者成对 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 4 | 21:07:18–12:04:46 | 座位时序 |
| `handle:N - Failed to find greet button` | W | 4 | 21:07:18–12:04:46 | 欢迎按钮瞬态 |
| `_playlist_enter:N - Failed to query music in playlist` | W | 3 | 20:47:02–22:01:10 | 查询失败/设备掉线 |
| **`execute:N - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (N/N)...`** | **W** | **3** | **03:00:01–05:00:04** | **P4（#584，修复前）** |
| `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | W | 2 | 20:00:31–22:01:03 | 面板态瞬态 |
| `execute:N - Command 'playlist' failed on first attempt (Failed to query music playlist), retrying (N/N)...` | W | 2 | 20:47:02–22:01:08 | 设备掉线期间 |
| `verify_focus_consistency:N - Rescan is not self-consistent ...` | W | 2 | 21:04:30–21:29:46 | 10s 重扫自愈 |
| `wait_for_element:N - Element heat_exchange_entry ... not found within N seconds` | W | 2 | 21:10:28–21:10:38 | 同一入口双次 |
| `open_heat_exchange_entry:N - Heat exchange entry not found` | W | 2 | 21:10:28–21:10:38 | 同上 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 2 | 21:21:44–21:58:40 | 滚动未命中 |
| `check_seats_on_entry:N - Error checking seats: Traceback (most recent call last):` | E | 2 | 22:01:03–22:29:30 | 设备掉线/暂停瞬间 |
| `execute:N - Playback failed: ... Failed to query music playlist` | W | 2 | 22:01:08–22:01:10 | 设备掉线期间 |
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 2 | 12:04:28–12:05:21 | #586 聊天窗瞬态 |
| `ensure_chat_window_closed:N - Input box still visible after click outside ...` | W | 2 | 12:04:28–12:05:21 | #586 聊天窗瞬态 |

**单次（count=1）W/E（逐条）**：
- W：`16:00:21 / 21:12:37 play_mode_key drift`（recorded↔detected 互换，各单次）；`20:46:25 try_enter_existing_party: 派对关闭了`；`20:46:53 _after_party_created: Failed to seat owner`；`20:47:01 wait_for_any_element skipped`；`20:47:01 navigate_to_element 未检测到任何元素`；`20:47:02 wait_for_element_clickable search_box: runtime paused by !stop`；`20:47:02 drain: '/playlist …' cancelled by administrative !stop`；`21:10:13 wait_for_element_clickable: Stale party_setting_close`；`21:19:11 avatar_card: Seat 9 nickname not rendered within 4.0s`（O14）；`21:29:43 apply_probe_result: Seat 9 popup identifies 'Outlier'`；`21:29:44 _apply_snapshot: Seat 10 residual render clearing`；`11:57:40 online_users not found`；`11:57:40 drawer_session 未落定`；`11:57:41 _toggle '展开'`；`11:57:56 send_message chat window already open`。
- E：`20:00:31 accompany_user TB`；`20:46:53 find_owner_seat TB`；`20:47:02 query_music: failed to find search box`；`20:59:03 risk element floating_entry StaleElement`；`21:05:55 _perform_swipe TB`；`21:53:37 _handle_occupied_seat: already in seat 10`；`22:02:07 _init_driver:417 Appium 连接检测失败`。

### 4.2 周期性 WARNING 判定（本轮最重要的判定项）

- **唯一的时间/周期驱动签名是 P4**：`execute ... (Macaron 正在播放歌单，请等待), retrying (1/1)`，`x3`、`hours=3`、`min=0`（`03:00:01 / 04:00:05 / 05:00:04`）。但该签名**全部位于 #584（修复前）**；`#585/#586` 段为 **0**。关联的 `rejected by song protection` 也仅 `#584=6`、`#585/#586=0`。
- 其余所有 W 签名的 `mins` 高度分散（如 `close_button` mins=[2,4,55,57]、`react_to_page` mins=[11,45,46,54,57,58]、`greet button` mins=[3,4,7,29]），属**事件驱动**而非周期。
- **结论【已证实】**：**当前构建 #586 没有任何周期性 WARNING**；24h 内唯一周期签名是已修复的 #584 P4。本轮 P4 修复（#585）在生产"无触发"下保持，未见回退。

---

## 5. chat 日志复核

数据来源：`chat*.log`（mtime 过滤 + 时间戳裁剪，9 个文件）；release 时间戳取自 `UShareIPlay*.log` 的 `released: chat_backfill`。

### 5.1 段 A｜24h

| 指标 | 数值 |
|---|---:|
| 记录数 / 去重文本 / 重复对 | 176 / 135 / **41** |
| 重复率 | **23.3%** |
| dt=0 重复对 | **9** |
| `released: chat_backfill` 总次数 | **31** |
| 严格跨路径回声（机械规则命中） | **10** |
| dt>600s 远距重复对 | **26** |

- 高频重复（真实业务，非回声）：`进来好久了，邀请我上麦吧`（多用户、多次真实触发）、`坐着火箭来啦`（用户真实重入）、`标题已更新为: …` / `兴趣主题已更换为「…」`。

### 5.2 dt=0 重复对（9 组，全部在 #581 段）

```text
12-13 21:34:16  【心动糖果铺】恭喜「多拉 𝓐 温」… ×2
12-13 21:34:16  【心动糖果铺】恭喜「梓  墨」… ×2
12-13 21:34:16  哇塞，恭喜“-帕美Panamera”… ×2
12-13 21:34:16  【心动糖果铺】恭喜「陈 长 安」… ×2
12-13 21:34:16  【心动糖果铺】恭喜「初 代 酱 酱」… ×2
12-13 21:48:22  进来好久了，邀请我上麦吧 ×2
12-13 21:59:44  souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等4人 ×2
12-13 22:00:07  souler[HiGreg]送给Outlier ×2
12-13 22:00:07  souler[HiGreg]送给𝐎𝐫𝐞𝐨.！🍪 ×2
```

- 即 **N3 / #583** 的原始批次，仍只在 #581 段；**#584、#585、#586 段 `dt=0` 均为 0**（未复现）。

### 5.3 严格跨路径回声（§5.3 关键新增）

机械规则命中 10 组，逐条审查后可分为两类：

**（A）长 dt 的通用文案误报（非回声，8 组）**：`进来好久了，邀请我上麦吧`、`坐着火箭来啦`、`糖糖，欢迎回家` 等通用提示在数十分钟~数十小时间隔重复，release 恰好落在区间内触发机械命中，实为不同用户的真实事件。典型如 `07:26:05→07:26:58`（`坐着火箭来啦`，dt=53s）—— 同秒存在 `_handle_user_return: User returned`，属真实重入（与 run33 判定一致）。

**（B）backfill 重放导致的自身/系统消息二次落 chat.log（2 组，跨批，新观察 O18）**：

| t1 | t2 | release | t2−R | dt | 文本 |
|---|---|---:|---:|---:|---|
| 12-14 11:22:03 | 12-14 11:34:16 | 11:34:14 | 2s | 733s | `souler[Joyer]说：标题已更新为: 专注陪伴` |
| 12-14 11:20:55 | 12-14 12:10:39 | 12:09:34 | 65s | 2984s | `souler[Joyer]说：Updating topic to 乖宝的私藏歌单` |
| 12-14 11:21:16 | 12-14 12:10:48 | 12:09:34 | — | 2972s | `兴趣主题已更换为「乖宝的私藏歌单」` |

- **判据**：`12:10:39`、`11:57:40` 等服务日志同时出现 `dispatch_intake - Own message skipped, not dispatched: souler[Joyer]说：Updating topic to …`，即 **dispatch 已正确抑制，不向房间重发**；但 chat.log 仍把 backfill 重放的同一条 topic/title 更新**二次落盘**。
- **#586 run1 内 `chat_backfill` release 达 8 次**（`11:56:45 / 11:57:55 / 11:58:06 / 12:02:26 / 12:04:28 / 12:05:22 / 12:09:34 / 12:10:39`），共 16 行 `chat_backfill` 相关日志 —— 该段人机交互频繁，backfill 反复触发。
- **定性**：
  - 同一时间窗在 **#585 恢复段（`11:22:03→11:34:16`）** 也出现，故 **不是 #586 新引入的回归**，属 pre-#581/#581 遗留的回声路径（自身/系统消息经 backfill 重放二次落 chat.log）。
  - **用户不可见重复**（dispatch 已抑制），但 chat.log 作为落库记录存在重复；与 #583 的"同批（dt=0）重复"是不同路径（此处 dt 数百~数千秒）。
  - 记为 **O18（新观察）**，建议并入 #583 后续或另立跟踪；**不构成本轮修复链触发项**（dispatch 正确、事件驱动、非周期）。

---

## 6. issue 巡检结果

### 6.1 过程与账号

- 起始 `gh auth status`：当前 `OutlierChainer`（active），另有 `forchain` 已登录。
- 临时 `gh auth switch -h github.com -u forchain` → 查询 → 结束 `gh auth switch -h github.com -u OutlierChainer`，并 `gh api user --jq .login` 复核 = `OutlierChainer`（**已切回**）。

### 6.2 查询结果

| 查询 | 结果 |
|---|---|
| A：`state=open && assignee=forchain && label=ready-for-agent` | **空集 `[]`** |
| B：`state=open`（全部） | **空集 `[]`**（仓库当前无任何 open issue） |
| `gh issue view 583` | **CLOSED**，`assignees=[forchain]`，`labels=[bug, ready-for-agent]`，`closedAt=2026-12-14T03:44:54Z`（=`11:44:54 CST`，紧随 #586 上线 `11:41`），`updatedAt` 同上，title=「系统公告在一次 chat_backfill 会话内同批重复落盘（N3，待受控复现）」。 |

### 6.3 结论

- **本轮没有必须纳入开发计划的 issue**（查询 A 为空；仓库无 open issue）。
- **#583 已由 #586 修复并关闭**（`11:44:54 CST`），无需巡检侧关闭/重开动作；本轮 `dt=0` 未复现，修复方向被运行证据支持。**#583 不在本轮修复链内**（已闭环）。
- 本轮发现的跨批 backfill 回声（O18）与 #583 的"同批重复"不同路径；建议后续 triage，不在此处擅自开/改 issue。

---

## 7. 问题分级清单（P / N / O）

### P1【已修复，保持】座位面板/重扫失败死循环
- 【已证实】24h 内 `expand_rescan` 命中 26 次**均为 D/I 正常流程**（无 `expand_rescan` E），`ensure_synced`=0；`avatar_card` 仅 1 次（O14，昵称未渲染 4s，单次）。旧死循环未出现。

### P2【外部链路，复发 ×3】Appium/设备链路丢失
- 【已证实】24h 内 4 段停机：`16:35→19:54`（11946s）、`22:02→22:26`（1486s）、`08:44→10:10`（5153s）、**`12:21→15:10`（10143s，本轮）**。
- 触发源：`16:35`、`08:44`、`12:21` 均为 Note9 `adbExec` 60s `getprop` 超时 → Appium 退出；`22:01` 为 Note9 从 Appium 设备列表消失（35× `_init_driver`）。
- `#586` 段 E=2 即本轮停机点；**非代码回归**。

### P3【已修复，保持】在线人数不一致
- 【已证实】`Online users count mismatch` 24h 共 10 次，**全部 D 级**（W=0）。

### run24 两条【保持】
- `room_name_in_dialog`：24h 共 22 次，**全部 D 级**（W=0）。
- `play_mode_key drift`：`16:00:21`（recorded=random/detected=list）、`21:12:37`（recorded=list/detected=random），各单次事件驱动。

### #576 / #577【保持】
- `Error getting song/singer text`、`Playing indicator invisible`：24h 均 **0**。

### P4【已修复（#585），生产"无触发"保持】整点 `playlist` 守护拒绝后的假 W
- 【已证实】`#584` 段：`rejected by song protection`×6、`Macaron … retrying`×3（`03:00/04:00/05:00`），为修复前现象。
- 【已证实】`#585/#586` 段：`rejected by song protection`=0、`retrying (1/1)`=0、`rejected_guard=`/`retry_first_attempt=`=0 → **无假 W、无无效重试**。
- 【未验证】但同段**从未命中拒绝窗口**（无任何 `rejected by song protection`），AC-PROD 仍未验证（见 §8.1）。

### O8 / O11 / O12 / O13 / O14【观察，非问题】
- O8 `accompany_user` StaleElement `20:00:31`；O11 `find_owner_seat` `20:46:53`；O12 `_perform_swipe` `21:05:55`；O13 `heat_exchange_entry` 双次重试 `21:10:28/38`；O14 `avatar_card` 昵称未渲染 `21:19:11`。均在 #581/暂停片，#584/#585/#586 段 0 复发。

### O15【观察，风险】P2 失败后的密集重试（35×，约 2s 间隔）
- 【已证实】`22:01:04–22:02:06` 的 `_init_driver` 密集重试 35+ 次；属 P2 失败模式的一部分（有界、随退出终止）。建议评估"有界退避/快速失败"，不并入本轮。

### O16【观察】Appium 无独立崩溃日志
- 【已证实】`12:21` Appium 退出时，`w1:p1` 仅剩挂起的 `getprop`；无 `~/.appium/*.log`、journal 无 appium/OOM、无 systemd 单元，无法区分崩溃/被终止。建议 Appium 启动加 `--log` 落盘（运维/启动脚本范畴）。

### O17【观察】SIGINT 退出卡死 / `exit.` 后进程仍存活
- 【已证实】旧三件套已打印 `Service unavailable for 7200s, exit.` 但仍存活（非 daemon 线程阻塞），`kill -TERM` 才 1s 内退出。建议运维停止脚本改用 SIGTERM，并排查 `__main__.py` 的非 daemon 线程。

### O18【新增，观察】backfill 重放导致自身/系统 topic 消息二次落 chat.log（跨批）
- 【已证实】`#585 恢复段` 与 `#586 run1` 均出现 topic/title 更新被 `chat_backfill` 重放二次落盘（`11:22:03→11:34:16`、`11:20:55→12:10:39`），dispatch 已抑制发送（`Own message skipped`）；**用户不可见**、事件驱动、非周期。与 #583 同批重复不同路径；建议并入 #583 后续 triage。**不构成本轮修复链触发项。**

### N1【保持正向 + O18 残留】自身消息/系统通知重复落盘（#581 修复）
- `dt=0` 同批重复在 `#584/#585/#586` 段均为 0（#581 修复保持）；跨批 backfill 回声见 O18。

### N2【残余风险，不修代码】无守护 / 多段停机
- 【已证实】24h 停机合计 ≈8h00m36s（可用性 ≈66.6%）；`no-systemd-unit`、无 crontab。**强烈建议运维层加 systemd/supervisor/外部探活 + Appium 自拉起**（非代码范围）。

### N3 / #583【已修复并关闭】系统公告同批重复落盘
- 【已证实】#581 段 `dt=0` 9 组（`21:34–22:00`）；#584/#585/#586 段 `dt=0`=0（未复现）。#583 已随 #586（`1634fc73→540da84`）修复并 CLOSED。机制本轮仍无新增复现。

---

## 8. run33 遗留四项逐条结论（本轮必答）

### 8.1 AC-PROD / P4 修复后效果 —— 【仍未验证（未命中窗口）】

- 需命中"非歌单拥有者 + Timer 整点 playlist"拒绝窗口，复验"不重试、不打 W、仍被守护拒绝"。
- 本轮 `#585/#586` 段：`rejected by song protection`=0、`retrying (1/1)`=0、`rejected_guard=`/`retry_first_attempt=`=0。**即拒绝分支根本没有触发**（播放者始终可不被拒绝），无法观察修复后行为。
- 对照 `#584`（修复前）：`rejected by song protection`=6、`Macaron … retrying`×3 —— 说明拒绝场景在修复前确有发生，修复后样本未覆盖。
- **结论：【未验证】**（证据缺口，不是回归）。正向旁证：无任何假 W / 无效重试。

### 8.2 #584/#585 soak 两项 —— 【均仍未验证】

- **a. 真机 `/skip` 的"输入→入队"时延 <30s**：`#585/#586` 段 `skip=0`、`_console_input=0`，窗口内**无真实人工 `/skip`**。→【未验证】
- **b. 取消/让位后 `chat.log` 无对应落库记录**：窗口内无 operator pending 取消/让位场景。→【未验证】

### 8.3 #583（N3）—— 【已修复并关闭；本轮未复现】

- `#583` 状态：**CLOSED**（`closedAt 2026-12-14T03:44:54Z` = `11:44:54 CST`，随 #586 上线），assignee=`forchain`，labels=`bug`+`ready-for-agent`。
- 本轮 `#584/#585/#586` 段 `dt=0` 重复对=0（未复现）；原始 9 组仍只在 #581 段。
- 巡检侧无需关闭动作（已闭环）。附：跨批 backfill 回声（O18）为不同路径，另记观察。

### 8.4 N4 / O16 / O17 / O15 —— 【均维持观察，不升级为本轮必修】

| 编号 | 本轮表现 | 结论 |
|---|---|---|
| **N4**（重试仅写 stdout） | **已证实复发**：`12:21:27→15:10:30` 停机期间主日志全静默，`Service unavailable … retry in 300s` 与 `Service unavailable for 7200s, exit.` 只出现在服务面板 stdout（`w1:pB`）。 | 观察；建议将重试提示接入 logger（可观测性改进，非本轮必修）。 |
| **O16**（Appium 无崩溃日志） | **仍未解决**：`12:21` Appium 退出无 `~/.appium/*.log`/journal。 | 观察；建议 Appium 启动加 `--log` 落盘。 |
| **O17**（SIGINT 卡死/`exit.` 后存活） | **仍有证据**：旧进程打印 `exit.` 后仍存活，需 `kill -TERM`（1s 内退出）。 | 观察；建议运维停止用 SIGTERM + 排查非 daemon 线程。 |
| **O15**（密集重试无退避） | **仍在窗口**：`22:01:04–22:02:06` 35× `_init_driver`（~2s 间隔）。 | 观察；P2 失败模式内、有界、随退出终止。 |

> 这四项均**不升级为本轮必须修复的代码缺陷**：它们不导致停机本身（停机根因是外部 Note9 链路 + Appium 退出 + 无守护），属可观测性/运维健壮性改进，建议后续低优先级纳入。

---

## 9. 修复链判定

### 9.1 最终结论：**本轮不需要进入代码修复链**

理由：

1. **当前构建无周期 WARNING、无新代码回归**：#586 崩溃前段 W=14/E=2 全为 `11:57–12:05` 操作突发的 UI 瞬态与 `12:21` 停机点，恢复段 W/E=0；P1/P3/run24/#576/#577 均保持。
2. **P4 修复保持**：#585/#586 段 `rejected by song protection`=0、`retrying`=0，无回退（虽仍未命中拒绝窗口，属证据缺口而非缺陷）。
3. **本轮停机是既有 P2 + N2**：根因为外部 Note9 `adbExec` 60s 超时 / 设备掉线 → Appium 退出、无守护拉起；非业务代码缺陷。服务按设计进入 2h 退避（N4）。
4. **N3/#583 已修复关闭**：#584/#585/#586 `dt=0` 未复现；跨批 backfill 回声（O18）dispatch 已抑制、事件驱动、pre-existing，属观察。
5. **无 `ready-for-agent` + forchain 的 open issue**（查询 A 为空；仓库无 open issue）。

> 边界说明：若协调者要求把"重试日志接入 logger（N4）/ Appium 落盘日志（O16）/ SIGTERM 化停止（O17）/ backfill 跨批回声（O18）"作为健壮性改进，可另立低优先级条目；按本轮既定判据，它们不构成必须进入修复链的缺陷。

### 9.2 明确「不修」清单与理由

| 编号/项 | 本轮处理 | 理由 |
|---|---|---|
| P1 座位面板/重扫死循环 | 不修（保持） | 旧 E/W 签名 0 |
| P2 Appium/设备链路丢失 | 不修（外部链路；记 N2/O15） | 根因为 Note9 adb/Tailscale 抖动；非业务周期缺陷 |
| P3 在线人数不一致 | 不修（保持） | 仅 D 级，W=0 |
| run24 `room_name_in_dialog` / `play_mode_key drift` | 不修（保持） | 仅 D / 单次 W |
| #576 / #577 | 不修（保持） | 0 次 |
| O8/O11/O12/O13/O14 | 不修（观察） | 单次/重试对，事件驱动，自愈；#584/#585/#586 段 0 复发 |
| O15 密集重试 | 不修（观察） | 有界、随退出终止 |
| O16 Appium 无日志 | 不修（观察） | 运维/启动脚本范畴 |
| O17 SIGINT/exit 后存活 | 不修（观察） | SIGTERM 可停；运维改用 SIGTERM |
| O18 backfill 跨批回声 | 不修（观察，并入 #583 后续 triage） | dispatch 已抑制、事件驱动、非周期、pre-existing |
| N1 | 不修（已修，正向） | dt=0 回声 #584–#586 均为 0 |
| N2 无守护/停机 | 不修代码（运维风险，**显著升级**） | 需 systemd/supervisor/外部探活 + Appium 自拉起 |
| N3 / #583 | 已修复关闭（不并入） | #586 上线并 CLOSED；dt=0 未复现 |
| N4 重试只写 stdout | 不修（观察，建议可观测性改进） | 不影响主流程 |
| P4 修复后效果 | 不改代码（仅待复验） | 代码已修；缺一次真实拒绝窗口 |

### 9.3 与 run30–run33 量化对比

| 指标 | run30 | run31 | run32 | run33 | run34 | 变化与归因 |
|---|---:|---:|---:|---:|---:|---|
| 段 A（24h）n | 5398 | 5667 | 4860 | 4929 | **5335** | 窗口后移；含 #586 崩溃段+恢复段 |
| 段 A W / E / C | 130/75/70 | 138/110/75 | 63/51/78 | 55/53/85 | **67/54/88** | W↑（#586 操作突发 UI 瞬态 14）；E 持平（P2 41 次） |
| 段 A Traceback | 17 | 19 | 5 | 5 | **5** | 持平，单次 UI StaleElement |
| B′（#581）n/W/E/TB | 787 | 1220 | 1220 | 1220/43/46/4 | **1220/43/46/4** | 逐项一致，基线有效 |
| B（#584）n/W/E/TB | — | — | 906(部分) | 931/3/0/0 | **931/3/0/0** | 全段一致 |
| B（#585 主）n/W/E/TB | — | — | — | 887/1/2/0 | **887/1/2/0** | 逐项一致 |
| B（#585 恢复）n/W/E/TB | — | — | — | (4min) | **611/0/0/0** | 本轮补齐完整恢复段 |
| B（#586）n/W/E/TB | — | — | — | — | **844/14/2/0 + 恢复段 134/0/0/0** | 新增当前构建 |
| P4 假 W（当前构建） | — | — | 3 | 0（#585） | **0（#586）** | 修复保持；拒绝窗口未命中 |
| 停机总时长 | — | — | ≈3h44m | ≈5h11m | **≈8h00m** | 新增 2h49m（P2 复发）+ 完整窗口 |
| 可用性 | — | — | 84.4% | 78.4% | **≈66.6%** | 3 次设备停机拖累 |
| chat 24h（records/pairs/dt0） | 254/63/— | 244/65/— | 213/46/10 | 182/43/9 | **176/41/9** | dt0 全在 #581 |
| 新周期性 WARNING | 无 | 无 | P4×3 | 无 | **无** | — |
| 修复链 | 需要（P4） | 不需要 | 需要（P4） | 不需要 | **不需要** | P4 保持、#583 已修 |

---

## 10. 新问题扫描（段 B / #586 相对 run33 的 W/E 新签名）

段 B（#586）中相对 #585/#584/#581 **未出现过的 W/E 签名**（全部为 `11:57–12:05` 操作突发的 UI 瞬态，`x1` 或 `x2`，事件驱动、逐条自愈）：

```text
W x1 wait_for_element: Element online_users:...rvBannedUsers not found within N seconds
W x1 drawer_session: [online_drawer] admin:𝐎𝐫𝐞𝐨.！🍪 抽屉打开后未能落定，收尾关闭
W x1 _toggle: 未找到座位面板按钮，无法切到 '展开' 状态
W x1 send_message: Chat window was already open at start of send_message, closing it first
W x2 wait_for_element_disappear: Element input_box did not disappear within N.N seconds
W x2 ensure_chat_window_closed: Input box still visible after click outside, pressing back ... (attempt N/N)
```

- **无新 `[E]`、无新 `[Traceback]`**（E=2 均为 P2 停机点）。
- 定性：【推断】为 `11:57–12:05` 一段密集人机交互（授予管理员、开在线抽屉、`@我 关闭推荐`、改 topic、开关聊天窗）触发的一次性 UI 瞬态，均自愈；**非周期、非代码回归**，列为观察。

---

## 11. 未验证 / 遗留风险

| 项 | 分档 | 说明 |
|---|---|---|
| P4 的生产"拒绝→不重试"路径 | 【未验证】 | #585/#586 段无 `rejected by song protection`，未命中拒绝窗口。 |
| #584/#585 真机 `/skip` 时延 <30s | 【未验证】 | 窗口内无 `/skip`。 |
| #584/#585 取消/让位后不落库 | 【未验证】 | 无该场景。 |
| Appium 退出根因 | 【推断】 | Note9 `getprop` 60s 超时后进程消失；无独立 Appium 日志/OOM/journal。 |
| Note9 链路超时原因 | 【推断】 | 缺设备侧 adb/Tailscale 日志；`11:48` 探针正常，`12:21` 起超时。 |
| O18 backfill 跨批回声机制 | 【推断】 | 由 `chat_backfill` 重放触发；dispatch 已抑制发送，chat.log 二次落盘。 |
| 无守护导致的恢复延迟 | 【已证实】 | `no-systemd-unit`、无 crontab；本轮停机 2h49m 直到人工恢复（**N2 显著升级**）。 |

---

## 12. 本轮关键答案（一句话）

- **远端状态**：#586（`540da84`）`12:21:27` 因 Appium 失效停机 2h49m03s；本轮按序在 `w1:p1`/`w1:pB` 恢复（旧三件套 `kill -TERM`），收尾 `Appium 200/ready`、adb 两台 `device`、日志活跃、`W/E/TB=0`、未暂停，HEAD `540da846`。
- **24h 复核**：n=5335（W=67 / E=54 / TB=5），E 主体为 P2 的 41 次 `_init_driver`；#586 崩溃前段 W=14（操作突发 UI 瞬态）、E=2（停机点）、TB=0，恢复段 W/E=0。
- **周期性 WARNING**：**当前构建无**；唯一周期签名是修复前的 #584 P4（`03:00/04:00/05:00`）。
- **最严重问题**：P2 复发（24h 内 3 次设备/adb 停机）导致 ≈8h 停机、可用性 ≈66.6%，且无守护自动拉起（N2）。
- **修复链判定**：**不需要进入代码修复链**。
- **issue**：无 open issue；#583 已修复并 CLOSED（assignee=forchain，labels=bug+ready-for-agent）。
- **报告绝对路径**：`/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run34-health-report.md` 与 `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run34-patrol-report.md`。
