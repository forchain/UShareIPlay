"""run69 黑盒验收差分探针（baseline 5333e03 vs candidate 0faa49d）。

只通过公开入口驱动：
  - SeatPanelDriver.snapshot_desks / expand_and_find_desk_snapshots
  - SeatService.accompany_user
  - QQMusicUIDriver.start_playback(PlaybackRequest(mode=RADIO, channel="radar"))

替身 DOM 按 run69 巡检的现场形态建模（非真机）：
  - 座位桌位节点是 RecyclerView 子节点，重绘时读 location 抛
    StaleElementReferenceException；连续重绘 / 持久重绘两种时序。
  - 雷达页：wait_for_any_element 按传入 timeout 推进虚拟时钟，页面在
    ready_at 秒才渲染出 radar_song / radar_singer；page_source 为 QQ 音乐雷达页
    形态的 XML 片段（package / 刷歌 / bottom_action_btn_comment_btn / 文案）。
"""

import asyncio
import inspect
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from selenium.common.exceptions import StaleElementReferenceException

import ushareiplay.adapters.outbound.appium.soul.seat_panel_driver as spd
import ushareiplay.adapters.outbound.appium.qq_music.qq_music_ui_driver as qqd
from ushareiplay.adapters.outbound.appium.soul.seat_panel_driver import SeatPanelDriver
from ushareiplay.adapters.outbound.appium.qq_music.qq_music_ui_driver import QQMusicUIDriver
from ushareiplay.modules.playback.domain import PlaybackMode, PlaybackRequest
from ushareiplay.modules.seat.use_cases import SeatService

RESULTS = []


def record(status, case, detail):
    RESULTS.append((status, case, detail))
    print(f"{status}|{case}|{detail}", flush=True)


class RecLogger:
    def __init__(self):
        self.debugs, self.infos, self.warnings, self.errors = [], [], [], []

    def debug(self, m):
        self.debugs.append(str(m))

    def info(self, m):
        self.infos.append(str(m))

    def warning(self, m):
        self.warnings.append(str(m))

    def error(self, m):
        self.errors.append(str(m))


# --------------------------------------------------------------------------- #
# 一、座位 P1：stale userRoot 重绘退避
# --------------------------------------------------------------------------- #
class StaleDesk:
    """读几何即撞重绘的桌位节点（无 bounds 快路径；location 直接抛 stale）。"""

    def __init__(self):
        self.size = {"width": 309, "height": 207}

    @property
    def location(self):
        raise StaleElementReferenceException(
            "Cached elements 'By.id: cn.soulapp.android:id/userRoot' do not exist in DOM anymore"
        )


class GoodDesk:
    def __init__(self, i):
        self.location = {"x": 30 + (i % 2) * 360, "y": 380 + (i // 2) * 220}
        self.size = {"width": 309, "height": 207}


class PanelButton:
    def __init__(self, text="展开"):
        self.text = text
        self.clicks = 0

    def click(self):
        self.clicks += 1
        self.text = "收起" if self.text == "展开" else "展开"


class SeatFinder:
    def __init__(self, button, rounds):
        self.button = button
        self.rounds = list(rounds)
        self.find_calls = 0

    def try_find_element(self, key, log=False):
        return self.button if key == "expand_seats" else None

    def find_elements(self, key):
        self.find_calls += 1
        if self.rounds:
            return self.rounds.pop(0)
        return [GoodDesk(i) for i in range(6)]


def seat_handler(rounds):
    logger = RecLogger()
    button = PanelButton("展开")
    finder = SeatFinder(button, rounds)
    return SimpleNamespace(logger=logger, element_finder=finder, button=button, finder=finder)


def good_desks():
    return [GoodDesk(i) for i in range(6)]


def stale_desks(n=6):
    return [StaleDesk() for _ in range(n)]


def run_seat_probes():
    # 1) 连续两次 stale 后第三次恢复：候选应退避 2 次后成功；基线第二次直接抛
    sleeps = []
    handler = seat_handler(rounds=[[StaleDesk()], good_desks()])
    driver = SeatPanelDriver(handler)
    patches = [
        patch.object(spd.asyncio, "sleep", new=_async_noop()),
    ]
    if hasattr(spd, "time"):
        patches.append(patch.object(spd.time, "sleep", side_effect=lambda s: sleeps.append(s)))
    try:
        for p in patches:
            p.start()
        try:
            snaps = driver.snapshot_desks([StaleDesk()])
            outcome = f"returned {len(snaps)} snapshots, sleeps={sleeps}, find_calls={handler.finder.find_calls}"
            status = "PASS(candidate-recovered)" if len(snaps) == 6 and sleeps == [0.5, 0.5] else "RETURNED"
        except StaleElementReferenceException as exc:
            outcome = f"raised StaleElementReferenceException: {str(exc)[:70]}, sleeps={sleeps}, find_calls={handler.finder.find_calls}"
            status = "RAISED(baseline)"
    finally:
        for p in patches:
            p.stop()
    record(status, "SEAT-STALE-TWICE-RECOVER", outcome)

    # 2) 持久 stale：基线抛异常；候选返回 [] + 可读失败原因（不抛）
    sleeps = []
    handler = seat_handler(rounds=[])
    handler.finder.rounds = []
    handler.finder.find_elements = lambda _key: stale_desks()
    driver = SeatPanelDriver(handler)
    patches = [patch.object(spd.asyncio, "sleep", new=_async_noop())]
    if hasattr(spd, "time"):
        patches.append(patch.object(spd.time, "sleep", side_effect=lambda s: sleeps.append(s)))
    try:
        for p in patches:
            p.start()
        try:
            snaps = driver.snapshot_desks(stale_desks())
            reason = getattr(driver, "last_failure_reason", "<no attr>")
            outcome = f"returned {snaps!r}, last_failure_reason={reason!r}, sleeps={sleeps}"
            status = "PASS(candidate-readable-failure)" if snaps == [] and reason else "RETURNED"
        except StaleElementReferenceException as exc:
            outcome = f"raised StaleElementReferenceException: {str(exc)[:70]}, sleeps={sleeps}"
            status = "RAISED(baseline)"
    finally:
        for p in patches:
            p.stop()
    record(status, "SEAT-PERSISTENT-STALE", outcome)

    # 3) expand_and_find_desk_snapshots：整批持续重绘后重新展开重扫成功
    sleeps = []
    handler = seat_handler(rounds=[stale_desks(), stale_desks(), stale_desks()])
    driver = SeatPanelDriver(handler)
    patches = [patch.object(spd.asyncio, "sleep", new=_async_noop())]
    if hasattr(spd, "time"):
        patches.append(patch.object(spd.time, "sleep", side_effect=lambda s: sleeps.append(s)))
    try:
        for p in patches:
            p.start()
        try:
            snaps = asyncio.run(driver.expand_and_find_desk_snapshots())
            outcome = (
                f"returned {len(snaps) if snaps is not None else None} snapshots, "
                f"find_calls={handler.finder.find_calls}, expand_clicks={handler.button.clicks}, "
                f"sleeps={sleeps}, warnings={handler.logger.warnings}"
            )
            status = "PASS(candidate-rescanned)" if snaps and len(snaps) == 6 else "RETURNED"
        except StaleElementReferenceException as exc:
            outcome = f"raised StaleElementReferenceException: {str(exc)[:70]}, find_calls={handler.finder.find_calls}, sleeps={sleeps}"
            status = "RAISED(baseline)"
    finally:
        for p in patches:
            p.stop()
    record(status, "SEAT-EXPAND-RESCAN-RECOVER", outcome)

    # 4) accompany_user 端到端：一次重绘后仍完成扫描（无 Traceback E）
    handler = seat_handler(rounds=[stale_desks(), stale_desks(), stale_desks()])
    service = _seat_service(handler)
    try:
        with _fast_sleep(spd):
            result = asyncio.run(service.accompany_user("Bob", sender_username="Bob"))
        has_tb = any("Traceback" in m for m in handler.logger.errors)
        outcome = f"result={result}, error_has_traceback={has_tb}, errors={handler.logger.errors}, find_calls={handler.finder.find_calls}"
        status = "PASS(candidate-completed)" if "error" in result and result["error"] == "User Bob not found on any seat" and not has_tb else "OTHER"
    except Exception as exc:
        has_tb = any("Traceback" in m for m in handler.logger.errors)
        outcome = f"raised {type(exc).__name__}: {str(exc)[:80]}, error_has_traceback={has_tb}, errors={[m[:90] for m in handler.logger.errors]}"
        status = "RAISED(baseline)"
    record(status, "ACCOMPANY-REDRAW-RECOVER", outcome)

    # 5) accompany_user 端到端：持续重绘 → 可读扫描失败、无 Traceback E + WARNING
    handler = seat_handler(rounds=[])
    handler.finder.find_elements = lambda _key: stale_desks()
    service = _seat_service(handler)
    try:
        with _fast_sleep(spd):
            result = asyncio.run(service.accompany_user("Bob", sender_username="Bob"))
        has_tb = any("Traceback" in m for m in handler.logger.errors)
        outcome = (
            f"result={result}, error_has_traceback={has_tb}, warnings={handler.logger.warnings}, "
            f"errors={[m[:90] for m in handler.logger.errors]}"
        )
        status = "PASS(candidate-readable)" if result.get("error") and not has_tb and handler.logger.warnings else "OTHER"
    except Exception as exc:
        has_tb = any("Traceback" in m for m in handler.logger.errors)
        outcome = f"raised {type(exc).__name__}: {str(exc)[:80]}, error_has_traceback={has_tb}"
        status = "RAISED(baseline)"
    record(status, "ACCOMPANY-PERSISTENT-STALE", outcome)


class _SameIdentity:
    async def is_same_identity(self, first, second):
        return True


def _seat_service(handler):
    return SeatService(
        panel=SeatPanelDriver(handler),
        invite_driver=SimpleNamespace(),
        reservations=SimpleNamespace(),
        users=_SameIdentity(),
        logger=handler.logger,
    )


def _async_noop():
    async def _sleep(_s):
        return None

    return _sleep


class _fast_sleep:
    def __init__(self, mod):
        self.mod = mod
        self.ps = []

    def __enter__(self):
        self.ps.append(patch.object(self.mod.asyncio, "sleep", new=_async_noop()))
        if hasattr(self.mod, "time"):
            self.ps.append(patch.object(self.mod.time, "sleep", lambda _s: None))
        for p in self.ps:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self.ps:
            p.stop()
        return False


# --------------------------------------------------------------------------- #
# 二、雷达 P2：超时预算 + 现场取证
# --------------------------------------------------------------------------- #
class QqEl:
    def __init__(self, key, text=""):
        self.key = key
        self.text = text
        self.clicks = 0

    def click(self):
        self.clicks += 1


class RadarFinder:
    """虚拟时钟：wait_for_any_element / wait_for_element_clickable 按 timeout 推进。"""

    def __init__(self, elements, ready_at, actions):
        self.elements = elements
        self.ready_at = dict(ready_at)
        self.now = 0.0
        self.actions = actions

    def _wait(self, keys, timeout):
        budget = 10 if timeout is None else timeout
        deadline = self.now + budget
        ready = sorted((self.ready_at.get(k, 0.0), k) for k in keys if k in self.elements)
        if ready and ready[0][0] <= deadline:
            self.now = max(self.now, ready[0][0])
            return ready[0][1], self.elements[ready[0][1]]
        self.now = deadline
        return "not_found", None

    def wait_for_any_element(self, keys, timeout=None, quiet=False):
        self.actions.append(f"wait_any:{'/'.join(keys)}:timeout={timeout}")
        return self._wait(list(keys), timeout)

    def wait_for_element_clickable(self, key, timeout=None):
        self.actions.append(f"wait_clickable:{key}:timeout={timeout}")
        return self._wait([key], timeout)[1]

    def try_find_element(self, key, log=True):
        self.actions.append(f"try_find:{key}")
        return self.elements.get(key)


class CountingDriver:
    def __init__(self, page_source):
        self._page_source = page_source
        self.reads = 0

    @property
    def page_source(self):
        self.reads += 1
        return self._page_source


class FakeObs:
    def __init__(self, run_dir):
        self._run_dir = Path(run_dir)
        self.events = []

    def paths(self):
        return SimpleNamespace(run_dir=self._run_dir)

    def emit(self, event, **payload):
        self.events.append((event, payload))


RADAR_XML = (
    '<hierarchy package="com.tencent.qqmusic"><node package="com.tencent.qqmusic" '
    'text="刷歌" content-desc="刷歌"/><node text="推荐"/><node text="雷达"/>'
    '<node resource-id="com.tencent.qqmusic:id/bottom_action_btn_comment_btn"/>'
    "</hierarchy>"
)


def qq_handler(ready_at, page_source="__xml__", actions=None):
    actions = actions if actions is not None else []
    elements = {
        "radar_nav": QqEl("radar_nav", "雷达"),
        "radar_song": QqEl("radar_song", "正在播出"),
        "radar_singer": QqEl("radar_singer", "歌手甲"),
    }
    logger = RecLogger()
    handler = SimpleNamespace(
        logger=logger,
        driver=CountingDriver(RADAR_XML if page_source == "__xml__" else page_source),
        key_actions=SimpleNamespace(switch_to_app=lambda: True),
        element_finder=RadarFinder(elements, ready_at, actions),
        navigate_to_home=lambda: True,
        get_playlist_info=lambda: {"playlist": "正在播出 - 歌手甲"},
        actions=actions,
    )
    return handler


def make_qq_driver(handler, obs):
    params = inspect.signature(QQMusicUIDriver.__init__).parameters
    if "observability" in params:
        return QQMusicUIDriver(handler, observability=obs), True
    return QQMusicUIDriver(handler), False


def run_radar_probes():
    # 1) 雷达页始终不渲染：超时预算 + page_source 现场取证
    with tempfile.TemporaryDirectory() as td:
        handler = qq_handler(ready_at={"radar_song": 999.0, "radar_singer": 999.0})
        obs = FakeObs(td)
        driver, has_obs_param = make_qq_driver(handler, obs)
        out = driver.start_playback(PlaybackRequest(mode=PlaybackMode.RADIO, channel="radar"))
        artifact = Path(td) / "radar_timeout_page_source.xml"
        warn = next((w for w in handler.logger.warnings if "Radar page did not become ready" in w), "")
        detail = {
            "ok": out.ok,
            "error": out.error,
            "timeout_used": qqd.RADAR_PAGE_READY_TIMEOUT,
            "finder_now": handler.element_finder.now,
            "wait_calls": [a for a in handler.actions if a.startswith("wait_")],
            "page_source_reads": handler.driver.reads,
            "artifact_exists": artifact.exists(),
            "artifact_matches": artifact.exists() and artifact.read_text(encoding="utf-8") == RADAR_XML,
            "obs_events": obs.events,
            "warning": warn[:300],
            "supports_observability": has_obs_param,
        }
        status = (
            "PASS(candidate-evidence)"
            if out.ok is False
            and handler.element_finder.now == 30.0
            and handler.driver.reads == 1
            and artifact.exists()
            and obs.events
            and "evidence:" in warn
            and "package=com.tencent.qqmusic" in warn
            and "刷歌=True" in warn
            else "OBSERVED"
        )
        record(status, "RADAR-TIMEOUT-15VS30", json.dumps(detail, ensure_ascii=False))

    # 2) 雷达页 20s 才渲染出 radar_song：基线 15s 预算失败，候选 30s 预算成功
    with tempfile.TemporaryDirectory() as td:
        handler = qq_handler(ready_at={"radar_song": 20.0, "radar_singer": 0.0})
        obs = FakeObs(td)
        driver, _ = make_qq_driver(handler, obs)
        out = driver.start_playback(PlaybackRequest(mode=PlaybackMode.RADIO, channel="radar"))
        detail = {
            "ok": out.ok,
            "error": out.error,
            "timeout_used": qqd.RADAR_PAGE_READY_TIMEOUT,
            "finder_now": handler.element_finder.now,
            "wait_calls": [a for a in handler.actions if a.startswith("wait_")],
            "track": (out.track.song, out.track.singer) if out.track else None,
            "title": out.title,
        }
        status = (
            "PASS(candidate-slow-page-ok)"
            if out.ok is True and handler.element_finder.now == 20.0
            else "OBSERVED"
        )
        record(status, "RADAR-SLOW-20S", json.dumps(detail, ensure_ascii=False))

    # 3) 拿不到 page_source：仍照常失败并说明取证缺口，不抛异常
    with tempfile.TemporaryDirectory() as td:
        handler = qq_handler(ready_at={"radar_song": 999.0, "radar_singer": 999.0})
        handler.driver = None
        obs = FakeObs(td)
        driver, has_obs_param = make_qq_driver(handler, obs)
        out = driver.start_playback(PlaybackRequest(mode=PlaybackMode.RADIO, channel="radar"))
        warn = next((w for w in handler.logger.warnings if "Radar page did not become ready" in w), "")
        detail = {
            "ok": out.ok,
            "error": out.error,
            "timeout_used": qqd.RADAR_PAGE_READY_TIMEOUT,
            "warning": warn[:200],
            "artifact_exists": (Path(td) / "radar_timeout_page_source.xml").exists(),
        }
        status = (
            "PASS(candidate-gap-reported)"
            if out.ok is False and "page_source unavailable" in warn
            else "OBSERVED"
        )
        record(status, "RADAR-NO-DRIVER", json.dumps(detail, ensure_ascii=False))


if __name__ == "__main__":
    print("MODULE_FILES", spd.__file__, qqd.__file__, flush=True)
    print("TIMEOUT_CONST", qqd.RADAR_PAGE_READY_TIMEOUT, flush=True)
    run_seat_probes()
    run_radar_probes()
    print("SUMMARY", f"cases={len(RESULTS)}", flush=True)
