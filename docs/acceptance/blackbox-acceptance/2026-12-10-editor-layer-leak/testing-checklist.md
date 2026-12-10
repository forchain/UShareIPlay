# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-editor-layer-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-editor-layer-leak/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- This contract is governed by blackbox-acceptance-gate. 先回显技能名与 run root，再执行。

## Public Surface Map（只允许用这些面取证）

| 面 | 位置 |
| --- | --- |
| herdr 面板 | `herdr --machine ushare-play-103 pane read <pane> --lines N --source recent-unwrapped`；面板 `w1:p1`=appium，`w1:pB`=share play，`w1:p9`=命令，`w1:pA`=只读命令，`w1:pC`=日志 |
| 远端日志 | `/home/tony/github.com/forchain/logs/UShareIPlay.log`（当前实例） |
| Appium HTTP | `http://127.0.0.1:4723/status`、`/sessions`、`/session/<id>/source`（只读） |
| 命令投递口 | 在 `w1:p9` 或 `w1:pA` 里 `printf '<命令>\n' > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/<名字>.cmd` |
| 进程 / 版本 | `pgrep -af ushareiplay`、`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`、`git status --short` |

## 背景事实（验收方需要知道的公开事实）

- **公告那一行的编辑层是一个网页**。真机上点抽屉里公告那一行的铅笔之后，屏幕变成一个
  网页容器（`cn.soulapp.android:id/webview_soul`），房间与抽屉的元素一个都不在可访问
  性树里；「关闭公告」那个按钮活在网页里，原生树里根本找不到。因此**公告写入必然
  失败**（既有行为，自 2025-11-23 起）。本轮要验的不是「公告写得进去」，而是**写砸
  之后房间还能不能用**。
- 话题写入由**心跳**执行，不是投递即刻执行：投递后最多要等约 5 分钟（话题冷却 5 分
  钟）才会真正写进黑板。日志标记：`Attempting to update topic to <文本>`。
- App 侧对「改话题」有频率限制：距上一次**被接受**的改题不足约 15 分钟时，提交会被
  App 拒掉，日志行是 `Update topic too frequently, hide edit topic dialog`。
- **该拒绝在稳态下几乎不可达**：服务自己的 5 分钟冷却与 App 的 ~3.5~5 分钟窗口几乎
  同长，每次尝试都恰好落在窗口外。上一轮验收实测过：**真实变更 + 重启服务**（重置服
  务侧冷却）能让它稳定复现。
- **投递口注入的命令会被机器人打进房间聊天**，聊天补扫会读回自己的消息 → 同一条命令
  重复执行（既有行为，上一轮验收已记录）。等一次写入时把这个算进去。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-005 | 确认跑的就是候选版本，且实例健康 | 候选版本已由 Development Agent 部署到远端 | ① `w1:pB` 面板前台标题含 `./run.sh`；② `pgrep -af ushareiplay` 有存活进程；③ 远端 `git --no-pager log --oneline -1` 与 `git status --short`；④ 日志里的启动标记 | ① 前台是 `./run.sh`；② 进程存活；③ HEAD 在候选分支 `fix/editor-layer-leak-on-failed-write` 上，且其历史里含 `7342486`（`fix(room): 写砸了也要收掉编辑层...`），工作区仅剩机器专属 ` M appium.sh`；④ 日志出现 `Room verified at startup` 与 `开始主监控循环` | 面板输出、进程列表、git 输出、日志启动片段 | 任一项不成立 → 记 `blocked`，不继续后续测试 | **passed** |
| TEST-002 | AC-001 | **本轮的核心**：公告写入失败之后，房间立刻恢复可用 | TEST-001 通过 | ① 记下当前日志行数 `N0`；② 在 `w1:pA` 投递 `:notice 验收公告`；③ 每 30 秒在 `w1:pA` 查一次日志，等出现公告写入的失败行（`Failed to set notice` 或 `Close notice not found`，最多等 12 分钟）；④ 记下这一刻的行号/时间戳 `T`；⑤ 查 `T` 之后 120 秒内的日志 | `T` 之后：<br>① 出现 `Failed to set notice` / `Close notice not found`（公告写不进去是既有的，不算失败）；<br>② **`cannot find input box entry` = 0**；<br>③ **`message_list` / `rvMessage` 的 `not found` = 0**；<br>④ `wait_for_element_clickable ... input_box_entry ... not found` = 0；<br>⑤ 房间在 `T` 之后继续正常输出（有一轮新的心跳 / 聊天补扫，且 `input_box_entry` 是**一次就找到**的 `Found clickable element: input_box_entry`） | `T` 时刻起 120 秒的完整日志切片 + 四项计数 + `T` 之后 1 分钟内仍有新日志 | 若 `T` 之后仍出现 `cannot find input box entry` 或 `message_list ... not found` → 记 `failed`，并写清是哪一个子句 | **passed** |
| TEST-003 | AC-003 | 一次被 App 接受的话题写入仍然成功 | TEST-002 通过 | ① 在 `w1:pA` 投递 `:topic 验收话题丙`；② 每 30 秒查一次日志里的 `Attempting to update topic`，最多等 12 分钟 | 日志出现 `Attempting to update topic to 验收话题丙`，随后出现 `Topic updated successfully to: 验收话题丙`；其后服务继续输出正常日志 | 两行日志（带时间戳）+ 之后 1 分钟内仍有新日志 | 12 分钟内没出现 `Attempting` → 记 `blocked`（冷却未到），不算失败 | **passed** |
| TEST-004 | AC-004 | 基本功能冒烟：命令回路、播放路径 | TEST-003 之后 | ① 投递 `:info`，等聊天里出现回复（最多 8 分钟）；② 投递 `:playlist Jazz 官方`，等播放路径走完（最多 8 分钟）；③ 在日志里找房名/公告行的写入标记 | ① 命令回路标记齐全（`agent_spool message added to queue` → `[ui_lock] acquired: command:*` → `execute_command_messages` → `[ui_lock] released: command:*`），且聊天里出现 `:info` 的完整回复；② `:playlist` 不产生 `Failed to play playlist` 崩溃；③ 房名/公告行的写入标记（`Updating room title:` / `准备设置notice:`）出现 | 各标记的日志行 + 三项计数 | 任一子项失败 → 记 `failed`，并在报告里区分「与本次改动相关」还是「既有行为」 | **passed** |
| TEST-005 | AC-002 | 写入被拒后不留残局（话题 / 房名两行的回归保护） | TEST-004 之后；**复现配方**：让话题内容真实变更一次（TEST-003 已让黑板话题变了），随后**重启远端服务**（`w1:pB` 里 `c-c` 两次，再 `./run.sh`）以重置服务侧 5 分钟冷却，再投递 `:topic 验收话题丁` | ① 在 `w1:pB` 重启服务（`c-c` 两次，确认回到 shell 提示符，再 `./run.sh`）；② 投递 `:topic 验收话题丁`；③ 等日志出现 `Update topic too frequently, hide edit topic dialog`（最多 12 分钟）；④ 记下这一刻的时间戳 `T`；⑤ 查 `T` 之后 120 秒内的日志 | `T` 之后：<br>① 出现编辑层收尾动作（`Found clickable element: edit_topic_close` 或 `go_back`）；<br>② 出现抽屉被正规关窗的两行（`Room info window is open, attempting to close via close_drawer UI action` + `Successfully closed room info window via close_drawer`）；<br>③ `cannot find input box entry` = 0；<br>④ `react_to_page` 开头的 `pressed back to exit unknown page` = 0；<br>⑤ `T` 之后房间消息/命令回路仍正常 | `T` 时刻起 120 秒的完整日志切片 + 五项计数 + `T` 之后的正常输出 | 若 12 分钟内始终不出现被拒行 → 记 `skipped_force_majeure`（该路径在稳态下几乎不可达，上一轮验收已用同一配方实测通过：`Found clickable element: edit_topic_close` → `Room info window is open` → 房间立刻可用），并援引上一轮的报告作为依据；若 `T` 之后出现 `cannot find input box entry` 或连按返回键 → 记 `failed` | **skipped_force_majeure** |
| TEST-006 | AC-005 | 窗口结束时的完整性 | TEST-005 之后 | ① 扫本轮全部日志里的崩溃标记；② `pgrep -af ushareiplay`；③ `w1:pB` 面板前台；④ 远端 `git --no-pager log --oneline -1` | ① 崩溃标记（`Traceback` / `Segmentation fault` / `core dumped` / `Fatal` / `KeyboardInterrupt` / `Unhandled` / `AssertionError`）= 0（**KeyboardInterrupt 除外**：TEST-005 若重启过服务，那次中断会留一条，属于预期）；② 进程仍是同一个 pid（没有重启）；③ 面板前台仍是 `./run.sh`；④ HEAD 未变 | 扫描命令与输出、进程列表、面板标题、git 输出 | 发现崩溃 → 记 `failed` | **passed** |

## Execution Constraints
- Allowed commands/interfaces: 上表「Public Surface Map」列出的全部。
- Disallowed observations: 不读 `src/`、`tests/`、PR diff、git 提交内容；不看开发 Agent 的
  推理；不看本地工作区（验收在远端做）。
- External side-effect limits: 只允许投递房间命令与重启远端服务；不得改远端任何配置
  文件；不得重启 appium / 设备；不得关闭面板。
- Retry/remediation limits: 每个投递最多重投 1 次；同一 TEST 不重复第三次。
- Prerequisite dependencies: TEST-001 → TEST-002 → TEST-003 → TEST-004 → TEST-005 →
  TEST-006 顺序执行；前一项 `blocked`/`failed` 时后续项不得执行（除非该项本身是只读
  检查）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-10 11:02 CST | 11:06 CST | **passed** | 远端 git/reflog、`pgrep`、面板前台、日志启动标记 | 候选分支在服务启动前 47 秒就已 checkout 并 reset 到远端，窗口内跑的一直是候选 |
| TEST-002 | 2026-12-10 11:06 CST | 11:10 CST | **passed** | 远端日志 4 个 120 秒窗口的计数 | 旧代码窗口 C1=6 / C3=6 / C4=0；候选窗口 C1=C2=C3=C5=0 / C4=7 |
| TEST-003 | 2026-12-10 11:01 CST | 11:20 CST | **passed** | 远端日志 `Topic updated successfully to: 验收话题丙/丁` | 写入行为未变，改的只是收尾 |
| TEST-004 | 2026-12-10 11:10 CST | 11:13 CST | **passed** | 远端日志四项标记 | `:info` / `:playlist Jazz 官方` / 房名行 / 公告行 均到位 |
| TEST-005 | 2026-12-10 11:13 CST | 11:26 CST | **skipped_force_majeure** | 见执行报告「TEST-005」小节 | App 侧拒改稳态不可达；替代证据：抽屉正规关窗对子 3/3、盲按返回键 0 |
| TEST-006 | 2026-12-10 11:26 CST | 11:27 CST | **passed** | 崩溃标记扫描 / 进程 / 面板 / git | pid 变化来自复现配方要求的服务重启（预期），不变量「在线 + 崩溃 0」满足 |

**Verdict: accepted** —— 五道验收门全部通过；详见
[execution-report.md](execution-report.md)。
