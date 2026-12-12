# 巡检修复报告 — run 23（chat.log 重复记录）

- 任务：修复 run 23 · B 阶段 chat.log 重复记录（定位报告见 `docs/patrol/run23-chat-log-duplication-report.md`）
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run23-fix`
- 基线：`run23-fix` @ `f294770`（`main` 同族，起点已用 `git status` / `git log --oneline -3` 确认）
- 分支：`fix/run23-chat-log-duplication`
- 日期：2026-12-12
- 范围：仅聊天摄入/补漏；未改座位、歌单、房间、UI 相关代码
- 远端：本阶段未做远端取证、未重启服务、未操作房间、未部署

## 根因

一句话：补漏路径每找到一行都写两条日志（`_scan_missed_history` 自己的 `chat_logger.warning` 与 `dispatch_intake` 各写一次），而且补漏去重只靠 3 行宽的实时窗口 `_known`，跨轮次没有「已派发」账本，同一批历史行会被下一轮补漏重扫、重派发。

- 缝 1 · 双写：#330（2026-09-25）把补漏改成 `self.dispatch(...)` 后，`message_manager.py:518` 的 `self.chat_logger.warning(chat)` 与派发内各分支的写入重复 → 每条补漏行每轮写两遍。实测形状是「先一整块 `[W]`、再一整块 `[I]`」（定位报告 §2.2）。
- 缝 2 · 跨轮次无账本：`observe` 的 `_known`/`_recent` 只保留 3 行窗口，`_scan_missed_history` 从不把已派发的历史行写回任何跨轮次集合 → 同一批历史行被多轮补漏重扫（定位报告 §2.3），并造成过命令重复入队（报告 §3.2d）。
- 与 #574–#577 无关：双写由 #330 引入，`[W]` 行由 #93（2026-02-03）引入；#574 只改 anchor 日志级别。

## 改动

### 缝 1 · 单一写入点

`src/ushareiplay/adapters/inbound/runtime/message_manager.py`

- 删除 `_scan_missed_history` 里的 `self.chat_logger.warning(chat)`（原 :518）。`dispatch_intake` 每个分支（现 :340–393）已经写过一次，删除不丢信息；该 `[W]` 是「补漏找到了」的周期性检测日志，占 WARNING 频道不符合 AGENTS.md 日志静默铁律。
- 删除后补漏路径不再产生任何 `[W]`，`chat.log` 的 `[W]` 计数可直接作为验收断言。

### 缝 2 · 跨轮次的已派发账本

`src/ushareiplay/adapters/inbound/runtime/message_manager.py`

- 新增 `MessageManager._backfilled: OrderedDict[str, float]`（:107），键 = `strip_quoted_segment(content)`，值 = `time.monotonic()` 时间戳。
- 写入点只有一处：`dispatch_intake` 的逐行循环开头 `self._record_dispatched(content)`（:339）。实时与补漏共用这条派发缝，因此「已派发」对两条来源都成立；补漏路径是唯一读账本的地方。
- 新增 `_record_dispatched`（:467）/`_prune_backfilled`（:482）：插入/刷新后按 TTL 与容量淘汰最旧项。
- `_scan_missed_history` 的去重来源由 `_known` 换成账本快照：`self._prune_backfilled(time.monotonic()); known_chats = set(self._backfilled)`（:561–562）；扫描结果与账本键两端都 `strip_quoted_segment`。
- 删除了同一次扫描内的 `chat in missed_lines` 文本合并：屏幕上一次真的出现两行「在」时必须派发两次（任务回归 2）；跨轮次的重复由账本挡住。
- 账本清空：`_scan_missed_history` 的 `if not key: self._backfilled.clear(); return None`（:551–555）。锚点消失意味着补漏连续性断了（重进房间最典型），账本必须清空；进程重启本身是全新实例，天然为空。
- 这不是双轨兼容：账本是补漏路径的唯一去重来源，没有开关、没有回退；实时 `observe` 的 `_known`/`_recent` 语义未改。

### 去重键与账本边界（最终选择）

- **去重键**：`strip_quoted_segment(完整多行 content)`，与旧 `known_chats` 一致；不用首行（多行消息续行会判错），不做跨批次的全局文本去重（会误杀 Soul 的真实重发公告）。
- **容量上限**：`BACKFILL_LEDGER_MAXLEN = 200`（:68）。理由：一个房间在补漏窗口内的历史行数远小于 200；上限只用于兜住刷屏或长时间不换 anchor 时的内存。
- **TTL**：`BACKFILL_LEDGER_TTL_SECONDS = 600.0`（10 分钟，:72）。理由：同一文本隔很久再出现通常是真的又发了一次；TTL 限制文本键误杀的窗口。写路径与读路径都会淘汰过期项（静屏时没有派发写入，读前也需要按 TTL 清一次）。
- **清空时机**：房间重新进入 / 进程重启 / anchor 消失。实现上：进程重启 = 新实例；房间重进与 anchor 消失共用 `if not key` 的清空（重进后旧 anchor 不在屏幕上，扫描拿不到 key）。没有为「重进房间」新增房间代码钩子，避免扩大改动面。

### 测试

- 新增 `tests/test_chat_backfill_dedup.py`（7 个用例）：两轮补漏只记/只派发一次；一次扫描两条同文本不同位置行派发两次；补漏后实时再看到只写一条且无 `[W]`；两轮补漏命令行只入队一次；anchor 消失清空账本；账本容量与 TTL 有界。
- 更新 `tests/test_quoted_message_propagation.py::test_missed_message_scan_anchors_on_the_quote_free_line`：原本断言 `chat_logger.warning`，缝 1 已删除该写入，改为断言派发日志（同一命题：锚点行本身没有被当成漏行）。
- 未触碰 `_scan_missed_history` 的 anchor DEBUG 行（现 :534）；`tests/test_backfill_anchor_log_level.py` 继续通过。

## 验证（真实输出）

修复前先用新用例证明缺陷存在（临时只回退源文件，保留测试）：

```text
$ uv run pytest tests/test_chat_backfill_dedup.py::test_two_backfill_rounds_log_and_dispatch_a_line_once \
    tests/test_chat_backfill_dedup.py::test_two_backfill_rounds_queue_a_command_once -q
>       assert _logged(chat_window.logger).count(line) == 1
E       AssertionError: assert 2 == 1
E        +  where 2 = ['souler[Bob]说：在', 'souler[Bob]说：在'].count('souler[Bob]说：在')
>       assert queued.count("$info") == 1
E       AssertionError: assert 2 == 1
E        +  where 2 = ['$info', '$info'].count('$info')
2 failed in 0.07s
```

同一份新用例在修复前源文件上共 7 个全部失败（含 `[W]` 已删、账本不存在的 AttributeError）。

修复后目标/相关测试：

```text
$ uv run pytest tests/test_chat_backfill_dedup.py tests/test_backfill_anchor_log_level.py \
    tests/test_quoted_message_propagation.py tests/test_message_batch_intake_seam.py \
    tests/test_runtime_queue_pipeline.py tests/test_message_content_gift.py \
    tests/test_self_message_guard.py tests/test_seat_management_interface.py \
    tests/test_on_mic_playback_muting.py -q
90 passed in 1.87s
```

全量：

```text
$ uv run pytest -q
3210 passed in 287.08s (0:04:47)
```

（基线 run22 全量为 3203 passed；本分支 +7 即新增的 7 个用例。）

## 部署后观测（验收断言，对应定位报告 §6.4）

只读观测，≥1 小时：

1. `grep -c '^\S* \S* \[W\]' chat.log` = **0**（缝 1 的直接断言）。
2. 同一文本在 90s 内出现次数 ≤1（补漏来源）；A 桶「补漏回声」应降到 ~0。
3. `grep 'backfill command added to queue'` 中同内容 120s 内重复 = **0**（缝 2 的行为断言）。
4. `chat.log` 重复率与唯一消息数对比：A 桶消除，C 桶（系统公告/真实重发）保持不变。

## 残余风险

- **文本键的误杀窗口**：同一用户/系统在 10 分钟内真的又发了一次同文本，且第二次只出现在补漏扫描里、第一次已被派发 → 第二次会被账本挡住。窗口由 200 条与 600s 双重限制；anchor 消失时清空。定位报告 §7 指出若能从 `page_source` 拿到稳定行 ID，键应升级为该 ID，可彻底消除此风险（本轮未做）。
- **补漏后实时再看到同一行**：任务要求实时 `observe` 语义不动，因此实时路径仍会再派发一次（日志重复），不会读取账本。这是定位报告 §2.4 的第三类重复，本任务只消除「两轮补漏」的行为重复；相关用例按任务口径断言「实时只写一条」。
- **同一次扫描内的同文本行**：去掉了旧的文本合并，屏幕上真实两行「在」会派发两次（任务要求）；若 UI 极端情况下把一个气泡重复列两次，也会派发两次。这是文本键方案的固有权衡。
- **房间重进但旧 anchor 仍可见**：账本不会清空，只能等 TTL 或容量淘汰；概率低（重进后旧 anchor 通常已不在屏幕）。
- 未在真机重放整点命令；行为验证基于自动化回归与现场日志的对账结论。

## 改动文件

- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`
- `tests/test_chat_backfill_dedup.py`（新增）
- `tests/test_quoted_message_propagation.py`（断言随缝 1 从 warning 改为 info）
- `docs/patrol/run23-chat-log-duplication-report.md`（从主工作区原样复制，357 行，内容未改）
- `docs/patrol/run23-chat-log-duplication-fix-report.md`（本报告）

## 未解决问题

- 无功能未解决项。未 push、未开 PR、未合并、未部署，修复保留在本地分支 `fix/run23-chat-log-duplication`。
- 后续可选项：拿到稳定屏幕行 ID 后把去重键从文本升级为行 ID（定位报告 §7.1），可同时消除文本误杀与同气泡重复列出的权衡。
