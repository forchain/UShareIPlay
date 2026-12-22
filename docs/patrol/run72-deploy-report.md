# run72 部署报告（#618 / PR #619：控制台中文退格只删半个字符）

- Run id：`run_72cjkfix`
- Task / Dispatch：`task_c55718a113c8` / `ctx_0db618cac4a1`
- 关联 Issue：[#618](https://github.com/forchain/UShareIPlay/issues/618)（状态：**CLOSED**，`Closes #618` 合并后自动关闭）
- 被合并 PR：[#619](https://github.com/forchain/UShareIPlay/pull/619)（`fix/cjk-console-backspace-delete` → `main`）
- 上游验收判定：**PASS / GO**（见 `docs/patrol/run72-accept-report.md`）
- 远端目标：`ushare-play-103`（`tony@192.168.8.103`，`/home/tony/github.com/forchain/UShareIPlay`）
- Appium 是否重启：**否**（健康运行中，HTTP 200 / `ready:true`，PID `134342` 保持不变）

---

## 1. 合并与 Tag 证据

| 项目 | 值 |
|---|---|
| PR 状态 | `MERGED`（`2026-12-22T07:10:55Z`） |
| 合并方式 | `gh pr merge 619 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(console): 导入 readline 使控制台退格按整字删除中文（#618）"` |
| Squash 单提交 | `ac66fe3d38546287827a52325ff95f3e1428ac1c`（`ac66fe3d`） |
| 远端分支删除 | `fix/cjk-console-backspace-delete` 已删除 |
| Tag（CI 自动打） | `v0.359.2`（exact match） |
| Issue #618 状态 | `CLOSED`（`2026-12-22T07:10:56Z`，由 `Closes #618` 自动关闭） |
| 本地 `main` 同步 | `76e852c..ac66fe3` fast-forward 完成 |
| `gh` 账号复原 | 操作时切至 `forchain`，完成后已切回 `OutlierChainer` |

---

## 2. 新代码到位与远端解释器 `readline` 复核

- 远端 `git fetch origin && git pull --ff-only origin main`：`FETCH_RC=0`、`PULL_RC=0`、`2fac9ac0` (`v0.358.3`) → `ac66fe3d` (`v0.359.2`)。
- `grep -n "readline" /home/tony/github.com/forchain/UShareIPlay/src/ushareiplay/bootstrap/runtime_loop.py`：
  ```text
  147:            import readline  # noqa: F401
  GREP_RC=0
  ```
- 远端服务实际解释器 `.venv/bin/python3` 复核输出：
  ```text
  VENV_READLINE_OK 3.13.6 has_doc=True backend=Importing this module enables command line editing using libedit readline.
  ```
  > 注：uv 托管的远端 `.venv/bin/python3`（3.13.6）使用 **libedit readline**（内建模块，无 `__file__` 属性），与本地 macOS 验收环境（Python 3.13 + libedit）一致；不会走 `except ImportError: pass` 回退分支。

---

## 3. 新旧 PID 对比与重启时间线

| 时间（+08:00） | 动作 | 结果 |
|---|---|---|
| `15:11:25` | 部署前快照 `pre` | `HEAD=2fac9ac0`（`v0.358.3`），旧 SharePlay 存活，Appium 200 ready，双 adb 在线 |
| `15:11:44` | `git fetch` + `git pull --ff-only origin main` | `2fac9ac0` → `ac66fe3d`（`v0.359.2`），`FETCH_RC=0`、`PULL_RC=0`，`grep readline` 命中第 147 行 |
| `15:12:07` | 仓库 shell `w1:p9` 发送 `kill -TERM 133814 133811 133784` | 1 秒内全部正常退出，未使用 `kill -9` |
| `15:12:32` | SharePlay 服务面板 `w1:pB` 执行 `bash ./run.sh` | 新进程启动，控制台输入线程 `15:12:44` 启动，`15:12:45` 验证房间 `FM15321640` |
| `15:13:03` | 部署后快照 `post1` | 新 PIDs 存活，启动扫描进行中，`logger` 轮转，events `3/3 INFO` |
| `15:14:34` | 部署后快照 `post2`（+1m31s） | `status.json` 收敛 `InChatReady`，`logger_ok=2`，`W/E/C/TB=0`，events `55/55 INFO` |
| `15:15:50` | 部署后快照 `post3`（+1m16s） | `status.json` 持续 `InChatReady`，`W/E/C/TB=0`，events `193/193 INFO`，`state.ready` gap `1–2s` |

### 进程对比

| 角色 | 部署前 PID / 启动时间 | 部署后 PID / 启动时间 | 说明 |
|---|---|---|---|
| `bash ./run.sh` | `133784` / `Dec 22 00:12:28` | `462167` / `Dec 22 15:12:32` | 已重启 |
| `uv run ushareiplay` | `133811` / `Dec 22 00:12:29` | `462198` / `Dec 22 15:12:33` | 已重启 |
| `.venv/bin/python3 .../ushareiplay` | `133814` / `Dec 22 00:12:29` | `462201` / `Dec 22 15:12:33` | 已重启 |
| `node /usr/local/bin/appium` | `134342` / `Dec 22 00:14:05` | `134342` / `Dec 22 00:14:05` | 未重启 |
| `[watchdogd]` | `66` / `Jun 17 02:07:04` | `66` / `Jun 17 02:07:04` | 持续存活 |
| `adb ... uiautomator2.server.test` | `343223` / `Dec 22 09:46:54` | `462270` / `Dec 22 15:12:37` | Appium 随新会话重建 |

---

## 4. 部署前后快照对比表

| 指标 | 部署前 (`pre` / `15:11:25`) | `post1` (`15:13:03`) | `post2` (`15:14:34`) | `post3` (`15:15:50`) |
|---|---|---|---|---|
| HEAD / Tag | `2fac9ac0` / `v0.358.3` | `ac66fe3d` / `v0.359.2` | `ac66fe3d` / `v0.359.2` | `ac66fe3d` / `v0.359.2` |
| `git status --short` | `?? 200`, `?? 260`, `?? 300` | 同左（原样保留） | 同左（原样保留） | 同左（原样保留） |
| Appium `/status` | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) | HTTP 200 `ready:true` (`2.13.1`) |
| `adb devices` | `emulator-5554` + `note9:5555` 双 `device` | 双 `device` | 双 `device` | 双 `device` |
| `room_state.json` sha256 | `71a68c27...212fc5` | 同左 | 同左 | 同左 |
| 主日志行数 / 字节 | `5143` / `478592` | `89` / `6801`（启动轮转） | `152` / `12345` | `152` / `12345` |
| 新日志 `W/E/C/TB` | 尾 2000 行 `W=3 E=1 C=16 TB=0` | `W=0 E=0 C=0 TB=0` | `W=0 E=0 C=0 TB=0` | `W=0 E=0 C=0 TB=0` |
| `Application stopped` | `0` | `0` | `0` | `0` |
| `logger 设置完成` | — | 启动中 | `2` | `2` |
| `status.json` `run_id` | `20261222-002012-de498bfc` | `20261222-151235-84522bd7`（初始化中） | `20261222-151235-84522bd7` | `20261222-151235-84522bd7` |
| `soul_ui_state` | `InChatReady` | 初始化中（MISSING） | `InChatReady` | `InChatReady` |
| `anchors` | `message_content`, `input_box_entry` | — | `message_content`, `input_box_entry` | `message_content`, `input_box_entry` |
| `ui_lock` / `queue_size` | `unlocked` / `0` | — | `unlocked` / `0` | `unlocked` / `0` |
| `party_id` (curr / target) | `FM15321640` / `FM15321640` | — | `FM15321640` / `FM15321640` | `FM15321640` / `FM15321640` |
| `events.jsonl` 总数 / 非 INFO | `89093` / `E=8, W=4` | `3` / `0` | `55` / `0` | `193` / `0` |
| `state.ready` 次数 / 最近间隔 | `29494` / `1–2s` | `0` / — | `15` / `[2,2,1,2,1]s` | `61` / `[2,1,2,2,2]s` |

---

## 5. 异常与未验证项

- **异常（非阻塞）**：首次复核 `.venv/bin/python3` 时打印 `readline.__file__` 抛出 `AttributeError`（因 uv Python 3.13.6 的 `readline` 为内建模块无 `__file__`）；改用 `readline.__doc__` 复核后通过，确认为 `libedit readline`。
- **未验证项（DEFER，不得省略）**：
  1. **生产服务面板内人工输入中文 + 退格的实机观感复核**：按铁约束禁止 agent 向运行中服务面板 `w1:pB` 注入文本（避免 stdin 转发进 Soul 房间触发 run22 事故）。新构建的 `readline` 代码到位、远端解释器可正常导入且新 PID 已运行，但真实面板内人工敲击中文与退格键的体验需由人工最终复核。
  2. **无独立应用级 watchdog 进程**：当前主机可见系统级 `[watchdogd]`（PID `66`）在重启前后均存活；未发现额外的 UShareIPlay 看门狗守护进程。

---

## 6. 部署命令清单

1. 本地合并与同步：
   - `gh auth switch -h github.com -u forchain`
   - `gh pr merge 619 --repo forchain/UShareIPlay --squash --delete-branch --subject "fix(console): 导入 readline 使控制台退格按整字删除中文（#618）"`
   - `gh pr view 619 --repo forchain/UShareIPlay --json state,mergedAt,mergeCommit,headRefName`
   - `gh issue view 618 --repo forchain/UShareIPlay --json state,closedAt`
   - `git fetch origin main && git pull --ff-only origin main`
   - `gh auth switch -h github.com -u OutlierChainer`
2. 远端 herdr（`ushare-play-103`，仅用 `pane list/read/run`）：
   - `w1:p9`（仓库 shell）：`/tmp/run72_deploy_snap.sh pre` → `/tmp/run72_deploy_snap_pre.out`
   - `w1:p9`：`/tmp/run72_deploy_pull.sh` → `/tmp/run72_deploy_pull.out`
   - `w1:p9`：`/tmp/run72_deploy_stop.sh` → `/tmp/run72_deploy_stop.out`
   - `w1:pB`（SharePlay 服务面板）：`bash ./run.sh`
   - `w1:p9`：`.venv/bin/python3 -c "import readline, sys; ..."` → `/tmp/run72_venv_readline.out`
   - `w1:p9`：`/tmp/run72_deploy_post_snap.sh post1|post2|post3` → `/tmp/run72_deploy_snap_post*.out`
