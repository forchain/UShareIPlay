# Execution Report —— 全量重扫后的自洽对账不再拿过期快照当基准

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-focus-consistency-stale-target
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-focus-consistency-stale-target/
- source_contract: acceptance-contract.md
- governed_by_contract_version: approved 2026-12-11（用户例行巡检指令预授权：验收 → squash 合并 → 部署）

This report is the User-facing acceptance artifact. Before execution, it defines the evidence schema and manual verification paths. After execution, it contains the concrete evidence needed to verify each accepted or failed item.

## Run Summary

- Run status: **accepted**
- Started at: 2026-12-11 15:56:07 +08:00（TEST-001）
- Ended at: 2026-12-11 16:17:27 +08:00（观察窗口关闭）
- Timezone: CST (+0800)
- Command/interface: 远端一切命令经 herdr 面板（`w1:pB` 服务 / `w1:pA` 诊断）+ Appium 只读 HTTP + 命令投递口
- Environment/account scope: 远端机 `ushare-play-103`（192.168.8.103），房间 `FM15321640`，账号 `Joyer`（房主 / 机器人自身）
- Safety limits: 只允许静默（`/` 前缀）命令投递；座位操作只作用在机器人自己的 9 号座位（先下后上）；不改房间设置；不停 Appium；不重启服务进程；不改远端仓库内容
- Isolation mode: **strict black-box** —— Testing Agent 只读合同、清单、前置报告三份已批准产物，未读 `src/` / `tests/` / diff / PR 讨论；所有 scratch 文件只在远端 `/tmp/acceptance-focus-consistency/`，仓库与 worktree 一个文件都没动
- Agent allocation and closure: Development = 本会话（写修复 `f2b551e`）；Testing = 独立 verifier 子 Agent（清单驱动，21 分 20 秒观察窗口），验收结束后随会话关闭，无遗留 agent

## Evidence Matrix

| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-001 | TEST-001 | 被测构建 == 候选提交 `f2b551e` | **passed** | §1 |
| AC-002 | TEST-002 | 「重扫不自洽」告警不再出现 | **passed** | §2 |
| AC-003 | TEST-003 | 窗口内确实发生全量重扫（判别力） | **passed** | §3 |
| AC-004 | TEST-004 | 基本功能没坏 | **passed** | §4 |

## Evidence Sections

### AC-001 / TEST-001 —— 被测构建就是候选提交

- Purpose: 证明远端跑的就是要合并的那份代码。
- Result: **passed**
- Execution timestamp: 2026-12-11 15:56:07 CST
- External system/location: `git -C /home/tony/github.com/forchain/UShareIPlay`
- Manual verification path: `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1 && git -C ~/github.com/forchain/UShareIPlay branch --show-current && git -C ~/github.com/forchain/UShareIPlay status --short`
- Identifiers: HEAD `f2b551e3fae245d60981c94a99f115363782bf35`；分支 `fix/focus-consistency-stale-target`
- Observed fields:

  ```
  f2b551e3 fix(seat): reconcile the rescan against the focus count read after the panel collapses
  fix/focus-consistency-stale-target
   M appium.sh
  status --short 条数 = 1
  ```

- Expected fields: HEAD = `f2b551e`；分支 = `fix/focus-consistency-stale-target`；`status --short` 只有机器专属的 ` M appium.sh`（`adb connect goldens-galaxy-note9.tail70818.ts.net:5555`）
- Pass/fail basis: 三项逐字相符；工作区除机器专属改动外干净
- Residual risk: 无

### AC-002 / TEST-002 —— 「重扫不自洽」告警不再出现（核心）

- Purpose: 证明旧构建上持续误报的告警在候选构建上不再出现。
- Result: **passed**
- Execution timestamp: 2026-12-11 15:56:07（窗口起点，日志第 153 行）→ 16:17:27（窗口关闭，日志第 337 行），窗口 **21 分 20 秒**（要求 ≥20 分钟），窗口内 184 行
- External system/location: 远端服务日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log`（候选构建）
- Manual verification path:
  - `grep -c "not self-consistent" ~/github.com/forchain/logs/UShareIPlay.log` → **0**
  - `grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log` → 1（**全部在窗口外**，见 §5 E-2）
  - `tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`
- Identifiers: 告警签名 `Rescan is not self-consistent: N seats occupied but focus count is M`
- Observed fields:

  ```
  === WINDOW COUNTERS ===
  win_rescan=2
  win_not_self_consistent=0
  win_err_E=0
  win_collapse=4
  win_observation=5
  === WHOLE-FILE COUNTERS ===
  all_rescan=3 all_not_self_consistent=0 all_err_E=1
  === ALL [E] LINES (whole file) ===
  127:12-11 15:54:09 [E]confirm_seat:635 - Failed to find confirm button
  ```

- Expected fields: 窗口内 `not self-consistent` = **0**；窗口内 `[E]` = 0；旧构建同期为 8 次重扫里 **6 次**误报（75%）
- Pass/fail basis: 窗口内 0 次告警，且窗口内确实发生了 2 次由真实人数变化触发的全量重扫（见 §3）；旧构建基线 75% 误报率
- Residual risk: 样本量小（n=2 次重扫）—— 见 §6 残留风险

### AC-003 / TEST-003 —— 窗口内确实发生全量重扫（判别力）

- Purpose: 证明「0 次告警」不是因为根本没重扫，而是重扫真的发生了且触发条件与旧构建误报时完全相同。
- Result: **passed**
- Execution timestamp: 2026-12-11 15:56:07 → 16:17:27 CST
- External system/location: 远端服务日志 + 命令投递口 `/home/tony/github.com/forchain/UShareIPlay/.agent/commands/`
- Manual verification path: `grep -n "expand_rescan_and_collapse" ~/github.com/forchain/logs/UShareIPlay.log`；`grep -n "Collapsed seat panel" ~/github.com/forchain/logs/UShareIPlay.log`
- Identifiers: 重扫签名 `expand_rescan_and_collapse`；布局签名 `[FocusSeatObservation]`
- Observed fields:

  自然重扫等待了约 11.5 分钟（15:56:07 → 16:07:30）窗口内 0 次，随后用合同批准的触发器制造人数变化：

  ```
  16:07:33 [I]_route_text:422 - agent_spool message added to queue: /seat 4 9
  16:07:53 [I]seat_off_by_element:684 - Successfully removed Joyer from seat 9
  16:07:58 [I]focus_count:121 - Focus count updated: 4 -> 3
  16:07:58 [I]_request_full_scan:608 - Focus divergence detected: focus_count=3, known_seated=4. Triggering active expansion rescan.
  16:08:49 [I]expand_rescan_and_collapse:713 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 专注人数背离展开重扫, 专注人数: 3)
  16:08:50 [I]collapse:318 - Collapsed seat panel
  16:09:53 [I]focus_count:121 - Focus count updated: 3 -> 4
  16:09:53 [I]_request_full_scan:608 - Focus divergence detected: focus_count=4, known_seated=3. Triggering active expansion rescan.
  16:10:47 [I]expand_rescan_and_collapse:713 - [FocusSeatObservation] 专注麦位状态变更 (触发源: 专注人数背离展开重扫, 专注人数: 4)
  16:10:48 [I]collapse:318 - Collapsed seat panel
  ```

  窗口内全量重扫 = **2 次**，每次前面都紧跟一次真实的人数变化（4→3、3→4）—— 正是旧构建 8 次里误报 6 次的同一条件。3 排座位布局照常输出（窗口内 5 个 `[FocusSeatObservation]` 块 = 2 次重扫 + 3 次座位命令布局）。

  投递的命令共 3 条（限额 4），全部静默 `/` 前缀：

  1. `/seat 4 9`（16:07:33）→ 机器人下自己的 9 号座位 → 人数 4→3 → 触发重扫
  2. `/seat 2 9`（16:10:50）→ 回座指令；机器人当时已被自己的联动命令放回 9 号（见 §5 E-1），该指令返回 `Seat 9 is already occupied by 群主`，无副作用
  3. `/info`（16:12:21）→ 真实答复（见 §4）

  三条 `.cmd` 均被服务消费并删除（窗口结束时投递口为空）。

- Expected fields: 窗口内全量重扫 ≥ 1 次；3 排布局照常；命令用静默前缀；不邀请/不踢真人
- Pass/fail basis: 2 次重扫、每次都有真实人数变化在其前面触发；命令条数在限额内且只作用在机器人自己的 9 号座位；真人座位 10/11/12 全程未动
- Residual risk: n=2 次重扫，统计功效有限（见 §6）

### AC-004 / TEST-004 —— 基本功能没坏

- Purpose: 证明修复没有把服务、命令执行或座位观测搞坏。
- Result: **passed**
- Execution timestamp: 2026-12-11 15:56:27（起点）与 16:17:27（终点）
- External system/location: 远端 herdr 面板 `w1:pB` 进程组、命令投递口、Appium 只读 HTTP
- Manual verification path: `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；`curl -s http://192.168.8.103:4723/status`；`curl -s http://192.168.8.103:4723/sessions`；`curl -s http://192.168.8.103:4723/session/<sid>/source`
- Identifiers: 进程组 `751797`（`bash ./run.sh`）/ `751823`（`uv run ushareiplay`）/ `751826`（python）；Appium 会话 `79a44b8a-89e1-45b1-863a-a1a7d419a507`
- Observed fields:

  | 项 | 起点 15:56:27 | 终点 16:17:27 |
  |---|---|---|
  | foreground_process_group_id | 751797 | 751797 |
  | bash ./run.sh | 751797 | 751797 |
  | uv run ushareiplay | 751823 | 751823 |
  | python .../ushareiplay | 751826 | 751826 |
  | Appium `/status` | ready, 2.13.1 | ready, 2.13.1 |
  | Appium `/sessions` | 1 个会话 | 1 个会话（未新建第二个） |
  | 界面专注人数（`tvStudyRoomDesc`） | `4人专注中` | `4人专注中` |

  `/info` 静默命令的真实答复（16:12:21）：

  ```
  12-11 16:12:21 [I]send_screen_message:60 - Silent command suppressed screen message: 播放模式: 顺序播放
  [电台] 猜你喜欢-沉浸刷歌 (by Timer)
  4人: Joyer(9号), Macaron(12号), Outlier(11号), 𝐎𝐫𝐢𝐨.！🍪(10号)
  15:52, 20分钟
  派对推荐: 关闭
  定时器: 运行中，共 33 个
  another day - 林家谦 • MAJOR IN MINOR • 2022-05-22 @Joyer
  ```

  窗口末房间状态三源一致：`/info` 答复（4 人，机器人在 9 号）、日志布局（`第三排: [9号: 群主(Joyer)] [10号: 𝐎𝐫𝐢𝐨.！🍪] | [11号: Outlier] [12号: Macaron]`）、Appium `/source`（`tvStudyRoomDesc` = `4人专注中`）。

- Expected fields: 进程 PID 不变；`/info` 有真实答复；窗口内无新增 `[E]`；Appium 会话唯一且可读
- Pass/fail basis: PID 三项逐字不变；命令有真实答复；窗口内 `[E]` = 0；房间状态回到初始
- Residual risk: 无

## Exception Evidence

| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 16:09:45–16:09:52 | TEST-003 | 窗口内出现一条**不是 Testing Agent 投递**的「找搭子」上座动作（`accompany_user:1611 - Found user '𝐎𝐫𝐢𝐨.！🍪' at desk 5` → `_take_seat:1785 - Accompanying 𝐎𝐫𝐢𝐨.！🍪 at desk 5, left seat`），候选日志的 `_route_text` 只记到 3 条投递（`/info` / `/seat 4 9` / `/seat 2 9`），这条没有投递记录 | 外部并发（非本轮改动引入）：它是**机器人自己的「专注人数联动命令」** —— 人数变化时入队并执行用户级联动，与 15:53:58 启动时的那次同源 | 不追查来源、不复现；改用三源（`/info` / 日志布局 / Appium `/source`）独立确认房间终态 | 不需要重试（终态已确认复原） | resolved（无副作用） |
| 15:54:09（窗口外） | TEST-002 / TEST-004 | `[E]confirm_seat:635 - Failed to find confirm button` —— 前置报告在 15:53~15:58 之间读到 `[E]`=0，本项在 15:56:07 读窗口起点时已存在 | 快照时序差异：该 `[E]` 出现在前置探测之后（15:54:09），属**既有的 `confirm_seat` 失败**类（上一轮验收已列为既有缺陷），**不是本轮改动引入** | 不处理（本轮范围外）；记录在案 | 未复发（窗口内 0 条新增） | 记录在案，不影响判定 |
| — | TEST-001…004 | `herdr pane run` 不把 stdout 回传给调用方 | 工具用法 | 每条远端命令写成脚本 → 输出落文件 → 第二次 `pane run` 用 `cat` 取出 → `pane read` | 一次长输出被 `ls -l` 刷屏冲掉头部，重跑聚焦命令成功 | resolved |

## Chronology

| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 15:52:02 | Coordinator | 面板 `w1:pB` 启动候选构建 `./run.sh`（分支 `fix/focus-consistency-stale-target` @ `f2b551e`） | 部署 | 服务在线 | 面板 |
| 15:52:05→15:53:15 | 候选构建 | 冷启动触发一次全量重扫（人数 4 / 账面 0） | RES-009 | 布局正常、无告警 | 面板 + 日志 |
| 15:53–15:58 | Coordinator | 九项前置依赖只读探测 | 前置 | 9/9 passed | 前置报告 |
| 15:55:19 | Coordinator | 投递口机制自检（`/info` 静默） | 机制验证 | 真实答复 | 服务日志 |
| 15:56:07 | Testing Agent | TEST-001 被测构建核对 | TEST-001 | passed | 远端 git |
| 15:56:07→16:17:27 | Testing Agent | 21 分 20 秒观察窗口，8 次采样 | TEST-002/003 | 0 告警 | 日志 |
| 16:07:33 | Testing Agent | 投递 `/seat 4 9`（机器人下自己的座位） | TEST-003 触发器 | 16:07:53 成功下座 | 服务日志 |
| 16:08:49 | 候选构建 | 全量重扫 #1（人数 3） | TEST-003 | 无告警 | 服务日志 |
| 16:09:45 | 机器人自己的联动命令 | 「找搭子」上座动作（并发） | 例外 E-1 | 无副作用 | 服务日志 |
| 16:10:47 | 候选构建 | 全量重扫 #2（人数 4） | TEST-003 | 无告警 | 服务日志 |
| 16:10:50 | Testing Agent | 投递 `/seat 2 9`（回座） | TEST-003 触发器 | 已回座，指令为空操作 | 服务日志 |
| 16:12:21 | Testing Agent | `/info` 冒烟 | TEST-004 | 真实答复 | 服务日志 |
| 16:17:27 | Testing Agent | 窗口关闭：终态计数、PID、位置核对 | TEST-002/003/004 | 0 告警 / PID 未变 / 状态复原 | 日志 + 面板 |

## Final Decision

- Accepted: **TEST-001 / TEST-002 / TEST-003 / TEST-004** —— 四项必需检查全部通过，证据可由合同给出的路径人工独立复现。核心证据：窗口内 2 次由真实人数变化（4→3、3→4）触发的全量重扫，候选构建 **0 次**「重扫不自洽」告警、0 条新增 `[E]`、服务进程 PID 未变、静默命令有真实答复、房间终态三源一致地回到初始状态。
- Failed: 无
- Blocked/reopened: 无
- Skipped force majeure: 无
- Open development demands:
  1. **`confirm_seat:635` 找不到确认按钮**（15:54:09，窗口外）—— 既有缺陷类（上一轮验收已列 `confirm_seat` 失败与 `click_element_at` 失效元素点击为另案），本轮未改，建议单独开 issue。
  2. **`accompany_user` 在人数变化时自发的「找搭子」上座**（16:09:45）—— 机器人自己的联动命令，行为符合设计，但会让验收窗口出现非计划内的座位变动；本轮不影响判定，记录在案。
- Residual risk:
  1. **样本量**：窗口内只有 2 次全量重扫。旧构建在同类流量下是 8 次重扫 6 次误报（75%），候选构建 0 次 —— 行为方向明确，但 n=2 的统计功效有限。要更强的判别力需在同一构建上跑 ≥2 小时自然流量窗口。
  2. **位置核对是空真（vacuously satisfied）**：候选构建全程没有输出过该告警，所以「告警必须出现在 `Collapsed seat panel` 之后」这条规则没有实例可核对。旧构建的对照已确认：6 条告警**全部**紧挨在各自重扫的收起行之前。行为改变是通过「旧构建有告警、候选没有」间接证成的。
  3. **对账判据没有削弱，但读数仍可能滞后**：若 App 的「N人专注中」在扫描结束后仍长时间不刷新（本次日志里出现过一次持续数分钟的滞后），告警仍会如实报出「界面人数与在座数此刻确实对不上」—— 这是事实陈述，不是误报；随后的被动人数事件会自行对账。
  4. **触发器动过真实房间**：机器人离开并回到自己的 9 号座位，全程只影响机器人自己（群主 Joyer），真人座位 10/11/12 未被邀请或移除；终态已三源确认复原。
- User follow-up required: 无（用户已在例行巡检指令中预授权：验收通过即 squash 合并并部署）。
