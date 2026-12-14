# run35 部署报告（#587 `:next` 先发受理确认再执行阻塞入队）

- run id：`run_58dbbe2e1202`；阶段：`run35 部署`；worktree：`run35-fix`（本 worker）。
- 任务：squash 合并 PR #588 → 推 main → 远端 herdr 面板部署 → 部署后验证。
- 部署时间：2026-12-14 21:03–21:07（远端时钟）。
- 门禁：验收报告 `run35-accept-report.md` 总判定 **passed**（AC pass 8 / fail 0 / deferred 3），不阻断合并；PR CI「Test」SUCCESS；PR 正文含 `Closes #587`。

---

## 1. squash 合并

| 项 | 值 |
|---|---|
| PR | **#588** — https://github.com/forchain/UShareIPlay/pull/588 |
| 合并前 base | `9e2b4d15b6653a1659070ca5d182781b4e1ab1c8` |
| 合并前 head | `f0016c1b19f6ec7eec03d7b37015f508207b2b74` |
| 合并方式 | **squash**（`gh pr merge --squash --delete-branch`），main 上**只新增 1 个提交** |
| 合并提交 SHA | `74d0c44873d15716ee1a1953bcdd1c63a2803f88` |
| mergedAt | `2026-12-14T13:03:21Z` |
| 提交标题 | `fix(command): 命令确认消息先于命令执行立即回复 (#587)` |

**main 只有一个新提交**（`git log --oneline -3 origin/main`）：

```
74d0c44 fix(command): 命令确认消息先于命令执行立即回复 (#587)
9e2b4d1 docs: 归档 run34 巡检的健康、复核与验收报告
db7103c docs: 归档 #583 收尾清理报告
```

**改动面（`9e2b4d1..74d0c44`，恰 8 文件，+764/−1，不含 `.commandcode/`）**：

```
docs/patrol/run35-fix-report.md               | 177 ++++++++++++++
docs/patrol/run35-health-report.md            | 142 ++++++++++++
docs/patrol/run35-patrol-report.md            | 317 ++++++++++++++++++++++++++
src/ushareiplay/adapters/inbound/chat/next.py |  12 +
tests/test_next_command_acknowledgement.py    | 105 +++++++++
tests/test_next_queue.py                      |   3 +
tests/test_playback_muting_integration.py     |   8 +-
tests/test_timer_batch_guard.py               |   1 +
8 files changed, 764 insertions(+), 1 deletion(-)
```

**SHA 一致性**：`git ls-remote origin main` == `74d0c44873d15716ee1a1953bcdd1c63a2803f88` == `gh pr view 588 --json mergeCommit.oid`。✔

### gh 账号

- 合并前：`OutlierChainer`（active）。
- 合并时：临时 `gh auth switch -h github.com -u forchain`（PR 分支/仓库属 `forchain`）。
- 合并后：**立即切回** `gh auth switch -h github.com -u OutlierChainer`，`gh api user --jq .login` 复核 = **`OutlierChainer`**。✔

### issue #587

合并后**自动关闭**：`state=CLOSED`，`closedAt=2026-12-14T13:03:22Z`，https://github.com/forchain/UShareIPlay/issues/587 。无需手动关闭。✔

### 本地主工作区同步（不提交，留给收尾阶段）

- 删除主工作区两个与 squash 提交同名的未跟踪副本 `docs/patrol/run35-{health,patrol}-report.md`（删除前 `diff` 确认与提交内容**逐字节一致**）。
- `git pull --ff-only origin main`：`9e2b4d1` → **`74d0c44`**；`git status` 仅剩未跟踪 `.commandcode/`（历史遗留，不触碰、不提交）。

---

## 2. 远端部署（herdr 面板 `ushare-play-103`）

未使用 `ssh` / `attach` / `focus` / `server stop`；全部经 `herdr pane run/read/send-keys`。

### 2.1 拉取新代码（面板 `w1:p9`）

```
PRE_HEAD=540da8465295e50b99914aea4e28c86e4f79b634
git fetch origin  → 9e2b4d15..74d0c448
git merge --ff-only origin/main
Updating 540da846..74d0c448
Fast-forward  13 files changed, 2041 insertions(+), 1 deletion(-)
POST_HEAD=74d0c44873d15716ee1a1953bcdd1c63a2803f88
```

- `--ff-only` 成功，历史遗留改动保留：`git status --short` = `M appium.sh` / `?? 260` / `?? 300`（未清理、未提交、未 reset）。
- 远端 `HEAD` == squash SHA `74d0c44873d15716ee1a1953bcdd1c63a2803f88`。✔
- 说明：远端此前落后 3 个提交（`540da846` → `9e2b4d1` 的 run34 归档 + 本轮 `74d0c44`），一次性 fast-forward 带入，属正常演进。

### 2.2 重启 SharePlay 服务（面板 `w1:pB`）

| | 旧三件套 | 新三件套 |
|---|---|---|
| `bash ./run.sh` | 1788036（起 16:34:58） | **1846645**（起 21:05:00） |
| `uv run ushareiplay` | 1788058（起 16:34:58） | **1846668**（起 21:05:01） |
| `.venv/bin/ushareiplay`（python） | 1788063（起 16:34:58） | **1846671**（起 21:05:01） |

过程：

1. `pane send-keys w1:pB ctrl+c` → 打印 `KeyboardInterrupt` Traceback，但 python 进程**未退出**（复现 run34 O17：卡在 `threading._shutdown`）。
2. 按预案**不用 `kill -9`**：`kill -TERM 1788063 1788058 1788036` → 三件套全部退出（`PIDS_CHECK3` 为空，`[1] 1788036 terminated ./run.sh`）。
3. `w1:pB` 执行 `./run.sh`，`START_AT_2026-12-14 21:05:01`；`[run.sh] Appium 服务健康`、前置检查完成、`config.local.yaml` 覆盖告警（预期）。
4. 初始化完成：21:05:17 加载 33 个定时器 / 4 个关键字；21:05:18 `Room verified at startup: FM15321640`，`开始主监控循环`；21:05:21 起处理事件。

### 2.3 Appium（未重启）

- Appium PIDs **1788015 / 1788018**（起 16:34:54/55）**保持不变**，未重启（避免打断在途会话）。✔
- adb 正常，无需重启 Appium。

---

## 3. 部署后验证证据

| 项 | 证据 |
|---|---|
| **Appium /status** | `curl http://127.0.0.1:4723/status` → `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`（`ready:true`，HTTP 200）✔ |
| **adb** | `emulator-5554  device`、`goldens-galaxy-note9.tail70818.ts.net:5555  device` —— 两台均 `device` ✔ |
| **服务进程** | 新三件套 1846645 / 1846668 / 1846671 在 `ps` 可见，起于 21:05:00–01 ✔ |
| **主日志心跳** | `logs/UShareIPlay.log` 部署后连续活跃：`21:05:21` → `21:05:53` → `21:06:34` → `21:06:39`（持续出新行；示例末行 `12-14 21:06:39 [I]inspect_occupant:384 - Inspecting occupant on seat 6 (right side)`）✔ |
| **无新错误** | `grep -cE '\[E\]\|Traceback' logs/UShareIPlay.log` = **0**（部署后新日志零错误）✔ |
| **代码版本** | 远端 `git rev-parse HEAD` = `74d0c44873d15716ee1a1953bcdd1c63a2803f88` == squash SHA ✔ |
| **新代码加载** | 新进程起于 21:05:01（ff-merge 之后），HEAD 已为 squash 提交，故已加载本轮 `next.py` 改动 ✔ |

### 新行为冒烟（只读，未打扰房间）

按任务约束**未**在真实房间投递 `下一首`（会真改歌单），也未用 `:` 公屏前缀。用只读证据替代：远端 HEAD == squash SHA + 新进程启动时间 + 启动阶段零错误。真机 #587 端到端时延仍为验收报告的 **deferred** 项，已在验收报告 §5 给出补验路径（部署后用静默前缀 `/next <歌名>` 观测「确认」早于 `play_next` 返回）。

### 关于 `chat.log`

`logs/chat.log` 是 chat logger（INFO，仅记录真实房间聊天消息），自 21:03:49 后房间无新聊天消息故未增长；**应用主日志 `logs/UShareIPlay.log` 才是活跃心跳证据**，已确认部署后持续出行为。二者均为正常现象，非异常。

---

## 4. 未完成 / 降级项

1. **真机 #587 端到端时延**：按约束未在真实房间投递命令，仍为 **deferred**；需后续在房间用静默 `/next` 补验「确认 → 执行」实际时延。
2. **`Ctrl+C` 卡在 `threading._shutdown`（run34 O17）**：本轮再次复现，`kill -TERM` 兜底成功。属既有观察项，本轮未修（不在 #587 范围）。
3. 远端工作区历史遗留 `M appium.sh` / `?? 260` / `?? 300` 按要求原样保留。
