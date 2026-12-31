# Testing Checklist — run81 巡检（2026-12-31）

| 用例 | 对应验收项 | 验证方式 | 结果 | 备注 |
| --- | --- | --- | --- | --- |
| TC-001 | AC-001 | `herdr pane process-info` 查 `w1:p1`、`w1:pB` | PASS | 进程均存活 |
| TC-002 | AC-001 | `curl -s http://192.168.8.103:4723/status` | PASS | `ready: true`, Appium `2.13.1` |
| TC-003 | AC-001 | `pane read w1:p1/w1:pB` + `adb devices -l` | PASS | Note9 `device` (`transport_id:92`)，业务持续切歌/更新标题 |
| TC-004 | AC-002 | 跨 3 个日志文件统计 A 类事件并交叉比对 `ps -o pid,lstart` | PASS | 4 次夜间断链窗 + Appium `06:10:07` 重启秒级吻合 |
| TC-005 | AC-002 | 对照 `appium.sh` 与 `docs/adr/0014-adb-endpoint-ownership-and-transport-recovery.md` | PASS | 符合分层边界，无需改代码 |
| TC-006 | AC-003 | 提取全部 10 次 `Search entry not found` 上下文 + 读 `navigation.py`、`qq_music_handler.py` | PASS | 定位到 `home_nav` 误判代码缺陷（DEF-81-1） |
| TC-007 | AC-004 | 提取 3 次 `already in seat` ERROR 与 14 次 `No occupant` WARNING 上下文 + 读 `use_cases.py` | PASS | 定位到日志级别/幂等分支缺陷（DEF-81-2） |
| TC-008 | AC-005 | 统计 D 类低频事件发生频次与上下文 | PASS | 均属可接受低频噪声/兜底探针，无需建 issue |
| TC-009 | AC-006 | 确认无源码改动、无 PR、无部署、无远端文件变更 | PASS | 仅写入本目录 4 份巡检文档（`/tmp/r81*` 仅远端临时只读分析输出） |
