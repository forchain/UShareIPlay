# Testing Checklist

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run69-seat-retry-radar-timeout
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-run69-seat-retry-radar-timeout/
- source_contract: acceptance-contract.md（v1.0）

## Rules
- Testing Agent uses only this checklist, public setup instructions, and approved user-visible criteria.
- Each test case must have a concrete purpose.
- Each result must capture evidence, not just a pass/fail label.

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-BUILD | 绑定被测 PR 与基线 | 本地 git + `gh pr view 609`；远端快照 | 查 HEAD/base/commits/files/PR 状态；核对远端 HEAD/tag | head `0faa49d`、base `5333e03`、2 commits；远端仍 `edc4b62` | `evidence/local-main-check.txt`、快照 1/2 | 记录差异，明确是否部署 | passed |
| TEST-002 | AC-DIFF | 差分范围与静态纪律 | `git diff 5333e03..0faa49d` | 统计文件/行；`diff --check`；`py_compile`；ruff 过滤新增行；扫描新增日志 | 仅 6 预期文件；check/compile 干净；新增日志仅重试 DEBUG 与最终失败单条 WARNING；ruff 新增 2 条 BLE001 如实披露 | `evidence/diff-scan.txt` | 超范围/新轮询日志 → 记失败项 | passed |
| TEST-003 | AC-PROBE-SEAT-STALE | P1 连续重绘恢复差分 | baseline/candidate 两 worktree 同探针 | 运行 `SEAT-STALE-TWICE-RECOVER` | candidate 6 快照 + 2×0.5s 退避；baseline 抛 stale | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt` | 记录原始输出 | passed |
| TEST-004 | AC-PROBE-SEAT-PERSIST | P1 持久重绘可读失败差分 | 同上 | `SEAT-PERSISTENT-STALE` | candidate `[]` + 可读原因；baseline 抛异常 | 同上 | 同上 | passed |
| TEST-005 | AC-PROBE-SEAT-RESCAN | P1 整批重绘重扫差分 | 同上 | `SEAT-EXPAND-RESCAN-RECOVER` | candidate 重新展开重扫成功；baseline 抛异常 | 同上 | 同上 | passed |
| TEST-006 | AC-PROBE-ACCOMPANY | P1 `accompany_user` 端到端差分 | 同上 | `ACCOMPANY-REDRAW-RECOVER`、`ACCOMPANY-PERSISTENT-STALE` | candidate 完成扫描/可读失败、无 Traceback E；baseline Traceback E + stale 错误 | 同上 | 同上 | passed |
| TEST-007 | AC-PROBE-RADAR-TIMEOUT | P2 超时预算与现场取证差分 | 同上 | `RADAR-TIMEOUT-15VS30` | baseline 15s 无取证；candidate 30s 读 page_source、落盘 XML、发事件、WARNING 含 evidence 摘要 | 同上 | 同上 | passed |
| TEST-008 | AC-PROBE-RADAR-SLOW | P2 慢渲染预算差分 | 同上 | `RADAR-SLOW-20S` | baseline 15s 失败；candidate 20s 成功（track 正在播出/歌手甲） | 同上 | 同上 | passed |
| TEST-009 | AC-PROBE-RADAR-GAP | P2 无 driver 取证缺口 | 同上 | `RADAR-NO-DRIVER` | candidate 照常失败 + `page_source unavailable (no driver)`，不抛异常、无 artifact | 同上 | 同上 | passed |
| TEST-010 | AC-REGRESS-TARGETED | 定向测试护栏 | `.venv/bin/python -m pytest` | 跑 2 文件 | 0 failed | `evidence/pytest-targeted.txt` | 失败即记 FAIL | passed |
| TEST-011 | AC-REGRESS-RELATED | 相关 7 文件回归 | 同上 | 跑 7 文件 | 0 failed | `evidence/pytest-related.txt` | 同上 | passed |
| TEST-012 | AC-REGRESS-ARCH | 架构护栏 | 同上 | 跑 architecture | 0 failed | `evidence/pytest-architecture.txt` | 同上 | passed |
| TEST-013 | AC-REGRESS-FULL | 全量回归 | 同上 | `pytest -q` | 0 failed | `evidence/pytest-full.txt` | 同上 | passed |
| TEST-014 | AC-CI | PR CI 与可合并性 | `gh pr checks 609` | 查 checks / merge state | Test pass；OPEN/MERGEABLE/CLEAN | `evidence/local-main-check.txt` | pending → 重查一次 | passed |
| TEST-015 | AC-SCOPE | 范围、提交、issue/PR | `gh pr view` + issue/PR 查询 | 查 files/commits/body/issue | 6 文件、2 commits、无 Closes、issue 空、仅 #609 open | 同上 | 记录 | passed |
| TEST-016 | AC-REMOTE-HEALTH | 远端健康两次快照（间隔 ≥5min） | herdr `w1:pA` 执行只读快照脚本 | 快照 1（16:14:01）→ 快照 2（16:19:09） | PIDs/HEAD 不变；Appium 200/ready；adb 双设备 rc=0；日志推进 | `evidence/remote-snap1-161405.txt`、`evidence/remote-snap2-161909.txt` | 若异常 → 只读复核并升级 | passed |
| TEST-017 | AC-REMOTE-STATE | 基础冒烟：状态/锚点/锁/queue/TB/遗留物 | 两次快照 | 核对 status.json、锁计数、mad5/sha256、git status | 全部收敛稳定；`Traceback=1` 仅 14:10 旧构建历史；锁 225/225、92/92；遗留物不变 | 同上 | 记录 | passed |
| TEST-018 | AC-REMOTE-EVENTS | 事件窗口与增量归因 | 两次快照 + 上下文摘录 | events 流式统计、W/E 对比、15:48–16:08 新 W 归因 | events 26,267 全 INFO；W/E/TB 两次不变；`state.ready` 8614、>300s=0；新 W 逐条归因 | 同上、`evidence/remote-postpatrol-w-context.txt` | 未归因 W → 记录观察项 | passed |
| TEST-019 | AC-SMOKE-CHAIN | 聊天/播放/命令链路冒烟 | 两次快照 | 核对 chat/playback/command/screen/queue | 链路推进正常、无 sent:false、命令失败均为已知业务拒绝/旧构建问题 | 同上 | 记录 | passed |
| TEST-020 | AC-FIX-REGRESSION | 独立复核 run68 P1 真机修复证据 | 远端主日志 14:10 窗口 grep（只读） | 摘录并核对 14:10:21–14:10:39 全窗口 + 全量 markers | `press_back` → `sender_nickname disappeared` → `online_users_close` → `_ensure_closed:734` + `close_profile_card:676` → `expand:357`；安全拒绝 marker=0 | `evidence/remote-window-1410.txt`、快照 markers | 证据不符 → 维持 DEFER | passed |
| TEST-021 | AC-P1-PROD | P1 修复真机回归验收 | 远端快照（修复未部署） | 查新 marker 与复现签名 | 新 marker=0、远端旧构建；**该缺陷难复现，修复路径未被真机演练** | 快照 1/2 | 标 DEFER，不判已修复 | deferred |
| TEST-022 | AC-P2-PROD | P2 修复真机回归验收 | 同上 | 查 radar 样本与取证 marker | 15:00 后无 radar 样本、`timers_running=false`；新 marker=0；修复路径未被真机演练 | 快照 1/2 | 标 DEFER | deferred |
| TEST-023 | AC-LIVE | 遗留 DEFER 复核 | 两次快照 | 查 `Cannot seat`/retry/`sent:false`/57 字符/`driver.request_timeout` | 均 0；未触发 / 未验证 | 快照 1/2 | 维持 DEFER | deferred |
| TEST-024 | AC-CONTENTION | 巡检脚本争用复核 | 自检本轮读取范围与耗时 | 记录读取的显式 run 目录/日志/耗时 | 仅显式 run 目录 + 主/chat 日志流式；无全量 glob/历史 grep；因果未证实 | 本报告 §5、快照文件 | 维持 DEFER | deferred |
| TEST-025 | AC-PROD | 部署后运行态连续性 | 快照增量 + 巡检末快照对比 | 对比 15:33:11→16:14:01→16:19:09 | 进程连续健康（PID 未变、无停机）；部署后连续性未验证 | 快照 1/2、run69-health-report | 维持 DEFER | deferred |
| TEST-026 | AC-ISSUE | 纳入开发计划的 issue 验收 | `gh issue list` | 查 open / ready-for-agent | 全 `[]`，不适用 | `evidence/local-main-check.txt` | 记录 | passed |
| TEST-027 | AC-ARCHIVE | 制品齐全、零改动 | 目录 + `git status` | 清点制品、复核 git status、移除 baseline worktree | 制品齐全；仅未跟踪验收目录/报告；产品代码零改动；未提交 | `evidence/final-git-status.txt` | 记录 | passed |

## Execution Constraints
- Allowed commands/interfaces: 本地只读 git/gh/pytest/探针；远端仅 `herdr --machine ushare-play-103 pane list|read|run`，只注入已核对标题/cwd 的仓库 shell `w1:pA`；脚本/输出落 `/tmp/run69_accept_*`。
- Disallowed observations: 不读/不改远端产品代码与配置；不读其它 run 目录；不全量 glob `artifacts/2026*`；不读全部历史日志。
- External side-effect limits: 远端全程只读；不重启服务、不 `adb connect`、不投递机器人命令、不 `git pull/checkout/stash/clean`、不部署；本地不改产品代码、不合并、不提交。
- Retry/remediation limits: 远端命令失败最多只读重试一次；快照间隔 ≥5min 取 2 次。
- Prerequisite dependencies: RES-001 ~ RES-013 全部 passed（见 precondition-report.md）。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 16:13 | 16:19 | passed | local-main-check.txt / snap1 / snap2 | head 0faa49d；远端 edc4b62 |
| TEST-002 | 16:18 | 16:18 | passed | diff-scan.txt | 6 文件；ruff 新增 2 BLE001（取证兜底） |
| TEST-003–009 | 16:17 | 16:18 | passed | probe-baseline.txt / probe-candidate.txt | 8 用例差分（SEAT×5 + RADAR×3） |
| TEST-010 | 16:18 | 16:18 | passed | pytest-targeted.txt | 111 passed in 34.02s |
| TEST-011 | 16:18 | 16:18 | passed | pytest-related.txt | 213 passed in 28.08s |
| TEST-012 | 16:18 | 16:18 | passed | pytest-architecture.txt | 31 passed in 0.84s |
| TEST-013 | 16:19 | 16:26 | passed | pytest-full.txt | 3364 passed in 309.71s (0:05:09) |
| TEST-014 | 16:19 | 16:19 | passed | local-main-check.txt | Test pass 5m28s；CLEAN/MERGEABLE |
| TEST-015 | 16:19 | 16:19 | passed | local-main-check.txt | 无关联 issue；仅 #609 open |
| TEST-016–019 | 16:14 | 16:19 | passed | remote-snap1-161405.txt / remote-snap2-161909.txt | 间隔 308s；events 26,267 全 INFO |
| TEST-020 | 16:14 | 16:14 | passed | remote-window-1410.txt | 14:10 run68 修复 marker 全部命中 |
| TEST-021 | 16:14 | 16:19 | deferred | remote-snap1/2 | 未部署；该缺陷难复现，修复路径未被真机演练 |
| TEST-022 | 16:14 | 16:19 | deferred | remote-snap1/2 | 未部署；无 radar 样本；根因未确证 |
| TEST-023 | 16:14 | 16:19 | deferred | remote-snap1/2 | 均 0；未触发 / 未验证 |
| TEST-024 | 16:13 | 16:19 | deferred | snapshot-probe.sh / 报告 | 纪律已证实；因果未证实 |
| TEST-025 | 16:14 | 16:19 | deferred | remote-snap1/2 | 进程连续健康已证实；部署后未验证 |
| TEST-026 | 16:19 | 16:19 | passed | local-main-check.txt | 不适用 |
| TEST-027 | 16:28 | 16:28 | passed | final-git-status.txt | 制品齐全、零代码改动、baseline 已移除 |
