# run61 修复报告（六项 P2：暂停/swipe 降级、邀请 stale 重试、输入框入口重试、resume 重连重试、QQ 音乐搜索入口回退、补漏锚点归一）

- 上游巡检：`docs/patrol/run61-patrol-report.md` §6.2/§7.2（判定 A；P2-A ~ P2-F）。
- 分支：`fix/run61-patrol-p2`（基于 `origin/main` `fd7a0b5`）；worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run61-fix`。
- PR：https://github.com/forchain/UShareIPlay/pull/601 （#601，base=`main`，head=`fix/run61-patrol-p2`）。
- 代码 head commit：`e097b0d09ad8d7d288e1e506864b6a070d2bc46f`（修复报告为同分支第二个提交）。
- 关联 issue：无（巡检 §4 两条 `gh issue list` 查询均为 `[]`，无 open issue）。
- 远端：未访问远端 `192.168.8.103`、未部署、未合并、未删 worktree（真机复验与验收由 `run61-accept` 节点执行）。`gh` 操作时活跃账号已是 `forchain`，与 `remote.origin.url` 用户名一致，无需切换。

## 1. 缺陷与根因

### 1.1 P2-A 22:40:33 `_perform_swipe` Traceback（`InvalidElementStateException`）

**现象**（巡检 §3.7 #3 / §7.2 P2-A）：`[E] _perform_swipe:294 - Error performing swipe: Traceback ...`
（`gesture_handler.py:291 self.driver.swipe(...)` → `InvalidElementStateException: Unable to perform W3C actions`），
伴随 `[W] sweep:501 - scroll_container_until_element: 滑动失败，终止:message_content`。
前序：22:40:22 `chat_backfill` 拿 `ui_lock` → 22:40:28 操作者 `!stop` 暂停 → 22:40:33 异常 →
22:40:35 正常释放锁。`Traceback` A/B/C=1/1/1。

**根因**：`sweep` 循环在滑动前不看运行时是否已暂停；暂停后 `driver.swipe` 的 W3C 动作链无效，
`_perform_swipe` 又对一切异常统一 `logger.error(traceback.format_exc())`，于是可自愈的瞬态被记成
当前构建新发 Python Traceback。

### 1.2 P2-B 22:45:12 `invite_user_to_seat` E（`StaleObjectException`）+ `_toggle 收起` W×2

**现象**（§7.2 P2-B）：`[E] invite_user_to_seat:1492 - 邀请 锦鲤想點 入座 3 号座位失败: Message: androidx.test.uiautomator.StaleObjectException`；
同事件 `[I] _auto_invite_to_isolated_desk:1165` 汇总；随后 `[W] _toggle:295 未找到座位面板按钮，无法切到 '收起' 状态` ×2。

**根因**：
1. 邀请弹窗列表是 RecyclerView；`find_row` 读到的行/操作按钮句柄在 `click_invite` 点击前已被
   界面重绘顶掉，`element.click()` 抛 stale；`click_invite` 只记 W 返回 False，没有重新定位重试，
   异常最终冒到 `invite_user_to_seat` 的 `except Exception` 被记成 E。
2. `_toggle` 在「收起」目标且面板按钮不在页面时（浮层/暂停中断）仍记 W；两次收尾（邀请 finally +
   auto-invite finally）就是巡检看到的 2 条。

### 1.3 P2-C 23:25:03 `send_message:157` 找不到 `input_box_entry`（E）+ W 10s

**现象**（§7.2 P2-C）：`[W] wait_for_element_clickable:114 ... input_box_entry:...tvChat not found within 10 seconds`
→ `[E] send_message:157 - cannot find input box entry, might be in loading`；上下文为 `seat_check:9`
（23:24:52 打开 9 号资料卡）与 `follower_message` 工作期，随后 press_back / 收起席板。

**根因**：`send_message` 只等一次 10s；席板/资料卡/抽屉或房间转场期间 `input_box_entry` 短暂不在屏上
就直接返回 E，没有先收掉仍开着的聊天窗再试一次，也没有把瞬态失败降级为可恢复错误。

### 1.4 P2-D `driver.reinit` 复发 2 次与 `/recommend off` `Failed to switch to Soul app`

**现象**（§3.1/§7.2 P2-D）：22:39:55→22:40:14 `driver.reinit`（`trigger_method=switch_to_app, op=write,
blocked_s=0.048, duration 19288ms`）→ `recovery.no_retry` → `command.result {"prefix":"recommend",
"success":false,"error":"Failed to switch to Soul app"}`；23:10:03→23:10:16 第二次 reinit（`get_page_source/read`）。

**根因**：`switch_to_app` 用 `with_driver_recovery(retry=False, op="write")`。`!stop` 恢复后首次调用失败
触发重初始化；重连成功后因为 `retry=False`，装饰器直接返回 None，调用方把「恢复成功但未重试」
当成切换失败，暴露为 silent 命令失败。`activate_app` 本身幂等，重试无副作用。

### 1.5 P2-E 21:00 Timer playlist 双试失败（`search_entry` 20s 未找到）

**现象**（§3.2/§7.2 P2-E）：21:00:06 Timer `/playlist 粤语经典｜偏偏中意广东歌` → 21:00:36 与 21:01:05
两次 `[W] wait_for_element search_entry:...sub_edit_text not found within 20 seconds` +
`[I] query_music:325 Search entry not found` + `[W] _playlist_enter:1171 Failed to query music in playlist`
+ `command.result success:false`。

**根因**：`query_music` 在 `navigate_to_element(search_box)` 返回 `home_nav` 后只等 `search_entry`；
首页没有直接露出的搜索入口时，命令级重试仍走同一条路径、同一个 20s 等待，从未尝试点搜索框进入
搜索页，于是双试同样超时。

### 1.6 P2-F `sweep` 达到最大滑动次数 ×4（`chat_backfill` anchor 未找到）

**现象**（§7.2 P2-F）：23:12:36 / 23:16:57 / 23:17:54 / 23:20:59 `[W] sweep:526 达到最大滑动次数，
未找到目标元素:message_content`，anchor 分别为入场横幅 / 幸运大奖公告 / 用户文本；每次随后聊天窗
正常关闭并释放锁，无 E/TB。

**根因（两点）**：
1. 锚点用 `content-desc|text` 原值精确比较：多行系统公告/横幅在两次渲染之间的换行或空格差异会让
   同一行匹配不上（巡检 §7.2 假设）。
2. `if not key: self._backfilled.clear()`：每次锚点不可达都清空跨轮次已派发账本；下一轮补漏会把
   已派发过的历史行当成新行走一遍，命令有重复派发风险（巡检 §7.2 已点名）。

## 2. 修复 diff 摘要

改动遵循 AGENTS.md：Surgical、Early Return、即用即查（不跨 await/重绘复用旧元素）、Logging Policy
（仅行为触发/状态切换/失败记录日志）、禁止无要求兼容层。

- `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`
  - `_perform_swipe` 单独捕获 `InvalidElementStateException`：记 W（`Swipe action rejected by driver
    (transient)`）并返回 False，不再输出整段 Python Traceback；其他异常维持原 E+Traceback。
  - `scroll_container_until_element` 新增 `normalize_match: bool = False`；`values_match()` 在
    `normalize_match=True` 时按「空白折叠成单空格」比较（`target_values` 与 `find_visible_target`
    两处一致使用），默认仍按原值精确匹配（不影响在线用户/歌单 tab 等调用方）。
  - `sweep` 每轮滑动前检查 `self.owner.element_finder.is_interrupted()`；暂停时记一条 INFO
    `运行时已暂停，中止扫描:<key>` 并返回 `(None, True)`（不再滑、不再触发 driver 异常）。
- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`
  - `_scan_missed_history` 调用 `scroll_container_until_element(..., normalize_match=True)`。
  - 锚点未找到时不再 `_backfilled.clear()`，改记一条 INFO（含锚点）并返回 None；账本由既有
    `BACKFILL_LEDGER_TTL_SECONDS=600` / `BACKFILL_LEDGER_MAXLEN=200` 双重有界，下一轮从最新窗口
    重建锚点继续。
- `src/ushareiplay/adapters/outbound/appium/soul/seat_invite_driver.py`
  - `click_invite`：旧句柄点击失败先记 W，再 `_find_reloaded_row(name)` 按昵称重新定位行（即用即查），
    可邀请则再点一次；重试仍失败记 W 返回 False。
- `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py`
  - `_toggle`：`target_text == COLLAPSE_LABEL` 且面板按钮不在页面时改记 DEBUG（收起目标状态已成立；
    展开仍按未找到告警）。
- `src/ushareiplay/adapters/outbound/appium/soul/soul_handler.py`
  - `send_message`：`input_box_entry` 首次等待失败时先判 `is_interrupted()`（暂停返回
    `runtime paused, message not sent`），否则 `ensure_chat_window_closed()` 后重试一次；
    仍失败记 W（`cannot find input box entry after one retry`）并返回可恢复错误。
- `src/ushareiplay/adapters/outbound/appium/ui/key_actions.py`
  - `switch_to_app` 装饰器由 `retry=False` 改为默认重试：driver 重初始化成功后重试一次（`activate_app` 幂等）。
- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py`
  - `query_music`：`home_nav` 分支等 `search_entry` 失败时，尝试 `search_box`（5s）点击进入搜索页，
    再以 `quiet=True` 等 `search_entry` 5s；仍失败记 W `Search entry not found on QQ Music home page`。
- 测试：
  - `tests/test_gesture_handler.py`：新增暂停中止（不调 swipe、无 E）、`InvalidElementStateException`
    只记 W、`normalize_match` 空行锚点匹配；更新既有 MagicMock 场景的 `is_interrupted`。
  - `tests/test_chat_backfill_dedup.py`：锚点丢失后账本保留 + INFO；补漏请求 `normalize_match=True`。
  - `tests/test_seat_invite_driver.py`：stale 点击后重新定位行再点成功。
  - `tests/test_soul_handler_chat_window.py`：入口晚一拍出现时收窗重试成功；重试仍失败降级为 W。
  - `tests/test_driver_decorator_runtime_context.py`：`KeyActions.switch_to_app` 重连后重试一次。
  - `tests/test_qq_music_playlist_info.py`：首页无 `search_entry` 时点搜索框进搜索页再等一次。
  - `tests/test_seat_management_interface.py` / `tests/test_ui_component_boundaries.py` /
    `tests/test_backfill_gift_receive_dedup.py`：补 `is_interrupted`/`info` 的测试替身。

## 3. 测试结果（真实输出）

定向测试：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest \
    tests/test_gesture_handler.py tests/test_chat_backfill_dedup.py tests/test_seat_invite_driver.py \
    tests/test_soul_handler_chat_window.py tests/test_driver_decorator_runtime_context.py \
    tests/test_qq_music_playlist_info.py tests/test_ui_component_boundaries.py \
    tests/test_backfill_gift_receive_dedup.py tests/test_seat_panel_driver.py -q
209 passed in 43.00s
```

相关回归（event/runtime/online/drawer/admin/chat/backfill/soul/seat/message/gesture/status/state/music/recommend/driver/key/qq）：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ -q \
    -k "event or runtime or online or drawer or admin or chat or backfill or soul or seat or message or gesture or status or state or music or recommend or driver or key or qq"
1978 passed, 1364 deselected in 246.58s (0:04:06)
```

全量回归：

```text
$ PYTHONPATH="$PWD/src" /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest tests/ -q
3342 passed in 316.08s (0:05:16)
```

lint（仓库无正式 lint 门禁；使用 PATH 上 `ruff 0.12.7`，按改动文件）：

```text
$ ruff check --isolated --select F,E9 <7 个源文件 + 10 个测试文件>
仅既有 F541 / F401 / F841（均在未改动行），本次改动行无新增。
```

## 4. 未验证项与残留风险

- **真机复验待 `run61-accept` 部署后执行**（本节点未碰远端）：
  - P2-A：下一次 `!stop` 中断 `chat_backfill` 时不应再有 `Error performing swipe: Traceback`；
    关注是否出现 INFO `运行时已暂停，中止扫描`，以及锁是否正常释放。
  - P2-B：下一名用户进房 auto-invite 时，stale 句柄应触发一次重新定位重试；失败时不再出现
    `_toggle 收起` W×2（改 DEBUG）。
  - P2-C：下一次用户返回/关注进房 greet（席板/资料卡在屏）时，`send_message` 应先收聊天窗重试；
    观察 `cannot find input box entry after one retry` W 与后续消息是否成功。
  - P2-D：下一次 `!stop` pause/resume，首次 `switch_to_app` 应触发 reinit 后重试成功，`/recommend off`
    不应再 `success:false`；`recovery.retry` 事件会出现在 resume 场景。
  - P2-E：下一个整点 playlist/keyword 派生点歌，若首页无 `search_entry` 应出现
    `Opened QQ Music search page via search box` 并继续；双试同路径超时应消失。
  - P2-F：下一次 `chat_backfill` 锚点为多行/横幅时应能匹配到；若仍出现 `sweep 达到最大滑动次数`，
    应看到 INFO `补漏锚点未找到，保留已派发账本…` 且账本不再清空。
- **P2-F 根因未被生产 DOM 证实**：无当时 page_source/截图，锚点未命中的具体差异（换行/emoji/截断/
  自动回底导致滚动失效）无法逐条区分；本轮按巡检建议覆盖了「空白归一」与「不清账本」两点，
  若下次仍高频出现，需要在真机抓 DOM 文本与 chat.log 对照。
- **P2-F 语义变化**：锚点丢失时不再清空账本，重进房间 10 分钟内同文本**补漏**行会被账本抑制
  （TTL 到期自动恢复）；实时消息路径不受影响（实时只挡补漏来源的回声）。本轮证据中补漏未产生
  重复命令，保留账本以优先避免重复派发。
- **P2-A 暂停守卫的副作用**：暂停发生在扫描中途时本轮补漏直接中止（不滑完），下一轮从新锚点继续；
  期间可能少补几条历史消息（与暂停语义一致）。
- **P2-C 仍未主动收起席板/资料卡**：`send_message` 只做「收聊天窗 + 重试一次」；若席板/资料卡长时间
  独占，仍会返回可恢复错误（W），未跨模块强收覆盖层（避免越界与误点）。
- **P2-B 重试只覆盖一次**：连续两次 stale 仍失败并记 E（真实失败保留 E）；暂停期主动中止 invite 的
  守卫未加入（use case 侧没有暂停信号依赖，新增依赖超出最小改动）。
- **P2-D 只放宽 `switch_to_app`**：`close_app` 等其他 `retry=False` 写操作保持原策略；`driver.request_timeout`
  与线性退避仍无样本。
- 未做脚本化真机 E2E（#589/#592/#593/#587 既有缺口仍在）；`get_element_text` W×7（P3）等观察项未动。

## 5. 未做的事（明确）

- 未做验收、合并、部署、归档提交、删除 worktree；未访问/修改远端 `192.168.8.103`；未投递任何机器人命令。
- 未修改 `.commandcode/`；未改 P3 观察项（21:19 `get_element_text` W×7、事件驱动瞬态 W、`play_mode_key`
  drift、`Online users count mismatch`）、run59-P2-1/P2-2 验证项、#598 超时/退避、run54 #1
  `AlreadyRoomAdmin`、#596 markers、历史 W/E/TB。
- 未改 QQ 音乐导航/等待的既有超时与重试层级（只加了一条「首页→搜索框入口」回退），未改
  `navigate_to_element` 的通用行为。
- 未改在线列表一致性、`ensure_chat_window_closed` 既有收尾流程、补漏账本的 TTL/容量策略。
