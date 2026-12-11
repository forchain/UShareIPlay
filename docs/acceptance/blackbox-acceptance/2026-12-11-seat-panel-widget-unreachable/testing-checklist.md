# 测试清单 —— 座位控件够不着时如实报失败

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-widget-unreachable
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-widget-unreachable/
- contract: `acceptance-contract.md`
- precheck_status: passed
- **This contract is governed by blackbox-acceptance-gate.**

## 隔离与角色

- **Coordinator**：本会话。写合同、部署候选构建、路由、裁决。
- **Development**：本会话（写候选构建 `ba001902`）。验收开始后不再改代码。
- **Testing**：独立子 Agent（`verifier` 角色）。只读下面三份产物
  （合同、前置报告、本清单）+ 公开面。**不读 `src/`、`tests/`、diff、PR 讨论、实现笔记。**
- 观察窗口：**≥ 30 分钟**（2026-12-11 10:50 CST 起）。

## 允许使用

- 远端服务日志：`/home/tony/github.com/forchain/logs/UShareIPlay.log`
- herdr 面板：`herdr --machine ushare-play-103 pane read w1:pB --lines N` /
  `pane process-info --pane w1:pB` / `pane run w1:p9 "..."`（远端命令一律经面板投递）
- 命令投递口：`~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`（一行一个命令）
- Appium 只读 HTTP：`http://192.168.8.103:4723/sessions`、`/session/<sid>/source`
- 远端 git：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`

## 禁止

- 读源码、diff、测试文件、PR 讨论、实现笔记。
- 改远端仓库任何文件（`git checkout` / `git pull` / 改 `appium.sh`）。
- 重启或中断服务、停 Appium。
- 用非静默前缀往房间里发消息（`/info` 这种静默前缀才允许）。

## 检查项

| ID | 门槛 | 目的 | 前置/设置 | 公开动作 | 期望可观测结果 | 证据 | 人工复核路径 | 失败处理 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| TEST-001 | AC-001 | 证明远端跑的就是候选提交 `ba001902` | 候选构建已部署 | 1) `herdr --machine ushare-play-103 pane run w1:p9 "git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1; git -C ~/github.com/forchain/UShareIPlay branch --show-current"`；2) `pane read w1:p9` | HEAD = `ba001902`，分支 = `fix/seat-panel-scan-recovery`；`git status --short` 只有 ` M appium.sh` | 面板输出原文 + 截图/转录 | `herdr --machine ushare-play-103 pane read w1:p9 --lines 20` | 不符 → failed：本轮不合并不部署 | pending |
| TEST-002 | AC-002 | 证明改过的座位扫描循环在正常路径上照常工作（面板能展开、桌位能扫到） | 观察窗口内 | 1) 取观察窗口内的服务日志；2) 数 `Expanded seat panel` 与 `scroll_to_row` 的次数；3) 数 `Failed to find seat desks` 与 `座位面板按钮不在页面上` 的次数 | 窗口内 `Expanded seat panel` ≥ 1 次且 `scroll_to_row` ≥ 1 次（`scroll_to_row` 只有扫到桌位后才会出现），并且 `Failed to find seat desks` = 0、`座位面板按钮不在页面上` = 0 | 计数命令 + 命中日志原文 + 窗口起止时刻 | `grep -cE 'Expanded seat panel\|scroll_to_row' ~/github.com/forchain/logs/UShareIPlay.log`；`grep -c 'Failed to find seat desks' ~/github.com/forchain/logs/UShareIPlay.log` | 展开/扫桌位一次都没出现 → blocked（路径没被走道，结论无效）；出现 `Failed to find seat desks` → failed | pending |
| TEST-003 | AC-003 | 证明基本功能没坏：房间命令照常执行、服务进程稳定、窗口内无新增 `[E]` | 观察窗口内 | 1) 投递一条静默房间命令：<br>`herdr --machine ushare-play-103 pane run w1:p9 "printf '%s\n' '/info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat.cmd"`<br>2) 等 30~90 秒；3) 查日志里该命令的**真实答复**（非错误、非客房提示）；4) `pane process-info --pane w1:pB` 两次（间隔 ≥ 10 分钟）；5) 数窗口内 `[E]` | 1) 日志出现 `/info` 的真实答复（例如房间号 / 在线人数等真实字段），不是错误文本；2) 两次进程观测都是 `bash ./run.sh` → `uv run ushareiplay` → `.venv/bin/ushareiplay` 在跑，pid 未换；3) 窗口内 `[E]` = 0 | 命令投递时间、命中的日志原文、两次进程表、窗口起止时刻 | `herdr --machine ushare-play-103 pane read w1:pB --lines 200`；`grep -c '\[E\]' ~/github.com/forchain/logs/UShareIPlay.log` | 答复缺失/是错误 → failed；进程重启 → failed；出现 `[E]` → 逐条写明并 failed | pending |
| TEST-004 | AC-004 | 证明「控件够不着」不再被误报成「找不到桌位」，且桌位节点失效不再中断整轮重扫 | 观察窗口内 | 1) 取观察窗口内的服务日志；2) 数 `座位面板按钮不在页面上`（新口径）与 `Failed to find seat desks`（旧误报）；3) 数 `StaleElementReferenceException` | 窗口内 `Failed to find seat desks` = 0；`StaleElementReferenceException` = 0；**若**窗口内出现「控件够不着」事件，它旁边必须是「座位面板按钮不在页面上」而**不是**「Failed to find seat desks」 | 计数命令 + 若命中则贴出两条日志的原文与相邻行 | `grep -c 'Failed to find seat desks' ~/github.com/forchain/logs/UShareIPlay.log`；`grep -c 'StaleElementReferenceException' ~/github.com/forchain/logs/UShareIPlay.log` | 旧误报 > 0 或 `StaleElementReferenceException` > 0 → failed；窗口内没撞上「控件够不着」→ 如实写明这是**弱证据**（absence-only），不得写成「已复现并修复」 | pending |

## 裁决口径

- 必需项全部 passed → 接受 → squash 合并 → 部署 main → 清理 worktree。
- 任一必需项 failed / blocked → 本轮不通过：不合并、不部署，回到开发。
- 窗口内没撞上间歇缺陷（TEST-004）**不构成**失败，但必须写成弱证据。

## 报告要求

执行结果全部写进 `execution-report.md`（同目录），逐项给出：状态、时间戳与时区、
系统/环境/账号范围、受影响资源、外部可见标识符、观测值 vs 期望值、
人工复核路径、判定、残留风险。
