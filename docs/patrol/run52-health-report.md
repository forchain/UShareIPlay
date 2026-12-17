# run52 巡检第一步：远端健康检查（两快照均基础设施健康；本轮未做恢复）

- 主控 task：`task_67f91c27d3b1`；dispatch：`ctx_64443f9ba4a8`；轮次：run52（2026-12-18 05:0x CST）。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；仓库 `/home/tony/github.com/forchain/UShareIPlay`（main）。
- 首轮官方快照：**远端 `2026-12-18 05:06:07 CST`**（`/tmp/run52_root_snap1.out`；同时复核协调者 05:03:30 的 `/tmp/run52_snap1.out`）。
- 复检快照：**远端 `2026-12-18 05:15:41 CST`**（距首轮 9m34s；`/tmp/run52_root_snap2.out`）。
- 关联报告：[run52-patrol-report.md](./run52-patrol-report.md)。

---

## 0. 强制纪律遵守情况（逐条声明）

| # | 纪律 | 遵守情况与证据 |
|---:|---|---|
| 1 | 远端访问只用 `herdr --machine ushare-play-103 pane list/read/run`；禁止 `ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`/直接登录 | **遵守**。全程只执行 `herdr … pane list` / `pane read` / `pane run`；未使用 ssh/scp/rsync/attach/focus/server stop；命令清单见 §4。 |
| 2 | 远端脚本 base64 上传到 `/tmp` 执行；长分析放 `w1:pA`；不用 `;` 串联无关命令 | **遵守**。复用远端 `/tmp/run52_snap.sh` 与 `/tmp/run51_*.py`；以 base64 上传 `/tmp/run52_mk.sh`、`run52_fix.py`、`run52_check2.py`、`run52_lock.py`、`run52_outside.py`、`run52_extra.py`；分析全部在 `w1:pA` 执行。 |
| 3 | 后台注入优先（重定向 `/tmp/run52_*.out` 再 `pane read` 取回） | **遵守**。所有 `pane run` 均为短命令或重定向到 `/tmp/run52_root_*.out`、`/tmp/run52_*.out`。 |
| 4 | 注入前 `pane read --source recent-unwrapped` 确认面板停在 shell 提示符；不动 `w1:pB`、`w1:p1` | **遵守**。仅向 `w1:pA` 注入；`w1:pB`（focused SharePlay）与 `w1:p1`（Appium）全程未注入；未触碰 `w1:p3`/`w1:p6`/`w1:p5`/`w1:pC`/`w2:p1`。 |
| 5 | 健康时不重启任何服务；不向机器人投递命令 | **遵守**。两快照基础设施健康，未执行 `./appium.sh`、`./run.sh`、kill、`!stop`、重启；未向服务投递任何聊天/控制台命令（既未用 `/` 也未用 `:`）。 |
| 6 | 不改远端源码 / 不改 `M appium.sh` 与 `?? 200/260/300` / 不清理遗留物 | **遵守**。两次快照 `git status --short` 一致；未 `git checkout`/提交/清理；未删/读 `logs/160`、`logs/\[W\]`、`温莉搜索结果.txt`、旧 chat。`data/room_state.json`、`config.local.yaml` 仅 `cat`/`grep` 只读。 |
| 7 | 本地不改产品代码、不 `git add`/`commit`/`push` | **遵守**。本地仅新增两份 `docs/patrol/run52-*.md`（未 add/commit/push）；`.commandcode/` 未触碰。 |

---

## 0.1 结论速览

| 项 | 结论 | 证据 |
|---|---|---|
| 首轮快照（05:06:07） | **基础设施健康** | HEAD `38a22d7a…`（#596）；Appium HTTP 200 `ready:true` v2.13.1；adb 两台 `device`；SharePlay 三件套 PID `2913756/2913777/2913780`；主日志 57892 B / mtime 05:03:41，末行 `05:03:41 send_playing_message`。 |
| 复检快照（05:15:41，间隔 9m34s） | **持续健康，无重启** | HEAD/status/PIDs/Appium/adb 全部未变；主日志 `57892 → 59219 B`（**+1327 B**），mtime `05:03:41 → 05:15:23`；05:06:07 后新增 12 条全为 `I`（05:08:02–05:15:23，无人为 W/E/TB）。 |
| 恢复 | **未恢复（无需恢复）** | 进程存活、Appium 正常、日志推进；#596 自 00:34:18 启动后稳定运行 4h41m（至快照2），无 `Application stopped`、当前段 `toggle_paused=0`。 |
| 当前房间/业务状态 | 机器人处于**他人房间（guest）`FM16319751`**（`expected_party_id=FM16319751`，`data/room_state.json` mtime 00:03:27）；自有派对 `FM15321640` 已于 00:03:05–06 关闭 | 见 §2.4 与 patrol §5 A~E；健康层面**非故障/非停机**，但属运营状态，需协调者/运维决策。 |
| 24h/增量高风险项 | 无周期性 WARNING、无 Traceback 增长、无新停机 | 见 patrol §2–§3、§7。 |

---

## 1. 面板清单（`herdr --machine ushare-play-103 pane list`，2026-12-18 05:06 CST 实测）

| 面板 | 标题 / 内容 | cwd | focused |
|---|---|---|---|
| `w1:p1` | `./appium.sh`（Appium 服务） | `/home/tony/github.com/forchain/UShareIPlay` | 否 |
| `w1:pB` | `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（SharePlay 主服务） | 同上 | **是** |
| `w1:p9` | shell（仓库根） | 同上 | 否 |
| `w1:pA` | shell（仓库根；本轮分析面板） | 同上 | 否 |
| `w1:p5` | shell（logs） | `/home/tony/github.com/forchain/logs` | 否 |
| `w1:pC` | shell（logs） | 同上 | 否 |
| `w1:p3` | `tail -f ../logs/chat.log`（占用） | 仓库根 | 否 |
| `w1:p6` | `sqlite_web ./data/soul_bot.db --host 0.0.0.0 --port 8888 --password`（占用） | 仓库根 | 否 |
| `w2:p1` | ChainerTrader（无关，未动） | `/home/tony/github.com/forchain/ChainerTrader` | 否 |

---

## 2. 当前健康快照

### 2.1 首轮官方快照（远端 `2026-12-18 05:06:07 CST`，`/tmp/run52_root_snap1.out`）

```text
=== TS ===
REMOTE 2026-12-18 05:06:07 CST
=== HEAD ===
38a22d7a7979d21d9351b60887fb558ee4b1041d
main
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2913756 Fri Dec 18 00:34:18 2026 bash ./run.sh
2913777 Fri Dec 18 00:34:19 2026 uv run ushareiplay
2913780 Fri Dec 18 00:34:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== LOG FILES（近期段）===
-rw-rw-r-- 1 tony tony 151756 2026-12-17 05:48:58.115 +0800 UShareIPlay_2026-12-17_05-48-58.log
-rw-rw-r-- 1 tony tony 458911 2026-12-17 22:00:08.225 +0800 UShareIPlay_2026-12-17_22-00-08.log
-rw-rw-r-- 1 tony tony 119588 2026-12-17 23:23:30.950 +0800 UShareIPlay_2026-12-17_23-23-30.log
-rw-rw-r-- 1 tony tony  47774 2026-12-18 00:04:46.063 +0800 UShareIPlay_2026-12-18_00-04-46.log
-rw-rw-r-- 1 tony tony  57892 2026-12-18 05:03:41.683 +0800 UShareIPlay.log
-rw-rw-r-- 1 tony tony    131 2026-12-14 10:19:43.020 +0800 \[W\]
-rw-rw-r-- 1 tony tony  56747 2026-09-28 17:14:45.989 +0800 温莉搜索结果.txt
=== MAIN LOG TAIL ===
12-18 05:00:01 [I]_trigger_timer:149 - Timer keyword_5 scheduled for next day: 2026-12-19 05:00:00
12-18 05:00:02 [I]send_screen_message:63 - Silent command suppressed screen message: [05:00:02] keyword ... @Timer
12-18 05:00:02 [I]send_screen_message:63 - Silent command suppressed screen message: 关键字操作失败: 当前处于他人房间，仅支持点歌功能，群管理功能已禁用
12-18 05:00:02 [I]execute_command_messages:439 - 1/1 commands processed
12-18 05:00:09 [I]send_playing_message:123 - Hidden "海洋 - Daniel Ho • 吹过岛屿的风 2012-08-28"
12-18 05:03:41 [I]send_playing_message:123 - Hidden "ONE - Depapepe (デパペペ) • ONE 2025-12-10"
=== SNAP DONE ===
```

补充只读核查（同一时段）：

- `data/room_state.json`（35 B，mtime `2026-12-18 00:03:27`）= `{"expected_party_id": "FM16319751"}`；`config.local.yaml` 仅覆盖 `default_party_id: "FM15321640"`、`party_restart_minutes: 60`（`auto_accept_*` 未覆盖，沿用 `config.yaml` 的 `true`）。
- 遗留物：`/home/tony/github.com/forchain/logs/160` 131 B（Dec 15 02:25）、`/home/tony/github.com/forchain/logs/\[W\]` 131 B（Dec 14 10:19）、`温莉搜索结果.txt` 56747 B（Sep 28 17:14）；均只 `ls -l`，未读取内容。
- 远端仓库 `HEAD` 的 #596 段（`UShareIPlay.log`）首条为 `00:34:31`，与进程启动 `00:34:18` 对应；`UShareIPlay_2026-12-18_00-04-46.log` 是 #595 段（`23:56:55–00:04:46`），与协调者基线一致。

### 2.2 复检快照（远端 `2026-12-18 05:15:41 CST`，距首轮 9m34s，`/tmp/run52_root_snap2.out`）

```text
=== TS ===
REMOTE 2026-12-18 05:15:41 CST
=== HEAD ===
38a22d7a7979d21d9351b60887fb558ee4b1041d
main
=== GIT STATUS ===
 M appium.sh
?? 200
?? 260
?? 300
=== PROCESSES ===
2880692 Thu Dec 17 22:08:50 2026 /bin/bash ./appium.sh
2880695 Thu Dec 17 22:08:50 2026 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
2913756 Fri Dec 18 00:34:18 2026 bash ./run.sh
2913777 Fri Dec 18 00:34:19 2026 uv run ushareiplay
2913780 Fri Dec 18 00:34:19 2026 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/python3 /home/tony/github.com/forchain/UShareIPlay/.venv/bin/ushareiplay
=== APPIUM STATUS ===
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
HTTP 200
=== ADB DEVICES ===
List of devices attached
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== LOG FILES（近期段）===
... UShareIPlay_2026-12-18_00-04-46.log  47774 2026-12-18 00:04:46
... UShareIPlay.log                       59219 2026-12-18 05:15:23
... \[W\]                                 131   2026-12-14 10:19
... 温莉搜索结果.txt                        56747 2026-09-28 17:14
=== MAIN LOG TAIL ===
12-18 05:10:09 [I]send_playing_message:123 - Hidden "Love Theme - 小濑村晶 (Akira Kosemura) • MANON ... 2012-05-13"
12-18 05:11:55 [I]send_playing_message:123 - Hidden "Bamboo - Raujika • Art Of The World 2011-05-11"
12-18 05:15:23 [I]send_playing_message:123 - Hidden "Bossa Nova Cha Cha - Luiz Bonfá/Lalo Schifrin/Oscar Castro-Neves • Luiz Bonfá Plays And Sings Bossa Nova 2023-09-08"
=== SNAP DONE ===
```

### 2.3 两次快照对比与心跳

| 项 | 快照1（05:06:07） | 快照2（05:15:41） | 判定 |
|---|---|---|---|
| HEAD / 分支 | `38a22d7a…` / `main` | 同 | 【已证实】未变 |
| `git status --short` | ` M appium.sh`、`?? 200`、`?? 260`、`?? 300` | 同 | 【已证实】未动 |
| Appium | HTTP 200，`ready:true`，2.13.1；PID `2880692/2880695`（起于 Dec 17 22:08:50） | 同 | 【已证实】健康且未重启 |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 同 | 【已证实】双设备在线 |
| SharePlay 进程 | `2913756`（00:34:18）/ `2913777`（00:34:19）/ `2913780`（00:34:19） | 同 | 【已证实】未重启 |
| 主日志大小/mtime | 57892 B / 05:03:41 | 59219 B / 05:15:23 | **+1327 B，推进中** |
| 05:06:07 后新增记录 | — | 12 条（`I`=12，W/E/TB=0），05:08:02–05:15:23；`UShareIPlay.log` 行数 563 | 无新告警 |
| 当前段进程健康 marker | `Application stopped`=0、`logger 设置完成`=2、`开始主监控循环`=1、`toggle_paused`=0（#596 段） | 同 | 【已证实】无崩溃/暂停 |
| 时间间隔 | — | 9m34s（≥5 分钟要求满足） | 【已证实】 |

### 2.4 当前房间/运营状态（只读观察，非健康故障）

- #596 于 `00:34:31` 首条日志、`00:34:32` `Room ID updated: None -> FM16319751` + `verify_current_room:1095 Room verified at startup: FM16319751`，说明重启后直接以 guest 房间 `FM16319751` 作为预期房间启动（持久化来源：`data/room_state.json` = `{"expected_party_id": "FM16319751"}`，mtime `00:03:27`）。
- 自有派对 `FM15321640` 已于 `00:03:05–06` 由 `room` 命令流程关闭（日志 `end_party_ui` 退出+确认）；其后机器人一直在 `FM16319751`。窗口内 34 条 guest 管理命令拒绝回执（全部 `[I]`），详见 patrol §5 A~D。
- 当前服务未暂停：`!stop` 发生在 #595 段 `00:04:45`，#596 重启后已不再暂停；#596 段 `toggle_paused`=0、`paused by !stop`=0。本轮巡检未改变房间或暂停状态。

---

## 3. 服务恢复

**本轮未做恢复。** 依据：

- 两轮快照 Appium 200/ready、adb 双设备、SharePlay 三件套 PID 未变、HEAD 未变、主日志持续推进（+1327 B），基础设施健康；#596 自 00:34:18 起持续运行，无 `Application stopped`、无 `_init_driver` 错误、无 `Service unavailable`。
- 任务书 §4 的恢复顺序只在「SharePlay 进程不在或日志不推进」时触发；本轮不成立。
- 当前机器人处于他人房间/自有派对已关闭是**业务/运营状态**（见 patrol §5），不是进程或 Appium 故障；按任务书 §5E 与 §9，本阶段只给建议，不注入命令改变房间状态、不重启健康服务。

---

## 4. 本轮执行过的远端命令（全部只读；展示/读取以 `pane read` 取回输出）

```text
herdr --machine ushare-play-103 pane list
herdr --machine ushare-play-103 pane read w1:pA --source recent-unwrapped --lines 15 / 60 / 70 / 80 / 90 / 100 / 110 / 120 / 125 / 140 / 155 / 220 / 270 / 400 / 420 / 440
herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run52_snap.sh > /tmp/run52_root_snap1.out 2>&1 && echo DONE52_ROOT_SNAP1"
herdr --machine ushare-play-103 pane run w1:pA "ls -l /tmp/run4* /tmp/run5* 2>/dev/null | tail -50 > /tmp/run52_tmp_ls.out 2>&1 && echo DONE52_TMP_LS"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run52_root_snap1.out; echo '---TMPLS---'; cat /tmp/run52_tmp_ls.out"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run51_mk.sh | nl -ba"
herdr --machine ushare-play-103 pane run w1:pA "nl -ba /tmp/run51_analyze.py"
herdr --machine ushare-play-103 pane run w1:pA "echo '===DIFF==='; diff /tmp/run51_analyze.py /tmp/run51_inc.py; echo '===CHECK2==='; nl -ba /tmp/run51_check2.py; echo '===LOCK==='; nl -ba /tmp/run51_lock.py; echo '===OUTSIDE==='; nl -ba /tmp/run51_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "ls -l --time-style=full-iso /home/tony/github.com/forchain/logs/ | grep -E 'chat|UShareIPlay'; echo '=== USHARE HEAD ==='; head -5 .../UShareIPlay.log; ... head/tail 00-04-46.log; grep -nE '...' UShareIPlay.log | head -80"
herdr --machine ushare-play-103 pane run w1:pA "wc -l /tmp/run51_analyze.py /tmp/run51_inc.py /tmp/run51_check2.py /tmp/run51_lock.py /tmp/run51_outside.py"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 tar(run52_mk.sh,run52_check2.py,run52_lock.py,run52_outside.py)> | base64 -d | tar xzf - -C /tmp && echo UP52_OK > /tmp/run52_up.out"
herdr --machine ushare-play-103 pane run w1:pA "bash /tmp/run52_mk.sh > /tmp/run52_mk.out 2>&1; python3 /tmp/run52_check2.py > /tmp/run52_check2.out 2>&1; python3 /tmp/run52_lock.py > /tmp/run52_lock.out 2>&1; python3 /tmp/run52_outside.py > /tmp/run52_outside.out 2>&1; echo DONE52_ALL > /tmp/run52_all.done"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run52_mk.out /tmp/run52_lock.out /tmp/run52_check2.out; echo '===HEADS==='; grep -n '^===' /tmp/run52_an.out | head -60; echo '===SIZES==='; wc -l /tmp/run52_an.out /tmp/run52_inc.out /tmp/run52_outside.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '585,835p' /tmp/run52_an.out" / "sed -n '585,602p' ...; sed -n '627,700p' ..." / "sed -n '700,800p' ..." / "sed -n '800,898p' ..." / "sed -n '897,997p' ..." / "sed -n '581,702p' /tmp/run52_inc.out"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run52_fix.py> | base64 -d > /tmp/run52_fix.py && python3 /tmp/run52_fix.py && python3 /tmp/run52_analyze.py > /tmp/run52_an.out 2>&1 && python3 /tmp/run52_inc.py > /tmp/run52_inc.out 2>&1 && echo REFIX_OK > /tmp/run52_refix.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '115,240p' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "echo <base64 run52_extra.py> | base64 -d > /tmp/run52_extra.py && python3 /tmp/run52_extra.py > /tmp/run52_extra.out 2>&1; wc -l /tmp/run52_extra.out; grep -n '^===' /tmp/run52_extra.out"
herdr --machine ushare-play-103 pane run w1:pA "sed -n '1,75p' /tmp/run52_extra.out" / "sed -n '76,170p' ..." / "sed -n '170,240p' ..." / "sed -n '236,331p' ..." / "sed -n '331,471p' ..."
herdr --machine ushare-play-103 pane run w1:pA "cd /home/tony/github.com/forchain/UShareIPlay && { echo '=== ROOM_STATE ==='; cat data/room_state.json 2>&1; echo; echo '=== CONFIG LOCAL ==='; grep -nE 'default_party_id|party_restart_minutes|auto_accept' config.local.yaml 2>&1; echo '=== GIT ==='; git log -1 --oneline; git status --short; echo '=== LEFTOVERS ==='; ls -l logs/160 'logs/[W]' 温莉搜索结果.txt 2>&1; } > /tmp/run52_root_state.out 2>&1; bash /tmp/run52_snap.sh > /tmp/run52_root_snap2.out 2>&1; echo DONE52_SNAP2 > /tmp/run52_snap2.done"
herdr --machine ushare-play-103 pane run w1:pA "cat /tmp/run52_root_state.out; echo '=== SNAP2 ==='; cat /tmp/run52_root_snap2.out"
herdr --machine ushare-play-103 pane run w1:pA "ls -l --time-style=full-iso /home/tony/github.com/forchain/logs/160 '/home/tony/github.com/forchain/logs/[W]' /home/tony/github.com/forchain/logs/温莉搜索结果.txt /home/tony/github.com/forchain/UShareIPlay/data/room_state.json 2>&1; echo '=== WC ==='; wc -l /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "ls -lb /home/tony/github.com/forchain/logs/ | grep -E 'W|160|温莉'; awk '/^12-18 05:0[6-9]|^12-18 05:1[0-9]/{n++; lvl[\$3]++} END{print \"AFTER_050607 n=\" n; for (k in lvl) print k, lvl[k]}' /home/tony/github.com/forchain/logs/UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "echo '=== SIGCOUNT ==='; grep -c '^SIG n=' /tmp/run52_an.out; ... grep -nE '上座|上麦|邀请|invite|dialog|弹窗' UShareIPlay.log; grep -nE '座位|麦位' UShareIPlay.log; grep -n -A3 'FocusSeatObservation' UShareIPlay.log"
herdr --machine ushare-play-103 pane run w1:pA "cd /home/tony/github.com/forchain/logs && grep -h '_timer_loop:126 - Triggering timer' UShareIPlay_2026-12-17_05-48-58.log UShareIPlay_2026-12-17_22-00-08.log UShareIPlay_2026-12-17_23-23-30.log UShareIPlay_2026-12-18_00-04-46.log UShareIPlay.log | awk '\$2>=\"05:06:07\" || \$1==\"12-18\"' > /tmp/run52_timers_24h.out; wc -l ...; cat ..."
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-17 23:1[0-4]' .../UShareIPlay_2026-12-17_23-23-30.log | grep -vE ...; grep -nE '^12-17 23:1[34]' ... | grep -vE ..."
herdr --machine ushare-play-103 pane run w1:pA "grep -nE '^12-18 00:04:(2[5-9]|3[0-9]|4[0-6])' .../UShareIPlay_2026-12-18_00-04-46.log | grep -vE ..."
```

远端 `/tmp` 本轮新增只读辅助文件：`run52_root_snap1.out`、`run52_tmp_ls.out`、`run52_root_state.out`、`run52_root_snap2.out`、`run52_snap2.done`、`run52_mk.sh`、`run52_mk.out`、`run52_fix.py`、`run52_refix.out`、`run52_check2.py`、`run52_lock.py`、`run52_outside.py`、`run52_extra.py`、`run52_analyze.py`、`run52_inc.py`、`run52_an.out`、`run52_inc.out`、`run52_check2.out`、`run52_lock.out`、`run52_outside.out`、`run52_extra.out`、`run52_timers_24h.out`、`run52_all.done`、`run52_up.out`。未删除任何历史 `/tmp` 文件。

---

## 5. 分档与未验证项

| 项 | 分档 | 说明 |
|---|---|---|
| 两快照 Appium 200/ready、adb 双设备、PIDs/HEAD/status 不变、日志推进 | 【已证实】 | `/tmp/run52_root_snap1.out`、`/tmp/run52_root_snap2.out`、`/tmp/run52_root_state.out`；pane list/read 实测。 |
| 巡检期间未做恢复/未重启/未投递命令 | 【已证实】 | 远端无 kill/重启/注入；PID 未变；本地无产品代码改动。 |
| 当前机器人仍在 guest 房间 `FM16319751`、自有派对 `FM15321640` 已关闭 | 【已证实】 | `data/room_state.json`=`{"expected_party_id":"FM16319751"}`；#596 日志 `Room verified at startup: FM16319751`；00:03:05–06 `end_party_ui`；00:03:27 `Expected party ID updated`/`Room ID updated`。 |
| guest 状态是否是代码缺陷 / 是否需修复 | 【已证实：按设计/运维状态；非代码缺陷】 | 见 patrol §5 B/C：启动 `verify_current_room` 已执行并判定 expected（客房）匹配；`PartyService.update()` guest 早退；`room`/`end` 均 `guest_allowed: true`。 |
| 谁在 00:02:03 发出 `:room FM16319751` | 【已证实（日志/chat）】 | `chat_2026-12-18_00-04-33.log` 00:02:03 `souler[Chainer]说：@我 去 FM16319751`；00:03:00 `invite_user: Target party FM16319751 is open`；00:04:13 回执 `Invited by Chainer to party FM16319751`。 |
| 00:04:45 外部 `!stop` 操作者 | 【未验证】 | 仅日志 `[C]_console_input:173 - !stop`（控制台）；不在 `w1:pB` 注入，未尝试解除；#596 重启后暂停状态已自然清除。 |
| `logs/\[W\]` 文件名 | 【已证实（存在）】 | `ls -lb` 显示字面文件名 `\\[W\\]`（131 B，Dec 14 10:19）；未读取内容。 |
| 遗留旧 chat 文件 | 【已证实（存在，未动）】 | `ls -lb` 可见 `chat_2026-10-15_23-37-50.log` 等旧文件；未清理/未修改。 |
