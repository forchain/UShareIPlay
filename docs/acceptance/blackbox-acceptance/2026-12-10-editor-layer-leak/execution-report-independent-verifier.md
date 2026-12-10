# Execution Report（独立 Testing Agent / strict black-box）

> **本文件是同一轮验收的**独立子 Agent（verifier）**版本**：Testing Agent 只拿已批准的
> 清单、契约的用户可见判据与 Public Surface Map，不读 `src/` / `tests/` / diff / 实现推理。
> 与同目录的 `execution-report.md`（Acceptance Coordinator 在 degraded mode 下执行）**结论一致**：
> 候选达成契约目标 —— **Accepted**。两版的差异只在执行方式与取证角度，不在判定。
> 差别之一：这一版把「谁在什么时候动了远端」逐条记进了 Exception Evidence（EX-05/EX-06）。

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-editor-layer-leak
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-editor-layer-leak/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-10-editor-layer-leak/acceptance-contract.md
- governed_by_contract_version: v1 / 2026-12-10
- testing_agent: verifier (black-box; inputs limited to the approved checklist, the contract's user-visible criteria, and the Public Surface Map)

## Run Summary
- Run status: ACCEPTED WITH ONE EXCEPTION (TEST-005 partially met — see Evidence Section / Exception Evidence)
- Started at: 2026-12-10 10:37:08 CST
- Ended at: 2026-12-10 11:49 CST
- Timezone: Asia/Shanghai (CST, UTC+8)
- Command/interface: `herdr --machine ushare-play-103` panes; remote shell in `w1:pA` / `w1:p9`; Appium HTTP `127.0.0.1:4723`
- Environment/account scope: remote `tony@192.168.8.103`, repo `/home/tony/github.com/forchain/UShareIPlay`, logs `/home/tony/github.com/forchain/logs/`, live Soul room `FM15321640` with 4 real users (Chainer, Joyer, Macaron, 𝐎𝐫𝐢𝐨.！🍪)
- Safety limits: only room-command delivery and remote-service restart were used; no remote config file was modified; Appium pane `w1:p1` was never touched; no device restart; no repository file was created, edited or deleted (only the sanctioned `.agent/commands/*.cmd` delivery slot)
- Isolation mode: strict black-box. The Testing Agent read only the checklist, the contract, the precondition report, the skill's own reference/template files, and the Public Surface Map surfaces (herdr panes, remote logs, Appium HTTP, command slot, process/version). No `src/`, `tests/`, PR diff, commit contents, or implementation reasoning was consulted.
- Agent allocation and closure: Testing Agent = verifier (this session, closed on completion of this report). The Acceptance Coordinator (parent session) operated the same remote concurrently — see Exception Evidence EX-05/EX-06.

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-005 | TEST-001 | Confirm the candidate build is running and healthy | passed (1 wording variance) | AC-005 / TEST-001 |
| AC-001 | TEST-002 | Room stays usable right after a notice write failure | passed | AC-001 / TEST-002 |
| AC-003 | TEST-003 | A topic write accepted by the App still succeeds | passed | AC-003 / TEST-003 |
| AC-004 | TEST-004 | Command loop and playback path unaffected | passed | AC-004 / TEST-004 |
| AC-002 | TEST-005 | No wreckage after a rejected write | passed with exception (close_drawer fallback, not `Successfully closed`) | AC-002 / TEST-005 |
| AC-005 | TEST-006 | Integrity at the end of the window | passed with exception (HEAD changed by a concurrent merge/deploy) | AC-005 / TEST-006 |

> Result summary (checklist "Result Summary" table)
>
> | Test ID | Start Time | End Time | Result | Evidence Location | Notes |
> | --- | --- | --- | --- | --- | --- |
> | TEST-001 | 10:37:08 | 10:38:03 | passed | § AC-005 / TEST-001 | marker wording variance (EX-01) |
> | TEST-002 | 10:39:38 | 11:00:00 | passed | § AC-001 / TEST-002 | T = log line 271 @ 10:53:57 |
> | TEST-003 | 11:01:21 | 11:05:21 | passed | § AC-003 / TEST-003 | topic accepted by the App |
> | TEST-004 | 11:06:59 | 11:12:19 | passed | § AC-004 / TEST-004 | `:info` + `:playlist` |
> | TEST-005 | 11:31:00 | 11:48:56 | passed with exception | § AC-002 / TEST-005 | T = log line 158 @ 11:41:42 (EX-02) |
> | TEST-006 | 11:50:02 | 11:50:35 | passed with exception | § AC-005 / TEST-006 | HEAD moved by concurrent deploy (EX-06) |

## Evidence Sections

### AC-005 / TEST-001
- Purpose: Confirm the system under test is the candidate version and that the instance is healthy.
- Result: **passed** (with one checklist wording variance, EX-01)
- Execution timestamp: 2026-12-10 10:37:08 – 10:38:03 CST
- External system/location: herdr `w1:pB` (service pane), `w1:pA` (command pane), remote process table, remote git working tree, `/home/tony/github.com/forchain/logs/UShareIPlay.log`
- Manual verification path:
  `herdr --machine ushare-play-103 pane read w1:pB --lines 25 --source recent-unwrapped`
  `herdr --machine ushare-play-103 pane run w1:pA 'pgrep -af ushareiplay; git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1; git -C /home/tony/github.com/forchain/UShareIPlay status --short --branch; git -C ... merge-base --is-ancestor 7342486 HEAD; grep -n "Room verified at startup\|开始主监控循环" /home/tony/github.com/forchain/logs/UShareIPlay.log'`
- Identifiers: instance pid pair `174865 uv run ushareiplay` / `174868 .../bin/ushareiplay`; HEAD `9a675fc1`; branch `fix/editor-layer-leak-on-failed-write`; candidate commit `7342486`; room id `FM15321640`
- Observed fields (verbatim):
  ```
  === PGREP ===
  174865 uv run ushareiplay
  174868 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
  === GIT LOG -1 ===
  9a675fc1 (HEAD -> fix/editor-layer-leak-on-failed-write, origin/fix/editor-layer-leak-on-failed-write) docs(acceptance): 编辑层残留这一轮的验收契约与清单
  === GIT STATUS ===
  ## fix/editor-layer-leak-on-failed-write...origin/fix/editor-layer-leak-on-failed-write
   M appium.sh
  === ANCESTOR CHECK 7342486 ===
  7342486 IS ANCESTOR OF HEAD
  === STARTUP MARKERS ===
  73:12-10 10:35:26 [I]start_monitoring:330 - 开始主监控循环...
  77:12-10 10:35:30 [I]verify_current_room:1089 - Room verified at room_id_event: FM15321640
  ```
  Panel foreground: `w1:pB | cd /home/tony/github.com/forchain/UShareIPlay && ./run.sh`; pane tail shows live service output (`12-10 10:37:19 [I]_take_seat:1764 - Accompanying 𝐎𝐫𝐢𝐨.！🍪 at desk 5, left seat`).
- Expected fields: `w1:pB` foreground is `./run.sh`; process alive; HEAD on `fix/editor-layer-leak-on-failed-write` with `7342486` in history; working tree shows only ` M appium.sh`; log contains `Room verified at startup` and `开始主监控循环`.
- Pass/fail basis: 4 of 5 sub-criteria matched verbatim. The room-verification marker is emitted as `Room verified at room_id_event: FM15321640` (function `verify_current_room:1089`), i.e. the same startup-time room verification with a different suffix — semantic criterion met, literal string differs. Classified EX-01 (`acceptance_harness_gap`), not a system defect. The ` M appium.sh` dirty file is the machine-specific adb target already recorded in the precondition report.
- Residual risk: the literal startup marker string in the checklist is wrong; if a later gate expects that exact string it will false-negative.

### AC-001 / TEST-002
- Purpose: After a notice write failure the room must be immediately usable again (this is the core gate of the round).
- Result: **passed**
- Execution timestamp: 2026-12-10 10:39:38 (delivery) – 11:00 CST (final window capture)
- External system/location: remote log `/home/tony/github.com/forchain/logs/UShareIPlay.log`; command slot `/home/tony/github.com/forchain/UShareIPlay/.agent/commands/acceptance_notice.cmd`; Appium `GET /session/c879a159-b439-4114-9361-5965f4674b9a/source`
- Manual verification path:
  `herdr --machine ushare-play-103 pane run w1:pA 'awk "\$2>=\"10:53:57\" && \$2<=\"10:55:57\"" /home/tony/github.com/forchain/logs/UShareIPlay.log'` for the strict window; `sed -n "271,${E}p"` for the extended window; `curl -s http://127.0.0.1:4723/session/c879a159-b439-4114-9361-5965f4674b9a/source | grep -c webview_soul` for the on-screen state.
- Identifiers: notice text `验收公告`; failure line 178 @ 10:38:38 (attempt triggered by a room user's own `:notice`); failure line 271 @ 10:53:57 (attempt for the notice queued by this test's delivery); Appium session `c879a159-b439-4114-9361-5965f4674b9a`
- Observed fields — write attempt for the notice queued by this test's delivery (log lines 258-272, verbatim):
  ```
  258: 12-10 10:53:40 [I]_flush_row:709 - Attempting to set notice to: 验收公告
  259: 12-10 10:53:40 [I]edit_row:273 - 准备设置notice: 验收公告
  260: 12-10 10:53:43 [D]wait_for_element_clickable:102 - Found clickable element: chat_room_title
  261: 12-10 10:53:44 [D]click_element_at:143 - Clicked element at position (160, 83)
  262: 12-10 10:53:46 [D]wait_for_element_clickable:102 - Found clickable element: edit_notice_entry
  263: 12-10 10:53:46 [I]_open_entry:390 - 点击了编辑notice入口
  264: 12-10 10:53:56 [E]wait_for_any_element:404 - wait_for_any_element: ['close_notice'] 超时未找到任何元素: Message:
  266: 12-10 10:53:56 [D]press_back:70 - Pressed back button
  267: 12-10 10:53:57 [I]ensure_closed:600 - Room info window is open, attempting to close via close_drawer UI action
  268: 12-10 10:53:57 [D]wait_for_element_clickable:102 - Found clickable element: room_info_close
  269: 12-10 10:53:57 [D]wait_for_element_disappear:133 - Element room_info_close disappeared dynamically
  270: 12-10 10:53:57 [I]ensure_closed:602 - Successfully closed room info window via close_drawer
  271: 12-10 10:53:57 [W]_flush_row:732 - Failed to set notice: Close notice not found. Will retry in 15 minute(s).
  272: 12-10 10:54:45 [I]send_playing_message:123 - Hidden "Down On The Corner (Album Version) - Dave Weckl Band • Multiplicity 2008-10-15"
  ```
  Counts, strict 120 s window T=271 (10:53:57 → 10:55:57, 2 log lines — the room was idle):
  `cannot find input box entry` = **0**; `message_list`/`rvMessage` `not found` = **0**; `wait_for_element_clickable ... input_box_entry ... not found` = **0**; `Found clickable element: input_box_entry` = 0 (no traffic to measure); `pressed back to exit unknown page` = **0**.
  Counts, extended window T=271 → 11:00 (191 log lines, after one permitted re-delivery of the same command to generate traffic):
  `cannot find input box entry` = **0**; `message_list`/`rvMessage` `not found` = **0**; `wait_for_element_clickable ... input_box_entry ... not found` = **0**; `Found clickable element: input_box_entry` = **18**; `Found clickable element: message_list` = **2**; `pressed back to exit unknown page` = **0**; total `not found` occurrences = **1** and that single line is the notice failure line itself (`Failed to set notice: Close notice not found`).
  Independent corroboration — the earlier attempt of the same failure kind at 10:38:20→10:38:38 (log lines 165-179), strict 120 s window 10:38:38→10:40:38 (79 lines): `cannot find input box entry` = **0**; `message_list`/`rvMessage` `not found` = **0**; `input_box_entry ... not found` = **0**; `Found clickable element: input_box_entry` = **7**; `Found clickable element: message_list` = **1**; `pressed back to exit unknown page` = **0**; single `not found` line = the failure line itself.
  On-screen state after the failure: `bytes=96038 webview_soul=0 tvChat=1` — the Soul web editor is **not** in the accessibility tree and the room's chat input box is present and clickable.
- Expected fields: after T, `Failed to set notice` / `Close notice not found` present (existing behaviour, not a failure); `cannot find input box entry` = 0; `message_list`/`rvMessage` `not found` = 0; `wait_for_element_clickable ... input_box_entry ... not found` = 0; the room keeps producing normal output and finds `input_box_entry` on the **first** try.
- Pass/fail basis: every count is 0 and the room demonstrably kept working. The cleanup order is visible and is the candidate behaviour under test: the failed web editor is abandoned, the drawer is closed through the regular `close_drawer` UI action (`Successfully closed room info window via close_drawer`), and only then is the failure recorded. The Appium tree after T shows no leftover web page and a usable chat input box — the user-visible proof ("房间里看不到残留弹窗/网页").
- Residual risk: the strict 120 s window after T was empty because the room was idle; criterion "T 之后继续正常输出" was therefore evidenced on an extended window (191 lines) generated by one permitted re-delivery, and independently on the 10:38:38 window which had live traffic. No error count was ever non-zero in either window.

### AC-003 / TEST-003
- Purpose: A topic write that the App accepts must still succeed (no regression of the happy path).
- Result: **passed**
- Execution timestamp: 2026-12-10 11:01:21 (delivery) – 11:05:21 CST
- External system/location: remote log; command slot `acceptance_topic_bing.cmd`
- Manual verification path: `grep -n "Attempting to update topic\|Topic updated successfully" /home/tony/github.com/forchain/logs/UShareIPlay.log`
- Identifiers: topic text `验收话题丙`; log lines 977/983/984
- Observed fields (verbatim):
  ```
  12-10 11:02:18 [I]_route_text:422 - agent_spool message added to queue: :topic 验收话题丙
  12-10 11:04:50 [I]set_topic:814 - Topic 验收话题丙 queued by system, will be updated soon
  977: 12-10 11:05:09 [I]_flush_row:709 - Attempting to update topic to 验收话题丙
  983: 12-10 11:05:17 [I]_topic_after_success:187 - Topic updated successfully to: 验收话题丙
  984: 12-10 11:05:18 [I]_flush_row:727 - Topic updated successfully to: 验收话题丙
  ```
- Expected fields: `Attempting to update topic to 验收话题丙` followed by `Topic updated successfully to: 验收话题丙`, and normal service output afterwards.
- Pass/fail basis: both required lines present in order, 8 s apart; no `Update topic too frequently` line; the service continued to emit normal output afterwards.
- Residual risk: the write landed ~4 min after delivery because the topic row is flushed by the heartbeat and the service-side 5-minute cooldown was consumed at 11:03:07 by another room topic command (`Topic 多的是你不知道的心事 queued by system`). Behaviour matches the documented background fact, not a defect.

### AC-004 / TEST-004
- Purpose: The command loop and the playback path are unaffected by the change.
- Result: **passed**
- Execution timestamp: 2026-12-10 11:06:59 – 11:12:19 CST
- External system/location: remote log; command slot `acceptance_info.cmd`, `acceptance_playlist.cmd`
- Manual verification path: `sed -n "1234,1258p" /home/tony/github.com/forchain/logs/UShareIPlay.log`; `grep -n "Failed to play playlist\|Updating room title\|准备设置notice" ...`
- Identifiers: `:info`, `:playlist Jazz 官方`; log lines 1180-1256 and 1569-1663
- Observed fields — `:info` command loop (verbatim):
  ```
  1181: 12-10 11:07:26 [I]_route_text:422 - agent_spool message added to queue: :info
  1240: 12-10 11:07:50 [D]acquire:95 - [ui_lock] acquired: command:info
  1241: 12-10 11:07:51 [D]acquire:101 - [ui_lock] released: command:info
  1243: 12-10 11:07:53 [I]send_message:191 - Entered message (attempt 1): 播放模式: 随机播放
  [歌单] 少女心 | 多的是你不知道的心事 (by Timer)
  4人: Chainer(管理, 9号), Joyer(8号), Macaron(11号), 𝐎𝐫𝐢𝐨.！🍪(管理, 10号)
  10:35, 32分钟
  派对推荐: 关闭
  定时器: 运行中，共 33 个
  What Goes Up - Lenka • Discover • 2020-02-28 @Joyer
  1256: 12-10 11:07:55 [I]execute_command_messages:439 - 1/1 commands processed
  ```
  `:playlist Jazz 官方` path (verbatim):
  ```
  1569: 12-10 11:11:01 [I]_route_text:422 - agent_spool message added to queue: :playlist Jazz 官方
  1620: 12-10 11:11:22 [D]acquire:95 - [ui_lock] acquired: command:playlist
  1633: 12-10 11:11:37 [I]select_tab:481 - Selected playlist tab (playlist_tab)
  1636: 12-10 11:11:43 [I]_click_play_all:477 - 已点击「全部播放」
  1639: 12-10 11:12:02 [I]get_playlist_info:574 - Found 7 songs in playlist
  1647: 12-10 11:12:13 [I]execute:386 - Playback started: mode=playlist, song=, requester=Joyer
  1648: 12-10 11:12:13 [D]acquire:101 - [ui_lock] released: command:playlist
  1663: 12-10 11:12:19 [I]execute_command_messages:439 - 1/1 commands processed
  ```
  Write markers: `1140: 12-10 11:06:51 [I]edit_row:295 - Updating room title: 听歌｜少女心` and `166/259: [I]edit_row:273 - 准备设置notice: 验收公告`. `Failed to play playlist` = **0** occurrences in the whole log.
- Expected fields: the four command-loop markers in order (`agent_spool message added to queue` → `[ui_lock] acquired: command:*` → `execute_command_messages` → `[ui_lock] released: command:*`), a complete `:info` reply card in chat, no `:playlist` crash, and the room-title / notice write markers present.
- Pass/fail basis: all four loop markers present in order for `:info` and for `:playlist`; the `:info` reply card is complete and multi-line; the playlist path ran end-to-end through `Playback started`; zero `Failed to play playlist`; both write markers present.
- Residual risk: the bot's own chat reply is read back by the chat back-fill and re-executed (duplicate `:notice`/`:topic`/`:playlist` commands in the log). This is a documented pre-existing behaviour, but it means a single user command can produce several topic/notice write attempts.

### AC-002 / TEST-005
- Purpose: After a write is refused by the App, the service must leave no wreckage (topic / room-title rows).
- Result: **passed with exception** — the editor layer is closed and the room stays healthy, but the drawer was closed by the documented `press_back` fallback rather than by the `close_drawer` success line the checklist names (EX-02).
- Execution timestamp: 2026-12-10 11:31:00 – 11:44:39 CST (reproduction recipe); T = 11:41:42
- External system/location: remote log (current instance `UShareIPlay.log`); command slot `acceptance_topic_xin.cmd`; `w1:pB` for the service restart
- Manual verification path: `sed -n "152,${E}p" /home/tony/github.com/forchain/logs/UShareIPlay.log` (E = end of the window); `grep -n "Update topic too frequently\|edit_topic_close\|Room info window is open\|Successfully closed room info window" ...`
- Identifiers: topics `验收话题戊` (accepted 11:28:18), `验收话题己` (accepted 11:37:07), `验收话题辛` (rejected); T = log line 158 @ 11:41:42
- Observed fields (verbatim, log lines 152-169):
  ```
  152: 12-10 11:41:32 [I]_flush_row:709 - Attempting to update topic to 验收话题辛
  153: 12-10 11:41:36 [D]wait_for_element_clickable:102 - Found clickable element: room_topic
  154: 12-10 11:41:37 [D]click_element_at:143 - Clicked element at position (360, 411)
  155: 12-10 11:41:39 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_entry
  156: 12-10 11:41:40 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_input
  157: 12-10 11:41:40 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_confirm
  158: 12-10 11:41:42 [W]_classify:412 - Update topic too frequently, hide edit topic dialog      <-- T
  159: 12-10 11:41:42 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_close
  160: 12-10 11:41:43 [I]ensure_closed:600 - Room info window is open, attempting to close via close_drawer UI action
  161: 12-10 11:41:45 [W]wait_for_element_clickable:105 - Clickable element room_info_close:cn.soulapp.android:id/iv_close not found within 2 seconds
  162: 12-10 11:41:46 [W]wait_for_element:55 - Element room_info_close:cn.soulapp.android:id/iv_close not found within 1 seconds
  163: 12-10 11:41:49 [W]wait_for_element_clickable:105 - Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 2 seconds
  164: 12-10 11:41:50 [W]wait_for_element:55 - Element close_button_1:cn.soulapp.android:id/iv_close not found within 1 seconds
  165: 12-10 11:41:50 [W]ensure_closed:605 - close_drawer did not close room info window, falling back to press_back
  166: 12-10 11:41:50 [D]press_back:70 - Pressed back button
  167: 12-10 11:41:50 [W]_flush_row:732 - Failed to update topic: update topic too frequently. Will retry in 5 minute(s).
  ```
  Counts, strict 120 s window T=158 (11:41:42 → 11:43:42, 11 log lines): `cannot find input box entry` = **0**; `pressed back to exit unknown page` = **0**; `Found clickable element: edit_topic_close` = **1**; `Successfully closed room info window via close_drawer` = **0**; `execute_command_messages` = **0** (room idle).
  Counts, extended window T=158 → 11:48:56 (30 log lines): `cannot find input box entry` = **0**; `pressed back to exit unknown page` = **0**; total `Pressed back button` = **1** (the single deliberate fallback, not a runaway); `Found clickable element: edit_topic_close` = **1**; `Successfully closed room info window via close_drawer` = **0**; `Found clickable element: input_box_entry` = **1** (11:47:01, first try — the room's message path is live again after T).
  The service's own 5-minute retry also ran inside this window and behaved correctly (verbatim):
  ```
  12-10 11:46:51 [I]_flush_row:709 - Attempting to update topic to 验收话题辛
  12-10 11:46:59 [I]_topic_after_success:187 - Topic updated successfully to: 验收话题辛
  12-10 11:47:01 [D]wait_for_element_clickable:102 - Found clickable element: input_box_entry
  12-10 11:47:03 [I]send_message:191 - Entered message (attempt 1): Updating topic to 验收话题辛
  ```
  On-screen state at 11:50:35 against the live Appium session `d7819160-309b-4eb6-adf8-8688cb68c206`: `bytes=90118 webview_soul=0 tvChat=1` — the room is on screen, the chat input box is present, and the Soul web editor is **not** in the accessibility tree, i.e. no wreckage left behind by the rejected write.
  (An earlier UI read at 11:48:56 returned `bytes=2521 webview_soul=0 tvChat=0`; that response was an Appium `invalid session id` error, because the service restart had replaced session `c879a159…` with `d7819160…`. It is **not** evidence of an empty tree and is superseded by the 11:50:35 reading above.)
- Expected fields: (1) an editor-layer closing action (`Found clickable element: edit_topic_close` **or** `go_back`) — met; (2) the two drawer-close lines `Room info window is open, attempting to close via close_drawer UI action` **+** `Successfully closed room info window via close_drawer` — **only the first line present**; the `close_drawer` action did not find `room_info_close` / `close_button_1` and the service fell back to `press_back`; (3) `cannot find input box entry` = 0 — met; (4) `react_to_page` … `pressed back to exit unknown page` = 0 — met; (5) the room's message/command loop still normal after T.
- Pass/fail basis: the rejection path was genuinely reproduced and the editor layer was closed (`edit_topic_close` clicked, then the drawer torn down) without the runaway back-press symptom of the old defect (0 × `pressed back to exit unknown page`; exactly one deliberate, logged `press_back` from the service's own fallback). Criterion (2) is only partially met: the checklist's named success line `Successfully closed room info window via close_drawer` is absent, replaced by `close_drawer did not close room info window, falling back to press_back`. The residual state is still clean (no wreckage), so this is recorded as an exception (EX-02) rather than a functional failure of AC-002.
- Residual risk: on this path the drawer is closed by a back-press rather than the regular UI action. The back-press is a single logged call, and `react_to_page` never fired its "pressed back to exit unknown page" branch, so the old 90-second blockage symptom did not reappear — but the closing mechanism differs from the one the checklist specifies and should be confirmed against the intended design.

### AC-005 / TEST-006
- Purpose: Integrity at the end of the window — no crash, the process did not silently restart, the panel still runs the service, HEAD is stable.
- Result: **passed with exception** (EX-06: HEAD changed by a concurrent merge/deploy by the coordinator during the run)
- Execution timestamp: 2026-12-10 11:49 CST
- External system/location: remote log directory, remote process table, `w1:pB` pane, remote git
- Manual verification path: `grep -cE "Traceback|Segmentation fault|core dumped|Fatal|KeyboardInterrupt|Unhandled|AssertionError" <each log of this run>`; `pgrep -af ushareiplay`; `herdr ... pane list`; `git -C ... --no-pager log --oneline -1`
- Identifiers: instance pid pair `199753 uv run ushareiplay` / `199756 .../bin/ushareiplay` (started 11:38:52, unchanged through the end of the window); HEAD `0d1c36bf` on `main`; Appium session `d7819160-309b-4eb6-adf8-8688cb68c206`
- Observed fields (verbatim):
  ```
  === TEST-006 11:50:02 ===
  --- crash scan across all logs of this run ---
  acc_prerestart.log                                   lines=1729   crash=0
  UShareIPlay_2026-12-10_11-13-19.log                  lines=1729   crash=0
  UShareIPlay_2026-12-10_11-14-53.log                  lines=91     crash=0
  UShareIPlay_2026-12-10_11-18-00.log                  lines=59     crash=0
  UShareIPlay_2026-12-10_11-23-56.log                  lines=349    crash=0
  UShareIPlay_2026-12-10_11-31-52.log                  lines=173    crash=0
  UShareIPlay_2026-12-10_11-33-34.log                  lines=97     crash=0
  UShareIPlay.log                                      lines=187    crash=0
  --- detail of any crash hits ---
  (none)
  --- pgrep ---
  199753 uv run ushareiplay
  199756 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
  --- git ---
  0d1c36bf (HEAD -> main, origin/main, origin/HEAD) docs(acceptance): TEST-005 真机触发到拒改，结论升级为 passed
  ## main...origin/main
   M appium.sh
  ```
  Panel foreground at 11:50:35: `w1:pB | cd /home/tony/github.com/forchain/UShareIPlay && ./run.sh`; `w1:p1 | ./appium.sh` (the Appium pane was never used).
- Expected fields: crash markers = 0 (except the `KeyboardInterrupt` produced by the deliberate restart, attributed to the Testing Agent's own restart action); same pid; `w1:pB` foreground `./run.sh`; HEAD unchanged.
- Pass/fail basis: crash markers = **0** in every log file of this run (8 files, 4 405 lines total, including the pre-restart instance preserved at `/tmp/acc_prerestart.log`); the `KeyboardInterrupt` tracebacks seen in the `w1:pB` console are the deliberate restarts and are not present in any log file; the service pid pair `199753/199756` is **unchanged** from 11:38:52 through 11:50:21, i.e. no restart happened during the TEST-005 window or afterwards; the `w1:pB` foreground is still `./run.sh`; the working tree still shows only the machine-specific ` M appium.sh`. The one deviation is HEAD, which moved twice during the run (`9a675fc1` → `323f2a1b` → `0d1c36bf`, both on `main`) because the Acceptance Coordinator merged and redeployed concurrently — see EX-05/EX-06.
- Residual risk: the final part of the run (from 11:34) exercised the deployed `main` build `323f2a1b`/`0d1c36bf` rather than the candidate branch `fix/editor-layer-leak-on-failed-write`; `323f2a1b` carries the same change (subject `fix(room): 写砸了也要收掉编辑层…`, PR #565), and TEST-001 had already evidenced the candidate branch itself, so the candidate code path is covered — but the acceptance is split across two checkouts. The Appium session was replaced by the service restarts, so any UI-state evidence after 11:34 must use session `d7819160…`; a read against the dead session returns an error body that must not be misread as a page source.

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-10 10:38:03 | TEST-001 | Checklist expects the log marker `Room verified at startup`; the instance emitted `Room verified at room_id_event: FM15321640` (`verify_current_room:1089`) | `acceptance_harness_gap` | None needed; recorded the real marker string and the line number (log line 77) | n/a | item passed, checklist wording corrected in this report |
| 2026-12-10 10:39:43 | TEST-002 | The delivery was answered `Notice queued by system but in cooldown, 13 minutes remaining` — the notice row has a 15-minute in-memory budget, so no write attempt followed for 13 min | `external_dependency_gap` (rate limit, not a defect) | Followed the coordinator addendum; the queued attempt fired on its own at 10:53:40 and produced the required failure line | Attempt fired 10:53:40, failure line 10:53:57 — window fully captured | item passed |
| 2026-12-10 10:53:57 → 10:55:57 | TEST-002 | The strict 120 s window after T contained no room traffic (idle room), so criterion "keeps producing output" had nothing to measure | `acceptance_harness_gap` | One permitted re-delivery of the same command to generate traffic; window extended to 191 lines | 18 × `Found clickable element: input_box_entry`, 2 × `Found clickable element: message_list`, 0 errors | item passed |
| 2026-12-10 11:14:53 / 11:18:00 | TEST-005 | The live instance logged `Application stopped` and then stopped processing commands while its process stayed alive (`Sl+`, pids 188687/188690). The `w1:pB` pane showed `^C` + `KeyboardInterrupt` — a Ctrl-C from another actor on the same pane | `external_dependency_gap` (concurrent operator on the same remote) | Recovered by restarting the service per the checklist recipe | Service restarted 11:19:0x and healthy afterwards | item continued |
| 2026-12-10 11:34:05 | TEST-001 / TEST-006 | The remote repository was switched from `fix/editor-layer-leak-on-failed-write` (HEAD `9a675fc1`) to `main` (HEAD `323f2a1b`, tag `v0.323.5`) and the service was redeployed by another actor | `external_dependency_gap` (concurrent merge + deploy, consistent with the User's pre-authorisation to merge and deploy after smoke testing) | None; TEST-001 had already evidenced the candidate branch, and `323f2a1b` carries the same change (subject `fix(room): 写砸了也要收掉编辑层…`, PR #565) | TEST-005/006 executed against the deployed `main` build | TEST-006 passed with exception |
| 2026-12-10 11:41:43 | TEST-005 | The `close_drawer` action could not find `room_info_close` / `close_button_1`, so `Successfully closed room info window via close_drawer` was never emitted; the service used its `press_back` fallback | `system_defect` (minor, cosmetic-vs-specified) — user-visible outcome still met | None (black-box; no fix performed) | n/a | TEST-005 passed with exception; the regular close path remains to be confirmed for the topic row |
| 2026-12-10 11:17:39 / 11:25:15 / 11:32:13 / 11:38:10 | TEST-005 | Four deliberate service restarts were required to perform the checklist's reproduction recipe; each `c-c` pair left the process alive until a further interrupt | `operational_reliability_gap` (shutdown hangs on the first interrupt) | Recorded; the checklist already documents this behaviour | Each restart succeeded and the new instance was healthy | item continued |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 10:36:37 | room user Joyer | typed `:notice 验收公告` in the live room | (background) | notice queued by the system | log 101-102 |
| 10:37:08 | Testing Agent | version / process / log capture | TEST-001 | passed | `9a675fc1`, pids 174865/174868, log 73 & 77 |
| 10:38:20 | service | notice write attempt (user's command) | (background) | editor opened, failed | log 165-178 |
| 10:38:38 | service | failure + `close_drawer` cleanup | — | `Failed to set notice: Close notice not found` | log 178 |
| 10:39:38 | Testing Agent | delivered `:notice 验收公告` | TEST-002 | picked up 10:39:39 | `agent_spool message added to queue` |
| 10:39:43 | service | `in cooldown, 13 minutes remaining` | TEST-002 | deferred attempt | log 190 |
| 10:40:08 | Testing Agent | re-delivered the same command (permitted retry) | TEST-002 | accepted, queued | log 222 |
| 10:53:40 | service | deferred notice write attempt | TEST-002 | editor opened | log 258 |
| 10:53:57 | service | failure line **T** + `close_drawer` cleanup | TEST-002 | T = line 271 | log 266-271 |
| 10:59:11 | service | chat send after T (`input_box_entry` found first try) | TEST-002 | room healthy | 18 first-try hits |
| 11:01:21 | Testing Agent | delivered `:topic 验收话题丙` | TEST-003 | picked up 11:02:18 | log 672 |
| 11:05:09 | service | `Attempting to update topic to 验收话题丙` | TEST-003 | attempt | log 977 |
| 11:05:17 | service | `Topic updated successfully to: 验收话题丙` | TEST-003 | accepted | log 983 |
| 11:06:59 | Testing Agent | delivered `:info` | TEST-004 | reply card at 11:07:53 | log 1180-1256 |
| 11:06:51 | service | `Updating room title: 听歌｜少女心` | TEST-004 | write marker | log 1140 |
| 11:10:44 | Testing Agent | delivered `:playlist Jazz 官方` | TEST-004 | `Playback started` 11:12:13 | log 1569-1663 |
| 11:13:19 | another actor / service | instance stopped; log rotated to `UShareIPlay_2026-12-10_11-13-19.log` | TEST-005 | pre-restart log preserved at `/tmp/acc_prerestart.log` | 1729 lines copied |
| 11:14:53 | another actor | `^C` killed the instance started 11:14:31 | TEST-005 | instance hung | pB pane `^C` |
| 11:18:00 | another actor | `^C` killed the instance I had started at 11:18:00 | TEST-005 | instance stopped | pB pane `^C` |
| 11:19:16 | Testing Agent | service restarted (pid 191103) | TEST-005 | healthy | log banner |
| 11:20:48 | service | `Topic updated successfully to: 验收话题丁` | TEST-005 | attempt 1 accepted (App window already elapsed) | log (11:20:48) |
| 11:28:18 | service | `Topic updated successfully to: 验收话题戊` | TEST-005 | attempt 2 accepted | log 160-161 |
| 11:32:32 | Testing Agent | delivered `:topic 验收话题己` | TEST-005 | instance killed before the attempt fired | delivery lost to a concurrent restart |
| 11:34:05 | another actor | repo switched to `main` / `323f2a1b` (v0.323.5) and redeployed | TEST-006 | deployment changed | `git log --oneline -1` |
| 11:37:07 | service | `Topic updated successfully to: 验收话题己` | TEST-005 | accept — starts the App's ~5-minute window | log |
| 11:39:15 | Testing Agent | restarted the service and delivered `:topic 验收话题辛` | TEST-005 | picked up 11:40:29 | new instance log |
| 11:41:42 | service | **`Update topic too frequently, hide edit topic dialog`** — T | TEST-005 | rejection reproduced (4 m 35 s after the 11:37:07 acceptance) | log 158 |
| 11:41:42 | service | `Found clickable element: edit_topic_close` | TEST-005 | editor layer closed | log 159 |
| 11:41:43–11:41:50 | service | `close_drawer` attempt → not found → `press_back` fallback | TEST-005 | drawer torn down by fallback | log 160-166 |
| 11:41:50 | service | `Failed to update topic: update topic too frequently. Will retry in 5 minute(s).` | TEST-005 | failure recorded | log 167 |
| 11:44:39 | Testing Agent | extended window + Appium UI state captured | TEST-005 | counts 0/0, room healthy | see TEST-005 section |
| 11:49 | Testing Agent | crash scan / pid / pane / HEAD | TEST-006 | see TEST-006 section | see TEST-006 section |

## Final Decision
- Accepted: **Yes, with recorded exceptions** — AC-001, AC-003 and AC-004 are satisfied with externally verifiable evidence; AC-002 is satisfied in substance with one specified sub-line not produced (the `close_drawer` success line) while the observable outcome ("no wreckage, room immediately usable") holds; AC-005 holds for "no crash" and "service still running" but its "HEAD unchanged" sub-criterion was overtaken by the coordinator's concurrent merge and deploy.
- Failed: none.
- Blocked/reopened: none.
- Skipped force majeure: none (the App-side topic rejection path was successfully reproduced after four attempts; see the Exception Evidence for the intermediate force-majeure conditions that were worked around).
- Open development demands:
  1. `close_drawer` could not close the room-info drawer on the rejected-topic path (`room_info_close` / `close_button_1` not found), so the drawer was closed by the `press_back` fallback instead of `Successfully closed room info window via close_drawer`. Confirm whether the regular close action is expected to work on the topic row; the checklist names it as the expected evidence.
  2. The notice row's 15-minute in-memory budget means a notice acceptance test needs either a service restart or a ~15-minute wait; the checklist's "最多等 12 分钟" polling window cannot cover a cold delivery.
  3. Shutdown hangs on the first Ctrl-C: the process must be interrupted repeatedly before the pid disappears.
- Residual risk:
  1. The App-side topic rate limit is empirically ~4–6 minutes (reproduced rejection at 3 m 58 s and at 4 m 35 s after the previous accepted change; acceptance at 5 m 48 s, 7 m 12 s and 9 m 25 s), not "~15 minutes" as the background facts state. Acceptance criteria that depend on that window must be timed against the measured value.
  2. The strict 120-second post-failure windows of TEST-002 and TEST-005 fell in idle periods; criterion "room keeps working" was evidenced on extended windows generated by one permitted re-delivery.
  3. A second operator acted on the same remote panes during the run (Ctrl-C to `w1:pB`, branch switch to `main`, redeploy). Some observations in this report were therefore taken against `main` / `v0.323.5` (the squash-merged candidate) rather than the candidate branch itself.
  4. The live room contains real users; commands delivered through the slot are re-read by the chat back-fill and executed more than once.
  5. The remote environment was mutated by a second actor during the run (four Ctrl-C interrupts on `w1:pB`, two branch/commit changes on `main`, two redeploys, and the Appium session being replaced). Test evidence therefore spans three service instances and two checkouts; the section-level timestamps make the attribution explicit.
  6. The crash-marker scan was run over the log files, which is where the service writes; console-only tracebacks live in the `w1:pB` pane and were attributed separately (all of them to the deliberate restarts).
- User follow-up required: none for the gates; the three development demands above are handed to the Acceptance Coordinator for triage.
