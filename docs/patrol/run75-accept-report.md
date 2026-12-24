# UShareIPlay run75 验收报告（PR #624：连续重连指数退避与重复失败诊断日志去重）

- **Run / 轮次**：`run_5da30fde05a1` / run75（2026-12-24）
- **Task / Dispatch**：`task_678bc5fa6352` / `ctx_b48676e18261`
- **被验 PR**：[#624](https://github.com/forchain/UShareIPlay/pull/624)（`fix/appium-reinit-backoff-log-dedup` @ `98991c9`，修复提交 `374fe98`，基线 `3081bc5`）
- **验收目录**：[`docs/acceptance/blackbox-acceptance/2026-12-24-run75-patrol/`](../acceptance/blackbox-acceptance/2026-12-24-run75-patrol/)
- **总体判定**：**PASS-with-DEFER**
- **合并与部署建议**：**GO**（可合并 PR #624 并部署到 `ushare-play-103`）

---

## 1. 逐条验收项结果

| 编号 | 验收项 | 判定 | 证据性质 | 关键结果 |
|---|---|---|---|---|
| AC-001 | `appium.sh` 启动链路（`adb connect` & ADR-0014 非阻塞） | **PASS** | 已证实 | `appium.sh:222-224` 明确执行 `adb_connect_once`，失败不阻塞启动（符合 ADR-0014 / PR #616）；远端 Note9 处于 `device`（`transport_id:62`）；47/47 pytest 通过 |
| AC-002 | 周期性 `_init_driver:474` ERROR 修复验证 | **PASS（离线+恢复后） / DEFER（真机长停机）** | 离线已证实 / 真机未验证 | 故障窗 `05:49:14..09:17:43` 共 510 次（`474=500`, `492=10`，尾段锁定 ~25s）；恢复后 `09:18:17..09:47:45`（29.5m）= **`0`**。离线模拟 12,437s 停机：重试 `506 → 109`（**-78.5%**，封顶 120s，恢复清零）；500 次重复失败日志 → `1 ERROR + 1 汇总 INFO + 1 新签名 ERROR`。**该缺陷难复现，修复路径未被真机演练**（远端仍跑 `3081bc5` 且不人为关停生产 Appium） |
| AC-003 | `status.json` 恢复与健康态 | **PASS** | 已证实 | `artifacts/20261223-212900-1f3d8d2d/status.json` 持续更新：`InChatReady`、双锚点 `["message_content","input_box_entry"]`、`ui_lock: unlocked`、`queue_size: 0`、`FM15321640`、`timers_running: true`（根目录 `./status.json` 为 `False`，符合当前目录约定） |
| AC-004 | 基础功能冒烟 | **PASS** | 已证实 | SharePlay `1114429/1114463/1114466` + Appium `1354236/1354252/1354254`（`HTTP=200`, `ready: true`, `2.13.1`）；`chat.log` `09:40:17` AI 正常回复；`09:41:28..29` `/skip` 成功切歌；全部 7 类 `ui_lock` **100% 配平** |
| AC-005 | 双快照（≥5 分钟）连续推进 | **PASS** | 已证实 | Snap1 (`09:42:12`) → Snap2 (`09:47:45`，间隔 **5m33s**）：`MAIN_LOG_BYTES` `663,051 → 669,018`、`EVENTS_LINES` `49,540 → 50,068`（+528 INFO）、`CHAT_LOG_BYTES` `18,502 → 18,954`、`W/E/TB` **全部 +0**、`_init_driver` 恢复后 **0** |
| AC-006 | 遗留项与扫描纪律复核 | **PASS** | 已证实 | `AC-CONTENTION` 严格遵守：仅扫单目录 `20261223-212900-1f3d8d2d`（`11.5 MB`, `0.709s`, `maxrss=13.18 MB`） |

## 2. 补充发现（Traceback 口径差异）

- 主日志 `UShareIPlay.log` 实测内联 `Traceback` **2 处**（line 3977 / 4003，`12-24 05:49:12 _perform_swipe:299`），均属停机起点 UiAutomator2 崩溃；因格式为 `Error performing swipe: Traceback` 而非行首，先前统计记为 0。**恢复后（`>=09:18:17`）新增 TB = `0`**。

## 3. 遗留 DEFER 复核

- **AC-LIVE**（资料卡关闭/公屏发送/`Cannot seat`/57 字符）：**未触发 / 未验证**。
- **AC-CONTENTION**：**已遵守并量化**（Snap1 `0.744s / 13.27 MB`，Snap2 `0.709s / 13.18 MB`）。
- **AC-PROD**：**部分通过**（恢复后 29.5m 稳态，PR #624 待合并部署）。
- **D4 / M1 / W2**：本轮 `driver.request_timeout=500` / `recovery.failed=510` 全部来自 **Appium 服务层停机（`Terminated`）**，与 PR #616 的 **adb 传输层看门狗**属两类独立事件，恢复后均 0 复发。
- **run73-DEFER-1**（Orca `identity_unproven`）：**未验证**。
- **run74-DEFER-2~4**（QQ 音乐 XML dump / `daily` 兜底 / Soul UI 截图）：**未验证**。

## 4. 合并与部署建议

- **GO**：建议合并 PR #624 并部署到 `ushare-play-103`。本验收未合并、未部署、未修改任何产品代码或远端状态（遗留 `?? 200/260/300` 保持原样）。
