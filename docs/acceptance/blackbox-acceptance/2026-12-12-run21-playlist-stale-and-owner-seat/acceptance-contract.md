# Acceptance Contract — run 21 黑盒验收（N2 整点歌单 WARNING / N1 confirm_seat）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-11-19（本地 skill 副本）
- workflow_id: blackbox-2026-12-12-run21-playlist-stale-and-owner-seat
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run21-playlist-stale-and-owner-seat/
- source_contract: run 21 编排任务 D1「验收 D1：对 run 21 的修复 PR 做黑盒验收（独立测试 agent）」+ PR #576 正文 + `docs/patrol/run21-patrol-report.md` §7 + `docs/patrol/run21-fix-report.md`
- precondition_report: [precondition-report.md](precondition-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 整点/手动 `:playlist` 歌单刷新不再在 WARNING 频道重复打印 `Error getting song/singer text`；陪座时不再点击群主自己的座位、不再出现 `confirm_seat` 10 秒超时与「页面被切走」尾巴。
- Why this matters: run 21 巡检在当前构建 `ff85aeb9` 观察到 `_read_playlist_items:87` 每小时 3~4 条 WARNING（24h 10 次），且 `confirm_seat:653` 在 24h 内 8 次 ERROR，属「同一条 warning 不停出现」与连续三轮推迟的累积欠账。
- Required completion date/context: 2026-12-12 run 21 收尾；候选构建 `90e241b1` 已由本任务部署到 192.168.8.103，等待 D1 验收结论后再由 D2 推进 main。

## Scope
- In scope: PR #576（`fix/run21-playlist-stale-and-confirm-seat`，头提交 `90e241b1`）在候选构建上带来的两处行为变化——N2 歌单行 stale 重找、N1 陪座跳过群主自己的座位。
- Out of scope: 其它既有失败面（`get_playlist_info` 的一过性 stale、`wait_for_any_element`、`_do_refresh_online_users` 等 run19 契约已归类项）；`appium.sh`；任何与本 PR 无关的行为。
- Non-goals: 不追求歌单读取 0 stale 概率；不改变按钮选择器/超时/命令语义；不在本任务合并 PR 或部署 main。

## Roles
- User: run 21 编排指令发出者；明确要求「先部署候选构建，再对 PR #576 做黑盒验收，N1 无法稳定复现可记 `skipped_force_majeure` 但必须给替代证据」。
- Acceptance Coordinator: run 21 编排协调者（D1 任务的派发方）。
- Development Agent: 修复 B（独立 worktree `run21-fix`，分支 `fix/run21-playlist-stale-and-confirm-seat`，head `90e241b1`）。
- Testing Agent: 本验收 worker（独立 worktree `run21-accept`，分支 `docs/acceptance-run21`），只以真机行为、服务日志、聊天日志、Appium 只读 HTTP、远端 git 身份作为判定依据；未修改产品代码。

## Resources And Preconditions
- Environment: 远端 `tony@192.168.8.103`（herdr machine `ushare-play-103`），仓库 `/home/tony/github.com/forchain/UShareIPlay`，日志 `/home/tony/github.com/forchain/logs`；全部远端操作经 herdr 面板注入，未 SSH 直连、未 attach TUI、未 `pane focus`。
  - `w1:pB` = SharePlay 服务面板（`bash ./run.sh`）；`w1:p1` = Appium；`w1:pA` = 通用 shell；`w1:pC` = 日志目录 shell。
- Accounts / permissions: 本地 `gh` 账号 `forchain`（与 `remote.origin.url` 一致）；远端工作树长期本地改动 ` M appium.sh` 原样保留。
- Credentials / config: 远端 `config.local.yaml` 已就位；Appium 2.13.1；adb 物理机 `goldens-galaxy-note9.tail70818.ts.net:5555`。
- External systems: Soul App（Android 客户端）、Appium 2.13.1、远端 git（`origin/candidate/run21`）。
- Data access: 远端服务日志 `UShareIPlay.log`（候选，11:09:08 起）与 `UShareIPlay_2026-12-12_11-07-43.log`（基线，02:11:03 → 11:07:43，1604 行）；聊天日志 `chat.log`；静默命令 spool `.agent/commands/*.cmd`。
- Safety limits: 不合并 PR、不部署 main；不删除/提交远端 ` M appium.sh`；不反复重启服务（本次仅停旧服务一次、拉起候选一次）；不改房间设置；不操作其它面板。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Deployment Precedent（run 19 / run 20 先例）
黑盒验收验的是真机正在跑的代码。修复尚未合入 main，因此本任务先把 PR 头提交推成临时远端分支 `candidate/run21`，停旧服务后 checkout 并拉起候选构建。基线日志 = 部署前 `UShareIPlay.log` 轮转出的 `UShareIPlay_2026-12-12_11-07-43.log`；候选日志 = 部署后的新 `UShareIPlay.log`（11:09:08 起）。候选构建留在远端，等 D2 推进 main。

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | N2：候选构建上歌单刷新不再产生 `_read_playlist_items` 重复 WARNING，且歌单正常读出并播放 | 候选窗口内 `[W]` 中 `_read_playlist_item*` 计数 = 0（基线同构建为 9 条 / 3 个整点刷新）；`Found N songs in playlist` 且 N 合理（基线 08:00 为 7 首只读到 2 首）；`Playback started: mode=playlist`；无 `Failed to play playlist` | 机器人点歌单后正常读列并开始播放，日志不再每小时刷 4 条 ERROR/WARNING 级「Error getting song/singer text」 | **passed** |
| AC-002 | N1（错误面）：候选构建上不再出现 `confirm_seat` 找不到确认按钮的 ERROR 及其「页面被切走」尾巴 | 候选窗口 `Failed to find confirm button` / `[E]confirm_seat` 计数 = 0（基线 24h 8 次、当前构建 1 次）；不出现 `[W]_toggle:278` 与 `[W]react_to_page:548` | 陪座/上座流程不再 10 秒超时后退回未知页面 | **passed** |
| AC-003 | N1（语义面）：相邻位是群主自己的座位时，命令返回 `Already sitting next to ...` 且不点击自己的座位 | 构造 target 的相邻位 = 群主座位并投递 `:seat 3 <昵称>`，观察返回消息与是否发生 click/confirm_seat | 用户看到「已陪在旁边」而不是报错，且机器人位置不变 | **skipped_force_majeure**（原始 DOM 盲区未复现；已点击/ERROR 均无；偏差见 execution-report OBS-1） |
| AC-004 | 基本功能冒烟：命令回路、播放路径、座位/房间信息可读 | `:info` 完整回复（`agent_spool` → `[ui_lock] acquired: command:info` → `commands processed` → 聊天出现完整卡）；`:playlist` 走完不崩；座位布局与房间信息可读；Appium `/status` 与 `/sessions` 可用 | 房间内命令有回复、音乐继续播放、座位/在线用户信息正确 | **passed** |
| AC-005 | 被测构建就是候选提交 | 远端 `git log --oneline -1` = `90e241b1`、`git branch --show-current` = `candidate/run21`、` M appium.sh` 保留；候选日志首行时间晚于部署时刻 | 证据可复核：远端 HEAD 与 PR 头提交一致 | **passed** |

### 循环验收条款（force majeure）

D1 任务明确允许：**若真机房间状态无法稳定复现 N1 的原始失败场景（DOM 把群主自己的座位读成空座），AC-003 可记 `skipped_force_majeure`**，但必须给出替代证据——

1. 候选构建上 `:seat` 链路能正常走通（扫描 → 陪坐 → 取座 → 确认）；
2. 候选日志窗口内 `confirm_seat` ERROR 计数为 0；
3. 写明为什么无法在真机上稳定复现原失败场景。

当 **AC-001 / AC-002 / AC-004 / AC-005 全部 `passed`**，且 AC-003 为 `skipped_force_majeure` 并附上述替代证据时，本契约允许总体判 `accepted`，并在执行报告中显式标注跳过原因与观察到的偏差。

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md).

## Review
- Reviewed by User: run 21 编排任务 D1 指令（2026-12-12）：「验收 D1：对 run 21 的修复 PR 做黑盒验收（独立测试 agent）……无法稳定复现的用例记 `skipped_force_majeure` 并写明原因与替代证据——不要假装它通过了」。本契约按该指令制定，无需再次回问；本任务不合并、不部署 main。
- Approved version/date: v1 / 2026-12-12
- Change history:
  - v1（2026-12-12 11:0x）：初版，基于 PR #576 正文、run21 巡检报告 §7 与修复报告，写入候选部署先例、五条门槛与 N1 force majeure 条款。
