# 修复报告 — run 19（2026-12-12）

- 任务：修复 patrol run19 确认的 D1 / D2 / D3。范围限定为这三项，未碰歌单面、未碰 `appium.sh`。
- 工作树：`fix/seat-card-probe`（分支已从非规范名 `fix-seat-card-probe` 改为 `fix/<slug>`）。
- 基线：`main` @ `f592c39`。
- 方法：先按 `/systematic-debugging` 复现并核对根因，再改；每条根因都用代码核实过，未见与 patrol 报告冲突。

---

## D1（中）— 座位名片昵称探测等待窗口过短

### 确认的根因

- 触发点：`src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:585`（`SeatPanelDriver.avatar_card`）。
- 常量：同文件 `:46 SEAT_CARD_TIMEOUT`（原 `1.5`）、`:47 SEAT_CARD_TAP_SETTLE_SECONDS = 0.3`。
- 判定链：点头像 → 等 `0.3s` → `finder.wait_for_any_element(['souler_name','user_name'], timeout=1.5)`。
- ERROR 的真实来源是 `src/ushareiplay/adapters/outbound/appium/ui/element_finder.py:405-410`
  （`wait_for_any_element` 的 `TimeoutException` 分支，改前在 `:404`），不是 `avatar_card` 的 `except`。
  `wait_for_any_element` 自己吞掉超时并返回 `(None, None)`，所以 `avatar_card` 只拿到 `name_elem=None`，
  `card.name` 保持 `None`，`read_occupant` 返回 `None`。
- 与 patrol 一致：`cardfail=0`（没有 `avatar tap never landed` / `reading seat card failed`），
  证实点击落地、只是昵称渲染晚于 1.5s。属于“等待窗口过短”，不是点击目标问题。
- 另有一条可恢复/硬失败的语义混淆：原代码不区分“名片在屏上但昵称未渲染”和“名片根本没弹出”，
  两者都只表现为那句 element-finder 的 ERROR。

### 改动

1. `element_finder.py`（与 D3 共用）：`wait_for_any_element(..., quiet: bool = False)`。
   `quiet=True` 时超时 **不** 打 ERROR（仍返回 `(None, None)`）；真正的 `except Exception` 仍打 ERROR。
2. `seat_panel_driver.py`：
   - `SEAT_CARD_TIMEOUT` `1.5` → `4.0`。
   - `avatar_card` 的探测改为 `quiet=True`。
   - 在 `card_still_present()` 兜底之后按**实际结局**定级：
     - `card.opened and card.name is None` → WARNING（名片在屏上、昵称慢渲染，可恢复）；
     - `not card.opened` → ERROR（点头像后什么都没弹出来，真正打不开）。
   - `inspect_occupant` / `read_occupant` 的公开签名未动。

### 为什么最小且正确

- 只改一个常量、一个 `quiet` 传参、一段按结局定级的日志；点击策略、关窗证据、`press_back`
  授权逻辑（`card_still_present()` / `_dismiss_card`）全部未动。
- 循环成本：只有**昵称没在窗口内出现**的探测才会等满 4s；昵称一渲染出来就返回，成功探测只多付
  它真实的渲染时间。失败探测每次多等约 2.5s，但 `inspect_occupant` 只对身份仍未知的座位触发
  （`use_cases._resolve_usernames` 的 pending 集），不是每轮 12 个座位全扫，最坏增量有界。
  用 4s 而不是无限等待，是为了在“名片真的打不开”时仍能收敛并关窗。

### 残余风险

- 无法仅凭日志区分“慢渲染”与“名片其实没弹出”。提高窗口后若 `[E]` 仍不降，说明是点击目标
  （仍可能是 `AvatarTapPolicy.STATE_ONLY` 的 ClState 点击问题），需另开任务看真机 dump。
- 慢渲染时每次丢名仍会打一条 WARNING（有行为触发，非轮询噪音），但不再污染 ERROR 频道。

---

## D2（低）— `!stop` 暂停期 `send_message` 误报 ERROR

### 确认的根因

- `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:147`：
  `wait_for_element_clickable('input_box_entry')` 返回 `None` 被一律当成“找不到输入框”。
- 暂停时 `ui/element_finder.py:92-96` 是**主动**返回 `None` 并已打 WARNING；两处语义被压成一个返回值。
- 用 patrol 的相邻行可确认因果：`!stop` → `paused: True` → `wait_for_element_clickable ... skipped` →
  `send_message: cannot find input box entry`。

### 改动

- `soul_handler.py` `send_message`：切前台后、任何 UI 查找前加守卫
  `if self.element_finder.is_interrupted(): return {'error': 'runtime paused, message not sent'}`。
- 复用 `ElementFinder.is_interrupted()`（与 `wait_for_element_clickable` 内部判定同一来源），不新增暂停状态来源。

### 为什么最小且正确

- 暂停期消息仍不发送（返回带 `error` 的 dict，`MessageDispatch.send_screen_message` 据此判为未发送）。
- 不再进入 `cannot find input box entry` 分支，假 ERROR 消失；不暂停时真找不到输入框的 ERROR 保留。
- 没有新增日志，只是不再误报。

### 残余风险

- 守卫与真正的 UI 等待之间存在极小的暂停切换竞态窗口（检查后、等待前恰好暂停）。该窗口内仍可能
  走到旧 ERROR 分支；生产证据里暂停已持续 20+ 秒，本修复覆盖真实场景。不额外加第二层检查，避免冗余。

---

## D3（低）— 公告编辑重试探测把预期超时打成 ERROR

### 确认的根因

- `src/ushareiplay/modules/room/row_editor.py:290`（`click_until`）把
  `driver.wait_for_any((until_key,), timeout=CLICK_RETRY_INTERVAL)` 当作“点一下、等落地”的节拍，
  返回值被丢弃；其内部走 `element_finder.wait_for_any_element`，超时即打 ERROR。
- `until='appear'`：单次未到会重试（慢渲染 → 假 ERROR）；
  `until='gone'`：下次 `reached()` 就为真，**超时本身就是达标信号**（→ 假 ERROR）。
- 两个写入点都有此问题：公告自定义入口（`room_profile.NOTICE_SKIN.entry_steps`）与关闭公告底板
  （`after_confirm_step` / `_close_notice_layer`）。

### 改动

- `element_finder.wait_for_any_element(..., quiet=True)` 时超时不打 ERROR（同 D1）。
- 端口 `RoomProfileDrawerDriverPort.wait_for_any(..., quiet: bool = False)`、`SoulDrawerDriver`、
  测试替身 `InMemoryRoomProfileDrawerDriver` 同步透传；默认 `False`，其它调用点行为不变。
- `row_editor.click_until`：
  - 节拍探测改为 `quiet=True`（`row_editor.py:294`）；
  - 新增 `logger` 参数：**只有** `attempts` 用尽且 `reached()` 仍为假时打一条 ERROR（`row_editor.py:300-306`）；
  - `until='gone'` 超时仍按 `reached()` 判为成功（逻辑未变）。
- 两个调用点补 `logger`：`RowEditor._run_step`（`self._manager.logger`）、
  `room_profile._close_notice_layer`（`manager.logger`）。

### 为什么最小且正确

- 每次重试探测不再占 ERROR 频道；真正的“点够了还没达标”仍恰好报一次 ERROR，
  且同时通过既有 `RENDER_FAILED` 返回给 `_flush_row`（那里还会按业务打 WARNING）。
- `until='gone'` 的“超时=成功”语义没有被改坏，只去掉了噪音。
- 没有引入新的 UI 原语或双轨路径：仍然是同一个 `click_until` / 同一个 `wait_for_any`。

### 残余风险

- `click_until` 现在多一个必填 `logger` 关键字；全仓只有两个调用点，已一并更新。
- 仍然依赖 Appium 的轮询节拍（`CLICK_RETRY_INTERVAL=1s`）；真机极慢渲染仍可能让某次公告写入
  判失败并重试，但那是真实失败信号，不再是假 ERROR。

---

## 测试

运行命令与结果：

```text
$ uv run pytest tests/test_element_finder.py tests/test_soul_handler_chat_window.py \
    tests/test_seat_panel_driver.py tests/test_room_profile_row_editor.py -q
141 passed in 43.68s
```

首次全量运行暴露 4 个失败，全部是测试替身未跟上 `quiet` 关键字（`wait_for_any_element(self, keys, timeout=10)`）：

```text
FAILED tests/test_seat_check.py::test_occupied_seat_flow_survives_event_manager_fallback_back
FAILED tests/test_seat_check.py::test_seat_check_flow_does_not_deadlock_inside_a_held_command_session
FAILED tests/test_username_identity_resolution.py::test_accompany_user_matches_avatar_shown_on_seat
FAILED tests/test_username_identity_resolution.py::test_seat_3_without_parameter_targets_the_avatar_name_on_seat
4 failed, 3193 passed in 286.78s
```

已把这两个替身改为 `wait_for_any_element(self, keys, timeout=10, quiet=False)`，随后重跑：

```text
$ uv run pytest tests/test_seat_check.py tests/test_username_identity_resolution.py \
    tests/test_seat_panel_driver.py -q
90 passed in 35.08s

$ uv run pytest -q
3197 passed in 284.57s (0:04:44)
```

新增/更新的聚焦测试（断言行为，不锁实现）：

- `tests/test_element_finder.py`：`quiet=True` 超时不打 ERROR（默认仍打）。
- `tests/test_seat_panel_driver.py`：“名片在屏、昵称未渲染” → WARNING 且无 ERROR；
  “点头像后无名片” → ERROR。
- `tests/test_soul_handler_chat_window.py`：暂停期发送静默（无 ERROR、无点击/send_keys、返回 error）；
  不暂停且输入框真缺失时 ERROR 保留。
- `tests/test_room_profile_row_editor.py`：`click_until` 每次探测 `quiet=True`、仅在尝试耗尽时
  `logger.error` 一次；`until='gone'` 超时计为成功且不报 ERROR。

---

## 刻意没有改的

- **QQ 音乐歌单失败面**（`_read_playlist_items` / `get_playlist_info` / `/info` 播放模式未知）：
  patrol 明确判定为已知表面，不在本任务范围。
- **`appium.sh`**：远端有本地改动，未触碰。
- **`_close_notice_layer` 的失败可见性**：没有额外加业务日志；`click_until` 在真正耗尽时会打
  ERROR，外层 `RENDER_FAILED` 也会经 `_flush_row` 打带原因的 WARNING。保持“修假 ERROR，不加新日志”。
- **其它 `click_until` 之外的 `wait_for_any` 调用点**（如 `_audit_notice_in_open_window` 的 2s 探测）：
  未在本轮证据里，默认 `quiet=False` 保持原行为，避免扩大范围。
- 未提交、未 push、未开 PR、未合并。工作树内的改动即交付物。

## Git 状态说明

- 分支：`fix/seat-card-probe`。
- 修改文件见 `git diff --stat`；`git status` 里的 `?? .commandcode/` 是本次会话开始前就存在的
  agent 工具目录，非本次改动，未删除。
