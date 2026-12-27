# UShareIPlay run78 健康检查报告

- **轮次**：run78（Run `run_91df26505b92`，首轮快照 `2026-12-27 09:09:36 CST`，二次快照 `2026-12-27 09:11:58 CST`）
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`）
- **远端构建**：`d7ededad70f504a38d7ca898a4995931eb562cac`（`fix(runtime): run.sh 与 appium.sh 异常退出自动重启守护，除非手动停服 (#625)`，`main` 分支；`git describe --tags --exact-match` 返回 `no tag exactly matches`，以 CI tag `v0.364.2` 为准）
- **远端 `git status --short`**：`?? 200`、`?? 260`、`?? 300`（历史遗留物，保持原样）
- **恢复动作**：**无（未重启 Appium，未重启 SharePlay）** — 按铁律「adb 无法建立连接 → 终止后续步骤」执行。

---

## 1. 远端面板核对（`herdr --machine ushare-play-103 pane list`）

| 面板 | 标题 | 操作 |
|---|---|---|
| `w1:p1` | `./appium.sh` | 仅 `pane read`（**未注入**） |
| `w1:p3` | `tail -f ../logs/chat.log` | 未触碰 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password` | 未触碰 |
| `w1:pB` | `./run.sh` | 仅 `pane read`（**未注入**） |
| `w1:p9` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 只读检查脚本注入（快照 1/2、日志流式分析） |
| `w1:pA` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 只读线程检查与 `d2` 尾部读取 |
| `w1:p5` / `w1:pC` | `~/github.com/forchain/logs` | 未触碰 |
| `w2:p1` | `~/github.com/forchain/ChainerTrader` | 无关，未触碰 |

---

## 2. 快照 1（`2026-12-27 09:09:36 CST`）与快照 2（`2026-12-27 09:11:58 CST`）

### 2.1 进程与监听端口（已证实）

| PID | PPID | 起于 | 运行时长 | CPU 时间 | 角色 / 状态 |
|---|---|---|---:|---:|---|
| `2173271` | `4183306` | Dec 25 23:19:02 | 1d09h50m | 00:00:00 | `/bin/bash ./appium.sh`（主脚本） |
| `2173291` | `2173271` | Dec 25 23:19:03 | 1d09h50m | 00:00:33 | `/bin/bash ./appium.sh`（adb 看门狗子进程） |
| **`2816179`** | `2173271` | **Dec 27 02:59:42** | 06h09m52s | 00:00:26 | `node /usr/local/bin/appium --allow-insecure=...`（**★ 新 PID**，监听 `0.0.0.0:4723`） |
| `2173751` | `4183315` | Dec 25 23:20:54 | 1d09h48m | 00:00:00 | `bash ./run.sh`（守护主脚本，全程未重启） |
| `2173784` | `2173751` | Dec 25 23:20:54 | 1d09h48m | 00:00:00 | `uv run ushareiplay` |
| `2173787` | `2173784` | Dec 25 23:20:54 | 1d09h48m | 00:45:51 | `.venv/bin/ushareiplay`（主线程 `wchan=hrtimer_nanosleep`、`State=S`、`VmRSS=124260 kB`、`20` socket fd、**`Threads=258`**） |
| `331827` | `2069012` | Dec 10 16:20:34 | 16d16h49m | 00:00:02 | `io.appium.settings`（WayDroid 侧） |

- **Appium HTTP**：`curl http://127.0.0.1:4723/status` → **`HTTP=200`**，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`（已证实）。
- **Python 线程分布**（已证实，待后续观察）：`ps -L -p 2173787` 显示 `255` 个 `futex_do_wait`、`2` 个 `hrtimer_nanosleep`、`1` 个 `poll_schedule_timeout`（OS `comm` 均为 `ushareiplay`，`VmRSS` 稳定在 `124.26 MB`、`socket fd=20`）。是否与 `driver_lifecycle.py:194-208` `_quit_bounded` 创建的 `driver-quit` daemon 线程有关：**推断（未验证）**，记为 `run78-N6`。

### 2.2 产物与日志新鲜度对比（快照 1 → 快照 2）

| 文件 | 快照 1（09:09:36） | 快照 2（09:11:58） | 结论 |
|---|---|---|---|
| `../logs/UShareIPlay.log` | `729,516 B` / mtime `12-27 03:00:50` | `729,516 B` / mtime `12-27 03:00:50` | **静态冻结**（因 PR #624 抑制重复错误签名，非进程卡死） |
| `artifacts/20261225-232056-6568bb09/status.json` | `441 B` / mtime `12-27 02:57:17` | `441 B` / mtime `12-27 02:57:17` | **静态冻结**（失联后无成功 `screen` 快照更新） |
| `artifacts/20261225-232056-6568bb09/events.jsonl` | `28,593,603 B` / 末条 `09:09:10` | **`28,597,552 B` / 末条 `09:11:11`** | **★ 实时活跃！** 按 ~121s 间隔持续写入 `driver.reinit.start` |

- `status.json` 内容（`ts=2026-12-27T02:57:17+08:00`）：`foreground_app="Unknown"`、`soul_ui_state="Unknown"`、`qqmusic_ui_state="Unknown"`、`anchors=[]`、`ui_lock="unlocked"`、`queue_size=0`、`party_id_current=party_id_target="FM15321640"`、**`timers_running=false`**。
- **`timers_running=false` 已查明根因（已证实）**：不是失联假象，而是 **`12-26 13:46:09`** 用户 `𝐎𝐫𝐞𝐨.！🍪` 点播歌单 `不约儿童Sugar` 触发了 `Timer manager stopped`（`stop:95`）。

---

## 3. 头号发现：目标设备 Note9 失联证据链（已证实，外部故障）

1. **远端 `config.local.yaml` 设备端点**（已证实，已脱敏，未记录任何密钥）：
   ```yaml
   device:
     #name: "10.147.18.245:5555"
     name: "goldens-galaxy-note9.tail70818.ts.net:5555"
   ```
   远端通过 `config.local.yaml` 覆盖了 `config.yaml` 的 LAN 地址，实际使用 Tailscale MagicDNS 端点。
2. **Tailscale 链路离线**（已证实，`09:09:36` 实测）：
   ```text
   100.82.196.24   goldens-galaxy-note9  outliertony@  android  active; relay "sin"; offline, last seen 6h ago, tx 13104 rx 0
   100.106.141.52  iphone-15-pro-max     outliertony@  iOS      offline, last seen 6h ago
   ```
   **补充线索（推断）**：同账号的 `iphone-15-pro-max` 也恰好 `offline, last seen 6h ago`，指向手机所在侧网络/路由器/供电异常。
3. **LAN 链路不可达**（已证实，`09:09:36` 实测）：
   - `ping -c 2 -W 2 192.168.8.151` → `2 packets transmitted, 0 received, 100% packet loss`
   - `timeout 5 adb connect 192.168.8.151:5555` → `failed to connect to '192.168.8.151:5555': No route to host`
4. **`adb devices -l` 仅剩 WayDroid**（已证实）：
   ```text
   emulator-5554  device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
   ```
   无 Note9（Android 10）。
5. **Appium 看门狗面板 `w1:p1` 实测**（已证实）：
   - 尾部出现 `[0ad5858c][HTTP] <-- DELETE /session/0ad5858c-b02f-4531-9d51-629da882733e 404 12 ms - 2521` 及 express 路由栈；
   - 随后持续输出 `[adb-watchdog] repair failed: endpoint=goldens-galaxy-note9.tail70818.ts.net:5555 elapsed=31s`。
6. **主日志故障窗时间线**（已证实）：
   - `12-27 02:57:17 [D]react_to_page:632` → `PageSource not ready after switch_to_app; skip auto press_back this round.`
   - `12-27 02:58:36 [E]_log_init_driver_failure:451` → `Unable to find an active device or emulator with OS 10. The following are available: emulator-5554 (13)`
   - `12-27 02:59:41 [I]_log_init_driver_failure:445` → `Appium 初始化失败签名变更（前一失败已抑制重复日志 4 次）`
   - `12-27 02:59:41 [E]_log_init_driver_failure:451` → `Appium 连接检测失败: ... [Errno 111] Connection refused`
   - `12-27 03:00:50 [E]_log_init_driver_failure:451` → `Unable to find an active device or emulator with OS 10...`（此后同签名被 PR #624 抑制，`events.jsonl` 持续记录 120s 退避重试）

---

## 4. Appium / SharePlay 健康结论与「为什么本轮不重启」

- **Appium**：**进程健康、HTTP 200 / `ready:true`**（PID `2816179`）。**不重启理由**：重启健康服务会人为制造停机，且无助于恢复已掉线的外部设备。
- **SharePlay**：**进程存活（非死锁），但业务功能性停摆 >6 小时**。`UShareIPlay.log` 冻结是 PR #624 日志去重所致，`events.jsonl` 证明 Python 仍在按 `REINIT_MAX_BACKOFF_SECONDS=120` 正常退避重试（`09:09:10 → 09:11:11`）。**不重启理由**：
  1. 按铁律「adb 建不起连接 → 终止后续步骤」；
  2. 即使重启 `run.sh`，无 Note9 也无法创建 Android 10 会话，只会白白制造一次进程切换并丢失现场（包括当前 `Threads=258` 现场）；
  3. **设备恢复后能否自动恢复已在本构建获真实实证**（见 §5.2）。

---

## 5. PR #625 守护与「设备恢复路径」结论

### 5.1 PR #625 运行态结论（已证实，首次真实触发）

- 原 `node /usr/local/bin/appium`（PID `2173292`，起于 Dec 25 23:19:03）在 `12-27 02:59` 崩溃退出（`02:59:41` Python 侧收到 `[Errno 111] Connection refused`，`02:59:42` `driver.request_timeout`）。
- `appium.sh:234-276` `run_appium_supervised` 在 **`02:59:42`** 自动拉起了新 node 进程（PID **`2816179`**），并稳定运行至今（>6h，`HTTP=200` / `ready:true`）。
- **未误判手动停服**：非 `stop_requested`、非 `exit_code=0` 场景，守护逻辑按预期工作；`run.sh`（PID `2173751`）全程未触发误重启。

### 5.2 设备恢复后是否会自动恢复？（已证实！）

- **同构建（`d7ededad` / PID `2173787`）在 `12-26 23:10:45 .. 12-27 00:53:45` 刚发生过一次完全相同的 103 分钟失联故障**（含 `23:11:51 Appium 连接检测失败: Connection refused` 与 `23:11:52 driver.request_timeout`）。
- 设备恢复后，**未重启 `run.sh` 或 `ushareiplay`**，服务即自动完成重连与订阅者传播：
  - `12-27 00:53:45 [I]_init_driver:514 - Appium 连接已恢复（期间抑制重复失败日志 49 次）`
  - `12-27 00:53:46 [I]_on_driver_reinit:550 - Driver reinitialized and propagated to subscribers`
  - `events.jsonl`：`2026-12-27 00:53:46 INFO driver.reinit.ok {'duration_ms': 130866, 'attempt_index': 5}`
- 恢复链证据闭环：`appium.sh` `watchdog_loop`（30s 修复传输层） → `DriverLifecycle.reinitialize`（120s 封顶指数退避） → `_on_driver_reinit`（重新挂载 subscribers） → 自动回到房间继续播歌/迎新。

---

## 6. 巡检脚本纪律自检

- **仅扫描显式目标**：1 个主日志（`../logs/UShareIPlay.log`，`729,516 B`）+ 1 个 run 目录（`artifacts/20261225-232056-6568bb09/events.jsonl`，`28,593,603 B`）；**未使用** `glob artifacts/2026*`。
- **流式处理**：逐行读取统计，未将全量 events 载入内存；耗时 **`1.664s`**，峰值内存 `maxrss = 13,992 kB`（约 `13.7 MB`）。
- **杂文件保护**：未触碰远端 `../logs/\[W\]`（131 B）及 `../logs/160`（131 B）。
- **边界遵守**：未改代码/配置/测试，未重启任何服务，未触碰禁注入面板，未泄漏任何密钥。
