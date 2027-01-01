# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run82-acceptance-2027-01-01
- skill_run_root: docs/acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/
- source_contract: docs/patrol/run82-patrol-report.md
- precondition_report: docs/acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立黑盒验证线上运行构建 `95249d4`（PR #628）在 run82 无改动轮下基础功能完好，且 run81 两项修复（DEF-81-1 / DEF-81-2）在真实运行态下生效、观察项无回归，给出可追溯的 PASS / FAIL / PASS-with-DEFER 判定及 GO / NO-GO 建议。
- Why this matters: 本轮无修复代码、无 PR、无待部署变更；需通过外部可观测证据确认「基本功能没有受到影响」，方可进入收尾归档。
- Required completion date/context: 2027-01-01（run82 巡检轮，`run_c18af62f0cf5`）。

## Scope
- In scope:
  - 部署构建一致性（远端 `HEAD` / `origin/main` / tag / `git status` / `artifacts/` 最新 run 目录）
  - 基础功能冒烟（服务进程、Appium `/status`、adb + Tailscale、`status.json`、验收窗口内主业务链路推进、日志健康、定时器、资源稳定性两次采样 ≥5 分钟）
  - run81 两项修复独立复验（DEF-81-1 `home_nav` 回退点击、DEF-81-2 同用户已占座日志降级）
  - 观察项复核（OBS-82-1、OBS-81-3、OBS-81-2、OBS-81-1）
- Out of scope:
  - 修改产品代码、提交 PR、合并、部署、重启服务
  - 投递 `/timer start` / `/timer stop` 或 `: ` 前缀命令
  - 清理历史 `/tmp/run*` 或触碰遗留 `?? 200/260/300`
- Non-goals:
  - 不强行复现低频或瞬态 UI 超时（如 `acc` 菜单超时）；不因未触发而宣称「已修复」。

## Roles
- User: 巡检目标与裁定所有者（本轮无改动验收授权由编排者传达，yolo 等价不暂停等待人工审批）
- Acceptance Coordinator / Testing Agent: Antigravity worker（`task_7a3fdcf3941d` / `ctx_fe17bfedebf9`）
- Development Agent: 不需要（本轮无代码变更）
- Isolation note: Sub-agent isolation unavailable (task prohibits spawning sub-agents); executed as strict read-only black-box evaluation against public/external runtime surfaces only (`herdr`, `git`, `ps`, `/proc`, Appium `/status`, `adb`, `tailscale`, `status.json`, logs). No product source code or diffs modified.

## Resources And Preconditions
- Environment: 远端 `tony@192.168.8.103`（herdr machine `ushare-play-103`），仓库 `/home/tony/github.com/forchain/UShareIPlay`，日志 `/home/tony/github.com/forchain/logs/`
- Accounts / permissions: herdr 只读安全面板 `w1:p9`（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）
- Credentials / config: 不读取或修改密钥；不触碰 `config.local.yaml` / `data/room_state.json`
- External systems: Appium `http://127.0.0.1:4723/status`、adb、`tailscale status`
- Data access: 仅显式读取 `UShareIPlay_2026-12-31_09-32-01.log` 与 `UShareIPlay.log` 及最新 `artifacts/<latest>/status.json`（禁止全量 glob `artifacts/2026*`）
- Safety limits: 禁止 `ssh`/`scp`/`rsync`；禁止向 `./appium.sh` / `./run.sh` / `tail -f` / `sqlite_web` / `watch` 面板注入；禁止重启服务；禁止投递公屏命令或 `/timer` 命令
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | 部署构建一致性 | 远端 `HEAD == 95249d4 == origin/main`，`git status --short` 仅遗留 `?? 200/260/300`，`git tag --points-at HEAD` 为空，最新 `artifacts/` 与启动日志匹配 | `evidence/snapshot1.out` | passed |
| AC-002 | 服务在线与探活（Appium/adb/Tailscale） | SharePlay 三件套 PID 与 Appium 三件套 PID 稳定在线；Appium `/status` HTTP 200 + `ready:true`；`adb devices -l` 双设备；Tailscale `active; direct` | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed |
| AC-003 | 房间与运行时状态 | `status.json` 显示 `InChatReady`、锚点 `['message_content','input_box_entry']`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current==party_id_target`、`timers_running=true` | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed |
| AC-004 | 主业务链路推进 | 两次快照间隔 ≥5 分钟，`UShareIPlay.log` 新增真实事件驱动 INFO（如 `send_playing_message` / `send_message` / `edit_row` / `ensure_chat_window_closed`） | `evidence/snapshot2.out` | passed |
| AC-005 | 日志健康 | 验收窗口内 `Traceback=0`、`Application stopped=0`，24h 窗口 `logger 设置完成=2`，记录 `[E]`/`[W]` 实测计数 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed |
| AC-006 | 定时器状态 | 24h 窗口整点 `_trigger_timer` 实测；若验收窗口未跨整点则标「未到整点 → 未验证」 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | skipped_untriggered |
| AC-007 | 资源稳定性 | 间隔 ≥5 分钟两次采样，SharePlay 关键进程 `Threads` / `TOTAL_FD` / `SOCK_FD` / `VmRSS` 零增长 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed |
| AC-008 | DEF-81-1 独立复验 | 24h 日志中 `Clicked home_nav to reveal QQ Music search entry` 命中且紧随找到 `search_entry`；`Search entry not found` = 0；验收窗口单独标注是否触发 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed (24h verified; accept window untriggered) |
| AC-009 | DEF-81-2 独立复验 | 24h 日志中 `[E] ... is already in seat N` = 0；`[I]_handle_occupied_seat:1306 ... is already in seat N, skipping` 实测命中并附样本；验收窗口单独标注是否触发 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed (24h verified; accept window untriggered) |
| AC-010 | 观察项回归复核 | 实测 `OBS-82-1`（`ensure_release_date` 500）、`OBS-81-3`（`scroll_container_until_element` 达最大滑动）、`OBS-81-2`（`No occupant for seat N`）、`OBS-81-1`（断链 0）在 24h 与验收窗口的计数 | `evidence/snapshot1.out` + `evidence/snapshot2.out` | passed (defer-watch) |

## Failure Classification
按 `blackbox-acceptance-gate` 规范对异常分类：区分「已证实（证据来自本次独立采样）」「推断」「未验证（窗口未触发或未跨整点）」。

## Review
- Reviewed by User: 编排者代为授权（yolo 等价无改动轮验收）
- Approved version/date: v1.0 / 2027-01-01
- Change history:
  - v1.0 (2027-01-01): 初始契约，基于 `run82-patrol-report.md` 与 `run82-health-report.md` 建立。
