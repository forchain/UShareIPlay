# run80 部署报告（PR #627）

- **部署方式**：**情况 1（含产品代码改动）** — squash 合并 PR #627 → 远端 `ushare-play-103` 拉取 `main` → `kill -TERM` 重启 SharePlay worker（看门狗自动拉起）→ 3 次间隔 ≥60s 的只读复核。
- **PR**：#627 `fix(timer): warn instead of claiming resumed when timer loop is stopped`（https://github.com/forchain/UShareIPlay/pull/627）
- **合并证据**：
  - 状态：`MERGED`（`2026-12-30T01:15:24Z`），远端分支 `fix/timer-resume-honest-state` 已删除
  - Squash 单提交：`434b4f22de668e26d1569b51de6d90262cb67f8d`（`434b4f2`）
  - 远端 Tag：`v0.366.1`（`refs/tags/v0.366.1^{}` 指向 `434b4f22de668e26d1569b51de6d90262cb67f8d`；远端仓库未执行 `git fetch --tags`，故本地 `git describe` 显示 `NONE`）
  - 改动范围核对（仅含本 PR 4 个文件）：`src/ushareiplay/modules/timer/use_cases.py`、`tests/test_timer_pause.py`、`tests/test_timer_use_cases.py`、`docs/patrol/run80-fix-report.md`（4 files, +166 / -40）
  - `main` push CI：run `52652941449`（https://github.com/forchain/UShareIPlay/actions/runs/52652941449），截至报告落盘仍 `in_progress`（已运行 ~5.5m；PR #627 的 `CI/Test (pull_request)` 已于此前通过，耗时 5m56s）
  - 账号纪律：`gh` 临时切换为 `forchain` 完成 squash merge，完成后已切回 `OutlierChainer`。
  - 本地主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay` 已 fast-forward 至 `434b4f2`。
- **关联 Issue**：无。

## 部署前后快照对比

| 指标 | 部署前快照（09:15:22） | 部署后复核 1（09:18:10） | 部署后复核 2（09:19:43） | 部署后复核 3（09:21:05） |
| --- | --- | --- | --- | --- |
| 远端 HEAD | `fc306100` (`v0.365.1`) | `434b4f22` (`v0.366.1` on origin) | `434b4f22` | `434b4f22` |
| `git status --short` | `?? 200`, `?? 260`, `?? 300` | 同左（未触碰） | 同左 | 同左 |
| 看门狗 `bash ./run.sh` PID | `3092013`（Dec 27 起） | `3092013`（不变） | `3092013`（不变） | `3092013`（不变） |
| `uv run ushareiplay` PID | `234571`（08:46 起） | `246714`（09:17 起） | `246714` | `246714` |
| `python3 ... ushareiplay` PID | `234574`（08:46 起） | `246717`（09:17 起） | `246717` | `246717` |
| Appium（是否重启） | PID `92529` / HTTP 200 / `ready:true`（**未重启**） | PID `92529` / HTTP 200 / `ready:true` | PID `92529` / HTTP 200 / `ready:true` | PID `92529` / HTTP 200 / `ready:true` |
| `adb devices` | `emulator-5554` + Note9 `device` | 同左 | 同左 | 同左 |
| `room_state.json` sha256 | `71a68c27510a...12fc5` | 同左（未变） | 同左 | 同左 |
| `UShareIPlay.log` 行数 | `658` | `81` | `139` | `149` |
| `LOG_E` / `LOG_TB` / `LOG_STOP` / `LOG_LOGGER` | `1` / `0` / `0` / `2`（注：1 条为 08:52:11 座位面板按钮不在页面） | `0` / `0` / `0` / `2` | `0` / `0` / `0` / `2` | `0` / `0` / `0` / `2` |
| 当前 run 目录 | `20261230-084645-74d64c3b` | `20261230-091734-1a9446f9` | `20261230-091734-1a9446f9` | `20261230-091734-1a9446f9` |
| `events.jsonl` | `2079` 行（全 `INFO`） | `3` 行（全 `INFO`） | `79` 行（全 `INFO`） | `202` 行（全 `INFO`） |
| `soul_ui_state` / `ui_lock` / `queue_size` | `InChatReady` / `unlocked` / `0` | 启动中（暂无 `status.json`） | `InChatReady` / `unlocked` / `0` | `InChatReady` / `unlocked` / `0` |
| `party_id_current / target` | `FM15321640` / `FM15321640` | — | `FM15321640` / `FM15321640` | `FM15321640` / `FM15321640` |
| `business.timers_running` | **`true`**（见下方异常项） | — | **`true`**（见下方异常项） | **`true`**（见下方异常项） |
| `ushareiplay` `Threads / TOTAL_FD / SOCK_FD / VmRSS` | `6 / 13 / 3 / 93708 kB` | `6 / 12 / 3 / 53516 kB` | `6 / 13 / 3 / 73064 kB` | `6 / 13 / 3 / 88896 kB` |
| `uv` `Threads / TOTAL_FD / SOCK_FD / VmRSS` | `2 / 10 / 3 / 32536 kB` | `2 / 10 / 3 / 31992 kB` | `2 / 10 / 3 / 31992 kB` | `2 / 10 / 3 / 31992 kB` |
| `journalctl` segfault（09:17:28 后） | — | `NO_SEGFAULT` | `NO_SEGFAULT` | `NO_SEGFAULT` |

## AC-008 真机只读复核结论

- **PASS（含一项需人工决策的预存偏差）**：新构建 `434b4f22` 已通过看门狗自动拉起，Appium HTTP 200（未重启）、双 adb 设备在线、`InChatReady`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current==party_id_target==FM15321640`、主日志 `0 [E]` / `0 Traceback` / `0 Application stopped` / `logger 设置完成 = 2`、当前 `events.jsonl` 202 行全 `INFO`、资源稳定（`Threads=6 / TOTAL_FD=13 / SOCK_FD=3` 持平，`VmRSS=88896 kB` 低于部署前 `93708 kB` 基线）、部署后零 segfault。
- **偏差说明**：`business.timers_running` 在部署前快照与部署后复核中均为 `true`（未违反「不得发送 `/timer start`」纪律，详见下方异常项）。

## 遗留观察项

1. **worker 曾发生 native 段错误并自愈（08:46:37）**：`journalctl` 记录 `ushareiplay[3092043]` 于 `2026-12-30 08:46:37` segfault，6s 后（`08:46:43`）被 `run.sh` 看门狗自动拉起；系统未开 coredump，无 Python 栈。**部署后复核（09:17:28 ~ 09:21:05）未复现（`NO_SEGFAULT`）**。
2. **12-29 22:24 ~ 12-30 02:21 约 4 小时 Appium/传输断链**：旧 run `artifacts/20261227-180115-ae3004d8/events.jsonl` 记录 `driver.reinit.start=38 / driver.reinit.error=29 / recovery.failed=29 / driver.reinit.ok=9`；Appium node 于 ~02:16 重启后自愈，属外部 Note9/tailscale 环境断链。**部署后复核未复现**。

## 异常与未验证项

1. **重要：`business.timers_running` 为 `true` 而非 `false`**（**部署前已存在，根因已定位**）：
   - 08:46:37 段错误前（`artifacts/20261227-180115-ae3004d8/status.json`，`08:45:34`），`timers_running` 确实为 `false`。
   - 08:46:37 段错误触发看门狗自动重启（`20261230-084645-74d64c3b`）后，`src/ushareiplay/bootstrap/runtime_loop.py:313` 无条件执行 `await self.timer_manager.start()`，导致 `timers_running` 在**本次部署开始前**就已变为 `true`。
   - 本次部署重启（`20261230-091734-1a9446f9`）同样触发 `runtime_loop.py:313`，因此仍为 `true`。
   - 本节点严格遵守「不向机器人投递命令（尤其不发 `/timer start`）」原则，未发送 `/timer stop` 或 `/timer start`。**建议**：由用户决定是否向房间发 `/timer stop`，并另开 issue 评估是否持久化定时器停止态以跨重启保持。
2. **远端 `git fetch` 凭据挂起**：远端 `credential.helper=store` 在非交互脚本中挂起；本次改用 `-c credential.helper= -c credential.helper='!gh auth git-credential'` 成功拉取并 `merge --ff-only origin/main`。
3. **部署前 `LOG_E=1`**：旧 worker 日志第 349 行 `12-30 08:52:11 [E]expand_and_find_desks:435 - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位`。新 worker 部署后 3 次采样均为 `LOG_E=0`。
4. **未验证项**：
   - `main` push CI run `52652941449` 截至报告落盘仍 `in_progress`，需后续收尾节点确认终态。
   - 未在真机上执行 `stop() → resume()` 行为测试（AC-001~003 已在验收节点通过独立探针验证）。

## 部署命令清单

1. `gh auth switch -h github.com -u forchain && gh pr merge 627 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(timer): warn instead of claiming resumed when timer loop is stopped (#627)" && gh auth switch -h github.com -u OutlierChainer`
2. `git -C /Volumes/Data/github.com/forchain/UShareIPlay pull --ff-only origin main`
3. 远端 `w1:p9`：base64 上传并执行 `/tmp/run80_deploy_snap.sh`（部署前快照）。
4. 远端 `w1:pA`：`GIT_TERMINAL_PROMPT=0 timeout 15 git -C /home/tony/github.com/forchain/UShareIPlay -c credential.helper= -c credential.helper='!gh auth git-credential' fetch origin main` + `merge --ff-only origin/main`。
5. 远端 `w1:pA`：base64 上传并执行 `/tmp/run80_deploy_stop.sh`（对 `234574`/`234571` 发 `kill -TERM`，未动看门狗 `3092013`；6s 后看门狗自动拉起 `246714`/`246717`）。
6. 远端 `w1:pA`：base64 上传并执行 `/tmp/run80_deploy_verify.sh 1 / 2 / 3`（间隔 ≥60s 只读复核）。
