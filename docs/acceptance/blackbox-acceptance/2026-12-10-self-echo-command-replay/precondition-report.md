# 前置检查报告 —— 自回声验收

- workflow_id: blackbox-2026-12-10-self-echo-command-replay
- contract: [acceptance-contract.md](acceptance-contract.md)
- 探测时间：2026-12-10 20:26 ~ 20:29 +08:00
- 探测方式：全部只读（远端 git HEAD / 进程表 / 日志目录 / Appium HTTP 接口）
- 结论：**7/7 passed**，contract 的 `precheck_status` = `passed`

## 资源与前置

| ID | 资源 | 探测命令 | 观测值 | 判定 | 时间 |
|---|---|---|---|---|---|
| RES-001 | 被测构建 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` | `af5c98da (HEAD -> acceptance/self-echo-command-replay, origin/fix/self-echo-command-replay) fix(chat): ignore the bot's own room messages so it stops replaying itself` | passed | 20:27 |
| RES-002 | 服务进程 | `pgrep -af '[u]shareiplay'` | `434159 uv run ushareiplay` / `434162 .../bin/ushareiplay` | passed | 20:27 |
| RES-003 | 命令投递口 | `ls -ld .agent/commands` | `drwxrwxr-x 2 tony tony 4096 Dec 10 19:05 .agent/commands` | passed | 20:27 |
| RES-004 | 服务日志 | `tail -2 ~/github.com/forchain/logs/UShareIPlay.log` | `12-10 20:25:56 [D]acquire:95 - [ui_lock] acquired: seat_expansion` / `12-10 20:26:13 [I]expand:273 - Expanded seat panel`（服务在写） | passed | 20:27 |
| RES-005 | 聊天日志 | `ls -la --time-style=+%m-%d_%H:%M ~/github.com/forchain/logs/chat.log` | `-rw-rw-r-- 1 tony tony 21605 12-10_20:20 .../chat.log` | passed | 20:27 |
| RES-006 | Appium 服务 | `curl -s http://192.168.8.103:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed | 20:28 |
| RES-007 | Appium 会话（界面只读面） | `curl -s http://192.168.8.103:4723/sessions` | `{"value":[{"id":"51d73ade-de0e-481a-945f-73c508d26e9b", ... "deviceName":"10.147.18.245:5555"}]}` | passed | 20:28 |

## 补充观测

- 候选版本启动自检通过：`12-10 20:25:45 [I]verify_current_room:1089 - Room verified at startup: FM16319751`。
- 远端工作区有一处**未提交的本地改动**：`appium.sh`（`adb connect goldens-galaxy-note9.tail70818.ts.net:5555`，
  机器专属地址，不应并入共享仓库）。切分支前后该改动都在，未被覆盖 —— 与验收无关，记录在案。
- 房间 owner 配置：`config.yaml` 与 `config.local.yaml` 都是 `room_owner: "Joyer"`。
  投递口按 owner 身份注入（`AgentCommandSpool`），所以注入的命令会以 `Joyer` 的名义回声并 @Joyer ——
  这正是旧构建上自回声成环的触发条件。

## 资源短缺与阻塞告警

无。全部必需依赖均已通过只读探测。

## 判定

`precheck_status: passed` —— 合同可以进入执行阶段。
