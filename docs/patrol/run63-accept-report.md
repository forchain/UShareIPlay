# run63 黑盒验收报告（驱动恢复链有界化 / 播放信息 None 保护 / Appium 诊断分支，PR #605）

- 主控/巡检 run：`run_a0ff92a9d953`；轮次：run63（2026-12-20 CST）。
- 本节点：task `task_a02a872ec166` / dispatch `ctx_dc19ddb4861b`（验收 worker）。
- 被测对象：PR **#605** `fix(runtime): run63 巡检必修项修复（驱动恢复链有界化、播放信息 None 保护、Appium 诊断分支）`
  - head：`baa778388929f1a4e77162190ccd3bdb78d577c4`（`origin/fix/run63-patrol-recovery`；与 `gh pr view 605` headRefOid 一致）
  - base：`efc015edb30ed1558d83c7f0de88c22829909e8c`（`origin/main`）；状态 OPEN / MERGEABLE / CLEAN；body 首行 `Closes #602/#603/#604`。
  - 修复报告：`docs/patrol/run63-fix-report.md`（PR 分支提交 `baa7783`）。
  - 改动：5 个运行期源文件（`driver_decorator.py`、`driver_lifecycle.py`、`network_bridge.py`、`container.py`、`broadcaster.py`）+ 6 个测试文件 + 修复报告（810 insertions / 24 deletions）。
- 方法：单 worker 独立黑盒验收；自写 `probes/run63_probe.py` 在 baseline（`origin/main`）与 candidate（PR head）两个独立 worktree 上同脚本执行；本地 pytest 全量/定向/冒烟；差分与日志静默扫描；只读 PR 元数据/CI。未访问远端设备、未部署、未投递机器人命令。
- 解释器：`/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python`（Python 3.13.3；pytest 9.0.2；selenium 4.15.2；urllib3 2.0.7）。
- 验收制品：`docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/`（`acceptance-contract.md` v1.0、`precondition-report.md`、`testing-checklist.md`、`execution-report.md`、`probes/`、`evidence/`）。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed（PASS-with-DEFER；无 fail）** |
| AC 计数 | **pass 21 / fail 0 / deferred 2（总 23）**；deferred 仅 `AC-E2E`（真机现场）与 `AC-PROD`（部署后） |
| M1（#602） | **passed**：quit 有界（baseline 5.010s → candidate 0.052s；默认 5.011s）；单请求 `Timeout(total=90)`；会话创建/reinit 重建均 `AppiumConnection(total=90)`；`dispatch_s` 两分支存在 |
| M2（#603） | **passed**：baseline TypeError+Traceback+NoneType 文案 → candidate 已知错误缓存、0 ERROR、1 条清晰 W；正常 dict 路径不变 |
| M3（#604） | **passed**：baseline 误导「无法连接 Appium」→ candidate「Appium 会话诊断/设备/ADB」；连接级错误文案不变 |
| 回归 | **passed**：全量 **3352 passed / 318.13s**；定向 baseline 89 → candidate 99 passed；冒烟 **409 passed / 19.32s**；CI `Test pass 5m29s` |
| 差分扫描 | **passed**：仅 5 src + 6 tests + 修复报告；config/scripts 未改；`diff --check` 干净；新增 src 行无 logger/emit/print/sleep/poll、无 `getattr(` |
| 日志静默 | **passed**：轮询/扫描路径未新增日志 |
| 锁平衡 | **passed**：`ui_session_lease.py` 未改；异常/恢复路径锁释放；定向与 architecture 测试全绿 |
| run62 P2-A~F | **passed（真机样本 deferred）**：P2 marker 所在代码路径均未修改；全量/冒烟覆盖 |
| **是否可进入 squash 合并 + 部署** | **可以**（AC fail 0；deferred 仅真机/部署后项，不阻断合并） |

> 一句话：**PR #605 用独立探针在 baseline 上复现了三项缺陷（旧 driver quit 拖满恢复、float 超时 total=None、会话创建无超时、None 播放信息 TypeError/Traceback、误导连接诊断），candidate 全部按预期修复（quit 5.010s→0.052s、`Timeout(total=90)`、`AppiumConnection(total=90)`、`dispatch_s` 可观测、已知错误缓存、Appium 会话诊断），全量 3352 passed、冒烟 409 passed、定向 89→99 passed、CI Test pass、差分/日志静默/锁平衡全绿；仅真机现场与部署后运行态 deferred，总判定 passed（PASS-with-DEFER），可进入 squash 合并 + 部署。**

---

## 1. AC 清单与结果（23 条）

| AC 编号 | 描述 | 方法 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC-M1-1 | 失效 driver `quit()` 有界 | 同探针：hanging quit 5s + `reinitialize` 墙钟 | baseline 阻塞完整 quit；candidate ≤ `quit_timeout` | baseline `elapsed=5.010s`；candidate `0.052s`；默认 `5.011s` | **pass** |
| AC-M1-2 | 单请求共享 `http_timeout` 总预算 | 同探针：`_apply_http_timeout(90)` 池参数 | baseline float→total=None；candidate `Timeout(total=connect=read=90)`+`retries=False` | 符合 | **pass** |
| AC-M1-3 | 会话创建有界 | 同探针：捕获 `webdriver.Remote` 执行器 | baseline str；candidate 有界 `AppiumConnection` | baseline str；candidate total=90 | **pass** |
| AC-M1-3b | reinit 重建 driver 有界 | 同探针：reinit 后检查新 driver | candidate total=90 | baseline total=None；candidate total=90 | **pass** |
| AC-M1-4 | `dispatch_s` 阶段观测 | 同探针：成功/失败 recovery ctx | candidate 两分支均有 | baseline 均无；candidate 均有 | **pass** |
| AC-M1-5 | W4 gap 的 cleanup 增量有界 | 同探针 + 默认边界 | candidate cleanup ≤5s，gap 不被 quit 放大 | modeled gap 90.05s；默认 cleanup 5.011s | **pass**（真机 gap deferred） |
| AC-M1-6 | 失败不无限重试且释放锁 | candidate 定向测试 + 锁探针 | 单次 attempt、锁释放 | 单次 attempt、`locked=False` | **pass** |
| AC-M1-7 | 正常读路径不变 | 同探针：正常调用 | 返回原值、无 recovery 事件 | 符合 | **pass** |
| AC-M2-1 | None 播放信息不抛 TypeError/Traceback | 同探针：fake manager 返回 None | 已知错误缓存、0 ERROR、1 条清晰 W | baseline TypeError+TB；candidate 符合 | **pass** |
| AC-M2-2 | 正常 dict 路径不变 | 同探针：正常曲目变更 | state 清除、一次广播 | 符合 | **pass** |
| AC-M3-1 | W3C server-side → 设备/ADB 诊断 | 同探针：`SessionNotCreatedException` | candidate 不再报「无法连接」 | baseline 误导；candidate 会话诊断 | **pass** |
| AC-M3-2 | 连接级错误诊断不回归 | 同探针：`ConnectionError`/`OSError(65)` | 保留原连接诊断 | 两版本一致 | **pass** |
| AC-M3-3 | 架构护栏（不 import selenium） | candidate 定向 pytest | architecture 通过 | 通过 | **pass** |
| AC-REG-1 | 候选全量 pytest | candidate `pytest -q` | 0 failed / 0 skipped | **3352 passed / 318.13s** | **pass** |
| AC-REG-2 | 定向 pytest baseline vs candidate | 8 个测试文件 | 全绿、candidate 含新用例 | **89 → 99 passed** | **pass** |
| AC-REG-3 | 正常路径冒烟 | 31 个测试文件（邀请/上麦/消息/Timer/补漏/QQ 音乐） | 全绿 | **409 passed / 19.32s** | **pass** |
| AC-REG-P2 | run62 所述 P2-A~F 旧签名不回归 | 差分 + 全量/冒烟 + architecture | 未改相关路径、测试全绿 | 相关路径均未改；测试全绿 | **pass**（真机样本 deferred） |
| AC-LOG | 轮询/扫描路径不新增日志 | 新增 src 行扫描 | 无 logger/emit/print/sleep/poll | 无 | **pass** |
| AC-LOCK | `ui_lock`/`chat_backfill` 配平、语义未改 | diff + 锁探针 + 测试 | 锁文件未改、异常释放 | 符合 | **pass** |
| AC-DIFF | 差分仅预期变更 | diff stat/name-only/check | 仅 5 src + 6 tests + 修复报告 | 符合；config/scripts 未改 | **pass** |
| AC-CI | PR CI 与可合并性 | `gh pr checks` / `pr view` | Test pass / CLEAN | `Test pass 5m29s`；MERGEABLE/CLEAN | **pass** |
| AC-E2E | 真机现场触发（长滚动、真实 ADB 超时、邀请/上麦/发言/音乐、P2 样本） | 需真实设备/房间 | — | 未执行（环境限制） | **deferred** |
| AC-PROD | 部署后运行态复核 | 需合并 + 部署 | — | 验收阶段禁止部署 | **deferred** |

**计数：pass 21 / fail 0 / deferred 2（总 23）**

---

## 2. 缺陷复现与修复验证口径

### 2.1 探针判别力（baseline vs candidate，同一脚本）

```text
# baseline origin/main efc015e
RESULT|AC-M1-1|PRE-FIX|quit_timeout_supported=False reinit_ok=True quit_calls=1 elapsed_s=5.010
RESULT|AC-M1-2|PRE-FIX|timeout_is_float=90.0 urllib3_from_float(total=None,connect=90.0,read=90.0) retries=False
RESULT|AC-M1-3|PRE-FIX|session_command_executor_type=str value='http://127.0.0.1:4723'
RESULT|AC-M1-3b|PRE-FIX|reinit_ok=True rebuilt_new_object=True rebuilt_executor=AppiumConnection total=None
RESULT|AC-M1-4|PRE-FIX|retry_returned='ok' reinitialized_ctx_has_dispatch_s=False failed_ctx_has_dispatch_s=False
RESULT|AC-M2-1|PRE-FIX|cache_error="'NoneType' object does not support item assignment" errors=1 traceback=True
RESULT|AC-M3-1|PRE-FIX|server_first='[网络连接诊断] 无法连接到 Appium 服务器 ...'

# candidate baa7783
RESULT|AC-M1-1|PASS|quit_timeout_supported=True reinit_ok=True quit_calls=1 elapsed_s=0.052
RESULT|AC-M1-2|PASS|helper_present=True timeout_total=90.0 connect=90.0 read=90.0 retries=False
RESULT|AC-M1-3|PASS|session_command_executor=AppiumConnection total=90.0 retries=False
RESULT|AC-M1-3b|PASS|reinit_ok=True rebuilt_new_object=True rebuilt_executor=AppiumConnection total=90.0
RESULT|AC-M1-4|PASS|retry_returned='ok' reinitialized_ctx_has_dispatch_s=True failed_ctx_has_dispatch_s=True
RESULT|AC-M2-1|PASS|cache={'error': 'Failed to get playback info', ...} errors=0 traceback=False warnings=['Failed to get song info: Failed to get playback info']
RESULT|AC-M3-1|PASS|server_first='[Appium 会话诊断] Appium 服务器已响应 (...)'

# 两版本均不变（回归/不变量）
AC-M2-2 PASS / AC-M3-2 PASS / AC-REG-DRV PASS / AC-LOCK-1 PASS
```

- baseline 结果中 `AC-M1-3b` 的执行器是 `AppiumConnection`（`_apply_http_timeout` 已存在），但 `timeout` 为 float → `total=None`；candidate 为 `Timeout(total=90)`。这精确对应「单请求可超 90s」的根因。

### 2.2 测试数字

| 类别 | baseline（origin/main `efc015e`） | candidate（PR head `baa7783`） |
|---|---:|---:|
| 定向 8 文件 pytest | **89 passed**（2.80s） | **99 passed**（3.21s，+10 新用例） |
| 全量 pytest | 未单独跑（定向已作差分） | **3352 passed / 0 failed / 0 skipped**（318.13s） |
| 正常路径冒烟 31 文件 | — | **409 passed**（19.32s） |
| 自写探针 | 8 PRE-FIX + 4 PASS | **12 PASS** |
| PR CI | — | **Test pass 5m29s**；MERGEABLE/CLEAN |

### 2.3 差分扫描结论

- 改动仅：`driver_decorator.py`（+6/-1）、`driver_lifecycle.py`（+30/-4）、`network_bridge.py`（+28）、`container.py`（+33/-4）、`broadcaster.py`（+11）、6 个测试文件、修复报告。
- `config.yaml` / `config.local.yaml` / `appium.sh` / `run.sh` 未改；`git diff --check` 无输出。
- 新增 src 行 **无** `logger.(info|warning|error|debug)`、`obs.emit`、`print(`、`sleep/poll/while`；**无** 新增 `getattr(` 动态属性访问（唯一既有 `getattr` 在 `driver_decorator._get_driver_recovery_context`，本轮未改）。
- P2-A~F marker 所在文件（`gesture_handler.py`、`seat_panel_driver.py`、`soul_handler.py`、`key_actions.py`、`message_manager.py`、`qq_music_handler.py` 等）均未修改；与 P2 路径相交的只有 `tests/test_timer_pause.py`（新增 W3 回归用例）。

### 2.4 「难复现 → 冒烟」条款

- 可离线确定性复现的项（M1 quit 边界、单请求预算、会话创建、None 播放信息、诊断分支）全部用 baseline/candidate 同探针做了「修复前失败 / 修复后通过」对照，不以冒烟替代。
- 真机项（真实外部 ADB `getprop` 60s 超时、真实长时滚动、真实邀请/上麦/发言/音乐播放、P2-A~F 现场样本）无法在本环境复现：以全量 pytest 3352 + 冒烟 409 保证基本功能未受影响，并明确标 `AC-E2E` **deferred**，不伪造通过。

---

## 3. 证据与命令

- 目录：`docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/`
  - `acceptance-contract.md`（v1.0，23 条 AC）
  - `precondition-report.md`（9/9 passed）
  - `testing-checklist.md`
  - `execution-report.md`
  - `probes/run63_probe.py`（自写差分探针：M1/M2/M3 + 回归/锁）
  - `evidence/`：`probe-baseline.txt`、`probe-candidate.txt`、`quit-bound-default.txt`、`pytest-targeted-baseline.txt`、`pytest-targeted-candidate.txt`、`pytest-full-candidate.txt`、`pytest-smoke-candidate.txt`、`diff-scan.txt`、`diff-log-silence.txt`、`pr-metadata.txt`、`preconditions.txt`、`import-compile-selfcheck.txt`
- 关键命令：
  - baseline/candidate worktree：`git worktree add --detach /tmp/run63-old origin/main`；`git worktree add --detach /tmp/run63-cand origin/fix/run63-patrol-recovery`
  - 探针：`cd /tmp/run63-{old,cand} && PYTHONPATH=src .../python <probes/run63_probe.py>`
  - 全量：`cd /tmp/run63-cand && PYTHONPATH=src .../pytest -q` → **3352 passed in 318.13s**
  - 定向：8 文件 → baseline 89 / candidate 99 passed
  - 冒烟：31 文件 → **409 passed in 19.32s**
  - 默认边界：hanging quit 7s → `reinit elapsed 5.011s`；`REINIT_QUIT_TIMEOUT_SECONDS=5.0`
  - 自检：imports ok；`compileall -q src` ok

---

## 4. Deferred 与残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| AC-E2E 真机现场触发 | **deferred** | 需真实设备/房间：真实外部 ADB 链路 `getprop` 60s 超时、长时滚动、真实邀请/上麦/发言/音乐播放、P2-A~F 现场样本。本轮以全量 3352 + 冒烟 409 覆盖基本功能，不伪造现场样本。部署后在 run64 巡检按 `driver.request_timeout`/`reinit`/`state.ready`/`broadcaster` 新增样本复核。 |
| AC-PROD 部署后运行态 | **deferred** | 验收阶段禁止部署。合并部署后两次快照（间隔 ≥5 分钟）确认：远端 HEAD == squash SHA、SharePlay 新 PID、Appium 200/ready、adb 双设备、主日志推进、新增 W/E/Traceback=0、events 无异常 `recovery.*` 风暴；详见 `docs/patrol/run63-deploy-report.md`（由部署节点产出）。 |
| W4 设备侧残余 | 残留风险 | 设备/ADB 持续不可用时，每次 reinit 仍需等 Appium `adbExecTimeout=60s`；连续多轮 `state.ready` gap 仍可能 >300s。这是设备侧固有恢复耗时，非 quit 放大；本轮未加 attempt cap（限制尝试会推迟恢复、拉长空窗）。 |
| 353s 空档根因 | 残留风险 | 10:17:03 timeout → 10:22:56 reinit.start 的 353s 空档未在本阶段确认；已补 `dispatch_s` 观测，部署后按新样本区分「检测→派发」与「reinit 执行」。 |
| `elapsed_s > 90` 极端情形 | 残留风险 | urllib3 `TotalTimeout` 对服务端慢速逐字节发送仍按单次 recv 计超时（框架限制）；未引入 watcher 线程。部署后若仍见 `elapsed_s > 90+容差`，按新样本再查。 |
| M3 分类依赖异常形状 | 残留风险 | 使用 `msg`+`stacktrace` 判定 W3C 错误；若未来替换非 selenium 客户端或异常被二次包装丢失属性，需复核分类。 |
| 恢复失败 ERROR 风暴 | 观察 | 未新增 attempt cap、未加大退避；多次失败仍每 attempt 产生 `driver.reinit.error`+`recovery.failed` ERROR 事件；下一轮按事件计数观察。 |
| quit 超时后旧会话 | 设计选择 | daemon 线程超时后本地放弃，交给 Appium 回收；可能短暂残留旧会话，但消除 90s 阻塞是目标。 |

---

## 5. 结论与建议

1. **修复有效**：三项必修（M1 #602、M2 #603、M3 #604）均由独立探针在 baseline/candidate 同口径下证明「修复前失败 / 修复后通过」；新增 10 个回归用例，全量 3352 passed。
2. **无回归**：正常 dict 播放路径、正常读路径、连接级诊断、UI 锁释放均保持；P2-A~F 代码路径未改；全量/冒烟/architecture/CI 全绿；差分仅预期文件，config/scripts 未动，日志静默。
3. **裁决：passed（PASS-with-DEFER；pass 21 / fail 0 / deferred 2，总 23）**。**可以进入 squash 合并 + 部署**；`AC-E2E` 与 `AC-PROD` 由部署后巡检/部署节点按 §4 复核。验收阶段未合并、未部署、未修改 PR 实现、未访问远端设备。

---

## 6. 交付与提交

- 本报告与 `docs/acceptance/blackbox-acceptance/2026-12-20-run63-patrol-recovery/**` 提交到 `fix/run63-patrol-recovery` 分支。
- 提交姿势：`git fetch origin` → `git checkout --detach origin/fix/run63-patrol-recovery` → 提交（父节点 = PR head `baa7783`）→ `git push origin HEAD:fix/run63-patrol-recovery`（fast-forward，无 `--force`，不 push `main`）。
- 推送后 PR #605 head 前进为本次 docs 提交；合并前应确认新 head 的 CI 绿（docs-only 变更，预期不影响 `Test`）。
- 验收报告提交 SHA 与推送结果见 worker_done 与 PR #605 时间线。
