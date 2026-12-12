# 巡检修复报告 — run 22（N1）

- 任务：修复 run 22 协调者判定的 `get_playlist_info:590 Playing indicator invisible in playlist playing`
- 工作区：`/Volumes/Data/orca/workspaces/UShareIPlay/run22-fix`
- 基线：`main` @ `9f112c22`
- 分支：`fix/run22-playlist-playing-indicator-stale`
- 日期：2026-12-12
- 范围：仅 N1；未改 adb 授权、在线人数重试或其他巡检项
- 远端日志：`/home/tony/github.com/forchain/logs/UShareIPlay.log`，通过白名单 shell pane `w1:pA` 只读取证，未重启服务、未改远端文件、未部署

## 根因

`get_playlist_info` 先读取 `playlist_current` 与首行歌单元素，再访问它们的 `location` / `size`。点击「全部播放」后 QQ 音乐的 RecyclerView 会重绘；这两个句柄可能在几何读取期间失效，原代码捕获 stale 后直接输出 WARNING，未重新定位。

现场日志与该根因一致：

- 12:00:52，`UShareIPlay.log:351-353` 先出现 `_read_playlist_item:100 - Failed to find singer in playlist`，随后 `get_playlist_info:590` WARNING；同一秒仍读出 5 首。
- 13:00:48，`UShareIPlay.log:668-669` 出现同一 WARNING，仍读出 6 首；`UShareIPlay.log:670-677` 随后返回并继续 `Playback started`。

这表明故障是读取窗口内的 UI 重绘 stale，而不是歌单为空或播放启动失败。

## 改动

`src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py`：

- 抽出 `_scroll_playlist_to_current`（:112），保留原有几何判断、滑动坐标和歌单重读语义。
- 几何读取遇到 `StaleElementReferenceException` 时，按既有 `_read_playlist_items` 的策略只重找一次 `playlist_current` 与 `playlist_item_container`，然后重试几何读取。
- 重找成功时继续正常滑动并重读歌单；重找后仍 stale 时保留已读列表并静默降级，不再输出 `Playing indicator invisible in playlist playing` WARNING。
- 未修改其他 N1 以外的错误、配置、日志或业务路径。

## 验证

新增 `tests/test_qq_music_playlist_info.py` 两个回归用例：

- `test_get_playlist_info_refetches_stale_playing_indicator_without_warning`：首次几何读取 stale，重找后成功，歌单更新、滑动继续且 0 条 WARNING。
- `test_get_playlist_info_skips_still_stale_playing_indicator_without_warning`：重找后仍 stale，保留原歌单、跳过滑动且 0 条 WARNING。

目标测试：

```text
$ uv run pytest tests/test_qq_music_playlist_info.py -q
13 passed in 0.25s
```

相关歌单/播放测试：

```text
$ uv run pytest tests/test_qqmusic_ui_driver.py tests/test_playlist_playback_warning.py tests/test_playlist_command_migration.py tests/test_playback_domain.py -q
70 passed in 2.16s
```

全量测试：

```text
$ uv run pytest -q
3203 passed in 287.41s (0:04:47)
```

取证期间误将 `w1:pB`（服务面板）误判为 shell，导致一条 base64 查询文本被服务发送为房间人工消息（远端日志 `15:19:18 send_message`）。已停止该面板操作；之后仅使用已确认的 `w1:pA` shell pane 读取日志，未重启服务、未改远端文件、未操作房间。

## 残余风险

- 如果 UI 在一次重找后再次重绘，几何定位会静默跳过，本次查询仍返回已读歌单；这与既有逐行 stale 的一次重找策略一致。
- 本次未在真机重放整点歌单命令，验证基于现场日志和自动化回归；后续整点日志应确认该 WARNING 归零。

## 改动文件

- `src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_handler.py`
- `tests/test_qq_music_playlist_info.py`
- `docs/patrol/run22-patrol-report.md`（从主工作区原样复制，§1~§7 未改）
- `docs/patrol/run22-fix-report.md`

## 未解决问题

- 无 N1 未解决项；其他巡检项按协调者判定保持未改。
- 未 push、未开 PR、未合并、未部署，修复保留在本地分支。
