"""
房主「上座」邀请弹窗自动接受事件处理器。

同一个弹窗只点一次「同意」，弹窗消失后复位状态，等待下一次邀请。
"""

__event__ = "SeatInviteAcceptEvent"
__elements__ = ["seat_invite_dialog"]

from ushareiplay.adapters.inbound.ui_events.base_event import BaseEvent


class SeatInviteAcceptEvent(BaseEvent):
    """上座邀请弹窗事件处理器。"""

    def __init__(self, handler, runtime=None):
        super().__init__(handler, runtime=runtime)
        self._handled = False

    async def handle(self, key: str, element_wrapper) -> bool:
        if self._handled or not self.handler.config.value("auto_accept_seat_invite", True):
            return False
        if self.is_ui_busy():
            return False

        self._handled = True
        async with self.ui_session("seat_invite_accept"):
            button = self.handler.element_finder.wait_for_element_clickable(
                "seat_invite_agree", timeout=2
            )
            if not button:
                self.logger.warning("上座邀请弹窗的「同意」按钮不可点击，跳过本次邀请")
                return False
            button.click()
            self.logger.info("已接受房主的上座邀请")
            return True

    async def on_element_absent(self, key: str):
        if key == "seat_invite_dialog":
            self._handled = False
