# 黑盒验收执行报告 — run 23：PR #578 chat.log 重复记录修复

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-12-run23-chat-log-duplication
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/
- source_contract: acceptance-contract.md（v1 / 2026-12-12）
- governed_by_contract_version: 2026-12-12
- report_timestamp: 2026-12-12 18:12 CST +0800

## Run Summary
- Run status: **accepted（D1 cycle acceptance；P5 deferred to D2）**
- 被测构建：**`6d8187335b50683e715dc814a40879ec7774c39f`**，PR #578；本地验收分支 `test/run23-chat-log-dedup-acceptance`。
- Base：`main` **`f294770fc4b1ea492ac6a72d5b530aca0451e1d6`**。
- Started at / Ended at: 2026-12-12 18:02:16 CST / 18:12:00 CST。
- Command/interface: 本地 `uv`、`pytest`、`git`、`gh`；远端 `herdr --machine ushare-play-103` 只读面板（`pane read` / `wait-output`，只向 `w1:pC` 注入 base64 只读脚本）。
- Environment/account scope: 本地 macOS arm64、CPython 3.13.5、pytest 9.0.2；远端 `/home/tony/github.com/forchain/logs/` 只读；无远端写动作。
- Safety limits: 未读取实现源码/diff、`message_manager.py` 改动、`tests/test_chat_backfill_dedup.py`、修复报告根因/改动章节；未合并、未部署、未重启远端；未操作 Soul 房间、聊天或座位；未修改产品代码；`w1:p1` / `w1:pB` 未注入任何文本。
- Isolation mode: **degraded strict-black-box**。`Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session.` 本 worker 按 Orca 单 worker 约束自执行；编排层面开发（另一 Command Code 会话）与验收（本会话）角色分离，Testing 输入已冻结；不宣称 sub-agent 独立验证。
- Agent allocation and closure: Development Agent 为既有 PR worker；本 Testing Agent 完成本报告；无遗留 sub-agent。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| P1 | TEST-001 | 前置条件与身份 | **passed** | §TEST-001 |
| P2 | TEST-002 | 两轮补漏去重；同屏同文本双派发 | **passed** | §TEST-002 |
| P3 | TEST-003 | 受影响面、邻近面、全量回归 | **passed** | §TEST-003 |
| P4 | TEST-004 | 真机聊天流触发补漏回扫 | **skipped_force_majeure** | §TEST-004 |
| P5 | TEST-005 | 部署后远端复核 | **deferred** | §TEST-005 |

## Evidence Sections

### TEST-001 / P1 — 前置条件探针
- **Result:** passed
- **Execution timestamp:** 2026-12-12 18:02:16–18:08:53 CST。
- **External system/location:** 本地 PR head worktree；公开 GitHub PR #578 元数据；远端只读日志面板。
- **Observed:** `uv 0.12.23`；CPython `3.13.5`；`pytest 9.0.2`；`3210 tests collected in 2.50s`；PR #578 `OPEN`、`isDraft=false`、`mergeable=MERGEABLE`，head 与本地/远端分支均为 `6d8187335b50683e715dc814a40879ec7774c39f`，base 为 `main`/`f294770fc4b1ea492ac6a72d5b530aca0451e1d6`；远端 `w1:pC` 为 idle zsh，只读脚本输出 `REMOTE_READ_BEGIN … REMOTE_READ_END`，2026-12-12 18:08:53 CST 的 `chat.log` 为 144 行、`W=17`、`I=74`、`C=6`、mtime `Dec 12 18:02`。
- **Expected:** 依赖可执行、PR 可读、公开日志证据通道可读，且测试分支与被测分支分离。
- **Pass/fail basis:** 8/8 preconditions passed；无 failed/unclear。
- **Manual verification path:** 查看 [precondition-report.md](precondition-report.md) RES-001–008 并复跑同名命令；核对 `git rev-parse HEAD`。
- **Residual risk:** 远端 18:08:53 快照属于 #576 构建，仅作 pre-deploy 基线，不是 #578 证据。

### TEST-002 / P2 — 独立黑盒探针
- **Result:** passed
- **Execution timestamp:** 2026-12-12 18:05–18:07 CST。
- **External system/location:** 本地 PR #578 checkout；探针位于 `probes/test_chat_log_dedup_blackbox.py`（不在 `src/` / `tests/`）。
- **Action:** 用公开 `MessageManager(handler, message_queue)`、`observe()`、`process_missed_messages()` 与 `MessageQueue` 驱动补漏；自写 fake handler 与 recording chat logger；不读取开发方用例。
  - 用例 A：同一锚点连续两轮扫描同一批历史（`souler[Alice]说：:info`、`souler[Carol]说：:seat`）。
  - 用例 B：一次扫描返回两条**同文本不同位置**的 `souler[Alice]说：:info`。
- **Observed (head `6d81873`):**
  - 用例 A：第 1 轮返回 `{':info', ':seat'}`，chat.log 写入 **2** 条（每条消息 1 条），队列 **2** 条；第 2 轮返回 `set()`，chat.log 新增 **0** 条，队列新增 **0** 条；全程 `[W]` 写入 **0** 条。
  - 用例 B：chat.log 对同一文本写入 **2** 次，队列 **2** 条 → 同屏两条同文本行确实派发两次，未被误合并。
  - 探针结果：`2 passed in 0.02s`。
- **Sensitivity control (base `f294770`, 临时 detached worktree，已删除):** 同一探针 `2 failed`。
  - 用例 A：第二轮返回 `{':info', ':seat'}`（`assert second == set()` 失败）→ 未修复时会重派。
  - 用例 B：队列长度 `1`（`assert queue.get_queue_size() == 2` 失败）→ 未修复时同屏同文本被误合并。
- **Expected:** 两轮补漏同一消息只写 1 次、只入队 1 次；同一次扫描两条同文本不同位置行派发 2 次。
- **Pass/fail basis:** head 全部断言通过，base 对照全部失败，探针具备区分力；P2 passed。
- **Manual verification path:** `uv run pytest docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/probes -v`。
- **Residual risk:** 探针是公开 seam 合成驱动，不是真机 Soul UI；无法注入 TTL/时间，因此「TTL 之外 Soul 再次推送同文本公告」未被直接证明，归入 P5 的合法公告桶观察（见 §TEST-005）。

### TEST-003 / P3 — 冒烟回归与全量测试
- **Result:** passed
- **Execution timestamp:** targeted 2026-12-12 18:05–18:08 CST；full 2026-12-12 18:04:27–18:09:13 CST。
- **External system/location:** 本地 PR #578 checkout。
- **Action（受影响面）:** `tests/test_chat_intake.py`、`test_message_batch_intake_seam.py`、`test_runtime_queue_pipeline.py`、`test_intake_queue_metadata_preservation.py`、`test_backfill_anchor_log_level.py`、`test_quoted_message_propagation.py`、`test_quoted_message_extraction.py`、`test_message_content_gift.py`、`test_message_content_return.py`、`test_message_dispatch.py`、`test_self_message_guard.py`、`test_follower_message.py`、`test_soul_handler_chat_window.py`、`test_chat_room_title_runtime_context.py`。
- **Action（邻近面）:** 座位/房间组 `test_seat_*.py`、`test_clipped_seat_inspection.py`、`test_online_lookup_seat_fallback.py`、`test_focus_count_seat_event.py`、`test_room_*.py`、`test_room_command.py`、`test_guest_room_guard.py`；命令队列/播控组 `test_command_*.py`、`test_base_command_wrapper.py`、`test_simple_command_modules_class_only.py`、`test_stateful_command_modules_class_only.py`、`test_playback_*.py`、`test_music_*.py`、`test_on_mic_playback_muting.py`、`test_next_queue*.py`、`test_playlist_playback_warning.py`、`test_stop_command_interruption.py`、`test_mic_*.py`。
- **Observed:**
  - 受影响面：`237 passed in 7.48s`，退出码 0。
  - 邻近面（座位/房间）：`849 passed in 190.40s (0:03:10)`，退出码 0。
  - 邻近面（命令队列/播控）：`316 passed in 6.91s`，退出码 0。
  - 全量：`3210 passed in 286.16s (0:04:46)`，退出码 0。
- **Expected:** 受影响面与邻近面全绿；全量全绿，证明「基本功能没有受到影响」。
- **Pass/fail basis:** 无 failed/error；P3 passed。全量运行自然包含开发方新增的 `tests/test_chat_backfill_dedup.py`，但本 Testing Agent 未阅读其内容，不据此形成判据。
- **Manual verification path:** 复跑 execution-report §TEST-003 的三条 targeted 命令与 `uv run pytest -q`，只核对最终 pytest 摘要。
- **Residual risk:** 本地测试通过不等于真机行为通过；真机与部署后由 P4/P5 覆盖。

### TEST-004 / P4 — 真机聊天流触发补漏回扫
- **Result:** **skipped_force_majeure**
- **Execution timestamp:** 2026-12-12 18:08 CST。
- **External system/location:** 公开 [docs/patrol/run23-chat-log-duplication-report.md](../../../patrol/run23-chat-log-duplication-report.md)，记录远端 #576 构建的现场日志。
- **Observed public evidence:**
  - §2.2：`12-12 16:28:05` 同一屏出现 `[W]` 三条（`souler[𝐎𝐫𝐞𝐨.！🍪]送给Joyer等5人 / 【星辰之翼1星】`、`【派对通行证】…`、`进来好久了，邀请我上麦吧`），紧接同一批 `[I]` 三条 —— 证明「先整块 `[W]`、再整块 `[I]`」的双写形状。
  - §2.3：`16:27:55 acquired: chat_backfill` → `16:28:05 released`（第一轮）；`16:28:08 acquired` → `16:28:16 released`（第二轮），第二轮重扫同一批礼物/通行证文本。
  - §2.4：`chat_2026-12-12_15-19-20.log` 中 `28/28` 条 `[W]` 落在 `released: chat_backfill` ±5s 内；`chat_2026-12-12_11-02-28.log` 为 `5/5` —— 证明 `[W]` 来自补漏而非实时路径。
  - §3.2d：全量应用日志中 `backfill|screen command added to queue` 同内容 ≤120s 重复 34 次（例：`11-04 23:28:09 backfill :seat → 11-04 23:28:45 backfill :seat`）。
- **Expected:** D1 若无法安全取得 #578 真机聊天流，允许跳过并保留现场日志与残余风险。
- **Skip basis:** 需要真机 Soul 房间、真实聊天滚动与多人自然发言；验收期禁止为制造复现而操作远端房间、发聊天/座位命令、重启服务或改远端文件。上述日志属于 #576 构建，**不被写成 #578 已部署通过证据**。
- **Pass/fail basis:** 按用户预授权与契约记 `skipped_force_majeure`；替代证据与残余风险已记录。
- **Manual verification path:** `rg -n '16:28:05|16:27:55|16:28:08|released: chat_backfill|backfill command added to queue' docs/patrol/run23-chat-log-duplication-report.md`。
- **Residual risk:** #578 合并部署前仍缺少真机聊天流直接证据；双写与第二轮重扫是否消失必须由 P5 观察。

### TEST-005 / P5 — 部署后远端复核
- **Result:** **deferred**
- **Execution timestamp:** D1 期间未执行；等待 D2 合并部署 #578。
- **Expected:** 部署后 ≥1 小时（至少覆盖一次补漏回扫窗口），在远端只读 `chat.log` / 应用日志统计：
  1. `grep -c '^[0-9][0-9]-[0-9][0-9] [0-9:]* \[W\]' chat.log`（部署窗口）= **0**。
  2. 同一完整记录文本在 **90s** 内出现次数（补漏来源）≤ **1**；补漏回声 A 桶（≤300s 且组内含 `[W]`）≈ **0**。
  3. `grep 'backfill command added to queue'` 中同内容 **120s** 内重复数 = **0**。
  4. 合法公告 C 桶（`【心动糖果铺】`、`【派对通行证】`、`进来好久了，邀请我上麦吧`、`房间有些冷清呢…` 等）仍按真实重发频率出现，**不得被误杀**。
  5. 记录总数 / 去重文本数 / 重复率，与 D1 基线对比（D1 只读快照 18:08:53 CST：`chat.log` 144 行、`W=17`、`I=74`、`C=6`，pre-deploy #576）。
  6. 应用日志 `released: chat_backfill` 次数，以及 `[W]` 落在 release ±5s 内的条数（应为 0）。
- **Observed:** 无 #578 部署后远端观察；不得写成 passed。
- **Pass/fail basis:** 用户检查清单将 P5 指定为 D2 deferred，故 D1 保持 deferred，不阻断本轮 cycle acceptance，但不构成最终生产签收。
- **Manual verification path for D2:** 部署后按部署时间切窗，读取新 `chat.log`，执行上述 6 项统计；若观察窗口内未出现至少一次补漏回扫，必须写「未验证」，不得写 passed。
- **Residual risk:** 未完成 P5 前不能宣称生产 `[W]` 已归零；合法公告桶是否被账本 TTL 误杀只能由真实运行观察。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-12 18:06 CST | TEST-002 | 首版探针 fake handler 缺少 `send_message`，`process_missed_messages` 抛 `AttributeError` | execution_error | 按公开测试夹具补上 `send_message` seam 后重跑 | `2 passed in 0.02s` | 不影响 P2 |
| 2026-12-12 18:08 CST | TEST-004 | 无安全真机聊天流窗口 | force_majeure | 采用用户批准的公开定位报告现场日志；不操作远端 | 已取得 §2.2/§2.3/§2.4 证据 | skipped_force_majeure |
| 2026-12-12 18:09 CST | TEST-005 | 尚未合并部署 | external_dependency_gap | 保持 deferred，交给 D2 | 未执行 | deferred |

## Chronology
| Time (CST) | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 18:02:16 | Testing Agent | 确认 worktree、fetch、创建独立验收分支 | TEST-001 | HEAD = PR head `6d81873` | precondition RES-005 |
| 18:02–18:03 | Testing Agent | 运行 `uv`/`pytest`/collect 探针 | TEST-001 | 3210 collected | precondition RES-001–003 |
| 18:03 | Testing Agent | 读取公开 PR #578 元数据 | TEST-001 | OPEN / MERGEABLE / head-base 匹配 | precondition RES-004 |
| 18:04:27 | Testing Agent | 启动全量 `uv run pytest -q`（后台） | TEST-003 | — | `full-pytest.log` |
| 18:05 | Testing Agent | 编写并运行独立黑盒探针 | TEST-002 | head `2 passed` | §TEST-002 |
| 18:05–18:08 | Testing Agent | 运行 3 组 targeted pytest | TEST-003 | 237 / 849 / 316 passed | §TEST-003 |
| 18:06 | Testing Agent | 首版探针补 `send_message` seam | TEST-002 | 重跑通过 | Exception table |
| 18:07 | Testing Agent | 在临时 worktree 对 base `f294770` 跑同一探针 | TEST-002 | `2 failed`，随后删除 worktree | §TEST-002 |
| 18:08:53 | Testing Agent | 向 `w1:pC` 注入 base64 只读脚本并取回统计 | TEST-001/004 | 144 行 / W=17 / I=74 / C=6 | precondition RES-006 |
| 18:08 | Testing Agent | 读取定位报告 §2.2/§2.3/§2.4/§3.2d | TEST-004 | 按 force majeure 跳过 | §TEST-004 |
| 18:09:13 | Testing Agent | 全量测试结束 | TEST-003 | `3210 passed in 286.16s`，exit 0 | `full-pytest.log` |
| 18:12 | Testing Agent | 固化四份验收产物与探针 | P1–P5 | D1 verdict accepted；P5 deferred | 本目录 |

## Final Decision
- **Accepted:** 是，D1 cycle acceptance。P1、P2、P3 passed；P4 按用户预授权与契约记 `skipped_force_majeure`，替代证据与风险已记录；P5 deferred 给 D2。
- **Failed:** 无。
- **Blocked/reopened:** 无。
- **Skipped force majeure:** P4/TEST-004；未制造真机复现，不将 #576 现场日志冒充 #578 通过证据。
- **Deferred:** P5/TEST-005；等待 D2 合并部署后至少一个补漏回扫窗口，未观察到时必须写「未验证」。
- **Open development demands:** 无新增代码改动需求。D2 需合并部署 PR #578，并按 §TEST-005 的 6 项计数回报部署后观察。
- **Residual risk:** 本地公开测试与合成探针不能替代真机聊天流；账本的 TTL/容量行为、合法公告桶是否被误杀只能由 P5 真实运行确认；P5 未完成前不能宣称生产 `[W]` 已归零。
- **User follow-up required:** D2 只能只读观察新部署日志；若 P5 失败或未验证，保留未验证状态，不改写为 passed。
