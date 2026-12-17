# run52 部署报告（本轮无部署 — 无修复链 / 无合并提交；远端只读复核）

- 验收收尾节点 task：`task_f34ca59b2cee`；dispatch：`ctx_da40a6750596`；轮次：run52（2026-12-18 05:0x CST）。
- 父任务：`run52-patrol`（dispatch `ctx_64443f9ba4a8`，task `task_67f91c27d3b1`）。
- 关联报告：[run52-health-report.md](./run52-health-report.md)、[run52-patrol-report.md](./run52-patrol-report.md)、[run52-cleanup-report.md](./run52-cleanup-report.md)。
- 只读复核快照：**远端 `2026-12-18 05:31:32 CST`**（`/tmp/run52_accept_snap.out`，独立重算输出 `/tmp/run52_accept_verify.out`）。

---

## 1. 本轮无部署

**本轮无部署。** 巡检主控判定**不进入修复链**（无周期性 WARNING/ERROR、Traceback 无增长、无成立代码缺陷、无 open issue；guest 状态属设计内/运营状态，见 patrol §5/§7）；本轮没有合并提交、没有新版本部署、没有重启任何服务、没有向机器人投递命令。远端当前运行版本仍为巡检开始时的 #596（`38a22d7a7979d21d9351b60887fb558ee4b1041d`）。

---

## 2. 远端当前版本 / 进程 / 日志状态（05:31:32 CST 只读快照）

```text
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
2913780 Fri Dec 18 00:34:19 2026 .../.venv/bin/python3 .../.venv/bin/ushareiplay
=== APPIUM STATUS ===
HTTP 200
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
=== ADB DEVICES ===
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
=== USHARE LOG ===
UShareIPlay.log  60421 B  mtime 2026-12-18 05:30:40.169 CST  571 行
=== ROOM STATE ===
35 B mtime 2026-12-18 00:03:27  {"expected_party_id": "FM16319751"}
```

- SharePlay 三件套（`run.sh` / `uv run ushareiplay` / venv 入口）PID `2913756/2913777/2913780` 与巡检两快照一致，启动于 `00:34:18–19`（#596 部署），未重启。
- Appium PID `2880692/2880695` 启动于 Dec 17 22:08:50，未重启；`ready:true`，build 2.13.1。
- 主日志与巡检快照2（05:15:41，59219 B）相比继续推进至 60421 B（05:30:40），末 6 行均为歌曲播放/跳过 INFO；窗口后段无 W/E/TB。

---

## 3. 只读复核（逐项结论 + 证据）

### 3.1 远端 HEAD 与本地 `origin/main`

- 远端 `HEAD` = `38a22d7a7979d21d9351b60887fb558ee4b1041d`（main，#596）。
- 本地 `origin/main` = `74ebb9b45ad0394500174eff856f88b19013a458`。
- **二者不相等**：远端是 `origin/main` 的祖先，差异为 3 个**仅 docs** 的归档提交（`d1928af` 自动接受邀请弹窗验收/部署报告、`73084df` run51 健康/巡检报告、`74ebb9b` run51 部署/收尾报告；`git diff --stat 38a22d7..origin/main` 仅 24 个 `docs/` 文件新增，无产品代码差异）。即远端产品代码与 `origin/main` 一致，本轮未部署 docs 提交（本轮不部署）。
- `git status --short` 仍为 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`，与巡检两快照完全一致，**无变化**。

### 3.2 Appium 与 adb

- `http://127.0.0.1:4723/status` → **HTTP 200**，`ready:true`，`build.version=2.13.1`。
- `adb devices` → **两台 `device`**：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。

### 3.3 进程、日志推进与周期性 WARNING/ERROR

- 进程与启动时间合理（见 §2）。
- `UShareIPlay.log`：05:15:41 快照 59219 B → 05:31:32 快照 60421 B（05:30:40），持续推进。
- **窗口后段（05:06:07 → 05:30:40）独立重算**：新增 20 条记录，**全部 `[I]`，W=0 / E=0 / Traceback=0**（`05:08:02–05:30:40`，仅歌曲播放/旧歌跳过/`send_playing_message`）；无新的周期性 WARNING/ERROR。

### 3.4 主控报告关键数字独立复现（重写脚本重算，未复用主控脚本）

独立脚本 `/tmp/run52_acc_verify.py`（远端执行，输出 `/tmp/run52_accept_verify.out`），按日志记录首行正则 `^MM-DD HH:MM:SS [LEVEL]`、续行并入记录、`Traceback` 按记录文本计 1 的口径重算：

| 项 | 主控报告 | 独立重算 | 一致性 |
|---|---|---|---|
| 24h 窗口（12-17 05:06:07 → 12-18 05:06:07） | n=7236，D=2964 / I=3963 / W=142 / E=65 / C=102 / TB=2 | **完全相同**；分文件 78/4804/1296/532/526 与各文件 D/I/W/E/C/TB 全部一致；first/last 时间一致 | ✅ 一致 |
| 24h guest 拒绝回执 | 34 条（#594 12 / #595 7 / #596 15） | **34**（12/7/15） | ✅ 一致 |
| 24h 定时触发 | 30 次 | **30** | ✅ 一致 |
| 增量窗口（12-18 00:55:01 → 05:06:07） | n=391，D=78 / I=301 / W=7 / E=1 / C=4 / TB=0 | **完全相同**；8 条 W/E 全部落在 01:00:57–01:01:33（collapse_seats / message_list / input_box / react_to_page） | ✅ 一致 |
| 增量 guest 拒绝回执 / 定时触发 | 14 / 6 | **14 / 6** | ✅ 一致 |
| #596 全段（UShareIPlay.log） | 窗口内 n=526，W7/E1/TB0 | 全段（00:34:31–05:30:40）n=546，D108/I426/W7/E1/C4/TB0；窗口内 n=526 与报告一致 | ✅ 一致 |
| 是否有周期性 WARNING | 无 | 无（增量仅 1 个 36s 簇，此后 ~4.5h 0 W/E；窗口后段 0 W/E） | ✅ 一致 |
| §5 A~E 结论 | A 34 回执、5 次定时被拒/1 次 playlist 成功；B 设计内；C 无重建死角；D 非 W/E、INFO 1/1 processed；E 需运维决定 | 关键计数与日志级别独立复现一致（guest 回执均 `[I]`；`execute_command_messages:439 - 1/1 commands processed`；定时 6 次含 03:00 playlist 成功）；A~E 定性依据与代码/日志证据一致 | ✅ 一致 |

**发现的差异（仅 chat 日志文件集，不影响主日志与 W/E/TB 结论）**：

- 主控报告 `CHAT_STATS` 只统计了 `chat.log`、`chat_2026-12-17_21-45-12.log`、`chat_2026-12-17_23-23-01.log`、`chat_2026-12-18_00-04-33.log`，**漏掉未轮转的旧名文件 `chat_2026-07-09_17-30-04.log`**；该文件仍持续写入，窗口内记录 `12-17 09:44:49 → 12-18 05:04:16`：
  - 24h 增量：n=**594** 条（全 `[I]`，W/E/TB=0），其中 `送给` 20 条；
  - 增量窗口：n=**136** 条（全 `[I]`），其中 `送给` 3 条（`01:29:23 souler[Joyer]送给Outlier`、`02:19:56 souler[Outlier]送给Outlier`、`02:21:52 souler[Joyer]送给Outlier`）。
  - 因此 chat 实际 24h n=**1033**（报告 439）、`送给` 行=**34**（报告 14）；增量 chat n=**187**（报告 51）、`送给` 行=**3**（报告 0）。
  - 影响评估：补充记录全为 `[I]`，**不含 W/E/Traceback**；礼物行均为普通 `souler[..]送给..` 格式，主日志 `Gift received from user` / `Heat contribution received` / `handle_gift_receive` / `cumulative_heat` 仍为 0，**不改变「#589 无房主直送/热力新样本、无回退证据」的结论**；主控报告 §2.1/§2.2 的 chat 数字与「增量礼物 0」的表述需按此修正（已在本报告与 cleanup 报告注明）。

### 3.5 建议运维动作（本节点未执行，未改变远端房间/服务状态）

- 当前状态（只读确认）：`data/room_state.json` = `{"expected_party_id": "FM16319751"}`（mtime `00:03:27`，未变）；机器人自 `00:03:27` 起处于他人房间 `FM16319751`；自有派对 `FM15321640` 已于 `00:03:05–06` 被 `room` 流程关闭；#596 启动按持久化 expected 直接 `Room verified at startup: FM16319751`。
- **建议（供协调者/运维决定）**：
  1. 先确认 `:room FM16319751`（Chainer 发起）是否为临时安排；当前持久化会在每次重启后自动回到该 guest 房。
  2. 若希望恢复自有房间与宿主功能：由等级 ≥5 操作者用静默前缀发送 `/end`（`end` 命令 `guest_allowed: true`）退出 guest 房；随后回到首页会触发 `planet_tab`→`join_party`：`FM15321640` 已关闭→`派对关闭了`→自动新建自有派对并 `promote_to_host_room`（23:14 生产样本已验证同路径；guest 下 `/end` 的 UI 落地需验收复检）。
  3. 备选：让 `FM16319751` 房主关闭该派对或转让房间。
  4. 不要用 `:room FM15321640` 试图回自有房（`invite_user` 会因目标已关闭而恢复当前客房）。
- **理由**：guest 状态下每小时 `keyword`/`theme` 定时被白名单拒绝（#596 5/6 次定时 no-op），用户管理命令（seat/recommend/admin/gift）被拒；属运营/设计状态而非代码缺陷。本节点按任务书 §1.5 与 §3 **不自行改变远端房间/服务状态**，未注入任何命令。

---

## 4. 本轮未发生事项

- 未合并/部署任何提交，未推送到远端仓库，未重启 Appium 或 SharePlay，未向远端面板投递命令（仅向 `w1:pA` shell 注入只读脚本）。
- 未修改远端源码、`M appium.sh`、`?? 200/260/300` 或任何远端运维面板；未清理远端遗留文件与 `/tmp` 辅助文件。
- 本轮无 open issue，无需关闭。

---

## 5. 未验证项与下一轮关注点

- 协调者/运维对 guest 房 `FM16319751` 与已关闭自有房 `FM15321640` 的处置决定（本节点仅给建议）。
- #596 新功能（自动接受上座/上麦邀请弹窗）在观察期内 0 次触发，真实弹窗上的 XPath 与 `timeout=2` 失败分支仍未验证。
- 其余未验证项与下一轮关注点见 [run52-patrol-report.md](./run52-patrol-report.md) §6 / §8。
