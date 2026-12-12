# Acceptance Contract — run25 巡检回归修复（PR #580）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-13（本地 skill 快照；方法见 `SKILL.md`）
- workflow_id: run25-blackbox-acceptance-580
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/
- source_contract: PR #580 + `COORDINATOR-NOTES.md` + `docs/patrol/run25-fix-scope.md`
- precondition_report: [precondition-report.md](precondition-report.md)
- testing_checklist: [testing-checklist.md](testing-checklist.md)
- execution_report: [execution-report.md](execution-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: PR #580 把 run25 巡检发现的「座位重扫死循环 / 周期性 WARNING / adbExecTimeout 过短」三类回归修掉后，不再以 90s 一轮刷屏，也不因一条慢 adb 命令让 Appium 停摆；座位、进出房、聊天命令、歌单/播放、配置覆盖等既有功能不受影响。
- Why this matters: 日志 WARNING 持续出现意味着真实故障（用户规则）；死循环会消耗 UI 操作窗口并淹没真实告警，慢 adb 超时会让机器人停摆约一小时。
- Required completion date/context: 部署前完成离线黑盒验收；真机/日志口径的项在部署后由部署任务复核。

## Scope
- In scope:
  - P1：座位重扫单座位失败局部降级、遮挡层清障、失败指数退避、同一专注人数 3 次熔断。
  - P2：Appium `adbExecTimeout` 20s → 60s 能力写入。
  - P3：在线人数 mismatch WARNING → DEBUG，重试与 best-effort 更新行为不变。
  - 受影响面回归：受影响模块与全量 pytest。
  - 冒烟：座位 1~12 解析、进出房、聊天命令解析、歌单/播放读取、配置加载与 `config.local.yaml` 覆盖。
  - 负面：不得靠静音、屏蔽分支、放宽断言实现修复。
- Out of scope:
  - P4–P7 的独立根因（若仍出现，只记录观察项）。
  - P8–P13（巡检已判定当前构建为 0 或一次性预期路径）。
  - 远端 Appium 进程守护（远端运维，PR 明示 out_of_scope）。
  - 合并 PR、部署、修改远端文件。
- Non-goals:
  - 不用开发者的回归测试自证验收；本轮所有修复项由自写探针独立取证。
  - 不在本 PR 中修改 `src/` 生产代码来让 AC 通过。

## Roles
- User: 项目所有者（通过 Orca 协调者下发验收任务与范围）。
- Acceptance Coordinator: Orca 协调者（`task_eb26b6cbc0ce` 的派发方）。
- Development Agent: run25 修复 worker（分支 `fix/run25-patrol-regressions`）。
- Testing Agent: 本验收 worker（独立 worktree `run25-accept`）。

## Resources And Preconditions
- Environment: macOS，独立 git worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run25-accept`，HEAD = `8066dd675be45e52dc64a3023baf54a5446ee11a`（PR #580 head）。
- Accounts / permissions: 本机只读；无远端 ssh/attach。
- Credentials / config: 主工作区 `.venv`（Python 3.13.3、pytest 9.0.2）；仓库 `config.yaml` 可读；`config.local.yaml` 在本 worktree 不存在（探针用临时目录验证覆盖机制）。
- External systems: GitHub PR #580；离线探针不需要 Appium 真机。
- Data access: 只用生产模块的公开对象做内存探针；不读取远端日志。
- Safety limits: 不合并、不部署、不改 `src/`、不 force push。
- Precheck Status: passed（离线范围）
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

计数口径统一为：90s 一轮，24h = 960 tick；失败模型为「座位面板按钮不可见、重扫无法落地」。修复前对照按修复报告描述的旧算法在探针内重建，标注【推断】。

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-P1A | 单个座位探测异常局部降级，不中断整轮重扫 | 探针：1 号探测抛错后仍探测 3 号；`last_rescan_ok=True`；无 `Error during expand_rescan_and_collapse` | 探针 `PASS` 行 + 账本/探测顺序输出 | passed |
| AC-P1A2 | 局部降级不把面板级真实失败吞成成功 | 探针：面板展开失败时 `result=False`、`last_rescan_ok=False`、有失败 WARNING | 探针 `PASS` 行 | passed |
| AC-P1B1 | 面板按钮不在页面时点可见遮挡层 X 后重试；绝不盲按返回 | 探针：6 张桌位恢复；遮挡 X 被点击；展开按钮被点击；`press_back` 调用 0 次 | 探针 `PASS` 行 | passed |
| AC-P1B2 | 清障只在行为触发时记一条 INFO，不刷 WARNING | 探针：INFO=1、遮挡相关 W=0 | 探针 `PASS` 行 | passed |
| AC-P1B3 | 不可见的关闭键不得点击 | 探针：浮层 `is_displayed=False` 时不点击、仍返回失败、无返回键 | 探针 `PASS` 行 | passed |
| AC-P1C0 | 同口径修复前对照 | 探针重建旧算法：960 tick → 960 次尝试 | 探针 `PASS` 行（标注【推断】） | passed（推断） |
| AC-P1C1 | 同一专注人数 24h 重扫尝试 960 → 3，E/W 有界 | 探针：960 tick → 3 次尝试、3 条 W、0 条 E、`focus_rescan_exhausted(5)=True` | 探针 `PASS` 行 | passed（离线） |
| AC-P1C2 | 熔断不得让座位跟踪彻底失效：专注人数变化重新开闸 | 探针：5→6 后尝试数 +1、`focus_rescan_target=6` | 探针 `PASS` 行 | passed |
| AC-P1C3 | 新专注人数同样只允许 3 次尝试 | 探针：新人数再跑 20 轮后总尝试 = +3 | 探针 `PASS` 行 | passed |
| AC-P1C4 | 失败重扫退避 30s→60s→…→900s 封顶 | 探针：连续 7 次失败退避序列为 `[30,60,120,240,480,900,900]` | 探针 `PASS` 行 | passed |
| AC-P1D | P4–P7 下游周期性签名随 P1 有界 | 24h 模拟中下游只可能来自 3 次失败重扫；探针 E=0、W=3（≤24） | 探针 `PASS` 行 + 修复报告下游映射 | passed（离线推断） |
| AC-P1B4 | 真机房间里的清障效果 | 部署后 24h：`座位面板按钮不在页面` / `_toggle 未找到座位面板按钮` 不再 90s 周期出现 | 部署日志计数 | deferred |
| AC-P1C5 | 真机熔断后恢复 | 部署后 24h：同一人数最多 3 次重扫；人数变化后恢复且座位跟踪不失效 | 部署日志计数 + 座位快照 | deferred |
| AC-P2A | `appium:adbExecTimeout=60000` 写入 session | 探针：传给 `webdriver.Remote` 的 capabilities 中值为 60000 | 探针 `PASS` 行 | passed |
| AC-P2B | 20–60s 慢命令不再触发 `_init_driver` E / Appium 退出 | 部署后 24h：`_init_driver` E 由 3/24h → 0/24h | 部署日志计数 | deferred |
| AC-P2C | 不与 #570 退避重试重复叠加 | diff：仅新增 capability 常量与一行 `set_capability`，`_init_driver` 无新增重试循环 | `fix-diff-src.patch` | passed |
| AC-P3A | mismatch 降为 DEBUG，同签名 `[W]` = 0 | 探针：mismatch[W]=0、mismatch[D]=1、still_mismatch[W]=0、still_mismatch[D]=1 | 探针 `PASS` 行 | passed（离线） |
| AC-P3B | 重试一次 + best-effort 更新名单行为不变 | 探针：抽屉打开 2 次、presence 更新一次、返回 True | 探针 `PASS` 行 | passed |
| AC-P3C | 真机 24h 同签名 `[W]` 9 → 0 | 部署后 24h：`[W]` 计数 0，对应 `[D]` 计数 ≥9 | 部署日志计数 | deferred |
| AC-REG1 | 全量 pytest 通过 | `3220 passed, 0 failed`（297.50s） | `evidence/pytest-full.txt` | passed |
| AC-REG2 | 受影响模块 pytest 通过 | 4 个受影响测试文件共 195 个测试并通过；全量套件已覆盖 | `evidence/pytest-full.txt`、`affected-test-counts.txt` | passed |
| AC-REG3 | chat.log 去重 / 跨路径回声不回退（run24 已合并，不在 run25 diff） | 全量套件通过；run25 未改 chat 去重路径；部署后 24h 复核重复率/回声对数保持 0 | 部署日志统计 | deferred |
| AC-SMOKE1 | 座位 1~12 解析 | 探针：1..12 全部接受；0/13/99 拒绝；`5人专注中` → 5 | 探针 `PASS` 行 | passed |
| AC-SMOKE2 | 聊天命令解析 | 探针：`:play` / `:seat` / `:enter` / `:exit` 解析正确，未知命令返回 None | 探针 `PASS` 行 | passed |
| AC-SMOKE3 | 歌单/播放文本读取 | 探针：歌单文本与首曲读取正确；空歌单返回明确错误 | 探针 `PASS` 行 | passed |
| AC-SMOKE4A | 配置加载与 `config.local.yaml` 覆盖 | 探针：本地覆盖生效、基线字段保留 | 探针 `PASS` 行 | passed |
| AC-SMOKE4B | 元素覆盖生效并输出 WARNING | 探针：元素覆盖生效、WARNING 含 `config.local.yaml` 与 `elements` | 探针 `PASS` 行 | passed |
| AC-SMOKE5 | 进出房/配置/播放等离线回归 | 8 个冒烟测试文件 112 passed（含 exit/enter room、playback、playlist、config） | `evidence/pytest-smoke-surfaces.txt` | passed |
| AC-SMOKE6 | 真机进出房、座位解析、歌单读取 | 部署后按部署任务冒烟脚本复核 | 部署冒烟记录 | deferred |
| AC-NEG1 | 不得靠静音/屏蔽分支/放宽断言实现 | diff 扫描：仅 2 条 `warning`→`debug`（均为 P3 目标）；无 `logging.disable`/`setLevel`；新增 `except` 均局部且有行为处理 | `evidence/negative-diff-scan.txt` | passed |
| AC-NEG2 | 验收不修改生产代码 | `git status`：仅新增 `docs/acceptance/...`（及工具目录）；`src/` 改动全部来自 PR | `evidence/working-tree-scope.txt` | passed |

## Failure Classification
按 `references/failures-and-remediation.md`（skill 内置）分类：
- 离线可复现失败：`product_defect`，记录并交回协调者，不改生产代码。
- 真机/部署日志依赖：`deferred_environment`，写成部署后 AC，明确复核责任方与判定阈值。
- 探针自身错误：`test_defect`，修正探针后重跑，并在执行报告记录。

## Review
- Reviewed by User: Orca 协调者通过派发任务与 `COORDINATOR-NOTES.md` 授权；本次为 worker 模式，无交互式二次确认。
- Approved version/date: v1.0 / 2026-12-13 01:09 CST
- Change history:
  - v1.0（2026-12-13）：按协调者备注建立 P1/P2/P3 + 回归/冒烟/负面 AC，并用独立探针执行。
