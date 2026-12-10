# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: blackbox-2026-12-10-editor-layer-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-editor-layer-leak/
- source_contract: acceptance-contract.md
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-10-editor-layer-leak/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 房间里的一次写入**失败**之后，用户不会看到一个卡在屏幕上的
  弹窗或网页；房间在几秒内恢复可用，聊天照常收发，不丢消息。
- Why this matters: 2026-12-10 09:52:46 与 10:07:57 两次真机事故 —— 公告补回失败后，
  公告编辑层（一个**网页**）被留在屏幕上，房间被它挡住约 90 秒，期间聊天补扫与发
  消息各等满 10 秒后失败（消息丢了），最后靠主监控循环盲按返回键才救回来。
- Required completion date/context: 2026-12-10，候选版本部署到 192.168.8.103 之后。

## Scope
- In scope:
  - 抽屉三行（话题 / 房名 / 公告）写入**失败**之后的收尾行为：编辑层必须被收掉。
  - 候选版本部署到 192.168.8.103 之后的整体健康度与基本功能。
- Out of scope:
  - 公告那一行**能不能写进去**（公告编辑层是网页，原生驱动开不了它 —— 自 2025-11-23
    起就是既有行为，另案处理）。本次验的是它的**影响面**：写砸之后房间还能用。
  - 话题写入的业务内容（写哪首歌、写哪句话）。
  - 公告 / 房名的写入内容正确性。
- Non-goals:
  - 不追求让「关闭公告」那个网页内的按钮变得可点。
  - 不改任何对外返回形状与文案。

## Roles
- User: 给出本轮指令（检查服务 / 排查 warning / 修复 / 验收 / 合并 / 部署），并在
  本契约上给出**预授权**：若缺陷难复现，允许以冒烟测试替代。
- Acceptance Coordinator: 本会话的 Agent —— 写契约、探前置、部署、汇总结论。
- Development Agent: 本会话的 Agent —— 把候选版本部署到 192.168.8.103
  （herdr 面板内执行 git / 服务命令）。
- Testing Agent: 独立子 Agent（verifier）—— 只拿已批准的检查清单与公开可观测面，
  **不读** diff / `src/` / `tests/` / git 提交内容。

## Resources And Preconditions
- Environment: 192.168.8.103（`herdr machine ushare-play-103`，`tony@192.168.8.103`）；
  面板 `w1:p1` = appium，`w1:pB` = share play（`./run.sh`），`w1:p9` = 命令，
  `w1:pA` = 只读命令面板，`w1:pC` = 日志。
- Accounts / permissions: `tony`（远端家目录下的仓库 + `.agent/commands/` 投递口）。
- Credentials / config: 远端 `config.local.yaml`（机器专属，未改动）。
- External systems: Appium 2.13.1（`127.0.0.1:4723`），Android 真机
  `goldens-galaxy-note9.tail70818.ts.net:5555`。
- Data access: 远端日志目录 `/home/tony/github.com/forchain/logs/`（可读）；
  Appium HTTP `/status`、`/sessions`、`/session/<id>/source`（可读）。
- Safety limits: 只允许「投递一条房间命令」这一类副作用；不得改远端 `config.yaml` /
  `config.local.yaml`；不得动 appium 面板；不得重启设备。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | **公告写入失败后，编辑层（网页）由服务自己收掉，房间立刻恢复可用** | 远端日志同一窗口内：公告写入失败行之后，房间的消息列表与聊天输入框都是**一次就找到**；窗口内 `cannot find input box entry` = 0、`message_list ... not found` = 0 | 房间里看不到残留弹窗/网页；机器人不再「发不出消息」；没有消息丢失 | **passed**（旧代码窗口 C1=6 / C3=6 / C4=0；候选窗口 C1=0 / C2=0 / C3=0 / C4=7） |
| AC-002 | 写入被拒后不留残局（话题 / 房名两行的回归保护） | 被拒窗口内出现编辑层收尾动作与抽屉正规关窗的两行（`Room info window is open...` + `Successfully closed room info window...`）；`react_to_page` 开头的 `pressed back to exit unknown page` = 0 | 界面不再被连按返回键折腾 | **passed**（11:41:42 真机触发到 App 拒改：收层 + 抽屉正规关窗两行齐全，此后窗口内 `cannot find input box entry` = 0、盲按返回键 = 0） |
| AC-003 | 被 App 接受的话题写入仍然成功 | 远端日志出现 `Topic updated successfully to: <文本>`，且此后服务继续正常 | 房间黑板上的话题确实变成新话题 | **passed**（11:10:36 / 11:20:48 两次） |
| AC-004 | 基本功能没被这次改动影响 | 投递 `:info` 后聊天里出现完整回复卡；`:playlist` 路径不产生崩溃；房名/公告行的写入标记出现 | 房间里的回复内容正确 | **passed**（四项标记齐全） |
| AC-005 | 候选版本确实在跑，且全程无崩溃 | 远端 git HEAD = 候选提交；`w1:pB` 面板前台为 `./run.sh`；进程存活；窗口内崩溃标记 = 0 | 服务持续在线 | **passed**（reflog 时序已核对：分支 checkout 早于服务启动 47 秒；崩溃标记 0） |

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md).

## Review
- Reviewed by User: 预授权（2026-12-10 指令：「调用 /blackbox-acceptance-gate 验收，
  如果 bug 比较难重现，就进行必要的冒烟测试，确保基本功能没有受到影响后，则自动合并
  并部署」）。
- Approved version/date: v1 / 2026-12-10
- Change history:
  - v1（2026-12-10）：初版契约，待前置检查通过后锁定。
  - v2（2026-12-10）：验收执行完毕，五道门的 Status 由 pending 改为实测结论。
    证据见 [execution-report.md](execution-report.md)。
  - v3（2026-12-10）：AC-002 补记 —— TEST-005 在候选部署到 `main` 之后真机触发到了
    「App 拒改」那一档（11:41:42），收层与抽屉正规关窗均正常，状态由
    `skipped_force_majeure` 升级为 `passed`。
