# Testing Checklist —— 补漏锚点降级（run 18）

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-backfill-anchor-log-level
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-backfill-anchor-log-level/
- source_contract: acceptance-contract.md

## Rules

- Testing Agent 只读本清单、`acceptance-contract.md`、`precondition-report.md` 三份产物，以及下列公共观察面。**不得**读 `src/`、`tests/`、git diff、PR 讨论、实现笔记、上一轮验收目录。
- 每个测试项必须有明确目的。
- 每个结论必须带证据（命令、原始输出、时间戳），不能只给通过/失败标签。
- 远端命令一律经 herdr 面板执行（`herdr --machine ushare-play-103 pane run <pane> <cmd>`），不得绕过面板直连远端。

## 测试项

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 确认被测构建就是候选提交 | 无 | 1) 在诊断面板 `w1:pA` 执行 `git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`、`branch --show-current`、`status --short`；2) 读 `w1:pB` 面板尾部的启动行 | HEAD = `eebeb526`；分支 = `fix/backfill-anchor-log-level`；`status --short` 只有 ` M appium.sh`；`w1:pB` 尾部出现「开始主监控循环」且时间在部署之后 | 远端 git 三项输出原文 + 面板启动行 + 时间戳 | 若 HEAD 不是候选提交 → failed（被测构建错位，后续项无意义） | pending |
| TEST-002 | AC-002 | CRITICAL 频道不再被补漏锚点占用 | 候选构建已在跑（20:23:5x 起） | 1) 观察窗口内每隔约 5 分钟在 `w1:pA` 统计候选日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log` 的 `[C]_scan_missed_history` 计数；2) 窗口关闭时统计改前基线 `/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-11_20-22-25.log` 的同一签名计数作对照 | 候选日志 `[C]_scan_missed_history` = **0**；基线同签名 = **20**（> 0） | 每次采样的时间戳 + 计数 + 候选日志与基线日志的 grep 原文 | 若候选出现 ≥1 条 → failed（渠道未归位） | pending |
| TEST-003 | AC-003 | 线索没有丢，只是降级 | 同上 | 窗口关闭时统计候选日志里的 `last_chat=` 行数与其级别 | 候选日志 `last_chat=` ≥ 1 且级别为 `[D]`；基线同签名级别为 `[C]` | 候选日志 `grep -n "last_chat="` 原文（≥1 行，含级别前缀）+ 基线同签名的 1 行对照 | 若候选日志里完全没有 `last_chat=` → failed（线索被删掉，不是降级）；若只有 ≥1 次扫描才出现 → 延长窗口再判 | pending |
| TEST-004 | AC-004 | 基本功能没坏 | 候选构建在跑 | 1) 窗口首尾各做一次进程观测：`pane process-info --pane w1:pB` 与 `pgrep -af ushareiplay`；2) 向投递口写入 `printf '/info\n' > /home/tony/github.com/forchain/UShareIPlay/.agent/commands/<唯一文件名>.cmd`（**静默** `/` 前缀），等待真实答复；3) `curl -s http://127.0.0.1:4723/status` 与 `/sessions`；4) 窗口内 `[E]` 签名清单，与基线对照 | ① 进程 PID 窗口首尾一致（服务没重启）；② `/info` 给出真实答复（如「播放模式: 随机播放」），不是报错也不是「他人房间」；③ `/status` ready=true、`/sessions` 有活跃会话；④ 窗口内无基线里没有的新 `[E]` 签名 | 进程观测两次（PID + 时间）、`/info` 投递时间与答复原文、`/status` 与 `/sessions` 原文、窗口内 `[E]` 签名清单 | 进程换 PID → failed（服务重启）；`/info` 无答复/报错 → failed；出现新 `[E]` 签名 → failed | pending |

## Execution Constraints

- **Allowed commands/interfaces**：
  - `herdr --machine ushare-play-103 pane run <pane> <cmd>` —— 远端唯一入口（`w1:pA` 诊断面板、`w1:pB` 服务面板）
  - `herdr --machine ushare-play-103 pane read <pane> --lines N --source recent-unwrapped`
  - `herdr --machine ushare-play-103 pane process-info --pane w1:pB`
  - Appium 只读 HTTP（`/status`、`/sessions`、`/source`）—— 一律经 `w1:pA` 面板里的 `curl` 执行
  - 命令投递口（写 `.agent/commands/*.cmd`，只允许 `/` 开头的静默命令）
- **Disallowed observations**：`src/`、`tests/`、git diff、PR 讨论、实现笔记、上一轮验收目录、本地开发 worktree 内容
- **External side-effect limits**：只允许 `/info` 这类只读静默命令；不动真人座位、不改房间设置、不停 Appium、不重启服务进程、不改远端仓库内容
- **Retry/remediation limits**：命令投递最多重投 1 次；单条命令等待答复 ≤ 120 秒；`/source` 超时即放弃该项并按 force-majeure 记录，不得反复重试
- **Prerequisite dependencies**：TEST-002/003 依赖 TEST-001 通过；TEST-004 依赖 TEST-001 通过

## Result Summary

| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | | | |
| TEST-002 | | | | | |
| TEST-003 | | | | | |
| TEST-004 | | | | | |
