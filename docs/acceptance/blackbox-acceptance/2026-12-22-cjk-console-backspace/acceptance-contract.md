# Acceptance Contract

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 1.0
- workflow_id: run_72cjkfix
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-22-cjk-console-backspace/
- source_contract: Issue #618 / PR #619 (fix/cjk-console-backspace-delete)
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-22-cjk-console-backspace/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 在交互式控制台（`Command> `、`input("")`、`Console> `）输入中文后按退格键（`0x7f`），能够整字删除中文字符，不再残留半个字符或替换字符 `U+FFFD`（``）。
- Why this matters: 用户反馈控制台输入中文按退格只删半个字符（Issue #618），破坏控制台命令编辑体验并导致非法命令文本被提交。
- Required completion date/context: run_72cjkfix 验收阶段（2026-12-22）；GO 后由下游节点合并 PR #619 并部署。

## Scope
- In scope:
  - 通过真实 PTY 端到端独立探针驱动 `RuntimeLoop._console_input()` 三条输入路径，验证单次与连续两次中文退格整字删除且无 `U+FFFD` / UTF-8 残片。
  - 红绿对照：同一探针在未修复基线 `76e852c` 上复现失败（红），在已修复 HEAD `308b26d` 上通过（绿）。
  - console 相关定向测试与全量 pytest 回归。
  - 远端 `ushare-play-103`（`tony@192.168.8.103`）至少 2 次间隔 ≥5 分钟的只读健康快照。
- Out of scope:
  - 修改产品代码、合并 PR、部署或重启远端服务。
  - 向远端 `./run.sh` / `./appium.sh` / `tail -f` 面板注入任何文本（避免 run22 事故）。
- Non-goals:
  - 不在验收节点验证部署后的 Linux GNU readline 生产环境行为（归属部署后复核）。

## Roles
- User: 最终决策与人工复核负责人（生产服务面板手工中文退格复核）。
- Acceptance Coordinator: 编排者（Dispatch `ctx_e76f8d3cf9fb`）。
- Development Agent: 修复节点（已完成 PR #619，`fix/cjk-console-backspace-delete` @ `308b26d`）。
- Testing Agent: 本验收 worker（`task_81692780a712` / antigravity）。注：任务禁止启动子 agent，且任务要求读取 `docs/patrol/run72-fix-report.md` 与 `runtime_loop.py` 路径，故处于 **degraded isolation mode**（已在执行报告中如实披露，独立探针不复用修复节点测试代码）。

## Resources And Preconditions
- Environment: macOS 本地工作区 `/Volumes/Data/orca/workspaces/UShareIPlay/fix-cjk-console-backspace`；共享 venv `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3 + libedit readline）。
- Accounts / permissions: 只读 git / gh 查询权限；`herdr --machine ushare-play-103` 只读面板操作权限。
- Credentials / config: 无需新增密钥。
- External systems: 远端 `tony@192.168.8.103`（`herdr` machine `ushare-play-103`），Appium `http://127.0.0.1:4723/status`，双 adb 设备。
- Data access: 只读 `status.json`、最新单个 run 目录 `events.jsonl`、主日志 `../logs/UShareIPlay.log` 尾部。
- Safety limits: 禁止向标题含 `./appium.sh` / `bash ./run.sh` / `tail -f` 的面板注入文本；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`；禁止全量 glob `artifacts/2026*`。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | 真实 `_console_input()` 路径单次中文退格整字删除（无 `U+FFFD` / UTF-8 残片） | 独立 PTY 探针在 `308b26d` 上覆盖 `direct_input` / `command_prompt` / `console_mode_prompt` 的原始输出日志 | `evidence/probe-fixed.txt` 中 3 路径均返回期望整串，无 `U+FFFD` | passed |
| AC-002 | 真实 `_console_input()` 路径连续两次中文退格删除两个完整中文字符 | 独立 PTY 探针双退格用例原始输出（`Comm` + 两汉字 + `0x7f 0x7f`） | `evidence/probe-fixed.txt` 显示返回值精确等于 `Comm` | passed |
| AC-003 | 红绿对照：同一探针在未修复基线 `76e852c` 必然失败、在已修复 `308b26d` 必然通过 | 同一探针分别跑 `git show 76e852c:src/ushareiplay/bootstrap/runtime_loop.py` 与当前 HEAD | `evidence/probe-unfixed.txt`（红）与 `evidence/probe-fixed.txt`（绿）对比 | passed |
| AC-004 | Console 命令与 `ConsoleLogMuter` 行为无回归 | 定向 pytest + 探针验证 `!stop` 与 `is_muted() is False` | `evidence/pytest-console.txt` 与探针原始输出 | passed |
| AC-005 | 全量 pytest 回归通过 | 本地重跑全量 pytest 原始输出 | `evidence/pytest-full.txt` | passed |
| AC-006 | 远端只读健康复核（≥2 次快照，间隔 ≥5 分钟） | `herdr` 只读快照 #1/#2 原始输出 | `evidence/remote-snapshot-1.txt` 与 `evidence/remote-snapshot-2.txt` | passed |
| AC-007 | 真实服务面板人工输入中文 + 退格复核（以及部署后新构建验证） | 无法由 agent 自动复核（注入服务面板会触发 run22 事故；部署尚未发生） | 需人工在部署后的服务面板手工输入中文 + 退格确认 | deferred |

## Failure Classification
Classify every exception with the table in `references/failures-and-remediation.md` (of `blackbox-acceptance-gate`).

## Review
- Reviewed by User: N/A (dispatched autonomous acceptance gate per run_72cjkfix brief)
- Approved version/date: v1.0 / 2026-12-22
- Change history:
  - 2026-12-22: 初始契约创建并锁定。
