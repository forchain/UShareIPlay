# 部署协调者备注（run25）— Outlier/mavis，2026-12-13 01:3x CST

F 任务（squash 合并 + 远端 herdr 面板部署 + 部署后复核）开工前必读。

## 本轮对象

| 项 | 值 |
|---|---|
| PR | **#580** https://github.com/forchain/UShareIPlay/pull/580 |
| head 分支 | `fix/run25-patrol-regressions`，head SHA `86dd702`（含验收产物） |
| 合并前 main | `3d66167`（`docs: 归档 run24 巡检的合并部署与 P5 复核报告`） |
| 验收结论 | **partially passed**（离线 21 条 AC 全过、0 failed；6 条 deferred 交由本任务复核） |
| 修复报告 | `docs/patrol/run25-fix-report.md` |
| 巡检报告 | `docs/patrol/run25-patrol-report.md`、`docs/patrol/run25-health-report.md` |
| 远端 | `tony@192.168.8.103`（herdr machine `ushare-play-103`） |

## 合并前必做

- 本地 main 工作区 `/Volumes/Data/github.com/forchain/UShareIPlay` 已清理干净（只剩未跟踪的 `.commandcode/`，**不要提交它**），`git merge --ff-only origin/main` 不会被未跟踪文件挡住。
- `gh` 账号：远端是 `forchain/UShareIPlay` → `gh auth switch -h github.com -u forchain`，**操作完切回 `OutlierChainer`**（先 `gh auth status` 记录原账号）。
- 合并必须 `--squash`，且合并后 `git rev-list --count 3d66167..origin/main` == **1**。

## 远端部署现状（不要重新判断，照做）

- 远端 HEAD 现为 `d96a8b7`（#579），`git status --short` 有历史遗留的 ` M appium.sh` → **保持原样**，不要 reset/checkout/stash/clean。
- 远端 **Appium 正在跑**：`/bin/bash ./appium.sh` + `node .../appium`，PID 1258755/1258763，起于 `2026-12-13 00:06:34`（本轮巡检 A 重启过）。**不要动 `w1:p1` 面板。**
- 远端 **SharePlay 在跑**：`bash ./run.sh` 1225048 / `uv run ushareiplay` 1225074 / `python …/bin/ushareiplay` 1225077，起于 `2026-12-12 21:11:39`（本轮**没有**重启过它）。
- 部署动作：拉到新提交后，`kill -TERM` 最末那个 python PID（1225077），等 `w1:pB` 回到 shell 提示符，再在 **`w1:pB`** 面板跑 `bash ./run.sh`。
- 面板：`w1:pA`=仓库 shell（pull / 停进程）、`w1:pB`=SharePlay 服务面板（起服务）、`w1:p1`=Appium 面板（**本轮不动**）、`w1:p3`=tail chat.log、`w1:p5`/`w1:pC`=logs 目录。
- 严禁 ssh / attach / `pane focus` / 向面板注入普通文字。

## 部署后复核：必须逐条对照 deferred AC

验收报告里的 6 条 deferred（`execution-report.md` 的 Deferred 清单）全部由本任务复核。**窗口内能验的当场验，验不了的如实写「需 24h 窗口，留待下一轮」**，不要写「通过」。

| AC | 判定标准 | 窗口内可验？ |
|---|---|---|
| AC-P1B4 真机清障 | `座位面板按钮不在页面` / `_toggle 未找到座位面板按钮` 不再每 90s 周期出现；同一专注人数重扫 ≤3 次 | 可（若 30min 内不再出现即符合；出现过 1 次不构成失败） |
| AC-P1C5 真机熔断恢复 | 同一人数最多 3 次重扫；人数变化后重新出现重扫且座位快照与实际一致，**不出现「永久不跟踪」** | 部分（需人数变化事件；无事件则如实写「本窗口未观察到人数变化，留待 24h」） |
| AC-P2B 真实 adb 超时 | `_init_driver` E 计数由基线 3/24h → 0/24h；Appium 无 `uncaughtException` 退出 | 可（窗口内 `_init_driver` E = 0；无法证明未来 24h 不发生 → 写「窗口内 0，24h 需下一轮」） |
| AC-P3C mismatch WARNING | `_do_refresh_online_users` 同签名 `[W]` = 0；对应 `[D]` ≥9 | 可（`[W]`=0 即达标） |
| AC-REG3 chat 回声回归 | chat.log 重复率、跨路径回声对数；run24 行为无回退 | 可（按 run24 部署报告 §4.1 同口径算） |
| AC-SMOKE6 真机冒烟 | 12 座快照正确、进出房成功、歌单首曲/播放状态读取正确 | 部分（从部署后日志判断；无法交互验证的写「仅从日志确认 X，交互部分留待下一轮」） |

**观察窗口**：新进程起 → **至少 30 分钟**，且**必须跨一个整点边界**（本轮部署时间若接近整点就顺延到跨过整点后 30 分钟）。整点边界是 #579 证明有效的那条口径。

**部署后同口径指标**（与 `docs/patrol/run25-fix-report.md` / run24 部署报告 §4.1 对齐）：服务日志 `[W]`/`[E]`/`Traceback` 计数；chat.log 记录数/去重/重复率；跨路径回声对（release 后 ≤90s 且 dt>0）；同秒 dt=0 对；>600s 远距回读；每条被修签名的次数（P1 下游 6 条、P3 一条）。

## 报告与归档

- 写 `docs/patrol/run25-deploy-report.md`：合并 SHA、PR 号、远端新 PID 与启动时间、日志轮转前后文件名、部署前/后指标对比表、**逐条 deferred AC 的复核结论**、结论与残留、剩余待 24h 复核的项。
- 部署报告是在 squash 合并**之后**产出的，它需要单独进主干：写好后提交一条 docs 提交并 `git push origin main`（**不要 force push**，不要改写已合并历史）。这条由 G 任务做，F 只需把报告写好留在工作区。

## 不得做的事

- 不要改远端 `appium.sh`（进程守护属远端运维，PR 已声明 out_of_scope）。
- 不要 force push、不要删远端分支、不要合并验收分支。
- 不要把「窗口内没看到问题」写成「已彻底修复」。
