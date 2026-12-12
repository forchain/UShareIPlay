"""分身（别名）与主账号（canonical）两套命名域的一致性规则测试。

Soul UI 只暴露当前在房间里可见的名字（分身名），而 DB 侧 `UserDAO.get_or_create`
会把任何名字解析成主账号名。以用户名作参数的命令（:seat / :admin / :gift / :level /
:focus 钩子等）必须遵守同一条规则：

  - DB 侧读写：一律走 canonical（现状已满足，测试作为回归保护）。
  - 面向 Soul UI 的查找与比对：必须用 UI 当前可见的名字；跨命名域比对必须按
    身份（canonical + 全部分身），不能按字符串相等。

复现的真实故障（2026-09-30 01:58 日志）：专注事件把主账号名交给 `:seat 3`，
麦位弹窗里读到的是分身名，字符串永不相等 → "User 不约儿童~𝓨o🐏🐏 not found on any seat"。
"""

import asyncio
from types import SimpleNamespace

import pytest

from ushareiplay.adapters.inbound.chat.gift import GiftCommand
from tests.seat_support import build_seat_service
from ushareiplay.adapters.inbound.chat.seat import SeatCommand
from ushareiplay.adapters.outbound.persistence.db_manager import DatabaseManager
from ushareiplay.adapters.outbound.persistence.user_event_hook_repository import (
    TortoiseUserEventHookRepository,
)
from ushareiplay.adapters.outbound.persistence.user_repository import (
    TortoiseUserRepository,
)
from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
from ushareiplay.modules.shared.message_info import MessageInfo
from ushareiplay.adapters.outbound.persistence.models.user import User
from ushareiplay.modules.room.domain import RoomAdmins
from ushareiplay.modules.room.registry import FOCUS
from ushareiplay.modules.seat.ledger import SeatSlot
from ushareiplay.modules.room.use_cases import (
    InfoManager,
    ManageAdmin,
    OnlineDrawer,
    PresenceTracker,
    UserProfileActions,
)
from tests.room_support import configured_room_state, make_hooks
from tests.fakes.in_memory_online_drawer_driver import InMemoryOnlineDrawerDriver

UserDAO = TortoiseUserRepository()

CANONICAL = "不约儿童~𝓨o🐏🐏"  # 主账号：DB 里 canonical 记录的 username
AVATAR = "不约儿童🐏🐏"  # 分身：Soul UI / 麦位上真正显示的名字
STRANGER = "路人甲"


@pytest.fixture
async def db():
    manager = DatabaseManager(db_url="sqlite://:memory:")
    await manager.init()
    yield manager
    await manager.close()


@pytest.fixture
async def alias_pair(db):
    """建立 分身 → 主账号 的映射，等价于运行过 `:alias "<分身>" "<主账号>"`。"""
    canonical = await UserDAO.get_or_create_raw(CANONICAL)
    avatar = await UserDAO.get_or_create_raw(AVATAR)
    await UserDAO.set_canonical(avatar.id, canonical.id)
    return SimpleNamespace(canonical=canonical, avatar=avatar)


_presence = None
_info_manager = None


@pytest.fixture(autouse=True)
def presence_env():
    """在线集合由 Soul UI 读回，因此里面只有分身名。"""
    global _presence, _info_manager
    presence = PresenceTracker()
    presence._logger = SimpleNamespace(
        info=lambda _m: None, warning=lambda _m: None, error=lambda _m: None, critical=lambda _m: None
    )
    room_state = configured_room_state()
    info_manager = InfoManager(
        presence=presence,
        room_state=room_state,
        users=TortoiseUserRepository(),
        logger=SimpleNamespace(info=lambda _m: None),
    )
    _presence = presence
    _info_manager = info_manager
    yield presence
    _presence = None
    _info_manager = None


# ---------------------------------------------------------------------------
# UI 替身：与生产同形的麦位（参考 tests/test_seat_off_command.py）
# ---------------------------------------------------------------------------
class DummyElement:
    def __init__(self, text=""):
        self.text = text
        self.clicked = False

    def click(self):
        self.clicked = True


class DummyLogger:
    def __init__(self):
        self.messages = []

    def _record(self, level, message):
        self.messages.append((level, message))

    def info(self, message):
        self._record("info", message)

    def warning(self, message):
        self._record("warning", message)

    def error(self, message):
        self._record("error", message)


class DummySeatHandler:
    """麦位 DOM 替身：弹窗里读到的名字就是 UI 可见名字（分身名）。

    昵称节点与 back 的关系按真机建模：back 关掉弹窗后，昵称节点就离开 dump ——
    所以 SeatPanelDriver 的二次取证（此刻还读得到昵称才按 back）在这里也成立。
    """

    def __init__(self, desks, popup_name):
        self.desks = desks
        self.popup_name = popup_name
        self.popup_open = popup_name is not None
        self.logger = DummyLogger()
        self.confirm = DummyElement("确认")
        self.back_pressed = False

    def find_child_element(self, desk, key, log_failure=True):
        return desk.get(key)

    def try_find_element(self, element_key, log=False, clickable=False):
        if self.popup_open and element_key in ("souler_name", "user_name"):
            return DummyElement(self.popup_name or "")
        return None

    def wait_for_element_clickable(self, key, *args, **kwargs):
        return self.confirm if key == "confirm_seat" else None

    def wait_for_any_element(self, keys, timeout=10, quiet=False):
        if not self.popup_name:
            return None, None
        return keys[0], DummyElement(self.popup_name)

    def press_back(self):
        self.back_pressed = True
        self.popup_open = False

    def log_error(self, message):
        self.logger.error(message)

    @property
    def element_finder(self):
        return self

    @property
    def key_actions(self):
        return self

    @property
    def gesture_handler(self):
        return SimpleNamespace(click_element_at=lambda *args, **kwargs: None)


class DummySeatUI:
    def __init__(self, handler):
        self.handler = handler

    async def expand_and_find_desks(self):
        return self.handler.desks

    def scroll_to_row(self, desk_index, seat_desks, duration=100):
        pass


def _desk(left_label="", left_occupied=False, right_label="", right_occupied=False):
    return {
        # 真机桌位有渲染区域；点头像弹窗的交互门禁按它判定（#450/#529）。
        "bounds": {"x": 40, "y": 100, "width": 309, "height": 207},
        "left_seat": DummyElement(),
        "right_seat": DummyElement(),
        "left_state": DummyElement() if left_occupied else None,
        "right_state": DummyElement() if right_occupied else None,
        "left_label": DummyElement(left_label) if left_label else None,
        "right_label": DummyElement(right_label) if right_label else None,
    }


class DummyController:
    """命令构造需要的最小 controller（BaseCommand 会取 soul/music handler 与 config）。"""

    def __init__(self, handler=None):
        self.soul_handler = handler or SimpleNamespace(logger=DummyLogger(), config={})
        self.music_handler = None
        self.config = {}
        self.room_state = configured_room_state()
        self.info_manager = _info_manager
        self.user_repository = UserDAO


def _seating_manager(desks, popup_name):
    handler = DummySeatHandler(desks, popup_name)
    manager = build_seat_service(handler, seat_ui=DummySeatUI(handler))
    return handler, manager


# ---------------------------------------------------------------------------
# 身份集合原语
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_identity_usernames_covers_canonical_and_all_avatars(alias_pair):
    assert await UserDAO.get_identity_usernames(CANONICAL) == {CANONICAL, AVATAR}
    assert await UserDAO.get_identity_usernames(AVATAR) == {CANONICAL, AVATAR}


@pytest.mark.asyncio
async def test_identity_usernames_does_not_create_unknown_users(db):
    assert await UserDAO.get_identity_usernames(STRANGER) == {STRANGER}
    assert await User.get_or_none(username=STRANGER) is None


@pytest.mark.asyncio
async def test_is_same_identity_matches_across_naming_domains(alias_pair):
    assert await UserDAO.is_same_identity(CANONICAL, AVATAR) is True
    assert await UserDAO.is_same_identity(AVATAR, CANONICAL) is True
    assert await UserDAO.is_same_identity(CANONICAL, STRANGER) is False


# ---------------------------------------------------------------------------
# :seat 3 —— 专注事件传入主账号名，麦位上是分身名
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_accompany_user_matches_avatar_shown_on_seat(alias_pair):
    desks = [_desk(right_label=AVATAR, right_occupied=True)]
    handler, manager = _seating_manager(desks, popup_name=AVATAR)

    result = await manager.accompany_user(CANONICAL, sender_username=CANONICAL)

    assert result == {"success": "Successfully took a seat"}, result
    assert desks[0]["left_seat"].clicked is True


@pytest.mark.asyncio
async def test_accompany_user_does_not_sit_next_to_stranger(alias_pair):
    desks = [_desk(right_label=STRANGER, right_occupied=True)]
    handler, manager = _seating_manager(desks, popup_name=STRANGER)

    result = await manager.accompany_user(CANONICAL, sender_username=CANONICAL)

    assert result == {"error": f"User {CANONICAL} not found on any seat"}
    assert desks[0]["left_seat"].clicked is False


@pytest.mark.asyncio
async def test_accompany_user_does_not_click_the_owner_seat_read_as_empty(alias_pair):
    """真机 8 次 confirm_seat 超时：相邻位其实是机器人自己的群主座。

    群主自己的座位在 DOM 里读不出占座证据，扫描把它当空座；点击自己的座位
    只会打开个人名片，等不到「上座」确认按钮。观测账本知道群主坐在这里，
    必须据此认定已经陪在目标旁边，不能再点。
    """
    desks = [_desk(right_label=AVATAR, right_occupied=True)]
    handler, manager = _seating_manager(desks, popup_name=AVATAR)
    manager.observation.ledger.slots[1] = SeatSlot(
        seat_number=1, occupied=True, username="Joyer", label="群主", is_owner=True
    )

    result = await manager.accompany_user(CANONICAL, sender_username=CANONICAL)

    assert result == {"success": f"Already sitting next to {AVATAR}"}
    assert desks[0]["left_seat"].clicked is False


@pytest.mark.asyncio
async def test_seat_3_without_parameter_targets_the_avatar_name_on_seat(alias_pair):
    """`:seat 3` 不接参数时，交给座位层的靶子必须是麦位上可见的分身名。"""
    desks = [_desk(right_label=AVATAR, right_occupied=True)]
    handler = DummySeatHandler(desks, popup_name=AVATAR)
    seating = build_seat_service(handler, seat_ui=DummySeatUI(handler))
    presence_env = _presence
    presence_env._online_users = {AVATAR}

    accompanying = {}

    async def spy(target_username, sender_username=None):
        accompanying["target"] = target_username
        return await seating.accompany_user(target_username, sender_username=sender_username)

    controller = DummyController(handler)
    controller.seat_service = SimpleNamespace(accompany_user=spy)
    command = SeatCommand(controller)
    result = await command.do_process(
        MessageInfo(content=":seat 3", nickname=CANONICAL), ["3"]
    )

    assert accompanying["target"] == AVATAR
    assert result == {"success": "Successfully took a seat"}


# ---------------------------------------------------------------------------
# :focus 钩子 —— 观测到分身名，钩子挂在主账号上
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_focus_hook_seat_macro_resolves_from_avatar_observation(alias_pair):
    await TortoiseUserEventHookRepository().create(FOCUS, AVATAR, ":say {username} 坐到了 {seat} 号 ({action})")
    queue = MessageQueue()
    await queue.clear_queue()

    from ushareiplay.adapters.inbound.chat.focus import FocusCommand

    handler = SimpleNamespace(logger=DummyLogger())
    command = FocusCommand(
        SimpleNamespace(
            soul_handler=handler,
            music_handler=None,
            user_event_hooks=make_hooks(message_queue=queue),
        )
    )
    command.handler = handler

    await command.focus_count_change(
        before=2,
        after=3,
        changed_users=[AVATAR],
        seat_info={AVATAR: {"seat_number": 6, "action": "move_seat"}},
    )

    msgs = await queue.get_all_messages()
    assert len(msgs) == 1
    # 主账号名用于 DB 归属，{seat}/{action} 必须来自分身名的观测
    assert list(msgs.values())[0].content == f":say {CANONICAL} 坐到了 6 号 (move_seat)"
    await queue.clear_queue()


# ---------------------------------------------------------------------------
# 在线列表 —— :admin / :gift 必须在 UI 上找得到人
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_resolve_visible_username_returns_the_name_soul_shows(alias_pair):
    _presence._online_users = {AVATAR, STRANGER}
    info_manager = _info_manager

    assert await info_manager.resolve_visible_username(CANONICAL) == AVATAR
    assert await info_manager.resolve_visible_username(AVATAR) == AVATAR

    _presence._online_users = {STRANGER}
    assert await info_manager.resolve_visible_username(CANONICAL) == CANONICAL


@pytest.mark.asyncio
async def test_admin_opens_the_avatar_profile_and_tracks_the_visible_name(alias_pair):
    """canonical 名进来，抽屉里点开的是分身名那一行，登记也记分身名。

    #439 起这一步解析发生在**抽屉会话**里（`OnlineDrawerManager.resolve_visible_username`
    接的是 `InfoManager.resolve_visible_username`），命令层与 `AdminManager` 都不再自己
    解析一次。因此这里驱动真实的房管流程：在线名单里只有分身名，canonical 名在抽屉里
    是找不到人的 —— 解析错一次这条断言就会失败。
    """
    _presence._online_users = {AVATAR}

    journal = []
    driver = InMemoryOnlineDrawerDriver(members=[AVATAR], journal=journal)
    drawer = OnlineDrawer(
        drawer=driver,
        name_resolver=_info_manager.resolve_visible_username,
        ui_session=None,
    )
    manager = ManageAdmin(
        drawer=drawer, admins=RoomAdmins()
    )
    result = await manager.manage_admin(enable=True, target_nickname=CANONICAL)

    assert f"card:open:{AVATAR}" in journal, "点开的是分身名那一行，而不是找不到人"
    assert result == {"user": AVATAR, "action": "Invited"}
    # 麦位观测用 UI 名字标注管理员，因此登记也必须是分身名
    assert manager.is_room_admin(AVATAR)
    assert driver.drawer_open is False


@pytest.mark.asyncio
async def test_gift_targets_the_avatar_visible_in_the_room(alias_pair):
    """:gift 收到 canonical 名，真正被点开资料的必须是房间里可见的分身名。

    #438 起这一步解析发生在**抽屉会话**里（`OnlineDrawerManager.resolve_visible_username`
    接的是 `InfoManager.resolve_visible_username`），命令层不再自己解析一次。因此这里驱动
    真实的送礼流程：在线名单里只有分身名，canonical 名在抽屉里是找不到人的 —— 解析错一次
    这条断言就会失败。
    """
    _presence._online_users = {AVATAR}

    journal = []
    driver = InMemoryOnlineDrawerDriver(members=[AVATAR], gift_name="小黄鸭x1", journal=journal)
    drawer = OnlineDrawer(
        drawer=driver,
        name_resolver=_info_manager.resolve_visible_username,
        ui_session=None,
    )
    controller = DummyController()
    controller.user_profile_actions = UserProfileActions(drawer=drawer)
    command = GiftCommand(controller)
    result = await command.do_process(
        MessageInfo(content=f":gift {CANONICAL}", nickname="群主"), [CANONICAL]
    )

    assert result == {"success": "小黄鸭 送你啦"}
    assert f"card:open:{AVATAR}" in journal, "点开的是分身名那一行，而不是找不到人"
    assert driver.gift_item_clicks == ["小黄鸭x1"]
    assert driver.drawer_open is False and driver.card_open is False


# ---------------------------------------------------------------------------
# DB 侧（:level）：已经是 canonical 解析，规则回归保护
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level_writes_through_the_alias_to_canonical(alias_pair):
    from ushareiplay.adapters.inbound.chat.level import LevelCommand

    controller = DummyController()
    command = LevelCommand(controller)

    # Joyer 是默认房主（人工操作者），才有权设置他人等级
    result = await command.do_process(
        MessageInfo(content=f':level "{AVATAR}" 7', nickname="Joyer"), [AVATAR, "7"]
    )

    assert "error" not in result, result
    canonical = await User.get_or_none(username=CANONICAL)
    assert canonical.level == 7
    assert await User.get_or_none(username=AVATAR) is not None  # 分身记录仍在


@pytest.mark.asyncio
async def test_accompany_user_collapses_seats_and_avoids_duplicate_row_scrolls(alias_pair):
    """accompany_user 结束时收起麦位，且同一排的桌子不重复触发滚屏。"""
    desks = [
        _desk(left_label="U1", left_occupied=True, right_label="U2", right_occupied=True),
        _desk(left_label="U3", left_occupied=True, right_label="U4", right_occupied=True),
    ]
    handler = DummySeatHandler(desks, popup_name="U1")
    scrolled_desks = []
    collapsed = []

    class MockUI(DummySeatUI):
        def scroll_to_row(self, desk_index, seat_desks, duration=100):
            scrolled_desks.append(desk_index)

        async def collapse_seats(self):
            collapsed.append(True)

    manager = build_seat_service(handler, seat_ui=MockUI(handler))

    result = await manager.accompany_user(CANONICAL, sender_username=CANONICAL)
    assert "error" in result
    # 两个桌子都在 row 0，只滚屏一次（desk 0），不会重复为 desk 1 滚屏
    assert scrolled_desks == [0]
    # 最终收起面板
    assert collapsed == [True]

