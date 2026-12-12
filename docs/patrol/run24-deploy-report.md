# Run24 D2 — PR #579 合并部署 + P5 部署后复核报告

- 执行角色：Orca worker（task_66cf56d498f2），2026-12-12 CST
- 目标：squash 合并 PR #579 → 远端部署 → P5 复核跨路径回声与两条周期性 WARNING 是否消失

## 1. 验收放行

- 黑盒验收结论：**部分通过**（`docs/acceptance/blackbox-acceptance/2026-12-12-run24-recurring-warnings/execution-report.md`）。
  - AC-001–AC-009 本地契约全部 passed；受影响面 79 passed、座位/可观测性冒烟 14 passed、全量 3215 passed；无 failed 门。
  - 唯一 deferred 的 AC-010 即「修复后生产/真机复核」，由本报告第 4 节 P5 覆盖；AC-R1（P1 对 C，TTL 过期远距回读）在 PR 中声明 out_of_scope。
- 协调者放行口径：`/tmp/run24-d2-authorization.md`（2026-12-12 21:0x CST）明确「部分通过可合并部署」，理由与上述一致；不再合并验收分支（验收产物已随 PR head `a2608d3`）。

## 2. Squash 合并（任务 1）

- PR：**#579** `fix(run24): 消除补漏/实时跨路径回声与两条周期性 WARNING`，base `main`，head `fix/run24-recurring-warnings`。
- 合并前 CI：`Test` **pass（5m28s）**，`mergeStateStatus=CLEAN`。
- 账号：`remote.origin.url` = `forchain/UShareIPlay`，`gh auth switch -h github.com -u forchain` 后操作，结束时切回 `OutlierChainer`。
- 合并方式：`gh pr merge 579 --squash`（未 `--delete-branch`，未 force push）。
- 结果：
  - PR `state=MERGED`，`mergedAt=2026-12-12T13:11:01Z`，`mergedBy=forchain`。
  - `mergeCommit` = **`d96a8b7f83f98cea9506826b4bbc6951591974ba`**。
- 单提交证据：
  - `git rev-list --count 253a8625c1c5fba2885e8a86ce40b084abb799e1..origin/main` = **1**。
  - `git rev-list --parents -1 origin/main` = `d96a8b7… 253a862…`，父提交即合并前 main。
  - `git log --oneline -3 origin/main`：`d96a8b7 fix(run24): … (#579)` / `253a862 docs: 归档 run23 …`。
- 三处一致：PR `mergeCommit` = `origin/main` = 本地 `main` = **`d96a8b7`**。
- 本地主 worktree：`git merge --ff-only origin/main` 成功，253a862 → d96a8b7；无未跟踪巡检文档需要备份（仅有 `.commandcode/` 目录，未纳入版本控制）。
- 合并内容：25 files changed, 1516 insertions(+), 32 deletions(-)，含 4 个生产文件、13 个测试文件、验收产物与 2 份巡检/修复报告。

## 3. 远端部署（任务 2，herdr 面板）

- 远端：`tony@192.168.8.103`，`herdr --machine ushare-play-103`，全部操作经 `pane run/read`；未 ssh、未 attach、未 `pane focus`、未向 `w1:p1` 注入任何文本。
- 拉取（`w1:pA` 仓库 shell）：
  - `git pull --ff-only origin main` → `HEAD` = **`d96a8b7f`**（= 合并提交）。
  - `git status --short` = **` M appium.sh`**（历史遗留改动原样保留，未 reset/checkout/stash/clean）。
- 停止旧进程（`w1:pA` 按 PID，不向 `w1:pB` 注入停止命令）：
  - 旧进程：`bash ./run.sh 1168326` / `uv run ushareiplay 1168354` / `python …/bin/ushareiplay 1168357`（起于 18:16:47）。
  - `kill -TERM 1168357` → 2s 内退出，uv/bash 随之退出；`ps` 输出 **`NONE-REMAINING`**。
  - `w1:pB` 回到 shell 提示符后，才执行 `pane run w1:pB "bash ./run.sh"`。
- 新进程（`NEWPID=1225077`，起于 21:11:39，晚于旧 PID）：
  - `bash ./run.sh` **1225048** @ 21:11:39
  - `uv run ushareiplay` **1225074** @ 21:11:39
  - `python …/bin/ushareiplay` **1225077** @ 21:11:39
- 日志轮转：旧 `UShareIPlay.log`（18:17–21:10）已轮转，新 `UShareIPlay.log` 首行 **`12-12 21:12:38`**（新 run 初始化）。
- 健康检查（只读，从 `w1:pA` 执行）：
  - Appium `GET http://127.0.0.1:4723/status` → **HTTP 200**，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`。appium 面板 `w1:p1` 保持运行，未重启。
  - `adb devices -l`：`emulator-5554 device …`、`goldens-galaxy-note9.tail70818.ts.net:5555 device …`（两台均 `device`）。
- 启动日志：`[run.sh] Appium 服务健康` → `检测到 config.local.yaml 中覆盖了元素定义…` → `正在通过Appium server启动QQ Music` → `12-12 21:12:39 [I]start_monitoring:323 - 控制台输入线程已启动`。

## 4. P5 部署后复核（任务 3）

- 观察窗口：新进程起于 **21:11:39**；新日志 `UShareIPlay.log` 覆盖 **21:12:38 → 22:03:02**（**50 分 24 秒**），chat.log 覆盖 21:17:20 → 22:02:32（23 条记录）。含 22:00 整点边界（21:58:00–22:03:59）。
- 日志轮转【已证实】：旧 `UShareIPlay.log`（18:17–21:10）→ `UShareIPlay_2026-12-12_21-10-21.log`；旧 `chat.log` → `chat_2026-12-12_21-10-24.log`；新 run 两个日志文件均重新生成。
- 进程【已证实】：`python …/bin/ushareiplay 1225077 @ 21:11:39` 全程在跑（22:04:07 采样时仍在），晚于旧 PID 1168357 @ 18:16:48。

### 4.1 实测数字

| 指标 | 部署前（run23 构建，18:17–21:10） | 部署后（run24 构建，21:12:38–22:03:02） | 判定 |
|---|---:|---:|---|
| app log `[W]` | 12 | **0** | 【已证实】WARNING 归零 |
| app log `[E]` | 2 | **0** | 【已证实】无 ERROR |
| `room_name_in_dialog` | 8 次，其中 **W=3** | 2 次，**全部 DEBUG（W=0）** | 【已证实】P3 已降级为 DEBUG |
| `play_mode_key drift`（W） | 1（`recorded=unknown`=1） | **0**；1 次 `playlist` 读取为 `INFO play_mode_key updated: unknown -> random`（21:21:18） | 【已证实】P2 初始化不告警 |
| `songs in playlist` 读取 | — | 1 次（21:21:18） | 【已证实】歌单可读 |
| `released: chat_backfill` | 12 | 4（21:19:24、21:21:08、21:23:42、22:02:32） | 【已证实】补漏窗口覆盖 |
| chat.log 记录 / 去重 / 重复对 | 95 / 79 / 16（dt=0 共 4，重复率 16.8%） | **23 / 20 / 3**（重复率 **13.0%**） | — |
| 跨事件回声（0 < dt ≤ 90s，紧贴 release） | 有（20:49:17/18 dt=1s、20:51:16/20 dt=4s 等） | **0 对** | 【已证实】A/B 目标达成 |
| dt=0 同秒重复对 | 4（20:49:18×3、20:51:16×1，均贴 release 时刻） | 2（21:19:24，贴 release 时刻） | 【推断】同批/同扫描重复，见 4.3 |
| 长距回读（dt>90s） | 6 对（592s、1444s、2593s、3017s、3644s、7202s） | 1 对（21:24:59 → 22:02:32，**2253s**） | 【已证实】P1 对 C 残余仍在 |
| 22:00 整点前后（21:58–22:03）`[W]` | — | **0** | 【已证实】整点不再刷 RN/PM WARNING |

### 4.2 逐项复核

1. **P3 `room_name_in_dialog`**【已证实】：新窗口仅 2 次探针，级别均为 `[D]`；50 分钟含整点边界，`[W]`=0。基线同一构建 3 条 W（18:18:29、20:39:10、20:45:57）。
2. **P2 `play_mode_key drift`**【已证实】：无 drift 行；首次歌单读取（21:21:18）输出 `INFO play_mode_key updated: unknown -> random (reason=mode_ui_detect)`，随后 `songs in playlist` 正常。已知值真实漂移的告警分支本轮未触发（窗口内无真实漂移事件）【未验证】。
3. **P1 跨路径回声（对 A/B）**【已证实】：4 轮补漏共释放 4 次；release 后 90s 内、文本相同且 **dt>0** 的重复对为 **0**。基线中 18:53:22/28（dt=6s）、19:01:57/59（dt=2s）这类 A/B 回声未在新窗口出现。
4. **P1 对 C（TTL 过期远距回读）**【已证实】：21:24:59 `标题已更新为: 专注陪伴` 于 **22:02:32** 被补漏重新读入（dt=2253s，已超 `BACKFILL_LEDGER_TTL_SECONDS=600`），与 PR 声明的 out_of_scope 残余一致；机制仍在。
5. **合法公告未被误杀**【已证实】：新窗口 chat.log 仍有真实事件消息（21:19:24 的游乐场/糖果铺公告 7 条、21:19:29/21:20:54 的用户命令与 bot 回执等），未被全局文本去重吞掉。

### 4.3 对 21:19:24 两对 dt=0 重复的判定

- 事实【已证实】：该轮补漏 21:19:07 acquire → 21:19:24 release；同一秒写入 7 条记录，其中 `biubiubiu` 的游乐场公告、`流莽` 的糖果铺公告各出现 2 次，均为**同一批**（扫描结束后的 21:19:24 一秒内集中落盘）；app 日志在该秒只有补漏收尾动作（`ensure_chat_window_closed` / `released: chat_backfill`），无其他消息处理记录。注意：普通消息的 live 派发本身不写 app 日志，故不能仅凭日志排除实时路径，分类为推断。
- 对照【已证实】：部署前构建在补漏 release 时刻同样存在 dt=0 同秒对（20:49:18 ×3、20:51:16 ×1），说明这是**既有**的同批/同扫描重复，不是 run24 新引入。
- 判定【推断】：这两对属于「同一批补漏内的同文本两行」——PR 明确保留该行为（不按文本全局去重，避免误杀合法同文本公告）；它**不是** run24 要修的「补漏派发后实时再派发」跨路径回声（该类在窗口内为 0）。无稳定行 ID，无法进一步区分是 UI 列表真重复还是滚动重叠重读，记为【推断】。

## 5. 结论与残留

- 合并：PR #579 squash 为 **`d96a8b7`**，主干仅 +1 提交，PR/远端/本地三处 SHA 一致。
- 部署：远端 `pull --ff-only` 至 `d96a8b7`，服务与新日志均重启（新 PID 1225077 @ 21:11:39），Appium `/status` HTTP 200 `ready:true`，两台 adb 设备均 `device`。
- P5（50 分钟，含整点）：`[W]`=0、`[E]`=0，RN/PM 两类周期性 WARNING 均消失；P1 的 A/B 跨路径回声（dt>0 ≤90s）=0；合法消息正常记录。
- 残留（与 PR 声明一致，非本轮目标）：P1 对 C（TTL 过期后 >600s 远距回读）仍存在，实测 1 对 2253s；同秒同批重复 2 对属既有/设计内行为。
- 【未验证】：已知 `play_mode_key` 真实漂移（非 unknown）的告警分支本轮无事件触发；真机 UI 滚动/动画层面的同秒重复来源无稳定行 ID 可证明。
