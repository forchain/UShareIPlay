# 设计：ADB 端点配置化 + 传输层自动恢复

本文件是 [ADR-0014](../../docs/adr/0014-adb-endpoint-ownership-and-transport-recovery.md)
的技术落地，包含两部分：**配置方案**与**自动重连实现计划**。

决策来源：2026-12-21 `/grill-with-docs` 拷问轮次，采纳 1a（端点归配置）、
2a（脚本看门狗）、3a（disconnect→connect 强制重建）、4c（ADR + 术语 + 文档）、
5a（允许生产破坏性验收）。

---

## 0. 现状事实（设计的事实基础）

| # | 事实 | 出处 |
|---|---|---|
| F1 | `appium.sh` 全文 3 行，`adb connect 192.168.8.151:5555` 硬编码 | `appium.sh:2` |
| F2 | `config.yaml` 的 `device.name` 是同一串字面量，下发为 W3C `deviceName` capability | `config.yaml:728` → `container.py:440` |
| F3 | 远端实际有三份地址：脚本 `goldens-galaxy-note9.tail70818.ts.net:5555`、远端 `config.local.yaml` `10.147.18.245:5555`、仓库基线 `192.168.8.151:5555` | 远端只读核验 2026-12-21 |
| F4 | `adb connect` 对已注册 transport 是空操作（输出 `already connected`） | `docs/patrol/run25-health-report.md:101`；远端 Appium 面板实测 |
| F5 | 仓库里 `adb disconnect` / `reconnect` / `kill-server` / `start-server` 出现 **0** 次 | 全仓 grep |
| F6 | `src/` 里 **0** 处 adb 子进程调用 | 全仓 grep |
| F7 | 生产事故 4 起，链路错误恒为 `adb shell ... timed out after 60000ms` | run63 ×2 / run65 ×1 / run66-deploy ×1 |
| F8 | 生产 Appium 无 supervisor：herdr 面板 `w1:p1` 前台跑 `./appium.sh` | PID 2880692/2880695，Dec 17 起未变 |
| F9 | 仓库已有 `scripts/ushareiplay-appium.service`（systemd `Restart=always`），但生产不用，且**不含** `adb connect` | `scripts/ushareiplay-appium.service:8` |
| F10 | 远端有 `python3` + PyYAML、无 `yq`；`adb` 在 PATH（`/home/tony/.local/bin/adb`）、`timeout` 在 `/usr/bin/timeout` | 远端只读核验 2026-12-21 |
| F11 | `config.local.yaml` 深合并语义 = dict 递归合并、list 整体替换；文档示例就是覆盖 `device.name` | `openspec/specs/local-config/spec.md`、`docs/config.md:50` |
| F12 | `docs/config.md` 明确 `config.yaml` 顶层段**只有十段** | `docs/config.md:69` |

---

## 1. 配置方案

### 1.1 唯一事实来源

`device.name` 是 ADB 端点的唯一事实来源。**一个字符串，三处消费者**：

```
config.yaml:device.name  ──┬─→ appium.sh（读配置）→ adb connect <endpoint>
  （config.local.yaml 覆盖）│
                            └─→ AppContainer._init_driver → deviceName capability
```

同一台手机因此只会有一条 adb transport（serial = connect 时用的那个字符串），
Appium 的设备选择变成确定性命中，而不是今天这种「`deviceName` 与已注册 serial
不一致、靠宽松匹配兜底」的偶然。

### 1.2 配置键

`config.yaml` 的 `device:` 段（顶层段数量不变，仍为十段）：

```yaml
device:
  # ADB 端点（host:port）。这是端点的唯一事实来源：
  # appium.sh 用它建立/维护 adb 传输，AppContainer 用它作为 deviceName capability。
  # 机器级差异放 config.local.yaml（同一份 config.local.yaml 在 worktree 间是链接共享的）。
  name: "192.168.8.151:5555"
  platform_name: "Android"
  platform_version: "10"
  automation_name: "UiAutomator2"
  no_reset: true

  # 传输层恢复（Transport Recovery）：adb 链路断掉后的自动重连策略。
  # 详见 docs/adr/0014-adb-endpoint-ownership-and-transport-recovery.md
  reconnect:
    enabled: true
    interval_seconds: 30        # 探测间隔
    probe_timeout_seconds: 15   # 单次探活（真实设备往返）的上界
    connect_timeout_seconds: 15 # 单次 adb connect 的上界
    verify_timeout_seconds: 30  # connect 后等待状态回到 device 的上界
    failure_threshold: 2        # 连续 N 次探活失败才动手（抑制抖动误伤）
```

### 1.3 脚本的读取路径

`appium.sh` 用**系统 python3 + PyYAML** 读取，语义与 `ConfigLoader` 一致
（dict 递归合并；list/标量整体替换），不依赖仓库 venv（venv 可能在脚本运行时还不存在）：

- 基线：`<repo>/config.yaml`
- 覆盖：`<repo>/config.local.yaml`（存在且非空才合并；缺失/为空 = 基线）
- 读取失败（YAML 解析错误 / `device` 段缺失 / `device.name` 缺失）→ **fail-fast，
  打印明确错误并以非零码退出**，不猜测端点。

**语义漂移防线**：新增测试断言「脚本读取出的有效 `device` 映射 == `ConfigLoader.load_config()`
读出的 `device` 映射」，覆盖「仅基线 / 本地覆盖端点 / 本地覆盖 reconnect 子键 / 本地无 device 段 /
本地文件为空」五种输入。这样脚本与服务的合并语义不会各自漂移。

> 路径说明：脚本按 `ROOT_DIR`（`BASH_SOURCE` 推导）解析配置文件，与 `run.sh` 的
> `ROOT_DIR` 口径一致。worktree 里的 `config.local.yaml` 由 `run.sh` / `scripts/init_worktree.sh`
> 从主工作区链接而来（既有机制），脚本无需自己找主工作区。

### 1.4 远端落位要求（部署期一次性人工动作）

1. 远端 `config.local.yaml` 的 `device.name` 统一为 `goldens-galaxy-note9.tail70818.ts.net:5555`
   （脚本今天已在用的字符串；Tailscale 主机名比 LAN IP 更抗 IP 变更）。
2. 清理可能残留的旧 transport：统一后若 `adb devices` 仍列出旧串（如
   `10.147.18.245:5555`），执行 `adb disconnect <旧串>`，确保**同一台手机只有一条 transport**。
3. `config.local.yaml` 是 gitignored 的本地文件，不进版本库；仓库基线 `config.yaml`
   保持一个合理的默认值。

---

## 2. 自动重连实现计划

### 2.1 分层职责

```
┌─ 传输层（adb server ↔ 设备）──────────────────────────┐
│ appium.sh 看门狗：探活 → disconnect → connect → 验证   │  ← 本变更新增
└───────────────────────────────────────────────────────┘
┌─ 会话层（Appium session ↔ App）────────────────────────┐
│ @with_driver_recovery → DriverLifecycle.reinitialize    │  ← 既有，不改
└───────────────────────────────────────────────────────┘
```

看门狗只修传输层；会话层由服务现有机制负责。传输层恢复后，服务在下一次 UI 调用失败时
触发 reinit，此时设备已可被 adb 识别 → 新 session 建立成功。

### 2.2 `appium.sh` 结构

保持「appium 在前台」的生产形态不变（herdr 面板直接跑 `./appium.sh`），看门狗作为
**后台子进程**运行，随 appium 一起退出。

```bash
#!/bin/bash
# 注意：不使用 set -e —— 看门狗循环里单条命令失败不得终止整个脚本。
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- 配置 ---
read_device_config()          # python3 读 config.yaml + config.local.yaml，输出 name 与 reconnect.*
# --- adb 动作 ---
adb_state()                   # adb -s <serial> get-state → device|offline|unknown|""（服务端查询，不触设备）
adb_alive()                   # timeout <probe_timeout> adb -s <serial> shell true（真实往返）
adb_connect_once()            # timeout <connect_timeout> adb connect <serial>
adb_disconnect()              # adb disconnect <serial>（永远带精确 serial）
adb_repair()                  # disconnect → connect → 等待 get-state == device（最多 verify_timeout）
# --- 看门狗 ---
watchdog_loop()               # 见 2.3
# --- 主流程 ---
main()                        # 读配置 → 首次连接 → 起看门狗 → exec appium
```

`main "$@"` 仅在脚本被直接执行时调用（沿用 `run.sh:440-442` 的可 source 模式），
使函数可被 pytest 单独驱动测试。

### 2.3 看门狗状态机

```
loop:
  sleep(interval_seconds)
  state ← adb_state(endpoint)
  if state ≠ "device":                     # 硬故障：transport 不在 / offline / 未注册
      repair(); continue
  if adb_alive(endpoint):                  # 探活成功
      consecutive_failures ← 0; continue
  consecutive_failures ← consecutive_failures + 1
  if consecutive_failures ≥ failure_threshold:
      repair(); consecutive_failures ← 0
```

**为什么必须探活而不是只看状态**：生产事故中 transport 仍在 adb 设备列表里
（transport_id 持续增长），但 `adb shell getprop` 60s 超时 —— 状态仍是 `device`，
只看状态永远发现不了。探活必须真正往返一次设备。

**为什么要有 `failure_threshold`**：一次误判的代价是 disconnect + connect → Appium
会话被杀 → 服务必须 reinit → 房间可能需要重建（生产上出现过「派对关闭了」→
`create_party_flow`）。两次连续失败才动手，把抖动误伤挡在外面。默认参数下最坏
检测时延 ≈ `30s × 2 + 15s ≈ 75s`，仍显著早于服务自身察觉（60s `adbExecTimeout` +
90s HTTP 预算 ≈ 150s）。

### 2.4 修复动作

```
adb_repair():
  log "[adb-watchdog] repair start: endpoint=<serial> state=<prev_state>"
  adb disconnect <serial>                  # 强制拆掉 transport；必须带 serial
  timeout <connect_timeout> adb connect <serial>
  等待 ≤ verify_timeout 直到 adb_state == "device"
  log "[adb-watchdog] repair ok|failed: endpoint=<serial> elapsed=<n>s"
```

铁约束：
- **永远带精确 serial**。裸 `adb disconnect` 会切断同机 `emulator-5554`（Waydroid
  虚拟音频设备正在用），绝不允许。
- 不用 `adb kill-server` / `adb start-server`（会打断 `emulator-5554`）。
- 不用 `adb reconnect`（粒度不精确、版本行为不一致）。
- 修复失败**不退出**看门狗，下一轮继续。

### 2.5 首次连接

`main` 在启动 appium 前做一次 `adb connect`。**首次连接失败不终止脚本**：Appium
仍要启动 —— 它是唯一能修复传输层的组件；服务侧已有 `ServiceUnavailable` 启动退避
（30s→300s，最长 2h）兜底。让 Appium 退出反而会移除修复能力。

### 2.6 日志（遵守 AGENTS.md 日志静默）

看门狗**只在行为触发时输出**，且只写 stdout（与 Appium 同一个 herdr 面板的
scrollback，便于 `pane read` 取证），不新建日志文件：

- 修复开始 / 修复成功 / 修复失败
- 探活连续失败达到阈值时，先于修复输出一行

纯稳态（探活成功）**不输出任何行**。

### 2.7 生命周期

- 看门狗 = `appium.sh` 的后台子进程；`trap ... EXIT INT TERM` 在 appium 退出时
  `kill` 看门狗，避免留下孤儿循环。
- 不引入 supervisor、不改 herdr 面板用法、不改 systemd unit（本变更不解决
  「Appium 进程崩了没人拉起」，那是独立观察项）。

### 2.8 为什么不改 `run.sh`

`run.sh:401-416` 是第三处 adb 知识：启动时检查、触发条件是「设备数为 0」（设备
`offline` 或有其它设备在线时根本不触发）、从不看 `device.name`、永远不重连。
它服务的是 **Waydroid 本机**路径（`dnsmasq.waydroid0.leases` → 容器 IP +
`127.0.0.1:5555`），与本变更的**远端物理设备**路径是两件事。本变更不改它，避免把
两个语境混进同一个函数。若后续要收敛，另开变更。

---

## 3. 测试计划

新增 `tests/test_appium_script.py`（pytest，POSIX-only skip；沿用
`tests/test_run_sh_config_link.py` 的 sandbox + PATH 注入假 `adb` 的做法）：

| # | 用例 | 断言 |
|---|---|---|
| T1 | 配置读取与 `ConfigLoader` 等价 | 五种输入（仅基线 / 本地覆盖端点 / 本地覆盖 reconnect 子键 / 本地无 device 段 / 本地文件为空）下，脚本读出的有效 `device` 映射 == `ConfigLoader.load_config()` 的 `device` 映射 |
| T2 | 读取失败即失败 | YAML 语法错误 / 缺 `device` 段 / 缺 `device.name` → 脚本以非零码退出并打印明确错误，不使用任何默认端点 |
| T3 | 修复序列正确 | 假 adb 记录调用序列：探活失败达阈值 → `disconnect <serial>` → `connect <serial>` → 验证 `get-state` |
| T4 | 健康时不打扰 | 探活一直成功 → 断言**零** `disconnect` / `connect` 调用（不制造动作） |
| T5 | 不误伤其它设备 | 断言全程没有任何对 `emulator-5554` 或非目标 serial 的 `disconnect`；`adb disconnect` 永远带精确 serial |
| T6 | 首次连接失败不阻断启动 | 假 adb 的 `connect` 失败 → 脚本仍启动 appium，看门狗继续工作 |
| T7 | 阈值生效 | 连续 1 次失败不修复；连续 2 次失败修复一次 |

假 `adb` 通过 `PATH` 注入并把调用序列写入临时文件供断言。

---

## 4. 验收计划（真机，允许生产破坏性）

用户已批准在生产上做破坏性实测（决策 5a）。顺序：

### 阶段 A：静态与本地

1. `pytest tests/test_appium_script.py` 全绿。
2. `bash -n appium.sh` 语法检查；`shellcheck`（若有）。
3. 全量 `pytest` 无回归（本变更不碰 `src/`，预期零 diff）。

### 阶段 B：远端落地（部署时执行，见 §1.4）

4. 远端 `config.local.yaml` 统一端点；清理残留旧 transport。
5. 重启远端 `appium.sh` 面板 → 确认 `adb devices` 只有一条手机 transport，且等于配置值。

### 阶段 C：真机破坏性验收

6. 记录基线：Appium `/status` 200 ready、adb 设备列表、SharePlay PID、`state.ready` 时间戳。
7. **制造断链**：在远端 `adb disconnect <endpoint>`（比关手机 Wi-Fi 温和，不动手机侧设置）。
8. 观察窗口（≤ 120s）：
   - 看门狗日志出现 `repair start` → `repair ok`；
   - `adb devices` 重新出现该 serial 且状态为 `device`；
   - `emulator-5554` transport **未受影响**；
   - 服务侧恢复：`driver.reinit.error` → `driver.reinit.ok` → `recovery.reinitialized`，
     `state.ready` 恢复且 gap 在可接受范围内。
9. 负向控制：重复一次「只让 `adb shell` 超时而不 disconnect」的场景不可控（依赖真实
   无线抖动），因此该项以 DEFER 记录，不伪造通过。
10. 证据留存：`docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/`
    （契约 / 前置 / 清单 / 执行报告 / evidence）。

### 阶段 D：合并与部署

11. 验收通过 → squash 合并为**一个**提交 → 远端 herdr 面板部署（`git pull` → 停旧
    三件套 → 服务面板 `bash ./run.sh`）→ 部署后复核。
    - 远端 `appium.sh` 是未提交脏改动，部署前需先处置（`git checkout -- appium.sh`
      或等价的非破坏性还原），否则 `git pull` 会被本地修改挡住。

---

## 5. 明确不做的事（Non-goals）

- 不改 `src/` 下任何产品代码；不动会话层恢复、房间逻辑、驱动装饰器。
- 不引入 adb 子进程调用到 Python 服务。
- 不解决「Appium 进程崩了没人拉起」（无 supervisor）——独立观察项。
- 不改 `run.sh` 的 Waydroid adb 分支——独立语境，另开变更。
- 不新增顶层配置段（`config.yaml` 顶层段仍为十段）。
- 不改 `config.local.yaml` 的元素覆盖策略。
