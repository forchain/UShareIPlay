# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-topic-conflict-orphan-layer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-topic-conflict-orphan-layer/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- This contract is governed by blackbox-acceptance-gate. 先回显技能名与 run root，再执行。

## Public Surface Map（只允许用这些面取证）

| 面 | 位置 |
| --- | --- |
| herdr 面板 | `herdr --machine ushare-play-103 pane read <pane> --lines N --source recent-unwrapped`；面板 `w1:p1`=appium，`w1:pB`=share play，`w1:p9`=命令，`w1:pC`=日志 |
| 远端日志 | `/home/tony/github.com/forchain/logs/UShareIPlay.log`（当前实例）+ 同目录 `UShareIPlay_*.log`（历史实例） |
| Appium HTTP | `http://127.0.0.1:4723/status`、`/sessions`、`/session/<id>/source`（只读） |
| 命令投递口 | 在 `w1:p9` 里 `printf '<命令>\n' > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/<名字>.cmd` |
| 进程 / 版本 | `pgrep -af ushareiplay`、`git -C /home/tony/github.com/forchain/UShareIPlay log --oneline -1`、`git status --short` |

## 背景事实（验收方需要知道的公开事实）

- 话题写入由**心跳**执行，不是投递即刻执行：投递后最多要等约 5 分钟（话题冷却
  5 分钟）才会真正写进黑板。日志标记：`Attempting to update topic to <文本>`。
- App 侧对「改话题」有频率限制：距上一次**被接受**的改题不足约 15 分钟时，提交会被
  App 拒掉，日志行是 `Update topic too frequently, hide edit topic dialog`。
- 因此**两次投递**（间隔 ≥ 5 分钟）才能稳定制造出「被拒」：第一次被接受，第二次
  在 App 的频率窗口内被拒。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-005 | 确认跑的就是候选版本，且实例健康 | 候选版本已由 Development Agent 部署到远端 | ① `w1:pB` 面板前台标题含 `./run.sh`；② `pgrep -af ushareiplay` 有存活进程；③ 远端 `git log --oneline -1` 与 `git status --short`；④ 日志首部的启动标记 | ① 前台是 `./run.sh`；② 进程存活；③ HEAD 是候选提交（`664b08f` 开头），工作区仅剩机器专属 `M appium.sh`；④ 日志出现 `Room verified at startup` 与 `开始主监控循环` | 面板输出、进程列表、git 输出、日志启动片段 | 任一项不成立 → 记 `blocked`，不继续后续测试 | pending |
| TEST-002 | AC-003 | 一次被 App 接受的话题写入仍然成功 | TEST-001 通过 | ① 在 `w1:p9` 投递 `:topic 验收话题甲`；② 每 30 秒在 `w1:pC` 查一次日志里的 `Attempting to update topic`，最多等 8 分钟 | 日志出现 `Attempting to update topic to 验收话题甲`，随后出现 `Topic updated successfully to: 验收话题甲`；其后服务继续输出正常日志 | 两行日志（带时间戳）+ 之后 1 分钟内仍有新日志 | 8 分钟内没出现 `Attempting` → 记 `blocked`（冷却未到），不算失败 | pending |
| TEST-003 | AC-001, AC-002 | **本轮的核心**：话题被拒后不留残局 | TEST-002 通过（此刻距上一次被接受的改题 ≥ 5 分钟） | ① 在 `w1:p9` 投递 `:topic 验收话题乙`；② 等日志出现 `Update topic too frequently, hide edit topic dialog`（最多等 8 分钟）；③ 记下这一刻的时间戳 T；④ 查 T 之后 90 秒内的日志 | 拒绝行之后：<br>① 出现 `Room info window is open, attempting to close via close_drawer UI action` 与 `Successfully closed room info window via close_drawer`（抽屉被正规关窗 = 编辑层已被收掉）；<br>② `cannot find input box entry` = 0；<br>③ `react_to_page` 开头的 `pressed back to exit unknown page` = 0；<br>④ T 之后房间消息/命令回路仍正常（有一轮新的心跳输出） | T 时刻起 90 秒的完整日志切片 + 三项计数 + T 之后的正常输出 | 若 T 之后仍出现 `cannot find input box entry` 或连按返回键 → 记 `failed`，`failed` 判定要写清是哪一个子句 | pending |
| TEST-004 | AC-004 | 基本功能冒烟：命令回路、播放路径、房名/公告 | TEST-003 之后 | ① 投递 `:info`，等聊天里出现回复（最多 6 分钟）；② 投递 `:playlist Jazz 官方`，等播放路径走完（最多 6 分钟）；③ 在日志里找房名/公告行的写入标记 | ① 命令回路标记齐全（`agent_spool message added to queue` → `[ui_lock] acquired: command:*` → `execute_command_messages` → `[ui_lock] released: command:*`），且聊天里出现 `:info` 的完整回复；② `:playlist` 不产生 `Failed to play playlist` 崩溃；③ 房名/公告行的写入标记（`Updating room title:` / `准备设置notice:`）出现且不伴随新错误 | 各标记的日志行 + 三项计数 | 任一子项失败 → 记 `failed`，并在报告里区分「与本次改动相关」还是「既有行为」 | pending |
| TEST-005 | AC-005 | 窗口结束时的完整性 | TEST-004 之后 | ① 扫本轮全部日志里的崩溃标记；② `pgrep -af ushareiplay`；③ `w1:pB` 面板前台；④ 远端 `git log --oneline -1` | ① 崩溃标记（`Traceback` / `Segmentation fault` / `core dumped` / `Fatal` / `KeyboardInterrupt` / `Unhandled` / `AssertionError`）= 0；② 进程仍是同一个 pid（没有重启）；③ 面板前台仍是 `./run.sh`；④ HEAD 未变 | 扫描命令与输出、进程列表、面板标题、git 输出 | 发现崩溃 → 记 `failed` | pending |

## Execution Constraints
- Allowed commands/interfaces: 上表「Public Surface Map」列出的全部。
- Disallowed observations: 不读 `src/`、`tests/`、PR diff、git 提交内容；不看开发 Agent 的
  推理；不看本地工作区（验收在远端做）。
- External side-effect limits: 只允许投递房间命令；不得改远端任何配置文件；不得重启
  appium / 设备；不得关闭面板。
- Retry/remediation limits: 每个投递最多重投 1 次；同一 TEST 不重复第三次。
- Prerequisite dependencies: TEST-001 → TEST-002 → TEST-003 → TEST-004 → TEST-005
  顺序执行；前一项 `blocked`/`failed` 时后续项不得执行（除非该项本身是只读检查）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
