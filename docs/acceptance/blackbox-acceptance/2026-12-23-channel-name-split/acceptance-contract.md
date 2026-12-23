# Acceptance Contract — run74 (#621 / PR #622 频道名拆分)

- `skill_id`: `blackbox-acceptance-gate`
- `skill_run_root`: `docs/acceptance/blackbox-acceptance/2026-12-23-channel-name-split/`
- `run_id`: `run74`
- `date`: `2026-12-23`
- `mode`: `existing_implementation`
- `sut_branch`: `fix/channel-name-split`
- `sut_head`: `6519fa68a71ba0c7b37de88111c9215e5e74c40c` (fix commit `7e18de0`)
- `base_ref`: `7519b33` (`origin/main`)
- `pr`: `https://github.com/forchain/UShareIPlay/pull/622` (OPEN)
- `issue`: `#621`
- `precheck_status`: `passed`
- `isolation_mode`: `degraded` (no sub-agents allowed by task; independent probe script written separately from `tests/test_radio_seam.py`)

## 验收契约表

| # | 验收条目 | 判据 | 状态 | 证据 |
|---|---|---|---|---|
| A1 | 频道串 `猜你喜欢-沉浸刷歌` 房名提取 | 房名 = `猜你喜欢`（不含场景名与裸 `-`） | **PASS** | `evidence/probe-red-green.txt` |
| A2 | 同一频道串话题提取 | 话题 = `沉浸刷歌` | **PASS** | `evidence/probe-red-green.txt` |
| A3 | 频道名本身含 `-` 时不被切坏 | `Lo-Fi 夜行电台` / `R&B 电台` / `Jay-Z 精选电台` 保留原房名 | **PASS** | `evidence/probe-red-green.txt` |
| A4 | 无分隔符时的兜底 | 房名原样、话题走队列首行 `歌名 - 歌手` 按 `" - "` 拆头 | **PASS** | `evidence/probe-red-green.txt` |
| A5 | 其他电台口径不变 | 既有 radio/topic 测试全绿，语义未变 | **PASS** | `evidence/pytest-summary.txt` |
| A6 | 真机端到端 | 真机执行猜你喜欢电台后房名 = `听歌｜猜你喜欢`、话题 = `沉浸刷歌` | **DEFER** | `evidence/remote-smoke-and-logs.txt`（远端仍运行未修复 `8c066ab6`，已留存 16:00 改前实证 + 冒烟全过） |
