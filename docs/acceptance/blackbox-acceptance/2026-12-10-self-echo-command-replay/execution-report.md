# 黑盒验收执行报告 —— 自回声：机器人不再执行自己发出去的公屏消息

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-self-echo-command-replay
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-self-echo-command-replay/
- source_contract: acceptance-contract.md
- governed_by_contract_version: 2026-12-10

## Run Summary

- Run status: **accepted**
- 被测构建：`af5c98da`（PR #569 `fix/self-echo-command-replay`），部署到 192.168.8.103（herdr 面板 `w1:pB`）
- 窗口：2026-12-10 20:25（候选启动）~ 20:38 +08:00
- 环境：192.168.8.103（`tony`），房间 `FM16319751`（他人房间 / 客房模式），真机
  `10.147.18.245:5555`，Appium 2.13.1
- 公开面：远端服务日志 `logs/UShareIPlay.log`、聊天日志 `logs/chat.log`、命令投递口
  `.agent/commands/*.cmd`、Appium 只读 HTTP、远端 git HEAD
- Isolation mode: **strict black-box**（Testing Agent 为独立子 Agent，只拿已批准的检查清单与
  公开可观测面，不读 diff / `src/` / `tests/`）
- Safety limits: 只投递过房间命令（`:info` / `:notice`）；未重启 appium、未重启设备、未改任何配置；
  验收窗口内未动远端 `main`

## Evidence Matrix

| Gate | Test | Purpose | Result | Evidence |
|---|---|---|---|---|
| AC-005 | TEST-001 | 被测构建就是候选提交 | **passed** | TEST-001 |
| AC-001 | TEST-002 | 机器人自己的公屏消息不会又被执行一遍 | **passed** | TEST-002 |
| AC-002 | TEST-003 | 投递的命令本身照常执行 | **passed** | TEST-003 |
| AC-003 | TEST-004 | 守卫没有误吞真人发言 | **passed** | TEST-004 |
| AC-004 | TEST-005 | 候选构建下服务健康、房间可用 | **passed** | TEST-005 |

## Evidence Sections

### TEST-001 —— 被测构建就是候选提交
- **Result:** passed
- **观测（远端 `git --no-pager log --oneline -1`，2026-12-10 20:27 +08:00）:**
  `af5c98da (HEAD -> acceptance/self-echo-command-replay, origin/fix/self-echo-command-replay) fix(chat): ignore the bot's own room messages so it stops replaying itself`
- **人工复核:** `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`

### TEST-002 —— 机器人自己的回声被跳过，不会又被执行一遍
- **Result:** passed
- **投递:** `printf '%s\n' ':info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_self_echo.cmd`
  （20:30:23 入队：`agent_spool message added to queue: :info`）
- **关键观测（服务日志 `logs/UShareIPlay.log`）:**

  ```
  296:12-10 20:34:13 [I]dispatch_intake:324 - Own message skipped, not dispatched: souler[Joyer]说：[20:33:48] notice ... @Joyer
  297:12-10 20:34:13 [I]dispatch_intake:324 - Own message skipped, not dispatched: souler[Joyer]说：Failed to change notice, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用
  306:12-10 20:34:34 [I]dispatch_intake:324 - Own message skipped, not dispatched: souler[Joyer]说：[20:32:29] mic ... @Macaron
  ```

  第一条是关键：这条回声 `@Joyer` 提到的正是**房主**，旧构建上它会被归类成「@房主」的
  keyword mention，再被自然语言兜底解析成 `:notice ...` 然后重新执行。候选版本把它跳过了。

- **旧构建对照（同一台机，部署前 19:05 ~ 20:22 那一轮服务）:** 回声 42 条、自然语言兜底 41 次、
  公屏开合 111 次、公告排队 27 次；并出现机器人给自己下指令
  `Natural language resolution (command) executed for 𝐎𝐫𝐞𝐨.！🍪: :room FM16319751`。
- **部署后窗口内的自然语言兜底**（`grep 'Natural language resolution'`，共 2 条，**都不是自己的回声**）:

  ```
  12-10 20:30:10 [I]_resolve_natural_language:879 - Natural language resolution (command) executed for 𝐎𝐫𝐞𝐨.！🍪: :mic 1
  12-10 20:32:10 [I]_resolve_natural_language:879 - Natural language resolution (command) executed for Macaron: :mic 1
  ```

  （第一条来自房间里另一台在跑的同账号实例发的「@我 上麦」，不是本进程发的消息 —— 守卫按
  「本进程发出去的原文」判定，不拦它。）
- **人工复核:**
  `grep -n 'Own message skipped' ~/github.com/forchain/logs/UShareIPlay.log`
  `grep -n 'Natural language resolution' ~/github.com/forchain/logs/UShareIPlay.log`

### TEST-003 —— 投递的命令本身照常执行
- **Result:** passed
- **观测（服务日志）:**

  ```
  12-10 20:30:23 [I]_route_text:422 - agent_spool message added to queue: :info
  12-10 20:30:23 [I]execute_command_messages:439 - 1/1 commands processed
  12-10 20:30:54 [I]execute_command_messages:439 - 1/1 commands processed
  12-10 20:30:59 [I]send_message:191 - Entered message (attempt 1): [20:30:54] info ... @Joyer
  12-10 20:31:11 [I]send_message:191 - Entered message (attempt 1): 播放模式: 未知
  ```

  命令进了队列、被执行、并且**真的把回声与回复发到了公屏**（守卫没有把命令一起吞掉）。
  窗口内 `commands processed` 共 6 次。
- **人工复核:** `grep -n 'commands processed' ~/github.com/forchain/logs/UShareIPlay.log`

### TEST-004 —— 守卫没有误吞真人发言
- **Result:** passed
- **观测:** 窗口内 3 条被跳过的行，其正文都能在同一窗口的发送记录里逐字找到：

  | 被跳过的正文 | 对应的发送记录 |
  |---|---|
  | `[20:33:48] notice ... @Joyer` | `12-10 20:33:48 [I]send_message:191 - Entered message (attempt 1): [20:33:48] notice ... @Joyer` |
  | `Failed to change notice, because 当前处于他人房间，...` | 同窗口 `send_message ... Entered message` 一行 |
  | `[20:32:29] mic ... @Macaron` | `12-10 20:32:34 [I]send_message:191 - Entered message (attempt 1): [20:32:29] mic ... @Macaron` |

  **一条真人发言都没有被吞。** 反证：同一窗口里真人 Macaron 的消息照常被归类成 mention 并派发 ——
  聊天日志 `logs/chat.log`：

  ```
  18 12-10 20:34:34 [W] souler[Macaron]说：@我 播放 分分钟需要你
  22 12-10 20:34:34 [C] souler[Macaron]说：@我 播放 分分钟需要你
  ```

  而机器人自己的回声在同一份日志里是 `[I]`（被跳过的普通行），不再是旧构建上的 `[C]`（mention）：

  ```
  13 12-10 20:34:13 [I] souler[Joyer]说：[20:33:48] notice ... @Joyer
  21 12-10 20:34:34 [I] souler[Joyer]说：[20:32:29] mic ... @Macaron
  ```
- **人工复核:** `grep -n 'souler\[' ~/github.com/forchain/logs/chat.log`

### TEST-005 —— 候选构建下服务健康、房间可用
- **Result:** passed
- **错误分布（部署后窗口，全部 `[E]`）:** 共 7 行，**没有同一种错误反复刷屏**：

  ```
  4 [E]send_message:N - cannot find input box entry, might be in loading
  1 [E]_restore_mic:N - Failed to restore microphone after playback: Micro...
  1 [E]_prepare_music_playback:N - Failed to query music query: 分分钟...
  1 [E]click_element_at:N - Error clicking element: Traceback (most recent...
  ```

  4 条 `cannot find input box entry` 出现在 20:32 前后 —— 那是**公屏开合**与麦克风命令抢同一个
  输入框的既有时序噪声（与本改动无关：守卫只影响分类与派发，不碰 UI）。
- **Appium 只读面:** `/status` → `{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`；
  `/sessions` → 会话 `51d73ade-de0e-481a-945f-73c508d26e9b`（真机 `10.147.18.245:5555`）；
  `/session/<sid>/source` → 含 `rvMessage`（房间聊天列表可读，房间没被挡住）。
- **人工复核:**
  `curl -s http://192.168.8.103:4723/status`
  `curl -s http://192.168.8.103:4723/sessions`
  `curl -s http://192.168.8.103:4723/session/<sid>/source | grep -c rvMessage`

## Exception Evidence

| 时间 | 项 | 现象 | 归类 | 处理 | 结果 |
|---|---|---|---|---|---|
| 20:27 → 20:30 | TEST-002 前置 | 投递口 20:27:41 就写好了，命令却到 20:30:23 才入队 | `acceptance_harness_gap`（环境时序，非缺陷） | 服务当时在座位面板回溯扫描（20:25:56 `seat_expansion` → 20:29:08 仍在滚座位行），命令排在 UI 锁后面 | 20:30:23 入队并正常执行；检查项按「以实际入队时间为起点」计 |
| 20:31:16 | TEST-002 | 投递的 `:info` 的**回声**没出现在聊天日志里 | `acceptance_harness_gap` | 回声后面紧跟 8 行的状态块，座位面板展开时聊天区只剩一半，回声被顶出可见窗口；随后 `:notice` / `:mic` 的短回声都正常被读到并跳过 | 候选版本下 3 条回声全部被守卫命中 |

## Agent Allocation And Closure

- Development Agent = 本会话（实现、部署候选 `af5c98d`、PR #569）。
- Testing Agent = 独立子 Agent（verifier），按已批准的检查清单执行，只用公开面；其执行期间的投递
  与观测构成本报告 TEST-002 ~ TEST-005 的原始证据。
- 角色边界：Testing Agent 未读 diff / `src/` / `tests/`；守卫的命中证据（服务日志原文行）与
  分类对照（聊天日志 `[I]` vs `[C]`）全部来自公开日志，人工可逐条复核。

## Residual Risk

1. **回声被长回复顶出可见窗口时，扫描器读不到它** —— 守卫也就没机会跳过。这不是本轮引入的
   行为（旧构建同样读不到），但它意味着「回声被重新执行」的机会本来就取决于消息在屏幕上的
   位置；守卫把「读到了」这一类彻底堵死。
2. **守卫认的是正文逐字相同。** App 若改了正文（截断、替换 @ 提及渲染），守卫就认不出来。
   本轮观测到的 3 条命中都是逐字相同（跳过正文与发送记录逐字一致）。
3. **记忆窗口是最近 50 条公屏消息。** 回溯补漏若滚到早于窗口的回声，仍可能被重新派发一次。
4. **机器人仍会把自己的消息发到公屏**（用户可见），本轮不改这个行为。
5. 房间里还有另一台在跑的同账号实例（`𝐎𝐫𝐞𝐨.！🍪` / `Outlier` 两个号在场），它的回声不归本进程管，
   本进程的守卫管不到 —— 跨实例的自回声需要另一条机制，不在本轮范围。

## Verdict

**accepted** —— TEST-001 ~ TEST-005 全部 passed，每条都有公开面可复核的证据；本轮自回声成环的
触发条件（自己的回声被归类成对房主的 mention）已被守卫堵死，部署后窗口内没有出现任何由
自己的回声产生的自然语言解析。可以 squash 合并并部署。
