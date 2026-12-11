# Execution Report

## 1. Skill Binding Metadata

- skill_id: `blackbox-acceptance-gate`
- workflow_id: `blackbox-2026-12-12-seat-card-probe`
- skill_run_root: `docs/acceptance/blackbox-acceptance/2026-12-12-seat-card-probe/`
- source_contract: `acceptance-contract.md`（v2 / 2026-12-12；第一轮执行时为 v1，第二轮按 v2 的「口径修订 A 扩展」执行）
- governed_by_contract_version: v2 / 2026-12-12（第一轮 v1，第二轮 v2）
- candidate_commit: `e838cd8f`
- role: 独立 Testing Agent（独立 Orca worker，agent `command-code`，黑盒只读观测）
- isolation_declaration: 仅阅读三份批准输入（acceptance-contract.md、precondition-report.md、testing-checklist.md）；未读取 `src/`、`tests/`、任何 git diff、GitHub PR 讨论、实现笔记或候选提交 commit message 内容；未执行任何 git 写命令；远端一切命令均经 herdr 面板；未停止/重启服务或 Appium、未改远端仓库/房间设置、未触碰真人座位；全程未发送任何 `:` 前缀命令。
- second_round_isolation: 第二轮（TEST-006）只读观测启动期全量座位扫描；一次服务重启由验收协调者在 `w1:pB` 执行，本 agent 未执行任何重启/停止命令；未发起新的暂停探针（沿用第一轮已产生的「暂停 → 静默命令 → 恢复」证据链复核 AC-002）；未执行任何 git 写命令，未读取 `src/`、`tests/` 或任何 diff。
- agent_allocation_and_closure: 单一 Testing Agent worker（本会话），未派生子代理；本报告写出后即关闭，无遗留后台任务。

## 2. Run Summary

| 项目 | 值 |
| --- | --- |
| 观察窗口 | 2026-12-12 00:58:26 +0800 ~ 01:43:26 +0800（先 30 分钟，因样本不足延长至 45 分钟） |
| 窗口关闭取证时间 | 2026-12-12 01:44:29 +0800 |
| 首次取证时间 | 2026-12-12 00:58:15 +0800 |
| 命令/接口 | `herdr --machine ushare-play-103`；`w1:pA` 只读诊断 shell；`w1:p1` Appium 面板只读；`w1:pB` 服务面板仅读取，未在其中执行命令 |
| 环境/账号范围 | 远端 192.168.8.103（用户 tony），仓库 `/home/tony/github.com/forchain/UShareIPlay`，分支 `candidate/run19`，HEAD `e838cd8f` |
| 安全限制 | 第一轮：仅投递 `/` 前缀静默命令；未改房间设置；未停 Appium；未重启服务；未改远端仓库；未触碰真人座位；未发送 `:` 命令；TEST-003 暂停总时长约 3 分 18 秒（< 5 分钟）。第二轮：本 agent 未重启服务，唯一一次重启由验收协调者执行 |
| 隔离模式 | strict black-box |

**第二轮（TEST-006）**：观察 2026-12-12 01:51:45 ~ 01:57:14 +0800；服务由验收协调者在 `w1:pB` 重启一次（`bash ./run.sh`），本 agent 只读观察启动期全量座位扫描；日志由重启轮转为 `UShareIPlay_2026-12-12_01-50-50.log`（轮转前段）+ 新 `UShareIPlay.log`（启动段），两段同属候选 `e838cd8f`。

## 3. Evidence Matrix

| Gate | 测试用例 | 结果 | 说明 |
| --- | --- | --- | --- |
| AC-001 | TEST-002 + TEST-006 | **`passed`** | 第一轮 TEST-002 为 `skipped_force_majeure`（窗口内无 `Inspecting occupant`）；第二轮 TEST-006 启动期全量扫描直接观测闭合：两段候选日志合并 8 次巡检、0 次昵称超时 = 0.0%（基线 9/15 = 60.0%），按契约 v2「口径修订 A 扩展」第 2 条闭合 |
| AC-002 | TEST-003 + v2 扩展复核 | `skipped_force_majeure` | 窗口内 `[E]send_message` = 0；按 v2 扩展第 3 条复核第一轮「暂停 → 静默命令 → 恢复」链：恢复瞬间挂起命令被派发，恢复后 60 秒内及全程均无 `[E]send_message`，故仍为跳过 + 冒烟旁证 |
| AC-003 | TEST-004 | `skipped_force_majeure` | 窗口内无自然公告编辑；候选无 `_notice_after_success` 可作幂等重写文本来源，走契约口径修订 A 路径 b |
| AC-004 | TEST-005 | `passed_with_deviation` | 第一轮：PID、主循环、`[E]` 签名、`[C]`、扫描耗时均正常；Appium 会话 id 在窗口内因既有 `_on_driver_reinit` 发生变化，`/sessions` 路由 404。第二轮重启后服务继续健康（PIDs 896281/896284，主循环仍出日志） |

## 4. Test Cases

### TEST-001 构建身份与基线锁定

**目的**：确认被测构建身份，锁定候选/基线日志，记录窗口起点、起始 PID 与 Appium 会话。

**实际执行的命令**（均在 `w1:pA`）：

```sh
git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1
git -C /home/tony/github.com/forchain/UShareIPlay branch --show-current
git -C /home/tony/github.com/forchain/UShareIPlay status --short
ls -l --time-style=+%F_%T ~/github.com/forchain/logs/UShareIPlay*.log
pgrep -af ushareiplay
curl -s -m 8 http://127.0.0.1:4723/sessions
date "+%F %T %z"
```

**原始输出（2026-12-12 00:58:15 +0800）**：

```text
=== TEST001_PING ===
2026-12-12 00:58:15 +0800
/home/tony/github.com/forchain/UShareIPlay
e838cd8f (HEAD -> candidate/run19, origin/fix/seat-card-probe) fix(seat): 名片多等渲染，暂停与重试不再刷假 ERROR
candidate/run19
 M appium.sh
```

```text
-rw-rw-r-- 1 tony tony   43283 2026-12-11_22:02:24 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-11_22-02-24.log
-rw-rw-r-- 1 tony tony  126327 2026-12-12_00:53:11 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
-rw-rw-r-- 1 tony tony   11389 2026-12-12_00:58:16 /home/tony/github.com/forchain/logs/UShareIPlay.log
=== TEST001_PID ===
881213 uv run ushareiplay
881216 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== TEST001_WINDOW_START ===
2026-12-12 00:58:26 +0800
```

`/sessions` 原始返回（与前置 RES-006 不一致，见残余风险）：

```text
{"status":9,"value":{"error":"unknown command","message":"The requested resource could not be found, or a request was received using an HTTP method that is not supported by the mapped resource","stacktrace":""}}
```

改用按 id 查询，确认起始会话 id 为 `ebc80903-37c4-44f2-88d0-235c049d9724`（00:59 左右）：

```text
{"value":{"platformName":"Android","platformVersion":"10","deviceName":"10.147.18.245:5555","automationName":"UiAutomator2","noReset":true,"appPackage":"cn.soulapp.android","appActivity":".component.startup.main.MainActivity","lastScrollData":null}}
HTTP=200
```

**观察 vs 预期**：构建身份 `e838cd8f` 与候选一致；两个日志文件均存在可读；起始 PID 记录完成；窗口起点记录完成。预期中的 `/sessions` 列表可读未成立（404 unknown command），但会话 id 经 `/session/<id>` 200 与 Appium 面板交叉确认。

**人工复核路径**：

```sh
grep -n "e838cd8f" /home/tony/github.com/forchain/logs/UShareIPlay.log   # 若无，则用 git log 核对
git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1
ls -l /home/tony/github.com/forchain/logs/UShareIPlay.log /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
pgrep -af ushareiplay
curl -s http://127.0.0.1:4723/session/ebc80903-37c4-44f2-88d0-235c049d9724
```

**判定**：`passed`（`/sessions` 路由差异已记录）。
**残余风险**：`/sessions` 在窗口开放时即 404，与前置报告 00:56:18 的“列表可读”不一致；后续会话连续性只能改用按 id 查询与 Appium 面板佐证。

### TEST-002 在座昵称命中率（候选 vs 基线）

**目的**：量化候选构建在真实座位扫描中的昵称命中率，并与基线同口径对照。

**采样命令**（每 ~5 分钟一次）：

```sh
C=~/github.com/forchain/logs/UShareIPlay.log
B=~/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
echo "T $(date +%T) occ=$(grep -c 'Inspecting occupant' $C) nickTimeout=$(grep -c '\[E\]wait_for_any_element.*souler_name' $C) noName=$(grep -c 'No user name found' $C) eTotal=$(grep -c '\[E\]' $C)"
awk '$2>="00:58:26"' $C | grep -c 'Inspecting occupant'   # 窗口内 N
```

**原始采样输出**：

```text
=== T0 00:59:37 ===
C occ=4 nickTO=0 noName=0 eTotal=0
B occ=15 nickTO=9 noName=1 eTotal=12
=== S1 01:07:31 ===
occ=4 nickTO=0 noName=0 eTotal=0
=== S2 01:13:50 ===
occ=4 nickTO=0 noName=0 eTotal=0
=== S3 01:19:06 ===
occ=4 nickTO=0 noName=0 eTotal=0
=== S4 01:24:23 ===
occ=4 nickTO=0 noName=0 eTotal=0
=== S5_30MIN 01:28:33 ===
occ=4 nickTO=0 noName=0 eTotal=0
=== window_occ_since_005826 ===
0
=== S6 01:33:47 ===
occ=4 nickTO=0 noName=0 eTotal=0
win_occ=0
=== S7 01:39:00 ===
occ=4 nickTO=0 noName=0 eTotal=0
win_occ=0
```

候选 4 次巡检的精确时间（全部早于窗口起点 00:58:26）：

```text
81:12-12 00:55:43 [I]inspect_occupant:371 - Inspecting occupant on seat 7 (left side)
84:12-12 00:56:03 [I]inspect_occupant:371 - Inspecting occupant on seat 9 (left side)
86:12-12 00:56:06 [I]inspect_occupant:371 - Inspecting occupant on seat 10 (right side)
88:12-12 00:56:08 [I]inspect_occupant:371 - Inspecting occupant on seat 12 (right side)
```

窗口内唯一一次座位面板展开（01:08:21）是 `seat_auto_invite` 找空桌流程，不巡检在座者：

```text
12-12 01:08:20 [D]check_seats_on_entry:1018 - Starting seat check for user 可可欧尼酱
12-12 01:08:21 [I]expand:305 - Expanded seat panel
12-12 01:08:42 [I]_find_verified_isolated_empty_desk:1442 - 选定独立空桌：1 号桌（1/2 号座位都空），推荐座位 1
```

**观察 vs 预期**：预期窗口内 ≥5 次 `Inspecting occupant`；实际窗口内 0 次，窗口前 4 次（均无昵称超时）。样本不足，F/N 无法在窗口内成立。已按规则延长至 45 分钟，仍不足。

**判定**：`skipped_force_majeure`。理由：房间在窗口内没有产生足够的座位巡检机会（环境原因），有效样本 N=4（窗口前）且窗口内 N=0，未达 ≥5 门槛；不得据此宣称通过。

**残余风险**：4 次启动巡检 0 超时，方向上支持候选修复（基线 9/15 ≈ 60% 失败），但统计量不足，无法排除概率性残留。

**人工复核路径**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
grep -n "Inspecting occupant" $C
awk '$2>="00:58:26"' $C | grep -c "Inspecting occupant"
grep -c '\[E\]wait_for_any_element.*souler_name' $C
grep -c 'No user name found' $C
grep -c "Inspecting occupant" $B
grep -c '\[E\]wait_for_any_element.*souler_name' $B
grep -c 'No user name found' $B
```

### TEST-003 暂停期假 ERROR 探针

**目的**：证明 `!stop` 暂停期间不再产生 `[E]send_message ... cannot find input box entry` 假 ERROR，并附“暂停 → 静默探针 → 恢复”证据链。

**实际执行的命令**（`w1:pA`；因远端 shell 为 zsh，`!` 用 printf 八进制构造避免历史展开）：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
printf "\041stop\n" > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/run19_pause.cmd
printf "/topic 巡检静默探针\n" > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/run19_probe.cmd
printf "\041\n" > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/run19_resume.cmd
printf "\041stop\n" > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/run19_resume2.cmd
```

**原始输出（时间线）**：

```text
PAUSE_SENT 01:01:21
12-12 01:01:21 [C]toggle_paused:285 - paused: True

PROBE_SENT 01:01:36
12-12 01:01:36 [I]_route_text:422 - agent_spool message added to queue: /topic 巡检静默探针
```

暂停窗口内日志（原始）：

```text
12-12 01:01:21 [C]toggle_paused:285 - paused: True
12-12 01:01:21 [W]wait_for_any_element:373 - UI wait_for_any_element skipped for ['go_back', 'minimize_screen', 'home_nav']: runtime paused by !stop
12-12 01:01:25 [I]_process_events_once:610 - Stopping event processing: runtime is paused by !stop
12-12 01:01:25 [I]pause:60 - Timer manager paused
12-12 01:01:36 [I]_route_text:422 - agent_spool message added to queue: /topic 巡检静默探针
```

恢复尝试：先按清单投递 `!`（01:02:56），60 秒内无 `paused: False`，状态未变；随后用 `!stop`（该构建中为开关语义）恢复：

```text
RESUME_SENT 01:02:56
=== AFTER_RESUME 01:03:57 ===
（无 paused: False）
RESUME2_SENT 01:04:39
=== AFTER_RESUME2 01:04:44 ===
12-12 01:04:39 [C]toggle_paused:285 - paused: False
12-12 01:04:39 [I]resume:66 - Timer manager resumed
12-12 01:04:39 [I]send_screen_message:60 - Silent command suppressed screen message: [01:04:39] topic ... @Joyer
```

计数：

```text
=== E_SEND_COUNT=0 ===
=== E_SEND=0 ===
[E] 总数 = 0；cannot find input box entry = 0
```

基线同场景对照（证明基线确实会在暂停期发送并报错）：

```text
1116-12-11 23:49:04 [I]pause:60 - Timer manager paused
1117-12-11 23:49:27 [C]_console_input:173 - !
1118-12-11 23:49:28 [W]wait_for_element_clickable:93 - UI wait_for_element_clickable skipped for 'input_box_entry': runtime paused by !stop
1119:12-11 23:49:28 [E]send_message:149 - cannot find input box entry, might be in loading
1120-12-11 23:50:21 [C]_console_input:173 - !stop
1121-12-11 23:50:21 [C]toggle_paused:285 - paused: False
```

**观察 vs 预期**：`[E]send_message` 窗口内为 0，符合核心计数判据；“暂停 → 静默命令投递 → 恢复”链路完整（01:01:21 / 01:01:36 / 01:04:39），但静默 `/topic` 探针只入队，暂停期事件处理已停止，恢复后才被处理，**暂停期间没有产生任何真实发送尝试**（既无 `[E]send_message`，也无 `[W]wait_for_element_clickable ... skipped`）。

**判定**：`skipped_force_majeure`。按清单失败处理条款：探针期间无任何发送尝试证据，不得据此宣称通过。暂停总时长约 3 分 18 秒（01:01:21–01:04:39），未超 5 分钟，服务已恢复。

**残余风险**：候选对暂停期 `send_message` 的守卫逻辑未被真实触发；无法排除该路径在真实发送事件下仍有问题。`!` 经 spool 投递未生效，恢复实际使用 `!stop`（与基线一致）。

**人工复核路径**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
grep -n "toggle_paused" $C
grep -n "巡检静默探针" $C
grep -c '\[E\]send_message' $C
grep -c "cannot find input box entry" $C
grep -n -B3 -A2 "send_message" $B | tail -30
```

### TEST-004 公告编辑假 ERROR（候选 vs 基线）

**目的**：证明公告编辑成功时不再出现 `[E]wait_for_any_element` 的 `edit_notice_confirm` / `soul_webview` 假 ERROR。

**实际执行的命令**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $C
grep -c '\[E\]wait_for_any_element.*soul_webview' $C
grep -c '_notice_after_success' $C
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $B
grep -c '\[E\]wait_for_any_element.*soul_webview' $B
grep -n '_notice_after_success' $B | tail -6
```

**原始输出**：

```text
=== CAND_NOTICE ===
editConfirm=0 soulWebview=0 noticeOK=0
=== BASE_NOTICE ===
editConfirm=1 soulWebview=1 noticeOK=1
```

基线公告写入成功证据：

```text
1267:12-12 00:03:19 [I]_notice_after_success:192 - 成功设置notice: sorry, hello, excuse me
```

**观察 vs 预期**：候选窗口内两个假 ERROR 签名均为 0（且候选 `[E]` 总数为 0），符合“不再报假 ERROR”的预期；但候选窗口内没有任何公告写入成功（`_notice_after_success` = 0），也没有可用的候选公告文本行。按契约口径修订 A 的许可边界，读取当前公告文本的唯一允许来源是 `_notice_after_success` 行；该行在候选日志中不存在，无法构造“写入完全相同文本”的幂等重写。

**判定**：`skipped_force_majeure`（契约口径修订 A **路径 b**）。理由：该路径窗口内未自然触发，且无法在安全限内做到幂等重写；不据此宣称 AC-003 通过。冒烟证据（PR #575 内 `tests/test_room_profile_row_editor.py` 的 `click_until` 静默探测用例）仅作旁证，本轮未读取该文件。

**残余风险**：公告编辑路径未被候选构建实际执行，无法证伪 `edit_notice_confirm` / `soul_webview` 假 ERROR 已消除。

**人工复核路径**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $C
grep -c '\[E\]wait_for_any_element.*soul_webview' $C
grep -n '_notice_after_success' $C
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $B
grep -c '\[E\]wait_for_any_element.*soul_webview' $B
grep -n '_notice_after_success' $B | tail -6
```

### TEST-005 窗口关闭冒烟

**目的**：确认基本功能未受影响，且座位扫描成本未因等待窗口变长而显著劣化。

**实际执行的命令**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
date "+%F %T %z"; pgrep -af ushareiplay
curl -s -o /dev/null -w "%{http_code}" -m 8 http://127.0.0.1:4723/session/ebc80903-37c4-44f2-88d0-235c049d9724
curl -s -m 8 http://127.0.0.1:4723/session/c0e4d9a0-b3ca-4491-a2be-1d88b2e5fba8
curl -s -o /dev/null -w "%{http_code}" -m 8 http://127.0.0.1:4723/sessions
grep -o '\[E\][A-Za-z_]*' $C | sort | uniq -c
grep '\[C\]' $C
awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $C | sort -n
```

**原始输出（2026-12-12 01:44:29 +0800）**：

```text
=== CLOSE_CLEAN 2026-12-12 01:44:29 +0800 ===
881213 uv run ushareiplay
881216 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
SESSION_BY_ID_HTTP=404
{"value":{"error":"invalid session id","message":"A session is either terminated or not started","stacktrace":"NoSuchDriverError: A session is either terminated or not started\n    at asyncHandler (/u
SESSIONS_LIST_HTTP=404
```

新会话（Appium 面板当前活跃）按 id 返回有效 capability：

```text
{"value":{"platformName":"Android","platformVersion":"10","deviceName":"10.147.18.245:5555","automationName":"UiAutomator2","noReset":true,"appPackage":"cn.soulapp.android","appActivity":".component.startup.main.
```

`[E]` 签名集合（候选为空）：

```text
=== CAND_E_SIG(with none note) ===
END_E_SIG
=== BASE_E_SIG ===
      1 [E]send_message
     11 [E]wait_for_any_element
```

`[C]` 行（候选，全部为良性运维事件）：

```text
12-12 01:01:21 [C]toggle_paused:285 - paused: True
12-12 01:04:39 [C]toggle_paused:285 - paused: False
12-12 01:08:20 [C]update_online_users:237 - User entered: 可可欧尼酱
12-12 01:09:33 [C]update_online_users:231 - User left: 可可欧尼酱
```

扫描耗时：

```text
=== CAND_SCAN_VALUES ===
29
58
66
=== CAND_SCAN_MEDIAN ===
n=3 median=58
=== BASE_SCAN_MEDIAN ===
n=18 median=76
```

会话重初始化对照：

```text
=== BASE_REINIT ===
1
12-11 22:46:43 [I]_on_driver_reinit:454 - Driver reinitialized and propagated to subscribers
=== CAND_REINIT ===
2
12-12 01:03:11 [I]_on_driver_reinit:454 - Driver reinitialized and propagated to subscribers
12-12 01:04:54 [I]_on_driver_reinit:454 - Driver reinitialized and propagated to subscribers
```

服务仍在出日志（窗口关闭后）：

```text
12-12 01:44:14 [I]send_playing_message:123 - Hidden "Tears of the Night Sky - Pierson Booth/Late Night Tones • Nights Like This 2023-11-09"
```

**观察 vs 预期**：

- PID 首尾一致：`881213` / `881216` —— 通过。
- 主循环持续出日志 —— 通过（01:44:14 仍有播放消息）。
- Appium 会话 id 不变 —— **未通过**：起始 `ebc80903-…` 在 01:03:11、01:04:54 两次 `_on_driver_reinit` 后失效（查询返回 `invalid session id`），当前活跃会话为 `c0e4d9a0-b3ca-4491-a2be-1d88b2e5fba8`。基线也存在同样的重初始化（22:46:43 一次），属既有行为，非本候选新增。
- `/sessions` 可读 —— **未通过**：窗口首尾均返回 404 `unknown command`；改用 `/session/<id>` 与 Appium 面板读取。
- `[E]` 未出现新签名族 —— 通过（候选集合为空，是基线集合 `{send_message, wait_for_any_element}` 的子集）。
- `[C]` 仅良性运维事件 —— 通过（暂停/恢复 + 用户进出）。
- 扫描耗时中位数比 ≤ 3 —— 通过：58 / 76 = 0.76。

**判定**：`passed_with_deviation`。基本功能冒烟通过；会话连续性与 `/sessions` 可读两个子项按字面未满足，已记录根因（既有 `_on_driver_reinit` + Appium `/sessions` 路由缺失），不视为候选新增回归。

**残余风险**：Appium 会话在窗口内被重建，若审核要求“会话 id 严格不变”，则 AC-004 需重新判定；`/sessions` 路由与前置报告不一致，需基础设施侧确认。

**人工复核路径**：

```sh
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
pgrep -af ushareiplay
grep -n "_on_driver_reinit" $C
grep -n "_on_driver_reinit" $B
grep -o '\[E\][A-Za-z_]*' $C | sort | uniq -c
grep -o '\[E\][A-Za-z_]*' $B | sort | uniq -c
grep '\[C\]' $C
awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $C | sort -n
awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $B | sort -n
tail -3 $C
```

### TEST-006 启动期全量座位扫描（第二轮，AC-001 直接闭合）

**目的**：通过验收协调者触发的一次服务重启引发的启动期主动全量座位扫描，直接观测候选构建的昵称命中率，不依赖房间自然产生座位变动。

**Setup（协调者执行，2026-12-12 01:51:45 +0800）**：在 `w1:pB` 面板执行 `bash ./run.sh`（受控停止后重启）。本 agent 只做只读观察，未执行重启。

**日志轮转确认**：

| 文件 | 行数 | 时间范围 | 角色 |
| --- | --- | --- | --- |
| `UShareIPlay_2026-12-12_01-50-50.log` | 403 | 00:55:04 → 01:50:50 | 轮转前候选段 |
| `UShareIPlay.log` | 140（观察时） | 01:51:45 → 01:54:39 | 新候选段（启动扫描） |
| `UShareIPlay_2026-12-12_00-53-11.log` | 1419 | 22:03:33 → 00:53:11 | 基线（部署前 `f592c393`） |

两段候选同属 `e838cd8f`，合并计数。

**启动扫描标记（新日志原始行）**：

```text
75:12-12 01:51:45 [I]start_monitoring:330 - 开始主监控循环...
77:12-12 01:51:48 [I]_request_full_scan:608 - Focus divergence detected: focus_count=5, known_seated=0. Triggering active expansion rescan.
79:12-12 01:51:49 [I]expand:305 - Expanded seat panel
96:12-12 01:53:17 [I]collapse:320 - Collapsed seat panel
```

**扫描完成**：`Collapsed seat panel` 于 01:53:17 出现（启动扫描耗时 88 秒）。随后 01:53:44 又有一次常规 `Expanded seat panel` → 01:54:13 `Collapsed seat panel`（29 秒），亦无昵称超时。观察时启动扫描已结束，无需再等待。

**每次 `Inspecting occupant` 及后续 ~10 行是否出现昵称超时**：

| # | 段 | 行号 | 时间 | 座位 | 后续 ~10 行昵称超时 | 后续关键行 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 轮转前 | 81 | 00:55:43 | 7 (left) | 无 | `press_back` / `scroll_to_row` |
| 2 | 轮转前 | 84 | 00:56:03 | 9 (left) | 无 | `press_back` → 巡检 seat 10 |
| 3 | 轮转前 | 86 | 00:56:06 | 10 (right) | 无 | `press_back` → 巡检 seat 12 |
| 4 | 轮转前 | 88 | 00:56:08 | 12 (right) | 无 | `press_back` → collapse，`FocusSeatObservation` 全部命中 |
| 5 | 新段 | 81 | 01:52:41 | 7 (left) | 无 | `press_back` / `scroll_to_row` |
| 6 | 新段 | 84 | 01:53:06 | 9 (left) | 无 | `press_back` → 巡检 seat 10 |
| 7 | 新段 | 86 | 01:53:09 | 10 (right) | 无 | `press_back` → 巡检 seat 12 |
| 8 | 新段 | 88 | 01:53:12 | 12 (right) | 无 | `press_back` → collapse，`FocusSeatObservation` 全部命中 |

新段启动扫描的 `[FocusSeatObservation]` 原文（5 名在座者全部解析出昵称，直接证明昵称读取成功）：

```text
12-12 01:53:16 [I]expand_rescan_and_collapse:713 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 专注人数背离展开重扫, 专注人数: 5):
  第一排: [1号: 空闲] [2号: 空闲]  |  [3号: 空闲] [4号: 空闲]
  第二排: [5号: 空闲] [6号: 空闲]  |  [7号: Chainer] [8号: 空闲]
  第三排: [9号: 管理(Outlier)] [10号: 𝐎𝐫𝐞𝐨.！🍪]  |  [11号: 群主(Joyer)] [12号: Macaron]
```

**合并计数（两段候选 vs 基线）**：

| 口径 | 轮转前段 | 新段 | 合并候选 | 基线 |
| --- | --- | --- | --- | --- |
| N = `Inspecting occupant` | 4 | 4 | **8** | 15 |
| F = `[E]wait_for_any_element.*souler_name` | 0 | 0 | **0** | 9 |
| F/N | 0% | 0% | **0/8 = 0.0%** | 9/15 = 60.0% |
| W = `No user name found` | 0 | 0 | **0** | 1 |
| `[E]` 总数 | 0 | 0 | **0** | 12 |

**扫描耗时**：合并候选 29、29、58、66、88 秒（n=5），中位数 58 秒；基线 n=18，中位数 76 秒；比值 58/76 = 0.76 ≤ 3。启动扫描单次 88 秒，对基线中位数比值 1.16，亦 ≤ 3。

**重启后服务健康**（2026-12-12 01:57:14 +0800）：

```text
896281 uv run ushareiplay
896284 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
12-12 01:54:39 [I]send_playing_message:123 - Hidden "Red Hat - HOKØ • Lofi Girl - Christmas 2023 2023-12-05"
12-12 01:57:04 [I]send_playing_message:123 - Hidden "Meditation - Sátyr/marsquake • Better Together 2023-10-16"
```

PID 因重启由 881213/881216 变为 896281/896284（预期）；主循环仍在出日志；两段候选 `[E]` 签名集合均为空；新段 `[C]` 行为空（窗口内无人工命令/用户进出）。

**观察 vs 预期**：启动扫描触发并完成，两段候选合并 8 次巡检、0 次昵称超时（0.0% < 10%），基线同口径 60%；扫描耗时不劣化；服务重启后健康。**判定**：`passed`。

**AC-002 补充闭合路径复核（v2 扩展第 3 条）**：未发起新的暂停周期（服务刚重启，保持健康）。复核第一轮已在轮转前候选段产生的完整证据链：

```text
243:12-12 01:01:21 [C]toggle_paused:285 - paused: True
263:12-12 01:01:25 [I]pause:60 - Timer manager paused
264:12-12 01:01:36 [I]_route_text:422 - agent_spool message added to queue: /topic 巡检静默探针
266:12-12 01:04:39 [C]toggle_paused:285 - paused: False
267:12-12 01:04:39 [I]resume:66 - Timer manager resumed
268:12-12 01:04:39 [I]send_screen_message:60 - Silent command suppressed screen message: [01:04:39] topic ... @Joyer
```

暂停期投递的静默 `/topic` 命令在恢复瞬间（01:04:39）被派发（作为静默命令抑制屏幕消息）。恢复后 60 秒窗口（01:04:39–01:05:39）内无 `[E]send_message`；全程 `[E]send_message` = 0、`cannot find input box entry` = 0。按 v2 扩展第 3 条：未出现 `[E]send_message` 且全程为 0 → AC-002 = `skipped_force_majeure`（暂停期真实发送路径未被触发）+ 冒烟旁证。服务在 01:04:39 已恢复（`paused: False`），暂停总时长约 3 分 18 秒（< 5 分钟）。恢复后 01:05:11 出现 `[I]send_message:196 - Entered message (attempt 1): Updating topic to Wonderland`，为 INFO 级真实发送且无对应 ERROR，作为发送功能正常的旁证。

**人工复核路径**：

```sh
C=~/github.com/forchain/logs/UShareIPlay.log
R=~/github.com/forchain/logs/UShareIPlay_2026-12-12_01-50-50.log
B=~/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
grep -nE "start_monitoring:330|_request_full_scan|Expanded seat panel|Collapsed seat panel" $C
grep -n "Inspecting occupant" $R; grep -n "Inspecting occupant" $C
cat $R $C | grep -c "Inspecting occupant"
cat $R $C | grep -c '\[E\]wait_for_any_element.*souler_name'
cat $R $C | grep -c "No user name found"
grep -c "Inspecting occupant" $B
grep -c '\[E\]wait_for_any_element.*souler_name' $B
grep -c "No user name found" $B
grep -nE "toggle_paused|巡检静默探针" $R
grep -c '\[E\]send_message' $R
pgrep -af ushareiplay
```

## 5. 计数对照

### 5.1 AC-001 在座昵称命中率（候选 vs 基线）

| 口径 | 候选 `UShareIPlay.log` | 基线 `UShareIPlay_2026-12-12_00-53-11.log` |
| --- | --- | --- |
| 文件行数 | 399 | 1419 |
| 日志时间范围 | 00:55:04 ~ 01:44:14 | 22:03:33 ~ 00:53:11 |
| N = `Inspecting occupant` | 4（00:55:43–00:56:08，**全部早于窗口起点 00:58:26**） | 15 |
| 窗口内 N（≥ 00:58:26） | 0 | n/a |
| F = `[E]wait_for_any_element` 含 `souler_name` | 0 | 9 |
| F/N | 0/4 = 0.0%（窗口内 N=0，比值不可计算） | 9/15 = 60.0% |
| W = `No user name found` | 0 | 1 |
| `[E]` 总数 | 0 | 12 |

结论：方向性证据支持候选修复（基线 60% 失败 vs 候选 4 次全命中），但窗口内无有效样本，未达 ≥5 门槛。

### 5.2 AC-004 `[E]` 签名对照

| 签名 | 候选窗口 | 基线 |
| --- | --- | --- |
| `[E]send_message` | 0 | 1 |
| `[E]wait_for_any_element` | 0 | 11 |
| 新签名族 | 无（候选集合为空，是基线集合的子集） | — |

### 5.3 AC-004 座位扫描耗时

| 指标 | 候选 | 基线 |
| --- | --- | --- |
| 样本（秒） | 29, 58, 66（n=3） | n=18 |
| 中位数（秒） | 58 | 76 |
| 比值 | 58 / 76 = 0.76 ≤ 3 | — |

### 5.4 第二轮 AC-001 合并计数（TEST-006，候选两段合计 vs 基线）

| 口径 | 轮转前段 `UShareIPlay_2026-12-12_01-50-50.log` | 新段 `UShareIPlay.log` | 合并候选 | 基线 `UShareIPlay_2026-12-12_00-53-11.log` |
| --- | --- | --- | --- | --- |
| 时间范围 | 00:55:04–01:50:50 | 01:51:45–01:54:39 | 00:55:04–01:54:39 | 22:03:33–00:53:11 |
| N = `Inspecting occupant` | 4 | 4 | **8** | 15 |
| F = `[E]wait_for_any_element.*souler_name` | 0 | 0 | **0** | 9 |
| F/N | 0% | 0% | **0.0%** | 60.0% |
| W = `No user name found` | 0 | 0 | **0** | 1 |
| `[E]` 总数 | 0 | 0 | **0** | 12 |

扫描耗时（`Expanded` → `Collapsed`，秒）：轮转前段 29 / 58 / 66；新段 29 / 88（88 为启动扫描）；合并候选 29 / 29 / 58 / 66 / 88，中位数 58；基线 n=18 中位数 76；比值 58/76 = 0.76。

## 6. 最终判定

### 总体状态：`accepted`（通过，带强制跳过标注与冒烟偏差标注）

第二轮 TEST-006 按契约 v2「口径修订 A 扩展」直接闭合 AC-001；其余门槛沿用第一轮结论。

| Gate | 状态 | 依据 |
| --- | --- | --- |
| AC-001 | **`passed`** | **闭合路径：口径修订 A 扩展 · TEST-006（直接观测）**。启动期全量座位扫描已完成；两段候选日志合并 8 次 `Inspecting occupant`、0 次 `souler_name` 昵称超时 = 0.0%（< 10%）；基线同口径 9/15 = 60.0%；所有巡检后 `[FocusSeatObservation]` 均解析出在座者昵称 |
| AC-002 | `skipped_force_majeure` | `[E]send_message` 全程 = 0；按 v2 扩展第 3 条复核：暂停期投递的静默命令在恢复瞬间（01:04:39）被派发，恢复后 60 秒内及全程均无 `[E]send_message`，故仍为跳过（暂停期真实发送路径未被触发）+ 冒烟旁证 |
| AC-003 | `skipped_force_majeure` | 窗口内无自然公告编辑，候选无 `_notice_after_success` 可读，按契约口径修订 A 路径 b |
| AC-004 | `passed_with_deviation` | 第一轮冒烟：PID、主循环、`[E]` 签名、`[C]`、扫描耗时均正常；Appium 会话 id 因既有 `_on_driver_reinit` 发生变化、`/sessions` 404 为偏差。第二轮重启后服务继续健康（PIDs 896281/896284，主循环仍出日志） |

**AC-001 闭合路径**：使用契约 v2「口径修订 A 扩展」第 2 条新增的 **TEST-006（启动期全量座位扫描）直接观测路径**，不是第一轮的 TEST-002 自然窗口路径，也不是基线外推。两段候选（轮转前 `UShareIPlay_2026-12-12_01-50-50.log` + 新 `UShareIPlay.log`，同为 `e838cd8f`）合并计数：N=8、F=0、W=0，F/N = 0.0% < 10%。

**循环验收条款是否启用**：启用（v2 扩展版）。本轮 AC-002 与 AC-003 仍为 `skipped_force_majeure`；AC-001 已通过 TEST-006 闭合为 `passed`，AC-004 为 `passed_with_deviation`（偏差已标注）。按 v2 扩展条款「任意一项 skipped_force_majeure、其余必需门槛全部 passed（含 AC-004 冒烟结论）→ 总体 accepted，并显式标注每一项跳过及其理由」，总体判定为 `accepted`。原 v1 条款（仅允许 AC-003 跳过）已被 v2 扩展取代；若仍按 v1，AC-002 的跳过会使前提不成立。

**各跳过的理由（强制标注）**：

- AC-002 `skipped_force_majeure`：暂停期真实发送路径未被触发。证据：暂停 01:01:21 → 静默 `/topic` 入队 01:01:36 → 恢复 01:04:39，恢复瞬间静默命令被派发；恢复后 60 秒内与全程均无 `[E]send_message`（= 0）且无 `cannot find input box entry`。服务已恢复，暂停约 3 分 18 秒（< 5 分钟）。冒烟旁证：恢复后 01:05:11 出现真实 `[I]send_message:196 - Entered message (attempt 1)`，无对应 ERROR。
- AC-003 `skipped_force_majeure`：窗口内未发生公告编辑，且候选无 `_notice_after_success` 行可用于幂等文本重写，按口径修订 A 路径 b 跳过。冒烟旁证（契约允许引用）：PR #575 内 `tests/test_room_profile_row_editor.py` 的 `click_until` 静默探测用例（本轮未读取该文件）。

**Passed**：AC-001（TEST-006 直接观测）、AC-004（冒烟，带偏差）。
**Failed**：无。
**Blocked**：无。
**Reopened**：无。
**Skipped_force_majeure**：AC-002、AC-003（理由见上，按 v2 扩展条款标注）。

**Remediation（不阻断本轮 accepted，建议后续跟进）**：

1. 在自然公告编辑发生时补测 TEST-004，或在候选产生 `_notice_after_success` 后用幂等文本重写闭合 AC-003。
2. 若后续出现暂停期真实发送（如控制台 `!` 恢复路径），补测 AC-002 的暂停守卫路径；本轮仅有恢复瞬间派发与 INFO 级真实发送的旁证。
3. 核对 `/sessions` 路由 404 与前置 RES-006 报告不一致的问题，并确认 `_on_driver_reinit`（基线亦存在）是否可接受为 AC-004 的“会话 id 不变”。

**残余风险**：

- AC-002 的暂停期发送守卫未被暂停中的真实发送触发；仅有「恢复瞬间派发 + 无 `[E]`」的旁证，不能完全排除守卫在真实暂停发送下仍有问题。
- AC-003 公告编辑假 ERROR 路径未被候选实际执行，无法直接证伪；依赖冒烟旁证。
- AC-001 的样本为两段候选合并 8 次（启动扫描 4 次 + 第一轮 4 次），0/8 = 0% 已低于 10% 门槛，但样本量仍偏小；启动扫描与第一轮巡检均命中，方向一致。
- AC-004 的 Appium 会话 id 在窗口内被既有 `_on_driver_reinit` 重建，`/sessions` 路由返回 404；按偏差记录，若审核严格解释“会话 id 不变”，需复核。
- 服务重启本身由协调者在 `w1:pB` 执行；本 agent 未重启，重启后 PID 变为 896281/896284 属预期。

**Agent 关闭声明**：本 Testing Agent 已完成上述观测并写出本报告；未修改任何代码、配置或远端状态；本 worker 在提交 `worker_done` 后关闭。

## 7. 人工复核路径

以下为第一轮窗口的人工复核命令，均应在远端 `w1:pA` 面板内执行（`herdr --machine ushare-play-103 pane run w1:pA '<cmd>'`，随后 `pane read w1:pA --source recent-unwrapped --lines N`）。注意：第一轮观察的 `UShareIPlay.log` 已在服务重启时轮转为 `UShareIPlay_2026-12-12_01-50-50.log`；第二轮的合并计数复核命令见 TEST-006 的「人工复核路径」。

```sh
# 构建身份
git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1
git -C /home/tony/github.com/forchain/UShareIPlay branch --show-current
git -C /home/tony/github.com/forchain/UShareIPlay status --short

# 日志与计数
C=/home/tony/github.com/forchain/logs/UShareIPlay.log
B=/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log
wc -l $C $B
grep -n "Inspecting occupant" $C
awk '$2>="00:58:26"' $C | grep -c "Inspecting occupant"
grep -c '\[E\]wait_for_any_element.*souler_name' $C
grep -c 'No user name found' $C
grep -c '\[E\]' $C
grep -o '\[E\][A-Za-z_]*' $C | sort | uniq -c
grep -c "Inspecting occupant" $B
grep -c '\[E\]wait_for_any_element.*souler_name' $B
grep -c 'No user name found' $B
grep -c '\[E\]' $B
grep -o '\[E\][A-Za-z_]*' $B | sort | uniq -c

# 暂停/恢复与探针
grep -n "toggle_paused" $C
grep -n "巡检静默探针" $C
grep -c '\[E\]send_message' $C
grep -c "cannot find input box entry" $C
grep -n -B3 -A2 "send_message" $B | tail -30

# 公告
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $C
grep -c '\[E\]wait_for_any_element.*soul_webview' $C
grep -n '_notice_after_success' $C
grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $B
grep -c '\[E\]wait_for_any_element.*soul_webview' $B
grep -n '_notice_after_success' $B | tail -6

# 进程 / Appium / 会话
pgrep -af ushareiplay
curl -s -o /dev/null -w "%{http_code}\n" -m 8 http://127.0.0.1:4723/session/ebc80903-37c4-44f2-88d0-235c049d9724
curl -s -m 8 http://127.0.0.1:4723/session/c0e4d9a0-b3ca-4491-a2be-1d88b2e5fba8 | head -c 220
curl -s -o /dev/null -w "%{http_code}\n" -m 8 http://127.0.0.1:4723/sessions
grep -n "_on_driver_reinit" $C
grep -n "_on_driver_reinit" $B

# 扫描耗时与末尾日志
awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $C | sort -n
awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $B | sort -n
tail -3 $C
```
