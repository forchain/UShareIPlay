# run83 巡检报告（2027-01-02）

## 1. 总结论

- **服务健康结论**：**HEALTHY**（`w1:p1` Appium `2.13.1` `ready:true`、`w1:pB` SharePlay `95249d4` 在线、Note9 `transport_id:97` 与 Tailscale `direct` 正常、`status.json` 秒级新鲜 `InChatReady`、资源 3 次采样零增长）。详见 [run83-health-report.md](run83-health-report.md)。
- **是否需要重启服务**：**不重启**。
- **是否需要走修复链**：**否（本轮无需改 SharePlay 代码的缺陷）**。但 24h 内发生 **2 次** 同源的「手机端 Tailscale 失联 → adb 掉线 → Appium 重启自愈」事件（`OBS-81-1` 复现），已列为重点观察项。
- **GitHub Issue / PR 巡检（`forchain` 账号）**：全部为空（详见第 6 节）。

## 2. 头号问题：`2027-01-02 03:26:53` Appium `node` 进程重启根因

**结论：非 segfault、非 OOM、非 `appium.sh` 看门狗主动杀进程；根因为手机端 Note9 Tailscale 断链 → adb 失联（与 `OBS-81-1` 及 run81 夜间断链同源），随后 `node appium` 异常退出并由 `appium.sh` 的 `run_appium_supervised` 自动拉起。24h 窗口内同类事件共发生 2 次。**

### 代码机制确认（已证实）
- [appium.sh](../../appium.sh) 中 `watchdog_loop`（L175-L211）仅执行 `adb_disconnect` / `adb_connect_once` 修复 adb 传输层，**不会** kill/restart Appium。
- `run_appium_supervised`（L226-L266）仅在 `appium` 进程以非零退出码结束时自动重启；因此 `appium.sh`（PID `3090364`/`3090374`）自 `Dec 27 17:56:05` 未变而 `node appium` 从 `691194` 变为 `1668915`（`Jan 2 03:26:53`），证明是 `node appium` 自身退出了。
- [container.py](../../src/ushareiplay/bootstrap/container.py)（L442-L526）中 `_init_driver` / `_log_init_driver_failure` 不包含任何杀进程或重启 Appium 的逻辑。

### 两次同源事件时间线（`journalctl` + `UShareIPlay.log` 交叉证实）

| 事件 | 起止时段（持续） | 手机 Tailscale 失联证据 | Appium 退出与恢复证据 |
| --- | --- | --- | --- |
| **事件 1** | `01-01 23:44:51` .. `23:51:14`（`6m23s`） | `23:45:14` `tailscaled` 报 `open-conn-track: timeout opening (TCP ... => 100.82.196.24:5555) to node [1bjXW]; online=no, lastRecv=1m48s`（推断约 `23:43:26` 失联），`derp-20 does not know about peer [1bjXW]` | `23:44:51` `Unable to find an active device (OS 10)`；`+66s`（抑制 4 次重复）后 **`23:45:57` `Connection refused`**（Appium 退出重启）；`23:47:03` 恢复响应（仍缺设备）；`23:50:43` Tailscale 恢复 `via=direct`；`23:51:14` `Appium 连接已恢复` → `Driver reinitialized` |
| **事件 2（当前 PID 由来）** | `01-02 03:25:47` .. `03:36:10`（`10m23s`） | `03:25:50` `tailscaled` 报 `open-conn-track: timeout opening (TCP ... => 100.82.196.24:5555) to node [1bjXW]; online=no, lastRecv=1m37s`（推断约 `03:24:13` 失联），`derp-20 does not know about peer [1bjXW]` | `03:25:47` `Unable to find an active device (OS 10)`；`+65s`（抑制 4 次重复）后 **`03:26:52` `Connection refused`**；**`03:26:53` 新 `node appium` PID `1668915` 启动**；`03:27:58` 恢复响应（仍缺设备）；`03:36:02`/`03:36:04` 新拉起 `logcat`（`1671832`）与 `uiautomator2`（`1671858`）；`03:36:10` `Appium 连接已恢复` → `03:36:11 Driver reinitialized` → `03:36:25` 恢复播歌；`03:36:20` `tailscaled` 报 `rebind-default-route-change` 及 `peer=[1bjXW] via=direct`；Note9 adb `transport_id` `92` → `97` |

- **内核日志排查（已证实）**：`journalctl -k --since "24 hours ago" | grep -iE "segfault|killed process|oom|out of memory"` → **零命中**（排除 OOM / 内核级段错误）。
- **业务影响**：两次断链期间均无 `Traceback`、无 `Application stopped`、无人工介入；恢复后即正常点歌/播歌（`03:36:25` 起连续播歌至 `09:08:31`）。
- **未证实环节**：`w1:p1` 缓冲区（`27564` 行）已滚出 `03:26:52`，且 `appium.sh` 未将输出落盘，无法拿到 `node appium` 退出的精确 `exit_code` 与 Node 堆栈；两次均在 `Unable to find an active device` 后精确 ~65–66s（4 次抑制后）触发 `Connection refused`，推断为 Appium 在无设备会话创建期间异常退出。

## 3. 24h 窗口与日志统计

- **窗口**：`2027-01-01 09:09:57` ~ `2027-01-02 09:09:57` CST（两层过滤：仅 `UShareIPlay.log`，按时间戳严格裁剪；`UShareIPlay_2026-12-31_09-32-01.log` 完全在窗口外，未计入）。
- **窗口内统计**：总行数 `6,776`（覆盖 `01-01 09:10:38` .. `01-02 09:08:31`）；级别分布：`I=3495`、`D=2679`、`C=71`（用户/控制台事件，非 CRITICAL）、`W=44`、`E=10`；`Traceback=0`、`Application stopped=0`、`logger 设置完成=0`（SharePlay 未重启）。

### 24h `[E]` / `[W]` 签名聚合表（合计 `W=44, E=10`）

| 签名 | 级别 | 次数 | 首末时刻 | 样本位置 / 说明 | 归因 |
| --- | --- | --- | --- | --- | --- |
| `Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds` | W | 8 | `01-01 10:27:26`..`01-02 08:56:22` | `wait_for_element_clickable:114` | 噪声（短超时兜底，run82 为 14） |
| `No occupant for seat <N>` | W | 7 | `01-01 10:05:53`..`01-02 08:55:49` | `_handle_occupied_seat:1288`（seat 9/10） | 观察项 **OBS-81-2**（run82 为 13，下降） |
| `Failed to query song release date for <SONG>: HTTP Error 500: Internal Server Error` | W | 7 | `01-01 16:06:29`..`01-01 21:38:00` | `ensure_release_date:329` | 外部接口 500（**OBS-82-1**，run82 为 18，下降） |
| `scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 4 | `01-01 17:22:25`..`01-02 06:38:11` | `sweep:553` | 噪声（run82 为 19，本轮回落至 4） |
| `初始化 Appium Remote Driver 失败:`（`Unable to find an active device or emulator with OS 10`） | E | 4 | `01-01 23:44:51`..`01-02 03:27:58` | `_log_init_driver_failure:457`（另有抑制重复日志 4+1+4+3 次） | 外部断链（**OBS-81-1**，见第 2 节） |
| `Appium 连接检测失败:`（`[Errno 111] Connection refused`） | E | 2 | `01-01 23:45:57`..`01-02 03:26:52` | `_log_init_driver_failure:457` | 自愈重启瞬间（**OBS-81-1**，见第 2 节） |
| `Failed to find greet button` | W | 2 | `01-01 10:57:16`..`01-02 08:55:51` | `handle:84` | 噪声（run82 为 9，下降） |
| `Stale element reference for soul_webview:cn.soulapp.android:id/webview_soul` | W | 2 | `01-01 12:02:36`..`01-02 06:02:11` | `wait_for_element_clickable:119` | 自愈（元素失效重试） |
| `No events triggered, pressed back to exit unknown page` | W | 2 | `01-01 17:19:31`..`01-02 08:11:15` | `react_to_page:685` | 自愈（未知页回退） |
| `play_mode_key drift detected in playlist UI`（`random→list`、`list→random`） | W | 2 | `01-01 16:00:13`..`01-01 17:00:16` | `get_playlist_info:599` | 瞬态 UI 状态漂移 |
| `派对关闭了` | W | 1 | `01-01 17:19:40` | `try_enter_existing_party:350` | 瞬态 UI |
| `Room profile not grounded, will retry on next return` | W | 1 | `01-01 17:19:49` | `ensure_synced_on_return:1953` | 瞬态 UI（紧随派对关闭） |
| `[online_drawer] state:scrape_online_users 打不开在线用户抽屉` | W | 1 | `01-01 18:01:42` | `drawer_session:641` | 噪声（run82 为 1，持平） |
| `Update title too frequently` / `Stale go_back` / `still in cooldown period` | W | 3 | `01-01 18:02:42`..`01-01 18:02:43` | `_classify:555` / `wait_for_element_clickable:119` / `_flush_row:904` | 业务拒绝（改标题冷却） |
| `wait_for_any_element` 超时 + `navigate_to_element` 第 1 次未检测到元素 + `search_box` 10s 超时 + `failed to find search box` + `Failed to query music: 摩羯摩羯` + `Playback failed` + `retrying (1/1)` | E×3 / W×4 | 7 | `01-01 19:16:06`..`01-01 19:16:18` | 点歌「摩羯摩羯」首试失败 | 自愈（`19:16:24` 命中 `home_nav`，`19:16:50` 重试播放成功） |
| `Seat 3: tapping the avatar did not open a seat card within 4.0s` | E | 1 | `01-02 08:11:10` | `avatar_card:690` | 瞬态 UI（单次未复现） |

> 注：`Search entry not found on QQ Music home page` = **0**；`[E] ... is already in seat N` = **0**；`InvalidSessionId` = **0**；`Max retries exceeded` = **0**。

## 4. run82 遗留项逐条验证结论

| 编号 | 主题 | 24h 实测证据 | 结论 |
| --- | --- | --- | --- |
| **DEF-82-1**（PR #628） | `home_nav` 回退点击 | `Search entry not found`: **0**；`home_nav` 命中 **24 次**（含 `01-01 19:16:24` 重试点歌时回到首页并在 `19:16:50` 播放成功） | **维持生效** |
| **DEF-82-2**（PR #628） | 同用户已占座日志降级 | `[E] ... is already in seat N`: **0**；`[I]_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10, skipping`: **3 次**（`01-01 10:27:07`、`10:57:15`、`23:29:19`） | **维持生效** |
| **OBS-82-1** | `ensure_release_date:329` HTTP 500 | **7 次**（`01-01 16:06:29`..`21:38:00`，较 run82 的 18 次显著下降，不阻塞播放） | **维持观察（下降）** |
| **OBS-81-2** | `[W] No occupant for seat N` | **7 次**（`01-01 10:05:53`..`01-02 08:55:49`，`seat 9/10`，较 run82 的 13 次下降） | **维持观察（下降）** |
| **OBS-81-3** | 低频噪声 | `scroll_container_until_element` **4**（↓，原 19）、`close_button_1` **8**（↓，原 14）、`Failed to find greet button` **2**（↓，原 9）、`打不开在线用户抽屉` **1**（=，原 1） | **维持噪声（未继续上升，不升级）** |
| **OBS-81-1** | 夜间 adb/Tailscale 断链 | **本轮复现 2 次**（`01-01 23:44:51` 与 `01-02 03:25:47`），直接关联 `03:26:53` Appium `node` PID 更换（见第 2 节） | **升级为重点观察项（不需改 SharePlay 代码）** |
| **run80-遗留-1** | segfault 自愈重启 | `journalctl -k` 零 segfault / OOM；`03:26:53` 重启非内核级段错误 | **未复现** |
| **run80-遗留-2** | `/timer stop` 跨重启不持久化 | `timers_running=true`（按 run80 裁定未投递任何 timer 命令） | **设计议题，非本轮待办** |
| **run81-遗留-3** | 远端 `/tmp` `r81*` / `run81*` | 确认不存在 | **已清理** |
| **run82-遗留-1** | 远端 `/tmp/run82*` | 只读确认仍存在 **18 个文件**（未删） | **待获准写远端时清理** |

## 5. 定时器 24h 核查

窗口覆盖 `01-01 10:00` ~ `01-02 09:00` 共 **24 个整点**：
- **正常触发（22 个）**：`01-01 10:00`~`23:00`（14 个）与 `01-02 02:00`~`09:00`（8 个），全部 `_trigger_timer` 入队，无定时器报错。
- **人工暂停（2 个：`01-02 00:00`、`01:00`）**：`01-01 23:58:18` 控制台执行 `!stop`（`paused: True`、`Timer manager paused`）；`01-02 01:12:12` 再次执行 `!stop` 恢复（`paused: False`、`Timer manager resumed`），`_skip_expired_repeat_timers` 跳过 `notice_0`/`theme_1`/`keyword_0`/`keyword_1` backlog 并顺延至次日。

## 6. GitHub Issue / PR 巡检结论

使用 `forchain` 账号复核（查询后已切回原账号 `OutlierChainer`）：
- `gh issue list --label ready-for-agent --state open` → **空**（`no issues match your search in forchain/UShareIPlay`）
- `gh issue list --state open` → **空**（`no open issues in forchain/UShareIPlay`）
- `gh pr list --state open` → **空**（`no open pull requests in forchain/UShareIPlay`）

结论：本轮无待纳入开发计划的 issue 或 PR。

## 7. 必修项 / 未验证项 / 留给下一轮的观察项

- **必修项**：无（**本轮无需改 SharePlay 代码的缺陷**）。
- **可选改进建议（非阻塞）**：为 `appium.sh` 增加 stdout/stderr 日志落盘，以便未来 `node appium` 异常退出时保留 `exit_code` 与 Node 堆栈。
- **未验证项**：
  1. `01-01 23:45:57` 与 `01-02 03:26:52` 两次 Appium `Connection refused` 时的精确 `exit_code` 与 Node 堆栈（`w1:p1` 已滚出缓冲且未落盘）。
  2. `01-02 08:11:10` 单次 `Seat 3` 头像卡打开超时（4.0s）未复现，暂不判为代码缺陷。
  3. 远端 `HEAD`（`95249d4`）仍无对应 Git tag（`git tag --points-at HEAD` 为空），未手工造 tag。
- **留给下一轮的观察项**：
  1. **OBS-81-1（重点）**：继续追踪手机端 Note9 Tailscale 断链与 ~65s 后 Appium 重启的关联频率（本轮 2 次）。
  2. **OBS-82-1**：`ensure_release_date:329` HTTP 500（本轮 7 次，较 run82 的 18 次下降）。
  3. **OBS-81-2**：`No occupant for seat N`（本轮 7 次，较 run82 的 13 次下降）。
  4. **OBS-81-3**：`scroll_container_until_element` 等噪声（本轮全线下降，继续保持）。
  5. **远端 `/tmp/run82*`（18 个）与本轮 `/tmp/run83_*` 临时文件**：收尾或获准写远端时清理。
