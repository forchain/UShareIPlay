# run65 黑盒验收报告（PR #606 · 恢复事件异步入队 + WebDriver 请求总预算 watchdog）

- Run id：`run_a2386d67abe5`；轮次：run65（2026-12-20 CST）。
- 本节点：task `task_db7acc8f58b3` / dispatch `ctx_f71bbb8ce402`（验收 worker）。
- 被测对象：PR **#606** `fix(runtime): run65 修复驱动恢复链派发与请求超时上界`
  - head：`67b1b4c8f9657567dd00980d1f4080a150322fa4`（分支 `fix/run65-recovery-dispatch-and-timeout-bound`；2 提交：`ffd48a3` 代码 + `67b1b4c` 报告 → **合并须 squash**）
  - base：`1a61c637b809f5a750c4fe7f26bf590560d77836`（`origin/main`）；PR OPEN / MERGEABLE / CLEAN；CI `Test pass 5m20s`；body 无 `Closes`（本轮无关联 issue）
  - 修复报告：`docs/patrol/run65-fix-report.md`；巡检：`docs/patrol/run65-patrol-report.md` §6.2/§7（判定 A，唯一必修项 M1/W2/W4）
- 方法：`/blackbox-acceptance-gate` 降级黑盒（任务书要求单 worker、不启动子 agent）：自写 `probes/run65_probe.py` 在 baseline（`origin/main` @ `1a61c63`）与 candidate（PR head `67b1b4c`）两个独立 worktree 用同一脚本差分；本地定向/全量 pytest；只读 PR/issue；远端 `herdr --machine ushare-play-103` 两次只读快照（21:42:52 与 21:49:15 CST，间隔 383s）。**未改产品代码、未合并、未部署、未投递机器人命令、未提交。**
- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/`（`acceptance-contract.md`、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/run65_probe.py`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **PASS-with-DEFER（PASS）** |
| AC 计数 | **passed 15 / failed 0 / deferred 3（总 18）**；deferred：`AC-LIVE`（真机修复路径未演练）、`AC-CONTENTION`（争用因果未证实）、`AC-PROD`（部署后复核） |
| 必修项 1（M1/W2/W4）修复行为 | **本地差分已证实**：`dispatch_s` 0.6239s → **0.0003s**；0.4s 墙钟预算慢/分片读 1.8726s → **0.4070s**（`ReadTimeoutError`）；事件顺序/级别/ctx 契约保持 |
| 基础功能 | **已证实未受影响**（远端旧构建 `c0b9bfb` 两次快照：健康、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock` 179/179、`queue_size=0`、`Traceback=0`、观察窗无新 W/E、`state.ready` 持续推进、`>300s=1` 仅历史样本） |
| 真机路径 | **未验证**：**该缺陷难复现，修复路径未被真机演练**（远端仍 `c0b9bfb`，修复未部署；不判「已修复」） |
| **是否可合并并部署** | **GO（条件性）**：可 squash 合并并部署；部署后必须由部署节点/下一轮巡检复核 `AC-LIVE` 与 `AC-PROD` 真实样本指标 |

> 一句话：**PR #606 在本地 baseline/candidate 独立探针上把两处修复前可复现的无界缺陷都收住了（慢事件写时 `dispatch_s` 623.9ms→0.3ms；0.4s 预算慢/分片读 1.873s→0.407s），事件契约/正常响应/单次恢复不回归；候选定向 91 passed、全量 3355 passed、PR CI `Test pass 5m20s` 且 CLEAN/MERGEABLE；远端生产（`c0b9bfb`，覆盖未部署）两次只读快照健康、基础链路与锁平衡正常、观察窗无新增 W/E/Traceback、无新 >300s 就绪空窗；真机修复路径因未部署而未被演练（DEFER，不宣称已修复），巡检争用因果未证实（DEFER），故总判定 PASS-with-DEFER，建议 GO（条件性）合并+部署并在部署后复核。**

---

## 1. AC 清单与结果（18 条）

| AC 编号 | 描述 | 方法 | 期望 | 实测 | 结论（已证实/推断/未验证） |
|---|---|---|---|---|---|
| AC-DIFF | 差分仅预期文件；配置/脚本未改；无新增轮询日志/`getattr` | `git diff origin/main...HEAD` + 新增 src 行扫描 + py_compile | 仅 3 src + 3 tests + 报告；diff --check 干净 | 7 文件（574+/5-）；config/脚本/巡检副本未改；`diff --check` 干净；新增 226 行无轮询日志/`getattr`；唯一新增日志为 writer 异常分支；py_compile ok | **passed（已证实）** |
| AC-FIX-DISPATCH | 慢事件写（0.3s/条）不阻塞 timeout→reinit 派发 | baseline/candidate 同探针 `AC-FIX-1` | candidate `dispatch_s ≤0.1s`；baseline 复现 | baseline `dispatch_s=0.6239s`、总耗时 `1.5456s`；candidate `dispatch_s=0.0003s`、总耗时 `0.0003s`、flush 前 0 次慢写 | **passed（已证实）** |
| AC-FIX-BUDGET | 慢/分片 WebDriver 读在 0.4s 墙钟预算内中止 | 同探针 `AC-FIX-2`（经 `container._apply_http_timeout` 真实换装） | candidate 0.3–0.64s 抛 `ReadTimeoutError` | baseline `AppiumConnection` `1.8726s`；candidate `BoundedAppiumConnection` `0.4070s`、`ReadTimeoutError` | **passed（已证实）** |
| AC-EVENT-CONTRACT | 事件顺序/级别/ctx 保持；flush 按序 | 同探针 | 5 事件顺序、WARNING、ctx 字段不变 | 两版本均 `order_ok=True`、`timeout_level=WARNING`、`recovery.reinitialized` ctx 含 `method/op/retry/blocked_s/dispatch_s/elapsed_s`；candidate flush 后按序 5 行 | **passed（已证实）** |
| AC-REGRESS-CONN | 正常 WebDriver 响应不回归 | 同探针 `AC-REGRESS-CONN` | 返回 payload 一致 | 两版本均 `{'value': '<hierarchy/>'}`（0.0015s / 0.0020s） | **passed（已证实）** |
| AC-REGRESS-RECOVERY | 正常单次恢复重试路径不回归 | 同探针 `AC-REGRESS-RECOVERY` | `ok`、2 次调用、3 事件 | 两版本一致 | **passed（已证实）** |
| AC-PYTEST-TARGETED | 定向 10 文件 + architecture 护栏 | candidate/baseline pytest | 0 failed | candidate **91 passed**（3.24s）；baseline 同子集 **88 passed**（2.71s，差 3 条新用例） | **passed（已证实）** |
| AC-PYTEST-FULL | 候选全量 pytest | candidate `pytest -q` | 0 failed / exit 0 | **3355 passed in 317.84s**，`FULL_EXIT=0` | **passed（已证实）** |
| AC-CI | PR #606 CI 与可合并性 | `gh pr checks/view 606` | Test pass / CLEAN | `Test pass 5m20s`（run 50632201555）；OPEN/MERGEABLE/CLEAN；head `67b1b4c`；base `1a61c63` | **passed（已证实）** |
| AC-SCOPE | PR 范围/提交/无关联 issue | `gh pr view` + issue/PR 查询 | 无关联 issue；无其他 open PR | 2 commits（合并须 squash）；open issues `[]`、ready-for-agent `[]`；open PR 仅 #606；无 `Closes` | **passed（已证实）** |
| AC-REMOTE-HEALTH | 远端健康：PIDs、Appium 200/ready、adb 双设备、日志推进 | 两次只读快照（间隔 383s） | PID 不变、200/ready、双设备、日志推进 | PIDs 不变（SharePlay `3752640/3752661/3752664`、Appium `2880692/2880695`、uiautomator2 `3880791`）；Appium 200/ready v2.13.1；adb 双 `device`；主日志 2970→2972 行、chat 576→578 行 | **passed（已证实）** |
| AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/room_state/Traceback | 两次快照 `status.json`、events、主日志、sha256 | `InChatReady`+双锚点、party_id 一致、锁平衡、`Traceback=0` | `InChatReady` + `[message_content,input_box_entry]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`ui_lock 179/179`、`chat_backfill 50/50`、`end_held=0`、`TB_IN_LOCK=0`；`Traceback=0`；room_state sha256 `71a68c…` 未变；`timers_running=false`（操作者 13:41:54 `/timer stop` 已知态） | **passed（已证实）** |
| AC-REMOTE-CHAIN | 聊天/播放/命令链路未受影响 | 主日志 `Playback*`、chat.log、events `command.*`/`queue.*`/`screen` | 链路在位、结果可解释、无新失败 | `Playback started=5`/`failed=0`/`rejected=1`（业务保护）；`send_playing_message` 170→172；command 36（29 ok / 7 既有业务拒绝）；`command.retry=0`；`queue.drain 23/23`；screen 36（34 true/2 false 已知 P2-C）；Timer 5 次整点触发（12/13 点）后操作者停用 | **passed（已证实）** |
| AC-REMOTE-REGRESSION | 远端已知事件未新增；观察窗无新 W/E/TB；`state.ready` 推进、无新 >300s gap | 两次快照 + `state.ready` gap 提取 | 无新增异常；>300s 仅历史 | 主日志 W=26/E=1/TB=0 两次不变；events 51996→52374 仅同 1 条 WARNING（已知 20:18:16）；reinit/recovery 计数 1/1/1/0 不变；`state.ready` 17238→17364（last 21:49:14）；max gap 391s（历史 20:16–20:22），`>300s=1`；>90s 共 6 条（103/96/391/98/137/131s，20:29 后无新增） | **passed（已证实）** |
| AC-LIVE | 真机/部署后修复路径演练 | 核对远端 HEAD/tag 与事件 | 真实样本下 `dispatch_s` 有界、`blocked_s≤90`、gap<300s | 远端仍 `c0b9bfb`（修复未部署）；仅 20:18:16 旧构建样本；**该缺陷难复现，修复路径未被真机演练** | **deferred（未验证）** |
| AC-CONTENTION | 127.3s/222.3s/391s 与巡检脚本争用因果 | 证据复核 | 可证实/排除 | 时间重叠已证实（`run65_an.py` 20:14:45–20:22:00）；无主机监控数据，因果**未证实** | **deferred（推断/未验证）** |
| AC-PROD | 合并/部署后运行态复核 | 阶段限制 | 部署后两次快照 + 样本 | 验收阶段禁止合并/部署，未执行 | **deferred（未验证）** |
| AC-ARCHIVE | 验收制品与报告已写、不改代码/不提交 | 目录 + `git status` | 制品齐全、无产品改动、无提交 | 制品与 `docs/patrol/run65-accept-report.md` 已写；`git status` 仅 untracked；产品代码零改动；未 commit/push；baseline worktree 已移除 | **passed** |

**计数：passed 15 / failed 0 / deferred 3（总 18）**

---

## 2. 关键证据摘要

### 2.1 baseline vs candidate 差分（同一探针 `probes/run65_probe.py`）

```text
# baseline origin/main 1a61c63 (PRE-FIX)
RESULT|AC-FIX-1|PRE-FIX|result=ok|calls=2|dispatch_s=0.6239|ctx_dispatch_s=0.313|call_elapsed_s=1.5456|slow_writes_done_before_flush=5|events=[driver.request_timeout, driver.reinit.start, driver.reinit.ok, recovery.reinitialized, recovery.retry]
RESULT|AC-EVENT-CONTRACT|PASS|order_ok=True|timeout_level=WARNING|...
RESULT|AC-FIX-2|PRE-FIX|executor=AppiumConnection|budget_s=0.4|elapsed_s=1.8726|timeout_exc=ReadTimeoutError|is_timeout=True
RESULT|AC-REGRESS-CONN|PASS|executor=AppiumConnection|result={'value': '<hierarchy/>'}|exc=None|elapsed_s=0.0015
RESULT|AC-REGRESS-RECOVERY|PASS|result=ok|calls=2|events=[driver.request_timeout, recovery.reinitialized, recovery.retry]

# candidate PR head 67b1b4c (PASS)
RESULT|AC-FIX-1|PASS|result=ok|calls=2|dispatch_s=0.0003|ctx_dispatch_s=0.0|call_elapsed_s=0.0003|slow_writes_done_before_flush=0|events=[...same 5...]
RESULT|AC-EVENT-CONTRACT|PASS|order_ok=True|timeout_level=WARNING|...
RESULT|AC-FIX-2|PASS|executor=BoundedAppiumConnection|budget_s=0.4|elapsed_s=0.4070|timeout_exc=ReadTimeoutError|is_timeout=True
RESULT|AC-REGRESS-CONN|PASS|executor=BoundedAppiumConnection|result={'value': '<hierarchy/>'}|exc=None|elapsed_s=0.0020
RESULT|AC-REGRESS-RECOVERY|PASS|result=ok|calls=2|events=[driver.request_timeout, recovery.reinitialized, recovery.retry]
```

- 证据：`evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`。

### 2.2 测试与 CI

| 类别 | 结果 | 证据 |
|---|---|---|
| 定向 10 文件（candidate） | **91 passed**（3.24s） | `evidence/pytest-targeted-candidate.txt` |
| 定向同子集（baseline 9 文件） | **88 passed**（2.71s） | `evidence/pytest-targeted-baseline.txt` |
| 全量（candidate） | **3355 passed**（317.84s）/ `FULL_EXIT=0` | `evidence/pytest-full-candidate.txt` |
| PR #606 CI | `Test pass 5m20s`；OPEN/MERGEABLE/CLEAN；head `67b1b4c` | `evidence/pr-metadata.txt` |
| issue/PR 查询 | open issues `[]`、ready-for-agent `[]`、open PR 仅 #606 | `evidence/issue-check.txt` |

### 2.3 远端两次只读快照（间隔 383s，旧构建 `c0b9bfb` / `v0.352.4`）

- 快照 1（2026-12-20 21:42:52 CST）与快照 2（21:49:15 CST）：PIDs 完全不变（SharePlay `3752640/3752661/3752664`；Appium `2880692/2880695`；uiautomator2 `3880791`）；Appium 200/ready v2.13.1；adb 双设备 `device`；`git status --short` 遗留物 ` M appium.sh`、`?? 200/260/300` 保持原样；远端 HEAD `c0b9bfb`（**修复未部署**）。
- 主日志 2970→2972 行（+2 条 I：`send_playing_message` 170→172），W=26/E=1/TB=0 两次不变（27 条 W/E 均为已知事件驱动簇）；`Application stopped=0`、`logger 设置完成=2`、`toggle_paused=0`。
- chat.log 576→578 行（mtime 21:42:04→21:47:40）。
- events 51996→52374（INFO 51995→52373 / WARNING 1）；唯一 WARNING 为已知 `2026-12-20T20:18:16 driver.request_timeout`（`get_page_source/op=read/elapsed_s=127.316`）；`driver.reinit.start/ok/error=1/1/0`、`recovery.reinitialized/failed/retry/retry_failed/no_retry=1/0/1/0/0`（两次不变）；`state.ready` 17238→17364（last 21:49:14）、`state.snapshot` 17262→17388；锚点双锚点 17238→17364（缺 `input_box_entry` 3、空 19、`input_box` 2 均短瞬态）。
- `status.json`（ts 21:42:52 → 21:49:14）：`foreground_app=Soul`、`soul_ui_state=InChatReady`、`anchors=["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=false`。
- 锁：`ui_lock 179/179`、`chat_backfill 50/50`、`end_held=0`、`over=0`、`under=0`、`LOCK_WE=22`、`LOCK_C=43`、`TB_IN_LOCK=0`（两次一致）。
- 命令/播放：`command.received/dispatch/result=36`（29 ok / 7 既有业务拒绝）；`queue.drain=23/23`；`message.dispatch.screen=36`（34 true / 2 false 已知 P2-C）；`Playback started=5`、`failed=0`、`rejected=1`；`Triggering timer=5`（12:00/13:00），Timer 自 13:41:54 操作者 `/timer stop` 后停用（`timers_running=false`，未代恢复）。
- `state.ready` >90s 间隔 6 条：103s（12:00 Timer）、96s（16:18）、**391s（20:16:08→20:22:39 历史样本）**、98s/137s/131s（20:23–20:29 恢复后工作窗口）；20:29 后至 21:49 无 >90s 间隔；`>300s=1` 仅历史样本。
- `data/room_state.json`：27 B、sha256 `71a68c…`、mtime 12-20 10:23:36、`{"expected_party_id": null}`（两次未变）；`config.yaml:719 http_timeout: 90`。
- 证据：`evidence/remote-snap1.txt`、`evidence/remote-snap2.txt`、`evidence/remote-ready-gaps.txt`。

---

## 3. 未验证 / 推断 / 残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| 真机修复路径（`dispatch_s` 有界、`blocked_s≤http_timeout`、gap<300s 真实样本） | **未验证 / DEFER** | **该缺陷难复现，修复路径未被真机演练**：远端仍 `c0b9bfb`，修复未部署；验收阶段禁止部署/重启/人工触发 reinit。已用同脚本 baseline/candidate 差分 + 全量/定向测试覆盖修复机制，以远端冒烟确认基础功能未受影响。部署后由部署节点/下一轮巡检按 `recovery.reinitialized` ctx 与 `state.ready` gap 复核。**不得写「真机已修复/已彻底验证」。** |
| 127.3s/222.3s/391s 与巡检脚本争用因果 | **推断 / 未证实** | 仅时间重叠已证实（`run65_an.py` 20:14:45–20:22:00 全量扫 1,441 artifacts）；无主机监控数据，无法证实或排除。即使无关争用，本地无负载差分仍证明修复前两处产品侧无界缺陷存在。 |
| 合并/部署后运行态 | **未执行 / DEFER** | 验收阶段禁止合并/部署；PR #606 保持 OPEN（head `67b1b4c`，CI pass，CLEAN/MERGEABLE，2 提交须 squash）。部署后需复核 HEAD/PID/Appium/adb/日志/状态/真实恢复样本。 |
| 多 attempt / 设备不可用 | 残留风险 | watchdog 只约束单次 WebDriver HTTP 请求；设备/ADB 持续不可用时多轮 reinit 仍可能使 `state.ready` gap>300s（设备故障固有恢复耗时）；部署后按 `blocked_s`/`dispatch_s`/`duration_ms` 分段归因。 |
| 同步 I/O 残留 | 残留风险 | `Observability.write_status()` 与 stdlib logging 文件 handler 仍同步写在主循环；极端磁盘争用下仍可能阻塞（修复报告 §5.4，范围外）。 |
| 多请求装饰函数累计耗时 | 残留风险 | watchdog 约束单请求；串联多个 WebDriver 调用的装饰函数累计值仍可能超单请求预算（合法 UI 等待语义，未改）。 |
| TLS/directConnect/代理/DNS | 残留风险 | 探针仅 IPv4 回环 HTTP；生产端点为本地 IP/桥，风险低，未做真实网络演练（修复报告 §5.6）。 |
| 异步事件落盘时机 | 残留风险 | 正常 `shutdown()` 已 `flush()`；SIGKILL 最多丢失队列尾少量事件；实时读 events 可能毫秒级延迟（本轮两次快照未见丢事件）。 |
| 观察窗为低活动窗口 | 说明 | 21:42:52→21:49:15 主日志仅 +2 条 I、chat +2 行；链路「在线」性以既有记录 + 快照不改 PIDs + `state.ready` 推进佐证。 |
| 观察项未验证（沿巡检，不做本轮修复） | 未验证 | `avatar_card:670` E（12:30:01 孤立单次，无复发）、P2-C 2 次、`/admin` 已管理员失败分支、Timer 操作者停用、M2/M3、W1、P2-A/B/D/E/F、run59 跨批去重、#596、脚本化真机 E2E 等；本轮不宣称已修复。 |

---

## 4. 对「是否可合并并部署」的建议：**GO（条件性）**

1. **可合并**：本地 baseline/candidate 差分证明两处修复有效且无回归（`dispatch_s` 0.6239s→0.0003s；0.4s 墙钟预算 1.8726s→0.4070s；事件契约/正常响应/恢复路径保持）；定向 91 passed、全量 3355 passed、architecture 护栏通过；PR #606 CI `Test pass 5m20s`、OPEN/MERGEABLE/CLEAN；差分仅预期文件、config/脚本未改；无关联 issue；无 fail 项。
2. **合并姿势**：PR 含 2 提交（`ffd48a3` 代码 + `67b1b4c` 报告）→ **必须 squash 为单一提交**；PR 无 `Closes` 行（本轮无关联 issue）；本节点未合并、未部署。
3. **可部署（条件）**：部署后由部署节点/下一轮巡检必须复核：
   - 远端 HEAD == 合并 SHA、SharePlay 新 PID、Appium 200/ready、adb 双设备、主日志推进、`Traceback=0`、无 `recovery.failed`/`retry_failed`；
   - 首个真实 `driver.request_timeout` 样本：`recovery.reinitialized.dispatch_s` 有界（预期接近 0）、`blocked_s ≤ 90s`（配置 `http_timeout`）、`elapsed_s` 有界、`state.ready` 无暂停 gap <300s；
   - 基础状态：`InChatReady` + 双锚点、`ui_lock` 平衡、`queue_size=0`、`party_id` 一致、聊天/播放/命令链路正常；
   - 若部署后仍见 `blocked_s > 90` 或 `state.ready` gap >300s，按 `blocked_s`/`dispatch_s`/`duration_ms` 分段复查（多 attempt 设备不可用等残余风险见 §3）。
4. **已知限制**：本轮真机修复路径未被演练（不可据此宣称真机已修复）；巡检争用因果未证实；验收阶段未合并/未部署。

---

## 5. 交付与纪律

- 验收目录：`docs/acceptance/blackbox-acceptance/2026-12-20-run65-recovery-dispatch-timeout/`
  - `acceptance-contract.md`（v1.0，18 条 AC）
  - `precondition-report.md`（10/10 passed + 验收开始前远端基线）
  - `testing-checklist.md`（11 个 test case，含结果汇总）
  - `execution-report.md`
  - `probes/run65_probe.py`
  - `evidence/`：`snapshot-script.sh`、`remote-snap1.txt`、`remote-snap2.txt`、`remote-ready-gaps.txt`、`probe-baseline.txt`、`probe-candidate.txt`、`pytest-targeted-candidate.txt`、`pytest-targeted-baseline.txt`、`pytest-full-candidate.txt`、`pr-metadata.txt`、`issue-check.txt`、`preconditions.txt`、`diff-scan.txt`、`diff-log-silence.txt`
- 本报告：`docs/patrol/run65-accept-report.md`。
- 纪律：远端仅 `herdr --machine ushare-play-103 pane list/read/run`，注入前核对 `terminal_title`+cwd，仅向 `w1:pA` 注入只读脚本（`/tmp/run65_accept_probe.sh`，输出 `/tmp/run65_accept_snap1.out`、`/tmp/run65_accept_snap2.out`）；未触碰 `./appium.sh`/`bash ./run.sh`/`tail -f`/`sqlite_web` 面板；未 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；未重启服务、未 `adb connect`、未 `git pull`、未改遗留物；本地未改产品代码、未 `git add`/`commit`/`push`；未合并/未部署；未启动子 agent。
- **本轮无新增开发项（无 open development demands）**；发现的问题会报告编排者，由修复节点处理。
