# 巡检修复报告 — run 21（N1 + N2）

- 任务：修复 run 21 协调者判定的两项既有遗留面（见 [run21-patrol-report.md](run21-patrol-report.md) §7）
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run21-fix`
- 基线：`main` @ `ff85aeb9`
- 分支：`fix/run21-playlist-stale-and-confirm-seat`
- 日期：2026-12-12
- 远端只读取证：`herdr --machine ushare-play-103 pane run w1:pC ...`（全部为 `grep` / `sed` 读日志，未重启服务、未改远端文件、未 push）
- 日志窗口：`/home/tony/github.com/forchain/logs/`，当前构建 `UShareIPlay.log`（02:11:03 起）及 24h 内轮转文件

---

## N2（fixed）—— 整点歌单刷新的 `_read_playlist_items:87` 重复 WARNING

### 根因

`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py:60` 的 `_read_playlist_items` 先一次性
`find_elements('playlist_item_container')` 拿到整批行句柄，再逐行读子 `TextView` 文本。整点是定时
`:playlist`：点「全部播放」后队列面板打开、播放开始，QQ 音乐播放队列（RecyclerView）在读取期间自动
滚动/重绘，早先拿到的行句柄失效；每一次 stale 都被 catch 成一条 `WARNING Error getting song/singer text`
并 `continue` 丢掉该行。

真机日志证明「读取窗口内确实发生了重绘」：

```text
12-12 08:00:30 [D]wait_for_element:52 - Found  element: playlist_item_container
12-12 08:00:40 [W]_read_playlist_items:87 - Error getting song/singer text, 7
12-12 08:00:40 [W]_read_playlist_items:87 - Error getting song/singer text, 7
12-12 08:00:40 [W]_read_playlist_items:87 - Error getting song/singer text, 7
12-12 08:00:41 [W]_read_playlist_items:87 - Error getting song/singer text, 7
12-12 08:00:45 [I]get_playlist_info:574 - Found 2 songs in playlist
```

一次读取跨越 15 秒（08:00:30 → 08:00:45），4 行句柄在期间失效，最终只读到 **7 首中的 2 首**（不是报告
里估计的 4~7 首，08:00 这次实际更差）。07:00 同一模式：07:00:31 找到容器，07:00:42–43 四条 WARNING，
07:00:54 滑动后第二次读取（新句柄）没有 stale、读到 6 首 —— 说明重绘是一次性的，重找新句柄即可恢复。

### 改动

`qq_music_handler.py`：

- `_read_playlist_items`（:60）改为逐行读取；某行抛 `StaleElementReferenceException` 时，**即用即查**，
  用 `self.element_finder.find_elements('playlist_item_container')` 重找一份新行句柄，按同一序号补读该行。
  一次刷新只重找一份新列表（`refreshed_items` 复用），不会逐行重扫。
- 新增 `_read_playlist_item`（:90）：保持原有 `歌名 - 歌手` 拼接/归一化语义，只把 stale 异常向上抛出供重试。
- 新增 `_read_playlist_item_at`（:81）：序号越界或重找后仍 stale 时跳过该行，只记 DEBUG。
- 删除按行刷屏的 `WARNING Error getting song/singer text, N`。恢复成功时不输出日志；只有重找后仍读不出
  的异常行才留一条 DEBUG（非 INFO/WARNING 刷屏频道）。

### 验证

新增回归测试 `tests/test_qq_music_playlist_info.py`：

- `test_read_playlist_items_refetches_rows_that_went_stale`：首行正常、次行 stale，重找后按位补读，
  结果仍为两首完整条目，且 **0 条 WARNING**。
- `test_read_playlist_items_refetches_the_list_only_once_per_pass`：两行 stale 只触发一次
  `find_elements('playlist_item_container')`。
- `test_read_playlist_items_skips_a_row_still_stale_after_refetch_without_warning`：重找后仍 stale
  时跳过该行，不产生 WARNING。

```text
$ uv run pytest tests/test_qq_music_playlist_info.py -q
11 passed in 0.24s
```

### 残余风险

- 队列若在「重找之后」再次重绘，该行会被跳过（DEBUG），条目数可能少 1~2 首；不会失败整条播放。
- 同一函数里的 `get_playlist_info:569 Playing indicator invisible`（读取 `playlist_current` / 首行几何时
  stale）是另一处一次性 stale：24h 内 3 次整点刷新只出现 1 次（06:00），不是本轮点名的重复告警，
  本次未改动；若后续仍偶发，可按同一「重找一次」策略单独处理。
- 本次未在真机重跑整点刷新（禁止重启/操作远端），验证以日志证据 + 单元回归为主；下一轮 06/07/08 点
  可直接用 `grep -c '_read_playlist_items' UShareIPlay.log` 观察该 WARNING 是否归零。

---

## N1（fixed）—— `confirm_seat:653` 找不到确认按钮

### 根因（代码 + 日志证据）

触发路径固定为 **陪座**：`accompany_user`（`use_cases.py:1551`）→ 找到目标用户所在座位 → 读取同桌另一侧
座位 → `_take_seat` → `take_seat_by_element` → `click()` → `confirm_seat()` 等 `tvOperation` 10 秒超时
（`seat_panel_driver.py:647`，ERROR 在 :653）。

根因是：**要点的「空座」其实是机器人自己（群主）已经坐着的座位**。

- `accompany_user` 只依据本次 DOM 扫描的 `DeskSnapshot`（`_collect_desk_info`）判断相邻位是否为空。
- 真机上群主自己的座位读不出 `leftClState` / rank / label 之类占座证据，扫描把它判成空座
  （`other_seat["occupied"] == False`），于是代码去点自己已坐的座位。
- 在 Soul 里点自己的座位只会打开个人名片（页面切走），不会出现「上座」确认按钮，因此 `confirm_seat`
  必然 timeout；随后 `is_expanded` 读不到面板按钮、`react_to_page` 按返回退出「unknown page」，与日志
  完全吻合。

24h 内 8 次 `Failed to find confirm button`（每文件 1 次 E + 1 次静默提示），逐一取上下文核对，**8/8**
命中的目标座位都是命令结束后 `_log_seating_layout`（观察账本）里的 `群主(Joyer)` 座位：

| 时间（CST） | 日志目标 | 目标号位 | 命令后账本 |
|---|---|---|---|
| 12-11 07:49:24 | desk 6 left | 11 | `[11号: 群主(Joyer)]` |
| 12-11 08:48:20 | desk 5 left | 9 | `[9号: 群主(Joyer)]` |
| 12-11 10:47:19 | desk 5 left | 9 | `[9号: 群主(Joyer)]` |
| 12-11 11:38:06 | desk 5 left | 9 | `[9号: 群主(Joyer)]` |
| 12-11 12:34:00 | desk 5 left | 9 | `[9号: 群主(Joyer)]` |
| 12-11 15:53:58 | desk 5 left | 9 | `[9号: 群主(Joyer)]` |
| 12-11 20:11:32 | desk 6 left | 11 | `[11号: 群主(Joyer)]` |
| 12-12 08:59:14 | desk 6 left | 11 | `[11号: 群主(Joyer)]` |

反证（同一条陪座路径成功时，相邻位不是群主座）：12-11 17:34:35 `Sitting next to 𝐎𝐫𝐞𝐨 at desk 5, left side`
→ 17:34:36 立即找到 `confirm_seat` 并成功；17:36:12 的布局显示群主在 `1号`、Oreo 在 `10号`，即 9 号位确实
空着。说明失败并非按钮选择器或超时太短，而是「点了一个不该点的、已由自己占着的座位」。

### 改动

`src/ushareiplay/modules/seat/use_cases.py`：

- 新增 `_owner_holds_seat(seat_number)`（:1153）：读观察账本 `obs.ledger.slots[seat_number]`，仅当该号位
  `occupied and is_owner` 时返回 True。账本由观测流程持续维护，是「群主坐在哪」的权威来源。
- `accompany_user`（:1635）在点击相邻位之前加一道判断：若相邻位是群主自己的座位，**不点击**，直接返回
  `{"success": "Already sitting next to <目标>"}`（目标就在同桌另一侧，机器人确实已经陪在旁边）。
  该判断放在 `other_seat["occupied"]` 之后，不影响原本「相邻位被他人占用」的分支。
- 不改超时、不吞异常、不放宽按钮判定；只是避免执行一次注定超时的无效点击。

### 验证

新增回归测试 `tests/test_username_identity_resolution.py`：

- `test_accompany_user_does_not_click_the_owner_seat_read_as_empty`：DOM 把左座读成空座，但账本记录 1 号位
  为 `群主(Joyer)`；断言返回 `Already sitting next to` 且 `left_seat` **未被点击**（即不会再走
  `confirm_seat` 10 秒超时路径）。
- 原有用例 `test_accompany_user_matches_avatar_shown_on_seat` 仍通过：账本没有群主占位时，正常点击空座入座。

```text
$ uv run pytest tests/test_username_identity_resolution.py tests/test_seat_panel_delegation.py \
      tests/test_seat_accompany_full_desk.py tests/test_seat_use_cases.py -q
36 passed in 6.35s
```

### 残余风险

- 修复的是「决策使用了错误读数」：群主自己座位的 DOM 占座证据盲区仍在。修复依赖观察账本的
  `is_owner` 槽位；若账本丢失群主座位记录（例如观测尚未跑过、账本被 clear），仍可能回退到旧行为。
  这不影响常见运行态 —— 8/8 失败发生时账本都已知道群主在哪。
- 返回语义从「尝试上座」变为「已陪在旁边」：若机器人账本记录过期、实际并未坐在该位，用户会看到
  success 但位置未变。相对原来的 10 秒 ERROR + 页面被切走，这是更小且可自愈的偏差。
- 本次未在真机上重放一次失败的 `:seat 3 <用户>`（禁止操作远端房间）；结论基于 8 次现场日志与 1 次同路径
  成功对照。

---

## 测试汇总

```text
$ uv run pytest tests/test_qq_music_playlist_info.py -q
11 passed in 0.24s

$ uv run pytest tests/test_username_identity_resolution.py tests/test_seat_panel_delegation.py \
      tests/test_seat_accompany_full_desk.py tests/test_seat_use_cases.py -q
36 passed in 6.35s

$ uv run pytest -q
3201 passed in 286.60s (0:04:46)
```

## 改动文件

- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py`（N2）
- `src/ushareiplay/modules/seat/use_cases.py`（N1）
- `tests/test_qq_music_playlist_info.py`（N2 回归）
- `tests/test_username_identity_resolution.py`（N1 回归）
- `docs/patrol/run21-fix-report.md`（本报告）
- `docs/patrol/run21-patrol-report.md`（巡检报告，工作区既有未提交文件，一并提交；§1~§6 未改）

## 未解决问题

- `get_playlist_info:569 Playing indicator invisible`（同族一次性 stale，24h 1 次）保持原样，见 N2 残余风险。
- N1 的群主自己座位 DOM 读数盲区（账本已兜住常见路径），若后续仍出现，应优先补 DOM 占座证据而不是再加超时。
- 未 push / 未开 PR / 未合并 / 未部署 / 未重启任何远端服务，按要求留在本地分支。
