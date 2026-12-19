# Acceptance Contract — run61 巡检六项 P2 修复（PR #601）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-20
- workflow_id: run61-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/
- source_contract: 用户任务书（Orca brief，run61-accept / task `task_17ff0ebddfcf` / dispatch `ctx_2c641c273b41`，run id `run61`）+ run61 巡检报告 §6.2/§7.2（判定 A）与 §8（下一轮关注点）+ run61 修复报告 §1/§2/§4
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run61 巡检判定 A（进入修复链）的六项 P2 缺陷经 run61-fix 修复（PR #601，分支 `fix/run61-patrol-p2`，代码提交 `e097b0d` + 报告提交 `da36951`）后，验收节点独立确认：
  1. **P2-A 手势降级 / 暂停守卫 / 锚点归一**：`_perform_swipe` 对 W3C `InvalidElementStateException` 记 WARNING 返回 False（不再输出整段 Python Traceback/E）；`scroll_container_until_element` 在运行时暂停时不调用 `driver.swipe`、记录 INFO 并中止；`normalize_match=True` 按空白折叠匹配（默认仍精确匹配）。
  2. **P2-B 邀请 stale 重试 / 收起无面板不刷 W**：`SeatInviteDriver.click_invite` 遇到 stale 句柄时按昵称重新定位行再点一次（最多一次重试），重试仍失败记 W 返回 False；座位面板按钮不在页面时，`collapse` 目标记 DEBUG（`expand` 目标仍 WARNING）。
  3. **P2-C 输入框入口重试**：`send_message` 首次等不到 `input_box_entry` 时先收聊天窗再等一次；仍失败记 WARNING（`after one retry`）并返回可恢复错误；暂停期直接返回 paused 错误且不等待入口。
  4. **P2-D resume 后 `switch_to_app` 重试**：driver 重初始化成功后 `KeyActions.switch_to_app` 自动重试一次并返回 True（`recovery.retry`），不再以 `retry=False` 返回 None 导致 `/recommend off` silent 失败。
  5. **P2-E QQ 音乐搜索入口回退**：`query_music` 在 `home_nav` 等不到 `search_entry` 时先点 `search_box` 进搜索页再以 `quiet=True` 等一次；仍失败记 WARNING `Search entry not found on QQ Music home page` 并返回 None；正常路径不变。
  6. **P2-F 补漏锚点归一 + 账本保留**：`_scan_missed_history` 以 `normalize_match=True` 滚动；锚点未找到时保留 `_backfilled` 账本并记 INFO（不再清空）。
  7. 修复后单测无回归、lint 无新增、PR CI 通过；squash 合并为 1 个提交并自动 tag/release（不手工打 tag）；herdr 面板部署到远端 `ushare-play-103`；部署后只读快照与主干冒烟（启动/登录/房间/座位/消息/定时器）健康；归档与清理完成。
- Why this matters: 当前生产构建 #600（`db32b83`）自 2026-12-19 22:13 运行以来持续出现：`_perform_swipe` E+Traceback（`Error performing swipe`=1，`InvalidElementStateException`）；邀请入座 E（`invite_user_to_seat`，含 `StaleObjectException` 与 `Read timed out`）；`send_message:157` E（`cannot find input box entry`=1）；`driver.reinit` 后 `/recommend off` `Failed to switch to Soul app`=1；`sweep` 达到最大滑动次数（5 次）；以及 #599 段 21:00 Timer playlist 双试失败（`Search entry not found`=2、`Failed to query music in playlist`=2）。这些是当前构建可观测行为异常，需要独立验收后部署并把真机再触发时序与残留风险如实记录。
- Required completion date/context: run61（2026-12-20 CST）黑盒验收 → squash 合并 PR #601 → herdr 部署 → 部署后快照/冒烟 → 归档与清理 → worker_done。

## Scope
- In scope:
  - 独立黑盒探针 `probes/probe_run61_accept.py`（本节点自写，不复用 run61-fix 新增测试）：仅从公开入口驱动被测构建（`GestureHandler.swipe()/scroll_container_until_element()`、`SeatInviteDriver.find_row()/click_invite()`、`SeatPanelDriver.expand()/collapse()`、`SoulHandler.send_message()`、`KeyActions.switch_to_app()`、`QQMusicHandler.query_music()`、`MessageManager._scan_missed_history()`），覆盖 P2-A~F 核心行为与负向控制；**候选（fix worktree `da36951` / 代码提交 `e097b0d`）应全过，修复前基线（主工作区 main `fd7a0b5`）核心探针应失败**。
  - 修复前生产构建基线（远端 #600 `db32b83`，尚未部署）：只读快照（HEAD/进程/Appium/adb/日志/events/status/room_state）+ 独立日志签名计数探针（`evidence/pre-deploy-snap.txt`、`evidence/baseline-external-probe.txt`）。
  - PR #601 修改测试 + 相关既有测试 + 全量 `pytest`（0 failed）；改动 7 个源文件 + 9 个测试文件 `ruff check --select F,E9` 与基线对比无新增。
  - PR #601 CI 通过；`gh pr merge 601 --squash --delete-branch` 为单一 squash 提交；核对 PR / mergeCommit / `origin/main` / 合并前只多 1 个提交 / PR head 树 diff 为空；确认自动 tag/release（不手工打 tag）。
  - herdr `ushare-play-103` 面板部署：只读预检（Appium 健康则**不重启 Appium**）→ 仓库 shell 面板 `w1:pA` `git fetch && git pull --ff-only origin main` → SharePlay 服务面板 `w1:pB` 停旧起新（`bash ./run.sh`）→ 部署后 ≥2 次只读快照。
  - 部署后快照记录：远端 HEAD、SharePlay PID/启动时间、Appium HTTP 200/ready、adb 设备、主日志末行时间戳/推进、W·E·Traceback 计数、`status.json`（`timers_running`、`ui_lock`、`queue_size`、`party_id_*`）、`data/room_state.json` 是否未变、启动标记（`logger 设置完成`、`Loaded 33 timers`、`Timer manager started`、`Room verified at startup`）。
  - 部署后主干冒烟（只读日志/事件观察，不投递 `:` 命令）：启动/登录、房间、座位、消息/命令链路、定时器状态；P2 真机再触发属事件驱动/偶发（下一次 `!stop` 中断扫描、下一次用户进房 auto-invite、下一次用户返回 greet、下一次 `!stop` resume、下一次整点 playlist/keyword、下一次 chat_backfill 锚点），窗口内无样本时如实标注 **DEFER** 与残留风险；部署后若观察到同类缺陷复发如实记录。
  - issue 巡检：`gh issue list` 两查询原始输出 `[]`（本轮无 issue，不关闭/不造 issue）。
  - 归档：`docs/acceptance/blackbox-acceptance/2026-12-20-run61-patrol-p2/**`、`docs/patrol/run61-deploy-report.md`、`docs/patrol/run61-cleanup-report.md`（巡检两份报告已在主工作区；`run61-fix-report.md` 随 squash 合并进入 main）；单个 docs 提交 push `origin/main`；不含产品代码/测试/配置/`.commandcode/`。
  - 清理：复制 `run61-fix-report.md` 到主工作区并核对 sha256；删除 `run61-fix` worktree（`git worktree remove --force`）；删除修复分支 `fix/run61-patrol-p2` + 占位分支 `run61-fix`（如存在）；关闭上游 patrol（`ctx_6777583c8963`）与 fix（`ctx_b4e7038383ba`）agent（发送退出提示 + `worker-stop` 兜底），记录 worker-list；worktree 与分支列表无 run61 残留；远端遗留物保持原样。
- Out of scope / Non-goals:
  - 修改产品代码/测试/配置（验收节点只读，仅写 docs 产物与报告）。
  - 清理远端遗留物（`M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`；重启健康 Appium；向机器人投递 `:` 或 `/` 命令。
  - 强制复现事件驱动/偶发真机故障（`!stop` 中断扫描、用户进房 auto-invite、`!stop` resume、整点 playlist 派生、chat_backfill 锚点丢失）；不伪造复现。
  - P3 观察项（`get_element_text` W×7、事件驱动瞬态 W、`play_mode_key` drift、`Online users count mismatch`）与 run59/60 验证项（礼物重排回声、stale click、#600 P2-A/P2-B 真机分支、#598 timeout/backoff、run54 #1、#596 markers、脚本化 E2E）不在本轮修复范围。

## Roles
- User: 通过 Orca 任务书授予验收契约、合并、部署、归档与清理授权（yolo / bypass 免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run61-accept，task `task_17ff0ebddfcf` / dispatch `ctx_2c641c273b41`）。
- Development Agent: 上游 `run61-fix`（task `task_ef31a7df571b` / dispatch `ctx_b4e7038383ba`），交付 PR #601（分支 `fix/run61-patrol-p2`，代码提交 `e097b0d` + 报告提交 `da36951`）。
- Patrol Agent: 上游 `run61-patrol`（task `task_5c3e75504292` / dispatch `ctx_6777583c8963`），判定 A，报告 `docs/patrol/run61-patrol-report.md`。
- Isolation note: 单 worker 节点（任务书要求不派子代理）→ 子代理隔离不可用，采用单节点降级黑盒模式：独立于 fix 自述重新采集证据（自写探针、自跑测试、独立远端快照/日志探针），不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `fd7a0b5`）；fix worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run61-fix`（`fix/run61-patrol-p2` @ `da36951`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `db32b83` = #600），日志 `/home/tony/github.com/forchain/logs`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据；`config.local.yaml` 仅 grep 读取。
- External systems: GitHub PR #601 / CI / tag-release workflow；远端 Appium（`http://127.0.0.1:4723/status`）；herdr 面板 `w1:pA`（仓库 shell，部署脚本目标）、`w1:pB`（SharePlay 服务）、`w1:p1`（Appium）。
- Data access: 本地 git/pytest/gh；远端只读日志、events.jsonl、status.json、room_state.json、ps、curl、adb。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启健康 Appium；不 kill -9；不投递任何机器人命令；不碰远端遗留物与 `.commandcode/`；脚本 base64 上传后 `bash`/`python3` 执行；`w1:p9` 禁止注入。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-P2A | P2-A 手势降级 / 暂停守卫 / 空白折叠匹配 | 独立探针：`InvalidElementStateException` 只 W 无 E/Traceback；暂停扫描 0 swipe + INFO；`normalize_match=True` 折叠匹配；默认精确匹配负向控制。候选 4/4 过、基线 3 核心例失败 | `probes/probe_run61_accept.py`、`evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | passed |
| AC-P2B | P2-B 邀请 stale 重试 / 收起无面板不刷 W | 独立探针：stale 后重定位重试成功；重试仍失败最多 2 次点击；正常单点；`collapse` 无按钮 DEBUG（无 W）；`expand` 仍 WARNING。候选 4/4 过、基线 3 核心例失败 | 同上 | passed |
| AC-P2C | P2-C `send_message` 输入框入口重试 | 独立探针：首次缺入口收窗+再等成功；仍失败 W+可恢复错误；暂停期不等待。候选 3/3 过、基线 2 核心例失败 | 同上 | passed |
| AC-P2D | P2-D `switch_to_app` 恢复后重试 | 独立探针：activate 失败→reinit→重试成功（True、2 次激活、recovery.retry）；正常单次激活。候选 2/2 过、基线 1 核心例失败 | 同上 | passed |
| AC-P2E | P2-E QQ 音乐搜索入口回退 | 独立探针：`search_entry` 缺→点 `search_box`→二次等待成功；双失败 W；正常直入否定控制。候选 3/3 过、基线 2 核心例失败 | 同上 | passed |
| AC-P2F | P2-F 补漏锚点归一 + 账本保留 | 独立探针：`_scan_missed_history` 传 `normalize_match=True`、锚点丢失保留账本 + INFO、返回 None；找到路径回底否定控制。候选 2/2 过、基线 1 核心例失败 | 同上 | passed |
| AC-TESTS | PR 修改测试 + 相关既有测试全绿 | 10 个测试文件 `pytest -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | passed（212 passed in 43.06s） |
| AC-FULL | 全量单测回归 | `pytest tests/ -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | passed（3342 passed in 316.90s） |
| AC-LINT | 静态检查无新增 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 7 源 + 9 测试：候选 ≤ 基线，均为既有告警，改动行无新增 | `evidence/ruff.txt` | passed（候选 18 / 基线 20） |
| AC-CI | PR #601 CI 通过 | `gh pr checks 601` → Test pass；`gh pr view 601` → CLEAN / MERGEABLE | `evidence/pr-ci.txt` | passed（Test pass 5m56s） |
| AC-MERGE | squash 合并为单一提交 + 自动 tag/release | `gh pr merge 601 --squash --delete-branch` → MERGED；mergeCommit = `origin/main`；相对合并前新增提交数 = 1；`da36951`/`e097b0d` 与合并后树 diff 为空；自动 tag/release 结果（不手工打 tag） | `evidence/merge-result.txt`、`evidence/tag-release.txt`、`run61-deploy-report.md` | passed（a9b5efe；1 commit；树 diff 空；tag/release v0.351.2） |
| AC-DEPLOY | herdr 面板部署 + 部署后快照 | 远端 `w1:pA` `git fetch && git pull --ff-only origin main` 到新 HEAD；Appium 预检 200/ready 不重启；`w1:pB` 停旧 → `bash ./run.sh` 起新；≥2 次部署后快照：HEAD=新 SHA、新 PID/启动时间、Appium 200/ready（PID 未变）、adb 双设备、主日志推进、W/E/TB、`status.json`、`room_state.json` | `evidence/pre-deploy-snap.txt`、`evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap1/2/3.txt` | passed（新 PIDs 3610524/3610552/3610555；Appium 未重启；3 次快照；W/E/TB=0） |
| AC-SMOKE | 部署后真机启动/主干冒烟 | 启动标记（`logger 设置完成`、`Loaded 33 timers`、`Timer manager started`、`Room verified at startup`）；`state.ready` 持续推进；`state.snapshot` 锚点含 `message_content`；`status.json` `InChatReady`/`ui_lock`/`queue_size`/`timers_running`；无新增周期性 W/E/TB、无 `Application stopped` | `evidence/post-deploy-snap1/2/3.txt`、`evidence/post-deploy-probe1/2.txt`、`run61-deploy-report.md` | passed（state.ready=76；76 快照全含 message_content；/seat 业务拒绝 silent INFO；timers_running=true） |
| AC-LIVE | 真机复验 P2-A~F（基线 vs 部署后观察窗） | 修复前生产基线（#600）：`Error performing swipe`=1、`cannot find input box entry`=1、`Failed to switch to Soul app`=1、`达到最大滑动次数`=5、`未找到座位面板按钮`=6、`Driver reinitialized`=3、`request_timeout`=1；#599 段 `Search entry not found`=2；新修复 marker 全 0。部署后观察窗核对各旧签名与新 marker；事件驱动/偶发无样本时标注 **DEFER** 与残留风险 | `evidence/pre-deploy-snap.txt`、`evidence/baseline-external-probe.txt`、`evidence/post-deploy-probe1/2.txt`、`run61-deploy-report.md` §4 | **DEFER**（基线复现；观察窗旧签名/新 marker 均 0、无触发样本） |
| AC-ISSUE | issue 巡检 | 两个 `gh issue list --json` 查询均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | passed（两查询 `[]`） |
| AC-CLEANUP | 收尾清理与归档 | 单个 docs 提交（仅 docs，不含 `.commandcode/`）push `origin/main`；`run61-fix` worktree 与 `fix/run61-patrol-p2`/`run61-fix` 分支删除；上游 patrol（`ctx_6777583c8963`）与 fix（`ctx_b4e7038383ba`）dispatch 退出/停止并记录 worker-list；远端遗留物只读确认未变 | `run61-cleanup-report.md`、`evidence/cleanup-check.txt`、`evidence/worker-list.txt` | passed |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 任一 AC-P2A..P2F/TESTS/FULL/LINT/CI 失败 → 验收 FAIL，停止合并/部署；不自行改代码。
- 部署阶段 adb 不可用 → 立即终止部署并保留原服务状态（blocker 记录）；Appium 不健康时按任务书先建链再在 Appium 面板恢复，建不起来即终止并报告。
- 真机 P2 复发项无样本：不降低探针判据，按契约标注 DEFER 并写入残留风险；若部署后观察到同类缺陷复发（如暂停中仍 `Error performing swipe` Traceback、邀请 stale 未重试即 E、send_message 仍 E、reinit 后仍 `Failed to switch to Soul app`、双试 `Search entry not found`、`sweep` 锚点未找到且账本被清空），如实写入验收报告并评估是否影响 PASS 判定。

## Review
- Reviewed by User: 任务书 yolo / bypass 免审批授权（验收通过后 squash 合并/部署/归档/清理）。
- Approved version/date: v1.0 / 2026-12-20 01:30 CST
- Change history: v1.0 初版。
