# run68 修复报告（在线用户资料页退出改用确证返回 + 收尾关抽屉）

- 上游巡检：`docs/patrol/run68-patrol-report.md` §6.2 / §7.1、`docs/patrol/run68-health-report.md`（主工作区 `/Volumes/Data/github.com/forchain/UShareIPlay` 只读查看，未提交到本 worktree）。
- Run id：`run_4aa93b473bd1`；轮次：run68；修复 task：`task_2fd5c4f04b08`；dispatch：`ctx_0c13f64fac45`。
- 分支：`fix/online-profile-page-close-cascade`（基于 `213c92b`；本 worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/run68-fix`，Orca 原建分支名 `run68-fix` 已按 `<type>/<slug>` 规则改名）。
- 代码提交：`a3b6f44c0cfae198c4d1447d60f7b76501b6f55f`（`a3b6f44`，`fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`）；本报告为其后第二个提交。
- 本轮纳入开发计划的 issue 清单：**空**（run68 巡检 §4 四条只读查询全 `[]`；PR 正文写「本轮无关联 issue」，不关闭任何 issue）。
- 范围：仅修复唯一必修项 **必修项 1（P1）：资料卡收尾失败级联 → `/seat` 命令失败 + 主循环两次 press_back + 53s 非就绪**。观察项（`No occupant for seat N`、`_read_first_track`、`expand_rescan_and_collapse` 启动期瞬态、D 级日志等）均未改动。

---

## 1. 方法：`/systematic-debugging`（真机取证 → 根因 → 最小改动 → 验证）

### 1.1 ① 证据复核（上游报告 + 一次受控真机取证）

上游事实（run68 巡检 §6.2）：

- 同一用户 `𝐎𝐫𝐞𝐨.！🍪` 返房 + 3 条静默命令 `/recommend` `/admin` `/seat` 的同一序列 24h 内 **3 次逐条同型**：
  12-20 11:14:19–11:14:44（`UShareIPlay_2026-12-20_11-46-44.log:3063-3112`）、12-20 15:50:42–15:51:07（`UShareIPlay_2026-12-20_22-03-14.log:1659-1708`）、12-21 09:56:40–09:57:04（当前构建 `e3f8145`，`UShareIPlay.log:2084-2133`）。
- `/admin` 打开抽屉 → 点用户行 → 读到 `manager_invite` 文案（已是房管，`解除管理`）→ `dismiss_admin_confirm` 幂等返回 True → `close_profile_card` 连续两轮把 `online_users_close` / `close_button`（均为 `ivClose`）与 `close_button_1`（`iv_close`）各等 1.5s 全部超时（6 条 W）→ `close_profile_card:681` W → 同批 `/seat` 踩在仍悬置的浮层上（`_toggle:297` W → `座位面板展开失败：面板按钮不可用`）→ 主循环 `react_to_page:658` 连续两次 press_back → 自愈。

为把巡检标注为【推断】的根因确认到真机页面状态，本 worker 在远端 `ushare-play-103` 做了一次**受控静默取证**（纪律与副作用见 §8）：

- 通过 bot 自身的 `.agent/commands` spool 投递静默命令 `/admin 1 𝐎𝐫𝐞𝐨.！🍪`（`/` 前缀 → 公屏回执全部 suppressed，未向房间发人工消息），在用户行点开、资料页在屏时用 `!stop` 暂停运行时，用 `!dump`（既有只读 artifacts 转储：`driver.page_source` + 截图）抓取页面层级，再 `!start` 恢复。
- **抓取结果（修复前构建 `e3f8145`）**：
  - 资料页在屏（`/tmp/run68_fix_card2_page_source.xml`，72,517 B，178 节点）：`cn.soulapp.android:id/tv_name` = `𝐎𝐫𝐞𝐨.！🍪`（配合下方 `tv_manager_invite` = `解除管理`），底栏 `cn.soulapp.android:id/bottomOperationContainer` 在屏，`tv_send_four_leaf`（送礼物）/ `tvSeatDownUp`（抱下）/ `tv_invite`（邀请开麦）/ `tv_change_gift`（交换礼物）/ `tv_at`（@Ta）等底部操作栏、顶部 `tv_report`（举报）/ `iv_user_more`；**整份 XML 中 `close` 字样 0 处——不存在 `ivClose` / `iv_close` 任何页内关闭键**。截图 `/tmp/run68_fix_card2_screenshot.png`（408,340 B）同样显示整页「个人主页」，无返回/关闭按钮。
  - 抽屉在屏（`/tmp/run68_fix_card_page_source.xml`，50,584 B）：`rvBannedUsers` 行列表；**`ivClose`（`online_users_close`/`close_button`）在屏且 clickable=true `[23,285][91,353]`**；没有 `tv_name`。
  - 房间在屏（`/tmp/run68_fix_room_page_source.xml`，93,350 B）：`soulDrawerLayout` / `ivRoomBg` / `userRoot` / `tvContent` 等房间控件；**没有 `tv_name`、没有 `bottomOperationContainer`、没有 `ivClose`**。
- 关键对照：**邀请成功路径**（Oreo 当时 UI 文案是 `管理邀请`）点 `manager_invite` → `confirm_invite` 后**应用自己从资料页返回抽屉**（probe1 暂停抓取时看到的就是抽屉，含 `ivClose`），随后 `dismiss_admin_confirm` 的 `close_button`（`ivClose`）点击只是关掉了仍开着的抽屉/残余确认框，`close_profile_card` 看到的 `tv_name` 早已不在 → 幂等返回 True。**这解释了为什么过去 `ivClose` 看起来「能收资料卡」，以及为什么只有 `AlreadyRoomAdmin` 分支（未点任何卡片按钮、应用不会自动返回抽屉）会 100% 收尾失败。**

### 1.2 ② 根因（带 `file:line`，修复前行号）

1. **「资料卡」实为整页个人主页**：`src/ushareiplay/adapters/outbound/appium/soul/online_drawer_driver.py:353-361` `is_profile_card_open()` 以 `sender_nickname`（`config.yaml:125` → `tv_name`）判断；真机 `tv_name` 正是整页资料页头部昵称。页内**没有任何关闭键**，唯一出口是系统返回键。
2. **关闭循环在找一个不存在的键**：`online_drawer_driver.py:363-402` `dismiss_profile_card()` 只遍历 `CLOSE_KEYS`（`ports.py:110`：`online_users_close` / `close_button` → 均为 `ivClose`）与 `ADMIN_CONFIRM_CLOSE_KEYS`（`ports.py:258`：`close_button_1` → `iv_close`），每键 `wait_for_element_clickable(..., 1.5s)`；资料页上三者均不在层级里 → 3 键 × 1.5s × 2 轮 = 6 条 W + `close_profile_card:681` W。
   - `ports.py:131-135` 原注释「资料卡与抽屉共用同一个 ivClose」与真机不符（实测只有抽屉/确认框有 `ivClose`，资料页没有）。
   - 前一轮 run54 修复（`cd8113a`）补试 `close_button_1` 的假设同样不成立：3 次复发（12-20 11:14、15:50、12-21 09:56）里 `close_button_1` 全部 1.5s 超时。
3. **收尾未关抽屉**：`src/ushareiplay/modules/room/use_cases.py:665-688` `close_profile_card()` 在 `dismiss_profile_card()` 返回 True 后即返回，不检查/关闭可能仍开着的抽屉（`_ensure_closed()` 仅在 `drawer_session` 未 `handover` 时调用；`use_cases.py:873` 已 `handover.release()`）。
4. **级联**：`manage_admin`（`use_cases.py:831-875`）在 `AlreadyRoomAdmin` 下 `finally` 调 `_close_admin_overlays()`（`use_cases.py:927-930`：`dismiss_admin_confirm` 幂等 → `close_profile_card` 失败只 W）后释放 `command:admin` 锁；同批下一条 `/seat` 在资料页仍悬置时运行 → `seat_panel_driver.py:372-390` 展开失败（`is_expanded` 沿用缓存、`_toggle` W、`_dismiss_blocking_overlay` 找不到可见关闭键）→ 返回「座位面板展开失败：面板按钮不可用」→ 主循环 `event_manager.py:649-661` 在房间非就绪下 `press_back` **两次**：第一次退资料页回到抽屉，第二次关抽屉回房间（与真机抓取一致；`state.ready` 空窗 53s 后 `chat_backfill` 恢复）。

**根因结论**：在线用户行点开的是**整页资料页**（无 `ivClose`/`iv_close`），旧实现按「盖在抽屉上的小卡片，与抽屉共用 ivClose」去收尾；`AlreadyRoomAdmin` 分支不触发应用自动返回 → 关闭键全超时 → 资料页（+抽屉）悬置，后续 `/seat` 踩浮层失败并由主循环两次盲按返回兜底。

### 1.3 修复 diff 摘要（Surgical，最小改动）

1. **`config.yaml:125-127`**：新增元素 `profile_page_actions: "cn.soulapp.android:id/bottomOperationContainer"`（整页资料页底部操作栏，房间与抽屉都没有此容器）。
2. **`src/ushareiplay/modules/room/ports.py:131-144, 410-433`**：新增 `PROFILE_PAGE_ACTIONS_KEY = 'profile_page_actions'`；修正「资料卡与抽屉共用 ivClose」注释与 `is_profile_card_open` / `dismiss_profile_card` 契约：资料页无页内关闭键，须先确证底栏判据在屏才允许按一次系统返回；抽屉由调用方用 `close()` 收起。
3. **`src/ushareiplay/adapters/outbound/appium/soul/online_drawer_driver.py:364-409`**：`dismiss_profile_card()` 重写：
   - 资料页不在屏 → 幂等返回 True；
   - 在屏 → 先查 `profile_page_actions` 可见（缺判据拒绝按返回并 W，绝不盲按），再要求 `key_actions.press_back` 可用，按一次返回，`wait_for_element_disappear(sender_nickname)` + 复检 `is_profile_card_open()`，确认退掉才返回 True；
   - 新增 `_profile_page_actions_visible()`、`_key_actions()` 两个小助手（与同文件 `_gesture()` 同一退化风格）。
4. **`src/ushareiplay/modules/room/use_cases.py:665-687, 727-744`**：`close_profile_card()` 在 `dismiss_profile_card()` 成功后调用 `_ensure_closed()` 用抽屉自己的 `ivClose` 关抽屉；`_ensure_closed()` 改为返回 `bool`（原本无打开/关闭成功返回 True，关不掉或出错返回 False 并保持原 W 文案）。重试循环现在同时覆盖资料页与抽屉，日志与返回值如实反映是否两者都收好。
5. **测试**：
   - `tests/test_online_drawer_manager.py`：`_screen_with_card()` 改为真机页面形态（`sender_nickname` + `profile_page_actions`，后置仍开着的抽屉）；新增 `_RecordingKeyActions`；重写/新增 5 个 `dismiss_profile_card` 用例：确证后按一次返回、幂等不按返回、按完仍在返回 False 且只按一次、缺底栏判据拒绝按返回（`press_backs == 0`）、缺 `key_actions` 返回 False；`_FlakyCardDismissDriver` 补 `is_open()`；更新 `_FallbackOnlyDismissDriver` / `test_manage_admin_already_admin_closes_the_card_via_fallback_before_batch_continues` 文档并断言抽屉经 `drawer:close` 关掉。
   - `tests/fakes/in_memory_online_drawer_driver.py`：`dismiss_profile_card` 只清 `card_open`（不再顺手清 `drawer_open`），由 `close_profile_card` 的 `_ensure_closed()` 关抽屉，反映真机分层。
   - `tests/test_admin_via_online_drawer.py`：新增 `test_already_admin_profile_page_leaves_no_card_or_drawer_open`（已是房管路径结束后资料页与抽屉均关闭，`card:dismiss` 先于 `drawer:close`，无 back 事件）。
   - `tests/test_online_drawer_manager.py`：新增 `test_close_profile_card_closes_the_drawer_that_stays_open_after_the_profile_page_exits`（资料页退出后抽屉仍开着 → `_ensure_closed` 调 `ivClose` 关闭）。

### 1.4 为什么没有照搬报告的「修复范围 #2 / #3」

- 巡检 §6.2 建议 #2（收尾失败向命令调度传播状态）与 #3（`_toggle` 失败语义 / 为何两次 press_back）是在**根因尚未确证**时提出的补偿措施。真机取证确认根因是「关资料页用了不存在的关闭键」；本次根因修复后 `/admin` 已在同批内把资料页（返回）与抽屉（`ivClose`）都收干净，`/seat` 不会再在浮层上执行，`_toggle` W 与两次 `press_back` 不再出现。因此**未改** `event_manager.py`、`seat_panel_driver.py` 与命令调度/队列，保持最小改动；残余情况见 §6。

---

## 2. 改动文件清单

| 文件 | 改动 |
|---|---|
| `config.yaml` | 新增 `soul.elements.profile_page_actions` |
| `src/ushareiplay/modules/room/ports.py` | `PROFILE_PAGE_ACTIONS_KEY` + 资料页判据/契约注释与 docstring 修正 |
| `src/ushareiplay/adapters/outbound/appium/soul/online_drawer_driver.py` | `dismiss_profile_card` 改用确证返回退出资料页；新增 `_profile_page_actions_visible` / `_key_actions` |
| `src/ushareiplay/modules/room/use_cases.py` | `close_profile_card` 成功后 `_ensure_closed()` 关抽屉；`_ensure_closed` 返回 `bool` |
| `tests/test_online_drawer_manager.py` | 资料页形态 stub、`_RecordingKeyActions`、5 个 driver 用例重写/新增 + 1 个抽屉收尾用例 + 更新 admin 重试用例断言 |
| `tests/fakes/in_memory_online_drawer_driver.py` | `dismiss_profile_card` 只关资料页（不再顺手关抽屉） |
| `tests/test_admin_via_online_drawer.py` | 新增已是房管路径收尾干净用例 |
| `docs/patrol/run68-fix-report.md` | 本报告 |

---

## 3. 测试结果

```text
$ uv run pytest tests/test_online_drawer_manager.py tests/test_admin_via_online_drawer.py \
    tests/test_gift_via_online_drawer.py tests/test_username_identity_resolution.py \
    tests/test_private_reply_sender.py tests/test_online_lookup_seat_fallback.py \
    tests/test_config_loader.py -q
210 passed in 9.73s
```

```text
$ uv run pytest -q --color=no
3357 passed in 306.77s (0:05:06)
（该全量运行在新增最后一个纯测试用例之前启动；最终树上的受影响测试集 210 passed 已含该新增用例）
```

```text
$ ruff check --select F,E9 <改动 Python 文件>
仅 tests/test_admin_via_online_drawer.py:240 既有 F541（f-string 无占位符，未改动该行）
```

---

## 4. 未验证项（真机路径）

- **修复构建的真机路径未验证**：本节点不部署、不推送、不合并；修复后的 `dismiss_profile_card`（确证底栏 → 按一次返回 → 资料页消失 → `_ensure_closed` 用 `ivClose` 关抽屉）只在离线单测中通过，**未在部署后的构建上运行**。
- 部署后须按巡检 §7.2 #1 回归同一序列（`𝐎𝐫𝐞𝐨.！🍪` 返房 + 静默 `/recommend` `/admin` `/seat`）：期望无 `online_users_close` / `close_button` / `close_button_1` 1.5s 超时集群、无 `close_profile_card` W、无 `_toggle` W、`/seat` 不返回 `座位面板展开失败：面板按钮不可用`、无 `react_to_page` press_back ×2 与 53s 空窗。
- 其他共用 `close_profile_card` 的流程（`/gift`、私聊 `/reply` 等）在新逻辑下走同一「资料页返回 + 抽屉 `ivClose`」收尾，**未在修复构建真机复验**；但抽屉 `ivClose` 关闭路径本身是本构建长期可用路径（日志大量 `online_users_close` found/ disappeared）。
- 未做真机复现的部分：`profile_page_actions` 对**未上座/非管理员视角/机器人自身主页**是否始终渲染未验证；若缺席，`dismiss_profile_card` 会安全拒绝按返回并 W（不盲按），见 §6。

---

## 5. 证据文件（远端 `/tmp`，保留供下游复验）

- `/tmp/run68_fix_card2_page_source.xml`（72,517 B；资料页在屏 page_source：`tv_name` + `bottomOperationContainer` + `tv_manager_invite=解除管理`，无任何 close 键）
- `/tmp/run68_fix_card2_screenshot.png`（408,340 B；整页个人主页截图）、`/tmp/run68_fix_card2_small.jpg`（缩略）
- `/tmp/run68_fix_card_page_source.xml`（50,584 B；抽屉在屏：`rvBannedUsers` + `ivClose` clickable，无 `tv_name`）
- `/tmp/run68_fix_room_page_source.xml`（93,350 B；房间在屏：无 `tv_name` / `bottomOperationContainer` / `ivClose`）
- `/tmp/run68_fix_probe.sh` / `.out`、`/tmp/run68_fix_probe2.sh` / `.out`、`/tmp/run68_fix_xmlsum.py` / `.out`、`/tmp/run68_fix_marker.py` / `.out`、`/tmp/run68_fix_tree.py`、`/tmp/run68_fix_scr.png`
- 本地 worktree 未复制上述大二进制；报告仅引用其远端路径与大小/摘要。

---

## 6. 残余风险与建议下一轮

1. **判据缺失时仍会安全失败**：若某天资料页不再渲染 `bottomOperationContainer`（或目标页面变体没有底栏），`dismiss_profile_card` 会拒绝按返回（不盲按），`close_profile_card` 返回 False 并保持原 W；此时 `/admin` 后同批 `/seat` 仍可能像旧版一样踩浮层并由主循环两次 press_back 兜底。**建议**：下一轮巡检继续盯同序列；若再出现，优先把真实页面 id 并入 `profile_page_actions`，再考虑在命令层增加「前序浮层未收好 → 下一命令先回房间或明确报错」的传播。
2. **`dismiss_admin_confirm` 的 INFO 措辞**：`use_cases.py:704-716` 在确认框本就没开（driver 幂等返回 True）时也记 `[online_drawer] 房管确认框已收起`（09:56:44 日志可见）。属既有误导性 INFO，非本次必修范围，未改动；建议下一轮顺带区分「本来就没开」与「确实收起」。
3. **个人主页（`open_member_home`）与资料页的命名**：本报告与代码注释按真机改称「资料页」；`PROFILE_CARD_*` 常量名保留以控制改动面。后续如再重构可统一术语（对齐 GLOSSARY 的「资料卡」表述）。
4. **`No occupant for seat 10` 等伴随项**：按巡检结论未列为独立必修，未改动。

---

## 7. 纳入开发计划的 issue 清单

- **无**。run68 巡检 §4 四条只读查询（open issue / ready-for-agent / assignee=forchain+ready-for-agent / open PR）均为 `[]`；本轮无关联 issue 可关闭。PR 正文写「本轮无关联 issue」。

---

## 8. 远端取证纪律披露与副作用（供下一轮巡检对照）

- 仅用 `herdr --machine ushare-play-103 pane list/read/run`；每次注入前 `pane list` 核对 `terminal_title` + `cwd`，**只向仓库 shell `w1:pA`**（`tony@ubuntu-24:~/github.com/forchain/UShareIPlay`）注入；未触碰 `./appium.sh`、`bash ./run.sh`、`tail -f`、sqlite、日志 shell 面板。未 `ssh`/`scp`/`rsync`、未重启服务、未 `adb connect`（仅用既有 adb 做只读 `screencap`）、未 `git pull`/checkout/stash/clean、未改远端源码/配置/遗留物（`M appium.sh`、`?? 200/260/300`、`config.local.yaml`、`data/room_state.json` 均未动）。
- 受控取证（除 run68 巡检已列 `/tmp/run68_*` 外本 worker 新增 `/tmp/run68_fix_*`）：
  1. 10:33:38–10:33:53 probe1：`.agent/commands` 写入静默 `/admin 1 𝐎𝐫𝐞𝐨.！🍪`（当时 UI 文案为 `管理邀请`，走邀请分支 → 10:33:53 chat `𝐎𝐫𝐞𝐨.！🍪成为了管理员`；`/` 前缀使公屏回执全部 suppressed）；因先做 adb screencap 再写 `!stop`（约 2s 延迟），bot 已点完 `manager_invite` + `confirm_invite`；`!stop` 取消在途命令并暂停，`!dump` 抓到抽屉页面，`!start` 恢复。
  2. 10:35:39–10:35:52 probe2：静默 `/admin 1 𝐎𝐫𝐞𝐨.！🍪`（此时 UI 文案 `解除管理`）；日志见 `Clicked user element` 后立即写 `!stop`（在任何卡片按钮点击之前暂停，未再邀请），`!dump` 抓到资料页 page_source/截图，`!start` 恢复；主循环 10:35:50 / 10:35:52 两次 press_back 退出资料页+抽屉后自愈。
  3. 10:40 左右在空闲态写入 `!dump`（不投递命令、无公屏/无 W）抓房间 page_source 对照（`/tmp/run68_fix_room_page_source.xml`；随后 `artifacts/20261221-012522-095e1a05/page_source.xml`、`screenshot.png` 为该次房间转储内容）。
- **本次取证在生产日志里新增的 W（共 8 条，供下一轮巡检剔除，不属缺陷复发）**：
  - probe1：`10:33:47 close_button_1 … 1.5s`、`10:33:47 skipped for 'close_button': runtime paused by !stop`、`10:33:47 dismiss_admin_confirm:710 未能通过页内关闭键收起房管确认框`、`10:33:47 drain:167 Command '/admin 1 𝐎𝐫𝐞𝐨.！🍪' cancelled by administrative !stop`、`10:33:52 react_to_page:658 pressed back`；
  - probe2：`10:35:44 drain:167 cancelled by administrative !stop`、`10:35:50 react_to_page:658 pressed back`、`10:35:52 react_to_page:658 pressed back`。
  - 同期 `toggle_paused:324 paused: True/False` 为本次 `!stop`/`!start` 操作者暂停（probe1 约 5s、probe2 约 5s），不计停机。
- 副作用：probe1 使 `𝐎𝐫𝐞𝐨.！🍪` 实际成为房管（chat.log 10:33:53 `成为了管理员`），与 bot 本地 `RoomAdmins`（10:28:40 座位布局已标 `管理(𝐎𝐫𝐞𝐨.！🍪)`）重新一致；probe2 取消的 `/admin` 无用户可见回执。取证后 10:48:39 `status.json` = `InChatReady` + 双锚点 + `ui_lock: unlocked` + `queue_size: 0` + `timers_running: true` + `party_id_current: FM15321640`；服务进程未重启。

---

## 9. 建议提交标题 / PR 草案

- **建议 squash 提交标题**：`fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`
- **建议 PR 标题**：`fix(room): 资料页改用确证返回退出并收尾抽屉（run68 P1）`
- **PR 正文草案**：

```markdown
## 背景
run68 巡检判定 A（必修 1 项，P1）：`/admin` 对已是房管者 (`AlreadyRoomAdmin`) 后资料卡收尾失败级联 → 同批 `/seat` 返回「座位面板展开失败：面板按钮不可用」→ 主循环两次 `press_back` + 53s 非就绪。同一序列 24h 内 3 次同型（12-20 11:14、12-20 15:50、12-21 09:56）。

## 根因（真机 page_source 取证）
在线用户行点开的不是盖在抽屉上的小卡片，而是**整页个人主页/资料页**（`tv_name` + 底部 `bottomOperationContainer` 操作栏）。该页层级里没有任何 `ivClose` / `iv_close` 关闭键（grep close 0 处），只有系统返回能退出：
- `AlreadyRoomAdmin` 分支不点卡片按钮，应用不会自动退回抽屉 → 旧 `dismiss_profile_card` 依次等 `online_users_close` / `close_button` / `close_button_1` 各 1.5s × 2 轮全部超时（6 W）→ 资料页+抽屉悬置。
- 邀请成功路径点了 `confirm_invite` 后应用自动退回抽屉，`close_button` 实际关的是抽屉，造成「ivClose 能收资料卡」的假象。
- 主循环两次 `press_back` = 第一次退资料页回抽屉、第二次关抽屉回房间。

## 改动
- `config.yaml`：新增 `profile_page_actions`（`bottomOperationContainer`）作为「资料页确实在屏」的判据。
- `online_drawer_driver.py`：`dismiss_profile_card` 在确证判据在屏且 `key_actions` 可用后按**一次**系统返回，等待 `tv_name` 消失并复检；缺判据/缺按键处理器一律拒绝且不盲按。删除对不存在的 `ivClose`/`iv_close` 的等待循环。
- `use_cases.py`：`close_profile_card` 退出资料页后用 `_ensure_closed()` 调抽屉自己的 `ivClose` 关掉仍开着的抽屉；`_ensure_closed` 返回 bool，重试/日志/返回值如实反映两层是否都收好。
- 测试：driver/use-case 更新与新增（确证返回、幂等、按完仍在、拒盲按、缺键处理器、已是房管收尾干净、资料页退出后收抽屉）。

## 验证
- 单测：`uv run pytest …` 210 passed；全量 3357 passed（5m06s）。
- 真机：修复构建尚未部署，真机回归路径待验收/部署阶段按 run68 巡检 §7.2 #1 复核同一序列；根因取证证据在远端 `/tmp/run68_fix_card2_page_source.xml`（资料页无 close 键）与 `/tmp/run68_fix_card_page_source.xml`（抽屉 ivClose clickable）。

## 关联 issue
本轮无关联 issue（run68 巡检四条 issue/PR 只读查询均为空）。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

---

> 报告结束。本轮修复唯一必修项根因：**在线用户行点开的是无 `ivClose`/`iv_close` 的整页资料页，旧收尾按共用 `ivClose` 去关必然超时**；修复改为「确证底栏判据在屏 → 按一次返回退资料页 → `ivClose` 关抽屉」，并补齐 driver/use-case 与 fake 测试。issue 清单为空。真机修复路径待部署后回归。
