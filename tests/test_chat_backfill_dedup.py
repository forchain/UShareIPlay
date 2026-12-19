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


def test_missing_anchor_keeps_the_ledger_for_the_next_round(chat_window, monkeypatch):
    """锚点消失时保留账本：下一轮从新锚点续扫，已派发过的行不会被重复派发。"""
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
    assert line in manager._backfilled
    assert any(
        "保留已派发账本" in call.args[0]
        for call in chat_window.handler.logger.info.call_args_list
    )


def test_backfill_requests_whitespace_normalized_anchor_match(chat_window, monkeypatch):
    """多行/横幅锚点在两次渲染间空白可能不同：扫描请求折叠空白后匹配。"""
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", "line"])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())

    kwargs = (
        chat_window.handler.gesture_handler.scroll_container_until_element.call_args.kwargs
    )
    assert kwargs.get("normalize_match") is True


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


# ---------------------------------------------------------------------------
# #583 / N3：补漏派发前的对称回声检查
# ---------------------------------------------------------------------------

ANNOUNCEMENT = "【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>"


def test_live_dispatch_inside_the_backfill_window_is_not_logged_twice(
    chat_window, monkeypatch
):
    """T1 竞态：账本快照已取、补漏派发未到时，实时先派发了同一条公告。

    补漏在取快照（`known_chats`）与真正派发之间 `await resolve_room_owner()`；
    实时路径在这个让出窗口里派发的行不在快照里。补漏派发前必须实时查账本，
    命中「来源是实时」的同一行就跳过，否则同一公告会落盘两次（#583）。
    """
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", ANNOUNCEMENT])
    manager.observe(["anchor"])

    async def resolve_after_live_dispatch():
        await manager.dispatch_intake([ANNOUNCEMENT], room_owner="群主")
        return "群主"

    manager.resolve_room_owner = resolve_after_live_dispatch

    _run(manager.process_missed_messages())

    assert _logged(chat_window.logger).count(ANNOUNCEMENT) == 1


def test_same_batch_duplicate_system_announcement_is_logged_once(
    chat_window, monkeypatch
):
    """T2 同批重复：一次补漏扫描里有两条相同的无包裹系统公告，只落一次。"""
    manager = _prime_backfill(
        chat_window, monkeypatch, ["anchor", ANNOUNCEMENT, ANNOUNCEMENT]
    )
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())

    assert _logged(chat_window.logger).count(ANNOUNCEMENT) == 1


def test_two_identical_wrapped_user_lines_in_one_batch_are_both_dispatched(
    chat_window, monkeypatch
):
    """T3 带包裹的用户发言：同批两条同文本是两条真实消息，不能被合并。"""
    line = "souler[Joyer]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line, line])
    manager.observe(["anchor"])

    _run(manager.process_missed_messages())

    assert _logged(chat_window.logger).count(line) == 2


def test_ledger_key_strips_the_quoted_segment_for_the_echo_check(chat_window):
    """T4 账本键仍按 `strip_quoted_segment` 归一：带引用的实时行挡住其裸正文。"""
    manager = chat_window.manager
    quoted = "souler[Bob]说：「hello」 在"
    bare = "souler[Bob]说：在"

    _run(manager.dispatch_intake([quoted], room_owner="群主"))
    _run(manager.dispatch_intake([bare], room_owner="群主", from_backfill=True))

    assert _logged(chat_window.logger).count(quoted) == 1
    assert _logged(chat_window.logger).count(bare) == 0
