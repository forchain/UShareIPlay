# Testing Checklist

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-focus-consistency-stale-target
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-focus-consistency-stale-target/
- source_contract: acceptance-contract.md

## Rules

- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- 本清单由 `blackbox-acceptance-gate` 管控。执行前请先回显技能名与 run root。
- 禁止读取远端仓库的 `src/`、`tests/`、任何 diff、PR 讨论或实现笔记。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 证明远端跑的就是要合并的那份候选构建 | 远端面板 `w1:pA`（只读诊断面） | 1. `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`；2. `git -C ~/github.com/forchain/UShareIPlay branch --show-current`；3. `git -C ~/github.com/forchain/UShareIPlay status --short` | HEAD = `f2b551e`；分支 = `fix/focus-consistency-stale-target`；`status --short` 只有机器专属的 ` M appium.sh` | 三条命令的逐字输出 + 采样时刻 | 任一项不符 → AC-001 failed，立即停止后续项并回报 | pending |
| TEST-002 | AC-002 | **核心**：观察窗口内不再出现「重扫不自洽」告警 | 远端服务日志 `~/github.com/forchain/logs/UShareIPlay.log` | 1. 记录窗口起点（行号 + 时间戳）；2. 跑完 TEST-003 之后记录窗口终点；3. `grep -n "not self-consistent" UShareIPlay.log`（含窗口内行号与时间戳）；4. `grep -c "\[E\]" UShareIPlay.log` | 窗口内「not self-consistent」计数 **0**；`[E]` 计数与 TEST-001 时刻相比无新增 | 窗口起止时间与行号、grep 原始输出、窗口内 `[E]` 清单 | 计数 > 0 → 逐条核对当时界面人数与在座数是否真的对不上；对不上 = 真实缺陷（本轮范围外，如实记录），对得上 = 回归（AC-002 failed） | pending |
| TEST-003 | AC-003 | **判别力**：窗口内确实发生了全量重扫，否则 TEST-002 的「0 次告警」没有意义 | 同上；必要时用静默命令制造一次座位人数变化 | 1. `grep -n "expand_rescan_and_collapse" UShareIPlay.log` 取窗口内重扫条数与时刻；2. 若窗口内 0 次，则向投递口写入静默命令 `printf '/seat 4 9\n' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat_off.cmd`，等待并确认「专注人数」变为 3，再写入 `printf '/seat 2 9\n' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat_on.cmd`，等待机器人回到 9 号座位；3. 再次 grep 重扫条数 | 窗口内全量重扫 **≥ 1 次**，且 3 排座位布局日志照常输出；命令执行后房间人数与座位分布回到初始状态（机器人仍在 9 号，总人数回到 4） | 重扫条数与时刻、命令投递与回执日志、窗口末态快照（人数 / 座位） | 窗口内始终 0 次重扫 → TEST-003 判 `inconclusive`，TEST-002 一并判 inconclusive，转冒烟测试路径并如实记录 | pending |
| TEST-004 | AC-004 | 基本功能没坏：服务稳定、命令可用、无新增错误 | 远端面板 `w1:pB` + 服务日志 | 1. `herdr --machine ushare-play-103 pane process-info --pane w1:pB`（窗口起止各一次，PID 不变）；2. 向投递口写入 `printf '/info\n' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_info.cmd`，等待真实答复；3. `grep -c "\[E\]" UShareIPlay.log`；4. `curl -s http://127.0.0.1:4723/sessions` 与 `/source` 只读快照 | 服务进程 PID 不变；`/info` 有真实答复；窗口内无新增 `[E]`；Appium 会话在线、房间 UI 快照可读 | 进程观测两处、命令回执原文、`[E]` 计数、UI 快照节选 | 任一项失败 → AC-004 failed，停止并回报 | pending |

## Execution Constraints

- Allowed commands/interfaces:
  - `herdr --machine ushare-play-103 pane run w1:pA "<只读诊断命令>"`、`herdr --machine ushare-play-103 pane read w1:pB --lines N`、`herdr --machine ushare-play-103 pane process-info --pane w1:pB`；
  - 远端只读：`grep` / `tail` / `wc` / `git log` / `git branch` / `git status` / `curl http://127.0.0.1:4723/{status,sessions,source}`；
  - 命令投递口写入 `.agent/commands/*.cmd`（**静默 `/` 前缀**，写完即被主程序消费并删除）。
- Disallowed observations:
  - 读远端仓库 `src/`、`tests/`、任何 diff、`git show`、PR 讨论或实现笔记；
  - 新建/连接第二个 Appium session；
  - 外部工具发起的任何 UI 变更（点击、滚动、输入）—— UI 只读证据一律走主程序现有 session 的 `/source`；
  - `git reset --hard`、`git checkout`、`git pull`、任何写远端仓库的操作。
- External side-effect limits:
  - 座位操作**只允许作用在机器人自己的 9 号座位**（先下后上），不得邀请或踢出任何真人用户；
  - 命令投递一律静默（`/` 前缀），不得在房间里刷屏；
  - 不改房间设置，不停/重启 Appium，不重启服务进程；
  - 单次观察窗口内投递的命令 ≤ 4 条。
- Retry/remediation limits:
  - TEST-002/003 最多重跑 1 轮（仅限因房间安静而无重扫的情况），并如实记录两轮数据；
  - 任何项失败最多重试 1 次，重试仍失败即判 failed。
- Prerequisite dependencies: TEST-001 必须先 passed（否则后续项无意义）；TEST-003 的判别力结论是 TEST-002 的前置。

## Result Summary

| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | pending | | |
| TEST-002 | | | pending | | |
| TEST-003 | | | pending | | |
| TEST-004 | | | pending | | |
