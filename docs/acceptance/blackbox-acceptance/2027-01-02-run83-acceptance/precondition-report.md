# Precondition Check Report

- skill_id: blackbox-acceptance-gate
- workflow_id: run83-acceptance-2027-01-02
- check_ts: `2027-01-02 09:14:44 CST`
- target: `tony@192.168.8.103`（herdr machine `ushare-play-103`）
- evidence: [evidence/snapshot1.out](evidence/snapshot1.out)
- overall_status: **passed**

## Dependency Probes (Read-Only)

| # | Dependency | Probe Method | Observed Baseline | Status |
| --- | --- | --- | --- | --- |
| 1 | `herdr` 安全控制面板 | `herdr --machine ushare-play-103 pane list` | `w1:p9`（`cwd=/home/tony/github.com/forchain/UShareIPlay`, `title=tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）；禁止面板已识别排除 | passed |
| 2 | 远端 Git 仓库与部署版本 | `git rev-parse HEAD` / `origin/main` / `tag` / `status --short` | `HEAD = origin/main = 95249d44786f07ade0d07a58599c82c08a19893b`（`main`）；`git tag --points-at HEAD = ''`；仅遗留 `?? 200`, `?? 260`, `?? 300` | passed |
| 3 | SharePlay 三件套进程 | `ps -eo pid,ppid,lstart,etime,rss,args` + `/proc/<pid>` | `306912` `bash ./run.sh`（Dec 30）、`764417` `uv run ushareiplay`（Dec 31 09:32:06）、`764420` `.venv/bin/ushareiplay`（Dec 31 09:32:06，`Threads=7`, `TOTAL_FD=13`, `SOCK_FD=3`, `VmRSS=117016 kB`） | passed |
| 4 | Appium 进程与 `/status` | `ps` + `GET http://127.0.0.1:4723/status` | `3090364`/`3090374` `appium.sh`（Dec 27）、`1668915` `node appium`（Jan 2 03:26:53，`Threads=11`, `TOTAL_FD=32`, `SOCK_FD=9`, `VmRSS=261996 kB`）；HTTP `200`, `ready:true`, `version:2.13.1` | passed |
| 5 | adb 与 Tailscale 连通性 | `adb devices -l` + `tailscale status` | `emulator-5554`（`device`, `transport_id:1`）+ `goldens-galaxy-note9.tail70818.ts.net:5555`（`device`, `SM_N960F`, `transport_id:97`）；Tailscale `100.82.196.24` `active; direct` | passed |
| 6 | 最新运行态 `status.json` | 显式读取最新目录 `artifacts/20261231-093208-8badd391/status.json` | `ts=2027-01-02T09:14:43+08:00`；`soul_ui_state=InChatReady`；`anchors=["message_content","input_box_entry"]`；`ui_lock=unlocked`；`queue_size=0`；`party_id_current=party_id_target=FM15321640`；`timers_running=true` | passed |
| 7 | 日志文件访问与边界 | 显式读取 `UShareIPlay_2026-12-31_09-32-01.log` 与 `UShareIPlay.log` | 旧文件 `last_ts=2026-12-31 09:32:01`（完全在 24h 窗口外，未计入）；`UShareIPlay.log` `20,355` 行（`first_ts=2026-12-31 09:32:19`, `last_ts=2027-01-02 09:11:46`）；24h 窗口 `6,791` 行（`W=44, E=10, Traceback=0, Application stopped=0`） | passed |

## Precheck Verdict
所有前置依赖均为 `passed`，可继续执行 Acceptance Window 独立观测与 Snapshot 2 采样（需与 Snapshot 1 间隔 ≥5 分钟，即 ≥ `2027-01-02 09:19:44 CST`）。
