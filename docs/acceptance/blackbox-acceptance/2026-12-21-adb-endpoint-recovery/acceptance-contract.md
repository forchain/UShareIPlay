# Acceptance Contract — run71 ADB 端点配置化 + 传输层恢复真机验收（PR #617 / #616）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- skill_version: 2026-12-22（沿用 run69 验收模板）
- workflow_id: run71-adb-endpoint-recovery
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/
- source_contract: 编排者任务书「run71 验收节点任务书：#615 T6.2 真机破坏性验收（已授权 adb disconnect）+ T6.3 制品」（task `task_2d43ff908c51` / dispatch `ctx_0bae76546aef`）+ issue #615（https://github.com/forchain/UShareIPlay/issues/615）+ `docs/patrol/run71-patrol-report.md` §7.2/§9 + `docs/patrol/run71-fix-report.md` + `docs/patrol/run71-health-report.md`
- precondition_report: docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/precondition-report.md
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal
- User-visible outcome: 对已部署构建 `99e3e1f`（PR #616 squash：ADB 端点配置化 + 传输层看门狗）做 issue #615 §6.2 要求的**真机破坏性验收**：在生产远端对配置端点 `goldens-galaxy-note9.tail70818.ts.net:5555` 执行 `adb disconnect <serial>`，测定看门狗在 **≤120s** 内是否自动修复传输（`adb disconnect <serial>` → `adb connect <serial>` → `get-state == device`）、服务是否出现 `driver.reinit.ok`（或等价成功 marker）且 `state.ready`/`status.json` 恢复到 `InChatReady` + 双锚点 + `ui_lock=unlocked`、`emulator-5554` 是否全程未受影响；同时独立复核 #615 §6.1 远端落位、基础功能冒烟、遗留 DEFER 项，给出可追溯 PASS / FAIL 与明确 **GO / NO-GO** 建议。
- Why this matters: 旧构建 `8564368` 于 12-21 22:26–22:41 发生真实 ADB/Appium 失联（`driver.request_timeout`×31 / `reinit.error`×36 / `recovery.failed`×36）；PR #616 的看门狗是唯一新增的传输层恢复机制，9h 稳态零输出不能证明修复路径在真机成立。验收结论必须由外部可观测证据支撑，不能靠「代码看起来对」或「测试没报错」判过。
- Required completion date/context: run71（2026-12-22 CST）；验收制品落 `docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/`，报告落 `docs/patrol/run71-adb-recovery-report.md` 与 `docs/patrol/run71-accept-report.md`，向编排者发 worker_done（含 GO/NO-GO）。**不合并、不部署、不改产品代码、不启动子 agent。**

## Scope
- In scope:
  - **#615 §6.1 远端落位独立复核（只读）**：`config.local.yaml` `device.name`；`adb devices -l` 恰好一条手机 transport 且等于配置值、`emulator-5554` 在位；远端 `git status --short` 不再有 ` M appium.sh`；运行进程/看门狗/Appium `/status`。
  - **#615 §6.2 真机破坏性验收（唯一授权破坏性动作，issue #610 决策 5a）**：记录断链前基线 → 记录 T0 → `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（注入已核对的仓库 shell，不注入 Appium/run.sh/tail 面板）→ 每秒轮询 `adb devices -l` + `get-state` + `shell echo ok` → 记录 T1 与 `T1−T0` → 对照 ≤120s 判定 → 观察看门狗 stdout marker（Appium 面板 `w1:p1` 只读）→ 观察服务侧恢复（`driver.reinit.ok`/`recovery.reinitialized`/`state.ready`/`status.json`，记录 T2）→ `emulator-5554` 是否存在/探活失败计数 → 恢复后至少 2 次只读快照（间隔 ≥1 分钟）与 1 次 ≥5 分钟连续性快照。
  - **基础功能冒烟**：服务健康、Appium 200/ready、adb 双设备、房间状态 `InChatReady` + 双锚点、`ui_lock`/`chat_backfill` 锁平衡、`queue_size=0`、聊天/播放在线链路未受影响、整点 Timer 正常、命令链路（只读观察为主）。
  - **遗留 DEFER 复核**：`AC-LIVE`、`AC-CONTENTION`（本轮纪律执行证据）、`AC-PROD`、`AC-P1-PROD`、`AC-P2-PROD`、`D4/M1/W2`（区分 ① adb 传输层断链样本 vs ② `driver.request_timeout` 会话层样本）、`M2/M3/W1`、`P2-A~F`、`O1~O8`、run70 三个观察项。
  - **构建绑定复核**：PR #617（docs-only，2 files +193/−21；被验行为来自已合并 PR #616 `99e3e1f`）；远端 HEAD `99e3e1f`。
  - **验收制品与报告**：本目录 4 份制品 + `evidence/` + `docs/patrol/run71-adb-recovery-report.md` + `docs/patrol/run71-accept-report.md`。
- Out of scope / Non-goals:
  - 合并（squash #617）、部署、远端 `git pull`/checkout/stash/clean、重启/停止/启动 SharePlay 或 Appium、改远端源码/配置/遗留物（`?? 200/260/300`、`config.local.yaml`、`data/room_state.json`）。
  - 修改产品代码/测试/脚本；`git add`/`commit`/`push`。
  - 裸 `adb disconnect`、`adb kill-server`、`adb start-server`、`adb reconnect`；向 `./appium.sh`、`./run.sh`、`tail -f`、`sqlite_web`、`watch adb devices` 面板注入；`ssh`/`scp`/`rsync`/`session attach`/`pane focus`/`server stop`。
  - 全量 glob `artifacts/2026*`、全量历史日志 grep、把全部 events 长期驻留内存；启动子 agent / helper worker。
  - 对真机未触发项伪造「已验证 / 已修复」；#615 §6.5 收尾（归档/关 issue/清分支）由收尾节点负责。

## Roles
- User: 通过 Orca 任务书授予验收契约、只读远端取证、执行已授权 `adb disconnect` 破坏性动作与写验收制品；不授予合并/部署/改代码/提交。
- Acceptance Coordinator / Testing Agent: 本验收 worker（task `task_2d43ff908c51` / dispatch `ctx_0bae76546aef` / terminal `term_5f286397-8d8e-4d04-9db0-eab7ec7304f7`）。任务书禁止启动子 agent，故采用**降级黑盒模式**：自写独立快照与断链探针，只读取远端公开运行面（git 状态、config、adb、Appium HTTP、主日志、当前 run events/status、Appium 面板可见输出），不依赖修复自述，不宣称独立 Testing 子代理验证。
- Development Agent: 上游 run71 修复/PR/部署节点（#616 已合并部署 `99e3e1f`；#617 docs-only）；本节点不修改其实现。
- Isolation note: Sub-agent isolation unavailable; strict black-box mode cannot be guaranteed in this session. 采用降级黑盒：探针仅驱动公开可观测面（`adb disconnect <serial>` 为 issue #615 明确授权动作；其余全部只读）；报告仅作需求对照，不作为行为证据。

## Resources And Preconditions
- Environment: 本机 macOS（darwin；CST），worktree `/Volumes/Data/orca/workspaces/UShareIPlay/run71-fix`（branch `run71-fix` @ `8f8d442`，基于 `99e3e1f`）；远端 `tony@192.168.8.103` = herdr machine `ushare-play-103`，仓库 `/home/tony/github.com/forchain/UShareIPlay`（main @ `99e3e1f`），日志 `/home/tony/github.com/forchain/logs`，当前 run `artifacts/20261222-002012-de498bfc/`。
- Accounts / permissions: `gh` 只读查询（PR #616/#617、issue #615）；远端仅 `herdr --machine ushare-play-103 pane list/read/run/process-info/wait-output`。
- Credentials / config: 无新增凭据。目标端点 `goldens-galaxy-note9.tail70818.ts.net:5555` 取自远端 `config.local.yaml:43`（`device.name`，唯一事实来源，ADR-0014）。
- External systems: GitHub（forchain/UShareIPlay）；远端 herdr 面板（`w1:pA` 仓库 shell 为唯一注入目标；`w1:p1` `./appium.sh` 仅只读）。
- Data access: 远端只读文件/git/adb devices/Appium HTTP/主日志/当前 run events；本地只写验收目录与报告。
- Safety limits: 唯一破坏性动作 = `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`（issue #610 决策 5a 授权）；全程永不裸 adb disconnect/kill-server/reconnect；`emulator-5554` 永不触碰（仅只读探活）；脚本 base64 上传 `/tmp/run71_accept_*`、输出 `/tmp/run71_accept_*.out`；禁止全量 artifacts/历史日志扫描；取 ≤ 少数当前 run 目录流式读取。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates
| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-BUILD | 被验构建 = 远端 `99e3e1f`（PR #616 已合并部署）；PR #617 = docs-only（2 files +193/−21），无产品代码改动 | 本地 `git log/diff/status`、`gh pr view 616/617`、远端快照 HEAD/branch/appium.sh sha16 | `evidence/local-build-pr.txt`、`evidence/precheck-snapshot.txt` | pending |
| AC-T61-CONFIG | #615 §6.1：远端 `config.local.yaml` 的 `device.name`（与 config.yaml 深合并后生效值）== `goldens-galaxy-note9.tail70818.ts.net:5555` | 远端 `config.local.yaml:41-43`、`config.yaml` 合并值 | `evidence/precheck-snapshot.txt` | pending |
| AC-T61-ADB | #615 §6.1：`adb devices -l` 恰好一条手机 transport 且等于配置值；`emulator-5554` 在位且探活 rc=0 | 远端 `adb devices -l`、两设备 `get-state` + `shell echo ok` | 同上 | pending |
| AC-T61-GIT | #615 §6.1：远端 `git status --short` 不再有 ` M appium.sh`；遗留物 `?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 保持原样 | 远端 `git status --short`、文件 stat/sha256 | 同上 | pending |
| AC-T61-RUNTIME | 远端运行 `99e3e1f` 版 appium.sh（sha16 `7def062c5811fcd8`）；appium.sh 主脚本 + 看门狗子 shell + node 进程在跑；Appium `/status` HTTP 200 ready | `ps` 进程树、`sha256sum appium.sh`、`curl /status` | 同上 | pending |
| AC-T62-PRE | 断链前基线完整：adb 双设备、`status.json`（InChatReady + 双锚点 + ui_lock unlocked + queue_size 0 + party_id 一致 + timers_running）、主日志行数/levels/mtime、events 总数、`driver.reinit.*`/`recovery.*`/`driver.request_timeout` 计数 = 0、Appium 面板仅常规输出、PID 记录 | 基线快照 + Appium 面板 `pane read` | `evidence/precheck-snapshot.txt`、`evidence/precheck-appium-pane.txt` | pending |
| AC-T62-TRANSPORT | **核心**：T0 执行 `adb disconnect <serial>` 后，看门狗自动修复：`adb devices -l` 恢复两条 transport 且手机行=`<serial> device`、`get-state=device`、`shell echo ok` rc=0；**T1−T0 ≤ 120s**；Appium 面板 stdout 出现 `[adb-watchdog] repair start` / `repair ok`（稳态原为 0）；无裸 adb/no kill-server/no reconnect | 断链场景脚本输出（T0/T1/状态变化/探活）、Appium 面板读取、主日志/events 对照 | `evidence/t0-disconnect-scenario.txt`、`evidence/appium-pane-watchdog.txt` | pending |
| AC-T62-EMU | **核心**：全过程 `emulator-5554` 始终在位且探活 rc=0（`EMU_MISSING=0`、`EMU_PROBE_FAIL=0`），未被看门狗误伤 | 场景脚本每轮记录 + 起止探活 | `evidence/t0-disconnect-scenario.txt` | pending |
| AC-T62-SERVICE | **核心**：服务侧自动恢复：出现 `driver.reinit.ok`（或 `recovery.reinitialized`）事件；`state.ready` 恢复持续推进；`status.json` 回到 `InChatReady` + 双锚点 + `ui_lock=unlocked` + `queue_size=0`；记录 T2（首个恢复成功事件时刻）并区分 T2−T1 / T2−T0；无人工/机器人命令投递 | 恢复后 events 稀有事件时间戳、`state.ready` 计数/gap、`status.json`、主日志统计 | `evidence/post-snap1-recovery.txt`、`evidence/post-snap2-plus1m.txt` 等 | pending |
| AC-T62-POST | 恢复后 ≥2 次只读快照（间隔 ≥1 分钟）+ ≥1 次 ≥5 分钟连续性快照：主日志/events 持续推进、恢复后无新 E/TB、无新 `recovery.failed`、看门狗回到稳态零输出 | 若干快照 delta 对比 | `evidence/post-snap*.txt` | pending |
| AC-SMOKE | 基础功能冒烟：服务健康（PID 不变）、Appium 200/ready、adb 双设备、`InChatReady` + 双锚点、`ui_lock`/`chat_backfill` 锁平衡、`queue_size=0`、聊天/播放在线链路（`Playback started`/`message.dispatch.screen`/`command.result`/Timer）未受影响 | 快照主日志 markers、events counts、status.json | 快照 evidence | pending |
| AC-DEFER | 遗留 DEFER 复核：AC-LIVE、AC-CONTENTION（criteria 见 testing-checklist）、AC-PROD、AC-P1-PROD、AC-P2-PROD、D4/M1/W2（区分传输层 vs 会话层）、M2/M3/W1、P2-A~F、O1~O8、run70 观察项 | 快照 markers/events/时间点；未触发写「未触发 / 未验证」 | 快照 evidence + 报告 | pending |
| AC-DELIVER | 交付完整：验收目录 4 制品 + evidence、`docs/patrol/run71-adb-recovery-report.md`、`docs/patrol/run71-accept-report.md`；产品代码/测试零改动（`git status` 仅新增验收文件）；未合并/未部署/未提交；worker_done 含 GO/NO-GO | 本地 `git status --short` + 文件清单 | `evidence/local-status.txt` | pending |
| AC-VERDICT | 判定：所有必过项（AC-T62-TRANSPORT / AC-T62-EMU / AC-T62-SERVICE / AC-T62-POST 等）通过 → PASS；若 T1−T0 >120s 或看门狗未在 ≤120s 修复 → **FAIL + NO-GO**（不是 DEFER） | 全部证据汇总 | `docs/patrol/run71-accept-report.md` | pending |

## Failure Classification
按 skill `references/failures-and-remediation.md` 分类：T1−T0 >120s / 看门狗未修复 → 验收 FAIL（NO-GO，修复节点接手）；服务不可恢复 → 立即用静默前缀 `/` 通过 `.agent/commands/*.cmd` 投递恢复类命令并如实记录，判 FAIL（NO-GO）；历史/未触发遗留项 → deferred（不判 FAIL，也不得写已修复）；本轮仅授权单一 `adb disconnect`，不重试第二次、不调参重测冒充首次结果。

## Review
- Reviewed by User: 编排者任务书（run71 验收节点任务书）预先授权验收契约内容、判定标准与唯一破坏性动作 `adb disconnect <serial>`（issue #610 决策 5a）；本节点按任务书执行，不额外等待人工批准。
- Approved version/date: v1.0 · 2026-12-22 (CST)
- Change history: v1.0 初版（run71 验收）。
