"""Independent black-box probe for AC-001, AC-002, AC-003 (run80 PR #627).

Uses ONLY the public API of `ushareiplay.modules.timer` (`Timer`, `TimerUseCases`)
with in-memory adapters for `TimerRepository`, `Clock`, and `TimerMessageSink`.
Does NOT import or depend on any implementation-internal attributes or tests.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import sys
from typing import Any

from ushareiplay.modules.timer import Timer, TimerUseCases


class InMemoryTimerRepository:
    def __init__(self) -> None:
        self._items: dict[str, Timer] = {}

    async def prepare(self) -> None:
        return None

    async def count(self) -> int:
        return len(self._items)

    async def list_all(self) -> list[Timer]:
        return list(self._items.values())

    async def get_by_key(self, key: str) -> Timer | None:
        return self._items.get(key)

    async def create(
        self,
        key: str,
        message: str,
        target_time: str,
        repeat: bool = False,
        enabled: bool = True,
        next_trigger: dt.datetime | None = None,
    ) -> Timer:
        t = Timer(
            key=key,
            message=message,
            target_time=target_time,
            repeat=repeat,
            enabled=enabled,
            next_trigger=next_trigger,
        )
        self._items[key] = t
        return t

    async def get_or_create(self, key: str, defaults: dict[str, Any]) -> tuple[Timer, bool]:
        if key in self._items:
            return self._items[key], False
        t = await self.create(key=key, **defaults)
        return t, True

    async def delete_by_key(self, key: str) -> bool:
        return self._items.pop(key, None) is not None

    async def update_enabled(self, key: str, enabled: bool) -> bool:
        t = self._items.get(key)
        if t is None:
            return False
        self._items[key] = Timer(
            key=t.key,
            message=t.message,
            target_time=t.target_time,
            repeat=t.repeat,
            enabled=enabled,
            next_trigger=t.next_trigger,
        )
        return True

    async def update_next_trigger(self, key: str, next_trigger: dt.datetime) -> bool:
        t = self._items.get(key)
        if t is None:
            return False
        self._items[key] = Timer(
            key=t.key,
            message=t.message,
            target_time=t.target_time,
            repeat=t.repeat,
            enabled=t.enabled,
            next_trigger=next_trigger,
        )
        return True


class FakeClock:
    def __init__(self, start: dt.datetime) -> None:
        self._now = start

    def now(self) -> dt.datetime:
        return self._now

    def advance_to(self, value: dt.datetime) -> None:
        self._now = value

    async def sleep(self, seconds: float) -> None:
        await asyncio.sleep(0)


class RecordingSink:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def enqueue(
        self,
        content: str,
        *,
        nickname: str = "Timer",
        sleep_exempt: bool = True,
    ) -> None:
        self.messages.append(
            {"content": content, "nickname": nickname, "sleep_exempt": sleep_exempt}
        )


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[dict[str, str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append({"level": record.levelname, "message": record.getMessage()})

    def clear(self) -> None:
        self.records.clear()


def make_sut(
    name: str,
    start_time: dt.datetime,
) -> tuple[TimerUseCases, InMemoryTimerRepository, FakeClock, RecordingSink, ListHandler]:
    repo = InMemoryTimerRepository()
    clock = FakeClock(start_time)
    sink = RecordingSink()
    logger = logging.getLogger(f"probe.{name}")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.DEBUG)
    handler = ListHandler()
    logger.addHandler(handler)
    sut = TimerUseCases(repository=repo, clock=clock, sink=sink, logger=logger)
    return sut, repo, clock, sink, handler


async def yield_loop(ticks: int = 10) -> None:
    for _ in range(ticks):
        await asyncio.sleep(0)


async def probe_ac001() -> dict[str, Any]:
    sut, _repo, clock, sink, handler = make_sut(
        "ac001", dt.datetime(2026, 12, 29, 10, 0, 0)
    )
    await sut.start()
    added = await sut.add_timer("rep_1005", "hourly-msg", "10:05", repeat=True)
    await sut.stop()
    running_after_stop = sut.is_running()

    before_timer = sut.get_timer("rep_1005")
    before_next = before_timer.next_trigger.isoformat() if before_timer and before_timer.next_trigger else None

    # Advance past the repeating timer's target time while stopped.
    clock.advance_to(dt.datetime(2026, 12, 29, 12, 0, 0))
    handler.clear()

    await sut.resume()
    await yield_loop()

    running_after_resume = sut.is_running()
    after_timer = sut.get_timer("rep_1005")
    after_next = after_timer.next_trigger.isoformat() if after_timer and after_timer.next_trigger else None
    logs = list(handler.records)

    has_false_resumed = any("Timer manager resumed" in r["message"] for r in logs)
    has_start_warning = any(
        r["level"] in ("WARNING", "ERROR", "CRITICAL") and "/timer start" in r["message"]
        for r in logs
    )
    next_trigger_unchanged = before_next is not None and before_next == after_next
    no_sink_messages = len(sink.messages) == 0

    checks = {
        "added": added,
        "running_after_stop_is_false": running_after_stop is False,
        "not_auto_restarted": running_after_resume is False,
        "no_false_resumed_log": not has_false_resumed,
        "warns_with_timer_start": has_start_warning,
        "expired_repeat_not_advanced": next_trigger_unchanged,
        "no_sink_messages": no_sink_messages,
    }
    return {
        "id": "AC-001",
        "passed": all(checks.values()),
        "checks": checks,
        "observed": {
            "running_after_stop": running_after_stop,
            "running_after_resume": running_after_resume,
            "status_line_after_resume": sut.status_line(),
            "before_next_trigger": before_next,
            "after_next_trigger": after_next,
            "sink_messages": sink.messages,
            "logs": logs,
        },
    }


async def probe_ac002() -> dict[str, Any]:
    sut, _repo, clock, sink, handler = make_sut(
        "ac002", dt.datetime(2026, 12, 29, 10, 0, 0)
    )
    await sut.start()
    added = await sut.add_timer("due_1005", "resume-fires", "10:05", repeat=False)
    sut.pause()
    paused_after_pause = sut.is_paused()

    # Timer becomes due while paused: must NOT fire.
    clock.advance_to(dt.datetime(2026, 12, 29, 10, 6, 0))
    await yield_loop()
    fired_while_paused = list(sink.messages)

    handler.clear()
    await sut.resume()
    running_after_resume = sut.is_running()
    paused_after_resume = sut.is_paused()
    logs = list(handler.records)

    await yield_loop()
    fired_after_resume = list(sink.messages)

    await sut.stop()

    has_stopped_warning = any("/timer start" in r["message"] for r in logs)
    has_resumed_info = any(
        r["level"] == "INFO" and "Timer manager resumed" in r["message"] for r in logs
    )
    checks = {
        "added": added,
        "paused_after_pause_is_true": paused_after_pause is True,
        "no_fire_while_paused": len(fired_while_paused) == 0,
        "running_after_resume_is_true": running_after_resume is True,
        "paused_after_resume_is_false": paused_after_resume is False,
        "no_stopped_warning": not has_stopped_warning,
        "has_resumed_info": has_resumed_info,
        "fires_after_resume": len(fired_after_resume) == 1
        and fired_after_resume[0]["content"] == "resume-fires",
    }
    return {
        "id": "AC-002",
        "passed": all(checks.values()),
        "checks": checks,
        "observed": {
            "paused_after_pause": paused_after_pause,
            "fired_while_paused": fired_while_paused,
            "running_after_resume": running_after_resume,
            "paused_after_resume": paused_after_resume,
            "fired_after_resume": fired_after_resume,
            "logs": logs,
        },
    }


async def probe_ac003() -> dict[str, Any]:
    sut, _repo, clock, sink, handler = make_sut(
        "ac003", dt.datetime(2026, 12, 29, 10, 0, 0)
    )
    await sut.start()
    await sut.stop()
    running_after_stop = sut.is_running()

    added = await sut.add_timer("restart_1001", "restarted-ok", "10:01", repeat=False)
    handler.clear()
    await sut.start()
    running_after_start = sut.is_running()

    clock.advance_to(dt.datetime(2026, 12, 29, 10, 2, 0))
    await yield_loop()
    fired_after_start = list(sink.messages)

    await sut.stop()

    checks = {
        "added": added,
        "running_after_stop_is_false": running_after_stop is False,
        "running_after_start_is_true": running_after_start is True,
        "fires_after_restart": len(fired_after_start) == 1
        and fired_after_start[0]["content"] == "restarted-ok",
    }
    return {
        "id": "AC-003",
        "passed": all(checks.values()),
        "checks": checks,
        "observed": {
            "running_after_stop": running_after_stop,
            "running_after_start": running_after_start,
            "fired_after_start": fired_after_start,
            "logs": list(handler.records),
        },
    }


async def main() -> int:
    results = [
        await probe_ac001(),
        await probe_ac002(),
        await probe_ac003(),
    ]
    overall = all(r["passed"] for r in results)
    payload = {"overall_passed": overall, "results": results}
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
