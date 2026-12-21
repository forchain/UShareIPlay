# run69 黑盒验收报告（PR #609 · 座位桌位重绘退避重试 + 雷达电台超时放宽与现场取证）

- Run id：`run_2e7d31e5f6fa`；轮次：run69（2026-12-21 CST）。
- 本节点：task `task_d338aa9f4b69` / dispatch `ctx_dd9681fb5766`（验收 worker）。
- 被测对象：PR **#609** `fix(seat): 座位桌位重绘退避重试 + 雷达电台超时放宽与现场取证（run69 P1/P2）`
  - 链接：https://github.com/forchain/UShareIPlay/pull/609
  - head：`0faa49df45b6bde71e874b8579e5b62772a1b081`（分支 `fix/seat-panel-stale-retry`；2 提交：`a5936fe` 代码 + `0faa49d` 修复报告 → **合并须 squash**）
  - base：`5333e03cff5354619859a0d274a38889c8270d88`（`origin/main`）；PR OPEN / MERGEABLE / **CLEAN**；CI `Test pass 5m28s`（run 50757334041 / job 156628006677）；body 无 `Closes`（本轮无关联 issue）
  - 修复报告：`docs/patrol/run69-fix-report.md`；巡检：`docs/patrol/run69-patrol-report.md`（判定 A，必修项 2 项：P1 `accompany_user`/`/seat` stale `userRoot` Traceback；P2 `/radio radar` 15s 超时命令失败）
- 方法：`/blackbox-acceptance-gate` 降级黑盒（任务书禁止启动子 agent）：自写独立探针 `probes/run69_probe.py` 在 baseline（`origin/main` @ `5333e03`）与 candidate（PR head `0faa49d`）两个独立 worktree 用同一脚本差分；独立静态扫描；本地定向/相关/架构/全量 pytest；只读 PR/issue；远端 `herdr --machine ushare-play-103` 两次只读快照（16:14:01 / 16:19:09 CST，间隔 308s ≥5min）+ 只读日志摘录（14:10 窗口 75 行、巡检后 W 上下文 170 行）。**未改产品代码、未合并、未部署、未投递机器人命令、未提交。**
- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-21-run69-seat-retry-radar-timeout/`（`acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定（PR #609 代码验收）** | **PASS-with-DEFER** |
| AC 计数 | **passed 22 / deferred 5 / failed 0（总 27 项 AC）**；deferred：`AC-P1-PROD`、`AC-P2-PROD`、`AC-LIVE`、`AC-CONTENTION`、`AC-PROD` |
| 必修项 1 修复行为（P1 座位 stale 重绘，离线差分） | **本地差分已证实**：连续两次 stale 时 baseline 抛 `StaleElementReferenceException`；candidate 退避 2×0.5s 重找后返回 6 快照。持久 stale 时 baseline 抛异常并让 `accompany_user` 记 `Traceback` E 级 + 返回 stale 错误；candidate 返回 `[]` + 可读原因「座位桌位节点持续被界面重绘，未能读取桌位」，`accompany_user` 返回可读扫描失败 + 单条 WARNING、E 级无 `Traceback`。整批持续重绘时 candidate `expand_and_find_desk_snapshots` 重新展开重扫成功。**替身 DOM，非真机** |
| 必修项 2 修复行为（P2 雷达超时/取证，离线差分） | **本地差分已证实**：`RADAR_PAGE_READY_TIMEOUT` baseline 15 / candidate 30；超时时 baseline 不读 page_source、不落盘、无事件、WARNING 无 evidence；candidate 读 page_source 1 次、落盘 `radar_timeout_page_source.xml`（内容逐字节一致）、发 `artifact.page_source`（`reason=radio_radar_timeout`）、WARNING 含 `package=com.tencent.qqmusic, bytes=…, bottom_action_btn_comment_btn=True, 刷歌=True, labels=[…], saved=…`；页面 20s 才渲染时 baseline 15s 预算失败、candidate 成功；无 driver 时照常失败并说明取证缺口。**替身 DOM，非真机；根因仍未确证** |
| 修复构建真机路径 | **未验证 / DEFER**：远端仍运行旧构建 `edc4b62` / `v0.355.2`（PR #609 未部署）；**P1 该缺陷难复现，修复路径未被真机演练；P2 根因未确证且无真机复验**；**不判「已修复」** |
| 回归护栏 | 定向 2 文件 **111 passed**（34.02s）；相关 7 文件 **213 passed**（28.08s）；architecture **31 passed**（0.84s）；全量 **3364 passed in 309.71s (0:05:09)** |
| PR CI / 范围 | CI `Test pass 5m28s`；OPEN / MERGEABLE / CLEAN；差分仅 6 个预期文件；无 `Closes`；issue 查询全 `[]`（本轮无关联 issue）；open PR 仅 #609 |
| 基础功能冒烟（快照 1→2，间隔 308s） | **观测窗口内已证实未受影响**：PIDs 不变（SharePlay `4120848/4120877/4120881` 12-21 11:19:13–14；Appium `2880692/2880695` Dec 17 22:08:50）、HEAD `edc4b62` 未变、Appium 200/ready v2.13.1、adb 双设备探活 rc=0、`InChatReady` + 双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id `FM15321640` 一致、`timers_running=false`（用户 15:15:12 停用，维持）、`ui_lock` 225/225、`chat_backfill` 92/92、`Traceback=1` 仅已知 14:10:34 旧构建历史、W32/E1 两次不变、events 26,267 全 INFO、`state.ready` 8,440→8,614（>300s gap=0）、chat 494→504 行、`message.dispatch.screen` 50 全 `sent:true`、`Playback started=7`/`failed=2`（15:00 radar 旧构建）/`rejected=0`、命令 46 条（39 ok / 7 已知业务拒绝或旧构建问题） |
| run68 P1 修复真机路径（`AC-FIX-REGRESSION`） | **已证实**（独立复核远端日志 14:10 窗口）：`14:10:26 press_back` → `sender_nickname disappeared dynamically`；`14:10:27 online_users_close` → disappeared → `_ensure_closed:734 在线用户抽屉已关闭` → `close_profile_card:676 资料卡已收起`；`14:10:28 expand:357 Expanded seat panel` 成功展开（旧构建此处失败）；同 marker 还命中 11:46:02 / 12:52:04 / 15:48:39 / 15:59:11（`close_profile_card:676 资料卡已收起` 共 5 次；`sender_nickname disappeared dynamically` 共 2 次 14:10:26、15:59:10）；安全拒绝 marker `资料页在屏但缺少底栏判据`=0。**run68 ACCEPT 的 DEFER `AC-FIX-REGRESSION` 转「已证实」** |
| **是否可合并并部署** | **GO（条件性）**：PR #609 可 squash 合并；建议合并后部署；部署后按巡检 §7.2 回归 `/seat`（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`）与 `/radio radar`（下一次 15:00 定时或受控静默命令），若失败读取 `artifacts/<run_id>/radar_timeout_page_source.xml` 与 `evidence:` 摘要确证根因。**本节点不合并、不部署、不提交。** |

> 一句话：**PR #609 在本地 baseline/candidate 独立差分探针上把 run69 两个必修项的行为收住了——P1 从「2 次即时重试 → 第二次 stale 抛出 → `accompany_user` 记 `Traceback` E 级」变为「3 次尝试 + 0.5s 退避 + 清理过期句柄；持久 stale 返回 `[]` + 可读原因，外层重新展开重扫 2 轮，最终失败返回可读扫描失败 + 单条 WARNING 且 E 级无 `Traceback`」；P2 从「15s 超时、无现场」变为「30s 预算 + 超时摘要日志 + `radar_timeout_page_source.xml` 落盘 + `artifact.page_source` 事件」；定向 111 passed、相关 213 passed、architecture 31 passed、全量 3364 passed、PR #609 CI `Test pass 5m28s` 且 CLEAN/MERGEABLE、差分仅 6 个预期文件；远端旧构建 `edc4b62` 两次只读快照（16:14:01 / 16:19:09 CST，间隔 308s）未部署修复，进程/Appium/adb/状态/锁/事件健康，观测窗内无新 W/E/TB、events 全 INFO，且独立复核 run68 P1 修复真机路径 14:10 已生效（`AC-FIX-REGRESSION` 转已证实）；P1/P2 真机修复路径因未部署未被演练（P1 该缺陷难复现，P2 根因未确证），故判定 PASS-with-DEFER，建议 GO（条件性）：squash 合并后部署并回归 `/seat` 与 `/radio radar`。**

---

## 1. AC 清单与结果（27 项：22 passed / 5 deferred / 0 failed）

| AC 编号 | 描述 | 方法 | 期望 | 实测 | 结论（已证实/推断/未验证） |
|---|---|---|---|---|---|
| AC-BUILD | 构建绑定：PR head/base、提交、远端未部署 | 本地 git + `gh pr view 609` + 远端快照 | head `0faa49d` / base `5333e03`；远端 `edc4b62` | 本地 HEAD `0faa49d`（2 提交 `a5936fe`+`0faa49d`，squash）；`origin/main` `5333e03`；PR OPEN/MERGEABLE/CLEAN；远端 HEAD `edc4b62c…` / `main` / tag `v0.355.2` / `origin/main` 同 SHA；dirty 仅 `M appium.sh`、`?? 200/260/300` | **passed（已证实）** |
| AC-DIFF | 差分仅预期文件、静态纪律 | `git diff 5333e03..0faa49d` + 新增行扫描 + `py_compile` + ruff | 6 预期文件；无新增轮询日志；diff/编译干净；ruff 新增如实披露 | 6 文件（472+/21-）：`seat_panel_driver.py`、`qq_music_ui_driver.py`、`bootstrap/container.py`、`tests/test_seat_panel_driver.py`、`tests/test_radio_seam.py`、`docs/patrol/run69-fix-report.md`；`diff --check` clean；`py_compile OK`；新增 src 日志仅重试 DEBUG + 最终失败单条 WARNING（无轮询日志）；ruff 3 文件 124 条存量 finding，**新增 2 条 BLE001**（`qq_music_ui_driver.py:1166/1180`，取证兜底的 `except Exception`，与周围取证风格一致、不掩盖原始播放失败） | **passed（已证实；2 条新增 ruff BLE001 如实披露）** |
| AC-PROBE-SEAT-STALE | P1 行为差分：连续两次 stale 后第三次恢复 | baseline/candidate 同探针 `SEAT-STALE-TWICE-RECOVER` | baseline 抛 stale；candidate 退避后返回 6 快照 | baseline：`raised StaleElementReferenceException … userRoot …`，sleeps=[]，find_calls=1；candidate：`returned 6 snapshots`，sleeps=[0.5, 0.5]，find_calls=2 | **passed（已证实，离线）** |
| AC-PROBE-SEAT-PERSIST | P1 行为差分：持久 stale 不抛异常、可读原因 | 同探针 `SEAT-PERSISTENT-STALE` | baseline 抛异常；candidate `[]` + 可读原因 | baseline：raised `StaleElementReferenceException`；candidate：`returned []`，`last_failure_reason='座位桌位节点持续被界面重绘，未能读取桌位'`，sleeps=[0.5, 0.5] | **passed（已证实，离线）** |
| AC-PROBE-SEAT-RESCAN | P1 行为差分：整批持续重绘 → 重新展开重扫 | 同探针 `SEAT-EXPAND-RESCAN-RECOVER` | baseline 抛异常；candidate 重新展开重扫成功 | baseline：raised `StaleElementReferenceException`，find_calls=2；candidate：`returned 6 snapshots`，find_calls=4，expand_clicks=1，sleeps=[0.5, 0.5] | **passed（已证实，离线）** |
| AC-PROBE-ACCOMPANY | P1 端到端差分：`accompany_user` 重绘恢复与持续重绘 | 同探针 `ACCOMPANY-REDRAW-RECOVER`、`ACCOMPANY-PERSISTENT-STALE` | candidate 无 `Traceback` E；baseline 有 | 一次重绘：baseline `result={'error': "Failed to accompany user Bob: … userRoot …"}`、`error_has_traceback=True`（栈 `use_cases.py:1665 → :941 → seat_panel_driver.py:440 → :162 → :186 → seat_panel_reader.py:202`，与 14:10:34 真机栈同框架）；candidate `result={'error': 'User Bob not found on any seat'}`、`error_has_traceback=False`、errors=[]。持续重绘：baseline `error_has_traceback=True`；candidate `result={'error': '座位桌位节点持续被界面重绘，未能读取桌位'}`、`error_has_traceback=False`、warnings=[同原因]、errors=[] | **passed（已证实，离线）** |
| AC-PROBE-RADAR-TIMEOUT | P2 行为差分：超时预算 15→30 + 现场取证 | 同探针 `RADAR-TIMEOUT-15VS30` | baseline 15s 无取证；candidate 30s 取证完整 | baseline：ok=false、`timeout_used=15`、`finder_now=15.0`、`page_source_reads=0`、artifact=false、obs_events=[]、warning 无 evidence、无 observability 参数；candidate：ok=false、`timeout_used=30`、`finder_now=30.0`、`page_source_reads=1`、artifact=true 且内容逐字节等于 page_source、obs_events=`[["artifact.page_source", {"ctx": {"path": "…/radar_timeout_page_source.xml", "reason": "radio_radar_timeout"}}]]`、warning 含 `package=com.tencent.qqmusic, bytes=226, bottom_action_btn_comment_btn=True, 刷歌=True, labels=['刷歌', '推荐', '雷达'], saved=…` | **passed（已证实，离线）** |
| AC-PROBE-RADAR-SLOW | P2 行为差分：雷达页 20s 才渲染 | 同探针 `RADAR-SLOW-20S` | baseline 15s 失败；candidate 成功 | baseline：ok=false、`finder_now=15.0`、timeout=15；candidate：ok=true、`finder_now=20.0`、track `["正在播出", "歌手甲"]`、title `O Radio`、等待均 `timeout=30` | **passed（已证实，离线）** |
| AC-PROBE-RADAR-GAP | P2 取证缺口不掩盖失败 | 同探针 `RADAR-NO-DRIVER` | 照常失败 + 说明缺口、不抛异常 | candidate：ok=false、warning 含 `evidence: page_source unavailable (no driver)`、artifact=false；baseline：ok=false、无 evidence 字段（旧实现） | **passed（已证实，离线）** |
| AC-REGRESS-TARGETED | 定向 2 文件回归 | `.venv/bin/python -m pytest tests/test_seat_panel_driver.py tests/test_radio_seam.py -q` | 0 failed | **111 passed in 34.02s** | **passed（已证实）** |
| AC-REGRESS-RELATED | 相关 7 文件回归 | `pytest tests/test_seat_use_cases.py tests/test_seat_panel_delegation.py tests/test_seat_observation.py tests/test_seat_subsystem_consolidation.py tests/test_seat_panel_reader.py tests/test_qqmusic_ui_driver.py tests/test_username_identity_resolution.py -q` | 0 failed | **213 passed in 28.08s** | **passed（已证实）** |
| AC-REGRESS-ARCH | 架构护栏 | `pytest tests/test_architecture_boundaries.py -q` | 0 failed | **31 passed in 0.84s** | **passed（已证实）** |
| AC-REGRESS-FULL | 候选全量 pytest | `pytest -q` | 0 failed | **3364 passed in 309.71s (0:05:09)** | **passed（已证实）** |
| AC-CI | PR #609 CI 与可合并性 | `gh pr checks 609`；`gh pr view 609` | Test pass / CLEAN | 16:11 首查 pending → 16:19 复检 **`Test pass 5m28s`**；OPEN / MERGEABLE / **CLEAN**；head `0faa49d`、base `5333e03` | **passed（已证实）** |
| AC-SCOPE | PR 范围/提交/无关联 issue/唯一 open PR | `gh pr view` + issue/PR 查询 | 无关联 issue；仅 #609 open | 2 commits（squash）；6 文件；open issues `[]`；ready-for-agent `[]`；open PR 仅 #609；无 `Closes`；活跃账号 `OutlierChainer`（未切） | **passed（已证实）** |
| AC-REMOTE-HEALTH | 远端两次只读快照（间隔 308s ≥5min）：PIDs 不变、HEAD 未变、Appium 200/ready、adb 双设备、日志推进 | 快照 1（16:14:01）/ 快照 2（16:19:09 CST） | PID 不变、200/ready、双设备、日志推进 | PIDs 不变：SharePlay `4120848/4120877/4120881`（12-21 11:19:13–14）、Appium `2880692/2880695`（Dec 17 22:08:50）、uiautomator2 `4120951`；HEAD `edc4b62`/v0.355.2；Appium 200 `ready:true` v2.13.1；adb 双 `device`，探活 rc=0（228/226ms → 115/85ms）；主日志 3,574→3,576 行、chat 494→504 行 | **passed（已证实，观测窗口内）** |
| AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/party_id/timers/Traceback/遗留物 | 两次快照 `status.json`、events、主日志、sha256、`git status` | 全部收敛稳定 | 两次均 `InChatReady` + `[message_content,input_box_entry]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`timers_running=false`（15:15:12 用户关键字 `/timer stop` 后维持）；`ui_lock` 225/225、`chat_backfill` 92/92、`end_held=0`、`over=0`、`under=0`；`Traceback=1`（仅 14:10:34 旧构建 `accompany_user` 历史）；`Application stopped=0`、`logger 设置完成=2`；`room_state.json` 27 B / sha256 `71a68c27…` / `{"expected_party_id": null}` 内容与 mtime 12-21 10:23:52 未变；遗留物 `M appium.sh`、`?? 200/260/300` 未变；`config.local.yaml` 2,258 B / 12-15 23:52:03；`http_timeout: 90` | **passed（已证实，观测窗口内）** |
| AC-REMOTE-EVENTS | 观测窗口内 events 全 INFO、无新增 W/E/TB、`driver.request_timeout=0`、无 recovery/reinit、`state.ready` 推进且 >300s gap=0；新 W 归因 | 两次快照流式统计 + 15:48–16:08 上下文摘录 | 无新增异常 | 快照 1：25,745 全 INFO；快照 2：26,267 全 INFO（nonINFO=0）；主日志 W32/E1/TB1 两次不变；`driver.request_timeout=0`；`driver.reinit.*`=0、`recovery.*`=0；`state.ready` 8,440→8,614（last 16:14:03→16:19:10）；max gap 181s（15:13:46→15:16:47）、>300=0；巡检末快照（15:33:11）→快照 1：主日志 2,556→3,574 行，W 20→32（+12 全部事件驱动，逐条归因见 §3）、E/TB 不变；events 23,093→25,745 全 INFO | **passed（已证实，窗口内）** |
| AC-SMOKE-CHAIN | 聊天/播放/命令链路未受影响 | 主日志 `Playback*`、chat.log、events `command.*`/`queue.*`/`screen`、Timer | 链路在位、结果可解释 | `Playback started=7` / `failed=2`（均为 15:00 radar 旧构建）/ `rejected=0`；`send_playing_message` 84→86；`chat.log` 494→504；`command.received/dispatch/result=46/46/46`（39 ok / 7 fail：已知业务拒绝 `12:33 /seat 无相邻空位`、`14:10 /admin 已管理员`、`14:11 /skip 业务拒绝`、`15:59 /admin 已管理员`、`15:59 /seat 无相邻空位` + 旧构建功能失败 `14:10:34 /seat stale`、`15:00:49 /radio radar`）；`command.retry=2`；`queue.drain` 38/38；`message.dispatch.screen` 50 **全 `sent:true`、`sent_false=0`**、无 57 字符；`Triggering timer`=7（12:00–15:00 整点，Timer 自 15:15:12 用户停用） | **passed（已证实）** |
| AC-FIX-REGRESSION | run68 P1 修复真机路径独立复核（`press_back` + 收尾 + `/seat` 展开） | 远端主日志 14:10 窗口只读摘录 + 全量 markers | 新 marker 命中且安全拒绝 marker=0 | 14:10:26 `press_back` → `sender_nickname disappeared dynamically`；14:10:27 `online_users_close` → disappeared → `_ensure_closed:734 在线用户抽屉已关闭` → `close_profile_card:676 资料卡已收起`；14:10:28 `expand:357 Expanded seat panel` 成功（随后的 14:10:34 stale 是 run69 P1，非本修复）；`资料卡已收起`=5（11:46:02 / 12:52:04 / 14:10:27 / 15:48:39 / 15:59:11）、`sender_nickname disappeared`=2（14:10:26、15:59:10）；安全拒绝 marker `资料页在屏但缺少底栏判据`=0；旧级联签名（`未能通过 ivClose 收起资料卡`/`座位面板展开失败`/`资料页在屏但缺少底栏判据`）当前构建为 0/0/0 | **passed（已证实）**；run68 `AC-FIX-REGRESSION` DEFER → **转已证实** |
| AC-P1-PROD | 必修项 1 修复真机回归验收 | 远端快照 markers/签名（修复未部署） | 修复构建上重绘退避生效 / 无 Traceback | 远端仍 `edc4b62`；新 marker `退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0、`expand_and_find_desk_snapshots`=2（旧构建源码行引用，非新行为）；`Error accompanying user`=1 为 14:10:34 旧构建历史；14:10 之后无 `accompany_user` 错误；**该缺陷难复现，修复路径未被真机演练** | **deferred（未验证；不判已修复）** |
| AC-P2-PROD | 必修项 2 修复真机回归验收 | 远端快照 markers/签名（修复未部署） | 修复构建上 `/radio radar` 不再 15s 超时 + 现场取证 | 远端仍 `edc4b62`；`timers_running=false`（15:15:12 用户停用）；15:00 后无 `/radio radar` 样本；新 marker `radar_timeout_page_source.xml`=0、`radio_radar_timeout`=0、`evidence:`=0、`_record_radar_timeout_evidence`=0；`Radar page did not become ready`=2 为 15:00 旧构建历史；**根因未确证，修复路径未被真机演练** | **deferred（未验证；不判已修复）** |
| AC-LIVE | run66–run68 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + P2-C 修复真机路径 | 核对远端 HEAD 与事件样本 | 真实样本 | 远端仍 `edc4b62`；`driver.request_timeout=0`；`Cannot seat`=0；`cannot find input box entry after one retry, message not sent`=0；`input_box_entry … 10 seconds`=0；`sent_false=0`；无 57 字符；**未触发 / 未验证** | **deferred（未验证）** |
| AC-CONTENTION | run65–run68 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律自检 | 可证实/排除 | 巡检 §0.8：4 run 目录 + 4 主日志 + 5 chat（34.56 MB，流式 3.22s，maxrss 15,224 KB），并披露 15:24–15:27 历史 grep 562 文件/160 MB；本轮验收仅读显式 run 目录 `artifacts/20261221-111917-9aa6eb25` + 主日志 + chat.log（流式，两次快照各约 3–5s），无 `artifacts/2026*` glob、无历史全量 grep；无主机监控数据 → **已证实按纪律执行；因果未证实** | **deferred（已证实纪律；因果未证实）** |
| AC-PROD | run65–run68 DEFER 复核：部署后运行态连续性（本轮新状态） | 巡检末快照 15:33:11 → 验收快照 1 16:14:01 → 快照 2 16:19:09 | 连续健康 | 进程/Appium/adb/status 连续健康、无重启（PIDs 自 11:19:13–14 未变；`Application stopped`=0；`logger 设置完成`=2）；主日志 2,556→3,574→3,576 行；events 23,093→25,745→26,267 全 INFO；`state.ready` 7,602→8,440→8,614；**但 PR #609 未部署 → 部署后连续性未验证** | **deferred（进程连续健康已证实；部署后连续性未验证）** |
| AC-ISSUE | 纳入开发计划的 issue 验收 | `gh issue list` / `gh pr list` | 与巡检一致 | open issues `[]`、ready-for-agent `[]`；纳入开发计划 issue 清单为空（无 issue 验收项，不适用） | **passed（已证实；不适用）** |
| AC-ARCHIVE | 制品齐全、未改代码/未提交 | 验收目录 + `git status` | 制品齐全、零改动 | 制品与报告已写；`git status --short` 仅新增未跟踪验收目录/报告；产品代码零改动；未 commit/push/merge/deploy；baseline worktree `/tmp/run69-acc-baseline` 已移除 | **passed（已证实）** |

**计数：passed 22 / deferred 5 / failed 0（27 项 AC）。**

---

## 2. 修复项验收细节（AC-PROBE-*）

探针 `probes/run69_probe.py` 替身严格按 run69 巡检现场形态建模：
- **座位 P1**：桌位节点无 `bounds` 快路径，读 `location` 抛 `StaleElementReferenceException("Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore")`；正常桌位为 6 个 `location/size` 字典节点；`expand_seats` 按钮文本「展开」/「收起」随点击切换；退避 `time.sleep` 与 `asyncio.sleep` 在探针内被记录/短路（不改生产代码）。
- **雷达 P2**：`wait_for_any_element` / `wait_for_element_clickable` 按传入 `timeout` 推进虚拟时钟，元素按 `ready_at` 出现；`handler.driver.page_source` 返回 `package="com.tencent.qqmusic"`、`text="刷歌"`、`bottom_action_btn_comment_btn` 等形态的 XML，并统计读取次数；`observability` 替身记录 `emit` 事件并落临时 run 目录。
- 经公开入口 `SeatPanelDriver.snapshot_desks()` / `expand_and_find_desk_snapshots()`、`SeatService.accompany_user()`、`QQMusicUIDriver.start_playback(PlaybackRequest(mode=RADIO, channel="radar"))` 驱动。

| 用例 | baseline `5333e03` | candidate `0faa49d` | 判定 |
|---|---|---|---|
| SEAT-STALE-TWICE-RECOVER（连续两次 stale 后恢复） | 抛 `StaleElementReferenceException … userRoot`；sleeps=[]；find_calls=1 | 返回 6 快照；sleeps=[0.5, 0.5]；find_calls=2 | **已证实（离线）** |
| SEAT-PERSISTENT-STALE（持久 stale） | 抛 `StaleElementReferenceException` | 返回 `[]`；`last_failure_reason=座位桌位节点持续被界面重绘，未能读取桌位`；sleeps=[0.5, 0.5] | **已证实（离线）** |
| SEAT-EXPAND-RESCAN-RECOVER（整批持续重绘） | 抛 `StaleElementReferenceException`；find_calls=2 | 返回 6 快照；find_calls=4；expand_clicks=1 | **已证实（离线）** |
| ACCOMPANY-REDRAW-RECOVER（`/seat` 端到端，一次重绘） | `error=Failed to accompany user Bob: … userRoot …`；E 级 `Traceback`（栈与 14:10:34 真机同框架） | `User Bob not found on any seat`；`error_has_traceback=False`；errors=[] | **已证实（离线）** |
| ACCOMPANY-PERSISTENT-STALE（`/seat` 端到端，持续重绘） | `error=Failed to accompany user Bob: … userRoot …`；E 级 `Traceback` | `error=座位桌位节点持续被界面重绘，未能读取桌位`；`error_has_traceback=False`；WARNING 同原因；errors=[] | **已证实（离线）** |
| RADAR-TIMEOUT-15VS30（始终不就绪） | ok=false；timeout=15；`page_source_reads=0`；artifact=false；obs_events=[]；warning 无 evidence；无 observability 参数 | ok=false；timeout=30；`page_source_reads=1`；artifact=true 且逐字节一致；`artifact.page_source`（`reason=radio_radar_timeout`）；warning 含 package/bytes/markers/labels/saved | **已证实（离线）** |
| RADAR-SLOW-20S（页面 20s 才渲染 `radar_song`） | ok=false；finder_now=15.0（预算耗尽） | ok=true；finder_now=20.0；track `正在播出/歌手甲`；title `O Radio` | **已证实（离线）** |
| RADAR-NO-DRIVER（取证缺口） | ok=false；无 evidence 摘要 | ok=false；warning `evidence: page_source unavailable (no driver)`；artifact=false | **已证实（离线）** |

**证据**：`evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`（探针输出含 `MODULE_FILES`，确认 baseline 加载 `/tmp/run69-acc-baseline/src/…`，candidate 加载本 worktree `src/…`；`TIMEOUT_CONST` baseline 15 / candidate 30）。

**证据边界**：以上为离线替身 DOM 差分，**不是真机验证**；真机修复路径见 `AC-P1-PROD` / `AC-P2-PROD`（均 DEFER）。

---

## 3. 远端观测与归因

- 快照 1 = 2026-12-21 **16:14:01 CST**；快照 2 = **16:19:09 CST**（间隔 **308s ≥ 5min**）；原始输出 `evidence/remote-snap1-161405.txt`、`evidence/remote-snap2-161909.txt`。
- 远端仍旧构建 `edc4b62` / `v0.355.2`；`git status --short` 仅 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未重启任何服务（快照 1→2 PIDs 完全一致）。
- 快照 1→2 增量：主日志 +2 行（W32/E1/TB1 不变；`send_playing_message` 84→86）；events +522 全 INFO（25,745→26,267）；`state.ready` 8,440→8,614（last 16:14:03→16:19:10）；`chat.log` 494→504 行；`status.json` ts 16:14:03→16:19:10，字段一致。
- **巡检末快照（15:33:11）→ 验收快照 1（16:14:01）的远端活动（非验收操作、非 PR 回归，均已归因）**：
  1. 15:48:10–15:48:40 Chainer 返房（座位 9 预约自动续约）→ `seat_check:9` → 15:48:22 W `No occupant for seat 9`（返房瞬态自愈）；静默 `/admin` 邀请 Chainer → 15:48:37 W `close_button_1` 1.5s 兜底等待 → 15:48:38 `close_button` 成功 → 15:48:39 `dismiss_admin_confirm:714 房管确认框已收起` + `close_profile_card:676 资料卡已收起`（run68 修复新 marker 再次命中）→ `command.result admin success=true`。
  2. 15:50:37 Souffle 返房（无预约）→ W `Failed to find greet button`（已知观察项，事件返回 True 自愈）。
  3. 15:54:17 / 15:54:47 / 15:57:09 W `react_to_page:584 Soul room page missing message_content anchor for 20/20/21s (anchors=['input_box_entry'])` → `press_back` → `react_to_page:652 Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page` → 随后 `floating_entry` / `collapse_seats` 风险元素处理，状态恢复 `InChatReady` + 双锚点（`state.ready` gap 81s 15:53:55→15:55:16、52s 15:34:39→15:35:31 等均 <90s，`>300=0`）。属既有 `react_to_page` 恢复逻辑（旧构建），未涉及本 PR 改动文件（`seat_panel_driver.py` / `qq_music_ui_driver.py` 表面无关，但当前构建未部署 PR）；归为观察项，供下一轮巡检评估是否单列。
  4. 15:56:42 W `sweep:553 scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` + 15:56:43 INFO `补漏锚点未找到，保留已派发账本并等待下一轮重建锚点`（`chat_backfill` 设计内降级，P2-F 已知样本），15:56:45–46 关 `input_drawer` 自愈。
  5. 15:58:45–15:58:59 Oreo 返房（座位 10 预约自动续约）→ W `No occupant for seat 10`（瞬态）；15:58:59 点击 greet 按钮成功；15:59:04–15:59:36 `/recommend`（success）、`/admin`（`你已经是管理员了`，业务拒绝）、`/seat`（`User 𝐎𝐫𝐞𝐨.！🍪 has no empty adjacent seat`，业务拒绝）。
  6. 16:05:24 `/next` success；16:05:52 / 16:07:53 `/pack` 兑换与开启福袋 success；16:08:05–16:08:37 派对福袋事件（`lucky_bag_entry` 点击成功、`refresh_online_users` 抓取成功、`online_users_close` 正常关闭）+ 16:08:18 W `react_to_page:658 No events triggered, pressed back to exit unknown page`（福袋后瞬时未知页，自愈）。
- **`data/room_state.json`**：内容 `{"expected_party_id": null}`、27 B、sha256 `71a68c27…`、mtime 12-21 10:23:52，与巡检一致（未触碰）。
- **读日志纪律自检**：只读显式 run 目录 `artifacts/20261221-111917-9aa6eb25`（events 流式）、主日志 `UShareIPlay.log`、`chat.log`、`data/room_state.json`、`config*.yaml`；`ls` 只在显式路径；**未** glob `artifacts/2026*`、**未**全量历史 grep；两次快照脚本各读取约 26 MB events+日志，单次运行约 3–5s；额外只读摘录 14:10 窗口（75 行）与新 W 上下文（170 行）。

---

## 4. 未验证 / DEFER 项

1. **AC-P1-PROD（必修项 1 真机回归）— 未验证 / DEFER**：远端仍 `edc4b62`，PR #609 未部署；**该缺陷难复现，修复路径未被真机演练**；离线探针已证实行为差分（含 `accompany_user` 端到端），但不得写成「真机已修复」。部署后需关注下一轮是否再现 `snapshot_desks` + `Error accompanying user` Traceback，并回归 `/seat` 序列。
2. **AC-P2-PROD（必修项 2 真机回归）— 未验证 / DEFER**：PR #609 未部署；`timers_running=false`（15:15:12 用户关键字停用）→ 15:00 后无 `/radio radar` 样本；**根因未确证**（慢渲染 / 未切页 / 选择器改版三选一待现场 XML 判定），15s→30s 为防御性收敛 + 取证增强；**修复路径未被真机演练**；不得写「已修复」。部署后首次失败（或成功）时核对 `artifacts/<run_id>/radar_timeout_page_source.xml` 与 WARNING `evidence:` 摘要。
3. **AC-LIVE — 未触发 / 未验证**：`driver.request_timeout=0`；`Cannot seat`=0；`cannot find input box entry after one retry`=0；`input_box_entry … 10 seconds`=0；`sent:false`=0；无 57 字符消息。
4. **AC-CONTENTION — 已证实按纪律执行；因果未证实**（无主机监控数据）。
5. **AC-PROD — 部署后运行态连续性未验证**：本节点未合并/未部署；已证实巡检末快照 15:33:11 → 验收快照 16:14:01 → 快照 2 16:19:09 进程连续健康（无重启、无停机、events 全 INFO），但本轮观测窗内出现 12 条新 W（全部事件驱动、自愈，见 §3），其中 `react_to_page` 缺 `message_content` 锚点 3 次为既有行为观察项。
6. 既有观察项（不升级）：`No occupant for seat 9/10`（返房 `seat_check` 瞬态，本轮 +2）；`close_button_1` 1.5s 兜底等待（`/admin` 邀请成功路径，+1）；`Failed to find greet button`（+1）；`react_to_page` 缺 `message_content` 锚点 + `press_back`（新增 7 条，3 次事件，自愈）+ 16:08:18 `No events triggered`（+1）；`chat_backfill` 最大滑动次数 + 补漏锚点保留账本（+1）；`/admin` 已管理员（+1）与 `/seat` 无相邻空位（+1）业务拒绝；`14:10:34` stale Traceback 仍为历史唯一 Traceback。
7. ruff：3 个改动 src 文件共 124 条存量 finding；**新增 2 条 BLE001**（`qq_music_ui_driver.py:1166`、`:1180` 取证 `except Exception`）如实披露，未阻断。

---

## 5. 对「是否可合并并部署」的建议：**GO（条件性）**

1. **可合并（GO）**：本地 baseline/candidate 差分证明 P1 从「2 次即时重试 → 第二次 stale 抛异常 → `accompany_user` Traceback E + 失败」变为「3 次尝试 + 0.5s 退避 + 过期句柄清理；持久 stale 返回 `[]` + 可读原因、重扫 2 轮、最终可读扫描失败 + 单条 WARNING、无 Traceback」；P2 从「15s 超时无现场」变为「30s 预算 + `page_source` 摘要 + `radar_timeout_page_source.xml` + `artifact.page_source` 事件」；定向 111 passed、相关 213 passed、architecture 31 passed、全量 3364 passed、PR #609 CI `Test pass 5m28s` 且 OPEN/MERGEABLE/CLEAN；差分仅 6 个预期文件，无遗留物改动；无关联 issue；PR 范围无 failed 项。
2. **合并方式**：**squash**（2 提交：`a5936fe` + `0faa49d`）。
3. **部署条件**：远端当前健康（两次快照 PIDs 未变、Appium 200/ready、adb 双设备探活 rc=0、`InChatReady` + 双锚点、锁平衡、events 全 INFO、`Traceback=1` 仅 14:10 旧构建历史）；部署前确认远端仍无新增 `driver.reinit.error`/`recovery.failed`/`state.ready` 异常空窗；关注 15:54–15:57 `react_to_page` 缺 `message_content` 锚点 3 次（旧构建既有行为，自愈，与 PR 改动无交集）。
4. **部署后必须复核**：
   - **P1**：下一轮出现 `/seat`（`accompany_user`）时确认无 `snapshot_desks` 二次 stale → `Error accompanying user` Traceback；若持续重绘应看到可读扫描失败（`座位桌位节点持续被界面重绘，未能读取桌位`）而非 Traceback；`退避后就地重找再读` 为 DEBUG 级，恢复成功不刷 W。
   - **P2**：下一轮 15:00 `keyword_15`（若 Timer 被重新启用）或受控静默 `/radio radar` 时确认：成功则 `Playback started: mode=radio`；失败则读取 `Radar page did not become ready within 30s … evidence: …` 与 `artifacts/<run_id>/radar_timeout_page_source.xml`（`package` / `刷歌` / `bottom_action_btn_comment_btn` / 可见文案）判定「停在首页（点击未切页）/ 雷达页已渲染但选择器不匹配 / 慢渲染 >30s」，再决定后续修复（选择器或点击重试）。
   - **run68 延续**：`close_profile_card:676 资料卡已收起` / `_ensure_closed:734` / `press_back` + `sender_nickname disappeared dynamically` 维持（本轮 14:10 独立复核已证实；11:46 / 12:52 / 15:48 复现）。
   - 复核 `AC-LIVE` / `AC-PROD`。
5. **本节点边界**：**未合并、未部署、未改产品代码、未提交**；验收制品与报告保持未跟踪，由收尾节点统一 `git add`/`commit`。

---

## 6. 证据清单

- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-21-run69-seat-retry-radar-timeout/`
  - `acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`
  - `probes/snapshot-probe.sh`（sha256 `d0e6b50b…`）、`probes/run69_probe.py`（sha256 `8205d804…`）
  - `evidence/remote-snap1-161405.txt`、`evidence/remote-snap2-161909.txt`、`evidence/remote-window-1410.txt`、`evidence/remote-postpatrol-w-context.txt`、`evidence/remote-run68-markers.txt`
  - `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`
  - `evidence/pytest-targeted.txt`、`evidence/pytest-related.txt`、`evidence/pytest-architecture.txt`、`evidence/pytest-full.txt`
  - `evidence/diff-scan.txt`、`evidence/local-main-check.txt`、`evidence/artifact-sha256.txt`、`evidence/final-git-status.txt`
- 远端取证脚本与输出：`/tmp/run69_accept_snap.sh`（11,831 B，sha256 `d0e6b50b…`）、`/tmp/run69_accept_snap1.out`、`/tmp/run69_accept_snap2.out`、`/tmp/run69_accept_window1410.out`、`/tmp/run69_accept_ctx.out`；未覆盖/删除历史 `/tmp/run6x_*`、`/tmp/run67_*`、`/tmp/run68_*`。

> 报告结束：run69 验收判定 **PASS-with-DEFER**（AC passed 22 / deferred 5 / failed 0）；PR #609 离线差分与回归护栏通过、CI CLEAN、远端旧构建观测窗健康；独立复核确认 run68 P1 修复真机路径已生效（`AC-FIX-REGRESSION` 转已证实）；P1/P2 修复构建未被真机演练（未部署；P1 该缺陷难复现，P2 根因未确证）且 `AC-LIVE`/`AC-CONTENTION`/`AC-PROD` 维持 DEFER；建议 **GO（条件性）**：squash 合并后部署并回归 `/seat` 与 `/radio radar`。
