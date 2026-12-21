# ADB 端点由配置拥有，传输层恢复由 Appium 启动脚本承担

UShareIPlay 的 Android 设备端点此前有两份互不相干的副本：`appium.sh` 里硬编码的
`adb connect <host:port>`，以及 `config.yaml` / `config.local.yaml` 的 `device.name`。
两者在 2026-12-11 实际分叉过一次（验收报告记录过 Appium 差点连到错误设备）；
2026-12-21 生产上同时存在三个指向同一台手机的地址 —— 脚本用 Tailscale 主机名、
远端 `config.local.yaml` 用 `10.147.18.245:5555`、仓库基线用 `192.168.8.151:5555` —— 而
服务端下发的 `deviceName` capability 与 adb 已注册的 serial 并不一致，设备选择靠
Appium 的宽松匹配兜底。

我们决定：`device.name` 是 ADB 端点的唯一事实来源，`appium.sh` 与 `AppContainer`
共用这一份配置，`config.local.yaml` 承担机器差异；传输层恢复由 `appium.sh` 内置的
看门狗承担 —— 探测到目标 serial 不可用时先 `adb disconnect` 再 `adb connect` 强制重建
传输，而不是重复执行 `adb connect`（对已注册的 transport 而言它是空操作，只输出
`already connected`）。

## Considered Options

- **让 Python 服务在 `DriverLifecycle.reinitialize` 里调用 adb 修复传输层**：拒绝。
  adb server 是 Appium 进程的附属资源；服务去操作它会把 Appium 的内部状态变成服务的
  外部依赖，且服务与 Appium 未必同主机。
- **`adb kill-server && adb start-server`**：拒绝。会打断同机运行 Waydroid 虚拟音频
  设备所依赖的 `emulator-5554` 传输。
- **`adb reconnect`**：拒绝。语义作用于全部 / 离线设备，粒度不精确，且不同 adb
  版本行为不一致。
- **新增顶层 `adb:` 配置段**：拒绝。`docs/config.md` 明确 `config.yaml` 的顶层段
  只有十段；端点与恢复策略归入既有的 `device:` 段即可。

## Consequences

- 改端点不再需要改脚本：只改 `config.local.yaml` 的 `device.name` 并重启
  `appium.sh`，脚本与服务读到的是同一个字符串，adb 也只会注册一条 transport。
- 传输层恢复与既有的会话层恢复（driver reinit / `recovery.*`）成为两层不同职责：
  前者由脚本修复 adb 传输，后者由服务重建 Appium 会话。此前代码与词汇里都只有后者，
  这正是「链路恢复了也接不上」的根因 —— 服务重建会话时，adb 已经不认识那台设备了。
- 生产端到点统一需要一次人工动作：把远端 `config.local.yaml` 的 `device.name` 改成
  与脚本相同的字符串，并清理可能残留的旧 transport。
- Appium 进程本身仍无 supervisor（生产是 herdr 面板里的前台脚本），本决策不改变这一
  点；它作为独立观察项保留。
- 传输层探测是探活而非仅看状态：`adb devices` 显示 `device` 不代表链路可响应
  （生产事故中传输仍在、但 `adb shell` 60s 超时），因此看门狗需要真正往返一次设备。
