# run30 黑盒验收报告（PR #584 · #582 控制台命令优先级与步骤级让出）

- 验收 run id：`run30-blackbox-acceptance-584`；task：`task_6ea1034dc820`（R1/R2 复验 dispatch `ctx_a59b60d2833f`）。
- PR：`forchain/UShareIPlay#584`，代码 head `a8e88f03a1d75472f1603bb6c8af8d57550a59ad`（验收文档随后续 docs 提交入 PR），base `origin/main` = `149e1f4ff09a73f9736bb83b646e66fa94393045`；分支 `fix/run30-console-command-priority`。
- 验收 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run30-fix`（独立检出 PR head，未改 `src/`）。
- 时间基准：`2026-12-13 23:06 CST`（UTC+08:00）。
- 方法：自写黑盒探针（`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/probes/run30_blackbox_probe.py`），只经运行时对外可观测接缝观察；**不 import 开发者测试模块**；开发者的 74 个新增/扩展用例只作为回归面，不作为独立验收证据。同一探针在 pre-fix `149e1f4` 源码上做负向对照。
- 完整 skill 产物：`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/`（contract / precondition / checklist / execution / evidence / probes）。

---

> ## 复验更新（第 3 轮，2026-12-13 23:56 CST，head `9a023f3`）— **PASS**
>
> 修复方已提交 `316257d`（R1/R2 行为修复）与 `9a023f3`（删除旧形状兼容层）。验收方将自写探针更新到新契约后**独立重跑**，结论如下：
>
> - 核心 8 项（`run30_blackbox_probe.py`）：**8/8 PASS**。
> - R1/R2 风险探针（`run30_risk_probe.py`）：**R1_defect=0、R2_defect=0**（r1a=0 r1b=0 r2a=0 r2b=0 r2c=0）。
> - 新增契约探针（`run30_contract_probe.py`）：**7/7 PASS**（每个让位出口均为 `{"deferred": "operator_pending"}`；R2 同批/命令期/回显三情形恰好补发一次）。
> - 静态合规：旧串 `deferred: operator command pending` 0 命中；无 `_as_deferred`/`LEGACY_OPERATOR`/空 `error` 键别名。
> - 全量 `uv run pytest`：**3248 passed**，exit 0。
> - **是否允许下游 squash 合并并部署：允许**。真机时延 <30s、30–60min soak、取消后不落库仍标 **deferred（需部署后确认）**。
>
> 完整复验报告：`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/reverification-round3.md`。以下第 0 节起的 FAIL 记录为**上一轮（head `a8e88f0`）历史**，保留以体现转变。

---

## 0. 总判定（上一轮 head `a8e88f0`，已被第 3 轮 PASS 取代，保留历史）

| 项 | 结论 |
|---|---|
| **总判定** | **FAIL（离线黑盒验收）**：核心三层修复成立，但 **R1 / R2 均为新引入的用户可见缺陷** |
| AC 计数 | **passed 13 / failed 2 / deferred 1**（AC-R1、AC-R2 failed；AC-PROD 部署后真机 24h） |
| 独立探针 @ fix | 核心行为 **8/8 PASS**；R1/R2 风险探针 **R1_defect=1、R2_defect=1** |
| 独立探针 @ pre-fix | **原症状复现**：A1 批次跑完两事件、输入滞留；A3/A4/A6 FAIL；A5/A7 API 缺失 SKIP |
| 全量 pytest | **3237 passed**，0 failed，287.35s，exit 0 |
| 8 文件冒烟 | **112 passed**，2.10s |
| 差分负面扫描 | 仅 7 个 src + 5 个 tests；新增日志均为行为触发；无 print/pdb、无双轨/降级/新开关、无术语误用 |
| PR CI | `Test` = SUCCESS，`mergeStateStatus` = CLEAN |
| 是否允许下游 squash 合并并部署 | **不允许**。先修复 R1/R2（见 §R1/R2 与 §5） |

> 说明：原症状的真实触发需要「已部署 + 真机 Appium 长事件批次 + 操作员实时 `/skip`」，离线不可完整复刻。本轮以**机制级复现 + 同探针负向对照**证明核心修复真实生效；但 R1/R2 是在同一运行时接缝上可稳定复现的新问题，按协调者口径「任一判为缺陷 → FAIL」。
>
> 另外三条（真机时延 < 30s、30 分钟 soak、取消后不落库的日志判据）本节点标为 **未验证（需部署后确认）**；在 R1/R2 修复并部署前不构成通过项。

---

## 0.1 R1 / R2 裁决（协调者要求显式判定）

独立探针：`probes/run30_risk_probe.py`，证据：`evidence/risk-probe-output.txt`（2026-12-13 23:0x CST）。

```text
DEFECT|R1a find_owner_seat={'error': 'deferred: operator command pending'} rendered='Failed to apply for seat, because deferred: operator command pending' | accompany_user={'error': 'deferred: operator command pending'} rendered='Failed to apply for seat, because deferred: operator command pending'
DEFECT|R1b after-create warnings=['Failed to seat owner: deferred: operator command pending', 'post_party_create_automation not initialized; skip auto commands']
DEFECT|R2a normal utterance result={'error': 'deferred: operator command pending'} recorded_as_own=False retry_store=False ui_calls=[]
DEFECT|R2b same-batch send observations=[('[人工] hello1', True), ('[人工] hello2', False)]
DEFECT|R2c non-meta input retained in input_queue during command execution = 1
SUMMARY|R1_defect=1|R2_defect=1|r1a=1 r1b=1 r2a=1 r2b=1 r2c=1
```

### R1：deferred 被当作失败上报 —— **缺陷（FAIL）**

- **`:seat` / `:seat 3 <user>` 用户可见错误**：`find_owner_seat` / `accompany_user` 让出时返回 `{'error': 'deferred: operator command pending'}`（`seat/use_cases.py:1635-1636,1734-1735`）；`SeatCommand.do_process` 原样返回（`chat/seat.py:51,76`）；`DispatchCommand.execute` 命中 `if "error" in result:` 后用 `command_info["error_template"]` 渲染（`modules/command/use_cases.py:276-283`）。`config.yaml:593` 的 seat 模板为 `Failed to apply for seat, because {error}`，实测渲染为 **`Failed to apply for seat, because deferred: operator command pending`**，随后经 `send_for_message_info` → `send_screen_message` **发到房间**（非 silent 时）。这是新引入的用户可见错误。
- **建房后台词 WARNING**：`PartyService._after_party_created` 消费 `find_owner_seat()` 的返回，非 `success` 即 `logger.warning(f"Failed to seat owner: {error}")`（`room/use_cases.py:1229-1234`）；实测打出 **`Failed to seat owner: deferred: operator command pending`**。按巡检「WARNING = 真故障」口径，这是假告警。
- **判定**：**FAIL**。让出应是「未执行、稍后重试」，不应渲染为错误或播报。

### R2：普通发言被吞掉 —— **缺陷（FAIL）**

- **守卫判据过宽**：`SoulHandler.send_message` 只要 `runtime_input.has_pending_input()` 为真就返回 deferred（`soul/soul_handler.py:137-142`），与消息内容无关。所有普通公屏出口都走 `MessageDispatch.send_screen_message` → `send_message`（`message_dispatch.py:56-86`）：命令回显/回复（`command_manager.py:349,418,434`）、邀请/欢迎（`seat/use_cases.py:1162,1275,1283,…`）、播放播报（`playback/broadcaster.py:126`）、聊天回复等。
- **没有重试，直接丢弃**：`send_screen_message` 对 `{'error': ...}` 只置 `sent=False` 并返回（`message_dispatch.py:77-86`），不重排队；调用方普遍忽略返回值。实测普通发言 `Welcome 小明!` 在 pending 时返回 deferred、`is_own_message=False`、无任何重试存储、UI 一次未碰 → **永久丢失**。
- **可达性**：命令执行期间 `_watch_active_command` 用 `drain_meta_only` 把非 meta 输入**原样留在 `input_queue`**（`runtime_services.py:199-209,285-299`）；实测 `/skip` 执行期间始终保留 1 项 → 守卫在整个命令期间保持为真。因此「操作员在长命令执行中输入 `/skip`」这一目标场景下，命令后续的欢迎/邀请/播报/回复都会被吞掉。
- **同批普通发言**：`route_pending_input` 逐条弹出再发送；实测同批 `/skip, hello1, hello2` 中，发送 `hello1` 时 `input_queue` 仍有 `hello2`，守卫判据为真 → `hello1` 被丢弃（`hello2` 才发出）。这是「排在控制台命令之后的普通发言」被吞的直接证据。
- **判定**：**FAIL**。计划语义只要求取消「命令要取消的待发动作」；实现扩大为「输入队列非空期间所有公屏输出都丢弃」，且不重排、不重试，用户可见地丢失正常发言。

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

## 5. 下游「部署」任务：**不得合并/部署，先回退修复 R1/R2**

**结论：不允许 squash 合并，不允许部署，不关闭 #582。** 核心三层修复（A/B/C）本身已被独立探针证实成立，但 R1/R2 是同一次改动引入的用户可见缺陷，必须先修。

### 5.0 建议修复方向（交回同一 worktree 的同一 worker）

**R1：让出不得被渲染为失败**
1. `find_owner_seat` / `accompany_user` / `check_user_specific_seat` 让出时返回**非 error 的显式 deferred 形状**（例如 `{"deferred": "operator_pending"}` 或专用结果类型），不要复用 `{"error": ...}`。
2. `DispatchCommand.execute` 识别 deferred：不套 `error_template`、不广播、不重试；最多记 DEBUG/INFO（例如「命令让出，稍后重试」）。`execute_command_messages` 不要在 deferred 时发送回复。
3. `PartyService._after_party_created` 把 `find_owner_seat()` 的 deferred 当作「本轮未执行」：**不打 WARNING**，并按业务语义在下一拍/下一次心跳重试（或由主循环重新入队），不要把假失败写进日志。
4. 增加测试：`:seat` / `:seat 3` 在 pending 时不产生房间消息、不产生 WARNING；deferred 清除后同一命令可正常执行。

**R2：普通发言只能被延迟，不能被吞**
1. 收窄 `send_message` 守卫：只取消「本次操作员命令要取消的那一个待发动作」，而不是 `input_queue` 非空期间的所有公屏输出。可选做法：
   - 用一次性取消令牌（命令路由时 arm、执行到第一个待发动作后 disarm），或
   - 把守卫从 `send_message` 上移到明确的「可取消待发动作」调用点（`_flush_row` 与真正要取消的公屏发送），或
   - 保留全局抑制但把 deferred 的消息**重新排队**，在 `input_queue` 清空后按序补发。
2. 排除不该被取消的输出：命令回显/回复、聊天回复、欢迎/邀请、播放播报等「正常发言」不应因 pending 被丢弃；至少要做有界重试/补发。
3. 同批场景：`route_pending_input` 中排在控制台命令之后的普通发言，必须在其后正常发出，不能因为还有后续输入就丢弃。
4. 增加测试：pending 期间一条普通欢迎/回复被 deferred 后，在输入清空时**恰好补发一次**（不丢不重）；命令回显/回复不被误吞。

### 5.1 合并（R1/R2 修复并通过复验后再执行）
1. `gh auth switch -h github.com -u forchain`（操作完切回原账号 `OutlierChainer`）。
2. 确认 `gh pr view 584 --json mergeable,mergeStateStatus` 为 `MERGEABLE` / `CLEAN`。
3. **squash 合并**：`gh pr merge 584 --squash --delete-branch`（或本地 `git merge --squash` 后单条提交）。修复提交 + 验收产物收敛为 **1 条**；合并后校验 `git rev-list --count 149e1f4..origin/main == 1`。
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

## 6. 残留风险与阻塞缺陷

**阻塞缺陷（本轮 FAIL 的直接原因）**
1. **R1**：`find_owner_seat` / `accompany_user` 的 deferred 被 `DispatchCommand` 当 `error` 渲染并广播（`:seat` 房间消息 `Failed to apply for seat, because deferred: operator command pending`），且建房后 `find_owner_seat` deferred 触发 `Failed to seat owner: ...` WARNING。
2. **R2**：`send_message` 在 `input_queue` 非空期间丢弃所有普通公屏输出（欢迎/邀请/播报/回复/命令回显），且不重排、不重试；同批排在命令后的普通发言也会被吞。

**其他残留风险**
3. 生产事件批次包含真实同步 Appium 调用，离线以 0.2s 模拟；结构差异已由负向对照证实，**绝对时延需部署后实测**。
4. `_resolve_usernames` 的名片探测循环内部没有检查点（与巡检 §7.5.2 的「滚动/读取步骤边界」口径一致）；若将来名片探测显著变慢，单步让出粒度可能受其影响。
5. 本轮仅验收 #582；P1/P2/P3/run24/#576/#577/O8/N3 维持巡检结论，不在本报告范围。

---

## 7. 验收改动与推送

- 本阶段新增：`docs/patrol/run30-acceptance-report.md` 与 `docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/`（contract / precondition / checklist / execution / probes / evidence，含 R1/R2 风险探针与输出）。
- 未改 `src/`、未改测试、未改远端；未合并、未部署、未关闭 #582、未 force push。
- 验收结论已更新为 **FAIL** 并推送到 **PR 分支 `fix/run30-console-command-priority`**；修复退回同一 worktree 的同一 worker，修复后重新走本轮 R1/R2 探针与核心 8 项复验。
