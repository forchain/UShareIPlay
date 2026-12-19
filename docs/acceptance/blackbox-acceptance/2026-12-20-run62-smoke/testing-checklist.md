# Testing Checklist — run62 生产构建只读冒烟验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run62-smoke
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run62-smoke/
- source_contract: docs/acceptance/blackbox-acceptance/2026-12-20-run62-smoke/acceptance-contract.md

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-BUILD | AC-BUILD | 确认远端生产构建 = 最新生产提交，差集仅 docs ⇒ 无部署必要 | 本地主工作区；herdr `ushare-play-103` 实时 `pane list` 后选仓库 shell `w1:pA`；独立探针 `/tmp/run62acc_snap.sh` | 本地 `git rev-parse HEAD origin/main`、`git log --oneline a9b5efe..origin/main`、`git ls-remote origin refs/heads/main`、`gh pr list --state open`；远端脚本打印 `git rev-parse HEAD`/`origin/main`/`log -1`/`tag --points-at HEAD`/`status --short`/`worktree list` | 本地 HEAD=origin/main=`17c1467`，差集仅 `17c1467 docs: 归档 run61 巡检报告`；远端 HEAD=`a9b5efe`（#601，tag `v0.351.2`）；脏项仅既有 ` M appium.sh`、`?? 200/260/300`；无 open PR、无修复分支/worktree | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt`、`evidence/local-main-check.txt` | HEAD 不一致/落后 → 立即停止并 worker_done 报告，不自行部署 | passed |
| TEST-HEALTH | AC-HEALTH | 确认 SharePlay、Appium、adb、日志均健康且持续推进 | 同上；两次快照（远端 05:40:43 / 05:47:33 CST，间隔 6m50s=410s） | 远端脚本 `ps -eo pid,lstart,cmd`、`curl http://127.0.0.1:4723/status`、`adb devices -l`、`wc/stat UShareIPlay.log`、`wc/stat chat.log` | PIDs `3610524/3610552/3610555`（01:40:54–55 起）两次未变；Appium HTTP 200 `ready:true` v2.13.1（PIDs `2880692/2880695` 未变）；adb 双设备 `device`；主日志 928→930 行 / 83573→83783 B / mtime 05:38:47→05:46:03 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 发现停机 → 只报告不改（本轮未发生）；仅报告不改 | passed |
| TEST-LOG | AC-LOG | 确认主日志 W/E/TB=0、无停机/暂停；events reinit/timeout/recovery=0 | 同上；独立探针统计主日志分级计数与 markers，python3 统计 `events.jsonl` | 远端脚本 `awk` 分级计数、`grep` markers 与 W/E 行、python 遍历 events 计数 | 两次快照 `W=0 E=0 TB=0 D=322 I=538→540 C=11`；`WE_LINES=NONE`；`Application_stopped=0`、`logger_init=2`、`Timer_started=1`、`Timer_stopped=0`、`paused_true=0`；events levels 全 `INFO`（23123→23825 条）；`driver.reinit.start/ok/error=0/0/0`、`driver.request_timeout=0`、`recovery.reinitialized/failed/retry/retry_failed=0` | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 出现未归因 E/TB/停机 → 记录并评估是否影响 PASS | passed |
| TEST-STATE | AC-SMOKE-STATE | 冒烟：UI 状态/双锚点/party_id 一致、room_state 未变 | 同上 | 读取 `status.json`；python 统计 `state.snapshot` 锚点分布；`stat`/`sha256sum`/`cat data/room_state.json` | `status.json`（ts 05:40:41 / 05:47:32）：`InChatReady`、anchors `[message_content, input_box_entry]`、`ui_lock=unlocked`、`queue_size=0`、`party_id_current=party_id_target=FM15321640`、`timers_running=true`；`state.snapshot` 7686→7920 中 `both_anchors` 7685→7919、`missing_message_content` 1（既有单条瞬态）；`room_state.json` 27 B、sha256 `71a68c…`、mtime 12-19 10:16:09、内容 `{"expected_party_id": null}` 未变 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 状态异常/房间漂移 → 记录并评估 PASS 判定 | passed |
| TEST-TIMER | AC-SMOKE-TIMER | 冒烟：Timer 运行态与整点触发结果 | 同上 | 读取 `status.json` `timers_running`、主日志 `Triggering timer` 与启动 marker、events `command.result`/`command.retry`/`queue.*`/`message.dispatch.screen` | 两次 `timers_running=true`；`Timer manager started`=1、`stopped`=0；`Triggering timer` 02:00 `keyword_2`、03:00 `keyword_3`、04:00 `keyword_4`、05:00 `keyword_5`；events `command.result=8`（`command_result_ok=7`、`command_result_fail=1` 为既有 `/seat 3` 业务拒绝 silent INFO）、`command.retry=0`、`queue.drain.start/end=8/8`、`message.dispatch.screen=8` | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | Timer 停止/异常 → 记录并评估 | passed（06:00 窗口未到，DEFER） |
| TEST-LOCK | AC-LOCK | 冒烟：`ui_lock` 平衡 | 同上 | 主日志 `grep -c '[ui_lock] acquired/released'` | 两次快照均 `acquired=38 / released=38`，无未释放 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 不平衡 → 记录并评估 | passed |
| TEST-READY | AC-READY | 冒烟：`state.ready` 持续推进（读链路在位） | 同上 | python 统计 events `state.ready` 总数与末条时间戳 | `state.ready` 7685→7919（+234 / 410s），last_ts 05:40:43→05:47:32（与快照时刻同步推进）；`state.snapshot` 7686→7920 同步 | `evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 计数停滞 → 记录并评估 | passed |
| TEST-ISSUE | AC-ISSUE | 确认无 open issue / ready-for-agent / open PR | 本地 `gh`（账号 `forchain`） | `gh issue list --state open --json number,title,labels,assignees`；`--assignee forchain --label ready-for-agent --state open`；`gh pr list --state open` | 三个查询均为空/`[]`（05:39:53 CST）；未关闭/未创建任何 issue | `evidence/local-main-check.txt` | 有 issue → 记录并在报告说明（本轮无） | passed |
| TEST-DEFER | AC-DEFER | 核实无生产样本/难重现项并标注 DEFER | 只读主日志与 events 计数（独立取数） | 核对 `driver.reinit.*`/`recovery.*`/`request_timeout` 计数；核对上游判定 B 的无样本项清单 | events reinit/recovery/timeout 全 0；#601 六项 P2 修复路径无样本；#600 尾段 90s 超时链路未在当前构建复现；#598 退避多轮/run54 #1/run59-P2-1/P2-2/#600 P2-A/B 重试分支/#596 markers/脚本化 E2E/06:00 整点均无样本 → **DEFER** | 本契约、`execution-report.md` §Residual Risk、`evidence/remote-snap1-054043.txt`、`evidence/remote-snap2-054733.txt` | 不得伪造复现；如实记录为残留风险 | deferred |
| TEST-ARCHIVE | AC-ARCHIVE | 产出制品与报告且不提交 | 本地 git/docs | 写验收制品与 `run62-deploy-report.md`；核对未 `git add`/`commit` | 制品 5 个文件 + 证据 4 个 + `docs/patrol/run62-deploy-report.md`；`git status --short` 中新增文件仍为 untracked | `evidence/local-main-check.txt`（初始快照；归档后核对） | 残留提交 → 修正后记录 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地 `git` / `gh` / `herdr --machine ushare-play-103 pane list|read|run`；远端只读脚本经 base64 上传到 `/tmp/run62acc_snap.sh` 后执行，输出落 `/tmp/run62acc_snap{1,2}.out`。
- Disallowed observations: 不修改产品代码/测试/配置；不重启 Appium/SharePlay；不拉取远端代码；不投递任何机器人命令；不 ssh/scp/rsync/attach/focus/server stop；不触碰远端遗留物与未跟踪文件；不 `git add`/`commit`。
- External side-effect limits: 远端仅新增 `/tmp/run62acc_snap.sh`、`/tmp/run62acc_snap1.out`/`.done`、`/tmp/run62acc_snap2.out`/`.done` 只读辅助文件；无服务/数据/仓库写入；本地仅新增 docs 验收制品与报告。
- Retry/remediation limits: 只读探针失败按 FAIL 处理，不调整判据；本轮无失败重试。
- Prerequisite dependencies: RES-001..RES-009 全部 passed。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-BUILD | 2026-12-20 05:39 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt、evidence/local-main-check.txt | 本地 `17c1467` 仅比远端 `a9b5efe` 多 docs；无 PR/分支 |
| TEST-HEALTH | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | 2 次快照间隔 6m50s；PID 未变；Appium 200；adb 双设备 |
| TEST-LOG | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | W=0 E=0 TB=0；events 全 INFO；reinit/timeout/recovery 全 0 |
| TEST-STATE | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | InChatReady + 双锚点；party FM15321640；room_state 未变 |
| TEST-TIMER | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | timers_running:true；02–05 整点 4/4 触发；7 success + 1 既有业务拒绝 |
| TEST-LOCK | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | acquired=38 released=38（两次一致） |
| TEST-READY | 2026-12-20 05:40 CST | 05:47 CST | passed | evidence/remote-snap1-054043.txt、evidence/remote-snap2-054733.txt | state.ready 7685→7919，last_ts 推进至 05:47:32 |
| TEST-ISSUE | 2026-12-20 05:39 CST | 05:39 CST | passed | evidence/local-main-check.txt | 两 issue 查询 + PR 查询均空/`[]` |
| TEST-DEFER | 2026-12-20 05:40 CST | 05:48 CST | **deferred** | execution-report.md §Residual Risk | 无生产样本/难重现项如实 DEFER |
| TEST-ARCHIVE | 2026-12-20 05:48 CST | 05:49 CST | passed | 本目录、docs/patrol/run62-deploy-report.md | 制品已写、未提交（收尾节点统一归档） |
