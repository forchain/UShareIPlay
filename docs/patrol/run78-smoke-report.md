# UShareIPlay run78 冒烟验收报告

- **轮次**：run78（只读冒烟验收，`snap1` = `2026-12-27 09:14:06 CST`，`snap2` = `2026-12-27 09:17:50 CST`，间隔 **224 秒 / 3 分 44 秒**）
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仅注入 `w1:p9`，仅读 `w1:p1`）
- **上游依据**：[run78-health-report.md](./run78-health-report.md)、[run78-patrol-report.md](./run78-patrol-report.md)
- **冒烟总结论**：**`FAIL`（外部设备 Note9 仍失联，业务功能性停摆未恢复；进程/Appium/守护/退避重试本身存活正常）**
- **设备恢复判定**：**未恢复**（`adb devices -l` 仅剩 `emulator-5554`，`tailscale status` 显示 `goldens-galaxy-note9` 仍 `offline, last seen 6h ago`）
- **设备恢复后是否需要人工动作**：**不需要重启服务**（同构建 `d7ededad` 已于 `12-27 00:53:46` 实证可自动重连并恢复订阅者传播）；但**需要人工两件事**：
  1. 排查 Note9 及其同网络 `iphone-15-pro-max` 的 Wi-Fi/路由器/供电，使其恢复上线（已证实）。
  2. 设备恢复后，若需恢复整点播歌，人工发送 `/timer start`（因为 `timers_running=false` 是 `12-26 13:46:09` 用户点播歌单正常停用的，不会随重连自动开启）；并顺手核验 `run78-N6` 线程/FD 泄漏（见 §3）。

---

## 1. 两次只读快照对比表（`snap1` → `snap2`，间隔 224s）

| 指标 | 上游基准（`09:09:36`） | `snap1`（`09:14:06`） | `snap2`（`09:17:50`） | `snap2 - snap1` 增量 |
|---|---:|---:|---:|---|
| 守护/服务 PID 集合 | 6 个 PID 存活 | 同 6 个 PID | 同 6 个 PID | **无重启（0 变化）** |
| Python `2173787` CPU 时间 | `00:45:51` | `00:45:53` | `00:45:55` | `+2s` |
| Python `2173787` `Threads` | `258` | **`260`** | **`262`** | **`+2`（★ 单调增长）** |
| Python `2173787` `SOCK_FD` | `20` | **`22`** | **`24`** | **`+2`（★ 单调增长）** |
| Python `2173787` `VmRSS` | `124,260 kB` | **`124,308 kB`** | **`124,356 kB`** | **`+48 kB`（★ 单调增长）** |
| Appium `2816179` HTTP `/status` | `200 / ready:true / 2.13.1` | `200 / ready:true / 2.13.1` | `200 / ready:true / 2.13.1` | 正常 |
| `adb devices -l` | 仅 `emulator-5554` | 仅 `emulator-5554` | 仅 `emulator-5554` | **Note9 仍缺席** |
| `tailscale` Note9 | `offline, last seen 6h ago, tx 13104 rx 0` | `offline, last seen 6h ago, tx 4680 rx 0` | `offline, last seen 6h ago, tx 11388 rx 0` | **仍离线（`rx=0`）** |
| `tailscale` iPhone 15 Pro Max | `offline, last seen 6h ago` | `offline, last seen 7h ago` | `offline, last seen 7h ago` | 仍离线 |
| `UShareIPlay.log` 字节/行数 | `729,516 B` / mtime `03:00:50` | `729,516 B` / `8,214` 行 | `729,516 B` / `8,214` 行 | **`0 B / 0 行`（冻结）** |
| 主日志等级（D/I/W/E/C/TB） | `3136/4248/70/11/101/0` | `3136/4248/70/11/101/0` | `3136/4248/70/11/101/0` | **全 0** |
| `status.json` mtime / `ts` | `02:57:17` | `441 B` / `02:57:17` | `441 B` / `02:57:17` | **无刷新** |
| `events.jsonl` 字节 / 行数 | `28,593,603 B` / `09:09:10` | `28,601,501 B` / `124,992` | `28,609,399 B` / `124,998` | **`+7,898 B / +6 行`** |
| `events.jsonl` 等级（I/W/E） | `124246 / 248 / 492` | `124246 / 250 / 496` | `124246 / 252 / 500` | **`+0 I / +2 W / +4 E`** |
| `events.jsonl` 末条事件 | `09:09:10` | `09:13:12 driver.reinit.start` | `09:17:13 driver.reinit.start` | **按 ~121s 退避重试** |
| `data/room_state.json` | — | `27 B` / `12-26 08:21:15` | `27 B` / `12-26 08:21:15` | 无变化（`{"expected_party_id": null}`） |
| `Application stopped` / `logger 设置完成` | `0` / `2` | `0` / `2` | `0` / `2` | `0` / `0` |
| `ui_lock` 平衡 | `429 / 429 (diff=0)` | `429 / 429 (diff=0)` | `429 / 429 (diff=0)` | 全配平（`{}`） |

---

## 2. 12 项冒烟项逐条判定

| # | 冒烟项 | 结论 | 证据来源与状态标签 |
|---:|---|---|---|
| 1 | 进程存活 | **通过** | `appium.sh` (`2173271`)、看门狗 (`2173291`)、`node appium` (`2816179`, `Dec 27 02:59:42`)、`run.sh` (`2173751`)、`uv run ushareiplay` (`2173784`)、`.venv/bin/ushareiplay` (`2173787`, `Dec 25 23:20:54`) 在 `snap1`/`snap2` 全程稳定存活、无重启（**已证实**）。 |
| 2 | Appium HTTP | **通过** | 两次 `curl http://127.0.0.1:4723/status` 均返回 `HTTP=200`、`ready:true`、`build.version: "2.13.1"`；`w1:p1` 同步打印 `[HTTP] <-- GET /status 200`（**已证实**）。 |
| 3 | adb 设备 | **失败** | 两次 `adb devices -l` 均仅有 `emulator-5554`（WayDroid，Android 13），目标设备 Note9（Android 10）仍未出现（**已证实**）。 |
| 4 | tailscale 状态 | **失败** | 两次 `tailscale status` 均显示 `goldens-galaxy-note9 ... offline, last seen 6h ago` 且 `rx 0`（`tx` 从 `4680` 增至 `11388`）；同账号 `iphone-15-pro-max` 亦为 `offline, last seen 7h ago`（**已证实**）。 |
| 5 | 主日志增长 | **失败** | `../logs/UShareIPlay.log` 两次快照均为 `729,516 B` / `8,214` 行 / mtime `2026-12-27 03:00:50`，增量 **0 B / 0 行**。系设备失联叠加 PR #624 去重抑制，业务功能仍停摆（**已证实**）。 |
| 6 | 日志等级分布（增量） | **不适用** | `snap2 - snap1` 主日志 D/I/W/E/C/Traceback 增量全为 `0`（存量 `D:3136 I:4248 W:70 E:11 C:101 TB:0`）；实际重试记录在 `events.jsonl` 中（`+2 W / +4 E`）（**已证实**）。 |
| 7 | `status.json` | **失败** | `artifacts/20261225-232056-6568bb09/status.json` 两次均冻结在 `2026-12-27T02:57:17+08:00`（`441 B`），`foreground_app="Unknown"`、`soul_ui_state="Unknown"`、`qqmusic_ui_state="Unknown"`、`anchors=[]`、`ui_lock="unlocked"`、`queue_size=0`、`timers_running=false`（**已证实**）。 |
| 8 | `events.jsonl` | **通过（活跃但非稳态）** | 文件从 `28,601,501 B` / `124,992` 行增至 `28,609,399 B` / `124,998` 行（`+6` 行）；`non-INFO` 从 `746` 增至 `752`（`+2 WARNING:driver.reinit.start`、`+2 ERROR:driver.reinit.error`、`+2 ERROR:recovery.failed`）。证明 Python 主进程未死锁，仍在按 ~121s 退避重试（**已证实**）。 |
| 9 | 房间业务态 | **通过（冻结一致）** | `status.json` 中 `party_id_current` 与 `party_id_target` 均为 `"FM15321640"`（一致但停留在 `02:57:17`）；`data/room_state.json` 未变化（`27 B`，mtime `12-26 08:21:15`，`{"expected_party_id": null}`）（**已证实**）。 |
| 10 | `Application stopped` / `logger 设置完成` | **通过** | 两次快照 `Application stopped=0`、`logger 设置完成=2`，增量均为 `0`（**已证实**）。 |
| 11 | `ui_lock` 锁平衡 | **通过** | 两次快照均为 `UI_LOCK_ACQ_TOTAL=429`、`UI_LOCK_REL_TOTAL=429`、`DIFF=0`、`UI_LOCK_OWNER_DIFF={}`（**已证实**）。 |
| 12 | 整点 Timer | **不适用** | 本轮窗口（`09:14:06..09:17:50`）不跨整点；且 `timers_running=false` 自 `12-26 13:46:09` 点歌停止至今，叠加 `02:57:17` Note9 失联，预期未触发（**已证实**）。 |

---

## 3. 重大新增实证发现：`run78-N6` 每次失败 `driver.reinit` 稳定泄漏 1 线程 + 1 Socket FD

结合上游健康报告（`09:09:36`）与本次两次快照（`09:14:06`、`09:17:50`）：

| 时刻 | `driver.reinit.start` 累计 | `Threads` | `SOCK_FD` | `VmRSS` |
|---|---:|---:|---:|---:|
| `09:09:36`（健康报告） | `246` | `258` | `20` | `124,260 kB` |
| `09:14:06`（`snap1`） | `248`（**`+2`**） | `260`（**`+2`**） | `22`（**`+2`**） | `124,308 kB`（**`+48 kB`**） |
| `09:17:50`（`snap2`） | `250`（**`+2`**） | `262`（**`+2`**） | `24`（**`+2`**） | `124,356 kB`（**`+48 kB`**） |

- **已证实**：每发生 1 次失败的 `driver.reinit` 周期（约 121s），进程 `2173787` 精确增加 **`+1` OS 线程、`+1` socket fd、`+24 kB` RSS**（且 `Threads=262` 与 `driver.reinit.start=250` 的差值恒为 `12`，与基线工作线程数吻合！）。
- **推断（未验证）**：与上游怀疑的 `driver_lifecycle.py` `_quit_bounded` `driver-quit` daemon 线程未能随超时销毁/未关闭底层 HTTP socket 高度吻合，建议在下一轮（run79）作为代码排查项单独立项修复，避免长时间设备离线最终触及 `RLIMIT_NOFILE` 或线程上限。

---

## 4. 异常与未验证项

1. **未验证 — 设备恢复后的真实自动恢复**：由于 Note9 在本轮冒烟窗口内未上线，本轮无法现场观测本次（#2）失联的恢复过程；自动恢复结论依据同构建 `d7ededad` 在失联 #1（`12-27 00:53:46`）的历史实证（**已证实历史先例，本轮未验证**）。
2. **未验证 — `run78-N6` 具体代码根因**：本轮为只读冒烟，未阅读源码定位或修改线程/FD 泄漏点（**推断**）。
3. **脚本纪律自检**：
   - 未执行任何写操作、重启、`kill`、`adb disconnect`、`git add`、`git commit`。
   - 仅注入 `w1:p9`，仅读取 `w1:p1`，未触碰禁注入面板。
   - 远端临时文件：`/tmp/run78_smoke_snap.sh`、`/tmp/run78_smoke_snap1.out`、`/tmp/run78_smoke_snap2.out`。
   - 流式统计，未使用 `glob artifacts/2026*`。
