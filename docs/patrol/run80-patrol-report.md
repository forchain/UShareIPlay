# UShareIPlay run80 巡检报告

- **轮次**：run80（分析时刻 = `2026-12-29 09:09:01 CST`，增量起点 = run79 快照 `2026-12-28 09:16:33 CST`）
- **远端构建**：`fc30610058a7abdb9d02d086478820aa2d60d721`（PR #626，tag `v0.365.1`，起于 `2026-12-27 18:01:14 CST`，运行目录 `artifacts/20261227-180115-ae3004d8`）
- **判定**：**B（仅观察，不进入修复链）**
  - ① 周期性/轮询驱动 WARNING/ERROR：**未命中** — 所有高频签名（`react_to_page` ×19、`sweep: message_content` ×17、`_handle_occupied_seat` ×15、`close_button_1` ×14、`give_gift`/`use_item` ×4）均已证实为**事件驱动或用户操作突发**，非固定间隔复现。
  - ② 当前构建新增 Traceback：**未命中** — 段 A/B/C 全部 **`TB=0`**。
  - ③ 可复现功能缺陷或服务行为异常：**未命中** — `ui_lock` **637/637** 配平、`chat_backfill` **198/198** 配平、`Application stopped=0`；`status.json` 的 `timers_running=false` 系 `12-28 12:02:59` 管理员 `@Macaron` 显式 `/timer` 停止指令所致（非故障）；`12-29 04:45..04:55` adb 瞬时断链后 Appium 与 SharePlay 均自动恢复。
  - ④ open `ready-for-agent` issue：**未命中** — **0 open issue / 0 open PR / 0 ready-for-agent**。
  - ⑤ 服务进程健康但行为异常：**未命中**。
  - ⑥ 重启风暴/守护缺陷：**未命中** — SharePlay `3092043` 持续运行 `39h+` 零重启；Appium `node` 仅在 `04:45:39` 随 adb 断链重启 1 次。

---

## 1. 日志文件与性能纪律

| 文件 | 规模 | 首末时间 | 归属 |
|---|---|---|---|
| `../logs/UShareIPlay.log` | `1,436,368+ B` / `15,950` 行 | `12-27 18:01:26 .. 12-29 09:09:01` | `fc306100`（当前运行实例，全程未轮转、未重启） |
| `artifacts/20261227-180115-ae3004d8/events.jsonl` | `204,840` 行 | `2026-12-27T18:01:15 .. 2026-12-29T09:09:01` | 当前运行实例结构化事件流 |

- **流式分析性能**：`/tmp/run80_analyze.py` 耗时 `3.739s`，峰值内存 `maxrss_kb=13,980`（`13.7 MiB`），总读取 `47,065,813 B`（`44.9 MiB`）。
- 未扫描历史全量 `artifacts` 目录，未触碰 `logs/160`、`logs/[W]`、`chat_*.log` 及远端未跟踪文件 `200`/`260`/`300`。

---

## 2. 三段统计（主日志 `UShareIPlay.log`）

| 段 | 时间范围 | D | I | W | E | C | TB | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（最近 24h）** | `12-28 09:07:11 .. 12-29 09:09:01` | 4,904 | 5,129 | 135 | 17 | 229 | **0** | 全部来自当前构建 `fc306100` |
| **段 B（增量）** | `12-28 09:16:33 .. 12-29 09:09:01` | 4,811 | 5,019 | 133 | 17 | 227 | **0** | 自 run79 快照 |
| **段 C（当前构建）** | `12-27 18:01:14 .. 12-29 09:09:01` | 6,723 | 7,643 | 157 | 19 | 291 | **0** | 单一运行目录 `20261227-180115-ae3004d8`（无重启） |

### 2.1 `events.jsonl` 流式统计

- 总行数：`204,840`，解析错误：`0`，时间窗：`2026-12-27T18:01:15+08:00 .. 2026-12-29T09:09:01+08:00`。
- 级别分布：`INFO=204,757`、`WARNING=31`、`ERROR=52`。
- 关键事件计数：
  - 生命周期：`app.start=1`、`driver.init.start=1`、`driver.init.ok=1`、`automation.post_party_create.fired=1`
  - 恢复链：`driver.reinit.start=34`、`driver.reinit.error=26`、`recovery.failed=26`、`driver.reinit.ok=8`、`recovery.reinitialized=8`、`recovery.retry=8`、`driver.request_timeout=2`（**`26 + 8 = 34` 全数闭环**）
  - 指令链：`command.received=234`、`command.dispatch=234`、`command.result=231`、`command.retry=1`
  - 队列：`queue.drain.start=180`、`queue.drain.end=179`、`queue.enqueue=27`
- 非 INFO 事件均集中于 `12-28 23:59`、`12-29 01:21`、`12-29 04:45` 三段瞬时 adb/Appium 会话重建窗。

---

## 3. 段 B 签名聚合表与周期性判定

| 签名（数字→N） | 级 | 次数 | 时间戳（示例/范围） | 归因 / 周期性判定 |
|---|---|---:|---|---|
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | **19** | `10:43:04/06`, `11:47:16/19`, `14:08:18/20`, `14:55:23/25`, `17:24:50/52`, `22:13:57`, `23:40:45/47`, `23:47:53`, `00:01:37`, `00:04:08`, `00:37:56`, `01:17:38`, `01:49:54` | **事件驱动（非周期）**：紧随资料卡/抽屉退出失败或重连后退回未知页 |
| `sweep:N - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | **17** | `09:56:25`, `14:54:41`, `16:08:30..16:28:56`(7), `17:04:01`, `17:19:14`, `19:06:28`, `23:33:26`, `23:37:52`, `23:56:06`, `00:13:17`, `00:38:50` | **事件驱动（非周期）**：活跃聊天期 `chat_backfill` 达到最大滑动次数 |
| `_handle_occupied_seat:N - No occupant for seat N` | W | **15** | `09:29:34..08:55:14` 不规则分布 | **事件驱动（非周期）**：座位进出竞态 |
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not found` | W | **14** | `09:19:23..08:55:28` 不规则分布（另 1 条 `wait_for_element` 在 `17:18:57`） | **事件驱动（非周期）**：送礼关卡片首选 `close_button_1` 回退噪音 |
| `_log_warning:N - [online_drawer] 资料页在屏但缺少底栏判据，未按返回` | W | **8** | `10:43:00/01`, `11:47:13/14`, `14:08:14/15`, `14:55:18/19` | **事件驱动（非周期）**：4 次 `/gift` 弹窗超时后的同一收尾序列（见 `run80-N1`） |
| `_log_init_driver_failure:N - 初始化 Appium Remote Driver 失败:` | E | **5** | `23:59:11`, `01:21:09`, `01:23:19`, `04:45:12`, `04:45:15` | **外部瞬时断链（非周期）**：`04:45:12` 为 `adb ... getprop ro.build.version.release` 返回 `error: closed`；`04:55:34` 自愈（抑制 8 次重复日志） |
| `_toggle:N - 未找到座位面板按钮，无法切到 '展开' 状态` | W | **5** | `10:43:02`, `11:47:14`, `14:08:16`, `14:55:20`, `17:24:46` | 事件驱动：资料卡遮挡导致后续 `/seat` 展开失败 |
| `wait_for_any_element:N - ['give_gift', 'use_item'] 超时未找到任何元素` | E | **4** | `10:42:59`, `11:47:12`, `14:08:13`, `14:55:17` | **事件驱动（新观察 `run80-N1`）**：4 次点击「送礼物」后送礼界面未弹出（均紧接 `close_profile_card` 失败 ×4、`drawer_session` 失败 ×4） |
| `close_profile_card:N - 未能通过 ivClose 收起资料卡` / `drawer_session:N - admin:𝐎𝐫𝐞𝐨.！🍪 打不开在线用户抽屉` | W | **4 / 4** | 与上面 4 次同秒 | 与 `run80-N1` 同事件 |
| `handle:N - Failed to find greet button` | W | **4** | `09:19:12`, `16:44:24`, `22:50:19`, `08:30:11` | 事件驱动，非周期 |
| `verify_focus_consistency:N - Rescan is not self-consistent` | W | **3** | `23:28:08`, `00:37:54`, `01:38:18` | 事件驱动，非周期 |
| `_log_init_driver_failure:N - Appium 连接检测失败:` | E | **2** | `00:00:16`, `01:22:14` | 瞬时断链窗 |
| `_perform_swipe:N - Swipe action rejected by driver (transient)` | W | **2** | `22:51:12` ×2 | 瞬时 W3C 拒绝 |
| `query_music:N - failed to find search box` | E | **1** | `12-29 08:57:34` | **`run75-OBS-4` 孤立复现**：`/play 他的故事 张敬轩` 找到 `search_entry` 后 10s 未找到 `search_box`，立即触发 1/1 重试 |
| `try_enter_existing_party:N - 派对关闭了` | W | **1** | `12-28 17:17:11` | **`run76-OBS-5` 孤立复现** |
| 其余单次 W/E（`!stop` 取消 3、release_date 3、`stale` 2、`send_playing_message` 1、`avatar_card` 1、`expand_and_find_desks` 1 等） | W/E | 各 1 | 详见 `/tmp/run80_analysis.out` | 全为孤立事件或操作员 `!stop` 交互 |

---

## 4. 整点 Timer 与锁配平核对

- **整点触发核对（`12-28 09:00 .. 12-29 09:00`）**：
  - `12-28 10:00`（`playlist_10`）、`11:00`（`keyword_11`）、`12:00`（`keyword_12+theme_noon+notice_12`）：**`3/3` 准点触发并播歌成功**（`Playback started ... requester=Timer`）。
  - **`12-28 12:02:59`**：管理员 `@Macaron` 下发静默 `/timer ...` 命令调用 `stop()` → 日志 `Timer manager stopped` / `功能已停止 @Macaron`。
  - **`12-28 13:00 .. 12-29 09:00`（共 21 个整点，含 `12-28 16:00 radio_16`）**：因 `stop()` 后 `_running=False`，全部未触发（**符合预期，非故障**）。
  - **`12-28 22:51..23:55`**：操作员多次在控制台执行 `!stop` 暂停/恢复；恢复时调用 `TimerUseCases.resume()` 打印 `Timer manager resumed` 并执行 `_skip_expired_repeat_timers()`（将 `keyword_13..keyword_22` 含 `radio_16`/`fav_20` 顺延至 `2026-12-29`），但因 `_running` 仍为 `False`，定时器主循环未重启（见新观察 `run80-N2`）。
- **锁与健康标记（段 B）**：
  - `ui_lock`：**`637 acquired / 637 released`**（`DIFF={}`，全量配平）
  - `chat_backfill`：**`198 acquired / 198 released`**（全量配平）
  - `Application stopped=0`、`logger 设置完成=0`、`Silent command suppressed=235`
  - 静默间隔 `>300s` 共 23 处（最长 `1927s` 于 `12-28 22:54..23:27` 操作员 `!stop` 窗口，另 `619s` 于 `12-29 04:45..04:55` adb 瞬时断链窗口），无 `Application stopped`。

---

## 5. 遗留项与新增观察项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run78-N7** | `Observability` 无 `stop()`（孤儿写线程） | **稳态零累积（持续观察）** | 历经 **8 次 `driver.reinit` + 26 次失败重试**后，3 次采样 `Threads=7 / TOTAL_FD=13 / SOCK_FD=3 / VmRSS=123,560 kB` 完全平直 |
| **run78-N6** | 失败重连路径线程/fd 泄漏（PR #626） | **回归通过** | 同上（线上真实触发了 26 次 `driver.reinit.error` + 8 次 `driver.reinit.ok`，无泄漏） |
| **run75-OBS-2** | `12-28 16:00 radio_16` 自然触发 | **未验证（因 `/timer stop` 错过）** | `12-28 12:02:59` 管理员已停止 Timer；若需恢复需人工发 `/timer start` |
| **run75-OBS-4** | QQ 音乐 `search_box` 未找到 | **孤立复现（×1）** | `12-29 08:57:34` `/play 他的故事 张敬轩` 10s 未找到 `search_box`，立即重试 1/1 |
| **run76-OBS-5** | 派对关闭 | **孤立复现（×1）** | `12-28 17:17:11` `派对关闭了` |
| **run76-OBS-6/7** | `query_music:349` / stale `userRoot` | `query_music:349` 随 `run75-OBS-4` 出现 1 次；stale `userRoot` 未复现 | `12-29 08:57:34` |
| **run79-N1/N2/N3** | 上轮失败窗日志 / 稳态基线 / `run.sh` 守护 | 维持 run79 结论；本轮 `3092043` 持续运行 39h+ 零重启 | — |
| **AC-008** | 真机功能验收 | **待执行（DEFER）** | 真机在线，判定 B 未派发验收节点 |
| **run74-DEFER-2/3/4** | 猜你喜欢 XML / `daily` 副标题 / UI 截图 | **未验证** | 只读巡检不触碰 UI 采集 |
| **送礼关卡片回退** | `close_button_1` 回退噪音 | **持续观察（×14）** | 非周期、事件驱动，可后续优化候选顺序 |
| **`/fav` 收藏页读歌单** | `fav_20` `['playlist_item_container', 'playlist_entry']` | **未复现** | 段 B 中 `playlist_item_container` 均正常找到 |
| **run80-N1（新增）** | `/gift` 点击「送礼物」后 `['give_gift', 'use_item']` 超时 ×4 连带收尾失败 | **新观察（低频事件驱动）** | `12-28 10:42:59`、`11:47:12`、`14:08:13`、`14:55:17` 4 次对象均为 `𝐎𝐫𝐞𝐨.！🍪`；建议后续确认该用户资料卡 UI 或弹窗路径 |
| **run80-N2（新增）** | `TimerUseCases.resume()` 在 `_running=False` 时仍打印 `Timer manager resumed` 并推进重复定时器 | **新观察（低风险日志/UX 细节）** | 源码 `src/ushareiplay/modules/timer/use_cases.py:62-66`：`resume()` 未判 `self._running`；不影响 `status.json`（仍正确报告 `timers_running=false`） |

---

## 6. GitHub 巡检（只读，`2026-12-29 09:07 CST`）

```text
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 → 无
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                           → 无
gh pr list   --repo forchain/UShareIPlay --state open --limit 20                                           → 无
```

- **命中 `ready-for-agent` issue**：**无**。

---

## 7. A/B 判定与下一轮关注点

**判定：B（仅观察，不进入修复链；本轮无需修复）**

### 下一轮关注点

1. **人工确认 Timer 启停意图**：`12-28 12:02:59` `@Macaron` 下发 `/timer` 停用了定时器（当前 `timers_running=false`）。若非有意保持关闭，需人工在房间恢复 `/timer start` 后再观测 `16:00 radio_16`（`run75-OBS-2`）。
2. **`run80-N1`**：关注 `/gift` 点击「送礼物」后 `['give_gift', 'use_item']` 超时及资料卡收尾失败是否继续增多。
3. **`run80-N2`**：可后续评估 `TimerUseCases.resume()` 在 `not self._running` 时是否跳过日志与积压推进。
4. **`run75-OBS-4` / `run76-OBS-6`**：观察 `query_music:349 - failed to find search box` 是否由偶发变为高频。
5. **`run78-N7` & 送礼关卡片回退**：继续作为低风险观察项跟踪。
