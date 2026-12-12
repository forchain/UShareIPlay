# run24 修复报告（P1 / P2 / P3）

- 时间：2026-12-12（CST）
- 基线：`main` @ `253a862`，本 worktree 分支 `fix/run24-recurring-warnings`
- 输入：`docs/patrol/run24-patrol-report.md`（巡检 A 原文）§4 待修清单，协调者复核后确认本轮只修 P1/P2/P3
- 方法：`/systematic-debugging`——先复现/取证，再定位根因，再改，再验证
- 范围：只改 P1/P2/P3；P4/P5 未触碰；未 push、未合并、未部署、未向远端 `w1:p1` / `w1:pB` 注入任何文字

---

## 0. 一句话结论

三个问题都由「把正常分支当成异常」或「两条摄入路径各记各的账」造成：P1 是补漏刚派发的历史行被实时路径再次派发（跨路径回声），P2 是把 `play_mode_key='unknown'` 初值当成一次已记录模式从而误报漂移，P3 是把「抽屉没开时元素不在屏上」这个常态探测当 WARNING 输出。修复后分别做到了：实时路径只跳过补漏回声、unknown 只当作初始化学习、可选元素探测静默。

---

## 1. P1（中）跨事件重复：逐对判定 + 修复

### 1.1 逐对对账（先判定真重复 / 合法重现）

取证方式：远端只读 `herdr --machine ushare-play-103 pane run/read`，读取 `~/github.com/forchain/logs/UShareIPlay.log` 与 `chat.log`；未 ssh、未改远端文件。

#### 对 A — `【心动糖果铺】…35620soul币` @ 18:53:22 / 18:53:28（dt=6s）

- `chat.log` 实际是三条（注意 18:53:22 的两条文本不同）：
  - `18:53:22` …价值总奖励为 **22451** soul币
  - `18:53:22` …价值总奖励为 **35620** soul币
  - `18:53:28` …价值总奖励为 **35620** soul币
- 应用日志：`18:53:15 acquired: chat_backfill`（anchor=`厉寒…坐着中级飞天扫帚来啦`）→ 滚动 → `18:53:22 released: chat_backfill`。18:53:22 的两条不同文本由**同一次补漏派发**；`18:53:28` 落在补漏结束之后、实时路径的一次观察里。
- 判定：**22451 与 35620 是两条不同奖励（合法）**；`35620` 的 18:53:28 是**跨事件重复（补漏 → 实时回声）**，不是合法的同文本再播（同一用户 6 秒内获得完全相同金额奖励不合常理，且时间点紧贴补漏释放）。

#### 对 B — `souler[Joyer]说：Updating topic to 古典芬芳 细嗅浪漫` @ 19:01:57 / 19:01:59（dt=2s）

- 应用日志：
  - `19:01:44 send_message - Entered message (attempt 1): Updating topic to 古典芬芳 细嗅浪漫`（机器人唯一一次发送）
  - `19:01:47 acquired: chat_backfill` → `19:01:57 released: chat_backfill`
  - `19:01:57 dispatch_intake:342 - Own message skipped, not dispatched: …`（补漏派发）
  - `19:01:59 dispatch_intake:342 - Own message skipped, not dispatched: …`（实时再次派发）
- 判定：**记录重复，非行为重复**。主题只更新一次（`19:01:27 set_topic` 入队、`19:02:02` 只有一次「兴趣主题已更换」）；两条都是机器人自己的消息，`_is_own_message` 守卫拦住了执行，但 `chat_logger` 写了两条。

#### 对 C — `souler[Joyer]说：@清风拂过 Hi～！欢迎进房` @ 19:38:02 / 20:02:06（dt=1444s）

- 应用日志：
  - `19:37:56 handle:88 - Clicked greet button`、`19:37:57 handle:100 - Sent greeting message`（机器人唯一一次打招呼）
  - `19:38:02` 该行写入 `chat.log`（实时路径扫到自己的打招呼）
  - `20:01:53 acquired: chat_backfill`（anchor=`兴趣主题已更换为「替身」`）→ `20:02:06 released: chat_backfill`，其间**没有任何** `Clicked greet button` / `Sent greeting message`
  - `20:02:06` 该行第二次写入 `chat.log`（补漏派发）
- 判定：**不是合法重现，是远距回读**。20:02 没有发生任何新的打招呼行为；这是 19:38 的旧行在 24 分钟后被补漏扫描再次读入。账本项 TTL 600s 已过期（24min > 10min），所以文本账本没挡住它。

### 1.2 根因

两条摄入路径（实时 `observe`/`dispatch_intake` 与补漏 `_scan_missed_history`）共用派发函数，但**已派发记录不共享**：

1. 补漏扫描会滚动聊天区并在结束后 `send_message("")` 回到底部；它只把「已派发」写进 `_backfilled`，**从不更新实时窗口 `_recent`**。随后实时 `observe` 把补漏刚派发过的历史行当成新行送来 → 对 A、对 B。
2. `_backfilled` 的 TTL 600s 是为「同文本确实又发一次」（系统公告反复播）留的窗口；一条 24 分钟前的旧行如果仍在补漏扫描可达范围内，过期后会被再次派发 → 对 C。

### 1.3 改动

对 A/对 B（补漏 → 实时的回声）在根因处修：账本记录**来源**，实时路径只跳过「补漏派发过」的行；补漏路径仍查全部。

- `src/ushareiplay/adapters/inbound/runtime/message_manager.py:103-111`
  账本值由 `float` 改为 `(monotonic_ts, from_backfill)`。
- `src/ushareiplay/adapters/inbound/runtime/message_manager.py:337-351`
  实时派发前按 TTL 淘汰一次；循环开头 `if not from_backfill and self._is_backfill_echo(content): continue`。
- `src/ushareiplay/adapters/inbound/runtime/message_manager.py:479-497`
  `_record_dispatched(..., *, from_backfill=False)` 记录来源；新增 `_is_backfill_echo()`。
- `src/ushareiplay/adapters/inbound/runtime/message_manager.py:499-507`
  `_prune_backfilled` 适配二元组。

为什么不是「按文本全局去重」：实时自己派发的行（来源 = 实时）**不挡实时重发**——用户把同一句话再说一遍仍照常派发（`test_live_repeated_line_is_dispatched_twice` 钉住）。补漏同一次扫描里的同文本两行也仍然都派发（原有 `test_two_identical_rows_in_one_scan_are_both_dispatched` 不变）。

### 1.4 对 C 未改（如实留档，符合「无法安全修复就不要改」）

对 C 需要区分「锚点之后的新行」与「锚点之前的旧行」。当前补漏的 `scroll_container_until_element` 返回的是**多次快照累积后、按方向反转**的文本列表（`gesture_handler.py:150-151, 276-283`），没有稳定的行 ID；run23 报告 §6.1/§7 已把「升级为行 ID / 从 anchor 起算的序号」列为**未验证**。在不引入未经验证的位置判定之前，安全的替代只有：

- 取消/放大 TTL → 会误杀合法的同文本系统公告（run23 报告 §4.1/§6.1 明确禁止）；
- 按 anchor 位置截断 → 依赖上述未验证的列表顺序，可能漏掉真正的 missed 行或误杀合法的同文本系统公告。

因此对 C 的机制（TTL 过期后被补漏重读旧行）已证实，但**没有可以证明安全的改法**，本轮不改，留给下一轮在拿到稳定行 ID 后处理。报告 §4 残余项给出后续方向。

---

## 2. P2（低）`play_mode_key drift` WARNING

### 2.1 根因

`QQMusicHandler.play_mode_key` 的初值是哨兵 `'unknown'`（`qq_music_handler.py:27`）。`get_playlist_info()` 把「记录值 != UI 检测值」一律当漂移告警，于是**进程启动后第一次读歌单**必然 `recorded=unknown, detected=<真实模式>`，打出一条 WARNING，随后 `_update_play_mode_key()` 立刻自愈。

取证（24h 窗口）：

- `grep '[W].*play_mode_key drift'` 命中 9 条严格窗口内记录，其中 **8 条 `recorded=unknown`**，仅 1 条是已记录值真的不同（`17:00:21 recorded=list, detected=random`）。
- 同一进程内自愈是持久的：`UShareIPlay_2026-12-12_11-07-43.log` 覆盖 02:11→11:07 共 9 小时，只在 `03:00:37` 出现 1 次 unknown→random，之后每小时的歌单读取都不再告警。→ 说明这不是「每小时漂移」，而是**每个进程启动后的第一次读取**误报（24h 内多次重启/部署放大了频次）。
- 当前构建（#578）只有 1 条：`19:00:53`，并紧随 `19:00:53 note_play_mode - play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)`。

### 2.2 改动

- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:576-584`
  只在**已记录模式不是 unknown** 且与检测值不同时才 WARNING；`unknown` 只作为初始化学习，走 `note_play_mode` 的 INFO（`unknown -> random`）。已知值之间的真实漂移（如 `list→random`）仍保留 WARNING。

这不是单纯静音：它把「漂移」的判定修正为「两个已知值不一致」，unknown 是「还没读到过」而不是一个记录值。

---

## 3. P3（低）`room_name_in_dialog` 2 秒超时 WARNING

### 3.1 根因

`SoulRoomProfileSurface.read_room_title()` 读房名时，先用 `wait_for_element('room_name_in_dialog', timeout=2)` 探测抽屉里的那一行。这个元素**只有当房间信息抽屉打开时才存在**；接地/兜底读发生在抽屉关闭的主界面，此时它必然不在屏上 → 每次读都等满 2 秒并打一条 WARNING，再回退到 `chat_room_title`。

取证：

- 当前构建（#578）1 条：`18:18:29 [W]wait_for_element:55 - Element room_name_in_dialog… not found within 2 seconds`。
- 24h 同组窗口文件直接 grep `[W].*room_name_in_dialog` = **18 条**（巡检表按自己的窗口口径记 15 条，差异在边界）。
- 回退逻辑每次都成功：抽屉打开时（如 `19:00:18`、`19:10:32`、`20:02:41` 的 `_title_after_success` 后回读）该元素都是**当场命中**（`wait_for_element:52 Found element: room_name_in_dialog`，无等待）；未打开时回退到 `chat_room_title`，巡检未观察到任何功能失败。

### 3.2 改动

- `src/ushareiplay/adapters/outbound/appium/ui/element_finder.py:39-67`
  `wait_for_element(..., quiet=False)`：`quiet=True` 时超时只记 DEBUG（与既有 `wait_for_any_element(..., quiet=...)` 的约定一致）。
- `src/ushareiplay/adapters/outbound/appium/soul/room_profile.py:232-236`
  该探测改为 `wait_for_element('room_name_in_dialog', timeout=2, quiet=True)`，保留原有 2 秒等待（抽屉打开时的动画容错不变），只把「元素不在屏上是常态」的超时从 WARNING 降到 DEBUG。

---

## 4. 验证

### 4.1 测试命令与结果

```text
$ uv run pytest -q
3215 passed in 288.54s (0:04:48)
```

受影响模块的定向测试：

```text
$ uv run pytest -q tests/test_chat_backfill_dedup.py tests/test_qq_music_playlist_info.py \
    tests/test_room_profile_title.py tests/test_element_finder.py
79 passed
```

新增/更新的用例：

- `tests/test_chat_backfill_dedup.py:64-91`
  - `test_live_observe_after_backfill_logs_once_and_never_warns`：补漏派发后再经实时派发同一行，总记录数由原来的 2 改为 **1**（P1 对 A/B）。
  - `test_live_repeated_line_is_dispatched_twice`：实时自己派发的同一文本再说一遍仍派发两次（防止过度去重）。
  - `test_ledger_is_bounded_by_ttl`：账本值改为二元组。
- `tests/test_qq_music_playlist_info.py:298-334`
  - `test_first_playlist_read_learns_unknown_play_mode_without_warning`：`unknown→random` 无 WARNING，模式更新为 random。
  - `test_known_play_mode_drift_still_warns`：`list→random` 仍 WARNING。
- `tests/test_room_profile_title.py:760-780`
  - `test_read_room_title_probes_the_optional_dialog_quietly`：探测调用必须是 `quiet=True`，并回退到主界面房名。
- `tests/test_element_finder.py:70-92`
  - `test_wait_for_element_quiet_timeout_does_not_log_warning`：`quiet=True` 超时不进 WARNING、只进 DEBUG。

### 4.2 修复前后计数对比

> 「修复后」以单测与代码路径为准；本任务按铁律**未部署**，因此没有远端新构建的实跑计数。

| 签名 | 24h（同组日志文件 grep） | 当前构建 #578 | 修复后 |
|---|---:|---:|---|
| `wait_for_element … room_name_in_dialog … not found within 2 seconds`（W） | 18（巡检表 15） | 1（18:18:29） | 该探测不再产生 WARNING（降 DEBUG） |
| `get_playlist_info - play_mode_key drift`（W） | 10（严格窗口 9；其中 recorded=unknown 8） | 1（19:00:53，unknown→random） | unknown 初始化不再告警；已知值漂移仍 WARNING |
| `chat.log` 跨事件重复（#578 窗口） | 3 对 / 43 条（11.6%） | 3 对 | 对 A、对 B 两类机制被移除；对 C（24 分钟 TTL 远距回读）保留，见 §5 |

`chat.log` 当前快照已增至 44 条（20:02:53 新增 1 条机器人自身消息），重复对与巡检快照一致，未新增其它重复类型。

---

## 5. 残余与未修（留档）

1. **对 C：TTL 过期后的远距回读（P1 残余）**
   - 现状：一条已派发旧行在 24 分钟后仍被补漏扫描读到，因 `BACKFILL_LEDGER_TTL_SECONDS=600` 过期而再次派发。
   - 不改原因：安全的判定需要「行 ID / 从 anchor 起算的序号」，`scroll_container_until_element` 目前只返回累积并反转的文本列表，没有稳定 ID；run23 报告 §6.1/§7 明确标注为未验证。取消/放大 TTL 会误杀合法的同文本系统公告。
   - 后续方向：给 `message_content` 行取稳定 ID（resource-id 里目前只有 `tvContent`，需要找可用的行标识），或在补漏里用 anchor 位置截断并先在离线用例中钉住列表顺序语义。

2. **对 C 的行为风险**：与巡检结论一致，对 C 是 `chat.log` 记录重复，当前构建没有观测到对应的重复业务动作（20:02 无真实打招呼）。仍建议下一轮在修复行 ID 后一并消掉。

3. **P4 / P5**：按协调者指令未改动。P4（旧构建 `wait_for_any_element ['souler_name','user_name']` ERROR 集群）当前构建为 0；P5（在线人数 mismatch、`Failed to find singer` INFO）均自愈/正常分支。

---

## 6. 改动文件

生产代码：

- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`
- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py`
- `src/ushareiplay/adapters/outbound/appium/soul/room_profile.py`
- `src/ushareiplay/adapters/outbound/appium/ui/element_finder.py`

测试（新增/更新用例与测试替身签名适配）：

- `tests/test_chat_backfill_dedup.py`
- `tests/test_qq_music_playlist_info.py`
- `tests/test_room_profile_title.py`
- `tests/test_element_finder.py`
- `tests/room_profile_support.py`
- `tests/test_room_profile_grounding.py`、`tests/test_room_profile_notice.py`、
  `tests/test_room_profile_recommendation.py`、`tests/test_room_profile_row_editor.py`、
  `tests/test_room_profile_surface_spacing.py`、`tests/test_party_settings_recommendation.py`
  （仅给测试替身的 `wait_for_element` 增加 `quiet=False` 形参）

文档：

- `docs/patrol/run24-patrol-report.md`（巡检 A 原文，逐字节一致）
- `docs/patrol/run24-fix-report.md`（本文件）

未做：push / 合并 PR / 部署 / 改动远端 / 向 `w1:p1` / `w1:pB` 注入文字。
