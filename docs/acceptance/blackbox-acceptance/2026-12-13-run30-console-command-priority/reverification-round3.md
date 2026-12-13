# run30 #582 / PR #584 第 3 轮独立复验报告

- 复验对象：PR `forchain/UShareIPlay#584`，分支 `fix/run30-console-command-priority`
- 复验 head：`9a023f35f5383561f3414bc25f7c7152c0f2d5a8`（`9a023f3`，第 3 轮收口）
- 关键修复提交：`316257d`（R1/R2 行为修复）、`9a023f3`（删除旧形状兼容层）
- 复验方式：验收方自写探针（不 import 实现方测试模块），在同一 worktree 独立重跑；全量 `uv run pytest` 自行执行。
- 时间基准：2026-12-13 23:56 CST（UTC+08:00）
- 边界：未合并、未部署、未关闭 #582、未修改 `src/` 生产代码。

## 0. 总判定

| 项 | 结论 |
|---|---|
| **总判定** | **PASS（离线独立复验）** |
| 核心 8 项（`run30_blackbox_probe.py`） | **8/8 PASS**（repro=0 failed=0 skipped=0） |
| 风险探针（`run30_risk_probe.py`） | **R1_defect=0；R2_defect=0**（r1a=0 r1b=0 r2a=0 r2b=0 r2c=0） |
| 契约探针（`run30_contract_probe.py`，本轮新增） | **7/7 PASS** |
| 全量 `pytest -q` | **3248 passed**，0 failed，287.97s，exit 0 |
| 静态合规 | 旧错误串 0 命中；无 `_as_deferred`/`LEGACY_OPERATOR`/空 `error` 键别名；让位结果唯一来源为 `shared/results.py` |
| 让位形状 | 每个出口均为 `{"deferred": "operator_pending"}`（无 `error` 键） |
| R2 恰好补发一次 | 同批普通发言 / 命令执行期普通输入 / 命令回显与回复 三情形均不丢不重 |
| 真机时延 <30s | **deferred（需部署后确认）** |
| 30–60min 跨整点 soak | **deferred（需部署后确认）** |
| 取消后不落库 | **deferred（需部署后确认）** |
| **是否允许下游 squash 合并并部署** | **允许**（离线判据全部通过）；部署后仍须按 deferred 清单复核 |

> 未验证项仅限必须部署到真机才能观测的三条（时延、soak、取消落库日志），不构成离线 PASS 的反例；本节点不自行合并/部署。

## 1. 探针口径更新（验收方自持，实现方未改动）

按新契约更新探针，其余判据口径不变：

- `probes/run30_blackbox_probe.py`：AC-A6 断言由旧形状 `{"error": "deferred: operator command pending"}` 改为新形状 `{"deferred": "operator_pending"}`；AC-A1~A5、A7、A8 不变，仍 8/8 PASS。
- `probes/run30_risk_probe.py`：R1a/R1b 的 fake 返回值改为新形状；R2a/R2b/R2c 判据保持原口径。
- 新增 `probes/run30_contract_probe.py`：独立核对「让位在每个出口都走新形状」与「R2 恰好补发一次」的三类情形。

## 2. 核心 8 项结果（head 9a023f3）

```text
PASS|AC-A1|executed=['chat_messages'] triggered=1 input_pending=False queued=['/skip']
PASS|AC-A2|routed=1 queued=['/skip'] second_route=0 pending=False screen=['[人工] hello']
PASS|AC-A3|cross_source=['/skip', '/info', ':timer batch', ':screen reply'] same_source_fifo=['/skip-one', '/skip-two', ':timer batch']
PASS|AC-A4|deferred=(0,0) size_after=0 resumed=(1,1) operator=(1,1) received=['/skip']
PASS|AC-A5|before_lock=(result=False,expanded=False,scrolls=[]) mid_scan=(result=False,apply_calls=0,collapsed=1,scrolls=[0, 0])
PASS|AC-A6|result={'deferred': 'operator_pending'} ui_calls=[]
PASS|AC-A7|result={'skipped': True, 'reason': 'operator_pending'} draft_kept='晚安'
PASS|AC-A8|sync_stop=True paused_blocks_drain=True meta_only_retains=True(retained=['/skip']) pause_precedes_input=True
SUMMARY|total=8|passed=8|repro=0|failed=0|skipped=0
```

## 3. R1/R2 风险探针结果（实测值）

```text
PASS|R1a :seat rendered=None | :seat 3 <user> rendered=None
PASS|R1b warnings=['post_party_create_automation not initialized; skip auto commands'] deferred_info=['Owner seating deferred for operator command; will retry shortly'] retry_scheduled=True
PASS|R2a normal utterance result={'deferred': 'operator_pending'} recorded_as_own=False retry_store=True ui_calls=[]
PASS|R2b same-batch send observations=[('[人工] hello1', False), ('[人工] hello2', False)]
PASS|R2c non-meta input retained in input_queue during command execution = 0
SUMMARY|R1_defect=0|R2_defect=0|r1a=0 r1b=0 r2a=0 r2b=0 r2c=0
```

- **R1_defect = 0**：`:seat` / `:seat 3 <user>` 的让位不再套 error_template、不发房间消息；建房后安排房主座位不再打 `Failed to seat owner` WARNING，改为 INFO + 有界重试（`retry_scheduled=True`）。R1b 中仅剩一条与本问题无关的既有 WARNING：`post_party_create_automation not initialized`。
- **R2_defect = 0**：普通欢迎/回复在 pending 时进入 `_pending` 缓冲（`retry_store=True`）；同批普通发言逐条发送时 `has_pending_input()` 均为 False；命令执行期间普通输入被搬出 `input_queue`（retained=0），不再整个命令期压住公屏输出。

## 4. 三项合规核对

### 4.1 旧形状与兼容层已彻底删除

- `grep -rn "deferred: operator command pending" src/ tests/ --include='*.py'` → **0 命中**（grep_exit=1）。
- `grep -rn "_as_deferred\|LEGACY_OPERATOR\|legacy_deferred" src/ tests/ --include='*.py'` → **0 命中**。
- `grep -rn '"error": ""' src/ tests/ --include='*.py'` → **0 命中**（无空 error 键别名）。
- 让位结果唯一生产者：`shared/results.py::operator_deferred_result()` → `{"deferred": "operator_pending"}`；生产代码三处产出点（`soul_handler.py:144`、`seat/use_cases.py:1637`、`seat/use_cases.py:1739`）全部经该 helper；`is_operator_deferred` 只认 `deferred == operator_pending`。

### 4.2 让位结果在每个出口都走新形状（契约探针 7/7）

```text
PASS|EXIT-seat|raw :seat={'deferred': 'operator_pending'} raw :seat3={'deferred': 'operator_pending'} rendered :seat=None rendered :seat3=None
PASS|EXIT-send_message|result={'deferred': 'operator_pending'}
PASS|EXIT-after_create|failed_warning=False informs_deferred=True retry_scheduled=True
PASS|EXIT-seat_service|find_owner_seat={'deferred': 'operator_pending'} accompany_user={'deferred': 'operator_pending'}
```

覆盖 `:seat` / `:seat 3 <user>`（chat/seat.py）、`SoulHandler.send_message`、建房后安排房主座位（room/use_cases.py）、`SeatService.find_owner_seat` / `accompany_user`（通过 `OperatorPreemption` 步骤边界让出实际触发）。

### 4.3 R2「延迟后恰好补发一次」三情形（不丢不重）

```text
PASS|R2-exactly-once-same-batch|buffered_before=2 sent_before_flush=[] delivered=2 sent_after=['[人工] hello1', '[人工] hello2'] second_flush=0
PASS|R2-exactly-once-during-command|input_queue_after_listen=0 preempted=True reply={'deferred': 'operator_pending'} buffered=1 sent_during=[] delivered=1 sent_after=['正在处理，请稍候'] second_flush=0
PASS|R2-echo-reply-not-swallowed|first_echo={'deferred': 'operator_pending'} first_reply={'deferred': 'operator_pending'} buffered=2 own_before=False delivered=2 sent_after=['命令回显: done', '回复: 已为你占座'] own_echo=True own_reply=True second_flush=0
```

- 同批普通发言：先缓冲 2 条，清空后按序补发 2 条，二次 flush=0。
- 命令执行期间到达的普通输入：输入先被搬出队列，输出只延迟 1 条，结束后恰好补发 1 条。
- 命令回显/回复：延迟后补发一次，并被记为自己的消息（`is_own_message=True`），不会被扫描器二次派发。

## 5. 全量回归

```text
3248 passed in 287.97s (0:04:47)
EXIT=0
```

## 6. 未验证项（deferred，需部署后确认）

以下判据无法在离线环境成立，仍标 deferred，不得写「已彻底修复」：

1. **真机时延 < 30s**：`/skip` 从控制台输入到 `console message added to queue` 的真实 Appium 时延。
2. **30–60min 跨整点 soak**：长时间运行、跨整点与长时间命令下的稳定性。
3. **取消后不落库**：让位/取消后无对应 `Entered message` / `Topic updated` / 邀请落库，chat.log 无该条。

## 7. 证据清单

目录：`docs/acceptance/blackbox-acceptance/2026-12-13-run30-console-command-priority/`

- `probes/run30_blackbox_probe.py`（已更新 AC-A6）
- `probes/run30_risk_probe.py`（已更新 R1 fake，R2 口径不变）
- `probes/run30_contract_probe.py`（本轮新增）
- `evidence/probe-output-fixed.txt`（核心 8/8）
- `evidence/risk-probe-output.txt`（R1=0 / R2=0）
- `evidence/contract-probe-output.txt`（7/7）
- `evidence/compliance-static-scan.txt`（静态核对）
- `evidence/pytest-full.txt`（3248 passed）
- `evidence/negative-diff-scan.txt`（round3 差分负面扫描）
- `evidence/archive-round2/risk-probe-output-round2-DEFECT.txt`（上一轮 FAIL 取证，历史保留）
- `evidence/archive-round2/probe-output-fixed-round1.txt`（上一轮修复取证，历史保留）

## 8. 结论

- **裁决：PASS（离线独立复验）**。
- **R1_defect = 0，R2_defect = 0**；核心 8 项 8/8 PASS；契约 7/7 PASS；全量 3248 passed。
- **是否允许下游 squash 合并并部署：允许**。合并部署仍由下游节点执行；部署后按第 6 节 deferred 清单复核真机时延、soak 与取消不落库。
- 本节点不合并、不部署、不关闭 #582。
