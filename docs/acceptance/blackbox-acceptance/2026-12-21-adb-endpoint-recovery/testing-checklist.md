# Testing Checklist — run71 ADB 端点 + 传输层看门狗真机验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run71-adb-endpoint-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/
- source_contract: acceptance-contract.md（v1.0）

## Rules
- 仅使用本清单、公开运行面与已授权动作；不读取/依赖修复实现细节作为行为证据（源码仅用于理解预期 marker 名称）。
- 每个测试捕获原始外部输出作为证据；结论标注 **已证实 / 推断 / 未验证**。
- 唯一破坏性动作：`adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（显式 serial），执行一次，不重试、不调参重测。
- 唯一远端注入面板：经 `pane list` 实时核对的仓库 shell `w1:pA`（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）；`w1:p1`（`./appium.sh`）只读 `pane read`。

| ID | Linked Acceptance Gate | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence To Capture | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-001 | AC-BUILD | 确认被验对象：PR #616 已合并部署 `99e3e1f`；PR #617 docs-only 无产品代码 | 本地 worktree `run71-fix` @ `8f8d442` | `git log/of diff/status`；`gh pr view 616/617`、`gh issue view 615` | #616 MERGED→`99e3e1f`；#617 OPEN 仅 2 个 docs 文件（+193/−21）；本地 HEAD `8f8d442` 基于 `99e3e1f` | `evidence/local-build-pr.txt` | 若 #617 含非 docs 改动 → 标记范围异常并如实记录 | pending |
| TEST-002 | AC-T61-CONFIG | §6.1 端点落位：生效 `device.name` 为无线端点 | 远端只读（`w1:pA` 注入快照脚本 `run71_accept_snap.py`） | 读取 `config.local.yaml:41-44`、`config.yaml:726-745`，按深合并解析生效 `device.name` | 生效值 == `goldens-galaxy-note9.tail70818.ts.net:5555` | `evidence/precheck-snapshot.txt`（`CONFIG` 段） | 不一致 → §6.1 未证实，记录实际值 | pending |
| TEST-003 | AC-T61-ADB | §6.1 传输落位：恰一条手机 transport 且等于配置；emulator 在位 | 同上 | 解析 `adb devices -l`；`get-state` + `shell echo ok` 探活两设备 | 手机恰 1 条且 serial == 配置值；`emulator-5554` 在列；两设备探活 rc=0 | 同上（`ADB` 段） | 多余/缺失 transport → §6.1 未证实 | pending |
| TEST-004 | AC-T61-GIT | §6.1 清理：旧 ` M appium.sh` 消失；遗留物原样 | 同上 | `git status --short`；`config.local.yaml` / `data/room_state.json` stat+sha256 | `git status --short` 仅 `?? 200/260/300`（无 ` M appium.sh`）；`room_state` 内容/sha 与巡检基线一致 | 同上（`GIT`/`CONFIG` 段） | 出现 ` M appium.sh` → §6.1 未证实 | pending |
| TEST-005 | AC-T61-RUNTIME | 运行的是 `99e3e1f` 版脚本且看门狗进程在跑、Appium ready | 同上 | `sha256(appium.sh)` 前 16 位；`ps` 进程树；HTTP `/status` | sha16 `7def062c5811fcd8`；`134280` 主脚本 + 看门狗子 shell（`sleep 30` 循环）+ node appium；HTTP 200 `ready:true` | 同上（`PROCESSES`/`APPIUM_STATUS` 段） | sha/进程不符 → 记录实际运行内容 | pending |
| TEST-006 | AC-T62-PRE | 断链前基线（场景脚本运行前） | 远端只读 + `herdr pane read w1:p1` | 运行基线快照；读取 Appium 面板尾部输出 | 快照完整：`InChatReady`+双锚点+`ui_lock=unlocked`+`queue_size=0`+party 一致+`timers_running`；`driver.*`/`recovery.*`/`request_timeout`=0；看门狗 marker=0/面板无 `[adb-watchdog]` | `evidence/precheck-snapshot.txt`、`evidence/precheck-appium-pane.txt` | 基线已有异常 → 先记录再决定是否仍执行（任务书授权继续） | pending |
| TEST-007 | AC-T62-TRANSPORT | **§6.2 核心**：`adb disconnect <serial>` 后 ≤120s 看门狗自动修复 | 经 `pane list` 复核 `w1:pA` 标题/cwd 后上传并后台运行 `run71_accept_scenario.sh` | 脚本校验配置/adb 基线 → 记 T0 → `adb disconnect <serial>` → 每秒轮询 `adb devices -l`（+`get-state`/`shell echo ok` at device）→ 记 T1/`T1−T0`；同时读 `w1:p1` stdout | 手机 transport 恢复且等于 `<serial> device`，探活 rc=0；**T1−T0 ≤ 120s**；Appium 面板出现 `[adb-watchdog] repair start` / `repair ok`（从稳态 0 → >0）；`adb devices -l` 恢复两条 transport | `evidence/t0-disconnect-scenario.txt`、`evidence/appium-pane-watchdog.txt` | `T1−T0>120s` 或 200s 未恢复 → **FAIL（NO-GO，非 DEFER）**，如实记录实测/理论差；不重试、不改参 | pending |
| TEST-008 | AC-T62-EMU | `emulator-5554` 全程未受影响 | 场景脚本内每轮检查 | 每轮 `adb devices -l` 是否含 emulator；每 5 轮 `adb -s emulator-5554 shell echo ok`；首尾探活 | `EMU_MISSING=0`、`EMU_PROBE_FAIL=0`；`FINAL_PROBE[emulator-5554] rc=0` | `evidence/t0-disconnect-scenario.txt` | emulator 被误伤 → FAIL，记录时刻 | pending |
| TEST-009 | AC-T62-SERVICE | **§6.2 核心**：服务侧自动恢复 + T2 | T1 后尽快运行快照（`post-snap1-recovery`） | 读 events 稀有事件（`driver.reinit.start/ok/error`、`recovery.reinitialized/failed`、`driver.request_timeout`）、`state.ready`、`status.json`、主日志 W/E/TB | 出现 `driver.reinit.ok`（或等价 `recovery.reinitialized`）；`state.ready` 恢复推进；`status.json` 回到 `InChatReady`+双锚点+`ui_lock=unlocked`+`queue_size=0`；记录 T2 与 `T2−T1`；无人工/机器人命令 | `evidence/post-snap1-recovery.txt`、`evidence/appium-pane-watchdog.txt` | 未自动恢复 → 立即静默 `/` 投递恢复命令（记录）并判 FAIL；超时未恢复 → FAIL | pending |
| TEST-010 | AC-T62-POST | 恢复后持续快照（≥2 次，间隔 ≥1min；≥1 次 ≥5min） | 恢复后定时运行快照 | `post-snap2-plus1m`（≥60s 后）、`post-snap3-plus5m`（距 snap1 ≥300s） | 主日志行数/mtime 推进；events 总量/`state.ready` 推进；无新 E/TB；无新 `recovery.failed`；看门狗回到稳态（无新修复 marker） | `evidence/post-snap2-plus1m.txt`、`evidence/post-snap3-plus5m.txt` | 新增 E/TB 或恢复失败 → 记录并复查是否本轮引起 | pending |
| TEST-011 | AC-SMOKE | 基础功能未受影响 | 上述快照 | 汇总：Appium 200/ready、adb 双设备、`status.json`、锁平衡（主日志 markers）、`queue_size=0`、聊天/播放（`chat.log`、`Playback started`、`message.dispatch.screen` true、`command.result`）、Timer（`Triggering timer`/`Timer ...`） | 全部保持健康；恢复后 `state.ready` 连续推进；无功能失败新增 | 快照 evidence | 新功能失败 → 记录并评估影响；不得放过 | pending |
| TEST-012 | AC-DEFER | 遗留 DEFER 复核 | 快照 + 报告对照 | 逐条核对 `AC-LIVE`/`AC-CONTENTION`/`AC-PROD`/`AC-P1-PROD`/`AC-P2-PROD`/`D4/M1/W2`/`M2/M3/W1`/`P2-A~F`/`O1~O8`/run70 观察项 | 每项给「已证实 / 未触发 / 未验证（DEFER）」；`AC-CONTENTION` 给出本轮脚本读取范围/字节/耗时/maxrss；`D4/M1/W2` 区分传输层 vs 会话层；15:00 `keyword_15` 未到 → 「未触发 / 未验证」 | 快照 evidence + 报告 | 未触发项不得写已修复；难复现项写「该缺陷难复现，修复路径未被真机演练」 | pending |
| TEST-013 | AC-DELIVER | 制品/报告齐全、零代码改动、未提交/未合并/未部署 | 本地 | 写 4 制品+evidence+2 报告；`git status --short` 复核 | 目录文件齐全；`git status` 仅新增验收/报告文件；`HEAD` 仍 `8f8d442`；无合并/部署 | `evidence/local-status.txt` | 缺件 → 补齐后重核 | pending |
| TEST-014 | AC-VERDICT | 最终判定与 GO/NO-GO | 汇总全部证据 | 对照 acceptance-contract 各 gate；写 accept report | 明确 PASS/FAIL + GO/NO-GO；每条标注已证实/推断/未验证 + 证据位置；worker_done 含结论 | `docs/patrol/run71-accept-report.md` | 任一核心 FAIL → NO-GO（不判 PASS-with-DEFER 掩盖） | pending |

## Execution Constraints
- Allowed commands/interfaces: 本地只读 git/gh/文件写入验收目录；远端仅 `herdr --machine ushare-play-103 pane list|read|run|process-info|wait-output`，向确认过的仓库 shell `w1:pA` 注入只读命令与授权场景脚本；`adb disconnect <精确 serial>` 一次；Appium `/status` HTTP 只读；日志/events 流式只读。
- Disallowed observations: 不使用 mocks/改代码；不读其他历史 run 内容；不全量 glob `artifacts/2026*`；不向 `./appium.sh` / `./run.sh` / `tail -f` / `sqlite_web` / `watch adb devices` 面板注入；不 ssh/scp/rsync/session attach/pane focus/server stop。
- External side-effect limits: 唯一外部副作用 = `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（授权）；若服务不恢复才允许通过 `.agent/commands/*.cmd` 投递静默 `/` 恢复命令；禁止重启服务/Appium/adb server、kill、部署、git 写操作。
- Retry/remediation limits: 破坏性断链只执行 1 次，不重试、不调参后重测；快照只读可多次（间隔 ≥1min/≥5min）。
- Prerequisite dependencies: 远端可达（herdr `ushare-play-103`）；`w1:pA` 为仓库 shell；目标端点与配置一致；Appium 200、adb 双设备在线。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-22 09:41 CST | 2026-12-22 09:42 CST | pending | evidence/local-build-pr.txt | |
| TEST-002..005 | 待执行 | | pending | evidence/precheck-snapshot.txt | |
| TEST-006 | 待执行 | | pending | evidence/precheck-*.txt | |
| TEST-007..010 | 待执行 | | pending | evidence/t0-*.txt / post-*.txt | |
| TEST-011..014 | 待执行 | | pending | 报告 | |
