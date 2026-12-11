# 黑盒验收合同 —— 座位控件够不着时如实报失败

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-widget-unreachable
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-widget-unreachable/
- mode: existing implementation（候选构建 = 分支 `fix/seat-panel-scan-recovery` @ `ba001902`）
- contract_status: approved（用户例行巡检指令第 5 条预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-11
- candidate_commit: ba001902
- candidate_branch: fix/seat-panel-scan-recovery
- target_branch: main

## 背景（用户诉求）

例行巡检第 4 条查近 24h 日志，发现座位相关报错在反复出现：

```
12-11 09:04:06 [D]is_expanded:227 - 座位面板按钮不在页面上，沿用缓存状态
12-11 09:04:10 [E]expand_and_find_desks:317 - Failed to find seat desks after expanding the panel
12-11 09:04:11 [W]_toggle:246 - 未找到座位面板按钮，无法切到 '收起' 状态
12-11 09:04:11 [I]send_screen_message:60 - Failed to apply for seat, because Failed to find seat desks
```

近 24h 全量日志里 `座位面板按钮不在页面上` 68 次、`Failed to find seat desks` 8 次、`无法切到` 33 次。

根因（远端 Appium 只读无障碍树取证，20 分钟 487 次采样）：

```
handle=1 drawer=0 desks=6 names=0 -> 264   房间态：座位按钮在，六张桌位都在
handle=1 drawer=0 desks=4 names=0 -> 221   面板开着：桌位被 RecyclerView 回收成 4 张
handle=0 drawer=0 desks=0 names=0 -> 2     控件够不着：按钮与桌位都不在树上
handle=0 drawer=1 desks=0 names=6 -> 1     在线用户抽屉在场：座位控件整个不在树上
```

在线用户抽屉 / 资料卡盖住房间时，座位面板按钮（`tvHandleUserList`）与六张桌位（`userRoot`）
**整个不在无障碍树上**。驱动读不到按钮就沿用缓存的「已展开」，于是：

1. 展开环节白报成功，重扫扫满 4 轮一张桌位都没扫到；
2. 最后报的却是「Failed to find seat desks」—— 把「控件够不着」误报成「找不到桌位」，
   房间里的用户看到的是「Failed to apply for seat, because Failed to find seat desks」。

同一批日志里还有第二处：座位面板是 RecyclerView，界面一重绘桌位节点就被换掉，读几何时
抛 `StaleElementReferenceException`，整轮展开重扫因此报错中止，座位账本停在旧值
（随后出现 `verify_focus_consistency` 的「专注人数背离」警告）。

候选修复（`ba001902`）：

- 面板开合改成扫桌位前**现读**按钮。按钮读不到就是「判不了」，不再拿缓存状态当真；
  等界面自己恢复，恢复了就按真实文案决定要不要重新展开。判不了还失败时报的是
  「座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位」。
- 桌位节点读几何时被顶掉，就地重找一次再读，不让整轮重扫崩掉。

> 缺陷**是间歇性的**：它只在房间被抽屉/资料卡盖住的那几秒里发生。因此本轮验收以
> **冒烟**为主 —— 确认改过的座位扫描循环在正常路径上照常工作、房间其它功能没坏，
> 同时确认观察窗口里不再出现被误报的「找不到桌位」，也不再有
> `StaleElementReferenceException` 中断整轮重扫。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB`（`./run.sh`）运行，
  Appium 在面板 `w1:p1`（`./appium.sh`），诊断用空闲面板 `w1:p9`。
- **远端上的一切命令都经 herdr 面板投递**（`herdr --machine ushare-play-103 pane run ...`）。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（及同目录轮转文件）。
  2. **herdr 面板输出**：`herdr --machine ushare-play-103 pane read w1:pB --lines N`。
  3. **进程观测**：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
  4. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`。
  5. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/sessions`、`/source`
     （`/source` 是房间 UI 的可访问性树快照，属于公开只读面）。
  6. **远端 git HEAD**：`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记、本轮开发推理。

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | **被测构建就是候选提交** `ba001902` | TEST-001 |
| AC-002 | **座位扫描在候选构建上照常工作**：面板能展开、桌位能扫到（六张），改过的扫描循环没把正常路径弄坏 | TEST-002 |
| AC-003 | **基本功能没坏**：房间命令照常执行、服务进程稳定、观察窗口内没有新增 `[E]` | TEST-003 |
| AC-004 | **座位控件够不着时不再被误报成「找不到桌位」**；观察窗口内不再有 `StaleElementReferenceException` 中断整轮重扫 | TEST-004 |

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`。
- 座位扫描计数：`grep -cE 'Expanded seat panel|scroll_to_row' ~/github.com/forchain/logs/UShareIPlay.log`。
- 误报计数：`grep -c 'Failed to find seat desks' ~/github.com/forchain/logs/UShareIPlay.log`。
- 控件够不着计数：`grep -c '座位面板按钮不在页面上' ~/github.com/forchain/logs/UShareIPlay.log`。
- 失效异常计数：`grep -c 'StaleElementReferenceException' ~/github.com/forchain/logs/UShareIPlay.log`。
- 面板输出：`herdr --machine ushare-play-103 pane read w1:pB --lines 200`。
- 服务进程：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- 投递口：`herdr --machine ushare-play-103 pane run w1:p9 "printf '%s\\n' '/info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat.cmd"`。
- 被测构建：`herdr --machine ushare-play-103 pane run w1:p9 "git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1"`。
- 房间 UI 快照：`curl -s http://192.168.8.103:4723/session/<sid>/source`（JSON 信封，XML 在 `value` 字段里）。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部落在
`docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-widget-unreachable/`。

## 残留风险（写在合同里，验收时逐条核）

1. **缺陷是间歇性的**：座位控件够不着只在房间被抽屉/资料卡盖住的那几秒里发生。观察窗口
   内若没撞上该状态，AC-004 的「不再误报」只能由「旧误报计数为 0」支撑，属于**弱证据**；
   这一点必须在验收报告里如实写明，不得写成「已复现并修复」。
2. 本轮修复只改**座位面板驱动**的两处读取时机，不碰点击语义：面板开着时多点一次就是点进
   第一个麦位，所以展开仍然只在读到「展开」文案时才点，盲点保护不变。
3. 本轮**不修**抽屉/资料卡本身的生命周期（谁开的谁关、盖住房间时的收尾）。所以座位命令
   在抽屉盖住房间时**仍然会失败**，只是这次报的是真实原因而不是「找不到桌位」。
4. 远端仓库有一处**机器专属的未提交改动**（`appium.sh`，指向
   `goldens-galaxy-note9.tail70818.ts.net:5555`）。它不属于本轮改动，不并入共享仓库，
   验收时确认它仍在即可。
