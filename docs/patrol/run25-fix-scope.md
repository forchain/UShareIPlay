# run25 协调者修复范围裁定（Outlier/mavis，2026-12-13 00:3x CST）

依据：`docs/patrol/run25-patrol-report.md` §8 待修清单 + §11 摘要；用户规则「warning 不停出现 = 出问题 = 必须修复」。
本文件是**本轮修复的唯一范围界定**，修复 worker 必须以此为准，不得扩大范围。

## 必须修（进入本轮 PR）

| 编号 | 范围 | 要求 |
|---|---|---|
| **P1** | 座位面板/重扫失败死循环（约 90s 一轮，E/W 刷屏，当前仍活跃） | 先用 `/systematic-debugging` 定位根因再改。要求：**局部降级**（单个座位头像卡失败不得中断整轮重扫）+ **清障**（面板按钮不在页面时先关闭遮挡层再重试）+ **背离熔断/退避**（`focus_count=5, known_seated=0` 不得无限触发重扫）。同时给出修复前/后同口径计数对比。 |
| **P2** | Appium `adbExec` 20s 超时 → `uncaughtException` → 进程退出、无守护，导致停摆约 1 小时 | 在**本仓库内**修客户端侧：`container.py:421` 初始化失败的处理（重试/退避、不得把瞬时故障当致命）、必要时调高 `adbExecTimeout` 能力或对 `getprop` 加重试。**先查清 `758a076 fix(restart): retry with backoff when Appium is unreachable (#570)` 已有什么、缺什么**，别重复造。远端 `appium.sh` 的进程守护属远端运维，不在本轮代码范围——在报告里写清「out_of_scope + 建议」，不要为此改远端文件。 |
| **P3** | `_do_refresh_online_users - Online users count mismatch … Retrying once`（24h 9 次，自愈型但仍是周期性 WARNING） | 先判定是「默认在线列表延迟/隐藏成员」的正常探测差异还是真实抓取错位。**若是正常路径**，按 AGENTS.md《Logging Policy》把这条周期性 WARNING 降到与事实相称的级别（INFO/DEBUG）并保留重试；**若是真实缺陷**，修抓取逻辑。两种改法都必须给修复前/后 24h `[W]` 计数对比。 |

## 随 P1 一并复查（P4–P7）

`react_to_page No events triggered` / `ensure_synced_on_return 房间档未落地` / `drawer_session 打不开在线用户抽屉` / `_toggle 未找到座位面板按钮` —— 巡检判定它们是 P1 的下游症状。

- **先用 P1 的修复验证它们是否随之消失**（离线探针能验证多少就验证多少）。
- **如果某条在 P1 修复后仍是独立问题**，再单独处理，并单独给计数对比；**不得**因为「反正它在刷」就顺手一起改。
- 若无法证明与 P1 的因果关系，**如实写进修复报告的「未修项及原因」**，不要改。

## 明确不修（不要动）

P8（`room_name_in_dialog`，#579 已降 DEBUG）、P9（`play_mode_key drift`，#579 已修）、P10（`_read_playlist_items` / `Playing indicator`，#576/#577 已修）、P11（sweep 上限 / No occupant / 派对关闭 等低频预期项）、P12（`confirm_seat` 2 次，旧构建）、P13（`send_message` / `accompany_user` 各 1 次）。

理由：当前构建均为 0 或属一次性预期路径；改动它们属于越界（Surgical Changes 铁律）。

## 工作区与环境约定

- 本轮工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run25-fix`（Orca 管理的独立 worktree，base = `origin/main` @ `3d66167`）。
- 分支名当前是 `run25-fix`，**必须改名**为符合 AGENTS.md §2 的 `<type>/<slug>`：建议 `fix/run25-seat-panel-deadloop`（若 P2/P3 也改，改为 `fix/run25-patrol-regressions`）。改完 `git branch -m`。
- 开工前跑 `scripts/init_worktree.sh`（同步 main、rebase、链接 `config.local.yaml` 与 `.codegraph`）。
- 本 worktree **没有 `.venv`**：主工作区有 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv`。跑测试用 `uv run --project /Volumes/Data/github.com/forchain/UShareIPlay pytest ...`，或先按 `run.sh` 的做法把主工作区的 `.venv` 软链过来再跑 `.venv/bin/pytest`。**不要**在 worktree 里新建独立 venv（费时且与 run.sh 行为不一致）。
- `docs/patrol/run25-health-report.md`、`docs/patrol/run25-patrol-report.md`、本文件已由协调者放进本 worktree，**不要重复拷贝**；修复报告新写 `docs/patrol/run25-fix-report.md`。

## 交付门槛

1. 每项改动都有「修复前 / 修复后同口径计数对比」。
2. 全量 `pytest` 无 failed，给出通过/失败/跳过数。
3. `docs/patrol/run25-fix-report.md` 写清每项的「现象 → 根因 → 改法 → 计数对比 → 文件 → 测试」+ 未修项及原因。
4. P1 的修复要能解释「为什么它之前会无限循环」，而不只是「把异常吞了」。
