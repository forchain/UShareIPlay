# Acceptance Contract — run81 巡检（2026-12-31）

## Metadata
- Contract version: `v1.0`
- Patrol run: `run81`
- Date: `2026-12-31` (CST, UTC+08:00)
- Workspace: `/Volumes/Data/github.com/forchain/UShareIPlay` (`main` 分支，只读巡检，不修改源码)
- Remote target: `ushare-play-103` (`tony@192.168.8.103`, 仅经 `herdr --machine ushare-play-103` 访问)

## Scope & Objectives
1. **远端服务健康复核（只读）**：确认 `w1:p1`（`appium.sh` / Appium）与 `w1:pB`（`run.sh` / `ushareiplay`）进程存活、HTTP `/status` 就绪、`adb devices -l` 状态及实时业务推进；仅在确认停机时按 `appium.sh` → `run.sh` 顺序恢复。
2. **近 24h 日志根因定性（窗口 `12-30 09:00:00 ~ 12-31 09:15:00`）**：跨 `UShareIPlay_2026-12-30_09-17-09.log`、`UShareIPlay_2026-12-30_11-59-41.log`、`UShareIPlay.log` 核查 A/B/C/D 四类事件并结合本地源码与 ADR-0014 定根因。
3. **缺陷清单与代码变更判定**：逐条输出「现象 + 日志证据 + 根因判断 + 建议修复范围 + 是否需要代码改动」，明确回答本轮是否存在需要改代码的缺陷。

## Acceptance Criteria
| ID | 验收项 | 通过标准 |
| --- | --- | --- |
| AC-001 | 远端服务健康 | `w1:p1`、`w1:pB` 进程存活，Appium `/status` 返回 `ready: true`，目标设备 `goldens-galaxy-note9.tail70818.ts.net:5555` 为 `device` 且业务日志实时推进。 |
| AC-002 | A 类（Appium/adb 失败）根因定性 | 区分 adb/Tailscale 断链、Appium 进程重启与 ADR-0014 边界，给出精确时间戳、行号与 PID 启动时间交叉证据。 |
| AC-003 | B 类（QQ 音乐搜索入口失败）根因定性 | 证伪或证实「是否为 A 的次生」「是否为选择器失效」，定位到具体函数与逻辑缺陷。 |
| AC-004 | C 类（`_handle_occupied_seat` 异常/告警）根因定性 | 区分 ERROR（已在该座）与 WARNING（无占座者）触发条件与代码行。 |
| AC-005 | D 类（低频告警）评估 | 依据 `AGENTS.md` 日志静默铁律判定是否属于可接受噪声及是否需建 issue。 |
| AC-006 | 只读边界遵守 | 未修改源码、未建 PR、未部署、未合并、未建 worktree、未修改远端仓库文件。 |

## Out of Scope
- 源码修复、单元测试新增、PR 创建、部署与合并（由后续独立 worktree 修复节点承担）。
- 往线上房间注入命令（`w1:pB` 已证实实时正常运行，无需扰动）。
