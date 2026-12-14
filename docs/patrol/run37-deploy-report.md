# run37 部署报告（squash 合并 + 远端 herdr 面板部署 + 部署后复核）

- 任务：`task_74c195b59b22`（dispatch `ctx_4196e3cab6d5`）；轮次：run37 修复（#592 / PR #593）。
- 顺序：**门禁 → squash 合并 → 远端部署 → 部署后复核**。
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`；全部经 `herdr --machine ushare-play-103 pane list/run/read`，**未 ssh / scp / rsync、未 `session attach`、未 `pane focus`、未 `server stop`、未改远端仓库文件（`appium.sh` 原样）、未 reset/checkout/stash/clean**。

---

## 1. 合并前门禁

| 项 | 证据 | 结果 |
|---|---|---|
| 验收总判定 | `docs/patrol/run37-accept-report.md`（PR 分支 commit `59cb866`）：**passed（passed-with-deferred，不阻断合并）**，pass 15 / fail 0 / deferred 1（仅 AC-E2E 需部署后真机补验） | 放行（不阻断合并） |
| PR head 包含于分支 | `git branch -r --contains 59cb866` → `origin/fix/snapshot-overlap-physical-row-identity`；PR `headRefOid=59cb8661b7e4c62fce4cd17088c9b06ff2caa447` | 一致 ✔ |
| PR CI | `gh pr checks 593` → 先前 `Test pass 6m16s`（代码 head `2b5b7fd`）；docs-only 提交 `59cb866` 的 CI `Test` 完成后 `pass 6m16s`（run 49402325252） | SUCCESS ✔ |
| PR 可合并 | `mergeable: MERGEABLE` / `mergeStateStatus: CLEAN` / `state: OPEN`；base `07867f46b7136d12bcb6e0311368ac08a9cab269` | ✔ |

---

## 2. squash 合并

| 项 | 值 |
|---|---|
| PR | `#593` — https://github.com/forchain/UShareIPlay/pull/593 |
| base | `main` @ `07867f46b7136d12bcb6e0311368ac08a9cab269` |
| head | `fix/snapshot-overlap-physical-row-identity` @ `59cb8661b7e4c62fce4cd17088c9b06ff2caa447` |
| PR 提交数 | **3 个提交（`834a966` 修复、`2b5b7fd` 修复报告、`59cb866` 验收报告）挤成 1 个 squash 提交** |
| squash SHA | `e7017793a72758ec1bcdd7b8623ae457367f122e`（`e701779`） |
| mergedAt | `2026-12-14T22:00:58Z` |
| PR 状态 | `MERGED` |
| issue #592 | `CLOSED`，`closedAt` `2026-12-14T22:00:59Z`（PR 正文首行 `Closes #592` 自动关闭）✔ |
| 提交数核对 | `git rev-list --count 07867f4..origin/main` = **1** ✔ |

### 账号切换记录

1. 合并前：`gh auth switch -h github.com -u forchain` → `gh api user --jq .login` = `forchain`。
2. `gh pr merge 593 --squash` 成功（未加 `--delete-branch`，远端分支保留，符合「禁止删远端分支」）。
3. 合并后立刻切回：`gh auth switch -h github.com -u OutlierChainer` → `gh api user --jq .login` = `OutlierChainer` ✔。

### 三处 SHA 一致性

- PR merge commit：`gh pr view 593 --json mergeCommit` = `e7017793a72758ec1bcdd7b8623ae457367f122e`
- 远端 `origin/main`：`git fetch origin && git rev-parse origin/main` = `e7017793a72758ec1bcdd7b8623ae457367f122e`
- 本地 `main`：`git pull --ff-only origin main` 成功 fast-forward `07867f4..e701779` → `git log --oneline -1` = `e701779 fix(scroll): 快照重叠按物理行身份消歧，避免文本兜底误删真实新行 (#592) (#593)`
- **三处一致 ✔**；`git log --oneline -3 origin/main` 显示 main 只新增 1 个提交（历史：`07867f4` / `f915211` / `b86fb0e`）。

---

## 3. 远端部署（herdr 面板 `ushare-play-103`）

面板快照（`herdr --machine ushare-play-103 pane list`）：

| 面板 | cwd | 标题 | 角色 |
|---|---|---|---|
| `w1:p1` | `.../UShareIPlay` | `./appium.sh` | Appium 面板 |
| `w1:pB` | `.../UShareIPlay` | `cd /home/tony/github.com/forchain/UShareIPlay && ./run.sh` | 服务面板 |
| `w1:p9` | `.../UShareIPlay` | `tony@ubuntu-24:~/github.com/forchain/UShareIPlay` | 仓库 shell（部署脚本执行处） |
| `w1:p5` / `w1:pC` | `.../forchain/logs` | shell | logs 目录 shell |
| `w1:p3` | `.../UShareIPlay` | `tail -f ../logs/chat.log` | 日志尾随 |
| `w1:p6` | `.../UShareIPlay` | `sqlite_web ...` | DB 面板 |
| `w1:pA` | `.../UShareIPlay` | shell | 仓库 shell（未使用） |

### 3.1 部署前快照（`w1:p9`，2026-12-15 06:01:34 CST）

- `PRE_HEAD=b86fb0ebd9edf0bbbe267bb056d6c79e96c57a4c`
- `git status --short`：`M appium.sh` / `?? 200` / `?? 260` / `?? 300`（历史遗留，原样保留）
- 旧 SharePlay 三件套：
  - `1943209`（`bash ./run.sh`，12-15 03:57:02）
  - `1943235`（`uv run ushareiplay`，12-15 03:57:02）
  - `1943238`（`.venv/bin/ushareiplay`，12-15 03:57:03）
- Appium：`1871612`（`/bin/bash ./appium.sh`）/ `1871615`（`node /usr/local/bin/appium`，12-14 22:35:47）
- Appium `/status`：`HTTP=200`，`{"value":{"ready":true,...,"version":"2.13.1"}}`
- `adb devices -l`：`emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device`
- 旧日志末行：`12-15 06:00:56 [I]send_playing_message:123 - Hidden "Stay Gold - 广桥真纪子..."`（mtime 06:00）

### 3.2 拉代码（`w1:p9`，06:01:5x）

- `git fetch origin` + `git merge --ff-only origin/main`：`07867f4..e701779` fast-forward（30 files changed, 2100 insertions(+), 66 deletions(-)；包含 run36 归档 docs 提交 `07867f4` + 本次 squash `e701779`）
- `POST_HEAD=e7017793a72758ec1bcdd7b8623ae457367f122e` == squash SHA ✔
- `git status --short` 仍为 `M appium.sh` / `?? 200` / `?? 260` / `?? 300`（原样保留）

### 3.3 停止旧 SharePlay（`w1:p9`，06:02:04 CST）

- `kill -TERM 1943238 1943235 1943209`（按预案用 SIGTERM，未用 `kill -9`）
- 输出：`STOPPED after 1s`，`ps` 复查 `run.sh / ushareiplay` 无残留（未出现 run35 O17 的 `threading._shutdown` 卡死）
- 日志轮转：旧日志归档为 `UShareIPlay_2026-12-15_06-02-04.log`（50867 B）

### 3.4 启动新构建（`w1:pB`，06:02:14 CST）

- `w1:pB` 执行 `cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（`pane run` 下发，未注入普通文本）
- 启动输出：`[run.sh] Appium 服务健康 ...` / `检测到 config.local.yaml 中覆盖了元素定义...`（既有 WARNING）/ QQ Music 启动 / 切回 Soul
- 新三件套：

| | 旧 | 新 |
|---|---|---|
| `bash ./run.sh` | 1943209（12-15 03:57:02） | **1973528**（12-15 06:02:14） |
| `uv run ushareiplay` | 1943235（12-15 03:57:02） | **1973557**（12-15 06:02:14） |
| `.venv/bin/ushareiplay` | 1943238（12-15 03:57:03） | **1973560**（12-15 06:02:14） |

- 启动日志（06:02:28）：加载 4 个关键字、定时器管理器初始化完成、`Room verified at startup: FM18633292`、`开始主监控循环...`

### 3.5 Appium（未重启）

- 进程 `1871612` / `1871615`（起 12-14 22:35:47）**保持不变**，未重启（`/status` 200 + `ready:true`，健康；adb 正常，无需执行 `./appium.sh`）。

---

## 4. 部署后复核证据

| 项 | 证据 | 结果 |
|---|---|---|
| **远端 HEAD** | `git rev-parse HEAD` = `e7017793a72758ec1bcdd7b8623ae457367f122e`（06:02:52 / 06:03:25 两次确认） | == squash SHA ✔ |
| **Appium /status** | `HTTP=200`，`{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}`；PID `1871612` / `1871615`，起 12-14 22:35:47 | ready:true ✔ |
| **adb 两台设备** | `emulator-5554 device`、`goldens-galaxy-note9.tail70818.ts.net:5555 device` | 均 `device` ✔ |
| **SharePlay 新进程** | `1973528`（06:02:14）、`1973557`（06:02:14）、`1973560`（06:02:14），对比旧 `1943209`/`1943235`/`1943238`（03:57:02–03） | 已换新构建 ✔ |
| **主日志推进** | 新 `logs/UShareIPlay.log`：06:02:43（6084 B，首行 06:02:28）→ 06:03:10（6382 B）→ 06:03:24（7634 B，末行 `12-15 06:03:24 [D]wait_for_element_clickable...`）→ 06:03:35（108 行，mtime 06:03:35）；读取时间 06:03:25/06:03:37，时差 < 10s（远小于 455s 空闲上限） | 持续推进 ✔ |
| **新日志 `[W]`/`[E]`/`Traceback`** | 新 `UShareIPlay.log` 全文件 `W=0 E=0 TB=0`（06:02:52、06:03:12、06:03:24 三次确认） | 0 ✔ |
| **远端历史遗留** | `git status --short` = `M appium.sh` / `?? 200` / `?? 260` / `?? 300`（原样保留） | ✔ |
| **Appium 是否重启** | 否（健康，进程 PID 与启动时间不变） | — |

---

## 5. AC-E2E 补验（部署后只读核对）

- 新构建观察窗口：`2026-12-15 06:02:28`（启动）至 `06:03:37`，新日志 108 行。
- 只读检索 `dispatch_intake.*heat|handle_gift_receive|chat_backfill|GIFT_RECEIVE|补漏`：**命中 0 条**。
- 结论：窗口内无新礼物 / 补漏事件，无法观测同批 `+N heat` 是否重复或 `cumulative_heat` 增量；**AC-E2E 补验顺延**（未向房间发消息，未投递命令）。后续在有真实礼物事件的 `chat_backfill` 会话窗口内按验收报告 §4 方案复核。

---

## 6. 远端执行的命令清单（经 `herdr pane run` + base64 脚本文本上传）

- `w1:p9`：
  - `echo <b64> | base64 -d > /tmp/run37_deploy_snap.sh && bash /tmp/run37_deploy_snap.sh > /tmp/run37_deploy_snap.out 2>&1`（部署前快照）
  - `... > /tmp/run37_deploy_pull.sh && bash ... > /tmp/run37_deploy_pull.out 2>&1`（`git fetch origin` + `git merge --ff-only origin/main`）
  - `... > /tmp/run37_deploy_stop.sh && bash ... > /tmp/run37_deploy_stop.out 2>&1 &`（`kill -TERM 1943238 1943235 1943209` + 等待退出）
  - `... > /tmp/run37_deploy_post.sh && bash ... > /tmp/run37_deploy_post.out 2>&1`（部署后进程 / Appium / adb / 日志复核）
  - `... > /tmp/run37_deploy_progress.sh && bash ...` / `... > /tmp/run37_deploy_final.sh && bash ...` / `... > /tmp/run37_deploy_e2e.sh && bash ...`（日志推进、启动标记、AC-E2E 只读检索）
  - 多次 `cat /tmp/run37_deploy_*.out`
- `w1:pB`：`cd /home/tony/github.com/forchain/UShareIPlay && bash ./run.sh`（启动新构建）
- 未对 `w1:p1`（Appium 面板）下发任何命令；未修改远端 `appium.sh`；未使用 `;` 拼接命令（全部脚本上传 + bash 执行）。

---

## 7. 未验证项与残留

1. **AC-E2E 真机端到端**：窗口内无礼物 / 补漏事件，无法观测，顺延（见 §5）；不阻断部署。
2. **远端分支保留**：按任务要求未删远端 `fix/snapshot-overlap-physical-row-identity`（`--delete-branch` 未加）。
3. **本地主工作区**：已 fast-forward 到 `e701779`；仍有未跟踪 `docs/patrol/run37-health-report.md`、`docs/patrol/run37-patrol-report.md`、本报告（未提交，留给收尾阶段归档）与历史 `.commandcode/`。
4. **`config.local.yaml` 元素覆盖 WARNING**（`soul.elements` / `soul.risk_elements` / `qq_music.elements`）：远端既有配置，按策略仅 WARNING，未处理。
5. **`Ctrl+C` 卡 `threading._shutdown`（O17）**：本轮直接使用 `kill -TERM`，未触发/未复现；既有观察项未修。

---

## 8. 是否需要回滚

**不需要回滚**。部署后服务健康（远端 HEAD 与 squash SHA 一致、Appium `/status` 200/ready、adb 双设备 `device`、新三件套 06:02:14 启动、主日志持续推进、0 W/E/Traceback）。若后续出现异常，回滚方式：`git revert e7017793a72758ec1bcdd7b8623ae457367f122e` 推 main 后在 `w1:p9` ff 拉取并重启 `w1:pB` `bash ./run.sh`。
