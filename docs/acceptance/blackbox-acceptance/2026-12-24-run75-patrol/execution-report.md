# Execution Report — run75 Patrol Fix (PR #624)

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run75-patrol-accept
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/
- source_contract: acceptance-contract.md
- governed_by_contract_version: v1.0

## Run Summary
- Run status: **PASS-with-DEFER**
- Started at: 2026-12-24T09:42:12+08:00
- Ended at: 2026-12-24T09:47:45+08:00
- Timezone: CST (UTC+08:00)
- Command/interface: `herdr --machine ushare-play-103 pane list/read/run` (read-only on `w1:p9`), local `uv run pytest`, local offline differential probes
- Environment/account scope: Local PR #624 worktree `fix/appium-reinit-backoff-log-dedup` (`98991c9`) + remote `tony@192.168.8.103` running pre-deploy `3081bc5`
- Safety limits: Zero restarts, zero deploys, zero remote mutations, zero `glob artifacts/2026*`
- Isolation mode: **degraded** (sub-agents prohibited by dispatch brief; offline probes and remote evidence recorded independently)
- Agent allocation and closure: Single worker (`task_678bc5fa6352` / `ctx_b48676e18261`), no sub-agents spawned.

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-001 | TEST-001 | `appium.sh` `adb connect` & ADR-0014 non-blocking design | **passed** | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap1.txt` |
| AC-002 | TEST-002 | `_init_driver:474` 25s storm mitigation & post-recovery zero recurrence | **passed (offline) / DEFER (live outage)** | `evidence/offline-probes-and-tests.txt`, `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` |
| AC-003 | TEST-003 | `status.json` restored & healthy | **passed** | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` |
| AC-004 | TEST-004 | Basic functionality smoke (service, Appium, adb, locks, chat, playback/command) | **passed** | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt`, `evidence/remote-diag-tb-lock.txt` |
| AC-005 | TEST-005 | Two snapshots ≥5m apart confirm continuous progression | **passed** | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` |
| AC-006 | TEST-006 | Deferred items & `AC-CONTENTION` audit | **passed** | `evidence/remote-snap1.txt`, `evidence/remote-snap2.txt` |

## Evidence Sections

### AC-001 / TEST-001 — Appium 启动链路 (`appium.sh`)
- **判定**: **passed（已证实）**
- **证据**:
  - `appium.sh:222-224` 明确调用 `adb_connect_once "$DEVICE_ENDPOINT" "$RECONNECT_CONNECT_TIMEOUT_SECONDS"`；首次失败仅打印 `[adb-watchdog] initial connect failed ... (continuing)`，符合 ADR-0014 / PR #616 设计（`tests/test_appium_script.py::test_initial_connect_failure_does_not_block_appium_launch` PASSED）。
  - 远端 `adb devices -l` 显示 `goldens-galaxy-note9.tail70818.ts.net:5555 device ... transport_id:62` 与 `emulator-5554 device`。
  - 47/47 定向 pytest 通过（`5.03s`）。

### AC-002 / TEST-002 — 周期性 `_init_driver:474` ERROR 与退避/去重
- **判定**: **passed（离线探针 + 恢复后 0 复发，已证实）；真机长停机路径 DEFER（难复现 / 未验证）**
- **前后对比与实测时间戳**:
  - **修复前故障窗（远端 `3081bc5`）**：`12-24 05:49:14 .. 09:17:43` 共 `510` 条（`474=500`, `492=10`），最后 5 条：`09:16:04`, `09:16:30`, `09:16:54`, `09:17:19`, `09:17:43`（锁定 ~25s 周期）。
  - **恢复后窗口（`09:18:17 .. 09:47:45`，约 29.5 分钟）**：`_init_driver:474/492` = **`0`**；`events.jsonl` 非 INFO = **`0`**。
- **离线差分探针（PR #624 `98991c9`）**:
  - 模拟 12,437s（3h27m）连续停机：基线线性退避 `506` 次（稳态 `24.0s`）→ 修复版指数退避 `109` 次（`1->2->4->8->16->32->64->120s` 封顶），**降幅 78.5%**；恢复成功后 `_consecutive_failures` 清零。
  - 模拟连续 500 次相同 `Connection refused` + 1 次签名切换：仅输出 **1 条 ERROR + 1 条汇总 INFO（抑制 499 次）+ 1 条新签名 ERROR**。
- **未验证说明**：**该缺陷难复现，修复路径未被真机演练**（远端仍运行未修复 `3081bc5`，且生产房间禁止人为关停 Appium 制造 3h27m 停机）。

### AC-003 / TEST-003 — `status.json` 恢复与健康态
- **判定**: **passed（已证实）**
- **路径说明**：根目录 `./status.json` 为 `False`（预期，实际位于当前 run 目录 `artifacts/20261223-212900-1f3d8d2d/status.json`）。
- **Snap1 (`09:42:10`) → Snap2 (`09:47:45`)**：均为 `foreground_app: Soul`, `soul_ui_state: InChatReady`, `anchors: ["message_content", "input_box_entry"]`, `ui_lock: unlocked`, `queue_size: 0`, `FM15321640`, `timers_running: true`。

### AC-004 / TEST-004 — 基础功能冒烟
- **判定**: **passed（已证实）**
- **进程与服务**：SharePlay `1114429/1114463/1114466`、Appium `1354236/1354252/1354254`（`HTTP=200`, `ready: true`, `2.13.1`）。
- **在线链路**：`chat.log` `09:40:17` AI 正常回复用户 `𝐎𝐫𝐞𝐨.！🍪`；`UShareIPlay.log` `09:41:28..29` `/skip` 命令成功切歌且静默抑制公屏消息。
- **Traceback 核实**：`MAIN_LOG_COUNTS` 显示 `TB=2`，已逐行定位为 **`12-24 05:49:12` 故障起点**（line 3977 / 4003 `_perform_swipe:299`），因格式为内联 `Error performing swipe: Traceback` 导致此前仅匹配行首的脚本漏计；**恢复后新增 TB = `0`**。
- **`ui_lock` 平衡（Snap2 全量）**：`chat_backfill 56/56`, `command 65/65`, `event 74/74`, `seat_auto_invite 28/28`, `seat_check 13/13`, `seat_expansion 22/22`, `seat_inspect 12/12`（100% 配平）。

### AC-005 / TEST-005 — 双快照（间隔 5m33s）连续推进验证
- **判定**: **passed（已证实）**
- `MAIN_LOG_BYTES`: `663,051` → `669,018`（+5,967 B），`MAIN_LOG_LINES`: `8,412` → `8,475`（+63）
- `EVENTS_LINES`: `49,540` → `50,068`（+528 INFO，+0 非 INFO）
- `CHAT_LOG_BYTES`: `18,502` → `18,954`（+452 B）
- `W`: `72 → 72`（+0）；`E`: `516 → 516`（+0）；`TB`: `2 → 2`（+0）；`_init_driver_after_091817`: `0 → 0`

### AC-006 / TEST-006 — 遗留 DEFER 与资源争用纪律复核
- **AC-CONTENTION（已遵守并量化）**：Snap1 `dirs_scanned=1 bytes_events=11,395,986 elapsed_s=0.744 maxrss_kb=13,268`；Snap2 `dirs_scanned=1 bytes_events=11,514,045 elapsed_s=0.709 maxrss_kb=13,180`。未全量 `glob artifacts/2026*`。
- **AC-LIVE**：资料卡关闭/公屏发送/`Cannot seat`/57 字符 — **未触发 / 未验证**（本轮验收窗口内未执行入座发消息操作）。
- **AC-PROD**：部署后运行态连续性 — **部分通过**（恢复后 29.5m 零新增 W/E/TB，PR #624 尚未部署到远端）。
- **D4 / M1 / W2**：`driver.request_timeout=500`, `recovery.failed=510` 全部来自 `05:49–09:17` **Appium 服务层停机**（`Terminated`），**与 PR #616 的 adb 传输层看门狗属两类不同事件**，恢复后两者均 0 复发。
- **run73-DEFER-1**（Orca `identity_unproven` 残留 dispatch）：**未验证**（未触碰 Orca 运行时）。
- **run74-DEFER-2**（QQ 音乐「猜你喜欢」卡片 XML dump）：**未验证**（不切前台打扰线上房间）。
- **run74-DEFER-3**（`daily` 副标题兜底与 `daily_topic` XPath）：**未复现误切 / 未验证**。
- **run74-DEFER-4**（Soul UI 肉眼截图核对）：**未验证**（无截图动作）。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 12-24 05:49:12 | AC-004 | 2 inline Tracebacks (`_perform_swipe:299`) | Historical pre-recovery crash cluster | Verified 0 new TB after `09:18:17` | Clean across 5m33s Snap1→Snap2 | Closed (pre-recovery) |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 09:42:12 | Acceptance Worker | Remote Snap1 on `w1:p9` | RES-002..007, AC-003..005 | OK | `evidence/remote-snap1.txt` |
| 09:42:40 | Acceptance Worker | Remote TB & `ui_lock` diagnostic | AC-004 | 2 pre-recovery TB, locks balanced | `evidence/remote-diag-tb-lock.txt` |
| 09:42:51 | Acceptance Worker | Targeted pytest + offline backoff & log dedup probes | AC-001, AC-002 | 47/47 passed; -78.5% retries; 500→1E+1I | `evidence/offline-probes-and-tests.txt` |
| 09:47:45 | Acceptance Worker | Remote Snap2 on `w1:p9` (+5m33s) | AC-005, AC-006 | +528 INFO events, +0 W/E/TB | `evidence/remote-snap2.txt` |

## Final Decision
- **Accepted**: AC-001, AC-003, AC-004, AC-005, AC-006, AC-002 (offline & post-recovery)
- **Failed**: None
- **Blocked/reopened**: None
- **Deferred (not live-exercised)**: AC-002 live long Appium outage on deployed PR #624; legacy `AC-LIVE`, `run73-DEFER-1`, `run74-DEFER-2~4`.
- **Recommendation**: **GO**（可合并 PR #624 并部署到 `ushare-play-103`）。
