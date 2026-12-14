"""run36 黑盒验收探针（端到端 MessageManager 补漏链路）。

独立于开发者单测：复用仓库测试台的 `chat_window` fixture，但断言与模拟快照序列
全部独立编写。运行方式（在候选临时检出内）：
  cp probes/run36_pipeline_probe.py tests/_acceptance_run36_probe.py
  PYTHONPATH=src <venv>/python -m pytest -q tests/_acceptance_run36_probe.py
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from xml.sax.saxutils import escape

import pytest

from ushareiplay.adapters.outbound.appium.ui.gesture_handler import GestureHandler
from ushareiplay.modules.shared.config import ConfigSectionView


G16666 = "恭喜喜欢宫百万在此房间贡献出16666热力值"
G9999 = "恭喜喜欢宫百万在此房间贡献出9999热力值"
ANCHOR = "souler[喜欢宫百万]送给𝐎𝐫𝐞𝐨.！🍪"
ANNOUNCEMENT = "【心动糖果铺】恭喜「攸」获得227821soul币，快去看看>>"


def _xml(*contents):
    nodes = "".join(
        f'<node resource-id="message" text="{escape(c, {chr(34): "&quot;"})}"/>'
        for c in contents
    )
    return f"<hierarchy>{nodes}</hierarchy>"


class _Driver:
    def __init__(self, snapshots):
        self._queue = list(snapshots)
        self._last = snapshots[-1]

    @property
    def page_source(self):
        if self._queue:
            self._last = self._queue.pop(0)
        return self._last


def _wire(chat_window, monkeypatch, snapshots):
    handler = chat_window.handler
    handler.config = ConfigSectionView(
        "soul", {"room_owner": "Joyer", "elements": {"message_content": "message"}}
    )
    handler.driver = _Driver(snapshots)
    handler.key_actions = SimpleNamespace(switch_to_app=lambda: True)
    handler.send_message = MagicMock()

    container = SimpleNamespace(
        location={"x": 0, "y": 0}, size={"width": 100, "height": 100}
    )
    candidate = MagicMock()
    finder = MagicMock()
    finder.wait_for_element_clickable.return_value = container
    finder.find_child_elements.return_value = [candidate]
    finder.try_get_attribute.side_effect = (
        lambda _e, attr: ANCHOR if attr == "text" else None
    )
    handler.element_finder = finder

    gesture = GestureHandler(handler)
    gesture._perform_swipe = MagicMock(return_value=True)
    handler.gesture_handler = gesture

    manager = chat_window.manager
    manager._handler = handler
    monkeypatch.setattr(manager, "_get_seat_manager", lambda: None)
    monkeypatch.setattr(chat_window.command_manager, "notify_gift_receive", AsyncMock())
    manager.observe([ANCHOR])
    return manager


@pytest.mark.asyncio
async def test_pipeline_overlap_gift_dispatched_once(chat_window, monkeypatch):
    snapshots = [
        _xml(G16666, "souler[Carol]说：最新"),
        _xml(ANCHOR, G16666),
    ]
    manager = _wire(chat_window, monkeypatch, snapshots)
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
    assert user.heat_value == 16666, f"heat observed={user.heat_value}"
    assert critical.count(G16666) == 1, f"critical count={critical.count(G16666)}"


@pytest.mark.asyncio
async def test_pipeline_same_screen_pair_both_dispatched(chat_window, monkeypatch):
    snapshots = [
        _xml(G16666, G16666, "souler[Carol]说：最新"),
        _xml(ANCHOR, G16666, G16666),
    ]
    manager = _wire(chat_window, monkeypatch, snapshots)
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
    assert user.heat_value == 33332, f"heat observed={user.heat_value}"
    assert critical.count(G16666) == 2, f"critical count={critical.count(G16666)}"


@pytest.mark.asyncio
async def test_pipeline_mixed_batch(chat_window, monkeypatch):
    snapshots = [
        _xml(G9999, "souler[Carol]说：最新"),
        _xml(ANCHOR, G16666, G16666, G9999),
    ]
    manager = _wire(chat_window, monkeypatch, snapshots)
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
    assert user.heat_value == 2 * 16666 + 9999, f"heat observed={user.heat_value}"
    assert critical.count(G16666) == 2
    assert critical.count(G9999) == 1


@pytest.mark.asyncio
async def test_pipeline_new_live_message_mid_scan(chat_window, monkeypatch):
    live = "souler[Dave]说：新来的"
    snapshots = [
        _xml(G16666, "souler[Carol]说：最新"),
        _xml(ANCHOR, G16666, "souler[Carol]说：最新", live),
    ]
    manager = _wire(chat_window, monkeypatch, snapshots)
    await manager.process_missed_messages()

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    logged = [
        c.args[0]
        for c in (
            chat_window.logger.info.call_args_list
            + chat_window.logger.critical.call_args_list
        )
    ]
    assert user.heat_value == 16666, f"heat observed={user.heat_value}"
    assert logged.count(live) == 1, f"live logged={logged.count(live)}"


@pytest.mark.asyncio
async def test_pipeline_cross_batch_same_gift_processed_again(chat_window):
    manager = chat_window.manager
    await manager.dispatch_intake([G16666], room_owner="Joyer", from_backfill=True)
    await manager.dispatch_intake([G16666], room_owner="Joyer", from_backfill=True)

    user = await chat_window.controller.user_repository.get_by_username("喜欢宫百万")
    critical = [c.args[0] for c in chat_window.logger.critical.call_args_list]
    assert user.heat_value == 33332, f"heat observed={user.heat_value}"
    assert critical.count(G16666) == 2


def _prime_backfill(chat_window, monkeypatch, scanned):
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
    manager.observe(["anchor"])
    return manager


@pytest.mark.asyncio
async def test_586_unwrapped_system_announcement_same_batch_dedup_unchanged(
    chat_window, monkeypatch
):
    manager = _prime_backfill(
        chat_window, monkeypatch, ["anchor", ANNOUNCEMENT, ANNOUNCEMENT]
    )
    await manager.process_missed_messages()
    logged = [
        c.args[0]
        for c in (
            chat_window.logger.info.call_args_list
            + chat_window.logger.critical.call_args_list
        )
    ]
    assert logged.count(ANNOUNCEMENT) == 1, f"logged={logged.count(ANNOUNCEMENT)}"


@pytest.mark.asyncio
async def test_583_symmetric_echo_check_unchanged(chat_window, monkeypatch):
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", ANNOUNCEMENT])

    async def resolve_after_live():
        await manager.dispatch_intake([ANNOUNCEMENT], room_owner="群主")
        return "群主"

    manager.resolve_room_owner = resolve_after_live
    await manager.process_missed_messages()
    logged = [
        c.args[0]
        for c in (
            chat_window.logger.info.call_args_list
            + chat_window.logger.critical.call_args_list
        )
    ]
    assert logged.count(ANNOUNCEMENT) == 1, f"logged={logged.count(ANNOUNCEMENT)}"


@pytest.mark.asyncio
async def test_586_wrapped_duplicate_user_lines_still_both_dispatched(
    chat_window, monkeypatch
):
    line = "souler[Joyer]说：在"
    manager = _prime_backfill(chat_window, monkeypatch, ["anchor", line, line])
    await manager.process_missed_messages()
    logged = [
        c.args[0]
        for c in (
            chat_window.logger.info.call_args_list
            + chat_window.logger.critical.call_args_list
        )
    ]
    assert logged.count(line) == 2, f"logged={logged.count(line)}"
