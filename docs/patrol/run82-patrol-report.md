# run82 巡检报告（2027-01-01）

## 1. 总结论

- **服务健康结论**：**HEALTHY**（`w1:p1` Appium `2.13.1` `ready:true`、`w1:pB` SharePlay `95249d4` 在线、Note9 `transport_id:92` 与 Tailscale `direct` 正常、`status.json` 秒级新鲜 `InChatReady`、资源 3 次采样零增长）。详见 [run82-health-report.md](run82-health-report.md)。
- **是否需要重启服务**：**不重启**。
- **是否需要走修复链**：**否（本轮无需改代码的缺陷）**。
- **GitHub Issue / PR 巡检（`forchain` 账号）**：全部为空（详见第 6 节）。

## 2. 头号问题：`Dec 31 09:32:06` SharePlay 重启根因

**结论：非崩溃、非段错误（segfault）、非 OOM；为 run81 合并 PR #628（`95249d4`）后的计划部署重启。**

证据：
1. 轮转日志 `UShareIPlay_2026-12-31_09-32-01.log`（共 9,214 行）尾部为正常业务 INFO，无 `Traceback`、无 `Application stopped`：
   - `12-31 09:32:01 [I]skip_song:213 - Skipped 牵手 by 苏芮`
   - `12-31 09:32:01 [I]handle_song_quality_check:414 - Skipped low quality song: 牵手`
2. 内核日志 `journalctl -k --since "2026-12-31 09:00:00"` 中 **无任何** Python/SharePlay/Appium 的 `segfault` / `killed process` / `oom`（仅有一条无关桌面进程 `orca-ide[273984] trap int3` 于 `Dec 31 10:51:42`）。
3. `UShareIPlay.log` 起始于 `12-31 09:32:19 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler`（`logger 设置完成=2`），对应 `artifacts/20261231-093208-8badd391`，运行提交为 `95249d4`（commit 时间 `Thu Dec 31 09:31:28 2026 +0800`，即 run81 部署重启时刻）。
4. `run80-遗留-1`（segfault）：**24h 窗口内零复现**。

## 3. 24h 窗口与日志统计

- **窗口**：`2026-12-31 09:03:47` ~ `2027-01-01 09:03:47` CST（两层过滤：仅 `UShareIPlay_2026-12-31_09-32-01.log` + `UShareIPlay.log`，按时间戳严格裁剪）。
- **窗口外背景（未计入 24h）**：run81 记录的 4 次夜间 adb/Tailscale 断链（`12-31 03:32/05:17/05:45/06:09`）及 `node appium` 重启（`12-31 06:10:07`）。
- **窗口内级别分布**：`D=6498`、`I=6231`、`C=156`（自定义用户/控制台事件，非 CRITICAL）、`W=110`、`E=4`；`Traceback=0`、`Application stopped=0`、`logger 设置完成=2`。

### 24h `[E]` / `[W]` 签名聚合表

| 签名 | 级别 | 次数 | 首末时刻 | 样本行 / 位置 | 归因 |
| --- | --- | --- | --- | --- | --- |
| `scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | W | 19 | `12-31 09:52:42`..`01-01 00:35:21` | `sweep:553` | 噪声（回填锚点越窗，run81 为 6 次，升至 19 次，留作观察） |
| `Failed to query song release date ... HTTP Error 500: Internal Server Error` | W | 18 | `12-31 15:14:08`..`12-31 22:41:49` | `ensure_release_date:329` | 外部接口 500（不阻塞播放，新增观察项 **OBS-82-1**） |
| `Clickable element close_button_1:cn.soulapp.android:id/iv_close not found within 1.5 seconds` | W | 14 | `12-31 09:26:58`..`01-01 08:47:21` | `wait_for_element_clickable:114` | 噪声（短超时兜底，run81 为 14 次，持平） |
| `No occupant for seat <N>` | W | 13 | `12-31 09:26:38`..`01-01 08:48:10` | `_handle_occupied_seat:1288` | 观察项 **OBS-81-2**（离座/面板读空，run81 为 14 次，持平） |
| `Failed to find greet button` | W | 9 | `12-31 09:47:55`..`01-01 08:48:11` | `handle:84` | 噪声（招呼条瞬态消失，run81 为 4 次） |
| `Chat window was already open at start of send_message, closing it first` | W | 4 | `12-31 11:12:22`..`12-31 11:39:49` | `send_message:151` | 自愈（发送前自动关窗） |
| `No events triggered, pressed back to exit unknown page` | W | 3 | `12-31 11:20:01`..`12-31 23:57:48` | `react_to_page:685` | 自愈（未知页回退） |
| `未找到座位面板按钮，无法切到 '展开' 状态` | W | 2 | `01-01 00:02:24`..`01-01 00:02:25` | `_toggle:309` | 瞬态 UI（紧随福袋弹窗超时） |
| `Element went stale before click; skip this click attempt` | W | 2 | `12-31 12:01:28`..`01-01 06:02:10` | `click_element_at:151` | 自愈（元素失效跳过） |
| `Clickable element input_box_entry ... not found within 10 seconds` | W | 2 | `12-31 17:18:38`..`12-31 17:18:48` | `wait_for_element_clickable:114` | 瞬态 UI（派对关闭重进前） |
| `座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | E | 1 | `12-31 17:18:53` | `expand_and_find_desks:435` | 瞬态 UI（`17:18:49` 抽屉未打开、`17:19:05` `派对关闭了`） |
| `wait_for_any_element: ['lucky_bag_claim_operation', 'lucky_bag_claim_open'] 超时` | E | 1 | `01-01 00:02:22` | `wait_for_any_element:416` | 瞬态 UI（福袋领取窗口未弹出） |
| `wait_for_any_element: ['accompaniment_button_on', 'accompaniment_button_off'] 超时` | E | 1 | `01-01 00:38:57` | `wait_for_any_element:416` | 瞬态 UI（`acc` 首次尝试超时重试） |
| `wait_for_any_element: ['accompaniment_text_off', 'accompaniment_text_on', 'more_entry'] 超时` | E | 1 | `01-01 00:39:10` | `wait_for_any_element:416` | 瞬态 UI（`acc` 重试阶段超时） |
| `Element search_entry ... not found within 20 seconds` | W | 1 | `12-31 11:55:36` | `wait_for_element:66` | **DEF-81-1 命中并自愈**（见第 4 节） |
| 其余单次 W（`verify_focus_consistency`、`StaleObjectException`、`try_get_attribute`、`update topic too frequently`、`派对关闭了`、`打不开在线用户抽屉`、`manage_admin`、`playing_favourite`、`studio_version`、`skip` 并发拒单等） | W | 18 | 窗口内零散 | 详见 `/tmp/run82_logs.out` | 业务拒绝 / 瞬态 UI / 噪声（无需改代码） |

> 注：`Search entry not found on QQ Music home page` = **0**；`Playback failed` = **0**；`Connection refused` = **0**；`Unable to find an active device` = **0**；`[E] ... is already in seat N` = **0**。`driver_reinit` 仅 1 次（`01-01 00:00:51`，紧随 `!stop` 恢复，非网络断链）。

## 4. run81 遗留项逐条验证结论

| 编号 | 主题 | 24h 实测证据 | 结论 |
| --- | --- | --- | --- |
| **DEF-81-1**（PR #628） | `home_nav` 回退点击 | `Search entry not found`: **0**（run81 为 10）；`home_nav` 命中 `58` 次。`12-31 11:55:36` 出现 1 次 `search_entry` 20s 超时后，`11:55:37` 命中 `[I]query_music:329 - Clicked home_nav to reveal QQ Music search entry`，同秒找到 `search_entry`，`11:55:49` 一次完成点歌（`Added 追风筝的孩子 (Live)...`） | **已验证生效** |
| **DEF-81-2**（PR #628） | 同用户已占座日志降级 | `[E] ... is already in seat N`: **0**（run81 为 3）；`[I]_handle_occupied_seat:1306 - Souler ... is already in seat N, skipping`: **4**（`12-31 14:18:38`、`17:27:06`、`19:46:08`、`20:03:55`） | **已验证生效** |
| **OBS-81-1** | 夜间 adb/Tailscale 断链 | 24h 窗口内 `Connection refused=0`、`Unable to find an active device=0`（窗口外 4 次仅作背景） | **维持观察（本轮零复现）** |
| **OBS-81-2** | `[W] No occupant for seat N` | **13 次**（run81 为 14 次，`seat 9/10`） | **维持观察（持平）** |
| **OBS-81-3** | 低频噪声 | `scroll_container_until_element` **19**（↑，原 6）、`close_button_1` **14**（=）、`Failed to find greet button` **9**（↑，原 4）、`打不开在线用户抽屉` **1**（↓，原 3） | **维持噪声（`scroll_until` 纳入下轮观察）** |
| **run80-遗留-1** | segfault 自愈重启 | `journalctl -k` 零 Python/Appium segfault；`12-31 09:32:06` 重启系 PR #628 部署 | **未复现** |
| **run80-遗留-2** | `/timer stop` 跨重启不持久化 | `timers_running=true`（按 run80 裁定未投递任何 timer 命令） | **设计议题，非本轮待办** |
| **run81-遗留-3** | 远端 `/tmp` 19 个 `r81*`/`run81*` | `ls -la /tmp/r81* /tmp/run81*` 返回 `No such file or directory` | **已清理** |

## 5. 定时器 24h 核查

窗口覆盖 `12-31 10:00` ~ `01-01 09:00` 共 **24 个整点**：
- **正常触发（18 个）**：`10:00`、`11:00`、`12:00`、`18:00`、`19:00`、`20:00`、`21:00`、`22:00`、`23:00`、`01:00`、`02:00`、`03:00`、`04:00`、`05:00`、`06:00`、`07:00`、`08:00`、`09:00`（全部 `_trigger_timer` 入队并重新调度至次日，零报错）。
- **人工停止（5 个：`13:00`~`17:00`）**：`12-31 12:36:51` 管理员 `𝐎𝐫𝐞𝐨.！🍪` 静默执行 timer 停止（`Timer manager stopped`）；`17:21:27` 重新启动，`_skip_expired_repeat_timers` 跳过 backlog 并顺延次日。
- **临时暂停（1 个：`00:00`）**：`12-31 23:59:32` `!stop` 暂停定时器，`01-01 00:00:41` 恢复，`_skip_expired_repeat_timers` 跳过 `notice_0`/`keyword_0`。

## 6. GitHub Issue / PR 巡检结论

使用 `forchain` 账号复核：
- `gh issue list --label ready-for-agent --state open` → **空**（`no issues match your search in forchain/UShareIPlay`）
- `gh issue list --state open` → **空**（`no open issues in forchain/UShareIPlay`）
- `gh pr list --state open` → **空**（`no open pull requests in forchain/UShareIPlay`）

结论：本轮无待纳入开发计划的 issue 或 PR。

## 7. 必修项 / 未验证项 / 留给下一轮的观察项

- **必修项**：无（**本轮无需改代码的缺陷**）。
- **未验证项**：
  1. `01-01 00:38:57` 与 `00:39:10` 两次 `acc`（伴奏菜单）超时仅单次出现，未在受控环境下复现，暂不判为代码缺陷。
  2. 远端 `HEAD`（`95249d4`）仍无对应 Git tag（`git tag --points-at HEAD` 为空），属 CI 侧状态，未手工造 tag。
- **留给下一轮的观察项**：
  1. **OBS-82-1**：`ensure_release_date:329` 外部歌曲发行日期接口 `HTTP Error 500`（本轮 18 次，集中于 `12-31 15:14`~`22:41`），观察是否持续或恢复。
  2. **OBS-81-3**：`scroll_container_until_element` 达到最大滑动次数（本轮 19 次，较 run81 的 6 次上升），关注是否继续增长。
  3. **OBS-81-1 / OBS-81-2**：继续追踪夜间断链与 `No occupant for seat N`（本轮 0 / 13）。
  4. **远端 `/tmp/run82*` 临时文件**：收尾或获准写远端时可清理。
