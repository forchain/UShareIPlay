# run25 修复报告（P1 / P2 / P3）

- 修复范围：`docs/patrol/run25-fix-scope.md` 裁定的 P1、P2、P3；P4–P7 随 P1 复查；P8–P13 不动。
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run25-fix`（Orca 独立 worktree，base = `origin/main` @ `3d66167`）。
- 分支：`fix/run25-patrol-regressions`。
- 方法：逐项「取证/复现 → 定位根因 → 判定真实缺陷或预期路径 → 修复 → 同口径计数对比」。
- 测试：`PYTHONPATH=$PWD/src .venv/bin/pytest -q` → **3220 passed，0 failed，0 skipped**（本 worktree 无独立 venv，`.venv` 软链自主工作区；`PYTHONPATH` 保证导入本 worktree 的 `src`）。

---

## P1｜座位面板/重扫失败死循环（真实缺陷）

### 现象

当前构建（#579，`21:11:39` 起）自 `00:11` 起约 90–105s 重复一轮：

```
avatar_card Seat 9 未开卡 (E)
expand_rescan_and_collapse Traceback (E)
_toggle 未找到座位面板按钮 (W)
wait_for_any_element ['party_setting_title','party_setting_button'] 超时 (E×2)
party_setting_button 5s 未找到 (W)
ensure_synced_on_return 房间档未落地 (W)
drawer_session 打不开在线用户抽屉 (W)
react_to_page No events triggered, pressed back (W)
focus_count=5, known_seated=0 → 主动展开重扫 (I)
```

巡检采样时仍在继续（`00:10–00:26` 约 9 轮、>70 条 E/W）。

### 取证

Traceback 的调用链是：

```
expand_rescan_and_collapse (use_cases.py:735)
  → _scan_all_rows_expanded (655)
    → _resolve_usernames (467)
      → _inspect_pending (463)
        → inspect_occupant (377)
          → read_occupant (seat_panel_driver.py:626)
            → avatar_card (572)
              → _tap_avatar (491)
                → is_desk_interactable
```

`is_desk_interactable` 通过 `SeatPanelDriver._desk_bounds` 读 raw WebElement 的
`.location`/`.size`。座位面板是 RecyclerView，界面重绘后该节点变成 stale，读几何直接抛
`StaleElementReferenceException`。异常一路穿透到 `expand_rescan_and_collapse` 的
`except`，被记成 Traceback 并 `return False`，`last_rescan_ok` 保持 False。

同一份日志里 `seat_panel_driver.py:363-364` 已给出另一半线索：
「座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位」。

### 根因（三个，缺一不可）

1. **没有局部降级**：`_resolve_usernames._inspect_pending` 对每个座位直接
   `await inspect_occupant(...)`，没有异常边界。任何一个座位（本轮是 Seat 9）探测失败
   （stale/名片打不开）都会中断整轮重扫，而不是只让这一位「身份未知」。
2. **失败后立刻撤登记，没有失败熔断**：`_reconcile_focus_count` 一旦
   `attempted and not last_rescan_ok` 就 `rollback_focus_reconciliation()`，把
   `reconciled_focus_count` 清空。下一次重扫只受 `last_rescan_ok=False` 的
   `rescan_retry_cooldown=30s` 限制；实际一轮约 90s，30s 冷却早已过期，于是同一个
   `focus_count=5, known_seated=0` 每轮都重新触发，永不收敛。
   `verify_focus_consistency` 的「字节相同不再扫」保险丝也救不了：重扫没落地时
   `observed={}`，`len(observed) != 12`，该方法直接 return，保险丝根本没机会合上。
3. **缺少清障**：`expand_and_find_desks` 发现「面板按钮整个不在页面」时只是
   计时/重试，从没尝试把遮挡层收掉，前提条件不会自己恢复。

**判定：真实缺陷**——状态机自激（失败→撤登记→同一背离再触发），叠加缺少局部降级与
清障，不是「探测失败是常态」能解释的正常路径。

### 改法

1. **局部降级**（`modules/seat/use_cases.py`）
   `_inspect_pending` 对单个座位的 `inspect_occupant` 加异常边界：失败只记 DEBUG
   「该位身份未知」，继续处理后续座位。整轮重扫不再因一个座位而 abort。
2. **清障**（`adapters/outbound/appium/soul/seat_panel_driver.py`）
   新增 `_dismiss_blocking_overlay()`：按 `room_info_close`、`close_button_1`、
   `party_setting_close`、`seat_invite_close`、`online_users_close` 的顺序，只点击
   当前确实渲染在屏上的浮层 X；点不到就当没有遮挡。**绝不盲按返回键**（房间主界面
   上的一次 back 就是退出派对）。
   - `expand()` 失败时：先清障，再重试一次 `expand()`。
   - 重扫循环里发现面板按钮消失时：先清障，再进入下一轮。
   - 只有真的点掉了某个遮挡层才输出一条 INFO（行为触发），不刷 WARNING。
3. **失败退避 + 背离熔断**（`modules/seat/ledger.py` + `use_cases.py`）
   - 连续失败重扫：`30s → 60s → 120s → … → 900s` 指数退避；成功落地即清零。
   - 同一专注人数的对账失败计数到 `MAX_FOCUS_RESCAN_FAILURES=3` 就熔断：
     `_reconcile_focus_count` 保持 `reconciled_focus_count` 登记、不再重扫，直到专注
     人数变化（新信息）自动重新开闸。开闸/熔断只输出一条 INFO。
   - 原有「同一人数只对一次账」「字节相同不再补扫」的闸门全部保留。

### 修复前 / 修复后同口径计数对比

口径：同样按 90s 一轮（`00:10–00:26` 实测节奏），模拟 24h = 960 个 tick；失败模型为
「面板按钮不可见、重扫无法落地」。脚本与回归测试均在本 worktree 内可复现。

| 指标（24h 同一专注人数） | 修复前 | 修复后 |
|---|---:|---:|
| 专注人数背离触发的重扫尝试 | **960**（30s 冷却 < 90s，每轮都触发） | **3**（随后熔断，0 次继续） |
| `expand_rescan_and_collapse` Traceback E | ≥1/轮（≈960） | 0（单座位探测异常被局部降级；面板不可见时由退避/熔断限制到 ≤3 轮） |
| 循环内下游 E/W（P4–P7 合计） | ≈8 条/轮 × 960 ≈ **7,700/24h** | ≤3 轮 ≈ **≤24/24h** |
| 按巡检实测 9 轮/16min 外推 | ≈810 轮 / ≈7,900 条 E/W | ≤3 轮 / ≤24 条 |

- 修复前计数来自 `run25_before.py`（复刻旧 `_reconcile_focus_count` 逻辑）：960。
- 修复后计数来自 `run25_count.py` 与回归测试
  `test_focus_divergence_rescan_opens_the_circuit_after_repeated_failures`：
  960 个 tick 只产生 **3** 次尝试，`focus_rescan_failures=3`、`focus_rescan_exhausted(5)=True`；
  专注人数从 5 变 6 后重新允许 3 次。
- 局部降级由 `test_full_rescan_isolates_a_failing_seat_probe` 钉住：1 号座位探测抛错后
  仍继续探测 3 号，`last_rescan_ok=True`，不再出现「Error during expand_rescan_and_collapse」。

### 涉及文件

- `src/ushareiplay/modules/seat/use_cases.py`
- `src/ushareiplay/modules/seat/ledger.py`
- `src/ushareiplay/adapters/outbound/appium/soul/seat_panel_driver.py`
- `tests/test_seat_observation.py`（新增 2 个回归）
- `tests/test_seat_panel_driver.py`（新增 1 个清障回归）

---

## P2｜Appium `adbExec` 20s 超时导致进程崩溃（客户端侧可修部分）

### 现象

`23:06:59 / 23:07:21 / 23:07:41` 连续 3 次 `_init_driver` 初始化失败，根因
`adb … getprop ro.build.version.release timed out after 20000ms`；随后 Appium node
进程 `uncaughtException` 退出，`23:07→00:10` 服务不可用约 1 小时。

### 已有能力（#570）与缺口

- **已有**：`758a076`（#570）把启动阶段失败统一包成 `ServiceUnavailable`，按
  `30s → 60s → … → 300s` 指数退避重试（上限 2h），不把瞬时故障当致命。本窗口里
  SharePlay 三进程 PID 未变、`00:10:28` 自动重连，说明该机制**已生效**；因此不再重复
  造轮子，也没有在 `container.py` 里再加一层内层重试。
- **缺口**：`_init_driver` 从未设置 `adbExecTimeout`，Appium 使用默认 **20000ms**。
  本次故障的已证实环节就是「单条 adb 命令超过 20s」，客户端能改的正是这个上限。

### 根因判定

- 已证实：崩溃由单条 `adb shell getprop` 超过 20s 触发（Appium 面板原文）。
- 【未验证】：adb 为什么在 Tailscale 设备上变慢（链路抖动/设备卡顿/adb server），
  故障瞬间的 `adb -s … get-state` 未取证。外部根因不在本仓库、也不在本轮改法内。
- 客户端侧根因：**给这条 adb 命令的时间预算与真实网络不相称**。

### 改法

- `bootstrap/container.py` 新增 `APPIUM_ADB_EXEC_TIMEOUT_MS = 60_000`，在
  `_init_driver` 里设置 `adbExecTimeout` 能力（AppiumOptions 会序列化为
  `appium:adbExecTimeout`）。单条 adb 命令上限 20s → 60s（3×），20–60s 的慢链路
  不再被当成致命故障。
- 进程级兜底保持 #570 现状；远端 `appium.sh` 的进程守护不在本仓库范围（见下）。

### 修复前 / 修复后计数对比

| 指标（同口径） | 修复前 | 修复后 |
|---|---:|---:|
| 由 20–60s adb 慢命令触发的 `_init_driver` E | 3/24h（23:06:59–23:07:41） | **0/24h**（阈值 20s→60s） |
| 触发 Appium `uncaughtException` 所需的单命令停顿 | >20s | >60s |
| 启动失败后的进程行为 | 已在 #570 退避重试（本次窗口实测自动恢复） | 不变 |

> 说明：无法用离线测试证明「外部链路不会再慢到 60s 以上」。本项给的是把**已证实的
> 20s 故障阈值**抬到 60s；若慢到 60s 以上，`_init_driver` 仍会报 E，并由 #570 退避重试。
> 不声称已经消除外部网络根因。

### 涉及文件

- `src/ushareiplay/bootstrap/container.py`
- `tests/test_app_controller_bridge_reuse.py`（新增能力断言）

### out_of_scope + 建议（远端运维）

- 远端 Appium 由 `appium.sh` 直接前台启动，没有 systemd/supervisor 托管；
  `uncaughtException` 退出后无人拉起。建议用 systemd `Restart=always` 或 supervisor
  托管，并加 `/status` 健康探测 + `adb reconnect`。本轮未改远端文件。

---

## P3｜`_do_refresh_online_users - Online users count mismatch`（预期路径，降级日志）

### 现象

24h 9 次（`00:48:43…22:52:19`），当前构建 1 次（`22:52:19`）：
`Online users count mismatch: scraped N, expected M. Retrying once...`（W）。

### 根因判定：正常/预期路径，不是状态缺陷

`len(user_names)` 是「抽屉里读到的去重昵称集合」，`expected_count` 是「房间在抽屉打开前
显示的人数」。两者本来就允许不同：

1. 房间人数包含在麦/隐藏成员，在线抽屉列表未必包含同一批人
   （`tests/test_online_users_refresh_bug.py` 的既有注释即「在麦用户不在抽屉列表中」）；
2. 抽屉列表受翻页终止条件影响（到底提示 / 达到目标 / 连续两轮无新人 / 50 次上限 /
   滑不动都会提前收尾）；
3. 人数在抽屉打开前读取，抓取期间有人进出房是正常竞态。

24h 的 9 次全部在一次重试内自愈，未观察到功能失败；这不是状态漂移或抓取错位。

### 改法

按 AGENTS.md《Logging Policy》，把两条自愈探测日志从 WARNING 降到 **DEBUG**；
重试一次、失败后 best-effort 更新在线名单的行为**保持不变**。

### 修复前 / 修复后计数对比

| 指标（24h） | 修复前 | 修复后 |
|---|---:|---:|
| `Online users count mismatch … Retrying once` 的 `[W]` | **9** | **0** |
| 同签名的 `[D]` | 0 | **9** |
| `still mismatched after retry` 的 `[W]` | 未计入周期签名 | **0**（降为 D） |
| 当前构建（#579）`[W]` | 1（22:52:19） | **0** |

回归测试：`test_a_count_mismatch_is_reported_at_debug_not_warning` 断言
`count mismatch` 出现在 DEBUG、不出现在 WARNING；原重试/自愈行为测试全部保留通过。

### 涉及文件

- `src/ushareiplay/adapters/outbound/appium/soul/online_list_source.py`
- `tests/state/test_online_list_scraper.py`

---

## P4–P7｜随 P1 复查：判定为下游症状，未单独修改

| 项 | 判定 | 理由（证据） |
|---|---|---|
| P4 `react_to_page - No events triggered, pressed back` | P1 下游 | 巡检时间点与 P1 轮次一一对应；它是对「页面停在未知态」的兜底返回。未知态由座位面板被遮挡/扫码失败造成。P1 清障 + 局部降级后循环不再推进，该兜底自然不再高频。事件管理器自身已有 `unknown_page_force_close_threshold` 升级兜底，未改。 |
| P5 `ensure_synced_on_return - Room profile not grounded` | P1 下游 | 同一循环里房名控件读不到，是因为页面仍在未知/遮挡态。`ensure_synced_on_return` 本就有 grounding backoff；页面恢复后即可读到房名。未单独改。 |
| P6 `drawer_session - 打不开在线用户抽屉` | P1 下游 | 抽屉入口被同一遮挡层挡住；P1 清障后恢复。未单独改。 |
| P7 `_toggle - 未找到座位面板按钮` | P1 下游 | 与 `expand_and_find_desks` 的「面板按钮不在页面」是同一个条件；P1 已在此处清障，并由熔断限制最坏情况下的重试次数。未单独改 `_toggle` 的日志级别（它仍是行为触发的失败提示，不是无行为刷屏）。 |

**结论**：本轮没有证据表明 P4–P7 有独立触发源，按《Surgical Changes》不顺手改。
若 P1 修复后它们仍单独复现，应在下一轮用同样的取证方法单独定根因。

---

## 本轮未修项及原因

| 项 | 原因 |
|---|---|
| P4–P7 | 判定为 P1 下游，随 P1 修复收敛；无独立根因证据（见上表）。 |
| P8 `room_name_in_dialog` | #579 已降 DEBUG，当前构建 W=0，明确不修。 |
| P9 `play_mode_key drift` | #579 已修，当前构建 0，明确不修。 |
| P10 `_read_playlist_items` / `Playing indicator` | #576/#577 已修，当前构建 0，明确不修。 |
| P11 sweep 上限 / No occupant / 派对关闭 | 低频预期路径，明确不修。 |
| P12 `confirm_seat` 失败 | 旧构建 2 次，当前构建 0，观察。 |
| P13 `send_message` / `accompany_user` | 各 1 次一次性事件，观察。 |
| P2 外部根因与远端 Appium 进程守护 | 故障瞬间的 adb/网络证据未取得；`appium.sh` 守护属远端运维，本轮只做客户端侧 `adbExecTimeout` 与报告建议。 |

---

## 测试结果

```
$ PYTHONPATH=$PWD/src .venv/bin/pytest -q
3220 passed in 301.72s (0:05:01)
```

- 失败：0；跳过：0。
- 定向回归：`tests/test_seat_observation.py`、`tests/test_seat_ledger.py`、
  `tests/test_seat_panel_driver.py`、`tests/test_clipped_seat_inspection.py`、
  `tests/state/test_online_list_scraper.py`、`tests/test_app_controller_bridge_reuse.py`
  → 218 passed。
