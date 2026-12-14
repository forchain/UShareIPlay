# run35 巡检报告（24h 日志复核 + issue 巡检 + #587 复现确认 + 修复链判定）

- 主控 task：`task_bf97e8770ef0`；dispatch：`ctx_b0f91588fe98`；run id：`run_58dbbe2e1202`；轮次：run35（2026-12-14 20:00 CST）。
- 时间基准：远端 `2026-12-14 20:11 CST`（24h 统计起点/终点）；健康取证见 [run35-health-report.md](./run35-health-report.md)。
- 当前构建 = **#586（`540da846`）**，共三段 run：`11:42:16→12:21:27`（崩溃前）、`15:10:30→16:27:04`（run34 恢复段）、`16:35:12→现在`（前序人工恢复段）。
- 24h 窗口：**`12-13 20:11:09 → 12-14 20:11:09 CST`**（滚动 24h，按记录时间戳裁剪；mtime 过滤只读近 25h 文件）。
- 记录口径：一条记录 = 以 `MM-DD HH:MM:SS [L]` 起算，续行并入上一条；`UShareIPlay*.log` 为 `^(\d\d-\d\d \d\d:\d\d:\d\d) \[([DIWEC])\](.*)$`（`]` 后**无空格**），`chat*.log` 为 `]` 后**有空格**。
- 分档沿用【已证实】/【推断】/【未验证】。
- **关键背景**：run34 恢复后，窗口内又于 `16:27:04` 发生一次 **P2 停机**（Note9 adbExec 超时），`16:34:54/58` 由前序人工恢复。本轮开端健康，未做恢复。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 段 A｜24h 全窗口 | n=**8820**，D=3922 / I=4615 / **W=111 / E=54** / C=118，`Traceback`=**5** | 9 个日志段合计（§2）。E 主体是 P2 的 41 次 `_init_driver`。 |
| 当前构建 #586（三段合计） | n=**5143**，W=**64**、E=**6**、TB=**0** | `844/14/2` + `1081/18/3` + `3218/32/1`；W 全为事件驱动 UI 瞬态，E=6 中 6 个为停机点/单次 UI 异常，TB=0。 |
| 当前构建稳定段（16:35→20:11） | n=**3218**，W=**32**、E=**1**、TB=**0** | 唯一 E 为 `19:26:01 expand_and_find_desks 座位面板按钮不在页面上`（UI 被抽屉/弹窗遮挡的单次事件）。 |
| **周期性 WARNING** | **当前构建无任何周期签名** | 窗口内唯一整点周期签名是 #584 的 P4（`03:00/04:00/05:00 retrying`，修复前）；#585/#586 段 `rejected=0`、`retrying=0`。 |
| **P4 / AC-PROD** | **仍未验证（未命中拒绝窗口）** | #585/#586 段 `rejected by song protection`=0、`retrying (1/1)`=0；无假 W，但拒绝分支未触发。 |
| **#587** | **已复现；根因为阻塞式 `play_next` 晚于命令返回才发结果消息** | `16:37:25` 用户命令 → `16:37:33` 泛化回声 → `16:37:53` `play_next` 返回 → `16:37:55` 才发 `Added …`（详见 §4）。**已纳入本轮修复链。** |
| **新发现：礼物热力值同批重复** | **当前构建 `18:55` 同一 `chat_backfill` 会话内 `16666`/`99990` 各处理两次** | `dispatch_intake:403 +16666 heat` ×2、`+99990 heat` ×2；#586 去重只覆盖无包裹 `PLAIN_CHAT` 系统公告，`GIFT_RECEIVE` 分支未覆盖（§5）。 |
| 停机 | **4 次 P2 + 1 次部署停** | `22:02→22:26`、`08:44→10:10`、`12:21→15:10`、**`16:27→16:35`（新增 488s）**；部署 `05:54→05:55`。 |
| **24h 可用性** | **≈79.9%**（停机 17337s ≈ 4h48m57s） | 4 P2（17270s）+ 1 部署（67s）÷86400s；另有 `!stop` 暂停 6087s（进程存活，未计）。 |
| N2（无守护） | **已证实**（systemd 无 unit、crontab 无项） | `systemctl` rc=1、`crontab` rc=1。 |
| issue 巡检 | **仅 `#587` 一条 open**（bug+ready-for-agent，assignee=forchain） | `gh issue list --state open` 全量只返回 #587。 |
| **修复链判定** | **需要进入修复链（#587 强制）** | 任务 §1.1 指定 #587 必须本轮修复并走完 PR→验收→合并→关闭；另有礼物同批重复建议一并处理/另立跟踪。 |

> 一句话：**#586 当前健康、无周期 WARNING、无代码回归；但 `#587`（确认消息晚于命令执行 ~30s）在当前构建 `16:37` 复现，根因是 `PlayNext.execute` 同步阻塞在 `next_driver.play_next()` 上、结果消息只能在其返回后才发；另发现礼物热力值在同批 backfill 中重复处理两次（#586 去重未覆盖 `GIFT_RECEIVE`）。窗口内 4 次 P2 停机（含新增 `16:27` 488s），可用性 ≈79.9%。本轮必须进入修复链以闭环 #587。**

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现且由**时间/轮询驱动（周期性）** = 真问题，即使只是 WARNING；孤立、事件驱动、每次自愈的告警 = 观察项。
- 段 A 是滚动 24h，含旧构建历史；判断"修复保持 / 新问题"要看**当前构建 #586 的三段 run**；#585/#584/#581 作为对照。
- 签名归一化：数字替换为 `N`，在 `W/E` 上聚类。
- `Traceback` 计数：记录文本出现 `Traceback (most recent call last)` 即计 1。
- **chat.log 时间戳口径（本轮重要）**：`chat*.log` 的时间戳是**扫描/补漏落盘时刻，不是消息实际发送时刻**。旁证：`20:07:46` 发出的 `pack ...` 确认，chat.log 落在 `20:08:48`（差 62s）。因此**不能**用 chat.log 的两行同一时间戳推断"消息 30s 后才发"；实际发送时间以 `UShareIPlay*.log` 的 `send_message` / `ui_lock` 为准。
- 停机口径：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成`。`!stop` 暂停（进程存活）不计停机。

---

## 2. 段 A｜24h 全窗口（`12-13 20:11:09 → 12-14 20:11:09`）

### 2.1 按文件分布（合计 8820 条）

| 文件 | 记录 | D | I | W | E | C | TB | 窗口内时段 / 构建 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-13_22-02-08.log`（#581） | 1097 | 406 | 562 | 42 | 45 | 42 | 4 | 20:11→22:02 |
| `UShareIPlay_2026-12-13_22-29-31.log`（暂停片） | 151 | 37 | 108 | 1 | 1 | 4 | 1 | 22:26→22:29 |
| `UShareIPlay_2026-12-14_05-54-33.log`（#584） | 931 | 329 | 592 | 3 | 0 | 7 | 0 | 00:10→05:54 |
| `UShareIPlay_2026-12-14_08-44-11.log`（#585 主段） | 887 | 348 | 526 | 1 | 2 | 10 | 0 | 05:55→08:44 |
| `UShareIPlay_2026-12-14_11-39-35.log`（#585 恢复段） | 611 | 235 | 372 | 0 | 0 | 4 | 0 | 10:10→11:39 |
| `UShareIPlay_2026-12-14_12-21-27.log`（#586 崩溃前） | 844 | 352 | 468 | 14 | 2 | 8 | 0 | 11:42→12:21 |
| `UShareIPlay_2026-12-14_16-27-04.log`（#586 run2） | 1081 | 543 | 510 | 18 | 3 | 7 | 0 | 15:10→16:27 |
| `UShareIPlay.log`（#586 run3，当前） | 3218 | 1672 | 1477 | 32 | 1 | 36 | 0 | 16:35→20:11 |
| `UShareIPlay_2026-12-13_19-57-06.log` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 全在窗口外 |
| **合计** | **8820** | **3922** | **4615** | **111** | **54** | **118** | **5** | — |

- `Traceback`=5：全部在 `12-13 20:46–22:29` 的 #581/暂停片（`find_owner_seat`、`_perform_swipe`、`check_seats_on_entry`×2 等），**#584/#585/#586 段 TB=0**。

### 2.2 段 A 的 W/E 签名聚合（count ≥ 2）

| 签名 | 级别 | 次数 | 首末 | 归属 / 定性 |
|---|---|---:|---|---|
| `_init_driver:N - 初始化 Appium Remote Driver 失败:` | E | **41** | 22:01–16:27 | **P2**：`22:01–22:02` 的 35× + `08:44`×2 + `12:21`×2 + `16:27`×2 |
| `ensure_chat_window_closed:N - Input box still visible after click outside …` | W | 16 | 15:20–19:46 | 聊天窗收尾瞬态（当前构建主要 W） |
| `wait_for_element_disappear:N - Element input_box did not disappear within N.N seconds` | W | 16 | 15:20–19:46 | 与上者成对 |
| `sweep:N - …未找到目标元素:message_content` | W | 9 | 15:43–20:07 | 消息列表滚动未命中，事件驱动 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 8 | 11:57–19:26 | 导航兜底 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 7 | 12:04–19:25 | **座位时序瞬态（含 seat 10）** |
| `wait_for_element_clickable:N - Clickable element close_button_N … not found within N.N seconds` | W | 7 | 15:23–19:06 | 弹窗关闭按钮瞬态 |
| `handle:N - Failed to find greet button` | W | 5 | 12:04–19:25 | 欢迎按钮瞬态 |
| `_playlist_enter:N - Failed to query music in playlist` | W | 3 | 20:47–22:01 | 设备掉线期间 |
| **`execute:N - Command 'playlist' failed … (Macaron 正在播放歌单，请等待), retrying (N/N)…`** | **W** | **3** | **03:00–05:00** | **P4（#584，修复前）** |
| `send_message:N - cannot find input box entry, might be in loading` | E | 3 | 21:11–21:52 | #581 UI 瞬态 |
| `check_seats_on_entry:N - Error checking seats: Traceback …` | E | 2 | 22:01–22:29 | 设备掉线/暂停瞬间 |
| `execute:N - Playback failed: … Failed to query music playlist` | W | 2 | 22:01 | 设备掉线期间 |
| `execute:N - Command 'playlist' failed … (Failed to query music playlist), retrying (N/N)…` | W | 2 | 20:47–22:01 | 设备掉线期间（非 P4） |

- 单次 W/E 不再逐条列出；关键单次项：`15:24:53 [E] avatar_card: Seat 10 未在 4.0s 打开座位卡`、`19:26:01 [E] expand_and_find_desks: 座位面板按钮不在页面上`、`15:55:41 [W] verify_focus_consistency`、`11:57` 的一批操作突发 UI 瞬态、`20:09:51 [W] _sweep_packs 福袋扫描 8 屏上限`。

### 2.3 周期性 WARNING 判定（本轮最重要的判定项）

- **当前构建 #586（16:35→20:11）的 32 条 W 全部是事件驱动 UI 瞬态**：`input_box`/聊天窗收尾对（17:04/17:27/17:37/17:40/19:04/19:10/19:46）、`sweep message_content`（16:45/16:46/16:56/17:38/20:06/20:07）、`seat 10 No occupant`（19:05/19:25）、`close_button/greet/online_users_close`（19:06/19:25）、`_toggle/react_to_page`（19:26）、`_sweep_packs`（20:09）。集中于用户进出、发命令、礼物、抽屉/座位面板交互时段，逐条自愈。
- **整点/固定间隔重复的签名只有 P4**：`execute … (Macaron 正在播放歌单，请等待), retrying (1/1)` 于 `03:00:01 / 04:00:05 / 05:00:04` 各 1 次，全部位于 **#584（修复前）**；`#585/#586` 段为 **0**。关联 `rejected by song protection` 仅 `#584=6`（`03:00/04:00/05:00` 各 2）、`#585/#586=0`。
- **结论【已证实】**：**当前构建 #586 没有任何周期性 WARNING**。24h 内唯一周期签名是已修复的 #584 P4；本轮 P4 在"无触发"下保持，无回退。

---

## 3. 当前构建 #586 回归判定（【已证实】：**无代码回归**）

| 检验项 | 证据 | 结论 |
|---|---|---|
| 启动/存活 | run3 自 `16:34:58` 连续运行 ~3h44m 无重启（至 `20:18`）；`Application stopped`=0、`paused`=0 | 通过 |
| 错误面 | 三段合计 E=6：`12:21`×2、`16:27`×2（P2 停机点）、`15:24 avatar_card`×1、`19:26 expand_and_find_desks`×1；TB=0 | 通过（无代码级 E） |
| P1 回归 | `expand_rescan` 命中均为 D/I 正常流程；`ensure_synced`=0；旧死循环签名 0 | 通过 |
| P2 回归 | 仅外部 Note9/adb 链路（`08:44/12:21/16:27` 同签名） | 外部 |
| P3 / run24 / #576 / #577 | `Online users count mismatch`=18 全 D 级；`room_name_in_dialog`=24 全 D 级；`play_mode_key drift` 仅 1 次（12-13 21:12）；#576/#577=0 | 通过 |
| P4 | `rejected by song protection`=0、`retrying (1/1)`=0 | 未触发（非回归） |
| chat 回声 | 见 §5：GIFT_RECEIVE 同批重复 → **新发现**（非本轮代码回归） | 见 §5 |

---

## 4. #587 复现确认与根因定位（本轮必修）

### 4.1 结论：**已在当前构建 #586 复现**

- 事件：`12-14 16:37:25` 用户 Tate 说 `@我 下一首 播放 No, No, No, Pt. 1`；机器人在 `16:37:55` 才发出结果消息 `Added No, No, No by The Chanters in Doo Wop Book, Pt. 1 •  to playlist @Tate`；从用户命令到最终回执 **≈32s**。与 issue 正文日志（`16:37:25 → 16:37:57`）一致。

### 4.2 精确时间线（`UShareIPlay.log`，【已证实】）

```text
16:37:25 [I] _resolve_natural_language:892 - Natural language resolution (command) executed for Tate: :next No, No, No, Pt. 1
16:37:26→31  chat_backfill（补漏扫历史，持 ui_lock；确认回声被推迟到补漏结束）
16:37:32 [D] wait_for_element_clickable - input_box_entry（开始发送确认回声）
16:37:33 [I] send_message:203 - Entered message (attempt 1): [16:37:32] next ... @Tate      ← 泛化回声，命令执行前
16:37:34 [D] acquire:95 - [ui_lock] acquired: command:next                              ← 命令真正开始（阻塞）
16:37:34→52  query_music / 搜索 / select_tab song / _prepare_music_playback …（Appium UI ~19s）
16:37:52 [I] _prepare_music_playback:417 - Found playing info: {'song':'No, No, No',...}
16:37:53 [D] acquire:101 - [ui_lock] released: command:next
16:37:53 [I] play_next:533 - Clicked next button；record_next:95 - Next Queue started by: Tate
16:37:55 [I] send_message:203 - Entered message (attempt 1): Added No, No, No by The Chanters …  ← 结果消息，命令返回后才发
16:37:57 [I] dispatch_intake:377 - Own message skipped …（补漏/扫描把两条自身消息落 chat.log）
```

- **重要澄清**：泛化回声 `[16:37:32] next ... @Tate` **确实在命令执行前（16:37:33）已输入并发送**；但它是"收到命令"的泛化回显，不是"已受理/处理中"的有意义确认。**用户真正在意的结果回执 `Added …` 只能在 `play_next` 返回后才产生**（16:37:53 → 16:37:55）。
- **chat.log 的两行同为 `16:37:57` 是扫描落盘时刻，不是发送时刻**（§1 口径），故不能据此判定回声也延迟 30s；实际回声 ~9s、结果 ~32s。

### 4.3 根因定位（下一阶段修复依据）

| 层 | 文件:行 | 说明 |
|---|---|---|
| 入站命令 | `src/ushareiplay/adapters/inbound/chat/next.py:7-9` | `NextCommand.do_process` → `controller.play_next.execute(nickname, query)` |
| 用例（阻塞点） | `src/ushareiplay/modules/playback/use_cases.py:430-434` | `PlayNext.execute` 直接同步调用 `info = self._next_driver.play_next(query)`；该调用**同步阻塞在 Appium UI 链路上约 19-24s**，期间事件循环/命令流被占住 |
| 驱动 | `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:522-540` | `play_next` 同步执行 `_prepare_music_playback`（切 QQ 音乐 → 搜索 → 选歌）→ 点 `next_button`，无异步卸载 |
| 回执编排 | `src/ushareiplay/adapters/inbound/runtime/command_manager.py:416-430` | 先发泛化回声 `[{time_prefix}] {cmd} ... @{nickname}`（第 418 行），`await process_command(...)`（第 425 行）返回后才 `send_for_message_info(..., response, ...)` 发结果 |

- **本质**：唯一"实质性确认"（`Added … to playlist`）是**命令结果**，只能在阻塞的 `play_next` 返回后生成；泛化回声虽在命令前，但不表达"已受理/正在添加"。因此用户从命令到"明确回执"体验为 ~30s。
- **修复方向（供下一阶段）**：在进入阻塞驱动前先发一条**明确的"已受理/正在添加"即时确认**，且该确认的发送不得被 `play_next` 的阻塞/`chat_backfill` 的 `ui_lock` 挤到命令之后；结果回执仍可在完成后补发。**本轮不改代码。**

> **#587 已纳入本轮修复链（任务 §1.1 强制）。** 以上根因供 `run35 修复` 阶段直接使用。

---

## 5. 新发现：礼物热力值在同批 `chat_backfill` 中重复处理（当前构建）

### 5.1 证据（【已证实】，`UShareIPlay.log`）

```text
18:55:31 [D] _scan_missed_history:610 - last_chat=souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪
18:55:31 [D] acquire:95  - [ui_lock] acquired: chat_backfill
18:55:42 [D] acquire:101 - [ui_lock] released: chat_backfill
18:55:42 [I] dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat
18:55:42 [I] dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat    ← 同批重复
18:55:42 [I] dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +9999 heat
18:55:42 [I] dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat
18:55:42 [I] dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat    ← 同批重复
```

- chat.log 同秒对应 6 行：`恭喜…16666`×2、`恭喜…99990`×2、`恭喜…9999`×1，以及 `souler[喜欢宫百万]送给Oreo`×2。**同一 `chat_backfill` 会话（`18:55:31→18:55:42`）内同文本礼物公告重复出现，且 `+16666`/`+99990` 各被 dispatch 两次。**
- 同类但影响较轻：`16:36:14 [人工] 复活了`×2（自身消息，dispatch 已抑制，仅 chat.log 重复）；`16:44:54` 用户 Tate 一条消息在 chat.log 重复（扫描重读）；`18:53:46 @我 Sugar`×2（扫描重读）。

### 5.2 根因（代码层，【已证实】）

- #586 的对称回声/同批去重（`message_manager.py:361-371`）**只对 `_is_unwrapped_system_line`（`kind == PLAIN_CHAT` 且无 `souler[...]说：` 包裹）生效**。
- 礼物恭喜行被分类为 **`ChatIntakeKind.GIFT_RECEIVE`**（`message_manager.py:399-411`），在 `backfill_system_seen` 去重**之前**就走到 `chat_logger.critical` + `dispatch_intake:403` 热力值处理，**未进入**同批去重集合。因此同批重扫的礼物公告被处理两次。
- 影响：`chat.log` 重复落盘；**热力值 `+16666`/`+99990` 各被记账/处理两次**（面包屑级：单次感谢 `@喜欢宫百万 谢谢` 于 `18:55:45` 只发一次，说明 `handle_gift_receive` 的感谢有其它抑制，但热力值日志与统计出现二次计数风险）。

### 5.3 定性

- 这是 **#583「同批重复」在 `GIFT_RECEIVE` 路径上的残留/未覆盖**，不是 #586 引入的代码回归（#586 只声明覆盖无包裹 PLAIN_CHAT 系统公告）。run34 的 #586 窗口太短（仅 `15:10–15:12`）未观测到；本轮长窗口 + 活跃礼物暴露。
- **建议**：将同批去重扩展到 `GIFT_RECEIVE`（同文本去重）或另立 issue 跟踪；由于 #583 已 CLOSED，是否重开/新开属 triage 决策。**本阶段不擅自开/改 issue，也不改代码。**

---

## 6. run34 遗留项逐条结论（本轮必答）

### 6.1 N4（重试仅写 stdout、停机日志静默）—— 【已证实复发，维持观察】
- `16:27:04→16:35:12` 停机期间主日志完全静默（488s 无记录），`Service unavailable … retry/exit` 只在服务面板 stdout。**建议**把退避/重试提示接入 logger（可观测性改进，非本轮必修）。

### 6.2 O16（Appium 无独立崩溃日志）—— 【仍未解决，维持观察】
- `~/.appium` 仅 `node_modules` + `package.json`，无 `*.log`；`journalctl -u appium` = `No entries`；journal 自 16:20 起无 appium/OOM/killed。`16:27` 退出仍无法区分崩溃/被终止。**建议** Appium 启动加 `--log` 落盘（运维/启动脚本范畴）。

### 6.3 O17（SIGINT 卡死 / `exit.` 后存活）—— 【无新增证据，维持观察】
- `16:34:54` 的恢复非本轮执行，无法确认其停止方式；run34 已证实 `kill -TERM` 可 1s 内退出、`C-c`(SIGINT) 会卡在 `threading._shutdown`。**建议**运维停止统一用 SIGTERM + 排查非 daemon 线程。

### 6.4 O15（P2 失败后密集重试、无退避）—— 【仍存在（历史段），维持观察】
- `12-13 22:01:04–22:02:06` 仍为 35× `_init_driver`（~2s 间隔，有界、随退出终止）；当前构建 `16:27` 仅 2 次（未见长 burst）。**建议**评估有界退避/快速失败，不并入本轮。

### 6.5 O18（backfill 重放致自身/系统消息二次落 chat.log）—— 【已证实，且本轮扩展到 GIFT_RECEIVE，升级关注】
- 自身消息回声仍存在（`16:36:14 [人工] 复活了`×2、`11:57` topic/title 等），dispatch 已抑制发送。
- **本轮新增严重面**：§5 的 `GIFT_RECEIVE` 同批重复会**重复处理热力值**（不只是落盘重复）。建议从"纯观察"升级为**待修复候选**，并入 #583 后续或另立 issue；**本轮不擅自改**。

### 6.6 seat 10 聚集项 —— 【复发，维持观察】
- 当前构建：`19:05:31`、`19:25:37` `[W] _handle_occupied_seat: No occupant for seat 10`；`15:23:37` 同签名；`15:24:53` `[E] avatar_card: Seat 10 未在 4.0s 打开座位卡`。均为用户进出/座位面板交互时段的事件驱动瞬态，自愈。**维持观察**（不构成本轮必修）。

### 6.7 P2 复发与 N2 停机风险 —— 【P2 第 4 次复发；N2 已证实】
- 窗口内 4 次 P2：`22:02`（35× 重试）、`08:44`、`12:21`、`16:27`（均 Note9 `adbExec`/设备平台版本超时）。新增 `16:27` 488s。
- `systemctl` 无 appium/ushare unit（rc=1）、`crontab` 无相关项（rc=1）→ **无守护，恢复靠人工**（N2 成立，运维风险）。

---

## 7. issue 巡检结果

### 7.1 过程与账号
- `gh auth status`：当前 `OutlierChainer`（active），另有 `forchain` 已登录。**只读查询，无需写操作，未切换账号。**

### 7.2 查询结果

| 查询 | 结果 |
|---|---|
| `state=open && assignee=forchain && label=ready-for-agent` | **`#587` 一条**：`[BUG] Command confirmation message should be sent immediately.`，labels=`bug,ready-for-agent`，assignee=`forchain`，createdAt=`2026-12-14T08:46:57Z` |
| `state=open`（全部） | **仅 `#587`**（无其它漏网） |

### 7.3 结论
- **本轮必须纳入开发计划的 issue：#587**（任务 §1.1 已指定，已复现并定位，见 §4）。
- 另：§5 的 `GIFT_RECEIVE` 同批重复建议由协调者决定是否新开 issue 或并入 #583 后续；本阶段不擅自开/改 issue。

---

## 8. 问题分级清单

### P0/P1（本轮必修）
- **#587 命令确认消息晚于执行（~30s）**：见 §4。**已纳入本轮修复链。**

### P2（必修/外部链路）
- **P2 Appium/设备链路丢失（4 次 P2 停机）**：`22:02`、`08:44`、`12:21`、**`16:27`**，均 Note9 `adbExec`/设备平台版本超时 → Appium 退出 → `Application stopped`。**非业务代码缺陷**；根因在外部 Note9/adb/Tailscale，且无守护（N2）。

### P3（观察，建议修）
- **新：GIFT_RECEIVE 同批重复导致热力值二次处理**（§5）：建议扩展 #586 去重到礼物路径或另立 issue。**建议进入修复链候选（与 #587 并列或紧随）。**

### 观察项（不构成本轮必修）
| 编号 | 本轮表现 | 结论 |
|---|---|---|
| N4 重试只写 stdout | `16:27→16:35` 停机主日志静默 488s | 观察；建议接入 logger |
| O16 Appium 无崩溃日志 | `~/.appium` 无 `*.log`、journal 无条目 | 观察；建议 `--log` 落盘 |
| O17 SIGINT 卡死/`exit.` 后存活 | 无新增证据（恢复非本轮） | 观察；运维用 SIGTERM |
| O15 密集重试无退避 | `22:01–22:02` 35×（历史段） | 观察；有界、随退出终止 |
| O18 backfill 自身/系统回声 | 自身消息重复落盘 + §5 礼物重复 | **升级关注**（见 P3） |
| seat 10 | `19:05/19:25 [W]`、`15:23 [W]`、`15:24 [E]` | 观察；事件驱动、自愈 |
| P3 在线人数不一致 | `Online users count mismatch`=18 全 D 级 | 保持（W=0） |
| run24 `room_name_in_dialog` | 24 次全 D 级 | 保持 |
| `play_mode_key drift` | 12-13 21:12 单次 | 保持 |
| #576/#577 | 0 次 | 保持 |

### P4（已修复，保持；AC-PROD 未验证）
- `#584` 段 `rejected by song protection`=6、`Macaron … retrying`×3（`03:00/04:00/05:00`，修复前）。
- `#585/#586` 段：`rejected by song protection`=0、`retrying (1/1)`=0、`rejected_guard=`/`retry_first_attempt=`=0 → **无假 W、无无效重试**；但**从未命中拒绝窗口**，AC-PROD 仍【未验证】。

---

## 9. run34 遗留四项（AC-PROD / soak ×2 / N4-O16-O17-O15）逐条答案

| 项 | 结论 |
|---|---|
| **AC-PROD / P4 修复后效果** | 【仍未验证】`#585/#586` 段拒绝分支 0 命中；无假 W 作正向旁证。需命中"非歌单拥有者 + Timer 整点 playlist"拒绝窗口。 |
| **#584/#585 soak a：真机 `/skip` 输入→入队 <30s** | 【仍未验证】窗口内**无真实用户 `/skip`**；仅 `15:40:21` 一条控制台 `/info`、以及内部低质量自动 `skip_song`（`16:08:35/36`、`17:14:29/30`、`18:40:56/58`）。 |
| **#584/#585 soak b：取消/让位后 chat.log 无对应落库** | 【仍未验证】当前构建无 `cancelled by administrative !stop`、无 `operator_deferred`/`flush_pending`/让位场景。 |
| **N4** | 【已证实复发】停机主日志静默；维持观察。 |
| **O16** | 【仍未解决】无 Appium 日志/journal；维持观察。 |
| **O17** | 【无新增证据】恢复非本轮；维持观察。 |
| **O15** | 【仍存在历史段】22:01 35×；维持观察。 |

---

## 10. 修复链判定

### 10.1 最终结论：**需要进入修复链（强制闭环 #587）**

理由：
1. **#587 已在当前构建复现**（§4），任务 §1.1 明确要求本轮修复并走完 PR→验收→合并→关闭。
2. 根因清晰、范围收敛：`PlayNext.execute` 同步阻塞 + 回执编排晚于结果（§4.3）。
3. **另建议**把 §5 的 `GIFT_RECEIVE` 同批重复（热力值二次处理）纳入本轮修复或紧随其后的 issue；它不是 #586 代码回归，但有功能性影响（重复计数）。
4. 当前构建本身无周期 WARNING、无代码回归；4 次 P2 停机为外部设备/链路 + 无守护（N2），**不属业务代码修复范围**。

### 10.2 明确「不修」清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| P2 Appium/设备链路丢失 | 不修代码（记 N2/O15） | 根因为 Note9 adb/Tailscale 抖动；非业务周期缺陷 |
| P1 / P3 / run24 / #576/#577 | 不修（保持） | 旧签名 0 或仅 D 级 |
| N4 / O16 / O17 / O15 | 不修（观察） | 可观测性/运维健壮性改进，非本轮必修 |
| O18（含 §5 礼物重复） | 建议修（P3 候选） | 用户不可见的落盘重复；但礼物热力值二次处理有功能影响，建议扩展去重 |
| seat 10 | 不修（观察） | 事件驱动、自愈 |
| AC-PROD / soak 两项 | 不改代码（仅待复验） | 代码已修；缺真实窗口/场景 |

---

## 11. 与 run34 量化对比

| 指标 | run34（窗口 15:12 基准） | run35（窗口 20:11 基准） | 变化 |
|---|---:|---:|---|
| 段 A（24h）n | 5335 | **8820** | 窗口后移 + 当前 run 高活跃（含大量 D 级 UI） |
| 段 A W / E / C / TB | 67 / 54 / 88 / 5 | **111 / 54 / 118 / 5** | W↑（当前构建长窗口 UI 瞬态），E 持平（41× `_init_driver`），TB 持平 |
| #586 段 n/W/E/TB | 844/14/2/0 + 134/0/0/0 | **844/14/2 + 1081/18/3 + 3218/32/1 = 5143/64/6/0** | 补齐 `15:10–16:27` 与 `16:35–20:11` 两段完整 run |
| 停机总时长 | ≈8h00m | **≈4h48m57s** | 老 3h19m 停机滚出窗口；新增 `16:27` 488s |
| 可用性 | ≈66.6% | **≈79.9%** | 回升（窗口效应），但 P2 次数 3→4 |
| 周期性 WARNING | 无 | **无** | 一致 |
| #587 | — | **复现 + 根因定位** | 新增必修复项 |
| GIFT 同批重复 | 未观测（#586 窗口过短） | **发现（§5）** | 新增观察/修复候选 |
| 修复链 | 不需要 | **需要（#587）** | — |

---

## 12. 本轮关键答案（一句话）

- **远端状态**：健康；`#586`（`540da846`）自 `16:34:58` 稳定运行，Appium 200/ready、adb 两台 device、日志活跃、本 run 无停无暂停；**本轮未做恢复**。
- **24h 复核**：n=8820（W=111 / E=54 / TB=5），E 主体为 P2 的 41 次 `_init_driver`；当前构建 #586 三段 W=64/E=6/TB=0，全为操作突发 UI 瞬态与停机点。
- **周期性 WARNING**：**当前构建无**；唯一周期签名是修复前的 #584 P4。
- **#587**：**已复现**（16:37，命令→结果回执 ≈32s）；根因在 `PlayNext.execute` 同步阻塞 `next_driver.play_next()`、结果消息滞后；**已纳入本轮修复链**。
- **新发现**：`GIFT_RECEIVE` 同批 backfill 重复导致热力值二次处理（18:55），建议修/另立 issue。
- **最严重运维问题**：窗口内 4 次 P2 停机（新增 `16:27` 488s）、可用性 ≈79.9%、无守护（N2）。
- **修复链判定**：**需要（#587 强制）**。
- **报告绝对路径**：`/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run35-health-report.md` 与 `/Volumes/Data/github.com/forchain/UShareIPlay/docs/patrol/run35-patrol-report.md`。
