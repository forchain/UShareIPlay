# UShareIPlay run80 远端健康检查报告

- **轮次**：run80（快照 1 = `2026-12-29 09:07:57 CST`，快照 2 = `2026-12-29 09:08:54 CST`，快照 3 = `2026-12-29 09:10:xx CST`）
- **远端主机**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仅向安全面板 `w1:p9` 注入只读脚本）
- **远端基线**：`fc30610058a7abdb9d02d086478820aa2d60d721`（PR #626，tag `v0.365.1`，分支 `main`）
- **健康结论**：**Appium 与 SharePlay 均健康且业务在线，Note9 直连在线；期间 `12-29 04:45` 发生一次瞬时 adb 断链导致 Appium `node` 自动重启，SharePlay 未重启并在 `04:55:34` 自愈恢复。`status.json` 中 `timers_running=false` 系 `12-28 12:02:59` 管理员显式 `/timer` 停止指令所致（非故障）。本轮未执行任何重启或恢复动作。**

---

## 1. 面板盘点（注入前 `pane list`）

| 面板 | 标题 | 权限 | 本轮操作 |
|---|---|---|---|
| `w1:p1` | `./appium.sh` | 服务面板（默认只读） | 仅只读 `pane read` 60 行 |
| `w1:p5` | `watch adb devices` | 只读监控 | 仅只读 `pane read` 20 行 |
| `w1:p3` | `tail -f ../logs/chat.log` | 禁止注入 | 未触碰 |
| `w1:pB` | `./run.sh` | 服务面板（默认只读） | 仅只读 `pane read` 60 行 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db ...` | 禁止注入 | 未触碰 |
| `w1:p9` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 安全面板 | 注入只读健康检查与流式日志分析脚本 |
| `w1:pA` / `w1:pC` | 备用 shell / logs shell | 可用 | 未使用 |
| `w2:p1` | `ChainerTrader` | 无关 | 未触碰 |

---

## 2. 进程、git、Appium/adb/Tailscale 与 `status.json`

### 2.1 远端仓库状态

- `HEAD`：`fc30610058a7abdb9d02d086478820aa2d60d721`
- `tag`：`v0.365.1`
- `branch`：`main`
- `git status --short`：`?? 200`、`?? 260`、`?? 300`（历史未跟踪文件，未触碰）

### 2.2 进程表（原始输出）

| PID | PPID | 起于 | 运行时长 | 角色 | 相对 run79 变化 |
|---|---|---|---|---|---|
| `331827` | `2069012` | Dec 10 16:20:34 | `18-16:47:23` | `io.appium.settings` | 稳定 |
| `3090364` | `4183306` | Dec 27 17:56:05 | `1-15:11:52` | `/bin/bash ./appium.sh` | 稳定（同 PID） |
| `3090374` | `3090364` | Dec 27 17:56:05 | `1-15:11:52` | `/bin/bash ./appium.sh`（adb 看门狗） | 稳定（同 PID） |
| `3833000` | `3090364` | **Dec 29 04:45:39** | `04:22:18` | `node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload` | **变更**（run79 为 `3090376`，04:45 断链窗重启） |
| `3836153` | `3833000` | **Dec 29 04:55:28** | `04:12:29` | `adb ... shell am instrument ... uiautomator2` | **变更**（随 Appium 重建） |
| `3092013` | `4183315` | Dec 27 18:01:13 | `1-15:06:44` | `bash ./run.sh` | 稳定（同 PID） |
| `3092040` | `3092013` | Dec 27 18:01:14 | `1-15:06:43` | `uv run ushareiplay` | 稳定（同 PID） |
| `3092043` | `3092040` | Dec 27 18:01:14 | `1-15:06:43` | `.venv/bin/python3 .venv/bin/ushareiplay` | 稳定（同 PID，历经 8 次 `driver.reinit` 未重启） |

### 2.3 Appium `/status`（原始输出）

```text
APPIUM_HTTP=200
APPIUM_BODY: {"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
```

### 2.4 `adb devices -l` 与 `w1:p5` 双重确认

```text
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555 device product:crownltexx model:SM_N960F device:crownlte transport_id:78
```

- 真机目标 `goldens-galaxy-note9.tail70818.ts.net:5555` 在线（`transport_id` 由 run79 的 `73` 变为 `78`，与 `04:45` 瞬时断链重连一致）。
- `emulator-5554` 为 WayDroid 模拟器，不计入真机目标。

### 2.5 Tailscale 状态（摘要）

```text
100.82.196.24    goldens-galaxy-note9  outliertony@  android  active; direct [2409:8a55:1090:2904:ade4:1724:b7c:9627]:54472, tx 73881672 rx 1147895216
```

- 外部设备 `iphone-15-pro-max`（offline 8h ago）、`iphone-se-gen-2`（offline 2d ago）、`ipad-pro-11-gen-2`（offline 12d ago）、`node`/`node-1`（offline）均非本服务目标。

### 2.6 最新 `artifacts/20261227-180115-ae3004d8/status.json`（原始输出）

最新 5 个运行目录（按 mtime）：`20261227-180115-ae3004d8`、`20261227-175744-233cb4ad`、`20261227-175243-1253065f`、`20261227-174843-a7e43f41`、`20261227-174643-28bec5ea`（无新运行目录，印证 SharePlay 未重启）。

```json
{
  "foreground_app": "Soul",
  "soul_ui_state": "InChatReady",
  "qqmusic_ui_state": "Unknown",
  "anchors": [
    "message_content",
    "input_box_entry"
  ],
  "pipeline": {
    "ui_lock": "unlocked",
    "queue_size": 0
  },
  "business": {
    "party_id_current": "FM15321640",
    "party_id_target": "FM15321640",
    "timers_running": false,
    "playback_info_summary": null
  },
  "schema_version": 1,
  "run_id": "20261227-180115-ae3004d8",
  "ts": "2026-12-29T09:07:57+08:00"
}
```

- `ts` 秒级新鲜，`soul_ui_state=InChatReady`，`ui_lock=unlocked`，`queue_size=0`，`party_id_current == party_id_target == "FM15321640"`。
- **`timers_running: false` 归因**：`12-28 12:02:59` 由 `@Macaron` 下发的静默命令 `/timer ...` 显式调用 `stop()`（日志：`Silent command suppressed screen message: 功能已停止 @Macaron`），并非服务故障。

---

## 3. Python 进程 `3092043` 资源 3 次连续采样

| 采样点 | 时间 (CST) | Threads | TASK_COUNT | TOTAL_FD | SOCK_FD | VmRSS | VmSize | VmHWM | 较 S1 增长 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| run79 基线 | `12-28 09:18:12` | 7 | 7 | 13 | 3 | `120,152 kB` | `575,548 kB` | `120,876 kB` | — |
| **采样 1** | `12-29 09:07:58` | **7** | 7 | **13** | **3** | **`123,560 kB`** | `725,852 kB` | `126,800 kB` | 基线 |
| **采样 2** | `12-29 09:08:54` | **7** | 7 | **13** | **3** | **`123,560 kB`** | `725,852 kB` | `126,800 kB` | **`0`** |
| **采样 3** | `12-29 09:09:xx` | **7** | 7 | **13** | **3** | **`123,560 kB`** | `725,852 kB` | `126,800 kB` | **`0`** |

- **Socket FD 详情**：`10->socket:[885224352]`、`5->socket:[878965842]`、`6->socket:[878965843]`（共 3 个）。
- **线程 ID**：`3092043, 3092045, 3092046, 3092165, 3092166, 3297171, 3836093`（Linux `comm` 全显示为 `ushareiplay`）。
- **结论**：经过 24h 运行 + **8 次成功 `driver.reinit` + 26 次失败重试**后，`Threads=7 / TOTAL_FD=13 / SOCK_FD=3` **零泄漏**，`VmRSS` 较 run79 仅 +3,408 kB（+2.8%），3 次连续采样（跨度 ≥60s）完全平直零增长。

---

## 4. 服务面板只读状态与恢复动作

- `w1:p1`（`./appium.sh`）：正常输出 `/source`（HTTP 200）与 `dumpsys media_session`（HTTP 200）交互。
- `w1:pB`（`./run.sh`）：正常输出业务日志（`09:00:07` 执行 `下一首播放 赛勒斯的爱`、`09:01:31` / `09:05:30` 正常播歌隐藏消息）。
- **恢复动作**：**无**（服务健康在线，按铁律不重启）。
