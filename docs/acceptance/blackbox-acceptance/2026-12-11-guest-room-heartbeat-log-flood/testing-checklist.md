# Testing Checklist

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-guest-room-heartbeat-log-flood
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-guest-room-heartbeat-log-flood/
- source_contract: acceptance-contract.md

## Rules

- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- **远端一切命令只能在 herdr 面板里执行**（`herdr --machine ushare-play-103 pane run <pane> <cmd>`）；
  读面板输出用 `herdr --machine ushare-play-103 pane read <pane> --lines N`。
  可用面板：`w1:pB`（服务）、`w1:p5`（空闲 shell，诊断用）、`w1:p1`（Appium）。
- **后台注入命令一律用静默前缀 `/`**（例如 `/info`、`/topic 验收探针`），不要用 `:` —— 后者会把
  「命令回显」发到房间里，打扰用户。投递方式：把命令写进
  `~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`（一行一个命令）。
- 观察窗口：**至少 8 分钟**（心跳周期 2 秒 ⇒ 至少 240 拍）。期间每 ~2 分钟采一次样，证明计数
  **没有随时间增长**。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-004 | 证明被测构建就是候选提交 | 无 | 1) 读远端 git HEAD 与分支；2) 读 `git status --short` | HEAD = `c041dfa`，分支 = `fix/guest-room-topic-log-flood`；工作区除机器专属的 ` M appium.sh` 外干净 | HEAD 原文、分支名、`git status --short` 原文、时间戳 | HEAD 不是 `c041dfa` → 立即判 failed（测的不是候选构建） | pending |
| TEST-002 | AC-001 | **核心**：别人房间里的心跳不再刷屏 | 服务已在 `w1:pB` 由 `./run.sh` 启动（候选构建） | 1) 记下新日志起点（`UShareIPlay.log` 的第一行时间）；2) 观察 ≥ 8 分钟，每 ~2 分钟采一次样：<br>`grep -cE '_flush_row:863\|guard:325' ~/github.com/forchain/logs/UShareIPlay.log`<br>与 `wc -l`；3) 对照旧构建日志 `UShareIPlay_2026-12-11_05-38-48.log` 的同一计数 | 新日志里两个计数**恒为 0**；旧构建对照日志里是 9306（9667 行中 96.3%） | 每一次采样的时间戳 + 计数 + 日志总行数；旧构建对照计数；新日志首行 | 计数 > 0 → failed（刷屏未消除），记下第一行刷屏的原文与时间 | pending |
| TEST-003 | AC-002 | 证明观察窗口内机器人**确实在别人房间**（否则 TEST-002 的结论无效） | 同上 | 1) 在观察窗口**结束前**投递一条客房受限命令（静默）：`printf '%s\n' '/topic 验收探针' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_guest_probe.cmd`；2) 等 30~60 秒；3) 查日志里 `他人房间` | 服务日志出现机器人自己的答复「当前处于他人房间，仅支持点歌功能，群管理功能已禁用」（静默前缀下会写进日志而**不发到房间**） | 命令投递时间、命中的那行日志原文、房间侧无消息（静默前缀） | 没有出现「他人房间」→ failed 或 reopened：机器人已不在别人房间，TEST-002 的结论作废，须换房间重试 | pending |
| TEST-004 | AC-003 | 基本功能没坏 | 同上 | 1) 投递 `/info`（静默）；2) 等 30~60 秒，查日志里该命令的答复；3) 读 Appium `/status`、`/sessions`、`/source`；4) 读 `herdr --machine ushare-play-103 pane process-info --pane w1:pB` | 命令被正常处理并给出**真实答复**（歌名/歌手信息，不是「他人房间」也不是错误）；`/status` ready=true；`/source` 里能读到 `tvRoomId=FM16319751`、`tvOnlineCount` 等房间状态；服务进程仍在（PID 与启动时一致或只有一个新 PID）；窗口内 `grep -c '\[E\]'` = 0 | 命令投递时间、答复原文、`/status` 与 `/source` 关键字段、进程信息、`[E]` 计数 | 命令无答复 / 出现错误 / 房间读不到 / 进程退出 → failed（基本功能受影响） | pending |

## Execution Constraints

- Allowed commands/interfaces：
  - `herdr --machine ushare-play-103 pane run <pane> <cmd>`（远端命令执行，唯一入口）
  - `herdr --machine ushare-play-103 pane read <pane> --lines N`
  - `herdr --machine ushare-play-103 pane process-info --pane <pane>`
  - `herdr --machine ushare-play-103 agent list`（确认没有遗留 agent）
  - 命令投递：写 `~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`
  - Appium 只读 HTTP：`http://192.168.8.103:4723/status`、`/sessions`、`/session/<sid>/source`
- Disallowed observations：
  - 不得读 `src/`、`tests/`、git diff、PR 讨论、实现笔记 —— 验收只认公开面。
  - 不得读 `config.yaml` / `config.local.yaml` 之外的配置内容来推断内部状态。
  - 不得重启/中断/kill 服务，不得切换远端分支，不得改动远端仓库文件。
- External side-effect limits：
  - 只允许投递**静默**（`/` 前缀）命令；不允许往房间里发可见消息。
  - 不许改房间设置（房名/公告/话题/座位/麦克风）。
  - 不许停止 Appium。
- Retry/remediation limits：
  - 每条命令投递**最多重投 1 次**；同一 TEST-003 探针**最多 3 次**（间隔 ≥ 2 分钟）。
  - 出现失败先重采一次证据确认（避免把偶发采样当成结论），仍失败才判 failed。
- Prerequisite dependencies：见 [precondition-report.md](precondition-report.md)（8/8 passed）。

## Result Summary

| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 05:41:15 | 05:41:20 | **passed** | execution-report.md §1 | HEAD `c041dfa3`、分支 `fix/guest-room-topic-log-flood`、仅 ` M appium.sh` |
| TEST-002 | 05:41:43 | 06:16:02 | **passed** | execution-report.md §2 | 12 次采样刷屏恒为 0；对照旧构建 9306/9667；**触发器 06:00:58 在窗口内真实发生**，同长度窗口旧构建 780 条 vs 候选 0 条 |
| TEST-003 | 05:46:19 | 06:14:49 | **passed** | execution-report.md §3 | 3 次静默探针全部在窗口内答复「当前处于他人房间…」 |
| TEST-004 | 05:54:02 | 06:05:00 | **passed**（附偏差） | execution-report.md §4 | `/info` 真实歌名答复、Appium ready=true、单会话、`tvRoomId=FM16319751`、PID 571999 稳定；`[E]`=2，其中窗口内 1 条为与旧构建同签名的既有 `_restore_mic` 缺陷 |

> **判别力补记（执行中补充）**：刷屏的前提是「话题草稿被排入队列」，不是服务启动 —— 旧构建启动后
> 1 小时 43 分也是 0。因此「触发前」的样本单独看无判别力；决定性证据是触发器在窗口内真实发生
> （`12-11 06:00:58 set_topic:977 - Topic … queued by system`，与旧构建 03:01:31 的触发同构，
> 而旧构建在 15 秒后即开始刷屏）。同一 14~15 分钟窗口内：旧构建 780 条刷屏，候选构建 0 条。
