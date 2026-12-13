"""#582: 长座位 UI 流程在步骤边界让位于操作员命令，且不留半套状态。"""

from __future__ import annotations

import pytest

from tests.fakes.in_memory_seat_reservation_repository import (
    InMemorySeatReservationRepository,
)
from tests.fakes.in_memory_user_repository import InMemoryUserRepository
from tests.test_seat_use_cases import FakeSeatPanel
from ushareiplay.modules.seat.domain import DeskSnapshot, Reading
from ushareiplay.modules.seat.use_cases import SeatObservationService, SeatService


def _reading(seat_number: int) -> Reading:
    return Reading(
        occupied=False,
        is_empty=True,
        label=str(seat_number),
        has_state=False,
        has_default=True,
        has_rank=False,
        avatar_images=1,
    )


def _desks():
    return [
        DeskSnapshot(
            desk_id="desk-0",
            bounds={"x": 0, "y": 0, "width": 100, "height": 50},
            displayed=True,
            left=_reading(1),
            right=_reading(2),
            left_has_seat=True,
            right_has_seat=True,
            interactable=True,
        )
        for _ in range(6)
    ]


@pytest.mark.asyncio
async def test_expand_rescan_returns_before_taking_lock_when_input_pending():
    panel = FakeSeatPanel()
    observation = SeatObservationService(panel=panel, has_pending_input=lambda: True)

    changed = await observation.expand_rescan_and_collapse(None)

    assert changed is False
    assert panel.expanded is False, "让出时连面板都不该展开"


@pytest.mark.asyncio
async def test_seat_rescan_aborts_mid_scan_without_ledger_apply(monkeypatch):
    pending = {"value": False}

    class _PendingAfterFirstScroll(FakeSeatPanel):
        def scroll_to_row(self, desk_index, seat_desks=None, duration=100):
            pending["value"] = True
            return True

    panel = _PendingAfterFirstScroll()
    panel.desks_to_return = _desks()
    observation = SeatObservationService(
        panel=panel, has_pending_input=lambda: pending["value"]
    )
    applied = []
    monkeypatch.setattr(observation.ledger, "apply", lambda change: applied.append(change))

    changed = await observation.expand_rescan_and_collapse(None)

    assert changed is False
    assert applied == [], "半份扫描不得进入 ledger"
    assert observation.ledger.gate_state.last_rescan_ok is False
    assert panel.expanded is False, "让出后必须收起面板"


@pytest.mark.asyncio
async def test_find_owner_seat_defers_at_seat_boundary_without_clicking():
    panel = FakeSeatPanel()
    panel.desks_to_return = _desks()
    service = SeatService(
        panel=panel,
        invite_driver=object(),
        reservations=InMemorySeatReservationRepository(),
        users=InMemoryUserRepository(),
        has_pending_input=lambda: True,
    )

    result = await service.find_owner_seat()

    assert result == {"error": "deferred: operator command pending"}
    assert panel.clicked_empty_seats == []
