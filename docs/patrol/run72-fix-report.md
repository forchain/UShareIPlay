# run72 修复报告（#618：控制台中文退格只删半个字符）

- Run id：`run_72cjkfix`
- Task / Dispatch：`task_c3060ab6c884` / `ctx_019214395b72`（terminal：`term_47da18cf-1755-4641-aeeb-a6ac118dd3f0`）
- 关联 Issue：[#618](https://github.com/forchain/UShareIPlay/issues/618)
- 工作区与分支：worktree `fix-cjk-console-backspace`，分支 `fix/cjk-console-backspace-delete`（基于 `76e852c`；未 push、未开 PR、未合并、未部署）
- 提交：
  - `11cc239390b8b46041ff4e48bad74bb0c4fa2b15`（`11cc239`）`fix(console): 导入 readline 使控制台退格按整字删除中文（#618）`
  - 本报告所在提交：`docs: 归档 run72 修复报告（#618）`

---

## 1. 根因复核与红→绿复现证据

### 1.1 代码核查

- `grep -rn "readline" src/` 仅命中 `src/ushareiplay/adapters/outbound/system/network_bridge.py:362`（`self._process.stdout.readline()`），与控制台输入无关；全仓库从未 `import readline`。
- `grep -rn "input(" src/` 确认全仓库仅 `src/ushareiplay/bootstrap/runtime_loop.py` 的 `RuntimeLoop._console_input()` 存在三处交互式 `input()` 调用：
  - `input("Console> ")`（`runtime_loop.py:162`）
  - `input("")`（`runtime_loop.py:169`）
  - `input("Command> ")`（`runtime_loop.py:173`）
- 未导入 `readline` 时，CPython `input()` 回退到 `PyOS_StdioReadline`，TTY 保持 canonical 模式；当 PTY 未启用 `IUTF8` 时，内核 ERASE（`0x7f`）每次只擦除 1 字节，导致 3 字节 UTF-8 中文被截断为 2 字节残片，再由 `sys.stdin.reconfigure(errors="replace")` 解码为替换字符 `U+FFFD`（``）。

### 1.2 红→绿 PTY 复现输出

#### 修复前（红）：先写回归测试 `tests/test_console_input_backspace.py` 并运行

命令：`PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest tests/test_console_input_backspace.py -v`

```text
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[command_prompt] FAILED [ 25%]
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[direct_input] FAILED [ 50%]
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[console_mode_prompt] FAILED [ 75%]
tests/test_console_input_backspace.py::test_console_input_survives_missing_readline_module PASSED [100%]

FAILED [command_prompt]:      AssertionError: assert [['Comm', 'console']] == [['Comm', 'console']]
FAILED [direct_input]:        AssertionError: assert [['!点歌天', 'console']] == [['!点歌天', 'console']]
FAILED [console_mode_prompt]: AssertionError: assert [['测试', 'console']] == [['测试', 'console']]
========================= 3 failed, 1 passed in 3.20s ==========================
```

#### 修复后（绿）：在 `RuntimeLoop._console_input()` 入口导入 `readline` 后重跑

命令：`PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest tests/test_console_input_backspace.py -v`

```text
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[command_prompt] PASSED [ 25%]
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[direct_input] PASSED [ 50%]
tests/test_console_input_backspace.py::test_console_input_cjk_backspace_deletes_whole_character_in_pty[console_mode_prompt] PASSED [ 75%]
tests/test_console_input_backspace.py::test_console_input_survives_missing_readline_module PASSED [100%]

============================== 4 passed in 0.76s ===============================
```

---

## 2. 改动清单与设计理由

| 文件与行号 | 改动内容 | 理由 |
|---|---|---|
| `src/ushareiplay/bootstrap/runtime_loop.py:146-149` | 在 `RuntimeLoop._console_input()` 入口增加 `try: import readline  # noqa: F401` / `except ImportError: pass` | 启用 CPython `input()` 的 readline 路径，使 TTY 切入 raw 模式按字符编辑；`ImportError` 守卫保证 Windows 等无 `readline` 平台维持原回退行为，不引入第三方依赖或自造行编辑器 |
| `tests/test_console_input_backspace.py:1-263` | 新增 3 组真实 PTY 端到端回归测试 + 1 组缺失 `readline` 时的 `ImportError` 回退单元测试 | 覆盖 `Command> `、`input("")`、`Console> ` 三条真实控制台输入路径与 `ConsoleLogMuter` unmute 语义 |

### 为什么不改 `sys.stdin.reconfigure(errors="replace")`

- 现有 `runtime_loop.py:151-155` 与 `__main__.py:99-103` 的 `reconfigure(errors="replace")` 用于在 stdin 收到非法字节流时避免线程因 `UnicodeDecodeError` 崩溃（已有单元测试 `test_console_input_reconfigures_sys_stdin` 锁死该契约）。
- PTY 实测证实 `import readline` 与 `sys.stdin.reconfigure(errors="replace")` 共存无冲突：readline 生效后退格按整字删除，不再产生 UTF-8 残片；保留 `reconfigure` 既符合最小改动原则，也不削弱异常字节流防护。

### 导入位置的取舍理由

选择放在 **`RuntimeLoop._console_input()` 入口**而非模块顶层：

1. **最小副作用半径**：仅在真正启动交互式控制台输入线程时才导入 `readline` 并注册 `PyOS_ReadlineFunctionPointer`，避免仅导入 `RuntimeLoop` 的单测或无头环境产生全局副作用。
2. **完整覆盖全部输入点**：全仓库仅 `_console_input()` 内调用 `input()`（`Console> `、`""`、`Command> ` 三处），放在该方法入口即可确保全部三条路径生效，且与紧随其后的 `sys.stdin.reconfigure(errors="replace")` 同处一处、语义聚合。
3. **不破坏 `ConsoleLogMuter` 语义**：`muter.mute()` / `muter.unmute()` 结构零改动，且回归测试断言退出 `Command> ` 后 `is_muted() is False`。

---

## 3. 新增测试说明

文件：`tests/test_console_input_backspace.py`

- **覆盖真实代码路径**：通过 `pty.openpty()` + 独立子进程（`subprocess.Popen`）运行真实的 `RuntimeLoop._console_input()`，确保子进程不继承 pytest 父进程的 `sys.modules["readline"]` 状态；参数化覆盖 `Command> `、`input("")`、`Console> ` 全部三个 `input()` 分支。
- **确定性保证**：
  - 显式清除 PTY 从端 `termios.IUTF8`（若平台提供），确保在 macOS 与 Linux 上未修复时都能稳定复现单字节退格残片，而修复后由 `readline` 的字符级编辑通过测试。
  - 使用独立管道 `READY\n` 握手与 `select` + 超时等待提示符（`Command> ` / `Console> `）或等待 `ICANON` 清除，无盲目 `sleep` 竞态。
  - 读取子进程结果管道时并发 `select` 排空 `master_fd`，避免 macOS libedit 在 `tcsetattr(..., TCSADRAIN, ...)` 时因主端未消费回显字节而阻塞。
  - 连续复跑 5 次均通过（每次 `0.73s–0.77s`，0 抖动）。
- **跨平台策略**：PTY 用例通过 `@pytest.mark.skipif(sys.platform == "win32", reason="PTY and readline are Unix-only")` 显式跳过，`pty`/`termios` 导入加平台守卫；`test_console_input_survives_missing_readline_module` 不依赖 PTY，在全平台运行。

---

## 4. 测试结果

| 范围 | 命令 | 结果 | 耗时 |
|---|---|---|---|
| 定向（修复前 / 红） | `PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest tests/test_console_input_backspace.py -v` | 3 failed, 1 passed | 3.20s |
| 定向（修复后 / 绿） | `PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest tests/test_console_input_backspace.py -v` | **4 passed** | 0.76s |
| 定向稳定性（5x 连跑） | `for i in 1 2 3 4 5; do PYTHONPATH=src .../pytest tests/test_console_input_backspace.py -q \|\| exit 1; done` | **5/5 全部 4 passed** | 0.73s–0.77s/次 |
| Console 相关回归 | `PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest tests/test_console_input_backspace.py tests/test_console_command_priority.py tests/test_console_log_muter.py tests/test_console_reload_command.py -q` | **32 passed** | 1.33s |
| 全量回归 | `PYTHONPATH=src /Volumes/Data/github.com/forchain/UShareIPlay/.venv/bin/pytest -q` | **3388 passed** | 328.62s (5m28s) |

---

## 5. 仍未验证项

- **远端真实服务面板人工输入复核**：本节点未连接远端主机 `ushare-play-103`、未部署、未重启服务、也未向 `./run.sh` 面板注入任何文本；部署后需由人工在真实服务控制台（Linux GNU readline + 实际终端/tmux 面板）下手工输入中文并按退格键做最终观感复核。
- **Linux GNU readline 环境实跑**：本机测试环境为 macOS（Python 3.13 + libedit readline）；Linux 生产环境（GNU readline）的回显与整字删除行为将在部署/CI 环节一并覆盖。

---

## 6. 建议的 PR 与 Squash 标题

- **PR 标题**：`fix(console): 导入 readline 修复控制台中文退格只删半个字符`
- **Squash 标题**：`fix(console): 导入 readline 修复控制台中文退格只删半个字符 (#618)`
- **PR Body 关联关闭**：`Closes #618`
