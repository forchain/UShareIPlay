# run32 部署报告（#585 squash 合并 + herdr 部署 + 部署后复核）

- 上游：run32 巡检 / 修复 / 黑盒验收（裁决 **PASS**，明确「允许下游 squash 合并并部署」）。
- 验收证据：`docs/acceptance/blackbox-acceptance/2026-12-14-run32-playlist-reject-no-retry/execution-report.md`（run32-accept worktree）。
- 工作 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run32-fix`
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`），仓库 `/home/tony/github.com/forchain/UShareIPlay`
- 执行时间：2026-12-14 05:53–06:02 CST

---

## 1. 结论速览

| 项 | 结果 |
|---|---|
| PR | **#585** `fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING`，base `main` ← head `fix/run32-playlist-reject-no-retry` |
| 合并前置 | `state=OPEN`、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`、CI `Test=SUCCESS` |
| 合并方式 | `gh pr merge 585 --squash`（未用 `--merge`/`--rebase`/`--delete-branch`，无 force push） |
| 合并前 main | `6fe4c3aeadbadb19e41174d6b5acee62c7716703` |
| 合并 SHA | **`1634fc73136cf06d6547871451d7aaa12dbd419d`** |
| N→1 证据 | `git rev-list --count 6fe4c3a..origin/main` = **1** |
| 三处 SHA | PR `mergeCommit` = `origin/main` = 本地 `main` = `1634fc73136cf06d6547871451d7aaa12dbd419d` |
| 远端 HEAD | `1634fc73136cf06d6547871451d7aaa12dbd419d`（部署后复核一致） |
| 服务 PID（新） | `1651679`(bash ./run.sh) / `1651704`(uv run ushareiplay) / `1651707`(python ushareiplay)，启动 `05:55:29` |
| 服务 PID（旧） | `1568415` / `1568440` / `1568443`（已全部退出） |
| Appium PID | `1550347`(bash ./appium.sh) / `1550357`(node appium)，**未变** |
| Appium 健康 | `/status` **200 + `ready:true`**（build 2.13.1）；`/sessions` 200；新 session `78b694d9...` `/source` 200 / 84760 bytes |
| adb | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` |
| 新日志 | `logs/UShareIPlay.log` 新文件（旧日志归档 `UShareIPlay_2026-12-14_05-54-33.log`），`05:55:42` 起，末行与当前时间差 < 120s |
| 新日志计数 | `[W]=0`、`[E]=0`、`Traceback=0` |
| 暂停态 | 无 `!stop` / paused 记录 |
| 整点复核（06:00） | playlist 定时器**成功播放**（无拒绝、无 `retrying` W）；P4 拒绝路径本小时未触发，见 §5.3 |
| issue | **本轮不关 issue**（上游未要求；#583 仅作遗留跟踪，见 §6） |

---

## 2. 账号切换（AGENTS.md 硬要求）

```text
$ gh auth switch -h github.com -u forchain
✓ Switched active account for github.com to forchain
$ gh api user --jq .login
forchain

# 合并完成后
$ gh auth switch -h github.com -u OutlierChainer
✓ Switched active account for github.com to OutlierChainer
$ gh api user --jq .login
OutlierChainer
```

---

## 3. Squash 合并

### 3.1 合并前核对

```text
$ gh pr view 585 --json number,title,state,mergeable,mergeStateStatus,baseRefName,headRefName,headRefOid,commits,mergeCommit,url
{"baseRefName":"main","headRefName":"fix/run32-playlist-reject-no-retry",
 "headRefOid":"3462478c948ae9391286fc17f3e4c0f873c9ad99",
 "mergeable":"MERGEABLE","mergeStateStatus":"CLEAN","number":585,"state":"OPEN",
 "commits":[bc20122, 3462478], ...}
$ gh pr checks 585
Test    pass    6m16s
$ git fetch origin main && git rev-parse origin/main
6fe4c3aeadbadb19e41174d6b5acee62c7716703
$ git rev-list --count origin/main..origin/fix/run32-playlist-reject-no-retry
2
```

### 3.2 合并

```text
$ gh auth switch -h github.com -u forchain && gh api user --jq .login
forchain
$ gh pr merge 585 --squash
（成功，无输出）
```

### 3.3 合并后证明 N→1

```text
$ gh pr view 585 --json state,mergeCommit
{"mergeCommit":"1634fc73136cf06d6547871451d7aaa12dbd419d","state":"MERGED"}
$ git fetch origin main && git rev-parse origin/main
1634fc73136cf06d6547871451d7aaa12dbd419d
$ git log --oneline origin/main -3
1634fc7 fix(run32): 歌单守护拒绝不再触发通用重试与假 WARNING (#585)
6fe4c3a docs: 归档 run31 巡检收尾清理报告
ec8469d docs: 归档 run31 巡检健康与复核报告
$ git rev-list --count 6fe4c3aeadbadb19e41174d6b5acee62c7716703..origin/main
1
$ git -C /Volumes/Data/github.com/forchain/UShareIPlay pull --ff-only origin main
...
$ git -C /Volumes/Data/github.com/forchain/UShareIPlay rev-parse main
1634fc73136cf06d6547871451d7aaa12dbd419d
```

结论：两个提交被挤压成 **1** 个；PR `mergeCommit` = `origin/main` = 本地 `main` = `1634fc73`。

---

## 4. 远端部署（全部经 herdr 面板）

> 面板：`w1:p9` 仓库 shell（诊断/拉取），`w1:pB` 服务（`bash ./run.sh` 前台）。未 SSH、未 attach、未 focus、未改远端文件。

### 4.1 `w1:p9` 部署前状态

```text
$ herdr --machine ushare-play-103 pane run w1:p9 'git rev-parse HEAD; git status --short'
768ec45cbe0d1778ea4546a6496d432397acf213
 M appium.sh
?? 260
?? 300
```

- `M appium.sh` 为历史遗留，未触碰。
- 另有未跟踪文件 `260`、`300`（Netscape cookie 文本，非本轮产生），未触碰。

### 4.2 `w1:p9` 拉取

```text
$ git pull --ff-only origin main
Updating 768ec45c..1634fc73
Fast-forward
 17 files changed, 1250 insertions(+), 17 deletions(-)
$ git rev-parse HEAD
1634fc73136cf06d6547871451d7aaa12dbd419d
$ git status --short
 M appium.sh
?? 260
?? 300
```

### 4.3 Appium 健康（`w1:p9` 诊断）

```text
$ curl -s http://127.0.0.1:4723/status
{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}
$ curl -s -o /tmp/appium_sessions.json -w 'http=%{http_code}\n' http://127.0.0.1:4723/sessions
http=200
$ cat /tmp/appium_sessions.json
{"value":[{"id":"78b694d9-b1ea-4d16-ac31-ce129daf4b14", ... platformVersion 10, cn.soulapp.android ...}]}
$ curl -s -o /dev/null -w 'source_http=%{http_code} size=%{size_download}\n' \
    http://127.0.0.1:4723/session/78b694d9-b1ea-4d16-ac31-ce129daf4b14/source
source_http=200 size=84760
$ pgrep -af 'node /usr/local/bin/appium'
1550357 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
$ adb devices
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
```

> 说明：首次在旧实例运行时 `/status` 曾返回 404，服务切换/会话重建后再测为 **200 + `ready:true`**；Appium PID 全程未变，未重启。

### 4.4 `w1:pB` 重启 SharePlay

旧进程（部署前）：

```text
1568415 bash ./run.sh
1568440 uv run ushareiplay
1568443 .../.venv/bin/python3 .../bin/ushareiplay
```

停止与确认：

```text
$ herdr --machine ushare-play-103 pane send-keys w1:pB C-c
（日志：05:54:33 [I]stop:407 - Application stopped）
# 进程未自行退出 → SIGTERM
$ kill -TERM 1568443 1568440 1568415
$ for p in 1568415 1568440 1568443; do kill -0 $p ...; done
1568415 gone
1568440 gone
1568443 gone
```

拉起（旧进程确认退出后）：

```text
$ herdr --machine ushare-play-103 pane run w1:pB 'cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh'
[run.sh] 执行前置运行环境健康检查...
[run.sh] Appium 服务健康 (http://192.168.8.103:4723/status)。
[run.sh] 前置检查完成。
检测到 config.local.yaml 中覆盖了元素定义: soul.elements, soul.risk_elements, qq_music.elements。...
正在通过Appium server启动QQ Music...
正在启动QQ Music: com.tencent.qqmusic/.activity.AppStarterActivity
QQ Music启动成功
...
12-14 05:55:40 [I]verify_current_room:1095 - Room verified at startup: FM15321640
12-14 05:55:40 [I]start_monitoring:330 - 开始主监控循环...
```

新进程：

```text
1651679 bash ./run.sh
1651704 uv run ushareiplay
1651707 .../.venv/bin/python3 .../bin/ushareiplay
$ ps -o pid,lstart,etime,cmd -p 1651707
1651707 Mon Dec 14 05:55:29 2026   ... bin/ushareiplay
```

---

## 5. 部署后复核

### 5.1 进程 / HEAD / 日志

```text
$ pgrep -af 'ushareiplay|run.sh'
1651679 bash ./run.sh
1651704 uv run ushareiplay
1651707 .../.venv/bin/python3 .../bin/ushareiplay
$ pgrep -af 'node /usr/local/bin/appium|bash ./appium.sh'
1550347 /bin/bash ./appium.sh
1550357 node /usr/local/bin/appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload
$ git -C /home/tony/github.com/forchain/UShareIPlay rev-parse HEAD
1634fc73136cf06d6547871451d7aaa12dbd419d
$ date '+%F %T'; stat -c '%y %s' logs/UShareIPlay.log; wc -l logs/UShareIPlay.log
2026-12-14 05:55:51
2026-12-14 05:55:42.648836130 +0800 6006
79
$ ls -lt logs | head -4
-rw-rw-r-- 1 tony tony     6006 Dec 14 05:55 UShareIPlay.log
-rw-rw-r-- 1 tony tony    89669 Dec 14 05:54 UShareIPlay_2026-12-14_05-54-33.log
...
$ grep -c '[W]' logs/UShareIPlay.log; grep -c '[E]' logs/UShareIPlay.log; grep -c 'Traceback' logs/UShareIPlay.log
0
0
0
$ grep -in 'stop|暂停|paused' logs/UShareIPlay.log | tail -5
（无输出）
```

- 新日志文件从 `05:55` 开始（旧日志在启动时归档为 `UShareIPlay_2026-12-14_05-54-33.log`）。
- 末行时间 `05:55:42`，检查时 `05:55:51`，差 9s（< 120s，活跃）。
- 新构建日志段 `[W]=0`、`[E]=0`、`Traceback=0`，无暂停态。

### 5.2 部署后健康

```text
$ adb devices
emulator-5554   device
goldens-galaxy-note9.tail70818.ts.net:5555      device
$ curl -s http://127.0.0.1:4723/status
{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}
$ curl .../sessions                     → 200
$ curl .../session/78b694d9.../source   → 200 / 84760 bytes
```

### 5.3 整点效果（AC-PROD）

部署后首个整点（06:00）观察：

```text
$ grep '06:00' logs/UShareIPlay.log | tail -40
12-14 06:00:40 [I]current_playlist_name:80 - Playlist name set to: 纯音乐 | 舒缓治愈心灵的音乐
12-14 06:00:40 [I]execute:386 - Playback started: mode=playlist, song=, requester=Timer
12-14 06:00:40 [I]send_screen_message:63 - Silent command suppressed screen message: ...
12-14 06:00:40 [I]execute_command_messages:439 - 1/1 commands processed
$ grep -c 'Playback rejected by song protection' logs/UShareIPlay.log   → 0
$ grep -c 'failed on first attempt' logs/UShareIPlay.log                 → 0
$ grep -c '[W]' logs/UShareIPlay.log                                     → 0
```

结论（如实）：

- 06:00 整点 Timer 的 `playlist` **成功播放**（`Playback started`），歌单守护**未拒绝**，因此本小时没有走到 P4 的拒绝分支；`retrying (1/1)` W 为 0 属于预期。
- P4 的核心行为（拒绝 → 不重试、不 W）本轮已由黑盒验收的**离线探针 + pre-fix 负向对照**证明（`execution-report.md` §AC-REPRO/§AC-C4）；生产侧要观察到该分支，需等到「播放者非歌单拥有者且 Timer 在整点触发 playlist」的窗口。
- AC-PROD 要求「连续 ≥2 个整点」；本轮只覆盖 06:00 一个整点，且该整点未触发拒绝路径，故 AC-PROD **仍未完成**，保留为未验证项（见 §7）。
- 06:03 静默 `/info` 显示当前 `player_name=Joyer`（正常用户），`[歌单] 纯音乐 ... (by Timer)`：若 07:00 整点仍由 Joyer 播放，Timer 的 `playlist` 应命中守护拒绝，即可观察 P4 修复后的真实生产效果（见 §5.3b）。

### 5.3b 07:00 整点复验（拒绝窗口）

<!-- PENDING_0700 -->

### 5.4 部署后命令通道冒烟

```text
$ echo /info > .agent/commands/verify-info.cmd     # .agent/ 为 gitignored 运行通道
# 服务日志
12-14 06:01:14 [I]_route_text:461 - agent_spool message added to queue: /info
12-14 06:01:15 [I]send_screen_message:63 - Silent command suppressed screen message: [06:01:15] info ... @Joyer
12-14 06:01:15 [I]send_screen_message:63 - Silent command suppressed screen message: 播放模式: 随机播放
12-14 06:01:15 [I]execute_command_messages:439 - 1/1 commands processed
```

新进程能接收并处理静默命令，回复被 `Silent command suppressed` 抑制，未向房间广播。

### 5.5 复核时点

```text
$ date '+%F %T'        → 2026-12-14 06:01:39 CST
$ tail -n 1 logs/UShareIPlay.log
12-14 06:01:15 [I]execute_command_messages:439 - 1/1 commands processed
```

末行日志与当前时间差约 24s（< 120s，活跃）。

---

## 6. issue 收口

- 上游验收/任务均**未明确要求关闭任何 issue**，因此**本轮不关 issue**。
- `#583` 在巡检/修复报告中列为「机制未定论，另由 issue 跟踪」，不属本轮 P4 收口范围。

---

## 7. 未验证 / 遗留

| 项 | 状态 | 说明 |
|---|---|---|
| 部署后跨 ≥2 个整点无 `retrying (1/1)` W | 【未完成 / 待续】 | 06:00 整点已观察：playlist 成功播放、无拒绝、无 W；该整点未触发 P4 拒绝分支。AC-PROD 要求 ≥2 个整点且需命中拒绝窗口，需 07:00 后再复核 |
| Appium `/status` ready:true | 【已验证】 | `/status` 200 + `ready:true`，build 2.13.1（旧实例首测曾 404，切换后复测通过） |
| 远端未跟踪文件 `260` / `300` | 【非本轮】 | Netscape cookie 文本，部署前已存在，未触碰 |
| `skip`/`pause` 守护拒绝重试 | 【遗留】 | 本轮未改，巡检判定当前无周期性触发 |
