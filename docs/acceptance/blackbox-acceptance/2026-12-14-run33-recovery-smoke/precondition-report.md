# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run33-blackbox-acceptance-recovery-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run33-recovery-smoke/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- check_timestamp: 2026-12-14 10:23:50 CST (UTC+08:00)

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 9
- Passed: 9
- Failed: 0
- Unclear / Missing: 0
- Deferred: 1（AC-PROD 生产拒绝窗口）

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Remote access | herdr 机器可达 | `herdr machine list` | `ushare-play-103 tony@192.168.8.103 ... enabled`；`herdr 0.9.5` | passed | None |
| RES-002 | Remote panes | 目标面板存在且分工正确 | `herdr --machine ushare-play-103 pane list` | `w1:p1`=appium.sh、`w1:pB`=run.sh、`w1:p9`=shell(cwd logs)、`w1:p5/pA/pC`=logs；`w1:p3/p6/w2:p1` 未动 | passed | None |
| RES-003 | Build identity | 远端即 #585 构建 | `git rev-parse HEAD` + `git log -1` | `1634fc73136cf06d6547871451d7aaa12dbd419d`，commit `fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING (#585)` | passed | None |
| RES-004 | Appium HTTP | `/status` 可达且 ready | `curl -w '%{http_code}' http://127.0.0.1:4723/status` | `APPC=200`，`{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`（A/B 两次一致） | passed | None |
| RES-005 | Device link | 两台设备 online 且可执行 adb shell | `adb devices`；`timeout 20 adb -s <serial> shell getprop ...` | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；`RC=0 REL=13/10` | passed | None |
| RES-006 | Service process | 三件套存活 | `ps -eo pid,lstart,etime,cmd`（A/B 两次） | `1708031/1708051/1708055`，lstart `10:09:50/51`；两次 PID 不变 | passed | None |
| RES-007 | Logs | 应用日志可读且活跃 | `stat` + 解析 `UShareIPlay.log` | A：mtime `10:21:31`、age 139s、n=132；B：mtime `10:24:20`、age 87s、n=133；`W=0 E=0 TB=0` | passed | None |
| RES-008 | Chat persistence | `chat.log` 可读且有恢复后写入 | `stat` + `tail` + 按时间戳过滤 | mtime `10:10:49`、size 113、含 2 条 `10:10:49` 记录 | passed | None |
| RES-009 | Running tree | #585 修复符号在运行树 | `grep -rn` in `src` | `domain.py:202 {"error":..., "rejected": True}`；`use_cases.py:261 and not result.get("rejected")` | passed | None |
| RES-010 | Live reject window | 普通用户持歌单 + Timer 整点拒绝 | 恢复段/当前日志 grep | `rejected_guard=0`、`retrying=0`（窗口内无整点、播放者非普通用户） | deferred | 下游 soak/巡检跨整点复验（按 AC-PROD） |

## Baseline Snapshot（恢复前边界）
- 停机前轮转日志 `UShareIPlay_2026-12-14_08-44-11.log` 尾部：`08:44:10 _init_driver` Appium 连接失败 → `08:44:11 Timer manager stopped` → `08:44:11 Application stopped`。
- 恢复段首条：`UShareIPlay.log` `12-14 10:10:04 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler`。
- 恢复动作的进程侧证据：Appium `1707058/1707061` lstart `10:08:17`；服务 `1708031/1708051/1708055` lstart `10:09:50/51`。
- 停机区间：`08:44:11 → 10:10:04` = 5153s（与巡检一致）。
- 证据：`evidence/recovery-boundary.txt`。

## Resource Shortage & Blocker Alerts
- Missing credentials: 无。
- Network / Access failures: 无（Appium 200、adb 两台 online）。
- Unclear scope / requirements: 无；AC-PROD 的生产拒绝窗口在恢复段不可达，已按 deferred 记录，不阻塞本轮。

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes  [ ] No
