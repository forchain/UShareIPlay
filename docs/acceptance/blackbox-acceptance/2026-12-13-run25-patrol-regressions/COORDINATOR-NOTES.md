# 协调者备注（run25 黑盒验收）— Outlier/mavis，2026-12-13 01:0x CST

验收方法请严格遵循 `/blackbox-acceptance-gate` skill（本 worker 启动时已通过 `--skill` 加载）。

## 本轮验收对象

| 项 | 值 |
|---|---|
| PR | **#580** https://github.com/forchain/UShareIPlay/pull/580 |
| head 分支 | `fix/run25-patrol-regressions`（base `main`） |
| PR head SHA（开 PR 时） | `8066dd6` |
| CI | `Test` = SUCCESS（5m53s），`mergeStateStatus=CLEAN` |
| 验收 worktree | `/Volumes/Data/orca/workspaces/UShareIPlay/run25-accept`（本地分支 `run25-accept`，**基于 PR head 创建**） |
| 修复报告 | `docs/patrol/run25-fix-report.md`（已随 PR 进入本 worktree） |
| 巡检报告 | `docs/patrol/run25-patrol-report.md`、`docs/patrol/run25-health-report.md`（已在本 worktree） |
| 范围裁定 | `docs/patrol/run25-fix-scope.md`（已在本 worktree） |

## 验收产物怎么提交（重要）

- 本 worktree 的分支是 `run25-accept`，**不是** PR 的 head 分支。
- 验收产物（契约 + 黑盒探针 + execution-report）提交在本 worktree 后，用
  `git push origin HEAD:fix/run25-patrol-regressions` 推到 **PR 的 head 分支**（不是新开 PR）。
- 推完确认：`gh pr view 580 --json headRefOid` 的 SHA 变化、PR 仍为 OPEN、CI 重新跑并通过。
- 不要合并、不要部署、不要删远端分支、不要 force push。

## 验收必须覆盖的三项修复

| 编号 | 修复内容 | 修复方声称的修复前/后对比 | 必须独立验证的点 |
|---|---|---|---|
| **P1** | 座位重扫死循环：单座位探测失败**局部降级** + 可见浮层**清障**（只点渲染在屏上的 X，绝不盲按返回）+ 失败**指数退避**（30s→900s）+ 同一专注人数连续失败 **3 次熔断** | 24h 同一人数重扫尝试 **960 → 3**；循环下游 E/W **≈7700 → ≤24** | ① 熔断**不得**让座位跟踪彻底失效（人数变化能重新开闸）② 清障**不得**误点房间主界面的返回键（一次 back = 退出派对）③ 局部降级**不得**把真实失败吞成成功（`last_rescan_ok` 语义）④ 修复**不得**靠大范围静音/吞异常实现 |
| **P2** | `adbExecTimeout` 20s → 60s（`container.py`） | 20–60s 慢命令触发 `_init_driver` E：**3/24h → 0/24h** | ① 能力确实写入 session（`appium:adbExecTimeout`）② 不得与 #570 的退避重试重复叠加 ③ 不得引入新的超时/挂死路径 |
| **P3** | 在线人数 mismatch WARNING → DEBUG | `[W]` **9 → 0**，同签名 `[D]` 0 → 9 | ① **重试一次 + best-effort 更新名单的行为必须不变**（只降日志级别，不改逻辑）② 不得顺手把其它真实告警降级 |

## 验收方法要求

1. **独立取证**：自己写黑盒探针，用外部可观测结果判定；不要把开发者的单测当作验收证据（可以跑，但那是「回归面」，不是「黑盒」）。
2. **每条 AC 给 pass/fail/deferred + 可核查证据**（命令与实际输出）。
3. **计数对比必须同口径**：与 `docs/patrol/run25-fix-report.md` 用的口径一致（90s 一轮、24h = 960 tick、失败模型「面板按钮不可见、重扫无法落地」）。若你的口径不同，必须写明差异原因。
4. **冒烟覆盖**：座位 1~12 的解析与在座判定、进出房、聊天命令解析、歌单/播放读取、配置加载与 `config.local.yaml` 覆盖生效。
5. **部署后才可验的项**写成 deferred（例如真实房间里的清障效果、真机上的熔断恢复），并写明由部署任务（F）在部署后复核，给出具体的复核口径与判定标准。
6. 结论只能是 `passed` / `partially passed` / `failed`；若 partially passed，逐条写明 deferred 原因与复核责任方。**不要粉饰。**
7. 分档：【已证实】/【推断】/【未验证】。

## 明确不验收 / 不改动的范围

- P4–P7（`react_to_page` / `ensure_synced_on_return` / `drawer_session` / `_toggle`）：修复方判为 P1 下游、未单独改。验收只需确认「P1 修好后它们不再成为刷屏源」，若证明它们有独立触发源，作为观察项写进报告，**不要因此改代码**。
- P8–P13：明确不修（巡检已判定当前构建为 0 或属一次性预期路径）。
- 远端 Appium 进程守护（systemd/supervisor）：属远端运维，PR 声明 out_of_scope，**不要在本 PR 里补**。

## 不得做的事

- 不要合并 PR、不要部署、不要改远端任何文件。
- 不要为了让 AC 通过而修改 `src/` 下的生产代码——发现缺陷就如实记为 failed/观察项，交回协调者。
- 不要 ssh / attach / focus 远端；若需要远端只读证据，只走 `herdr --machine ushare-play-103 pane read/run`。
