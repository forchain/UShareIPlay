from ushareiplay.adapters.inbound.chat.base_command import BaseCommand


class NextCommand(BaseCommand):
    """点歌到「下一首播放」，交给 `PlayNext` 用例。"""

    def __init__(self, controller):
        super().__init__(controller)
        # DispatchCommand 失败后会重试同一个 message_info：回执只发一次。
        self._acknowledged_message = None

    async def do_process(self, message_info, parameters):
        query = " ".join(parameters)
        if message_info is not self._acknowledged_message:
            self._acknowledged_message = message_info
            action = f"添加 {query} 到待播列表" if query else "切到下一首"
            self.message_dispatch.send_screen_message(
                f"正在{action} @{message_info.nickname}",
                silent=message_info.silent,
            )
        return self.controller.play_next.execute(message_info.nickname, query)
