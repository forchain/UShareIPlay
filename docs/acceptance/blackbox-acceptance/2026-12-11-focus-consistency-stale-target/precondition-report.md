# 前置检查报告 —— 全量重扫自洽对账验收

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-focus-consistency-stale-target
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-focus-consistency-stale-target/
- source_contract: acceptance-contract.md
- check_timestamp: 2026-12-11 15:53 ~ 15:58 +08:00

## Precheck Summary

- Overall Status: **passed**
- Total Dependencies: 9
- Passed: 9
- Failed: 0
- Unclear / Missing: 0

## Dependency Verification Matrix

| Resource ID | Category | Dependency / Target | Diagnostic Probe / Action | Observed Output / Evidence | Status | Remediation / Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| RES-001 | 被测构建 | 远端跑的就是候选提交 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` / `branch --show-current` / `status --short` | `f2b551e3 fix(seat): reconcile the rescan against the focus count read after the panel collapses`；分支 `fix/focus-consistency-stale-target`；`status --short` = ` M appium.sh`（**仅此一项**，机器专属 `adb connect goldens-galaxy-note9.tail70818.ts.net:5555`，不并入共享仓库） | passed | None |
| RES-002 | 服务进程 | 候选构建在运行 | `ps -eo pid,etime,cmd \| grep ushareiplay` | `751823 uv run ushareiplay` + `751826 .../ushareiplay`（15:52:02 启动，采样时已跑 01:38） | passed | None |
| RES-003 | 命令投递口 | `.agent/commands/*.cmd` 存在且可写 | `ls -ld ~/github.com/forchain/UShareIPlay/.agent/commands` | `drwxrwxr-x 2 tony tony 4096 Dec 11 11:41 ...` | passed | None |
| RES-004 | 服务日志（候选构建） | 新日志可读且内容符合预期 | `wc -l UShareIPlay.log` + 三次 `grep -c` | 97 行（自 15:52:02 起）；`not self-consistent` = **0**；`expand_rescan_and_collapse` = **1**；`[E]` = **0** | passed | None |
| RES-005 | 服务日志（旧构建 / 对照基线） | 旧构建的误报率可量化 | `grep -c` 于轮转文件 `UShareIPlay_2026-12-11_15-50-22.log` | `rescans=8  warn=6` —— 旧构建 8 次全量重扫有 **6 次**报「重扫不自洽」（75%） | passed | None |
| RES-006 | Appium 服务 | `/status` 就绪 | `curl -s http://127.0.0.1:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed | None |
| RES-007 | Appium 会话（界面只读面） | `/sessions` 有活跃会话 | `curl -s http://127.0.0.1:4723/sessions` | 会话 `79a44b8a-89e1-45b1-863a-a1a7d419a507`（Android 10，设备 `10.147.18.245:5555`，`cn.soulapp.android`）；**只有 1 个会话**（旧构建退出时会话随之回收，没有残留） | passed | None |
| RES-008 | 房间 UI 只读快照 | 界面上的专注人数可读（对账基准依赖它） | `curl -s http://127.0.0.1:4723/session/79a44b8a.../source` → 解析无障碍树 | `tvStudyRoomDesc` = `'4人专注中'`（bounds `[310,443][411,470]`）；`tvRoomId` = `'FM15321640'`；`userRoot` = 6 个（座位面板 3 排 × 2 桌在树里） | passed | None |
| RES-009 | 候选构建的核心路径 | 启动即跑过一次全量重扫，机制真的换了 | 面板 `w1:pB` 输出（15:52:05 → 15:53:15） | `15:52:05 Focus divergence detected: focus_count=4, known_seated=0. Triggering active expansion rescan.` → `15:53:13 [FocusSeatObservation] … 第三排: [9号: 群主(Joyer)] [10号: 𝐎𝐫𝐢𝐨.！🍪] | [11号: Outlier] [12号: Macaron]` → `15:53:15 Collapsed seat panel`；**全程无「重扫不自洽」告警** | passed | None |

## 补充观测

- **候选构建已换代码**：远端 `HEAD` 与 GitHub 上 `origin/fix/focus-consistency-stale-target` 同为 `f2b551e3`；远端分支已跟踪远程分支。
- **切换分支没有动机器专属改动**：切分支前后 ` M appium.sh` 都在，未被覆盖（全程未使用 `git reset --hard`）。
- **旧构建是被 SIGTERM 停掉的**，不是优雅退出；Appium 会话随进程退出被回收，远端只剩候选构建的 1 个会话（比上一轮好：上一轮留下了一个孤儿会话）。
- **候选构建的启动重扫本身就是一次判别机会**：冷启动时账面在座数为 0、界面人数为 4，触发了一次全量重扫（15:52:05→15:53:13，约 68 秒）。这次重扫里界面人数没有变化，因此新旧构建都不会告警 —— 它只证明**新机制真的在跑**（对账发生在 `Collapsed seat panel` 之后），不承担判别力。
- **缺陷不难复现，但需要场景**：它在「全量重扫期间专注人数发生变化」时触发；旧构建在 3 小时 18 分的活动窗口里触发 6 次，房间安静后的 2 小时 0 次。清单 TEST-003 因此允许用公开命令面（机器人自己的 9 号座位，先下后上）制造一次人数变化，保证判别力。
- **房间当前状态**：`FM15321640`，机器人以房主身份 `Joyer` 在座 9 号，另有 3 位真人在座 10/11/12；界面专注人数 4，与在座数一致。

## Resource Shortage & Blocker Alerts

无。全部必需依赖均已通过只读探测。

## Exit Gate Verification

- All required dependencies passed: [x] Yes  [ ] No
- Ready for User Document Review: [x] Yes (Proceed to Lock Approval)  [ ] No (Blocked)

## 判定

`precheck_status: passed` —— 合同可以进入执行阶段（用户已在例行巡检指令第 5 条预授权：验收 → squash 合并 → 部署）。
