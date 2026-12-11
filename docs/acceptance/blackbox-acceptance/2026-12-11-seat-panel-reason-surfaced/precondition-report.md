# 前置条件报告 —— 座位扫描失败的真实原因要对外说真话

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-reason-surfaced
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-reason-surfaced/
- contract: `acceptance-contract.md`
- precheck_status: **passed**
- 探测时间：2026-12-11 11:36 CST（远端机时钟）

## 依赖清单

| ID | 资源 | 探测命令 | 观测值 | 判定 | 时间 |
|---|---|---|---|---|---|
| RES-001 | 被测构建 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` + `branch --show-current` | `82593e2b fix(seat): 把座位扫描失败的真实原因带到对外报错上`；分支 `fix/seat-panel-scan-recovery` | passed | 11:36 |
| RES-002 | 机器专属改动仍在 | `git -C ~/github.com/forchain/UShareIPlay status --short` | 仅 ` M appium.sh` | passed | 11:36 |
| RES-003 | 服务进程 | `herdr --machine ushare-play-103 pane process-info --pane w1:pB` | 面板 `w1:pB` 前台 `bash ./run.sh` → `uv run ushareiplay` → `.venv/bin/ushareiplay`（11:36:11 起的新构建） | passed | 11:36 |
| RES-004 | 服务日志在写 | `tail -2 ~/github.com/forchain/logs/UShareIPlay.log` | `12-11 11:36:53 [I]scroll_to_row:440 - Scrolled seat panel to row 3 for desk 5`；机器时间 `11:36:54` | passed | 11:36 |
| RES-005 | Appium 会话（真机） | `curl -s http://127.0.0.1:4723/sessions` | 会话 `2b02ed33-135f-46dc-aa4b-31f0eb6e4d88`，真机 `10.147.18.245:5555`，`cn.soulapp.android` | passed | 11:36 |
| RES-006 | 房间 UI 可读 | `curl -s http://127.0.0.1:4723/session/<sid>/source` | `tvRoomId`=1、`tvOnlineCount`=1、`tvHandleUserList`=1、`userRoot`=**6**；房间号 `FM15321640` | passed | 11:36 |
| RES-007 | 命令投递口 | `ls -ld ~/github.com/forchain/UShareIPlay/.agent/commands` | 目录存在（可写） | passed | 11:36 |

## 备注

- RES-001 的行号变化本身就是候选构建在跑的直接证据：候选构建里 `expand` 在 303 行、
  `scroll_to_row` 在 440 行（上一轮候选是 297 / 428，改前构建是 273 / 390）。
- 候选构建的**进程启动时刻 = 11:36:11**，本轮观察窗口即以此刻为起点（回应 D-4）：
  启动自带的专注人数背离重扫会在窗口内自动走通座位扫描路径
  （11:36:14 `expand:303 - Expanded seat panel` → 11:36:53 `scroll_to_row:440`）。
- 远端机器上的 shell 没有本机的 herdr 机器档案，所以 RES-003 的进程观测在**本机**执行
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；远端上的文件读写经
  `herdr --machine ushare-play-103 pane run w1:p9 "..."` 投递。
- Appium 服务（面板 `w1:p1`）自 06:19 起一直在跑，本轮**不需要**重启。
- 部署过程中的一次操作事故与恢复记录见本轮 `execution-report.md` 的「部署事故」一节
  （协调者用 `git reset --hard` 覆盖了远端 `appium.sh` 的机器专属改动，已当场用
  `sed` 还原并复核；运行中的 Appium 进程自 06:19 起未受影响）。

**结论：全部依赖 passed，合同可进入执行阶段。**
