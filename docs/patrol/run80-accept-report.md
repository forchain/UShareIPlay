# run80 独立黑盒验收报告（PR #627）

- **判定**：**GO**（AC-001~AC-006 全部 PASS；远端真机部署后功能复核列为 DEFER，不阻塞合并与部署）
- **候选构建**：PR #627（`fix/timer-resume-honest-state`），commit `41bead7d7bab852436844cb7c76babd3d7ef7781`
- **对照基线**：`f6c96d27377c665070bbdcd244d23328ea72d944`（main）；远端运行基线 `fc306100` / `v0.365.1`
- **验收流程**：`blackbox-acceptance-gate`（合同 → 预检 → 清单 → 独立黑盒执行 → 判定 → 报告）
- **验收目录**：`docs/acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/`（遵循仓库既有 `docs/acceptance/blackbox-acceptance/` 根目录）
- **独立性声明**：未读取 `src/` 实现、`git diff`、`git show`、PR 讨论、实现报告或实现方新增测试；仅通过 `inspect.signature` 获取公开 API 签名并编写独立探针观测外部行为。未修改 `src/`、未提交/推送、未重启远端服务、未发任何房间命令。

## AC 逐条结论

| AC | 结论 | 关键证据 |
| --- | --- | --- |
| **AC-001** 停止态 `resume()` 不谎报恢复 | **PASS** | 候选 `41bead7`：`is_running()` 仍为 `false`（未自动拉起）；无 `Timer manager resumed`；输出 `WARNING: Timer manager is stopped and was not resumed; run /timer start to restart the timer loop`；过期重复项 `rep_1005` 的 `next_trigger` 保持 `2026-12-29T10:05:00` 未被推进；sink 0 条消息（[probe-candidate.json](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/probe-candidate.json)）。 |
| **AC-002** 运行态 `pause()` → `resume()` 语义不变 | **PASS** | 暂停期间 0 触发；`resume()` 后 `is_running=true`、`is_paused=false`、无 `/timer start` 警告、存在 `INFO: Timer manager resumed`，`due_1005` 正常触发（[probe-candidate.json](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/probe-candidate.json)）。 |
| **AC-003** 恢复入口 `start()` 仍可重启定时循环 | **PASS** | `stop()` 后调用 `start()`，`is_running()` 变为 `true`，`restart_1001` 正常触发并完成（[probe-candidate.json](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/probe-candidate.json)）。 |
| **AC-004** 远端只读回归（`ushare-play-103`） | **PASS** | `fc306100` / `v0.365.1`；Appium HTTP 200、`ready:true`（2.13.1）；`run.sh` PID `3092013`、`ushareiplay` PID `3092043` 存活；`status.json` 新鲜（`age_sec=1.39`）、`soul_ui_state=InChatReady`、`pipeline.ui_lock=unlocked`、`party_id_current==party_id_target==FM15321640`、`business.timers_running=false`（符合人工裁定）；`../logs/UShareIPlay.log` 09:07 后 2006 行内 0 `[E]`、0 `Application stopped`、0 `Traceback`（[remote-ac004.txt](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/remote-ac004.txt)）。 |
| **AC-005** 远端资源稳定性（3×62s） | **PASS** | PID `3092043` 于 `11:38:39` / `11:39:41` / `11:40:43` 连续 3 次采样：`Threads=7`、`TOTAL_FD=13`、`SOCK_FD=3`、`VmRSS=129436 kB`，零增长（注：较 09:07 快照基线 `123,560 kB` 高 `5,876 kB`，但在本轮 124s 采样窗内完全持平；[remote-ac005.txt](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/remote-ac005.txt)）。 |
| **AC-006** CI run `52442062925` 终态 | **PASS** | `status=completed`、`conclusion=success`（`2026-12-29T03:41:11Z`）；`Test` job（`162227275535`）全部步骤通过（[ci-52442062925.json](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/ci-52442062925.json)）。 |

## 探针有效性证明

同一独立探针 `probes/probe_timer_resume.py` 在未修复基线 `f6c96d27377c665070bbdcd244d23328ea72d944` 上执行（`git archive` 临时解包至 `/tmp`，跑完已删除）结果为 **exit code 1（AC-001 FAIL）**：
- `no_false_resumed_log: false`（仍输出 `INFO: Timer manager resumed`）
- `warns_with_timer_start: false`（无 `/timer start` 警告）
- `expired_repeat_not_advanced: false`（`rep_1005` 被推进：`2026-12-29T10:05:00` → `2026-12-30T10:05:00`，日志 `Timer rep_1005 skipped backlog during pause, rescheduled to 2026-12-30 10:05:00`）

证据：[probe-base.json](../acceptance/blackbox-acceptance/2026-12-29-run80-timer-resume-honest-state/evidence/probe-base.json)。

## DEFER 项与边界

1. **远端真机功能验收（AC-008 类）留待部署后复核**：本次候选尚未合并/部署至 `ushare-play-103`，部署后需在只读/低风险条件下确认新进程健康、日志无回归。
2. **定时器保持停止（用户 2026-12-29 11:30 裁定）**：部署完成后**不得**擅自发送 `/timer start`；真实 `/timer start` 触发与整点播歌复核需等待用户显式解除停止裁定后再执行。

## 给部署节点的放行条件

1. 以 PR #627（`41bead7d7bab852436844cb7c76babd3d7ef7781`）合并进 `main` 的最新提交进行部署（若合并后 SHA 变化，确认仅含本 PR 改动）。
2. 部署后确认 `status.json` 中 `business.timers_running` 仍按用户裁定保持 `false`（除非用户另有指令），不得自动拉起定时器。
3. 部署后做只读健康与资源采样复核（Appium 200 / `InChatReady` / `ui_lock=unlocked` / 0 `[E]` 0 Traceback）。
