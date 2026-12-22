# run71 部署报告：PR #617 squash 合并与远端复核

- 时间：2026-12-22 10:03–10:10 CST
- 远端：`tony@192.168.8.103`，herdr machine `ushare-play-103`
- 远端仓库：`/home/tony/github.com/forchain/UShareIPlay`
- PR：[forchain/UShareIPlay#617](https://github.com/forchain/UShareIPlay/pull/617)

## 结论

PR #617 已获授权并以 GitHub squash merge 合并到 `main`，产出单个提交 `2fac9ac031d5e645a78c6d7e16edc76a7cbffe3c`。本轮 PR 为纯 docs 变更 → 走情况 2：仅 fast-forward + 部署后复核，未重启任何服务。

## 合并证据

| 项 | 结果 |
|---|---|
| 合并前 PR 状态 | OPEN、MERGEABLE；PR 分支 3 个提交：`81e2e7f`、`8f8d442`、`49217a2` |
| 合并方式 | `gh pr merge 617 --squash --delete-branch` |
| squash 标题 | `docs: 对齐 ADR-0014 OpenSpec 任务进度并归档 run71 巡检与 ADB 恢复验收报告` |
| 新 merge commit | `2fac9ac031d5e645a78c6d7e16edc76a7cbffe3c` |
| merge commit parent | `99e3e1f3d9248917cdfbff43659af874b3af82ad` |
| 3→1 核对 | `git rev-list --count 99e3e1f..2fac9ac` = `1` |
| 远端 tag | `v0.358.3` 指向新 HEAD |
| PR 状态 | `MERGED`，`mergedAt=2026-12-22T02:03:35Z` |
| #610 | `CLOSED`，由 PR 正文 `Closes #610` 自动关闭 |
| #615 | `OPEN`，本节点未关闭，留给收尾节点 |

GitHub 操作前切换到 `forchain`，合并与核对完成后切回 `OutlierChainer`；最终 `gh auth status` 显示 `OutlierChainer` 为 active account。

## 部署前后

部署前快照 `/tmp/run71_deploy_snap.out`：10:06:26–10:06:31 CST。部署后快照分别为 `/tmp/run71_deploy_post1.out`（10:07:37–10:07:42）和 `/tmp/run71_deploy_post2.out`（10:08:48–10:08:53），间隔 71 秒；细项复核至 10:10:38。

| 项 | 部署前 | 部署后 | 判定 |
|---|---|---|---|
| HEAD / 分支 | `99e3e1f3…` / `main` | `2fac9ac0…` / `main` | fast-forward 成功 |
| 拉取 | — | `FETCH_RC=0`、`PULL_RC=0` | 成功 |
| 远端工作区 | 仅 `?? 200`、`?? 260`、`?? 300` | 同样仅这 3 项 | 遗留物未改动 |
| tag | 旧 HEAD 无 tag | `v0.358.3` | CI tag 已存在，未手工造 tag |
| SharePlay PID | `133784/133811/133814`，起于 00:12:28/29 | 同 | 未重启 |
| Appium 主脚本 | `134280`，起于 00:13:50 | 同 | 未重启 |
| 看门狗 / Appium node | `134341/134342`，起于 00:14:05 | 同；10:10:23 仍有 `sleep 30` 子进程 | 看门狗存活 |
| Appium | HTTP 200，`ready:true`，v2.13.1 | HTTP 200，`ready:true`，v2.13.1 | 正常 |
| adb | `emulator-5554` + `goldens-galaxy-note9.tail70818.ts.net:5555`，探活 rc=0 | 同，探活 rc=0（54–95 ms） | 双设备在线 |
| 主日志 | 2,631 行 / 244,113 B，mtime 09:56:29 | 快照 1/2 同；10:10:14 为 2,632 行 / 244,253 B | 持续运行，非重启增长 |
| events | 58,684：INFO 58,672 / WARNING 4 / ERROR 8 | 快照 1：58,816；快照 2：58,951；历史 W/E 未增加 | 拉取后新增 408 条全 INFO |
| `Application stopped` | 0 | 0 | 正常 |
| `logger 设置完成` | — | 2 | 正常 |

### 部署后状态

10:10:38 CST 的 `artifacts/20261222-002012-de498bfc/status.json`：

- `foreground_app=Soul`，`soul_ui_state=InChatReady`
- `anchors=["message_content", "input_box_entry"]`
- `ui_lock=unlocked`，`queue_size=0`
- `party_id_current=FM15321640`、`party_id_target=FM15321640`
- `timers_running=True`

从拉取完成时间 10:06:58 起流式读取当前 events 文件：408 条，`INFO=408`、`WARNING=0`、`ERROR=0`，时间范围 10:06:58–10:10:38。当前 events 文件累计的 4 条 WARNING/8 条 ERROR 均早于本次部署，未在部署后增加。主日志累计计数为 `Traceback=0`、`adb-watchdog=0`、`repair start/ok/failed=0`。

## 部署命令清单

1. `gh auth switch -h github.com -u forchain`
2. `gh pr merge 617 --repo forchain/UShareIPlay --squash --delete-branch --subject "docs: 对齐 ADR-0014 OpenSpec 任务进度并归档 run71 巡检与 ADB 恢复验收报告"`
3. `gh auth switch -h github.com -u OutlierChainer`
4. 本地 `git fetch origin main`、`git merge --ff-only origin/main`
5. 在 herdr `w1:pA` 仓库 shell 通过 base64 上传并执行 `/tmp/run71_deploy_snap.sh`
6. 在同一仓库 shell 通过 base64 上传并执行 `/tmp/run71_deploy_pull.sh`：`git fetch origin` + `git pull --ff-only origin main`
7. 在同一仓库 shell 运行两次部署后快照，并通过 base64 上传/执行细项复核脚本

所有远端操作仅使用 `herdr --machine ushare-play-103 pane list/read/run/process-info/wait-output`；每次注入前均重新核对 `w1:pA` 为仓库 shell。未向 `./appium.sh`、`./run.sh`、`tail -f`、`sqlite_web` 或无关 workspace 注入命令，未执行 kill、restart、adb disconnect/connect、reset、clean 或 stash。

## 异常与未验证项

- 首次快照上传使用了 `B64='…'; herdr ... pane run w1:pA bash -lc 'echo "$B64" | base64 -d > /tmp/run71_deploy_snap.sh && ...'`。`B64` 只存在于本地 shell，而单引号使 `$B64` 原样传到远端；远端未定义该变量，因此 `echo` 输出为空、base64 解码得到空脚本，空脚本仍是合法 shell，故命令返回 `RUN_RC=0`，但 `/tmp/run71_deploy_snap.out` 没有快照内容。
- 该次失败尝试的所有快照项均视为「未取到」，没有用于部署判定；随后改用不经 `bash -lc` 的单条字面命令 `echo '<base64>' | base64 -d > /tmp/run71_deploy_snap.sh && chmod +x /tmp/run71_deploy_snap.sh && /tmp/run71_deploy_snap.sh > /tmp/run71_deploy_snap.out 2>&1` 补跑。补跑后核对远端脚本为 3,162 bytes、输出为 51,974 bytes，并取得完整正式快照（10:06:26–10:06:31），其中 HEAD、PID、Appium、adb、日志、room_state、status.json、events 和看门狗项均已取到；因此没有残留缺失项影响报告。
- 远端历史 events/日志累计仍包含部署前的 WARNING/ERROR；本报告已按拉取时间切分，部署后新增 events 全为 INFO。
- PR 为纯文档变更，未重启服务，也未执行新的真机破坏性动作；#615 的后续验收/关闭/清理由收尾节点负责。
