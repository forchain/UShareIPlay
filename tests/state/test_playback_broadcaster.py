from types import SimpleNamespace

import pytest
from unittest.mock import MagicMock, patch

from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.modules.playback.broadcaster import PlaybackBroadcaster
from ushareiplay.modules.playback.use_cases import PlaylistSession
from ushareiplay.modules.shared.config import ConfigSectionView


@pytest.fixture
def broadcaster():
    playlist = PlaylistSession(
        logger=SimpleNamespace(
            info=lambda _msg: None,
            warning=lambda _msg: None,
            error=lambda _msg: None,
        )
    )
    soul_handler = MagicMock()
    b = PlaybackBroadcaster(
        playlist_session=playlist,
        messenger=MessageDispatch(handler=soul_handler),
        logger=SimpleNamespace(
            info=lambda _msg: None,
            warning=lambda _msg: None,
            error=lambda _msg: None,
        ),
    )
    b._soul_handler = soul_handler
    b._music_manager = MagicMock()
    return b


def test_update_playback_info_cache_sets_cache(broadcaster):
    broadcaster._music_manager.get_playback_info.return_value = {
        "song": "SongA",
        "singer": "SingerA",
        "album": "AlbumA",
        "state": "playing",
    }
    broadcaster.update_playback_info_cache()

    cache = broadcaster.get_playback_info_cache()
    assert cache["song"] == "SongA"
    assert cache["state"] is None


def test_update_playback_info_cache_falls_back_on_error(broadcaster):
    broadcaster._music_manager.get_playback_info.side_effect = RuntimeError("boom")
    broadcaster.update_playback_info_cache()

    cache = broadcaster.get_playback_info_cache()
    assert "error" in cache
    assert cache["song"] == "Unknown"


class _RecordingLogger:
    def __init__(self):
        self.infos = []
        self.warnings = []
        self.errors = []

    def info(self, message):
        self.infos.append(message)

    def warning(self, message):
        self.warnings.append(message)

    def error(self, message):
        self.errors.append(message)


def test_update_playback_info_cache_handles_none_without_traceback(broadcaster):
    logger = _RecordingLogger()
    broadcaster._logger = logger
    broadcaster._music_manager.get_playback_info.return_value = None

    broadcaster.update_playback_info_cache()

    cache = broadcaster.get_playback_info_cache()
    assert cache == {
        "error": "Failed to get playback info",
        "song": "Unknown",
        "singer": "Unknown",
        "album": "Unknown",
        "state": None,
    }
    assert logger.errors == []
    assert logger.warnings == []


def test_send_playing_message_reports_none_info_once_with_clear_message(broadcaster):
    logger = _RecordingLogger()
    broadcaster._logger = logger
    broadcaster._music_manager.get_playback_info.return_value = {
        "song": "SongA",
        "singer": "SingerA",
        "album": "AlbumA",
        "state": "Playing",
    }
    broadcaster.update_playback_info_cache()
    broadcaster.update()

    broadcaster._music_manager.get_playback_info.return_value = None
    broadcaster.update_playback_info_cache()
    broadcaster.update()
    broadcaster.update()

    assert logger.errors == []
    assert logger.warnings == [
        "Failed to get song info: Failed to get playback info"
    ]
    assert "NoneType" not in logger.warnings[0]


def test_send_playing_message_respects_broadcast_toggle(broadcaster):
    info = {"song": "SongA", "singer": "SingerA", "album": "AlbumA"}
    broadcaster._playback_info_cache = info
    broadcaster._music_manager.handle_song_quality_check.return_value = False

    broadcaster._soul_handler.config = ConfigSectionView("soul", {"broadcast_playing_info": True})
    broadcaster.send_playing_message()
    broadcaster._soul_handler.send_message.assert_called_once_with(
        "SongA - SingerA • AlbumA"
    )

    broadcaster._soul_handler.send_message.reset_mock()
    broadcaster._soul_handler.config = ConfigSectionView("soul", {"broadcast_playing_info": False})
    broadcaster.send_playing_message()
    broadcaster._soul_handler.send_message.assert_not_called()


def test_send_playing_message_skips_when_song_quality_check_skips(broadcaster):
    info = {"song": "SongA", "singer": "SingerA", "album": "AlbumA"}
    broadcaster._playback_info_cache = info
    broadcaster._music_manager.handle_song_quality_check.return_value = True

    broadcaster._soul_handler.config = ConfigSectionView("soul", {"broadcast_playing_info": True})
    broadcaster.send_playing_message()
    broadcaster._soul_handler.send_message.assert_not_called()


def test_ensure_cached_release_date_fetches_when_missing(broadcaster):
    info = {"song": "SongA", "singer": "SingerA", "album": "AlbumA"}
    broadcaster._playback_info_cache = info
    broadcaster._music_manager.ensure_release_date.side_effect = (
        lambda song_info: song_info.update({"release_date": "2020-01-02"})
    )

    result = broadcaster.ensure_cached_release_date()

    assert result["release_date"] == "2020-01-02"


def test_update_detects_song_change_and_broadcasts(broadcaster):
    broadcaster._playback_info_cache = {
        "song": "SongA",
        "singer": "SingerA",
        "album": "AlbumA",
    }
    broadcaster._music_manager.handle_song_quality_check.return_value = False
    broadcaster._soul_handler.config = ConfigSectionView("soul", {"broadcast_playing_info": True})

    # First update establishes baseline
    broadcaster.update()
    broadcaster._soul_handler.send_message.assert_not_called()

    # Change song and update again
    broadcaster._playback_info_cache = {
        "song": "SongB",
        "singer": "SingerB",
        "album": "AlbumB",
    }
    broadcaster.update()
    broadcaster._soul_handler.send_message.assert_called_once()
