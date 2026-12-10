# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: blackbox-2026-12-10-playlist-stale-element
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-playlist-stale-element/
- source_contract: user request 2026-12-10 (检查 192.168.8.103 服务 → 修 warning/报错 → /pr → 验收 → 合并部署)
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-10-playlist-stale-element/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 部署后的机器人执行 `:playlist <歌单名>` 时不再整条失败；歌单能真正放起来，房间标题/话题/当前歌单按卡片原文正确上报。
- Why this matters: 远端 192.168.8.103 的每日 08:00 定时歌单 `playlist_8`（`:playlist Jazz 官方`）每一次都失败，日志报 `StaleElementReferenceException`；同族缺陷让 `:singer` 同样每天失败。历史统计：歌单 11 月 177 次 / 12 月 134 次，歌手 12 月 20 次，自 07-10 起每天都有。
- Required completion date/context: 本次会话内完成验收，证据必须来自 192.168.8.103 上部署候选版本后的真实运行实例。

## Scope
- In scope:
  - `QQMusicUIDriver._playlist_enter` 与 `QQMusicUIDriver._singer_from_tab` 把结果卡片的 `.text` 读取移到 `click()` 之前（PR #563）。
  - 部署实例仅依赖仓库基线代码（远端 `config.local.yaml` 的机器专属差异保留）的运行行为。
  - 部署实例的基础功能冒烟：命令回路、进房校验、播放、房间名/话题、聊天消息发送。
- Out of scope:
  - QQ Music App 自身的 UI 改版与定位符变更（本次不改任何 `config.yaml` 元素定位符）。
  - 远端 `appium.sh` 的机器专属改动（设备地址），属未提交的本地环境适配，不在 PR 内。
  - 队列面板内 `playlist_item_container` 的偶发 stale 读取（`_read_playlist_items` 已捕获并降级，不使整条命令失败）。
  - 歌词流程（`:lyrics`）里同形但零失败记录的读序，本次不动。
- Non-goals:
  - 不评估 App 未来改版对读序的影响。
  - 不对部署实例做性能调优。

## Roles
- User: 需求与最终放行方；已在本次会话中授权「验收通过则自动合并并部署」。
- Acceptance Coordinator: MiniMax Code（本会话）—— 负责契约、闸门、部署动作与结论汇总。
- Development Agent: MiniMax Code（本会话）—— 负责把候选版本部署到 192.168.8.103（herdr 面板内执行 git / 服务命令）。
- Testing Agent: 独立 verifier 子 Agent —— 只拿到已批准的检查清单与公开可观测面（远端日志、herdr 面板输出、Appium HTTP、命令 spool 回路、进程状态），不看 diff、不看源码实现推理。

## Resources And Preconditions
- Environment: 远端 `tony@192.168.8.103`（Ubuntu 24.04），herdr 会话 `Soul`（workspace `w1`）；面板 `w1:p1` = `./appium.sh`，`w1:pB` = `./run.sh`，`w1:p5` = git/配置操作；设备 `goldens-galaxy-note9.tail70818.ts.net:5555` 与 `emulator-5554`（Android）；Appium `127.0.0.1:4723`（2.13.1）。
- Accounts / permissions: SSH 免密可达 `tony@192.168.8.103`；GitHub 账号 `forchain` 与 `remote.origin.url` 用户名一致。
- Credentials / config: 远端 `config.local.yaml`（gitignored，含房间/权限/API key 等机器差异）；`config.yaml` 为元素定位符唯一事实源。
- External systems: Soul App（被测端）、QQ Music App、Appium uiautomator2、GitHub PR #563。
- Data access: 远端日志目录 `~/github.com/forchain/logs/`（`UShareIPlay.log` 当前实例及历史轮转）；herdr 面板输出；Appium `GET /status`。
- Safety limits:
  - 部署/重启命令只允许在 herdr 面板内执行（`w1:p5` 执行 git，`w1:pB` 执行 `./run.sh`）。
  - 不新建第二个 Appium session、不从测试侧直接操作设备 UI。
  - 命令注入只走 `.agent/commands/*.cmd` 后台通道。
  - 本地不启动 UShareIPlay 进程，避免与远端抢占同一设备。
  - 远端机器专属的 `M appium.sh` 不得被提交或回退。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | 部署实例的 `:playlist` 歌单播放不再整条失败，且歌单名按卡片原文上报 | 注入 `:playlist Jazz 官方` 后，部署后窗口内出现 `Selected playlist result` 且**不**出现 `Failed to play playlist` / `StaleObjectException`；出现播放已开始标记，房间标题与话题按歌单名解析上报 | 远端 `~/github.com/forchain/logs/UShareIPlay.log` 按时间窗口检索 | pending |
| AC-002 | 部署后观察窗口内没有 stale 读引发的报错/告警风暴 | 部署后窗口内 `Failed to play playlist` / `Failed to play singer` / `StaleObjectException` 命中数 = 0；无同类 warning 重复 ≥3 次 | 同上日志，按 (级别, 归一化消息) 计数 | pending |
| AC-003 | 基础功能未受影响（命令回路→进房校验→播放→房名/话题→聊天） | 部署后日志出现房间校验通过、命令链路 `queue.drain.start → command.received → command.dispatch → command.result → queue.drain.end`、播放中标记、聊天消息发送成功 | 日志 + 命令 spool 回路 + 房间聊天回复 | pending |
| AC-004 | 服务运行在 herdr 面板且未崩溃 | `herdr pane list` 中 `w1:pB` 前台为 `./run.sh`；进程存活；部署后 0 条崩溃标记；远端分支/HEAD 为候选分支 | `herdr --machine ushare-play-103 pane list` + 远端 `git log -1` | pending |

## Failure Classification
Classify every exception with the table in [`references/failures-and-remediation.md`](../references/failures-and-remediation.md).

## Review
- Reviewed by User: 是 —— 用户 2026-12-10 原始指令已授权「调用 /blackbox-acceptance-gate 验收，如果 bug 比较难重现，就进行必要的冒烟测试，确保基本功能没有受到影响后，则自动合并并部署」。本契约按该授权的既定前置检查、隔离与证据标准编制，未变更用户要求的范围。
- Approved version/date: 2026-12-10（CST），契约 v1
- Change history:
  - v1 (2026-12-10): 首版，对应 PR #563（分支 `fix/playlist-stale-element-after-click`，提交 `e95e7b0`）。
