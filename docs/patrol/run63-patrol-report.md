# run63 巡检报告（24h 日志复核 + 增量/构建段复核 + 周期性 WARNING 判定 + W1–W4 / P2-A~F / 遗留项复验 + issue 巡检 + 修复链判定）

- 主控 task：`task_a6784c5015ec`；dispatch：`ctx_f65cab050a0e`；run id：`run_a0ff92a9d953`；轮次：run63（2026-12-20 10:0x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-20 10:07:56 CST`**（官方窗口终点）→ 复检健康快照 **`2026-12-20 10:25:47 CST`**（间隔 **17m51s = 1,071s**）→ 追加健康复核 **`10:28:02`**、**`10:32:02`**、**`10:36:49 CST`**（status 至 `10:38:02`）；详见 [run63-health-report.md](./run63-health-report.md) §2。
- 本轮 24h 分析窗口（段 A）：**`12-19 10:07:56 → 12-20 10:07:56 CST`**（86,400s，按日志记录时间戳裁剪）。
- 本轮增量窗口（段 B）：**`12-20 05:21:38 → 10:07:56 CST`**（**17,178s = 4h46m18s**；run62 快照 2 `05:21:38` → 本轮首轮快照）。
- 本轮当前构建段（段 C）：**`12-20 01:40:54 → 10:07:56 CST`**（**30,422s = 8h27m02s**；进程启动 → 首轮快照，首日志 01:41:07），运行构建 = **#601（`a9b5efe6235427bf5a0b5c8e73af45f511f3b70d`，PR #601，tag `v0.351.2`）**，部署节点 `2026-12-20 01:40:54 CST`。**段 B 是段 C 的子集**；C_not_B（01:40:54→05:21:38，13,244s）n=795（D291/I496/C8；W/E/TB=0）。
- **官方统计与复检分开**：官方 A/B/C 统计终点固定为**首轮快照 10:07:56**；`10:07:56→10:25:47` 为复检窗口（T1→T2），`10:25:47→10:28:03`（及 10:36:49 最终复核）为复检后观察。两者均是同一构建 #601 / 同一进程，**不计入官方 A/B/C**，但作为本轮判定与复验证据单列（§2.5/§3.x）。
- 构建分段与文件↔构建映射（按文件首末记录 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 核对）：
  - `UShareIPlay_2026-12-19_15-47-29.log` = **#598**（A 窗口内 `12-19 10:08:11–15:47:29`，n=2033；全文件 n=2937，启动 06:06 在 A 窗口前）。
  - `UShareIPlay_2026-12-19_22-12-29.log` = **#599**（`12-19 15:49:46–22:12:29`，n=2517）。
  - `UShareIPlay_2026-12-20_01-39-00.log` = **#600**（`12-19 22:13:34–12-20 01:39:00`，n=2135）。
  - `UShareIPlay.log` = **#601**（`12-20 01:41:07–10:05:31`，官方 C n=1374；快照 1 raw 1,487 行/135,655 B）。
  - chat：`chat_2026-12-19_15-47-09.log`（#598）、`chat_2026-12-19_22-12-36.log`（#599）、`chat_2026-12-20_01-39-47.log`（#600）、`chat.log`（#601，官方 C 至 10:02:07 n=114）。
  - 旧文件 `UShareIPlay_2026-12-19_06-05-46.log`（#597，mtime 06:05:46 < A 起点 10:07:56）按 mtime 过滤排除（其中 10:07 后无记录）。
- 基线核对：编排者/run62 基线（HEAD `a9b5efe`、tag `v0.351.2`、Appium PID 2880692/2880695、SharePlay PID 3610524/3610552/3610555、adb 双设备、dirty ` M appium.sh`/`?? 200/260/300`）与本轮快照 1 一致；本地 HEAD `efc015e` = `origin/main`（`docs: 归档 run62 巡检报告`），远端 `a9b5efe` 落后 2 个 docs 归档提交属既定行为，未改动远端。
- **关键结论（本轮）**：
  1. **健康/服务：全程无停机、无人工恢复**：进程/Appium/adb 快照 1/2/final 一致；`Application stopped`=0；`logger 设置完成` 恒 2；`timers_running=true`；`party_id_current/target=FM15321640`。但当前构建 **#601 在 09:08–09:14 与 10:14–10:23 发生两次 `driver.request_timeout`→`driver.reinit` 自动恢复链**（见 2）。
  2. **官方 C/B 段出现当前构建首例驱动恢复链（命中 W2/W4）**：**09:08:29 `driver.request_timeout`（`get_page_source` / `read` / `elapsed_s=90.09`）→ 4 次 reinit 尝试（attempt 1 duration 151,820ms、attempt 2 62,187ms、attempt 3 63,186ms 失败；attempt 4 duration 64,238ms 成功于 09:14:12）→ `recovery.reinitialized` retry:true elapsed_s 64.245 → `recovery.retry`**；底层为外部设备 `adb shell getprop ro.build.version.release timed out after 60000ms`（Appium 会话创建 `Error getting device platform version`）。`state.ready` gap **447s（09:06:58→09:14:25，无暂停）**；`ui_lock` 未占用；Timer 09:00 准点（09:00:02）。官方 C main **n=1374，W=0 / E=3 / C=11 / TB=0**；events **48,407 条，WARNING 4 / ERROR 6（NON_INFO=10）**，**全部来自该单次故障**。
  3. **复检窗口（10:07:56→10:25:47）第二起同型超时 + 新 Traceback + 房间重入/重建**：10:17:03 `driver.request_timeout`（`get_current_song_info` / `read` / **`elapsed_s=105.859` > 90s**）→ 10:22:56 `reinit.start` attempt 1（与 timeout 事件相隔 353s 无事件，待查）→ 10:23:06 失败（`reinit.error` 10,224ms；`recovery.failed` `elapsed_s=471.802`）→ 10:23:07 attempt 2 → 10:23:21 ok（13,913ms）；`state.ready` gap **492s（10:14:54→10:23:06，无暂停）**。**新 Traceback（当前构建首见）**：`update_playback_info_cache`（`src/ushareiplay/modules/playback/broadcaster.py:60`）`TypeError: 'NoneType' object does not support item assignment`（10:23:06）；新增 W `send_playing_message:134 Failed to get song info: 'NoneType'...`（10:25:47）。随后 10:23:27–10:23:42 发现首页 → 搜索 FM15321640 返回 `派对关闭了` → `create_party_flow` 重建派对 → 10:23:57 #600 P2-A 标记（missing anchor 32s → 10:23:58 1s 自愈）→ 10:24:00 `Room ID updated: None -> FM15321640`；10:24:01–10:26:26 公告/话题/座位重扫（含 10:26:16 `达到最大滑动次数` W 与 **10:26:19 P2-F 新 marker 首次命中**）；10:26:26 恢复 ready，10:27:09 首次 to-room_owner 礼物样本，10:27:25 首次 `Element went stale before click`（P2-2 新路径）样本；至 10:27:55–10:38:02 持续健康（queue_size 0）。
  4. **周期性 WARNING 判定：无固定间隔/轮询驱动 WARNING/ERROR【已证实】**：官方 B/C W/E 仅为 09:08–09:14 单次设备故障的恢复重试串（attempt_index 2–4 的 `driver.reinit.start` WARNING + 3×`driver.reinit.error`/`recovery.failed` ERROR，间隔约 62–64s 由 60s adbExecTimeout + 2–4s 退避决定，09:14:12 成功即停止）；复检/复检后 W/E 为 10:17–10:27 单次故障与恢复后遗留流程（事件驱动，无固定间隔）；A 段历史 W/E 全部落在 #598/#599/#600，均为用户事件/命令/Timer/历史集中复发，无周期性签名。
  5. **Timer/命令正常**：C 官方 09:00（keyword_9+theme_morning+playlist，09:00:02/03）与 10:00（playlist_10，10:00:00）均准点触发并 `success:true`；整点 02:00–10:00 命令 14 success + 01:42:25 `/seat 3` 业务拒绝 1（silent INFO）；Timer `stopped`=0、`timers_running=true`；W3（整点 Timer 延迟 >2 分钟）**未命中**。
  6. **W1–W4 结论**：W1（`invite_user_to_seat` 90s read timeout）**未复现**（C 无 `Read timed out`、无 invite E；4 次 invite 均 I `已关闭邀请入座弹窗`）；**W2 命中**（09:08:29 `driver.request_timeout` `elapsed_s=90.09`；复检 10:17:03 再次命中 `elapsed_s=105.859`）；W3 **未命中**（整点 02:00–10:00 全部准点）；**W4 命中**（官方 C `state.ready` gap **447s** 无暂停；复检 492s 无暂停）。
  7. **六项 P2（run61 #601）复验**：**官方 C 段新/旧 marker 全 0 → P2-A~F 均未复现/未验证（无触发样本）**；复检/复检后出现单次样本：**P2-F** 新 marker `补漏锚点未找到，保留已派发账本并等待下一轮重建锚点`=1（10:26:19，锚点丢失后保留账本并正常释放锁；同窗口 `达到最大滑动次数`=1 但下一轮恢复）、**#600 P2-A** 标记 `Soul room page missing message_content anchor for 32s ...; attempting recovery`=1 → `Recovered Soul ready page from non-ready state after closing chat window`=1（1s 自愈）；其余 P2-A/B/C/D/E 仍无修复路径样本（【未验证】）。
  8. **run59-P2-1/P2-2 首次生产样本（复检后）**：10:27:09 `Gift received from user '亖卐冇卌' (sent to room_owner 'Joyer')`、`handle_gift_receive` 单次（level L5/cumulative_heat=0）、感谢消息 10:27:14 发送一次（单次样本，跨批/同批去重未压测）；10:27:25 `Element went stale before click` W（skip）→ 10:27:27 重试点击 → 10:27:29 notice 设置成功、无 Traceback（run59-P2-2 新路径样本）。
  9. **issue 巡检**：`forchain` 只读查询（10:07:26、10:36:34 两次）：`open` / `ready-for-agent`（assignee 与不限）/ `open PR` 全部 `[]` → **无 open issue、无 open PR；本轮无纳入开发计划的 issue**。
  10. **修复链判定：A（建议进入修复链）**。触发：W2+W4 命中；当前构建新增 E（`_init_driver`×3、`driver.reinit.error`×3、`recovery.failed`×3）与**新 Traceback（`broadcaster.py:60`）**；复检窗口再次命中原型（get_current_song_info 105.859s + 492s gap）并暴露 `诊断信息误导`；无 open issue。修复范围见 §7.2（`broadcaster.py:51-71` None 保护；`driver_lifecycle.py:97-156` / `driver_decorator.py:24-137` / `container.py:151-156,416-480` 恢复阻塞与超时上界；`network_bridge.py:54-85` 诊断文案；配套单测）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 24h 窗口日志（UShareIPlay） | n=**8059**，D=3599 / I=4236 / **W=79 / E=10** / C=135，`Traceback`=**2** | #598（窗口内）n=2033（W23/E2/C25/TB1）+ #599 n=2517（W27/E1/C33）+ #600 n=2135（W29/E4/C66/TB1）+ #601 n=1374（**W0/E3/C11/TB0**）（§2.1）。 |
| 增量窗口日志（05:21:38→10:07:56） | n=**579**，D=211 / I=362 / **W=0 / E=3** / C=3，`Traceback`=**0** | 首条 05:27:01，末条 10:05:31；3 条 E 为 09:11:01/09:12:04/09:13:08 `_init_driver:467`；段 B 全为 #601（§2.2）。 |
| #601 全段（01:40:54→10:07:56） | n=**1374**，D=502 / I=858 / **W=0 / E=3** / C=11，`Traceback`=**0** | C_not_B n=795（D291/I496/C8；W/E/TB=0）；C 与 B 的 W/E/TB 相同（§2.2）。 |
| 复检窗口 T1→T2（10:07:56→10:25:47） | 主日志 **n=127（D35/I86/W4/E2/C0/TB1）**；events **699（INFO 695/WARNING 2/ERROR 2）** | `party closed`→重建、10:17/10:23 超时恢复链、broadcaster Traceback（§2.5/§3.1）。 |
| 复检后 T2→T3（10:25:47→10:28:03） | 主日志 **n=181（D93/I73/W9/E0/C6/TB0）**；events 728（INFO 724/WARNING 2/ERROR 2，含 T1→T3 全部） | 话题限频/room_info_close W/close_drawer 回退/sweep max swipes/stale click skip（§2.5）。 |
| 巡检窗口内停机（官方 A/B/C） | **无（`Application stopped`=0、无运行期进程重启）** | 快照 1/2/final PIDs/HEAD 未变；`logger 设置完成` A=6（3 次部署启动：#599 15:49:46、#600 22:13:34、#601 01:41:07）、B=0、C=2（1 次启动 01:41:07）；`Application stopped` A/B/C=0。 |
| 驱动重初始化 / 超时事件 | **C/B：request_timeout 1、reinit.start 4/ok 1/error 3、recovery.reinitialized 1/failed 3/retry 1；A 合计：request_timeout 2、reinit.start 7/ok 4/error 3、recovery.reinitialized 4/failed 3/retry 3/no_retry 1** | events `run63_ev2.out` §1–§3；A 另含 #600 三次 reinit（22:39:55、23:10:03、01:07:13；request_timeout 01:07:13）与 #601 的 09:08–09:14 链。复检 T1→T2 另 1 timeout、2 start/1 ok/1 error、1 reinit/1 failed/1 retry（§3.1）。 |
| `state.ready` 间隔 | **C 官方 max 447s（09:06:58→09:14:25，无暂停）、>90s=2（447s + 105s 工作期）、>30s=17；B max 447s；A max 1734s（#600 操作者暂停）、>300s=6、>90s=31** | C n=16089、B n=9012、A n=37888；复检 T1→T2 max 492s（10:14:54→10:23:06，无暂停）+ 145s 工作期（§2.4/§2.5）。 |
| **周期性 WARNING 判定** | **无固定间隔/轮询驱动 W/E【已证实】** | 官方 B/C 的 W/E 仅 09:08–09:14 单次设备故障恢复串；复检/复检后 W/E 为 10:17–10:27 单次故障与恢复后流程，事件驱动；A 段历史 W/E 均 #598/#599/#600 集中复发/事件驱动（§2.3）。 |
| 房间/派对事件 | **自有房 FM15321640 稳定；复检期间 `派对关闭了` → 重建派对后恢复 FM15321640；Timer 运行态** | `room_state.json`=`{"expected_party_id": null}`（mtime 进 10:23:36）；status 快照 1/2/3/10:32/10:38 均 `party_id_current/target=FM15321640`、`timers_running:true`；`Room ID updated: None -> FM15321640`（01:41:07 与 10:24:00）；`reset_party_time 10:23:36`。 |
| Timer 状态 | **true；C 官方整点 02:00–10:00 全部准点触发成功（10 个 Triggering timer / 10 条 `_trigger_timer:141`）；`Timer manager stopped` C=0、A=1（#599 21:31 操作者 `/timer stop`）** | 09:00:02 keyword_9 + theme_morning + playlist；10:00:00 playlist_10；B 7/7 命令 success；C 14/15 success + 1 业务拒绝（§3.2）。 |
| Traceback 趋势 | **A=2（#598 12:02:34、#600 22:40:33 历史）；官方 B/C=0；复检窗口 +1（10:23:06 `broadcaster.py:60` TypeError，当前构建首见）** | §3.7；最终 `Traceback`=1（仅 broadcaster）。 |
| W1–W4 判定 | **W1 未复现；W2 命中；W3 未命中；W4 命中** | §5.1。 |
| 六项 P2（run61 #601）复验 | **官方 C：P2-A~F 新/旧 marker 全 0 → 均未复现/未验证；复检后：P2-F 新 marker=1（10:26:19）、#600 P2-A 标记=1→自愈（10:23:57→58）；P2-A/B/C/D/E 仍无触发样本** | §3.14/§5.2。 |
| run59-P2-1 / run59-P2-2 | **复检后首次生产样本**：10:27:09 礼物（to room_owner，单次处理，cumulative_heat=0，感谢消息一次）；10:27:25 `Element went stale before click` skip → 10:27:27 重试成功（无 TB） | §3.4/§3.14/§5.3。 |
| #600 P2-A / P2-B | **P2-A 复检首次命中：10:23:57 missing anchor 32s → 10:23:58 Recovered（1s 自愈）；P2-B 仍无重试/关闭失败样本** | §3.12/§3.13。 |
| issue 巡检 | **无 open issue、无 open PR（4 条 issue 查询 + 1 条 PR 查询均 `[]`，10:07:26 与 10:36:34 两次）** | §4。 |
| **修复链判定** | **A（建议进入修复链）** | W2+W4 命中；当前构建新增 E 与 1 个新 Traceback（`broadcaster.py:60`）；无 open issue（§7）。 |

---

## 1. 判定规则与口径

- **真问题定义**：同一签名反复出现（周期性/轮询驱动或事故集中复发）= 真问题；孤立、事件驱动、每次自愈的 W 告警可标「观察/可接受」并给出理由；可复现功能缺陷、Traceback 新发/复发、服务行为异常、需修的 open issue 构成修复链触发条件。
- **判定 A 触发条件（任一）**：① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR；② Traceback 增长/当前构建新发 Traceback；③ 可复现功能缺陷；④ 需要修的 open issue（含 ready-for-agent）；⑤ 服务进程健康但行为异常。**本轮按当前构建与 24h 全窗口重新判定，不沿用 run62 结论。**
- **签名归一化**：数字替换为 `N` 在 W/E 上聚类；`Traceback` 计数 = 记录文本（续行合并）出现 `Traceback` 即计 1。Appium `Stacktrace:` / `StaleObjectException` / `StaleElementReferenceException`（非 Python Traceback 记录）不计 Traceback，单独统计并在对应项说明。
- **操作者行为口径**：远端日志中的 `_console_input`、`!stop`、`/info`、`/timer start`、`/keyword`、`/playlist`、`/admin` 等为服务既有交互，不是本轮巡检注入；涉及暂停/resume、Timer、命令的结论作为上下文/诱因（因果标【推断】）。
- **`chat*.log` 时间戳口径**：时间戳是扫描/派发落盘时刻，不是消息实际发送时刻；chat 续行合并后作为同一条（`chat*.log` 的 `]` 后有空格）。
- **停机口径**：相邻记录间隔 >300s 且区间出现 `Application stopped` 与下一次 `logger 设置完成` = 停机；构建切换（#598 06:06:37、#599 15:49:46、#600 22:13:34、#601 01:41:07 启动）为部署重启，不计停机。`!stop` 控制台暂停（进程存活）不计停机但单列。驱动 reinit/会话重建（uiautomator2 PID 变更）不计进程停机。
- **`logger_init`**：日志 `AppHandler logger 设置完成` 行（每次启动 2 行）；>2 行意味着期间进程重启过。
- **窗口边界**：官方 24h / 增量（B）/ 构建段（C）统计终点固定为**首轮快照 10:07:56**；`10:07:56→10:25:47`（T1→T2）为复检窗口，`10:25:47→10:28:03`（T2→T3）及 10:36:49 最终复核为复检后观察，均单列不混入官方统计。
- **段 B 起点**：run62 最后一次快照 `05:21:38`；因 #601 于 01:40:54 启动，B 全在 #601 内；C 从 01:40:54 起，C_not_B = `01:40:54→05:21:38`。
- **guest 回执口径**：`Silent command suppressed screen message: ... 当前处于他人房间...群管理功能已禁用` 为 `[I]` 级拒绝回执；不计入 W/E 签名表。
- **#601 新日志 marker（#601 diff）**：P2-A：`Swipe action rejected by driver`（W）、`运行时已暂停，中止扫描`（I）；P2-B：`点击邀请按钮失败，重新定位后重试一次`（W）、`重试点击邀请按钮失败`（W）、`_toggle` 收起目标无按钮改 DEBUG；P2-C：`cannot find input box entry after one retry`（W）、`runtime paused, message not sent`（I）；P2-D：`switch_to_app` 恢复后重试（events `recovery.retry`）；P2-E：`Opened QQ Music search page via search box`（I）、`Search entry not found on QQ Music home page`（W）；P2-F：`补漏锚点未找到，保留已派发账本并等待下一轮重建锚点: <anchor>`（I）、`normalize_match=True`。
- **#600 新日志 marker**：P2-A：`Soul room page missing message_content anchor ...; attempting recovery`、`Recovered Soul ready page from non-ready ...`、`Non-ready Soul page still missing message_content after recovery...`；P2-B：`点击 ... 后资料卡未出现，重新定位并重试一次`、`点击 ... 后资料卡没有出现`、`[online_drawer] 未能通过 ivClose 关闭在线用户抽屉...`。
- **本轮新增观察 marker（当前构建复检窗口出现）**：`update_playback_info_cache:63` Traceback（`broadcaster.py:60`）、`send_playing_message:134 Failed to get song info: 'NoneType' ...`、`try_enter_existing_party:350 派对关闭了`、`ensure_synced_on_return:1953 Room profile not grounded...`、`wait_for_element_clickable ... close_button_1/room_info_close not found`、`ensure_closed:762 close_drawer did not close room info window`、`_flush_row:904 Failed to update topic...Will retry in N minute(s)`、`sweep:553 达到最大滑动次数`、`click_element_at:151 Element went stale before click; skip this click attempt`（run59-P2-2 新路径）。
- **`LOCK_W_E`/`TB_IN_LOCK` 口径**：按时间顺序追踪 `[ui_lock] acquired:`/`released:` 计数，W/E 记录或含 `Traceback` 的记录落在锁计数 >0 时分别计 `LOCK_W_E` / `TB_IN_LOCK`；`chat_backfill`/`scan` 用 `acquired: chat_backfill` / `released: chat_backfill` / `_scan_missed_history` 计数。

---

## 2. 本轮窗口

### 2.1 24h 窗口 `12-19 10:07:56 → 12-20 10:07:56`（86,400s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay_2026-12-19_15-47-29.log`（#598，窗口内） | 2033 | 953 | 1030 | 23 | 2 | 25 | 1 | 12-19 10:08:11 | 12-19 15:47:29 |
| `UShareIPlay_2026-12-19_22-12-29.log`（#599） | 2517 | 1166 | 1290 | 27 | 1 | 33 | 0 | 12-19 15:49:46 | 12-19 22:12:29 |
| `UShareIPlay_2026-12-20_01-39-00.log`（#600） | 2135 | 978 | 1058 | 29 | 4 | 66 | 1 | 12-19 22:13:34 | 12-20 01:39:00 |
| `UShareIPlay.log`（#601，至快照） | 1374 | 502 | 858 | **0** | **3** | 11 | **0** | 12-20 01:41:07 | 12-20 10:05:31 |
| **TOTAL（主日志）** | **8059** | **3599** | **4236** | **79** | **10** | **135** | **2** | — | — |
| chat（窗口裁剪） | 790 | 0 | 760 | 0 | 0 | 30 | 0 | — | — |

- 按小时（主日志）：

| 时段 | n | D | I | W | E | C | TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12-19 10 | 794 | 392 | 374 | 16 | 1 | 11 | 0 |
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
| 12-20 00 | 684 | 305 | 356 | 5 | 1 | 17 | 0 |
| 12-20 01 | 315 | 112 | 197 | 6 | 0 | 0 | 0 |
| 12-20 02 | 146 | 53 | 92 | 0 | 0 | 1 | 0 |
| 12-20 03 | 204 | 88 | 113 | 0 | 0 | 3 | 0 |
| 12-20 04 | 168 | 61 | 105 | 0 | 0 | 2 | 0 |
| 12-20 05 | 218 | 90 | 123 | 0 | 0 | 5 | 0 |
| 12-20 06 | 106 | 33 | 73 | 0 | 0 | 0 | 0 |
| 12-20 07 | 97 | 33 | 64 | 0 | 0 | 0 | 0 |
| 12-20 08 | 100 | 33 | 67 | 0 | 0 | 0 | 0 |
| 12-20 09 | 116 | 48 | 65 | 0 | **3** | 0 | 0 |
| 12-20 10 | 78 | 33 | 45 | 0 | 0 | 0 | 0 |

- 分构建关键分布：
  - **#598（窗口内 10:08–15:47）**：n=2033（W23/E2/C25/TB1；含 10:15:49 `send_message` E、10:18 话题限频、10:27 礼物历史、12:02:34 stale click Traceback、15:00:19 `play_mode_key drift` 等）。
  - **#599（15:49–22:12）**：n=2517（W27/E1/C33；含 17:22:40 `/admin` E、21:00 playlist 双试失败、21:19 `get_element_text` W×7、21:31 `/timer stop`、19:00 playlist stale、353s/304s ready gap 等）。
  - **#600（22:13–01:39）**：n=2135（W29/E4/C66/TB1；含 22:40:33 `_perform_swipe` TB、22:45:12 invite stale E、23:25:03 send_message:157 E、00:55:12 invite HTTP 90s timeout E、00:58/01:01/01:05 `_toggle 收起` W×3、01:07:13 `driver.request_timeout` + 第 3 次 reinit、01:08:01 sweep、01:08:38 `_read_first_track` stale W、01:18:23/24 title cooldown W×2、22:37–23:34 `!stop` 暂停等）。
  - **#601（01:41–10:05 统计终点）**：n=1374（**W0/E3/C11/TB0**；3 条 E 全部为 09:11:01/09:12:04/09:13:08 `_init_driver:467`；无 W；无 Traceback；events 09:08–09:14 恢复链见 §3.1）。

### 2.2 增量/构建段 `05:21:38 → 10:07:56`（段 B，17,178s）与 `01:40:54 → 10:07:56`（段 C，30,422s）

| 来源/构建 | n | D | I | W | E | C | Traceback | 首条 | 末条 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `UShareIPlay.log`（#601 增量，B） | **579** | 211 | 362 | **0** | **3** | 3 | **0** | 05:27:01 | 10:05:31 |
| `UShareIPlay.log`（#601 全段，C，进程启动起） | **1374** | 502 | 858 | **0** | **3** | 11 | **0** | 01:41:07 | 10:05:31 |
| C_not_B（01:40:54–05:21:38） | 795 | 291 | 496 | 0 | 0 | 8 | 0 | 01:41:07 | 05:21 前 |
| chat.log（B） | 18 | 0 | 18 | 0 | 0 | 0 | 0 | — | — |
| chat.log（C） | 114 | 0 | 114 | 0 | 0 | 0 | 0 | — | — |

- **段 B/C 全部 W/E 明细**：C/B 主日志 **W=0；E=3（同 3 条）**：
  - 09:11:01 `[E]_init_driver:467 - 初始化 Appium Remote Driver 失败:`（续行：`[网络连接诊断] 无法连接到 Appium 服务器 ... Original error: Error getting device platform version. Original error: Error executing adbExec. Original error: 'Command '/home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9...:5555 shell getprop ro.build.version.release' timed out after 60000ms'`）
  - 09:12:04 同签名
  - 09:13:08 同签名
- **段 C/B events**（`artifacts/20261220-014056-7a6c10db/events.jsonl`，至 10:07:56 裁剪）：
  - **C**：total **48,407**（INFO 48,397 / **WARNING 4 / ERROR 6**）；`state.snapshot` 16,091、`state.ready` 16,089、`automation.post_party_create.signal` 16,089、`message.dispatch.suppressed` 30、`message.dispatch.screen` 18（sent_true 18）、`command.received/dispatch/result` 各 15（retry 0）、`queue.drain.start/end` 14/14、`queue.enqueue` 0、`driver.reinit.start` 4 / `ok` 1 / `error` 3、`driver.request_timeout` 1、`recovery.reinitialized` 1 / `failed` 3 / `retry` 1、`driver.init.start/ok` 1/1、`app.start` 1。
  - **B**：total **27,108**（INFO 27,098 / **WARNING 4 / ERROR 6**）；`state.snapshot` 9,013、`state.ready` 9,012、`signal` 9,012、`suppressed` 14、`screen` 10（sent_true 10）、`command.*` 各 7（retry 0）、`queue.drain` 6/6、`reinit.start` 4 / `ok` 1 / `error` 3、`request_timeout` 1、`recovery.reinitialized` 1 / `failed` 3 / `retry` 1；无 `driver.init`/`app.start`（B 起点在启动后）。
  - C/B 的 6 条 ERROR 为 `driver.reinit.error`×3（09:11:01、09:12:04、09:13:08）+ `recovery.failed`×3（同秒）；4 条 WARNING 为 `driver.request_timeout`（09:08:29）+ `driver.reinit.start` attempt_index 2/3/4（09:11:01、09:12:05、09:13:08）。
- **段 C/B 全部 C 级 11 条（C）/ 3 条（B）**：均为用户进出（`update_online_users` C）：02:06:33 星靥★ left；03:30:20 夏白鸽🕊️ entered；03:31:12 夏白鸽🕊️ left；03:56:09 🌬️ entered；04:01:49 莉莎 entered；04:04:38 莉莎 left；05:11:31 芒果冰沙 entered（B 起）；05:12:19 芒果冰沙 left；05:27:06 有病 entered；05:27:51 有病 left；05:29:43 🌬️ left。B 的 3 条为 05:27:06 / 05:27:51 / 05:29:43。
- **段 C/B 命令结果（events）**：
  - **B 7 条全部 `success:true`**（retry 0）：06:00:41 `playlist`、07:00:38 `playlist`、08:00:46 `playlist`、09:00:03 `keyword /keyword run 舒缓`、09:00:14 `theme`、09:00:56 `playlist`、10:00:43 `playlist`（全部 Timer 触发，`silent:true`）。
  - **C 15 条 = 14 success + 1 业务拒绝**：上述 7 条 + 01:42:25 `seat /seat 3` by 不约儿童~𝓨o🐏🐏 → `success:false error=User Macaron has no empty adjacent seat`（既有业务拒绝，silent INFO）；02:00:02 keyword → 02:00:49 playlist；03:00:42 playlist；04:00:02 keyword → 04:00:49 singer；05:00:01 keyword → 05:00:40 playlist。
  - `message.dispatch.screen` B/C 10/10、18/18 均 `sent:true`；`queue.drain` B 6/6、C 14/14；`message.dispatch.suppressed` B 14、C 30 全 INFO。
- **段 C `send_message:206`=18（官方）**：多次 topic/title 通知均 `Entered message (attempt 1)` 且随后 `dispatch_intake Own message skipped, not dispatched`；无 `cannot find input box entry`。
- **段 B 的关键窗口（05:27–05:29）**：05:27:06 有病进入 → `seat_auto_invite:有病` 展开/选独立空桌（推荐 3 号）/翻页/关闭邀请弹窗 05:27:40 → `自动邀请 有病 入座 3 号座位失败: 未在邀请列表中找到 有病`（I）→ chat_backfill 05:27:42–46 → 05:27:51 有病离开；05:29:09–39 `seat_expansion`（visible seat band changed）→ 05:29:43 🌬️ 离开。均为工作期。

### 2.3 周期性 WARNING 判定（重点）

- **官方 B/C：无任何周期性/轮询驱动 W/E【已证实】**。官方 B/C 的 4 条 WARNING + 6 条 ERROR（全部集中于 09:08:29–09:14:12）是**单次外部设备故障**触发的恢复重试串：`driver.request_timeout` 1 次（09:08:29，90.09s）、`driver.reinit.start` attempt 2/3/4（09:11:01/09:12:05/09:13:08，间隔 62–64s）、`driver.reinit.error`+`recovery.failed` 各 3 次；attempt 1（09:08:29→09:11:01）耗时 151.8s（含 quit 90s + adbExec 60s），随后每次约 62–64s（adbExec 60s + 退避 2–4s），09:14:12 attempt 4 成功后**立即停止**，之后至 10:07:56 无 W/E/TB。**不是固定间隔/轮询触发**，而是故障驱动的串行重试；且 #601 官方段无 W main log、无 Traceback。
- **24h（A）W/E 签名全表**（89 条，44 个归一化签名；n≥2 共 11 组，n=1 共 33 组）：

**A 段 n≥2 签名（11 组）**：

| # | 级别 | 签名（归一化） | n | 构建分布 | 时间点（首个→末个） | 判定 |
|---:|---|---|---:|---|---|---|
| 1 | W | `_handle_occupied_seat:N - No occupant for seat N` | 10 | #598,#599,#600 | 11:43:15→00:15:08 | 用户进房/返回 `seat_check:9` 瞬态；事件驱动；自愈。 |
| 2 | W | `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 9 | #598,#599,#600 | 10:18:57→01:08:01 | `chat_backfill` 锚点未找到（#598 2、#599 2、#600 5）；历史集中复发；**#601 官方 0**（复检后 10:26:16 1 次，见 §2.5）。 |
| 3 | W | `react_to_page:N - No events triggered, pressed back to exit unknown page` | 7 | #598,#599,#600 | 10:15:55→23:10:19 | 未知页 press_back；伴随 admin/暂停/reinit；事件驱动。 |
| 4 | W | `get_element_text:N - Error getting element text: ...` | 7 | #599 | 21:19:03→21:19:45 | 单命令 `:pack redeem` 42s 内 burst；Appium stale；命令最终 success 21:19:47。 |
| 5 | W | `_toggle:N - 未找到座位面板按钮，无法切到 '收起' 状态` | 6 | #600 | 22:37:42→01:05:42 | 操作者暂停/auto-invite 超时/失败后座板不在页面；#601 P2-B 已改 DEBUG（官方 C 0）。 |
| 6 | W | `wait_for_element_clickable:N - Clickable element close_button_N:...iv_close not found within N.N seconds` | 4 | #598,#599,#600 | 11:43:39,13:38:00,16:16:23,00:14:06 | admin/seat 弹窗关闭回退等待；随后成功。 |
| 7 | W | `handle:N - Failed to find greet button` | 4 | #598,#600 | 13:38:51,22:44:20,23:25:05,00:15:10 | 用户进入/返回 greet 瞬态；事件驱动。 |
| 8 | E | `_init_driver:N - 初始化 Appium Remote Driver 失败:` | **3** | **#601** | **09:11:01,09:12:04,09:13:08** | **当前构建新增**：外部 Note9 adb getprop 60s 超时→会话创建失败→重试；见 §3.1。 |
| 9 | W | `wait_for_element:N - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within N seconds` | 2 | #599 | 21:00:36,21:01:05 | 单 Timer 命令首试+重试；#601 P2-E 已改路径（C 0）。 |
| 10 | W | `_playlist_enter:N - Failed to query music in playlist` | 2 | #599 | 同上 | 同上。 |
| 11 | W | `execute:N - Playback failed: mode=playlist, query=粤语经典｜偏偏中意广东歌, error=Failed to query music playlist` | 2 | #599 | 同上 | 同上。 |

**A 段 n=1 签名（33 组：7 E + 26 W；摘要）**：

```text
E（7）:
  10:15:49 [E] send_message:N | cannot find input box, might be in chat screen                          (#598 历史)
  12:02:34 [E] click_element_at:N | Error clicking element: Traceback (most recent call last): ...       (#598 Traceback #2；run59-P2-2 修复前历史)
  17:22:40 [E] manage_admin:N | Failed to click user element: Joyer                                       (#599 /admin 1 历史)
  22:40:33 [E] _perform_swipe:N | Error performing swipe: Traceback (most recent call last): ...         (#600 Traceback #1；!stop 暂停中；run61 P2-A 修复前)
  22:45:12 [E] invite_user_to_seat:N | 邀请 锦鲤想點 入座 N 号座位失败: ... StaleObjectException ...       (#600 !stop 暂停后；run61 P2-B 修复前)
  23:25:03 [E] send_message:N | cannot find input box entry, might be in loading                         (#600；run61 P2-C 修复前)
  00:55:12 [E] invite_user_to_seat:N | 邀请 星靥★ 入座 N 号座位失败: HTTPConnectionPool(...): Read timed out. (read timeout=N.N)  (#600 尾段；run62 已记录)
W（26，n=1；按构建）:
  #598: verify_focus_consistency 10:14:36；wait_for_element_clickable input_box 10:15:49；try_enter_existing_party 10:16:04；ensure_synced_on_return 10:16:12；_toggle 展开 10:16:16；
        _classify Update topic too frequently 10:18:34；room_info_close wait×4 10:18:36–41；ensure_closed close_drawer did not close 10:18:41；_flush_row Failed to update topic retry 10:18:41；
        wait_for_element_clickable soul_webview stale 10:20:13；get_playlist_info play_mode_key drift 15:00:19
  #599: get_playlist_info play_mode_key drift 17:00:26；wait_for_element sender_nickname 17:22:40；_log_warning 资料卡没有出现 17:22:40；
        run Failed to play playlist 古典 官方 19:00:43；execute Playback failed 19:00:49；execute Command 'playlist' failed on first attempt 19:00:49；
        execute Command 'playlist' failed on first attempt ... retrying 21:00:36
  #600: sweep 滑动失败，终止 22:40:33；wait_for_element_clickable input_box_entry 23:25:03；_read_first_track stale 01:08:38；
        _classify Update title too frequently 01:18:23；_flush_row Failed to update title ... Will retry in N minute(s) 01:18:24
```

- **结论：无固定间隔/轮询驱动 WARNING/ERROR【已证实】**（B/C W/E 仅 09:08–09:14 故障恢复串；A 段 11 个 n≥2 签名均按用户事件/命令/Timer/chat_backfill 锚点/故障重试驱动，无与时间/轮询绑定的重复；`sweep`/`get_element_text`/`_toggle` 等均为历史集中复发，全部 #598–#600，官方 #601 0）。
- **A 段相对 run62 快照（05:07:52）新滚入的签名**：全部在 #601 09:11–09:13：`_init_driver` E×3（新签名/当前构建新发）与 events 级 `driver.request_timeout`+reinit/recovery 链（见 §3.1）。**官方段无新 W 签名**。
- **复检/复检后新签名**（§2.5）：`update_playback_info_cache` Traceback（新）、`send_playing_message Failed to get song info: 'NoneType'...`（新）、`try_enter_existing_party 派对关闭了`（新）、`Element went stale before click`（run59-P2-2 新路径）、`補漏锚点未找到`（P2-F 新路径）；其余为旧签名（`ensure_synced_on_return`、`react_to_page` missing anchor、`room_info_close`/`close_button_1` waits、`close_drawer did not close`、`Update topic too frequently`、`达到最大滑动次数`、`_handle_occupied_seat`）。

### 2.4 停机时间线、暂停、可用性与 `state.ready`

- **非计划进程停机：24h/增量/当前构建均无**（`Application stopped`=0、无运行期进程重启；快照 1/2/final PIDs 未变）。`logger 设置完成`：A=6（=3 个进程启动：#599 15:49:46、#600 22:13:34、#601 01:41:07，各 2 行）；B=0；C=2（#601 启动一次）。
- **控制台暂停（操作者 `!stop`）**：A `paused: True`=4（全 #600：22:37:26–22:39:55 149s；22:40:28–22:41:35 67s；22:45:08–23:10:03 1495s；23:33:44–23:34:30 46s；合计约 1757s）；`toggle_paused` A=8；`Timer manager paused/resumed` A=4/4；**B/C=0**（#601 全程无暂停）。
- **操作者 `/timer stop`**：#599 21:31:05 `Timer manager stopped`（A=1，C/B=0；不跨进程持久化，#600 22:13:34 / #601 01:41:07 均重新 `Timer manager started`）。
- **驱动重初始化/超时**：
  - **C/B（官方）**：events `driver.request_timeout` 1（09:08:29）、`driver.reinit.start` 4 / `ok` 1 / `error` 3、`recovery.reinitialized` 1 / `failed` 3 / `retry` 1（全部 09:08–09:14）；主日志 `_init_driver` E×3、`_on_driver_reinit` I×1（09:14:12）。
  - **A（24h）**：`driver.reinit.start` 7 / `ok` 4 / `error` 3；`driver.request_timeout` 2（#600 01:07:13；#601 09:08:29）；`recovery.reinitialized` 4 / `failed` 3 / `retry` 3 / `no_retry` 1；#600 三次 reinit 为 22:39:55（switch_to_app/write，ok 19,288ms，no_retry）、23:10:03（get_page_source/read，ok 12,546ms，retry）、01:07:13（wait_for_element_clickable/read，90.091s，ok 32,501ms，retry）。#598/#599 段 reinit=0。
  - **复检 T1→T2**：events `driver.request_timeout` 1（10:17:03 get_current_song_info read 105.859s）、reinit.start 2/ok 1/error 1、recovery.reinitialized 1/failed 1/retry 1；主日志 `_init_driver` E×1（10:23:06）、`_on_driver_reinit` I×1（10:23:21）。详见 §3.1。
- **`state.ready` 间隔（events）**：

| 范围 | n | first | last | max gap | >30s | >90s | >300s |
|---|---:|---|---|---:|---:|---:|---:|
| A（24h） | 37,888 | 12-19 10:07:57 | 12-20 10:07:56 | **1734s** | 123 | 31 | 6 |
| A/#598（窗口内） | 9,633 | 12-19 10:07:57 | 12-19 15:49:18 | 380s | 30 | 5 | 1 |
| A/#599 | 8,341 | 12-19 15:50:50 | 12-19 22:13:08 | 353s | 38 | 13 | 2 |
| A/#600 | 3,825 | 12-19 22:15:30 | 12-20 01:40:27 | **1734s** | 35 | 8 | 2 |
| A/#601（官方 C） | 16,089 | 12-20 01:42:06 | 12-20 10:07:56 | **447s** | 17 | 2 | 1 |
| B（05:21:38→10:07:56） | 9,012 | 05:21:38 | 10:07:56 | **447s** | 8 | 1 | 1 |
| C（#601 全段） | 16,089 | 01:42:06 | 10:07:56 | **447s** | 17 | 2 | 1 |

  - A 总计 >90s=31：分 build 5+13+8+2=28，加上跨部署边界 3 段（#598→#599 15:49:18→15:50:50 92s；#599→#600 22:13:08→22:15:30 142s；#600→#601 01:40:27→01:42:06 99s）；A >300s=6：380s(#598)、353s/304s(#599)、1734s/888s(#600)、447s(#601)。
  - **C/B 官方 `state.ready` >90s 全列表（2 段）**：

| 起 → 止 | gap | 归类 |
|---|---:|---|
| 12-20 04:00:04 → 04:01:49 | **105s** | Timer `keyword_4` `/keyword run Lofi` → `:singer Lofi Girl` → QQ 搜索/播放 → topic 更新 → 莉莎进房 → chat_backfill → title 更新；**工作期**（run62 已归因，本轮复现同类）。 |
| 12-20 09:06:58 → 09:14:25 | **447s** | **非工作期（驱动读阻塞）**：09:08:29 `driver.request_timeout` get_page_source 90.09s → reinit attempt 1–3 失败（151,820/62,187/63,186ms）→ attempt 4 成功 09:14:12；期间无 `state.snapshot`/`state.ready`（gap 内仅 14 条 driver/recovery 事件）；无暂停；ui_lock 未占用；Timer 09:00:02 已在故障前触发成功。见 §3.1。 |

  - **C/B 官方 `state.ready` >30s 全列表（17 段；B 为其 05:21:38 后 8 段）**：

| 起 → 止 | gap | 归类（主日志证据） |
|---|---:|---|
| 02:00:03 → 02:01:07 | 64s | Timer `keyword_2` → playlist（02:00:05–49 播放）→ topic 更新 02:00:51–02:01:00 → chat_backfill；工作期。 |
| 02:05:45 → 02:06:25 | 40s | `seat_expansion` 展开重扫（visible seat band changed）；工作期。 |
| 03:00:00 → 03:01:03 | 63s | Timer `keyword_3` `/playlist 官方 纯音乐`（03:00:42 播放）→ topic/title；工作期。 |
| 03:30:20 → 03:31:07 | 47s | 夏白鸽🕊️ 进房 → `seat_auto_invite`（I：未在邀请列表中找到；弹窗关闭 03:31:01）→ chat_backfill；工作期。 |
| 03:56:09 → 03:57:30 | 81s | 🌬️ 进房 → `seat_auto_invite`（I：已在座；弹窗关闭 03:56:46）→ chat_backfill×2；工作期。 |
| 04:00:04 → 04:01:49 | **105s** | 同上表；Timer keyword_4/singer + 莉莎进房 + topic/title；工作期。 |
| 04:03:55 → 04:04:31 | 36s | `seat_expansion` 展开重扫（Seat change with unknown destination）；莉莎离开；工作期。 |
| 05:00:02 → 05:00:52 | 50s | Timer `keyword_5` → playlist（05:00:40）→ topic/title；工作期。 |
| **05:11:31 → 05:12:14** | 43s | 芒果冰沙进房 → chat_backfill（自身标题通知补漏，05:12:10–14）→ refresh（05:12:19 离开）；工作期。 |
| 05:27:06 → 05:27:46 | 40s | 有病进房 → `seat_auto_invite:有病`（选独立桌/关闭弹窗 05:27:40，I：未在邀请列表中找到）→ chat_backfill；工作期。 |
| 05:29:07 → 05:29:43 | 36s | visible seat band changed → `seat_expansion` 重扫（05:29:09–39）→ 🌬️ 离开（05:29:43）；工作期。 |
| 06:00:01 → 06:00:53 | 52s | Timer `playlist_6` `/playlist 官方 纯音乐`；工作期。 |
| 07:00:01 → 07:00:49 | 48s | Timer `playlist_7` `/playlist 官方 微醺咖啡厅`；工作期。 |
| 08:00:01 → 08:00:57 | 56s | Timer `playlist_8` `/playlist Jazz 官方`；工作期。 |
| 09:00:02 → 09:00:57 | 55s | Timer `keyword_9` `/keyword run 舒缓` + `theme_morning` `/theme 听歌` + playlist；工作期。 |
| **09:06:58 → 09:14:25** | **447s** | 同上表；驱动读超时+reinit→自愈；非工作期。 |
| 10:00:00 → 10:00:55 | 55s | Timer `playlist_10` `/playlist 官方 R&B`（10:00:43 结果 success）；工作期。 |

  - C/B `state.snapshot` 锚点：C 16,091 条 = 双锚点 16,089 + `['input_box']` 1 + `[]` 1；**no-message_content 连续 run（≥2 连拍）= 0**；B 9,013 条 = 双锚点 9,012 + `[]` 1；runs≥2=0。A 38,475 条 = 双锚点 37,888 + `['input_box_entry']` 561 + `[]` 25 + `['input_box']` 1；runs≥2=11（全在 #598–#600 历史；无 #601）。
  - **主日志记录间隔 >300s**：A count=29，最大 **2733s（09:14:27→10:00:00）**；其次 1490s（22:45:13→23:10:03 操作者 `!stop` 暂停）；B/C count=13/18，最大同为 2733s（09:14:27→10:00:00）——该时段主日志无 UI 动作/无换歌记录，但 `state.ready` 连续、无驱动事件（属空闲静默，不是停机），随后 10:00 Timer 正常触发；其次 518s（06:49:11→06:57:49）为夜间空闲无活动。
- **可用性核算**：24h 进程可用性 **100.00%**（86,400s 无停机；`Application stopped`=0；3 次 `logger 设置完成` 为部署启动）；含操作者暂停约 1757s（A）按主动暂停未运行约 **97.97%**。段 C（30,422s）进程可用性 **100.00%**（无停机/无重启/无暂停）；但有 **1 段 447s 非工作期 `state.ready` 空窗（驱动读超时/恢复）**，影响为 09:00 之后至 09:14 的状态循环与队列标题更新（09:00:55 排队「9 分钟后」的标题更新实际 09:14:17 才执行，延迟约 4 分钟）；无 Timer 整点丢失。

### 2.5 复检窗口（T1→T2：`10:07:56 → 10:25:47`，1,071s；及 T2→T3 `10:25:47 → 10:28:03`、最终 10:36:49）

- **T1→T2（复检窗口）**：
  - 主日志：**n=127（D35/I86/W4/E2/C0/TB1）**。
  - events（#601 run）：**699 条（INFO 695 / WARNING 2 / ERROR 2，NON_INFO=4）**；`state.snapshot` 227、`state.ready` 224、`signal` 225；`driver.request_timeout` 1（10:17:03）、`driver.reinit.start` 2、`ok` 1、`error` 1、`recovery.reinitialized` 1、`failed` 1、`retry` 1；`command.received/result` 各 2（均 success）；`queue.drain` 2/2；`message.dispatch.suppressed` 4；`automation.post_party_create.fired` 1。
  - 主日志 W4/E2/TB1 明细：
    - `10:23:06 [E]_init_driver:467 - 初始化 Appium Remote Driver 失败:`（attempt 1；续行同前 adbExec 错误）
    - `10:23:06 [E]update_playback_info_cache:63 - Error updating playback info cache: Traceback (most recent call last):` → `broadcaster.py:60 info['state']=None` → `TypeError: 'NoneType' object does not support item assignment`（**新 Traceback**）
    - `10:23:33 [W]try_enter_existing_party:350 - 派对关闭了`
    - `10:23:39 [W]ensure_synced_on_return:1953 - Room profile not grounded, will retry on next return: Room title element or text not found`
    - `10:23:57 [W]react_to_page:584 - Soul room page missing message_content anchor for 32s (anchors=['input_box_entry']); attempting recovery`（#600 P2-A 标记）
    - `10:25:47 [W]send_playing_message:134 - Failed to get song info: 'NoneType' object does not support item assignment`（broadcaster 缓存错误后续 W）
  - 关键状态事件：10:14:54 最后 `state.ready`/`snapshot`；10:17:03 `driver.request_timeout` `get_current_song_info` read elapsed_s=105.859；10:22:56 `driver.reinit.start` attempt 1；10:23:06 `reinit.error` 10,224ms + `recovery.failed`（original error HTTP read timeout 90.0；blocked_s 105.859、elapsed_s 471.802）；10:23:06 `state.ready` 重现；10:23:07 attempt 2（get_page_source）→ 10:23:21 `reinit.ok` 13,913ms + `recovery.reinitialized`（retry:true，elapsed_s 13.937）+ `recovery.retry`；10:23:15 uiautomator2 PID `3732494`；10:23:57–10:24:00 重入/创建派对、owner 上座、`Room ID updated: None -> FM15321640`；10:23:57 `automation.post_party_create.fired` [`/keyword run 旋律`]；10:23:58 `Recovered Soul ready page from non-ready`；10:23:59 keyword success；10:24:39 playlist success。
  - `state.ready` gap（T1→T2 起算）：**492s（10:14:54→10:23:06，无暂停）**、55s（10:23:06→10:24:01）、**145s（10:24:01→10:26:26，工作期）**。
- **T2→T3（10:25:47→10:28:03）**：主日志 **n=181（D93/I73/W9/E0/C6/TB0）**；W9：
  - 10:25:53 `Update topic too frequently, hide edit topic dialog`；10:25:56/57 `room_info_close` 2s/1s 等待；10:25:59/10:26:00 `close_button_1` 2s/1s 等待；10:26:00 `ensure_closed:762 close_drawer did not close room info window, falling back to press_back`；10:26:01 `_flush_row:904 Failed to update topic: update topic too frequently. Will retry in 5 minute(s).`；10:26:16 `sweep:553 达到最大滑动次数，未找到目标元素:message_content`；10:27:25 `click_element_at:151 Element went stale before click; skip this click attempt`。
  - 10:26:04–19 `chat_backfill`：10:26:16 sweep max swipes → 10:26:19 `[I]_scan_missed_history:666 补漏锚点未找到，保留已派发账本并等待下一轮重建锚点: souler[Joyer]说：标题已更新为: R&B` → 同时 `ui_lock released: chat_backfill`；10:26:26 `state.ready` 恢复；10:26:59 `/timer start`×2 success（「功能已经在运行中」）。
  - 10:27:09 礼物样本（see §3.4）；10:27:25 stale skip → 10:27:27 重试点击 → 10:27:29 `成功设置notice`、`Successfully closed room info window`；10:27:55 status `queue_size:0`。
- **最终复核（10:28:02–10:36:49；status 至 10:38:02）**：healthy；10:29:05 标题「时光乐匣」成功、10:31:12/30 话题「刻在心底的旋律」成功；10:32:03 last ready；10:34:49/10:37:08 `No occupant for seat 10` W、10:35:16/10:35:29/10:37:27 `close_button_1` 1.5s W（瞬态）；main 2,080 行，chat 229 行；`stop=0 logger=2 tb=1 reinit=2 initfail=4`；status 10:38:02 `InChatReady`、anchors 两、`ui_lock: unlocked`、`queue_size:0`、`timers_running:true`、party FM15321640。

---

## 3. 分项分析

### 3.1 `driver.reinit` / `driver.request_timeout` 复发（含两次事故与根因）

- **事故一（官方 C，09:08:29–09:14:12；命中 W2/W4）**：
  - 09:08:29 events `WARNING driver.request_timeout {"method":"get_page_source","op":"read","elapsed_s":90.09}`；同秒 `driver.reinit.start` `{"trigger_method":"get_page_source","op":"read","blocked_seconds":90.09,"attempt_index":1}`（INFO）。
  - 09:11:01 `ERROR driver.reinit.error` attempt 1 `duration_ms:151820`，error=`Message: An unknown server-side error occurred while processing the command. Original error: Error getting device platform version. Original error: Error executing adbExec. Original error: 'Command '/home/tony/Android/Sdk/platform-tools/adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release' timed out after 60000ms'...`；同秒 `ERROR recovery.failed`（`error="HTTPConnectionPool(host='192.168.8.103', port=4723): Read timed out. (read timeout=90.0)"`, blocked_s 90.09, elapsed_s 241.912）；同秒 attempt 2 `driver.reinit.start`（WARNING；blocked_seconds 0.019、attempt_index 2）。
  - 09:12:04 attempt 2 `driver.reinit.error`（`duration_ms:62187`，同 adbExec 错误）+ `recovery.failed`（NoSuchDriverError "A session is either terminated or not started"）；09:12:05 attempt 3 `driver.reinit.start`（WARNING）；09:13:08 attempt 3 `driver.reinit.error`（`duration_ms:63186`）+ `recovery.failed`（NoSuchDriverError）+ attempt 4 `driver.reinit.start`（WARNING，attempt_index 4）。
  - 09:14:12 `driver.reinit.ok`（attempt 4，`duration_ms:64238`）+ `recovery.reinitialized {"method":"get_page_source","op":"read","retry":true,"blocked_s":0.005,"elapsed_s":64.245}` + `recovery.retry`；主日志 09:14:12 `_on_driver_reinit:504 Driver reinitialized and propagated to subscribers`；uiautomator2 PID `3716190` 于 09:14:06 启动；09:14:15 起正常操作；09:14:25 `state.ready` 恢复。
  - 主日志 E：09:11:01/09:12:04/09:13:08 `_init_driver:467`（附 `[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723)` 文案，显著误导：Appium 服务 200、PID 未变）；`state.snapshot`/`state.ready` 在 09:06:58→09:14:25 完全停止（gap 内仅 14 条 driver/recovery 事件）；`ui_lock` 在 09:00:56 已释放且故障期间未占用（LOCK_W_E=0）；Timer 09:00:02 已在故障前成功。
  - 根因：外部设备/ADB 链路 `getprop ro.build.version.release` 60,000ms 超时导致 Appium 会话创建失败；Appium 服务本身健康（PID 2880692/2880695 未变、HTTP 200/ready、adb 后续 `device`）。代码侧放大因素：attempt 1 额外耗时约 90s（对已超时 driver 调 `quit()` 再次触发 HTTP 读超时）+ 每次创建会话等待 adbExec 60s；退避仅 `1.0s × attempt_index`；`driver_decorator` 每次失败返回 None 后由状态循环下一次迭代再次触发 reinit，产生 attempt 2–4 与 3×ERROR。
- **事故二（复检 T1→T2，10:17:03–10:23:21；命中 W2/W4 再次）**：
  - 10:14:54 最后 `state.ready`；10:17:03 events `WARNING driver.request_timeout {"method":"get_current_song_info","op":"read","elapsed_s":105.859}`（**超过 `config.yaml:719 http_timeout: 90`**）。
  - 10:22:56 `INFO driver.reinit.start {"trigger_method":"get_current_song_info","op":"read","blocked_seconds":105.859,"attempt_index":1}`（**与 timeout 事件间隔 353s，期间无事件/主日志记录**——待修复 worker 排查）；10:23:06 `ERROR driver.reinit.error` attempt 1 `duration_ms:10224`；同秒 `ERROR recovery.failed`（original error HTTP read timeout 90.0，blocked_s 105.859，elapsed_s 471.802）。
  - 10:23:06 主日志 `[E]_init_driver:467` + `[E]update_playback_info_cache:63` Traceback（`broadcaster.py:60`）；`state.snapshot/ready` 10:23:06 重现（gap 492s 结束）。
  - 10:23:07 `WARNING driver.reinit.start{"trigger_method":"get_page_source","op":"read","blocked_seconds":0.023,"attempt_index":2}` → 10:23:21 `driver.reinit.ok`（`duration_ms:13913`）+ `recovery.reinitialized retry:true elapsed_s 13.937` + `recovery.retry`；uiautomator2 PID `3732494`（10:23:15）。
  - 失败/无上限检查：`recovery.failed`=1、`driver.reinit.error`=1（本事故）；`recovery.retry_failed`=0；无 `recovery.no_retry`。
  - 后续：10:23:27–10:23:42 发现首页→搜索 FM15321640 返回 `派对关闭了`→重建派对→`Room ID updated: None -> FM15321640` 10:24:00；10:23:57 #600 P2-A 自愈；10:26:26 状态完全恢复（详见 §2.5/§3.8）。
- **`#598` 有界超时/退避复验**：`driver.request_timeout` 已有 2 次生产样本（#600 01:07:13 90.091s；#601 09:08:29 90.09s；另复检 10:17:03 105.859s）。**10 分钟内重复 reinit 的线性退避 WARNING 有生产样本（attempt_index 2/3/4 WARNING；09:11/12/13）**，但退避仅 2–4s，相对 60s adbExec 可忽略；且复检事故的 `10:17:03→10:22:56` 353s 间隔异常，linear backoff/单飞行为需复核。`config.yaml:719 http_timeout: 90`、`config.local.yaml` 无覆盖仍成立。
- **判定**：**【已证实】当前构建 C 与复检各发生 1 次驱动超时/reinit 链（W2/W4 命中）；【已证实】ctx 字段齐全、bounded（90.09s/105.859s）存在但有 >90s 越界与首次 attempt 151.8s 放大；【已证实】ERROR 事件与 `_init_driver` E 为当前构建新增；【待查】10:17:03→10:22:56 的 353s 空档。**

### 3.2 Timer 复核

- **当前 Timer = 运行态（true）**：快照 1/2/3/10:32/10:38 status `timers_running: true`；#601 01:41:07 `Loaded 33 timers from database` / `Loaded 33 timers on startup` / `Timer manager started`；C 官方 `Timer manager stopped`=0、`Timer manager paused/resumed`=0（无 `!stop`）；`Triggering timer`=10 / `_trigger_timer:141`=10；A `Timer manager stopped`=1（#599 21:31:05 操作者 `/timer stop`）、paused/resumed 4/4（#600 `!stop`）、started 3（#599/#600/#601；#598 启动在 A 窗口前）。
- **C 官方整点（01:41–10:00）**：

| 整点 | 触发 | 触发时间 | 命令链 | 结果 |
|---|---|---|---|---|
| 02:00 | `keyword_2` | 02:00:01 | `/keyword run 助眠` → `/playlist 高效专注提效凝神专用BGM` | keyword success 02:00:02；playlist success 02:00:49（`Playback started`）；topic `提效凝神专用BGM` 02:00:57/58；title `高效专注` 02:02:08/10；`play_mode_key updated unknown -> random (reason=playlist_ui_self_heal)` 02:00:31 自愈。 |
| 03:00 | `keyword_3` | 03:00:00 | `/playlist 官方 纯音乐` | success 03:00:42；topic `舒缓治愈心灵的音乐` 03:00:54/56；title `纯音乐` 03:02:09/11；`_read_playlist_item:100 Failed to find singer in playlist` I（正常）。 |
| 04:00 | `keyword_4` | 04:00:01 | `/keyword run Lofi` → `:singer Lofi Girl` | keyword success 04:00:02；singer success 04:00:49；topic `Endless` 04:01:40/41；title `Lofi Girl` 04:02:49/50。 |
| 05:00 | `keyword_5` | 05:00:00 | `/keyword run 助眠` → `/playlist 高效专注提效凝神专用BGM` | keyword success 05:00:01；playlist success 05:00:40；topic 05:00:48/49；title `高效专注` 05:01:56/57。 |
| 06:00 | `playlist_6` | 06:00:01 | `/playlist 官方 纯音乐` | success 06:00:41。 |
| 07:00 | `playlist_7` | 07:00:01 | `/playlist 官方 微醺咖啡厅` | success 07:00:38。 |
| 08:00 | `playlist_8` | 08:00:01 | `/playlist Jazz 官方` | success 08:00:46。 |
| 09:00 | `keyword_9` + `theme_morning` | **09:00:02**（准点） | `/keyword run 舒缓` + `/theme 听歌` → playlist | keyword success 09:00:03；theme success 09:00:14；title `Jazz` 09:00:13；playlist success 09:00:56（`Playback started`）；topic `情绪轻轻散开` 09:01:20–26。故障发生在 09:08:29 之后，09:00 整点未受影响。 |
| 10:00 | `playlist_10` | **10:00:00**（准点） | `/playlist 官方 R&B` | success 10:00:43；topic `尽享丝滑时刻` 10:00:51/52；title 10:01:57–10:02:02 `R&B` 成功。 |

  - 成功率：**C 官方 10 个 Triggering timer 全部触发；15 条命令结果 14 success + 1 `/seat 3` 业务拒绝；无 Timer 延迟 >2 分钟（W3 未命中）**。
  - `Timer manager stopped` C=0、paused/resumed=0；`timers_running=true` 全程。
- **复检后**：10:26:27/10:26:59 操作者 `/timer start` 两次均 `success:true`（「功能已经在运行中」），`Timer manager started` 无新增（恒 1）；无整点遗漏（10:00 后下一整点 11:00 不在本轮窗口）。
- **结论**：Timer 运行态稳定；**W3 未命中**；故障期间 09:08–09:14 未跨整点，无整点丢失；队列标题更新延迟见 §2.4。

### 3.3 #592/#593 复核（锁平衡）

- **C 官方**：`ui_lock acquire=45 / release=45`；`chat_backfill acquire=7 / release=7`；`_scan_missed_history`=7；`Chat window closed successfully`=6（另 1 次由 click outside 等路径关闭）；`LOCK_W_E`=**0**；`TB_IN_LOCK`=**0**。
- **B**：ui_lock 13/13；cbf 1/1；scan 1；LOCK_W_E 0；TB_IN_LOCK 0；C_not_B 32/32。
- **A**：ui_lock 438/438；cbf 129/129；scan 128；LOCK_W_E 58；TB_IN_LOCK 1（全部历史 #598–#600 背景；当前构建 0）。
- **复检窗口**：故障 10:17–10:23 期间无锁占用（LOCK_W_E=0），`chat_backfill` 10:26:04 acquire → 10:26:19 release 平衡；10:27:09 `chat_backfill` release、`refresh_online_users` acquire/release 平衡；10:26+ `ui_lock` 均正常释放（最终 status `unlocked`）。
- **结论**：锁平衡、无泄漏、无回退证据；脚本化真机 AC-E2E 仍未做。

### 3.4 #589 复核（房主礼物/热力去重）+ run59-P2-1 复验

- **官方 C/B**：`Gift received from user`=0、`Heat contribution received`=0、`handle_gift_receive`=0、`notify_gift_receive`=0、`cumulative_heat`=0；chat 无礼物行。
- **A 段**：`Gift received from user`=2、`Heat contribution received`=2、`handle_gift_receive`=8、`cumulative_heat`=4，均为 #598 10:27 历史（修复前；run62 已记录）；chat A 礼物相关行 30。
- **复检后首次样本（当前构建）**：**10:27:09** `dispatch_intake:419 - Gift received from user '亖卐冇卌' (sent to room_owner 'Joyer')`；同秒 `handle_gift_receive:494 - User '亖卐冇卌' status after gift/heat processing: level=L5, cumulative_heat=0`；`handle_gift_receive:501 - Enqueued thank-you message '@亖卐冇卌 谢谢' to MessageQueue`；10:27:14 `send_message:206 Entered message (attempt 1): @亖卐冇卌 谢谢` → 10:27:15 `Own message skipped`。chat 10:27:09 `[C]souler[亖卐冇卌]送给Joyer`、10:27:15 `souler[Joyer]说：@亖卐冇卌 谢谢` 各 1 次。
- **结论**：**首次 to-room_owner 礼物样本出现**（单次礼物、单次处理、cumulative_heat=0、感谢消息一次）；**同款跨批/同批去重（AC-SAME）未压测** → run59-P2-1 验证为**单次通过/去重边界未验证**；无重复回声/无回退证据。

### 3.5 #587 复核（`:next` 正序）

- **C 官方/B**：无 `正在添加`/`Clicked next button`/`Next Queue` 样本（0/0/0）。
- **A**：`正在添加`=2、`Clicked next button`=1、`Next Queue`=2（#598 历史正向样本；run62 为 4/2/4，部分滚出窗口）。
- **结论**：无回退证据；C/B 0 新样本；A 为历史正向样本，**`:next` 复验维持【未验证】**。

### 3.6 P4 / `play_mode_key` / D 级项与其他回归

- **P4 / AC-PROD**：`Playback rejected` A/B/C=0；`Playback started` A=25、B=5、C=9（C 为 02:00/03:00/04:00/05:00/06:00/07:00/08:00/09:00/10:00）；`Playback failed` A=3（#599 19:00:49、21:00:36、21:01:05 历史）/B0/C0；`retrying (` A=2/B0/C0。
- **`play_mode_key`**：`play_mode_key drift` A=2（#598 15:00:19、#599 17:00:26，均同秒自愈）/B0/C0；`play_mode_key updated` A=5（含 02:00:31 C 的 `unknown -> random (reason=playlist_ui_self_heal)` 自愈）/B1/C1；C 无 drift。保持观察。
- **D 级项**：`Online users count mismatch` A=23（D）+ `still mismatched` A=5，B/C=0；`room_name_in_dialog` A=33/B=6/C=11（D，全 title 更新流程；含复检 title 更新）；均保持 D 级，无升级/回退证据。
- **guest 回执**：`Silent command suppressed screen message` A=152（全 I）、B=14、C=30（全 I）；不计入 W/E。
- **其他关键计数（C 官方）**：`close_profile_card` A=5/B0/C0；`expand_and_find_desks` A=1（#600 23:28:21 I 正常恢复）/B0/C0；`Failed to open party settings panel` 0；`party_setting_title`/`party_setting_button` 本轮未单列计数（run62 C 为 2/1 启动相关 D 级）；`send_message:157/174/161/206/199`：A 1/1/0/8/39；C 官方 `Entered message`=18、`Own message skipped`=20，无 E；`cannot find input box` 0；`invite_user_to_seat` C=4 all I `已关闭邀请入座弹窗`（03:31:01、03:56:46、05:12:08、05:27:40）；`StaleObjectException` C=0；`StaleElementReferenceException` C=0；`_perform_swipe`/`Error performing swipe` C=0；`Failed to find greet button` C=0；`No occupant for seat` C=0；`react_to_page` W C=0（复检 10:23:57 有 missing anchor W，是 #600 P2-A marker，不是 `No events triggered`）；`_toggle` W C=0（`_toggle` no-button DEBUG 0）；`get_element_text` W C=0；`正在添加` C=0；`Gift...` C=0；`AlreadyRoomAdmin`/`你已经是管理员` C=0；`seat_invite` C=0；#596 markers C=0（all 9 markers 0）。
- **命令结果统计**：A `command.result`=86，success 78 / fail 8（fail 为 `/seat` 业务拒绝与历史 `/admin`、playlist、recommend 等；B/C 明细见 §2.2）；B 7（全 success，retry 0）；C 15（14 success + 1 seat 业务拒绝，retry 0）；`message.dispatch.screen` A=88（sent_true 85）、B=10（全 true）、C=18（全 true）；`queue.drain` A=70/70、B=6/6、C=14/14；`queue.enqueue` A=4（#600 启动期）、B/C=0。
- **Traceback / A 其它统计**：见 §3.7/§2.1。

### 3.7 Traceback 明细（A=2、B/C=0、复检 +1）

| # | 时间 | 构建 | 位置 | 摘要 | 本轮判定 |
|---:|---|---|---|---|---|
| 1 | 12-19 12:02:34 | #598 | `gesture_handler.py:127 click_element_at` | `StaleElementReferenceException: By.id ... webview_soul` | run59-P2-2 修复前历史；A 段滚入；B/C 0；复检 10:27:25 `Element went stale before click` skip 无 TB（新路径阳性）。 |
| 2 | 12-19 22:40:33 | #600 | `gesture_handler.py:291 _perform_swipe` | `InvalidElementStateException: Unable to perform W3C actions` | run61 P2-A 修复前历史；`!stop` 暂停中；B/C 0。 |
| **3** | **12-20 10:23:06（复检窗口）** | **#601** | **`modules/playback/broadcaster.py:60 update_playback_info_cache`** | **`TypeError: 'NoneType' object does not support item assignment`（`info['state'] = None` 当 `get_playback_info()` 返回 None；`get_current_song_info` 恢复失败返回 None）** | **当前构建新发 Traceback（必修）；随后 10:25:47 `[W]send_playing_message:134 Failed to get song info: 'NoneType' object does not support item assignment`；10:27:09 恢复后播放信息正常。** |

- `Traceback` 计数：A=2、官方 B/C=0；复检窗口 +1（当前构建首见）；最终 `Traceback`=1（仅 #3）。**当前构建有客新发 Traceback → 修复链触发条件②成立。**

### 3.8 时间线（#601 官方 C 与复检/复检后）

- **C 官方（01:40:54→10:07:56）关键段**：
  - 01:40:54–01:42:25 启动：`app.start` 01:40:56、`driver.init.ok` 01:41:04、`logger 设置完成`×2 / `Loaded 33 timers` / `Timer manager started` / `Room ID updated: None -> FM15321640` / `Room verified` 01:41:07；01:41:09–01:41:51 初始 seat_expansion；01:42:06 首个 `state.ready`（双锚点）；01:42:07 `/seat 3` → 01:42:25 业务拒绝（silent INFO）。
  - 02:00–02:06 Timer + title/topic；02:05:45–02:06:25 seat_expansion；02:06:33 星靥★ left。
  - 03:00–03:02 Timer；03:30 夏白鸽🕊️ auto-invite（未在邀请列表中找到，I）→ chat_backfill；03:56 🌬️ auto-invite（已在座，I）→ chat_backfill；04:00–04:04 Timer + 莉莎进出 + seat_expansion；05:00 Timer；05:11–05:12 芒果冰沙进出 + chat_backfill；05:27–05:29 有病进/auto-invite/出 + 05:29:43 🌬️出。
  - 06:00–08:00 整点 playlist 全部成功；09:00:02 keyword_9+theme_morning+playlist 成功；**09:06:58–09:14:25 驱动超时/reinit 事故（§3.1）**；09:14:17–09:14:27 标题「小酌旋律」/消息/隐藏曲目；10:00:00 playlist_10 + 10:02 标题/R&B 完成。
- **复检/复检后（10:07:56→10:28:03）**：见 §2.5（10:14:54–10:23:06 第二次事故；10:23:27–10:24:00 派对重建；10:24:01–10:26:26 恢复公告/话题/座位重扫；10:26:26 ready；10:26:59 `/timer start`；10:27:09 礼物；10:27:25 stale skip；10:27:29 notice；10:29:05 title；10:31:30 topic）。详见 `/tmp/run63_probe5.out`、`/tmp/run63_probe6.out`、`/tmp/run63_post.out`。

### 3.9 #596「自动接受上座与上麦邀请弹窗」生产观察

- C 官方/B 及复检窗口：`已接受房主的上座邀请`、`已接受群主的上麦邀请`、`上座邀请弹窗`、`上麦邀请弹窗`、`seat_invite`、`mic_invite`、`invite_accept`、`auto_accept`、`InviteAccept` 全部 **0**（A 段 `seat_invite_row` 1 条 #600 23:28:17 为 D 级假阳性，C 0）。
- 结论：**仍无真实触发样本，新功能【未验证】**。

### 3.10 run54 三项修复的真机验证对照

| run54 缺陷 | 旧失败特征 | 本轮实测（官方 C/B + 复检） | 判定 |
|---|---|---|---|
| #1 同批 `/admin`（已房管）+ `/seat` | `close_profile_card` W×2、`expand_and_find_desks` E×2、`close_button` W×2、`online_users_close` W×2 | C 官方 `close_profile_card`=0、`expand_and_find_desks`=0、`Failed to open party settings panel`=0、`AlreadyRoomAdmin`/`你已经是管理员`=0；A 段 `expand_and_find_desks`=1（#600 23:28:21 I 正常恢复）；无 `/admin` 样本；复检 10:23:25 `close_button_1` risk element 正常处理 | 旧失败 0 新增；#1 `AlreadyRoomAdmin` 精确分支仍无样本（未验证） |
| #2 座检后 `/recommend` 打不开设置面板 | `wait_for_any_element ['party_setting_title','party_setting_button']` E×2 + `Failed to open party settings panel` W | C 官方 `Failed to open party settings panel`=0；无 `/recommend` 样本（`party_setting_*` 本轮未单列计数；run62 C 启动相关 D 级 2/1） | 持续生效；旧失败无新增 |
| #3 `/radio radar` / `keyword_15` 雷达 | `radar_song/singer` 10s 超时 W×2 + `Playback failed ... Failed to locate radar` W×2 | C/B 无 radar；A 段 `radio` 16:00/17:00 正向（历史）；`Failed to locate radar`=0 | 正向/无 radar 失败 |
| 新问题检查 | — | **当前构建新发**：09:08–09:14 驱动超时/reinit（E×3 + events 10）；复检 10:17–10:23 超时/reinit + broadcaster Traceback + 房间重建；10:25–10:27 恢复后 W 簇 | **进入修复链（§7）** |

### 3.11 新问题扫描（当前构建新签名 + A 相对 run62 新滚入）

- **官方 C/B 新签名（相对 run62）**：`[E]_init_driver:467 初始化 Appium Remote Driver 失败:` ×3（#601 09:11:01/09:12:04/09:13:08）；events 新增 `driver.request_timeout`、`driver.reinit.error`、`recovery.failed`（attempt 1–3）与 attempt 2–4 `driver.reinit.start` WARNING。无新 W main log；无新 Traceback。
- **复检窗口新签名**：

| # | 时间 | 级别 | 位置/事件 | 摘要 | 定性 |
|---:|---|---|---|---|---|
| 1 | 10:17:03 | WARNING event | `driver.request_timeout` | `{"method":"get_current_song_info","op":"read","elapsed_s":105.859}` | **超过 http_timeout=90**；与 10:22:56 reinit.start 间隔 353s 待查；触发 reinit（10:23:06 fail/10:23:21 ok）。 |
| 2 | 10:23:06 | **E + Traceback** | `update_playback_info_cache:63`（`broadcaster.py:60`） | `TypeError: 'NoneType' object does not support item assignment` | **新 Traceback；当前构建首见**；`get_playback_info()` 返回 None（recovery 失败）。 |
| 3 | 10:23:06 | E | `_init_driver:467` | 初始化 Appium Remote Driver 失败（adbExec getprop timeout） | 复检事故 attempt 1；同 09 事故。 |
| 4 | 10:23:33 | W | `try_enter_existing_party:350` | `派对关闭了` | 新签名；搜索 FM15321640 返回关闭 → `create_party_flow` 重建派对（10:23:36 reset_party_time）→ 恢复 FM15321640。 |
| 5 | 10:23:39 | W | `ensure_synced_on_return:1953` | `Room profile not grounded, will retry on next return: Room title element or text not found` | 旧签名（#598 10:16:12 历史）；重建后瞬态。 |
| 6 | 10:23:57 | W | `react_to_page:584` | `Soul room page missing message_content anchor for 32s (anchors=['input_box_entry']); attempting recovery` | **#600 P2-A marker 首次生产命中**；10:23:58 `Recovered Soul ready page from non-ready state after closing chat window`（1s 自愈）。 |
| 7 | 10:25:47 | W | `send_playing_message:134` | `Failed to get song info: 'NoneType' object does not support item assignment` | 新签名（与 #2 同源）；仅 1 次。 |
| 8 | 10:25:53 | W | `_classify:555` | `Update topic too frequently, hide edit topic dialog` | 旧签名（#598/#600 历史）；10:26:01 `_flush_row:904 Failed to update topic... Will retry in 5 minute(s)`；10:31:30 话题更新成功（随后闭环）。 |
| 9 | 10:25:56–10:26:00 | W×5 | `room_info_close`/`close_button_1`/`ensure_closed` | `wait_for_element_clickable ... not found within 2 seconds`、`wait_for_element ... not found within 1 seconds`、`close_drawer did not close room info window, falling back to press_back` | 旧签名（#598 10:18:36–41 历史）；公告关闭流程瞬态后成功。 |
| 10 | 10:26:16 | W | `sweep:553` | `scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 旧签名（#600 尾段 5 次）；复检后 1 次；10:26:19 `补漏锚点未找到，保留已派发账本…`（**P2-F 新 marker 首次命中**）→ 锁释放、下一轮恢复。 |
| 11 | 10:27:25 | W | `click_element_at:151` | `Element went stale before click; skip this click attempt` | **run59-P2-2 新路径首次生产命中**；10:27:27 重试点击 → 10:27:29 notice 成功，无 Traceback。 |
| 12 | 10:34:49 / 10:37:08 / 10:35:16,29 / 10:37:27 | W | `_handle_occupied_seat:1288` / `wait_for_element_clickable:114` | `No occupant for seat 10` / `close_button_1 ... not found within 1.5 seconds` | 旧签名事件驱动瞬态，非周期性。 |
| — | 10:27:09 | I | `dispatch_intake:419` / `handle_gift_receive:494,501` | `Gift received from user '亖卐冇卌' (sent to room_owner 'Joyer')`；level=L5 cumulative_heat=0；Enqueued thank-you | 首次 to-room_owner 礼物样本（run59-P2-1）。 |

- A 段相对 run62 快照（05:07:52）新滚入的签名：仅 #601 09:11–09:13 的 `_init_driver` E×3 与 events 驱动恢复链（当前构建）；其余 A 段 W/E 均为 run62 已见历史或同源（#598–#600）。
- `Stacktrace:`/`StaleObjectException`/`StaleElementReferenceException` 主日志行：A `StaleObjectException`=3、`StaleElementReferenceException`=14；C 官方 0；复检窗口 `Element went stale before click` 1（无异常）。不计 Python Traceback。

### 3.12 #600 P2-A 复验（非就绪房间自愈，run61 §5①）

- **官方 C/B：marker 全 0，无持续非就绪 run（runs≥2=0）→ 未触发（官方未验证）**。
- **复检窗口首次生产命中**：10:23:57 `[W]react_to_page:584 Soul room page missing message_content anchor for 32s (anchors=['input_box_entry']); attempting recovery` → 10:23:58 `[I]react_to_page:593 Recovered Soul ready page from non-ready state after closing chat window`（**1s 内自愈**）；`Non-ready Soul page still missing message_content after recovery`=0；marker 合计 `Soul room page missing`=1、`Recovered`=1、`Non-ready...`=0。背景：紧接 10:23:21 reinit + 房间重建，锚点瞬态缺失；自愈成功；随后 10:23:59 命令成功。
- C 官方 snapshots：16,091 条中 16,089 双锚点、1 `['input_box']`（02:01:10 单条）、1 `[]`；no-message_content runs（≥2）=0；复检后状态 10:32/10:38 双锚点。
- 结论：**【已证实（复检样本 32s→1s 自愈）】；官方【未复现/无样本】**；无持续非就绪卡死。

### 3.13 #600 P2-B 复验（`/admin` 资料卡重试与失败清理，run61 §5②）

- 本轮 C/B/复检：无 `/admin` 样本；`资料卡没有出现`=0（A 仅 #599 17:22:40 历史 1）、`重新定位并重试一次`=0、`未能通过 ivClose`=0、`Failed to click user element` A 仅历史；`close_profile_card` A=5/B0/C0。
- 结论：**本轮无样本（未验证）**；未见回退证据。

### 3.14 #601 六项 P2 复验（run61 §8.1 最高优先）

| 项 | 期望 marker / 期望 | 官方 A | 官方 B | 官方 C | 复检/复检后 | 结论 |
|---|---|---:|---:|---:|---|---|
| **P2-A** 暂停/swipe 降级 | 暂停期间无 `Error performing swipe` Traceback；`Swipe action rejected by driver` / `运行时已暂停，中止扫描` | 旧 E `Error performing swipe`=1（#600 22:40:33）、`滑动失败，终止`=1；新 marker 0 | 旧 0；新 0 | 旧 0；新 0 | 无 `!stop` 暂停（toggle_paused=0、paused by !stop=0）；新/旧 marker 0 | **未复现 / 未验证（无触发样本）**：C 无 pause、无 swipe E/TB。 |
| **P2-B** 邀请 stale 重试 | `点击邀请按钮失败，重新定位后重试一次`、`重试点击邀请按钮失败`；旧 `未找到座位面板按钮` W | 新 0；旧 `未找到座位面板按钮`=7（#600 6 收起 + #598 1 展开） | 新 0；旧 0 | 新 0；旧 0；`_toggle` DEBUG 0 | 新/旧 0；C `invite_user_to_seat`=4 全 I `已关闭邀请入座弹窗`；复检无 invite 样本 | **未复现 / 未验证（retry 路径无样本）**：官方 2 次 auto-invite（03:30 夏白鸽、03:56 🌬️）正常 I 收尾；05:27 有病 I；无 stale。 |
| **P2-C** 输入框入口重试 | `cannot find input box entry after one retry`（W）、`runtime paused, message not sent` | 新 0；旧 E `cannot find input box entry, might be in loading`=1（#600 23:25:03） | 新 0；旧 0 | 新 0；旧 0；C 官方 18 次 `Entered message`（`send_message:206`）全 attempt 1 | 新/旧 0；10:27:14 感谢消息 attempt 1 | **未复现 / 未验证（无触发样本）**。 |
| **P2-D** resume 重连重试 | `switch_to_app` reinit 后重试（events `recovery.retry`）；无 `Failed to switch to Soul app` | 旧 `Failed to switch to Soul app`=1（#600 22:40:14）；events reinit 3、recovery.retry 2/no_retry 1 | 旧 0；新 0；events reinit 0 / retry 0 | 旧 0；新 0；events reinit 4/ok1/error3，recovery.retry 1（`get_page_source`） | 无 `!stop` 暂停；无 `Failed to switch to Soul app`；reinit 恢复链 `recovery.retry` 出现在 `get_page_source`（09:14:12）与复检（10:23:21），**非 `switch_to_app` 触发**；`_on_driver_reinit` 内 `switch_to_app` 无重试失败 | **未复现 / 未验证（P2-D 特定 `switch_to_app` retry 无样本）**。 |
| **P2-E** QQ 音乐搜索入口回退 | `Opened QQ Music search page via search box`（I）、`Search entry not found on QQ Music home page`（W） | 新 0；旧 `Element search_entry ... not found`=2（#599 21:00/21:01）、`Failed to query music in playlist`=2 | 新 0；旧 0 | 新 0；旧 0；`search_entry` 首试成功 9 次（02–10 整点：`home_nav` 路径） | 新 0；复检后 10:24 播放列表 `home_nav` 首试成功 | **未复现（首试成功）/ 未验证回退分支**。 |
| **P2-F** 补漏锚点归一 | `补漏锚点未找到，保留已派发账本…`（I）、`达到最大滑动次数` 减少 | 旧 `达到最大滑动次数`=9；新 0 | 旧 0；新 0 | 旧 0；新 0；`chat_backfill` 7/7、`_scan_missed_history` 7 | **10:26:16 旧 `达到最大滑动次数`=1 → 10:26:19 新 marker `补漏锚点未找到，保留已派发账本并等待下一轮重建锚点`=1；锁释放；10:27:58 `chat_backfill` 再次成功** | **新 marker 首次命中（该分支已运行）**；旧 max-swipe 在派对重建后仍出现 1 次 → **部分验证；锚点丢失后的账本保留/下一轮恢复生效；恢复后不再复发**。 |

- 附：官方 C 段旧 marker 计数（全 0）：`Error performing swipe` 0、`滑动失败，终止` 0、`未找到座位面板按钮` 0、`cannot find input box entry` 0、`Failed to switch to Soul app` 0、`Element search_entry` 0、`Failed to query music in playlist` 0、`达到最大滑动次数` 0、`StaleObjectException` 0、`StaleElementReferenceException` 0、`Traceback` 0（官方 C）。复检后单次旧/新 marker 见 §2.5/§3.11。
- 结论：**官方 C 段 P2-A~F 均未复现/无触发样本（不可宣称已真机修复）；复检后 P2-F 新 marker 与 #600 P2-A 已首次命中，P2-A/B/C/D/E 仍【未验证】。**

### 3.15 chat 日志复核

- 口径同 run62：记录文本合并续行后按时间相邻出现记 1 对；`released: chat_backfill` 取自 `UShareIPlay*.log`；chat 时间戳为落盘时刻。
- 指标表：

| 指标 | 段 A（24h） | 段 B（增量） | 段 C（官方） |
|---|---:|---:|---:|
| 记录数 | 790（I760 / C30） | 18（I18） | 114（I114） |
| 重复对（同文本再出现） | 96 | 0 | 10 |
| dt=0 重复对 | 1 | 0 | 0 |
| 0<dt≤60 | 4 | 0 | 0 |
| 60<dt≤300 | 8 | 0 | 0 |
| 300<dt≤600 | 4 | 0 | 0 |
| dt>600s 远距对 | 79 | 0 | 10 |
| 礼物相关行 | 30 | 0 | 0 |
| `released: chat_backfill`（主日志 C/B） | 129 | 1 | 7 |

- 段 A 重复中 dt=0 1 组（21:23:05 同文本入场提示）、dt≤600 16 组（含 #598 10:27:17→10:27:35 礼物重复 18s 历史、系统提示、入场横幅等），其余为远距系统公告重复；无结构性重复、无机器人自身回声。
- 段 B 0 重复对；段 C 10 对全为 dt>600（跨 02:00/05:00 等整点模板重复，如 `标题已更新为: 高效专注`）。
- 复检后 chat（10:07:56→10:31:30，18 条记录）新增：10:27:09 `[C]souler[亖卐冇卌]送给Joyer`（礼物）、10:27:15 `souler[Joyer]说：@亖卐冇卌 谢谢`、10:27:57 `Notice updated to: U Share I Play`、10:29:05 `标题已更新为: 时光乐匣`、10:31:12 `Updating topic to 刻在心底的旋律`、10:31:30 `兴趣主题已更换为「刻在心底的旋律」`；无机器人回声，无礼物重复。
- **#601 官方 C 无 to-room_owner 礼物样本；复检后首次单次样本见 §3.4/§3.14。**

---

## 4. issue 巡检结果（只读）

```text
$ date '+%Y-%m-%d %H:%M:%S %Z'
2026-12-20 10:07:26 CST   # 首轮（并与 10:36:34 CST 二次复核一致）
$ gh auth status
github.com
  ✓ Logged in to github.com account forchain (/Users/tonyoutlier/.config/gh/hosts.yml)
  - Active account: true
  ...
  ✓ Logged in to github.com account OutlierChainer (keyring)  - Active account: false
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --json number,title,labels,assignees,url
[]
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,labels,assignees,url
[]
$ gh pr list --repo forchain/UShareIPlay --state open --json number,title,headRefName,url
[]
$ gh issue list --repo forchain/UShareIPlay --label ready-for-agent --state open --limit 50 --json number,title,labels,assignees,url
[]
# 10:36:34 CST 二次复核：
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 --json number,title,url
[]
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50 --json number,title,url
[]
$ gh pr list --repo forchain/UShareIPlay --state open --json number,title,url
[]
$ git status --short   # 本地
?? .commandcode/
```

- 活跃账号：`forchain`（与 `remote.origin.url` 用户名一致，**未切账号**）；查询时间 **2026-12-20 10:07:26 CST** 与 **10:36:34 CST**；全部 4 条 issue 查询与 PR 查询输出一致 `[]`。
- 结论：**无 open issue、无 ready-for-agent、无 open PR；本轮纳入开发计划的 issue 清单：无（空）**。本轮判定与 issue 无关（无 issue 触发项）。

---

## 5. 遗留项逐条复验（W1–W4 / P2-A~F / 其它未验证）

### 5.1 W1–W4（run62 §2.1 最高优先观察项）

| 编号 | 触发条件（run62 定义） | 官方 C/B 结果 | 复检窗口结果 | run62 升级条件 | 本轮结论 |
|---|---|---|---|---|---|
| **W1** | `invite_user_to_seat` 出现 `[E] ... HTTPConnectionPool(...): Read timed out. (read timeout=90.0)` | **未复现**：C 主日志 `Read timed out`=0、`HTTPConnectionPool`=0；`invite_user_to_seat`=4 全 I `已关闭邀请入座弹窗`（03:31:01、03:56:46、05:12:08、05:27:40）；events 无 invite E | 未出现 invite timeout（无新 invite E） | — | **未复现**（维持观察） |
| **W2** | `driver.request_timeout` WARNING（`wait_for_element_clickable`/`op=read`/`elapsed_s≈90`） | **命中**：09:08:29 events `driver.request_timeout {"method":"get_page_source","op":"read","elapsed_s":90.09}`；同秒进入 reinit attempt 1 → 3 fail/1 ok | **再次命中**：10:17:03 `driver.request_timeout {"method":"get_current_song_info","op":"read","elapsed_s":105.859}` → reinit 10:22:56/10:23:06 fail → 10:23:21 ok | 命中即建议按 P2 升级修复 | **命中 → 升级 P2 修复（进入修复链）** |
| **W3** | 整点 Timer 延迟 >2 分钟 | **未命中**：02:00:01/03:00:00/04:00:01/05:00:00/06:00:01/07:00:01/08:00:01/09:00:02/10:00:00 全部准点；09:00 在故障前（09:08:29）已触发；无延迟 | 复检 10:26:27/10:26:59 `/timer start` success；无整点窗口 | — | **未命中** |
| **W4** | 无暂停前提下 `state.ready` gap >300s | **命中**：447s（09:06:58→09:14:25），无 `!stop` 暂停（toggle_paused=0、paused by !stop=0）；gap 内无 `state.snapshot`/`state.ready`（仅 14 条 driver/recovery 事件） | **再次命中**：492s（10:14:54→10:23:06），无暂停；gap 内仅 10:17:03 timeout 与恢复事件（10:14:54–10:17:03 无事件） | 命中即建议按 P2 升级修复 | **命中 → 升级 P2 修复（进入修复链）** |

- **W1–W4 小结**：W1 未复现；**W2 命中（两次）**；W3 未命中；**W4 命中（两次）**。按 run62 §7 预案：下一轮若 #601 再现同型（W1–W4 任一命中），建议按 P2 升级修复 → **本轮结论：建议进入修复链（A）**。

### 5.2 P2-A~F（run61 六项，详见 §3.14）

| 编号 | 主题 | 新 marker（修复路径） | 旧签名（回归） | 结论 |
|---|---|---|---|---|
| P2-A | 暂停 / swipe 降级 | 官方 C/B `Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0；复检 0 | 官方 C/B `Error performing swipe`=0、`滑动失败，终止`=0；A 有 #600 历史 1 | **未复现 / 未验证**（无暂停/无 swipe 失败样本） |
| P2-B | 邀请 stale 重试 | `点击邀请按钮失败，重新定位后重试一次`=0、`重试点击邀请按钮失败`=0 | `未找到座位面板按钮`=0（C/B）；A=7 历史 | **未复现 / 未验证**（C 4 次 invite 全 I；无 stale） |
| P2-C | 输入框入口重试 | `cannot find input box entry after one retry`=0、`runtime paused, message not sent`=0 | `cannot find input box entry`=0（C/B）；A=1 历史 | **未复现 / 未验证**（C 官方 18 次 `Entered message`（`send_message:206`）全 attempt 1；复检 10:27:14 attempt 1） |
| P2-D | resume 重连重试 | events `recovery.retry` 有 1 次（C，get_page_source 09:14:12）与复检 1 次（10:23:21，get_page_source）；但非 `switch_to_app` 触发 | `Failed to switch to Soul app`=0（C/B）；A=1 历史 | **未复现 / 未验证**（P2-D 特定 `switch_to_app` retry 无样本；`recovery.retry` 机制在 get_page_source 上工作） |
| P2-E | QQ 音乐搜索入口回退 | `Opened QQ Music search page via search box`=0、`Search entry not found on QQ Music home page`=0 | `Element search_entry ...`=0（C/B）、`Failed to query music in playlist`=0；A=2 历史 | **未复现（首试成功）/ 未验证回退分支**（C 9 次整点 + 复检 10:24 均 `home_nav`→search_entry 成功） |
| P2-F | 补漏锚点归一 | **复检后 10:26:19 `补漏锚点未找到，保留已派发账本并等待下一轮重建锚点`=1（首次）** | **10:26:16 `达到最大滑动次数`=1**（复检后；官方 C 0；A=9 历史） | **新 marker 首次命中：锚点丢失后保留账本并正常释放锁、下一轮恢复；旧 max-swipe 在重建后出现 1 次后不再复发 → 部分验证** |

### 5.3 其它未验证项

| 项 | 本轮结果 | 结论 |
|---|---|---|
| run59-P2-1 礼物去重（to-room_owner 重排回声/同款） | 复检后 10:27:09 首次 `Gift received from user '亖卐冇卌' (sent to room_owner 'Joyer')`；单次 `handle_gift_receive`（level=L5, cumulative_heat=0）；感谢消息入队并于 10:27:14 发送一次；chat 无重复 | **单次样本通过；同款跨批/多批去重（AC-SAME）未验证** |
| run59-P2-2 stale click Traceback | 复检后 10:27:25 `[W]click_element_at:151 Element went stale before click; skip this click attempt` → 10:27:27 重试点击成功 → 10:27:29 notice 成功；**无 Traceback**；C 官方无 `click_at_until`/`Element went stale` | **新路径首次生产命中，行为通过（skip→重试成功）；无回归** |
| #600 P2-A 非就绪自愈 | 复检 10:23:57 missing anchor 32s → 10:23:58 Recovered（1s 自愈）；3 marker 计数 1/1/0；C 官方 0 | **复检样本通过；官方无样本** |
| #600 P2-B `/admin` 资料卡重试/关闭失败分支 | C/B/复检无 `/admin` 样本；`重新定位并重试一次`=0、`未能通过 ivClose`=0、`资料卡没有出现`=0 | **仍未验证** |
| #598 有界超时/退避/ctx | timeout 2 次生产样本（90.091s / 90.09s）+ 复检 105.859s；reinit ctx 齐全；10 分钟内重复 reinit WARNING 有样本（attempt 2–4）；但 `elapsed_s=105.859` 超过 90s 配置，attempt 1 09:08 151.8s，复检 timeout→reinit 间隔 353s | **ctx/退避有样本；超时上界与恢复链路行为异常需修（见 §7）** |
| run54 #1 `AlreadyRoomAdmin` | `AlreadyRoomAdmin`/`你已经是管理员` C/B/复检 0；`expand_and_find_desks` A=1 I（#600 历史正常恢复） | **未验证** |
| #596 markers | 9 marker 全部 0（C/B/复检）；A `seat_invite_row` 1 假阳性 | **未验证** |
| run54 #2/#3、#592/#593 锁、#587 `:next`、P4 | #2 无新失败；#3 无 radar 失败；#592/#593 锁平衡（C 45/45、cbf 7/7、LOCK_W_E 0；复检无泄漏）；#587 C/B 0 样本、A 历史正向；P4 `Playback rejected` 0、`Playback failed` A3 历史、C/B 0 | **持续生效/无回退；真机脚本化 E2E 未做（#589/#592/#593/#587）** |
| `play_mode_key drift` | A=2（#598/#599 历史）；C/B/复检 0（02:00:31 self-heal updated 1） | **未复发；观察** |
| `Online users count mismatch`（D） / `room_name_in_dialog`（D） | Online A=23（+still 5）/B0/C0；room_name A=33/B6/C11（全 D）；复检 title 更新流程 D | **保持 D 级** |
| `room_state.json` / dirty worktree / 遗留物 | `{"expected_party_id": null}`（10:23:36 更新后仍同内容）；` M appium.sh`、`?? 200/260/300` 原样；未清理 `logs/160` 等 | **保持不动** |

---

## 6. 遗留观察项对照与问题分级

### 6.1 遗留观察项对照（run62 → run63）

| 编号/项 | run62 状态 | run63 状态与证据 | 判定 |
|---|---|---|---|
| `driver.reinit` 复发（首要） | A 3 次全 #600；#601 C/B 0 | **#601 复发**：09:08–09:14（4 次尝试/3 失败/1 成功，447s gap）；复检 10:17–10:23（2 次尝试/1 失败/1 成功，492s gap）；A 合计 7 start/4 ok/3 error | 复发；命中 W2/W4 → 修复链 |
| #600 尾段 invite HTTP 90s 超时链路（W1-W4） | W2/W4 未复现（#600 旧构建）；W1 未复现；W3 105s 未超 | **W2/W4 在当前构建命中；W1 未复现；W3 未命中** | 升级 P2 修复 |
| run59-P2-1 礼物重排回声 | 无样本 | 复检后 10:27:09 首次 to-room_owner 单次样本；无重复 | **单次通过；去重边界未验证** |
| run59-P2-2 click stale Traceback | 无样本 | 复检后 10:27:25 `Element went stale before click` skip → 重试成功；无 TB | **样本通过；无回归** |
| run60-P2-A 非就绪空窗自愈 | 无合格样本（#600） | 复检 10:23:57→10:23:58 命中并 1s 自愈；C 官方 0 | **复检样本通过** |
| run60-P2-B `/admin` 资料卡重试 | 成功路径通过；失败分支未验证 | C/B/复检无 `/admin` 样本 | 成功路径历史；失败分支**未验证** |
| run61 六项 P2（P2-A~F） | 全 0/未验证 | 官方 C 全 0；复检 P2-F marker 首次命中；其余未验证 | **官方【未验证】；P2-F 部分验证** |
| `state.ready` 长空窗 | #601 max 105s；#600 1734s | C 官方 max 447s（非工作期）；复检 max 492s；A max 1734s（暂停） | **新增异常工作期空窗** |
| Timer 状态 | #601 4/4 成功 | C 官方 02:00–10:00 全部准点成功；09:00 在故障前；无 stopped | 健康；W3 未复现 |
| run54 #3 radar | 正向 | A #599 16/17 正向；无 radar 失败 | 正常 |
| run54 #1 `AlreadyRoomAdmin` | 无样本 | 仍 0 | 未验证 |
| run54 #1/#2 旧失败 | 0 新增 | `expand_and_find_desks` I 1（#600）；`Failed to open party settings panel` 0 | 持续生效 |
| `_toggle 展开`/stale P3 | #601 `_toggle` W 0 | C 官方 `未找到座位面板按钮` 0；复检无；`Element went stale before click` 1（新路径自愈） | 观察延续 |
| #589 收礼去重 | 无样本/历史 | 复检后首次单次样本 | 见 §5.3 |
| #592/#593 锁平衡 | 无回退；E2E 未做 | C 45/45、B 13/13、A 438/438；cbf 7/7、1/1、129/129；LOCK_W_E 0 in C；复检无泄漏 | 无回退；E2E 未做 |
| #587 `:next` | A 4/2/4 历史；B/C 0 | A 2/1/2 历史；C/B 0 | 无回退 |
| P4 / AC-PROD | 无 P4；#601 4/4 | C `Playback started` 9、`rejected` 0、`failed` 0；A failed 3 历史 | 无 P4 |
| `play_mode_key` W/I | A2/B0/C0 | A2/B0/C0；C 1 updated 自愈 | 保持观察；未复发 |
| D 级项 | 保持 D | Online A23/B0/C0；room_name A33/B6/C11 全 D | 保持 D |
| guest 回执 | 全 I | A152/B14/C30 全 I | 保持（非 W/E） |
| #596 新功能 | markers 0 | 0；假阳性 1（#600 历史） | 未验证 |
| chat 重复/回声 | 真实回声 0；B/C 4 对 | A 96 / B 0 / C 10（dt>600）；无机器人回声；复检礼物单次 | 无回声 |
| 遗留物/dirty worktree | 保持原样 | 快照 1/2/final `git status` 一致；未清理 | 保持原样 |

### 6.2 问题分级

- **P0**：无（服务进程全程存活，无停机）。
- **P1**：无（无用户可感知中断；命令均 success；但出现非工作期 state.ready 长空窗与字典 None Traceback → 进入修复链）。
- **必修（进入修复链）**：
  1. **M1（P2）驱动读超时 → reinit 恢复链 / 长阻塞**：当前构建 #601 两次复发（09:08–09:14；10:17–10:23），命中 W2+W4；`state.ready` gap 447s/492s 无暂停；attempt 1 在 09:08 耗时 151.8s（对已超时 driver `quit()` 再付 90s）；复检 `get_current_song_info` elapsed_s=105.859 超过 `http_timeout:90`；timeout 事件→reinit.start 间隔 353s 异常；reinit 失败每次 ERROR 风暴（`driver.reinit.error`/`recovery.failed`）；房间因会话丢失被判定 `派对关闭了` 并重建（10:23:33–10:23:42）。根因外部设备/ADB `getprop` 60s 超时，但代码侧阻塞/重试链路需最小修复与观测。
  2. **M2（必修）`update_playback_info_cache` None 保护**：`src/ushareiplay/modules/playback/broadcaster.py:58-60` 对 `get_playback_info()` 返回 None 执行 `info['state'] = None` → `TypeError: 'NoneType' object does not support item assignment` 新 Traceback（10:23:06），并导致 10:25:47 `[W]send_playing_message:134 Failed to get song info: 'NoneType' ...` 误导文案。
  3. **M3（观察级必修/可并入 M1）`diagnose_connection_error` 误导诊断**：`src/ushareiplay/adapters/outbound/system/network_bridge.py:54-85`（`:60`）把所有 Appium `webdriver.Remote` 异常都写成「无法连接到 Appium 服务器」；实际 09:11–09:13/10:23 是 Appium W3C `UnknownError`（设备 `adbExec getprop` 超时），Appium 服务 200/ready。修复分支并补单测。
- **观察 / 待下一轮盯防**：
  1. **P2-F / #600 P2-A 样本**：P2-F 新 marker 首次命中（10:26:19）且锁释放/下一轮恢复；但复检重建后仍出现 1 次 `达到最大滑动次数`（10:26:16）→ 观察是否在正常房间复发。
  2. **P2-A/B/C/D/E 修复路径样本**：维持【未验证】；等待暂停/swipe、stale invite、input_box 缺失、resume 后 `switch_to_app` 失败、search_entry 缺失等真实触发样本。
  3. **run59-P2-1 去重边界**：单次 to-room_owner 礼物通过；等待同款跨批/多批样本。
  4. **房间重建链路**：`派对关闭了` → `create_party_flow` 重建成功（10:23:36）；观察是否为可接受的容错路径，及操作者对房间 ID 变化的预期。
  5. **复检后 W 簇**：`Update topic too frequently`（10:25:53/10:26:01，5 分钟后闭环）、`room_info_close`/`close_button_1` 等待、`close_drawer` 回退、`sweep max swipes`、`stale click skip`、`No occupant for seat 10`、`close_button_1 1.5s`；均事件驱动、当场自愈。
  6. **A 段历史 W/E/TB**：#598–#600 历史项（含 #600 尾段 invite HTTP 90s timeout、`driver.request_timeout`、reinit #3、`_toggle 收起`、`sweep`、title cooldown 等）保持记录；#601 官方未复现 W1/W3。
  7. **D/P3 项**：`play_mode_key drift`（A2/B0/C0）；`Online users count mismatch`（D）；`room_name_in_dialog`（D）；`Silent command suppressed screen message` 保持 I；`_toggle` DEBUG 0。
  8. **运营/纪律**：N2 无守护；遗留物（`logs/160` 等）、远端 dirty worktree（` M appium.sh`、`?? 200/260/300`）、`config.local.yaml` 保持不动；操作者 `/timer start`×2、`/keyword`、`/playlist` 属既有交互。

### 6.3 本轮不修清单与理由

| 项 | 本轮处理 | 理由 |
|---|---|---|
| A 段 #598–#600 历史 W/E/TB（含 #598 12:02:34 stale click TB、#599 admin/playlist 历史、#600 22:40:33 `_perform_swipe` TB、00:55:12 invite HTTP 90s timeout、01:07:13 timeout/reinit #3、title cooldown 等） | **不修（历史/已由 #600/#601 覆盖或已闭环）** | 轮次历史，当前构建官方段未复现；W1/W3 未命中。 |
| run61 六项 P2（P2-A~F）修复路径 | **不修（验证项）** | 官方 C 旧签名与新 marker 全 0，维持【未验证】；复检后 P2-F 新 marker 首次命中（部分验证），不因无完整样本判已修好。 |
| run59-P2-1/P2-2、#600 P2-A/P2-B 失败分支、#598 退避多轮、run54 #1、#596、脚本化 E2E | **不修（验证项）** | 本轮已有单次样本（礼物、stale skip、#600 P2-A 自愈）；其余无样本/未投递命令；见 §5.3。 |
| 复检后事件驱动瞬态 W（topic 限频、room_info_close/close_button waits、close_drawer fallback、No occupant seat 10、close_button_1 1.5s） | **不修，观察** | 与历史同型、事件驱动、当场闭环（10:31:30 话题更新成功、10:29 notice 成功）。 |
| 房间重建（`派对关闭了` → `create_party_flow`） | **不修，观察** | 是当前已是既有容错路径；重建后 10:23:42–10:24:39 完成默认设置/群主上座/恢复 FM15321640，服务健康；仅记录。 |
| P3 观察项（`get_element_text` W×7、play_mode_key drift、Online mismatch D、room_name D、guest 回执） | **不修，观察** | 事件驱动/单命令 burst/自愈；D 级；无回归。 |
| 外部设备/ADB/Tailscale 链路根因（Note9 getprop 60s 超时） | **不修（运维/外部）** | 本轮只读观察不能触碰设备网络；代码侧修复恢复阻塞/诊断/None 保护（§7.2），N2 无守护仍为运维风险。 |
| 操作者行为/运营（`!stop`、`/timer start`、遗留物/dirty worktree/config.local） | **不动（纪律）** | 保持只读/不清理；操作者行为非本轮制造。 |

---

## 7. 判定与下一阶段指令

### 7.1 判定：**A（建议进入修复链）**

逐条核对触发条件（§1）：

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR | **不成立（无周期性）；但当前构建新增非周期性 E/恢复链** | 官方 C/B 的 W=0/E=3 main，events NON_INFO=10 全为 09:08–09:14 单次故障恢复串；非固定间隔/轮询；A 历史 W/E 均在 #598–#600；§2.3 |
| ② Traceback 增长 / 当前构建新发 Traceback | **成立**：复检窗口 10:23:06 `broadcaster.py:60` `TypeError`（当前构建首见；A=2 历史、官方 C=0、复检 +1） | §3.7/§3.11 |
| ③ 可复现的功能缺陷/服务行为异常 | **成立**：两次当前构建 `driver.request_timeout`→reinit（W2+W4；447s/492s state.ready gap；attempt 1 151.8s；105.859s 超 90s 配置；timeout→reinit 353s 空档；3×ERROR 重试串；房间被判定关闭并重建；`update_playback_info_cache` TypeError；诊断文案误导） | §3.1/§2.5/§3.11 |
| ④ 需要修的 open issue（含 ready-for-agent） | **不成立**：4 条 issue 查询 + PR 查询均 `[]`（10:07:26/10:36:34） | §4 |
| ⑤ 服务进程健康但行为异常 | **成立**（同上；进程存活、Appium 200/ready、adb 双设备） | §2/§3.1 |

**结论：本轮判定 A（建议进入修复链）。** 与 run62（B）的差异：run62 时 #601 零 W/E/TB、无 reinit/超时；本轮 #601 在 09:08–09:14 出现首例生产驱动超时/reinit 链（命中 W2+W4），复检窗口再次复发（10:17–10:23）并新增 `broadcaster.py:60` Traceback 与误导诊断/房间重建。核心根因是外部 Note9/ADB 链路 `getprop` 60s 超时，但代码侧存在确定性可修问题（None 保护、reinit 阻塞/退避/超时上界/诊断）与观测缺口。

### 7.2 给下一阶段修复 worker 的直接指令

> 判定 A → 修复 worker 可按以下最小改动实施。**保持 surgical changes；不要顺手重构未损坏代码；远端不动（不改 `appium.sh`、不清理遗留物、不部署）；修复在本地分支实施并走 PR 流程。**

**必修 1（确定性 Traceback，最小改动）：`update_playback_info_cache` 的 None 保护**
- 根因文件:行：
  - `src/ushareiplay/modules/playback/broadcaster.py:51-71`（`update_playback_info_cache`）；**`:58` `info = self.music_manager.get_playback_info()`、`:60` `info['state'] = None`**；`:63` 捕获并输出 Traceback；`:102-136` `send_playing_message`，`:134` 告警文案。
  - `src/ushareiplay/adapters/outbound/appium/qq_music/music_manager.py:219-264`（`get_current_song_info` 返回 dict/异常 dict；`get_playback_info` 直接返回其值；`get_current_song_info` 被 `@with_driver_recovery(op="read")` 包装）。
  - `src/ushareiplay/adapters/outbound/appium/driver_decorator.py:106` / `:128`（recovery 失败/重试失败时 `return None`）。
- 最小修复方向：在 `update_playback_info_cache` 中对 `info` 先判 `if not isinstance(info, dict):`（或在 `get_playback_info()` 将 None 归一为 `{'error': 'Failed to get playback info'}`），写入已知错误缓存（`song/singer/album='Unknown', state=None, error=<明确文案>`），不执行 `info['state']=None`，不抛 TypeError/Traceback；`send_playing_message:134` 对该错误只输出一条清晰 W（不得再出现 `'NoneType' object does not support item assignment`）。
- 测试要求（新增/修改单测，优先 pytest）：
  - `get_playback_info()` 返回 `None` → `update_playback_info_cache()` 不抛异常、无 `Traceback` 日志、缓存含 `error` 键；`send_playing_message()` 仅一次 W 且文案正确。
  - 正常返回 dict 时 `state` 清除逻辑不变、不产生 W/E。
  - 可加：`with_driver_recovery` recovery 失败返回 None → broadcaster 端不崩溃的集成式单测。

**必修 2（W2+W4 升级）：driver 超时→reinit 恢复链/长阻塞/超时上界/诊断**
- 根因文件:行（定位起点）：
  - `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:97-156` `reinitialize()`：`:137` `self._driver.quit()`（对已读超时/失效 driver 再次 HTTP DELETE，09:08 attempt 1 额外约 90s，总 duration 151,820ms）；`:140` `self._sleep(self._recovery_delay * attempt_index)`（默认 `:43 recovery_delay=1.0`，退避 1–4s 对 60s adbExec 可忽略）；`:141` `self._driver = self._factory()`（Appium `adbExecTimeout=60s`）；`:117` `REINIT_REPEAT_WINDOW_SECONDS=600`；失败 `return False`（`:148-156`），外层状态循环每次迭代再触发（09:08 attempt 2–4）。
  - `src/ushareiplay/adapters/outbound/appium/driver_decorator.py:24-137` `with_driver_recovery`：`:51` 捕获 `(InvalidSessionIdException, WebDriverException, Urllib3HTTPError)`；`:59` `driver.request_timeout` WARNING；`:68` 调 `reinitialize_driver`；`:79` `recovery.reinitialized`；`:94` `recovery.failed` ERROR；`:106/:116` 返回 None；`:120` `recovery.retry`；`:131` `recovery.retry_failed`。
  - `src/ushareiplay/bootstrap/container.py:151-156`（`APPIUM_ADB_EXEC_TIMEOUT_MS=60_000`；`APPIUM_HTTP_TIMEOUT_SECONDS=90.0`）、`:159-172` `_apply_http_timeout`、`:416-480` `_init_driver`（`:425` adbExecTimeout；`:462-470` webdriver.Remote 与 `diagnose_connection_error`；`:471-474` http timeout 应用）、`:500-504` `_on_driver_reinit`。
  - `src/ushareiplay/adapters/outbound/system/network_bridge.py:54-85` `diagnose_connection_error`（`:60` 固定「无法连接到 Appium 服务器」；09:11–09:13/10:23 实为 Appium W3C `UnknownError` + `adb ... shell getprop ro.build.version.release timed out after 60000ms`）。
- 最小修复方向（按最小改动优先级）：
  1. **避免重复长等（attempt 1 151.8s）**：`DriverLifecycle.reinitialize` 对触发源为 read timeout/会话已失效的旧 driver 不做无界 `self._driver.quit()`（跳过或短 timeout/本地释放；保留 `_reentry` 单飞与 ctx）；确保 attempt 1 不再额外付满 90s。
  2. **恢复链路有界且可观测**：排查并修复复检 10:17:03 `driver.request_timeout` → 10:22:56 `driver.reinit.start` 的 353s 空档（代码路径上 wrapper 在 emit timeout 后应立即 `reinitialize`；确认是否线程/锁/调度阻塞或外部暂停；若为不可控外部暂停，至少增加总恢复时长/阶段观测与状态）；`attempt_index`/`duration_ms`/`blocked_seconds` 继续保留；考虑提高/落实退避或限制连续恢复尝试，避免每次约 60s 的 ERROR 风暴（09:08 attempt 2–4；`recovery.failed` ERROR ×3）。
  3. **超时上界**：复检 `get_current_song_info` `elapsed_s=105.859` > `http_timeout:90`（09:08 `get_page_source` 90.09s 正常）；排查 `get_current_song_info` 经 `execute_script('mobile: shell', dumpsys media_session)` 的路径是否严格套用 `_apply_http_timeout`（含 reinit 后新 driver），确保所有 WebDriver 读请求 ≤ 配置 timeout（+小容差）且 timeout 事件携带 method/op/elapsed_s。
  4. **诊断文案**：`diagnose_connection_error` 区分 TCP/HTTP 连接失败（ConnectionError/urllib3）与 `webdriver.Remote` 返回的 W3C/Appium server-side 错误（adbExec/getprop 超时），后者不再打印「无法连接到 Appium 服务器 / 请确认 Appium 监听」误导建议，改输出设备/ADB 链路诊断；更新单测。
  5. **保持既有不变量**：`ui_lock` 保持释放（本轮 C 45/45、cbf 7/7、LOCK_W_E 0）；不改变 `invite_user_to_seat`/`seat_panel_driver`（W1 未复现，不做无样本改动）；不改变 Timer 线程（W3 未命中）。
- 测试要求（至少覆盖）：
  - **「90s 超时后 cleanup 有界退出并释放 `ui_lock`」**：模拟 `get_page_source`/`get_current_song_info` 超时 + 旧 driver.quit() 挂起（如 sleep/抛 ReadTimeout）→ attempt 1 不产生额外 90s 长等；cleanup 有界退出；ui_lock 释放；随后正常恢复。
  - **「Timer 积压到期及时补触发」**：模拟状态循环被长驱动调用阻塞跨过整点 → 恢复后逾期 Timer 立即触发且命令成功（队列不丢）。
  - 单测 `driver.request_timeout` WARNING（method/op/elapsed_s）及 elapsed_s 上界（≤ http_timeout 容差）。
  - 单测 `DriverLifecycle.reinitialize`：attempt_index/ctx、`driver.reinit.start`（attempt>=2 WARNING）、失败 `driver.reinit.error`/`recovery.failed`、成功 `driver.reinit.ok`/`recovery.reinitialized`/`recovery.retry`；Hanging quit 约束。
  - 单测 `diagnose_connection_error` 双分支。
  - 跑既有测试套件（`pytest` 相关模块）与新增测试；不要引入 `getattr` 兜底等违反 AGENTS.md 的写法（`driver_decorator.py` 现有动态属性访问不在本次重构范围，最小改动即可）。

**必修 3（可选并入 M3）：观测与运维备注（不改代码的部分）**
- 外部 Note9/ADB 链路 `getprop` 60s 超时是本轮两起事故底层原因（Appium 进程健康）；修复代码侧后，N2 无守护、设备链路仍为运维观察项；复检期间房间被 Soul 判为 `派对关闭了` 并重建（10:23:33–10:23:42），修复后验证重建路径是否仍按预期工作。
- 不修改 `config.yaml` 的 `http_timeout: 90`（run57 设计：> adbExecTimeout 60s）；不修改 `appium.sh`（远端 ` M appium.sh` 保持原样）；不清理远端遗留物。

### 7.3 下一轮观察与条件触发预案（非本轮执行）

- **最高优先**：当前构建 #601（或修复后新构建）是否再次出现 `driver.request_timeout`/`driver.reinit`/`state.ready` >300s 无暂停；核对修复后的 `attempt 1` duration、total recovery 上界、`elapsed_s ≤ 90s`、`recovery.failed`/`recovery.retry_failed` 计数、`recovery.retry` 行为；核对 `update_playback_info_cache` 不再出现 None Traceback、`send_playing_message` 不再输出 `'NoneType' object does not support item assignment`。
- **P2 样本观察**：继续等待 P2-A（暂停/swipe）、P2-B（邀请 stale 重试）、P2-C（input_box 重试）、P2-D（`switch_to_app` resume retry）、P2-E（search_entry 回退）、P2-F 后续轮次（已首次命中，观察是否再 max-swipe）；等待 run59-P2-1 多批去重样本、run59-P2-2 更多 stale skip 样本、#600 P2-B `/admin` 资料卡重试/`未能通过 ivClose` 失败样本、run54 #1 `AlreadyRoomAdmin`、#596 markers、脚本化真机 E2E（#589/#592/#593/#587）。
- **常规核对**：整点 11:00–次日 10:00 Timer 全部触发/命令 success；`timers_running` 稳定；`play_mode_key drift`；`Online users count mismatch`（D）；`room_name_in_dialog`（D）；`ui_lock`/`chat_backfill` 平衡；`state.ready` >30s 列表归因；`_toggle` 0；`Application stopped` 0；`logger 设置完成` 2；`Traceback` 仅 1（修复后应为 0 新发）。
- **运营**：确认 10:06 前后房间重建/ID 不变（FM15321640）对操作者的预期；`/timer start` 已有操作者交互；N2 无守护仍待运维决策；`config.local.yaml`、遗留物、dirty worktree 保持不动；`w1:p9` 继续不注入。

---

## 8. 下一轮关注点

1. **修复链 A 的验证（最高优先）**：部署新构建后验证 `broadcaster.py:60` None 保护（无 Traceback、无错误 W）、`DriverLifecycle.reinitialize` 首步有界（无 151.8s）、`http_timeout` 对 `get_current_song_info` 生效（≤90s）、timeout→reinit 间隔正常、`state.ready` 无 >300s 非暂停 gap、Timer 积压/队列不丢；确认远端 `appium.sh`/遗留物未动。
2. **W1–W4 复核**：W1 invite 90s read timeout 是否再现；W2 `driver.request_timeout` 是否修复/降频；W3 整点 Timer（11:00 起）；W4 `state.ready` gap >300s。
3. **P2-A~F 样本**：P2-F 新 marker 后续轮次（`补漏锚点未找到` 是否重复/`达到最大滑动次数` 是否再发）；P2-A/B/C/D/E 等待真实触发；#600 P2-A 是否在正常非迁移场景命中；#600 P2-B 失败分支。
4. **run59-P2-1/-2**：后续 to-room_owner 礼物同款/跨批去重；stale click skip 再次命中与通知/回复路径；#598 10 分钟退避多轮（如有）。
5. **Timer/命令与 D 级**：11:00 及后续整点 `radio/keyword/theme/playlist/fav/notice` 成功率；`timers_running`；`play_mode_key drift`；`Online users count mismatch`（D）；`room_name_in_dialog`（D）；guest 回执全 I；`send_message` 变体 E 是否新增。
6. **#587/#589/#592/#593/#596/run54 #1**：`:next` 新样本；锁平衡；脚本化真机 E2E；`AlreadyRoomAdmin`；#596 真 markers。
7. **运营/纪律**：确认房间重建（`派对关闭了`）是否为可接受容错；`!stop`/`/timer stop` 语义；遗留物/dirty worktree/`config.local.yaml` 保持不动；不寻找 `logs/status.json`（以 artifacts status 为准）；`w1:p9` 保持不注入。

---

## 9. 本轮量化总结（一句话）

24h（n=8059）W79/E10/TB2，段 B（n=579）W0/E3/TB0，段 C 官方（n=1374）W0/E3/TB0；当前构建 #601 官方段出现首例驱动超时/reinit 链：09:08:29 `driver.request_timeout`（get_page_source，90.09s）→ 4 次尝试（151.8s/62.2s/63.2s/64.2s，3 fail/1 ok 09:14:12）→ `state.ready` gap 447s 无暂停（命中 W2/W4）；复检窗口 10:17:03 再次 `driver.request_timeout`（get_current_song_info，105.859s > 90s）→ 10:22:56/10:23:06 attempt 1 失败 → 10:23:21 attempt 2 成功 → gap 492s，并新增 `broadcaster.py:60` `TypeError: 'NoneType' object does not support item assignment` Traceback 与误导性 `[E]_init_driver` 诊断，10:23:33 `派对关闭了` → `create_party_flow` 重建派对（reset_party_time 10:23:36）后恢复 FM15321640，10:23:57 #600 P2-A 自愈（32s→1s），10:26:16 max-swipe/10:26:19 **P2-F 新 marker 首次命中**，10:27:09 首次 to-room_owner 礼物单次处理、10:27:25 首次 `Element went stale before click` skip→重试成功；官方/复检 Timer 02:00–10:00 全部准点成功（W3 未命中，W1 未复现）；`ui_lock` C 45/45、cbf 7/7、LOCK_W_E 0；`state.ready` C 最大 447s、复检 492s、A 最大 1734s（#600 暂停）；无 open issue/open PR；**最终判定 A（建议进入修复链：M1 driver 超时/reinit 长阻塞 + M2 broadcaster None 保护 + M3 诊断文案，均附单测）**。

---

## 10. 本轮执行过的远端命令清单

- 全部远端操作经 `herdr --machine ushare-play-103 pane list/read/run/process-info`；报告分析/探针一律在 `w1:pA` 执行；`w1:pC`/`w1:p5` 仅用于终止本轮自启的误扫 `run63_ev.py`/`du` 与一次 `ps` 检查（未触碰 `w1:p1`/`w1:pB`/`w1:p3`/`w1:p6`/`w1:p9`/`w2:p1`）；未执行 ssh/scp/rsync/attach/focus/server stop；未向机器人投递任何命令。完整分组清单见 [run63-health-report.md](./run63-health-report.md) §4。
- 远端 `/tmp` 本轮新增：`run63_snap.sh`、`run63_snap1.out`/`.done`、`run63_snap2.out`/`.done`、`run63_snap_final.out`/`.done`、`run63_appium_body.out`、`run63_appium3.out`、`run63_probe1.sh`–`run63_probe7.sh` 及各自 `.out`/`.done`、`run63_an.py`/`.out`/`.done`、`run63_ev.py`/`.out`/`.done`（EV_RC=143 被停）、`run63_ev2.py`/`.out`/`.done`、`run63_post.py`/`.out`/`.done`；未覆盖/删除历史 `/tmp/run5x_*`、`/tmp/run6x_*`。
- 本地只读：`git fetch origin --prune`、`git log/status/rev-parse`、读取 run62 报告/源码（`driver_decorator.py`、`driver_lifecycle.py`、`container.py`、`network_bridge.py`、`event_manager.py`、`broadcaster.py`、`music_manager.py` 等）、`date`、`gh auth status`、`gh issue list --repo forchain/UShareIPlay …`（10:07:26 与 10:36:34 两次，均 `[]`）、`gh pr list`（`[]`）。
- 仅新增 `docs/patrol/run63-health-report.md` 与 `docs/patrol/run63-patrol-report.md`；未 `git add`/`commit`/`push`；未触碰 `.commandcode/`；未改任何产品代码/测试/配置/脚本。

---

> 报告结束：run63 判定 **A（建议进入修复链）**；当前构建 #601 官方 C 段 W0/E3/TB0，复检窗口再次 `driver.request_timeout`（W2，90.09s/105.859s）×reinit 链与 `state.ready` gap 447s/492s（W4），并新发 `broadcaster.py:60` TypeError Traceback；W1 未复现、W3 未命中；Timer 02:00–10:00 全部准点成功、锁平衡；复检后 P2-F 新 marker / #600 P2-A / run59-P2-1 礼物 / run59-P2-2 stale skip 首次出现单次样本；无 open issue/open PR；修复方向与测试要求见 §7.2；交付文件仅新增 `docs/patrol/run63-health-report.md` 与 `docs/patrol/run63-patrol-report.md`，未改任何产品代码/测试/配置/脚本，未 `git add`/`commit`/`push`。
