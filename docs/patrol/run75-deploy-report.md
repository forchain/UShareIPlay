# UShareIPlay run75 部署报告（PR #624：`9922aa04` / `v0.363.2`）

- **Run / 轮次**：`run_5da30fde05a1` / run75（2026-12-24）
- **Task / Dispatch**：`task_e9ad1ececbfe` / `ctx_0dd99baae956`
- **验收前置闸门**：**PASS-with-DEFER / GO**（见 [`docs/patrol/run75-accept-report.md`](./run75-accept-report.md)）
- **合并模式**：GitHub squash merge（PR #624 的 2 个提交 `374fe98` + `98991c9` 压成 1 个提交）
- **部署策略**：**情况 1（正常流程）** — PR #624 含产品代码改动（`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py`、`src/ushareiplay/bootstrap/container.py`），执行 squash 合并 → 远端 `git pull --ff-only` → 优雅停止旧 SharePlay（`SIGTERM`）→ 启动新 SharePlay → 部署后快照 1/2/3。

---

## 1. 合并与 Tag 证据

| 项目 | 值 |
|---|---|
| PR 号 | [#624](https://github.com/forchain/UShareIPlay/pull/624) |
| PR 状态 | `MERGED`（`2026-12-24T01:49:47Z`） |
| Squash 提交 Hash | `9922aa04d304d91ffe9bbe13a410ef649d21fb63` |
| Squash 标题 | `fix(appium): 连续重连失败指数退避与重复诊断日志去重 (#624)` |
| 远端分支清理 | `fix/appium-reinit-backoff-log-dedup` 已通过 `--delete-branch` 删除 |
| Tag | `v0.363.2`（CI 自动打标，远端 `git fetch origin --tags` 拉取确认；旧 `3081bc5a` 的 `v0.362.1` 也已同步） |
| 关联 Issue | 无（本轮巡检预查 issue 清单为空，PR 正文无 `Closes #N`） |
| 账号纪律 | 已 `gh auth switch -u forchain` 执行合并，完成后已切回 `OutlierChainer` |
| 本地主工作区 | `/Volumes/Data/github.com/forchain/UShareIPlay` 已 `git pull --ff-only` 至 `9922aa0` |

---

## 2. 部署前后快照对比表

| 指标 | 部署前 (`pre`, `09:50:31`) | 快照 1 (`post1`, `09:52:46`) | 快照 2 (`post2`, `09:54:09`) | 快照 3 (`post3`, `09:55:31`) |
|---|---|---|---|---|
| 远端 HEAD | `3081bc5a` | `9922aa04` | `9922aa04` | `9922aa04` |
| Tag | （未拉取） | `v0.363.2` | `v0.363.2` | `v0.363.2` |
| `git status --short` | `?? 200/260/300` | `?? 200/260/300` | `?? 200/260/300` | `?? 200/260/300` |
| SharePlay PIDs | `1114429 / 1114463 / 1114466`（Dec 23 21:28） | `1367865 / 1367897 / 1367900`（09:51:53） | 同左（uptime `02:14`） | 同左（uptime `03:36`） |
| Appium PIDs | `1354236 / 1354252 / 1354254`（09:17:49） | **未重启**（新 uiautomator2 `1367973`） | **未重启** | **未重启** |
| Appium `/status` | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` | `HTTP=200`, `ready: true`, `2.13.1` |
| adb devices | `emulator-5554` + Note9 (`transport_id:62`) | 同左 | 同左 | 同左 |
| 看门狗进程 | 仅内核 `[watchdogd]`（PID 66） | 同左 | 同左 | 同左 |
| `UShareIPlay.log` | `8,476` 行 / `669,242` B | `84` 行 / `6,384` B（重启轮转） | `155` 行 / `12,826` B | `155` 行 / `12,826` B |
| 主日志 W / E / TB | `72 / 516 / 2` | `0 / 0 / 0` | `0 / 0 / 0` | `0 / 0 / 0` |
| `Application stopped` | `0` | `0` | `0` | `0` |
| `logger 设置完成` | `2` | `2` | `2` | `2` |
| 周期性 `_init_driver` ERROR | `510`（历史停机窗） | `0` | `0` | `0` |
| `chat.log` | `259` 行 / `18,954` B | `259` 行 / `18,954` B | `11` 行 / `814` B（轮转） | `11` 行 / `814` B |
| 最新 Run 目录 | `20261223-212900-1f3d8d2d` | `20261224-095157-07728797` | `20261224-095157-07728797` | `20261224-095157-07728797` |
| `status.json` | `InChatReady`, 双锚点, `unlocked`, `queue_size: 0`, `FM15321640` | `MISSING`（座位扫描中） | `InChatReady`, 双锚点, `unlocked`, `queue_size: 0`, `FM15321640`, `timers_running: true` | 同左（`ts: 09:55:31+08:00`） |
| `events.jsonl` | `50,380`（INFO `48,350`, E `1,020`, W `1,010`） | `3`（INFO `3`） | `70`（INFO `70`） | `223`（INFO `223`，非 INFO **`0`**） |
| `room_state.json` sha256 | `71a68c27...65212fc5` | 未变 | 未变 | 未变 |

---

## 3. 异常与未验证项

- **Appium 处置说明**：预部署快照时 Appium 已恢复健康（`HTTP=200`, `ready: true`, `2.13.1`），且 Note9 处于 `device`（`transport_id:62`），按部署约束**未重启 Appium**。
- **主日志 `git fetch origin --tags` 提示**：远端仓库存在 7 个历史本地 tag（`v0.263.2`, `v0.278.1`, `v0.280.1`, `v0.282.1`, `v0.286.1`, `v0.287.1`, `v0.290.1`）提示 `would clobber existing tag`，不影响 `v0.362.1` / `v0.363.2` 拉取与 `git pull --ff-only`（`PULL_RC=0`）。
- **未验证项（与验收一致）**：PR #624 的指数退避（封顶 120s）与失败签名去重/汇总 `INFO` 日志仅在离线单测与模拟中验证；部署后 3 分半钟内 Appium 全程健康，未在真机人为制造长停机演练。

---

## 4. 部署命令清单

1. `gh auth switch -h github.com -u forchain`
2. `gh pr merge 624 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(appium): 连续重连失败指数退避与重复诊断日志去重 (#624)"`
3. `gh auth switch -h github.com -u OutlierChainer`
4. `git -C /Volumes/Data/github.com/forchain/UShareIPlay pull --ff-only origin main`
5. 远端 `w1:p9`（base64 上传）：`/tmp/run75_deploy_snap.sh pre` → `/tmp/run75_deploy_snap_pre.out`
6. 远端 `w1:p9`（base64 上传）：`/tmp/run75_deploy_pull.sh` → `/tmp/run75_deploy_pull.out`（`PULL_RC=0`）
7. 远端 `w1:p9`（base64 上传）：`/tmp/run75_deploy_stop.sh` → `/tmp/run75_deploy_stop.out`（`SIGTERM`，2 秒内退出）
8. 远端 `w1:pB`：`bash ./run.sh`
9. 远端 `w1:p9`：`/tmp/run75_deploy_snap.sh post1` / `post2` / `post3`
