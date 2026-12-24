# UShareIPlay run75 巡检报告

- **轮次**：run75（Run `run_5da30fde05a1`，2026-12-24 09:17–09:28 CST）
- **远端构建**：`3081bc5ab72950b6a63ccbd7117f0fb38df09c11`（`fix(seat): 跳过邀请入座弹窗中读 text 时已失效的行 (#623)`，PID `1114429`/`1114463`/`1114466`，起于 `2026-12-23 21:28:57 CST`）
- **判定**：**A（进入修复链）**
  - 触发条件①（周期性/轮询驱动 WARNING/ERROR）：**命中** —— `_init_driver:474` 固定 ~25s 周期重复 **500 次**（`05:50:26 .. 09:17:43`），`events.jsonl` 产生 **2,030** 条非 INFO。
  - 触发条件③（可复现功能缺陷/行为异常）：**命中** —— Appium 停机 3h 27m 导致 **4 个整点 Timer 连续失败**（`06:00`, `07:00`, `08:00`, `09:00`），且房间用户 `Tate` 在 `09:21:30` 反馈「好像又没有声音了」。
  - 触发条件④（open `ready-for-agent` issue）：**未命中** —— 当前仓库 0 open issue / 0 open PR。
- **健康恢复**：已在 `w1:p1` 执行 `bash ./appium.sh` 拉起 Appium 并恢复手机 `adb` 连接；SharePlay **未重启**，于 `09:18:17` 自动重连成功，此后 10 分钟零 `_init_driver` 错误。

---

## 1. 日志文件 ↔ 构建映射与过渡文件说明

| 日志文件 | 字节数 | 时间范围 | 对应构建 / 归属 |
|---|---:|---|---|
| `UShareIPlay_2026-12-23_00-25-43.log` | 464,594 | `12-22 15:12:44 .. 12-23 00:25:43` | `ac66fe3`（早于 24h 窗口，排除） |
| `UShareIPlay_2026-12-23_16-37-27.log` | 451,427 | `12-23 00:26:28 .. 12-23 16:37:27` | `8c066ab`（含段 A/B 前半与 12-23 `12:00`/`15:00`/`16:00` Timer） |
| `UShareIPlay_2026-12-23_21-25-57.log` | 199,899 | `12-23 16:38:55 .. 12-23 21:25:57` | **`68764d8`（run74 PR #622，段 C-1）** |
| `UShareIPlay_2026-12-23_21-27-40.log` | 6,006 | `12-23 21:27:25 .. 12-23 21:27:40` | **过渡启动文件**（#623 部署前短暂重启，15s，`W=0 E=0 C=0 TB=0`） |
| `UShareIPlay.log` | 633,205（快照 2） | `12-23 21:29:37 .. 12-24 09:27` | **`3081bc5a`（PR #623，段 C，当前构建）** |

说明：两个过渡文件 `21-25-57.log` 与 `21-27-40.log` 已核实：`21-25-57.log` 是前一构建 `68764d8` 的完整运行段（C-1）；`21-27-40.log` 是 #623 部署切换期间的 15 秒过渡启动（仅 7 条 D / 72 条 I，无告警）。

---

## 2. 三段日志统计（截止 `12-24 09:18:00`）

| 段 | 时间范围 | D | I | W | E | C | Traceback | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（24h）** | `12-23 09:18:00 .. 12-24 09:18:00` | 3,817 | 4,529 | 116 | 518 | 126 | 0 | 24h 全窗口 |
| **段 B（增量）** | `12-23 09:20:38 .. 12-24 09:18:00` | 3,817 | 4,528 | 116 | 518 | 126 | 0 | 自 run73 末次快照 |
| **段 C-1** | `12-23 16:38:42 .. 12-23 21:25:57` | 922 | 1,040 | 34 | 1 | 27 | 0 | 前一构建 `68764d8` |
| **过渡段** | `12-23 21:27:25 .. 12-23 21:27:40` | 7 | 72 | 0 | 0 | 0 | 0 | 部署切换 15s |
| **段 C（当前）** | `12-23 21:28:57 .. 12-24 09:18:00` | 1,669 | 2,112 | 65 | 514 | 65 | 0 | 当前构建 `3081bc5a` |

- `C_not_B` = **0**（段 C 完全落在段 B 内）。
- 恢复后附加观察（`12-24 09:18:17 .. 09:28:12`）：**W=2**（`sweep:553` 09:19:06、`handle:84` 09:21:08）、**E=0**、**TB=0**、`_init_driver=0`。

### `events.jsonl` 流式统计（4 个显式目录，166,930 行 / 35.8 MB / 2.00s / maxrss 12.1 MB）

| 段 / 目录 | 总行数 | 字节数 | INFO | WARNING | ERROR | 非 INFO 明细 |
|---|---:|---:|---:|---:|---:|---|
| **C (`20261223-212900-1f3d8d2d`)** | 47,799 | 11,009,991 | 45,769 | 1,010 | 1,020 | `driver.reinit.error: 510`, `recovery.failed: 510`, `driver.reinit.start: 510`, `driver.request_timeout: 500`（合计 **2,030**，全部来自 05:49:12–09:17:43 故障窗） |
| **TRANS (`20261223-212653-3daf92b8`)** | 3 | 475 | 3 | 0 | 0 | 无 |
| **C-1 (`20261223-163844-7e82d1bb`)** | 23,418 | 5,205,095 | 23,418 | 0 | 0 | 无 |
| **C-2 (`20261223-002618-ed8e4114`)** | 95,710 | 21,277,300 | 95,710 | 0 | 0 | 无 |

---

## 3. 签名聚合表与周期性 WARNING/ERROR 判定

| 签名（数字→N） | 级别 | 24h (A) | B | C-1 | C | 时间跨度 | 判定 |
|---|---|---:|---:|---:|---:|---|---|
| `_init_driver:474 - Appium 连接检测失败:` | E | **500** | 500 | 0 | **500** | `12-24 05:50:26..09:17:43` | **周期性 ERROR（真问题，必修）**：线性退避至 ~25s 固定间隔无限重复；09:18:17 恢复后消失 |
| `_init_driver:492 - 初始化 Appium Remote Driver 失败:` | E | **10** | 10 | 0 | **10** | `12-24 05:49:14..05:50:15` | 故障簇（手机 adb 离线，与上一条同源） |
| `_handle_occupied_seat:1288 - No occupant for seat N` | W | 12 | 12 | 2 | 7 | `12-23 09:34..12-24 05:47` | 事件驱动（用户进房） |
| `_playlist_enter:1267 - Failed to query music in playlist` | W | 10 | 10 | 2 | **8** | `12-23 21:00..12-24 09:02` | C 段 8 次全部为 Appium 停机导致（06:00/07:00/08:00/09:00 × 重试 2 次）；C-1 段 2 次为 21:00 QQ 音乐搜索框未找到 |
| `wait_for_element_clickable:114 - close_button_N not found` | W | 6 | 6 | 0 | 4 | `12-23 09:34..23:47` | 事件驱动 |
| `react_to_page:685 - No events triggered, pressed back` | W | 6 | 6 | 4 | 1 | `12-23 09:40..21:38` | 事件驱动 |
| `sweep:553 - scroll_container_until_element: 达到最大滑动次数` | W | 5 | 5 | 2 | 3 | `12-23 17:44..12-24 05:48` | 事件驱动 |
| `handle:84 - Failed to find greet button` | W | 5 | 5 | 1 | 2 | `12-23 10:32..12-24 05:48` | 事件驱动 |
| `execute:264 - Command 'playlist' failed on first attempt` | W | 5 | 5 | 1 | 4 | `12-23 21:00..12-24 09:02` | 同 `_playlist_enter:1267` |
| `find_elements:321 - seat_desk ... A session is either terminated` | W | 4 | 4 | 0 | 4 | `12-24 05:49:30..05:49:31` | 故障簇（会话终止） |
| `send_message:164 - cannot find input box entry after one retry` | W | 3 | 3 | 0 | 2 | `12-23 09:40..12-24 05:49` | 事件驱动（含 1 次故障簇） |
| `verify_focus_consistency:624 / 614` | W | 4 | 4 | 0 | 4 | `12-23 22:21..12-24 04:08` | 事件驱动 |
| `avatar_card:690 - tapping the avatar did not open a seat card` | E | 1 | 1 | 0 | 0 | `12-23 09:39:22` | 孤立（`8c066ab` 段） |
| `_perform_swipe:299 - Error performing swipe` | E | 1 | 1 | 0 | 1 | `12-24 05:49:12` | 故障起点（UiAutomator2 崩溃） |

注：`[C]`（CRITICAL 级）计数中绝大多数为 `update_online_users`（进/退房）与 `handle:72 User returned` 业务通知日志，非错误。

**周期性判定结论【已证实】**：
- **存在**固定周期的 ERROR 签名：`_init_driver:474`（500 次，稳态 ~25s 间隔，由 `DriverLifecycle.reinitialize()` 在 `REINIT_REPEAT_WINDOW_SECONDS=600.0` 内累积 `attempt_index` 驱动）。
- 其余 W/E 签名均为事件驱动或 05:49–09:17 故障簇附带产物。

---

## 4. 整点 Timer 与业务健康核对

- **12-23 12:00 `keyword_12`**（段 A/B，`8c066ab`）：`/keyword run 专注` + `theme_noon` + `notice_12` → **成功**（`12:01:06 Playback started: mode=playlist, requester=Timer`）。
- **12-23 15:00 `keyword_15`**：`/keyword run 雷达` → **成功**（`15:00:43 Playback started`）。
- **12-23 16:00 `radio_16`**（#621 修复前 `8c066ab`）：`/radio guess` → 成功播放，房名输出 `听歌｜猜你喜欢-沉浸刷歌`（#621 的触发依据）。
- **12-23 17:00 `radio_17`**（`68764d8`）：`/radio daily` → **成功**（`17:00:25 Playback started: mode=radio, song=不能哭了`）。
- **12-23 18:00–20:00**：`keyword_18`（热门）、`keyword_19`（古典）、`fav_20` → **全部成功**。
- **12-23 21:00 `keyword_21`**（`68764d8`）：`/keyword run 经典` → **失败**（QQ 音乐 `search_box`/`search_entry` 未找到，重试后放弃）。
- **12-23 22:00 `keyword_22`**：`/keyword run Lofi` → **成功**（`22:01:13`）。
- **12-24 00:00–09:00 逐条结果（当前构建 `3081bc5a`）**：
  - `00:00` `notice_0` + `keyword_0`（`/playlist 官方 纯音乐`）：**成功**（`00:00:57`）
  - `01:00` `theme_1` + `keyword_1`（`/keyword run Lofi`）：**成功**（`01:00:51`）
  - `02:00` `keyword_2`（`/keyword run 助眠`）：**成功**（`02:01:06`）
  - `03:00` `keyword_3`（`/playlist 官方 纯音乐`）：**成功**（`03:00:56`）
  - `04:00` `keyword_4`（`/keyword run Lofi`）：**成功**（`04:01:31`）
  - `05:00` `keyword_5`（`/keyword run 助眠`）：**成功**（`05:00:41`）
  - `06:00` `playlist_6`（`/playlist 官方 纯音乐`）：**失败**（Appium 停机）
  - `07:00` `playlist_7`（`/playlist 官方 微醺咖啡厅`）：**失败**（Appium 停机）
  - `08:00` `playlist_8`（`/playlist Jazz 官方`）：**失败**（Appium 停机）
  - `09:00` `keyword_9`（`/keyword run 舒缓` → `小酌旋律 官方`）：**失败**（Appium 停机）
- **`ui_lock` 平衡（逐文件全量核对）**：`seat_expansion` 在三个日志文件内分别为 `32/32`、`6/6`、`20/20`（全部配平）；段 A 内其他锁：`chat_backfill 127/127`、`command 114/114`、`event 124/124`、`lucky_bag_claim 1/1`、`seat_auto_invite 43/43`、`seat_check 18/18`、`seat_inspect 18/18`（段 A 切口 `seat_expansion 46/45` 仅因 `09:18:00` 时间截断）。

---

## 5. 遗留项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run73-DEFER-1** | `ctx_937dc57f5834` Orca `identity_unproven` 无法释放 | **未验证**（留待收尾阶段检查） | 本阶段不触碰 Orca 运行时 |
| **run74-DEFER-2** | QQ 音乐「猜你喜欢」卡片 XML dump 未取 | **本轮不取** | 避免切前台打扰线上房间 |
| **run74-DEFER-3** | 其他电台（`daily`）副标题兜底与 `daily_topic` XPath | **未触发误切 / 未验证** | `12-23 17:00 radio_17` 正常播放 `不能哭了` |
| **run74-DEFER-4** | Soul UI 肉眼截图核对 | **未做**（可选人工确认） | 本阶段无截图动作 |
| **run74-N1** | `12-24 16:00 radio_16` 自然触发是否输出 `听歌｜猜你喜欢` + `沉浸刷歌` | **尚未到触发时刻** | 当前 09:28 CST；`12-23 16:00` 属修复前 `8c066ab` |
| **run74-N2** | 新进程（现为 `1114429/1114463/1114466`）events 与日志零 W/E/TB | **不通过（因 Appium 停机）** | C 段日志 `W=65 E=514 TB=0`，events 非 INFO **2,030**；恢复后 10 分钟内 `E=0 TB=0` |
| **run69-P1** | `accompany_user` stale `userRoot` 退避重试 | **未复现** | 24h `退避后就地重找再读=0` |
| **run69-P2** | `/radio radar` 超时 30s + 取证 | **未触发超时分支 / 未验证** | `12-23 15:00 keyword_15` 成功；`Radar page did not become ready=0` |
| **AC-LIVE** | 资料卡关闭/公屏发送/`Cannot seat` | **部分复现（业务拒绝）** | `cannot_seat=7`、`input_box_entry_retry=3`（含 1 次故障簇） |
| **AC-CONTENTION** | 巡检脚本资源争用 | **遵守并量化** | 见 health report §5 |
| **AC-PROD** | 部署后运行态连续性 | **部分通过**（21:29→05:49 正常；05:49–09:17 Appium 停机中断；09:18 恢复） | `Application stopped=0`, `LOGGER_SETUP=2` |
| **D4 / M1 / W2** | `driver.request_timeout` / bounded_connection | **本轮故障窗大量触发（500 次）** | `events.jsonl` `driver.request_timeout=500`, `recovery.failed=510` |
| **M2 / M3 / W1** | #603 `NoneType` / #604 会话诊断 / 90s 超时 | **`NoneType`/`Read timed out`/`HTTPConnectionPool` 均未复现** | #604 诊断模板在 `05:49:14..05:50:15` 生效 10 次 |
| **run70 观察项②** | 座位身份冲突幽灵 | **已复现 1 次（当前构建 `3081bc5a`）** | `12-23 22:21:49 _apply_snapshot:717`：`Chainer` 在 `[1, 9]` 冲突，清除座位 1 幽灵副本，保留座位 9 |
| **O1 / O2 / O5 / O7** | `avatar_card` / `verify_focus` / D 级 / rescan | `avatar_card:690=1`（`8c066ab`）、`verify_focus=6`、`play_mode_drift=1`（`68764d8`）、`room_name_in_dialog=31`、`online_users_mismatch=10`、`rescan_band_changed=13` | 均非周期 |

---

## 6. GitHub issue 巡检（只读查询，2026-12-24 09:17 CST）

已重新执行三条查询，结果均为空：

```text
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open  → []
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                   → []
gh pr list   --repo forchain/UShareIPlay --state open                                               → []
```

- **本轮纳入开发计划的 issue 清单**：**无（为空）**，因此无 issue 需要关闭。

---

## 7. A/B 判定与必修项清单

**判定：A（进入修复链）**

### 必修项（归修复阶段）

1. **`_init_driver:474/492` 在 Appium 持续不可达时以固定 ~25s 周期无限刷屏 ERROR 多行诊断模板**
   - **现象**：`2026-12-24 05:50:26 .. 09:17:43`（3h 27m）连续输出 **500 次** `[E]_init_driver:474`（含 6 行【排查建议】模板），`events.jsonl` 产生 **2,030** 条非 INFO（`driver.reinit.error: 510` / `recovery.failed: 510` / `driver.reinit.start: 510` / `driver.request_timeout: 500`）。
   - **根因**：
     - `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:29,124-126,140`：`REINIT_REPEAT_WINDOW_SECONDS = 600.0` 滑窗内 `attempt_index` 达到稳态 ~24，`self._sleep(recovery_delay * attempt_index)` 锁定在 ~24s 无限重试，无更长退避上限。
     - `src/ushareiplay/bootstrap/container.py:474`（及 `492`）：每次失败都无节流/无去重地打完整多行 ERROR 模板，违反 `AGENTS.md` 日志静默与降噪要求。
   - **建议修复范围**：
     - 在 `DriverLifecycle.reinitialize()` 增加连续失败指数退避或更高上限（避免永久 25s 高频重连风暴）；
     - 在 `container.py:474` / `492` 对同一连续失败签名做首条 ERROR + 恢复时汇总日志（或降频/节流），避免连续停机时每 25s 刷多行模板。
   - **归属下游节点**：修复阶段 → PR → 验收 → 部署 → 收尾。

### 观察项（不阻塞，下一轮跟踪）

- **OBS-1**：`w1:p1` 的 `appium.sh` 在 `05:50:15..05:50:26` 输出 `Terminated`（外部信号来源未验证）；建议留意是否再次出现无故退出。
- **OBS-2**：`12-24 16:00 radio_16` 自然触发验证（#621 拆分房名 `听歌｜猜你喜欢` + `沉浸刷歌`）。
- **OBS-3**：`12-23 22:21:49` 座位身份冲突幽灵复现 1 次（`Chainer` `[1, 9]`），已自愈但值得关注。
- **OBS-4**：`12-23 21:00 keyword_21` 因 QQ 音乐 `search_box`/`search_entry` 未找到失败 1 次。
