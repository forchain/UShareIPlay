# Acceptance Contract —— 补漏锚点不再占 CRITICAL 频道

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- skill_version: 2026-11-19
- workflow_id: blackbox-2026-12-11-backfill-anchor-log-level
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-backfill-anchor-log-level/
- source_contract: 本文件
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-11-backfill-anchor-log-level/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal

- **User-visible outcome**：服务日志的最高频道（CRITICAL）不再被「聊天补漏锚点」这种非错误日志占满；真正的异常仍然一眼可见。
- **Why this matters**：本轮巡检发现远端 24 小时日志里 `[C]_scan_missed_history` 约 90 条，占 CRITICAL 频道 ~90%，内容全是「没扫到东西时锚点在哪儿」——它们不是错误，是排查线索。按 AGENTS.md 的日志静默铁律，INFO/CRITICAL 只留给真实行为触发（座位/用户变更、解析命令、进退房、弹窗交互、错误异常）。线索淹在最高频道，真出事时反而看不见。
- **Required completion date/context**：本轮例行巡检（run 18）；验收通过即 squash 合并并部署到远端。

## Scope

- **In scope**：
  - 候选构建：分支 `fix/backfill-anchor-log-level` @ `eebeb526`（工作副本 `/Volumes/Data/github.com/forchain/UShareIPlay-patrol-run18`）
  - 远端机 `ushare-play-103`（192.168.8.103）上运行的候选构建
  - 公共观察面：远端服务日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log`、herdr 面板输出、进程观测、命令投递口、Appium 只读 HTTP
- **Out of scope**：
  - 补漏的扫描逻辑、派发逻辑、去重逻辑本身（候选未改动，AC 只验「行为不变 + 频道归位」）
  - 座位确认失败（`confirm_seat: Failed to find confirm button`）——那是前两轮已记录在案、明确未修的既有失败面，不在本轮范围
  - Appium 服务本身、远端机器专属的 ` M appium.sh`（机器专属本地改动，不并入共享仓库）
- **Non-goals**：不为「让 CRITICAL 更好看」而改动任何业务判定逻辑。

## Roles

- **User**：巡检指令的拥有者；本轮已在例行巡检指令中预授权「验收 → squash 合并 → 部署」。
- **Acceptance Coordinator**：本会话（巡检协调者）。负责合同、门槛、路由、裁决。
- **Development Agent**：本会话（巡检协调者兼任开发），产出 `eebeb526`。
- **Testing Agent**：独立子 Agent（与开发分离的会话）。只读合同 / 前置报告 / 清单三份产物 + 公共观察面，不读 `src/`、diff、PR 讨论、实现笔记。

## Resources And Preconditions

- **Environment**：远端机 `ushare-play-103`（192.168.8.103），Linux 桌面 + Appium 2.13.1 + 真机 `goldens-galaxy-note9.tail70818.ts.net:5555`（`cn.soulapp.android`，Android 10）；房间 `FM15321640`
- **Accounts / permissions**：房间账号 `Joyer`（房主 / 机器人自身）；herdr 远端机器 `ushare-play-103` 已登记并可用
- **Credentials / config**：`config.local.yaml`（元素覆盖，run.sh 自动链接）；远端 `appium.sh` 为机器专属本地改动（tailscale 主机名），保持原样
- **External systems**：Soul App（真机）、QQ 音乐 App（真机）、Appium server `127.0.0.1:4723`
- **Data access**：远端服务日志（只读）、Appium 只读 HTTP（`/status`、`/sessions`、`/source`）、命令投递口 `.agent/commands/*.cmd`
- **Safety limits**：
  - 只允许静默（`/` 前缀）命令投递
  - 不改房间设置、不停 Appium、不改远端仓库内容（除本轮部署所需的一次分支切换）
  - 不动真人在座座位（座位观察只读）
- **Precheck Status**：passed
- **Precondition Check Report**：[precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | 被测构建就是候选提交 | 远端 `git log --oneline -1` / `branch --show-current` / `status --short` | 远端 HEAD = `eebeb526`，分支 = `fix/backfill-anchor-log-level`，`status --short` 只有机器专属的 ` M appium.sh` | pending |
| AC-002 | CRITICAL 频道不再被补漏锚点占用 | 观察窗口内候选日志 `[C]_scan_missed_history` 计数 = 0；改前基线日志里同一签名计数 > 0 | 候选日志里搜不到 `[C]_scan_missed_history`，改前基线文件里搜得到 | pending |
| AC-003 | 线索没有丢，只是降级 | 观察窗口内候选日志 `[D]last_chat=` 出现 ≥ 1 次 | 候选日志里有 `[D]last_chat=`，与改前基线的 `[C]last_chat=` 一一对应 | pending |
| AC-004 | 基本功能没坏 | 进程观测（窗口首尾 PID 不变）、静默 `/info` 真实答复、Appium `/status` ready + `/sessions` 在线、`[source]` 可读、窗口内无新增 `[E]` 签名 | 面板进程信息 + 服务日志里的真实答复 + Appium 只读快照 | pending |

### 判据说明（相对口径）

- AC-002 的基线是**改前构建的日志文件**（部署候选时由日志轮转留下的 `UShareIPlay_2026-12-11_20-23-*.log`，内容为旧构建 16:20→20:22 的输出），不是绝对值口径：绝对值口径会把旧构建的既有行为算到候选头上。
- AC-004 的 `[E]` 判据同样用相对口径：窗口内不得出现改前基线里没有的**新签名**；既有签名的出现次数不高于对照不阻断本轮（与 `2026-12-11-seat-panel-reason-surfaced` 的口径修订一致）。
- AC-002/AC-003 的观测窗口至少覆盖一次补漏扫描（基线里该扫描约每 10~15 分钟一次，房间有消息时触发）。

## Failure Classification

按 [`references/failures-and-remediation.md`](https://github.com/forchain/UShareIPlay) 的分类表处理每个例外（见 skill 目录 `references/failures-and-remediation.md`）。

### 口径修订 A（Coordinator，2026-12-11 21:18，验收进行中）

| 项 | 内容 |
| --- | --- |
| 修订对象 | AC-003 / TEST-003 的闭合方式，以及本轮的 cycle acceptance 条款 |
| 修订原因 | Testing 首轮观察窗口（20:32:49 → 21:12:41，39.9 分钟）内**一次补漏扫描都没发生**：候选日志在任何级别都没有 `last_chat=` 行。补漏扫描只在「聊天窗口对齐失败」（房间出现新消息把旧窗口顶出视野）时触发，空窗是房间安静所致 —— 改前基线自身的扫描间隔最大 45.8 分钟、开局空窗 38.4 分钟，候选约 47 分钟空窗只比基线最大空窗多约 1 分钟，与候选构建无因果关系。 |
| 修订后判据 | AC-003 允许两种闭合方式：**(a)** 延长窗口后观察到一次补漏扫描 → 候选日志出现 `[D]_scan_missed_history` → `passed`；**(b)** 延长窗口后仍无扫描 → 记 `skipped_force_majeure`（环境性：房间无消息，触发器不发生），按本节 cycle acceptance 条款裁决。 |
| cycle acceptance 条款 | 本轮允许在「全部必需项均为 `passed` 或 `skipped_force_majeure`，**且** AC-002 与 AC-004 的冒烟全部通过」时给出 `accepted` 并附显式标注。AC-003 的跳过不得掩盖任何新增 `[E]` 签名、进程重启或功能退化 —— 这些一律由 AC-004 独立把关。 |
| 授权来源 | 用户例行巡检指令第 5 条：「如果 bug 比较难重现, 就进行必要的冒烟测试，确保基本功能没有受到影响后, 则自动合并并部署」。本次修订把「难以重现」的判定条件与冒烟范围写死，避免判据随取哪份日志漂移。 |
| 未修订 | AC-001、AC-002、AC-004 的判据一律不动；AC-004 的 `[E]` 相对口径不变。 |

### 口径澄清 B（Coordinator，2026-12-11 21:18，验收进行中）

窗口内出现的 `[W]_playlist_enter: Failed to query music in playlist`（QQ 音乐搜索入口 `search_entry` 20 秒内找不到）经历史核对属**既有失败面**，不是候选引入：

- 全量日志历史里同一签名 208 次，最早 2026-11-25；同一 21:00 时段在 12-01、12-02、12-03、12-11 各失败过一次（12-10 20:35 亦有）—— 时段相关、间歇出现。
- 基线窗口内 17:31 / 18:00 / 19:00 三次同类命令成功，候选 21:00 失败；两次尝试由代码自身重试 1 次后如实报错（「Failed to play playlist, because Failed to query music playlist」，静默）。
- `/info` 答复里「播放模式: 未知 / 暂无活跃歌单」是这次查询失败的下游结果，不是候选的行为退化。

该项按既有失败面记录：不计入 AC-004 失败，也不作为本轮修复对象（本轮 Scope 只含日志级别）。

## Review

- **Reviewed by User**：用户例行巡检指令预授权 —— 「调用 /blackbox-acceptance-gate 验收……则自动合并并部署」
- **Approved version/date**：2026-12-11（approved，用户例行巡检指令预授权：验收 → squash 合并 → 部署）
- **Change history**：
  - 2026-12-11 初版（Coordinator）
