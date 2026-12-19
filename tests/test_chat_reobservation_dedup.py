"""实时窗口重排后的回声：同一行已在账本里，实时再看到它不得重复落盘。

补漏扫描（以及随后的 ``send_message("")`` 回底）会重排聊天窗口，下一次实时
``observe`` 可能把一段已派发过的旧行（机器人自己的气泡、系统改主题通知）重新
当成新行送回 ``dispatch_intake``。这些行早已记进跨轮次账本，但实时路径原先只挡
「补漏派发过的回声」，账本里由实时自己记下的行仍会再次落盘 —— chat.log 因此出现
同一条消息两次，服务日志也跟着重复一条 ``Own message skipped``。

真实用户把同一句话再说一遍仍应照常派发：本守卫只挡自身消息与无发送者包裹的
系统通知，普通用户发言（带 ``souler[...]说：`` 包裹）不受影响。
"""

import asyncio
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from ushareiplay.adapters.inbound.runtime.message_manager import MessageManager
from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch


def _run(coro):
    return asyncio.run(coro)


def _logged(logger):
    return [call.args[0] for call in logger.info.call_args_list]


def _configure_own_messages(chat_window):
    chat_window.handler.send_message = lambda _message: None
    dispatch = MessageDispatch(chat_window.handler)
    chat_window.manager.configure_message_dispatch(dispatch)
    return dispatch


def test_realtime_reobservation_of_own_message_logs_once(chat_window):
    """窗口重排后实时再看到机器人自己的气泡：只落一次，只跳过一次。"""
    dispatch = _configure_own_messages(chat_window)
    manager = chat_window.manager
    text = "Updating topic to Western Music"
    dispatch.send_screen_message(text)
    line = f"souler[Joyer]说：{text}"

    _run(manager.dispatch_intake([line], room_owner="群主"))
    _run(manager.dispatch_intake([line], room_owner="群主"))

    assert _logged(chat_window.logger).count(line) == 1
    own_skips = [
        call.args[0]
        for call in chat_window.handler.logger.info.call_args_list
        if "Own message skipped" in str(call.args[0])
    ]
    assert len(own_skips) == 1


def test_realtime_reobservation_of_system_notice_logs_once(chat_window):
    """机器人改主题产生的系统通知被窗口重排带回：只落一次。"""
    manager = chat_window.manager
    line = "兴趣主题已更换为「Western Music」"

    _run(manager.dispatch_intake([line], room_owner="群主"))
    _run(manager.dispatch_intake([line], room_owner="群主"))

    assert _logged(chat_window.logger).count(line) == 1


def test_realtime_repeated_user_line_is_still_dispatched_twice(chat_window):
    """真实用户把同一句话再说一遍：不能被账本误杀。"""
    manager = chat_window.manager
    line = "souler[Bob]说：在"

    _run(manager.dispatch_intake([line], room_owner="群主"))
    _run(manager.dispatch_intake([line], room_owner="群主"))

    assert _logged(chat_window.logger).count(line) == 2


def test_reordered_window_replaying_seen_lines_logs_once(chat_window):
    """补漏回底重排窗口后，observe 把已见行当新行送回：经派发缝只落一次。

    复现生产序列（run28 段 B 11:03:22 的一对）：实时窗口 ``[主题, 兴趣主题通知,
    标题]``，补漏滚动并 ``send_message("")`` 回底后屏幕以 ``[标题, 主题, 通知]``
    的顺序重排，``observe`` 把 ``[主题, 通知]`` 重新判为新增；``dispatch_intake``
    必须认账本，不能重复落盘。
    """
    dispatch = _configure_own_messages(chat_window)
    manager = chat_window.manager
    topic_text = "Updating topic to Western Music"
    title_text = "标题已更新为: 冥想瑜伽"
    dispatch.send_screen_message(topic_text)
    dispatch.send_screen_message(title_text)
    topic_line = f"souler[Joyer]说：{topic_text}"
    notice = "兴趣主题已更换为「Western Music」"
    title_line = f"souler[Joyer]说：{title_text}"

    seen = [topic_line, notice, title_line]
    manager.observe(seen)
    _run(manager.dispatch_intake(seen, room_owner="群主"))

    # 补漏滚动并 send_message("") 回底后，窗口以另一种顺序重排
    delta = manager.observe([title_line, topic_line, notice])
    assert delta.missed is False
    assert delta.new_lines == (topic_line, notice)

    _run(manager.dispatch_intake(delta.new_lines, room_owner="群主"))

    logged = _logged(chat_window.logger)
    assert logged.count(topic_line) == 1
    assert logged.count(notice) == 1
    assert logged.count(title_line) == 1


GIFT_LINE = "souler[🍪]送给Joyer 【繁花香颂】"


def _critical(logger):
    return [call.args[0] for call in logger.critical.call_args_list]


def _prepare_backfill(chat_window, monkeypatch):
    """让补漏扫描只回底、不改窗口，并跳过座位会话与礼物通知副作用。"""
    manager = chat_window.manager
    handler = chat_window.handler
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.gesture_handler = MagicMock()
    handler.gesture_handler.scroll_container_until_element.return_value = (
        "message_list",
        MagicMock(),
        ["anchor"],
    )
    handler.send_message = MagicMock()
    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)
    monkeypatch.setattr(
        chat_window.command_manager, "notify_gift_receive", AsyncMock()
    )
    return manager


@pytest.mark.asyncio
async def test_gift_reread_after_backfill_bottom_scroll_is_not_dispatched_again(
    chat_window, monkeypatch
):
    """实时派发礼物 -> 补漏回底重排 -> 实时重读同一行：只处理一次。"""
    manager = _prepare_backfill(chat_window, monkeypatch)

    await manager.dispatch_intake([GIFT_LINE], room_owner="Joyer")
    manager.observe(["anchor"])
    await manager.process_missed_messages()

    delta = manager.observe(["anchor", GIFT_LINE])
    assert delta.new_lines == (GIFT_LINE,)
    await manager.dispatch_intake(delta.new_lines, room_owner="Joyer")

    assert _critical(chat_window.logger).count(GIFT_LINE) == 1
    queued = await chat_window.message_queue.get_all_messages()
    thanked = [message.content for message in queued.values()].count("@🍪 谢谢")
    assert thanked == 1


@pytest.mark.asyncio
async def test_same_gift_after_reorder_window_is_dispatched_again(
    chat_window, monkeypatch
):
    """回底窗口外的同文本礼物是又一次真实送礼：必须照常处理。"""
    _prepare_backfill(chat_window, monkeypatch)
    manager = chat_window.manager

    await manager.dispatch_intake([GIFT_LINE], room_owner="Joyer")
    manager._last_backfill_bottom_scroll_at = (
        time.monotonic() - MessageManager.REORDER_ECHO_TTL_SECONDS - 1
    )
    await manager.dispatch_intake([GIFT_LINE], room_owner="Joyer")

    assert _critical(chat_window.logger).count(GIFT_LINE) == 2


@pytest.mark.asyncio
async def test_two_identical_gifts_in_one_live_batch_are_both_dispatched(
    chat_window, monkeypatch
):
    """同屏两条同文本礼物逐条派发，不按文本合并。"""
    _prepare_backfill(chat_window, monkeypatch)
    manager = chat_window.manager

    await manager.dispatch_intake([GIFT_LINE, GIFT_LINE], room_owner="Joyer")

    assert _critical(chat_window.logger).count(GIFT_LINE) == 2
    queued = await chat_window.message_queue.get_all_messages()
    thanked = [message.content for message in queued.values()].count("@🍪 谢谢")
    assert thanked == 2
