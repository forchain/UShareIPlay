# UShareIPlay run79 巡检报告

- **轮次**：run79（Run `run_29d1e5a0c337`，分析快照 = `2026-12-28 09:16:33 CST`）
- **远端构建**：`fc30610058a7abdb9d02d086478820aa2d60d721`（PR #626，tag `v0.365.1`，起于 `2026-12-27 18:01:14 CST`，运行目录 `artifacts/20261227-180115-ae3004d8`）
- **判定**：**B（仅观察，不进入修复链）**
  - ① 周期性/轮询驱动 WARNING/ERROR：**未命中** — 头号候选 `close_button_1` ×9 已证实为**送礼后关卡片的事件驱动回退**（1s 内回退 `close_button` 成功）；`events.jsonl`（83,184 行）**0 W / 0 E**；`w1:p1` 稳态零 `adb-watchdog` 报错。
  - ② Traceback 增长 / 当前构建新发 Traceback：**未命中** — 段 A/B/C 全部 **`TB=0`**。
  - ③ 可复现功能缺陷或服务行为异常：**未命中** — 稳态 15h+ `InChatReady`、`ui_lock` **226/226** 配平、`chat_backfill` **46/46** 配平、15 个整点 Timer 全部准点播歌成功。`run78-N7`（`Observability` 无 `stop()`）在稳态进程**不累积**（4 次采样零增长），失败重试期受 7200s 窗口约束有界（进程退出即释放），故记为低风险代码观察项。
  - ④ open `ready-for-agent` issue：**未命中** — 当前仓库 **0 open issue / 0 open PR**。
  - ⑤ 服务进程健康但行为异常：**未命中**。
  - ⑥ 服务重启风暴 / 自动重启守护缺陷：**未命中** — PR #625 `run.sh` 守护在 12-27 `11:36:57` / `13:39:41` / `15:42:26` / `17:45:13` 连续 4 次正常拉起（~6-7s）；`18:01:14` 之后无重启。

---

## 1. 日志文件 ↔ 构建映射

| 文件 | 字节数 | 行数 | 首末记录时间 | 归属 |
|---|---:|---:|---|---|
| `../logs/UShareIPlay.log` | `434,247` | `4,898` | `12-27 18:01:26 .. 12-28 09:13:42` | **`fc306100`（PR #626，当前运行实例）** |
| `../logs/UShareIPlay_2026-12-27_03-00-50.log` | `729,516` | `8,214` | `12-25 23:21:10 .. 12-27 03:00:50` | `d7ededad`（run78 构建，全部早于段 A 起点 `12-27 09:16:33`） |
| `artifacts/20261227-180115-ae3004d8/events.jsonl` | `18,498,832` | `83,184` | `12-27T18:01:15 .. 12-28T09:16:32` | 当前运行实例结构化事件流（实时活跃） |
| `artifacts/20261227-174506..175744`（7 个失败目录） | 各 `325 B` | 各 `2` 行 | `12-27 17:45:06 .. 17:57:44` | 失败启动窗（仅 `app.start` + `driver.init.start`） |

- 杂文件 `../logs/160`、`../logs/[W]` 与 `chat_*.log` 已跳过未触碰。
- 分析脚本耗时 `0.741s`、`maxrss_kb=13,224`、总扫描字节 `19,662,595 B`。

---

## 2. 三段统计与段 C-1 / C-2 拆分

### 2.1 主日志统计（截止 `2026-12-28 09:16:33 CST`）

| 段 | 时间范围 | D | I | W | E | C | TB | 说明 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **段 A（24h）** | `12-27 09:16:33 .. 12-28 09:16:33` | 1,912 | 2,624 | 24 | 2 | 64 | **0** | 轮转日志 `03-00-50` 末行早于段 A 起点，故主日志有效记录全来自当前构建；`09:34..18:01` 为无主日志的失败启动窗 |
| **段 B（增量）** | `12-27 09:09:36 .. 12-28 09:16:33` | 1,912 | 2,624 | 24 | 2 | 64 | **0** | 自 run78 末次快照；轮转日志此段 0 行 |
| **段 C（当前构建）** | `12-27 18:01:14 .. 12-28 09:16:33` | 1,912 | 2,624 | 24 | 2 | 64 | **0** | `fc306100` 全生命周期 |
| **段 C-1（失败启动窗）** | `12-27 17:45:13 .. 12-27 18:01:15` | 0 | 0 | 0 | 0 | 0 | **0** | 主日志未写入（未过 `logger` 初始化）；对应 5 个失败 artifacts 目录各 2 行 `INFO` |
| **段 C-2（稳态段）** | `12-27 18:01:15 .. 12-28 09:16:33` | 1,912 | 2,624 | 24 | 2 | 64 | **0** | 同段 C |
| **`C_not_B`** | — | 0 | 0 | 0 | 0 | 0 | **0** | 段 B 完整覆盖段 C |

### 2.2 `events.jsonl` 统计

- **当前稳态 run 目录（`20261227-180115-ae3004d8`）**：`83,184` 行 / `18,498,832 B`，**`INFO=83,184`、`WARNING=0`、`ERROR=0`、`PARSE_ERR=0`**。
  - 关键事件：`app.start=1`、`driver.init.start=1`、`driver.init.ok=1`、`driver.reinit.*=0`。
- **失败启动窗 7 个目录（`174506..175744`）**：每个目录固定 2 行 `INFO`（`app.start` + `driver.init.start`），无 `driver.init.ok`、无 `status.json`。

---

## 3. 签名聚合表与周期性 WARNING/ERROR 判定

| 签名（数字→N） | 级 | 次数 | 时间戳 | 当前构建 | 归因 / 周期性判定 |
|---|---|---:|---|---|---|
| `wait_for_element_clickable:N - Clickable element close_button_N:cn.soulapp.android:id/iv_close not f` | W | **9** | `18:28:12`, `18:28:20`, `19:49:19`, `19:49:27`, `19:52:15`, `20:49:31`, `03:38:29`, `03:38:39`, `09:12:00` | 是 | **事件驱动（非周期）**：已证实出现在 `_gift_on_card:1556` 送礼点击后，首选 `close_button_1` 1.5s 未找到，1s 后回退 `close_button` 成功关闭 `give_gift` |
| `_handle_occupied_seat:N - No occupant for seat N` | W | 7 | `18:27:50`, `19:28:58`, `19:51:23`, `20:48:23`, `23:31:42`, `03:38:18`, `09:11:26` | 是 | 事件驱动（进出座竞态），非周期 |
| `react_to_page:N - No events triggered, pressed back to exit unknown page` | W | 3 | `23:09:37`, `23:09:42`, `00:01:50` | 是 | 事件驱动（未知页面退回），非周期 |
| `handle:N - Failed to find greet button` | W | 2 | `23:42:07`, `08:58:14` | 是 | 事件驱动（欢迎按钮缺失），非周期 |
| `ensure_release_date:N - Failed to query song release date ... HTTP Error 500` | W | 2 | `19:55:04`, `21:01:50` | 是 | 外部接口 HTTP 500，孤立自愈 |
| `_handle_occupied_seat:N - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat N` | E | 1 | `19:49:08` | 是 | 孤立业务状态冲突，紧接着 `press_back` + `collapse` 自愈 |
| `wait_for_any_element:N - wait_for_any_element: ['playlist_item_container', 'playlist_entry'] 超时` | E | 1 | `20:00:25` | 是 | **非 `run75-OBS-4` 复发**：实为 `fav_20`（`/fav` 我的收藏）点击「全部播放」后读歌单超时自愈（`20:00:30` 仍成功播歌） |
| `_read_queue:N - 播放已开始但读不到歌单: Failed to find play list entry` | W | 1 | `20:00:25` | 是 | 与上一条同事件（自愈） |

**周期性判定结论（已证实）**：当前构建稳态段**不存在**固定间隔/轮询驱动的 WARNING 或 ERROR。

---

## 4. 整点 Timer 与业务健康核对

- `12-27 18:01:27`：`Loaded 33 timers from database` → `Timer manager started` → **`timers_running=true`**。
- `12-27 18:00`：**错过**（因服务 `18:01:14` 才启动，属服务不可用窗口）。
- **`12-27 19:00 .. 12-28 09:00` 共 15 个整点**：**全部准点触发（`15/15`）并出现 `Playback started ... requester=Timer`**（`19:00` `keyword_19+theme_home`、`20:00` `fav_20`、`21:00` `keyword_21`、`22:00` `keyword_22`、`23:00` `keyword_23_1+theme_sleep+timer_23`、`00:00` `notice_0+keyword_0`、`01:00` `theme_1+keyword_1`、`02:00` `keyword_2`、`03:00` `keyword_3`、`04:00` `keyword_4`、`05:00` `keyword_5`、`06:00` `playlist_6`、`07:00` `playlist_7`、`08:00` `playlist_8`、`09:00` `keyword_9+theme_morning`）。
- **锁与健康标记（当前构建）**：
  - `ui_lock`：**226 acquired / 226 released**（`diff={}`，全量配平）
  - `chat_backfill`：**46 acquired / 46 released**
  - `play_mode_key drift=0`、`Online users count mismatch=4`（D 级）、`room_name_in_dialog=23`（D 级）、`_toggle=16`（正常房管/操作函数名日志）、`Application stopped=0`、`logger 设置完成=2`、`Silent command suppressed=168`、`NoneType=0`、`Read timed out=0`、`HTTPConnectionPool=0`、`Radar timeout=0`。
  - 静默间隔 `>300s` 共 11 处（`315..1205s`），均为安静房间时段，无 `Application stopped`。

---

## 5. 遗留项与新增观察项逐条结论

| 编号 | 主题 | 本轮结论 | 证据 |
|---|---|---|---|
| **run78-N7** | `Observability._ensure_writer()` 无 `stop()`，`AppContainer.__init__` 每次重试起新 daemon 线程 | **已定性、有界、稳态不累积（观察项）** | 稳态 `3092043` 4 次采样零增长（`Threads=7→7→7→7`）；失败重试期 `09:34..18:01` 共产生 `119` 个目录（每个 `2h` 窗口 ~28 个目录/孤儿线程，窗口到期退出即由 `run.sh` 拉起归零）。源码：`src/ushareiplay/core/observability.py:68-90`、`src/ushareiplay/bootstrap/container.py:212-213`、`src/ushareiplay/__main__.py:19,62-80`。建议后续排期增加幂等 `stop()` |
| **run78-N1** | Note9 失联（tailscale offline） | **已恢复** | `12-27 18:01:15` 建连成功；当前 `tailscale` `active; direct`、`adb` 在线、`InChatReady`、`timers_running=true`（恢复由人工重启触发） |
| **run78-N2** | Appium node 02:59 崩溃 | **未复发** | `3090376` 自 `12-27 17:56:05` 起运行 15h+ 稳定，HTTP 200 |
| **run78-N3** | 主日志静默与 `timers_running=false` | **已解除** | 当前主日志实时活跃、`timers_running=true`（`18:01:27` 启动） |
| **run78-N5** | 失联期 6 个整点未触发 | **已恢复** | `19:00..09:00` 15 个整点全部准点触发成功（`18:00` 因 `18:01` 启动必然错过） |
| **run78-N6** | 失败重连路径线程/fd 泄漏（PR #626） | **未复发（回归通过）** | `3092043` 连续 4 次采样 `Threads=7 / TOTAL_FD=13 / SOCK_FD=3 / VmRSS=120,152 kB` 零增长 |
| **run75-OBS-2** | `16:00 radio_16` 自然触发 | **未验证** | `12-28 16:00` 尚未到达 |
| **run75-OBS-4** | QQ 音乐 `search_box` 未找到（`keyword`） | **未复现** | `12-27 20:00:25` 的 `[E]` 是 `/fav` 收藏页读歌单超时自愈，非 `search_box` |
| **run76-OBS-5/6/7** | 派对关闭 / `query_music:349` / stale `userRoot` | **未复现** | 段 C 签名表无对应条目 |
| **run74-DEFER-2/3/4** | 猜你喜欢 XML / `daily` 副标题 / UI 截图 | **未验证** | 本阶段不触碰 UI 采集 |
| **AC-LIVE / AC-CONTENTION / AC-PROD** | 资料卡 / 资源争用 / 连续性 | **通过** | 流式 `0.741s / 12.9 MiB`，`Application stopped=0` |
| **D4 / M1 / W2 / M2 / M3 / W1 / run69-P1/P2** | 历史缺陷回归 | **均未复现** | `NoneType=0`, `Read timed out=0`, `HTTPConnectionPool=0`, `Radar timeout=0` |
| **AC-008** | 真机功能验收 + 部署后生产进程曲线复验 | **待执行（设备已在线）** | 生产曲线已满足零增长，真机功能验收可留待验收节点执行 |
| **run73-DEFER-1** | Orca `identity_unproven` | **未验证** | 本阶段不触碰 Orca 运行时 |
| **run79-N1** | `17:45..18:01` 失败启动序列 | **已查清** | `17:45:06` 前一 2h 窗口到期 → `run.sh` 7s 拉起（`17:45:13`）→ 指数退避重试至 `17:57:44` → `17:56:05` 人工重启 `appium.sh` → `18:01:13` 人工重启 `run.sh` → `18:01:15` 建连成功 |
| **run79-N2** | `Threads=7 / VmRSS=117 MB` 增量判定 | **已定性为正常基线** | 建连并运行 15h+ 后 4 次采样完全平直（零增长） |
| **run79-N3** | 人工重启 vs PR #625 `run.sh` 自动重启守护 | **守护已证实生效** | 虽 `17:56`/`18:01` 为人工触发，但 `11:36:57` / `13:39:41` / `15:42:26` / `17:45:13` 连续 4 次证实 `run.sh` 在 7200s 退出后 6-7s 自动拉起 |

---

## 6. GitHub issue 巡检（只读查询，`2026-12-28 09:14 CST`）

```text
gh issue list --repo forchain/UShareIPlay --state open --limit 50                                           → []
gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open --limit 50 → []
gh pr list   --repo forchain/UShareIPlay --state open --limit 20                                           → []
```

- **本轮纳入开发计划的 issue 清单**：**无（已查询、当前为空，因此无 issue 需要关闭）**。

---

## 7. A/B 判定与下一轮关注点

**判定：B（仅观察，不进入修复链）**

### 下一轮关注点

1. **run78-N7**：虽然稳态不累积且失败窗有界（≤7200s 退出释放），若希望消除失败期孤儿 `observability-writer-*` 线程，可后续排期给 `Observability` 增加幂等 `stop()` 并在 `AppContainer` 重建前调用。
2. **run75-OBS-2**：确认 `12-28 16:00` 的 `radio_16` 自然触发。
3. **送礼关卡片回退**：`close_button_1` 9/9 回退到 `close_button`，可后续评估是否调整候选选择器顺序以减少 W 级日志。
4. **`/fav` 收藏页读歌单**：观察 `20:00:25` `fav_20` `['playlist_item_container', 'playlist_entry']` 超时是否复发。
5. **同网段设备**：`iphone-15-pro-max` / `iphone-se-gen-2` 仍离线（外部事项，不影响本服务）。
