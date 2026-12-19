# run59 修复报告（P2-1 礼物重复派发 / P2-2 stale Traceback / P2-3 聊天窗未关闭 380s 非就绪空窗）

- 上游巡检：`docs/patrol/run59-patrol-report.md` §6.2/§7.2（判定 A；P2-1、P2-2、P2-3）。
- 分支：`fix/run59-patrol-p2`（基于 `origin/main` `e2cd57b`）；worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run59-fix`。
- PR：https://github.com/forchain/UShareIPlay/pull/599 （#599，base=`main`，head=`fix/run59-patrol-p2`）。
- 关联 issue：无（巡检 §4 三个 `gh issue list` 查询均为 `[]`，无 open issue）。
- 远端：未访问远端、未部署、未合并（远端验证由 `run59-accept` 节点执行）。

## 1. 缺陷与根因

### 1.1 P2-1 礼物公告重复派发（实时 observe 重排重读已派发礼物行）

**现象**（`run59-patrol-report.md` §3.4/§3.11）：增量窗口 10:27:17 与 10:27:35 同一物理礼物行
`souler[🍪]送给Joyer 【繁花香颂】` 被派发两次 `Gift received from user '🍪' (sent to room_owner 'Joyer')`，
`handle_gift_receive` 重复、感谢消息 `@🍪 谢谢` 共发 3 次（礼物 10:27:26 + 热力 10:27:28 + 重复礼物 10:27:43），
`cumulative_heat` 只在 10:27:23 +1314 一次；`chat.log` 重复 `[C]` 行。

**根因**：`src/ushareiplay/adapters/inbound/runtime/message_manager.py` `dispatch_intake` 实时路径
（`from_backfill=False`）只跳过补漏来源回声（`_is_backfill_echo`，账本项 `from_backfill=True`）与
自身/无包裹系统通知回声（`_is_own_or_system_echo`）。10:27:17 礼物行由实时路径派发并记入账本
（来源 `False`）；`chat_backfill` 的 `_scan_missed_history` 执行 `send_message("")` 回底重排窗口后，
实时 `observe()` 把同一物理礼物行重新判为新增送回 `dispatch_intake`；实时路径对**实时来源**的礼物行
不再查账本，于是二次派发。热力行因在补漏路径派发（来源 `True`）被既有回声守卫挡住，所以只有礼物行重复。

### 1.2 P2-2 `click_element_at:148` StaleElementReferenceException Traceback（`notice_12` 关闭公告）

**现象**（§3.7）：12:02:34 `notice_12` 关闭公告流程中 `gesture_handler.py:127 element.location`
抛 `StaleElementReferenceException`（`By.id: cn.soulapp.android:id/webview_soul`），记录为 E + Traceback；
12:02:35 重试成功、12:02:44 `Notice set successfully`、命令 success。同 #596 11:23:26 历史签名复发。

**根因**：`GestureHandler.click_element_at`（`src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`）
用兜底 `except Exception` 把 `StaleElementReferenceException` 统一记为 `ERROR + Traceback` 并返回 `False`；
而调用链 `click_until`（`row_editor.py:245`）对 `click_element_at` 返回 `False` 的语义正是「点不动
（多半是元素 stale），沉降后重试或复查状态」。WebView 容器正在收掉时元素失效是预期瞬态，
被误记为未捕获异常日志（当前构建新发 Traceback）。

### 1.3 P2-3 380s `state.ready` 非就绪空窗（标题更新消息后聊天窗未关闭）

**现象**（§3.12）：15:01:49 `send_message` 发出标题更新消息 `标题已更新为: O Radio` 后，
15:02:28→15:08:48 `state.ready` 空窗 380s；期间 `state.snapshot` 每秒持续、anchors 仅
`[input_box_entry]`（缺 `message_content`）、`ui_lock:unlocked`、无 driver 事件；15:08:43 `chat_backfill`
执行 `send_message("")`（点 `input_box_entry` 打开输入框 → `ensure_chat_window_closed` 点外部关闭）
后 15:08:48 恢复。

**根因**：`SoulHandler.ensure_chat_window_closed`
（`src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py`）接收 `send_message` 在发送前持有的
`input_element`，先看 `input_element.is_displayed()`；发送后该旧 WebElement 已隐藏/失效时直接
`return True`，不再调用实时查询 `is_chat_window_open()`。`send_message` 的 `finally` 因此认为聊天窗
已关闭，实际聊天窗/浮层留在屏上遮挡 `message_content`，`event_manager.py:370` 判
`InUnknownPage`（非 CommandReady），直到下一次入站消息触发 `chat_backfill` 的回底开合才恢复。
该提前返回同时违反 AGENTS.md「即用即查」：持有旧元素判状态而非操作前实时定位。

## 2. 修复 diff 摘要

改动遵循 AGENTS.md：Surgical、Lean/Fail-Fast、Early Return、即用即查、Logging Policy、禁止兼容层。

- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`
  - 新增 `MessageManager.REORDER_ECHO_TTL_SECONDS = 10.0` 与
    `_last_backfill_bottom_scroll_at`（`_scan_missed_history` 在 `send_message("")` 回底后记录 monotonic 时刻）。
  - 新增 `_is_reorder_gift_echo(content, result)`：实时路径（`not from_backfill`）对 `GIFT_RECEIVE`
    行，若已派发账本存在同键项、该项记录时间早于最近一次补漏回底、且距回底在 10s 内，则视为窗口重排
    回声跳过；同批两条同文本礼物（第一条记账时间晚于回底 / 无回底）、回底窗口外的跨批同文本礼物仍
    逐条派发。未引入无差别文本去重，保留 AC-SAME 与跨批契约。
- `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`
  - 导入 `StaleElementReferenceException`；`click_element_at` 对 stale 单独捕获，记一条 WARNING
    （`Element went stale before click; skip this click attempt`）并返回 `False`，由 `click_until`
    既有重试/状态复查路径处理；其余异常仍按 ERROR+Traceback 处理。
- `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py`
  - `ensure_chat_window_closed` 移除 `input_element` 参数与基于旧元素的提前返回；每次先实时
    `is_chat_window_open()` 判定，打开时用实时查询到的 `input_box` 元素点击外部关闭。
  - `send_message` 两处 `ensure_chat_window_closed(input_element=input_box)` 改为无参调用
    （彻底替换旧机制，不留兼容参数）。
- 测试：
  - `tests/test_chat_reobservation_dedup.py`：新增「实时派发→补漏回底→实时重读只一次（含感谢仅 1 次）」、
    「回底窗口外同文本礼物再次处理」、「同批两条同文本礼物逐条处理」三用例；
  - `tests/test_gesture_handler.py`：新增 `size`/`location` 抛 `StaleElementReferenceException` 时返回
    `False`、无 ERROR、记 WARNING 的参数量测用例；
  - `tests/test_soul_handler_chat_window.py`：新增「发送后旧 input_box 元素隐藏/失效但聊天窗仍打开 →
    收尾按实时查询关闭聊天窗」回归用例（旧代码此用例失败）。

## 3. 测试结果（真实输出）

定向测试：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest \
    tests/test_chat_reobservation_dedup.py tests/test_gesture_handler.py \
    tests/test_soul_handler_chat_window.py tests/test_backfill_gift_receive_dedup.py \
    tests/test_chat_backfill_dedup.py tests/test_room_profile_notice.py -q
134 passed in 13.77s
```

相关回归（chat/gift/backfill/gesture/soul/room_profile/notice/title/message_content/row_editor/runtime/dedup）：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ \
    -q -x -k "chat or gift or backfill or gesture or soul or room_profile or notice or title or message_content or row_editor or runtime or dedup"
822 passed, 2502 deselected in 122.44s (0:02:02)
```

全量回归：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ -q
3324 passed in 304.39s (0:05:04)
```

### 3.1 全量回归结果

- 全量 3324 passed in 304.39s (0:05:04)，0 failed / 0 error。

lint（仓库无正式 lint 门禁；使用 PATH 上 `ruff 0.12.7`，按改动文件与基线对比）：

```text
$ ruff check --isolated --select F,E9 <6 个改动文件>
5 个既有告警（soul_handler.py 3 × F541、test_soul_handler_chat_window.py 2 × F401），与 HEAD 基线计数一致；本次改动行无新增。
```

## 4. 未验证项与残留风险

- **真机验证待 `run59-accept` 部署后执行**（本节点未碰远端）：
  - P2-1：下一次礼物事件重点观察「礼物后紧接 `chat_backfill` 回底」场景的 `Gift received` / 感谢次数 /
    `chat.log` 行数；同时确认真实连送两件同款礼物若发生在回底后 10s 内会被当作重排回声跳过
    （短 TTL 文本键的已知取舍；要更精确区分物理行需页面快照行身份，不在本轮范围）。
  - P2-2：下一次 `notice_12`（或真机 `:notice`）确认无 `click_element_at` E+Traceback，`Notice set successfully` 正常；
    若出现 stale 应只看到一条 WARNING `Element went stale before click`。
  - P2-3：连续 `:title`/整点 Timer 后的标题更新消息确认无仅 `[input_box_entry]` 的持续非就绪空窗，
    `state.ready` 及时恢复；关注 `ensure_chat_window_closed` 日志与 `Chat window closed successfully`。
- **P2-3 根因中旧元素失效的具体 Appium 返回**（`is_displayed()` 返回 `False` 还是抛错）本地无法复现真机；
  本次以「始终实时查询 `is_chat_window_open()`」消除该失效判断路径，若真机仍有 380s 级空窗需进一步取 UI 树。
- 单件礼物的公告行 + 热力行各触发一次感谢（10:27:26/10:28）属既有设计语义（P3 观察），本次**不改**；
  需产品口径确认是否合并为一件一次。
- 本轮未新增脚本化真机 E2E（#589/#592/#593/#587 既有缺口仍在）。

## 5. 未做的事（明确）

- 未做验收、合并、部署、归档提交、删除 worktree；未访问/修改远端 `192.168.8.103`；未投递任何机器人命令。
- 未修改 `.commandcode/`，未扩修 P3 事件驱动 W、#598 超时/退避样本、run54 #1 `AlreadyRoomAdmin`、#596 markers、
  历史 W/E/TB 或任何不属 §7.2 三项的代码。
- 未合并礼物公告与热力行的双感谢语义（见 §4）。
