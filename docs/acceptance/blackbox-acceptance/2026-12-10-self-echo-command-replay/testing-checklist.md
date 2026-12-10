# 黑盒验收检查项 —— 自回声：机器人不再执行自己发出去的公屏消息

- contract: [acceptance-contract.md](acceptance-contract.md)
- workflow_id: blackbox-2026-12-10-self-echo-command-replay
- 运行根目录: `docs/acceptance/blackbox-acceptance/2026-12-10-self-echo-command-replay/`

> 本清单由 blackbox-acceptance-gate 驱动。执行方只允许使用合同里列出的公开面
> （远端服务日志、聊天日志、命令投递口、Appium 只读 HTTP、远端 git HEAD）。
> **禁止**读 diff、`src/`、`tests/`、PR 讨论与实现笔记。

## TEST-001 被测构建就是候选提交

- **目的**：AC-005 —— 验的不是旧构建。
- **前置**：无。
- **动作**：读 `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **期望**：`af5c98d`（PR #569 `fix/self-echo-command-replay`）。
- **证据**：命令与输出原文、时间戳、机器。
- **人工复核**：同上命令。

## TEST-002 机器人自己的回声被跳过，不会又被执行一遍

- **目的**：AC-001 —— 核心门槛。旧构建上，机器人发出去的公屏消息被扫回来后会
  再走一遍自然语言兜底（`Natural language resolution ... executed for <昵称>`），
  于是命令被重复执行。
- **前置**：TEST-001 passed；记录投递前的基线计数。
- **动作**：
  1. 记录基线：服务日志里 `Own message skipped, not dispatched` 的行数、
     `Natural language resolution` 的行数（各取当前值）。
  2. 投递一条**可见**命令（必须是可见前缀 `:`，静默前缀 `/` 不会发公屏消息，
     就没有回声可验）：
     `printf '%s\n' ':info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_self_echo.cmd`
  3. 等 120 秒（留出扫描与补漏的时间）。
  4. 再取同样的两个计数。
- **期望**：
  - `Own message skipped, not dispatched` **增加了 ≥1 行**，且该行正文包含
    本次回声的模板 `[HH:MM:SS] info ... @Joyer`；
  - 窗口内 `Natural language resolution` **没有新增**任何
    nickname 为 `Joyer` 且解析结果是 `:info` / `:notice` 的行。
- **失败处理**：跳过计数不增 → 守卫没有生效；解析数增加 → 循环仍在。
- **证据**：投递前后两个计数、跳过的原文行、窗口内相关日志原文、时间戳。
- **人工复核**：
  `grep -n "Own message skipped" ~/github.com/forchain/logs/UShareIPlay.log | tail`
  `grep -n "Natural language resolution" ~/github.com/forchain/logs/UShareIPlay.log | tail`

## TEST-003 投递的命令本身照常执行

- **目的**：AC-002 —— 守卫不能把用户的命令一起吞掉。
- **前置**：TEST-002 的投递已完成。
- **动作**：读服务日志里本次投递对应的命令处理痕迹。
- **期望**：日志出现 `1/1 commands processed`（或等价计数），
  且聊天日志/服务日志里能看到机器人把这条命令的**回声与回复真的发到了公屏**
  （`send_message ... Entered message` 有 `[HH:MM:SS] info ... @Joyer` 一行）。
- **证据**：命令处理与发送记录的原文行、时间戳。
- **人工复核**：
  `grep -n "commands processed" ~/github.com/forchain/logs/UShareIPlay.log | tail`
  `grep -n "Entered message" ~/github.com/forchain/logs/UShareIPlay.log | tail`

## TEST-004 守卫没有误吞真人发言

- **目的**：AC-003 —— 跳过的行必须全都是机器人自己发的。
- **前置**：TEST-002、TEST-003 的记录还在窗口内。
- **动作**：把窗口内每一条 `Own message skipped, not dispatched:` 后面的正文，
  拿去和同一窗口的 `send_message ... Entered message (attempt N): <正文>` 逐字比对。
- **期望**：**每一条**被跳过的正文都能在发送记录里找到（一条真人发言都没有被吞）。
- **失败处理**：出现找不到对应发送记录的跳过行 → 守卫误吞了别人的话。
- **证据**：跳过行清单与逐条比对结果（发送记录里的原文行）、时间戳。
- **人工复核**：
  `grep -n "Own message skipped" ~/github.com/forchain/logs/UShareIPlay.log`
  `grep -n "Entered message" ~/github.com/forchain/logs/UShareIPlay.log`

## TEST-005 候选构建下服务健康、房间可用

- **目的**：AC-004 —— 候选版本没把别的功能带坏。
- **前置**：TEST-002 ~ TEST-004 passed。
- **动作**：
  1. 统计投递后窗口内服务日志的 `[E]` 行数与**不同**的 `[E]` 消息种类。
  2. 读 Appium `/status` 与 `/sessions`，再读 `/source`，看
     `resource-id="cn.soulapp.android:id/rvMessage"`（聊天列表）是否存在。
- **期望**：
  - `[E]` 行数没有出现**同一种错误反复刷屏**的情形；
  - `/status` 的 `value.ready` 为 `true`；`/source` 里 `rvMessage` 存在。
- **失败处理**：出现刷屏式同一错误 → 不通过。
- **证据**：错误统计原文、Appium 三个接口的输出片段、时间戳。
- **人工复核**：
  `grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log`
  `curl -s http://192.168.8.103:4723/status`
  `curl -s http://192.168.8.103:4723/sessions`
  `curl -s http://192.168.8.103:4723/session/<sid>/source | grep -c rvMessage`
