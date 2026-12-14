# Acceptance Contract — run33 恢复后黑盒冒烟（无代码变更）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照）
- workflow_id: run33-blackbox-acceptance-recovery-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run33-recovery-smoke/
- source_contract: run33 巡检（`task_e2716f3caec1` / dispatch `ctx_91e739218424`）+ `docs/patrol/run33-health-report.md` + `docs/patrol/run33-patrol-report.md`
- precondition_report: [precondition-report.md](precondition-report.md)
- testing_checklist: [testing-checklist.md](testing-checklist.md)
- execution_report: [execution-report.md](execution-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 确认 `2026-12-14 08:44:11` 停机、`10:08~10:10` 人工恢复之后，远端 UShareIPlay 服务（`1634fc73` / #585）的**基本功能没有受到影响**，并独立给出「恢复动作本身的可观测性缺口」结论。
- Why this matters: 本轮**没有任何代码变更**，不进入修复链；但恢复动作由人工在 Appium 与 run.sh 两个面板执行，日志侧是否能自证“恢复成功 / 期间不可用 / 恢复原因”直接影响后续巡检与告警的可信度。
- Required completion date/context: run33 收尾前完成黑盒验收并给出 PASS/FAIL；归档由下游收尾节点负责。

## Scope
- In scope（纯黑盒只读）:
  - 被测对象：远端 `tony@192.168.8.103` 上运行 `1634fc73`(#585) 的 UShareIPlay 服务（`10:09:50` 起的新进程组）。
  - Appium HTTP、adb 设备链路、进程三元组稳定性、日志健康与业务动作、#585 运行树符号、chat.log 落盘。
  - 两次间隔 ≥60s 的采样（`10:23:50` / `10:25:47` CST）用于稳定性判定。
  - 恢复动作的可观测性（日志/进程侧能证明什么、不能证明什么）。
- Out of scope:
  - 修改源码/配置、重启服务、kill 进程、提交、推送、关闭 issue。
  - 部署后整点 `playlist` 被守护拒绝的生产样本（AC-PROD）。
  - 停机期间 Soul 侧消息/命令是否丢失的服务端对照（无服务进程，无法自日志验证）。
  - Appium 退出根因、Note9 adb/Tailscale 超时根因（属设备/运维侧）。
- Non-goals:
  - 不把巡检报告的结论当作本轮证据；本轮独立取证。
  - 不用注入式命令改变系统状态（不发 `/info` 等），仅读取已发生的业务动作。
  - 不为让 AC 通过而触碰任何远端文件或进程。

## Roles
- User: 项目所有者（经 Orca 协调者下发）。
- Acceptance Coordinator: Orca 协调者（dispatch `ctx_c85f70f862d0`）。
- Development Agent: 无（本轮无代码变更，修复链不启动）。
- Testing Agent: 本验收 worker（worktree 当前 `main`，纯黑盒只读，独立写验收产物）。
- Isolation: dispatch 明确禁止子代理 → **单 worker degraded isolation**；判据仅取自 dispatch 契约与公开可观测面（进程表、Appium HTTP、adb、日志文件、chat.log、运行树 grep）。

## Resources And Preconditions
- Environment: macOS 本机（`herdr 0.9.5`）；远端 `ushare-play-103`（`tony@192.168.8.103`，`ubuntu-24`，uptime 25 周+）。
- Accounts / permissions: 远端仅经 `herdr --machine ushare-play-103 pane run/read`；不 ssh/scp/rsync、不 `session attach`、不 `pane focus`、不 `server stop`、不改远端文件、不重启。
- Credentials / config: 远端 `.venv` 运行树；`config.yaml` 只读；只读 `data/soul_bot.db` 未使用（本轮用日志/chat.log 即可）。
- External systems: Appium `127.0.0.1:4723`、adb server、Soul/QQ 音乐设备；日志目录 `/home/tony/github.com/forchain/logs`。
- Data access: 公开面（进程状态、Appium `/status`、`adb devices`/`getprop`、`UShareIPlay.log`、`chat.log`、源码运行树 grep）。
- Safety limits: 不写远端、不注入命令、不重启、不 kill、不提交/推送/关 issue；所有取数脚本写 `/tmp` 后读回。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC1 | Appium 健康 | `GET /status` = 200，body `value.ready == true`，`build.version == 2.13.1`；`4723` 在监听 | evidence/snapshot-A.txt / snapshot-B.txt、appium-status-A/B.json | pending |
| AC2 | 设备链路 | `adb devices` 两台均 `device`；对两台各跑一次 `timeout 20 adb -s <serial> shell getprop ro.build.version.release`，`rc=0` 且有版本号 | evidence/snapshot-A.txt / snapshot-B.txt | pending |
| AC3 | 服务进程组存活且未二次重启 | 三件套 `bash ./run.sh` / `uv run ushareiplay` / `…/bin/ushareiplay` 均在；间隔 ≥60s 两次采样 PID 与启动时刻一致、`etime` 随采样间隔单调增加（等价于无崩溃-重启） | evidence/snapshot-A.txt / snapshot-B.txt | pending |
| AC4 | 日志健康 | 当前 `UShareIPlay.log` mtime 距采样 <300s；自 `10:10:04` 起 `W=0 E=0 Traceback=0`；恢复段 `Application stopped\|paused` = 0 | evidence/snapshot-A.txt / snapshot-B.txt、recovery-boundary.txt | pending |
| AC5 | 功能性存活（不只是进程活着） | 恢复后 ≥2 类真实业务动作成功：命令通道 `execute_command_messages: 1/1 commands processed`、播放播报 `send_playing_message`、座位/房间流程（重扫/在线用户）。仅 `logger 设置完成`/`Timer manager started` 不算 | evidence/snapshot-A.txt / snapshot-B.txt | pending |
| AC6 | #585 修复语义仍在运行树 | 运行树命中 `domain.py:202` 的 `{"error":…, "rejected": True}` 与 `use_cases.py:261` 的 `and not result.get("rejected")`；恢复段无 `retrying (1/1)`、无 `Playback rejected by song protection` 异常组合 | evidence/snapshot-A.txt / snapshot-B.txt | pending |
| AC7 | 落盘链路存活 | `chat.log` 在恢复（`10:10:04`）后有新的写入记录 | evidence/chat-persistence.txt、snapshot-A/B.txt | pending |
| AC-PROD | 普通用户持歌单 + Timer 整点 `playlist` 拒绝窗口 | 命中拒绝时 `retrying (1/1)` = 0 且 `Playback rejected by song protection` 仍在 | 巡检已确认证据缺口，本轮不判 FAIL | deferred（未命中） |
| AC-OBS | 恢复动作的可观测性（非功能性附加项） | 能从日志/进程独立说明「停机区间、恢复动作、恢复原因」的程度 | evidence/recovery-boundary.txt | observation（不计入 PASS/FAIL） |

## Failure Classification
按 `references/failures-and-remediation.md`：
- AC1–AC7 任一不满足 → `system_defect`，判 **FAIL**，写明「恢复不彻底」还是「代码缺陷」，交协调者另起修复链；本 worker 不自行重启/改码。
- 观测期间服务再次崩溃/停机 → 先取证进程/端口/日志尾部，再 `orca orchestration ask` 协调者。
- 取证工具/路由缺失 → `acceptance_harness_gap`，改用等价公开面并在报告注明。
- AC-PROD 未命中 → `external_dependency_gap` → deferred，明确复核责任与阈值，**不计 FAIL**。
- AC-OBS 缺口 → `observation`，作为独立结论记录，不影响功能裁决。

## Review
- Reviewed by User: Orca 协调者通过 dispatch 授权；worker 模式无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-14 10:22 CST
- Change history:
  - v1.0（2026-12-14）：按 dispatch 的 AC1–AC7 契约建立恢复后黑盒冒烟；追加 AC-PROD（deferred）与 AC-OBS（观察项）。
