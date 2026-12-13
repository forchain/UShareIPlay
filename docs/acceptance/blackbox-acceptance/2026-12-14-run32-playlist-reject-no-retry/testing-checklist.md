# Testing Checklist — run32 #585 黑盒验收

## Skill Binding Metadata
- skill_id: blackbox-acceptance-gate
- workflow_id: run32-blackbox-acceptance-585
- skill_run_root: docs/acceptance/blackbox-acceptance/2026-12-14-run32-playlist-reject-no-retry/
- source_contract: [acceptance-contract.md](acceptance-contract.md)

## Rules
- 只使用本清单、公开 setup 与已批准的用户可见判据。
- 修复项由 `probes/run32_blackbox_probe.py` 独立取证；同一探针在 pre-fix 上运行作负向对照；开发者单测只作为回归面，不作为独立证据。
- 每条结果必须有命令输出、日志原文或文件证据。

## Test Cases

| ID | Linked AC | Purpose | Setup | Black-Box Steps | Expected Observable Result | Evidence | Failure Handling | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TEST-SHA | AC-SHA | 证明被测的就是候选提交 | 候选 worktree `run32-fix` | `gh pr view 585 --json headRefOid`；`git rev-parse origin/fix/...`；`git -C run32-fix rev-parse HEAD` | 三者相等且 = `3462478…` | candidate-binding.txt | 任一不等即判 failed 并停止 | passed |
| TEST-REPRO | AC-REPRO | 证明探针能区分修复前后（负向对照） | pre-fix 源码 `origin/main`=`6fe4c3a` + 同一探针 | `PYTHONPATH=<pre-fix>/src` 运行探针 | C1 FAIL（无 `rejected`）；C4 FAIL（calls=2、sleep 0.5、retry 事件、WARNING 原文与生产一致） | probe-prefix.txt | 若 pre-fix 不复现则探针无判别力，判阻塞 | passed |
| TEST-C1 | AC-C1 | 公开结果契约：REJECTED 携带非重试标记 | 候选 `playback.domain` | 探针 C1/C2/C3 | `{'error': <reason>, 'rejected': True}`；FAILED `{'error':...}`；STARTED 含 song/singer/album/playlist | probe-candidate.txt | 形状不符判 failed | passed |
| TEST-C4 | AC-C4 | 核心：拒绝不被当瞬时失败 | 候选 `DispatchCommand` + 假 runtime/clock | 探针 C4：以 `as_response()` 结果 + retry=true 执行 | calls=1、sleeps=[]、retry_events=0、warnings=[]，rendered 含守护原因 | probe-candidate.txt | 任一不符判 failed | passed |
| TEST-C5 | AC-C5 | 防过度修复：瞬时失败仍重试 | 候选 `DispatchCommand` | 探针 C5：`{"error":"boom"}`→`{"message":"ok"}` | calls=2、sleeps=[0.5]、retry_events=1 | probe-candidate.txt | 不再重试判 failed | passed |
| TEST-C6 | AC-C6 | `#584` 让位短路不回退 | 候选 `DispatchCommand` | 探针 C6：`{"deferred":"operator_pending"}` | calls=1、retry_events=0、rendered=None | probe-candidate.txt | 被重试/渲染判 failed | passed |
| TEST-C7 | AC-C7 | 对照：retry=false 只执行一次 | 候选 `DispatchCommand` | 探针 C7 | calls=1、retry_events=0 | probe-candidate.txt | 异常判 failed | passed |
| TEST-SILENT | AC-SILENT | 用户可见面不变：拒绝仍静默不广播 | 候选 `DispatchCommand` + 真实 `MessageDispatch` | 探针 C8：silent 上下文；C9：`send_screen_message(rendered, silent=True)` 与 `silent=False` 对照 | C8 `silence_calls=[True]`；C9 静默时 `sent=[]` 且日志 `Silent command suppressed screen message: ...`，对照 `sent=[rendered]` | probe-candidate.txt | 静默时被发出判 failed | passed |
| TEST-GUARD | AC-GUARD | `PlaylistGuard` 未被改 | 候选 vs pre-fix `domain.py` | 提取 `class PlaylistGuard` 类体做 sha256；查 diff 文件面 | 两版类体 sha256 相同（59 行）；`message_dispatch.py` 不在 diff | guard-and-silent-identity.txt | 类体有差异判 failed | passed |
| TEST-CONSUMER | AC-CONSUMER | 新 `rejected` 键无外部消费者 | 候选 `src` | `git grep "as_response("` | 仅 6 个 chat 适配器返回给命令层；无序列化/接口消费 | guard-and-silent-identity.txt | 有他处消费判 failed | passed |
| TEST-REG1 | AC-REG1 | 候选全量回归 | 候选 `.venv` | `.venv/bin/python -m pytest -q` | 全量 passed、0 failed、exit 0 | pytest-full.txt | 有 failed 判 failed | passed |
| TEST-REG2 | AC-REG2 | 关键面冒烟 | 候选 `.venv` | 命令/播放/歌单相关测试文件 | 全部 passed | pytest-smoke-surfaces.txt | 有 failed 判 failed | passed |
| TEST-DIFF | AC-DIFF | 差分负面扫描 | `git diff origin/main...origin/fix/...` | 检查文件面、新增日志、调试残留、双轨/降级、`getattr`、术语 | 见 negative-diff-scan.txt | negative-diff-scan.txt | 异常判 failed | passed |
| TEST-CI | AC-CI | PR #585 CI | `gh pr view 585` | 读取 check rollup / mergeState | Test=SUCCESS、mergeState 可合 | pr-ci.txt | 未过则记 deferred/failed | passed |
| TEST-SMOKE | AC-SMOKE | 远端基本功能没坏 | 远端面板 `w1:p9`/`w1:pB`/`w1:p1` | `pane process-info`；投递静默 `/info`；读服务日志；`curl /session/<id>/source`；数 `[W]/[E]` | PID 不变、`/info` 真实答复、source HTTP 200、窗口无新增 W/E | smoke-remote.txt | 任一失败判 failed | passed |
| TEST-PROD | AC-PROD | 部署后整点效果 | 部署后环境 | 跨整点 `grep "playlist' failed on first attempt"` 与 `Playback rejected by song protection` | 每小时 0 条 `retrying` W；拒绝 INFO 仍在 | post-deploy-0600.txt / 下游部署节点报告 | 未达阈值退回开发 | deferred（#585 已部署；06:00 未命中拒绝路径） |

## Execution Constraints
- Allowed commands/interfaces: 本机 `git`/pytest/自写探针/`gh`；远端仅 `herdr pane run/read`、`.agent/commands/*.cmd` 静默投递。
- Disallowed observations: 不用开发者单测代替独立证据；不 ssh/attach/`pane focus`/改远端文件/重启服务。
- External side-effect limits: 远端只注入一条静默 `/info` 探针（不发到房间）；不合并、不部署、不关闭 issue、不 force push。
- Retry/remediation limits: 探针自身错误修正后重跑一次；产品缺陷不重试掩盖。
- Prerequisite dependencies: RES-001…RES-008。

## Result Summary
| Test ID | Start Time | End Time | Result | Evidence Location | Notes |
| --- | --- | --- | --- | --- | --- |
| TEST-SHA | 2026-12-14 05:46 CST | 2026-12-14 05:46 CST | passed | candidate-binding.txt | 3462478×3 |
| TEST-C1/C4/C5/C6/C7 | 2026-12-14 05:45 CST | 2026-12-14 05:59 CST | 5/5 passed | probe-candidate.txt | 候选构建 |
| TEST-SILENT | 2026-12-14 05:59 CST | 2026-12-14 05:59 CST | passed（前后一致） | probe-candidate.txt / probe-prefix.txt | 候选与 pre-fix 均静默 |
| TEST-GUARD / CONSUMER | 2026-12-14 05:59 CST | 2026-12-14 05:59 CST | passed | guard-and-silent-identity.txt | 类体同哈希 / 仅命令层消费 |
| TEST-REPRO | 2026-12-14 05:45 CST | 2026-12-14 05:59 CST | 原症状复现 | probe-prefix.txt | pre-fix `6fe4c3a` |
| TEST-SMOKE | 2026-12-14 05:43 CST | 2026-12-14 05:46 CST | passed | smoke-remote.txt | 生产 pre-fix 构建 |
| TEST-DIFF | 2026-12-14 05:46 CST | 2026-12-14 05:46 CST | passed | negative-diff-scan.txt | |
| TEST-REG1 | 2026-12-14 05:45 CST | 2026-12-14 05:50 CST | passed | pytest-full.txt | 3249 passed / 286.88s / exit 0 |
| TEST-REG2 | 2026-12-14 05:51 CST | 2026-12-14 05:51 CST | passed | pytest-smoke-surfaces.txt | 130 passed / 3.55s / exit 0 |
| TEST-CI | 2026-12-14 05:56 CST | 2026-12-14 05:56 CST | passed | pr-ci.txt | Test SUCCESS / CLEAN |
