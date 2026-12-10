# 前置条件报告 —— blackbox-2026-12-10-notice-publish-verify

探测时间：2026-12-10 16:47 CST（远端机器时区）。全部探测**只读**，未产生副作用。

| 编号 | 依赖 | 探测方法 | 观测 | 结论 |
|---|---|---|---|---|
| RES-001 | Appium 服务可达 | `curl -s --max-time 10 http://192.168.8.103:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed |
| RES-002 | 真机会话存在（只读页面树的前提） | `curl -s http://192.168.8.103:4723/sessions` | `[('203a6bea-0e87-4c84-b2a9-3cb46a35eb4a', '10.147.18.245:5555', '10')]` —— 真机（Android 10），非模拟器 | passed |
| RES-003 | 被测构建 = 候选提交 | 远端 `git --no-pager log --oneline -1 && git branch --show-current` | `60e81af3 fix(room): 公告写完要核对结果，网页按钮点空要再点` / `fix/notice-publish-verify` | passed |
| RES-004 | 服务已用候选构建重启并进房 | herdr 面板 `w1:pB` 输出（16:46:03） | `Room verified at startup: FM15321640`；`Loaded 33 timers on startup`；`开始主监控循环...` | passed |
| RES-005 | 命令投递口存在 | 远端 `ls -d .agent/commands` | `.agent/commands` | passed |
| RES-006 | 公开日志可读且在写 | `ls -l .../logs/UShareIPlay.log`；`grep -c ""` | 6658 字节，mtime `Dec 10 16:47`，88 行 | passed |
| RES-007 | 公告写入的 App 侧限流窗口 | 上一条成功写入为 16:17（并发分支），App 自定义公告 15 分钟冷却 → 16:32 后可改 | 16:47 探测时已在窗口外 | passed（但见合同 R-001） |

## 阻塞项

无。

## 备注

- 同一台真机与同一个 Appium 端口被并发分支共用；本轮观测窗口内若出现别的实例写公告，
  证据作废并重测（合同 R-002）。
- 远端工作区有一处机器专属脏文件 `M appium.sh` 与一个历史遗留的未跟踪文件 `80`，
  均非本轮产生，不影响被测构建。
