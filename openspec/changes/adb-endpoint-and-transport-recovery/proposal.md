## Why

Android 设备的 ADB 端点目前有两份互不相干的副本：`appium.sh` 里硬编码的
`adb connect <host:port>`，以及 `config.yaml` / `config.local.yaml` 的 `device.name`。
两者在 2026-12-11 实际分叉过一次（验收报告记录过 Appium 差点连到错误设备）；
2026-12-21 生产上同时存在三个指向同一台手机的地址 —— 脚本用 Tailscale 主机名
`goldens-galaxy-note9.tail70818.ts.net:5555`、远端 `config.local.yaml` 用
`10.147.18.245:5555`、仓库基线用 `192.168.8.151:5555` —— 而服务端下发的
`deviceName` capability 与 adb 已注册的 serial 并不一致，设备选择靠 Appium 的宽松
匹配兜底，而不是确定性命中。

第二个问题是链路断了之后接不回来。`adb connect` 对**已注册**的 transport 是空操作
（只输出 `already connected`），而仓库里 `adb disconnect` / `adb reconnect` /
`adb kill-server` 出现 0 次。服务侧虽然已有完整的会话层恢复阶梯
（`@with_driver_recovery` → `DriverLifecycle.reinitialize` → 重建 session），但
`src/` 里没有任何 adb 子进程调用 —— 会话层恢复重建 session 时，adb server 早已不
认识那台设备，于是必然失败。生产上已发生 4 起同类事故（run63 09:08 / 10:17、
run65 20:18、run66 部署 12-21 01:09–01:14），每次表现为
`adb shell getprop ... timed out after 60000ms` → `Error getting device platform
version` → `driver.reinit.error` ×4 → `recovery.failed` ×4 → 就绪空窗 253s。

## What Changes

- `device.name` 成为 ADB 端点的唯一事实来源；`appium.sh` 与 `AppContainer` 共用同一份
  配置，机器差异由 `config.local.yaml` 承担，脚本不再持有硬编码地址。
- `config.yaml` 的 `device:` 段新增 `reconnect:` 子段，承载传输层恢复策略参数
  （探测间隔、探活超时、连接超时、验证超时、连续失败阈值）。
- `appium.sh` 从「一次性 `adb connect` + 前台 `appium`」升级为「读配置 → 首次连接 →
  前台 `appium` + 后台传输层看门狗」，看门狗在 Appium 退出时随之结束。
- 看门狗用**探活**（一次真实设备往返）而不只是 `adb devices` 状态判断链路：生产事故
  中 transport 仍在、但 `adb shell` 60s 超时，只看状态无法发现。
- 修复动作是 `adb disconnect <serial>` → `adb connect <serial>`，强制重建 transport；
  永远带精确 serial，绝不 `adb disconnect`（会切断同机 `emulator-5554`）。
- 新增 `appium.sh` 的行为测试（pytest + PATH 注入的假 adb），以及一次真机破坏性
  验收（`adb disconnect` 制造断链，验证自动自愈）。

## Capabilities

### New Capabilities

- `adb-endpoint-ownership`: ADB 端点的唯一事实来源、脚本与服务的读取路径、以及
  机器差异的落位规则。
- `transport-recovery`: Appium 启动脚本承担的传输层探测、修复、日志与生命周期。

### Modified Capabilities

- `local-config`: 明确 `config.local.yaml` 承载 ADB 端点这类机器级差异，是本变更
  的落地载体（此前该能力只用于 LLM 凭据与设备地址的示例）。

## Impact

- 变更集中在 `appium.sh`、`config.yaml`、`docs/config.md`、`GLOSSARY.md` 与新增的
  OpenSpec / ADR 文档，以及 `tests/` 下的新测试文件；**不触碰 `src/` 下的产品代码**，
  会话层恢复与房间业务逻辑完全不变。
- 远端部署需要一次人工动作：把远端 `config.local.yaml` 的 `device.name` 改成与
  脚本相同的字符串，并清理可能残留的旧 transport。
- Appium 进程本身仍无 supervisor（生产是 herdr 面板里的前台脚本）；本变更不改变这一
  点，作为独立观察项保留。
