# run23 · chat.log 重复记录根因定位报告

- 范围：定位 A 阶段，只读取证，不改代码。
- 取证方式：`herdr --machine ushare-play-103 pane run/read` 注入只读 shell 脚本到 `w1:pC`（logs 目录），取回文本后本地分析；未 ssh、未 attach、未操作远端房间。
- 结论分级：**【已证实】** 有代码行 + 日志行 + 时间戳；**【推断】** 有多条间接证据但缺少直接对账；**【未验证】** 本次取不到证据。

---

## 1. 现象与量化口径

### 1.1 数据来源与统计方法

- 数据文件：远端 `/home/tony/github.com/forchain/logs/`（经 `w1:pC` 只读）。
- 「记录」的切分：一行以 `MM-DD HH:MM:SS [L] ` 开头即为一条记录的起点；后续不以时间戳开头的行是它的续行（多行消息），**合并后再统计**——不按行 `uniq`，否则多行消息的续行会被误算成重复。
- 重复 = 同一条完整记录文本（多行合并后）出现 >1 次；重复率 = (记录数 − 去重文本数) / 记录数。
- `chat.log` 的级别后缀由 `RuntimeLogging.attach_chat_logger` 决定（`src/ushareiplay/adapters/outbound/system/runtime_logging.py:156-184`，格式 `%(asctime)s [%(levelname)s] %(message)s`）：`[W]`=WARNING，`[I]`=INFO，`[C]`=CRITICAL。**级别本身就是证据**（见 §2）。

### 1.2 量化结果（本次实测）

| 文件 | 覆盖时段 | 记录数 | 去重后 | 重复条数 | 重复率 | 其中 `[W]` 记录 |
|---|---|---:|---:|---:|---:|---:|
| chat.log（快照 17:33，51 条） | 15:57→17:33 | 51 | 39 | 12 | 23.5% | 5 |
| chat.log（快照 ~17:40，活跃增长中） | →17:40 | 69 | 47 | 22 | 31.9% | 13 |
| chat_2026-12-12_11-19-43.log | 11:12→11:19 | 20 | 16 | 4 | 20.0% | 3 |
| chat_2026-12-12_11-02-28.log | 03:01→10:33 | 99 | 83 | 16 | 16.2% | 5 |
| chat_2026-12-12_15-19-20.log | 11:37→15:19（#576 构建） | 153 | 91 | 62 | 40.5% | 28 |
| chat_2026-07-13_07-28-32.log | 7-12→7-13 | 378 | 301 | 77 | 20.4% | 28 |
| chat_2026-07-11_00-05-24.log | 7-09→7-11 | 505 | 404 | 101 | 20.0% | 61 |
| chat_2026-07-12_14-28-00.log | 7-11→7-12 | 707 | 545 | 162 | 22.9% | 73 |
| chat_2026-07-09_17-30-04.log | 1-01→7-09 全量档案 | 219133 | 85297 | 133836 | 61.1% | 19892 |

> `chat.log` 是活跃文件，本次取证期间从 51 条增长到 69 条；表中给了两个快照，后续引用以 69 条快照为准。

### 1.3 把重复再分成三类（关键：7 月那 20% 与今天的 20% 不是一回事）

对每个文本的所有出现按时间排序，逐条判桶：

| 文件 | A·补漏回声（300s 内重复且组内存在 `[W]`） | B·近距重复（≤60s 但无 `[W]`） | C·远距重复（>60s） | 重复总数 |
|---|---:|---:|---:|---:|
| chat.log（69 条快照） | **18** | 0 | 4 | 22 |
| chat_2026-12-12_15-19-20.log | **44** | 2 | 16 | 62 |
| chat_2026-12-12_11-02-28.log | **8** | 0 | 8 | 16 |
| chat_2026-12-12_11-19-43.log | **4** | 0 | 0 | 4 |
| chat_2026-07-13_07-28-32.log | 11 | 6 | **60** | 77 |
| chat_2026-07-11_00-05-24.log | 20 | 7 | **74** | 101 |
| chat_2026-07-12_14-28-00.log | 26 | 4 | **132** | 162 |

结论：**7 月的 20% 里 78–81% 是「不同时间确实又发了一次同样的内容」（合法重复）；今天 12-12 的几个文件里 50–100% 是「同一屏幕消息被重复记录」。** 只看重复率数字会把两种完全不同的现象混为一谈。

---

## 2. 写入路径

### 2.1 实时扫描（observe）路径 —— 每行写 1 次

```
src/ushareiplay/adapters/inbound/ui_events/message_content.py:64-72
    message_manager.observe(content_list)          # 给出 delta.new_lines
    message_manager.dispatch_intake(delta.new_lines, room_owner=...)
        ↓
src/ushareiplay/adapters/inbound/runtime/message_manager.py:321-375  dispatch_intake()
    321  for content in lines:
    322    if self._is_own_message(content):
    323        chat_logger.info(content)              # ← 写点（own message）
    333        chat_logger.info(content)              # ← 写点（回溯到的入场横幅）
    339        chat_logger.info(content)              # ← 写点（上麦）
    348        chat_logger.critical(content)          # ← 写点（礼物）
    364        chat_logger.critical(content)          # ← 写点（@群主 keyword）
    370        chat_logger.info(content)              # ← 写点（只有触发符）
    372        chat_logger.critical(content)          # ← 写点（命令）
    375        chat_logger.info(content)              # ← 写点（普通发言）
```

每个分支都写，所以**凡进入 `dispatch_intake` 的行，必定有且只有一次写入**。

### 2.2 补漏（backfill）路径 —— 每行写 2 次

```
message_content.py:81-82     if delta.missed: process_missed_messages(delta.anchor)
message_manager.py:445-477   process_missed_messages()
message_manager.py:479-526   _scan_missed_history()
    511  known_chats = {strip_quoted_segment(c) for c in self._known}
    513  for chat in attribute_values:
    518      self.chat_logger.warning(chat)         # ← 写点 1（补漏自己写一次）
    521  commands = await self.dispatch(...)       # → dispatch_intake → 322-375 ← 写点 2
```

**同一行被补漏找到时，会写两条记录：一条 `[W]`（518），一条 `[I]`/`[C]`（dispatch_intake）。这个「每轮两写」是 #330（2026-09-25）把补漏改成 `self.dispatch(...)` 时引入的——在此之前（#93 起）补漏每行只写一条 `[W]`，不再经过派发日志（见 §5.1 的旧代码）。**

【已证实】`chat.log` 16:28:05 的实际内容：

```
12-12 16:28:05 [W] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等5人 / 【星辰之翼1星】
12-12 16:28:05 [W] 【派对通行证】您已完成收到1个大于等于8soul币的礼物…
12-12 16:28:05 [W] 进来好久了，邀请我上麦吧
12-12 16:28:05 [I] souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等5人 / 【星辰之翼1星】
12-12 16:28:05 [I] 【派对通行证】…
12-12 16:28:05 [I] 进来好久了，邀请我上麦吧
```

先一整块 `[W]`、再一整块 `[I]`——这正是「518 先循环写完，再 `dispatch` 循环写一遍」的形状，不是两次独立事件。

### 2.3 第二轮补漏：同一个 `[W]` 文本会在下一轮再出现

`observe()`（`message_manager.py:187-214`）里：

```python
211  self._known = tuple(previous) + new_lines      # previous = self._recent（maxlen=3, 第 63 行）
212  for line in new_lines: self._recent.append(line)
```

`_scan_missed_history` **从不把自己派发过的 `missed_lines` 写回 `_known` 或 `_recent`**。因此下一轮补漏再次滚动到同一批历史行时，`known_chats` 里没有它们，于是再写 `[W]`+`[I]` 一遍。

【已证实】同一批文本在 11 秒后被第二轮补漏重扫：

```
16:27:55 [D] acquired: chat_backfill   last_chat=souler[Joyer]说：标题已更新为: 猜你喜欢-沉浸刷歌
16:28:05 [D] released: chat_backfill      ← 第一轮：16:28:05 的 [W]×3 + [I]×3
16:28:08 [D] acquired: chat_backfill   last_chat=兴趣主题已更换为「For」
16:28:16 [D] released: chat_backfill      ← 第二轮：16:28:16 的 [W]×2 + [I]×2（同一批礼物/通行证文本）
```

### 2.4 实时/补漏贡献量（用时间戳对齐 `chat_backfill` 事件）

| chat 文件 | `[W]` 记录数 | 同一次运行内 `released: chat_backfill` 次数 | `[W]` 落在 release ±5s 内的条数 |
|---|---:|---:|---:|
| chat_2026-12-12_15-19-20.log | 28 | 23 | **28 / 28（100%）** |
| chat_2026-12-12_11-02-28.log | 5 | 6 | **5 / 5（100%）** |
| chat.log（15 条 W 时快照） | 15 | 11 | 10 / 15（其余落在窗口边界，±10s 内可对齐） |

补漏贡献的拆解（15-19 文件）：
- 单轮双写额外产生 **28 条**（= `[W]` 数）；
- 其中 7 个文本被 ≥2 轮补漏重复扫描，额外再产生 **8 条** `[W]`（以及对应的 8 条 `[I]`）；
- 剩余重复主要来自「补漏先看到、实时 `observe` 再看到同一行」——两条路径共享 `dispatch` 但**不共享已派发账本**（补漏用 `_known`，实时用 `_recent`，互不更新），所以 11:12:37 补漏写 `[W]`+`[I]`、11:12:39 实时又写一条 `[I]`（见 §3）。

---

## 3. 日志侧 vs 行为侧

### 3.1 判定

**大部分是日志重复；但「第二轮补漏」会真实重复派发——命令重复入队有实证，只是频次低。**

- 同一行只被写一次时（实时或补漏单轮），机器人动作一次。
- 同一行被补漏重扫时，`dispatch_intake` 会被调用两次 → 命令会 `put_message` 两次、礼物会 `handle_gift_receive` 两次。这是行为重复，不只是日志重复。

### 3.2 逐条对账

**(a) 机器人自己的消息「已邀请 Souffle 入座 1 号座位」在 11:02 文件里出现 3 次 —— 3 次独立事件还是 3 次重复派发？**

答案是**1 次真实动作 + 3 条日志记录**：

```
12-12 08:09:54 [I]invite_user_to_seat:1393 - 已邀请 Souffle 入座 1 号座位      ← 唯一一次真实邀请
12-12 08:10:05 [I]send_message:196 - Entered message (attempt 1): 已邀请 Souffle 入座 1 号座位  ← 唯一一次发送
12-12 08:10:14 [I]dispatch_intake:324 - Own message skipped, not dispatched: …  ← 补漏看到它（W+I 两条日志）
12-12 08:10:19 [I]dispatch_intake:324 - Own message skipped, not dispatched: …  ← 实时 observe 又看到它（I 一条日志）
```

`chat.log` 侧的时间戳正是 `08:10:14, 08:10:14, 08:10:19`（3 条）。**行为侧只有一次邀请 + 一次发送**，两条派发都被 `_is_own_message` 守卫挡下（`message_manager.py:322-324`），没有重复执行。

**(b) 主题更新「Updating topic to 即兴的华彩」在 11:19 文件里出现 3 次**

```
12-12 11:12:24 [I]_topic_after_success:187 - Topic updated successfully to: 即兴的华彩   ← 一次真实更新
12-12 11:12:27 [I]send_message:196 - Entered message (attempt 1): Updating topic to 即兴的华彩 ← 一次真实发送
12-12 11:12:37 [I]dispatch_intake:324 - Own message skipped, not dispatched: …   ← 补漏
12-12 11:12:39 [I]dispatch_intake:324 - Own message skipped, not dispatched: …   ← 实时
```

`chat.log` 侧 `11:12:37 ×2（W+I）+ 11:12:39 ×1（I）` = 3 条。同样只有一次行为。

**(c) 礼物 16:53:27（chat.log 里 `[C]`）**

```
16:53:27 [I]dispatch_intake:355 - Gift received from user '𝐎𝐫𝐞𝐨.！🍪'
16:53:27 [I]handle_gift_receive:437 - Enqueued thank-you message '@𝐎𝐫𝐞𝐨.！🍪 谢谢' to MessageQueue
16:53:38 [I]send_message:196 - Entered message (attempt 1): @𝐎𝐫𝐞𝐨.！🍪 谢谢
```

一条礼物 → 一次道谢 → 一次发送。后续 16:53:28/16:53:47/16:53:58 三轮补漏没有把这条礼物再处理一遍（`chat.log` 中该礼物只有 1 条 `[C]`）。

**(d) 反向证据：命令确实被补漏重复入队**

全量应用日志（`UShareIPlay*.log`）里 `backfill|screen command added to queue` 共 243 次，同内容 ≤120s 内重复 34 次；其中补漏来源的重复例：

```
11-03 13:09:02 screen   :playlist    → 11-03 13:10:50 backfill :playlist
10-27 10:49:16 screen   :seat        → 10-27 10:49:45 backfill :seat
11-02 09:32:10 screen   :seat 2 11   → 11-02 09:32:42 backfill :seat 2 11
11-04 23:28:09 backfill :seat        → 11-04 23:28:45 backfill :seat
11-05 01:00:36 backfill :info        → 11-05 01:00:57 backfill :info
11-11 01:42:58 backfill :seat 2 10   → 11-11 01:43:35 backfill :seat 2 10
11-11 01:42:58 backfill :skip        → 11-11 01:43:35 backfill :skip
11-13 22:58:23 backfill :seat 2 2    → 11-13 22:59:55 backfill :seat 2 2
11-17 20:26:47 backfill :radio       → 11-17 20:27:46 backfill :radio
11-22 23:13:40 backfill :skip        → 11-22 23:15:31 backfill :skip
```

【已证实】同一个屏幕命令行被两轮补漏各入队一次（行为重复）。【未验证】这些命令是否真的被执行两次——对应日期的应用日志已轮转删除，只剩入队记录可对账。

---

## 4. 合法重复 vs 记录重复

### 4.1 合法重复确实存在且量很大

Soul 自身会反复推送内容完全相同的系统消息：`【心动糖果铺】恭喜…`、`【派对通行证】…`、`进来好久了，邀请我上麦吧`、`房间有些冷清呢…`、`加入粉丝团，尊享本派对粉丝特权`、`XX进来陪你聊天啦`、抽奖公告、`房主已开启兴趣陪伴`。

- 【已证实】`chat_2026-07-09_17-30-04.log`（1-01→7-09）里 `进来好久了，邀请我上麦吧` 出现 **10004 次**，首次 `01-01 00:08:05`、其后跨 6 个月分布；
- 【已证实】`chat_2026-07-12` 文件里同一文本出现 42 次；`Outlier进来陪你聊天啦` 6 次。
- 【已证实】机器人自己的 `Updating topic to X`、`标题已更新为: X` 在不同时间也会重复出现（每个整点都会改主题）。

### 4.2 区分规则（供修复使用）

| 判据 | 结论 |
|---|---|
| 同一文本出现在**同一次** `_scan_missed_history` 扫描的 `attribute_values` 里 | 同一屏幕行的多次快照/两轮补漏 → **记录重复** |
| 同一文本出现在 anchor **之后**（新消息一侧），且不在补漏扫描结果里 | **合法新消息** |
| 同一文本跨分钟/小时/天重复，且不落在同一扫描批次 | **大概率合法**（系统公告、用户又发一次同内容），不可按文本全局去重 |
| 同一文本 2 分钟内既出现在补漏、又出现在实时 observe | 记录重复（两条路径不共享账本） |

**结论：修复不能用「按文本去重」的全局集合。**

---

## 5. 时间线与「是否由近期合并引入」

### 5.1 机制的引入时间（两段，别混为一谈）

**(i) 补漏自己写一条 `[W]`：自 #93（`24a8ddf` / `3ab58da`，2026-02-03）**

```diff
+ if chat not in self.recent_chats and chat not in self.latest_chats and chat not in missed_chats:
+     self.chat_logger.warning(chat)
```

早期这段只在「没被去重集挡住」时写一条，命中的行**不再走派发日志**——所以 7 月的档案里 `[W]` 是 8–12% 的单条记录，不是成对的。

**(ii) 同一行每轮写两条（`[W]` + 派发 `[I]`/`[C]`）：自 #330（`4a7011a`，2026-09-25）**

#330 把补漏改成 `missed_lines` + `self.dispatch(...)`，派发内部（今天的 `dispatch_intake`）对每行再写一次。旧实现对比：

```python
# 4a7011a^（#330 之前，src/ushareiplay/managers/message_manager.py）
if chat not in known_chats and chat not in missed_chats:
    self.chat_logger.warning(chat)      # 只此一条
    missed_chats.add(chat)
    is_missed = True
result = classify_chat_line(chat, room_owner=room_owner)
# keyword / gift / command 分支均不再写 chat_logger
```

- 【已证实】7 月档案里已有 `[W]`（7-11：61 条 / 7-12：73 条 / 7-13：28 条；7-09 全量档案：19892 条）→ (i) 在 7 月就在工作。
- 【已证实】今天每轮补漏必然成对出现 `[W]` + `[I]`（§2.2 的 16:28:05 样例）→ (ii) 已生效。

### 5.2 近期合并逐个排除

| 提交 | 触及文件 | 是否影响聊天摄入 |
|---|---|---|
| #574 `f592c39`（12-11 22:01） | `message_manager.py` 仅 4 行 diff：`logger.critical(f"last_chat={anchor}")` → `logger.debug(...)` | **否**。扫描、派发、去重逻辑一行未动；本次复核了完整 diff |
| #575 `ff85aeb`（12-12 02:08） | `room_profile.py`、`seat_panel_driver.py`、`soul_handler.py`、`element_finder.py`、`room/ports.py`、`row_editor.py` | **否** |
| #576 `9f112c2`（12-12 11:34） | `qq_music_handler.py`、`seat/use_cases.py` | **否** |
| #577 `f294770`（12-12 15:51） | `qq_music_handler.py` | **否** |

以上三者文件清单均不含 `src/ushareiplay/adapters/inbound/runtime/*`、`adapters/inbound/ui_events/message_content.py`。

- #569（`8d4acf3`，12-10）新增 `_is_own_message` 守卫：它**多**给机器人自己的消息加了一次 `chat_logger.info`（`message_manager.py:322-324`），但**减少**了行为侧自回声。它不是重复率上涨的根因，只是让「own message 在 chat.log 里重复」更容易被看到。

### 5.3 明确判定

**不是 #574 / #575 / #576 / #577 引入的。** 补漏写日志的机制自 2026-02-03 起存在；「每轮两写」的加倍由 #330（2026-09-25）引入；两条摄入路径互不更新已派发账本这一缺陷则更早。三者都早于本轮所有合并。

### 5.4 15:19 文件 40.5% 的解释（不是 #576 的锅）

- 该文件覆盖 11:37→15:19，正是 #576 构建的运行窗口；但高重复率有独立原因：
  1. **文件开头是 11:35 服务重启后重新入房的首轮扫描**：`11:37:53 [C] souler[Joyer]说：[11:21:16] seat ... @Joyer`——把重启前 11:21 的旧消息也读进来了（首轮 `observe` 时 `_recent` 为空，整屏都当新增）。
  2. **补漏相对消息量太密**：该 run 内 `acquired: chat_backfill` 23 次，而 3.7 小时里唯一消息只有 91 条，补漏回声占了重复的 71%。
  3. 单轮双写 + 第二轮重扫（§2.2/§2.3）。
- 对比同时长但补漏稀疏的 11:02 文件（6 次补漏 / 7.5 小时）：重复率只有 16.2%。

**所以「重复率相当」这个说法在"重复率"这个粗口径下成立，但"屏幕重录"的占比今天明显更高；即便如此，也不能归因到 #574–#577。**

---

## 6. 修复建议

### 6.1 缝（两处，互不依赖）

**缝 1 · 单一写入点（必须）**

删除 `src/ushareiplay/adapters/inbound/runtime/message_manager.py:518` 的 `self.chat_logger.warning(chat)`。

- `dispatch_intake` 的每个分支（322-375）都已经写了一条，删掉 518 **不丢任何信息**。
- 该 `[W]` 也不是错误语义：它记录的是「这条被补漏找到了」，属于周期性检测的非行为日志，占 WARNING 频道本身也不符合 AGENTS.md 的日志静默铁律。
- 删掉后，chat.log 每条记录只对应一次派发；`[W]` 会归零，可直接作为验收断言。

**缝 2 · 跨轮次的已派发账本（必须，否则第二轮重扫仍在）**

`_scan_missed_history` 把本次 `missed_lines` 记入一个**只给补漏使用**的有界账本，下一轮 `known_chats` 取它的并集：

```
self._backfilled: OrderedDict[str, float]   # strip_quoted_segment(content) -> monotonic ts
- 容量上限（如 200 条）或 TTL（如 10 分钟）；
- 只做「同一 anchor 纪元内的补漏去重」；
- 清空时机：房间重新进入 / 进程重启 / anchor 消失（`if not key: return None`）。
```

- 实时 `observe` 的窗口逻辑保持不动（`_known`/`_recent` 语义不变），账本只影响补漏。
- 这不是双轨兼容：账本是补漏路径的**唯一**去重来源，不是「新机制 + 旧回退」。

**去重键设计**

- 键 = `strip_quoted_segment(完整多行 content)`，与现有 `known_chats`（511 行）一致；
- **不要**用首行（多行消息会把续行判断错）；
- **不要**做全局按文本去重（会把 §4 的合法重复全部误杀）；
- 若后续能从 `page_source` 拿到稳定的行 ID/索引，键应升级为「行 ID」或「(content, 从 anchor 起算的序号)」——见 §7 未验证项。

### 6.2 风险清单

| 风险 | 说明 | 缓解 |
|---|---|---|
| 误杀「确实又发了一次」 | 同一用户短时间内说两次「在」 | 账本仅用于**补漏侧、anchor 之前的旧行**；anchor 之后的新行走 `observe`，不受影响。TTL/容量有界，限制误杀窗口 |
| 破坏 #574 语义 | `_scan_missed_history:487` 的 anchor 必须是 DEBUG | 不碰该行；回归用现有 `tests/test_backfill_anchor_log_level.py` |
| 派发语义变化 | 命令必须恰好一次：不能漏派也不能重派 | 修复前先补「两轮补漏 → 只入队一次」的失败测试；现有重复入队事件（§3.2d）作为反例基线 |
| 引入双轨/静默降级 | 不许「新旧两条路都留着」 | 直接删 518、直接替换 `known_chats` 来源，不留开关 |
| quoted message | `souler[X]说：[引用] 正文` 的引用段会让同一行文本不同 | 沿用 `strip_quoted_segment`，两端（扫描结果与账本）都剥引用 |
| 多行消息 | 礼物/公告是多行记录 | 键用完整多行文本，不用首行 |

### 6.3 回归测试计划

1. `_scan_missed_history` 同一个 fake 手势结果连续调用两次 → `chat_logger` 对同一行只记一次、`dispatch_intake` 只派发一次（新账本生效）。
2. 一次扫描里出现两条**同文本但位置不同**的行（屏幕上真有两行「在」）→ 派发两次（不能被误合并）。
3. 补漏派发过一行后，实时 `observe` 再看到它 → 实时只写一条（现状已如此），且不再重复写 `[W]`（518 已删）。
4. 命令行被两轮补漏扫描 → `message_queue` 只收到一次 `put_message`。
5. `tests/test_backfill_anchor_log_level.py` 继续通过（anchor 仍 DEBUG）。
6. 现有 `tests/test_message_batch_intake_seam.py`、`tests/test_runtime_queue_pipeline.py` 全绿。

### 6.4 验收方式（只读观测，不改远端）

- 部署后跑 ≥1 小时：
  - `grep -c '^\S* \S* \[W\]' chat.log` = **0**；
  - 同一文本在 90s 内出现次数 ≤1（补漏来源）；
  - `grep 'backfill command added to queue'` 中同内容 120s 内重复 = **0**；
  - 对比同期 `chat.log` 重复率与唯一消息数，确认 A 桶（补漏回声）降到 ~0，C 桶（系统公告）保持不变。

---

## 7. 残余风险与未验证项

1. **【未验证】屏幕行是否有稳定 ID**：本次只分析了 chat.log 文本，没有 dump `page_source`。若 `message_content` 行带有稳定属性（如 `content-desc` 内含消息 ID），去重键应直接用行 ID，比文本键可靠得多。需要一次只读的 `page_source` 采样才能定。
2. **【推断】17:35:58 再次记录 16:04 的「抓住糖糖」**：应用日志显示 17:31:05 原派对「派对关闭了」，随后 `create_party_flow` 重建同 ID 房间（`17:31:09`）。推断是重开房间后聊天历史仍可见、首轮 `observe` 整屏当新增；没有单独证据证明那一屏就是历史缓存。
3. **【未验证】重复入队的命令是否真的执行两次**：11-11 等日期的应用日志已轮转删除，只能看到入队记录，看不到 `execute_command_messages`。
4. **【未验证】7-09 全量档案的分桶**：219k 条记录的分桶分析是 O(n²)（单个文本出现上万次），本次只给出总体数字（61.1%），未逐桶拆分；7 月的分桶结论来自 7-11/7-12/7-13 三个文件。
5. **【不可作为证据】感谢语重复**：`Enqueued thank-you message` 1569 条中 1009 条在 5 分钟内重复，但同一用户连续送多个礼物本来就该多次道谢，文本重复不构成行为重复证据。
6. **活跃文件漂移**：`chat.log` 在取证期间从 51 条增长到 69 条，任何百分比都应以快照时间标注。
7. **补漏频次与消息量之比**是重复率波动的主要放大器，但本次没有对「每轮补漏扫描的耗时/行数」做埋点统计，无法给出精确的「每轮补漏平均重扫多少行」。
