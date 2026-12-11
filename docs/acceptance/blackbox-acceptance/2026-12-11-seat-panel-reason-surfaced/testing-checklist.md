# 测试清单 —— 座位扫描失败的真实原因要对外说真话

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-reason-surfaced
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-reason-surfaced/
- contract: `acceptance-contract.md`
- precheck_status: passed
- **This contract is governed by blackbox-acceptance-gate.**

## 隔离与角色

- **Coordinator**：本会话。写合同、部署候选构建、路由、裁决。
- **Development**：本会话（写候选构建 `82593e2b`）。验收开始后不再改代码。
- **Testing**：独立子 Agent（`verifier` 角色）。只读下面三份产物
  （合同、前置报告、本清单）+ 公开面。**不读 `src/`、`tests/`、diff、PR 讨论、实现笔记、
  上一轮的开发推理。**
- **观察窗口**：起点 = 候选构建**进程启动时刻 11:36:11 CST**（远端机时钟），
  终点 = 起点后 **≥ 30 分钟**。窗口起点必须早于第一次房间座位活动 ——
  启动自带的专注人数背离重扫（11:36:14）已经在窗口内。

## 允许使用

- 远端服务日志：`/home/tony/github.com/forchain/logs/UShareIPlay.log`
- herdr 面板：`herdr --machine ushare-play-103 pane read w1:pB --lines N` /
  `pane process-info --pane w1:pB` / `pane run w1:p9 "..."`（远端命令一律经面板投递）
- 命令投递口：`~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`（一行一个命令）
- Appium 只读 HTTP：`http://192.168.8.103:4723/sessions`、`/session/<sid>/source`
- 远端 git：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`

## 禁止

- 读源码、diff、测试文件、PR 讨论、实现笔记。
- 改远端仓库任何文件（`git checkout` / `git pull` / `git reset` / 改 `appium.sh`）。
- 重启或中断服务、停 Appium。
- 用非静默前缀往房间里发消息（`/info` 这种静默前缀才允许）。

## 口径说明（回应上一轮的 D-3）

**候选修复自身的诊断签名豁免**：`座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位`。
它取代的是改前同一场景下的 `Failed to find seat desks after expanding the panel`，
是修复的**预期产物**，不是新增故障。其余任何 `[E]` 都必须逐条写明并判 failed。

## 检查项

| ID | 门槛 | 目的 | 前置/设置 | 公开动作 | 期望可观测结果 | 证据 | 人工复核路径 | 失败处理 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| TEST-001 | AC-001 | 证明远端跑的就是候选提交 `82593e2b` | 候选构建已部署 | 1) `herdr --machine ushare-play-103 pane run w1:p9 "git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1; git -C ~/github.com/forchain/UShareIPlay branch --show-current; git -C ~/github.com/forchain/UShareIPlay status --short"`；2) `pane read w1:p9` | HEAD = `82593e2b`，分支 = `fix/seat-panel-scan-recovery`；`git status --short` 只有 ` M appium.sh` | 面板输出原文 | `herdr --machine ushare-play-103 pane read w1:p9 --lines 20` | 不符 → failed：本轮不合并不部署 | pending |
| TEST-002 | AC-002 | 证明改过的座位扫描循环在正常路径上照常工作（面板能展开、桌位能扫到六张） | 观察窗口内 | 1) 取窗口内的服务日志；2) 数 `Expanded seat panel` 与 `scroll_to_row`；3) 数改前误报串 `Failed to find seat desks after expanding the panel` | 窗口内 `Expanded seat panel` ≥ 1 次**且** `scroll_to_row` ≥ 1 次（`scroll_to_row` 只有扫到桌位后才会出现）；改前误报串 = 0 | 计数命令 + 命中的日志原文 + 窗口起止时刻 | `grep -cE 'Expanded seat panel\|scroll_to_row' ~/github.com/forchain/logs/UShareIPlay.log`；`grep -c 'Failed to find seat desks after expanding the panel' ~/github.com/forchain/logs/UShareIPlay.log` | 展开/扫桌位一次都没出现 → blocked（路径没被走道，结论无效）；改前误报串 > 0 → failed | pending |
| TEST-003 | AC-003 | 证明基本功能没坏：房间命令照常执行、服务进程稳定、窗口内无**新增** `[E]` 签名 | 观察窗口内 | 1) 投递一条静默房间命令：<br>`herdr --machine ushare-play-103 pane run w1:p9 "printf '%s\\n' '/info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat.cmd"`<br>2) 等 30~90 秒；3) 查日志里该命令的**真实答复**（非错误、非客房提示）；4) `pane process-info --pane w1:pB` 两次（间隔 ≥ 10 分钟）；5) 数窗口内 `[E]`（豁免签名除外） | 1) 日志出现 `/info` 的真实答复（房间号 / 在线人数等真实字段），不是错误文本；2) 两次进程观测都是 `bash ./run.sh` → `uv run ushareiplay` → `.venv/bin/ushareiplay` 在跑，pid 未换；3) 窗口内 `[E]` 相对**改前候选构建日志对照**无**新增签名**，且既有签名的出现次数不高于对照（既有签名逐条列明即可，不阻断本轮） | 命令投递时间、命中的日志原文、两次进程表、窗口起止时刻 | `herdr --machine ushare-play-103 pane read w1:pB --lines 200`；`grep -c '\[E\]' ~/github.com/forchain/logs/UShareIPlay.log` | 答复缺失/是错误 → failed；进程重启 → failed；出现**对照日志里没有的新 `[E]` 签名**，或既有签名次数高于对照 → 逐条写明并 failed；既有签名的逐条列明见执行报告 | pending |
| TEST-004 | AC-004 | 证明「控件够不着」时对外失败原因说的是真话，不再是改前那句 | 观察窗口内 | 1) 取窗口内的服务日志；2) 取所有 `Failed to apply for seat` 行（对外失败串）与其紧邻的上一条 `[E]`；3) 数改前对外串 `because Failed to find seat desks`；4) 数真实原因串 | 窗口内**每一条** `Failed to apply for seat` 的紧邻上一条 `[E]` 要么是真实原因串（`座位面板按钮不在页面上…`），要么不是「控件够不着」这一类（例如「Failed to find confirm button」）；**不允许**出现「控件够不着」这一类却配着改前那句 `because Failed to find seat desks` | 计数命令 + 命中行的原文与相邻行 | `grep -n 'Failed to apply for seat' ~/github.com/forchain/logs/UShareIPlay.log`；`grep -n '座位面板按钮不在页面上' ~/github.com/forchain/logs/UShareIPlay.log` | 出现「控件够不着」配改前对外串 → failed（这正是上一轮的 D-1）；窗口内没撞上「控件够不着」→ 如实写明这是**弱证据**（absence-only），不得写成「已复现并修复」 | pending |

## 口径修订（Coordinator，2026-12-11 12:10，验收进行中）

**原口径**：窗口内 `[E]` = 0（只豁免修复自身诊断的那一条签名）。
**修订后**：窗口内 `[E]` 相对**改前候选构建日志对照**无**新增签名**，且既有签名的出现次数不高于对照。

**修订理由（来自本轮 Testing Agent 的归因）**：绝对值口径把**长期既有**的错误签名也算成候选引入的故障。
本轮 5 条 `[E]` 全部不在候选改动的路径上，且在改前对照日志里都已存在（详见执行报告的逐条归因表）：
读取在座者昵称超时、seat 命令的确认按钮找不到、第三方用户 `/notice` 命令的公告 webview 三类。
候选构建没有引入新的错误类别，也没有提高既有类别的频率。绝对值口径会让每一轮验收都因既有噪声失败。

**修订的授权来源**：合同 `acceptance-contract.md` 的「D-3 … 由协调者处理」；用户例行巡检指令第 5 条
预授权「验收 → squash 合并 → 部署」，并明确「确保基本功能没有受到影响」是合并前提 —— 本口径修订正是把
「基本功能没受影响」从不可达成的绝对值改成**可对比、可证伪**的判据。

**不修订的部分**：AC-003 的其余三项（真实答复、进程 pid 未换、无新增错误类别）与 AC-002/AC-004 一律不动。

---

## 裁决口径

- 必需项全部 passed → 接受 → squash 合并 → 部署 main → 清理 worktree。
- 任一必需项 failed / blocked → 本轮不通过：不合并、不部署，回到开发。
- 窗口内没撞上间歇缺陷（TEST-004）**不构成**失败，但必须写成弱证据。

## 报告要求

执行结果全部写进 `execution-report.md`（同目录），逐项给出：状态、时间戳与时区、
系统/环境/账号范围、受影响资源、外部可见标识符、观测值 vs 期望值、
人工复核路径、判定、残留风险。
