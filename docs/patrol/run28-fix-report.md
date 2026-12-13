# run28 修复报告（N1：chat.log 跨路径回声）

- Run id：`run_15a74339a5a2`；本轮 task：`run28 修复`（`task_70d93286f4b9`）；dispatch：`ctx_3d6f1180633b`。
- worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run28-fix`；分支：`fix/run28-patrol-regressions`；base：`origin/main` = `17f30ac`。
- 修复范围：仅 N1（chat.log 中同一条自身消息/系统通知被落盘两次）。服务运行侧（P1/P2/P3、run24、#576/#577、`close_button_1`、seat10 `No occupant`、`verify_focus`、`greet`、`input_box`）**均未改动**。

---

## 0. 与协调者/巡检报告口径的出入（重要）

- 协调者的修复边界与巡检报告把 N1 的根因假设为「**补漏路径** `_scan_missed_history` 的锚点/去重键与实时路径格式不一致，导致 `_backfilled` 未命中」。
- 本轮用远端 `chat.log` + `UShareIPlay.log`（herdr 面板只读取数）+ 本地 `observe()` 复现，**该假设未获证据支持**：重复行的第二次落盘发生在 `chat_backfill` **release 之后**（实时路径），而不是补漏扫描内部。
- 实际根因（【已证实】，见 §1）是：**补漏滚动并 `send_message("")` 回底后聊天窗口重排，下一次实时 `observe()` 把一段已派发过的旧行（机器人自身气泡 / 系统通知）重新判为 `new_lines`（`missed=False`），`dispatch_intake` 实时路径又原样落盘一遍。** 账本里由「实时自己」记下的行不受 `_is_backfill_echo` 拦截，于是产生重复。
- 因此本轮在协调者给的两条路里选择 **路线 (b) 的等价实现，但落在证据指向的实时派发缝**：对实时再次送回、且已在跨轮次账本中的**自身消息 / 无发送者包裹的系统通知**跳过重复落盘。普通用户发言（带 `souler[...]说：` 包裹）的重复仍照常派发，语义不变。

---

## 1. 根因与证据（N1）

### 1.1 证据（远端 `UShareIPlay.log`，只读取数）

`docs/patrol/run28-patrol-report.md` §5.2 的 4 条严格跨路径回声，逐条在服务日志里可见「第二次落盘紧跟 `chat_backfill` 释放之后」：

```
11:01:28 [I] dispatch_intake:354 - Own message skipped: souler[Joyer]说：Updating topic to Western Music   # 实时首次
11:03:14 [D] acquire:95  - [ui_lock] acquired: chat_backfill
11:03:14 [D] _scan_missed_history:551 - last_chat=兴趣主题已更换为「Western Music」
11:03:20 [D] acquire:101 - [ui_lock] released: chat_backfill
11:03:22 [I] dispatch_intake:354 - Own message skipped: souler[Joyer]说：Updating topic to Western Music   # ← 重复（release 之后）
```

同一秒 `chat.log` 也出现两行：`souler[Joyer]说：Updating topic to Western Music` 与 `兴趣主题已更换为「Western Music」`。

- `chat_backfill` 的 `async with` 包裹了整个 `_scan_missed_history`（含 `dispatch`），所以补漏自身的落盘一定发生在 **acquire 与 release 之间**（`src/ushareiplay/modules/seat/use_cases.py:928`）。
- 11:03:22 的重复行在 **release（11:03:20）之后** → 必然是补漏之后的下一次**实时** `MessageContentEvent`（`message_content.py:66-82`）重新派发。
- 补漏会把锚点行 `兴趣主题已更换为「Western Music」` 自身排除（`scroll_anchor == stripped`），但重复里它也出现了 → 再次证明不是补漏路径。
- 12:14:58 / 12:18:48 的「标题已更新为: 冥想瑜伽」重复同样在 `chat_backfill` release（12:14:56 / 12:18:47）之后 1–2 秒。

### 1.2 复现（可确定性构造）

`MessageManager.observe()` 的窗口只有 3 行（`RECENT_MAXLEN=3`）。当窗口从 `[K1, K0, K2]` 重排为 `[K2, K1, K0]` 时，`_diff_against_window` 会把 `K2` 对齐到窗口尾部，并把其前的 `[K1, K0]` 当成新增行、且 `missed=False`：

```
prev=['K1','K0','K2'] contents=['K2','K1','K0'] -> new=['K1','K0'] missed=False
```

这与生产观测完全一致：`new_lines=[主题自身消息, 系统通知]`，`missed=False`（所以没有触发补漏，日志里也确无 11:03:22 的 `chat_backfill`），实时派发把它们再落一遍。

复现测试见 §3 的 `test_reordered_window_replaying_seen_lines_logs_once`（修复前 `chat.log` 计数为 2）。

### 1.3 影响面

仅 `chat.log` / 服务日志重复：自身消息重复走的是 `_is_own_message` 分支（`Own message skipped, not dispatched`，不派发、不入队、不重发）；系统通知是 `PLAIN_CHAT`（无命令、无事件副作用）。**无用户可见影响，无重复派发。**

---

## 2. 修复点（最小改动）

文件：`src/ushareiplay/adapters/inbound/runtime/message_manager.py`

- `dispatch_intake`（约 :349-355）：实时路径在 `_is_backfill_echo` 之后新增一道账本守卫；并把 `is_own` / `classify_chat_line` 提前到守卫前计算（均为纯函数，无副作用）。
- 新增 `_is_own_or_system_echo`（:505-516）：
  - 仅当 `strip_quoted_segment(content)` 已在本轮账本 `_backfilled` 中（即在 TTL / 容量内**已派发过**）；
  - 且是**自身消息**（`_is_own_message`），或 **`PLAIN_CHAT` 且无 `souler[...]说：` 包裹**（系统通知）时跳过。
- 守卫只在 `not from_backfill`（实时路径）生效；补漏路径仍由 `_scan_missed_history` 的 `known_chats` 去重。

为什么安全：

- 真实用户发言一律带 `souler[...]说：` 包裹；同一文本再次出现会被判定为「用户真的又说了一遍」，不拦截（既有 `test_live_repeated_line_is_dispatched_twice` 保持通过）。
- `COMMAND` / `KEYWORD_MENTION` / `GIFT_RECEIVE` / `USER_RETURN` / `USER_ON_MIC` 都不是 `PLAIN_CHAT`，或其文本带包裹，**功能派发路径完全不变**；本守卫只吞掉「无行为触发的 PLAIN 日志行」与「自身气泡」的重复落盘。
- 不新增日志、不引入新机制/双轨/降级/开关。

修复前（复现测试）`chat.log` 对同一条主题自身消息 / 系统通知各计 2 次；修复后各 1 次。

---

## 3. 新增测试

文件：`tests/test_chat_reobservation_dedup.py`（4 例；沿用 `chat_window` fixture 与 `MessageDispatch`）

| 用例 | 断言 |
|---|---|
| `test_realtime_reobservation_of_own_message_logs_once` | 同一自身气泡实时派发两次：只落一次 `chat.log`、只跳过一条 `Own message skipped` |
| `test_realtime_reobservation_of_system_notice_logs_once` | 同一系统通知实时派发两次：只落一次 |
| `test_realtime_repeated_user_line_is_still_dispatched_twice` | 真实用户重复同一句：仍派发两次（不误杀） |
| `test_reordered_window_replaying_seen_lines_logs_once` | 复现生产窗口重排 `[K1,K0,K2]→[K2,K1,K0]`：`delta.new_lines==(K1,K0)` 且 `missed=False`，经派发缝后每行只落一次 |

修复前 3 个用例红、用户重复用例绿；修复后 4 个全绿。

---

## 4. 测试结果

```
$ uv run pytest -q
3224 passed in 289.20s
```

- 全量：**3224 passed，0 failed，0 skipped**（run25 基线 3220 + 本轮新增 4）。
- 冒烟（run25 AC-SMOKE5 的 8 个离线冒烟文件：exit command / party invite room / room admin / prefix routing / playback use cases / playlist parser / qq music playlist info / config loader）：

```
$ uv run pytest -q tests/test_exit_command_migration.py tests/test_party_manager_invite_room.py \
    tests/test_room_admin_use_case.py tests/test_command_prefix_routing_characterization.py \
    tests/test_playback_use_cases.py tests/test_playlist_parser.py \
    tests/test_qq_music_playlist_info.py tests/test_config_loader.py
112 passed in 2.06s
```

- 定向：`tests/test_chat_reobservation_dedup.py` + `tests/test_chat_backfill_dedup.py` + `tests/test_self_message_guard.py` → **20 passed**。

---

## 5. 残留风险与未验证项

1. **>600s 的回声仍会重复一次**：账本 `BACKFILL_LEDGER_TTL_SECONDS=600` 是既有设计边界（防止误杀用户真实重复）。例如 `chat.log` 里 10:02:39 与 11:02:15 的两条 `标题已更新为: R&B`（间隔 3596s）属超 TTL 回声，本轮不处理；它不是巡检定义的「严格跨路径回声」（dt>600s）。扩大 TTL 会误杀真实重复，未做。
2. **精确 UI 重排顺序未在真机逐帧验证**：本地用 `[K2,K1,K0]` 构造复现（与服务日志 `new_lines=[K1,K0]、missed=False` 吻合），但真机上 `message_content` 列表为何重排（元素顺序抖动 / 半渲染）未逐帧取证【未验证】；修复以账本为准，不依赖具体重排顺序。
3. **补漏「锚点/去重键格式不一致」假设未证实**：本轮证据不支持该路径；若后续仍出现 dt<600s 的重复且账本已含该行，则说明另有路径绕过 `dispatch_intake`，需另立专项【未验证】。
4. **未做真机/真机日志回归**：本阶段按要求只做本地 worktree 修复，不部署、不连真机。

---

## 6. 改了什么 / 没改什么

**改了什么**

- `src/ushareiplay/adapters/inbound/runtime/message_manager.py`：新增实时路径「已派发的自身消息/系统通知」回声守卫（`dispatch_intake` + `_is_own_or_system_echo`）。
- `tests/test_chat_reobservation_dedup.py`：新增 4 个回归用例。
- `docs/patrol/run28-fix-report.md`：本报告。

**没改什么**

- 未改 `observe()` 的 diff 算法、`RECENT_MAXLEN`、`_backfilled` 的 TTL/容量语义。
- 未改补漏 `_scan_missed_history` 的锚点/去重逻辑。
- 未改命令/礼物/@群主/进退房/在线人数/座位面板等任何业务路径与日志级别。
- 未触碰 `close_button_1`、seat10 `No occupant`、`verify_focus`、`greet`、`input_box` 等本轮判定为「自愈/可接受」的签名。
- 未提交 `.commandcode/`；未开 PR、未合并、未部署。
