# UShareIPlay run77 巡检报告

- **轮次**：run77（Run `run_29c526aeffe7`，`2026-12-26 09:13 CST`）
- **远端构建**：`d7ededad70f504a38d7ca898a4995931eb562cac`（`fix(runtime): run.sh 与 appium.sh 异常退出自动重启守护，除非手动停服 (#625)`，tag `v0.364.2`，PID `2173751`/`2173784`/`2173787`，起于 `2026-12-25 23:20:54 CST`）
- **判定**：**B（仅观察，不进入修复链）**
  - ① 周期性/轮询驱动 WARNING/ERROR：**未命中** — 段 C（当前构建 9h53m）`W=24 / E=1 / TB=0`，全部为孤立/事件驱动/外部状态。
  - ② Traceback 增长 / 当前构建新发 Traceback：**未命中** — 段 C `TB=0`（段 A/B 的 `TB=5` 全部位于 `23:19:02` 重启前的段 C-1 故障窗）。
  - ③ 可复现功能缺陷或服务行为异常：**未命中** — 双设备在线，`InChatReady`，`timers_running: true`，`00:00..09:00` 全部 10 个整点 Timer 成功，`ui_lock` 全量配平。
  - ④ open `ready-for-agent` issue：**未命中** — 当前仓库 0 open issue / 0 open PR。
  - ⑤ 服务进程健康但行为异常：**未命中**。
  - ⑥ 服务重启风暴 / 自动重启守护缺陷：**未命中** — `22:32..22:34` 为部署窗口内 Note9/Appium 未就绪重试，`22:54:20` 与 `23:17:23` 为人工正常停服（`Application stopped`）。

---

## 1. 日志文件 ↔ 构建映射

| 日志文件 | 字节数 | 行数 | 首末记录时间 | 归属 |
|---|---:|---:|---|---|
| `UShareIPlay_2026-12-25_09-53-30.log` | 625,692 | 6,995 | `12-24 09:52:07 .. 12-25 09:53:30` | `9922aa0`（PR #624，段 C-1a，含段 A 尾段） |
| `UShareIPlay_2026-12-25_22-11-50.log` | 396,806 | 4,371 | `12-25 11:54:50 .. 12-25 22:11:50` | `9922aa0`（段 C-1b，末段 `22:10..22:11` 为 Note9 离线/Appium 断连） |
| `UShareIPlay_2026-12-25_22-42-38.log` | 20,656 | 241 | `12-25 22:36:49 .. 12-25 22:42:38` | `d7ededad` 部署过渡/故障窗（段 C-1c） |
| `UShareIPlay_2026-12-25_22-54-20.log` | 7,134 | 96 | `12-25 22:43:59 .. 12-25 22:54:20` | `d7ededad` 过渡窗，人工停服（段 C-1c） |
| `UShareIPlay_2026-12-25_23-17-23.log` | 30,531 | 346 | `12-25 22:59:39 .. 12-25 23:17:23` | `d7ededad` 过渡窗，含 `23:07..23:13` 退避重连验证（段 C-1c） |
| `UShareIPlay.log` | 309,247 | 3,548 | `12-25 23:21:10 .. 12-26 09:13:56` | **`d7ededad`（PR #625，段 C，当前稳定实例）** |

说明：`logs/\[W\]`（131 B，Dec 14）为历史杂文件，已跳过未触碰。

---

## 2. 三段日志与 `events.jsonl` 统计（截止快照 `2026-12-26 09:13:54`）

| 段 | 时间范围 | D | I | W | E | C | TB | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（24h）** | `12-25 09:13:54 .. 12-26 09:13:54` | 3,343 | 4,389 | 85 | 25 | 112 | 5 | 24h 全窗口（含 `22:10..23:17` 故障窗） |
| **段 B（增量）** | `12-25 09:11:00 .. 12-26 09:13:54` | 3,343 | 4,390 | 85 | 25 | 112 | 5 | 自 run76 末次快照 |
| **段 C-1a** | `12-25 09:13:54 .. 12-25 09:53:30` | 141 | 177 | 4 | 0 | 4 | 0 | `09-53-30.log` 落入段 A 尾段 |
| **段 C-1b** | `12-25 11:54:50 .. 12-25 22:11:50` | 1,685 | 2,038 | 46 | 15 | 57 | 3 | `22-11-50.log`（UiAutomator2 崩溃×2 + Stale×1） |
| **段 C-1c** | `12-25 22:36:49 .. 12-25 23:17:23` | 138 | 368 | 11 | 9 | 7 | 2 | 过渡/部署故障窗（3 个轮转文件） |
| **段 C（当前构建）** | `12-25 23:20:54 .. 12-26 09:13:54` | 1,379 | 1,806 | **24** | **1** | 44 | **0** | `d7ededad` 当前稳定实例 |
| **`C_not_B`** | — | 0 | 0 | 0 | 0 | 0 | 0 | 段 C 完全是段 B 子集 |

### `events.jsonl` 流式统计（9 个显式目录，207,953 行 / 46.29 MB / 2.09s / maxrss 14.0 MB）

| 目录 | 行数 | 字节数 | INFO | WARNING | ERROR | 关键非 INFO 明细 |
|---|---:|---:|---:|---:|---:|---|
| `20261224-095157-07728797`（run76 基线） | 118,710 | 26,353,080 | 118,709 | 1 | 0 | `WARNING:driver.reinit.start: 1` |
| `20261225-115439-d3904630` | 39,621 | 8,866,528 | 39,528 | 43 | 50 | `driver.reinit.start: 32`, `driver.reinit.error: 25`, `recovery.failed: 25`, `driver.request_timeout: 11` |
| `20261225-223255-89acf2f6` | 2 | 325 | 2 | 0 | 0 | 仅 `app.start` + `driver.init.start` |
| `20261225-223326-4963d586` | 2 | 325 | 2 | 0 | 0 | 仅 `app.start` + `driver.init.start` |
| `20261225-223426-6007536f` | 2 | 325 | 2 | 0 | 0 | 仅 `app.start` + `driver.init.start` |
| `20261225-223637-45ee5ab7` | 160 | 38,654 | 155 | 3 | 2 | `driver.reinit.start: 3`, `driver.reinit.error: 1`, `recovery.failed: 1` |
| `20261225-224345-46935fc5` | 9 | 1,726 | 9 | 0 | 0 | 人工 `!stop` 后正常退出 |
| `20261225-225920-df04d8e1` | 74 | 50,329 | 41 | 13 | 20 | **`driver.reinit.start: 11`, `error: 10`, `recovery.failed: 10`（指数退避实证！）** |
| **`20261225-232056-6568bb09`（段 C）** | **49,373** | **10,978,380** | **49,373** | **0** | **0** | **零 W/E！**（1 次 `!stop` 后 `driver.reinit.start` 为 INFO） |

---

## 3. 签名聚合表与周期性 WARNING/ERROR 判定

### 3.1 高频签名聚合（数字→N，24h 窗口）

| 签名 | 级别 | A (24h) | B | C-1 | C | 段 C 时间跨度 | 归因 / 周期性判定 |
|---|---|---:|---:|---:|---:|---|---|
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 18 | 18 | 15 | 3 | `23:21:12..08:21:02` | 事件驱动（退出未知弹窗/页面），非周期 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 13 | 13 | 10 | 3 | `00:29:08..08:26:11` | 事件驱动（进出座竞态），非周期 |
| `wait_for_element_clickable:N - close_button_N ... not found` | W | 7 | 7 | 5 | 2 | `03:59:35..08:27:21` | 事件驱动（资料卡/弹窗关闭），非周期 |
| `handle:N - Failed to find greet button` | W | 7 | 7 | 6 | 1 | `08:26:34` | 事件驱动（进房欢迎），非周期 |
| `_log_init_driver_failure:N - 初始化 Appium Remote Driver 失败:` | E | 6 | 6 | 6 | **0** | — | **仅在 C-1 故障窗触发，PR #624 退避+去重生效** |
| `sweep:N - scroll_container_until_element: 未找到 message_content` | W | 5 | 5 | 4 | 1 | `08:23:52` | 事件驱动（补漏锚点），非周期 |
| `expand_and_find_desks:N - 座位面板按钮不在页面上...` | E | 5 | 5 | 5 | **0** | — | C-1 遮挡窗口，段 C 归零 |
| `accompany_user:N - Error accompanying user: Traceback` | E | 3 | 3 | 3 | **0** | — | C-1 UiAutomator2 崩溃引发，段 C 归零 |
| `_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10` | E | 1+ | — | — | **1** | `08:26:32` | 段 C 唯一 `[E]`：孤立业务/状态同步，非周期 |

### 3.2 段 C 全部 W/E 归因（`W=24 / E=1 / TB=0`）

- **`E=1`**：`12-26 08:26:32 _handle_occupied_seat:1306`（`𝐎𝐫𝐞𝐨.！🍪` 已在 10 号座，孤立业务状态）。
- **`W=24`**：
  - 派对关闭恢复簇（`08:21:02..08:23:52`，**11 条**）：`react_to_page` ×1、`try_enter_existing_party` (`派对关闭了`) ×1、`ensure_synced_on_return` ×1、修改话题太频繁及关窗回退（`_classify` / `room_info_close` ×2 / `close_button_1` ×2 / `ensure_closed` / `_flush_row`）×7、`sweep:553` ×1。
  - 孤立业务/UI 事件（**13 条**）：`react_to_page` ×2、`No occupant for seat 10` ×3、`drawer_session` (`scrape_online_users`) ×2、`close_button_1` ×1、`get_playlist_info:628` + `_read_queue:1385`（`07:00:31` 歌单内容为空，但 `07:00:42` 已正常开始播放）×2、`Failed to find greet button` ×1，其余为重启前/初期孤立告警。
- **周期性判定结论（已证实）**：段 C 不存在任何固定间隔或轮询驱动的 WARNING/ERROR。

---

## 4. 整点 Timer 与业务健康核对

| 时间 | Timer / 动作 | 结果 |
|---|---|---|
| `12-25 12:00` | `keyword_12` + `theme_noon` + `notice_12` | **成功**（`12:01:36 Playback started`, 房名 `午休｜小酌旋律`） |
| `12-25 13:00..22:00`（含 **`16:00 radio_16`**） | `keyword_13`, `radio_14`, `keyword_15`, `radio_16`, `radio_17`, `keyword_18`, `keyword_19`, `fav_20`, `keyword_21`, `keyword_22` | 全部准点触发，均被 **点歌保护拦截**（`𝐎𝐫𝐞𝐨.！🍪 正在播放歌单，请等待`）；`theme_afternoon`/`theme_home` 正常改房名 |
| `12-25 23:00` | `keyword_23_1` + `theme_sleep` + `timer_23` | **成功**（`23:01:43 Playback started`, 房名 `助眠｜好心情歌单`） |
| `12-26 00:00..09:00`（段 C，共 10 个整点） | `keyword_0..4`, `keyword_5`, `playlist_6..8`, `keyword_9` + `theme_morning` | **10/10 全部准点触发并成功播放**（`07:00` 歌单空读警告后仍正常播放） |

- **`ui_lock` 全量配平（已证实）**：5 个有锁日志全部 100% 配平（`UShareIPlay.log`：`chat_backfill 37/37`、`command 39/39`、`event 47/47`、`lucky_bag_claim 1/1`、`seat_auto_invite 13/13`、`seat_check 5/5`、`seat_expansion 12/12`、`seat_inspect 3/3`）。
- **其他指标**：`play_mode_key drift=0`、`Online users count mismatch=10`（段 C，D 级正常重试）、`room_name_in_dialog=16`（段 C，D 级）、`Application stopped=0`（段 C）、`logger 设置完成=2`（段 C）、`NoneType=0`、`Read timed out=0`、`HTTPConnectionPool=0`。

---

## 5. 遗留项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run75-MUST-1** | PR #624：`_init_driver:474/492` 25s 刷屏 + 指数退避与日志去重 | **已证实生效！** | `22-11-50.log` `22:11:50` 输出 `已抑制重复日志 4 次`；`20261225-225920-df04d8e1` `driver.reinit.start` 间隔按指数退避封顶 ~121s：`23:07:18 → :20 → :24 → :28 → :37 → :54 → 23:08:27 → 23:09:31 → 23:11:32 → 23:13:33`；段 C 归零 |
| **run75-OBS-1** | `w1:p1` `appium.sh` `Terminated` | **本轮未复现** | Appium 自 `23:19:02` 稳定运行 9h55m，看门狗 `2173291` 在跑 |
| **run75-OBS-2** | `12-25 16:00 radio_16` 自然触发（#621 拆分） | **未触发 / 未验证（点歌保护拦截）** | `16:00:02` 准点触发，但被 `𝐎𝐫𝐞𝐨.！🍪 正在播放歌单` 拦截 |
| **run75-OBS-3** | 座位身份冲突幽灵（`Chainer` `[1, 9]`） | **本轮未复现** | 段 A/C `ghost_conflict=0` |
| **run75-OBS-4** | `keyword_21` QQ 音乐 `search_box` 未找到 | **本轮未复现** | 段 A/C `query_music:349=0` |
| **run76-N1** | Dec 25 晚间启动序列 | **已定性（非崩溃风暴）** | 实为 7 个目录；见健康报告 §4 |
| **run76-N2** | PR #625 自动重启守护运行态 | **进程在线，异常拉起未触发/未验证** | 内嵌于 `run.sh`/`appium.sh`，无独立 daemon/状态文件 |
| **run76-N3** | `status.json` 缺失疑云 | **已澄清：非缺失** | 实际路径 `artifacts/<run_id>/status.json`（`paths.py:88`），实时新鲜 |
| **run76-OBS-5** | 派对关闭伴随 `ensure_synced_on_return` 未 ground | **已复现 1 次（外部关闭）** | `12-26 08:21:20`，频率低 |
| **run76-OBS-6** | `query_music:349` 首试超时 | **本轮未复现** | 段 A/C `0` 次 |
| **run76-OBS-7** | `accompany_user` stale `userRoot` 退避重试 | **已复现 4 次（D 级）** | C-1 `snapshot_desks:175` ×4；段 C `0` 次 |
| **run74-DEFER-2** | QQ 音乐「猜你喜欢」XML dump | **本轮不取** | 避免切前台打扰线上房间 |
| **run74-DEFER-3** | `daily` 电台副标题兜底 | **未验证** | `daily_radio=2`（C-1）；段 C `0` |
| **run74-DEFER-4** | Soul UI 肉眼截图核对 | **未做** | 可选人工确认 |
| **run73-DEFER-1** | `ctx_937dc57f5834` Orca `identity_unproven` | **未验证** | 本阶段不触碰 Orca 运行时 |
| **AC-LIVE / AC-CONTENTION / AC-PROD** | 资料卡/资源争用/连续性 | **均通过** | 9 目录/46.29 MB/2.09s/14.0 MB；段 C `Application stopped=0` |
| **D4 / M1 / W2 / M2 / M3 / W1 / run69-P1 / run69-P2** | 历史缺陷回归 | **段 C 均未复现** | `NoneType=0`, `Read timed out=0`, `HTTPConnectionPool=0`, `Radar timeout=0` |

---

## 6. GitHub issue 巡检（只读查询，`2026-12-26 09:13 CST`）

已重新执行三条只读查询（当前 `gh` 活动账号 `OutlierChainer`）：

```text
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 → []
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                           → []
gh pr list   --repo forchain/UShareIPlay --state open --limit 20                                           → []
```

- **本轮纳入开发计划的 issue 清单**：**无（为空）**，因此无 issue 需要关闭。

---

## 7. A/B 判定与下一轮关注点

**判定：B（仅观察，不进入修复链）**

### 下一轮关注点（非阻塞）

1. **`radio_16` 自然触发验证（run75-OBS-2）**：留意下次未被点歌保护拦截的 `16:00 radio_16` 是否正确拆分房名 `听歌｜猜你喜欢` + 话题 `沉浸刷歌`。
2. **PR #625 异常退出自动拉起（run76-N2）**：未来若出现非 0/2 异常退出，确认 `run.sh`/`appium.sh` 按 5s→60s 退避拉起且不干扰手动 `Ctrl+C`/TERM 停服。
3. **UiAutomator2 崩溃频率**：Dec 25 晚间曾连续出现 `instrumentation process is not running`，`23:19` 重启 Appium 后已消失 9h55m，继续观察是否复发。
4. **`07:00:31` 歌单空读警告**：`get_playlist_info:628` 偶发 1 次（仍正常播放），留意是否变成高频。
