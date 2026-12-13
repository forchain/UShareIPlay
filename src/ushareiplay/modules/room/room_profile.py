"""`RoomProfileManager` —— 房间档案（抽屉会话 + 草稿状态）的唯一所有者。

同一个抽屉承载四类字段：房间标题、房间话题、派对公告、派对类型与推荐分发。
原先它有四个「打开者」各自复制一遍打开 ritual，关闭则靠 `PartyManager` 的
`finally` 兜底，而「在窗口里必须按什么顺序同步」只写在注释里。

现在只有一个模块知道窗口什么时候开着（实例由组合根构造并注入）：

    with room_profile.with_window_open() as open_error:
        if open_error:
            return open_error
        <每个字段只做自己的编辑>

    results = room_profile.audit_and_repair()   # 一次性全量检查与修正
    room_profile.ensure_synced_on_return()  # 回房/建房后把真实房名读回来（只读，不开窗）

`with_window_open()` 只在「窗口是它打开的」时候负责关窗；窗口本来就开着时
（例如被外层流程打开），退出后保持原状，让外层决定何时关。

UI 独占性沿用既有做法：本模块的抽屉接口是**同步**的，锁由上游的
`CommandManager.ui_session`（`app_controller.ui_session`）持有。把这里改成
async 会打断剩下的同步调用点（`party_manager` 等），因此不做。
"""

import asyncio
import logging
import time
import traceback
from datetime import datetime, timedelta
from contextlib import contextmanager
from typing import Callable, Dict, Iterator, List, Optional, Sequence

from ushareiplay.modules.room.domain import (
    TOPIC_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    InvalidRoomName,
    ProfileCooldown,
    ProfileDraftStore,
    clean_banner_text,
    compose_room_name,
    recommendation_status_from_text,
    validate_theme,
)
from ushareiplay.modules.room.ports import (
    DEFAULT_ENTRY_KEYS,
    DEFAULT_MAX_SWIPES as PARTY_SETTINGS_DEFAULT_MAX_SWIPES,
    RECOMMENDATION_OPTION_KEYS,
    RECOMMENDATION_STATUS_KEY,
    PartySettingsDriverPort,
    RoomProfileDrawerDriverPort,
    RoomProfileSurfacePort,
)
from ushareiplay.modules.shared.ports import RoomMessenger
from ushareiplay.modules.room.row_editor import (
    RowEditor,
    RowSkin,
    RowStep,
    WriteOutcome,
    WriteResult,
    click_until,
)
from ushareiplay.modules.shared.config import ConfigSectionView

#: 没读到真实房名时，下一次尝试接地的间隔（秒）。接地挂在心跳上、每拍都走，
#: 而那次判定读最坏要等 `room_name_in_dialog` 两秒 —— 读不到就得退避，否则每拍
#: 给监控循环白加两秒。换房会清掉退避（见 `invalidate_ui_state`）。
GROUNDING_RETRY_SECONDS = 60

#: 话题的打开入口。话题原先点的是黑板上的 `room_topic`，而不是抽屉默认的
#: `chat_room_title`；两者指向同一个抽屉，但入口保持不变。
TOPIC_ENTRY_KEYS = ('room_topic',)
#: 抽屉里「自定义话题」的两种皮肤：主色面板与背景板。
TOPIC_EDIT_ENTRY_KEYS = ('edit_topic_entry', 'edit_topic_bg_entry')
#: 提交后用来判断结果的屏幕：编辑层还在 = 改得太频繁；聊天框回来了 = 成功。
TOPIC_SUBMIT_PROBE_KEYS = ('input_box_entry', 'edit_topic_confirm')
#: 提交被拒时收掉编辑层的按钮（只关编辑层，抽屉本身由 with_window_open 收尾）。
#: 编辑层是弹窗：它在屏上时抽屉的元素一个都不在可访问性树里，`is_open()`
#: 探测不到抽屉，抽屉会话的收尾阶梯根本不会跑 —— 这一行只能自己收掉编辑层。
TOPIC_CLOSE_KEY = 'edit_topic_close'
#: 确认提交之后等 Appium 落地的静默时间（秒）。离线测试把它置 0。
TOPIC_SETTLE_SECONDS = 1.0

#: 抽屉里公告那一行的入口与输入/提交。
NOTICE_EDIT_ENTRY_KEY = 'edit_notice_entry'
NOTICE_INPUT_KEY = 'edit_notice_input'
NOTICE_CONFIRM_KEY = 'edit_notice_confirm'
#: 抽屉里显示当前公告文案的元素（只有审计读它）。
NOTICE_TEXT_KEY = 'chat_room_notice'
#: 没有配置时的兜底，与旧 `NoticeManager.get_default_notice` 逐字一致。
DEFAULT_NOTICE_FALLBACK = 'U Share I Play\n分享音乐 享受快乐'
SYSTEM_DEFAULT_NOTICES_FALLBACK = ['弹唱大会', 'Souler们在随便聊聊ing', '蹲一个人']

#: 抽屉里「房间标题」那一行：入口 -> 输入框 -> 提交。
TITLE_EDIT_ENTRY_KEY = 'title_edit_entry'
#: 标题编辑入口的点击高度：0.0=上缘，0.5=中心。沿用旧 `RoomNameManager` 的
#: `click_element_at(entry, y_ratio=0.25)` —— 点在元素上缘，不是中心。
TITLE_ENTRY_Y_RATIO = 0.25
TITLE_INPUT_KEY = 'title_edit_input'
TITLE_CONFIRM_KEY = 'title_edit_confirm'
#: 提交之后用哪两个元素判断结果：编辑层还在 = 改得太频繁；铅笔回来了 = 成功。
TITLE_SUBMIT_PROBE_KEYS = ('title_edit_entry', 'title_edit_confirm')
#: 提交被拒时收掉编辑层的按钮（只关编辑层，抽屉本身由 with_window_open 收尾）。
TITLE_CLOSE_KEY = 'go_back'
#: 确认提交之后等 Appium 落地的静默时间（秒）。离线测试把它置 0。
TITLE_SETTLE_SECONDS = 1.0
#: 没有配置时的兜底主题/标题，沿用既有实现的字面量。
DEFAULT_THEME_FALLBACK = '听歌'
DEFAULT_TITLE_FALLBACK = '听歌'

#: Soul 里的网页容器。公告编辑层是**网页**（真机 2026-12-10 15:33：那一帧的
#: 可访问性树里只有 webview_soul，房间与抽屉的元素一个都没有）—— 网页里的
#: 「自定义」「关闭公告」在原生树里根本找不到，只能按它的比例点。
SOUL_WEBVIEW_KEY = 'soul_webview'
#: 公告自定义输入页自己的原生返回箭头（原生树里找得到 —— 网页里就它不是网页）。
NOTICE_EDITOR_BACK_KEY = 'notice_editor_back'

#: 抽屉里「派对类型」那一行；被纠正的源类型文案。
ROOM_TYPE_OPTION_KEY = 'party_room_type_option'
CHAT_PARTY_TYPE_TEXT = '闲聊唠嗑'
#: 二级弹窗里的目标类型 key 来自 config（沿用既有配置项，不新造）。
DEFAULT_TARGET_PARTY_TYPE_KEY = 'party_type_singing'


# --------------------------------------------------------------------------
# 三行抽屉的皮肤
# --------------------------------------------------------------------------
#
# 话题 / 公告 / 房名各自只有**一条**常量：怎么走进这一行的编辑层、输入框与
# 确认键是谁、提交后用哪几个元素判结果、对外长什么样。原先三行各写了一遍
# ritual（#489），新增第四个抽屉字段 = 加一条这样的常量，不必再抄一遍。
#
# 「对外形状」是**逐字冻结**的：三条路历史上的返回 dict 本来就长得不一样
# （话题跳过是 `{'skipped': 'guest_room'}`，公告与房名是
# `{'skipped': True, 'reason': 'guest_room'}`；话题成功是
# `{'success': True, 'topic': …}`，公告成功是
# `{'success': 'Notice restored to: …'}`），命令层与 config.yaml 的响应模板
# 依赖它们，因此这里逐字保留，**不**顺手统一（统一措辞是另一次改动）。


def _topic_result(_manager, result: WriteResult) -> Dict:
    """话题这一次写入的对外形状（与旧的 `TopicManager` 逐字一致）。"""
    if result.outcome is WriteOutcome.SUCCESS:
        return {'success': True, 'topic': result.text}
    if result.outcome is WriteOutcome.SKIPPED:
        return {'skipped': result.reason}
    return {'error': result.reason}


def _notice_result(_manager, result: WriteResult) -> Dict:
    """公告这一次写入的对外形状（与旧的 `NoticeManager` 逐字一致）。"""
    if result.outcome is WriteOutcome.SUCCESS:
        return {'success': f'Notice restored to: {result.text}'}
    if result.outcome is WriteOutcome.SKIPPED:
        return {'skipped': True, 'reason': result.reason}
    return {'error': result.reason}


def _title_result(_manager, result: WriteResult) -> Dict:
    """房名这一次写入的对外形状。

    `update_title` 把它翻译成 `{'ui_updated': True, 'current_title': …}`；
    写 UI 这一层自己仍然报 `{'success': True}`（既有调用点依赖它）。
    """
    if result.outcome is WriteOutcome.SUCCESS:
        return {'success': True}
    if result.outcome is WriteOutcome.SKIPPED:
        return {'skipped': True, 'reason': result.reason}
    return {'error': result.reason}


def _skipped_cooldown(_manager) -> Dict:
    """话题与公告在冷却中时的对外形状（静默跳过，不打日志）。"""
    return {'skipped': 'cooldown'}


def _title_cooldown(manager) -> Dict:
    """房名在冷却中时的对外形状（报字段预算与抽屉表面里更晚的那一个）。"""
    return {
        'cooldown': True,
        'remaining_minutes': manager.get_remaining_cooldown_minutes(),
    }


def _topic_after_success(manager, text: str) -> None:
    """话题写成功：记住已经写进黑板的那一条。"""
    manager.current_topic = text
    manager.logger.info(f'Topic updated successfully to: {text}')


def _notice_after_success(manager, text: str) -> None:
    """公告写成功。"""
    manager.logger.info(f'成功设置notice: {text}')


def _title_before_write(manager, _text: str) -> None:
    """房名写入前的窗口内准备。

    窗口内的顺序是接口的一部分：先纠偏推荐状态/派对类型，再编辑房名。房名
    变更会把公告冲掉，因此写之前先判定并记下上一条。
    """
    manager.sync_while_open()
    notice_check_result = manager._detect_notice_reset()
    if 'error' in notice_check_result:
        manager.logger.warning(f"Notice check failed: {notice_check_result['error']}")
    elif 'detected' in notice_check_result:
        manager.logger.info("System notice reset detected, will restore after title update")


def _title_after_success(manager, text: str) -> None:
    """房名写成功之后的收尾。

    先清掉刚写成功的那条，再按需排队自愈用的默认标题 —— **顺序不能换**：
    审核自愈排在清空之后，它排进去的默认标题才不会被随后的清空吃掉。
    """
    manager.current_title = manager.drafts.pending('title') or text
    manager.logger.info(f'Updated current title to: {manager.current_title}')
    manager.drafts.clear('title')
    manager._recover_from_moderation_loss()
    manager._restore_notice_if_needed()


def _title_after_conflict(manager, _text: str) -> None:
    """提交被拒：先恢复被冲掉的公告，再清掉恢复意图（不许漏进下一次写入）。"""
    manager._restore_notice_if_needed()
    manager._clear_notice_restore()


def _title_after_failure(manager, _text: str) -> None:
    """提交过了但结果认不出来（或 UI 层抛了异常）：恢复意图就此作废。

    入口 / 输入框 / 确认键找不到时这次写入根本没开始，恢复意图留着 —— 下一次
    写房名会重新判定公告有没有被冲掉。
    """
    manager._clear_notice_restore()


# --------------------------------------------------------------------------
# 收掉本行的编辑层
# --------------------------------------------------------------------------
#
# 编辑层是盖住抽屉的弹窗 / 网页：它在屏上时抽屉的元素一个都不在可访问性树里，
# `is_open()` 因此探测不到抽屉 —— 抽屉会话的收尾阶梯（`with_window_open` 的
# finally → `ensure_closed`）一步也不走。编辑层留在屏幕上，房间就被它挡住：
# 聊天补扫找不到 message_list、发消息找不到 input_box_entry，各等满 10 秒后
# 失败（消息丢了），最后只能靠主监控循环盲按返回键救回来。
#
# 所以每一行都得自己把编辑层收掉（真机 2026-12-10 08:34 的话题事故、10:08 的
# 公告事故都是这么来的）。

def _close_topic_layer(manager) -> None:
    """收掉话题的编辑层：它自带一个返回箭头（imgBack）。"""
    manager.drawer_driver.click_element(TOPIC_CLOSE_KEY, timeout=2)


def _close_title_layer(manager) -> None:
    """收掉房名的编辑层：它自带一个返回箭头（iv_back）。"""
    manager.drawer_driver.click_element(TITLE_CLOSE_KEY, timeout=2)


def _close_notice_layer(manager) -> None:
    """收掉公告的编辑层。

    公告编辑层是**网页**：底板与自定义输入页里的文字在原生可访问性树里一个都
    没有（真机 2026-12-10 15:33/15:40：那一帧的树里只有网页容器）。原生树里
    找得到的只有网页容器自己 —— 所以关它只能按比例点网页里的按钮：底板左下角
    「关闭公告」。自定义输入页多一个原生返回箭头，先用它退回底板。

    返回键收不掉它：网页有焦点时返回键被网页吃掉，按了它还在屏上（真机
    2026-12-10 15:21）；而且盲目按返回键会把派对房间按没了。

    点「关闭公告」要一直点到底板真的不在屏上为止：底板刚长出新条目时网页容器
    的高度会变，用旧高度算出来的点会点空（真机 2026-12-10 15:58），底板留在
    屏上就把整个房间挡住了。
    """
    driver = manager.drawer_driver
    if driver.try_find_any((NOTICE_EDITOR_BACK_KEY,)):
        driver.click_element(NOTICE_EDITOR_BACK_KEY, timeout=2)
    click_until(
        driver,
        key=SOUL_WEBVIEW_KEY,
        x_ratio=NOTICE_CLOSE_SHEET_X_RATIO,
        y_ratio=NOTICE_CLOSE_SHEET_Y_RATIO,
        until_key=SOUL_WEBVIEW_KEY,
        until='gone',
        attempts=NOTICE_SHEET_RETRY_ATTEMPTS,
        logger=manager.logger,
    )


def _normalize_notice(text: str) -> str:
    """公告文案的比较口径：空白（含换行）折叠成单个空格再比。

    默认公告是 `U Share I Play\\n分享音乐 享受快乐`，抽屉里那一行读回来的换行
    会被渲染成空格 —— 按原样比会判成「没写进去」。
    """
    return ' '.join((text or '').split())


def _notice_text_matches(manager, text: str) -> Optional[str]:
    """回抽屉核对刚写进去的公告。返回 None = 核对通过；返回一段话 = 没通过的理由。

    「确认提交」之后 App 才把它发出去（真机 2026-12-10 16:17：写完之后重开抽屉
    读到的就是新文案）。发没发出去，抽屉里那一行说了算 —— 读回来还是旧文案，
    就说明这次没写进去，不能报成功：报成功之后草稿就被清掉，这条公告再也不会
    有人去补。

    要**重开**抽屉读：抽屉里那一行是打开时渲染的，写完之后它不会自己刷新
    （真机 2026-12-10 17:26：写完之后读到的还是上一版文案）。开着读到的永远是
    写之前那一版 —— 所以进来时抽屉必须是关着的（调用方保证），这里重新打开读
    一次，读完由这次会话自己关掉。

    读回来还是旧文案时，有两种可能，**一次读分辨不出来**：

    - App 还在同步：写入其实被接受了，新文案还没推到抽屉里。
    - App 拒了：这次写入压根没被接受（App 侧 15 分钟修改锁 / 提交被拒），房间里
      还是原来那条。

    只有「等下去看它有没有自己变成新文案」才能分开：变了 = App 只是慢（等到即
    算成功）；一直不变 = App 拒了。所以这里在核对窗口里反复重开抽屉读。
    （真机 2026-12-10 18:48：App 接受之后新公告**一次采样就读到了**。）
    """
    target = _normalize_notice(text)
    started = time.monotonic()
    deadline = started + manager.get_notice_verify_timeout()
    current = ''
    reads = 0
    while True:
        with manager.with_window_open(
            DEFAULT_ENTRY_KEYS, 'Failed to open room info window'
        ) as open_error:
            if not open_error:
                current = manager._read_notice_text_from_ui()
                reads += 1
                if _normalize_notice(current) == target:
                    if reads > 1:
                        manager.logger.info(
                            f'Notice published after {time.monotonic() - started:.0f}s '
                            f'(the App took a while to sync it): {text}'
                        )
                    return None
        if time.monotonic() >= deadline:
            break
        time.sleep(NOTICE_VERIFY_INTERVAL_SECONDS)
    return _notice_not_published_reason(manager, text, current, reads)


def _notice_not_published_reason(
    manager, text: str, current: str, reads: int
) -> Optional[str]:
    """核对窗口耗尽仍没看到新文案 —— 说清楚是「App 拒了」还是「核不了」。

    读回来的那条要么是 Soul 自己的系统默认公告（房间被系统重置了），要么是
    上一条自定义公告（App 没接受这次写入，房间还是原来那条）。两种都是
    「App 拒了」；App 只是慢的写法在窗口里就变成新文案了，走不到这里。
    """
    if reads == 0:
        # 一次都没读到：抽屉根本打不开，核不了 —— 核不了不判失败（宁可放过，
        # 也不要把一次真成功的写入判成失败）。
        manager.logger.warning(
            f'Notice written but not verified: the room info window could not be '
            f'reopened to read the notice back: {text}'
        )
        return None

    system_notices = manager.get_system_default_notices()
    target_is_default = any(marker in text for marker in system_notices)
    if not current:
        reason = 'App rejected the notice: the room has no notice'
    elif not target_is_default and any(marker in current for marker in system_notices):
        reason = (
            "App rejected the notice: the room notice is back to the system "
            f"default '{current}'"
        )
    else:
        reason = (
            f"App did not publish the notice: the drawer still shows '{current}' "
            f"instead of '{text}'"
        )
    manager.logger.warning(reason)
    return reason


#: 话题那一行：入口 -> 编辑层（两种皮肤）-> 输入 -> 提交 -> 判结果。
TOPIC_SKIN = RowSkin(
    field='topic',
    drawer_entry_keys=TOPIC_ENTRY_KEYS,
    open_error='Failed to find room topic',
    entry_steps=(
        RowStep(
            action='wait_any_click',
            keys=TOPIC_EDIT_ENTRY_KEYS,
            timeout=5,
            error='Failed to find edit topic entry',
        ),
    ),
    input_key='edit_topic_input',
    input_error='Failed to find topic input',
    confirm_key='edit_topic_confirm',
    confirm_error='Failed to find confirm button',
    settle_seconds=lambda manager: manager.topic_settle_seconds,
    probe_keys=TOPIC_SUBMIT_PROBE_KEYS,
    probe_outcomes={
        'edit_topic_confirm': WriteOutcome.CONFLICT,
        'input_box_entry': WriteOutcome.SUCCESS,
    },
    # 话题那条路对认不出来的屏幕是宽容的：打个告警，仍然算写成功（既有行为）。
    unknown_outcome=WriteOutcome.SUCCESS,
    conflict_error='update topic too frequently',
    conflict_log='Update topic too frequently, hide edit topic dialog',
    # 编辑层是弹窗：它在屏上时抽屉的元素一个都不在可访问性树里，抽屉会话的
    # 收尾阶梯看不见它 —— 这一行只能自己把编辑层收掉。
    close_layer=_close_topic_layer,
    exception_log='Error changing topic: {traceback}',
    exception_error='Failed to update topic: {text}',
    after_success=_topic_after_success,
    guard_log='In guest room, skip topic UI update',
    no_pending_result={'skipped': 'no_pending_topic'},
    cooldown_result=_skipped_cooldown,
    to_result=_topic_result,
    attempt_log='Attempting to update topic to {text}',
    flush_success_log='Topic updated successfully to: {text}',
    failure_log='Failed to update topic: {reason}. Will retry in {minutes} minute(s).',
    announce=lambda manager, text: manager._announce_topic(text),
)

#: 公告板设置底板里「自定义 / 修改自定义」按钮的位置（相对网页容器的比例）。
#: 真机 2026-12-10 15:23 抓的底板截图：按钮钉在底板**最下一行的右侧**（720x1480
#: 屏上中心 ≈ (529, 1420)）。底板会随条目数变高变矮，但按钮永远贴着底 ——
#: 所以位置用比例表达，而不是写死像素。
NOTICE_CUSTOMIZE_X_RATIO = 0.7347
NOTICE_CUSTOMIZE_Y_RATIO = 0.9580
#: 底板左下角「关闭公告」的位置（同一张截图：中心 ≈ (190, 1420)）。发完公告
#: 底板还开着 —— 点它把它收掉，别把整个房间挡在后面。
NOTICE_CLOSE_SHEET_X_RATIO = 0.2639
NOTICE_CLOSE_SHEET_Y_RATIO = 0.9580
#: 点网页里的按钮最多点几次：底板长出新条目时网页容器的高度会变，按旧高度
#: 算出来的点会点空 —— 点了没到位就再点（真机 2026-12-10 15:58 偏了 46px）。
NOTICE_SHEET_RETRY_ATTEMPTS = 4
#: 写完之后回抽屉核对公告文案：核对窗口多长（秒）、两次核对隔多久（秒）。
#:
#: 抽屉里公告那一行是**打开时**渲染的，写完不会自己刷新，所以每次核对都得重开
#: 一次抽屉。而「读到旧文案」这件事**一次读分不出来**：App 可能只是还没把新
#: 公告推下来（慢），也可能压根没接受这次写入（拒）。只有等下去看它有没有自己
#: 变成新文案才能分开 —— 变了就算成功（慢而已），一直不变才判成被拒。
#:
#: 实测（真机 2026-12-10 18:48）：App 接受之后新公告**一次采样就读到了** ——
#: 发布到核对通过约 16 秒，绝大部分是抽屉开关与等文本的时间。60 秒的窗口绰绰
#: 有余。窗口长度可以用 `soul.notice_verify_timeout_seconds` 覆盖。
NOTICE_VERIFY_TIMEOUT_SECONDS = 60
NOTICE_VERIFY_INTERVAL_SECONDS = 5

#: 公告那一行：抽屉 -> 「编辑」-> 底板 -> 「自定义」-> 输入 -> 确认（= 发布）
#: -> 「关闭公告」收底板。
NOTICE_SKIN = RowSkin(
    field='notice',
    drawer_entry_keys=DEFAULT_ENTRY_KEYS,
    open_error='Failed to open room info window',
    entry_steps=(
        RowStep(
            action='click',
            key=NOTICE_EDIT_ENTRY_KEY,
            error='Failed to find edit notice entry',
            log='点击了编辑notice入口',
        ),
        # 公告编辑层是**网页**（真机 2026-12-10 15:33：那一帧的可访问性树里
        # 只有 webview_soul，网页里的文字一个都没有）。所以「自定义」那个按钮
        # 没有选择器可点 —— 它在网页里，只能按网页容器的比例点它。
        # 点到自定义输入页真的出来为止：底板刚打开时网页容器的高度还在变，
        # 按旧高度算出来的点会点空（真机 2026-12-10 15:58 那次「发送」偏了
        # 46px 就是这么来的）。
        RowStep(
            action='click_at_until',
            key=SOUL_WEBVIEW_KEY,
            x_ratio=NOTICE_CUSTOMIZE_X_RATIO,
            y_ratio=NOTICE_CUSTOMIZE_Y_RATIO,
            until='appear',
            until_key=NOTICE_CONFIRM_KEY,
            attempts=NOTICE_SHEET_RETRY_ATTEMPTS,
            error='Failed to open notice custom input',
            log='点击了自定义按钮',
        ),
    ),
    input_key=NOTICE_INPUT_KEY,
    input_error='Failed to find notice input',
    confirm_key=NOTICE_CONFIRM_KEY,
    confirm_error='Failed to find confirm button',
    # 「确认提交」**就是发布**（真机 2026-12-10 16:17：点完它，关掉底板重开
    # 抽屉，读到的就是新文案）。发完底板还开着 —— 点它左下角「关闭公告」收掉，
    # 点到底板真的不在屏上为止。
    after_confirm_step=RowStep(
        action='click_at_until',
        key=SOUL_WEBVIEW_KEY,
        x_ratio=NOTICE_CLOSE_SHEET_X_RATIO,
        y_ratio=NOTICE_CLOSE_SHEET_Y_RATIO,
        until='gone',
        until_key=SOUL_WEBVIEW_KEY,
        attempts=NOTICE_SHEET_RETRY_ATTEMPTS,
        error='Failed to close notice sheet',
        log='点击了关闭公告按钮',
    ),
    # 公告没有探测：点完确认（= 发布）就收尾。收尾之后回抽屉核对一遍文案 ——
    # 报成功之后草稿就被清掉，没写进去也得说出来。核对回一个写完之后才打开
    # 的抽屉，并且在核对窗口里等 App 把新公告推下来：App 只是慢 → 算成功；
    # App 拒了 → 报错文案里说清是哪一种。
    probe_keys=(),
    unknown_outcome=WriteOutcome.SUCCESS,
    verify_text=_notice_text_matches,
    # 公告编辑层是网页：写砸了它会留在屏上挡住整个房间（真机 2026-12-10 10:08）。
    # 抽屉会话的收尾阶梯看不见网页 —— 这一行只能自己把它收掉。
    close_layer=_close_notice_layer,
    write_log='准备设置notice: {text}',
    after_type_log='输入了notice内容: {text}',
    after_confirm_log='点击了确认按钮',
    after_close_log='隐藏notice设置对话框',
    exception_log='设置notice时出错: {traceback}',
    exception_error='Failed to update notice to {text}',
    after_success=_notice_after_success,
    guard_log='Skipping notice update in guest room',
    restore_guard_log='Skipping notice restore in guest room',
    no_pending_result={'skipped': 'no_pending_notice'},
    cooldown_result=_skipped_cooldown,
    to_result=_notice_result,
    attempt_log='Attempting to set notice to: {text}',
    flush_success_log='Notice set successfully: {text}',
    failure_log='Failed to set notice: {reason}. Will retry in {minutes} minute(s).',
    announce=lambda manager, text: manager._announce_notice(text),
)

#: 房名那一行：入口（点在元素上缘）-> 输入 -> 提交 -> 判结果。
TITLE_SKIN = RowSkin(
    field='title',
    drawer_entry_keys=DEFAULT_ENTRY_KEYS,
    open_error='Failed to find room title',
    entry_steps=(
        # 标题编辑入口必须点元素上缘（0.25 高度）而不是中心 —— 那是随主题
        # 功能一起上线的既有手势，退化成中心点击就是一次没人要求过的行为变更。
        RowStep(
            action='click_at',
            key=TITLE_EDIT_ENTRY_KEY,
            y_ratio=TITLE_ENTRY_Y_RATIO,
            error='Failed to find edit title entry',
        ),
    ),
    input_key=TITLE_INPUT_KEY,
    input_error='Failed to find title input',
    confirm_key=TITLE_CONFIRM_KEY,
    confirm_error='Failed to find confirm button',
    settle_seconds=lambda manager: manager.title_settle_seconds,
    probe_keys=TITLE_SUBMIT_PROBE_KEYS,
    probe_outcomes={
        TITLE_EDIT_ENTRY_KEY: WriteOutcome.SUCCESS,
        TITLE_CONFIRM_KEY: WriteOutcome.CONFLICT,
    },
    # 房名那条路对认不出来的屏幕是严格的：它是失败（既有行为）。
    unknown_outcome=WriteOutcome.RENDER_FAILED,
    unknown_error='Failed to update title, unknown error',
    conflict_error='Update failed - still in cooldown period',
    conflict_log='Update title too frequently, hide edit title dialog',
    # 编辑层是弹窗：它在屏上时抽屉的元素一个都不在可访问性树里，抽屉会话的
    # 收尾阶梯看不见它 —— 这一行只能自己把编辑层收掉。
    close_layer=_close_title_layer,
    before_type_log='Updating room title: {text}',
    exception_log='Error in title update: {traceback}',
    exception_error='Failed to update title: {text}',
    compose=lambda manager, text: manager.compose_room_title(text),
    before_write=_title_before_write,
    after_success=_title_after_success,
    after_conflict=_title_after_conflict,
    after_failure=_title_after_failure,
    guard_log='Skipping room title UI update in guest room',
    no_pending_result={'skipped': True, 'reason': 'no pending update'},
    cooldown_result=_title_cooldown,
    to_result=_title_result,
    # 房名这条路上原本就没有「开始写了」这一句，也不往公屏播报。
    attempt_log='',
    flush_success_log='',
    failure_log='Failed to update title: {reason}. Will retry in {minutes} minute(s).',
    announce=None,
    # 房名的清空必须与审核自愈连在一起做（先清空、再排队默认标题），因此
    # 清空留在房名自己的成功钩子里，共享的记账路径不重复清。
    clear_draft_on_success=False,
)


class RoomProfileManager:
    """打开、检测、关闭房间信息抽屉，并拥有窗口内的全量审计顺序。

    UI 细节都在注入的端口之后：抽屉与设置面板的物理动作、判定读与前台切换、
    公屏出口、`soul` 段配置。本类只决定顺序、冷却与对外返回面。
    """

    def __init__(
        self,
        handler=None,
        drawer_driver: Optional[RoomProfileDrawerDriverPort] = None,
        settings_driver: Optional[PartySettingsDriverPort] = None,
        room_state=None,
        surface: Optional[RoomProfileSurfacePort] = None,
        config: Optional[ConfigSectionView] = None,
        messenger: Optional[RoomMessenger] = None,
        has_pending_input: Optional[Callable[[], bool]] = None,
        logger=None,
    ):
        self._handler = handler
        self._logger = logger if logger is not None else (handler.logger if handler is not None else None)
        self._room_state = room_state
        self._drawer_driver = drawer_driver
        self._settings_driver = settings_driver
        self._surface = surface
        self._config = config if config is not None else ConfigSectionView('soul', {})
        self._messenger = messenger
        self._has_pending_input = has_pending_input or (lambda: False)
        self._drafts = ProfileDraftStore()
        self.pending_audit_retry = False
        self.last_audit_results: Dict = {}
        # 已经写进黑板的话题。冷启动时为 None，与旧 TopicManager 同义。
        self.current_topic = None
        self.topic_settle_seconds = TOPIC_SETTLE_SECONDS
        # 房名（ADR-0001）。`current_theme` 懒加载成配置里的默认主题；真正的
        # 「用户想写的主题」在草稿库的 pending_theme 上，两者不是一回事。
        self._current_theme = None
        self.current_title = None
        self.is_initialized = False
        # 接地读的退避时刻：读不到就别每拍都吃一次 2 秒的元素等待（心跳是每拍都走的）。
        self._last_grounding_attempt_at = None
        self.pending_ui_update = False
        self.title_settle_seconds = TITLE_SETTLE_SECONDS
        # 改房名会把公告冲成系统默认文案：这里只负责**判定**并记下上一条，
        # 写入归同一模块的 restore_notice（用户故事 #6）。
        self.pending_notice_restore = False
        self.restore_notice_content = None

    @property
    def handler(self):
        return self._handler

    @property
    def drafts(self) -> ProfileDraftStore:
        """三个字段的冷却与待写入文案。"""
        return self._drafts

    @property
    def logger(self):
        if self._logger is None:
            self._logger = (
                self._handler.logger
                if self._handler is not None
                else logging.getLogger("RoomProfileManager")
            )
        return self._logger

    @property
    def drawer_driver(self):
        """抽屉 UI 端口。None 表示尚未装配适配器（离线装配或接线漏了）。"""
        return self._drawer_driver

    @property
    def settings_driver(self):
        """派对设置面板 UI 端口（推荐分发的真实所在地，#456）。"""
        return self._settings_driver

    @property
    def surface(self):
        """抽屉之外的判定读与前台切换端口。"""
        return self._surface

    def adopt_handler(
        self,
        handler,
        drawer_driver=None,
        settings_driver=None,
        *,
        surface=None,
        config=None,
        messenger=None,
    ) -> None:
        """把 handler（可选地连同它的端口）接过来。

        正常装配由组合根一次做完；测试可以从这里换一套 handler 与端口。
        """
        if handler is not None:
            self._handler = handler
            self._logger = handler.logger if handler.logger is not None else self._logger
        if drawer_driver is not None:
            self._drawer_driver = drawer_driver
        if settings_driver is not None:
            self._settings_driver = settings_driver
        if surface is not None:
            self._surface = surface
        if config is not None:
            self._config = config
        if messenger is not None:
            self._messenger = messenger

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------

    def is_open(self) -> bool:
        """窗口（抽屉）当前是否开着。端口未装配时一律回答「关着」。"""
        driver = self.drawer_driver
        if driver is None:
            return False
        return bool(driver.is_open())

    def ensure_open(
        self,
        entry_keys: Optional[Sequence[str]] = None,
        error_message: Optional[str] = None,
    ) -> Optional[dict]:
        """确保窗口已打开；已开着则直接返回。

        Args:
            entry_keys: 打开入口，默认 chat_room_title -> room_topic
            error_message: 打不开时返回给调用方的文案。调用方原样传入自己面向
                           用户的报错文本，以免统一入口后改变聊天气泡里的报错。

        Returns:
            error dict 表示打不开，None 表示窗口可用。
        """
        if self.is_open():
            return None

        driver = self.drawer_driver
        if driver is None:
            if self.handler is None:
                return {'error': error_message or 'Soul handler is not available'}
            # handler 在、端口不在：这是组合根漏了接线，不是业务失败。
            # 悄悄降级成「App 不可用」会让生产环境的抽屉写入整条链路静默失效。
            raise RuntimeError(
                "RoomProfileManager drawer actions require a RoomProfileDrawerDriverPort adapter; "
                "construct RoomProfileManager with drawer_driver=... at the composition root."
            )

        for entry_key in entry_keys or DEFAULT_ENTRY_KEYS:
            result = driver.open_drawer(
                entry_key,
                error_message=error_message or f'Failed to open room info window via {entry_key}',
            )
            if not (isinstance(result, dict) and "error" in result):
                return None
            self.logger.warning(f"Room info window entry '{entry_key}' failed, trying next entry")

        return {'error': error_message or 'Failed to open room info window'}

    def ensure_closed(self) -> None:
        """确保窗口已关闭，恢复至主房间界面。

        优先使用 UI 正规关窗操作（点遮罩关抽屉）；仅在抽屉关窗未成功且弹窗标志
        依然存留时，才使用 press_back() 作为最后的保底防御，防止因过快盲按
        press_back() 导致误退出派对房间。
        """
        try:
            if not self.is_open():
                return

            self.logger.info("Room info window is open, attempting to close via close_drawer UI action")
            if self._require_driver().close_drawer():
                self.logger.info("Successfully closed room info window via close_drawer")
                return

            self.logger.warning("close_drawer did not close room info window, falling back to press_back")
            self._require_driver().press_back()
        except Exception as e:
            self.logger.warning(f"Error ensuring room info window closed: {e}")

    @contextmanager
    def with_window_open(
        self,
        entry_keys: Optional[Sequence[str]] = None,
        error_message: Optional[str] = None,
    ) -> Iterator[Optional[dict]]:
        """窗口开着的上下文：需要时才打开，且只关掉自己打开的那一次。

        Args:
            entry_keys: 打开入口，默认 chat_room_title -> room_topic。
            error_message: 打不开时返回给调用方的文案，透传给 `ensure_open`，
                以免统一入口后改变聊天气泡里的报错。

        Yields:
            error dict（打开失败）或 None（窗口可用、可以开始编辑）。
            打开失败时不会 yield 一个「假装开着」的窗口，调用方据此提前返回。
        """
        if self.is_open():
            yield None
            return

        open_error = self.ensure_open(entry_keys, error_message)
        if open_error:
            yield open_error
            return

        try:
            yield None
        finally:
            self.ensure_closed()

    def close_with_back(self) -> None:
        """关掉编辑层后回到主界面：先按一次返回，必要时再按一次。

        用于「编辑对话框之上还有一层抽屉」的场景（例如推荐分发选项）。
        """
        try:
            self._require_driver().press_back()
            if self.is_open():
                self.logger.info("Room info window still visible after back, pressing back again to exit")
                self._require_driver().press_back()
        except Exception as e:
            self.logger.warning(f"Error closing room info window with back: {e}")

    def _require_driver(self) -> RoomProfileDrawerDriverPort:
        driver = self.drawer_driver
        if driver is None:
            raise RuntimeError(
                "RoomProfileManager drawer actions require a RoomProfileDrawerDriverPort adapter; "
                "construct RoomProfileManager with drawer_driver=... at the composition root."
            )
        return driver

    # ------------------------------------------------------------------
    # 抽屉行编辑器：三条写 UI 的纵切共用同一个 ritual
    # ------------------------------------------------------------------
    #
    # 话题 / 公告 / 房名在抽屉里各占一行，各有各的「怎么走进编辑层」，但
    # 「打开编辑层 → 写入 → 提交 → 等落地 → 判结果 → 收尾」是同一段 ritual。
    # #489 把那一段收成了抽屉行编辑器（`row_editor`），这里只剩三样东西：
    #
    # - 皮肤（`TOPIC_SKIN` / `NOTICE_SKIN` / `TITLE_SKIN`）：一行抽屉的全部数据；
    # - `_edit_row`：写一行，返回唯一的结局类型；
    # - `_flush_row`：三个心跳共用的记账路径。
    #
    # 抽屉会话仍然只由本模块拥有（ADR-0001）：编辑器的 `with_window_open` 就是
    # 本模块的那一个，调用方不必知道锁与会话的事。

    def _row_editor(self) -> RowEditor:
        """抽屉行编辑器。它只做物理动作；记账与对外形状仍归本模块。"""
        return RowEditor(self)

    def _edit_row(self, skin: RowSkin, text: str) -> WriteResult:
        """写一行抽屉，返回唯一的结局类型。

        Args:
            skin: 这一行的皮肤（话题 / 公告 / 房名）。
            text: 这一次要写进去的文字（房名写进去的是 `{theme}｜{title}`）。
        """
        return self._row_editor().edit_row(skin, text)

    def _flush_row(self, skin: RowSkin, text: str) -> Dict:
        """三个心跳共用的记账路径。

        「没写就别记账；写成了清草稿并播报；写砸了留着草稿等下个冷却」只有
        这一份，三个字段共享，因此不可能有哪个字段忘了 `mark_attempted` 或者
        把「跳过」当成「写成功了」。

        Args:
            skin: 这一行的皮肤（字段名、对外形状、日志文案都在里面）。
            text: 这一次要写进去的文字。
        """
        # 别人房间里一个点击都不许发生。守卫问在**预算之前**（预算没到就轮询，
        # 草稿永远留在队列里，下一拍再试一次）且**不打日志** —— 这一条被心跳
        # 反复走到，刷屏属于缺陷而不是信息（真机 2026-12-11 03:01:46 起的
        # 「Attempting to update topic to …」+「In guest room, skip topic UI
        # update」刷屏就是它）。
        skipped = self._row_editor().guard()
        if skipped is not None:
            return skin.to_result(self, skipped)

        # 表面正热就别去开这个头：一次被拒要罚一整个字段周期，多等 60 秒买得到。
        try:
            self.drafts.require_can_start(skin.field)
        except ProfileCooldown:
            return skin.cooldown_result(self)

        # 待发动作让位于操作员命令：不写 UI、不推进预算、不清草稿、不播报。
        if self._has_pending_input():
            return skin.to_result(
                self, WriteResult(WriteOutcome.SKIPPED, reason='operator_pending')
            )

        if skin.attempt_log:
            self.logger.info(skin.attempt_log.format(text=text))

        outcome = self._edit_row(skin, text)

        if outcome.outcome is WriteOutcome.SKIPPED:
            # 没写就别记账：别人房间里一个点击都没发生，草稿留着、预算留着，
            # 等真的能写的那一轮再算。写成「跳过之后照样 mark_attempted」会让
            # 一条用户明确要求的变更静静排队 5/10/15 分钟，还往公屏播报一条
            # 根本没发生过的变更。
            return skin.to_result(self, outcome)

        # UI 调用自己把异常收敛成结局，因此「先写再推进」。
        self.drafts.mark_attempted(skin.field)

        if outcome.outcome is WriteOutcome.SUCCESS:
            if skin.clear_draft_on_success:
                self.drafts.clear(skin.field)
            if skin.flush_success_log:
                self.logger.info(skin.flush_success_log.format(text=text))
            if skin.announce is not None:
                skin.announce(self, text)
        else:
            # 失败：保留排队的内容，等下一次冷却到期后重试
            self.logger.warning(
                skin.failure_log.format(
                    reason=outcome.reason,
                    minutes=self.drafts.cooldown_minutes(skin.field),
                )
            )

        return skin.to_result(self, outcome)

    # ------------------------------------------------------------------
    # 字段草稿：排队 -> 冷却 -> 写 UI
    # ------------------------------------------------------------------
    #
    # 话题（#390）、公告（#391）、房名（#392）三条都已经是完整纵切：`set_xxx`
    # 排队、`update_xxx` 在冷却到期后经端口写 UI。推荐分发**不走**草稿库 ——
    # 它是一个没有预算的一次性开关，`set_recommendation` 当场就写（#393）。

    @property
    def room_state(self):
        """推荐分发与派对类型在 `RoomState` 里的真实状态记录。

        模块内部的记账通道。**外部调用方请用 `recommendation_enabled` 那个直接
        答案** —— `RoomState` 留在本模块背后，命令层不该伸手进去摸。
        """
        return self._room_state

    @property
    def recommendation_enabled(self) -> Optional[bool]:
        """推荐分发当前状态；`None` 表示还没从 UI 读到过。

        `:recommend` 需要知道「现在是开是关」才能决定 toggle 往哪边走，因此这
        是模块边界上唯一对外的一个纯读出口。语义与 `RoomState` 上那份记录
        逐字一致：读接口不复制状态，复制就会出现两个真相。

        `RoomState` 还没装配时（离线装配 / 测试替身）读出来同样是 `None` ——
        没有记录可问，「还没从 UI 读到过」正是这个意思。与本模块
        `ensure_synced_on_return` 里的同一处判断同源。
        """
        if self.room_state is None:
            return None
        return self.room_state.recommendation_enabled

    def get_topic_status(self) -> Dict:
        """`:topic` 无参数那一支的状态面。

        返回结构与旧 `TopicManager.get_status` 逐字一致（`current_topic` /
        `next_topic` / `remaining_time`），`TopicCommand` 的回复拼装因此不变。
        """
        result = {
            'current_topic': self.current_topic or 'None',
            'next_topic': self.drafts.pending('topic') or 'None',
            'remaining_time': None,
        }
        if self.drafts.has_pending('topic'):
            # 对外报的是「真的还能等多久」，所以抽屉表面的节奏也要算进来。
            result['remaining_time'] = self.drafts.minutes_until_write('topic')
        return result

    def set_topic(self, topic: str, requester: str = None) -> Dict:
        """安排房间话题变更。

        与 `TopicManager.change_topic` 的返回文案逐字一致，config.yaml 的话题
        响应模板 `"{topic}"` 因此不必改。切前台的动作保留在这里（话题这一条
        原本就在 manager 里做，标题/主题/公告那几条在命令里做）。真正写 UI 是
        `update_topic` 的事 —— 冷却中的话题要等下一次心跳。

        Args:
            topic: 话题文案。
            requester: 谁提的这条话题。**鉴权不在这里判** —— ACL 由上游的
                `@guest_room_guard` 与 `RolePolicy` 负责；这个参数只用于把发起人
                记进「话题确实排进队列了」这条行为日志。
        """
        if not self.surface.switch_to_app():
            return {'error': 'Failed to switch to Soul app'}

        self.logger.info("Switched to Soul app")

        # 清理话题文本: 支持半角和全角竖线及括号
        new_topic = clean_banner_text(topic, TOPIC_MAX_LENGTH)
        self.drafts.set_pending('topic', new_topic)

        if self.drafts.can_start_write('topic'):
            self.logger.info(
                f'Topic {new_topic} queued by {requester or "system"}, will be updated soon'
            )
            return {'topic': f'{new_topic}. Topic will update soon'}

        remaining_minutes = self.drafts.minutes_until_write('topic')
        self.logger.info(
            f'Topic {new_topic} queued by {requester or "system"} '
            f'will be updated in {remaining_minutes} minutes'
        )
        return {'topic': f'{new_topic}. Topic will update in {remaining_minutes} minutes'}

    def update_topic(self) -> Dict:
        """心跳：冷却到期且有排队话题时，把它写进黑板。

        提前返回都不打日志 —— 这是被 `:topic` 的定时轮询反复走到的分支，
        按 AGENTS.md 的日志铁律，刷屏属于缺陷而不是信息。

        `skipped`（别人房间）**不是**一次失败的尝试：那个房间里一个点击都没发生，
        因此既不清草稿也不推进冷却时钟，也不往公屏播报。与 `update_notice` 同。

        Returns:
            `{'skipped': 'no_pending_topic'}` / `{'skipped': 'cooldown'}` /
            写 UI 的结果 dict。
        """
        topic = self.drafts.pending('topic')
        if not topic:
            return dict(TOPIC_SKIN.no_pending_result)

        return self._flush_row(TOPIC_SKIN, topic)

    def _write_topic_in_drawer(self, topic: str) -> Dict:
        """把话题写进黑板：抽屉会话由 `with_window_open` 独占。

        测试接缝（兼容入口）：生产路径是 `_flush_row` → `_edit_row`，不经这里；
        既有测试直接调用本方法来单驱这一行。

        ritual 在抽屉行编辑器里（`edit_row`），这一行只是它的话题皮肤。这里
        返回的是**这一行的对外形状**（dict），与旧 `TopicManager._update_topic_ui`
        逐字一致。

        与旧实现相比只改一件事：收尾不再盲按 `press_back()`。旧实现在成功、
        失败、风险提示三条路上分别连按 3 / 2 / 3 次返回键；按多了会直接退出
        派对房间（spec 用户故事 #12）。现在统一由 `with_window_open` 的
        `finally` 走 `ensure_closed()` 阶梯：自己没有打开抽屉就一次都不按；
        自己打开的就先点遮罩关；只有遮罩关不掉才退化为一次保底返回键。

        Returns:
            `{'success': True, 'topic': topic}`，或带 `error` 的 dict。异常一律
            转成 error dict —— 走 `update_topic` 的失败分支保留草稿重试。
        """
        return TOPIC_SKIN.to_result(self, self._edit_row(TOPIC_SKIN, topic))

    def _announce_to_screen(self, message: str, *, what: str) -> None:
        """往公屏发一条；未装配出口或发送失败都只记日志，不影响调用方的结果。

        话题与公告两处播报是同一个形状：句子的内容因字段而异，「怎么发」完全
        一样（未装配就静默跳过，发送抛异常只记 warning，绝不把已经写成功的字段
        变成一次失败）。
        """
        if self._messenger is None:
            return
        try:
            self._messenger.send_screen_message(message)
        except Exception as e:
            self.logger.warning(f"Failed to announce {what}: {e}")

    def _announce_topic(self, topic: str) -> None:
        """写成功后往公屏发一条，与旧 `TopicManager.update` 同一句话。"""
        self._announce_to_screen(f"Updating topic to {topic}", what="topic update")

    def _announce_notice(self, notice: str) -> None:
        """写成功后往公屏发一条，与旧 `NoticeCommand.update` 同一句话。"""
        self._announce_to_screen(f'Notice updated to: {notice}', what="notice update")

    def _notice_cooldown_result(self, notice: str) -> Dict:
        """冷却中排队公告的返回面（`set_notice` 与 `restore_notice` 同一形状）。

        四个键与既有实现逐字一致，config.yaml 的公告响应模板因此不必改。之所以
        收成一处：两处的差别只在**排队的时机**（`set_notice` 先排队再问冷却，
        `restore_notice` 只在冷却中才排队），返回面本身没有理由分叉。
        """
        remaining_minutes = self.drafts.minutes_until_write('notice')
        return {
            'cooldown': True,
            'remaining_minutes': remaining_minutes,
            'pending_notice': notice,
            'message': f'Notice will be updated in {remaining_minutes} minutes',
        }

    def set_notice(self, notice: str, requester: str = None) -> Dict:
        """安排派对公告变更。

        与话题那条纵切同形：**这里只排队，不碰 UI**。真正写 UI 是 `update_notice`
        的事 —— 冷却中的公告要等下一次心跳。返回文案与旧
        `NoticeManager.set_notice_with_cooldown` 的冷却分支逐字一致，因此
        config.yaml 的公告响应模板不需要改。

        Args:
            notice: 公告文案。
            requester: 谁提的这条公告。**鉴权不在这里判** —— ACL 由上游的
                `@guest_room_guard` 与 `RolePolicy` 负责；这个参数只用于把发起人
                记进「公告确实排进队列了」这条行为日志。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            self.logger.info("Skipping notice update in guest room")
            return {'skipped': True, 'reason': 'guest_room'}

        self.drafts.set_pending('notice', notice)

        if not self.drafts.can_start_write('notice'):
            result = self._notice_cooldown_result(notice)
            self.logger.info(
                f"Notice queued by {requester or 'system'} but in cooldown, "
                f"{result['remaining_minutes']} minutes remaining."
                f" Notice will be set: {notice}"
            )
            return result

        self.logger.info(
            f'Notice {notice} queued by {requester or "system"}, will be updated soon'
        )
        return {
            'success': True,
            'notice': notice,
            'message': 'Notice will be updated soon',
        }

    def update_notice(self) -> Dict:
        """心跳：冷却到期且有排队公告时，把它写进房间信息抽屉。

        提前返回都不打日志 —— 这是被 `:notice` 的定时轮询反复走到的分支，
        按 AGENTS.md 的日志铁律，刷屏属于缺陷而不是信息。

        `skipped`（别人房间）**不是**一次失败的尝试：那个房间里一个点击都没发生，
        因此既不清草稿也不推进冷却时钟，也不往公屏播报。写成「跳过之后照样
        `mark_attempted`」会让一条用户明确要求的公告静静排队 15 分钟，
        甚至往公屏播报一条没发生过的变更。

        Returns:
            `{'skipped': 'no_pending_notice'}` / `{'skipped': 'cooldown'}` /
            写 UI 的结果 dict。
        """
        notice = self.drafts.pending('notice')
        if not notice:
            return dict(NOTICE_SKIN.no_pending_result)

        return self._flush_row(NOTICE_SKIN, notice)

    def restore_notice(self, notice: str) -> Dict:
        """房名变更把公告冲掉之后的恢复（用户故事 #6）。

        与 `set_notice` 的差别只有一条：这里**当场写**，因为调用方（房名流程）
        手上正开着抽屉，且必须在这次房名写入结束之前把公告补回去。预算被占用
        时的行为与 `set_notice` 一致：排队，等冷却到期由 `update_notice` 写。

        别人房间里返回 `skipped` 且不推进时钟 —— 同 `update_notice` 的理由。
        守卫问在预算之前：预算没到就会把这条公告排进队列，而在别人房间里这条
        草稿永远写不出去（编辑器每次都跳过）。
        """
        skipped = self._row_editor().guard(NOTICE_SKIN.restore_guard_log)
        if skipped is not None:
            return NOTICE_SKIN.to_result(self, skipped)

        if not self.drafts.can_apply_now('notice'):
            self.drafts.set_pending('notice', notice)
            result = self._notice_cooldown_result(notice)
            self.logger.info(
                f"Notice restore in cooldown, {result['remaining_minutes']} minutes remaining."
                f" Notice will be set: {notice}"
            )
            return result

        self.logger.info(f'Restoring notice to: {notice}')
        outcome = self._edit_row(NOTICE_SKIN, notice)

        if outcome.outcome is WriteOutcome.SKIPPED:
            return NOTICE_SKIN.to_result(self, outcome)

        self.drafts.mark_attempted('notice')

        if outcome.outcome is WriteOutcome.SUCCESS:
            self.drafts.clear('notice')
            self.logger.info(f'Notice restored successfully: {notice}')
        else:
            self.drafts.set_pending('notice', notice)
            self.logger.warning(
                f'Failed to restore notice: {outcome.reason}. '
                f'Will retry in {self.drafts.cooldown_minutes("notice")} minute(s).'
            )

        return NOTICE_SKIN.to_result(self, outcome)

    def _write_notice_in_drawer(self, notice: str) -> Dict:
        """把公告写进抽屉：公告入口 -> 自定义 -> 输入 -> 提交 -> 收起公告层。

        测试接缝（兼容入口）：生产路径是 `_flush_row` → `_edit_row`，不经这里；
        既有测试直接调用本方法来单驱这一行。

        ritual 在抽屉行编辑器里（`edit_row`），这一行只是它的公告皮肤。这里
        返回的是**这一行的对外形状**（dict），与旧 `NoticeManager` 逐字一致。

        整段复用端口已有的原语（点元素 / 等任意元素 / 写输入框），没有为公告
        增加任何新原语。抽屉本身的开关归 `with_window_open`：窗口是它打开的就
        由它关，外层开着的就原样留着。

        Returns:
            `{'success': f'Notice restored to: {notice}'}`，带 `error` 的 dict，
            或 `{'skipped': True, 'reason': 'guest_room'}`。异常一律转成 error
            dict —— 走 `update_notice` / `restore_notice` 的失败分支保留草稿重试。
        """
        return NOTICE_SKIN.to_result(self, self._edit_row(NOTICE_SKIN, notice))

    async def set_default_notice(self) -> Dict:
        """开房之后把配置里的默认公告排进去。

        与旧 `NoticeManager.set_default_notice` 同一个返回面（`success` /
        `cooldown` / `skipped` / `error`），因此 `PartyManager` 那句
        「默认notice设置成功」不需要改。写入同样走草稿库：15 分钟预算被用户
        的 `:notice` 占着时，默认公告排队而不是覆盖它。
        """
        try:
            default_notice = self._config.value('default_notice')
            if not default_notice:
                self.logger.warning("未找到default_notice配置")
                return {'error': 'No default_notice configuration found'}

            self.logger.info(f"准备设置默认notice: {default_notice}")

            # 等待界面稳定
            await asyncio.sleep(3)

            result = self.set_notice(default_notice)
            if 'success' in result:
                self.logger.info(f"成功设置默认notice: {default_notice}")
            else:
                self.logger.warning(
                    f"设置默认notice失败: {result.get('error', 'Unknown error')}"
                )

            return result

        except Exception as e:
            self.logger.error(f"设置默认notice时出错: {traceback.format_exc()}")
            return {'error': f'Failed to set default notice: {str(e)}'}

    def get_system_default_notices(self) -> List[str]:
        """系统默认公告文案：房间公告里出现这些内容说明被系统重置了。"""
        notices = self._config.value('system_default_notices')
        if notices is not None:
            return list(notices)
        return list(SYSTEM_DEFAULT_NOTICES_FALLBACK)

    def get_notice_verify_timeout(self) -> float:
        """核对窗口多长（秒）：要盖住 App 把新公告推到抽屉里的那段时间。"""
        return float(
            self._config.value(
                'notice_verify_timeout_seconds', NOTICE_VERIFY_TIMEOUT_SECONDS
            )
        )

    def get_default_notice(self) -> str:
        """默认公告文案，被系统重置后恢复成它。"""
        return self._config.value('default_notice', DEFAULT_NOTICE_FALLBACK)

    def _read_notice_text_from_ui(self) -> str:
        """读一次抽屉里当前公告的文案（判定读由注入口完成）。"""
        if self.surface is None:
            return ""
        return self.surface.read_notice_text()

    def _audit_notice_in_open_window(self) -> Dict:
        """窗口已开着时的公告核对：被系统重置就就地恢复默认公告。

        抽屉由外层（全量审计）打开，本方法只在自己的会话里编辑那一行 —— 因此
        「核对并修正」与房名/话题的纠正发生在同一次抽屉会话内。
        """
        try:
            driver = self.drawer_driver
            if driver is None:
                return {'skipped': 'not_initialized'}

            # 等待 edit_notice_entry 呈现（支持在前一步刚执行过房间类型切换后的界面过渡）
            if driver.wait_for_any([NOTICE_EDIT_ENTRY_KEY], timeout=2) is None:
                return {'skipped': 'edit_notice_entry not visible'}

            current_text = self._read_notice_text_from_ui()
            # 没有行为触发的探测，按日志铁律只留在 DEBUG。
            self.logger.debug(f"Inspected room notice text from UI: '{current_text}'")

            system_notices = self.get_system_default_notices()

            is_reset = not current_text or any(
                system_notice in current_text for system_notice in system_notices
            )

            if not is_reset:
                return {'status': 'notice_normal', 'current_text': current_text}

            default_notice = self.get_default_notice()
            self.logger.info(
                f"Notice reset detected in dialog ('{current_text}'), "
                f"restoring default notice: {default_notice}"
            )

            # 写入走公告那一行共用的皮肤（`NOTICE_SKIN`）：公告编辑层是网页，
            # 「自定义」与「关闭公告」都在网页里，只能按比例点 —— 那套 ritual
            # 只此一份，这里不再抄第二遍。
            outcome = self._edit_row(NOTICE_SKIN, default_notice)
            if outcome.outcome is not WriteOutcome.SUCCESS:
                return {'error': outcome.reason}

            self.drafts.mark_attempted('notice')
            self.drafts.clear('notice')
            self.logger.info(
                f"Successfully restored notice in room info window to: {default_notice}"
            )
            return {'success': True, 'restored_notice': default_notice}
        except Exception:
            self.logger.error(f"Error in _audit_notice_in_open_window: {traceback.format_exc()}")
            return {'error': str(traceback.format_exc())}

    def set_title(self, title: str, theme: Optional[str] = None, requester: str = None) -> Dict:
        """安排房间标题变更；`theme` 给了就一起改主题。

        与话题/公告两条纵切同形：**这里只排队，不碰 UI**。真正写 UI 是
        `update_title` 的事 —— 冷却中的房名要等下一次心跳。返回文案与既有实现
        逐字一致（config.yaml 的标题响应模板是 `"{title}"`）。主题非法时直接返回
        主题的错误，且不排队标题 —— 与既有实现同一个次序。

        Args:
            title: 标题文案。
            theme: 一起改的主题；`None` 表示只改标题。**注意它在 `requester`
                之前** —— 契约里的 `set_title(title, requester=None)` 是按只改标题
                那条纵切写的，本方法原本就带一个可选的 `theme`，因此 `requester`
                排在其后以保持既有调用点不破。传 `theme` 请用关键字。
            requester: 谁提的这次房名变更。**鉴权不在这里判** —— ACL 由上游的
                `@guest_room_guard` 与 `RolePolicy` 负责；这个参数只用于把发起人
                记进「房名确实排进队列了」这条行为日志。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            self.logger.info("Skipping set_title in guest room")
            return {'skipped': True, 'reason': 'guest_room'}

        if theme:
            theme_result = self.set_theme(theme, requester=requester)
            if 'error' in theme_result:
                return theme_result

        new_title = clean_banner_text(title, TITLE_MAX_LENGTH)
        self.drafts.set_pending('title', new_title)

        if not self.drafts.can_start_write('title'):
            remaining_minutes = self.drafts.minutes_until_write('title')
            self.logger.info(
                f'Title {new_title} queued by {requester or "system"} '
                f'will be updated in {remaining_minutes} minutes'
            )
            return {'title': f'{new_title}. Title will update in {remaining_minutes} minutes'}

        self.logger.info(
            f'Title {new_title} queued by {requester or "system"}, will be updated soon'
        )
        return {'title': f'{new_title}. Title will update soon'}

    def set_theme(self, theme: str, requester: str = None) -> Dict:
        """校验并记录一个待生效的主题。

        主题不单独占冷却预算：它只是房名草稿的前缀（ADR-0001 的共享冷却）。
        校验规则与既有实现逐字一致，**包括长度判定在 strip 之前**这条既有的怪癖
        —— `set_theme("  听歌  ")` 因为原始长度 6 > 2 而被拒，不在这里「顺手修正」。

        Args:
            theme: 主题文案，最多两个字符。
            requester: 谁提的这次主题变更。**鉴权不在这里判** —— ACL 由上游的
                `@guest_room_guard` 与 `RolePolicy` 负责；这个参数只用于把发起人
                记进「主题确实变了」这条行为日志。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {'error': '他人房间模式下不可修改房间主题'}

        try:
            new_theme = validate_theme(theme)
        except InvalidRoomName as error:
            return {'error': str(error)}

        old_theme = self.drafts.pending_theme()
        if old_theme != new_theme:
            self.drafts.set_pending_theme(new_theme)
            # 与既有实现同一个次序：主题一变，UI 就得跟着重写整条房名。
            self.current_theme = new_theme
            self.pending_ui_update = True
            self.logger.info(
                f'Theme updated from {old_theme} to {new_theme} '
                f'by {requester or "system"}, pending UI update'
            )
        else:
            # 主题没变不算「没有触发行为」：`:theme` 是一次用户动作，不是监控轮询，
            # 用户需要看到自己那条指令被受理了。因此这里保留 INFO。
            self.logger.info(f'Theme unchanged: {new_theme}')

        return {
            'success': True,
            'theme': new_theme,
            'old_theme': old_theme,
        }

    def verify_theme(self, expected_theme: str) -> Dict:
        if self.current_theme == expected_theme:
            self.logger.info(f'Theme verification passed: {expected_theme}')
            return {'success': True, 'theme': self.current_theme}
        self.logger.error(f'Theme verification failed: expected {expected_theme}, got {self.current_theme}')
        return {'error': f'Theme verification failed: expected {expected_theme}, got {self.current_theme}'}

    def reset_theme(self) -> Dict:
        return self.set_theme(self.get_default_theme())

    # ------------------------------------------------------------------
    # 房名：状态面
    # ------------------------------------------------------------------

    @property
    def current_theme(self):
        """当前生效的主题。没从 UI 读到过之前是配置里的默认主题。"""
        if self._current_theme is None:
            self._current_theme = self.get_default_theme()
        return self._current_theme

    @current_theme.setter
    def current_theme(self, value):
        self._current_theme = value

    def get_default_theme(self) -> str:
        return self._config.value('default_theme', DEFAULT_THEME_FALLBACK)

    def get_default_title(self) -> str:
        return self._config.value('default_title', DEFAULT_TITLE_FALLBACK)

    def get_current_theme(self):
        return self.current_theme

    def get_current_title(self):
        return self.current_title

    def get_next_title(self):
        return self.drafts.pending('title')

    def can_update_now(self):
        """房名**自己**的 10 分钟预算够不够（不含抽屉表面节奏）。"""
        return self.drafts.can_apply_now('title')

    def get_remaining_cooldown_minutes(self):
        """距离房名真的能写还差几分钟：字段预算与抽屉表面里更晚的那一个。

        `:theme` / `:title` 的「剩余更新时间」读的是这个数 —— 报 0 会被读成
        「马上就能写」，而那正是撞上一次被拒、再被罚 10 分钟的起点。
        """
        return self.drafts.minutes_until_write('title')

    def has_pending_ui_update(self):
        return self.pending_ui_update

    def clear_pending_ui_update(self):
        self.pending_ui_update = False
        self.logger.info('Cleared pending theme UI update flag')

    def get_title_to_update(self):
        """这一次要写进 UI 的标题（不含主题）。

        有排队标题就用它；只有主题变了就用当前标题 —— 主题变更必须重写整条房名，
        否则 Soul 侧的主题不会跟着变。两者都没有且没初始化过，才去 UI 读一次。
        """
        if self.drafts.pending('title'):
            return self.drafts.pending('title')
        if self.current_title:
            return self.current_title
        if not self.is_initialized:
            return self._parse_title_from_ui()
        return None

    def compose_room_title(self, title: Optional[str] = None) -> str:
        """把草稿合成房间名 `{theme}｜{title}`（ADR-0001 不变量）。

        分隔符是全角 `｜`（U+FF5C）。用的是**写入时真正生效的主题**：排队的主题，
        没排过就用当前主题（配置默认，或从 UI 读到的主题）—— 否则冷启动后第一次
        改标题会写成 `None｜标题`。
        """
        if title is None:
            title = self.drafts.pending('title')
        return compose_room_name(
            self.drafts.pending_theme() or self.current_theme, title
        )

    def parse_room_title(self, room_title_text: str):
        """从 UI 读到的房间名里拆出 `(主题, 标题)`；没有分隔符则 None。

        分隔符是全角 `｜`（U+FF5C），`split(sep, 1)` 只切第一个 —— 与既有实现
        逐字一致，因此标题里若还有分隔符，它会连同后半段一起留在标题里。
        """
        return self.drafts.parse_room_title(room_title_text)

    # ------------------------------------------------------------------
    # 房名：从 UI 读回真实值
    # ------------------------------------------------------------------

    def initialize_from_ui(self) -> Dict:
        """从 UI 读一次真实房名，填出 `(主题, 标题)`。

        抽屉开着就读抽屉里那一行，没开就读主界面的 `chat_room_title`（判定读，
        不开窗、不点击）—— 回房/建房后的接地走的就是这条只读路径。

        有主题在排队时**不**用 UI 覆盖主题 —— 那会顶掉用户刚下的指令。
        """
        if self.is_initialized:
            self.logger.info("Room name already initialized, skipping UI initialization")
            return {'success': True, 'theme': self.current_theme, 'already_initialized': True}

        room_title_text = self._read_room_title_text_from_ui()
        if not room_title_text:
            return {'error': 'Room title element or text not found'}

        parsed = self.parse_room_title(room_title_text)
        if parsed:
            theme_part, title_part = parsed
            if not self.pending_ui_update:
                self.current_theme = theme_part
            self.current_title = title_part
            self.is_initialized = True
            self.logger.info(f'Initialized room name from UI: theme={self.current_theme}, title={self.current_title}')
            return {'success': True, 'theme': self.current_theme, 'title': self.current_title, 'initialized': True}

        self.current_title = room_title_text
        self.is_initialized = True
        self.logger.info(f'Initialized title from UI (no theme): {room_title_text}')
        return {'success': True, 'title': room_title_text, 'initialized': True}

    def _in_grounding_backoff(self) -> bool:
        """上一次接地尝试失败后，`GROUNDING_RETRY_SECONDS` 之内不再重试。"""
        if self._last_grounding_attempt_at is None:
            return False
        deadline = self._last_grounding_attempt_at + timedelta(seconds=GROUNDING_RETRY_SECONDS)
        return datetime.now() < deadline

    def invalidate_ui_state(self) -> None:
        """作废「从 UI 读回来」的那份事实：换房 / 建房之后必须重新接地。

        房名、主题都是**这一间房**的 UI 事实，房间一换就成了上一间房的旧值。
        `is_initialized` 回到 False，`ensure_synced_on_return` 的守卫才放得开
        新房间去重读一次；否则「已经读过了」会把旧房名一路带进新房间。

        冷却预算与排队中的草稿**不动**：那是用户刚下的指令与 Soul 侧的写入节奏，
        与「读到过什么」不是一回事。
        """
        self.current_title = None
        self._current_theme = None
        self.is_initialized = False
        # 换房 = 重新欠一次接地，退避计时器不得把新房间一起挡住。
        self._last_grounding_attempt_at = None

    def _parse_title_from_ui(self):
        """没初始化过时的一次兜底读。半角 `|` 也认 —— 既有实现如此。"""
        room_title_text = self._read_room_title_text_from_ui()
        if not room_title_text:
            return None

        self.logger.info(f"Found room title in UI: {room_title_text}")
        sep = '｜' if '｜' in room_title_text else ('|' if '|' in room_title_text else None)
        if sep:
            parts = room_title_text.split(sep, 1)
            if len(parts) == 2:
                theme_part = parts[0].strip()
                if not self.pending_ui_update:
                    self.current_theme = theme_part
                self.current_title = parts[1].strip()
                self.is_initialized = True
                self.logger.info(f"Initialized room name from UI: theme={self.current_theme}, title={self.current_title}")
                return self.current_title

        self.current_title = room_title_text
        self.is_initialized = True
        self.logger.info(f"Initialized title from UI (no theme): {room_title_text}")
        return room_title_text

    def _read_room_title_text_from_ui(self) -> Optional[str]:
        """读一次屏幕上的房名（判定读由注入口完成）。"""
        if self.surface is None:
            return None
        return self.surface.read_room_title()

    # ------------------------------------------------------------------
    # 房名：心跳写 UI
    # ------------------------------------------------------------------

    def update_title(self) -> Dict:
        """心跳：冷却到期且有排队房名时，把它写进房间信息抽屉。

        形状与 `update_topic` / `update_notice` 一致：**排队在 `set_title`，
        写 UI 在这里**。提前返回都不打日志 —— 这些分支被 `:title` / `:theme`
        的定时轮询反复走到，按日志铁律刷屏属于缺陷。

        `skipped`（别人房间）**不是**一次失败的尝试：那个房间里一个点击都没发生，
        因此既不清草稿也不推进冷却时钟。写成「跳过之后照样记账」会让一条用户明确
        要求的房名静静排队 10 分钟。

        Returns:
            `{'skipped': True, 'reason': ...}`（没活可干 / 别人房间）、
            `{'cooldown': True, 'remaining_minutes': n}`、
            `{'ui_updated': True, 'current_title': ...}` 或 `{'error': ...}`。
            键名与既有实现逐字一致，`ThemeCommand` 的回复拼装因此不变。
        """
        # 别人房间里一个点击都不许发生。守卫问的是抽屉行编辑器（判定只有那
        # 一处）；这一条**不打日志** —— 它是被 `:title` / `:theme` 的轮询反复
        # 走到的分支，「Skipping room title UI update in guest room」那句属于
        # 真正写 UI 那条路上的。
        skipped = self._row_editor().guard()
        if skipped is not None:
            return TITLE_SKIN.to_result(self, skipped)

        # 没有活可干就不要为了「发现没有活」去读 UI：监控循环每周期都调本方法。
        if not self.drafts.has_pending('title') and not self.pending_ui_update:
            return dict(TITLE_SKIN.no_pending_result)

        if not self.drafts.can_start_write('title'):
            return TITLE_SKIN.cooldown_result(self)

        title_to_update = self.get_title_to_update()
        if not title_to_update:
            return {'skipped': True, 'reason': 'no title to update'}

        result = self._flush_row(TITLE_SKIN, title_to_update)
        # 没写成（冷却 / 别人房间）不是一次 UI 更新：草稿与 pending 原样留着。
        if 'cooldown' in result or 'skipped' in result:
            return result
        if 'error' in result:
            return {'error': result['error']}

        self.clear_pending_ui_update()
        return {'ui_updated': True, 'current_title': self.current_title}

    def _write_title_in_drawer(self, title: str) -> Dict:
        """把 `{theme}｜{title}` 写进抽屉：入口 -> 输入 -> 提交 -> 判结果。

        测试接缝（兼容入口）：生产路径是 `_flush_row` → `_edit_row`，不经这里；
        既有测试直接调用本方法来单驱这一行。

        ritual 在抽屉行编辑器里（`edit_row`），这一行只是它的房名皮肤；房名
        特有的钩子（窗口内的纠偏与公告判定、写成功后的自愈与公告恢复、被拒与
        失败后的恢复意图清理）挂在皮肤上。

        整段复用端口已有的原语（点元素 / 等任意元素 / 写输入框），没有为房名
        增加任何新原语。与话题那条纵切一样，收尾不再盲按 `press_back()`：抽屉
        本身的开与关由 `with_window_open` 拥有。

        `skipped`（别人房间）**不是**写成功了 —— 调用方据此不记账。
        """
        return TITLE_SKIN.to_result(self, self._edit_row(TITLE_SKIN, title))

    def _recover_from_moderation_loss(self) -> None:
        """写完之后房名里没有分隔符 = 审核没通过：排一次默认标题重设。"""
        room_title_text = self._read_room_title_text_from_ui()
        if room_title_text and '｜' not in room_title_text:
            default_title = self.get_default_title()
            if not (self.drafts.pending('title') == default_title and not self.can_update_now()):
                self.drafts.set_pending('title', default_title)
                self.logger.info(
                    f'房名未包含分隔符｜(当前: {room_title_text!r})，可能审核未通过，已排队重设为 {default_title}'
                )

    # ------------------------------------------------------------------
    # 房名把公告冲掉之后的判定与恢复（用户故事 #6）
    # ------------------------------------------------------------------

    def _detect_notice_reset(self) -> Dict:
        """判定当前公告是不是被系统重置成了默认文案。

        判定只发生在「刚要改房名」这一刻 —— 这件事只有房名流程知道。恢复的那一写
        归同一模块的 `restore_notice`：抽屉是本流程开的，能写就当场写。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {'skipped': 'guest_room'}

        try:
            current_notice = self._read_notice_text_from_ui()
            if not current_notice:
                return {'skipped': 'Current notice is empty'}

            self.logger.info(f"Current room notice: {current_notice}")

            system_notices = self.get_system_default_notices()
            if not system_notices:
                return {'skipped': 'No system notices configured'}

            for system_notice in system_notices:
                if system_notice in current_notice:
                    default_notice = self.get_default_notice()
                    self.pending_notice_restore = True
                    self.restore_notice_content = default_notice
                    return {
                        'detected': True,
                        'found_notice': system_notice,
                        'will_restore_to': default_notice
                    }

            self._clear_notice_restore()
            return {'status': 'No system reset detected'}

        except Exception as e:
            self.logger.error(f"Error checking notice reset: {str(e)}")
            return {'error': f'Error in notice check: {str(e)}'}

    def _clear_notice_restore(self) -> None:
        self.pending_notice_restore = False
        self.restore_notice_content = None

    def _restore_notice_if_needed(self) -> Dict:
        """房名写入结束后，把被系统冲掉的公告补回去。

        判定在 `_detect_notice_reset`，写入归公告的所有者 `restore_notice` ——
        能写就当场写（抽屉是外层开的），冷却中就排队，等下一次心跳由 `update_notice`
        写。恢复失败只记日志，不把已经写成功的房名变成一次失败。
        """
        if not self.pending_notice_restore or not self.restore_notice_content:
            return {'skipped': 'No pending notice restore'}

        restore_content = self.restore_notice_content
        try:
            self.logger.info(f"Restoring notice to: {restore_content}")
            restore_result = self.restore_notice(restore_content)

            if 'cooldown' in restore_result:
                return {'cooldown': True, 'remaining_minutes': restore_result.get('remaining_minutes', 0)}
            if 'error' in restore_result:
                self.logger.error(f"Failed to restore notice: {restore_result['error']}")
                return {'error': f'Failed to restore notice: {restore_result["error"]}'}
            if 'success' in restore_result:
                return {'success': f'Notice restored to: {restore_content}'}
            return restore_result

        except Exception as e:
            # 恢复失败不许把已经写成功的房名变成一次失败 —— 与既有实现同一个取舍。
            self.logger.error(f"Error restoring notice: {str(e)}")
            return {'error': f'Error in notice restore: {str(e)}'}

        finally:
            self._clear_notice_restore()

    # ------------------------------------------------------------------
    # 推荐分发：一个没有预算的一次性开关（#393）
    # ------------------------------------------------------------------
    #
    # 与话题/公告/房名三条纵切**形状不同**：那三条是「排队 -> 等预算 -> 写」，
    # 推荐分发当场就写 —— 既有实现从来没有冷却，`:recommend` 的语义就是
    # 「我现在就要开/关」。因此这里没有草稿、没有 PendingWrite、没有延迟。

    def set_recommendation(self, enabled: bool) -> Dict:
        """在派对设置面板里把推荐分发设为目标状态，当场生效。

        流程与 ticket #456 的验收一致：
        1. 客房守卫（他人房间不可修改）。
        2. 需要时才打开设置面板；自己打开的就由自己关。
        3. 翻页找到推荐状态项（最多 ``PARTY_SETTINGS_DEFAULT_MAX_SWIPES`` 次）。
        4. 读当前文案；已经是目标状态就跳过点击，避免多余的 UI 操作。
        5. 否则点状态项呼出二级弹窗，再点「所有人」或「关闭推荐分发」。
        6. 把最终事实写进 `RoomState.recommendation_enabled`。

        **缓存命中（fast path）**：`RoomState.recommendation_enabled` 已经是目标
        状态时，一个 UI 动作都不发生 —— 不开面板、不翻页、不读文案，直接返回
        成功。缓存是机器人对当前房间推荐状态的记录（建房时配置的结果、UI 读写
        的落账），`/info` 报的就是它；目标状态与它一致就意味着「已经是这样了」，
        再去开一次面板、翻一次页、读一次文案全是白花的时间。

        缓存命中不绕过他房守卫，也不绕开「面板不可用」：这两个是能力与权限的
        判断，与状态是否已经一致无关。

        返回面与旧实现一致：成功 `{'success': True, 'recommendation_enabled': bool}`，
        失败 `{'error': ...}`（字符串会经 config 的 `:recommend` 模板回给用户）。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {'error': '他人房间模式下不可修改推荐状态'}

        driver = self.settings_driver
        if driver is None:
            return {'error': '派对设置面板不可用'}

        cached = self.recommendation_enabled
        if cached is not None and cached == enabled:
            # 一个行为都没发生：按日志铁律只留 DEBUG。
            self.logger.debug(
                f'Recommendation already at {enabled}; skipping the settings panel'
            )
            return {'success': True, 'recommendation_enabled': enabled}

        opened_here = False
        try:
            if not driver.is_open():
                if not driver.open():
                    self.logger.warning('Failed to open party settings panel')
                    return {'error': '无法打开派对设置面板'}
                opened_here = True

            if not driver.reveal_recommendation_status(
                max_swipes=PARTY_SETTINGS_DEFAULT_MAX_SWIPES
            ):
                self.logger.warning(
                    'Failed to find party recommendation status in settings panel'
                )
                return {'error': '未找到推荐状态设置项'}

            current_status = self._read_recommendation_status_from_ui()
            # 只探测的读数留在 DEBUG：这是用户命令路径，但「读到什么」不是一次行为。
            self.logger.debug(
                f'Inspected party recommendation status: {current_status}'
            )

            if current_status is None:
                self.logger.warning(
                    'Unrecognized party recommendation status text in settings panel'
                )
                return {'error': '无法读取推荐状态'}

            if current_status == enabled:
                if self.room_state is not None:
                    self.room_state.recommendation_enabled = enabled
                return {'success': True, 'recommendation_enabled': enabled}

            if not driver.click_recommendation_status():
                self.logger.warning('Failed to click party recommendation status entry')
                return {'error': '无法点击推荐状态设置项'}

            if not driver.click_recommendation_option(enabled):
                option_key = RECOMMENDATION_OPTION_KEYS[bool(enabled)]
                self.logger.warning(
                    f'Failed to click party recommendation option: {option_key}'
                )
                return {'error': '未找到推荐选项'}

            if self.room_state is not None:
                self.room_state.recommendation_enabled = enabled
            self.logger.info(
                f"Party recommendation set to {'开放' if enabled else '关闭'}"
            )
            return {'success': True, 'recommendation_enabled': enabled}
        except Exception:
            self.logger.error(
                f'Error setting party recommendation: {traceback.format_exc()}'
            )
            return {'error': '设置推荐状态时出错'}
        finally:
            if opened_here:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.warning(f'Error closing party settings panel: {e}')

    def inspect_current_ui_status(self, wait: bool = False) -> Optional[bool]:
        """打开设置面板读一次推荐分发的真实状态。

        `wait` 保留给既有调用形状；设置面板姿势下它只影响读文本时的等待策略
        （见 `_read_drawer_row_text`）。

        这里是**只读探测**：不改 UI、不写草稿，只在读到可识别文案时把事实同步到
        `RoomState.recommendation_enabled`。按日志铁律，探测本身只留 DEBUG。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return None

        driver = self.settings_driver
        if driver is None:
            return None

        opened_here = False
        try:
            if not driver.is_open():
                if not driver.open():
                    self.logger.debug('Party settings panel did not open for inspection')
                    return None
                opened_here = True

            if not driver.reveal_recommendation_status(
                max_swipes=PARTY_SETTINGS_DEFAULT_MAX_SWIPES
            ):
                self.logger.debug(
                    'Party recommendation status was not found in settings panel'
                )
                return None

            status = self._read_recommendation_status_from_ui(wait=wait)
            self.logger.debug(f'Inspected party recommendation status: {status}')
            if status is not None:
                self.room_state.recommendation_enabled = status
            return status
        except Exception:
            self.logger.debug(
                f'Error inspecting party recommendation status: {traceback.format_exc()}'
            )
            return None
        finally:
            if opened_here:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.debug(f'Error closing party settings panel: {e}')

    def update_recommendation_ui(self, target_state: bool) -> Dict:
        """兼容旧调用点：设置推荐状态并同步 `RoomState`。"""
        return self.set_recommendation(target_state)

    def _read_recommendation_status_from_ui(self, wait: bool = False) -> Optional[bool]:
        """读设置面板里推荐状态那一行的文案，翻译成布尔状态。

        端口只建模物理动作；「这行字算开还是关」是判定，因此这里仍然走 handler
        的 element_finder —— 与公告、房名两条判定读同一个形状。
        """
        text = self._read_drawer_row_text(RECOMMENDATION_STATUS_KEY, wait=wait)
        if not text:
            return None
        return recommendation_status_from_text(text)

    def ensure_synced_on_return(self) -> Dict:
        """回房 / 进房 / 建房之后，把房间档案的 UI 事实**读**回来。

        本方法只负责「要不要读」的决策：这一间房已经读过真实房名就直接跳过，
        免得每次回房都白读一次。

        守卫问的是**本模块自己知不知道**（`is_initialized`），不是推荐状态记没记过：
        #413 之后推荐那一行已经不在抽屉里，`recommendation_enabled` 在建房时就被写成
        非 None，拿它当守卫等于把接地永久短路 —— 房名、主题再也读不回真实值，
        `current_title` 停在 None，`:theme` 只能说「当前标题: 未设置」，房名写入
        被 Soul 拒绝时连兜底都没有。

        **不开抽屉**：`initialize_from_ui` 优先读抽屉里的房名，抽屉没开时回落到主
        界面那一行 `chat_room_title` 的文本，一个点击都不发生 —— 与 #413「不再为了
        推荐开抽屉」的契约一致。公告纠偏与派对类型纠偏也不必在这里重做：它们本来就
        跑在每一次抽屉写入会话里（`sync_while_open`）。

        读不到（房名那一行还没渲染出来）不算接地：保持未初始化，下一次回房再读。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {"skipped": True, "reason": "guest_room"}

        # 推荐分发的真实状态在设置面板里（#456）：只在还没读到过时问一次 UI。
        # 一个设置面板会话与房名接地互不依赖，失败也不该挡住房名。
        # `RoomState` 未装配时（离线装配 / 测试替身）没有可未知的状态可读，
        # 也就不要为了推荐去碰设置面板。
        if (
            self.settings_driver is not None
            and self.room_state is not None
            and self.room_state.recommendation_enabled is None
        ):
            self.inspect_current_ui_status()

        if self.is_initialized:
            return {"skipped": True, "reason": "already_initialized"}

        if self._in_grounding_backoff():
            # 上一次没读到，退避期内不再重复读：这条是被心跳每拍调的。
            return {"skipped": True, "reason": "grounding_backoff"}

        self._last_grounding_attempt_at = datetime.now()
        try:
            result = self.initialize_from_ui()
        except Exception:
            self.logger.error(f"Error in room profile grounding: {traceback.format_exc()}")
            return {"error": "Error during room profile grounding"}

        if 'error' in result:
            # 没读到真实房名就别声称接地：保持未初始化，下一次回房再读一次。
            self.logger.warning(f"Room profile not grounded, will retry on next return: {result['error']}")
            return result

        return {"success": True, "initialized": self.is_initialized}

    # ------------------------------------------------------------------
    # 派对类型：抽屉里的第三行（#393）
    # ------------------------------------------------------------------

    def check_and_correct_room_type(self, auto_close: bool = True) -> Dict:
        """检查并校正派对类型（"闲聊唠嗑" -> "唱歌听歌"）。

        Args:
            auto_close: 完成后是否关掉抽屉（默认 True）。被动纠偏传 False ——
                抽屉是外层（全量审计 / 房名写入）开的，外层决定何时关。
        """
        try:
            if not self.is_open():
                open_error = self.ensure_open(error_message='Failed to find room topic entry')
                if open_error:
                    return open_error
                if self._require_driver().wait_for_any([ROOM_TYPE_OPTION_KEY]) is None:
                    self.logger.warning(
                        f"未找到房间类型选项 ({ROOM_TYPE_OPTION_KEY})"
                    )
                    return {'error': f'Failed to find {ROOM_TYPE_OPTION_KEY}'}

            current_type_text = self._read_room_type_text_from_ui()
            # 没有行为触发的探测，按日志铁律只留在 DEBUG。这条路径每次回房 /
            # 建房都会走到（`audit_and_repair` 的第三步），一个 INFO 就是一次刷屏。
            self.logger.debug(f"Inspected in-room party type: '{current_type_text}'")

            if CHAT_PARTY_TYPE_TEXT not in current_type_text:
                # 同样只是探测：类型已经对了，这次一个点击都没发生。
                self.logger.debug(
                    f"Party type already target/different ('{current_type_text}'), no switch needed"
                )
                return {'success': True, 'switched': False}

            self.logger.info(
                f"Party type is '{CHAT_PARTY_TYPE_TEXT}', attempting to switch to '唱歌听歌'"
            )
            driver = self._require_driver()
            driver.click_element(ROOM_TYPE_OPTION_KEY)

            target_type_key = self._target_party_type_key()
            if not driver.click_element(target_type_key):
                self.logger.warning(f"未找到目标房间类型按钮 ({target_type_key})")
                return {'error': f'Failed to find target party type button ({target_type_key})'}

            self.logger.info(f"Successfully clicked target party type ({target_type_key})")
            return {'success': True, 'switched': True}
        except Exception as e:
            self.logger.error(f"Error checking/correcting room type: {traceback.format_exc()}")
            return {'error': str(e)}
        finally:
            if auto_close:
                self.ensure_closed()

    def sync_and_correct_room_type_if_dialog_open(self) -> Dict:
        """被动纠偏：抽屉已经开着时才纠正派对类型。

        绝不自己开窗 —— 窗口是外层（全量审计 / 房名写入）开的，外层决定何时关。
        原先这段逻辑住在 `PartyManager` 里，靠一条延迟 import 才能被全量审计
        调到；现在它是本模块的字段，与推荐分发读的是同一次抽屉会话。
        """
        if not self.is_open():
            return {'skipped': True, 'reason': 'dialog_not_open'}
        return self.check_and_correct_room_type(auto_close=False)

    def _target_party_type_key(self) -> str:
        """二级弹窗里目标类型的 selector key（既有配置项，不新造）。"""
        return self._config.value(
            'target_party_type_element', DEFAULT_TARGET_PARTY_TYPE_KEY
        )

    def _read_room_type_text_from_ui(self) -> str:
        """读一次抽屉里当前派对类型的文案。

        与推荐分发那条纵切同形：端口只建模物理动作，「读一行显示什么」是**判定**，
        因此直接问 handler 的 element_finder。
        """
        return self._read_drawer_row_text(ROOM_TYPE_OPTION_KEY)

    def _read_drawer_row_text(self, key: str, wait: bool = False) -> str:
        """读一次抽屉里某一行显示的文案（判定读由注入口完成）。"""
        if self.surface is None:
            return ""
        return self.surface.read_row_text(key, wait=wait)

    # ------------------------------------------------------------------
    # 窗口内的顺序：先纠偏，再编辑
    # ------------------------------------------------------------------

    def _sync_recommendation(self, wait: bool = False) -> Dict:
        """抽屉会话里不再顺带核对推荐分发。

        推荐分发已搬到派对设置面板（#456）。抽屉与设置面板是两块不同的屏幕，
        在抽屉会话里偷偷再开一个设置面板会叠出两层弹窗，谁负责关也说不清。
        因此回房接地的主动探测走 `ensure_synced_on_return`，用户显式修改走
        `set_recommendation`；这里只报告当前记录，不碰 UI。
        """
        return {
            'skipped': True,
            'reason': 'ui_moved',
            'status': self.recommendation_enabled,
        }

    def _sync_room_type(self) -> Dict:
        """派对类型检查与修正（"闲聊唠嗑" -> "唱歌听歌"）。

        抽屉会话里的第一步：先纠偏再编辑。
        """
        return self.sync_and_correct_room_type_if_dialog_open()

    def sync_while_open(self, wait: bool = False) -> Dict:
        """窗口已打开时的「先纠偏再编辑」顺序。

        派对类型必须在任何字段编辑之前同步：编辑层（标题/话题/
        公告）会改变抽屉内容。
        `audit_and_repair()` 复用同一步骤。
        """
        results: Dict = {}
        for key, step in (
            ('room_type', self._sync_room_type),
        ):
            try:
                results[key] = step()
            except Exception as e:
                self.logger.warning(f"Room info window: error in {key} sync: {e}")
        return results

    # ------------------------------------------------------------------
    # 窗口内的全量审计
    # ------------------------------------------------------------------

    def audit_and_repair(self) -> Dict:
        """打开窗口，一次性顺序完成四类检查与修正，最后统一关窗。

        在所有修正尝试完成之前绝不提前关窗。任何一项修正失败都会标记
        `pending_audit_retry`，**由 `process_pending_retry()` 补救** —— 那是这条
        标记唯一的读者；本方法自己不重试。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {'skipped': True, 'reason': 'guest_room'}

        results: Dict = {}
        with self.with_window_open() as open_error:
            if open_error:
                self.pending_audit_retry = True
                self.last_audit_results = {'open': open_error}
                return {'open': open_error}

            # 1-2. 先纠偏（推荐分发状态、派对类型），顺序由 sync_while_open 拥有。
            # 窗口是这里刚打开的，字段可能还没渲染 —— 全量审计等它出现。
            results.update(self.sync_while_open(wait=True))

            # 3. 房间标题/主题检查与同步：房名也是本模块的字段了（#392），
            #    在同一次抽屉会话里读回真实值。
            try:
                results['room_name'] = self.initialize_from_ui()
            except Exception as e:
                self.logger.warning(f"Auditor: error in room name sync: {e}")

            # 4. 派对公告检查与修正：本模块自己的字段，直接在同一次会话里核对。
            #    只在「编辑入口真的在屏幕上」时才有行为可做，其余一律静默跳过。
            try:
                results['notice'] = self._audit_notice_in_open_window()
            except Exception as e:
                self.logger.warning(f"Auditor: error in notice sync: {e}")

        has_failure = any(
            isinstance(v, dict) and ('error' in v or v.get('success') is False)
            for v in results.values()
        )
        self.pending_audit_retry = has_failure
        self.last_audit_results = results

        if has_failure:
            self.logger.warning(f"Room info audit completed with pending retries: {results}")
        else:
            self.logger.info(f"Room info audit completed successfully in open window: {results}")

        return results

    def process_pending_retry(self) -> Dict:
        """补救机制：上次审计有未完成项时，重新打开窗口执行一次全量修正。

        **预期调用方**：监控循环 / 心跳那一层 —— `audit_and_repair` 把失败项记进
        `pending_audit_retry`，本方法读它；没有待办就直接跳过，因此循环里每周期
        调它是安全的（提前返回不打日志）。

        为什么留着：用户故事 #11 承诺的「批量恢复」就落在这里，`audit_and_repair`
        失败时标记的那一面就是等它来救。接线与否是另一个决定（早先的
        「定时器/循环自动重试」注释从未接线），但语义本身不能因为暂时没人调就删掉
        —— 删掉会让 `pending_audit_retry` 变成一个只写不读的状态位，审计失败之后
        无人补救，而从返回值上完全看不出来。
        """
        if self.room_state is not None and self.room_state.is_guest_room:
            return {'skipped': 'guest_room'}

        if not self.pending_audit_retry:
            return {'skipped': 'No pending audit retry'}

        self.logger.info("Triggering pending room info audit retry via timer/update loop")
        try:
            return self.audit_and_repair()
        except Exception as e:
            self.logger.error(f"Error in process_pending_retry: {traceback.format_exc()}")
            return {'error': str(e)}
