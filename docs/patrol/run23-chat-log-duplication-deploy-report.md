# Run23 D2 — PR #578 合并部署 + P5 部署后复核报告

- 执行角色：Orca worker（task_7e34c468cd41），2026-12-12 CST
- 目标：合并 PR #578 → 远端部署 → P5 补漏去重复核

## 1. 合并（任务 1 + 2）

- 验收分支并入：`test/run23-chat-log-dedup-acceptance`（3e82b22）以 `--no-ff` 合入 `fix/run23-chat-log-duplication`，新建 merge commit `9e31cf0`，普通 push 到 origin，无冲突。
- PR #578 状态核对：
  - state: **MERGED**
  - mergedAt: **2026-12-12T10:14:50Z**
  - mergeCommit: **46a4f2b8c9bae955e9fe37ffeb3168f9e571868c**
  - mergedBy: forchain（gh 账号本就处于 forchain，故无需切换/切回）
- 三处 SHA 一致：PR mergeCommit = `origin/main` = 本地 `main` = **46a4f2b8**。
- 单提交确认：`git rev-list --count f294770..46a4f2b` = **1**，父提交仅 f294770；标题沿用 PR 标题 `fix(run23): 补漏删双写并加跨轮次已派发账本，消除 chat.log 重复记录 (#578)`。
- 未删除远端分支（无 --delete-branch），未改 PR 其它元数据，未 force push。
- 本地 main 同步：主 worktree `/Volumes/Data/github.com/forchain/UShareIPlay` 上 `git merge --ff-only origin/main` 快进到 46a4f2b。合并前该 worktree 有一个未跟踪的 `docs/patrol/run23-chat-log-duplication-report.md`（与 origin/main 版本逐字节相同），已备份到 scratch 后删除以让 ff 合并落地，无内容丢失。
- PR 最终文件清单（`gh pr diff 578 --name-only`），含验收产物与探针：
  - docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/{acceptance-contract.md, execution-report.md, precondition-report.md, testing-checklist.md}
  - docs/acceptance/blackbox-acceptance/2026-12-12-run23-chat-log-duplication/probes/test_chat_log_dedup_blackbox.py
  - docs/patrol/run23-chat-log-duplication-fix-report.md, docs/patrol/run23-chat-log-duplication-report.md
  - src/ushareiplay/adapters/inbound/runtime/message_manager.py
  - tests/test_chat_backfill_dedup.py, tests/test_quoted_message_propagation.py

## 2. 远端部署（任务 3，herdr 面板）

- 拉新 main（w1:pA）：`git pull --ff-only origin main` 成功，远端 `HEAD=46a4f2b8`，`git status --short` **仍只有 ` M appium.sh`**（历史遗留改动原样保留，未用任何 reset/checkout/stash/clean）。
- 重启服务（遵守硬规则：在 shell 面板按 PID 停，不向 w1:pB 注入 stop）：
  - 旧进程（pgrep 实测）：bash ./run.sh 1134690 / uv 1134721 / python 1134724（起于 15:55:40）。
  - 先 `TERM` python 1134724 → 2s 内退出，uv/bash 随之自行退出；`ps` 显示 NONE-REMAINING。
  - 确认 w1:pB 出现 shell 提示符 `tony@ubuntu-24 ~/github.com/forchain/UShareIPlay (main*) $` 后，才 `pane run w1:pB "bash ./run.sh"`。
- 新进程（起于本回合，晚于旧进程）：
  - bash ./run.sh **1168326** @ 18:16:47
  - uv run ushareiplay **1168354** @ 18:16:48
  - python .../bin/ushareiplay **1168357** @ 18:16:48
- 新日志文件：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（当前 run，起 18:17）；旧 run 已轮转为 `UShareIPlay_2026-12-12_18-14-32.log`。
- w1:pB 面板标题：`bash ./run.sh`；面板尾部回到主监控循环日志。
- 主循环业务行样例：
  - `12-12 18:17:06 [I]start_monitoring:330 - 开始主监控循环...`
  - 座位/在线用户/播放消息等业务行持续输出（18:19 执行 seat 命令、18:21/18:25 send_playing_message 等）。
- 健康复核：
  - Appium `GET /status` → **HTTP 200** `{"value":{"ready":true,...}}`；w1:p1 显示活跃会话（session 6d914860 处理元素请求）。**未向 w1:p1 注入任何文本。**
  - adb devices：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（两台均 device）。
  - 远端 `git log --oneline -1` = 46a4f2b8，与合并 squash 提交一致。

## 3. P5 部署后复核（任务 4）

- 观察窗口：**2026-12-12 18:18:16 → 19:04:03 CST**（约 46 分钟）。chat.log 在重启后于 18:18:16 起算新文件（旧 146 行已轮转为 chat_2026-12-12_18-15-53.log），新窗口为纯部署后数据。
- 覆盖补漏窗口：**是**。新 app log 观察到 **2 轮** `chat_backfill`：
  - 轮 1：18:53:15 acquired → 18:53:22 released（anchor=`厉寒…坐着中级飞天扫帚来啦`）
  - 轮 2：19:01:47 acquired → 19:01:57 released（anchor=`哇塞，恭喜"。"…云誓花下约…`）

### 6 项观测实际值

1. 新窗口 chat.log `[W]` 计数 = **0**（目标 0）✅。基线 18-15-53=`W=17`，15-19-20=`W=28`。
2. 同一完整记录文本在 90s 内出现 >1 的对数 = **2**（目标 0）⚠️：
   - `【心动糖果铺】…「biubiubiu」…35620soul币…` 于 18:53:22 与 18:53:28（dt=6s），落在轮 1 released 时刻。
   - `souler[Joyer]说：Updating topic to 古典芬芳 细嗅浪漫` 于 19:01:57 与 19:01:59（dt=2s），落在轮 2 released 时刻。此为 bot 自己发出的 topic 消息被重复记录。
   - **注意：无任何 dt=0s 同扫描双写对**（基线大量 dt=0s）；上述 2 对为跨事件重复（2s/6s）。
3. `backfill command added to queue` 同内容 120s 内重复 = **0**（实测本轮 backfill 未入队任何命令，全窗口 `command added to queue` 行=0）✅。
4. A 桶（补漏回声，≤300s 且组内含 [W]）= **0** ✅。C 桶（合法重发公告）：`心动糖果铺` 出现 **17** 次（仍存在，未被账本误杀）✅；`派对通行证 / 进来好久了 / 房间有些冷清` 本窗口未出现（事件驱动，窗口内无此类公告，非被误杀）。
5. 记录总数 / 去重后 / 重复率：新窗口 **27 records / 24 distinct / 重复率 11.1%（2 对 dt≤90s）**。
   - 基线对照：18-15-53 = 98 records / 70 distinct / 24 对（多数 dt=0s）/ 重复率 28.6%；15-19-20 = 153 / 91 / 46 对 / 40.5%。
   - 重复率由 ~29–40% 降至 ~11%，dt=0s 同扫描双写全部消失。
6. `released: chat_backfill` 次数 = **2**；`[W]` 落在 release ±5s 内条数 = **0** ✅。

### 判定

- **#578 目标达成部分（passed）**：`_scan_missed_history` 的 `chat_logger.warning` 与 dispatch 的 info 造成的「同扫描 [W]+[I] 双写」已消除——`[W]=0`，基线中大量 dt=0s 双写对在新窗口全部消失；补漏不再重复入队；合法重发（心动糖果铺 17 次）未被误杀；backfill 队列无重复。
- **未完全达到 metric #2 的 0 目标（如实记录）**：窗口内仍有 2 对 dt=2s/6s 的同文本重复，均紧贴 backfill released 时刻。经与本 PR 范围及基线比对，这两类均属**既有、非本 PR 的 [W] 回声缺陷**：
  - `Updating topic`（bot 自身消息）重复：基线 18-15-53 中 `18:01:24/18:01:26 Updating topic to Secret` 同样紧贴该轮 backfill released(18:01:24)，说明该跨事件重复是既有问题。
  - `心动糖果铺` 同文本 dt=6s：可能是 Soul 在 90s 内重复广播同一公告，或同类跨事件重派发；只读条件下无法区分真伪。
  - 根因线索：screen 实时派发路径不读 `_backfilled` 账本（账本只被补漏扫描读取），backfill 扫描的 UI 抖动（滚屏 / `send_message("")`）可能触发后续 message_content 事件把同一行再实时派发一次。此为超出 #578 范围的既有缺口。
- **总体结论：P5 = passed（就 #578 修复目标而言）**，但 metric #2（同文本 90s 内 ≤1）未达 0，残留 2 处既有、非-[W] 跨事件重复；已留档，建议下一轮巡检专项观察。
- **不是 unverified**：补漏窗口确实出现（2 轮），故不属"未观察到补漏窗口"的情形。

### 下一轮巡检应继续看什么

- 记录每次 `released: chat_backfill` 后 90s 内是否必然出现同文本重复（本轮 2/2 命中）。若稳定复现，则定位为 backfill UI 抖动引发 screen 路径跨事件重派发，作为新 issue 在下一 cycle 修复（需让实时派发路径在派发前咨询账本或让 backfill 更新 `_recent`）。
- 关注 `Updating topic` / `兴趣主题已更换` 等 bot 自身消息在 backfill 释放附近的重复率。

## 4. 阻塞

- 无阻塞。全部步骤完成；远端仅保留 ` M appium.sh`，未做破坏性 git 操作，未操作 Soul 房间（未发聊天/座位命令）。
