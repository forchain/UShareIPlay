# 黑盒验收检查项 —— 重启自愈：Appium 掉线时服务不再自己退出

- contract: [acceptance-contract.md](acceptance-contract.md)
- workflow_id: blackbox-2026-12-11-restart-backoff-appium-outage
- 运行根目录: `docs/acceptance/blackbox-acceptance/2026-12-11-restart-backoff-appium-outage/`

> 本清单由 blackbox-acceptance-gate 驱动。执行方只允许使用合同里列出的公开面
> （远端服务日志、herdr 面板输出、进程观测、命令投递口、Appium 只读 HTTP、远端 git HEAD）。
> **禁止**读 diff、`src/`、`tests/`、PR 讨论与实现笔记。
>
> **铁律**：TEST-002 / TEST-003 期间**绝对不许**重启服务进程
> （不许在 `w1:pB` 执行 `./run.sh`、不许给 `w1:pB` 发 Ctrl-C、不许 kill 服务 PID）。
> 服务能不能自己回来，正是这两项要验的东西；人工拉起来就等于把证据毁掉。

## TEST-001 被测构建就是候选提交

- **目的**：AC-004 —— 验的不是旧构建。
- **前置**：无。
- **动作**：读 `git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **期望**：`f8782f8`（分支 `fix/restart-backoff-appium-outage`）。
- **证据**：命令与输出原文、时间戳、机器。
- **人工复核**：同上命令。

## TEST-002 Appium 掉线时，服务不退出

- **目的**：AC-001 —— 核心门槛。旧构建上，Appium 一掉线，服务在**同一秒内**把 10 次重试烧完，
  打印 `App error too many times, exit.` 然后进程退出（2026-12-10 23:01:43 的那一轮就是这样，
  之后停机 50 分 24 秒）。
- **前置**：TEST-001 passed。
- **动作**：
  1. 记录服务进程的 PID：
     `herdr --machine ushare-play-103 pane process-info --pane w1:pB`（记下 `ushareiplay` 那条的 pid）。
  2. 停掉 Appium（只停 Appium，别的不动）：
     `herdr --machine ushare-play-103 pane send-keys w1:p1 C-c`；
     等 10 秒后确认 Appium 真的没了：`curl -s --max-time 3 http://127.0.0.1:4723/status` 应无响应。
  3. **观察 6 分钟**（每 60 秒做一次 2、3）：
     - `herdr --machine ushare-play-103 pane read w1:pB --lines 120`（看服务面板 stdout）
     - `herdr --machine ushare-play-103 pane process-info --pane w1:pB`（看进程还在不在、PID 变没变）
- **期望**：
  - 服务面板 stdout 出现**反复的**重试行，形如
    `[main]Service unavailable (...), retry in 30s` / `... retry in 60s` / `... retry in 120s` /
    `... retry in 240s` / `... retry in 300s`（退避 30 秒起步、翻倍、300 秒封顶）；
  - **没有** `[main]App error too many times, exit.` 这一行；
  - 服务进程 **PID 全程不变**（进程从来没退出过）；
  - 远端服务日志里能看到**第一轮**尝试的 `[E]Appium 连接检测失败` 行。
    （执行后补注：只有第一轮会写进日志文件 —— 应用 logger 在 `Application stopped` 时已关闭，
    之后的重试发生在应用生命周期之外，只打到面板 stdout。这是可观测性缺口，见执行报告 D2。）
- **失败处理**：出现 `App error too many times, exit.` 或 PID 变了 → 旧行为仍在，不通过。
- **证据**：每次观察的原文片段（面板输出 + 进程信息）、时间戳、PID 对照。
- **人工复核**：
  `herdr --machine ushare-play-103 pane read w1:pB --lines 200`、
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`、
  `grep -n "Appium 连接检测失败" ~/github.com/forchain/logs/UShareIPlay.log | tail`。

## TEST-003 Appium 恢复后，服务自己回来

- **目的**：AC-002 —— 自愈本身。服务进程不能退出过；Appium 一恢复，服务要自己接上。
- **前置**：TEST-002 passed（Appium 仍处于停止状态）。
- **动作**：
  1. 在 **Appium 面板** `w1:p1` 里拉起 Appium：
     `herdr --machine ushare-play-103 pane run w1:p1 "./appium.sh"`
     （这一步只重启 Appium，**不许**碰服务面板）。
  2. 等 Appium 起来：`curl -s --max-time 5 http://127.0.0.1:4723/status` 的 `value.ready` 为 `true`。
  3. 然后**最多等 6 分钟**，每 30 秒检查一次服务日志与进程：
     `tail -n 40 /home/tony/github.com/forchain/logs/UShareIPlay.log`、
     `herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- **期望**：
  - 服务日志出现**新一轮**的正常启动，时间戳在故障注入之后，例如
    `[I]verify_current_room:1089 - Room verified at startup: FM16319751`
    与 `[I]room_id:131 - Room ID updated: None -> FM16319751`；
  - 服务进程 **PID 与 TEST-002 第 1 步记录的一致**（同一个进程自己活下来了）；
  - 期间**没有**人工重启过服务（执行记录里没有对 `w1:pB` 的 `./run.sh` / Ctrl-C / kill）。
- **失败处理**：服务没有自己回来 → 不通过；靠人工拉起才算回来 → 同样不通过。
- **证据**：Appium 拉起时间、`/status` 输出、恢复后的服务日志原文、PID 对照、时间戳。
- **人工复核**：
  `tail -n 60 ~/github.com/forchain/logs/UShareIPlay.log`、
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`。

## TEST-004 恢复后基本功能没坏（冒烟）

- **目的**：AC-003 —— 自愈之后机器人还能正常干活。
- **前置**：TEST-003 passed。
- **动作**：
  1. 投递一条可见命令（**可见前缀 `:`**，静默前缀 `/` 不会发公屏消息）：
     `printf '%s\n' ':info' > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/acceptance_restart.cmd`
  2. 等 120 秒（留出扫描与执行的时间）。
  3. 读服务日志里本轮命令处理痕迹，并统计窗口内的 `[E]` 行数与**不同**的 `[E]` 种类。
- **期望**：
  - 日志出现 `agent_spool message added to queue: :info` 与 `1/1 commands processed`；
  - 聊天/服务日志里能看到机器人把这条命令**真的发到了公屏**
    （`send_message ... Entered message (attempt N): [HH:MM:SS] info ... @Joyer`）；
  - `[E]` 行数**没有出现同一种错误反复刷屏**的情形。
- **失败处理**：命令没被执行，或出现刷屏式同一错误 → 不通过。
- **证据**：投递命令、两个计数、发送记录原文行、时间戳。
- **人工复核**：
  `grep -n "commands processed" ~/github.com/forchain/logs/UShareIPlay.log | tail`、
  `grep -n "Entered message" ~/github.com/forchain/logs/UShareIPlay.log | tail`、
  `grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log`。

## TEST-005 服务健康、房间可用

- **目的**：AC-003 —— 候选版本没把别的功能带坏。
- **前置**：TEST-004 passed。
- **动作**：
  1. 读 Appium `/status` 与 `/sessions`，再读 `/source`，看
     `resource-id="cn.soulapp.android:id/rvMessage"`（聊天列表）是否存在。
  2. 看服务日志尾部是不是还在持续写（机器人还在监控）。
- **期望**：
  - `/status` 的 `value.ready` 为 `true`；`/sessions` 里有会话；
  - `/source` 里 `rvMessage` 存在；
  - 服务日志尾部的时间戳是**最近几分钟内**的。
- **失败处理**：Appium 不 ready / 会话为空 / 房间读不到 → 不通过。
- **证据**：三个接口的输出片段、日志尾部原文、时间戳。
- **人工复核**：
  `curl -s http://192.168.8.103:4723/status`、
  `curl -s http://192.168.8.103:4723/sessions`、
  `curl -s http://192.168.8.103:4723/session/<sid>/source | grep -c rvMessage`、
  `tail -n 5 ~/github.com/forchain/logs/UShareIPlay.log`。
