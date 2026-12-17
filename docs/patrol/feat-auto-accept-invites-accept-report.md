# feat-accept 黑盒验收报告（自动接受上座 / 上麦邀请弹窗 / PR #596 head `f96f792`）

- 任务：`task_8f608a25af6c`（dispatch `ctx_ba8f4451fa8c`）；Run `run_58419f79fe4c`；上游 feat-fix：`task_3755723b0706`（dispatch `ctx_04c68e7824ae`）。
- 被测对象：PR **#596** `feat(ui): 自动接受上座与上麦邀请弹窗`
  - head：`f96f792dc0bfba5cec48935b8a59f566d9fbaf86`（`origin/feat/auto-accept-invite-dialogs`、feat worktree `/Volumes/Data/orca/workspaces/UShareIPlay/feat-auto-accept-invites` 一致）；base `e32ed2cd65fe854ef8a60d40707b629081af0e0e`（`origin/main`）。
  - 实现报告：`docs/feat/auto-accept-invite-dialogs.md`（分支内提交 `f96f792`，合并后进入 main）。
  - 改动：6 文件 415 行新增 —— `config.yaml`（+2 开关、+4 元素 key）、`seat_invite_accept.py`（40 行）、`mic_invite_accept.py`（40 行）、`event_manager.py`（+3 行优先级）、`tests/test_auto_accept_invite_dialogs.py`（245 行）、实现报告（80 行）。
- 方法：单 worker 只读验收；独立执行证据（候选工作区 pytest / 静态检查 / pre-fix 负向对照 / 远端只读快照）；产物目录 `docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/`。
- 解释器：feat worktree `.venv`（Python 3.13，`uv run pytest`）。
- 范围决定：用户 2026-12-18 00:18 CST 明确 **端到端真实弹窗复现本轮不做也不阻塞验收**（需真人房主/群主在机器人在线时发邀请，无法自动化；不制造邀请、不找真人配合、不点掉 Note9 现场弹窗）；验收依据 = **单元测试全绿 + 冒烟通过**，上线后由用户手动实测。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **passed-with-deferred（不阻断合并/部署）** |
| AC 计数 | **pass 12 / fail 0 / deferred 1（AC-E2E-REAL 用户明确排除的未验证项，总 13）** |
| 新测试定向 | `uv run pytest tests/test_auto_accept_invite_dialogs.py -q` → **13 passed in 0.52s**，EXIT=0 |
| 全量单测 | `uv run pytest -q` → **3299 passed in 291.70s (0:04:51)**，EXIT=0 |
| 负向对照 | pre-fix `e32ed2c` 上同测试 → **11 failed, 2 passed**（2 个 passed = 两开关关闭不点用例，pre-fix 本就无事件不点） |
| 基本路径冒烟 | 22 测试文件 → **398 passed in 16.09s**，SMOKE_EXIT=0 |
| 静态/启动自检 | ruff `F,E9` All checks passed；compileall exit 0；4 新 key / 2 开关 / 事件注册 / `_PRIORITY_EVENT_KEYS` 自检全 True |
| 差分扫描 | 仅 6 文件；src 新增行无 getattr/print/except/pass/TODO |
| PR CI | `Test pass 5m38s`；CLEAN / MERGEABLE |
| 合并 | squash `38a22d7a7979d21d9351b60887fb558ee4b1041d`；PR=origin/main=本地 HEAD 三处一致；单一提交 |
| 部署 | herdr 面板：`w1:p9` 拉代码 + SIGTERM 停旧；`w1:pB` 启新；Appium 未重启；远端 HEAD = squash SHA；见 `docs/patrol/feat-auto-accept-invites-deploy-report.md` |
| 真机端到端 | **未做（deferred / 未验证项）**：需真人配合触发，本轮未做端到端验证，以单测 + 冒烟作为验收依据；功能上线后由用户手动实测，若发现 bug 再另开修复轮次 |

> 一句话：**PR #596 新增两个独立邀请弹窗事件（上座点「同意」、上麦点「接受」）及配置开关；13 新测试 + 3299 全量 + 398 冒烟 + pre-fix 负向对照（11 failed）证明有效且不误点，已 squash 合并（`38a22d7a`）并在 herdr 面板部署至 `ushare-play-103`；真机端到端按用户决定记为未验证项。**

---

## 1. AC 清单与结果（13 条）

| AC | 描述 | 方法/证据 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC-SHA | 被测构建 = PR #596 `f96f792` | `evidence/candidate-binding.txt` | PR head = 远端分支 = worktree HEAD | 三处 `f96f792dc0bfba5cec48935b8a59f566d9fbaf86`；base `e32ed2c`；6 文件 / 415 行 | **pass** |
| AC-TEST-TARGETED | 新功能单测全绿 | `evidence/pytest-targeted-candidate.txt` | 13 passed | 13 passed in 0.52s，EXIT=0 | **pass** |
| AC-TEST-FULL | 全量回归全绿 | `evidence/pytest-full-candidate.txt` | 全量 passed、exit 0 | 3299 passed in 291.70s，EXIT=0 | **pass** |
| AC-NEG | pre-fix 负向对照可区分 | `evidence/prefix-negative-control.txt` | pre-fix 功能用例失败 | 11 failed, 2 passed（2 个为开关关闭不点） | **pass** |
| AC-SMOKE-TESTS | 基本路径冒烟（启动/进房/座位在座/点歌切歌/公告 notice/正常退出 + 新事件 + 路由） | `evidence/pytest-smoke-candidate.txt`、`evidence/smoke-files.txt` | 全过 | 398 passed in 16.09s，SMOKE_EXIT=0 | **pass** |
| AC-LINT | ruff / compileall / 启动自检 | `evidence/ruff-compileall.txt`、`evidence/startup-selfcheck.txt` | 无新告警；自检 True | All checks passed；compileall 0；IMPORT_OK，4 key/2 开关/优先级 True | **pass** |
| AC-DIFF | 差分仅预期改动 | `evidence/negative-diff-scan.txt` | 6 文件，无负面模式 | 6 文件；getattr/print/except/pass/TODO = none | **pass** |
| AC-CI | PR CI | `evidence/pr-ci.txt` | Test pass | Test pass 5m38s；CLEAN / MERGEABLE | **pass** |
| AC-REMOTE-PRE | 部署前远端只读健康 | `evidence/smoke-remote-pre.txt` | 三件套/Appium/adb 健康 | 00:27:52 CST 快照健康 | **pass** |
| AC-MERGE | squash 合并单一提交 | deploy report §2 | 三处 SHA 一致、1 提交 | `38a22d7a…` 三处一致、1 提交 | **pass** |
| AC-DEPLOY | herdr 面板部署 + 两次快照复核 | `evidence/post-deploy-snap1.txt`、`evidence/post-deploy-snap2.txt`、deploy report §5 | 远端 HEAD = squash SHA；新 PID；Appium 200/ready；adb 双设备；日志推进；新增 W/E/TB=0 | 见 §4 | **pass** |
| AC-NOMISCLICK | 新事件不误点其它弹窗 | 单测断言 + 部署后日志 | 只点对应同意/接受按钮 | 单测互斥断言通过；部署后日志无异常同意点击，新增 W/E/TB=0 | **pass** |
| AC-E2E-REAL | 真机邀请弹窗端到端 | — | 需真人配合 | **本轮未做**（用户 2026-12-18 00:18 决定） | **deferred（未验证项）** |

**计数：pass 12 / fail 0 / deferred 1（总 13）**

---

## 2. 验收范围与证据说明

### 2.1 功能行为（单测 + 真机 dump）
- 测试页面源码直接取自 2026-12-18 00:1x CST 的真机 dump（Note9，720x1480，`cn.soulapp.android`）：上座弹窗「房主邀请你上座 / 放弃·同意」、上麦弹窗「群主邀请你上麦一起聊天 / 暂不上麦·接受」；选择器取自真实 `config.yaml`，由 `EventManager` 解析 page_source 并按真实 XPath 求值点击目标（`tests/test_auto_accept_invite_dialogs.py`）。
- 覆盖：上座点「同意」；上麦点「接受」；同一弹窗连续两轮只点一次；弹窗消失后复位再点；标题命中但按钮不可点击不抛异常不误点（只 warning）；开关关闭不点；两弹窗互不串门；UI 忙碌时延后。
- 默认开关：`soul.auto_accept_seat_invite: true`、`soul.auto_accept_mic_invite: true`（`config.yaml`）。

### 2.2 「难复现 → 单测 + 冒烟」条款
- 端到端复现需要房间内真人房主/群主在机器人在线时发出邀请，无法自动化，且用户 2026-12-18 00:18 CST 明确本轮不做、不阻塞（不制造邀请、不找真人、不点 Note9 现存弹窗）。
- 验收依据 = **单测全绿（13 新 + 3299 全量）+ 冒烟通过（398）**，并以 **pre-fix 负向对照** 证明测试能区分修复前后。
- 上线后由用户手动实测；若发现 bug 再另开修复轮次。

### 2.3 冒烟范围
- 覆盖链：服务启动（`test_imports`、`test_driver_lifecycle`、`test_runtime_queue_pipeline`、`test_app_handler_ui_delegates`）→ 进房（`test_party_manager_invite_room`、`test_guest_room_guard`、`test_room_command`、`test_room_party_use_cases`）→ 座位/在座判定（`test_seat_check`、`test_seat_domain`、`test_online_lookup_seat_fallback`、`test_focus_count_seat_event`）→ 点歌/切歌（`test_playback_use_cases`、`test_play_mode_seam`、`test_playlist_command_migration`、`test_next_queue_guard`）→ 公告/notice（`test_room_profile_notice`、`test_room_banner_text`）→ 正常退出（`test_avatar_exit`、`test_exit_command_migration`）+ 新事件（`test_auto_accept_invite_dialogs`）+ 事件路由（`test_command_manager_event_routing`）。
- 结果：**398 passed in 16.09s**，`SMOKE_EXIT=0`。
- 生产运行态冒烟（部署后）：见 §4 与 deploy report。

### 2.4 不误点其它弹窗
- 单测断言：上座弹窗只 wait/click `seat_invite_agree`，上麦弹窗只 wait/click `mic_invite_accept`；互不串门；开关关闭无 wait 无 click；不可点击只 warning。
- 部署后日志（`evidence/post-deploy-snap1.txt` / `post-deploy-snap2.txt`）：`已接受房主的上座邀请` / `已接受群主的上麦邀请` / 两条 warning 计数见 §4；无其它弹窗同意点击记录，新增 W/E/TB = 0。

---

## 3. 证据与命令

- 目录：`docs/acceptance/blackbox-acceptance/2026-12-18-auto-accept-invite-dialogs/`
  - `acceptance-contract.md`（v1.0，13 AC）
  - `precondition-report.md`（9/9 passed）
  - `testing-checklist.md`（13 项）
  - `execution-report.md`（含每条 AC 证据段落）
  - `evidence/`：`candidate-binding.txt`、`pytest-targeted-candidate.txt`、`pytest-full-candidate.txt`、`prefix-negative-control.txt`、`smoke-files.txt`、`pytest-smoke-candidate.txt`、`ruff-compileall.txt`、`startup-selfcheck.txt`、`negative-diff-scan.txt`、`pr-ci.txt`、`smoke-remote-pre.txt`、`gate-before-deploy.txt`、`post-deploy-snap1.txt`、`post-deploy-snap2.txt`
- 关键命令：
  - `cd /Volumes/Data/orca/workspaces/UShareIPlay/feat-auto-accept-invites && uv run pytest tests/test_auto_accept_invite_dialogs.py -q` → 13 passed
  - `uv run pytest -q` → 3299 passed in 291.70s
  - 22 文件冒烟 `uv run pytest $(cat evidence/smoke-files.txt) -q` → 398 passed
  - 负向对照：`git archive e32ed2c` → `/tmp/feat_accept_prefix` + 新测试 → `PYTHONPATH=src:. <feat venv python> -m pytest tests/test_auto_accept_invite_dialogs.py -q --tb=no` → 11 failed, 2 passed
  - `uvx --python 3.13 --isolated ruff check --select F,E9 <4 files>` → All checks passed
  - 远端只读：`herdr --machine ushare-play-103 pane run w1:p9 "echo <b64> | base64 -d > /tmp/feat_pre_snap.sh && bash /tmp/feat_pre_snap.sh > /tmp/feat_pre_snap.out 2>&1"` + `pane read`

---

## 4. 部署与部署后复核摘要（详见 deploy report）

- 部署（2026-12-18 00:34:10–00:34:32 CST，herdr 面板 `w1:p9`/`w1:pB`）：
  - 远端 HEAD = `38a22d7a7979d21d9351b60887fb558ee4b1041d`（squash SHA），`main`；`git status --short` 保持 ` M appium.sh` / `?? 200` / `?? 260` / `?? 300`。
  - 旧 SharePlay `2904351/2904371/2904374` 经 SIGTERM 停止（`STOPPED after 1 checks`）；新三件套 `2913756/2913777/2913780`（00:34:18/19）。
  - 启动日志：`Loaded 33 timers from database` / `Timer manager started` / `Room verified at startup: FM16319751` / `开始主监控循环...`（00:34:31–00:34:32）。
  - Appium 未重启（`2880692/2880695`，12-17 22:08:50）；`/status` HTTP 200、`ready:true`、build 2.13.1；adb 双设备 `device`。
- 部署后两次快照（`evidence/post-deploy-snap1.txt` 00:34:39 CST；`evidence/post-deploy-snap2.txt` 00:40:14 CST，间隔 5 分 35 秒）：
  - 远端 HEAD = squash SHA（两次一致）；SharePlay 新 PID `2913756/2913777/2913780` 存活；Appium 200/ready；adb 双设备。
  - 主日志 size 7036 → 11190 B（mtime 00:34:39 → 00:40:06），持续推进；级别 D=28 / I=101 / **W=0 / E=0 / Traceback=0**（新运行段）。
  - `Application stopped=0`、`logger 设置完成=2`、`开始主监控循环=1`（单次正常启动）。
  - 自动同意观测：`已接受房主的上座邀请=0`、`已接受群主的上麦邀请=0`、两条不可点击 warning=0；本轮窗口未见弹窗自动同意记录，也**无误点其它弹窗**（新增 W/E/TB=0）。端到端未验证项见 §5。
- 详见 `docs/patrol/feat-auto-accept-invites-deploy-report.md`。

---

## 5. Deferred / 残留风险

| 项 | 分档 | 说明与补验路径 |
|---|---|---|
| AC-E2E-REAL 真机邀请弹窗自动同意 | **deferred（用户明确排除的未验证项）** | 需真人房主/群主在机器人在线时发邀请；本轮不制造邀请、不碰 Note9 现场弹窗。上线后由用户手动实测：机器人作客人在房，请房主发「上座」/群主发「上麦」邀请，观察弹窗被自动点掉且日志出现「已接受房主的上座邀请」/「已接受群主的上麦邀请」；若发现 bug 另开修复轮次。 |
| 测试用真机 dump 为弹窗子树 | 残留风险 | 报告所附真机 dump 为 `dialogContainer` 子树；完整页面中若存在同文案但不同层级的节点可能影响选择器匹配；`dialogContainer` 限定已尽量收窄。部署后窗口内未观测到真机自动同意（见 §4），无阳性证据也无误点证据。 |
| 机器人作客受限状态 | 观察 | 当前房间 `FM16319751` 为他人房间，`seat` 等管理命令被 guest guard 静默（日志 `当前处于他人房间，仅支持点歌功能，群管理功能已禁用`），与本次功能无关。 |

---

## 6. 结论与建议

1. **功能实现有效且最小**：两个独立事件模块 + 4 个元素选择器 + 2 个默认开启开关 + 模态优先级；差分无兼容层/反射/吞异常。
2. **测试证据充分**：13 新测试（真机 dump + 真实 config）、全量 3299 passed、冒烟 398 passed、pre-fix 负向对照 11 failed / 2 passed、静态/自检/CI 全绿。
3. **裁决：passed-with-deferred（pass 12 / fail 0 / deferred 1，总 13；不阻断合并）**；已 squash 合并为 `38a22d7a7979d21d9351b60887fb558ee4b1041d` 并部署至生产。
4. **未验证项**：真机端到端自动同意需真人配合触发，本轮未做端到端验证，以单测 + 冒烟作为验收依据；功能上线后由用户手动实测，若发现 bug 再另开修复轮次。
