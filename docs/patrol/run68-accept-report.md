# run68 黑盒验收报告（PR #608 · 资料页改用确证返回退出并收尾抽屉）

- Run id：`run_4aa93b473bd1`；轮次：run68（2026-12-21 CST）。
- 本节点：task `task_aa91c443a67b` / dispatch `ctx_b18cbf8c9dee`（验收 worker）。
- 被测对象：PR **#608** `fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`
  - 链接：https://github.com/forchain/UShareIPlay/pull/608
  - head：`6f44b9191f8fd42db574b49c75215e65a88f5368`（分支 `fix/online-profile-page-close-cascade`；2 提交：`a3b6f44` 代码 + `6f44b91` 修复报告 → **合并须 squash**）
  - base：`213c92ba752dee8ecdc7edb4dd6bd6630eb0f1b1`（`origin/main`）；PR OPEN / MERGEABLE / **CLEAN**；CI `Test pass 5m55s`；body 无 `Closes`（本轮无关联 issue）
  - 修复报告：`docs/patrol/run68-fix-report.md`；巡检：`docs/patrol/run68-patrol-report.md` §6.2/§7（判定 A，唯一必修项 P1「资料卡收尾失败级联」）
- 方法：`/blackbox-acceptance-gate` 降级黑盒（任务书禁止启动子 agent）：自写独立探针 `probes/run68_probe.py` 在 baseline（`origin/main` @ `213c92b`）与 candidate（PR head `6f44b91`）两个独立 worktree 用同一脚本差分；独立静态扫描；本地定向/架构/全量 pytest；只读 PR/issue；远端 `herdr --machine ushare-play-103` 两次只读快照（11:01:29 / 11:06:48 CST，间隔 319s）+ 只读日志摘录。**未改产品代码、未合并、未部署、未投递机器人命令、未提交。**
- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-21-run68-online-profile-page-close-cascade/`（`acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定（PR #608 代码验收）** | **PASS-with-DEFER** |
| AC 计数 | **passed 15 / deferred 4 / failed 0（总 19 项 AC）**；deferred：`AC-FIX-REGRESSION`、`AC-LIVE`、`AC-CONTENTION`、`AC-PROD`（另有补充归因测试 TEST-020 passed） |
| 必修项 1 修复行为（离线差分） | **本地差分已证实**：资料页在屏（`sender_nickname` + `profile_page_actions`、无任何 `ivClose`/`iv_close`）时，baseline `close_profile_card` 2 轮 3 键全等不到关闭键（6 次等待）、资料页+抽屉仍悬置、返回 False；candidate **1 次系统返回**退出资料页后用 `ivClose`（`online_users_close`）关掉仍开着的抽屉、返回 True；缺底栏判据拒绝按返回（`press_backs=0`）；房间态幂等；按返回后资料页仍在时只按一次并如实 False。基于 2026-12-21 真机 page_source 形态的替身 DOM，**非真机** |
| 修复构建真机路径 | **未验证**：远端仍运行旧构建 `e3f8145` / `v0.354.2`（PR #608 未部署）；**该缺陷难复现，修复路径未被真机演练**；**不判「已修复」** |
| 回归护栏 | 定向 7 文件 **210 passed**（9.68s）；architecture **31 passed**（0.90s）；全量 **3358 passed**（307.31s，0 failed） |
| PR CI / 范围 | CI `Test pass 5m55s`（run 50717762149）；OPEN / MERGEABLE / CLEAN；差分仅 8 个预期文件；issue 查询全 `[]`（本轮无关联 issue）；open PR 仅 #608 |
| 基础功能冒烟（快照 1→2） | **观测窗口内已证实未受影响**：远端旧构建两次快照健康（PIDs 不变、Appium 200/ready v2.13.1、adb 双设备探活 rc=0、`InChatReady` + 双锚点、`ui_lock=unlocked`、`queue_size=0`、party_id 一致、`timers_running=true`、`ui_lock` 132/132、`chat_backfill` 36/36、`Traceback=1` 仅 01:25:52 已知启动瞬态、W31/E1/TB1 窗口内不变、events 全 INFO、`state.ready` 推进且 >300s gap=0、Timer 11 次整点触发含 11:00 keyword/playlist success、`message.dispatch.screen` 31 全 `sent:true`） |
| **是否可合并并部署** | **GO（条件性）**：PR #608 可 squash 合并；建议合并后部署；部署后按巡检 §7.2 #1 回归同一序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`），并复核 `AC-LIVE` / `AC-PROD` / 部署后运行态。**本节点不合并、不部署、不提交。** |

> 一句话：**PR #608 在本地 baseline/candidate 独立差分探针上把 run68 必修项 1 的收尾行为收住了——baseline 在「整页资料页（无页内关闭键）」上 2 轮 3 键全部等不到、资料页+抽屉悬置；candidate 确证底栏判据后按一次返回退资料页，再用 `ivClose` 关掉仍开着的抽屉（返回 True），缺判据时拒绝盲按，按返回无效时如实 False 且只按一次；定向 210 passed、architecture 31 passed、全量 3358 passed、PR #608 CI `Test pass 5m55s` 且 CLEAN/MERGEABLE、差分仅 8 个预期文件；远端旧构建 `e3f8145` 两次只读快照（11:01:29 / 11:06:48 CST，间隔 319s）未部署修复：进程/Appium/adb/状态/锁/定时器/链路健康，观测窗内无新 W/E/TB、events 全 INFO；真机修复路径因未部署未被演练（`dismiss_profile_card`/`profile_page_actions`/`bottomOperationContainer` 等新 marker=0），故判定 PASS-with-DEFER，建议 GO（条件性）：squash 合并后部署并回归同一序列。**

---

## 1. AC 清单与结果（19 项：15 passed / 4 deferred / 0 failed）

| AC 编号 | 描述 | 方法 | 期望 | 实测 | 结论（已证实/推断/未验证） |
|---|---|---|---|---|---|
| AC-BUILD | 构建绑定：PR head/base、提交、远端未部署 | 本地 git + `gh pr view 608` + 远端快照 | head `6f44b91` / base `213c92b`；远端 `e3f8145` | 本地 HEAD `6f44b91`（2 提交，squash）、`origin/main` `213c92b`；PR OPEN/MERGEABLE/CLEAN；远端 HEAD `e3f8145` / `main` / tag `v0.354.2` / `origin/main` 同 SHA；dirty 仅 `M appium.sh`、`?? 200/260/300` | **passed（已证实）** |
| AC-DIFF | 差分仅预期文件、静态纪律 | `git diff 213c92b..6f44b91` + 新增行扫描 + `py_compile` + ruff | 8 预期文件；无新增轮询日志；diff/编译干净 | 8 文件（376+/110-）：`config.yaml`(+2)、`online_drawer_driver.py`、`ports.py`、`use_cases.py`、`tests/fakes/in_memory_online_drawer_driver.py`、`tests/test_admin_via_online_drawer.py`、`tests/test_online_drawer_manager.py`、`docs/patrol/run68-fix-report.md`；`diff --check` clean；`py_compile OK`；ruff 仅既有 F541（`tests/test_admin_via_online_drawer.py:240`，未改该行） | **passed（已证实）** |
| AC-PROBE-CLOSE | 已管理员路径收尾行为差分（run68 必修复现形态） | baseline/candidate 同探针 `AC-FIX-ALREADY-ADMIN-CLOSE`（真机 page_source 形态替身 DOM；公开入口 `close_profile_card`） | baseline 失败悬置；candidate 返回 True 且资料页+抽屉均关 | baseline：`result=false`、`press_backs=0`、关闭键等待 6 次（3 键 ×2 轮）、`card_open=true`、`drawer_open=true`；candidate：`result=true`、`press_backs=1`、`close_key_clicks=["online_users_close"]`、`card_open=false`、`drawer_open=false` | **passed（已证实，离线）** |
| AC-PROBE-SAFETY | 不盲按 / 幂等 / 按返回无效 | 同探针 `NO-MARKER` / `IDEMPOTENT` / `BACK-STICKS` | 缺判据 backs=0；房间态幂等 backs=0；按完仍在 backs=1 且 False | 缺底栏判据：`result=false`、`press_backs=0`、告警「资料页在屏但缺少底栏判据，未按返回」×2 + 收尾失败 W；房间态：`result=true`、backs=0、无点击；按返回无效：`result=false`、`press_backs=1`、卡片仍在 | **passed（已证实，离线）** |
| AC-REGRESS-TARGETED | 定向 7 文件回归 | `.venv/bin/python -m pytest <7 files> -q` | 0 failed | **210 passed in 9.68s** | **passed（已证实）** |
| AC-REGRESS-ARCH | 架构护栏 | `pytest tests/test_architecture_boundaries.py -q` | 0 failed | **31 passed in 0.90s** | **passed（已证实）** |
| AC-REGRESS-FULL | 全量回归 | `pytest -q` | 0 failed | **3358 passed in 307.31s (0:05:07)** | **passed（已证实）** |
| AC-CI | PR #608 CI 与可合并性 | `gh pr checks 608`；`gh pr view 608` | Test pass / CLEAN | 10:57 首查 pending → 11:07 复检 **`Test pass 5m55s`**（10:57:27→11:03:22 CST）；OPEN / MERGEABLE / CLEAN；head `6f44b91`、base `213c92b` | **passed（已证实）** |
| AC-SCOPE | PR 范围/提交/无关联 issue/唯一 open PR | `gh pr view` + issue/PR 查询 | 无关联 issue；仅 #608 open | 2 commits（squash）；open issues `[]`；ready-for-agent `[]`；open PR 仅 #608；无 `Closes`；活跃账号 `OutlierChainer`（未切） | **passed（已证实）** |
| AC-REMOTE-HEALTH | 远端两次只读快照（间隔 319s ≥5min）：PIDs 不变、HEAD 未变、Appium 200/ready、adb 双设备、日志推进 | 快照 1（11:01:29）/ 快照 2（11:06:48 CST） | PID 不变、200/ready、双设备、日志推进 | PIDs 不变：SharePlay `3953686/3953714/3953717`（01:25:20–21）、Appium `2880692/2880695`（Dec 17 22:08:50）、uiautomator2 `3954586/3954614`；HEAD `e3f8145`/v0.354.2；Appium 200 `ready:true` v2.13.1；adb 双 `device`，探活 rc=0（77/100ms → 106/75ms）；主日志 2,982→3,009 行、chat 415→418 行 | **passed（已证实，观测窗口内）** |
| AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/party_id/timers/Traceback/遗留物 | 两次快照 `status.json`、events、主日志、sha256、`git status` | 全部收敛稳定 | 两次均 `InChatReady` + `[message_content,input_box_entry]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`timers_running=true`；`ui_lock` 132/132、`chat_backfill` 36/36、`end_held=0`、`over=0`、`under=0`；`Traceback=1`（仅 01:25:52 已知启动瞬态）；`Application stopped=0`、`logger 设置完成=2`；`room_state.json` 27 B / sha256 `71a68c27…` / `{"expected_party_id": null}` 内容未变（mtime 12-21 10:23:52，与自动重建派对同刻，见 §3）；遗留物 `M appium.sh`、`?? 200/260/300` 未变；`config.local.yaml` 2,258 B / 12-15 23:52:03；`http_timeout: 90` | **passed（已证实，观测窗口内）** |
| AC-REMOTE-EVENTS | 观测窗口内 events 全 INFO、无新 W/E/TB、`driver.request_timeout=0`、`recovery` 正常、`state.ready` 推进且 >300s gap=0；新事件归因 | 两次快照流式统计 + 只读日志摘录 | 无新增异常 | 快照 1：55,984 全 INFO；快照 2：56,534 全 INFO（nonINFO=0）；主日志 W31/E1/TB1 两次不变；`driver.request_timeout=0`；`driver.reinit.start/ok/error=1/1/0`；`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`（唯一 01:28:34–44 外部 `!stop` 恢复样本，`dispatch_s=0.0`、`blocked_s=0.009`、`elapsed_s=9.881`、`retry=true`）；`state.ready` 18,571→18,754（last 11:01:29→11:06:48）；max gap 174s（01:25 暂停窗）、>90=4（174/108/105/97s，均已知暂停/10:24–10:27 派对重建/Timer 工作窗）、**>300=0**；巡检后 10:23–10:35 新 W 17 条已归因（派对关闭→自动重建 9 条、修复节点取证 8 条） | **passed（已证实，窗口内）** |
| AC-SMOKE-CHAIN | 聊天/播放/命令链路未受影响 | 主日志 `Playback*`、chat.log、events `command.*`/`queue.*`/`screen`、Timer | 链路在位、结果可解释 | `Playback started=11` / `failed=0` / `rejected=0`；`send_playing_message` 164→166；`chat.log` 415→418；`command.received/dispatch/result=29/29/27`（24 ok / 3 已知 fail：01:30 `/seat` 业务拒绝、09:56 `/admin` `你已经是管理员了`、09:57 `/seat` `座位面板展开失败：面板按钮不可用`）；received−result=2 = 10:33/10:35 两条修复节点 `/admin 1` 被 `!stop` 取消；`command.retry=0`；`queue.drain` 27/27；`message.dispatch.screen` 30→31 **全 `sent:true`、`sent_false=0`**、无 57 字符；`Triggering timer`=11 全部准点（02:00–11:00，延迟 0.5–2.4s），Timer 命令全部 success（含 09:00 ×3、10:00 playlist、11:00 keyword「欧美」+ playlist） | **passed（已证实）** |
| AC-FIX-REGRESSION | 必修项 1 回归签名远端复核 | 快照主日志 markers/signatures + 快照 1/2 diff | 修复构建上同一序列无级联签名 | 观测窗内无新增 `online_users_close`/`close_button`/`close_button_1` 超时、无新 `close_profile_card` W、无新 `_toggle`/`react_to_page`/`座位面板展开失败`（W31/E1/TB1 不变）；旧构建历史 09:56 集群留存（`close_profile_card`=3 含 09:56:58 W，`WE_LINES`=32 与快照 1 一致）；修复新 marker 全 0（`dismiss_profile_card`/`profile_page_actions`/`bottomOperationContainer`「资料页在屏但缺少底栏判据」等）；**该缺陷难复现，修复路径未被真机演练** | **deferred（未验证；不判已修复）** |
| AC-LIVE | run65/66/67 DEFER 复核：D1 首个真机 `driver.request_timeout` 样本 + P2-C 修复真机路径 | 核对远端 HEAD 与事件样本 | 真实样本 | 远端仍 `e3f8145`（修复未部署）；`driver.request_timeout=0`；`Cannot seat`=0；`cannot find input box entry after one retry, message not sent`=0；`sent_false=0`；无 57 字符；**未触发 / 未验证** | **deferred（未验证）** |
| AC-CONTENTION | run65/66/67 DEFER 复核：巡检脚本争用因果 | 证据复核 + 本轮纪律 | 可证实/排除 | 巡检 §4：4 run 目录 + 4 主日志 + 5 chat、40.34 MB、流式、3.45s、maxrss 15,328 KB、未全量 glob；本轮验收仅读当前 1 个 run 目录 + 主日志/chat（流式）；无主机监控数据 → **已证实按纪律执行；因果未证实** | **deferred（未证实）** |
| AC-PROD | run65/66/67 DEFER 复核：部署后运行态连续性 | 阶段限制 | 部署后复核 | 本节点未合并/未部署；仅旧构建观察窗（11:01:29→11:06:48）连续健康；部署后连续性 **未验证** | **deferred（未验证）** |
| AC-ISSUE | 纳入开发计划的 issue 验收 | `gh issue list` / `gh pr list` | 与巡检一致 | open issues `[]`、ready-for-agent `[]`；本轮纳入开发计划 issue 清单为空（无 issue 验收项，不适用） | **passed（已证实；不适用）** |
| AC-ARCHIVE | 制品齐全、未改代码/未提交 | 验收目录 + `git status` | 制品齐全、零改动 | 制品与报告已写；`git status --short` 仅新增未跟踪验收目录/报告；产品代码零改动；未 commit/push/merge/deploy；baseline worktree 已移除 | **passed（已证实）** |

**计数：passed 15 / deferred 4 / failed 0（19 项 AC）；补充归因测试 TEST-020 passed。**

---

## 2. 修复项验收细节（AC-PROBE-*）

探针 `probes/run68_probe.py` 替身 DOM 严格按 2026-12-21 真机 page_source 建模：
- 资料页在屏：`sender_nickname`（`tv_name`）+ `profile_page_actions`（`bottomOperationContainer`）可见，**无任何 `ivClose`/`iv_close`**；
- 抽屉在资料页后面：`online_users` + `online_users_close`/`close_button`（`ivClose`），仅资料页不在屏时可被查到；
- 经公开入口 `OnlineDrawer.close_profile_card()` / `SoulOnlineDrawerDriver.dismiss_profile_card()` 驱动。

| 用例 | baseline `213c92b` | candidate `6f44b91` | 判定 |
|---|---|---|---|
| AC-FIX-ALREADY-ADMIN-CLOSE（资料页在屏、无关闭键） | `result=false`；关闭键等待 6 次（`online_users_close`/`close_button`/`close_button_1` ×2 轮）；`card_open=true`、`drawer_open=true`；`press_backs=0`；W「未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复」 | `result=true`；`press_backs=1`；`close_key_clicks=["online_users_close"]`；`card_open=false`、`drawer_open=false`；info「在线用户抽屉已关闭」「资料卡已收起」 | 已证实（离线） |
| AC-FIX-NO-MARKER（缺底栏判据） | `result=false`；6 次关闭键等待；`press_backs=0` | `result=false`；`press_backs=0`；W「资料页在屏但缺少底栏判据，未按返回」×2 + 收尾失败 W | 已证实（安全拒绝） |
| AC-FIX-IDEMPOTENT（房间态） | `result=true`；`press_backs=0`；无点击 | `result=true`；`press_backs=0`；无点击 | 已证实（幂等保持） |
| AC-FIX-BACK-STICKS（按返回后资料页仍在） | `result=false`；`press_backs=0`；3 次关闭键等待 | `result=false`；`press_backs=1`；`card_open=true` | 已证实（只按一次、如实 False） |

**证据**：`evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`（探针输出含加载的模块文件路径，确认 baseline 加载 `/tmp/run68-acc-baseline/src/…`，candidate 加载本 worktree `src/…`）。

---

## 3. 远端观测与归因

- 快照 1 = 2026-12-21 **11:01:29 CST**；快照 2 = **11:06:48 CST**（间隔 **319s ≥ 5min**）；原始输出 `evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt`。
- 远端仍旧构建 `e3f8145` / `v0.354.2`；`git status --short` 仅 ` M appium.sh`、`?? 200`、`?? 260`、`?? 300`；未重启任何服务（快照 1→2 PIDs 完全一致）。
- 快照 1→2 增量：主日志 +27 行（W31/E1/TB1 不变；`send_playing_message` 164→166、`room_name_in_dialog` 14→15、`attempt 1` 30→31）；events +550 全 INFO（55,984→56,534）；`state.ready` 18,571→18,754；`state.snapshot` 18,595→18,778；`message.dispatch.screen` 30→31（全 `sent:true`）；`chat.log` 415→418 行；`status.json` ts 11:01:29→11:06:48，字段一致。
- **巡检结束（10:20:39）→ 验收开始（11:01:29）之间的远端活动（非验收操作、非 PR 回归，均已归因）**：
  1. 10:23:44–10:26:00 原派对关闭（10:23:48 `[W]try_enter_existing_party:350 派对关闭了`）→ 10:23:52 bot 自动新建派对（同 ID `FM15321640`）→ 10:23:55–58 设置 notice → 10:24:13 房主入座；期间 9 条 W（`派对关闭了`、`_classify 主题更新过频`、`room_info_close` 2s/1s 超时、`close_button_1` 2s/1s 超时、`ensure_closed fallback press_back`、`_flush_row 5 分钟后重试`、`sweep 达到最大滑动次数`）；`state.ready` gap 105s（10:24:15→10:26:00）与 108s（10:26:00→10:27:48）；随后自愈。
  2. 10:32:50 礼物 1 次（`Gift received from user '亖卐冇卌'` → `Enqueued thank-you message '@亖卐冇卌 谢谢' to MessageQueue`）。
  3. 10:33:53 `chat.log`: `𝐎𝐫𝐞𝐨.！🍪成为了管理员`；10:33:47–10:35:52 修复节点真机取证新增 **8 条 W**（`close_button_1` 1.5s、skipped `close_button` by `!stop`、`dismiss_admin_confirm` W、drain cancelled ×2、`react_to_page` press_back ×3）——与 `run68-fix-report.md` §8 披露逐条一致。
  4. 10:24–10:41 用户/命令活动（`/keyword @Joyer`、`/playlist`、`/seat @不约儿童~…`、`/seat @𝐎𝐫𝐞𝐨.！🍪`、`/recommend @𝐎𝐫𝐞𝐨.！🍪` 均 success）；11:00 Timer `keyword_11` + `playlist` success。
- **`data/room_state.json`**：内容 `{"expected_party_id": null}`、27 B、sha256 `71a68c27510a17cc72d88e68a56d6c24453d57c8eb99e9d8c18c70fa65212fc5` 与巡检快照 3 一致；mtime 由 12-20 10:23:36 变为 **12-21 10:23:52**（与自动重建派对同刻，系服务自身写入，内容未变；验收未触碰）。下一轮巡检请知悉该 mtime 变化。

---

## 4. 未验证 / DEFER 项

1. **AC-FIX-REGRESSION（必修项 1 真机回归）— 未验证 / DEFER**：远端仍 `e3f8145`，PR #608 未部署；**该缺陷难复现，修复路径未被真机演练**；观测窗内无复发仅因低活动期，不能作为修复证据；**不判「已修复」**。部署后需回归同一序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`）。
2. **AC-LIVE — 未触发 / 未验证**：D1 `driver.request_timeout`=0；`Cannot seat`=0；`cannot find input box entry after one retry`=0；`sent:false`=0；无 57 字符消息。
3. **AC-CONTENTION — 已证实按纪律执行；因果未证实**。
4. **AC-PROD — 未验证**：本节点未合并/未部署；部署后运行态连续性待部署阶段。
5. 既有观察项（不升级）：`_read_first_track` 04:00:28 W（单次自愈）；`No occupant for seat N` ×2（08:51 seat 9、09:56 seat 10）；`expand_rescan_and_collapse` 01:25:52 启动瞬态 E/TB（未复发）；`room_name_in_dialog` D 级；`Gift received`/`Enqueued thank-you` 各 1（10:32:50，跨批去重仍无样本）。

---

## 5. 对「是否可合并并部署」的建议：**GO（条件性）**

1. **可合并（GO）**：本地 baseline/candidate 差分证明 run68 必修项 1 的收尾行为由「资料页（无页内关闭键）上 2 轮 3 键全部超时 → 资料页+抽屉悬置」变为「确证底栏判据 → 1 次系统返回退资料页 → `ivClose` 关抽屉 → 返回 True」，缺判据安全拒绝、按返回无效如实 False；定向 210 passed、architecture 31 passed、全量 3358 passed、PR #608 CI `Test pass 5m55s` 且 OPEN/MERGEABLE/CLEAN；差分仅 8 个预期文件，无脚本/遗留物改动；无关联 issue；PR 范围无 failed 项。
2. **合并方式**：**squash**（2 提交：`a3b6f44` + `6f44b91`）。
3. **部署条件**：远端当前健康（两次快照 PIDs 未变、Appium 200/ready、adb 双设备探活 rc=0、`InChatReady` + 双锚点、锁平衡、events 全 INFO、`Traceback=1` 仅已知启动瞬态）；部署前确认本次验收后远端仍无新增 `driver.reinit.error`/`recovery.failed`/`state.ready` 异常空窗；注意 10:23:48 曾发生派对关闭→自动重建（旧构建自愈，非 PR 回归），部署前确认链路稳定。
4. **部署后必须复核**：同一序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin`（已管理员分支）+ `/seat`）在修复构建上应无 `online_users_close`/`close_button`/`close_button_1` 1.5s 超时集群、无 `close_profile_card` W、无 `_toggle` W、`/seat` 不返回「座位面板展开失败：面板按钮不可用」、无 `react_to_page` press_back×2 与 53s 非就绪；同时复核 `AC-LIVE` 与 `AC-PROD`。若资料页在某种视角缺少 `profile_page_actions`，实现会安全拒绝按返回并记 W（不会盲按），此时同序列仍可能踩浮层——下一轮巡检继续盯。
5. **本节点边界**：**未合并、未部署、未改产品代码、未提交**；验收制品与报告保持未跟踪，由收尾节点统一 `git add`/`commit`。

---

## 6. 证据清单

- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-21-run68-online-profile-page-close-cascade/`
  - `acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`
  - `probes/snapshot-probe.sh`（远端只读快照脚本）、`probes/run68_probe.py`（baseline/candidate 差分探针）
  - `evidence/remote-snap1-110129.txt`、`evidence/remote-snap2-110650.txt`、`evidence/remote-peek-postpatrol-1022-1026.txt`
  - `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`
  - `evidence/pytest-targeted.txt`、`evidence/pytest-architecture.txt`、`evidence/pytest-full.txt`
  - `evidence/diff-scan.txt`、`evidence/local-main-check.txt`、`evidence/final-git-status.txt`
- 远端取证脚本与输出：`/tmp/run68_accept_snap.sh`（10,813 B，sha256 `048bf64b…`）、`/tmp/run68_accept_snap1.out`、`/tmp/run68_accept_snap2.out`；未覆盖/删除历史 `/tmp/run6x_*`、`/tmp/run67_*`。

> 报告结束：run68 验收判定 **PASS-with-DEFER**（AC passed 15 / deferred 4 / failed 0）；PR #608 离线差分与回归护栏通过、CI CLEAN、远端旧构建观测窗健康；真机修复路径未演练（未部署）且 `AC-LIVE`/`AC-CONTENTION`/`AC-PROD` 维持 DEFER；建议 **GO（条件性）**：squash 合并后部署并回归同一序列。
