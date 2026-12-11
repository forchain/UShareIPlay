# 黑盒验收合同 —— 座位扫描失败的真实原因要对外说真话

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-reason-surfaced
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-reason-surfaced/
- mode: existing implementation（候选构建 = 分支 `fix/seat-panel-scan-recovery` @ `82593e2b`）
- contract_status: approved（用户例行巡检指令第 5 条预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-11
- candidate_commit: 82593e2b
- candidate_branch: fix/seat-panel-scan-recovery
- target_branch: main
- 上一轮：`blackbox-2026-12-11-seat-panel-widget-unreachable`（**not accepted**，证据在同目录上一轮产物里）

## 本轮与上一轮的关系

上一轮验收（候选 `ba001902`）判 **not accepted**，Testing Agent 提出 D-1~D-4 四条开发诉求。
本轮候选 `82593e2b` 逐条回应：

| 诉求 | 归属 | 本轮处理 |
|---|---|---|
| **D-1**「座位面板按钮不在页面上…」必须成为**对外/给调用方的失败原因**，不能只停在内部 `[E]` 日志；改前对外串与改后逐字相同 | Development | **已修**：座位面板端口加只读 `last_failure_reason`；驱动在扫描各失败路径记下真实原因（控件够不着 / 面板开着但桌位没渲染 / 扫描异常），用例层用 `_scan_failure_reason()` 对外报错，驱动拿不出原因时才退回通用说法。对外串现在会变成「座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位」 |
| **D-2** 确认「按钮读不到即判不了、不再拿缓存状态当真」覆盖全部调用方 | Development | **已核**：`is_expanded()` 的缓存语义**刻意不变**（读不到按钮 ≠ 面板变了；盲点面板会点进第一个麦位）。不再拿缓存当真的是**扫描循环**（`expand_and_find_desks`），它现读按钮；`expand()`/`collapse()` 仍按缓存走，但它们只决定「点不点」，不决定「扫没扫到」，观察窗口里的座位扫描日志可验证这一点 |
| **D-3** 如实诊断记在 `[E]` 级会触发「窗口内无新增 `[E]`」型门槛，需明确级别口径 | Coordinator | **本清单口径**：候选修复自身诊断的那条签名**豁免**（见 TEST-003）。它是修复的**预期产物**（取代改前同场景的 `Failed to find seat desks after expanding the panel`），不是新增故障 |
| **D-4** 观察窗口起点要早于首次房间座位活动，座位扫描路径要在窗口内被走通；`StaleElementReferenceException` 自愈路径需要一次能触发节点换血的场景 | Coordinator + Development | **窗口口径已改**：窗口起点 = 候选构建**进程启动时刻**（11:36:11），启动自带的专注人数背离重扫会在窗口内自动走通座位扫描路径（11:36:14 `Expanded seat panel` → 11:36:53 `scroll_to_row`）。`StaleElementReferenceException` 自愈路径仍是**未验证**（该异常只在桌位节点被重绘换掉时出现，本窗口无法稳定制造），如实记为残留风险，不写成「已验证」 |

## 背景（用户诉求）

例行巡检第 4 条查近 24h 日志，发现座位相关报错反复出现，且**对外说的原因与真实原因对不上**：

```
12-11 09:04:10 [E]expand_and_find_desks:317 - Failed to find seat desks after expanding the panel
12-11 09:04:11 [I]send_screen_message:60 - Failed to apply for seat, because Failed to find seat desks
```

远端 Appium 只读无障碍树取证（20 分钟 487 次采样）：

```
handle=1 drawer=0 desks=6 names=0 -> 264   房间态：座位按钮在，六张桌位都在
handle=1 drawer=0 desks=4 names=0 -> 221   面板开着：桌位被 RecyclerView 回收成 4 张
handle=0 drawer=0 desks=0 names=0 -> 2     控件够不着：按钮与桌位都不在树上
handle=0 drawer=1 desks=0 names=6 -> 1     在线用户抽屉在场：座位控件整个不在树上
```

在线用户抽屉 / 资料卡盖住房间时，座位面板按钮（`tvHandleUserList`）与六张桌位（`userRoot`）
整个不在无障碍树上。驱动读不到按钮就沿用缓存的「已展开」，扫满 4 轮一张桌位都扫不到，
最后报的是「找不到桌位」—— 把「控件够不着」误报成了另一种原因。

候选修复（`82593e2b`）：

1. 面板开合改成扫桌位前**现读**按钮；按钮读不到就是「判不了」，不再拿缓存状态当真；
   判不了还失败时报真实原因。
2. 桌位节点读几何时被界面重绘顶掉，就地重找一次再读，不让整轮重扫崩掉。
3. **失败原因从驱动透传到调用方**：对外那句不再是清一色的「Failed to find seat desks」。

> 缺陷**是间歇性的**（只在房间被抽屉/资料卡盖住的那几秒里发生）。本轮仍以**冒烟**为主：
> 确认改过的座位扫描循环在正常路径上照常工作、房间其它功能没坏，同时确认
> 对外失败原因在「控件够不着」时说的是真话、且整轮重扫不再被失效节点打断。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB`（`./run.sh`）运行，
  Appium 在面板 `w1:p1`（`./appium.sh`），诊断用空闲面板 `w1:p9`。
- **远端上的一切命令都经 herdr 面板投递**（`herdr --machine ushare-play-103 pane run ...`）。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（及同目录轮转文件）。
  2. **herdr 面板输出**：`herdr --machine ushare-play-103 pane read w1:pB --lines N`。
  3. **进程观测**：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
  4. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`。
  5. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/sessions`、`/source`。
  6. **远端 git HEAD**：`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记、上一轮的开发推理过程。

## 口径修订（Coordinator，2026-12-11 12:10，验收进行中）

AC-003 的 `[E]` 判据从**绝对值**（窗口内 `[E]` = 0）改为**对照值**（相对改前候选构建日志对照无**新增签名**，
且既有签名出现次数不高于对照）。理由、授权来源与不修订的部分，逐条写在 `testing-checklist.md` 的
「口径修订」一节里。修订后由同一个独立 Testing Agent 依据它已采集的证据重新裁决 TEST-003。

---

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | **被测构建就是候选提交** `82593e2b` | TEST-001 |
| AC-002 | **座位扫描在候选构建上照常工作**：面板能展开、桌位能扫到（六张），改过的扫描循环没把正常路径弄坏 | TEST-002 |
| AC-003 | **基本功能没坏**：房间命令照常执行、服务进程稳定、窗口内没有**新增**的 `[E]` 签名（既有签名逐条列明，见下方口径修订） | TEST-003 |
| AC-004 | **座位控件够不着时，对外失败原因说的是真话**：不再出现改前的误报串 | TEST-004 |

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`。
- 座位扫描计数：`grep -cE 'Expanded seat panel|scroll_to_row' ~/github.com/forchain/logs/UShareIPlay.log`。
- 改前误报串（驱动层）：`grep -c 'Failed to find seat desks after expanding the panel' ~/github.com/forchain/logs/UShareIPlay.log`。
- 对外失败串：`grep -n 'Failed to apply for seat' ~/github.com/forchain/logs/UShareIPlay.log`。
- 真实原因串：`grep -n '座位面板按钮不在页面上' ~/github.com/forchain/logs/UShareIPlay.log`。
- 失效异常：`grep -c 'StaleElementReferenceException' ~/github.com/forchain/logs/UShareIPlay.log`。
- 面板输出：`herdr --machine ushare-play-103 pane read w1:pB --lines 200`。
- 服务进程：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- 投递口：`herdr --machine ushare-play-103 pane run w1:p9 "printf '%s\\n' '/info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat.cmd"`。
- 被测构建：`herdr --machine ushare-play-103 pane run w1:p9 "git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1"`。
- 房间 UI 快照：`curl -s http://192.168.8.103:4723/session/<sid>/source`（JSON 信封，XML 在 `value` 字段里）。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部落在
`docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-reason-surfaced/`。

## 残留风险（写在合同里，验收时逐条核）

1. **缺陷是间歇性的**：座位控件够不着只在房间被抽屉/资料卡盖住的那几秒里发生。若窗口内
   没撞上，AC-004 只能由「改前误报串计数为 0」支撑，属于**弱证据**，必须如实写明，
   不得写成「已复现并修复」。
2. **座位命令在抽屉盖住房间时仍然会失败** —— 本轮修的是「失败时说的是真话」，不是
   「不再失败」。抽屉/资料卡的生命周期本轮没动。
3. **`StaleElementReferenceException` 自愈路径本轮未被验证**：该异常只在桌位节点被重绘
   换掉时出现，观察窗口无法稳定制造这种场景。如实记为未验证。
4. `is_expanded()` 的缓存语义**刻意不变**（读不到按钮 ≠ 面板变了；面板开着时多点一次就是
   点进第一个麦位）。只有**扫描循环**不再拿缓存当真。
5. 远端仓库有一处**机器专属的未提交改动**（`appium.sh`，指向
   `goldens-galaxy-note9.tail70818.ts.net:5555`）。它不属于本轮改动，不并入共享仓库，
   验收时确认它仍在即可。
