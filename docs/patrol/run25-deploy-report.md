# Run25 F — PR #580 合并部署 + 部署后复核报告

- 执行角色：Orca worker（task_3bd45cfd5b62），2026-12-13 CST
- 目标：squash 合并 PR #580 → 远端 herdr 面板部署 → 复核验收报告中 6 条 deferred AC
- 前置放行：`docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/execution-report.md`
  总结论 **partially passed**（离线 21 条 AC 全过、0 failed）；6 条 deferred 全部为「部署后复核」类，
  与本任务第 3 步范围一致 → 满足继续合并的条件。
- 协调者备注：同目录 `DEPLOY-NOTES.md`（PR/分支/远端现状口径）。

## 1. Squash 合并

| 项 | 值 |
|---|---|
| PR | **#580** `fix(run25): 收口座位面板重扫死循环与周期性 WARNING` |
| base / head | `main` / `fix/run25-patrol-regressions`（head SHA `86dd702`） |
| 合并前 CI | `Test` = **SUCCESS**（5m22s，run 49002878493） |
| 合并前 `mergeStateStatus` | **CLEAN** |
| 账号 | 远端 `forchain/UShareIPlay` → `gh auth switch -h github.com -u forchain`；操作完切回 `OutlierChainer` |
| 合并方式 | `gh pr merge 580 --squash`（未 `--delete-branch`，未 force push） |
| 合并结果 | `state=MERGED`，`mergedAt=2026-12-12T17:26:09Z`（= 12-13 01:26:09 CST），`mergedBy=forchain` |
| **合并 SHA** | **`d3e8feb34df6a715a45942849c48f82bea111101`** |

单提交证据【已证实】：

- `git rev-list --count 3d66167..origin/main` = **1**（PR 的 5 个提交被挤成一个）。
- `git rev-list --parents -1 origin/main` = `d3e8feb… 3d66167…`，父提交即合并前 main。
- 三处一致：PR `mergeCommit` = `origin/main` = 本地 `main` = **`d3e8feb`**。
- 本地主工作区 `git merge --ff-only origin/main` 成功（`3d66167` → `d3e8feb`）；未跟踪的 `.commandcode/` 与 `DEPLOY-NOTES.md` 原样保留，未提交。

## 2. 远端部署（herdr 面板）

- 远端：`tony@192.168.8.103`，machine `ushare-play-103`。全部操作只走 `pane run` / `pane read`；
  未 ssh、未 attach、未 `pane focus`、未向面板注入普通文字，未动 `w1:p1`（Appium）。
- 拉取（`w1:pA`）：`git pull --ff-only origin main` → HEAD = **`d3e8feb34`**（= 合并提交）。
  `git status --short` 仍为 **` M appium.sh`**（历史遗留，原样保留，未 reset/checkout/stash/clean）。
- 停旧进程（`w1:pA`）：旧三件套 `bash ./run.sh 1225048` / `uv run ushareiplay 1225074` /
  `python …/bin/ushareiplay 1225077`（起于 12-12 21:11:39）→ `kill -TERM 1225077`，
  3s 后 `ps` 输出 **`NONE-REMAINING`**，`w1:pB` 回到 shell 提示符。
- 启动（`w1:pB`）：`bash ./run.sh`。
- **新进程**【已证实】：
  - `bash ./run.sh` **1276939** @ **2026-12-13 01:29:12**
  - `uv run ushareiplay` **1276966** @ 01:29:13
  - `python …/bin/ushareiplay` **1276969** @ **01:29:13**（观察结束时 uptime 44:30，全程未重启）
- 健康检查【已证实】：
  - Appium `GET http://127.0.0.1:4723/status` → **HTTP 200**，`{"value":{"ready":true,…,"build":{"version":"2.13.1"}}}`。
  - Appium 进程 **未重启**：`/bin/bash ./appium.sh` 1258755 + `node …/appium` 1258763，
    起于 12-13 00:06:34（与部署前一致）。
  - `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`（两台均 `device`）。
- 日志轮转【已证实】：

| 日志 | 轮转前（旧 run） | 轮转后文件名 | 新文件首行 |
|---|---|---|---|
| 服务日志 | `UShareIPlay.log` 12-12 21:12:38 → 12-13 01:26:17 | `UShareIPlay_2026-12-13_01-26-17.log` | **`12-13 01:29:27`** |
| 聊天日志 | `chat.log` 12-12 21:17:20 → 12-13 01:28:17 | `chat_2026-12-13_01-28-17.log` | **`12-13 01:30:28`** |

## 3. 部署后复核

- **观察窗口**：新进程 01:29:13 起；服务日志覆盖 **01:29:27 → 02:10:47（41 分 20 秒）**，
  含 **02:00 整点边界**（01:58–02:03 区间 `[W]`/`[E]` = **0**）。chat.log 覆盖 01:30:28 → 02:13。
- 口径与 run24 部署报告 §4.1 一致（`[W]`/`[E]`/`Traceback` 计数、chat 记录/去重/重复对、
  release 后 ≤90s 且 dt>0 的跨路径回声、dt=0 同秒对、>600s 远距回读）。
  部署前基线 = 旧构建（#579）同一份 `UShareIPlay.log`（21:12:38–01:26:17，4h13m39s）。

### 3.1 部署前 / 后指标对比

| 指标 | 部署前（#579，4.21h） | 部署后（#580，0.69h） | 归一化（/h） | 判定 |
|---|---:|---:|---|---|
| 服务日志行数 | 2776 | 455 | — | — |
| `[W]` | 79 | **3** | 18.7 → **4.4** | 【已证实】降一个量级 |
| `[E]` | 63 | **1** | 14.9 → **1.5** | 【已证实】 |
| `Traceback` | 14 | **0** | 3.3 → **0** | 【已证实】 |
| `座位面板按钮不在页面` | 22 | **0** | 5.2 → **0** | 【已证实】周期性清障失败签名消失 |
| `_toggle 未找到座位面板按钮` | 16 | **0** | 3.8 → **0** | 【已证实】 |
| `avatar_card`（座位名片失败） | 42 | **0** | 9.9 → **0** | 【已证实】 |
| `expand_rescan` | 35 | 5 | 8.3 → 7.3 | 全部由专注人数变化触发（见 3.3），非周期 |
| `party_setting_button` 相关 | 46 | 2 | 10.9 → 2.9 | 【已证实】 |
| `ensure_synced_on_return` | 14 | **0** | 3.3 → **0** | 【已证实】 |
| `drawer_session` | 28 | 4 | 6.6 → 5.8 | 行为触发（在线名单刷新），非刷屏 |
| `No events triggered, pressed back` | 19 | **0** | 4.5 → **0** | 【已证实】P4 兜底不再高频 |
| `Online users count mismatch` | 1 | **0** | 0.24 → 0 | 【已证实】W=0（窗口内 D 也为 0，见 3.4） |
| `_init_driver` | 3 | **0** | 0.71 → 0 | 【已证实】窗口内 0 |
| `released: chat_backfill` | 7 | 2 | 1.7 → 2.9 | 补漏机制仍在工作 |
| chat.log 记录 / 去重 / 重复对 | 81 / 69 / 12（14.8%） | 31 / 29 / **2**（**6.5%**） | — | 【已证实】重复率下降 |
| 跨路径回声（release 后 ≤90s 且 dt>0） | 0 | **0** | — | 【已证实】无回退 |
| dt=0 同秒对 | 4 | **1** | — | 【已证实】仍属同批落盘（见 3.5） |
| >600s 远距回读 | 6 | **0** | — | 窗口短，见 3.5 |
| 02:00 整点前后 `[W]`/`[E]` | — | **0** | — | 【已证实】整点不再刷 |

### 3.2 逐条 deferred AC 复核

| AC | 判定 | 证据与说明 |
|---|---|---|
| **AC-P1B4** 真机清障 | **窗口内通过**【已证实】 | 41 分钟内 `座位面板按钮不在页面` = 0、`_toggle 未找到座位面板按钮` = 0（基线 22 / 16）。不再有 90–105s 周期重扫：重扫只出现在 01:30:26、01:39:24、01:40:18、01:50:33、02:10:11，均有对应的专注人数变化事件。同一专注人数最多 1 次重扫尝试（≤3 达标）。**24h 持续为零仍需下一轮复核**。 |
| **AC-P1C5** 熔断恢复 | **窗口内通过**【已证实】 | 实际观察到人数变化事件并成功重开闸：`01:38:31 Focus count updated: 4 -> 5` → 01:39:24 重扫；`01:39:28 5 -> 4` → 01:40:18 重扫；`01:49:44` → 01:50:33；`02:09:23` → 02:10:11。02:10:46 的座位快照为 `1号 管理(Chainer)、9号 群主(Joyer)、11号 Outlier、12号 Macaron，其余空闲`，与专注人数 4 一致。**未出现「永久不跟踪」**。窗口内没有触发熔断上限（`exhausted`/`熔断` 日志 = 0），因每次重扫都成功。 |
| **AC-P2B** 真实 adb 超时 | **窗口内通过**【已证实】/ 24h【未验证】 | 窗口内 `_init_driver` E = **0**；Appium 进程 1258755/1258763 自 00:06:34 起未重启，无 uncaughtException 退出。无法证明未来 24h 不再发生 20–60s 慢命令 → **需下一轮 24h 复核**。 |
| **AC-P3C** mismatch WARNING | **部分**【已证实】W=0；D 未取到样本 | 窗口内 `Online users count mismatch` 任意级别 = **0**（即 `[W]`=0 达标）；但窗口内也没有出现 mismatch 事件，因此「`[D]` ≥9」无法在 41 分钟内取到样本。在线名单确实在刷新：01:30:45 `4 users`、01:48:39 `5 users`。24h 的 9→0 仍需下一轮复核。 |
| **AC-REG3** chat 回声回归 | **通过**【已证实】 | 新 chat.log 31 条 / 29 去重 / 2 重复对（6.5%，基线 14.8%）；跨路径回声（release 后 ≤90s 且 dt>0）= **0**；2 次 `released: chat_backfill`（01:44:10、01:50:43）均未产生回声。run24 行为无回退。 |
| **AC-SMOKE6** 真机冒烟 | **部分**【已证实】日志层 | 12 座快照正确（`4号/5号…` 空闲、`9号 群主(Joyer)`、`11号 Outlier`、`12号 Macaron`）；在线名单读取 4→5 人；歌单可读（02:00:46 `Found 7 songs in playlist`）、`play_mode_key updated: unknown -> random`；`seat` 命令与房管邀请（01:49 `Invited Chainer as administrator`）均执行成功。**进出房与播放状态交互未在本窗口触发**，交互部分留待下一轮。 |

### 3.3 窗口内 3 条 `[W]` 与 1 条 `[E]` 的定性【已证实】

| 时间 | 级别 | 签名 | 定性 |
|---|---|---|---|
| 01:39:25 | W | `verify_focus_consistency` Rescan is not self-consistent: 5 seats occupied but focus count is 4；ledger reopened, will re-scan after 10.0s | 真实状态变化（人数 4→5 期间快照领先于 UI 计数）触发，随后自愈；单次，无重复 |
| 01:49:16 | W+E | `input_box_entry` 10s 内未找到 → `send_message` cannot find input box entry | 一次性 UI 瞬态（正处在座位/资料卡操作期间），非周期 |
| 01:49:26 | W | `close_button_1` 1.5s 内未找到 | 既有 `dismiss_admin_confirm` 路径的兜底等待，1s 后改用 `close_button` 成功收起；不是本轮新增的清障探针 |

结论：3 条 W / 1 条 E 全部为**行为触发**的单次事件，与 Logging Policy 一致，不是周期性刷屏。

### 3.4 P3 的观察项

窗口内 `Online users count mismatch` 完全未触发，说明「降级后的 `[D]`」这次没有样本；
同时无法排除它在 24h 内以 `[D]` 形式出现（这正是预期行为）。判定为**窗口内符合预期，24h 计数待下一轮**。

### 3.5 chat.log 重复细节

- dt=0 同秒对 1 对：`01:30:28` 游乐场中奖公告「52000Soul币…一鹿蹦迪」同一秒 2 行。
  属既有「同批补漏落盘」行为（run24 已判定为设计内，不按文本全局去重以免误杀合法同文本公告），非跨路径回声。
- 另 1 对重复：`进来好久了，邀请我上麦吧` 01:40:49 与 01:50:35（dt=586s），是用户真实重复请求，<600s 不计长距回读。
- >600s 远距回读：本窗口 0 对（窗口仅 41 分钟，且 run24 已记录该 out_of_scope 残余仍在机制层存在）。

## 4. 结论与残留

- **合并**：PR #580 squash 为 **`d3e8feb`**，主干 +1 提交，PR / 远端 / 本地三处 SHA 一致。
- **部署**：远端 `pull --ff-only` 至 `d3e8feb`；新服务 **PID 1276969 @ 2026-12-13 01:29:13**；
  Appium `/status` 200 `ready:true` 且进程未重启；两台 adb 设备 `device`。
- **复核结论**：P1 的三类周期性刷屏（清障失败 / `avatar_card` / 下游 P4–P7）在 41 分钟含整点窗口内**全部归零**；
  `Traceback` 0、`_init_driver` E 0；chat 回声 0、重复率 14.8% → 6.5%。修复在真机行为层【已证实】成立。

### 残留（与 PR 声明对照）

| 残留 | 是否属 PR 声明 out_of_scope / 设计内 | 说明 |
|---|---|---|
| `verify_focus_consistency` 单次 W（人数变化瞬间快照领先） | 否（本轮未声明） | 真实状态变化的单次告警，随后自愈；不构成周期刷屏。若下一轮频次升高需单独定根因。 |
| dt=0 同批同秒重复 | 是（run24 判定为设计内，保留） | 本轮 1 对，未恶化。 |
| >600s 远距回读 | 是（run24 PR 声明 out_of_scope） | 机制仍在，本窗口无样本。 |
| 远端 `appium.sh` 无进程守护 | 是（PR 明确 out_of_scope，远端运维） | 本轮未改远端文件。 |
| `send_message` 取不到输入框（1 次 E） | 否（既有路径） | 一次性瞬态，非本轮改动引入。 |

### 待 24h 复核（下一轮）

1. AC-P1B4 / AC-P1C5：24h 内两条清障/重扫签名持续为 0、人数变化仍能重开闸。
2. AC-P2B：24h `_init_driver` E = 0、Appium 无 uncaughtException。
3. AC-P3C：24h mismatch `[W]` = 0 且 `[D]` 有对应样本。
4. AC-SMOKE6：真实进出房与播放状态交互验证。

## 5. 证据与复现

- 分析脚本：`/tmp/an.py`（远端），输入 `UShareIPlay.log` + `chat.log` + 窗口起点 `12-13 01:29:12`；
  指标算法与 run24 部署报告 §4.1 同口径。
- 关键只读命令（`w1:pA`）：`ps -eo pid,lstart,args | grep -E 'run\.sh|ushareiplay'`、
  `curl -s -w 'HTTP=%{http_code}' http://127.0.0.1:4723/status`、`adb devices -l`、
  `ls -la /home/tony/github.com/forchain/logs/`。

## 6. 收尾

- 执行角色：Orca worker（`task_be84d64b3b70`，run25-cleanup），2026-12-13 CST。
- 归档：本条 docs 提交把 `docs/patrol/run25-deploy-report.md` 与同目录协调者备注
  `docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/DEPLOY-NOTES.md`
  并入 `main`（二者均为 squash 合并后产出、未随 PR 进入的产物）。
  `run25-health-report.md`、`run25-patrol-report.md`、`run25-fix-report.md` 与
  `docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/` 已在主干
  （随 #580 的 squash 提交 `d3e8feb` 进入，`git ls-files` 已核对）。
- 主干：合并 `3d66167 → d3e8feb`（+1 提交），再加本条 docs 提交（+1）；未 force push，未改写已合并历史。
- 部署后只读复核（2026-12-13 02:17–02:18 CST，仅 `herdr --machine ushare-play-103 pane run/read`，
  未 ssh / attach / focus）：
  - 远端 HEAD **`d3e8feb3`**；`git status --short` 仍为历史遗留 **` M appium.sh`**（未 reset/checkout/stash/clean）。
  - SharePlay：`bash ./run.sh` **1276939** @ 01:29:12、`uv run ushareiplay` **1276966** @ 01:29:13、
    `python …bin/ushareiplay` **1276969** @ 01:29:13（复核时 etime 45:26，仍在跑）。
  - Appium：`GET /status` → **HTTP 200**，`{"value":{"ready":true,…,"build":{"version":"2.13.1"}}}`；
    进程 1258755 / 1258763 自 00:06:34 起未重启。
  - `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`。
- 远端分支：`origin/fix/run25-patrol-regressions`（head `86dd702`，即 PR #580 head）已确认
  `state=MERGED`，按本轮收尾约定删除远端分支；`main` 未动。squash 前的 `86dd702` 仍可由
  本地 `run25-accept` 分支追溯，PR 页面亦保留 head 引用。
- 本地残留（交协调者删除，本次 worker 位于主工作区，未自行删除 worktree/分支）：
  - worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run25-fix`（`fix/run25-patrol-regressions` @ `8066dd6`）、
    `/Volumes/Data/orca/workspaces/UShareIPlay/run25-accept`（`run25-accept` @ `86dd702`）。
  - 本地分支：`fix/run25-patrol-regressions` @ `8066dd6`、`run25-accept` @ `86dd702`。
  - 未跟踪：`run25-accept` worktree 内 `evidence/pr-state-after-push.json`（01:24 采集，
    `state=OPEN`、head `86dd702`）未纳入 PR，随 worktree 清理前如需留档请先行复制；
    `.commandcode/` 按约定不提交。
- 未验证点（沿用 §3.2 / §4）：24h 窗口的 AC-P1B4、AC-P1C5、AC-P2B、AC-P3C，以及 AC-SMOKE6 的真实进出房/播放交互。
