# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run82-acceptance-2027-01-01
- skill_run_root: docs/acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/
- source_contract: docs/acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 核对远端部署构建与 `95249d4` 一致 | 安全面板 `w1:p9` | 读取 `git rev-parse HEAD`、`origin/main`、`git log -1`、`git tag --points-at HEAD`、`git status --short` 及 `ls -1t artifacts | head -n 5` | `HEAD == origin/main == 95249d4`；遗留仅 `?? 200/260/300`；tag 为空记录；最新 `artifacts/` 对应 `20261231-093208-8badd391` | `evidence/snapshot1.out` | 若不一致立即 NO-GO 并上报 | passed |
| TEST-002 | AC-002 | 核对服务进程、Appium `/status`、adb、Tailscale | 安全面板 `w1:p9` | 两次采样 `ps`、`/status`、`adb devices -l`、`tailscale status` | 三件套进程 PID 不变、Appium HTTP 200 `ready:true`、adb 双设备、Tailscale `active; direct` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 任一掉线立即 FAIL | passed |
| TEST-003 | AC-003 | 核对房间与运行态 `status.json` | 安全面板 `w1:p9` | 两次采样读取 `artifacts/20261231-093208-8badd391/status.json` | `InChatReady`、锚点 `['message_content','input_box_entry']`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current==party_id_target`、`timers_running=true` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 状态异常则 FAIL | passed |
| TEST-004 | AC-004 | 验证验收窗口内主业务链路持续推进 | Snapshot 1 行号锚点 `13564` | 间隔 ≥5 分钟执行 Snapshot 2，提取新增行与业务 INFO 样本 | `UShareIPlay.log` 新增行数 > 0 且含真实事件驱动 INFO | `evidence/snapshot2.out` | 无新增时核对房间静默状态与 `status.json` 时间戳 | passed |
| TEST-005 | AC-005 | 核对日志健康度 | 两份显式日志文件 | 统计 24h 窗口及验收窗口 `[D/I/C/W/E]`、`Traceback`、`Application stopped`、`logger 设置完成` | `Traceback=0`、`Application stopped=0`、`logger 设置完成=2` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 若有 `Traceback` 或崩溃则 FAIL | passed |
| TEST-006 | AC-006 | 核对定时器触发 | `UShareIPlay.log` | 检查 24h 窗口 `_trigger_timer` 与验收窗口是否跨越整点 | 24h 正常整点触发无报错；验收窗口未跨整点则标「未验证」 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 未跨整点不算失败，须明确标未验证 | unverified (no hour boundary) |
| TEST-007 | AC-007 | 验证 ≥5 分钟资源稳定性 | Snapshot 1 `/proc` 采样 | Snapshot 2 再次采集 `Threads`/`TOTAL_FD`/`SOCK_FD`/`VmRSS` 并逐 PID 对比 | SharePlay 三件套 `Threads`/`TOTAL_FD`/`SOCK_FD` 零增长，`VmRSS` 平稳 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 若持续增长则标风险或 FAIL | passed |
| TEST-008 | AC-008 | 独立复验 DEF-81-1（`home_nav` 回退点击） | 两份显式日志文件 | 检索 `Clicked home_nav to reveal QQ Music search entry` 及上下文 + `Search entry not found` 计数；区分 24h 与验收窗口 | `Search entry not found == 0`；命中时紧随成功找到 `search_entry`；验收窗口未触发须如实注明 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 未触发不判已修复也不判失败 | passed (24h) / untriggered (6m) |
| TEST-009 | AC-009 | 独立复验 DEF-81-2（同用户已占座降级） | 两份显式日志文件 | 检索 `[E] ... is already in seat N` 与 `[I]_handle_occupied_seat:1306 ... skipping`；区分 24h 与验收窗口 | `[E]` 计数 = 0；`[I]` 命中样本可追溯；验收窗口未触发须如实注明 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 未触发不判已修复也不判失败 | passed (24h) / untriggered (6m) |
| TEST-010 | AC-010 | 复核 OBS-82-1 / OBS-81-3 / OBS-81-2 / OBS-81-1 | 两份显式日志文件 | 统计 24h 与验收窗口各观察项计数与首末时间 | 断链计数为 0；其余如实记录是否增长/回归 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 若断链 > 0 或显著恶化则上报 | passed (defer-watch) |

## Execution Constraints
- Allowed commands/interfaces: `herdr --machine ushare-play-103 pane list/read/run`（仅安全面板 `w1:p9`）
- Disallowed observations: 禁止 `ssh`/`scp`/`rsync`；禁止全量 glob `artifacts/2026*`；禁止修改远端源码或配置
- External side-effect limits: 完全只读，零业务命令投递，零 `/timer` 命令，零服务重启
- Retry/remediation limits: 不做自动修复；发现缺陷记录并给出 NO-GO / DEFER
- Prerequisite dependencies: [precondition-report.md](precondition-report.md) 全部 `passed`

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 ~ TEST-005, TEST-007 | 2027-01-01 09:14:01+08:00 | 2027-01-01 09:20:01+08:00 | passed | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 6 分钟窗口零 W/E、83 行推进、资源零增长 |
| TEST-006 | 2027-01-01 09:14:01+08:00 | 2027-01-01 09:20:01+08:00 | unverified (accept window) | `evidence/snapshot1.out` | 验收窗口未跨整点；24h 窗口含 `09:00:00` 在内正常触发 |
| TEST-008 ~ TEST-009 | 2027-01-01 09:14:01+08:00 | 2027-01-01 09:20:01+08:00 | passed (24h) / untriggered (6m) | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 24h 独立取证证实两项修复生效；6 分钟窗口未触发 |
| TEST-010 | 2027-01-01 09:14:01+08:00 | 2027-01-01 09:20:01+08:00 | passed (defer-watch) | `evidence/snapshot1.out`, `evidence/snapshot2.out` | 断链=0；验收窗口各观察项均为 0 |
