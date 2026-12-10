# 黑盒验收合同 —— 别人房间里的心跳不再刷屏

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-guest-room-heartbeat-log-flood
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-guest-room-heartbeat-log-flood/
- mode: existing implementation（候选构建 = 分支 `fix/guest-room-topic-log-flood` @ `c041dfa`）
- contract_status: approved（用户已在例行巡检指令中预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-11
- candidate_commit: c041dfa
- candidate_branch: fix/guest-room-topic-log-flood
- target_branch: main

## 背景（用户诉求）

例行巡检第 4 条查近 24h 日志，发现服务面板每 2 秒刷一屏：

```
12-11 05:28:33 [I]guard:325 - In guest room, skip topic UI update
12-11 05:28:35 [I]_flush_row:863 - Attempting to update topic to 舒缓治愈心灵的音乐
12-11 05:28:35 [I]guard:325 - In guest room, skip topic UI update
```

当日服务日志 9042 行里有 **8690 行（96%）** 是这两条；单独统计各 4492 条，且仍在增长。

触发场景（真实存在，不是注入的）：机器人在**别人的房间（客房模式）**里，Timer 歌单流程
在 03:01:30 排了一条话题（`set_title` 被客房守卫拦下、`set_topic` 没有守卫），心跳随后
每 2 秒去写一次，每次都写不成，日志每 2 秒刷两条。

候选修复（`c041dfa`）：把三个心跳共用的记账路径 `_flush_row` 里的客房守卫**提到预算之前**
并且**不打日志** —— 别人房间里一个点击都不发生，草稿与冷却预算原地留着，等回到自家房间再写。

> 缺陷**不难复现**：它此刻正在生产环境持续发生。因此本轮验收不需要故障注入，只需要
> 「部署候选 → 观察刷屏是否停止 → 确认基本功能没坏」。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB`（`./run.sh`）运行，
  Appium 在面板 `w1:p1`（`./appium.sh`）。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（及同目录轮转文件）。
  2. **herdr 面板输出**：`herdr --machine ushare-play-103 pane read w1:pB --lines N`。
  3. **进程观测**：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
  4. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`。
  5. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/status`、`/sessions`、`/source`
     （`/source` 是房间 UI 的可访问性树快照，属于公开只读面）。
  6. **远端 git HEAD**：`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记。

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | **别人房间里的心跳不再刷屏**：观察窗口内服务日志里 `_flush_row:863` 与 `guard:325` 计数为 0 | TEST-002 |
| AC-002 | **机器人在观察窗口内确实处于别人房间**（否则 AC-001 的结论无效） | TEST-003 |
| AC-003 | **基本功能没坏**：命令照常执行、房间 UI 仍在、服务进程稳定、窗口内没有新增 `[E]` | TEST-004 |
| AC-004 | **被测构建就是候选提交** | TEST-001 |

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`。
- 刷屏计数：`grep -cE '_flush_row:863|guard:325' ~/github.com/forchain/logs/UShareIPlay.log`。
- 面板输出：`herdr --machine ushare-play-103 pane read w1:pB --lines 200`。
- 服务进程：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- 投递口：`printf '%s\n' ':info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_flood.cmd`。
- 被测构建：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- 房间 UI 快照（`tvRoomId` / `tvFollowOwner` / `tvOnlineCount`）：
  `curl -s http://192.168.8.103:4723/session/<sid>/source`（返回值是 JSON 信封，XML 在 `value` 字段里）。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部落在
`docs/acceptance/blackbox-acceptance/2026-12-11-guest-room-heartbeat-log-flood/`。

## 残留风险（写在合同里，验收时逐条核）

1. **机器人可能自己离开别人的房间**（比如被召回主房间）。那样刷屏会自然停止，AC-001 的
   结论就不再成立 —— 所以 AC-002 是硬前置：必须先证明窗口内仍在别人房间。
2. 本轮修复只动**别人房间里的心跳**这一条分支。自家房间的话题 / 公告 / 房名写入路径一行
   没改；那部分由既有离线测试覆盖（本轮全量 3182 passed）。
3. 修复让**别人房间里的心跳彻底安静** —— 原来每 2 秒两条日志的信息量本来也没有价值
   （每条都是「要写但写不成」的重复）。
4. 远端仓库有一处**机器专属的未提交改动**（`appium.sh`，指向 `goldens-galaxy-note9.tail70818.ts.net:5555`）。
   它不属于本轮改动，不并入共享仓库，验收时确认它仍在即可。
