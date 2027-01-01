# run82 验收报告（2027-01-01 · 无改动轮）

- **最终判定**：**`PASS-with-DEFER`**
- **GO / NO-GO 建议**：**`GO`**（本轮无需合并与部署，线上构建 `95249d4` 基础功能未受影响，可进入收尾归档）
- **验收时间窗**：`2027-01-01 09:14:01` ~ `09:20:01+08:00`（两次只读快照间隔 **6 分钟 0 秒**）
- **验收产物目录**：[docs/acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/](../acceptance/blackbox-acceptance/2027-01-01-run82-acceptance/)

## 1. 逐条验收项结果

| 编号 | 验收项 | 结论 | 证据来源 | 核心实测 |
| --- | --- | --- | --- | --- |
| **AC-001** | 部署构建一致性 | **已证实（PASS）** | `snapshot1.out` | `HEAD == origin/main == 95249d4`（PR #628）；遗留仅 `?? 200/260/300`；`git tag --points-at HEAD` 为空（CI 未打 tag，未手工造 tag）；最新 `artifacts/` 为 `20261231-093208-8badd391` |
| **AC-002** | 服务在线与探活 | **已证实（PASS）** | `snapshot1.out` + `snapshot2.out` | SharePlay `306912/764417/764420` 与 Appium `3090364/3090374/691194` PID 恒定；Appium `/status` 两次 HTTP 200 `ready:true` (`2.13.1`)；adb 双设备；Tailscale `active; direct` |
| **AC-003** | 房间与运行时状态 | **已证实（PASS）** | `snapshot1.out` + `snapshot2.out` | 两次 `status.json` 均为 `InChatReady`、锚点 `["message_content","input_box_entry"]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current==party_id_target=="FM15321640"`、`timers_running=true` |
| **AC-004** | 主业务链路推进 | **已证实（PASS）** | `snapshot2.out` | `UShareIPlay.log` 从行 `13564` 推进至 `13647`（**+83 行**，含 `skip_song`、`send_playing_message`、座位面板扫描与在线抽屉刷新） |
| **AC-005** | 日志健康 | **已证实（PASS）** | `snapshot1.out` + `snapshot2.out` | 6m 验收窗口 `W=0, E=0, Traceback=0, Application stopped=0, logger 设置完成=0`；24h 窗口 `C=156, D=6506, I=6235, W=110, E=4, Traceback=0, Application stopped=0, logger 设置完成=2` |
| **AC-006** | 定时器触发 | **未验证（验收窗口未跨整点）** | `snapshot1.out` | `09:14`–`09:20` 未到整点；24h 窗口独立检索到 `07:00:00`/`08:00:01`/`09:00:00` 均正常 `_trigger_timer` 入队并顺延至 `2027-01-02` |
| **AC-007** | 资源稳定性（≥5m） | **已证实（PASS）** | `snapshot1.out` + `snapshot2.out` | 6m 两次采样 `Threads`、`TOTAL_FD`、`SOCK_FD` 全部零增长；`ushareiplay` `VmRSS` `115180→115260 kB`（+80 kB），`node appium` `229932→228960 kB`（-972 kB） |
| **AC-008** | DEF-81-1（`home_nav`） | **已证实（24h 窗口） / 未触发（6m 窗口）** | `snapshot1.out` + `snapshot2.out` | 24h `Search entry not found=0`；`12-31 11:55:36` `search_entry` 20s 超时后 `11:55:37` `Clicked home_nav to reveal QQ Music search entry` 并同秒找到 `search_entry` |
| **AC-009** | DEF-81-2（自占座降级） | **已证实（24h 窗口） / 未触发（6m 窗口）** | `snapshot1.out` + `snapshot2.out` | 24h `[E] ... is already in seat N=0`；`[I]_handle_occupied_seat:1306 ... skipping=4`（`14:18:38`/`17:27:06`/`19:46:08`/`20:03:55`） |
| **AC-010** | 观察项回归复核 | **已证实无回归（DEFER 观察）** | `snapshot1.out` + `snapshot2.out` | 6m 验收窗口各观察项均为 0；24h：`OBS-82-1=18`（`OK_INFO=23`）、`OBS-81-3=19`、`OBS-81-2=13`、`OBS-81-1=0/0` |

## 2. 冒烟与稳定性结论

- **服务连续性**：未重启服务，无进程崩溃或 `Traceback`。
- **业务在线性**：6 分钟内完成一次低质歌跳过并播报、一次座位面板扫描、一次在线用户抽屉刷新，锁释放干净。
- **远端零污染**：只读执行，未投递公屏/timer 命令，未触碰 `?? 200/260/300`、`config.local.yaml`、`data/room_state.json`。

## 3. 未验证项与 Deferred 项

1. **AC-006（定时器）**：验收窗口 `09:14`–`09:20` 未跨越整点 → 未验证（引用 24h 整点证据）。
2. **DEF-81-1 / DEF-81-2 的验收窗口触发**：6 分钟窗口内未触发该两条路径 → 未演练（已用独立脚本在 24h 运行日志中复核命中样本）。
3. **CI tag**：远端 `HEAD`（`95249d4`）无对应 Git tag，未手工造 tag。
4. **观察项**：`OBS-82-1`（外部接口 500）、`OBS-81-3`（`scroll_container_until_element` 达最大滑动）、`OBS-81-2`（`No occupant for seat N`）继续留给后续轮次观察。

## 4. 远端临时文件说明

本轮在远端 `/tmp/` 仅新增只读验收脚本与输出：`/tmp/run82_accept_s1.{b64,py,out}`、`/tmp/run82_accept_s2.{b64,py,out}`（未删除历史 `/tmp/run*` 文件）。
