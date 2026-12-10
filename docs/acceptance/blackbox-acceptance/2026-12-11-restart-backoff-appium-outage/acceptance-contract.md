# 黑盒验收合同 —— 重启自愈：Appium 掉线时服务不再自己退出

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-restart-backoff-appium-outage
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-restart-backoff-appium-outage/
- mode: existing implementation（候选构建 = 分支 `fix/restart-backoff-appium-outage` @ `f8782f8`）
- contract_status: approved（用户已在例行巡检指令中预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-11
- candidate_commit: f8782f8
- candidate_branch: fix/restart-backoff-appium-outage
- target_branch: main

## 背景（用户诉求）

例行巡检发现：服务在 Appium 掉线时**自己退出**，而且退出得很快，于是停机 50 分钟。

同一台机（192.168.8.103）上的证据：

- 2026-12-10 **23:01:43** 那一轮服务写完最后一行 `12-10 23:01:43 [I]stop:401 - Application stopped` 就没了；
  下一轮服务的第一行是 2026-12-10 **23:52:07** —— 中间 **50 分 24 秒没有服务**。
- 旧构建在那一秒里把 10 次重试全部烧完（面板 stdout，原文见下），然后 `[main]App error too many times, exit.`：

  ```
  12-10 23:01:43 [E]_init_driver:421 - 初始化 Appium Remote Driver 失败:
  12-10 23:01:43 [I]stop:401 - Application stopped
  [main]App crashed (HTTPConnectionPool(host='192.168.8.103', port=4723): Max retries exceeded with url: /session/e2f17c3e-.../source (Caused by NewConnectionError(...)))
  [main]App crashed ([网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): [Errno 111] Connection refused
  ...（同样的 Connection refused 又出现 8 次）
  [main]App error too many times, exit.
  ```

- Appium 本身在 **23:50:56** 就被重新拉起来了 —— 比服务恢复早 **1 分 11 秒**。
  没人知道，因为服务进程已经退出，而它没有被任何东西守护。

候选修复（`f8782f8`）：把「起不来（Appium / 设备不可达）」和「配置错了」分开。前者退避重试
（30 秒起步，翻倍，300 秒封顶），一直等到服务真的回来（上限 2 小时）；后者仍然当场退出。
运行期崩溃的老语义不变（连崩 10 次就退出）。

> **执行后对齐（2026-12-11）**：合同初稿把退避封顶写成了 120 秒，实测被测构建 `f8782f8`
> 的封顶是 **300 秒**（退避序列 30 → 60 → 120 → 240 → 300 → 300…）。被测构建与已验收行为
> 以代码为准，合同与本 PR 的提交信息统一改为 300 秒 —— **代码不动**，保证「验收过的代码
> == 合并的代码 == 部署的代码」。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB`（`./run.sh`）运行，
  Appium 在面板 `w1:p1`（`./appium.sh`）。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（及同目录轮转文件）。
  2. **herdr 面板输出**：`herdr --machine ushare-play-103 pane read w1:pB --lines N`（服务面板 stdout，
     `[main]` 那一段就在这里）、`herdr --machine ushare-play-103 pane read w1:p1 --lines N`（Appium 面板）。
  3. **进程观测**：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`（服务进程是否还在、PID 是多少）。
  4. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`。
  5. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/status`、`/sessions`、`/source`。
  6. **远端 git HEAD**：`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记。

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | Appium 掉线时**服务不退出**：观察窗口内服务进程还在、重试日志持续出现，没有「放弃退出」 | TEST-002 |
| AC-002 | Appium 恢复后**服务自己回来**：不需要人工重启服务，服务进程 PID 全程不变，服务日志出现新一轮正常启动 | TEST-003 |
| AC-003 | 恢复后**基本功能没坏**：投递的命令照常执行、房间可用、窗口内没有同一错误刷屏 | TEST-004 |
| AC-004 | 被测构建就是候选提交 | TEST-001 |

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`。
- 面板输出（`[main]` 行只在这里）：
  `herdr --machine ushare-play-103 pane read w1:pB --lines 200`。
- 服务进程：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- 投递口：`printf '%s\n' ':info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_restart.cmd`。
- 被测构建：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`。
- 房间是否可用：`curl -s http://192.168.8.103:4723/session/<sid>/source | grep -c rvMessage`。
- 旧构建对照（2026-12-10 的停机）：
  `tail -2 ~/github.com/forchain/logs/UShareIPlay_2026-12-10_23-01-43.log` 与
  `head -2 ~/github.com/forchain/logs/UShareIPlay_2026-12-11_00-53-50.log`。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部落在
`docs/acceptance/blackbox-acceptance/2026-12-11-restart-backoff-appium-outage/`。

## 残留风险（写在合同里，验收时逐条核）

1. 本轮把 Appium 停掉做故障注入，会真的打断房间里正在进行的活动（机器人会短暂失联）；
   验收窗口内必须把 Appium 拉回来，否则服务会一直等到 2 小时上限。
2. 自愈只覆盖「服务起不来」。运行期连崩 10 次仍然退出（老语义保留）—— 这是刻意的：
   代码缺陷不该被无限重试掩盖。
3. 配置错误仍然当场退出（exit 2），没有被改造成重试。
4. Appium 进程本身仍然没有守护（这台机器上没有 `ushareiplay-appium.service`）：
   本轮修的是**服务侧自愈**，Appium 侧仍由巡检流程 / 人工负责拉起。
