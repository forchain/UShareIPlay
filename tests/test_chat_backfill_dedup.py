"""补漏（backfill）跨轮次去重：一行只派发一次。

`_scan_missed_history` 每一轮都会滚到同一批历史行；旧实现只拿 3 行宽的实时窗口
`_known` 去重，滚过去的行下一轮会被重扫、重写日志、重入队。现在补漏只认一个
跨轮次的已派发账本（`MessageManager._backfilled`），它由唯一的派发缝写入。
"""

import asyncio
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager


def _run(coro):
    return asyncio.run(coro)


def _prime_backfill(chat_window, monkeypatch, scanned):
    """让下一次补漏读到固定的手势结果，并跳过座位子系统的 UI 会话。"""
    manager = chat_window.manager
    handler = chat_window.handler
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.gesture_handler = MagicMock()
    handler.gesture_handler.scroll_container_until_element.return_value = (
        "message_list",
        MagicMock(),
        list(scanned),
    )
    handler.send_message = MagicMock()
    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)
    return manager


def _logged(logger):
    return [call.args[0] for call in logger.info.call_args_list]


def test_two_backfill_rounds_log_and_dispatch_a_line_once(chat_window, monkeypatch):
    """同一个手势结果连续补漏两轮：同一行只派发一次、只记一次。"""
    line = "souler[Bob]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())
    _run(manager.process_missed_messages())

    assert _logged(chat_window.logger).count(line) == 1
    chat_window.logger.warning.assert_not_called()


def test_two_identical_rows_in_one_scan_are_both_dispatched(chat_window, monkeypatch):
    """同一次扫描里同文本、不同位置的两行是两条真实消息，不能被合并。"""
    line = "souler[Alice]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line, line])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())

    assert _logged(chat_window.logger).count(line) == 2


def test_live_observe_after_backfill_logs_once_and_never_warns(chat_window, monkeypatch):
    """补漏派发过一行后实时再看到它：只写一条，且不再有补漏的 [W]。

    补漏滚动（以及随后的 send_message("") 回底）会让这一行再次出现在实时
    观察里；实时路径必须认账本里「补漏已派发」这条记录，不能把它当成新行。
    """
    line = "souler[Bob]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())  # 补漏派发 -> info 一条

    delta = manager.observe(["anchor", line])
    _run(manager.dispatch_intake(delta.new_lines, room_owner="群主"))  # 跨路径回声 -> 跳过

    assert _logged(chat_window.logger).count(line) == 1
    chat_window.logger.warning.assert_not_called()


def test_live_repeated_line_is_dispatched_twice(chat_window):
    """实时派发过的同一文本再被实时派发：是真的又发了一次，不许被账本误杀。"""
    line = "souler[Bob]说：在"
    manager = chat_window.manager

    _run(manager.dispatch_intake([line], room_owner="群主"))
    _run(manager.dispatch_intake([line], room_owner="群主"))

    assert _logged(chat_window.logger).count(line) == 2


def test_two_backfill_rounds_queue_a_command_once(chat_window, monkeypatch):
    """命令行被两轮补漏扫描：`MessageQueue` 只收到一次 `put_message`。"""
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", "souler[Bob]说：$info"])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())
    second_round = _run(manager.process_missed_messages())

    queued = [m.content for m in _run(chat_window.message_queue.get_all_messages()).values()]
    assert queued.count("$info") == 1
    assert second_round == set()


def test_missing_anchor_clears_the_ledger(chat_window, monkeypatch):
    """锚点消失（重进房间最典型）时账本清空，旧行不会压住新房间的消息。"""
    line = "souler[Bob]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())
    assert line in manager._backfilled

    chat_window.handler.gesture_handler.scroll_container_until_element.return_value = (
        None,
        None,
        [],
    )

    assert _run(manager.process_missed_messages()) is None
    assert manager._backfilled == {}


def test_ledger_is_bounded_by_capacity(chat_window, monkeypatch):
    """容量上限：账本永远不会超过 `BACKFILL_LEDGER_MAXLEN` 条。"""
    manager = chat_window.manager
    monkeypatch.setattr(MessageManager, "BACKFILL_LEDGER_MAXLEN", 3)

    for i in range(5):
        manager._record_dispatched(f"souler[A]说：{i}")

    assert list(manager._backfilled) == [
        "souler[A]说：2",
        "souler[A]说：3",
        "souler[A]说：4",
    ]


def test_ledger_is_bounded_by_ttl(chat_window):
    """TTL 上限：超过存活期的账本项在下一次写入时被淘汰。"""
    manager = chat_window.manager
    manager._backfilled["souler[Old]说：旧"] = (
        time.monotonic() - MessageManager.BACKFILL_LEDGER_TTL_SECONDS - 1,
        False,
    )

    manager._record_dispatched("souler[New]说：新")

    assert "souler[Old]说：旧" not in manager._backfilled
    assert "souler[New]说：新" in manager._backfilled
