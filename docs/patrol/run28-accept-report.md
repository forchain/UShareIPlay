# run28 黑盒验收报告（PR #581 · N1 chat.log 跨路径回声）

- Run id：`run_15a74339a5a2`；验收 task：`run28 验收`（`task_4e81a8db99e0`）；dispatch：`ctx_21adfe46df12`。
- PR：`forchain/UShareIPlay#581`，head `a917f7c6299f0b0f613b013751c5eeef7cf24071`，base `origin/main` = `17f30ac`；PR 分支 `fix/run28-patrol-regressions`。
- 验收 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run28-accept`（独立检出 PR head，未改 `src/`）。
- 时间基准：`2026-12-13 15:52:33 CST`（UTC+08:00）；远端只读快照 `2026-12-13 15:50:12 CST`。
- 方法：独立黑盒探针（自写 fake handler / chat logger / queue，只经 `MessageManager.dispatch_intake` 与 `observe` 的派发缝观察），**不 import 开发者测试**；开发者回归测试只作为受影响面回归，不作为独立验收证据。
- 基线口径：run25 全量 3220 passed、冒烟 112 passed。本轮期望 = 3220 + 新增 4 = **3224 passed**。

---

## 0. 总判定

| 项 | 结论 |
|---|---|
| 总判定 | **partially passed**（AC1–AC7 全绿；AC8 真机 / 24h 日志类按约定 **deferred**） |
| AC 计数 | **passed 7 / failed 0 / deferred 1** |
| 全量 pytest | **3224 passed** in 289.49s，0 failed，0 skipped（与期望完全一致） |
| 离线冒烟 | **112 passed** in 2.12s |
| 定向回归 | **20 passed** in 0.38s |
| 独立探针 | 修复后 **7/7 PASS**；同探针在 pre-fix `17f30ac` 源码上 **3/7 FAIL**（负向对照成立） |
| 差分负面扫描 | 仅 3 个允许文件；**新增 INFO/WARNING/ERROR 日志 0 条**；无新增 except / 双轨开关 / 静默降级 / 旧开关；无无关格式化重构；无术语误用 |
| 是否可进入 squash 合并 + 部署 | **可以**。离线可观测层面修复成立且未引入回归；部署后需按 §5 复核 AC8。 |

---

## 1. AC 清单

| AC | 描述 | 方法 | 期望 | 实测 | 结论 |
|---|---|---|---|---|---|
| AC1 | 全量测试 | `uv run pytest -q` | 3224 passed，0 failed | `3224 passed in 289.49s (0:04:49)`，exit 0 | **pass** |
| AC2 | 离线冒烟 | 仓库既有 8 文件冒烟集 | 112 passed | `112 passed in 2.12s` | **pass** |
| AC3 | 定向回归 | `test_chat_reobservation_dedup` + `test_chat_backfill_dedup` + `test_self_message_guard` | 20 passed | `20 passed in 0.38s` | **pass** |
| AC4 | 黑盒行为（去重生效） | 独立探针：同一自身气泡 / 同一系统通知实时二次观察；生产窗口重排复现 | `chat.log` 各只落 1 次 | own=1、system=1、fresh=1、重排后 `[topic,notice,title]` 各 1；7/7 PASS | **pass** |
| AC5 | 黑盒行为（不误杀） | 独立探针：真实用户重复同一句；命令路径二次派发 | 用户重复仍落 2 次；命令仍入队 2 次 | user=2、command chat[C]=2 / queued=2 | **pass** |
| AC6 | 补漏路径未回归 | 独立探针 `from_backfill=True` 后实时回声 + 代码走查 | 补漏仍由账本去重；实时守卫只在 `not from_backfill` 生效 | 补漏 1 次后实时回声被既有 `_is_backfill_echo` 跳过，`chat.log=1`；`message_manager.py:354` 守卫确在 `not from_backfill` 分支 | **pass** |
| AC7 | 差分负面扫描 | `git diff origin/main...HEAD` 逐 hunk + grep 审计 | 仅 3 文件；无新增 INFO/WARNING；无双轨/降级/旧开关；无顺手重构；无术语误用 | 见 §3，全部满足 | **pass** |
| AC8 | 真机 / 24h 日志类 | 远端只读观测 + 离线冒烟 | 难以本轮复现则 deferred，写清理由与后续补法 | 远端当前构建仍为 pre-fix `d3e8feb`，**无法观察到修复后 24h 行为**；冒烟已通过 → **deferred** | **deferred** |

### 1.1 独立探针输出（修复后，HEAD `a917f7c`）

命令：`PYTHONPATH=$PWD/src uv run python <scratchpad>/run28_probe.py`

```text
PASS|AC4a-own-echo-once|chat_log=1 own_skips=1 (expect 1/1)
PASS|AC4b-system-echo-once|chat_log=1 (expect 1)
PASS|AC4c-fresh-system-notice-logged|chat_log=1 (expect 1)
PASS|AC5a-user-repeat-not-swallowed|chat_log=2 (expect 2)
PASS|AC5b-command-path-unaffected|chat[C]=2 queued=2 (expect 2/2)
PASS|AC4d-reordered-window-once|delta.new_lines=('souler[Joyer]说：Updating topic to Western Music', '兴趣主题已更换为「Western Music」') missed=False counts=[1,1,1]
PASS|AC6-backfill-echo-guard-intact|chat_log=1 (expect 1: backfill once, realtime echo skipped)
SUMMARY|total=7|failed=0
```

### 1.2 负向对照（pre-fix `17f30ac` 源码，同一探针）

命令：`PYTHONPATH=/Volumes/Data/github.com/forchain/UShareIPlay/src uv run python <scratchpad>/run28_probe.py`

```text
FAIL|AC4a-own-echo-once|chat_log=2 own_skips=2 (expect 1/1)
FAIL|AC4b-system-echo-once|chat_log=2 (expect 1)
PASS|AC4c-fresh-system-notice-logged|chat_log=1 (expect 1)
PASS|AC5a-user-repeat-not-swallowed|chat_log=2 (expect 2)
PASS|AC5b-command-path-unaffected|chat[C]=2 queued=2 (expect 2/2)
FAIL|AC4d-reordered-window-once|delta.new_lines=(...) missed=False counts=[2,2,1]
PASS|AC6-backfill-echo-guard-intact|chat_log=1 (expect 1: backfill once, realtime echo skipped)
SUMMARY|total=7|failed=3
```

结论：探针能真实区分修复前后 —— 修复前自身消息/系统通知各落 2 次、重排复现 `counts=[2,2,1]`；修复后各落 1 次。不是「跑一遍没报错」。

---

## 2. 测试数字汇总

| 套件 | 命令 | 结果 |
|---|---|---|
| 全量 | `uv run pytest -q` | **3224 passed**，0 failed，0 skipped，289.49s，exit 0 |
| 冒烟（8 文件） | `uv run pytest -q tests/test_exit_command_migration.py tests/test_party_manager_invite_room.py tests/test_room_admin_use_case.py tests/test_command_prefix_routing_characterization.py tests/test_playback_use_cases.py tests/test_playlist_parser.py tests/test_qq_music_playlist_info.py tests/test_config_loader.py` | **112 passed**，2.12s |
| 定向 | `uv run pytest -q tests/test_chat_reobservation_dedup.py tests/test_chat_backfill_dedup.py tests/test_self_message_guard.py` | **20 passed**，0.38s |
| 自写探针（修复后） | `run28_probe.py` @ `a917f7c` | **7/7 PASS** |
| 自写探针（负向对照） | `run28_probe.py` @ pre-fix `17f30ac` | **3/7 FAIL**（预期红） |

---

## 3. 差分负面扫描

`git diff origin/main...HEAD --numstat`：

```text
137  0  docs/patrol/run28-fix-report.md
 21  2  src/ushareiplay/adapters/inbound/runtime/message_manager.py
107  0  tests/test_chat_reobservation_dedup.py
```

| 检查项 | 结果 |
|---|---|
| 触碰文件是否越界 | **否**。仅 `message_manager.py`、新增 `test_chat_reobservation_dedup.py`、`run28-fix-report.md`，无其他文件。 |
| 是否新增 INFO/WARNING/ERROR/CRITICAL 日志 | **否**。新增 src 行中 `logger.*` 命中 0；`logging.disable` / `setLevel` / `basicConfig` 命中 0。符合 AGENTS.md 日志静默铁律。 |
| 是否删除既有日志 | **否**。`-` 侧 `logger.*` 命中 0。 |
| 是否新增 except / 静默降级 / 双轨兼容 / 开关 | **否**。新增行中 `except` / `fallback` / `enable_` / `disable_` / `os.environ` / `getenv` 命中 0。守卫是单一路径的早返回 `continue`，非双轨。 |
| 是否顺手格式化 / 重构无关代码 | **否**。src 仅 21 增 2 删：`is_own` / `classify_chat_line` 提前计算（纯函数、无副作用），新增 `_is_own_or_system_echo`，`_is_own_message` 复用局部变量。 |
| 术语（座位 / 麦位） | **无误用**。新增 src 文本无「麦位」；措辞为「自身消息 / 系统通知 / 窗口重排」。 |
| 护栏是否只在实时路径 | **是**。`if not from_backfill and self._is_own_or_system_echo(...)`；补漏路径行为未变（AC6 已实测）。 |

---

## 4. 远端只读观测（为 AC8 定性，未重启、未改服务）

通过 `herdr --machine ushare-play-103 pane run/read` 只读执行（脚本 `/tmp/acc28.sh`，未 ssh / 未改远端仓库 / 未重启进程）：

```text
2026-12-13 15:50:12 CST
HEAD=d3e8feb34df6a715a45942849c48f82bea111101     # pre-fix（run25 部署提交）
GIT_STATUS:  M appium.sh                           # 历史遗留，未触碰
PROCS: 1258755 /bin/bash ./appium.sh  (00:06:34)
       1258763 node .../appium          (00:06:35)
       1276939 bash ./run.sh            (01:29:12)
       1276966 uv run ushareiplay       (01:29:13)
       1276969 python .../ushareiplay   (01:29:13)
APPIUM: HTTP_CODE=200 {"value":{"ready":true,...,"version":"2.13.1"}}
LOGSTAT: 2026-12-13 15:50:12 +0800 287790
LOGTAIL: ... [I]expand:349 - Expanded seat panel
CHATSTAT: 2026-12-13 15:23:20 +0800 16532
CHATTAIL: 12-13 15:22:09 [I] souler[Joyer]说：Updating topic to 东京百货
          12-13 15:22:09 [I] 兴趣主题已更换为「东京百货」
          12-13 15:23:20 [I] souler[Joyer]说：标题已更新为: 红心雷达
```

- 远端 Appium 200/ready、SharePlay 三进程自 01:29 存活，**未重启、未改动**。
- 远端运行代码仍是 **pre-fix `d3e8feb`**，本 PR 的修复尚未部署 → 无法在本阶段取得「修复后 24h」日志证据。这是 AC8 deferred 的直接原因，不是修复失败。

---

## 5. Deferred 清单

| AC | 未验证内容 | 为什么 deferred | 复核责任方 | 复核时点 | 判定标准 |
|---|---|---|---|---|---|
| AC8 | 修复部署后 24h，`chat.log` 严格跨路径回声（dt<600s、第二次落盘紧跟 `released: chat_backfill`）是否由 4 条降为 0；服务日志对应 `Own message skipped` 重复行是否消失 | 修复未部署，远端仍是 pre-fix `d3e8feb`；24h 窗口与真实房间行为不可在本轮离线复现 | 部署阶段（远端 herdr 面板）+ 下一轮巡检 | 部署后 24h | 用 run28 巡检同口径（同文本相邻两次出现 + `released: chat_backfill` 位于 t1/t2 之间且 t2−R≤90s 且 dt>0）统计，严格跨路径回声 = **0**；`chat.log` 不再出现同一自身消息/系统通知各 2 行；`own/system` 重复不伴随任何重复派发。 |

> 冒烟替代说明：本阶段已用全量 + 8 文件离线冒烟 + 独立派发缝探针确认修复未影响基本功能；AC8 不以冒烟冒充通过。

---

## 6. 未验证与残留风险

1. **>600s 回声仍会重复一次**：账本 `BACKFILL_LEDGER_TTL_SECONDS=600` 是既有设计边界（避免误杀用户真实重复）。超 TTL 的同一自身消息/系统通知仍可能再落一次；不属巡检定义的严格跨路径回声，本轮不处理。
2. **真机重排顺序未逐帧取证**：本地按生产日志吻合的 `[K1,K0,K2]→[K2,K1,K0]` 构造复现；修复依赖账本而非具体重排顺序，但真机元素顺序抖动/半渲染的运行时根因【未验证】。
3. **补漏锚点格式假设未证实**：本轮以「实时再次送回已派发行」为根因；若部署后仍出现 dt<600s 且账本已含该行的重复，说明另有路径绕过 `dispatch_intake`，需另立专项。
4. **`_is_own_or_system_echo` 的 `result` 参数未标注类型**：功能无影响（AC4/5 已覆盖），属静态类型小瑕疵，不构成合并阻塞。
5. **远端健康服务未被触碰**：未重启、未部署、未 ssh；本报告不声称修复已在生产生效。

---

## 7. 验收改动与推送

- 本阶段只新增本报告 `docs/patrol/run28-accept-report.md`；未改 `src/`、未改测试、未改远端。
- 验收报告提交并推送到 **PR 分支 `fix/run28-patrol-regressions`**（`git push origin HEAD:fix/run28-patrol-regressions`），不新开分支、不合并、不 force push、不改写历史。
