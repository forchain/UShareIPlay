# Execution Report — run36 #589 黑盒验收（第 3 轮复验，PR #591 head `60e8d73`）

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run36-blackbox-acceptance-589
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-15-run36-gift-receive-backfill-dedup/
- source_contract: [acceptance-contract.md](acceptance-contract.md)
- governed_by_contract_version: v3.0 / 2026-12-15 03:45 CST

## Run Summary
- Run status: **PASSED-WITH-DEFERRED**（第 3 轮；AC pass 22 / fail 0 / deferred 1，总 23；其中 AC-RESIDUAL 为信息项，已验证并如实记录残余局限，不阻断合并）
- Round: 第 3 轮复验（第 1 轮 head `d2ad264` 判 failed [AC-AMBIG]；第 2 轮 head `745a1b9` 判 failed [AC-FALLBACK-1/2/3]；见文末历史小节）
- Started at: 2026-12-15 03:44 CST
- Ended at: 2026-12-15 03:52 CST
- Timezone: CST (UTC+08:00)
- Candidate under test: PR #591 head `60e8d737f5bd157e2977d722b7b44a041e12865f`（`fix/gift-receive-backfill-dedup`；以 `git archive 60e8d73` 解到 `/tmp/run36_accept_work/candidate_r3` 只读运行）
- Pre-fix baseline（负向对照）: `645d3faf402a057abe7dc0e9bf6afc8e8aef767f`（run36 fix base main，产品代码同 `e493b7f`；`git archive 645d3fa` 解到 `/tmp/run36_accept_work/prefix_r3`）
- Deployed build at start (remote): pre-fix 生产构建运行中；未部署、未改远端
- Command/interface: `/Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/python -m pytest -q`；自写探针 `probes/run36_{snapshot,pipeline,ambiguity_pipeline,qqmusic_scroll,fallback,fallback_pipeline,fallback_crosscheck,fallback_crosscheck_pipeline,residual}_probe.py`；`git`/`gh`/`uvx ruff`；远端 `herdr --machine ushare-play-103 pane list/read/process-info`
- Safety limits: 未合并、未部署、未改 `src/`、未 force push、未 ssh/attach/`pane focus`、未重启远端、未向房间发消息、未投递命令
- Isolation mode: **单 worker degraded isolation**（dispatch 禁止子代理；开发为独立先前 worker；判据取自巡检/PR 公开描述、协调者第 3 轮 SPEC 与坐标接缝；判别力由 pre-fix 负向对照保证）
- Agent allocation and closure: 无子代理；本 worker 完成后关闭

## Evidence Matrix
| Acceptance Gate | Test Case | Purpose | Result | Evidence Section |
| --- | --- | --- | --- | --- |
| AC-SHA | TEST-SHA | 被测即第 3 轮候选提交 | passed | §AC-SHA |
| AC-REPRO | TEST-REPRO | pre-fix 负向对照复现原症状 | passed | §AC-REPRO |
| AC-DIR-UP | TEST-DIR-UP | `up` 方向重叠剔除正确 | passed | §AC-DIR-* |
| AC-DIR-DOWN | TEST-DIR-DOWN | `down` 方向重叠剔除正确 | passed | §AC-DIR-* |
| AC-DIR-HLR | TEST-DIR-HLR | `left`/`right` 方向分支正确 | passed | §AC-DIR-* |
| AC-SAME | TEST-SAME | 同屏重复文本保留、真连发两条都处理 | passed | §AC-SAME |
| AC-AMBIG | TEST-AMBIG | 非边界重复块不误删真实行 | passed | §AC-AMBIG |
| AC-FALLBACK-1 | TEST-FALLBACK-1 | 兜底不得误删真实新行 | **passed（第 2 轮失败已修复）** | §AC-FALLBACK-1 |
| AC-FALLBACK-2 | TEST-FALLBACK-2 | 兜底必须优先尾近匹配 | **passed（第 2 轮失败已修复）** | §AC-FALLBACK-2 |
| AC-FALLBACK-3 | TEST-FALLBACK-3 | 兜底不得重新引入 #589 症状（礼物端到端） | **passed（第 2 轮失败已修复）** | §AC-FALLBACK-3 |
| AC-RESIDUAL | TEST-RESIDUAL | 信息项：记录文本身份方案固有残余局限 | **passed（信息项，已复现并记录，不阻断）** | §AC-RESIDUAL |
| AC-MIX | TEST-MIX | 混合批次结果恰好正确 | passed | §AC-MIX |
| AC-NEW | TEST-NEW | 扫描途中新消息不丢不重 | passed | §AC-NEW |
| AC-CROSS | TEST-CROSS | 跨批同文本礼物再次处理 | passed | §AC-CROSS |
| AC-586 | TEST-586 | #586/#583 既有去重不回退 | passed | §AC-586 |
| AC-REG1 | TEST-REG1 | 候选全量 pytest | passed | §AC-REG1 |
| AC-REG2 | TEST-REG2 | 三线冒烟（聊天命令/#587、QQ 音乐滚动、补漏去重） | passed | §AC-REG2 |
| AC-LINT | TEST-LINT | 仓库既有静态检查 | passed | §AC-LINT |
| AC-STARTUP | TEST-STARTUP | 导入/配置加载自检 | passed | §AC-STARTUP |
| AC-DIFF | TEST-DIFF | 差分负面扫描 | passed | §AC-DIFF |
| AC-CI | TEST-CI | PR #591 CI（head `60e8d73`） | passed | §AC-CI |
| AC-SMOKE | TEST-SMOKE | 远端只读基本功能冒烟 | passed | §AC-SMOKE |
| AC-E2E | TEST-E2E | 部署后真机端到端 | **deferred** | §AC-E2E |

**计数：pass 22 / fail 0 / deferred 1（总 23；其中 AC-RESIDUAL 为信息项，不阻断合并）**

## Evidence Sections

### AC-SHA / TEST-SHA
- Purpose: 证明被测代码是 PR #591 第 3 轮候选提交。
- Result: passed
- Execution timestamp: 2026-12-15 03:48 CST
- Manual verification path: `evidence/r3-candidate-binding.txt`
- Identifiers: PR #591 head = `60e8d737f5bd157e2977d722b7b44a041e12865f`；`git rev-parse FETCH_HEAD`、`git ls-remote origin refs/heads/fix/gift-receive-backfill-dedup`、`gh pr view 591` 三处一致；`git archive 60e8d73` 快照；PR base `e493b7f68e5b2eda66f26487f0901c04a18117ca`。
- Observed:
  ```text
  fetched fix branch HEAD (FETCH_HEAD): 60e8d737f5bd157e2977d722b7b44a041e12865f
  archive commit:  60e8d737f5bd157e2977d722b7b44a041e12865f
  origin fix branch: 60e8d737f5bd157e2977d722b7b44a041e12865f	refs/heads/fix/gift-receive-backfill-dedup
  PR 591: {"baseRefOid":"e493b7f...","headRefOid":"60e8d737...","state":"OPEN"}
  ```
- Residual risk: 无。

### AC-REPRO / TEST-REPRO
- Purpose: pre-fix 负向对照，证明探针具备判别力。
- Result: passed（复现成立）
- Execution timestamp: 2026-12-15 03:47-03:48 CST
- Manual verification path: `evidence/r3-probe-direct-prefix.txt`、`evidence/r3-probe-pipeline-prefix.txt`
- Observed: pre-fix（`645d3fa`）直接探针全部失败：snapshot 0/10、fallback 0/4、crosscheck 0/6、qqmusic 0/2；pipeline/ambiguity/fallback/crosscheck/residual pytest 8 failed / 5 passed（重叠快照重复收集/热力值多计；crosscheck heat 86967 vs 57978，G4/G5/G6 各 3 次）。
- Decision: 探针判别力成立。
- Residual risk: 无。

### AC-DIR-UP / AC-DIR-DOWN / AC-DIR-HLR — 方向分支
- Purpose: 四方向相邻快照重叠剔除正确；`up`/`left` 与双向切向扫不回退（第 3 轮改动仅动 `down`/`right` 兜底）。
- Result: passed
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-direct-candidate.txt`
- Observed: snapshot 探针 `total=10 passed=10 failed=0`（DIR_DOWN/DIR_UP/DIR_LEFT/DIR_RIGHT + 反向兜底）。
  ```text
  PASS|DIR_DOWN_overlap_prefix_at_tail|observed=['E', 'D', 'C', 'B', 'A']
  PASS|DIR_UP_overlap_suffix_at_head|observed=['A', 'B', 'C', 'D', 'E', 'F']
  PASS|DIR_LEFT_overlap_suffix_at_head|observed=['A', 'B', 'C', 'D', 'E', 'F']
  PASS|DIR_RIGHT_overlap_prefix_at_tail|observed=['E', 'D', 'C', 'B', 'A']
  ```
- Residual risk: 无。

### AC-SAME
- Purpose: 同一屏真实重复文本不得合并；端到端两条都派发。
- Result: passed
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-direct-candidate.txt`、`evidence/r3-probe-pipeline-candidate.txt`
- Observed: snapshot `SAME_SCREEN_duplicates_kept_down/up` 通过；pipeline `test_pipeline_same_screen_pair_both_dispatched` 通过（热力值 33332）。
- Residual risk: 无。

### AC-AMBIG
- Purpose: 非边界重复结构歧义不得误删真实行（第 1 轮失败项回归）。
- Result: passed
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-direct-candidate.txt`、`evidence/r3-probe-pipeline-candidate.txt`
- Observed: 3 条 AMBIG snapshot 用例通过；端到端 `test_ambig_down_repeated_prefix_drops_real_new_gift` 通过（热力值 53330）。
- Residual risk: 无（第 3 轮未改 `up`/`left` 与严格边界路径）。

### AC-FALLBACK-1
- Purpose: 兜底路径不得误删真实新行。
- Result: **passed（第 2 轮失败已修复）**
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-direct-candidate.txt`
- Observed:
  ```text
  PASS|FALLBACK1_down_must_not_delete_real_new_head_rows|observed={'observed': ['live', 'X', 'B', 'A', 'B', 'A'], 'expected': ['live', 'X', 'B', 'A', 'B', 'A']}
  PASS|FALLBACK1_right_must_not_delete_real_new_head_rows|observed={'observed': ['live', 'X', 'B', 'A', 'B', 'A'], 'expected': ['live', 'X', 'B', 'A', 'B', 'A']}
  ```
  独立交叉验证 `run36_fallback_crosscheck_probe.py`（新构造 `CC1`：previous `[P,Q,R]`、current `[X,Y,P,Q,R,live]`，靠尾唯一旧重叠）down/right 均 PASS：
  ```text
  PASS|CC1_down_tail_overlap_only|observed={'observed': ['live', 'Y', 'X', 'R', 'Q', 'P'], 'expected': ['live', 'Y', 'X', 'R', 'Q', 'P']}
  PASS|CC1_right_tail_overlap_only|observed={'observed': ['live', 'Y', 'X', 'R', 'Q', 'P'], 'expected': ['live', 'Y', 'X', 'R', 'Q', 'P']}
  ```
- Residual risk: 见 AC-RESIDUAL（文本重复歧义的固有边界）。

### AC-FALLBACK-2
- Purpose: 兜底必须优先最靠近尾部的匹配，同位置取最长匹配。
- Result: **passed（第 2 轮失败已修复）**
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-direct-candidate.txt`
- Observed:
  ```text
  PASS|FALLBACK2_down_prefer_tailmost_match|observed={'observed': ['live', 'X', 'C', 'B', 'A', 'C', 'B', 'A'], 'expected': ['live', 'X', 'C', 'B', 'A', 'C', 'B', 'A']}
  PASS|FALLBACK2_right_prefer_tailmost_match|observed={'observed': ['live', 'X', 'C', 'B', 'A', 'C', 'B', 'A'], 'expected': ['live', 'X', 'C', 'B', 'A', 'C', 'B', 'A']}
  ```
  独立交叉验证 `CC2`（4 行块 `[P,Q,R,S]` 头尾重复）与 `CC3`（同位部分前缀 `[P,Q]`）down/right 共 4 例全部 PASS：
  ```text
  PASS|CC2_down_long_block_head_repeat_vs_tail_overlap|observed={'observed': ['T', 'M', 'S', 'R', 'Q', 'P', 'S', 'R', 'Q', 'P'], 'expected': [...same...]}
  PASS|CC3_down_partial_tail_prefix|observed={'observed': ['live', 'M', 'R', 'Q', 'P'], 'expected': ['live', 'M', 'R', 'Q', 'P']}
  ```
- Residual risk: 见 AC-RESIDUAL。

### AC-FALLBACK-3
- Purpose: 兜底不得重新引入 #589 症状（礼物端到端 `MessageManager.process_missed_messages`）。
- Result: **passed（第 2 轮失败已修复）**
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-pipeline-candidate.txt`
- Observed: `run36_fallback_pipeline_probe.py`（既有 71106）与独立交叉验证 `run36_fallback_crosscheck_pipeline_probe.py`（新礼物值 `G4=22222/G5=1212/G6=5555`、不同布局；期望 `2*(22222+1212+5555)=57978`）均通过；汇总 `13 passed in 0.36s`（pipeline 8 + ambiguity 1 + fallback 1 + crosscheck 1 + residual 2）。
- Residual risk: 见 AC-RESIDUAL。

### AC-RESIDUAL（信息项，不阻断合并）
- Purpose: 验证并诚实记录文本身份方案的已知残余局限（`down`、严格边界不命中、当前屏尾部存在与上一屏头段文本相同但其实是真实新行的块）。
- Result: **passed（信息项；局限已复现并记录）**
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `probes/run36_residual_probe.py`、`evidence/r3-probe-direct-candidate.txt`、`evidence/r3-probe-pipeline-candidate.txt`
- Observed（**局限复现**）：
  ```text
  RESIDUAL-SNAP|reproduced=True|observed=['LIVE', 'E', 'D', 'C', 'B', 'A']|expected=['LIVE', 'C', 'B', 'A', 'E', 'D', 'C', 'B', 'A']
  RESIDUAL-PIPE|observed_heat=38987|expected_heat=74540|delta=-35553|G1=1 G2=1 G3=1 G4=1 G5=1
  ```
  - Snapshot 构造：`down`，previous `[A,B,C]`；current `[D,E,A,B,C,LIVE]`。严格边界因尾部 `LIVE` 不命中；屏内没有真正的旧重叠，尾部 `[A,B,C]` 是真实新行（例如重复公告）。兜底从右向左命中该块并整块删除 → 返回的新行只有 `[D,E,LIVE]`，真实新行 `[A,B,C]` 丢失（观测收集 6 行 vs 期望 9 行，少 3 行）。
  - 端到端构造（down）：上一屏 `[G1=+16666, G2=+9999, G3=+8888, D]`；当前屏 `[G4=+2222, G5=+1212, ANCHOR, G1, G2, G3, LIVE]`，其中尾部 `[G1,G2,G3]` 是真实新滚入的礼物公告（无真正旧重叠）。兜底删除尾部 `[G1,G2,G3]` → 热力值 `38987` vs 期望 `74540`，**少记 `35553`（= G1+G2+G3）**，G1/G2/G3 的 critical 公告各只记 1 次而非 2 次。
- 成因（root cause）：去重完全依赖**文本内容身份**，没有物理行身份（无稳定行号/节点 id/滚动位移）；兜底在「严格边界不命中」时假设「最靠尾的 previous 头段文本匹配 = 旧重叠」，当真实新行恰好重复了上一屏头段文本且屏内不存在真正旧重叠（或旧重叠不在最靠尾位置）时无法区分，误删真实新行。
- 影响面：**少记**（热力值/礼物/聊天行漏记），方向与 #589 的「多记」相反；需要「严格边界不命中触发兜底 + 尾部新行与上一屏头段文本完全相同」两个条件同时满足才会触发（例如连续重复礼物公告、重复系统文案、同一用户连发完全相同消息）。
- 触发条件：
  1. `down`/`right` 扫描（聊天补漏实际方向）；
  2. 相邻两屏严格边界匹配全部落空（典型：扫描途中尾部追加实时消息把旧重叠挤离边界，或滚动跨屏/无重叠）；
  3. 当前屏靠尾的新行文本恰好等于上一屏头段前缀。
- 后续更强方案建议（单独开 issue 跟踪，不阻塞本轮）：
  1. 按**滚动位移/视口行数**计算重叠行数（滑动距离 ÷ 行高 → 每屏滚过的物理行数 k，直接丢弃 k 行重叠，不依赖文本匹配）；
  2. 若 UI 节点能拿到稳定结构属性（如 `index`/`bounds`/列表位置），用「前屏末行 y 坐标 vs 当前屏行 y 坐标」或行号索引消歧；
  3. 无法获得物理身份时的保守策略：严格边界不命中链后不猜测删除（会重新引入 #589 的重复 dispatch），因此仅首项（位移/行号）能从根本上消除歧义；若长期保留文本兜底，可要求连续两屏一致重叠才触发，降低误删概率但会保留部分风险。
- Decision: 作为信息项记录；不作为合并阻断项（备选「完全不去重」会直接重新引入 #589 多记，更糟）。已验证缺陷真实存在，建议后续单独立项修复。
- Residual risk: 上述少记风险在真实流量重复文案场景存在，需产品/后续 issue 决策。

### AC-MIX / AC-NEW / AC-CROSS — pipeline 行为
- Result: passed
- Execution timestamp: 2026-12-15 03:47 CST
- Manual verification path: `evidence/r3-probe-pipeline-candidate.txt`
- Observed: `run36_pipeline_probe.py` 8 项全部通过（overlap once、same-screen pair both、mixed 43331、new live mid scan、cross-batch again、#586/#583 三项）。
- Residual risk: 无。

### AC-586 — #586/#583 既有去重不回退
- Result: passed
- Execution timestamp: 2026-12-15 03:47-03:48 CST
- Manual verification path: `evidence/r3-probe-pipeline-candidate.txt`、`evidence/r3-pytest-related-candidate.txt`
- Observed: `test_586_unwrapped_system_announcement_same_batch_dedup_unchanged`、`test_583_symmetric_echo_check_unchanged`、`test_586_wrapped_duplicate_user_lines_still_both_dispatched` 通过；相关 9 文件 `108 passed in 2.51s`。
- Residual risk: 无。

### AC-REG1 / TEST-REG1 — 全量回归
- Result: passed
- Execution timestamp: 2026-12-15 03:44-03:49 CST
- Manual verification path: `evidence/r3-pytest-full-candidate.txt`
- Observed: `3276 passed in 296.92s (0:04:56)`，`PYTEST_EXIT=0`（较第 2 轮 3271 增加第 3 轮新增 5 条测试）。
- Residual risk: 无。

### AC-REG2 / TEST-REG2 — 三线冒烟
- Result: passed
- Execution timestamp: 2026-12-15 03:47-03:48 CST
- Manual verification path: `evidence/r3-pytest-smoke-candidate.txt`、`evidence/r3-probe-*.txt`
- Observed:
  - ① 聊天命令链路 / #587：`test_next_command_acknowledgement.py`、`test_next_queue.py`、`test_playback_muting_integration.py`、`test_timer_batch_guard.py` 通过。
  - ② QQ 音乐滚动路径：`test_music_adapter_tab_navigation.py`、`test_qqmusic_ui_driver.py`、`test_qq_music_playlist_info.py` 通过；离线模拟 `probes/run36_qqmusic_scroll_probe.py` **2/2 passed**。
  - ③ 补漏去重：`test_backfill_gift_receive_dedup.py`、`test_chat_backfill_dedup.py` 通过；独立探针 pipeline/ambiguity/fallback/crosscheck 共 **12 passed**；snapshot 10/10；冒烟集合合计 **140 passed in 4.74s**。
- Residual risk: 无。

### AC-LINT / TEST-LINT — 静态检查
- Result: passed
- Execution timestamp: 2026-12-15 03:48 CST
- Manual verification path: `evidence/r3-ruff.txt`
- Observed: `uvx --python 3.13 --isolated ruff check --select F,E9 src/.../gesture_handler.py tests/test_backfill_gift_receive_dedup.py src/.../message_manager.py` → `All checks passed!`（`RUFF_EXIT=0`）；`python -m compileall -q src` → `COMPILEALL_EXIT=0`。
- Residual risk: 无。

### AC-STARTUP / TEST-STARTUP — 启动自检
- Result: passed
- Execution timestamp: 2026-12-15 03:48 CST
- Manual verification path: `evidence/r3-startup-selfcheck.txt`
- Observed:
  ```text
  imports ok; run callable: True
  config load ok; top-level keys: ['appium', 'commands', 'device', 'llm', 'logging', 'lyrics', 'old_song_filter', 'qq_music', 'sleep', 'soul']
  STARTUP_EXIT=0
  ```
  该应用无 argparse `--help`（`ushareiplay.__main__:run()` 直接启动服务），验证入口模块 import + `run` callable；未真正启动服务。
- Residual risk: 无。

### AC-DIFF / TEST-DIFF — 差分负面扫描
- Result: passed
- Execution timestamp: 2026-12-15 03:48 CST
- Manual verification path: `evidence/r3-negative-diff-scan.txt`
- Observed: `git diff --stat e493b7f..60e8d73`：2 src（`message_manager.py` 注释 3 行 + `gesture_handler.py` 50 行修改）+ 1 test + 3 docs（run36 报告）。第 3 轮增量 `745a1b9..60e8d73`：`gesture_handler.py` 10 行（兜底循环改尾近优先/同位最长）+ 单元测试 60 行 + fix report 131 行。新增 src 行扫描无 logger/日志噪音、无兼容层/降级、无 `getattr`、无 print/TODO/FIXME。
- Residual risk: 无。

### AC-CI / TEST-CI — PR #591 CI
- Result: passed
- Execution timestamp: 2026-12-15 03:48 CST
- Manual verification path: `evidence/r3-pr-ci.txt`
- Observed:
  ```text
  {"checks":[{"completedAt":"2026-12-14T19:47:32Z","conclusion":"SUCCESS","name":"Test","startedAt":"2026-12-14T19:41:07Z","status":"COMPLETED"}],"head":"60e8d737f5bd157e2977d722b7b44a041e12865f","merge":"CLEAN","mergeable":"MERGEABLE"}
  ```
- Residual risk: 无。

### AC-SMOKE / TEST-SMOKE — 远端只读基本功能冒烟
- Result: passed
- Execution timestamp: 2026-12-15 03:48:45 CST
- Manual verification path: `evidence/r3-smoke-remote.txt`
- Observed: `herdr machine list` 可达；`pane process-info --pane w1:pB` 显示 `bash ./run.sh` / `uv run ushareiplay` / `.venv/bin/python3 ... ushareiplay`（pid 1886159/1886186/1886189）存活；`pane read w1:pB --lines 15` 最新日志 `12-15 03:48:44 [I]send_playing_message:123 - Hidden "2046 Main Theme - 梅林茂..."`（读取时 03:48:45，心跳新鲜）；Appium pane `w1:p1` 正常处理 `/execute/sync 200`。远端仍运行 pre-fix 生产构建。
- Residual risk: 无（本轮未部署，远端行为不变）。

### AC-E2E / TEST-E2E — 真机端到端（**deferred**）
- Result: deferred（`external_dependency_gap`：需部署候选构建到远端并触发真实礼物补漏；本轮边界禁止部署/改远端/操作房间，**未伪造通过**）
- Execution timestamp: —
- Manual verification path: 下游部署节点执行后填写；证据建议存 `docs/acceptance/blackbox-acceptance/.../evidence/e2e-*` 或部署报告。
- 部署后补验方案（由部署节点执行）：
  1. **部署与绑定**：部署候选（PR #591 合并/构建 `60e8d73` 或其后继）到 `ushare-play-103`；确认运行进程从新 checkout 启动，并记录构建 SHA 与启动时间。
  2. **同批 `+heat` 不重复（#589 回归）**：在真实房间触发一次 `chat_backfill`（机器人离线/恢复或等待整点补漏窗口）且窗口内出现带热力值礼物公告；在远端主日志检索：
     ```bash
     grep -nE "Heat contribution received from user '.*': \+[0-9]+ heat|handle_gift_receive:.*status after gift/heat|\[C\] 恭喜.*在此房间贡献出[0-9]+热力值" <主日志>
     ```
     核对同一 `chat_backfill` 会话时间窗内：同一 `+N heat` 只出现 1 次、`handle_gift_receive` 的 `cumulative_heat` 增量恰好等于公告值之和（不是 2 倍），且 `chat.log` 对应公告行不重复。参照 run36 巡检原始证据格式（`12-14 18:55:42` 重复两行 `+16666 heat` / `+99990 heat`，累计多计 `116656`）。
  3. **真连发仍计两次**：房间内让同一用户连续两次触发完全相同的礼物/公告（或 `:gift` 类测试注入，视部署节点权限而定；若用后台命令注入必须用静默前缀 `/`，不得向房间发公屏测试消息）；确认同一 `chat_backfill` 会话内同一文本出现两条独立行时，`dispatch_intake` 各记一次、`cumulative_heat` 累加两次（两条都保留）。
  4. **兜底路径不丢新礼物行**：构造/等待扫描途中尾部追加实时消息使严格边界不命中的场景（真实房间有活跃发言即可）；确认真实新礼物行未被当作旧重叠删除——`cumulative_heat` 增量等于所有公告之和，无少记；若日志中出现 `chat_backfill` 同批重复仍出现 → 说明兜底或边界匹配退化，立即回滚并上报。
  5. **AC-RESIDUAL 观察（信息项）**：部署后留意是否出现「严格边界不命中且尾部新行文本与上一屏头段相同」导致的**少记**（`cumulative_heat` 小于公告之和）；如出现记录触发日志与行文本，归入后续 issue。
  6. **放行标准**：第 2-4 步全部通过且第 5 步仅作为观察记录；若第 2-4 步任一失败，视为部署验收失败并回滚。
- Residual risk: 真机效果未在验收阶段实测；远端当前仍为 pre-fix 构建（新旧构建并存期间日志格式一致，补验以部署后启动时间为界）。

## Deferred / Residual Risk
| 项 | 分档 | 说明 |
|---|---|---|
| AC-E2E 真机补漏端到端 | deferred | 需部署候选 + 真实房间/设备；本轮禁止部署，未伪造；补验方案见 §AC-E2E |
| AC-RESIDUAL 文本重复歧义导致少记 | 信息项（不阻断） | 已复现：`down` + 严格边界不命中 + 尾部新行重复上一屏头段 → 真实新行被当旧重叠删除（snapshot 丢 3 行；端到端 heat 38987 vs 74540，少记 35553）。成因、触发条件与后续方案见 §AC-RESIDUAL；建议单独开 issue 按滚动位移/行号计算重叠 |
| 开发者第 3 轮测试覆盖 | 观察 | 新增 5 条测试覆盖兜底尾近优先（FALLBACK1/2 形状）与兜底礼物端到端；未覆盖「无真正旧重叠、尾部新行重复头段」的残余局限（已作为信息项记录，非本轮修复范围） |
| 远端状态 | 观察 | pre-fix 构建健康运行，本轮无部署/无改动；部署后按 §AC-E2E 补验 |

## Conclusion
1. **第 3 轮修复解决了第 2 轮全部 3 条阻断项**：兜底改为从右向左扫 `start`（尾近优先）、同一 `start` 取最长匹配。既有 `run36_fallback_probe.py` 4/4 与独立交叉验证 `run36_fallback_crosscheck_probe.py` 6/6、`run36_fallback_crosscheck_pipeline_probe.py`（新礼物值 57978）全部通过；AC-FALLBACK-1/2/3 均转 **passed**。
2. **前两轮通过项无回退**：snapshot 10/10、pipeline/ambiguity+586 8/8、qqmusic 2/2、相关 108 passed、冒烟 140 passed、全量 **3276 passed**（exit 0）、ruff F/E9 全过、compileall ok、启动自检 ok、差分扫描干净、PR #591 CI **SUCCESS / CLEAN**（head `60e8d73`）、远端只读冒烟健康。
3. **AC-RESIDUAL 局限已复现并如实记录**：文本身份无物理行身份，`down` 兜底在尾部真实新行重复上一屏头段且无真正旧重叠时会误删新行（端到端少记 35553 热力值，方向与 #589 相反）；按 SPEC 作为信息项不阻断，后续建议按滚动位移/行号计算重叠行数另开 issue。
4. **判定：passed-with-deferred（AC pass 22 / fail 0 / deferred 1，总 23；其中 AC-RESIDUAL 信息项已验证并记录）**。**不阻断合并**；合并部署后由下游节点按 §AC-E2E 补验真机效果。

---

## Round 2 History（2026-12-15 03:20-03:33 CST，head `745a1b9`）
- 总判定：**failed**；计数：**pass 18 / fail 3 / deferred 1（总 22）**；失败项 **AC-FALLBACK-1/2/3**（down/right 屏内兜底取第一个匹配且按块长优先，误删靠头真实新行；端到端 heat 62218 vs 71106）。
- 第 2 轮修复了第 1 轮 AC-AMBIG（3 条 AMBIG snapshot + 端到端 53330 通过）；全量 pytest 3271 passed、相关 103、冒烟 135、CI SUCCESS/CLEAN（head `745a1b9`）。
- 证据保留在 `evidence/r2-*`；详细记录见第 2 轮执行报告版本（git 历史中此文件）。

## Round 1 History（2026-12-15 02:52-03:05 CST，head `d2ad264`）
- 总判定：**failed**；计数：**pass 17 / fail 1 / deferred 1（总 19）**；失败项 **AC-AMBIG**（非边界重复块误删真实行：snapshot 3 例 + 端到端 heat 43331 vs 53330）。
- 第 1 轮证据文件保留在 `evidence/`（`candidate-binding.txt`、`probe-candidate.txt`、`probe-prefix.txt`、`pytest-full.txt`、`pytest-related.txt`、`pytest-smoke.txt`、`ruff.txt`、`startup-selfcheck.txt`、`negative-diff-scan.txt`、`pr-ci.txt`、`smoke-remote.txt`）。
