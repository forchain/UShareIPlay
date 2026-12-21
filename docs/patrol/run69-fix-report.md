# run69 修复报告（座位桌位重绘退避重试 + 雷达电台超时放宽与现场取证）

- 上游巡检：`docs/patrol/run69-patrol-report.md`（主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay` 只读查看，未复制进本 worktree）、`docs/patrol/run69-health-report.md`。
- Run id：`run_2e7d31e5f6fa`；轮次：run69；修复 task：`task_a32379a5414a`；dispatch：`ctx_3b81afa9d0d3`；terminal：`term_3151426b-99e6-489c-a3a2-8263844aa28d`。
- 分支：`fix/seat-panel-stale-retry`（基于 `5333e03`；Orca 原建分支名 `run69-fix` 已按 `<type>/<slug>` 规则改名）。
- 代码提交：`a5936fe9df6d557882085ad063cd373f31b85f30`（`a5936fe`，`fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证`）；本报告为其后第二个提交。
- 本轮纳入开发计划的 issue 清单：**空**（run69 巡检 §12 四条只读查询全 `[]`）→ **本轮无关联 issue**，不 `Closes` 任何编号。
- 范围：仅修复巡检裁定的 2 个必修项（P1 `accompany_user` 座位桌位 stale `userRoot`；P2 `/radio radar` 15s 超时）。观察项（`No occupant for seat N`、`close_button_1` 兜底等待、`Failed to find greet button`、`soul_webview` stale、`打不开在线用户抽屉`、`play_mode_key drift`、`chat_backfill 达到最大滑动次数`、`/skip` 业务拒绝重试）**全部未改动**；run68 已验证的资料页收尾路径（`online_drawer_driver.py` / `use_cases.py` 资料卡退出逻辑）**未改动**。

---

## 1. 方法：`/systematic-debugging`（证据复核 → 根因 → 最小改动 → 验证）

### 1.1 P1 根因分析（已证实）

**证据（run69 巡检 §6.2 + 本次复核源码）**：

- 14:10:34 当前构建 `edc4b62` 唯一 Traceback（`UShareIPlay.log`）：
  `[D]snapshot_desks:166 - 座位桌位节点已被界面重绘顶掉，就地重找后重读`（旧行号）→ 紧接着
  `[E]accompany_user:1749 - Error accompanying user: Traceback ... use_cases.py:1665 accompany_user → :941 expand_and_find_desks → seat_panel_driver.py:440 expand_and_find_desk_snapshots → :162 snapshot_desks → :186 _snapshot_desks → seat_panel_reader.py:202 _desk_bounds → getattr(desk,"location",None) → StaleElementReferenceException: Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore`。
- 14:10:28 `expand:357 Expanded seat panel` 成功（run68 修复路径正常）；14:10:38 `_sync_desks` 观察到 `[(9,'appear'),(10,'appear')]` —— 说明展开后的几秒内 RecyclerView 仍在连续重绘。
- 代码路径（修复前行号）：
  1. `seat_panel_driver.py:53` `DESK_SNAPSHOT_MAX_ATTEMPTS = 2`；`:149-170` `snapshot_desks()` 在首次 `StaleElementReferenceException` 后只记一行 DEBUG、**无任何退避**立刻 `_find_raw_desks()`（`:205-212` 即时 `find_elements(SEAT_DESK_KEY)`，`config.yaml:232 seat_desk = cn.soulapp.android:id/userRoot`）再读；第二次仍 stale 即 `raise`（`:164-165`）。
  2. `seat_panel_reader.py:198-211` `_desk_bounds()` 直接用 `getattr(desk, "location", None)` 读几何；`location` 属性在 stale 时**抛异常**而不是返回 `None`，`getattr` 默认值兜不住。全路径唯一 stale 捕获点就是 `snapshot_desks`。
  3. `seat_panel_driver.py:436-440` `expand_and_find_desk_snapshots()` 不做异常转换；`modules/seat/use_cases.py:1665` `accompany_user` 调 `expand_and_find_desks`（`:940-941`），stale 冒泡到 `:1749-1751` 的 `except Exception` → 把完整 `traceback.format_exc()` 写进 E 级 → 返回 `Failed to accompany user …: Cached elements …`，`/seat` 命令 `success=false`。
- 为什么重找后仍 stale：第一次就地重查与第二次读取之间**没有给界面重绘留 settle 时间**；14:10 窗口正在连续重绘（14:10:38 还有座位节点 `appear`），第二轮立刻又撞上新重绘，于是第二次抛 stale 并传播。

**根因结论**：`snapshot_desks` 只有 2 次尝试且重试之间无退避，持续重绘场景下第二次 stale 直接抛给 `accompany_user` 的通用异常处理；同时 `_desk_bounds` 允许 stale 异常逃出，没有任何扫描失败兜底。修复选择在 `snapshot_desks`（唯一 stale 捕获边界）做退避 + 增加尝试次数，并在持久 stale 时转换为可读扫描失败，而不是在 `_desk_bounds` 吞掉 stale —— 若在 `_desk_bounds` 返回 `None`，`_snapshot_desks` 会把 stale 桌位读成 `bounds=None` / 不可读的伪快照，反而失去重试机会，也会让 `accompany_user` 误报「用户不在任何座位」。

### 1.2 P2 现象与根因分析（现象已证实；根因未确证）

**远端只读取证（herdr `ushare-play-103` 的 `w1:pA` 仓库 shell；只读 grep/sed 日志，未注入 bot/设备）**：

- 12-21 失败（当前构建 `edc4b62`，`logs/UShareIPlay.log:1878-1902`）：
  `15:00:05 press_back` → `15:00:09 navigate_to_home: Back to home page` → 同秒 `15:00:09 _radio_radar_trigger: Clicked radar navigation button` → `15:00:26 W Radar page did not become ready within 15s: neither radar_song nor radar_singer appeared` → 命令层重试：`15:00:31 press_back` → `15:00:32 home` + 同秒 `Clicked radar navigation button` → `15:00:47` 再次 15s 超时 → `15:00:49 command.result prefix=radio success=false`。
- 12-19 成功（`logs/UShareIPlay_2026-12-19_15-47-29.log:2903-2920`）：
  `15:00:05 press_back` → `15:00:07 home` → `15:00:08 Clicked radar navigation button` → `15:00:14 wait_for_element_clickable: Found clickable element: radar_song`（点击后 **6s**）→ `15:00:18 playlist_item_container` → `15:00:24 Playback started: mode=radio, song=Missing You`。
- 12-17 成功（`logs/UShareIPlay_2026-12-17_22-00-08.log:2918-2923`）：
  `15:00:09 home` → `15:00:10 Clicked radar navigation button` → `15:00:17 Found clickable element: radar_song`（点击后 **7s**）→ `15:00:18 radar_singer`。
- 12-18 失败（`logs/UShareIPlay_2026-12-18_16-13-16.log:3846-3858`，旧实现顺序各等 10s）与 12-16 23:29/23:30 失败（`UShareIPlay_2026-12-17_00-49-58.log:8911-8920`）：两次尝试都等满超时，`radar_song` / `radar_singer` 均未出现。
- 观察到的相关性：失败样本的 `Clicked radar navigation button` 多与 `Back to home page` 同一秒（12-21 两次、12-18 首次、12-16 两次）；两个成功样本相隔约 1s。但 12-18 重试间隔 1s（`15:00:37 home` → `15:00:38 click`）仍失败，**相关性不成立为结论**。除了此时间差，现有日志里没有任何「当时停在哪个页面 / 雷达页 DOM 是否改版」的证据。
- 未能在失败时刻补抓现场：15:00 已过、`timers_running=false`（15:15:12 用户关键字 `Sugar` 触发 `/timer stop`，未代为恢复），无法在不扰动在线房间与设备的前提下复现 `/radio radar`；巡检纪律不允许 `adb connect` / 重启 / 向机器人投递命令。**因此根因未确证**；按修复任务书允许的回落路径，做「防御性收敛（等待预算 15s → 30s）+ 可观测性增强（超时记录 page_source 摘要并落 artifacts）」。

**已排除 / 已区分**：

- 14:00 的 `radio_14` 走 `_collection_radio_trigger`（collection 频道，成功），与本条 `keyword_15` → `/radio radar` 不是同一路径。
- 成功样本点击后到 `radar_song` 为 6s / 7s，巡检记录历史成功最慢约 16s；15s 预算余量很薄（12-18 旧实现在 20s 后仍失败）。
- `play_mode_key drift`（15:12:32）与 `navigate_to_element` 的 `已回到首页: home_nav`（15:15:27）是既有自愈/正常导航终态，与本条无关，未改动。

**改动前未能确证的三个可能根因**：① 雷达页慢渲染超过 15s（新增 30s 预算覆盖）；② `radar_nav.click()` 未切页（30s 不足以修复，下次失败现场可判定）；③ `radar_song` / `radar_singer` 选择器改版（**未改选择器**，等现场 DOM 确证后另开修复）。

---

## 2. 改动清单

### 2.1 P1：`accompany_user` 座位桌位 stale `userRoot`

- `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py`
  - `:54` `DESK_SNAPSHOT_MAX_ATTEMPTS` 2 → 3；新增 `:56` `DESK_SNAPSHOT_SCAN_ATTEMPTS = 2`、`:57` `DESK_SNAPSHOT_STALE_REASON = "座位桌位节点持续被界面重绘，未能读取桌位"`。
  - `:153-184` `snapshot_desks()`：
    - 每次 stale 重试前 `time.sleep(PANEL_SETTLE_SECONDS)`（0.5s）退避，再 `_find_raw_desks()` 重找；
    - 重试前清理本批 stale 句柄在 `_desk_registry` 中的映射（`pop(str(id(desk)))`），避免过期句柄滞留；
    - 持久 stale（3 次仍 stale，或重找返回空）时**不再 raise**：记 `_last_failure_reason`、只记 DEBUG、返回 `[]`，由上层按扫描失败处理；
    - 重试成功的路径只记 DEBUG，保持日志静默。
  - `:448-460` `expand_and_find_desk_snapshots()`：整批快照连续重绘时最多重新 `expand_and_find_desks()` 重扫 2 轮；仅最终仍失败时记一条 WARNING（`_last_failure_reason`），成功重试不记 WARNING。
  - 未改 `_desk_bounds`（`seat_panel_reader.py:198-211` 与 `seat_panel_driver.py:472-487`）：见 §1.1 根因结论 —— 让 stale 异常继续从几何读取处冒泡到 `snapshot_desks` 才是正确捕获边界；若后续在 `scroll_to_row` / `tap_point` / `is_desk_interactable` 等其它调用点看到新的 raw stale Traceback，再单独评估（见 §4 残余风险）。
- `src/ushareiplay/modules/seat/use_cases.py`：**未改动**。驱动已把持久 stale 转成「空快照 + `last_failure_reason`」，`accompany_user:1665-1667` 走 `if not seat_desks: return {"error": self._scan_failure_reason()}` 返回可读错误，不再进入 `:1749-1751` 的 `Traceback` E 级分支；`expand_rescan_and_collapse` 同步受益（`if not seat_desks` 分支回退/告警，不再因 stale 记 traceback）。
- 测试 `tests/test_seat_panel_driver.py`：
  - 更新既有 `test_snapshot_desks_refinds_the_desks_when_a_node_goes_stale`：断言重试前调用了 `PANEL_SETTLE_SECONDS` 退避；
  - 新增 `test_snapshot_desks_backs_off_and_recovers_when_redraw_hits_twice`（连续两次 stale，第 3 次成功，退避 2 次）；
  - 新增 `test_snapshot_desks_gives_up_with_readable_reason_when_redraw_persists`（持久 stale 返回 `[]` + 可读原因，不抛异常）；
  - 新增 `test_accompany_user_survives_a_panel_redraw_during_the_seat_scan`（`accompany_user` 端到端：一次重绘后仍正常完成扫描，无 `Traceback` E 级日志）；
  - 新增 `test_accompany_user_reports_scan_failure_without_traceback_when_redraw_persists`（持续重绘返回可读扫描失败错误 + WARNING，不记 `Traceback`）。

### 2.2 P2：`/radio radar` 超时与现场取证

- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py`
  - `:83` `RADAR_PAGE_READY_TIMEOUT` 15 → 30（覆盖历史成功最慢约 16s 的渲染，并保留一次命令重试）；注释补充 12-17/12-19 成功实测 7s/6s 与 12-21 失败依据。
  - `:270-278` `QQMusicUIDriver.__init__` 增加可选 `observability=None`；`bootstrap/container.py:590` 注入 `self.obs`（复用既有 `Observability` + `artifacts/<run_id>/`，与 `!dump` 同一 artifacts 体系）。
  - `:1159-1183` `_record_radar_timeout_evidence()`：`_radio_radar_collect` 首次等待超时时（`:1115-1121`）读取 `session.handler.driver.page_source`：
    - 完整 XML 写到 `obs.paths().run_dir / "radar_timeout_page_source.xml"` 并 `emit("artifact.page_source", ctx={"path": …, "reason": "radio_radar_timeout"})`；
    - 返回摘要拼进既有 WARNING：`package`、`bytes`、`bottom_action_btn_comment_btn` / `刷歌` 是否在页面源码中、最多 8 个去重 `text`/`content-desc` 片段；
    - 无 driver / page_source 读失败 / 为空 / 落盘失败都不掩盖原始播放失败，摘要中如实说明。
  - **未改 `config.yaml:359-361` 的 `radar_nav` / `radar_song` / `radar_singer` 选择器**（没有现场 DOM 证据就改选择器 = 猜测）。
- 测试 `tests/test_radio_seam.py`：
  - 既有超时用例断言改为 `RADAR_PAGE_READY_TIMEOUT`（随常量 30s）；`_RadioHandlerFake` / `_driver` 支持注入 `driver` 与 `observability`；
  - 新增 `test_radar_timeout_records_page_source_summary_and_artifact`（超时摘要日志 + XML 落盘 + `artifact.page_source` 事件）；
  - 新增 `test_radar_timeout_reports_missing_page_source_without_masking_failure`（无 driver 时照常 failed 且日志说明取证缺口）。

---

## 3. 测试结果

- 定向：`uv run pytest tests/test_seat_panel_driver.py tests/test_radio_seam.py -q` → **111 passed in 34.12s**。
- 相关回归：`uv run pytest tests/test_seat_use_cases.py tests/test_seat_panel_delegation.py tests/test_seat_observation.py tests/test_seat_subsystem_consolidation.py tests/test_seat_panel_reader.py tests/test_qqmusic_ui_driver.py tests/test_username_identity_resolution.py -q` → **213 passed in 28.40s**。
- 全量：`uv run pytest -q` → **3364 passed in 342.27s（5:42）**。
- Lint：`uvx --python 3.13 --isolated ruff check <changed files>` 仍报仓库既有规则（BLE001/UP006/UP045 等）大量存量告警；新增代码沿用周围 `except Exception` 的取证兜底写法，未做无关格式化/重构。

---

## 4. 未验证项与残余风险

### 未验证项（**不得写成已修复/已验证**）

1. **P1 真机路径未验证**：`accompany_user` 重绘退避未在真机复现（14:10:34 是单次事件，当前 15:xx 无复现条件）；仅有单测/Fake 覆盖「单次/连续 stale 重试成功」「持久 stale 返回可读扫描失败」。需下一轮巡检关注 14:10 类窗口是否再现 `snapshot_desks:166` + `Error accompanying user`。
2. **P2 根因未确证，改动属防御性收敛 + 可观测性增强**：15s → 30s 只是给慢渲染留余量，没有真机证明 12-21 的雷达页是在 15–30s 之间才就绪；也没有证明 `radar_nav.click()` 确实切页。下一次 `/radio radar` 失败时，`radar_timeout_page_source.xml` 与 WARNING 摘要才能确认根因（页面 package、`刷歌` / `bottom_action_btn_comment_btn` 是否存在、可见文案）。
3. **未做真机复验**：任务纪律禁止部署/重启/向机器人投递命令，`timers_running=false`（用户 15:15:12 主动 `/timer stop`，未代为恢复），15:00 定时未再执行，P2 无真机执行样本。
4. **run68 资料页收尾路径**：未改动，也未新做真机验证；改动仅在其下游 `accompany_user` 座位扫描处，且保留「展开 → 扫描 → 收起」时序。

### 残余风险

- **P1 持续重绘超过退避窗口**：最坏情况（3 次快照尝试 + 2 轮重新展开重扫）仍持久 stale 时，`/seat` 会返回可读错误 `座位桌位节点持续被界面重绘，未能读取桌位` 而非 Traceback；命令仍失败，但不再崩溃/刷 E 级 Traceback。
- **P1 其它 raw stale 调用点**：`scroll_to_row` / `is_desk_interactable` / `tap_point` 经 `seat_panel_driver._desk_bounds` / `seat_panel_reader._desk_bounds` 直接读 raw 元素时仍可能抛 stale（本次未在证据路径上出现，未改）；如后续 Traceback 出现在这些方法，应按同一边界策略处理。
- **P1 `_desk_registry`**：本次在 stale 重试时清理了本批过期句柄；其它路径的过期句柄仍按既有 `>256` 清空策略处理。
- **P2 若根因是「点击未切页」**：30s 等待无法修复，会演变为每次命令约 60s（2 次尝试各 30s）后失败；下次失败现场（XML/摘要）可直接区分「停在首页」还是「雷达页已渲染但选择器不匹配」，再决定是否在 `_radio_radar_trigger` 后校验页面或更新选择器。
- **P2 命令耗时**：超时 15s→30s 后，两次尝试都失败时命令耗时由约 30s 增至约 60s；`radio` 为 15:00 定时/静默命令，影响可接受。

### 建议下一轮（观察项，未动）

- 下一轮巡检重点核对：15:00 `/radio radar` 是否成功；若失败读取 `artifacts/<run_id>/radar_timeout_page_source.xml` 与 `Radar page did not become ready ... evidence:` WARNING 定根因。
- 本轮观察项（`No occupant for seat N`、`close_button_1` 兜底等待、`Failed to find greet button`、`soul_webview` stale、`打不开在线用户抽屉`、`play_mode_key drift`、`chat_backfill 达到最大滑动次数`、`/skip` 业务拒绝重试）维持原判定，不建议本轮处理。

---

## 5. 提交信息与 PR 草案

### 建议的 squash 提交标题

`fix(seat): 座位桌位重绘退避重试并补齐雷达页超时取证`

### 建议的 PR 标题

`fix(seat): 座位桌位重绘退避重试 + 雷达电台超时放宽与现场取证（run69 P1/P2）`

### 建议的 PR 正文草案

```markdown
## 概要

修复 run69 巡检裁定的 2 个必修项（本轮无关联 issue）：

1. **P1（`accompany_user` / `/seat` stale `userRoot`）**：`SeatPanelDriver.snapshot_desks()` 原先仅 2 次尝试且 stale 后无退避立即重读；座位面板展开后连续重绘时第二次仍 stale 并抛给 `accompany_user`，造成 `Traceback` E 级日志与命令 `success=false`。
   - 重试次数 2 → 3，每次 stale 前 `PANEL_SETTLE_SECONDS`（0.5s）退避再 `_find_raw_desks()` 重找；
   - 清理重试批次在 `_desk_registry` 的过期句柄；
   - 持久 stale 不再抛异常：记可读 `last_failure_reason` 并返回空快照，`expand_and_find_desk_snapshots()` 最多重新展开重扫 2 轮后返回空，`accompany_user` 按扫描失败返回可读错误（无 `Traceback` E 级）；仅最终失败记 WARNING，恢复重试只记 DEBUG。
2. **P2（`/radio radar` 15s 超时，根因未确证）**：`RADAR_PAGE_READY_TIMEOUT` 15s → 30s（历史成功样本 6–16s，15s 余量太薄）；超时时记录 `page_source` 摘要（package / 关键 marker / 可见文案片段）并写入 `artifacts/<run_id>/radar_timeout_page_source.xml`（`artifact.page_source` 事件，注入 `Observability`），为下次失败确证「慢渲染 / 未切页 / 选择器改版」提供现场。**未修改任何选择器**（无现场证据不改）。

## 改动文件

- `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py`
- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py`
- `src/ushareiplay/bootstrap/container.py`
- `tests/test_seat_panel_driver.py`
- `tests/test_radio_seam.py`
- `docs/patrol/run69-fix-report.md`

## 测试

- `uv run pytest tests/test_seat_panel_driver.py tests/test_radio_seam.py -q` → 111 passed
- 相关回归 213 passed
- 全量 `uv run pytest -q` → 3364 passed

## 未验证项

- P1 真机路径未验证（单测/Fake 覆盖重绘恢复与持久 stale 可读失败）。
- P2 根因未确证，15s→30s 为防御性收敛；未做真机复验（`timers_running=false` 由用户关键字停止，未代为恢复）。
- 未改动 run68 已验证的资料页收尾路径及本轮全部观察项。

本轮无关联 issue（不 Closes 任何编号；run69 巡检四条 issue/PR 只读查询均为空）。
```
