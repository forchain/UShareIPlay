# run32 修复报告（P4：整点 playlist 被守护拒绝后仍重试并打 W）

- 上游巡检：`task_916a61ca8d3b` / `ctx_de7754116a89`，报告见 `run32-patrol-report.md` §4.4、§8.2。
- 工作 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run32-fix`
- 分支：`fix/run32-playlist-reject-no-retry`
- 基线：`6fe4c3a`（origin/main）
- 修复提交：`bc201226649c91cf5fe0ff74aa1fba2c0443b325`（`fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING`）
- 方法：按 `/systematic-debugging` 四阶段执行（根因 → 模式 → 假设验证 → 实现与回归）。

---

## 1. 结论

- 上游判定需修复的 **P4 已修复**：歌单守护的**策略拒绝**不再被通用重试逻辑当作瞬时失败，不再产生 `retrying (1/1)` 与 WARNING；守护规则本身未改。
- 其余问题按上游 §8.3「明确不修」清单**未动**。
- 全量测试通过：`3249 passed`（run30 基线 3248 + 新增 1 条回归用例）。
- 本轮**未合并、未开 PR、未部署、未关 issue**；仅提交并推送修复分支。

---

## 2. P4 详细：现象 → 根因 → 改动 → 验证

### 2.1 现象（上游已证实，直接引用）

`#584` 段 `03:00:01 / 04:00:05 / 05:00:04` 连续三个整点：

```text
03:00:01 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=Macaron 正在播放歌单，请等待
03:00:01 [W]execute:259 - Command 'playlist' failed on first attempt (Macaron 正在播放歌单，请等待), retrying (1/1)...
03:00:02 [I]execute:344 - Playback rejected by song protection: mode=playlist, requester=Timer, reason=Macaron 正在播放歌单，请等待
03:00:02 [I]send_screen_message:63 - Silent command suppressed screen message: Failed to play playlist, because Macaron 正在播放歌单，请等待
```

每次整点：2 次守护判定 + 1 条 WARNING + 1 次无效重试；当前播放者是普通用户时每小时重复、不自愈。

### 2.2 根因（到具体代码位置）

1. `src/ushareiplay/modules/playback/use_cases.py:348-351`
   `PlaySong.execute()` 命中 `PlaylistGuard` 时返回 `PlaybackResult(status=PlaybackStatus.REJECTED, ...)`，这是**确定性的策略拒绝**，不是瞬时失败。
2. `src/ushareiplay/modules/playback/domain.py:198-201`（修复前）
   `PlaybackResult.as_response()` 对一切非 `STARTED` 只返回 `{"error": self.error}`，**丢弃了 `REJECTED` 状态**，命令层无法区分「策略拒绝」与「瞬时失败」。
3. `src/ushareiplay/modules/command/use_cases.py:257`（修复前）
   `DispatchCommand.execute()` 只要结果含 `error` 且命令配置 `retry: true` 就重试并打 WARNING。`config.yaml` 的 `playlist` 配了 `retry: true`（`:553`）。
4. #584 已为「operator 让位」建立同类短路 `is_operator_deferred(result)`，但**漏了拒绝分支**，于是整点 Timer 的 `:playlist` 被拒绝后仍进入通用重试。

复现证据（修复前，新用例直接走到该路径）：

```text
>       assert command.calls == [()]
E       assert [(), ()] == [()]
E         Left contains one more item: ()
WARNING  DispatchCommand:use_cases.py:259 Command 'playlist' failed on first attempt (Alice 正在播放歌单，请等待), retrying (1/1)...
```

### 2.3 改动（最小改动，两种机制对称）

- `src/ushareiplay/modules/playback/domain.py`
  `PlaybackResult.as_response()` 对 `REJECTED` 返回 `{"error": ..., "rejected": True}`；`FAILED` 仍为 `{"error": ...}`（保持瞬时失败可重试）。
- `src/ushareiplay/modules/command/use_cases.py`
  重试条件增加 `and not result.get("rejected")`；命中时沿用既有 `error_template` 回复（用户侧消息仍由命令自身的 `silent` 抑制），不新增日志以避免与 `PlaySong` 已有的 INFO（`use_cases.py:344`）重复。

不改 `PlaylistGuard.check_protection`、不改 `config.yaml` 的 `retry` 语义、不引入双轨兼容或静默降级。

配套测试：
- 新增 `tests/test_command_dispatch_use_case.py::test_rejected_playback_result_is_not_retried`：用真实 `PlaybackResult(REJECTED).as_response()` 走 `DispatchCommand`，断言只执行 1 次、无 0.5s sleep、无 `command.retry` 事件、无 WARNING。
- 更新 12 处既有断言，把拒绝响应的预期形状加上 `"rejected": True`（意图不变）：`test_playback_domain.py`、`test_music_playback_engine.py`、`test_favorites_radar_commands.py`、`test_singer_command.py`、`test_album_command_migration.py`、`test_playlist_command_migration.py`、`test_playlist_guardian.py`。
- 在 `test_playback_result_as_response_contract` 增加 `FAILED` 不带 `rejected` 的反向断言。

### 2.4 验证证据

修复前（红，证明复现）：

```text
$ uv run pytest tests/test_command_dispatch_use_case.py::test_rejected_playback_result_is_not_retried -q
1 failed in 0.06s
# assert [(), ()] == [()]；并捕获到 WARNING retrying (1/1)
```

修复后（绿）：

```text
$ uv run pytest tests/test_command_dispatch_use_case.py::test_rejected_playback_result_is_not_retried \
    tests/test_playback_domain.py::test_playback_result_as_response_contract -q
2 passed in 0.05s
```

相关套件：

```text
$ uv run pytest tests/test_playback_domain.py tests/test_music_playback_engine.py \
    tests/test_favorites_radar_commands.py tests/test_singer_command.py \
    tests/test_album_command_migration.py tests/test_playlist_command_migration.py \
    tests/test_playlist_guardian.py tests/test_command_dispatch_use_case.py \
    tests/test_command_manager_retry.py -q
130 passed in 3.59s
```

全量：

```text
$ uv run pytest -q
3249 passed in 288.16s (0:04:48)
```

---

## 3. 未修 / 不越界（沿用上游 §8.3）

| 项 | 处理 | 理由 |
|---|---|---|
| P1 座位面板/重扫死循环 | 未动 | A/B/B′ 均无旧 E 签名，旧死循环已移出窗口 |
| P2 Appium/设备链路丢失（含 35× 重试） | 未动 | 外部设备/adb/Tailscale 触发；#584 段未复发 |
| P3 在线人数不一致 | 未动 | 仅 D 级，W=0 |
| run24 `room_name_in_dialog` / `play_mode_key drift` | 未动 | 仅 D / 单次事件 |
| #576 / #577 | 未动 | 0 次 |
| O8 / O11–O14 | 未动 | 单次、事件驱动、自愈 |
| O15 重试无退避 | 未动 | 有界、随退出终止 |
| N1 | 未动 | 已修且生产正向 |
| N2 两段停机 / 无守护 | 未动代码 | 运维层 systemd/supervisor 范畴 |
| N3 / #583 | 未动 | 机制未定论，另由 issue 跟踪 |
| `skip`/`pause`/`next` 的守护拒绝 | 未改 | 它们直接返回 `guard_error` 字典、不经 `as_response()`；现有触发点（`post_party_create` 的 `:skip`）为事件驱动、非周期，无 P4 同款周期性 W。属同一类隐患但不在本轮 P4 证据范围内，未扩大改动 |

---

## 4. 未验证 / 遗留

| 项 | 分档 | 说明 |
|---|---|---|
| P4 修复的**生产效果** | 【未验证】 | 本轮只做代码修复+单测；需下一轮 soak 观察「整点不再产生 `retrying` W、命令仍被守护拒绝」。 |
| `skip`/`pause` 若被周期性拒绝 | 【推断：当前无周期性触发】 | 代码路径仍会把其 `guard_error` 当瞬时失败重试一次；如需统一，应另立条目并提供周期性证据。 |
| #584 soak 真机时延 / 取消让位后不落库 | 【未验证】 | 沿用上游证据缺口，本轮不涉及。 |

---

## 5. 提交

```text
bc201226649c91cf5fe0ff74aa1fba2c0443b325 fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING
```

（本报告单独提交，见同分支后续 docs 提交。）
