# run74 验收报告（#621 / PR #622：猜你喜欢频道名拆分）

- Task / Dispatch：`task_d8c8b78f21fa` / `ctx_381178b562b5`
- 被验 PR：[#622](https://github.com/forchain/UShareIPlay/pull/622)（`fix/channel-name-split` @ `6519fa68a71ba0c7b37de88111c9215e5e74c40c` → `main` @ `7519b33`，修复提交 `7e18de0`，关联 `#621`）
- 验收目录：[`docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/`](../acceptance/blackbox-acceptance/2026-12-23-channel-name-split/)
- 总体判定：**PASS-with-DEFER**
- 合并与部署建议：**GO**（A1–A5 全部 PASS；A6 因远端仍运行未修复提交 `8c066ab6`、尚未部署 PR #622 而 DEFER，需合并部署后在真机复核一次 `/radio guess`）

---

## 1. 验收契约逐条结论

| # | 验收条目 | 判定 | 关键证据 |
|---|---|---|---|
| A1 | `猜你喜欢-沉浸刷歌` 房名提取 = `猜你喜欢` | **PASS** | 独立红绿探针：未修复 `7519b33` → `'猜你喜欢-沉浸刷歌'`；修复 `6519fa6` → `'猜你喜欢'` |
| A2 | `猜你喜欢-沉浸刷歌` 话题提取 = `沉浸刷歌` | **PASS** | 独立红绿探针：未修复 `7519b33` → `'猜你喜欢'`；修复 `6519fa6` → `'沉浸刷歌'` |
| A3 | 频道名本身含 `-` 时不被切坏 | **PASS** | `Lo-Fi 夜行电台` / `R&B 电台` / `Jay-Z 精选电台` 在未修复版被切为 `Lo`/`Jay`，修复版原样保留房名且 `topic=None` 走队列兜底 |
| A4 | 无分隔符时兜底（房名原样、话题取队列首行 `歌名 - 歌手` 头） | **PASS** | `'猜你喜欢'` + `'晴天 - 周杰伦'` → `room='猜你喜欢'`, `topic='晴天'` |
| A5 | 其他电台口径不变 | **PASS** | `tests/test_radio_seam.py` **41 passed (0.75s)**；`pytest -k "radio or topic"` **134 passed (3.19s)** |
| A6 | 真机端到端（修复后房名 = `听歌｜猜你喜欢`、话题 = `沉浸刷歌`） | **DEFER** | 远端 `ushare-play-103` 当前运行 `main` @ `8c066ab6`（未部署 PR #622）；已留存 16:00 改前实证与全量冒烟通过记录，待部署后复核 |

---

## 2. 改前 / 改后对照表

| 场景 | 改前（远端 `8c066ab6` 实测 `12-23 16:00`） | 改后（`6519fa6` 探针预期） |
|---|---|---|
| `_guess_radio_trigger` 日志 | `已进入猜你喜欢电台: 猜你喜欢-沉浸刷歌` | `已进入猜你喜欢电台: 猜你喜欢 (话题: 沉浸刷歌)` |
| 房间话题（`Updating topic to`） | `猜你喜欢`（错） | `沉浸刷歌` |
| 房名（`Updated current title to`） | `猜你喜欢-沉浸刷歌`（错） | `猜你喜欢`（Soul 顶栏 `听歌｜猜你喜欢`） |
| `info` 电台显示 | `[电台] 猜你喜欢-沉浸刷歌 (by Timer)` | `[电台] 猜你喜欢 (by Timer)` |

---

## 3. 远端真机证据与冒烟清单（`ushare-play-103`）

- 改前实证（`UShareIPlay.log`）：
  - `12-23 16:00:08 [I]_guess_radio_trigger:809 - 已进入猜你喜欢电台: 猜你喜欢-沉浸刷歌`
  - `12-23 16:00:37 [I]send_message:206 - Entered message (attempt 1): Updating topic to 猜你喜欢`
  - `12-23 16:01:43 [I]_title_after_success:216 - Updated current title to: 猜你喜欢-沉浸刷歌`
- 冒烟测试：**全部 PASS**（服务存活 16h+、`status.json` `Soul/InChatReady`、Appium HTTP 200 `ready:true`、`adb devices` 双设备在线、主日志 `W=0 E=0 C=0 TB=0`、`events.jsonl` 95,344 行全 `INFO`、整点 `radio_16` `16:00:00.181777` 准点触发、房名/话题可读回）。
- 扫描开销：仅流式扫描单目录 `artifacts/20261223-002618-ed8e4114/events.jsonl`（`21,195,259 B`，`1.335s`，`maxrss=12,212 KB`）。
- 未重复注入 `/radio guess` 原因：远端仍运行未修复 `8c066ab6`，且 16:00 已自然触发并停留在猜你喜欢电台（6 人在线），禁止 `git pull`/重启/改远端配置。

---

## 4. 证据路径与隔离说明

- 验收契约：`docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/acceptance-contract.md`
- 前置探针：`docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/precondition-report.md`
- 红绿探针与回归：`docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/evidence/probe-red-green.txt`
- 远端证据与冒烟：`docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/evidence/remote-smoke-and-logs.txt`
- 隔离模式：degraded（任务禁止启动子 agent；红绿探针脚本独立编写并对比 `7519b33` 与 `6519fa6`）。
- Pending 项：合并 PR #622 并部署到 `ushare-play-103` 后，在服务面板执行一次 `/radio guess` 验证 A6（房名 `听歌｜猜你喜欢`、话题 `沉浸刷歌`）。
