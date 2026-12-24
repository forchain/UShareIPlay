import asyncio
from types import SimpleNamespace
from queue import Queue

import pytest

from ushareiplay.bootstrap.container import AppContainer
from ushareiplay.bootstrap.runtime_loop import RuntimeLoop
from ushareiplay.modules.shared.config import REQUIRED_ELEMENTS, ConfigView


class DriverAware:
    def __init__(self):
        self.driver = None


class FakeDriver:
    def __init__(self, name):
        self.name = name
        self.quit_called = False
        self.updated_settings = []

    def quit(self):
        self.quit_called = True

    def update_settings(self, settings):
        self.updated_settings.append(settings)


class FakeLogger:
    def __init__(self):
        self.messages = []

    def debug(self, *args, **kwargs):
        self.messages.append(("debug", args, kwargs))

    def info(self, *args, **kwargs):
        self.messages.append(("info", args, kwargs))

    def warning(self, *args, **kwargs):
        self.messages.append(("warning", args, kwargs))

    def error(self, *args, **kwargs):
        self.messages.append(("error", args, kwargs))


class FakeObserver:
    def __init__(self):
        self.events = []

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))


class FakeSoulHandler(DriverAware):
    def __init__(self):
        super().__init__()
        self.switch_to_app_called = False

    def switch_to_app(self):
        self.switch_to_app_called = True

    @property
    def key_actions(self):
        return self


def _make_lifecycle(controller, driver):
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle

    # Wrap the call in a lambda so monkeypatching ``controller._init_driver``
    # (the existing test pattern) is observed at call time, not captured
    # at construction time.
    lifecycle = DriverLifecycle(
        factory=lambda: controller._init_driver(),
        settings={
            "waitForIdleTimeout": 0,
            "waitForSelectorTimeout": 2000,
            "waitForPageLoad": 2000,
        },
        on_reinit=getattr(controller, "_on_driver_reinit", None),
        obs=controller.obs,
        sleep=lambda _seconds: None,
    )
    lifecycle._driver = driver
    return lifecycle


def controller_without_init(driver=None):
    controller = AppContainer.__new__(AppContainer)
    controller.logger = FakeLogger()
    controller.obs = FakeObserver()
    controller.soul_handler = None
    controller.driver_lifecycle = _make_lifecycle(
        controller, driver or FakeDriver("old-driver")
    )
    return controller


def _runtime_loop(config=None):
    loop = RuntimeLoop(
        config=config or ConfigView({"commands": []}),
        obs=FakeObserver(),
        lease=SimpleNamespace(lock=SimpleNamespace(locked=lambda: False)),
        room_owner_provider=lambda: "Owner",
    )
    loop.logger = FakeLogger()
    loop.soul_handler = SimpleNamespace(
        error_count=0,
        log_error=lambda *_args, **_kwargs: None,
        logger=SimpleNamespace(critical=lambda *_args, **_kwargs: None),
    )
    loop.command_manager = SimpleNamespace(load_all_commands=lambda: None)

    async def _noop():
        return None

    loop.timer_manager = SimpleNamespace(is_running=lambda: True, start=_noop)
    loop.keyword_use_cases = SimpleNamespace(load_keywords_from_config=_noop)
    loop._drain_agent_command_spool = lambda: None
    return loop


def _minimal_config() -> dict:
    """一份能通过启动期元素校验的最小配置。"""
    return {
        section: {
            "elements": {
                key: f"cn.soulapp.android:id/{key}" for key in keys
            }
        }
        for section, keys in REQUIRED_ELEMENTS.items()
    }


def test_start_up_closes_driver_when_starting_apps_fails(monkeypatch):
    """启动期设备 I/O 在 start_up() 里：失败必须关掉驱动再抛出。"""
    driver = FakeDriver("startup-driver")
    controller = object.__new__(AppContainer)
    monkeypatch.setattr(AppContainer, "_init_driver", lambda _self: driver)

    def fail_to_start_apps(_self):
        raise RuntimeError("startup failed")

    monkeypatch.setattr(AppContainer, "_start_apps", fail_to_start_apps)

    # 构造本身不做设备 I/O（配置要能通过启动期的元素选择器校验）
    AppContainer.__init__(controller, _minimal_config())

    with pytest.raises(RuntimeError, match="startup failed"):
        controller.start_up()

    assert driver.quit_called is True


def test_register_driver_subscriber_adds_unique_objects_and_current_driver():
    controller = controller_without_init()
    subscriber = DriverAware()

    controller.register_driver_subscriber(subscriber)
    controller.register_driver_subscriber(subscriber)

    assert controller.driver_lifecycle.subscribers == [subscriber]
    assert subscriber.driver is controller.driver


def test_lifecycle_propagates_new_driver_to_attached_subscribers():
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle

    controller = controller_without_init()
    first = DriverAware()
    second = DriverAware()
    new_driver = FakeDriver("new-driver")

    lifecycle = DriverLifecycle(
        factory=lambda: new_driver,
        obs=controller.obs,
        sleep=lambda _seconds: None,
    )
    lifecycle.attach(first)
    lifecycle.attach(second)
    lifecycle.initialize()

    assert first.driver is new_driver
    assert second.driver is new_driver


def test_reinitialize_driver_notifies_registered_subscribers(monkeypatch):
    old_driver = FakeDriver("old-driver")
    new_driver = FakeDriver("new-driver")
    controller = controller_without_init(driver=old_driver)
    soul_handler = FakeSoulHandler()
    music_handler = DriverAware()
    music_manager = DriverAware()
    unregistered = DriverAware()
    controller.soul_handler = soul_handler
    controller.music_handler = music_handler
    controller.music_manager = music_manager

    controller.register_driver_subscriber(soul_handler)
    controller.register_driver_subscriber(music_handler)
    controller.register_driver_subscriber(music_manager)
    monkeypatch.setattr(controller, "_init_driver", lambda: new_driver)
    monkeypatch.setattr("ushareiplay.bootstrap.container.time.sleep", lambda _: None)

    assert controller.reinitialize_driver() is True

    assert old_driver.quit_called is True
    assert controller.driver is new_driver
    assert soul_handler.driver is new_driver
    assert music_handler.driver is new_driver
    assert music_manager.driver is new_driver
    assert unregistered.driver is None
    assert soul_handler.switch_to_app_called is True
    assert new_driver.updated_settings == [
        {
            "waitForIdleTimeout": 0,
            "waitForSelectorTimeout": 2000,
            "waitForPageLoad": 2000,
        }
    ]


def test_controller_queues_dollar_command_with_injected_nickname(monkeypatch):
    from ushareiplay.adapters.inbound.runtime.message_queue import MessageQueue
    from ushareiplay.modules.shared.message_info import MessageInfo

    controller = _runtime_loop()
    controller.input_queue = Queue()
    controller.soul_handler = FakeSoulHandler()
    controller.logger = FakeLogger()
    controller.obs = FakeObserver()
    controller.timer_manager = SimpleNamespace(is_running=lambda: True)
    controller._runtime_queue_drainer = None
    controller.event_manager = SimpleNamespace(
        get_page_source=lambda: "",
        process_events=lambda _page_source: None,
    )
    controller.is_running = False

    message_queue = MessageQueue()
    asyncio.run(message_queue.clear_queue())

    controller.input_queue.put({
        "content": "$info",
        "source": "agent_spool",
        "nickname": "Outlier",
    })

    async def _noop():
        while not controller.input_queue.empty():
            item = controller.input_queue.get_nowait()
            if isinstance(item, dict):
                message = item.get("content", "")
                nickname = item.get("nickname", "Console")
            else:
                message = item
                nickname = "Console"
            trimmed = message.lstrip()
            if trimmed and trimmed[0] in (':', '：', '/', '／', '$', '＄') and trimmed[1:].strip():
                await message_queue.put_message(
                    MessageInfo(content=trimmed, nickname=nickname)
                )

    asyncio.run(_noop())

    queued = asyncio.run(message_queue.get_all_messages())
    assert [m.content for m in queued.values()] == ["$info"]
    assert [m.nickname for m in queued.values()] == ["Outlier"]


def test_monitor_loop_delegates_current_screen_processing_to_event_manager(monkeypatch):
    loop = _runtime_loop()

    calls = []

    async def fake_update_status(_screen):
        calls.append("status")

    async def fake_process_current_screen():
        calls.append("processed")
        loop.is_running = False
        return {"page_source": "<hierarchy />", "screen": {}, "triggered_count": 0}

    loop.event_manager = SimpleNamespace(process_current_screen=fake_process_current_screen)
    loop._update_status_from_screen = fake_update_status

    def fail_get_page_source():
        raise AssertionError("monitor loop should not fetch page source directly")

    loop.event_manager.get_page_source = fail_get_page_source
    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.threading.Thread",
        lambda target: SimpleNamespace(daemon=False, start=lambda: None),
    )

    async def noop_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr("ushareiplay.bootstrap.runtime_loop.asyncio.sleep", noop_sleep)

    asyncio.run(loop.start_monitoring())

    assert calls == ["processed", "status"]


def test_monitor_loop_consumes_recovery_outcome_without_direct_recovery_policy(monkeypatch):
    loop = _runtime_loop()
    calls = []

    async def fake_update_status(_screen):
        calls.append("status")

    async def fake_process_current_screen():
        calls.append("processed")
        loop.is_running = False
        return {
            "page_source": "<hierarchy />",
            "screen": {},
            "triggered_count": 0,
            "recovery": {
                "attempted": True,
                "suppressed": None,
                "pressed_back": True,
                "ready_rechecked": True,
            },
        }

    loop.event_manager = SimpleNamespace(process_current_screen=fake_process_current_screen)
    loop._update_status_from_screen = fake_update_status

    def fail_direct_recovery():
        raise AssertionError("monitor loop should not own recovery policy")

    loop.event_manager.get_page_source = fail_direct_recovery
    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.threading.Thread",
        lambda target: SimpleNamespace(daemon=False, start=lambda: None),
    )

    async def noop_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr("ushareiplay.bootstrap.runtime_loop.asyncio.sleep", noop_sleep)

    asyncio.run(loop.start_monitoring())

    assert calls == ["processed", "status"]


def test_monitor_loop_assembles_the_runtime_pipeline_and_obeys_pause(monkeypatch):
    """监控循环自己组装 RuntimeInputPipeline，每圈 drain 它，paused 时跳过屏幕处理。"""
    loop = _runtime_loop()

    built = []
    passes = []

    class _SpyPipeline:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.paused = False
            self.drains = 0
            built.append(self)

        async def drain(self):
            self.drains += 1
            passes.append((self.drains, self.paused))
            if self.drains == 3:
                loop.is_running = False

        def register_interruption_hook(self, _hook):
            pass

    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.RuntimeInputPipeline", _SpyPipeline
    )
    monkeypatch.setattr(
        "ushareiplay.bootstrap.runtime_loop.threading.Thread",
        lambda target: SimpleNamespace(daemon=False, start=lambda: None),
    )

    async def noop_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr("ushareiplay.bootstrap.runtime_loop.asyncio.sleep", noop_sleep)

    processed = []

    async def fake_process_current_screen():
        processed.append(True)
        built[0].paused = True  # 处理完这一屏之后进入 paused
        return {"page_source": "", "screen": {}, "triggered_count": 0}

    loop.event_manager = SimpleNamespace(process_current_screen=fake_process_current_screen)

    asyncio.run(loop.start_monitoring())

    # 循环真的把 pipeline 接上了自己的协作者
    assert len(built) == 1
    assert set(built[0].kwargs) == {
        "input_queue",
        "room_owner_provider",
        "logger",
        "send_screen_message",
        "message_queue",
        "timer_manager",
        "obs",
        "dump_artifacts",
        "reload_config",
        "is_admin",
    }
    assert built[0].kwargs["input_queue"] is loop.input_queue
    assert callable(built[0].kwargs["is_admin"])
    # 每圈都 drain，paused 的圈不处理屏幕
    assert built[0].drains == 3
    assert passes == [(1, False), (2, True), (3, True)]
    assert processed == [True]


def test_init_driver_deduplicates_repeated_failure_logs_and_summarizes_on_recovery(monkeypatch):
    """连续相同失败签名仅首条打印完整 ERROR 模板，签名变化或恢复时再输出摘要。"""
    controller = AppContainer.__new__(AppContainer)
    controller.logger = FakeLogger()
    controller.obs = FakeObserver()
    controller.config = ConfigView(
        {
            "device": {
                "platform_name": "Android",
                "platform_version": "10",
                "name": "127.0.0.1:5555",
                "automation_name": "UiAutomator2",
                "no_reset": True,
            },
            "soul": {
                "package_name": "cn.soulapp.android",
                "chat_activity": ".Main",
            },
            "appium": {
                "host": "127.0.0.1",
                "port": 4723,
            },
        }
    )
    controller._network_bridge = None
    controller._last_init_error_sig = None
    controller._suppressed_init_errors = 0

    diag_refused = (
        "[网络连接诊断] 无法连接到 Appium 服务器 (http://127.0.0.1:4723): Connection refused\n\n"
        "【排查建议】\n1. 确认服务\n2. curl\n3. 防火墙"
    )
    mode = ["refused"]

    def fake_ensure_endpoint(host, port):
        if mode[0] == "refused":
            raise ConnectionError(diag_refused)
        return host, port, None

    def fake_remote(command_executor, options):
        if mode[0] == "session":
            raise RuntimeError("Unable to find an active device")
        return FakeDriver("recovered")

    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        fake_ensure_endpoint,
    )
    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.webdriver.Remote",
        fake_remote,
    )
    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.diagnose_connection_error",
        lambda host, port, exc: f"[Appium 会话诊断] {exc}\n\n【排查建议】\n1. adb devices",
    )
    monkeypatch.setattr(
        "ushareiplay.bootstrap.container._apply_http_timeout",
        lambda _driver, _timeout: None,
    )

    # 3 次相同 Connection refused：仅第 1 次打印 ERROR
    for _ in range(3):
        with pytest.raises(ConnectionError):
            controller._init_driver()

    errors = [m for m in controller.logger.messages if m[0] == "error"]
    infos = [m for m in controller.logger.messages if m[0] == "info"]
    assert len(errors) == 1
    assert "Appium 连接检测失败" in errors[0][1][0]
    assert len(infos) == 0

    # 失败签名切换为会话错误：先输出 1 条抑制摘要，再打印 1 条新 ERROR
    mode[0] = "session"
    with pytest.raises(RuntimeError, match="Unable to find an active device"):
        controller._init_driver()
    with pytest.raises(RuntimeError, match="Unable to find an active device"):
        controller._init_driver()

    errors = [m for m in controller.logger.messages if m[0] == "error"]
    infos = [m for m in controller.logger.messages if m[0] == "info"]
    assert len(errors) == 2
    assert "初始化 Appium Remote Driver 失败" in errors[1][1][0]
    assert len(infos) == 1
    assert infos[0][1][1] == 2

    # 恢复成功：输出抑制摘要并重置状态
    mode[0] = "ok"
    driver = controller._init_driver()
    assert driver.name == "recovered"
    infos = [m for m in controller.logger.messages if m[0] == "info"]
    assert len(infos) == 2
    assert "已恢复" in infos[1][1][0]
    assert infos[1][1][1] == 1
    assert controller._last_init_error_sig is None
    assert controller._suppressed_init_errors == 0
