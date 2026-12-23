# run74 部署报告（#621 / PR #622：猜你喜欢频道名拆分）

- Task / Dispatch：`task_04526d5a0c5c` / `ctx_ec0f4a6386b4`
- 关联 Issue：[#621](https://github.com/forchain/UShareIPlay/issues/621)（状态：**CLOSED**，`Closes #621` 合并后自动关闭）
- 被合并 PR：[#622](https://github.com/forchain/UShareIPlay/pull/622)（`fix/channel-name-split` → `main`）
- 上游验收判定：**PASS-with-DEFER / GO**（见 `run74-fix` worktree 的 `docs/patrol/run74-accept-report.md`；A1–A5 PASS，A6 真机端到端原为 DEFER，**本次部署后已真机复核 PASS**）
- 远端目标：`ushare-play-103`（`tony@192.168.8.103`，`/home/tony/github.com/forchain/UShareIPlay`）
- Appium 是否重启：**否**（本次未改动 `appium.sh` 或 Appium 会话代码，Appium 健康运行中，HTTP 200 / `ready:true`，PID `134342` 保持不变）

---

## 1. 合并与 Tag 证据

| 项目 | 值 |
|---|---|
| 合并前 CI 检查 | `mergeStateStatus=CLEAN`，`CI / Test` `COMPLETED` / `SUCCESS`（`2026-12-23T08:36:53Z`，run `51287210952`） |
| PR 正文首行 | `Closes #621` |
| PR 状态 | `MERGED`（`2026-12-23T08:37:16Z`） |
| 合并方式 | `gh pr merge 622 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(playback): 拆分猜你喜欢频道名为房名与话题 (#621)"` |
| Squash 单提交 | `68764d8439e455f7b27de8eb9fc495a17bf40aa5`（`68764d84`，`7519b33..68764d8` 共 **1** 个提交） |
| 三处 SHA 复核 | PR `mergeCommit` == `origin/main` == 本地 `main` == 远端 `HEAD` == `68764d8439e455f7b27de8eb9fc495a17bf40aa5` |
| 远端分支删除 | `fix/channel-name-split` 已由 `--delete-branch` 删除 |
| Tag（CI 自动打） | `v0.361.2`（`PR Tag & Release` run `51288414582` `success`） |
| Issue #621 状态 | `CLOSED`（`2026-12-23T08:37:18Z`，由 `Closes #621` 自动关闭） |
| `gh` 账号复原 | 操作前切至 `forchain`，完成后已切回并经 `gh api user --jq .login` 复核为 `OutlierChainer` |

> 注：本地 `git fetch origin main --tags` 曾因历史遗留同名旧 tag（`v0.263.2` 等）退出码为 1，不影响 `origin/main` 与 `v0.361.2`；随后已单独完成 `git pull --ff-only origin main` 及 `gh auth switch -h github.com -u OutlierChainer`。

---

## 2. 新代码到位复核

- 远端 `git fetch origin && git pull --ff-only origin main`：`FETCH_RC=0`、`PULL_RC=0`、`8c066ab6` → `68764d84`（`v0.361.2`）。
- `grep -n "_split_guess_radio_channel" src/ushareiplay/adapters/outbound/appium/qq_music/qq_music_ui_driver.py`（`GREP_RC=0`）：
  ```text
  252:def _split_guess_radio_channel(raw_title: Optional[str]) -> tuple[str, Optional[str]]:
  840:        session.room_title, session.topic = _split_guess_radio_channel(title_element.text)
  ```

---

## 3. 新旧 PID 对比与重启时间线

| 时间（+08:00） | 动作 | 结果 |
|---|---|---|
| `16:36:29` | 部署前快照 `pre` | `HEAD=8c066ab6`，旧 SharePlay 存活，Appium 200 ready，双 adb 在线 |
| `16:37:16` | squash 合并 PR #622 | 单提交 `68764d84`，#621 自动关闭，CI 自动打 tag `v0.361.2` |
| `16:38:07` | 远端 `w1:p9` 执行 `git fetch origin && git pull --ff-only origin main` | `8c066ab6` → `68764d84`（`v0.361.2`），`FETCH_RC=0`、`PULL_RC=0` |
| `16:38:28` | 远端 `w1:p9` 执行 `kill -TERM 662293 662290 662260` | `ALL_EXITED_AT_SEC=1`，未使用 `kill -9` |
| `16:38:42` | SharePlay 服务面板 `w1:pB` 执行 `bash ./run.sh` | 新进程启动，前置健康检查通过 |
| `16:40:03` | 部署后快照 `post1` | 新 PIDs 存活，`InChatReady`，`logger_ok=2`，`W/E/C/TB=0`，events `10/10 INFO` |
| `16:40:13` | `w1:pB` 注入静默命令 `/radio guess`（A6 复核） | `16:40:27` 拆出房名 `猜你喜欢` / 话题 `沉浸刷歌`，`16:40:46` 更新话题，`16:41:52` 更新房名 |
| `16:41:53` | 部署后快照 `post2` | `InChatReady`，`W=0 E=0 TB=0`（`C=1` 为 `/radio guess` 控制台输入），events `115/115 INFO` |
| `16:43:13` | 部署后快照 `post3` | `InChatReady`，`W=0 E=0 TB=0 C=1`，events `254/254 INFO`，`state.ready` gap `1–2s` |

### 进程对比

| 角色 | 部署前 PID / 启动时间 | 部署后 PID / 启动时间 | 说明 |
|---|---|---|---|
| `bash ./run.sh` | `662260` / `Dec 23 00:26:15` | `1012413` / `Dec 23 16:38:42` | 已重启 |
| `uv run ushareiplay` | `662290` / `Dec 23 00:26:16` | `1012442` / `Dec 23 16:38:42` | 已重启 |
| `.venv/bin/python3 .../ushareiplay` | `662293` / `Dec 23 00:26:16` | `1012445` / `Dec 23 16:38:42` | 已重启 |
| `node /usr/local/bin/appium` | `134342` / `Dec 22 00:14:05` | `134342` / `Dec 22 00:14:05` | 未重启 |
| `[watchdogd]` | `66` / `Jun 17 02:07:04` | `66` / `Jun 17 02:07:04` | 持续存活 |
| `adb ... uiautomator2.server.test` | `662369` / `Dec 23 00:26:20` | `1012502` / `Dec 23 16:38:46` | Appium 随新会话重建 |

---

## 4. 部署前后快照对比表

| 指标 | 部署前 (`pre` / `16:36:29`) | `post1` (`16:40:03`) | `post2` (`16:41:53`) | `post3` (`16:43:13`) |
|---|---|---|---|---|
| HEAD / Tag | `8c066ab6` / `NONE` | `68764d84` / `v0.361.2` | `68764d84` / `v0.361.2` | `68764d84` / `v0.361.2` |
| `git status --short` | `?? 200`, `?? 260`, `?? 300` | 同左（原样保留） | 同左（原样保留） | 同左（原样保留） |
| Appium `/status` | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) |
| `adb devices` | `emulator-5554` + `note9:5555` 双 `device` | 双 `device` | 双 `device` | 双 `device` |
| `room_state.json` sha256 | `71a68c27...212fc5` | 同左 | 同左 | 同左 |
| 主日志行数 / 字节 | `5015` / `447166` | `122` / `9849`（启动轮转） | `208` / `16668` | `218` / `17616` |
| 日志 `W/E/C/TB` | 全量 `29/5/57/0`（尾 2000 行 `5/2/20/0`） | `0/0/0/0` | `0/0/1/0`（`C=1` 为 `/radio guess`） | `0/0/1/0`（`C=1` 为 `/radio guess`） |
| `Application stopped` | `0` | `0` | `0` | `0` |
| `logger 设置完成` | `2` | `2` | `2` | `2` |
| `status.json` `run_id` | `20261223-002618-ed8e4114` | `20261223-163844-7e82d1bb` | `20261223-163844-7e82d1bb` | `20261223-163844-7e82d1bb` |
| `soul_ui_state` | `InChatReady` | `InChatReady` | `InChatReady` | `InChatReady` |
| `anchors` | `message_content`, `input_box_entry` | `message_content`, `input_box_entry` | `message_content`, `input_box_entry` | `message_content`, `input_box_entry` |
| `ui_lock` / `queue_size` | `unlocked` / `0` | `unlocked` / `1`（处理 `seat`） | `unlocked` / `0` | `unlocked` / `0` |
| `party_id` (curr / target) | `FM15321640` / `FM15321640` | `FM15321640` / `FM15321640` | `FM15321640` / `FM15321640` | `FM15321640` / `FM15321640` |
| `timers_running` | `true` | `true` | `true` | `true` |
| `events.jsonl` 总数 / 非 INFO | `95596` / `0` | `10` / `0` | `115` / `0` | `254` / `0` |
| `state.ready` 次数 / 最近间隔 | `31654` / `[1,2,2,1,2]s` | `1` / — | `32` / `[2,1,2,1,2]s` | `78` / `[1,2,1,2,2]s` |

---

## 5. A6 真机复核（部署后执行 `/radio guess`）

- 投递方式：向 SharePlay 服务面板 `w1:pB` 投递静默前缀命令 `/radio guess`（未使用 `:` 公屏前缀）。
- 判定：**PASS**（房名 = `猜你喜欢` / Soul 房间显示 `听歌｜猜你喜欢`，话题 = `沉浸刷歌`，无新增 W/E/Traceback）。
- 实测日志原文（`UShareIPlay.log`）：
  ```text
  127:12-23 16:40:13 [C]_console_input:183 - /radio guess
  148:12-23 16:40:27 [I]_guess_radio_trigger:846 - 已进入猜你喜欢电台: 猜你喜欢 (话题: 沉浸刷歌)
  155:12-23 16:40:36 [I]current_playlist_name:80 - Playlist name set to: 猜你喜欢
  158:12-23 16:40:37 [I]set_topic:986 - Topic 沉浸刷歌 queued by system, will be updated soon
  179:12-23 16:40:46 [I]send_message:206 - Entered message (attempt 1): Updating topic to 沉浸刷歌
  187:12-23 16:40:52 [I]dispatch_intake:389 - Own message skipped, not dispatched: souler[Joyer]说：Updating topic to 沉浸刷歌
  202:12-23 16:41:49 [I]edit_row:390 - Updating room title: 听歌｜猜你喜欢
  205:12-23 16:41:52 [I]_title_after_success:216 - Updated current title to: 猜你喜欢
  ```

---

## 6. 异常与未验证项

- **异常（非阻塞）**：本地 `git fetch origin main --tags` 因历史遗留同名旧 tag（`v0.263.2` 等）退出码 1，未影响 `origin/main` 同步与 `v0.361.2`；远端 `git fetch origin` 与 `git pull --ff-only origin main` 均为 `RC=0`。
- **未验证项**：无（上游验收报告唯一的 DEFER 项 A6 已在本次部署后真机实测通过；`config.local.yaml`、`data/room_state.json` 与 `?? 200/260/300` 均保持原样）。

---

## 7. 部署命令清单

1. 本地合并与同步：
   - `gh pr view 622 --repo forchain/UShareIPlay --json mergeStateStatus,statusCheckRollup`
   - `gh auth switch -h github.com -u forchain`
   - `gh pr merge 622 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(playback): 拆分猜你喜欢频道名为房名与话题 (#621)"`
   - `gh pr view 622 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,headRefName`
   - `gh issue view 621 --repo forchain/UShareIPlay --json state,closedAt`
   - `git pull --ff-only origin main`
   - `gh auth switch -h github.com -u OutlierChainer && gh api user --jq .login`
2. 远端 herdr（`ushare-play-103`，仅用 `pane list/read/run/wait-output`）：
   - `w1:p9`（仓库 shell）：`/tmp/run74_deploy_snap.sh pre` → `/tmp/run74_deploy_snap_pre.out`
   - `w1:p9`：`/tmp/run74_deploy_pull.sh` → `/tmp/run74_deploy_pull.out`
   - `w1:p9`：`/tmp/run74_deploy_stop.sh` → `/tmp/run74_deploy_stop.out`
   - `w1:pB`（SharePlay 服务面板）：`bash ./run.sh`
   - `w1:p9`：`/tmp/run74_deploy_snap.sh post1` → `/tmp/run74_deploy_snap_post1.out`
   - `w1:pB`：`/radio guess`（静默前缀，A6 复核）
   - `w1:pA`（仓库 shell）：`grep -nE '...' /home/tony/github.com/forchain/logs/UShareIPlay.log`
   - `w1:p9`：`/tmp/run74_deploy_snap.sh post2` → `/tmp/run74_deploy_snap_post2.out`
   - `w1:p9`：`/tmp/run74_deploy_snap.sh post3` → `/tmp/run74_deploy_snap_post3.out`
