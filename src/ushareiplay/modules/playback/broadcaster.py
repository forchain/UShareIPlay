import logging
import traceback
from typing import Optional


class PlaybackBroadcaster:
    """播放信息缓存、质量检查与广播发送。"""

    def __init__(
        self,
        handler=None,
        playlist_session=None,
        *,
        music_manager=None,
        messenger=None,
        config=None,
        logger=None,
    ):
        self._soul_handler = handler
        self._logger = logger or getattr(handler, "logger", None)
        self._music_manager = music_manager
        self._playlist_session = playlist_session
        self._playback_info_cache: Optional[dict] = None  # 播放信息缓存
        self._last_playback_info = None  # 上次的播放信息，用于检测变化
        self._message_dispatch = messenger
        self._config = config

    @property
    def handler(self):
        return self.soul_handler

    @property
    def logger(self):
        """获取 logger 实例"""
        if self._logger is None:
            self._logger = getattr(self._soul_handler, "logger", None) or logging.getLogger("ushareiplay.modules.playback.broadcaster")
        return self._logger

    @property
    def soul_handler(self):
        return self._soul_handler

    @property
    def music_manager(self):
        return self._music_manager

    @property
    def message_dispatch(self):
        return self._message_dispatch

    def update_playback_info_cache(self):
        """
        更新播放信息缓存
        获取播放信息并更新缓存
        """
        try:
            # 获取播放信息
            info = self.music_manager.get_playback_info()
            if not isinstance(info, dict):
                # driver 恢复失败时 get_current_song_info() 由装饰器返回 None；
                # 写已知错误缓存，避免对 None 赋值的 TypeError/Traceback。
                self._playback_info_cache = {
                    'error': 'Failed to get playback info',
                    'song': 'Unknown',
                    'singer': 'Unknown',
                    'album': 'Unknown',
                    'state': None
                }
                return
            # ignore state
            info['state'] = None
            self._playback_info_cache = info
        except Exception as e:
            self.logger.error(f"Error updating playback info cache: {traceback.format_exc()}")
            # 即使出错也更新缓存，避免缓存过期
            self._playback_info_cache = {
                'error': str(e),
                'song': 'Unknown',
                'singer': 'Unknown',
                'album': 'Unknown',
                'state': None
            }

    def get_playback_info_cache(self) -> Optional[dict]:
        """
        获取播放信息缓存

        Returns:
            Optional[dict]: 播放信息，如果缓存未初始化则返回 None
        """
        return self._playback_info_cache

    def ensure_cached_release_date(self) -> Optional[dict]:
        info = self.get_playback_info_cache()
        if info is None or "error" in info:
            return info
        if info.get("release_date"):
            return info

        try:
            self.music_manager.ensure_release_date(info)
        except Exception:
            self.logger.warning(f"Failed to ensure cached release date: {traceback.format_exc()}")
        return info

    def _format_playback_message(self, info: dict) -> str:
        message = f"{info['song']} - {info['singer']} • {info['album']}"
        release_date = info.get("release_date")
        if release_date:
            message = f"{message} {release_date}"
        return message

    def send_playing_message(self):
        info = self.get_playback_info_cache()
        if info is None:
            return

        # 只有在歌曲信息发生变化时才处理
        # 检查歌曲信息是否有效
        if 'error' not in info and all(key in info for key in ['song', 'singer', 'album']):

            # 检查是否需要跳过低质量歌曲
            song_skipped = self.music_manager.handle_song_quality_check(info)

            # 只有在没有跳过歌曲的情况下才发送播放消息
            if not song_skipped:
                playback_message = self._format_playback_message(info)
                # 检查是否开启了广播
                # 运行时 self._config / self.soul_handler.config 是 soul 段视图，
                # 广播开关就在这一段里。
                cfg = self._config if self._config is not None else self.soul_handler.config
                broadcast_enabled = cfg.value('broadcast_playing_info', True)
                if not broadcast_enabled:
                    self.logger.info(f'Hidden "{playback_message}"')
                    return

                self.message_dispatch.send_screen_message(playback_message)
        else:
            # 如果歌曲信息无效，记录错误但不中断监控
            if 'error' in info:
                if info.get('session_lost', False):
                    self.logger.warning("Appium session lost, skipping music monitoring temporarily")
                    # 可以在这里添加重新连接逻辑
                else:
                    self.logger.warning(f"Failed to get song info: {info['error']}")
            else:
                self.logger.warning("Song info missing required keys")

    def update(self):
        """
        更新播放信息，检测变化并处理
        这个方法会在主循环中被调用
        """
        try:
            # 从缓存获取播放信息
            info = self.get_playback_info_cache()
            if info is None:
                return

            # 只比较播放信息的关键字段（song, singer, album），避免因为额外字段（如 online_users）导致误判
            current_playback_key = (
                info.get('song'),
                info.get('singer'),
                info.get('album')
            ) if info else None

            last_playback_key = None
            if self._last_playback_info:
                # 如果 _last_playback_info 包含额外字段，只提取基本播放信息进行比较
                last_playback_key = (
                    self._last_playback_info.get('song'),
                    self._last_playback_info.get('singer'),
                    self._last_playback_info.get('album')
                )

            # 检查歌曲信息是否变化（只比较关键字段）
            if current_playback_key != last_playback_key:
                # 记录是否是第一次初始化
                is_first_init = last_playback_key is None
                # 只保存基本播放信息，不包含额外字段
                self._last_playback_info = info.copy() if info else None

                # 第一次初始化时不广播，避免启动时刷屏
                if not is_first_init:
                    # 非首次的曲目切换消费一次 Next Queue 待播计数；读取失败不是
                    # 曲目切换，不能侵蚀计数。
                    if 'error' not in info and self._playlist_session is not None:
                        self._playlist_session.consume_track()
                    self.send_playing_message()

        except Exception:
            self.logger.error(f"Error in playback broadcaster update: {traceback.format_exc()}")
