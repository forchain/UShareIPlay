# run35 黑盒验收报告（#587 `:next` 先发受理确认再执行阻塞入队）

- run id：`run_58dbbe2e1202`；阶段：`run35 验收`；worktree：`run35-accept`（独立 worktree，检出 PR head）。
- 被测对象：PR **#588** `fix(run35): :next 先发受理确认再执行阻塞入队 (#587)`。
  - base：`origin/main` = `9e2b4d1`（`docs: 归档 run34 巡检的健康、复核与验收报告`）。
  - head：`f0016c1b19f6ec7eec03d7b37015f508207b2b74`（`f0016c1`），与 `git ls-remote origin refs/heads/fix/run35-patrol-regressions` 一致。
- CI：唯一 check「Test」= **SUCCESS**（2026-12-14T12:52:32Z）；`mergeStateStatus=CLEAN`、`mergeable=MERGEABLE`。
- 方法：单 worker 黑盒只读验收。本地独立跑全量 pytest / 冒烟 / 自写时序探针；远端仅用 `herdr --machine ushare-play-103 pane list/run/read` 只读观测，**未 ssh / attach / focus / server stop、未重启或改动远端、未投递任何命令、未改远端仓库文件**。
- 参考口径：`docs/patrol/run35-fix-report.md`、协调者验收重点消息、`docs/patrol/run34-accept-report.md` 的分档（【已证实】/【推断】/【未验证】）与 `docs/acceptance/` 既有格式。
- 解释器：worktree 无 `.venv`，沿用主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（CI 为 `uv sync` + `uv run pytest`，Python 3.13）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed**（进程内可验证项全绿；真机端到端时延因本轮不部署而 **deferred**，已在 §5 明确标注，不计作通过） |
| AC 计数 | **pass 8 / fail 0 / deferred 3** |
| #587 针对性 AC | **AC-587-1～5 全部 pass**（自写探针，15/15 断言通过，见 §2） |
| pytest | **3257 passed in 300.86s**（基线 3257，一致） |
| 冒烟（8 文件） | **112 passed in 2.62s**（基线 112，一致） |
| 直接相关 4 文件 | **34 passed in 1.93s** |
| 差分负面扫描 | 改动面**仅 8 文件**；`message_manager.py`（GIFT_RECEIVE）、`config*.yaml` **未触碰**；新增行**无** `getattr` 兜底 / 环境开关 / 双轨兼容 / 静默降级 / `print` / 新增日志 |
| **是否阻断合并** | **不阻断**。未发现范围外改动、日志噪音或断言放松；无可归因的回归。 |

> 一句话：**:next 现在在进入阻塞的 `play_next` 之前就发出「已受理」确认**（自写探针以真实单调时钟证明确认早于执行开始，且在 0.4s 人工阻塞下确认仍在 0ms 后发出），结果消息仍在执行后照常发出；去重、silent、无参语义均通过；全量 3257 / 冒烟 112 与基线一致，差分扫描干净。真机实际时延需部署后复验，本轮 **deferred**。

---

## 1. AC 清单与结果

| AC | 描述 | 方法 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC-REG1 | 全量离线 pytest | `PYTHONPATH=src <venv>/python -m pytest -q` | 3257 passed | **3257 passed in 300.86s** | **pass** |
| AC-REG2 | 8 文件冒烟面 | 既有 8 个冒烟文件（见 §3） | 112 passed | **112 passed in 2.62s** | **pass** |
| AC-587-1 | 受理确认 **早于** `play_next.execute` 开始 | 自写探针：真实 `time.monotonic()` + 0.4s 阻塞 fake driver | 确认时间戳 < play_next 开始时间戳，且间隔 < 100ms | `ack=0.0000s`、`play_next_start` 紧随，间隙 **0.0ms**；播放阻塞实测 0.410s | **pass** |
| AC-587-2 | 同一 `message_info` 重试时确认只发一次 | 探针：同一 `MessageInfo` 调 `do_process` 两次 | screen 计数 = 1，`play_next` 调用 = 2 | screen=1、play_next=2 | **pass** |
| AC-587-2b | 不同消息不被过度去重 | 探针：两条不同消息各一次 | screen 计数 = 2 | screen=2 | **pass** |
| AC-587-3 | silent 语义 | 探针：`MessageInfo(silent=True)` | 确认 `silent=True` | `silent=True` | **pass** |
| AC-587-3b | 无参 `:next` 语义 | 探针：空参数 | 确认含「下一首」且 `@昵称` | `正在切到下一首 @Tate` | **pass** |
| AC-587-4 | 结果消息仍在执行后照常发出、顺序不变 | 探针走真实 `CommandManager.execute_command_messages` 全链路 | 事件序 `echo → ack → play_next → result`，result 时间 > play_next 结束 | `['screen','screen','play_next_start','play_next_end','notify']`；notify 晚于 play_next_end；notify=1 | **pass** |
| AC-587-5 | 残余风险独立复核：确认不再被 ~20s `play_next` 阻塞，仅受既有 `ui_lock` 串行化 | 结构阅读 + 探针（ui_session 空实现下确认 0ms 发出） | 确认绝不晚于 `play_next` | 确认在 `do_process` 内、`play_next.execute` **之前**同步发出；`ui_lock` 为共享 `asyncio.Lock`（`core/ui_session_lease.py:89`），属既有串行化 | **pass** |
| AC-DIFF | 差分负面扫描 | `git diff 9e2b4d1..f0016c1` + grep | 无范围外改动/日志噪音/兼容层 | 见 §4 | **pass** |
| AC-CI | PR CI | `gh pr view 588` | Test SUCCESS、CLEAN | SUCCESS、CLEAN、MERGEABLE | **pass** |
| AC-REMOTE | 远端只读观测 | `herdr ... pane list/run/read` | 远端仍 `#586`、服务在跑 | HEAD `540da846`、`#586`；三件套 16:34:58 起、uptime ~4h20m、Appium 在跑 | **pass** |
| AC-E2E | 真机 #587 端到端时延 | 需部署后真实房间命中 | 实际「确认」时延 | **未验证**：远端仍 `#586`，本轮不部署 | **deferred** |
| AC-PROD/P4 | 拒绝窗口不重试/不打 W | 需真实拒绝窗口 | — | 本轮无场景命中 | **deferred** |
| AC-SOAK | #584/#585 soak a/b | 需真实 `/skip`/取消窗口 | — | 本轮无场景命中 | **deferred** |

---

## 2. #587 针对性证据（自写探针，独立于开发者单测）

探针：`/tmp/run35_accept/probe_587.py`（输出 `/tmp/run35_accept/probe_587_output.txt`），**不用**开发者的 `tests/test_next_command_acknowledgement.py`。关键点：用**真实 `time.monotonic()` 时间戳**和 **0.4s 人工阻塞的 fake `next_driver`**（模拟 Appium ~20s 入队，不浪费墙钟），逐条断言**发送时刻**而非仅「最终有回执」。

```text
PASS A1 exactly one screen(ack) count=1
PASS A1 ack emitted before play_next_start ack=0.0000s pstart=0.0000s
PASS A1 ack->play_next gap is small (<100ms, i.e. not blocked) gap=0.0ms
PASS A1 ack names query + @nick 正在添加 No, No, No, Pt. 1 到待播列表 @Tate
PASS A1 ack not silent by default silent=False
PASS A1 playback did block ~0.40s block=0.41007058322429657
PASS A2 retry same message_info -> ack once screens=1
PASS A2 both attempts still execute play_next
PASS A2b two distinct messages -> two acks (no over-dedup)
PASS A3 silent message -> silent ack silent=True
PASS A3b no query -> '下一首' ack 正在切到下一首 @Tate
FULL-PATH event order: ['screen', 'screen', 'play_next_start', 'play_next_end', 'notify']
PASS A4 full path: generic echo then ack both before playback screens=2
PASS A4 result(notify) emitted AFTER playback completes notify_t=...
PASS A4 exactly one result notify notify=1
PASS A4 acknowledgement text present on full path [20:55:06] next ... @Console; 正在添加 海阔天空 到待播列表 @Console
=== SUMMARY ===  total=15 passed=15 failed=0
```

**时序结论（AC-587-1 / 5）**：确认消息与 `play_next` 开始之间实测 **0.0ms**，说明确认**不会**被 `play_next` 的阻塞吞掉；0.4s 人工阻塞全部落在确认**之后**。全链路事件序为「泛化回声 → 受理确认 →（阻塞）执行 → 结果」，确认严格位于执行之前，结果严格位于执行之后。

**AC-587-5 独立复核（结构层）**：
- 受理确认在 `NextCommand.do_process` 内、`return self.controller.play_next.execute(...)` **之前**同步调用 `message_dispatch.send_screen_message`（`send_screen_message` 直接 `handler.send_message`，同步发送，见 `message_dispatch.py:59`）。
- `do_process` 运行在 `DispatchCommand.execute` 的 `async with self._runtime.ui_session("command:next")` 内（`command/use_cases.py:245`）；`ui_session` 取共享 `asyncio.Lock`（`core/ui_session_lease.py:89`）。
- 因此确认的**唯一等待**是既有 `ui_lock`（与 chat_backfill / 在途命令串行），**绝非**本条命令自身 ~20s 的 Appium 入队。与修复 agent 自述一致；属既有架构特性，非本轮引入。

---

## 3. 测试数字

| 集合 | 命令 | 结果 |
|---|---|---|
| 全量 | `pytest -q`（全仓库） | **3257 passed in 300.86s**，`EXIT=0`（基线 3257） |
| 冒烟 8 文件 | 见下 | **112 passed in 2.62s**，`EXIT=0`（基线 112） |
| 直接相关 4 文件 | `test_next_command_acknowledgement.py` / `test_next_queue.py` / `test_playback_muting_integration.py` / `test_timer_batch_guard.py` | **34 passed in 1.93s** |
| 自写探针 | `probe_587.py` | **15/15 断言 pass** |

冒烟 8 文件（沿用 run30 TEST-REG2 集合）：`test_exit_command_migration.py`、`test_party_manager_invite_room.py`、`test_room_admin_use_case.py`、`test_command_prefix_routing_characterization.py`、`test_playback_use_cases.py`、`test_playlist_parser.py`、`test_qq_music_playlist_info.py`、`test_config_loader.py`。

证据文件：`/tmp/run35_accept_pytest.log`、`/tmp/run35_accept_smoke.log`、`/tmp/run35_accept/probe_587_output.txt`。

---

## 4. 差分负面扫描（`git diff 9e2b4d1..f0016c1`）

**改动面（恰 8 文件，+764/−1）**：

| 文件 | 性质 | 判定 |
|---|---|---|
| `src/ushareiplay/adapters/inbound/chat/next.py` | +12：`do_process` 进阻塞前发确认；`_acknowledged_message` 身份去重 | 目标改动，最小 |
| `tests/test_next_command_acknowledgement.py` | 新增 4 例 | 回归覆盖，合理 |
| `tests/test_next_queue.py` | 3 处 +`message_dispatch=MagicMock()` | 仅补命令新增的出口 fixture，**未改断言** |
| `tests/test_playback_muting_integration.py` | +`message_dispatch=_Recorder`；期望由 `["screen","queue","notify"]` → `["screen","screen","queue","notify"]` | **更严格**（多断言一条确认），非放松 |
| `tests/test_timer_batch_guard.py` | +`controller.message_dispatch = dispatch` | 仅接线，使真实 `NextCommand` 走生产出口，**未改断言** |
| `docs/patrol/run35-{fix,health,patrol}-report.md` | 报告随分支归档 | 文档，非代码 |

**逐项确认**：

- **范围外未触碰**：`src/ushareiplay/adapters/inbound/runtime/message_manager.py`（GIFT_RECEIVE 同批去重）**不在 diff**；`sed` 复核 `message_manager.py:399` GIFT_RECEIVE 分支原样在位（含既有 `getattr(result,"heat_value",0)`，为历史代码，非本轮引入）。N4 / O16 / O17 / O15 / O18 / seat10 / P1–P3 均无改动。
- **无新增周期性日志**：`src/` 新增行不含任何 `logger.*` / `logging.*` / `print`；新增可见输出是**每条命令事件驱动**的一条受理确认（`send_screen_message`），符合 AGENTS.md 日志静默铁律。
- **无兼容层**：新增行 grep `getattr|os.environ|DEBUG|FEATURE_|FLAG|fallback|compat|print(` = **NONE**；未引入双轨兼容 / 静默降级 / 环境开关。
- **无相邻格式化/重构**：源码改动仅 `next.py` 的 12 行；`config*.yaml` 未改。
- **断言未放松**：3 个被调整测试文件均为 fixture/接线补充或更严格期望（见上表）。

---

## 5. 未验证 / Deferred 清单与补验建议

| 项 | 分档 | 说明与补验 |
|---|---|---|
| 真机 #587 端到端时延 | **deferred / 未验证** | 远端仍运行 `#586`（`540da846`），本轮按交付边界**不部署**。补验：PR 合并 + 部署后，在真实房间投递静默前缀 `/next <歌名>`（**不要用 `:`，勿扰真实用户**），以 `UShareIPlay.log` 的 `send_message` / `message.dispatch.screen` 时刻对比 `command:next` 进入与 `play_next` 返回时刻，断言「确认」的发送时刻早于 `play_next` 返回，且不再出现 ~20-30s 后才见回执。 |
| AC-PROD / P4（拒绝窗口不重试/不打 W） | **deferred** | 需「普通用户持歌单 + 整点 playlist」真实拒绝窗口，本轮无命中；不能伪造。 |
| #584/#585 soak a/b（`/skip` 时延、取消/让位不落库） | **deferred** | 需真实人工操作员与长流程竞争窗口，本轮无命中。 |
| 远端状态 | 只读观测 | HEAD `540da846`（`#586`）；三件套起于 `2026-12-14 16:34:58`、uptime ~4h20m；Appium `1788015/1788018` 在跑；`git status` 仅历史遗留 `M appium.sh` + `?? 260` + `?? 300`。未部署本轮修复。 |
| 受理确认仍受 `ui_lock` 串行化 | **残留风险（既有，非本轮）** | 确认在 `ui_session("command:next")` 内发出，会排在 chat_backfill / 在途命令之后（历史约 8-9s），但**永不晚于** `play_next`；彻底消除需把确认提到门禁/会话边界之前，超出本轮最小改动。 |
| `$next`（私聊回复）确认走公屏 | **残留风险（沿用现状）** | 与既有泛化回声一致：回声公开、结果按 `private_reply` 走私聊；本轮未改变该策略。 |

---

## 6. 结论与建议

1. **#587 修复行为正确【已证实】**：以真实时钟探针证明受理确认在阻塞执行**之前**发出（间隙 0.0ms），不受 ~20s 入队阻塞；去重（同一消息一次）、silent、无参语义、结果后置顺序全部通过。
2. **回归面干净【已证实】**：全量 3257 passed、冒烟 112 passed、直接相关 34 passed，均与基线一致；差分扫描仅 8 文件、无范围外改动、无日志噪音、无兼容层、断言未放松。
3. **总判定 passed，不阻断合并**：进程内可验证的 AC 全绿；真机时延、P4、#584/#585 soak 因需部署/真实窗口而 **deferred**，已给出补验路径，**不冒充通过**。
4. **建议**：PR #588 可进入合并；合并并部署后按 §5 第一行补验真机「确认→执行」时序，并观察是否出现新的周期性 W/E 日志。
