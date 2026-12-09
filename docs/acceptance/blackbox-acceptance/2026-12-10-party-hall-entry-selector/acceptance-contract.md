# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: blackbox-2026-12-10-party-hall-entry-selector
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-party-hall-entry-selector/
- source_contract: user request 2026-12-10 (检查 192.168.8.103 服务 → 修 warning 风暴 → /pr → 验收 → 合并部署)
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-10-party-hall-entry-selector/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 部署后的机器人能从星球页进入派对大厅，日志里不再每 14 秒刷一次「未找到派对大厅入口」warning；房间内点歌、播放、改房名、发消息等基础功能不受影响。
- Why this matters: 2026-12-10 05:54–06:06 线上连续 46 次 `party_hall_entry ... entryTagTv not found within 10 seconds`，机器人整个时段进不了任何派对大厅。
- Required completion date/context: 本次会话内完成验收，证据必须来自 192.168.8.103 上部署后的真实运行实例。

## Scope
- In scope:
  - `soul.elements.party_hall_entry` 定位符由 `cn.soulapp.android:id/entryTagTv` 改为 `cn.soulapp.android:id/ivMoreParty`（PR #562）。
  - 部署实例仅依赖 `config.yaml` 基线（移除 `config.local.yaml` 中同值的本地覆盖）后的运行行为。
  - 部署实例的基础功能冒烟：进房、点歌播放、房间名/主题、聊天消息发送、命令回路。
- Out of scope:
  - `soul.elements.party_hall`（更多菜单兜底路径）—— 运行日志中该路径从未被触发，无运行时证据，本次不改。
  - 远端 `appium.sh` 的机器专属改动（设备地址），属未提交的本地环境适配，不在 PR 内。
  - 任何源码逻辑改动（本 PR 只改配置定位符）。
- Non-goals:
  - 不评估 App 未来改版对定位符的长期影响。
  - 不对部署实例做性能调优。

## Roles
- User: 需求与最终放行方；已在本次会话中授权「验收通过则自动合并并部署」。
- Acceptance Coordinator: MiniMax Code（本会话）—— 负责契约、闸门、部署动作与结论汇总。
- Development Agent: MiniMax Code（本会话）—— 负责把候选版本部署到 192.168.8.103（herdr 面板内执行 git/配置/服务命令）。
- Testing Agent: 独立 verifier 子 Agent —— 只拿到已批准的检查清单与公开可观测面（日志、herdr 面板输出、Appium page source、命令 spool 回路、DB），不看 diff、不看实现推理。

## Resources And Preconditions
- Environment: 远端 `tony@192.168.8.103`（Ubuntu 24.04），herdr 会话 `Soul`（workspace `w1`）；面板 `w1:p1` = `./appium.sh`，`w1:pB` = `./run.sh`；设备 `goldens-galaxy-note9.tail70818.ts.net:5555`（Android 10）；Appium `127.0.0.1:4723`。
- Accounts / permissions: SSH 免密可达 `tony@192.168.8.103`；GitHub 账号 `forchain` 与 `remote.origin.url` 用户名一致。
- Credentials / config: 远端 `config.local.yaml`（gitignored，含房间/权限等机器差异）；`config.yaml` 为元素定位符唯一事实源。
- External systems: Soul App（被测端）、Appium uiautomator2、GitHub PR #562。
- Data access: 远端日志目录 `~/github.com/forchain/logs/`（`UShareIPlay.log` 当前实例、`chat.log`）；herdr 面板输出；Appium `GET /session/<id>/source`。
- Safety limits:
  - 部署/重启命令只允许在 herdr 面板内执行（`w1:p5` 执行 git 与配置，`w1:pB` 执行 `./run.sh`）。
  - 不新建第二个 Appium session、不从测试侧直接操作设备 UI（遵守 agent-e2e-test 硬规则）。
  - 命令注入只走 `.agent/commands/*.cmd` 后台通道。
  - 本地不启动 UShareIPlay 进程，避免与远端抢占同一设备。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | 部署实例用 `config.yaml` 基线即可定位派对大厅入口 | 部署后日志出现 `Found clickable element: party_hall_entry` + `Clicked party hall entry`，且同窗口内 `未找到派对大厅入口` / `party_hall_entry ... not found` 计数为 0 | 远端 `~/github.com/forchain/logs/UShareIPlay.log` 按时间窗口检索 | pending |
| AC-002 | 部署实例没有周期性 warning 风暴 | 部署后观察窗口内不存在同一类 warning 重复出现（对比事故期每 14 秒 1 次） | 同上日志，按 (级别, 归一化消息) 计数 | pending |
| AC-003 | 基础功能未受影响（进房→点歌播放→房名/主题→聊天→命令回路） | 部署后日志出现房间校验通过、播放开始、改房名成功、消息发送成功；命令注入 `:info` 后在房间聊天里看到回复并产生 `command.result` | 日志 + Appium page source + 远端命令 spool 回路 | pending |
| AC-004 | 部署状态可追溯（herdr 面板 + 基线配置生效） | `w1:pB` 面板前台为 `./run.sh` 进程；远端 `config.local.yaml` 不再含 `party_hall_entry` 覆盖；`config.yaml` 中值为 `cn.soulapp.android:id/ivMoreParty` | herdr `pane list` / `pane read` + 远端配置文件内容 | pending |

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md).

## Review
- Reviewed by User: 2026-12-10，用户指令「调用 /blackbox-acceptance-gate 验收，如果 bug 比较难重现，就进行必要的冒烟测试，确保基本功能没有受到影响后，则自动合并并部署」—— 已授权「验收通过 → 自动合并 → 在 herdr 面板部署」链路，无需二次放行。
- Approved version/date: PR #562 @ `41e40f1`（fix/party-hall-entry-selector），2026-12-10
- Change history:
  - 2026-12-10 07:0x 绑定契约，探测前置条件（全部 passed）。
  - 2026-12-10 07:1x 部署候选版本到远端 herdr 面板，移除本地覆盖后进入执行阶段。
