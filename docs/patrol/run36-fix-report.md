# run36 修复报告（#589 GIFT_RECEIVE 同批 backfill 重复 dispatch）

- 主控 task：`task_dedff9bd1168`；dispatch：`ctx_92c0b02d9b34`；阶段：run36 修复。
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run36-fix`；分支：`fix/gift-receive-backfill-dedup`；base：`645d3fa`（main，已含 run36 健康/巡检报告）。
- 输入：`docs/patrol/run36-patrol-report.md` §4/§7/§8、`run36-health-report.md`、`gh issue view 589 --repo forchain/UShareIPlay`、协调者 handoff 消息。
- 范围：**仅 #589**（协调者 handoff 明确「巡检已判定范围仅 #589」）。P2 外部链路、`:next` 同批重复观察、N4/O16/O17/O15/N2 等观察项均未动。
- 未部署、未改远端、未动 issue 状态、未发房间消息、未开 PR（按交付边界留待 PR/部署阶段）。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 必修 issue | **#589**：`[BUG] GIFT_RECEIVE 同批 backfill 重复 dispatch，热力值存在二次计数风险` |
| 真实根因 | `GestureHandler.scroll_container_until_element` 每次滑动快照都把**整屏** `message_content` 文本追加进 `attribute_values`；相邻快照重叠的**同一物理行**被重复送进补漏批次 |
| 修复点 | `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`：按连续快照的物理行重叠剔除旧行，只收集新滚入行 |
| 为什么不在 `message_manager` 做同批文本去重 | 补漏批次只有 `list[str]`，**没有物理行身份**；文本去重会把「用户真的连发两次同一礼物」（屏幕上的两行真实消息）一起吃掉 |
| 测试 | 新增 `tests/test_backfill_gift_receive_dedup.py` 5 用例；修复前 4 红 1 绿，修复后 5 绿 |
| 相关测试 | 9 文件 **94 passed**（2.43s） |
| 全量测试 | **3262 passed**（298.20s / 0:04:58） |
| 真机验证 | **未做**（本阶段不部署）；需部署后在真机补漏日志复核 |

---

## 1. 现象（已由 run36 巡检证实）

同一 `chat_backfill` 会话（`18:55:31→18:55:42`）内，礼物热力值公告被重复派发：

```text
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat
12-14 18:55:42 [I]handle_gift_receive:482 - ... cumulative_heat=75554
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +16666 heat
12-14 18:55:42 [I]handle_gift_receive:482 - ... cumulative_heat=92220      ← 多计 16666
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +9999 heat
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat
12-14 18:55:42 [I]dispatch_intake:403 - Heat contribution received from user '喜欢宫百万': +99990 heat
12-14 18:55:42 [I]handle_gift_receive:482 - ... cumulative_heat=302199     ← 多计 99990
```

合法热力值 `16666 + 9999 + 99990 = 126655`，期望累计 `58888 + 126655 = 185543`，实际 `302199`，**多计 `116656`**。

---

## 2. 根因定位（文件:行）

### 2.1 直接代码路径

| 层 | 文件:行 | 说明 |
|---|---|---|
| 补漏派发 | `src/ushareiplay/adapters/inbound/runtime/message_manager.py:306-441`（`dispatch_intake`） | 把 `missed_lines` 逐行分类派发 |
| 同批去重 | `message_manager.py:344-347, 364-371` | `backfill_system_seen` 只覆盖 `_is_unwrapped_system_line`（`533-543`，要求 `kind == PLAIN_CHAT` 且无发送者包裹） |
| 礼物分支 | `message_manager.py:399-411` | `GIFT_RECEIVE` 直接 `chat_logger.critical` → 热力值日志 → `handle_gift_receive`，不进入 `backfill_system_seen` |
| 热力记账 | `message_manager.py:467-489` | 每次 `handle_gift_receive` 都 `record_heat_contribution` 并入队一条感谢消息 |
| 补漏扫描 | `message_manager.py:602-655`（`_scan_missed_history`） | `attribute_values` 中非 anchor、非账本已知的行全部进入 `missed_lines`；注释明确不能按同文本合并（可能是屏幕上的两条真实消息） |

### 2.2 真正的重复来源（根因确认）

`missed_lines` 只是 `list[str]`，本身不带行身份。我沿数据流往回追到快照层：

- `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`（修复前 `271-276`、`328-335`）：
  - 初始化快照与**每次滑动后的快照**都调用 `target_values(page_source)`；
  - 每次都 `attribute_values_list.extend(values)`，即把**该屏全部** `message_content` 文本追加到同一个列表。
- 滚动一屏时，上一屏下半部分仍在新屏中可见，这些**同一物理行**被再次追加；扫描结果因此出现重复行。
- `message_manager` 不能靠同文本去重补救：`#586` 只对「无发送者包裹的 PLAIN_CHAT 系统公告」做了同批去重，而带包裹用户发言与 `GIFT_RECEIVE` 都刻意不按文本合并——屏幕上可能有两条相同内容的真实消息（用户真的连发两次礼物）。
- 因此 `GIFT_RECEIVE` 绕过同批去重只是**暴露面**；修 `message_manager` 的文本去重会误杀真实连发，必须回到仍持有「物理行顺序」的快照层去掉**同一物理行的重读**。

### 2.3 复现（先写的失败测试）

新增 `tests/test_backfill_gift_receive_dedup.py`，用真实 `GestureHandler.scroll_container_until_element` + 假 `page_source` 快照序列驱动 `MessageManager.process_missed_messages`。修复前：

```text
tests/test_backfill_gift_receive_dedup.py
- test_overlapping_snapshot_gift_announcement_is_dispatched_once  失败：heat=33332，期望 16666
- test_two_identical_gift_announcements_on_one_screen_are_both_dispatched 失败：heat=66664，期望 33332
- test_mixed_batch_keeps_genuine_pair_and_drops_overlap_reread    失败：heat=53330，期望 43331
- test_new_message_arriving_mid_scan_does_not_duplicate_overlap   失败：heat=33332，期望 16666
4 failed, 1 passed
```

---

## 3. 去重判据：如何区分「扫描重读」与「真连发」（评审重点）

判据放在快照层，依据的是**物理行的连续顺序重叠**，不是文本全局集合：

1. **同一物理行跨快照**：一次滚动扫描里，相邻两屏可见行都保持布局顺序；上一屏仍留在下一屏的部分一定是上一屏的一段**连续行**，并且在新屏里连续出现。
   - `direction in ("down", "right")`（内容向下/右拖动，新行从头部滚入）：保留下来的是上一屏的**前缀** `previous[:k]`；在下一屏里找到这段连续块后，只把块外的新滚入行追加进扫描结果（块可能在中间，因此扫描途中底部新到的实时消息仍会保留）。
   - `direction in ("up", "left")`（新行从尾部滚入）：保留下来的是上一屏的**后缀** `previous[-k:]`，同理从下一屏中删掉该连续块，只留块外新行。
2. **同一屏里的真连发**：用户真的连发两次同一礼物时，屏幕上同时存在两条相同文本的物理行——它们在**同一快照**里是两个独立元素，`_rows_new_in_snapshot` 只在「上一屏 ∩ 当前屏」之间剔除重叠，从不合并单屏内的重复行；两行都会进入 `missed_lines`、各记一次热力值、各入队一次感谢。
3. **跨批 / 跨轮次**：去重用的 `previous_snapshot_values` 是 `scroll_container_until_element` 调用内的局部状态，调用结束即丢弃；不会给 `message_manager` 增加任何跨批文本集合，也不改原有 `_backfilled` 账本语义。同文本礼物在另一批补漏里仍会被正常处理。
4. **方向由实际扫动方向决定**：反向兜底扫使用当前 `sweep_direction`；`_scan_missed_history` 使用 `bidirectional=False`，只单向扫。
5. **为什么可靠地覆盖 #589**：同一 `chat_backfill` 会话里同文本礼物公告被 dispatch 两次，必然意味着同一物理行被相邻快照重复收集，或屏幕上真的有两行相同公告。前者现在由快照重叠剔除；后者按需求必须保留。此判据不依赖时间窗，也不是同批文本去重。

---

## 4. 改动清单（diff 摘要）

### 4.1 生产代码

- `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`
  - 新增 `GestureHandler._rows_new_in_snapshot(previous, current, direction)`（`:154-170`）：在相邻快照间按方向定位保留段的连续块，返回当前屏里真正新滚入的行；单屏内相同文本不去重。
  - `scroll_container_until_element` 内新增局部 `append_snapshot(values, scan_direction)`（`:234-240`），记录上一快照并只追加新行；初始快照 `:304` 与每次滑动后的 `find_target_element`（`:357-387`）都走它。
  - `find_target_element` 增加 `scan_direction` 参数，滑动循环传入当前 `sweep_direction`。
  - 返回三元组 `(key, element, attribute_values)` 的签名与 `_reversed_if_needed` 最终顺序逻辑未变；其它调用方均忽略第三个返回值。
- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`
  - 仅更新 `_scan_missed_history` 的说明注释（`:646-648`），指向快照层已剔除同一物理行的重读；逻辑零改动。

### 4.2 测试

- 新增 `tests/test_backfill_gift_receive_dedup.py`（5 用例）：
  1. 相邻重叠快照中的同一礼物公告 → 热力值只记一次、`chat_logger.critical` 一次、感谢消息一条；
  2. 同一屏两行相同礼物公告（真连发）→ 热力值记两次、感谢两条；
  3. 混合批（重扫重复 + 屏幕真实两行）→ 重扫项只处理一次、真实两行各一次；
  4. 扫描途中底部新增实时消息 → 重叠区不重复且新消息不丢；
  5. 跨批（两次独立 `dispatch_intake`）同文本礼物 → 两次都处理，无全局文本去重。

### 4.3 文档

- `docs/patrol/run36-fix-report.md`（本报告）。
- 未改动 `docs/patrol/run36-health-report.md`、`run36-patrol-report.md`（已在 base `645d3fa` 中）。

### 4.4 回归测试结果

新增用例（修复前先红，修复后）：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q tests/test_backfill_gift_receive_dedup.py
.....                                                                    [100%]
5 passed in 0.14s
```

直接相关 9 文件（新增文件 + gesture/backfill/gift/intake 相关）：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q \
  tests/test_backfill_gift_receive_dedup.py tests/test_gesture_handler.py \
  tests/test_chat_backfill_dedup.py tests/test_message_content_gift.py \
  tests/test_backfill_anchor_log_level.py tests/test_quoted_message_propagation.py \
  tests/test_runtime_queue_pipeline.py tests/test_ui_component_boundaries.py \
  tests/test_music_adapter_tab_navigation.py
94 passed in 2.43s
```

全量：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q
3262 passed in 298.20s (0:04:58)
```

静态检查（改动文件无 F/E9 级错误）：

```text
$ uvx --python 3.13 --isolated ruff check --select F,E9 \
  src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py \
  tests/test_backfill_gift_receive_dedup.py \
  src/ushareiplay/adapters/inbound/runtime/message_manager.py
All checks passed!
```

---

## 5. 影响面与回滚

### 5.1 影响面

- `scroll_container_until_element` 的第三个返回值（`attribute_values`）在跨多次滑动快照时不再重复包含重叠的物理行；返回值类型、前两项、最终 `_reversed_if_needed` 方向逻辑不变。
- 调用方检查：
  - `message_manager._scan_missed_history`：唯一使用第三返回值的地方，直接受益；同屏真实重复行仍逐条派发，跨轮次去重仍由 `_backfilled` 账本负责。
  - `qq_music_handler` / `qq_music_ui_driver`：仅取第二个返回值（元素），忽略第三项，不受影响。
  - 现有单快照测试断言 `result[2] == ["anchor", "older"]` 不变。
- 无新增日志、无新增配置/开关/兼容层、无 DB schema 改动、无反射 `getattr`、无座位/麦位术语改动；单屏真实重复（热力值/感谢消息）行为保持原语义。

### 5.2 回滚方式

- 单 commit 修复；直接 `git revert <commit>` 即可恢复原行为，无数据迁移或配置回滚。

---

## 6. 遗留项 / 边界

| 项 | 说明 |
|---|---|
| 真机验证 | 本阶段不部署；部署后需在带 `chat_backfill` 的真机日志确认礼物公告同批不再重复 `+heat`，且真连发两次仍各记一次（验收阶段关注 `dispatch_intake:403 - Heat contribution` 同批计数与 `handle_gift_receive` cumulative_heat）。 |
| 跨轮次文本账本 | `MessageManager._backfilled` 仍是 `strip_quoted_segment(content)` 文本键、TTL 600s（run23 既有设计）；本次未改。同一文本礼物若分属**不同补漏轮次**且落在 TTL 内、中间未被实时派发，仍受既有账本策略约束；若需彻底按行 ID 去重，需要真机 `page_source` 确认是否存在稳定消息行 ID 后再升级（沿用 run23 §7.1 未验证项）。 |
| 快照对齐的文本启发式 | 物理行身份目前由快照连续顺序重叠表达（Android `tvContent` 节点未见独立消息 ID）；屏幕上同时存在的相同文本行保持独立，理论上若两个无重叠视口的文本序列恰好完全同形会被误判为重叠，属文本启发式边界，报告如实记录。 |
| 未修项（按巡检/协调者边界） | P2 4 次 Note9 `adbExec` 停机（外部链路、N2 无守护）；`:next` 同批重复观察（待 triage）；N4/O16/O17/O15/P3/seat 10/房间重建自愈等观察项；P4 AC-PROD 未验证。均未改代码。 |

---

## 7. 第 2 轮返工（AC-AMBIG 阻断修复）

第 1 轮提交 `d2ad264` 被黑盒验收判 FAIL，唯一失败项 **AC-AMBIG**（其余 17 pass / 1 deferred）。本轮在同一分支追加修复。

### 7.1 失败现象（验收证据）

`_rows_new_in_snapshot` 在 `current` 上**全位置扫描**最长匹配块，重复结构屏上会命中非边界块，把真实新滚入的行当重叠删掉：

```text
FAIL|AMBIG_UP_repeated_suffix_non_boundary_must_not_delete_real_rows
     observed=['A', 'B', 'C', 'C']            expected=['A', 'B', 'C', 'A', 'B', 'C']
FAIL|AMBIG_UP_2_repeated_structure_must_not_delete_real_rows
     observed=['A', 'B', 'C', 'D', 'D', 'D']  expected=['A', 'B', 'C', 'D', 'D', 'B', 'C', 'D']
FAIL|AMBIG_DOWN_non_boundary_prefix_match_must_not_delete_real_rows
     observed=['A', 'X', 'D', 'C', 'B', 'A']  expected=['X', 'B', 'A', 'D', 'C', 'B', 'A']
```

端到端（`MessageManager.process_missed_messages`，`direction=down`）因此丢失真实新滚入的礼物行：上一屏 `[A=+16666, B=+9999, C, D]`，当前屏 `[A, B, ANCHOR, A]`，期望热力值 `53330`，实际 `43331`（少记新滚入的 `+9999`）。这是用户可见的漏消息/少记热力值。

### 7.2 根因（文件:行）

`src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:154-182`（`_rows_new_in_snapshot`）：第 1 轮用 `for start in range(len(current) - size + 1)` 在 `current` 任意位置寻找 `previous` 的头段/尾段；滚动几何上重叠段**只在边界**，全位置匹配在重复结构屏上选中了中间同形块。

### 7.3 修正方式（边界语义）

边界语义按实际扫动方向与快照序列核定（与验收探针期望一致）：

- `up` / `left`：新行从尾部滚入，上一屏尾段保留在当前屏头部 → 只检查 `current[:k] == previous[-k:]`，命中则丢掉当前屏头部的 `k` 行（`current[k:]`）。
- `down` / `right`：新行从头部滚入，上一屏头段保留在当前屏尾部 → 只检查 `current[-k:] == previous[:k]`，命中则丢掉当前屏尾部的 `k` 行（`current[:-k]`）。
- `_reversed_if_needed` 的最终顺序逻辑不变。

**与验收最小建议的偏差（以代码事实为准）**：严格「只查边界」会打破第 1 轮已有的「扫描途中底部到达新消息」场景（`tests/test_backfill_gift_receive_dedup.py` 里第 1 轮第 4 条，以及验收自己的 `run36_pipeline_probe.py::test_pipeline_new_live_message_mid_scan`）。该场景为 `direction=down`：上一屏 `[GIFT, Carol]`，扫描途中底部追加实时消息、头部滚入旧行后当前屏 `[ANCHOR, GIFT, Carol, live]`；上一屏被挤到中间、两端都不在边界，严格边界匹配无命中而返回整屏，导致 `GIFT` 重复派发（`heat=33332`，期望 `16666`）。因此保留一个**仅限 `down`/`right`、且仅在边界匹配全部落空后**的兜底：在 `current` 内查找 `previous` 的头段，命中则只保留块外新行。验收的 3 条 `AMBIG_*` 用例都真实存在边界重叠（`[C]` / `[D]` / `[A]`），边界检查先命中原样返回，不会走到兜底，因此全部通过；`up`/`left` 无兜底。

### 7.4 新增/更新测试（`tests/test_backfill_gift_receive_dedup.py`）

保留第 1 轮 5 条测试未改，新增：

1. `test_boundary_overlap_is_removed_per_direction`（参数化 4 条）：通过公开入口 `scroll_container_until_element` 显式覆盖 `down` / `right` / `up` / `left` 四个方向的重叠剔除与返回顺序。
2. `test_non_boundary_repeated_structure_does_not_drop_real_rows`（参数化 3 条）：验收的 3 个 `AMBIG_*` 用例（重复后缀、重复结构、`down` 前缀歧义）从失败变通过。
3. `test_down_live_message_at_tail_keeps_shifted_overlap_deduped`：`down` 扫描途中底部追加新消息时的兜底去重。
4. `test_pipeline_ambig_down_keeps_real_new_gift_rows`：`MessageManager.process_missed_messages` 端到端覆盖歧义屏，真实新滚入的两行礼物不被误删，热力值恰好 `2*16666 + 2*9999 = 53330`、两条公告各记两次。

### 7.5 测试证据

新增用例（`14 passed`，含第 1 轮 5 条 + 本轮 9 条）：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q tests/test_backfill_gift_receive_dedup.py
..............                                                           [100%]
14 passed in 0.32s
```

验收探针（只读参考、未改验收 worktree）：

```text
run36_snapshot_probe.py      total=10 passed=10 failed=0
run36_qqmusic_scroll_probe.py total=2 passed=2 failed=0
run36_pipeline_probe.py + run36_ambiguity_pipeline_probe.py
  （连同本仓库 5 条既有用例）= 14 passed in 0.36s
```

直接相关 9 文件：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q \
  tests/test_backfill_gift_receive_dedup.py tests/test_gesture_handler.py \
  tests/test_chat_backfill_dedup.py tests/test_message_content_gift.py \
  tests/test_backfill_anchor_log_level.py tests/test_quoted_message_propagation.py \
  tests/test_runtime_queue_pipeline.py tests/test_ui_component_boundaries.py \
  tests/test_music_adapter_tab_navigation.py
103 passed in 2.51s
```

全量：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q
3271 passed in 297.78s (0:04:57)
```

静态检查：

```text
$ uvx --python 3.13 --isolated ruff check --select F,E9 \
  src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py \
  tests/test_backfill_gift_receive_dedup.py \
  src/ushareiplay/adapters/inbound/runtime/message_manager.py
All checks passed!
```

### 7.6 影响面与回滚

- 影响面与第 1 轮相同：仅 `GestureHandler._rows_new_in_snapshot` 的匹配规则从全位置改为边界优先，`scroll_container_until_element` 第三返回值在跨快照时不再重复包含重叠物理行；`up`/`left` 路径无兜底、`down`/`right` 仅在边界无命中时兜底。无新增日志/配置/兼容层/schema 改动。
- 回滚：本轮是相对 `d2ad264` 的独立追加提交，`git revert <本轮 commit>` 即回到第 1 轮行为；需要整体回退则 revert `d2ad264` 与本轮提交。
- 真机验证仍未做（本阶段不部署）。

---

## 8. 第 3 轮返工（AC-FALLBACK-1/2/3 阻断修复）

第 2 轮提交 `745a1b9` 被黑盒验收判 FAIL，新增 3 条兜底路径用例全部失败（总判定 pass 18 / fail 3 / deferred 1）；其余 17 条无回退。本轮在同一分支追加修复。

### 8.1 失败现象（验收证据）

`_rows_new_in_snapshot` 的 `down/right` 屏内兜底存在两个缺陷，导致把真实新滚入的行当旧重叠删掉：

1. 从 `start=0` 升序扫描，取**第一个**匹配，未优先最靠近尾部的匹配。
2. 外层按 `size` 降序扫描，靠头的长匹配（真实新行）压过靠尾的短匹配（真正旧重叠）。

```text
# AC-FALLBACK-1（down 与 right 都失败）
用例: previous=[A,B]，current=[A,B,X,A,B,live]，direction=down
FAIL|FALLBACK1_down_must_not_delete_real_new_head_rows
     observed=['live','B','A','X','B','A']  expected=['live','X','B','A','B','A']
FAIL|FALLBACK1_right_must_not_delete_real_new_head_rows
     observed=['live','B','A','X','B','A']  expected=['live','X','B','A','B','A']

# AC-FALLBACK-2（down 与 right 都失败）
用例: previous=[A,B,C]，current=[A,B,C,X,A,B,C,live]，direction=down
FAIL|FALLBACK2_down_prefer_tailmost_match
     observed=['live','C','B','A','X','C','B','A']  expected=['live','X','C','B','A','C','B','A']
FAIL|FALLBACK2_right_prefer_tailmost_match
     observed=['live','C','B','A','X','C','B','A']  expected=['live','X','C','B','A','C','B','A']

# AC-FALLBACK-3（礼物端到端，direction=down）
用例: 上一屏 [G1=+16666, G2=+9999, G3=+8888, D]；当前屏 [G1,G2,G3,ANCHOR,G1,G2,LIVE]
E AssertionError: heat observed=62218, expected=71106 (critical G1=2 G2=2 G3=1)
```

端到端后果：真实新滚入的 `G3(+8888)` 礼物行被兜底删除，用户可见少记 8888 热力值（#589 同类症状）。

### 8.2 根因（文件:行）

`src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:177-182`（第 2 轮版本 `_rows_new_in_snapshot` 兜底循环）：

```python
for size in range(max_size, 0, -1):
    block = previous[:size]
    for start in range(len(current) - size + 1):
        if current[start:start + size] == block:
            return current[:start] + current[start + size:]
```

`size` 在外层、`start` 在内层且升序：靠头位置的更长匹配（`position 0` 的 `[G1,G2,G3]`）先于靠尾位置的真正旧重叠（`position 4` 的 `[G1,G2]`）命中。

### 8.3 修正方式与边界语义推理

兜底改为**从右向左扫 `start`（优先最靠近尾部），同一 `start` 取最长匹配**：

```python
for start in range(len(current) - 1, -1, -1):
    for size in range(min(max_size, len(current) - start), 0, -1):
        if current[start:start + size] == previous[:size]:
            return current[:start] + current[start + size:]
```

边界语义推理（与第 2 轮方向模型一致）：

- `down` / `right` 滚动时上一屏头段保留在当前屏尾部（`current[-k:] == previous[:k]`）；扫描途中尾部又追加实时消息时，旧重叠被从尾部边界挤开、向靠前位置移动，但仍**是同一段旧内容**，因此真正的旧重叠是 `current` 中最靠近尾部的那处 `previous` 头段匹配。
- 屏内更靠头的同形块是这次滚动新进入视口的行（例如重复公告/连发同文本），不是上一屏残留，不能删。故 `start` 必须降序。
- 同一 `start` 处若多个长度都匹配 `previous[:size]`，取最长 `size` 才能一次剔除完整旧重叠，留下真实新行。
- 该逻辑仅在严格边界匹配全部落空后触发，且仅限 `down`/`right`；`up`/`left` 行为与严格边界匹配路径完全不变。
- 与验收最小建议一致：验收推演的三个探针期望与上述实现逐字吻合，无分歧。

### 8.4 新增测试（`tests/test_backfill_gift_receive_dedup.py`）

第 1、2 轮 14 条测试全部保留未改，新增 5 条（参数化展开后）：

1. `test_fallback_prefers_tailmost_match_over_head_repeat`（参数化 2 场景 × `down`/`right`，共 4 条）：通过公开入口 `scroll_container_until_element` 覆盖 AC-FALLBACK-1（`[A,B]` → `[A,B,X,A,B,live]`）与 AC-FALLBACK-2（`[A,B,C]` → `[A,B,C,X,A,B,C,live]`），校验靠头真实新行保留、靠尾旧重叠被剔除。
2. `test_pipeline_fallback_down_keeps_real_new_gift_rows`：`MessageManager.process_missed_messages` 端到端覆盖 AC-FALLBACK-3：上一屏 `[G1=+16666, G2=+9999, G3=+8888, D]`、当前屏 `[G1,G2,G3,ANCHOR,G1,G2,LIVE]`，断言真实新滚入的 `G3` 未丢、热力值恰好 `2*(16666+9999+8888)=71106`、三条公告各记两次。

### 8.5 测试证据

本轮用例（`19 passed`，含第 1、2 轮 14 条 + 本轮 5 条）：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q tests/test_backfill_gift_receive_dedup.py
...................                                                      [100%]
19 passed in 0.44s
```

验收探针（只读参考、未改验收 worktree）：

```text
run36_fallback_probe.py      total=4  passed=4  failed=0（FALLBACK1/2 × down/right 全 PASS）
run36_snapshot_probe.py      total=10 passed=10 failed=0
run36_qqmusic_scroll_probe.py total=2 passed=2  failed=0
run36_fallback_pipeline_probe.py + run36_pipeline_probe.py + run36_ambiguity_pipeline_probe.py
  = 10 passed in 0.27s
```

直接相关 9 文件：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q \
  tests/test_backfill_gift_receive_dedup.py tests/test_gesture_handler.py \
  tests/test_chat_backfill_dedup.py tests/test_message_content_gift.py \
  tests/test_backfill_anchor_log_level.py tests/test_quoted_message_propagation.py \
  tests/test_runtime_queue_pipeline.py tests/test_ui_component_boundaries.py \
  tests/test_music_adapter_tab_navigation.py
108 passed in 2.60s
```

全量：

```text
$ PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q
3276 passed in 298.23s (0:04:58)
```

静态检查：

```text
$ uvx --python 3.13 --isolated ruff check --select F,E9 \
  src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py \
  tests/test_backfill_gift_receive_dedup.py \
  src/ushareiplay/adapters/inbound/runtime/message_manager.py
All checks passed!
```

### 8.6 影响面与回滚

- 影响面仅限 `GestureHandler._rows_new_in_snapshot` 的 `down`/`right` 兜底匹配顺序：从「按块长优先、靠头优先」改为「尾部位置优先、同位置最长匹配」。严格边界匹配、`up`/`left` 路径、`scroll_container_until_element` 调用方契约均未变；无新增日志/配置/兼容层/schema 改动。
- 回滚：本轮是相对 `745a1b9` 的独立追加提交，`git revert <本轮 commit>` 即回到第 2 轮行为；需要整体回退则按 `d2ad264`、`745a1b9`、本轮提交逆序 revert。
- 真机验证仍未做（本阶段不部署）。

