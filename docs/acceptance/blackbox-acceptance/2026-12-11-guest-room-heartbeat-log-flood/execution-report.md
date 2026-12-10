# Execution Report —— 别人房间里的心跳不再刷屏

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-guest-room-heartbeat-log-flood
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-guest-room-heartbeat-log-flood/
- source_contract: acceptance-contract.md
- governed_by_contract_version: approved 2026-12-11（用户例行巡检指令预授权：验收 → squash 合并 → 部署）

## Run Summary

- Run status: **accepted**
- Started at: 2026-12-11 05:41:15 +08:00（TEST-001）
- Ended at: 2026-12-11 06:16:02 +08:00（最后一次采样）
- Timezone: CST (+0800)
- Command/interface: 远端一切命令经 herdr 面板（`w1:pB` 服务 / `w1:p5` 诊断）+ Appium 只读 HTTP + 命令投递口
- Environment/account scope: 远端机 `ushare-play-103`（192.168.8.103），房间 `FM16319751`（他人房间 / 客房模式），账号 `Joyer`（房主，即手动操作者）
- Safety limits: 只允许**静默**（`/` 前缀）命令投递；不改房间设置；不停 Appium；不重启/中断服务；不改远端仓库
- Isolation mode: **strict black-box** —— Testing Agent 只读合同、清单、前置报告三份已批准产物，未读 `src/` / `tests/` / diff / PR 讨论
- Agent allocation and closure: Development = 本会话（写修复）；Testing = 独立 verifier 子 Agent（`blackbox-acceptance-gate` 清单驱动），验收结束后随会话关闭，无遗留 agent

## Evidence Matrix

| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-004 | TEST-001 | 被测构建 == 候选提交 `c041dfa` | **passed** | §1 |
| AC-001 | TEST-002 | 别人房间里的心跳不再刷屏 | **passed** | §2 |
| AC-002 | TEST-003 | 窗口结束时机器人确实在别人房间 | **passed** | §3 |
| AC-003 | TEST-004 | 基本功能没坏 | **passed**（附 1 条已记录的 `[E]` 偏差） | §4 |

## Evidence Sections

### AC-004 / TEST-001 —— 被测构建就是候选提交

- Purpose: 证明远端跑的就是要合并的那份代码。
- Result: **passed**
- Execution timestamp: 2026-12-11 05:41:15 CST
- External system/location: `git -C /home/tony/github.com/forchain/UShareIPlay`
- Manual verification path: `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1 && git branch --show-current && git status --short`
- Identifiers: HEAD `c041dfa3c36d5861b9181e5bcc6f613d2afb272e`；分支 `fix/guest-room-topic-log-flood`
- Observed fields: `git status --short` = ` M appium.sh`（**仅此一项** —— 机器专属的 `adb connect goldens-galaxy-note9.tail70818.ts.net:5555`，不并入共享仓库）
- Expected fields: HEAD = 候选提交；分支 = 候选分支；工作区除机器专属改动外干净
- Pass/fail basis: 三项逐字相符
- Residual risk: 无

### AC-001 / TEST-002 —— 别人房间里的心跳不再刷屏（核心）

- Purpose: 证明刷屏缺陷在真实远端被消除。
- Result: **passed**
- Execution timestamp: 2026-12-11 05:41:43 → 06:16:02 CST（观察窗口 **34 分钟**，12 次采样，远超清单要求的 8 分钟）
- External system/location: 远端服务日志 `/home/tony/github.com/forchain/logs/UShareIPlay.log`（候选构建）与 `UShareIPlay_2026-12-11_05-38-48.log`（旧构建对照）
- Manual verification path:
  - `grep -cE '_flush_row:863|guard:325' ~/github.com/forchain/logs/UShareIPlay.log` → **0**
  - `grep -cE '_flush_row:863|guard:325' ~/github.com/forchain/logs/UShareIPlay_2026-12-11_05-38-48.log` → **9306**
  - `tail -n 200 ~/github.com/forchain/logs/UShareIPlay.log`
- Identifiers: 刷屏消息文本 `Attempting to update topic to {text}` 与 `In guest room, skip topic UI update`
- Observed fields:

  | 采样 | 时刻 | 刷屏计数 | 日志行数 | `[E]` |
  |---|---|---|---|---|
  | 1 | 05:41:43 | 0 | 120 | 1 |
  | 2 | 05:43:47 | 0 | 121 | 1 |
  | 3 | 05:45:50 | 0 | 121 | 1 |
  | 4 | 05:51:06 | 0 | 128 | 1 |
  | 5 | 05:53:16 | 0 | 129 | 1 |
  | 6 | 05:56:14 | 0 | 142 | 1 |
  | 7 | 06:04:57 | 0 | 196 | 2 |
  | 8 | 06:06:55 | 0 | 197 | 2 |
  | 9 | 06:08:53 | 0 | 197 | 2 |
  | 10 | 06:10:51 | 0 | 197 | 2 |
  | 11 | 06:12:49 | 0 | 198 | 2 |
  | 12 | 06:16:02 | 0 | 204 | 2 |

  日志行数 120 → 204 持续增长、服务面板活动持续到 06:15:21 —— 服务存活、心跳仍在跑。

- **判别力说明（本轮最关键的一步）**：刷屏的**前提是「话题草稿被排入队列」**，不是服务启动。
  旧构建 01:18:12 启动，首条刷屏在 **03:01:46** —— 启动后 1 小时 43 分它同样是 0。
  因此「窗口前半段计数为 0」单独看**没有判别力**。
  决定性证据是：触发器在窗口内**真实发生**了 ——

  ```
  177:12-11 06:00:57 [I]set_title:1318 - Skipping set_title in guest room
  178:12-11 06:00:58 [I]set_topic:970 - Switched to Soul app
  179:12-11 06:00:58 [I]set_topic:977 - Topic 舒缓治愈心灵的音乐 queued by system, will be updated soon
  180:12-11 06:00:58 [I]execute:386 - Playback started: mode=playlist, song=, requester=Timer
  ```

  与旧构建的触发三连（`03:01:30` set_title 跳过 + `03:01:31` set_topic 入队 + **15 秒后 03:01:46 开始刷屏**）完全同构。
  **同长度窗口直接对照**：旧构建触发后 14 分钟产生 **780** 条刷屏；候选构建触发后 15 分 04 秒（约 450 拍）产生 **0** 条。
- 对抗性检查（防止刷屏只是换了行号）：按**消息文本**统计 —— `flush_row` / `guard:` / `Attempting to update topic` / `In guest room, skip topic UI update` 在新日志中**全部为 0**（旧日志各 4653）。
- Expected fields: 新日志刷屏计数恒为 0；对照日志为 9306/9667（96.3%）
- Pass/fail basis: 12 次采样无一例外为 0，且触发器已在窗口内真实发生（判别力成立）
- Residual risk: 见「Final Decision → Residual risk」第 1 条（草稿保留行为未覆盖）

### AC-002 / TEST-003 —— 窗口结束时机器人确实在别人房间

- Purpose: 否则 AC-001 的结论无效（机器人若已离开，刷屏自然停止）。
- Result: **passed**
- Execution timestamp: 探针 #1 05:46:19；#2 06:00:48（答复 06:01:14）；#3 ~06:14:40（答复 06:14:49）；均在窗口内
- External system/location: 命令投递口 `~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_guest_probe{,2,3}.cmd` → 远端服务日志
- Manual verification path: `grep -n '他人房间' ~/github.com/forchain/logs/UShareIPlay.log`
- Identifiers: 机器人自己的答复「当前处于他人房间，仅支持点歌功能，群管理功能已禁用」
- Observed fields（3 次探针全部同形）:
  ```
  12-11 05:46:19 [I]send_screen_message:60 - Silent command suppressed screen message: Failed to change topic, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用
  12-11 06:01:14 [I]send_screen_message:60 - Silent command suppressed screen message: Failed to change topic, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用
  12-11 06:14:49 [I]send_screen_message:60 - Silent command suppressed screen message: Failed to change topic, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用
  ```
  旁证：Appium `/source` 中 `tvFollowOwner=关注`（关注别人 ⇒ 当前不是房主）。
- Expected fields: 静默前缀下答复写进日志而**不发到房间**（三条都是 `Silent command suppressed screen message`）
- Pass/fail basis: 三次探针全在窗口内，末次（06:14:49）早于窗口结束（06:16:02）
- Residual risk: 该答复来自**命令层 ACL**（本轮修复的上游），新旧构建行为一致 —— 正因如此它可作为独立于被测改动的判据

### AC-003 / TEST-004 —— 基本功能没坏（冒烟测试）

- Purpose: 缺陷修复没有连带破坏基本功能。
- Result: **passed**（附 1 条 `[E]` 字面偏差，已证明为既有缺陷）
- Execution timestamp: `/info` 投递 05:54:02 → 答复 05:54:03；Appium 采集 06:05:00；进程观测 05:53:27 与 06:05:00 两次
- External system/location: 远端服务面板 / 服务日志 / Appium 只读 HTTP / 进程表
- Manual verification path:
  - `printf '%s\n' '/info' > ~/github.com/forchain/UShareIPlay/.agent/commands/acceptance_info.cmd`
  - `curl -s http://192.168.8.103:4723/status`
  - `herdr --machine ushare-play-103 pane process-info --pane w1:pB`
- Identifiers: 命令行 `130:12-11 05:54:02 [I]_route_text:422 - agent_spool message added to queue: /info`
- Observed fields:
  - **真实答复**（非错误、非客房提示）：
    ```
    12-11 05:54:03 [I]send_screen_message:60 - Silent command suppressed screen message: 播放模式: 未知
    暂无活跃歌单
    5人: Chainer(1号), Joyer(11号), Macaron, Outlier, 𝐎𝐫𝐞𝐨.！🍪(10号)
    05:39, 14分钟
    定时器: 运行中，共 33 个
    花信 - 中村由利子 (なかむら ゆりこ) • … • 2023-08-04 @Joyer
    ```
  - Appium `/status` → `{"value":{"ready":true,…,"build":{"version":"2.13.1"}}}`；`/sessions` → 单会话 `b374377a-ab52-45d3-8a63-e3f35ab0e659`（`10.147.18.245:5555`，`cn.soulapp.android`）
  - `/source` 关键字段：`tvRoomId=FM16319751`、`tvFollowOwner=关注`、`tvOnlineCount=5人在线`、`tvChatRoomTitle=晚安旋律`、`tvMusicName=芭蕾舞女`、`tvStudyRoomTitle=好好睡觉，好好休息`
  - 服务进程：`bash ./run.sh` pid=571969 / `uv run ushareiplay` pid=571996 / `.venv/bin/ushareiplay` pid=571999（两次观测一致，未退出未重启）
- Expected fields: 命令被正常处理并给出真实答复；`/status` ready；房间可读；进程稳定；窗口内无新增 `[E]`
- Pass/fail basis: 实质判据全部满足；字面 `[E]` 计数偏差见下表
- Residual risk: 见「Exception Evidence」

## Exception Evidence

| Time | Gate/Test | Error | Classification | Remediation | Retry Result | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-11 05:40:30 | TEST-004 | `[E]wait_for_any_element:404 - wait_for_any_element: ['souler_name', 'user_name'] 超时未找到任何元素` | **既有缺陷**（启动期 UI 竞态，非本次改动） | 不修（与本轮无关） | 历史各版本日志同一签名均出现过（11/1/2 次等） | 记录在案，不阻断 |
| 2026-12-11 06:01:12 | TEST-004 | `[E]_restore_mic:313 - Failed to restore microphone after playback: Microphone button not found` | **既有缺陷**（他人房间内播放后恢复麦克风失败） | 不修（与本轮无关）：旧构建在完全对应的时刻有**同签名**错误 `12-11 03:01:45 [E]_restore_mic:313 …` | 两次触发相隔 2h59m，两次都是「播放后 14 秒」出现 | 记录在案，列入遗留，不阻断 |
| 2026-12-11 05:46 | TEST-002 | 采样命令选项笔误（`-cegi`） | 取证操作失误 | 当场重采，作废坏样本 | 重采通过（05:51:06 计数 0） | 无影响 |
| 2026-12-11 06:0x | TEST-002 | 面板输出偶发字符粘连 | 渲染问题 | 用独立命令复核磁盘真实状态 | 复核一致（`FLOOD=0`、`LINES=204`） | 无影响 |

## Chronology

| Time | Actor | Action | Linked Item | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| 05:37:41 | Coordinator | 投递静默探针 `/topic 验收探针`，验证「客房判定」判据可用 | 前置 RES-008 | 命中「他人房间」答复 | 服务日志 |
| 05:38:57 | Coordinator | SIGTERM 停掉旧构建（506852/506880/506883） | 部署 | 旧构建末拍仍是刷屏（05:38:48） | 面板 + 日志 |
| 05:39:19 | Coordinator | 面板 `w1:pB` 启动候选构建 `./run.sh` | 部署 | `Room verified at startup: FM16319751` | 面板 |
| 05:39:40+ | Coordinator | 旧/新构建对照计数：旧 9306/9667，新 0 | RES-004/005 | 对照成立 | 日志 |
| 05:41:15 | Testing Agent | TEST-001 被测构建核对 | TEST-001 | passed | 远端 git |
| 05:41:43–06:16:02 | Testing Agent | 12 次采样观察窗口 | TEST-002 | 全 0 | 日志 |
| 05:46:19 / 06:01:14 / 06:14:49 | Testing Agent | 3 次静默客房探针 | TEST-003 | 三次全中 | 服务日志 |
| 05:54:03 | Testing Agent | `/info` 冒烟 | TEST-004 | 真实答复 | 服务日志 |
| 06:00:58 | 远端 Timer（自然发生） | **触发刷屏的前提**：话题草稿排入队列 | TEST-002 判别力 | 触发成立 | 服务日志 |
| 06:04:57–06:16:02 | Testing Agent | 触发后连续采样（≈450 拍） | TEST-002 | 全 0 | 日志 |

## Final Decision

- Accepted: **TEST-001 / TEST-002 / TEST-003 / TEST-004** —— 四项必需检查全部通过，证据可由合同给出的路径人工独立复现。
- Failed: 无
- Blocked/reopened: 无（TEST-002 的「触发前」样本单独看无判别力，但触发器已在窗口内真实发生，同一窗口的对照（旧构建 780 条 vs 候选 0 条）成立）
- Skipped force majeure: 无
- Open development demands:
  1. **`_restore_mic:313` 播放后恢复麦克风失败** —— 新旧构建同签名复现（03:01:45 / 06:01:12），属既有缺陷，建议单独开 issue。
  2. **`get_playlist_info:543` play_mode_key drift**（12 次/24h，末次 06:00:33 自愈为 random）—— 既有低频问题，本轮不改。
  3. **`_do_refresh_online_users:155` 在线人数背离**（24h 内 1 次，重试即恢复）—— 既有低频问题，本轮不改。
- Residual risk:
  1. **「草稿保留、等回到自家房间再写」这一半行为未被黑盒覆盖** —— 验收窗口内机器人始终在别人房间，无法在不改动房间设置的前提下验证回到自家房间后的写入。该行为由离线契约测试覆盖（`tests/test_room_profile_topic.py` 既有客房契约：草稿不清、预算不烧、公屏不播报、零点击）。
  2. 旧构建日志的刷屏**首条**出现在启动后 1h43m，说明触发器（Timer 歌单流程）的节奏本身不稳定；本轮的判别力依赖「触发器恰好在窗口内发生」。下次若要复现这条验收，需按同样方式先确认触发器已发生。
  3. `appium.sh` 仍是远端未提交的机器专属改动，全程未触碰，不并入共享仓库。
- User follow-up required: 无（用户在例行巡检指令中已预授权：验收通过 → squash 合并 → 部署 → 清理 worktree → 关闭巡检 agent）
