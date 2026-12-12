# run25 巡检第一步：健康检查 + 停机恢复

- 时间基准：远端 `2026-12-13 00:05:55 → 00:17:41 CST`（+0800，远端 `date +%Z` = `CST`）
- 远端：`tony@192.168.8.103`，全部经 `herdr --machine ushare-play-103 pane run/read`；未 ssh、未 attach、未 `pane focus`、未改远端文件、未向 `w1:p1`/`w1:pB` 注入普通文本。
- 远端仓库 HEAD：`d96a8b7f (HEAD -> main, origin/main, origin/HEAD) fix(run24): 消除补漏/实时跨路径回声与两条周期性 WARNING (#579)`；`git status --short` 仅 ` M appium.sh`（历史遗留，未触碰，未 diff、未 reset/checkout/stash/clean）。
- 分档口径沿用 `docs/patrol/run24-patrol-report.md`：【已证实】/【推断】/【未验证】。

---

## 0. 结论速览（四行）

| 项 | 结论 |
|---|---|
| **Appium 状态** | 巡检开始（00:05:55）时**已停**（`curl /status` → HTTP `000`，进程列表无 appium）；**已由本轮 00:06:34 重启**，00:07:38 起 HTTP **200** 且 `ready:true`，build `2.13.1` |
| **adb 建链状态** | **正常**：`adb connect goldens-galaxy-note9.tail70818.ts.net:5555` → `already connected`、`rc=0`；`adb devices -l` 两台均为 `device`（无 offline/unauthorized） |
| **SharePlay 状态** | **未重启、自行恢复**：三进程 PID 1225048/1225074/1225077 自 `12-12 21:11:39` 未变；Appium 恢复后于 **00:10:28** 自动重连并重新写日志，00:17:41 仍在持续输出 |
| **是否触发终止条件** | **未触发**：adb 建链成功（`device`），按规则继续执行了 Appium 重启流程 |

另：**Appium 重启过（本轮执行）；SharePlay 未启动过、未重启**（仅被动自动重连）。

---

## 1. 初始健康检查（只读，`w1:pA`）

**结论：【已证实】Appium 端口不通（服务已停）；adb 链路正常；SharePlay 三进程存活但处于退避重试；远端仓库 HEAD 与 `M appium.sh` 符合已知现状。**

时间戳：`2026-12-13 00:05:55 CST`（脚本内 `date`）

原始输出：

```text
=== TS 2026-12-13 00:05:55 CST ===
--- curl_code
000
--- curl_body

--- adb_devices
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35

--- ps
1225048 Sat Dec 12 21:11:39 2026 bash ./run.sh
1225074 Sat Dec 12 21:11:39 2026 uv run ushareiplay
1225077 Sat Dec 12 21:11:39 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
--- git_head
d96a8b7f (HEAD -> main, origin/main, origin/HEAD) fix(run24): 消除补漏/实时跨路径回声与两条周期性 WARNING (#579)
--- git_status
 M appium.sh
--- date
Sun Dec 13 12:05:56 AM CST 2026
CST
```

要点：

- `curl_code = 000` 且 `ps` 中**没有** `appium.sh` / `node .../appium` → Appium 进程已不存在（与 `w1:p1` 尾部 `uncaughtException` 后回到 shell 提示符一致）。
- SharePlay 三进程齐全，启动时间 `12-12 21:11:39`，`STAT` 均为 `S+/Sl+`，`WCHAN` = `do_wait` / `futex_do_wait` / `ep_poll`，即停在事件循环里、不在处理业务。

### 1.1 停机期间的证据（面板尾部）

`w1:p1`（Appium 面板）尾部时间戳约 `00:06:0x CST` 读取，内容为 `23:06–23:07` 的崩溃过程：

```text
[70d20ec8][ADB] Running '.../adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net:5555 shell getprop ro.build.version.release'
uncaughtException: Error executing adbExec. Original error: 'Command '.../adb -P 5037 -s goldens-galaxy-note9.tail70818.ts.net\:5555 shell 'settings delete
global hidden_api_policy_pre_p_apps;settings delete global hidden_api_policy_p_apps;settings delete global hidden_api_policy'' timed out after 20000ms'.
...
    at Timeout._onTimeout (/home/tony/.appium/node_modules/appium-uiautomator2-driver/node_modules/teen_process/lib/exec.js:122:19)
    at listOnTimeout (node:internal/timers:605:17)
    at processTimers (node:internal/timers:541:7)
tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*) $
```

`w1:pB`（SharePlay 面板）尾部同一时段为退避重试：

```text
[main]Service unavailable ([网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): [Errno 111] Connection refused ...), retry in 300s
检测到 config.local.yaml 中覆盖了元素定义: soul.elements, soul.risk_elements, qq_music.elements。此覆盖仅用于紧急修复定位符，请尽快在下一个版本中并入 config.yaml！
```

【推断】停机机理：`23:06:59–23:07:41` 对 Tailscale 设备 `goldens-galaxy-note9...:5555` 的 `adbExec` 连续 20s 超时 → uiautomator2 会话创建抛 `uncaughtException` → Appium node 进程退出；SharePlay 随即进入 `Service unavailable` 退避，直到 Appium 回来。**超时的外部根因未取到证据（见 §6）。**

---

## 2. adb 建链单独验证（只读）

**结论：【已证实】adb 建链正常，未触发终止条件。**

先读远端 `appium.sh`（`00:06:1x CST`，只读，未修改）：

```text
#!/bin/bash
adb connect goldens-galaxy-note9.tail70818.ts.net:5555
appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
```

再单独验证建链（`2026-12-13 00:06:28 CST`）：

```text
tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*) $ date '+%F %T %Z'; adb connect goldens-galaxy-note9.tail70818.ts.net:5555; echo rc=$?; adb devices -l
2026-12-13 00:06:28 CST
already connected to goldens-galaxy-note9.tail70818.ts.net:5555
rc=0
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
```

判定：`rc=0`、`already connected`、目标设备状态 `device`（非 offline/unauthorized）→ **建链成功，继续执行（终止条件未触发）**。

---

## 3. Appium 重启（`w1:p1`）与就绪验证

**结论：【已证实】Appium 已由本轮重启，00:07:38 起 `/status` 200 且 `ready:true`。**

执行面板：仅 `w1:p1`，命令 `./appium.sh`（`2026-12-13 00:06:2x CST` 下发）。进程启动时间（`ps -eo pid,lstart,cmd`）：

```text
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
```

`w1:p1` 启动输出（节选）：

```text
[Appium] Attempting to load driver uiautomator2...
[Appium] AndroidUiautomator2Driver has been successfully loaded in 3.954s
[Appium] Appium REST http interface listener started on http://0.0.0.0:4723
        http://192.168.8.103:4723/
[Appium] Available drivers:
[Appium]   - uiautomator2@3.9.3 (automationName 'UiAutomator2')
```

就绪复核（`2026-12-13 00:07:38 CST`，`bash /tmp/patrol1.sh`）：

```text
=== TS 2026-12-13 00:07:38 CST ===
--- curl_code
200
--- curl_body
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
--- adb_devices
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
--- ps
1225048 Sat Dec 12 21:11:39 2026 bash ./run.sh
1225074 Sat Dec 12 21:11:39 2026 uv run ushareiplay
1225077 Sat Dec 12 21:11:39 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
```

> 取证噪音说明：`00:07:28` 曾用内联单行命令探测，`herdr pane run` 把命令里的 `;` 转义进 URL（面板回显为 `http://127.0.0.1:4723/status\;`），Appium 因此回 `404 unknown command`。这不是服务故障；改用脚本文件 `/tmp/patrol1.sh` 复测即为上表 `200`。

---

## 4. SharePlay 自动恢复观察（关键：**未重启**）

**结论：【已证实】SharePlay 无需重启，直接由退避循环自动重连：`00:10:28` 起重新写日志，PID 全程未变。**

`w1:pB` 面板退避序列（`pane read` 统计，`00:1x CST`）：

```text
1 retry in 30s
1 retry in 60s
1 retry in 120s
1 retry in 240s
11 retry in 300s
```

最后一次 `Service unavailable` 之后即为新实例的日志首行：

```text
[main]Service unavailable ([网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): [Errno 111] Connection refused ...), retry in 300s
12-13 00:10:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
12-13 00:10:28 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
```

- 面板无 `^C` / `KeyboardInterrupt`（`grep -cE '\^C|KeyboardInterrupt'` = `0`）→ **没有人手动重启过**。
- 时间差：Appium `00:06:34` 起、`00:07:38` 确认 ready；SharePlay 在下一个 300s 退避点 `00:10:28` 重连成功，落在观察窗口内。
- 按任务规则「`run.sh` 还活着 → 等自动重连、恢复了就不要重复启动」，**未启动、未重复启动 SharePlay**。

服务端日志侧的边界（`2026-12-13 00:16:35 CST`，`bash /tmp/patrol2.sh`）：

```text
--- log_first_line
12-12 21:12:38 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
--- reconnect_markers
717:[网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))
727:12-13 00:10:28 [D]__init__:24 - AppHandler logger 设置完成: SoulHandler
733:12-13 00:10:28 [D]__init__:24 - AppHandler logger 设置完成: QQMusicHandler
```

即：`UShareIPlay.log` 是追加写，`23:07:41` 的失败段之后，`00:10:28`（第 727 行起）是新一轮实例。

---

## 5. 恢复后复核（只读）

**结论：【已证实】Appium 200/ready、两台设备 `device`、SharePlay 三进程存活且自 21:11:39 未变、主日志持续输出、Appium 侧存在活跃 UiAutomator2 会话。**

### 5.1 健康快照（`2026-12-13 00:16:12 CST`）

```text
=== TS 2026-12-13 00:16:12 CST ===
--- curl_code
200
--- curl_body
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
--- adb_devices
List of devices attached
emulator-5554          device product:lineage_waydroid_x86_64 model:WayDroid_x86_64_Device device:waydroid_x86_64 transport_id:1
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:35
--- ps
1225048 Sat Dec 12 21:11:39 2026 bash ./run.sh
1225074 Sat Dec 12 21:11:39 2026 uv run ushareiplay
1225077 Sat Dec 12 21:11:39 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
1258755 Sun Dec 13 00:06:34 2026 /bin/bash ./appium.sh
1258763 Sun Dec 13 00:06:35 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
--- git_head
d96a8b7f (HEAD -> main, origin/main, origin/HEAD) fix(run24): 消除补漏/实时跨路径回声与两条周期性 WARNING (#579)
--- git_status
 M appium.sh
--- date
Sun Dec 13 12:16:13 AM CST 2026
CST
```

### 5.2 主日志持续输出（`tail -n 30`，末行为 `00:17:41`）

```text
12-13 00:16:16 [I]scroll_to_row:442 - Scrolled seat panel to row 1 for desk 1
12-13 00:16:33 [I]inspect_occupant:371 - Inspecting occupant on seat 1 (left side)
12-13 00:17:27 [W]wait_for_element_clickable:114 - Clickable element party_setting_button:cn.soulapp.android:id/partySettingBtn not found within 5 seconds
12-13 00:17:29 [W]ensure_synced_on_return:1945 - Room profile not grounded, will retry on next return: Room title element or text not found
12-13 00:17:30 [W]drawer_session:638 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉
12-13 00:17:30 [D]handle:90 - Online users refresh failed (4/10), will retry on next tick
12-13 00:17:33 [D]press_back:70 - Pressed back button
12-13 00:17:37 [I]handle:82 - Processed risk element: collapse_seats
12-13 00:17:39 [I]_request_full_scan:608 - Focus divergence detected: focus_count=5, known_seated=0. Triggering active expansion rescan.
12-13 00:17:41 [I]expand:305 - Expanded seat panel
```

日志文件状态（`ls -lt`，`2026-12-13 00:16:1x CST`）：

```text
-rw-rw-r-- 1 tony tony   102079 2026-12-13 00:16:16.279413062 +0800 /home/tony/github.com/forchain/logs/UShareIPlay.log
-rw-rw-r-- 1 tony tony     8318 2026-12-13 00:11:45.866033653 +0800 /home/tony/github.com/forchain/logs/chat.log
-rw-rw-r-- 1 tony tony   119125 2026-12-12 21:10:21.468536966 +0800 /home/tony/github.com/forchain/logs/UShareIPlay_2026-12-12_21-10-21.log
```

### 5.3 Appium 侧活跃会话（`w1:p1`，`00:16:0x CST`）

```text
[9601dc1e][HTTP] --> POST /session/9601dc1e-d75f-475b-a10d-0ee82175a83a/element {"using":"id","value":"cn.soulapp.android:id/rightRankView"}
[9601dc1e][AndroidUiautomator2Driver@095f] Matched '/element' to command name 'findElement'
[9601dc1e][HTTP] <-- POST /session/9601dc1e-d75f-475b-a10d-0ee82175a83a/element 404 99 ms - 820
```

- `w1:p1` 尾部窗口（999 行）内活跃会话 id 只有 `9601dc1e`，说明 SharePlay 已建立**唯一一条**新会话。
- 同一窗口 `grep -c "timed out after 20000ms"` = **0** → 重启后未再出现 `adbExec` 20s 超时。
- 其中的 `404 / NoSuchElementError` 是 UI 探测找不到元素（如 `rightRankView`、`partySettingBtn`）的业务态返回，不是 Appium 服务故障。

---

## 6. 未验证 / 取不到证据的点

| 项 | 分档 | 说明 |
|---|---|---|
| `23:06–23:07` `adbExec` 20s 超时的根因（Tailscale 链路抖动 / 设备侧卡顿 / adb server 状态） | 【未验证】 | 只看到 Appium 侧的 20s 超时与应用侧 `Connection aborted`；巡检时 `adb devices` 已恢复 `device`，未保留故障瞬间的 `adb -s ... get-state` / 网络往返证据 |
| Appium node 进程的确切退出码与退出方式 | 【未验证】 | 进程非 systemd/supervisor 托管，`uncaughtException` 后直接回 shell 提示符；未查 `journalctl`/`dmesg`，也未在远端装监控 |
| Appium 新会话创建（`POST /session`）的精确时刻 | 【未验证】 | `herdr pane read` 单次仅返回约 999 行，会话创建行已滚出可读窗口；只能用服务端日志 `00:10:28`（第 727 行）与活跃 session `9601dc1e` 作为旁证 |
| 停机期间 SharePlay 的重试是否全部落在面板 stdout 之外 | 【推断】 | 与 run21 已有结论一致：应用 logger 在 `Application stopped`（`23:07:42`）时关闭，故 `23:07:42 → 00:10:28` 日志文件无写入，重试仅出现在 `w1:pB` 面板 |
| 恢复后的业务功能是否完全正常（房间/座位/播放） | 【未验证】 | 本任务只做健康检查与恢复，日志复核与功能验收留待后续任务；仅确认主循环在持续输出 |
| `M appium.sh` 工作区改动内容 | 【未验证】 | 按约束保持原样，仅 `cat` 了当前内容（`adb connect` + `appium ...`），未 `git diff` |

---

## 7. 本轮实际执行过的命令清单

远端只读（`w1:pA`，均为 `pane run` 执行脚本/命令）：

```text
bash /tmp/patrol1.sh                  # 内含：date；curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:4723/status；
                                      #       curl -s http://127.0.0.1:4723/status；adb devices -l；
                                      #       ps -eo pid,lstart,cmd | grep -E 'appium\.sh|appium |ushareiplay|run\.sh' | grep -v grep；
                                      #       git -C <repo> log --oneline -1；git -C <repo> status --short；date；date +%Z
cat /home/tony/github.com/forchain/UShareIPlay/appium.sh
date '+%F %T %Z'; adb connect goldens-galaxy-note9.tail70818.ts.net:5555; echo rc=$?; adb devices -l
bash /tmp/patrol2.sh                  # 内含：head -n 1 UShareIPlay.log；grep -nE '...' UShareIPlay.log | tail -n 12；tail -n 30 UShareIPlay.log
stat -c '%y %s %n' /home/tony/github.com/forchain/logs/UShareIPlay.log
ls -l --time-style=full-iso /home/tony/github.com/forchain/logs/ | tail -n 8
ps -o pid,stat,etime,wchan:20,cmd -p 1225048,1225074,1225077
tail -n 30 /home/tony/github.com/forchain/logs/UShareIPlay.log
ls -lt --time-style=full-iso /home/tony/github.com/forchain/logs/*.log | head -n 5
```

远端写入（仅恢复动作，唯一允许写 Appium 面板的动作）：

```text
w1:p1 -> ./appium.sh                  # 2026-12-13 00:06:2x CST 下发；进程启动 00:06:34/35
```

只读面板证据（本机侧执行）：

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:p1  --lines 40 / 25 / 800 / 6000 / 20000 / 999
herdr --machine ushare-play-103 pane read w1:pB  --lines 40 / 15 / 999
herdr --machine ushare-play-103 pane read w1:pA  --lines 60 / 40 / 30 / 34 / 22 / 18 / 12 / 55
```

未做的事（约束）：未 `ssh`/`scp`/`rsync`、未 `herdr session attach`、未 `pane focus`、未 `git pull`、未 reset/checkout/stash/clean、未改远端 `appium.sh`、未重启本来健康的进程、未向 `w1:p1`/`w1:pB` 注入普通文字、未提交本报告。
