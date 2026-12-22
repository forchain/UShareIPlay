# run71 ADB 端点恢复真机破坏性验收报告

日期：2026-12-22（CST） · 远端：`tony@192.168.8.103` / `ushare-play-103` · issue #615

## 判定

**PASS。建议 GO（可合并并部署）。** 核心外部可观测条件成立：手机 ADB 端点在一次真实断链后由看门狗自动恢复，T1−T0 为 **17.06s ≤ 120s**；服务随后自动重建 Appium driver，`emulator-5554` 全程未受影响，恢复后快照持续健康。

## 证据范围

本报告只引用远端只读快照、服务日志/events/status、Appium 面板和一次授权的显式 serial 断链场景。远端纪律为仅使用 `herdr --machine ushare-play-103 pane list|read|run|wait-output|process-info`，未使用 ssh/scp/rsync、未向 `./appium.sh`、`./run.sh` 或 `tail -f` 面板注入文本。

## 时间线与结果

### 断链前基线（已证实）

- 远端 HEAD `99e3e1f`，配置生效端点为 `goldens-galaxy-note9.tail70818.ts.net:5555`；远端遗留物仅 `?? 200`、`?? 260`、`?? 300`。
- Appium `/status` HTTP 200、`ready:true`、v2.13.1；SharePlay、`appium.sh`、看门狗 shell 和 node 进程均在运行。
- `adb devices -l` 为 `emulator-5554`（transport_id 1）和手机（transport_id 58），两者 `get-state=device` 且探活 rc=0。
- 当前 run `20261222-002012-de498bfc` 基线 `state.ready=18,900`，events 全 INFO，`status.json` 为 `InChatReady`、双锚点、`ui_lock=unlocked`、`queue_size=0`、party id 一致、timers running。

### T0、T1 与理论对照（已证实）

- **T0：09:46:32.334 CST**，执行一次且仅一次 `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`，rc=0/out=`disconnected`；09:46:32.411 手机 transport 变为 absent。
- **T1：09:46:49.399 CST**，手机 state 回到 `device`，探活 rc=0；transport_id **58→60**。
- 实测 **T1−T0=17.06s**，满足 **≤120s**，余量 **102.94s**。场景脚本最终 `status=RECOVERED total_s=17.26`。
- 配置理论最坏路径：`failure_threshold: 2` + `interval 30s` + `probe 15s` + `connect 15s` + `verify 30s`，理论约 **105–110s**；实测 17.06s，显著优于理论预算。

### 看门狗证据（已证实）

Appium 面板 `w1:p1` 只读输出记录了两行行为证据：

```text
[adb-watchdog] repair start: endpoint=goldens-galaxy-note9.tail70818.ts.net:5555 state=missing
[adb-watchdog] repair ok: endpoint=goldens-galaxy-note9.tail70818.ts.net:5555 elapsed=0s
```

没有执行人工 `adb connect`、重启服务或机器人命令。看门狗针对配置手机端点工作，未触碰 emulator。

### 服务侧 T2（已证实）

- 断链期 09:46:35/37/41/46 出现 4 次 `driver.reinit.error`、4 次 `recovery.failed`、4 条退避 `driver.reinit.start` WARNING；原因是手机 transport 缺失，属于场景期间预期失败。
- **T2：09:47:01 CST** 出现 `driver.reinit.ok`（`duration_ms=14103`）、`recovery.reinitialized`、`recovery.retry` 和主日志 `_on_driver_reinit:527`；T2−T0≈**28.7s**，T2−T1≈**11.6s**。
- `state.ready` 从 09:46:32 到 09:47:02 有 **30.00s gap**，随后恢复 2s 级推进；09:47:04 `send_playing_message` 正常继续。
- 恢复后 `status.json` 收敛为 `InChatReady`、双锚点、`ui_lock=unlocked`、`queue_size=0`、party id 一致、`timers_running=true`。

### emulator 未受影响（已证实）

场景期间 `emu_missing_count=0`、`emu_probes=4`、`emu_probe_fail=0`；`emulator-5554` transport_id 始终为 1，断链前后均为 `device`，最终探活 rc=0（69ms）。看门狗 stdout 没有 emulator 端点。

### 恢复后三次快照（已证实）

| 快照 | 时间（CST） | 观测结果 |
| --- | --- | --- |
| snap1 | 09:47:11–12 | `state.ready=18,949`；双设备/Appium/status 健康；断链期 12 条非 INFO 已完整出现 |
| snap2 | 09:48:17–18（距 snap1 +66s） | events 57,068→57,185（+117，全 INFO）；`state.ready` +39；无新增恢复失败 |
| snap3 | 09:57:12–14（距 snap1 +10m01s） | events `58,044`、`state.ready=19,274`；主日志 TB=0、E/W 未新增；Appium 200、双设备探活 rc=0、status 收敛；脚本 1.28s、maxrss 26,456 KB |

snap3 的非 INFO events 仍仅为断链期 8 ERROR + 4 WARNING；主日志 `MAIN_LOG_TRACEBACK_LINES=0`，`Application stopped`、`Playback failed`、`HTTPConnectionPool`、`Read timed out` 等异常 marker 为 0。

## 异常、恢复动作与归因

断链期间 4 次 reinit 失败是 transport 缺失导致的预期会话重建失败；第 5 次在看门狗恢复传输后成功。断链前 09:25 的 1 条入座 E 与 2 条资料卡关闭 W 属于用户/事件驱动基线，已与本次故障分离。恢复后没有新的 recovery failure、TB 或服务重启证据。

## 仍未验证项

- Tailscale/网络路径同时失效的复合故障耗时未验证。
- 10:00 整点 Timer 与 15:00 `keyword_15` radar Timer 不在本轮观察窗口内，未验证。
- `AC-LIVE`、`AC-CONTENTION` 的因果争用、run69-P1/P2、D4·M1·W2、M2·M3·W1、P2-A~F、O1~O8、run70 三个观察项均维持 **未触发 / 未验证（DEFER）**；本报告不将“未出现 marker”表述为“已修复”。

## 结论

本轮真实断链验收满足核心门槛，且证据来自外部可观测行为而非代码推断。建议下游按 **GO** 处理合并与部署；遗留 DEFER 项继续由后续专项验收覆盖。
