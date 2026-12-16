"""run46 独立黑盒探针：Timer 管理器 stop→start 重启动路径。

公开接缝：TimerUseCases(repository, clock, sink) 的 create_timer/start/stop/pause/resume
与 InMemoryTimerRepository / RecordingTimerMessageSink 两个仓库既有替身。
运行方式：PYTHONPATH=src python probes/run46_timer_restart_probe.py
"""

import asyncio
import sys
from datetime import datetime

from tests.fakes.in_memory_timer_repository import InMemoryTimerRepository
from tests.fakes.recording_timer_message_sink import RecordingTimerMessageSink
from ushareiplay.modules.shared.ports import Clock
from ushareiplay.modules.timer.use_cases import TimerUseCases

NOW = datetime(2026, 1, 1, 12, 0, 0)

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str) -> None:
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}|{name}|{detail}")


class YieldClock(Clock):
    """可手动推进且让出事件循环的时钟，避免 _timer_loop 在同步 FakeClock 上空转。"""

    def __init__(self, current: datetime):
        self.current = current
        self.scans = 0

    def now(self) -> datetime:
        return self.current

    async def sleep(self, seconds: float) -> None:
        self.scans += 1
        await asyncio.sleep(0)

    def advance(self, seconds: float) -> None:
        from datetime import timedelta

        self.current += timedelta(seconds=seconds)


async def wait_scans(clock: YieldClock, count: int) -> None:
    for _ in range(2000):
        if clock.scans >= count:
            return
        await asyncio.sleep(0)
    raise RuntimeError(f"clock scans stuck at {clock.scans} < {count}")


def make(clock: YieldClock, repository: InMemoryTimerRepository | None = None):
    repo = repository or InMemoryTimerRepository()
    sink = RecordingTimerMessageSink()
    return TimerUseCases(repository=repo, clock=clock, sink=sink), repo, sink


async def case_r1_restart_skips_expired_repeat() -> None:
    clock = YieldClock(NOW)
    uc, repo, sink = make(clock)
    await uc.create_timer(key="k12", message="/keyword run 专注", target_time="13:00", repeat=True)
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    clock.advance(2 * 3600)  # 14:00，越过 13:00
    before = clock.scans
    await uc.start()
    await wait_scans(clock, before + 1)
    await uc.stop()
    t = uc.get_timer("k12")
    rt = await repo.get_by_key("k12")
    ok = (
        sink.messages == []
        and t is not None
        and t.next_trigger > clock.now()
        and rt is not None
        and rt.next_trigger > clock.now()
    )
    check(
        "R1_restart_skips_expired_repeat",
        ok,
        f"messages={sink.messages} mem_next={t.next_trigger if t else None} "
        f"repo_next={rt.next_trigger if rt else None} now={clock.now()}",
    )


async def case_r2_not_expired_repeat_still_fires() -> None:
    clock = YieldClock(NOW)
    uc, repo, sink = make(clock)
    await uc.create_timer(key="k13", message="/keyword run 欧美", target_time="13:00", repeat=True)
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    clock.advance(1800)  # 12:30，未过期
    before = clock.scans
    await uc.start()
    await wait_scans(clock, before + 1)
    no_fire_yet = sink.messages == []
    clock.advance(3600)  # 13:30，已到点
    await wait_scans(clock, clock.scans + 2)
    await uc.stop()
    fired = len(sink.messages) == 1 and sink.messages[0]["content"] == "/keyword run 欧美"
    t = uc.get_timer("k13")
    rt = await repo.get_by_key("k13")
    rescheduled = (
        t is not None
        and rt is not None
        and t.next_trigger > clock.now()
        and rt.next_trigger > clock.now()
    )
    check(
        "R2_not_expired_repeat_still_fires",
        no_fire_yet and fired and rescheduled,
        f"no_fire_yet={no_fire_yet} messages={sink.messages} mem_next={t.next_trigger if t else None} "
        f"repo_next={rt.next_trigger if rt else None}",
    )


async def case_r3_multi_backlog_all_skipped() -> None:
    clock = YieldClock(NOW)
    uc, repo, sink = make(clock)
    for key, target in (("a", "13:00"), ("b", "14:00"), ("c", "15:00")):
        await uc.create_timer(key=key, message=f"/keyword run {key}", target_time=target, repeat=True)
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    clock.advance(4 * 3600)  # 16:00，三个都过期
    before = clock.scans
    await uc.start()
    await wait_scans(clock, before + 1)
    await uc.stop()
    all_future = True
    for k in ("a", "b", "c"):
        if uc.get_timer(k).next_trigger <= clock.now():
            all_future = False
        if (await repo.get_by_key(k)).next_trigger <= clock.now():
            all_future = False
    check(
        "R3_multi_backlog_all_skipped",
        sink.messages == [] and all_future,
        f"messages={sink.messages} next={ {k: str(uc.get_timer(k).next_trigger) for k in ('a', 'b', 'c')} }",
    )


async def case_r4_fresh_start_reschedules_persisted_repeat() -> None:
    from datetime import timedelta

    clock = YieldClock(NOW)
    repo = InMemoryTimerRepository()
    await repo.create(
        key="persisted",
        message="/notice 晚安",
        target_time="11:00",
        repeat=True,
        enabled=True,
        next_trigger=NOW - timedelta(hours=1),
    )
    uc, _repo, sink = make(clock, repo)
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    t = uc.get_timer("persisted")
    rt = await repo.get_by_key("persisted")
    ok = (
        sink.messages == []
        and t is not None
        and t.next_trigger > clock.now()
        and rt is not None
        and rt.next_trigger > clock.now()
    )
    check(
        "R4_fresh_start_reschedules_persisted_repeat",
        ok,
        f"messages={sink.messages} mem_next={t.next_trigger if t else None} repo_next={rt.next_trigger if rt else None}",
    )


async def case_r5_pause_resume_skips_expired_repeat() -> None:
    clock = YieldClock(NOW)
    uc, repo, sink = make(clock)
    await uc.create_timer(key="pause", message="/title 晚上好", target_time="13:00", repeat=True)
    uc.pause()
    clock.advance(2 * 24 * 3600)
    await uc.resume()
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    t = uc.get_timer("pause")
    rt = await repo.get_by_key("pause")
    ok = (
        sink.messages == []
        and uc.is_paused() is False
        and t is not None
        and t.next_trigger > clock.now()
        and rt is not None
        and rt.next_trigger > clock.now()
    )
    check(
        "R5_pause_resume_skips_expired_repeat",
        ok,
        f"messages={sink.messages} mem_next={t.next_trigger if t else None} repo_next={rt.next_trigger if rt else None}",
    )


async def case_r6_restart_expired_one_shot_still_fires() -> None:
    clock = YieldClock(NOW)
    uc, repo, sink = make(clock)
    await uc.create_timer(key="alarm", message=":say 时间到", target_time="13:00", repeat=False)
    await uc.start()
    await wait_scans(clock, 1)
    await uc.stop()
    clock.advance(2 * 3600)
    before = clock.scans
    await uc.start()
    await wait_scans(clock, before + 1)
    await uc.stop()
    ok = (
        sink.messages
        == [{"content": ":say 时间到", "nickname": "Timer", "sleep_exempt": True}]
        and uc.get_timer("alarm") is None
        and await repo.get_by_key("alarm") is None
    )
    check(
        "R6_restart_expired_one_shot_still_fires",
        ok,
        f"messages={sink.messages} mem={uc.get_timer('alarm')} repo={await repo.get_by_key('alarm')}",
    )


async def case_r7_double_start_no_duplicate_loop() -> None:
    clock = YieldClock(NOW)
    uc, _repo, sink = make(clock)
    await uc.create_timer(key="once", message=":say hi", target_time="13:00", repeat=False)
    await uc.start()
    await uc.start()  # 已在运行：应直接返回
    await wait_scans(clock, 1)
    clock.advance(3600)
    await wait_scans(clock, clock.scans + 2)
    await uc.stop()
    ok = len(sink.messages) == 1 and sink.messages[0]["content"] == ":say hi"
    check("R7_double_start_no_duplicate_loop", ok, f"messages={sink.messages}")


CASES = [
    case_r1_restart_skips_expired_repeat,
    case_r2_not_expired_repeat_still_fires,
    case_r3_multi_backlog_all_skipped,
    case_r4_fresh_start_reschedules_persisted_repeat,
    case_r5_pause_resume_skips_expired_repeat,
    case_r6_restart_expired_one_shot_still_fires,
    case_r7_double_start_no_duplicate_loop,
]


async def main() -> int:
    for case in CASES:
        await case()
    failed = [n for n, ok, _ in results if not ok]
    print(f"SUMMARY|passed={len(results) - len(failed)}|failed={len(failed)}|total={len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
