# Execution Report — run81 巡检（2026-12-31）

## 结论摘要
- **服务健康结论**：**HEALTHY（运行正常，未发生停机，无需重启）**。`w1:p1`（`appium.sh` / Appium `2.13.1` `ready: true`）与 `w1:pB`（`run.sh` / `ushareiplay`）均在线，Note9 在线（`transport_id:92`），业务日志持续推进至 `12-31 09:10:08`，`Traceback=0`。
- **本轮是否存在需要改代码的缺陷**：**是**。共确认 **2 项代码缺陷**（DEF-81-1、DEF-81-2）；A 类与 D 类**无需代码改动**。
- **报告范围**：只读巡检，未修改源码、未创建 PR、未部署、未合并。

## 缺陷清单

| 编号 | 类别 | 级别 | 是否需要代码改动 | 现象 | 证据（文件:行号） | 根因判断 | 建议修复范围 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **DEF-81-1** | B（QQ 音乐搜索入口） | 中 | **是** | 24h 内 10 次 `Search entry not found on QQ Music home page`，导致 `playlist` / `next` 多次 2/2 失败（非 A 类次生，非选择器失效） | `UShareIPlay_2026-12-30_09-17-09.log:518-534` (`:playlist 摸鱼时间 官方`); `UShareIPlay_2026-12-30_11-59-41.log:1391-1409` (`:next 谁能避开恋爱这件事 张天赋`); `UShareIPlay.log:4159-4165, 4460-4476, 5388, 8885, 8896` | `Navigator.navigate_to_element()`（`navigation.py:104-106`）把底部常驻导航 `home_nav` 当作「已在首页顶部」直接返回；`QQMusicHandler.query_music()`（`qq_music_handler.py:322-336`）在 `key == 'home_nav'` 时未点击 `home_nav` 切回/回顶，仅等待 `search_entry` 20s + `search_box` 5s，重试走完全相同路径导致确定性复败。选择器本身正常（同窗口 `10:43/10:58/11:09/11:12:37/11:17/11:22/11:24` 均成功） | 仅修改 `qq_music_handler.py` `query_music()`（或 `navigation.py`）：当 `home_nav` 返回但未找到 `search_entry` 时，显式点击 `home_nav` 激活/回顶后再查一次（或补充单元测试覆盖） |
| **DEF-81-2** | C-ERR（座位核验） | 低 | **是** | `_handle_occupied_seat` 记录 3 次 `[E] Souler <user> is already in seat N`，并在确认前已发出 `Welcome <user>!` | `UShareIPlay.log:3192-3198` (`12-30 17:37:57`, 𝐎𝐫𝐞𝐨.！🍪 seat 10); `UShareIPlay.log:4755-4761` (`12-30 22:02:31`, 𝐎𝐫𝐞𝐨.！🍪 seat 10); `UShareIPlay.log:8689-8695` (`12-31 08:41:43`, Outlier seat 9) | `src/ushareiplay/modules/seat/use_cases.py:1292-1306` 在用户**已经坐在自己预订座位上**（正常幂等态）时，不仅提前发了 `Welcome`，还将 `souler_name_text == username` 打成 `logger.error` | `src/ushareiplay/modules/seat/use_cases.py:_handle_occupied_seat`：将 `souler_name_text == username` 降为 `INFO`（幂等跳过），并评估是否将 `Welcome` 移至确认需操作后发送 |
| **OBS-81-1** | A（Appium/adb） | 观察项 | **否** | 12-31 凌晨出现 4 个断链窗（`03:32`、`05:17`、`05:45`、`06:09`），共 8 次 `初始化 Appium Remote Driver 失败` + 4 次 `Appium 连接检测失败`（`Connection refused`） | `UShareIPlay.log:7337-7380` (`03:32:14→03:42:36`, 10m22s); `7656-7697` (`05:17:14→05:27:36`, 10m22s); `7707-7747` (`05:45:24→05:49:44`, 4m20s); `7866-7907` (`06:09:01→06:19:22`, 10m21s) | **夜间 Tailscale/adb 设备链路掉线**（报错仅见 `emulator-5554`，Note9 `transport_id` 已升至 `92`）叠加 **Appium 子进程在异常窗内重启**：远端 `ps` 证实 `appium.sh`（PID `3090364`）自 `Dec 27 17:56:05` 持续运行未退，而 `node appium`（PID `691194`）启动于 `Dec 31 06:10:07`，与 `UShareIPlay.log:7883`（`06:10:07 Connection refused`）秒级吻合。均由 `appium.sh` 看门狗 + 服务重连自动恢复。符合 **ADR-0014** 边界 | 无需改代码；如需降低频率属运维侧排查（Tailscale 夜间保活 / 手机省电策略） |
| **OBS-81-2** | C-WARN（座位读空） | 观察项 | **否** | 24h 内 14 次 `[W] _handle_occupied_seat:1288 - No occupant for seat N` | `UShareIPlay.log:8083-8088` (`12-31 07:20:35..39`, seat 10) | 滚动至目标行后 `reading.label` 为空（用户离座或面板读取竞态），代码安全早退并收起面板，无副作用 | 无需改代码 |
| **OBS-81-3** | D（低频噪声） | 可接受噪声 | **否** | `close_button_1` 1.5s 超时（14 次）、`scroll_container_until_element` 达最大滑动次数（6 次）、`Failed to find greet button`（4 次）、`打不开在线用户抽屉`（3 次） | `UShareIPlay_2026-12-30_11-59-41.log:695,708,1485,2039`; `UShareIPlay.log:655,2244,2572,2594,2793,3072,4035,7814,7828,8032,8698` 等 | 均为事件驱动的短超时兜底/瞬态 UI 竞争（如弹窗/招呼条已消失、回填锚点越窗），不阻塞主流程 | 无需改代码，**暂无需登记 issue**（符合 `AGENTS.md` 日志静默与最小改动原则） |

## 关键日志证据原文

### A 类 — `UShareIPlay.log:7337-7380`、`7866-7907`
- `12-31 03:32:14 [E]_log_init_driver_failure:457 - 初始化 Appium Remote Driver 失败:` → `Unable to find an active device or emulator with OS 10. The following are available: emulator-5554`
- `12-31 03:33:19 [E]_log_init_driver_failure:457 - Appium 连接检测失败:` → `[Errno 111] Connection refused`
- `12-31 03:42:36 [I]_init_driver:521 - Appium 连接已恢复（期间抑制重复失败日志 3 次）`
- `12-31 06:10:07 [E]_log_init_driver_failure:457 - Appium 连接检测失败:`（与 `ps` 中 `node appium` PID `691194` 启动时间 `Thu Dec 31 06:10:07 2026` 完全一致）
- `12-31 06:19:22 [I]_on_driver_reinit:557 - Driver reinitialized and propagated to subscribers`

### B 类 — `UShareIPlay_2026-12-30_09-17-09.log:518-524`
- `12-30 09:00:15 [I]navigate_to_element:105 - 已回到首页: home_nav，无法继续返回`
- `12-30 09:00:36 [W]wait_for_element:66 - Element search_entry:com.tencent.qqmusic:id/sub_edit_text not found within 20 seconds`
- `12-30 09:00:41 [W]wait_for_element_clickable:114 - Clickable element search_box:com.tencent.qqmusic:id/searchItem not found within 5 seconds`
- `12-30 09:00:41 [W]query_music:335 - Search entry not found on QQ Music home page`
- `12-30 09:00:41 [W]execute:264 - Command 'playlist' failed on first attempt (Failed to query music playlist), retrying (1/1)...`

### C 类 — `UShareIPlay.log:3196-3198`、`4759-4761`、`8693-8695`
- `12-30 17:37:57 [I]_handle_occupied_seat:1300 - Opened seat 10 card to check the occupant`
- `12-30 17:37:57 [E]_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`
- `12-30 22:02:31 [E]_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`
- `12-31 08:41:43 [E]_handle_occupied_seat:1306 - Souler Outlier is already in seat 9`

### D 类 — 频次汇总
- `close_button_1 not found within 1.5 seconds`: 14 次
- `scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content`: 6 次
- `Failed to find greet button`: 4 次
- `[online_drawer] state:scrape_online_users 打不开在线用户抽屉`: 3 次
