# Precondition Report — run74

- `skill_id`: `blackbox-acceptance-gate`
- `timestamp`: `2026-12-23T16:32:24+08:00`
- `precheck_status`: `passed`

| 依赖 | 探针命令 | 实测结果 | 状态 |
|---|---|---|---|
| 本地 pytest 环境 | `.venv/bin/pytest -q tests/test_radio_seam.py` | `41 passed in 0.75s` | passed |
| GitHub PR #622 | `gh pr view fix/channel-name-split` | OPEN, head `6519fa68a71ba0c7b37de88111c9215e5e74c40c` | passed |
| 远端 herdr 通道 | `herdr --machine ushare-play-103 pane list` | 9 个面板在线，含 `w1:pB` (`bash ./run.sh`)、`w1:p9` (shell) | passed |
| 远端 Appium | `curl -sS -m 5 http://127.0.0.1:4723/status` | HTTP 200, `ready:true`, version `2.13.1` | passed |
| 远端 ADB 双设备 | `adb devices` | `emulator-5554 device` + `goldens-galaxy-note9.tail70818.ts.net:5555 device` | passed |
| 远端日志与制品 | `/home/tony/github.com/forchain/logs/UShareIPlay.log` & `artifacts/20261223-002618-ed8e4114/` | 可读，`status.json` `InChatReady`，`events.jsonl` 可流式读取 | passed |
| 远端代码版本核查 | `git rev-parse --short HEAD` | `8c066ab6` (`main`) — **未部署 PR #622**（仅阻断 A6 部署后复核，已按规程 DEFER） | noted |
