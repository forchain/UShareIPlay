# 黑盒验收执行报告 — run 24：PR #579 跨路径回声与两条周期性 WARNING

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run24-recurring-warnings
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run24-recurring-warnings/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）
- governed_by_contract_version: 2026-12-12
- report_timestamp: 2026-12-12 20:58 CST +0800

## Run Summary
- Run status: **部分通过（本地黑盒契约全部通过；真机/部署后未验证）**
  - 本地契约 AC-001–AC-009 全部 `passed`；AC-010（修复后生产/真机复核）`deferred`；AC-R1（P1 对 C）`out_of_scope`。
  - 没有任何验收门 `failed`；「部分」仅反映任务硬约束：PR 不合并、不部署、不操作真机，故生产日志归零与真机 UI 不能在本轮取得。
- 被测构建：**`7e1d2bee6cde1c7bf28753499cb1b941108b15af`**（PR #579 head），验收 worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run24-accept`，分支 `test/run24-recurring-warnings-acceptance`。
- Base：`main` **`253a8625c1c5fba2885e8a86ce40b084abb799e1`**。
- Started at / Ended at: 2026-12-12 20:48:00 CST / 20:58:00 CST。
- Command/interface: 本地 `uv`、`pytest`、`git`、`gh`；自写 pytest 探针；`herdr --machine ushare-play-103` 只读日志；远端 Appium `/status` 只读 HTTP。
- Environment/account scope: 本地 macOS arm64、CPython 3.13.5、pytest 9.0.2；远端 `tony@192.168.8.103` 生产构建 `main@253a862`。
- Safety limits: 未读取实现源码/diff 作为证据；未合并、未部署、未重启远端；未操作 Soul 房间/聊天/座位；未创建 Appium 会话；未修改产品代码；`w1:p1`/`w1:pB` 未注入任何文本。
- Isolation mode: **degraded strict-black-box**。派发任务明确禁止 subagent；开发（`run24-fix` worktree/另一会话）与验收（本 worktree）角色分离，Testing 输入冻结；不宣称 sub-agent 独立验证。
- Agent allocation and closure: Development Agent 为既有 PR worker；本 Testing Agent 完成本报告；无遗留 sub-agent。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-001 | TEST-002 | 补漏后实时回声不重复记录（对 A/B） | **passed** | §TEST-002 |
| AC-002 | TEST-003 | 实时自身重发不被过度去重 | **passed** | §TEST-003 |
| AC-003 | TEST-004 | 补漏路径仍派发新历史行 | **passed** | §TEST-004 |
| AC-004 | TEST-005 | `unknown` 初始化不告警且歌单可读 | **passed** | §TEST-005 |
| AC-005 | TEST-006 | 已知模式真实漂移仍告警 | **passed** | §TEST-006 |
| AC-006 | TEST-007 | 抽屉关闭时房名探测静默并回退 | **passed** | §TEST-007 |
| AC-007 | TEST-008 | 非静默探测仍告警（防全局静音） | **passed** | §TEST-008 |
| AC-008 | TEST-009 | 冒烟与全量回归 | **passed** | §TEST-009 |
| AC-009 | TEST-010 | 修复前生产基线（对照） | **passed** | §TEST-010 |
| AC-010 | TEST-011 | 修复后生产/真机复核 | **deferred** | §TEST-011 |
| AC-R1 | TEST-012 | P1 对 C 已知残余 | **out_of_scope** | §TEST-012 |

## Evidence Sections

### TEST-001 / 前置条件
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:48:00–20:53:00 CST。
- **External system/location:** 本地 PR head worktree；公开 PR #579 元数据；远端只读日志 `w1:p9`；远端 Appium `/status`。
- **Observed:**
  - `uv 0.12.23`；`Python 3.13.5`；`pytest 9.0.2`；`3215 tests collected in 2.51s`。
  - PR #579 `OPEN`、`isDraft=false`、`mergeable=MERGEABLE`；head `7e1d2bee6cde1c7bf28753499cb1b941108b15af`；base `main` `253a8625...`。
  - 本地 HEAD = 远端 `fix/run24-recurring-warnings` = `7e1d2be...`；验收分支 `test/run24-recurring-warnings-acceptance`；修复 worktree `run24-fix` 独立存在。
  - 远端 `w1:p9` 只读脚本输出带 `BB24B_*`/`EE24B_*` 标记；当前部署 HEAD `253a8625 (main)`。
  - Appium `http://192.168.8.103:4723/status` → `ready:true`、build `2.13.1`。
- **Manual verification path:** 见 [precondition-report.md](precondition-report.md) RES-001–008；复跑同名命令。
- **Residual risk:** 无本地真机/Appium；不创建会话，故真机 UI 不在本轮证据面。

### TEST-002 / AC-001 — P1 对 A/B：补漏后实时回声不重复
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `probes/test_run24_p1_cross_path_echo.py`；真实 logging 文件 `evidence/head-p1-live-echo-chat.log`。
- **Action:** 用公开 `MessageManager.observe` / `process_missed_messages` / `dispatch_intake` 驱动：补漏扫描历史行 `souler[Alice]说：:info`、`souler[Carol]说：:seat`；随后实时 `observe` 同一批行并派发。
- **Observed (head):** chat 日志文件恰好 2 行：
  ```text
  CRITICAL|souler[Alice]说：:info
  CRITICAL|souler[Carol]说：:seat
  ```
  实时回声未再写；无 WARNING。
- **Sensitivity control (base `253a862`，临时 detached worktree):** 同一探针输出 4 行：
  ```text
  CRITICAL|souler[Alice]说：:info
  CRITICAL|souler[Carol]说：:seat
  CRITICAL|souler[Alice]说：:info
  CRITICAL|souler[Carol]说：:seat
  ```
  断言 `assert 2 == 1` 失败；证明探针具备区分力。
- **Expected:** 每条历史行只记录 1 次。
- **Pass/fail basis:** head 2 行、base 4 行；AC-001 passed。
- **Manual verification path:** `uv run pytest -q docs/acceptance/.../probes --basetemp=...`；查看上述 `chat.log`。
- **Residual risk:** 探针是 stub Appium 适配器 + 真实日志管线，不是真机 Soul UI；真机滚动/动画差异未覆盖。

### TEST-003 / AC-002 — 实时自身重发仍记录
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `evidence/head-p1-live-repeat-chat.log`。
- **Action:** 同一句实时新行 `souler[Dave]说：今天天气不错` 连续 `dispatch_intake` 两次。
- **Observed:**
  ```text
  INFO|souler[Dave]说：今天天气不错
  INFO|souler[Dave]说：今天天气不错
  ```
- **Expected:** 2 次记录，不被回声过滤误杀。
- **Pass/fail basis:** head/base 均通过；AC-002 passed。
- **Residual risk:** 若同一文本曾由补漏派发过，TTL 内实时再发会被当成回声跳过（PR 的既有取舍，见 AC-R1/残余风险）。

### TEST-004 / AC-003 — 补漏路径仍派发新历史行
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `evidence/head-p1-backfill-chat.log`。
- **Observed:** 2 行（Alice、Carol 各 1 次）。
- **Expected:** 补漏自身不被 `_is_backfill_echo` 误杀。
- **Pass/fail basis:** head 2 行；AC-003 passed。

### TEST-005 / AC-004 — P2 `unknown` 初始化不告警
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `probes/test_run24_p2_play_mode_warning.py`；`evidence/head-p2-unknown.log`。
- **Action:** 已记录 `play_mode_key='unknown'`，stub UI 检测 `play_mode_random_in_playlist`，调用公开 `QQMusicHandler.get_playlist_info()`。
- **Observed (head):**
  ```text
  DEBUG|AppHandler logger 设置完成: QQMusicHandler
  DEBUG|AppHandler.__init__ 完成: QQMusicHandler
  INFO|play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)
  INFO|Found 1 songs in playlist
  ```
  —— 无 `play_mode_key drift` WARNING；日志仍有 `INFO|Found 1 songs in playlist`（歌单仍可读）。
- **Sensitivity control (base):**
  ```text
  WARNING|play_mode_key drift detected in playlist UI: recorded=unknown, detected=random
  INFO|play_mode_key updated: unknown -> random (reason=playlist_ui_self_heal)
  INFO|Found 1 songs in playlist
  ```
  —— 探针在 base 失败。
- **Expected:** `unknown` 只作为初始化学习。
- **Pass/fail basis:** head 无 WARNING、base 有 WARNING；AC-004 passed。
- **Residual risk:** 使用 stub 歌单 UI；真机 `try_find_any_element` 的实际检测结果未覆盖。

### TEST-006 / AC-005 — 已知模式真实漂移仍告警
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `evidence/head-p2-known-drift.log`。
- **Observed:**
  ```text
  WARNING|play_mode_key drift detected in playlist UI: recorded=list, detected=random
  INFO|play_mode_key updated: list -> random (reason=playlist_ui_self_heal)
  INFO|Found 1 songs in playlist
  ```
- **Expected:** 真实漂移仍占 WARNING 频道。
- **Pass/fail basis:** head 1 条目标 WARNING；AC-005 passed。

### TEST-007 / AC-006 — P3 房名可选探测静默并回退
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `probes/test_run24_p3_optional_dialog_quiet.py`；`evidence/head-p3-read-title.log`。
- **Action:** 真实 `ElementFinder` + 真实 `config.yaml` 的 `soul` 配置段；stub driver 对 `cn.soulapp.android:id/tv_room_name` 抛 `NoSuchElementException`（复现抽屉关闭），主界面 `chat_room_title` 返回 `Fallback Room Title`；调用 `SoulRoomProfileSurface.read_room_title()`。
- **Observed (head):**
  ```text
  DEBUG|Element room_name_in_dialog:cn.soulapp.android:id/tv_room_name not found within 2 seconds
  ```
  无 `room_name_in_dialog` WARNING；stub driver 记录到主界面 `cn.soulapp.android:id/tvChatRoomTitle` 的读取请求（回退路径被执行）。
- **Sensitivity control (base):**
  ```text
  WARNING|Element room_name_in_dialog:cn.soulapp.android:id/tv_room_name not found within 2 seconds
  ```
- **Expected:** 可选探测超时只记 DEBUG，仍回退读出主界面房名。
- **Pass/fail basis:** head 无 WARNING、base 有 WARNING；AC-006 passed。
- **Residual risk:** stub driver 只模拟「元素不存在」，未覆盖动画/抽屉半开等真机时序。

### TEST-008 / AC-007 — 非静默探测仍告警
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:52 CST。
- **External system/location:** `evidence/head-p3-non-quiet-control.log`。
- **Observed:**
  ```text
  WARNING|Element room_name_in_dialog:cn.soulapp.android:id/tv_room_name not found within 0 seconds
  ```
- **Expected:** `quiet=False` 仍占 WARNING，避免「全局静音」。
- **Pass/fail basis:** 目标 WARNING 存在；AC-007 passed。

### TEST-009 / AC-008 — 冒烟与回归
- **Result:** passed
- **Execution timestamp:** targeted 2026-12-12 20:53；full 2026-12-12 20:53–20:58 CST。
- **External system/location:** 本地 PR head worktree；pytest 摘要。
- **Observed:**
  - 受影响 4 文件：`79 passed in 2.44s`（`test_chat_backfill_dedup.py`、`test_qq_music_playlist_info.py`、`test_room_profile_title.py`、`test_element_finder.py`）。
  - 座位面板 + 可观测性冒烟：`14 passed in 0.35s`（`test_seat_panel_delegation.py`、`test_agent_observability_smoke.py`）。
  - 全量：`3215 passed in 285.41s (0:04:45)`，退出码 0。
  - 普通聊天冒烟：`INFO|souler[Erin]说：大家晚上好` 恰好 1 行（`evidence/head-p1-normal-chat.log`）；handler 日志无 `command added to queue`（`evidence/head-p1-normal-handler.log` 为空）。
- **Expected:** 受影响面/邻近面全绿；全量全绿；机器人可观测性、座位面板、普通聊天、歌单读取均可用。
- **Pass/fail basis:** 无 failed/error；AC-008 passed。
- **Residual risk:** 本地测试不等于真机；真机/部署后由 AC-010 覆盖。

### TEST-010 / AC-009 — 修复前生产基线（对照）
- **Result:** passed
- **Execution timestamp:** 2026-12-12 20:50:05 CST。
- **External system/location:** 远端 `w1:p9` 只读；`~/github.com/forchain/logs/`；部署 HEAD `main@253a8625`。
- **Observed:**
  - 24h 文件清单：`room_name_in_dialog` W=**20**；`play_mode_key drift` W=**10**（其中 **9** 条 `recorded=unknown`）；全部 `[W]`=141；`[E]`=40。
  - 当前部署构建 `UShareIPlay.log`：`room_name_in_dialog` W=3（18:18:29、20:39:10、20:45:57）；`play_mode_key drift` W=1（19:00:53，`recorded=unknown, detected=random`）。
  - `chat.log` 重复对（与巡检一致）：
    ```text
    27: 12-12 18:53:22 【心动糖果铺】...35620soul币...
    29: 12-12 18:53:28 【心动糖果铺】...35620soul币...
    39: 12-12 19:01:57 souler[Joyer]说：Updating topic to 古典芬芳 细嗅浪漫
    40: 12-12 19:01:59 souler[Joyer]说：Updating topic to 古典芬芳 细嗅浪漫
    77: 12-12 19:38:02 souler[Joyer]说：@清风拂过 Hi～！欢迎进房
    88: 12-12 20:02:06 souler[Joyer]说：@清风拂过 Hi～！欢迎进房
    ```
  - 部署 HEAD：`253a8625 (HEAD -> main, origin/main, origin/HEAD)`；分支 `main`。
- **Expected:** 修复前基线可复核，且不被写成修复后证据。
- **Pass/fail basis:** 只读统计成功；AC-009 passed（仅对照）。
- **Note:** 24h `room_name_in_dialog` 实测 20 条，高于巡检报告写入时的 15/18 条；差异来自报告快照之后新增的 20:39:10、20:45:57 两条及窗口边界。记录实测值，不改写巡检原文。
- **Residual risk:** 远端只读面板为共享终端；本报告只引用带 `BB24B_*`/`EE24B_*` 标记的本次输出。

### TEST-011 / AC-010 — 修复后生产/真机复核
- **Result:** **deferred**
- **Execution timestamp:** 未执行（任务明确不合并、不部署）。
- **Expected:** 合并部署 PR #579 后，在远端至少一个补漏回扫窗口与一次歌单读取/房名读取后统计：
  1. `room_name_in_dialog` WARNING = 0（该探测降 DEBUG）；
  2. `play_mode_key drift` WARNING 中 `recorded=unknown` = 0；已知值漂移仍应告警；
  3. `chat.log` 中补漏 release 后 ≤90s 的跨路径回声 = 0（对 C 的 >600s 远距回读除外）；
  4. 合法公告仍按真实频率出现，未被误杀。
- **Observed:** 无部署后生产观察；不得写成 passed。
- **Pass/fail basis:** 任务约束禁止部署，记 `deferred`，不阻断本地契约结论，但不构成生产签收。
- **Manual verification path for D2:** 部署后按部署时间切窗，复跑 §TEST-010 的统计命令，并核对新 `chat.log` 的重复对与 WARNING 签名。

### TEST-012 / AC-R1 — P1 对 C（TTL 过期远距回读）
- **Result:** **out_of_scope**
- **Evidence:** PR #579 摘要明确「对 C 未改」：24 分钟旧行在 `BACKFILL_LEDGER_TTL_SECONDS=600` 过期后被补漏再次读入；需要稳定行 ID/anchor 序号，run23 报告标注未验证。修复前基线 `chat.log` 仍可见 19:38:02 / 20:02:06 的 `@清风拂过` 对（1444s）。
- **Pass/fail basis:** 不是本轮通过条件；不伪造修复。记 `out_of_scope`。
- **Residual risk:** 生产上该类远距回读仍可能产生 `chat.log` 重复记录；建议下一轮拿到稳定行 ID 后处理。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-12 20:49 CST | TEST-010 | 首次统计使用 `UShareIPlay*.log` 通配，混入历史归档文件，得到与 24h 窗口无关的 1723/388 计数 | execution_error | 改为巡检报告同款 24h 文件清单后重跑 | 20/10/141/40 | 不影响 AC-009 |
| 2026-12-12 20:49 CST | TEST-010 | `git log` 在共享 pane 触发 pager，读取被 `(END)` 截断 | execution_error | 发送 `q` 退出 pager；后续改用 `--no-pager` | 正常输出 | 不影响 AC-009 |
| 2026-12-12 20:53 CST | TEST-009 | 无 | — | — | — | — |

## Chronology
| Time (CST) | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 20:48:00 | Testing Agent | 确认独立 worktree、HEAD、分支、PR 元数据 | TEST-001 | head `7e1d2be`；base `253a862` | precondition RES-004/005 |
| 20:48–20:50 | Testing Agent | 远端只读基线统计 | TEST-010 | 24h RN=20、PM=10（9 unknown） | precondition RES-006 |
| 20:52 | Testing Agent | 编写并运行 10 条黑盒探针（head） | TEST-002–008 | `10 passed in 3.28s` | 本报告 §TEST-002–008 |
| 20:52 | Testing Agent | 在 base `253a862` 临时 worktree 跑同一组探针 | TEST-002–008 | `5 failed, 5 passed` | 本报告对照段 |
| 20:53 | Testing Agent | 运行受影响 4 文件 | TEST-009 | `79 passed in 2.44s` | §TEST-009 |
| 20:53 | Testing Agent | 运行座位/可观测性冒烟 | TEST-009 | `14 passed in 0.35s` | §TEST-009 |
| 20:53–20:58 | Testing Agent | 运行全量 `uv run pytest -q` | TEST-009 | `3215 passed in 285.41s`，exit 0 | `evidence/full-pytest-tail.txt` |
| 20:58 | Testing Agent | 固化四件套与探针 | 全部 | 本目录 | — |

## Final Decision
- **Accepted（本地契约层）:** AC-001–AC-009 全部 passed。
- **Failed:** 无。
- **Blocked/reopened:** 无。
- **Deferred:** AC-010 / TEST-011 —— 修复后生产与真机复核；等待 D2 合并部署后按 §TEST-011 统计。
- **Out of scope:** AC-R1 / TEST-012 —— P1 对 C（TTL 过期远距回读），PR 明确本轮不修。
- **Overall verdict:** **部分通过** —— 本地黑盒契约全部通过；真机与部署后未验证，不构成生产签收。
- **Open development demands:** 无新增代码改动需求。D2 合并部署 PR #579 后按 §TEST-011 复跑生产统计。
- **Residual risk:**
  1. 探针用 stub Appium 适配器 + 真实日志管线，不是真机 Soul/QQ Music UI；真机滚动、动画、弹窗时序未覆盖。
  2. PR 未部署，生产两类 WARNING 是否归零、跨路径回声是否消失均【未验证】。
  3. P1 对 C（TTL 过期远距回读）仍存在，属 PR 已声明残余。
  4. 若某文本先由补漏派发、随后用户在 TTL 内真实重发同一文本，实时路径会把它当回声跳过；这是「只挡补漏回声」的取舍，未在本轮测试。
- **User follow-up required:** D2 只能只读观察新部署日志；若未覆盖补漏回扫/歌单读取/房名读取窗口，必须写「未验证」，不得改写为 passed。
