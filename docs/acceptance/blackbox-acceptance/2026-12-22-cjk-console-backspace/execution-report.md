# Execution Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run_72cjkfix
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-22-cjk-console-backspace/
- source_contract: Issue #618 / PR #619 (fix/cjk-console-backspace-delete)
- governed_by_contract_version: v1.0

## Run Summary
- Run status: **PASS (GO with documented DEFER items)**
- Started at: 2026-12-22T14:59:30+08:00
- Ended at: 2026-12-22T15:07:42+08:00
- Timezone: CST (UTC+08:00)
- Command/interface: 本地独立 PTY 探针 `probes/cjk_backspace_probe.py`、共享 `.venv` pytest、`herdr --machine ushare-play-103` 只读面板 `w1:p9`
- Environment/account scope: macOS（Python 3.13.3 + libedit readline）本地验收 + 远端 `tony@192.168.8.103` 只读健康快照
- Safety limits: 零代码修改、零合并/部署、零向服务面板注入文本、零全量 `artifacts/2026*` glob
- Isolation mode: **degraded isolation mode**（任务禁止启动子 agent，且任务要求先读 `docs/patrol/run72-fix-report.md` 并驱动 `RuntimeLoop._console_input()`；独立探针重新实现，未复用修复节点测试文件）
- Agent allocation and closure: 单 worker `task_81692780a712`（antigravity），未启动子 agent

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-001 | TEST-001 | 单次中文退格整字删除（3 条 `_console_input()` 路径） | **passed**（已证实） | AC-001 / AC-002 / AC-003 |
| AC-002 | TEST-002 | 连续两次中文退格删除两个完整中文字符 | **passed**（已证实） | AC-001 / AC-002 / AC-003 |
| AC-003 | TEST-003 | 红绿对照（未修复 `76e852c` 失败 vs 已修复 `308b26d` 通过） | **passed**（已证实） | AC-001 / AC-002 / AC-003 |
| AC-004 | TEST-004 | `!stop` 命令与 `ConsoleLogMuter` unmute 语义无回归 | **passed**（已证实） | AC-004 |
| AC-005 | TEST-005 | 全量 pytest 回归 | **passed**（已证实） | AC-005 |
| AC-006 | TEST-006 | 远端只读健康复核（间隔 7m14s 双快照） | **passed**（已证实） | AC-006 |
| AC-007 | TEST-007 | 真实服务面板人工输入中文 + 退格及部署后新构建复核 | **deferred**（未验证） | AC-007 |

## Evidence Sections

### AC-001 / AC-002 / AC-003（独立 PTY 探针红绿对照）
- Purpose: 驱动真实的 `RuntimeLoop._console_input()` 三条 `input()` 路径（`direct_input` / `command_prompt` / `console_mode_prompt`），验证单次退格（`E6 9C 9F`=期、`E6 98 A8`=昨、`测试中文`->`测试中`）与双次退格（`Comm期昨` + `0x7f 0x7f` -> `Comm`），并在未修复基线 `76e852c` 上做对照。
- Control method: **使用 `git show 76e852c:src/ushareiplay/bootstrap/runtime_loop.py` 提取未修复源码到临时目录**，由同一个独立探针脚本通过 `importlib.util.spec_from_file_location` 动态加载并驱动 `RuntimeLoop._console_input()`；修复态则直接从当前 worktree `src/ushareiplay/bootstrap/runtime_loop.py` 导入。探针显式打印 `inspect.getfile(RuntimeLoop)`、`had_readline_before`、`has_readline_after`、`codepoints`。
- Note on test bytes: 任务书示例写 `E6 9C 9F = 昨`（实际 `E6 9C 9F` = `期` / `U+671F`，`E6 98 A8` = `昨` / `U+6628`）；探针同时覆盖两个字。
- Observed vs Expected:
  - **未修复 (`76e852c`, `evidence/probe-unfixed.txt`)**: **3/15 passed, 12 failed (`EXIT=1`)**。三条路径全部 4 个退格用例均返回 `U+FFFD`（`'Comm'`, `'Comm期'`, `'测试中'`），`readline_before=False readline_after=False`。仅 3 个 `!stop` 用例通过。
  - **已修复 (`308b26d`, `evidence/probe-fixed.txt`)**: **15/15 passed, 0 failed (`EXIT=0`)**。三条路径全部 5 个用例均精确匹配期望值，`fffd=False`，`readline_before=False readline_after=True`，`muted_after=False`。
- Pass/fail basis: 外部可观测返回串、Unicode 码点序列与 `U+FFFD` 检查，且红绿对照严格反转。
- Residual risk: 本地为 macOS + libedit readline；Linux 生产环境为 GNU readline（见 AC-007）。

### AC-004（Console 定向回归与 Muter 语义）
- Evidence: `evidence/pytest-console.txt` — `32 passed in 1.38s`（`EXIT=0`），覆盖 `test_console_input_backspace.py`、`test_console_command_priority.py`、`test_console_log_muter.py`、`test_console_reload_command.py`。同时独立探针 `command_prompt` 路径确认退出后 `is_muted() is False` 且 `!stop` 正常入队。

### AC-005（全量 pytest 回归）
- Evidence: `evidence/pytest-full.txt` — `3388 passed in 327.21s (0:05:27)`（`EXIT=0`），与修复报告的 `3388 passed in 328.62s` 独立复核一致。

### AC-006（远端只读健康复核）
- Evidence: `evidence/remote-snapshot-1.txt`（`15:00:28+08:00`）与 `evidence/remote-snapshot-2.txt`（`15:07:42+08:00`，间隔 **7m14s**）。
- Observed:
  - HEAD `2fac9ac0` / tag `v0.358.3` / branch `main`（部署前基线）。
  - 核心 PIDs `133784` (`./run.sh`)、`133811` (`uv`)、`133814` (`ushareiplay`)、`134342` (`appium`) 全程存活未重启。
  - Appium `/status` 两次均 HTTP 200 `ready:true`（2.13.1）。
  - `adb devices` 两次均为 `emulator-5554` (`device`) + `goldens-galaxy-note9.tail70818.ts.net:5555` (`device`)。
  - `status.json` 收敛于 `Soul/InChatReady`，`ui_lock: unlocked`，`queue_size: 1 → 0`，`party_id_current == party_id_target == FM15321640`，`timers_running: true`。
  - 主日志 `../logs/UShareIPlay.log` 持续增长（`469549 → 474239` B）；尾部 2000 行 `W=4 E=2 C=16 TB=0`。
  - `events.jsonl` 非 INFO 计数稳定不变：`{'ERROR': 8, 'WARNING': 4}`（`driver.reinit.error: 4`, `recovery.failed: 4`, `driver.reinit.start: 4`），7m14s 内零新增。

### AC-007（未验证 / DEFER）
- 状态：**deferred（未验证）**。
- 原因：
  1. 远端 `./run.sh` / `./appium.sh` / `tail -f` 服务面板禁止注入文本（stdin 会被机器人转发成 Soul 房间聊天消息，run22 事故）。
  2. PR #619 尚未合并与部署，生产仍运行 `v0.358.3`（`2fac9ac0`）。
- 人工复核路径：下游部署完成后，由人工在远端 Linux 服务面板（GNU readline）手工输入中文并连续按退格键，确认整字删除且无 `` 残片。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 15:01 | Probe 编写调试 | 初版 `REPO_ROOT` 误写 `parents[4]` 导致导入了主仓而非当前 worktree | 探针自身缺陷（非产品缺陷） | 修正为 `parents[5]` 并打印 `inspect.getfile(RuntimeLoop)`；补 `sys.modules["runtime_loop_under_test"] = mod` 以支持 `from __future__ import annotations` | 重跑 `unfixed` 3/15（红）、`fixed` 15/15（绿） | 已解决 |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 14:59 | Testing Agent | 读取技能、修复报告、`runtime_loop.py` 与 PR #619 元数据 | Precheck | passed | `precondition-report.md` |
| 15:00:28 | Testing Agent | 远端只读快照 #1（`w1:p9`） | AC-006 | passed | `evidence/remote-snapshot-1.txt` |
| 15:01 | Testing Agent | 运行 console 定向回归 | AC-004 | 32 passed | `evidence/pytest-console.txt` |
| 15:02 | Testing Agent | 运行独立 PTY 探针红绿对照 | AC-001/002/003 | unfixed 3/15, fixed 15/15 | `evidence/probe-unfixed.txt`, `evidence/probe-fixed.txt` |
| 15:07:30 | Testing Agent | 全量 pytest 结束 | AC-005 | 3388 passed (327.21s) | `evidence/pytest-full.txt` |
| 15:07:42 | Testing Agent | 远端只读快照 #2（`w1:p9`） | AC-006 | passed | `evidence/remote-snapshot-2.txt` |

## Final Decision
- Accepted: **AC-001, AC-002, AC-003, AC-004, AC-005, AC-006**
- Failed: None
- Blocked/reopened: None
- Skipped / Deferred: **AC-007**（服务面板人工中文退格 + 部署后新构建验证）
- Open development demands: None
- Residual risk: macOS libedit readline 与 Linux GNU readline 存在实现差异，需部署后人工复核
- User follow-up required: 下游部署后在真实服务面板手工输入中文并退格确认
- **Verdict / Recommendation: PASS / GO（建议合并 PR #619 并进入部署流程）**
