# 修复报告 — run 20（2026-12-12）

## 结论

**本轮巡检无新增问题，无需修复。**

patrol run20 的判定为「本轮无新增问题」：24h 窗口内所有 `[E]` 签名均属于 **`#575` 部署前的旧构建**；当前部署构建（`UShareIPlay.log`，`HEAD ff85aeb9`，自 02:11:03 起）为 `[E]=0 / [W]=3 / [C]=0 / traceback=0`，且 run19 的三条主签名（D1/D2/D3）在当前构建均未出现。

据此走 no-op 路径：**未修改任何源码、测试、配置或远端服务**，仅产出本报告并把巡检报告复制进本工作树。

- 本工作树 `HEAD`：`ff85aeb95c28774a1a82e7a8cc6360a4ca2843cb`（`fix(seat): 名片多等渲染再取名，暂停与重试不再刷假 ERROR (#575)`），与巡检时远端部署的构建一致。
- 工作树改动：仅新增 `docs/patrol/run20-patrol-report.md`（从 patrol 工作树复制）与本文件；无 `src/` / `tests/` / 配置改动。

---

## 1. 服务健康状态（沿用 patrol 报告，本轮未重启）

| 项 | 状态 | 证据 |
|---|---|---|
| Appium | **健康** | `curl http://127.0.0.1:4723/status` → `HTTP=200`，`ready:true`，build 2.13.1 |
| adb 设备 | **两台均 online** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`；无 offline/unauthorized |
| SharePlay 进程 | **在跑** | pids `901293`（`bash ./run.sh`）、`901320`（`uv run ushareiplay`）、`901323`（`.venv/bin/python3 …/ushareiplay`），均于 02:10:48/49 启动 |
| 主监控循环 | **存活** | 最新业务行 05:15:00 `send_playing_message`，距巡检收尾约 3 分钟 |
| 本轮重启 | **无** | 未执行 `./appium.sh`、`bash ./run.sh`、Ctrl+C 或 kill；窗口内的 6 次服务启动全部发生在巡检开始之前 |

---

## 2. 当前部署构建的日志计数

当前构建 `UShareIPlay.log`（02:11:03 → 05:15:00）：

```
[E] = 0    [W] = 3    [C] = 0    traceback = 0
```

3 条 `[W]` 全部为既有良性 / 既有已知歌单面，无连续重复告警：

| 时间 | 签名 | 判定 |
|---|---|---|
| 02:12:29 | `wait_for_element:55`（`room_name_in_dialog` 2s 未取到） | **BENIGN**：启动瞬间探测，同一秒 `Initialized room name from UI: theme=助眠, title=自然声音` 成功 |
| 02:57:54 | `_do_refresh_online_users:155`（scraped 5 / expected 6，自动重试一次） | **BENIGN**：02:57:59 `Detected no_more_data` 正常收尾 |
| 03:00:37 | `get_playlist_info:543`（`play_mode_key drift` recorded=unknown, detected=random） | **既有已知歌单面**（run19 契约，不重开） |

`#575` 新增的两条座位名片分级日志在当前构建中的计数也均为 0：

```
[W] seat card is on screen but the nickname had not rendered = 0
[E] tapping the avatar did not open a seat card             = 0
```

---

## 3. 仍未修复但已知的既有签名（排名沿用 patrol §3.2）

窗口内 `[E]` 合计 65 条，**0 条属于新增回归**，均为 `#575` 之前的历史签名；当前构建（02:11 起）`[E]` 全部归零。以下为仍处于「已知、暂不修」状态的既有签名：

| # | 签名 | 窗口内次数 | 当前构建 | 状态 |
|---:|---|---:|---:|---|
| 1 | `wait_for_any_element ['souler_name','user_name']`（座位名片，D1） | 23 | 0 | 既有已知；`#575` 已修（1.5s→4s、quiet、分级） |
| 2 | `_init_driver`（Appium 初始化失败，16:33 单点） | 13 | 0 | 既有已知；仅旧构建 |
| 3 | `confirm_seat`（座位面板确认按钮未找到） | 7 | 0 | 既有已知 |
| 4 | `wait_for_any_element ['soul_webview']`（D3 公告编辑） | 4 | 0 | 既有已知；`#575` 已修 |
| 5 | `wait_for_any_element ['edit_notice_confirm']`（D3 公告编辑） | 4 | 0 | 既有已知；`#575` 已修 |
| 6 | `send_message`（D2 暂停期误报） | 3 | 0 | 既有已知；`#575` 已加 `is_interrupted()` 早返回 |
| 7 | `_restore_mic`（恢复麦克风按钮未找到） | 3 | 0 | 既有已知 |
| 8 | `expand_and_find_desks`（展开座位面板取不到桌位） | 3 | 0 | 既有已知 |
| 9 | `expand_rescan_and_collapse`（异常中断展开重扫） | 2 | 0 | 既有已知 |
| 10 | `_handle_occupied_seat`（`is already in seat N`） | 1 | 0 | 既有已知 |
| 11 | `click_element_at`（单次点击异常） | 1 | 0 | 既有已知 |
| 12 | `wait_for_any_element ['go_back','minimize_screen','home_nav']`（未知页面兜底） | 1 | 0 | 既有已知 |

**关于 D2 / D3 的措辞说明**：这两项已在 `#575` 中修复并部署，但当前窗口内**没有触发条件**（无 `!stop` / 无暂停事件、无公告编辑事件），因此本轮日志既不能证明其生效、也不能证明其失效——应表述为 **「未验证（unverified）」而非「已损坏（broken）」**。D1 则有 4 次真实在座探测作正面证据。

---

## 4. 残余风险（沿用 patrol 报告）

1. **样本偏小**：当前构建 3 小时内仅 4 次在座探测（凌晨房间无人换座），D1「0 失败」的统计置信度有限，建议在白天活跃时段继续复核失败率。
2. **D2/D3 未被触发**：暂停与公告编辑在当前窗口均未发生，修复是否生效需等下一次真实事件才能从日志确认。
3. **D1 的归零早于 `#575` 部署**：00:55 重启后失败率即已为 0，不能排除设备/界面状态因素；若后续复发，需按 run19 §5 的思路检查名片是否真的弹出。
4. **Appium 启动 banner 不在可读回滚内**：本轮以 `/status` 200 + 进程存活 + 活会话判定健康；若后续 Appium 升级改变端口/基路径，探测方式需调整。
5. **歌单失败面仍在**：`get_playlist_info` / `_read_playlist_items` / `execute` 仍偶发（当前构建 1 条 drift），按 run19 契约不重开，但仍是用户可见的残留风险（`/info` 可能显示「播放模式: 未知」）。

---

## 5. 改动声明

本轮为 no-op：

- **未修改任何源文件**（`src/`）。
- **未修改任何测试文件**（`tests/`）。
- **未修改任何配置文件**（含 `config.yaml` / `config.local.yaml` / `appium.sh`）。
- **未重启任何组件、未触碰任何远端服务**，未 commit / push / 部署。
- 唯一产出：本报告，以及从 patrol 工作树复制进来的 `docs/patrol/run20-patrol-report.md`。两文件均**留在未提交状态**，交由下游 PR 任务统一提交。
