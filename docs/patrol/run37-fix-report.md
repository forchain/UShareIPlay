# run37 修复报告（issue #592：快照重叠按物理行身份消歧）

- 修复对象：`#592 [BUG] 快照重叠按文本匹配仍可能误删真实新行（AC-RESIDUAL），热力值存在少记风险`
- 工作目录：`/Volumes/Data/orca/workspaces/UShareIPlay/run37-fix`
- 分支：`fix/snapshot-overlap-physical-row-identity`（基于 `07867f4`）
- 修复提交：`834a966`（`834a966100de143e82735ccfd689fc9c13cabbed`）
- 方法：`superpowers:systematic-debugging`（复现 → 根因 → 假设 → 最小修复 → 验证）

## 0. 结论

`#592` 的文本兜底误删路径已移除。`down`/`right` 严格边界未命中时，改为用
`page_source` 节点的 `bounds` 沿扫动方向对齐相邻两屏物理行：只有位置落在实际
滑动位移上且文本一致的当前行才被当作旧重叠剔除；没有 bounds 或位移不可信时
保守保留全部当前行，不再按文本猜重叠。

- `up`/`left` 边界语义、`current[-size:] == previous[:size]` 严格边界路径未改。
- 同屏重复文本、跨批重复文本仍逐条处理，不做全局文本去重。
- 全量测试 `3281 passed`；新增 #592 探针、端到端与几何回归用例全部通过。
- 未做真机验证（本阶段不碰远端）；残余风险见 §4。

## 1. 系统化调试过程

### 1.1 复现（修复前，HEAD `07867f4` / `b86fb0e`）

快照探针（`docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/probes/run36_residual_probe.py`）：

```text
$ uv run --python 3.13 python docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/probes/run36_residual_probe.py
RESIDUAL-SNAP|reproduced=True|observed=['LIVE', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
RESIDUAL_SNAP_REPRODUCED=True
```

端到端（down，`[G1,G2,G3,D]` → `[G4,G5,ANCHOR,G1,G2,G3,LIVE]`）：更新后的
`tests/test_backfill_gift_receive_dedup.py` 在修复前实测失败，`user.heat_value == 38987`，
期望 `74540`（少记 `35553 = G1+G2+G3`），G1/G2/G3 各只计 1 次而不是 2 次。

### 1.2 根因（文件:行）

根因位于 `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py:153-183`
`GestureHandler._rows_new_in_snapshot`（`b86fb0e` 版本）：

- `:172-177` 严格边界匹配（`current[-size:] == previous[:size]` /
  `current[:size] == previous[-size:]`）是正确路径，本次保留。
- `:178-182` 兜底分支：
  `for start in range(len(current)-1, -1, -1)` 再从右向左找
  `current[start:start+size] == previous[:size]`，命中后返回
  `current[:start] + current[start+size:]`。

该分支把「文本内容身份」当作「物理行身份」：它没有稳定行号、节点 id 或滚动位移，
仅凭文本相同就假设「靠尾的同形块 = 上一屏滚入后仍可见的旧行」。当没有真实旧重叠、
而当前屏尾部恰好是重复上一屏头段文本的真实新行时（例如连发相同礼物公告 / 重复
系统文案），严格边界因尾部 `LIVE` 落空，兜底命中尾部 `[A,B,C]`（或端到端的
`[G1,G2,G3]`）并删除，导致真实新行丢失、热力值少记。

纯文本下这与「底部追加实时消息把旧重叠挤离边界」形状不可区分（现有
`test_down_live_message_at_tail_keeps_shifted_overlap_deduped` 与 #592 探针在
纯文本列表上同形），说明仅调整文本启发式无法根治。

### 1.3 模式分析

- 严格边界路径在四方向（`down`/`right`/`up`/`left`）已有回归测试。
- `page_source` 的 Android 节点自带 `bounds="[x1,y1][x2,y2]"`；
  `luck_pack_driver.py:135-187` 已有按 y 坐标位移对齐物理行的先例（它实现自己的
  `_overlap`，不调用本次 helper；grep 确认 `_rows_new_in_snapshot` 的调用方只有
  `gesture_handler` 自身与测试）。
- 本次任务中 `target_values()` 只提取了文本，没有保留节点几何位置，去重层拿不到
  物理行身份。

### 1.4 假设与验证

假设：在严格边界未命中后，若改用 `bounds` 沿扫动方向求相邻两屏的共同位移，并只
剔除位移与本次滑动手势位移一致的当前行；无 bounds 时不做任何文本兜底删除，则
#592 的误删消失，真实旧重叠仍被剔除，`up`/`left` 与严格边界路径不变。

验证顺序：先更新/新增测试并确认修复前红灯（updated dedup test file：`10 failed,
14 passed`，其中端到端实测 38987），再实施最小修复，最后回归：

```text
$ uv run --python 3.13 pytest -q tests/test_backfill_gift_receive_dedup.py
24 passed in 0.43s
```

## 2. 修复实现

改动文件：

- `src/ushareiplay/adapters/outbound/appium/ui/gesture_handler.py`
  - 新增 `_parse_bounds`（`:155`）解析 `[x1,y1][x2,y2]`。
  - 新增 `_kept_row_indices`（`:164`）：保留原严格边界匹配循环与 `up`/`left`
    直接返回逻辑；`down`/`right` 严格边界未命中时，若相邻两屏 rows 与 bounds 对齐
    且无缺失，按轴（`down` → y，`right` → x）计算同文本行的正位移候选，筛掉与
    期望滑动位移偏差超过 `max(4, expected_shift // 5)` 的候选，取匹配行数最多
    （平局取最接近 `expected_shift`）的位移，仅丢弃匹配该位移的当前行；无 bounds /
    位移不可信时直接返回全部当前行。
  - `_rows_new_in_snapshot`（`:236`）保留三参数兼容签名并委托 `_kept_row_indices`，
    更新 docstring 说明物理位移对齐与无 bounds 保守策略。
  - `scroll_container_until_element` 内 `target_values` 同步提取 `bounds`
    （`:359`），`append_snapshot` 维护上一屏 `values + bounds` 并传入当前期望位移；
    `sweep` 每次成功 swipe 后按 `compute_points` 的起止坐标记录 `last_shift`
    （`:499`），不新增日志。
- `tests/test_backfill_gift_receive_dedup.py`

### 2.1 为什么满足 #592 的三条复现条件

1. **`down`/`right` 扫描**：走 `_kept_row_indices` 的 `old_rows_at_head` 分支；
2. **严格边界落空**：不再进入文本兜底循环，改为 bounds 位移对齐；如果快照没有
   bounds（如 run36 探针 XML）直接保守返回全部当前行，不删除；
3. **当前屏靠尾新行文本恰好等于上一屏头段**：只有其几何位置与上一屏对应行相差
   恰好等于本次滑动位移（容差内）才会被判为旧重叠；真实新行位置不符或位移不在
   可信范围时保留。端到端 `[G1,G2,G3,D]` → `[G4,G5,ANCHOR,G1,G2,G3,LIVE]`
   实测热力值 `74540`，G1/G2/G3 各计 2 次（旧屏 1 次 + 当前屏真实新行 1 次），
   G4/G5 各 1 次。

同时保留的真实重叠路径：`current[-size:] == previous[:size]` 严格边界不变；
几何位移路径覆盖底部追加实时消息/位移场景（更新后的 down 用例与 pipeline 用例
验证真实重叠仍被剔除）。

## 3. 测试与实测输出

新增/更新用例（`tests/test_backfill_gift_receive_dedup.py`）：

- 新增 `test_residual_tail_repeat_without_overlap_is_kept`（down/right，纯文本探针
  `previous=[A,B,C]`、`current=[D,E,A,B,C,LIVE]` 保留全部当前行与 `LIVE`）
- 新增 `test_residual_scan_keeps_repeated_tail_rows`（公开入口无 bounds 探针）
- 新增 `test_residual_down_pipeline_counts_repeated_tail_gifts`（down 端到端
  `G1..G5`，断言 `heat_value == 74540`、G1/G2/G3 critical 各 2 次、G4/G5 各 1 次）
- 重写 `test_fallback_prefers_tailmost_match_over_head_repeat` 为
  `test_geometry_prefers_shifted_overlap_over_unshifted_head_repeat`（down/right，
  按 bounds 位移对齐）
- 更新 `test_down_live_message_at_tail_keeps_shifted_overlap_deduped`、
  `test_new_message_arriving_mid_scan_does_not_duplicate_overlap`、
  `test_pipeline_fallback_down_keeps_real_new_gift_rows`，为真实重叠场景补充
  bounds 位移
- 未改动且全绿：`test_boundary_overlap_is_removed_per_direction`（四方向严格边界）、
  `test_non_boundary_repeated_structure_does_not_drop_real_rows`、
  `test_two_identical_gift_announcements_on_one_screen_are_both_dispatched`、
  `test_same_gift_in_a_later_batch_is_processed_again` 等

实际命令与结果：

```text
$ uv run --python 3.13 pytest -q tests/test_backfill_gift_receive_dedup.py
24 passed in 0.43s

$ uv run --python 3.13 pytest -q
3281 passed in 287.83s (0:04:47)
# passed=3281 failed=0 skipped=0

$ uv run --python 3.13 python docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/probes/run36_residual_probe.py
RESIDUAL-SNAP|reproduced=False|observed=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
RESIDUAL_SNAP_REPRODUCED=False
```

把 probe 复制到 `tests/` 临时运行消息链路用例（运行后已删除，不包含在提交中）：

```text
RESIDUAL-PIPE|observed_heat=74540|expected_heat=74540|delta=0|G1=2 G2=2 G3=2 G4=1 G5=1
# 该 probe 文件中 test_residual_snapshot 仍断言修复前的 reproduced=True，故其
# pytest 汇总为 1 failed（探针自身预期反转）1 passed（消息链路用例通过）
```

## 4. 残余风险 / 未验证项

- **未做真机验证**：当前阶段只做本地测试，未在 Android 真机确认 Soul
  `message_content` 节点在滚动前后的 `bounds` 像素位移是否与 `compute_points`
  滑动距离一致（容差 `max(4, shift // 5)`）。若真实 `page_source` 缺失 bounds 或
  位移偏差超容差，会退回保守「保留全部当前行」，可能出现跨屏重复收集（#589 方向），
  而不是误删；需真机礼物/补漏事件验证。
- **同文本同几何位移的固有歧义**：若真实新行文本与上一屏头段相同，且其 bounds 位移
  恰好等于本次滑动位移（同样的文本 + 同样的物理位移），纯靠 bounds 仍无法区分；
  本次没有引入节点 id / index 或跨快照持久行号。
- **严格边界仍是文本匹配**：`current[-size:] == previous[:size]` 路径按任务要求保留；
  理论边界完全相等但无真实重叠的场景仍存在文本误判可能。
- **纯文本快照（无 bounds）不做兜底去重**：接受重复风险换取不误删；仓库测试与
  run36 探针的 XML 无 bounds 时属于该保守路径。
- **影响面**：`luck_pack_driver.py` 未调用本 helper（使用自己的几何 `_overlap`），
  本次未改动；共享 helper 的外部调用目前未发现。
- 报告与修复分支已提交推送，PR 待下一阶段创建；未合并、未部署。
