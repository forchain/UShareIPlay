# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-party-hall-entry-selector
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-party-hall-entry-selector/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- Testing Agent 不读取 PR diff、不读取 `src/` 源码、不读取开发推理；只使用下列公开可观测面。

## Fixed Parameters (部署实例，已由 Development Agent 在 herdr 面板内完成部署)
- 部署主机：`tony@192.168.8.103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`
- 部署版本：分支 `fix/party-hall-entry-selector`（提交 `41e40f1`）
- 部署重启时刻 T0：`2026-12-10 07:11:47 CST`（服务进程启动于 07:11:48）
- 本次运行产物目录：`/home/tony/github.com/forchain/UShareIPlay/artifacts/20261210-071148-050b4b2d/`
  （`events.jsonl`、`status.json`）
- 当前实例日志：`/home/tony/github.com/forchain/logs/UShareIPlay.log`
- herdr 面板：`w1:pB` = 服务进程面板（`./run.sh`），`w1:p1` = Appium 面板，`w1:p5` = shell 面板

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 证明部署实例在 T0 之后没有再出现「找不到派对大厅入口」的失败特征，且其 `party_hall_entry` 定位符来自基线 `config.yaml` 且是当前 App 真实存在的 resource-id | 部署实例在 herdr 面板 `w1:pB` 运行中 | 1) 读取 `UShareIPlay.log` 中时间戳 ≥ `07:11:47` 的全部行；2) 统计 `未找到派对大厅入口` 与 `party_hall_entry ... not found` 的命中数；3) 读取远端 `config.yaml` 中 `party_hall_entry` 的值；4) 读取远端 `config.local.yaml`，确认其中**没有** `party_hall_entry` 键；5) 在部署主机上 `adb -s goldens-galaxy-note9.tail70818.ts.net:5555 shell pm path cn.soulapp.android` 取 APK 路径，`adb pull` 到 `/tmp`，`grep -a` 该 APK 确认 `ivMoreParty` 存在；6) 读取本次运行产物 `events.jsonl`，确认无与该定位符相关的失败事件 | 2) 命中数 = 0；3) 值 = `cn.soulapp.android:id/ivMoreParty`；4) `config.local.yaml` 无 `party_hall_entry`；5) APK 中存在 `ivMoreParty` 字符串 | 每项原始输出 + 命中计数 + 观察窗长度 | 任一项不符 → 记为 failed，附该项原始输出 |
| TEST-002 | AC-002 | 证明部署窗口内没有周期性 warning 风暴复发 | 同 TEST-001 | 1) 取 `UShareIPlay.log` 中时间戳 ≥ `07:11:47` 的全部 `[W]` / `[E]` 行；2) 归一化消息（去掉时间戳、函数名行号、数字与用户名）后聚类计数；3) 列出每类的次数与最早/最晚出现时间 | 不存在同一类 warning 在窗口内重复 ≥3 次（对比事故期：同类 warning 每 14 秒 1 次、窗口内 46 次） | 每类 warning 的计数 + 最早/最晚时间 + 原文 | 发现风暴 → 记为 failed，列出该类原文 | pending |
| TEST-003 | AC-003 | 证明基础功能未受影响：房间在线、命令回路、点歌播放、聊天消息、房间名/主题 | 同 TEST-001 | 1) 读 `status.json`：`business.party_id_current` 与 `party_id_target` 一致、`timers_running` 为 true、`pipeline.ui_lock` 为 unlocked；2) 读 `events.jsonl`：存在 `queue.drain.start → command.received → command.dispatch → command.result → queue.drain.end` 完整链条；3) 查日志中的播放事件（`Playback started` / `Playback failed` / `send_playing_message`）；4) 查日志中的房间名/主题更新成功行（`Updated current title` / `Topic updated successfully`）；5) 查日志中的聊天消息发送成功行（`Entered message` / `Clicked element` for `button_send`）；6) 通过远端 `/home/tony/github.com/forchain/UShareIPlay/.agent/commands/` 后台通道注入 1 次 `:info`，等待并在 `events.jsonl` + 页面源中确认命令被接收并给出回复 | 1) 房间与目标一致、计时器在跑、UI 锁已释放；2) 命令链完整出现且 `command.result` 有回复文本；3)(4)(5) 至少各有一条成功证据 | 每项的原文/事件 JSON + 时间戳 + 注入文件路径 | 某项在本窗口内未发生 → 记为 skipped_force_majeure 并写明未发生原因，不得臆造 | pending |
| TEST-004 | AC-004 | 证明部署状态可追溯：服务跑在 herdr 面板、基线配置真正生效 | 同 TEST-001 | 1) `herdr pane list`（远端 `~/.local/bin/herdr`）确认 `w1:pB` 前台标题仍为 `./run.sh`；2) `herdr pane read w1:pB` 确认前台是 `uv run ushareiplay` 进程且无崩溃回溯；3) 确认远端仓库当前分支为 `fix/party-hall-entry-selector`、HEAD = `41e40f1`；4) 确认远端 `config.yaml` 中 `party_hall_entry` = `cn.soulapp.android:id/ivMoreParty` | 三项均符合 | 三项原始输出 | 任一项不符 → 记为 failed | pending |

## Execution Constraints
- Allowed commands/interfaces:
  - `ssh tony@192.168.8.103` 只读命令：`date`、`ls`、`cat`、`grep`、`awk`、`tail`、`wc`、`ps`、`head`、`python3`（只读解析）。
  - `~/.local/bin/herdr pane list`、`herdr pane read`（只读）。
  - `adb -s goldens-galaxy-note9.tail70818.ts.net:5555 shell pm path cn.soulapp.android`、`adb -s <serial> pull <apk> /tmp/<name>.apk`（只读导出到远端 `/tmp`）、`grep -a` 检查 APK 内字符串。
  - `curl -s http://127.0.0.1:4723/sessions`、`curl -s http://127.0.0.1:4723/session/<id>/source`（只读）。
  - 命令注入：向远端 `/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<epoch_ms>-<hex>.cmd` 写入一行文本（原子写入：先写同目录 `.tmp` 再 `mv` 覆盖目标名）。
- Disallowed observations:
  - 不读取 PR diff、不读取 `src/` 源码、不读取 git 历史、不读取开发推理或本技能的 `docs/acceptance/` 之外的内部结论。
  - 不新建 Appium session；不直接操作设备 UI（不 tap/swipe/输入）。
  - 不重启、不 kill、不修改远端进程；不修改远端仓库文件与配置（部署动作属 Development Agent）。
  - 不清理 `artifacts/` 目录，不删除远端 `/tmp/soul_base.apk`。
- External side-effect limits:
  - 命令注入最多 1 次 `:info`；不注入其他命令；不发送房间聊天消息以外的用户可见内容。
- Retry/remediation limits:
  - 单项最多重试 1 次；重试必须在同一观察窗内并记录两次结果。
- Prerequisite dependencies:
  - TEST-001 → TEST-002 → TEST-003 → TEST-004 顺序执行；TEST-002/003 依赖 TEST-001 确认部署实例存活。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | pending | | |
| TEST-002 | | | pending | | |
| TEST-003 | | | pending | | |
| TEST-004 | | | pending | | |
