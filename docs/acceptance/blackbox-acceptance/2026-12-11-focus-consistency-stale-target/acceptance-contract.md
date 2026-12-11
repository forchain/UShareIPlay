# 黑盒验收合同 —— 全量重扫后的自洽对账不再拿过期快照当基准

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-focus-consistency-stale-target
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-focus-consistency-stale-target/
- mode: existing implementation（候选构建 = 分支 `fix/focus-consistency-stale-target` @ `f2b551e`）
- contract_status: approved（用户已在例行巡检指令中预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-11
- candidate_commit: f2b551e
- candidate_branch: fix/focus-consistency-stale-target
- target_branch: main
- source_contract: acceptance-contract.md
- precondition_report: [precondition-report.md](precondition-report.md)
- governed_rules:
  - precondition_check_gate
  - document_approval_gate
  - blackbox_boundary
  - exception_force_majeure_policy
  - agent_isolation_and_lifecycle

## Goal

- User-visible outcome: 机器人在真实房间里做全量座位重扫时，不再反复打出「重扫不自洽」告警，也不再因此挂着一次多余的补扫。
- Why this matters: 例行巡检第 4 条查近 24h 日志，当前实例唯一持续复现的 warning 就是 `verify_focus_consistency` 的「重扫不自洽」——4 小时里 6 次，每次都把账重新挂回去、预约一次约 50 秒的全量重扫，形成自我强化的重扫回路。日志里的告警按 AGENTS.md 的日志铁律意味着真问题，它在持续刷。
- Required completion date/context: 2026-12-11 例行巡检，合并并部署到 `ushare-play-103`。

## 背景（用户可见的证据）

被测缺陷在候选构建部署**之前**的旧构建上持续发生（远端服务日志 `UShareIPlay_2026-12-11_15-50-22.log`，即旧构建被停掉时轮转出来的最后一段，2026-12-11 12:32:06~15:50:22）：

```
12-11 13:23:35 [W]verify_focus_consistency:564 - Rescan is not self-consistent: 4 seats occupied but focus count is 5 (occupied: [9, 10, 11, 12]); ledger reopened, will re-scan after 10.0s
12-11 13:23:36 [I]collapse:318 - Collapsed seat panel
12-11 13:23:36 [D]acquire:101 - [ui_lock] released: seat_expansion
12-11 13:23:36 [I]focus_count:121 - Focus count updated: 5 -> 4
```

同一窗口内 8 次全量重扫，6 次报「重扫不自洽」（75%）。6 次全部在**收起面板、UI 锁释放**那一刻（+0~1 秒）自愈 —— 界面上的「N人专注中」随即刷新成与在座数完全相等的值。同一批日志的 14 个座位布局快照里，11 个的「专注人数」与实际在座数差恰好 ±1：计数器滞后，不是一次性误读。

> 缺陷**可复现但需场景**：它只在「全量重扫期间专注人数发生变化」时触发。活房间里这种重扫每几十分钟就有一次；房间安静时不会自然出现，因此本轮验收用公开命令面制造一次座位人数变化来保证判别力（见 TEST-003 的 setup）。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB`（`./run.sh`）运行，Appium 在面板 `w1:p1`（`./appium.sh`）。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开服务日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（及同目录轮转文件）。
  2. **herdr 面板输出**：`herdr --machine ushare-play-103 pane read w1:pB --lines N`。
  3. **进程观测**：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
  4. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`（静默前缀用 `/`）。
  5. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/status`、`/sessions`、`/source`（`/source` 是房间 UI 的可访问性树快照，属于公开只读面）。
  6. **远端 git 状态**：`git -C /home/tony/github.com/forchain/UShareIPlay --no-pager log --oneline -1`、`git branch --show-current`、`git status --short`。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记。

## Scope

- In scope: 全量重扫结束后的自洽对账（用哪个人数当基准、什么时候判）。
- Out of scope: 座位扫描本身、座位点击语义、麦位读写、房间其它功能。
- Non-goals: 不修 24h 内其它历史告警签名（`input_box_entry`、`room_name_in_dialog`、`Failed to set notice` 等在当前实例已归零或仅剩单次 `[E]`，属另案）。

## Roles

- User: 例行巡检指令的发出者，拥有验收批准、合并与部署的最终决定权（已在指令中预授权）。
- Acceptance Coordinator: 本会话（写修复、编合同与清单、部署候选构建、下判决）。
- Development Agent: 本会话（写修复，`f2b551e`）。
- Testing Agent: 独立 verifier 子 Agent（strict black-box，只读合同 / 清单 / 前置报告三份已批准产物）。

## Resources And Preconditions

- Environment: 远端机 `ushare-play-103`（192.168.8.103），Linux 桌面 + Appium 2.13.1 + 真机 `goldens-galaxy-note9.tail70818.ts.net:5555`（`cn.soulapp.android`）。
- Accounts / permissions: Soul 房间 `FM15321640`（机器人以房主身份 `Joyer` 在座 9 号；同房间还有 𝐎𝐫𝐢𝐨.！🍪 / Outlier / Macaron 在座 10/11/12）。
- Credentials / config: 无新增凭据；沿用远端仓库既有配置。
- External systems: Soul App（被测对象）、Appium（只读观测面）。
- Data access: 服务日志、面板输出、git 状态、Appium 只读 HTTP。
- Safety limits:
  - 只允许**静默**（`/` 前缀）命令投递；
  - 座位操作只允许作用在**机器人自己的 9 号座位**（先下后上，房间最终状态与初始一致）；
  - 不改房间设置；不停 Appium；不重启 Appium；不改远端仓库内容（只读 git 状态）；
  - 不使用第二个 Appium session，不做任何外部工具发起的 UI 变更。
- Precheck Status: passed
- Precondition Check Report: [precondition-report.md](precondition-report.md)

## Acceptance Gates

| ID | Capability | Required Evidence | Human-Visible Proof | Status |
| --- | --- | --- | --- | --- |
| AC-001 | **被测构建就是候选提交**：远端跑的是 `f2b551e`（分支 `fix/focus-consistency-stale-target`），工作区除机器专属改动外干净 | 远端 git 的 HEAD / 分支 / `status --short` 三项逐字相符 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1 && git branch --show-current && git status --short` | pending |
| AC-002 | **核心：「重扫不自洽」告警不再出现**：观察窗口内 `verify_focus_consistency` 的「not self-consistent」告警计数为 **0** | 窗口起止时间、窗口内该签名的完整计数（含 grep 命令与输出）、窗口内 `[E]` 计数 | `grep -c "not self-consistent" ~/github.com/forchain/logs/UShareIPlay.log` | pending |
| AC-003 | **判别力：窗口内确实发生了全量重扫**（否则 AC-002 无判别力，只能判 inconclusive） | 窗口内全量重扫的条数与时刻（3 排座位布局日志行） | `grep -n "expand_rescan_and_collapse" ~/github.com/forchain/logs/UShareIPlay.log` | pending |
| AC-004 | **基本功能没坏**：服务进程在窗口内不退出/不重启；静默命令可执行并有真实答复；窗口内无新增 `[E]`；座位快照照常输出 | 进程观测、命令回执日志行、`[E]` 计数、布局日志条数 | `herdr --machine ushare-play-103 pane process-info --pane w1:pB`；`grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log` | pending |

### 判别力说明（验收时必须逐条核）

- **旧构建基线**：同一台机器、同一个面板、同一段时间里，旧构建 8 次全量重扫有 6 次误报（75%）。候选构建在同类流量下的期望是 0 次。
- **旧构建的告警位置签名**：旧构建的「重扫不自洽」告警出现在**该次重扫的 `Collapsed seat panel` 之前**（对账发生在面板还开着的时候）；候选构建把对账放在收起面板之后，因此**若仍出现告警，它必须出现在对应的 `Collapsed seat panel` 之后**。验收时逐条核对告警与收起行的时间/行序。
- **AC-003 是 AC-002 的硬前置**：窗口内若一次全量重扫都没有发生，则「0 次告警」没有判别力，AC-002 判 `inconclusive`，本轮按用户指令转冒烟测试路径并如实记录。
- **真实不一致仍应告警**：若窗口内出现告警，必须逐条核对当时界面上的专注人数与在座数是否真的持续对不上；对不上就是真实缺陷（不在本轮范围），对得上就是回归。

## 人工复核路径（每条证据都能由人自己复现）

- 服务日志：`tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`。
- 告警计数：`grep -c "not self-consistent" ~/github.com/forchain/logs/UShareIPlay.log`。
- 重扫计数：`grep -c "expand_rescan_and_collapse" ~/github.com/forchain/logs/UShareIPlay.log`。
- 错误计数：`grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log`。
- 面板输出：`herdr --machine ushare-play-103 pane read w1:pB --lines 200`。
- 服务进程：`herdr --machine ushare-play-103 pane process-info --pane w1:pB`。
- 投递口（静默）：`printf '/seat 4 9\n' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_seat_off.cmd`。
- 被测构建：`git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1 && git branch --show-current && git status --short`。
- 房间 UI 快照（`tvStudyRoomDesc` / `userRoot`）：`curl -s http://192.168.8.103:4723/session/<sid>/source`（返回值是 JSON 信封，XML 在 `value` 字段里）。

## Failure Classification

按 [`references/failures-and-remediation.md`](https://github.com/forchain/UShareIPlay) 的分类表处理：任一必需项 `failed` / `blocked` → 本轮不通过，回到开发（不合并、不部署）。

## 残留风险（写在合同里，验收时逐条核）

1. **验收窗口内可能没有自然发生的全量重扫**（房间安静）。AC-003 记录窗口内实际重扫次数；为 0 时 AC-002 判 inconclusive，按用户授权转冒烟测试路径。
2. **座位操作会改变真实房间的现场**：本轮只用机器人自己的 9 号座位（下→上），房间最终人数与座位分布回到初始状态；中途有几秒机器人不在麦位。真人用户不受影响（不邀请、不踢人）。
3. **修复让判据变严**：只有当「界面当下的人数」与「刚读出的在座数」确实对不上时才判不自洽。读不到界面人数时退回扫描前那份（读数不全就不判矛盾的老规矩不变），不静默跳过对账。
4. **本轮只动对账基准与判定时机**：扫描本身、座位点击语义、麦位读写一行没改，那部分由既有离线测试覆盖（本轮全量 3189 passed）。
5. 远端仓库有一处**机器专属的未提交改动**（`appium.sh`，指向 `goldens-galaxy-note9.tail70818.ts.net:5555`）。它不属于本轮改动，不并入共享仓库，验收时确认它仍在即可。

## Review

- Reviewed by User: 预授权（例行巡检指令第 5 条：验收 → 自动合并 → 部署）。
- Approved version/date: approved 2026-12-11。
- Change history: v1（2026-12-11 初版，候选构建 `f2b551e`）。
