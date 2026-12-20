# run66 修复报告（座位检查公屏消息延后至资料卡关闭后发送）

- 上游巡检：`docs/patrol/run66-patrol-report.md` §6.2/§7、`docs/patrol/run66-health-report.md`（主工作区只读查看，未提交到本 worktree）。
- Run id：`run_4b5ddb186f80`；轮次：run66；修复 task：`task_d072bd5e43d9`；dispatch：`ctx_7c05e80b0bed`。
- 分支：`fix/occupied-seat-screen-message-defer`（基于 `ef088d2`，本 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run66-fix`）。
- 代码提交：`b592034b229bc97fa4209473a8f7e1d414982da3`（`fix(seat): 座位检查公屏消息延后到资料卡关闭后发送（run66 P2-C）`；本报告为其后第二个提交）。
- 本轮纳入开发计划的 issue 清单：**空**（巡检 §4 查询：`assignee=forchain+ready-for-agent` / 全部 open issues / open PR / ready-for-agent 不限 assignee 均为 `[]`）；PR 正文写「本轮无关联 issue」。
- 范围：仅修复唯一必修项 **P2-C 成串复发 + 公屏消息未发送**（22:53:41 / 22:54:24）；观察项（avatar_card E、`react_to_page` 未知页、`click_element_at` stale skip、D 级等）均未改动。
- 远端：本轮未部署、未重启服务、未注入/读取远端、未改 `config.yaml`/`config.local.yaml`/`appium.sh`、未清理遗留物。证据全部来自上游巡检报告与本地代码/测试复核（不增加远端争用）。

---

## 1. 方法：`/systematic-debugging`（证据复核 → 根因定位 → 最小改动 → 验证）

### 1.1 ① 证据复核（上游巡检事实，CST）

- 22:53:41、22:54:24 两次 `[W] send_message:164 - cannot find input box entry after one retry, message not sent`（43s 内成串）。
- 伴随 `[W] wait_for_element_clickable:114 input_box_entry:...tvChat not found within 10 seconds` ×4（22:53:30、22:53:41、22:54:13、22:54:24）。
- events `message.dispatch.screen {"message_len": 57, "sent": false}` ×2（22:53:41、22:54:24）；57 字符消息精确等于 `Cannot seat Chainer: Seat 9 occupied by higher level user`；同期 `Welcome Chainer!`（len 16）两次 `sent:true`（22:53:16、22:53:59）。
- 两次各造成 `state.ready` 空窗 45s（22:52:57→22:53:42）/ 44s（22:53:42→22:54:26），可归因于 2×10s 阻塞等待；最终 press_back + collapse，22:53:42 / 22:54:26 释放 `seat_check:9`；无 Traceback / ERROR。
- 触发：Chainer（L9）22:52:59 与 22:53:46 两次返房；seat 9 为 L9 Outlier（`user.level <= souler.level` 分支）。

### 1.2 ② 根因（本地代码逐行复核，确认与巡检结论一致）

1. `src/ushareiplay/modules/seat/use_cases.py:1239-1268`（`check_user_specific_seat`）：1243 持有 `seat_check:{seat_number}` UI 会话，1261 调用 `_handle_occupied_seat`。
2. `src/ushareiplay/modules/seat/use_cases.py:1270-1328`（修复前 `_handle_occupied_seat`）：1295-1297 用 `async with self._panel.avatar_card(...)` 打开资料卡；**在 `async with` 块内（资料卡仍打开）**同步调用 `_send_screen_message(...)`：
   - 1303（读不到昵称 → `Failed to verify occupant on seat N`）
   - 1316-1318（`user.level <= souler.level` → `Cannot seat ...`，P2-C 命中分支）
   - 1323（`click_seat_off_button` 失败 → `Unable to manage seat ...`）
   随后 `return` 才触发 `async with` 的 `finally` 关闭资料卡，因此发送发生在卡片关闭**之前**。
3. `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py:602-682`（`avatar_card`）：只有在 `yield card` 返回、`finally` 中才执行 `_dismiss_card`（575-589 调 `key_actions.press_back()`）并 `sleep(0.2)` 等待收起。
4. `src/ushareiplay/adapters/outbound/appium/soul/message_dispatch.py:59-97`（`send_screen_message`）：同步调用 `handler.send_message(message)`；结果含 `error` 时 88-96 发 `message.dispatch.screen sent:false`。
5. `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py:129-165`（`send_message`）：155 与 162 两次 `wait_for_element_clickable('input_box_entry')`（各 10s）；资料卡遮挡输入框导致两次等待均超时，164 打 W 并返回 `{'error': 'cannot find input box entry, might be in loading'}` —— 与真机 2×10s 等待、~45s 空窗、`sent:false` 完全吻合。

**根因结论**：`_handle_occupied_seat` 在 `avatar_card` 资料卡打开期间同步发送公屏消息；输入框入口被资料卡遮挡，`send_message` 两次 10s 等待后放弃，公屏消息未发出（`sent:false`）。本地回归用例在修复前复现同形为：`blocked_send_attempts == 1`（卡片仍挂载时尝试发送），见 §3。

### 1.3 修复 diff 摘要（Surgical，最小改动）

1. **`src/ushareiplay/modules/seat/use_cases.py:1295-1328`（`_handle_occupied_seat`）**
   - 新增局部变量 `screen_message: Optional[str] = None`；把上述三个分支由「立即 `_send_screen_message(...)` + `return`」改为「设置 `screen_message`」，不再在 `async with` 块内发送。
   - `async with self._panel.avatar_card(...)` 正常退出（资料卡已由 `finally` 关闭并 settle）之后，统一执行 `if screen_message: self._send_screen_message(screen_message)`。
   - 不在 `avatar_card` 打开期间的发送：`Welcome {username}!` 仍在打开资料卡之前（1292）；「Souler 已在座」分支仍不发消息；`click_seat_off_button` 成功路径与成功日志保持原样。
   - 三个延后发送分支：`Failed to verify occupant on seat N`、`Cannot seat ...`（P2-C）、`Unable to manage seat ...`。
2. **未改**：
   - `soul_handler.py:155-165` 的一次重试降级（P2-C 兜底）原样保留；未做跨模块强制收起覆盖层。
   - `message_dispatch.py`、`seat_panel_driver.py`、`check_user_specific_seat` 的 UI 锁与 `collapse_seats` 收尾逻辑均未改。
   - 未在轮询路径新增日志（日志静默）；未引入 `getattr` 兜底；未写兼容层；「座位 / 麦位」术语未混用（本改动仅涉及座位检查与资料卡）。
3. **回归测试：`tests/test_seat_check.py`（新增）**
   - 新增替身 `_SeatCardDom` / `_SeatCardElement` / `_ScreenSendCardHandler`：点头像才挂载资料卡（`card_attached=True`），`press_back` 才关闭；`send_message` 在卡片仍挂载时记录 `blocked_send_attempts` 并返回 `{'error': ...}`（复刻真机遮挡行为）。
   - 新增用例 `test_occupied_seat_screen_message_waits_for_avatar_card_to_close`：`check_user_specific_seat("Chainer", 1)` 命中 `user.level(5) <= souler.level(5)` 同级分支，断言：
     - 不点 `seat_off`（同级不清座）；结束后资料卡已关闭（`card_attached is False`）；
     - `blocked_send_attempts == 0`（资料卡打开期间没有发送尝试，等价于无 2×10s `input_box_entry` 等待）；
     - 公屏发送严格为 `Welcome Chainer!` 与 `Cannot seat Chainer: Seat 1 occupied by higher level user`，且两次发送时 `card_attached is False`；
     - `MessageDispatch` 发出两条 `message.dispatch.screen` 事件，均 `sent: True`、`message_len` 正确（16 / 57）。

---

## 2. 修复前后本地对照（不落仓库）

- 临时反向应用 `src/ushareiplay/modules/seat/use_cases.py` 的修复补丁后，仅跑新用例：
  - **修复前**：`FAILED ... AssertionError: 资料卡打开期间不应尝试发送公屏消息`，`blocked_send_attempts == 1`（卡片仍挂载时尝试发送）。
  - **恢复补丁后**：同用例 `PASSED`。
- 修复后 7 条 `tests/test_seat_check.py` 全通过（含既有 avatar-card / UI 锁重入 / 展开收起用例）。

---

## 3. 测试结果（本 worktree，`uv run pytest`）

```text
$ cd /Volumes/Data/orca/workspaces/UShareIPlay/run66-fix

$ uv run pytest tests/test_seat_check.py -q
7 passed in 0.21s

$ uv run pytest tests/test_seat_check.py tests/test_seat_use_cases.py \
    tests/test_seat_subsystem_consolidation.py tests/test_seat_panel_driver.py \
    tests/test_seat_panel_delegation.py tests/test_seat_management_interface.py \
    tests/test_party_settings_recommendation.py -q
174 passed in 37.25s

$ uv run pytest tests/test_seat_*.py tests/test_message_dispatch.py \
    tests/test_soul_handler_*.py tests/test_follower_message.py \
    tests/test_mic_command_seat_precheck.py tests/test_online_lookup_seat_fallback.py \
    tests/test_clipped_seat_inspection.py tests/test_focus_count_seat_event.py -q
510 passed in 119.91s

$ uv run pytest -q          # 全量回归
3356 passed in 307.72s (0:05:07)
```

- 全量回归 3356 条通过（较既有基线多 1 条，即本轮新增回归用例）；相关切片 510 条与 seat_check 7 条均通过。
- 本轮无真机冒烟（未部署、未触碰远端）；本地隔离对照见 §2。

---

## 4. 未验证项与残余风险（不宣称「真机已验证」）

1. **真机路径未验证（最重要）**：本阶段未部署新构建、未重启服务、未人工触发「同等级/低等级用户返房到已占座位」。修复已实现但**真机路径未验证**；需部署后下一轮巡检确认：同场景 `message.dispatch.screen sent:false`=0、`send_message:164 cannot find input box entry after one retry`=0、`input_box_entry ... not found within 10 seconds` 对应 P2-C 簇=0、`Cannot seat ...` 在资料卡关闭后发出且 `sent:true`、`state.ready` 不再出现该 44–45s 遮挡空窗（上游巡检 §7.2 第 1 条）。
2. **资料卡关闭到输入框可点击的时序**：`avatar_card` `finally` 已执行 `_dismiss_card`（press_back）+ 0.2s settle 后才发送；若真机收起动画更慢导致输入框仍短暂不可点击，`soul_handler.send_message` 现有 10s 等待 + 一次重试作为兜底（保留未改），极端情况下仍可能重试一次后 `sent:false`，但不会再命中「资料卡仍打开」的必然遮挡。需真机样本确认。
3. **其余两个延后分支**：`Failed to verify occupant on seat N`（读不到昵称）与 `Unable to manage seat N`（`click_seat_off_button` 失败）同样改为卡关闭后发送；本轮无真机样本覆盖，仅由代码路径审查与同类实现保证。
4. **上游观察项未动**：`avatar_card` E、`react_to_page` 未知页 ×2、`click_element_at` stale skip、D 级 `Online users count mismatch`/`room_name_in_dialog`、`driver.request_timeout`（D1/M1）等按要求未改，交下一轮巡检观察。

---

## 5. 建议 squash 提交标题 / PR 草案

- **Squash 提交标题**：`fix(seat): 座位检查公屏消息延后到资料卡关闭后发送（run66 P2-C）`
- **PR 标题**：`fix(seat): 延后座位检查公屏消息到资料卡关闭后发送（run66 P2-C）`
- **PR 正文草案**：

```markdown
## 概要
修复 run66 巡检唯一必修项 P2-C：座位检查打开资料卡期间同步发送公屏消息，导致输入框被卡片遮挡、`send_message` 两次 10s 等待后失败（`sent:false`，`state.ready` 空窗约 45s/44s）。

## 关联 issue
本轮无关联 issue。

## 根因
`src/ushareiplay/modules/seat/use_cases.py` 的 `_handle_occupied_seat` 在
`async with self._panel.avatar_card(...)` 打开资料卡期间调用 `_send_screen_message`
（`Failed to verify...` / `Cannot seat...` / `Unable to manage seat...`）；
`avatar_card` 只在 `async with` 退出时 `press_back` 关闭资料卡。卡片遮挡
`input_box_entry`，`soul_handler.send_message` 两次各等 10s 后放弃并返回错误，
`MessageDispatch` 记录 `message.dispatch.screen sent:false`。

## 改动
- `src/ushareiplay/modules/seat/use_cases.py`：三个分支改为先记录 `screen_message`，待
  `avatar_card` 上下文退出（资料卡关闭并 settle）后再发送；`Welcome` 仍保持打开卡片前发送。
- 保留 `soul_handler.send_message` 的一次重试降级作为兜底；未做跨模块强制收起覆盖层。
- `tests/test_seat_check.py`：新增回归用例
  `test_occupied_seat_screen_message_waits_for_avatar_card_to_close`，模拟资料卡挂载/关闭与
  遮挡发送失败，断言同级占用分支消息在卡片关闭后发送、无遮挡发送尝试、无 `sent:false`。

## 测试
- `uv run pytest tests/test_seat_check.py -q` → 7 passed
- `uv run pytest tests/test_seat_*.py tests/test_message_dispatch.py tests/test_soul_handler_*.py ... -q` → 510 passed
- `uv run pytest -q` → 3356 passed

## 真机验证待办（本轮未部署，未验证）
下一轮部署后确认同等级/低等级用户返房到已占用座位时：`Cannot seat ...` 发出且 `sent:true`，
`cannot find input box entry after one retry` / `message.dispatch.screen sent:false` 为 0，
`state.ready` 无该遮挡空窗。
```
