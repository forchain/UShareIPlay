import traceback
from collections import deque

from ushareiplay.core.command_silence import is_command_silent
from ushareiplay.modules.shared.ports import RoomMessenger
from ushareiplay.modules.shared.results import is_operator_deferred


class MessageDispatch(RoomMessenger):
    """Route outbound chat messages through one observable application seam."""

    #: How many of the bot's own room messages stay remembered as its own.
    #: A command's echo comes back within seconds, so a short memory is enough —
    #: and it keeps a user who happens to type the very same line from being
    #: swallowed as an echo.
    OWN_MESSAGE_MEMORY = 50

    def __init__(self, handler=None, user_manager=None):
        self._handler = handler
        self._user_manager = user_manager
        self._runtime = None
        self._own_messages: deque[str] = deque(maxlen=self.OWN_MESSAGE_MEMORY)
        # 操作员让位期间没能发出的公屏消息：只延迟，不丢失，输入清空后按序补发。
        self._pending: list[tuple[str, bool]] = []

    def configure_runtime(self, runtime):
        self._runtime = runtime
        controller = getattr(runtime, "controller", None)
        handler = getattr(controller, "soul_handler", None)
        if handler is not None:
            self._handler = handler

    def bind_handler(self, handler):
        """Bind the active Soul handler for callers constructed outside runtime setup."""
        if handler is not None:
            self._handler = handler
        return self

    @property
    def handler(self):
        return self._handler

    @property
    def user_manager(self):
        if self._user_manager is None and self._runtime is not None:
            controller = getattr(self._runtime, "controller", None)
            if controller is not None:
                self._user_manager = getattr(controller, "user_profile_actions", None)
        return self._user_manager

    def _emit(self, event, ctx):
        if self._runtime is None:
            return
        try:
            self._runtime.emit(event, ctx=ctx)
        except Exception:
            pass

    def send_screen_message(self, message: str, silent: bool = False):
        """Send a room message unless the current command suppresses screen output."""
        if silent or is_command_silent():
            try:
                self.handler.logger.info(f"Silent command suppressed screen message: {message}")
            except Exception:
                pass
            self._emit(
                "message.dispatch.suppressed",
                {"channel": "screen", "message_len": len(message)},
            )
            return None

        try:
            result = self.handler.send_message(message)
        except Exception:
            self._emit(
                "message.dispatch.screen",
                {"message_len": len(message), "sent": False},
            )
            raise
        if is_operator_deferred(result):
            # 让位期间只延迟：缓冲起来，输入清空后由 flush_pending 按序补发。
            self._pending.append((message, silent))
            self._emit(
                "message.dispatch.screen",
                {"message_len": len(message), "sent": False, "deferred": True},
            )
            return result
        sent = not isinstance(result, dict) or "error" not in result
        if sent:
            # 记住自己发出去的原文：App 会把这条气泡记在被 @ 的用户名下，
            # 扫回来时只有正文能认出它是我们自己说的。
            self._own_messages.append(message.strip())
        self._emit(
            "message.dispatch.screen",
            {"message_len": len(message), "sent": sent},
        )
        return result

    def flush_pending(self) -> int:
        """补发让位期间积压的公屏消息；仍在让位的消息会重新入队。

        返回本次成功发出的条数。只应在操作员输入已清空时调用，保证每条消息
        恰好补发一次（不丢不重）。
        """
        if not self._pending:
            return 0
        pending, self._pending = self._pending, []
        delivered = 0
        for message, silent in pending:
            result = self.send_screen_message(message, silent=silent)
            if not is_operator_deferred(result):
                delivered += 1
        return delivered

    def is_own_message(self, text: str) -> bool:
        """True when *text* is a room message this bot sent itself.

        The Soul app files the bot's own bubble under the mentioned user's name,
        so the scanner hands the bot's own words back as if that user had said
        them. Matching against what this process sent is what tells the two
        apart.
        """
        return (text or "").strip() in self._own_messages

    async def send_private_message(self, nickname: str, message: str) -> bool:
        """Send a private reply and record its outcome without logging its contents."""
        try:
            sent = await self.user_manager.send_private_message_to_user(nickname, message)
            if not sent:
                self.handler.logger.warning(f"Private reply dropped for {nickname}: send failed")
            self._emit(
                "message.dispatch.private",
                {"nickname": nickname, "message_len": len(message), "sent": bool(sent)},
            )
            return bool(sent)
        except Exception:
            try:
                self.handler.logger.error(
                    f"Private reply failed for {nickname}: {traceback.format_exc()}"
                )
            except Exception:
                pass
            self._emit(
                "message.dispatch.private",
                {"nickname": nickname, "message_len": len(message), "sent": False},
            )
            return False

    async def send_for_message_info(self, message_info, response: str, silent: bool = False):
        """Route command output according to the requester's private-reply preference."""
        if not response:
            return None
        if getattr(message_info, "private_reply", False):
            # 私聊要经抽屉会话进出，因此这条分支是异步的（#435）；公屏那条仍是同步的。
            return await self.send_private_message(message_info.nickname, response)
        return self.send_screen_message(response, silent=silent)
