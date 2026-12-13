# run30 黑盒验收报告（PR #584 · #582 控制台命令优先级与步骤级让出）

- 验收 run id：`run30-blackbox-acceptance-584`；task：`task_6ea1034dc820`；dispatch：`ctx_872f98cb64aa`。
- PR：`forchain/UShareIPlay#584`，head `a8e88f03a1d75472f1603bb6c8af8d57550a59ad`，base `origin/main` = `149e1f4ff09a73f9736bb83b646e66fa94393045`；分支 `fix/run30-console-command-priority`（2 commits）。
- 验收 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run30-fix`（独立检出 PR head，未改 `src/`）。
- 时间基准：`2026-12-13 22:53:22 CST`（UTC+08:00）。
- 方法：自写黑盒探针（`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/probes/run30_blackbox_probe.py`），只经运行时对外可观测接缝观察；**不 import 开发者测试模块**；开发者的 74 个新增/扩展用例只作为回归面，不作为独立验收证据。同一探针在 pre-fix `149e1f4` 源码上做负向对照。
- 完整 skill 产物：`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/`（contract / precondition / checklist / execution / evidence / probes）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **PASS（离线黑盒验收）** |
| AC 计数 | **passed 13 / failed 0 / deferred 1**（AC-PROD 部署后真机 24h） |
| 独立探针 @ fix | **8/8 PASS** |
| 独立探针 @ pre-fix | **原症状复现**：A1 批次跑完两事件、输入滞留；A3/A4/A6 FAIL；A5/A7 API 缺失 SKIP |
| 全量 pytest | **3237 passed**，0 failed，287.35s，exit 0 |
| 8 文件冒烟 | **112 passed**，2.10s |
| 差分负面扫描 | 仅 7 个 src + 5 个 tests；新增日志均为行为触发；无 print/pdb、无双轨/降级/新开关、无术语误用 |
| PR CI | `Test` = SUCCESS，`mergeStateStatus` = CLEAN |
| 是否允许下游 squash 合并并部署 | **允许**（见 §5） |

> 说明：原症状的真实触发需要「已部署 + 真机 Appium 长事件批次 + 操作员实时 `/skip`」，离线不可完整复刻。本轮以**机制级复现 + 同探针负向对照**证明修复真实生效；生产 24h 绝对时延记为 deferred，由部署任务复核。结论置信度：调度结构 **高**；生产绝对时延 **待部署实测**。

---

## 1. AC 清单与结果

| AC | 能力 | 方法 | 实测 | 结论 |
|---|---|---|---|---|
| AC-A1 | 事件批次在控制台输入到达时于事件边界让出并路由 | 自写 EventManager + 两个事件模块；事件 1 中放入 `/skip` | `executed=['chat_messages'] triggered=1 input_pending=False queued=['/skip']` | **pass** |
| AC-A2 | 输入只路由不执行、不丢不重 | 自写 RuntimeInputPipeline | `routed=1 queued=['/skip'] second_route=0 pending=False`；公屏 1 条 | **pass** |
| AC-A3 | operator 来源优先、同来源 FIFO | 自写 recording CommandManager | 跨来源 `/skip,/info,:timer batch,:screen reply`；同来源 `/skip-one,/skip-two,:timer batch` | **pass** |
| AC-A4 | 非 operator 长命令在 pending 时让回、不丢；operator 不被挡回 | 自写 `_PendingInput` | `defer=(0,0)` 且队列保留；清除后 `(1,1)`；console `(1,1)` | **pass** |
| AC-A5 | 座位重扫步骤边界中止、半份不 apply、面板收起 | 自写 6-desk FakeSeatPanel | 取锁前 pending 不展开不滚动；扫描中 pending → `apply_calls=0`、`collapsed=1`、`scrolls=[0,0]` | **pass** |
| AC-A6 | `send_message` 在碰 UI 前让位 | `SoulHandler.__new__` + recording UI | `{'error': 'deferred: operator command pending'}`；UI 调用 0 次 | **pass** |
| AC-A7 | 房名待写 pending 时 skipped，不碰 UI、草稿保留 | 真实 `RoomProfileManager` + exploding drawer driver | `{'skipped': True, 'reason': 'operator_pending'}`；`draft_kept='晚安'` | **pass** |
| AC-A8 | `!stop`/`!start` 即时性不回归、暂停压过普通让出 | 自写 pipeline/drainer | 同步暂停、暂停时 drain 不消费、meta-only 只消费 `!stop`、暂停先于输入检查 | **pass** |
| AC-REPRO | pre-fix 同口径复现原症状 | 同一探针 @ `149e1f4` | A1 症状复现；A3/A4/A6 FAIL；A5/A7 SKIP；A8 PASS | **pass** |
| AC-REG1 | 全量回归 | `pytest -q` | 3237 passed / 287.35s | **pass** |
| AC-REG2 | 冒烟 | 8 文件 pytest | 112 passed / 2.10s | **pass** |
| AC-DIFF | 差分负面扫描 | `git diff origin/main...HEAD` + grep | 见 §3 | **pass** |
| AC-CI | PR CI | `gh pr view 584` | Test SUCCESS / CLEAN | **pass** |
| AC-PROD | 部署后真机 24h 生产效果 | 部署后日志 + chat.log 同口径 | — | **deferred** |

---

## 2. 关键证据

### 2.1 修复后探针（HEAD `a8e88f0`）

命令：`PYTHONPATH=src .venv/bin/python docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/probes/run30_blackbox_probe.py`

```text
PASS|AC-A1|executed=['chat_messages'] triggered=1 input_pending=False queued=['/skip']
PASS|AC-A2|routed=1 queued=['/skip'] second_route=0 pending=False screen=['[人工] hello']
PASS|AC-A3|cross_source=['/skip', '/info', ':timer batch', ':screen reply'] same_source_fifo=['/skip-one', '/skip-two', ':timer batch']
PASS|AC-A4|deferred=(0,0) size_after=0 resumed=(1,1) operator=(1,1) received=['/skip']
PASS|AC-A5|before_lock=(result=False,expanded=False,scrolls=[]) mid_scan=(result=False,apply_calls=0,collapsed=1,scrolls=[0, 0])
PASS|AC-A6|result={'error': 'deferred: operator command pending'} ui_calls=[]
PASS|AC-A7|result={'skipped': True, 'reason': 'operator_pending'} draft_kept='晚安'
PASS|AC-A8|sync_stop=True paused_blocks_drain=True meta_only_retains=True(retained=['/skip']) pause_precedes_input=True
SUMMARY|total=8|passed=8|repro=0|failed=0|skipped=0
```

### 2.2 负向对照（pre-fix `149e1f4`，同一探针）

命令：`PYTHONPATH=/Volumes/Data/github.com/forchain/UShareIPlay/src .venv/bin/python <同上探针>`

```text
REPRO|AC-A1|pre-fix symptom reproduced: executed=['chat_messages', 'party_setting_button'] input_still_pending=1 queued=[]
SKIP|AC-A2|route_pending_input API absent (pre-fix)
FAIL|AC-A3|cross_source=[':timer batch', ':screen reply', '/skip', '/info'] same_source_fifo=['/skip-one', ':timer batch', '/skip-two']
FAIL|AC-A4|deferred=(1,1) size_after=0 resumed=(0,0) operator=(1,1) received=['/skip']
SKIP|AC-A5|SeatObservationService.has_pending_input API absent (pre-fix)
FAIL|AC-A6|result={'error': 'cannot find input box entry, might be in loading'} ui_calls=['switch_to_app', 'is_interrupted', 'try_find_element', 'wait_for_element_clickable']
SKIP|AC-A7|RoomProfileManager.has_pending_input API absent (pre-fix)
PASS|AC-A8|sync_stop=True paused_blocks_drain=True meta_only_retains=True(retained=['/skip']) pause_precedes_input=True
SUMMARY|total=8|passed=1|repro=1|failed=3|skipped=3
```

逐条对应巡检根因：
- **层 A**：pre-fix 事件批次不检查输入——两个事件都跑完（`executed` 两条）、`/skip` 仍躺在 `input_queue`；fix 在第一个事件后即让出并路由。
- **层 B**：pre-fix 严格 FIFO（timer/screen 排在 console 前）且长命令不会被 pending 让回；fix 为 operator 优先并在执行前放回非 operator 命令。
- **层 C**：pre-fix `send_message` 直接进入 UI 调用序列；fix 在碰 UI 前返回 deferred。座位/房名接口在 pre-fix 不存在，SKIP。

### 2.3 测试与 CI

| 套件 | 命令 | 结果 |
|---|---|---|
| 全量 | `PYTHONPATH=src .venv/bin/python -m pytest -q` | **3237 passed**，0 failed，287.35s，exit 0（`evidence/pytest-full.txt`） |
| 冒烟（8 文件） | exit/enter room、seat、command routing、playback、playlist、qq music、config | **112 passed**，2.10s（`evidence/pytest-smoke-surfaces.txt`） |
| 新增/扩展定向 | 4 个受影响测试文件 | **74 passed**，4.20s |
| CI | GitHub Actions `Test` | **SUCCESS**；mergeState **CLEAN** |

### 2.4 冒烟覆盖（`AC-REG2`）

覆盖本轮改动涉及的主要功能路径：进出房（`test_exit_command_migration`、`test_party_manager_invite_room`）、房间管理/座位（`test_room_admin_use_case`）、控制台命令前缀解析（`test_command_prefix_routing_characterization`）、播放与歌单（`test_playback_use_cases`、`test_playlist_parser`、`test_qq_music_playlist_info`）、配置加载（`test_config_loader`）。全量套件另行覆盖全部 3237 个用例。

---

## 3. 差分负面扫描

`git diff --stat origin/main...HEAD`：12 文件、+549/−7；src 7 个文件、tests 5 个文件、无越界文档改动。

| 检查项 | 结果 |
|---|---|
| 是否新增周期性/无条件日志 | **否**。新增 6 条均为行为触发：批次让出（debug）、abort seat rescan/check（info）、abort reason（info）、滚动复位失败（debug）。空队列/常态路径无新增日志。 |
| 是否删除既有告警 | **否**（`-` 侧 `logger.*` 命中 0）。 |
| 是否新增 `print`/`pdb`/`breakpoint` | **否**。 |
| 是否新增双轨兼容/静默降级/环境开关 | **否**。新增 `except` 仅有 `queue.Empty`（既有语义）、`OperatorPreemption`（新单一机制）、`Exception`（仅滚动复位 debug），均为显式行为处理，非吞异常。 |
| 是否顺手格式化/重构无关代码 | **否**。改动集中在输入管线、事件批次、座位步骤边界、两个待发写路径与容器注入。 |
| 术语（座位/麦位） | **无误用**（新增 src 文本「麦位」命中 0）。 |
| 是否修改 `src/` 之外的运行时行为 | **否**（仅新增 `has_pending_input` 注入与接口默认值，空队列 O(1) 短路）。 |

证据：`evidence/negative-diff-scan.txt`。

---

## 4. 未验证 / Deferred

| 项 | 分档 | 理由 | 复核方 / 时点 | 判定标准 |
|---|---|---|---|---|
| 真机 `/skip` 入队/执行绝对时延 | **deferred** | 远端仍是 pre-fix 构建；本轮不向生产注入命令，无法在部署前观察修复后真实时延 | 部署任务，部署后 30–60min + 跨整点 | `_console_input` → `console message added to queue` 目标 **< 5s**（硬上限：下一个阻塞步骤之前）；长流程 `released` 后 `command:skip` 立即 `acquired`；`skip_song` 紧随其后 |
| 长流程 abort 后待发动作不落库 | **deferred** | 需要真实长批次（`seat_expansion` / `_flush_row`）与操作员输入竞争 | 部署任务，部署后观察窗口 + chat.log | abort 后无对应 `Entered message` / `Topic updated successfully` / 邀请落库；chat.log 无该条；同一草稿下一拍重试 |
| timer 长命令存在时 operator 先执行 | **deferred** | 需真实定时任务队列 | 部署任务 | 同时存在时 `command:skip` 的 `acquired` 早于 timer 长命令 |
| >600s 等极端场景 | **未验证** | 与 #582 修复无直接关系 | 后续巡检 | — |

> 冒烟替代说明：本轮已用全量 + 8 文件冒烟 + 独立接缝探针确认基本功能未破坏；deferred 项不以冒烟冒充通过。

---

## 5. 下游「部署」任务：合并方式与部署步骤要点

**结论：允许 squash 合并并部署。** 合并前必须满足：PR #584 CI 绿（当前 `Test` SUCCESS / CLEAN）、head 为 `a8e88f0`、base 为最新 `origin/main`。

### 5.1 合并（squash）
1. `gh auth switch -h github.com -u forchain`（远端是 `forchain/UShareIPlay`；操作完切回原账号 `OutlierChainer`）。
2. 确认 `gh pr view 584 --json mergeable,mergeStateStatus` 为 `MERGEABLE` / `CLEAN`。
3. **squash 合并**：`gh pr merge 584 --squash --delete-branch`（或本地 `git merge --squash fix/run30-console-command-priority` 后单条提交）。两个提交收敛为 **1 条**；合并后校验 `git rev-list --count 149e1f4..origin/main == 1`。
4. 不 force push、不改写历史、不删验收产物。

### 5.2 部署（远端 herdr 面板，示例步骤）
1. 远端仓库面板（`w1:pA`）`git pull` 到新 squash 提交；`git status --short` 允许保留历史遗留的 ` M appium.sh`，**不要** reset/checkout/stash/clean。
2. **不要动 Appium 面板**（`w1:p1`）与 `appium.sh` 进程守护（PR 明示 out_of_scope）。
3. 服务面板（`w1:pB`）：先记录当前 `bash ./run.sh` / `uv run ushareiplay` / python 三个 PID；对最末 python PID 执行 `kill -TERM`，等面板回到 shell 提示符后再 `bash ./run.sh`。
4. 部署后确认：`logger 设置完成` 一行、无 `uncaughtException`、Appium `200/ready`、adb 两台 `device`。
5. 严禁 ssh / attach / `pane focus` / 向面板注入普通文字；验收者不代替部署者执行。

### 5.3 部署后复核（必须逐条对照 §4）
- 观察窗口：新进程起 → **至少 30 分钟**，并跨一个整点边界。
- 在安全时机由操作员输入 `/skip`（注意两段式提示：先空回车召唤 `Command> `），记录 `_console_input`、`console message added to queue`、`[ui_lock] acquired/released`、`skip_song` 时间戳。
- 统计 abort 后是否仍有对应落库/公屏/chat.log 行；确认 `!stop`/`!start` 仍即时。
- 写 `docs/patrol/run30-deploy-report.md`，逐条给出 deferred AC 的结论；窗口内验不了的如实写「需 24h，留待下一轮」，不要写「已彻底修复」。

---

## 6. 残留风险

1. 生产事件批次包含真实同步 Appium 调用，离线以 0.2s 模拟；结构差异已由负向对照证实，**绝对时延需部署后实测**。
2. `_resolve_usernames` 的名片探测循环内部没有检查点（与巡检 §7.5.2 的「滚动/读取步骤边界」口径一致）；若将来名片探测显著变慢，单步让出粒度可能受其影响。
3. `send_message` deferred 以 `{'error': ...}` 形状返回；已核对 `message_dispatch.py:77` 按「未发送」处理（`sent=False`、不写自身消息账本、不落 chat.log），未新增 ERROR 日志。
4. 本轮仅验收 #582；P1/P2/P3/run24/#576/#577/O8/N3 维持巡检结论，不在本报告范围。

---

## 7. 验收改动与推送

- 本阶段新增：`docs/patrol/run30-acceptance-report.md` 与 `docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/`（contract / precondition / checklist / execution / probes / evidence）。
- 未改 `src/`、未改测试、未改远端；未合并、未部署、未 force push。
- 验收产物提交并推送到 **PR 分支 `fix/run30-console-command-priority`**，供下游部署任务读取。
