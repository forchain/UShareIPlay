# Testing Checklist — run 21 候选构建黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run21-playlist-stale-and-owner-seat
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run21-playlist-stale-and-owner-seat/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.
- 判定只依据：真机行为、远端服务日志、聊天日志、Appium 只读 HTTP、远端 git 身份；不读 `src/`/diff 来判定通过。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-005 | 证明真机跑的是候选提交 | 已部署候选；`w1:pA` | `git --no-pager log --oneline -1`；`git branch --show-current`；`git status --short`；`wc -l UShareIPlay.log` | HEAD=`90e241b1`、分支=`candidate/run21`、` M appium.sh` 保留、候选日志 11:09:08 起 | 命令原文 + 输出 | 不一致 → 停止全部用例，记 `failed` | **passed** |
| TEST-002 | AC-001 | N2：歌单刷新不再重复 WARNING，且能正常读出/播放 | 候选构建；spool 可写 | ① 11:10:42 投递 `.agent/commands/acc21_n2_playlist.cmd` 内容 `:playlist Jazz 官方`；② 等 spool 文件消失并观察候选日志到 `Playback started`；③ 统计 `[W].*_read_playlist_item`、`Found .* songs in playlist`、`Playback started`、`Failed to play playlist` | `[W]` 口 `_read_playlist_item*` 计数 **= 0**（基线 9 条/3 个整点）；`Found N songs` 出现且 N 合理（7 首，基线同日 08:00 仅为 2 首）；`Playback started: mode=playlist`；无 `Failed to play playlist` | spool 投递时刻/消费行号；全部 `_read_playlist_item*` 行；`Found`/`Playback` 行号与时间戳；W 签名清单 | 任一未达 → `failed`；若歌单本身不可用（非本 PR 范围）→ 记录并与基线同口径对照 | **passed** |
| TEST-003 | AC-002 | N1（错误面）：不再出现 `confirm_seat` ERROR 与页面切走尾巴 | 候选构建；spool 可写 | ① 11:15:34 投递 `:seat 3 Chainer` 完成一次真实陪座上座；② 统计整个候选窗口 `Failed to find confirm button`、`[E]confirm_seat`、`[W]_toggle:278`、`[W]react_to_page:548` | 上述四项计数均 = 0（基线 24h 8 次 ERROR、当前构建 1 次） | 候选窗口 W/E 签名清单；四项 grep 结果；与基线行号对照 | 出现任一 → `failed` | **passed**（错误面） |
| TEST-004 | AC-003 | N1（语义面）：相邻位=群主座时返回 `Already sitting next to` 且不点击 | 候选构建；房间内可构造相邻位=群主座 | ① 11:14:10 投递 `:seat 3 Macaron`（群主 11 号、Macaron 12 号）；② 11:19:09 / 11:21:15 投递 `:seat 3 Chainer`（群主 8 号、Chainer 7 号，直接相邻）；③ 每次观察返回消息、是否 `_take_seat`/`confirm_seat`、布局 dump | 若相邻位为群主自己的座位：返回 `Already sitting next to ...` 且**无**点击/`confirm_seat`；否则正常上座成功 | 投递时刻；`Sitting next to`/`Accompaning`/`confirm_seat`/`Already`/`no empty adjacent seat` 行号；布局 dump；结果消息 | 无法触发原始「群主座被读成空座」分支 → 记 `skipped_force_majeure`，按契约附替代证据（`:seat` 全链路成功 + confirm ERROR=0 + 不可复现原因） | **skipped_force_majeure** |
| TEST-005 | AC-004 | 基本功能冒烟 | 候选构建 | ① 11:16:54 投递 `:info`；② 观察命令回路与聊天完整回复；③ 复用 TEST-002 的播放证据；④ 读座位布局/房间信息；⑤ Appium `/status`、`/sessions` | 命令回路四标记齐全；聊天出现完整 `:info` 卡；`:playlist` 不崩；布局/在线用户可读；Appium 200 + 活会话 | 标记行号；回复原文；布局 dump；HTTP 结果 | 任一失败 → `failed`（区分与本次改动相关/既有） | **passed** |

## Execution Constraints
- Allowed commands/interfaces: herdr 面板注入（`w1:pA`/`w1:pC` 只读或脚本，`w1:pB` 仅本次停旧/起候选）；静默命令 spool `.agent/commands/*.cmd`；远端 `git` 只读身份命令；Appium 只读 HTTP。
- Disallowed observations: 不读 `src/`、diff、PR 讨论来判定通过；不使用 SSH 直连 / attach TUI / `pane focus`；不修改产品代码。
- External side-effect limits: 不合并 PR、不部署 main；不改房间设置；仅投递静默命令；服务只停一次、起候选一次。
- Retry/remediation limits: N1 语义面最多尝试 3 次 `:seat 3 <昵称>`（已用 3 次：Macaron 1 次、Chainer 2 次）；不做 UI 状态操纵以外的构造。
- Prerequisite dependencies: RES-001 ~ RES-009 全部 passed（见 precondition-report.md）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-12 11:09:35 CST | 11:09:35 CST | passed | execution-report.md §TEST-001 | HEAD `90e241b1` / `candidate/run21` |
| TEST-002 | 11:10:42 CST | 11:12:11 CST | passed | §TEST-002 | WARNING 0；Found 7 songs；Playback started |
| TEST-003 | 11:15:34 CST | 11:16:06 CST | passed | §TEST-003 | 全程 confirm_seat ERROR=0、无 toggle/react 尾巴 |
| TEST-004 | 11:14:10 CST | 11:21:45 CST | skipped_force_majeure | §TEST-004 | 两次 owner-adjacent 尝试走既有 occupied 分支，未触发原始盲区；替代证据齐全 |
| TEST-005 | 11:16:54 CST | 11:17:19 CST | passed | §TEST-005 | `:info` 完整卡 + Appium 200/活会话 |
