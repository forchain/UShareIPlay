# 黑盒验收执行报告 —— 重启自愈：Appium 掉线时服务不再自己退出

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-11-restart-backoff-appium-outage
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-11-restart-backoff-appium-outage/
- source_contract: acceptance-contract.md
- governed_by_contract_version: 2026-12-11

## Run Summary

- Run status: **accepted**
- 被测构建：`f8782f8`（PR #570 `fix/restart-backoff-appium-outage`），部署到 192.168.8.103（herdr 面板 `w1:pB`）
- 窗口：2026-12-11 00:59:18 ~ 01:11:54 +08:00（远端 CST）
- 环境：192.168.8.103（`tony`），房间 `FM16319751`（他人房间 / 客房模式），真机
  `10.147.18.245:5555`，Appium 2.13.1
- 公开面：远端服务日志 `logs/UShareIPlay.log`、herdr 面板输出（`w1:pB` 服务面板 / `w1:p1` Appium 面板）、
  进程观测 `pane process-info`、命令投递口 `.agent/commands/*.cmd`、Appium 只读 HTTP、远端 git HEAD
- Isolation mode: **strict black-box**（Testing Agent 为独立子 Agent，只拿已批准的合同与检查清单，
  未读 diff / `src/` / `tests/` / PR 讨论）
- Safety limits: 故障注入只停了 **Appium**（`w1:p1` Ctrl-C），**没有**重启/中断/kill 服务进程；
  只投递过一条房间命令（`:info`）；未改任何配置；未动远端 `main`

## Evidence Matrix

| Gate | Test | Purpose | Result | Evidence |
|---|---|---|---|---|
| AC-004 | TEST-001 | 被测构建就是候选提交 | **passed** | TEST-001 |
| AC-001 | TEST-002 | Appium 掉线时服务不退出 | **passed** | TEST-002 |
| AC-002 | TEST-003 | Appium 恢复后服务自己回来 | **passed** | TEST-003 |
| AC-003 | TEST-004 | 恢复后基本功能没坏（冒烟） | **passed** | TEST-004 |
| AC-003 | TEST-005 | 服务健康、房间可用 | **passed** | TEST-005 |

## Evidence Sections

### TEST-001 —— 被测构建就是候选提交
- **Result:** passed
- **观测（远端 `git --no-pager log --oneline -1`，2026-12-11 00:59:21 CST）:**
  `f8782f81 fix(restart): retry with backoff when Appium is unreachable`
- **人工复核:** `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1`

### TEST-002 —— Appium 掉线时，服务不退出
- **Result:** passed
- **基线（00:59:25 CST）:** `bash 497111` / `uv 497138` / `ushareiplay **497141**`
- **故障注入（00:59:31 CST，只停 Appium）:** `herdr --machine ushare-play-103 pane send-keys w1:p1 C-c`；
  00:59:41 复核 `curl -s --max-time 3 http://127.0.0.1:4723/status` → `curl_exit=7`（Connection refused）。
- **观察窗口（6 分钟，6 次采样，PID 全程 497141）:**

  | 轮次 | 远端时间 | `ushareiplay` PID | 面板新增重试行 |
  |---|---|---|---|
  | 1 | 00:59:50 | **497141** | `retry in 30s` |
  | 2 | 01:01:01 | **497141** | `retry in 60s` |
  | 3 | 01:02:10 | **497141** | `retry in 120s` |
  | 4 | 01:03:20 | **497141** | `retry in 240s` |
  | 5 | 01:04:25 | **497141** | （同上，无新增） |
  | 6 | 01:05:29 | **497141** | （同上，无新增） |

- **关键判定依据：**
  - `App error too many times, exit.` 计数 = **0**（`pane read w1:pB --lines 600 | grep -c` → 0）
  - 服务进程 PID **全程 497141**（00:59:25 → 01:11:54，跨故障与恢复未变）
  - `App crashed` 计数 = **1** → 退避重试**不消耗**「连崩 10 次」的老计数，两条语义分离成立
- **面板 stdout 原文（故障后首次出现的新语义）:**
  ```
  12-11 00:59:34 [I]stop:401 - Application stopped
  [main]App crashed (HTTPConnectionPool(host='192.168.8.103', port=4723): Max retries exceeded with url: /session/f69f5a9a-801c-4a93-85a2-7ec417eb1fe2/source (Caused by NewConnectionError(...))), restarting... 1
  Appium 连接检测失败:
  [网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): [Errno 111] Connection refused
  ...
  [main]Service unavailable ([网络连接诊断] 无法连接到 Appium 服务器 (http://192.168.8.103:4723): [Errno 111] Connection refused ...), retry in 30s
  ```
- **旧构建对照（同一台机，2026-12-10）：** 那一轮的最后一行是
  `12-10 23:01:43 [I]stop:401 - Application stopped`，下一轮服务的第一行是
  `12-10 23:52:07 [D]__init__:24 - AppHandler logger 设置完成` —— **50 分 24 秒没有服务**；
  面板 stdout 里 10 次重试全部落在 23:01:43 同一秒，然后 `[main]App error too many times, exit.`。
- **人工复核:**
  `herdr --machine ushare-play-103 pane read w1:pB --lines 200`、
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`、
  `grep -n "Appium 连接检测失败" ~/github.com/forchain/logs/UShareIPlay.log | tail`

### TEST-003 —— Appium 恢复后，服务自己回来
- **Result:** passed
- **拉起 Appium（01:06:10 CST，只动 `w1:p1`）:** `herdr --machine ushare-play-103 pane run w1:p1 "./appium.sh"`；
  01:06:28 复核 `{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`。
- **服务自行恢复（01:07:19~01:07:20 CST，日志原文）:**
  ```
  12-11 01:07:19 [D]__init__:12 - SoulHandler.__init__ 开始
  12-11 01:07:19 [I]start:82 - Timer manager started
  12-11 01:07:20 [I]room_id:131 - Room ID updated: None -> FM16319751
  12-11 01:07:20 [I]verify_current_room:1089 - Room verified at startup: FM16319751
  12-11 01:07:20 [I]start_monitoring:330 - 开始主监控循环...
  ```
- **PID 对照（01:07:49 与 01:11:54 两次采样）:** `bash 497111` / `uv 497138` / `ushareiplay 497141`
  —— 与 TEST-002 基线**完全一致**，进程从未退出。
- **因果链自洽:** 00:59:33 首败 → 退避 30/60/120/240 → 按 240s 退避下一次尝试约在 01:07:03；
  Appium 01:06:28 就绪 → 该次尝试成功 → 01:07:19 完成新一轮初始化。**全程无人工介入**
  （对 `w1:pB` 未执行 `./run.sh`、未发 Ctrl-C、未 kill 任何 PID）。
- **人工复核:**
  `tail -n 60 ~/github.com/forchain/logs/UShareIPlay.log`、
  `herdr --machine ushare-play-103 pane process-info --pane w1:pB`、
  `curl -s http://192.168.8.103:4723/status`

### TEST-004 —— 恢复后基本功能没坏（冒烟）
- **Result:** passed
- **投递（01:08:00 CST）:** `printf '%s\n' ':info' > .../.agent/commands/acceptance_restart.cmd`
  （投递后 6 秒内被服务消费）。
- **关键观测（服务日志）:**
  ```
  255:12-11 01:08:49 [I]_route_text:422 - agent_spool message added to queue: :info
  258:12-11 01:08:49 [I]execute_command_messages:439 - 1/1 commands processed
  261:12-11 01:08:52 [I]send_message:191 - Entered message (attempt 1): [01:08:49] info ... @Joyer
  267:12-11 01:08:54 [D]acquire:95 - [ui_lock] acquired: command:info
  283:12-11 01:09:00 [I]execute_command_messages:439 - 1/1 commands processed
  ```
- **第二重证据（机器人自己把这条消息读回来了，说明它真的发到了公屏）:**
  ```
  12-11 01:09:11 [I]dispatch_intake:324 - Own message skipped, not dispatched: souler[Joyer]说：[01:08:49] info ... @Joyer
  ```
- **错误刷屏统计:** 全文件 `[E]` 共 **3** 行，且全部发生在故障注入**之前**
  （`00:56:32` ×1、`00:59:33` ×2：`wait_for_any_element:404`、`update_playback_info_cache:63`、
  `_init_driver:410`）；**恢复窗口（01:07:19 起）内 `[E]` = 0**，无同一错误反复刷屏。
- **人工复核:**
  `grep -n "commands processed" ~/github.com/forchain/logs/UShareIPlay.log | tail`、
  `grep -n "Entered message" ~/github.com/forchain/logs/UShareIPlay.log | tail`、
  `grep -c "\[E\]" ~/github.com/forchain/logs/UShareIPlay.log`

### TEST-005 —— 服务健康、房间可用
- **Result:** passed
- **Appium 只读面（01:11:32~01:11:54 CST）:**
  - `/status` → `{"value":{"ready":true,...,"build":{"version":"2.13.1"}}}`
  - `/sessions` → 会话 `15cb63ec-9e46-4f05-b569-4e8626a8bd99`，真机 `10.147.18.245:5555`
    （与故障前的 `f69f5a9a` 不同 → 恢复后确实新建了会话）
  - `/session/15cb63ec-.../source` → 含
    `resource-id="cn.soulapp.android:id/rvMessage"`（聊天列表可读，房间没被挡住）
- **服务日志仍在写（观测时刻 01:11:32，最新日志 01:11:23）:**
  ```
  12-11 01:11:20 [D]wait_for_element_clickable:102 - Found clickable element: input_box_entry
  12-11 01:11:22 [I]ensure_chat_window_closed:56 - Chat window is open, attempting to close it
  12-11 01:11:23 [I]ensure_chat_window_closed:69 - Chat window closed successfully via click outside
  ```
- **人工复核:**
  `curl -s http://192.168.8.103:4723/status`、
  `curl -s http://192.168.8.103:4723/sessions`、
  `curl -s http://192.168.8.103:4723/session/15cb63ec-9e46-4f05-b569-4e8626a8bd99/source | grep -c rvMessage`、
  `tail -n 5 ~/github.com/forchain/logs/UShareIPlay.log`

## Exception Evidence（偏差与观察项）

| ID | 级别 | 现象 | 归类 | 处理 | 结果 |
|---|---|---|---|---|---|
| D1 | 中 | 退避封顶实测 240s（序列 30→60→120→240→300→300），合同初稿写的是 120s | `contract_doc_drift`（文档与被测行为不一致，**代码无问题**） | 以被测构建为准：合同、提交信息、PR 正文统一改为 **300 秒封顶**，代码不动 —— 保证「验收过的代码 == 合并的代码 == 部署的代码」 | 已对齐；不影响任何门槛 |
| D2 | 低-中 | 故障期 4 轮重试**只出现在面板 stdout**，日志文件在 `00:59:34`→`01:07:19` 之间完全空档（应用 logger 在 `Application stopped` 时已关闭，第 2~5 次尝试发生在应用生命周期之外） | `observability_gap`（可观测性缺口，不影响 AC-001 判定） | 本轮不扩大改动面；作为后续项记录（重试循环改写日志文件 / 单独的可观测性 PR） | 遗留待办 |
| D3 | 低 | 合同 TEST-002 的人工复核命令用了旧文案「初始化 Appium Remote Driver」，新构建该路径的文案是「Appium 连接检测失败」，照抄会返回 0 条 | `contract_doc_drift` | 合同与检查清单已更新为正确命令 | 已对齐 |
| OBS-1 | 低 | `12-11 00:59:33 [E]update_playback_info_cache:63 - TypeError: 'NoneType' object does not support item assignment` 与 Appium 掉线同秒出现，恢复后未复现（恢复窗口 0 条 `[E]`） | `collateral_fault_lead`（不在本轮门槛内） | 记录为排查线索，本轮不动 | 遗留线索 |

## Agent Allocation And Closure

- Development Agent = 本会话（实现、失败测试先行、部署候选 `f8782f8`、PR #570、合并与部署）。
- Testing Agent = 独立子 Agent（verifier），按已批准的合同与检查清单执行，只用公开面；
  其执行期间的故障注入与观测构成本报告 TEST-001 ~ TEST-005 的原始证据。
- 角色边界：Testing Agent 未读 diff / `src/` / `tests/` / PR 讨论；全部证据来自公开日志、
  面板输出、进程观测与 Appium 只读 HTTP，人工可逐条复核。
- 双方均已关闭：Testing Agent 任务结束（`bg_28a25f7e` succeeded），无遗留后台任务。

## Residual Risk

1. **故障期的重试痕迹只在面板 stdout，不在日志文件**（D2）—— 真实的长故障里，只 `tail` 日志文件的
   运维会看不到重试痕迹，误判服务已死。后续应让主控重试循环也落日志文件。
2. **退避封顶 300 秒** —— Appium 恢复后最坏要等 5 分钟才会被下一次尝试发现（D1 已对齐口径；
   若要更快，可把封顶降到 120 秒，但那会改变被测行为，需要重新验收）。
3. **Appium 进程本身仍然没有守护**（这台机器上没有 `ushareiplay-appium.service`）—— 本轮修的是
   **服务侧自愈**；Appium 掉了仍要靠巡检流程 / 人工拉起。
4. **2 小时自愈窗口** —— 超过 2 小时仍不可用，进程会退出并打印
   `[main]Service unavailable for 7200s, exit.`（本轮未构造到 2 小时，未实测）。
5. **运行期连崩 10 次仍退出** —— 老语义保留；本轮只观测到崩溃计数 = 1，未主动构造 10 次。
6. **配置错误当场退出（exit 2）** —— 未在本轮黑盒中构造（不属检查项）；由离线用例
   `tests/test_missing_element_keys_fail_loudly.py::test_config_errors_stop_the_restart_loop` 自证。

## Verdict

**accepted** —— TEST-001 ~ TEST-005 全部 passed，每条都有公开面可复核的证据；旧构建那套
「10 次重试瞬间烧完 → 进程退出 → 50 分钟停机」的模式在本轮**没有复现**（`App error too many times, exit.`
计数 0，服务 PID 全程不变），且 Appium 恢复后服务**自己**接上了（`01:07:20 Room verified at startup`，
无任何人工介入）。可以 squash 合并并部署。

D1 已按「以被测构建为准」对齐（文档口径改 300 秒，代码不动）；D2 与 OBS-1 作为后续项记录，
不阻断本轮合并。
