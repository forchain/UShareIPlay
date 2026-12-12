# Testing Checklist — run25 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run25-blackbox-acceptance-580
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/
- source_contract: [acceptance-contract.md](acceptance-contract.md)

## Rules
- Testing Agent 只使用本清单、公开 setup、已批准的用户可见判据。
- 禁止把开发者的回归测试当修复验收证据；修复项一律由 `probes/run25_blackbox_probe.py` 独立取证。
- 每条结果必须有证据，不接受「跑一遍没报错」。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-P1A | AC-P1A | 单座位探测异常不得中断整轮重扫 | 自写 `FakeSeatPanel` 返回 12 座完整布局；1 号 `inspect_occupant` 抛 stale | 调 `expand_rescan_and_collapse(2)` | 3 号继续被探测并落座；`last_rescan_ok=True`；无 rescan Traceback E | `evidence/probe-output.txt` | 记录 failed 并交回协调者 | passed |
| TEST-P1A2 | AC-P1A2 | 面板级失败不得被吞成成功 | 自写面板：展开返回 None、屏幕上无桌位 | 调 `expand_rescan_and_collapse(2)` | 返回 False；`last_rescan_ok=False`；有失败 WARNING | 同上 | 同上 | passed |
| TEST-P1B1 | AC-P1B1 | 面板按钮不可见时先点可见遮挡层 X，不按返回 | 自写 handler/finder：`room_info_close` 可见，点后桌位恢复 | 调 `SeatPanelDriver.expand_and_find_desks()` | 返回 6 张桌位；X 与展开按钮均被点；`press_back` 0 次 | 同上 | 同上 | passed |
| TEST-P1B2 | AC-P1B2 | 清障日志只在行为触发时输出 | 同 TEST-P1B1 | 观察 Recorder 日志 | 清障 INFO=1；遮挡相关 W=0 | 同上 | 同上 | passed |
| TEST-P1B3 | AC-P1B3 | 不可见关闭键不得点击 | 同 TEST-P1B1，但浮层 `is_displayed=False` | 调 `expand_and_find_desks()` | 返回 None；X 未点击；`press_back` 0 次 | 同上 | 同上 | passed |
| TEST-P1C0 | AC-P1C0 | 修复前同口径对照 | 探针内按旧算法复刻：失败 rollback、无熔断、90s tick | 960 tick | 960 次尝试 | 同上（标注【推断】） | 同上 | passed（推断） |
| TEST-P1C1 | AC-P1C1 | 同一专注人数 24h 重扫尝试封顶 | 自写 fail-panel；`SeatRescanCooldownPolicy` + `FakeClock` | 960 次 `on_focus_count(None, 5)`，每次 +90s | 尝试=3；失败计数=3；`exhausted(5)=True`；W=3、E=0 | 同上 | 同上 | passed |
| TEST-P1C2 | AC-P1C2 | 熔断后人数变化重新开闸 | 同上 | 5→6 | 尝试 +1；target=6 | 同上 | 同上 | passed |
| TEST-P1C3 | AC-P1C3 | 新人数也只允许 3 次 | 同上 | 对 target=6 再跑 20 轮 | 总尝试 +3 | 同上 | 同上 | passed |
| TEST-P1C4 | AC-P1C4 | 失败退避曲线 | `SeatRescanCooldownPolicy` | 计算 streak 1..7 的退避 | `[30,60,120,240,480,900,900]` | 同上 | 同上 | passed |
| TEST-P1D | AC-P1D | 下游 E/W 有界 | TEST-P1C1 的 Recorder | 统计 24h 模拟日志 | E=0、W=3（≤24） | 同上 | 同上 | passed（离线推断） |
| TEST-P2A | AC-P2A | adbExecTimeout capability | `AppContainer.__new__` + 真实 `config.yaml` + 假 `webdriver.Remote` | 调 `_init_driver()` 并读取 `options.to_capabilities()` | `appium:adbExecTimeout=60000` | 同上 | 同上 | passed |
| TEST-P2C | AC-P2C | 不与 #570 重试叠加 | diff 扫描 | `git diff main...HEAD -- src/` | 仅新增常量 + 一行 set_capability；无新增重试循环 | `evidence/fix-diff-src.patch` | 同上 | passed |
| TEST-P3A | AC-P3A | mismatch 只记 DEBUG | 自写 online drawer 驱动：在线 3 人控件、列表 2 人 | 调 `refresh_online_users()` | mismatch[W]=0；mismatch[D]=1；still_mismatch[W]=0；[D]=1 | `evidence/probe-output.txt` | 同上 | passed |
| TEST-P3B | AC-P3B | 重试 + best-effort 行为不变 | 同上 | 观察抽屉开关次数与 presence 更新 | 抽屉打开 2 次；presence 更新 `['小明','小红']`；返回 True | 同上 | 同上 | passed |
| TEST-REG1 | AC-REG1 | 全量 pytest | `PYTHONPATH=src .venv/bin/pytest -q` | 运行全量套件 | `3220 passed, 0 failed` | `evidence/pytest-full.txt` | 失败则记录并交回 | passed |
| TEST-REG2 | AC-REG2 | 受影响模块 pytest | 4 个受影响测试文件 | 全量套件内执行 | 195 个测试通过（101+69+21+4） | `evidence/affected-test-counts.txt` | 同上 | passed |
| TEST-SMOKE1 | AC-SMOKE1 | 座位 1~12 解析 | 直接调用领域函数 | 校验 1..12、0/13/99、专注文案 | 1..12 接受；越界拒绝；`5人专注中`→5 | `evidence/probe-output.txt` | 同上 | passed |
| TEST-SMOKE2 | AC-SMOKE2 | 聊天命令解析 | 真实 `config.yaml` + `CommandCatalogue` | 解析 play/seat/enter/exit/未知命令 | 前缀与参数正确；未知返回 None | 同上 | 同上 | passed |
| TEST-SMOKE3 | AC-SMOKE3 | 歌单文本读取 | `get_playlist_text_and_first_song` | 两行歌单、空歌单 | 首曲正确；空歌单明确报错 | 同上 | 同上 | passed |
| TEST-SMOKE4A | AC-SMOKE4A | 配置本地覆盖 | 临时 base/local yaml | `ConfigLoader.load_config` | 本地覆盖生效、基线保留 | 同上 | 同上 | passed |
| TEST-SMOKE4B | AC-SMOKE4B | 元素覆盖 WARNING | 临时 local 含 `soul.elements` | `ConfigLoader.load_config` + 日志 handler | 元素覆盖生效；WARNING 命中 | 同上 | 同上 | passed |
| TEST-SMOKE5 | AC-SMOKE5 | 进出房/配置/播放离线回归 | 8 个冒烟测试文件 | pytest | `112 passed` | `evidence/pytest-smoke-surfaces.txt` | 同上 | passed |
| TEST-NEG1 | AC-NEG1 | 负面：不得静音/屏蔽/放宽 | diff 扫描 | grep added/removed logging/except | 仅 2 条目标 warning→debug；无 `logging.disable`/`setLevel` | `evidence/negative-diff-scan.txt` | 同上 | passed |
| TEST-NEG2 | AC-NEG2 | 负面：验收不改生产代码 | `git status` + `git diff -- src` | 检查工作区 | 只新增 acceptance 目录；`src/` 改动全部来自 PR | `evidence/working-tree-scope.txt` | 同上 | passed |
| TEST-P1B4/P1C5/P2B/P3C/SMOKE6/REG3 | 对应 deferred AC | 真机/部署日志复核 | 部署后环境 | 按 execution-report 的 deferred 口径执行 | 见 execution-report | 部署任务报告 | 未通过则回到开发 | deferred |

## Execution Constraints
- Allowed commands/interfaces: `git`、pytest（主工作区 `.venv`）、本文件同目录探针、`gh pr view`。
- Disallowed observations: 不看开发者的测试实现来判定修复是否成立；不 attach/ssh/focus 真机；不改 `src/`。
- External side-effect limits: 只允许推送验收产物到 PR head；不合并、不部署、不 force push。
- Retry/remediation limits: 探针失败先修正探针自身错误并重跑一次；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001～RES-006。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-P1A～SMOKE4B | 2026-12-13 01:09:21 CST | 2026-12-13 01:09:21 CST | 18/18 passed | `evidence/probe-output.txt` | 单次探针进程 |
| TEST-REG1 | 2026-12-13 01:09:32 CST | 2026-12-13 01:14:30 CST | passed | `evidence/pytest-full.txt` | 297.50s |
| TEST-SMOKE5 | 2026-12-13 01:15:16 CST | 2026-12-13 01:15:19 CST | passed | `evidence/pytest-smoke-surfaces.txt` | 112 passed |
| TEST-NEG1/NEG2 | 2026-12-13 01:09:32 CST | 2026-12-13 01:15:13 CST | passed | `evidence/negative-diff-scan.txt`、`working-tree-scope.txt` | |
