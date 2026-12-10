# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: blackbox-2026-12-10-notice-editor-layer-detection
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-notice-editor-layer-detection/
- source_contract: acceptance-contract.md
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-10-notice-editor-layer-detection/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 房间里的**公告能被写进去** —— 用户投递 `:notice <文案>` 之后，
  房间里所有成员看到的「派对公告」就是那条文案；写完之后房间立刻恢复可用，聊天
  照常收发，不留任何卡在屏幕上的网页。
- Why this matters: 公告写入**从 2025-11-23 起就没有成功过一次**（远端日志：
  `Notice set successfully` 历史 0 次，`Close notice not found` 近 24 小时 85 次，
  每 15 分钟一次）。房间公告一直挂着 Soul 的系统默认文案「蹲一个人…」。
  2026-12-10 15:23 的真机取证确认了原因：公告编辑层是 Soul 里的 **H5 网页**，
  面板里的「自定义」「关闭公告」「发送」都活在网页里，原生可访问性树里一个都没有。
- Required completion date/context: 2026-12-10，候选版本（`fix/notice-editor-layer-detection`
  @ `2d6ce5fd`）部署到 192.168.8.103 之后。

## Scope
- In scope:
  - 公告这一行的写入路径（抽屉 → 公告板设置底板 → 自定义输入页 → 确认提交 → 收底板）。
  - 写入成功/失败之后的**收尾**：底板必须被收掉，房间不能被网页挡住。
  - 房名变更后「把被系统冲掉的公告写回去」这条恢复路径（与主路径同一条皮肤）。
  - 候选版本部署到 192.168.8.103 之后的整体健康度与基本功能。
- Out of scope:
  - 话题 / 房名两行的写入路径（本次没有改动它们的 ritual）。
  - 公告 / 房名的**业务内容**正确性（写哪句话）。
  - App 侧的 15 分钟公告改写限流本身（属于 App 行为，不属于本契约）。
- Non-goals:
  - 不引入 chromedriver、不切 WEBVIEW context —— 网页里的按钮一律按网页容器的**比例**点。
  - 不追求「关闭公告」那个网页内的按钮变成原生可点元素。

## Roles
- User: 给出本轮巡检指令（查额度 → 查服务 → 查日志 → 修 → PR → 验收 → 合并部署），
  并在本契约上给出**预授权**：允许在真机上写入一条公告作为验收副作用。
- Acceptance Coordinator: 本会话的 Agent —— 写契约、探前置、部署候选版本、汇总结论。
- Development Agent: 本会话的 Agent —— 把候选版本部署到 192.168.8.103
  （herdr 面板内执行 git / 服务命令）。
- Testing Agent: 独立子 Agent（verifier）—— 只拿已批准的检查清单与公开可观测面
  （服务日志、Appium 公开接口、房间界面、投递口），**不读** diff / `src/` / `tests/`
  / git 提交内容。

## Resources And Preconditions
- Environment: 192.168.8.103（`herdr machine ushare-play-103`，`tony@192.168.8.103`）；
  面板 `w1:p1` = appium，`w1:pB` = share play（`./run.sh`），`w1:p5` = 项目目录 shell
  （命令投递与 git 操作），`w1:p9` = 日志目录 shell。
- Accounts / permissions: `tony`（远端家目录下的仓库 + `.agent/commands/` 投递口）。
- Credentials / config: 远端 `config.local.yaml`（机器专属，未改动）。
- External systems: Appium 2.13.1（`192.168.8.103:4723`），Android 真机
  `goldens-galaxy-note9.tail70818.ts.net:5555`。
- Data access: 远端日志目录 `/home/tony/github.com/forchain/logs/`（可读）；
  Appium HTTP `/status`、`/sessions`、`/session/<id>/source`、`/session/<id>/screenshot`（可读）。
- Safety limits: 只允许「投递一条房间命令」这一类副作用；不得改远端 `config.yaml` /
  `config.local.yaml`；不得动 appium 面板；不得重启设备；不得改远端仓库的 `main`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | **一条 `:notice <文案>` 投递后，房间里的「派对公告」真的变成那条文案** | 远端日志出现本次 ritual 的四个动作标记（自定义 → 输入 → 确认提交 → 关闭公告）；**并且**审计或抽屉读到的当前公告文案 == 投递的文案 | 房间里打开「派对信息 → 派对公告」看到的就是新文案 | pending |
| AC-002 | 写完之后底板被收掉，房间不被网页挡住，聊天照常 | 写入后 `cannot find input box entry` = 0、`message_list ... not found` = 0；写入后界面截图是房间页而不是公告板设置 | 房间没有被一张公告板盖住，机器人还能正常发消息 | pending |
| AC-003 | 旧失败路径不再复发 | 验收窗口内 `Close notice not found` = 0；`Failed to find customize notice button` = 0 | —— | pending |
| AC-004 | 候选版本没把别的功能带坏 | 投递 `:info` 后聊天里出现完整回复；房间标题 / 在座人数等基础读数继续更新 | 房间里的回复内容正确 | pending |
| AC-005 | 候选版本确实在跑，且全程无崩溃 | 远端 git HEAD = 候选提交；`w1:pB` 面板前台为 `./run.sh`；进程存活；窗口内崩溃标记 = 0 | 服务持续在线 | pending |

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md)。

## Review
- Reviewed by User: 本轮巡检指令即为预授权（真机写入一条公告可接受）。
- Approved version/date: 2026-12-10
- Change history:
  - 2026-12-10 16:07 初版；候选 `2d6ce5fd` 部署完成，前置全绿。
