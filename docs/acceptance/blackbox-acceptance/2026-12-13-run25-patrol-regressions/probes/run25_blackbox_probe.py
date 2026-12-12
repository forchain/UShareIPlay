#!/usr/bin/env python3
"""run25 黑盒验收探针（独立于开发者的回归测试）。

设计约束
--------
1. 不 import `tests.*`，不使用修复方的测试替身；所有替身都在本文件内定义。
2. 只通过生产模块的公开对象/方法观察行为：日志级别、调用次数、账本状态、
   发送给 Appium 的 capability、解析结果。
3. 每个断言打印一条 `PASS|FAIL` 证据行，退出码非 0 表示至少一条失败。

运行：
    PYTHONPATH=$PWD/src /path/to/.venv/bin/python \
      docs/acceptance/blackbox-acceptance/2026-12-13-run25-patrol-regressions/probes/run25_blackbox_probe.py
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import tempfile
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ushareiplay.adapters.outbound.appium.soul.online_list_source import (
    SoulOnlineListSource,
)
from ushareiplay.adapters.outbound.appium.soul.seat_panel_driver import (
    BLOCKING_OVERLAY_CLOSE_KEYS,
    SeatPanelDriver,
)
from ushareiplay.adapters.outbound.system.config_loader import ConfigLoader
from ushareiplay.bootstrap import container as container_module
from ushareiplay.modules.command.domain import CommandCatalogue
from ushareiplay.modules.room.ports import MemberRow
from ushareiplay.modules.room.use_cases import OnlineDrawer
from ushareiplay.modules.seat.domain import (
    DeskSnapshot,
    Reading,
    is_seat_number_label,
    parse_focus_count_text,
)
from ushareiplay.modules.seat.ledger import SeatRescanCooldownPolicy
from ushareiplay.modules.seat.use_cases import SeatObservationService
from ushareiplay.modules.shared.config import ConfigView
from ushareiplay.adapters.outbound.appium.qq_music.playlist_info import (
    get_playlist_text_and_first_song,
)


# ---------------------------------------------------------------------------
# 证据记录
# ---------------------------------------------------------------------------


@dataclass
class Check:
    ac: str
    name: str
    passed: bool
    evidence: str


CHECKS: list[Check] = []


def check(ac: str, name: str, passed: bool, evidence: str) -> None:
    CHECKS.append(Check(ac, name, bool(passed), evidence))
    print(f"{'PASS' if passed else 'FAIL'}|{ac}|{name}|{evidence}")


class Recorder:
    """按级别记录日志的替身 logger；用于观察外部可见的日志级别。"""

    def __init__(self, name: str = "probe"):
        self.name = name
        self.records: list[tuple[str, str]] = []
        self._logger = logging.getLogger(f"probe.{name}")
        self._logger.handlers = [logging.NullHandler()]
        self._logger.propagate = False

    def _record(self, level: str, msg, *args):
        text = str(msg)
        if args:
            try:
                text = text % args
            except Exception:
                text = f"{text} {args}"
        self.records.append((level, text))
        self._logger.log(getattr(logging, level.upper()), text)

    def debug(self, msg, *args):
        self._record("debug", msg, *args)

    def info(self, msg, *args):
        self._record("info", msg, *args)

    def warning(self, msg, *args):
        self._record("warning", msg, *args)

    def error(self, msg, *args):
        self._record("error", msg, *args)

    def critical(self, msg, *args):
        self._record("critical", msg, *args)

    def at(self, level: str) -> list[str]:
        return [m for lvl, m in self.records if lvl == level]

    def count(self, level: str, needle: str) -> int:
        return sum(1 for m in self.at(level) if needle in m)


# ---------------------------------------------------------------------------
# P1：座位重扫
# ---------------------------------------------------------------------------


def reading(occupied: bool, is_empty: bool, label: str) -> Reading:
    return Reading(
        occupied=occupied,
        is_empty=is_empty,
        label=label,
        has_state=occupied,
        has_default=is_empty,
        has_rank=False,
        avatar_images=2 if occupied else (1 if is_empty else 0),
    )


def full_layout_desks() -> list[DeskSnapshot]:
    """6 张桌位、12 个座位，带 1~12 的编号锚点；1/3 号占座且身份未知。"""
    desks = []
    for idx in range(6):
        left_no = idx * 2 + 1
        right_no = idx * 2 + 2
        left_occ = left_no in (1, 3)
        right_occ = False
        desks.append(
            DeskSnapshot(
                desk_id=f"desk-{idx}",
                bounds={"x": 40, "y": 100 + idx * 100, "width": 300, "height": 200},
                displayed=True,
                left=reading(left_occ, not left_occ, str(left_no)),
                right=reading(right_occ, not right_occ, str(right_no)),
                left_has_seat=True,
                right_has_seat=True,
                interactable=True,
            )
        )
    return desks


class FakeSeatPanel:
    def __init__(self, *, desks=None, expand_ok=True):
        self.desks = desks or []
        self.expand_ok = expand_ok
        self.expand_calls = 0
        self.collapse_calls = 0
        self.focus_count = 2
        self.is_handler_ready = True
        self.holds_session = True
        self.busy_elsewhere = False
        self.can_probe_ui = True

    @asynccontextmanager
    async def session(self, reason="", *, skip_if_busy=False):
        yield

    async def expand_and_find_desk_snapshots(self):
        self.expand_calls += 1
        return list(self.desks) if self.expand_ok else None

    def find_on_screen_desks(self):
        return list(self.desks)

    def scroll_to_row(self, desk_index, seat_desks=None, duration=100):
        return True

    async def collapse(self):
        self.collapse_calls += 1
        return True

    def read_focus_count(self):
        return self.focus_count


async def probe_p1a_local_degradation() -> None:
    logger = Recorder("p1a")
    panel = FakeSeatPanel(desks=full_layout_desks(), expand_ok=True)
    service = SeatObservationService(panel=panel, logger=logger)

    probed: list[int] = []

    async def _probe(desk, side, seat_number):
        probed.append(seat_number)
        if seat_number == 1:
            raise RuntimeError("stale element: cached node no longer attached")
        return "Bob" if seat_number == 3 else None

    service.inspect_occupant = _probe
    result = await service.expand_rescan_and_collapse(2)

    tracebacks = logger.count("error", "Error during expand_rescan_and_collapse")
    check(
        "AC-P1A",
        "single seat probe failure is isolated",
        result is True
        and service.ledger.gate_state.last_rescan_ok is True
        and probed[:2] == [1, 3]
        and service.ledger.slots[3].username == "Bob"
        and service.ledger.slots[1].occupied is True
        and service.ledger.slots[1].username is None
        and tracebacks == 0,
        f"result={result}, last_rescan_ok={service.ledger.gate_state.last_rescan_ok}, "
        f"probed={probed}, seat3={service.ledger.slots[3].username!r}, "
        f"seat1(occupied,username)=({service.ledger.slots[1].occupied},{service.ledger.slots[1].username!r}), "
        f"rescan_traceback_E={tracebacks}",
    )


async def probe_p1a2_panel_failure_not_swallowed() -> None:
    logger = Recorder("p1a2")
    panel = FakeSeatPanel(desks=[], expand_ok=False)
    service = SeatObservationService(panel=panel, logger=logger)

    result = await service.expand_rescan_and_collapse(2)

    failures = logger.count("warning", "Failed to expand seats for full rescan")
    check(
        "AC-P1A2",
        "panel-level failure still reports failure",
        result is False
        and service.ledger.gate_state.last_rescan_ok is False
        and failures >= 1,
        f"result={result}, last_rescan_ok={service.ledger.gate_state.last_rescan_ok}, "
        f"panel_failure_W={failures}",
    )


class FakeClock:
    def __init__(self, start: float = 1000.0):
        self.current = start

    def __call__(self):
        return self.current

    def advance(self, seconds: float):
        self.current += seconds


class AlwaysFailPanel(FakeSeatPanel):
    def __init__(self):
        super().__init__(desks=[], expand_ok=False)
        self.focus_count = 5


async def probe_p1c_circuit_breaker() -> None:
    clock = FakeClock()
    logger = Recorder("p1c")
    panel = AlwaysFailPanel()
    service = SeatObservationService(
        panel=panel,
        logger=logger,
        cooldown_policy=SeatRescanCooldownPolicy(time_fn=clock),
    )

    TICKS = 960  # 90s * 960 = 24h
    for _ in range(TICKS):
        await service.on_focus_count(None, 5)
        clock.advance(90.0)

    attempts_after_24h = panel.expand_calls
    exhausted = service.ledger.focus_rescan_exhausted(5)
    w_count = logger.count("warning", "Failed to expand seats for full rescan")
    e_count = len(logger.at("error"))

    check(
        "AC-P1C1",
        "same focus count rescan is capped at 3 per 24h",
        attempts_after_24h == 3 and exhausted is True and e_count == 0 and w_count <= 24,
        f"ticks={TICKS}, rescan_attempts={attempts_after_24h}, "
        f"focus_rescan_failures={service.ledger.gate_state.focus_rescan_failures}, "
        f"exhausted(5)={exhausted}, W={w_count}, E={e_count}",
    )

    panel.focus_count = 6
    await service.on_focus_count(5, 6)
    reopened = panel.expand_calls
    check(
        "AC-P1C2",
        "focus count change reopens the circuit",
        reopened == attempts_after_24h + 1 and service.ledger.gate_state.focus_rescan_target == 6,
        f"attempts_before={attempts_after_24h}, after_focus_change={reopened}, "
        f"target={service.ledger.gate_state.focus_rescan_target}",
    )

    for _ in range(20):
        await service.on_focus_count(6, 6)
        clock.advance(90.0)
    check(
        "AC-P1C3",
        "new focus count also gets only 3 attempts",
        panel.expand_calls == attempts_after_24h + 3,
        f"total_attempts={panel.expand_calls}, expected={attempts_after_24h + 3}",
    )


def probe_p1c_before_control() -> None:
    """按修复报告描述复刻旧算法（rollback + 无熔断 + 90s tick）的对照计数。

    这是【推断】对照，不是从旧提交实际运行出来的；它只验证同口径下的
    “旧算法会每 tick 重扫”这一算术结论。
    """
    attempts = 0
    reconciled = None
    last_rescan_time = 0.0
    last_ok = False
    now = 1000.0
    for _ in range(960):
        if 5 != reconciled:
            reconciled = 5
            cooldown = 3.0 if last_ok else 30.0
            if now - last_rescan_time >= cooldown:
                last_rescan_time = now
                attempts += 1
                last_ok = False
                reconciled = None  # 旧实现：失败即 rollback
        now += 90.0
    check(
        "AC-P1C0",
        "pre-fix control reconstruction: 960 attempts/24h",
        attempts == 960,
        f"reconstructed_old_algorithm_attempts={attempts} (90s tick x 960)",
    )


def probe_p1_backoff_curve() -> None:
    clock = FakeClock()
    policy = SeatRescanCooldownPolicy(time_fn=clock)
    observed = [policy.failed_rescan_backoff(streak) for streak in range(1, 8)]
    check(
        "AC-P1C4",
        "failed rescan backoff is exponential and capped",
        observed == [30.0, 60.0, 120.0, 240.0, 480.0, 900.0, 900.0],
        f"backoff_seconds={observed}",
    )


class RawDesk:
    def __init__(self, sides, y):
        self.bounds = {"x": 40, "y": y, "width": 300, "height": 200}
        self.sides = sides

    def is_displayed(self):
        return True


class FakePanelReader:
    def __init__(self):
        self.handler = None
        self.holds_session = True
        self.busy_elsewhere = False
        self.can_probe_ui = True

    def _desk_bounds(self, desk):
        return desk.bounds

    def read(self, desk, side, seat_number=None):
        return desk.sides[side]

    def find_child_element(self, desk, element_key):
        return None

    @asynccontextmanager
    async def session(self, reason="", *, skip_if_busy=False):
        yield


class ClickNode:
    def __init__(self, text="", displayed=True, on_click=None):
        self.text = text
        self.displayed = bool(displayed)
        self.clicked = False
        self._on_click = on_click

    def is_displayed(self):
        return self.displayed

    def click(self):
        self.clicked = True
        if self._on_click is not None:
            self._on_click()


class OverlayFinder:
    def __init__(self, desks, overlay_displayed=True):
        self.desks = desks
        self.overlay_open = True
        self.overlay_displayed = overlay_displayed
        self.button = ClickNode("展开")
        self.overlay = ClickNode(
            "", displayed=overlay_displayed, on_click=self._close_overlay
        )
        self.overlay_seen_keys: list[str] = []

    def _close_overlay(self):
        self.overlay_open = False

    def try_find_element(self, element_key, log=False, clickable=False):
        if element_key in BLOCKING_OVERLAY_CLOSE_KEYS and self.overlay_open:
            self.overlay_seen_keys.append(element_key)
            return self.overlay
        if element_key == "expand_seats":
            return None if self.overlay_open else self.button
        return None

    def find_elements(self, element_key):
        return list(self.desks)


class FakeKeyActions:
    def __init__(self):
        self.press_back_calls = 0

    def press_back(self):
        self.press_back_calls += 1


async def probe_p1b_overlay_dismiss() -> None:
    sides = {
        "left": reading(False, True, str(1)),
        "right": reading(False, True, str(2)),
    }
    desks = [RawDesk({"left": sides["left"], "right": sides["right"]}, 100 + i * 100) for i in range(6)]
    finder = OverlayFinder(desks)
    key_actions = FakeKeyActions()
    logger = Recorder("p1b")
    handler = SimpleNamespace(
        logger=logger, element_finder=finder, key_actions=key_actions
    )
    driver = SeatPanelDriver(handler, panel_reader=FakePanelReader())

    result = await driver.expand_and_find_desks()

    check(
        "AC-P1B1",
        "blocking overlay is dismissed, never press back",
        result is not None
        and len(result) == 6
        and finder.overlay.clicked is True
        and finder.button.clicked is True
        and key_actions.press_back_calls == 0,
        f"desks={len(result) if result else None}, overlay_key={finder.overlay_seen_keys[:1]}, "
        f"overlay_clicked={finder.overlay.clicked}, expand_clicked={finder.button.clicked}, "
        f"press_back_calls={key_actions.press_back_calls}",
    )
    check(
        "AC-P1B2",
        "overlay dismissal logs exactly one behavior-triggered INFO",
        logger.count("info", "点击 room_info_close 关闭遮挡层后重试") == 1
        and logger.count("warning", "遮挡") == 0,
        f"INFO={logger.count('info', '点击 room_info_close 关闭遮挡层后重试')}, "
        f"W={logger.count('warning', '遮挡')}",
    )


async def probe_p1b_non_displayed_overlay() -> None:
    sides = {"left": reading(False, True, "1"), "right": reading(False, True, "2")}
    desks = [RawDesk({"left": sides["left"], "right": sides["right"]}, 100 + i * 100) for i in range(6)]
    finder = OverlayFinder(desks, overlay_displayed=False)
    key_actions = FakeKeyActions()
    handler = SimpleNamespace(
        logger=Recorder("p1b2"),
        element_finder=finder,
        key_actions=key_actions,
    )
    driver = SeatPanelDriver(handler, panel_reader=FakePanelReader())

    result = await driver.expand_and_find_desks()

    check(
        "AC-P1B3",
        "invisible close key is not clicked",
        result is None and finder.overlay.clicked is False and key_actions.press_back_calls == 0,
        f"result={result}, overlay_clicked={finder.overlay.clicked}, "
        f"press_back_calls={key_actions.press_back_calls}",
    )


# ---------------------------------------------------------------------------
# P2：Appium adbExecTimeout
# ---------------------------------------------------------------------------


def probe_p2_capability() -> None:
    repo = Path(__file__).resolve().parents[5]
    config = ConfigView(ConfigLoader.load_config(str(repo / "config.yaml")))
    controller = container_module.AppContainer.__new__(container_module.AppContainer)
    controller.config = config
    controller.logger = None
    controller._network_bridge = None
    captured = {}

    class FakeDriver:
        def update_settings(self, settings):
            captured.setdefault("settings", []).append(settings)

    def fake_remote(command_executor, options=None):
        captured["caps"] = options.to_capabilities()
        captured["url"] = command_executor
        return FakeDriver()

    env = {k: v for k, v in os.environ.items() if k not in ("APPIUM_HOST", "APPIUM_PORT")}
    with patch.dict(os.environ, env, clear=True), patch.object(
        container_module, "ensure_appium_endpoint", return_value=("127.0.0.1", 4723, None)
    ), patch.object(container_module.webdriver, "Remote", fake_remote):
        controller._init_driver()

    value = captured["caps"].get("appium:adbExecTimeout")
    check(
        "AC-P2A",
        "session capability carries appium:adbExecTimeout=60000",
        value == 60000,
        f"appium:adbExecTimeout={value!r}, executor={captured.get('url')}",
    )


# ---------------------------------------------------------------------------
# P3：在线人数 mismatch 日志级别
# ---------------------------------------------------------------------------


class FakeOnlineDriver:
    def __init__(self, members, online_count):
        self.members = [MemberRow(name) for name in members]
        self.online_count = online_count
        self.is_open_flag = False
        self.open_calls = 0
        self.close_calls = 0

    async def switch_to_app(self):
        return True

    async def is_open(self):
        return self.is_open_flag

    async def open(self, *, error_message):
        self.open_calls += 1
        self.is_open_flag = True
        return {}

    async def close(self):
        self.close_calls += 1
        self.is_open_flag = False
        return True

    async def wait_for_settle(self, *, timeout=10):
        return True

    async def scroll_container(self, *, duration_ms=300):
        return False

    async def find_member_row(self, visible_username):
        for row in self.members:
            if row.visible_name == visible_username:
                return row
        return None

    async def read_online_count(self):
        return self.online_count

    async def visible_member_rows(self):
        return list(self.members)

    async def is_at_end(self):
        return True


class FakeUsers:
    def __init__(self):
        self.created: list[str] = []
        self.levels: list[tuple[str, int]] = []

    async def get_or_create(self, visible_name):
        self.created.append(visible_name)

    async def update_level_if_lower(self, visible_name, level):
        self.levels.append((visible_name, level))


class FakePresence:
    def __init__(self):
        self.updates: list[list[str]] = []

    def update_online_users(self, users):
        self.updates.append(sorted(users))


class FakeRoomState:
    def __init__(self, user_count):
        self.user_count = user_count


async def probe_p3_log_level_and_behavior() -> None:
    logger = Recorder("p3")
    driver = FakeOnlineDriver(["小明", "小红"], online_count=3)
    users = FakeUsers()
    presence = FakePresence()

    @asynccontextmanager
    async def ui_session(reason=""):
        yield

    scraper = SoulOnlineListSource(
        drawer=OnlineDrawer(drawer=driver, ui_session=ui_session),
        users=users,
        presence=presence,
        room_state=FakeRoomState(3),
        ui_session=ui_session,
        logger=logger,
    )

    result = await scraper.refresh_online_users()

    mismatch_w = logger.count("warning", "count mismatch")
    mismatch_d = logger.count("debug", "count mismatch")
    still_d = logger.count("debug", "still mismatched after retry")
    still_w = logger.count("warning", "still mismatched after retry")
    check(
        "AC-P3A",
        "count mismatch is DEBUG only",
        result is True and mismatch_w == 0 and still_w == 0 and mismatch_d >= 1 and still_d >= 1,
        f"result={result}, mismatch[W]={mismatch_w}, mismatch[D]={mismatch_d}, "
        f"still_mismatch[W]={still_w}, still_mismatch[D]={still_d}",
    )
    check(
        "AC-P3B",
        "retry once and best-effort presence update unchanged",
        driver.open_calls == 2 and presence.updates == [["小明", "小红"]],
        f"drawer_open_calls={driver.open_calls}, presence_updates={presence.updates}",
    )


# ---------------------------------------------------------------------------
# 冒烟探针
# ---------------------------------------------------------------------------


def probe_smoke_seat_numbers() -> None:
    good = [n for n in range(1, 13) if is_seat_number_label(str(n))]
    bad = [n for n in (0, 13, 99) if is_seat_number_label(str(n))]
    check(
        "AC-SMOKE1",
        "seat numbers 1..12 parse; out-of-range rejected",
        good == list(range(1, 13)) and bad == [],
        f"accepted={good}, rejected={bad}, focus('5人专注中')={parse_focus_count_text('5人专注中')}",
    )


def probe_smoke_commands() -> None:
    repo = Path(__file__).resolve().parents[5]
    config = ConfigLoader.load_config(str(repo / "config.yaml"))
    catalogue = CommandCatalogue.from_config(ConfigView(config))
    play = catalogue.resolve(":play 周杰伦 晴天")
    seat = catalogue.resolve(":seat 3")
    enter = catalogue.resolve(":enter")
    exit_cmd = catalogue.resolve(":exit")
    unknown = catalogue.resolve(":no-such-command")
    check(
        "AC-SMOKE2",
        "chat command parsing works for play/seat/enter/exit",
        play is not None
        and play.definition.prefix == "play"
        and play.parameters == ("周杰伦", "晴天")
        and seat is not None
        and seat.definition.prefix == "seat"
        and seat.parameters == ("3",)
        and enter is not None
        and enter.definition.prefix == "enter"
        and exit_cmd is not None
        and exit_cmd.definition.prefix == "exit"
        and unknown is None,
        f"play={play.definition.prefix if play else None}/{play.parameters if play else None}, "
        f"seat={seat.definition.prefix if seat else None}/{seat.parameters if seat else None}, "
        f"enter={enter.definition.prefix if enter else None}, "
        f"exit={exit_cmd.definition.prefix if exit_cmd else None}, unknown={unknown}",
    )


def probe_smoke_playlist() -> None:
    text, first, error = get_playlist_text_and_first_song(
        {"playlist": "周杰伦 - 晴天\n林俊杰 - 江南"}
    )
    empty_text, empty_first, empty_error = get_playlist_text_and_first_song(
        {"playlist": ""}
    )
    check(
        "AC-SMOKE3",
        "playlist text and first song read correctly",
        text == "周杰伦 - 晴天\n林俊杰 - 江南"
        and first == "周杰伦 - 晴天"
        and error is None
        and empty_text is None
        and empty_first is None
        and empty_error == "Playlist content is empty",
        f"first={first!r}, error={error!r}, empty_error={empty_error!r}",
    )


def probe_smoke_config_override() -> None:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "config.yaml"
        local = Path(td) / "config.local.yaml"
        base.write_text(
            "device:\n  name: base\nsoul:\n  room_owner: BaseOwner\n  elements:\n    x: id/base\n",
            encoding="utf-8",
        )
        local.write_text("device:\n  name: local\n", encoding="utf-8")
        merged = ConfigLoader.load_config(str(base))
        check(
            "AC-SMOKE4A",
            "config.local.yaml overrides non-element values",
            merged["device"]["name"] == "local"
            and merged["soul"]["room_owner"] == "BaseOwner"
            and merged["soul"]["elements"]["x"] == "id/base",
            f"device.name={merged['device']['name']!r}, room_owner={merged['soul']['room_owner']!r}, "
            f"element={merged['soul']['elements']['x']!r}",
        )

        local.write_text(
            "soul:\n  elements:\n    x: id/local\n", encoding="utf-8"
        )
        records = []

        class Handler(logging.Handler):
            def emit(self, record):
                records.append(record.getMessage())

        target_logger = logging.getLogger(
            "ushareiplay.adapters.outbound.system.config_loader"
        )
        handler = Handler()
        old_level = target_logger.level
        target_logger.addHandler(handler)
        target_logger.setLevel(logging.WARNING)
        try:
            merged2 = ConfigLoader.load_config(str(base))
        finally:
            target_logger.removeHandler(handler)
            target_logger.setLevel(old_level)

        check(
            "AC-SMOKE4B",
            "element override applies and emits WARNING",
            merged2["soul"]["elements"]["x"] == "id/local"
            and any("config.local.yaml" in m and "elements" in m for m in records),
            f"element={merged2['soul']['elements'].get('x')!r}, warnings={records}",
        )


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


async def main() -> int:
    print(f"probe_worktree={Path.cwd()}")
    await probe_p1a_local_degradation()
    await probe_p1a2_panel_failure_not_swallowed()
    probe_p1c_before_control()
    await probe_p1c_circuit_breaker()
    probe_p1_backoff_curve()
    await probe_p1b_overlay_dismiss()
    await probe_p1b_non_displayed_overlay()
    probe_p2_capability()
    await probe_p3_log_level_and_behavior()
    probe_smoke_seat_numbers()
    probe_smoke_commands()
    probe_smoke_playlist()
    probe_smoke_config_override()

    failed = [c for c in CHECKS if not c.passed]
    print("---")
    print(
        json.dumps(
            {
                "total": len(CHECKS),
                "passed": len(CHECKS) - len(failed),
                "failed": len(failed),
                "failed_ids": [f"{c.ac}/{c.name}" for c in failed],
            },
            ensure_ascii=False,
        )
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
