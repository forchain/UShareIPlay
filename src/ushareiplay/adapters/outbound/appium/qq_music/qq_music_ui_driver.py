"""生产 `QQMusicUIDriver` —— `MusicUIDriverPort` 的 QQ Music 适配器。

放在 `playback/qq_music_ui_driver.py` 而不是 `playback/driver.py`，是为了守住
`driver.py` 的导入纯净：端口模块被 `MusicManager` 与全部测试直接导入，一旦它
顶层引入 `QQMusicHandler`（而后者经组合根注入的 `MusicManager` 反向依赖
`music_manager`），就形成 `driver → handler → music_manager → driver` 的循环引用，
与 ADR-0009 §4 已经为 `PlaybackMuting` 解开的那个环同型。拆成独立模块后，
本模块的依赖方向是单向的 `qq_music_ui_driver → driver → models`。

同样地，`QQMusicHandler` 由组合根构造注入，本模块不 import 它 —— 依赖倒置到
调用方，测试因此能直接喂一个内存替身，无需 Appium 或真机。
"""

import logging
import re
import time
from dataclasses import dataclass
from html import unescape
from typing import Any, Callable, Optional

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException

from ushareiplay.adapters.outbound.appium.qq_music.playlist_info import get_playlist_text_and_first_song
from ushareiplay.adapters.outbound.appium.qq_music.playlist_parser import PlaylistParser
from ushareiplay.modules.playback.ports import MusicUIDriverPort
from ushareiplay.modules.playback.domain import (
    ACCOMPANIMENT_DISABLED_ERROR,
    NO_PLAYING_MUSIC_ACCOMPANIMENT_ERROR,
    PLAY_MODE_NAMES,
    TOPIC_SEPARATOR,
    AccompanimentOutcome,
    LyricsOutcome,
    PlaybackMode,
    PlaybackVariant,
    PlayModeOutcome,
    PlaybackOutcome,
    PlaybackRequest,
    PlaybackTrack,
    primary_topic,
)
from ushareiplay.adapters.outbound.appium.qq_music.player_page import (
    ACCOMPANIMENT_MENU_CONTAINER_KEY,
    ACCOMPANIMENT_MENU_KEY,
    ACCOMPANIMENT_MORE_ENTRY_KEY,
    ACCOMPANIMENT_ON_PAGE_KEYS,
    ACCOMPANIMENT_STATE_KEYS,
    ACCOMPANIMENT_SWITCH_KEY,
    ACCOMPANIMENT_TEXT_ON_KEY,
    PLAY_MODE_ELEMENT_KEYS,
    ensure_player_page,
)

# 切到歌词分类后等页面重排的秒数。取自迁移前 LyricsCommand 的既有等待。
LYRICS_TAB_SETTLE_SECONDS = 0.2

# 房间广播名。收藏三种形态共用一个默认站名；筛选/搜索时才按关键字改名。
FAVOURITES_DEFAULT_NAME = "O Station"
RADAR_ROOM_TITLE = "O Radio"

# 电台频道（`PlaybackMode.RADIO`，#431）。裸 `:radio` 落到 `collection`（精选），
# 这是迁移前的既有默认。频道词表本身是命令行文法，权威在
# `RadioCommand.RADIO_CHANNELS`；这里只把 `channel` 分派到各频道的编排。
RADIO_DEFAULT_CHANNEL = "collection"
RADIO_HEALING_ROOM_NAME = "音乐疗愈"
RADIO_RADAR_ROOM_NAME = "O Radio"
# 与 config.yaml 中 guess_title 的 starts-with(@text, "猜你喜欢") 前缀一致。
RADIO_GUESS_CHANNEL_PREFIX = "猜你喜欢"

# 疗愈在首页 tab 条上的名字与把它滑进视口所需的横滑次数上限。
RADIO_HEALING_TAB_LABEL = "疗愈"
RADIO_HEALING_MAX_SWIPES = 20

# 精选频道首页卡片上「正在播 / 未在播」的两种状态：合成一次 `wait_for_any_element`，
# 任一先出现即停，避免先等满一个元素的超时再等第二个。
RADIO_COLLECTION_STATE_KEYS = ["pause_collection", "play_collection"]

# 精选推荐读歌名时元素失效（频道自己刷新了卡片）就重新找，最多几次。
RADIO_STALE_RETRIES = 3

# 雷达页就绪判据：页面先渲染出任一节点即算就绪，再补等另一个节点。
# 旧实现顺序各等 10s：第一个超时后即便第二个已经出现也仍判失败（12-18 15:00
# 定时两次尝试各超时 20s）；12-17/12-19 成功路径点击导航后约 7s / 6s 渲染出来，
# 历史成功样本最慢约 16s，15s 余量太薄（12-21 15:00 两次尝试各等满 15s 仍失败）；
# 放宽到 30s 覆盖慢渲染，超时仍记录 page_source 现场以便确证根因。
RADAR_PAGE_READY_KEYS = ["radar_song", "radar_singer"]
RADAR_PAGE_READY_TIMEOUT = 30

# 收藏筛选关键字 → 房间标题。粤语/英语用简称，房间名更短。
# 标题与 current_playlist_name 同源，因此只在这里映射一次。
_FAVOURITE_FILTER_TITLES = {
    "粤语": "粤音",
    "英语": "英乐",
}

# 收藏页筛选器里的筛选项与确认按钮，文案都由用户关键字拼出来
# （`TextView[@text="粤语"]` / `确定（12首）`），`config.yaml` 的
# `qq_music.elements` 装不下这种动态文案 —— 元素单一事实源铁律管的是稳定控件，
# 拼出来的文案只能按 XPath 现拼。下面两处是本模块仅有的 raw XPath。
FAVOURITE_CONFIRM_XPATH = (
    '//android.widget.TextView[starts-with(@text,"确定（") and contains(@text,"首）")]'
)
FAVOURITE_COUNT_PATTERN = re.compile(r"确定（(\d+)首）")

# 选完筛选项到确认按钮刷新、确认后回到收藏列表，各等一次页面重排。
FAVOURITE_FILTER_SETTLE_SECONDS = 0.25
FAVOURITE_CONFIRM_SETTLE_SECONDS = 0.35

# 歌单搜索结果页上「这是歌单卡片」与「搜了个空」的区别点（config.yaml 的
# qq_music.elements）。合成一个列表而不是各判各的：任一先出现即停，避免先等满
# 一个元素的超时再等第二个。
PLAYLIST_RESULT_KEYS = ["playlist_result", "not_found"]

# 歌手/专辑的搜索结果页上「这是一条结果」与「搜了个空」的区别点，与歌单同理：
# 合成一个列表而不是各判各的，任一先出现即停。
SINGER_RESULT_KEYS = ["singer_result", "not_found"]
ALBUM_RESULT_KEYS = ["album_result", "not_found"]

# 首页那张「播放歌手: X 的歌曲」的前提是首页歌手区已经排好版。排不出来就只能
# 退回分类页那条路，因此等它只是探路，认出来也不代表就点它。
SINGER_SHORTCUT_KEYS = ["music_tabs", "not_found"]

# 首页快捷键的 `content-desc` 里固定的两段包装：`播放歌手: <歌手名>的歌曲`。
SINGER_CONTENT_DESC_SEPARATOR = ": "
SINGER_CONTENT_DESC_SUFFIX = "的歌曲"

# 歌手名读不出来时房间里也不该出现空白标题，用迁移前就有的 Unknown 顶上。
UNKNOWN_SINGER_NAME = "Unknown"

# 「播放全部」在不同版本/不同页面下有四套形态，因此走多 key 兜底：歌单详情页
# 的那个是 content-desc="播放" 的 FrameLayout（play_all_frame），其余三套是
# TextView 文案与 ImageView 图标。
PLAY_ALL_KEYS = ["play_all", "play_all_playlist", "play_all_compact", "play_all_frame"]

# 歌单详情页第一行（歌名/歌手）按列拆开读：列容器与列内文字都是原生控件，没有
# 独立 resource-id，只能按类名逐列取。
LINEAR_LAYOUT_CLASS = "android.widget.LinearLayout"
TEXT_VIEW_CLASS = "android.widget.TextView"

# 播放页元素 key → 模式 key。与 `player_page` 里的私有映射同向，但驱动要自己
# 反查点击后的模式，因此这里按公开常量重新推导，不去 import 对方的下划线名字。
_MODE_KEY_BY_ELEMENT_KEY = {
    element_key: mode_key for mode_key, element_key in PLAY_MODE_ELEMENT_KEYS.items()
}


def _singer_name_from_content_desc(content_desc: Optional[str]) -> str:
    """首页歌手卡的 `content-desc` → 歌手名。

    文案形如「播放歌手: 张天赋的歌曲」，由 QQ Music 自己拼：中间那段是歌手名，
    两头是固定包装，拆掉就得到房间该显示的名字。

    拆不出来（文案变了、控件没给属性）时回 Unknown 而不是让异常冒到命令层：
    房名难看只是不好看，卡片照样能点出播放。
    """
    if not content_desc or SINGER_CONTENT_DESC_SEPARATOR not in content_desc:
        return UNKNOWN_SINGER_NAME
    name = content_desc.split(SINGER_CONTENT_DESC_SEPARATOR, 1)[1]
    return name.split(SINGER_CONTENT_DESC_SUFFIX)[0].strip() or UNKNOWN_SINGER_NAME


def favourite_filter_title(keyword: str) -> str:
    """收藏筛选关键字 → 房间标题（也是该歌单的广播名）。

    这个映射跟着「筛选」这个 UI 形态一起搬进驱动：只有驱动知道当前请求走的是筛选，
    命令层不该反过来替 UI 决定房间该叫什么。
    """
    return _FAVOURITE_FILTER_TITLES.get(keyword, keyword or FAVOURITES_DEFAULT_NAME)


@dataclass(frozen=True)
class _ModeSpec:
    """一种播放模式的声明式编排。

    `enter` 切前台并走到可操作的面，`trigger` 真正让音乐响起来，`collect` 读回
    UI 上观察到的事实，`restore` 决定播完后 QQ 音乐停在哪（单曲停在播放页，
    其余模式收干净）。各模式只声明这四步，顺序与善后由 `_PlaybackSession` 统一保证。
    """

    enter: Callable[["_PlaybackSession"], Optional[str]]
    trigger: Callable[["_PlaybackSession"], Optional[str]]
    collect: Callable[["_PlaybackSession"], PlaybackOutcome]
    restore: Callable[["_PlaybackSession"], None]
    failure: Callable[[Exception], str]


class _PlaybackSession:
    """一次播放的 UI 生命周期：trigger → collect → restore（保证执行）。

    `restore` 放在 finally 而不是各模式 happy path 的末尾：中途任何一步失败或
    抛异常都照样收尾，别让 QQ 音乐停在半路。单曲模式例外 —— 它停在播放页上，
    因为后续同步切回 Soul 时会自己 `switch_to_app`。

    `took_over` 记录 enter 是否真的把 QQ 音乐切到了前台：没切成功时前台还是
    Soul，善后一律不许按返回/回首页 —— 那会把房间界面点掉。
    """

    def __init__(
        self, driver: "QQMusicUIDriver", request: PlaybackRequest, spec: _ModeSpec
    ):
        self.handler = driver._handler
        self.logger = driver.logger
        self.request = request
        self.spec = spec
        # enter 阶段写入的中间状态；显式声明，避免动态挂载的字段在类型检查里不可见。
        self.took_over: bool = False
        self.playing_info: Optional[dict] = None
        self.count: Optional[int] = None
        self.variant: Optional[PlaybackVariant] = None
        self.play_search: Any = None
        self.title_element: Any = None
        self.topic_element: Any = None
        self.play_button: Any = None
        self.play_healing: Any = None
        self.shortcut_button: Any = None
        self.radar_nav: Any = None
        self.room_title: Optional[str] = None
        self.topic: Optional[str] = None
        self.station_name: Optional[str] = None
        self.playlist_name: Optional[str] = None
        self.subject: Optional[str] = None
        self.singer_name: Optional[str] = None
        self.album_title: Optional[str] = None
        self.album_artist: Optional[str] = None
        self.first_track: Optional[tuple] = None

    def run(self) -> PlaybackOutcome:
        try:
            error = self.spec.enter(self)
            if error is None:
                error = self.spec.trigger(self)
            if error is not None:
                return PlaybackOutcome.failed(error)
            return self.spec.collect(self)
        except Exception as exc:
            message = self.spec.failure(exc)
            self.logger.warning(message)
            return PlaybackOutcome.failed(message)
        finally:
            try:
                self.spec.restore(self)
            except Exception as exc:
                self.logger.warning(f"恢复 QQ 音乐界面失败: {exc}")


def _restore_home(session: _PlaybackSession) -> None:
    if not session.took_over:
        return
    session.handler.navigate_to_home()


def _split_guess_radio_channel(raw_title: Optional[str]) -> tuple[str, Optional[str]]:
    """将猜你喜欢电台卡片标题拆成 ``(房名, 话题)``（纯函数）。

    与 ``primary_topic()`` 保持一致：通用分隔符是带空格的 ``TOPIC_SEPARATOR``
    （``" - "``），头为房名、尾为话题；裸 ``-`` 可能是频道名/歌名本身
    （如 ``Lo-Fi 夜行电台``、``R&B 电台``），不得无脑按裸 ``-`` 拆分。

    已知特例：QQ 音乐猜你喜欢卡片将频道名与场景名拼在同一个 TextView 中
    （真机证据：``猜你喜欢-沉浸刷歌``，且 ``guess_topic`` 的 XPath
    ``../android.widget.TextView`` 命中自身），仅当文本以 ``config.yaml``
    锁定的已知前缀 ``"猜你喜欢-"`` 开头时才按该前缀拆出场景名。

    拿不到可靠切点时返回 ``(原样频道名, None)``，由调用方按 playlist 口径
    从队列首行 ``歌名 - 歌手`` 兜底提取话题。
    """
    text = (raw_title or "").strip()
    if not text:
        return "", None
    if TOPIC_SEPARATOR in text:
        head, tail = text.split(TOPIC_SEPARATOR, 1)
        head, tail = head.strip(), tail.strip()
        if head and tail:
            return head, tail
    known_prefix = f"{RADIO_GUESS_CHANNEL_PREFIX}-"
    if text.startswith(known_prefix):
        scene = text[len(known_prefix):].strip()
        if scene:
            return RADIO_GUESS_CHANNEL_PREFIX, scene
    return text, None


def _stay_on_player_page(session: _PlaybackSession) -> None:
    """单曲播完就停在播放页：回首页只是一次多步返回 + 等元素的往返。

    后续同步不依赖 QQ 音乐停在哪 —— 发公屏消息与恢复开麦都会自己
    `switch_to_app` 切回 Soul，下一次点歌也由 `query_music` 从当前页面导航。
    """


def _restore_back(session: _PlaybackSession) -> None:
    if not session.took_over:
        return
    session.handler.key_actions.press_back()


class QQMusicUIDriver(MusicUIDriverPort):
    """把 QQ Music 的 UI 编排关在端口后面。

    Args:
        handler: 已初始化的 `QQMusicHandler`。只读使用，不持有其生命周期 ——
            handler 由 `AppController` 负责构造与注册。
    """

    def __init__(
        self, handler, media_session=None, quality_checker=None, config=None, observability=None
    ):
        self._handler = handler
        self._media_session = media_session
        self._quality_checker = quality_checker
        self._config = config
        self._obs = observability
        self.logger = getattr(handler, "logger", None) or logging.getLogger(
            "QQMusicUIDriver"
        )

    def start_playback(self, request: PlaybackRequest) -> PlaybackOutcome:
        """按 `request.mode` 编排 QQ Music 的 UI 并返回观察到的结果。

        实现只读模式与查询词：请求者身份属于引擎的守护职责，不该出现在 UI 层
        （见 `MusicUIDriverPort.start_playback` 的约定）。
        """
        spec = self._mode_spec(request)
        if spec is None:
            if request.mode is PlaybackMode.RADIO:
                return PlaybackOutcome.failed(f"暂不支持的电台频道：{request.channel}")
            # 七种播放模式已全部交付（#421/#425/#431/#434/#437）。未实现就响亮失败 ——
            # 静默返回一个空的成功会让引擎去采纳一条房间里并不存在的歌单。
            return PlaybackOutcome.failed(f"暂不支持的播放模式：{request.mode.value}")
        return _PlaybackSession(self, request, spec).run()

    def _mode_spec(self, request: PlaybackRequest) -> Optional[_ModeSpec]:
        """把请求翻译成该模式的四步编排；不认识的模式/频道回 None。"""
        query = request.query or ""
        if request.mode is PlaybackMode.SONG:
            return _ModeSpec(
                self._song_enter,
                self._song_trigger,
                self._song_collect,
                _stay_on_player_page,
                lambda exc: f"Failed to query music: {query}: {exc}",
            )
        if request.mode is PlaybackMode.FAVORITES:
            return _ModeSpec(
                self._favourites_enter,
                self._favourites_trigger,
                self._favourites_collect,
                _restore_home,
                lambda exc: f"Failed to play favourites: {exc}",
            )
        if request.mode is PlaybackMode.RADAR:
            return _ModeSpec(
                self._radar_enter,
                self._radar_trigger,
                self._radar_collect,
                _restore_home,
                lambda exc: f"Failed to start radar: {exc}",
            )
        if request.mode is PlaybackMode.PLAYLIST:
            return _ModeSpec(
                self._playlist_enter,
                self._playlist_trigger,
                self._playlist_collect,
                _restore_home,
                lambda exc: f"Failed to play playlist: {query}: {exc}",
            )
        if request.mode is PlaybackMode.RADIO:
            channel = (request.channel or RADIO_DEFAULT_CHANNEL).strip().lower()
            spec = self._radio_specs(
                lambda exc: f"Failed to start radio {request.channel}: {exc}"
            ).get(channel)
            if spec is None:
                self.logger.warning(f"Unknown radio channel: {request.channel}")
            return spec
        if request.mode is PlaybackMode.SINGER:
            return _ModeSpec(
                self._singer_enter,
                self._singer_trigger,
                self._singer_collect,
                _restore_home,
                lambda exc: f"Failed to play singer: {query}: {exc}",
            )
        if request.mode is PlaybackMode.ALBUM:
            # 专辑详情页是盖在搜索结果上的一层：按一次返回就退回结果页，正好收掉；
            # 其余六种模式停在首页/收藏/电台这类顶层页，只有回首页才能收干净。
            return _ModeSpec(
                self._album_enter,
                self._album_trigger,
                self._album_collect,
                _restore_back,
                lambda exc: f"Failed to play album: {query}: {exc}",
            )
        return None

    def _song_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:play <query>` 的第一三步：查歌，让播放页自己弹出来。

        这里不再等待播放就绪：就绪校验属于引擎（`MusicManager.play()` 经
        `PlaybackMuting.guard` 轮询 MediaSession）。驱动再等一次只会把同一次
        等待变成两遍，并让「搜不到歌」这类快速失败也背上就绪超时的延迟。
        """
        playing_info = session.handler._prepare_music_playback(session.request.query)
        if not isinstance(playing_info, dict):
            return f"not found with query {session.request.query}"
        if "error" in playing_info:
            return playing_info["error"]
        # 走到这里说明 query_music 已切前台并搜到了结果，善后可以安全收尾。
        session.took_over = True
        session.playing_info = playing_info
        return None

    def _song_trigger(self, session: _PlaybackSession) -> Optional[str]:
        handler = session.handler
        song_element = handler.element_finder.wait_for_element_clickable("first_song")
        if not song_element:
            return "Failed to find first song"
        song_element.click()
        self.logger.info(f"Select first song for query: {session.request.query}")

        # 播放页会自动弹出：未收藏则自动收藏，否则下次点播搜不到这首歌
        handler.ensure_favorited_in_playing_page(timeout=10)

        # 老歌过滤要在播放刚起来时立刻判一次（与迁移前的命令层同一时机）。
        # 它会就地往曲目 dict 上补发行日期，因此必须在判定之后才读 extra。
        self._quality_check(session.playing_info)
        return None

    def _song_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        playing_info = session.playing_info
        return PlaybackOutcome.started(
            PlaybackTrack(
                song=playing_info.get("song", ""),
                singer=playing_info.get("singer", ""),
                album=playing_info.get("album", ""),
            ),
            extra=self._response_extra(playing_info),
        )

    @staticmethod
    def _response_extra(playing_info: dict) -> dict:
        """挑出老歌过滤补上的回复字段。

        只搬运确实拿到的值：空的发行日期会被 `command_manager` 的 `setdefault`
        填成 `""`，提前塞一个 None 反而会让模板渲染出字面量 "None"。
        """
        release_date = (playing_info.get("release_date") or "").strip()
        return {"release_date": release_date} if release_date else {}

    # ------------------------------------------------------------------
    # 收藏播放（#425）
    #
    # 收藏有三条 UI 通路：全部播放、筛选后播放、收藏内搜索后播放。三条共用
    # 「进收藏页 → 触发播放 → 读队列 → 回首页」的骨架，只有中间那一步不同 ——
    # 因此形态由 `PlaybackRequest.variant` 决定，骨架只写一遍。
    # ------------------------------------------------------------------

    def _favourites_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:fav` / `:play ""` —— 收藏的三种取法共用一条骨架。"""
        handler = session.handler
        request = session.request

        if not handler.key_actions.switch_to_app():
            return "Cannot switch to qq music"
        session.took_over = True
        self.logger.info("已切到 QQ 音乐，准备进入收藏页")

        entry_error = handler.open_favorites_entry()
        if entry_error:
            return entry_error.get("error") or "Cannot open favourites"

        session.variant = request.variant or PlaybackVariant.ALL
        session.count = None
        if session.variant is PlaybackVariant.SEARCH:
            # 搜索这条路自己点「全部播放」：它要的是搜索结果那一栏的按钮，
            # 而不是收藏页顶部的那个。
            return self._reveal_favourite_search(session)
        if session.variant is PlaybackVariant.FILTER:
            error, session.count = self._apply_favourite_filter(request.query or "")
            return error
        return None

    def _favourites_trigger(self, session: _PlaybackSession) -> Optional[str]:
        if session.variant is PlaybackVariant.SEARCH:
            session.play_search.click()
            self.logger.info("已播放收藏内的搜索结果")
            return None
        return self._click_play_all()

    def _favourites_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        request = session.request
        track = self._first_result_track()
        room_name = self._favourites_room_name(session.variant, request.query)
        playlist_text, first_line = self._read_queue(room_name)

        extra = {"playlist": playlist_text}
        if session.count is not None:
            extra["count"] = session.count
        return PlaybackOutcome.started(
            track,
            title=room_name,
            topic=self._favourites_topic(
                session.variant, request.query, first_line, track
            ),
            playlist=room_name,
            extra=extra,
        )

    def _find_play_all(self):
        """按兜底链认出「全部播放」按钮；认不出为 None。

        按钮形态随页面而变（TextView 文案 / ImageView 图标 / FrameLayout 描述），
        因此认按钮一律走 `PLAY_ALL_KEYS` 这条兜底链，而不是只认一种形态。
        """
        _, play_all = self._handler.element_finder.wait_for_any_element(PLAY_ALL_KEYS)
        return play_all

    def _click_play_all(self) -> Optional[str]:
        """点「全部播放」。返回错误说明；成功为 None。"""
        play_all = self._find_play_all()
        if not play_all:
            return "Cannot find play all button"
        play_all.click()
        self.logger.info("已点击「全部播放」")
        return None

    def _first_result_track(self) -> PlaybackTrack:
        """收藏列表首行的歌名/歌手。

        `result_item` 是一行的容器：第 0 个 TextView 是序号或操作按钮，第 1 个是歌名，
        第 2 个是歌手。行还没排版完就少于三个，此时当作读不到，让队列首行顶上。
        """
        result_item = self._handler.element_finder.try_find_element("result_item")
        if not result_item:
            return PlaybackTrack()
        text_views = result_item.find_elements(
            AppiumBy.CLASS_NAME, "android.widget.TextView"
        )
        if len(text_views) < 3:
            return PlaybackTrack()
        return PlaybackTrack(song=text_views[1].text, singer=text_views[2].text)

    @staticmethod
    def _favourites_room_name(
        variant: PlaybackVariant, query: Optional[str]
    ) -> str:
        """这一路收藏在房间里叫什么（同时也是要广播的歌单名）。"""
        if variant is PlaybackVariant.FILTER:
            return favourite_filter_title(query or "")
        if variant is PlaybackVariant.SEARCH:
            return query or FAVOURITES_DEFAULT_NAME
        return FAVOURITES_DEFAULT_NAME

    @staticmethod
    def _favourites_topic(
        variant: PlaybackVariant,
        query: Optional[str],
        first_line: Optional[str],
        track: PlaybackTrack,
    ) -> str:
        """房间话题 = 这次真正开始放的那首歌。

        收藏内搜索是「搜一批、播一批」，话题报歌名即可（迁移前的既有约定：行首的
        `歌名 - 歌手` 只取歌名）；全部播放与筛选则报队列首行，带上歌手更好认。
        """
        if variant is PlaybackVariant.SEARCH:
            if not first_line:
                return query or FAVOURITES_DEFAULT_NAME
            return first_line.split(" - ")[0].strip() or track.song
        return first_line or track.song

    def _apply_favourite_filter(self, keyword: str):
        """新版「筛选歌曲」页：点筛选 → 点关键字 → 点「确定（n首）」。

        Returns:
            `(错误说明, 命中首数)`；成功时错误为 None，首数读不到时为 None。
        """
        filter_favourite = self._handler.element_finder.wait_for_element_clickable(
            "filter_favourite"
        )
        if not filter_favourite:
            return "Cannot find filter button", None
        filter_favourite.click()
        self.logger.info("已打开收藏筛选")

        option = self._xpath_with_stale_retry(
            self._textview_text_xpath(keyword),
            f"Favourite filter option '{keyword}'",
            self._click_element,
        )
        if option is None:
            return f"找不到筛选项: {keyword}", None
        self.logger.info(f"已选择筛选项: {keyword}")

        # 等「确定（n首）」按新的命中数刷新出来再点。
        time.sleep(FAVOURITE_FILTER_SETTLE_SECONDS)

        confirm_text = []

        def _read_then_click(element):
            # 先读文案再点：点下去之后按钮文案可能就变了，首数就再也读不到。
            confirm_text.append((element.text or "").strip())
            element.click()
            return element

        confirm = self._xpath_with_stale_retry(
            FAVOURITE_CONFIRM_XPATH, "Favourite filter confirm button", _read_then_click
        )
        if confirm is None:
            return "Cannot find confirm button: 确定（xxx首）", None
        self.logger.info("已确认收藏筛选条件")

        # 确认后要退回收藏列表，等页面重排再读首行。
        time.sleep(FAVOURITE_CONFIRM_SETTLE_SECONDS)
        matched = FAVOURITE_COUNT_PATTERN.search(confirm_text[0]) if confirm_text else None
        return None, int(matched.group(1)) if matched else None

    def _reveal_favourite_search(self, session: _PlaybackSession) -> Optional[str]:
        """收藏页内搜索的前半段：滑出搜索框 → 粘关键字 → 找到结果栏的播放按钮。

        点这个按钮就是「播放」本身，留给 `trigger` 做。
        """
        handler = session.handler
        keyword = session.request.query or ""

        play_all = self._find_play_all()
        if not play_all:
            return "Cannot find play all button"

        # 搜索框藏在「全部播放」那一栏的下方：按它的高度往下滚一次才会露脸。
        location = play_all.location
        size = play_all.size
        center_x = int(location["x"] + size["width"] * 0.5)
        center_y = int(location["y"] + size["height"] * 0.5)
        handler.gesture_handler.swipe(
            center_x,
            center_y,
            center_x,
            center_y + max(60, int(size["height"])),
            duration_ms=260,
        )

        search_box = handler.element_finder.wait_for_element_clickable("search_box")
        if not search_box:
            return "Cannot find search box in favourites"
        search_box.click()

        if not handler.element_finder.wait_for_element("favourite_search"):
            return "Cannot find favourite search"

        handler.key_actions.set_clipboard_text(keyword)
        handler.key_actions.paste_text()
        self.logger.info(f"已在收藏内搜索: {keyword}")

        play_search = handler.element_finder.wait_for_element_clickable(
            "play_favourite_search"
        )
        if not play_search:
            return "Cannot find play_favourite_search button"
        session.play_search = play_search
        return None

    def _xpath_with_stale_retry(
        self,
        xpath: str,
        description: str,
        handle: Callable,
        timeout: int = 8,
        max_attempts: int = 3,
    ):
        """按 XPath 反复重新定位元素并交给 `handle` 处理，直到处理成功或超时。

        为什么必须重新定位而不是拿一个句柄点到底：筛选项与确认按钮点下去之后页面会
        重排，句柄随即变 stale，拿着旧句柄再点只会静默失败。`handle` 返回值即本方法
        返回值，调用方因此能同时拿到「点没点到」与「点上之后读到了什么」。

        Returns:
            `handle` 的返回值；元素始终找不到则返回 None。
        """
        deadline = time.time() + timeout
        stale_attempts = 0
        while time.time() < deadline:
            try:
                element = self._handler.driver.find_element(AppiumBy.XPATH, xpath)
                if not (element.is_displayed() and element.is_enabled()):
                    time.sleep(0.2)
                    continue
                return handle(element)
            except StaleElementReferenceException:
                stale_attempts += 1
                if stale_attempts >= max_attempts:
                    raise
                self.logger.warning(
                    f"{description} element stale before click, refinding "
                    f"({stale_attempts}/{max_attempts})"
                )
                time.sleep(0.2)
            except NoSuchElementException:
                time.sleep(0.2)
        return None

    @staticmethod
    def _click_element(element):
        """点掉元素并把它交还给调用方 —— `handle` 约定的返回形状。"""
        element.click()
        return element

    @staticmethod
    def _textview_text_xpath(text_value: str) -> str:
        """拼出 `android.widget.TextView[@text=...]` 的 XPath。

        关键字是用户原样输入的，可能带引号 —— 直接塞进双引号属性值会让整条 XPath
        语法失效，因此按 XPath 的转义规则换一种引号，实在都装不下才用 `concat`。
        """
        if '"' not in text_value:
            return f'//android.widget.TextView[@text="{text_value}"]'
        if "'" not in text_value:
            return f"//android.widget.TextView[@text='{text_value}']"
        parts = text_value.split('"')
        concat_parts = []
        for index, part in enumerate(parts):
            if part:
                concat_parts.append(f'"{part}"')
            if index != len(parts) - 1:
                concat_parts.append("'\"'")
        return f"//android.widget.TextView[@text=concat({', '.join(concat_parts)})]"

    # ------------------------------------------------------------------
    # 雷达电台（#425）
    # ------------------------------------------------------------------

    def _radar_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:play ?` —— 回首页、找到雷达入口。

        雷达是一路持续流，点进 `radar_nav` 就等于开了播，页面上没有「播放全部」
        可点，所以 `collect` 不再读队列 —— 读到的队列是电台的历史列表，不是这次
        要广播的歌单。
        """
        handler = session.handler
        if not handler.key_actions.switch_to_app():
            return "Cannot switch to qq music"
        session.took_over = True
        self.logger.info("已切到 QQ 音乐，准备打开雷达电台")

        handler.navigate_to_home()

        radar_nav = handler.element_finder.try_find_element("radar_nav", log=False)
        if not radar_nav:
            return "Cannot find radar_nav"
        session.radar_nav = radar_nav
        return None

    def _radar_trigger(self, session: _PlaybackSession) -> Optional[str]:
        session.radar_nav.click()
        self.logger.info("已进入雷达电台")
        return None

    def _radar_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        handler = session.handler
        song = handler.element_finder.wait_for_element_clickable("radar_song")
        singer = handler.element_finder.wait_for_element_clickable("radar_singer")
        song_text = song.text if song else "Unknown"
        singer_text = singer.text if singer else "Unknown"

        return PlaybackOutcome.started(
            PlaybackTrack(song=song_text, singer=singer_text),
            title=RADAR_ROOM_TITLE,
            topic=song_text,
        )

    # 电台播放（#431）
    # ------------------------------------------------------------------
    #
    # 五个频道共用「切到 QQ 音乐 → 回首页 → 认出一个频道入口 → 触发播放 →
    # 读队列」的骨架，差别只在首页上认哪个元素、播完之后房间话题取哪段文字。
    # 频道词表是命令行文法，归 `RadioCommand.RADIO_CHANNELS`；这里按
    # `PlaybackRequest.channel` 分派，遇到不认识的一律响亮失败 ——
    # 静默成功会让引擎去采纳一个房间里并不存在的电台。
    # ------------------------------------------------------------------

    def _radio_specs(self, failure: Callable[[Exception], str]) -> dict:
        """频道 → 该频道的四步编排。频道词表归命令层，这里只负责映射到编排。"""

        def spec(enter, trigger, collect):
            return _ModeSpec(enter, trigger, collect, _restore_home, failure)

        return {
            "guess": spec(
                self._guess_radio_enter,
                self._guess_radio_trigger,
                self._guess_radio_collect,
            ),
            "daily": spec(
                self._daily_radio_enter,
                self._daily_radio_trigger,
                self._daily_radio_collect,
            ),
            "collection": spec(
                self._collection_radio_enter,
                self._collection_radio_trigger,
                self._collection_radio_collect,
            ),
            "sleep": spec(
                self._sleep_radio_enter,
                self._sleep_radio_trigger,
                self._sleep_radio_collect,
            ),
            "radar": spec(
                self._radio_radar_enter,
                self._radio_radar_trigger,
                self._radio_radar_collect,
            ),
        }

    def _switch_to_qq_music_home(self, session: _PlaybackSession) -> Optional[str]:
        """切到 QQ 音乐并回首页。返回非 None 即为失败，调用方直接转交。"""
        handler = self._handler
        if not handler.key_actions.switch_to_app():
            self.logger.warning("Cannot switch to QQ Music for radio playback")
            return "Cannot switch to qq music"
        session.took_over = True
        if not handler.navigate_to_home():
            self.logger.warning("Failed to navigate to QQ Music home for radio playback")
            return "Failed to navigate to home in QQ Music"
        return None

    def _guess_radio_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:radio guess` —— 每日猜你喜欢：认频道卡片，起播留给 trigger。"""
        failure = self._switch_to_qq_music_home(session)
        if failure:
            return failure
        handler = session.handler

        title_element = handler.element_finder.wait_for_element_clickable("guess_title")
        topic_element = handler.element_finder.wait_for_element("guess_topic")
        if not title_element or not topic_element:
            return "Failed to locate guess like radio elements"
        session.title_element = title_element
        # 真机上 guess_topic 的 ../android.widget.TextView 命中 guess_title 自身；
        # 房名与场景话题统一从 title_element 文本经纯函数拆分，不再走裸 `-` 副标题拆法。
        session.room_title, session.topic = _split_guess_radio_channel(title_element.text)
        return None

    def _guess_radio_trigger(self, session: _PlaybackSession) -> Optional[str]:
        session.title_element.click()
        detail = f" (话题: {session.topic})" if session.topic else ""
        self.logger.info(f"已进入猜你喜欢电台: {session.room_title}{detail}")
        return None

    def _guess_radio_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        playlist_text, first_line = self._read_queue(session.room_title)
        topic = session.topic
        if not topic:
            topic = primary_topic(first_line)
            if topic:
                self.logger.info(
                    f"猜你喜欢频道名未包含场景切点 ({session.room_title})，"
                    f"话题兜底取队列首行歌名: {topic}"
                )
        return PlaybackOutcome.started(
            PlaybackTrack(song=topic or ""),
            title=session.room_title,
            topic=topic,
            playlist=session.room_title,
            extra={"playlist": playlist_text},
        )

    def _daily_radio_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:radio daily` —— 每日 30 首：认频道卡片，起播留给 trigger。"""
        failure = self._switch_to_qq_music_home(session)
        if failure:
            return failure
        handler = session.handler

        title_element = handler.element_finder.wait_for_element_clickable("daily_title")
        topic_element = handler.element_finder.wait_for_element("daily_topic")
        if not title_element or not topic_element:
            return "Failed to locate daily radio elements"
        session.title_element = title_element
        session.room_title = title_element.text or ""
        # 卡片上的频道标签只当兜底：队列读得到时话题以队列第一行为准 ——
        # 用户在房间里看到的是正在放的那首歌，不是频道名。
        session.topic = self._radio_subtitle_topic(topic_element.text)
        return None

    def _daily_radio_trigger(self, session: _PlaybackSession) -> Optional[str]:
        session.title_element.click()
        error = self._click_play_all()
        if error:
            return error
        self.logger.info(f"已进入每日 30 首电台: {session.room_title}")
        return None

    def _daily_radio_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        playlist_text, first_line = self._read_queue(session.room_title)
        topic = session.topic
        if first_line:
            topic = first_line.split(" - ")[0].strip() or topic
        return PlaybackOutcome.started(
            PlaybackTrack(song=topic or ""),
            title=session.room_title,
            topic=topic,
            playlist=session.room_title,
            extra={"playlist": playlist_text},
        )

    def _collection_radio_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:radio collection`（裸 `:radio`）—— 精选：认卡片与播放按钮。

        精选频道是一次性推荐的电台，播出来的那首是频道替房间挑的 —— 老歌就该换，
        而不是照播。这是全套命令里唯一一处「反复换推荐直到能播」的编排，因此
        老歌判定必须与别处逐字一致：这里不自己查发行日期，判定交给
        `MusicManager._is_old_song`（见 `_collection_candidate_is_old`）。
        """
        failure = self._switch_to_qq_music_home(session)
        if failure:
            return failure
        handler = session.handler

        state_key, state_element = handler.element_finder.wait_for_any_element(
            RADIO_COLLECTION_STATE_KEYS
        )
        if state_key == "pause_collection":
            # 正在播「精选」意味着频道不会因为点开卡片而换歌，只能先回首页让它换。
            self.logger.info("正在播放精选，刷新推荐")
            home_nav = handler.element_finder.wait_for_element_clickable("home_nav")
            if home_nav:
                home_nav.click()
            play_button = handler.element_finder.wait_for_element_clickable(
                "play_collection"
            )
        elif state_key == "play_collection":
            play_button = state_element
        else:
            return "Failed to find collection play button"
        if not play_button:
            return "Failed to find collection play button"

        title_element = handler.element_finder.wait_for_element_clickable(
            "collection_title"
        )
        topic_element = handler.element_finder.wait_for_element("collection_topic")
        if not title_element or not topic_element:
            return "Failed to locate collection radio elements"
        session.play_button = play_button
        session.topic_element = topic_element
        session.station_name = self._read_collection_station_name(title_element)
        return None

    def _collection_radio_trigger(self, session: _PlaybackSession) -> Optional[str]:
        budget = self._radio_refresh_budget()
        refresh_count = 0
        while True:
            candidate = self._read_collection_candidate(session.topic_element)
            if not candidate:
                return "Failed to read collection radio topic"
            if not self._collection_candidate_is_old(candidate):
                break
            if refresh_count >= budget:
                self.logger.warning(
                    f"精选推荐连换 {refresh_count} 次仍是老歌，照播: {candidate}"
                )
                break
            refresh_count += 1
            self.logger.info(
                f"精选推荐是老歌，换一首 ({refresh_count}/{budget}): {candidate}"
            )
            refreshed = self._refresh_collection_radio()
            if isinstance(refreshed, str):
                return refreshed
            session.play_button, session.topic_element = refreshed

        session.play_button.click()
        self.logger.info(f"已进入精选电台: {session.station_name}")
        return None

    def _collection_radio_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        station_name = session.station_name
        playlist_text, first_song = self._read_queue(station_name)
        song_name = first_song.split(" - ")[0].strip() if first_song else ""
        return PlaybackOutcome.started(
            PlaybackTrack(song=song_name),
            # 房名取队列第一首歌的歌名（与迁移前同一取值），话题取电台名。
            title=song_name or station_name,
            topic=station_name,
            playlist=station_name,
            extra={"playlist": playlist_text},
        )

    def _read_collection_station_name(self, title_element) -> str:
        """精选卡片的无障碍标题 → 电台上的一句频道名。

        `content-desc` 上挂着一串「频道名 + 「本期甄选」 + 控件说明」，直接拿整串
        当房名会把控件说明也喊出来，因此按控件说明与书名号裁掉尾巴。

        注意读取走的是 **QQ Music handler** 的 `element_finder`：迁移前这里借的是
        Soul handler 的 finder 去问一个 QQ Music 的控件，两者没有任何关系 ——
        换过来之后这条路径才真正属于它操作的 UI。
        """
        raw = self._handler.element_finder.try_get_attribute(
            title_element, "content-desc"
        ) or "Unknown"
        for splitter in ("音频按钮", "「"):
            if splitter in raw:
                raw = raw.split(splitter)[0 if splitter == "音频按钮" else 1]
        if "」" in raw:
            raw = raw.split("」")[0]
        return raw

    def _read_collection_candidate(self, topic_element) -> Optional[str]:
        """读精选推荐的歌名；元素失效时重新找，最多三次。

        频道会自己在首页刷新卡片，topic 控件随时可能变成失效引用；直接读会让一次
        纯 UI 时序抖动变成整条电台的失败。
        """
        for attempt in range(1, RADIO_STALE_RETRIES + 1):
            try:
                return self._radio_subtitle_topic(topic_element.text)
            except StaleElementReferenceException:
                self.logger.warning(
                    "Radio collection topic element stale, refinding topic "
                    f"({attempt}/{RADIO_STALE_RETRIES})"
                )
                topic_element = self._handler.element_finder.wait_for_element(
                    "collection_topic"
                )
                if not topic_element:
                    return None
        return None

    def _refresh_collection_radio(self):
        """换一首精选推荐：回首页 → 重新认播放按钮与推荐歌名。

        Returns:
            `(播放按钮, 推荐歌名元素)`；任何一步认不出来则返回错误说明，由调用方
            直接转交。
        """
        handler = self._handler
        home_nav = handler.element_finder.wait_for_element_clickable("home_nav")
        if not home_nav:
            return "Failed to find home navigation while refreshing radio"
        home_nav.click()

        play_button = handler.element_finder.wait_for_element_clickable(
            "play_collection"
        )
        if not play_button:
            return "Failed to find collection play button after refresh"
        topic_element = handler.element_finder.wait_for_element("collection_topic")
        if not topic_element:
            return "Failed to locate collection radio topic after refresh"
        return play_button, topic_element

    def _radio_refresh_budget(self) -> int:
        """精选推荐最多换几次。配置缺失或非法时退回既有默认 5 次。"""
        config = self._config
        if config is None:
            controller = getattr(self._handler, "controller", None)
            config = getattr(controller, "config", None) if controller is not None else None
        filter_config = config.maybe_section("old_song_filter") if config is not None else None
        try:
            return int(filter_config.value("radio_max_refreshes", 5)) if filter_config else 5
        except (TypeError, ValueError):
            return 5

    def _collection_candidate_is_old(self, candidate: str) -> bool:
        """精选推荐算不算老歌 —— 判定归注入的质量检查器，这里不再实现一遍。"""
        if self._quality_checker is None:
            return False
        return bool(self._quality_checker._is_old_song(candidate))

    @staticmethod
    def _radio_subtitle_topic(raw_topic: Optional[str]) -> Optional[str]:
        """电台卡片副标题 → 话题文案。

        **刻意不等于 `PlaylistSession.primary_topic()`**：那边按 `" - "` 拆，因为
        队列行「歌名 - 歌手」里的分隔符必须原样保留，裸连字符是 Lo-Fi 之类歌名的
        组成部分；而电台卡片上那行副标题本身就是「题材 - 年代」的写法，分隔符就是
        一个裸的 `-`。两套约定各有道理（`primary_topic` 的 docstring 专门警告过别
        混用），因此这里沿用电台自己的拆法，不为了统一而统一。
        """
        if not raw_topic:
            return None
        parts = [segment.strip() for segment in raw_topic.split("-") if segment.strip()]
        if not parts:
            return raw_topic.strip() or None
        return parts[0]

    def _sleep_radio_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:radio sleep` —— 音乐疗愈：首页标签要横向滑到「疗愈」才看得见。"""
        failure = self._switch_to_qq_music_home(session)
        if failure:
            return failure
        handler = session.handler

        _, healing_tab, _ = handler.gesture_handler.scroll_container_until_element(
            "home_tab_label",
            "home_tab_strip",
            "left",
            "text",
            RADIO_HEALING_TAB_LABEL,
            max_swipes=RADIO_HEALING_MAX_SWIPES,
        )
        if not healing_tab:
            return f"Failed to scroll home tabs to {RADIO_HEALING_TAB_LABEL} column"
        healing_tab.click()
        self.logger.info("Clicked 疗愈 tab after scrolling home tab strip")

        play_healing = handler.element_finder.wait_for_element_clickable(
            "play_healing"
        )
        if not play_healing:
            return "Failed to find healing play button"
        session.play_healing = play_healing
        return None

    def _sleep_radio_trigger(self, session: _PlaybackSession) -> Optional[str]:
        session.play_healing.click()
        return None

    def _sleep_radio_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        playlist_text, first_song = self._read_queue(RADIO_HEALING_ROOM_NAME)
        return PlaybackOutcome.started(
            PlaybackTrack(song=(first_song or "").split(" - ")[0].strip()),
            title=RADIO_HEALING_ROOM_NAME,
            topic=first_song,
            playlist=RADIO_HEALING_ROOM_NAME,
            extra={"playlist": playlist_text},
        )

    def _radio_radar_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:radio radar` —— 雷达电台：点进频道就等于开了播。

        与 `:play ?`（`PlaybackMode.RADAR`）是同一屏 UI，但语义不同：这里是房间主动
        开的一个电台，要连队列一起广播；那里是 QQ Music 的常驻雷达流量。因此本编排
        读队列（队列文本即这次广播的歌单），而 `PlaybackMode.RADAR` 刻意不读 ——
        它读到的是电台的历史列表，不是这次要广播的东西。
        """
        failure = self._switch_to_qq_music_home(session)
        if failure:
            return failure
        radar_nav = session.handler.element_finder.try_find_element(
            "radar_nav", log=False
        )
        if not radar_nav:
            return "Cannot find radar_nav"
        session.radar_nav = radar_nav
        return None

    def _radio_radar_trigger(self, session: _PlaybackSession) -> Optional[str]:
        session.radar_nav.click()
        self.logger.info("Clicked radar navigation button")
        return None

    def _radio_radar_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        finder = session.handler.element_finder
        key, element = finder.wait_for_any_element(
            RADAR_PAGE_READY_KEYS, timeout=RADAR_PAGE_READY_TIMEOUT, quiet=True
        )
        if key not in ("radar_song", "radar_singer") or not element:
            evidence = self._record_radar_timeout_evidence(session)
            self.logger.warning(
                f"Radar page did not become ready within {RADAR_PAGE_READY_TIMEOUT}s: "
                f"neither radar_song nor radar_singer appeared; evidence: {evidence}"
            )
            return PlaybackOutcome.failed(
                "Failed to locate radar song or singer elements"
            )

        # 页面已就绪：先到的那个直接复用，缺失的那个再按同一预算等它渲染出来。
        song_element = (
            element
            if key == "radar_song"
            else finder.wait_for_element_clickable(
                "radar_song", timeout=RADAR_PAGE_READY_TIMEOUT
            )
        )
        singer_element = (
            element
            if key == "radar_singer"
            else finder.wait_for_element_clickable(
                "radar_singer", timeout=RADAR_PAGE_READY_TIMEOUT
            )
        )
        if not song_element or not singer_element:
            self.logger.warning(
                "Radar page rendered one element but the other did not appear within "
                f"{RADAR_PAGE_READY_TIMEOUT}s"
            )
            return PlaybackOutcome.failed(
                "Failed to locate radar song or singer elements"
            )

        song = song_element.text or ""
        singer = singer_element.text or ""
        playlist_text, _ = self._read_queue(RADIO_RADAR_ROOM_NAME)
        return PlaybackOutcome.started(
            PlaybackTrack(song=song, singer=singer),
            title=RADIO_RADAR_ROOM_NAME,
            topic=song,
            playlist=RADIO_RADAR_ROOM_NAME,
            extra={"playlist": playlist_text},
        )

    def _record_radar_timeout_evidence(self, session: _PlaybackSession) -> str:
        """雷达页超时留现场：日志记 page_source 摘要，完整 XML 落到 run artifacts。"""
        driver = session.handler.driver
        if driver is None:
            return "page_source unavailable (no driver)"
        try:
            page_source = driver.page_source or ""
        except Exception as exc:
            return f"page_source read failed: {exc}"
        if not page_source:
            return "page_source empty"
        summary = self._radar_page_source_summary(page_source)
        if self._obs is not None:
            try:
                path = self._obs.paths().run_dir / "radar_timeout_page_source.xml"
                path.write_text(page_source, encoding="utf-8")
                self._obs.emit(
                    "artifact.page_source",
                    ctx={"path": str(path), "reason": "radio_radar_timeout"},
                )
                summary = f"{summary}, saved={path}"
            except Exception as exc:
                summary = f"{summary}, save failed: {exc}"
        return summary

    @staticmethod
    def _radar_page_source_summary(page_source: str) -> str:
        package_match = re.search(r'package="([^"]+)"', page_source)
        package = package_match.group(1) if package_match else "unknown"
        labels = []
        for match in re.finditer(r'(?:text|content-desc)="([^"]+)"', page_source):
            label = match.group(1).strip()
            if label and label not in labels:
                labels.append(label[:24])
            if len(labels) >= 8:
                break
        markers = ", ".join(
            f"{name}={name in page_source}"
            for name in ("bottom_action_btn_comment_btn", "刷歌")
        )
        return (
            f"package={package}, bytes={len(page_source)}, {markers}, "
            f"labels={labels}"
        )

    # 歌单播放（#434）
    # ------------------------------------------------------------------

    def _playlist_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:playlist <query>` 的第一半：搜歌单 → 点开卡片 → 读卡片与首行。

        与单曲点播不同，这条编排的产物是**一个列表**而不是一首歌：房间标题与话题
        来自歌单卡片上的名字（`PlaylistParser` 按 `｜`/方括号/破折号…的优先级拆
        成主副标题），完整歌单名写进 `current_playlist_name`，而给用户看的回复是
        点完「播放全部」之后队列里真正的歌。

        这里同样不等播放就绪 —— 那件事归引擎（`MusicManager.play()` 经
        `PlaybackMuting.guard` 轮询 MediaSession）。
        """
        handler = session.handler
        query = session.request.query

        if not handler.query_music(query):
            self.logger.warning("Failed to query music in playlist")
            return "Failed to query music playlist"
        session.took_over = True

        if not self._select_category_tab("playlist"):
            self.logger.warning("Failed to find playlist tab")
            return "Failed to find playlist tab"
        self.logger.info("Selected playlist tab")

        result_key, result = handler.element_finder.wait_for_any_element(
            PLAYLIST_RESULT_KEYS
        )
        if not result_key or result_key == "not_found" or not result:
            self.logger.warning(f"Failed to find playlist result with query {query}")
            return f"Failed to find playlist with query {query}"

        # 歌单名先整份留住：解析只用来切房名/话题，写进房间的「当前歌单」必须是
        # 卡片上的原文，拆过之后就再也拼不回去了。
        # 读文案必须在点击之前 —— 点开卡片会跳歌单详情页，跳页之后这张搜索结果卡片
        # 就过期了，过期后再读会抛 StaleElementReferenceException，整条歌单播放跟着
        # 失败。专辑那条路一直读在点击之前，因此它一次都没失败过。
        playlist_name = result.text or ""

        result.click()
        self.logger.info("Selected playlist result")

        subject, topic = PlaylistParser().parse_playlist_name(playlist_name)
        song_name, singer_name = self._read_first_track()

        # 解析不出主标题时退回详情页的歌手列：宁可让房间显示一句歌手，
        # 也不要留下一个空标题 —— 空标题会让房间沿用上一首歌单的房名。
        if not subject:
            self.logger.warning("Failed to parse playlist name")
            subject = singer_name

        session.playlist_name = playlist_name
        session.subject = subject
        session.topic = topic
        session.first_track = (song_name, singer_name)
        return None

    def _playlist_trigger(self, session: _PlaybackSession) -> Optional[str]:
        return self._click_play_all()

    def _playlist_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        song_name, singer_name = session.first_track
        playlist_text, first_line = self._read_queue(session.playlist_name)

        # 话题兜底依次落到详情页第一行、播放队列首行。详情页那一次是点完卡片
        # 在页面跳转中抢读的，随时可能静默落空；播放已经开始，队列首行才是这一
        # 次切歌实际放出来的第一行。两档都空时 `adopt` 会整个跳过 `set_topic`
        # —— 房间沿用旧话题、连 next topic 都不排，必须如实留下一条 warning。
        topic = session.topic or song_name or (first_line or "")
        if not topic:
            self.logger.warning(
                f"歌单话题无从解析，房间将沿用旧话题: {session.playlist_name}"
            )

        return PlaybackOutcome.started(
            PlaybackTrack(song=song_name, singer=singer_name),
            title=session.subject,
            topic=topic,
            playlist=session.playlist_name,
            extra={"playlist": playlist_text},
        )

    def _read_first_track(self) -> tuple:
        """读歌单详情页第一行的（歌名, 歌手）。

        两者都是可有可无的兜底来源，因此这一段任何一步读不出来都退化成空串，
        不让一个可选的补充信息变成整条歌单播放的失败。

        Returns:
            `(歌名, 歌手)`，任一读不到时该位为空串。
        """
        try:
            item = self._handler.element_finder.try_find_element("result_item")
            if not item:
                return "", ""
            rows = item.find_elements(AppiumBy.CLASS_NAME, LINEAR_LAYOUT_CLASS)
            if not rows:
                return "", ""
            song = self._read_cell_text(rows[0])
            singer = self._read_cell_text(rows[1]) if len(rows) > 1 else ""
            return song, singer
        except Exception as exc:
            self.logger.warning(f"读取歌单第一行失败: {exc}")
            return "", ""

    @staticmethod
    def _read_cell_text(row) -> str:
        """取一列里的文字；列内没有 TextView 时如实回空串。"""
        try:
            cell = row.find_element(AppiumBy.CLASS_NAME, TEXT_VIEW_CLASS)
            return (cell.text or "").strip()
        except Exception:
            return ""

    def _read_queue(self, fallback: str) -> tuple:
        """读起播后的播放队列，回 `(队列文本, 队列首行)`。

        读不到队列不是失败：歌已经在放了，把失败报给用户会让人以为歌没响。因此
        退回 `fallback`，并按 warning 记一笔（与迁移前命令层的同一时刻、同一兜底）。
        `get_playlist_info()` 自己抛异常时同样降级 —— 已经响起的歌不该被收回去。

        Args:
            fallback: 队列读不出来时改用的名字。

        Returns:
            `(队列文本或兜底值, 队列首行)`；读不到队列时首行为 None。
        """
        try:
            playlist_text, first_line, error = get_playlist_text_and_first_song(
                self._handler.get_playlist_info()
            )
        except Exception as exc:
            playlist_text, first_line, error = None, None, str(exc)
        if error:
            self.logger.warning(f"播放已开始但读不到歌单: {error}")
            return fallback, None
        return playlist_text, first_line

    def _select_category_tab(self, tab_name: str) -> bool:
        """切到搜索结果的分类页。"""
        try:
            return bool(self._handler.select_tab(tab_name))
        except Exception as exc:
            logging.getLogger("QQMusicUIDriver").warning(f"切换{tab_name}分类失败: {exc}")
            return False

    # ------------------------------------------------------------------
    # 歌手播放（#437）
    #
    # 歌手有两条差别很大的 UI 通路：首页上那张「播放歌手: X 的歌曲」的卡点一下
    # 就等于播他全部；页面上没有那张卡时才退回分类页，点开歌手再点「播放全部」。
    # 两条通路的产物相同（一个歌手的歌单），因此骨架只写一遍。
    # ------------------------------------------------------------------

    def _singer_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:singer <query>`：查歌手，认首页快捷键或分类页那条路。"""
        query = session.request.query
        from_key = session.handler.query_music(query)
        if not from_key:
            self.logger.warning(f"Failed to query singer {query}")
            return f"Failed to query singer {query}"
        session.took_over = True

        shortcut = self._singer_shortcut(from_key)
        if shortcut is not None:
            # 快捷键本身就是「播放」：点击留给 trigger。
            session.shortcut_button, session.singer_name = shortcut
            return None

        error, singer_name = self._singer_from_tab(query)
        if error:
            return error
        session.shortcut_button = None
        session.singer_name = singer_name
        return None

    def _singer_trigger(self, session: _PlaybackSession) -> Optional[str]:
        if session.shortcut_button is not None:
            session.shortcut_button.click()
            self.logger.info(
                f"已通过首页快捷键开始播放歌手: {session.singer_name}"
            )
            return None
        return self._click_play_all()

    def _singer_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        # 先读曲目再读队列：读队列要拉起播放队列面板，面板盖住列表之后
        # `result_item` 就找不到了。
        song, singer = self._read_first_track()
        queue_text, first_line = self._read_queue(session.singer_name)

        return PlaybackOutcome.started(
            PlaybackTrack(song=song, singer=singer),
            title=session.singer_name,
            # 队列首行形如「歌名 - 歌手」，`PlaylistSession` 按 " - " 取歌名做话题。
            topic=first_line or session.singer_name,
            playlist=session.singer_name,
            extra={"playlist": queue_text},
        )

    def _singer_shortcut(self, from_key: Optional[str]):
        """首页上的歌手快捷键。返回 None 表示这条捷径走不通，该走分类页。

        只在 `query_music` 从首页进搜索时才试：那张卡只在首页上，从搜索框进去的
        搜索结果页根本没有它，硬找只会白等一次超时。

        Returns:
            `(可点的快捷键元素, 歌手名)`；页面上没有快捷键时为 None。
        """
        if from_key != "home_nav":
            return None

        finder = self._handler.element_finder
        key, _ = finder.wait_for_any_element(SINGER_SHORTCUT_KEYS, timeout=5)
        if not key or key == "not_found":
            return None

        shortcut = finder.try_find_element("play_singer_1")
        if shortcut is not None:
            # 新版卡片把歌手名写在 content-desc 里，点之前先读出来当房名。
            content_desc = finder.try_get_attribute(shortcut, "content-desc")
            return shortcut, _singer_name_from_content_desc(content_desc)

        # 老版本只有一张没有文案的按钮，歌手名在旁边另一个控件上。
        legacy = finder.try_find_element("play_singer")
        if legacy is not None:
            name_element = finder.try_find_element("singer_name")
            name = (name_element.text or "").strip() if name_element else ""
            return legacy, name or UNKNOWN_SINGER_NAME
        return None

    def _singer_from_tab(self, query: str) -> tuple:
        """分类页那条路的前半段：切歌手 tab → 点开歌手。

        「播放全部」由 `_singer_trigger` 统一点，与收藏/歌单/专辑共用同一个 helper。

        Returns:
            `(错误说明, 歌手名)`；成功时错误为 None。
        """
        if not self._select_category_tab("singer"):
            self.logger.warning(f"Failed to select singer tab with query {query}")
            return f"not found singer with query {query}", UNKNOWN_SINGER_NAME

        key, element = self._handler.element_finder.wait_for_any_element(
            SINGER_RESULT_KEYS
        )
        if not key or key == "not_found" or not element:
            self.logger.warning(f"not found singer with query {query}")
            return f"not found singer with query {query}", UNKNOWN_SINGER_NAME

        # 歌手名必须在点击之前读走：点开卡片会跳歌手详情页，跳页之后这张分类页
        # 结果卡片就过期了，过期后再读会抛 StaleElementReferenceException，整条
        # 歌手播放跟着失败。
        singer_name = (element.text or "").strip() or UNKNOWN_SINGER_NAME
        element.click()
        self.logger.info(f"已点开歌手: {singer_name}")
        return None, singer_name

    # ------------------------------------------------------------------
    # 专辑播放（#437）
    # ------------------------------------------------------------------

    def _album_enter(self, session: _PlaybackSession) -> Optional[str]:
        """`:album <query>`：搜专辑 → 切分类 → 点开专辑卡。"""
        handler = session.handler
        query = self._album_query(session.request.query)
        if not query:
            return "Failed to get playback info"

        if not handler.query_music(query):
            self.logger.warning(f"Failed to query album with query {query}")
            return "Failed to query album"
        session.took_over = True

        if not self._select_category_tab("album"):
            self.logger.warning(f"Failed to select album tab with query {query}")
            return "Failed to select album tab"

        key, _ = handler.element_finder.wait_for_any_element(ALBUM_RESULT_KEYS)
        if not key or key == "not_found":
            self.logger.warning(f"Not found album result with query {query}")
            return f"Failed to find album result with query {query}"

        card = self._album_card()
        if card is None:
            return "Failed to find album result"
        album_name, album_singer = card
        # 房名/话题/歌单名都用文案，不用控件本身 —— 控件会被页面重排带走。
        session.album_title = (album_name.text or "").strip()
        session.album_artist = (album_singer.text or "").strip()

        album_name.click()
        self.logger.info(f"已点开专辑: {session.album_title}")
        return None

    def _album_trigger(self, session: _PlaybackSession) -> Optional[str]:
        return self._click_play_all()

    def _album_collect(self, session: _PlaybackSession) -> PlaybackOutcome:
        song, singer = self._read_first_track()
        # 读队列之前先取曲目：队列面板会盖住专辑的歌曲列表。
        room_playlist = f"{session.album_artist} - {session.album_title}"
        queue_text, _ = self._read_queue(room_playlist)

        return PlaybackOutcome.started(
            PlaybackTrack(
                song=song, singer=singer, album=session.album_title
            ),
            title=session.album_artist,
            topic=session.album_title,
            playlist=room_playlist,
            extra={"playlist": queue_text},
        )

    def _album_query(self, query: str) -> str:
        """`:album` 不带参数 = 播「现在这首所在的专辑」。

        查询词由当前播放的「歌名 歌手 专辑」拼出来。三样都要带上：QQ Music 的专辑
        检索认得专辑名，可同名专辑不少，只给专辑名容易选错碟。读不到当前播放就
        返回空串，让调用方如实报失败，而不是拿一个空查询词去搜。
        """
        if query:
            return query
        if self._media_session is None:
            self.logger.warning("没有正在播放的歌曲，无法推断要播哪张专辑")
            return ""
        try:
            info = self._media_session.get_playback_info()
        except Exception as exc:
            self.logger.warning(f"读取当前播放信息失败: {exc}")
            return ""
        if not info:
            self.logger.warning("没有正在播放的歌曲，无法推断要播哪张专辑")
            return ""
        return " ".join(
            str(info.get(field) or "").strip()
            for field in ("song", "singer", "album")
        ).strip()

    def _album_card(self):
        """专辑结果的头两行：`(专辑名控件, 专辑歌手控件)`。

        `album_result` 一次返回整页的 TextView，**至少两行才算一张排版完的卡片**
        （第一行专辑名、第二行歌手）。少于两行说明卡片还没排好：此时点下去点开的
        可能不是那张碟，而房名也会缺歌手。宁可如实报失败，也不拿半张卡片拼房间。

        Returns:
            `(专辑名控件, 歌手控件)`；行数不足时为 None。
        """
        rows = self._handler.element_finder.find_elements("album_result")
        if len(rows) < 2:
            self.logger.warning(f"专辑卡只有 {len(rows)} 行，判定为未排版完")
            return None
        return rows[0], rows[1]

    # ------------------------------------------------------------------
    # 播放模式切换（#423）
    # ------------------------------------------------------------------

    def set_play_mode(self, target_mode: str) -> PlayModeOutcome:
        """切到 `target_mode` 并返回播放页上真正点亮的那一档。

        参数归一化与「已经在目标模式就别动 UI」的短路都在
        `MusicManager.set_play_mode()` 里；这里只负责播放页的实际动作。
        """
        try:
            return self._switch_play_mode(target_mode)
        except Exception as exc:
            # 端口约定：UI 层失败一律以返回值汇报。让异常冲出这里，
            # 调用方只会看到一个没有本地化说明的 AttributeError。
            self.logger.warning(f"切换播放模式失败: {target_mode}: {exc}")
            return PlayModeOutcome.failed(f"切换模式失败: {exc}")

    def _switch_play_mode(self, target_mode: str) -> PlayModeOutcome:
        handler = self._handler
        entry = ensure_player_page(handler, logger=self.logger)
        if not entry.ok:
            return PlayModeOutcome.failed(entry.error)

        observed = entry.mode_key
        self._note_play_mode(observed, reason="mode_ui_detect")

        if observed == target_mode:
            return PlayModeOutcome.switched(target_mode, already_target=True)

        element_key = PLAY_MODE_ELEMENT_KEYS[target_mode]
        mode_keys = list(PLAY_MODE_ELEMENT_KEYS.values())

        # 最多点两次：模式按钮的第一次点击有时落在切页动画上，没切过去。
        # 每次点击后都重读播放页 —— 只有重读才知道到底切没切，不能凭「点了就当成了」。
        for attempt in range(2):
            if not handler.gesture_handler.click_element_at(entry.element):
                self.logger.warning(
                    f"切换播放模式第 {attempt + 1} 次点击未生效，继续重试"
                )
            else:
                found_key, found_element = handler.element_finder.wait_for_any_element(mode_keys)
                if not found_key or not found_element:
                    self.logger.warning("切换后未找到播放模式元素，继续重试")
                else:
                    observed = _MODE_KEY_BY_ELEMENT_KEY.get(found_key, "unknown")
                    self._note_play_mode(observed, reason="mode_ui_detect_after_click")
                    if observed == target_mode:
                        return PlayModeOutcome.switched(target_mode)

        return PlayModeOutcome.failed(
            f"FAIL: 无法切换到目标模式，请检查播放状态"
            f"（target={PLAY_MODE_NAMES.get(target_mode, target_mode)}, "
            f"actual={PLAY_MODE_NAMES.get(observed, observed)}）",
            mode=observed,
        )

    def _note_play_mode(self, mode_key: str, reason: str) -> None:
        """把播放页上观察到的模式写回 handler 缓存；写失败不该阻断切换本身。"""
        if not mode_key or mode_key == "unknown":
            return
        note = getattr(self._handler, "note_play_mode", None)
        if note is not None:
            note(mode_key, reason)
        else:
            setattr(self._handler, "play_mode_key", mode_key)

    # ------------------------------------------------------------------
    # 伴奏开关（#427）
    # ------------------------------------------------------------------

    def set_accompaniment(self, enable: bool) -> AccompanimentOutcome:
        """把伴唱开关拨到 `enable`，返回播放页上最终的开合状态。

        参数归一化在 `MusicManager.set_accompaniment()` 里；这里只负责播放页上的
        实际动作。两条 UI 通路 —— 播放页上直接有开关，或 K歌入口只在「更多」菜单
        里、得滚动着找 —— 都关在这一个端口方法后面，调用方看到的是同一个结果。
        """
        try:
            return self._switch_accompaniment(enable)
        except Exception as exc:
            # 端口约定：UI 层失败一律以返回值汇报。
            self.logger.warning(f"切换伴奏模式失败: {enable}: {exc}")
            return AccompanimentOutcome.failed(f"切换伴奏模式失败: {exc}")

    def _switch_accompaniment(self, enable: bool) -> AccompanimentOutcome:
        handler = self._handler
        entry = ensure_player_page(
            handler,
            logger=self.logger,
            on_page_keys=ACCOMPANIMENT_ON_PAGE_KEYS,
            no_music_error=NO_PLAYING_MUSIC_ACCOMPANIMENT_ERROR,
        )
        if not entry.ok:
            return AccompanimentOutcome.failed(entry.error)

        if entry.element_key == ACCOMPANIMENT_MORE_ENTRY_KEY:
            return self._toggle_accompaniment_via_menu(entry.element, enable)
        return self._toggle_accompaniment_direct(entry.element_key, entry.element, enable)

    def _toggle_accompaniment_direct(
        self, element_key: str, element, enable: bool
    ) -> AccompanimentOutcome:
        """播放页上直接显示伴唱状态：点那行文案即切换。

        Args:
            element_key: 认出的那个文案 key（`accompaniment_text_on`/`_off`），
                当前开关状态就由它决定。
            element: 该文案元素，点它即切换。
            enable: 目标状态。

        Returns:
            `AccompanimentOutcome.switched(enable)`；本来就是目标状态时
            `already_target=True` 且一个点击都不发生。
        """
        current = element_key == ACCOMPANIMENT_TEXT_ON_KEY
        if current == enable:
            # 页上本来就是这个状态：不点，也不留「切换成功」的痕迹。
            return AccompanimentOutcome.switched(current, already_target=True)

        if not self._handler.gesture_handler.click_element_at(element):
            return AccompanimentOutcome.failed(
                f"Failed to {'enable' if enable else 'disable'} accompaniment mode",
                enabled=current,
            )
        self.logger.info(f"{'Enabled' if enable else 'Disabled'} accompaniment mode")
        return AccompanimentOutcome.switched(enable)

    def _toggle_accompaniment_via_menu(self, more_entry, enable: bool) -> AccompanimentOutcome:
        """K歌入口只在「更多」菜单里：进菜单、滚动找到菜单项、点开、再拨开关。

        这一条通路比页上直接开关多三步导航，元素 key 全部来自
        `config.yaml` 的 `qq_music.elements`（本模块只出现 key、不出现 XPath）。
        """
        handler = self._handler

        # K歌入口整体灰掉说明伴奏模式压根没被激活，此时无从开关。
        switch = handler.element_finder.try_find_element(ACCOMPANIMENT_SWITCH_KEY)
        if switch is not None and switch.get_attribute("enabled") == "false":
            return AccompanimentOutcome.failed(ACCOMPANIMENT_DISABLED_ERROR)

        self.logger.info("找到伴奏更多菜单入口，进入伴奏设置")
        if not handler.gesture_handler.click_element_at(more_entry):
            return AccompanimentOutcome.failed("Failed to click accompaniment switch")

        # 菜单项在滚动列表里未必露脸，滚到它为止。
        _, menu_item, _ = handler.gesture_handler.scroll_container_until_element(
            ACCOMPANIMENT_MENU_KEY, ACCOMPANIMENT_MENU_CONTAINER_KEY
        )
        if menu_item is None:
            return AccompanimentOutcome.failed("Failed to find accompaniment menu")
        menu_item.click()
        self.logger.info("已点开伴奏菜单")

        state_key, state_button = handler.element_finder.wait_for_any_element(
            list(ACCOMPANIMENT_STATE_KEYS)
        )
        if not state_button:
            return AccompanimentOutcome.failed("Failed to find accompaniment menu")

        current = state_key == "accompaniment_button_on"
        if current != enable:
            if not handler.gesture_handler.click_element_at(state_button):
                return AccompanimentOutcome.failed(
                    "Failed to toggle accompaniment state", enabled=current
                )
            self.logger.info(
                f"Toggled accompaniment state to {'on' if enable else 'off'}"
            )
        # 菜单是盖在播放页上的弹层：不按返回键会一直挡着后面的 UI。
        handler.key_actions.press_back()

        return AccompanimentOutcome.switched(enable, already_target=current == enable)

    # ------------------------------------------------------------------
    # 歌词查询（#430）
    # ------------------------------------------------------------------

    def query_lyrics(self, query: str) -> LyricsOutcome:
        """查 `query` 的歌词原文。

        刻意**不**复用 `ensure_player_page()`：那是播放页的进入仪式（按返回键 +
        认 `playing_bar`/模式按钮），而歌词走的是搜索结果的分类页，按返回键只会
        退回上一页；「现在没在放歌」对按搜索取歌词也不是前提。歌词只需要
        「切前台」这一个公共前置动作。
        """
        try:
            return self._query_lyrics(query)
        except Exception as exc:
            self.logger.warning(f"查询歌词失败: {query}: {exc}")
            return LyricsOutcome.failed(f"Failed to query lyrics: {exc}")

    def _query_lyrics(self, query: str) -> LyricsOutcome:
        handler = self._handler
        if not handler.key_actions.switch_to_app():
            return LyricsOutcome.failed("Failed to switch to music app")

        if not handler.query_music(query):
            return LyricsOutcome.failed(f'Failed to find song matching "{query}"')

        if not self._select_category_tab("lyrics"):
            return LyricsOutcome.failed("Failed to select lyrics tab")

        # 切 tab 后页面要重排，等分类结果稳定再读歌词
        time.sleep(LYRICS_TAB_SETTLE_SECONDS)

        key, element = handler.element_finder.wait_for_any_element(["lyrics_text", "not_found"])
        if not key or key == "not_found" or not element:
            return LyricsOutcome.failed(f'No lyrics found for "{query}"')

        element.click()
        return LyricsOutcome.found(unescape(element.text or ""))

    def _quality_check(self, playing_info: dict) -> None:
        """把解析出的曲目交给老歌过滤；失败不应阻断播放本身。"""
        if self._quality_checker is None:
            return
        try:
            self._quality_checker.handle_song_quality_check(playing_info)
        except Exception as exc:
            self.logger.warning(f"歌曲质量检查失败: {exc}")

