# UShareIPlay run78 部署报告

- **轮次**：run78（2026-12-27）
- **部署目标**：`tony@192.168.8.103`（herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`）
- **部署状态**：**部分部署（等待设备）** — PR #626 已 squash 合并、CI 全绿、自动打标 `v0.365.1`、远端已拉取并运行新代码，但**本轮部署未能完成真机可用性确认，阻塞原因：Note9 离线**（`goldens-galaxy-note9` = `offline, last seen 6h ago`；`adb devices` 仅见 WayDroid `emulator-5554`）。

---

## 1. 前置闸门与合并证据

| 检查项 | 结果 |
|---|---|
| 验收判定（`docs/patrol/run78-accept-report.md`） | **GO（`PASS-with-DEFER`）**，AC-001~AC-006 离线门禁全过，AC-008 真机 DEFER |
| PR CI（`gh pr checks 626`） | **`CI/Test (pull_request)` SUCCESS**（`6m53s`） |
| 合并方式 | `gh pr merge 626 --repo forchain/UShareIPlay --squash --delete-branch`（切 `forchain` 执行，完成后切回 `OutlierChainer`） |
| PR 号 / 标题 | [#626](https://github.com/forchain/UShareIPlay/pull/626) `fix(appium): close BoundedAppiumConnection watchdog and pool on failed reinit (#626)` |
| Squash Commit | `fc30610058a7abdb9d02d086478820aa2d60d721`（短 hash `fc306100` / `fc30610`） |
| 自动打标 Tag | **`v0.365.1`**（指向 `fc30610058a7abdb9d02d086478820aa2d60d721`） |
| `main` Push CI | **`CI` SUCCESS**（`7m1s`） |
| 合并时间 | `2026-12-27 09:32:55 +0800` |
| 远端分支删除 | 已删除 `fix/appium-reinit-watchdog-leak` |
| 关联 Issue | 无（无关联 issue 需要自动关闭） |
| 本地主工作区 | `git pull --ff-only origin main` 快进 `a4e39ca..fc30610`；未提交 `.commandcode/` 与未跟踪 `docs/patrol/run78-*.md` |

---

## 2. 远端部署过程（`ushare-play-103`）

面板复核（`herdr --machine ushare-play-103 pane list`）：
- `w1:p9`（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）：用于快照、`git fetch/pull`、`SIGTERM` 旧进程。
- `w1:pB`（`./run.sh`）：`bash ./run.sh`（PID `2173751`）在旧进程 `2173787` 收到 `SIGTERM` 退出后自动拉起新进程 `2952541`（`09:34:09`），未反复重启。
- `w1:p1`（`./appium.sh`，PID `2816179`）：预部署健康（HTTP `200`, `ready: true`, Appium `2.13.1`），**未重启、未注入**。
- `w1:p3` / `w1:p6`（`tail -f` / `sqlite_web`）：**未注入**。

远端拉取：
- `git fetch origin --tags`：`FETCH_RC=1`（仅旧历史 tag `v0.263.2`~`v0.290.1` 提示 `would clobber existing tag`，不影响目标 tag `v0.365.1`）。
- `git pull --ff-only origin main`：`PULL_RC=0`，快进 `d7ededad..fc306100`。
- 远端 HEAD：`fc306100`，`git tag --points-at fc306100` → `v0.365.1`。
- 远端原有未跟踪文件 `200`、`260`、`300` 未触碰。

优雅停止旧进程：
- `kill -TERM 2173787` → 2s 内 `2173787`（`.venv/bin/ushareiplay`）与 `2173784`（`uv run ushareiplay`）干净退出，未使用 `kill -9`。
- `2173751`（`bash ./run.sh`）自动拉起新进程 `2952538`（`uv`）→ `2952541`（`.venv/bin/ushareiplay`）于 `2026-12-27 09:34:09`。

---

## 3. 部署前后对比表（含 ≥4 分钟泄漏曲线复核）

| 指标 | 部署前 `pre` (`09:33:14`) | 部署后 `post1` (`09:34:12`) | 部署后 `post2` (`09:36:44`) | 部署后 `post3` (`09:39:27`) |
|---|---:|---:|---:|---:|
| HEAD / Tag | `d7ededad` (`v0.363.2-6`) | `fc306100` (`v0.365.1`) | `fc306100` (`v0.365.1`) | `fc306100` (`v0.365.1`) |
| `ushareiplay` PID | `2173787` | `2952541` | `2952541` | `2952541` |
| 累计启动/重试周期 | `250+` `driver.reinit` | `1` (`09:34:12`) | `3` (`09:35:42`) | `4` (`09:37:43`) |
| **`SOCK_FD`** | `6`（修复前每周期 `+1`） | **`2`** | **`2`（`0`）** | **`2`（`0`）** |
| **`TOTAL_FD`** | `16` | **`10`** | **`10`（`0`）** | **`10`（`0`）** |
| `Threads` | `269`（修复前每周期 `+1`） | `3` | `5`（`+2`） | `6`（`+1`） |
| `VmRSS` (kB) | `124,500` | `51,056` | `51,808` | `52,048` |
| Appium `/status` | `200` (`ready: true`) | `200` (`ready: true`) | `200` (`ready: true`) | `200` (`ready: true`) |
| `adb devices` | 仅 `emulator-5554` | 仅 `emulator-5554` | 仅 `emulator-5554` | 仅 `emulator-5554` |
| 最新 `artifacts/` | `20261225-232056-6568bb09` | `20261227-093412-92016a42` | `20261227-093542-5b38d41b` | `20261227-093743-8074b26f` |
| `events.jsonl` | 含 `driver.reinit.error` | `2` 行（`INFO`） | `2` 行（`INFO`） | `2` 行（`INFO`） |
| `status.json` | `Unknown` / `timers_running=false` | 未生成（卡在 `driver.init`） | 未生成（卡在 `driver.init`） | 未生成（卡在 `driver.init`） |
| `UShareIPlay.log` | `729,516` B / `8,214` 行（`03:00`） | 未轮转（同左） | 未轮转（同左） | 未轮转（同左） |
| `Application stopped` | `0` | `0` | `0` | `0` |

### 新建的 `artifacts/20261227-*` 目录（4 次失败启动重试）
1. `20261227-093412-92016a42/`（cycle 1，`retry in 30s`）
2. `20261227-093442-b24bcc2f/`（cycle 2，`retry in 60s`）
3. `20261227-093542-5b38d41b/`（cycle 3，`retry in 120s`）
4. `20261227-093743-8074b26f/`（cycle 4，`retry in 240s`）

---

## 4. 关键发现（修复已生效 + 新发现独立线程泄漏）

1. **PR #626 修复在线上已验证生效**：跨越 4 次失败启动周期（`09:34:12` → `09:39:27`，超过 5 分钟），**`SOCK_FD` 稳定为 `2 -> 2 -> 2`（增量 `0`）**，**`TOTAL_FD` 稳定为 `10 -> 10 -> 10`（增量 `0`）**。此前未修复进程 `2173787` 的 socket fd 泄漏（每周期 `+1`）已彻底止住。
2. **新发现独立泄漏（建议另开 Issue 跟进）**：在 `main()` 启动退避重试路径（Note9 离线导致 `app.start_up()` 抛 `ServiceUnavailable`）下，`Threads` 仍随每次新 `app.start()` 精确 `+1`（cycle 1→3→4：`3 -> 5 -> 6`）。
   - **定位**：`src/ushareiplay/core/observability.py:74`（`Observability._ensure_writer` 启动 daemon 线程 `observability-writer-{run_id}`，`_write_loop` 为 `while True: self._lines.get()` 且无 `stop()`/`close()`）。
   - 每次 `run_app()` 失败退出时，`AppContainer` 销毁但未停止该 `Observability` 写线程，导致每新建一个 `artifacts/20261227-*` 目录就遗留 1 个孤儿写线程（`2 个基础线程 + N 个 observability-writer`）。
   - **说明**：该问题属于独立代码路径，与 PR #626（`BoundedAppiumConnection`）无关；本部署节点仅记录报告，未擅自修改代码或另开 PR。

---

## 5. 设备不可达导致的部分部署状态与复核清单

- **当前状态**：服务 `2952541` 正常运行 `fc306100` (`v0.365.1`)，处于「等待设备」状态（`Unable to find an active device or emulator with OS 10. The following are available: emulator-5554 (13)`，`main()` 指数退避重试，当前 `retry in 240s`）。
- **未执行动作**：未切换设备端点到 `emulator-5554`，未反复重启服务，未重启健康 Appium。

### 设备恢复后复核清单
1. 确认 Note9 在线：`tailscale status | grep note9` 显示在线，且 `adb devices -l` 出现 Note9 真机（非 `emulator-5554`）。
2. 等待或触发 `run.sh` 下一轮重试建连成功后，在 `ushare-play-103` 的 `w1:p9` 核对：
   - 新 `artifacts/<run_id>/status.json` 恢复 `InChatReady`、双锚点、`timers_running: true`。
   - `UShareIPlay.log` 重新轮转且 `ERROR`/`CRITICAL` 无异常增长。
   - `events.jsonl` 无持续 `driver.reinit.error` / `recovery.failed`。
   - `grep -E 'Threads|VmRSS' /proc/<pid>/status` 与 `SOCK_FD` 在稳态下不再增长。
3. 另行排期修复 `Observability._writer` 在 `app.shutdown()` 时未停止导致的启动重试线程泄漏（`src/ushareiplay/core/observability.py:74`）。
