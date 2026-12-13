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
