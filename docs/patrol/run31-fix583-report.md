# run31 修复报告（#583：补漏路径把已派发的系统公告再写一遍）

- 上游巡检：`docs/patrol/run31-patrol-report.md` §0、§5.2（N3 复现，`#581` 段 `dt=0` 重复对 9 组）、§6（N3 条目，line 313）。
- 工作 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run31-fix583`
- 分支：`fix/run31-n3-backfill-duplicate`（从 `origin/main` 开出）
- 基线：`bdaa88c`（`origin/main`，`git fetch` 后确认未再推进）
- 修复提交：`b5eb3a37218ce1dc36e61ded9de809813b440a3f`（`fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583)`）
- PR：<https://github.com/forchain/UShareIPlay/pull/586>（OPEN，base `main`，head `b5eb3a3`；CI `Test` 已触发）
- 方法：先复现（负向对照）→ 最小修复 → T1–T4 回归 → 全量测试。

---

## 1. 结论

- **#583 / N3 已修复**：补漏路径补上与实时路径对称的回声检查，同一条系统公告不再在 `chat.log` 落盘两次。
- 两条重复子路径均覆盖：**竞态**（实时在补漏快照与派发之间的让出窗口里先派发）与**同批重复**（一次补漏扫描含两条相同公告）。
- 带 `souler[...]说：` 包裹的用户发言语义不变：同批两条真实相同发言仍逐条派发。
- 全量测试通过：`3253 passed`（run32 基线 3249 + 新增 4 条）。
- 本轮**未合并、未部署、不碰远端服务**；仅推分支并开 PR。

---

## 2. 现象 → 根因 → 改动 → 验证

### 2.1 现象

`#581` 段 `21:34:16` 的系统公告批（`【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>` 等）在一次 `chat_backfill` 会话内各写两次，`dt≈0~2s`；run31 巡检共记 9 组 `dt=0` 重复对。

### 2.2 根因（修复前 `message_manager.py` 行号）

1. 实时路径有对称回声检查：`:354` `_is_own_or_system_echo` —— 账本已有该键 + `is_own` / 无发送者包裹的 `PLAIN_CHAT` 即跳过。
2. 补漏路径的两个检查都带 `not from_backfill` 前缀：`:347` `_is_backfill_echo`、`:354` `_is_own_or_system_echo`，补漏派发时全部跳过。
3. 补漏自身去重只是**过期快照**：`:598` `known_chats = set(self._backfilled)` → `:599-608` 构造 `missed_lines` → `:610` `await self.dispatch(..., room_owner=await self.resolve_room_owner(), from_backfill=True)`。
4. `:598` 与 `:610` 之间隔着 `:612` 的 `await self.resolve_room_owner()`：实时路径在这段让出窗口里派发的行不在快照里。同一条系统公告因此被实时写一次、补漏再写一次。

### 2.3 改动（最小改动）

`src/ushareiplay/adapters/inbound/runtime/message_manager.py`：

1. `dispatch_intake` 补漏分支新增对称回声检查：
   - `_is_live_dispatched_echo(content)`：账本存在该键且来源是实时（`from_backfill=False`）→ 跳过。检查与 `_record_dispatched` 之间**没有 `await`**，竞态窗口闭合。
   - 同批内重复的「无发送者包裹 `PLAIN_CHAT` 系统公告」只落一次（`backfill_system_seen`），形状与实时路径共用 `_is_unwrapped_system_line`。
2. `_is_own_or_system_echo` 改用 `_is_unwrapped_system_line`，保证实时/补漏两处「系统公告形状」定义唯一。
3. 跨轮次账本语义不变：TTL、容量上限、`strip_quoted_segment` 键、补漏只查账本不查实时窗口 `_known`。
4. 不带兼容层/双轨开关/环境变量回退；未改无关代码；跳过回声不新增日志（与既有回声检查一致，符合日志静默铁律）。

### 2.4 负向对照（修复前复现 → 修复后不再复现）

独立黑盒探针：`docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-backfill-duplicate/probes/test_n3_backfill_duplicate_probe.py`。只使用公开接缝（`MessageManager` 构造、`observe`、`process_missed_messages`、`dispatch_intake`、`MessageQueue`、记录型 chat logger），不 import 实现方测试模块。

修复前（`evidence/pre-fix-probe.txt`）：

```text
FF.                                                                      [100%]
E       AssertionError: [('info', '【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>'),
                         ('info', '【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>')]
E       assert 2 == 1
2 failed, 1 passed in 0.04s
```

- 竞态路径：实时先派发 + 补漏同内容 → 写 2 次（复现）。
- 同批重复路径：一次扫描含两条相同公告 → 写 2 次（复现）。
- 第三条用例（同批两条真实相同用户发言）修复前即为 2 次，作为不回归护栏。

修复后（`evidence/post-fix-probe.txt`）：

```text
...                                                                      [100%]
3 passed in 0.02s
```

单测层面同样成对：新增 T1/T2/T4 在修复前源码上失败（`3 failed, 1 passed`），修复后全部通过。

---

## 3. 测试

`tests/test_chat_backfill_dedup.py` 新增：

| 用例 | 覆盖 |
|---|---|
| T1 `test_live_dispatch_inside_the_backfill_window_is_not_logged_twice` | 竞态：实时已派发 + 补漏同内容 → 只写一次 |
| T2 `test_same_batch_duplicate_system_announcement_is_logged_once` | 同批重复系统公告 → 只写一次 |
| T3 `test_two_identical_wrapped_user_lines_in_one_batch_are_both_dispatched` | 带包裹用户发言同批重复 → 都派发 |
| T4 `test_ledger_key_strips_the_quoted_segment_for_the_echo_check` | 账本键仍按 `strip_quoted_segment` 归一 |

既有语义由原有用例继续守护：跨轮次账本（两轮补漏只一次）、回声（补漏后实时只一次）、TTL/容量淘汰、锚点消失清空账本，以及 `test_chat_reobservation_dedup.py` 的窗口重排回声。

全量（`PYTHONPATH=src .venv/bin/python -m pytest -q`，`evidence/full-pytest.txt`）：

```text
3253 passed in 287.51s (0:04:47)
```

---

## 4. 提交与 PR

```text
b5eb3a37218ce1dc36e61ded9de809813b440a3f fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583)
```

- 分支：`fix/run31-n3-backfill-duplicate`
- PR：<https://github.com/forchain/UShareIPlay/pull/586>
- head SHA：`b5eb3a37218ce1dc36e61ded9de809813b440a3f`
- CI：`Test` 已触发（创建 PR 后为 `pending`；合并由黑盒验收节点放行）。
- 账号：推送时 `gh auth switch -u forchain`，结束切回 `OutlierChainer` 并用 `gh api user` 复核。

本报告按任务要求**只写不提交**，归档由收尾处理。

---

## 5. 风险与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 生产效果 | 【未验证】 | 本轮只做代码修复 + 单测/离线探针；需下一轮 soak 观察 `chat.log` 中系统公告不再出现 `dt≈0` 重复对。 |
| 同批去重边界 | 已按规格限定 | 仅「无发送者包裹 `PLAIN_CHAT` 系统公告」；`USER_ON_MIC` / `USER_RETURN` 等同批重复行为未改变（与实时 `_is_own_or_system_echo` 同形）。 |
| 账本来源语义 | 刻意收紧 | 实时在让出窗口派发的行会被补漏跳过，这是本次闭合竞态的目标语义。 |
| CI 结果 | 待定 | PR 创建后 `Test` 为 `pending`；本地全量已绿。 |
