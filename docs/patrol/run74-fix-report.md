# run74 修复报告（#621 猜你喜欢频道名拆分为房名与话题）

- 轮次：run74（2026-12-23 16:2x CST）
- 关联 Issue：[#621](https://github.com/forchain/UShareIPlay/issues/621)
- 分支：`fix/channel-name-split`（基于 `7519b33`；Orca 初始落脚分支 `run74-fix` 未提交任何更改）
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run74-fix`
- 上游只读材料：`docs/patrol/run73-health-report.md`、`docs/patrol/run73-patrol-report.md`

---

## 1. 取证结论

### 1.1 远端日志取证（`ushare-play-103`，只读 `herdr pane run w1:pA`）

1. **【已证实】远端 `config.local.yaml` 未覆盖 `guess_title` / `guess_topic`**
   - 命令：`grep -n "guess_" config.local.yaml || true` → 空输出。
   - 生效选择器来自 `config.yaml:417-418`：
     - `guess_title: '//android.widget.TextView[starts-with(@text, "猜你喜欢")]'`
     - `guess_topic: '//android.widget.TextView[starts-with(@text, "猜你喜欢")]/../android.widget.TextView'`

2. **【已证实】缺陷每天 16:00 定时任务稳定复现**（`12-19`、`12-22`、`12-23` 均出现完全一致的序列）
   - `12-23 16:00` 主日志（`/home/tony/github.com/forchain/logs/UShareIPlay.log`）：
     ```text
     12-23 16:00:07 [D]wait_for_element_clickable:111 - Found clickable element: guess_title
     12-23 16:00:07 [D]wait_for_element:59 - Found  element: guess_topic
     12-23 16:00:08 [I]_guess_radio_trigger:809 - 已进入猜你喜欢电台: 猜你喜欢-沉浸刷歌
     12-23 16:00:26 [I]current_playlist_name:80 - Playlist name set to: 猜你喜欢-沉浸刷歌
     12-23 16:00:26 [I]set_title:1346 - Title 猜你喜欢-沉浸刷歌 queued by system, will be updated soon
     12-23 16:00:27 [I]set_topic:986 - Topic 猜你喜欢 queued by system, will be updated soon
     12-23 16:00:27 [I]execute:386 - Playback started: mode=radio, song=猜你喜欢, requester=Timer
     12-23 16:00:34 [I]_topic_after_success:187 - Topic updated successfully to: 猜你喜欢
     12-23 16:01:40 [I]edit_row:390 - Updating room title: 听歌｜猜你喜欢-沉浸刷歌
     12-23 16:01:43 [I]_title_after_success:216 - Updated current title to: 猜你喜欢-沉浸刷歌
     ```
   - `12-22 16:00` 历史日志（`UShareIPlay_2026-12-23_00-25-43.log:433-489`）完全同形：`_guess_radio_trigger` 打印 `猜你喜欢-沉浸刷歌`，`set_topic` 写入 `猜你喜欢`，`edit_row` 写入 `听歌｜猜你喜欢-沉浸刷歌`。

3. **【已证实】`guess_topic` XPath 的语义分析**
   - `config.yaml:418` 为 `//android.widget.TextView[starts-with(@text, "猜你喜欢")]/../android.widget.TextView`。
   - `../android.widget.TextView` 返回父节点下**全部** `TextView` 子节点（包含 `guess_title` 自身）。当 `guess_title` 是父节点第一个 `TextView` 时，`find_element` 会**命中同一个元素**，即文本同为 `猜你喜欢-沉浸刷歌`。

4. **【未验证】真机实时 dump QQ 音乐卡片可访问性树**
   - 本轮为避免打扰线上 Soul 房间播放，未切前台去 dump QQ 音乐首页 XML；`artifacts/20261223-002618-ed8e4114/` 下仅含 `events.jsonl` 与 `status.json`，无历史 `page_source` 快照。
   - **因此切点采用**：通用分隔符 `" - "`（与 `primary_topic` 一致）+ `config.yaml:417` 已锁定的已知前缀 `"猜你喜欢-"`，无可靠切点时兜底保留完整频道名并取队列首行 `primary_topic`；真机上确认卡片是否还有其他独立副标题 `TextView` 留给下游验收节点。

---

## 2. 根因

1. **`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py:803`（原代码）**
   - `session.room_title = title_element.text or ""` 直接把整串 `猜你喜欢-沉浸刷歌` 写为房名与 `playlist`，导致 Soul 房间名变成 `听歌｜猜你喜欢-沉浸刷歌`（截断）。
2. **`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py:804`（原代码）**
   - `session.topic = self._radio_subtitle_topic(topic_element.text)`。
   - 因 `config.yaml:418` 的 `guess_topic`（`../android.widget.TextView`）命中与 `guess_title` 同一元素，`topic_element.text` 也是 `猜你喜欢-沉浸刷歌`；经 `_radio_subtitle_topic` 按裸 `-` 取首段后得到 `猜你喜欢`（自己切自己的头）。

---

## 3. 修复方式

### 3.1 改动文件

1. `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py`
   - 从 `ushareiplay.modules.playback.domain` 引入 `TOPIC_SEPARATOR`（`" - "`）与 `primary_topic`。
   - 新增常量 `RADIO_GUESS_CHANNEL_PREFIX = "猜你喜欢"`（与 `config.yaml:417` 一致）。
   - 新增纯函数 `_split_guess_radio_channel(raw_title: Optional[str]) -> tuple[str, Optional[str]]`：
     1. 空白返回 `("", None)`。
     2. 若含 `TOPIC_SEPARATOR`（`" - "`），按 `" - "` 拆一次：`(head, tail)` 均为房名与话题（与 `primary_topic` 约定一致）。
     3. 若以已知前缀 `"猜你喜欢-"` 开头且后面有非空场景名，返回 `("猜你喜欢", scene)` —— **仅针对该已知前缀**，不对任意频道名按裸 `-` 拆分，避免切坏 `Lo-Fi 夜行电台`、`R&B 电台` 等。
     4. 其他情况（无可靠切点）返回 `(原样频道名, None)`。
   - `_guess_radio_enter`：不再调用 `self._radio_subtitle_topic(topic_element.text)`，改为 `session.room_title, session.topic = _split_guess_radio_channel(title_element.text)`。
   - `_guess_radio_trigger`：日志补充话题信息（行为触发日志，符合日志静默铁律）。
   - `_guess_radio_collect`：若 `session.topic` 为空（无可靠切点兜底），按 playlist 口径取 `primary_topic(first_line)`（队列首行 `歌名 - 歌手` 拆出歌名），并在触发兜底时打印 INFO 日志。
   - **未动** `_radio_subtitle_topic`、`_daily_radio_collect`、`_favourites_topic`、`primary_topic` 及 `PlaylistSession.adopt` 的既有语义。

2. `tests/test_radio_seam.py`
   - `test_radio_subtitles_keep_their_own_hyphen_convention`：改为直接断言 `QQMusicUIDriver._radio_subtitle_topic("Lo-Fi 夜行") == "Lo"` 及与 `primary_topic` 的区别（原用例借用了 `guess` 通道的旧错误路径）。
   - 新增参数化用例 `test_split_guess_radio_channel`（8 组）：覆盖 `猜你喜欢-沉浸刷歌`、`猜你喜欢 - 沉浸刷歌`、`猜你喜欢-Lo-Fi`、`Lo-Fi 夜行电台`、`R&B 电台`、`每日猜你喜欢`、`猜你喜欢-`、空白字符串。
   - 新增 `test_guess_channel_splits_known_prefix_when_topic_echoes_title`：复现真机 `guess_topic` 回显 `guess_title` 的场景，验证 `title="猜你喜欢"`、`topic="沉浸刷歌"`、`playlist="猜你喜欢"`。
   - 新增 `test_guess_channel_keeps_hyphenated_name_and_falls_back_to_queue_head`：验证 `Lo-Fi 夜行电台` 不被切坏，话题兜底取 `Lo-Fi 夜行` 并输出兜底日志。

---

## 4. 测试证据

| 命令 | 结果 | 耗时 |
|---|---|---|
| `uv run pytest tests/test_radio_seam.py -q` | **41 passed** | `0.77s` |
| `uv run pytest -q` | **3400 passed** | `317.15s (0:05:17)` |

- **【已证实】** 定向测试覆盖目标口径、含裸 `-` 频道名保护、无分隔符兜底日志及 `_daily_radio_collect` / `_radio_subtitle_topic` / `primary_topic` 回归。
- **【已证实】** 全量 3400 个用例全部通过，无回归失败。

---

## 5. 提交列表

- `7e18de0` `fix(playback): 拆分猜你喜欢频道名为房名与话题 (#621)`
- 报告提交：本文件单独提交 `docs: run74 修复报告（#621 频道名拆分）`（见 `git log`）。

---

## 6. 给下游节点的交接说明

- **PR 标题建议**：`fix(playback): 拆分猜你喜欢频道名为房名与话题 (#621)`
- **PR 正文要点**：
  - `Closes #621`
  - 说明根因：`guess_topic` XPath 命中 `guess_title` 自身，原代码把整串写为房名、按裸 `-` 切出 `猜你喜欢` 作为话题。
  - 说明修复：新增纯函数 `_split_guess_radio_channel`，通用按 `" - "` 拆分，已知前缀 `"猜你喜欢-"` 拆出场景名，其余兜底保留完整房名并取队列首行歌名（`primary_topic`）。
  - 注明未修改 `_radio_subtitle_topic`、`primary_topic` 及其他电台口径。
- **真机验收核对项**：
  1. 触发 `/radio guess`（或等待 16:00 定时任务），核对日志出现：
     - `已进入猜你喜欢电台: 猜你喜欢 (话题: 沉浸刷歌)`（或当日实际场景名）
     - `Playlist name set to: 猜你喜欢`
     - `Title 猜你喜欢 queued by system`
     - `Topic 沉浸刷歌 queued by system`
  2. 核对 Soul 房间 UI：
     - 房名显示为 `听歌｜猜你喜欢`（不再是 `听歌｜猜你喜欢-沉浸刷歌`）
     - 话题显示为 `沉浸刷歌`（不再是 `猜你喜欢`）
  3. 顺手确认 QQ 音乐首页「猜你喜欢」卡片是否存在独立于标题的副标题 `TextView`（可选记录，用于后续决定是否收紧 `config.yaml:418`）。

---

## 7. 本轮不修的观察项

1. **`config.yaml:418` 的 `guess_topic` XPath**：`../android.widget.TextView` 会命中父节点下第一个 `TextView`（即 `guess_title` 自身）。本次修复已在 `_guess_radio_enter` 中不再依赖它做拆分；是否从 `config.yaml` 中精简或调整该定位符需真机 XML 确认后再定。
2. **其他电台（`daily`）的副标题兜底口径**：`_daily_radio_enter` 仍保留 `_radio_subtitle_topic(topic_element.text)` 作为队列读不到时的兜底（且 `daily_topic` 在 `config.yaml:420` 也用了 `../android.widget.TextView`）；按 issue #621 边界，本轮未顺手修改。
