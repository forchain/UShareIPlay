"""服务起不来时的重启策略：退避重试到服务真的回来，而不是瞬间烧完重试次数。

2026-12-10 23:01 的停机教训：Appium 掉线后主进程的重启循环 10 次重试之间
没有任何等待，1 秒内全部烧完 → 进程退出 → 进程退出后没有守护再拉起它 →
Appium 23:50 恢复了也没人知道 → 停机 50 分钟。

这里锁住两件事：
- 起不来（Appium / 设备不可达）要退避重试，窗口内不放弃；
- 配置错误仍然当场退出（fail-fast 不变），运行期崩溃仍然连崩就退出。
"""

import asyncio

import pytest

import ushareiplay.__main__ as app_main
from ushareiplay.modules.shared.config import MissingElementKey


def _silence_db(monkeypatch):
    """main() 收尾会 close_db；这里换成空实现，测试不碰真实数据库。"""

    async def _noop():
        pass

    monkeypatch.setattr(app_main, "init_db", _noop)
    monkeypatch.setattr(app_main, "close_db", _noop)


def _fake_clock(monkeypatch):
    """把时间换成可数的刻度：每次等待推进固定秒数，窗口判定完全确定。"""
    clock = {"now": 0.0}

    def _monotonic():
        return clock["now"]

    async def _sleep(delay):
        clock["now"] += delay

    monkeypatch.setattr(app_main.time, "monotonic", _monotonic)
    monkeypatch.setattr(app_main.asyncio, "sleep", _sleep)
    return clock


def _fast_backoff(monkeypatch, window):
    """退避固定 0.01 秒，窗口由调用方给（单位：秒）。"""
    monkeypatch.setattr(app_main, "RESTART_BACKOFF_SECONDS", 0.01)
    monkeypatch.setattr(app_main, "MAX_RESTART_BACKOFF_SECONDS", 0.01)
    monkeypatch.setattr(app_main, "SERVICE_UNAVAILABLE_WINDOW_SECONDS", window)


def test_service_unavailable_keeps_retrying_instead_of_burning_all_attempts(monkeypatch):
    """Appium 起不来时不能 10 次就退出：退避重试，窗口内一直等。"""
    _silence_db(monkeypatch)
    _fake_clock(monkeypatch)
    _fast_backoff(monkeypatch, window=0.5)
    attempts = []

    async def _failing_run_app():
        attempts.append(1)
        raise app_main.ServiceUnavailable("Appium unreachable")

    monkeypatch.setattr(app_main, "run_app", _failing_run_app)

    asyncio.run(app_main.main())

    assert len(attempts) > 10, "重试次数不能像旧策略那样瞬间烧完就退出"


def test_service_unavailable_gives_up_after_the_window(monkeypatch, capsys):
    """窗口耗尽后放弃，并留下可读的日志，别让服务变成永动机。"""
    _silence_db(monkeypatch)
    _fake_clock(monkeypatch)
    _fast_backoff(monkeypatch, window=0)

    async def _failing_run_app():
        raise app_main.ServiceUnavailable("Appium unreachable")

    monkeypatch.setattr(app_main, "run_app", _failing_run_app)

    exit_code = asyncio.run(app_main.main())

    assert exit_code == 1
    assert "unavailable" in capsys.readouterr().out


def test_a_fresh_outage_gets_a_fresh_window(monkeypatch):
    """服务恢复后再次掉线，重新开始计时，而不是沿用上一次的窗口。"""
    _silence_db(monkeypatch)
    _fake_clock(monkeypatch)
    _fast_backoff(monkeypatch, window=0.05)
    calls = []

    async def _flaky_run_app():
        calls.append(len(calls))
        if len(calls) == 6:
            # 服务起来了又自己停了：恢复之后窗口要重新开始计时
            return False
        raise app_main.ServiceUnavailable("Appium unreachable")

    monkeypatch.setattr(app_main, "run_app", _flaky_run_app)

    asyncio.run(app_main.main())

    # 不重新计时的话，第 7 次尝试就会放弃；重新计时后新一轮还能再试 5 次
    assert len(calls) > 7


def test_a_crash_loop_still_gives_up(monkeypatch, capsys):
    """运行期崩溃的老语义不变：连崩 10 次就退出。"""
    _silence_db(monkeypatch)
    calls = []

    async def _crashing_run_app():
        calls.append(len(calls))
        raise RuntimeError("boom")

    monkeypatch.setattr(app_main, "run_app", _crashing_run_app)

    exit_code = asyncio.run(app_main.main())

    assert exit_code == 1
    assert len(calls) == 10
    assert "too many times" in capsys.readouterr().out


def test_user_stop_returns_exit_code_zero(monkeypatch, capsys):
    """用户主动停服返回 0，供 run.sh 区分手动停服与异常退出。"""
    _silence_db(monkeypatch)

    async def _user_stop():
        return True

    monkeypatch.setattr(app_main, "run_app", _user_stop)

    exit_code = asyncio.run(app_main.main())

    assert exit_code == 0
    assert "stopped by user" in capsys.readouterr().out


def test_startup_failure_is_reported_as_service_unavailable(monkeypatch):
    """起不来（Appium 不可达）要和配置错误分开：前者可重试。"""
    _silence_db(monkeypatch)

    class _Unreachable:
        def __init__(self, config):
            raise RuntimeError("Appium unreachable")

    monkeypatch.setattr(app_main, "AppContainer", _Unreachable)
    monkeypatch.setattr(app_main.ConfigLoader, "load_config", lambda *a, **k: {})

    with pytest.raises(app_main.ServiceUnavailable):
        asyncio.run(app_main.run_app())


def test_config_errors_are_not_turned_into_retryable_failures(monkeypatch):
    """配置错误重试也不会好：不能被翻译成可重试的启动失败。"""
    _silence_db(monkeypatch)

    class _BadConfig:
        def __init__(self, config):
            raise MissingElementKey("soul", "button_send")

    monkeypatch.setattr(app_main, "AppContainer", _BadConfig)
    monkeypatch.setattr(app_main.ConfigLoader, "load_config", lambda *a, **k: {})

    with pytest.raises(MissingElementKey):
        asyncio.run(app_main.run_app())
