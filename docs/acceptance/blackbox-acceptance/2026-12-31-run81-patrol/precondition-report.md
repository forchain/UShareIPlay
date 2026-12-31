# Precondition Report — run81 巡检（2026-12-31）

## Check Time
- Local: `2026-12-31T09:12:26+08:00`
- Remote: `Thu Dec 31 09:14 CST 2026`

## Remote Service Status (`ushare-play-103`)
| 项目 | 检查结果 | 结论 |
| --- | --- | --- |
| `w1:p1` (`./appium.sh`) | PID `3090364`/`3090374`（启动 `Sun Dec 27 17:56:05`，运行时长 `3d 15h 18m`）；子进程 `node /usr/local/bin/appium` PID `691194`（启动 `Thu Dec 31 06:10:07`，运行时长 `3h 04m`） | **运行中** |
| Appium HTTP `/status` | `{"value":{"ready":true,"message":"The server is ready to accept new connections","build":{"version":"2.13.1"}}}` | **就绪** |
| `w1:pB` (`./run.sh`) | PID `306912`（启动 `Wed Dec 30 11:59:43`，运行时长 `21h 14m`）；子进程 `uv run ushareiplay` (`306942`)、`ushareiplay` (`306945`) | **运行中** |
| `adb devices -l` | `emulator-5554` (`device`, `transport_id:1`)；`goldens-galaxy-note9.tail70818.ts.net:5555` (`device`, `transport_id:92`) | **在线（Note9 已重连多次）** |
| 实时业务推进 (`w1:pB`) | `12-31 09:02:33` 标题更新成功 `O Station`；`09:05:46..58` 自动切老歌并播放 `墙纸`；`09:10:03..08` 自动切老歌并播放 `Still Gonna Be` | **健康推进** |

## Log Files Covering 24h Window (`12-30 09:00:00 ~ 12-31 09:15:00`)
| 文件 | 总行数 | 时间范围 | 窗内行数 | 窗内 W/E/C |
| --- | --- | --- | --- | --- |
| `UShareIPlay_2026-12-30_09-17-09.log` | 708 | `12-30 08:46:56 .. 12-30 09:17:09` | 217 | 16 |
| `UShareIPlay_2026-12-30_11-59-41.log` | 2,141 | `12-30 09:17:45 .. 12-30 11:59:41` | 2,044 | 45 |
| `UShareIPlay.log` | 8,943 | `12-30 11:59:54 .. 12-31 09:10:08` | 8,333 | 223 |

- 汇总：`W=117`、`E=19`、`C=148`（C 级主要为上下线与 `/info` 业务记录，非故障）、`Traceback=0`。
- 是否触发停机恢复：**否**（`w1:p1` 与 `w1:pB` 均存活且健康，未执行重启）。
