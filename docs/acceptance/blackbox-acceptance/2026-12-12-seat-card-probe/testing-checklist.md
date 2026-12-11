# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-seat-card-probe
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-seat-card-probe/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001, AC-004 | 确认被测构建身份，锁定候选日志与基线日志两个对照文件，并记录窗口起点 | 无需特殊准备；命令一律在 `w1:pA` 诊断面板内执行 | 1) 读远端构建身份：`git --no-pager log --oneline -1`、`git branch --show-current`、`git status --short`（**只读**，不得执行任何 git 写命令）。2) 列出日志文件 `ls -1 --time-style=+%m-%d_%H:%M ~/github.com/forchain/logs/UShareIPlay*.log`。3) 记录候选日志 `~/github.com/forchain/logs/UShareIPlay.log` 与基线日志 `~/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log`（部署前构建的日志）。4) 记录窗口起点时间 `date "+%F %T %z"`。5) 记录起始进程与 Appium 会话：`pgrep -af ushareiplay`、`curl -s -m 8 http://127.0.0.1:4723/sessions` | 构建身份可核对为候选提交；两个日志文件均存在可读；起始 PID 与 Appium 会话 id 被记录 | 构建身份、起始 PID、Appium 会话 id、两个日志文件路径与大小、窗口起点时间 | 若日志文件不存在或读不到 → 记录 `blocked` 并停止；若构建身份与候选不符 → 记录 `failed` 并停止 | pending |
| TEST-002 | AC-001 | 量化候选构建的「在座昵称命中率」，并与基线同口径对照 | 观察窗口开始。窗口长度 ≥ 30 分钟；若窗口内 `Inspecting occupant` 事件 < 5 次，延长至最多 45 分钟再判定 | 每 ~5 分钟采样一次候选日志（命令见下），直到窗口关闭。采样命令：<br>`C=~/github.com/forchain/logs/UShareIPlay.log; B=~/github.com/forchain/logs/UShareIPlay_2026-12-12_00-53-11.log; echo "T $(date +%T) occ=$(grep -c 'Inspecting occupant' $C) nickTimeout=$(grep -c '\[E\]wait_for_any_element.*souler_name' $C) noName=$(grep -c 'No user name found' $C) eTotal=$(grep -c '\[E\]' $C)"`<br>窗口关闭后计算候选与基线的同口径计数（基线用同一条 grep，只换文件路径） | 候选：`[E]wait_for_any_element` 中含 `souler_name` 的条数 / `Inspecting occupant` 事件数 **< 10%**；`No user name found` 条数相对基线同比例下降 | 每次采样的时间戳与四个计数；窗口起止时间；候选与基线的 N、F、W 三个计数；比值计算过程 | 若窗口内 `Inspecting occupant` 少于 5 次 → 延长窗口至 45 分钟后仍不足 → 记 `skipped_force_majeure`（房间无足够座位巡检机会，理由为环境原因），并如实写明样本量 | pending |
| TEST-003 | AC-002 | 证明暂停期间不再产生 `[E]send_message ... cannot find input box entry` 假 ERROR | 服务处于运行态（TEST-001 已确认）；静默命令 spool 可写（前置 RES-007） | 1) 投递静默暂停命令：`printf '%s\n' '!stop' > ~/github.com/forchain/UShareIPlay/.agent/commands/run19_pause.cmd`。2) 轮询候选日志确认出现 `[C]toggle_paused` 且 `paused: True`（最长 90 秒）。3) 暂停生效后投递一条**静默**探针命令：`printf '%s\n' '/topic 巡检静默探针' > ~/github.com/forchain/UShareIPlay/.agent/commands/run19_probe.cmd`（`/` 前缀 = 静默，不会发到房间）。4) 等待 30–60 秒，检查候选日志中是否出现 `[E]send_message`（尤其是 `cannot find input box entry`）。5) 投递恢复命令：`printf '%s\n' '!' > ~/github.com/forchain/UShareIPlay/.agent/commands/run19_resume.cmd`，确认日志出现 `paused: False`，确认服务恢复出日志。6) 记录窗口内 `[E]send_message` 总数 | 窗口内 `[E]send_message` 计数 = 0；日志中可见「暂停 → 期间投递命令 → 恢复」的完整链路；恢复后服务继续正常出日志 | 暂停/恢复的时间戳与 `toggle_paused` 行；探针投递时间；窗口内 `[E]send_message` 计数；恢复后服务存活的证据 | 若暂停未生效（90 秒内无 `paused: True`）→ 记 `blocked` 并尝试用第二条 `!stop` 重试一次；若探针期间**没有任何发送尝试的证据**（既无 `[E]send_message` 也无 `[W]wait_for_element_clickable ... skipped`）→ 记 `skipped_force_majeure` 并说明未触发，不得据此宣称通过 | pending |
| TEST-004 | AC-003 | 证明公告编辑成功时不再出现 `[E]wait_for_any_element` 的 `edit_notice_confirm` / `soul_webview` 假 ERROR | 候选日志与基线日志均可读 | 1) 基线同口径计数（基线中这两个签名存在）：`grep -c '\[E\]wait_for_any_element.*edit_notice_confirm' $B` 与 `grep -c '\[E\]wait_for_any_element.*soul_webview' $B`。2) 窗口内候选同口径计数。3) 查找窗口内的公告写入成功证据：`grep -n '_notice_after_success' $C`（或在观察中等待它自然发生）。4) 若窗口内自然没有发生公告编辑，且契约口径修订 A 允许 → 可按许可边界**幂等重写当前公告文本**（先从 `_notice_after_success` 行读出当前文本，写入完全相同的文本），只为触发该路径。 | 候选窗口内这两个签名的条数 = 0；同时能观察到至少一次公告写入成功（`_notice_after_success`） | 基线与候选的四个计数；公告写入成功行原文与时间；是否触发了幂等重写及其前后公告文本一致性的证据 | 若窗口内没有公告编辑且不做/不能做幂等重写 → 按契约口径修订 A 走**路径 b**：记 `skipped_force_majeure`，理由为「该路径窗口内未触发」，并在报告中引用 PR #575 内 `tests/test_room_profile_row_editor.py` 的针对性用例作为旁证 | pending |
| TEST-005 | AC-004 | 冒烟：确认基本功能未受影响，且座位扫描成本未因等待窗口变长而显著劣化 | 观察窗口即将关闭 | 1) 窗口关闭后记录进程与 Appium：`pgrep -af ushareiplay`、`curl -s -m 8 http://127.0.0.1:4723/sessions`、`date "+%F %T %z"`。2) 候选窗口内 `[E]` 签名集合：`grep -o '\[E\][A-Za-z_]*' $C | sort | uniq -c`。3) 候选窗口内 `[C]` 行：`grep '\[C\]' $C`。4) 扫描成本对比（每次座位扫描从 `Expanded seat panel` 到 `Collapsed seat panel` 的秒数，取中位数）：<br>`awk '/Expanded seat panel/{split($2,t,":");s=t[1]*3600+t[2]*60+t[3]} /Collapsed seat panel/{split($2,t,":");e=t[1]*3600+t[2]*60+t[3]; if(s>0){print e-s; s=0}}' $C \| sort -n`<br>对基线文件跑同一条命令。5) 确认服务仍在持续出日志：`tail -3 $C` | 窗口首尾 PID 一致；Appium 会话 id 不变；`[E]` 签名集合未出现新的签名族（对比基线集合）；`[C]` 只有良性运维事件（人工命令 / 暂停恢复 / 用户进出）；候选单次座位扫描耗时中位数 ≤ 基线中位数的 3 倍 | 窗口首尾的 PID、会话 id、关闭时间；候选与基线的 `[E]` 签名对照表；`[C]` 行清单；两边的扫描耗时中位数与比值；末尾日志行 | 任一条不满足 → 对应门槛记 `failed`/`reopened`；若 `[E]` 出现新签名族 → 记 `failed` 并原样贴出该签名行 | pending |
| TEST-006 | AC-001 | **闭合路径 a**：用启动期全量座位扫描**直接观测**昵称命中率，不依赖房间自然产生座位变动 | **Setup 由验收协调者执行**（见契约「口径修订 A 扩展」第 2 条）：协调者会在 `w1:pB` 面板重启一次服务；服务启动后会自动触发一次全量座位扫描。**测试 agent 只做只读观察**，不得自行重启服务 | 1) 先确认协调者已完成重启：候选日志已轮转（新的 `UShareIPlay.log` 与一个 `UShareIPlay_<时间戳>.log`），且新日志里出现 `[I]start_monitoring ... 开始主监控循环` 与 `[I]_request_full_scan ... Triggering active expansion rescan`。2) 等待该次座位扫描完成（日志出现 `Collapsed seat panel`）。3) 把**两段候选日志**（轮转前的那段与轮转后的新段，同属候选构建 `e838cd8f`）合并计数：`grep -c 'Inspecting occupant'` 与 `grep -c '\[E\]wait_for_any_element.*souler_name'`，并列出每一次 `Inspecting occupant` 及其后 10 行内是否出现昵称超时。4) 基线同口径对照：`UShareIPlay_2026-12-12_00-53-11.log`（部署前构建）。5) 记录扫描耗时（`Expanded seat panel` → `Collapsed seat panel`）与基线中位数对比。6) 确认重启后服务仍健康：`pgrep -af ushareiplay`、`tail -3` 新日志 | 候选构建（含重启前后两段日志）的昵称超时数 / `Inspecting occupant` 数 **< 10%**；基线同口径为 60%（9/15）；服务重启后持续正常出日志 | 两段候选日志的文件名与各自计数、合并后的总数与比值、每一次座位巡检的逐条证据、基线计数、扫描耗时中位数、重启后的服务存活证据 | 若候选比值 ≥ 10% → AC-001 = `failed`，本轮不予合并，须回到开发；若座位巡检次数为 0（启动未触发扫描）→ 记 `blocked` 并如实写明，不得据此宣称通过 | pending |

## Execution Constraints
- Allowed commands/interfaces:
  - 全部远端命令经 herdr 面板执行：`herdr --machine ushare-play-103 pane run <pane-id> '<cmd>'`，随后 `herdr --machine ushare-play-103 pane read <pane-id> --source recent-unwrapped --lines N` 取回输出。
  - 面板：`w1:pA` = 只读诊断 shell（仓库目录，用于一切只读命令与 spool 投递）；`w1:pB` = 服务面板（只读观察，**不得**在其中执行命令或中断服务）；`w1:p1` = Appium 面板（只读观察）。
  - `pane run` 不回显 stdout，必须随后读面板；每条命令用 `echo "=== <tag> ==="` 包裹，便于在面板输出里定位。
  - 静默命令 spool：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<唯一名>.cmd`，一行一条命令，**只允许 `/` 前缀的静默命令**。
  - 允许的只读 Appium 观测：`curl -s http://127.0.0.1:4723/sessions`。
- Disallowed observations:
  - 不得读取、grep、cat、打开或以任何方式检查：`src/`、`tests/`、任何 git diff、GitHub 上的 PR 讨论/评论、实现笔记、候选提交的 commit message（`git show` / `git log -p`）、以及 `docs/acceptance/` 下的**其它**验收目录。
  - 不得执行任何本地 git 写命令（`git commit` / `push` / `merge` / `checkout` / `reset` 等）。只读的 `git log --oneline -1`、`git status --short`、`git branch --show-current` 仅用于核对构建身份。
- External side-effect limits:
  - 不停止 Appium、不重启服务、不改远端仓库、不改房间设置、不触碰真人座位。**唯一例外**：TEST-006 的一次服务重启由**验收协调者**执行（见契约「口径修订 A 扩展」第 2 条），测试 agent 只做只读观察，不得自行重启。
  - 不投递 `:` 前缀命令（会真的发到房间骚扰真实用户）。只允许 `/` 前缀静默命令。
  - TEST-003 允许一次「暂停 → 静默探针 → 恢复」，暂停总时长控制在 5 分钟以内；必须确认服务已恢复。
  - TEST-004 若需触发公告路径，只允许写入与当前公告完全相同的文本。
- Retry/remediation limits: 每条用例最多重试一次；重试必须记录。不得为通过判据而反复调整远端状态。
- Prerequisite dependencies: RES-001…RES-007 全部 `passed`（见 precondition-report.md，探测时间 2026-12-12 00:56:18 +0800）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | pending | | |
| TEST-002 | | | pending | | |
| TEST-003 | | | pending | | |
| TEST-004 | | | pending | | |
| TEST-005 | | | pending | | |
| TEST-006 | | | pending | | |
