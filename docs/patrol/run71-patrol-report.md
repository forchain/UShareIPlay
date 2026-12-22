# run71 巡检报告（24h 日志复核 + 增量/当前构建复核 + 周期性 WARNING 判定 + run69/run70 遗留项复验 + #610/#615 落地复核 + issue 巡检 + 判定 A）

- 主控 task：`task_b5a3a8ec57fb`；dispatch：`ctx_8a263869c319`；terminal：`term_2bab237b-b964-4f1d-a779-bf10e30c4d78`；run id：`run_93d834dcff67`；轮次：run71（2026-12-22 09:1x–09:2x CST）。
- 时间基准：远端首轮官方快照 **`2026-12-22 09:10:46 CST`**（`/tmp/run71_snap1.out`，TS 09:10:46 / SNAP_END 09:10:50）；官方二次快照 `2026-12-22 09:21:40–43 CST`（间隔 **654s ≥10min**，见 [run71-health-report.md](./run71-health-report.md)）。早检快照 `09:19:00`（+494s，未满 10min，不计官方）。
- 本轮三段窗口（按日志记录时间戳裁剪；**C ⊂ B**；简报中「段 B 是段 C 的子集」按时间顺序应为「段 C 是段 B 的子集」，本轮明确按时间口径计算）：
  - **段 A（24h 全窗口）**：`12-21 09:10:46 → 12-22 09:10:46 CST`（86,400s）。
  - **段 B（增量窗口）**：run70 末次远端只读快照 `12-21 20:23:29 CST` → `12-22 09:10:46 CST`（**46,037s = 12h47m17s**）；其中 **B\C = `20:23:29 → 00:12:28`（13,739s = 3h48m59s，旧构建 8564368 尾部）**。
  - **段 C（当前构建段）**：当前构建运行进程启动 `12-22 00:12:28 CST` → `12-22 09:10:46 CST`（**32,298s = 8h58m18s**；首个 `state.ready` 00:21:38；主日志首行 00:20:23，因部署重试 4 次后才完成 logger 初始化）；**C_not_B = 0s**。
  - 分析脚本输出的 `seg A` 为 **A\B（09:10:46→20:23:29，40,363s）**；本报告的「A 24h」均为 **A\B + B**（含 B 内 C）。
- 当前构建：**`99e3e1f3d9248917cdfbff43659af874b3af82ad`**（PR #616 squash 合并，`feat(appium): configure ADB endpoint and add transport recovery watchdog`；无 tag at HEAD；远端部署时间 `00:12:27–00:14:05`）。

---

## 0. 关键结论（本轮）

1. **当前构建 C 自身健康【已证实】**：主日志 1,855 行（`00:20:23→09:10:25`）D690 / I1048 / NONE96 / C20 / **W1 / E0 / TB0**；events 53,630 全 INFO；命令 20 条（17 ok / 3 业务拒绝，功能失败 0）；`state.ready` 17,819 条（快照 3 至 09:21:42 为 18,178），max gap **118.0s**，>90=1、>300=0；`ui_lock` 71/71 平衡；`status.json` 收敛；无人工恢复、无 `Application stopped`。
2. **看门狗（PR #616 新机制）已实机运行且稳态零输出【已证实】**：`134280`（appium.sh 主脚本）→ `134341`（看门狗子 shell，持续 `sleep 30`）→ `134342`（node appium）父子关系明确；主日志 `adb-watchdog/repair start/ok/failed/probe failed/adb_repair` 全 0；Appium 面板可见输出无 `[adb-watchdog]`；`adb devices` 始终为 `emulator-5554`（transport_id:1）+ 一条手机 transport（`goldens-galaxy-note9.tail70818.ts.net:5555`，transport_id:58，等于 `config.local.yaml:43`），探活均 rc=0；无修复、无误伤。
3. **周期性 WARNING 判定：当前构建 C 无周期性/轮询驱动 W/E【已证实】**：C 唯一 1 条 W 为 `08:29:19 _handle_occupied_seat - No occupant for seat 10`（`seat_check:10` 行为触发，自愈）；C E=0、Traceback=0；无 `react_to_page` 缺锚 W，无座位幽灵 W，无 `play_mode_key drift`，无 `Online users count mismatch`。**24h 全窗口的 W/E 集中在旧构建（≤8564368）的事故/已修缺陷/旧构建重启扰动，非当前构建稳态周期告警**（见 §2.3）。
4. **旧构建 8564368 在 run70 后发生真实 ADB/Appium 事故【已证实】（B 段旧构建尾部）**：`12-21 22:26:42` 起 `adb ... shell 'dumpsys media_session' timed out after 20000ms` / `Error getting device platform version` → `driver.reinit.error`×36、`recovery.failed`×36、`driver.request_timeout`×31（**自 run65 起首个真机真实样本**，D4/M1/W2 于旧构建命中）；`22:31:47` 起 Appium `127.0.0.1:4723` Connection refused；`22:41:57` 操作者停止；随后 22:42/23:18/23:57 人工重启（23:23–23:54 `!stop` 暂停、23:54/00:12 操作者停止），`23:59–00:00` 旧构建重启扰动产生 1 条 Traceback；`00:12:16` 旧构建停止 → `00:12:27` git pull 到 `99e3e1f` → `00:12:28` 新服务进程 → `00:20:20 driver.init.ok`，此后连续健康 9h01m20s（至 09:21:43）。这是 PR #616/ADR-0014 要解决的故障场景；新构建已部署，但**看门狗修复路径仍待 #615 T6.2 真机破坏性验收**。
5. **GitHub issue 巡检：open issue 2 条、open PR 0 条；本轮纳入开发计划清单非空（#610、#615）** → 触发判定条件 ④；**判定 A（进入修复链）**。实际必修项为 #615 T6.2/T6.3 真机验收与制品、T6.5 归档关单，以及 #610 T1–T5 落地核对与 tasks.md 状态修正；**当前不需要新增产品代码修复**（PR #616 已合并部署，待真机验收验证）。
6. **#610 T1–T5 已全部落地（已证实，见 §5）**；**#615 §6.1（远端落位）与 §6.4（squash 合并+远端部署）已完成（已证实）**；**§6.2 破坏性验收、§6.3 验收制品、§6.5 归档关单尚未完成（已证实缺失）**；`openspec/changes/adb-endpoint-and-transport-recovery/tasks.md` 59 行全部仍是 `[ ]`（`grep -c '\[x\]'` = 0），与 T1–T5 已合并的真实进度不一致。
7. **run69 P1/P2 当前构建仍为「未触发 / 未验证（DEFER）」**：当前构建 C 新 marker 全 0；24h 窗口内旧构建（edc4b62，部署 run69 修复前）在 `14:10:34` 有 `accompany_user` stale Traceback、`15:00:26/47` 有旧 15s radar 超时失败（pre-fix 样本）；PR #609 修复后（8564368 16:31 起及当前 99e3e1f）尚无触发样本，不得写「已修复」。
8. **run70 三个观察项**：① `react_to_page` 非就绪空窗当前构建 C 未再现（0 W，无 `Unknown page recovery failed`）；② 座位身份冲突幽灵 C=0（旧构建 21:52:06 再现 1 对）；③ C `state.ready` max gap 118s（01:01:25→01:03:23，01:00 Timer 链+收尾工作窗），>90=1、>300=0，无暂停。均未升级。

---

## 1. 判定规则与口径（沿用 run64–run70 §1）

- **A（进入修复链）触发条件（任一成立）**：① 官方窗口内存在周期性/轮询驱动的 WARNING/ERROR；② Traceback 增长 / 当前构建新发 Traceback；③ 可复现功能缺陷或服务行为异常；④ 需要修的 open issue（含 `ready-for-agent`）；⑤ 服务进程健康但行为异常。
- **B（仅观察）**：以上均不成立、仅观察项。当前构建 = `99e3e1f`；旧构建 `8564368`（v0.356.2）在 B 尾部的遗留记录不直接归为当前构建缺陷，但作为修复动机与验收背景保留。

---

## 2. 窗口统计与周期性 WARNING 判定

### 2.1 构建分段与日志文件↔构建映射（按首末记录时间 + `logger 设置完成` / `Loaded 33 timers` / `Timer manager started` 核对）

| 日志文件 | 首记录..末记录（文件内） | 全文件行/字节 | 覆盖构建与说明 |
|---|---:|---:|---|
| `UShareIPlay_2026-12-21_11-17-38.log` | `12-21 01:25:32 → 11:17:38` | 3,013 / 269,959 B | 旧构建 `e3f8145`（v0.354.2 世代；11:18:34 拉 `edc4b62`）；A 内取 `09:10:46→11:17:38` |
| `UShareIPlay_2026-12-21_16-31-30.log` | `12-21 11:19:28 → 16:31:30` | 3,646 / 324,689 B | 旧构建 `edc4b62`（v0.355.2）；含 `14:10:34 accompany_user` E/TB（run69 P1 pre-fix）与 `15:00:26/47` radar 15s 失败（run69 P2 pre-fix）；16:31:56 部署 8564368 |
| `UShareIPlay_2026-12-21_22-41-57.log` | `12-21 16:32:12 → 22:41:57` | 3,384 / 303,130 B | 旧构建 `8564368`（v0.356.2，run69 PR #609）；包含 22:26–22:41 ADB/Appium 事故（B 段） |
| `UShareIPlay_2026-12-21_23-54-53.log` | `12-21 23:18:26 → 23:54:53` | 411 / 35,815 B | 旧构建 `8564368`（人工重启后 23:18，23:23–23:54 `!stop` 暂停，23:54:53 停止） |
| `UShareIPlay_2026-12-22_00-12-16.log` | `12-21 23:57:50 → 12-22 00:12:16` | 758 / 68,816 B | 旧构建 `8564368` 末段（23:59–00:00 重启扰动；00:12:16 停止，随后部署 99e3e1f） |
| `UShareIPlay.log` | `12-22 00:20:23 → 09:10:25` | 1,855 / 173,297 B（快照 1） | 当前构建 `99e3e1f`（00:12:28 新进程，4 次启动重试后 00:20:12 `driver.init.ok` / 00:20:23 logger 就绪） |

- 无日志覆盖的间隙均为服务不在/未完成启动：`22:41:57→23:18:26`（停后 22:42 启动未到 logger）、`23:54:53→23:57:50`、`00:12:16→00:20:23`（部署切换，4 次 AppContainer 启动尝试只写 events 2 行，不写主日志）。
- 当前 run 目录：`artifacts/20261222-002012-de498bfc/`，仅 `events.jsonl` + `status.json`（无 `radar_timeout_page_source.xml` 等取证文件）。

### 2.2 三段主日志与 events 统计（含续行 NONE 口径；`run71_logkeys.py` 校正）

| 段 | 文件/窗口 | 主日志行数 | D | I | W | E | C | NONE | Traceback | events 总量 | events levels | chat 行 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| **A 24h 全窗** | 09:10:46→09:10:46 | **9,321** | 3,936 | 4,049 | **116** | **41** | 108 | 1,071 | **2** | **63,305** | INFO 63,164 / WARNING 69 / ERROR 72 | 692（W0/E0） |
| ↳ A\B | 09:10:46→20:23:29 | 7,081 | 3,284 | 3,103 | 81 | 1 | 86 | 526 | 1 | 57,337 | 全 INFO | — |
| **B 增量** | 20:23:29→09:10:46 | **2,240** | 652 | 946 | **35** | **40** | 22 | 545 | **1** | **5,968** | INFO 5,827 / WARNING 69 / ERROR 72 | 110（W0/E0） |
| **C 当前构建** | 00:12:28→09:10:46 | **1,855** | 690 | 1,048 | **1** | **0** | 20 | 96 | **0** | **53,630**（快照 3 至 09:21:40 为 54,706） | 全 INFO | 133（W0/E0） |
| B\C（旧构建尾） | 20:23:29→00:12:28 | 385 | — | — | 34 | 40 | 2 | — | 1 | — | — | — |

> 注：C events `53,630` 为裁剪到 `09:10:46` 的分析值；官方快照 3（09:21:40）为 `54,706`（全 INFO），增量来自 09:10:46 后正常事件。A 24h = A\B + B（不重复加 C，C⊂B）。`Traceback` 计数为含 `Traceback (most recent call last)` 的日志行。
>
> B 段 events 细节：`state.ready`=1,894；`driver.reinit.start`=41、`driver.reinit.error`=36、`recovery.failed`=36、`driver.request_timeout`=31、`driver.reinit.ok`=3、`recovery.reinitialized`=3、`recovery.retry`=3、`driver.init.start`=3、`driver.init.ok`=2、`app.start`=3；WARNING=69 / ERROR=72 全部来自旧构建 8564368（`20261221-163159-39f73f05`、`...231814`、`...235741`）。C 段 events：`state.ready`=17,819；`app.start`=5、`driver.init.start`=5、`driver.init.ok`=1（见 §3.1 部署启动重试）；`driver.reinit.*`/`recovery.*`/`driver.request_timeout`/`bounded_connection`=0；`message.dispatch.screen` 22 全 true。

### 2.3 周期性 WARNING 判定（本轮重点；**重新判定，不沿用 run69/run70**）

**结论：当前构建 C 唯一 1 条 W 为事件触发；24h 的 W/E 无固定间隔/整点轮询型稳态签名；看门狗稳态零输出【已证实】。**

- **当前构建 C（1 W / 0 E / 0 TB）**：`12-22 08:29:19 [W]_handle_occupied_seat:1288 - No occupant for seat 10`，触发链 `seat_check:10`（08:29:07 获取锁，`check_user_specific_seat:1250` 检查 10 号座 → 08:29:19 W → 08:29:20 释放锁 → 08:29:20 点击 greet 成功 → 08:29:21 发送问候）。行为/事件驱动、自愈、非周期。
- **24h 的 W/E 聚类**：
  - **旧构建 pre-fix 已修缺陷（edc4b62）**：`14:10:34` `accompany_user` E+Traceback（run69 P1 修复前）与 `/seat` 命令失败；`15:00:26/47` radar 15s 超时 `Radar page did not become ready within 15s` ×2 + `Playback failed: mode=radio` ×2 + 重试 ×1（run69 P2 修复前；`keyword_15` 于 15:00 触发）。均为旧构建部署前样本，PR #609 部署后当前构建无复发，但不是修复后验证样本。
  - **旧构建 8564368 事故（B 段 22:26–22:41）**：`_init_driver:492 初始化 Appium Remote Driver 失败` ×7（22:26:42–22:31:39）、`_init_driver:474 Appium 连接检测失败` ×29（22:31:47–22:41:28）、events `driver.reinit.error`/`recovery.failed` 各 35、`driver.request_timeout` ×31（22:31:40 起）。重试节奏 7–30s 是事故期间 recovery 循环/连接被拒的退避，不是稳态轮询；22:41:57 操作者 Ctrl+C `Application stopped` 终止。
  - **旧构建 23:18/23:57 人工重启扰动（8564368）**：23:19/23:21 `verify_focus_consistency` W×2、23:21 `expand_rescan_and_collapse` E×1、23:23–23:54 `!stop` 暂停、23:59:41 `avatar_card` E×1 + `accompany_user` 5+4 W + `_perform_swipe` Traceback×1、00:00:02 `_init_driver` E×1 + `A session is either terminated` W×5 + `expand_and_find_desks` E×1；均为事件/重启驱动，随 00:00:22 reinit 恢复，随后 00:12:16 部署切换停止。
  - **事件/状态瞬态（跨构建，非周期）**：`No occupant for seat N` 15 次散点（09:56:33、11:45:51、12:51:50、12:52:49、14:10:15、14:45:12、14:45:59、15:48:22、15:58:57、18:14:44、18:15:31、18:28:07、22:18:23、22:19:43、08:29:19）；`react_to_page` 缺锚/非就绪聚簇 15:54（3 组）、18:45（2 组）、19:39、20:09（火箭入场/未知页，自愈）；`Seat identity conflict/ghost` 19:04、20:04、21:52（全量重扫时同观测双座，当场解析）；`wait_for_element_clickable`/`close_profile_card`/`drawer` 等为操作事件驱动；无任何签名呈固定间隔或整点重复。
  - **看门狗相关签名**：24h 主日志 `adb-watchdog`/`repair start`/`repair ok`/`repair failed`/`probe failed`/`watchdog`/`adb_repair` 全部 0（跨 6 文件）；当前构建 Appium 面板可见输出 0 命中；**未违反 AGENTS.md 日志静默**。
- **新签名扫描**：C 段无新签名（唯一 W 为既有 `_handle_occupied_seat` 家族）；B 段旧构建新签名均为事故/重启/旧构建缺陷签名（见上聚合表），未进入当前构建。

#### 2.3.1 签名聚合表（级别 / 归一化签名 / 24h 计数 / 时间戳（CST）/ 归因与周期性 / 当前构建 C）

> 时间戳为归一化前原始记录时间；「24h」= A\B + B；`preB` 为 09:10:46–20:23:29，`B` 为 20:23:29–09:10:46（含 C）；所有行归类见「归因」。

| 级别 | 归一化签名（数字→N） | 24h | 分段（preB / B / C） | 时间戳（CST） | 归因 / 周期性判定 | C 是否仍出现 |
|---|---|---:|---|---|---|---|
| E | `_init_driver:474 - Appium 连接检测失败:` | 29 | 0 / 29 / 0 | 22:31:47–22:41:28（29 次，约 9–30s 间隔） | 旧构建事故（Appium 4723 Connection refused），事故/重试驱动，非稳态轮询 | 否（0） |
| W | `_handle_occupied_seat:1288 - No occupant for seat N` | 15 | 12 / 2 / 1 | 09:56:33、11:45:51、12:51:50、12:52:49、14:10:15、14:45:12、14:45:59、15:48:22、15:58:57、18:14:44、18:15:31、18:28:07、22:18:23、22:19:43、08:29:19 | 行为触发（返房/座检瞬态），散点无周期 | **是（1，08:29:19 seat 10；自愈）** |
| W | `react_to_page:658 - No events triggered, pressed back to exit unknown page` | 13 | 6 / 7 / 0 | 09:57:01、09:57:04、10:33:52、10:35:50、10:35:52、16:08:18、23:22:49、23:23:01、23:23:03、23:23:06、23:23:08、23:57:53、23:59:55 | 减少未知页；聚簇在旧构建暂停/启动扰动，事件驱动 | 否（0） |
| W | `wait_for_element_clickable:114 - Clickable element close_button_N:…iv_close not found within N seconds` | 9 | 8 / 1 / 0 | 09:56:51、09:56:58、10:25:34、10:33:47、11:45:59、12:52:02、15:48:37、16:50:54、22:18:34 | 关闭操作瞬态，事件驱动 | 否（0） |
| W | `react_to_page:584 - Soul room page missing message_content anchor for Ns (anchors=['input_box_entry']); attempting recovery` | 8 | 8 / 0 / 0 | 15:54:17、15:54:47、15:57:09、18:45:03、18:45:33、19:39:55、20:09:14、20:09:49 | 火箭入场/页面非就绪，聚簇、自愈（run70 已归因） | 否（0） |
| E | `_init_driver:492 - 初始化 Appium Remote Driver 失败:` | 7 | 0 / 7 / 0 | 22:26:42、22:27:46、22:28:49、22:29:54、22:31:00、22:31:39、00:00:02 | 旧构建事故（adbExec 超时 / Appium 拒连），事故/重启驱动 | 否（0） |
| W | `react_to_page:652 - Non-ready Soul page still missing message_content after recovery; pressed back to exit unknown page` | 7 | 7 / 0 / 0 | 15:54:21、15:54:49、15:57:11、18:45:07、18:45:35、19:40:00、20:09:22 | 同上非就绪恢复 press_back 配对，自愈 | 否（0） |
| W | `find_elements:321 - Failed to find elements 'seat_desk' with value …: Message: A session is either terminated or not started` | 5 | 0 / 5 / 0 | 00:00:03、00:00:04、00:00:05、00:00:06、00:00:06 | 旧构建 00:00 会话抖动，随后 00:00:22 reinit 恢复 | 否（0） |
| W | `accompany_user:1708 - No user name found for left seat at desk N` | 5 | 0 / 5 / 0 | 23:59:41–23:59:42 | 旧构建重启期 seat 扫描部分界面未就绪，事件驱动 | 否（0） |
| W | `handle:84 - Failed to find greet button` | 5 | 4 / 1 / 0 | 12:52:50、14:10:17、15:50:37、18:15:32、22:19:46 | 返房 greet 瞬态，事件驱动 | 否（0） |
| W | `sweep:553 - scroll_container_until_element: 达到最大滑动次数，未找到目标元素:message_content` | 5 | 3 / 2 / 0 | 10:25:51、15:16:43、15:56:42、23:21:18、23:21:59 | 补漏锚点滑动上限，事件/暂停驱动 | 否（0） |
| W | `accompany_user:1708 - No user name found for right seat at desk N` | 4 | 0 / 4 / 0 | 23:59:41–23:59:43 | 同上（左/右 seat 对称） | 否（0） |
| W | `_apply_snapshot:717 - Seat identity conflict: 'Joyer' read on seats [N, N] …` | 3 | 2 / 1 / 0 | 19:04:08、20:04:11、21:52:06 | 全量重扫同观测幽灵，当场按证据解析 | 否（0） |
| W | `_apply_snapshot:762 - Seat N: clearing ghost duplicate of 'Joyer' (retained on seat N)` | 3 | 2 / 1 / 0 | 19:04:08、20:04:11、21:52:06 | 同上配对清理 | 否（0） |
| W | `_apply_snapshot:717 - Seat identity conflict: 'Macaron' read on seats [N, N] …` | 2 | 1 / 1 / 0 | 19:04:08、21:52:06 | 同上 | 否（0） |
| W | `_apply_snapshot:762 - Seat N: clearing ghost duplicate of 'Macaron' (retained on seat N)` | 2 | 1 / 1 / 0 | 19:04:08、21:52:06 | 同上配对清理 | 否（0） |
| W | `drain:167 - Command '/admin N 𝐎𝐫𝐞𝐨.！🍪' cancelled by administrative !stop` | 2 | 2 / 0 / 0 | 10:33:47、10:35:44 | 操作者 `!stop` 取消排队命令（旧构建调试注入），行为触发 | 否（0） |
| W | `_radio_radar_collect:1110 - Radar page did not become ready within Ns: neither radar_song nor radar_singer appeared`（实际 15s） | 2 | 2 / 0 / 0 | 15:00:26、15:00:47 | **旧构建 pre-fix**（run69 P2；15s 超时）定时任务触发，但失败为真实缺陷（已修，待当前构建真机复验） | 否（0） |
| W | `execute:357 - Playback failed: mode=radio, query=None, error=Failed to locate radar song or singer elements` | 2 | 2 / 0 / 0 | 15:00:29、15:00:49 | 同上 pre-fix radar 失败 | 否（0） |
| W | `wait_for_element_clickable:114 - Clickable element close_button:…ivClose not found within N seconds` | 2 | 2 / 0 / 0 | 09:56:49、09:56:56 | 旧构建关闭抽屉/资料卡瞬态 | 否（0） |
| W | `wait_for_element_clickable:114 - Clickable element online_users_close:…ivClose not found within N seconds` | 2 | 2 / 0 / 0 | 09:56:47、09:56:54 | 旧构建在线抽屉关闭瞬态 | 否（0） |
| E | `expand_rescan_and_collapse:802 - Failed to collapse seats after rescan: … tvHandleUserList does not exist in DOM anymore` | 1 | 0 / 1 / 0 | 23:21:00 | 旧构建人工重启后界面切换 stale，事件触发 | 否（0） |
| E | `_perform_swipe:299 - Error performing swipe: Traceback (most recent call last):` | 1 | 0 / 1 / 0 | 23:59:42 | 旧构建重启/会话尾段 swipe 异常（P2-A 旧构建同类）；随后 reinit 恢复 | 否（0） |
| E | `accompany_user:1749 - Error accompanying user: Traceback (most recent call last):` | 1 | 1 / 0 / 0 | 14:10:34 | **旧构建 pre-fix** run69 P1 stale `userRoot`（PR #609 已修，待新样本） | 否（0） |
| E | `avatar_card:690 - Seat N: tapping the avatar did not open a seat card within Ns` | 1 | 0 / 1 / 0 | 23:59:41 | 旧构建重启尾段 avatar 点击瞬态（O1） | 否（0） |
| E | `expand_and_find_desks:435 - 座位面板按钮不在页面上，房间可能被抽屉或弹窗盖住，无法重扫桌位` | 1 | 0 / 1 / 0 | 00:00:06 | 旧构建 00:00 会话终止期间事件触发 | 否（0） |
| W | `_toggle:297 - 未找到座位面板按钮，无法切到 '展开' 状态` | 1 | 1 / 0 / 0 | 09:56:59 | 旧构建面板瞬态 | 否（0） |
| W | `execute:264 - Command 'radio' failed on first attempt (Failed to locate radar song or singer elements), retrying (N/N)...` | 1 | 1 / 0 / 0 | 15:00:29 | 旧构建 pre-fix radar 重试 | 否（0） |
| W | `execute:264 - Command 'skip' failed on first attempt (Tate 正在点歌，请等待), retrying (N/N)...` | 1 | 1 / 0 / 0 | 14:11:23 | 业务拒绝重试，事件触发 | 否（0） |
| W | `wait_for_element_clickable:102 - UI wait_for_element_clickable skipped for 'close_button': runtime paused by !stop` | 1 | 1 / 0 / 0 | 10:33:47 | 操作者 `!stop` 暂停（旧构建调试） | 否（0） |
| W | `_classify:555 - Update topic too frequently, hide edit topic dialog` | 1 | 1 / 0 / 0 | 10:25:28 | 话题更新频率业务拒绝，事件触发 | 否（0） |
| W | `_flush_row:904 - Failed to update topic: update topic too frequently. Will retry in N minute(s).` | 1 | 1 / 0 / 0 | 10:25:36 | 同上配对 | 否（0） |
| W | `close_profile_card:681 - [online_drawer] 未能通过 ivClose 收起资料卡，保持原状等待下一轮恢复` | 1 | 1 / 0 / 0 | 09:56:58 | 旧构建关闭资料卡瞬态 | 否（0） |
| W | `dismiss_admin_confirm:710 - [online_drawer] 未能通过页内关闭键收起房管确认框，保持原状等待下一轮恢复` | 1 | 1 / 0 / 0 | 10:33:47 | 旧构建 `!stop`/关闭瞬态 | 否（0） |
| W | `drawer_session:641 - [online_drawer] state:scrape_online_users 打不开在线用户抽屉` | 1 | 1 / 0 / 0 | 15:06:44 | 在线抽屉被遮挡瞬态（旧构建） | 否（0） |
| W | `ensure_closed:762 - close_drawer did not close room info window, falling back to press_back` | 1 | 1 / 0 / 0 | 10:25:35 | 关闭回退，事件触发 | 否（0） |
| W | `expand_rescan_and_collapse:744 - Failed to expand seats for full rescan` | 1 | 0 / 1 / 0 | 00:00:06 | 旧构建 00:00 会话抖动 | 否（0） |
| W | `get_element_text:290 - Error getting element text: Message: … StaleObjectException` | 1 | 1 / 0 / 0 | 16:58:33 | `/pack` 兑换瞬态（旧构建） | 否（0） |
| W | `get_playlist_info:590 - play_mode_key drift detected in playlist UI: recorded=random, detected=list` | 1 | 1 / 0 / 0 | 15:12:32 | 旧构建歌单 UI 自愈记录漂移，事件触发 | 否（0） |
| W | `handle:78 - Risk element collapse_seats found in page_source but not clickable` | 1 | 0 / 1 / 0 | 00:00:02 | 旧构建会话抖动 | 否（0） |
| W | `try_enter_existing_party:350 - 派对关闭了` | 1 | 1 / 0 / 0 | 10:23:48 | 旧构建重进房业务拒绝 | 否（0） |
| W | `verify_focus_consistency:624 - Rescan is not self-consistent: N seats occupied but focus count is N …`（两变体） | 各 1 | 0 / 各 1 / 0 | 23:19:14、23:21:01 | 旧构建重启后重扫描不一致，已 reopen/重扫 | 否（0） |
| W | `wait_for_element:66 - Element close_button_N:… not found within N seconds` | 1 | 1 / 0 / 0 | 10:25:35 | 旧构建关闭操作瞬态 | 否（0） |
| W | `wait_for_element:66 - Element room_info_close:… not found within N seconds` | 1 | 1 / 0 / 0 | 10:25:32 | 同上 | 否（0） |
| W | `wait_for_element_clickable:114 - Clickable element room_info_close:… not found within N seconds` | 1 | 1 / 0 / 0 | 10:25:31 | 同上 | 否（0） |
| W | `wait_for_element_clickable:119 - Stale element reference for soul_webview:…` | 1 | 1 / 0 / 0 | 12:02:38 | 旧构建公告编辑瞬态 | 否（0） |
| TB | `Traceback (most recent call last)` | 2 | 1 / 1 / 0 | 14:10:34（旧 pre-fix accompany_user）、23:59:42（旧构建 swipe） | 均为旧构建 | 否（0） |

- **看门狗/transport 签名**：`adb-watchdog`、`repair start`、`repair ok`、`repair failed`、`probe failed`、`watchdog`、`adb_repair` 在 24h 主日志/当前构建全部 0；无 watch dog 周期性输出（已证实，见健康报告 §2.2）。
- **新签名（B/C）**：无当前构建新签名；B 的 `_init_driver` / `A session is either terminated` / `No user name found` / `expand_rescan...` 等均为旧构建事故/重启扰动，已在表中归因。

---

## 3. 分项分析

### 3.1 连续性与旧构建事故时间线（AC-PROD / 部署窗口）

**run70 末次快照（12-21 20:23:29，8564368）→ 本轮快照（12-22 09:21:43，99e3e1f）：不是无人值守连续运行；中间有旧构建 ADB/Appium 事故 + 操作者 3 次停止 / 1 次暂停 / 多次重启，随后 00:12 部署 99e3e1f 并稳定至今。**（均据主日志 + events + 远端 `git reflog`；时间 CST）

| 时间 | 事件 | 证据 |
|---|---|---|
| 12-21 20:23:29 | run70 末次快照：旧构建 `8564368`，SharePlay PID 11695/11722/11725（16:31:56 起），W21/E0 | run70 报告 |
| 20:23:49–22:00 | 旧构建继续：21:00 `keyword_21` 成功（21:02:27 Playback started playlist）；21:47:56–21:54:30 `seat_auto_invite` + 两次 `seat_expansion` 工作窗（394s `state.ready` gap，无暂停）；21:52:06 Joyer [7,9] 幽灵冲突解析；22:00 `keyword_22` 成功（22:01:24 Playback started singer） | `22-41-57.log`；events `163159` |
| **22:26:42** | 首次 `[E]_init_driver:492 初始化 Appium Remote Driver 失败`：`Error getting device platform version` / `adb -s goldens… shell 'dumpsys media_session' timed out after 20000ms`；随后 22:26:42–22:31:00 约 60s 周期继续失败 | `22-41-57.log:3091–3171`；events `163159` |
| **22:31:39–22:41:28** | Appium 端 `RemoteDisconnected` → `127.0.0.1:4723` **Connection refused**（Appium 不再监听；退出原因未证实）；服务进入 recovery 循环：`driver.reinit.start` 37、`error` 35、`recovery.failed` 35、`driver.request_timeout` 31（旧构建首个真实 timeout 样本） | `22-41-57.log:3178–3374`；events `163159` |
| **22:41:57** | `Entering console mode… Stopping the monitoring… Timer manager stopped / Application stopped`（操作者停止） | `22-41-57.log:3381–3384`；events `163159` 末条 |
| 22:42:10 | 人工重启尝试：run `224210` 仅 `app.start` + `driver.init.start`（2 events，无 logger 文件；服务未真正起来） | events `224210` |
| **23:18:14–23:54:53** | 人工再次启动 run `231814`（logger 23:18:26；23:19/23:21 重扫 W×2、23:21:00 E×1）；**23:23:09 `!stop` 暂停 → 23:54:07 `!stop` 恢复**（`Timer manager paused/resumed`）；23:54:16 reinit ok；**23:54:53 操作者停止**（`Application stopped`） | `23-54-53.log:381–411`；events `231814` |
| **23:57:41–00:12:16** | 人工启动 run `235741`（logger 23:57:50）；23:59:41 avatar E + accompany_user 9 W + 23:59:42 swipe Traceback；00:00:02 `_init_driver` E×1（同时 `notice_0`/`keyword_0` 触发，00:01:55 Playback started）；00:00:22 `_on_driver_reinit` 恢复；00:03:54 后持续正常 | `00-12-16.log`；events `235741` |
| **23:55:00–00:12:27** | 远端 git：23:55 pull `37990aec`；23:56:24 checkout `feat/adb-endpoint-and-transport-recovery`（`4aa9598d`）；`config.local.yaml` mtime 23:57:30；**00:12:21 checkout main；00:12:27 pull Fast-forward 到 `99e3e1f`**（PR #616 squash）；00:12:16 旧构建 `Application stopped`（部署切换） | 远端 `git reflog`、`git log`、snapshot |
| **00:12:28–00:14:05** | 部署：SharePlay 新进程 `133784/133811/133814` 于 00:12:28/29 启动；Appium 主脚本 `134280` 00:13:50；看门狗 `134341` + node `134342` 00:14:05；`/status` 200 | 快照 1/3；ps 树 |
| **00:12:30–00:16:12** | AppContainer 启动重试 4 次（run `001230`、`001311`、`001411`、`001612`，每次仅 `app.start` + `driver.init.start` 2 events，无 logger 文件）：`__main__.py:63-89` ServiceUnavailable 退避循环（30s→60s→120s→240s；推断为配重试，非日志错误）；00:13:50 Appium 启动后仍需等设备就绪 | events 5 个目录；`src/ushareiplay/__main__.py` |
| **00:20:12–00:20:23** | 最终 run `002012`：`app.start` 00:20:12 → `driver.init.ok` 00:20:20 → `logger 设置完成` 00:20:23；`state.ready` 首条 00:21:38；此后至 09:21:43 **9h01m20s 无停机/无重启/无 W/E** | `UShareIPlay.log`；events `002012`；快照 1/3 |
| 09:10:46 / 09:21:40 | 官方快照 1/3 健康、PID 全程未变、看门狗稳态运行 | 健康报告 |

- **旧构建事故根因（已证实/推断）**：已证实 = 22:26:42 起 adb shell `dumpsys media_session` 20000ms 超时/设备版本读取失败，22:31:47 起 Appium 4723 拒连，旧构建持续恢复失败并最终被操作者停止；推断 = 手机 ADB 传输链路失联触发 Appium 会话/进程异常，旧脚本无 ADB 传输看门狗且 Appium 无 supervisor；这正是 ADR-0014/PR #616 的修复对象。
- **当前构建连续性（已证实）**：00:12:28 起 PID 不变，00:20:20–09:21:43 连续 9h01m20s；C 段 `Application stopped`=0、`logger 设置完成`=2、`Traceback`=0、events 非 INFO=0、`status.json` 收敛；部署重启的 4 次启动尝试属短时启动重试（00:12–00:20），非运行期故障。

### 3.2 Timer 与业务健康核对

- `timers_running=true`，`Loaded 33 timers`=2 / `Timer manager started`=1（C）。C 段 `Triggering timer` 11 次 / `Playback started` 9 / `Playback failed`=0 / `Playback rejected`=0。**逐条核对**（C 00:00 不在当前构建窗口；当前构建从 00:20 启动）：

| 时刻 | Timer | 命令/结果 | 证据 |
|---|---|---|---|
| 00:00 | （当前构建未启动；旧构建 235741 于 00:00:02 触发 `notice_0` + `keyword_0`，00:01:55 `Playback started: playlist`；属旧构建） | — | `00-12-16.log:220–429` |
| **01:00** | `theme_1` + `keyword_1`（`/keyword run Lofi`） | theme 01:01:02 success “主题已更新为: 助眠”；keyword 01:01:03 success；随后的 playlist 01:01:26–01:02:28 success（`Playback started playlist`，response `Miles Apart …`） | C events `command.result`；`UShareIPlay.log:256–?` |
| **02:00** | `keyword_2`（`/keyword run 助眠`） | keyword 02:00:02 success；playlist 02:00:51 success（`Shorelines - Kainbeats`） | events；log |
| **03:00** | `keyword_3`（实际内容 `/playlist 官方 纯音乐`） | playlist 03:00:02 触发，03:01:04 success（`Home - Bruno Bavota`） | `UShareIPlay.log:707` |
| **04:00** | `keyword_4`（`/keyword run Lofi`） | keyword 04:00:02 success；playlist 04:00:42 success（`Track17 - Dizkar`） | events |
| **05:00** | `keyword_5`（`/keyword run 助眠`） | keyword 05:00:01 success；playlist 05:00:36 success（`咖啡厅钢琴曲 - 安静音乐`） | events |
| **06:00** | `playlist_6` | 06:00:01 触发，06:00:40 success（`单车假期 - Daniel Ho`）；主题更新 06:00:47 成功 | `UShareIPlay.log:1089/1139` |
| **07:00** | `playlist_7`（`/playlist 官方 微醺咖啡厅`） | 07:00:01 触发，07:00:45 success（`If You Don't Know Me By Now - VIP`）；主题 07:00:53 成功 | `UShareIPlay.log:1323–1372` |
| **08:00** | `playlist_8`（`/playlist Jazz 官方`） | 08:00:01 触发，08:00:47 success（`In All My Wildest Dreams (LP版) - VIP`）；主题 08:00:54 成功 | `UShareIPlay.log:1421–1470` |
| **09:00** | `keyword_9` + `theme_morning` | `keyword` 成功 “已执行关键字 '舒缓'”；theme 09:00:12 success “主题已更新为: 听歌”；playlist 09:00:52 success（`星空 - 五月天`） | events；log 1739–1808 |
| （B 旧构建）21:00 / 22:00 | `keyword_21` / `keyword_22` | 成功（Playback started 21:02:27 playlist / 22:01:24 singer） | `22-41-57.log` |
| （B 旧构建）23:00 | 无 | 服务 22:41–23:18 停机，错过 23:00 Timer（旧构建） | 无触发记录 |

- Timer 触发均准点（延迟 <1s；09:00 00.02s）；`Playback failed`=0、`Playback rejected`=0（C）。**15:00 `keyword_15` 雷达未在本轮窗口触发**（当前构建 C 尚未到 15:00；`keyword_15`=0）；下一次机会 12-22 15:00（本轮窗口外，不宣称验证）。另：24h 中旧构建 edc4b62 于 12-21 15:00 触发旧 15s radar 失败（见 §3.5）。
- 其他：`play_mode_key drift` C=0；`Online users count mismatch` C=0（A 旧构建 6）；`room_name_in_dialog` C=12（D 级）；`_toggle` C=0；`ui_lock` 71/71（分析窗）/74/74（快照 3）平衡；`chat_backfill` 15/15；`Application stopped`=0；`logger 设置完成`=2；`Traceback`=0；C 命令 20 条 17 ok / 3 业务拒绝（`/seat` 00:22、`/admin` 08:29、`/seat` 08:29；快照 3 21 条含 09:16:56 `/seat` 业务拒绝）；`message.dispatch.screen` 22 全 `sent:true`、`sent:false`=0；`suppressed`=42；C `资料卡已收起`=1（08:29:41，`/admin` 业务拒绝后正常收尾；`资料页在屏但缺少底栏判据`=0、`close_button_1`=0）。C 无 `Gift received`/`Enqueued thank-you` 样本（0）。

### 3.3 `state.ready` 间隔与工作窗归因

- **C 段**：n=17,819（分析窗）/18,178（快照 3）；first 00:21:38、last 09:10:46；max gap **118.0s**（01:01:25→01:03:23），`>30=21`、`>90=1`、`>300=0`；`toggle_paused`=0、`paused by !stop`=0；无 driver/recovery 事件。Top gaps 归因：
  - **118s**（01:01:25→01:03:23）：01:00 `theme_1`/`keyword_1` 命令 + 01:01:26–01:02:28 `command:playlist`（QQ 音乐搜索/切回/主题标题更新）+ 收尾公屏回执（01:03:18 `message.dispatch.screen`）持锁工作窗；无暂停、无异常【已证实】。
  - **82s**（03:00:02→03:01:24）：`keyword_3` `/playlist 官方 纯音乐` + 主题更新/回执；**75s**（02:00:03→02:01:18）`keyword_2` + playlist 02:00:51 + 回执；**65s**（00:59:45→01:00:50）`seat_auto_invite:晴天` 邀请入座 + 01:00 回执；**57s**（08:00:01→08:00:58）、**55s**（07:00:01→07:00:56）、**50s**（06:00:01→06:00:51）、**49s**（04:00:03→04:00:52）整点 Timer 链；**67s**（08:54:16→08:55:23）`seat_auto_invite:蛋蛋`（已在座业务失败）→ `seat_expansion` 全量重扫；**62s**（08:29:06→08:30:08）`seat_check:10` + recommend/admin/seat 命令（admin/seat 业务拒绝）；**49s**（00:39:46→00:40:35）`seat_auto_invite:亚马尔表弟`（未在邀请列表，业务 INFO）。均为正常持锁工作窗，无 `state.snapshot` 丢失锚点 W、无暂停、无驱动事件【已证实】。
- **B 段旧构建**：`state.ready` max gap **3180s**（22:26:42→23:19:42，事故+人工停止/重启）；**2185s**（23:22:59→23:59:24，含 23:23:09–23:54:07 `!stop` 暂停 + 23:54:53 停止 + 23:57:41 重启）；**394s**（21:47:56→21:54:30，`seat_auto_invite` + 两次 `seat_expansion` 全量重扫工作窗，无暂停）；>300=3、>90=12、>30=24。旧构建行为已记录，不归因当前构建。
- **run70 观察项③**：C 118s gap 与各整点工作窗均由真实持锁工作解释，无 >300s；**未升级**。C `state.snapshot` 非 both 仅 6 次瞬时（00:30:12/14 input_only、01:59:26/06:51:25/06:51:29 `[]`、08:29:22 input_only），无伴随 W；快照 3 后 09:22:54 另有 1 次 input_only，属运行期瞬时。

### 3.4 看门狗与本轮 4 个新问题

1. **看门狗是否在跑**：是，`134341` 为 `134280` 的子 shell（00:14:05 起），每 30s 休眠子进程可见（`326217`@09:10:40、`331091`@09:18:42、`332261`@09:21:13）；`134342` node Appium 是 `134280` 的另一个子进程，`136235` 是 `134342` 的 uiautomator2 子进程——**不是**看门狗（健康报告 §2.2）。
2. **稳态零输出**：是，`adb-watchdog/repair/probe failed/watchdog` 主日志全 0；Appium 面板可见输出无 `[adb-watchdog]`；无修复动作；日志静默合规。
3. **误伤**：无，`adb devices` 始终 `emulator-5554`（transport_id:1）+ 一条手机 transport（transport_id:58，等于 `config.local.yaml:43`）；探活 rc=0；`adb_repair` 代码永远精确 serial，禁用裸 disconnect/kill-server/reconnect。
4. **修复记录**：无（本轮未做破坏性验收，遵守阶段一禁令；#615 T6.2 待验收节点执行）。

### 3.5 run69 P1/P2 修复真机路径复验（逐项，当前构建口径）

- **run69 P1 `accompany_user` stale `userRoot` 退避重试（AC-P1-PROD）**：
  - 新 marker C：`退避后就地重找再读`=0、`座位桌位节点持续被界面重绘`=0、`expand_and_find_desk_snapshots`=0；旧签名 C：`snapshot_desks`=0、`Error accompanying user`=0、`Failed to accompany user`=0、`座位面板展开失败`=0。
  - C 执行：`accompany_user` 18 行、`/seat` 命令 3 次（00:22:00、08:29:56、09:16:56；日志见 `Found user 'Outlier' at desk 5, left side` 与业务拒绝 `no empty adjacent seat`），均在正常无重绘场景，未触发退避分支。
  - 24h 中的旧构建 pre-fix 样本：edc4b62 于 `14:10:34` `[E]accompany_user:1749 - Error accompanying user: Traceback` + 命令结果 `Failed to accompany user 𝐎𝐫𝐞𝐨.！🍪: … Cached elements 'By.id: …:id/userRoot' do not exist in DOM anymore … StaleElementReferenceException`；这是 run69 修复前缺陷复现（部署 8564368 于 16:31:56），不是当前构建回归。
  - **结论：当前构建未触发 / 未验证（DEFER）**，不写「已修复」。
- **run69 P2 `/radio radar` 超时 15→30s + 取证（AC-P2-PROD）**：
  - 当前构建 C：`radar_timeout_page_source.xml`=0、`radio_radar_timeout`=0、`Radar page did not become ready`=0、`Failed to locate radar song or singer elements`=0、`_record_radar_timeout_evidence`=0、`keyword_15`=0、`artifact.page_source`=0；当前 run 目录仅 `events.jsonl` + `status.json`，无 `radar_timeout_page_source.xml`。
  - 24h 旧构建 pre-fix 样本：edc4b62 `15:00:26` / `15:00:47` `[W]_radio_radar_collect:1110 - Radar page did not become ready within 15s: neither radar_song nor radar_singer appeared` ×2；`15:00:29/49 Playback failed: mode=radio, query=None, error=Failed to locate radar song or singer elements` ×2 + 重试 ×1（`15:00` `keyword_15` 定时触发）；这是修复前 15s 超时缺陷，新 30s+取证未触发。
  - **本窗口 15:00 未到**（当前时间 09:2x；12-22 15:00 是部署后首个 15:00 机会，在本轮窗口外）；**结论：当前构建未触发 / 未验证（DEFER）**，不写「已修复」。

### 3.6 run70 三个观察项复核

- **观察项① `react_to_page` 非就绪空窗**：C 段缺锚 W=0、非就绪 after recovery W=0、`Unknown page recovery failed`=0、`press_back` 失败 0；C `react_to_page`=2（INFO/D 级常规行，无 W）。旧构建 B 有 7 条 `No events triggered...`（23:22–23:59 重启/暂停扰动）与 A 的 15:54/18:45/19:39/20:09 聚簇（火箭入场/未知页自愈，run70 已归因）；C 无复发。**结论：未再现，未升级**。
- **观察项② 座位身份冲突幽灵**：C `Seat identity conflict`=0、`ghost duplicate`=0；B 旧构建 `21:52:06` Joyer [7,9] 冲突 + 清 seat 7（23:59 后无失败命令），A 有 19:04、20:04；C 未再现；不伴随 `get_user_seat`/`accompany_user` 失败。**结论：当前构建未再现；旧构建 21:52 1 次已当场解析；观察项维持**。
- **观察项③ `state.ready` 313s / 117s 类 gap**：C max 118s（01:01:25→01:03:23，真实持锁 Timer 链工作窗），`>90=1`、`>300=0`；B 旧构建有 3180s/2185s/394s（事故/暂停/重扫工作窗）；C 无暂停、无锚点丢失 W、无驱动异常。**结论：当前构建未见异常长 gap；未升级**。

### 3.7 其他遗留观察项

- **AC-LIVE**：C `Cannot seat`=0、`cannot find input box entry after one retry`=0、`input_box_entry` 10s timeout=0、`message.dispatch.screen` 22 全 true（`sent:false`=0）、`suppressed`=42、message_len 范围 4–31（**无 57 字符**）；C `资料卡已收起`=1（08:29:41）、`资料页在屏但缺少底栏判据`=0、`close_button_1`=0；旧构建历史 57 字符 `sent:false` 在 12-20 22:53（A 窗口外）。**结论：当前构建正向路径健康；57 字符/sent:false 分支未触发 / 未验证（DEFER）**。
- **M2/M3/W1**：
  - M2（`NoneType` / `does not support item assignment` / `Error updating playback info cache`）：C=0，全窗口签名表无此三项（0）。**未触发/未验证**。
  - M3（Appium 会话诊断）：B 旧构建 `22:26:42` 起 7 次 `初始化 Appium Remote Driver 失败` 日志含 `[Appium 会话诊断] Appium 服务器已响应 (http://192.168.8.103:4723)，但会话创建/命令失败 … Error getting device platform version … Error executing adbExec`；当前构建 C=0。**旧构建命中诊断分支；当前构建未触发**。
  - W1（`invite_user_to_seat` 90s HTTP read timeout）：`HTTPConnectionPool`=0、`Read timed out`=0（全窗口/当前构建）；C 自动邀请 9 次锁事件（亚马尔表弟、晴天、希格瑞、小水侦探、香水有毒、亞歷山德×2、锦鲤得得地、蛋蛋）与 `invite_user_to_seat` 日志 10 条，结果均为正常业务成功/失败（如 01:00:33 已邀请晴天入座 1 号、00:40/05:43 未在邀请列表、06:51?等；`蛋蛋已在座` 08:54），无 90s 超时样本。**未触发/未验证**。
- **D4 / M1 / W2**：C `driver.request_timeout`=0、`driver.reinit.*`=0、`recovery.*`=0、`bounded_connection`=0；**但 B/24h 旧构建 8564368 首次出现真实样本**：events `driver.request_timeout`=31（22:31:40–22:41:57）、`driver.reinit.start`=41/`error`=36/`ok`=3、`recovery.failed`=36、`recovery.reinitialized`=3、`recovery.retry`=3；错误对象为 `_BoundedHTTPConnection`（`bounded_connection` watch dog 生效）、`Connection refused`/`RemoteDisconnected`；M1 恢复链在旧构建故障下未恢复（Appium 不在监听、人工停止）。**结论：旧构建命中首个真机样本；当前构建无样本；新看门狗修复路径待 #615 T6.2 验证**。

---

## 4. GitHub issue 巡检（只读，2026-12-22 09:10 CST 本地查询）

```text
gh auth status：Active account = OutlierChainer（未切账号；gh 命令全为只读查询）
$ gh issue list --repo forchain/UShareIPlay --assignee forchain --label ready-for-agent --state open
615  [run71] 真机破坏性验收 + squash 合并 + 远端部署     enhancement, ready-for-agent
610  [run71] ADB 端点配置化 + 传输层自动恢复（ADR-0014） ready-for-agent
$ gh issue list --repo forchain/UShareIPlay --state open --limit 50
615 / 610（同上，无其他 open issue）
$ gh pr list --repo forchain/UShareIPlay --state open
（空）
$ gh pr view 616 --json number,title,state,url,mergedAt,mergeCommit,closingIssuesReferences
state=MERGED；mergeCommit=99e3e1f3d9248917cdfbff43659af874b3af82ad；mergedAt=2026-12-21T16:12:11Z（CST 00:12:11）；
closingIssuesReferences = 611 / 612 / 613 / 614（未关闭 610 / 615）
```

**本轮纳入开发计划的 issue 清单（非空 → 条件④成立）**：

| 编号 | 标题 | URL | 为什么纳入 | 建议的修复/交付范围 |
|---|---|---|---|---|
| **#615** | `[run71] 真机破坏性验收 + squash 合并 + 远端部署` | https://github.com/forchain/UShareIPlay/issues/615 | open + `enhancement, ready-for-agent`；核心交付 #610 的真机验收与收尾；§6.1/§6.4 已完成，§6.2/§6.3/§6.5 未完成 | ① §6.1 已完成仅记录证据；② §6.2 真机破坏性验收（`adb disconnect <endpoint>`→≤120s 看门狗修复→`driver.reinit.ok`→`state.ready` 恢复，`emulator-5554` 不受影响）；③ §6.3 留存 `docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/` 与 `docs/patrol/run71-adb-recovery-report.md`；④ §6.4 已完成（99e3e1f 已部署 + 本轮部署后复核）；⑤ §6.5 归档报告、附 PR #616 链接关闭 issue、删除 worktree/远端分支、关闭所有 agent |
| **#610** | `[run71] ADB 端点配置化 + 传输层自动恢复（ADR-0014）` | https://github.com/forchain/UShareIPlay/issues/610 | open + `ready-for-agent`；T1–T5 代码已随 PR #616 合并进 99e3e1f，但 tasks.md 59 行复选框全 `[ ]`，issue 仍 open；T6 由 #615 承载 | 逐条核对并修正 `openspec/changes/adb-endpoint-and-transport-recovery/tasks.md` 中 T1–T5 勾选状态（与已合并实现一致）；验收完成后附 PR #616 链接关闭 #610（T6 由 #615 验收承载） |

- 本阶段未切 gh 账号、未修改/关闭/新建 issue、未合并 PR；仅上述只读查询。

---

## 5. #610 T1–T5 / #615 T6 落地状态复核（逐条）

### 5.1 #610 T1–T5（代码/文档/测试，已证实全部落地于 `99e3e1f`）

| 任务 | 状态 | 证据 |
|---|---|---|
| **T1 决策与规格** | **已落地** | `docs/adr/0014-adb-endpoint-ownership-and-transport-recovery.md`（43 行，决策/否决方案/后果）；`openspec/changes/adb-endpoint-and-transport-recovery/{proposal.md,design.md,tasks.md,specs/adb-endpoint-ownership/spec.md,specs/transport-recovery/spec.md}`；`GLOSSARY.md:129-142` 新增 `ADB Endpoint` / `Transport Recovery` / `Session Recovery` 并与 `Persistent ADB Port Forward` 区分 |
| **T2 配置落地** | **已落地** | `config.yaml:726-745` `device.name` 注释 + `device.reconnect:`（enabled=true、interval_seconds=30、probe_timeout_seconds=15、connect_timeout_seconds=15、verify_timeout_seconds=30、failure_threshold=2）；`docs/config.md:81` `device` 段表补充 `device.reconnect.*` 与端点归属；`docs/config.md:50-56,271-278`（Common Local Overrides 示例注明 ADB 端点为机器级差异） |
| **T3 脚本端点来源** | **已落地** | `appium.sh:10-122` `read_device_config()`（`.venv/bin/python3` 或 `python3` + PyYAML 读 `config.yaml` + `config.local.yaml` 递归合并；缺失/YAML 错误/非法参数 `exit 2` fail-fast；无默认端点）；`appium.sh:229` 使用读到的 `DEVICE_ENDPOINT` 且首次 connect 失败不终止脚本（输出 `initial connect failed` 但继续启动 Appium）；`appium.sh:256-258` 仅直接执行调用 `main "$@"` |
| **T4 传输层看门狗** | **已落地** | `appium.sh:127-136` `adb_state()`/`adb_alive()`（`timeout` 包裹真实往返）；`:144-177` `adb_repair()`（`adb disconnect`→`adb connect`→轮询 `get-state==device`，精确 serial，裸露 disconnect 拒绝）；`:182-218` `watchdog_loop()`（interval 探测、阈值计数、成功归零、max_iterations 测试钩子）；`:242-251` 后台启动 + `:233-240` trap 清理；日志仅行为触发（repair start/ok/failed、probe failed），稳态无输出 |
| **T5 行为测试** | **已落地** | `tests/test_appium_script.py` 存在（364 行 / 8 个 test：配置等价、配置 fail-fast、非法 reconnect 参数、repair 序列、健康静默、显式 serial 不误伤、首连失败不阻断、阈值生效） |
| **tasks.md 复选框一致性** | **不一致（已证实）** | `grep -c '\[x\]' openspec/changes/adb-endpoint-and-transport-recovery/tasks.md` = **0**；59 行全部 `[ ]`，T1–T5 已合并/部署但未勾选；需要在收尾/归档时修正或说明 |
| **T6 真机验收与部署** | **由 #615 承载**（见 5.2） | — |

### 5.2 #615 T6（逐项：§6.1 已完成、§6.2/§6.3/§6.5 未完成、§6.4 已完成）

| 子项 | 状态 | 证据 / 缺失 |
|---|---|---|
| **6.1 远端落位** | **已完成【已证实】** | ① `config.local.yaml:41-43`：`device:` → `#name: "10.147.18.245:5555"`（已注释）→ `name: "goldens-galaxy-note9.tail70818.ts.net:5555"`；② `adb devices -l` 恰好 `emulator-5554` + `goldens-galaxy-note9.tail70818.ts.net:5555`（唯一手机 transport，transport_id:58，等于配置值），探活 rc=0；③ `appium.sh` 面板已重启：主脚本 `134280` @00:13:50、看门狗 `134341` @00:14:05、node `134342` @00:14:05，`/status` 200 ready v2.13.1；④ 旧 ` M appium.sh` 脏改动已消失（`git status --short` 仅 `?? 200/260/300`），`appium.sh` sha256 前 16 位 `7def062c5811fcd8` 与本地 `99e3e1f` 一致；⑤ `output of adb devices` 未见残留旧 `10.147.18.245` transport |
| **6.2 真机破坏性验收** | **未完成【已证实缺失】** | 本轮阶段一遵守禁令未做 `adb disconnect`；未见验收记录/`driver.reinit.ok` 由断链触发的样本（当前构建 C `driver.reinit.*`=0）；待验收节点执行并留存 ≤120s 修复、`state.ready` 恢复、`emulator-5554` 未受影响的证据 |
| **6.3 验收制品与报告** | **未完成【已证实缺失】** | 本地 `docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/` 不存在；`docs/patrol/run71-adb-recovery-report.md` 不存在；当前 run 目录无 `radar_timeout_page_source.xml` 等验收制品（验收目录应另行创建） |
| **6.4 squash 合并 → 远端部署 → 部署后复核** | **已完成【已证实】** | PR #616 `state=MERGED`、`mergeCommit=99e3e1f3d9248917cdfbff43659af874b3af82ad`（单 squash 提交，mergedAt 00:12:11 CST）；远端 `git reflog`：`00:12:21 checkout main`、`00:12:27 pull Fast-forward` 至 99e3e1f；远端服务/Appium/看门狗 00:12:28–00:14:05 重启并健康运行（本轮快照 1/3）；部署后复核由本轮健康检查给出（9h01m20s 连续健康、C 0 E/TB） |
| **6.5 归档报告、关 issue、清理 worktree/分支/agent** | **未完成【已证实缺失】** | issues #610/#615 仍 `OPEN`（未附 PR 链接关闭）；本地无 run71 归档提交（本阶段按要求不 commit）；`git worktree list` 仅主工作区 `main`（无 linked worktree），但远端 `origin/feat/adb-endpoint-and-transport-recovery` 分支仍存在（`git ls-remote` 指向 `4aa9598d`）；`openspec/.../tasks.md` 未勾选；agent/worker 关闭由编排者收尾负责 |

---

## 6. 遗留项逐条结论（汇总）

| 编号 | 本轮结论 | 关键证据 |
|---|---|---|
| **run69-P1** `accompany_user` stale `userRoot` 退避重试（AC-P1-PROD） | **当前构建未触发 / 未验证（DEFER）**；24h 旧构建 pre-fix 有 1 次旧缺陷样本（14:10:34，非当前构建） | C 新 marker 全 0 / 旧签名全 0；C `accompany_user` 18 行、`/seat` 3 次均业务拒绝；旧构建 edc4b62 14:10:34 `Error accompanying user` E/TB + `Failed to accompany user` StaleElementReferenceException |
| **run69-P2** `/radio radar` 超时 15→30 + 取证（AC-P2-PROD） | **当前构建未触发 / 未验证（DEFER）**；旧构建 pre-fix 15:00 有 15s 超时样本；15:00 本轮窗口未到 | C marker/xml/page_source/keyword_15 全 0；当前 run 仅 events+status；edc4b62 15:00:26/47 `Radar page did not become ready within 15s`×2 + `Playback failed`×2 |
| **run68 AC-FIX-REGRESSION** 资料卡收尾级联 | **当前构建继续生效【已证实】** | C `资料卡已收起`=1（08:29:41，`/admin` 业务拒绝 `你已经是管理员了` 后正常收起）；`资料页在屏但缺少底栏判据`=0、`close_button_1`=0、`dismiss_admin_confirm`=1；无旧级联签名（C） |
| **AC-LIVE** 资料卡关闭与公屏发送顺序 / `Cannot seat` / 57 字符 | **当前构建未触发 / 未验证（DEFER）；正向路径健康** | C `Cannot seat`=0、retry marker=0、`sent:false`=0、screen 22 全 true、消息长度 4–31（无 57）、`suppressed`=42；旧历史 57 字符 `sent:false` 在 A 窗口外 |
| **AC-CONTENTION** 巡检脚本自身资源争用 | **按纪律执行【已证实】；因果未证实（DEFER）** | 6 主日志 + 11 events 目录 + 6 chat 文件（17+6 文件）流式；主日志+events 37,498,313 B / 4.8s / maxrss 20,952 KB；无 artifacts 全量内容扫描、无历史全量 grep；执行于 09:10–09:22 低负载窗口 |
| **AC-PROD** 部署后运行态连续性 | **部署后（00:20:20→09:21:43）连续健康【已证实】；run70→本轮首快照包含旧构建事故/操作者停止（已记录）** | C PID 未变、`Application stopped`=0、`logger 设置完成`=2、events 非 INFO=0、status 收敛；时间线见 §3.1（旧构建 22:26–00:12 故障/手动停止/重启；00:12 部署 99e3e1f） |
| **D4 / M1 / W2** request_timeout / bounded watchdog 首个真机样本 | **旧构建 8564368 命中首个样本（B 段 22:31–22:41）：`driver.request_timeout`=31、reinit.error=36、recovery.failed=36、`_BoundedHTTPConnection` 报错；当前构建 C=0，修复验证待 #615 T6.2** | B events `163159`/`235741`；`22-41-57.log:3178–3374`；C `driver.*`/`recovery.*`/`bounded_connection`=0 |
| **M2 / M3 / W1** #603 `NoneType` / #604 Appium 会话诊断 / `invite_user_to_seat` 90s 超时 | **M2 全窗口未触发/未验证；M3 旧构建 22:26 起 7 次 `[Appium 会话诊断]` 命中（当前构建 0）；W1 无 90s 超时样本/未验证** | `NoneType`/`does not support item assignment`/`Error updating playback info cache`=0；B `初始化 Appium Remote Driver 失败`=7 含 Appium 会话诊断；`HTTPConnectionPool`/`Read timed out`=0；C 自动邀请有业务样本无超时 |
| **P2-A** 暂停/swipe 降级 | **当前构建未触发/未验证** | C `Swipe action rejected by driver`=0、`运行时已暂停，中止扫描`=0、无暂停；B 旧构建 23:59:42 `_perform_swipe` Traceback×1（重启尾段，非 `!stop` 暂停）；A 无 `Error performing swipe` |
| **P2-B** 邀请 stale 重试 | **当前构建未触发/未验证** | C `点击邀请按钮失败`=0、`重试点击邀请按钮失败`=0、`StaleObjectException`=0、`未找到座位面板按钮`=0；C 自动邀请 9 次锁事件/10 条日志，无重试路径 |
| **P2-C** 输入框入口重试 | **当前构建未触发/未验证（DEFER）；无复发** | C `cannot find input box entry`=0、`input_box_entry` 10s=0、`runtime paused, message not sent`=0、`sent:false`=0、`Cannot seat`=0 |
| **P2-D** resume 重连重试 | **当前构建未触发/未验证** | C `toggle_paused`=0、`Failed to switch to Soul app`=0、无 driver.reinit 样本 |
| **P2-E** QQ 音乐搜索入口回退 | **当前构建未复现（首试成功），回退分支未验证** | C `Played started`=9 全部 playlist 成功；`Opened QQ Music search page`=0、`Search entry not found`=0、`Failed to query music in playlist`=0 |
| **P2-F** 补漏锚点归一 | **当前构建未触发/未验证** | C `补漏锚点未找到`=0；`chat_backfill` 15/15 锁平衡；无 `scroll ... 达到最大滑动次数` C W |
| **O1** `avatar_card` E 复发/周期 | **当前构建未复发；旧构建 B 23:59:41 命中 1 次** | C `avatar_card` E=0；B 旧构建 23:59:41 `Seat 1: tapping the avatar did not open a seat card within 4.0s`，随 reinit 恢复；观察项维持 |
| **O2** P2-C marker 频率 | **当前构建无（0）** | C `cannot find input box entry after one retry`/`sent:false`/`input_box_entry` 10s 全 0 |
| **O3** Timer 运营态 | **当前构建正常准点，11 次触发全部成功；`timers_running=true`** | 01:00–09:00 逐条见 §3.2；`Playback started`=9、`failed/rejected`=0；00:00 属旧构建/当前构建未启动；23:00 旧构建停机错过；15:00 未到 |
| **O4** run59-P2-1 礼物跨批去重 | **当前构建无样本，未验证** | C `Gift received`=0、`Enqueued thank-you`=0（B/A 也无正向样本） |
| **O5** 其它验证项 | **部分：`/admin` 已管理员分支命中且收尾成功；其余无样本/未验证** | C 08:29:41 `/admin` `你已经是管理员了` → `资料卡已收起`；`AlreadyRoomAdmin`=0、`补漏锚点未找到`=0、`#596` bounded_connection 主日志 0、脚本化真机 E2E 未做；`#598` 10min 退避在 C 无样本 |
| **O6** D 级与常规核对 | **锁平衡、D 级无新问题；当前构建无正向 Gift 样本** | C `play_mode_key drift`=0、`Online users count mismatch`=0、`room_name_in_dialog`=12（D）、`_toggle`=0、ui_lock 71/71（snapshot 3 74/74）、chat_backfill 15/15；`:play`/`:next`/`/pack` 当前构建无样本；`/admin` 业务拒绝成功收尾 |
| **O7** run66/run68 rescan stale `userRoot` | **当前构建未复发** | C `expand_rescan_and_collapse` W/E 0（`expand_rescan_and_collapse` 6 行均为 INFO/D；`座位面板展开失败`=0）；`accompany_user` 未触发重绘分支（见 run69-P1） |
| **O8** 无线 ADB 链路稳定性 | **当前构建稳定；旧构建事故风险由新看门狗覆盖，待 #615 真机验收** | C `driver.reinit.error`=0/`recovery.failed`=0/`timed out after`=0；三次快照 adb 双设备、探活 rc=0（32–119ms / 66–70ms）；旧构建 B 22:26 事故事实保留 |
| **run70 观察项①** `react_to_page` 非就绪空窗 | **当前构建未再现，未升级** | C 缺锚 W=0、after-recovery W=0、`Unknown page recovery failed`=0；旧构建 B 23:22–23:59 7 条 `No events triggered` 属重启扰动 |
| **run70 观察项②** 座位身份冲突幽灵 | **当前构建未再现；B 旧构建 21:52:06 1 次** | C conflict/ghost=0；B `21:52:06` Joyer [7,9] 清 seat 7；无命令失败；观察项维持 |
| **run70 观察项③** `state.ready` gap | **当前构建 max 118s（01:01–01:03 Timer 链工作窗），`>90=1`、`>300=0`；无暂停；未升级** | C top gaps/归因见 §3.3；B 旧构建 3180s/2185s/394s 已归因事故/暂停/重扫 |

---

## 7. 问题分级与必修项清单（给下游节点）

### 7.1 分级

- **P0**：当前构建无（进程/Appium/adb/状态健康，无停机）。
- **P1（旧构建事故，已由 99e3e1f 替换）**：12-21 22:26–22:41 旧构建 8564368 ADB/Appium 失联导致 35 次 recovery 失败/31 次 request_timeout，随后人工停止并重启；当前构建已部署 99e3e1f，但新看门狗修复能力**尚未真机验收**。
- **P2**：当前构建无新 P2 功能缺陷；旧构建 23:59 重启扰动签名均为旧构建。
- **进入修复链**：**是，判定 A**——触发条件 ④（open issue #610 / #615 `ready-for-agent`），并非当前构建代码缺陷驱动。
- **必修项**：见 §7.2（全部为 #615 T6 剩余验收/制品/归档与 #610 T1–T5 核对/tasks.md 修正；**无新增产品代码改动**；若验收发现看门狗缺陷，再由修复节点接手）。

### 7.2 必修项清单（现象 / 根因文件:行 / 建议修复范围 / 下游节点）

| # | 现象 / 需求 | 依据 / 根因文件:行 | 建议修复/交付范围 | 下游节点 |
|---|---|---|---|---|
| **1** | **#615 T6.2 真机破坏性验收未做**：新看门狗修复路径尚无真机验证；需 `adb disconnect <endpoint>` 制造断链，验证 ≤120s 内 `adb_repair` 修复、`driver.reinit.ok`、`state.ready` 恢复、`emulator-5554` 不受影响 | `issue #615`（https://github.com/forchain/UShareIPlay/issues/615）；`appium.sh:153-177`（adb_repair）`:182-218`（watchdog_loop）`:242-251`（启动看门狗）；`openspec/.../specs/transport-recovery/spec.md`；`docs/adr/0014-…md` | 验收节点在远端执行受控断链，全程留证（时间线、看门狗 stdout、events `driver.reinit.ok`/`state.ready`、adb devices/emulator 探活）；若修复未达 ≤120s 或会话未恢复，立即升级修复节点定位 `appium.sh`/`src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py` | **验收节点**（若失败 → 修复节点） |
| **2** | **#615 T6.3 验收制品与报告缺失**：`docs/acceptance/blackbox-acceptance/2026-12-21-adb-endpoint-recovery/` 与 `docs/patrol/run71-adb-recovery-report.md` 不存在 | `issue #615`；`ls docs/acceptance/...` 无目录；`ls docs/patrol/run71-adb-recovery-report.md` 不存在 | 验收节点留存黑盒验收产物（命令、时间戳、输出、events 摘录、adb 前后状态）并写 `docs/patrol/run71-adb-recovery-report.md`；按项目验收规范不降低判据 | **验收节点** |
| **3** | **#615 T6.5 / #610 收尾未完成**：issues #610/#615 仍 OPEN（未附 PR #616 链接）；`openspec/changes/adb-endpoint-and-transport-recovery/tasks.md` 59 行全 `[ ]`（与 T1–T5 已落地不一致）；run71 报告未归档提交；远端分支 `feat/adb-endpoint-and-transport-recovery` 仍存在；`docs/patrol/run71-*.md` 未提交 | `gh issue list --state open`；`grep -c '\[x\]' tasks.md`=0；`git ls-remote --heads origin feat/adb-endpoint-and-transport-recovery` → `4aa9598d…`；`git worktree list` 仅主工作区 | 收尾节点：归档/提交本轮报告（显式 `git add` 两个报告文件，勿加 `.commandcode/`），更新 tasks.md T1–T5（及 T6.1/T6.4）复选框或备注，附 PR #616 链接关闭 #610/#615（若终止验收通过后统一关闭 #615，再关 #610 并互链），清理远端分支/agent；不手工打 tag | **收尾节点**（PR/归档由流程决定；如需 PR 改动，PR 节点） |
| **4** | **#610 T1–T5 落地核对（已核实，无需代码修改）**：ADR/OpenSpec/GLOSSARY、config.yaml reconnect、docs/config.md、appium.sh、tests 均已落地；仅 tasks.md 复选框未勾 | 见 §5.1（`config.yaml:726-745`、`docs/config.md:81/271-278`、`appium.sh:10-258`、`tests/test_appium_script.py` 8 tests、`GLOSSARY.md:129-142`） | 修复节点核对后确认无语义代码改动（worktree 若无代码变更可空过）；tasks.md 状态修正归收尾（或合并到 #610 交付说明）；提醒不要新建兼容层/双轨 | **修复节点**（核对；无代码改动） |
| **5** | **#615 §6.1/§6.4 已完成，仅需复核记录**：远端落位、squash 合并、远端部署均已达成 | 健康报告 §2 / §3；`config.local.yaml:41-43`；`adb devices` transport_id 58；appium.sh sha `7def062c5811fcd8`；git reflog 00:12:21/00:12:27；PR #616 MERGED 99e3e1f | 无需再次部署；部署节点可只读复核远端当前状态并记录；验收节点直接使用当前构建 `99e3e1f` 做 6.2 | **部署节点**（仅复核记录；无需动作）/ 验收节点引用 |

- **修复节点额外提示**：本轮不改代码；若修复节点需要检查当前构建，可复查 `appium.sh` 的看门狗写日志路径（稳态零输出）与 `tests/test_appium_script.py`；无必须修复的产品缺陷被本轮巡检证实。**注意：旧构建事故（22:26–22:41）的证据表明 ADB 传输失效场景真实存在，但当前构建的新看门狗是否能在真机上按时修复，必须由 #615 T6.2 验收回答，不能仅凭 9h 稳态无修复动作宣称「已验证修复」。**

---

## 8. 判定：**A（进入修复链）**

| 触发条件 | 本轮结果 | 证据 |
|---|---|---|
| ① 官方窗口内存在周期性/轮询驱动 W/E | **当前构建 C 不成立**（1 条 W 事件驱动、0 E/TB）；**24h 旧构建含事故驱动重试/旧缺陷**，非当前构建轮询稳态告警；看门狗稳态零输出 | §2.3、§3.4 |
| ② Traceback 增长 / 当前构建新发 Traceback | **当前构建不成立**（C TB=0）；**24h 有 2 条均旧构建**（14:10 pre-fix P1、23:59 旧构建重启）；B 段旧构建新增 1 条 Traceback（23:59:42） | §2.3、§3.1 |
| ③ 可复现功能缺陷或服务行为异常 | **当前构建不成立**（C 命令 17 ok/3 业务拒绝、Timer 11/11 成功、无功能失败）；旧构建 22:26–22:41 故障已由部署 99e3e1f 替换，修复/验收待 #615 | §2.2、§3.1、§3.2 |
| ④ 需要修的 open issue（含 ready-for-agent） | **成立**：open issue #615、#610（均 `ready-for-agent`；PR 616 未关闭它们）；本轮纳入开发计划清单非空 | §4、§5 |
| ⑤ 服务进程健康但行为异常 | **当前构建不成立**：健康报告三次快照全绿；行为面正常（无新 W/E/TB、无锁异常、status 收敛） | 健康报告 §2、§3.2–3.3 |

**结论：本轮判定 A（进入修复链）。** 驱动因素为 **④（#610 / #615 open ready-for-agent）** 及 #615 T6 剩余的真机验收/制品/归档；**当前构建 `99e3e1f` 本身无新增必修代码缺陷**。#615 §6.1/§6.4 已完成；下一步由验收节点执行 T6.2/T6.3（真机破坏性验收 + 制品报告），收尾节点执行 T6.5（归档、关 issue、清理）与 tasks.md 修正；#610 T1–T5 已落地核对完成（无代码改动）。**不宣称 run69 P1/P2 已修复，不宣称看门狗修复路径已验证**。

---

## 9. 下一轮 / 下游关注点

1. **#615 T6.2（顶优先级）**：在 99e3e1f 上做受控 `adb disconnect goldens-galaxy-note9.tail70818.ts.net:5555`，核对看门狗 stdout 的 `repair start/ok`、`adb devices` 恢复、`driver.reinit.ok`/`recovery.reinitialized` 与 `state.ready` 恢复（≤120s），确认 `emulator-5554` 保持在线；若失败按修复节点处理并保留 `appium.sh` 日志/事件证据。
2. **#615 T6.3/T6.5 与 #610 收尾**：生成验收目录/报告；关闭 #610/#615（附 PR #616 链接）；勾选/校正 `openspec/changes/adb-endpoint-and-transport-recovery/tasks.md`；归档本轮报告；清理远端 `feat/adb-endpoint-and-transport-recovery` 分支（如策略允许）与 agent。
3. **run69 P1/P2 真机复验**：下一个 15:00（12-22 15:00，`keyword_15`，`timers_running=true`）核对 new radar 30s 超时+取证；遇到 `/seat` 重绘场景核对 P1 新 marker；均不得提前写「已修复」。
4. **看门狗稳态持续观察**：下一轮继续核对 `adb-watchdog/repair/probe failed` 是否保持 0（稳态零输出）、`adb devices` 是否始终仅一条手机 transport、`emulator-5554` 是否不受影响；如出现误伤/无修复立即升级。
5. **当前构建运行期观察**：`state.ready` 118s 工作窗（01:00 Timer 链）与 `seat_auto_invite` 工作窗是否增长；`No occupant for seat` 是否仍是散点事件；`react_to_page` 空窗、座位幽灵是否再现在 99e3e1f；D4/M1/W2/M2/M3/W1/P2-A~F 的后续真机样本。
6. **旧构建事故后续**：22:26–22:41 的 ADB transport 失效根因（设备/网络/Tailscale）未完全证实；若 #615 验收发现问题或新构建再次出现 `driver.request_timeout`，按 `appium.sh:153-218` 与 `src/ushareiplay/adapters/outbound/appium/driver_lifecycle.py` 联动排查。
7. **纪律**：继续只读明确列出的少数 run 目录 + 流式处理；禁止全量 `glob artifacts/2026*`；不重复历史全量日志 grep；保留历史 `/tmp/run6x_*`、`run64_*`–`run70_*`、`run71_*` 文件；不触碰本地 `.commandcode/` 与远端 `?? 200/260/300`、`config.local.yaml`、`room_state.json`。

---

## 10. 量化总结与证据文件

- **官方窗口（终点 09:10:46）**：主日志 A 24h = **9,321**（D3,936 / I4,049 / W116 / E41 / C108 / NONE1,071；TB2）；B = **2,240**（D652 / I946 / W35 / E40 / C22 / NONE545；TB1）；C = **1,855**（D690 / I1048 / W1 / E0 / C20 / NONE96；TB0）；C_not_B = **0**；B\C = 385 行（旧构建尾）。events A 24h = **63,305**（INFO 63,164 / WARNING 69 / ERROR 72）；B = **5,968**（INFO 5,827 / WARNING 69 / ERROR 72）；C = **53,630**（全 INFO）；chat A/B/C = 692 / 110 / 133（全 W0/E0）。
- **快照 1→3 复核（09:10:46→09:21:40）**：主日志 1,855→1,910 行（W1/E0/TB0 不变）；events 53,628→54,706 全 INFO；`state.ready` 17,821→18,178；`message.dispatch.screen` 22/22 全 true；`status.json` 收敛；看门狗进程/`sleep 30`/adb transport 全程一致。
- **证据文件（远端 `/tmp/run71_*`）**：`run71_snap1.out`、`run71_snap2.out`、`run71_snap3.out`、`run71_meta.out`、`run71_dirs.out`、`run71_an.out`、`run71_detail.out`、`run71_incident.out`、`run71_evdetail.out`、`run71_chat.py`、`run71_logkeys.py`；脚本 `run71_snap.py`、`run71_snap2.py`、`run71_an.py`、`run71_detail.py`、`run71_meta.py`、`run71_dirs.py`、`run71_incident.py`、`run71_evdetail.py`、`run71_chat.py`、`run71_logkeys.py`。
- **巡检脚本纪律**：主日志 6 文件 + events 11 目录 = 17 文件 / 176,216 行 / **37,498,313 B**，elapsed **4.8s**，maxrss **20,952 KB**；chat 6 文件 129,139 B；合计约 **37.63 MB（35.88 MiB）**；无 artifacts 全量内容扫描、无历史全量 grep；快照脚本 3 次流式读当前 events（每次约 12 MB）；执行于 09:10–09:22 低负载窗口。
- **本地状态**：仅新增 `docs/patrol/run71-health-report.md` 与 `docs/patrol/run71-patrol-report.md`；未 `git add`/`commit`/`push`；未改产品代码/测试/配置；未建分支/worktree；`.commandcode/` 保持未跟踪；远端未改任何源码/配置/遗留物、未做破坏性验收。

> 报告结束：run71 判定 **A（进入修复链）**——实际动作集中在 #615 T6.2/T6.3 真机破坏性验收与制品、T6.5 收尾关单，及 #610 T1–T5 落地核对/tasks.md 修正；当前构建 `99e3e1f` 健康，看门狗运行且稳态零输出，无新增产品代码修复项；旧构建 8564368 的 ADB/Appium 事故证据仅用于验收背景，不作为当前构建回归。
