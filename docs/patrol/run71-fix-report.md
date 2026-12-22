# run71 修复报告（#610 T1–T5 落地核对 + OpenSpec 任务进度对齐；本轮无产品代码改动）

- 上游巡检（只读，主工作区，未复制进本 worktree）：`docs/patrol/run71-patrol-report.md`、`docs/patrol/run71-health-report.md`。
- Run id：`run_93d834dcff67`；轮次：run71；修复 task：`task_ae8da3dc62b9`；dispatch：`ctx_778bf4bb242e`；terminal：`term_cb7416d3-9340-4b4f-a4ce-8d833fc455d8`。
- 分支：`run71-fix`（基于 `99e3e1f`；未 push、未开 PR、未合并、未部署）。
- 提交：
  - `81e2e7f3395063d6e1742c78665bff0f2fd88e7d`（`81e2e7f`）`docs: 对齐 ADR-0014 OpenSpec 任务进度（run71）` —— `tasks.md` 复选框对齐。
  - 本报告所在提交（`docs: 归档 run71 修复报告`）为其后第二个提交。
- 结论：**本轮无产品代码改动**（巡检未证实当前构建 `99e3e1f` 存在代码缺陷；本轮复核 #610 T1–T5 实现与规格一致，未发现需修复项）。下游 PR 节点可能只开一个文档 PR，或按流程 N/A。

---

## 0. 巡检必修项判定复核（逐项）

| # | 巡检 §7.2 必修项 | 归属节点 | 本节点处理 |
|---:|---|---|---|
| 1 | #615 T6.2 真机破坏性验收 | 验收节点 | **未做**（遵守禁令：不 `adb disconnect`、不重启、不部署、不投递命令）；见 §6 |
| 2 | #615 T6.3 验收制品与报告 | 验收节点 | **未做**；见 §6 |
| 3 | #615 T6.5 收尾（归档/关 issue/清理分支与 agent） | 收尾节点 | **未做**；`tasks.md` 仅勾选 T1–T5 + 只读复核通过的 T6.1/T6.4，T6.2/T6.3/T6.5 保持 `[ ]` |
| 4 | #610 T1–T5 落地核对（巡检判定已全部落地，要求本节点逐条复核） | **本节点** | **已完成**，逐条见 §1；未发现部分落地/未落地/与 spec 不符项 |
| 5 | #615 §6.1 / §6.4 复核记录 | 部署节点（复核）/ 本节点只读复核 T6.1·T6.4 勾选依据 | **只读复核通过**（2026-12-22 09:29:38 CST，见 §2） |

### 0.1 周期性 WARNING（本轮最高优先项）复核

- 巡检报告 §2.3 已重新判定：**当前构建 `99e3e1f` 无周期性/轮询驱动 W/E**。C 段（00:12:28→09:10:46）主日志 1,855 行仅 **W1 / E0 / Traceback0**；唯一 W 为 `08:29:19 _handle_occupied_seat:1288 - No occupant for seat 10`，由 `seat_check:10` 用户进房事件触发并当场自愈（08:29:20 释放锁、greet 成功），非周期。
- 24h 窗口的 W/E 集中在旧构建 `edc4b62`/`8564368` 的 pre-fix 缺陷与 22:26–22:41 ADB/Appium 事故（事故/重试驱动），未进入当前构建。
- 看门狗稳态零输出：主日志 `adb-watchdog`/`repair start|ok|failed`/`probe failed` 全 0；Appium 面板可见输出无 `[adb-watchdog]`（健康报告 §2.2、巡检 §3.4）。
- **本节点未改任何日志/告警逻辑**：无周期性 WARNING 可修，且不得以压日志代替修复。

---

## 1. #610 T1–T5 落地核对表（逐条，证据为 worktree `99e3e1f` 行号）

> 判定口径：`已落地` = 规格/任务描述的行为在代码、配置、文档与测试中均有对应实现且可验证；`部分落地` / `未落地` 会在「本节点处理」写明。本轮 **0 项部分落地、0 项未落地**。

### T1 决策与规格（§1.1–1.3）

| 任务 | 判定 | 证据（file:line） |
|---|---|---|
| 1.1 ADR-0014：决策、被否方案、后果 | **已落地** | `docs/adr/0014-adb-endpoint-ownership-and-transport-recovery.md:1-43`：决策（`device.name` 唯一事实来源 + `appium.sh` 看门狗、disconnect→connect 强制重建）；Considered Options（Python 服务调 adb / `kill-server` / `adb reconnect` / 新增顶层 `adb:` 段均拒绝，`:17-27`）；Consequences（`:29-41`） |
| 1.2 OpenSpec change：proposal / design / tasks / 两份 spec | **已落地** | `openspec/changes/adb-endpoint-and-transport-recovery/proposal.md:1-58`；`design.md:1-288`；`tasks.md:1-59`；`specs/adb-endpoint-ownership/spec.md:1-57`；`specs/transport-recovery/spec.md:1-82`（另有 `.openspec.yaml`） |
| 1.3 GLOSSARY 新增 3 术语并与 Persistent ADB Port Forward 区分 | **已落地** | `GLOSSARY.md:129-131` Persistent ADB Port Forward；`:133-135` ADB Endpoint；`:137-139` Transport Recovery（明确 "distinct from Session Recovery and from Persistent ADB Port Forward"）；`:141-143` Session Recovery |

### T2 配置落地（§2.1–2.2）

| 任务 | 判定 | 证据（file:line） |
|---|---|---|
| 2.1 `config.yaml` `device:` 新增 `reconnect:` 子段（参数 + 默认值）；`device.name` 注释说明唯一事实来源 + 机器差异走 `config.local.yaml` | **已落地** | `config.yaml:726-729` `device.name` 注释（唯一事实来源 / `AppContainer` deviceName capability / 机器级差异放 `config.local.yaml`）；`config.yaml:736-745` `reconnect:`：`enabled: true`、`interval_seconds: 30`、`probe_timeout_seconds: 15`、`connect_timeout_seconds: 15`、`verify_timeout_seconds: 30`、`failure_threshold: 2`（与 `design.md:51-71` 一致；顶层段数量未增加） |
| 2.2 `docs/config.md` 补 `device.reconnect.*` 与端点归属规则；Common Local Overrides 标明 ADB 端点属机器级差异 | **已落地** | `docs/config.md:81` `device` 段表格含 `device.name`（ADB 端点，唯一事实来源）与 `device.reconnect.*`（链 ADR-0014）；`docs/config.md:266-278` Common Local Overrides 示例：`device.name` 注释「机器级差异，唯一事实来源；appium.sh 与 AppContainer 共用」+ 注释掉的 `reconnect` 覆盖示例；`docs/config.md:48-57` 深合并规则（dict 递归、其它整体替换） |

### T3 脚本端点来源（§3.1–3.4）

| 任务 | 判定 | 证据（file:line） |
|---|---|---|
| 3.1 `read_device_config()`：python3 + PyYAML 递归合并 `config.yaml` + `config.local.yaml`，输出端点与恢复参数 | **已落地** | `appium.sh:10-122`：`read_device_config()`（`:10-122`）；Python 段 `deep_merge()`（`:36-43`，dict 递归合并）与 `load_yaml()`（`:46-62`，`config.local.yaml` 缺失/为空=仅基线）；`:65-118` 输出 `DEVICE_ENDPOINT`、`RECONNECT_*`（`shlex.quote`）；`:121` `eval` 赋值。**注**：`:16-22` 优先 `.venv/bin/python3`（存在且可执行时）再回退系统 `python3`，与 `design.md:75-76`「系统 python3…不依赖 venv」措辞略有差异，但满足规格（spec 未限定解释器），见 §4 观察项 |
| 3.2 读取失败（YAML 错误 / 缺 `device` 段 / 缺 `device.name`）→ fail-fast、非零退出、明确错误、不用默认端点 | **已落地** | `appium.sh:46-62`（缺基线文件 / 解析失败 / 根非 mapping → stderr + `exit 2`）；`:73-76`（缺/非法 `device` 段 → `exit 2`）；`:78-81`（缺/空 `device.name` → `exit 2`）；`:83-105`（`device.reconnect` 类型与正整数校验 → `exit 2`）；`:119` `|| return $?` 把非零码传回 `main`（`:226` `|| return $?`）。脚本内无任何硬编码设备地址（`grep 192.168.8.151 appium.sh` 无命中） |
| 3.3 删除硬编码 `adb connect <addr>`，改用读到的端点；首次连接失败不终止脚本 | **已落地** | `appium.sh:228-231`：`adb_connect_once "$DEVICE_ENDPOINT" "$RECONNECT_CONNECT_TIMEOUT_SECONDS"`，失败仅输出 `initial connect failed … (continuing)` 并继续；`:253` 前台启动 appium。全脚本无硬编码地址 |
| 3.4 `main "$@"` 仅直接执行时调用，函数可被 source 测试 | **已落地** | `appium.sh:256-258`：`if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then main "$@"; fi`；测试 `tests/test_appium_script.py:52,212,246,268,278,344,356` 以 `source ./appium.sh` 驱动函数 |

### T4 传输层看门狗（§4.1–4.5）

| 任务 | 判定 | 证据（file:line） |
|---|---|---|
| 4.1 `adb_state()`（`get-state`）、`adb_alive()`（`timeout` 包裹真实往返） | **已落地** | `appium.sh:127-130` `adb_state()`（`adb -s "$serial" get-state`）；`:132-136` `adb_alive()`（`timeout "$probe_timeout" adb -s "$serial" shell true`，真实往返） |
| 4.2 `adb_repair()`：`adb disconnect <serial>` → `adb connect <serial>` → 等 `get-state == device`；永远带精确 serial，禁裸 disconnect / kill-server / reconnect | **已落地** | `appium.sh:153-177` `adb_repair()`：`:162` 日志 → `:163` `adb_disconnect "$serial"` → `:164` `adb_connect_once "$serial"` → `:166-173` 轮询 `adb_state` 直到 `device`（≤ `verify_timeout`）；`:144-151` `adb_disconnect()` 空 serial 拒绝并返回 1；`:138-142` `adb_connect_once()` 带 `timeout`；全脚本 `grep -nE 'kill-server\|start-server\|adb reconnect'` 无命中，无裸 `adb disconnect` |
| 4.3 `watchdog_loop()`：interval 探测；状态异常即修复；探活连续失败达 `failure_threshold` 才修复；成功计数归零 | **已落地** | `appium.sh:182-218`：`:195` `sleep "$interval"`；`:196-199` `state != device` 即 `adb_repair` 并清零计数；`:200-201` 探活成功清零；`:202-209` 连续失败计数，达阈值输出一行后 `adb_repair` 并清零；`:211-216` `max_iterations` 测试钩子 |
| 4.4 生命周期：看门狗后台子进程随 appium 退出（`trap` 清理），无孤儿 | **已落地** | `appium.sh:223` `WATCHDOG_PID=""`（脚本级全局）；`:233-240` `cleanup()`（`pkill -P` 子进程 + `kill` + `wait`）与 `trap cleanup EXIT INT TERM`；`:242-251` 后台 `&` 启动并记录 `WATCHDOG_PID`；`:253` 前台 `appium`（非 `exec`，确保 trap 在退出时触发） |
| 4.5 日志仅在修复开始/成功/失败/达阈值时输出；稳态零输出 | **已落地** | 输出点仅：`appium.sh:162` `repair start`、`:169` `repair ok`、`:175` `repair failed`、`:205` `probe failed N/M`；`:230` 首次连接失败一行；`:147` 空 serial 拒绝（stderr，属错误路径）。健康路径 `:194-201` 仅 `sleep` + `adb_state` + `adb_alive`，无 echo；首次 `adb connect` 输出重定向 `>/dev/null 2>&1`（`:229`）；`adb_disconnect`/`adb_repair` 内 connect 输出重定向（`:150,164`） |

### T5 行为测试（§5.1–5.5）

| 任务 | 判定 | 证据（file:line） |
|---|---|---|
| 5.1 配置读取与 `ConfigLoader` 等价（T1 五种输入） | **已落地** | `tests/test_appium_script.py:95-131` `test_read_device_config_matches_config_loader`，5 组参数：`baseline_only` / `override_endpoint` / `override_reconnect_subkeys` / `local_without_device` / `local_empty`；对 `device.name` 与 `reconnect` 6 个字段逐一比对 `ConfigLoader.load_config()` 结果 |
| 5.2 读取失败即失败（T2） | **已落地** | `tests/test_appium_script.py:135-153` `test_read_device_config_fails_fast`（YAML 语法错误 / 缺 `device` 段 / 缺 `device.name`，断言非零码 + stderr + 无默认端点输出）；`:155-186` `test_read_device_config_rejects_invalid_reconnect_numbers`（7 组非法数值） |
| 5.3 修复序列正确（T3）、健康时零动作（T4）、不误伤其它 serial（T5） | **已落地** | `tests/test_appium_script.py:190-226` 修复序列（`disconnect` → `connect` → `get-state` 顺序 + stdout `repair start/ok`）；`:230-257` 健康时 stdout 为空且无 `disconnect`/`connect`；`:260-288` 空 serial 拒绝且不调用 adb、目标 serial 精确、无 `emulator-5554` 调用 |
| 5.4 首次连接失败不阻断启动（T6）、阈值生效（T7） | **已落地** | `tests/test_appium_script.py:292-323` 假 adb `connect` 失败仍启动假 appium 且输出 `initial connect failed … (continuing)`；`:327-364` 1 次失败不修复、2 次失败修复 1 次 |
| 5.5 `bash -n appium.sh` 语法检查；全量 `pytest` 无回归 | **已落地（本轮复跑）** | `bash -n appium.sh` → 退出码 0；`uv run pytest tests/test_appium_script.py -q` → **20 passed in 4.49s**；全量 `uv run pytest -q` → 见 §5 |

### 附加核对（spec 场景）

- **服务与脚本共用同一端点**：`src/ushareiplay/bootstrap/container.py:440` `options.set_capability("deviceName", device.require("name"))` —— 与 `appium.sh` 读取的 `device.name` 同源（`specs/adb-endpoint-ownership/spec.md:3-20`）。
- **未触碰 `src/`**：`99e3e1f` 的 #610 实现未改 `src/`（本次复核 `git show --stat` 仅 `appium.sh` / `config.yaml` / `docs/config.md` / `GLOSSARY.md` / ADR / OpenSpec / `tests/test_appium_script.py`）。

---

## 2. T6.1 / T6.4 只读复核记录（herdr `ushare-play-103`，2026-12-22 09:29:38 CST）

> 仅用 `herdr --machine ushare-play-103 pane list` + 向确认过的仓库 shell 面板 `w1:pA`（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）注入只读脚本（上传 `/tmp/run71_fix_t61.sh`，输出 `/tmp/run71_fix_t61.out`）。未向 `./appium.sh`（`w1:p1`）、`./run.sh`（`w1:pB`）、`tail -f`（`w1:p3`）等面板注入或读取。未做任何写操作。

| 项 | 实测结果 | 判定 |
|---|---|---|
| 远端 HEAD / 分支 | `99e3e1f3d9248917cdfbff43659af874b3af82ad` / `main` | 与 PR #616 squash 合并提交一致（T6.4） |
| 远端 `git reflog` | `00:12:27 pull: Fast-forward` → `99e3e1f`；`00:12:21 checkout: moving from feat/adb-endpoint-and-transport-recovery to main` | 已部署（T6.4） |
| 远端 `git status --short` | `?? 200`、`?? 260`、`?? 300`（无 ` M appium.sh`） | 旧脏改动已消失；遗留物保持原样（T6.1） |
| 远端 `config.local.yaml:41-43` | `device:` → `#name: "10.147.18.245:5555"`（已注释）→ `name: "goldens-galaxy-note9.tail70818.ts.net:5555"` | 端点已统一（T6.1） |
| 远端 `adb devices -l` | `emulator-5554`（`transport_id:1`）+ `goldens-galaxy-note9.tail70818.ts.net:5555`（`transport_id:58`） | 恰好一条手机 transport 且等于配置值；emulator 在场（T6.1） |
| 远端 `appium.sh` sha256（前 16 位） | `7def062c5811fcd8`，与本地 HEAD 文件一致 | 运行的是 `99e3e1f` 版本（T6.1） |
| 远端进程 | `134280`（`/bin/bash ./appium.sh`，00:13:50）、`134341`（看门狗子 shell，00:14:05）、`134342`（node appium，00:14:05） | appium.sh 面板已重启并运行看门狗（T6.1） |
| 远端 Appium `/status` | HTTP 200 | 健康（T6.1） |

- 结论：**T6.1 已落地（只读复核通过）**、**T6.4 已落地（只读复核通过）**，可在 `tasks.md` 勾选。
- 未验证（留给验收节点）：T6.2 真机破坏性验收、T6.3 验收制品；T6.5 收尾。

---

## 3. tasks.md 复选框对齐说明

文件：`openspec/changes/adb-endpoint-and-transport-recovery/tasks.md`（提交 `81e2e7f`）。

- **已勾选（21 项）**：
  - T1 §1.1–1.3（3 项）：ADR / OpenSpec change / GLOSSARY —— 证据见 §1 T1。
  - T2 §2.1–2.2（2 项）：`config.yaml` / `docs/config.md` —— §1 T2。
  - T3 §3.1–3.4（4 项）：`read_device_config` / fail-fast / 无硬编码端点 / source 模式 —— §1 T3。
  - T4 §4.1–4.5（5 项）：探活 / 修复序列 / 看门狗状态机 / 生命周期 / 日志静默 —— §1 T4。
  - T5 §5.1–5.5（5 项）：测试文件 + `bash -n` + 全量 pytest —— §1 T5 与 §5 测试结果。
  - T6 §6.1（1 项）：远端落位 —— 本节点 09:29:38 CST 只读复核通过（§2）。
  - T6 §6.4（1 项）：squash 合并 + 远端部署 —— 只读复核通过（§2）。
- **保持 `[ ]`（3 项，不得提前勾选）**：
  - §6.2 真机破坏性验收（验收节点执行；本节点未做 `adb disconnect`、未做任何破坏性动作）。
  - §6.3 验收制品与报告（`docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/` 与 `docs/patrol/run71-adb-recovery-report.md` 尚未创建，验收节点负责）。
  - §6.5 归档报告、关闭 issue、清理 worktree/分支/agent（收尾节点负责；`origin/feat/adb-endpoint-and-transport-recovery` 仍在远端，issues #610/#615 仍 open）。
- 核对：`grep -c '\[x\]' tasks.md` = **21**；未勾选项仅剩 §6.2 / §6.3 / §6.5。

---

## 4. 本轮不修的观察项（含理由）

| # | 观察项 | 理由 / 处理 |
|---:|---|---|
| 1 | `appium.sh:16-22` 优先使用 `.venv/bin/python3` 再回退系统 `python3`，与 `design.md:75-76`「系统 python3…不依赖仓库 venv」措辞略有差异 | 规格（`specs/*/spec.md`）未限定解释器；实现同时兼容 venv 存在/不存在两种情况，远端实测 sha 与部署一致、看门狗正常运行；属设计文字与实现的细微差异，非缺陷。按最小改动原则不改代码，记录在此供后续文档整理 |
| 2 | `appium.sh:100` `enabled = bool(reconnect.get("enabled", True))` 对非布尔真值字符串（如 `"false"`）会判为启用 | YAML 正常写法 `enabled: false` 为布尔 → 正确输出 `false`；`ConfigLoader` 侧也不校验 `device.reconnect` 类型；规格场景未涉及。非本轮必修 |
| 3 | 巡检 §7.2 第 1/2/3 项（#615 T6.2 真机破坏性验收、T6.3 制品、T6.5 收尾） | 归属验收节点 / 收尾节点；本节点纪律禁止破坏性动作与关单 |
| 4 | 历史 DEFER 项（run69-P1/P2、AC-LIVE、AC-CONTENTION、AC-PROD、D4/M1/W2/M2/M3/W1、P2-A~F、O1~O8 等） | 巡检已判「未触发 / 未验证（DEFER）」，无当前构建缺陷证据；无真机样本不改代码、不宣称已修复 |
| 5 | 巡检观察项（run70 ① `react_to_page` 非就绪空窗、② 座位身份冲突幽灵、③ `state.ready` gap；当前构建唯一 W `No occupant for seat 10`） | 当前构建 C 未再现或已归因为事件驱动/持锁工作窗，巡检未升级；本轮不动 |
| 6 | Appium 进程无 supervisor、`run.sh` Waydroid adb 分支未收敛 | 已在 `design.md:281-288` 列为 Non-goals；本轮不扩大范围 |

---

## 5. 测试结果

| 范围 | 命令 | 结果 |
|---|---|---|
| 语法检查 | `bash -n appium.sh` | 退出码 0（无输出） |
| 定向（本轮核对对象） | `uv run pytest tests/test_appium_script.py -q` | **20 passed in 4.49s**（8 个测试函数、参数化后 20 例） |
| 全量回归 | `uv run pytest -q` | **3384 passed in 315.38s（5:15）** |
| 相关回归 | 全量已覆盖 `tests/test_appium_script.py` 与仓库其余测试（本轮无代码改动，无额外模块需定向回归） | 同上 |

- 说明：本轮**没有改动 `src/`、`appium.sh`、`config.yaml`、`tests/`**；仅改动 `openspec/.../tasks.md` 并新增本报告。全量结果来自 worktree `run71-fix` 的 `uv run pytest -q`（测试输出落在本地 `/tmp/run71_fix_pytest_full.out`，未入库）。

---

## 6. 仍未验证项（不得写「已修复 / 已验证」）

1. **#615 §6.2 真机破坏性验收未做**：`adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555` → 看门狗 ≤120s 内 `repair start/ok` → `driver.reinit.ok`/`recovery.reinitialized` → `state.ready` 恢复、`emulator-5554` 不受影响 —— **由验收节点执行**。本节点仅只读复核了稳态（看门狗运行、零输出、无修复动作），**不能**据此宣称看门狗修复路径已验证。
2. **#615 §6.3 验收制品与报告未生成**：`docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/`、`docs/patrol/run71-adb-recovery-report.md` 不存在 —— 由验收节点执行。
3. **#615 §6.5 收尾未做**：issues #610/#615 仍 open；远端分支 `feat/adb-endpoint-and-transport-recovery` 仍在；归档/关单/清理 —— 由收尾节点执行。
4. **历史 DEFER 项无真机样本**：run69-P1（`accompany_user` stale 退避）、run69-P2（`/radio radar` 30s 超时 + 取证）、AC-LIVE（57 字符 / `sent:false`）、AC-CONTENTION、AC-PROD、D4/M1/W2、M2/M3/W1、P2-A~F、O1~O8 等 —— 巡检均判「未触发 / 未验证（DEFER）」，本节点无真机演练，**不得**写「已修复 / 已验证」。
5. **本轮无真机写入/部署/重启**：全部验证为离线（本地测试）与只读远端复核；`appium.sh` 的修复路径（`adb_repair`）只在测试假 adb 下执行过，真实无线断链未演练。
6. **#610 T1–T5 的「落地」是代码/文档/离线测试层面的核对**；其生产行为（尤其 T4 看门狗）的真机效果由 §6.2 验收回答。

---

## 7. 分支、提交与建议合并标题

- 分支：`run71-fix`（基于 `99e3e1f`）。
- 提交列表：
  1. `81e2e7f` `docs: 对齐 ADR-0014 OpenSpec 任务进度（run71）` —— `openspec/changes/adb-endpoint-and-transport-recovery/tasks.md`（T1–T5 + T6.1/T6.4 勾选，T6.2/T6.3/T6.5 保持未勾选）。
  2. 本报告提交 `docs: 归档 run71 修复报告` —— `docs/patrol/run71-fix-report.md`。
- 改动文件清单：`openspec/changes/adb-endpoint-and-transport-recovery/tasks.md`、`docs/patrol/run71-fix-report.md`（**无产品代码/测试/配置改动**）。
- 建议的 squash 合并标题：`docs: 对齐 ADR-0014 OpenSpec 任务进度并归档 run71 修复报告`。
- PR 节点提示：**本轮无代码改动，PR 可能 N/A**（或仅文档 PR；不 `Closes` #610/#615 —— 两者由验收/收尾节点在验收完成后关闭并附 PR 链接）。
