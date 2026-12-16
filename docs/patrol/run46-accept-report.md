# run46 黑盒验收报告（Timer 重启积压补发风暴 / PR #594 head `4c1f216`）

- 主控 task：`task_8ecb81615a32`（dispatch `ctx_5745f541ae68`）；本节点 task `task_037969d6a13f` / dispatch `ctx_61316596a27d`；阶段：run46-accept 验收（run `run_8ea1ea20bd21`）。
- 工作区：`/Volumes/Data/github.com/forchain/UShareIPlay`（主工作区，验收只读产品代码）；候选源码 `git archive 4c1f216` → `/tmp/run46_accept_work/candidate`；pre-fix 负向对照 `git archive b0458ed` → `/tmp/run46_accept_work/prefix`。
- 被测对象：PR **#594** `fix(timer): 重启动跳过过期重复定时器积压`
  - head：`4c1f216fb55f7ef22b65bf606a76232c153154f6`（`origin/fix/timer-restart-backlog-cascade` 一致）；base：`b0458ed8e59e68303c9e6143b1925f5ea35b39d9`（`origin/main`）；状态 OPEN / MERGEABLE / mergeState CLEAN。
  - 修复报告：`docs/patrol/run46-fix-report.md`（commit `4c1f216`）。
  - 改动：`TimerUseCases.start()` 在启动 `_timer_loop` 前新增 `await self._skip_expired_repeat_timers()`（1 行）；`tests/test_timer_pause.py` 新增 `_YieldingClock` + 2 条回归用例（+83 行）。
- 方法：单 worker 黑盒只读验收；自写独立探针 `probes/run46_timer_restart_probe.py`（不采信修复 worker 自述）；候选全量/相关/冒烟/lint/启动自检；prefix vs candidate 差分；远端仅 `herdr pane run/read` 只读快照（`w1:p9`）。
- 解释器：`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3）。
- 产物目录：`docs/acceptance/blackbox-acceptance/2026-12-17-run46-timer-restart-backlog/`（`acceptance-contract.md` v1.0、`testing-checklist.md`、`precondition-report.md`、`execution-report.md`、`probes/`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed（passed-with-deferred；不阻断合并）** |
| AC 计数 | **pass 15 / fail 0 / deferred 1（总 16）**；仅 **AC-PROD**（部署后运行态）deferred |
| AC-REPRO（负向对照） | **passed**：prefix `b0458ed` 上 R1 触发 `'/keyword run 专注'`、R3 三个积压全部入队（5/7，2 failed）——与生产 23:26:02–23:26:10 缺陷一致 |
| AC-FIX-1（单定时器 restart 跳过） | **passed**：candidate R1 `messages=[]`，内存/仓储 next_trigger 重排到次日 13:00 |
| AC-FIX-2（多定时器积压全部跳过） | **passed**：candidate R3 `messages=[]`，a/b/c next_trigger 均在次日 |
| AC-REG-1（未过期重复仍触发） | **passed**：R2 12:30 restart 不触发，13:30 到点触发 1 次并重排次日 |
| AC-REG-2（首次启动加载） | **passed**：R4 过期持久化 repeat 重排，`messages=[]` |
| AC-REG-3（pause/resume） | **passed**：R5 `messages=[]`、`is_paused=False`、next_trigger 未来 |
| AC-REG-4（一次性语义） | **passed**：R6 prefix/candidate 一致——过期一次性重启仍触发 1 次并删除（既有语义不变） |
| AC-REG-5（重复 start） | **passed**：R7 仅 1 条消息，日志 `Timer manager is already running` |
| 候选全量 pytest | **3283 passed in 299.01s**（exit 0；`evidence/pytest-full-candidate.txt`） |
| 相关/冒烟测试 | timer 相关 9 文件 **50 passed**；基本路径冒烟 22 文件 **345 passed**；独立探针 candidate **7/7** |
| 静态/启动自检 | ruff `F,E9` 仅既有 F841（prefix 同位置同样存在，改动行无新告警）；compileall exit 0；导入 + 配置加载 ok（exit 0） |
| 差分负面扫描 | 仅 `use_cases.py` +1 行 + 测试 +83 行 + 修复报告；新增 src 行无日志/兼容层/getattr/print |
| PR CI | head `4c1f216`；`Test` SUCCESS（4m51s，completed 2026-12-16T16:43:23Z）；mergeState CLEAN / MERGEABLE |
| 远端只读冒烟 | pre-fix 构建健康（00:45:34 CST 快照）：HEAD `e7017793`，SharePlay 三件套 `2218109/2218132/2218136` 存活，Appium 200/ready (2.13.1)，adb 双设备 device，主日志 size=903086 mtime=00:42:31；本轮验收未改远端 |
| **是否可进入 squash 合并 + 部署** | **可以**（AC fail 0；AC-PROD 待部署后按 §4 方案复核） |

> 一句话：**PR #594 在 `TimerUseCases.start()` 启动循环前复用 `_skip_expired_repeat_timers()`；独立探针在 prefix 复现了 stop→start 积压补发（R1/R3 FAIL），候选构建全部通过（7/7），未过期重复/首次启动/pause/resume/一次性/重复 start 行为不变，全量 3283 passed、冒烟 345 passed、静态/差分/CI/远端冒烟全绿；仅部署后运行态 AC-PROD deferred，总判定 passed-with-deferred，不阻断合并。**

---

## 1. AC 清单与结果（16 条）

| AC | 描述 | 方法/证据 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC-SHA | 被测构建 = PR #594 `4c1f216` | `evidence/candidate-binding.txt` | PR head = branch = worktree = archive | 四处一致；base `b0458ed`；3 文件改动 | **pass** |
| AC-REPRO | pre-fix 同口径复现原症状 | `probes/run46_timer_restart_probe.py` → `evidence/probe-prefix.txt` | prefix R1/R3 触发积压消息 | R1 触发 1 条、R3 触发 3 条；5/7 | **pass** |
| AC-FIX-1 | restart 跳过单个过期 repeat | `evidence/probe-candidate.txt` | R1 `messages=[]`、next_trigger 未来 | `messages=[]`；mem/repo next=次日 13:00 | **pass** |
| AC-FIX-2 | 多定时器积压全部跳过 | `evidence/probe-candidate.txt` | R3 `messages=[]`、全部重排 | `messages=[]`；a/b/c 均次日 | **pass** |
| AC-REG-1 | 未过期 repeat 仍按时触发 | `evidence/probe-candidate.txt` | R2 12:30 不触发、13:30 触发 1 次 | 符合 | **pass** |
| AC-REG-2 | 首次启动加载过期 repeat 重排 | `evidence/probe-candidate.txt` | R4 不触发、next 未来 | 符合 | **pass** |
| AC-REG-3 | pause/resume 不变 | `evidence/probe-candidate.txt` | R5 不触发、is_paused=False | 符合 | **pass** |
| AC-REG-4 | 一次性定时器语义不变 | `evidence/probe-{candidate,prefix}.txt` | R6 两版本均触发 1 次并删除 | 两版本一致 | **pass** |
| AC-REG-5 | 重复 start 空操作 | `evidence/probe-candidate.txt` | R7 仅 1 条消息 | 1 条；`Timer manager is already running` | **pass** |
| AC-REG6 | 候选全量 pytest | `evidence/pytest-full-candidate.txt` | 全量 passed、exit 0 | **3283 passed in 299.01s**，PYTEST_EXIT=0 | **pass** |
| AC-REG7 | timer 相关 + 启动自检 | `evidence/pytest-related-candidate.txt` / `startup-selfcheck.txt` | passed；导入/config ok | 50 passed；import ok、10 keys、exit 0 | **pass** |
| AC-SMOKE | 基本路径冒烟 + 远端只读健康 | `evidence/pytest-smoke-candidate.txt` / `smoke-remote.txt` | 冒烟通过；远端健康 | 345 passed；三件套/Appium/adb/日志正常 | **pass** |
| AC-LINT | ruff + compileall | `evidence/ruff-compileall.txt` | 改动行无新告警；compileall exit 0 | 仅既有 F841（prefix 同）；compileall 0 | **pass** |
| AC-DIFF | 差分负面扫描 | `evidence/negative-diff-scan.txt` | 仅预期改动 | src +1 行、测试 +83、文档 +72 | **pass** |
| AC-CI | PR #594 CI | `evidence/pr-ci.txt` | Test SUCCESS / CLEAN | `Test pass 4m51s`；CLEAN / MERGEABLE | **pass** |
| AC-PROD | 部署后运行态复核 | 需合并 + herdr 面板部署 | HEAD=squash SHA、新 PID、Appium/adb/日志/0 新增 W/E/TB | 验收阶段未部署 | **deferred** |

**计数：pass 15 / fail 0 / deferred 1（总 16）**

---

## 2. 缺陷复现与修复验证口径

### 2.1 探针判别力（prefix vs candidate 同命令）

```text
# prefix b0458ed（修复前）
FAIL|R1_restart_skips_expired_repeat|messages=[{'content': '/keyword run 专注', 'nickname': 'Timer', 'sleep_exempt': True}] mem_next=2026-01-02 13:00:00 repo_next=2026-01-02 13:00:00 now=2026-01-01 14:00:00
FAIL|R3_multi_backlog_all_skipped|messages=[{'content': '/keyword run a', ...}, {'content': '/keyword run b', ...}, {'content': '/keyword run c', ...}] next={'a': ..., 'b': ..., 'c': ...}
SUMMARY|passed=5|failed=2|total=7

# candidate 4c1f216（修复后）
PASS|R1_restart_skips_expired_repeat|messages=[] mem_next=2026-01-02 13:00:00 repo_next=2026-01-02 13:00:00 now=2026-01-01 14:00:00
PASS|R3_multi_backlog_all_skipped|messages=[] next={'a': '2026-01-02 13:00:00', 'b': '2026-01-02 14:00:00', 'c': '2026-01-02 15:00:00'}
SUMMARY|passed=7|failed=0|total=7
```

### 2.2 「难复现 → 冒烟」条款

缺陷可离线确定性复现（pre-fix R1/R3 失败），因此不走「仅冒烟作为验收依据」的降级路径。本轮仍执行了覆盖基本功能路径（启动/运行时循环、进房/退出、座位判定、点歌切歌/歌单守护、公告 notice/title/topic、关键字、timer）的既有测试冒烟 **345 passed**，并做了远端部署前只读健康冒烟；结论以独立探针 + 负向对照为主证据。

### 2.3 设计内不对称（如实记录）

一次性（`repeat=False`）过期定时器在 restart 后仍会立即触发 1 次并删除，与 `_load_timers()` / `resume()` 既有语义一致；本轮 R6 在 prefix/candidate 上结果相同，确认未被改动。

---

## 3. 证据与命令

- 目录：`docs/acceptance/blackbox-acceptance/2026-12-17-run46-timer-restart-backlog/`
  - `acceptance-contract.md`（v1.0，16 条 AC）
  - `precondition-report.md`（8 passed / 1 deferred）
  - `testing-checklist.md`
  - `execution-report.md`
  - `probes/run46_timer_restart_probe.py`（公开接缝 `TimerUseCases` 7 个用例：R1–R7）
  - `evidence/`：`candidate-binding.txt`、`probe-prefix.txt`、`probe-candidate.txt`、`pytest-full-candidate.txt`、`pytest-related-candidate.txt`、`pytest-smoke-candidate.txt`、`ruff-compileall.txt`、`startup-selfcheck.txt`、`negative-diff-scan.txt`、`pr-ci.txt`、`smoke-remote.txt`
- 关键命令（候选/基线临时检出内）：
  - `PYTHONPATH=src:. python -m pytest -q` → **3283 passed in 299.01s**（exit 0）
  - timer 相关 9 文件 → **50 passed in 2.36s**
  - 基本路径冒烟 22 文件 → **345 passed in 15.88s**
  - `PYTHONPATH=src:. python probes/run46_timer_restart_probe.py` → prefix 5/7（exit 1）、candidate 7/7（exit 0）
  - `uvx --python 3.13 --isolated ruff check --select F,E9 src/ushareiplay/modules/timer/use_cases.py tests/test_timer_pause.py` → 仅既有 F841；`compileall -q src` exit 0
  - 远端只读：`herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/run46_deploy_snap.sh && bash /tmp/run46_deploy_snap.sh > /tmp/run46_deploy_snap.out 2>&1"` + `pane read`

---

## 4. Deferred 与残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| AC-PROD 部署后运行态 | **deferred** | 本阶段禁止部署。合并后在 herdr 面板部署（`w1:p9` 拉代码至 squash SHA + SIGTERM 停旧三件套；`w1:pB` 启动 `bash ./run.sh`；Appium 健康不重启），两次快照（间隔 ≥5 分钟）确认：远端 HEAD == squash SHA、SharePlay 新 PID、Appium 200/ready、adb 双设备、主日志推进、新增 W/E/Traceback=0；详见 `docs/patrol/run46-deploy-report.md`。 |
| 真机 `/timer stop` → 长间隔 → `timer` 路径 | 观察（由部署后日志） | 离线探针覆盖单/多积压路径；生产下次真实重启触发时观察 `Timer manager started` 后无 `Triggering timer` 积压簇。 |
| 过期一次性定时器重启仍触发 | 已知设计内行为 | 与既有 `_load_timers`/`resume` 语义一致，非缺陷。 |
| `target_time` 非法（`ValueError`）的过期 repeat | 残留风险 | `_skip_expired_repeat_timers()` 捕获 `ValueError` 后 `continue` 不改期（既有路径）。 |

---

## 5. 结论与建议

1. **修复有效**：`TimerUseCases.start()` 在启动 `_timer_loop` 前调用既有 `_skip_expired_repeat_timers()`，stop→start 积压不再一次性补发，改为重排到下一个未来每日触发时刻并同步仓储；单/多积压、内存/仓储一致性均通过独立探针验证。
2. **无回归**：未过期重复、首次启动加载、pause/resume、一次性定时器、重复 start 行为与 prefix 一致；全量 3283 passed、timer 相关 50 passed、基本路径冒烟 345 passed；ruff/compileall/启动自检/差分扫描/CI 全绿。
3. **裁决：passed-with-deferred（pass 15 / fail 0 / deferred 1，总 16；不阻断合并）**。**可以进入 squash 合并 + 部署**；AC-PROD 由本节点在合并部署后按 §4 补验。验收阶段未合并、未部署、未改产品代码或远端状态。
