# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: blackbox-2026-12-10-topic-conflict-orphan-layer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-topic-conflict-orphan-layer/
- source_contract: acceptance-contract.md
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-10-topic-conflict-orphan-layer/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 房间里的话题**被 App 拒绝**（改得太频繁）时，用户不会看到
  一个卡在屏幕上的「自定义主题」弹窗；房间在几秒内恢复可用，不会丢消息。
- Why this matters: 2026-12-10 08:34:47 真机事故 —— 编辑层被留在屏幕上，聊天补扫与
  发消息各等满 10 秒后失败（消息丢了），最后靠主监控循环连按三次返回键才救回来。
- Required completion date/context: 2026-12-10，候选版本部署到 192.168.8.103 之后。

## Scope
- In scope:
  - 话题提交被拒（`update topic too frequently`）之后的**收尾**行为。
  - 候选版本部署到 192.168.8.103 之后的整体健康度与基本功能。
- Out of scope:
  - 话题写入业务逻辑本身（选哪首歌、写哪句话）。
  - 公告行 / 房名行 / 座位面板的写入路径（本次未改动）。
  - QQ 音乐播放路径的取歌正确性。
- Non-goals:
  - 不追求把「改得太频繁」的频率判定改掉；本次只保证被拒之后不留残局。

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
  面板 `w1:p1` = appium，`w1:pB` = share play（`./run.sh`），`w1:p9` = 只读命令面板，
  `w1:pC` = 日志分析面板。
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
| AC-001 | 话题被拒后，编辑层由服务**自己**收掉，房间立刻恢复可用 | 远端日志同一窗口内：拒绝行之后出现抽屉被正规关窗的两行（`Room info window is open...` + `Successfully closed room info window...`）；窗口内 `cannot find input box entry` = 0 | 房间里看不到残留弹窗；机器人不再「发不出消息」 | pending |
| AC-002 | 恢复不依赖主监控循环盲按返回键 | 被拒窗口内 `react_to_page: No events triggered, pressed back to exit unknown page` = 0（事故窗口内为 3 次 / 4 秒） | 界面不再被连按返回键折腾 | pending |
| AC-003 | 被 App 接受的话题写入仍然成功 | 远端日志出现 `Topic updated successfully to: <文本>`，且此后服务继续正常 | 房间黑板上的话题确实变成新话题 | pending |
| AC-004 | 基本功能没被这次改动影响 | 投递 `:info` 后聊天里出现完整回复卡；命令回路标记齐全；`:playlist` 路径不产生崩溃 | 房间里的回复内容正确 | pending |
| AC-005 | 候选版本确实在跑，且全程无崩溃 | 远端 git HEAD = 候选提交；`w1:pB` 面板前台为 `./run.sh`；进程存活；窗口内崩溃标记 = 0 | 服务持续在线 | pending |

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md).

## Review
- Reviewed by User: 预授权（2026-12-10 指令：「调用 /blackbox-acceptance-gate 验收，
  如果 bug 比较难重现，就进行必要的冒烟测试，确保基本功能没有受到影响后，则自动合并
  并部署」）。
- Approved version/date: v1 / 2026-12-10
- Change history:
  - v1（2026-12-10）：初版契约，待前置检查通过后锁定。
