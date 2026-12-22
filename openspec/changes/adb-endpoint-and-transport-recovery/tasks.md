## 任务图

> 括号内是 GitHub issue 编号。依赖关系用 GitHub 原生 issue dependencies 表达
> （`issue_dependencies_summary.blocked_by`），正文同时保留 `Blocked by:` 行以便
> 纯文本可读。

## 1. 决策与规格（T1 · 无前置）

- [x] 1.1 ADR-0014：记录「ADB 端点由配置拥有，传输层恢复由 Appium 启动脚本承担」的决策、被否方案与后果。
- [x] 1.2 OpenSpec change：`proposal.md` / `design.md` / `tasks.md` / 两份 `specs/*/spec.md`。
- [x] 1.3 GLOSSARY.md：新增 **ADB Endpoint** / **Transport Recovery** / **Session Recovery** 三个术语，
      与既有 **Persistent ADB Port Forward** 区分开（后者只服务 Waydroid 容器）。

## 2. 配置落地（T2 · 无前置）

- [x] 2.1 `config.yaml` 的 `device:` 段新增 `reconnect:` 子段（5 个参数 + 默认值），
      `device.name` 补注释说明「唯一事实来源 + 机器差异走 config.local.yaml」。
- [x] 2.2 `docs/config.md`：`device` 段表格补充 `device.reconnect.*` 与端点归属规则；
      在「Common Local Overrides」里明确 ADB 端点属于机器级差异。

## 3. 脚本端点来源（T3 · Blocked by T2）

- [x] 3.1 `appium.sh` 新增 `read_device_config()`：系统 python3 + PyYAML 读取
      `config.yaml` + `config.local.yaml`（dict 递归合并语义），输出端点与恢复参数。
- [x] 3.2 读取失败（YAML 错误 / 缺 `device` 段 / 缺 `device.name`）→ fail-fast，非零码退出，
      明确错误信息，不使用默认端点。
- [x] 3.3 删除硬编码的 `adb connect <addr>`，改为使用读到的端点；首次连接失败**不**终止脚本。
- [x] 3.4 `main "$@"` 仅直接执行时调用（沿用 `run.sh` 的可 source 模式），函数可被测试驱动。

## 4. 传输层看门狗（T4 · Blocked by T3）

- [x] 4.1 `adb_state()`（`get-state`，服务端查询）、`adb_alive()`（`timeout` 包裹的真实往返探活）。
- [x] 4.2 `adb_repair()`：`adb disconnect <serial>` → `adb connect <serial>` → 等待
      `get-state == device`；**永远带精确 serial**，禁用裸 `adb disconnect` / `kill-server` / `reconnect`。
- [x] 4.3 `watchdog_loop()`：interval 探测 → 状态异常即修复；探活连续失败达
      `failure_threshold` 才修复；成功后计数归零。
- [x] 4.4 生命周期：看门狗作为后台子进程随 appium 退出（`trap` 清理），不残留孤儿循环。
- [x] 4.5 日志：仅在修复开始 / 修复成功 / 修复失败 / 达阈值时输出到 stdout；
      稳态零输出（AGENTS.md 日志静默）。

## 5. 行为测试（T5 · Blocked by T3, T4）

- [x] 5.1 `tests/test_appium_script.py`：配置读取与 `ConfigLoader` 等价（T1 五种输入）。
- [x] 5.2 读取失败即失败（T2）。
- [x] 5.3 修复序列正确（T3）、健康时零动作（T4）、不误伤其它 serial（T5）。
- [x] 5.4 首次连接失败不阻断启动（T6）、阈值生效（T7）。
- [x] 5.5 `bash -n appium.sh` 语法检查；全量 `pytest` 无回归（本变更不碰 `src/`）。

## 6. 真机验收与部署（T6 · Blocked by T5）

- [x] 6.1 远端落位：统一 `config.local.yaml` 端点、清理残留旧 transport、重启 `appium.sh`
      面板、确认 `adb devices` 只有一条手机 transport 且等于配置值。
- [x] 6.2 真机破坏性验收：`adb disconnect <endpoint>` → 观察 ≤120s 内的看门狗修复 → 服务
      `driver.reinit.ok` → `state.ready` 恢复；`emulator-5554` 未受影响。
- [x] 6.3 验收制品留存 `docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/`；
      报告 `docs/patrol/run71-adb-recovery-report.md`。
- [x] 6.4 squash 合并为**一个**提交 → 远端 herdr 面板部署 → 部署后复核
      （远端 `appium.sh` 脏改动需先处置，否则 `git pull` 会被本地修改挡住）。
- [x] 6.5 归档报告、关闭本变更的 issue（附 PR 链接）、删除 worktree、关闭所有 agent。
      （编排者补充校正 2026-12-22 10:2x CST：四项子项均已证实完成 —— 归档 3 个提交已 push、
      #610/#615 均已关闭并附 PR #616/#617 链接、run71-fix worktree 与两个远端分支已删除、
      本轮全部 dispatch 均已 settled。唯一残留：`ctx_778bf4bb242e` 的 terminal 仍为 retained
      且 identity 未证明（`worker-stop` 返回 alreadySettled / processAction=none，
      `worker-show` 报 stage=settled、Next action: none）——属终端回收残留，非交付缺口，
      且其 worktree 已删除。详见 docs/patrol/run71-cleanup-report.md §7。）
