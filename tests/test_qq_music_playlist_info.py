from types import SimpleNamespace

from selenium.common import StaleElementReferenceException

from ushareiplay.adapters.outbound.appium.qq_music.qq_music_handler import QQMusicHandler


class _Logger:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def info(self, message):
        pass

    def warning(self, message):
        self.warnings.append(message)

    def debug(self, message):
        pass

    def error(self, message):
        self.errors.append(message)


class _Element:
    def __init__(self, text="", location=None, size=None):
        self.text = text
        self.location = location or {"x": 0, "y": 0}
        self.size = size or {"width": 100, "height": 40}
        self.clicks = 0

    def click(self):
        self.clicks += 1

    def find_elements(self, by, value):
        return self.text


class _StaleGeometryElement:
    def __init__(self, stale_always=False):
        self._stale_always = stale_always
        self._stale = True
        self.size = {"width": 80, "height": 40}

    @property
    def location(self):
        if self._stale or self._stale_always:
            self._stale = False
            raise StaleElementReferenceException("playlist was re-rendered")
        return {"x": 10, "y": 300}


class _Driver:
    def __init__(self):
        self.swipes = []

    def swipe(self, start_x, start_y, end_x, end_y, duration):
        self.swipes.append((start_x, start_y, end_x, end_y, duration))


def _playlist_item(song, singer):
    return _Element([_Element(song), _Element(singer)])


def test_get_current_playing_treats_missing_playback_nodes_as_optional():
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.element_finder = SimpleNamespace()
    handler.element_finder.try_find_element = lambda key: None

    result = handler.get_current_playing()

    assert result is None
    assert handler.logger.errors == []


def _make_handler(
    monkeypatch, visible_items, current_song, updated_items=None,
    marker_exists=True, queue_open=False,
):
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.play_mode_key = "unknown"
    handler.driver = _Driver()
    handler.element_finder = SimpleNamespace()
    handler.key_actions = SimpleNamespace()
    handler.gesture_handler = SimpleNamespace(
        swipe=lambda *args: handler.driver.swipe(*args)
    )
    handler.playlist_entry = _Element("entry")
    handler.playlist_current_queries = 0
    handler.element_finder.find_elements_calls = 0
    handler.element_finder.wait_for_element_calls = []

    handler.key_actions.switch_to_app = lambda: True
    handler.key_actions.press_back = lambda: None
    monkeypatch.setattr(handler, "get_current_playing", lambda: {"song": current_song})
    handler.element_finder.wait_for_element_clickable = lambda key: handler.playlist_entry
    handler.element_finder.wait_for_any_element = lambda keys: (
        ("playlist_item_container", _Element("container")) if queue_open
        else ("playlist_entry", handler.playlist_entry)
    )
    handler.element_finder.try_find_any_element = lambda keys: (None, None)

    def wait_for_element(key, timeout=10):
        handler.element_finder.wait_for_element_calls.append((key, timeout))
        if key == "playlist_item_container":
            return _Element("container")
        return None

    handler.element_finder.wait_for_element = wait_for_element

    def try_find_element(key):
        if key == "playlist_entry":
            return handler.playlist_entry
        if key == "playlist_current":
            handler.playlist_current_queries += 1
            if not marker_exists:
                return None
            return _Element(location={"x": 10, "y": 300}, size={"width": 80, "height": 40})
        raise AssertionError(f"unexpected key: {key}")

    def find_elements(key):
        assert key == "playlist_item_container"
        handler.element_finder.find_elements_calls += 1
        if handler.element_finder.find_elements_calls == 1 or updated_items is None:
            return visible_items
        return updated_items

    handler.element_finder.try_find_element = try_find_element
    handler.element_finder.find_elements = find_elements
    return handler


def test_get_playlist_info_returns_initial_list_when_current_marker_is_absent(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[
            _playlist_item("第一首", " - 歌手A"),
            _playlist_item("第二首", " - 歌手B"),
        ],
        current_song="不在首屏",
        marker_exists=False,
    )

    result = handler.get_playlist_info()

    assert result == {"playlist": "第一首 - 歌手A\n第二首 - 歌手B"}
    assert handler.playlist_current_queries == 1
    assert handler.driver.swipes == []
    assert handler.element_finder.find_elements_calls == 1


def test_get_playlist_info_scrolls_when_marker_exists_but_current_title_is_not_visible(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[
            _playlist_item("第一首", " - 歌手A"),
            _playlist_item("第二首", " - 歌手B"),
        ],
        current_song="不在首屏",
        updated_items=[
            _playlist_item("当前歌", " - 歌手C"),
            _playlist_item("第一首", " - 歌手A"),
        ],
    )

    result = handler.get_playlist_info()

    assert result == {"playlist": "当前歌 - 歌手C\n第一首 - 歌手A"}
    assert handler.playlist_current_queries == 1
    assert handler.driver.swipes == [(50, 320, 50, 0, 1000)]
    assert handler.element_finder.find_elements_calls == 2


def test_get_playlist_info_scrolls_and_updates_playlist_when_current_title_visible(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[
            _playlist_item("当前歌", " - 歌手A"),
            _playlist_item("第二首", " - 歌手B"),
        ],
        current_song="当前歌",
        updated_items=[
            _playlist_item("上一首", " - 歌手Z"),
            _playlist_item("当前歌", " - 歌手A"),
        ],
    )

    result = handler.get_playlist_info()

    assert result == {"playlist": "上一首 - 歌手Z\n当前歌 - 歌手A"}
    assert handler.playlist_current_queries == 1
    assert handler.driver.swipes == [(50, 320, 50, 0, 1000)]
    assert handler.element_finder.find_elements_calls == 2


def test_get_playlist_info_does_not_press_back(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
    )
    back_pressed = False

    def _press_back():
        nonlocal back_pressed
        back_pressed = True

    handler.key_actions.press_back = _press_back
    handler.get_playlist_info()

    assert not back_pressed


def test_get_playlist_info_waits_for_playlist_item_container(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
    )
    handler.get_playlist_info()

    assert ("playlist_item_container", 10) in handler.element_finder.wait_for_element_calls


def test_get_playlist_info_reads_queue_that_is_already_open(monkeypatch):
    """队列面板已经弹出时不能再去找/点入口 —— 入口不在，而且点它会把面板收起来。"""
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
        queue_open=True,
    )
    handler.element_finder.wait_for_element_clickable = lambda key: (_ for _ in ()).throw(
        AssertionError(f"already open: should not wait for {key}")
    )

    result = handler.get_playlist_info()

    assert result == {"playlist": "第一首 - 歌手A"}
    assert handler.playlist_entry.clicks == 0


def test_get_playlist_info_refetches_stale_playing_indicator_without_warning(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("旧歌", " - 歌手A")],
        current_song="不在首屏",
        updated_items=[_playlist_item("当前歌", " - 歌手B")],
    )
    markers = iter([_StaleGeometryElement(), _Element(location={"x": 10, "y": 300})])

    def try_find_element(key):
        if key == "playlist_entry":
            return handler.playlist_entry
        if key == "playlist_current":
            return next(markers)
        raise AssertionError(f"unexpected key: {key}")

    handler.element_finder.try_find_element = try_find_element

    result = handler.get_playlist_info()

    assert result == {"playlist": "当前歌 - 歌手B"}
    assert handler.logger.warnings == []
    assert handler.driver.swipes == [(60, 320, 60, 0, 1000)]


def test_get_playlist_info_skips_still_stale_playing_indicator_without_warning(monkeypatch):
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
    )
    markers = iter([
        _StaleGeometryElement(stale_always=True),
        _StaleGeometryElement(stale_always=True),
    ])

    def try_find_element(key):
        if key == "playlist_entry":
            return handler.playlist_entry
        if key == "playlist_current":
            return next(markers)
        raise AssertionError(f"unexpected key: {key}")

    handler.element_finder.try_find_element = try_find_element

    result = handler.get_playlist_info()

    assert result == {"playlist": "第一首 - 歌手A"}
    assert handler.logger.warnings == []
    assert handler.driver.swipes == []


def test_first_playlist_read_learns_unknown_play_mode_without_warning(monkeypatch):
    """进程启动后第一次读歌单：recorded=unknown 只是还没学到，不是漂移。"""
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
    )
    handler.play_mode_key = "unknown"
    handler.element_finder.try_find_any_element = lambda keys: (
        "play_mode_random_in_playlist",
        _Element("random"),
    )

    handler.get_playlist_info()

    assert handler.logger.warnings == []
    assert handler.play_mode_key == "random"


def test_known_play_mode_drift_still_warns(monkeypatch):
    """已记录的模式和歌单 UI 不一致才是真漂移，仍然要报警。"""
    handler = _make_handler(
        monkeypatch,
        visible_items=[_playlist_item("第一首", " - 歌手A")],
        current_song="第一首",
    )
    handler.play_mode_key = "list"
    handler.element_finder.try_find_any_element = lambda keys: (
        "play_mode_random_in_playlist",
        _Element("random"),
    )

    handler.get_playlist_info()

    assert any("play_mode_key drift detected" in w for w in handler.logger.warnings)
    assert handler.play_mode_key == "random"


def test_query_music_waits_for_search_entry_with_20s_timeout():
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        set_clipboard_text=lambda text: None,
        paste_text=lambda: None,
    )
    handler.navigator = SimpleNamespace(
        navigate_to_element=lambda target, stops: ("home_nav", None)
    )

    wait_calls = []
    search_entry_elem = _Element("search_entry")
    search_box_elem = _Element("search_box")

    def wait_for_element(key, timeout=10):
        wait_calls.append((key, timeout))
        if key == "search_entry":
            return search_entry_elem
        return None

    def wait_for_element_clickable(key, timeout=10):
        if key == "search_box":
            return search_box_elem
        return None

    handler.element_finder = SimpleNamespace(
        wait_for_element=wait_for_element,
        wait_for_element_clickable=wait_for_element_clickable,
    )

    res = handler.query_music("周杰伦")

    assert res == "home_nav"
    assert ("search_entry", 20) in wait_calls
    assert search_entry_elem.clicks == 1
    assert search_box_elem.clicks == 1


def test_query_music_opens_the_search_page_when_home_has_no_search_entry():
    """首页没直接露出搜索入口：先点搜索框进搜索页再等一次，不要原地双试超时。"""
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        set_clipboard_text=lambda text: None,
        paste_text=lambda: None,
    )
    handler.navigator = SimpleNamespace(
        navigate_to_element=lambda target, stops: ("home_nav", None)
    )

    calls = []
    search_box = _Element("search_box")
    search_entry = _Element("search_entry")
    attempts = {"search_entry": 0}

    def wait_for_element(key, timeout=10, quiet=False):
        calls.append((key, timeout, quiet))
        if key == "search_entry":
            attempts["search_entry"] += 1
            return None if attempts["search_entry"] == 1 else search_entry
        return None

    def wait_for_element_clickable(key, timeout=10):
        return search_box if key == "search_box" else None

    handler.element_finder = SimpleNamespace(
        wait_for_element=wait_for_element,
        wait_for_element_clickable=wait_for_element_clickable,
    )

    assert handler.query_music("周杰伦") == "home_nav"
    assert ("search_entry", 20, False) in calls
    assert ("search_entry", 5, True) in calls, "换入口后的第二次等待不应再刷 W"
    # 一次点开搜索页，一次点最终搜索框
    assert search_box.clicks == 2
    assert search_entry.clicks == 1


def test_query_music_clicks_home_nav_when_search_entry_missing():
    """run81 DEF-81-1：底部常驻 home_nav 命中但搜索入口未露出时，先点击 home_nav 切回首页/回顶再查。"""
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.key_actions = SimpleNamespace(
        switch_to_app=lambda: True,
        set_clipboard_text=lambda text: None,
        paste_text=lambda: None,
    )
    handler.navigator = SimpleNamespace(
        navigate_to_element=lambda target, stops: ("home_nav", None)
    )

    calls = []
    home_nav = _Element("home_nav")
    search_entry = _Element("search_entry")
    search_box = _Element("search_box")

    def wait_for_element(key, timeout=10, quiet=False):
        calls.append((key, timeout, quiet))
        if key == "search_entry":
            return search_entry if home_nav.clicks >= 1 else None
        return None

    def wait_for_element_clickable(key, timeout=10):
        if key == "home_nav":
            return home_nav
        if key == "search_box":
            return search_box
        return None

    handler.element_finder = SimpleNamespace(
        wait_for_element=wait_for_element,
        wait_for_element_clickable=wait_for_element_clickable,
    )

    assert handler.query_music("周杰伦") == "home_nav"
    assert ("search_entry", 20, False) in calls
    assert ("search_entry", 5, True) in calls
    assert home_nav.clicks == 1
    assert search_entry.clicks == 1
    assert search_box.clicks == 1


class _StaleItem:
    """读文本时行句柄已被 RecyclerView 重绘顶掉（真机整点歌单刷新现场）。"""


    def find_elements(self, by, value):
        raise StaleElementReferenceException("queue re-rendered")


def _handler_for_playlist_read(refreshed_items):
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    handler.element_finder = SimpleNamespace(
        find_elements=lambda key: refreshed_items,
    )
    return handler


def test_read_playlist_items_refetches_rows_that_went_stale():
    """队列重绘后按位重找新句柄补读，别把这一行丢掉再打一条 WARNING。"""
    refreshed = [
        _playlist_item("第一首", " - 歌手A"),
        _playlist_item("第二首", " - 歌手B"),
    ]
    handler = _handler_for_playlist_read(refreshed)

    result, titles = handler._read_playlist_items(
        [_playlist_item("第一首", " - 歌手A"), _StaleItem()]
    )

    assert result == ["第一首 - 歌手A", "第二首 - 歌手B"]
    assert titles == ["第一首", "第二首"]
    assert handler.logger.warnings == []


def test_read_playlist_items_refetches_the_list_only_once_per_pass():
    """一行 stale 触发一次整表重找，后续 stale 行复用同一份新列表。"""
    refreshed = [
        _playlist_item("第一首", " - 歌手A"),
        _playlist_item("第二首", " - 歌手B"),
    ]
    handler = QQMusicHandler.__new__(QQMusicHandler)
    handler.logger = _Logger()
    calls = []

    def find_elements(key):
        calls.append(key)
        return refreshed

    handler.element_finder = SimpleNamespace(find_elements=find_elements)

    result, _titles = handler._read_playlist_items([_StaleItem(), _StaleItem()])

    assert result == ["第一首 - 歌手A", "第二首 - 歌手B"]
    assert calls == ["playlist_item_container"]


def test_read_playlist_items_skips_a_row_still_stale_after_refetch_without_warning():
    handler = _handler_for_playlist_read([_StaleItem(), _StaleItem()])

    result, titles = handler._read_playlist_items([_StaleItem(), _StaleItem()])

    assert result == []
    assert titles == []
    assert handler.logger.warnings == []
