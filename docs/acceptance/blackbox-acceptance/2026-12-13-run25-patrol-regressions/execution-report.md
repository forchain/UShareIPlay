# Execution Report — run25 黑盒验收（PR #580）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run25-blackbox-acceptance-580
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v1.0 / 2026-12-13 01:09 CST

## Run Summary
- Run status: **partially passed**
- Started at: 2026-12-13 01:09:21 CST
- Ended at: 2026-12-13 01:15:19 CST
- Timezone: CST (UTC+08:00)
- Command/interface:
  - 探针：`PYTHONPATH=$PWD/src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/probes/run25_blackbox_probe.py`
  - 回归：`PYTHONPATH=$PWD/src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest -q`
- Environment/account scope: 独立 worktree `run25-accept`，HEAD `8066dd675be45e52dc64a3023baf54a5446ee11a`；Python 3.13.3 / pytest 9.0.2；不接真机、不读远端日志。
- Safety limits: 未合并、未部署、未修改 `src/`。
- Isolation mode: 独立 worktree + 自写探针（未 import `tests.*`；开发者回归测试只作为「受影响面回归」，不用于判定修复成立）。
- Agent allocation and closure: 单 worker（本任务未启动子代理）；验收结束后关闭。

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-P1A | TEST-P1A | 单座位异常局部降级 | passed | [AC-P1A](#ac-p1a--test-p1a) |
| AC-P1A2 | TEST-P1A2 | 真实失败不被吞 | passed | [AC-P1A2](#ac-p1a2--test-p1a2) |
| AC-P1B1 | TEST-P1B1 | 清障、不按返回 | passed | [AC-P1B](#ac-p1b--test-p1b1b2b3) |
| AC-P1B2 | TEST-P1B2 | 清障日志节制 | passed | 同上 |
| AC-P1B3 | TEST-P1B3 | 不可见 X 不点击 | passed | 同上 |
| AC-P1B4 | TEST-P1B4 | 真机清障效果 | deferred | [Deferred](#deferred-清单) |
| AC-P1C0 | TEST-P1C0 | 修复前同口径 | passed（推断） | [AC-P1C](#ac-p1c--test-p1c0c1c2c3c4) |
| AC-P1C1 | TEST-P1C1 | 960→3 次尝试 | passed | 同上 |
| AC-P1C2 | TEST-P1C2 | 人数变化重开闸 | passed | 同上 |
| AC-P1C3 | TEST-P1C3 | 新人数同样 3 次 | passed | 同上 |
| AC-P1C4 | TEST-P1C4 | 退避曲线 | passed | 同上 |
| AC-P1C5 | TEST-P1C5 | 真机熔断恢复 | deferred | [Deferred](#deferred-清单) |
| AC-P1D | TEST-P1D | 下游 E/W 有界 | passed（推断） | [AC-P1D](#ac-p1d--test-p1d) |
| AC-P2A | TEST-P2A | 60s 能力写入 | passed | [AC-P2](#ac-p2--test-p2a) |
| AC-P2B | TEST-P2B | 慢命令不再杀 Appium | deferred | [Deferred](#deferred-清单) |
| AC-P2C | TEST-P2C | 不与 #570 叠加 | passed | 同上 |
| AC-P3A | TEST-P3A | mismatch 降级 | passed | [AC-P3](#ac-p3--test-p3ap3b) |
| AC-P3B | TEST-P3B | 重试/best-effort 不变 | passed | 同上 |
| AC-P3C | TEST-P3C | 真机 24h W=0 | deferred | [Deferred](#deferred-清单) |
| AC-REG1 | TEST-REG1 | 全量 pytest | passed | [AC-REG](#ac-reg--test-reg1reg2) |
| AC-REG2 | TEST-REG2 | 受影响模块 pytest | passed | 同上 |
| AC-REG3 | TEST-REG3 | chat.log/回声回归 | deferred | [Deferred](#deferred-清单) |
| AC-SMOKE1～4B | TEST-SMOKE1～4B | 座位/命令/歌单/配置 | passed | [AC-SMOKE](#ac-smoke--test-smoke1smoke4b) |
| AC-SMOKE5 | TEST-SMOKE5 | 进出房/播放等离线回归 | passed | [AC-SMOKE5](#ac-smoke5--test-smoke5) |
| AC-SMOKE6 | TEST-SMOKE6 | 真机冒烟 | deferred | [Deferred](#deferred-清单) |
| AC-NEG1 | TEST-NEG1 | 无静音/屏蔽/放宽 | passed | [AC-NEG](#ac-neg--test-neg1neg2) |
| AC-NEG2 | TEST-NEG2 | 验收不改生产代码 | passed | 同上 |

## Evidence Sections

### AC-P1A / TEST-P1A
- Purpose: 单个座位探测失败只让该位身份未知，不中断整轮重扫。
- Result: **passed**
- Execution timestamp: 2026-12-13 01:09:21 CST
- External system/location: 本 worktree，内存探针（生产 `SeatObservationService` + 自写 fake panel）。
- Manual verification path: 重跑探针，查看 `PASS|AC-P1A` 行。
- Identifiers: 12 座完整布局；1 号抛 `RuntimeError("stale element...")`；3 号返回 `Bob`。
- Observed fields: `result=True, last_rescan_ok=True, probed=[1, 3], seat3='Bob', seat1(occupied,username)=(True,None), rescan_traceback_E=0`。
- Expected fields: 继续探测 3 号、`last_rescan_ok=True`、无 rescan Traceback。
- Pass/fail basis: 全部字段相符。
- Residual risk: 真机上 stale 异常类型/时序不同；离线用同名异常路径复现。
- 档位: 【已证实】在离线行为层。

### AC-P1A2 / TEST-P1A2
- Purpose: 局部降级不得把面板级真实失败吞成成功。
- Result: **passed**
- Observed fields: `result=False, last_rescan_ok=False, panel_failure_W=1`。
- Pass/fail basis: 面板展开失败仍返回失败并留下 WARNING，未把 `last_rescan_ok` 写成 True。
- 档位: 【已证实】。

### AC-P1B / TEST-P1B1～B3
- Purpose: 面板按钮不在页面时点可见遮挡层 X 后重试；绝不盲按返回；不可见 X 不点。
- Result: **passed**
- Observed fields:
  - `PASS|AC-P1B1|...|desks=6, overlay_key=['room_info_close'], overlay_clicked=True, expand_clicked=True, press_back_calls=0`
  - `PASS|AC-P1B2|...|INFO=1, W=0`
  - `PASS|AC-P1B3|...|result=None, overlay_clicked=False, press_back_calls=0`
- Pass/fail basis: 清障成功恢复 6 桌；只点渲染在屏的 X；没有任何 `press_back`；不可见时如实失败。
- Residual risk: 真机遮挡层可能不止 `BLOCKING_OVERLAY_CLOSE_KEYS` 的 5 个 key；本轮只验证清单内行为与「不按返回」约束。真机覆盖率见 deferred AC-P1B4。
- 档位: 【已证实】离线；真机效果【未验证】。

### AC-P1C / TEST-P1C0～C4
- Purpose: 同一专注人数 24h 重扫尝试与日志有界；人数变化能重新开闸。
- Result: **passed（C0 为推断）**
- Observed fields:
  - `PASS|AC-P1C1|...|ticks=960, rescan_attempts=3, focus_rescan_failures=3, exhausted(5)=True, W=3, E=0`
  - `PASS|AC-P1C2|...|attempts_before=3, after_focus_change=4, target=6`
  - `PASS|AC-P1C3|...|total_attempts=6, expected=6`
  - `PASS|AC-P1C4|...|backoff_seconds=[30.0, 60.0, 120.0, 240.0, 480.0, 900.0, 900.0]`
  - `PASS|AC-P1C0|...|reconstructed_old_algorithm_attempts=960 (90s tick x 960)`
- Pass/fail basis: 同口径 960 tick 下，修复后 3 次尝试、3 条 W、0 条 E；修复前重建 960 次。【已证实】的是修复后计数；修复前 960 是按报告旧算法复刻的【推断】，不是从旧提交实际运行。
- Residual risk: 真机一轮可能不是严格 90s；但 3 次熔断上限与 900s 退避上限不依赖精确节奏。
- 档位: 【已证实】修复后；【推断】修复前对照。

### AC-P1D / TEST-P1D
- Purpose: P4–P7 下游周期性签名是否随 P1 有界。
- Result: **passed（离线推断）**
- Observed: 24h 模拟中重扫失败仅 3 次，W=3、E=0；下游 `_toggle` / `drawer_session` / `react_to_page` 的刷屏次数不会超过这 3 次尝试的边界。
- Pass/fail basis: 计数有界 ≤24（报告阈值）；探针未观察到 `Error during expand_rescan_and_collapse`。
- Residual risk: 如果 P4–P7 有独立触发源，离线探针无法证明其消失。真机 24h 签名清零见 AC-P1B4/P1C5 的部署复核。
- 档位: 【推断】；独立触发源【未验证】。

### AC-P2 / TEST-P2A
- Purpose: `appium:adbExecTimeout=60000` 确实写入 session。
- Result: **passed**
- Observed: `appium:adbExecTimeout=60000, executor=http://127.0.0.1:4723`。
- Pass/fail basis: 假 `webdriver.Remote` 捕获到的 capabilities 中值为 60000。
- AC-P2C: diff 仅新增常量与一行 `set_capability`；`_init_driver` 没有新增重试循环，未与 #570 叠加（`evidence/fix-diff-src.patch`）。
- Residual risk: 真机慢命令是否已完全不再撞超时，需要部署后 24h 日志。
- 档位: 【已证实】能力写入；真实超时效果【未验证】。

### AC-P3 / TEST-P3A、P3B
- Purpose: 在线人数 mismatch 只记 DEBUG；重试一次与 best-effort 更新不变。
- Result: **passed**
- Observed:
  - `PASS|AC-P3A|...|result=True, mismatch[W]=0, mismatch[D]=1, still_mismatch[W]=0, still_mismatch[D]=1`
  - `PASS|AC-P3B|...|drawer_open_calls=2, presence_updates=[['小明', '小红']]`
- Pass/fail basis: 同签名 WARNING 为 0，DEBUG 保留；抽屉确实重新打开两次；名单仍以 best-effort 更新。
- Residual risk: 真机 24h `[W]` 9→0 需部署日志复核。
- 档位: 【已证实】离线；真机计数【未验证】。

### AC-REG / TEST-REG1、REG2
- Purpose: 受影响面与全量回归。
- Result: **passed**
- Observed:
  - `3220 passed in 297.50s (0:04:57)`，0 failed。
  - 受影响 4 个测试文件：`test_seat_observation.py` 101、`test_seat_panel_driver.py` 69、`state/test_online_list_scraper.py` 21、`test_app_controller_bridge_reuse.py` 4，共 195 个测试，全部在全量套件中通过。
- Manual verification: `evidence/pytest-full.txt`、`evidence/affected-test-counts.txt`。
- 档位: 【已证实】。

### AC-SMOKE / TEST-SMOKE1～SMOKE4B
- Purpose: 座位 1~12、聊天命令、歌单读取、配置覆盖。
- Result: **passed**
- Observed:
  - `accepted=[1..12], rejected=[]`
  - `play=play/('周杰伦','晴天'), seat=seat/('3',), enter=enter, exit=exit, unknown=None`
  - `first='周杰伦 - 晴天', empty_error='Playlist content is empty'`
  - `device.name='local', room_owner='BaseOwner', element='id/base'`
  - `element='id/local'` + WARNING `检测到 config.local.yaml 中覆盖了元素定义: soul.elements...`
- 档位: 【已证实】离线。

### AC-SMOKE5 / TEST-SMOKE5
- Purpose: 进出房、播放、歌单、配置等离线冒烟。
- Result: **passed**
- Observed: `112 passed in 2.43s`（8 个测试文件：exit command、party invite room、room admin、prefix routing、playback use cases、playlist parser、qq music playlist info、config loader）。
- 档位: 【已证实】离线回归。

### AC-NEG / TEST-NEG1、NEG2
- Purpose: 修复不得靠静音/屏蔽分支/放宽断言；验收不得改生产代码。
- Result: **passed**
- Observed from `evidence/negative-diff-scan.txt`:
  - 变更的 `src/` 文件仅 5 个：`online_list_source.py`、`seat_panel_driver.py`、`container.py`、`seat/ledger.py`、`seat/use_cases.py`。
  - 删除的 `logger.warning` 仅 2 条（均为 `Online users count mismatch` 目标行）；新增 `logger.warning/error` 0 条。
  - 无 `logging.disable`、无 `setLevel`、无大范围日志级别修改。
  - 新增 `except` 集中在：清障时探测 5 个关闭键（失败就 `continue`）、`is_displayed` 缺失（窄 `AttributeError: pass`，视为可见）、单座位探测异常（`debug` 后继续下一座）。
- 说明：`except AttributeError: pass` 是唯一新增的 `pass`；它是「第三方元素没有 `is_displayed()` 时按可见处理」的窄兼容分支，不是吞掉业务异常。AC-P1B3 已独立验证不可见 X 不会被点。
- 档位: 【已证实】diff 层；该兼容分支在真实 Appium 元素上的必要性【未验证】。

## Exception Evidence
| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-13 01:08 CST | TEST-P3B | 探针期望 `presence_updates=[['小红','小明']]`，实际 Unicode 排序为 `[['小明','小红']]` | test_defect | 修正探针期望顺序后重跑 | 18/18 passed | passed |
| 2026-12-13 01:09 CST | TEST-P1B4/P1C5/P2B/P3C/REG3/SMOKE6 | 验收 worktree 无真机、无生产 24h 日志 | deferred_environment | 写成部署后 AC，明确责任方与判定阈值 | 不重试 | deferred |

## Chronology
| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 01:02 | Testing Agent | 读取 skill、协调者备注、PR diff | 准备 | 完成 | COORDINATOR-NOTES.md、fix-diff |
| 01:08 | Testing Agent | 编写独立探针并首次执行 | TEST-P* | 17/18，1 条探针期望错误 | `probe-output.txt`（已覆盖） |
| 01:09:21 | Testing Agent | 修正探针后重跑 | AC-P1/P2/P3/SMOKE | 18/18 passed | `evidence/probe-output.txt` |
| 01:09:32 | Testing Agent | 全量 pytest | AC-REG1 | 3220 passed | `evidence/pytest-full.txt` |
| 01:09:32 | Testing Agent | diff 负面扫描 | AC-NEG1/P2C | passed | `evidence/negative-diff-scan.txt` |
| 01:14:53 | Testing Agent | 采集 worktree/环境/PR 证据 | 前置条件 | passed | `evidence/preconditions.txt`、`pr-state.json` |
| 01:15:16 | Testing Agent | 8 个冒烟测试文件 | AC-SMOKE5 | 112 passed | `evidence/pytest-smoke-surfaces.txt` |
| 01:15:19 | Testing Agent | 汇总报告 | 全部 | partially passed | 本文件 |

## Deferred 清单

| AC | 未验证内容 | 为什么 deferred | 复核责任方 | 复核时间 | 判定标准 |
| --- | --- | --- | --- | --- | --- |
| AC-P1B4 | 真机房间内遮挡层清障是否真正解除 90s 重扫循环 | 验收 worktree 无真机/无生产日志 | 部署任务（F） | 部署后 24h | `座位面板按钮不在页面` / `_toggle 未找到座位面板按钮` 不再每 90s 周期性出现；同一专注人数重扫 ≤3 次 |
| AC-P1C5 | 真机熔断后专注人数变化能否恢复座位跟踪 | 需要真实房间与真实人数变化 | 部署任务（F） | 部署后 24h | 同一人数最多 3 次重扫；人数变化后重新出现重扫且座位快照与实际一致，不出现「永久不跟踪」 |
| AC-P2B | 20–60s 慢 adb 命令是否不再触发 `_init_driver` E / Appium 退出 | 需要真实 Tailscale 设备与 24h 日志 | 部署任务（F） | 部署后 24h | `_init_driver` E 计数由基线 3/24h 降为 0/24h；Appium 进程无 uncaughtException 退出 |
| AC-P3C | 真机 24h `Online users count mismatch` 的 `[W]` 是否 9→0 | 需要生产 24h 日志 | 部署任务（F） | 部署后 24h | `[W]` 同签名计数 = 0；对应 `[D]` 计数 ≥9 或按实际人数变化出现 |
| AC-REG3 | chat.log 重复率、跨路径回声对数是否保持 0 | run25 未改 chat 去重路径；需生产日志才能算重复率/回声对数 | 部署任务（F） | 部署后 24h | chat.log 重复记录率 0；跨路径回声对数 0；run24 行为无回退 |
| AC-SMOKE6 | 真机座位 1~12 解析、进出房、歌单/播放读取 | 需要真机 UI | 部署任务（F） | 部署后首次冒烟 | 12 座快照正确；进出房成功；歌单首曲/播放状态读取正确 |

## Final Decision
- Accepted（离线已证实）: AC-P1A、AC-P1A2、AC-P1B1、AC-P1B2、AC-P1B3、AC-P1C1、AC-P1C2、AC-P1C3、AC-P1C4、AC-P2A、AC-P2C、AC-P3A、AC-P3B、AC-REG1、AC-REG2、AC-SMOKE1～4B、AC-SMOKE5、AC-NEG1、AC-NEG2。
- Failed: 无（离线范围未发现产品缺陷）。
- Blocked/reopened: 无。
- Skipped force majeure: 无。
- Deferred: AC-P1B4、AC-P1C5、AC-P2B、AC-P3C、AC-REG3、AC-SMOKE6（均由部署任务 F 在部署后复核）。
- 总结论: **partially passed**。修复在离线可观测层面成立；真机清障/熔断恢复、真实 adb 超时与 24h 日志签名清零尚未验证，不能据此宣称完全通过。
- Open development demands: 无新增（若部署后 deferred AC 失败，交回开发）。
- Residual risk:
  1. AC-P1D 的下游签名清零是【推断】；若 P4–P7 有独立触发源，需下一轮单独定根因。
  2. 清障只覆盖 5 个已知关闭键；未知浮层仍会走退避/熔断，不会死循环，但可能无法立即恢复。
  3. `except AttributeError: pass` 的兼容分支依赖真实元素行为，离线只验证了不可见 X 不点。
- User follow-up required: 部署后按上表复核 deferred AC；本验收不合并、不部署。
