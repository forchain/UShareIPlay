# 前置检查报告 —— 别人房间心跳刷屏验收

- workflow_id: blackbox-2026-12-11-guest-room-heartbeat-log-flood
- contract: [acceptance-contract.md](acceptance-contract.md)
- 探测时间：2026-12-11 05:33 ~ 05:40 +08:00
- 探测方式：全部只读（远端 git HEAD / 进程表 / 日志目录 / Appium HTTP 接口 / UI 快照）
- 结论：**8/8 passed**，contract 的 `precheck_status` = `passed`

## 资源与前置

| ID | 资源 | 探测命令 | 观测值 | 判定 | 时间 |
|---|---|---|---|---|---|
| RES-001 | 被测构建 | `git -C ~/github.com/forchain/UShareIPlay --no-pager log --oneline -1` | `c041dfa3 (HEAD -> fix/guest-room-topic-log-flood, origin/fix/guest-room-topic-log-flood) fix(room): ask the guest-room guard before the budget so heartbeat ticks stay silent` | passed | 05:39 |
| RES-002 | 服务进程（候选已启动） | `ps -eo pid,cmd \| grep ushareiplay` | 旧构建 506852/506880/506883 已 SIGTERM 停止；候选构建在面板 `w1:pB` 由 `./run.sh` 启动，`05:39:19 [I]verify_current_room:1089 - Room verified at startup: FM16319751` | passed | 05:39 |
| RES-003 | 命令投递口 | `ls -ld ~/github.com/forchain/UShareIPlay/.agent/commands` | 目录存在 | passed | 05:39 |
| RES-004 | 服务日志（新构建） | `wc -l ~/.../logs/UShareIPlay.log` | 87 行（自 05:39:19 起）；`grep -cE '_flush_row:863\|guard:325'` = **0**；`grep -c '\[E\]'` = **0** | passed | 05:39 |
| RES-005 | 服务日志（旧构建 / 对照） | `grep -cE '_flush_row:863\|guard:325' ~/.../logs/UShareIPlay_2026-12-11_05-38-48.log` | 9667 行里 **9306** 行是刷屏（96.3%），末两行仍是 `05:38:48` 的刷屏对 | passed | 05:39 |
| RES-006 | Appium 服务 | `curl -s http://127.0.0.1:4723/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | passed | 05:39 |
| RES-007 | Appium 会话（界面只读面） | `curl -s http://127.0.0.1:4723/sessions` | 会话 `9af1f439-9c57-4dd6-b97e-e4ac923c4b74`（真机 `10.147.18.245:5555`，`cn.soulapp.android`）；另有会话 `b374…`（见「补充观测」） | passed | 05:39 |
| RES-008 | 客房判定判据可用 | 投递 `/topic 验收探针`（静默前缀 `/`）后查日志 | `12-11 05:37:41 [I]send_screen_message:60 - Silent command suppressed screen message: Failed to change topic, because 当前处于他人房间，仅支持点歌功能，群管理功能已禁用` | passed | 05:37 |

## 补充观测

- **旧构建的刷屏是「活」的**：停机前最后一拍是 `12-11 05:38:48 [I]_flush_row:863 - Attempting to update topic to 舒缓治愈心灵的声音` + `12-11 05:38:48 [I]guard:325 - In guest room, skip topic UI update`；服务面板 `w1:pB` 同一时刻也是满屏这两条。旧构建与新构建的对照因此取自**同一台机器、同一个面板、同一段时间**。
- **缺陷不难复现**：它此刻正在生产环境持续发生，不需要任何故障注入。
- 触发源可复核：`12-11 03:01:30 [I]set_title:1309 - Skipping set_title in guest room` 与
  `12-11 03:01:31 [I]set_topic:961 - Topic 舒缓治愈心灵的音乐 queued by system, will be updated soon`
  —— 同一拍里 `set_title` 被客房守卫拦下、`set_topic` 没有守卫，草稿被排进队列，随后心跳每 2 秒写一次。
- **「仍在别人房间」的判据是按需可取的**：投递一条客房受限命令（静默前缀 `/`，不在房间里刷屏），
  服务日志会写下机器人自己的答复「当前处于他人房间，仅支持点歌功能，群管理功能已禁用」。
  该答复文本来自**命令层 ACL**（本轮修复的上游），新旧构建行为一致，因此可作为独立于被测改动的判据。
- 房间 UI 只读快照（Appium `/source`，JSON 信封的 `value` 字段是 XML）可读到：
  `tvRoomId=FM16319751`、`tvChatRoomTitle=晚安旋律`、`tvFollowOwner=关注`、`tvOnlineCount=5人在线`、
  `tvMusicName=芭蕾舞女`。`tvFollowOwner=关注`（关注别人）也是「当前不是房主」的旁证。
- 远端工作区有一处**未提交的本地改动**：`appium.sh`（`adb connect goldens-galaxy-note9.tail70818.ts.net:5555`，
  机器专属地址，不并入共享仓库）。切分支前后该改动都在，未被覆盖 —— 与验收无关，记录在案。
- Appium 会话数从 1 变成 2：旧会话 `9af1f439…` 是被 SIGTERM 停掉的旧构建留下的，新候选构建新建了
  `b374…`。这是**停机方式**（SIGTERM 而非优雅退出）的副作用，不是被测改动的行为；记录在案。

## 资源短缺与阻塞告警

无。全部必需依赖均已通过只读探测。

## 判定

`precheck_status: passed` —— 合同可以进入执行阶段。
