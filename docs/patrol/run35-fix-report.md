# run35 修复报告（#587 命令确认先于执行）

- run id：`run_58dbbe2e1202`；阶段：`run35 修复`；worktree：`run35-fix`。
- 分支：`fix/run35-patrol-regressions`；base：`origin/main` = `9e2b4d1`（`9e2b4d1 docs: 归档 run34 巡检的健康、复核与验收报告`）。
- 输入：`docs/patrol/run35-patrol-report.md`、`docs/patrol/run35-health-report.md` 与协调者消息（「必修 #587、GIFT_RECEIVE 只记录不修、其余观察项不动」）。协调者消息与巡检报告结论一致，无冲突。
- 范围：只做 `#587` 的最小修复；**未**部署、**未**开 PR、**未**合并、**未**关 issue、**未**触碰远端。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 必修 issue | **#587**：`[BUG] Command confirmation message should be sent immediately.`（bug + ready-for-agent，assignee `forchain`） |
| 根因 | `PlayNext.execute` 同步阻塞在 `next_driver.play_next(query)`（Appium 搜索 + 入队 ≈20s），唯一回执是执行结果；泛化回声 `[ts] next ... @X` 虽早于执行，但不表达「已受理」 |
| 修复 | `:next` 在进入阻塞驱动**之前**先发一条「已受理」确认；执行结果仍由原结果消息追加 |
| 修复点 | `src/ushareiplay/adapters/inbound/chat/next.py:7-21` |
| 新增测试 | `tests/test_next_command_acknowledgement.py`（4 个用例，修复前 4/4 红，修复后全绿） |
| 全量测试 | **3257 passed**（300.53s） |
| 8 文件冒烟 | **112 passed**（2.52s） |
| 真机 AC | **未验证**（本阶段不部署；远端仍为 #586 `540da846`） |
| 改了什么 | 仅 `next.py` + 4 个受影响测试文件的 fixture/期望；无其它生产代码、配置、日志改动 |

---

## 1. #587 根因与修复

### 1.1 复现证据（来自主控巡检，已复核）

```text
16:37:25 Tate: 「@我 下一首 播放 No, No, No, Pt. 1」
16:37:33 先发泛化回声  [16:37:32] next ... @Tate      ← 早于执行，但不表达「已受理」
16:37:34 command:next 开始（同步阻塞）
16:37:53 play_next 返回
16:37:55 才发结果    Added No, No, No by The Chanters … to playlist @Tate
```

- 用户命令 → 唯一「实质性回执」≈ **32s**。
- 口径提醒（沿用巡检）：`chat.log` 两行同为 `16:37:57` 是**扫描落盘时刻**，不是发送时刻；实际发送时间以 `UShareIPlay.log` 的 `send_message` / `ui_lock` 为准。

### 1.2 根因（一句话）

`PlayNext.execute` 同步调用 `next_driver.play_next(query)`，Appium 搜索/入队链路阻塞约 20s；而结果消息只能在它返回后由 `DispatchCommand` 渲染并发送，因此「明确回执」被压到执行之后。

各层证据：

| 层 | 文件:行 | 说明 |
|---|---|---|
| 入站命令 | `src/ushareiplay/adapters/inbound/chat/next.py`（修复前） | `NextCommand.do_process` 直接 `controller.play_next.execute(...)` |
| 用例（阻塞点） | `src/ushareiplay/modules/playback/use_cases.py:430-434` | `PlayNext.execute` 同步调用 `next_driver.play_next` |
| 驱动 | `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:522-539` | `_prepare_music_playback`（切 QQ 音乐 → 搜索 → 选歌）→ 点 `next_button` |
| 回执编排 | `src/ushareiplay/adapters/inbound/runtime/command_manager.py:416-430` | 泛化回声在第 418 行，结果在第 425 行 `await process_command(...)` 返回后才发 |

### 1.3 修复点（`#587` → 文件:行）

- **`src/ushareiplay/adapters/inbound/chat/next.py:12-20`**：`do_process` 在调用阻塞驱动之前，先发一条确认：
  - 有参数：`正在添加 {query} 到待播列表 @{nickname}`
  - 无参数：`正在切到下一首 @{nickname}`
  - 静默命令沿用 `message_info.silent`（与泛化回声同一判定来源）。
- **`src/ushareiplay/adapters/inbound/chat/next.py:21`**：确认之后才 `return self.controller.play_next.execute(...)`，执行结果仍按原链路（`response_template`）在完成后追加发送。
- **`src/ushareiplay/adapters/inbound/chat/next.py:7-10,14-15`**：`DispatchCommand` 失败会重试同一个 `message_info`；用消息对象身份记住「本次派发已回执」，保证确认只发一次（回归测试覆盖）。

设计取舍（最小改动）：

- 只改 `:next` 这一条直接相关链路，未改所有命令共用的泛化回声文案（后者会改变全部命令的可见行为并牵连大量路由 characterization 测试）。
- 确认放在 `do_process` 内，意味着它位于等级/睡眠/客房门禁**之后**、`play_next` **之前**：语义上确实是「受理后」，不会给被门禁拒绝的命令发「正在处理」。
- 未引入双轨兼容、静默降级、环境开关；未新增任何周期性/无条件日志（AGENTS.md 日志静默）。

---

## 2. 测试

### 2.1 新增回归测试（先红后绿）

`tests/test_next_command_acknowledgement.py`：

| 用例 | 断言 |
|---|---|
| `test_next_confirms_before_the_blocking_playback_starts` | 事件顺序为 `screen`（确认）→ `play_next`；确认含查询词、`@昵称`、`silent=False` |
| `test_next_confirmation_is_sent_only_once_when_the_dispatch_retries` | 同一 `message_info` 重试两次时，确认只发 1 次 |
| `test_next_confirmation_carries_the_silent_flag` | 静默命令的确认带 `silent=True` |
| `test_next_confirmation_describes_skipping_without_a_query` | 无参数 `:next` 的确认表达「下一首」 |

修复前实测：`4 failed`（`['play_next'] != ['screen', 'play_next']` 等）；修复后：`4 passed`。

### 2.2 受影响的既有测试（仅补 fixture / 更新顺序期望）

| 文件 | 改动 |
|---|---|
| `tests/test_next_queue.py` | 3 个 `NextCommand` 单测的 controller 增加 `message_dispatch=MagicMock()`（命令现在需要消息出口） |
| `tests/test_playback_muting_integration.py` | controller 增加 `message_dispatch=_Recorder(events)`；事件序列由 `["screen", "queue:…", "notify:…"]` 更新为 `["screen", "screen", "queue:…", "notify:…"]`（泛化回声 + 受理确认各一条） |
| `tests/test_timer_batch_guard.py` | controller 绑定 `message_dispatch = dispatch`，使真实 `NextCommand` 走生产回声出口 |

### 2.3 结果

```text
# 全量
3257 passed in 300.53s

# 8 文件冒烟（run25/AC-SMOKE5 既有集合）
112 passed in 2.52s

# 本轮直接相关 4 个文件
tests/test_next_command_acknowledgement.py
tests/test_next_queue.py
tests/test_playback_muting_integration.py
tests/test_timer_batch_guard.py
34 passed in 1.94s
```

- 命令：`PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q`（worktree 无 `.venv`，使用主工作区解释器；CI 为 `uv sync` + `uv run pytest -q`，Python 3.13）。
- 冒烟 8 文件：`test_exit_command_migration.py`、`test_party_manager_invite_room.py`、`test_room_admin_use_case.py`、`test_command_prefix_routing_characterization.py`、`test_playback_use_cases.py`、`test_playlist_parser.py`、`test_qq_music_playlist_info.py`、`test_config_loader.py`。

---

## 3. 残留风险与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 真机 AC（#587 实际时延） | **未验证** | 本阶段不部署、不开 PR（交付边界），远端仍运行 #586 `540da846`。需部署后复测「用户命令 → 确认」实际间隔。 |
| 确认仍要等 `ui_lock` | **残留风险** | 确认在 `DispatchCommand` 取得 `command:next` UI 会话后发送，因此仍会排在 `chat_backfill` / 在途命令之后（历史观测该锁等待约 8-9s）；但它**永远不会晚于 `play_next`**，即不再被 20s 的 Appium 入队阻塞。要彻底消掉这段等待需把确认提前到门禁/会话边界之前，超出本轮最小改动。 |
| `$next`（私聊回复）的确认是公屏 | **残留风险（沿用现状）** | 与现有泛化回声一致：回声公开、结果按 `private_reply` 走私聊。本轮未改变该策略。 |
| 失败重试时的确认 | 已验证 | 同一派发只发 1 次确认；若首次 `play_next` 失败，后续错误消息仍单独发送。 |
| 无参数 `:next` 的语义 | 沿用现状 | 确认文案按 `config.yaml` 描述写作「切到下一首」；驱动仍走 `_prepare_music_playback("")`，该既有行为未改动。 |
| 真机静默/私聊路径 | **未验证** | 仅单元测试覆盖 `silent` 标志；真机需 `!stop` 让位/静默前缀场景复验。 |

---

## 4. 改了什么 / 没改什么

### 4.1 改了什么

- `src/ushareiplay/adapters/inbound/chat/next.py`：`:next` 在阻塞驱动前发送受理确认；重试去重。
- `tests/test_next_command_acknowledgement.py`（新增）：4 个回归用例。
- `tests/test_next_queue.py`、`tests/test_playback_muting_integration.py`、`tests/test_timer_batch_guard.py`：仅补消息出口 fixture / 更新顺序期望。
- `docs/patrol/run35-health-report.md`、`docs/patrol/run35-patrol-report.md`（主控巡检产出，随分支归档）与本报告 `docs/patrol/run35-fix-report.md`。

### 4.2 没改什么（按协调者边界）

- **GIFT_RECEIVE 同批重复**：只记录（见 §5），未修。
- **N4 / O16 / O17 / O15 / O18**：未修（观察项）。
- **seat 10 聚集项**：未修（事件驱动、自愈，观察）。
- **P1–P3**（在线人数不一致、`room_name_in_dialog`、`play_mode_key drift`）：未修。
- **N2 无守护**：未在代码里造守护。
- **AC-PROD / P4、#584/#585 soak**：未改代码，仅沿用巡检的【未验证】结论。
- 未格式化/重构相邻代码；未改 `config*.yaml`；未新增日志、`print`、兼容开关或双轨回退。

---

## 5. 记录项：GIFT_RECEIVE 同批 backfill 重复 dispatch（本轮不修）

- **根因（一句话）**：`#586` 的同批去重只覆盖「无发送者包裹的 `PLAIN_CHAT` 系统公告」，礼物恭喜行被分类为 `GIFT_RECEIVE`，不满足 `_is_unwrapped_system_line`，因此同一 `chat_backfill` 会话内同文本礼物公告会被派发两次。
- **代码证据**：
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:344-371`：`backfill_system_seen` 同批去重仅对 `_is_unwrapped_system_line(content, result)` 生效。
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:533-543`：`_is_unwrapped_system_line` 要求 `result.kind == ChatIntakeKind.PLAIN_CHAT`。
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:399-410`：`GIFT_RECEIVE` 分支直接 `chat_logger.critical` + 热力值日志 + `handle_gift_receive`。
  - `src/ushareiplay/adapters/inbound/runtime/message_manager.py:467-495`：`handle_gift_receive` 每次都会 `record_heat_contribution` 并入队感谢消息。
- **实测证据（主控巡检，当前构建 #586）**：`18:55:31→18:55:42` 同一 `chat_backfill` 会话内 `+16666 heat` 与 `+99990 heat` 各出现两次；`chat.log` 对应礼物公告重复落盘。
- **影响面**：用户不可见的 `chat.log` 重复 + **热力值二次计数风险**（`record_heat_contribution` 被调用两次）。
- **修复建议（另立 issue，本轮不做）**：把同批去重扩展到 `GIFT_RECEIVE`（例如对 `kind in {PLAIN_CHAT, GIFT_RECEIVE}` 且文本可重扫的行使用同一 `backfill_system_seen` 键），或在 `GIFT_RECEIVE` 分支前增加同批文本去重；注意保留「用户真的连发两次礼物」的合法场景（应依据物理行位置/同批扫描重读判定，而不是跨批文本全局去重）。

---

## 6. Issue ↔ 修复点对应

| Issue | 症状 | 修复点 |
|---|---|---|
| `#587` | `:next` 的明确回执要等 `play_next` 阻塞约 20-30s 后才发 | `src/ushareiplay/adapters/inbound/chat/next.py:12-20`（先发确认）→ `:21`（再执行）；回归测试 `tests/test_next_command_acknowledgement.py` |

---

## 7. 提交与推送

- 修复 commit：`26a382c`（`fix(run35): :next 先发受理确认再执行阻塞入队 (#587)`），基于 `origin/main` = `9e2b4d1`。
- 推送：`git push -u origin fix/run35-patrol-regressions` → **成功**；`git ls-remote origin refs/heads/fix/run35-patrol-regressions` = `26a382c115e5a83aa617710d351ea2357c0063d0`，本地与远程一致。
- 推送时按 AGENTS.md 临时切到 `forchain`（`remote.origin` 属主）并使用 `gh auth git-credential` 作为本次命令的 credential helper，完成后已切回原账号 `OutlierChainer`。
- 未提交项：`.commandcode/`（按口径不提交）。**未**开 PR、**未**合并、**未**部署、**未**关 issue。
