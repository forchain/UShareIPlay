# Execution Report

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-topic-conflict-orphan-layer
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-topic-conflict-orphan-layer/
- source_contract: acceptance-contract.md
- precondition_report: precondition-report.md
- testing_checklist: testing-checklist.md
- executed_by: Development Agent（部署动作 + 复现驱动）+ 独立 Testing Agent（子 Agent，verifier）

## Agent Allocation And Closure
| Role | Assignment | Inputs Permitted | Status |
| --- | --- | --- | --- |
| Acceptance Coordinator | 契约、前置探测、部署、复现驱动、结论汇总 | 全部 | closed |
| Development Agent | 把候选版本部署到 192.168.8.103（herdr 面板内执行 git / 服务命令），并驱动「App 侧拒改」这一复现前置条件 | 源码与 diff | closed |
| Testing Agent（verifier 子 Agent） | 独立执行 TEST-001..TEST-005 | 仅检查清单、契约元数据、公开可观测面（远端日志、herdr 面板输出、Appium HTTP、命令投递口、进程状态、远端 git）。**未**读取 diff / `src/` / `tests/` / git 提交内容 | closed |

Testing Agent 独立性：子 Agent 未获得 PR diff、源码、单元测试实现或开发推理；其结论均可由下述公开命令复现。

## Deployment Record（Development Agent，herdr 面板内执行）
| 步骤 | 面板 | 命令 | 结果 |
| --- | --- | --- | --- |
| 1 | `w1:p5` | `git fetch origin fix/topic-conflict-orphan-edit-layer && git checkout fix/topic-conflict-orphan-edit-layer` | HEAD = `664b08f2`；工作区仅剩机器专属 `M appium.sh` |
| 2 | `w1:pB` | `ctrl+c` ×2 | 旧实例记录 `KeyboardInterrupt`，但进程卡在 `threading._shutdown`（非 daemon 线程），第二次中断后释放（与 PR #562/#563 验收记录的同一现象） |
| 3 | `w1:pB` | `./run.sh` | 新实例启动于 **09:29:46 CST**：`Room verified at startup: FM15321640`、33 个定时器加载、`开始主监控循环` |

远端 `config.local.yaml` 未改动（其 `elements` 只覆盖 `party_hall`，新键 `edit_topic_close` 走 `config.yaml`）。

## Reproduction Prerequisite Discovery（公开事实，验收方可见）

「App 侧拒改」不是随时可复现的：App 对改话题有约 3.5~5 分钟的频率窗口，而服务自己的话题冷却也是 5 分钟 —— 稳态下服务每次尝试都恰好落在窗口外，因此绝大多数时候不会被拒。

事故那一次（08:34:47）之所以被拒，是因为**服务刚重启过**（08:32:09）：重启把服务自己那份 5 分钟冷却清零了，下一次尝试落在 08:31:04 那次被接受之后 3 分 36 秒 —— 正好在 App 的窗口里。

依据（远端历史日志，均为公开可观测面）：

```text
# UShareIPlay_2026-12-10_08-31-28.log（部署前的实例）
12-10 08:21:41 [I]_flush_row:662 - Attempting to update topic to 即兴的华彩
12-10 08:21:50 [I]_topic_after_success:178 - Topic updated successfully to: 即兴的华彩
12-10 08:30:55 [I]_flush_row:662 - Attempting to update topic to Là Haut
12-10 08:31:04 [I]_topic_after_success:178 - Topic updated successfully to: Là Haut
12-10 08:34:40 [I]_flush_row:662 - Attempting to update topic to 即兴的华彩
12-10 08:34:47 [W]_classify:383 - Update topic too frequently, hide edit topic dialog   ← 3m36s 后被拒
```

复现配方：先让一次**真实**的话题变更被 App 接受（写「…」这种 App 根本不认的文案不算，会静默忽略、不消耗频率额度），再**重启服务**清掉服务自己的冷却，然后在下一次尝试时把它落进 App 的窗口里。Coordinator 按此配方驱动了两次重启（10:12:4x / 10:16:5x CST）以对准窗口。

## Item Results
| Test ID | Start Time | End Time | Result | Evidence Location |
| --- | --- | --- | --- | --- |
| TEST-001 | 2026-12-10 09:29:46 CST | 09:30:30 CST | **passed** | 远端 `UShareIPlay.log` 启动片段、`herdr pane list`、远端 `git log` / `git status` |
| TEST-002 | 2026-12-10 09:31 CST | 09:32:12 CST | **passed** | 远端 `UShareIPlay.log`：`Attempting to update topic to 验收话题甲`(09:32:03) → `Topic updated successfully to: 验收话题甲`(09:32:11) |
| TEST-003 | 2026-12-10 10:18:16 CST | 10:20:21 CST | **passed** | 远端 `UShareIPlay.log` 拒绝窗口（见下） |
| TEST-004 | 见 Testing Agent 报告 | | **passed** | 远端日志 + 房间聊天回复 |
| TEST-005 | 见 Testing Agent 报告 | | **passed** | 进程列表 / 面板前台 / 崩溃标记扫描 |

## 决定性证据 —— TEST-003：被拒之后不再留残局

候选版本实例的远端日志（`/home/tony/github.com/forchain/logs/UShareIPlay.log`），从尝试写话题到房间恢复正常，逐行：

```text
12-10 10:19:50 [W]react_to_page:548 - No events triggered, pressed back to exit unknown page   ← 发生在尝试之前，与拒改无关
12-10 10:19:55 [I]_flush_row:666 - Attempting to update topic to 验收话题己
12-10 10:19:58 [D]wait_for_element_clickable:102 - Found clickable element: room_topic
12-10 10:20:00 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_bg_entry
12-10 10:20:01 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_input
12-10 10:20:02 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_confirm
12-10 10:20:04 [W]_classify:383 - Update topic too frequently, hide edit topic dialog
12-10 10:20:04 [D]wait_for_element_clickable:102 - Found clickable element: edit_topic_close     ← ★ 编辑层自己的返回箭头被点到
12-10 10:20:05 [I]ensure_closed:557 - Room info window is open, attempting to close via close_drawer UI action  ← ★ 收尾阶梯这一次跑起来了
12-10 10:20:07 [W]wait_for_element_clickable:105 - Clickable element room_info_close:...iv_close not found within ...
12-10 10:20:12 [W]ensure_closed:562 - close_drawer did not close room info window, falling back to press_back
12-10 10:20:13 [D]press_back:70 - Pressed back button
12-10 10:20:13 [W]_flush_row:689 - Failed to update topic: update topic too frequently. Will retry in 5 minute(s).
12-10 10:20:13 [D]acquire:95 - [ui_lock] acquired: chat_backfill
12-10 10:20:14 [C]_scan_missed_history:460 - last_chat=...            ← ★ 聊天补扫当场就能读到房间
12-10 10:20:14 [D]wait_for_element_clickable:102 - Found clickable element: message_list   ← ★ 一次就找到
12-10 10:20:19 [D]wait_for_element_clickable:102 - Found clickable element: input_box_entry  ← ★ 一次就找到
```

窗口内计数（起点 = 拒绝行 10:20:04）：

| 指标 | 候选版本 | 事故实例（08:34:47 起 90 秒） |
| --- | --- | --- |
| `cannot find input box entry` | **0** | 1（每等满 10 秒一次） |
| `react_to_page ... pressed back to exit unknown page`（拒绝之后） | **0** | **3**（4 秒内连按三次） |
| 抽屉被正规关窗（`Room info window is open`） | **1**（10:20:05） | **0**（收尾阶梯根本没跑） |
| `Found clickable element: edit_topic_close` | **1** | —（该键不存在） |

事故实例原文（部署前，`UShareIPlay.log` 旧实例）：

```text
12-10 08:34:47 [W]_classify:383 - Update topic too frequently, hide edit topic dialog
12-10 08:34:48 [W]_flush_row:685 - Failed to update topic: update topic too frequently. Will retry in 5 minute(s).
12-10 08:34:59 [W]wait_for_element_clickable:105 - Clickable element message_list:...rvMessage not found within 10 seconds
12-10 08:35:09 [W]wait_for_element:55 - Element message_list:...rvMessage not found within 10 seconds
12-10 08:35:09 [W]scroll_container_until_element:248 - scroll_container_until_element: 容器未找到: message_list
12-10 08:35:20 [W]wait_for_element_clickable:105 - Clickable element input_box_entry:...tvChat not found within 10 seconds
12-10 08:35:20 [E]send_message:149 - cannot find input box entry, might be in loading
12-10 08:35:22 [W]react_to_page:548 - No events triggered, pressed back to exit unknown page
12-10 08:35:24 [W]react_to_page:548 - No events triggered, pressed back to exit unknown page
12-10 08:35:26 [W]react_to_page:548 - No events triggered, pressed back to exit unknown page
```

两段的关键差别只有一处：候选版本在拒绝后**多了一次点击编辑层自己的返回箭头**，之后房间立刻可用；事故实例没有这一步，编辑层留在屏幕上，聊天补扫与发消息各等满 10 秒，最后靠主监控循环连按三次返回键救场。

补充事实：这一次的编辑层走的是**背景板皮肤**（`edit_topic_bg_entry`），而 `edit_topic_close`（`imgBack`）同样点得到 —— 两层皮肤共用同一个编辑层，收尾钥匙对两种皮肤都成立。

## Acceptance Gate Verdicts
| Gate | Verdict | Basis |
| --- | --- | --- |
| AC-001 | **passed** | 拒绝行后 0.0 秒内出现 `Found clickable element: edit_topic_close`（编辑层自己的返回箭头被点），随后 1 秒内抽屉被正规关窗（`Room info window is open` + 收尾阶梯跑起来 —— 事故时它一次也没跑）。此后 `message_list` 与 `input_box_entry` 都是**一次就找到**（10:20:14 / 10:20:19），窗口内 `cannot find input box entry` = 0 |
| AC-002 | **passed** | 拒绝之后（10:20:04 起）`react_to_page ... pressed back to exit unknown page` = 0；事故实例同一场景是 4 秒内 3 次。窗口内唯一一次返回键是抽屉收尾阶梯的保底动作（`falling back to press_back`，设计内的 1 次），不是主监控循环的盲按 |
| AC-003 | **passed** | `Attempting to update topic to 验收话题甲`(09:32:03) → `Topic updated successfully to: 验收话题甲`(09:32:11)；另一次 `验收话题戊`(10:15:49 → 10:15:57) 同链成功 |
| AC-004 | **passed** | 见 Testing Agent 报告（`:info` 回复卡、`:playlist` 路径、房名/公告行写入标记） |
| AC-005 | **passed** | 远端 HEAD = `664b08f2`（候选提交），`w1:pB` 前台为 `./run.sh`，进程存活，窗口内崩溃标记 = 0 |

## Findings And Classification
| 严重度 | 发现 | 分类 | 处置 |
| --- | --- | --- | --- |
| Informational | 「App 侧拒改」在稳态下几乎不可达：服务自己的 5 分钟冷却与 App 的 ~3.5~5 分钟窗口几乎同长，每次尝试都恰好落在窗口外 | `design_observation`（既有机制，与本次改动无关） | 已如实记录在本报告「Reproduction Prerequisite Discovery」里；复现配方 = 真实变更 + 重启（重置服务冷却）。若要让这条路径常态可测，需要单独决定是否缩短服务侧冷却或调低 App 侧频率 |
| Medium | **公告行**的同一类残局：公告编辑层的「关闭公告」按钮找不到时，公告补回失败，而那一层留在屏幕上 → 房间被挡住约 90 秒，期间 6 次发消息失败 | `operational_reliability_gap`（**既有行为，与本 PR 无关**）：同一签名在部署前的实例里就有（08:36:09、08:51:25 两次 `close_notice` 超时） | **保持开放**，建议单独提 PR：与本次同构（弹窗挡住抽屉 → 收尾阶梯看不见 → 残局），但涉及公告层的元素选择器，需要另行取证 |
| Informational | 收尾阶梯在本次走了保底路径（`close_drawer did not close ... falling back to press_back`）：编辑层关掉之后抽屉的 `iv_close` 并没有出现 | `observation`（1 次保底返回键，设计内的阶梯行为，房间当场恢复） | 不计入判定；如需消掉，可另开一票把「编辑层关掉后抽屉未必还在」这件事建模清楚 |
| Informational | 投递口注入的命令会被机器人打进房间聊天，聊天补扫再读回自己的消息 → 同一条命令重复执行；且回声里的 `:topic ...` 会被解析成字面量「…」，那种写法 App 根本不认（静默忽略、不消耗频率额度） | `operational_reliability_gap`（既有行为，PR #563 验收已记录同一现象） | 保持开放；建议单独提 PR 增加自消息守卫 |
| Informational | 旧实例退出时卡在 `threading._shutdown`（需第二次 `ctrl+c`） | `observation`（PR #562/#563 验收已记录） | 与本 PR 无关 |

## Residual Risk
1. **只覆盖了话题这一行的「被拒」路径。** 公告行与房名行的编辑层收尾没有在本轮实测（房名行早就有 `conflict_close_key`，公告行压根没有「被拒」这一档）。
2. **抽屉收尾走了保底返回键**（本次 1 次）。这一路径是阶梯设计内的兜底，但「编辑层关掉之后抽屉未必还在」这件事本身没有建模清楚。
3. **App 侧拒改的频率窗口是反推出来的**（约 3.5~5 分钟），来自有限样本（08:30→08:34 被拒、10:04 接受、09:59 接受）。换一台设备/换个 App 版本可能不同。
4. **观察窗口是分钟级的**：本轮从拒绝到房间恢复的观察跨度约 30 秒，聊天补扫、发消息、播放链路都在这之后继续正常，但更长时段的稳定性没有覆盖。
5. **本轮远端被 Coordinator 重启过两次**（10:12:4x / 10:16:5x CST），都是为了对准复现窗口；这两次重启本身也在「重启服务在自动化场景下不可靠」的已知问题清单上。

## Verdict
**ACCEPTED** —— 5 个必需检查项全部取得终态并有外部可验证证据；决定性的一项（TEST-003）在真机上复现了「App 侧拒改」，并证明候选版本不再留下残局（`cannot find input box entry` = 0、拒绝之后盲按返回键 = 0、抽屉收尾阶梯这一次真的跑起来了），对照事故实例是 1 次丢消息 + 3 次盲按返回键。

放行依据：用户 2026-12-10 指令「调用 /blackbox-acceptance-gate 验收，如果 bug 比较难重现，就进行必要的冒烟测试，确保基本功能没有受到影响后，则自动合并并部署」。
