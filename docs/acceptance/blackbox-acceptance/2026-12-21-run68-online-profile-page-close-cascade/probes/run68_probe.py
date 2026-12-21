"""run68 黑盒验收差分探针（baseline 213c92b vs candidate 6f44b91）。

只通过 OnlineDrawerDriverPort / OnlineDrawer 公开入口驱动：
  OnlineDrawer.close_profile_card() / SoulOnlineDrawerDriver.dismiss_profile_card()
替身 DOM 按 2026-12-21 真机 page_source 的形态建模：
  - 资料页在屏：sender_nickname + profile_page_actions（底栏），无任何 ivClose/iv_close；
  - 抽屉在资料页后面：online_users + online_users_close/close_button（ivClose）。
四个场景：
  AC-FIX-ALREADY-ADMIN-CLOSE : 资料页在屏（无页内关闭键）→ 收尾后资料页与抽屉都关闭
  AC-FIX-NO-MARKER           : 资料页在屏但缺底栏判据 → 拒绝按返回（press_backs=0）
  AC-FIX-IDEMPOTENT          : 房间（无资料页）→ 幂等 True，不按返回不点击
  AC-FIX-BACK-STICKS         : 按返回后资料页仍在 → 如实 False，不盲按第二次
"""

import asyncio
import json
import sys

from ushareiplay.adapters.outbound.appium.soul.online_drawer_driver import SoulOnlineDrawerDriver
from ushareiplay.modules.room.use_cases import OnlineDrawer


class StubLogger:
    def __init__(self):
        self.warnings = []
        self.infos = []

    def warning(self, msg):
        self.warnings.append(str(msg))

    def info(self, msg):
        self.infos.append(str(msg))

    def debug(self, msg):
        pass


class StubEl:
    def __init__(self, screen, kind):
        self.screen = screen
        self.kind = kind

    def is_displayed(self):
        return True

    def click(self):
        self.screen.clicks.append(self.kind)
        if self.kind in ("online_users_close", "close_button", "close_button_1"):
            self.screen.drawer_open = False


class StubFinder:
    """替身 DOM：按真机可见层级回答查询，绝不返回资料页上不存在的关闭键。"""

    def __init__(self, screen):
        self.screen = screen

    def try_find_element(self, key, log=False):
        s = self.screen
        s.lookups.append(key)
        if key == "online_users" and s.drawer_open:
            return StubEl(s, key)
        if key == "sender_nickname" and s.card_open:
            return StubEl(s, key)
        if key == "profile_page_actions" and s.card_open and s.has_marker:
            return StubEl(s, key)
        if key in ("online_users_close", "close_button") and s.drawer_open and not s.card_open:
            return StubEl(s, key)
        return None

    def wait_for_element_clickable(self, key, timeout=1.5):
        self.screen.waits.append((key, timeout))
        return self.try_find_element(key, log=False)

    def wait_for_element_disappear(self, key, timeout=10, poll_frequency=0.1):
        s = self.screen
        if key == "sender_nickname" and s.card_open and not s.card_sticks:
            s.card_open = False
        if key in ("online_users_close", "close_button", "close_button_1"):
            return not s.drawer_open
        return not (key == "sender_nickname" and s.card_open)


class StubKeyActions:
    def __init__(self, screen):
        self.screen = screen

    def press_back(self):
        s = self.screen
        s.backs += 1
        if not s.card_sticks:
            s.card_open = False


class StubGesture:
    def __init__(self, screen):
        self.screen = screen

    def click_element_at(self, element, y_ratio=None):
        self.screen.journal.append(("gesture_click", getattr(element, "kind", "?")))
        element.click()
        return True


class StubHandler:
    def __init__(self, screen):
        self.screen = screen
        self.logger = StubLogger()
        self.element_finder = StubFinder(screen)
        self.key_actions = StubKeyActions(screen)
        self.gesture_handler = StubGesture(screen)


class Screen:
    def __init__(self, *, card_open, drawer_open, has_marker=True, card_sticks=False):
        self.card_open = card_open
        self.drawer_open = drawer_open
        self.has_marker = has_marker
        self.card_sticks = card_sticks
        self.backs = 0
        self.clicks = []
        self.lookups = []
        self.waits = []
        self.journal = []

    def snapshot(self):
        return {
            "card_open": self.card_open,
            "drawer_open": self.drawer_open,
            "press_backs": self.backs,
            "close_key_clicks": list(self.clicks),
            "wait_keys": [k for k, _ in self.waits],
            "journal": list(self.journal),
        }


async def run_case(name, screen, via_drawer=True):
    handler = StubHandler(screen)
    driver = SoulOnlineDrawerDriver(handler)
    if via_drawer:
        drawer = OnlineDrawer(drawer=driver, logger=handler.logger)
        result = await drawer.close_profile_card()
    else:
        result = await driver.dismiss_profile_card()
    return {
        "case": name,
        "result": result,
        "state": screen.snapshot(),
        "warnings": handler.logger.warnings,
        "infos": handler.logger.infos,
    }


async def main():
    out = {"module": SoulOnlineDrawerDriver.__module__, "file": sys.modules[SoulOnlineDrawerDriver.__module__].__file__}
    cases = []
    # 1) 09:56 真机形态：整页资料页在屏（无关闭键），抽屉仍在后面；close_profile_card 收尾
    cases.append(await run_case(
        "AC-FIX-ALREADY-ADMIN-CLOSE",
        Screen(card_open=True, drawer_open=True, has_marker=True),
    ))
    # 2) 资料页在屏但缺底栏判据：绝不能盲按返回
    cases.append(await run_case(
        "AC-FIX-NO-MARKER",
        Screen(card_open=True, drawer_open=True, has_marker=False),
    ))
    # 3) 不在资料页（房间）：幂等 True，不按返回不点击
    cases.append(await run_case(
        "AC-FIX-IDEMPOTENT",
        Screen(card_open=False, drawer_open=False, has_marker=False),
    ))
    # 4) 按返回后资料页仍在：单次尝试只按一次，如实 False
    cases.append(await run_case(
        "AC-FIX-BACK-STICKS",
        Screen(card_open=True, drawer_open=True, has_marker=True, card_sticks=True),
        via_drawer=False,
    ))
    out["cases"] = cases
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
