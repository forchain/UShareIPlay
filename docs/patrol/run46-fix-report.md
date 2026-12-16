# run46 修复报告（Timer 重启积压补发风暴）

- 上游巡检：`docs/patrol/run46-patrol-report.md` §7.1（判定进入修复链）；交接：`/tmp/orca-run46/fix-handoff.md`。
- 分支：`fix/timer-restart-backlog-cascade`；worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run46-fix`。
- 修复提交：`50c1858`（`fix(timer): 重启动跳过过期重复定时器积压`）。
- PR：https://github.com/forchain/UShareIPlay/pull/594 （#594，base=`main`）。
- 关联 issue：无（本轮巡检发现）。

## 1. 缺陷与根因

**现象**：生产 12-16 11:00:10 用户 `/timer stop` → 23:26:02 用户 `timer` 命令重启定时器管理器，23:26:02–23:26:10 共 18 个过期重复定时器被一次性触发入队；11 次 `Playback started` 占满命令队列至 23:34，叠加 23:26:03 单人自动重启派对，房间缺失 505s（23:26:08→23:34:33），并伴随 23:27–23:42 W/E 簇与 1 条 Traceback（23:37:38 `_perform_swipe`）。

**根因**（`src/ushareiplay/modules/timer/use_cases.py`）：

- `TimerUseCases.start()` 只在 `not self._initialized` 的首次启动路径执行 `prepare/_load_timers`；`_load_timers()` 会跳过过期重复定时器，但该路径只跑一次。
- `stop()` 只设置 `_running=False` 并取消 `_task`，保留 `_initialized=True` 与内存中的 `_timers`（其 `next_trigger` 仍是停止前的旧值）。
- 跳过过期重复定时器的 `_skip_expired_repeat_timers()` 仅在 `resume()` 中调用，`start()` 的再次启动路径没有调用。
- 因此 `stop→start` 后 `_timer_loop` 首轮对所有 `current_time >= timer.next_trigger` 的定时器逐个触发，积压一次性补发。

## 2. 复现

先写回归用例（未改生产代码）并运行：

- 用例：`tests/test_timer_pause.py::test_timer_manager_restart_skips_expired_repeat_timers`
- 步骤：`12:00` 创建 `target_time="13:00"`、`repeat=True` 定时器 → `start()`（跑一轮扫描）→ `stop()` → 时钟推进 2h 到 `14:00` → 再次 `start()`（跑一轮扫描）→ `stop()`。
- 修复前结果（红灯）：

```text
$ uv run pytest tests/test_timer_pause.py -q
FAILED tests/test_timer_pause.py::test_timer_manager_restart_skips_expired_repeat_timers
AssertionError: assert [{'content': '/keyword run 专注', 'nickname': 'Timer', 'sleep_exempt': True}] == []
1 failed, 5 passed in 0.26s
```

- 同一场景下 `repeat=False` 的过期一次性定时器仍会触发（`test_timer_manager_restart_still_fires_expired_one_shot`），锁定既有语义不变。

## 3. 修复 diff 摘要

```diff
--- a/src/ushareiplay/modules/timer/use_cases.py
+++ b/src/ushareiplay/modules/timer/use_cases.py
@@ -77,6 +77,7 @@ class TimerUseCases:
             self._initialized = True
             self._logger.info(f"Loaded {len(self._timers)} timers on startup")
 
+        await self._skip_expired_repeat_timers()
         self._running = True
         self._task = asyncio.create_task(self._timer_loop())
         self._logger.info("Timer manager started")
```

- 生产代码仅新增 1 行：`start()` 在启动 `_timer_loop` 前调用既有 `_skip_expired_repeat_timers()`（与 `resume()` 同语义：将 `next_trigger <= now` 的重复定时器重排到 `next_daily_trigger(target_time, now)` 并同步仓储）。
- `tests/test_timer_pause.py` 新增 83 行：`_YieldingClock`（让出事件循环但不推进时间的假时钟）+ 2 条回归用例（重复定时器重启跳过、一次性定时器重启仍触发）。
- 未改动 `resume()` / `reload()` / `_load_timers()` / 一次性定时器语义；未引入兼容层或额外日志。

## 4. 测试结果

```text
$ uv run pytest tests/test_timer_use_cases.py tests/test_timer_pause.py -q
19 passed in 0.44s

$ uv run pytest -q
3283 passed in 288.96s (0:04:48)
```

- ruff（`uvx --python 3.13 --isolated ruff check src/ushareiplay/modules/timer/use_cases.py tests/test_timer_pause.py`）：输出均为本次未改动行的既有告警（`use_cases.py` 的 F841/BLE001/RUF010/S110，`test_timer_pause.py` 既有 import 排序 I001），本次新增行无告警。
- 未访问远端、未修改远端文件、未部署、未合并 PR。

## 5. 残余风险

- 仅修复 `stop→start` 路径；生产需下游 `run46-accept` 部署后验证：下一次 `/timer stop` → 长间隔 → `timer` 启动不再级联补发，且房间重建/事件队列时序恢复。
- 一次性过期定时器在重启后仍会立即触发（沿用既有 `_load_timers` / `resume` 语义），本次未改变。
