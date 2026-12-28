# UShareIPlay run79 冒烟验收报告

- **轮次**：run79（只读冒烟验收，`snap1` = `2026-12-28 09:15:06 CST`，`snap2` = `2026-12-28 09:18:33 CST`，`snap3` = `2026-12-28 09:22:03 CST`；间隔 **207s / 210s**，总跨度 **417s / 6 分 57 秒**）
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仅注入 `w1:p9`（初次上传脚本）与 `w1:pA`（后续全部采样与回读，因 `w1:p9` 被根巡检复用）；仅只读 `w1:p1` / `w1:pB`）
- **上游依据**：本轮开工时 `docs/patrol/run79-health-report.md` 与 `docs/patrol/run79-patrol-report.md` 尚未落盘，本报告依据编排者预检基准（`09:07–09:12 CST`）及三次现场只读快照独立成文
- **冒烟总结论**：**`PASS`**（14 项中 11 项通过、0 项失败、3 项因历史日志未留存或内核限制标注不适用/部分未验证；服务、设备、业务、定时器与资源曲线全部健康）
- **设备恢复判定**：**已恢复**（`adb devices -l` 中 `goldens-galaxy-note9.tail70818.ts.net:5555` 为 `device`、`tailscale status` 为 `active; direct`，且业务持续在线读写）

---

## 1. 三次只读快照对比表（`snap1` → `snap2` → `snap3`）

| 指标 | 预检基准（`09:07–09:08`） | `snap1`（`09:15:06`） | `snap2`（`09:18:33`） | `snap3`（`09:22:03`） | `snap3 - snap1` 增量 |
|---|---:|---:|---:|---:|---|
| 守护/服务 PID 集合 | 6 个 PID 存活 | 同 6 个 PID | 同 6 个 PID | 同 6 个 PID | **无重启（0 变化）** |
| Python `3092043` `Threads` | `7` | `7` | `7` | `7` | **`+0`（全平）** |
| Python `3092043` `TOTAL_FD` | `13` | `13` | `13` | `13` | **`+0`（全平）** |
| Python `3092043` `SOCK_FD` | `3` | `3` | `3` | `3` | **`+0`（全平）** |
| Python `3092043` `VmRSS` | `120,152 kB` | `120,152 kB` | `120,152 kB` | `120,152 kB` | **`+0 kB`（全平）** |
| Appium `3090376` HTTP `/status` | `200 / ready:true / 2.13.1` | `200 / ready:true / 2.13.1` | `200 / ready:true / 2.13.1` | `200 / ready:true / 2.13.1` | 正常 |
| `adb devices -l` | Note9 `device` | Note9 `device` (id 73) | Note9 `device` (id 73) | Note9 `device` (id 73) | 稳定在线 |
| `tailscale` Note9 | `active; direct` | `active; direct` (`rx 3821.4M`) | `active; direct` (`rx 3835.1M`) | `active; direct` (`rx 3848.0M`) | **`tx +2.08M / rx +26.56M`** |
| `UShareIPlay.log` 字节 / 行数 | `417,775 B / 4,713` | `434,247 B / 4,898` | `434,247 B / 4,898` | `442,235 B / 4,989` | **`+7,988 B / +91 行`** |
| 主日志等级（D/I/W/E/C/TB） | `1835/2529/22/2/63/0` | `1912/2624/24/2/64/0` | `1912/2624/24/2/64/0` | `1949/2670/26/3/65/0` | **`+37/+46/+2/+1/+1/0`** |
| `status.json` mtime / `ts` | `09:08:48` | `09:15:06` (`489 B`) | `09:18:34` (`489 B`) | `09:22:02` (`489 B`) | **秒级实时刷新** |
| `events.jsonl` 字节 / 行数 | — | `18,468,817 B / 83,049` | `18,541,520 B / 83,376` | `18,600,669 B / 83,641` | **`+131,852 B / +592 行`** |
| `events.jsonl` `non-INFO` | — | `0`（`BAD_JSON=0`） | `0`（`BAD_JSON=0`） | `0`（`BAD_JSON=0`） | **`+0`** |
| `party_id_current` / `target` | `FM15321640` 一致 | `FM15321640` 一致 | `FM15321640` 一致 | `FM15321640` 一致 | 一致且在线 |
| `data/room_state.json` | — | `27 B` / `12-26 08:21:15` | `27 B` / `12-26 08:21:15` | `27 B` / `12-26 08:21:15` | 无变化（md5 不变） |
| `Application stopped` / `logger 设置完成` | — | `0` / `2` | `0` / `2` | `0` / `2` | `0` / `0` |
| `ui_lock` 精确配平 | — | `226 / 226 (diff=0)` | `226 / 226 (diff=0)` | `231 / 231 (diff=0)` | **`+5 / +5` 全配平** |

---

## 2. 14 项冒烟项逐条判定

| # | 冒烟项 | 结论 | 证据来源与状态标签 |
|---:|---|---|---|
| 1 | 进程存活 | **通过** | `appium.sh`（`3090364`）、看门狗（`3090374`）、`node appium`（`3090376`，`Dec 27 17:56:05` 起）、`bash ./run.sh`（`3092013`）、`uv run ushareiplay`（`3092040`）、`.venv/bin/python3 .../ushareiplay`（`3092043`，`Dec 27 18:01:14` 起）在三次快照间完全一致、无重启（**已证实**）。 |
| 2 | Appium HTTP | **通过** | 三次 `curl http://127.0.0.1:4723/status` 均返回 `HTTP_CODE=200`、`ready:true`、`build.version: "2.13.1"`；`w1:p1` 同步响应 `dumpsys media_session`（`200 / 104ms`）（**已证实**）。 |
| 3 | adb 设备 | **通过** | 三次 `adb devices -l` 均包含 `emulator-5554` 与 `goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F transport_id:73`（**已证实**）。 |
| 4 | tailscale 状态 | **通过** | 三次 `tailscale status` 均显示 `goldens-galaxy-note9 ... active; direct`，且流量持续增长（`tx: 269953964 -> 270802568 -> 272038272`，`rx: 3821427536 -> 3835073308 -> 3847987396`）（**已证实**）。 |
| 5 | 资源曲线（run78-N7 / PR #626 回归） | **通过** | 见 §3：三次快照 `Threads=7`、`TOTAL_FD=13`、`SOCK_FD=3`、`VmRSS=120,152 kB` 全部零增长；7 个 TID 完全不变（**已证实**）。`observability-writer-*` 线程名受 Linux `/proc/<pid>/task/*/comm` 限制（均显示 `ushareiplay`）无法仅靠 `comm` 区分（**未验证线程名**）。 |
| 6 | 主日志增长 | **通过** | `UShareIPlay.log` 相对预检（`09:07:53`）增长 `+24,460 B / +276 行`；`snap1 -> snap2` 无新房间事件故增量 `0`（符合静默轮询规范）；`snap2 -> snap3` 增长 `+7,988 B / +91 行`，包含 `seat_check:10`、`command:seat`、`chat_backfill`、`send_playing_message`（**已证实**）。 |
| 7 | 日志等级分布（增量） | **通过** | `snap1 -> snap3` 主日志新增 `D:+37 I:+46 W:+2 E:+1 C:+1 TB:0`。唯一新增 `[E]` 为 `09:19:10 [E]_handle_occupied_seat:1306 - Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`（房间座位占用并发校验提示，随后 `command:seat` 于 `09:19:45` 正常释放锁完成，无崩溃无 Traceback）（**已证实**）。 |
| 8 | `status.json` | **通过** | `artifacts/20261227-180115-ae3004d8/status.json`（`489 B`）三次均秒级刷新（`09:15:06` / `09:18:34` / `09:22:02`），`foreground_app="Soul"`、`soul_ui_state="InChatReady"`、`anchors=["message_content","input_box_entry"]`、`ui_lock="unlocked"`、`queue_size=0`、`timers_running=true`（**已证实**）。 |
| 9 | `events.jsonl` | **通过** | 真实 JSON 样例为 `{"schema_version": 1, "ts": "...", "level": "INFO", "event": "...", "run_id": "...", "ctx": {...}}`（冒号后带空格，故直接 grep `"level":"X"` 为空）。流式 Python 统计：`snap1` `83,049` 行 → `snap2` `83,376` 行 → `snap3` `83,641` 行（脚本统计时刻 `83,644` 行），全程 **`NON_INFO=0`**、**`BAD_JSON=0`**（**已证实**）。 |
| 10 | 房间业务态 | **通过** | `status.json` 中 `party_id_current` 与 `party_id_target` 三次均为 `"FM15321640"`；`data/room_state.json` 三次均未变化（`27 B`，md5 `eebd520f488139b38ab78f2fa383eeec`，`{"expected_party_id": null}`）（**已证实**）。 |
| 11 | `Application stopped` / `logger 设置完成` | **通过** | 三次快照均 `APP_STOPPED=0`、`LOGGER_SETUP=2`，增量全为 `0`（**已证实**）。 |
| 12 | `ui_lock` 锁平衡 | **通过** | 精确正则 `\[ui_lock\] (acquired|released): (\S+)` 统计：`snap1` 为 `226/226 (diff=0)`，`snap3` 后为 `231/231 (diff=0, OWNER_DIFF={})`（**已证实**）。 |
| 13 | 整点 Timer | **通过** | 虽本次采样窗口（`09:15..09:22`）不跨整点，但 `UShareIPlay.log` 已记录 `08:00:01` 与 `09:00:01` 两个整点准点触发（`keyword_9`、`theme_morning`、歌单播放均正常执行），且 `status.json` `timers_running=true`（**已证实**）。 |
| 14 | 失败启动窗回溯（run79-N1） | **部分证实 / 未完全验证** | 见 §4：确认 5 个失败目录均为 `app.start` + `driver.init.start` 两行退出，`.agent/*-supervised.log` 停留在 `12-25` 未覆盖 `12-27 17:45~18:01`；`17:56:05` Appium 重启触发源及失败异常文本因无对应日志留存而无法直接证实。 |

---

## 3. 资源曲线三次采样表与 run78-N7 / PR #626 回归判定

| 采样点 | 时间（CST） | `Threads` / `TASK_COUNT` | `TOTAL_FD` | `SOCK_FD` | `VmRSS` | `VmHWM` | 相对上一采样增量 |
|---|---|---:|---:|---:|---:|---:|---|
| 预检基准 | `09:08` | `7` | `13` | `3` | `120,152 kB` | — | 基准 |
| `snap1` | `09:15:06` | `7` / `7` | `13` | `3` | `120,152 kB` | `120,876 kB` | **`0 / 0 / 0 / 0 kB`** |
| `snap2` | `09:18:33` | `7` / `7` | `13` | `3` | `120,152 kB` | `120,876 kB` | **`0 / 0 / 0 / 0 kB`** |
| `snap3` | `09:22:03` | `7` / `7` | `13` | `3` | `120,152 kB` | `120,876 kB` | **`0 / 0 / 0 / 0 kB`** |

- **FD 分布（三次完全一致）**：`socket:[*]` ×3（fd 5, 6, 10）、`soul_bot.db` / `-wal` / `-shm` ×3、`/home/tony/github.com/forchain/logs/{UShareIPlay,chat}.log` ×2、`/dev/pts/19` ×3、`/dev/urandom` ×1、`anon_inode:[*]` ×1 = 共 13。
- **TID 列表（三次完全一致）**：`3092043, 3092045, 3092046, 3092047, 3092165, 3092166, 3297171`（全显示 `comm=ushareiplay`）。
- **run78-N7 / PR #626 判定**：**通过（零增长）**。相较 run78 中每次失败 `driver.reinit` 泄漏 `+1` 线程 / `+1` socket fd / `+24 kB` RSS（最终飙至 `Threads=262`、`SOCK_FD=24`），当前构建 `fc306100`（`v0.365.1`）在线运行 15 小时 20 分钟后仍稳定在 **`Threads=7`、`TOTAL_FD=13`、`SOCK_FD=3`、`VmRSS=120,152 kB`**，且本次 14 分钟观测窗内零增长（**已证实**）。需补充说明：设备当前持续在线，故**未现场复现「设备离线期间连续 `driver.reinit` 失败」的极端分支**（**未验证**）。

---

## 4. 失败启动窗回溯结论（`2026-12-27 17:45~18:01`，run79-N1）

1. **`.agent/` 监督日志已过期（已证实）**：
   - `.agent/run-supervised.log`：`30,150 B`，mtime `2026-12-25 22:42:38`，未包含 `2026-12-27` 记录。
   - `.agent/appium-supervised.log`：`2,958,697 B`，mtime `2026-12-25 22:43:xx`，末尾为旧会话 `Closing Appium HTTP server`，未包含 `2026-12-27` 记录。
   - 原因：当前 `./appium.sh`（`w1:p1`）与 `./run.sh`（`w1:pB`）直接运行在 herdr 面板中，日志输出未重定向至 `.agent/*-supervised.log`。
2. **5 个失败 artifacts 目录特征（已证实）**：
   - `20261227-174543-3fa2296a`（`17:45:43`）→ `174643-28bec5ea`（`+60s`）→ `174843-a7e43f41`（`+120s`）→ `175243-1253065f`（`+240s`）→ `175744-233cb4ad`（`+301s`）。
   - 5 个目录**均只有** `events.jsonl`（`325 B`，精确 2 行：`app.start` 与 `driver.init.start`），无 `driver.init.ok`、无 `status.json`。
   - 源码对照（`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py:81`）：`initialize()` 在调用 `self._factory()` 前发出 `driver.init.start`，若抛异常退出则只留下这两行（**已证实**）。
3. **成功启动时刻与间隔异常（已证实 + 推断）**：
   - 现行进程 `bash ./run.sh`（PID `3092013`）启动于 **`Dec 27 18:01:13`**（目录 `20261227-180115-ae3004d8`，`18:01:24` 发出 `driver.init.ok`），距上一次失败启动（`17:57:44`）仅 **211s**（而非 300s 退避）；且现行 `run.sh` 默认 `USHAREIPLAY_MAX_RESTART_DELAY=60`。
   - **推断**：`17:45~17:57` 的 `60→120→240→300s` 失败周期应由设备/Appium 尚未就绪时 `driver.init` 抛异常触发（可能为人工重启前或带自定义退避的外部守护尝试），`17:56:05` 的 `./appium.sh` 与 `18:01:13` 的 `./run.sh` 更像人工在面板重新拉起服务；但因对应窗口的 stderr/面板历史日志未留存，**确切异常文本与 17:56 重启触发源标为未验证**。

---

## 5. 异常、未验证项与纪律自检

1. **已证实无阻断异常**：主日志新增 1 条 `[E]`（`09:19:10 Souler 𝐎𝐫𝐞𝐨.！🍪 is already in seat 10`），属业务层并发校验提示，未造成锁泄漏或异常退出；`events.jsonl` 全程零非 INFO。
2. **未验证项**：
   - `observability-writer-*` 线程名本身受 Linux `comm` 限制（全显示 `ushareiplay`），无法通过 `/proc/<pid>/task/*/comm` 直接核验；仅验证总线程数 `7` 恒定且无泄漏。
   - PR #626 在「设备再次失联、连续触发失败 `driver.reinit`」场景下的实际回收效果（当前设备健康在线，无法在只读冒烟中造故障验证）。
   - `2026-12-27 17:45~18:01` 窗口 5 次 `driver.init.start` 失败的具体异常文本及 `17:56:05` Appium 重启的触发源（无对应日志落盘）。
3. **纪律自检**：
   - 只读：未执行 `kill`、重启、`./run.sh`、`./appium.sh`、`adb disconnect`、远端仓库修改、命令投递（`.agent/commands/*.cmd`）。
   - 未执行 `git add` / `git commit`。
   - 远端临时文件：`/tmp/run79_smoke_snap.sh`、`/tmp/run79_smoke_snap.b64`、`/tmp/run79_smoke_snap{1,2,3}.out`、`/tmp/run79_item14.{sh,b64,out}`。
   - 流式统计，未使用 `glob artifacts/2026*`。
