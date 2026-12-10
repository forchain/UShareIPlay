# 黑盒验收合同 —— 公告写入：核对结果 + 点空重试

## Skill Binding Metadata

- skill_id: blackbox-acceptance-gate
- workflow_id: blackbox-2026-12-10-notice-publish-verify
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-10-notice-publish-verify/
- mode: existing implementation（候选构建 = 远端 `fix/notice-publish-verify` @ `60e81af`）
- contract_status: approved（用户已在例行中预授权：验收 → squash 合并 → 部署）
- approved_at: 2026-12-10
- candidate_commit: 60e81af3
- candidate_branch: fix/notice-publish-verify
- target_branch: main

## 背景（用户诉求）

公告（派对公告）从 2026-11-23 起一直写不进去：每 15 分钟重试一次，每次都失败；
失败时还会把 H5 公告板设置底板留在屏上，挡住整个房间（聊天补扫找不到
`message_list`、发消息找不到 `input_box_entry`）。#567 已把写入流程改成网页流程
（「自定义」按比例点 → 输入 → 「确认提交」＝发布 → 「关闭公告」收底板）。本轮候选
（`60e81af`）再补两件事：写完**核对**结果（没发出去不许报成功）、网页里的按钮
**点空就再点**。

## 被测系统与公开面

- 远端机器 `ushare-play-103`（192.168.8.103），服务在 herdr 面板 `w1:pB` 运行。
- 公开面（Testing Agent 允许使用的全部输入）：
  1. **远端公开日志**：`/home/tony/github.com/forchain/logs/UShareIPlay.log`（经 herdr 面板读取）。
  2. **命令投递口**：`/home/tony/github.com/forchain/UShareIPlay/.agent/commands/<name>.cmd`
     （`:notice <文案>`）。
  3. **Appium 只读 HTTP**：`http://192.168.8.103:4723` 的 `/sessions`、`/source`、
     `/screenshot`（读页面树与截图；不写 UI）。
  4. **远端 git HEAD**（`git -C <repo> --no-pager log --oneline -1`）—— 用来确认被测构建。
- **禁止**：读 diff、`src/`、`tests/`、PR 讨论、实现笔记。

## 验收门槛（每条都映射到检查项）

| 门槛 | 内容 | 检查项 |
|---|---|---|
| AC-001 | 公告真的写进房间：抽屉「派对公告」那一行的文案变成新文案 | TEST-001 |
| AC-002 | 写完底板自己收掉，房间没被网页底板挡住（聊天框与消息列表可用） | TEST-002 |
| AC-003 | 核对生效：写成功后没有「没发布出去」的告警；没发出去时也不会报成功 | TEST-003 |
| AC-004 | 告警风暴根除：观察窗口内没有反复出现的 `Failed to set notice` / `Close notice not found` | TEST-004 |

## 人工复核路径（每条证据都能由人自己复现）

- 日志：`herdr --machine ushare-play-103 pane read w1:pB --lines 80 --source recent-unwrapped`，
  或直接看 `~/github.com/forchain/logs/UShareIPlay.log`。
- 公告真值：房间页点标题打开「派对信息」抽屉 → 「派对公告」那一行；或
  `curl -s http://192.168.8.103:4723/session/<sid>/source` 里
  `resource-id="cn.soulapp.android:id/tv_notice"` 节点的 `text` 属性。
- 房间是否被挡：同一份 `/source` 里 `tvChat`（聊天框）与 `rvMessage`（消息列表）
  是否存在；`webview_soul`（网页底板）是否消失。

## 失败处理

任一必需项 failed / blocked → 本轮不通过；回到开发（不合并、不部署）。产物全部
落在 `docs/acceptance/blackbox-acceptance/2026-12-10-notice-publish-verify/`。

## 残留风险（写在合同里，验收时逐条核）

- R-001 App 侧对自定义公告有 15 分钟修改锁：验收窗口内若 App 正在冷却，写入会被
  App 拒（表现为「自定义」点不开），此时该项记 blocked 并说明，不得记 passed。
- R-002 房间与其他自动化共用同一台真机：观察窗口内若有别的实例在写公告，证据会被
  污染；发现即重测。
