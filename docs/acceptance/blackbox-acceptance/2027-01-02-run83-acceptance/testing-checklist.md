# Testing Checklist

- skill_id: blackbox-acceptance-gate
- workflow_id: run83-acceptance-2027-01-02
- mode: existing-implementation (no-change round, read-only black-box)
- approval_note: This contract is governed by blackbox-acceptance-gate. Run root: `docs/acceptance/blackbox-acceptance/2027-01-02-run83-acceptance/`.

| Item ID | Gate | Purpose | Setup / Allowed Surface | Public Actions | Expected Observable Result | Evidence Path | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TC-001 | AC-001 | 核对远端部署提交一致性 | `w1:p9` 仓库 shell（只读 `git`、`artifacts/` 目录名） | `git rev-parse HEAD`/`origin/main`/`tag`/`status --short` 及最新 `artifacts/` | `HEAD == origin/main == 95249d4`，`status` 仅 `?? 200/260/300`，tag 为空，运行目录 `20261231-093208-8badd391` | `evidence/snapshot1.out` | passed |
| TC-002 | AC-002 | 核对服务进程与设备探活 | `w1:p9`（只读 `ps`、`curl`/urllib、`adb`、`tailscale`） | S1 与 S2 各采一次进程、`/status`、`adb devices -l`、`tailscale status` | PIDs 恒定在线；Appium HTTP 200 + `ready:true`；adb 双设备在线；Tailscale `active; direct` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed |
| TC-003 | AC-003 | 核对房间与运行时状态 | 显式读取最新 `status.json` | S1 与 S2 读取同一最新 `status.json` | `InChatReady`、锚点 `['message_content','input_box_entry']`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current==party_id_target`、`timers_running=true` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed |
| TC-004 | AC-004 | 确认主业务链路在验收窗口持续推进 | `UShareIPlay.log`（仅 S1..S2 新增行） | 记录 S1 基线行号 `20355` 与时刻 `09:14:44`，间隔 ≥5 分钟后扫描新增行 | 新增真实事件驱动 INFO（如 `send_playing_message` / `send_message` / `edit_row`） | `evidence/snapshot2.out` | passed |
| TC-005 | AC-005 | 确认日志健康（无崩溃/异常） | `UShareIPlay.log`（24h 窗口 + 验收窗口 + 完整启动行） | 统计 `[D]/[I]/[W]/[E]/[C]`、`Traceback`、`Application stopped`、`logger 设置完成` | 验收窗口 `Traceback=0`、`Application stopped=0`；完整文件 `logger 设置完成=2`（24h/验收窗口未重启故为 0） | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed |
| TC-006 | AC-006 | 确认定时器触发状态 | `UShareIPlay.log`（24h 窗口 + 验收窗口） | 统计 `_trigger_timer` 与 pause/resume；判断验收窗口是否跨整点 | 24h 正常触发整点记录清晰；若验收窗口未跨整点则标 `skipped_untriggered` | `evidence/snapshot1.out`, `evidence/snapshot2.out` | skipped_untriggered |
| TC-007 | AC-007 | 确认资源稳定性（≥5 分钟两次采样） | `/proc/<pid>/status` + `/proc/<pid>/fd` | 对比 S1（`09:14:44`）与 S2（≥ `09:19:44`）的 `Threads`/`TOTAL_FD`/`SOCK_FD`/`VmRSS` | SharePlay `764420` 零增长；`node appium` `1668915` 平稳 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed |
| TC-008 | AC-008 | 独立复验 DEF-82-1（PR #628 `home_nav` 回退） | `UShareIPlay.log`（严格匹配 marker） | 检索 `Clicked home_nav to reveal QQ Music search entry` 及前后行与 `Search entry not found` 计数 | 严格区分 24h 窗口、同运行早先日志（`12-31 11:55:37`）与验收窗口，不得误用 `navigate_to_element:105` | `evidence/snapshot1.out`, `evidence/def82_1_context.out`, `evidence/snapshot2.out` | passed (same-run; 24h & accept untriggered) |
| TC-009 | AC-009 | 独立复验 DEF-82-2（PR #628 自占座日志降级） | `UShareIPlay.log` | 检索 `[E] ... is already in seat` 与 `[I]_handle_occupied_seat:1306 ... is already in seat` | `[E]` = 0；24h `[I]` 实测命中并给出样本；验收窗口单独标注是否触发 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed (24h; accept untriggered) |
| TC-010 | AC-010 | 观察项回归复核（OBS-82-1/81-3/81-2/81-1） | `UShareIPlay.log`（24h + 验收窗口） | 分别统计 4 项在 24h 与验收窗口的计数及业务影响 | 验收窗口无断链回归；OBS 计数如实记录并区分已证实/推断/未验证 | `evidence/snapshot1.out`, `evidence/snapshot2.out` | passed (defer-watch) |
