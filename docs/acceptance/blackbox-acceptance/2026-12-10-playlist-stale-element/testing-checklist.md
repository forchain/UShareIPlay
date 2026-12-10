# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-playlist-stale-element
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-playlist-stale-element/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 证明部署后的 `:playlist` 歌单播放不再整条失败，且歌单名按卡片原文上报 | 已部署候选版本并重启完成；记下 T0（部署后实例启动时刻）；远端日志 `~/github.com/forchain/logs/UShareIPlay.log` | 1. 在 `w1:p5` 面板写入 `.agent/commands/<ts>.cmd`，内容为 `:playlist Jazz 官方`。<br>2. 等待命令被消费（spool 文件消失）。<br>3. 在 T0 之后的日志窗口内检索该命令的执行痕迹。 | 日志出现歌单播放**成功**链：`Selected playlist result` 之后**没有** `Failed to play playlist` / `Playback failed: mode=playlist` / `Command 'playlist' failed on first attempt`；出现播放已开始类标记（`Playback started` 或 `send_playing_message`）与房间标题/话题更新痕迹；`StaleObjectException` 命中数 = 0 | 注入命令原文与时间戳；spool 文件消失时间；窗口内 `Selected playlist result` / `Failed to play playlist` / `Playback failed` / `StaleObjectException` / `Playback started` / `send_playing_message` 各自的命中计数；房名与话题的实际取值 | 若命令未生效：确认 spool 目录路径与服务 cwd 一致、命令前缀是否为 `:playlist`；若仍报 stale：记为 failed，停止本项与 TEST-002，回到开发 | pending |
| TEST-002 | AC-002 | 证明部署后观察窗口内没有 stale 读引发的报错/告警风暴 | 同 TEST-001；观察窗口 = T0 起至 TEST-003 结束 | 对 T0 之后的日志做全量分级统计与归一化计数 | 窗口内 `Failed to play playlist` / `Failed to play singer` / `StaleObjectException` / `StaleElementReferenceException` 命中数均为 0；不存在同一类 warning 重复 ≥3 次（唯一例外允许为一次性可选字段查找未命中） | 窗口内 `[I]`/`[W]`/`[E]`/`[C]` 各自计数；warning 归一化后按 (级别, 归一化消息) 的分类计数与最大重复数；与事故期基线（每天 1 次定时歌单必失败、历史 12 月 134 次）对照 | 若出现同类 warning ≥3 次：记为 failed，列出该类的归一化消息与时间戳，回到开发 | pending |
| TEST-003 | AC-003 | 证明基础功能未受影响（命令回路、进房校验、播放、房名/话题、聊天） | 同 TEST-001 | 1. 注入 `:info`（或任一只读命令）到 `.agent/commands/`。<br>2. 观察命令链路四段是否齐全：`queue.drain.start` → `command.received` → `command.dispatch` → `command.result` → `queue.drain.end`。<br>3. 观察房间校验与播放中标记（`Room verified`、`send_playing_message`）。<br>4. 观察房间聊天里是否出现机器人回复（`chat.log` 或房间消息日志）。 | 命令链路四段齐全且 `command.result` 为成功；出现房间校验通过；出现播放中标记；出现一次成功的聊天消息发送 | 注入命令原文与时间戳；四段链路日志原文；`command.result` 的成功/失败字段；房间校验日志；播放中标记；聊天发送成功痕迹 | 若命令回路失败：检查服务是否仍在运行、是否被本轮重启打断；若聊天失败但命令回路成功：记为部分通过并如实标注 | pending |
| TEST-004 | AC-004 | 证明服务运行在 herdr 面板内且未崩溃 | 无 | 1. `herdr --machine ushare-play-103 pane list`，读 `w1:pB` 的 `terminal_title`。<br>2. 远端 `pgrep -af ushareiplay` 读进程与其启动时刻。<br>3. 远端 `git -C … branch --show-current` 与 `git log --oneline -1`。<br>4. 远端日志窗口内检索崩溃标记。 | `w1:pB` 前台标题为 `./run.sh`；存在存活的 `ushareiplay` 进程且启动时刻 = T0 之后；远端分支为候选分支且 HEAD 命中候选提交；窗口内 0 条崩溃标记 | pane list 中 `w1:pB` 的 pane_id 与 title；进程 pid 与启动时刻；分支名与 HEAD 短 SHA；崩溃标记命中数 | 若进程不存在或标题不是 `./run.sh`：记为 failed，回到部署 | pending |

## Execution Constraints
- Allowed commands/interfaces:
  - `herdr --machine ushare-play-103 pane list` / `pane read`（读远端面板输出）
  - `herdr --machine ushare-play-103 pane run <pane> "<cmd>"`（仅限下列白名单命令）
  - 白名单命令：写 `.agent/commands/*.cmd` 注入命令；`ls`/`cat`/`grep`/`awk`/`sed -n`/`tail` 读日志与配置；`git branch --show-current` / `git log --oneline -1` / `git status --short`；`pgrep -af ushareiplay`；`date`
  - `ssh -o BatchMode=yes tony@192.168.8.103 "<白名单只读命令>"`（等价于面板内执行，用于只读探测）
- Disallowed observations:
  - 不读取 PR diff、`src/` 源码、git 历史提交内容或任何开发推理
  - 不读取 `.agent/commands` 以外的服务内部状态文件（`status.json` / `events.jsonl` 可读，但不得作为「命令生效」的唯一证据）
  - 不查看单元测试实现
- External side-effect limits:
  - 只允许注入**只读或播歌类**命令（`:info` / `:playlist …`）；禁止 `:end` / `:room` 等会解散房间或改变房间状态的高风险命令
  - 不新建 Appium session、不直接操作设备 UI
  - 不重启、不切换远端分支、不修改远端任何文件（除注入 `.agent/commands/*.cmd`）
- Retry/remediation limits:
  - 单个测试项最多重试 1 次，且重试必须写入新时间戳的 `.cmd` 文件
  - 失败项不自行修复，直接回报
- Prerequisite dependencies: RES-001 … RES-008 全部 passed（见 precondition-report.md）

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | pending | | |
| TEST-002 | | | pending | | |
| TEST-003 | | | pending | | |
| TEST-004 | | | pending | | |
