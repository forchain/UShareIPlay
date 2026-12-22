# run72 验收报告（#618 / PR #619：控制台中文退格只删半个字符）

- Run id：`run_72cjkfix`
- Task / Dispatch：`task_81692780a712` / `ctx_e76f8d3cf9fb`
- 被验 PR：[#619](https://github.com/forchain/UShareIPlay/pull/619)（`fix/cjk-console-backspace-delete` @ `308b26d` → `main` @ `76e852c`，修复提交 `11cc239`，关联 `Closes #618`）
- 验收目录：`docs/acceptance/blackbox-acceptance/2026-12-22-cjk-console-backspace/`
- 总体判定：**PASS**
- 合并与部署建议：**GO**（注：真实服务面板人工中文退格与部署后新构建验证为 DEFER / 未验证，需部署后人工复核）

---

## 1. 逐条验收项结果

| 编号 | 验收项 | 状态 | 证据级别 | 关键证据 |
| --- | --- | --- | --- | --- |
| AC-001 | 真实 `_console_input()` 路径单次中文退格整字删除，无 `U+FFFD` | **PASS** | 已证实 | `evidence/probe-fixed.txt`：3 条路径（`direct_input`/`command_prompt`/`console_mode_prompt`）单退格 `期`/`昨`/`测试中文` 全过，`fffd=False` |
| AC-002 | 真实 `_console_input()` 路径连续两次中文退格删除两个完整中文字符 | **PASS** | 已证实 | `evidence/probe-fixed.txt`：3 条路径 `Comm期昨` + `0x7f 0x7f` 均精确返回 `'Comm'` |
| AC-003 | 独立探针红绿对照（`76e852c` 失败 vs `308b26d` 通过） | **PASS** | 已证实 | `evidence/probe-unfixed.txt`：3/15 passed, 12 failed；`evidence/probe-fixed.txt`：15/15 passed, 0 failed |
| AC-004 | `!stop` 命令读取、`ConsoleLogMuter` unmute 与 console 定向回归 | **PASS** | 已证实 | `evidence/pytest-console.txt`：**32 passed in 1.38s**；探针 `!stop` 与 `muted_after=False` 全过 |
| AC-005 | 全量 pytest 回归（独立重跑） | **PASS** | 已证实 | `evidence/pytest-full.txt`：**3388 passed in 327.21s (0:05:27)** |
| AC-006 | 远端只读健康复核（≥2 次快照，间隔 ≥5 分钟） | **PASS** | 已证实 | Snapshot #1 (`15:00:28`) & #2 (`15:07:42`，间隔 **7m14s**)：PIDs 稳定、Appium 200 `ready:true`、adb 双设备 `device`、`status.json` 收敛 `Soul/InChatReady`、events 非 INFO 零新增 |
| AC-007 | 真实服务面板人工输入中文 + 退格，及部署后新构建验证 | **DEFER** | 未验证 | 禁止向服务面板注入文本（run22 事故）；PR 尚未部署 |

---

## 2. 独立 PTY 探针红绿对照原始输出

对照方式：独立脚本 `probes/cjk_backspace_probe.py`（未复用 `tests/test_console_input_backspace.py`）通过 `git show 76e852c:src/ushareiplay/bootstrap/runtime_loop.py` 将未修复版本提取至临时目录，与当前 HEAD `308b26d` 使用同一套 `pty.openpty()` + 清除 `IUTF8` + `select` 探针逻辑对比。

- 注：`E6 9C 9F` 实际为 `期`（`U+671F`），`E6 98 A8` 为 `昨`（`U+6628`）；探针同时覆盖两字。

### 未修复（`76e852c` — 红）

```text
=== CJK BACKSPACE PTY PROBE | mode=unfixed | base_ref=76e852c ===
[FAIL] path=direct_input case=single_qi_bs actual='Comm' expected='Comm' fffd=True readline_before=False readline_after=False muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D', 'U+FFFD']
[FAIL] path=direct_input case=single_zuo_bs actual='Comm' expected='Comm' fffd=True readline_before=False readline_after=False muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D', 'U+FFFD']
[FAIL] path=direct_input case=double_cjk_bs actual='Comm期' expected='Comm' fffd=True readline_before=False readline_after=False muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D', 'U+671F', 'U+FFFD']
[FAIL] path=direct_input case=partial_4cjk_1bs actual='测试中' expected='测试中' fffd=True readline_before=False readline_after=False muted_after=False codepoints=['U+6D4B', 'U+8BD5', 'U+4E2D', 'U+FFFD']
[PASS] path=direct_input case=cmd_stop_sanity actual='!stop' expected='!stop' fffd=False readline_before=False readline_after=False muted_after=False
...（command_prompt 与 console_mode_prompt 结果完全一致，详见 evidence/probe-unfixed.txt）...
SUMMARY mode=unfixed: 3/15 passed, 12 failed
EXIT=1
```

### 已修复（`308b26d` — 绿）

```text
=== CJK BACKSPACE PTY PROBE | mode=fixed | base_ref=76e852c ===
[PASS] path=direct_input case=single_qi_bs actual='Comm' expected='Comm' fffd=False readline_before=False readline_after=True muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D']
[PASS] path=direct_input case=single_zuo_bs actual='Comm' expected='Comm' fffd=False readline_before=False readline_after=True muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D']
[PASS] path=direct_input case=double_cjk_bs actual='Comm' expected='Comm' fffd=False readline_before=False readline_after=True muted_after=False codepoints=['U+0043', 'U+006F', 'U+006D', 'U+006D']
[PASS] path=direct_input case=partial_4cjk_1bs actual='测试中' expected='测试中' fffd=False readline_before=False readline_after=True muted_after=False codepoints=['U+6D4B', 'U+8BD5', 'U+4E2D']
[PASS] path=direct_input case=cmd_stop_sanity actual='!stop' expected='!stop' fffd=False readline_before=False readline_after=True muted_after=False
...（command_prompt 与 console_mode_prompt 结果完全一致，详见 evidence/probe-fixed.txt）...
SUMMARY mode=fixed: 15/15 passed, 0 failed
EXIT=0
```

---

## 3. 远端只读健康对比（`ushare-play-103`）

| 指标 | Snapshot #1 (`15:00:28`) | Snapshot #2 (`15:07:42`, +7m14s) |
| --- | --- | --- |
| HEAD / Tag | `2fac9ac0` / `v0.358.3` (`main`) | `2fac9ac0` / `v0.358.3` (`main`) |
| 核心 PIDs | `133784` / `133811` / `133814` / `134342` | 相同，无重启 |
| Appium `/status` | HTTP 200 `ready:true` (2.13.1) | HTTP 200 `ready:true` (2.13.1) |
| `adb devices` | 双设备均 `device` | 双设备均 `device` |
| `status.json` | `Soul/InChatReady`, `unlocked`, `queue=1`, `FM15321640` | `Soul/InChatReady`, `unlocked`, `queue=0`, `FM15321640` |
| 主日志大小 / 尾 2000 行 | `469549` B | `474239` B (`W=4 E=2 C=16 TB=0`) |
| `events.jsonl` 非 INFO | `{'ERROR': 8, 'WARNING': 4}` | `{'ERROR': 8, 'WARNING': 4}`（零新增） |

---

## 4. 必须如实标注的未验证项（DEFER）

1. **真实服务面板人工输入中文 + 退格的实机观感复核**：PTY 探针已在真实代码路径上证实整字删除，但远端服务面板禁止 agent 注入文本（避免 stdin 被转发进 Soul 房间触发 run22 事故），**生产面板内人工交互仍需部署后由人工手工输入中文 + 退格复核**。
2. **部署后新构建验证（含 Linux GNU readline 实跑）**：本次验收在合并/部署之前完成，本地环境为 macOS（libedit readline）。生产构建切换与 GNU readline 行为需由下游部署节点与人工复核。

---

## 5. 隔离模式披露

任务禁止启动子 agent，且要求读取 `docs/patrol/run72-fix-report.md` 与 `RuntimeLoop._console_input()`，因此本次按 `blackbox-acceptance-gate` 的 **degraded isolation mode** 执行，但探针为完全独立重写并直接采集外部可观测 PTY 输出与全量 pytest 结果。

---

## 6. 建议

**GO**：所有可自动化的核心验收项（独立 PTY 探针红绿对照、三条真实输入路径、console 定向回归、全量 3388 测试、远端只读健康双快照）全部 **PASS**。建议下游合并 PR #619 并执行部署；部署后安排人工在服务面板输入中文 + 退格做最终复核。
