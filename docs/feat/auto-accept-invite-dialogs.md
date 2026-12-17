# 自动接受上座 / 上麦邀请弹窗实现报告

- 分支：`feat/auto-accept-invite-dialogs`
- PR：[#596](https://github.com/forchain/UShareIPlay/pull/596)
- Worktree：`/Volumes/Data/orca/workspaces/UShareIPlay/feat-auto-accept-invites`

## 问题

机器人作为客人在派对房间时，收到房主的「上座」邀请弹窗或群主的「上麦」邀请弹窗后不处理，弹窗一直停留并挡住房间页其它事件与元素识别。此前需要人工点「同意」/「接受」。

## 根因（systematic-debugging）

1. **复现**：用 2026-12-18 真机页面 dump（见下方两段 XML）驱动现有 `EventManager.react_to_page`，两个弹窗都输出：

   ```text
   seat triggered_count= 0 recovery= {'attempted': True, 'suppressed': None, 'pressed_back': True, 'ready_rechecked': True, 'force_closed': False}
   mic  triggered_count= 0 recovery= {'attempted': True, 'suppressed': None, 'pressed_back': True, 'ready_rechecked': True, 'force_closed': False}
   ```

2. **定位**：`config.yaml` 的 `soul.elements` 没有这两个弹窗的元素 key，`adapters/inbound/ui_events/` 没有对应事件模块。`EventManager._process_events_once` 匹配不到任何元素，`triggered_count == 0`；`react_to_page` 因此把页面判为未知页面，进入 `switch_to_app` / `press_back` 兜底，而不是处理弹窗。
3. **修复**：新增两个独立事件模块与对应元素选择器、开关，并把弹窗元素加入 `_PRIORITY_EVENT_KEYS`。

## 真机 UI 证据

2026-12-18 00:1x CST，设备 720x1480，包 `cn.soulapp.android`。两个弹窗同结构：`dialogContainer` → `tv_title` + 左拒绝 `tv_btn` / 右同意 `tv_btn`；标题关键词互斥（上座含「上座」，上麦含「上麦」），同意按钮文案不同（上座「同意」、上麦「接受」）。

上座邀请弹窗（机器人是客人，房主邀请它上座）：

```xml
<LinearLayout resource-id="cn.soulapp.android:id/dialogContainer" bounds="[28,546][691,853]">
  <TextView resource-id="cn.soulapp.android:id/tv_title" text="房主邀请你上座" bounds="[82,600][637,656]"/>
  <LinearLayout bounds="[82,710][637,799]">
    <TextView resource-id="cn.soulapp.android:id/tv_btn" text="放弃" bounds="[82,710][343,799]"/>
    <TextView resource-id="cn.soulapp.android:id/tv_btn" text="同意" bounds="[376,710][637,799]"/>
  </LinearLayout>
</LinearLayout>
```

上麦邀请弹窗（机器人是客人，群主邀请它上麦）：

```xml
<LinearLayout resource-id="cn.soulapp.android:id/dialogContainer" bounds="[28,546][691,853]">
  <TextView resource-id="cn.soulapp.android:id/tv_title" text="群主邀请你上麦一起聊天" bounds="[82,600][637,656]"/>
  <LinearLayout bounds="[82,710][637,799]">
    <TextView resource-id="cn.soulapp.android:id/tv_btn" text="暂不上麦" bounds="[82,710][343,799]"/>
    <TextView resource-id="cn.soulapp.android:id/tv_btn" text="接受" bounds="[376,710][637,799]"/>
  </LinearLayout>
</LinearLayout>
```

## 实现说明

- `src/ushareiplay/adapters/inbound/ui_events/seat_invite_accept.py`（`SeatInviteAcceptEvent`，`__elements__ = ["seat_invite_dialog"]`）：上座邀请弹窗 —— 命中 `seat_invite_dialog` 后，若 `auto_accept_seat_invite` 开启且 UI 不忙，在 `ui_session("seat_invite_accept")` 内等待并点击 `seat_invite_agree`（「同意」），成功点击输出 INFO「已接受房主的上座邀请」。同一弹窗只点一次，`on_element_absent("seat_invite_dialog")` 复位。
- `src/ushareiplay/adapters/inbound/ui_events/mic_invite_accept.py`（`MicInviteAcceptEvent`，`__elements__ = ["mic_invite_dialog"]`）：上麦邀请弹窗 —— 命中 `mic_invite_dialog` 后，若 `auto_accept_mic_invite` 开启且 UI 不忙，在 `ui_session("mic_invite_accept")` 内等待并点击 `mic_invite_accept`（「接受」），成功点击输出 INFO「已接受群主的上麦邀请」。同一弹窗只点一次，`on_element_absent("mic_invite_dialog")` 复位。
- 两个模块类名、文件名、元素 key、日志与注释完全独立，座位 / 麦位术语不混用。
- `config.yaml` soul 段 `elements`（紧邻 `seat_invite_*`）新增 4 个 key：`seat_invite_dialog`、`seat_invite_agree`、`mic_invite_dialog`、`mic_invite_accept`。标题用 `contains(@text,'上座')` / `contains(@text,'上麦')`，按钮限定在 `dialogContainer` 内并按真机文案区分「同意」/「接受」。
- `config.yaml` soul 段新增两个独立开关（默认 `true`）：`auto_accept_seat_invite`、`auto_accept_mic_invite`；关闭时事件直接返回 `False`、不点任何按钮。
- `event_manager.py` 的 `_PRIORITY_EVENT_KEYS` 加入 `seat_invite_dialog`、`mic_invite_dialog`，模态弹窗优先于房间页其它事件处理。
- 日志静默：未命中、未点击、UI 忙碌跳过均不刷 INFO；按钮不可点击输出 warning。

## 测试证据

```text
$ uv run pytest tests/test_auto_accept_invite_dialogs.py -q
.............                                                            [100%]
13 passed in 0.50s

$ uv run pytest -q
3299 passed in 290.93s (0:04:50)
```

`tests/test_auto_accept_invite_dialogs.py` 使用上述两段真机 dump 作为 page source，读取真实 `config.yaml` 选择器，由 `EventManager` 解析页面并求值点击目标，覆盖：上座点「同意」、上麦点「接受」、同一弹窗连续两轮只点一次、消失（`on_element_absent`）后复位再点、标题命中但按钮不可点击不抛异常不误点、开关关闭不点、两弹窗互不串门，以及 UI 忙碌时延后。

## 影响面

只影响客主侧邀请弹窗的自动同意；不改动座位 / 麦位业务逻辑，不改房间页其它事件，不引入兼容层或双轨逻辑。

## 后续

验收 / 合并 / 部署由下游 `feat-accept` 节点负责；自动化无法触发真实上座/上麦邀请，上线后由用户手动实测。
