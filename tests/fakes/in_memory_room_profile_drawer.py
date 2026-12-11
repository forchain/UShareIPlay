"""In-memory 房间档案抽屉驱动 —— 抽屉 UI 端口的离线替身。

抽屉这一层唯一的外部依赖是 Soul App 的真实屏幕，这里整块换掉：

| 真实依赖 | 替身 |
|---|---|
| Appium 元素探测（抽屉是否开着） | `InMemoryRoomProfileDrawerDriver.is_open`，只读内存里的开关 |
| `ui_actions.switch_and_click`（点开抽屉） | `open_drawer`：成功就真的把内存里的开关置上 |
| `RecoveryManager.close_drawer`（点遮罩关抽屉） | `close_drawer`：按脚本决定成功与否 |
| `key_actions.press_back`（保底返回） | `press_back`：计数，并把抽屉关上 |
| `element_finder.wait_for_element_clickable` | `click_element`：元素在内存里才点得动 |
| `element_finder.wait_for_any_element` | `wait_for_any`：按传入顺序返回第一个命中的 key |
| `element.clear()` + `send_keys()` | `replace_text`：记进 `typed` |

因此「只在窗口是自己打开的时候才关」「抽屉关不掉时最多按一次返回」这类断言，
考的是 `RoomProfileManager` 自己做的决策，而不是任何 UI 时序。

屏幕本身由 `present`（当前存在哪些 key）与 `world_after_click`（点某个 key 之后
屏幕变成什么样）两个参数描述。真实 Appium 里「点确认之后编辑层消失、聊天框出现」
是一次界面切换，这里用 `world_after_click` 把那次切换写成数据。
"""

from typing import Optional

from ushareiplay.modules.room.ports import DIALOG_KEYS, RoomProfileDrawerDriverPort


class InMemoryRoomProfileDrawerDriver(RoomProfileDrawerDriverPort):
    """把抽屉的开关状态放在内存里的 UI 端口替身。

    Args:
        drawer_open: 初始状态。True 表示「外层流程已经打开了抽屉」。
        fail_for: 打不开的入口 key。列出的入口一律返回 `{'error': ...}`，
            用于脚本化「第一个入口失败、回落到第二个」。
        close_drawer_works: 点遮罩能否真的关掉抽屉。False 时 `close_drawer()`
            返回 False，抽屉保持开着 —— 这是 `press_back` 保底路径的入口条件。
        back_closes: 返回键能否真的收掉一层。False 时模拟「上面还有一层选项
            列表，返回一次还没退干净」，用于验证第二次返回。
        journal: 可选的共享事件流。填入后每次抽屉动作会追加一条
            `"drawer:open:<入口>"` / `"drawer:close"` / `"drawer:back"`，
            用来与协作方的记录交错，断言「先纠偏、再编辑、最后统一关窗」。
        present: 屏幕当前存在哪些 selector key（可点击即存在）。默认空。
        world_after_click: `{"<被点的 key>": ("<点击后存在的 key>", ...)}`，
            用于脚本化「点确认之后编辑层消失」这类界面切换。未列出的点击不影响
            屏幕。值是**一串**屏幕时，表示同一个按钮点多次、每次之后屏幕不同。
        world_after_open: `{"<被点的入口 key>": ("<抽屉打开后存在的 key>", ...)}`，
            用于脚本化「点黑板标题 → 房间资料抽屉滑出来」这一步。
        world_after_back: 按返回键之后屏幕变成什么样（一个 key 元组）。真机上
            返回键收掉的是**盖在上面的那一层**（公告编辑层是网页），抽屉还在
            —— 所以它不改变 `drawer_open`，只换屏。留空 = 返回键按老规矩把
            抽屉关上。
        layer_hides_drawer: 编辑层是不是挡住抽屉的弹窗。真机上编辑层（自定义主题
            这一层）是独立的窗口：它在屏上时抽屉的元素一个都不在可访问性树里，
            `is_open()` 因此探测不到抽屉（真机 2026-12-10 08:34 的编辑层截图里
            只有 `et_input_message`/`tvConfim`/`imgBack`）。置 True 时 `is_open()`
            按这条真机规则回答：抽屉元素在屏上才算开着。
        notice_text: App 里当前生效的公告文案（抽屉还没开时它就在那儿）。
        publish_key: 点哪个 key 算「发布」。真机上「确认提交」＝发布（真机
            2026-12-10 16:17：点完它，关掉底板重开抽屉，读到的就是新文案）。
        publishes: False = 点「确认提交」之后 App 并没有真的发布（App 侧 15 分钟
            修改锁 / 提交被拒）。这时抽屉里读到的永远是旧文案。
        publish_delay_opens: 发布之后要再开几次抽屉，新公告才出现在抽屉里。
            0 = 立刻可见；1 = 第一次开抽屉还是旧文案，第二次才是新的 —— 用来
            脚本化「App 接受得慢，核对要多等一会儿」。

    Attributes:
        opened_entries: 每次尝试过的入口 key，按顺序。`[]` 就是「一个打开动作
            都不该发生」的证据。
        close_attempts: 点遮罩的次数。
        back_presses: 返回键的次数。
        is_open_calls: 状态探测的次数。
        clicks: 点过的 key，按顺序（坐标点击也算一次点击）。
        coordinate_clicks: `(key, y_ratio)` 序列，按顺序，只含坐标点击。
        typed: `(key, 文本)` 序列，按顺序。
        waits: `wait_for_any` 查过的 key 元组，按顺序。
    """

    def __init__(
        self,
        *,
        drawer_open=False,
        fail_for=(),
        close_drawer_works=True,
        back_closes=True,
        journal=None,
        present=(),
        world_after_click=None,
        world_after_open=None,
        world_after_back=None,
        layer_hides_drawer=False,
        stale_after_click=None,
        notice_text="",
        publish_key="edit_notice_confirm",
        publishes=True,
        publish_delay_opens=0,
    ):
        self.drawer_open = bool(drawer_open)
        self.fail_for = set(fail_for)
        self.close_drawer_works = close_drawer_works
        self.back_closes = back_closes
        self.journal = journal
        self.layer_hides_drawer = layer_hides_drawer
        #: App 里当前生效的公告文案。
        self.notice_text = notice_text
        #: 抽屉里「公告」那一行显示的文案 —— **抽屉打开的那一刻渲染，之后不会
        #: 自己刷新**（真机 2026-12-10 17:26：写完之后在同一个抽屉里读到的还是
        #: 上一版文案，重开抽屉才读得到新的）。
        self.drawer_notice = notice_text
        self.publish_key = publish_key
        self.publishes = publishes
        #: App 接受写入之后，要再开几次抽屉，新公告才出现在抽屉里。0 = 立刻
        #: 可见（真机 2026-12-10 17:45：写入被接受了，新公告隔了一段时间才推
        #: 到抽屉里 —— 核对窗口太短会把这种「App 只是慢」判成失败）。
        self.publish_delay_opens = publish_delay_opens
        #: `{"<key>": (<第几次点击>, ...)}` —— 这几次点击会「stale 掉」：点不动
        #: （返回 False）、屏幕也不变。真机 2026-12-10 17:05：点「关闭公告」时
        #: 网页容器正在收掉，元素 stale、点击没落地 —— 这一步必须再点一次。
        self.stale_after_click = {
            key: tuple(value) for key, value in (stale_after_click or {}).items()
        }
        self.present = set(present)
        self.world_after_click = {
            key: tuple(value) for key, value in (world_after_click or {}).items()
        }
        #: 每个 key 点过几次（含 stale 掉的）—— 用来判定「这次会不会 stale」。
        self.click_counts = {}
        #: 每个 key **真正换过几次屏**（stale 掉的点击不算，它没落地）。
        self.world_counts = {}
        self.world_after_open = {
            key: tuple(value) for key, value in (world_after_open or {}).items()
        }
        self.world_after_back = (
            tuple(world_after_back) if world_after_back is not None else None
        )
        self.opened_entries = []
        self.close_attempts = 0
        self.back_presses = 0
        self.is_open_calls = 0
        self.clicks = []
        self.coordinate_clicks = []
        #: 坐标点击的完整位置（key, 横向比例, 纵向比例）—— 公告那两个网页按钮
        #: 的横坐标不同，只记纵向比例分不出谁是谁。
        self.coordinate_click_points = []
        self.typed = []
        self.waits = []
        #: 已发布但还没推到抽屉里的那段公告。
        self._pending_notice = None
        self._publish_delay_left = 0

    def is_open(self) -> bool:
        self.is_open_calls += 1
        if self.layer_hides_drawer and not self._drawer_on_screen():
            # 编辑层这个弹窗把抽屉整个挡住了：探测不到抽屉 —— 真机就是这样。
            return False
        return self.drawer_open

    def _drawer_on_screen(self) -> bool:
        """抽屉的元素还在不在屏上（与真机 `is_open()` 同一套判据）。"""
        return any(key in self.present for key in DIALOG_KEYS)

    def open_drawer(self, entry_key: str, *, error_message: str) -> dict:
        self.opened_entries.append(entry_key)
        self._record(f"drawer:open:{entry_key}")
        if entry_key in self.fail_for:
            # 抽屉没有被点开 —— 下一个入口还有机会。
            return {"error": error_message}
        self.drawer_open = True
        if entry_key in self.world_after_open:
            # 真机上抽屉是滑出来的：屏幕换成抽屉里的那些元素。
            self.present = set(self.world_after_open[entry_key])
        # 抽屉里的公告那一行是**打开这一刻**渲染的：重开抽屉才读得到新的文案。
        self.drawer_notice = self._current_notice()
        return {"success": True}

    def _current_notice(self) -> str:
        """此刻抽屉里该显示哪一条公告。

        App 接受写入之后不是立刻就把新公告推到抽屉里 —— 还要等
        `publish_delay_opens` 次开抽屉。没到的时候，抽屉里显示的还是原来那条。
        """
        if self._pending_notice is None:
            return self.notice_text
        if self._publish_delay_left > 0:
            self._publish_delay_left -= 1
            return self.notice_text
        self.notice_text = self._pending_notice
        self._pending_notice = None
        return self.notice_text

    def close_drawer(self) -> bool:
        self.close_attempts += 1
        if not self.close_drawer_works:
            return False
        self._record("drawer:close")
        self.drawer_open = False
        return True

    def press_back(self) -> None:
        self.back_presses += 1
        self._record("drawer:back")
        if self.world_after_back is not None:
            # 返回键收掉的是**盖在上面的那一层**（网页 / 弹窗），抽屉还在。
            self.present = set(self.world_after_back)
            return
        if self.back_closes:
            self.drawer_open = False

    def click_element(self, key: str, *, timeout: int = 10) -> bool:
        if key not in self.present:
            return False
        self.clicks.append(key)
        self._record(f"element:click:{key}")
        self.click_counts[key] = self.click_counts.get(key, 0) + 1
        if self._is_stale(key):
            # 元素 stale：点击没落地，屏幕也不变。
            return False
        world = self._world_after_click(key)
        if world is not None:
            self.present = set(world)
        self._publish_if_confirm(key)
        return True

    def _is_stale(self, key: str) -> bool:
        """这一次点击是不是 stale 掉了（点不动，屏幕也不变）。"""
        return self.click_counts.get(key, 0) in self.stale_after_click.get(key, ())

    def _world_after_click(self, key: str):
        """点完这个 key 之后的屏幕。

        `world_after_click[key]` 是**一串**屏幕时，表示同一个按钮每点一次换一屏，
        按完这串从头再来（真机：公告板设置底板里的「自定义」与「关闭公告」是同一
        个网页容器上的两个位置 —— 一开一收，来回循环）。
        """
        value = self.world_after_click.get(key)
        if value is None:
            return None
        if value and isinstance(value[0], (tuple, list)):
            index = self.world_counts.get(key, 0)
            self.world_counts[key] = index + 1
            return tuple(value[index % len(value)])
        return tuple(value)

    def click_element_at(
        self, key: str, *, y_ratio: float, timeout: int = 10, x_ratio: float = 0.5
    ) -> bool:
        """坐标点击。语义与 `click_element` 完全一致，另外把比例记进
        `coordinate_clicks`，好断言「房名编辑入口点的是 0.25 高度而不是中心」。"""
        if key not in self.present:
            return False
        self.coordinate_clicks.append((key, y_ratio))
        self.coordinate_click_points.append((key, x_ratio, y_ratio))
        self.clicks.append(key)
        self._record(f"element:click-at:{key}:{y_ratio}")
        self.click_counts[key] = self.click_counts.get(key, 0) + 1
        if self._is_stale(key):
            # 元素 stale：点击没落地，屏幕也不变。
            return False
        world = self._world_after_click(key)
        if world is not None:
            self.present = set(world)
        self._publish_if_confirm(key)
        return True

    def wait_for_any(self, keys, *, timeout: int = 10, quiet: bool = False):
        self.waits.append(tuple(keys))
        for key in keys:
            if key in self.present:
                return key
        return None

    def try_find_any(self, keys) -> Optional[str]:
        for key in keys:
            if key in self.present:
                return key
        return None

    def replace_text(self, key: str, text: str, *, timeout: int = 10) -> bool:
        if key not in self.present:
            return False
        self.typed.append((key, text))
        self._record(f"element:type:{key}")
        return True

    def _publish_if_confirm(self, key: str) -> None:
        """点「确认提交」＝发布：App 那边开始把刚写进去的那段当生效公告。

        发布只改 App 那边；**开着的那一屏不会跟着刷新** —— 抽屉里公告那一行
        是打开时渲染的（真机 2026-12-10 17:26）。新公告推到抽屉里还要再开
        `publish_delay_opens` 次抽屉。
        """
        if not self.publishes or key != self.publish_key:
            return
        if self.typed:
            self._pending_notice = self.typed[-1][1]
            self._publish_delay_left = self.publish_delay_opens

    def read_notice_text(self) -> str:
        """抽屉里当前显示的公告文案（打开那一刻渲染的那一版）。"""
        return self.drawer_notice

    def _record(self, event: str) -> None:
        if self.journal is not None:
            self.journal.append(event)
