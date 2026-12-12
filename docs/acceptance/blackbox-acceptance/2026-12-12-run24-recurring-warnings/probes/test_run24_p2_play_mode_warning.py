"""Black-box probes for run24 P2 (`play_mode_key drift` WARNING).

Evidence is the log file written by the handler's real logger. The probe calls
the public ``QQMusicHandler.get_playlist_info()`` with a stub Appium UI adapter
and asserts only on the emitted log lines.
"""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest

from ushareiplay.adapters.outbound.appium.qq_music.qq_music_handler import (
    QQMusicHandler,
)


class LogCapture:
    def __init__(self, tmp_path):
        self.path = tmp_path / "qqmusic.log"
        self.logger = logging.getLogger(f"run24.p2.qqmusic.{id(self)}")
        self.logger.handlers.clear()
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False
        self._handler = logging.FileHandler(self.path, encoding="utf-8")
        self._handler.setFormatter(logging.Formatter("%(levelname)s|%(message)s"))
        self.logger.addHandler(self._handler)

    def records(self):
        self._handler.flush()
        if not self.path.exists():
            return []
        return self.path.read_text(encoding="utf-8").splitlines()

    def warnings(self):
        return [line for line in self.records() if line.startswith("WARNING|")]

    def close(self):
        self._handler.close()
        self.logger.handlers.clear()


def _handler(capture, play_mode_key):
    handler = QQMusicHandler(
        driver=MagicMock(),
        config=MagicMock(),
        controller=MagicMock(),
        logger=capture.logger,
    )
    handler.play_mode_key = play_mode_key
    handler.key_actions = MagicMock()
    handler.key_actions.switch_to_app.return_value = True

    finder = MagicMock()
    finder.wait_for_any_element.return_value = (
        "playlist_item_container",
        MagicMock(),
    )
    finder.try_find_any_element.return_value = (
        "play_mode_random_in_playlist",
        MagicMock(),
    )
    finder.find_elements.return_value = [MagicMock()]
    finder.try_find_element.return_value = None
    handler.element_finder = finder
    handler._read_playlist_items = lambda _items: (["1. Song - Singer"], set())
    return handler


def test_unknown_play_mode_is_learned_without_drift_warning(tmp_path):
    """P2: unknown -> random is initialization, not drift."""
    capture = LogCapture(tmp_path)
    try:
        handler = _handler(capture, "unknown")
        handler.get_playlist_info()

        drift = [line for line in capture.warnings() if "play_mode_key drift" in line]
        assert drift == [], capture.records()
        assert "INFO|Found 1 songs in playlist" in capture.records(), capture.records()
    finally:
        capture.close()


def test_known_play_mode_drift_still_warns(tmp_path):
    """P2: list -> random is a real drift and must stay a WARNING."""
    capture = LogCapture(tmp_path)
    try:
        handler = _handler(capture, "list")
        handler.get_playlist_info()

        drift = [
            line
            for line in capture.warnings()
            if "play_mode_key drift" in line
            and "recorded=list" in line
            and "detected=random" in line
        ]
        assert len(drift) == 1, capture.records()
    finally:
        capture.close()


def test_playlist_read_still_emits_found_log(tmp_path):
    """Smoke: playlist read still reaches the ``Found N songs`` log line."""
    capture = LogCapture(tmp_path)
    try:
        handler = _handler(capture, "random")
        handler.get_playlist_info()

        assert "INFO|Found 1 songs in playlist" in capture.records(), capture.records()
    finally:
        capture.close()
