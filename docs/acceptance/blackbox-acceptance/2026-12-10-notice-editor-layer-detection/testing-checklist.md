# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-notice-editor-layer-detection
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-notice-editor-layer-detection/
- source_contract: acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-001 | 证明「一条 `:notice` 投递之后，房间里的派对公告真的变成那条文案」——这是本轮修复的核心主张 | 服务已在跑候选版本（远端 HEAD = `2d6ce5fd`）。**必须等到 16:13:49 之后再执行**（App 侧 15 分钟改写限流） | 1. 取当前 Appium 会话 id（`GET http://192.168.8.103:4723/sessions`）。<br>2. 记下投递前远端日志的字节数（`wc -c ~/github.com/forchain/logs/UShareIPlay.log`）与时间戳。<br>3. 投递一条命令：把 `:notice UShareIPlay验收公告1614` 写入 `~/github.com/forchain/UShareIPlay/.agent/commands/acceptance-notice.cmd`（UTF-8，末尾换行）。<br>4. 等待并轮询远端日志（`tail -f` 或 `tail -n 200`），直到出现本次 ritual 的标记或超时 180 秒。<br>5. 从日志里截取本次写入窗口（投递时间到写入结束）。<br>6. 读房间当前公告：打开房间信息（`tvChatRoomTitle`）→ 读 `cn.soulapp.android:id/tv_notice` 的文本；读之前先关掉已打开的抽屉再重开，确保读到的是新拉取的界面。<br>7. 截图留证（写入后的房间界面）。 | 远端日志出现 `Attempting to set notice to: UShareIPlay验收公告1614`，并出现四个动作标记：自定义 → 输入了notice内容 → 点击了确认按钮 → 关闭公告；**并且**读到的 `tv_notice` 文本包含 `UShareIPlay验收公告1614` | 写入窗口日志全文；`tv_notice` 的实际文本；写入后房间界面截图；日志时间戳 | 若日志报「自定义按钮不可用 / 页面没开」且时间早于 16:13:49 → 判 `skipped_force_majeure`（App 限流），16:14 之后重试一次；仍失败 → `failed`，保留原始报错行 | pending |
| TEST-002 | AC-002 | 证明写完之后公告板底板被收掉、房间没有被网页挡住 | 承接 TEST-001（写入已发生） | 1. 在写入窗口内统计 `cannot find input box entry` 与 `message_list` 相关 not found 的条数。<br>2. 统计 `pressed back to exit unknown page`（盲按返回键）的条数。<br>3. 抓一张写入完成 30 秒后的界面截图，并抓一次界面树。 | 两个 not found 计数均为 0；盲按返回键 = 0；截图里是房间页（可见房间标题栏与聊天区），**不是**公告板设置网页 | 两项计数；截图；界面树里是否出现 `webview_soul` | 计数不为 0 → `failed`，并保留对应日志行与时间戳 | pending |
| TEST-003 | AC-003 | 证明旧失败路径（`Close notice not found` / `Failed to find customize notice button`）不再复发 | 承接 TEST-001/002 的日志窗口 | 在写入窗口（以及写入后 15 分钟内）统计 `Close notice not found` 与 `Failed to find customize notice button` 的出现次数 | 两者均为 0 | 计数 + 窗口起止时间 | 计数不为 0 → `failed` | pending |
| TEST-004 | AC-004 | 证明候选版本没把别的功能带坏 | 承接 TEST-001 | 1. 投递 `:info`（写入 `~/github.com/forchain/UShareIPlay/.agent/commands/acceptance-info.cmd`）。<br>2. 等待远端聊天日志 `~/github.com/forchain/logs/chat.log` 出现机器人对 `:info` 的回复。<br>3. 统计 15 分钟内房间标题 / 在座人数的更新行是否继续出现。 | 聊天日志里出现 `:info` 的完整回复；房间标题与在座人数仍持续更新 | chat.log 片段；服务日志里的房间标题 / 在座人数更新行 | 没有回复 → `failed`，保留 chat.log 与服务日志 | pending |
| TEST-005 | AC-005 | 证明候选版本确实在跑，且全程无崩溃 | 无 | 1. 读远端 `git rev-parse HEAD` 与 `git rev-parse --abbrev-ref HEAD`。<br>2. `pgrep -af '[u]shareiplay'` 看进程是否存活。<br>3. 读面板 `w1:pB`（`herdr --machine ushare-play-103 pane read w1:pB`）确认前台是 `./run.sh`。<br>4. 在整个验收窗口内统计崩溃标记（`Traceback` / `CRITICAL` / `FATAL`）。 | HEAD = 候选提交；进程存活；面板前台 = `./run.sh`；崩溃标记 = 0 | git 输出、进程列表、面板末屏、崩溃计数 | 进程死了 / HEAD 不对 → `failed` | pending |

## Execution Constraints
- Allowed commands/interfaces:
  - `GET http://192.168.8.103:4723/sessions`、`/status`、`/session/<id>/source`、`/session/<id>/screenshot`
  - `POST /session/<id>/element`（按 selector 找元素）、`/session/<id>/element/<eid>/click`
  - SSH 只读命令：`tail` / `grep` / `wc` / `ls` / `git rev-parse` / `pgrep`
  - 投递口写入（唯一的副作用）：`~/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`
- Disallowed observations:
  - 不读 `src/`、`tests/`、`git diff`、`git show`、PR 内容或任何实现细节。
  - 不读远端 `config.yaml` / `config.local.yaml` 的内容。
  - 不看本仓库的任何文档、提交说明、验收工件。
- External side-effect limits:
  - 最多投递 2 条房间命令（一条 `:notice`、一条 `:info`）。
  - 只允许写一条公告文案：`UShareIPlay验收公告1614`（不写其他内容，不写第二遍）。
  - 不得重启 appium、不得重启设备、不得动 `main` 分支、不得改配置。
- Retry/remediation limits:
  - 写入类最多重试 1 次（仅限「App 限流」这一种原因，且重试时间必须 ≥ 16:13:49）。
  - 其余用例不重试。
- Prerequisite dependencies:
  - TEST-001 依赖 16:13:49 之后（App 侧 15 分钟改写限流）。
  - TEST-002 / TEST-003 依赖 TEST-001 的写入窗口日志。
  - TEST-004 / TEST-005 可独立执行。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | | | pending | | |
| TEST-002 | | | pending | | |
| TEST-003 | | | pending | | |
| TEST-004 | | | pending | | |
| TEST-005 | | | pending | | |
