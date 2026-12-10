# 黑盒验收合同 —— 自回声：机器人不再执行自己发出去的公屏消息

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-self-echo-command-replay
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-self-echo-command-replay/
- mode: existing implementation（候选构建 = PR #569 `fix/self-echo-command-replay` @ `af5c98d`）
- contract_status: approved（用户已在例行巡检指令中预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-10
- candidate_commit: af5c98d
- candidate_branch: fix/self-echo-command-replay
- target_branch: main

## 背景（用户诉求）

例行巡检发现：机器人把自己刚发出去的公屏消息又当成用户的话执行了一遍，循环自己养活自己。

远端 2026-12-10 的证据：

- 聊天日志里 **351 条**公屏行命中机器人回声模板 `souler[X]说：[HH:MM:SS] <cmd> ... @<用户>`，
  **100% 记在被 @ 的用户名下**（`souler[Joyer]说`），没有一条记在机器人自己的账号 `𝐎𝐫𝐞𝐨.！🍪` 下。
- 当前这一轮服务（19:05 起）里：回声 **42** 条、自然语言兜底 **41** 次、
  公屏开合 **111** 次、公告排队 **27** 次。
- 最要命的一次：19:51:24 与 20:03:05 的 `Natural language resolution (command) executed for 𝐎𝐫𝐞𝐨.！🍪:
  :room FM13515566` / `:room FM16319751` —— **机器人在给自己下指令换房间**，20:04 的「散场 + 重进
  FM16319751」就是它自己下的命令。

根因（开发侧结论，验收方不读实现）：App 把**机器人自己发出的气泡记在被 @ 的用户名下**，
聊天扫描器扫回来时只看见「@房主」的 mention，于是自然语言兜底把它又解析成命令。

候选修复（`af5c98d`）：发送口记住本进程发到公屏的原文，扫描回来的行正文与之逐字相同就跳过，
**在分类与派发之前**；实时扫描与回溯补漏共用这一条入口。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB` 运行。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`。
  2. **远端公开聊天日志**：`/home/tony/github.com/forchain/logs/chat_*.log`。
  3. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`
     （投递口按房主 `Joyer` 的身份注入，房间 owner 见 `config.yaml` 的 `room_owner: "Joyer"`）。
  4. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/sessions`、`/source`、
     `/screenshot`（读页面树与截图；不写 UI）。
  5. **远端 git HEAD**（`git -C <repo> --no-pager log --oneline -1`）—— 用来确认被测构建。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记。

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | 机器人发出去的公屏消息**不会又被执行一遍**：扫描器读到自己的回声时跳过它，且不产生随后的自然语言解析 | TEST-002 |
| AC-002 | 投递的命令**本身照常执行**（守卫没有把命令一起吞掉）：回声与回复都真的发到公屏 | TEST-003 |
| AC-003 | 守卫**没有误吞真人发言**：每一条被跳过的行，其正文都能在同一窗口的发送记录里逐字找到 | TEST-004 |
| AC-004 | 候选构建部署后服务健康、房间可用：观察窗口内没有新增报错风暴，房间界面可读 | TEST-005 |
| AC-005 | 被测构建就是候选提交 | TEST-001 |

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`herdr --machine ushare-play-103 pane read w1:pB --lines 120 --source recent-unwrapped`，
  或直接看 `~/github.com/forchain/logs/UShareIPlay.log`。
- 聊天日志：`~/github.com/forchain/logs/chat.log`（当前轮）与 `chat_2026-12-10_*.log`（历史轮）。
- 投递口：`printf '%s\n' ':info' > ~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`。
- 被测构建：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- 房间是否可用：`curl -s http://192.168.8.103:4723/session/<sid>/source` 里
  `resource-id="cn.soulapp.android:id/rvMessage"` 是否存在。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部落在
`docs/acceptance/blackbox-acceptance/2026-12-10-self-echo-command-replay/`。

## 残留风险（写在合同里，验收时逐条核）

1. 守卫靠**正文逐字相同**认出机器人自己的消息。若 App 侧把正文改了（截断、替换 @ 提及
   渲染），这条守卫就认不出来 —— 验收时要看跳过计数与发送记录是否逐字对得上。
2. 守卫记忆窗口是最近 50 条公屏消息。回溯补漏若滚到很早以前的消息（早于窗口），
   那些回声仍可能被重新派发一次。
3. 本轮只验「不重复执行」。机器人**仍然**会把自己的消息发到公屏（用户可见），
   这次不改这个行为。
