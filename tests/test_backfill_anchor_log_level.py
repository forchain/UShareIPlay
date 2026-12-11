from unittest.mock import MagicMock

import pytest


@pytest.mark.asyncio
async def test_backfill_anchor_trace_stays_out_of_critical_channel(monkeypatch, chat_window):
    """回溯锚点只是排查线索，不能占用 CRITICAL 频道。

    AGENTS.md 的日志静默铁律：INFO/CRITICAL 只留给真实行为触发（座位/用户变更、
    解析命令、进退房、弹窗交互、错误异常）。聊天补漏是周期性检测，每次扫到
    「漏掉的行」都会走一遍回溯，把锚点原文按 CRITICAL 记一条 —— 一天下来
    几十条非错误日志淹在最高频道里，真出错时反而看不见。

    锚点内容对排查有用，所以留着，但降到 DEBUG。
    """
    manager = chat_window.manager
    manager.observe(["old_anchor"])

    handler_mock = MagicMock()
    handler_mock.controller = chat_window.controller
    handler_mock.config = {"soul": {"room_owner": "Joyer"}}
    handler_mock.key_actions.switch_to_app.return_value = True
    handler_mock.gesture_handler.scroll_container_until_element.return_value = (
        "message_list",
        MagicMock(),
        ["old_anchor"],
    )
    handler_mock.element_finder.try_find_element.return_value = None
    manager._handler = handler_mock

    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)

    await manager.process_missed_messages()

    handler_mock.logger.critical.assert_not_called()
    handler_mock.logger.debug.assert_any_call("last_chat=old_anchor")
