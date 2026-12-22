# run71 黑盒验收报告

日期：2026-12-22（CST） · issue #615 · 被验行为来源：PR #616 合并部署的 `99e3e1f`

## 判定结论

**PASS。建议 GO：可以合并并部署。** 核心验收项由远端可观测证据支撑：一次真实手机 ADB 断链在 **17.06s** 内自动恢复（门槛 ≤120s），服务自动完成 driver reinit，emulator 未受影响，恢复后连续快照健康。遗留 DEFER 项均明确维持“未触发 / 未验证”，不宣称已修复。

## 逐条验收结果

| 验收项 | 结果 | 外部证据摘要 |
| --- | --- | --- |
| **AC-BUILD** | **已证实 PASS** | #616 已合并至 `99e3e1f` 并为远端运行版本；#617 为 docs-only，未发现产品代码变更。 |
| **AC-T61-CONFIG** | **已证实 PASS** | `config.local.yaml` 生效端点为 `goldens-galaxy-note9.tail70818.ts.net:5555`；reconnect enabled，threshold=2，interval/probe/connect/verify=30/15/15/30。 |
| **AC-T61-ADB** | **已证实 PASS** | 基线 `adb devices -l` 恰有手机端点 + `emulator-5554`；两者 `get-state=device`、shell 探活 rc=0。 |
| **AC-T61-GIT** | **已证实 PASS** | 远端 HEAD `99e3e1f`；`git status --short` 仅 `?? 200`、`?? 260`、`?? 300`，无旧 ` M appium.sh`，遗留物未被触碰。 |
| **AC-T61-RUNTIME** | **已证实 PASS** | SharePlay、`appium.sh`、看门狗 shell、node 进程持续运行；Appium `/status` HTTP 200、`ready:true`、v2.13.1。 |
| **AC-T62-PRE** | **已证实 PASS** | 断链前基线完整：status 为 `InChatReady`+双锚点+unlocked+queue 0+party 一致+timers running；events 全 INFO 且无 recovery/reinit marker。 |
| **AC-T62-TRANSPORT** | **已证实 PASS** | T0 `09:46:32.334` 执行一次显式 serial disconnect；T1 `09:46:49.399` 回到 device，**17.06s ≤120s**；transport_id 58→60；看门狗 stdout 有 repair start/ok。 |
| **AC-T62-EMU** | **已证实 PASS** | `emulator-5554` 全程在位，`emu_missing_count=0`、`emu_probes=4`、`emu_probe_fail=0`，transport_id 始终 1，最终探活 rc=0。 |
| **AC-T62-SERVICE** | **已证实 PASS** | T2 `09:47:01` 出现 `driver.reinit.ok`（14,103ms）、`recovery.reinitialized`、`recovery.retry`；09:47:02 `state.ready` 恢复，状态收敛。 |
| **AC-T62-POST** | **已证实 PASS** | snap1 09:47:11、snap2 09:48:17、snap3 09:57:12；间隔 +66s/+10m01s。snap3 events=58,044、state.ready=19,274、TB=0、无新增 recovery.failed，双设备/Appium/status 健康。 |
| **AC-SMOKE** | **已证实 PASS** | 播放恢复后继续（09:47:04 `send_playing_message`）；`Playback started=9`、`Playback failed=0`；screen dispatch `25/25 sent:true`；queue drain 20/20；status 持续收敛。 |
| **AC-DEFER** | **未触发 / 未验证（DEFER）** | run69-P1/P2、AC-LIVE、AC-CONTENTION 因果、D4·M1·W2、M2·M3·W1、P2-A~F、O1~O8、run70 三个观察项均不判“已修复”；详见下节。 |
| **AC-DELIVER** | **已证实 PASS** | 验收制品、snap3/defer evidence、两份报告均归档；本节点不改产品代码/测试/配置，不合并、不部署，只提交并推送 `run71-fix`。 |
| **AC-VERDICT** | **已证实 PASS** | 必过门槛全部通过；结论 **PASS**，对合并并部署的建议为 **GO**。 |

## DEFER 项逐条纪律

- **AC-LIVE**：本轮未触发 57 字符样本或失败分支；`Cannot seat`、`cannot find input box entry`、`sent:false` 均未出现。结论：**未触发 / 未验证（DEFER）**。
- **AC-CONTENTION**：只读当前 run 的 `events.jsonl`、主日志和 chat 尾部，逐行流式；未全量 glob `artifacts/2026*`、未做历史全量 grep。snap3 脚本实测 1.28s、maxrss 26,456 KB。争用因果：**未验证（DEFER）**。
- **AC-PROD**：部署后进程连续、无重启；这是本轮运行健康的外部证据，不等于遗留缺陷已修复。传输层断链路径已证实；其他遗留项仍 **未验证（DEFER）**。
- **AC-P1-PROD / AC-P2-PROD**：对应 stale 重试和 `/radio radar` 超时 marker 均未触发，15:00 Timer 未到；**未触发 / 未验证（DEFER）**。
- **D4·M1·W2**：本轮有真实 ADB 传输层断链样本并已 PASS；`driver.request_timeout` 未触发，会话层历史样本不与本轮混合；其余会话/诊断项维持 **未验证（DEFER）**。
- **M2·M3·W1、P2-A~F、O1~O8、run70 三项**：没有本轮目标样本；marker 为 0 只能说明本轮未触发，不能推导修复。结论统一为 **未触发 / 未验证（DEFER）**。

## 未验证项与残余风险

1. Tailscale/网络路径同时不可达时的复合故障恢复时长未验证。
2. 10:00 整点 Timer、15:00 `keyword_15` radar Timer 未覆盖。
3. 所有遗留 DEFER 项没有真机触发样本，不得表述为“已修复”。

## 合并与部署建议

**GO。** 验收核心门槛已由 T0/T1/T2、看门狗 stdout、emulator 全程探活和三次恢复后快照共同证实；下游可以合并并部署。本节点只推送 `run71-fix`，不合并 PR、不启用 auto-merge、不推送 `main`。
