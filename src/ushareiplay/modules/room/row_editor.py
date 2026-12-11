"""抽屉行编辑器：话题 / 公告 / 房名三条写 UI 纵切合成的**同一个**操作。

原先抽屉里的三行各自手写了一遍 ritual ——「打开编辑层 → 替换文字 → 提交 →
等落地 → 判结果 → 收尾」，三份拷贝各自漂移：

- 同一个「别人房间」在三条路上叫三个名字（`{'skipped': 'guest_room'}` /
  `{'skipped': True, 'reason': 'guest_room'}` / …），调用方因此要按调用点
  猜「哪个键是什么意思」；
- 同一个「改得太频繁」在两条路上是两句不同的话（"update topic too
  frequently" / "Update failed - still in cooldown period"），公告那条路干脆
  没有「被拒」这一档；
- 「别人房间里不许动抽屉」这个守卫在模块里被抄了十四遍，改一次判定要改十四处。

本模块把那一段收成一次操作：

    outcome = edit_row(skin, text)

`skin`（`RowSkin`）是**一行抽屉的全部数据**：怎么走进它的编辑层、输入框与
确认键是谁、提交后等多久、用哪几个元素判结果、提交被拒时收掉哪一层、对外
长什么样。`WriteOutcome` 是唯一的结局类型（`SUCCESS` / `CONFLICT` /
`RENDER_FAILED` / `SKIPPED`）—— 调用方分支这一个枚举就够了，不必再逐个键去
试探。

冷却预算、草稿记账与对外的 dict 形状**不在**这里：那些是
`RoomProfileManager` 的事。本模块只做物理动作，也不新增任何抽屉原语 ——
编辑一层仍然只用端口已有的那四样（点元素、点某个高度、等任意一个、写输入框）。

`SKIPPED` 与「失败」必须分得开：别人房间里一个点击都没发生，因此草稿留着、
预算留着、也不往公屏播报一条根本没发生过的变更。
"""

import time
import traceback
from dataclasses import dataclass, field as dc_field
from enum import Enum
from typing import Any, Callable, Dict, Optional, Tuple

#: 反复点同一个位置时，两次之间交给端口等的秒数。真机上等 App 落地，
#: 离线替身瞬时返回 —— 测试不因此变慢。
CLICK_RETRY_INTERVAL = 1.0
#: 点不动（元素 stale）之后留给它重绘的秒数 —— 立刻再点会落在重绘完成之前。
CLICK_STALE_SETTLE = 1.0



class WriteOutcome(Enum):
    """一次抽屉行写入的四种结局。

    - `SUCCESS`：编辑层收下了这段文字。
    - `CONFLICT`：Soul App 拒了这次提交（改得太频繁）。编辑层还开着，
      编辑器会先把它收掉再返回。
    - `RENDER_FAILED`：入口 / 输入框 / 确认键找不到，或提交后的屏幕认不出来。
    - `SKIPPED`：守卫没让碰 UI（别人房间）。一个点击都没发生，因此不记账。
    """

    SUCCESS = 'success'
    CONFLICT = 'conflict'
    RENDER_FAILED = 'render_failed'
    SKIPPED = 'skipped'


@dataclass(frozen=True)
class WriteResult:
    """一次写入的结果：结局 + 人读得懂的原因 + 写进去的那段文字。

    Attributes:
        outcome: 四种结局之一。
        reason: 面向调用方的说明（被拒的文案、找不到的控件、跳过的原因…）。
        text: 这一次写进去的文字（成功时是它）。
    """

    outcome: WriteOutcome
    reason: Optional[str] = None
    text: Optional[str] = None

    @property
    def succeeded(self) -> bool:
        return self.outcome is WriteOutcome.SUCCESS


@dataclass(frozen=True)
class RowStep:
    """走到编辑层路上的一步。

    动作只有五种，认不出来时的报错文案、要不要先收掉这一层、成功之后打哪句
    日志都在这里 —— 一行抽屉的「怎么进编辑层」因此是一段**数据**，不是一段
    分支。

    Attributes:
        action: 这一步做什么：`click` / `click_at` / `click_at_until` /
            `wait_any_click` / `wait_marker`。
        key: 这一步要点的那个 key。
        keys: 有多个皮肤时的候选（`wait_any_click` 用）。
        x_ratio: 点元素的横向比例（`click_at` / `click_at_until` 用；缺省是居中）。
        y_ratio: 点元素的上缘而不是中心（`click_at` / `click_at_until` 用）。
        until: `click_at_until` 用：`appear` = 点到 `until_key` 出现为止，
            `gone` = 点到 `until_key` 消失为止。
        until_key: `click_at_until` 用：约定要出现 / 消失的那个元素。
        attempts: `click_at_until` 用：最多点几次。
        timeout: 等这一层出现的超时秒数。
        error: 找不到时对外的报错文案。
        close_on_missing: 找不到时先收掉这一层（底部抽屉挡住「自定义」时用）。
        missing_log: 找不到时打的告警。
        log: 成功之后打的日志（`{key}` = 命中的那个 key）。
    """

    action: str
    key: str = ''
    keys: Tuple[str, ...] = ()
    x_ratio: Optional[float] = None
    y_ratio: Optional[float] = None
    until: str = ''
    until_key: str = ''
    attempts: int = 1
    timeout: Optional[int] = None
    error: str = ''
    close_on_missing: Optional[str] = None
    missing_log: str = ''
    log: str = ''


@dataclass(frozen=True)
class RowSkin:
    """一个抽屉行的全部数据。

    一行 = 怎么走进它的编辑层 + 写什么 + 怎么判结果 + 对外长什么样。新增第四个
    抽屉字段 = 加一条这样的常量，不必再抄一遍 60~80 行 ritual。

    Attributes:
        field: 草稿库里的字段名（记账用）。
        drawer_entry_keys: 抽屉本身的入口。
        open_error: 抽屉打不开时的报错文案。
        entry_steps: 走到编辑层的那几步。
        input_key: 输入框。
        input_error: 输入框找不到时的报错文案。
        confirm_key: 确认按钮。
        confirm_error: 确认按钮找不到时的报错文案。
        no_pending_result: 没有待写入内容时的对外形状。
        cooldown_result: 冷却没到时的对外形状。
        to_result: 把结局翻译回这一行对外的 dict 形状。
        settle_seconds: 提交后的静默时间怎么取（None = 不等）。
        probe_keys: 提交后用来判结果的候选（顺序即优先级）。
        probe_outcomes: 命中哪个 key = 什么结局。
        unknown_outcome: 一个都没命中时算什么（话题是成功，房名是失败）。
        unknown_error: 认不出来时的报错文案。
        unknown_log: 认不出来时打的告警。
        conflict_error: 提交被拒时的报错文案。
        conflict_log: 提交被拒时打的告警。
        close_layer: 把本行的编辑层收掉。编辑层是盖住抽屉的弹窗 / 网页：它在
            屏上时抽屉的元素一个都不在可访问性树里，`is_open()` 因此探测不到
            抽屉 —— 抽屉会话的收尾阶梯（`with_window_open` 的 finally →
            `ensure_closed`）一步也不走。这一行必须自己把编辑层收掉，否则房间
            被它挡住：聊天补扫找不到 `message_list`、发消息找不到
            `input_box_entry`，各等满 10 秒后失败（消息丢了），最后只能靠主
            监控循环盲按返回键救回来。写砸了（被拒 / 认不出结果 / 抛异常）都
            要收 —— 那一层可能正开着。
        close_after_confirm: 提交成功后收掉编辑层要点的那个 key（公告）。
        after_confirm_step: 确认（`confirm_key`）之后还要做的一步（公告：点底板
            左下角的「关闭公告」把底板收掉 —— 那也是网页里的按钮，只能按比例
            点）。`None` = 确认就是最后一步。
        verify_text: 提交之后读一次 UI，核对写进去的文案是不是就是它。返回 None
            = 核对通过；返回一段话 = 没通过的理由（不能报成功 —— 公告：抽屉里
            那一行读回来还是旧文案）。理由直接当成这次写入的报错文案，所以
            「App 还没同步上」和「App 拒了」得在话里分得开。
        write_log: 这一次写入开始时打的日志（公告：准备设置notice）。
        before_type_log: 写进输入框之前打的日志（房名：写进去的完整房名）。
        after_type_log: 写进输入框之后打的日志（公告：输入了notice内容）。
        after_confirm_log: 点完确认之后打的日志。
        after_close_log: 收掉编辑层之后打的日志。
        exception_log: UI 层抛异常时打的错误日志。
        exception_error: UI 层抛异常时的报错文案。
        compose: 写进输入框之前把文字拼成什么（房名的 `{theme}｜{title}`）。
        before_write: 走进编辑层之前要做的准备（房名：先纠偏、再判定公告）。
        after_success: 写成功之后的收尾。
        after_conflict: 提交被拒之后的收尾。
        after_failure: 这次写入「提交过了但结果认不出来」或抛异常之后的收尾。
        guard_log: 别人房间里跳过时打的日志。
        restore_guard_log: 公告恢复那条路上跳过时打的日志。
        attempt_log: 这一次写入开始时打的日志。
        flush_success_log: 记账路径上写成功时打的日志。
        failure_log: 记账路径上写失败时打的告警。
        announce: 写成功之后往公屏发的那一句。
        clear_draft_on_success: 写成功时由记账路径清草稿（房名那一行是
            `False` —— 它的清空必须与审核自愈连在一起做，顺序不能换）。
    """

    field: str
    drawer_entry_keys: Tuple[str, ...]
    open_error: str
    entry_steps: Tuple[RowStep, ...]
    input_key: str
    input_error: str
    confirm_key: str
    confirm_error: str
    no_pending_result: Dict[str, Any]
    cooldown_result: Callable[[Any], Dict[str, Any]]
    to_result: Callable[[Any, WriteResult], Dict[str, Any]]

    settle_seconds: Optional[Callable[[Any], float]] = None
    probe_keys: Tuple[str, ...] = ()
    probe_outcomes: Dict[str, WriteOutcome] = dc_field(default_factory=dict)
    unknown_outcome: WriteOutcome = WriteOutcome.RENDER_FAILED
    unknown_error: str = ''
    unknown_log: str = 'Unknown key: {probe}'
    conflict_error: str = ''
    conflict_log: str = ''
    close_layer: Optional[Callable[[Any], None]] = None
    close_after_confirm: Optional[str] = None
    after_confirm_step: Optional[RowStep] = None
    verify_text: Optional[Callable[[Any, str], Optional[str]]] = None
    write_log: str = ''
    before_type_log: str = ''
    after_type_log: str = ''
    after_confirm_log: str = ''
    after_close_log: str = ''
    exception_log: str = ''
    exception_error: str = ''

    compose: Optional[Callable[[Any, str], str]] = None
    before_write: Optional[Callable[[Any, str], None]] = None
    after_success: Optional[Callable[[Any, str], None]] = None
    after_conflict: Optional[Callable[[Any, str], None]] = None
    after_failure: Optional[Callable[[Any, str], None]] = None

    guard_log: str = ''
    restore_guard_log: str = ''

    attempt_log: str = ''
    flush_success_log: str = ''
    failure_log: str = ''
    announce: Optional[Callable[[Any, str], None]] = None
    clear_draft_on_success: bool = True


def guest_room_blocks_edit(room_state) -> bool:
    """别人房间里不许改抽屉里的字段 —— 抽屉编辑**唯一**的守卫。

    「什么算别人的房间」只有这一个定义：将来要改判定，只改这一处，不会再有
    第二个字段忘了跟。守护的是「一次点击都不许发生」—— 别人房间里我们没有
    资格改任何一行。
    """
    return room_state is not None and room_state.is_guest_room


def click_until(
    driver,
    *,
    key: str,
    x_ratio: float,
    y_ratio: float,
    until_key: str,
    until: str,
    attempts: int,
    logger,
) -> bool:
    """点某个位置，点到约定的元素出现（或消失）为止。

    网页层的几何会动：公告板设置底板在「确认提交」之后会长出一条新条目，网页
    容器（`webview_soul`）的高度随之变化 —— 用旧高度算出来的比例点会点空
    （真机 2026-12-10 15:58：按旧高度算出的位置偏了 46px，点在空处，底板留在
    屏上挡住整个房间）。所以这一步是「点 → 看约定的到不到位 → 没到位就再点」。

    两点之间交给端口自己等（`wait_for_any`）：真机上等 App 落地，离线替身
    瞬时返回 —— 测试不因此变慢。

    「点不动」不一定是失败：真机 2026-12-10 17:05 点「关闭公告」时，网页容器
    正好在收掉 —— 元素 stale，点击没落地，但**底板其实已经关了**。所以点不动
    之后还要回头再看一眼状态，达标就算成功。

    Args:
        driver: 抽屉驱动端口。
        key: 要点的那个 key。
        x_ratio: 点它的横向比例。
        y_ratio: 点它的纵向比例。
        until_key: 约定要出现 / 消失的那个元素。
        until: `appear` = 等它出现；`gone` = 等它消失。
        attempts: 最多点几次。
        logger: 只在尝试耗尽、约定仍未达成时打一条 ERROR。

    Returns:
        约定达成返回 True；点够了还没达成返回 False。
    """

    def reached() -> bool:
        found = driver.try_find_any((until_key,)) is not None
        return found == (until == 'appear')

    for _ in range(attempts):
        if reached():
            return True
        if driver.click_element_at(key, x_ratio=x_ratio, y_ratio=y_ratio):
            # 这只是「点一下、等落地」的节拍：超时是常态（`gone` 的达标信号
            # 本身就是它，`appear` 的慢渲染也会重试），别记 ERROR。
            driver.wait_for_any((until_key,), timeout=CLICK_RETRY_INTERVAL, quiet=True)
        else:
            # 点不动：多半是元素 stale —— 那一层正在收。给它一点沉降时间再点，
            # 不然连点都落在重绘完成之前（真机 2026-12-10 17:05：两次点击之间
            # 隔了 2 秒）。
            time.sleep(CLICK_STALE_SETTLE)
    if reached():
        return True
    logger.error(
        f"click_until: '{until_key}' 在 {attempts} 次尝试内仍未"
        f"{'出现' if until == 'appear' else '消失'}"
    )
    return False


class RowEditor:
    """抽屉行编辑器：一次「打开编辑层 → 写入 → 提交 → 判结果」。

    编辑器只做物理动作。冷却预算、草稿记账与对外的返回形状都在
    `RoomProfileManager` 那一层 —— 这里唯一的对外物事是一个 `WriteOutcome`。

    Args:
        manager: `RoomProfileManager`。编辑器用它拿抽屉端口、抽屉会话与日志。
    """

    def __init__(self, manager):
        self._manager = manager

    # ------------------------------------------------------------------
    # 守卫
    # ------------------------------------------------------------------

    def guard(self, log_message: str = '') -> Optional[WriteResult]:
        """别人房间里不许动抽屉。

        Returns:
            该跳过时返回 `SKIPPED` 的结果，可以写时返回 None。
        """
        if not guest_room_blocks_edit(self._manager.room_state):
            return None
        if log_message:
            self._manager.logger.info(log_message)
        return WriteResult(WriteOutcome.SKIPPED, reason='guest_room')

    # ------------------------------------------------------------------
    # 主流程
    # ------------------------------------------------------------------

    def edit_row(self, skin: RowSkin, text: str) -> WriteResult:
        """把 `text` 写进 `skin` 描述的那一行。

        收尾不再盲按 `press_back()`：抽屉本身的开关由 `with_window_open` 的
        `finally` 走 `ensure_closed()` 阶梯 —— 自己没有打开抽屉就一次都不按；
        自己打开的就先点遮罩关；只有遮罩关不掉才退化为一次保底返回键。按多了
        会直接退出派对房间（spec 用户故事 #12）。

        写砸了先把**本行自己的编辑层**收掉（`close_layer`）再交出结局：编辑层
        是盖住抽屉的弹窗 / 网页，它在屏上时抽屉会话的收尾阶梯看不见它，阶梯一步
        也不走 —— 编辑层会被留在屏幕上挡住整个房间（真机 2026-12-10 08:34 的
        话题事故、10:08 的公告事故都是这么来的）。

        异常一律收敛成 `RENDER_FAILED` —— 走失败的记账分支，保留草稿重试。

        核对（`verify_text`）在**抽屉会话结束之后**做：抽屉里的那一行是打开时
        渲染的，写完不会自己刷新 —— 在写之前打开的抽屉里读到的还是上一版
        （真机 2026-12-10 17:26：写完之后读到的还是上一版文案）。抽屉还开着
        （外层会话没结束）就核不了：拿旧文案判失败是误判，那种场合不核。
        """
        skipped = self.guard(skin.guard_log)
        if skipped is not None:
            return skipped

        if skin.write_log:
            self._manager.logger.info(skin.write_log.format(text=text))

        outcome: WriteResult
        try:
            with self._manager.with_window_open(
                skin.drawer_entry_keys, skin.open_error
            ) as open_error:
                if open_error:
                    return WriteResult(
                        WriteOutcome.RENDER_FAILED,
                        reason=open_error.get('error') or skin.open_error,
                    )

                if skin.before_write is not None:
                    skin.before_write(self._manager, text)

                failed = self._open_entry(skin)
                if failed is not None:
                    self._close_layer(skin)
                    return failed

                typed = skin.compose(self._manager, text) if skin.compose else text
                if skin.before_type_log:
                    self._manager.logger.info(skin.before_type_log.format(text=typed))

                driver = self._manager.drawer_driver
                if not driver.replace_text(skin.input_key, typed):
                    self._close_layer(skin)
                    return WriteResult(
                        WriteOutcome.RENDER_FAILED, reason=skin.input_error
                    )

                if skin.after_type_log:
                    self._manager.logger.info(skin.after_type_log.format(text=typed))

                if not driver.click_element(skin.confirm_key):
                    self._close_layer(skin)
                    return WriteResult(
                        WriteOutcome.RENDER_FAILED, reason=skin.confirm_error
                    )

                if skin.after_confirm_log:
                    self._manager.logger.info(skin.after_confirm_log)

                if skin.after_confirm_step is not None:
                    failed = self._run_step(skin.after_confirm_step)
                    if failed is not None:
                        self._close_layer(skin)
                        return failed

                settle = skin.settle_seconds(self._manager) if skin.settle_seconds else 0
                if settle:
                    time.sleep(settle)

                outcome = self._classify(skin, text)

        except Exception:
            self._manager.logger.error(
                skin.exception_log.format(traceback=traceback.format_exc())
            )
            self._close_layer(skin)
            if skin.after_failure is not None:
                skin.after_failure(self._manager, text)
            outcome = WriteResult(
                WriteOutcome.RENDER_FAILED, reason=skin.exception_error.format(text=text)
            )

        # 核对：写进去的到底是不是这段文案。没写进去就不能报成功 —— 报告成功
        # 之后草稿就被清掉，这条公告再也不会有人去补。
        #
        # 核对要读**写完之后才打开**的抽屉：抽屉里那一行是打开时渲染的，写完
        # 不会自己刷新（真机 2026-12-10 17:26：开着读到的还是上一版文案）。
        # 所以只在抽屉已经关着的时候核对 —— 那是唯一能拿到新鲜读的时候；抽屉
        # 还开着（外层会话没结束）就核不了，拿旧文案判失败是误判，宁可不核。
        if outcome.outcome is WriteOutcome.SUCCESS and skin.verify_text is not None:
            if not self._manager.is_open():
                reason = skin.verify_text(self._manager, text)
                if reason is not None:
                    self._close_layer(skin)
                    return WriteResult(WriteOutcome.RENDER_FAILED, reason=reason)

        return outcome

    def _close_layer(self, skin: RowSkin) -> None:
        """把本行的编辑层收掉。

        收不掉也不许把异常抛出去：这一步是「不让残局留在屏幕上」的兜底，
        失败时抽屉会话的收尾阶梯还会再走一遍。
        """
        if skin.close_layer is None:
            return
        try:
            skin.close_layer(self._manager)
        except Exception as e:
            self._manager.logger.warning(f"Failed to close the edit layer: {e}")

    # ------------------------------------------------------------------
    # 内部步骤
    # ------------------------------------------------------------------

    def _open_entry(self, skin: RowSkin) -> Optional[WriteResult]:
        """走进这一行的编辑层。找不到就返回失败结果。"""
        for step in skin.entry_steps:
            failed = self._run_step(step)
            if failed is not None:
                return failed
        return None

    def _run_step(self, step: RowStep) -> Optional[WriteResult]:
        """走一步。失败返回结果，成功返回 None。"""
        driver = self._manager.drawer_driver

        if step.action == 'click':
            if not driver.click_element(step.key):
                return WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=step.error
                )
            hit = step.key
        elif step.action == 'click_at':
            if not driver.click_element_at(
                step.key,
                y_ratio=step.y_ratio,
                x_ratio=step.x_ratio if step.x_ratio is not None else 0.5,
            ):
                return WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=step.error
                )
            hit = step.key
        elif step.action == 'click_at_until':
            if not click_until(
                driver,
                key=step.key,
                x_ratio=step.x_ratio if step.x_ratio is not None else 0.5,
                y_ratio=step.y_ratio,
                until_key=step.until_key,
                until=step.until,
                attempts=step.attempts,
                logger=self._manager.logger,
            ):
                return WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=step.error
                )
            hit = step.key
        elif step.action == 'wait_any_click':
            found = self._wait_for_any(step.keys, step.timeout)
            if found is None:
                # 底部抽屉挡住了入口：先把这一层点掉，不能留在屏幕上。
                if step.close_on_missing:
                    driver.click_element(step.close_on_missing)
                if step.missing_log:
                    self._manager.logger.warning(step.missing_log)
                return WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=step.error
                )
            driver.click_element(found)
            hit = found
        elif step.action == 'wait_marker':
            if self._wait_for_any((step.key,), step.timeout) is None:
                return WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=step.error
                )
            hit = step.key
        else:  # pragma: no cover - 皮肤写错了才会走到这里
            raise ValueError(f'unknown row step action: {step.action!r}')

        if step.log:
            self._manager.logger.info(step.log.format(key=hit))

        return None

    def _wait_for_any(self, keys: Tuple[str, ...], timeout: Optional[int]):
        driver = self._manager.drawer_driver
        if timeout is None:
            return driver.wait_for_any(keys)
        return driver.wait_for_any(keys, timeout=timeout)

    def _classify(self, skin: RowSkin, text: str) -> WriteResult:
        """提交之后：这一行的屏幕长什么样，决定了这次写入的结局。"""
        driver = self._manager.drawer_driver

        if not skin.probe_keys:
            # 没有探测的行（公告）：点完确认就收尾。
            outcome = WriteResult(WriteOutcome.SUCCESS, text=text)
        else:
            probe = driver.wait_for_any(skin.probe_keys)
            kind = skin.probe_outcomes.get(probe, skin.unknown_outcome)
            if kind is WriteOutcome.CONFLICT:
                # 提交被拒（改得太频繁）：编辑层还开着，先把它收起，别留在屏幕上。
                self._manager.logger.warning(skin.conflict_log)
                self._close_layer(skin)
                if skin.after_conflict is not None:
                    skin.after_conflict(self._manager, text)
                return WriteResult(WriteOutcome.CONFLICT, reason=skin.conflict_error)
            if kind is WriteOutcome.SUCCESS:
                outcome = WriteResult(WriteOutcome.SUCCESS, text=text)
            else:
                self._manager.logger.warning(skin.unknown_log.format(probe=probe))
                self._close_layer(skin)
                if skin.after_failure is not None:
                    skin.after_failure(self._manager, text)
                outcome = WriteResult(
                    WriteOutcome.RENDER_FAILED, reason=skin.unknown_error
                )

        if skin.close_after_confirm:
            driver.click_element(skin.close_after_confirm)
            if skin.after_close_log:
                self._manager.logger.info(skin.after_close_log)

        if outcome.outcome is WriteOutcome.SUCCESS and skin.after_success is not None:
            skin.after_success(self._manager, text)

        return outcome
