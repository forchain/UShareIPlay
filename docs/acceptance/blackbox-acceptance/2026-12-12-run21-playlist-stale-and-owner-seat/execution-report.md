# 黑盒验收执行报告 — run 21：整点歌单 stale WARNING 与陪座群主座

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run21-playlist-stale-and-owner-seat
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run21-playlist-stale-and-owner-seat/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）
- governed_by_contract_version: 2026-12-12

## Run Summary

- Run status: **accepted**
- 被测构建：**`90e241b1`**（PR #576 `fix/run21-playlist-stale-and-confirm-seat` 头提交），部署为远端临时分支 `candidate/run21`
- 基线构建：**`ff85aeb9`**（`main`，部署前）
- Started at / Ended at: 2026-12-12 11:07:20 CST / 11:22:30 CST（远端 CST +0800）
- Command/interface: herdr 面板注入（`w1:pB` 停旧/起候选、`w1:pA`/`w1:pC` 只读或脚本）；静默命令 spool `.agent/commands/*.cmd`；远端 `git` 只读身份命令；Appium 只读 HTTP
- Environment/account scope: `tony@192.168.8.103`（herdr `ushare-play-103`），仓库 `/home/tony/github.com/forchain/UShareIPlay`，房间 `FM15321640`，真机 `10.147.18.245:5555`，Appium 2.13.1，账号 `forchain`
- Isolation mode: **strict black-box**——本 worker 在独立 worktree `run21-accept`（分支 `docs/acceptance-run21`），只以真机行为、服务日志、聊天日志、Appium 只读 HTTP 与远端 git 身份判定；未修改产品代码。
- Safety limits: 未合并 PR、未部署 main、未删除/提交远端 ` M appium.sh`、未反复重启服务（仅停旧一次、起候选一次）、未改房间设置、未操作其它面板。
- Agent allocation and closure: Development Agent 已在独立 worktree 完成修复并开 PR；Testing Agent（本 worker）独立部署候选并执行本报告全部用例；无遗留后台 worker。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-005 | TEST-001 | 被测构建就是候选提交 | **passed** | §TEST-001 |
| AC-001 | TEST-002 | N2：歌单刷新 WARNING=0，仍能读出并播放 | **passed** | §TEST-002 |
| AC-002 | TEST-003 | N1：不再出现 confirm_seat ERROR 与切页尾巴 | **passed** | §TEST-003 |
| AC-003 | TEST-004 | N1：相邻位=群主座时返回 `Already sitting next to` | **skipped_force_majeure** | §TEST-004 |
| AC-004 | TEST-005 | 基本功能冒烟（`:info` 回路/播放/信息） | **passed** | §TEST-005 |

## Evidence Sections

### TEST-001 —— 被测构建就是候选提交
- **Result:** passed
- **观测（2026-12-12 11:09:35 CST，`w1:pA`）:**
  ```
  == HEAD ==
  90e241b1 (HEAD -> candidate/run21, origin/fix/run21-playlist-stale-and-confirm-seat, origin/candidate/run21) fix(run21): 歌单读取 stale 就重找，陪座不再点自己的群主座
  == BRANCH ==
  candidate/run21
  == STATUS ==
   M appium.sh
  ```
- **候选日志起点:** `UShareIPlay.log` 首行 `12-12 11:09:08 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler`，晚于部署时刻（11:08:43）且进程为 `1059742/1059768/1059771`（与基线的 `901293/901320/901323` 不同）。
- **基线对照:** 部署前（11:07:20）远端为 `ff85aeb9 (HEAD -> main, ...)`，` M appium.sh`；当前日志 1604 行，轮转为 `UShareIPlay_2026-12-12_11-07-43.log`（首行 02:11:03、末行 11:07:43 `Application stopped`）。
- **人工复核:** `herdr --machine ushare-play-103 pane run w1:pA "git -C /home/tony/github.com/forchain/UShareIPlay log --oneline -1"`；本地 `git ls-remote origin refs/heads/candidate/run21` → `90e241b1...`。

### TEST-002 —— N2：歌单刷新不再重复 WARNING，且仍能读出/播放
- **Result:** passed
- **投递:** 2026-12-12 **11:10:42 CST**，`w1:pA` 写入 `.agent/commands/acc21_n2_playlist.cmd`，内容 `:playlist Jazz 官方`（22 字节）。spool 文件随即消失。
- **候选日志（`UShareIPlay.log`）关键行:**
  ```
  152: 12-12 11:11:06 [I]_route_text:422 - agent_spool message added to queue: :playlist Jazz 官方
  161: 12-12 11:11:10 [D]acquire:95 - [ui_lock] acquired: command:playlist
  176: 12-12 11:11:44 [I]_playlist_enter:1160 - Selected playlist result
  178: 12-12 11:11:51 [D]wait_for_element:52 - Found  element: playlist_item_container
  181: 12-12 11:11:53 [I]_read_playlist_item:100 - Failed to find singer in playlist
  182: 12-12 11:11:54 [I]_read_playlist_item:100 - Failed to find singer in playlist
  184: 12-12 11:12:01 [I]get_playlist_info:595 - Found 7 songs in playlist
  192: 12-12 11:12:11 [I]execute:386 - Playback started: mode=playlist, song=, requester=Joyer
  ```
- **核心断言:** `grep -c '\[W\].*_read_playlist_item' UShareIPlay.log` → **0**（同时 `grep -c '_read_playlist_items'` → 0，方法已改名 `_read_playlist_item`，两种拼写均已检查）。两条同名行为 **INFO**（缺歌手名，非 stale），不是 WARNING。
- **基线同签名对照（`UShareIPlay_2026-12-12_11-07-43.log`，1604 行）:**
  - 行 **562** `11:00:31`（06:00 刷新，1 条）、**697–700** `07:00:42–43`（4 条）、**814–817** `08:00:40–41`（4 条）→ 共 **9 条** `[W]_read_playlist_items:87 - Error getting song/singer text, 7` / 3 个整点刷新（每小时 3~4 条）。
  - 08:00 那次 `Found 2 songs in playlist`（行 **818**，7 首只读到 2 首）；07:00 行 **703** `Found 6 songs`。候选同场景 `Found 7 songs`（行 184），无降级。
- **播放路径:** `Playback started: mode=playlist`；候选窗口 `grep -c 'Failed to play playlist\|Playback failed'` → 0。
- **附带（既有、不计失败）:** 行 **179** `[W]get_playlist_info:564 - play_mode_key drift ...` 随即 `note_play_mode:47` 自愈为 `random`，与 run19/run20 已归类面一致。
- **人工复核:** `grep -n '_read_playlist_item\|Found .* songs in playlist\|Playback started\|Failed to play playlist' ~/github.com/forchain/logs/UShareIPlay.log`。

### TEST-003 —— N1（错误面）：不再出现 confirm_seat ERROR 与切页尾巴
- **Result:** passed
- **动作:** 2026-12-12 **11:15:34 CST** 投递 `:seat 3 Chainer`（真实陪座上座，见 §TEST-004 的成功链路）。
- **候选窗口统计（截至 11:22:30 CST，505 行）:**
  ```
  confirm_err=0        # grep -c 'Failed to find confirm button'
  toggle=0             # grep -c '_toggle:278'
  react=0              # grep -c 'react_to_page:548'
  E=0                  # grep -c '\[E\]'
  W=2                  # 仅 113 wait_for_element:55（启动瞬时）、179 get_playlist_info:564（自愈）
  read_item_W=0
  ```
- **基线对照（同一 24h 窗口）:** `Failed to find confirm button` 共 **16 行 / 8 次失败**（每次 = 1 条 `[E]confirm_seat` + 1 条静默用户提示），分布：`10-40-22`(4)、`11-33-49`(2)、`12-30-48`(2)、`15-50-22`(2)、`16-17-15`(2)、`20-22-25`(2)、`11-07-43`(2)；当前构建 08:59:24 的完整尾巴在基线行 **1019–1020**（`wait_for_element_clickable:105` → `[E]confirm_seat:653`）、**1022**（`_toggle:278`）、**1031**（`react_to_page:548`）。
- **判定:** 候选窗口内四项全部为 0，原始错误面未复现。
- **人工复核:** `grep -n 'Failed to find confirm button\|_toggle:278\|react_to_page:548\|\[E\]' ~/github.com/forchain/logs/UShareIPlay.log`。

### TEST-004 —— N1（语义面）：相邻位=群主座时的返回
- **Result:** **skipped_force_majeure**（原始「群主自己的座位被 DOM 读成空座」分支未复现；替代证据齐全）
- **尝试 1 —— 目标 Macaron（群主在 11 号、Macaron 在 12 号）:**
  - 投递 11:14:10 `:seat 3 Macaron`（消费于行 266 `11:14:11`）。
  - 扫描先命中同一多端账号在 **10 号**（行 289 布局 `[10号: 管理(𝐎𝐫𝐞𝐨.！🍪)]`），相邻 **9 号** 是另一用户 `管理(Outlier)`，故走「相邻位被占用」分支：行 **296** `11:14:42` `Failed to apply for seat, because User Macaron has no empty adjacent seat`。未点击、无 `confirm_seat`。
  - 同一现象也出现在真实用户命令（11:10:37 `seat ... @不约儿童~𝓨o🐏🐏`）：行 **150** `11:11:04` 静默提示同文案。
- **尝试 2 —— 成功链路（证明 `:seat` 全链路可用）:** 11:15:34 投递 `:seat 3 Chainer`（Chainer 在 7 号、相邻 8 号空），候选日志：
  ```
  332: 12-12 11:15:57 [I]accompany_user:1645 - Sitting next to Chainer at desk 4, right side
  333: 12-12 11:15:57 [I]_take_seat:1809 - Accompanying Chainer at desk 4, right seat
  334: 12-12 11:15:58 [D]wait_for_element_clickable:102 - Found clickable element: confirm_seat
  335: 12-12 11:15:58 [I]confirm_seat:657 - Confirmed seat selection
  338: 12-12 11:16:00 [I]confirm_seat:661 - Hide bottom drawer
  347: 12-12 11:16:04 [I]send_message:196 - Entered message (attempt 1): Successfully took a seat @Joyer
  ```
  扫描 → 陪坐 → 取座 → 确认完整走通；随后 11:16:07 观测到 `(8, 'appear')`，11:17 `:info` 显示 `Joyer(8号)`。
- **尝试 3/4 —— 构造「相邻位=群主座」:** 成功后群主坐在 8 号，Chainer 在 7 号，二者正好同桌相邻。11:19:09 与 11:21:15 两次投递 `:seat 3 Chainer`：
  - 行 **436** `11:19:38` / 行 **487** `11:21:42` 布局均为 `[7号: Chainer] [8号: 群主(Joyer)]`；
  - 结果均为行 **443** `11:19:40` / 行 **494** `11:21:45`：`Failed to apply for seat, because User Chainer has no empty adjacent seat`；
  - **未发生** `_take_seat`/`confirm_seat`，未点击群主自己的座位，`confirm_seat` ERROR 仍为 0。
- **为什么记 `skipped_force_majeure`:** 原始 N1 失败要求 **DeskSnapshot 把群主自己的已占座位误读为空**（PR 根因）；本轮两次 owner-adjacent 尝试都走了既有「相邻位被占用」分支（安全返回旧文案），说明该次 DOM 读数盲区没有出现。真机当前房间/座位面板状态无法在不操纵 UI 的前提下稳定制造「已占群主座被读成空座」，故该分支无法实测；不假装其通过。
- **替代证据（契约 AC-003 force majeure 条款）:**
  1. `:seat` 全链路成功：行 332–347（扫描 → 陪坐 → 取座 → 确认，聊天 `Successfully took a seat`）；
  2. 候选窗口 `confirm_seat` ERROR 计数 = **0**（TEST-003）、`_toggle`/`react_to_page` = 0；
  3. 两次 owner-adjacent 尝试均未点击群主座、无 ERROR（偏差见 OBS-1）。
- **人工复核:** `grep -n 'Sitting next to\|Accompanying\|confirm_seat\|no empty adjacent seat\|Successfully took a seat\|Already sitting next to' ~/github.com/forchain/logs/UShareIPlay.log`；对照行 436/487 的布局 dump。

### TEST-005 —— 基本功能冒烟
- **Result:** passed
- **`:info` 投递:** 2026-12-12 **11:16:54 CST**（spool 写 `.agent/commands/acc21_smoke_info.cmd`）。
- **命令回路（四标记齐全）:**
  ```
  379: 12-12 11:17:04 [I]_route_text:422 - agent_spool message added to queue: :info
  382: 12-12 11:17:06 [I]send_message:196 - Entered message (attempt 1): [11:17:04] info ... @Joyer
  388: 12-12 11:17:08 [D]acquire:95 - [ui_lock] acquired: command:info
  389: 12-12 11:17:08 [D]acquire:101 - [ui_lock] released: command:info
  404: 12-12 11:17:13 [I]execute_command_messages:439 - 1/1 commands processed
  ```
- **完整回复（`UShareIPlay.log` 行 392–398，`chat.log` 11:17:13 同文）:**
  ```
  播放模式: 随机播放
  [歌单] Jazz | 即兴的华彩 (by Joyer)
  6人: Chainer(7号), Joyer(8号), Macaron(12号), Outlier(管理, 9号), 𝐎𝐫𝐞𝐨.！🍪(管理, 10号), 🌬️(1号)
  11:09, 7分钟
  派对推荐: 关闭
  定时器: 运行中，共 33 个
  Nobody's Heart (Belongs to Me) - Stacey Kent • Collection III •  @Joyer
  ```
  ——命令回路、当前歌单、6 名在线用户与号位、房间时长、定时器、当前歌曲全部可读；`Joyer(8号)` 同时证明 TEST-004 的上座生效。
- **播放路径:** TEST-002 的 `:playlist` 全程无崩溃；11:16:08 起持续 `send_playing_message`（11:18:00 `Another Day - Malene Mortensen`、11:22:01 `Main Theme ...`）。
- **Appium（11:18:45 CST）:** `/status` → `status_HTTP=200`；`/sessions` → 会话 `9a20cc7d-f99c-455d-a12b-a389137d2e5e`，`deviceName 10.147.18.245:5555`。
- **人工复核:** `grep -n 'acquired: command:info\|播放模式:\|6人:\|commands processed' ~/github.com/forchain/logs/UShareIPlay.log`；`tail -30 ~/github.com/forchain/logs/chat.log`；`curl -s http://192.168.8.103:4723/status`。

## Exception Evidence（偏差与观察项）

| ID | 级别 | 现象 | 归类 | 处理 | 结果 |
|---|---|---|---|---|---|
| OBS-1 | 中 | 群主实际坐在 8 号、目标 Chainer 在 7 号（相邻）时，两次 `:seat 3 Chainer` 返回 `Failed to apply for seat, because User Chainer has no empty adjacent seat`，而不是 PR 承诺的 `Already sitting next to Chainer`；布局 dump 同时显示 `8号: 群主(Joyer)`。未点击、无 ERROR。 | `expected_branch_not_exercised`（原始盲区未复现，走了既有 occupied 分支；安全但语义与契约字面不一致） | 本轮不修改产品代码；作为 N1 残余风险记录给 D2/后续轮次。合并判据以「无 confirm_seat ERROR / 无切页尾巴 / 无点击群主座」为准 | 已记录，不阻断 D1（AC-003 已显式 skip） |
| OBS-2 | 低 | 陪座目标为多端账号（`Macaron` 与 `𝐎𝐫𝐞𝐨.！🍪`）时，扫描先命中 10 号，永远到不了 12 号，因此「12 号相邻 11 号=群主」的原始几何在尝试 1 中不可达 | `environment_geometry` | 改用「群主移至 8 号、Chainer 在 7 号」构造同等相邻几何（尝试 3/4） | 已构造，见 OBS-1 |
| OBS-3 | 低 | 停止旧服务时 `Ctrl-C` 后进程打印 `KeyboardInterrupt` 但解释器仍挂起（非守护线程），最终以 `kill 901323 901320 901293` 终止 | `ops_observation` | 记录；不属于被测代码行为，未影响候选验证 | 已恢复，候选正常启动 |
| OBS-4 | 低 | 候选窗口 `[W]` 共 2 条：行 **113** `wait_for_element:55 room_name_in_dialog`（启动瞬时，2s）、行 **179** `get_playlist_info:564 play_mode_key drift`（随即自愈） | `known_benign`（run19/run20 已归类） | 不计失败 | 已记录 |

## Chronology
| Time (CST) | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 11:07:20 | Testing Agent | 记录远端基线身份 + 日志行数 | TEST-001 | `ff85aeb9`/`main`/1604 行 | precondition-report.md |
| 11:07:2x | Testing Agent | `w1:pB` Ctrl-C 停旧服务 | Deployment | 11:07:43 `Application stopped` | 基线日志末行 |
| 11:08:22 | Testing Agent | 终止挂起的旧 PID 901293/901320/901323 | Deployment | `STOPPED` | `ps` 输出 |
| 11:08:43 | Testing Agent | `git fetch` + `checkout -B candidate/run21` | Deployment | `Switched to a new branch`，`M appium.sh` 保留 | 11:08:43 输出 |
| 11:09:08 | Testing Agent | `w1:pB` `bash ./run.sh` 拉起候选 | TEST-001 | 新日志 11:09:08 起 | 候选日志首行 |
| 11:09:35 | Testing Agent | 复核 HEAD/分支/进程 | TEST-001 | `90e241b1`/`candidate/run21`/1059742 | §TEST-001 |
| 11:10:42 | Testing Agent | 投递 `:playlist Jazz 官方` | TEST-002 | 11:11:06 消费 | 行 152 |
| 11:12:01 | Bot | 读出 7 首并播放 | TEST-002 | `Found 7 songs` / `Playback started` 11:12:11 | 行 184/192 |
| 11:14:10 | Testing Agent | 投递 `:seat 3 Macaron` | TEST-004 | 命中 10 号，相邻 9 号占用 → 旧文案 | 行 296 |
| 11:15:34 | Testing Agent | 投递 `:seat 3 Chainer` | TEST-003/004 | 11:15:57–11:16:04 全链路成功 | 行 332–347 |
| 11:16:54 | Testing Agent | 投递 `:info` | TEST-005 | 11:17:11 完整回复 | 行 379–404 |
| 11:19:09 | Testing Agent | 投递 `:seat 3 Chainer`（群主 8 号相邻） | TEST-004 | 旧文案 `no empty adjacent seat`，未点击 | 行 436/443 |
| 11:21:15 | Testing Agent | 重复 owner-adjacent 尝试 | TEST-004 | 同结果 | 行 487/494 |
| 11:22:30 | Testing Agent | 汇总证据 | 全部 | E=0、confirm_err=0、read_item_W=0 | 本报告 |

## Final Decision
- **Accepted: 是（accepted）** —— AC-001（N2，必须修复项）、AC-002（N1 错误面）、AC-004（冒烟）、AC-005（构建身份）全部 `passed`；AC-003（N1 语义面）按 D1 指令与契约条款记 `skipped_force_majeure`，并附替代证据（`:seat` 全链路成功 + `confirm_seat` ERROR=0 + 不可复现原因）。
- Failed: 无。
- Blocked/reopened: 无。
- Skipped force majeure: AC-003 / TEST-004（附 OBS-1 偏差说明）。
- Open development demands: 无阻断项。建议后续轮次关注 OBS-1：在真实 owner-adjacent 且座位被读为 occupied 时，陪座返回的是旧文案 `no empty adjacent seat`（安全但非 `Already sitting next to`）。
- Residual risk:
  1. N1 原始「群主自己的座位被读成空座」分支未在真机复现；修复对该盲区的有效性仍只能由 PR 的单测与 8 次历史日志间接支持。
  2. 本任务把群主从 11 号移到 8 号（为构造相邻几何），房间座位状态已改变；候选构建留在远端 `candidate/run21`，等 D2 推进 main。
  3. 候选窗口仅约 13 分钟，整点 12:00 定时歌单刷新未等到；N2 由手动 `:playlist` 实测，与整点路径共用 `_playlist_enter`/`get_playlist_info`。
  4. 取消的播放/topic 变更（Jazz）属正常命令副作用，非缺陷。
- User follow-up required: D2 合并 PR #576 并部署 main（不在本任务范围）。
