"""Ticket #380: 深度播放引擎 `MusicManager.play()` 的离线测试。

测试面只有 `MusicManager.play(request)` 与它的调用方 `:play <song>`。守护、静音、
UI 编排、房间同步四段流水线都通过这两个入口观察 —— 内部点击顺序、坐标、helper
名字都不出现在断言里。

外部依赖全部是内存替身（`tests/fakes/in_memory_music_driver.py`），因此
pytest 无需 Android 设备、Appium 服务或真实 `dumpsys` 即可跑完。
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.outbound.appium.qq_music.music_manager import MusicManager
from ushareiplay.modules.playback.domain import (
    PlaybackMode,
    PlaybackRequest,
    PlaybackResult,
    PlaybackStatus,
    PlaybackTrack,
)
from ushareiplay.modules.playback.ports import MusicUIDriverPort
from ushareiplay.modules.playback.domain import PlaybackOutcome
from ushareiplay.modules.playback.use_cases import (
    PlaySong,
    PlaybackMuting,
    PlaylistSession,
    SkipSong,
)
from tests.fakes.in_memory_music_driver import InMemoryMusicUIDriver
from ushareiplay.modules.shared.config import ConfigSectionView

_CURRENT_PLAY_SONG = None


class _InfoManager:
    """InfoManager 替身：歌单守护判定 + 房间播放者状态。"""

    def __init__(self, protection_error=None):
        self.protection_error = protection_error
        self.player_name = None
        self.current_playlist_name = None
        self.handler = None
        self.guard_calls = []

    async def check_playlist_protection(self, requester, config=None):
        self.guard_calls.append(requester)
        return self.protection_error

    def clear_next_queue(self):
        pass


class _RoomProfileManager:
    def __init__(self):
        self.titles = []
        self.topics = []

    def set_title(self, title):
        self.titles.append(title)
        return None

    def set_topic(self, topic):
        self.topics.append(topic)
        return None


class _ReadinessProbe:
    """MediaSession 就绪探针替身：不下发 `dumpsys`，也不真的睡眠。"""

    def __init__(self, ready=True):
        self.ready = ready
        self.waits = []

    def wait_for_playback_ready(self, expected_song=None, timeout=5.0, settling_delay=0.3):
        self.waits.append(expected_song)
        return self.ready


class _RecordingMicManager:
    """记录真实开闭麦动作，并写进共享 journal 以便断言顺序。"""

    def __init__(self, journal, mic_state=True):
        self.journal = journal
        self._state = mic_state

    def state(self):
        return self._state

    def set_active(self, enable):
        self.journal.append("mute" if not enable else "unmute")
        self._state = enable
        return {"state": "1" if enable else "0"}

    def ensure_active(self):
        self.journal.append("restore")
        self._state = True
        return {"state": "1"}


def _build_engine(*, protection_error=None, driver=None, ready=True, mic_state=True, journal=None):
    """真实引擎 + 真实守护/静音模块，外部依赖全替身。

    `journal` 是麦克风动作与 UI 动作共用的时间线。传入的 driver 若未自带时间线，
    就接上同一个 —— 否则「先闭麦、再动 UI、最后开麦」的顺序无法跨替身断言。
    """
    journal = journal if journal is not None else []
    driver = driver or InMemoryMusicUIDriver(journal=journal)
    if getattr(driver, "journal", None) is None:
        driver.journal = journal

    info = _InfoManager(protection_error=protection_error)
    room_profile = _RoomProfileManager()

    session = PlaylistSession(room_profile=room_profile)
    session.player_name = info.player_name
    session.current_playlist_name = info.current_playlist_name

    async def _check_protection(requester, config=None):
        info.guard_calls.append(requester)
        return info.protection_error

    session.check_playlist_protection = _check_protection

    probe = _ReadinessProbe(ready=ready)
    mic = _RecordingMicManager(journal, mic_state=mic_state)
    muting = PlaybackMuting(
        mic=mic,
        media_session=probe,
        config=ConfigSectionView("soul", {}),
        logger=MagicMock(),
    )
    manager = PlaySong(
        ui_driver=driver,
        playlist_session=session,
        playback_muting=muting,
        logger=MagicMock(),
    )
    global _CURRENT_PLAY_SONG
    _CURRENT_PLAY_SONG = manager

    return SimpleNamespace(
        manager=manager,
        session=session,
        muting=muting,
        driver=driver,
        info=info,
        room_profile=room_profile,
        probe=probe,
        mic=mic,
        journal=journal,
    )


# ---------------------------------------------------------------------------
# Slice 1: 播放启动
# ---------------------------------------------------------------------------


async def test_play_starts_the_requested_mode_and_reports_the_track(initialized_test_singletons):
    engine = _build_engine()
    request = PlaybackRequest.song("青花瓷 周杰伦", requester="小明")

    result = await engine.manager.execute(request)

    assert result.status is PlaybackStatus.STARTED
    assert result.track.song == "青花瓷 周杰伦"
    # #421 起 `playlist` 是常驻键（五个 "{playlist}" 模板靠它才不会 KeyError）
    assert result.as_response() == {
        "song": "青花瓷 周杰伦",
        "singer": "song-歌手",
        "album": "",
        "playlist": "",
    }
    assert [r.mode for r in engine.driver.requests] == [PlaybackMode.SONG]


async def test_play_carries_query_channel_and_requester_to_the_driver(initialized_test_singletons):
    engine = _build_engine()
    request = PlaybackRequest(
        mode=PlaybackMode.RADIO, channel="sleep", requester="小红", room_title="O Sleep"
    )

    result = await engine.manager.execute(request)

    assert result.started
    driven = engine.driver.requests[0]
    assert (driven.mode, driven.channel, driven.requester) == (
        PlaybackMode.RADIO,
        "sleep",
        "小红",
    )


async def test_play_returns_failed_when_the_driver_reports_a_ui_problem(initialized_test_singletons):
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            failures={PlaybackMode.ALBUM: "未找到相关专辑"},
        )
    )

    result = await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.ALBUM, query="五月天", requester="小明")
    )

    assert result.status is PlaybackStatus.FAILED
    assert result.error == "未找到相关专辑"
    assert result.as_response() == {"error": "未找到相关专辑"}


async def test_play_refuses_to_run_without_a_configured_driver(initialized_test_singletons):
    """未装配 UI 驱动时必须响亮失败，而不是静默「播放成功」。"""
    engine = _build_engine()
    manager = engine.manager
    manager._ui_driver = None

    with pytest.raises(RuntimeError, match="ui_driver"):
        await manager.execute(PlaybackRequest.song("任意歌曲", requester="小明"))


# ---------------------------------------------------------------------------
# Slice 2: 歌曲守护
# ---------------------------------------------------------------------------


async def test_play_rejects_an_authorized_switch_violation_with_the_guard_message(
    initialized_test_singletons,
):
    engine = _build_engine(
        protection_error={"error": "小红 正在播放歌单，请等待"},
    )

    result = await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.FAVORITES, requester="小明")
    )

    assert result.status is PlaybackStatus.REJECTED
    assert result.error == "小红 正在播放歌单，请等待"
    assert result.as_response() == {
        "error": "小红 正在播放歌单，请等待",
        "rejected": True,
    }


async def test_play_never_touches_the_music_ui_when_the_guard_rejects(initialized_test_singletons):
    """被守护拒绝时不该有任何 UI 动作：这是拒绝存在的意义。"""
    engine = _build_engine(protection_error={"error": "小红 正在播放歌单，请等待"})

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.PLAYLIST, query="流行歌单", requester="小明")
    )

    assert engine.driver.requests == []
    assert engine.journal == []


async def test_play_checks_the_guard_with_the_requester_identity(initialized_test_singletons):
    engine = _build_engine()

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.RADIO, channel="daily", requester="小明")
    )

    assert engine.info.guard_calls == ["小明"]


async def test_play_enforces_the_guard_for_every_queue_mode(initialized_test_singletons):
    """守护是流水线第一段：六种连续队列同等受约束。"""
    engine = _build_engine(protection_error={"error": "小红 正在播放歌单，请等待"})

    queue_modes = [mode for mode in PlaybackMode if mode is not PlaybackMode.SONG]
    for mode in queue_modes:
        result = await engine.manager.execute(
            PlaybackRequest(mode=mode, query="任意", requester="小明")
        )
        assert result.rejected, f"{mode} 未受歌曲守护约束"

    assert engine.driver.requests == []


async def test_play_releases_a_single_song_request_past_the_guard(initialized_test_singletons):
    """单曲请求不问角色策略：别人的歌单挡不住一首歌（2026-10-16 线上）。

    守护的豁免判据是 `UNPROTECTED_PLAYBACK_MODES`，所以这里即使角色策略一直
    回答「拒绝」，`:play <歌名>` 仍然要走到 UI。
    """
    engine = _build_engine(protection_error={"error": "小红 正在播放歌单，请等待"})

    result = await engine.manager.execute(PlaybackRequest.song("稻香", requester="小明"))

    assert result.status is PlaybackStatus.STARTED
    assert engine.driver.requests == [
        PlaybackRequest.song("稻香", requester="小明")
    ]
    assert engine.info.guard_calls == []


# ---------------------------------------------------------------------------
# Slice 3: 播放静音生命周期（ADR-0007）
# ---------------------------------------------------------------------------


async def test_play_mutes_before_ui_work_and_restores_after_playback_is_ready(
    initialized_test_singletons,
):
    engine = _build_engine()

    await engine.manager.execute(PlaybackRequest.song("青花瓷", requester="小明"))

    assert engine.journal == ["mute", "ui:song", "restore"]


async def test_play_waits_for_the_requested_track_before_restoring_the_microphone(
    initialized_test_singletons,
):
    engine = _build_engine()

    await engine.manager.execute(PlaybackRequest.song("青花瓷 周杰伦", requester="小明"))

    assert engine.probe.waits == ["青花瓷 周杰伦"]


async def test_play_does_not_verify_track_metadata_for_non_song_modes(initialized_test_singletons):
    """歌单/电台的队列内容调用方无从预知，拿查询词比对必然超时。"""
    engine = _build_engine()

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.PLAYLIST, query="轻音乐", requester="小明")
    )

    assert engine.probe.waits == [None]


async def test_play_restores_the_microphone_immediately_when_the_ui_fails(
    initialized_test_singletons,
):
    """UI 失败必须跳过就绪等待，否则房间在报错后长时间没有声音。"""
    journal = []
    engine = _build_engine(
        journal=journal,
        driver=InMemoryMusicUIDriver(failures={PlaybackMode.SONG: "未找到相关歌曲"}),
    )

    await engine.manager.execute(PlaybackRequest.song("不存在的歌", requester="小明"))

    assert engine.probe.waits == []
    assert journal == ["mute", "ui:song", "restore"]


async def test_play_restores_the_microphone_when_playback_never_becomes_ready(
    initialized_test_singletons,
):
    """就绪超时必须仍然开麦，否则房间会在机器人这里彻底没声。"""
    engine = _build_engine(ready=False)

    await engine.manager.execute(PlaybackRequest.song("青花瓷", requester="小明"))

    assert engine.probe.waits == ["青花瓷"]
    assert engine.journal == ["mute", "ui:song", "restore"]


async def test_play_restores_the_microphone_when_the_ui_work_raises(initialized_test_singletons):
    """UI 层抛异常时也不能把机器人留在闭麦状态。"""

    class _ExplodingDriver(MusicUIDriverPort):
        def start_playback(self, request):
            raise RuntimeError("UI connection severed")

        def set_play_mode(self, target_mode):
            raise AssertionError("本用例不碰播放模式")

        def set_accompaniment(self, enable):
            raise AssertionError("本用例不碰伴奏")

        def query_lyrics(self, query):
            raise AssertionError("本用例不碰歌词")

    engine = _build_engine(driver=_ExplodingDriver())

    with pytest.raises(RuntimeError, match="UI connection severed"):
        await engine.manager.execute(PlaybackRequest.song("青花瓷", requester="小明"))

    assert engine.journal == ["mute", "restore"]


# ---------------------------------------------------------------------------
# Slice 4: 房间同步
# ---------------------------------------------------------------------------


async def test_play_adopts_the_room_topic_after_playback_is_confirmed(initialized_test_singletons):
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            tracks={PlaybackMode.FAVORITES: PlaybackTrack("起风了", "买辣椒也用券", "起风了")}
        )
    )

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.FAVORITES, requester="小明", room_title="O Station")
    )

    assert engine.room_profile.topics == ["起风了"]


async def test_play_song_never_adopts_room_topic(initialized_test_singletons):
    """单曲点播 (:play <song>) 只放单曲，不得更改房间话题。"""
    engine = _build_engine()

    await engine.manager.execute(PlaybackRequest.song("青花瓷", requester="小明"))

    assert engine.room_profile.topics == []


async def test_play_prefers_the_topic_observed_in_the_ui_over_the_derived_one(
    initialized_test_singletons,
):
    """专辑模式下房间话题是专辑名（见 AlbumCommand），不是队列第一行 —— 只有 UI 读得到。"""
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            tracks={PlaybackMode.ALBUM: PlaybackTrack("倔强", "五月天", "神的孩子都在跳舞")},
            topics={PlaybackMode.ALBUM: "神的孩子都在跳舞"},
        )
    )

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.ALBUM, query="五月天", requester="小明")
    )

    # 若引擎忽略了 UI 读到的值而回落到队列行，这里会是 "倔强"。
    assert engine.room_profile.topics == ["神的孩子都在跳舞"]


async def test_play_records_player_playlist_and_title_after_playback_is_confirmed(
    initialized_test_singletons,
):
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            playlists={PlaybackMode.PLAYLIST: "轻音乐 · 治愈白噪音"},
        )
    )

    await engine.manager.execute(
        PlaybackRequest(
            mode=PlaybackMode.PLAYLIST,
            query="轻音乐",
            requester="小明",
            room_title="O Playlist",
        )
    )

    assert engine.session.player_name == "小明"
    assert engine.session.current_playlist_name == "轻音乐 · 治愈白噪音"
    assert engine.room_profile.titles == ["O Playlist"]


async def test_play_does_not_adopt_room_context_when_the_ui_fails(initialized_test_singletons):
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(failures={PlaybackMode.ALBUM: "未找到相关专辑"})
    )

    await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.ALBUM, query="五月天", requester="小明")
    )

    assert engine.room_profile.topics == []
    assert engine.room_profile.titles == []
    assert engine.session.player_name is None


async def test_play_reports_a_started_song_when_only_the_room_sync_fails(
    initialized_test_singletons,
):
    """歌已经在响时，回复必须是歌 —— 房间同步失败只该进日志。"""
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            tracks={PlaybackMode.FAVORITES: PlaybackTrack("青花瓷", "song-歌手", "")}
        )
    )

    def _boom(_topic):
        return {"error": "Failed to change topic"}

    engine.room_profile.set_topic = _boom

    result = await engine.manager.execute(
        PlaybackRequest(mode=PlaybackMode.FAVORITES, requester="小明", room_title="O Station")
    )

    assert result.started
    assert result.track.song == "青花瓷"
    assert result.error == "Failed to change topic"
    assert result.as_response() == {
        "song": "青花瓷",
        "singer": "song-歌手",
        "album": "",
        "playlist": "",
    }


# ---------------------------------------------------------------------------
# Slice 5: 回复格式元数据
# ---------------------------------------------------------------------------


async def test_as_response_carries_the_playlist_observed_in_the_ui(initialized_test_singletons):
    """`{playlist}` 是 fav/singer/playlist/radio/album 的 response_template 形状。

    这五个命令尚未迁移，但 `as_response()` 要先能产出它们的形状，否则它们迁移时
    仍要各自手拼 dict —— 形状收敛就只做了一半。
    """
    result = PlaybackResult(
        status=PlaybackStatus.STARTED,
        track=PlaybackTrack("起风了", "买辣椒也用券", "起风了"),
        playlist="起风了 · 热门",
    )

    assert result.as_response() == {
        "song": "起风了",
        "singer": "买辣椒也用券",
        "album": "起风了",
        "playlist": "起风了 · 热门",
    }


async def test_as_response_always_carries_the_playlist_key(initialized_test_singletons):
    """`playlist` 必须是**常驻**键，而不是「有才给」。

    `CommandManager` 用 `response_template.format(**result)` 渲染回复，且这一步不在
    try/except 里：缺键就是 `KeyError` 直接冲出 `process_command`，用户收不到任何
    回复。fav/singer/playlist/radio/album 五个模板恰好是纯 `"{playlist}"`
    （见 tests/test_playlist_response_format.py），它们一旦改走 `as_response()`，
    「有时候不给 playlist」就等于线上静默失联。
    """
    result = PlaybackResult(
        status=PlaybackStatus.STARTED, track=PlaybackTrack("青花瓷", "周杰伦", "我很忙")
    )

    assert result.as_response() == {
        "song": "青花瓷",
        "singer": "周杰伦",
        "album": "我很忙",
        "playlist": "",
    }


async def test_as_response_merges_the_optional_fields(initialized_test_singletons):
    """`:play` 的模板还引用 `{release_date}`，它在老歌过滤阶段才被填上。"""
    result = PlaybackResult(
        status=PlaybackStatus.STARTED,
        track=PlaybackTrack("如风", "王菲", "十万个为什么"),
        extra={"release_date": "1993-09-07"},
    )

    assert result.as_response() == {
        "song": "如风",
        "singer": "王菲",
        "album": "十万个为什么",
        "playlist": "",
        "release_date": "1993-09-07",
    }


async def test_play_forwards_the_response_metadata_observed_in_the_ui(
    initialized_test_singletons,
):
    """驱动在 UI 层读到的事实（歌单名、发行日期）要一路带到命令层的回复里。

    发行日期尤其关键：它在老歌过滤阶段就地补在曲目 dict 上，迁移前 `:play`
    返回的正是那个 dict，所以回复里一直有它。丢掉会让模板渲染出一个空日期。
    """
    engine = _build_engine(
        driver=InMemoryMusicUIDriver(
            playlists={PlaybackMode.SONG: "如风 · 王菲精选"},
        )
    )
    engine.driver.start_playback = lambda request: PlaybackOutcome.started(
        PlaybackTrack("如风", "王菲", "十万个为什么"),
        playlist="如风 · 王菲精选",
        extra={"release_date": "1993-09-07"},
    )

    result = await engine.manager.execute(PlaybackRequest.song("如风 王菲", requester="小明"))

    assert result.as_response() == {
        "song": "如风",
        "singer": "王菲",
        "album": "十万个为什么",
        "playlist": "如风 · 王菲精选",
        "release_date": "1993-09-07",
    }


async def test_play_result_is_immutable_after_construction(initialized_test_singletons):
    """冻结 dataclass 只挡住属性重绑，挡不住 dict 内部的 mutating。"""
    source = {"release_date": "1993-09-07"}
    result = PlaybackResult(
        status=PlaybackStatus.STARTED, track=PlaybackTrack("如风", "王菲", "碟"), extra=source
    )
    source["release_date"] = "1999-01-01"

    with pytest.raises(TypeError):
        result.extra["release_date"] = "2000-01-01"
    assert result.as_response()["release_date"] == "1993-09-07"

# ---------------------------------------------------------------------------
# Slice 6: `:play <song>` 命令迁移（#421）
# ---------------------------------------------------------------------------


def _make_play_command():
    """`:play` 命令 + 只提供 nickname 的消息。

    handler 只在收藏/电台分支被用到（#425 之前），因此这里给一个空壳即可 ——
    单曲分支的断言不该被 handler 的 UI 替身污染。
    """
    from ushareiplay.adapters.inbound.chat.play import PlayCommand

    handler = SimpleNamespace(logger=MagicMock())
    controller = SimpleNamespace(
        soul_handler=MagicMock(),
        music_handler=handler,
        play_song=_CURRENT_PLAY_SONG,
    )
    return PlayCommand(controller)


def _sender(nickname):
    return SimpleNamespace(nickname=nickname)


async def test_play_command_delegates_the_song_to_the_engine(initialized_test_singletons):
    engine = _build_engine()

    result = await _make_play_command().do_process(_sender("小明"), ["青花瓷", "周杰伦"])

    assert result == {
        "song": "青花瓷 周杰伦",
        "singer": "song-歌手",
        "album": "",
        "playlist": "",
    }
    assert [r.mode for r in engine.driver.requests] == [PlaybackMode.SONG]


async def test_play_command_hands_the_requester_to_the_engine_without_claiming_the_room(
    initialized_test_singletons,
):
    """`:play <歌名>` 把请求者交给引擎，但不认领房间的歌单上下文。

    单曲是插播：房间里那张队列（电台/歌单）并没有换人，因此 `player_name` 不写。
    请求者仍然一路交到 `PlaybackRequest.requester`，由驱动与回复文案使用。
    """
    engine = _build_engine()

    await _make_play_command().do_process(_sender("小明"), ["稻香"])

    assert engine.driver.requests[0].requester == "小明"
    assert engine.session.player_name is None


async def test_play_command_reports_a_rejected_switch_without_muting_or_ui(
    initialized_test_singletons,
):
    """被守护拒绝时房间不该听见任何变化 —— 麦克风没动，歌也没切。

    这正是把 `:play` 的命令级静音撤掉的理由：命令级闭麦发生在守护之前，
    于是「小红正在播放歌单，请等待」这句回复之前已经闭过一次麦。

    用不带参数的 `:play`（播放全部收藏）而不是 `:play <歌名>`：单曲请求已经不受
    守护约束，只有连续队列才会走到那句拒绝。
    """
    engine = _build_engine(protection_error={"error": "小红 正在播放歌单，请等待"})

    result = await _make_play_command().do_process(_sender("小明"), [])

    assert result == {"error": "小红 正在播放歌单，请等待", "rejected": True}
    assert engine.driver.requests == []
    assert engine.journal == []


async def test_play_command_lets_the_engine_own_the_mic_lifecycle(initialized_test_singletons):
    """守护放行后，麦克风生命周期由引擎的 `PlaybackMuting` 负责，且顺序不变。"""
    engine = _build_engine()

    await _make_play_command().do_process(_sender("小明"), ["青花瓷"])

    assert engine.journal == ["mute", "ui:song", "restore"]
    assert engine.probe.waits == ["青花瓷"]


async def test_command_manager_owns_no_playback_muting_hooks(initialized_test_singletons):
    """命令层不再声明静音钩子：麦克风生命周期完全归 `MusicManager`（ADR-0007）。"""
    from ushareiplay.adapters.inbound.chat.base_command import BaseCommand
    from ushareiplay.adapters.inbound.runtime.command_manager import CommandManager

    manager = CommandManager()
    assert not hasattr(manager, "playback_muting_guard")
    assert not hasattr(manager, "_playback_muting")
    assert not hasattr(BaseCommand, "playback_muting")
    assert not hasattr(BaseCommand, "playback_expected_song")
    assert not hasattr(BaseCommand, "playback_muting_applies")


async def test_skip_guards_before_muting(initialized_test_singletons):
    """`:skip` 先过守护再闭麦：被拒绝时一次麦克风动作都没有。"""
    engine = _build_engine(protection_error={"error": "正在播放歌单，请等待"})
    media = SimpleNamespace(skip_song=MagicMock(return_value={"song": "晴天"}))
    skip_uc = SkipSong(media_session=media, playlist_session=engine.session, playback_muting=engine.muting)

    result = await skip_uc.execute("小明")

    assert result == {"error": "正在播放歌单，请等待"}
    assert engine.journal == []
    media.skip_song.assert_not_called()


async def test_skip_mutes_only_after_the_guard_passes(initialized_test_singletons):
    """守护放行后闭麦、切歌、等就绪、开麦；顺序与 `play()` 一致。"""
    engine = _build_engine()
    media = SimpleNamespace(
        skip_song=MagicMock(
            side_effect=lambda: engine.journal.append("ui:skip") or {"song": "晴天"}
        ),
        wait_for_playback_ready=engine.probe.wait_for_playback_ready,
    )
    skip_uc = SkipSong(media_session=media, playlist_session=engine.session, playback_muting=engine.muting)

    result = await skip_uc.execute("小明")

    assert result == {"song": "晴天"}
    assert engine.journal == ["mute", "ui:skip", "restore"]
