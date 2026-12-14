# Testing Checklist — run33 恢复后黑盒冒烟

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run33-blackbox-acceptance-recovery-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run33-recovery-smoke/
- source_contract: [acceptance-contract.md](acceptance-contract.md)

## Rules
- 只使用本清单、公开 setup 与已批准的用户可见判据。
- 纯只读：只读进程表、Appium HTTP、adb、日志文件、chat.log、运行树；不注入命令、不重启、不改远端文件。
- 每条结果必须有命令输出原文或文件证据（带时间戳）。
- 两次采样间隔 ≥60s，用于 AC3 稳定性判定。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-01 | AC1 | Appium 健康 | 远端 `w1:p9` 只读 | `curl -w '%{http_code}' 127.0.0.1:4723/status`；`ss -ltn | grep :4723` | HTTP 200、`ready:true`、build `2.13.1`、端口 LISTEN | snapshot-A/B.txt、appium-status-A/B.json | 非 200 / ready≠true 判 failed | passed |
| TEST-02 | AC2 | 设备链路 | 同上 | `adb devices`；对两台 `timeout 20 adb -s <serial> shell getprop ro.build.version.release` | 两台 `device`；两次 `RC=0`，版本 `13`/`10` | snapshot-A/B.txt | 任一台非 device 或 rc≠0 判 failed | passed |
| TEST-03 | AC3 | 进程组稳定、未二次重启 | 同上，两次采样 | 两次 `ps -eo pid,lstart,etime,cmd`，间隔 117s | 三件套均在；两次 PID、lstart 相同；etime 增量 ≈ 采样间隔 | snapshot-A/B.txt | PID 变化/etime 归零判 failed | passed |
| TEST-04 | AC4 | 日志健康 | 同上 | `stat` mtime/age；解析 `UShareIPlay.log` 自 `10:10:04` 的级别计数；grep 停止/暂停 | mtime age <300s；恢复段 `W=0 E=0 TB=0`；`Application stopped\|paused`=0 | snapshot-A/B.txt、recovery-boundary.txt、ac4-literal-grep.txt | 任一不符判 failed | passed |
| TEST-05 | AC5 | 功能性存活 | 同上 | 统计恢复段业务动作：命令通道、播放播报、座位/房间流程 | ≥2 类成功动作：`1/1 commands processed`、`send_playing_message`×3/4、重扫/在线用户 | snapshot-A/B.txt | 仅启动标记则 failed | passed |
| TEST-06 | AC6 | #585 语义在运行树 | 同上 | `grep -rn` 两处符号；恢复段 grep `retrying (1/1)` 与 `Playback rejected by song protection` | 两处符号命中；两计数=0 | snapshot-A/B.txt | 符号缺失判 failed | passed |
| TEST-07 | AC7 | 落盘链路 | 同上 | `stat chat.log` + 按时间戳过滤恢复后记录 | `chat.log` mtime `10:10:49` > 恢复 `10:10:04`，含新记录 | chat-persistence.txt、snapshot-A/B.txt | 无恢复后写入判 failed | passed |
| TEST-08 | AC-PROD | 生产拒绝窗口 | 需真实拒绝场景 | 恢复段/current 日志 grep `rejected`/`retrying` | 本轮 `rejected_guard=0`、`retrying=0`，无整点 | snapshot-A/B.txt | 未命中记 deferred，不判 FAIL | deferred |
| TEST-09 | AC-OBS | 恢复可观测性 | 同上 | 读轮转日志尾 + 当前日志头 + 进程 lstart | 停机/启动边界可见；恢复原因/不可用期间健康信号缺失 | recovery-boundary.txt | 作为观察结论，不计功能裁决 | observation |

## Execution Constraints
- Allowed commands/interfaces: 远端仅 `herdr --machine ushare-play-103 pane run/read`；取数脚本写 `/tmp` 后读回。
- Disallowed observations: 不 ssh/scp/rsync、不 `session attach`、不 `pane focus`、不 `server stop`、不改远端文件、不重启/kill、不注入命令、不提交/推送/关 issue。
- External side-effect limits: 无（本轮零写入、零重启）。
- Retry/remediation limits: 仅修正探针自身的展示格式；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001…RES-009。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-01 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | passed | snapshot-A/B.txt | 200 / ready:true / 2.13.1 |
| TEST-02 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | passed | snapshot-A/B.txt | 两台 device，rc=0，13/10 |
| TEST-03 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | passed | snapshot-A/B.txt | PID 同，etime +117s |
| TEST-04 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | passed | snapshot-A/B.txt、recovery-boundary.txt | W=0 E=0 TB=0 |
| TEST-05 | 2026-12-14 10:10:04 CST | 2026-12-14 10:24:20 CST | passed | snapshot-A/B.txt | 命令+播报+房间流程 |
| TEST-06 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | passed | snapshot-A/B.txt | 符号命中；retry/rejected=0 |
| TEST-07 | 2026-12-14 10:26:33 CST | 2026-12-14 10:26:33 CST | passed | chat-persistence.txt | mtime 10:10:49 |
| TEST-08 | 2026-12-14 10:23:50 CST | 2026-12-14 10:25:47 CST | deferred | snapshot-A/B.txt | 未命中拒绝窗口 |
| TEST-09 | 2026-12-14 10:26:33 CST | 2026-12-14 10:26:33 CST | observation | recovery-boundary.txt | 恢复无显式原因日志 |
