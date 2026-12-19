# run60 修复报告（P2-A 非就绪房间空窗自愈 / P2-B `/admin 1` 资料卡重试与失败清理）

- 上游巡检：`docs/patrol/run60-patrol-report.md` §6.2/§7.2（判定 A；P2-A、P2-B）。
- 分支：`fix/run60-patrol-p2`（基于 `origin/main` `7ddbc32`）；worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run60-fix`。
- PR：https://github.com/forchain/UShareIPlay/pull/600 （#600，base=`main`，head=`fix/run60-patrol-p2`）。
- 代码 head commit：`1b138cfa9087d3ced6678fc1a2901a1336afe552`（修复报告为同分支第二个提交）。
- 关联 issue：无（巡检 §4 两个 `gh issue list` 查询均为 `[]`，无 open issue）。
- 远端：未访问远端、未部署、未合并（真机复验由 `run60-accept` 节点执行）。`gh` 操作时活跃账号已是 `forchain`，与 `remote.origin.url` 用户名一致，无需切换。

## 1. 缺陷与根因

### 1.1 P2-A 304s `state.ready` 非就绪空窗（anchors 仅 `input_box_entry`）

**现象**（`run60-patrol-report.md` §3.12）：#599 段 16:46:32→16:51:36 `state.ready` 空窗 304s；
期间 `state.snapshot` 每 ~2s 持续，但 16:46:34→16:51:28（294s / 182 条）anchors 仅
`["input_box_entry"]`（缺 `message_content`）、`foreground_app=Soul`、`ui_lock=none`、无 driver 事件、
主日志 16:46:16→16:51:30 静默；直到 16:51:29 新入站系统消息触发 `chat_backfill` 后恢复。
前序为 16:45:47/56/16:46:08 非房主礼物公告 + 两次 `chat_backfill`（已记录成功关闭 input_box）。
该现象在 #597/#598 亦有同类 anchors-only 历史段（213s / 185s / 371s 等）。

**根因**：`EventManager.react_to_page` 只在 `triggered_count == 0` 时进入未知页面恢复
（`event_manager.py:538` 原逻辑）。房间外壳 `input_box_entry`（`tvChat`）在屏时，仍有
其他受监控元素/事件持续命中（如 `chat_room_title`、`user_count`、`focus_count` 等，
`_process_events_once` 只要元素命中就会计入 `triggered_count`，即使 handler 未产生动作），
因此 `triggered_count > 0` 会每轮把 `_consecutive_unknown_pages` 清零，`press_back` 恢复分支
永远不可达；而 `StatusReporter.update` 只在 `message_content` 在屏时判定 `InChatReady` 并
发 `state.ready`（`runtime_services.py:590`），于是系统停在 `InUnknownPage` 直到外部新消息
重新渲染消息列表。同时 `react_to_page` 的恢复判定以 `second_triggered > 0` 认为已恢复，
即使页面仍是缺 `message_content` 的非就绪页也会被无关事件判成恢复成功。

### 1.2 P2-B 17:22:40 `/admin 1` 命令失败（`manage_admin` E + unknown page back×2）

**现象**（§3.13）：17:22:31 派发 `/admin 1`（target 默认 sender `Joyer`）；17:22:32 打开在线用户抽屉、
找到 Joyer 行并点击；`wait_for_element sender_nickname ... not found within 5 seconds`（17:22:40）
→ W `[online_drawer] 点击 Joyer 后资料卡没有出现` → E `manage_admin:863 - Failed to click user element: Joyer`
→ `command.result success:false`；随后 `/recommend off` success，17:22:44/17:22:46 出现两次
`react_to_page - No events triggered, pressed back to exit unknown page`。对照 16:16 Outlier
`/admin 1` 成功路径资料卡约 4.5s 出现（贴 5s 边界）。Joyer 刚于 17:22:06 left / 17:22:18 entered，
且 17:21:58/17:22:06 刚出现两次 `Online users count mismatch`。

**根因**：
1. `SoulOnlineDrawerDriver.open_member_profile` 只点击一次在线用户行并固定等待
   `PROFILE_CARD_TIMEOUT=5s`（`online_drawer_driver.py:313-334`、`ports.py:208`）。
   列表刷新/行重绘后点击未使资料卡在 5s 内出现即硬失败，没有重新定位行再点；5s 对正常路径已贴边。
2. `ManageAdmin.manage_admin` 在 `open_member_profile` 返回 False 的失败路径直接返回 error
   （`use_cases.py:862-864`），未收掉点击后可能延迟弹出的资料卡；`drawer_session` 退出时的
   `_ensure_closed()` 只在 `online_users` 容器仍在时走 `ivClose`，资料卡已弹出/替换层级时
   会跳过收尾，留下未知页面，导致主循环两次 `react_to_page` press_back。
3. `SoulOnlineDrawerDriver.close()` 点击关闭键后忽略 `wait_for_element_disappear` 的返回值，
   只要点到按钮就返回 True 并记录「在线用户抽屉已关闭」，即使元素仍赖在屏上。

## 2. 修复 diff 摘要

改动遵循 AGENTS.md：Surgical、Early Return、即用即查（不跨 await 复用旧元素）、Logging Policy
（仅行为触发/状态切换/失败记录日志）、禁止无要求兼容层。

- `src/ushareiplay/adapters/inbound/ui_events/event_manager.py`
  - 新增 `NON_READY_RECOVERY_TIMEOUT = 20.0`、`_non_ready_since` 与 `_is_non_ready_room(screen)`：
    仅当 Soul 前台、anchors 含 `input_box_entry` 且缺 `message_content`（且配置声明了
    `message_content`）时视为非就绪房间。
  - `react_to_page(page_source, *, screen=None)`：
    - `process_current_screen` 把已算好的 `screen` 传入，避免重复解析；直接调用（无 screen）
      保持原行为，不做非就绪判定。
    - 非就绪房间 + `triggered_count > 0`、`ui_lock` 空闲、未暂停、未让出操作员输入时累计
      `_non_ready_since`；持续 ≥20s 置 `non_ready_recovery_due`。`ui_busy`/`paused`/非房间就绪/
      无事件命中时清零计时，避免把正常转场/命令工作期当卡死。
    - 恢复分阶段：先实时 `ensure_chat_window_closed()` 并复检 anchors；仍不就绪则
      `switch_to_app` + 等待 page_source + 复检 anchors（不再重复执行本轮事件批次，避免副作用
      重复）；仍不就绪才走既有 `press_back` 与 `_consecutive_unknown_pages` / force-close 兜底。
    - 非就绪状态下不再因 `triggered_count > 0` 清零未知页计数；恢复成功才清零。
    - 仅触发恢复记 WARNING（含缺失时长与 anchors）、恢复成功记 INFO、按 back 记 WARNING；
      不逐轮刷日志。
- `src/ushareiplay/modules/room/ports.py`
  - 新增 `PROFILE_CARD_OPEN_ATTEMPTS = 2`。
- `src/ushareiplay/adapters/outbound/appium/soul/online_drawer_driver.py`
  - `open_member_profile` 循环最多 2 次：每次重新 `_find_row_element` 定位行再点击（不复用
    旧元素），等待超时后重试前与最终失败前都再判一次 `is_profile_card_open()`（覆盖延迟弹出）；
    重试间隔复用 `PROFILE_CARD_RETRY_SETTLE_SECONDS`；重试记 WARNING。
  - `close()` 仅当 `wait_for_element_disappear` 返回 True 时返回 True，否则继续试下一个 key
    并如实返回 False。
- `src/ushareiplay/modules/room/use_cases.py`
  - `manage_admin` 在 `open_member_profile` 失败返回 error 前调用 `_close_admin_overlays()`
    收尾可能残留的确认框/资料卡/抽屉，避免 unknown page 残留。
- 测试：
  - `tests/test_event_processing_interface.py`：新增非就绪房间超阈值恢复（含仍不就绪 → 按 back）、
    阈值前不恢复且 ready 重置计时、关闭聊天窗即恢复不按 back、switch_to_app 复检锚点恢复且不重放
    事件批次、`ui_lock` 忙时重置计时；`FakeLogger` 增加 info/warning 记录；更新 fake
    `react_to_page` 签名接收 `screen`。
  - `tests/test_online_drawer_manager.py`：新增首次超时后重定位再点成功（2 次行查询/2 次点击）、
    资料卡延迟出现不重复点击、两次均失败点击 2 次、`close()` 元素不消失返回 False；Stub 的
    `wait_for_element_disappear` 在 `elements_stay` 时如实返回 False。
  - `tests/test_admin_via_online_drawer.py`：新增 `open_member_profile` 超时后资料卡延迟弹出时
    `manage_admin` 失败返回前将其收干净（无 back、抽屉/卡片均关闭）。

## 3. 测试结果（真实输出）

定向测试：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest \
    tests/test_event_processing_interface.py tests/test_event_manager_runtime_context.py \
    tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py \
    tests/test_room_admin_use_case.py -q
178 passed in 3.70s
```

相关回归（event/runtime/online/drawer/admin/chat/backfill/soul/seat/message/gesture/status/state）：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ \
    -q -x -k "event or runtime or online or drawer or admin or chat or backfill or soul or seat or message or gesture or status or state"
1601 passed, 1732 deselected in 210.92s (0:03:30)
```

全量回归：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ -q
3334 passed in 304.27s (0:05:04)
```

lint（仓库无正式 lint 门禁；使用 PATH 上 `ruff 0.12.7`，按 7 个改动文件）：

```text
$ ruff check --isolated --select F,E9 src/.../event_manager.py src/.../online_drawer_driver.py \
    src/.../ports.py src/.../use_cases.py tests/test_event_processing_interface.py \
    tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py
仅 1 条既有 F541（tests/test_admin_via_online_drawer.py 既有行 `assert f"card:open:链子"`），
本次改动行无新增。
```

## 4. 未验证项与残留风险

- **真机复验待 `run60-accept` 部署后执行**（本节点未碰远端）：
  - P2-A：下一次房间外壳在屏却缺 `message_content`（礼物公告/chat_backfill/标题/主题/Timer
    场景）时，应在 ~20s 内出现 `Soul room page missing message_content anchor ...; attempting
    recovery` WARNING，随后恢复 `state.ready`（目标相邻间隔 <90s、无持续仅 `[input_box_entry]`
    的 snapshot）；关注恢复是走 `ensure_chat_window_closed()`、复检路径还是 `press_back`。
  - **`press_back` 兜底风险**：若锚点超时后真实页面是房间主界面（仅消息列表未渲染），按返回可能
    触发退出派对/房间重进流程；该路径按巡检建议「必要时 press_back」保留，若真机观察到误退房，
    下一轮应优先调整恢复动作为页内刷新（如重开聊天窗）而不是直接 back。
  - **误触发风险**：阈值 20s 内且 `ui_lock` 空闲、页面为 Soul 房间外壳但缺 `message_content`
    的合法长转场（尚未观测到）可能触发恢复；目前仅脚本化模拟，无真机样本。
  - P2-B：下一次 `/admin 1`（含刚重进用户、自目标、房管目标）确认 `command.result success:true`、
    无 `manage_admin` E、无 `sender_nickname` 5s 超时 W；首次点行未弹卡片时观察是否重试成功；
    失败路径不再残留 unknown page（无 `react_to_page` press_back ×2）。`AlreadyRoomAdmin` 精确
    分支仍无真机样本。
  - `close()` 改为按消失结果返回后，若真机 `ivClose` 点击无效，收尾日志会从原来的「已关闭」
    变为「未能通过 ivClose 关闭在线用户抽屉」WARNING（如实暴露）。
- **16:46:34 的 UI 触发源仍无法确证**（无当时 page_source/截图）；按巡检 §7.2 建议以通用锚点
  超时恢复兜底，未定位具体浮层/页面来源。
- **未实现巡检 §7.2 第 2 条「chat_backfill 收尾即时锚点校验」**：16:46 证据显示两次 backfill
  在 16:46:08/16:46:16 均记录成功关闭、16:46:26–32 仍正常 ready，18s 后才掉为非就绪，即时校验
  覆盖不到该时序；且每次 backfill 增加锚点等待会拖慢补漏。通用非就绪超时恢复已覆盖后续任何
  路径造成的持续缺失。
- **在线列表一致性未改**：`Online users count mismatch`（D 级）与 `/admin` 前的列表稳定性不在
  本次最小修复范围；本轮以 open_member_profile 重试与失败清理缓解。
- 未做脚本化真机 E2E（#589/#592/#593/#587 既有缺口仍在）。

## 5. 未做的事（明确）

- 未做验收、合并、部署、归档提交、删除 worktree；未访问/修改远端 `192.168.8.103`；未投递任何机器人命令。
- 未修改 `.commandcode/`，未扩修 P3 观察项（19:00 playlist 首试 stale、事件驱动瞬态 W、
  `play_mode_key` drift）、run59-P2-1/P2-2 验证项（本轮无样本）、#598 超时/退避样本、
  run54 #1 `AlreadyRoomAdmin`、#596 markers、历史 W/E/TB 或任何不属 §7.2 P2-A/P2-B 的代码。
- 未提高 `PROFILE_CARD_TIMEOUT`（保留 5s 首等，通过重试覆盖延迟弹出）；未改在线人数刷新/列表
  一致性逻辑；未改 `ensure_chat_window_closed` / `chat_backfill` 既有收尾流程。
