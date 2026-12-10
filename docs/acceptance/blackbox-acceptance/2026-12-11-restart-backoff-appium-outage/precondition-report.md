# 前置检查报告 —— 重启自愈验收

- workflow_id: blackbox-2026-12-11-restart-backoff-appium-outage
- contract: [acceptance-contract.md](acceptance-contract.md)
- 探测时间：2026-12-11 00:53 ~ 00:57 +08:00
- 探测方式：全部只读（远端 git HEAD / 进程表 / 日志目录 / Appium HTTP 接口）
- 结论：**7/7 passed**，contract 的 `precheck_status` = `passed`

## 资源与前置

| ID | 资源 | 探测命令 | 观测值 | 判定 | 时间 |
|---|---|---|---|---|---|
| RES-001 | 被测构建 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` | `f8782f81 (HEAD -> fix/restart-backoff-appium-outage, origin/fix/restart-backoff-appium-outage) fix(restart): retry with backoff when Appium is unreachable` | passed | 00:56 |
| RES-002 | 服务进程 | `herdr --machine ushare-play-103 pane process-info --pane w1:pB` | `bash ./run.sh` / `uv run ushareiplay` / `.venv/bin/ushareiplay` 均在运行 | passed | 00:53 |
| RES-003 | 命令投递口 | `ls -ld ~/github.com/forchain/UShareIPlay/.agent/commands` | 目录存在（12-11 00:53 写入） | passed | 00:56 |
| RES-004 | 服务日志 | `tail -2 ~/github.com/forchain/logs/UShareIPlay.log` | `12-11 00:56:xx [I]...` 服务在写；`grep -c '\[E\]'` = **0**，`grep -c '\[W\]'` = 0 | passed | 00:56 |
| RES-005 | 旧构建的停机证据 | `tail -2 ~/.../logs/UShareIPlay_2026-12-10_23-01-43.log` 与 `head -2 ~/.../logs/UShareIPlay_2026-12-11_00-53-50.log` | 前者末行 `12-10 23:01:43 [I]stop:401 - Application stopped`；后者首行 `12-10 23:52:07 [D]__init__:24 - ...` | passed | 00:57 |
| RES-006 | Appium 服务 | `curl -s http://127.0.0.1:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed | 00:56 |
| RES-007 | Appium 会话（界面只读面） | `curl -s http://127.0.0.1:4723/sessions` | 会话 `f69f5a9a-801c-4a93-85a2-7ec417eb1fe2`，真机 `10.147.18.245:5555`，`cn.soulapp.android` | passed | 00:56 |

## 补充观测

- 候选版本启动自检通过：`12-11 00:55:28 [I]verify_current_room:1089 - Room verified at startup: FM16319751`。
- ADB 设备双在线：`emulator-5554`（WayDroid）与 `goldens-galaxy-note9.tail70818.ts.net:5555`（真机 SM_N960F）。
- 远端工作区有一处**未提交的本地改动**：`appium.sh`（`adb connect goldens-galaxy-note9.tail70818.ts.net:5555`，
  机器专属地址，不应并入共享仓库）。切分支前后该改动都在，未被覆盖 —— 与验收无关，记录在案。
- 房间 owner 配置：`config.yaml` 与 `config.local.yaml` 都是 `room_owner: "Joyer"`。
- 旧构建那一轮停机在面板 stdout 里的 10 次重试原文已被本轮巡检采集存档（见合同的「背景」一节）；
  服务日志那一侧留有可复核的落盘证据（RES-005）。

## 资源短缺与阻塞告警

无。全部必需依赖均已通过只读探测。

## 判定

`precheck_status: passed` —— 合同可以进入执行阶段。
