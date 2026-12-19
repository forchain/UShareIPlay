# Acceptance Contract — run59 巡检三项 P2 修复（PR #599：礼物重排回声 / 点击 stale / 聊天窗收尾）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-19
- workflow_id: run59-patrol-p2
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-19-run59-patrol-p2/
- source_contract: 用户任务书（Orca brief，run59-accept / task_200d4fe14b54 / dispatch ctx_7e3554327e2c）+ 协调者补充邮件（msg_6dfb5d4c173e：PR #599、验收重点、收尾要求）+ run59 巡检报告 §6.2/§7.2（判定 A）与 §8（下一轮关注点）
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-19-run59-patrol-p2/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: run59 巡检判定 A（进入修复链）的三项 P2 缺陷经 run59-fix 修复（PR #599）后，验收节点独立确认：
  1. **P2-1 礼物重排回声**：补漏 `send_message("")` 回底重排后，实时 observe 重读同一条已派发礼物行不再二次派发（`Gift received` 1 次、感谢 1 次）；同屏两条同文本礼物（AC-SAME）与回底窗口外的跨批同文本礼物仍逐条处理。
  2. **P2-2 点击 stale**：`GestureHandler.click_element_at` 遇到 `StaleElementReferenceException`（`size`/`location` 读取前元素失效）返回 `False` 并只记一条 WARNING，不再记 ERROR + Traceback，调用方既有重试路径不变；非 stale 异常仍记 ERROR。
  3. **P2-3 聊天窗收尾**：`SoulHandler.send_message` 收尾不再信任发送前持有的旧 `input_box` 元素；旧元素已隐藏/失效但聊天窗仍打开时，按实时查询关闭聊天窗，恢复 `message_content` 锚点/就绪态。
  4. 修复后单测全量无回归、lint 无新增、PR CI 通过；squash 合并为 1 个提交并自动 tag/release；herdr 面板部署到远端 `ushare-play-103`；部署后只读快照与主干冒烟（登录/房间/座位/消息/定时器）健康；归档与清理完成。
- Why this matters: run59 增量窗口出现同一物理礼物行重复派发（2 次 `Gift received` / 3 次感谢）、`notice_12` 关闭公告时 `click_element_at` StaleElementReferenceException Traceback、标题更新消息后 380s `state.ready` 非就绪空窗（15:02:28→15:08:48）；三项均为当前构建 #598 的新发/可复现问题，需要独立验收后部署，并把「难重现」与短 TTL 取舍作为残留风险如实记录。
- Required completion date/context: run59（2026-12-19 CST）黑盒验收 → squash 合并 PR #599 → herdr 部署 → 部署后快照/冒烟 → 归档与清理 → worker_done。

## Scope
- In scope:
  - 独立黑盒探针（本节点自写 `probes/probe_run59_accept.py`，不复用 run59-fix 新增测试）：覆盖 P2-1/P2-2/P2-3 的核心行为与负向控制；**候选（fix worktree `ebe2378` / 代码提交 `95e55056`）应全过，修复前基线（主工作区 main `e2cd57b`）核心探针应失败**。
  - PR #599 修改测试 + 相关既有测试 + 全量 `pytest`（0 failed）；`ruff check --select F,E9` 改动 6 个 py 文件与基线对比无新增。
  - PR #599 CI 通过；`gh pr merge 599 --squash --delete-branch` 为单一 squash 提交；核对 PR / mergeCommit / `origin/main` / 合并前只多 1 个提交 / 候选树 diff 为空；确认自动 tag/release（不手工打 tag）。
  - herdr `ushare-play-103` 面板部署：只读预检（Appium 健康则**不重启 Appium**）→ 仓库 shell 面板 `git fetch && git pull --ff-only origin main` → SharePlay 服务面板重启（停旧 → `bash ./run.sh` 起新）→ 部署后 ≥2 次只读快照。
  - 部署后快照记录：远端 HEAD、SharePlay PID/启动时间、Appium HTTP 200/ready、adb 设备、主日志末行时间戳/推进、W·E·Traceback 计数、`status.json`（`timers_running`、`ui_lock`、`queue_size`、`party_id_*`）、`data/room_state.json` 是否未变、启动标记。
  - 部署后主干冒烟（只读日志/事件观察，不投递 `:` 命令）：登录/启动、房间、座位、消息/命令链路、定时器状态；P2-1/P2-2/P2-3 的真机再触发属事件驱动/偶发（下一件礼物、次日 12:00 `notice_12`、下一次标题更新/16:00 Timer），窗口内无样本时如实标注 **DEFER** 与残留风险。
  - issue 巡检：`gh issue list` 两查询原始输出 `[]`（本轮无 issue，不关闭/不造 issue）。
  - 归档：`docs/acceptance/blackbox-acceptance/2026-12-19-run59-patrol-p2/**`、`docs/patrol/run59-fix-report.md`、`docs/patrol/run59-deploy-report.md`、`docs/patrol/run59-cleanup-report.md`（巡检两份报告已在主工作区）作为**单个 docs 提交** push `origin/main`；不含产品代码/测试/配置/`.commandcode/`。
  - 清理：删除 `run59-fix` worktree（先复制 fix 报告并核对 sha256）、删除本地 `fix/run59-patrol-p2` 与占位分支 `run59-fix`、确认上游两个 dispatch 退出/released（必要时 `worker-stop`）、worktree 与分支列表无 run59 残留、远端遗留物保持原样。
- Out of scope / Non-goals:
  - 修改产品代码/测试/配置（验收节点只读，仅写 docs 产物与报告）。
  - 清理远端遗留物（`M appium.sh`、`?? 200/260/300`、`logs/160`、旧 chat 等）、修改 `config.local.yaml` / `data/room_state.json`；重启健康 Appium；向机器人投递 `:` 命令。
  - 合并单件礼物「公告行 + 热力行各一次感谢」的双感谢语义（fix 报告 §4 明确本轮不改，属 P3 观察）。
  - 强制复现事件驱动/偶发真机故障（下一件礼物、次日 `notice_12`、标题更新后的聊天窗收尾）；不伪造复现。

## Roles
- User: 通过 Orca 任务书与协调者补充邮件授予验收契约、合并、部署、归档与清理授权（yolo / auto-approve 免逐项审批）。
- Acceptance Coordinator / Testing Agent: 本节点（run59-accept，task `task_200d4fe14b54` / dispatch `ctx_7e3554327e2c`）。
- Development Agent: 上游 `run59-fix`（dispatch `ctx_22e13c2881bf`，outcome succeeded），交付 PR #599（分支 `fix/run59-patrol-p2`，代码提交 `95e55056` + 报告提交 `ebe23788`）。
- Isolation note: 单 worker 节点（任务书要求不派子代理）→ 子代理隔离不可用，采用单节点降级黑盒模式：独立于 fix 自述重新采集证据（自写探针、自跑测试、独立远端快照），不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: 主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay`（main `e2cd57b`）；fix worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run59-fix`（`fix/run59-patrol-p2` @ `ebe2378`）；远端 `tony@192.168.8.103`，herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `52e2f00`），日志 `/home/tony/github.com/forchain/logs`。
- Accounts / permissions: `gh` 活跃账号 `forchain`（与 `origin` 用户名一致）；远端 adb 双设备 `device`。
- Credentials / config: 无需新增凭据；`config.local.yaml` 仅 grep 读取。
- External systems: GitHub PR #599 / CI / tag-release workflow；远端 Appium（`http://127.0.0.1:4723/status`）；herdr 面板 `w1:pA`（仓库 shell，部署脚本目标）、`w1:pB`（SharePlay 服务）、`w1:p1`（Appium）。
- Data access: 本地 git/pytest/gh；远端只读日志、events.jsonl、status.json、room_state.json、ps、curl、adb。
- Safety limits: 远端仅 `herdr --machine ushare-play-103 pane list|read|run`；不 ssh/scp/rsync；不 `session attach`/`pane focus`/`server stop`；不重启健康 Appium；不 kill -9；不投递 `:` 命令；不碰远端遗留物与 `.commandcode/`；脚本 base64 上传后 `bash` 执行。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-P21 | P2-1 礼物重排回声：补漏回底后实时重读同一条已派发礼物行只派发一次；AC-SAME 同批同款与回底窗口外跨批同款仍逐条处理 | 独立探针：实时派发（1 次/感谢 1）→ `process_missed_messages` 回底 → `observe` 重读 → `dispatch_intake` 后仍 1 次/感谢 1；同批两条均 2 次/2 次；TTL 外再次派发 2 次；候选 9/9 通过、基线 4 failed（P2-1 核心 1 failed） | `probes/probe_run59_accept.py`、`evidence/probe-candidate.txt`、`evidence/probe-baseline-negative-control.txt` | pending |
| AC-P22 | P2-2 点击 stale：`click_element_at` 遇 `StaleElementReferenceException` 返回 False、无 ERROR、1 条 WARNING；非 stale 异常仍 ERROR；正常点击 True | 独立探针 stale `size`/`location` 各 1 例（候选通过 / 基线 ERROR+Traceback 失败）+ 负向控制 2 例（两边通过） | 同上 | pending |
| AC-P23 | P2-3 聊天窗收尾：发送后旧 `input_box` 隐藏但聊天窗仍开 → 按实时查询关闭；正常路径仍关闭 | 独立探针 `send_message("hello")` 后 `is_chat_window_open() is False` 且 `click_element_at:live_input_box`（候选通过 / 基线聊天窗残留失败）+ 常规路径负向控制（两边通过） | 同上 | pending |
| AC-TESTS | PR 修改测试 + 相关既有测试全绿 | 6 个测试文件 `pytest -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-targeted-candidate.txt` | pending |
| AC-FULL | 全量单测回归 | `pytest tests/ -q` → 0 failed，记录 passed 数与耗时 | `evidence/pytest-full-candidate.txt` | pending |
| AC-LINT | 静态检查无新增 | `uvx --python 3.13 --isolated ruff check --select F,E9` 改动 6 文件：候选 ≤ 基线（均为既有告警），改动行无新增 | `evidence/ruff.txt` | pending |
| AC-CI | PR #599 CI 通过 | `gh pr checks 599` → Test pass；`gh pr view 599` → MERGEABLE / CLEAN | `evidence/pr-ci.txt` | pending |
| AC-MERGE | squash 合并为单一提交 + 自动 tag/release | `gh pr merge 599 --squash --delete-branch` → MERGED；mergeCommit = `origin/main`；相对合并前新增提交数 = 1；`95e55056`/`ebe23788` 与合并后树 diff 为空；自动 tag/release 结果（不手工打 tag） | `evidence/merge-result.txt`、`run59-deploy-report.md` | pending |
| AC-DEPLOY | herdr 面板部署 + 部署后快照 | 远端 `git fetch && git pull --ff-only origin main` 到新 HEAD；Appium 预检 200/ready 不重启；旧 SharePlay 三件套 SIGTERM → `w1:pB` `bash ./run.sh` 起新服务；≥2 次部署后快照：HEAD=新 SHA、新 PID/启动时间、Appium 200/ready（PID 未变）、adb 双设备、主日志推进、W/E/TB、`status.json`、`room_state.json` | `evidence/deploy-pull.txt`、`evidence/deploy-stop.txt`、`evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt` | pending |
| AC-SMOKE | 部署后真机启动/主干冒烟 | 启动标记（`logger 设置完成`、`Loaded 33 timers`、`Timer manager started`、`Room verified`）；`state.ready` 持续推进；规则监听 `state.snapshot` 锚点含 `message_content`；座位/房间/Timer 状态正常；无新增周期性 W/E/TB、无 `Application stopped`/`toggle_paused` | `evidence/post-deploy-snap*.txt`、`run59-deploy-report.md` | pending |
| AC-LIVE | 真机复验 P2-1/P2-2/P2-3 | 部署后基线 vs 观察窗分列；下一次礼物事件（P2-1）、下一次 `notice_12`/真机公告（P2-2）、下一次标题/主题消息或 16:00 Timer（P2-3）为事件驱动/偶发，观察窗内无样本时标注 **DEFER** 与残留风险（短 TTL 可能误伤回底后 10s 内真实连送同款礼物；P2-3 旧元素失效的具体 Appium 返回本地不可复现） | `evidence/pre-deploy-snap.txt`、`evidence/post-deploy-snap*.txt`、`run59-deploy-report.md` §4 | pending |
| AC-ISSUE | issue 巡检 | 两个 `gh issue list --json` 查询均 `[]`；本轮无 issue，不关闭/不造 issue | `evidence/issue-check.txt` | pending |
| AC-CLEANUP | 收尾清理与归档 | 单个 docs 提交（仅 docs，不含 `.commandcode/`）push `origin/main`；`run59-fix` worktree 与 `fix/run59-patrol-p2`/`run59-fix` 分支删除；上游 patrol（`ctx_31a0a6007ed2`）与 fix（`ctx_22e13c2881bf`）dispatch `state=succeeded` / `liveness=exited` / `terminalState=released`；远端遗留物只读确认未变 | `run59-cleanup-report.md`、`evidence/cleanup-check.txt` | pending |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 任一 AC-P21/P22/P23/TESTS/FULL/LINT/CI 失败 → 验收 FAIL，停止合并/部署；不自行改代码。
- 部署阶段 adb 不可用 → 立即终止部署并保留原服务状态（blocker 记录）；Appium 不健康时按任务书先建链再在 Appium 面板恢复，建不起来即终止并报告。
- 真机 P2 复发项无样本：不降低探针判据，按契约标注 DEFER 并写入残留风险；若部署后观察到同类缺陷复发（如新礼物重复派发、`click_element_at` E+Traceback、>30s 仅 `[input_box_entry]` 空窗），如实写入验收报告并评估是否影响 PASS 判定。

## Review
- Reviewed by User: 任务书 yolo 免审批授权 + 协调者补充邮件（msg_6dfb5d4c173e：验收通过后 squash 合并/部署/归档/清理）。
- Approved version/date: v1.0 / 2026-12-19 15:43 CST
- Change history: v1.0 初版。
