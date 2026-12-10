# Precondition Check Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-playlist-stale-element
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-playlist-stale-element/
- source_contract: acceptance-contract.md
- check_timestamp: 2026-12-10 08:15 CST

## Precheck Summary
- Overall Status: passed
- Total Dependencies: 8
- Passed: 8
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix
| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | Network | SSH 免密可达 `tony@192.168.8.103` | `ssh -o BatchMode=yes tony@192.168.8.103 'hostname; whoami'` | `ubuntu-24` / `tony`，退出码 0 | passed | None |
| RES-002 | Terminal orchestrator | 远端 herdr 服务器与本会话的 machine 通道可用 | `herdr machine list`；`herdr --machine ushare-play-103 pane list` | profile `ushare-play-103`（id `dde8241b…`）已保存；返回 workspace `w1`(Soul) / `w2`(Chainer) 与 9 个面板，含 `w1:p1`(`./appium.sh`)、`w1:pB`(`./run.sh`)、`w1:p5`(shell) | passed | None |
| RES-003 | Appium | Appium 服务就绪 | `curl -s -m 5 http://127.0.0.1:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed | None |
| RES-004 | Device | adb 设备在线（被测机 + 模拟器） | `adb devices` | `goldens-galaxy-note9.tail70818.ts.net:5555  device`、`emulator-5554  device` | passed | None |
| RES-005 | Application | share play 服务在 herdr 面板 `w1:pB` 前台运行 | `herdr --machine ushare-play-103 pane read w1:pB` | 面板前台为 `./run.sh`，日志持续输出（最近一条 `12-10 08:02:45 [I]send_playing_message…`），无退出痕迹 | passed | None |
| RES-006 | Logs | 远端日志目录可读且在写入 | `ls -la ~/github.com/forchain/logs/UShareIPlay.log` | `-rw-rw-r-- 1 tony tony 55796 Dec 10 08:11 …/UShareIPlay.log`（mtime 随运行推进） | passed | None |
| RES-007 | Command injection | `.agent/commands/*.cmd` 后台通道存在且可写 | `ls -la ~/github.com/forchain/UShareIPlay/.agent/commands/` | 目录存在、可写、当前为空（`AgentCommandSpool._do_drain` 会 `glob("*.cmd")` 后 `unlink`） | passed | None |
| RES-008 | VCS | 远端仓库可切换候选分支；GitHub 账号与 remote 一致 | `git branch --show-current` / `git status --short`（面板 `w1:p5`）；`gh auth status`（本地） | 远端 `main` @ `25468e4`，工作区仅 ` M appium.sh`（机器专属，不在 PR 范围）；本地 `gh` 活动账号 `forchain`，与 `remote.origin.url` 用户名一致 | passed | None |

## Resource Shortage & Blocker Alerts
- Missing credentials: 无
- Network / Access failures: 无
- Unclear scope / requirements: 无

## Exit Gate Verification
- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes (Proceed to Lock Approval)  [ ] No (Blocked)

## 事故期基线（用于非空断言对照）

AC-002 的负向断言必须是**非空**断言 —— 部署前同一台设备、同一 App 版本、同一代码基线确实每天失败，证据取自远端日志：

```text
12-10 08:00:23 [I]_playlist_enter:1153 - Selected playlist result
12-10 08:00:24 [W]run:225 - Failed to play playlist: Jazz 官方: Message: androidx.test.uiautomator.StaleObjectException
12-10 08:00:31 [W]execute:357 - Playback failed: mode=playlist, query=Jazz 官方, error=Failed to play playlist: Jazz 官方: Message: ...
12-10 08:00:31 [W]execute:258 - Command 'playlist' failed on first attempt (...)
12-10 08:00:48 [I]_playlist_enter:1153 - Selected playlist result
12-10 08:00:48 [W]run:225 - Failed to play playlist: Jazz 官方: Message: androidx.test.uiautomator.StaleObjectException
```

全量历史计数（`grep -c "Failed to play playlist"`，远端 `~/github.com/forchain/logs/`）：

| 模式 | 2026-11 | 2026-12 | 参照（读序正确的编排） | 2026-11 | 2026-12 |
| --- | --- | --- | --- | --- | --- |
| `Failed to play playlist` | 177 | 134 | `Failed to play album` | 0 | 0 |
| `Failed to play singer` | 6 | 20 | `Failed to play favourites` | 0 | 0 |
