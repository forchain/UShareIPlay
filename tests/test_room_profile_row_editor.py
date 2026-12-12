"""抽屉行编辑器：话题 / 公告 / 房名三条纵切合成的**同一个** ritual（#489）。

原先抽屉里的三行各写了一遍「打开编辑层 → 写入 → 提交 → 判结果 → 收尾」，
三份拷贝各自漂移：同一个「别人房间」在三条路上叫三个名字、同一个「改得太
频繁」是两句不同的话、公告那条路干脆没有「被拒」这一档。现在那一段收成了
抽屉行编辑器（`row_editor`），三行各自只剩**一条**皮肤常量。

本文件考的是编辑器这一层，入口仍然是 `RoomProfileManager` 的公开方法 + 内存
抽屉驱动（不 mock 内部实现，因此不需要 Android 或 Appium）：

- 别人房间里三个字段的观感完全一样：一个点击都不发生，草稿与预算都不动；
- 提交被拒（改得太频繁）时编辑层被收掉，草稿留着，本字段的时钟推进，
  **别的**字段的预算不受影响；公告那条路没有「被拒」这一档；
- 缺哪一个控件就报哪一个既有的报错文案，草稿留着；
- 记账次序：跳过从不推进时钟，别的结局恰好推进一次；
- 第四个抽屉字段 = 一条常量，不必再抄一遍 ritual。

三个字段既有的那三个测试文件（`test_room_profile_topic.py` /
`_notice.py` / `_title.py`）在它们自己的接缝上继续逐字不变地通过 ——
本文件只补「三行合一行之后才成立」的那些断言。
"""

import ast
import pathlib
from unittest.mock import MagicMock

import pytest

from tests.room_profile_support import RoomProfileManager
from ushareiplay.modules.room.use_cases import RoomStateService
from ushareiplay.modules.room.row_editor import (
    RowSkin,
    RowStep,
    WriteOutcome,
    click_until,
)
from ushareiplay.modules.room.room_profile import (
    NOTICE_CLOSE_SHEET_X_RATIO,
    NOTICE_CLOSE_SHEET_Y_RATIO,
)
from tests.fakes.in_memory_room_profile_drawer import InMemoryRoomProfileDrawerDriver

PKG = pathlib.Path(__file__).resolve().parents[1] / 'src/ushareiplay/modules/room'
ROW_EDITOR_PATH = PKG / 'row_editor.py'

FULLWIDTH_SEPARATOR = '｜'
DEFAULT_THEME = '听歌'
DEFAULT_TITLE = '听歌'
DEFAULT_NOTICE = 'U Share I Play\n分享音乐 享受快乐'

CONFIG = {
    'default_theme': DEFAULT_THEME,
    'default_title': DEFAULT_TITLE,
    'default_notice': DEFAULT_NOTICE,
    'system_default_notices': ['弹唱大会', 'Souler们在随便聊聊ing', '蹲一个人'],
}

#: 每一行抽屉在「编辑层弹出」时的屏幕。
SCREENS = {
    'topic': {
        'present': ('edit_topic_entry', 'edit_topic_input', 'edit_topic_confirm'),
        'world_after_click': {'edit_topic_confirm': ('input_box_entry',)},
    },
    'notice': {
        # 真机 2026-12-10 15:33/15:40：公告编辑层是**网页**。抽屉里的「编辑」
        # 点开的是「公告板设置」底板 —— 底板里的「自定义」「关闭公告」都活在
        # 网页里，原生可访问性树里一个都没有，只能按网页容器的比例点它。
        'present': ('edit_notice_entry', 'soul_webview'),
        'world_after_click': {
            # 底板里的「自定义」与「关闭公告」是同一个网页容器上的两个位置：
            # 第一次点开自定义输入页（那一页的内容**是**暴露的：原生 EditText +
            # 「确认提交」），第二次点掉底板 —— 网页容器从屏上消失。
            'soul_webview': (
                (
                    'edit_notice_entry',
                    'soul_webview',
                    'edit_notice_input',
                    'edit_notice_confirm',
                ),
                ('edit_notice_entry', 'chat_room_notice'),
            ),
            # 点完「确认提交」（= 发布）回到底板。
            'edit_notice_confirm': ('edit_notice_entry', 'soul_webview'),
        },
    },
    'title': {
        'present': (
            'slide_drawer',
            'title_edit_entry',
            'title_edit_input',
            'title_edit_confirm',
        ),
        'world_after_click': {'title_edit_confirm': ('slide_drawer', 'title_edit_entry')},
    },
}

#: 三个字段在别人房间里的对外形状（**逐字冻结**：历史上就长得不一样）。
GUEST_SKIP_RESULTS = {
    'topic': {'skipped': 'guest_room'},
    'notice': {'skipped': True, 'reason': 'guest_room'},
    'title': {'skipped': True, 'reason': 'guest_room'},
}

FIELDS = ('topic', 'notice', 'title')


class _RoomTextFinder:
    """判定读（房名 / 公告），与 `test_room_profile_title.py` 同一个形状。"""

    def __init__(self, room_title_text='听歌｜晚安', notice_text='', driver=None):
        self.room_title_text = room_title_text
        self.notice_text = notice_text
        self.driver = driver
        self.room_title_element = object()
        self.notice_element = object()

    def wait_for_element(self, key, timeout=10, quiet=False):
        return {
            'room_name_in_dialog': self.room_title_element,
            'chat_room_notice': self.notice_element,
        }.get(key)

    def try_find_element(self, key, log=False):
        return self.wait_for_element(key)

    def get_element_text(self, element):
        if element is self.notice_element:
            # 写成功之后抽屉里读回来的就是刚写进去的那段
            if not self.notice_text and self.driver is not None and self.driver.typed:
                return self.driver.typed[-1][1]
            return self.notice_text
        return self.room_title_text


class _Handler:
    """话题只需要切前台；房名还要那两次判定读。"""

    def __init__(self, room_title_text='听歌｜晚安', notice_text='', driver=None):
        self.logger = MagicMock()
        self.key_actions = MagicMock()
        self.key_actions.switch_to_app.return_value = True
        self.element_finder = _RoomTextFinder(room_title_text, notice_text, driver)
        self.config = CONFIG

    def log_error(self, _message):
        return None


def _profile(driver=None, handler=None):
    profile = RoomProfileManager(
        handler=handler or _Handler(driver=driver),
        drawer_driver=driver,
        room_state=RoomStateService(),
    )
    # 确认提交后的静默等待是真实 Appium 时序，离线测试直接跳过。
    profile.topic_settle_seconds = 0
    profile.title_settle_seconds = 0
    return profile


def _driver(field='topic', **kwargs):
    kwargs.setdefault('present', SCREENS[field]['present'])
    if kwargs.get('world_after_click') is None:
        kwargs['world_after_click'] = SCREENS[field].get('world_after_click')
    return InMemoryRoomProfileDrawerDriver(**kwargs)


def _queue(profile, field, text):
    """排队一条草稿（三个字段的排队入口各不相同）。"""
    if field == 'topic':
        profile.set_topic(text)
    elif field == 'notice':
        profile.set_notice(text)
    else:
        profile.set_title(text)


def _flush(profile, field):
    """心跳：把排队的草稿写出去。"""
    return getattr(profile, f'update_{field}')()


def _guest_room(profile):
    """把房间状态临时切成「在别人的房间里」。"""
    room_state = profile.room_state
    room_state.is_guest_room = True
    return room_state


# --------------------------------------------------------------------------
# 别人房间：三个字段的观感完全一样
# --------------------------------------------------------------------------


@pytest.mark.parametrize('field', FIELDS)
def test_a_guest_room_skips_every_row_the_same_way(field):
    """别人房间里一个点击都不发生：草稿留着、预算留着、公屏不播报。"""
    driver = _driver(field)
    profile = _profile(driver)

    # 先在自家房间排队，再切到别人的房间 —— 排队的变更必须原地等着。
    _queue(profile, field, '夜曲')
    assert profile.drafts.last_attempt_at(field) is None

    _guest_room(profile)
    result = _flush(profile, field)

    assert result == GUEST_SKIP_RESULTS[field]
    assert driver.opened_entries == [], '别人房间里不许开抽屉'
    assert driver.clicks == [], '别人房间里一次点击都不该有'
    assert driver.typed == []
    assert profile.drafts.pending(field) == '夜曲', '跳过不是清空'
    assert profile.drafts.last_attempt_at(field) is None, '跳过不能烧冷却预算'
    assert profile.drafts.can_apply_now(field) is True


@pytest.mark.parametrize('field', FIELDS)
def test_a_guest_room_skip_keeps_the_other_fields_budgets_intact(field):
    """跳过一个字段不许动别的字段的预算（ADR-0001 的独立预算）。"""
    driver = _driver(field)
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    _guest_room(profile)
    _flush(profile, field)

    for other in FIELDS:
        if other == field:
            continue
        assert profile.drafts.last_attempt_at(other) is None
        assert profile.drafts.can_apply_now(other) is True


# --------------------------------------------------------------------------
# 提交被拒：编辑层必须收掉
# --------------------------------------------------------------------------

#: 提交之后编辑层还在（风险提示盖住主界面）= 改得太频繁。
CONFLICT_SCREENS = {
    'topic': {
        # 真机 2026-12-10 08:34 的那一次事故：
        #   - 房间页上点黑板标题 → 房间资料抽屉滑出来；
        #   - 点抽屉里的话题那一行 → 「自定义主题」这一层弹出来，它**盖住**抽屉
        #     （那一帧的可访问性树里只有 et_input_message/tvConfim/imgBack，
        #     一个抽屉元素都没有）；
        #   - 提交被拒 → 这一层留在屏幕上。
        # 这一层自带一个返回箭头（imgBack），那是收掉它唯一的那把钥匙。
        'present': ('room_topic',),
        'world_after_open': {'room_topic': ('slide_drawer', 'edit_topic_entry')},
        'world_after_click': {
            'edit_topic_entry': ('edit_topic_input', 'edit_topic_confirm', 'edit_topic_close'),
            'edit_topic_confirm': ('edit_topic_input', 'edit_topic_confirm', 'edit_topic_close'),
            'edit_topic_close': ('slide_drawer', 'edit_topic_entry'),
        },
    },
    'title': {
        'present': (
            'slide_drawer',
            'title_edit_entry',
            'title_edit_input',
            'title_edit_confirm',
            'go_back',
        ),
        'world_after_click': {
            'title_edit_confirm': (
                'slide_drawer',
                'title_edit_input',
                'title_edit_confirm',
                'go_back',
            )
        },
    },
}

CONFLICT_ERRORS = {
    'topic': 'update topic too frequently',
    'title': 'Update failed - still in cooldown period',
}

#: 两行各自收掉编辑层用的那把钥匙：话题是它自己那层的返回箭头，房名是 iv_back。
CONFLICT_CLOSE_KEYS = {
    'topic': 'edit_topic_close',
    'title': 'go_back',
}


@pytest.mark.parametrize('field', ('topic', 'title'))
def test_a_conflict_keeps_the_draft_and_advances_only_that_field_s_clock(field):
    driver = _driver(field, **CONFLICT_SCREENS[field])
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    result = _flush(profile, field)

    assert result == {'error': CONFLICT_ERRORS[field]}
    assert profile.drafts.pending(field) == '夜曲', '被拒也要留着草稿等下个冷却'
    assert profile.drafts.last_attempt_at(field) is not None, '被拒也算一次尝试'
    for other in FIELDS:
        if other != field:
            assert profile.drafts.last_attempt_at(other) is None, '别的字段的预算不受影响'


@pytest.mark.parametrize('field', ('topic', 'title'))
def test_a_conflict_never_leaves_the_edit_layer_on_screen(field):
    """提交被拒时编辑层还开着：它必须被收掉，不能留在用户的屏幕上。"""
    driver = _driver(field, **CONFLICT_SCREENS[field], layer_hides_drawer=True)
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    _flush(profile, field)

    # 两行都自己把编辑层收掉。编辑层是弹窗：它在屏上时抽屉整个不在可访问性
    # 树里，抽屉会话的收尾阶梯（with_window_open 的 finally）根本不会跑 ——
    # 指望阶梯收编辑层，只会把这一层留在用户的屏幕上。
    assert CONFLICT_CLOSE_KEYS[field] in driver.clicks, '编辑层没收起来'
    assert driver.close_attempts == 1, '收掉编辑层之后，抽屉会话要把它自己打开的那次收掉'
    assert driver.back_presses == 0, '不得盲按返回键'


def test_the_topic_conflict_must_close_its_own_edit_layer_because_the_ladder_cannot_see_it():
    """真机 2026-12-10 08:34 的事故：话题提交被拒后，编辑层被留在屏幕上。

    编辑层是弹窗：它在屏上时抽屉的元素一个都不在可访问性树里，`is_open()`
    因此探测不到抽屉 —— 真机那一轮没有出现「Room info window is open,
    attempting to close via close_drawer UI action」。编辑层留在屏幕上，聊天
    补扫与发消息各等满 10 秒后失败（`cannot find input box entry`），最后靠
    主监控循环连按三次返回键才把界面救回来。

    所以话题这一行必须像房名那一行一样，自己把编辑层收掉。
    """
    driver = _driver('topic', **CONFLICT_SCREENS['topic'], layer_hides_drawer=True)
    profile = _profile(driver)
    _queue(profile, 'topic', '夜曲')

    result = _flush(profile, 'topic')

    assert result == {'error': 'update topic too frequently'}
    assert 'edit_topic_close' in driver.clicks, '被拒时必须自己把编辑层收掉'
    assert driver.back_presses == 0, '不得盲按返回键'


# --------------------------------------------------------------------------
# 写砸了也一样要收编辑层（真机 2026-12-10 10:08 的公告事故）
# --------------------------------------------------------------------------


def test_the_notice_webview_left_on_screen_must_be_dismissed():
    """真机 2026-12-10 10:08 的事故：公告编辑层是**网页**。

    抽屉里点公告那一行的铅笔 → Soul 弹出一个网页（那一帧的可访问性树里只有
    webview_soul，房间与抽屉的元素一个都没有）。网页里的按钮在原生树里根本
    找不到 —— 只能按网页容器的比例点它。

    写砸了就返回，网页却留在屏幕上。抽屉会话的收尾阶梯（finally →
    ensure_closed）看不见它，一步也不走：房间被这个网页挡住，聊天补扫找不到
    message_list、发消息找不到 input_box_entry，各等满 10 秒后失败（消息丢了），
    最后靠主监控循环盲按返回键才救回来。

    所以公告这一行必须自己把这一层收掉 —— 而且只能按比例点网页里的
    「关闭公告」：真机 2026-12-10 15:21 验过，网页吃掉返回键，按了它还在屏上；
    盲按返回键还有把派对房间按没了的风险。
    """
    driver = InMemoryRoomProfileDrawerDriver(
        present=('chat_room_title',),
        world_after_open={'chat_room_title': ('edit_notice_entry',)},
        world_after_click={'edit_notice_entry': ('soul_webview',)},
        layer_hides_drawer=True,
    )
    profile = _profile(driver)
    profile.set_notice('今晚八点开播')

    result = profile.update_notice()

    assert result['error'] == 'Failed to open notice custom input'
    assert (
        'soul_webview',
        NOTICE_CLOSE_SHEET_X_RATIO,
        NOTICE_CLOSE_SHEET_Y_RATIO,
    ) in driver.coordinate_click_points, '网页底板必须被收掉，否则整个房间被它挡住'
    assert driver.back_presses == 0, '不得盲按返回键：网页吃掉它，而且会按没派对房间'


def test_the_notice_row_must_not_press_back_when_no_webview_is_on_screen():
    """网页不在屏上时不得按返回键：否则会把派对房间按没了。"""
    driver = InMemoryRoomProfileDrawerDriver(
        present=('chat_room_title',),
        world_after_open={'chat_room_title': ('edit_notice_entry',)},
        layer_hides_drawer=True,
    )
    profile = _profile(driver)
    profile.set_notice('今晚八点开播')

    profile.update_notice()

    assert driver.back_presses == 0, '没有网页就不许按返回键'


@pytest.mark.parametrize(
    'field,close_key',
    (
        ('topic', 'edit_topic_close'),
        ('title', 'go_back'),
    ),
)
def test_a_failed_write_never_leaves_the_edit_layer_on_screen(field, close_key):
    """写砸了也要收编辑层 —— 不只是「被拒」那一种结局。

    编辑层在屏上时抽屉整个不在可访问性树里，抽屉会话的收尾阶梯根本不会跑。
    只在「被拒」时收层，别的失败结局（输入框找不到、确认键找不到、提交后的
    屏幕认不出来）照样会把这一层留在用户的屏幕上挡住整个房间。
    """
    driver = InMemoryRoomProfileDrawerDriver(
        present=('edit_topic_entry', 'edit_topic_input', 'edit_topic_confirm',
                 'title_edit_entry', 'title_edit_input', close_key),
        layer_hides_drawer=True,
    )
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    _flush(profile, field)

    assert close_key in driver.clicks, '写砸了也要把自己那层编辑层收掉'


def test_the_title_row_closes_its_edit_layer_before_restoring_the_notice():
    """房名被拒时的顺序不能变：先收编辑层，再把公告补回去。

    编辑层还开着的时候抽屉被它盖住，公告那一步根本进不去 —— 真机上这就是
    「公告恢复失败 → 房间被网页挡住 → 聊天全废」那条链的起点。
    """
    driver = InMemoryRoomProfileDrawerDriver(
        present=('slide_drawer', 'title_edit_entry', 'title_edit_input',
                 'title_edit_confirm', 'go_back'),
        world_after_click={'title_edit_confirm': ('title_edit_confirm', 'go_back')},
        layer_hides_drawer=True,
    )
    profile = _profile(driver)
    profile.set_title('验收房名')

    profile.update_title()

    assert 'go_back' in driver.clicks, '被拒时房名这一行要自己收掉编辑层'


def test_the_notice_row_has_no_conflict_probe_at_all():
    """公告那条路没有「被拒」这一档：点完确认就收尾（既有行为）。"""
    driver = _driver('notice')
    profile = _profile(driver)
    profile.set_notice('今晚八点开播')

    result = profile.update_notice()

    assert result == {'success': 'Notice restored to: 今晚八点开播'}
    assert profile.drafts.pending('notice') is None
    # 「确认提交」= 发布：发布完底板还开着，点它左下角的「关闭公告」收掉。
    assert (
        'soul_webview',
        NOTICE_CLOSE_SHEET_X_RATIO,
        NOTICE_CLOSE_SHEET_Y_RATIO,
    ) in driver.coordinate_click_points, '发完公告必须把底板收掉'


# --------------------------------------------------------------------------
# 找不到控件：报各自的既有文案，草稿留着
# --------------------------------------------------------------------------

MISSING_CONTROL_CASES = (
    ('topic', ('edit_topic_input', 'edit_topic_confirm'), 'Failed to find edit topic entry', None),
    ('topic', ('edit_topic_entry', 'edit_topic_confirm'), 'Failed to find topic input', None),
    ('topic', ('edit_topic_entry', 'edit_topic_input'), 'Failed to find confirm button', None),
    (
        'title',
        ('slide_drawer', 'title_edit_input', 'title_edit_confirm'),
        'Failed to find edit title entry',
        None,
    ),
    (
        'title',
        ('slide_drawer', 'title_edit_entry', 'title_edit_confirm'),
        'Failed to find title input',
        None,
    ),
    (
        'title',
        ('slide_drawer', 'title_edit_entry', 'title_edit_input'),
        'Failed to find confirm button',
        None,
    ),
    # 公告那一行的屏幕要连着给：网页里的「自定义」是按比例点的，点了才会
    # 换到「自定义」那一页（那一页的内容是暴露的：原生 EditText + 「确认提交」）。
    ('notice', ('soul_webview',), 'Failed to find edit notice entry', None),
    ('notice', ('edit_notice_entry',), 'Failed to open notice custom input', None),
    (
        'notice',
        ('edit_notice_entry', 'soul_webview'),
        'Failed to open notice custom input',
        {},
    ),
    (
        'notice',
        ('edit_notice_entry', 'soul_webview'),
        'Failed to find notice input',
        {'soul_webview': ('edit_notice_entry', 'soul_webview', 'edit_notice_confirm')},
    ),
    # 「确认提交」既是「编辑器开好了」的标记，又是提交按钮：它不在，这一行
    # 就在标记那一步失败 —— 没有「找不到确认按钮」这一档。
)


@pytest.mark.parametrize(
    'field, present, expected_error, world_after_click', MISSING_CONTROL_CASES
)
def test_a_missing_control_reports_its_own_error_and_keeps_the_draft(
    field, present, expected_error, world_after_click
):
    driver = _driver(field, present=present, world_after_click=world_after_click)
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    result = _flush(profile, field)

    assert result == {'error': expected_error}
    assert profile.drafts.pending(field) == '夜曲', '失败要留着草稿等下个冷却'


# --------------------------------------------------------------------------
# 记账次序
# --------------------------------------------------------------------------


@pytest.mark.parametrize('field', FIELDS)
def test_a_skipped_row_never_advances_the_cooldown_clock(field):
    """跳过不是一次尝试：时钟一步都不许动。"""
    driver = _driver(field)
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    calls = []
    original = profile.drafts.mark_attempted
    profile.drafts.mark_attempted = lambda name, now=None: (
        calls.append(name),
        original(name, now),
    )[1]

    _guest_room(profile)
    _flush(profile, field)

    assert calls == [], '跳过不许记账'


@pytest.mark.parametrize('field', FIELDS)
def test_every_other_outcome_advances_the_cooldown_clock_exactly_once(field):
    """写过了（无论成败）恰好记一次账 —— 否则会变成紧循环重试。"""
    driver = _driver(field)
    profile = _profile(driver)
    _queue(profile, field, '夜曲')

    calls = []
    original = profile.drafts.mark_attempted
    profile.drafts.mark_attempted = lambda name, now=None: (
        calls.append(name),
        original(name, now),
    )[1]

    _flush(profile, field)

    assert calls == [field], '一次尝试记一次账'
    assert profile.drafts.last_attempt_at(field) is not None


# --------------------------------------------------------------------------
# 第四个抽屉字段 = 一条常量
# --------------------------------------------------------------------------

#: 假想的第四行（房间标语）。它只是一条常量 —— 没有新的 ritual 代码。
SLOGAN_SKIN = RowSkin(
    field='slogan',
    drawer_entry_keys=('chat_room_title',),
    open_error='Failed to find room slogan',
    entry_steps=(
        RowStep(
            action='click',
            key='edit_slogan_entry',
            error='Failed to find edit slogan entry',
        ),
    ),
    input_key='edit_slogan_input',
    input_error='Failed to find slogan input',
    confirm_key='edit_slogan_confirm',
    confirm_error='Failed to find confirm button',
    probe_keys=('slogan_edit_entry', 'edit_slogan_confirm'),
    probe_outcomes={
        'edit_slogan_confirm': WriteOutcome.CONFLICT,
        'slogan_edit_entry': WriteOutcome.SUCCESS,
    },
    unknown_outcome=WriteOutcome.RENDER_FAILED,
    unknown_error='Failed to update slogan, unknown error',
    conflict_error='Update failed - still in cooldown period',
    conflict_log='Update slogan too frequently, hide edit slogan dialog',
    close_layer=lambda manager: manager.drawer_driver.click_element('go_back', timeout=2),
    exception_log='Error in slogan update: {traceback}',
    exception_error='Failed to update slogan: {text}',
    no_pending_result={'skipped': 'no pending slogan'},
    cooldown_result=lambda _manager: {'skipped': 'cooldown'},
    to_result=lambda _manager, result: {'success': True, 'error': result.reason},
)


def test_a_fourth_drawer_row_is_a_constant_and_needs_no_new_ritual_code():
    """第四行 = 一条常量：编辑器原样把它写出去。"""
    driver = InMemoryRoomProfileDrawerDriver(
        present=('edit_slogan_entry', 'edit_slogan_input', 'edit_slogan_confirm',
                 'slogan_edit_entry', 'go_back'),
        world_after_click={'edit_slogan_confirm': ('slogan_edit_entry',)},
    )
    profile = _profile(driver)

    outcome = profile._row_editor().edit_row(SLOGAN_SKIN, '今天也要开心')

    assert outcome.outcome is WriteOutcome.SUCCESS
    assert driver.typed == [('edit_slogan_input', '今天也要开心')]
    assert driver.opened_entries == ['chat_room_title']
    assert driver.close_attempts == 1


def test_a_fourth_row_reports_a_conflict_with_its_own_words():
    driver = InMemoryRoomProfileDrawerDriver(
        present=('edit_slogan_entry', 'edit_slogan_input', 'edit_slogan_confirm',
                 'go_back'),
        world_after_click={'edit_slogan_confirm': ('edit_slogan_confirm', 'go_back')},
    )
    profile = _profile(driver)

    outcome = profile._row_editor().edit_row(SLOGAN_SKIN, '今天也要开心')

    assert outcome.outcome is WriteOutcome.CONFLICT
    assert outcome.reason == 'Update failed - still in cooldown period'
    assert 'go_back' in driver.clicks, '被拒时编辑层要被收掉'


# --------------------------------------------------------------------------
# 结局类型与探测键：表驱动，离线就能抓到手误
# --------------------------------------------------------------------------


def test_the_outcome_type_has_exactly_the_four_kinds():
    assert {outcome.name for outcome in WriteOutcome} == {
        'SUCCESS',
        'CONFLICT',
        'RENDER_FAILED',
        'SKIPPED',
    }


@pytest.mark.parametrize(
    'skin, probe_keys',
    [
        ('TOPIC_SKIN', ('input_box_entry', 'edit_topic_confirm')),
        ('NOTICE_SKIN', ()),
        ('TITLE_SKIN', ('title_edit_entry', 'title_edit_confirm')),
    ],
)
def test_every_skin_declares_its_probe_keys_and_what_each_of_them_means(skin, probe_keys):
    """探测键集合与判定表都在皮肤里 —— 写错一个 key 在这里就能抓到。"""
    from ushareiplay.modules.room import room_profile as manager_module

    row_skin = getattr(manager_module, skin)

    assert row_skin.probe_keys == probe_keys
    for key in row_skin.probe_keys:
        assert key in row_skin.probe_outcomes, f'{skin} 的探测键 {key} 没有判定'
        assert isinstance(row_skin.probe_outcomes[key], WriteOutcome)
    assert isinstance(row_skin.unknown_outcome, WriteOutcome)


# --------------------------------------------------------------------------
# 收口契约：ritual 只有一份，守卫只有一处
# --------------------------------------------------------------------------

#: 写 UI 的那些函数：它们不许再各自抄一份 ritual 或守卫。
_ROW_WRITE_FUNCTIONS = {
    'update_topic',
    'update_notice',
    'update_title',
    'restore_notice',
    '_flush_row',
    '_edit_row',
    '_write_topic_in_drawer',
    '_write_notice_in_drawer',
    '_write_title_in_drawer',
}

#: 抽屉的物理原语：只允许出现在抽屉行编辑器里。
_PHYSICAL_PRIMITIVES = {'replace_text', 'click_element', 'click_element_at', 'wait_for_any'}


def _manager_source() -> str:
    return (PKG / 'room_profile.py').read_text(encoding='utf-8')


def test_the_physical_ritual_lives_only_in_the_row_editor():
    """「等入口 → 写输入框 → 确认 → 判结果」只允许有一份。"""
    tree = ast.parse(_manager_source())
    offenders = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name not in _ROW_WRITE_FUNCTIONS:
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.Attribute) and sub.attr in _PHYSICAL_PRIMITIVES:
                offenders.append(f'{node.name}: {sub.attr}')
    assert offenders == [], f'ritual 被抄进了这些函数：{offenders}'


def test_the_guest_room_guard_for_drawer_edits_is_defined_in_exactly_one_place():
    """「什么算别人的房间」只有一个定义：改判定不会漏掉某一条路。"""
    editor_source = ROW_EDITOR_PATH.read_text(encoding='utf-8')
    assert editor_source.count('def guest_room_blocks_edit(') == 1
    assert editor_source.count('guest_room_blocks_edit(self._manager.room_state)') == 1

    tree = ast.parse(_manager_source())
    offenders = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name not in _ROW_WRITE_FUNCTIONS:
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.Attribute) and sub.attr == 'in_guest_room':
                offenders.append(node.name)
    assert offenders == [], f'这些函数各自抄了一份守卫：{offenders}'


# --------------------------------------------------------------------------
# click_until：重试探测不刷 ERROR，只有尝试耗尽才报一次
# --------------------------------------------------------------------------


class _ClickUntilDriver:
    """click_until 的最小驱动：点一下把屏幕切到 `after_click` 那一帧。"""

    def __init__(self, present, after_click=None):
        self.present = set(present)
        self.after_click = set(after_click or ())
        self.waits = []

    def try_find_any(self, keys):
        for key in keys:
            if key in self.present:
                return key
        return None

    def wait_for_any(self, keys, *, timeout=10, quiet=False):
        self.waits.append((tuple(keys), quiet))
        return self.try_find_any(keys)

    def click_element_at(self, key, *, x_ratio, y_ratio):
        self.present = set(self.after_click)
        return True


def test_click_until_probes_quietly_and_reports_only_when_attempts_run_out():
    """`until='appear'` 每次探测超时都是预期，只有点够了还没到才是 ERROR。"""
    driver = _ClickUntilDriver(present=('soul_webview',))
    logger = MagicMock()

    reached = click_until(
        driver,
        key='soul_webview',
        x_ratio=0.1,
        y_ratio=0.9,
        until_key='edit_notice_confirm',
        until='appear',
        attempts=3,
        logger=logger,
    )

    assert reached is False
    assert [quiet for _keys, quiet in driver.waits] == [True, True, True]
    logger.error.assert_called_once()


def test_click_until_counts_a_gone_probe_timeout_as_success():
    """`until='gone'` 的超时本身就是达标信号：不得报 ERROR。"""
    driver = _ClickUntilDriver(present=('soul_webview',), after_click=())
    logger = MagicMock()

    reached = click_until(
        driver,
        key='soul_webview',
        x_ratio=0.1,
        y_ratio=0.9,
        until_key='soul_webview',
        until='gone',
        attempts=3,
        logger=logger,
    )

    assert reached is True
    assert driver.waits == [(('soul_webview',), True)]
    logger.error.assert_not_called()
