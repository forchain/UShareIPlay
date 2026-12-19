from __future__ import annotations

import re
import traceback
from typing import Optional, Tuple

from lxml import etree
from selenium.common.exceptions import InvalidElementStateException, StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput
from selenium.webdriver.remote.webelement import WebElement

from ushareiplay.adapters.outbound.appium.locator import Locator
from ushareiplay.adapters.outbound.appium.driver_decorator import with_driver_recovery


class GestureHandler:
    def __init__(self, owner):
        self.owner = owner

    def __getattr__(self, name):
        return getattr(self.owner, name)

    @property
    def driver(self):
        return self.owner.driver

    @property
    def config(self):
        return self.owner.config

    @property
    def logger(self):
        return self.owner.logger

    def _clamp_click_coords(self, click_x: int, click_y: int) -> Tuple[int, int]:
        """Clamp tap coordinates to the visible screen bounds."""
        try:
            window = self.driver.get_window_size()
            screen_w = int(window.get("width", 0))
            screen_h = int(window.get("height", 0))
        except Exception:
            screen_w = screen_h = 0

        if screen_w > 0:
            click_x = max(0, min(click_x, screen_w - 1))
        else:
            click_x = max(0, click_x)

        if screen_h > 0:
            click_y = max(0, min(click_y, screen_h - 1))
        elif click_y < 60:
            click_y = 60
        else:
            click_y = max(0, click_y)

        return click_x, click_y

    def _perform_click_at(self, click_x: int, click_y: int, element=None) -> bool:
        """Tap at absolute screen coordinates with UiAutomator2-friendly fallbacks."""
        click_x, click_y = self._clamp_click_coords(click_x, click_y)

        try:
            self.driver.execute_script(
                "mobile: clickGesture", {"x": click_x, "y": click_y}
            )
            return True
        except Exception:
            self.logger.debug(
                "mobile: clickGesture failed, falling back to W3C touch actions"
            )

        try:
            actions = ActionChains(self.driver)
            actions.w3c_actions = ActionBuilder(
                self.driver, mouse=PointerInput(interaction.POINTER_TOUCH, "touch")
            )
            pointer = actions.w3c_actions.pointer_action
            pointer.move_to_location(click_x, click_y)
            pointer.pointer_down()
            pointer.pause(0.1)
            pointer.pointer_up()
            actions.perform()
            return True
        except Exception:
            self.logger.debug("W3C touch click failed, falling back to element.click()")

        if element is not None:
            try:
                element.click()
                return True
            except Exception:
                pass

        return False

    def click_at(self, x: int, y: int) -> bool:
        """Tap absolute screen coordinates.

        For callers that only know where a target is (e.g. a seat avatar whose
        bounds come from a page_source snapshot) and hold no WebElement to click.
        """
        try:
            return bool(self._perform_click_at(x, y))
        except Exception:
            self.logger.error(f"Error clicking at ({x}, {y}): {traceback.format_exc()}")
            return False

    @with_driver_recovery(retry=False, op="write")
    def click_element_at(
            self, element, x_ratio=0.5, y_ratio=0.5, x_offset=0, y_offset=0
    ):
        """Click element at specified position ratio
        Args:
            element: WebElement to click
            x_ratio: float, horizontal position ratio (0.0 to 1.0), default 0.5 for center
            y_ratio: float, vertical position ratio (0.0 to 1.0), default 0.5 for center
        Returns:
            bool: True if click successful, False otherwise
        """
        try:
            if not element:
                return False

            size = element.size
            location = element.location

            click_x = location["x"] + int(x_offset) + int(size["width"] * x_ratio)
            click_y = location["y"] + int(y_offset) + int(size["height"] * y_ratio)
            raw_x, raw_y = click_x, click_y
            click_x, click_y = self._clamp_click_coords(click_x, click_y)
            if (click_x, click_y) != (raw_x, raw_y):
                self.logger.warning(
                    f"Click position clamped from ({raw_x}, {raw_y}) to ({click_x}, {click_y})"
                )

            if not self._perform_click_at(click_x, click_y, element=element):
                self.logger.error(
                    f"All click strategies failed at position ({click_x}, {click_y})"
                )
                return False

            self.logger.debug(f"Clicked element at position ({click_x}, {click_y})")
            return True

        except StaleElementReferenceException:
            # 元素在读取位置前失效（如网页容器正在收掉）：调用方按 False 重试，
            # 不算异常，也不应记录 ERROR+Traceback。
            self.logger.warning(
                "Element went stale before click; skip this click attempt"
            )
            return False
        except Exception:
            self.logger.error(f"Error clicking element: {traceback.format_exc()}")
            return False

    def _reversed_if_needed(self, lst: list, direction: str) -> list:
        return list(reversed(lst)) if direction in ("down", "right") else lst

    @staticmethod
    def _parse_bounds(raw: Optional[str]) -> Optional[Tuple[int, int, int, int]]:
        if not raw:
            return None
        match = re.fullmatch(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", raw)
        if match is None:
            return None
        return tuple(int(part) for part in match.groups())

    @staticmethod
    def _kept_row_indices(
        previous: list[str],
        current: list[str],
        direction: str,
        previous_bounds: Optional[list[Optional[Tuple[int, int, int, int]]]] = None,
        current_bounds: Optional[list[Optional[Tuple[int, int, int, int]]]] = None,
        expected_shift: int = 0,
    ) -> list[int]:
        if not previous or not current:
            return list(range(len(current)))
        old_rows_at_head = direction in ("down", "right")
        max_size = min(len(previous), len(current))
        for size in range(max_size, 0, -1):
            if old_rows_at_head:
                if current[-size:] == previous[:size]:
                    return list(range(len(current) - size))
            elif current[:size] == previous[-size:]:
                return list(range(size, len(current)))
        if not old_rows_at_head:
            return list(range(len(current)))

        # 严格边界未命中时按物理 bounds 位移对齐；没有位置证据就不删，避免文本误判。
        if (
            not previous_bounds
            or not current_bounds
            or len(previous_bounds) != len(previous)
            or len(current_bounds) != len(current)
            or any(bounds is None for bounds in previous_bounds)
            or any(bounds is None for bounds in current_bounds)
        ):
            return list(range(len(current)))

        axis = 1 if direction == "down" else 0
        candidates = sorted({
            current_bound[axis] - previous_bound[axis]
            for p_text, previous_bound in zip(previous, previous_bounds)
            for c_text, current_bound in zip(current, current_bounds)
            if p_text == c_text and current_bound[axis] - previous_bound[axis] >= 0
        })
        if expected_shift > 0:
            tolerance = max(4, expected_shift // 5)
            candidates = [
                delta for delta in candidates
                if abs(delta - expected_shift) <= tolerance
            ]
        if not candidates:
            return list(range(len(current)))

        def matched_indices(delta: int) -> list[int]:
            return [
                index
                for index, (c_text, current_bound) in enumerate(
                    zip(current, current_bounds)
                )
                if any(
                    p_text == c_text
                    and abs((current_bound[axis] - previous_bound[axis]) - delta) <= 2
                    for p_text, previous_bound in zip(previous, previous_bounds)
                )
            ]

        best_delta = max(
            candidates,
            key=lambda delta: (
                len(matched_indices(delta)),
                -abs(delta - expected_shift),
            ),
        )
        dropped = set(matched_indices(best_delta))
        return [index for index in range(len(current)) if index not in dropped]

    @staticmethod
    def _rows_new_in_snapshot(
        previous: list[str],
        current: list[str],
        direction: str,
        previous_bounds: Optional[list[Optional[Tuple[int, int, int, int]]]] = None,
        current_bounds: Optional[list[Optional[Tuple[int, int, int, int]]]] = None,
        expected_shift: int = 0,
    ) -> list[str]:
        """相邻两屏之间只保留新滚入的物理行。

        滚动后上一屏仍可见的行会在下一屏里连续出现并保持原顺序；去掉这段重叠，
        一个物理行在一次滚动扫描里就只被收集一次。同一屏里重复出现的相同文本
        是屏幕上真实的多行（如用户连发两次同一礼物），不在这里合并。

        重叠段只在扫动方向的边界上：up/left 是上一屏尾段接当前屏头段，
        down/right 是上一屏头段接当前屏尾段。down/right 边界未命中（如底部
        追加了实时消息）时，按节点 bounds 在扫动方向上的共同位移对齐物理行：
        只有位置恰好落在滚动位移上的当前行才是旧重叠，文本相同但位移不符的
        行是新滚入的真实行。没有 bounds（或位移不可信）时保守保留全部当前行，
        不再按文本猜重叠，避免 #592 那样误删真实新行。
        """
        indices = GestureHandler._kept_row_indices(
            previous,
            current,
            direction,
            previous_bounds,
            current_bounds,
            expected_shift,
        )
        return [current[index] for index in indices]

    @with_driver_recovery(retry=False, op="write")
    def _perform_swipe(
            self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300
    ) -> bool:
        """在指定坐标执行一次滑动。

        Args:
            start_x: 起点 X
            start_y: 起点 Y
            end_x: 终点 X
            end_y: 终点 Y
            duration_ms: 按下到抬起的持续时间（毫秒）
        Returns:
            bool: 是否执行成功
        """
        try:
            self.driver.swipe(start_x, start_y, end_x, end_y, duration_ms)
            return True
        except InvalidElementStateException as e:
            # App 不在前台/会话暂态时 W3C 动作链无效：这是可自愈的瞬态，
            # 不打 Traceback（run61 22:40:33），调用方按 False 收敛本轮扫描。
            self.logger.warning(f"Swipe action rejected by driver (transient): {e}")
            return False
        except Exception:
            self.logger.error(f"Error performing swipe: {traceback.format_exc()}")
            return False

    def swipe(
            self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300
    ) -> bool:
        """Perform one swipe using the gesture abstraction."""
        return self._perform_swipe(start_x, start_y, end_x, end_y, duration_ms=duration_ms)

    @with_driver_recovery(op="read")
    def scroll_container_until_element(
            self, element_key: str, container_key: str, direction: str = "up", attribute_name: str = None,
            attribute_value: str = None, max_swipes: int = 10, bidirectional: bool = True,
            normalize_match: bool = False,
    ) -> Tuple[Optional[str], Optional[WebElement], list[str]]:
        """在指定容器内滚动，直到找到目标元素或无法继续滚动。

        参数：
            element_key: 目标元素在配置中的 key（应为容器的子元素）
            container_key: 容器元素在配置中的 key
            direction: 滚动方向，支持 'up'|'down'|'left'|'right'，默认 'up'（自下向上）
            attribute_name: 要匹配的属性名（支持 | 分隔的多个属性）
            attribute_value: 要匹配的属性值
            max_swipes: 最多滑动次数，默认 10 次
            bidirectional: 到达边界仍未找到时是否反方向再扫一遍兜底，默认 True；
                False 时只扫 direction 一个方向（调用方自己负责把视图恢复到目标位置）
            normalize_match: 匹配前把空白折叠成单个空格。用于文本在两次渲染之间
                可能换行/空格不一致的场景（聊天历史锚点）；默认按原值精确匹配。

        策略：
            先等容器（容器可点 = 这一屏 UI 已渲染好），再判断目标在不在：
            拿「UI 还没渲染好」时的旧快照去决定要不要滚动，会让第一次滑动把刚
            渲染出来的目标推出视口，之后再也找不回来。
            目标不在时以 'up' 为例，每次从容器可视部分约 80% 处滑动到容器顶部附近（约 10%），滑动后尝试查找子元素；
            若找到则返回 (element_key, element, attribute_values)。若连续滑动后页面不再变化（page_source 无变化），则认为到达边界。
            单向滚动会把目标推出视口且再也找不回来，因此到达边界仍没找到时反方向再扫一遍兜底
            （bidirectional=False 时跳过这一步）。

        返回：
            (key, element, attribute_values): 找到目标元素时返回
            (None, None, attribute_values): 未找到目标元素时返回
            attribute_values: 搜索过程中找到的所有目标元素的 attribute 值列表，按元素出现顺序排列
        """
        # 收集所有找到的元素的 attribute 值列表
        attribute_values_list = []
        previous_snapshot_values: list[str] = []
        previous_snapshot_bounds: list[Optional[Tuple[int, int, int, int]]] = []
        last_shift = 0

        def values_match(candidate: Optional[str]) -> bool:
            if attribute_value is None:
                return True
            if candidate is None:
                return False
            if not normalize_match:
                return candidate == attribute_value
            return " ".join(candidate.split()) == " ".join(attribute_value.split())

        def append_snapshot(
            values: list[str],
            bounds: list[Optional[Tuple[int, int, int, int]]],
            scan_direction: str,
        ) -> None:
            nonlocal previous_snapshot_values, previous_snapshot_bounds
            indices = self._kept_row_indices(
                previous_snapshot_values,
                values,
                scan_direction,
                previous_snapshot_bounds,
                bounds,
                last_shift,
            )
            attribute_values_list.extend(values[index] for index in indices)
            if values:
                previous_snapshot_values = values
                previous_snapshot_bounds = bounds

        try:
            def snapshot() -> tuple[str, int]:
                try:
                    page_source = self.driver.page_source or ""
                    return page_source, hash(page_source)
                except Exception:
                    return "", 0

            def target_values(
                source: str,
            ) -> tuple[list[str], list[Optional[Tuple[int, int, int, int]]], bool]:
                value = self.config.maybe_element(element_key)
                if not source or value is None:
                    return [], [], False
                locator = Locator.from_value(value)
                root = etree.fromstring(source.encode("utf-8"))
                elements = root.xpath(locator.absolute_xpath)
                attrs = attribute_name.split("|") if attribute_name else ["content-desc", "text"]
                values = []
                bounds = []
                matched = False
                for element in elements:
                    element_values = [element.get(attr) for attr in attrs]
                    value = next((item for item in element_values if item and item != "null"), None)
                    if value is not None:
                        values.append(value)
                        bounds.append(self._parse_bounds(element.get("bounds")))
                    if attribute_value is None or any(
                        values_match(item) for item in element_values
                    ):
                        matched = True
                return values, bounds, matched

            # 获取容器（横滑区等父节点可能不可点击，回退为仅存在即可）
            # 容器排在目标判断之前：等容器期间 UI 才渲染好，此时再看目标在不在，
            # 才不会拿着「UI 还没准备好」的旧快照决定「目标不在 → 滚」。
            container = self.owner.element_finder.wait_for_element_clickable(container_key)
            if not container:
                container = self.owner.element_finder.wait_for_element(container_key)
            if not container:
                self.logger.warning(
                    f"scroll_container_until_element: 容器未找到: {container_key}"
                )
                return None, None, attribute_values_list

            def find_visible_target() -> Optional[WebElement]:
                candidates = self.owner.element_finder.find_child_elements(
                    container, element_key
                )
                if attribute_value is None:
                    return candidates[0] if candidates else None

                attrs = (
                    attribute_name.split("|")
                    if attribute_name
                    else ["content-desc", "text"]
                )
                for candidate in candidates:
                    for attr in attrs:
                        value = self.owner.element_finder.try_get_attribute(
                            candidate, attr
                        )
                        if values_match(value):
                            return candidate
                return None

            page_source, prev_hash = snapshot()
            values, bounds, matched = target_values(page_source)
            append_snapshot(values, bounds, direction)

            # 目标就在当前视口里就别滚：UI 渲染慢的页面（搜索结果页）上，
            # 容器等到时目标往往已经露脸，再滑一次只会把它推出视口。
            if matched:
                target = find_visible_target()
                if target:
                    return element_key, target, self._reversed_if_needed(attribute_values_list, direction)

            # 方向规范化
            valid_dirs = {"up", "down", "left", "right"}
            if direction not in valid_dirs:
                self.logger.warning(
                    f"scroll_container_until_element: 非法方向 {direction}，使用默认 'up'"
                )
                direction = "up"

            # 预计算容器可视坐标
            loc = container.location
            size = container.size
            left = int(loc["x"])
            top = int(loc["y"])
            width = int(size["width"])
            height = int(size["height"])

            # 单次滑动的起止点计算（默认 'up'）
            def compute_points(dir_name: str):
                if dir_name == "up":
                    start_x = left + int(width * 0.5)
                    start_y = top + int(height * 0.9)
                    end_x = left + int(width * 0.5)
                    end_y = top + int(height * 0.1)
                    return start_x, start_y, end_x, end_y
                if dir_name == "down":
                    start_x = left + int(width * 0.5)
                    start_y = top + int(height * 0.1)
                    end_x = left + int(width * 0.5)
                    end_y = top + int(height * 0.9)
                    return start_x, start_y, end_x, end_y
                if dir_name == "left":
                    start_x = left + int(width * 0.9)
                    start_y = top + int(height * 0.5)
                    end_x = left + int(width * 0.2)
                    end_y = top + int(height * 0.5)
                    return start_x, start_y, end_x, end_y
                # right
                start_x = left + int(width * 0.1)
                start_y = top + int(height * 0.5)
                end_x = left + int(width * 0.9)
                end_y = top + int(height * 0.5)
                return start_x, start_y, end_x, end_y

            # 查找目标元素的辅助函数
            def find_target_element(source: str, scan_direction: str) -> Optional[WebElement]:
                """先用 page source 判断命中，再解析对应的可见元素。"""
                values, bounds, matched = target_values(source)
                append_snapshot(values, bounds, scan_direction)
                if not matched:
                    return None
                return find_visible_target()

            def sweep(sweep_direction: str) -> Tuple[Optional[WebElement], bool]:
                """朝一个方向扫一遍视口。

                返回 (目标元素, 是否彻底中止)：目标没找到但还能换方向时中止位为
                False；手势本身失败时为 True（换方向也没用，直接收工）。
                """
                nonlocal prev_hash, last_shift
                stable_rounds = 0
                max_stable_rounds = 2  # 连续多次无变化则认为到达边界

                for _ in range(max_swipes):
                    # `!stop` 暂停期间 UI 动作链不可用：不再滑（避免 driver 抛
                    # InvalidElementStateException），本轮扫描直接中止。
                    if self.owner.element_finder.is_interrupted():
                        self.logger.info(
                            f"scroll_container_until_element: 运行时已暂停，中止扫描:{element_key}"
                        )
                        return None, True

                    # 计算滑动坐标并执行滑动
                    sx, sy, ex, ey = compute_points(sweep_direction)
                    ok = self._perform_swipe(sx, sy, ex, ey, duration_ms=300)
                    if not ok:
                        self.logger.warning(
                            f"scroll_container_until_element: 滑动失败，终止:{element_key}"
                        )
                        return None, True

                    # 滑动后再试一次（元素可能已进入可视区）
                    last_shift = (ey - sy) if sweep_direction in ("up", "down") else (ex - sx)
                    page_source, cur_hash = snapshot()
                    element = find_target_element(page_source, sweep_direction)
                    if element:
                        return element, False

                    # 判断是否到底/到边（页面无变化）
                    if cur_hash == prev_hash:
                        stable_rounds += 1
                    else:
                        stable_rounds = 0
                        prev_hash = cur_hash

                    if stable_rounds >= max_stable_rounds:
                        self.logger.warning(
                            f"scroll_container_until_element: 已到达边界，未找到目标元素:{element_key}"
                        )
                        return None, False

                self.logger.warning(
                    f"scroll_container_until_element: 达到最大滑动次数，未找到目标元素:{element_key}"
                )
                return None, False

            target, aborted = sweep(direction)
            if target:
                return element_key, target, self._reversed_if_needed(attribute_values_list, direction)
            if aborted or not bidirectional:
                return None, None, self._reversed_if_needed(attribute_values_list, direction)

            # 反方向兜底：朝一个方向滚会把目标推出视口，单向扫完它就再也找不回来。
            # 换方向再扫一遍，才能把它捞回来。
            opposite = {"up": "down", "down": "up", "left": "right", "right": "left"}[direction]
            target, _aborted = sweep(opposite)
            if target:
                return element_key, target, self._reversed_if_needed(attribute_values_list, direction)

            return None, None, self._reversed_if_needed(attribute_values_list, direction)
        except Exception:
            self.logger.error(
                f"scroll_container_until_element error: {traceback.format_exc()}"
            )
            return None, None, self._reversed_if_needed(attribute_values_list, direction)

    @with_driver_recovery(retry=False, op="write")
    def swipe_until_element(
        self,
        element_key: str,
        direction: str = "up",
        max_swipes: int = 5,
        duration_ms: int = 300,
    ) -> Optional[WebElement]:
        """全屏幕中心滑动查找指定元素（无需指定容器）。

        在屏幕中心区域按指定方向滑动，每次滑动后直接通过 element_finder 检测目标元素。
        若元素已在屏幕上或滑动后出现，返回找到的 WebElement；超过最大滑动次数仍未出现返回 None。
        """
        element = self.owner.element_finder.try_find_element(element_key, log=False)
        if element is not None:
            return element

        try:
            size = self.driver.get_window_size()
            width = int(size["width"])
            height = int(size["height"])
        except Exception:
            return None

        if direction == "up":
            start_x = end_x = width // 2
            start_y = int(height * 0.75)
            end_y = int(height * 0.35)
        elif direction == "down":
            start_x = end_x = width // 2
            start_y = int(height * 0.35)
            end_y = int(height * 0.75)
        elif direction == "left":
            start_y = end_y = height // 2
            start_x = int(width * 0.8)
            end_x = int(width * 0.2)
        elif direction == "right":
            start_y = end_y = height // 2
            start_x = int(width * 0.2)
            end_x = int(width * 0.8)
        else:
            self.logger.warning(f"swipe_until_element: 未知方向 {direction}，使用默认 'up'")
            start_x = end_x = width // 2
            start_y = int(height * 0.75)
            end_y = int(height * 0.35)

        for _ in range(max(0, max_swipes)):
            if not self.swipe(start_x, start_y, end_x, end_y, duration_ms=duration_ms):
                return None
            element = self.owner.element_finder.try_find_element(element_key, log=False)
            if element is not None:
                return element
        return None
