# run66 黑盒验收报告（PR #607 · 座位检查公屏消息延后至资料卡关闭后发送）

- Run id：`run_4b5ddb186f80`；轮次：run66（2026-12-21 CST）。
- 本节点：task `task_a83e93334b07` / dispatch `ctx_638b3f1c5b0a`（验收 worker）。
- 被测对象：PR **#607** `fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`
  - 链接：https://github.com/forchain/UShareIPlay/pull/607
  - head：`93ddf9baa5e59c85127cde895599bd87b9d01ae7`（分支 `fix/occupied-seat-screen-message-defer`；2 提交：`b592034` 代码 + `93ddf9b` 修复报告 → **合并须 squash**）
  - base：`ef088d2f97b4de35a97b09fbd59fad4705671ac1`（`origin/main`）；PR OPEN / MERGEABLE / CLEAN；CI `Test pass 5m50s`；body 无 `Closes`（本轮无关联 issue）
  - 修复报告：`docs/patrol/run66-fix-report.md`；巡检：`docs/patrol/run66-patrol-report.md` §6.2/§7（判定 A，唯一必修项 P2-C）
- 方法：`/blackbox-acceptance-gate` 降级黑盒（任务书要求单 worker、不启动子 agent）：自写独立探针 `probes/run66_probe.py` 在 baseline（`origin/main` @ `ef088d2`）与 candidate（PR head `93ddf9b`）两个独立 worktree 用同一脚本差分；R1 静态结构 + 新用例修复前失败/修复后通过；R2 降级路径静态 + 测试；本地定向/座位切片/架构/全量 pytest；只读 PR/issue；远端 `herdr --machine ushare-play-103` 三次只读快照（01:04:47 / 01:09:53 / 01:17:18 CST）及追加只读观察（01:10–01:12 CST）。**未改产品代码、未合并、未部署、未投递机器人命令、未提交。**
- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/`（`acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/run66_probe.py`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定（PR #607 代码验收）** | **PASS-with-DEFER（PASS）** |
| AC 计数 | **passed 16 / deferred 3 / PR-scope failed 0（总 19 PR 范围项）+ 环境异常 1（AC-REMOTE-INCIDENT，非 PR 回归，已自愈，总 20）**；deferred：`AC-LIVE`、`AC-CONTENTION`、`AC-PROD` |
| 必修项 P2-C 修复行为（R1） | **本地差分已证实**：三条公屏消息分支在 baseline 全部「资料卡仍挂载时发送 → `blocked_send_attempts=1` → `sent:false`」，candidate 全部「资料卡关闭后发送 → `blocked_send_attempts=0` → `sent:true`」；`Cannot seat Chainer: Seat 9 occupied by higher level user`（57 字符）与巡检真机样本精确一致；新回归用例 baseline `1 failed`（`AssertionError: 资料卡打开期间不应尝试发送公屏消息`）/ candidate `1 passed`；R1 静态结构符合（`screen_message` 收集 + `async with` 外发送） |
| 旧 P2-C 降级路径（R2） | **已证实未破坏**：`soul_handler.py` / `message_dispatch.py` 相对 base 无改动；`send_message` 一次重试 + 找不到输入框返回 `message not sent` 原样保留；`tests/test_soul_handler_chat_window.py` **18 passed** |
| 基础功能（快照 1→2） | **窗口内已证实未受影响**：远端旧构建 `894e6185` 两次快照健康（PIDs 不变、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock` 73/73、`queue_size=0`、`Traceback=0`、events 全 INFO、`state.ready` max gap 87s、无 >90s/>300s gap） |
| 真机路径 | **未验证**：**该缺陷难复现，修复路径未被真机演练**（远端仍 `894e6185`，修复未部署；不判「已修复」） |
| **远端环境异常（新发现，已自愈）** | 快照 2 之后（01:09:06 CST 起）旧构建出现 **ADB 设备链路超时**：无线设备 `goldens-galaxy-note9…:5555` 的 `adb shell getprop`（60s）/`dumpsys media_session`（20s）连续超时 → `driver.reinit.error` ERROR ×4、`recovery.failed` ERROR ×4、`_init_driver` ERROR ×4、主日志 **E=4**、`status.json` ts 停在 01:10:12、`state.ready` 空窗 253s（01:10:12→01:14:25）。**01:14:18 uiautomator2 会话重建、attempt 5 成功（`reinit.ok=2`/`recovery.reinitialized=2`）、01:14:25 `state.ready` 恢复**；快照 3（01:17:18）状态健康（`InChatReady`+双锚点、`ui_lock=unlocked`、`queue_size=0`、锁 74/74、`Traceback=0`、W14/E4、`driver.request_timeout=0`）。SharePlay PID 未变（未重启），无人工干预。**非 PR #607 回归**（修复未部署，且故障 01:09:06 发生在快照 1 健康之后、指向 ADB/设备链路）；但链路可能复发，**部署前需确认稳定** |
| **是否可合并并部署** | **GO（条件性）**：PR #607 可 squash 合并；远端已于 01:14:25 自愈，**部署前确认 ADB 设备链路稳定（无新增 `driver.reinit.error`/`recovery.failed`、`state.ready` 持续推进）**；部署后复核 `AC-LIVE` 与 `AC-PROD` |

> 一句话：**PR #607 在本地 baseline/candidate 独立探针上把 run66 唯一必修项 P2-C 的根因（座位检查在资料卡打开期间同步发公屏消息）收住了——三条分支从「卡挂载时发送 → `sent:false`」变为「卡关闭后发送 → `sent:true`（含 57 字符 `Cannot seat Chainer: Seat 9 occupied by higher level user`）」，新回归用例 baseline 失败/candidate 通过，R2 一次重试降级原样保留（18 passed），无遮挡发送尝试、锁/面板/顺序不变量保持；定向 7 passed、7 文件切片 174 passed、architecture 31 passed、全量 3356 passed、PR CI `Test pass 5m50s` 且 CLEAN/MERGEABLE、差分仅 3 个预期文件；远端旧构建三次只读快照（01:04:47 / 01:09:53 / 01:17:18 CST）未部署修复：快照 1/2 健康，01:09:06 起无线设备 ADB 链路超时引发 `recovery.failed` ERROR ×4 与 253s 就绪空窗（环境/设备链路问题，非 PR 回归），01:14:25 自愈、01:17:18 状态健康；真机修复路径因未部署未被演练且 `driver.request_timeout=0`（DEFER），故判定 PASS-with-DEFER，建议 GO（条件性）：先 squash 合并，确认远端 ADB 链路稳定后部署并复核真机样本。**

---

## 1. AC 清单与结果（19 条：15 passed / 3 deferred / 1 环境异常）

| AC 编号 | 描述 | 方法 | 期望 | 实测 | 结论（已证实/推断/未验证） |
|---|---|---|---|---|---|
| AC-DIFF | 差分仅预期文件；配置/脚本未改；无新增轮询日志/`getattr` | `git diff ef088d2..HEAD` + 新增 src 行扫描 + `py_compile` | 仅 3 个预期文件；diff --check 干净 | 3 文件（295+/24-：`use_cases.py`、`test_seat_check.py`、`run66-fix-report.md`）；`diff --check` clean；新增 src 行仅两条既有 `logger.info` 随缩进移动；无 `getattr`；`py_compile` exit 0 | **passed（已证实）** |
| AC-FIX-P2C | 同级占座分支 `Cannot seat ...`（57 字符）在资料卡关闭后发送，卡挂载期间无发送 | baseline/candidate 同探针 `AC-FIX-P2C` | candidate `blocked=0`、发送时 `card_attached=false`、`sent:true`；baseline 复现 | baseline：`blocked_send_attempts=1`，`Cannot seat Chainer: Seat 9 occupied by higher level user` 在 `card_attached=true` 发送、`sent:false`；candidate：`blocked_send_attempts=0`，发送时 `card_attached=false`、`sent:true`（len 57） | **passed（已证实）** |
| AC-FIX-NONAME | 资料卡打开但昵称未渲染 → `Failed to verify occupant on seat 9` 延迟到卡关闭后 | 同探针 `AC-FIX-NONAME` | candidate 卡关闭后发送、`sent:true` | baseline：`blocked=1`、卡挂载时发送、`sent:false`（len 35）；candidate：`blocked=0`、卡关闭后发送、`sent:true` | **passed（已证实）** |
| AC-FIX-MANAGE | `click_seat_off_button` 失败 → `Unable to manage seat 9 for Chainer` 延迟到卡关闭后 | 同探针 `AC-FIX-MANAGE` | candidate 卡关闭后发送、`sent:true` | baseline：`blocked=1`、卡挂载时发送、`sent:false`；candidate：`blocked=0`、卡关闭后发送、`sent:true`（len 35） | **passed（已证实）** |
| AC-FIX-INVARIANT | 卡关闭先于发送、同级不点 `seat_off`、`Welcome` 在卡前、UI 锁释放、面板收起 | 探针 3 用例字段 | 全部不变量成立 | 三例：`card_attached_final=false`、`back_sources=["seat_flow"]`、`collapse_calls=1`、`ui_lock_locked_after=false`；同级 `seat_off_clicked=false`；`Welcome Chainer!` 在 `card_attached=false` 时发送 | **passed（已证实）** |
| AC-REGRESS-SEAT | 座位检查定向回归 | candidate `pytest tests/test_seat_check.py -q` | 0 failed | **7 passed in 0.21s**；7 文件座位切片 **174 passed in 37.30s** | **passed（已证实）** |
| AC-REGRESS-ARCH | 架构护栏 | candidate `pytest tests/test_architecture_boundaries.py -q` | 0 failed | **31 passed in 0.87s** | **passed（已证实）** |
| AC-REGRESS-FULL | 候选全量 pytest | candidate `pytest -q` | 0 failed / exit 0 | **3356 passed in 304.81s**，`FULL_EXIT=0` | **passed（已证实）** |
| AC-CI | PR #607 CI 与可合并性 | `gh pr checks/view 607` | Test pass / CLEAN | `Test pass 5m50s`（run 50653687087）；OPEN/MERGEABLE/CLEAN；head `93ddf9b`；base `ef088d2` | **passed（已证实）** |
| AC-SCOPE | PR 范围/提交/无关联 issue | `gh pr view` + issue/PR 查询 | 无关联 issue；无其他 open PR | 2 commits（合并须 squash）；open issues `[]`；ready-for-agent `[]`；open PR 仅 #607；无 `Closes` | **passed（已证实）** |
| AC-REMOTE-HEALTH | 远端两次只读快照（间隔 306s）：PIDs 不变、HEAD 未变（未部署）、Appium 200/ready、adb 双设备、日志推进 | 快照 1（01:04:47）/ 快照 2（01:09:53 CST） | PID 不变、200/ready、双设备、日志推进 | PIDs 不变（SharePlay `3905043/3905078/3905081`、Appium `2880692/2880695`、uiautomator2 `3907489`）；HEAD `894e6185` / v0.353.2；Appium 200/ready v2.13.1；adb 双 `device`；主日志 1306→1308 行、chat 156 行（mtime 未变，低活动） | **passed（已证实，观测窗口内）** |
| AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/room_state/遗留物/Traceback | 两次快照 `status.json`、events、主日志、sha256 | `InChatReady`+双锚点、party_id 一致、锁平衡、`Traceback=0` | 两次均 `InChatReady` + `[message_content,input_box_entry]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`ui_lock 73/73`、`chat_backfill 16/16`、`end_held=0`、`over=0`、`under=0`、`TB_IN_LOCK=0`；`Traceback=0`；room_state 27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36 未变；遗留物 ` M appium.sh`、`?? 200/260/300` 未变；`config.local.yaml` 2258 B / 12-15 23:52:03；`http_timeout: 90` | **passed（已证实，观测窗口内）** |
| AC-REMOTE-EVENTS | 观测窗口内 events 全 INFO、无新 W/E/TB、`driver.request_timeout=0`、`state.ready` 无 >90s/>300s gap | 两次快照流式统计 | 无新增异常 | 快照 1：total 15,966 全 INFO；快照 2：16,378 全 INFO（快照时口径）；主日志两次 W13/E0/TB0；`driver.request_timeout=0`；`recovery.reinitialized/failed/retry/retry_failed/no_retry` 快照时 1/0/1/0/0；`state.ready` 5,279→5,416（last 01:04:48→01:08:44，max gap 87s，`>90=0`、`>300=0`）；`state.snapshot` 5,292→5,429（双锚点、only input_box_entry 5、空 8）；快照 2 已捕获 01:09:06 的 `driver.reinit.start`（INFO，进行中） | **passed（已证实，观测窗口内）** |
| AC-REMOTE-CHAIN | 聊天/播放/命令链路未受影响 | 主日志 `Playback*`、chat.log、events `command.*`/`queue.*`/`screen` | 链路在位、结果可解释、无新失败 | `Playback started=2` / `failed=0` / `rejected=2`（业务保护）；`send_playing_message` 70→72；`command 15/15/15`（12 ok / 3 业务拒绝：playlist/singer「正在播放歌单」保护）；`command.retry=0`；`queue.drain 11/11`；`screen 12`（10 true / 2 false，仍为旧构建 22:53:41 / 22:54:24 已知 P2-C）；`Triggering timer=7`（23:00/00:00/01:00 准点） | **passed（已证实）** |
| AC-R2-FALLBACK | 旧 P2-C 降级路径未被破坏（R2） | 静态 diff + `pytest tests/test_soul_handler_chat_window.py -q` | 一次重试仍在；找不到输入框返回 `message not sent` | `soul_handler.py`/`message_dispatch.py` 相对 base 无改动；`send_message` 二次 `wait_for_element_clickable`、WARNING `cannot find input box entry after one retry, message not sent`、`{'error': 'cannot find input box entry, might be in loading'}` 原样保留；**18 passed in 2.95s**（含一次重试用例与 genuinely-missing 降级用例） | **passed（已证实）** |
| AC-REMOTE-INCIDENT | 快照后追加只读观察：远端 ADB 设备链路故障记录/归因/恢复 | 只读 events/主日志/status/adb devices（01:10–01:17 CST，含快照 3） | 记录新 ERROR/恢复失败并归因 | 01:09:06 `driver.reinit.start`（get_current_song_info/blocked 20.191s）→ 01:10:12~01:13:24 共 4 次 attempt 失败（`getprop` 60s / `dumpsys media_session` 20s 超时；duration 66.2s / 62.1s / 63.2s / 64.1s；`driver.reinit.error` ERROR ×4、`recovery.failed` ERROR ×4、`_init_driver` ERROR ×4）→ 01:14:18 uiautomator2 会话重建（PID 3907489→3950433）→ 01:14:25 attempt 5 成功（`reinit.ok=2`/`recovery.reinitialized=2`），`state.ready` 恢复（253s gap，01:10:12→01:14:25）；快照 3（01:17:18）：主日志 W14/E4/TB0、events 16,684（ERROR 8 / WARNING 4）、`driver.request_timeout=0`、`InChatReady`+双锚点、`ui_lock 74/74`、`queue_size=0`、`status.json` ts 01:17:18、SharePlay PIDs 未变、无人工干预 | **failed → 已自愈（已证实；环境/设备链路，非 PR #607 回归）** |
| AC-LIVE | run65 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + 真机修复路径演练 | 核对远端 HEAD 与事件 | 真实样本 | 远端仍 `894e6185`（修复未部署）；`driver.request_timeout` 仍为 **0**；无 `Cannot seat ...` 新样本；`screen sent:false` 仍仅旧构建 2 条；**该缺陷难复现，修复路径未被真机演练**（不得写「已验证」） | **deferred（未验证）** |
| AC-CONTENTION | run65 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律 | 可证实/排除 | 巡检报告 §4：仅 4 个列出 run 目录、流式 140,719 行 / ~28.7 MiB / ~3.3s、未全量扫 `artifacts/2026*`；本轮验收也仅读当前 run 目录与主日志/chat（流式）。无主机监控数据，因果**未证实** | **deferred（推断/未证实）** |
| AC-PROD | run65 DEFER 复核：合并/部署后运行态复核 | 阶段限制 | 部署后两次快照 + 样本 | 验收阶段禁止合并/部署，未执行 | **deferred（未验证）** |
| AC-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | 目录 + `git status` | 制品齐全、无产品改动、无提交 | 制品与 `docs/patrol/run66-accept-report.md` 已写；`git status` 仅新增未跟踪验收目录/报告；产品代码零改动；未 commit/push/merge/deploy；baseline worktree 已移除 | **passed（已证实）** |

**计数：passed 16 / deferred 3 / PR-scope failed 0（19 项）+ 环境异常 1（AC-REMOTE-INCIDENT，非 PR 范围，已自愈）= 20 项**

---

## 2. 关键证据摘要

### 2.1 baseline vs candidate 差分（同一探针 `probes/run66_probe.py`）

```text
# baseline origin/main ef088d2 (PRE-FIX)
AC-FIX-P2C    blocked=1 sends=[("Welcome Chainer!", card=False), ("Cannot seat Chainer: Seat 9 occupied by higher level user", card=True)]  screen=[len16 sent=True, len57 sent=False]
AC-FIX-NONAME blocked=1 sends=[("Welcome Chainer!", False), ("Failed to verify occupant on seat 9", True)]  screen=[len16 sent=True, len35 sent=False]
AC-FIX-MANAGE blocked=1 sends=[("Welcome Chainer!", False), ("Unable to manage seat 9 for Chainer", True)] screen=[len16 sent=True, len35 sent=False]
# 三例均：card_attached_final=False, seat_off_clicked=False, back_sources=["seat_flow"], collapse_calls=1, ui_lock_locked_after=False

# candidate PR head 93ddf9b (PASS)
AC-FIX-P2C    blocked=0 sends=[("Welcome Chainer!", False), ("Cannot seat Chainer: Seat 9 occupied by higher level user", False)]  screen=[len16 sent=True, len57 sent=True]
AC-FIX-NONAME blocked=0 sends=[("Welcome Chainer!", False), ("Failed to verify occupant on seat 9", False)]  screen=[len16 sent=True, len35 sent=True]
AC-FIX-MANAGE blocked=0 sends=[("Welcome Chainer!", False), ("Unable to manage seat 9 for Chainer", False)] screen=[len16 sent=True, len35 sent=True]
```

- 证据：`evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`。
- 关键对齐：baseline 复现的 57 字符消息 `Cannot seat Chainer: Seat 9 occupied by higher level user` 与 run66 巡检真机 `message.dispatch.screen {"message_len": 57, "sent": false}` ×2 精确一致；candidate 发送时资料卡已关闭（`card_attached=false`）、无遮挡发送尝试、`sent:true`。
- **R1 静态 + 单测补充**：baseline 在 `async with avatar_card(...)` 内直接 `_send_screen_message` 三处；candidate 用 `screen_message: Optional[str] = None` 收集并在 `async with` 退出后 `if screen_message: self._send_screen_message(screen_message)`（`evidence/r1-r2-static-evidence.txt`）。把 candidate 的 `tests/test_seat_check.py` 复制到 baseline 运行新用例 `test_occupied_seat_screen_message_waits_for_avatar_card_to_close` → **`1 failed`**（`AssertionError: 资料卡打开期间不应尝试发送公屏消息`，exit 1，`evidence/r1-newtest-baseline.txt`）；candidate 运行同一用例 → **`1 passed in 0.09s`**（exit 0，`evidence/r1-newtest-candidate.txt`）。
- **R2 降级路径补充**：`git diff ef088d2..HEAD -- .../soul_handler.py .../message_dispatch.py` 为空（未改动）；`send_message` 保留「`wait_for_element_clickable('input_box_entry')` 失败 → `ensure_chat_window_closed()` 再等一次 → 仍失败则 WARNING `cannot find input box entry after one retry, message not sent` 并返回 `{'error': 'cannot find input box entry, might be in loading'}`」；`pytest tests/test_soul_handler_chat_window.py -q` → **18 passed in 2.95s**（`evidence/r2-soul-handler-retry.txt`）。

### 2.2 测试与 CI

| 类别 | 结果 | 证据 |
|---|---|---|
| `tests/test_seat_check.py` | **7 passed in 0.21s** | `evidence/pytest-seat-check.txt` |
| 7 文件座位切片 | **174 passed in 37.30s** | `evidence/pytest-seat-targeted.txt` |
| `tests/test_architecture_boundaries.py` | **31 passed in 0.87s** | `evidence/pytest-architecture.txt` |
| `tests/test_soul_handler_chat_window.py`（R2 降级） | **18 passed in 2.95s** | `evidence/r2-soul-handler-retry.txt` |
| R1 新回归用例（baseline `ef088d2` vs candidate `93ddf9b`） | baseline **1 failed**（`AssertionError: 资料卡打开期间不应尝试发送公屏消息`）；candidate **1 passed** | `evidence/r1-newtest-baseline.txt`、`evidence/r1-newtest-candidate.txt` |
| 全量（candidate） | **3356 passed in 304.81s** / `FULL_EXIT=0` | `evidence/pytest-full-candidate.txt` |
| PR #607 CI | `Test pass 5m50s`（run 50653687087）；OPEN/MERGEABLE/CLEAN；head `93ddf9b` | `evidence/pr-and-issue-metadata.txt` |
| issue/PR 查询 | open issues `[]`、ready-for-agent `[]`、open PR 仅 #607、`closingIssuesReferences=[]` | 同上 |

### 2.3 远端三次只读快照（01:04:47 / 01:09:53 / 01:17:18 CST；前两次间隔 306s；旧构建 `894e6185` / `v0.353.2`，修复未部署）

- 快照 1（2026-12-21 01:04:47 CST）与快照 2（01:09:53 CST）：HEAD `894e6185` / main / `v0.353.2`；`git status --short` 遗留物 ` M appium.sh`、`?? 200/260/300` 两次一致；PIDs 完全不变（SharePlay `3905043/3905078/3905081`、Appium `2880692/2880695`、uiautomator2 `3907489`）；Appium HTTP 200 / `ready:true` v2.13.1；adb 双设备 `device`。
- 主日志：1,306 → 1,308 行（120,854 → 121,103 B；mtime 01:02:54 → 01:08:31），两次均 D535 I692→694 NONE37 C29 **W13 E0**、`Traceback=0`；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=2`、`_on_driver_reinit=1`、`初始化 Appium Remote Driver 失败=0`、`Failed to write observability event=0`、`wall-clock budget=0`、`bounded_connection=0`、`observability-writer=0`；W 明细与巡检一致（无新增）。
- chat.log：156 行 / 12,205 B（两次 mtime 01:04:26，观察窗内无新聊天消息，低活动窗口）。
- 锁：两次均 `ui_lock_acq=73 rel=73 end_held=0 over=0 under=0`、`chat_backfill 16/16`、`LOCK_WE=8`、`LOCK_C=21`、`TB_IN_LOCK=0`。
- `status.json`：ts `2026-12-21T01:04:46+08:00` → `01:08:44+08:00`；均 `InChatReady`、`anchors=["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`foreground_app=Soul`、`timers_running=true`。
- events（`artifacts/20261220-220429-da1c68d2`）：total 15,966 → 16,378（快照时均全 INFO）；`driver.request_timeout=0`；`driver.init.start/ok=1/1`；`driver.reinit.start=1→2`、`ok=1`、`error=0`（快照 2 新增的 01:09:06 start 为进行中恢复）；`recovery.reinitialized/failed/retry/retry_failed/no_retry` 快照时 1/0/1/0/0；`command 15/15/15`（12 ok / 3 业务拒绝）；`queue.drain 11/11`；`message.dispatch.screen=12`（10 true / 2 false，仍为旧构建 22:53:41 / 22:54:24）；`state.ready 5,279→5,416`（max gap 87s，`>90=0`、`>300=0`）；`state.snapshot 5,292→5,429`（双锚点、only input_box_entry 5、空 8）。
- `data/room_state.json`：27 B / sha256 `71a68c27…` / mtime 12-20 10:23:36 未变；`config.local.yaml` 2258 B / 12-15 23:52:03；`config.yaml:719 http_timeout: 90`。
- **快照 3（01:17:18 CST，故障自愈后复核）**：HEAD 仍 `894e6185` / v0.353.2，遗留物不变；SharePlay PIDs `3905043/3905078/3905081` 未变、Appium `2880692/2880695` 未变；uiautomator2 PID 变为 `3950433`（01:14:18 会话重建）；Appium HTTP 200/ready；adb 双设备 `device`；主日志 1,389 行 / 130,412 B（mtime 01:17:09），D540 I704 NONE97 C30 **W14 E4**、`Traceback=0`（新增 4 E 为 `_init_driver:492 初始化 Appium Remote Driver 失败`，新增 1 W 为 01:14:25 `Failed to get song info: Failed to get playback info`）；chat 160 行 / 12,544 B（mtime 01:14:55）；锁 `ui_lock 74/74 end_held=0 over=0 under=0`、`chat_backfill 16/16`、`LOCK_WE=8`、`LOCK_C=22`、`TB_IN_LOCK=0`；`status.json` ts `01:17:18`：`InChatReady` + 双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id `FM15321640`×2、`timers_running=true`；events total 16,684（INFO 16,672 / ERROR 8 / WARNING 4），`driver.reinit.start/ok/error=6/2/4`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=2/4/2/0/0`、`driver.request_timeout=0`、`state.ready 5,513`（last 01:17:18，max gap 253.0s [01:10:12→01:14:25]，`>90=1`、`>300=0`）；`message.dispatch.screen=12`（10 true / 2 false 旧构建）；room_state sha `71a68c27…` 未变。
- 证据：`evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`、`evidence/remote-snap3.txt`。

### 2.4 快照 2 之后追加观察：远端 ADB 设备链路故障（环境异常，非 PR 回归；01:14:25 自愈）

```text
2026-12-21T01:09:06+08:00 INFO    driver.reinit.start   get_current_song_info/read blocked_seconds=20.191 attempt_index=1
2026-12-21T01:10:12+08:00 ERROR   driver.reinit.error   duration_ms=66158  adb shell getprop ro.build.version.release timed out after 60000ms
2026-12-21T01:10:12+08:00 ERROR   recovery.failed       dumpsys media_session timed out after 20000ms; blocked_s=20.191 dispatch_s=0.0 elapsed_s=86.349
2026-12-21T01:10:13+08:00 WARNING driver.reinit.start   get_page_source/read attempt_index=2
2026-12-21T01:11:15+08:00 ERROR   driver.reinit.error   duration_ms=62146  adb shell getprop ... timed out after 60000ms
2026-12-21T01:11:15+08:00 ERROR   recovery.failed       NoSuchDriverError: A session is either terminated or not started; elapsed_s=62.152
2026-12-21T01:11:15+08:00 WARNING driver.reinit.start   get_page_source/read attempt_index=3
```

- 01:12:14 CST 只读检查：主日志等级 D535 I694 NONE37 C29 **W13 E2**（E 由 0→2）；`status.json` ts 停在 `01:10:12`；`state.ready` last `01:08:44`，空窗 ≥210s 且仍在增长；`adb devices -l` 仍列出 `emulator-5554 device` 与 `goldens-galaxy-note9…:5555 device`，但设备 shell 命令超时；SharePlay/Appium/uiautomator2 PID 均未变、无重启；验收未做任何干预（未 `adb connect`、未重启、未改文件）。
- 后续（快照 3，01:17:18 CST）：01:12:18 / 01:13:24 又失败 2 次（共 4 次 `driver.reinit.error` + 4 次 `recovery.failed` ERROR，attempt 3/4 均为 WARNING）；**01:14:18 uiautomator2 会话重建（PID 3907489→3950433），attempt 5 成功（`driver.reinit.ok=2`、`recovery.reinitialized=2`），01:14:25 `state.ready` 恢复**；`state.ready` gap = **253.0s**（01:10:12→01:14:25，`>90=1`、`>300=0`）；快照 3 状态健康（见 §2.3 / AC-REMOTE-INCIDENT），但主日志历史计数变为 **W14 E4**，`driver.request_timeout` 仍为 0。SharePlay 进程未重启、验收全程无人工干预。
- 归因：故障指向 **ADB/设备链路（无线 Tailscale 设备 shell 超时）**，与 PR #607 代码无关（修复未部署；01:04:47 快照 1 健康，事件发生在 01:09:06 之后，期间仅发生本地只读操作/远端只读快照）。
- 证据：`evidence/remote-postsnapshot-incident.txt`（故障期只读输出）、`evidence/remote-snap3.txt`（自愈后快照）。

---

## 3. 未验证 / 推断 / 残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| 真机修复路径（资料卡关闭后发送 `sent:true`、无 `input_box_entry` 2×10s 等待、无 `sent:false`、无 44–45s 就绪空窗） | **未验证 / DEFER** | **该缺陷难复现，修复路径未被真机演练**：远端仍 `894e6185`，修复未部署；验收阶段禁止部署/重启/人工触发。已用同脚本 baseline/candidate 差分 + 定向/切片/架构/全量测试覆盖修复机制，并以两次远端只读快照确认基础功能在故障前正常。部署后由部署节点/下一轮巡检复核 AC-LIVE：同场景 `Cannot seat ...` 发出且 `sent:true`、`send_to` marker 为 0。**不得写「真机已修复/已彻底验证」。** |
| 资料卡关闭（`press_back` + 0.2s settle）到输入框可点击的真机时序 | **未验证** | 探针为本地替身 DOM；真机收起动画可能更慢，现有 `soul_handler` 10s 等待 + 一次重试仍作兜底；需部署后样本确认。 |
| 另两个延后分支（`Failed to verify occupant on seat N`、`Unable to manage seat N`） | 本地差分已证实 / 真机未验证 | 三条分支均已由 baseline/candidate 差分证实；无真机样本。 |
| 远端 ADB 设备链路故障（01:09:06 起，01:14:25 自愈） | **已证实（环境异常）/ 已自愈但可能复发** | 连续 `getprop`/`dumpsys` 超时 → `driver.reinit.error` ERROR ×4、`recovery.failed` ERROR ×4、`_init_driver` ERROR ×4、就绪空窗 253s；01:14:18 uiautomator2 会话重建，01:14:25 `recovery.reinitialized`，01:17:18 状态健康（`InChatReady`+双锚点、锁 74/74、`Traceback=0`、`driver.request_timeout=0`）；SharePlay 进程未重启；部署前需运维/部署节点确认 Tailscale/无线 ADB 链路稳定（观察是否再出现 `driver.reinit.error`/`recovery.failed`）；本验收未干预。 |
| 127.3s/222.3s/391s 与巡检脚本争用因果（run65 AC-CONTENTION） | **推断 / 未证实** | run66 巡检报告 §4 已按纪律执行（4 个列出 run 目录、流式、~3.3s）；无主机监控数据，仍无法证实或排除。 |
| 合并/部署后运行态（run65 AC-PROD） | **未执行 / DEFER** | 验收阶段禁止合并/部署；PR #607 保持 OPEN（head `93ddf9b`，CI pass，CLEAN/MERGEABLE，2 提交须 squash）。部署后需复核 HEAD/PID/Appium/adb/日志/状态/真实 P2-C 样本。 |
| 观察窗为低活动窗口 | 说明 | 01:04:47→01:09:53 主日志仅 +2 条 I、chat 无新增；链路「在线」性以既有记录 + 快照不改 PIDs + `state.ready` 推进佐证。 |
| 观察项未验证（沿巡检，不做本轮修复） | 未验证 | `avatar_card` E、`react_to_page` 未知页 ×2、`click_element_at` stale skip、D 级 `Online users count mismatch`/`room_name_in_dialog`、`driver.request_timeout`/bounded watchdog 无样本、M2/M3、W1、P2-A/B/D/E/F、run59 跨批去重、#596、脚本化真机 E2E 等；本轮不宣称已修复。 |

---

## 4. 对「是否可合并并部署」的建议：**GO（条件性）**

1. **可合并（GO）**：本地 baseline/candidate 差分证明 run66 必修项 P2-C 的三条公屏消息分支均从「资料卡挂载时发送 → `blocked_send_attempts=1` / `sent:false`」变为「资料卡关闭后发送 → `blocked_send_attempts=0` / `sent:true`」，57 字符消息与真机样本精确一致；R1 新回归用例 baseline 失败/candidate 通过、静态结构符合；R2 降级路径未改（18 passed）；不变量保持；定向 7 passed、7 文件座位切片 174 passed、architecture 31 passed、全量 3356 passed、PR #607 CI `Test pass 5m50s` 且 OPEN/MERGEABLE/CLEAN；差分仅 3 个预期文件、config/脚本未改；无关联 issue；PR 范围无 failed 项。
2. **合并姿势**：PR 含 2 提交（`b592034` 代码 + `93ddf9b` 修复报告）→ **必须 squash 为单一提交**；PR 无 `Closes` 行（本轮无关联 issue）；本节点未合并、未部署。
3. **部署条件（重要）**：
   - **部署前**确认远端 ADB 设备链路稳定（`goldens-galaxy-note9.tail70818.ts.net:5555` shell 命令正常、无新增 `driver.reinit.error`/`recovery.failed`；旧构建 01:09:06 起曾连续 4 次超时、01:14:25 已自愈，快照 3 01:17:18 健康）、SharePlay/Appium 健康、`Traceback=0`、`state.ready` 持续推进、`status.json` 持续更新；若链路再出现超时/恢复失败，应推迟部署直至稳定。
   - 部署后由部署节点/下一轮巡检复核：
     - 远端 HEAD == 合并 SHA、SharePlay 新 PID、Appium 200/ready、adb 双设备、主日志推进、`Traceback=0`、无 `recovery.failed`/`retry_failed`；
     - 同等级/低等级用户返房到已占座位时 `Cannot seat ...` 发出且 `message.dispatch.screen sent:true`、无 `cannot find input box entry after one retry`、无 `input_box_entry ... not found within 10 seconds` 对应 P2-C 簇、`state.ready` 无该 44–45s 遮挡空窗；
     - 基础状态：`InChatReady` + 双锚点、`ui_lock` 平衡、`queue_size=0`、`party_id` 一致、聊天/播放/命令链路正常。
4. **已知限制**：本轮真机修复路径未被演练（不可据此宣称真机已修复）；`driver.request_timeout` 仍为 0（D1 AC-LIVE 未验证）；远端快照后出现 ADB 设备链路异常（环境问题，非 PR 回归，已自愈但可能复发）；验收阶段未合并/未部署。

---

## 5. 交付与纪律

- 验收目录：`docs/acceptance/blackbox-acceptance/2026-12-21-run66-occupied-seat-screen-message-defer/`
  - `acceptance-contract.md`（v1.0，20 条 AC：19 PR 范围 + 1 环境观察）
  - `precondition-report.md`（12/12 passed + 验收开始前远端基线）
  - `testing-checklist.md`（20 个 test case，含结果汇总）
  - `execution-report.md`
  - `probes/run66_probe.py`
  - `evidence/`：`snapshot-script.sh`、`remote-snap1.txt`、`remote-snap2.txt`、`remote-snap3.txt`、`remote-postsnapshot-incident.txt`、`probe-baseline.txt`、`probe-candidate.txt`、`r1-r2-static-evidence.txt`、`r1-newtest-baseline.txt`、`r1-newtest-candidate.txt`、`r2-soul-handler-retry.txt`、`pytest-seat-check.txt`、`pytest-seat-targeted.txt`、`pytest-architecture.txt`、`pytest-full-candidate.txt`、`diff-scan.txt`、`pr-and-issue-metadata.txt`、`binding.txt`、`final-git-status.txt`
- 本报告：`docs/patrol/run66-accept-report.md`。
- 纪律：远端仅 `herdr --machine ushare-play-103 pane list/read/run`，每次注入前核对 `terminal_title`+cwd，仅向 `w1:pA` 注入只读脚本/命令（`/tmp/run66_accept_snap.sh`，输出 `/tmp/run66_accept_snap1/2/3.out`、`/tmp/run66_accept_recheck*.out`）；未触碰 `./appium.sh`/`bash ./run.sh`/`tail -f`/`sqlite_web` 面板；未 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未重启服务、未 `adb connect`、未 `git pull`、未改遗留物；远端日志分析仅读当前 run 目录 `artifacts/20261220-220429-da1c68d2` 与主/chat 日志，逐行流式，未全量扫 `artifacts/2026*`；本地未改产品代码、未 `git add`/`commit`/`push`；未合并/未部署；未启动子 agent。
- **本轮无新增开发项（PR 范围无 open development demands）**；远端环境异常与真机未演练项按上表交编排者/部署节点处理。
