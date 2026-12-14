# run31 (#583) 收尾清理报告

- Run id：`run_c4d81191d64a`；收尾 task：`task_5911cb3f1661`；dispatch：`ctx_92d4ce639e87`；terminal：`term_f88fdf74-829d-4a2e-9a15-a13e8943b003`。
- 时间基准：本地 `2026-12-14 11:49:07 CST`；远端只读快照 `2026-12-14 11:48:37 CST`。
- 主工作区：`/Volumes/Data/github.com/forchain/UShareIPlay`（`main`）。
- 远端：`tony@192.168.8.103`（herdr machine `ushare-play-103`）。全部远端操作只经 `herdr --machine ushare-play-103 pane run/read/list` 只读取证；未 ssh、未 attach、未 focus、未 server stop、未改远端文件、未重启进程、未改动 `w1:p1`（Appium）。
- 推送账号：`origin` = `https://github.com/forchain/UShareIPlay`；临时 `gh auth switch -h github.com -u forchain` 后用 `git -c credential.helper='!gh auth git-credential'` 推送，完成后已切回 `OutlierChainer` 并经 `gh api user` 复核。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 报告归档 | **已完成**：`run31-deploy583-report.md` 以提交 `bc0bf39`（`docs: 归档 #583 修复、验收与部署报告`）推送到 `origin/main`；`run31-fix583-report.md`、`run31-accept583-report.md` **已随 PR #586 squash 提交 `540da84` 进入 main**（复核见 §1）。 |
| 推送一致性 | **HEAD = origin/main = `bc0bf39`**（本地与远端一致）。 |
| worktree | **已删除两个**：`run31-fix583`、`run31-accept583`；`git worktree list` 仅剩主工作区；`git worktree prune` 无输出。 |
| 分支 | **保留** `fix/run31-n3-backfill-duplicate`、`accept/pr586`（历史分支未删）。 |
| agent 终端 | **三个 dispatch 已释放**：`ctx_4fc99debec27`（修复）、`ctx_021b0c542e9c`（验收）、`ctx_8e18b0aacf64`（部署）；本 Run 仅剩本收尾 worker 为 `liveness=live`。 |
| 远端终态 | **服务运行中**：HEAD `540da846`；三件套 `1732114/1732140/1732143`；Appium `1707058` 未重启；adb 两台 `device`；主日志 `[W]`=0 / `[E]`=0 / `Traceback`=0；未暂停。 |
| 遗留项 | 真机时延、24h `chat.log` soak、屏幕层渲染候选根因【未验证】；#584 soak 待后续；P2 运维守护缺口未处理；两条历史分支保留。 |

---

## 1. 报告归档到 main

### 1.1 关键发现（任务书前提与实际不一致，据实记录）

任务书前提为「三份报告均未提交」。经 `git ls-files` / `git log` 复核：

- `docs/patrol/run31-fix583-report.md`、`docs/patrol/run31-accept583-report.md` **已在 main 的 `540da84`（PR #586 squash）中**，并非未提交。两份文件内容与两个 worktree 中的副本逐一核对一致（`diff` 无差异）。
- 仅 `docs/patrol/run31-deploy583-report.md` 处于未提交状态。

因此本次归档提交只新增 1 个文件（deploy 报告）；fix/accept 两份 `git add` 为 no-op。校验证据：

```text
$ shasum docs/patrol/run31-fix583-report.md /Volumes/Data/orca/workspaces/UShareIPlay/run31-fix583/docs/patrol/run31-fix583-report.md
8818d39cdda1a31dfbe09365e1ad0fad9f6180f4  docs/patrol/run31-fix583-report.md
8818d39cdda1a31dfbe09365e1ad0fad9f6180f4  /Volumes/.../run31-fix583/docs/patrol/run31-fix583-report.md

$ shasum docs/patrol/run31-accept583-report.md /Volumes/Data/orca/workspaces/UShareIPlay/run31-accept583/docs/patrol/run31-accept583-report.md
585236354f285bbed73cce00311dbcfcb38da820  docs/patrol/run31-accept583-report.md
585236354f285bbed73cce00311dbcfcb38da820  /Volumes/.../run31-accept583/docs/patrol/run31-accept583-report.md

$ shasum docs/patrol/run31-deploy583-report.md
498a46e08fcf39bf51b994e2f0edba1533d0170c  docs/patrol/run31-deploy583-report.md
```

> 说明：`run31-deploy583-report.md` §1.1 记述的源 shasum（`ed492a64…`/`64d9313d…`）为并入 PR 时的历史版本值；当前三份文件的现行 shasum 以上方命令输出为准，`diff` 显示主工作区与 worktree 内容完全一致。未改动报告正文。

### 1.2 提交与推送

- 暂存：**只**显式 `git add docs/patrol/run31-fix583-report.md docs/patrol/run31-accept583-report.md docs/patrol/run31-deploy583-report.md`（未 `git add -A`/`.`）。
- 提交：`bc0bf39 docs: 归档 #583 修复、验收与部署报告`（`1 file changed, 117 insertions(+)`，即 deploy 报告）。
- 推送：`gh auth switch -h github.com -u forchain` → `git -c credential.helper='!gh auth git-credential' push origin main`（`540da84..bc0bf39  main -> main`）→ 切回 `gh auth switch -h github.com -u OutlierChainer` → `gh api user` = `OutlierChainer`。
- 一致性：`git rev-parse --short HEAD` = `git rev-parse --short origin/main` = **`bc0bf39`**。

```text
$ git log --oneline -3
bc0bf39 docs: 归档 #583 修复、验收与部署报告
540da84 fix(run31): 补漏路径补上对称回声检查，消除系统公告同批重复落盘 (#583) (#586)
bdaa88c docs: 回填 run33 收尾报告推送输出与一致性
```

---

## 2. worktree 清理

删除前逐一核对 `git -C <path> status --short`：

- `run31-fix583`：仅 `?? .commandcode/` → 清掉后 `git worktree remove` 成功。
- `run31-accept583`：`?? .commandcode/` + `?? docs/acceptance/blackbox-acceptance/2026-12-14-run31-n3-acceptance/`（13 文件）+ `?? docs/patrol/run31-accept583-report.md`。这些未跟踪产物**均已存在于 main**：验收目录 `diff -r` 与 main 完全一致（`ACCEPTANCE IDENTICAL`），报告已 tracked（sha 与 main 一致）。清掉 `.commandcode/` 后，对重复的未跟踪产物使用 `git worktree remove --force`（内容已确认在 main，安全）。

```text
$ git worktree remove /Volumes/Data/orca/workspaces/UShareIPlay/run31-fix583      # ok
$ git worktree remove --force /Volumes/Data/orca/workspaces/UShareIPlay/run31-accept583  # ok
$ git worktree prune -v        # 无输出（无可 prune 项）
$ git worktree list
/Volumes/Data/github.com/forchain/UShareIPlay bc0bf39 [main]
$ ls -d /Volumes/Data/orca/workspaces/UShareIPlay/run31-*  # 无 run31-* 目录
```

- 分支保留：`git branch --list 'fix/run31-n3-backfill-duplicate' 'accept/pr586'` 均存在，**未删**（历史分支按既有硬约束保留）。
- 结论：**分支保留、worktree 已删**。

---

## 3. agent 关闭情况

`orca orchestration worker-list --environment local` 定位本轮 #583 链三个 dispatch 并逐一 `worker-release`：

```text
$ orca orchestration worker-release --dispatch ctx_4fc99debec27   # 修复 worker
dispatchId=ctx_4fc99debec27 state=released processAction=closed_exited_terminal
$ orca orchestration worker-release --dispatch ctx_021b0c542e9c   # 黑盒验收 worker
dispatchId=ctx_021b0c542e9c state=released processAction=closed_exited_terminal
$ orca orchestration worker-release --dispatch ctx_8e18b0aacf64   # 部署 worker
dispatchId=ctx_8e18b0aacf64 state=already_released processAction=none
```

- 修复 `ctx_4fc99debec27`、验收 `ctx_021b0c542e9c`：原为 `succeeded / liveness=unverifiable / terminalState=retained`，本次均 `state=released`（终端 `closed_exited_terminal`）。
- 部署 `ctx_8e18b0aacf64`：释放前已为 `succeeded / liveness=exited / terminalState=released`，本次返回 `already_released`（无进程可回收）。
- 收尾后复查：`worker-list` 过滤 `liveness=live` = **1**，即本收尾 worker `ctx_92d4ce639e87`（本任务）；本 Run 无其它 `liveness=live` 残留。

> 补充：`worker-list` 中尚有大量历史轮次（run19–run33）`succeeded/unverifiable/retained` 或 `exited/released` 的 dispatch，均不属本轮 #583 链，**未动**。

---

## 4. 最终核对（远端只读 + 本地）

### 4.1 远端（`herdr --machine ushare-play-103 pane run/read w1:p9`，快照 `2026-12-14 11:48:37 CST`）

```text
=== HEAD ===        540da846
=== STATUS ===       M appium.sh
                    ?? 260
                    ?? 300
=== PROC_TRIPLE ===  1732114 bash ./run.sh
                     1732140 uv run ushareiplay
                     1732143 …/.venv/bin/python3 …/.venv/bin/ushareiplay
=== APPIUM ===       1707058 /bin/bash ./appium.sh
=== ADB ===          emulator-5554          device …
                     goldens-galaxy-note9.tail70818.ts.net:5555 device …
=== W / E / TB ===   0 / 0 / 0
=== TAIL ===         12-14 11:47:26 [I]send_playing_message:123 - Hidden "I Quit Drinking …"
=== PAUSED ===       0
=== NOW / LOGM ===   2026-12-14T11:48:37 / log mtime 2026-12-14 11:47:26.251 +0800
```

- 远端 HEAD **`540da846`** == 部署 SHA `540da8465295e50b99914aea4e28c86e4f79b634`（远端部署检出未拉取后续 docs 提交 `bc0bf39`，属预期：部署钉在代码提交，docs 提交不影响运行）。
- `git status --short` 仅历史遗留 ` M appium.sh` 与未跟踪 `260`/`300`（cookie 文件），原样保留，未 reset/checkout/stash/clean。
- 三件套 PID `1732114/1732140/1732143` 与部署报告一致；Appium **`1707058` 未重启**。
- adb 两台均 `device`。
- 主日志末行 `12-14 11:47:26`，与快照时刻 `11:48:37` 差约 **71s**（空闲期低写入属正常，非停机）；`paused by` 计数 `0`，**未暂停**。
- 服务确实在运行 → **未执行任何恢复动作**，未向 `w1:pB` 注入 `bash ./run.sh`，未动 `w1:p1` 的 Appium。

### 4.2 本地

```text
$ git status --short
?? .commandcode/              # 仅历史未跟踪项

$ git rev-parse --short HEAD && git rev-parse --short origin/main
bc0bf39
bc0bf39

$ git worktree list
/Volumes/Data/github.com/forchain/UShareIPlay bc0bf39 [main]

$ git branch --list 'fix/run31-n3-backfill-duplicate' 'accept/pr586'
  accept/pr586
  fix/run31-n3-backfill-duplicate
```

`gh auth status` 活跃账号 = `OutlierChainer`（已切回）；`gh api user` = `OutlierChainer`。

---

## 5. 遗留与未验证项

1. **真机时延 / 24h `chat.log` soak / 屏幕层渲染候选根因**：三条仍【未验证】。部署后仅做即时复核，未做端到端时延测量与 24h 同批系统公告落盘统计；屏幕层渲染候选根因未复现证据。详见 `docs/patrol/run31-accept583-report.md` §0/§4 与 `docs/patrol/run31-deploy583-report.md` §5。
2. **#584 的回归与 soak**：待后续巡检积累样本。已有报告交叉引用（**不重抄**）：
   - `docs/patrol/run32-fix-report.md`（#584 修复）
   - `docs/patrol/run33-patrol-report.md`（#584/#585 段对账、P4 整点重试 W）
   - `docs/patrol/run33-cleanup-report.md`（run33 收尾与 #584 soak 待办）
3. **P2 运维守护缺口**：外部设备掉线（adb/Tailscale）触发 `_init_driver` 失败停机、`appium.sh`/`run.sh` 无守护自动拉起 —— 仍待处理，非本轮代码范围。
4. **历史分支保留说明**：`fix/run31-n3-backfill-duplicate`、`accept/pr586` 按硬约束**保留未删**（对应 worktree 已删）。
5. **远端历史遗留**：` M appium.sh` 与未跟踪 `260`/`300` cookie 文件原样保留（未提交/未清理）。
6. **gh 账号已复原**：推送临时切换到 `forchain`，已切回默认 `OutlierChainer` 并用 `gh api user` 复核。

---

## 6. 边界遵守

- 未改 `src/`、未改测试、未新建 PR、未动任何 issue（#583 保持 CLOSED）、未重启 Appium、未改远端 `appium.sh`、未删分支、未 force push。
- 未删除其它轮次的 worktree 或分支；未动 `w1:p1`/`w1:pB`。
- 本报告由收尾节点落盘，**本次不提交**（归档时机由协调者决定）。
