# run35 巡检第一步：远端健康检查（当前健康；窗口内有一次已由前序人工恢复的 P2 停机）

- 主控 task：`task_bf97e8770ef0`；dispatch：`ctx_b0f91588fe98`；run id：`run_58dbbe2e1202`；轮次：run35（2026-12-14 20:00 CST）。
- 时间基准：远端 `2026-12-14 20:11 CST`（24h 统计）→ `20:18:58 CST`（收尾取证）。`date +%Z` = `CST`（UTC+08:00）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部只走 `herdr --machine ushare-play-103 pane list/run/read`；**未 ssh/scp/rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端仓库文件、未 reset/checkout/stash/clean、未 `git pull`、未关 issue**。
- 远端仓库：分支 `main`，HEAD **`540da846`（#586）**；`git status --short` 仍为 ` M appium.sh` + `?? 260` + `?? 300`（历史遗留，保持原样，未清理、未提交）。
- 本阶段**未执行任何恢复动作**（开端即健康，按任务 §5「服务健康时不要重启」）。

---

## 0. 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 服务是否正常 | **是（当前健康，无需恢复）** | Appium `/status` = **200 / `ready:true`**（build 2.13.1）；adb 两台 `device`；SharePlay 三件套自 `16:34:58` 稳定运行；主日志持续活跃到 `20:14:32+`，当前 run `Application stopped`=0、`paused:True`=0。 |
| 是否触发恢复 | **否** | 开端即健康；未重启、未 kill、未改远端。 |
| 窗口内是否发生停机 | **是：4 次 P2 + 1 次部署停** | `22:02→22:26`、`08:44→10:10`、`12:21→15:10`、**`16:27:04→16:35:12`（本轮新增）**；部署停 `05:54:33→05:55:40`。 |
| 16:27 停机根因 | **P2 复发（第 4 次，Note9 adbExec 超时）** | `16:27:02` `_init_driver` 失败：`Error getting device platform version … adbExec … 'Comma…'` → `16:27:03 RemoteDisconnected` → `16:27:04 Application stopped`。与 `08:44`、`12:21` 同签名。 |
| 16:27 恢复者 | **非本轮巡检** | 新进程 `appium.sh`/`node appium` 起于 `16:34:54/55`，服务三件套起于 `16:34:58`，`logger 设置完成 16:35:12`；run34 已于 `15:15` 结束、run35 于 `20:00` 开始，故为**前序人工/运维恢复**。 |
| 24h 可用性 | **≈79.9%（停机合计 17337s ≈ 4h48m57s）** | 4 次 P2（17270s）+ 1 次部署（67s）÷ 86400s。另有 `!stop` 暂停 6087s（进程存活，未计入停机）。 |
| 当前构建 | **#586（`540da846`）** | 进程自 `16:34:58` 起，build 未变（无新 pull）。 |
| Appium | **健康** | `1788015 /bin/bash ./appium.sh` @`16:34:54`、`1788018 node …/appium` @`16:34:55`；`/status` 200。 |
| adb | **两台 online** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。 |
| SharePlay | **运行中** | `1788036 bash ./run.sh`、`1788058 uv run ushareiplay`、`1788063 …/python3 …/bin/ushareiplay`，均 `16:34:58`；`16:35:13 开始主监控循环`。 |
| 日志心跳 | **活跃** | 主日志末条推进到 `20:10:02`（后续 grep 见 `20:14:32`）；无 W/E 之外的异常。 |
| 是否改远端文件 | **否** | 仅在 `/tmp` 写只读脚本/输出；未触碰 ` M appium.sh`、`260`、`300`、`config.local.yaml`。 |

> 一句话：**远端当前健康——`#586`（`540da846`）自 `16:34:58` 起稳定运行，Appium 200/ready、adb 两台 device、日志活跃、本 run 无停机无暂停。窗口内最严重事件是 `16:27:04` 的 P2 复发（Note9 adbExec 超时）造成 488s 停机，已由前序人工在 `16:34:54/58` 恢复；本轮无需恢复动作。**

---

## 1. 面板清单（`pane list`，20:10 取）

| 面板 | 标题 / 用途 | cwd |
|---|---|---|
| `w1:p1` | `./appium.sh`（**Appium 面板**，进程存活） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:pB` | `./run.sh`（**SharePlay 服务面板**，focused） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p9` / `w1:pA` | 仓库 shell（只读取数在 `w1:p9`） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p5` / `w1:pC` | logs shell（未动） | `/home/tony/github.com/forchain/logs` |
| `w1:p3` | `tail -f ../logs/chat.log`（占用，未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w1:p6` | sqlite_web（未动） | `/home/tony/github.com/forchain/UShareIPlay` |
| `w2:p1` | ChainerTrader（不使用，未动） | `/home/tony/github.com/forchain/ChainerTrader` |

---

## 2. 当前健康快照（`20:10:02 → 20:18:58 CST`，`w1:p9`）

```text
date = 2026-12-14 20:18:58 CST
HEAD = 540da846 (#586)
GIT  = M appium.sh ; ?? 260 ; ?? 300   （历史遗留，未动）

PROCS（etimes 单位秒）
 1788015  13455  Mon Dec 14 16:34:54 2026  /bin/bash ./appium.sh
 1788018  13455  Mon Dec 14 16:34:55 2026  node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
 1788036  13452  Mon Dec 14 16:34:58 2026  bash ./run.sh
 1788058  13451  Mon Dec 14 16:34:58 2026  uv run ushareiplay
 1788063  13451  Mon Dec 14 16:34:58 2026  .venv/bin/python3 .../bin/ushareiplay
 1792247  12200  Mon Dec 14 16:55:49 2026  adb ... am instrument ... uiautomator2 ...
  331827 360210  Thu Dec 10 16:15:39 2026  io.appium.settings   （设备侧，非服务进程）

APP /status = HTTP 200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}

ADB = emulator-5554 device ; goldens-galaxy-note9.tail70818.ts.net:5555 device

LOG = /home/tony/github.com/forchain/logs/UShareIPlay.log
  末条 20:10:02（后续见 20:14:32）；当前 run  Application stopped=0，paused:True=0

NO DAEMON：systemctl 无 appium/ushare 单元（rc=1）；crontab 无相关项（rc=1）
APPIUM LOG：~/.appium 仅 node_modules+package.json，无 *.log；journalctl -u appium = No entries
journal 自 16:20 起无 appium/oom/killed 记录
```

- **稳定性**：当前 run 自 `16:34:58` 起已连续运行约 3h44m（至 `20:18`），无二次重启、无 `Application stopped`、无暂停。

---

## 3. 窗口内停机与恢复时间线（24h：`12-13 20:11 → 12-14 20:11`）

```text
12-13 22:02:08 Application stopped          → 停机（P2：Note9 掉线，35× _init_driver）     1486s
12-13 22:26:54 logger 设置完成               → 恢复
12-13 22:29:22 !stop → paused:True           → 暂停（进程存活，不计停机）                 6087s（至 00:10:58）
12-14 00:10:58 logger 设置完成               → #584 部署重启（解除暂停）
12-14 05:54:33 Application stopped           → 计划部署停                                  67s
12-14 05:55:40 logger 设置完成               → 恢复（#585）
12-14 08:44:11 Application stopped           → 停机（P2：Note9 adbExec 60s）              5153s
12-14 10:10:04 logger 设置完成               → 恢复（run33）
12-14 11:42:16 logger 设置完成               → #586 部署
12-14 12:21:27 Application stopped           → 停机（P2 复发：Note9 adbExec 60s）        10143s
12-14 15:10:30 logger 设置完成               → 恢复（run34）
12-14 16:27:04 Application stopped           → 停机（P2 复发 #4：Note9 adbExec 超时）       488s
12-14 16:35:12 logger 设置完成               → 恢复（前序人工/运维，非本轮）
```

- **停机合计**：P2 `1486 + 5153 + 10143 + 488 = 17270s`；部署 `67s`；合计 **17337s ≈ 4h48m57s**，占 24h 的 20.1% → **可用性 ≈ 79.9%**。
- **暂停（进程存活，不计停机）**：`22:29:22–00:10:58`（6087s，`!stop` 后由 00:10:58 部署重启解除）。
- `logger 设置完成` 共 8 次（窗口内），`Application stopped` 共 5 次（4 P2 + 1 部署）。
- **同比**：run34 窗口可用性 ≈66.6%（含 `12-13 16:35→19:54` 的 3h19m 老停机）；本轮该段已滚出窗口，故可用性回升到 ≈79.9%。**但窗口内 P2 停机次数由 3 次增为 4 次**（新增 `16:27` 一次 488s）。

### 3.1 16:27 停机的原始证据（`UShareIPlay_2026-12-14_16-27-04.log`）

```text
12-14 16:16:10 [I]send_playing_message:123 - Hidden "暧昧 - 王菲 • Di Dar 1995-12-01"
12-14 16:27:02 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
   Error getting device platform version. Original error: Error executing adbExec. …
12-14 16:27:03 [E]_init_driver:445 - 初始化 Appium Remote Driver 失败:
   ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))
12-14 16:27:04 [I]stop:94  - Timer manager stopped
12-14 16:27:04 [I]stop:407 - Application stopped
```

- 与 `08:44:08/10`、`12:21:24/26` 完全同签名（Note9 `adbExec` 60s `getprop` 超时 → Appium 退出 → `_init_driver` 失败 → `Application stopped`）。**非代码回归，属外部设备/adb 链路。**
- `16:27:04` 之后主日志断档 488s，直到 `16:35:12` 新 run 才恢复——停机期间主日志静默（N4 复现，见巡检报告）。

---

## 4. 本轮执行过的远端命令（全部只读）

```text
herdr ... pane list
herdr ... pane run w1:p9 "echo <b64>|base64 -d > /tmp/run35_snap.sh && bash … > /tmp/run35_snap.txt"   # 健康快照
herdr ... pane run w1:p9 "python3 /tmp/an35.py  > /tmp/an35.out"    # 24h 分段统计
herdr ... pane run w1:p9 "python3 /tmp/an35b.py > /tmp/an35b.out"   # 当前 run W/E 明细 + 停机归因 + dt0 上下文
herdr ... pane run w1:p9 "python3 /tmp/an35c.py > /tmp/an35c.out"   # 16:37/16:44/18:53 上下文 + skip/取消签名
herdr ... pane run w1:p9 "bash /tmp/run35_o16.sh > /tmp/run35_o16.out"  # O16/N2/进程与暂停/停机计数
```

- 远端 `/tmp` 只读文件：`run35_snap.sh/.txt`、`an35.py/.out`、`an35b.py/.out`、`an35c.py/.out`、`run35_o16.sh/.out`。
- **未做**：ssh/scp/rsync、`session attach`、`pane focus`、`server stop`、改远端源码、reset/checkout/stash/clean、`git pull`、创建/删除 `260`/`300`、重启任何进程、关/开 issue。

---

## 5. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| 16:27 Appium 退出根因 | 【推断】 | `~/.appium` 无 `*.log`、`journalctl -u appium` 无条目、journal 无 OOM/killed（O16 未解决），只能从 `_init_driver` 错误文本推断为 Note9 `adbExec` 超时。 |
| 16:27 恢复操作者 | 【推断】 | PID 起始时间 `16:34:54/58` 表明是人工/运维重启；run34/run35 均不在场（O17 的 SIGTERM 方式未知）。 |
| Note9 链路为何在 `16:27` 超时 | 【推断】 | 缺设备侧 adb/Tailscale 日志；`16:16` 前正常，`16:27` 起 `getprop` 超时。 |
| 停机期间是否有漏处理消息 | 【未验证】 | `16:27:04–16:35:12` 无服务进程，chat.log 在该区间无记录。 |
