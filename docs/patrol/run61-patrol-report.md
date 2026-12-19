# run61 巡检报告（24h 日志复核 + 增量/构建段复核 + issue 巡检 + run60 §4.1 十八项逐条核对 + #600 两项 P2 复验 + 修复链判定）

- 主控 task：`task_5c3e75504292`；dispatch：`ctx_6777583c8963`；轮次：run61（2026-12-20 00:1x–00:3x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-20 00:10:28 CST`**（窗口终点）→ 复检健康快照 **`2026-12-20 00:31:10 CST`**（间隔 **20m42s = 1242s**）；详见 [run61-health-report.md](./run61-health-report.md) §2。
- 本轮 24h 分析窗口（段 A）：**`12-19 00:10:28 → 12-20 00:10:28 CST`**（86,400s，按日志记录时间戳裁剪）。
- 本轮增量窗口（段 B）：**`12-19 22:16:51 → 12-20 00:10:28 CST`**（**6,817s**，约 1h53m37s；run60 末次 accept 快照 `22:16:51` → 本轮首轮快照）。
- 本轮当前构建段（段 C）：**`12-19 22:13:18 → 12-20 00:10:28 CST`**（进程启动 → 首轮快照，**7,030s = 1h57m10s**；首日志 22:13:34），运行构建 = **#600（`db32b83be6a81a5de092be3a47e3089aaafda693`，PR #600 `fix(runtime): 修复 run60 巡检两项 P2 缺陷（非就绪房间自愈、/admin 资料卡重试） (#600)`，tag `v0.350.2`）**，run60 于 `2026-12-19 22:13:18 CST` 部署启动。因 #600 启动晚于 run60 末次快照（22:16:51 属于 #600），**段 B 是段 C 的子集**；C 相对 B 多出的 22:13:18–22:16:51 窗口内无 W/E/C/TB（C 与 B 的 W/E/C/TB 完全相同）。
- 构建分段与文件↔构建映射（按文件首末记录时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 标记重新核对，不沿用 run60 假设）：
  - `UShareIPlay_2026-12-19_06-05-46.log` = **#597**（全段 `12-18 16:15:37–12-19 06:05:46`，n=3652；24h 窗口内裁为 `12-19 00:12:16–06:05:46`，n=793）。
  - `UShareIPlay_2026-12-19_15-47-29.log` = **#598**（`12-19 06:06:37–15:47:29`，n=2937；06:06:37 `logger 设置完成`）。
  - `UShareIPlay_2026-12-19_22-12-29.log` = **#599**（`12-19 15:49:46–22:12:29`，n=2517；15:49:46 启动 markers；22:12:29 轮转）。
  - `UShareIPlay.log` = **#600**（`12-19 22:13:34→`；22:13:34 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup`；快照 1 时 raw 2000 行/168376 B，分析读取时 records n=1806 到 00:18:23）。
  - chat：`chat_2026-12-19_04-57-56.log`（#597，12-18 16:16:25–12-19 04:57:56，n=398）、`chat_2026-12-19_15-47-09.log`（#598，06:07:21–15:47:09，n=257）、`chat_2026-12-19_22-12-36.log`（#599，15:50:35–22:12:36，n=289）、`chat.log`（#600，22:15:07 起，分析时 n=152）。
- 基线核对：编排者 00:0x 基线（HEAD `db32b83`、tag `v0.350.2`、Appium PID 2880692/2880695、SharePlay PID 3562736/3562764/3562768、adb 双设备）与本轮 00:10:28 官方快照一致；本地 HEAD `fd7a0b5`（`docs: 归档 run60 巡检报告`）= `origin/main`，远端 `db32b83` 落后 1 个 docs 归档提交属既定行为，未改动远端。快照 2（00:31:10）保持健康。
- **关键结论（本轮）**：
  1. **健康/服务：全程健康、无停机、无人工恢复**：HEAD/PIDs/Appium 200/ready/adb 双设备/`git status` 快照 1/2 未变；`Application stopped`=0；`logger 设置完成` 仅 22:13:34 ×2；`timers_running=true`；`party_id_current/target=FM15321640`。主日志 2000→2224 行（+224 行），chat 213→251 行（+38 行）。
  2. **#600 段（段 C/B）：W=18 / E=3 / C=56 / Traceback=1**；**A（24h）：W=77 / E=9 / C=134 / Traceback=3**。当前构建 #600 新发 1 条 Python Traceback：**22:40:33 `[E]_perform_swipe:294 - Error performing swipe: Traceback ... InvalidElementStateException: Unable to perform W3C actions`**（伴随 22:40:33 W `sweep:501 - scroll_container_until_element: 滑动失败，终止:message_content`；操作者 22:40:28 `!stop` 暂停后发生；chat_backfill 正常释放）。另 2 条 E：**22:45:12 `invite_user_to_seat:1492` 邀请 锦鲤想點 入座 3 号座位失败 `StaleObjectException`**（操作者 22:45:08 `!stop` 暂停；`_toggle 收起` W×2）、**23:25:03 `send_message:157 - cannot find input box entry, might be in loading`**（W `input_box_entry tvChat not found within 10 seconds`；随后 press_back/collapse seat panel）。#600 另有 4 次 W `sweep:526 达到最大滑动次数，未找到目标元素:message_content`（23:12:36/23:16:57/23:17:54/23:20:59，均在 chat_backfill 内，聊天窗正常关闭）。
  3. **#600 P2-A 非就绪房间自愈：无合格触发样本（未验证）**：三个 #600 新日志 marker 均 0（`Soul room page missing message_content anchor` / `Recovered Soul ready page from non-ready` / `Non-ready Soul page still missing`）。#600 段唯一 ≥20s 缺 `message_content` 的 snapshot run 为 **22:34:01→22:34:46（45s，`['input_box_entry']`×4 + `[]`×2）**，位于 `seat_auto_invite:石碘` 22:33:56–22:35:02 占 ui_lock + 席板展开/chat_backfill/在线刷新工作期；main log 22:34:00/22:34:46 `No events triggered, but UI is busy (ui_lock locked). Skip auto press_back.`——工作期占用，不是 P2-A 漏触发。`state.ready` 最大 gap **1734s（22:44:20→23:13:14）**是操作者 `!stop` 暂停 22:45:08–23:10:03（main log gap 1490s）+ 恢复后工作期；>90s 共 7 段，无持续非就绪 UI 卡死。
  4. **#600 P2-B /admin 资料卡：成功路径已验证；重试/关闭失败分支无样本（未验证）**：22:35:31 `command.received admin /admin 1 nick Chainer` → 22:35:54 抽屉打开 → 22:36:03 `Found element: sender_nickname` / `Clicked user element for Chainer` → 22:36:06 `command.result success:true`（`Invited Chainer as administrator`）+ `dismiss_admin_confirm` + `close_profile_card`；`重新定位并重试一次`=0、`资料卡没有出现`=0、`未能通过 ivClose`=0、`manage_admin` E=0。随后 22:36:09 有 1 次 `react_to_page` press_back W（非连续 2 次）；22:35:53→22:36:06 总耗时约 13s（drawer 打开 22:35:54→sender_nickname 22:36:03 约 8s）。
  5. **driver.reinit 在 #600 复发了 2 次（不是 0），均成功恢复、ctx 字段齐全、`blocked_s ≤ 90s`、recovery 失败 0**：① `22:39:55→22:40:14` `trigger_method=switch_to_app, op=write, blocked_seconds=0.048, attempt_index=1, duration_ms=19288` → `recovery.reinitialized {retry:false, blocked_s:0.048, elapsed_s:19.337}` + `recovery.no_retry`；与操作者 `!stop` resume（22:39:55）及 Chainer `/recommend off` 同秒，`command.result success:false error=Failed to switch to Soul app`（silent）。② `23:10:03→23:10:16` `trigger_method=get_page_source, op=read, blocked_seconds=0.02, attempt_index=1, duration_ms=12546` → `recovery.reinitialized {retry:true, blocked_s:0.02, elapsed_s:12.567}` + `recovery.retry`；同秒操作者 `!stop` resume（并 `_skip_expired_repeat_timers` 跳过 3 个过期 timer 重排到次日）。`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 全 0；`driver.request_timeout` 0。
  6. **Timer**：`timers_running: true` 稳定；21:00（#599 段）`keyword_21` 触发 `/keyword run 经典` 成功（21:00:03），其后 Timer 内部 `/playlist 粤语经典｜偏偏中意广东歌` 首试+重试均因 `search_entry` 20s 未找到失败（`command.result success:false` 21:01:05；`command.retry` 1）；22:00 未触发（#599 于 21:31:05 被操作者 Oreo `/timer stop` → `Timer manager stopped`；#600 22:13:34 才重启）；23:00 未触发（操作者 `!stop` 暂停 22:45:08–23:10:03；resume 时 `_skip_expired_repeat_timers` 将 `keyword_23_1`/`theme_sleep`/`timer_23` 重排到 2026-12-20 23:00）；00:00:08 `notice_0`（`/notice sorry, hello, excuse me`，result success 00:00:09；00:04:27–00:05:08 实际编辑并 `Notice set successfully`）与 `keyword_0`（`/playlist 官方 纯音乐`，result success 00:00:50；topic `舒缓治愈心灵的音乐` 00:01:01/02 成功）全部触发并成功。
  7. **#599 遗留/滚入异常（在 24h A 段内，非 #600 段）**：21:00 Timer playlist 双试失败（上述）；21:19 `:pack redeem`（Oreo）期间 `get_element_text:290` W×7（`每日0点清零` 元素 stale；命令最终 success 21:19:47）；#599 最大 `state.ready` gap 353s（21:11:48→21:17:41）是两名用户进房 `seat_auto_invite`（最后的轻语. 21:11:43–21:13:48；建筑千万的梦 21:13:56–21:16:23）+ chat_backfill（21:16:35–21:17:41，21:17:25 sweep W）工作期；21:31:05 Oreo `/timer stop`（`Timer manager stopped`）成功。
  8. **#599 P2-1/P2-2 复验无样本**：P2-1 礼物重复派发： #600 `Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0；chat.log 5 条礼物公告接收者是 Oreo/Aurora（非房主 Joyer），未进入 GIFT_RECEIVE 路径 → **本轮未验证（等下一个 to room_owner 礼物事件）**；AC-SAME/跨批同款亦无样本。P2-2 stale click：`Element went stale before click`=0、`click_at_until`=0、`StaleElementReferenceException` 在 #600 仅 22:45:12 invite 事故 2 条记录（StaleObjectException 主错 + 汇总行；非 click_at_until）；00:00 notice 路径正常完成（No stale E/TB）；具体 stale→WARNING 分支未触发 → **未验证**。
  9. **issue 巡检**：本地 `2026-12-20 00:10:08 CST` 两条 `gh issue list` 查询均 `[]`，活跃账号 `forchain` → **无 open issue**，不纳入开发计划（§4）。
  10. **修复链判定：A（进入修复链）**。理由：当前构建 #600 内新发 Traceback（22:40:33 `_perform_swipe` InvalidElementStateException）+ 3 条 E 级功能失败（22:45:12 invite StaleObjectException、23:25:03 send_message:157、22:40:33）+ 2 次 driver.reinit 复发（其中 22:39:55 导致 `/recommend off` `Failed to switch to Soul app` 命令失败）+ #600 内 `sweep` 达到最大滑动次数 4 次集中复发（8 分钟内）；另有 24h 内 #599 段 21:00 Timer playlist 双试失败（`command.result success:false`）。详见 §7。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**7849**，D=3526 / I=4103 / **W=77 / E=9** / C=134，`Traceback`=**3** | #597 窗口内 n=793（W6/E3/C15/TB1）+ #598 n=2937（W26/E2/C30/TB1）+ #599 n=2517（W27/E1/C33/TB0）+ #600 n=1602（W18/E3/C56/TB1）（§2.1）。 |
| 增量窗口日志（22:16:51→00:10:28） | n=**1467**，D=714 / I=676 / **W=18 / E=3** / C=56，`Traceback`=**1** | 首条 22:19:12，末条 00:07:58；按小时 22:n348（W10/E2/C16/TB1）、23:n794（W8/E1/C33）、00:n325（C7）；段 B 全为 #600（§2.2）。 |
| `db32b83`（#600）全段（22:13:18→00:10:28） | n=**1602**，D=747 / I=778 / **W=18 / E=3** / C=56，`Traceback`=**1** | 与 B 的 W/E/C/TB 相同；C 额外 22:13–22:16:51 段无 W/E/C/TB（§2.2）。 |
| 巡检窗口内停机 | **无（`Application stopped`=0、无进程重启）** | 快照 1/2 PIDs/HEAD 未变；`logger 设置完成` 仅 22:13:34 ×2（#600 启动一次）；无运行期重启；`PAUSED` 为操作者 `!stop`（A5/B4/C4）。 |
| 驱动重初始化 / 超时事件 | **#600 段：2 次 reinit（22:39:55→22:40:14、23:10:03→23:10:16）；`driver.request_timeout`=0；`recovery.failed`/`retry_failed`/`driver.reinit.error`=0** | #600 events 8 条 reinit/recovery 记录；`blocked_s` 0.048/0.02（≤90s），ctx 含 `trigger_method/op/blocked_seconds/attempt_index/duration_ms`；均 IT 成功（§3.1）。A 24h 另含 #597 3 组历史（全 #597，ctx `{}`）。 |
| `state.ready` 间隔 | **#600 最大 1734s（22:44:20→23:13:14，含操作者 `!stop` 暂停）；>90s 7 段；B 同；A 最大 1734s，>90s 32 段** | #600 >90s 列表见 §2.4；无持续非就绪 UI 空窗；唯一 45s 无 `message_content` run 在 `seat_auto_invite` 工作期（ui_lock 忙）。A 分构建最大：#597 222s、#598 380s、#599 353s、#600 1734s。 |
| 周期性 WARNING 判定 | **无固定间隔/轮询驱动的 W/E【已证实】；但 #600 有集中复发的 `sweep`（n=4）与 3 条新 E/TB，构成修复链触发** | 段 B n≥2 签名 5 组均为事件驱动/工作期；A 12 个 n≥2 签名均为事件驱动或历史（§2.3）；`sweep` 4 次在 8 分钟内（23:12–23:21），每次 chat_backfill 正常收尾（§3.11/§7.2）。 |
| 房间/派对事件 | **自有房 FM15321640 稳定；Timer 运行态** | `room_state.json`=`{"expected_party_id": null}`（mtime 10:16:09）；`party_id_current/target=FM15321640`；`timers_running:true`；22:13:35 `Room ID updated: None -> FM15321640`。 |
| Timer 状态 | **true；21:00 触发但 playlist 失败；22:00/23:00 因操作者停 Timer/`!stop` 暂停未触发；00:00 触发成功** | #599 21:00:02 `keyword_21` → `/keyword run 经典` success；21:00:06 Timer `/playlist 粤语经典｜偏偏中意广东歌` 双试失败 21:01:05；#599 21:31:05 `/timer stop` → stopped；#600 22:13:34 started；23:10:03 resume skip backlog；#600 00:00:08 `notice_0` + `keyword_0` 双 success（§3.2）。 |
| Traceback 趋势 | 24h=3（#597 00:13:01 历史 + #598 12:02:34 历史 + **#600 22:40:33 新发**）；B/C=1 | #600 `_perform_swipe:294` InvalidElementStateException Traceback；#599 0 条 Python Traceback（19:00 playlist stale 为 Appium Stacktrace，不计 TB）。 |
| #600 两项 P2 复验 | **P2-A：无合格样本（未验证）；P2-B：成功路径已验证，重试/close 失败分支未验证** | P2-A marker 全 0；唯一 45s 无 message_content run 为 `seat_auto_invite:石碘` 工作期；P2-B `/admin 1` 22:35:31→22:36:06 success，无 retry/E/press_back×2（§3.12/§3.13）。 |
| #599 两项 P2 复验 | **P2-1 未验证（无 to-room_owner 礼物样本）；P2-2 未验证（无 click_at_until/stale 样本）** | #600 Gift received/Heat/handle=0；chat 5 条礼物均非房主；`Element went stale before click`=0、`click_at_until`=0；notice 路径 00:04–00:05 正常完成（§3.4/§3.7）。 |
| run54 修复验证 | #3 radar/radio 本轮 16:00/17:00 正向（历史）；#1 `AlreadyRoomAdmin` 仍无样本；旧失败 0 新增 | `expand_and_find_desks` 1 条为 I 正常恢复（23:28:21），`Failed to open party settings panel`=0，`party_setting_title` 2D（22:15 启动读取）；`AlreadyRoomAdmin` 0（§3.10）。 |
| #589 回归 | #600 无 to-room_owner 礼物样本；A 段历史 #597/#598 Gift 3/Heat 2/handle 10 | #600 Gift 0、Heat 0、handle 0；chat 5 条非房主礼物公告（§3.4）。 |
| #592/#593 回归 | **无回退证据；脚本化 AC-E2E 未做** | A：ui_lock 444/444、cbf 139/139、scan 138、LOCK_W_E 60、TB_IN_LOCK 2；B：98/98、28/28、27、15、1；C：102/102、29/29、28、15、1（§3.3）。 |
| #587 `:next` 回归 | A 段 4/2/4（09:42、15:38 两批，历史）；B/C 0 | `正在添加` A4/B0/C0、`Clicked next button` A2、`Next Queue` A4（§3.5）。 |
| P4 / `play_mode_key` / D 级 | `Playback rejected` 0/0/0；`Playback started` A20/B1/C1；`Playback failed` A3/B0/C0；`play_mode_key drift` A2/B0/C0；D 级：Online mismatch A23/B8/C8（+still A5/B1/C1），room_name A27/B1/C2；guest 回执 A148/B22/C24 全 I | 均保持既有分类（§3.6/§5⑯-⑱）。 |
| issue 巡检 | **无 open issue（两个查询均空/`[]`）** | 2026-12-20 00:10:08 CST 本地只读 `gh issue list`，活跃账号 `forchain`（§4）。 |
| **修复链判定** | **A（进入修复链）** | #600 新发 Traceback（22:40:33）、3 条 E、2 次 reinit 复发（含 `/recommend off` 失败）、`sweep` n=4 集中复发；#599 段 21:00 Timer playlist 双试失败（§7）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现（周期性/集中复发）= 真问题；孤立、事件驱动、每次自愈的 W 告警可标「自愈/可接受」并给出理由；可复现功能缺陷、Traceback 新发/复发、服务行为异常、需修的 open issue 构成修复链触发条件。
- **判定 A 触发条件（任一）**：① 官方窗口内存在周期性/集中复发的 WARNING/ERROR；② Traceback 增长/当前构建新发 Traceback；③ 可复现功能缺陷；④ 需要修的 open issue（含 ready-for-agent）；⑤ 服务进程健康但行为异常。
- **签名归一化**：数字替换为 `N` 在 W/E 上聚类；`Traceback` 计数 = 记录文本（续行合并）出现 `Traceback` 即计 1。Appium `Stacktrace:` / `StaleObjectException` / `StaleElementReferenceException`（非 Python Traceback 记录）不计 Traceback，但单独统计并在对应项说明。
- **操作者行为口径**：远端日志中的 `_console_input`（Chainer/Oreo 的 `!stop`、`/info`、`/timer list`、`/playlist`、`/admin 1`、`/timer stop`、`:pack ...`、输入文字等）为服务既有操作者交互，不是本轮巡检注入；涉及暂停/恢复、`/recommend off` 失败、Timer stopped 等结论中将其作为上下文/诱因（因果标【推断】）。
- **`chat*.log` 时间戳口径**：时间戳是扫描/派发落盘时刻，不是消息实际发送时刻；不据此推断发送延迟或用户行为。chat 记录文本含续行（如 `速去看看>>`）合并后作为同一条。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；构建切换（#598 06:06:37、#599 15:49:46、#600 22:13:34 启动）为部署重启，不计停机。`!stop` 控制台暂停（进程存活）不计停机但单列；Long main log gap 1490s（22:45:13→23:10:03）即操作者暂停。
- **`logger_init`**：日志 `AppHandler logger 设置完成` 行（每次启动 2 行：SoulHandler/QQMusicHandler）；>2 行（>1 次启动）意味着期间重启过。
- **窗口边界**：官方 24h / 增量（B）/ 构建段（C）统计终点固定为**首轮快照 00:10:28**；00:10:29–00:31:10 为复检健康快照，单列不混入官方统计。
- **段 B 起点**：使用 run60 末次 accept 快照 `22:16:51`；因 #600 于 22:13:18 启动，B 全在 #600 内；C 从 22:13:18 起。
- **guest 回执口径**：`Silent command suppressed screen message: ... 当前处于他人房间，仅支持点歌功能，群管理功能已禁用` 为 `[I]` 级拒绝回执；不是 W/E，不计入 W/E 签名表。
- **#600 新日志 marker（从 `git show db32b83` diff 提取）**：P2-A：`Soul room page missing message_content anchor for ...; attempting recovery`（W）、`Recovered Soul ready page from non-ready state after closing chat window`（I）、`Recovered Soul ready page from non-ready state after recheck`（I）、`Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page`（W）；P2-B：`点击 ... 后资料卡未出现，重新定位并重试一次`（W）、`点击 ... 后资料卡没有出现`（W）、`[online_drawer] 未能通过 ivClose 关闭在线用户抽屉，保持原状等待下一轮恢复`（W，来自 `use_cases.py:737` / `close()` 语义）。
- **`LOCK_W_E`/`TB_IN_LOCK` 口径（本轮实现）**：按时间顺序追踪 `[ui_lock] acquired:`/`released:` 计数，W/E 记录或含 `Traceback` 的记录落在锁计数 >0 时分别计 `LOCK_W_E` / `TB_IN_LOCK`；`chat_backfill`/`scan` 用 `acquired: chat_backfill` / `released: chat_backfill` / `_scan_missed_history` 计数。用于观察锁平衡，不替代 run60 既有逐条明细。

---

## 2. 本轮窗口

### 2.1 24h 窗口 `12-19 00:10:28 → 12-20 00:10:28`（86,400s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay_2026-12-19_06-05-46.log`（#597，窗口内） | 793 | 317 | 452 | 6 | 3 | 15 | 1 | 12-19 00:12:16 | 12-19 06:05:46 |
| `UShareIPlay_2026-12-19_15-47-29.log`（#598） | 2937 | 1296 | 1583 | 26 | 2 | 30 | 1 | 12-19 06:06:37 | 12-19 15:47:29 |
| `UShareIPlay_2026-12-19_22-12-29.log`（#599） | 2517 | 1166 | 1290 | 27 | 1 | 33 | 0 | 12-19 15:49:46 | 12-19 22:12:29 |
| `UShareIPlay.log`（#600，至快照） | 1602 | 747 | 778 | 18 | 3 | 56 | 1 | 12-19 22:13:34 | 12-20 00:07:58 |
| **TOTAL（主日志）** | **7849** | **3526** | **4103** | **77** | **9** | **134** | **3** | — | — |
| chat（4 文件，窗口裁剪） | 796 | 0 | 762 | 0 | 0 | 34 | 0 | 12-19 00:13:02 | 12-20 00:09:08 |

- chat 说明：段 A chat 首条 `12-19 00:13:02`，末条 `chat.log` 00:09:08（快照 1 时 mtime）。
- 按小时（主日志）：

| 时段 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-19 00 | 585 | 261 | 302 | 6 | 3 | 13 | 1 |
| 12-19 01 | 74 | 24 | 48 | 0 | 0 | 2 | 0 |
| 12-19 02 | 26 | 0 | 26 | 0 | 0 | 0 | 0 |
| 12-19 03 | 39 | 24 | 15 | 0 | 0 | 0 | 0 |
| 12-19 04 | 43 | 8 | 35 | 0 | 0 | 0 | 0 |
| 12-19 05 | 20 | 0 | 20 | 0 | 0 | 0 | 0 |
| 12-19 06 | 148 | 25 | 123 | 0 | 0 | 0 | 0 |
| 12-19 07 | 267 | 101 | 161 | 3 | 0 | 2 | 0 |
| 12-19 08 | 137 | 56 | 80 | 0 | 0 | 1 | 0 |
| 12-19 09 | 280 | 128 | 150 | 0 | 0 | 2 | 0 |
| 12-19 10 | 872 | 425 | 419 | 16 | 1 | 11 | 0 |
| 12-19 11 | 345 | 153 | 184 | 2 | 0 | 6 | 0 |
| 12-19 12 | 185 | 81 | 103 | 0 | 1 | 0 | 1 |
| 12-19 13 | 253 | 110 | 137 | 4 | 0 | 2 | 0 |
| 12-19 14 | 160 | 66 | 92 | 0 | 0 | 2 | 0 |
| 12-19 15 | 428 | 178 | 245 | 1 | 0 | 4 | 0 |
| 12-19 16 | 469 | 237 | 222 | 2 | 0 | 8 | 0 |
| 12-19 17 | 305 | 132 | 159 | 6 | 1 | 7 | 0 |
| 12-19 18 | 272 | 116 | 153 | 0 | 0 | 3 | 0 |
| 12-19 19 | 146 | 56 | 87 | 3 | 0 | 0 | 0 |
| 12-19 20 | 197 | 82 | 114 | 0 | 0 | 1 | 0 |
| 12-19 21 | 891 | 455 | 407 | 16 | 0 | 13 | 0 |
| 12-19 22 | 588 | 261 | 298 | 10 | 2 | 17 | 1 |
| 12-19 23 | 794 | 391 | 361 | 8 | 1 | 33 | 0 |
| 12-20 00 | 325 | 156 | 162 | 0 | 0 | 7 | 0 |

- 分构建小时分布（关键）：
  - **#597（窗口内 00:12–06:05）**：合计 n=793（W6/E3/C15/TB1）；首条 00:12:16、末条 06:05:46。
  - **#598（06:06–15:47）**：合计 n=2937（W26/E2/C30/TB1，含 10:27 历史礼物重复/10:15:49 send_message:174/12:02:34 stale TB 等 run59/60 已记录项）。
  - **#599（15:49–22:12）**：合计 n=2517（W27/E1/C33/TB0；含 16:46 304s 空窗、17:22:40 manage_admin E、19:00 playlist stale、21:00 playlist 双试失败、21:19 get_element_text W×7 等）。
  - **#600（22:13–00:10 统计终点）**：22:n483（W10/E2/C16/TB1）、23:n794（W8/E1/C33）、00:n325（C7）；合计 1602（W18/E3/C56/TB1）。
  - 小时总分布见上表（按合并后的记录按实际时间戳归桶）。

### 2.2 增量/构建段 `22:16:51 → 00:10:28`（段 B，6,817s）与 `22:13:18 → 00:10:28`（段 C，7,030s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay.log`（#600 增量，B） | **1467** | 714 | 676 | **18** | **3** | 56 | **1** | 22:19:12 | 00:07:58 |
| `UShareIPlay.log`（#600 全段，C，进程启动起） | **1602** | 747 | 778 | **18** | **3** | 56 | **1** | 22:13:34 | 00:07:58 |
| chat.log（B） | 128 | 0 | 120 | 0 | 0 | 8 | 0 | 22:18:04 | 00:09:08 |
| chat.log（C） | 132 | 0 | 124 | 0 | 0 | 8 | 0 | 22:15:07 | 00:09:08 |

- 段 B 按小时：22 n=348（D167/I153/W10/E2/C16/TB1）；23 n=794（D391/I361/W8/E1/C33）；00 n=325（D156/I162/C7）。
- 段 C 按小时：22 n=483（D200/I255/W10/E2/C16/TB1）；23 n=794（同 B）；00 n=325（同 B）。C 相对 B 的额外记录（22:13:34–22:16:51）无 W/E/C/TB。
- **段 B 全部 W/E 明细（18 W + 3 E；C 同，C 额外无）**：

| 时间 | 级别 | 签名/原文（截断） | 定性 |
|---|---|---|---|
| 22:35:52 | W | `_handle_occupied_seat:1288 - No occupant for seat 9` | Chainer 22:35:30 进房 `seat_check:9` 座检瞬态；22:35:53 收起/释放；工作期、自愈。 |
| 22:36:09 | W | `react_to_page:658 - No events triggered, pressed back to exit unknown page` | `/admin 1` + `/recommend off` 22:36:06 成功收尾后 1 次 press_back；事件驱动（非连续 2 次）。 |
| 22:37:42 | W | `_handle_occupied_seat:1288 - No occupant for seat 9` | 操作者 22:37:26 `!stop` 暂停后座检瞬态。 |
| 22:37:42 | W | `_toggle:295 - 未找到座位面板按钮，无法切到 '收起' 状态` | 同上，暂停/座板收起路径 W；自愈。 |
| 22:40:33 | **E** | `_perform_swipe:294 - Error performing swipe: Traceback (most recent call last):`（`gesture_handler.py:291` → Appium `InvalidElementStateException: Unable to perform W3C actions`） | **新发 Python Traceback**；操作者 22:40:28 `!stop` 暂停中；chat_backfill 内 swipe 失败，随后 `sweep:501` W，ui_lock 正常释放（§7.2 P2-A）。 |
| 22:40:33 | W | `sweep:501 - scroll_container_until_element: 滑动失败，终止:message_content` | 同上 E 的伴随 W；chat_backfill 22:40:35 释放锁并因暂停停止事件处理。 |
| 22:41:39 | W | `react_to_page:658 - No events triggered, pressed back to exit unknown page` | 操作者 22:41:35 `!stop` resume 后；未知页 press_back。 |
| 22:41:46 | W | 同 `react_to_page:658 ... pressed back` | 同批第二次 press_back；事件驱动。 |
| 22:44:20 | W | `handle:84 - Failed to find greet button` | 22:44:19 Tate、锦鲤想點 进入；greet 按钮未找到；随后 22:45:08 暂停。 |
| 22:45:12 | **E** | `invite_user_to_seat:1492 - 邀请 锦鲤想點 入座 3 号座位失败: Message: androidx.test.uiautomator.StaleObjectException ...` | **新发 E 签名**；`_auto_invite_to_isolated_desk:1165` 汇总 I（22:45:13）同事件；操作者 22:45:08 `!stop` 暂停后；`_toggle 收起` W×2（22:45:13）；`seat_auto_invite:锦鲤想點` 锁正常释放（§7.2 P2-B）。 |
| 22:45:13 | W | `_toggle:295 - 未找到座位面板按钮，无法切到 '收起' 状态` ×2 | 同上邀请失败后 collapse 无法切收起；事件驱动。 |
| 23:10:19 | W | `react_to_page:658 - No events triggered, pressed back to exit unknown page` | 操作者 23:10:03 `!stop` resume + reinit 23:10:16 后；未知页 press_back。 |
| 23:12:36 | W | `sweep:526 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | `chat_backfill` 23:12:18 acquire，anchor `金樽月澜泽坐着火箭来啦` 未找到；随后 23:12:38 input_box_entry/input_box 找到、`Chat window closed successfully via click outside`、lock 释放；自愈但属集中复发（§7.2 P2-F）。 |
| 23:16:57 | W | 同 `sweep:526 ... 达到最大滑动次数` | chat_backfill 23:16:41 acquire，anchor 恭喜莫念初…；23:16:58–23:17:00 正常关闭聊天窗并释放；同上。 |
| 23:17:54 | W | 同 `sweep:526 ... 达到最大滑动次数` | chat_backfill 23:17:38 acquire（`/info` 23:17:36 后）；23:17:55–17:57 正常关闭聊天窗并释放；同上。 |
| 23:20:59 | W | 同 `sweep:526 ... 达到最大滑动次数` | chat_backfill 23:20:41 acquire，anchor 🪴 说文本；23:21:00–21:02 正常关闭聊天窗并释放；随后 `/timer list`；同上。 |
| 23:24:17 | W | `_handle_occupied_seat:1288 - No occupant for seat 9` | Chainer 23:23:59 返回 → seat_check:9 座检瞬态；23:24:52 打开 9 号卡；23:25:04 collapse/release。 |
| 23:25:03 | W | `wait_for_element_clickable:114 - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds` | 随后 E send_message:157；seat_check:9 / follower_message 路径；press_back/collapse；见下一行。 |
| 23:25:03 | **E** | `send_message:157 - cannot find input box entry, might be in loading` | **新发 E 签名**；10s 等待 input_box_entry 失败；随后 23:25:03 press_back、23:25:04 collapse seat panel、release seat_check:9、23:25:05 W `handle:84 - Failed to find greet button`、`follower_message` 事件返回 True（§7.2 P2-C）。 |
| 23:25:05 | W | `handle:84 - Failed to find greet button` | 同 23:25:03 上下文；事件驱动。 |

- **段 B/C 全部 C 级 56 条**（均为用户进出/操作者 console/UI 级记录；逐条）：
  - 22:33:56 User entered: 石碘；22:35:30 User entered: Chainer；22:37:18 User returned: Chainer；22:37:26 `!stop`/paused: True；22:39:55 `!stop`/paused: False；22:40:28 `!stop`/paused: True；22:41:33 `手头`；22:41:35 `!stop`/paused: False；22:44:19 User entered: Tate、User entered: 锦鲤想點；22:45:08 `!stop`/paused: True；23:10:03 `!stop`/paused: False；23:13:14 User left: Tate、User left: 石碘、User entered: Anna、User entered: 等等练不大.、User entered: 🪴、User entered: 清钰、User entered: 没有歌怎敢说心事～；23:17:14 `/info`；23:17:35 User left: 没有歌怎敢说心事～、User left: Anna；23:21:03 `/timer list`；23:22:43 `/playlist`；23:23:59 User returned: Chainer；23:24:30 `handle:72 - User returned: Chainer`；23:25:38 `/playlist`；23:27:27 User entered: Souffle；23:30:29 User left: 锦鲤想點、User left: 等等练不大.；23:33:44 `!stop`/paused: True；23:34:30 `!stop`/paused: False；23:40:50 User entered: 哑巴新娘👰🏻；23:41:58 User left: 哑巴新娘👰🏻；23:42:05 console文字 `我还以为是杨千嬅的歌 声音好想`；23:51:05 User entered: 🌸喵叁；23:52:10 User left: 🌸喵叁；23:53:22 User entered: 笙    已婚拒聊；23:54:35 User left: 笙    已婚拒聊；23:56:27 User left: 清钰；23:58:49 User entered: 𝓐𝓾𝓻𝓸𝓻𝓪✨；00:01:41 User entered: 香菜；00:03:39 User returned: 香菜；00:05:21 User left: 🪴、Souffle、Chainer、香菜；00:07:58 User left: 𝓐𝓾𝓻𝓸𝓻𝓪✨。均正常。
- 段 B/C `Application stopped`=0；`logger 设置完成`=0；`Traceback` B/C=1（22:40:33）；`paused: True`=4；`_console_input`=14；C 额外无 W/E/C（22:13:34–22:16:51 仅启动/初始状态与 idle 记录）。
- **段 B/C events**（`events.jsonl` `artifacts/20261219-221321-d292ee55`，至 00:10:28 裁剪）：C total **4453**（全 INFO）；`state.snapshot` 1454、`state.ready` 1440、`automation.post_party_create.signal` 1440、`message.dispatch.suppressed` 24、`command.received/dispatch/result` 各 14、`message.dispatch.screen` 14、`queue.drain.start/end` 12/12、`queue.enqueue` 4、`driver.reinit.start/ok` 2/2、`recovery.reinitialized` 2、`recovery.no_retry` 1、`recovery.retry` 1、`app.start`/`driver.init.start/ok` 1、`NON_INFO`=0；B total **4380**（全 INFO；state.snapshot 1433、ready 1419、signal 1419、suppressed 22、screen 14、commands 13/13/13、queue drain 11/11、enqueue 4、reinit 2/2、recovery.reinitialized 2、no_retry 1、retry 1、NON_INFO=0；`app.start/driver.init`=0，因 B 起点已在启动后）。
- 段 B/C 命令结果（events）：
  - **C 14 条**：success 12 / fail 2（22:15:57 `/seat 3` by 不约儿童~𝓨o🐏🐏 业务拒绝 `User Macaron has no empty adjacent seat`，INFO silent；22:40:14 `/recommend off` fail `Failed to switch to Soul app`，见 §7.2 P2-D）。其余：22:30:25/22:31:28 `:pack list` by Oreo success（22:30:51/22:31:56，silent=False）；22:35:31 `/admin 1` by Chainer success 22:36:06；22:36:06 `/recommend off` by Chainer success 22:36:07；23:17:36 `/info` by Joyer success；23:21:03 `/timer list` by Joyer success；23:22:44 `/playlist` by Joyer success 23:23:09；23:24:29/23:25:06 `/recommend off` by Chainer success；23:25:51 `/playlist` by Joyer success 23:26:06；00:00:09 Timer `/notice sorry, hello, excuse me` success；00:00:09 Timer `/playlist 官方 纯音乐` success 00:00:50。
  - **B 13 条**：C 去掉 22:15:57 `/seat 3`（在 B 起点前）；success 12 / fail 1（22:40:14 recommend）。
  - `command.retry` B/C = 0；`message.dispatch.suppressed` B=22/C=24 全 INFO；`message.dispatch.screen` 14/14（无 sent:false 记录）。

### 2.3 周期性 WARNING 判定（重点）

- **段 B/C n≥2 签名（5 组 W；全部事件驱动/工作期，非固定周期；其中 sweep 集中复发）**：

| # | 级别 | 签名（归一化） | n | 时间点 | 判定 |
|---:|---|---|---:|---|---|
| 1 | W | `react_to_page:N - No events triggered, pressed back to exit unknown page` | 4 | 22:36:09、22:41:39、22:41:46、23:10:19 | 分别跟随 `/admin` 成功收尾、操作者 resume、reinit 后未知页；事件驱动；非周期。 |
| 2 | W | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 4 | 23:12:36、23:16:57、23:17:54、23:20:59 | 均在 `chat_backfill` 内，间隔 4m21s/57s/3m05s；事件驱动但 8 分钟内集中复发 4 次；每次聊天窗正常关闭、无 E/TB；归 P2-F 复核（§7.2）。 |
| 3 | W | `_handle_occupied_seat:N - No occupant for seat N` | 3 | 22:35:52、22:37:42、23:24:17 | 用户进房/返回 `seat_check:9` 瞬态；事件驱动。 |
| 4 | W | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | 3 | 22:37:42、22:45:13、22:45:13 | 操作者暂停/auto-invite 失败后座板不在页面；事件驱动。 |
| 5 | W | `handle:N - Failed to find greet button` | 2 | 22:44:20、23:25:05 | 用户进入/返回时 greet 瞬态；事件驱动。 |
| — | W | `sweep:N - scroll_container_until_element: 滑动失败，终止:message_content` | 1 | 22:40:33 | 与同日 E `_perform_swipe` Traceback 同事件；非周期（见 P2-A）。 |
| — | W | `wait_for_element_clickable:N - Clickable element input_box_entry:...tvChat not found within N seconds` | 1 | 23:25:03 | 与 E `send_message:157` 同事件；见 P2-C。 |

- **24h 窗口 n≥2 签名（12 组，均事件驱动或历史，无固定间隔/轮询重复；无「与历史同量级」替代判断）**：

| # | 级别 | 签名（归一化） | n | 构建分布 | 时间跨度 | 判定 |
|---:|---|---|---:|---|---|---|
| 1 | W | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 9 | #597:1, #598:2, #599:2, #600:4 | 00:13:21→23:20:59 | chat_backfill anchor 未找到；事件驱动；#600 集中 4 次（P2-F）。 |
| 2 | W | `_handle_occupied_seat:N - No occupant for seat N` | 9 | #597:1, #598:4?, #599:1, #600:3 | 07:34:46→23:24:17 | 进房/返回座检瞬态；事件驱动。 |
| 3 | W | `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found within N.N seconds` | 7 | #597:#598:#599 历史；#600 0? | 00:14:37→16:16:23 | 弹窗关闭回退等待；历史事件驱动。 |
| 4 | W | `react_to_page:N - No events triggered, pressed back to exit unknown page` | 7 | 历史 + #600 4 | 10:15:55→23:10:19 | 未知页 press_back；事件驱动。 |
| 5 | W | `get_element_text:N - Error getting element text: ... 每日N点清零 ... is not linked to the same object in DOM anymore...` | 7 | #599:7（21:19 单次 `:pack redeem`） | 21:19:03→21:19:45 | 单命令 burst；Appium stale，命令最终 success；P3 观察。 |
| 6 | W | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | 4 | #597:1, #600:3 | 00:13:02→22:45:13 | 事件驱动。 |
| 7 | W | `handle:N - Failed to find greet button` | 3 | #598:1, #600:2 | 13:38:51→23:25:05 | 事件驱动。 |
| 8 | W | `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | 2 | #597:1 (00:14:26), #600:1 (23:25:03) | 跨构建孤立两次 | 与 E `send_message` 输入框缺失同族；#600 见 P2-C。 |
| 9 | W | `wait_for_element_clickable:N - Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul` | 2 | #597:1, #598:1 | 00:51:26→10:20:13 | 历史事件驱动。 |
| 10 | W | `wait_for_element:N - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within N seconds` | 2 | #599:2（同一 21:00 命令双试） | 21:00:36、21:01:05 | 单命令双试失败（§7.2 P2-E）。 |
| 11 | W | `_playlist_enter:N - Failed to query music in playlist` | 2 | #599:2（同上） | 21:00:36、21:01:05 | 同上。 |
| 12 | W | `execute:N - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` | 2 | #599:2（同上） | 21:00:36、21:01:05 | 同上。 |

- 其余 A 段 n=1 W/E 签名 21+7 个（详见 §3.11 新问题扫描及 §5）；`E send_message:N cannot find input box entry` n=2（00:14:26 #597、23:25:03 #600）。
- 结论：**无固定间隔/轮询驱动的周期性 WARNING/ERROR【已证实】**；但存在集中复发/新发行为异常：#600 `sweep` n=4（8m）、#600 新 TB/E、#599 21:00 Timer playlist 双试失败、21:19 单命令 stale W×7。未用「与历史同量级」替代判断；逐项按根因/影响进入 §6.2/§7.2。

### 2.4 停机时间线、暂停、可用性与 `state.ready`

- **24h/增量非计划进程停机：无**（`Application stopped`=0、无进程重启；快照 1/2 PIDs 未变）。`logger 设置完成`：A=6（#598 06:06:37 ×2、#599 15:49:46 ×2、#600 22:13:34 ×2；仅三次部署启动）；B=0；C=2（#600 启动一次）。`Application stopped` A/B/C=0。
- **控制台暂停（操作者 `!stop`）**：A `paused: True`=5（#597 00:36:55 181s 历史 + #600 4 次：22:37:26–22:39:55 149s、22:40:28–22:41:35 67s、22:45:08–23:10:03 1495s、23:33:44–23:34:30 46s）；B/C=4（#600 4 次，共约 1757s）。C 中 22:45:08–23:10:03 的 1495s 暂停导致 main log 22:45:13→23:10:03 1490s gap 与 state.ready 1734s gap；进程存活，不计停机。
- **驱动重初始化**：C/B=2 次（22:39:55→22:40:14；23:10:03→23:10:16），详见 §3.1；A events `driver.reinit.start` 4 / `ok` 5 / `error` 0（其中 3 组 ok 属 #597：00:12:16 的 start 在窗口起点 00:10:28 前、00:40:08、00:44:36；#598/#599 0；#600 2）。`driver.request_timeout` A/B/C=0；`recovery.failed`/`retry_failed` A/B/C=0。
- **`state.ready` 间隔（events）**：

| 范围 | n | first | last | max gap | >30s | >90s |
|---|---:|---|---|---:|---:|---:|
| A（24h） | 39389 | 12-19 00:13:30 | 12-20 00:10:27 | **1734s** | 123 | 32 |
| A/#597 | 11806 | 00:13:30 | 06:06:12 | 222s | 14 | 4 |
| A/#598 | 17802 | 06:07:35 | 15:49:18 | 380s | 39 | 6 |
| A/#599 | 8341 | 15:50:50 | 22:13:08 | 353s | 38 | 13 |
| A/#600 | 1440 | 22:15:30 | 00:10:27 | **1734s** | 29 | 7 |
| B（22:16:51→00:10:28） | 1419 | 22:16:51 | 00:10:27 | **1734s** | 28 | 7 |
| C（22:13:18→00:10:28） | 1440 | 22:15:30 | 00:10:27 | **1734s** | 29 | 7 |

- **段 B/C `state.ready` >90s 全列表（7 段，C 与 B 同；C 另多 22:15:30→22:16:08 38s 属 >30s）**：

| 起 → 止 | gap | 归类 |
|---|---:|---|
| 22:44:20 → 23:13:14 | **1734s** | 操作者 `!stop` 暂停 22:45:08–23:10:03（1495s；main log gap 22:45:13→23:10:03 =1490s）+ 恢复后 seat/chat/online 工作期；非读停滞、非非就绪卡死。 |
| 22:35:30 → 22:40:18 | 288s | `/admin 1`（22:35:31–22:36:06）+ `/recommend off`；操作者 `!stop` 暂停 22:37:26–22:39:55（149s）；22:39:55–22:40:14 reinit 19.3s；ready 22:40:18。 |
| 23:13:14 → 23:17:35 | 261s | 23:13:14 多名用户进出（Tate/石碘 left；Anna/等等练不大./🪴/清钰/没有歌 entered）后的座检/自动邀请/在线刷新工作期；23:17:14 `/info`；ready 23:17:35。 |
| 00:02:49 → 00:05:21 | 152s | 00:03:39–00:04:27 `seat_auto_invite:香菜` + 00:04:27–00:05:08 notice 编辑/`Notice set successfully` + 00:05:11–21 在线刷新工作期。 |
| 23:27:27 → 23:29:57 | 150s | Souffle 23:27:27 进房后座检/自动邀请/chat_backfill/在线刷新工作期。 |
| 22:41:53 → 22:44:20 | 147s | 操作者 22:41:35 resume 后 seat_expansion/seat_inspect 22:41:55–? + `collapse_seats`/用户 22:44:19 进入工作期。 |
| 22:33:58 → 22:35:30 | 92s | `seat_auto_invite:石碘`（22:33:56–22:35:02，席板展开）+ chat_backfill（22:35:07–23）+ refresh（22:35:23–30）；内含 22:34:01–22:34:46 45s 无 message_content run（ui_lock locked，被抑制）；ready 22:35:30。 |

- 说明：**无一段是驱动读停滞**（`state.snapshot` 持续；`driver.request_timeout`/reinit 仅上述两次且已恢复；`ui_lock` 工作期可解释）；**无一段是持续非就绪消息锚点卡死**（唯一 ≥20s 无 message_content run 在 22:34 工作期内且 `ui_lock` 忙）。分类为「工作期占用/操作者暂停」而非「真读停滞」。
- **#600 段 `state.snapshot` anchors 分布**：C：`['message_content','input_box_entry']` 1440、`['input_box_entry']` 4、`[]` 10（总 1454）。B：1419 / 4 / 10（总 1433）。缺失 `message_content` 连续 run：≥5s 仅 **22:34:01→22:34:46 45s**（4×`input_box_entry` + 2×`[]`，fg Soul）与 **22:41:39→22:41:46 7s**（2×`[]`）；其余 6 个短 run <5s/少于 3 条；`no_msg runs total=8 >=20s=1`。无 `state.snapshot.error`。
- **A 段 anchors 分布**：40112 snapshots = both 39389 / only input_box_entry 703 / `[]` 20。A 段 ≥20s 缺 `message_content` run 共 9 段（历史 + #600）：
  - #597：03:32:12→03:35:45 213s（input_box_entry 139）
  - #598：10:15:51→10:16:29 38s（empty4/input_box1）；10:21:10→10:24:15 185s（input_box 68）；13:21:11→13:22:09 58s（input_box 37）；13:31:23→13:32:18 55s（input_box 35）；15:02:30→15:08:41 371s（input_box 229）；15:10:38→15:11:18 40s（input_box 4/empty2）
  - #599：**16:46:34→16:51:28 294s**（input_box 180；对应 run60 P2-A，已由 #600 修复方向覆盖）
  - #600：22:34:01→22:34:46 45s（input_box 4/empty2，`seat_auto_invite:石碘` 工作期）；另 22:41:39→22:41:46 7s（empty2，未入 ≥20s 表）
  - 注：16:46 段 304s `state.ready` gap（16:46:32→16:51:36）仍在 A 段；#600 部署后未出现同类非就绪卡死。
- **主日志记录间隔 >300s（Gaps）**：
  - **A（24h）**：count=22，最大 **1490s**（22:45:13→23:10:03，操作者 `!stop` 暂停）。全部列表：22:45:13→23:10:03 1490s；03:18:28→03:35:47 1039s；06:46:47→07:00:00 793s；19:35:35→19:42:48 433s；15:01:51→15:08:43 412s；03:47:16→03:53:54 398s；05:29:58→05:36:19 381s；02:42:03→02:48:24 381s；18:33:27→18:39:44 377s；03:35:53→03:42:06 373s；05:14:48→05:20:54 366s；19:29:45→19:35:35 350s；19:42:48→19:48:32 344s；05:03:09→05:08:46 337s；02:11:36→02:17:13 337s；00:56:31→01:02:07 336s；12:32:05→12:37:40 335s；04:08:34→04:14:07 333s；16:46:16→16:51:30 314s；20:09:32→20:14:41 309s；17:40:14→17:45:19 305s；07:52:21→07:57:22 301s。
  - **B/C**：count=1，最大 **1490s**（22:45:13→23:10:03，操作者暂停）。
- **可用性核算**：
  - 24h 进程可用性 **100.00%**（86,400s 无停机；`Application stopped`=0；3 次 `logger 设置完成` 均为部署启动）。含操作者暂停总计约 1938s（A）：按进程存活仍算 100%，按主动暂停未运行约 97.76%。
  - 段 C（7,030s）进程可用性 **100.00%**（无停机/无重启）；操作者 `!stop` 暂停合计约 1757s（149+67+1495+46），`state.ready` 空窗主要由此解释；不含暂停的工作期空窗见上表。
  - `state.ready` 空窗是「非 CommandReady/工作期」可用性风险，不计入进程停机；`#600` 无可归因于非就绪卡死的 >90s 空窗。
- **新问题扫描 / 段 B 新签名**（详见 §3.11）：段 B 相对 run60 未见过的签名：`_perform_swipe` E Traceback、`invite_user_to_seat` E StaleObjectException、`send_message:157` E `cannot find input box entry`（新函数行号/同族历史）、`wait_for_element_clickable input_box_entry ... tvChat not found within 10 seconds` W、`sweep:501 滑动失败，终止:message_content` W；`sweep` 达最大滑动次数并非新签名但 #600 集中复发 4 次。

### 2.5 复检窗口（00:10:28 → 00:31:10，1,242s）

- 快照 2 相对快照 1：HEAD/分支/git status/PIDs/Appium（200，2.13.1）/adb 双设备/status/配置全部未变；main log 2000→2224 行、168376→188552 B（+224 行/+20176 B，mtime 00:07:58→00:31:10）；chat 213→251 行、17536→20646 B（+38 行/+3110 B，mtime 00:09:08→00:30:07）。status 00:31:08 `InChatReady`、anchors 两者、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party `FM15321640`；两分钟后服务仍在跳歌/播放（00:31:07–10）。
- 复检窗口仅做健康核对，不计入官方统计；窗口外后续观察：00:13:44 Outlier `/admin 1` → 00:14:08 success（`Invited Outlier as administrator` + close_profile_card 00:14:08），说明 #600 `/admin` 成功路径继续可用（不计入 §2/§5）。

---

## 3. 分项分析

### 3.1 `driver.reinit` 复发与 #598 结构化 ctx 复验（§5⑤ / ⑫）

- **#600 段（C/B，22:13:18→00:10:28，1h57m10s）：2 次 reinit（不是 0）**，均 `driver.reinit.ok` + `recovery.reinitialized`：
  1. **22:39:55 → 22:40:14**：`driver.reinit.start` ctx `{"trigger_method":"switch_to_app","op":"write","blocked_seconds":0.048,"attempt_index":1}`；`driver.reinit.ok` 同 ctx + `duration_ms:19288`；`recovery.reinitialized {"method":"switch_to_app","op":"write","retry":false,"blocked_s":0.048,"elapsed_s":19.337}`；`recovery.no_retry {"method":"switch_to_app","op":"write"}`。上下文：22:37:26 操作者 `!stop` → paused True；22:39:55 操作者 `!stop` → paused False（resume）；同秒 `command.received/dispatch recommend /recommend off by Chainer`（silent）；`switch_to_app` 写操作失败触发 reinit；22:40:14 `command.result {"prefix":"recommend","success":false,"error":"Failed to switch to Soul app","response":"设置派对推荐失败: Failed to switch to Soul app","silent":true}`；main log 22:40:14 `_on_driver_reinit:504 - Driver reinitialized and propagated to subscribers`；22:40:18 `state.ready`。
  2. **23:10:03 → 23:10:16**：`driver.reinit.start` ctx `{"trigger_method":"get_page_source","op":"read","blocked_seconds":0.02,"attempt_index":1}`；`driver.reinit.ok` + `duration_ms:12546`；`recovery.reinitialized {"method":"get_page_source","op":"read","retry":true,"blocked_s":0.02,"elapsed_s":12.567}`；`recovery.retry {"method":"get_page_source","op":"read"}`。上下文：22:45:08 `!stop` → paused True（到 23:10:03 才 `!stop` paused False）；23:10:03 resume 同秒 `_skip_expired_repeat_timers:175 - Timer keyword_23_1 / theme_sleep / timer_23 skipped backlog ... rescheduled to 2026-12-20 23:00:00`、`Timer manager resumed`；之后 `get_page_source` 读失败触发 reinit；23:10:16 `_on_driver_reinit`；23:10:19 `react_to_page` press_back W。
- **失败/上限检查**：`recovery.failed`=0、`driver.reinit.error`=0、`recovery.retry_failed`=0（全部 A/B/C events NON_INFO=0）；`blocked_s`=0.048 / 0.02 ≤ 90s；`attempt_index`=1、`duration_ms` 19,288 / 12,546（在 `driver.reinit.ok` 中；start/ok 均含 `trigger_method`/`op`/`blocked_seconds`/`attempt_index`）；`driver.request_timeout`=0（本轮无该事件样本）。
- **A 段所见**：events `driver.reinit.start` 4 / `ok` 5，另 3 组 ok（00:12:16、00:40:08、00:44:36）全属 #597 历史（ctx `{}`；00:12 的 start 在窗口起点 00:10:28 前）；#598/#599 0 次。A 段主日志 `Driver reinitialized` 5 条（#597 3 + #600 2）、`Failed to switch to Soul app` 1 条（22:40:14）。
- **判定**：**【已证实】#600 reinit 复发 2 次、ctx 齐全、bounded 生效、无 recovery 失败；【推断】两次均由操作者 `!stop` 长时间暂停后 resume 的首次 driver 调用触发（Appium session/页面状态陈旧）；#599 遗留的 reinit=0 未覆盖停用后恢复场景 → 纳入 P2-D 修复建议。**

### 3.2 Timer 复核（§5⑦）

- **当前 Timer = 运行态（true）**：快照 1/2 status `timers_running: true`；#600 22:13:34 `Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`；#600 `Timer manager stopped`=0。
- **#599 段（21:00）：**21:00:02 `Triggering timer keyword_21` → `_trigger_timer:141 Timer keyword_21 triggered: /keyword run 经典` → 21:00:03 `command.received keyword /keyword run 经典 nick Timer` → `execute_keyword:818 Keyword '经典' executed by Timer` / `command.result success:true`（18 char）。**但随后 21:00:06 同一 Timer 流程发 `/playlist 粤语经典｜偏偏中意广东歌`（prefix=playlist, Timer）**：21:00:07 `Switched to QQ Music app`、`navigate_to_element:54 开始导航到目标元素: search_box`；21:00:36 W `Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within 20 seconds`、I `Search entry not found`、W `_playlist_enter:1171 Failed to query music in playlist`、W `execute:357 Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist`、W `execute:264 Command 'playlist' failed on first attempt (...), retrying (1/1)...`、`command.retry` 21:00:36；21:00:38 第二次 `Switched to QQ Music app` + `开始导航到目标元素: search_box`；21:01:05 再次同一 W 链；21:01:05 `command.result {"prefix":"playlist","success":false,"error":"Failed to query music playlist","silent":true}` / screen `Failed to play playlist, because Failed to query music playlist`；`command:playlist` 释放。→ **21:00 档 keyword 触发成功但 playlist 内部命令双试失败**。
- **#600 段整点：**
  - **00:00:08**：`Triggering timer notice_0` → `/notice sorry, hello, excuse me`（Timer，`set_notice:1105 queued`，`command.result success 00:00:09`；00:04:27 `_flush_row Attempting to set notice to: sorry, hello, excuse me` → 00:04:41 `成功设置notice` → 00:05:07 `Notice published after 24s` → 00:05:08 `Notice set successfully`）；`Triggering timer keyword_0` → `/playlist 官方 纯音乐`（Timer；00:00:50 `command.result success`，`Playback started` 00:00:50；`Topic updated successfully to: 舒缓治愈心灵的音乐` 00:01:01/02）。全部 success。
  - **22:00 未触发**：#599 于 21:31:05 操作者 `𝐎𝐫𝐞𝐨.！🍪` `/timer stop` 触发 `command:timer` → `stop:95 Timer manager stopped`，screen `功能已停止`；此后 #599 运行至 22:12:29 无 22:00 `Triggering timer`；#600 22:13:34 才 `Timer manager started` → 22:00 档缺失原因是操作者停 Timer + 部署重启时序。
  - **23:00 未触发**：操作者 22:45:08 `!stop` → paused True，持续到 23:10:03 `!stop` → paused False；暂停覆盖 23:00；23:10:03 resume 时 `_skip_expired_repeat_timers:175`：`keyword_23_1 skipped backlog during pause, rescheduled to 2026-12-20 23:00:00`、`theme_sleep` 同上、`timer_23` 同上；因此 23:00 档被跳过并重排，非漏触发故障。
- **#600 内暂停**：22:37:26–22:39:55、22:40:28–22:41:35、22:45:08–23:10:03、23:33:44–23:34:30 共 4 次；`timers_running` 状态始终 true（status 00:12:13 / 00:31:08）；23:33 暂停/恢复未见 `Timer manager stopped`。
- **操作者停止不跨进程持久化**仍成立：21:31 stop 在 #600 新进程未继承；#600 22:13:34 自动 `Timer manager started`。
- **结论**：Timer 运行态稳定；**00:00 触发成功；21:00 触发成功但 playlist 双试失败；22:00/23:00 未触发原因已定位（操作者停 Timer/暂停 + 部署边界），非代码漏触发**。

### 3.3 #592/#593 复核（锁平衡）

- **C（#600 全段）**：`ui_lock acquire=102 / release=102`（end_count=0）；`chat_backfill` acquire=29 / release=29；`released: chat_backfill`=29；`_scan_missed_history`=28；`LOCK_W_E`=15；`TB_IN_LOCK`=1（22:40:33 Traceback 落在 `chat_backfill` 锁内；22:40:35 正常释放）。
- **B**：`ui_lock` 98/98；cbf 28/28；scan 27；LOCK_W_E 15；TB_IN_LOCK 1。B 比 C 少的 4 次 ui_lock/1 次 cbf/1 次 scan 均在 22:13:18–22:16:51 窗口外/起点前，锁平衡一致。
- **A**：ui_lock 444/444；cbf 139/139；scan 138；LOCK_W_E 60；TB_IN_LOCK 2（#597 00:13:01 历史 + #600 22:40:33）；分构建 #597/#598/#599/#600 均平衡。
- **结论**：**锁平衡、无泄漏、无回退证据**；LOCK_W_E 为 W/E 事件驱动/工作期记录；22:40 失败路径也正常释放 `chat_backfill`；脚本化真机 AC-E2E 仍未做。

### 3.4 #589 复核（房主礼物/热力去重）+ run59-P2-1 复验（§5③）

- **#600 段礼物信号**：主日志 `Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0、`notify_gift_receive`=0、`cumulative_heat`=0；`thank-you` 正则命中 1 条 23:21:03（为 `/timer list` 多行响应的续行文本误命中，非礼物感谢）→ **礼物感谢消息实际 0**。
- **chat.log（#600）礼物相关行 5 条**：
  - `22:40:20` `souler[𝐎𝐫𝐞𝐨.！🍪]送给𝐎𝐫𝐞𝐨.！🍪`（同秒两条记录，文本第二行 `【小黄鸭】`）；
  - `23:54:17` `souler[𝐎𝐫𝐞𝐨.！🍪]送给𝐎𝐫𝐞𝐨.！🍪`；
  - `23:59:50` `souler[Outlier]送给𝓐𝓾𝓻𝓸𝓻𝓪✨`；
  - `23:59:50` `souler[𝓐𝓾𝓻𝓸𝓻𝓪✨]送给𝐎𝐫𝐞𝐨.！🍪等2人`；接收者均非房主 Joyer，未进入 GIFT_RECEIVE/`_is_reorder_gift_echo` 路径。
- **A 段历史**：`Gift received from user`=3（#597 00:41:52、#598 10:27:17/10:27:35）、`Heat contribution received`=2（#598 10:27:23/10:35:34）、`handle_gift_receive`=10、`cumulative_heat`=5；均为 #597/#598 历史（含 run59 已记录 10:27 重复派发样本）；B/C 0。
- **P2-1 修复路径静态**：`message_manager.py` `REORDER_ECHO_TTL_SECONDS=10.0` / `_is_reorder_gift_echo` 视 `result.kind == GIFT_RECEIVE`；**#600 无 to-room_owner 礼物样本 → 无法验证重复派发抑制、AC-SAME（同屏两条同款）与跨批同款逐条处理**。
- **结论：本轮未验证（等下一个 to room_owner 的礼物事件）**；无回退证据（B/C 无房主礼物）。

### 3.5 #587 复核（`:next` 正序）

- **B/C**：无 `:next`/`:skip` 样本（`正在添加` 0、`Clicked next button` 0、`Next Queue` 0）。
- **A**：`正在添加`=4（09:42:15/32、15:38:29/56，全 I）、`Clicked next button`=2（09:42:28、15:38:46）、`Next Queue`=4（09:42:28/43? 与 15:38:46/15:39:24）；`:next` 词 =6（I 2 / D 4）——包含 run59/60 已记录 09:42 与 15:38 历史正向样本；`Next Queue emptied` 15:39:24。
- **结论：无回退证据；B/C 0 新样本，A 为历史正向样本**。

### 3.6 P4 / `play_mode_key` / D 级项与其他回归

- **P4 / AC-PROD**：`Playback rejected by song protection` A/B/C=0；`Playback started` A20/B1/C1（B/C 即 00:00:50 Timer playlist）；`Playback failed` A3/B0/C0（19:00:49、21:00:36、21:01:05 均为 playlist 历史；其中 21:00 为双试失败）；`retrying (` A2/B0/C0（19:00:49、21:00:36）。#600 无 Playback 失败。
- **`play_mode_key`**：`play_mode_key drift` A2（#598 15:00:19 `recorded=random, detected=list`；#599 17:00:26 `recorded=list, detected=random`，均同秒 self-heal I）、B/C=0；`play_mode_key updated` A5/B1/C1（B/C 为 00:00 playlist 路径 self-heal/记录，无 drift）。保持观察；#600 无 drift 复发。
- **D 级项**：`Online users count mismatch` A=23（D）、B=8、C=8；外加 `Online users count still mismatched after retry` A=5、B=1（22:44:19）、C=1，全 D；B/C 时间：22:20:08、22:44:05、23:12:57、23:17:19、23:18:57、23:25:34、23:30:19、00:05:15 + still 22:44:19。`room_name_in_dialog` A=27、B=1（00:06:23）、C=2（22:15:19、00:06:23），全 D。均保持 D 级，无升级/回退证据。
- **guest 回执**：`Silent command suppressed screen message` A=148（全 I）、B=22（全 I）、C=24（全 I）；不计入 W/E。
- **其他关键计数**：`close_profile_card` A8/B1/C1 全 I（B/C 22:36:06）；`expand_and_find_desks` A/B/C 各 1 条记录为 **I 级正常恢复日志**（#600 23:28:21 `座位面板被其它流程收起，重新展开后重扫桌位`；无 E）；`Failed to open party settings panel` 0；`party_setting_title` A8/B0/C2（22:15:10/17），`party_setting_button` A4/B0/C1（22:15:09）；`send_message:157` C1/B1，`:174` A1（#598 10:15:49），`:161` A1（#597 00:14:26）；`cannot find input box` A3/B1/C1；`invite_user_to_seat` A45/B12/C12；`StaleObjectException` A/B/C=2/2/2（同一 22:45:12 事故的 E+汇总 I）；`StaleElementReferenceException` A14/B2/C2（B/C 即 22:45 事故记录续行，非独立）；`_perform_swipe`/`Error performing swipe` 1/1/1（22:40:33）；`Failed to find greet button` A3/B2/C2；`No occupant for seat` A9/B3/C3；`react_to_page` A11/B6/C6；`_toggle` W A5/B3/C3；`Update topic` 仅 A 历史 10:18:34/41；`Attempting to update topic` A19/B1/C1（B/C 00:00:55），`Topic updated successfully` A36/B2/C2（00:01:01/02）。
- **命令结果统计**：A `command.result`=86，成功 75 / 失败 11（8 次 `/seat` 业务拒绝无相邻空座 + 17:22:40 `/admin 1` E（#599）+ 21:01:05 Timer playlist 失败（#599）+ 22:40:14 `/recommend off` 失败（#600））；B 13（成功 12 / 失败 1：22:40 recommend）；C 14（成功 12 / 失败 2：22:15:57 seat 业务拒绝 + 22:40 recommend）。`message.dispatch.screen` A88、B14、C14（本轮 B/C 无 sent:false 记录；A 的 B/C 前历史 sent:false 不在本轮展开）。`queue.drain.start/end` A67/67、B11/11、C12/12；`queue.enqueue` A5/B4/C4。

### 3.7 Traceback 明细（A=3、B/C=1；#600 1 条新发）

| # | 时间 | 构建 | 位置 | 摘要 | 本轮判定 |
|---:|---|---|---|---|---|
| 1 | 12-19 00:13:01 | #597 | `expand_rescan_and_collapse:787` → `seat_panel_reader._desk_bounds`（`userRoot` stale） | `StaleElementReferenceException`（午夜 reinit 后 UI 重绘） | run57/58 历史；A 段滚入；`TB_IN_LOCK` 计 1（见 §3.3）；C/B 0 复发 |
| 2 | 12-19 12:02:34 | #598 | `gesture_handler.py:127 click_element_at`（`location = element.location`） | `StaleElementReferenceException: By.id ... webview_soul ...` | run59 P2-2 修复动机/历史；#599 修复后本轮无 notice/click_at_until 样本；C/B 0 复发 |
| 3 | **12-19 22:40:33** | **#600** | `gesture_handler.py:291 _perform_swipe`（`self.driver.swipe`）→ `selenium...InvalidElementStateException: Unable to perform W3C actions` | `appium`/uiautomator2 `InvalidElementStateException`（W3C actions invalid；Appium Stacktrace 内） | **当前构建新发 Traceback（P2-A）**；伴随 `sweep:501 滑动失败` W；操作者 22:40:28 `!stop` 暂停；`chat_backfill` 22:40:35 正常释放；无 E recovery |

- `Traceback` 计数：A=3、B=1、C=1；`TB_IN_LOCK` A=2、B=1、C=1。
- 附注：Appium 端 `Stacktrace:` / `StaleElementReferenceException` / `StaleObjectException` 出现于 W/I 记录（如 #599 19:00 playlist stale W×3、#599 21:19 `get_element_text` W×7、#600 22:45:12 invite StaleObjectException）不计 Python `Traceback` 记录，均已单独统计（§3.11/§5）。

### 3.8 增量/构建段时间线（22:13:18 → 00:10:28）

- **启动（22:13:18–22:15）**：#600 进程 22:13:18 启动；22:13:34 `logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started`；22:13:35 `Room ID updated: None -> FM15321640` / `Room verified at startup`；22:15:09–17 `party_setting_button`/`party_setting_title` 读取/收起（启动房间校验）；22:15:31 `/seat 3` by 不约儿童~𝓨o🐏🐏 → 22:15:57 success:false 业务拒绝（`User Macaron has no empty adjacent seat`，INFO silent）；22:15:30 first `state.ready`（anchors 两者）。
- **22:30–22:33 pack 命令**：22:30:25/22:31:28 `:pack list` by Oreo → 22:30:51/22:31:56 success（silent=False）；22:33:56 石碘 enters → `seat_auto_invite:石碘`（22:33:56–22:35:02，展开席板/滚动 22:34:20/43、邀请 22:34:54、关闭弹窗 22:34:59、collapse 22:35:00）；此工作期对应 22:33:58→22:35:30 92s ready gap 与 22:34:01→22:34:46 45s 无 `message_content` run（ui_lock busy；`react_to_page` 22:34:00/34:46 被抑制）。
- **22:35:30–22:36:15 用户 Chainer 进入 + `/admin 1` 成功**：22:35:30 Chainer enters（online 6 users；在线刷新）；22:35:30 `seat_check:9` 预约续期/展开席板；`/admin 1` silent 入队；22:35:52 W `_handle_occupied_seat No occupant for seat 9`；22:35:53 收起/释放 `seat_check:9` → `command:admin`；22:35:54 `admin:Chainer 已打开在线用户抽屉`；22:35:55 `online_users`；22:36:03 `sender_nickname` + `manage_admin:869 Clicked user element for Chainer`；22:36:03 `manager_invite` → 22:36:04 `confirm_invite`；22:36:05 `Clicked Invited confirmation button`；22:36:06 `dismiss_admin_confirm` / `close_profile_card` / release；`command.result admin success:true`（`Invited Chainer as administrator @Chainer`）；22:36:09 单次 `react_to_page` press_back W；22:36:06–07 `/recommend off` success（recommend at False skip）。
- **22:37:26–22:39:55 操作者暂停**：22:37:26 `!stop` paused True；22:37:42 W `No occupant seat 9` + W `_toggle 收起`；22:39:55 `!stop` paused False + 同秒 `/recommend off`（Chainer）→ `driver.reinit.start switch_to_app/write`；22:40:14 reinit ok + `Failed to switch to Soul app` + command.result fail；22:40:18 ready。
- **22:40:18–22:41:53 暂停/恢复与 Traceback**：22:40:22 `chat_backfill` acquire（`last_chat=[Outlier]的知己[Chainer]进来了.`）；22:40:28 `!stop` paused True；22:40:33 W3C 滑动失败 → E Traceback `_perform_swipe` + W `sweep:501 滑动失败`；22:40:35 `chat_backfill` 释放 + `pause:60 Timer manager paused`（因暂停）；22:41:33 console `手头`；22:41:35 `!stop` paused False；22:41:39/46 两次 `react_to_page` press_back W；22:41:49–55 risk elements + `seat_expansion`。
- **22:44:19–22:45:13 用户进入 + auto-invite 失败**：22:44:19 Tate、锦鲤想點 enter；22:44:20 W `Failed to find greet button`；22:45:08 `!stop` paused True；22:45:12 E `invite_user_to_seat:1492 邀请 锦鲤想點 入座 3 号座位失败 StaleObjectException`；22:45:13 `_auto_invite_to_isolated_desk:1165` 失败汇总 I + W `_toggle 收起`×2 + `chat_backfill` acquire/release + `pause:60 Timer manager paused`。
- **22:45:13–23:10:03 操作者长暂停**：main log gap 1490s（22:45:13→23:10:03）；`Application stopped`=0；state.ready gap 延续至 23:13:14；无 W/E。
- **23:10:03–23:13:14 恢复**：23:10:03 `!stop` paused False + `_skip_expired_repeat_timers`（keyword_23_1/theme_sleep/timer_23 重排）+ `Timer manager resumed`；`driver.reinit.start get_page_source/read` → 23:10:16 reinit ok；23:10:19 W `react_to_page` press_back；23:10:21–28 `seat_inspect` 检查 2/3/4 号座；23:10:28 焦点变化 → 23:10:28 `seat_expansion` + 23:10:29 expand + 23:10:45 scroll；23:12:17 `seat_expansion` release；期间 23:12:18 chat_backfill（anchor 金樽月澜泽…）→ 23:12:36 W sweep max swipes → 23:12:38–40 input box/close/释放；随后 23:12:40 refresh online_users；`state.ready` 23:13:14。
- **23:13:14–23:21:03 集中 sweep + 操作者命令**：23:13:14 用户进出（Tate/石碘 left；Anna 等 5 人 entered）→ 23:13:14→23:17:35 261s ready gap（工作期）；23:16:41 chat_backfill → 23:16:57 W sweep max；23:17:14 console `/info`（Joyer）；23:17:35 ready；23:17:36 `/info` success；23:17:38 chat_backfill → 23:17:54 W sweep max；23:17:57 release/refresh；23:20:41 chat_backfill → 23:20:59 W sweep max；23:21:02 release；23:21:03 `/timer list` 命令（success，响应 2565 字，其中续行误命中 thank-you 正则）。
- **23:22–23:26 操作者 playlist 与 input_box E**：23:22:44 `/playlist` by Joyer → 23:23:09 success（169 字歌单响应）；23:23:59 Chainer returns；23:24:17 W `No occupant seat 9`（Chainer 预约座位 9 检查）；23:24:30 `handle:72 User returned: Chainer`；23:24:52 `_handle_occupied_seat` 打开 9 号卡（Outlier 等级 9 不低于 Chainer 9 → skip）；23:25:03 W `wait_for_element_clickable input_box_entry ... not found within 10 seconds` + E `send_message:157 cannot find input box entry, might be in loading` + press_back + collapse seat panel + release `seat_check:9` + W `Failed to find greet button` + `follower_message` returned True；23:25:06/07 `/recommend off` success；23:25:38 `/playlist` by Joyer → 23:25:51/26:06 success（119 字）。
- **23:27–23:34 用户/暂停**：23:27:27 Souffle enters → 23:29:57 ready（150s gap）；23:30:29 锦鲤想點/等等练不大. left；23:33:44 `!stop` paused True → 23:34:30 paused False（`!stop`），23:34:42 ready；23:28:21 I `expand_and_find_desks:414 座位面板被其它流程收起，重新展开后重扫桌位`（正常恢复）；23:28:17 D `find_child_elements ... seat_invite_row`（#596 regex 假阳性）。
- **23:40–00:10 夜间运行/Timer**：23:40:50–23:42:05 哑巴新娘 enters/left、操作者 console 文本；23:51:05–23:58:49 多用户 enters/left；23:58:49 Aurora enters；00:00:08 notice_0 + keyword_0 触发（见 §3.2）；00:00:50 playlist success/Playback started；00:01:01/02 topic 成功；00:02:49–00:05:21 152s gap（香菜 auto_invite 00:03:39–00:04:27 + notice 编辑 00:04:27–00:05:08 + refresh）；00:05:21 4 用户 left；00:07:58 Aurora left；00:07:59 后无 W/E。

### 3.9 #596「自动接受上座与上麦邀请弹窗」生产观察（§5⑨）

- #600 主日志及 chat.log 中 9 个 marker + 扩展词全部 **0**：`已接受房主的上座邀请`、`已接受群主的上麦邀请`、`上座邀请弹窗`、`上麦邀请弹窗`、`seat_invite`、`mic_invite`、`invite_accept`、`auto_accept`、`InviteAccept`。A 段 marker 计数也 0（B/C=0，若含 `seat_invite` 子串则仅 1 条 `find_child_elements:359 - Failed to find child elements seat_invite_row` @23:28:17 D 为假阳性；真实功能 marker 全 0）。
- 结论：**仍无真实触发样本，新功能【未验证】**。

### 3.10 run54 三项修复的真机验证对照（§5⑧）

| run54 缺陷 | 旧失败特征 | 本轮实测（#600/段 B/C） | 判定 |
|---|---|---|---|
| #1 同批 `/admin`（已房管）+ `/seat` | `close_profile_card:669` W×2、`expand_and_find_desks:415` E×2、`close_button` W×2、`online_users_close` W×2 | #600 `close_profile_card`=1 I（22:36:06）；`expand_and_find_desks:414` I=1（23:28:21 正常恢复，非 E）；`Failed to open party settings panel`=0；`AlreadyRoomAdmin`/`你已经是管理员`=0 样本；22:35:53 `/admin 1`（Chainer）成功路径；**旧失败 0 新增** | 旧失败未复现；#1 `AlreadyRoomAdmin` 精确分支仍无样本（未验证） |
| #2 座检后 `/recommend` 打不开设置面板 | `wait_for_any_element ['party_setting_title','party_setting_button']` E×2 + `Failed to open party settings panel` W | #600 `party_setting_title` 2D（22:15:10/17 启动读取）、`party_setting_button` 1D（22:15:09）；`Failed to open party settings panel`=0；`/recommend off` 22:36:06/22:39:55/23:24:29/23:25:06（22:40:14 失败是 switch_to_app，非设置面板）；24h E=0 | 持续生效；旧失败无新增 |
| #3 `/radio radar` / 15:00 `keyword_15` 雷达 | radar_song/singer 10s 超时 W×2 + `Playback failed ... Failed to locate radar` W×2 | #599 16:00 `radio_16` `/radio guess` success、17:00 `radio_17` `/radio daily` success（`play_mode_key` drift W 17:00:26 自愈）；24h `Failed to locate radar`/`Playback failed ... radar`=0；#600 无 radar 命令 | 正向/无 radar 失败 |
| 新问题检查 | — | #600 3 E + 1 TB + 2 reinit + `sweep` n=4；#599 21:00 playlist 双试失败；无 `Application stopped` | 见 §7.2 |

### 3.11 新问题扫描（段 B 中 run60 未见过的 W/E/TB 签名 + #600 新 WARNING 签名）

段 B 共 18 W + 3 E + 1 TB（9 个 W 签名 + 3 个 E 签名）。相对 run60 增量报告（W11/E1：`No occupant`、`close_button_1`、`handle greet`、`play_mode_key`、`react_to_page`、`sender_nickname`/`资料卡没有出现`/`manage_admin`、`run/execute playlist stale` 等），本轮**新签名 5 个（1 E/TB + 2 E + 2 W）**：

| # | 级别 | 签名（归一化） | n | 时间点 | 定性/关联 |
|---:|---|---|---:|---|---|
| 1 | **E / TB** | `_perform_swipe:N - Error performing swipe: Traceback (most recent call last):` | 1 | 22:40:33 | `gesture_handler.py:291` → `InvalidElementStateException: Unable to perform W3C actions`；操作者 `!stop` 暂停中；伴随 `sweep` 滑动失败 W；P2-A。 |
| 2 | **E** | `invite_user_to_seat:N - 邀请 锦鲤想點 入座 N 号座位失败: Message: androidx.test.uiautomator.StaleObjectException; ...` | 1 | 22:45:12 | 操作者 `!stop` 暂停后 auto-invite 失败；`_auto_invite_to_isolated_desk` 汇总 I 22:45:13；`_toggle 收起` W×2；P2-B。 |
| 3 | **E** | `send_message:N - cannot find input box entry, might be in loading` | 1 | 23:25:03 | 新函数行号（历史 #597 `:161` 同族）；伴随 W `input_box_entry tvChat not found within 10 seconds`；`follower_message`/seat_check:9 上下文；P2-C。 |
| 4 | W | `wait_for_element_clickable:N - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within N seconds` | 1（另 A #597 00:14:26 同签名 n=2） | 23:25:03 | 同上。 |
| 5 | W | `sweep:N - scroll_container_until_element: 滑动失败，终止:message_content` | 1 | 22:40:33 | 与 #1 同事件；`_perform_swipe` 返回 False → 终止扫描。 |

- 其余段 B 签名均 run60 已见：`react_to_page`（n=4）、`sweep 达到最大滑动次数`（n=4，非新但集中复发）、`_handle_occupied_seat No occupant seat N`（n=3）、`_toggle 收起`（n=3）、`handle Failed to find greet button`（n=2）；C 无额外新签名。
- **#600 引入的新 WARNING 签名（按 §4.2 单独统计）**：
  - `Soul room page missing message_content anchor for ...; attempting recovery`：B/C **0**（A 0）
  - `Recovered Soul ready page from non-ready state after closing chat window` / `... after recheck`：B/C **0**
  - `Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page`：B/C **0**
  - `点击 ... 后资料卡未出现，重新定位并重试一次`（P2-B retry W）：B/C **0**（A 0；历史 `资料卡没有出现` 1 在 #599 17:22:40）
  - `[online_drawer] 未能通过 ivClose 关闭在线用户抽屉，保持原状等待下一轮恢复`：B/C **0**
  - 结论：**#600 新 P2-A/P2-B 日志文案本轮全部 0 触发**；P2-A 无合格样本、P2-B 成功路径无重试（成功路径验证见 §3.12/§3.13）。
- **A 段在 run60 之后新滚入/新发签名（21:xx–00:xx）**：21:00 `wait_for_element search_entry` W×2、`_playlist_enter Failed to query music in playlist` W×2、`execute Playback failed query=粤语经典...` W×2、`command.result playlist success:false`；21:19 `get_element_text:290` W×7；21:31 `Timer manager stopped`（operator）；#600 新签名见上。均为 24h 窗口内新增记录，当前构建触发项见 §7。

### 3.12 #600 P2-A 复验（非就绪房间自愈，run60 §7.2 P2-A）

- **结论：本轮没有合格的触发样本，#600 新恢复路径未触发（未验证）；#600 段未出现持续 `anchors=['input_box_entry']` 的非就绪卡死；最大 state.ready gap 由操作者暂停解释。**
- #600 段 `state.snapshot` anchors（C 1454 / B 1433）：both 1440 / 1419；only `['input_box_entry']` 4；`[]` 10；`state.snapshot.error` 0。
- 唯一 ≥20s 缺 `message_content` run：**22:34:01→22:34:46（45s，6 条 snapshot：`[]`×2（22:34:01、22:34:46）、`['input_box_entry']`×4（22:34:04、22:34:21、22:34:23、22:34:44）；fg Soul）**；期间 main log：22:33:56–22:35:02 `seat_auto_invite:石碘` 持 `ui_lock`，22:33:57 展开席板，22:34:00/22:34:46 `react_to_page:578 - No events triggered, but UI is busy (ui_lock locked). Skip auto press_back.`；22:35:04–23 显示 message_list/chat_backfill/refresh；22:35:30 `state.ready` 恢复（gap 92s 22:33:58→22:35:30）。**属工作期占用（ui_lock locked），不是 P2-A 漏触发**；且两次 `[]` 锚点（缺 input_box_entry）使 `_is_non_ready_room` 判定为 false/重置计时。
- 其他缺 `message_content` run：22:41:39→22:41:46 7s（`[]`×2）；其余 6 个 run <5s/少于 3 条（切换瞬态）；由锚点脚本 `no_msg runs total=8 >=20s=1`。
- 触发 marker 全 0（§3.11）；无 `state.ready` 归因于非就绪卡死的 >90s 段（见 §2.4 列表，全部为暂停/工作期）。
- 历史对照：A 段 #599 16:46:34→16:51:28 294s（16:46:32→16:51:36 304s ready gap）为 run60 P2-A 样本，仍在 24h A 窗口内；#600 部署后未复现。当前 #600 正常态 `state.ready` last 00:10:27，快照 2 00:31:08 仍 InChatReady。
- 结论：**【已证实】无持续非就绪卡死、无 P2-A marker；【未验证】#600 非就绪恢复（ensure_chat_window_closed → recheck → switch_to_app → press_back）真实分支未触发。** 下一轮仍需在礼物/公告/标题/主题/整点 Timer 后继续观察，若出现 `Soul room page missing message_content anchor ...; attempting recovery` 再核对恢复耗时与 `state.ready` 间隔。

### 3.13 #600 P2-B 复验（`/admin` 资料卡重试与失败清理，run60 §7.2 P2-B）

- **结论：成功路径已验证（/admin 成功、无 E、无重试）；重试/关闭失败分支无样本（未验证）。**
- 触发：`22:35:31 command.received {"prefix":"admin","raw":"/admin 1","nickname":"Chainer"}`（silent；由 Chainer 进房触发命令队列）；`22:35:53 command.dispatch {"prefix":"admin","parameters":["1"],"nickname":"Chainer","silent":true}`；22:35:53 `command:admin` 锁 acquired（等 `seat_check:9` 释放后）。
- 执行：22:35:54 `[online_drawer] admin:Chainer 已打开在线用户抽屉`；22:35:55 `Found element: online_users`；22:36:03 `Found element: sender_nickname` / `manage_admin:869 Clicked user element for Chainer`（total drawer→sender_nickname 约 8s，但等待步内 5s 成功，未打印超时/重试）；22:36:03 `Found clickable element: manager_invite`；22:36:04 `_toggle_on_card:908 Clicked manager invite button`、`Found confirm_invite`；22:36:05 `Clicked Invited confirmation button`；22:36:06 `dismiss_admin_confirm:714 房管确认框已收起` + `close_profile_card:676 资料卡已收起`；22:36:06 `command.result {"prefix":"admin","success":true,...,"response":"Invited Chainer as administrator @Chainer"}`。
- 残留/信号：`重新定位并重试一次`=0、`资料卡没有出现`=0、`未能通过 ivClose`=0、`Failed to click user element`=0、`manage_admin` E=0；`manage_admin` 记录 A=8（含历史 #597/#598）、B/C=1（本次 22:36:03 `Clicked user element for Chainer`）；`sender_nickname` B/C=1；`Clicked user element` B/C=1。**22:36:09 出现 1 次 `react_to_page:658 No events triggered, pressed back to exit unknown page` W**（不是连续 2 次；随后 22:36:12 `seat_inspect`）；`close_profile_card` 后无 `online_users` 关闭 W；`未能通过 ivClose` 0。
- 窗口外观察：00:13:44 Outlier `/admin 1` → 00:14:08 success（`Invited Outlier as administrator`，`close_profile_card` 00:14:08），亦为成功路径（不计入 §2）。
- 结论：**【已证实】成功路径工作（22:35:31→22:36:06，无 E/无重复重试），与 run60 P2-B 修复方向一致；【未验证】首次资料卡 5s 超时→重定位重试、`close()` 返回 False→`未能通过 ivClose` 警告、失败清理 `_close_admin_overlays()` 分支本轮 I=0 触发。**

### 3.14 chat 日志复核

- 口径同 run60：记录文本合并续行后按时间相邻出现记 1 对；严格跨路径回声 = 存在 `released: chat_backfill` 时刻 R 使 `t1 < R < t2`、`t2−R ≤ 90s` 且 `dt > 0`，再做业务核对；`released: chat_backfill` 取自 `UShareIPlay*.log`。
- 指标表：

| 指标 | 段 A（24h） | 段 B（增量） | 段 C（#600） |
|---|---:|---:|---:|
| 记录数 | 796（I762 / C34） | 128（I120 / C8） | 132（I124 / C8） |
| 去重文本 | 711 | 120 | 124 |
| 重复对 | 85 | 8 | 8 |
| 重复率 | 10.7% | 6.2% | 6.1% |
| dt=0 重复对 | **1** | 0 | 0 |
| 0<dt≤60 | 5 | 0 | 0 |
| 60<dt≤300 | 7 | 2 | 2 |
| 300<dt≤600 | 4 | 1 | 1 |
| dt>600s 远距对 | 68 | 5 | 5 |
| 机械回声命中 / 核对后真实机器人回声 | 33 / **0** | 3 / **0** | 3 / **0** |
| `released: chat_backfill` | 139 | 28 | 29 |

- **段 B/C 全部 8 对重复（C 与 B 同；均非机器人回声）**：
  1. `22:31:19 → 23:29:59`（dt=3520s）`哇塞，恭喜“souler”...抽中...幸运大奖-霜焰同心...`：同一系统幸运大奖模板再次入站/落盘，非机器人消息。
  2. `22:35:23 → 22:43:48`（dt=505s）`进来好久了，邀请我上麦吧`：系统提示重复。
  3. `22:37:18 → 23:23:59`（dt=2801s）`[Outlier]的知己[Chainer]进来了.`：入场提示两次（Chainer 22:37:18 返回、23:23:59 再次返回）。
  4. `22:40:20 → 23:54:17`（dt=4437s）`souler[𝐎𝐫𝐞𝐨.！🍪]送给𝐎𝐫𝐞𝐨.！🍪\n【小黄鸭】`：两次不同时间礼物公告（非房主，chat.log [I]），非回声。
  5. `22:43:48 → 23:25:18`（dt=2490s）`进来好久了，邀请我上麦吧`：同上系统提示（机械命中 R=23:24:28，t2−R=50s；业务为系统提示重复）。
  6. `23:25:18 → 23:59:51`（dt=2073s）`进来好久了，邀请我上麦吧`：系统提示重复（机械命中 R=23:59:50，t2−R=1s）。
  7. `23:39:04 → 23:40:52`（dt=108s）`souler[Chainer]说：知道了[加一]`：用户 Chainer 两次真实发言（非机器人回声）。
  8. `00:01:28 → 00:03:39`（dt=131s）`香菜坐着飞碟来啦`：入场横幅重复（机械命中 R=00:02:49，t2−R=50s；非机器人回声）。
- 机械命中 3 对（`进来好久了`、`进来好久了`、`香菜坐着飞碟来啦`）经业务核对均为系统提示/入场横幅重复，**真实机器人回声 0**；B/C 无结构性重复、无礼物重复派发样本。
- 段 A：机械回声 33 组经业务核对真实机器人回声 0（包括历史 #599 10:27:17→10:27:35 礼物重复派发样本在 24h 内由 run59 修复前样本滚入/保留，及 #597/#598 系统提示、入场横幅、真实感谢/问候）；dt=0 对 1 组为 `12-19 21:23:05 呼呼坐着火箭来啦` ×2 同秒（同文本入场提示，非机器人回声）；dt≤600 对约 17 组（包括 `10:27:17→10:27:35` 历史礼物重复 18s、`15:44:28→15:50:35` 用户 `摸之摸之` 跨 deployment 边界、`16:22:04→16:23:43` 用户 @Outlier 发言、`18:18:11→18:27:20` 入场横幅等），详见 `/tmp/run61_chat.out`；**#600 段无 as 机器人回声**。
- `released: chat_backfill`：A 139、B 28、C 29；对应 cbf release 数相同；`_scan_missed_history` A 138、B 27、C 28。
- 结论：**无结构性重复、无机器人自身回声（真实回声 0）**；#600 只有非房主礼物 [I] 公告；P2-1 未验证。

---

## 4. issue 巡检结果（只读）

```text
$ date '+%Y-%m-%d %H:%M:%S %Z'   # 本轮查询时点（本地）
2026-12-20 00:10:08 CST
$ gh auth status
github.com
  ✓ Logged in to github.com account forchain (/Users/tonyoutlier/.config/gh/hosts.yml)
  - Active account: true
  - Git operations protocol: https
  - Token scopes: 'gist', 'read:org', 'repo', 'workflow'
  ✓ Logged in to github.com account OutlierChainer (keyring)  - Active account: false
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50
（空）
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent
（空）
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,labels,assignees,createdAt
[]
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --state open --label ready-for-agent --json number,title,labels,assignees,createdAt
[]
```

- 活跃账号：`forchain`（无需切换）；查询时间：**2026-12-20 00:10:08 CST**；两条基础查询与两条 JSON 查询输出一致 `[]`。
- 结论：**无 open issue，`ready-for-agent` 为空，本轮无需纳入开发计划的 issue**；本轮判定与 issue 无关（无 issue 触发项）。编排者 00:0x 预查结果与本轮一致。

---

## 5. run60 §4.1「逐条结论项」十八项核对

### ① 🆕 #600 P2-A 非就绪空窗自愈复验（优先）

- **结论：没有出现合格样本（`anchors` 仅 `input_box_entry` 且持续 >20s 且 ui_lock 空闲/未暂停/未让出操作员）；#600 新恢复路径未触发（未验证）；未出现持续非就绪卡死。**
- 证据：#600 段 `Soul room page missing message_content anchor ...; attempting recovery`=0、`Recovered Soul ready page from non-ready ...`=0、`Non-ready Soul page still missing ...`=0；anchors 分布 C（1454 snapshots）=both 1440 / `['input_box_entry']` 4 / `[]` 10；唯一 ≥20s 缺 message_content run 为 **22:34:01→22:34:46（45s）**，4 条 `['input_box_entry']` + 2 条 `[]`，落在 `seat_auto_invite:石碘`（22:33:56–22:35:02，ui_lock 持有）+ 席板/chat_backfill/refresh 工作期，main log 22:34:00/22:34:46 `No events triggered, but UI is busy (ui_lock locked). Skip auto press_back.`；`state.ready` gap 92s（22:33:58→22:35:30）。另一个 7s 空锚点 run（22:41:39→22:41:46，`[]`×2）为切换瞬态。
- `state.ready` 相邻间隔：#600 最大 **1734s（22:44:20→23:13:14）**，由操作者 `!stop` 暂停 22:45:08–23:10:03（1490s main log gap）+ 恢复后工作期解释；>90s 全列表 7 段（1734s、288s、261s、152s、150s、147s、92s，见 §2.4）；B 同 7 段，C 另多 22:15:30→22:16:08 38s（>30s）。无一段为「真读停滞」（snapshots 持续、`state.snapshot.error`=0、driver 事件仅两次已知 reinit）。
- 证据分级：【已证实（无合格样本、无 P2-A marker、45s run 为 ui_lock 工作期、7 段 >90s 均为暂停/工作期）】+【未验证（#600 自愈分支真实触发）】。

### ② 🆕 #600 P2-B `/admin` 资料卡重试复验

- **结论：有 `/admin` 触发（Chainer `/admin 1` 22:35:31）；成功路径已验证：无重试日志、无 E、最终 `command.result success:true`；仅 1 次 `react_to_page` press_back 残留（不是连续 2 次）；`未能通过 ivClose` WARNING 计数 0。**
- 证据：22:35:31 收到；22:35:54 抽屉打开；22:36:03 `sender_nickname` + `Clicked user element for Chainer`（`manage_admin:869`）；22:36:06 `Invited Chainer as administrator @Chainer` success + `dismiss_admin_confirm` + `close_profile_card`；`重新定位并重试一次`=0（未触发首次超时）、`资料卡没有出现`=0、`Failed to click user element`=0、`manage_admin` E=0、`未能通过 ivClose`=0；22:36:09 `react_to_page` press_back W 1 次。对照 run60 17:22:40 旧失败为 2 次 press_back + E，本轮无该模式（历史 17:22:40 E 仍在 A 段）。重试/关闭失败/失败清理分支（`PROFILE_CARD_OPEN_ATTEMPTS=2`、`close()` 返回 False → W、`_close_admin_overlays`）本轮 **0 触发 → 未验证**。
- 证据分级：【已证实（成功路径、无 E/无重试；1 次 press_back）】+【未验证（重试/关闭失败分支）】。

### ③ #599 P2-1 礼物重复派发修复复验

- **结论：本轮未验证（等下一个 to room_owner 的礼物事件）。**
- 证据：#600 段 `Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0、`notify_gift_receive`=0、`cumulative_heat`=0；chat.log #600 5 条礼物公告（22:40:20 Oreo→Oreo ×2、23:54:17 Oreo→Oreo、23:59:50 Outlier→Aurora、23:59:50 Aurora→Oreo等2人），接收者均非房主 Joyer，未进入 GIFT_RECEIVE/`_is_reorder_gift_echo`；无「礼物后紧接 chat_backfill」下的重复派发记录。A 段 `Gift received from user`=3、`Heat contribution received`=2、`handle_gift_receive`=10、`cumulative_heat`=5 全为 #597/#598 历史（含 run59 已记录 10:27 重复派发样本，修复前），不计作本轮复验。AC-SAME/跨批同款也无样本。
- 证据分级：【已证实（#600 0 房主礼物/0 heat/0 handle；5 条非房主礼物公告）】+【未验证（10s TTL 重排回声抑制、AC-SAME/跨批逐条处理）】。

### ④ #599 P2-2 stale Traceback 修复复验

- **结论：本轮未触发 `click_at_until`/stale 分支（`Element went stale before click`=0、`click_at_until`=0）；无 `StaleElementReferenceException` 的 click E/TB；notice 路径正常完成；【未验证】。**
- 证据：#600 `click_element_at`=40 条（B=39/C=40 计数含 #600 全部，非 W/E；无 `click_element_at` E/TB）；`StaleElementReferenceException` 在 #600 仅 2 条记录（22:45:12/13 invite_user_to_seat 事故的 E+汇总 I，非 click_at_until；StaleObjectException 同事故）；`click_at_until`=0、`Element went stale before click`=0。00:00 Timer `notice_0` 触发 → 00:04:27 `Attempting to set notice to: sorry, hello, excuse me` → 00:04:31–36 点击 `edit_notice_entry`/`edit_notice_input`/`edit_notice_confirm` → 00:04:41 成功 → 00:05:07 published → 00:05:08 `Notice set successfully`（A=3 B=1 C=1，`Attempting to set notice` 同）；无 stale E/TB、无 Traceback。A 段 12:02:34 stale click TB 属 #598 历史样本。
- 证据分级：【已证实（0 次 click_at_until/0 stale WARNING/0 click E/TB；notice 路径成功）】+【未验证（stale→WARNING 分支实际行为）】。

### ⑤ 真机 `driver.reinit` 复发（首要）

- **结论：复发了，不是 0——#600 段 2 次（22:39:55→22:40:14；23:10:03→23:10:16）；ctx 字段齐全，`blocked_s`=0.048 / 0.02 ≤90s，`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 均 0；两次均成功恢复（19.3s / 12.6s），但首次伴随 `/recommend off` 命令失败 `Failed to switch to Soul app`。**
- 逐次 ctx：① `driver.reinit.start {"trigger_method":"switch_to_app","op":"write","blocked_seconds":0.048,"attempt_index":1}`；`ok` 同 + `duration_ms:19288`；`recovery.reinitialized {"method":"switch_to_app","op":"write","retry":false,"blocked_s":0.048,"elapsed_s":19.337}`；`recovery.no_retry`；`command.result{"prefix":"recommend","success":false,"error":"Failed to switch to Soul app"...}`。② `start {"trigger_method":"get_page_source","op":"read","blocked_seconds":0.02,"attempt_index":1}`；`ok` + `duration_ms:12546`；`recovery.reinitialized {"method":"get_page_source","op":"read","retry":true,"blocked_s":0.02,"elapsed_s":12.567}`；`recovery.retry`。两次上下文均为操作者 `!stop` resume 同秒（22:39:55；23:10:03）。
- A 段：3 组历史 #597 reinit（00:12:16 ok / 00:40:08 / 00:44:36，ctx `{}`；00:12 start 在窗口前）+#600 2 组；`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 全 24h 0；`driver.request_timeout` 0。`blocked_s ≤ 90s` 成立。
- 证据分级：【已证实（2 次复发、ctx 齐全、无失败、bounded）】+【推断（暂停后 session/UI 陈旧触发）】。

### ⑥ `state.ready` 长空窗（继承，与①互补）

- **结论：见①。** #600 最大 gap **1734s（22:44:20→23:13:14）**；>90s 7 段（列表与归因见 §2.4），全部为操作者暂停（1490s main gap）或锁工作期（`seat_auto_invite`/`admin`/用户进出/notice 编辑），**无真读停滞、无持续非就绪卡死**；B 同、C 同（C 多 38s >30s）。A 最大 1734s（>90s=32）；分构建 #597 max 222s、#598 max 380s、#599 max 353s、#600 max 1734s。45s 缺 `message_content` run 在 `seat_auto_invite` 工作期内（ui_lock locked），consumed 为 ② 工作期而非空窗故障。

### ⑦ Timer 状态

- **结论：`timers_running=true`，#600 稳定；00:00 整点触发成功；21:00 触发（#599 段）keyword 成功但内部 playlist 双试失败；22:00 / 23:00 未触发原因已定位（操作者停 Timer + 部署；操作者 `!stop` 暂停并 backlog 重排），非漏触发故障。**
- 证据：#600 `Timer manager started` 22:13:34（`Timer manager stopped` 0）；00:00:08 `notice_0` + `keyword_0` 触发（结果 success 00:00:09 / 00:00:50；notice 00:05:08、topic 00:01:02 均成功）；21:00:02 `keyword_21` `/keyword run 经典` result success、21:00:06 Timer `/playlist 粤语经典｜偏偏中意广东歌` 双试失败 21:01:05；21:31:05 Oreo `/timer stop` → `Timer manager stopped`（#599）；23:10:03 `_skip_expired_repeat_timers` 跳过 `keyword_23_1`/`theme_sleep`/`timer_23` 并重排 2026-12-20 23:00:00（因 22:45:08–23:10:03 `!stop` 暂停）；#599 20:00 `fav_20` 也成功（20:00:01）；#600 无 22:00/23:00 `Triggering timer` 行。Timer 状态在快照 1/2 status 均为 true。

### ⑧ run54 #1 `AlreadyRoomAdmin` 精确分支

- **仍无样本（A/B/C `AlreadyRoomAdmin`/`你已经是管理员` 均 0）。** 22:35:31 `/admin 1` 成功邀请 Chainer 为管理员（未走 AlreadyRoomAdmin 分支）；旧失败特征（`expand_and_find_desks` E、`close_profile_card` W、`Failed to open party settings panel` W）无新增（`expand_and_find_desks` 1 条为 I 正常恢复 23:28:21）。→ 维持【未验证】。

### ⑨ #596 新功能 markers

- **全部 0（主日志 + chat #600；A 真实 marker 0）。** 假阳性 1 条：23:28:17 `[D]find_child_elements:359 - Failed to find child elements seat_invite_row`（含 `seat_invite` 子串，非新功能触发）。→ 维持【未验证】。

### ⑩ P3 stale / `_toggle 展开` 观察延续

- **#600 `_toggle 展开` W=0（未复发）；`_toggle 收起` W=3（22:37:42、22:45:13×2，操作者暂停/auto-invite 失败后）；`Element went stale before click`=0、`click_at_until`=0；`StaleElementReferenceException` 仅 22:45:12 邀请失败事故（2 条记录，非 click_at_until）；#599 段新增 `get_element_text` W×7（21:19 `:pack redeem`）→ P3 观察；#600 新增 22:40:33 `_perform_swipe` Traceback（与 stale 不同路径）→ P2-A。** A 段历史 `_toggle 展开` 1（#598 10:16:16）、`_toggle 收起` 4（#597 00:13:02 + 3 次 #600）。观察延续；无 `_toggle 展开` 回退。

### ⑪ 主题更新限频重试

- **本轮无限频重试；常规 topic 更新成功。** #600 `Update topic too frequently`=0、`Failed to update topic: ... Will retry`=0；`Attempting to update topic` B/C=1（00:00:55 `Attempting to update topic to 舒缓治愈心灵的音乐`）→ `Topic updated successfully to: 舒缓治愈心灵的音乐` 00:01:01/02（2 行成功）→ 成功；A 段含 #598 10:18:34/41 历史限频重试（run59 前历史，10:24 成功闭环）与 #599 5 次历史成功；`Topic updated successfully` A36/B2/C2。`play_mode_key` 无 drift（§5⑯）。→ 【已证实：本轮无限频重试、00:00 本次 topic 成功】。

### ⑫ #598 有界超时 / 退避 / 结构化 ctx

- **#600 段累计生产时长 1h57m10s（至快照 1；至快照 2 2h18m）；`driver.request_timeout` 仍 0 样本；但出现 2 次 reinit 结构化 ctx 样本（见⑤），`blocked_s` 0.048/0.02 ≤90s，`recovery.failed`/`error`/`retry_failed`=0；`config.yaml:719 http_timeout: 90` 且 `config.local.yaml` 无 `http_timeout`/`recovery_delay` 覆盖仍成立。**
- 说明：不能再说「#598 结构化 ctx 0 样本」——#600 的两次 reinit 已带 `trigger_method`/`op`/`blocked_seconds`/`attempt_index`（start/ok）与 `duration_ms`（ok）；但 `driver.request_timeout` 专项事件仍无触发，严格降级/退避的实际行为（10 分钟内重复 reinit WARNING / linear backoff）无样本 → **ctx【已证实】/ timeout+backoff【未验证】**。

### ⑬ 🆕 run60 遗留：修复前 353.0s ready gap

- **#599 的 353.0s gap（21:11:48→21:17:41）仍在 A 段（#599 段），已定位为 `seat_auto_invite` 工作期而非非就绪：21:11:43 最后轻语. 进房 → `seat_auto_invite:最后的轻语.` 21:11:43–21:13:48（125s）；21:13:56 建筑千万的梦 进房 → `seat_auto_invite:建筑千万的梦` 21:13:56–21:16:23（147s）；21:16:35 chat_backfill → 21:17:25 W sweep max → 21:17:41 release，ready 21:17:41。**
- #600 部署后未复现同型非就绪长空窗：C/B 最大 gap 1734s 为操作者暂停（22:45:08–23:10:03）；>90s 7 段列表见 §2.4；排除暂停后工作期最大 288s（含 149s 暂停 + reinit）与 261s；无 anchors-only 卡死；无 `Soul room page missing...` marker。→ 【已证实（#599 353s 工作期；#600 无同型非就绪复发）】。

### ⑭ 🆕 run60 遗留：21:31:05 操作者 `Timer manager stopped`

- **#600 部署后 `timers_running` 稳定 true；#600 `Timer manager stopped`=0（`Timer manager started`=1 @22:13:34）；00:00 整点成功触发；操作者 `!stop` 暂停/恢复（22:37–22:41、22:45–23:10、23:33–23:34）未产生 stopped；21:31 `Timer manager stopped` 仅在 #599 段（Oreo `/timer stop`），不跨进程持久化。** 22:00/23:00 未触发原因见 §3.2（21:31 stop + 22:13 重启；23:00 被暂停覆盖，resume backlog 重排 `keyword_23_1`/`theme_sleep`/`timer_23`）。→ 【已证实：无 stopped 复发，Timer 运行态稳定，整点 00:00 触发成功】。

### ⑮ 🆕 19:00 playlist 首试 stale W×3

- **A 段（24h）仍含 19:00 `playlist 古典 官方` 首试 stale W×3（12-19 19:00:43/49 run+execute+execute，Appium Stacktrace StaleElementReferenceException）→ `command.retry` 1 → 19:01:33 success（run60 已记录样本，B/C 前历史）；#600 段（22:13 后）playlist 0 次 stale、0 次失败：23:22:44 `/playlist` success、23:25:51 `/playlist` success、00:00:09 `/playlist 官方 纯音乐` 首试 success。**
- 另 #599 段 21:00 Timer playlist 双试失败不是 stale：`search_entry` 20s 未找到 → `Failed to query music playlist` → 重试仍失败，`command.result success:false` 21:01:05（见 P2-E）；A 段 `Playback failed` 3 条（19:00:49、21:00:36、21:01:05）、`retrying (` 2 条（19:00:49、21:00:36）。统计：B/C playlist stale 0；A 1 个 stale 事件（3 W）；#600 playlist 成功 3/3。→ 【已证实：B/C 无 stale；19:00 历史自愈成功；21:00 为查询失败（非 stale）】。

### ⑯ 🆕 `play_mode_key drift` W

- **本轮 #600（B/C）复发 0 次**：`play_mode_key drift` A=2（#598 15:00:19 `recorded=random, detected=list`；#599 17:00:26 `recorded=list, detected=random`），B/C=0；`play_mode_key updated` A5/B1/C1（00:00 playlist 路径记录，无 drift）；两次历史 drift 均同秒自愈（`note_play_mode:47 updated`）。→ 未复发（#600 0）；历史 2 次均同秒自愈。

### ⑰ 🆕 `Online users count mismatch`（D 级）

- **A=23 条 mismatch（另 `still mismatched after retry`=5），B=8（still=1），C=8（still=1），全 D 级**；B/C 时间：22:20:08、22:44:05、23:12:57、23:17:19、23:18:57、23:25:34、23:30:19、00:05:15（still 22:44:19）；与 22:44 用户进出、23:12–23:30 用户进出/命令/refresh、00:05 用户离开相邻；与 22:35 `/admin` 成功无直接关联（22:44:19 still mismatch 在 `/admin` 后）。保持 D 级，无回退/升级证据。

### ⑱ D 级项 / 回归口径（沿用 run60）

| 项 | A（24h） | B（增量） | C（#600） | 判定 |
|---|---:|---:|---:|---|
| #589 房主礼物/热力 | Gift 3、Heat 2、handle 10、cumulative 5（均 #597/#598 历史） | 0/0/0/0 | 0/0/0/0（chat 5 条非房主礼物 [I]；thank-you 正则假阳性 1） | 本轮无新样本；run59-P2-1 未验证；无回退证据 |
| #592/#593 锁平衡 | ui_lock 444/444、cbf 139/139、scan 138、LOCK_W_E 60、TB_IN_LOCK 2 | 98/98、28/28、27、15、1 | 102/102、29/29、28、15、1 | 平衡、无泄漏；E2E 未做 |
| #587 `:next` | 正在添加 4、Clicked next 2、Next Queue 4（09:42、15:38 历史） | 0/0/0 | 0/0/0 | 无回退；A 历史正向，B/C 0 |
| `play_mode_key` | 6（I4/W2：15:00:19 random→list、17:00:26 list→random） | 0 drift / 1 updated | 0 drift / 1 updated | 保持观察；#600 无 drift |
| `Online users count mismatch`（D） | 23（+ still 5） | 8（+ still 1） | 8（+ still 1） | 保持 D 级 |
| `room_name_in_dialog`（D） | 27 | 1 | 2 | 保持 D 级 |
| guest 回执 `Silent command suppressed screen message` | 148（全 I） | 22（全 I） | 24（全 I） | 保持 `[I]`；不计入 W/E |
| P4 / AC-PROD | `Playback rejected` 0；started 20；failed 3；retrying 2 | rejected 0；started 1（00:00:50）；failed 0；retrying 0 | 同 B | 无 P4；#600 playlist 首试成功；历史 playlist 失败见 ⑮ |
| `send_message:157/174/161` / cannot find input box | 157:1、174:1、161:1 / cannot 3 | 157:1 / 1 | 157:1 / 1（23:25:03） | #600 新发 157（P2-C）；历史 174/161 0 新增 |
| `_toggle 展开` / `_toggle 收起` | 1 / 4 | 0 / 3 | 0 / 3 | 展开未复发；收起事件驱动 |
| `close_profile_card` / party settings / AlreadyRoomAdmin | 8 I / `expand_and_find_desks` 1 I / `party_setting_title` 8 D / `party_setting_button` 4 / AlreadyRoomAdmin 0 | 1 I / 1 I / 0 / 0 / 0 | 1 I / 1 I / 2 D / 1 / 0 | 旧失败 0 新增；#1 精确分支未验证 |
| #596 markers | 0（真） | 0（+假阳性 seat_invite_row 1） | 0（+假阳性 1） | 未验证 |
| 命令结果 / screen 发送 | 86（success 75/fail 11：8 seat 业务拒绝 + 17:22 admin + 21:01 playlist + 22:40 recommend） | 13（success 12/fail 1：22:40 recommend） | 14（success 12/fail 2：22:15:57 seat 业务拒绝 + 22:40 recommend） | 新增失败：21:00 playlist（P2-E）、22:40 recommend（P2-D）；22:40:14 reinit 关联 |
| `Application stopped` / `logger_init` | 0 / 6（3 次部署启动） | 0 / 0 | 0 / 2（1 次启动） | 无停机/无运行期重启 |

---

## 6. 遗留观察项对照与问题分级

### 6.1 遗留观察项对照（run60 → run61）

| 编号/项 | run60 状态 | run61 状态与证据 | 判定 |
|---|---|---|---|
| `driver.reinit` 复发（首要） | #599 后 0 次（~4h23m）；24h 3 组全 #597 | #600 后 **2 次**（22:39:55→22:40:14、23:10:03→23:10:16），ctx 齐全、blocked_s 0.048/0.02、recovery 失败 0；首次关联 `/recommend off` 失败；均操作者 `!stop` resume 后 | **复发（P2-D）；ctx/bounded 验证通过；无 recovery 失败** |
| run59-P2-1 礼物重排回声 | run60 无样本；#599 修复已合入 | #600 无 to-room_owner 礼物；chat 5 条非房主礼物；Gift/Heat/handle 0 | **【未验证】等下一个房主礼物事件** |
| run59-P2-2 click stale Traceback | run60 无样本 | `Element went stale before click` 0、`click_at_until` 0；notice 路径 00:04–00:05 正常成功；无 click E/TB | **【未验证】stale 分支；notice 路径正常** |
| run60-P2-A 非就绪空窗自愈 | #599 304s 空窗，纳入修复 #600 | #600 无合格样本（marker 0）；45s 无 message_content run 为 `seat_auto_invite` 占用锁工作期；无持续非就绪卡死；最大 gap 1734s 为操作者暂停 | **修复方向上无复发（【推断】/#600 路径未触发【未验证】）；P2-A 已合入** |
| run60-P2-B `/admin` 资料卡重试 | #599 17:22:40 `/admin 1` E；纳入修复 #600 | 22:35:31 `/admin 1` success 22:36:06；无 retry/无 E/`未能通过 ivClose` 0；1 次 press_back 22:36:09；窗口外 00:13:44 亦成功 | **成功路径验证通过；重试/close 失败分支【未验证】** |
| `state.ready` 长空窗 | #599 最大 304s；24h 最大 697s | #600 最大 1734s（操作者暂停）；>90s 7 段均为暂停/工作期；#599 353s 为 `seat_auto_invite` 工作期；历史 16:46 304s 在 A 段 | **全部归因排查；无真读停滞；无持续非就绪** |
| Timer 状态 | true；16–20 全触发成功 | true；#600 00:00 `notice_0`+`keyword_0` 成功；21:00（#599）keyword 成功但 playlist 双试失败；22:00/23:00 因停 Timer/暂停未触发；21:31 `Timer manager stopped` 非持续 | **无 stopped 复发；00:00 正常；21:00 playlist 失败 P2-E** |
| run54 #3 radar | 正向 | #599 16:00/17:00 radio 正向（历史）；无 radar 失败 | 正常 |
| run54 #1 `AlreadyRoomAdmin` | 无样本 | 仍 0 样本（A/B/C 0）；22:35:53 `/admin 1` 为成功邀请路径 | 未验证 |
| run54 #1/#2 旧失败 | 0 新增 | `expand_and_find_desks` I 1（23:28:21 正常恢复），`Failed to open party settings panel` 0，`close_profile_card` I 1，`party_setting_title` 2D | 持续生效 |
| `_toggle 展开`/stale P3 | #599 `_toggle 展开` 0、stale W 0；19:00 playlist stale W 自愈 | #600 `_toggle 展开` 0、`_toggle 收起` 3；`get_element_text` W×7（#599 21:19）；`StaleObjectException` 22:45:12 invite；22:40:33 `_perform_swipe` TB | 观察延续；新发 E/TB 入 P2 |
| #589 收礼去重 | 10:27 重复派发缺陷历史；无新样本 | #600 无房主礼物样本；A 历史 10:27 样本仍滚入 | 未验证 |
| #592/#593 锁平衡 | 无回退；E2E 未做 | A444/444、B98/98、C102/102；cbf 139/139、28/28、29/29；LOCK_W_E 60/15/15；TB_IN_LOCK 2/1/1 | 无回退；E2E 未做 |
| #587 `:next` | 历史样本保留；B/C 0 | A 4/2/4 历史；B/C 0 | 无回退 |
| P4 / AC-PROD | 无 P4；B/C Playback started 6；failed 1（load 首试 stale 自愈） | A rejected 0、started 20、failed 3（#599 19:00/21:00），B/C started 1、failed 0 | 无 P4；#600 playlist 成功；#599 21:00 失败入 P2-E |
| `play_mode_key` W/I | 15:00:19 / 17:00:26 自愈 | A2/B0/C0；#600 无 drift | 保持观察；未复发 |
| D 级项 | 保持 D | Online mismatch A23/B8/C8（+still 5/1/1）；room_name A27/B1/C2 全 D | 保持 D |
| guest 回执 | 全 I | A148/B22/C24 全 I | 保持（非 W/E） |
| #596 新功能 | markers 0 | 真 marker 0；假阳性 `seat_invite_row` D 1 | 未验证 |
| chat 重复/回声 | 真实回声 0；B/C 5 对 | 真实回声 0；B/C 8 对；机械命中 3 全系统提示/横幅；无结构性重复 | 无机器人回声 |
| 遗留物/dirty worktree/N2 | 保持原样 | 快照 1/2 `git status` 一致；未清理；N2 未探测 | 保持原样 |

### 6.2 问题分级

- **P0**：无。
- **P1**：无（服务在线、无停机、无大范围用户中断；操作者 `!stop` 主动暂停 1495s 非服务故障；即使用户可见的 `/recommend off` 失败为 silent 单次命令）。
- **P2（需进入修复链，供 fix 节点直接取用）**：
  1. **P2-A（新，当前构建 Traceback）**：22:40:33 `[E] _perform_swipe:294 - Error performing swipe: Traceback (most recent call last):`（`InvalidElementStateException: Unable to perform W3C actions`），伴随 22:40:33 W `sweep:501 - scroll_container_until_element: 滑动失败，终止:message_content`；发生于 `chat_backfill` 22:40:22 acquire → 操作者 22:40:28 `!stop` 暂停 → 22:40:33 swipe 失败 → 22:40:35 release + `pause:60 Timer manager paused`；无 Traceback 之外的二次异常。代码 `gesture_handler.py:275-295`（`_perform_swipe` 捕获 Exception 打 E+`traceback.format_exc()` 返回 False；`@with_driver_recovery(retry=False, op="write")`），`gesture_handler.py:304-530`（`scroll_container_until_element` `_perform_swipe` False → W `滑动失败，终止`），`message_manager.py:632-655` `_scan_missed_history`。修复边界：暂停/中断检查（在 sweep 循环/swipe 前判 `runtime.is_paused`/`element_finder.is_interrupted` 并中止）；处理 `InvalidElementStateException`（switch/awake 后重试一次或 W 降级，不再 E+Traceback）；保证 ui_lock 释放；测试「暂停中断滑动」「W3C invalid 重试/降级」。
  2. **P2-B（新，当前构建 E）**：22:45:12 `[E] invite_user_to_seat:1492 - 邀请 锦鲤想點 入座 3 号座位失败: Message: androidx.test.uiautomator.StaleObjectException; ...`（同事件 `_auto_invite_to_isolated_desk:1165` 汇总 I 22:45:13），伴随 W `_toggle:295 - 未找到座位面板按钮，无法切到 '收起' 状态`×2（22:45:13）；操作者 22:45:08 `!stop` 暂停后发生。代码 `modules/seat/use_cases.py:1447-1505`（`invite_user_to_seat` 的 `except Exception` 行 1492 打 E 后返回错误；`finally` close/collapse）、`:1131-1165`（`_auto_invite_to_isolated_desk`）；`seat_panel_driver`/邀请列表 row 操作。修复边界：`StaleObjectException` 时重新定位 row/弹窗元素并重试一次（不复用旧元素）；暂停时中止并清理；`collapse_seats` 在面板已被收起时不打 W（或处理无面板）；测试 stale row/弹窗重试与暂停中断。
  3. **P2-C（新，当前构建 E）**：23:25:03 `[E] send_message:157 - cannot find input box entry, might be in loading`，伴随 W `wait_for_element_clickable input_box_entry:...tvChat not found within 10 seconds`，随后 23:25:03 press_back、23:25:04 collapse seat panel、23:25:05 W `handle:84 Failed to find greet button`；上下文 `seat_check:9`（Chainer return，profile/seat 卡 23:24:52）/`follower_message`、`seat_auto_invite` 工作期。代码 `soul_handler.py:129-165`（`send_message`：`switch_to_app` → `is_interrupted` → `is_chat_window_open` → `wait_for_element_clickable('input_box_entry')` 无 timeout 参数/失败即 E；157 行后 create error），调用方 `ui_events/follower_message.py`（事件返回后触发 message/greet）与 `seat`/`message_manager` 路径。修复边界：发送前确保房间就绪（锚点 `message_content`/`input_box_entry` 或关闭席板/资料卡/抽屉），10s 失败重试一次或返回可恢复错误并降级 W；避免在 seat panel/unknown page 调 send_message；测试「seat panel 打开时 follower_message」「input_box_entry 延迟出现」。
  4. **P2-D（新，reinit 复发 + 命令失败）**：`driver.reinit` 2 次（22:39:55→22:40:14 `switch_to_app/write` `blocked_s 0.048, duration 19288ms`；23:10:03→23:10:16 `get_page_source/read` `blocked_s 0.02, duration 12546ms`），均操作者 `!stop` resume 同秒；首次 `[I] Send screen message: 设置派对推荐失败: Failed to switch to Soul app` / `command.result prefix=recommend success=false error=Failed to switch to Soul app`；`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 0。代码 `adapters/outbound/appium/driver_decorator.py:24` `with_driver_recovery`（retry/op），`adapters/outbound/appium/ui/key_actions.py:36 switch_to_app`，`bootstrap/container.py:500 _on_driver_reinit`，`event_manager`/`command use_cases` 的 `/recommend off` 路径；`soul_handler` `get_page_source` 读路径。修复边界：`!stop` resume 后先做 driver health/重连（或对首次 `switch_to_app`/`get_page_source` 做一次有界重试再 reinit/失败）；失败命令返回前不产生 silent 失败；保留/扩展 ctx（trigger_method/op/blocked_seconds/attempt_index/duration_ms）；测试「resume 后首次切换/读取失败恢复」；评估 Appium session 在长暂停（>20m）后的保活/重建策略。
  5. **P2-E（#599 遗留但 24h 内，Timer playlist 双试失败）**：21:00:06 `/playlist 粤语经典｜偏偏中意广东歌` by Timer（由 21:00:02 `keyword_21` `/keyword run 经典` 派生）→ 21:00:36 与 21:01:05 两次 `[W] wait_for_element:66 Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within 20 seconds` + `[I] query_music:325 Search entry not found` + `[W] _playlist_enter:1171 Failed to query music in playlist` + `[W] execute:357 Playback failed...` + `[W] execute:264 Command 'playlist' failed on first attempt ..., retrying (1/1)...`；`command.retry` 1；21:01:05 `command.result {"prefix":"playlist","success":false,"error":"Failed to query music playlist"}`；`Playback failed` A 段统计包含此事件。代码 `adapters/outbound/appium/qq_music/qq_music_handler.py:309 query_music`（21:00:07 `Switched to QQ Music app`/`navigate_to_element` search_box）、`qq_music_ui_driver.py:1156 _playlist_enter`、`adapters/outbound/appium/ui/navigation.py:27 navigate_to_element`。修复边界：`search_entry` 未出现时重新从 QQ 音乐首页/搜索页入口导航（先确认 App 处于首页、`search_box` 可点、`search_entry` 可见）；失败重试前恢复首页/重新拉起 QQ 音乐 search；避免连续两次相同等待超时；保留有限超时；测试双试/导航恢复。
  6. **P2-F（#600 集中复发 W）**：`sweep:526 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` n=4（23:12:36 anchor 金樽月澜泽坐着火箭来啦；23:16:57 恭喜莫念初…；23:17:54 恭喜野菜…；23:20:59 🪴 说文本），均在 `chat_backfill` `_scan_missed_history` 内（`message_manager.py:632-655` 调用 `scroll_container_until_element('message_content','message_list','down','content-desc|text',scroll_anchor,bidirectional=False)`），随后 1–2s 内 input_box/chat 窗口正常关闭并释放锁；无 E/TB，但每次 anchor 未找到导致 `if not key: self._backfilled.clear(); return None`（账本连续断裂）。根因假设：anchor 文本含系统公告多行/emoji/截断或消息列表滚动方向/边界（长暂停后新消息涌入 + `bidirectional=False`）导致目标不可达；需对比 DOM `content-desc|text` 与 `chat.log` 原始文本。修复边界：核对/规范化 anchor 匹配（strip 换行/emoji/截断）；评估 `bidirectional=True` 或对 anchor 不存在时按最新页重置锚点并重扫描；确认不会漏命令/重复派发；增加日志（事件驱动一次 INFO 不轮询）与单测（多行/emoji/system 公告 anchor，满屏+长历史）；真机复验 `sweep` 计数。
- **P3（观察/待验证）**：
  1. **#599 21:19 `get_element_text` W×7（`:pack redeem`）**：Appium `StaleElementReferenceException`（`每日0点清零`/preceding-sibling）在 42s 内 7 次，`command:pack` 最终 success 21:19:47（`pack` 响应 29）；事件驱动操作者命令，W 级、无 E/TB；观察 `:pack` 读取重试/缓存。
  2. **事件驱动瞬态 W**：`No occupant for seat 9` ×3（22:35:52、22:37:42、23:24:17）、`_toggle 收起` ×3、`Failed to find greet button` ×2、`react_to_page` ×4（22:36:09、22:41:39/46、23:10:19）、`sweep` P2-F 若纳入修复后观察归零；均事件驱动/工作期。
  3. **#599 P2-1/P2-2 复验样本缺失**：无 to-room_owner 礼物；无 `click_at_until`/stale 触发；维持【未验证】。
  4. **#598 timeout/backoff**：`driver.request_timeout` 0、线性退避无样本；但 #600 两次 reinit ctx 已证明结构化 ctx 路径生效（见 ⑫）。
  5. **历史 24h 滚入项**：#597 00:13:01 seat TB、00:13:52 already in seat、00:14:26 send_message:161、#598 10:15:49 send_message:174、12:02:34 stale TB、10:27 礼物重复（历史）、10:18 topic 限频重试、#599 17:22:40 manage_admin E、19:00 playlist stale、16:46 304s 空窗；均 run57–60 已记录，B/C 0 复发。
  6. **run54 #1 `AlreadyRoomAdmin`、#596 markers、脚本化真机 E2E（#589/#592/#593/#587）**：未验证/未做。
  7. **运营/纪律**：操作者 `!stop` 暂停导致 1490s main log gap、1734s ready gap、22:40/22:45 reinit/Traceback/invite 失败需与操作者确认暂停语义；N2 无守护、遗留物（`logs/160` 等）、远端 dirty worktree（` M appium.sh`、`?? 200/260/300`）、`config.local.yaml` 保持不动；`logs/status.json` 仍不存在（按任务书以 `artifacts/<run>/status.json` 为准）。
  8. **#599 353s gap 已在 #600 不复现同型**（见 ⑬）；21:31 Timer stopped 不跨进程持久化（⑭）。

### 6.3 本轮不修清单与理由（判定 A 的配套）

| 项 | 本轮处理 | 理由 |
|---|---|---|
| P2-A 22:40:33 `_perform_swipe` Traceback + W sweep 滑动失败 | **纳入修复链** | 当前构建新发 Python Traceback（InvalidElementStateException）；操作者暂停/中断相关；需暂停守卫与异常降级/重试 |
| P2-B 22:45:12 invite StaleObjectException + `_toggle 收起` W×2 | **纳入修复链** | 当前构建新发 E 级功能失败（auto-invite 锦鲤想點 入座 3 号失败）；stale 元素无重新定位/重试；暂停中断 |
| P2-C 23:25:03 `send_message:157` 找不到 input_box_entry + W 10s | **纳入修复链** | 当前构建新发 E 级（历史同族 E 161/174 曾修复/观察）；需关闭席板/状态检查/重试；影响 follower/greet 路径 |
| P2-D #600 2 次 reinit + 22:40:14 recommend `Failed to switch to Soul app` | **纳入修复链** | 首要复发项；虽恢复成功、bounded ctx 生效，但首次导致 silent 命令失败；需 resume 后健康检查/重试或策略 |
| P2-E #599 21:00 Timer playlist 双试失败 | **纳入修复链** | 24h 窗口内可复现功能失败（`command.result success:false`；Timer 触发）；`search_entry` 20s 未找到双试；QQ 音乐导航/入口恢复 |
| P2-F #600 `sweep` 达最大滑动次数 ×4 | **纳入修复链** | 同一签名 8 分钟内集中复发（非固定周期但反复出现）；chat_backfill 锚点扫描连续性失败（清账本），需查锚点匹配/方向；虽每次聊天窗正常关闭 |
| 21:19 `get_element_text` W×7 | **P3 观察** | 事件驱动操作者 `:pack redeem` 单命令；W 级、最终 command success；无 E/TB；观察 `:pack` 读取重试 |
| 事件驱动瞬态 W（座检/收起/ greet/react_to_page） | **不修，P3 观察** | 事件驱动、当场自愈、命令 success；非周期；与暂停/工作期相邻 |
| run59-P2-1 礼物重排回声、run59-P2-2 stale click、P2-A 修复路径、P2-B 重试/关闭分支 | **不修，验证项** | 本轮无生产样本；留待真实房主礼物、notice/click_at_until、非就绪/资料卡超时触发验证；不因无样本判已修好 |
| #598 timeout/backoff 专项、run54 #1、#596 markers、脚本化 E2E | **不修，验证项** | `driver.request_timeout`/退避无样本（ctx 已验证）；未投递命令 |
| 历史 W/E/TB（#597/#598/#599 前） | **不修（历史滚入）** | 均已在之前轮次记录；B/C 0 复发 |
| 操作者行为/运营（`!stop`、`/timer stop`、遗留物/dirty worktree/config.local/N2） | **不动（纪律）** | 保持只读/不清理；操作者行为非本轮制造；与操作者确认暂停语义即可 |

---

## 7. 判定与修复建议

### 7.1 判定：**A（进入修复链）**

逐条核对触发条件（任一满足即 A）：

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/集中复发的 WARNING/ERROR | **部分成立（集中复发）** | 无固定间隔/轮询签名；但 #600 `sweep` 达最大滑动次数在 23:12–23:21 8 分钟内 n=4（每次 chat_backfill）；#599 21:19 单命令 get_element_text W×7；`No occupant`/`_toggle`/`greet`/`react_to_page` 事件驱动；未用「与历史同量级」替代判断（§2.3/§3.11） |
| ② Traceback 增长/当前构建新发 Traceback | **是** | #600 22:40:33 `_perform_swipe:294` InvalidElementStateException Python Traceback（新发，TB_IN_LOCK 1）；A TB=3（#597/#598 历史 + #600 新发）；B/C TB=1 |
| ③ 可复现的功能缺陷 | **是** | #600 3 条 E：22:40:33 `_perform_swipe`（+W sweep 滑动失败）、22:45:12 invite_user_to_seat StaleObjectException、23:25:03 send_message:157 input_box_entry；#600 2 次 driver.reinit 复发且首次导致 `/recommend off` 失败 `Failed to switch to Soul app`；#600 `sweep` n=4；#599 21:00 Timer playlist 双试失败 `command.result success:false` |
| ④ 需要修的 open issue（含 ready-for-agent） | **否** | 两条 `gh issue list` 查询均空/`[]`（2026-12-20 00:10:08 CST，§4） |
| ⑤ 服务进程健康但行为异常 | **是（与②③重叠）** | 进程/Appium/adb/Timer 在线，但 #600 内出现新 TB/3 E/2 reinit 与命令失败；操作者 `!stop` 暂停 1495s 导致 1490s 日志 gap 与 1734s ready gap |

**结论：本轮判定 A（进入修复链）。** 与 run60（A）的差异：run60 的两项 P2（P2-A 非就绪空窗、P2-B `/admin` 资料卡重试）已合入 #600；本轮 #600 非就绪自愈路径**无合格样本（【未验证】）**、P2-B 成功路径**已验证**（重试/关闭失败分支仍【未验证】）；但当前构建出现 **新发 Traceback + 3 条 E + 2 次 reinit 复发（含命令失败）**，另有 #600 `sweep` 集中复发和 #599 21:00 Timer playlist 双试失败，满足触发条件②③⑤。修复范围优先 P2-A~F（§7.2）；其余为 P3 观察/验证项。操作者 `!stop` 行为与上述异常高度相关，建议修复中包含暂停守卫与 resume 后健康检查。

### 7.2 修复建议（供 fix 节点直接取用）

#### P2-A #600 22:40:33 `_perform_swipe` Traceback（InvalidElementStateException）与 W `sweep 滑动失败`

- **签名**：`[E] _perform_swipe:294 - Error performing swipe: Traceback (most recent call last):`（`gesture_handler.py:291` `self.driver.swipe(...)` → `selenium...InvalidElementStateException: Unable to perform W3C actions`）；伴随 `[W] sweep:501 - scroll_container_until_element: 滑动失败，终止:message_content`。
- **出现次数/时间点**：#600 段 1 次：**22:40:33**（`InvalidElementStateException`/`Error performing swipe` A/B/C=1；`sweep 滑动失败` A/B/C=1）。前序：22:40:22 `[ui_lock] acquired: chat_backfill`；22:40:23 `_scan_missed_history last_chat=[Outlier]的知己[Chainer]进来了.`；22:40:24 `Found clickable element: message_list`；22:40:28 操作者 `_console_input:173 - !stop` / `toggle_paused:324 - paused: True`；22:40:33 E + W；22:40:35 release chat_backfill + `pause:60 - Timer manager paused`。`ui_lock` 22:40:35 正常释放；无 reinit。
- **根因假设（推断）**：`_perform_swipe` 仅 `except Exception: logger.error(traceback)` 并返回 False，未区分 `InvalidElementStateException` 与运行时暂停/应用前后台状态；操作者在 `chat_backfill` 扫描中 `!stop` 暂停，Appium W3C 动作链处于无效状态（app 不在前台/设备状态/会话 stale），触发异常。`scroll_container_until_element` 走 `_perform_swipe` 返回 False → W 终止。
- **涉及代码位置**：`src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:275-295`（`_perform_swipe`，行 291 swipe、294 error+traceback，装饰器 `with_driver_recovery(retry=False, op="write")`）；`gesture_handler.py:304-530`（`scroll_container_until_element`，`sweep` 循环 `_perform_swipe` 失败分支 W `滑动失败，终止`）；`src/ushareiplay/adapters/outbound/appium/driver_decorator.py:24`（`with_driver_recovery`）；`src/ushareiplay/adapters/inbound/runtime/message_manager.py:632-655`（`_scan_missed_history` 调用滚动）；`src/ushareiplay/adapters/inbound/ui_events/event_manager.py` / `runtime_loop` 暂停状态。
- **建议修复边界**：
  1. 在滚动/滑动循环中检查运行暂停/中断（`runtime.is_paused()`/`element_finder.is_interrupted()`），暂停时中止（不调用 swipe，不输出 E/Traceback；清理/释放由调用方 finally 保证）。
  2. `_perform_swipe` 对 `InvalidElementStateException` 识别并降级：尝试 `switch_to_app()`/确保前台后重试一次；仍失败记录 W（非 E+Traceback）并返回 False；避免在暂态/无效动作时输出整段 Python Traceback。
  3. 保持 `with_driver_recovery` 不重复 reinit（当前 `retry=False`，op=write）；如需要重试，明确有界重试策略与日志静默（仅在状态切换/失败记）。
  4. 测试：新增单测/集成测试「暂停中滚动中止不调 swipe」「swipe InvalidElementStateException → 重试/降级 W、无 E/TB、ui_lock 释放」；真机复验：下次 `!stop` 中断 chat_backfill 时无 E Traceback，chat_backfill 正常收尾。
- **风险说明**：本轮该异常没有导致命令失败（chat_backfill 仍正常关闭聊天窗/释放），但当前构建新发 Traceback 属 A 触发项；若修复停留在 W 降级也需确保不掩盖根本 Appium 状态问题。

#### P2-B #600 22:45:12 `invite_user_to_seat` StaleObjectException（auto-invite 锦鲤想點 入座 3 号）

- **签名**：`[E] invite_user_to_seat:1492 - 邀请 锦鲤想點 入座 3 号座位失败: Message: androidx.test.uiautomator.StaleObjectException; ...`；同事件 `[I] _auto_invite_to_isolated_desk:1165 - 自动邀请 锦鲤想點 入座 3 号座位失败: ... StaleObjectException ...`（22:45:13）；伴随 `[W] _toggle:295 - 未找到座位面板按钮，无法切到 '收起' 状态` ×2（22:45:13）。
- **出现次数/时间点**：#600 段 1 次：**22:45:12**（`invite_user_to_seat` A/B/C=2 条 StaleObjectException 记录：E + 汇总 I；`StaleObjectException` 与 `_toggle 收起` 同分钟）。前序：22:44:19 锦鲤想點 进入；22:45:08 操作者 `!stop` paused True；22:45:12 E；22:45:13 collapse W×2 + `chat_backfill` acquire/release + `start_monitoring:380 - !stop 中断了本轮处理，运行时进入暂停` + `pause:60 Timer manager paused`。
- **根因假设（推断）**：auto-invite 流程在 22:45:08 被 `!stop` 暂停打断/UI 切换后，`invite_user_to_seat` 内的邀请列表 row/弹窗元素已不在 DOM（Reward 面板/Seat panel 收起），`find_row`/`click_invite` 抛 StaleObjectException；except 分支直接 E 返回，未重新定位/重试；finally `_toggle 收起` 因面板不存在 W。
- **涉及代码位置**：`src/ushareiplay/modules/seat/use_cases.py:1447-1505`（`invite_user_to_seat`；`except Exception` 行 1492 打 E、返回 `{'error': ...}`；`finally` `driver.close()`/`collapse_seats()`）；`src/ushareiplay/modules/seat/use_cases.py:1131-1165`（`_auto_invite_to_isolated_desk`，1165 汇总失败）；`seat_panel_driver`/邀请列表 driver（`driver.find_row`/`click_invite`/`wait_until_open`）与 `_toggle`/`collapse_seats` 路径。
- **建议修复边界**：
  1. 对 `StaleObjectException` 在 `find_row`/`click_invite` 路径进行重新定位（即用即查，不复用栈上元素）并重试一次；失败后确保返回明确错误且不重复 E/汇总（可在 driver 内处理或在 use_case 降级）。
  2. `!stop` 暂停时在入口/await 后检查中断，提前返回并跳过未开始操作；`finally` collapse 时若面板已不可用不再输出 `_toggle 收起` W（或作为 D 级）。
  3. 测试：「row stale → 重定位重试成功」「暂停中断 invite → 无 E、无 W、正常 release/cleanup」「collapse 面板不存在不 W」；真机复验下一名用户进房 auto-invite。
- **风险说明**：本轮单次 auto-invite 失败未影响其他用户/命令，但为当前构建新 E；修复需保证不引入弹窗残留。

#### P2-C #600 23:25:03 `send_message:157` 找不到 `input_box_entry`（E）与 W 10s 超时

- **签名**：`[W] wait_for_element_clickable:114 - Clickable element input_box_entry:cn.soulapp.android:id/tvChat not found within 10 seconds`；`[E] send_message:157 - cannot find input box entry, might be in loading`；后随 `[D] press_back:70 - Pressed back button`、`[I] collapse:370 - Collapsed seat panel`、`[W] handle:84 - Failed to find greet button`（23:25:05）。
- **出现次数/时间点**：#600 段 1 次：**23:25:03**（`send_message:157` A/B/C=1；`cannot find input box` A3/B1/C1；同族历史 #597 00:14:26 `send_message:161`、#598 10:15:49 `send_message:174`；`wait_for_element_clickable input_box_entry:tvChat` A2/B1/C1）。上下文：23:23:59 Chainer 返回；23:24:17 W `No occupant for seat 9`；23:24:52 `_handle_occupied_seat:1299` 打开 9 号卡、Outlier 等级 9 同 Chainer 9 跳过；23:25:03 W/E；23:25:03 press_back；23:25:04 collapse；23:25:05 release `seat_check:9` + W `Failed to find greet button` + `_process_events_once:754 - Event follower_message returned True, stopping event processing`。
- **根因假设（推断）**：`send_message` 在 `switch_to_app()` 后直接 `wait_for_element_clickable('input_box_entry')`（默认 10s）；此时房间页/席板/资料卡或 `follower_message` 处理中的 UI 状态不在输入框入口（席板/资料卡/未知页），未先关闭覆盖层/检查 `message_content` 就绪；也没有重试，直接 E 返回。
- **涉及代码位置**：`src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:129-165`（`send_message`；行 157 `logger.error('cannot find input box entry, might be in loading')`；`is_chat_window_open`/`ensure_chat_window_closed` 分支）；`src/ushareiplay/adapters/inbound/ui_events/follower_message.py`（`follower_message` 事件处理）；`src/ushareiplay/adapters/inbound/runtime/message_manager.py` / `ui_events` 的 greet 路径；`message_content` 锚点/`event_manager` 非就绪判定（#600 P2-A）。
- **建议修复边界**：
  1. `send_message` 前确保房间就绪（`message_content`/`input_box_entry` 锚点）并关闭席板/资料卡/抽屉等覆盖层；若当前 UI busy/非就绪，等待/延迟发送或走既有非就绪恢复路径（不直接 E）。
  2. 对 `wait_for_element_clickable('input_box_entry')` 使用显式超时并提供最多一次重新定位/重试；失败将日志降为 W 并返回可恢复错误（不输出 E 级 Traceback），调用方处理回执；避免紧接着的 throwaway press_back（如需清理走 `ensure_chat_window_closed`）。
  3. 测试：「seat panel/资料卡打开时 follower_message/send_message 先收面板再发送」「input_box_entry 延迟 5s 出现成功」「暂停/非就绪时返回可恢复错误不 E」；真机复验下次用户返回/关注进房 greet。
- **风险说明**：该失败可能使用户错过一条 follower/greet 消息；本轮 `follower_message` 事件已返回 True 并继续；修复需覆盖 #597/#598 历史同族 E 以避免复发。

#### P2-D #600 `driver.reinit` 复发 2 次与 `/recommend off` `Failed to switch to Soul app`

- **签名/事件**：`driver.reinit.start/ok` ×2（ctx 见 §3.1）；`recovery.reinitialized` ×2；`recovery.no_retry`/`retry`；`[I] send_screen_message:63 - Silent command suppressed screen message: 设置派对推荐失败: Failed to switch to Soul app`（22:40:14）；`command.result {"prefix":"recommend","success":false,"error":"Failed to switch to Soul app",...}`。
- **出现次数/时间点**：#600 段 2 次：**22:39:55→22:40:14**（`switch_to_app`/`write`，blocked 0.048，duration 19288ms，elapsed 19.337s，导致 recommend 失败）；**23:10:03→23:10:16**（`get_page_source`/`read`，blocked 0.02，duration 12546ms，elapsed 12.567s，无命令失败）。A 段另 #597 3 组历史（00:12:16/00:40:08/00:44:36，ctx `{}`）；`recovery.failed`/`driver.reinit.error`/`recovery.retry_failed` 0。
- **根因假设（推断）**：两次均在操作者 `!stop` resume 后的首次 driver 调用发生（22:37:26→22:39:55 暂停 149s；22:45:08→23:10:03 暂停 1495s）；长暂停期间 Appium/设备页面状态陈旧（session、App 前后台），resume 后 `switch_to_app`/`get_page_source` 首次调用失败触发 `driver.reinit` 成功恢复；首例 `switch_to_app` 失败被直接返回给 `/recommend off` 命令（silent 失败）。
- **涉及代码位置**：`src/ushareiplay/adapters/outbound/appium/driver_decorator.py:24`（`with_driver_recovery`）；`src/ushareiplay/adapters/outbound/appium/ui/key_actions.py:36`（`switch_to_app`）；`src/ushareiplay/adapters/outbound/appium/soul/*` `get_page_source` 路径；`src/ushareiplay/bootstrap/container.py:500`（`_on_driver_reinit`）；`src/ushareiplay/adapters/inbound/runtime/runtime_services.py`/`command` `/recommend` use case；`events`/recovery 记录代码（提供 ctx）。
- **建议修复边界**：
  1. 操作者 `!stop` resume 后（或暂停超过阈值/任意恢复）先做 driver 健康检查/重建 session 的显式路径（或对 `switch_to_app` / `get_page_source` 首次调用做一次有界重试后再 reinit），避免把 resume 后首次调用失败直接暴露为命令失败。
  2. `switch_to_app` 失败时尝试一次 reinit/重连并重试，再返回错误（或对 `/recommend off` 等幂等命令可重试/返回明确失败）；不产生 silent 失败或至少确保 UI 回到 ready。
  3. 继续保留 ctx 字段并增加恢复结果/耗时日志（事件驱动，不在轮询中打日志）；测试「resume 后首次切换失败 → 重试/reinit 成功、命令 success」；真机验证下次 `!stop` pause/resume。
- **风险说明**：本轮 `blocked_s` 极小（0.048/0.02）且 recovery 成功，无 ui_lock 死锁；但 reinit 复发 + 首次命令失败不符合 run60 0 复发基线，需修复/确认暂停交互语义。

#### P2-E #599 21:00 Timer playlist 双试失败（`search_entry` 20s 未找到）

- **签名**：`[W] wait_for_element:66 - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within 20 seconds` ×2（21:00:36、21:01:05）；`[I] query_music:325 - Search entry not found` ×2；`[W] _playlist_enter:1171 - Failed to query music in playlist` ×2；`[W] execute:357 - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` ×2；`[W] execute:264 - Command 'playlist' failed on first attempt (...), retrying (1/1)...`（21:00:36）；`[I] command.result {"prefix":"playlist","success":false,"error":"Failed to query music playlist","response":"Failed to play playlist, because Failed to query music playlist"}`（21:01:05）。
- **出现次数/时间点**：#599 段 21:00:06–21:01:05（在 24h A 窗口内；C/B=0）：由 `keyword_21`（21:00:02 Timer `/keyword run 经典` success）派生；21:00:07 `Switched to QQ Music app`/`navigate_to_element:54 开始导航到目标元素: search_box`；21:00:36 第一次失败；21:00:38 第二次 `Switched to QQ Music app`/导航 search_box；21:01:05 第二次失败；`command.retry` 1；`command:playlist` 释放；无 Traceback（W/I only）。
- **根因假设（推断）**：QQ 音乐查询流程在 `Switched to QQ Music app` 后 `navigate_to_element(search_box)` 未能进入搜索页/找到 `search_entry`（`sub_edit_text`），等待 20s 超时；重试仍走同一导航路径，未先确认处于首页/重新拉起 App/处理导航失败，导致双试同样超时。
- **涉及代码位置**：`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:309`（`query_music`；21:00:07 日志 `query_music:314`）；`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py:1156`（`_playlist_enter:1171` 失败日志）；`src/ushareiplay/adapters/outbound/appium/ui/navigation.py:27`（`navigate_to_element`）；`wait_for_element` 配置（`search_entry` key/`sub_edit_text`）与 QQ 音乐 home/search 导航。
- **建议修复边界**：
  1. 搜索导航加固：在等待 `search_entry` 前确认 QQ Music 处于可用首页/搜索入口；`navigate_to_element` 失败/找不到 `search_box` 时回退首页、重启/拉起 QQ 音乐或按返回键重试；至少重试前检查当前页面是否已有 `search_entry`/`search_box` 可点。
  2. 缩短/分级等待与记录导航状态（当前仅 `开始导航` 后静默 20s）；双试失败后明确命令失败回执（现已 silent screen message）。
  3. 测试：新增「search_entry 首次/第二次不出现 → 回首页/重启 QQ 音乐重试成功」「导航失败回退」；真机复验下一次整点 playlist/keyword 派生。
- **风险说明**：该失败为 Timer 触发（用户未直接见命令回执）；21:31 操作者手动 `/timer stop` 可能与该异常同一操作会话相关；修复需确保不影响正常 QQ 音乐点歌。

#### P2-F #600 `sweep` 达到最大滑动次数 ×4（`chat_backfill` anchor 未找到）

- **签名**：`[W] sweep:526 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` ×4（23:12:36、23:16:57、23:17:54、23:20:59）；`chat_backfill` acquire 23:12:18 / 23:16:41 / 23:17:38 / 23:20:41；`scan_missed_history` anchor 分别 `金樽月澜泽坐着火箭来啦` / 恭喜莫念初抽中… / 恭喜野菜抽中… / 🪴 说文本；每次随后 `input_box_entry`/`input_box` 找到、`Chat window closed successfully via click outside`、lock 释放；无 E/TB，`state.ready` 后续恢复。
- **根因假设（推断）**：`_scan_missed_history` 以 `message_content` 的 `content-desc|text` 匹配 anchor（`bidirectional=False`，方向 down）；anchor 为系统横幅/多行幸运大奖/含 emoji 的用户文本时，要么 DOM 文本与 chat.log 文本存在换行/emoji/截断差异，要么列表滚动方向/边界导致锚点不在可达方向；此前长暂停后新消息大量涌入使 anchor 更早/不同步，扫描达上限失败 → `if not key: self._backfilled.clear(); return None`（清空去重账本，丢连续性）。
- **涉及代码位置**：`src/ushareiplay/adapters/inbound/runtime/message_manager.py:632-680`（`_scan_missed_history`；行 644-650 `scroll_container_until_element('message_content','message_list','down','content-desc|text',scroll_anchor,bidirectional=False)`；`if not key` 清账本）；`src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:304-530`（`scroll_container_until_element` 行 526 最大滑动 W）；`chat.log`/DOM `message_content` 属性提取。
- **建议修复边界**：
  1. 诊断并规范 anchor 匹配：对比 chat.log 原始文本与 `content-desc`/`text`（strip 换行、emoji、截断）；对系统公告/多行/emoji 做归一化匹配或按索引/前缀匹配。
  2. 评估 `bidirectional=True` 或失败后从最新窗口重新建立 anchor（不清空账本/或记录重置事件），并保证不重复派发/不漏命令；避免每次 anchor 不可达都清空 `_backfilled`。
  3. 增加事件驱动诊断（每次 sweep 失败记录 anchor 长度/是否含换行/方向/可见首末行；不轮询刷日志）；单测「多行/emoji/系统横幅 anchor」「长列表 + 长暂停后扫描」；真机复验下一次 chat_backfill。
- **风险说明**：每次 chat_backfill 仍能正常关闭聊天窗并释放锁，无 E/TB；但 4 次/8 分钟集中复发且清空账本可能影响后续补漏去重；需 fix 节点验证是否与操作者长时间暂停/大量新消息相关。

#### P3 观察项

- **P3-1 #599 21:19 `get_element_text` W×7（`:pack redeem`）**：21:19:03–21:19:45 `get_element_text:290` 对 `//android.widget.TextView[@text="每日0点清零"]/preceding-sibling::android.widget.TextView` StaleElementReferenceException（Appium）7 次，位于 Oreo `:pack redeem` 21:18:48 开始/21:19:47 success 之间；W 级、无需 E/TB；保持观察（可核查 pack 面板读取元素缓存/c账面刷新）。
- **P3-2 事件驱动瞬态 W**：`_handle_occupied_seat No occupant seat 9`×3、`_toggle 收起`×3、`Failed to find greet button`×2、`react_to_page` press_back ×4、`No event` 等；事件驱动/暂停工作期，均自愈；不修，观察；若 `react_to_page` 在 P2-D/暂停修复后减少则确认。
- **P3-3 验证项（无样本，不修）**：run59-P2-1 礼物重排回声（等 to-room_owner 礼物事件，核对 Gift/Heat/handle/感谢/chat.log；重点礼物后 chat_backfill 不重复、AC-SAME/跨批仍逐条）；run59-P2-2 click stale WARNING（等 notice_12 或 `click_at_until`；若出现 `Element went stale before click; skip this click attempt` 确认 W/命令 success/`Notice set successfully`）；#600 P2-A 恢复路径（等非就绪样本，核对 20s 内恢复/无 >90s gap/不误退房）；#600 P2-B 重试/关闭失败分支；#598 `driver.request_timeout`/退避；run54 #1 `AlreadyRoomAdmin`；#596 markers；脚本化真机 E2E。
- **P3-4 运营/纪律**：操作者 `!stop`/`/timer stop` 暂停语义与长暂停后状态需运营确认；`logs/status.json` 不存在（用 `artifacts/<run>/status.json`）；N2 无守护、遗留物（`logs/160`）、远端 dirty worktree（` M appium.sh`、`?? 200/260/300`）、`config.local.yaml` 保持不动。

### 7.3 边界说明

- 未将操作者 `!stop`/`/timer stop`/`/recommend off`/`:pack` 等既有交互计为本轮注入；其与异常相邻的因果关系均标【推断】（无操作者现场截图/录屏，仅日志时序）。
- 未把 `Application stopped`=0 之外的长 gap 计为停机：22:45:13→23:10:03 1490s 和 22:44:20→23:13:14 1734s 均为操作者 `!stop` 暂停（进程存活、无重启）；21:31 Timer stopped 是命令导致，不跨进程持久化。
- 未把 #597/#598 历史 reinit（3 组）/TB（2 条）计为 #600 复发；#600 新 reinit 2 次与新 TB 1 条已单列。
- 未把 22:34:01→22:34:46 45s 无 `message_content` run 计为 P2-A 漏触发：其为 `seat_auto_invite:石碘` 占锁工作期（`ui_lock locked`，`react_to_page` 明确被抑制；含 `[]` 锚点重置），不是持续非就绪卡死。
- 未把 `InvalidElementStateException`/`StaleObjectException` 的 Appium Stacktrace 与 Python Traceback 混算；`Traceback` 仅 3 条（#597/#598/#600）。
- 未把 #599 19:00 playlist stale W（Appium Stacktrace）与 21:19 `get_element_text` W 计为 Python Traceback。
- 未把 21:00 `command.result success:false` 归因于 #600（在 #599 段）；本轮判定 A 的当前构建触发项为 #600 的 TB/E/reinit/`sweep`；21:00 作为 24h 窗口可复现缺陷一并纳入修复建议。
- 未因「无生产样本」把 P2-1/P2-2/P2-A/P2-B 重试分支判为已修好；维持【未验证】。
- 未把 `#596 marker` 的 `seat_invite_row` D 日志、`thank-you` 多行 timer list 文本、`放在 `:pack` 的 `pack` 字符串等假阳性当作真实样本。
- 未将 `#600` `topic` 00:01 成功 / `notice` 00:05 成功遗漏；`Attempting to update topic` B/C=1 而非 0，与 `Topic updated successfully` 2 行对应同次更新。

---

## 8. 下一轮关注点

1. **P2 修复复验（最高优先）**：按 §7.2 六项逐项核对：22:40 型 `_perform_swipe` Traceback/暂停；22:45 invite StaleObjectException；23:25 send_message input_box E；driver.reinit/`!stop` resume 首次调用与命令失败；21:00 playlist `search_entry` 双试；23:12–23:21 `sweep` anchor 未找到。修复后重点看 `state.ready` 最大 gap、>90s 列表是否仅由真实工作期/操作者暂停解释。
2. **#600 P2-A/P2-B 真机复验**：等下一次礼物/公告/标题/主题/整点 Timer 后的非就绪样本，确认 `Soul room page missing message_content anchor ...; attempting recovery` 触发、20s 内恢复、无持续仅 `input_box_entry` 的 snapshot、无 >90s 非就绪 gap；下一次 `/admin`（含刚重进用户/房管目标/失败首次资料卡超时）确认重试次数、最终 command success、无 E、无 press_back×2、`未能通过 ivClose` 单独计数。
3. **run59-P2-1/P2-2 等待样本**：下一个 to-room_owner 礼物核对 `Gift received`/`Heat contribution received`/`handle_gift_receive`/感谢次数与 chat.log；下一次 `notice_12`（12:00）或真机 `:notice` 核对 stale E/TB、`Element went stale before click` W 与 `Notice set successfully`；确认 AC-SAME/跨批逐条处理。
4. **#599 后续**：关注下一次 `keyword`/playlist 整点（除 00:00 外；01:00 theme_1 等）Timer 触发与命令结果；`pack` 命令；`get_element_text` 是否再发；`sweep` 是否继续；操作者停 Timer/暂停是否继续造成缺档。
5. **Timer/命令与 D 级**：各整点 `radio/keyword/theme/playlist/fav/notice` 成功率；`timers_running` 稳定；`play_mode_key drift` 是否再发；`Online users count mismatch`/`room_name_in_dialog` 保持 D；guest 回执全 I；`send_message` 同族 E 是否新增。
6. **#587 / #589 / #592/#593 / #596 / run54 #1**：`:next` 新样本；锁平衡（B/C 98/98、102/102 及 LOCK_W_E/TB_IN_LOCK）；脚本化真机 E2E；`AlreadyRoomAdmin` 仍无样本；#596 真 markers；`#598` 有界 timeout 无样本。
7. **操作者交互**：与操作者确认 `!stop` 暂停期间/恢复后的预期行为；若暂停不应中断进行中 UI 操作，可在 P2-A/B/D 修复中统一加入暂停守卫与 resume 健康检查。
8. **复检窗口与遗留**：下一轮继续取 ≥2 次快照（间隔 ≥5m）并核对复检增量；保持远端 dirty worktree/遗留物/`config.local.yaml` 不清理；不要寻找 `logs/status.json`（以 artifacts status 为准）；`w1:p9` 保持不注入。

---

## 9. 本轮量化总结（一句话）

24h（n=7849）W77/E9/TB3，段 B（n=1467）W18/E3/TB1（全 #600），段 C（n=1602）W18/E3/TB1；#600 上线约 1h57m 出现 **2 次 driver.reinit**（22:39:55→22:40:14 switch_to_app/write、23:10:03→23:10:16 get_page_source/read；ctx 齐全、blocked_s 0.048/0.02、recovery 失败 0；首次致 `/recommend off` `Failed to switch to Soul app`）、**1 条新发 Python Traceback**（22:40:33 `_perform_swipe` InvalidElementStateException，恰逢操作者 `!stop` 暂停）、**3 条新 E**（22:40:33 同上、22:45:12 `invite_user_to_seat` StaleObjectException、23:25:03 `send_message:157` input_box_entry）；P2-A 非就绪自愈无合格样本（唯一 45s 无 message_content run 为 `seat_auto_invite:石碘` 占锁工作期）；P2-B `/admin 1` 22:35:31→22:36:06 success、无 retry/无 E（1 次 press_back）；`state.ready` #600 最大 gap 1734s（操作者 `!stop` 暂停 22:45:08–23:10:03）＋>90s 7 段全部为暂停/工作期；**#599 段 21:00 Timer playlist 双试失败**（`search_entry` 20s 未找到，`command.result success:false` 21:01:05）、21:19 `get_element_text` W×7、21:31 `/timer stop`、353s gap 为 `seat_auto_invite` 工作期；#600 `sweep` 达最大滑动次数 8 分钟内 4 次；Timer `timers_running:true`，00:00 `notice_0`/`keyword_0` 均 success，22:00/23:00 因停 Timer/暂停缺失；run59-P2-1/P2-2 无样本【未验证】；无 open issue；**最终判定 A（进入修复链）**：P2-A~F（Traceback、E、reinit/命令失败、Timer playlist 失败、sweep 集中复发）；其余 P3 观察/验证项。

---

## 10. 本轮执行过的远端命令清单

- 全部远端操作经 `herdr --machine ushare-play-103 pane list/read/run`；只读注入仅发往 `w1:pA`（仓库 shell）；未触碰 `w1:p1`/`w1:pB`/`w1:p9`/`w1:p5`/`w1:pC`/`w1:p3`/`w1:p6`/`w2:p1`；未执行 ssh/scp/rsync/attach/focus/server stop；未向机器人投递任何命令。完整分组清单见 [run61-health-report.md](./run61-health-report.md) §4。
- 远端 `/tmp` 本轮新增：`run61_snap.sh`、`run61_snap1.out`/`.done`、`run61_probe.sh`、`run61_probe.out`/`.done`、`run61_probe2.sh`、`run61_probe2.out`/`.done`、`run61_probe3.sh`、`run61_probe3.out`/`.done`、`run61_probe4.py`、`run61_probe4.out`/`.done`、`run61_probe5.sh`、`run61_probe5.out`/`.done`、`run61_probe6.py`、`run61_probe6.out`/`.done`、`run61_an.py`、`run61_an.out`/`.done`、`run61_ev.py`、`run61_ev.out`/`.done`、`run61_chat.py`、`run61_chat.out`/`.done`、`run61_appium_body.out`、`run61_appium2.out`；未覆盖/删除历史 `/tmp/run5x_*`。
- 本地只读：`git fetch`、`git log/status/rev-parse/tag`、`git show db32b83`、读取 run60 三份报告与相关源码（`gesture_handler.py`、`message_manager.py`、`soul_handler.py`、`use_cases.py`、`event_manager.py`、`online_drawer_driver.py`、`driver_decorator.py`、`qq_music_handler.py`、`qq_music_ui_driver.py`、`navigation.py` 等）、`date`、`gh auth status`、`gh issue list --repo forchain/UShareIPlay …`（2026-12-20 00:10:08 CST，均 `[]`）。
- 仅新增 `docs/patrol/run61-health-report.md` 与 `docs/patrol/run61-patrol-report.md`；未 `git add`/`commit`/`push`；未触碰 `.commandcode/`；未改任何产品代码/测试/配置/脚本。

---

> 报告结束：run61 判定 **A（进入修复链）**；触发条件②③⑤成立：#600 新发 Traceback（22:40:33 `_perform_swipe`）、3 条新 E（22:45:12 invite StaleObjectException、23:25:03 send_message:157、22:40:33）、2 次 reinit 复发（首次致 `/recommend off` 失败）、`sweep` 8 分钟 4 次；24h 内 #599 21:00 Timer playlist 双试失败。run60-P2-A 无合格样本（唯一 45s 无 message_content run 为 `seat_auto_invite` 工作期）、run60-P2-B 成功路径验证通过（重试/close 失败分支未验证）；run59-P2-1/P2-2 无样本【未验证】；交付文件仅新增 `docs/patrol/run61-health-report.md` 与 `docs/patrol/run61-patrol-report.md`，未改任何产品代码/测试/配置/脚本，未 `git add`/`commit`/`push`。
