"""
群主「上麦」邀请弹窗自动接受事件处理器。

同一个弹窗只点一次「接受」，弹窗消失后复位状态，等待下一次邀请。
"""

__event__ = "MicInviteAcceptEvent"
__elements__ = ["mic_invite_dialog"]

from ushareiplay.adapters.inbound.ui_events.base_event import BaseEvent


class MicInviteAcceptEvent(BaseEvent):
    """上麦邀请弹窗事件处理器。"""

    def __init__(self, handler, runtime=None):
        super().__init__(handler, runtime=runtime)
        self._handled = False

    async def handle(self, key: str, element_wrapper) -> bool:
        if self._handled or not self.handler.config.value("auto_accept_mic_invite", True):
            return False
        if self.is_ui_busy():
            return False

        self._handled = True
        async with self.ui_session("mic_invite_accept"):
            button = self.handler.element_finder.wait_for_element_clickable(
                "mic_invite_accept", timeout=2
            )
            if not button:
                self.logger.warning("上麦邀请弹窗的「接受」按钮不可点击，跳过本次邀请")
                return False
            button.click()
            self.logger.info("已接受群主的上麦邀请")
            return True

    async def on_element_absent(self, key: str):
        if key == "mic_invite_dialog":
            self._handled = False
