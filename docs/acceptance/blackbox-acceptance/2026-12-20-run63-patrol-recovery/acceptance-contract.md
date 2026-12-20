# Acceptance Contract — run63 巡检必修项修复（PR #605 / `fix/run63-patrol-recovery`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-20
- workflow_id: run63-patrol-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/
- source_contract: 任务书 run63 验收（task `task_a02a872ec166` / dispatch `ctx_dc19ddb4861b`）+ `docs/patrol/run63-patrol-report.md` §7.1/§7.2（判定 A）+ `docs/patrol/run63-fix-report.md`
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 独立判定 PR #605 是否满足 run63 巡检三项必修（M1 驱动恢复链有界化、M2 播放信息 None 保护、M3 Appium 诊断分支），并确认回归面、日志静默、锁平衡与 run62 旧签名无回归；给出「是否可以 squash 合并 + 部署」的结论。
- Why this matters: `#601` 构建在生产出现两次 `driver.request_timeout`→`reinit` 恢复链（`state.ready` gap 447s/492s）、一次 `broadcaster.py:60` `TypeError` Traceback 与误导性「无法连接 Appium」诊断。PR #605 声称修复三项；合并前必须独立复现「修复前失败 / 修复后通过」并证明无回归。
- Required completion date/context: run63（2026-12-20 CST）→ 写验收制品 + 汇总报告 → 提交到 PR 分支（fast-forward，不 force）→ worker_done。

## Scope
- In scope:
  - 构建绑定：`origin/main`=`efc015e`（base）vs `origin/fix/run63-patrol-recovery`=`baa7783`（PR head，与 `gh pr view 605` headRefOid 一致）。
  - 差分扫描：5 个运行期源文件（`driver_decorator.py`、`driver_lifecycle.py`、`network_bridge.py`、`container.py`、`broadcaster.py`）与 6 个测试文件；`origin/main` vs PR head 同输入对比。
  - M1（#602）：旧 driver `quit()` 有界；单次 WebDriver 请求共享 `http_timeout` 总预算（含会话创建与 reinit 重建）；`dispatch_s` 阶段观测；W4 gap 的 cleanup 增量有界。
  - M2（#603）：`get_playback_info()` 返回 `None` 时不抛 `TypeError`/Traceback、写已知错误缓存、`send_playing_message` 一次清晰 W；正常 dict 路径不变。
  - M3（#604）：Appium/W3C server-side 错误走设备/ADB 诊断；连接级错误保留原连接诊断；不违反 `adapters/outbound/system` 禁止 import selenium 的架构护栏。
  - 回归面：正常邀请/上麦发言/发消息/整点 Timer/补漏锚点扫描/QQ 音乐查询与播放；run62 §2.2 所述 P2-A~F 六项旧签名不回归。
  - 不变量：日志静默（轮询/扫描路径不新增无行为触发日志）；`ui_lock`/`chat_backfill` acquire/release 配平（LOCK_W_E=0）。
  - pytest：相关测试 + 全量回归；自写探针 baseline/candidate 差分；全量冒烟。
  - 只读核对 PR CI 状态与 issue 关联（#602/#603/#604）。
- Out of scope / Non-goals:
  - 合并、squash、部署、远端 `git pull`、重启 Appium/SharePlay、修改产品代码/配置/脚本。
  - 真实设备长时滚动、真实外部 ADB `getprop` 60s 超时、真实房间邀请/上麦/发言/QQ 音乐播放的现场触发（列为 deferred + 冒烟覆盖）。
  - 伪造「已真机验证」；对无法复现项写 deferred + 原因。
  - 启动子 agent（任务书要求单 worker 自执行）。
- Non-goals: 修复 PR 中发现的新缺陷（如发现，只报告不修）。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读/本地执行与提交到 PR 分支的授权。
- Acceptance Coordinator / Testing Agent: 本节点（task `task_a02a872ec166` / dispatch `ctx_dc19ddb4861b`）。
- Development Agent: 上游 `run63-fix`（PR #605、分支 `fix/run63-patrol-recovery`），已提交代码与 `run63-fix-report.md`；本节点不修改其实现。
- Isolation note: 子代理隔离不可用（任务书明确「no subagents or helper workers」）。采用降级黑盒模式：不依赖开发者的测试假设，自写 `probes/run63_probe.py` 在 baseline/candidate 两个独立 worktree 上同脚本执行；只读取公开接缝与运行期行为，不宣称独立 Testing 子代理验证。

## Resources And Preconditions
- Environment: macOS（darwin），本地 git worktree；baseline `/tmp/run63-old`（detached `origin/main`=`efc015e`）；candidate `/tmp/run63-cand`（detached `origin/fix/run63-patrol-recovery`=`baa7783`）；验收工作区 `/Volumes/Data/orca/workspaces/UShareIPlay/run63-accept`。
- Accounts / permissions: `gh` 可读+可写（用于 PR #605 元数据/CI）；`origin`=`https://github.com/forchain/UShareIPlay`。
- Credentials / config: 解释器 `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（3.13）；无需新增凭据。
- External systems: GitHub（PR #605、issues #602–#604）；无远端设备访问（真机项 deferred）。
- Data access: 本地只读 `git`/`gh`、pytest、自写探针；`/tmp` 两个临时 worktree（验收结束清理）。
- Safety limits: 不 ssh/scp；不改远端服务/配置；不 force push；不 push 到 `main`；不改写已合并历史；只向 PR 分支做 fast-forward 提交。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-M1-1 | 失效 driver `quit()` 有界（不再等满一个 http_timeout） | baseline/candidate 同探针：hanging quit 下 `reinitialize` 耗时 | `evidence/probe-baseline.txt`、`evidence/probe-candidate.txt`、`evidence/quit-bound-default.txt` | pending |
| AC-M1-2 | 单次 WebDriver 请求共享 `http_timeout` 总预算 | `_apply_http_timeout` 池参数：baseline float（total=None）vs candidate `Timeout(total=T)` | `evidence/probe-*.txt` | pending |
| AC-M1-3 | 会话创建本身受 `http_timeout` 约束 | `_init_driver` 传给 `webdriver.Remote` 的执行器 | `evidence/probe-*.txt` | pending |
| AC-M1-3b | reinit 重建 driver 仍有界 | reinit 后新 driver 执行器池参数 | `evidence/probe-*.txt` | pending |
| AC-M1-4 | `dispatch_s` 阶段观测出现在 recovery ctx | `recovery.reinitialized`/`recovery.failed` ctx 键 | `evidence/probe-*.txt` | pending |
| AC-M1-5 | W4 gap 的 cleanup 增量有界 | 90s 超时模型下 cleanup 增量远小于一个 http_timeout | `evidence/probe-*.txt`、`evidence/quit-bound-default.txt` | pending |
| AC-M1-6 | 恢复失败不无限重试且释放 UI 锁 | candidate 定向测试 + 探针锁释放 | `evidence/pytest-targeted-candidate.txt`、`evidence/probe-*.txt` | pending |
| AC-M1-7 | 正常读路径不受影响 | 正常调用无 recovery 事件、返回值不变 | `evidence/probe-*.txt` | pending |
| AC-M2-1 | `None` 播放信息不抛 TypeError/Traceback，缓存已知错误，W 清晰一次 | baseline/candidate 同探针 | `evidence/probe-*.txt` | pending |
| AC-M2-2 | 正常 dict 播放信息行为不变 | `state` 清除、曲目变化仍广播一次 | `evidence/probe-*.txt` | pending |
| AC-M3-1 | W3C server-side 错误识别为设备/ADB 诊断 | `diagnose_connection_error` 首行 | `evidence/probe-*.txt` | pending |
| AC-M3-2 | 连接级错误保留原连接诊断 | `ConnectionError` / `OSError(65)` 首行 | `evidence/probe-*.txt` | pending |
| AC-M3-3 | 不违反架构护栏（system adapter 不 import selenium） | architecture boundary 测试 | `evidence/pytest-targeted-candidate.txt` | pending |
| AC-REG-1 | 候选全量 pytest 通过 | 全量 pytest 数字 | `evidence/pytest-full-candidate.txt` | pending |
| AC-REG-2 | 相关/定向 pytest 通过（baseline vs candidate） | 8 个测试文件 | `evidence/pytest-targeted-*.txt` | pending |
| AC-REG-3 | 正常成功路径冒烟（邀请/上麦/消息/Timer/补漏/QQ 音乐） | 31 个测试文件冒烟 | `evidence/pytest-smoke-candidate.txt` | pending |
| AC-REG-P2 | run62 所述 P2-A~F 旧签名不回归 | 代码路径未改 + 全量/冒烟 + architecture | `evidence/diff-scan.txt`、`evidence/pytest-*.txt` | pending |
| AC-LOG | 轮询/扫描路径不新增无行为触发日志 | 新增 src 行扫描：无 logger/emit/print/sleep/poll | `evidence/diff-log-silence.txt` | pending |
| AC-LOCK | `ui_lock`/`chat_backfill` 配平且语义未改 | `ui_session_lease.py` 未改 + 探针释放锁 + 定向测试 | `evidence/probe-*.txt`、`evidence/diff-scan.txt` | pending |
| AC-DIFF | 差分仅含预期行为变更 | diff stat/name-only/config 未改 | `evidence/diff-scan.txt` | pending |
| AC-CI | PR #605 CI 与可合并状态 | `gh pr checks` / `mergeStateStatus` | `evidence/pr-metadata.txt` | pending |
| AC-E2E | 真机现场触发（长滚动、真实 ADB 超时、邀请/上麦/发言/音乐） | 无法在本环境复现 | 本契约 §Deferred | deferred |
| AC-PROD | 部署后运行态复核 | 验收阶段不部署 | 本契约 §Deferred | deferred |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类（`precheck_blocker` / `actionable` / `force_majeure` / `hard_fail`）。
- 若 baseline 无法复现修复前行为：标记该 AC `FAIL`（说明探针判别力不足），不据此判 PR 通过。
- 若 candidate 未达到预期：标记 `FAIL`，总判定 failed，退回修复阶段；不自行修改实现。
- 真机/部署后项：标记 `deferred`（force-majeure/环境限制），不伪造通过。

## Deferred Policy
- `AC-E2E`：需要真实设备与现场房间（长时滚动、真实外部 ADB 链路超时、真实邀请/上麦/发言/音乐播放）。本轮以「全量 pytest 3352 + 冒烟 409 + 自写探针」覆盖基本功能，不伪造现场样本。
- `AC-PROD`：验收阶段禁止部署；部署后由后续节点按 `run63-accept-report.md` §Deferred 复核。

## Review
- Reviewed by User: 任务书 run63 验收（`task_a02a872ec166` / `ctx_dc19ddb4861b`）授权独立验收、写制品、提交到 PR 分支。
- Approved version/date: v1.0 / 2026-12-20 11:28 CST
- Change history: v1.0 初版。
