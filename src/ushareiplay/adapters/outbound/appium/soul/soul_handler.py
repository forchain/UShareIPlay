import logging
import time

from ushareiplay.adapters.outbound.appium.app_handler import AppHandler
from ushareiplay.modules.shared.results import operator_deferred_result


class SoulHandler(AppHandler):
    # 抢麦后就座动画/界面刷新的等待上限（秒）
    SEAT_SETTLE_TIMEOUT = 3.0

    def __init__(self, driver, config, controller, *, logger=None):
        logging.getLogger('SoulHandler').debug("SoulHandler.__init__ 开始")
        super().__init__(driver, config, controller, logger=logger)
        self.logger.debug("SoulHandler AppHandler 初始化完成")
        self.previous_message_ids = set()  # Store previous element IDs
        self.party_id = None
        self.last_content = None  # Last message content
        self.second_last_content = None  # Second last message content
        self.logger.debug("SoulHandler.__init__ 完成")

    def is_chat_window_open(self) -> bool:
        """检查聊天输入窗口是否打开/可见。

        当 input_box (cn.soulapp.android:id/etInputView) 在界面呈现时，
        表示聊天窗口处于打开状态。
        """
        input_box = self.element_finder.try_find_element('input_box', log=False)
        if not input_box:
            return False
        try:
            return bool(input_box.is_displayed())
        except Exception:
            return False

    def ensure_chat_window_closed(
        self, timeout: float = 1.0, max_back_attempts: int = 2
    ) -> bool:
        """确保聊天输入窗口已被关闭，恢复至房间主界面。

        输入消息后，若聊天窗口未正常关闭会遮挡公屏消息并阻塞后续消息检测。
        1. 若聊天窗口当前处于打开状态，首先尝试常规 UI 操作（点击输入框外部空白区域）；
        2. 动态等待输入框消失（wait_for_element_disappear）；
        3. 若仍未消失，以 press_back() 作为保底兜底（最多尝试 max_back_attempts 次，分别针对软键盘与输入弹窗）；
        4. 确认输入框彻底不可见后返回 True。

        每次都以实时查询判定窗口是否打开（不信任发送前的旧 WebElement：
        发送后它可能已失效，误判为关闭会把聊天窗留在屏上）。
        """
        if not self.is_chat_window_open():
            return True

        self.logger.info("Chat window is open, attempting to close it")

        target_box = self.element_finder.try_find_element('input_box', log=False)
        if target_box:
            try:
                self.gesture_handler.click_element_at(
                    target_box, x_ratio=0.5, y_ratio=0, y_offset=-200
                )
            except Exception as e:
                self.logger.debug(f"Failed to click outside input box: {e}")

        if hasattr(self.element_finder, 'wait_for_element_disappear'):
            if self.element_finder.wait_for_element_disappear('input_box', timeout=timeout, poll_frequency=0.1):
                self.logger.info("Chat window closed successfully via click outside")
                return True

        for attempt in range(max_back_attempts):
            if not self.is_chat_window_open():
                break
            self.logger.warning(
                f"Input box still visible after click outside, pressing back to close chat window (attempt {attempt + 1}/{max_back_attempts})"
            )
            self.key_actions.press_back()
            if hasattr(self.element_finder, 'wait_for_element_disappear'):
                if self.element_finder.wait_for_element_disappear('input_box', timeout=timeout, poll_frequency=0.1):
                    self.logger.info(f"Chat window closed successfully via press_back (attempt {attempt + 1})")
                    return True

        closed = not self.is_chat_window_open()
        if not closed:
            self.logger.error("Failed to close chat window after click and press_back attempts")
        return closed

    def _verify_input_box_content(
        self, input_box, message: str, timeout: float = 0.5, poll_frequency: float = 0.05
    ) -> bool:
        """检查输入框中是否已成功输入待发送的消息内容。

        如果输入框内容为空、仅为默认占位提示（如'输入新消息'）、
        或未包含待发送消息，则判定为输入失败。
        """
        target = message.strip()
        if not target:
            return True

        placeholder = "输入新消息"
        end_time = time.time() + timeout

        while True:
            text = ""
            try:
                if hasattr(self.element_finder, "get_element_text"):
                    text = self.element_finder.get_element_text(input_box) or ""
                if not text and hasattr(input_box, "text"):
                    text = getattr(input_box, "text", "") or ""
                if not text and hasattr(self.element_finder, "try_get_attribute"):
                    text = self.element_finder.try_get_attribute(input_box, "text") or ""
                elif not text and hasattr(input_box, "get_attribute"):
                    text = input_box.get_attribute("text") or ""
            except Exception:
                refetched = self.element_finder.try_find_element('input_box', log=False)
                if refetched:
                    input_box = refetched

            text = text.strip()
            # 排除空文本与默认占位符提示（除非发送的原本就是占位符）
            if text and (target == placeholder or text != placeholder):
                if target in text:
                    return True

            if time.time() >= end_time:
                break
            time.sleep(poll_frequency)

        return False

    def send_message(self, message):
        """Send a room message through the low-level Soul UI primitive.

        Business code should use ``MessageDispatch`` so routing and suppression
        are applied consistently.
        """

        controller = self.controller
        if controller is not None:
            runtime_input = controller.runtime_input
            if runtime_input is not None and runtime_input.has_pending_input():
                return operator_deferred_result()

        self.key_actions.switch_to_app()

        # 暂停期间 UI 等待会主动返回 None（`!stop` 的语义）。那不是「找不到
        # 输入框」，别把它打成 ERROR。
        if self.element_finder.is_interrupted():
            return {'error': 'runtime paused, message not sent'}

        # 预防性检查：若聊天窗口已打开，先将其关闭以保证 input_box_entry 能被正常定位
        if self.is_chat_window_open():
            self.logger.warning("Chat window was already open at start of send_message, closing it first")
            self.ensure_chat_window_closed()

        # Click on the input box entry first
        input_box_entry = self.element_finder.wait_for_element_clickable('input_box_entry')
        if not input_box_entry:
            # 席板/资料卡/抽屉覆盖或房间转场时入口会短暂不在屏上（run61 23:25:03）。
            # 暂停期等待返回 None 是主动跳过，不是「找不到输入框」。
            if self.element_finder.is_interrupted():
                return {'error': 'runtime paused, message not sent'}
            self.ensure_chat_window_closed()
            input_box_entry = self.element_finder.wait_for_element_clickable('input_box_entry')
        if not input_box_entry:
            self.logger.warning('cannot find input box entry after one retry, message not sent')
            return {'error': 'cannot find input box entry, might be in loading'}
        go_back = self.element_finder.try_find_element('go_back_1', log=False)
        if go_back:
            go_back.click()
            self.logger.error("Clicked go back button, might be in chat screen")
            return {'error': 'cannot find input box entry, might be in chat screen'}
        input_box_entry.click()
        # self.logger.info("Clicked input box entry")

        # Now find and interact with the actual input box
        input_box = self.element_finder.wait_for_element_clickable('input_box')
        if not input_box:
            self.logger.error(f'cannot find input box, might be in chat screen')
            self.ensure_chat_window_closed()
            return {
                'error': 'Failed to find input box',
            }

        try:
            if len(message) > 0:
                max_input_attempts = 2
                input_success = False

                for attempt in range(max_input_attempts):
                    if attempt > 0:
                        self.logger.warning(
                            f"Retrying message input (attempt {attempt + 1}/{max_input_attempts}): {message}"
                        )
                        try:
                            input_box.click()
                        except Exception:
                            refetched = self.element_finder.try_find_element('input_box', log=False)
                            if refetched:
                                input_box = refetched
                        try:
                            input_box.clear()
                        except Exception:
                            pass

                    try:
                        input_box.send_keys(message)
                        self.logger.info(f"Entered message (attempt {attempt + 1}): {message}")
                    except Exception as e:
                        self.logger.warning(f"Error sending keys on attempt {attempt + 1}: {e}")

                    if self._verify_input_box_content(input_box, message):
                        input_success = True
                        break

                if not input_success:
                    self.logger.error(
                        f"Failed to enter message into input box after {max_input_attempts} attempts. Closing input window immediately."
                    )
                    self.ensure_chat_window_closed()
                    return {
                        'error': 'Failed to input message into input box',
                    }

                # click send button
                send_button = self.element_finder.wait_for_element_clickable('button_send', timeout=3)
                if not send_button:
                    self.logger.error(f'cannot find send button')
                    return {
                        'error': 'Failed to find send button',
                    }

                send_button.click()
                # self.logger.info("Clicked send button")
        finally:
            self.ensure_chat_window_closed()

    def grab_mic_and_confirm(self):
        """Wait for the grab mic button and confirm the action"""
        try:
            # Wait for the grab mic button to be clickable
            grab_mic_button = self.element_finder.wait_for_element_clickable('grab_mic')
            grab_mic_button.click()

            # Wait for the confirmation dialog to appear
            confirm_button = self.element_finder.wait_for_element_clickable('confirm_mic')
            confirm_button.click()

        except Exception as e:
            self.logger.error(f"Error grabbing mic: {str(e)}")

    def is_on_seat(self) -> bool:
        """是否已在麦位：界面出现上麦/抢麦入口即表示尚未就座。"""
        return self.element_finder.try_find_element('grab_mic', log=False) is None

    def ensure_on_seat(self) -> bool:
        """确保账号已在麦位；未上麦时先抢麦并等待就座。

        开麦前必须先就座：不在麦位时界面只提供抢麦入口，直接点击开麦按钮
        会失败或抛错。

        Returns:
            bool: True 表示当前已在麦位（含本次抢麦成功），False 表示未能就座
        """
        if self.is_on_seat():
            return True

        self.logger.info("Not on seat, grabbing mic to take a seat")
        self.grab_mic_and_confirm()
        seated = self.element_finder.wait_for_element_disappear(
            'grab_mic', timeout=self.SEAT_SETTLE_TIMEOUT
        )
        if not seated:
            self.logger.error("Failed to grab mic: still not seated")
        return seated

    # 麦克风状态与开关不在本类：见 SoulMicControl.state()/set_active()/ensure_active()
    # （ADR-0007 的接缝）。本类只保留麦位 UI 动作：is_on_seat / ensure_on_seat /
    # grab_mic_and_confirm。
