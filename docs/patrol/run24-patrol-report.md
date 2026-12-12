# run24 巡检报告（只读取证）

- 时间基准：2026-12-12 20:09 CST；日志窗口 2026-12-11 20:00:00 → 2026-12-12 20:06:10
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未改文件、未重启、未向 `w1:p1`/`w1:pB` 注入任何文本。
- 远端仓库 HEAD：`253a8625`，`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰）。

---

## 1. 服务健康

**结论：服务正常，无需重启。adb 建链正常，不是 adb 建链失败。**

| 项 | 状态 | 证据（2026-12-12 20:09:55 CST） |
|---|---|---|
| Appium | 健康 | `curl http://127.0.0.1:4723/status` → HTTP **200**，`"ready":true`，build `2.13.1`；进程 501066/501074 自 12-11 01:06:09 |
| adb | online | `adb devices` → `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 offline/unauthorized |
| Appium 会话 | 活跃 | `w1:p1` 尾部有真实 UiAutomator2 请求：`GET /source 200`、`POST /execute/sync 200`；adb logcat/instrument 进程 1168389/1168425 在跑 |
| SharePlay | 在跑 | `bash ./run.sh` 1168326、`uv run ushareiplay` 1168354、`.venv/bin/python3 .../ushareiplay` 1168357，起于 18:16:47/48（#578 部署） |
| 主循环 | 存活 | `UShareIPlay.log` 18:17:05 → 20:06:10 持续输出播放、topic、座位、补漏业务行 |
| 错误扫描 | 干净 | `pane read w1:p1 --lines 1500 \| grep -iE 'error\|traceback\|unable\|failed...'` 无输出；当前构建 `[E]=0`、`Traceback=0` |

原始关键输出：

```text
== APP_STATUS_CODE == 200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
== ADB ==
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
== PS ==
501066 Fri Dec 11 01:06:09 /bin/bash ./appium.sh
501074 Fri Dec 11 01:06:09 node /usr/local/bin/appium ...
1168326 Sat Dec 12 18:16:47 bash ./run.sh
1168357 Sat Dec 12 18:16:48 .../.venv/bin/python3 .../bin/ushareiplay
```

---

## 2. 日志复核

统计口径与 run23 一致：`MM-DD HH:MM:SS [L] ` 起算一条记录，续行并入上一条；重复 = 多行合并后的完整文本出现 >1 次。

### 2.1 服务日志（窗口内 7897 条，Traceback 0）

| 文件 | 记录 | D | I | W | E | C | 时段 |
|---|---:|---:|---:|---:|---:|---:|---|
| `UShareIPlay_2026-12-11_20-22-25.log` | 242 | 104 | 122 | 8 | 5 | 3 | 20:00:04→20:22:25 |
| `UShareIPlay_2026-12-11_22-02-24.log` | 469 | 144 | 305 | 14 | 1 | 5 | 20:23:55→22:02:24 |
| `UShareIPlay_2026-12-12_00-53-11.log` | 1342 | 557 | 729 | 15 | 12 | 29 | 22:03:33→00:53:11 |
| `UShareIPlay_2026-12-12_01-50-50.log` | 351 | 106 | 236 | 5 | 0 | 4 | 00:55:04→01:50:50 |
| `UShareIPlay_2026-12-12_02-09-02.log` | 236 | 66 | 167 | 3 | 0 | 0 | 01:51:45→02:09:02 |
| `UShareIPlay_2026-12-12_11-07-43.log` | 1528 | 566 | 936 | 20 | 1 | 5 | 02:11:03→11:07:43 |
| `UShareIPlay_2026-12-12_11-35-00.log` | 487 | 200 | 284 | 2 | 0 | 1 | 11:09:08→11:35:00 |
| `UShareIPlay_2026-12-12_15-52-46.log` (#576) | 1400 | 621 | 757 | 6 | 0 | 16 | 11:36:48→15:52:46 |
| `UShareIPlay_2026-12-12_18-14-32.log` (#577) | 1237 | 516 | 678 | 33 | 0 | 10 | 15:55:55→18:14:32 |
| **`UShareIPlay.log` (#578)** | **605** | **234** | **362** | **2** | **0** | **7** | **18:17:05→20:06:10** |
| 合计 | 7897 | 3114 | 4576 | 108 | 19 | 80 | — |

> `[C]` 绝大多数是正常用户进出 / `User returned` / 人工 `/skip`、`!stop` 控制台命令，不是故障告警。当前构建 `[C]` 7 条全部为 `静享流年…`、`厉寒…`、`清风拂过` 的进/出/返回。

当前构建唯一的 2 条 WARNING：

```text
12-12 18:18:29 [W] wait_for_element:55 - Element room_name_in_dialog:... not found within 2 seconds
12-12 19:00:53 [W] get_playlist_info:578 - play_mode_key drift detected in playlist UI: recorded=unknown, detected=random
```

### 2.2 chat 日志（窗口内 700 条；级别 `[W]/[C]` 是聊天分类标签）

| 文件 | 记录 | 去重后 | 重复条数 | 重复率 | D/I/W/E/C | 分桶 A/B/C | 时段 |
|---|---:|---:|---:|---:|---|---:|---|
| `chat.log`（部署后） | 43 | 38 | 5 | 11.6% | 0/42/0/0/1 | **0**/2/3 | 18:18:16→20:02:53 |
| `chat_2026-12-12_18-15-53.log`（部署前） | 98 | 70 | 28 | 28.6% | 0/75/17/0/6 | 24/0/4 | 15:57:05→18:15:53 |
| `chat_2026-12-12_15-19-20.log` (#576) | 153 | 91 | 62 | 40.5% | 0/120/28/0/5 | 45/2/15 | 11:37:53→15:19:20 |
| `chat_2026-12-12_11-19-43.log` | 20 | 16 | 4 | 20.0% | 0/17/3/0/0 | 4/0/0 | 11:10:16→11:19:43 |
| `chat_2026-12-12_11-02-28.log` | 99 | 83 | 16 | 16.2% | 0/94/5/0/0 | 8/0/8 | 02:12:16→11:02:28 |
| `chat_2026-12-12_02-02-36.log` | 7 | 7 | 0 | 0% | 0/7/0/0/0 | 0/0/0 | 01:53:17→02:02:36 |
| `chat_2026-12-12_01-43-49.log` | 17 | 15 | 2 | 11.8% | 0/16/0/0/1 | 0/0/2 | 00:56:14→01:43:49 |
| `chat_2026-12-12_00-52-19.log` | 205 | 109 | 96 | 46.8% | 0/144/58/0/3 | 80/1/15 | 22:06:24→00:52:19 |
| `chat_2026-12-11_21-57-10.log` | 33 | 19 | 14 | 42.4% | 0/22/9/0/2 | 14/0/0 | 20:27:08→21:57:10 |
| `chat_2026-12-11_20-17-22.log` | 25 | 17 | 8 | 32.0% | 0/19/6/0/0 | 8/0/0 | 20:08:21→20:17:22 |
| 合计 | 700 | 465 | 235 | 33.6% | 0/556/126/0/18 | 183/3/49 | — |

分桶口径：A = ≤300s 且组内含 `[W]` 的补漏回声；B = ≤60s 无 `[W]`；C = >60s。

### 2.3 run23 修复复核（重点）

**【已证实】部署边界清晰，修复生效：**

- 旧进程日志 `chat_2026-12-12_18-15-53.log` 末条 **18:15:53**，`[W]=17`、A 桶 24。
- 服务 18:16:47 重启，新 `chat.log` 首条 **18:18:16**。
- 新窗口 **43 条 / 38 去重 / 重复率 11.6% / `[W]=0` / A 桶=0**；部署报告基线为 28.6%/40.5% 与 W=17/28，目标达成。

新窗口全部重复样本：

```text
x3 【游乐场抽奖…风暴模式】 18:18:16 / 19:01:29 / 20:02:13（间隔 2593s、3644s，周期性公告，合法）
x2 【心动糖果铺】biubiubiu 35620soul币 18:53:22 / 18:53:28（间隔 6s）
x2 souler[Joyer]说：Updating topic to 古典芬芳 细嗅浪漫 19:01:57 / 19:01:59（间隔 2s）
x2 souler[Joyer]说：@清风拂过 Hi～！欢迎进房 19:38:02 / 20:02:06（间隔 1444s）
```

**backfill 对齐（部署报告要求继续观察）：** 当前构建 5 轮，`released` 时刻 18:53:22 / 19:01:57 / 19:10:12 / 19:20:14 / 20:02:06。

- 第 1 轮 release 后 6s 出现同文本（心动糖果铺）；
- 第 2 轮 release 后 2s 出现同文本（bot 自身 topic 消息）；
- 第 3、4 轮 release 后 90s 内无重复；
- 第 5 轮 release 时刻出现「@清风拂过 欢迎进房」，其上一次出现为 19:38:02（24 分钟前，已超账本 TTL 600s）。
- 即：**2/5 轮有 ≤90s 近距重复，另 1/5 轮有远距回读**；与 run23 部署报告 §3 的「2/2 命中」现象一致，属已知跨事件重复残留。

### 2.4 老问题是否复发

| 老问题 | 24h 次数与时间 | 当前 #578 | 判定 |
|---|---|---|---|
| run22 `Playing indicator invisible` | 4：02:00:44、06:00:36、12:00:52、13:00:48，最后一次在 #576 窗口 | **0**；本地主干的该日志字符串已不存在 | 未复发，#577 生效 |
| run21/22 `confirm_seat - Failed to find confirm button` | 2：12-11 20:11:43、12-12 08:59:24（均旧构建） | **0**；17:31–17:37 三次均为 `Confirmed seat selection` | 未复发 |
| run21 `_read_playlist_items:74 - Error getting song/singer text` | 13：23:01–08:00，仅旧构建文件 | **0** | 未复发，#576 生效 |
| playlist stale / StaleElementReference | 1：12-12 01:00:51（旧构建） | 0 | 未复发 |
| 补漏锚点 WARNING | 新 chat.log `[W]=0`，5 轮补漏无锚点告警 | 0 | 未复发 |

### 2.5 周期性 WARNING 聚合（24h）

| 签名 | 次数 | 时间点（部分） | 当前构建 |
|---|---:|---|---|
| `room_name_in_dialog ... not found within 2 seconds` | **15** | 20:05:21、22:06:41、00:04:44、01:53:31、02:12:29、03:02:47 …每小时附近、18:18:29 | 1（18:18:29） |
| `get_playlist_info - play_mode_key drift` | **9** | 23:01:10、01:01:02、02:00:38、03:00:37、11:11:52、12:00:47、16:00:28、17:00:21、19:00:53 | 1（19:00:53） |
| `_do_refresh_online_users - Online users count mismatch ... Retrying once` | 9 | 20:20:19、22:21:01、00:48:43、02:57:54、06:17:09、12:24:36、13:36:05、17:33:57 | 0 |
| `react_to_page - No events triggered, pressed back to exit unknown page` | 11 | 22:03:37、22:42:33、08:59:27、16:04:09、17:30:54、17:35:13 等 | 0 |
| `_handle_occupied_seat - No occupant for seat N` | 5 | 21:43:54、21:58:31、10:31:46、16:03:19、17:34:21 | 0 |
| `sweep - 达到最大滑动次数，未找到 message_content` | 4 | 20:10:08、22:53:01、16:04:47、17:33:50 | 0 |
| `wait_for_any_element: ['souler_name','user_name'] 超时`（ERROR） | **14**，集中在 12-11 20:05:35→23:19:32 | 23:19 后未再出现 | 0 |

`play_mode_key drift` 的 9 条均为 `[W]`，形态：`unknown→random` 6 条、`unknown→list` 1 条（16:00:28）、`list→random` 1 条（17:00:21）、当前 `unknown→random` 1 条；随后均调用 `_update_play_mode_key` 自愈，未观察到播放失败。

---

## 3. 结论分级清单

- **【已证实】服务与 adb 健康**：Appium HTTP 200、两台设备 `device`、真实 UIAutomator2 200 响应、SharePlay 三进程在跑、主循环持续输出；本轮未重启。
- **【已证实】#578 chat.log 去重目标达成**：部署后新窗口 `W=0`、A 桶=0、重复率 11.6%；部署前文件 `W=17`、A=24。证据：`chat_2026-12-12_18-15-53.log` 末条 18:15:53 / 新进程 18:16:47 / `chat.log` 首条 18:18:16。
- **【已证实】#577 与 #576 修复保持**：`Playing indicator`、`confirm_seat` 失败、`_read_playlist_items` WARNING 在新构建均为 0；`get_playlist_info` 无 `Playing indicator` 字符串。
- **【已证实】当前构建 W=2、E=0、Traceback=0**：两条 W 分别是启动/房档读取的 `room_name_in_dialog` 与 19:00 的 `play_mode_key drift`。
- **【已证实】24h 存在持续性周期 WARNING**：`room_name_in_dialog` 15 次、`play_mode_key drift` 9 次、在线人数 mismatch 9 次（后两者自愈）；旧构建曾出现 14 次 `wait_for_any_element` ERROR（20:05–23:19），当前已归零。
- **【推断】#578 仍有跨事件重复**：`_record_dispatched` 对两条路径都记账（`message_manager.py:339`），但账本只在补漏扫描读取（`message_manager.py:562`），TTL 600s（`:72`）。因此实时屏幕抖动可在 2–6s 内重复派发，超过 10 分钟的老行可被补漏再次读入；与 19:01:57/59、18:53:22/28、19:38/20:02 三组样本吻合。
- **【推断】19:01:57/59 的 own message 重复是记录重复**：`chat.log` 有两条 `Updating topic`，但 19:02:02 只有一次「兴趣主题已更换」，与 run23 §3.2 的守卫结论一致。
- **【未验证】非 bot 消息的重复是否引起行为重复**：本次仅文本与队列日志，没有对应的 `execute_command_messages` 对账；`backfill command added to queue` 本轮 0 条。

---

## 4. 待修清单（供下一阶段接手）

1. **P1（中）/#578 残留跨事件重复**
   - 现象：部署后 43 条 chat 记录内仍有 2 对 2–6s 近距重复 + 1 对 24 分钟远距回读；A 桶已为 0。
   - 影响面：chat.log 重复率仍 11.6%；对命令类文本有潜在重复派发风险（本轮未观测到）。
   - 代码位置：`src/ushareiplay/adapters/inbound/runtime/message_manager.py:339`（记录）、`:467-490`（账本/TTL）、`:562`（仅补漏读取）、`:72`（TTL 600s）。
   - 证据：`docs/patrol/run23-chat-log-duplication-deploy-report.md:56-74`；远端 `UShareIPlay.log` 5 轮 `released: chat_backfill` 与 `chat.log` 时间对齐（见 §2.3）。
   - 方向：让实时派发路径在派发前咨询账本，或让补漏更新实时窗口（部署报告已给建议）。

2. **P2（低）`play_mode_key drift` 周期性 WARNING**
   - 现象：24h 9 次，约每小时一次；当前 19:00:53。
   - 影响面：`get_playlist_info` 自愈更新，未观察到读取/播放失败。
   - 代码位置：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:576-582`（warning 在 578，自愈在 582）。
   - 证据：远端 9 条 `[W]get_playlist_info:... - play_mode_key drift detected...`。
   - 方向：初始化 `play_mode_key` 或把该自愈路径降级为 INFO（需协调者决定是否符合“告警必须治”的规则）。

3. **P3（低）`room_name_in_dialog` 2 秒超时 WARNING**
   - 现象：24h 15 次，几乎每次房档读取；当前 18:18:29。
   - 影响面：`read_room_title` 回退到 `chat_room_title`（`room_profile.py:240`），未观察到功能失败。
   - 代码位置：`src/ushareiplay/adapters/outbound/appium/soul/room_profile.py:233`。
   - 证据：远端 15 条 `[W]wait_for_element:55 - Element room_name_in_dialog...within 2 seconds`。

4. **P4（信息）旧构建 `wait_for_any_element ['souler_name','user_name']` ERROR 集群**
   - 14 次，12-11 20:05:35–23:19:32，之后 17 小时未复发，当前 `[E]=0`。建议继续观察，不在本轮修复。

5. **P5（信息）在线人数 mismatch 9 次 + `Failed to find singer` INFO 25 次**
   - 前者均 `Retrying once` 自愈；后者是歌单行缺少第二个 TextView 的正常分支（`qq_music_handler.py:100`），当前构建 4 次（19:00:55–19:01:11），不建议修复。

**本轮判定：当前构建无需新增修复，不重启服务。** 依据：`[E]=0`、`Traceback=0`、#578/#577/#576 目标修复均保持；P1 为部署报告已明确留档的既有残余，P2/P3 为不影响业务的自愈/回退型 WARNING。

---

## 5. 未验证 / 取不到证据的点

- 【未验证】未 dump `page_source`，无法确认屏幕消息行是否有稳定 ID，因此无法判断 18:53:22/28 的糖果铺公告是 Soul 重复广播还是补漏回读。
- 【未验证】重复的非命令消息是否造成真实重复动作；当前没有 `backfill command added to queue` 与 `execute_command_messages` 对账样本。
- 【未验证】`room_name_in_dialog` 超时的 UI 根因（动画未完成 / 弹窗被覆盖），仅确认回退逻辑可用。
- `chat.log` 是活跃文件，本报告为 **20:09 快照（43 条）**，后续仍会增长；所有百分比均以该快照为准。
- Appium 面板仅读取最近 1500 行，更早历史未纳入；但 `pane process-info` 与 adb 设备状态已独立确认无建链失败。

---

## 6. 协调者判定（本轮修复范围，由协调者 Outlier/mavis 于 2026-12-12 20:2x 下达）

巡检判定是「当前构建无需新增修复」。**协调者按用户规则推翻这一点**：用户规则是「warning 不停出现，说明出问题了 → 调用 /systematic-debugging 解决 → /pr 提交 PR → 黑盒验收 → 合并部署」。当前构建（#578，18:16:47 起）里 P2、P3 两个签名**在 24h 内反复出现且当前构建仍在发**，属于该规则的触发范围，因此本轮走完整修复链。

### 本轮修复范围（只做这三项）

| 编号 | 项 | 24h 次数 | 当前构建 | 判定 |
|---|---|---|---|---|
| P1（中） | #578 残留跨事件重复：2 对 2–6s 近距 + 1 对 24 分钟远距回读 | — | 部署后新窗口 43 条内 3 对 | **修** |
| P2（低） | `play_mode_key drift` 周期性 WARNING | 9（≈每小时） | 1 次 19:00:53 | **修** |
| P3（低） | `room_name_in_dialog` 2 秒超时 WARNING | 15（≈每次房档读取） | 1 次 18:18:29 | **修** |

### 明确不在本轮范围（观察项，别动）

| 编号 | 项 | 理由 |
|---|---|---|
| P4（信息） | 旧构建 `wait_for_any_element ['souler_name','user_name']` ERROR 集群 | 12-11 23:19 后 17 小时未复发，当前 `[E]=0` |
| P5（信息） | 在线人数 mismatch 9 次、`Failed to find singer` INFO 25 次 | 巡检判定：均自愈或正常分支（`qq_music_handler.py:100`），不改 |

### 每一项的判定标准（必须先根因，再改）

1. **先定位根因**，再决定改法；不许只把日志静音了事。
2. 若根因是**真实缺陷**（状态漂移、探测错位、重复记录）→ 修缺陷本身。
3. 若根因证明该分支是**正常/预期路径**（探测失败是常态、回退是设计）→ 按 AGENTS.md《Logging Policy》「严禁在循环监控、轮询、周期性检测中输出无行为触发的日志」把日志降到与事实相称的级别（DEBUG/INFO），**不得保留一条会周期刷屏的 WARNING**；先例见 #574「补漏锚点降到 DEBUG，别占 CRITICAL 频道」。
4. **P1 必须先判定每对重复是真重复还是合法重现**：24 分钟那对（`@清风拂过 Hi～！欢迎进房`）有可能是房间真的又发了一次（合法），不能当 bug 改。区分依据：补漏轮次与实时扫描轮次的对账、消息是否为 bot 自身发出、是否有对应 UI 事件。
5. 每项改动都要给**修复前 / 修复后的可观测计数对比**（同口径：24h 窗口的 `[W]`/`[E]` 计数、chat.log 重复率），不能只说「不再刷了」。
6. 无法证明根因的项**不要改**，如实写进报告并留给下一轮。

### 不得做的事

- 不要顺手改 P4/P5 或其它无关代码（Surgical Changes）。
- 不要合并 PR、不要部署（那是 C/D1/D2 阶段的事）。
- 不要往远端 `w1:p1` / `w1:pB` 注入普通文字；远端取证只走 `herdr --machine ushare-play-103 pane run/read`，脚本用 base64 传输。

