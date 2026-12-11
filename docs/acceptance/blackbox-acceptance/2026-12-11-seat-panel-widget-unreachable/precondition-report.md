# 前置条件报告 —— 座位控件够不着时如实报失败

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-seat-panel-widget-unreachable
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-seat-panel-widget-unreachable/
- contract: `acceptance-contract.md`
- precheck_status: **passed**
- 探测时间：2026-12-11 10:46 CST（远端机时钟）

## 依赖清单

| ID | 资源 | 探测命令 | 观测值 | 判定 | 时间 |
|---|---|---|---|---|---|
| RES-001 | 被测构建 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` + `branch --show-current` | `ba001902 fix(seat): 座位控件够不着时要如实报失败，别拿缓存状态当真`；分支 `fix/seat-panel-scan-recovery` | passed | 10:46 |
| RES-002 | 机器专属改动仍在 | `git -C ~/github.com/forchain/UShareIPlay status --short` | 仅 ` M appium.sh`（本轮不并入共享仓库） | passed | 10:46 |
| RES-003 | 服务进程 | `herdr --machine ushare-play-103 pane process-info --pane w1:pB` | 面板 `w1:pB` 前台 `bash ./run.sh` → `uv run ushareiplay` → `.venv/bin/ushareiplay`（10:45 起的新构建） | passed | 10:46 |
| RES-004 | 命令投递口 | `ls -ld ~/github.com/forchain/UShareIPlay/.agent/commands` | 目录存在（可写） | passed | 10:46 |
| RES-005 | 服务日志在写 | `tail -1 ~/github.com/forchain/logs/UShareIPlay.log` | `12-11 10:46:04 [I]scroll_to_row:428 - Scrolled seat panel to row 3 for desk 5`；机器时间 `10:46:06` | passed | 10:46 |
| RES-006 | Appium 会话（真机） | `curl -s http://127.0.0.1:4723/sessions` | 会话 `3600faba-01c2-4810-bdb0-4400b05ace94`，真机 `10.147.18.245:5555`，`cn.soulapp.android` | passed | 10:46 |
| RES-007 | 房间 UI 可读 | `curl -s http://127.0.0.1:4723/session/<sid>/source` | `tvRoomId`=1、`tvOnlineCount`=1、`tvHandleUserList`=1；房间号 `FM15321640` | passed | 10:46 |

## 备注

- RES-001 的行号变化本身就是候选构建在跑的直接证据：候选构建里
  `expand` 从 273 行移到 297 行、`scroll_to_row` 从 390 行移到 428 行
  （新增了两行模块级常量），旧构建打不出这两个行号。
- 远端机器上的 shell 没有本机的 herdr 机器档案，所以 RES-003 的进程观测在**本机**执行
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；远端上的文件读写经
  `herdr --machine ushare-play-103 pane run w1:p9 "..."` 投递。
- Appium 服务（面板 `w1:p1`）自 06:19 起一直在跑，本轮**不需要**重启。

**结论：全部依赖 passed，合同可进入执行阶段。**
