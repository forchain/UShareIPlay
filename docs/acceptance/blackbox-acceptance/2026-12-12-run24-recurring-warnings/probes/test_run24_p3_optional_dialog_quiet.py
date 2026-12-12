"""Black-box probes for run24 P3 (`room_name_in_dialog` optional probe).

Evidence is the log file written by a real ``ElementFinder``. The Appium driver
is a stub whose ``find_element`` raises ``NoSuchElementException`` for the
dialog-only element, reproducing the production "drawer closed" branch.
"""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from selenium.common.exceptions import NoSuchElementException

from ushareiplay.adapters.outbound.appium.soul.room_profile import (
    SoulRoomProfileSurface,
)
from ushareiplay.adapters.outbound.appium.ui.element_finder import ElementFinder
from ushareiplay.adapters.outbound.system.config_loader import ConfigLoader
from ushareiplay.modules.shared.config import ConfigView

REPO_ROOT = Path(__file__).resolve().parents[5]
FALLBACK_TITLE = "Fallback Room Title"


class _Element:
    def __init__(self, text):
        self.text = text


class _StubDriver:
    """Only the dialog-only element is missing; the main-screen title exists."""

    def __init__(self):
        self.calls = []

    def find_element(self, locator_type, value):
        self.calls.append((locator_type, value))
        if "tv_room_name" in value:
            raise NoSuchElementException(value)
        return _Element(FALLBACK_TITLE)

    def find_elements(self, *_args, **_kwargs):
        return []


class _Owner:
    def __init__(self, logger, driver, config):
        self.logger = logger
        self.driver = driver
        self.config = config
        self.controller = SimpleNamespace(
            runtime_input=SimpleNamespace(paused=False)
        )


class LogCapture:
    def __init__(self, tmp_path):
        self.path = tmp_path / "room.log"
        self.logger = logging.getLogger(f"run24.p3.room.{id(self)}")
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


def _owner(capture):
    config = ConfigView(ConfigLoader.load_config(REPO_ROOT / "config.yaml")).soul
    return _Owner(capture.logger, _StubDriver(), config)


def test_read_room_title_falls_back_without_dialog_warning(tmp_path):
    """AC-006: drawer closed -> DEBUG only, main-screen fallback requested."""
    capture = LogCapture(tmp_path)
    try:
        owner = _owner(capture)
        finder = ElementFinder(owner)
        surface = SoulRoomProfileSurface(SimpleNamespace(element_finder=finder))

        surface.read_room_title()

        assert any(
            "tvChatRoomTitle" in value for _, value in owner.driver.calls
        ), owner.driver.calls
        records = capture.records()
        assert not [
            line
            for line in records
            if line.startswith("WARNING|") and "room_name_in_dialog" in line
        ], records
        assert [
            line
            for line in records
            if line.startswith("DEBUG|")
            and "room_name_in_dialog" in line
            and "not found within 2 seconds" in line
        ], records
    finally:
        capture.close()


def test_quiet_timeout_logs_debug_only(tmp_path):
    """AC-006 direct: wait_for_element(quiet=True) timeout must not WARN."""
    capture = LogCapture(tmp_path)
    try:
        finder = ElementFinder(_owner(capture))
        finder.wait_for_element("room_name_in_dialog", timeout=0, quiet=True)

        records = capture.records()
        assert not [
            line
            for line in records
            if line.startswith("WARNING|") and "room_name_in_dialog" in line
        ], records
        assert [
            line
            for line in records
            if line.startswith("DEBUG|")
            and "room_name_in_dialog" in line
            and "not found within 0 seconds" in line
        ], records
    finally:
        capture.close()


def test_non_quiet_timeout_still_warns(tmp_path):
    """AC-007 control: quiet=False must keep the WARNING channel."""
    capture = LogCapture(tmp_path)
    try:
        finder = ElementFinder(_owner(capture))
        finder.wait_for_element("room_name_in_dialog", timeout=0, quiet=False)

        assert [
            line
            for line in capture.warnings()
            if "room_name_in_dialog" in line and "not found within 0 seconds" in line
        ], capture.records()
    finally:
        capture.close()
