# run80-PR 报告

- **分支名**：`fix/timer-resume-honest-state`（从 `main` 的 `f6c96d2` 切出，合规未重命名）
- **PR 编号 / URL**：[#627](https://github.com/forchain/UShareIPlay/pull/627)（状态：OPEN，未合并）
- **PR 标题**：`fix(timer): warn instead of claiming resumed when timer loop is stopped`
- **关联 Issue**：无（本轮 0 个 open issue）
- **CI Run ID / 状态**：`52442062925`（workflow: `CI`, check: `CI/Test (pull_request)`，状态：`queued` / `pending`，[查看运行](https://github.com/forchain/UShareIPlay/actions/runs/52442062925)）

## 账号切换记录

- 远程地址：`https://github.com/forchain/UShareIPlay`（用户名：`forchain`）
- 切换前账号：`OutlierChainer`
- 操作时账号：`forchain`（执行 `git push -u origin fix/timer-resume-honest-state`、`gh pr create`、`gh pr checks`、`gh run list`）
- 操作后切回：`OutlierChainer`（已通过 `gh auth status` 确认恢复为 Active account）

## 提交列表（1 个）

- `41bead7d7bab852436844cb7c76babd3d7ef7781` `fix(timer): warn instead of claiming resumed when timer loop is stopped`
  - `src/ushareiplay/modules/timer/use_cases.py`（+5）
  - `tests/test_timer_pause.py`（+85 / -30）
  - `tests/test_timer_use_cases.py`（+24 / -10）
  - `docs/patrol/run80-fix-report.md`（+52）

## PR 正文全文

```markdown
## Summary

`TimerUseCases.resume()` (`src/ushareiplay/modules/timer/use_cases.py:62-66`) 未检查 `self._running`。定时器被 `stop()` 硬停止（`_running=False`，主循环已取消）后，调用 `resume()` 仍会无条件清除 `_paused`、跳过过期重复定时器，并输出 INFO `Timer manager resumed`，造成「谎报已恢复」的静默空转。

```diff
 async def resume(self) -> None:
+    if not self._running:
+        self._logger.warning(
+            "Timer manager is stopped and was not resumed; run /timer start to restart the timer loop"
+        )
+        return
     self._paused = False
     await self._skip_expired_repeat_timers()
     self._logger.info("Timer manager resumed")
```

### 生产影响

- 2026-12-28 22:51~23:55 控制台恢复触发 `resume()`，因定时循环已停止导致空转。
- 21 个整点播歌未触发。
- `12-28 16:00 radio_16` 观察项因此未验证。

### 改动清单

- `src/ushareiplay/modules/timer/use_cases.py`（+5）：在 `resume()` 开头增加 `if not self._running:` 守卫，输出一次 WARNING 并直接 `return`，**不自动重启定时器**（尊重管理员 `/timer stop` 的人工决策，避免违背用户 2026-12-29 裁定）。未改动 `pause()`、`status_line()` 与 `/timer start`。
- `tests/test_timer_pause.py`：新增 `_RecordingLogger` 与 `test_timer_manager_resume_after_stop_does_not_claim_resumed`；将 2 个既有 pause/resume 用例改为先 `start()`、结束时 `stop()`，覆盖运行中软暂停/恢复路径。
- `tests/test_timer_use_cases.py`：将 1 个既有 pause/resume 用例同样改为先 `start()`、结束时 `stop()`（断言未削弱）。
- `docs/patrol/run80-fix-report.md`：记录根因、复现输出、改动与验证结果。

### 关联报告与 Issue

- 巡检报告：`docs/patrol/run80-patrol-report.md`
- 修复报告：`docs/patrol/run80-fix-report.md`（本 PR 包含）
- 关联 Issue：无（本轮 0 个 open issue）

## Evidence

- **Before:** `uv run pytest tests/test_timer_pause.py -k "resume_after_stop" -v`

```text
tests/test_timer_pause.py::test_timer_manager_resume_after_stop_does_not_claim_resumed FAILED [100%]
...
        assert use_cases.is_running() is False
>       assert not any("Timer manager resumed" in msg for _lvl, msg in logger.records)
E       assert not True
tests/test_timer_pause.py:192: AssertionError
======================= 1 failed, 7 deselected in 0.08s ========================
```

- **After:**
  - `uv run pytest tests/test_timer_pause.py tests/test_timer_use_cases.py -q` → `21 passed in 0.65s`
  - `uv run pytest tests/ -q -k "timer"` → `85 passed, 3330 deselected in 5.14s`

## Merge Danger

**Door:** two-way

仅在 `resume()` 入口增加 5 行早退守卫，回滚成本极低。

**Blast Radius:** minimal

仅影响定时器处于停止状态（`self._running is False`）时的 `resume()` 调用路径；运行中（`self._running is True`）的 pause/resume 语义不变，`status.json` 的 `timers_running` 语义不变；该 WARNING 仅在 `resume()` 被实际调用时输出一次，不在轮询循环内。
```

## 给验收节点的提示

验收重点（AC）：
1. `stop()` 后调用 `resume()` 必须保持 `is_running() == False`（不自动重启）。
2. 必须输出包含 `/timer start` 的 WARNING 日志。
3. 不得输出 `Timer manager resumed` 日志。
4. 不得推进/跳过过期重复定时器的 `next_trigger`。
5. 正常运行时（`start()` 后）的 `pause()` / `resume()` 行为保持不变。
