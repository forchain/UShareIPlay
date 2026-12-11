# Precondition Report —— 补漏锚点降级（run 18）

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-backfill-anchor-log-level
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-backfill-anchor-log-level/
- source_contract: acceptance-contract.md
- 探测时间：2026-12-11 20:25:34（远端机时钟 CST = UTC+0800，与本机一致）
- 探测方式：只读（herdr 面板 + Appium 只读 HTTP + 进程表 + git 查询）

## 依赖清单与探测结果

| ID | 依赖 | 探测命令 / 入口 | 原始输出（摘录） | 结论 |
| --- | --- | --- | --- | --- |
| RES-001 | 远端机与时钟 | `herdr --machine ushare-play-103 pane run w1:pA 'date'` | `2026-12-11 20:25:34` | passed |
| RES-002 | 服务进程在线 | `pgrep -af ushareiplay` | `816763 uv run ushareiplay` / `816766 .../ushareiplay` | passed |
| RES-003 | Appium 就绪 | `curl -s http://127.0.0.1:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed |
| RES-004 | Appium 会话在线 | `curl -s http://127.0.0.1:4723/sessions` | `{"value":[{"id":"73f47a85-841c-4067-ab0e-37895092ce31",... "platformVersion":"10", "appPackage":"cn.soulapp.android"}]}` | passed |
| RES-005 | 房间 UI 快照可读 | `curl -s http://127.0.0.1:4723/session/73f47a85-.../source` | `{"sessionId":"73f47a85-...","value":"<?xml version='1.0' ...><hierarchy index=\"0\" class=\"hierarchy\" ...` | passed（快照接口可读；本次快照里未出现 `tvRoomId=` 属性，房间号改由服务日志 `Room ID updated: None -> FM15321640` 读） |
| RES-006 | 目标设备 adb 在线 | `adb devices` | `emulator-5554 device` / `goldens-galaxy-note9.tail70818.ts.net:5555 device` | passed（真机与模拟器均在线；服务用真机） |
| RES-007 | 被测构建 == 候选提交 | `git -C <remote> log --oneline -1` / `branch --show-current` / `status --short` | `eebeb526 fix(log): 补漏锚点降到 DEBUG，别占 CRITICAL 频道` / `fix/backfill-anchor-log-level` / ` M appium.sh` | passed（` M appium.sh` 是机器专属本地改动，见合同 Out of scope） |
| RES-008 | 服务日志可读 | `ls -la /home/tony/github.com/forchain/logs/UShareIPlay.log` | `-rw-rw-r-- 1 tony tony 6084 Dec 11 20:24 .../UShareIPlay.log`（候选构建的新日志） | passed |
| RES-009 | 命令投递口可用 | `ls -la <remote>/UShareIPlay/.agent/commands/` | 空目录（投递口空闲；机制已于 20:10:42 实测：`agent_spool message added to queue: /info` → `command:info` → 真实答复「播放模式: 随机播放」） | passed |

## 改前基线（用于相对口径）

| 项 | 值 |
| --- | --- |
| 改前构建日志 | `/home/tony/github.com/forchain/logs/UShareIPlay_2026-12-11_20-22-25.log`（部署候选时轮转留下，内容为旧构建 16:20→20:22 的输出） |
| 旧构建签名计数 | 该文件内 `[C]_scan_missed_history` = **20**，`last_chat=` 总计 = 20（部署前 24 小时汇总约 90 条） |

## 结论

- 9/9 项依赖全部 `passed`，无 `failed`、无 `unclear`。
- 合同 `precheck_status` = **passed**，可以进入隔离执行阶段。
- 未发起任何 Precondition Shortage Alert：没有缺失依赖。
