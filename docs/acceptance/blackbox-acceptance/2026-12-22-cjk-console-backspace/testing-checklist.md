# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run_72cjkfix
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-22-cjk-console-backspace/
- source_contract: Issue #618 / PR #619 (fix/cjk-console-backspace-delete)

## Rules
- Testing Agent uses only approved probes, public CLI/PTY surfaces, and read-only remote inspection.
- Each test case has a concrete purpose and captures raw external evidence.
- Do NOT reuse `tests/test_console_input_backspace.py` as the primary probe; implement an independent PTY probe under `probes/`.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 单次中文退格（`E6 9C 9F`=期、`E6 98 A8`=昨）整字删除且无 `U+FFFD` | `pty.openpty()` + 清除 `IUTF8` + 独立子进程驱动 `RuntimeLoop._console_input()`（HEAD `308b26d`） | 依次在 `direct_input` / `command_prompt` / `console_mode_prompt` 发送 `Comm` + 中文字节 + `0x7f` + `\n` | 3 路径均返回 `'Comm'`，不含 `U+FFFD` 或非法 UTF-8 残片 | `evidence/probe-fixed.txt` | 判定 AC-001 FAIL，上报编排者 | passed |
| TEST-002 | AC-002 | 连续两次中文退格删除两个完整中文字符 | 同 TEST-001 | 依次在 3 条路径发送 `Comm` + `期昨` + `0x7f 0x7f` + `\n` | 3 路径均精确返回 `'Comm'`，不含 `U+FFFD` | `evidence/probe-fixed.txt` | 判定 AC-002 FAIL，上报编排者 | passed |
| TEST-003 | AC-003 | 红绿对照：同一探针在未修复基线 `76e852c` 失败（红） | 用 `git show 76e852c:src/ushareiplay/bootstrap/runtime_loop.py` 写入临时文件并由同一探针加载执行 | 运行完全相同的 TEST-001 / TEST-002 用例 | 未修复基线在 3 条路径的退格用例上失败并出现 `U+FFFD` 残片 | `evidence/probe-unfixed.txt` | 若未修复基线意外通过，说明探针无效，需修正探针后重跑 | passed |
| TEST-004 | AC-004 | `!stop` 命令读取与 `ConsoleLogMuter` unmute 语义无回归 | 独立 PTY 探针 + 定向 pytest | 探针发送 `!stop\n` 并检查退出 `Command> ` 后 `is_muted()`；运行 `test_console_command_priority.py` / `test_console_log_muter.py` / `test_console_reload_command.py` / `test_console_input_backspace.py` | 探针收到 `'!stop'` 且 `is_muted() is False`；定向 pytest 全绿 | `evidence/probe-fixed.txt` + `evidence/pytest-console.txt` | 判定 AC-004 FAIL，上报编排者 | passed |
| TEST-005 | AC-005 | 全量 pytest 回归 | 本地共享 `.venv` pytest | 运行 `PYTHONPATH=src .../pytest -q` | 全量测试 0 failed | `evidence/pytest-full.txt` | 判定 AC-005 FAIL，记录失败用例上报 | passed |
| TEST-006 | AC-006 | 远端只读健康复核（2 次快照，间隔 ≥5 分钟） | `herdr --machine ushare-play-103` 空闲面板 `w1:p9` | 分别在 T0 与 ≥T0+5min 采快照（HEAD/tag/PIDs/Appium `/status`/adb/主日志 W/E/TB/`status.json`/events 非 INFO） | 两次快照均只读成功、服务持续存活、Appium 200 `ready:true`、双设备在线 | `evidence/remote-snapshot-1.txt` + `evidence/remote-snapshot-2.txt` | 记录异常指标并评估是否阻塞 GO | passed |
| TEST-007 | AC-007 | 真实服务面板人工输入中文 + 退格与部署后新构建复核 | 不适用（服务面板禁止注入文本；部署在验收之后） | 显式 DEFER，不执行 | N/A | 契约与执行报告中的 DEFER 说明 | 保持未验证状态，提示人工在部署后复核 | deferred |

## Execution Constraints
- Allowed commands/interfaces: 本地 Python / pytest / git / gh；`herdr --machine ushare-play-103 pane list/read/run/process-info/wait-output`。
- Disallowed observations: 不修改产品代码；不向服务面板注入文本；不使用 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；不全量 glob `artifacts/2026*`。
- External side-effect limits: 零生产副作用。
- Retry/remediation limits: 发现产品缺陷立即停下并回报编排者（NO-GO），不得就地修改产品代码。
- Prerequisite dependencies: `precondition-report.md` 7/7 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-22T15:02+08:00 | 2026-12-22T15:02+08:00 | passed | `evidence/probe-fixed.txt` | 3 路径单退格全过（`期`/`昨`/`测试中文`->`测试中`），无 `U+FFFD` |
| TEST-002 | 2026-12-22T15:02+08:00 | 2026-12-22T15:02+08:00 | passed | `evidence/probe-fixed.txt` | 3 路径双退格均精确返回 `'Comm'` |
| TEST-003 | 2026-12-22T15:02+08:00 | 2026-12-22T15:02+08:00 | passed | `evidence/probe-unfixed.txt` | 基线 `76e852c` 3/15 passed、12 failed，全部退格用例现 `U+FFFD` |
| TEST-004 | 2026-12-22T15:01+08:00 | 2026-12-22T15:02+08:00 | passed | `evidence/pytest-console.txt` | 32 passed in 1.38s；探针 `!stop` 与 `muted_after=False` 全过 |
| TEST-005 | 2026-12-22T15:02+08:00 | 2026-12-22T15:07+08:00 | passed | `evidence/pytest-full.txt` | 3388 passed in 327.21s (0:05:27) |
| TEST-006 | 2026-12-22T15:00:28+08:00 | 2026-12-22T15:07:42+08:00 | passed | `evidence/remote-snapshot-1.txt`, `evidence/remote-snapshot-2.txt` | 间隔 7m14s，服务稳定，Appium 200 `ready:true`，双设备在线，0 新增 ERROR/WARNING |
| TEST-007 | N/A | N/A | deferred | N/A | 禁止向服务面板注入文本（run22）；部署尚未发生 |
